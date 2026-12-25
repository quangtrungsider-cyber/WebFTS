"""Bảng mẫu thoại của bộ phân tích tất định — phần DỮ LIỆU của tầng 1.

Tách khỏi `grammar.py` để tệp đó chỉ còn phần *lắp ráp* (dò số hiệu, che đoạn đã
khớp, gộp mệnh đề, phát hiện mâu thuẫn), còn "nói thế nào thì ra lệnh gì" nằm
gọn ở đây: thêm một cách nói mới là thêm một dòng trong `PATTERNS`, không phải
sửa bộ phân tích.

Mọi mẫu chạy trên văn bản ĐÃ chuẩn hoá bởi `lexicon.normalize()`: viết hoa, bỏ
dấu câu (trừ dấu thập phân giữa hai chữ số), số đọc rời đã gộp thành chữ số.

Thứ tự trong `PATTERNS` có ý nghĩa: mẫu đặc trưng hơn đứng trước để không bị mẫu
tổng quát nuốt mất. `grammar._collect_matches` còn loại khớp chồng lấn bằng cách
giữ khớp DÀI hơn tại cùng vị trí bắt đầu.
"""

from __future__ import annotations

import re
from typing import Any

from .ground import GROUND_BARE_KEYWORDS, GROUND_PATTERNS
from .schema import Verb

# ---------------------------------------------------------------------------
# Từ điển phụ trợ
# ---------------------------------------------------------------------------

TURN = {"LEFT": "left", "RIGHT": "right"}
VERTICAL = {
    "DESCEND": "descend",
    "DESCENT": "descend",
    "CLIMB": "climb",
    "MAINTAIN": "maintain",
}
ADJUST = {
    "REDUCE": "reduce",
    "INCREASE": "increase",
    "MAINTAIN": "maintain",
    "ADJUST": "maintain",
}
#: Chiều lên/xuống của riêng lệnh VS. Không gộp với `VERTICAL` vì "maintain"
#: không có nghĩa với một tốc độ lên/xuống.
RATE_DIRECTION = {
    "CLIMB": "climb",
    "DESCEND": "descend",
    "DESCENT": "descend",
}

#: Đuôi đơn vị của tốc độ lên/xuống.
_FPM_UNIT = r"(?:FEET\s+PER\s+MINUTE|FOOT\s+PER\s+MINUTE|FEET\s+A\s+MINUTE|FPM)"


def _norm_key(value: str | None) -> str | None:
    return re.sub(r"\s+", " ", value).strip() if value else None


def _opt(m: re.Match[str], name: str) -> str | None:
    return _norm_key(m.groupdict().get(name))


# ---------------------------------------------------------------------------
# Bộ dựng tham số
# ---------------------------------------------------------------------------


def _hdg_params(m: re.Match[str]) -> dict[str, Any]:
    return {
        "heading_deg": int(m.group("val")),
        "turn": TURN.get(_opt(m, "turn") or ""),
    }


def _alt_fl_params(m: re.Match[str]) -> dict[str, Any]:
    return {
        "flight_level": int(m.group("fl")),
        "altitude_ft": None,
        "vertical": VERTICAL.get(_opt(m, "vert") or ""),
    }


def _alt_ft_params(m: re.Match[str]) -> dict[str, Any]:
    return {
        "flight_level": None,
        "altitude_ft": int(m.group("ft")),
        "vertical": VERTICAL.get(_opt(m, "vert") or ""),
    }


def _spd_params(m: re.Match[str]) -> dict[str, Any]:
    return {
        "speed_kt": int(m.group("val")),
        "adjust": ADJUST.get(_opt(m, "adj") or ""),
    }


def _dct_params(m: re.Match[str]) -> dict[str, Any]:
    return {"fix": m.group("fix")}


def _vs_params(m: re.Match[str]) -> dict[str, Any]:
    """Tốc độ lên/xuống luôn lưu DƯƠNG, chiều nằm ở `direction`.

    Lý do: engine BỎ QUA dấu của tham số `VS` — chiều lên/xuống được lấy từ
    chênh lệch giữa độ cao ấn định và độ cao hiện tại (`traffic.py`:
    ``target_vs = swaltsel * sign(delta_alt) * |ap.vs|``). Đo headless: phát
    `VS +3000` và `VS -3000` cho hai tàu bay đang cùng hạ độ cao thì vết bay
    GIỐNG HỆT nhau. Giữ dấu trong tham số chỉ tạo ảo giác là nó có tác dụng.
    """
    raw = _opt(m, "dir1") or _opt(m, "dir2") or ""
    return {
        "vertical_speed_fpm": abs(int(m.group("val"))),
        "direction": RATE_DIRECTION.get(raw),
    }


def _com_params(m: re.Match[str]) -> dict[str, Any]:
    facility = _opt(m, "fac")
    freq = m.groupdict().get("freq")
    return {
        "facility": facility or None,
        "frequency_mhz": float(freq) if freq else None,
    }


# ---------------------------------------------------------------------------
# Bảng mẫu
# ---------------------------------------------------------------------------

PATTERNS: tuple[tuple[Verb, re.Pattern[str], Any], ...] = (
    # --- HDG -------------------------------------------------------------
    (
        Verb.HDG,
        re.compile(
            r"\b(?:TURN\s+)?(?:(?P<turn>LEFT|RIGHT)\s+)?(?:TURN\s+)?(?:FLY\s+)?"
            r"(?:HEADING|HDG)\s+(?P<val>\d{1,3})\b"
        ),
        _hdg_params,
    ),
    # --- VS: phải đứng TRƯỚC các mẫu ALT, nếu không "descend 2000 feet per
    #     minute" bị mẫu ALT theo bộ đọc thành "hạ xuống 2000 ft". -----------
    (
        Verb.VS,
        re.compile(
            r"\bRATE\s+OF\s+(?P<dir1>CLIMB|DESCENT|DESCEND)\s+(?:TO\s+)?"
            rf"(?P<val>\d{{3,5}})\s*{_FPM_UNIT}?"
        ),
        _vs_params,
    ),
    (
        Verb.VS,
        re.compile(
            r"\b(?:(?P<dir2>CLIMB|DESCEND|DESCENT)\s+)?(?:AT\s+)?"
            rf"(?P<val>\d{{3,5}})\s*{_FPM_UNIT}"
        ),
        _vs_params,
    ),
    # --- ALT --------------------------------------------------------------
    (
        Verb.ALT,
        re.compile(
            r"\b(?:(?P<vert>DESCEND|DESCENT|CLIMB|MAINTAIN)\s+)?"
            r"(?:AND\s+MAINTAIN\s+)?(?:TO\s+)?"
            r"(?:FLIGHT\s+LEVEL|FLIGHTLEVEL|FL)\s*(?P<fl>\d{2,3})\b"
        ),
        _alt_fl_params,
    ),
    (
        Verb.ALT,
        re.compile(
            r"\b(?P<vert>DESCEND|DESCENT|CLIMB|MAINTAIN)\s+(?:AND\s+MAINTAIN\s+)?"
            rf"(?:TO\s+)?(?P<ft>\d{{3,5}})\s*(?:FEET|FT)\b(?!\s*(?:PER|A)\s+MINUTE)"
        ),
        _alt_ft_params,
    ),
    # --- SPD --------------------------------------------------------------
    (
        Verb.SPD,
        re.compile(
            r"\b(?:(?P<adj>REDUCE|INCREASE|MAINTAIN|ADJUST)\s+)?SPEED\s+(?:TO\s+)?"
            r"(?P<val>\d{2,3})\s*(?:KNOTS|KNOT|KTS|KT)?\b"
        ),
        _spd_params,
    ),
    (
        Verb.SPD,
        re.compile(
            r"\b(?P<adj>REDUCE|INCREASE)\s+(?:SPEED\s+)?(?:TO\s+)?"
            r"(?P<val>\d{2,3})\s*(?:KNOTS|KNOT|KTS|KT)\b"
        ),
        _spd_params,
    ),
    # --- DCT --------------------------------------------------------------
    (
        Verb.DCT,
        re.compile(
            r"\b(?:PROCEED\s+|CLEARED\s+|ROUTE\s+)?DIRECT(?:\s+TO)?\s+"
            r"(?P<fix>[A-Z][A-Z0-9]{1,5})\b"
        ),
        _dct_params,
    ),
    # --- COM: tên cơ sở lười (non-greedy) để không nuốt luôn tần số. Phần
    #     nguyên của tần số bám đúng dải thoại VHF 118–136 MHz, nếu bắt rộng hơn
    #     thì một trị số tốc độ 3 chữ số cũng lọt vào đây. Cố ý KHÔNG nhận động
    #     từ "call": "call sign" sẽ bị đọc thành "chuyển sang cơ sở SIGN". ------
    (
        Verb.COM,
        re.compile(
            r"\b(?:CONTACT|MONITOR)\s+(?P<fac>[A-Z][A-Z ]{2,40}?)?\s*"
            r"(?:ON\s+)?(?:FREQUENCY\s+)?"
            r"(?P<freq>1(?:1[89]|2\d|3[0-6])(?:\.\d{1,3})?)\b"
        ),
        _com_params,
    ),
    (
        Verb.COM,
        re.compile(r"\b(?:CONTACT|MONITOR)\s+(?P<fac>[A-Z][A-Z ]{2,40}?)\s*$"),
        _com_params,
    ),
    # --- Nhóm tại sân / mặt đất ------------------------------------------
    # Đặt CUỐI bảng có chủ ý: nhóm này toàn mẫu dài và đặc trưng (có từ khoá
    # riêng như TAKE OFF, LINE UP, VACATE), nên không có nguy cơ nuốt mất mẫu
    # của nhóm đường dài; ngược lại, để trước thì mẫu "CONTINUE APPROACH RWY20L"
    # có thể tranh chấp vị trí với các mẫu ALT/SPD ở ngay sau nó trong cùng câu.
    *GROUND_PATTERNS,
)

#: Từ khoá "trần" — có mặt nghĩa là người dùng ĐỊNH ra lệnh đó nhưng thiếu trị
#: số. Dùng để trả về "mơ hồ / thiếu giá trị" thay vì đẩy sang LLM đoán mò.
BARE_KEYWORDS: tuple[tuple[Verb, re.Pattern[str]], ...] = (
    (Verb.HDG, re.compile(r"\b(?:HEADING|HDG)\b")),
    (Verb.ALT, re.compile(r"\b(?:FLIGHT\s+LEVEL|FL|DESCEND|DESCENT|CLIMB)\b")),
    (Verb.SPD, re.compile(r"\b(?:SPEED)\b")),
    (Verb.DCT, re.compile(r"\b(?:DIRECT)\b")),
    (Verb.VS, re.compile(rf"\b(?:EXPEDITE|RATE\s+OF\s+\w+|{_FPM_UNIT})\b")),
    (Verb.COM, re.compile(r"\b(?:CONTACT|MONITOR\s+FREQUENCY|FREQUENCY)\b")),
    *GROUND_BARE_KEYWORDS,
)

# ---------------------------------------------------------------------------
# Hai cấu trúc KHÔNG phải động từ
# ---------------------------------------------------------------------------

#: Vòng chờ. Engine KHÔNG có lệnh vòng chờ (xem `rules_advanced`), nên mẫu này
#: chỉ để nhận ra ý định rồi từ chối kèm lý do, thay vì trả về "không hiểu".
#: `(?!…)` loại ba cách nói MẶT ĐẤT bắt đầu bằng cùng chữ "hold": "hold short",
#: "hold position" và "holding point" (xem `ground.py`). Thiếu nó thì một câu
#: mặt đất chưa đủ tham số — ví dụ "hold short" không nêu điểm — sẽ bị chặn ở
#: nhánh vòng chờ (`parse()` xét vòng chờ TRƯỚC mọi thứ khác) và kiểm soát viên
#: nhận được một lý do từ chối hoàn toàn sai: "engine không có vòng chờ", trong
#: khi lỗi thật chỉ là thiếu tên điểm chờ.
HOLDING_RE = re.compile(
    r"\b(?:ENTER\s+(?:THE\s+)?)?HOLD(?:ING)?\b(?!\s+(?:SHORT|POS|POINT))"
    r"(?:\s+(?:PATTERN|AS\s+PUBLISHED))?"
    r"(?:\s+(?:AT|OVER|ABOVE)\s+(?P<fix>[A-Z][A-Z0-9]{1,5}))?"
)

#: Mệnh đề điều kiện "sau khi qua <điểm>". Bắt cả dạng rút gọn "passing X" vì
#: thoại thật hay bỏ "after".
CONDITION_RE = re.compile(
    r"\b(?:AFTER\s+PASSING|WHEN\s+PASSING|AFTER|PASSING)\s+"
    r"(?P<fix>[A-Z][A-Z0-9]{1,5})\b"
)
