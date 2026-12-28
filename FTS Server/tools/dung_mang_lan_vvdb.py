"""Dung mang dinh tuyen lan VVDB tu hinh hoc da nap (OSM).

Dau vao : runway_centerlines / taxiway_centerlines / pavements /
          runway_thresholds .geojson trong thu muc VVDB.
Dau ra  : routing_network.json cung thu muc.

PHUONG PHAP (khong go tay toa do nao):
  1. Moi dinh cua duong lan la mot NUT ung vien. Hai dinh cach nhau duoi
     NGUONG_GOP_M duoc GOP thanh mot nut — OSM khong bao dam hai duong lan
     dung chung dung mot dinh.
  2. Moi doan giua hai dinh lien tiep la mot CANH, mang theo do dai that.
  3. Nut nam trong NGUONG_HP_M so voi tim duong CHC duoc danh dau la DIEM CHO
     (holding point) — do la cho duong lan gap duong CHC.
  4. Toc do gioi han lay tu `lan_mat_dat.bang_toc_do_kt` cua du an (giong
     VVLT): thang 20 kt, re 15 kt, san do 10 kt. CAN XAC NHAN.

NHUNG GI CHUA CO — noi ro de khong ai tuong la du:
  - KHONG co BEN DO. OSM cua VVDB khong co `aeroway=parking_position` nao;
    chi co da giac san do va nha ga. Nen chua mo phong duoc pha day lui /
    vao ben, va tai vi tri GCU van se gan 0.
  - KHONG co ten duong lan (A, B, C...). OSM khong gan `ref` cho duong lan
    nao o day, nen nut duoc danh so tu dong.
  - Toan bo gan `can_xac_nhan: true` — nguon OSM la du lieu cong dong, khong
    phai AIP.

Chay: .venv/Scripts/python.exe "FTS Server/tools/dung_mang_lan_vvdb.py"
"""
from __future__ import annotations

import json
import math
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                    "..", ".."))
DIR = os.path.join(REPO, "FTS Server", "data", "aerodrome_layout", "datasets",
                   "vietnam_kml_layout", "normalized", "airports", "VVDB")

NGUONG_GOP_M = 12.0     # gop hai dinh gan nhau thanh mot nut
NGUONG_HP_M = 90.0      # nut cach tim CHC duoi nguong nay = diem cho
TOC_DO_KT = {"thang": 20.0, "re": 15.0, "san_do": 10.0}  # CAN XAC NHAN


def doc(ten):
    with open(os.path.join(DIR, ten), encoding="utf-8") as f:
        return json.load(f)


def m(a, b):
    """a, b = (lat, lon)."""
    dy = (b[0] - a[0]) * 111132.0
    dx = (b[1] - a[1]) * 111320.0 * math.cos(math.radians(a[0]))
    return math.hypot(dx, dy)


def lech_doan(p, a, b):
    """Khoang cach tu p toi doan a-b (deu la (lat, lon))."""
    co = math.cos(math.radians(p[0]))
    ay, ax = (a[0] - p[0]) * 111132.0, (a[1] - p[1]) * 111320.0 * co
    by, bx = (b[0] - p[0]) * 111132.0, (b[1] - p[1]) * 111320.0 * co
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    if L2 < 1e-9:
        return math.hypot(ax, ay)
    t = max(0.0, min(1.0, -(ax * dx + ay * dy) / L2))
    return math.hypot(ax + t * dx, ay + t * dy)


def main():
    lan = doc("taxiway_centerlines.geojson")["features"]
    chc = doc("runway_centerlines.geojson")["features"][0]
    thr = doc("runway_thresholds.geojson")["features"]
    chc_pts = [(c[1], c[0]) for c in chc["geometry"]["coordinates"]]

    # --- 1. Gop dinh thanh nut ---
    nuts: list[dict] = []

    def nut_cua(p):
        for n in nuts:
            if m((n["lat"], n["lon"]), p) <= NGUONG_GOP_M:
                n["so_lan_dung"] += 1
                return n["id"]
        nid = f"N_VVDB_{len(nuts):03d}"
        nuts.append({"id": nid, "lat": round(p[0], 7), "lon": round(p[1], 7),
                     "so_lan_dung": 1})
        return nid

    canh = []
    for f in lan:
        co = f["geometry"]["coordinates"]
        pts = [(c[1], c[0]) for c in co]
        ids = [nut_cua(p) for p in pts]
        for i in range(len(ids) - 1):
            if ids[i] == ids[i + 1]:
                continue
            d = m(pts[i], pts[i + 1])
            canh.append({
                "id": f"E_VVDB_{len(canh):03d}",
                "tu": ids[i], "den": ids[i + 1],
                "dai_m": round(d, 1),
                "huong": "TWO_WAY",
                "loai": f["properties"].get("loai"),
                "gioi_han_kt": TOC_DO_KT["thang"],
                "osm_id": f["properties"].get("osm_id"),
                "can_xac_nhan": True,
            })

    # --- 2. Danh dau diem cho truoc duong CHC ---
    so_hp = 0
    for n in nuts:
        p = (n["lat"], n["lon"])
        d = min(lech_doan(p, chc_pts[i], chc_pts[i + 1])
                for i in range(len(chc_pts) - 1))
        n["cach_tim_chc_m"] = round(d, 1)
        n["la_diem_cho"] = d <= NGUONG_HP_M
        if n["la_diem_cho"]:
            so_hp += 1
        n["can_xac_nhan"] = True

    # --- 3. Kiem lien thong ---
    ke = {n["id"]: set() for n in nuts}
    for c in canh:
        ke[c["tu"]].add(c["den"])
        ke[c["den"]].add(c["tu"])
    tham, cum = set(), 0
    for n in nuts:
        if n["id"] in tham:
            continue
        cum += 1
        day = [n["id"]]
        while day:
            x = day.pop()
            if x in tham:
                continue
            tham.add(x)
            day.extend(ke[x] - tham)

    mang = {
        "san_bay": "VVDB",
        "nguon": ("Dung tu taxiway_centerlines.geojson (OpenStreetMap, ODbL) "
                  "bang dung_mang_lan_vvdb.py — DU LIEU CONG DONG, khong phai "
                  "so lieu cong bo AIP."),
        "can_xac_nhan": True,
        "tham_so": {"nguong_gop_m": NGUONG_GOP_M, "nguong_diem_cho_m": NGUONG_HP_M,
                    "toc_do_kt": TOC_DO_KT,
                    "ghi_chu": "Ba tham so tren la SUY DIEN, can don vi khai "
                               "thac xac nhan."},
        "thieu": [
            "KHONG co ben do: OSM cua VVDB khong co aeroway=parking_position "
            "nao, chi co da giac san do va nha ga. Chua mo phong duoc pha day "
            "lui / vao ben; tai vi tri GCU van se gan 0.",
            "KHONG co ten duong lan (A, B, C...): OSM khong gan ref cho duong "
            "lan nao, nut duoc danh so tu dong.",
        ],
        "nguong": {t["properties"]["ten"]: {
            "lat": t["geometry"]["coordinates"][1],
            "lon": t["geometry"]["coordinates"][0],
            "huong_do": t["properties"]["huong_do"]} for t in thr},
        "nodes": {n["id"]: n for n in nuts},
        "edges": canh,
    }
    p = os.path.join(DIR, "routing_network.json")
    json.dump(mang, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    print(f"Nut   : {len(nuts)}  (trong do {so_hp} diem cho truoc duong CHC)")
    print(f"Canh  : {len(canh)}  tong dai {sum(c['dai_m'] for c in canh):.0f} m")
    print(f"Cum lien thong: {cum}" +
          ("  <- mang LIEN THONG" if cum == 1 else "  <- CANH BAO: mang bi ROI"))
    print(f"\nDa ghi {p}")
    print("THIEU: khong co ben do (OSM khong co parking_position cho VVDB).")


if __name__ == "__main__":
    main()
