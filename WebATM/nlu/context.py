"""Bối cảnh mà lớp kiểm chứng cần: phiên mô phỏng + dữ liệu dẫn đường.

Tách khỏi `validator.py` để tệp đó chỉ còn LUẬT kiểm chứng, còn việc *lấy* dữ
liệu (đọc ACDATA/ROUTEDATA từ proxy, nạp điểm trọng yếu từ tệp) nằm riêng ở
đây. Cả hai lớp đều tiêm được từ ngoài vào, nên gói `nlu` test được mà không
cần engine và không cần chạm vào đĩa.
"""

from __future__ import annotations

import json
import re
from abc import ABC, abstractmethod
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

_M_TO_FT = 1.0 / 0.3048
_MS_TO_KT = 1.0 / 0.514444
_MS_TO_FPM = 60.0 / 0.3048

_FIX_RE = re.compile(r"^[A-Z][A-Z0-9]{1,5}$")

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
_AIRWAY_DIR = Path(__file__).resolve().parent.parent / "static" / "data" / "airways"
#: Phụ lục A của bộ hồ sơ thiết kế V4.1 (97 lộ điểm cụm Long Thành — Tân Sơn
#: Nhất). Nạp thêm vì bộ đường bay en-route không có các điểm thiết kế mới
#: (`DOVIN`, `LT7xx`, `TS9xx`, `RW23R`…), nên lệnh DCT tới chúng bị từ chối oan.
_PHU_LUC_A = _REPO_ROOT / "FTS Server" / "data" / "ptb" / "lo_diem_phu_luc_A_V4_1.json"


# ---------------------------------------------------------------------------
# Dữ liệu dẫn đường
# ---------------------------------------------------------------------------


class NavigationData(ABC):
    """Nguồn tra cứu điểm trọng yếu cho lệnh DCT."""

    available: bool = True

    @abstractmethod
    def has_fix(self, name: str) -> bool: ...

    @abstractmethod
    def fix_count(self) -> int: ...


class StaticNavigationData(NavigationData):
    """Tập điểm cho sẵn — dùng cho test và để tiêm cơ sở dữ liệu khác."""

    def __init__(self, fixes: Iterable[str], available: bool = True) -> None:
        self._fixes = frozenset(f.upper() for f in fixes)
        self.available = available

    def has_fix(self, name: str) -> bool:
        return name.upper() in self._fixes

    def fix_count(self) -> int:
        return len(self._fixes)


class AirwayNavigationData(NavigationData):
    """Điểm trọng yếu lấy từ dữ liệu đường bay thật của dự án.

    Hợp nhất hai nguồn:

    1. `WebATM/static/data/airways/airways_*.json` — đường bay EN-ROUTE (bản
       RNAV2 và bản ENR 3.1 cũ).
    2. `FTS Server/data/ptb/lo_diem_phu_luc_A_V4_1.json` — Phụ lục A của bộ hồ
       sơ thiết kế V4.1 cụm Long Thành — Tân Sơn Nhất (97 lộ điểm WGS-84).

    Nếu không đọc được tệp nào thì `available = False`, và lớp kiểm chứng sẽ
    chuyển từ "từ chối vì không có điểm" sang "cảnh báo vì không kiểm chứng
    được" — tuyệt đối không im lặng cho qua.

    Vì sao phải có nguồn 2: bộ en-route **không** chứa các điểm thiết kế mới
    của cụm LT-TSN (`DOVIN`, `LT7xx`/`LT8xx`, `TS9xx`, `RW23R`…). Thiếu chúng
    thì mọi lệnh `DCT` tới một điểm hợp lệ trên SID/STAR/IAP của Long Thành đều
    bị từ chối với lý do "không có trong dữ liệu dẫn đường" — từ chối oan.

    Lớp này chỉ trả lời câu hỏi **"tên này có phải điểm trọng yếu không"**, nên
    việc một số tên (`TS452`, `TS912`, `RW07R`…) tồn tại ở hai vị trí khác nhau
    giữa AIP đang hiệu lực và bản thiết kế V4.1 không ảnh hưởng tới kết quả.
    Đừng dùng lớp này để **tra toạ độ**.

    Phạm vi còn thiếu: điểm SID/STAR của các sân bay ngoài cụm LT-TSN.
    """

    def __init__(
        self, directory: Path | None = None, phu_luc_a: Path | None = None
    ) -> None:
        self._dir = directory or _AIRWAY_DIR
        self._phu_luc_a = _PHU_LUC_A if phu_luc_a is None else phu_luc_a
        self._fixes: frozenset[str] | None = None

    def _load(self) -> frozenset[str]:
        if self._fixes is not None:
            return self._fixes
        names: set[str] = set()
        for path in sorted(self._dir.glob("airways_*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            # Bản RNAV2 dùng khoá "airways", bản ENR 3.1 cũ dùng khoá "routes".
            for group in ("airways", "routes"):
                for item in data.get(group) or []:
                    for wpt in item.get("waypoints") or []:
                        name = str(wpt.get("name", "")).upper().strip()
                        if _FIX_RE.match(name):
                            names.add(name)
        try:
            data = json.loads(self._phu_luc_a.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            pass
        else:
            for name in data.get("lo_diem") or {}:
                name = str(name).upper().strip()
                if _FIX_RE.match(name):
                    names.add(name)
        self._fixes = frozenset(names)
        self.available = bool(names)
        return self._fixes

    def has_fix(self, name: str) -> bool:
        return name.upper() in self._load()

    def fix_count(self) -> int:
        return len(self._load())


# ---------------------------------------------------------------------------
# Ảnh chụp phiên mô phỏng
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class TrafficSnapshot:
    """Trạng thái tàu bay trong phiên, trích từ ACDATA/ROUTEDATA của proxy.

    `available = False` nghĩa là chưa kết nối engine hoặc chưa có dữ liệu —
    khi đó không thể khẳng định tàu bay có tồn tại hay không, nên lớp kiểm
    chứng hạ xuống mức cảnh báo thay vì từ chối thẳng.
    """

    available: bool = False
    callsigns: frozenset[str] = frozenset()
    types: Mapping[str, str] = field(default_factory=dict)
    altitude_ft: Mapping[str, float] = field(default_factory=dict)
    ground_speed_kt: Mapping[str, float] = field(default_factory=dict)
    #: Vệt bay (độ). ACDATA gửi `trk` chứ không gửi `hdg`; chênh lệch giữa hai
    #: trị số là do gió và không đáng kể với mục đích duy nhất của trường này:
    #: xác định phía quay ngắn hơn, phục vụ cảnh báo chiều quay của lệnh HDG.
    track_deg: Mapping[str, float] = field(default_factory=dict)
    #: Tốc độ lên/xuống (ft/phút, dương = leo). Lớp kiểm chứng cần nó để chặn
    #: lệnh `VS` không có tác dụng: engine chỉ dùng tốc độ lên/xuống khi còn
    #: chênh lệch độ cao, mà ACDATA KHÔNG phát `selalt` nên đây là dấu hiệu duy
    #: nhất cho biết tàu bay có đang bám một mực bay đích hay không.
    vertical_speed_fpm: Mapping[str, float] = field(default_factory=dict)
    routes: Mapping[str, tuple[str, ...]] = field(default_factory=dict)

    # -- dựng -------------------------------------------------------------
    @classmethod
    def empty(cls) -> TrafficSnapshot:
        return cls(available=False)

    @classmethod
    def from_traffic_data(
        cls,
        traffic_data: Mapping[str, Any] | None,
        route_cache: Mapping[str, Any] | None = None,
    ) -> TrafficSnapshot:
        """ACDATA dùng đơn vị SI (alt: mét, tas: m/s) — quy đổi tại đây."""
        if not traffic_data:
            return cls.empty()
        ids = [str(x).upper() for x in (traffic_data.get("id") or [])]
        if not ids:
            return cls(available=True)

        def column(key: str) -> list[Any]:
            values = list(traffic_data.get(key) or [])
            return values + [None] * (len(ids) - len(values))

        actypes = column("actype")
        alts = column("alt")
        tas = column("tas")
        trk = column("trk")
        vs = column("vs")

        types: dict[str, str] = {}
        altitude_ft: dict[str, float] = {}
        ground_speed_kt: dict[str, float] = {}
        track_deg: dict[str, float] = {}
        vertical_speed_fpm: dict[str, float] = {}
        for i, acid in enumerate(ids):
            if actypes[i]:
                types[acid] = str(actypes[i]).upper()
            if isinstance(alts[i], int | float):
                altitude_ft[acid] = float(alts[i]) * _M_TO_FT
            if isinstance(tas[i], int | float):
                ground_speed_kt[acid] = float(tas[i]) * _MS_TO_KT
            if isinstance(trk[i], int | float):
                track_deg[acid] = float(trk[i]) % 360.0
            if isinstance(vs[i], int | float):
                vertical_speed_fpm[acid] = float(vs[i]) * _MS_TO_FPM

        routes: dict[str, tuple[str, ...]] = {}
        for acid, entry in (route_cache or {}).items():
            if isinstance(entry, Mapping):
                names = entry.get("wpname") or []
                routes[str(acid).upper()] = tuple(
                    str(n).upper() for n in names if n is not None
                )

        return cls(
            available=True,
            callsigns=frozenset(ids),
            types=types,
            altitude_ft=altitude_ft,
            ground_speed_kt=ground_speed_kt,
            track_deg=track_deg,
            vertical_speed_fpm=vertical_speed_fpm,
            routes=routes,
        )

    @classmethod
    def from_proxy(cls, proxy: Any) -> TrafficSnapshot:
        if proxy is None:
            return cls.empty()
        return cls.from_traffic_data(
            getattr(proxy, "traffic_data", None),
            getattr(proxy, "route_data_cache", None),
        )

    # -- tra cứu ------------------------------------------------------------
    def has(self, callsign: str) -> bool:
        return callsign.upper() in self.callsigns

    def is_airborne(self, callsign: str) -> bool:
        """Đang bay = có độ cao trên 0 và đang có tốc độ.

        Ngưỡng cố ý rất thấp: mục đích chỉ để phân biệt tàu đang lăn/đỗ với tàu
        đã rời mặt đất, phục vụ câu cảnh báo VNAV.
        """
        acid = callsign.upper()
        return self.altitude_ft.get(acid, 0.0) > 50.0 and (
            self.ground_speed_kt.get(acid, 0.0) > 1.0
        )

    def route_of(self, callsign: str) -> tuple[str, ...] | None:
        return self.routes.get(callsign.upper())

    def track_of(self, callsign: str) -> float | None:
        return self.track_deg.get(callsign.upper())

    def vertical_speed_of(self, callsign: str) -> float | None:
        return self.vertical_speed_fpm.get(callsign.upper())
