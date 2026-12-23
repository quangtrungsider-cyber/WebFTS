"""Tầng 3 — lớp KIỂM CHỨNG. Tầng quan trọng nhất của gói này.

Mọi ý định, dù đến từ bộ phân tích tất định (tầng 1) hay từ mô hình ngôn ngữ
(tầng 2), đều phải đi qua đây trước khi được dựng thành chuỗi lệnh engine.
Nguyên tắc: *mặc định từ chối*, và mỗi lần từ chối phải kèm LÝ DO đọc được.

Lớp này cũng là nơi chặn những cái bẫy engine mà dự án đã trả giá:

* `SPD` âm thầm đặt `swvnavspd = False` — xem
  `FTS Server/bluesky/traffic/autopilot.py` (`selspdcmd`). Lệnh SPD cho tàu
  ĐANG BAY sẽ tắt dẫn đường tốc độ theo VNAV; hậu quả này phải hiện rõ trong
  câu readback, không được để người dùng tự phát hiện sau.
* `ALT` đặt `swvnav = False` và `HDG` đặt `swlnav = False` (cùng tệp) — tàu bay
  rời profile/đường bay đã lập. Cũng phải cảnh báo.
* `DIRECT/DCT` chỉ nhận điểm ĐÃ nằm trong đường bay của chính tàu bay đó
  (`FTS Server/bluesky/traffic/route.py`). Điểm ngoài đường bay bị engine từ
  chối ngay ở tầng phân tích tham số và huấn lệnh KHÔNG có hiệu lực. Chỉ kiểm
  điểm có trong cơ sở dữ liệu dẫn đường là CHƯA đủ.
* `txt2alt` (`FTS Server/bluesky/tools/misc.py`) chỉ nhận nhánh "FL" khi chuỗi
  dài từ 4 ký tự trở lên: "FL5" bị từ chối, "FL05"/"FL005" đều ra 500 ft. Mực
  bay vì vậy luôn được đệm 3 chữ số.
* `txt2spd` hiểu trị số trong khoảng 0.1–1.0 là số Mach. Dải tốc độ ở đây
  loại trừ khoảng đó, và lệnh luôn sinh ra số nguyên knot.
* Lệnh `HDG` KHÔNG mang chiều quay (`autopilot.py::selhdgcmd` chỉ có một tham
  số hướng): tàu bay luôn quay theo phía ngắn hơn, có thể ngược với chiều đã
  đọc lại.
* Dải tốc độ BADA là chặn tuyệt đối ở mực nước biển, KHÔNG phải trị số chắc
  chắn đạt được — tốc độ tối thiểu bay được tăng theo độ cao.

Toàn bộ các khẳng định trên đã được đo trực tiếp trên engine, xem
`tests/test_nlu_headless.py`.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import Any

from .context import AirwayNavigationData, NavigationData, TrafficSnapshot
from .schema import (
    ALLOWED_VERBS,
    FORBIDDEN_COMMANDS,
    Intent,
    Issue,
    ValidatedCommand,
    Verb,
    error,
    warning,
)

_CALLSIGN_RE = re.compile(r"^[A-Z]{2,3}\d{1,4}[A-Z]?$")
_FIX_RE = re.compile(r"^[A-Z][A-Z0-9]{1,5}$")

# --- Giới hạn vệ sinh dữ liệu (KHÔNG phải tham số khai thác) ----------------
# Đây là chặn trên/dưới để loại trị số vô nghĩa (gõ nhầm, mô hình đoán bậy),
# cố ý đặt rộng hơn mọi dải khai thác dân dụng. Ràng buộc sát theo loại tàu bay
# được lấy từ BADA ở dưới, không bịa ở đây.
HEADING_RANGE_DEG = (0, 360)
FLIGHT_LEVEL_RANGE = (10, 600)
ALTITUDE_RANGE_FT = (0, 60000)

#: Dải tốc độ tạm dùng khi KHÔNG tra được loại tàu bay trong BADA. Giá trị này
#: là ước lượng, không phải số liệu công bố -> mọi lệnh dùng tới nó đều bị gắn
#: cảnh báo "cần xác nhận", đúng quy ước can_xac_nhan của dự án.
GENERIC_SPEED_RANGE_KT = (100, 350)


# ---------------------------------------------------------------------------
# Dựng chuỗi lệnh engine
# ---------------------------------------------------------------------------


def render_engine_command(intent: Intent) -> str:
    """Dựng chuỗi lệnh engine từ một ý định ĐÃ qua kiểm tra tham số."""
    cs = intent.callsign
    p = intent.params
    if intent.verb is Verb.HDG:
        return f"HDG {cs} {int(p['heading_deg'])}"
    if intent.verb is Verb.ALT:
        if p.get("flight_level") is not None:
            # Đệm 3 chữ số. txt2alt chỉ nhận nhánh "FL" khi chuỗi dài >= 4 ký tự,
            # nên "FL5" bị từ chối thẳng (đo headless: selalt không đổi) trong
            # khi "FL05"/"FL005" đều ra 500 ft. Đệm 3 chữ số vừa tránh được lỗi
            # đó, vừa đúng quy ước đọc mực bay của ICAO.
            return f"ALT {cs} FL{int(p['flight_level']):03d}"
        return f"ALT {cs} {int(p['altitude_ft'])}"
    if intent.verb is Verb.SPD:
        return f"SPD {cs} {int(p['speed_kt'])}"
    return f"DCT {cs} {p['fix']}"


# ---------------------------------------------------------------------------
# Kiểm từng lệnh
# ---------------------------------------------------------------------------


def _check_turn_direction(
    heading: int, turn: str | None, track_deg: float | None, issues: list[Issue]
) -> None:
    """Chiều quay trong huấn lệnh KHÔNG tới được engine.

    Lệnh `HDG` của engine chỉ có một tham số hướng, không có tham số chiều quay
    (`autopilot.py::selhdgcmd`), nên tàu bay luôn quay theo phía ngắn hơn. Đo
    headless đã xác nhận: phát "turn left heading 234" cho tàu đang bay hướng
    090 thì tàu quay sang PHẢI +144° (phía ngắn hơn), ngược hẳn với câu readback.
    """
    if not turn:
        return
    if track_deg is None:
        issues.append(
            warning(
                "hdg_turn_direction_ignored",
                "Chiều quay không được truyền xuống engine: lệnh HDG chỉ mang trị"
                " số hướng, tàu bay sẽ quay theo phía ngắn hơn. Chưa biết hướng"
                " hiện tại nên không xác định được phía đó có trùng với chiều đã"
                " đọc lại hay không.",
                "turn",
            )
        )
        return
    delta = (heading - track_deg + 180.0) % 360.0 - 180.0
    shorter = "right" if delta > 0 else "left"
    label = {"left": "trái", "right": "phải"}
    if shorter != turn:
        issues.append(
            warning(
                "hdg_turn_direction_ignored",
                f"Chiều quay không được truyền xuống engine. Tàu bay đang ở hướng"
                f" {track_deg:.0f}°, nên nó sẽ quay sang {label[shorter].upper()}"
                f" ({abs(delta):.0f}°) — NGƯỢC với chiều '{label[turn]}' trong câu"
                f" đọc lại. Muốn ép quay dài thì phải dẫn bằng hướng trung gian.",
                "turn",
            )
        )
    else:
        issues.append(
            warning(
                "hdg_turn_direction_ignored",
                f"Chiều quay không được truyền xuống engine (lệnh HDG chỉ mang trị"
                f" số hướng); lần này phía ngắn hơn trùng với chiều"
                f" '{label[turn]}' nên kết quả vẫn đúng như đọc lại.",
                "turn",
            )
        )


def _check_heading(
    params: dict[str, Any], issues: list[Issue], track_deg: float | None = None
) -> None:
    heading = params.get("heading_deg")
    lo, hi = HEADING_RANGE_DEG
    if not isinstance(heading, int):
        issues.append(error("hdg_missing", "Lệnh HDG thiếu trị số hướng.", "heading_deg"))
        return
    if not lo <= heading <= hi:
        issues.append(
            error(
                "hdg_out_of_range",
                f"Hướng {heading}° nằm ngoài dải {lo}–{hi}°.",
                "heading_deg",
            )
        )
        return
    if heading == 0:
        params["heading_deg"] = 360
        issues.append(
            warning(
                "hdg_zero_normalised",
                "Hướng 000 được quy về 360 theo quy ước đọc hướng.",
                "heading_deg",
            )
        )
    issues.append(
        warning(
            "hdg_disables_lnav",
            "HDG đặt swlnav = False: tàu bay sẽ RỜI đường bay đã lập và giữ"
            " hướng vector cho tới khi được dẫn lại.",
            "heading_deg",
        )
    )
    _check_turn_direction(
        int(params["heading_deg"]), params.get("turn"), track_deg, issues
    )


def _check_altitude(
    params: dict[str, Any],
    issues: list[Issue],
    envelope: dict[str, Any] | None,
) -> None:
    fl = params.get("flight_level")
    ft = params.get("altitude_ft")
    if (fl is None) == (ft is None):
        issues.append(
            error(
                "alt_ambiguous_unit",
                "Lệnh ALT phải có đúng một trị số: mực bay (FL) hoặc độ cao (bộ).",
                "altitude",
            )
        )
        return

    if fl is not None:
        lo, hi = FLIGHT_LEVEL_RANGE
        if not isinstance(fl, int) or not lo <= fl <= hi:
            issues.append(
                error(
                    "alt_out_of_range",
                    f"Mực bay FL{fl} nằm ngoài dải FL{lo}–FL{hi}.",
                    "flight_level",
                )
            )
            return
        target_ft = fl * 100
    else:
        lo_ft, hi_ft = ALTITUDE_RANGE_FT
        if not isinstance(ft, int) or not lo_ft <= ft <= hi_ft:
            issues.append(
                error(
                    "alt_out_of_range",
                    f"Độ cao {ft} ft nằm ngoài dải {lo_ft}–{hi_ft} ft.",
                    "altitude_ft",
                )
            )
            return
        target_ft = ft

    ceiling = (envelope or {}).get("maxAltFt")
    if ceiling and target_ft > ceiling:
        issues.append(
            warning(
                "alt_above_ceiling",
                f"Độ cao yêu cầu {target_ft} ft vượt trần bay công bố của"
                f" {envelope.get('code')} ({ceiling} ft, nguồn BADA);"
                f" tàu bay có thể không lên tới.",
                "altitude",
            )
        )

    issues.append(
        warning(
            "alt_disables_vnav",
            "ALT đặt swvnav = False: tàu bay sẽ bỏ profile độ cao theo đường bay"
            " và giữ độ cao do kiểm soát viên ấn định.",
            "altitude",
        )
    )


def _check_speed(
    params: dict[str, Any],
    issues: list[Issue],
    envelope: dict[str, Any] | None,
    airborne: bool,
) -> None:
    speed = params.get("speed_kt")
    if not isinstance(speed, int):
        issues.append(error("spd_missing", "Lệnh SPD thiếu trị số tốc độ.", "speed_kt"))
        return

    vmo = (envelope or {}).get("vmoKt")
    vstall = (envelope or {}).get("vStallCrKt")
    if vmo and vstall:
        if not vstall <= speed <= vmo:
            issues.append(
                error(
                    "spd_out_of_envelope",
                    f"Tốc độ {speed} kt nằm ngoài chặn tuyệt đối của"
                    f" {envelope.get('code')}: Vstall(clean) {vstall} kt –"
                    f" VMO {vmo} kt (nguồn BADA).",
                    "speed_kt",
                )
            )
            return
        # Dải BADA là CHẶN TUYỆT ĐỐI ở mực nước biển, KHÔNG phải cam kết đạt
        # được. Đo headless: B77W công bố Vstall(CR) 178 kt nhưng Vmin thật của
        # mô hình tính năng ở FL300 là 231,4 kt — lệnh "reduce speed 210", tuy
        # nằm trong dải, vẫn khiến tàu bay ổn định ở 231,4 kt mà engine KHÔNG
        # báo lỗi gì. Vì vậy phải nói rõ thay vì ngầm hứa.
        issues.append(
            warning(
                "spd_min_altitude_dependent",
                f"Dải {vstall}–{vmo} kt là chặn tuyệt đối ở mực nước biển, không"
                f" phải trị số chắc chắn đạt được: tốc độ tối thiểu bay được tăng"
                f" theo độ cao, nên ở mực bay cao tàu có thể ổn định CAO HƠN tốc"
                f" độ đã cấp mà không có thông báo lỗi. Cần theo dõi tốc độ thực.",
                "speed_kt",
            )
        )
    else:
        lo, hi = GENERIC_SPEED_RANGE_KT
        if not lo <= speed <= hi:
            issues.append(
                error(
                    "spd_out_of_range",
                    f"Tốc độ {speed} kt nằm ngoài dải tạm {lo}–{hi} kt dùng khi"
                    f" chưa tra được loại tàu bay trong BADA.",
                    "speed_kt",
                )
            )
            return
        issues.append(
            warning(
                "spd_generic_range",
                f"Không tra được dải tốc độ BADA cho loại tàu bay này; đã dùng"
                f" dải tạm {lo}–{hi} kt — CẦN XÁC NHẬN (can_xac_nhan).",
                "speed_kt",
            )
        )

    # Bẫy engine: SPD tắt dẫn đường tốc độ theo VNAV.
    message = (
        "SPD đặt swvnavspd = False: tàu bay sẽ NGỪNG tuân theo ràng buộc tốc độ"
        " của đường bay (VNAV tốc độ bị tắt) cho tới khi đường bay được nạp lại."
    )
    if airborne:
        message += " Tàu bay đang bay — hậu quả có hiệu lực ngay lập tức."
    issues.append(warning("spd_disables_vnav_speed", message, "speed_kt"))


def _check_direct(
    params: dict[str, Any],
    issues: list[Issue],
    navdata: NavigationData,
    route: tuple[str, ...] | None,
) -> None:
    fix = str(params.get("fix") or "").upper()
    params["fix"] = fix
    if not _FIX_RE.match(fix):
        issues.append(
            error("dct_bad_fix", f"Tên điểm '{fix}' không đúng dạng tên điểm.", "fix")
        )
        return
    if fix in FORBIDDEN_COMMANDS:
        issues.append(
            error("dct_bad_fix", f"'{fix}' trùng tên một lệnh engine bị cấm.", "fix")
        )
        return

    if not navdata.available:
        issues.append(
            warning(
                "dct_navdata_unavailable",
                f"Không đọc được cơ sở dữ liệu dẫn đường nên chưa kiểm chứng"
                f" được điểm {fix}.",
                "fix",
            )
        )
    elif not navdata.has_fix(fix):
        issues.append(
            error(
                "dct_unknown_fix",
                f"Điểm {fix} không có trong dữ liệu dẫn đường đang nạp"
                f" ({navdata.fix_count()} điểm).",
                "fix",
            )
        )
        return

    # Bẫy engine: DIRECT chỉ nhận điểm ĐÃ có trong đường bay của chính tàu bay
    # đó (kiểu tham số 'wpinroute'). Đo headless: phát DCT tới một điểm hợp lệ
    # nhưng ngoài đường bay thì engine từ chối ngay ở tầng phân tích tham số
    # ("<điểm> not found in the route of <tàu bay>"), điểm hoạt động KHÔNG đổi
    # và tàu bay tiếp tục bay tới điểm cũ — không có hiệu lực nào cả.
    if route is None:
        issues.append(
            warning(
                "dct_route_unknown",
                f"Chưa có dữ liệu đường bay của tàu bay này. Engine chỉ chuyển"
                f" hướng tới điểm ĐÃ nằm trong đường bay hiện có; nếu {fix} không"
                f" nằm trong đó, engine sẽ từ chối và huấn lệnh KHÔNG có hiệu lực.",
                "fix",
            )
        )
    elif fix not in route:
        issues.append(
            error(
                "dct_fix_not_in_route",
                f"Điểm {fix} không nằm trong đường bay hiện tại của tàu bay"
                f" ({', '.join(route) if route else 'đường bay rỗng'})."
                f" Engine chỉ chuyển tới điểm ĐÃ có trong đường bay; lệnh này sẽ"
                f" bị từ chối và KHÔNG có hiệu lực — tàu bay vẫn bay tới điểm cũ"
                f" trong khi kiểm soát viên tưởng đã cấp huấn lệnh.",
                "fix",
            )
        )


# ---------------------------------------------------------------------------
# Điểm vào
# ---------------------------------------------------------------------------


def _lookup_envelope(actype: str | None) -> dict[str, Any] | None:
    """Tra dải tốc độ/trần bay BADA. Nhập muộn để gói nlu không phụ thuộc cứng
    vào lớp server."""
    if not actype:
        return None
    try:
        from ..server.bada_api import get_speed_envelope_kt
    except Exception:  # pragma: no cover - thiếu phụ thuộc tuỳ chọn
        return None
    try:
        return get_speed_envelope_kt(actype)
    except Exception:  # pragma: no cover - dữ liệu BADA hỏng
        return None


def validate(
    intent: Intent,
    *,
    traffic: TrafficSnapshot | None = None,
    navdata: NavigationData | None = None,
) -> ValidatedCommand:
    """Kiểm chứng một ý định và dựng lệnh engine nếu đạt."""
    traffic = traffic or TrafficSnapshot.empty()
    navdata = navdata or AirwayNavigationData()
    issues: list[Issue] = []

    # 1. Danh sách trắng tập lệnh.
    if intent.verb.value not in ALLOWED_VERBS:
        issues.append(
            error(
                "verb_not_allowed",
                f"Lệnh {intent.verb.value} không nằm trong danh sách cho phép"
                f" ({', '.join(sorted(ALLOWED_VERBS))}).",
                "verb",
            )
        )
        return ValidatedCommand(intent=intent, engine_command=None, issues=issues)

    # 2. Số hiệu tàu bay.
    callsign = intent.callsign.upper().strip()
    intent.callsign = callsign
    if not _CALLSIGN_RE.match(callsign):
        issues.append(
            error(
                "callsign_malformed",
                f"Số hiệu '{callsign}' không đúng dạng (2–3 chữ cái + 1–4 chữ số).",
                "callsign",
            )
        )
        return ValidatedCommand(intent=intent, engine_command=None, issues=issues)

    if not traffic.available:
        issues.append(
            warning(
                "traffic_unavailable",
                "Chưa có dữ liệu tàu bay từ engine nên không kiểm chứng được"
                " tàu bay này có tồn tại trong phiên hay không.",
                "callsign",
            )
        )
    elif not traffic.has(callsign):
        known = ", ".join(sorted(traffic.callsigns)) or "không có tàu bay nào"
        issues.append(
            error(
                "unknown_aircraft",
                f"Tàu bay {callsign} không có trong phiên mô phỏng. Đang có: {known}.",
                "callsign",
            )
        )
        return ValidatedCommand(intent=intent, engine_command=None, issues=issues)

    # 3. Tham số theo từng lệnh.
    envelope = _lookup_envelope(traffic.types.get(callsign))
    params = dict(intent.params)
    if intent.verb is Verb.HDG:
        _check_heading(params, issues, traffic.track_of(callsign))
    elif intent.verb is Verb.ALT:
        _check_altitude(params, issues, envelope)
    elif intent.verb is Verb.SPD:
        _check_speed(params, issues, envelope, traffic.is_airborne(callsign))
    else:
        _check_direct(params, issues, navdata, traffic.route_of(callsign))
    intent.params = params

    if any(i.severity.value == "error" for i in issues):
        return ValidatedCommand(intent=intent, engine_command=None, issues=issues)

    # 4. Hàng rào cuối: chuỗi lệnh sinh ra phải bắt đầu bằng một lệnh trong
    #    danh sách trắng và không chứa dấu phân tách lệnh.
    command = render_engine_command(intent)
    head = command.split(" ", 1)[0].upper()
    if head not in ALLOWED_VERBS or head in FORBIDDEN_COMMANDS:
        issues.append(
            error(
                "render_not_allowed",
                f"Chuỗi lệnh sinh ra bắt đầu bằng '{head}', không nằm trong"
                f" danh sách cho phép.",
                "verb",
            )
        )
        return ValidatedCommand(intent=intent, engine_command=None, issues=issues)
    if any(ch in command for ch in (";", "\n", "\r")):
        issues.append(
            error(
                "render_multiple_commands",
                "Chuỗi lệnh sinh ra chứa ký tự phân tách nhiều lệnh.",
                "verb",
            )
        )
        return ValidatedCommand(intent=intent, engine_command=None, issues=issues)

    return ValidatedCommand(intent=intent, engine_command=command, issues=issues)


def validate_all(
    intents: Sequence[Intent],
    *,
    traffic: TrafficSnapshot | None = None,
    navdata: NavigationData | None = None,
) -> list[ValidatedCommand]:
    return [validate(i, traffic=traffic, navdata=navdata) for i in intents]
