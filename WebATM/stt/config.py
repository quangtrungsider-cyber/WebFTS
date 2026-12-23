"""Cấu hình lớp nhận dạng giọng nói (STT) — mọi lựa chọn đã được người dùng chốt.

Các trị số mặc định ở đây KHÔNG phải tuỳ ý: chúng được chọn cho đúng cỗ máy
đang chạy production của dự án (i5-12500, 6 nhân/12 luồng, RAM còn trống
~8,4 GB, GPU Intel UHD 770 **không có CUDA**):

* ``small`` + ``int8`` + ``cpu`` — mô hình lớn hơn (medium/large) không đủ RAM
  trống và quá chậm trên CPU này; ``tiny``/``base`` nghe sai số hiệu tàu bay.
* ``cpu_threads = 4`` trên tổng 12 luồng — cố ý chừa phần cho engine mô phỏng
  vì **cùng một máy chạy đồng thời cả WebFTS production lẫn Vatm-Engine**.
  Đừng nâng trị số này nếu không đo lại ảnh hưởng tới engine.
* ``language = "en"`` cố định — thoại vô tuyến ATC theo Annex 10 là tiếng Anh;
  để Whisper tự dò ngôn ngữ chỉ thêm độ trễ và thêm cơ hội nghe nhầm.
* ``vad_filter`` bật — cắt khoảng lặng đầu/cuối khi người dùng nhả nút muộn.

Toàn bộ chạy **tại chỗ**. Không một byte âm thanh nào rời khỏi máy.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

#: Thư mục gốc của repo (…/WebFTS v4).
_REPO_ROOT = Path(__file__).resolve().parents[2]

#: Kích cỡ mô hình Whisper. Đổi trị số này đồng nghĩa với việc phải tải lại mô
#: hình bằng `script/tai_mo_hinh_whisper.py` và đo lại độ trễ.
DEFAULT_MODEL_SIZE = "small"

#: Lượng tử hoá. `int8` giảm ~4 lần RAM so với float32, đổi lại sai số nhỏ.
DEFAULT_COMPUTE_TYPE = "int8"

DEFAULT_DEVICE = "cpu"

#: Ghim 4 luồng để chừa phần cho engine mô phỏng (xem ghi chú đầu tệp).
DEFAULT_CPU_THREADS = 4

DEFAULT_LANGUAGE = "en"

#: Tần số lấy mẫu Whisper yêu cầu. Không đổi được.
SAMPLE_RATE = 16_000

#: Trần kích thước gói âm thanh nhận từ trình duyệt (byte). Một lượt bấm-để-nói
#: hợp lý dài vài giây; gói lớn hơn 8 MB chắc chắn không phải huấn lệnh.
MAX_AUDIO_BYTES = 8 * 1024 * 1024

#: Trần thời lượng âm thanh (giây) — chặn người dùng giữ nút rồi quên nhả.
MAX_AUDIO_SECONDS = 30.0

#: Gợi ý ngữ cảnh đưa vào Whisper để mô hình nghiêng về thoại vô tuyến ICAO thay
#: vì tiếng Anh đời thường ("heading two three four" chứ không phải "heading 234"
#: hay "hitting two thirty four"). Đây là **gợi ý**, không phải ràng buộc: lớp
#: NLU phía sau vẫn kiểm chứng từng tham số, nên nghe sai vẫn bị chặn chứ không
#: thành huấn lệnh. Tắt bằng `WEBFTS_STT_PROMPT=""` nếu thấy mô hình bịa thêm.
DEFAULT_ATC_PROMPT = (
    "Air traffic control radio transmission. "
    "VJC890, turn left heading two three four. "
    "HVN307, descend flight level zero niner zero. "
    "QTR970, reduce speed one eight zero knots. "
    "KAL470, cleared direct DOVIN."
)


def default_model_dir() -> Path:
    """Thư mục chứa mô hình đã tải. **Không được commit** (xem `.gitignore`)."""
    override = os.environ.get("WEBFTS_STT_MODEL_DIR", "").strip()
    if override:
        return Path(override).expanduser()
    return _REPO_ROOT / "models" / "whisper"


def _env_int(name: str, fallback: int) -> int:
    try:
        return int(os.environ.get(name, "").strip() or fallback)
    except ValueError:
        return fallback


def _env_bool(name: str, fallback: bool) -> bool:
    raw = os.environ.get(name, "").strip().lower()
    if not raw:
        return fallback
    return raw in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class SttConfig:
    """Tham số nạp mô hình và phiên âm. Bất biến để chia sẻ an toàn giữa luồng."""

    model_size: str = DEFAULT_MODEL_SIZE
    compute_type: str = DEFAULT_COMPUTE_TYPE
    device: str = DEFAULT_DEVICE
    cpu_threads: int = DEFAULT_CPU_THREADS
    language: str = DEFAULT_LANGUAGE
    vad_filter: bool = True
    beam_size: int = 1
    #: Gợi ý ngữ cảnh thoại ICAO (xem `DEFAULT_ATC_PROMPT`). Rỗng = tắt.
    initial_prompt: str = DEFAULT_ATC_PROMPT
    #: Cho phép tự tải mô hình từ Hugging Face lần đầu. Mặc định TẮT: máy
    #: production không nên bất ngờ tải 500 MB giữa ca trực — dùng
    #: `script/tai_mo_hinh_whisper.py` chủ động trước.
    allow_download: bool = False
    model_dir: Path | None = None

    @classmethod
    def from_env(cls) -> SttConfig:
        return cls(
            model_size=os.environ.get("WEBFTS_STT_MODEL", "").strip()
            or DEFAULT_MODEL_SIZE,
            compute_type=os.environ.get("WEBFTS_STT_COMPUTE_TYPE", "").strip()
            or DEFAULT_COMPUTE_TYPE,
            device=os.environ.get("WEBFTS_STT_DEVICE", "").strip() or DEFAULT_DEVICE,
            cpu_threads=_env_int("WEBFTS_STT_CPU_THREADS", DEFAULT_CPU_THREADS),
            language=os.environ.get("WEBFTS_STT_LANGUAGE", "").strip()
            or DEFAULT_LANGUAGE,
            vad_filter=_env_bool("WEBFTS_STT_VAD", True),
            beam_size=_env_int("WEBFTS_STT_BEAM_SIZE", 1),
            initial_prompt=os.environ.get("WEBFTS_STT_PROMPT", DEFAULT_ATC_PROMPT),
            allow_download=_env_bool("WEBFTS_STT_ALLOW_DOWNLOAD", False),
            model_dir=default_model_dir(),
        )

    @property
    def resolved_model_dir(self) -> Path:
        return self.model_dir or default_model_dir()

    @property
    def model_path(self) -> Path:
        """Đường dẫn cụ thể tới thư mục mô hình đã tải, ví dụ `models/whisper/small`."""
        return self.resolved_model_dir / self.model_size

    def is_downloaded(self) -> bool:
        """Mô hình đã nằm sẵn trên đĩa chưa (có trọng số `model.bin`)."""
        path = self.model_path
        return (path / "model.bin").is_file()

    def to_dict(self) -> dict[str, object]:
        return {
            "model_size": self.model_size,
            "compute_type": self.compute_type,
            "device": self.device,
            "cpu_threads": self.cpu_threads,
            "language": self.language,
            "vad_filter": self.vad_filter,
            "beam_size": self.beam_size,
            "atc_prompt": bool(self.initial_prompt),
            "model_path": str(self.model_path),
        }
