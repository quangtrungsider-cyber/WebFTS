"""Do thoi gian bay AGSIS -> LT754 cua HVN307 (B789) de keo dai lo trinh.

VI SAO CAN TEP NAY
------------------
Trong VVLT-48CHUYEN-LT754-23R23L.scn, HVN307 (cap 1) duoc THA NGAY TAI LT754 o
3.000 ft, chi cach nguong 23R 10,5 NM -- trong khi 23 chuyen den con lai duoc
tha tai diem vao STAR, cach nguong 30,6-140,0 NM. Truong `diem_tha_arr` cua
plan.json ghi ro: "LT754" cho HVN307, "AGSIS" cho HVN409/VJC863 cung phuong
thuc. Do la HE QUA CO Y cua T_base: cap 1 phai qua LT754 luc 960 s, ma bay tu
AGSIS het ~1.252 s, nen tha tai AGSIS se can t_spawn am.

Trong kich ban GOP TSNLT-25-23-CHIA48 thi khac: nhanh LT da duoc doi +480 s nen
HVN307 qua LT754 luc 1.440 s -- DU cho de tha tai AGSIS. Vi the o day keo dai
duoc lo trinh ma KHONG dung toi bat ky chuyen LT nao khac (chu du an chot
28/12/2026: "chi sua HVN307").

NGUYEN TAC
----------
Thoi gian bay phai DO bang mo phong, khong uoc luong -- huong dan muc 4.3:
"Uoc luong thoi gian bay sai hang chuc giay" (trung binh 52 s, lon nhat 85 s).
HVN307 la B789 con HVN409 la A359: cung hang HEAVY, cung lich toc do tiep can,
nhung hieu nang BADA khac nhau nen KHONG duoc muon so cua HVN409.

Dau vao : Kich_ban_TSN-LT_NEW/VVLT-48CHUYEN-LT754-23R23L.scn (khoi lenh HVN409
          -- cung STAR AGSIS 9P, cung Transition TEGAR), loai tau cua HVN307
          trong tsnlt_chia48_25_23_rules.json
Dau ra  : TSNLT-25-23-CHIA48.hvn307.json
"""
from __future__ import annotations

import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from _probe_tsnlt_48x2 import chay_mot, vincenty  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
TEN = "TSNLT-25-23-CHIA48"
SCN_LT = os.path.join(HERE, "Kich_ban_TSN-LT_NEW",
                      "VVLT-48CHUYEN-LT754-23R23L.scn")
RULES = os.path.join(HERE, "tsnlt_chia48_25_23_rules.json")
OUT = os.path.join(HERE, f"{TEN}.hvn307.json")

MAU = "HVN409"          # cung AGSIS 9P / Transition TEGAR, co lo trinh DAY DU
DICH = "HVN307"
LT754 = [107.1975000, 10.9010472]       # [lon, lat] -- fix hoi tu IAP RNP Z 23R
NGUONG_KHOP_M = 1.0

RE = re.compile(r"^\d{2}:\d{2}:\d{2}(?:\.\d+)?>(.*)$")


def khoi_lenh(acid):
    """[(lat, lon, alt_ft, spd_kt)] cua mot ACID trong .scn nhanh LT."""
    cre, wpt = None, []
    for d in open(SCN_LT, encoding="utf-8"):
        m = RE.match(d.strip())
        if not m:
            continue
        c = m.group(1).strip()
        if c.upper().startswith(f"CRE {acid},"):
            f = c.split(",")
            cre = (float(f[2]), float(f[3]), float(f[5]), float(f[6]))
        elif c.upper().startswith(f"ADDWPT {acid} "):
            f = c.split()[2:]
            la, lo = f[0].split(",")
            wpt.append((float(la), float(lo), float(f[1]), float(f[2])))
    if cre is None:
        raise SystemExit(f"[LOI] khong thay CRE {acid} trong {SCN_LT}")
    return [cre] + wpt


def main():
    r = json.load(open(RULES, encoding="utf-8"))
    lt = {c["callsign"]: c for c in r["chuyen_bay_vvlt"]}
    if DICH not in lt:
        raise SystemExit(f"[LOI] {DICH} khong nam trong nhanh LT cua ho so luat")
    actype = lt[DICH]["aircraft_type"]

    mau = khoi_lenh(MAU)
    dich = khoi_lenh(DICH)

    # Doan DUOI LT754 cua hai chuyen phai TRUNG KHIT -- neu khong thi khong duoc
    # phep muon doan tren cua chuyen mau.
    i_lt = next((k for k, p in enumerate(mau)
                 if vincenty([p[1], p[0]], LT754) < NGUONG_KHOP_M), None)
    if i_lt is None:
        raise SystemExit(f"[LOI] khong thay LT754 trong lo trinh {MAU}")
    j_lt = next((k for k, p in enumerate(dich)
                 if vincenty([p[1], p[0]], LT754) < NGUONG_KHOP_M), None)
    if j_lt != 0:
        raise SystemExit(f"[LOI] {DICH} khong bat dau tai LT754 (j={j_lt}) -- "
                         f"gia dinh cua tep nay khong con dung, doc lai plan.json")
    duoi_mau, duoi_dich = mau[i_lt:], dich[j_lt:]
    if len(duoi_mau) != len(duoi_dich):
        raise SystemExit(f"[LOI] so waypoint duoi LT754 lech: {MAU} {len(duoi_mau)} "
                         f"/ {DICH} {len(duoi_dich)}")
    for a, b in zip(duoi_mau, duoi_dich):
        if vincenty([a[1], a[0]], [b[1], b[0]]) > NGUONG_KHOP_M or a[2:] != b[2:]:
            raise SystemExit(f"[LOI] doan duoi LT754 KHONG trung khit: {a} / {b} -- "
                             f"khong duoc muon doan tren cua {MAU}")
    print(f"Doan duoi LT754 cua {MAU} va {DICH} trung khit "
          f"({len(duoi_mau)} waypoint) -> duoc phep noi doan tren.")

    # Lo trinh DAY DU cua HVN307 = doan tren cua chuyen mau + doan duoi cua chinh no
    day_du = mau[:i_lt] + duoi_dich
    diem = [{"ten": None, "lat": p[0], "lon": p[1], "alt_ft": p[2], "spd_kt": p[3]}
            for p in day_du]
    i_if = i_lt                      # chi so cua LT754 trong lo trinh day du

    print(f"Do {DICH} ({actype}) tren lo trinh {len(diem)} diem, "
          f"LT754 o chi so {i_if} -- chay mo phong headless...")
    _k, d, e = chay_mot((f"{DICH}|{actype}", diem, actype, i_if))
    if e:
        raise SystemExit(f"[LOI] khong do duoc: {e}")

    out = {
        "ten": TEN, "callsign": DICH, "aircraft_type": actype,
        "chuyen_mau": MAU,
        "ly_do": ("HVN307 trong .scn nhanh LT duoc tha NGAY TAI LT754 (3.000 ft, "
                  "10,5 NM) vi T_base cua nhanh do khong du cho cap 1. Kich ban gop "
                  "da doi nhanh LT +480 s nen tha duoc tai diem vao STAR AGSIS."),
        "so_diem_lo_trinh": len(diem),
        "i_LT754": i_if,
        "dt_AGSIS_den_LT754_s": d["dt_to_TS754_s"],
        "sai_so_qua_LT754_m": d["sai_so_qua_TS754_m"],
        "alt_tai_LT754_ft": d["alt_tai_TS754_ft"],
        "cas_tai_LT754_kt": d["cas_tai_TS754_kt"],
        "lo_trinh_day_du": diem,
        "phuong_phap": ("mo phong headless that, performance_model=bada, mau 0,25 s, "
                        "noi suy parabol tren d^2 -- cung bo do voi _probe_tsnlt_48x2"),
    }
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"\ndt AGSIS -> LT754 = {d['dt_to_TS754_s']:.2f} s "
          f"(sai so qua fix {d['sai_so_qua_TS754_m']:.1f} m, "
          f"{d['alt_tai_TS754_ft']:.0f} ft / {d['cas_tai_TS754_kt']:.1f} kt)")
    print(f"Da ghi {os.path.basename(OUT)}")


if __name__ == "__main__":
    main()
