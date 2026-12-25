"""Luật kiểm chứng cho nhóm huấn lệnh MỞ RỘNG: tốc độ lên/xuống, chuyển tần số,
huấn lệnh điều kiện.

Tách khỏi `rules.py` (bốn lệnh gốc) để mỗi tệp ở dưới trần 500 dòng của dự án và
để nhóm lệnh mới có chỗ ghi đầy đủ *số đo* của từng cái bẫy.

Mọi khẳng định về hành vi engine dưới đây đều lấy từ phép đo trực tiếp trên
engine headless, xem `tests/test_nlu_headless.py` mục "nhóm lệnh mở rộng".
"""

from __future__ import annotations

import re
from typing import Any

from .context import NavigationData
from .schema import FORBIDDEN_COMMANDS, Issue, Verb, error, warning

_FIX_RE = re.compile(r"^[A-Z][A-Z0-9]{1,5}$")
_FACILITY_RE = re.compile(r"^[A-Z][A-Z ]{1,39}$")

# --- Giới hạn vệ sinh dữ liệu (KHÔNG phải tham số khai thác) ----------------
#: Chặn trên/dưới của tốc độ lên/xuống, đặt rộng hơn mọi trị số khai thác dân
#: dụng. Ràng buộc thật theo loại tàu bay do mô hình tính năng BADA quyết định,
#: không bịa ở đây.
VERTICAL_SPEED_RANGE_FPM = (100, 6000)

#: Dải tần VHF hàng không (Phụ ước 10 Quyển V). KHÔNG kiểm giãn cách kênh
#: (25 kHz / 8,33 kHz) vì bảng kênh hợp lệ là dữ liệu công bố mà dự án chưa nạp
#: — kiểm bừa sẽ từ chối oan các kênh 8,33 kHz hợp lệ.
COM_FREQUENCY_RANGE_MHZ = (118.0, 136.975)

#: Ngưỡng coi là "đang lên/xuống" khi đọc `vs` từ ACDATA. Thấp hơn hẳn mọi tốc
#: độ lên/xuống khai thác, chỉ để phân biệt với tàu bay đang bay bằng.
LEVEL_FLIGHT_FPM = 100.0


# ---------------------------------------------------------------------------
# Tốc độ lên/xuống
# ---------------------------------------------------------------------------

#: Giải thích dùng lại ở nhiều chỗ: engine BỎ QUA dấu của tham số VS.
_SIGN_IGNORED = (
    "Engine bỏ qua DẤU của tốc độ lên/xuống: chiều lên/xuống được lấy từ chênh"
    " lệch giữa độ cao ấn định và độ cao hiện tại"
    " (`traffic.py`: target_vs = sign(selalt − alt) × |vs|). Đo headless: hai tàu"
    " bay đang cùng hạ độ cao, một bên nhận `VS +3000` một bên nhận `VS −3000`,"
    " cho vết bay GIỐNG HỆT nhau (cùng 29031,9 ft tại t=61 s)."
)


def _check_rate_range(rate: Any, issues: list[Issue], field: str) -> int | None:
    lo, hi = VERTICAL_SPEED_RANGE_FPM
    if not isinstance(rate, int) or isinstance(rate, bool):
        issues.append(
            error("vs_missing", "Thiếu trị số tốc độ lên/xuống (ft/phút).", field)
        )
        return None
    rate = abs(rate)
    if not lo <= rate <= hi:
        issues.append(
            error(
                "vs_out_of_range",
                f"Tốc độ lên/xuống {rate} ft/phút nằm ngoài dải {lo}–{hi} ft/phút.",
                field,
            )
        )
        return None
    return rate


def check_vertical_speed(
    params: dict[str, Any],
    issues: list[Issue],
    *,
    traffic_available: bool,
    current_vs_fpm: float | None,
) -> None:
    """Lệnh `VS` đứng một mình — nhóm bẫy nặng nhất của đợt mở rộng này.

    Hai hậu quả im lặng đã đo được:

    1. **Không có mực bay đích thì lệnh KHÔNG có tác dụng gì.** `VS` chỉ đặt
       `selvs`; tốc độ lên/xuống thực tế là
       ``swaltsel × sign(selalt − alt) × |vs|`` với ``swaltsel`` chỉ bật khi còn
       chênh lệch độ cao. Đo headless: phát `VS 1500` cho tàu bay đang bay bằng
       FL300 → `selvs = 1500 ft/phút` nhưng độ cao đứng yên 30000,0 ft và
       `vs = 0,0 ft/phút` suốt 400 s. Engine KHÔNG báo lỗi gì.
    2. **Dấu bị bỏ qua**, nên "descend at 2000" cho một tàu bay đang LEO sẽ làm
       nó leo NHANH HƠN chứ không hạ xuống.

    Vì cả hai hậu quả đều mất trắng và hoàn toàn im lặng, lệnh `VS` chỉ được
    chấp nhận khi ảnh chụp phiên cho thấy tàu bay ĐANG lên/xuống đúng chiều đã
    đọc lại. Không có dữ liệu thì TỪ CHỐI, không "cảnh báo rồi gửi đi may rủi".
    """
    rate = _check_rate_range(params.get("vertical_speed_fpm"), issues, "vertical_speed_fpm")
    if rate is None:
        return
    params["vertical_speed_fpm"] = rate

    direction = params.get("direction")
    if direction not in ("climb", "descend"):
        issues.append(
            error(
                "vs_direction_missing",
                "Không rõ huấn lệnh này là LÊN hay XUỐNG. Lệnh VS của engine chỉ"
                " mang trị số, nên lớp kiểm chứng phải biết chiều để đối chiếu"
                " với trạng thái thật của tàu bay. Xin nói rõ 'climb' hoặc"
                " 'descend'.",
                "direction",
            )
        )
        return

    if not traffic_available or current_vs_fpm is None:
        issues.append(
            error(
                "vs_state_unverified",
                "Chưa có dữ liệu tốc độ lên/xuống hiện tại của tàu bay nên không"
                " xác minh được lệnh này có tác dụng hay không. Lệnh VS không kèm"
                " mực bay đích thì engine nhận rồi KHÔNG làm gì (đo: selvs ="
                " 1500 ft/phút, độ cao đứng yên 30000,0 ft suốt 400 s) — nên lệnh"
                " bị chặn thay vì gửi đi may rủi. Hãy cấp mực bay kèm tốc độ"
                " ('descend flight level 200, rate of descent 1500').",
                "vertical_speed_fpm",
            )
        )
        return

    wanted = -1 if direction == "descend" else 1
    if abs(current_vs_fpm) < LEVEL_FLIGHT_FPM:
        issues.append(
            error(
                "vs_no_target_altitude",
                f"Tàu bay đang bay bằng ({current_vs_fpm:+.0f} ft/phút) nên không"
                f" có mực bay đích để lệnh này bám theo. Engine sẽ nhận trị số rồi"
                f" KHÔNG làm gì (đo: selvs = 1500 ft/phút, độ cao đứng yên"
                f" 30000,0 ft suốt 400 s, không có thông báo lỗi). Hãy cấp mực bay"
                f" kèm tốc độ: 'descend flight level 200, rate of descent"
                f" {int(params['vertical_speed_fpm'])}'.",
                "vertical_speed_fpm",
            )
        )
        return
    if (current_vs_fpm > 0) != (wanted > 0):
        moving = "LEO" if current_vs_fpm > 0 else "HẠ"
        asked = "hạ độ cao" if direction == "descend" else "leo cao"
        issues.append(
            error(
                "vs_direction_conflict",
                f"Tàu bay đang {moving} ({current_vs_fpm:+.0f} ft/phút) trong khi"
                f" huấn lệnh yêu cầu {asked}. {_SIGN_IGNORED} Hệ quả: lệnh này chỉ"
                f" làm tàu bay {moving.lower()} NHANH HƠN chứ không đổi chiều. Phải"
                f" cấp mực bay mới trước.",
                "direction",
            )
        )
        return

    issues.append(
        warning(
            "vs_disables_vnav",
            "VS đặt swvnav = False: tàu bay sẽ bỏ profile độ cao theo đường bay"
            " (đo headless: swvnav True → False ngay ở mẫu kế tiếp, swlnav và"
            " swvnavspd không đổi).",
            "vertical_speed_fpm",
        )
    )
    issues.append(
        warning(
            "vs_keeps_current_target",
            f"Lệnh chỉ đổi TỐC ĐỘ lên/xuống, KHÔNG đổi mực bay đích: tàu bay vẫn"
            f" dừng ở mực bay đã được cấp trước đó, chỉ tới sớm/muộn hơn."
            f" {_SIGN_IGNORED}",
            "vertical_speed_fpm",
        )
    )


def check_altitude_rate(params: dict[str, Any], issues: list[Issue]) -> None:
    """Tốc độ lên/xuống đi KÈM mực bay — dạng duy nhất an toàn.

    Engine nhận nó làm tham số thứ ba của chính lệnh `ALT`
    (`ALT acid alt [vspd]`, xem `autopilot.py::selaltcmd`), nên chiều lên/xuống
    tự khớp với mực bay đích và không dính bẫy dấu. Đo headless:
    `ALT x FL280 1000` phát cho tàu bay ở FL300 → hạ đúng −1000,0 ft/phút ổn
    định (đo tại t=59/61/90 s) rồi dừng ở 28000 ft.
    """
    rate = params.get("vertical_speed_fpm")
    if rate is None:
        return
    checked = _check_rate_range(rate, issues, "vertical_speed_fpm")
    if checked is None:
        return

    vertical = params.get("vertical")
    if vertical not in ("climb", "descend"):
        issues.append(
            error(
                "alt_rate_direction_missing",
                "Huấn lệnh có tốc độ lên/xuống nhưng không nói rõ LÊN hay XUỐNG."
                " Lớp kiểm chứng cần chiều để đặt dấu cho tham số thứ ba của lệnh"
                " ALT. Xin nói 'climb flight level …' hoặc 'descend flight"
                " level …'.",
                "vertical",
            )
        )
        return
    params["vertical_speed_fpm"] = -checked if vertical == "descend" else checked
    issues.append(
        warning(
            "alt_rate_is_a_limit",
            f"Tốc độ {checked} ft/phút là trị số đặt cho chế độ lái tự động, không"
            f" phải cam kết của mô hình tính năng: nếu loại tàu bay không đạt được"
            f" thì nó lên/xuống chậm hơn mà engine KHÔNG báo lỗi."
            f" Cần theo dõi tốc độ lên/xuống thực.",
            "vertical_speed_fpm",
        )
    )


# ---------------------------------------------------------------------------
# Chuyển tần số / liên lạc
# ---------------------------------------------------------------------------

#: Câu giải thích bắt buộc kèm mọi huấn lệnh chuyển tần số.
COM_ADVISORY = (
    "Engine Vatm-Engine KHÔNG có khái niệm tần số liên lạc: đã rà toàn bộ 206"
    " lệnh của engine, không có lệnh nào về tần số, liên lạc hay chuyển giao;"
    " trường `wpfreq` trong cơ sở dữ liệu dẫn đường là tần số đài VOR/NDB, không"
    " phải tần số thoại. Huấn lệnh này vì vậy chỉ được GHI NHẬN để luyện thoại —"
    " KHÔNG có bất kỳ tác dụng nào lên tàu bay và KHÔNG có lệnh nào được gửi"
    " xuống engine."
)


def check_communication(params: dict[str, Any], issues: list[Issue]) -> None:
    """Chuyển tần số — hợp lệ nhưng cố ý không sinh lệnh engine nào."""
    facility = params.get("facility")
    freq = params.get("frequency_mhz")

    if facility is not None:
        facility = re.sub(r"\s+", " ", str(facility)).upper().strip()
        if not _FACILITY_RE.match(facility):
            issues.append(
                error(
                    "com_bad_facility",
                    f"Tên cơ sở liên lạc '{facility}' không đúng dạng (chỉ chữ cái"
                    f" và khoảng trắng, 2–40 ký tự).",
                    "facility",
                )
            )
            return
        params["facility"] = facility

    if freq is not None:
        try:
            value = round(float(freq), 3)
        except (TypeError, ValueError):
            issues.append(
                error("com_bad_frequency", "Tần số không phải một số.", "frequency_mhz")
            )
            return
        lo, hi = COM_FREQUENCY_RANGE_MHZ
        if not lo <= value <= hi:
            issues.append(
                error(
                    "com_frequency_out_of_band",
                    f"Tần số {value:.3f} MHz nằm ngoài dải thoại VHF hàng không"
                    f" {lo:.3f}–{hi:.3f} MHz.",
                    "frequency_mhz",
                )
            )
            return
        params["frequency_mhz"] = value

    if facility is None and freq is None:
        issues.append(
            error(
                "com_missing_target",
                "Huấn lệnh chuyển tần số phải nêu tần số hoặc tên cơ sở nhận"
                " liên lạc.",
                "frequency_mhz",
            )
        )
        return

    issues.append(warning("com_no_engine_effect", COM_ADVISORY, "frequency_mhz"))
    if freq is not None:
        issues.append(
            warning(
                "com_channel_spacing_unverified",
                f"Chưa kiểm được {params['frequency_mhz']:.3f} MHz có phải một kênh"
                f" hợp lệ hay không: bảng kênh 25 kHz/8,33 kHz là dữ liệu công bố mà"
                f" dự án chưa nạp — CẦN XÁC NHẬN (can_xac_nhan).",
                "frequency_mhz",
            )
        )


# ---------------------------------------------------------------------------
# Huấn lệnh điều kiện
# ---------------------------------------------------------------------------


#: Các loại huấn lệnh TUYỆT ĐỐI không được mang mệnh đề điều kiện.
#: Nguồn: TLKT Đài KSKL Cà Mau PB04 (18/12/2026), Chương trình an toàn đường
#: cất hạ cánh, mục 1.3. Vẫn dùng TÊN CHUỖI chứ không phải `Verb`: từ 25/12
#: `CLEARED_TAKEOFF`/`CLEARED_LAND`/`CANCEL_TAKEOFF` đã có thật trong tập lệnh
#: (xem `ground.py`), nhưng hai tên `TAKEOFF`/`LANDING` giữ lại làm dự phòng cho
#: trường hợp sau này tách lệnh cất/hạ cánh ra tên khác — luật phải chặn sẵn,
#: không chờ ai đó nhớ ra.
VERB_CAM_DIEU_KIEN: frozenset[str] = frozenset({
    "TAKEOFF", "LANDING", "CLEARED_TAKEOFF", "CLEARED_LAND",
    #: Huỷ huấn lệnh cất cánh là lệnh KHẨN — càng không được treo lại chờ điều
    #: kiện. Cùng nhóm với `ground.reject_conditional`, giữ cả hai đường chặn.
    "CANCEL_TAKEOFF",
})


def check_conditional(
    verb: Verb,
    params: dict[str, Any],
    issues: list[Issue],
    navdata: NavigationData,
    route: tuple[str, ...] | None,
) -> None:
    """"Sau khi qua <điểm> thì …" — engine CÓ hỗ trợ, qua `AT acid wp DO <lệnh>`.

    LUẬT KHAI THÁC — CẤM HUẤN LỆNH ĐIỀU KIỆN CHO CẤT/HẠ CÁNH (bổ sung 24/12).
    Tài liệu khai thác Đài KSKL Cà Mau, phiên bản PB04 hiệu lực 18/12/2026,
    Chương trình an toàn đường cất hạ cánh, mục 1.3, nguyên văn:

        "Không sử dụng huấn lệnh có điều kiện đối với huấn lệnh cất cánh và
         hạ cánh."

    Đây là luật AN TOÀN, không phải giới hạn kỹ thuật — engine thừa sức xếp
    hàng `AT ... DO ...` cho mọi lệnh. Nên phải chặn ở lớp kiểm chứng, nơi
    không thể bỏ qua. Xem `VERB_CAM_DIEU_KIEN` ngay dưới.

    Bốn cái bẫy đã đo được, cả bốn đều im lặng:

    1. **Điểm phải nằm trong đường bay của chính tàu bay đó** (kiểu tham số
       `wpinroute`, y hệt `DCT`). Đo: `AT x LAVAN DO ALT x FL240` với LAVAN ngoài
       đường bay → `wpstack` rỗng ở mọi lộ điểm, không có gì xảy ra.
    2. **Lệnh lồng bên trong BẮT BUỘC phải mang số hiệu tàu bay.** Engine có một
       nhánh "tự chèn số hiệu nếu thiếu", nhưng nhánh đó là mã chết: nó dựa vào
       `Command.annotations`, mà `ALT`/`SPD`/`HDG` đăng ký bằng chú giải kiểu
       Python nên `annotations` rỗng. Đo: `AT x XONUS DO ALT FL240` xếp hàng đúng
       chuỗi `ALT FL240`; tới lúc qua XONUS engine báo "Aircraft with callsign
       FL240 not found" và `selalt` giữ nguyên 30000 ft. Vì vậy chuỗi lệnh luôn
       được dựng ở dạng `AT <acid> <điểm> DO <LỆNH> <acid> …`.
    3. **`AT` bật lại dẫn đường ngang.** `route.at()` kết thúc bằng
       `Route.direct()`, mà hàm đó đặt `swlnav = True` (`route.py` dòng 1134). Đo:
       tàu bay đang bay vector hướng 180 (swlnav = False từ t=20 s) nhận
       `AT x XONUS DO ALT x FL240` lúc t=25 s → swlnav True ngay tại t=25,5 s và
       tàu bay bỏ vector, quay lại bám đường bay về XONUS.
    4. **Tác dụng phụ của lệnh lồng xảy ra MUỘN**, đúng lúc qua điểm. Đo: lệnh
       lồng `ALT` làm swvnav True→False tại t=101,5 s (thời điểm qua XONUS) chứ
       không phải lúc phát; `SPD` làm swvnavspd True→False cũng tại thời điểm đó.

    Dạng kết hợp `AT acid fix FL240/250` TUYỆT ĐỐI không được sinh: engine ghi
    tốc độ vào ĐÚNG ô ràng buộc độ cao (`route.py` dòng 740 dùng `wpalt` thay vì
    `wpspd`). Đo: `AT x ITBAM FL240/250` → `wpalt[ITBAM] = 422,0 ft` (chính là
    250 kt quy ra m/s rồi đổi sang bộ) và tàu bay lao xuống 422 ft từ FL300.
    Lớp này không bao giờ dựng dạng đó — chỉ dựng `AT … DO <lệnh>`.
    """
    # LUẬT AN TOÀN trước mọi phép kiểm kỹ thuật: cất/hạ cánh TUYỆT ĐỐI không
    # được mang mệnh đề điều kiện (TLKT Cà Mau PB04, mục 1.3). Đặt ở đầu hàm
    # để không lệnh nào lọt qua dù các phép kiểm sau có đổi thế nào.
    if str(getattr(verb, "value", verb)).upper() in VERB_CAM_DIEU_KIEN:
        issues.append(
            error(
                "at_cam_cho_cat_ha_canh",
                "Huấn lệnh cất cánh và hạ cánh KHÔNG được dùng dạng có điều "
                "kiện. Nguồn: TLKT Đài KSKL Cà Mau PB04 (18/12/2026), Chương "
                "trình an toàn đường cất hạ cánh, mục 1.3. Hãy cấp huấn lệnh "
                "trực tiếp khi điều kiện đã thoả.",
                "at_fix",
            )
        )
        return

    fix = str(params.get("at_fix") or "").upper()
    params["at_fix"] = fix
    if not _FIX_RE.match(fix):
        issues.append(
            error(
                "at_bad_fix",
                f"Tên điểm điều kiện '{fix}' không đúng dạng tên điểm.",
                "at_fix",
            )
        )
        return
    if fix in FORBIDDEN_COMMANDS:
        issues.append(
            error(
                "at_bad_fix",
                f"'{fix}' trùng tên một lệnh engine bị cấm.",
                "at_fix",
            )
        )
        return

    if verb is Verb.VS:
        issues.append(
            error(
                "at_vs_not_allowed",
                "Không thể trì hoãn một lệnh chỉ đổi tốc độ lên/xuống: lệnh VS chỉ"
                " có tác dụng khi tàu bay ĐANG lên/xuống, mà trạng thái ấy ở thời"
                " điểm qua điểm thì không ai biết trước được — lệnh sẽ im lặng"
                " không có tác dụng. Hãy cấp mực bay kèm tốc độ.",
                "at_fix",
            )
        )
        return
    if verb is Verb.COM:
        issues.append(
            error(
                "at_com_not_allowed",
                "Huấn lệnh chuyển tần số không sinh lệnh engine nào nên không có gì"
                " để trì hoãn tới khi qua điểm.",
                "at_fix",
            )
        )
        return

    if not navdata.available:
        issues.append(
            warning(
                "at_navdata_unavailable",
                f"Không đọc được cơ sở dữ liệu dẫn đường nên chưa kiểm chứng được"
                f" điểm điều kiện {fix}.",
                "at_fix",
            )
        )
    elif not navdata.has_fix(fix):
        issues.append(
            error(
                "at_unknown_fix",
                f"Điểm {fix} không có trong dữ liệu dẫn đường đang nạp"
                f" ({navdata.fix_count()} điểm).",
                "at_fix",
            )
        )
        return

    if route is None:
        issues.append(
            error(
                "at_route_unverified",
                f"Chưa có dữ liệu đường bay của tàu bay này nên không xác minh được"
                f" điểm {fix} có nằm trong đường bay hay không. Engine chỉ nhận"
                f" điểm ĐÃ có trong đường bay; nếu không thì huấn lệnh điều kiện bị"
                f" từ chối và KHÔNG có hiệu lực nào (đo: wpstack rỗng ở mọi lộ"
                f" điểm) — nên lệnh này bị chặn thay vì gửi đi may rủi. Hãy chọn"
                f" hoặc theo dõi tàu bay để engine gửi dữ liệu đường bay rồi thử"
                f" lại.",
                "at_fix",
            )
        )
        return
    if fix not in route:
        issues.append(
            error(
                "at_fix_not_in_route",
                f"Điểm {fix} không nằm trong đường bay hiện tại của tàu bay"
                f" ({', '.join(route) if route else 'đường bay rỗng'}). Huấn lệnh"
                f" điều kiện sẽ bị engine từ chối và KHÔNG có hiệu lực — kiểm soát"
                f" viên tưởng đã cấp huấn lệnh mà thực tế không có gì được xếp"
                f" hàng.",
                "at_fix",
            )
        )
        return

    issues.append(
        warning(
            "at_enables_lnav",
            f"Huấn lệnh điều kiện đặt swlnav = True ngay khi phát: engine chạy"
            f" `Route.direct()` ở cuối lệnh `AT` (route.py dòng 1134). Nếu tàu bay"
            f" đang bay theo vector thì nó sẽ BỎ vector và quay lại bám đường bay"
            f" ngay lập tức (đo: swlnav False → True trong vòng 0,5 s, tàu bay bỏ"
            f" hướng 180 để quay về {fix}).",
            "at_fix",
        )
    )
    issues.append(
        warning(
            "at_deferred_side_effects",
            f"Mọi tác dụng — kể cả tắt VNAV/LNAV — chỉ xảy ra khi tàu bay THỰC SỰ"
            f" qua {fix} (đo: swvnav True → False đúng tại thời điểm qua điểm, trễ"
            f" 81 s sau khi phát lệnh). Nếu sau đó tàu bay được dẫn vector rời"
            f" đường bay thì lệnh xếp hàng có thể kích hoạt ở nơi và lúc không"
            f" mong muốn.",
            "at_fix",
        )
    )
