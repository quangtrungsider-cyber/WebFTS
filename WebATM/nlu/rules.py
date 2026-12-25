"""Luật kiểm tra tham số và dựng chuỗi lệnh cho từng lệnh trong danh sách trắng.

Tách khỏi `validator.py` để tệp đó chỉ còn phần điều phối (danh sách trắng, số
hiệu tàu bay, hàng rào cuối), còn phần "luật của từng lệnh" nằm riêng ở đây —
thêm một lệnh mới là thêm một hàm `_check_*` cộng một nhánh trong
`render_engine_command`, không phải đụng vào phần điều phối.

Mọi khẳng định về hành vi engine trong tệp này đã được đo trực tiếp bằng
`tests/test_nlu_headless.py`.
"""

from __future__ import annotations

import re
from typing import Any

from .context import NavigationData
from .rules_advanced import check_altitude_rate
from .schema import (
    ADVISORY_VERBS,
    FORBIDDEN_COMMANDS,
    Intent,
    Issue,
    Verb,
    error,
    warning,
)

_FIX_RE = re.compile(r"^[A-Z][A-Z0-9]{1,5}$")

# --- Giới hạn vệ sinh dữ liệu (KHÔNG phải tham số khai thác) ----------------
# Đây là chặn trên/dưới để loại trị số vô nghĩa (gõ nhầm, mô hình đoán bậy),
# cố ý đặt rộng hơn mọi dải khai thác dân dụng. Ràng buộc sát theo loại tàu bay
# được lấy từ BADA, không bịa ở đây.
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


def _render_base(intent: Intent) -> str | None:
    """Chuỗi lệnh engine cho riêng phần hành động, CHƯA bọc điều kiện.

    Trả về None cho MỌI lệnh chỉ GHI NHẬN (`ADVISORY_VERBS`): `COM` vì engine
    không có khái niệm tần số, và cả nhóm tại sân/mặt đất vì engine không có lệnh
    nào nhận được nội dung của chúng. Xem `rules_advanced.COM_ADVISORY` và
    `ground.GROUND_ADVISORY`.

    Kiểm theo TẬP `ADVISORY_VERBS` chứ không liệt từng lệnh: thêm một lệnh ghi
    nhận mới mà quên sửa chỗ này thì nó rơi xuống nhánh cuối và bị dựng thành
    `DCT <tàu bay> None` — chuỗi lệnh sai nhưng vẫn lọt hàng rào tiền tố, vì
    `DCT` nằm trong danh sách trắng.
    """
    cs = intent.callsign
    p = intent.params
    if intent.verb.value in ADVISORY_VERBS:
        return None
    if intent.verb is Verb.HDG:
        return f"HDG {cs} {int(p['heading_deg'])}"
    if intent.verb is Verb.ALT:
        if p.get("flight_level") is not None:
            # Đệm 3 chữ số. txt2alt chỉ nhận nhánh "FL" khi chuỗi dài >= 4 ký tự,
            # nên "FL5" bị từ chối thẳng (đo headless: selalt không đổi) trong
            # khi "FL05"/"FL005" đều ra 500 ft. Đệm 3 chữ số vừa tránh được lỗi
            # đó, vừa đúng quy ước đọc mực bay của ICAO.
            target = f"FL{int(p['flight_level']):03d}"
        else:
            target = str(int(p["altitude_ft"]))
        rate = p.get("vertical_speed_fpm")
        if rate is not None:
            # Tham số thứ ba của `ALT acid alt [vspd]`. Dấu đã được
            # `rules_advanced.check_altitude_rate` đặt theo chiều lên/xuống.
            return f"ALT {cs} {target} {int(rate)}"
        return f"ALT {cs} {target}"
    if intent.verb is Verb.SPD:
        return f"SPD {cs} {int(p['speed_kt'])}"
    if intent.verb is Verb.VS:
        # Phát trị số CÓ DẤU theo chiều đã đọc lại: engine bỏ qua dấu khi tính
        # tốc độ lên/xuống, nhưng `selaltcmd` dùng dấu của `selvs` để quyết định
        # có xoá tốc độ cũ khi nhận mực bay mới hay không (nhánh `oppositevs`).
        # Phát đúng dấu vì vậy vẫn là cách an toàn nhất, và chuỗi lệnh trong nhật
        # ký kiểm toán đọc đúng nghĩa.
        rate = abs(int(p["vertical_speed_fpm"]))
        return f"VS {cs} {-rate if p.get('direction') == 'descend' else rate}"
    return f"DCT {cs} {p['fix']}"


def render_engine_command(intent: Intent) -> str | None:
    """Dựng chuỗi lệnh engine từ một ý định ĐÃ qua kiểm tra tham số.

    Huấn lệnh điều kiện được bọc ở đây chứ không phải ở từng nhánh: lệnh lồng vì
    thế luôn là MỘT chuỗi đã nằm trong danh sách trắng và luôn mang số hiệu tàu
    bay — điều kiện bắt buộc để `runactwpstack` chạy được (xem
    `rules_advanced.check_conditional`, bẫy số 2).
    """
    base = _render_base(intent)
    at_fix = intent.params.get("at_fix")
    if base is None or not at_fix:
        return base
    return f"AT {intent.callsign} {at_fix} DO {base}"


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
    check_altitude_rate(params, issues)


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
    #
    # Vì hậu quả là MẤT TRẮNG và hoàn toàn im lặng, trường hợp "chưa có dữ liệu
    # đường bay" cũng phải TỪ CHỐI chứ không chỉ cảnh báo: không xác minh được
    # thì không cho gửi. Cảnh báo ở đây từng là lỗ hổng — người dùng thấy
    # status=ok, bấm xác nhận, rồi không có gì xảy ra.
    if route is None:
        issues.append(
            error(
                "dct_route_unverified",
                f"Chưa có dữ liệu đường bay của tàu bay này nên không xác minh"
                f" được điểm {fix} có nằm trong đường bay hay không. Engine chỉ"
                f" chuyển tới điểm ĐÃ có trong đường bay, nếu không thì lệnh bị"
                f" từ chối và KHÔNG có hiệu lực nào — nên lệnh này bị chặn thay vì"
                f" gửi đi may rủi. Hãy chọn/theo dõi tàu bay để engine gửi dữ liệu"
                f" đường bay rồi thử lại.",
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

