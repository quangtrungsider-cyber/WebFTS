"""Sinh VVTS-48F-TS426.scn -- 48 chuyen theo SID/STAR, hoi tu TS426 150 s.

Dau vao : vvts_48f_rules.json, tsn48_chains.json, VVTS-48F-TS426.calib.json
Dau ra  : Kich_ban_TSN-LT_NEW/VVTS-48F-TS426.scn + .plan.json

Nguyen tac:
  - Truoc TS426: lich duoc tinh NGUOC tu hieu chuan de moi chuyen qua TS426
    dung moc (i-1)*150 s (Che do A: tha giua duong luc T=0 neu can).
  - Sau TS426 : KHONG ep thoi gian/toc do -- tau bay tu do theo BADA.
  - DEP       : cat canh tu 25L theo lich 150 s, bay dung SID.
Tat dinh 100%.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
from datetime import datetime

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _tsn48_common import (DAU_25L, HDG_25L, HERE, MA_PTB, bearing, chuoi_day_du,
                           diem_theo_hdg, doc_du_lieu, dong_addwpt, dong_defwpt,
                           in_gio, kc_m, so_alt)


def main():
    rules, chains = doc_du_lieu()
    calib = json.load(open(os.path.join(HERE, rules["san_pham"]["calib"]), encoding="utf-8"))
    tp = rules["tham_so"]
    lenh, da_co, plan = [], set(), {"arr": [], "dep": []}

    def em(t, txt):
        lenh.append((t, txt))

    for x in ("DTMULT 1", "CDMETHOD STATEBASED", "RESO OFF", "ZONER 3",
              "ZONEDH 1000", "DTLOOK 300", "TRAILS ON"):
        em(0.0, x)

    # ---------- DEFWPT cho moi PTB duoc dung ----------
    dung = {a["star"] for a in rules["arr"]} | {d["sid"] for d in rules["dep"]}
    chuoi = {p: chuoi_day_du(p, chains) for p in dung}
    for p in sorted(dung):
        for d in dong_defwpt(chuoi[p], da_co):
            em(0.0, d)

    # ---------- LUONG DEN ----------
    for a in rules["arr"]:
        acid, wps = a["callsign"], chuoi[a["star"]]
        c = calib["chuyen"].get(acid)
        if not c:
            print(f"  !! {acid}: thieu hieu chuan, bo qua"); continue
        if c["che_do"] == "diem_dau_STAR":
            t0 = c["t_spawn_s"]
            w0 = wps[0]
            hdg = bearing((w0["lat"], w0["lon"]), (wps[1]["lat"], wps[1]["lon"]))
            alt0, spd0 = so_alt(w0["alt"]) or 20000, w0["spd"] or "280"
            em(t0, f"CRE {acid},{a['type']},{w0['lat']:.6f},{w0['lon']:.6f},"
                   f"{hdg:.1f},{alt0:.0f},{spd0}")
            con = wps[1:]
            diem_tha = w0["ten_goc"] or w0["ten_scn"]
        else:
            t0, v = 0.0, c["vi_tri"]
            em(t0, f"CRE {acid},{a['type']},{v['lat']:.6f},{v['lon']:.6f},"
                   f"{v['hdg']:.1f},{v['alt_ft']:.0f},{v['cas_kt']:.0f}")
            con = wps[c["wp_bat_dau"]:]
            spd0 = v["cas_kt"]
            diem_tha = f"giua STAR (sau {c['tau_tren_vet_s']:.0f} s)"
        for d in dong_addwpt(acid, con):
            em(t0 + 1, d)
        em(t0 + 1, f"LNAV {acid} ON")
        em(t0 + 1, f"VNAV {acid} ON")
        em(t0 + 1, f"SPD {acid} {spd0}")
        # Luoi an toan: xoa sau khi da cham banh (tranh tau nam lai tren CHC)
        em(a["T_target_TS426_s"] + 600.0, f"DEL {acid}")
        plan["arr"].append({"callsign": acid, "type": a["type"], "star": a["star"],
                            "diem_tha": diem_tha, "t_spawn_s": round(t0, 1),
                            "ete_s": c["ete_s"], "t_target_TS426_s": a["T_target_TS426_s"],
                            "che_do": c["che_do"]})

    # ---------- LUONG DI ----------
    lift = diem_theo_hdg(DAU_25L, HDG_25L, float(tp["chay_da_m"]))
    for d in rules["dep"]:
        acid, wps = d["callsign"], chuoi[d["sid"]]
        t0 = d["t_cat_canh_s"] + tp["dep_start_time_s"]
        spd_roll = 180 if d["type"] in ("B77W", "B789", "A359", "A333", "B78X") else 160
        em(t0, f"CRE {acid},{d['type']},{DAU_25L[0]},{DAU_25L[1]},{HDG_25L},0,0")
        em(t0 + 1, f"ADDWPT {acid} FLYOVER")
        em(t0 + 1, f"ADDWPT {acid} {lift[0]:.7f},{lift[1]:.7f} 35 {spd_roll}")
        em(t0 + 1, f"ADDWPT {acid} FLYBY")
        for x in dong_addwpt(acid, wps[1:]):     # bo diem DER, bay thang tu lift
            em(t0 + 1, x)
        em(t0 + 1, f"LNAV {acid} ON")
        em(t0 + 1, f"VNAV {acid} ON")
        em(t0 + 1, f"SPD {acid} {spd_roll}")
        plan["dep"].append({"callsign": acid, "type": d["type"], "sid": d["sid"],
                            "t_cat_canh_s": t0})

    # ---------- xuat ----------
    lenh.sort(key=lambda x: x[0])
    out = os.path.join(HERE, rules["san_pham"]["scn"])
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if os.path.exists(out):
        bk = os.path.join(HERE, "Backup",
                          f"VVTS-48F-TS426_{datetime.now():%Y%m%d_%H%M%S}.scn")
        os.makedirs(os.path.dirname(bk), exist_ok=True)
        shutil.copy2(out, bk)
    n_a = sum(1 for p in plan["arr"] if p["che_do"].startswith("A_"))
    dong = [
        "# @meta-start",
        "# @title: 48 chuyen VVTS theo SID/STAR — hoi tu TS426 gian cach 2,5 phut",
        "# @tags: VVTS, 48-chuyen, TS426, SID-STAR, BADA, 150s",
        f"# @desc: 24 ARR + 24 DEP tu Bang_SID_STAR.docx. Luong den qua TS426 dung moc "
        f"(i-1)x150 s nho lich tinh nguoc tu hieu chuan BADA; {n_a} chuyen tha giua duong "
        f"luc T=0 (Che do A), {len(plan['arr'])-n_a} chuyen tha tai diem dau STAR.",
        "# @desc: Sau TS426 tau bay tu do theo tinh nang BADA (khong ep thoi gian/toc do). "
        "DEP cat canh 25L moi 150 s theo SID cong bo. PTH 5D dung hinh hoc PTH 5E "
        "(nguoi dung chot 21/12, can_xac_nhan). Decision-support / Non-operational.",
        "# @meta-end",
        f"# {rules['kich_ban']} -- sinh boi _gen_vvts48f.py (tat dinh)",
    ]
    for t, x in lenh:
        dong.append(f"{in_gio(t)}>{x}")
    open(out, "w", encoding="utf-8", newline="\n").write("\n".join(dong) + "\n")
    json.dump(plan, open(os.path.join(HERE, rules["san_pham"]["plan"]), "w",
                         encoding="utf-8"), ensure_ascii=False, indent=1)

    print(f"Da sinh {rules['san_pham']['scn']}: {len(dong)} dong | "
          f"{len(plan['arr'])} ARR ({n_a} che do A) + {len(plan['dep'])} DEP")
    for p in plan["arr"][:4]:
        print(f"  {p['callsign']:8s} {p['type']:5s} {p['star']:9s} tha {p['t_spawn_s']:7.1f}s "
              f"| ETE {p['ete_s']:6.1f}s -> TS426 @{p['t_target_TS426_s']:6.0f}s | {p['che_do']}")


if __name__ == "__main__":
    main()
