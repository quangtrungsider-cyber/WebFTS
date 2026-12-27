"""Nhóm huấn lệnh tại sân / mặt đất — phần KIỂM CHỨNG và CÂU ĐỌC LẠI.

Tách khỏi `ground.py` (phần nhận dạng: bảng mẫu thoại + bộ dựng tham số) để cả
hai tệp nằm dưới trần 500 dòng của dự án. Đường cắt không tuỳ tiện: `ground.py`
trả lời "nghe thấy gì", tệp này trả lời "có cho phép không và đọc lại thế nào" —
thêm một cách nói mới thì chỉ sửa tệp kia, thêm một luật khai thác mới thì chỉ
sửa tệp này.

Cơ sở đo đạc của cả nhóm (vì sao không lệnh nào sinh chuỗi lệnh engine) ghi ở
đầu `ground.py`; số đo nằm ở `tests/test_nlu_headless_ground.py`.
"""

from __future__ import annotations

import re
from typing import Any

from .lexicon import digits_to_words
from .schema import Issue, Verb, error, warning

# ---------------------------------------------------------------------------
# Kiểm chứng
# ---------------------------------------------------------------------------

GROUND_ADVISORY = (
    "Engine Vatm-Engine KHÔNG thực hiện được huấn lệnh tại sân/mặt đất: đã rà"
    " toàn bộ 206 lệnh của engine, không có lệnh nào cho cất cánh, hạ cánh, vào"
    " vị trí, lăn, thoát ly hay chờ ngoài đường CHC. Lệnh `TAXI` của engine là"
    " công tắc TOÀN CỤC của plugin AREA (`TAXI ON/OFF`, kiểu tham số bool), không"
    " phải huấn lệnh lăn — đo headless: `TAXI <tàu bay> E` bị engine ném"
    " ArgumentError và toàn bộ trạng thái điều khiển không đổi. Lệnh `TAXION`"
    " theo tàu bay thì có nhưng chỉ nhận tốc độ và chiều dài, KHÔNG mang được tên"
    " đường lăn. Huấn lệnh này vì vậy chỉ được GHI NHẬN để luyện thoại: tàu bay"
    " SẼ KHÔNG chuyển động và KHÔNG có lệnh nào được gửi xuống engine."
)

#: Dải số hiệu đường CHC hợp lệ theo Annex 14 (01–36).
RUNWAY_NUMBER_RANGE: tuple[int, int] = (1, 36)

_TWY_RE = re.compile(r"^[A-Z]\d{0,2}$")
_POINT_RE = re.compile(r"^(?:CAT\s+I{1,3}|CAT\s+\d|RWY\s*\d{2}[LRC]?|[A-Z]\d{0,2})$")

#: Lệnh BẮT BUỘC phải có số hiệu đường CHC. Chọn theo hậu quả: phát huấn lệnh
#: cất/hạ cánh mà không nói rõ đường nào là đúng kiểu sự cố mà tập dữ liệu này
#: được trích ra từ đó.
VERB_BUOC_CO_DUONG_CHC: frozenset[Verb] = frozenset(
    {Verb.CLEARED_TAKEOFF, Verb.CLEARED_LAND, Verb.CROSS_RWY}
)


def _check_runway(params: dict[str, Any], issues: list[Issue], verb: Verb) -> None:
    runway = params.get("runway")
    if runway is None:
        if verb in VERB_BUOC_CO_DUONG_CHC:
            issues.append(
                error(
                    "ground_missing_runway",
                    f"Huấn lệnh {verb.value} bắt buộc phải nêu rõ số hiệu đường"
                    f" cất hạ cánh. Xin nhắc lại kèm đường CHC.",
                    "runway",
                )
            )
        return
    text = str(runway).upper().strip()
    m = re.fullmatch(r"(\d{2})([LRC]?)", text)
    if not m:
        issues.append(
            error(
                "ground_bad_runway",
                f"Số hiệu đường CHC '{runway}' không đúng dạng (hai chữ số, kèm"
                f" L/R/C nếu là đường song song).",
                "runway",
            )
        )
        return
    lo, hi = RUNWAY_NUMBER_RANGE
    if not lo <= int(m.group(1)) <= hi:
        issues.append(
            error(
                "ground_bad_runway",
                f"Đường CHC {m.group(1)} nằm ngoài dải {lo:02d}–{hi:02d} của"
                f" Annex 14: số hiệu đường CHC là phương vị từ chia 10.",
                "runway",
            )
        )
        return
    params["runway"] = text


def _check_via(params: dict[str, Any], issues: list[Issue]) -> None:
    via = params.get("via")
    if not via:
        return
    names = tuple(str(v).upper().strip() for v in via)
    for name in names:
        if not _TWY_RE.match(name):
            issues.append(
                error(
                    "ground_bad_taxiway",
                    f"Tên đường lăn '{name}' không đúng dạng (một chữ cái kèm tối"
                    f" đa hai chữ số, ví dụ E, E4, N5).",
                    "via",
                )
            )
            return
    params["via"] = names


def check_ground(verb: Verb, params: dict[str, Any], issues: list[Issue]) -> None:
    """Kiểm tham số nhóm tại sân/mặt đất và gắn cảnh báo "chỉ ghi nhận".

    Luôn gắn `ground_no_engine_effect` kể cả khi mọi tham số đều đạt: điều quan
    trọng nhất kiểm soát viên cần biết về nhóm lệnh này không phải là tham số có
    hợp lệ hay không, mà là tàu bay sẽ không nhúc nhích.
    """
    _check_runway(params, issues, verb)
    _check_via(params, issues)

    point = params.get("point")
    if point is not None:
        text = re.sub(r"\s+", " ", str(point)).upper().strip()
        if not _POINT_RE.match(text):
            issues.append(
                error(
                    "ground_bad_point",
                    f"Tên điểm chờ '{point}' không đúng dạng (CAT I/II/III, tên"
                    f" đường lăn, hoặc RWY kèm số hiệu).",
                    "point",
                )
            )
            return
        params["point"] = text

    if any(i.severity.value == "error" for i in issues):
        return

    issues.append(warning("ground_no_engine_effect", GROUND_ADVISORY, "verb"))

    if verb is Verb.CANCEL_TAKEOFF:
        issues.append(
            warning(
                "ground_cancel_takeoff_urgent",
                "Đây là huấn lệnh KHẨN: trong khai thác thật, huỷ huấn lệnh cất"
                " cánh phải được phát ngay và lặp lại cho tới khi tổ bay xác"
                " nhận. Nguyên mẫu này chỉ ghi nhận câu thoại, KHÔNG dừng được"
                " tàu bay trong mô phỏng.",
                "verb",
            )
        )
    if verb is Verb.START_UP and not params.get("approved"):
        issues.append(
            warning(
                "ground_start_up_not_approved",
                "Câu nói không có từ 'approved': đây đang được ghi nhận là huấn"
                " lệnh cấp phép nổ máy/đẩy lùi. Nếu ý định là TỪ CHỐI hoặc yêu"
                " cầu chờ, xin phát lại rõ ('stand by for start up').",
                "approved",
            )
        )


def reject_conditional(verb: Verb) -> Issue:
    """Mệnh đề điều kiện cho nhóm này — không có gì để trì hoãn."""
    return error(
        "ground_at_not_allowed",
        f"Huấn lệnh {verb.value} không sinh lệnh engine nào nên không có gì để"
        f" trì hoãn tới khi qua điểm. Riêng cất cánh và hạ cánh thì ngoài lý do"
        f" kỹ thuật này còn bị cấm dứt khoát: TLKT Đài KSKL Cà Mau PB04"
        f" (18/12/2026), Chương trình an toàn đường cất hạ cánh, mục 1.3.",
        "at_fix",
    )


# ---------------------------------------------------------------------------
# Câu đọc lại
# ---------------------------------------------------------------------------
#
# Readback thoại tiếng Anh theo Annex 10. Số hiệu đường CHC đọc RỜI từng chữ số
# ("runway three five right"), tên đường lăn đọc nguyên ký tự — đúng như thoại
# thật trong các bản chép.


def _rwy_words(runway: str | None) -> str:
    if not runway:
        return ""
    side = {"L": " left", "R": " right", "C": " center"}.get(runway[-1:], "")
    digits = runway[:-1] if side else runway
    return f"runway {digits_to_words(digits)}{side}"


def _via_words(via: tuple[str, ...] | None) -> str:
    if not via:
        return ""
    return "via " + " ".join(via)


def _join(*parts: str) -> str:
    return " ".join(p for p in parts if p)


def _cleared_takeoff_phrase(p: dict) -> str:
    return _join(_rwy_words(p.get("runway")), "cleared for take-off")


def _cancel_takeoff_phrase(p: dict) -> str:
    return _join("cancel take-off", _rwy_words(p.get("runway")))


def _cleared_land_phrase(p: dict) -> str:
    return _join(_rwy_words(p.get("runway")), "cleared to land")


def _go_around_phrase(_p: dict) -> str:
    return "going around"


def _line_up_phrase(p: dict) -> str:
    return _join("line up", _rwy_words(p.get("runway")), _via_words(p.get("via")))


def _backtrack_phrase(p: dict) -> str:
    return _join("backtrack", _rwy_words(p.get("runway")))


def _cross_phrase(p: dict) -> str:
    return _join("cross", _rwy_words(p.get("runway")))


def _vacate_phrase(p: dict) -> str:
    return _join("vacate", _rwy_words(p.get("runway")), _via_words(p.get("via")))


def _hold_short_phrase(p: dict) -> str:
    if p.get("in_place"):
        return "holding position"
    return f"holding short of {p.get('point')}"


#: Chỉ bấy nhiêu từ được hạ chữ thường trong câu readback. Hạ bừa cả cụm thì
#: "STAND 6A" thành "stand 6a" và đường lăn "E" thành "e" — đọc lên tần số là
#: sai, vì ký hiệu vị trí đỗ và tên đường lăn đọc theo chữ in.
_TU_HA_THUONG: frozenset[str] = frozenset(
    {"STAND", "HOLDING", "POINT", "RWY", "RUNWAY", "TAXIWAY", "THE", "END"}
)


def _dest_words(dest: str | None) -> str:
    if not dest:
        return ""
    words = [w.lower() if w in _TU_HA_THUONG else w for w in dest.split()]
    return "to " + " ".join(words)


def _taxi_phrase(p: dict) -> str:
    return _join("taxi", _dest_words(p.get("destination")), _via_words(p.get("via")))


def _start_up_phrase(p: dict) -> str:
    noun = "push back" if p.get("kind") == "push_back" else "start up"
    facing = p.get("facing")
    return _join(noun, "approved" if p.get("approved") else "",
                 f"facing {facing.lower()}" if facing else "")


def _continue_approach_phrase(p: dict) -> str:
    return _join("continue approach", _rwy_words(p.get("runway")))


READBACK_BUILDERS: dict[Verb, Any] = {
    Verb.CLEARED_TAKEOFF: _cleared_takeoff_phrase,
    Verb.CANCEL_TAKEOFF: _cancel_takeoff_phrase,
    Verb.CLEARED_LAND: _cleared_land_phrase,
    Verb.GO_AROUND: _go_around_phrase,
    Verb.LINE_UP: _line_up_phrase,
    Verb.BACKTRACK: _backtrack_phrase,
    Verb.CROSS_RWY: _cross_phrase,
    Verb.VACATE: _vacate_phrase,
    Verb.HOLD_SHORT: _hold_short_phrase,
    Verb.TAXI: _taxi_phrase,
    Verb.START_UP: _start_up_phrase,
    Verb.CONTINUE_APPROACH: _continue_approach_phrase,
}
