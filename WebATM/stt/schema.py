"""Kiểu dữ liệu và lỗi của lớp nhận dạng giọng nói.

Nguyên tắc xử lý lỗi của gói này: **không bao giờ ném ngoại lệ lạ ra ngoài**.
Thiếu thư viện, thiếu mô hình, âm thanh hỏng — tất cả đều gói thành
`SttUnavailable` với `code` máy đọc được và `message` tiếng Việt nói rõ phải làm
gì. Route Flask chỉ việc chuyển thẳng thành JSON, ứng dụng không sập.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


class SttError(Exception):
    """Gốc của mọi lỗi trong gói `WebATM/stt/`."""

    #: Mã máy đọc được, dùng cho frontend phân nhánh hiển thị.
    code = "stt_error"
    #: Mã HTTP gợi ý khi route trả lỗi này.
    http_status = 500

    def __init__(self, message: str, *, hint: str = "") -> None:
        super().__init__(message)
        self.message = message
        self.hint = hint

    def to_dict(self) -> dict[str, Any]:
        return {
            "error": self.message,
            "code": self.code,
            "hint": self.hint,
        }


class SttUnavailable(SttError):
    """Chưa dùng được lớp giọng nói: thiếu `faster-whisper` hoặc thiếu mô hình.

    Đây KHÔNG phải lỗi lập trình — nó là trạng thái hợp lệ của một bản cài chưa
    chuẩn bị xong. Giao diện phải hiện hướng dẫn, không hiện "lỗi hệ thống".
    """

    code = "stt_unavailable"
    http_status = 503


class SttAudioError(SttError):
    """Dữ liệu âm thanh không giải mã được hoặc vi phạm giới hạn."""

    code = "stt_audio_invalid"
    http_status = 400


@dataclass
class TranscriptSegment:
    """Một đoạn lời nói Whisper tách ra, kèm độ tin cậy thô của đoạn đó."""

    start_s: float
    end_s: float
    text: str
    avg_logprob: float = 0.0
    no_speech_prob: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "start_s": round(self.start_s, 3),
            "end_s": round(self.end_s, 3),
            "text": self.text,
            "confidence": round(_logprob_to_confidence(self.avg_logprob), 4),
            "no_speech_prob": round(self.no_speech_prob, 4),
        }


@dataclass
class TranscriptResult:
    """Kết quả một lượt phiên âm.

    * `text` — chữ nghe được, đã gộp các đoạn và cắt khoảng trắng thừa.
    * `confidence` — ước lượng 0..1 quy từ `avg_logprob` của Whisper (trung bình
      có trọng số theo thời lượng đoạn). **Không phải xác suất đúng**: nó chỉ
      nói mô hình "tự tin" tới đâu, dùng để cảnh báo người dùng kiểm lại.
    * `duration_s` — thời lượng âm thanh đưa vào.
    * `latency_s` — thời gian phiên âm thực tế (không gồm lần nạp mô hình đầu).
    * `model_load_s` — > 0 nếu lượt này phải nạp mô hình (lần đầu sau khởi động).
    """

    text: str
    confidence: float
    duration_s: float
    latency_s: float
    language: str = "en"
    model: str = ""
    model_load_s: float = 0.0
    segments: list[TranscriptSegment] = field(default_factory=list)

    @property
    def realtime_factor(self) -> float:
        """Độ trễ / thời lượng âm thanh. < 1 nghĩa là nhanh hơn thời gian thực."""
        if self.duration_s <= 0:
            return 0.0
        return self.latency_s / self.duration_s

    def to_dict(self) -> dict[str, Any]:
        return {
            "text": self.text,
            "confidence": round(self.confidence, 4),
            "duration_s": round(self.duration_s, 3),
            "latency_s": round(self.latency_s, 3),
            "realtime_factor": round(self.realtime_factor, 3),
            "language": self.language,
            "model": self.model,
            "model_load_s": round(self.model_load_s, 3),
            "segments": [s.to_dict() for s in self.segments],
        }


def _logprob_to_confidence(avg_logprob: float) -> float:
    """Quy `avg_logprob` của Whisper về thang 0..1.

    Whisper trả log-xác suất trung bình trên mỗi token (giá trị âm, càng gần 0
    càng chắc). `exp()` là cách quy đổi thẳng thắn nhất; kẹp lại trong [0,1] để
    phòng trường hợp mô hình trả trị số lạ.
    """
    import math

    try:
        return max(0.0, min(1.0, math.exp(avg_logprob)))
    except (OverflowError, ValueError):
        return 0.0
