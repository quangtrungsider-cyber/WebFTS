"""Hinh hoc duong CHC — chieu vi tri tau bay len truc tiep can.

Bo loc Safety Net can bon so cho moi tau bay (xem `safety_net_cd.TrangThai`):
  `rwy`              duong CHC dang tiep can
  `cach_nguong_nm`   cu ly toi nguong, DOC THEO truc
  `lech_truc_nm`     lech ngang so voi tim duong CHC
  `trong_hop_chc`    dang nam trong hop duong CHC nao

Tep nay tinh bon so do tu `nguong_chc_tu_aip.json` (44 nguong / 20 san, trich
tu AIP AD 2.12) + `configs/*_rules.json` (VVTS, VVLT).

QUY UOC HUONG — cho de sai nhat:
`true_brg_deg` trong AIP la huong HA CANH, tuc huong tau bay bay khi cham banh
va chay da. Truc TIEP CAN vi vay keo nguoc lai, ve phia `true_brg_deg + 180`.
Mot tau bay dang tiep can CHC 25L (huong ha canh 249°) thi nam ve phia 69° so
voi nguong, va dang bay theo huong ~249°.

PHEP CHIEU: equirectangular quanh chinh nguong CHC. O cu ly duoi 30 NM va vi
do Viet Nam, sai so duoi 0,1 % — khong dang ke so voi dung sai 0,5 NM cua bo
loc. Dung cong thuc cau o day la chinh xac gia tao.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

GOC = Path(__file__).resolve().parents[4]
TEP_AIP = GOC / "FTS Server" / "data" / "runway_geometry" / "nguong_chc_tu_aip.json"
THU_MUC_LUAT = Path(__file__).resolve().parent / "configs"

NM_SANG_M = 1852.0
BAN_KINH_TD_M = 6371000.0


class Nguong:
    """Mot nguong duong CHC: toa do, huong ha canh, chieu dai cong bo."""

    __slots__ = ("icao", "so_hieu", "lat", "lon", "brg_ha_canh", "dai_m", "nguon")

    def __init__(self, icao, so_hieu, lat, lon, brg, dai_m, nguon):
        self.icao = icao
        self.so_hieu = so_hieu
        self.lat = float(lat)
        self.lon = float(lon)
        self.brg_ha_canh = float(brg) % 360.0
        self.dai_m = float(dai_m) if dai_m else 0.0
        self.nguon = nguon

    def chieu(self, lat: float, lon: float) -> tuple[float, float]:
        """(doc_truc_m, ngang_m) cua diem so voi nguong.

        `doc_truc_m` DUONG khi diem nam ve phia TIEP CAN (truoc nguong), AM khi
        nam qua nguong ve phia chay da. `ngang_m` duong = lech sang phai so voi
        huong ha canh.
        """
        p0 = math.radians(self.lat)
        dx = math.radians(lon - self.lon) * math.cos(p0) * BAN_KINH_TD_M   # dong
        dy = math.radians(lat - self.lat) * BAN_KINH_TD_M                  # bac
        a = math.radians(self.brg_ha_canh)
        # Vector don vi theo huong ha canh (bac = +y, dong = +x).
        ux, uy = math.sin(a), math.cos(a)
        doc = dx * ux + dy * uy          # duong = ve phia chay da
        ngang = dx * uy - dy * ux        # duong = ben phai huong ha canh
        return -doc, ngang               # doi dau: duong = phia tiep can


class HinhHocCHC:
    """Nap toan bo nguong mot lan roi tra cuu."""

    def __init__(self, tep_aip: Path | None = None,
                 thu_muc_luat: Path | None = None) -> None:
        self.nguong: list[Nguong] = []
        self._nap_aip(tep_aip or TEP_AIP)
        self._nap_luat(thu_muc_luat or THU_MUC_LUAT)

    def _nap_aip(self, tep: Path) -> None:
        if not tep.exists():
            return
        j = json.loads(tep.read_text(encoding="utf-8"))
        for icao, ds in (j.get("san_bay") or {}).items():
            for so, v in ds.items():
                if "lat" in v and "true_brg_deg" in v:
                    self.nguong.append(Nguong(icao, so, v["lat"], v["lon"],
                                              v["true_brg_deg"],
                                              v.get("dai_cong_bo_m"),
                                              "AIP AD 2.12"))

    def _nap_luat(self, thu_muc: Path) -> None:
        """Bo sung cho san CHUA co trong AIP. Khong ghi de — AIP la goc."""
        da_co = {n.icao for n in self.nguong}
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
                    if isinstance(v, dict) and "lat" in v and "huong_thuc_deg" in v:
                        self.nguong.append(Nguong(icao, so, v["lat"], v["lon"],
                                                  v["huong_thuc_deg"],
                                                  v.get("dai_m"), tep.name))

    # ------------------------------------------------------------------ tra cuu
    def trong_hop(self, lat: float, lon: float,
                  nua_rong_m: float, dai_hop_m: float) -> frozenset[str]:
        """TAT CA so hieu CHC ma diem dang nam trong hop. Rong = khong o dau ca.

        TRA VE TAP chu khong tra mot so hieu — do duoc 28/12/2026: diem da qua
        nguong 25L mot hai dam nam trong hop cua 07R, vi 25L va 07R la HAI DAU
        CUA CUNG MOT DUONG. Neu tra ve moi "07R" thi phep kiem xam nhap duong
        CHC ("tau bay dang tiep can 25L, co tau bay khac tren 25L khong?") se
        truot va BO SOT canh bao. Tra ve ca tap thi noi goi chi can hoi
        `x.rwy in y.trong_hop_chc`.

        Hop keo tu nguong THEO CHIEU HA CANH (doc_truc_m am dan).
        """
        ra = set()
        for n in self.nguong:
            doc, ngang = n.chieu(lat, lon)
            if abs(ngang) <= nua_rong_m and -dai_hop_m <= doc <= 0.0:
                ra.add(n.so_hieu)
        return frozenset(ra)

    def gan_truc_tiep_can(self, lat: float, lon: float, huong_bay_deg: float,
                          max_cu_ly_nm: float = 25.0,
                          max_lech_ngang_nm: float = 2.0,
                          max_lech_huong_deg: float = 45.0):
        """Gan tau bay vao truc tiep can phu hop nhat.

        Tra ve (so_hieu, cach_nguong_nm, lech_truc_nm, lech_huong_deg) hoac
        None neu khong truc nao hop.

        CHON TRUC NAO: trong so truc thoa ca ba dieu kien (dung phia tiep can,
        lech ngang va lech huong trong gioi han), chon truc co LECH NGANG nho
        nhat. Khong chon theo cu ly: hai duong song song cach nhau 300-400 m
        thi cu ly gan nhu bang nhau, lech ngang moi phan biet duoc.
        """
        tot = None
        for n in self.nguong:
            doc, ngang = n.chieu(lat, lon)
            if doc <= 0.0:                      # da qua nguong, khong phai tiep can
                continue
            cu_ly_nm = doc / NM_SANG_M
            ngang_nm = ngang / NM_SANG_M
            if cu_ly_nm > max_cu_ly_nm or abs(ngang_nm) > max_lech_ngang_nm:
                continue
            lech_h = abs((huong_bay_deg - n.brg_ha_canh + 180.0) % 360.0 - 180.0)
            if lech_h > max_lech_huong_deg:
                continue
            if tot is None or abs(ngang_nm) < abs(tot[2]):
                tot = (n.so_hieu, cu_ly_nm, ngang_nm, lech_h)
        return tot

    def thong_ke(self) -> dict:
        theo_nguon: dict[str, set[str]] = {}
        for n in self.nguong:
            theo_nguon.setdefault(n.nguon, set()).add(n.icao)
        return {"so_nguong": len(self.nguong),
                "so_san": len({n.icao for n in self.nguong}),
                "theo_nguon": {k: sorted(v) for k, v in theo_nguon.items()}}
