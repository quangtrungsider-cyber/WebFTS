"""Nhóm huấn lệnh TẠI SÂN và MẶT ĐẤT — phần NHẬN DẠNG (bảng mẫu thoại).

Mười hai lệnh của nhóm này gom vào hai tệp riêng thay vì rải vào `patterns.py` /
`rules_advanced.py` / `readback.py` như nhóm huấn lệnh đường dài, vì chúng đồng
nhất một cách tuyệt đối — **không lệnh nào sinh chuỗi lệnh engine** — nên dùng
chung đúng một luật kiểm chứng, đúng một cảnh báo và đúng một kiểu readback.
Rải vào bốn tệp thì phải sửa bốn chỗ mỗi lần thêm một cách nói, mà chẳng tệp nào
trong bốn tệp ấy dùng tới phần của nhóm này.

Tệp này trả lời "nghe thấy gì" (mẫu thoại + bộ dựng tham số);
`ground_rules.py` trả lời "có cho phép không và đọc lại thế nào". Cắt ở đó để
mỗi tệp dưới trần 500 dòng của dự án.

CƠ SỞ CỦA TẬP LỆNH NÀY — không suy từ sách thoại mà đếm từ thoại thật:
`FTS Server/data/huan_lenh_thuc_te.json` thống kê 1.799 lượt phát của kiểm soát
viên trong 115 bản chép ghi âm. Mười hai họ dưới đây đều có tần suất CAO HƠN
lệnh `SPD` (20 lượt) mà lớp này đã phục vụ từ đầu:

    HOLD_SHORT 107 · TAXI 95 · VACATE 90 · CLEARED_LAND 60
    CONTINUE_APPROACH 55 · START_UP 33 · CLEARED_TAKEOFF 32 · LINE_UP 31
    GO_AROUND 28 · CROSS_RWY 22 · BACKTRACK 11 · CANCEL_TAKEOFF 3

VÌ SAO TẤT CẢ CHỈ LÀ LỆNH GHI NHẬN — ba phép đo trên engine, không phải suy đoán:

1. **Engine không có lệnh nào nhận được nội dung một huấn lệnh mặt đất.** Rà
   toàn bộ 206 lệnh: không có `LAND`, `TAKEOFF`, `LINEUP`, `BACKTRACK`,
   `VACATE`, `HOLDSHORT`, `STARTUP`, `PUSHBACK`, `GOAROUND`, `CROSS`.
2. **Lệnh `TAXI` của engine KHÔNG phải huấn lệnh lăn.** Nó là công tắc TOÀN CỤC
   của plugin AREA (`TAXI ON/OFF [alt]`, `plugins/area.py` dòng 83), kiểu tham
   số là bool. Đo: phát `TAXI VJC651 E` → engine ném `ArgumentError: Could not
   parse VJC651 as bool`; số tàu bay trong phiên 5 → 5, toàn bộ trạng thái điều
   khiển (selalt, selspd, hdg, swlnav, swvnav) KHÔNG đổi. Nghĩa là chuỗi lệnh
   dạng đó vừa vô tác dụng vừa đánh vào một công tắc chung của cả buồng tập.
3. **Lệnh lăn theo tàu bay thì có, nhưng không mang được đường lăn.**
   `TAXION acid [spd] [length_m]` (`plugins/surfacetaxi.py`) chỉ nhận tốc độ và
   chiều dài; tên đường lăn trong huấn lệnh ("via E4", "via N4 and N5") KHÔNG có
   chỗ nào để đi vào engine, và bản thân `TAXION` còn đặt `swvnavspd = False`.
   Lộ trình lăn thật phải nạp sẵn bằng `TAXIROUTE` + `PCALL` từ tệp kịch bản —
   tức là một thứ dựng trước, không phải một huấn lệnh mà kiểm soát viên xác
   nhận một lần.

Hệ quả thiết kế: nhận ra, kiểm chứng tham số, dựng câu readback, ghi nhật ký —
và nói thẳng với kiểm soát viên rằng tàu bay sẽ KHÔNG chuyển động. Phương án
thay thế (lặng lẽ không làm gì, hoặc tệ hơn là ánh xạ bừa sang `TAXION`) đều
đẩy người dùng vào chỗ tưởng mình đã điều hành xong.

LUẬT AN TOÀN: `CLEARED_TAKEOFF`, `CLEARED_LAND`, `CANCEL_TAKEOFF` nằm trong
`rules_advanced.VERB_CAM_DIEU_KIEN` — tuyệt đối không nhận mệnh đề điều kiện
(TLKT Đài KSKL Cà Mau PB04, mục 1.3). Ngoài ra mọi lệnh của nhóm đều từ chối
`at_fix`, vì không có chuỗi lệnh engine nào để trì hoãn (`ground_rules.py`).
"""

from __future__ import annotations

import re
from typing import Any

from .schema import Verb

#: Mọi lệnh của nhóm tại sân/mặt đất. Đặt ở đây vì đây là chỗ ĐỊNH NGHĨA nhóm;
#: `schema.ADVISORY_VERBS`, `validator` và `ground_rules` đều đọc từ đây.
GROUND_VERBS: frozenset[Verb] = frozenset(
    {
        Verb.CLEARED_TAKEOFF,
        Verb.CANCEL_TAKEOFF,
        Verb.CLEARED_LAND,
        Verb.GO_AROUND,
        Verb.LINE_UP,
        Verb.BACKTRACK,
        Verb.CROSS_RWY,
        Verb.VACATE,
        Verb.HOLD_SHORT,
        Verb.TAXI,
        Verb.START_UP,
        Verb.CONTINUE_APPROACH,
    }
)

# ---------------------------------------------------------------------------
# Mảnh biểu thức dùng chung
# ---------------------------------------------------------------------------
#
# Mọi mẫu chạy trên văn bản đã qua `lexicon.normalize()`: viết hoa, dấu gạch đã
# thành khoảng trắng (nên "TAKE-OFF" → "TAKE OFF", "BACK-TRACK" → "BACK TRACK").

#: Số hiệu đường CHC: hai chữ số kèm phía tuỳ chọn, cả dạng viết tắt lẫn đọc đủ.
#: Khoảng trắng nằm BÊN TRONG nhóm tuỳ chọn, không phải trước nó. Viết
#: `\s*(?P<side>…)?` thì khi đường CHC không có phía, `\s*` vẫn nuốt mất dấu cách
#: phân tách và phần còn lại của câu mất chỗ bám — đo được: "line up RWY99 via E"
#: cho ra via=None trong khi "line up RWY35R via E" lại đúng, vì ở câu sau chữ
#: "R" đã chặn `\s*` lại. `\b` cuối để "C4" không bị đọc thành phía "C" thừa "4".
_RWY_NUM = r"(?P<rwy>\d{2})(?:\s*(?P<side>LEFT|RIGHT|CENTER|CENTRE|[LRC])\b)?"
_RWY = rf"(?:RWY|RUNWAY)\s*{_RWY_NUM}"
#: Dạng LỎNG: cho phép nói "vacate RWY via E4" — có từ RWY mà không nêu số hiệu.
#: Thoại thật dùng dạng này liên tục ở các lệnh mà đường CHC đã rõ trong ngữ
#: cảnh (tàu bay đang ở trên chính đường đó). Chỉ dùng cho VACATE/TAXI; lệnh
#: cất/hạ cánh thì `VERB_BUOC_CO_DUONG_CHC` bắt buộc phải có số hiệu.
_RWY_LOOSE = rf"(?:RWY|RUNWAY)(?:\s*{_RWY_NUM})?"
#: Tên đường lăn: một chữ cái kèm tối đa hai chữ số (E, E4, N4, G3, S4).
#: `\b` ở cuối là thiết yếu, không phải cho đẹp: thiếu nó thì "TO" bị đọc thành
#: đường lăn "T" và "taxi via E to holding point" ra dãy ('E', 'T') — đã đo.
_TWY = r"[A-Z]\d{0,2}\b"
#: Dãy đường lăn nối bằng "and" hoặc khoảng trắng: "N4 AND N5", "B D3".
_TWY_LIST = rf"{_TWY}(?:\s+(?:AND\s+)?{_TWY})*"

_SIDE_SHORT = {"LEFT": "L", "RIGHT": "R", "CENTER": "C", "CENTRE": "C"}

#: Tên điểm chờ: "CAT I", "CAT II", "RWY35R", hoặc một tên đường lăn.
_HOLDING_POINT = r"(?:CAT\s+I{1,3}|CAT\s+\d|RWY\s*\d{2}[LRC]?|[A-Z]\d{0,2})"


def _norm(value: str | None) -> str | None:
    return re.sub(r"\s+", " ", value).strip() if value else None


def _runway_of(m: re.Match[str]) -> str | None:
    """Ghép số hiệu đường CHC thành dạng chuẩn '35R'."""
    groups = m.groupdict()
    num = groups.get("rwy") or groups.get("rwy2")
    if not num:
        return None
    side = _norm(groups.get("side") or groups.get("side2")) or ""
    return f"{int(num):02d}{_SIDE_SHORT.get(side, side)}"


def _via_of(m: re.Match[str]) -> tuple[str, ...] | None:
    """Dãy đường lăn → bộ tên đã tách, bỏ chữ 'AND'."""
    raw = _norm(m.groupdict().get("via"))
    if not raw:
        return None
    names = tuple(t for t in raw.split() if t != "AND")
    return names or None


# ---------------------------------------------------------------------------
# Bộ dựng tham số
# ---------------------------------------------------------------------------


def _rwy_params(m: re.Match[str]) -> dict[str, Any]:
    return {"runway": _runway_of(m)}


def _rwy_via_params(m: re.Match[str]) -> dict[str, Any]:
    return {"runway": _runway_of(m), "via": _via_of(m)}


def _taxi_params(m: re.Match[str]) -> dict[str, Any]:
    g = m.groupdict()
    return {
        "via": _via_of(m),
        "destination": _norm(g.get("dest")),
        "runway": _runway_of(m),
    }


def _hold_short_params(m: re.Match[str]) -> dict[str, Any]:
    g = m.groupdict()
    point = _norm(g.get("point"))
    return {
        # "hold position" không có điểm — đó chính là nghĩa của nó: đứng yên
        # tại chỗ đang đứng, không phải chờ tại một điểm chờ nào.
        "point": point,
        "in_place": point is None,
    }


def _start_up_params(m: re.Match[str]) -> dict[str, Any]:
    g = m.groupdict()
    kind = "push_back" if (g.get("push") or "") else "start_up"
    approved = bool(_norm(g.get("appr")))
    return {"kind": kind, "approved": approved, "facing": _norm(g.get("face"))}


def _empty_params(_m: re.Match[str]) -> dict[str, Any]:
    return {}


# ---------------------------------------------------------------------------
# Bảng mẫu
# ---------------------------------------------------------------------------
#
# Thứ tự: mẫu đặc trưng hơn đứng trước. `CANCEL_TAKEOFF` BẮT BUỘC đứng trước
# `CLEARED_TAKEOFF` — "cancel take off" mà bị đọc thành huấn lệnh cất cánh thì
# đó là lỗi nguy hiểm nhất mà lớp này có thể mắc.

GROUND_PATTERNS: tuple[tuple[Verb, re.Pattern[str], Any], ...] = (
    # --- huỷ huấn lệnh cất cánh: đứng TRƯỚC mọi mẫu cất cánh ---------------
    (
        Verb.CANCEL_TAKEOFF,
        re.compile(
            rf"\b(?:CANCEL|HOLD)\s+TAKE\s?OFF\b(?:\s+{_RWY})?"
            r"|\bSTOP\s+IMMEDIATELY\b"
        ),
        _rwy_params,
    ),
    # --- cất cánh ----------------------------------------------------------
    (
        Verb.CLEARED_TAKEOFF,
        re.compile(
            rf"\b{_RWY}\s+(?:WIND\s+\d{{3}}\s+\d{{1,2}}\s*(?:KT|KTS|KNOTS)?\s+)?"
            r"CLEAR(?:ED)?\s+(?:FOR\s+)?TAKE\s?OFF\b"
        ),
        _rwy_params,
    ),
    (
        Verb.CLEARED_TAKEOFF,
        re.compile(
            rf"\bCLEAR(?:ED)?\s+(?:FOR\s+)?TAKE\s?OFF\b(?:\s+(?:FROM\s+)?{_RWY})?"
        ),
        _rwy_params,
    ),
    # --- hạ cánh -----------------------------------------------------------
    (
        Verb.CLEARED_LAND,
        re.compile(rf"\b{_RWY}\s+CLEAR(?:ED)?\s+TO\s+LAND\b"),
        _rwy_params,
    ),
    (
        Verb.CLEARED_LAND,
        re.compile(rf"\bCLEAR(?:ED)?\s+TO\s+LAND\b(?:\s+{_RWY})?"),
        _rwy_params,
    ),
    # --- bay lại -----------------------------------------------------------
    (Verb.GO_AROUND, re.compile(r"\bGO\s?AROUND\b"), _empty_params),
    # --- vào vị trí chờ trên đường CHC -------------------------------------
    (
        Verb.LINE_UP,
        re.compile(
            rf"\bLINE\s?UP\b(?:\s+AND\s+WAIT\b)?(?:\s+{_RWY})?"
            rf"(?:\s+VIA\s+(?P<via>{_TWY_LIST}))?"
        ),
        _rwy_via_params,
    ),
    # --- chạy ngược đường CHC ----------------------------------------------
    (
        Verb.BACKTRACK,
        re.compile(rf"\bBACK\s?TRACK\b(?:\s+{_RWY})?"),
        _rwy_params,
    ),
    # --- cắt qua đường CHC: đứng trước TAXI để "cross RWY35R" không bị mẫu
    #     lăn nuốt mất phần đường CHC ---------------------------------------
    (
        Verb.CROSS_RWY,
        re.compile(rf"\bCROSS(?:ING)?\s+{_RWY}\b"),
        _rwy_params,
    ),
    # --- thoát ly đường CHC -------------------------------------------------
    (
        Verb.VACATE,
        re.compile(
            rf"\bVACATE\b(?:\s+{_RWY_LOOSE})?(?:\s+(?:LEFT|RIGHT))?"
            rf"(?:\s+(?:VIA\s+)?(?P<via>{_TWY_LIST}))?"
            r"(?:\s+(?:IF\s+POSSIBLE|AT\s+THE\s+END))?"
        ),
        _rwy_via_params,
    ),
    # --- chờ tại vị trí / chờ ngoài đường CHC -------------------------------
    (
        Verb.HOLD_SHORT,
        re.compile(rf"\bHOLD\s+SHORT\s+(?:OF\s+)?(?P<point>{_HOLDING_POINT})"),
        _hold_short_params,
    ),
    (
        Verb.HOLD_SHORT,
        re.compile(
            rf"\bHOLDING\s+POINT\s+(?P<point>{_HOLDING_POINT})"
            rf"|\b(?P<point2>{_HOLDING_POINT})\s+HOLDING\s+POINT\b"
        ),
        lambda m: {
            "point": _norm(m.groupdict().get("point") or m.groupdict().get("point2")),
            "in_place": False,
        },
    ),
    #: "HOLD POSSITION" sai chính tả xuất hiện 27 lần trong bản chép — nhận cả
    #: hai cách viết, vì kiểm soát viên gõ tay cũng gõ nhầm y như người chép.
    (
        Verb.HOLD_SHORT,
        re.compile(r"\bHOLD\s+POS+I?TION\b"),
        _hold_short_params,
    ),
    # --- lăn ----------------------------------------------------------------
    # Hai biến thể cho HAI THỨ TỰ nói, không phải một mẫu "linh hoạt": biểu thức
    # chính quy không cho đặt trùng tên nhóm trong hai nhánh lựa chọn, nên phải
    # tách. `_collect_matches` giữ khớp DÀI hơn tại cùng vị trí bắt đầu, nên câu
    # nào nói theo thứ tự nào thì biến thể tương ứng tự thắng.
    (  # "taxi via E to holding point CAT I"
        Verb.TAXI,
        re.compile(
            rf"\b(?:CONTINUE\s+)?TAXI\b(?:\s+VIA\s+(?P<via>{_TWY_LIST}))?"
            rf"(?:\s+(?:TO|AT)\s+(?P<dest>STAND\s+\d+[A-Z]?"
            rf"|HOLDING\s+POINT(?:\s+{_HOLDING_POINT})?|{_RWY_LOOSE}|{_TWY}))?"
        ),
        _taxi_params,
    ),
    (  # "taxi to stand 6A via N4 and N5"
        Verb.TAXI,
        re.compile(
            r"\b(?:CONTINUE\s+)?TAXI\b(?:\s+(?:TO|AT)\s+(?P<dest>STAND\s+\d+[A-Z]?"
            rf"|HOLDING\s+POINT(?:\s+{_HOLDING_POINT})?|{_RWY_LOOSE}|{_TWY}))?"
            rf"(?:\s+VIA\s+(?P<via>{_TWY_LIST}))?"
        ),
        _taxi_params,
    ),
    # --- nổ máy / đẩy lùi ---------------------------------------------------
    (
        Verb.START_UP,
        re.compile(
            r"\b(?:(?P<push>PUSH\s?BACK|PUSH\s+AND\s+START)|START\s?UP)\b"
            r"(?:\s+(?P<appr>APPROVED?))?"
            r"(?:\s+FACE\s+(?P<face>NORTH|SOUTH|EAST|WEST))?"
        ),
        _start_up_params,
    ),
    # --- tiếp tục tiếp cận --------------------------------------------------
    (
        Verb.CONTINUE_APPROACH,
        re.compile(rf"\bCONTINUE\s+APP(?:ROACH|R)?\b(?:\s+{_RWY})?"),
        _rwy_params,
    ),
)

#: Từ khoá "trần" của nhóm này. Cố ý THƯA: phần lớn thoại mặt đất không có trị
#: số nào để thiếu ("go around" là đủ nghĩa), nên chỉ liệt những cách nói mà
#: thiếu bổ ngữ thì thật sự mơ hồ.
GROUND_BARE_KEYWORDS: tuple[tuple[Verb, re.Pattern[str]], ...] = (
    (Verb.HOLD_SHORT, re.compile(r"\bHOLD\s+SHORT\b")),
    (Verb.CROSS_RWY, re.compile(r"\bCROSS(?:ING)?\s+(?:RWY|RUNWAY)\b")),
)
