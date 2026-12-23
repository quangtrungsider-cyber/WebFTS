"""Kiểm thử lớp nhận dạng giọng nói (`WebATM/stt/`).

Nguyên tắc của tệp này: **phiên âm bằng âm thanh thật, không bằng mock.** Giọng
đọc được sinh tại chỗ bằng bộ tổng hợp giọng nói có sẵn trên Windows
(`System.Speech`, xem `tests/_tao_am_thanh_atc.ps1`) rồi đưa nguyên vẹn qua
đường đi thật: giải mã → Whisper → `NluPipeline.parse()`.

Ca nào cần âm thanh/mô hình thật đều mang dấu `@pytest.mark.stt` và **tự bỏ
qua** (skip, không phải pass giả) khi máy chưa đủ điều kiện:

* chưa cài `faster-whisper`;
* chưa tải mô hình (`python script/tai_mo_hinh_whisper.py`);
* không phải Windows hoặc không có giọng đọc tiếng Anh nào để sinh mẫu.

Các ca còn lại (giải mã âm thanh, xử lý khi thiếu mô hình, quy đổi độ tin cậy)
chạy được ở mọi nơi vì không đụng tới mô hình.

    python -m pytest tests/test_stt.py -q              # toàn bộ
    python -m pytest tests/test_stt.py -q -m "not stt" # bỏ phần cần mô hình
"""

from __future__ import annotations

import io
import math
import struct
import subprocess
import sys
import wave
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from WebATM.nlu import NluPipeline, StaticNavigationData, Status, TrafficSnapshot
from WebATM.stt import (
    SttAudioError,
    SttConfig,
    SttEngine,
    SttUnavailable,
    TranscriptSegment,
    audio,
)
from WebATM.stt.engine import _aggregate_confidence, _library_available

_SCRIPT = Path(__file__).with_name("_tao_am_thanh_atc.ps1")

#: Câu huấn lệnh dùng để sinh giọng đọc. Khớp đúng bốn lệnh của lớp NLU.
_UTTERANCES: dict[str, str] = {
    "hdg": "VJC890, turn left heading two three four.",
    "alt": "HVN307, descend flight level zero niner zero.",
    "spd": "QTR970, reduce speed one eight zero knots.",
}

#: Trạng thái phiên mô phỏng giả, đủ để lớp kiểm chứng có tàu bay mà đối chiếu.
_ACDATA: dict[str, Any] = {
    "id": ["VJC890", "HVN307", "QTR970"],
    "actype": ["A320", "A321", "B77W"],
    "alt": [3048.0, 10668.0, 10668.0],
    "tas": [180.0, 230.0, 240.0],
}


# ---------------------------------------------------------------------------
# Đồ gá
# ---------------------------------------------------------------------------


def _model_ready() -> bool:
    return _library_available() and SttConfig.from_env().is_downloaded()


def _sinh_giong_doc(out_dir: Path, name: str, text: str) -> Path | None:
    """Sinh một tệp WAV chứa giọng đọc. Trả None nếu máy không làm được."""
    if sys.platform != "win32" or not _SCRIPT.is_file():
        return None
    try:
        done = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(_SCRIPT),
                "-OutDir",
                str(out_dir),
                "-Name",
                name,
                "-Text",
                text,
            ],
            capture_output=True,
            timeout=120,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    path = out_dir / f"{name}.wav"
    if done.returncode != 0 or not path.is_file():
        return None
    return path


@pytest.fixture(scope="session")
def giong_doc(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Path]:
    """Bộ tệp WAV giọng đọc thật, sinh một lần cho cả phiên test."""
    out_dir = tmp_path_factory.mktemp("giong_doc")
    files = {
        name: path
        for name, text in _UTTERANCES.items()
        if (path := _sinh_giong_doc(out_dir, name, text)) is not None
    }
    if not files:
        pytest.skip(
            "Máy này không sinh được giọng đọc tiếng Anh (cần Windows +"
            " System.Speech có giọng en-*). Bỏ qua các ca cần âm thanh thật"
            " thay vì giả vờ đã test."
        )
    return files


@pytest.fixture(scope="session")
def engine() -> SttEngine:
    """Bộ phiên âm thật, nạp mô hình MỘT LẦN cho cả phiên test."""
    if not _library_available():
        pytest.skip("Chưa cài `faster-whisper`.")
    config = SttConfig.from_env()
    if not config.is_downloaded():
        pytest.skip(
            f"Chưa tải mô hình Whisper `{config.model_size}` về"
            f" {config.model_path}. Chạy: python script/tai_mo_hinh_whisper.py"
        )
    return SttEngine(config)


@pytest.fixture
def pipeline() -> NluPipeline:
    """Đường ống NLU y như máy chủ dựng, nhưng tắt tầng LLM cho tất định."""
    return NluPipeline(
        traffic=TrafficSnapshot.from_traffic_data(_ACDATA, {}),
        navdata=StaticNavigationData(["DOVIN", "NOBID"]),
        use_llm=False,
    )


def _wav_bytes(
    samples: np.ndarray, rate: int = 16_000, channels: int = 1, width: int = 2
) -> bytes:
    """Đóng gói mảng float32 [-1, 1] thành tệp WAV PCM trong bộ nhớ."""
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as handle:
        handle.setnchannels(channels)
        handle.setsampwidth(width)
        handle.setframerate(rate)
        scaled = np.clip(samples, -1.0, 1.0)
        if width == 2:
            handle.writeframes((scaled * 32767).astype("<i2").tobytes())
        elif width == 1:
            handle.writeframes(
                (scaled * 127 + 128).astype(np.uint8).tobytes()
            )
        else:
            raise ValueError("chỉ hỗ trợ 8/16-bit trong đồ gá test")
    return buffer.getvalue()


def _sine(seconds: float, freq: float = 440.0, rate: int = 16_000) -> np.ndarray:
    t = np.arange(int(seconds * rate), dtype=np.float32) / rate
    return (0.5 * np.sin(2 * math.pi * freq * t)).astype(np.float32)


# ---------------------------------------------------------------------------
# 1. Giải mã âm thanh — không cần mô hình
# ---------------------------------------------------------------------------


class TestGiaiMaAmThanh:
    def test_wav_16bit_don_kenh(self) -> None:
        data = _wav_bytes(_sine(1.0))
        samples = audio.decode(data)
        assert samples.dtype == np.float32
        assert audio.duration_seconds(samples) == pytest.approx(1.0, abs=0.05)

    def test_wav_hai_kenh_tron_ve_mot(self) -> None:
        mono = _sine(0.5)
        stereo = np.repeat(mono, 2)  # cùng tín hiệu ở cả hai kênh
        data = _wav_bytes(stereo, channels=2)
        samples = audio.decode(data)
        assert audio.duration_seconds(samples) == pytest.approx(0.5, abs=0.05)

    def test_wav_8kHz_duoc_lay_mau_lai_len_16kHz(self) -> None:
        data = _wav_bytes(_sine(1.0, rate=8_000), rate=8_000)
        samples = audio.decode(data)
        # Thời lượng phải giữ nguyên 1 s dù số mẫu tăng gấp đôi.
        assert audio.duration_seconds(samples) == pytest.approx(1.0, abs=0.05)

    def test_goi_rong_bi_tu_choi_co_ly_do(self) -> None:
        with pytest.raises(SttAudioError) as excinfo:
            audio.decode(b"")
        assert "rỗng" in str(excinfo.value)

    def test_goi_rac_bi_tu_choi_chu_khong_vo_ngan_xep(self) -> None:
        with pytest.raises(SttAudioError):
            audio.decode(b"\x00\x01\x02 day khong phai am thanh" * 50)

    def test_goi_qua_to_bi_chan_truoc_khi_giai_ma(self) -> None:
        from WebATM.stt.config import MAX_AUDIO_BYTES

        with pytest.raises(SttAudioError) as excinfo:
            audio.decode(b"\x00" * (MAX_AUDIO_BYTES + 1))
        assert "vượt trần" in str(excinfo.value)

    def test_am_thanh_qua_dai_bi_chan(self) -> None:
        from WebATM.stt.config import MAX_AUDIO_SECONDS

        data = _wav_bytes(_sine(MAX_AUDIO_SECONDS + 2.0))
        with pytest.raises(SttAudioError) as excinfo:
            audio.decode(data)
        assert "vượt trần" in str(excinfo.value)

    def test_duong_du_phong_doc_duoc_wav_khi_khong_co_pyav(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Thiếu PyAV thì vẫn phải đọc được WAV, không được ném lỗi lạ."""
        monkeypatch.setattr(audio, "_decode_with_av", lambda *a, **k: None)
        samples = audio.decode(_wav_bytes(_sine(0.5)))
        assert audio.duration_seconds(samples) == pytest.approx(0.5, abs=0.05)

    def test_thieu_pyav_va_khong_phai_wav_thi_bao_ro(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(audio, "_decode_with_av", lambda *a, **k: None)
        with pytest.raises(SttAudioError) as excinfo:
            audio.decode(struct.pack("<4sI4s", b"XXXX", 0, b"YYYY") * 20)
        assert "PyAV" in str(excinfo.value)


# ---------------------------------------------------------------------------
# 2. Xử lý tử tế khi thiếu thư viện / thiếu mô hình — không cần mô hình
# ---------------------------------------------------------------------------


class TestThieuDo:
    def test_thieu_mo_hinh_thi_bao_ro_chu_khong_sap(self, tmp_path: Path) -> None:
        engine = SttEngine(SttConfig(model_dir=tmp_path, model_size="small"))
        with pytest.raises(SttUnavailable) as excinfo:
            engine.ensure_loaded()
        message = str(excinfo.value)
        assert "Chưa tải mô hình" in message
        # Phải nói rõ CÁCH khắc phục, không chỉ "lỗi".
        assert "tai_mo_hinh_whisper.py" in excinfo.value.hint

    def test_thieu_mo_hinh_tra_ve_503_chu_khong_500(self, tmp_path: Path) -> None:
        engine = SttEngine(SttConfig(model_dir=tmp_path))
        with pytest.raises(SttUnavailable) as excinfo:
            engine.transcribe_samples(_sine(1.0))
        assert excinfo.value.http_status == 503
        assert excinfo.value.to_dict()["code"] == "stt_unavailable"

    def test_thieu_thu_vien_thi_bao_cach_cai(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Giả lập máy chưa cài `faster-whisper`: import phải hỏng gọn gàng."""
        import builtins

        real_import = builtins.__import__

        def fake_import(name: str, *args: Any, **kwargs: Any) -> Any:
            if name == "faster_whisper":
                raise ImportError("No module named 'faster_whisper'")
            return real_import(name, *args, **kwargs)

        monkeypatch.setattr(builtins, "__import__", fake_import)
        engine = SttEngine(SttConfig(model_dir=tmp_path, allow_download=True))
        with pytest.raises(SttUnavailable) as excinfo:
            engine.ensure_loaded()
        assert "faster-whisper" in str(excinfo.value)
        assert "pip install" in excinfo.value.hint

    def test_bao_cao_san_sang_khong_nap_mo_hinh(self, tmp_path: Path) -> None:
        engine = SttEngine(SttConfig(model_dir=tmp_path))
        report = engine.availability()
        assert report["available"] is False
        assert report["loaded"] is False
        assert report["model_downloaded"] is False
        assert report["reason"]
        assert engine.loaded is False  # vẫn chưa nạp gì

    def test_may_chu_khong_tu_tai_mo_hinh(self, tmp_path: Path) -> None:
        """Mặc định phải TỪ CHỐI tự tải 500 MB (máy này chạy production)."""
        assert SttConfig().allow_download is False


# ---------------------------------------------------------------------------
# 3. Quy đổi độ tin cậy — không cần mô hình
# ---------------------------------------------------------------------------


class TestDoTinCay:
    def test_khong_co_doan_nao_thi_bang_khong(self) -> None:
        assert _aggregate_confidence([]) == 0.0

    def test_trung_binh_co_trong_so_theo_thoi_luong(self) -> None:
        segments = [
            TranscriptSegment(0.0, 9.0, "dai", avg_logprob=math.log(0.9)),
            TranscriptSegment(9.0, 10.0, "ngan", avg_logprob=math.log(0.1)),
        ]
        # Đoạn dài 9 s phải lấn át đoạn 1 s: kết quả gần 0,9 hơn 0,5.
        assert _aggregate_confidence(segments) > 0.7

    def test_luon_nam_trong_khoang_0_1(self) -> None:
        segments = [TranscriptSegment(0.0, 1.0, "x", avg_logprob=50.0)]
        assert 0.0 <= _aggregate_confidence(segments) <= 1.0


# ---------------------------------------------------------------------------
# 4. Phiên âm ÂM THANH THẬT (cần mô hình + giọng đọc)
# ---------------------------------------------------------------------------


@pytest.mark.stt
@pytest.mark.skipif(not _model_ready(), reason="chưa có faster-whisper hoặc mô hình")
class TestPhienAmThat:
    def test_nap_duoc_mo_hinh(self, engine: SttEngine) -> None:
        engine.ensure_loaded()
        assert engine.loaded is True
        report = engine.availability()
        assert report["available"] is True
        assert report["library_installed"] is True
        assert report["model_downloaded"] is True

    def test_phien_am_ra_chu(self, engine: SttEngine, giong_doc: dict[str, Path]) -> None:
        result = engine.transcribe_file(str(giong_doc["hdg"]))
        assert result.text, "phiên âm ra chuỗi rỗng"
        assert result.duration_s > 1.0
        assert result.latency_s > 0.0
        assert 0.0 <= result.confidence <= 1.0
        # Nội dung: phải nghe ra số hiệu tàu bay và từ khoá hướng.
        upper = result.text.upper().replace(" ", "")
        assert "VJC890" in upper
        assert "HEADING" in result.text.upper()

    def test_phien_am_on_dinh_giua_hai_luot(
        self, engine: SttEngine, giong_doc: dict[str, Path]
    ) -> None:
        """Cùng một tệp phải cho cùng một kết quả — nếu không thì không thể
        kiểm chứng, và kiểm soát viên không thể tin."""
        first = engine.transcribe_file(str(giong_doc["hdg"]))
        second = engine.transcribe_file(str(giong_doc["hdg"]))
        assert first.text == second.text

    def test_mo_hinh_chi_nap_mot_lan(
        self, engine: SttEngine, giong_doc: dict[str, Path]
    ) -> None:
        engine.ensure_loaded()
        again = engine.transcribe_file(str(giong_doc["hdg"]))
        # `model_load_s` > 0 chỉ ở lượt phải nạp. Đã nạp rồi thì phải là 0.
        assert again.model_load_s == 0.0

    def test_nhanh_hon_thoi_gian_thuc(
        self, engine: SttEngine, giong_doc: dict[str, Path]
    ) -> None:
        """Phiên âm phải nhanh hơn chính thời lượng âm thanh.

        Đây là ngưỡng đã ĐO được trên máy phát triển (hệ số ~0,36), cố ý đặt
        lỏng ở 1,0 để không hỏng trên máy yếu hơn — nhưng vượt 1,0 thì tính
        năng bấm-để-nói không còn dùng được nên phải hỏng test.
        """
        engine.ensure_loaded()
        result = engine.transcribe_file(str(giong_doc["hdg"]))
        assert result.realtime_factor < 1.0, (
            f"phiên âm {result.latency_s:.2f}s cho {result.duration_s:.2f}s tiếng"
        )

    def test_im_lang_khong_bia_ra_chu(self, engine: SttEngine) -> None:
        """Đoạn im lặng phải ra chuỗi rỗng, KHÔNG được bịa ra huấn lệnh."""
        quiet = np.zeros(16_000 * 3, dtype=np.float32)
        result = engine.transcribe_samples(quiet)
        assert result.text.strip() == ""


# ---------------------------------------------------------------------------
# 5. Nối giọng nói vào đúng NluPipeline.parse() (cần mô hình + giọng đọc)
# ---------------------------------------------------------------------------


@pytest.mark.stt
@pytest.mark.skipif(not _model_ready(), reason="chưa có faster-whisper hoặc mô hình")
class TestNoiVaoNlu:
    def test_cau_noi_thanh_lenh_engine(
        self, engine: SttEngine, giong_doc: dict[str, Path], pipeline: NluPipeline
    ) -> None:
        """Đường đi đầy đủ: giọng đọc → phiên âm → parse() → chuỗi lệnh engine."""
        transcript = engine.transcribe_file(str(giong_doc["hdg"]))
        outcome = pipeline.parse(transcript.text)
        assert outcome.status is Status.OK, [i.message for i in outcome.issues]
        assert [c.engine_command for c in outcome.commands] == ["HDG VJC890 234"]

    def test_co_readback_cho_nguoi_xac_nhan(
        self, engine: SttEngine, giong_doc: dict[str, Path], pipeline: NluPipeline
    ) -> None:
        transcript = engine.transcribe_file(str(giong_doc["hdg"]))
        outcome = pipeline.parse(transcript.text)
        assert outcome.readback is not None
        assert "VJC890" in outcome.readback.text
        # Giọng nói KHÔNG được bỏ qua bước xác nhận.
        assert outcome.requires_confirmation is True

    @pytest.mark.parametrize(
        ("key", "expected"),
        [("alt", "ALT HVN307 FL090"), ("spd", "SPD QTR970 180")],
    )
    def test_cac_lenh_khac_cung_di_duoc(
        self,
        engine: SttEngine,
        giong_doc: dict[str, Path],
        pipeline: NluPipeline,
        key: str,
        expected: str,
    ) -> None:
        if key not in giong_doc:
            pytest.skip(f"không sinh được giọng đọc cho `{key}`")
        transcript = engine.transcribe_file(str(giong_doc[key]))
        outcome = pipeline.parse(transcript.text)
        assert outcome.status is Status.OK, (
            f"nghe được {transcript.text!r};"
            f" lý do: {[i.message for i in outcome.issues]}"
        )
        assert expected in [c.engine_command for c in outcome.commands]

    def test_gui_goi_am_thanh_tho_nhu_trinh_duyet(
        self, engine: SttEngine, giong_doc: dict[str, Path], pipeline: NluPipeline
    ) -> None:
        """Gửi nguyên byte như route `/api/nlu/listen` nhận được từ trình duyệt."""
        data = giong_doc["hdg"].read_bytes()
        transcript = engine.transcribe_bytes(data)
        outcome = pipeline.parse(transcript.text)
        assert outcome.status is Status.OK
