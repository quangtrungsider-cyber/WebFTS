"""Lớp AI Supervisor của plugin KSVKL ảo.

Mặc định KHÔNG hoạt động: `NhaCungCapRong` được dùng khi chưa cấu hình, và chế
độ `HYBRID_AI` khi đó chạy y hệt `RULE_ONLY`. Đây là lựa chọn có chủ đích —
thiếu cấu hình AI là trạng thái hợp lệ của một bản cài chưa chuẩn bị xong,
không phải lỗi làm sập mô phỏng.
"""

from .base_ai import (
    LUOC_DO_KE_HOACH,
    BaseAI,
    KeHoachAi,
    LoiAiKhongKhaDung,
    NhaCungCapRong,
    PhuongAn,
    TinhHuong,
)
from .safety_guardrail import KetQuaChan, LopChanAnToan

__all__ = [
    "LUOC_DO_KE_HOACH",
    "BaseAI",
    "KeHoachAi",
    "KetQuaChan",
    "LoiAiKhongKhaDung",
    "LopChanAnToan",
    "NhaCungCapRong",
    "PhuongAn",
    "TinhHuong",
]
