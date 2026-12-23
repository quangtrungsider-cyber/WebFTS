"""Bộ phiên âm tại chỗ dựa trên `faster-whisper` — nạp mô hình MỘT LẦN.

Hai điều quan trọng nhất của mô-đun này:

1. **Nạp lười, giữ lại.** Mô hình `small` + `int8` chiếm vài trăm MB RAM và mất
   vài giây để nạp. Nó được nạp ở lần phiên âm ĐẦU TIÊN rồi giữ nguyên trong
   tiến trình. Nạp lại mỗi câu là cách chắc chắn nhất để biến một tính năng
   "dưới một giây" thành "chờ mười giây mỗi lần bấm".
2. **Không sập khi thiếu đồ.** Chưa cài `faster-whisper` hoặc chưa tải mô hình
   đều là trạng thái hợp lệ của một bản cài chưa chuẩn bị xong. Cả hai đều ra
   `SttUnavailable` kèm câu hướng dẫn cụ thể, không phải traceback.

Khoá `threading.Lock` bao quanh cả lúc nạp lẫn lúc suy luận: ctranslate2 có thể
chạy nhiều yêu cầu song song, nhưng ở đây ta cố tình **tuần tự hoá** để số luồng
CPU thực dùng không vượt `cpu_threads` — máy này còn phải chạy engine mô phỏng.
"""

from __future__ import annotations

import logging
import threading
import time
from typing import Any

import numpy as np

from . import audio as audio_mod
from .config import SttConfig
from .schema import (
    SttUnavailable,
    TranscriptResult,
    TranscriptSegment,
    _logprob_to_confidence,
)

logger = logging.getLogger(__name__)

_INSTALL_HINT = (
    "Chạy: .venv/Scripts/python.exe -m pip install faster-whisper"
    " (hoặc `uv pip install faster-whisper`)."
)
_DOWNLOAD_HINT = (
    "Chạy: .venv/Scripts/python.exe script/tai_mo_hinh_whisper.py"
    " (tải ~500 MB, chỉ cần một lần)."
)


class SttEngine:
    """Vỏ bọc quanh `WhisperModel`, nạp lười và dùng lại."""

    def __init__(self, config: SttConfig | None = None) -> None:
        self.config = config or SttConfig.from_env()
        self._model: Any | None = None
        self._lock = threading.Lock()
        self._load_seconds = 0.0

    # -- trạng thái ---------------------------------------------------------
    @property
    def loaded(self) -> bool:
        return self._model is not None

    def availability(self) -> dict[str, Any]:
        """Báo cáo xem lớp giọng nói đã dùng được chưa — KHÔNG nạp mô hình.

        Dùng cho route trạng thái và cho giao diện quyết định bật/tắt nút nói.
        """
        library_ok = _library_available()
        model_ok = self.config.is_downloaded()
        if library_ok and (model_ok or self.config.allow_download):
            reason = ""
            hint = ""
        elif not library_ok:
            reason = "Chưa cài thư viện `faster-whisper` trên máy chủ."
            hint = _INSTALL_HINT
        else:
            reason = f"Chưa tải mô hình Whisper `{self.config.model_size}`."
            hint = _DOWNLOAD_HINT
        return {
            "available": not reason,
            "loaded": self.loaded,
            "library_installed": library_ok,
            "model_downloaded": model_ok,
            "reason": reason,
            "hint": hint,
            "model_load_s": round(self._load_seconds, 3),
            "config": self.config.to_dict(),
        }

    # -- nạp mô hình --------------------------------------------------------
    def ensure_loaded(self) -> float:
        """Nạp mô hình nếu chưa có. Trả về số giây đã tốn cho LẦN NÀY (0 nếu sẵn).

        Ném `SttUnavailable` nếu thiếu thư viện hoặc thiếu mô hình.
        """
        if self._model is not None:
            return 0.0
        with self._lock:
            if self._model is not None:
                return 0.0
            return self._load_locked()

    def _load_locked(self) -> float:
        try:
            from faster_whisper import WhisperModel
        except ImportError as exc:
            raise SttUnavailable(
                "Chưa cài thư viện `faster-whisper` nên không nhận dạng được"
                " giọng nói. Lớp huấn lệnh bằng văn bản vẫn dùng bình thường.",
                hint=_INSTALL_HINT,
            ) from exc

        downloaded = self.config.is_downloaded()
        if not downloaded and not self.config.allow_download:
            raise SttUnavailable(
                f"Chưa tải mô hình Whisper `{self.config.model_size}` về"
                f" `{self.config.model_path}`. Máy chủ cố ý KHÔNG tự tải"
                " (~500 MB) để không bất ngờ chiếm băng thông giữa ca trực.",
                hint=_DOWNLOAD_HINT,
            )

        source = str(self.config.model_path) if downloaded else self.config.model_size
        started = time.perf_counter()
        try:
            self._model = WhisperModel(
                source,
                device=self.config.device,
                compute_type=self.config.compute_type,
                cpu_threads=self.config.cpu_threads,
                num_workers=1,
                download_root=str(self.config.resolved_model_dir),
                local_files_only=downloaded,
            )
        except Exception as exc:
            raise SttUnavailable(
                f"Nạp mô hình Whisper thất bại ({type(exc).__name__}: {exc})."
                " Mô hình có thể tải dở dang — xoá thư mục mô hình rồi tải lại.",
                hint=_DOWNLOAD_HINT,
            ) from exc
        elapsed = time.perf_counter() - started
        self._load_seconds = elapsed
        logger.info(
            "STT: đã nạp Whisper %s (%s/%s, %d luồng) trong %.2fs từ %s",
            self.config.model_size,
            self.config.device,
            self.config.compute_type,
            self.config.cpu_threads,
            elapsed,
            source,
        )
        return elapsed

    def unload(self) -> None:
        """Nhả mô hình khỏi RAM. Dùng cho test và cho lúc cần trả RAM cho engine."""
        with self._lock:
            self._model = None

    # -- phiên âm -----------------------------------------------------------
    def transcribe_bytes(
        self, data: bytes, *, initial_prompt: str | None = None
    ) -> TranscriptResult:
        """Giải mã gói âm thanh của trình duyệt rồi phiên âm."""
        samples = audio_mod.decode(data)
        return self.transcribe_samples(samples, initial_prompt=initial_prompt)

    def transcribe_file(
        self, path: str, *, initial_prompt: str | None = None
    ) -> TranscriptResult:
        with open(path, "rb") as handle:
            return self.transcribe_bytes(handle.read(), initial_prompt=initial_prompt)

    def transcribe_samples(
        self, samples: np.ndarray, *, initial_prompt: str | None = None
    ) -> TranscriptResult:
        """Phiên âm mảng mẫu float32 16 kHz đã chuẩn hoá."""
        load_seconds = self.ensure_loaded()
        duration = audio_mod.duration_seconds(samples)

        started = time.perf_counter()
        with self._lock:
            model = self._model
            if model is None:  # bị `unload()` xen vào giữa chừng
                raise SttUnavailable(
                    "Mô hình đã được nhả khỏi RAM giữa chừng; xin thử lại.",
                    hint=_DOWNLOAD_HINT,
                )
            segments_iter, info = model.transcribe(
                samples,
                language=self.config.language,
                task="transcribe",
                beam_size=self.config.beam_size,
                vad_filter=self.config.vad_filter,
                condition_on_previous_text=False,
                initial_prompt=(
                    initial_prompt
                    if initial_prompt is not None
                    else (self.config.initial_prompt or None)
                ),
            )
            segments = [
                TranscriptSegment(
                    start_s=float(s.start),
                    end_s=float(s.end),
                    text=(s.text or "").strip(),
                    avg_logprob=float(getattr(s, "avg_logprob", 0.0)),
                    no_speech_prob=float(getattr(s, "no_speech_prob", 0.0)),
                )
                for s in segments_iter
            ]
        latency = time.perf_counter() - started

        return TranscriptResult(
            text=" ".join(s.text for s in segments if s.text).strip(),
            confidence=_aggregate_confidence(segments),
            duration_s=duration or float(getattr(info, "duration", 0.0) or 0.0),
            latency_s=latency,
            language=str(getattr(info, "language", self.config.language) or "en"),
            model=self.config.model_size,
            model_load_s=load_seconds,
            segments=segments,
        )


# ---------------------------------------------------------------------------
# Thể hiện dùng chung cho cả tiến trình
# ---------------------------------------------------------------------------

_engine: SttEngine | None = None
_engine_lock = threading.Lock()


def get_engine(config: SttConfig | None = None) -> SttEngine:
    """Trả về bộ phiên âm dùng chung, tạo ở lần gọi đầu.

    Truyền `config` để **thay** cấu hình (dùng trong test); khi đó thể hiện cũ
    bị thay thế và mô hình cũ được nhả.
    """
    global _engine
    with _engine_lock:
        if _engine is None or config is not None:
            _engine = SttEngine(config)
        return _engine


def reset_engine() -> None:
    """Xoá thể hiện dùng chung (test gọi để không rò mô hình giữa các ca)."""
    global _engine
    with _engine_lock:
        if _engine is not None:
            _engine.unload()
        _engine = None


def _library_available() -> bool:
    import importlib.util

    return importlib.util.find_spec("faster_whisper") is not None


def _aggregate_confidence(segments: list[TranscriptSegment]) -> float:
    """Trung bình `avg_logprob` có trọng số theo thời lượng, rồi quy về 0..1."""
    if not segments:
        return 0.0
    total = sum(max(0.0, s.end_s - s.start_s) for s in segments)
    if total <= 0:
        return _logprob_to_confidence(
            sum(s.avg_logprob for s in segments) / len(segments)
        )
    weighted = sum(s.avg_logprob * max(0.0, s.end_s - s.start_s) for s in segments)
    return _logprob_to_confidence(weighted / total)
