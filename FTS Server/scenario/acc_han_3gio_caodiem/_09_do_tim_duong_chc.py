"""Buoc 9 -- Do lech ngang so voi tim duong CHC 11L cua VVNB, tren CA HAI ban
kich ban (ban goc va ban _PT da ghep phuong thuc cong bo).

DOC LAP voi bo sinh kich ban: doc thang tep .scn da sinh (phan tich lenh MOVE),
khong import ham nao cua _04/_07. Moc tim duong CHC lay tu toa do CONG BO
(ILS X 11L Coding, so hoa trong WebATM/server/vvnb_procedures.py), khong lay tu
du lieu giam sat.

BAY DO DAC da mac va phai tranh: dung "khoang cach toi da giac duong CHC" se lan
lon giua "dung truc nhung con xa" va "lech truc". O day do LECH NGANG so voi tim
KEO DAI -- dau am = lech sang trai khi nhin theo huong tiep can.

Ghi ket qua ra kqua_do_tim_chc.json de bao cao Word doc truc tiep.
"""
from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FTS = HERE.parent.parent
sys.path.insert(0, str(FTS.parent))

from WebATM.server.vvnb_procedures import _WP_COORDS as WAYPOINTS  # noqa: E402

# Hai moc tren truc tiep can 11L, lay tu toa do cong bo:
#   NB601 -- diem cuoi chang tiep can chot (FAF ILS X 11L)
#   RW11L -- nguong duong CHC 11L
FAF = WAYPOINTS["NB601"]
NGUONG = WAYPOINTS["RW11L"]

# Chi do trong pha tiep can: 12 km cuoi truoc nguong, duoi 4000 ft.
CU_LY_TOI_DA_KM = 12.0
CAO_DO_TOI_DA_FT = 4000.0

NM = 1852.0
# Dang lenh trong tep .scn: "hh:mm:ss.ss>MOVE acid,lat,lon,alt,hdg,spd,vs"
# va              "hh:mm:ss.ss>CRE acid,type,lat,lon,hdg,alt,spd"
RE_MOVE = re.compile(
    r"^[\d:.]+\s*>\s*MOVE\s+([^,]+),([-\d.]+),([-\d.]+),([-\d.]+)", re.IGNORECASE)
RE_CRE = re.compile(
    r"^[\d:.]+\s*>\s*CRE\s+([^,]+),[^,]+,([-\d.]+),([-\d.]+),[-\d.]+,([-\d.]+)",
    re.IGNORECASE)


def xy(lat: float, lon: float) -> tuple[float, float]:
    """Chieu phang cuc bo quanh nguong 11L, don vi met."""
    return (
        (lon - NGUONG[1]) * math.cos(math.radians(NGUONG[0])) * 111_320.0,
        (lat - NGUONG[0]) * 110_574.0,
    )


# Vector don vi doc truc tiep can, huong tu FAF ve nguong.
_fx, _fy = xy(*FAF)
_d = math.hypot(_fx, _fy)
UX, UY = -_fx / _d, -_fy / _d          # doc truc, chieu bay
HUONG_DEG = (math.degrees(math.atan2(UX, UY)) + 360.0) % 360.0


def do_mot_tep(tep: Path) -> dict:
    lech: list[float] = []
    tau: set[str] = set()
    for dong in tep.read_text(encoding="utf-8", errors="replace").splitlines():
        s = dong.strip()
        m = RE_MOVE.match(s) or RE_CRE.match(s)
        if not m:
            continue
        acid, la, lo, alt = m.group(1), float(m.group(2)), float(m.group(3)), float(m.group(4))
        if alt > CAO_DO_TOI_DA_FT:
            continue
        x, y = xy(la, lo)
        doc = x * UX + y * UY                      # duong = da qua nguong
        if not (-CU_LY_TOI_DA_KM * 1000.0 <= doc <= 0.0):
            continue
        ngang = x * UY - y * UX                    # am = lech trai
        lech.append(ngang)
        tau.add(acid)
    lech.sort()
    n = len(lech)
    if n == 0:
        return {"tep": tep.name, "so_diem": 0, "so_tau_bay": 0}
    return {
        "tep": tep.name,
        "so_diem": n,
        "so_tau_bay": len(tau),
        "lech_ngang_trung_vi_m": round(lech[n // 2], 1),
        "p5_m": round(lech[int(n * 0.05)], 1),
        "p95_m": round(lech[int(n * 0.95)], 1),
        "tan_mat_m": round(lech[int(n * 0.95)] - lech[int(n * 0.05)], 1),
        "lech_tuyet_doi_lon_nhat_m": round(max(abs(lech[0]), abs(lech[-1])), 1),
    }


def main() -> None:
    cap = [
        ("2026-11-25 13:00", "HAN_20261125_1300Z.scn", "HAN_20261125_1300Z_PT.scn"),
        ("2026-11-26 02:00", "HAN_20261126_0200Z.scn", "HAN_20261126_0200Z_PT.scn"),
        ("2026-11-26 09:00", "HAN_20261126_0900Z.scn", "HAN_20261126_0900Z_PT.scn"),
    ]
    kq = []
    print(f"Truc tiep can 11L: FAF NB601 -> nguong RW11L, huong {HUONG_DEG:.1f} do")
    print(f"Pham vi do: {CU_LY_TOI_DA_KM:.0f} km cuoi truoc nguong, duoi "
          f"{CAO_DO_TOI_DA_FT:.0f} ft\n")
    for gio, goc, pt in cap:
        a = do_mot_tep(HERE / goc)
        b = do_mot_tep(HERE / pt)
        kq.append({"gio_utc": gio, "ban_goc": a, "ban_ghep_phuong_thuc": b})
        print(f"--- {gio} ---")
        for nhan, r in (("Ban goc ", a), ("Ban _PT ", b)):
            if not r["so_diem"]:
                print(f"  {nhan}: khong co diem nao trong pham vi do")
                continue
            print(f"  {nhan}: {r['lech_ngang_trung_vi_m']:+8.1f} m "
                  f"(p5 {r['p5_m']:+.1f} / p95 {r['p95_m']:+.1f}, "
                  f"{r['so_diem']} diem / {r['so_tau_bay']} tau bay)")
        print()

    ra = {
        "_mo_ta": "Lech ngang so voi tim duong CHC 11L keo dai, do thang tren tep .scn.",
        "_moc": {
            "nguon": "Toa do cong bo ILS X 11L Coding (vvnb_procedures.py)",
            "FAF_NB601": list(FAF),
            "nguong_RW11L": list(NGUONG),
            "huong_tiep_can_deg": round(HUONG_DEG, 1),
        },
        "_pham_vi_do": {
            "cu_ly_toi_da_km": CU_LY_TOI_DA_KM,
            "cao_do_toi_da_ft": CAO_DO_TOI_DA_FT,
            "quy_uoc_dau": "am = lech sang trai khi nhin theo huong tiep can",
        },
        "ket_qua": kq,
    }
    (HERE / "kqua_do_tim_chc.json").write_text(
        json.dumps(ra, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Da ghi kqua_do_tim_chc.json")


if __name__ == "__main__":
    main()
