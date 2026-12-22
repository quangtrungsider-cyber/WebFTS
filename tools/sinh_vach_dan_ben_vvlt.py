"""Sinh vach dan vao ben (stand lead-in) cho 28 ben VVLT — DU LIEU SUY DIEN.

CANH BAO: moi doan trong tep ket qua la do SUY DIEN HINH HOC, khong phai so
lieu cong bo. Da kiem 22/12/2026: bo du lieu VVLT KHONG co vach dan vao ben —
`gates.geojson` chi co 28 DIEM, `ground_markings.geojson` chi co le/dai/RESA/
vach duong CHC. Mang dinh tuyen cung khong co canh nao noi vao ben (0/78).

Vi vay ket qua ghi ra tep RIENG, KHONG tron vao routing_network.json, va moi
canh deu mang `can_xac_nhan: true` kem phuong phap suy dien — de khong ai
nham tuong day la du lieu thiet ke.

Phuong phap: chieu vuong goc vi tri do xuong BAI LAN cua ben (doan noi hai
dau _M va _E cua TXL tuong ung voi `vet_lan_vao` / `vet_lan_ra`). Chan vuong
goc la diem re vao ben; vach dan la doan tu chan do toi vi tri do.

Chay: .venv/Scripts/python.exe tools/sinh_vach_dan_ben_vvlt.py
"""
from __future__ import annotations

import json
import math
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
VVLT = os.path.join(REPO, "FTS Server", "data", "aerodrome_layout", "datasets",
                    "vietnam_kml_layout", "normalized", "airports", "VVLT")
NET = os.path.join(VVLT, "routing_network.json")
RA = os.path.join(VVLT, "routing_stand_leadin_SUY_DIEN.json")


def chan_vuong_goc(s, a1, a2):
    """Chan vuong goc tu s xuong doan a1-a2; None neu roi ra ngoai doan."""
    co = math.cos(math.radians(s[0]))
    ay, ax = (a1[0] - s[0]) * 111132.0, (a1[1] - s[1]) * 111320.0 * co
    by, bx = (a2[0] - s[0]) * 111132.0, (a2[1] - s[1]) * 111320.0 * co
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    if L2 <= 1.0:
        return None, None
    t = -(ax * dx + ay * dy) / L2
    if not (0.0 <= t <= 1.0):
        return None, None
    fy, fx = ay + t * dy, ax + t * dx
    return (s[0] + fy / 111132.0, s[1] + fx / (111320.0 * co)), math.hypot(fx, fy)


def main():
    net = json.load(open(NET, encoding="utf-8"))
    nd, stands = net["nodes"], net["stands"]
    canh, bo_qua = [], []

    for sid, s in sorted(stands.items()):
        p = (s["lat"], s["lon"])
        ket = {}
        for truong in ("vet_lan_vao", "vet_lan_ra"):
            lan = s.get(truong)
            if not lan:
                continue
            dau = [k for k in (f"N_TXL_{lan}_M", f"N_TXL_{lan}_E") if k in nd]
            if len(dau) != 2:
                continue
            a1 = (nd[dau[0]]["lat"], nd[dau[0]]["lon"])
            a2 = (nd[dau[1]]["lat"], nd[dau[1]]["lon"])
            chan, d = chan_vuong_goc(p, a1, a2)
            if chan is None:
                continue
            ket[lan] = (chan, d, dau)

        if not ket:
            bo_qua.append((sid, "chan vuong goc roi ra ngoai bai lan"))
            continue

        for lan, (chan, d, dau) in ket.items():
            gan = min(dau, key=lambda k: math.hypot(
                (nd[k]["lat"] - chan[0]) * 111132.0,
                (nd[k]["lon"] - chan[1]) * 111320.0 * math.cos(math.radians(chan[0]))))
            canh.append({
                "id": f"E_LEADIN_{lan}_STAND_{sid}",
                "tu": f"N_TXL_{lan}_{gan.rsplit('_', 1)[1]}",
                "den": f"STAND_{sid}",
                "twy": f"Lead-in Stand {sid}",
                "vai_tro": "STAND_LEADIN",
                "huong": "TWO_WAY",
                "gioi_han_kt": 10.0,
                "ma_icao_max": s.get("ma_icao_max"),
                "dai_m_tinh": round(d, 1),
                "coords_so_do": [[round(chan[1], 7), round(chan[0], 7)],
                                 [round(s["lon"], 7), round(s["lat"], 7)]],
                "diem_re_vao": {"lat": round(chan[0], 7), "lon": round(chan[1], 7)},
                "can_xac_nhan": True,
                "nguon": "SUY DIEN HINH HOC — chieu vuong goc vi tri do xuong "
                         "bai lan (doan N_TXL_<lan>_M -- N_TXL_<lan>_E)",
                "ly_do_suy_dien": "Bo du lieu VVLT khong co vach dan vao ben: "
                                  "gates.geojson chi co 28 diem, "
                                  "ground_markings.geojson chi co le/dai/RESA/"
                                  "vach duong CHC, routing_network.json co "
                                  "0/78 canh noi vao ben (kiem 22/12/2026).",
            })

    out = {
        "nguon": "tools/sinh_vach_dan_ben_vvlt.py",
        "CANH_BAO": "TOAN BO du lieu trong tep nay la SUY DIEN HINH HOC, KHONG "
                    "phai so lieu cong bo. KHONG tron vao routing_network.json. "
                    "Phai thay bang vach dan vao ben that khi don vi thiet ke "
                    "cung cap.",
        "can_xac_nhan": True,
        "so_ben": len(stands),
        "so_canh": len(canh),
        "bo_qua": bo_qua,
        "edges": canh,
    }
    json.dump(out, open(RA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"Da ghi {os.path.basename(RA)}")
    print(f"  {len(canh)} canh vach dan cho {len(stands)} ben")
    if bo_qua:
        print(f"  BO QUA {len(bo_qua)} ben: {bo_qua}")
    dai = [c["dai_m_tinh"] for c in canh]
    if dai:
        print(f"  dai vach dan: {min(dai):.0f} - {max(dai):.0f} m "
              f"(TB {sum(dai)/len(dai):.0f} m)")
        print("  LUU Y: vach dan that thuong 50-80 m; doan nao dai hon nhieu la "
              "dau hieu nut bai lan dat thua, can doi chieu khi co du lieu that.")


if __name__ == "__main__":
    main()
