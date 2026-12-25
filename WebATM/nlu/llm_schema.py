"""Giao kèo của tầng 2: câu nhắc hệ thống + lược đồ JSON mà mô hình phải theo.

Tách khỏi `llm.py` (phần gọi nhà cung cấp) và khỏi `schema.py` (phần kiểu dữ
liệu dùng chung) vì đây là thứ **duy nhất** phải sửa khi tập huấn lệnh đổi, và
vì cả hai tệp kia đều đã sát trần 500 dòng của dự án.

Lược đồ cố ý "phẳng": mọi tham số nằm cùng một mức, trường không dùng để null.
Lược đồ hợp lệ cho structured output không hỗ trợ ràng buộc theo nhánh
(if/then), nên ràng buộc theo từng `verb` được kiểm bằng mã ở `llm.py` chứ
không giao cho mô hình tự giữ. Mô hình chỉ được xuất **ý định**; TUYỆT ĐỐI
không xuất chuỗi lệnh engine.
"""

from __future__ import annotations

from typing import Any

SYSTEM_PROMPT = """\
Bạn là bộ trích xuất ý định huấn lệnh không lưu (ATC) cho hệ mô phỏng WebFTS.

NHIỆM VỤ: đọc một câu huấn lệnh TIẾNG ANH (thoại vô tuyến ICAO) và trả về ý
định dưới dạng JSON đúng lược đồ đã cho. KHÔNG trả lời gì khác ngoài JSON.

CHỈ ĐƯỢC dùng sáu loại lệnh sau:
  HDG - đổi hướng bay (heading, độ)
  ALT - đổi độ cao / mực bay (flight level hoặc feet); có thể kèm tốc độ
        lên/xuống ở trường vertical_speed_fpm
  SPD - đổi tốc độ (knot)
  DCT - bay thẳng tới một điểm trọng yếu (direct to fix)
  VS  - CHỈ đổi tốc độ lên/xuống, không kèm mực bay mới
  COM - chuyển tần số / chuyển liên lạc sang cơ sở khác

QUY TẮC BẮT BUỘC:
- TUYỆT ĐỐI không sinh chuỗi lệnh engine (ví dụ "HDG VJC890 234"). Chỉ điền
  các trường ý định trong lược đồ.
- Nếu câu nói yêu cầu bất cứ điều gì ngoài sáu lệnh trên (tạo/xoá tàu bay,
  dịch chuyển tàu bay, nạp lại kịch bản, đổi tốc độ mô phỏng, đặt điểm mới,
  huỷ đường bay, VÀO VÒNG CHỜ/holding...), đặt understood=false và nêu lý do.
- Nếu câu nói thiếu số hiệu tàu bay, thiếu trị số, hoặc có thể hiểu theo nhiều
  cách, đặt understood=false và nêu rõ chỗ mơ hồ. KHÔNG được đoán.
- Không tự quy đổi đơn vị. Mực bay điền vào flight_level, độ cao theo bộ điền
  vào altitude_ft; chỉ điền MỘT trong hai.
- Câu nói vừa cho mực bay vừa cho tốc độ lên/xuống ("descend flight level 200,
  rate of descent 1500 feet per minute") là MỘT lệnh ALT với
  vertical_speed_fpm = 1500, KHÔNG phải hai lệnh.
- Huấn lệnh điều kiện "after passing <điểm> …" điền tên điểm vào at_fix của
  chính lệnh bị trì hoãn. Chỉ HDG/ALT/SPD/DCT mới nhận at_fix.
- Một câu có thể chứa nhiều mệnh đề cho CÙNG MỘT tàu bay ("descend flight
  level 200 speed 250"): trả về nhiều phần tử trong commands.
- Trường không dùng phải để null.
- Số hiệu tàu bay viết hoa, liền, không dấu cách (VJC890).

Danh sách tàu bay đang có trong phiên mô phỏng được cung cấp để bạn khớp đúng
số hiệu; nếu câu nói nhắc tới một tàu bay không có trong danh sách, cứ điền số
hiệu nghe được — lớp kiểm chứng phía sau sẽ xử lý.
"""


def _nullable(*types: str, **extra: Any) -> dict[str, Any]:
    """Trường có thể để null — dạng `anyOf` mà structured output chấp nhận."""
    return {"anyOf": [{"type": t} for t in types] + [{"type": "null"}], **extra}


def _enum_or_null(*values: str) -> dict[str, Any]:
    return {
        "anyOf": [{"type": "string", "enum": list(values)}, {"type": "null"}]
    }


#: Lược đồ nghiêm ngặt cho đầu ra của LLM.
LLM_INTENT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "understood": {
            "type": "boolean",
            "description": "true nếu câu nói là một huấn lệnh thuộc tập cho phép.",
        },
        "reason": {
            "type": "string",
            "description": "Nếu understood=false: lý do ngắn gọn, tiếng Việt.",
        },
        "commands": {
            "type": "array",
            "description": "Danh sách ý định trích được; rỗng nếu understood=false.",
            "items": {
                "type": "object",
                "properties": {
                    "verb": {
                        "type": "string",
                        "enum": ["HDG", "ALT", "SPD", "DCT", "VS", "COM"],
                    },
                    "callsign": {
                        "type": "string",
                        "description": "Số hiệu tàu bay viết hoa, ví dụ VJC890.",
                    },
                    "heading_deg": _nullable(
                        "integer", description="Chỉ cho HDG."
                    ),
                    "turn": _enum_or_null("left", "right"),
                    "flight_level": _nullable(
                        "integer", description="Chỉ cho ALT, đơn vị mực bay (FL)."
                    ),
                    "altitude_ft": _nullable(
                        "integer", description="Chỉ cho ALT, đơn vị bộ (ft)."
                    ),
                    "vertical": _enum_or_null("climb", "descend", "maintain"),
                    "speed_kt": _nullable(
                        "integer", description="Chỉ cho SPD, đơn vị knot."
                    ),
                    "adjust": _enum_or_null("reduce", "increase", "maintain"),
                    "fix": _nullable(
                        "string", description="Chỉ cho DCT: tên điểm trọng yếu."
                    ),
                    "vertical_speed_fpm": _nullable(
                        "integer",
                        description="Tốc độ lên/xuống (ft/phút, luôn DƯƠNG)."
                        " Dùng cho ALT (kèm mực bay) hoặc VS (đứng một mình).",
                    ),
                    "direction": _enum_or_null("climb", "descend"),
                    "facility": _nullable(
                        "string",
                        description="Chỉ cho COM: tên cơ sở nhận liên lạc,"
                        " ví dụ HO CHI MINH CONTROL.",
                    ),
                    "frequency_mhz": _nullable(
                        "number", description="Chỉ cho COM: tần số, đơn vị MHz."
                    ),
                    "at_fix": _nullable(
                        "string",
                        description="Huấn lệnh điều kiện: tên điểm mà sau khi"
                        " qua đó lệnh này mới có hiệu lực.",
                    ),
                },
                "required": [
                    "verb",
                    "callsign",
                    "heading_deg",
                    "turn",
                    "flight_level",
                    "altitude_ft",
                    "vertical",
                    "speed_kt",
                    "adjust",
                    "fix",
                    "vertical_speed_fpm",
                    "direction",
                    "facility",
                    "frequency_mhz",
                    "at_fix",
                ],
                "additionalProperties": False,
            },
        },
    },
    "required": ["understood", "reason", "commands"],
    "additionalProperties": False,
}
