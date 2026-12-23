"""Dựng lệnh `CRE` cho tàu bay tập — có kiểm tham số, không nối chuỗi mù.

Đợt này chưa có kịch bản huấn luyện; chỗ này chỉ cần tạo được vài tàu bay để
kiểm soát viên có cái mà gõ huấn lệnh vào. Dù vậy vẫn phải kiểm tham số thật
chặt, vì `CRE` là lệnh DUY NHẤT trong module này nhận dữ liệu do client gửi lên
rồi ghép thành dòng lệnh engine. Thiếu kiểm, một dấu `;` trong số hiệu tàu bay
là đủ để nhét lệnh tuỳ ý vào stack của engine — đúng kiểu lỗi mà cả lớp kiểm
chứng NLU được dựng ra để chặn, nên không thể để hở ở cửa sau.

Toạ độ mặc định KHÔNG bịa: đọc từ Phụ lục A bộ hồ sơ thiết kế V4.1 cụm Long
Thành — Tân Sơn Nhất (`FTS Server/data/ptb/lo_diem_phu_luc_A_V4_1.json`, 97 lộ
điểm WGS-84), cùng nguồn mà lớp kiểm chứng NLU dùng để tra điểm trọng yếu.
Riêng hướng bay / mực bay / tốc độ của tàu bay tập là tham số khai thác tuỳ
chọn cho một phiên gõ thử, không phải số liệu trích nguồn — chọn sao cho tàu ở
trên không (lớp kiểm chứng cần thế để không cảnh báo VNAV) và cách nhau đủ xa.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
_PHU_LUC_A = _REPO_ROOT / "FTS Server" / "data" / "ptb" / "lo_diem_phu_luc_A_V4_1.json"

#: Số hiệu tàu bay: chữ và số, không dấu cách, không ký tự phân tách lệnh.
_CALLSIGN_RE = re.compile(r"^[A-Z][A-Z0-9]{1,9}$")
#: Loại tàu bay theo mã ICAO.
_ACTYPE_RE = re.compile(r"^[A-Z][A-Z0-9]{1,5}$")

#: Bộ tàu bay tập mặc định: (số hiệu, loại, tên lộ điểm, hướng, mực bay ft, kt).
#: Lộ điểm là tên thật trong Phụ lục A; toạ độ tra từ tệp lúc chạy.
_DEFAULT_FLEET: tuple[tuple[str, str, str, int, int, int], ...] = (
    ("HVN101", "A321", "ANBOV", 70, 15000, 280),
    ("VJC202", "A320", "AKVUK", 250, 11000, 250),
    ("BAV303", "A320", "ATGAS", 90, 17000, 300),
)


class AircraftSpecError(ValueError):
    """Tham số tàu bay không hợp lệ, thông điệp sẵn sàng hiện cho người dùng."""


@dataclass(frozen=True)
class AircraftSpec:
    """Một tàu bay tập đã qua kiểm tham số."""

    callsign: str
    actype: str
    lat: float
    lon: float
    heading_deg: int
    altitude_ft: int
    speed_kt: int

    def to_command(self) -> str:
        """Dòng `CRE` theo đúng thứ tự tham số engine chờ đợi.

        `CRE acid, type, lat, lon, hdg, alt, spd` — xem `bluesky/stack`.
        """
        return (
            f"CRE {self.callsign},{self.actype},{self.lat:.6f},{self.lon:.6f},"
            f"{self.heading_deg},{self.altitude_ft},{self.speed_kt}"
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "callsign": self.callsign,
            "actype": self.actype,
            "lat": self.lat,
            "lon": self.lon,
            "heading_deg": self.heading_deg,
            "altitude_ft": self.altitude_ft,
            "speed_kt": self.speed_kt,
        }


def _require_number(value: Any, field: str, low: float, high: float) -> float:
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise AircraftSpecError(f"Trường '{field}' phải là số.")
    number = float(value)
    if number != number or not (low <= number <= high):
        raise AircraftSpecError(
            f"Trường '{field}' = {value} nằm ngoài khoảng cho phép [{low}, {high}]."
        )
    return number


def parse_spec(data: Any) -> AircraftSpec:
    """Kiểm và chuẩn hoá một mô tả tàu bay do client gửi lên."""
    if not isinstance(data, dict):
        raise AircraftSpecError("Mỗi tàu bay phải là một đối tượng JSON.")

    callsign = str(data.get("callsign", "")).upper().strip()
    if not _CALLSIGN_RE.match(callsign):
        raise AircraftSpecError(
            f"Số hiệu {callsign!r} không hợp lệ: cần 2–10 ký tự chữ/số,"
            " bắt đầu bằng chữ cái."
        )
    actype = str(data.get("actype", "")).upper().strip()
    if not _ACTYPE_RE.match(actype):
        raise AircraftSpecError(f"Loại tàu bay {actype!r} không hợp lệ (mã ICAO).")

    return AircraftSpec(
        callsign=callsign,
        actype=actype,
        lat=_require_number(data.get("lat"), "lat", -90.0, 90.0),
        lon=_require_number(data.get("lon"), "lon", -180.0, 180.0),
        heading_deg=int(_require_number(data.get("heading_deg", 0), "heading_deg", 0, 360)) % 360,
        # Trần 45 000 ft: trên mức đó không tàu bay vận tải nào trong BADA bay
        # được, nên một trị lớn hơn chắc chắn là lỗi nhập (nhầm mét với bộ).
        altitude_ft=int(_require_number(data.get("altitude_ft", 0), "altitude_ft", 0, 45000)),
        speed_kt=int(_require_number(data.get("speed_kt", 0), "speed_kt", 0, 600)),
    )


def parse_specs(items: Any) -> list[AircraftSpec]:
    """Kiểm cả danh sách, chặn luôn số hiệu trùng nhau trong cùng một lượt."""
    if not isinstance(items, list):
        raise AircraftSpecError("Trường 'aircraft' phải là một mảng.")
    if len(items) > 20:
        raise AircraftSpecError("Mỗi lượt tạo tối đa 20 tàu bay.")
    specs = [parse_spec(item) for item in items]
    seen: set[str] = set()
    for spec in specs:
        if spec.callsign in seen:
            raise AircraftSpecError(f"Số hiệu {spec.callsign} bị lặp trong danh sách.")
        seen.add(spec.callsign)
    return specs


def _load_waypoints(path: Path | None = None) -> dict[str, tuple[float, float]]:
    """Đọc toạ độ lộ điểm thật từ Phụ lục A V4.1."""
    source = path or _PHU_LUC_A
    try:
        data = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise AircraftSpecError(
            f"Không đọc được tập lộ điểm {source}: {exc}."
            " Hãy truyền danh sách tàu bay tường minh thay vì dùng bộ mặc định."
        ) from exc
    result: dict[str, tuple[float, float]] = {}
    for name, entry in (data.get("lo_diem") or {}).items():
        if isinstance(entry, dict) and "lat" in entry and "lon" in entry:
            result[str(name).upper()] = (float(entry["lat"]), float(entry["lon"]))
    return result


def default_fleet(path: Path | None = None) -> list[AircraftSpec]:
    """Bộ tàu bay tập mặc định, đặt trên lộ điểm thật.

    Dùng khi client gọi khởi phiên mà không nêu tàu bay nào — chỉ để có mục
    tiêu gõ thử huấn lệnh, không phải một kịch bản huấn luyện.
    """
    waypoints = _load_waypoints(path)
    fleet: list[AircraftSpec] = []
    for callsign, actype, fix, heading, altitude, speed in _DEFAULT_FLEET:
        position = waypoints.get(fix)
        if position is None:
            raise AircraftSpecError(
                f"Lộ điểm {fix} không có trong tập dữ liệu — không bịa toạ độ thay thế."
            )
        lat, lon = position
        fleet.append(
            AircraftSpec(
                callsign=callsign,
                actype=actype,
                lat=lat,
                lon=lon,
                heading_deg=heading,
                altitude_ft=altitude,
                speed_kt=speed,
            )
        )
    return fleet
