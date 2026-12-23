"""Tầng 4 — sinh câu ĐỌC LẠI (readback) để người dùng xác nhận.

Tầng này KHÔNG gửi lệnh đi. Nó chỉ dựng câu readback chuẩn ICAO (song ngữ) và
gom các cảnh báo của lớp kiểm chứng lại để người dùng thấy trước hậu quả — đặc
biệt là các cảnh báo tắt VNAV/LNAV. Việc gửi lệnh chỉ xảy ra sau khi người dùng
xác nhận qua `POST /api/nlu/confirm`.

Quy ước đọc số theo Annex 10: hướng và mực bay đọc rời từng chữ số
("heading two three four", "flight level zero niner zero"), tốc độ đọc theo số
đếm kèm đơn vị ("180 knots").
"""

from __future__ import annotations

from collections.abc import Sequence

from .lexicon import digits_to_words
from .schema import Readback, ValidatedCommand, Verb

_TURN_VI = {"left": "rẽ trái", "right": "rẽ phải"}
_TURN_EN = {"left": "turn left", "right": "turn right"}

_VERTICAL_VI = {"climb": "lên", "descend": "hạ xuống", "maintain": "giữ"}
_VERTICAL_EN = {"climb": "climb to", "descend": "descend to", "maintain": "maintain"}

_ADJUST_VI = {"reduce": "giảm", "increase": "tăng", "maintain": "giữ"}
_ADJUST_EN = {"reduce": "reduce", "increase": "increase", "maintain": "maintain"}


def _hdg_phrases(params: dict) -> tuple[str, str]:
    heading = int(params["heading_deg"])
    digits = f"{heading % 360:03d}" if heading != 360 else "360"
    turn = params.get("turn")
    vi = f"{_TURN_VI[turn]} hướng {digits}" if turn in _TURN_VI else f"bay hướng {digits}"
    spoken = digits_to_words(digits, "en")
    en = (
        f"{_TURN_EN[turn]} heading {spoken}"
        if turn in _TURN_EN
        else f"fly heading {spoken}"
    )
    return vi, en


def _alt_phrases(params: dict) -> tuple[str, str]:
    vertical = params.get("vertical")
    if params.get("flight_level") is not None:
        digits = f"{int(params['flight_level']):03d}"
        vi_core = f"mực bay {digits}"
        en_core = f"flight level {digits_to_words(digits, 'en')}"
    else:
        feet = int(params["altitude_ft"])
        vi_core = f"độ cao {feet:,} bộ".replace(",", ".")
        en_core = f"{feet} feet"
    vi = f"{_VERTICAL_VI.get(vertical, 'giữ')} {vi_core}"
    en = f"{_VERTICAL_EN.get(vertical, 'maintain')} {en_core}"
    return vi, en


def _spd_phrases(params: dict) -> tuple[str, str]:
    speed = int(params["speed_kt"])
    adjust = params.get("adjust")
    vi = f"{_ADJUST_VI.get(adjust, 'điều chỉnh')} tốc độ {speed} hải lý/giờ"
    en = f"{_ADJUST_EN.get(adjust, 'adjust')} speed {speed} knots"
    return vi, en


def _dct_phrases(params: dict) -> tuple[str, str]:
    fix = params["fix"]
    return f"bay thẳng {fix}", f"direct {fix}"


_BUILDERS = {
    Verb.HDG: _hdg_phrases,
    Verb.ALT: _alt_phrases,
    Verb.SPD: _spd_phrases,
    Verb.DCT: _dct_phrases,
}


def phrases_for(command: ValidatedCommand) -> tuple[str, str]:
    """Cụm readback (không kèm số hiệu) cho một lệnh đã kiểm chứng."""
    builder = _BUILDERS[command.intent.verb]
    return builder(command.intent.params)


def build(commands: Sequence[ValidatedCommand]) -> Readback | None:
    """Gộp các lệnh của cùng một lượt thành một câu readback song ngữ.

    Trả về None nếu không có lệnh nào hợp lệ — không bao giờ sinh readback cho
    một lệnh đã bị từ chối, vì người dùng xác nhận readback là xác nhận GỬI.
    """
    valid = [c for c in commands if c.ok]
    if not valid:
        return None

    callsign = valid[0].intent.callsign
    vi_parts: list[str] = []
    en_parts: list[str] = []
    for command in valid:
        vi, en = phrases_for(command)
        vi_parts.append(vi)
        en_parts.append(en)

    warnings: list[str] = []
    seen: set[str] = set()
    for command in valid:
        for issue in command.warnings:
            if issue.code not in seen:
                seen.add(issue.code)
                warnings.append(issue.message)

    return Readback(
        vi=f"{callsign}, " + ", ".join(vi_parts) + ".",
        en=f"{callsign}, " + ", ".join(en_parts) + ".",
        warnings=warnings,
    )
