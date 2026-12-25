"""Tầng 4 — sinh câu ĐỌC LẠI (readback) để người dùng xác nhận.

Tầng này KHÔNG gửi lệnh đi. Nó chỉ dựng câu readback chuẩn ICAO và gom các cảnh
báo của lớp kiểm chứng lại để người dùng thấy trước hậu quả — đặc biệt là các
cảnh báo tắt VNAV/LNAV, chiều quay không tới được engine, huấn lệnh điều kiện bật
lại dẫn đường ngang, và huấn lệnh chuyển tần số KHÔNG có tác dụng nào. Việc gửi
lệnh chỉ xảy ra sau khi người dùng xác nhận qua `POST /api/nlu/confirm`.

Hai loại văn bản, cố ý khác ngôn ngữ vì khác mục đích:
  * `Readback.text`     — thoại TIẾNG ANH theo Annex 10, thứ đọc lên tần số.
  * `Readback.warnings` — giải thích hậu quả bằng TIẾNG VIỆT, để hiểu chứ không
    phải để phát.

Quy ước đọc số theo Annex 10: hướng, mực bay và tần số đọc rời từng chữ số
("heading two three four", "flight level zero niner zero", "one two five decimal
five"), tốc độ và tốc độ lên/xuống đọc theo số đếm kèm đơn vị ("180 knots",
"1500 feet per minute").
"""

from __future__ import annotations

from collections.abc import Sequence

from .ground_rules import READBACK_BUILDERS
from .lexicon import digits_to_words
from .schema import Readback, ValidatedCommand, Verb

_TURN = {"left": "turn left", "right": "turn right"}
_VERTICAL = {"climb": "climb to", "descend": "descend to", "maintain": "maintain"}
_ADJUST = {"reduce": "reduce", "increase": "increase", "maintain": "maintain"}
_RATE_NOUN = {"climb": "rate of climb", "descend": "rate of descent"}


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
        phrase = f"{vertical} flight level {digits_to_words(digits)}"
    else:
        phrase = f"{vertical} {int(params['altitude_ft'])} feet"
    rate = params.get("vertical_speed_fpm")
    if rate is not None:
        noun = _RATE_NOUN.get(params.get("vertical"), "rate")
        phrase += f", {noun} {abs(int(rate))} feet per minute"
    return phrase


def _spd_phrase(params: dict) -> str:
    adjust = _ADJUST.get(params.get("adjust"), "adjust")
    return f"{adjust} speed {int(params['speed_kt'])} knots"


def _dct_phrase(params: dict) -> str:
    return f"direct {params['fix']}"


def _vs_phrase(params: dict) -> str:
    direction = params.get("direction")
    lead = "descend" if direction == "descend" else "climb"
    rate = abs(int(params["vertical_speed_fpm"]))
    return f"{lead} at {rate} feet per minute"


def frequency_words(mhz: float) -> str:
    """Tần số đọc rời từng chữ số theo Annex 10: 125.5 -> 'one two five decimal
    five'. Bỏ số 0 vô nghĩa ở cuối (125.500 -> 125.5) đúng như thoại thật."""
    text = f"{float(mhz):.3f}".rstrip("0").rstrip(".")
    whole, _, frac = text.partition(".")
    words = digits_to_words(whole)
    if frac:
        words += " decimal " + digits_to_words(frac)
    return words


def _com_phrase(params: dict) -> str:
    facility = params.get("facility")
    freq = params.get("frequency_mhz")
    parts = ["contact"]
    if facility:
        parts.append(str(facility).lower())
    if freq is not None:
        parts.append(f"on {frequency_words(freq)}")
    return " ".join(parts)


_BUILDERS = {
    Verb.HDG: _hdg_phrase,
    Verb.ALT: _alt_phrase,
    Verb.SPD: _spd_phrase,
    Verb.DCT: _dct_phrase,
    Verb.VS: _vs_phrase,
    Verb.COM: _com_phrase,
    # Nhóm tại sân/mặt đất dựng câu readback ở `ground_rules.py`, cùng chỗ với
    # luật kiểm chứng của nó — xem phần đầu tệp đó để biết vì sao gom lại.
    **READBACK_BUILDERS,
}


def phrase_for(command: ValidatedCommand) -> str:
    """Cụm readback (không kèm số hiệu, không kèm mệnh đề điều kiện)."""
    return _BUILDERS[command.intent.verb](command.intent.params)


def build(commands: Sequence[ValidatedCommand]) -> Readback | None:
    """Gộp các lệnh của cùng một lượt thành một câu readback.

    Trả về None nếu không có lệnh nào hợp lệ — không bao giờ sinh readback cho
    một lệnh đã bị từ chối, vì người dùng xác nhận readback là xác nhận GỬI.

    Mệnh đề điều kiện được rút ra trước: nếu mọi mệnh đề cùng chờ một điểm thì
    đọc "after passing X" MỘT lần ở đầu câu, đúng như thoại thật; nếu chỉ một
    phần mệnh đề bị trì hoãn thì từng mệnh đề mang tiền tố riêng, nếu không câu
    đọc lại sẽ nói sai phạm vi của điều kiện.
    """
    valid = [c for c in commands if c.ok]
    if not valid:
        return None

    callsign = valid[0].intent.callsign
    fixes = [c.intent.params.get("at_fix") or None for c in valid]
    phrases = [phrase_for(command) for command in valid]

    if len(set(fixes)) == 1 and fixes[0]:
        body = f"after passing {fixes[0]}, " + ", ".join(phrases)
    else:
        body = ", ".join(
            f"after passing {fix}, {phrase}" if fix else phrase
            for fix, phrase in zip(fixes, phrases, strict=True)
        )

    warnings: list[str] = []
    seen: set[str] = set()
    for command in valid:
        for issue in command.warnings:
            if issue.code not in seen:
                seen.add(issue.code)
                warnings.append(issue.message)

    return Readback(text=f"{callsign}, {body}.", warnings=warnings)
