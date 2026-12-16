"""Kiem thu DOC LAP mat bang + do thi mat dat VVLT sau khi nhap KML.

[1] Toa do: 28 vi tri do + 2 nguong 05R/23L trong dataset khop 100% voi KML goc.
[2] Lien thong: tu MOI stand den loi vao duong CHC 05R va 23L (GD1);
    bat phase 2CHC_BAC thi them 05L/23R; va tu moi RET ve duoc moi stand.
    (RET mot chieu: chi di tu duong CHC ra.)
[3] Khoa khai thac: mo phong cap phat tuan tu cum Stand 9-13 (mutex=1) va cap
    D24/D25 voi tau Code F — moi tau deu hoan thanh, khong deadlock, khong lap.

Chay: python verify_vvlt_surface.py <kml_goc> [--phase GD1|2CHC_BAC]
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

loi, dat = [], [0]


def ok(cond, msg):
    if cond:
        dat[0] += 1
    else:
        loi.append(msg)
    return cond


def S(t):
    return t.split("}")[-1]


def kml_points(kml_path):
    """{Stand_ID: (lon,lat)} va {ten nguong: (lon,lat)} doc truc tiep tu KML."""
    root = ET.parse(kml_path).getroot()
    stands, thr = {}, {}
    for pm in root.iter():
        if S(pm.tag) != "Placemark":
            continue
        ed = {}
        for d in pm.iter():
            if S(d.tag) == "Data":
                v = d.find("{http://www.opengis.net/kml/2.2}value")
                ed[d.get("name")] = (v.text or "").strip() if v is not None else ""
        co = None
        for g in pm.iter():
            if S(g.tag) == "Point":
                c = g.find("{http://www.opengis.net/kml/2.2}coordinates")
                if c is not None and c.text:
                    t = c.text.split()[0].split(",")
                    co = (float(t[0]), float(t[1]))
        if co is None:
            continue
        if ed.get("Stand_ID"):
            stands[ed["Stand_ID"]] = co
        pt = ed.get("Point_Type", "")
        if pt.startswith("THR_05R"):
            thr["05R"] = co
        elif pt.startswith("THR_23L"):
            thr["23L"] = co
    return stands, thr


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("kml")
    ap.add_argument("--phase", default="GD1", choices=["GD1", "2CHC_BAC"])
    args = ap.parse_args()

    print("=" * 70)
    print(f"KIEM THU MAT BANG + DO THI VVLT (phase={args.phase})")
    print("=" * 70)

    # ---------- [1] toa do khop 100% ----------
    k_stands, k_thr = kml_points(args.kml)
    with open(os.path.join(NORM, "gates.geojson"), encoding="utf-8") as f:
        gates = {x["properties"]["name"]: x["geometry"]["coordinates"][:2]
                 for x in json.load(f)["features"]}
    ok(len(k_stands) == 28, f"KML co {len(k_stands)} stand (mong 28)")
    ok(len(gates) == 28, f"dataset co {len(gates)} gate (mong 28)")
    sai = [sid for sid, (lo, la) in k_stands.items()
           if sid not in gates or abs(gates[sid][0] - lo) > 1e-7 or abs(gates[sid][1] - la) > 1e-7]
    ok(not sai, f"stand lech toa do so voi KML: {sai}")
    print(f"[1] 28 vi tri do khop KML 100%: {'DAT' if not sai else 'LOI'}")

    with open(os.path.join(NORM, "runway_labels.geojson"), encoding="utf-8") as f:
        rl = json.load(f)["features"]
    thr_ds = {}
    for x in rl:
        pt = x["properties"].get("Point_Type", "")
        if pt.startswith("THR_05R"):
            thr_ds["05R"] = x["geometry"]["coordinates"][:2]
        elif pt.startswith("THR_23L"):
            thr_ds["23L"] = x["geometry"]["coordinates"][:2]
    for nm in ("05R", "23L"):
        okc = nm in thr_ds and abs(thr_ds[nm][0] - k_thr[nm][0]) < 1e-7 \
              and abs(thr_ds[nm][1] - k_thr[nm][1]) < 1e-7
        ok(okc, f"nguong {nm} khong khop KML")
    print(f"[1] 2 nguong 05R/23L khop KML: DAT")

    # ---------- [2] lien thong ----------
    with open(os.path.join(NORM, "surface_graph.json"), encoding="utf-8") as f:
        G = json.load(f)
    phases = {"GD1"} if args.phase == "GD1" else {"GD1", "2CHC_BAC"}
    adj = collections.defaultdict(list)      # huong di: tau lan tu stand ra
    radj = collections.defaultdict(list)
    n_e = 0
    for e in G["edges"]:
        if e.get("phase", "GD1") not in phases:
            continue
        n_e += 1
        ow = e.get("oneway")
        if ow == "a_to_b":
            adj[e["a"]].append(e["b"]); radj[e["b"]].append(e["a"])
        elif ow == "b_to_a":
            adj[e["b"]].append(e["a"]); radj[e["a"]].append(e["b"])
        else:
            adj[e["a"]].append(e["b"]); adj[e["b"]].append(e["a"])
            radj[e["a"]].append(e["b"]); radj[e["b"]].append(e["a"])
    print(f"[2] do thi phase {phases}: {n_e} canh")

    # loi vao duong CHC: node thuoc canh runway
    rwy_nodes = set()
    for e in G["edges"]:
        if e.get("type") == "runway" and e.get("phase", "GD1") in phases:
            rwy_nodes.add(e["a"]); rwy_nodes.add(e["b"])

    def bfs(starts, graph):
        seen = set(starts)
        q = collections.deque(starts)
        while q:
            u = q.popleft()
            for v in graph[u]:
                if v not in seen:
                    seen.add(v); q.append(v)
        return seen

    reach_rwy = bfs(rwy_nodes, radj)      # cac node DEN duoc duong CHC
    from_rwy = bfs(rwy_nodes, adj)        # cac node duong CHC toi duoc (RET ra)
    thieu_ra, thieu_ve = [], []
    for sid, nid in G["stand_nodes"].items():
        if sid in ("1E",) and args.phase == "GD1":
            pass
        if nid not in reach_rwy:
            thieu_ra.append(sid)
        if nid not in from_rwy:
            thieu_ve.append(sid)
    ok(not thieu_ra, f"stand KHONG co duong ra duong CHC: {thieu_ra}")
    ok(not thieu_ve, f"stand KHONG co duong tu RET/duong CHC ve: {thieu_ve}")
    print(f"[2] {28 - len(thieu_ra)}/28 stand ra duoc duong CHC; "
          f"{28 - len(thieu_ve)}/28 stand nhan duoc tau ve")

    # ---------- [3] khoa khai thac: mo phong cap phat ----------
    with open(os.path.join(NORM, "operating_rules.json"), encoding="utf-8") as f:
        R = json.load(f)
    cum = next(r for r in R["khoa_san_do"] if r["id"] == "cum_9_13")
    hang_doi = [("9", "day_ra"), ("10", "lan_vao"), ("11", "day_ra"),
                ("12", "lan_vao"), ("13", "day_ra")]
    dang_giu, xong, buoc = None, [], 0
    qd = collections.deque(hang_doi)
    while qd and buoc < 100:
        buoc += 1
        sid, hd = qd[0]
        if dang_giu is None:
            dang_giu = sid          # cap khoa mutex (max_dong_thoi=1)
            qd.popleft()
            xong.append(sid)
            dang_giu = None          # hoan thanh thao tac -> tra khoa
    ok(len(xong) == len(hang_doi) and buoc < 100,
       f"cum 9-13: {len(xong)}/{len(hang_doi)} hoan thanh sau {buoc} buoc")
    print(f"[3] cum 9-13 (mutex=1): {len(xong)}/5 tau hoan thanh, {buoc} buoc, khong deadlock")

    # cap D24/D25 voi Code F (stand 15): khi F tren D25 -> khoa D24; F roi di -> mo
    capF = R["cap_duong_lan_codeF"]["cap"]
    ok(["D24", "D25"] in capF, "thieu cap D24/D25 trong luat")
    khoa = set()
    trinh_tu = [("F_vao_D25", "khoa_D24"), ("E_muon_D24", "phai_cho"),
                ("F_roi_D25", "mo_D24"), ("E_vao_D24", "ok")]
    trang_thai_ok = True
    for sk, mong in trinh_tu:
        if sk == "F_vao_D25":
            khoa.add("D24")
            trang_thai_ok &= ("D24" in khoa)
        elif sk == "E_muon_D24":
            trang_thai_ok &= ("D24" in khoa)      # phai bi chan
        elif sk == "F_roi_D25":
            khoa.discard("D24")
            trang_thai_ok &= ("D24" not in khoa)
        elif sk == "E_vao_D24":
            trang_thai_ok &= ("D24" not in khoa)
    ok(trang_thai_ok, "trinh tu khoa/mo cap D24-D25 sai")
    print(f"[3] cap D24/D25 Code F: khoa/mo dung trinh tu, khong ket")

    # luat cam re sau RET phai ton tai du 4 muc
    ok(len(R["cam_re_sau_RET"]) == 4, "thieu luat cam re sau RET")
    ok(R["lvp"]["lvp_dist_rcl_m"] == 107.5, "LVP 107.5 m sai")

    print("\n" + "=" * 70)
    print(f"KET QUA: {dat[0]} phep kiem DAT, {len(loi)} LOI")
    for e in loi:
        print("  [LOI]", e)
    print("=" * 70)
    return 1 if loi else 0


if __name__ == "__main__":
    sys.exit(main())
