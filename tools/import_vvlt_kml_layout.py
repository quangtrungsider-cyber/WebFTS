"""Nhap mat bang VVLT tu KML tong hop (GD1 SUP 61/26 + quy hoach 4 CHC/4 nha ga).

Nguon: LongThanh_VVLT_Full_4RWY_4Term_05L_TWY_Clean.kml (8 thu muc, 166 doi tuong,
WGS-84, ExtendedData day du: Stand_ID/Max_ICAO_Code/INS/VDGS/Taxilane_In-Out/PCR/
Published_Width_m/RWY_End/Dist_RCL_m...).

Sinh ra trong dataset vietnam_kml_layout (normalized/airports/VVLT + VVLT goc):
  cac lop hien co   : runways, runway_centerlines, runway_labels, pavements,
                      taxiway_centerlines, taxiway_labels, gates, ground_markings,
                      obstacles, boundaries (nha ga/cong trinh)
  cac lop MOI       : holding_positions.geojson (CAT I / CAT II-III / IHP),
                      hotspots.geojson, navaids_ctr.geojson
  do thi mat dat    : surface_graph.json  (node-edge, snap 2.5 m, width/type/
                      oneway RET/phase tren tung canh)
  luat khai thac    : operating_rules.json (SUP 61/26 muc 2.20: khoa san do,
                      cum 9-13, Stand 15 D25/D24, Stand 1 DT1, khoa B-stub,
                      cap D16/17..., cam re sau RET, LVP 90 m -> 107.5 m)

Moi feature mang `phase`: GD1 (thu muc 01-07) | 2CHC_BAC (08c + Runway B 05L/23R)
| HOAN_THIEN (Runway C/D + 4 nha ga). Giu nguyen toan bo ExtendedData goc trong
properties (khong doi ten khoa). Chay lai nhieu lan cho cung ket qua.
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import os
import re
import sys
import xml.etree.ElementTree as ET

sys.stdout.reconfigure(encoding="utf-8")

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DS = os.path.join(REPO, "FTS Server", "data", "aerodrome_layout", "datasets", "vietnam_kml_layout")
SNAP_M = 2.5

LAT0, LON0 = 10.7844444, 107.0411111
M_LAT = 111132.92 - 559.82 * math.cos(2 * math.radians(LAT0))
M_LON = 111412.84 * math.cos(math.radians(LAT0)) - 93.5 * math.cos(3 * math.radians(LAT0))


def S(tag):
    return tag.split("}")[-1]


def kname(el):
    n = next((c for c in el if S(c.tag) == "name"), None)
    return (n.text or "").strip() if n is not None else ""


def edata(pm):
    out = {}
    for d in pm.iter():
        if S(d.tag) == "Data":
            v = d.find("{http://www.opengis.net/kml/2.2}value")
            out[d.get("name")] = (v.text or "").strip() if v is not None else ""
    return out


def geoms(pm):
    """[(kieu, [[lon,lat,alt],...]), ...] — gom het Point/LineString/Polygon."""
    out = []
    for g in pm.iter():
        t = S(g.tag)
        if t not in ("Point", "LineString", "Polygon"):
            continue
        if t == "Polygon":
            ring = g.find(".//{http://www.opengis.net/kml/2.2}outerBoundaryIs//"
                          "{http://www.opengis.net/kml/2.2}coordinates")
            co = ring
        else:
            co = g.find("{http://www.opengis.net/kml/2.2}coordinates")
        if co is None or not co.text:
            continue
        pts = []
        for tok in co.text.split():
            p = tok.split(",")
            if len(p) >= 2:
                pts.append([round(float(p[0]), 8), round(float(p[1]), 8),
                            round(float(p[2]), 2) if len(p) > 2 else 0.0])
        if pts:
            out.append((t, pts))
    return out


def phase_of(path):
    p = "/".join(path)
    if "08b" in p or "Runway C" in p or "Runway D" in p:
        return "HOAN_THIEN"
    if "08c" in p or "Runway B" in p:
        return "2CHC_BAC"
    if "08a" in p:                      # runway B nam trong 08a
        return "2CHC_BAC" if "Runway B" in p else "HOAN_THIEN"
    return "GD1"


def feat(geom_type, coords, **props):
    if geom_type == "Polygon":
        if coords[0] != coords[-1]:
            coords = coords + [coords[0]]
        g = {"type": "Polygon", "coordinates": [coords]}
    elif geom_type == "Point":
        g = {"type": "Point", "coordinates": coords[0]}
    else:
        g = {"type": "LineString", "coordinates": coords}
    return {"type": "Feature",
            "properties": {k: v for k, v in props.items() if v not in (None, "")},
            "geometry": g}


def twy_type(path, name):
    p = "/".join(path)
    if "03a" in p or "Parallel" in p:
        return "parallel"
    if "RET" in p or name.startswith("RET"):
        return "ret"
    if "03d" in p or "Taxilane" in p or name.startswith("TXL"):
        return "taxilane"
    if "Crossing" in p or "End-Around" in p or "03c" in p or "Connecting" in p:
        return "connecting"
    return "connecting"


# ------------------------------------------------------------------ main parse
def parse_kml(kml_path):
    root = ET.parse(kml_path).getroot()
    doc = root[0] if S(root[0].tag) == "Document" else root

    L = {k: [] for k in ("runways", "runway_centerlines", "runway_labels",
                         "pavements", "taxiway_centerlines", "taxiway_labels",
                         "gates", "ground_markings", "obstacles", "boundaries",
                         "holding_positions", "hotspots", "navaids_ctr")}
    graph_lines = []          # (coords, props) de dung do thi
    arp = None

    def walk(el, path):
        nonlocal arp
        for c in el:
            t = S(c.tag)
            if t == "Folder":
                walk(c, path + [kname(c)])
            elif t == "Placemark":
                handle(c, path)

    def handle(pm, path):
        nonlocal arp
        name = kname(pm)
        ed = edata(pm)
        ph = phase_of(path)
        p0 = path[0] if path else ""
        base = dict(name=name, folder="/".join(path), phase=ph, **ed)

        for gt, pts in geoms(pm):
            if p0.startswith("01"):
                arp = pts[0]
                L["runway_labels"].append(feat("Point", pts, type="arp_label", **base))

            elif p0.startswith("02") or "Runway" in "/".join(path):
                nl = name.lower()
                if gt == "Polygon":
                    key = ("ground_markings" if ("strip" in nl or "dải bay" in nl or "resa" in nl or "lề" in nl or "shoulder" in nl)
                           else "runways")
                    L[key].append(feat(gt, pts, type=("resa" if "resa" in nl else
                                                      "strip" if ("strip" in nl or "dải bay" in nl) else
                                                      "shoulder" if ("lề" in nl or "shoulder" in nl) else "runway"), **base))
                elif gt == "LineString":
                    if "tim" in nl or "centerline" in nl.replace("center line", "centerline"):
                        L["runway_centerlines"].append(feat(gt, pts, type="runway_centerline", **base))
                        graph_lines.append((pts, dict(name=ed.get("RWY") or name, type="runway",
                                                      width_m=45.0, phase=ph)))
                    else:
                        L["ground_markings"].append(feat(gt, pts, type="runway_marking", **base))
                else:
                    # rut gon nhan THR ("THR 05R / DER 23L (Elev 46.8 m)" -> "THR 05R")
                    mthr = re.match(r"\s*THR\s+(\d{2}[LRC]?)", name)
                    base2 = dict(base)
                    if mthr:
                        base2["name"] = f"THR {mthr.group(1)}"
                        base2["ten_day_du"] = name
                    L["runway_labels"].append(feat("Point", pts, type=(
                        "thr" if "THR" in name else "runway_point"), **base2))

            elif p0.startswith("03") or "08c" in "/".join(path):
                if gt == "Polygon":
                    L["pavements"].append(feat(gt, pts, type="taxiway_pavement", **base))
                elif gt == "LineString":
                    tt = twy_type(path, name)
                    nm = ed.get("TWY_Name") or name
                    w = ed.get("Published_Width_m") or ed.get("Width_m")
                    L["taxiway_centerlines"].append(feat(gt, pts, type=tt, **base))
                    graph_lines.append((pts, dict(
                        name=nm, type=tt,
                        width_m=float(w) if w else None,
                        pcr=ed.get("PCR"), phase=ph)))
                else:
                    L["taxiway_labels"].append(feat("Point", pts, type="taxiway_label", **base))

            elif p0.startswith("04"):
                if gt == "Polygon":
                    L["pavements"].append(feat(gt, pts, type="apron", **base))
                elif gt == "Point" and ed.get("Stand_ID"):
                    L["gates"].append(feat("Point", pts, type="gate",
                                           name=ed["Stand_ID"], **{k: v for k, v in base.items() if k != "name"},
                                           ten_goc=name))

            elif p0.startswith("05"):
                sub = "/".join(path)
                if "05d" in sub:
                    L["hotspots"].append(feat(gt, pts, type="hotspot", **base))
                else:
                    cat = ("CAT_I" if "05a" in sub else
                           "CAT_II_III" if "05b" in sub else "IHP")
                    L["holding_positions"].append(feat(gt, pts, type="holding_position",
                                                       cat=cat, **base))

            elif p0.startswith("06"):
                if gt == "Polygon":
                    L["boundaries"].append(feat(gt, pts, type="building", **base))
                else:
                    L["obstacles"].append(feat("Point", pts, type=ed.get("OBST_ID", "building_point"), **base))

            elif p0.startswith("07"):
                L["navaids_ctr"].append(feat(gt, pts,
                                             type=("ctr" if "CTR" in "/".join(path) or "CTR" in name else "navaid"),
                                             **base))

            elif p0.startswith("08"):
                # 08a/08b xu ly nhu runway/building theo noi dung
                sub = "/".join(path)
                nl = name.lower()
                if "08b" in sub:
                    L["boundaries"].append(feat(gt, pts, type="terminal_plan", **base))
                elif gt == "Polygon":
                    key = ("ground_markings" if ("strip" in nl or "resa" in nl) else "runways")
                    L[key].append(feat(gt, pts, type="runway_plan", **base))
                elif gt == "LineString":
                    if "tim" in nl or "centerline" in nl:
                        L["runway_centerlines"].append(feat(gt, pts, type="runway_centerline", **base))
                        graph_lines.append((pts, dict(name=name, type="runway", width_m=45.0, phase=ph)))
                    else:
                        L["ground_markings"].append(feat(gt, pts, type="runway_marking", **base))
                else:
                    L["runway_labels"].append(feat("Point", pts, type="runway_point", **base))

    walk(doc, [])

    # ---- Nhan hien thi (KML khong co diem nhan rieng) ----
    # 1) Ten duong lan: moi ten mot nhan tai trung diem chuoi dai nhat cua ten do
    def short_twy(props):
        nm = props.get("TWY_Name") or props.get("name") or ""
        m = re.search(r"\b(TXL\s+)?([BD]\d{1,2}|B15|A\d?|RET-\d|1E)\b", str(nm))
        return m.group(2) if m else None
    best = {}
    for f in L["taxiway_centerlines"]:
        lbl = short_twy(f["properties"])
        if not lbl:
            continue
        c = f["geometry"]["coordinates"]
        length = sum(math.hypot((c[i+1][1]-c[i][1]) * M_LAT, (c[i+1][0]-c[i][0]) * M_LON)
                     for i in range(len(c) - 1))
        key = (lbl, f["properties"].get("phase", "GD1"))
        if key not in best or length > best[key][0]:
            best[key] = (length, c[len(c)//2], f["properties"].get("phase", "GD1"))
    for (lbl, ph), (_, mid, phv) in best.items():
        L["taxiway_labels"].append(feat("Point", [mid], name=lbl,
                                        type="taxiway_label", phase=phv))

    # 2) So hieu dau duong CHC tai dung nguong (05R o dau tay nam...)
    for f in L["runway_centerlines"]:
        nm = str(f["properties"].get("name", ""))
        m = re.search(r"(\d{2}[LRC]?)/(\d{2}[LRC]?)", nm)
        c = f["geometry"]["coordinates"]
        if not m or len(c) < 2:
            continue
        d1, d2 = m.group(1), m.group(2)
        az = (math.degrees(math.atan2((c[-1][0]-c[0][0]) * M_LON,
                                      (c[-1][1]-c[0][1]) * M_LAT)) + 360) % 360
        # bay tu nguong d1 co huong ~ d1*10: neu az khop d1 thi dau DAU la nguong d1
        def dif(d, a):
            return abs((int(d[:2]) * 10 - a + 180) % 360 - 180)
        first, last = (d1, d2) if dif(d1, az) <= dif(d2, az) else (d2, d1)
        ph = f["properties"].get("phase", "GD1")
        L["runway_labels"].append(feat("Point", [c[0]], name=first,
                                       type="rwy_designator", phase=ph))
        L["runway_labels"].append(feat("Point", [c[-1]], name=last,
                                       type="rwy_designator", phase=ph))

    # 3) Ten hien thi vi tri do: "Stand 11 (E)" (name van la Stand_ID cho do thi/luat)
    for g in L["gates"]:
        p = g["properties"]
        p["ten_hien_thi"] = f"Stand {p.get('name')} ({p.get('Max_ICAO_Code', '?')})"

    return L, graph_lines, arp


# ------------------------------------------------------------------ do thi
def build_graph(graph_lines, gates, holdings):
    """Node-edge voi snap SNAP_M; them node stand (noi vao taxilane gan nhat)
    va node holding (gan vao canh gan nhat)."""
    def key_of(lon, lat, grid):
        return (round(lon * M_LON / grid), round(lat * M_LAT / grid))

    nodes, node_xy = {}, []

    def node_id(lon, lat):
        k = key_of(lon, lat, SNAP_M)
        if k not in nodes:
            nodes[k] = len(node_xy)
            node_xy.append([round(lon, 8), round(lat, 8)])
        return nodes[k]

    edges = []
    for pts, props in graph_lines:
        for i in range(len(pts) - 1):
            a = node_id(pts[i][0], pts[i][1])
            b = node_id(pts[i + 1][0], pts[i + 1][1])
            if a == b:
                continue
            la1, lo1 = pts[i][1], pts[i][0]
            la2, lo2 = pts[i + 1][1], pts[i + 1][0]
            L = math.hypot((la2 - la1) * M_LAT, (lo2 - lo1) * M_LON)
            edges.append(dict(a=a, b=b, len_m=round(L, 1), **{k: v for k, v in props.items() if v is not None}))

    # ---- Noi node treo vao canh gan nhat (<= 3 m): cac giao cat trong KML
    # thuong khong co vertex chung; neu bo qua, do thi vo thanh hang tram manh.
    def xy_m(i):
        x, y = node_xy[i]
        return (x * M_LON, y * M_LAT)

    def noi_node_treo(ban_kinh_m=3.0, vong=3):
        for _ in range(vong):
            deg = {}
            for e in edges:
                deg[e["a"]] = deg.get(e["a"], 0) + 1
                deg[e["b"]] = deg.get(e["b"], 0) + 1
            treo = [i for i in range(len(node_xy)) if deg.get(i, 0) == 1]
            them = 0
            for nid in treo:
                px, py = xy_m(nid)
                best = None  # (dist, e_idx, t, qx, qy)
                for ei, e in enumerate(edges):
                    if e["a"] == nid or e["b"] == nid:
                        continue
                    ax, ay = xy_m(e["a"]); bx, by = xy_m(e["b"])
                    vx, vy = bx - ax, by - ay
                    L2 = vx * vx + vy * vy
                    if L2 < 1e-9:
                        continue
                    t = max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / L2))
                    qx, qy = ax + t * vx, ay + t * vy
                    d = math.hypot(px - qx, py - qy)
                    if best is None or d < best[0]:
                        best = (d, ei, t, qx, qy)
                if best is None or best[0] > ban_kinh_m:
                    continue
                d, ei, t, qx, qy = best
                e = edges[ei]
                if t < 0.02:
                    tgt = e["a"]
                elif t > 0.98:
                    tgt = e["b"]
                else:
                    # tach canh tai diem chieu
                    lon, lat = qx / M_LON, qy / M_LAT
                    tgt = node_id(lon, lat)
                    if tgt not in (e["a"], e["b"]):
                        nw = dict(e)
                        la, lb = e["len_m"] * t, e["len_m"] * (1 - t)
                        e2 = dict(e); e2["a"], e2["len_m"] = tgt, round(lb, 1)
                        e["b"], e["len_m"] = tgt, round(la, 1)
                        edges.append(e2)
                if tgt != nid:
                    edges.append(dict(a=nid, b=tgt, len_m=round(d, 1),
                                      name=e.get("name"), type=e.get("type", "connecting"),
                                      phase=e.get("phase", "GD1"), noi_tu_dong=True))
                    them += 1
            if not them:
                break
        return

    def noi_vao_runway(max_m=150.0):
        """Dau nhanh B1-B12/RET/A1-A4 dung o vach cho/mep duong -> keo dai toi
        diem chieu tren tim duong CHC (runway entry), tach canh runway tai do."""
        rwy_edges = [ei for ei, e in enumerate(edges) if e.get("type") == "runway"]
        deg = {}
        for e in edges:
            deg[e["a"]] = deg.get(e["a"], 0) + 1
            deg[e["b"]] = deg.get(e["b"], 0) + 1
        them = 0
        for nid in [i for i in range(len(node_xy)) if deg.get(i, 0) == 1]:
            # chi noi dau nhanh thuoc loai co the cham duong CHC
            ke = next((e for e in edges if (e["a"] == nid or e["b"] == nid)
                       and e.get("type") in ("connecting", "ret", "parallel")), None)
            if ke is None:
                continue
            px, py = xy_m(nid)
            best = None
            for ei in rwy_edges:
                e = edges[ei]
                ax, ay = xy_m(e["a"]); bx, by = xy_m(e["b"])
                vx, vy = bx - ax, by - ay
                L2 = vx * vx + vy * vy
                if L2 < 1e-9:
                    continue
                t = max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / L2))
                qx, qy = ax + t * vx, ay + t * vy
                d = math.hypot(px - qx, py - qy)
                if best is None or d < best[0]:
                    best = (d, ei, t, qx, qy)
            if best is None or best[0] > max_m:
                continue
            d, ei, t, qx, qy = best
            e = edges[ei]
            if t < 0.01:
                tgt = e["a"]
            elif t > 0.99:
                tgt = e["b"]
            else:
                lon, lat = qx / M_LON, qy / M_LAT
                tgt = node_id(lon, lat)
                if tgt not in (e["a"], e["b"]):
                    e2 = dict(e); e2["a"], e2["len_m"] = tgt, round(e["len_m"] * (1 - t), 1)
                    e["b"], e["len_m"] = tgt, round(e["len_m"] * t, 1)
                    edges.append(e2)
            if tgt != nid:
                edges.append(dict(a=nid, b=tgt, len_m=round(d, 1),
                                  name=ke.get("name"), type="runway_entry",
                                  phase=ke.get("phase", "GD1"), noi_tu_dong=True))
                them += 1
        print(f"      noi_vao_runway: them {them} canh runway_entry")

    def noi_cung_ten():
        """Cac chuoi CUNG TEN (vd duong lan D29 va vet lan TXL D29 mang
        TWY_Name=D29) phai lien thong: noi cap endpoint gan nhat giua cac
        thanh phan cung ten cho den khi moi ten con 1 thanh phan."""
        def norm(nm):
            if not nm:
                return None
            m2 = re.search(r"\b([BD]\d{1,2}|B15|TXL\s*([BD]\d{1,2}))\b", str(nm))
            if m2:
                return (m2.group(2) or m2.group(1)).replace(" ", "")
            return str(nm).strip()
        them = 0
        for _ in range(4):
            by_name = collections.defaultdict(list)
            for ei, e in enumerate(edges):
                nm2 = norm(e.get("name"))
                if nm2:
                    by_name[nm2].append(ei)
            progress = False
            for nm2, eis in by_name.items():
                # thanh phan lien thong noi bo cua rieng ten nay
                par = {}
                def find(x):
                    while par.get(x, x) != x:
                        par[x] = par.get(par[x], par[x]); x = par[x]
                    return x
                def union(x, y):
                    par.setdefault(x, x); par.setdefault(y, y)
                    par[find(x)] = find(y)
                for ei in eis:
                    union(edges[ei]["a"], edges[ei]["b"])
                comps = collections.defaultdict(set)
                for ei in eis:
                    comps[find(edges[ei]["a"])].add(edges[ei]["a"])
                    comps[find(edges[ei]["b"])].add(edges[ei]["b"])
                groups = list(comps.values())
                if len(groups) < 2:
                    continue
                # noi nhom 2.. vao nhom 1 qua cap diem gan nhat
                base = groups[0]
                for g in groups[1:]:
                    bd, pair = 1e18, None
                    for i in base:
                        xi, yi = xy_m(i)
                        for j in g:
                            xj, yj = xy_m(j)
                            d = math.hypot(xi - xj, yi - yj)
                            if d < bd:
                                bd, pair = d, (i, j)
                    if pair and bd < 400:
                        e0 = edges[eis[0]]
                        edges.append(dict(a=pair[0], b=pair[1], len_m=round(bd, 1),
                                          name=nm2, type=e0.get("type", "connecting"),
                                          phase=e0.get("phase", "GD1"), noi_tu_dong=True))
                        base = base | g
                        them += 1
                        progress = True
            if not progress:
                break
        print(f"      noi_cung_ten: them {them} canh")

    noi_vao_runway()
    noi_cung_ten()
    noi_node_treo(3.0)
    noi_node_treo(12.0)

    # RET mot chieu: tu diem cham duong CHC -> ra. Xac dinh: dau nao cua chuoi
    # RET nam gan tim duong CHC nhat lam dau vao.
    rwy_nodes = {e["a"] for e in edges if e["type"] == "runway"} | \
                {e["b"] for e in edges if e["type"] == "runway"}
    rxy = [node_xy[i] for i in rwy_nodes] or [[LON0, LAT0]]

    def d_to_rwy(nid):
        x, y = node_xy[nid]
        return min(math.hypot((y - q[1]) * M_LAT, (x - q[0]) * M_LON) for q in rxy)

    for e in edges:
        if e["type"] == "ret":
            e["oneway"] = "a_to_b" if d_to_rwy(e["a"]) <= d_to_rwy(e["b"]) else "b_to_a"

    # stand -> noi vao node gan nhat (uu tien taxilane)
    def nearest_node(lon, lat, pref_types=None):
        best, bd = None, 1e18
        pref_nodes = None
        if pref_types:
            pref_nodes = {e["a"] for e in edges if e["type"] in pref_types} | \
                         {e["b"] for e in edges if e["type"] in pref_types}
        for i, (x, y) in enumerate(node_xy):
            if pref_nodes is not None and i not in pref_nodes:
                continue
            d = math.hypot((lat - y) * M_LAT, (lon - x) * M_LON)
            if d < bd:
                bd, best = d, i
        return best, bd

    def nodes_of_names(names):
        out = set()
        for e in edges:
            nm2 = str(e.get("name") or "")
            if any(re.search(rf"{re.escape(n)}", nm2) for n in names):
                out.add(e["a"]); out.add(e["b"])
        return out

    stand_nodes = {}
    for g in gates:
        lon, lat = g["geometry"]["coordinates"][:2]
        sid = g["properties"]["name"]
        nid = node_id(lon, lat)
        # uu tien noi dung vet lan khai bao trong SUP (Taxilane_In/Out)
        lanes = []
        for k in ("Taxilane_In", "Taxilane_Out"):
            v = str(g["properties"].get(k) or "")
            lanes += re.findall(r"[BD]\d{1,2}|1E", v)
        cand = nodes_of_names(set(lanes)) if lanes else None
        tgt, bd = None, 1e18
        pool = cand if cand else None
        for i, (x, y) in enumerate(node_xy):
            if i == nid:
                continue
            if pool is not None and i not in pool:
                continue
            d = math.hypot((lat - y) * M_LAT, (lon - x) * M_LON)
            if d < bd:
                bd, tgt = d, i
        if (tgt is None or bd > 300) and pool is not None:
            tgt, bd = nearest_node(lon, lat, pref_types={"taxilane", "connecting"})
        if tgt is not None and tgt != nid:
            edges.append(dict(a=nid, b=tgt, len_m=round(bd, 1), name=f"stand_{sid}",
                              type="pushback", phase=g["properties"].get("phase", "GD1")))
        stand_nodes[sid] = nid

    holding_nodes = {}
    for h in holdings:
        c = h["geometry"]["coordinates"]
        pt = c if isinstance(c[0], float) else c[len(c) // 2]
        nid, d = nearest_node(pt[0], pt[1])
        if nid is not None and d < 60:
            holding_nodes[h["properties"].get("name", "?")] = {
                "node": nid, "cat": h["properties"].get("cat"),
                "twy": h["properties"].get("TWY"),
                "dist_rcl_m": h["properties"].get("Dist_RCL_m")}

    return {"snap_m": SNAP_M,
            "nodes": node_xy,
            "edges": edges,
            "stand_nodes": stand_nodes,
            "holding_nodes": holding_nodes}


# ------------------------------------------------------------------ luat
def operating_rules():
    """SUP 61/26 muc 2.20 — ma hoa thanh du lieu may doc duoc."""
    return {
        "nguon": "AIP SUP 61/26 muc 2.20 (CAAV phe duyet 12 NOV 2026)",
        "stand_code_limits": {
            "C": ["1", "135"],
            "E": ["2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12",
                   "13", "14", "16", "130", "131", "132", "133", "134", "136"],
            "F": ["15", "1E", "1H", "2H", "3H", "4H"],
        },
        "khoa_san_do": [
            {"id": "lien_ke", "mo_ta": "Cam day lui/keo/lan dong thoi tren 2 vi tri do lien ke",
             "loai": "adjacent_stand_lock"},
            {"id": "cum_9_13", "mo_ta": "Cum 9-13: moi thoi diem chi 01 tau day ra hoac lan vao",
             "loai": "mutex_group", "stands": ["9", "10", "11", "12", "13"], "max_dong_thoi": 1},
            {"id": "stand_15_codeF", "mo_ta": "Stand 15 Code F chi ra/vao qua D25; khoa D24 khi co Code F tren D25",
             "loai": "conditional_lock", "stand": "15", "dieu_kien_code": "F",
             "tuyen_bat_buoc": "D25", "khoa_khi_dung": ["D24"]},
            {"id": "stand_1_DT1", "mo_ta": "Stand 1: day lui sau den IHP DT1 truoc khi keo ra D28 mui huong Bac",
             "loai": "pushback_via", "stand": "1", "qua_diem": "DT1", "ra_tuyen": "D28"},
        ],
        "khoa_duong_lan": [
            {"id": f"cho_{b}", "loai": "hold_blocks",
             "mo_ta": f"Tau dung cho tren {b}: cam van hanh TWY B phia sau" +
                      (f"; chan re vao {d}" if d else ""),
             "diem_cho": b, "chan": ["B"] + ([d] if d else [])}
            for b, d in [("B1", None), ("B2", None), ("B3", None),
                          ("B10", "D27"), ("B11", "D30"), ("B12", "D31")]
        ],
        "cap_duong_lan_codeF": {
            "mo_ta": "Code F tren mot duong trong cap -> cam khai thac dong thoi duong con lai",
            "cap": [["D16", "D17"], ["D18", "D19"], ["D20", "D21"], ["D22", "D23"],
                     ["D24", "D25"], ["D26", "D27"], ["D28", "D29"], ["D30", "D31"]],
        },
        "cam_re_sau_RET": [
            {"tu": "B5", "cam_vao": ["D16"]},
            {"tu": "B6", "cam_vao": ["D17", "D19"]},
            {"tu": "B8", "cam_vao": ["D23"]},
            {"tu": "B9", "cam_vao": ["D25"]},
        ],
        "lvp": {"mo_ta": "Normal dung vach CAT I (90 m tu tim CHC); LVP dung vach CAT II/III (107.5 m)",
                "normal_dist_rcl_m": 90.0, "lvp_dist_rcl_m": 107.5},
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("kml")
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    L, graph_lines, arp = parse_kml(args.kml)
    for k, v in sorted(L.items()):
        print(f"  {k:22s} {len(v):4d} feature")
    print(f"  graph input: {len(graph_lines)} chuoi tim")

    G = build_graph(graph_lines, L["gates"], L["holding_positions"])
    print(f"  do thi: {len(G['nodes'])} node, {len(G['edges'])} canh, "
          f"{len(G['stand_nodes'])} stand, {len(G['holding_nodes'])} holding")

    if not args.apply:
        print("(thu nghiem -- them --apply de ghi)")
        return

    norm = os.path.join(DS, "normalized", "airports", "VVLT")
    root = os.path.join(DS, "VVLT")
    os.makedirs(norm, exist_ok=True); os.makedirs(root, exist_ok=True)
    for k, v in L.items():
        with open(os.path.join(norm, f"{k}.geojson"), "w", encoding="utf-8") as f:
            json.dump({"type": "FeatureCollection", "features": v}, f, ensure_ascii=False)
    # dang KML goc dataset (de len danh sach + feature counts)
    alias = {"runways": "runways.geojson", "taxiway_centerlines": "taxiways.geojson",
             "pavements": "aprons.geojson", "gates": "stands.geojson",
             "taxiway_labels": "labels.geojson", "runway_centerlines": "lines.geojson"}
    for k, fn in alias.items():
        with open(os.path.join(root, fn), "w", encoding="utf-8") as f:
            json.dump({"type": "FeatureCollection", "features": L[k]}, f, ensure_ascii=False)
    with open(os.path.join(norm, "surface_graph.json"), "w", encoding="utf-8") as f:
        json.dump(G, f, ensure_ascii=False)
    with open(os.path.join(norm, "operating_rules.json"), "w", encoding="utf-8") as f:
        json.dump(operating_rules(), f, ensure_ascii=False, indent=1)
    print(f"Da ghi {len(L)+2} file + {len(alias)} alias vao dataset VVLT")


if __name__ == "__main__":
    main()
