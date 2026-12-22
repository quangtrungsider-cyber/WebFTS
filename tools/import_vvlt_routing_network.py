"""Nhap mang dinh tuyen lan mat dat VVLT tu KML v2 (thu muc 09a-09d + 04b).

Nguon: LongThanh_VVLT_FTS_Routing_v2.kml
  09a_Routing_Nodes                      68 Point   -- nut dinh tuyen co dinh danh
  09b_Routing_Edges                      78 Line    -- canh CO HUONG + thuoc tinh khai thac
  09c_Standard_Routes_23R_ARR_23L_DEP    18 Line    -- tuyen mau da khai trien day du
  09d_FTS_Ground_Rules                    1 Point   -- tom tat tham so quy tac
  04b_Aircraft_Stands_FTS                28 Point   -- bai do + tuyen rieng tung bai

Bo sung lop NGU NGHIA cho `surface_graph.json` (do import_vvlt_kml_layout.py sinh
tu KML v1): surface_graph chi co hinh hoc (toa do/width/type), KHONG co huong,
gioi han toc do, khoa xung dot hay vai tro dong chay. Hai lop khop nhau: ca 68
nut 09a deu nam trong 1,0 m so voi canh cua surface_graph (do o buoc kiem chung).

HINH HOC: 64/78 canh 09b chi co 2 dinh, nhung DO LAI thi 68/78 canh THANG THAT
(`Length_m` trung khoang cach duong thang, lech <= 3 m) nen 2 dinh la hinh hoc
DUNG. 10 canh cong that thi 9 da co san nhieu dinh (RET exit 40, End-Around 15,
TXL 3-6). Xem tools/audit_vvlt_routing_geometry.py (doi chieu 50 canh voi cung
tim duong 03a-03d: 0 canh lech). Canh 2 dinh duoc danh dau `hai_dinh: true` chi
de thong ke, KHONG phai de thay the hinh hoc.

Rui ro lan tat (muc A.1) nam o GOC CHUYEN giua hai canh lien tiep, giai bang buoc
bo cung (muc A.3) -- khong phai bang cach ve lai hinh hoc canh.

Sinh ra trong normalized/airports/VVLT (THEM MOI, khong ghi de file cua
import_vvlt_kml_layout.py):
  routing_network.json            -- nut/canh/tuyen mau/bai do/quy tac + bao cao kiem tra
  routing_nodes.geojson           -- hien thi nut
  routing_edges.geojson           -- hien thi canh (hinh hoc so do 09b)
  routing_standard_routes.geojson -- hien thi 18 tuyen mau

Giu nguyen toan bo ExtendedData goc trong `tho` (khong doi ten khoa, khong suy
dien). Chay lai nhieu lan cho cung ket qua. Mac dinh chay thu, them --apply de ghi.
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
KML_NS = "{http://www.opengis.net/kml/2.2}"

LAT0, LON0 = 10.7844444, 107.0411111
M_LAT = 111132.92 - 559.82 * math.cos(2 * math.radians(LAT0))
M_LON = 111412.84 * math.cos(math.radians(LAT0)) - 93.5 * math.cos(3 * math.radians(LAT0))

F_NODES = "09a_Routing_Nodes"
F_EDGES = "09b_Routing_Edges"
F_ROUTES = "09c_Standard_Routes_23R_ARR_23L_DEP"
F_RULES = "09d_FTS_Ground_Rules"
F_STANDS = "04b_Aircraft_Stands_FTS"

# Macro xuat hien trong chuoi nut cua tung bai do (KHONG phai Node_ID).
#   TWY_A      -- di doc TWY A giua hai nut kep hai dau
#   TX08_CROSS -- cat ngang CHC 05R/23L theo thu tuc TX08
#   STAND_<id> -- chinh diem do (nam o 04b, khong co trong 09a)
MACRO_TWY_A = "TWY_A"
MACRO_TX08 = "TX08_CROSS"
RE_STAND_TOKEN = re.compile(r"^STAND_(.+)$")

MACRO_MO_TA = {
    MACRO_TWY_A: "di doc TWY A giua hai nut kep hai dau",
    MACRO_TX08: "cat ngang CHC 05R/23L theo thu tuc TX08",
}

ROUTE_FIELDS = ("Route_23R_ARR_NoCross", "Route_23R_ARR_TX08", "Route_23L_DEP")

# KHONG tu dong noi khoang trong trong tuyen tung bai do. Tuyen o 04b la chuoi
# DIEM MOC (via-point) rut gon, khong phai chuoi nut lien tuc: nhieu cap nut lien
# tiep khong co canh truc tiep. Da thu lap khoang trong bang duong ngan nhat va
# KET QUA SAI VE KHAI THAC:
#   N_RET1_RWY -> N_A_W_END  lap thanh  N_RET1_RWY,N_RET2_RWY,...  (tau ha canh
#       chay tiep tren duong CHC qua loi ra RET-1 cua no)
#   N_A_W_END  -> N_B_B11    lap thanh  ...,N_A1_HOLD_N,N_B12_HOLD,...  (cat ngang
#       duong CHC o A1 thay vi vong tranh West End-Around)
# Duong ngan nhat ve hinh hoc khong bang dung ve khai thac. Hanh lang dung nam o
# 18 tuyen mau 09c (da kiem: 0 cap thieu canh). Viec ghep hanh lang 09c voi doan
# duoi san do cua 04b thuoc LOP DINH TUYEN, khong phai lop nhap lieu nay.


def S(tag):
    return tag.split("}")[-1]


def kname(el):
    n = next((c for c in el if S(c.tag) == "name"), None)
    return (n.text or "").strip() if n is not None else ""


def kdesc(el):
    d = next((c for c in el if S(c.tag) == "description"), None)
    return (d.text or "").strip() if d is not None else ""


def edata(pm):
    """ExtendedData -> dict, giu nguyen ten khoa goc."""
    out = {}
    for d in pm.iter():
        if S(d.tag) == "Data":
            v = d.find(KML_NS + "value")
            out[d.get("name")] = (v.text or "").strip() if v is not None else ""
    return out


def coords_of(pm):
    """[[lon,lat],...] cua hinh hoc dau tien trong placemark."""
    co = pm.find(".//" + KML_NS + "coordinates")
    if co is None or not co.text:
        return []
    pts = []
    for tok in co.text.split():
        p = tok.split(",")
        if len(p) >= 2:
            pts.append([round(float(p[0]), 8), round(float(p[1]), 8)])
    return pts


def find_folder(doc, name):
    for f in doc.iter():
        if S(f.tag) == "Folder" and kname(f) == name:
            return f
    return None


def placemarks(doc, folder_name):
    f = find_folder(doc, folder_name)
    if f is None:
        raise SystemExit(f"[LOI] Khong thay thu muc '{folder_name}' trong KML")
    return [pm for pm in f if S(pm.tag) == "Placemark"]


def dist_m(p, q):
    return math.hypot((q[0] - p[0]) * M_LON, (q[1] - p[1]) * M_LAT)


def polyline_len_m(pts):
    return sum(dist_m(pts[i], pts[i + 1]) for i in range(len(pts) - 1))


def so(v, mac_dinh=None):
    """Chuoi -> so thuc; tra mac_dinh neu rong/khong hop le (khong tu bia)."""
    try:
        return float(v)
    except (TypeError, ValueError):
        return mac_dinh


# ------------------------------------------------------------------ parse
def parse_nodes(doc):
    nodes = {}
    for pm in placemarks(doc, F_NODES):
        ed = edata(pm)
        nid = ed.get("Node_ID")
        pts = coords_of(pm)
        if not nid or not pts:
            raise SystemExit(f"[LOI] Nut thieu Node_ID hoac toa do: {kname(pm)}")
        if nid in nodes:
            raise SystemExit(f"[LOI] Node_ID trung: {nid}")
        nodes[nid] = {
            "id": nid,
            "nhan": ed.get("Node_Label"),
            "loai": ed.get("Node_Type"),
            "twy_ref": ed.get("TWY_Ref"),
            "gioi_han_kt": so(ed.get("Speed_Limit_kt")),
            "ma_icao_max": ed.get("Max_ICAO_Code"),
            "stop_bar": ed.get("Stop_Bar") == "YES",
            "lon": pts[0][0],
            "lat": pts[0][1],
            "tho": ed,
        }
    return nodes


def parse_edges(doc, nodes):
    edges = []
    seen = set()
    for pm in placemarks(doc, F_EDGES):
        ed = edata(pm)
        eid = ed.get("Edge_ID")
        a, b = ed.get("From_Node"), ed.get("To_Node")
        if not eid or not a or not b:
            raise SystemExit(f"[LOI] Canh thieu Edge_ID/From_Node/To_Node: {kname(pm)}")
        if eid in seen:
            raise SystemExit(f"[LOI] Edge_ID trung: {eid}")
        seen.add(eid)
        if a not in nodes or b not in nodes:
            raise SystemExit(f"[LOI] Canh {eid} tro toi nut la: {a} -> {b}")
        pts = coords_of(pm)
        edges.append({
            "id": eid,
            "tu": a,
            "den": b,
            "twy": ed.get("TWY_Name"),
            "huong": ed.get("Direction"),
            "vai_tro": ed.get("Flow_Role"),
            "gioi_han_kt": so(ed.get("Speed_Limit_kt")),
            "ma_icao_max": ed.get("Max_ICAO_Code"),
            "can_huan_lenh": ed.get("Requires_TWR_Clearance") == "YES",
            "thu_tuc_cat_ngang": ed.get("Crossing_Procedure"),
            "khoa_xung_dot": (None if ed.get("Conflict_Lock_ID") in (None, "", "NONE")
                              else ed.get("Conflict_Lock_ID")),
            "dai_m_khai_bao": so(ed.get("Length_m")),
            "coords_so_do": pts,
            # 2 dinh: phan lon la THANG THAT (xem audit_vvlt_routing_geometry.py),
            # giu lai chi de thong ke chu khong phai dau hieu thieu hinh hoc.
            "hai_dinh": len(pts) <= 2,
            "tho": ed,
        })
    return edges


def parse_standard_routes(doc):
    out = []
    for pm in placemarks(doc, F_ROUTES):
        ed = edata(pm)
        out.append({
            "id": ed.get("Route_ID"),
            "cau_hinh": ed.get("Config"),
            "thao_tac": ed.get("Operation"),
            "che_do_cat_ngang": ed.get("Crossing_Mode"),
            "uu_tien": ed.get("Priority"),
            "bai_do_ap_dung": ed.get("Applicable_Stands"),
            "ma_icao_ap_dung": [c.strip() for c in str(ed.get("Applicable_Codes", "")).split(",") if c.strip()],
            "chuoi_nut": [t.strip() for t in str(ed.get("Node_Sequence", "")).split(",") if t.strip()],
            "chuoi_twy": ed.get("TWY_Sequence"),
            "dai_m_khai_bao": so(ed.get("Taxi_Length_m")),
            "thoi_gian_uoc_s": so(ed.get("Est_Taxi_Time_sec")),
            "coords_so_do": coords_of(pm),
            "tho": ed,
        })
    return out


def parse_stands(doc):
    out = {}
    for pm in placemarks(doc, F_STANDS):
        ed = edata(pm)
        sid = ed.get("Stand_ID")
        pts = coords_of(pm)
        if not sid or not pts:
            raise SystemExit(f"[LOI] Bai do thieu Stand_ID hoac toa do: {kname(pm)}")
        khoa = [k.strip() for k in str(ed.get("Mutex_Lock_Group", "")).split(",")
                if k.strip() and k.strip() != "NONE"]
        out[sid] = {
            "id": sid,
            "ma_icao_max": ed.get("Max_ICAO_Code"),
            "san_do": ed.get("Apron"),
            "cao_do_m": so(ed.get("Elevation_m")),
            "pcr": ed.get("PCR"),
            "vdgs": ed.get("VDGS"),
            "vet_lan_vao": ed.get("Taxilane_In"),
            "vet_lan_ra": ed.get("Taxilane_Out"),
            "day_lui_che_do": ed.get("Pushback_Mode"),
            "day_lui_huong_mui": ed.get("Pushback_Nose_Dir"),
            "day_lui_thoi_gian_s": so(ed.get("Pushback_Duration_sec")),
            "nut_vao": ed.get("Entry_Node_ID"),
            "nut_ra": ed.get("Exit_Node_ID"),
            "khoa_mutex": khoa,
            "lon": pts[0][0],
            "lat": pts[0][1],
            "tuyen_tho": {k: [t.strip() for t in str(ed.get(k, "")).split(",") if t.strip()]
                          for k in ROUTE_FIELDS},
            "tho": ed,
        }
    return out


def parse_rules(doc):
    pms = placemarks(doc, F_RULES)
    pm = pms[0]
    ed = edata(pm)
    return {
        "nguon_kml": kname(pm),
        "ghi_chu": kdesc(pm),
        # File dac ta day du VVLT_FTS_Ground_Routing_Rules_v2.json KHONG co trong
        # kho lan thu muc nguon; day la ban tom tat nhung gia tri cong bo trong KML.
        "file_dac_ta_day_du": ed.get("Companion_JSON_File"),
        "co_file_dac_ta": False,
        "tho": ed,
    }


# ------------------------------------------------------------------ do thi
def build_adj(edges):
    """Ke co huong theo Direction: ONE_WAY chi tu->den, BI_DIR ca hai chieu."""
    adj = collections.defaultdict(list)
    for e in edges:
        w = e["dai_m_khai_bao"] or polyline_len_m(e["coords_so_do"]) or 1.0
        adj[e["tu"]].append((e["den"], w, e))
        if e["huong"] == "BI_DIR":
            adj[e["den"]].append((e["tu"], w, e))
    return adj


def tach_nut_dieu_kien(token, nodes):
    """Tach truong tham chieu nut co the chua BIEU THUC DIEU KIEN.

    Bai 15 ghi Exit_Node_ID = 'N_TXL_D25_S_CODEF_OR_N_TXL_D24_S_MAXE' -- hai
    Node_ID that noi bang '_OR_', moi cai kem hau to dieu kien. Khong tra ve ten
    nut bia: chi nhan phan nao la tien to DAI NHAT trung mot Node_ID co that.

    Tra ([{nut, dieu_kien_tho}], loi). Dieu kien chi giu nguyen van; y nghia
    ('CODEF' = Code F, 'MAXE' = toi da Code E) duoc doi chieu o Taxilane_Out nen
    danh dau can_xac_nhan o noi su dung, khong suy dien tai day.
    """
    if token in nodes:
        return [{"nut": token, "dieu_kien_tho": None}], None
    phan = []
    for p in str(token or "").split("_OR_"):
        p = p.strip()
        if not p:
            continue
        ung = [n for n in nodes if p == n or p.startswith(n + "_")]
        if not ung:
            return None, f"'{p}' khong khop Node_ID nao"
        nut = max(ung, key=len)
        phan.append({"nut": nut, "dieu_kien_tho": p[len(nut) + 1:] or None})
    return (phan, None) if phan else (None, f"'{token}' rong")


def mo_rong_bai_do(spec):
    """'1-16, 130-136' / '1H-4H' / '1E' -> tap Stand_ID. Chi mo rong khi hai dau
    cung hau to chu (1H-4H) hoac deu la so (1-16); nguoc lai giu nguyen chuoi."""
    out = set()
    for phan in str(spec or "").split(","):
        p = phan.strip()
        if not p:
            continue
        m = re.match(r"^(\d+)([A-Z]?)\s*-\s*(\d+)([A-Z]?)$", p)
        if m and m.group(2) == m.group(4):
            a, b, hau = int(m.group(1)), int(m.group(3)), m.group(2)
            if a <= b:
                out |= {f"{i}{hau}" for i in range(a, b + 1)}
                continue
        out.add(p)
    return out


def giai_nut_bai_do(stands, nodes):
    """Giai Entry/Exit_Node_ID (co the la bieu thuc dieu kien) thanh nut co that."""
    loi = []
    for sid, st in stands.items():
        for khoa, dich in (("nut_vao", "nut_vao_giai"), ("nut_ra", "nut_ra_giai")):
            phan, err = tach_nut_dieu_kien(st[khoa], nodes)
            if err:
                loi.append(f"{sid}/{khoa}: {err}")
                st[dich] = None
                continue
            st[dich] = phan
            if len(phan) > 1 or phan[0]["dieu_kien_tho"]:
                # Y nghia hau to doi chieu tu Taxilane_Out/Pushback_Mode cua chinh
                # bai do, khong co trong dac ta KML -> de nguoi duyet xac nhan.
                st["can_xac_nhan"] = True
                st["ly_do_can_xac_nhan"] = (
                    f"{khoa} = '{st[khoa]}' la bieu thuc dieu kien; y nghia hau to "
                    f"doi chieu Taxilane_Out='{st['vet_lan_ra']}', "
                    f"Pushback_Mode='{st['day_lui_che_do']}'")
    return loi


def phan_tich_tuyen(stands, nodes, adj):
    """Phan loai tung cap nut lien tiep trong tuyen 04b -- KHONG tu lap khoang trong.

    Moi cap roi vao mot trong: canh truc tiep | can lap (khong co canh) | macro |
    diem do. Ghi lai de lop dinh tuyen biet cho nao phai ghep hanh lang 09c.
    """
    tong = collections.Counter()
    for st in stands.values():
        st["tuyen"] = {}
        for field, toks in st["tuyen_tho"].items():
            la = [t for t in toks if t not in nodes and not RE_STAND_TOKEN.match(t)
                  and t not in MACRO_MO_TA]
            canh, can_lap = [], []
            for a, b in zip(toks, toks[1:], strict=False):
                if a not in nodes or b not in nodes:
                    continue
                if any(v == b for v, _w, _e in adj.get(a, ())):
                    canh.append([a, b])
                else:
                    can_lap.append([a, b])
            st["tuyen"][field] = {
                "diem_moc": toks,
                "macro": [t for t in toks if t in MACRO_MO_TA],
                "cap_co_canh": canh,
                "cap_can_lap": can_lap,
                "token_la": la,
                "lien_tuc": not can_lap and not la,
            }
            tong["cap_co_canh"] += len(canh)
            tong["cap_can_lap"] += len(can_lap)
            tong["token_la"] += len(la)
            tong["tuyen_lien_tuc"] += 1 if st["tuyen"][field]["lien_tuc"] else 0
    return tong


def khop_tuyen_mau(stands, routes):
    """Gan moi bai do voi cac tuyen mau 09c ap dung (theo Applicable_Stands +
    Applicable_Codes). Day la hanh lang CHUAN de lop dinh tuyen ghep tuyen."""
    thieu = []
    for sid, st in stands.items():
        ma = st["ma_icao_max"]
        khop = collections.defaultdict(list)
        for r in routes:
            if sid not in mo_rong_bai_do(r["bai_do_ap_dung"]):
                continue
            if r["ma_icao_ap_dung"] and ma not in r["ma_icao_ap_dung"]:
                continue
            khop[r["thao_tac"]].append(r["id"])
        st["tuyen_mau_ap_dung"] = dict(khop)
        for thao_tac in ("TAXI_IN_23R", "TAXI_OUT_23L"):
            if not khop.get(thao_tac):
                thieu.append(f"{sid} (Code {ma}): khong co tuyen mau {thao_tac}")
    return thieu


def kiem_tra(nodes, edges, routes, stands, adj):
    """Kiem chung noi bo: tham chieu, lien thong, hinh hoc, tu vung khoa."""
    bc = {}
    dung = {e["tu"] for e in edges} | {e["den"] for e in edges}
    bc["nut_khong_canh_nao_dung"] = sorted(set(nodes) - dung)

    def pairs_ok(seq, nhan):
        xau = []
        for a, b in zip(seq, seq[1:], strict=False):
            if a not in nodes or b not in nodes:
                continue
            if not any(v == b for v, _w, _e in adj.get(a, ())):
                xau.append(f"{nhan}: {a} -> {b} khong co canh co huong")
        return xau

    x = []
    for r in routes:
        x += pairs_ok(r["chuoi_nut"], r["id"])
    bc["tuyen_mau_thieu_canh"] = x

    bc["canh_hai_dinh"] = sum(1 for e in edges if e["hai_dinh"])
    lech = [(e["id"], round(abs((e["dai_m_khai_bao"] or 0)
                                - polyline_len_m(e["coords_so_do"])), 2))
            for e in edges if e["dai_m_khai_bao"]]
    bc["lech_dai_khai_bao_max_m"] = max((d for _i, d in lech), default=0.0)
    bc["khoa_xung_dot"] = sorted({e["khoa_xung_dot"] for e in edges if e["khoa_xung_dot"]})
    bc["khoa_mutex_bai_do"] = sorted({k for st in stands.values() for k in st["khoa_mutex"]})
    bc["nut_thieu_gioi_han_toc_do"] = sorted(n for n, v in nodes.items() if v["gioi_han_kt"] is None)
    bc["bai_do_thieu_nut_vao_ra"] = sorted(
        s for s, v in stands.items() if not v["nut_vao"] or not v["nut_ra"])
    return bc


# ------------------------------------------------------------------ geojson
def fc(features):
    return {"type": "FeatureCollection", "features": features}


def to_geojson(nodes, edges, routes):
    gn = [{"type": "Feature",
           "properties": {"id": v["id"], "name": v["id"], "nhan": v["nhan"], "loai": v["loai"],
                          "twy_ref": v["twy_ref"], "gioi_han_kt": v["gioi_han_kt"],
                          "ma_icao_max": v["ma_icao_max"], "stop_bar": v["stop_bar"],
                          "type": "routing_node"},
           "geometry": {"type": "Point", "coordinates": [v["lon"], v["lat"]]}}
          for v in nodes.values()]
    ge = [{"type": "Feature",
           "properties": {"id": e["id"], "name": e["id"], "twy": e["twy"], "huong": e["huong"],
                          "vai_tro": e["vai_tro"], "gioi_han_kt": e["gioi_han_kt"],
                          "ma_icao_max": e["ma_icao_max"], "khoa_xung_dot": e["khoa_xung_dot"],
                          "hai_dinh": e["hai_dinh"], "type": "routing_edge"},
           "geometry": {"type": "LineString", "coordinates": e["coords_so_do"]}}
          for e in edges if len(e["coords_so_do"]) >= 2]
    gr = [{"type": "Feature",
           "properties": {"id": r["id"], "name": r["id"], "thao_tac": r["thao_tac"],
                          "che_do_cat_ngang": r["che_do_cat_ngang"], "uu_tien": r["uu_tien"],
                          "bai_do_ap_dung": r["bai_do_ap_dung"], "type": "standard_route"},
           "geometry": {"type": "LineString", "coordinates": r["coords_so_do"]}}
          for r in routes if len(r["coords_so_do"]) >= 2]
    return fc(gn), fc(ge), fc(gr)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("kml")
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    root = ET.parse(args.kml).getroot()
    doc = root[0] if S(root[0].tag) == "Document" else root

    nodes = parse_nodes(doc)
    edges = parse_edges(doc, nodes)
    routes = parse_standard_routes(doc)
    stands = parse_stands(doc)
    rules = parse_rules(doc)
    adj = build_adj(edges)

    loi_nut = giai_nut_bai_do(stands, nodes)
    tong = phan_tich_tuyen(stands, nodes, adj)
    thieu_mau = khop_tuyen_mau(stands, routes)
    bc = kiem_tra(nodes, edges, routes, stands, adj)
    bc["bai_do_thieu_tuyen_mau"] = thieu_mau
    bc["loi_giai_nut_bai_do"] = loi_nut
    bc["bai_do_can_xac_nhan"] = sorted(s for s, v in stands.items() if v.get("can_xac_nhan"))
    bc["thong_ke_tuyen_bai_do"] = dict(tong)

    print(f"  nut dinh tuyen       {len(nodes):4d}")
    print(f"  canh co huong        {len(edges):4d}  (ONE_WAY "
          f"{sum(1 for e in edges if e['huong'] == 'ONE_WAY')}, BI_DIR "
          f"{sum(1 for e in edges if e['huong'] == 'BI_DIR')})")
    print(f"  tuyen mau            {len(routes):4d}")
    print(f"  bai do               {len(stands):4d}")
    print(f"  canh 2 dinh          {bc['canh_hai_dinh']:4d}/{len(edges)}"
          f"  (68/78 la THANG THAT -- xem audit_vvlt_routing_geometry.py)")
    print(f"  lech dai khai bao    {bc['lech_dai_khai_bao_max_m']:.2f} m (max)")
    print(f"  khoa xung dot        {len(bc['khoa_xung_dot'])}: {bc['khoa_xung_dot']}")
    print(f"  khoa mutex bai do    {len(bc['khoa_mutex_bai_do'])}")
    print(f"  nut khong canh nao dung: {bc['nut_khong_canh_nao_dung']}")
    print(f"  tuyen 04b (28 bai x 3): cap co canh {tong['cap_co_canh']}, "
          f"cap CAN LAP {tong['cap_can_lap']}, lien tuc {tong['tuyen_lien_tuc']}/84")
    for k in ("tuyen_mau_thieu_canh", "bai_do_thieu_tuyen_mau", "loi_giai_nut_bai_do",
              "bai_do_can_xac_nhan", "nut_thieu_gioi_han_toc_do", "bai_do_thieu_nut_vao_ra"):
        v = bc[k]
        print(f"  {k:28s} {len(v)}")
        for m in v[:6]:
            print(f"      - {m}")

    net = {
        "nguon": os.path.basename(args.kml),
        "schema_version": rules["tho"].get("Schema_Version"),
        "cau_hinh_hieu_luc": rules["tho"].get("Active_Config"),
        "nodes": nodes,
        "edges": edges,
        "standard_routes": routes,
        "stands": stands,
        "rules_summary": rules,
        "macros": dict(MACRO_MO_TA, **{"STAND_<id>": "diem do o 04b (khong nam trong 09a)"}),
        "kiem_tra": bc,
    }

    if not args.apply:
        print("(chay thu -- them --apply de ghi)")
        return

    norm = os.path.join(DS, "normalized", "airports", "VVLT")
    os.makedirs(norm, exist_ok=True)
    gn, ge, gr = to_geojson(nodes, edges, routes)
    ghi = [("routing_network.json", net),
           ("routing_nodes.geojson", gn),
           ("routing_edges.geojson", ge),
           ("routing_standard_routes.geojson", gr)]
    for fn, data in ghi:
        with open(os.path.join(norm, fn), "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
    print(f"Da ghi {len(ghi)} file vao {os.path.relpath(norm, REPO)}")


if __name__ == "__main__":
    main()
