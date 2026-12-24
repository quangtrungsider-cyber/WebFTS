"""Giao diện trừu tượng cho lớp AI Supervisor.

NGUYÊN TẮC KIẾN TRÚC (Safety-by-Design, học từ DLR ALI):

    bộ giải sinh TẬP PHƯƠNG ÁN AN TOÀN
        → AI chỉ LỌC và XẾP HẠNG theo chính sách ngôn ngữ tự nhiên
            → lớp chặn an toàn cứng kiểm lại
                → mới xuống engine

AI **không bao giờ** tự sinh lệnh thô. Nó chỉ được chọn trong số phương án mà
`candidate_solver` đã dựng sẵn — mỗi phương án vốn đã hợp lệ về cú pháp và đã
qua kiểm sơ bộ. Lý do: mô hình ngôn ngữ có thể bịa ra lệnh nghe rất hợp lý
nhưng engine lặng lẽ không thi hành (dự án này đã đo được 5 bẫy thuộc loại đó
trong lớp NLU huấn lệnh — xem `WebATM/nlu/README.md`).

Hệ quả thiết kế: `PhuongAn.id` là thứ DUY NHẤT mà AI trả về có ảnh hưởng tới
hành vi. Mọi trường còn lại (`reasoning_vi`, `cutoff_aircraft`) chỉ để giải
trình và hiển thị, không được dùng để dựng lệnh.
"""

from dataclasses import dataclass, field
from typing import Any, Protocol


class LoiAiKhongKhaDung(Exception):
    """Nhà cung cấp AI không dùng được: thiếu khoá, thiếu gói, lỗi mạng, timeout.

    Người gọi PHẢI bắt lỗi này và rơi về `RULE_ONLY`, không được để nó nổi lên
    làm sập vòng lặp mô phỏng.
    """


@dataclass(frozen=True)
class PhuongAn:
    """Một phương án an toàn do `candidate_solver` dựng sẵn.

    `lenh` là danh sách ``(callsign, lệnh, tham_số, lý_do)`` — đã đúng cú pháp
    và nằm trong danh sách trắng. AI không được sửa nội dung, chỉ được chọn.
    """

    id: str
    mo_ta: str
    lenh: tuple[tuple[str, str, str, str], ...]
    do_tre_them_s: float = 0.0
    phan_cach_du_bao_nm: float = 0.0
    ghi_chu: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class TinhHuong:
    """Bối cảnh gửi cho AI. KHÔNG chứa khoá API, không chứa dữ liệu cá nhân."""

    loai: str                      # "xung_dot" | "doi_dau_chc" | "hiep_dong" | "fua"
    mo_ta: str
    t_sim_s: float
    tau_bay: tuple[dict[str, Any], ...] = ()
    chinh_sach: str = ""           # chỉ thị ngôn ngữ tự nhiên của kiểm soát viên


@dataclass(frozen=True)
class KeHoachAi:
    """Kết quả AI trả về, sau khi đã ép đúng lược đồ."""

    selected_candidate_id: str
    action_plan: tuple[str, ...] = ()
    cutoff_aircraft: tuple[str, ...] = ()
    reasoning_vi: str = ""
    nguon: str = ""                # tên nhà cung cấp + model, để giải trình
    token_vao: int = 0
    token_ra: int = 0
    token_cache_hit: int = 0
    thoi_gian_s: float = 0.0


# Lược đồ JSON ép nhà cung cấp trả đúng cấu trúc. Dùng cho tool use /
# structured output — KHÔNG parse văn bản tự do.
LUOC_DO_KE_HOACH: dict[str, Any] = {
    "type": "object",
    "properties": {
        "selected_candidate_id": {
            "type": "string",
            "description": "id của phương án được chọn, PHẢI nằm trong danh sách đưa vào",
        },
        "action_plan": {
            "type": "array",
            "items": {"type": "string"},
            "description": "diễn giải từng bước, chỉ để hiển thị",
        },
        "cutoff_aircraft": {
            "type": "array",
            "items": {"type": "string"},
            "description": "các callsign bị cắt khỏi thứ tự hiện tại",
        },
        "reasoning_vi": {
            "type": "string",
            "description": "lý do chọn, bằng tiếng Việt, cho kiểm soát viên đọc",
        },
    },
    "required": ["selected_candidate_id", "reasoning_vi"],
}


class BaseAI(Protocol):
    """Mọi nhà cung cấp AI phải cài giao diện này."""

    ten: str

    def kha_dung(self) -> bool:
        """True nếu gọi được ngay (đủ khoá, đủ gói). Không được ném lỗi."""
        ...

    def chon_phuong_an(
        self,
        tinh_huong: TinhHuong,
        phuong_an: tuple[PhuongAn, ...],
        chien_luoc: bool = False,
    ) -> KeHoachAi:
        """Chọn một phương án. Ném `LoiAiKhongKhaDung` nếu không gọi được.

        `chien_luoc=True` dùng tầng model mạnh hơn (sự kiện chiến lược: đổi đầu
        đường CHC, hiệp đồng, FUA); mặc định dùng tầng nhanh để lọc/xếp hạng.
        """
        ...


class NhaCungCapRong:
    """Nhà cung cấp mặc định: KHÔNG làm gì.

    Đây là giá trị mặc định có chủ đích. Khi chưa cấu hình AI, chế độ
    `HYBRID_AI` phải chạy y hệt `RULE_ONLY` chứ không được sập hay treo.
    """

    ten = "KHONG_CAU_HINH"

    def kha_dung(self) -> bool:
        return False

    def chon_phuong_an(
        self,
        tinh_huong: TinhHuong,
        phuong_an: tuple[PhuongAn, ...],
        chien_luoc: bool = False,
    ) -> KeHoachAi:
        raise LoiAiKhongKhaDung(
            "Chưa cấu hình nhà cung cấp AI. Đặt ANTHROPIC_API_KEY trong .env "
            "rồi bật lại chế độ HYBRID_AI."
        )
