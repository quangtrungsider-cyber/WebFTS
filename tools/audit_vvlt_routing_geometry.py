"""Doi soat hinh hoc tung canh 09b voi tim duong lan trong KML v2.

KET LUAN QUAN TRONG (da do, khong phai phong doan): hinh hoc 09b DA DUNG.
  - 68/78 canh THANG THAT: chieu dai cong bo `Length_m` trung voi khoang cach
    duong thang giua hai nut (lech <= 3 m) -- canh 2 dinh la hinh hoc dung, khong
    phai "so do".
  - 10/78 canh CONG THAT, va 9 trong so do DA co san nhieu dinh trong 09b
    (RET exit 40 dinh, End-Around 15 dinh, TXL 3-6 dinh). Canh con lai
    (E_RWY23L_TAKEOFF_3) lech 3,3 m tren 3 277,9 m = 0,1%, la sai so phep chieu
    tren doan chay 3,3 km chu khong phai do cong.

Tuc la nguoi lap KML da cho dinh day o dung cho tim duong cong, va duong thang 2
dinh o cho that su thang. KHONG duoc thay hinh hoc nay bang duong tu tim lai:
da thu ba cach (Dijkstra tren surface_graph, ghep hai chuoi, sap xep phang) va ca
ba deu cho ket qua TOI HON hinh hoc goc -- vi du E_B1_HOLD_ENTRY cong bo 113,4 m
bi tim thanh 175,3 m, E_TX08_A2_B10_CROSS cong bo 180,1 m thanh 1 431,1 m.

RUI RO LAN TAT (muc A.1) KHONG nam doc theo canh ma nam o GOC CHUYEN giua hai
canh lien tiep: noi hai doan thang gap nhau tai nga re, tau bay cat goc vuong se
van ra ngoai mat duong. Do la viec cua buoc bo cung (muc A.3), khong phai viec
thay hinh hoc canh.

File nay chi DOI SOAT va phan loai, khong ghi de hinh hoc:
  - phan loai thang/cong theo `Length_m` vs khoang cach duong thang
  - doi chieu doc lap: cat lat tim duong trong 03a/03b/03c/03d/02/08a de xem cung
    tim duong co khop `Length_m` khong
  - xuat routing_geometry_audit.json

Chay:  python tools/audit_vvlt_routing_geometry.py <KML> [--apply]
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import os
import sys
import xml.etree.ElementTree as ET

sys.stdout.reconfigure(encoding="utf-8")

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
NORM = os.path.join(REPO, "FTS Server", "data", "aerodrome_layout", "datasets",
                    "vietnam_kml_layout", "normalized", "airports", "VVLT")

LAT0 = 10.7844444
M_LAT = 111132.92 - 559.82 * math.cos(2 * math.radians(LAT0))
M_LON = 111412.84 * math.cos(math.radians(LAT0)) - 93.5 * math.cos(3 * math.radians(LAT0))

# Cau hinh LT2_C2 ha canh 23R (CHC 05L/23R) va cat canh 23L (CHC 05R/23L) nen can
# CA HAI duong CHC: 05R/23L o thu muc 02, con 05L/23R o 08a (Runway B).
THU_MUC_HINH_HOC = ["03a_Parallel_Taxiways", "03b_Rapid_Exit_Taxiways_RET",
                    "03c_Connecting_Taxiways", "03d_Apron_Taxilanes",
                    "02_Runway_05R_23L", "08c_RWY_05L_23R_Connecting_Taxiways",
                    "Runway B (05L/23R) - Quy hoạch"]

CHIEU_TOL_M = 3.0      # dung sai chieu nut dinh tuyen len tim duong
THANG_TOL_M = 3.0      # lech <= nguong nay coi la thang that
KHOP_TOL_M = 5.0       # cung tim duong khop Length_m


def S(t):
    return t.split("}")[-1]


def kname(el):
    n = next((c for c in el if S(c.tag) == "name"), None)
    return (n.text or "").strip() if n is not None else ""


def xy(p):
    return (p[0] * M_LON, p[1] * M_LAT)


def doc_polylines(doc):
    out = []
    for fn in THU_MUC_HINH_HOC:
        f = next((x for x in doc.iter() if S(x.tag) == "Folder" and kname(x) == fn), None)
        if f is None:
            continue
        for pm in f.iter():
            if S(pm.tag) != "Placemark":
                continue
            nm = kname(pm)
            for co in pm.iter():
                if S(co.tag) != "coordinates" or not co.text:
                    continue
                pts = [[float(t.split(",")[0]), float(t.split(",")[1])]
                       for t in co.text.split() if len(t.split(",")) >= 2]
                if len(pts) >= 2:
                    out.append({"folder": fn, "name": nm, "pts": pts})
    return out


def chieu(p, pts):
    """-> (d_m, chi_so_doan, t, cung_tich_luy_m)."""
    P = xy(p)
    best = (float("inf"), 0, 0.0, 0.0)
    cum = 0.0
    for i in range(len(pts) - 1):
        A, B = xy(pts[i]), xy(pts[i + 1])
        vx, vy = B[0] - A[0], B[1] - A[1]
        L2 = vx * vx + vy * vy
        seg = math.sqrt(L2)
        if L2 < 1e-12:
            d, t = math.dist(P, A), 0.0
        else:
            t = max(0.0, min(1.0, ((P[0] - A[0]) * vx + (P[1] - A[1]) * vy) / L2))
            d = math.dist(P, (A[0] + t * vx, A[1] + t * vy))
        if d < best[0]:
            best = (d, i, t, cum + t * seg)
        cum += seg
    return best


def dai_m(pts):
    return sum(math.dist(xy(pts[i]), xy(pts[i + 1])) for i in range(len(pts) - 1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("kml")
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    root = ET.parse(args.kml).getroot()
    doc = root[0] if S(root[0].tag) == "Document" else root
    polys = doc_polylines(doc)

    with open(os.path.join(NORM, "routing_network.json"), encoding="utf-8") as f:
        net = json.load(f)
    nodes = net["nodes"]

    ket, tk = {}, collections.Counter()
    for e in net["edges"]:
        a, b = nodes[e["tu"]], nodes[e["den"]]
        pa, pb = [a["lon"], a["lat"]], [b["lon"], b["lat"]]
        thang_m = math.dist(xy(pa), xy(pb))
        decl = e["dai_m_khai_bao"]
        hh = dai_m(e["coords_so_do"]) if len(e["coords_so_do"]) >= 2 else None

        # phan loai thang/cong theo chieu dai cong bo
        if decl is None:
            loai = "khong_co_Length_m"
        elif decl - thang_m > THANG_TOL_M:
            loai = "cong"
        else:
            loai = "thang"
        tk[loai] += 1

        # doi chieu doc lap: cung tim duong giua hai hinh chieu tren cung mot chuoi
        cung, chuoi = None, None
        for q in polys:
            da, db = chieu(pa, q["pts"]), chieu(pb, q["pts"])
            if da[0] <= CHIEU_TOL_M and db[0] <= CHIEU_TOL_M:
                c = abs(db[3] - da[3])
                if cung is None or (decl and abs(c - decl) < abs(cung - decl)):
                    cung, chuoi = c, q["name"]
        khop = None if (cung is None or decl is None) else abs(cung - decl) <= KHOP_TOL_M
        if khop is True:
            tk["doi_chieu_khop"] += 1
        elif khop is False:
            tk["doi_chieu_lech"] += 1
        else:
            tk["khong_doi_chieu_duoc"] += 1

        ket[e["id"]] = {
            "loai_hinh_hoc": loai,
            "so_dinh_09b": len(e["coords_so_do"]),
            "dai_khai_bao_m": decl,
            "dai_duong_thang_m": round(thang_m, 1),
            "dai_hinh_hoc_09b_m": None if hh is None else round(hh, 1),
            "cong_tim_duong_m": None if cung is None else round(cung, 1),
            "chuoi_tim_doi_chieu": chuoi,
            "doi_chieu_khop": khop,
            "du_cong_so_voi_thang_m": None if decl is None else round(decl - thang_m, 1),
        }

    cong = [(i, v) for i, v in ket.items() if v["loai_hinh_hoc"] == "cong"]
    thieu_dinh = [(i, v) for i, v in cong if v["so_dinh_09b"] <= 2]
    print(f"  chuoi tim nguon            {len(polys)}")
    print(f"  canh THANG that            {tk['thang']}/78  (hinh hoc 2 dinh la dung)")
    print(f"  canh CONG that             {tk['cong']}/78")
    print(f"  doi chieu cung tim duong   khop {tk['doi_chieu_khop']}, "
          f"lech {tk['doi_chieu_lech']}, khong doi chieu duoc {tk['khong_doi_chieu_duoc']}")
    print(f"  canh CONG ma 09b chi 2 dinh (thieu dinh that su): {len(thieu_dinh)}")
    for i, v in thieu_dinh:
        print(f"     {i:22s} khai_bao={v['dai_khai_bao_m']} "
              f"thang={v['dai_duong_thang_m']} du={v['du_cong_so_voi_thang_m']} m")
    print("  cac canh CONG (da co dinh day trong 09b):")
    for i, v in sorted(cong, key=lambda z: -(z[1]["du_cong_so_voi_thang_m"] or 0)):
        if v["so_dinh_09b"] > 2:
            print(f"     {i:22s} dinh={v['so_dinh_09b']:2d} du={v['du_cong_so_voi_thang_m']:6.1f} m"
                  f"  doi_chieu_khop={v['doi_chieu_khop']}")

    if not args.apply:
        print("(chay thu -- them --apply de ghi)")
        return

    with open(os.path.join(NORM, "routing_geometry_audit.json"), "w", encoding="utf-8") as f:
        json.dump({"nguon": os.path.basename(args.kml),
                   "tham_so": {"chieu_tol_m": CHIEU_TOL_M, "thang_tol_m": THANG_TOL_M,
                               "khop_tol_m": KHOP_TOL_M},
                   "tong_ket": dict(tk), "canh": ket}, f, ensure_ascii=False, indent=1)
    print("Da ghi routing_geometry_audit.json")


if __name__ == "__main__":
    main()
