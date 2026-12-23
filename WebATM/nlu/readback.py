"""Tầng 4 — sinh câu ĐỌC LẠI (readback) để người dùng xác nhận.

Tầng này KHÔNG gửi lệnh đi. Nó chỉ dựng câu readback chuẩn ICAO và gom các cảnh
báo của lớp kiểm chứng lại để người dùng thấy trước hậu quả — đặc biệt là các
cảnh báo tắt VNAV/LNAV và chiều quay không tới được engine. Việc gửi lệnh chỉ
xảy ra sau khi người dùng xác nhận qua `POST /api/nlu/confirm`.

Hai loại văn bản, cố ý khác ngôn ngữ vì khác mục đích:
  * `Readback.text`     — thoại TIẾNG ANH theo Annex 10, thứ đọc lên tần số.
  * `Readback.warnings` — giải thích hậu quả bằng TIẾNG VIỆT, để hiểu chứ không
    phải để phát.

Quy ước đọc số theo Annex 10: hướng và mực bay đọc rời từng chữ số
("heading two three four", "flight level zero niner zero"), tốc độ đọc theo số
đếm kèm đơn vị ("180 knots").
"""

from __future__ import annotations

from collections.abc import Sequence

from .lexicon import digits_to_words
from .schema import Readback, ValidatedCommand, Verb

_TURN = {"left": "turn left", "right": "turn right"}
_VERTICAL = {"climb": "climb to", "descend": "descend to", "maintain": "maintain"}
_ADJUST = {"reduce": "reduce", "increase": "increase", "maintain": "maintain"}


def _hdg_phrase(params: dict) -> str:
    heading = int(params["heading_deg"])
    digits = f"{heading % 360:03d}" if heading != 360 else "360"
    turn = params.get("turn")
    lead = _TURN.get(turn, "fly") if turn else "fly"
    return f"{lead} heading {digits_to_words(digits)}"


def _alt_phrase(params: dict) -> str:
    vertical = _VERTICAL.get(params.get("vertical"), "maintain")
    if params.get("flight_level") is not None:
        digits = f"{int(params['flight_level']):03d}"
        return f"{vertical} flight level {digits_to_words(digits)}"
    return f"{vertical} {int(params['altitude_ft'])} feet"


def _spd_phrase(params: dict) -> str:
    adjust = _ADJUST.get(params.get("adjust"), "adjust")
    return f"{adjust} speed {int(params['speed_kt'])} knots"


def _dct_phrase(params: dict) -> str:
    return f"direct {params['fix']}"


_BUILDERS = {
    Verb.HDG: _hdg_phrase,
    Verb.ALT: _alt_phrase,
    Verb.SPD: _spd_phrase,
    Verb.DCT: _dct_phrase,
}


def phrase_for(command: ValidatedCommand) -> str:
    """Cụm readback (không kèm số hiệu) cho một lệnh đã kiểm chứng."""
    return _BUILDERS[command.intent.verb](command.intent.params)


def build(commands: Sequence[ValidatedCommand]) -> Readback | None:
    """Gộp các lệnh của cùng một lượt thành một câu readback.

    Trả về None nếu không có lệnh nào hợp lệ — không bao giờ sinh readback cho
    một lệnh đã bị từ chối, vì người dùng xác nhận readback là xác nhận GỬI.
    """
    valid = [c for c in commands if c.ok]
    if not valid:
        return None

    callsign = valid[0].intent.callsign
    parts = [phrase_for(command) for command in valid]

    warnings: list[str] = []
    seen: set[str] = set()
    for command in valid:
        for issue in command.warnings:
            if issue.code not in seen:
                seen.add(issue.code)
                warnings.append(issue.message)

    return Readback(text=f"{callsign}, " + ", ".join(parts) + ".", warnings=warnings)
