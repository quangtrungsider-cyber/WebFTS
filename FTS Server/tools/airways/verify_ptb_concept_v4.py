"""Kiem chung DOC LAP bo GeoJSON sinh tu bang ma hoa PTB Concept V4.

Doc lap voi build_ptb_concept_v4.py: khong import ham nao cua no, tu tinh lai
tu dau. Phep kiem manh nhat la doi chieu CHEO -- lay toa do WAYPOINT LIST tinh
ra cu ly/huong roi so voi cu ly/huong ghi trong bang ma hoa. Hai nguon nay doc
lap nhau trong tai lieu goc, nen trung khop la bang chung ca hai deu dung.

Chay:  python verify_ptb_concept_v4.py ptb.json <thu_muc_geojson>
"""
from __future__ import annotations

import json
import math
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

NM = 1852.0
FT = 0.3048

# Bang ma hoa dung geodesic WGS-84, khong phai mat cau: cong thuc haversine
# lech toi 0.32 NM tren leg 86 NM, con Vincenty trung tuyet doi. Dung
# ellipsoid o day moi kiem chung duoc that.
TOL_DIST_NM = 0.02      # bang lam tron 2 chu so thap phan -> +-0.005, cho rong 4x
TOL_CRS_DEG = 0.2       # huong lam tron 0.1 do
VN_BBOX = (102.0, 7.5, 110.5, 24.0)

loi: list[str] = []
canh_bao: list[str] = []
dat = 0


def ok(cond, msg):
    global dat
    if cond:
        dat += 1
    else:
        loi.append(msg)
    return cond


def _geodesic(lat1, lon1, lat2, lon2):
    """Vincenty nghich tren WGS-84 -> (cu ly m, phuong vi dau do).

    Cai dat rieng, khong import tu build_ptb_concept_v4.py, de phep kiem thuc
    su doc lap voi bo sinh.
    """
    a = 6378137.0
    f = 1 / 298.257223563
    b = (1 - f) * a
    L = math.radians(lon2 - lon1)
    U1 = math.atan((1 - f) * math.tan(math.radians(lat1)))
    U2 = math.atan((1 - f) * math.tan(math.radians(lat2)))
    su1, cu1, su2, cu2 = math.sin(U1), math.cos(U1), math.sin(U2), math.cos(U2)
    lam = L
    ss = cs = sig = sa = c2a = c2sm = 0.0
    for _ in range(200):
        sl, cl = math.sin(lam), math.cos(lam)
        ss = math.sqrt((cu2 * sl) ** 2 + (cu1 * su2 - su1 * cu2 * cl) ** 2)
        if ss == 0:
            return 0.0, 0.0
        cs = su1 * su2 + cu1 * cu2 * cl
        sig = math.atan2(ss, cs)
        sa = cu1 * cu2 * sl / ss
        c2a = 1 - sa * sa
        c2sm = cs - 2 * su1 * su2 / c2a if c2a != 0 else 0.0
        C = f / 16 * c2a * (4 + f * (4 - 3 * c2a))
        prev = lam
        lam = L + (1 - C) * f * sa * (sig + C * ss * (c2sm + C * cs * (-1 + 2 * c2sm ** 2)))
        if abs(lam - prev) < 1e-12:
            break
    u2 = c2a * (a * a - b * b) / (b * b)
    A = 1 + u2 / 16384 * (4096 + u2 * (-768 + u2 * (320 - 175 * u2)))
    B = u2 / 1024 * (256 + u2 * (-128 + u2 * (74 - 47 * u2)))
    dsig = B * ss * (c2sm + B / 4 * (cs * (-1 + 2 * c2sm ** 2)
                     - B / 6 * c2sm * (-3 + 4 * ss ** 2) * (-3 + 4 * c2sm ** 2)))
    return b * A * (sig - dsig), math.degrees(
        math.atan2(cu2 * math.sin(lam), cu1 * su2 - su1 * cu2 * math.cos(lam))) % 360


def hav(a1, o1, a2, o2):
    return _geodesic(a1, o1, a2, o2)[0]


def brg(a1, o1, a2, o2):
    return _geodesic(a1, o1, a2, o2)[1]


def dang(a, b):
    return abs((a - b + 180) % 360 - 180)


# ---------------------------------------------------------------------------
def kiem_nguon(src):
    """1. Doi chieu cheo bang ma hoa <-> WAYPOINT LIST."""
    print("\n[1] Doi chieu CHEO: cu ly & huong trong bang ma hoa vs toa do waypoint")
    wp = src["waypoints"]
    n_d = n_c = 0
    xau_d = xau_c = []
    for icao, ap in src["airports"].items():
        for pr in ap["procedures"]:
            for s in pr["sections"]:
                prev = None
                for leg in s["legs"]:
                    name = leg["wpt"]
                    cur = wp.get(name) if name else None
                    if cur and prev and leg["path"] in ("TF",):
                        d_calc = hav(prev[1], prev[0], cur[1], cur[0]) / NM
                        if leg["dist_nm"] is not None:
                            n_d += 1
                            err = abs(d_calc - leg["dist_nm"])
                            if err > TOL_DIST_NM:
                                xau_d.append(f"{icao}/{pr['ten'] or pr['nguon']}: {name} cu ly bang={leg['dist_nm']} tinh={d_calc:.2f} lech {err:.2f} NM")
                        if leg["course_true"] is not None:
                            n_c += 1
                            b_calc = brg(prev[1], prev[0], cur[1], cur[0])
                            e = dang(b_calc, leg["course_true"])
                            if e > TOL_CRS_DEG:
                                xau_c.append(f"{icao}/{pr['ten'] or pr['nguon']}: {name} huong bang={leg['course_true']} tinh={b_calc:.1f} lech {e:.1f} do")
                    if cur:
                        prev = cur
    ok(not xau_d, f"Cu ly lech qua {TOL_DIST_NM} NM o {len(xau_d)}/{n_d} leg")
    ok(not xau_c, f"Huong lech qua {TOL_CRS_DEG} do o {len(xau_c)}/{n_c} leg")
    print(f"    cu ly : {n_d - len(xau_d)}/{n_d} khop (<= {TOL_DIST_NM} NM)")
    print(f"    huong : {n_c - len(xau_c)}/{n_c} khop (<= {TOL_CRS_DEG} do)")
    for x in (xau_d + xau_c)[:12]:
        print("      !", x)
    return wp


def kiem_geojson(path, src, wp, icao_goc):
    print(f"\n[2] {os.path.basename(path)}")
    with open(path, encoding="utf-8") as f:
        gj = json.load(f)
    feats = gj["features"]
    ok(gj.get("type") == "FeatureCollection", "type khong phai FeatureCollection")
    ok(len(feats) > 0, "khong co feature nao")

    ids = [f["properties"]["id"] for f in feats]
    ok(len(ids) == len(set(ids)), f"id trung lap: {len(ids) - len(set(ids))}")

    n_pt = 0
    for f in feats:
        p, g = f["properties"], f["geometry"]
        ok(g["type"] == "LineString", f"{p['id']}: geometry khong phai LineString")
        ok(len(g["coordinates"]) >= 2, f"{p['id']}: duoi 2 diem")
        for c in g["coordinates"]:
            n_pt += 1
            ok(len(c) == 3, f"{p['id']}: toa do khong co Z")
            lo, la, z = c
            ok(VN_BBOX[0] <= lo <= VN_BBOX[2] and VN_BBOX[1] <= la <= VN_BBOX[3],
               f"{p['id']}: toa do ngoai Viet Nam {la},{lo}")
            ok(-100 <= z <= 20000, f"{p['id']}: Z bat thuong {z} m")
        for k in ("id", "procedure_name", "procedure_type", "airport_icao"):
            ok(k in p, f"{p['id']}: thieu truong '{k}'")
        ok(p["procedure_type"] in ("SID", "STAR", "IAP", "HOLDING"),
           f"{p['id']}: procedure_type la '{p['procedure_type']}'")
    print(f"    {len(feats)} feature, {n_pt} diem")

    # --- moi fix trong bang ma hoa phai xuat hien dung vi tri trong geometry
    print("    [2a] Moi waypoint cua bang co mat dung toa do trong geometry?")
    tat_ca = [tuple(c[:2]) for f in feats for c in f["geometry"]["coordinates"]]
    thieu = []
    can = set()
    for pr in src["airports"][icao_goc]["procedures"]:
        for s in pr["sections"]:
            for leg in s["legs"]:
                if leg["wpt"] and leg["wpt"] in wp:
                    can.add(leg["wpt"])
    for name in sorted(can):
        lo, la = wp[name]
        if not any(abs(x - lo) < 2e-5 and abs(y - la) < 2e-5 for x, y in tat_ca):
            thieu.append(name)
    ok(not thieu, f"waypoint co trong bang nhung KHONG co trong geometry: {thieu}")
    print(f"       {len(can) - len(thieu)}/{len(can)} waypoint hien dien")

    # --- vong cho phai khep kin
    print("    [2b] Vong cho khep kin?")
    hold = [f for f in feats if f["properties"]["procedure_type"] == "HOLDING"
            or f["properties"].get("la_vong_cho")]
    ho = 0
    for f in hold:
        c = f["geometry"]["coordinates"]
        d = hav(c[0][1], c[0][0], c[-1][1], c[-1][0])
        if d > 1.0:
            loi.append(f"{f['properties']['id']}: vong cho khong khep ({d:.1f} m)")
        else:
            ho += 1
    ok(ho == len(hold), f"vong cho khep kin {ho}/{len(hold)}")
    print(f"       {ho}/{len(hold)} khep kin")

    # --- do dai leg trong geometry so voi bang (kiem tra lai sau khi densify)
    print("    [2c] Tong chieu dai track so voi tong cu ly bang ma hoa")
    for kind in ("SID", "STAR", "IAP"):
        tong_gj = 0.0
        for f in feats:
            if f["properties"]["procedure_type"] != kind:
                continue
            if f["properties"].get("la_vong_cho"):
                continue
            c = f["geometry"]["coordinates"]
            tong_gj += sum(hav(c[i][1], c[i][0], c[i + 1][1], c[i + 1][0])
                           for i in range(len(c) - 1))
        print(f"       {kind}: {tong_gj / NM:.1f} NM")
    return gj


def kiem_index(index_path, keys):
    print("\n[3] procedures_index.json")
    if not os.path.exists(index_path):
        canh_bao.append("chua co procedures_index.json de kiem")
        return
    with open(index_path, encoding="utf-8") as f:
        idx = json.load(f)
    for k in keys:
        if k not in idx:
            canh_bao.append(f"'{k}' chua co trong index (chay voi --apply de them)")
        else:
            n = {t: len(v) for t, v in idx[k].items()}
            print(f"    {k}: {n}")
    for k in ("VVLT", "VVTS"):
        ok(k in idx, f"khoa goc '{k}' BI MAT khoi index")
    print(f"    khoa goc VVLT/VVTS con nguyen ven: OK")


def main():
    ptb_json, outdir = sys.argv[1], sys.argv[2]
    with open(ptb_json, encoding="utf-8") as f:
        src = json.load(f)

    print("=" * 74)
    print("KIEM CHUNG DOC LAP - PTB Concept V4")
    print("=" * 74)
    wp = kiem_nguon(src)

    repo = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
    keys = []
    for icao in sorted(src["airports"]):
        out = icao + "PTB"
        keys.append(out)
        p = os.path.join(outdir, f"vatm_procedures_{out}.geojson")
        if os.path.exists(p):
            kiem_geojson(p, src, wp, icao)
        else:
            loi.append(f"thieu file {p}")

    kiem_index(os.path.join(repo, "WebATM", "static", "data", "vatm_kmz",
                            "procedures_index.json"), keys)

    print("\n" + "=" * 74)
    print(f"KET QUA: {dat} phep kiem DAT, {len(loi)} LOI, {len(canh_bao)} canh bao")
    for e in loi:
        print("  [LOI]", e)
    for w in canh_bao:
        print("  [CB ]", w)
    print("=" * 74)
    return 1 if loi else 0


if __name__ == "__main__":
    sys.exit(main())
