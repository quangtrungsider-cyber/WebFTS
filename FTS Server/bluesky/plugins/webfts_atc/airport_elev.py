"""Tra cao do nguong CHC de quy doi MSL -> AGL.

VI SAO KHONG DUNG THANG MSL (nguoi dung yeu cau 28/12/2026): nguong "duoi
200 ft thi coi la mat dat" ma do theo MSL se sai hang ngan foot o cac san cao.
Do duoc tu AIP: Lien Khuong 962 m (3 156 ft), Pleiku 744 m (2 441 ft), Buon Ma
Thuot 527 m, Dien Bien 485 m. Mot tau bay dang DO tai Lien Khuong co alt MSL
~3 156 ft — lay MSL thi khong bao gio duoi 200 ft, bo loc mat tac dung hoan
toan o dung nhung san de xay ra bao gia nhat.

HAI NGUON, THEO THU TU UU TIEN:
  1. `FTS Server/data/runway_geometry/nguong_chc_tu_aip.json` — trich tu AIP
     AD 2.12, 44 nguong cua 20 san, da kiem chung chong AD 2.2 (18/18 lech
     <= 3 m). Day la nguon chinh.
  2. `configs/<kich_ban>_rules.json` — cao do nguong khai trong ho so luat.
     Phu cho VVTS va VVLT, hai san ma (1) chua gan duoc so hieu <-> toa do
     ("so toa do khac so hieu CHC", da ghi `can_xac_nhan` trong tep nguon).

SAN KHONG CO TRONG CA HAI NGUON: tra ve None. Noi goi PHAI xu ly None chu
khong duoc lang le quay ve MSL — xem `SoTraCaoDo.agl_ft()`.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

GOC = Path(__file__).resolve().parents[4]
TEP_AIP = GOC / "FTS Server" / "data" / "runway_geometry" / "nguong_chc_tu_aip.json"
THU_MUC_LUAT = Path(__file__).resolve().parent / "configs"

M_SANG_FT = 1.0 / 0.3048
#: Ban kinh coi la "thuoc san bay nay". 30 NM du de phu vung tiep can ma khong
#: cham san ke ben — doi gan nhat trong nuoc la VVTS/VVLT cach ~22 NM.
BAN_KINH_SAN_NM = 30.0
NM_SANG_M = 1852.0


def _cu_ly_nm(lat1, lon1, lat2, lon2) -> float:
    """Cu ly vong tron lon, don vi NM. Du chinh xac o thang do nay."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = (math.sin(dp / 2) ** 2
         + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2)
    return 2 * 6371000.0 * math.asin(min(1.0, math.sqrt(a))) / NM_SANG_M


class SoTraCaoDo:
    """Tra cao do nguong gan nhat. Nap mot lan, tra cuu bang quet tuyen tinh.

    So nguong trong ca nuoc duoi 60 nen quet tuyen tinh la du; dung cay khong
    gian o day la toi uu som, va lam kho doc mot thu von don gian.
    """

    def __init__(self, tep_aip: Path | None = None,
                 thu_muc_luat: Path | None = None) -> None:
        #: [(icao, so_hieu, lat, lon, cao_do_m, nguon)]
        self.nguong: list[tuple[str, str, float, float, float, str]] = []
        self._nap_aip(tep_aip or TEP_AIP)
        self._nap_luat(thu_muc_luat or THU_MUC_LUAT)

    # -------------------------------------------------------------- nap nguon
    def _nap_aip(self, tep: Path) -> None:
        if not tep.exists():
            return
        j = json.loads(tep.read_text(encoding="utf-8"))
        for icao, ds in (j.get("san_bay") or {}).items():
            for so, v in ds.items():
                if "cao_do_m" in v and "lat" in v:
                    self.nguong.append((icao, so, v["lat"], v["lon"],
                                        v["cao_do_m"], "AIP AD 2.12"))

    def _nap_luat(self, thu_muc: Path) -> None:
        """Bo sung tu ho so luat — CHI cho san chua co trong nguon AIP.

        Khong ghi de nguon AIP: AIP la tai lieu goc, ho so luat la ban sao da
        qua tay nguoi. Trung nhau thi giu AIP.
        """
        da_co = {i for i, *_ in self.nguong}
        if not thu_muc.exists():
            return
        for tep in sorted(thu_muc.glob("*_rules.json")):
            try:
                j = json.loads(tep.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            for icao, sb in (j.get("san_bay") or {}).items():
                if icao in da_co or not isinstance(sb, dict):
                    continue
                for so, v in (sb.get("nguong_chc") or {}).items():
                    if isinstance(v, dict) and "cao_do_m" in v and "lat" in v:
                        self.nguong.append((icao, so, v["lat"], v["lon"],
                                            v["cao_do_m"], tep.name))

    # ------------------------------------------------------------------ tra cuu
    def nguong_gan_nhat(self, lat: float, lon: float):
        """(icao, so_hieu, cu_ly_nm, cao_do_m, nguon) hoac None neu qua xa."""
        if not self.nguong:
            return None
        tot = None
        for icao, so, la, lo, cd, ng in self.nguong:
            d = _cu_ly_nm(lat, lon, la, lo)
            if tot is None or d < tot[2]:
                tot = (icao, so, d, cd, ng)
        if tot is None or tot[2] > BAN_KINH_SAN_NM:
            return None
        return tot

    def agl_ft(self, lat: float, lon: float, alt_msl_ft: float):
        """Do cao tren mat dat (ft), hoac None neu khong biet cao do san.

        Tra None chu KHONG lang le tra ve `alt_msl_ft`: noi goi phai biet la
        dang thieu du lieu de con lui ve tieu chi khac va ghi canh bao.
        """
        g = self.nguong_gan_nhat(lat, lon)
        if g is None:
            return None
        return alt_msl_ft - g[3] * M_SANG_FT

    def thong_ke(self) -> dict:
        """De ghi nhat ky luc khoi dong — biet ngay dang phu duoc bao nhieu."""
        theo_nguon: dict[str, set[str]] = {}
        for icao, _, _, _, _, ng in self.nguong:
            theo_nguon.setdefault(ng, set()).add(icao)
        return {
            "so_nguong": len(self.nguong),
            "so_san": len({i for i, *_ in self.nguong}),
            "theo_nguon": {k: sorted(v) for k, v in theo_nguon.items()},
        }
