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

Nhóm huấn lệnh mở rộng thêm năm cái bẫy nữa, luật nằm ở `rules_advanced.py`:

* `VS` không kèm mực bay đích thì KHÔNG có tác dụng gì (engine nhận trị số, độ
  cao đứng yên), và engine BỎ QUA dấu của nó.
* Lệnh lồng trong huấn lệnh điều kiện `AT … DO …` bắt buộc phải mang số hiệu tàu
  bay: nhánh "tự chèn số hiệu" của engine là mã chết.
* `AT` đặt `swlnav = True`, kéo tàu bay đang bay vector quay lại đường bay.
* `AT <acid> <điểm> FL240/250` ghi TỐC ĐỘ vào ô ràng buộc ĐỘ CAO (lỗi engine ở
  `route.py` dòng 740) — dạng đó không bao giờ được sinh.
* `HOLD` của engine là lệnh TẠM DỪNG MÔ PHỎNG, không phải vòng chờ.

Toàn bộ các khẳng định trên đã được đo trực tiếp trên engine, xem
`tests/test_nlu_headless.py`.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import Any

from .context import AirwayNavigationData, NavigationData, TrafficSnapshot
from .ground import GROUND_VERBS
from .ground_rules import check_ground, reject_conditional
from .rules import (
    ALTITUDE_RANGE_FT,
    FLIGHT_LEVEL_RANGE,
    GENERIC_SPEED_RANGE_KT,
    HEADING_RANGE_DEG,
    _check_altitude,
    _check_direct,
    _check_heading,
    _check_speed,
    render_engine_command,
)
from .rules_advanced import (
    COM_FREQUENCY_RANGE_MHZ,
    VERTICAL_SPEED_RANGE_FPM,
    check_communication,
    check_conditional,
    check_vertical_speed,
)
from .schema import (
    ADVISORY_VERBS,
    ALLOWED_ENGINE_HEADS,
    ALLOWED_VERBS,
    FORBIDDEN_COMMANDS,
    Intent,
    Issue,
    ValidatedCommand,
    Verb,
    error,
    warning,
)

__all__ = [
    "ALTITUDE_RANGE_FT",
    "COM_FREQUENCY_RANGE_MHZ",
    "FLIGHT_LEVEL_RANGE",
    "GENERIC_SPEED_RANGE_KT",
    "HEADING_RANGE_DEG",
    "VERTICAL_SPEED_RANGE_FPM",
    "render_engine_command",
    "validate",
    "validate_all",
]

_CALLSIGN_RE = re.compile(r"^[A-Z]{2,3}\d{1,4}[A-Z]?$")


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
    elif intent.verb is Verb.VS:
        check_vertical_speed(
            params,
            issues,
            traffic_available=traffic.available,
            current_vs_fpm=traffic.vertical_speed_of(callsign),
        )
    elif intent.verb is Verb.COM:
        check_communication(params, issues)
    elif intent.verb in GROUND_VERBS:
        check_ground(intent.verb, params, issues)
    else:
        _check_direct(params, issues, navdata, traffic.route_of(callsign))

    # 3b. Mệnh đề điều kiện (nếu có) kiểm SAU phần hành động: điểm điều kiện là
    #     một ràng buộc độc lập với trị số của lệnh gốc.
    if params.get("at_fix"):
        if intent.verb in GROUND_VERBS:
            issues.append(reject_conditional(intent.verb))
        else:
            check_conditional(
                intent.verb, params, issues, navdata, traffic.route_of(callsign)
            )
    intent.params = params

    if any(i.severity.value == "error" for i in issues):
        return ValidatedCommand(intent=intent, engine_command=None, issues=issues)

    # 4. Hàng rào cuối: chuỗi lệnh sinh ra phải bắt đầu bằng một tiền tố trong
    #    danh sách trắng và không chứa dấu phân tách lệnh.
    command = render_engine_command(intent)
    if command is None:
        # Lệnh chỉ GHI NHẬN: hợp lệ nhưng cố ý không gửi gì xuống engine.
        if intent.verb.value not in ADVISORY_VERBS:
            issues.append(
                error(
                    "render_empty",
                    f"Lệnh {intent.verb.value} không dựng được chuỗi lệnh engine.",
                    "verb",
                )
            )
            return ValidatedCommand(intent=intent, engine_command=None, issues=issues)
        return ValidatedCommand(
            intent=intent, engine_command=None, issues=issues, advisory=True
        )

    head = command.split(" ", 1)[0].upper()
    if head not in ALLOWED_ENGINE_HEADS or head in FORBIDDEN_COMMANDS:
        issues.append(
            error(
                "render_not_allowed",
                f"Chuỗi lệnh sinh ra bắt đầu bằng '{head}', không nằm trong"
                f" danh sách cho phép.",
                "verb",
            )
        )
        return ValidatedCommand(intent=intent, engine_command=None, issues=issues)
    # Lệnh điều kiện lồng một chuỗi lệnh thứ hai sau "DO"; chuỗi đó cũng phải
    # nằm trong danh sách trắng, nếu không `AT` thành cửa sau để tuồn lệnh cấm.
    if head == "AT":
        _, _, nested = command.partition(" DO ")
        nested_head = nested.split(" ", 1)[0].upper()
        if nested_head not in ALLOWED_ENGINE_HEADS - {"AT"}:
            issues.append(
                error(
                    "render_nested_not_allowed",
                    f"Lệnh lồng trong huấn lệnh điều kiện bắt đầu bằng"
                    f" '{nested_head}', không nằm trong danh sách cho phép.",
                    "at_fix",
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
