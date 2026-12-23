"""Dự báo xung đột: điểm tiếp cận gần nhất (CPA) giữa mọi cặp tàu bay.

## Vì sao tính ở máy chủ chứ không ở trình duyệt

Ba lý do, theo thứ tự quan trọng:

1. **Một nguồn sự thật.** Cùng con số phải xuất hiện ở băng cảnh báo, ở bảng
   strip và (về sau) ở hồ sơ đánh giá học viên. Tính lại ở ba nơi là ba cơ hội
   lệch nhau.
2. **Kiểm thử được.** Hình học CPA là thứ sai lặng lẽ: đổi dấu `tcpa` thì cảnh
   báo vẫn hiện, chỉ là cho cặp tàu **đang rời xa nhau**. Ở Python thì bộ test
   đóng đinh được từng trường hợp.
3. **Trùng khớp với engine.** Kết xuất dưới đây là bản chuyển thể trực tiếp của
   `FTS Server/bluesky/traffic/asas/statebased.py` (`StateBased.detect`) sang
   Python thuần, cùng công thức, cùng xấp xỉ mặt phẳng `kwikqdrdist`. Nhờ vậy
   khi về sau bật `ASAS ON` trên node huấn luyện, hai bên nói cùng một ngôn
   ngữ thay vì cãi nhau vài chục giây `tcpa`.

## Thuật toán (nguyên văn từ engine)

Ngoại suy THẲNG từ vị trí, vệt bay, tốc độ đối đất và tốc độ leo/hạ hiện tại:

* vị trí tương đối `(dx, dy)` từ `qdr`/`dist` theo xấp xỉ mặt phẳng;
* vận tốc tương đối `(du, dv)` từ `gs·sin(trk)`, `gs·cos(trk)`;
* `tcpa = -(du·dx + dv·dy) / |v_rel|²` — thời điểm hai tàu gần nhau nhất;
* `dcpa² = |dist² - tcpa²·|v_rel|²|` — khoảng cách ngang tại thời điểm đó;
* xung đột ngang khi `dcpa < RPZ`; khoảng `[tin, tout]` là lúc vào/ra vùng;
* theo chiều đứng: thời điểm cắt hai mặt `±HPZ` từ `dalt` và `dvs`;
* **xung đột** khi hai khoảng thời gian giao nhau, còn hiệu lực (`tout > 0`) và
  bắt đầu trong tầm nhìn trước.

Giới hạn đã biết, không giấu: đây là ngoại suy thẳng, **không** đọc kế hoạch
bay. Tàu bay sắp rẽ theo lộ trình sẽ bị báo nhầm, và tàu bay đang bay thẳng vào
nhau mà sắp rẽ ra thì vẫn bị báo. Màn hình ra-đa thật cũng vậy; giá trị nằm ở
chỗ ước lượng nhanh, không phải dự báo quỹ đạo.

Một hệ quả của việc chuyển thể nguyên văn: cặp tàu bay **bay song song cùng
tốc độ** cho `|v_rel| ≈ 0`. Engine chặn bằng `max(|dv²|, 1e-6)`; ở đây giữ đúng
cách chặn đó, nên `tcpa` ra một trị khổng lồ rồi bị loại ở bước tầm nhìn trước
— chứ không chia cho 0.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from .separation import SeparationStandard

#: Hệ số quy đổi, lấy đúng trị của `bluesky/tools/aero`.
NM_TO_M = 1852.0
FT_TO_M = 0.3048
KT_TO_MS = 0.514444
#: ft/phút → m/s.
FPM_TO_MS = FT_TO_M / 60.0

#: Bán kính Trái Đất mà `kwikqdrdist` dùng, mét.
_EARTH_RADIUS_M = 6371000.0

#: Chặn dưới của bình phương tốc độ tương đối — xem ghi chú đầu tệp.
_MIN_REL_SPEED2 = 1e-6


@dataclass(frozen=True)
class ConflictTrack:
    """Đầu vào tối thiểu để tính CPA cho một tàu bay.

    Đơn vị là đơn vị HÀNG KHÔNG (ft, kt, ft/phút) để khớp với
    `/api/training/traffic`; việc quy sang SI nằm gọn trong `_to_si`.
    """

    callsign: str
    lat: float
    lon: float
    altitude_ft: float
    speed_kt: float
    track_deg: float
    vertical_speed_fpm: float = 0.0


@dataclass(frozen=True)
class ConflictPair:
    """Một cặp tàu bay được dự báo vi phạm phân cách."""

    first: str
    second: str
    #: Giây tới điểm tiếp cận gần nhất. Âm = đã qua CPA (vẫn báo khi còn trong
    #: vùng bảo vệ).
    tcpa_s: float
    #: Khoảng cách ngang tại CPA, hải lý.
    dcpa_nm: float
    #: Khoảng cách ngang HIỆN TẠI, hải lý.
    distance_nm: float
    #: Chênh mực bay hiện tại, bộ (trị tuyệt đối).
    vertical_sep_ft: float
    #: Giây tới lúc bắt đầu vi phạm cả hai chiều.
    time_to_violation_s: float
    #: `True` khi phân cách ĐANG bị vi phạm (loss of separation), không phải dự báo.
    is_violation: bool
    #: Toạ độ hai tàu lúc tính, để vẽ đường nối trên màn hình ra-đa.
    first_position: tuple[float, float]
    second_position: tuple[float, float]

    def to_dict(self) -> dict[str, Any]:
        return {
            "first": self.first,
            "second": self.second,
            "tcpa_s": round(self.tcpa_s, 1),
            "dcpa_nm": round(self.dcpa_nm, 2),
            "distance_nm": round(self.distance_nm, 2),
            "vertical_sep_ft": round(self.vertical_sep_ft),
            "time_to_violation_s": round(self.time_to_violation_s, 1),
            "is_violation": self.is_violation,
            "first_lat": self.first_position[0],
            "first_lon": self.first_position[1],
            "second_lat": self.second_position[0],
            "second_lon": self.second_position[1],
        }


def kwik_qdr_dist(
    lat_a: float, lon_a: float, lat_b: float, lon_b: float
) -> tuple[float, float]:
    """Phương vị (độ) và cự ly (hải lý) theo xấp xỉ mặt phẳng của engine.

    Chuyển thể nguyên văn `bluesky.tools.geo.kwikqdrdist`. Cố ý KHÔNG dùng công
    thức haversine hay Vincenty: sai lệch so với engine quan trọng hơn sai lệch
    so với mặt cầu thật, vì con số này sẽ phải đối chiếu với `tcpamax` của
    engine khi bật phát hiện xung đột trong máy.
    """
    dlat = math.radians(lat_b - lat_a)
    dlon = math.radians(((lon_b - lon_a) + 180.0) % 360.0 - 180.0)
    cavelat = math.cos(math.radians(lat_a + lat_b) * 0.5)

    dangle = math.sqrt(dlat * dlat + dlon * dlon * cavelat * cavelat)
    dist_nm = _EARTH_RADIUS_M * dangle / NM_TO_M
    qdr_deg = math.degrees(math.atan2(dlon * cavelat, dlat)) % 360.0
    return qdr_deg, dist_nm


def _to_si(track: ConflictTrack) -> tuple[float, float, float, float]:
    """`(u, v, alt_m, vs_ms)` — vận tốc ngang theo Đông/Bắc, m/s."""
    trk = math.radians(track.track_deg)
    speed_ms = track.speed_kt * KT_TO_MS
    return (
        speed_ms * math.sin(trk),
        speed_ms * math.cos(trk),
        track.altitude_ft * FT_TO_M,
        track.vertical_speed_fpm * FPM_TO_MS,
    )


def _pair_cpa(
    own: ConflictTrack,
    other: ConflictTrack,
    rpz_m: float,
    hpz_m: float,
    lookahead_s: float,
) -> ConflictPair | None:
    """Xét MỘT cặp. Trả `None` khi cặp này không có xung đột trong tầm nhìn."""
    qdr_deg, dist_nm = kwik_qdr_dist(own.lat, own.lon, other.lat, other.lon)
    dist_m = dist_nm * NM_TO_M

    qdr_rad = math.radians(qdr_deg)
    dx = dist_m * math.sin(qdr_rad)
    dy = dist_m * math.cos(qdr_rad)

    own_u, own_v, own_alt, own_vs = _to_si(own)
    oth_u, oth_v, oth_alt, oth_vs = _to_si(other)

    # Vận tốc của `other` SO VỚI `own` — cùng chiều quy chiếu với `(dx, dy)` là
    # vị trí của `other` so với `own`. Nhờ vậy `r(t) = r₀ + t·(du, dv)` và
    # `tcpa = -(r₀·v_rel)/|v_rel|²` mang dấu đúng: dương là **sắp** tới điểm
    # tiếp cận gần nhất, âm là đã qua.
    #
    # Engine viết `du = ownu - intu.T`, đọc qua chú thích thì tưởng là
    # "own trừ intruder", nhưng `(1,n) - (n,1)` broadcast ra phần tử
    # `[a,b] = ownu[b] - intu[a]`, tức chỉ số bị HOÁN VỊ so với `dx`. Với
    # `ownship is intruder` (trường hợp duy nhất engine dùng) kết quả đúng bằng
    # `v_intruder - v_ownship`. Bản port đầu tiên ở đây chép theo chú thích nên
    # `tcpa` ngược dấu — cảnh báo vẫn hiện, chỉ là hiện cho cặp đang RỜI XA
    # nhau. Đúng cái bẫy mà ghi chú đầu tệp nói tới.
    du = oth_u - own_u
    dv = oth_v - own_v
    dv2 = du * du + dv * dv
    if abs(dv2) < _MIN_REL_SPEED2:
        dv2 = _MIN_REL_SPEED2
    vrel = math.sqrt(dv2)

    tcpa = -(du * dx + dv * dy) / dv2
    dcpa2 = abs(dist_m * dist_m - tcpa * tcpa * dv2)

    r2 = rpz_m * rpz_m
    horizontal = dcpa2 < r2
    if not horizontal:
        return None

    # Nửa quãng đường đi trong vùng bảo vệ, quy sang thời gian.
    dt_in_hor = math.sqrt(max(0.0, r2 - dcpa2)) / vrel
    tin_hor = tcpa - dt_in_hor
    tout_hor = tcpa + dt_in_hor

    # Chiều đứng: thời điểm cắt hai mặt ±HPZ.
    dalt = own_alt - oth_alt
    dvs = own_vs - oth_vs
    if abs(dvs) < 1e-6:
        # Không ai leo/hạ tương đối với ai: hoặc đang chồng mực suốt, hoặc không
        # bao giờ. Engine để phép chia sinh ±inf rồi `minimum/maximum` lo phần
        # còn lại; ở đây viết thẳng ra cho đọc được.
        if abs(dalt) < hpz_m:
            tin_ver, tout_ver = -math.inf, math.inf
        else:
            return None
    else:
        t_hi = (dalt + hpz_m) / -dvs
        t_lo = (dalt - hpz_m) / -dvs
        tin_ver, tout_ver = min(t_hi, t_lo), max(t_hi, t_lo)

    tin_conf = max(tin_ver, tin_hor)
    tout_conf = min(tout_ver, tout_hor)

    if not (tin_conf <= tout_conf and tout_conf > 0.0 and tin_conf < lookahead_s):
        return None

    is_violation = dist_m < rpz_m and abs(dalt) < hpz_m
    return ConflictPair(
        first=own.callsign,
        second=other.callsign,
        tcpa_s=tcpa,
        dcpa_nm=math.sqrt(dcpa2) / NM_TO_M,
        distance_nm=dist_nm,
        vertical_sep_ft=abs(dalt) / FT_TO_M,
        # `tin_conf` có thể là -inf (đã ở trong vùng từ trước); kẹp về 0 để con
        # số hiện lên giao diện luôn đọc được.
        time_to_violation_s=max(0.0, tin_conf) if tin_conf > -math.inf else 0.0,
        is_violation=is_violation,
        first_position=(own.lat, own.lon),
        second_position=(other.lat, other.lon),
    )


def detect(
    tracks: list[ConflictTrack],
    standard: SeparationStandard,
) -> list[ConflictPair]:
    """Xét MỌI cặp tàu bay, trả danh sách cặp xung đột, gần nhất lên đầu.

    Độ phức tạp O(n²) là cố ý: một phiên huấn luyện có hàng chục tàu bay, tức
    vài trăm cặp mỗi giây — rẻ hơn nhiều so với việc nuôi một cấu trúc không
    gian và phải chứng minh nó không bỏ sót cặp nào.
    """
    rpz_m = standard.rpz_nm * NM_TO_M
    hpz_m = standard.hpz_ft * FT_TO_M
    lookahead_s = standard.lookahead_s

    pairs: list[ConflictPair] = []
    for i in range(len(tracks)):
        for j in range(i + 1, len(tracks)):
            pair = _pair_cpa(tracks[i], tracks[j], rpz_m, hpz_m, lookahead_s)
            if pair is not None:
                pairs.append(pair)

    # Vi phạm thật đứng trước dự báo; trong cùng nhóm thì cặp sắp xảy ra trước.
    pairs.sort(key=lambda p: (not p.is_violation, p.time_to_violation_s))
    return pairs


def tracks_from_aircraft(aircraft: list[dict[str, Any]]) -> list[ConflictTrack]:
    """Lọc danh sách tàu bay của `TrainingSession.traffic()` thành đầu vào CPA.

    Bỏ qua tàu bay thiếu bất kỳ trường nào trong bộ tối thiểu, thay vì thay
    bằng 0: một tàu bay không có vệt bay mà coi như đang bay hướng 000 sẽ sinh
    ra cảnh báo bịa.
    """
    result: list[ConflictTrack] = []
    for item in aircraft:
        lat, lon = item.get("lat"), item.get("lon")
        alt, spd, trk = item.get("altitude_ft"), item.get("speed_kt"), item.get("track_deg")
        if not all(isinstance(v, int | float) for v in (lat, lon, alt, spd, trk)):
            continue
        vs = item.get("vertical_speed_fpm")
        result.append(
            ConflictTrack(
                callsign=str(item.get("callsign", "")).upper(),
                lat=float(lat),  # type: ignore[arg-type]
                lon=float(lon),  # type: ignore[arg-type]
                altitude_ft=float(alt),  # type: ignore[arg-type]
                speed_kt=float(spd),  # type: ignore[arg-type]
                track_deg=float(trk),  # type: ignore[arg-type]
                vertical_speed_fpm=float(vs) if isinstance(vs, int | float) else 0.0,
            )
        )
    return result


__all__ = [
    "ConflictPair",
    "ConflictTrack",
    "detect",
    "kwik_qdr_dist",
    "tracks_from_aircraft",
]
