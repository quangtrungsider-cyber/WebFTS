"""Giải mã gói âm thanh của trình duyệt thành dạng Whisper ăn được.

`MediaRecorder` trên Chrome/Edge trả **WebM/Opus**, trên Safari trả MP4/AAC, còn
test thì gửi **WAV** thuần. Cả ba đều quy về một dạng duy nhất: mảng float32,
đơn kênh, 16 kHz, biên độ trong [-1, 1].

Đường chính dùng PyAV (`av`, đã là phụ thuộc của `faster-whisper`) nên giải mã
được mọi định dạng trên. Đường dự phòng chỉ đọc WAV PCM — giữ lại để test cơ bản
vẫn chạy được trên máy chưa có PyAV, và để báo lỗi rõ ràng thay vì vỡ ngăn xếp.

Ghi chú: đường dự phòng tự trộn kênh và tự lấy mẫu lại bằng NumPy chứ **không**
dùng `audioop` — mô-đun đó đã bị gỡ khỏi thư viện chuẩn từ Python 3.13, trong
khi dự án chạy Python 3.14.
"""

from __future__ import annotations

import io
import wave

import numpy as np

from .config import MAX_AUDIO_BYTES, MAX_AUDIO_SECONDS, SAMPLE_RATE
from .schema import SttAudioError


def decode(data: bytes, *, sample_rate: int = SAMPLE_RATE) -> np.ndarray:
    """Giải mã `data` thành mảng float32 đơn kênh ở `sample_rate`.

    Ném `SttAudioError` (HTTP 400) cho mọi dữ liệu không dùng được — gói rỗng,
    gói quá to, định dạng lạ, âm thanh quá dài.
    """
    if not data:
        raise SttAudioError("Gói âm thanh rỗng — chưa thu được tiếng nào.")
    if len(data) > MAX_AUDIO_BYTES:
        raise SttAudioError(
            f"Gói âm thanh {len(data) / 1e6:.1f} MB vượt trần"
            f" {MAX_AUDIO_BYTES / 1e6:.0f} MB. Một huấn lệnh chỉ dài vài giây."
        )

    samples = _decode_with_av(data, sample_rate)
    if samples is None:
        samples = _decode_wav_pcm(data, sample_rate)

    if samples.size == 0:
        raise SttAudioError("Giải mã xong nhưng không có mẫu âm thanh nào.")

    duration = samples.size / float(sample_rate)
    if duration > MAX_AUDIO_SECONDS:
        raise SttAudioError(
            f"Đoạn thu dài {duration:.1f}s, vượt trần {MAX_AUDIO_SECONDS:.0f}s."
            " Hãy bấm-nói-nhả cho từng huấn lệnh một."
        )
    return samples


def duration_seconds(samples: np.ndarray, *, sample_rate: int = SAMPLE_RATE) -> float:
    return float(samples.size) / float(sample_rate)


# ---------------------------------------------------------------------------
# Đường chính: PyAV
# ---------------------------------------------------------------------------


def _decode_with_av(data: bytes, sample_rate: int) -> np.ndarray | None:
    """Giải mã bằng PyAV. Trả None nếu chưa cài PyAV (để rơi xuống dự phòng).

    Cố ý **tự gọi PyAV** thay vì mượn `faster_whisper.audio.decode_audio`:
    faster-whisper 1.2.1 gọi `av.open(..., metadata_errors="ignore")`, mà PyAV
    19 đã bỏ tham số đó — `decode_audio` của thư viện hiện ném `TypeError` với
    *mọi* đầu vào. Tự giải mã ở đây vừa tránh được lỗi đó, vừa cắt luôn ràng
    buộc phiên bản giữa hai gói (ta chỉ đưa mảng NumPy cho Whisper, nên phần
    giải mã của thư viện không bao giờ được dùng tới).
    """
    try:
        import av
    except ImportError:
        return None

    try:
        return _pyav_decode(av, data, sample_rate)
    except Exception as exc:  # PyAV ném đủ loại lỗi tuỳ codec
        raise SttAudioError(
            "Không giải mã được gói âm thanh"
            f" ({type(exc).__name__}). Định dạng trình duyệt gửi lên có thể"
            " không được hỗ trợ; hãy thử trình duyệt khác (Chrome/Edge)."
        ) from exc


def _pyav_decode(av, data: bytes, sample_rate: int) -> np.ndarray:
    """Giải mã → trộn về đơn kênh → lấy mẫu lại, tất cả bằng FFmpeg qua PyAV."""
    resampler = av.audio.resampler.AudioResampler(
        format="s16", layout="mono", rate=sample_rate
    )
    chunks: list[bytes] = []
    with av.open(io.BytesIO(data), mode="r") as container:
        if not container.streams.audio:
            raise SttAudioError("Gói gửi lên không chứa luồng âm thanh nào.")
        for frame in container.decode(audio=0):
            frame.pts = None  # bỏ dấu thời gian: Opus từ MediaRecorder hay lệch
            for resampled in resampler.resample(frame):
                chunks.append(resampled.to_ndarray().tobytes())
    for resampled in resampler.resample(None):  # xả nốt bộ đệm
        chunks.append(resampled.to_ndarray().tobytes())

    if not chunks:
        return np.empty(0, dtype=np.float32)
    raw = np.frombuffer(b"".join(chunks), dtype=np.int16)
    return raw.astype(np.float32) / 32768.0


# ---------------------------------------------------------------------------
# Đường dự phòng: WAV PCM, thuần NumPy
# ---------------------------------------------------------------------------

_PCM_DTYPES: dict[int, type[np.number]] = {1: np.uint8, 2: np.int16, 4: np.int32}


def _decode_wav_pcm(data: bytes, sample_rate: int) -> np.ndarray:
    """Đọc WAV PCM 8/16/32-bit, trộn về đơn kênh và lấy mẫu lại nếu cần."""
    try:
        with wave.open(io.BytesIO(data), "rb") as wav:
            channels = wav.getnchannels()
            width = wav.getsampwidth()
            src_rate = wav.getframerate()
            frames = wav.readframes(wav.getnframes())
    except wave.Error as exc:
        raise SttAudioError(
            "Chưa cài PyAV nên chỉ đọc được WAV PCM, mà gói gửi lên không phải"
            f" WAV hợp lệ ({exc}). Cài `faster-whisper` để nhận WebM/Opus."
        ) from exc

    if not frames:
        raise SttAudioError("Tệp WAV không chứa mẫu âm thanh nào.")

    dtype = _PCM_DTYPES.get(width)
    if dtype is None:
        raise SttAudioError(f"WAV {width * 8}-bit chưa hỗ trợ (cần 8/16/32-bit PCM).")

    raw = np.frombuffer(frames, dtype=dtype)
    if width == 1:  # WAV 8-bit là unsigned, gốc nằm ở 128
        signal = (raw.astype(np.float32) - 128.0) / 128.0
    else:
        signal = raw.astype(np.float32) / float(np.iinfo(dtype).max)

    if channels > 1:
        usable = (signal.size // channels) * channels
        signal = signal[:usable].reshape(-1, channels).mean(axis=1)

    return _resample(signal, src_rate, sample_rate)


def _resample(signal: np.ndarray, src_rate: int, dst_rate: int) -> np.ndarray:
    """Lấy mẫu lại bằng nội suy tuyến tính.

    Đủ dùng cho đường dự phòng: nó chỉ phục vụ test và các tệp WAV đã ở đúng
    16 kHz trong phần lớn trường hợp. Đường chính (PyAV) dùng bộ lấy mẫu lại
    chuẩn của FFmpeg.
    """
    if src_rate == dst_rate or signal.size == 0:
        return signal.astype(np.float32, copy=False)
    count = max(1, int(round(signal.size * dst_rate / float(src_rate))))
    src_t = np.arange(signal.size, dtype=np.float64)
    dst_t = np.linspace(0.0, signal.size - 1, count, dtype=np.float64)
    return np.interp(dst_t, src_t, signal).astype(np.float32)
