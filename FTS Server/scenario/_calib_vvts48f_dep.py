"""Do thoi gian CHAY DA cua tung loai tau DI cho VVTS-48F.

Tach rieng khoi _calib_vvts48f.py de do lai nhanh (sim 400 s) ma khong phai
chay lai ca phan hieu chuan luong den (~15 phut).

Dung truc tiep:  _calib_vvts48f_dep.py        (do roi ghi vao .calib.json)
Hoac import:     do_chay_da(rules, chay_sim)
"""
from __future__ import annotations

import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _tsn48_common import DAU_25L, HDG_25L, HERE, diem_theo_hdg, doc_du_lieu

CUOI_25L = (10.811359, 106.636825)   # tim CHC tu dataset (da sua 21/12)


def do_chay_da(rules, chay_sim):
    """{loai_tau: giay tu luc bat dau chay da den khi VUOT cuoi 25L}."""
    loai = sorted({d["type"] for d in rules["dep"]})
    lift = diem_theo_hdg(DAU_25L, HDG_25L, float(rules["tham_so"]["chay_da_m"]))
    # Diem xa 20 NM: khong co no engine XOA tau ngay tai waypoint cuoi truoc
    # khi kip ghi mau vuot cuoi CHC (do duoc 21/12/2026).
    xa = diem_theo_hdg(DAU_25L, HDG_25L, 20 * 1852.0)

    dong = ["00:00:00.00>DTMULT 1", "00:00:00.00>RESO OFF"]
    for i, typ in enumerate(loai):
        acid = f"D{i:02d}"
        spd = 180 if typ in ("B77W", "B789", "A359", "A333", "B78X") else 160
        dong += [
            f"00:00:00.00>CRE {acid},{typ},{DAU_25L[0]},{DAU_25L[1]},{HDG_25L},0,0",
            f"00:00:01.00>ADDWPT {acid} FLYOVER",
            f"00:00:01.00>ADDWPT {acid} {lift[0]:.7f},{lift[1]:.7f} 35 {spd}",
            f"00:00:01.00>ADDWPT {acid} FLYBY",
            f"00:00:01.00>ADDWPT {acid} {xa[0]:.7f},{xa[1]:.7f} 5000 {spd}",
            f"00:00:01.00>LNAV {acid} ON",
            f"00:00:01.00>VNAV {acid} ON",
            f"00:00:01.00>SPD {acid} {spd}",
        ]
    mau = chay_sim("\n".join(dong) + "\n", "VVTS48DEP", 500.0)

    kq = {}
    for i, typ in enumerate(loai):
        ds = mau.get(f"D{i:02d}", [])
        t_roll = next((x[0] for x in ds if x[4] > 3), None)
        t_end = next((x[0] for x in ds if x[2] <= CUOI_25L[1]), None)
        if t_roll is not None and t_end is not None:
            kq[typ] = round(t_end - t_roll, 1)
            print(f"  [DEP] {typ:5s}: vuot cuoi 25L sau {kq[typ]:5.1f} s")
        else:
            print(f"  [DEP] {typ:5s}: KHONG do duoc (roll={t_roll}, end={t_end})")
    return kq


def main():
    from _calib_vvts48f import chay_sim
    rules, _ = doc_du_lieu()
    path = os.path.join(HERE, rules["san_pham"]["calib"])
    ra = json.load(open(path, encoding="utf-8"))
    ra["chay_da"] = do_chay_da(rules, chay_sim)
    json.dump(ra, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"Da cap nhat 'chay_da' ({len(ra['chay_da'])} loai) trong {os.path.basename(path)}")


if __name__ == "__main__":
    main()
