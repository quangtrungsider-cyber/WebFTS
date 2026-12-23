"""Lớp NHẬN DẠNG GIỌNG NÓI cho huấn lệnh ATC — chạy hoàn toàn TẠI CHỖ.

Gói này **không phải** một lớp hiểu câu. Nó chỉ làm một việc: biến âm thanh
thành chữ, rồi giao chữ đó cho lớp NLU đã có (`WebATM/nlu/`) xử lý y như khi
người dùng gõ tay. Nói cách khác, giọng nói là **một nguồn đầu vào khác** của
cùng một `NluPipeline.parse()`, không phải một đường đi riêng.

```
    micro (trình duyệt, MediaRecorder)
        │  WebM/Opus
        ▼
    audio.py      giải mã → float32 đơn kênh 16 kHz
        ▼
    engine.py     faster-whisper small/int8/CPU, nạp MỘT LẦN rồi giữ lại
        ▼  TranscriptResult {text, confidence, duration_s, latency_s}
    WebATM/nlu/   grammar → (llm) → validator → readback      ← KHÔNG sửa gì
        ▼
    người xác nhận readback → POST /api/nlu/confirm → engine
```

Ba điều bất di bất dịch:

* **Không gửi âm thanh ra ngoài.** Mô hình nằm trên đĩa máy chủ, suy luận chạy
  bằng CPU của chính máy đó. Không có lệnh gọi mạng nào trong đường đi này.
* **Không tự gửi huấn lệnh.** Phiên âm xong chỉ ra *đề xuất* + readback; muốn
  tới engine vẫn phải qua `POST /api/nlu/confirm` như cũ.
* **Nghe sai không thành huấn lệnh sai.** Lớp kiểm chứng của `WebATM/nlu/` chạy
  nguyên vẹn trên văn bản phiên âm: số hiệu tàu bay không có trong phiên, hướng
  ngoài dải, điểm ngoài đường bay… đều bị chặn kèm lý do.
"""

from __future__ import annotations

from .audio import decode as decode_audio
from .config import (
    DEFAULT_ATC_PROMPT,
    MAX_AUDIO_BYTES,
    MAX_AUDIO_SECONDS,
    SAMPLE_RATE,
    SttConfig,
    default_model_dir,
)
from .engine import SttEngine, get_engine, reset_engine
from .schema import (
    SttAudioError,
    SttError,
    SttUnavailable,
    TranscriptResult,
    TranscriptSegment,
)

__all__ = [
    "DEFAULT_ATC_PROMPT",
    "MAX_AUDIO_BYTES",
    "MAX_AUDIO_SECONDS",
    "SAMPLE_RATE",
    "SttAudioError",
    "SttConfig",
    "SttEngine",
    "SttError",
    "SttUnavailable",
    "TranscriptResult",
    "TranscriptSegment",
    "availability",
    "decode_audio",
    "default_model_dir",
    "get_engine",
    "reset_engine",
    "transcribe",
]


def transcribe(data: bytes, *, initial_prompt: str | None = None) -> TranscriptResult:
    """Phiên âm một gói âm thanh từ trình duyệt.

    Dùng bộ máy chung của tiến trình nên mô hình chỉ nạp ở lần gọi đầu tiên.
    Ném `SttUnavailable` (thiếu thư viện/mô hình) hoặc `SttAudioError` (âm thanh
    không dùng được) — cả hai đều kèm thông điệp tiếng Việt nói rõ phải làm gì.
    """
    return get_engine().transcribe_bytes(data, initial_prompt=initial_prompt)


def availability() -> dict[str, object]:
    """Trạng thái sẵn sàng của lớp giọng nói, KHÔNG nạp mô hình."""
    return get_engine().availability()
