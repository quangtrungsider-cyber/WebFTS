"""Kiem chung DOC LAP mang dinh tuyen VVLT (routing_network.json).

Doc lai KML goc bang ma rieng (KHONG import import_vvlt_routing_network) roi doi
chieu voi file da ghi. Dung lai ham cua bo sinh chi chung minh tu nhat quan.

Chay:  python tools/_verify_vvlt_routing_network.py <duong_dan_KML>
"""
from __future__ import annotations

import collections
import json
import math
import os
import re
import sys
import xml.etree.ElementTree as ET

sys.stdout.reconfigure(encoding="utf-8")

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
NORM = os.path.join(REPO, "FTS Server", "data", "aerodrome_layout", "datasets",
                    "vietnam_kml_layout", "normalized", "airports", "VVLT")
K = "{http://www.opengis.net/kml/2.2}"

# Ban kinh trai dat cuc bo -- tinh doc lap bang cong thuc khac bo sinh
# (bo sinh dung chuoi Taylor theo vi do; day dung WGS-84 truc tiep).
A_WGS, F_WGS = 6378137.0, 1 / 298.257223563
LAT0 = 10.7844444


def _m_per_deg(lat_deg):
    e2 = F_WGS * (2 - F_WGS)
    s = math.sin(math.radians(lat_deg))
    w = math.sqrt(1 - e2 * s * s)
    m_lat = A_WGS * (1 - e2) / (w ** 3) * math.pi / 180.0
    m_lon = A_WGS / w * math.cos(math.radians(lat_deg)) * math.pi / 180.0
    return m_lat, m_lon


M_LAT, M_LON = _m_per_deg(LAT0)

KQ = []


def kiem(ten, dat, chi_tiet=""):
    KQ.append((ten, bool(dat), chi_tiet))


def tag(e):
    return e.tag.split("}")[-1]


def ten(el):
    n = next((c for c in el if tag(c) == "name"), None)
    return (n.text or "").strip() if n is not None else ""


def doc_folder(doc, nhan):
    for f in doc.iter():
        if tag(f) == "Folder" and ten(f) == nhan:
            return [p for p in f if tag(p) == "Placemark"]
    return []


def ed_of(pm):
    o = {}
    for d in pm.iter():
        if tag(d) == "Data":
            v = d.find(K + "value")
            o[d.get("name")] = (v.text or "").strip() if v is not None else ""
    return o


def co_of(pm):
    c = pm.find(".//" + K + "coordinates")
    if c is None or not c.text:
        return []
    return [[float(t.split(",")[0]), float(t.split(",")[1])]
            for t in c.text.split() if len(t.split(",")) >= 2]


def d_m(p, q):
    return math.hypot((q[0] - p[0]) * M_LON, (q[1] - p[1]) * M_LAT)


def seg_d(p, a, b):
    ax, ay = a[0] * M_LON, a[1] * M_LAT
    bx, by = b[0] * M_LON, b[1] * M_LAT
    px, py = p[0] * M_LON, p[1] * M_LAT
    vx, vy = bx - ax, by - ay
    L2 = vx * vx + vy * vy
    if L2 < 1e-12:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / L2))
    return math.hypot(px - (ax + t * vx), py - (ay + t * vy))


def main():
    if len(sys.argv) < 2:
        raise SystemExit("Thieu duong dan KML")
    kml = sys.argv[1]
    root = ET.parse(kml).getroot()
    doc = root[0] if tag(root[0]) == "Document" else root

    N = {ed_of(p)["Node_ID"]: (ed_of(p), co_of(p)[0]) for p in doc_folder(doc, "09a_Routing_Nodes")}
    E = [(ed_of(p), co_of(p)) for p in doc_folder(doc, "09b_Routing_Edges")]
    R = [ed_of(p) for p in doc_folder(doc, "09c_Standard_Routes_23R_ARR_23L_DEP")]
    ST = {ed_of(p)["Stand_ID"]: (ed_of(p), co_of(p)[0]) for p in doc_folder(doc, "04b_Aircraft_Stands_FTS")}

    with open(os.path.join(NORM, "routing_network.json"), encoding="utf-8") as f:
        net = json.load(f)

    # --- 1-4: so luong doc lap tu KML khop file da ghi
    kiem("01 so nut 68", len(N) == 68 == len(net["nodes"]), f"KML={len(N)} file={len(net['nodes'])}")
    kiem("02 so canh 78", len(E) == 78 == len(net["edges"]), f"KML={len(E)} file={len(net['edges'])}")
    kiem("03 so tuyen mau 18", len(R) == 18 == len(net["standard_routes"]), f"KML={len(R)}")
    kiem("04 so bai do 28", len(ST) == 28 == len(net["stands"]), f"KML={len(ST)}")

    # --- 5: toa do tung nut khop (sai so lam tron <= 1 cm)
    xau = [n for n, (_e, c) in N.items()
           if n not in net["nodes"] or d_m(c, [net["nodes"][n]["lon"], net["nodes"][n]["lat"]]) > 0.01]
    kiem("05 toa do nut khop KML", not xau, f"lech: {xau[:5]}")

    # --- 6: Edge_ID duy nhat, hai dau deu la nut hop le
    eid = [e["Edge_ID"] for e, _c in E]
    kiem("06 Edge_ID duy nhat", len(eid) == len(set(eid)))
    la = [e["Edge_ID"] for e, _c in E if e["From_Node"] not in N or e["To_Node"] not in N]
    kiem("07 canh khong tro nut la", not la, f"{la[:5]}")

    # --- 8: tu vung Direction
    hd = {e["Direction"] for e, _c in E}
    kiem("08 Direction hop le", hd <= {"ONE_WAY", "BI_DIR"}, f"{sorted(hd)}")

    # --- 9: dung lai ke co huong tu dau, kiem 18 tuyen mau di duoc
    adj = collections.defaultdict(set)
    for e, _c in E:
        adj[e["From_Node"]].add(e["To_Node"])
        if e["Direction"] == "BI_DIR":
            adj[e["To_Node"]].add(e["From_Node"])
    thieu = []
    for r in R:
        s = [t.strip() for t in r["Node_Sequence"].split(",") if t.strip()]
        for a, b in zip(s, s[1:], strict=False):
            if b not in adj[a]:
                thieu.append(f"{r['Route_ID']}:{a}->{b}")
    kiem("09 tuyen mau du canh co huong", not thieu, f"{thieu[:5]}")

    # --- 10: Length_m khai bao vs do lai doc lap (WGS-84)
    lech = [(e["Edge_ID"], abs(float(e["Length_m"]) - sum(d_m(c[i], c[i + 1]) for i in range(len(c) - 1))))
            for e, c in E if len(c) >= 2 and e.get("Length_m")]
    xau2 = [(i, round(d, 2)) for i, d in lech if d > 5.0]
    kiem("10 Length_m sai so <= 5 m", not xau2, f"{xau2[:5]}")

    # --- 11: moi nut dinh tuyen nam tren mat duong cua surface_graph. Day la
    #         phep doi soat chi muc giua hai ban KML (v1 sinh surface_graph, v2
    #         sinh mang dinh tuyen), KHONG phai de thay the hinh hoc canh 09b.
    sg_path = os.path.join(NORM, "surface_graph.json")
    if os.path.exists(sg_path):
        with open(sg_path, encoding="utf-8") as f:
            sg = json.load(f)
        gn = sg["nodes"]
        segs = [(gn[e["a"]], gn[e["b"]]) for e in sg["edges"]]
        xa = []
        for n, (_e, c) in N.items():
            if min(seg_d(c, a, b) for a, b in segs) > 2.5:
                xa.append(n)
        kiem("11 nut nam tren surface_graph (<=2,5 m)", not xa, f"xa: {xa[:6]}")
    else:
        kiem("11 nut nam tren surface_graph (<=2,5 m)", False, "thieu surface_graph.json")

    # --- 12: canh 2 dinh deu duoc danh dau hai_dinh
    hai_dinh = {e["Edge_ID"] for e, c in E if len(c) <= 2}
    danh_dau = {e["id"] for e in net["edges"] if e["hai_dinh"]}
    kiem("12 canh 2 dinh danh dau du", hai_dinh == danh_dau,
         f"KML={len(hai_dinh)} file={len(danh_dau)}")

    # --- 13: token tuyen bai do chi la Node_ID | macro | STAND_<chinh no>
    macro = set(net["macros"]) - {"STAND_<id>"}
    la2 = []
    for sid, (e, _c) in ST.items():
        for k in ("Route_23R_ARR_NoCross", "Route_23R_ARR_TX08", "Route_23L_DEP"):
            for t in [x.strip() for x in e.get(k, "").split(",") if x.strip()]:
                m = re.match(r"^STAND_(.+)$", t)
                if m:
                    if m.group(1) != sid:
                        la2.append(f"{sid}/{k}:{t}")
                elif t not in N and t not in macro:
                    la2.append(f"{sid}/{k}:{t}")
    kiem("13 token tuyen bai do hop le", not la2, f"{la2[:5]}")

    # --- 14: Entry/Exit node co that (chap nhan bieu thuc dieu kien 'A_OR_B',
    #         nhung tung ve VAN phai giai duoc ve mot Node_ID that)
    def giai(tok):
        if tok in N:
            return [tok]
        ra = []
        for p in str(tok or "").split("_OR_"):
            p = p.strip()
            ung = [n for n in N if p == n or p.startswith(n + "_")]
            if not ung:
                return None
            ra.append(max(ung, key=len))
        return ra or None

    xau3 = [f"{s}:{e.get('Entry_Node_ID')}/{e.get('Exit_Node_ID')}"
            for s, (e, _c) in ST.items()
            if giai(e.get("Entry_Node_ID")) is None or giai(e.get("Exit_Node_ID")) is None]
    kiem("14 Entry/Exit node giai duoc", not xau3, f"{xau3[:5]}")

    # --- 14b: bai do co bieu thuc dieu kien phai duoc danh dau can_xac_nhan
    dk = sorted(s for s, (e, _c) in ST.items()
                if "_OR_" in str(e.get("Exit_Node_ID", "")) or "_OR_" in str(e.get("Entry_Node_ID", "")))
    kiem("14b bai do dieu kien = can_xac_nhan",
         dk == net["kiem_tra"]["bai_do_can_xac_nhan"],
         f"KML={dk} file={net['kiem_tra']['bai_do_can_xac_nhan']}")

    # --- 15: nut mo coi dung bang 5 nut thuoc CHC khac (ngoai cau hinh dang xet)
    dung = {e["From_Node"] for e, _c in E} | {e["To_Node"] for e, _c in E}
    mo_coi = sorted(set(N) - dung)
    kiem("15 nut mo coi dung 5 (CHC 05R/23L)",
         mo_coi == ["N_A1_05R_CROSS", "N_A2_23L_CROSS", "N_A4_23R", "N_THR05L", "N_THR23L"],
         f"{mo_coi}")

    # --- 16: tu vung khoa xung dot khop file
    lock = sorted({e["Conflict_Lock_ID"] for e, _c in E if e["Conflict_Lock_ID"] not in ("", "NONE")})
    kiem("16 khoa xung dot khop", lock == net["kiem_tra"]["khoa_xung_dot"], f"{lock}")

    # --- 17: moi bai do co >=1 tuyen mau TAXI_IN_23R
    def mr(spec):
        out = set()
        for p in str(spec or "").split(","):
            p = p.strip()
            m = re.match(r"^(\d+)([A-Z]?)\s*-\s*(\d+)([A-Z]?)$", p)
            if m and m.group(2) == m.group(4):
                out |= {f"{i}{m.group(2)}" for i in range(int(m.group(1)), int(m.group(3)) + 1)}
            elif p:
                out.add(p)
        return out
    thieu_in = []
    for sid, (e, _c) in ST.items():
        ma = e["Max_ICAO_Code"]
        co = [r for r in R if r["Operation"] == "TAXI_IN_23R" and sid in mr(r["Applicable_Stands"])
              and (not r["Applicable_Codes"] or ma in [x.strip() for x in r["Applicable_Codes"].split(",")])]
        if not co:
            thieu_in.append(sid)
    kiem("17 moi bai do co tuyen mau TAXI_IN_23R", not thieu_in, f"{thieu_in}")

    # --- 18: dung 2 bai do thieu TAXI_OUT_23L (Stand 1 DT1, Stand 15 Code F)
    thieu_out = []
    for sid, (e, _c) in ST.items():
        ma = e["Max_ICAO_Code"]
        co = [r for r in R if r["Operation"] == "TAXI_OUT_23L" and sid in mr(r["Applicable_Stands"])
              and (not r["Applicable_Codes"] or ma in [x.strip() for x in r["Applicable_Codes"].split(",")])]
        if not co:
            thieu_out.append(sid)
    kiem("18 chi 1 va 15 thieu TAXI_OUT_23L", sorted(thieu_out) == ["1", "15"], f"{sorted(thieu_out)}")

    # --- 19: GeoJSON hien thi dung so luong
    try:
        with open(os.path.join(NORM, "routing_nodes.geojson"), encoding="utf-8") as f:
            gn2 = json.load(f)
        with open(os.path.join(NORM, "routing_edges.geojson"), encoding="utf-8") as f:
            ge2 = json.load(f)
        kiem("19 geojson nut/canh du", len(gn2["features"]) == 68 and len(ge2["features"]) == 78,
             f"nut={len(gn2['features'])} canh={len(ge2['features'])}")
    except OSError as ex:
        kiem("19 geojson nut/canh du", False, str(ex))

    # --- 20: khong bai do nao thieu nut vao/ra hoac che do day lui
    thieu_pb = [s for s, (e, _c) in ST.items() if not e.get("Pushback_Mode")]
    kiem("20 bai do co che do day lui", not thieu_pb, f"{thieu_pb}")

    dat = sum(1 for _n, ok, _d in KQ if ok)
    print(f"KIEM CHUNG DOC LAP mang dinh tuyen VVLT: {dat}/{len(KQ)} DAT\n")
    for n, ok, d in KQ:
        print(f"  [{'DAT ' if ok else 'TRUOT'}] {n}" + (f"   -- {d}" if d and not ok else ""))
    if dat != len(KQ):
        sys.exit(1)


if __name__ == "__main__":
    main()
