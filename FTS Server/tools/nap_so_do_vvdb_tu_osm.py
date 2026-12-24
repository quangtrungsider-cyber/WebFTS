"""Dung so do mat dat VVDB (Dien Bien) tu OpenStreetMap.

VI SAO DUNG OSM
Du an KHONG co so do mat dat cho VVDB — chi 5 san co (VVBM, VVDN, VVLT, VVNB,
VVTS). Da tra ca hai nguon chinh thuc va deu khong co:
  - `VVDB.kmz` (Ban ATCLAN, Danh gia SDVT): 1.153 ten, TOAN phuong thuc bay,
    khong co duong lan / san do / nha ga nao.
  - `VV-AD-2.VVDB-en.pdf`: khong trich duoc chu (may thieu poppler-utils, PDF
    dung phong nhung).

CANH BAO BAN QUYEN VA DO TIN CAY
OSM la du lieu CONG DONG (ODbL), KHONG phai so lieu cong bo cua AIP. Dung cho
HINH HOC MO PHONG thi duoc, nhung:
  - Moi doi tuong deu gan `can_xac_nhan: true` va `nguon: OSM`.
  - KHONG dung cho muc dich khai thac.
  - Khi don vi thiet ke cung cap KML so do mat dat that thi THAY THE.

KIEM CHUNG CHEO (da lam, khong suy doan):
  Duong CHC 17/35 trong OSM: dau bac (21.406618, 102.999376) -> dau nam
  (21.385527, 103.004835), dai 2.411 m — khop 2.400 m cong bo.
  Dau NAM trung khit voi diem ket thuc chang tiep can chot `1050-RWY35` cua
  `PBN RNP APCH 35` trong KMZ chinh thuc (21.38550, 103.00483) — lech 3 m.
  Hai nguon DOC LAP cho cung mot toa do.
  => THR 35 = dau NAM ; THR 17 = dau BAC.
  (Truoc day da dat sai nguong HAI LAN: mot lan lay diem quy chieu san bay
  — lech 3,2 km; mot lan lay toa do xuat hien nhieu nhat — hoa ra la diem
  `DB881` cua SID.)

Chay: .venv/Scripts/python.exe "FTS Server/tools/nap_so_do_vvdb_tu_osm.py"
"""
from __future__ import annotations

import json
import math
import os
import sys
import urllib.parse
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                    "..", ".."))
RA_DIR = os.path.join(REPO, "FTS Server", "data", "aerodrome_layout", "datasets",
                      "vietnam_kml_layout", "normalized", "airports", "VVDB")
HOP = "21.33,102.97,21.42,103.03"
API = "https://overpass-api.de/api/interpreter"
NGUON = ("OpenStreetMap (ODbL) qua Overpass API — DU LIEU CONG DONG, "
         "KHONG phai so lieu cong bo AIP. Chi dung cho hinh hoc mo phong.")


def tai():
    q = (f'[out:json][timeout:90];'
         f'(way["aeroway"]({HOP});way["building"="terminal"]({HOP}););'
         f'out geom;')
    req = urllib.request.Request(
        API, data=urllib.parse.urlencode({"data": q}).encode(),
        headers={"User-Agent": "WebFTS-VATM/1.0 (mo phong fast-time)"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)


def m(a, b):
    dy = (b[0] - a[0]) * 111132.0
    dx = (b[1] - a[1]) * 111320.0 * math.cos(math.radians(a[0]))
    return math.hypot(dx, dy)


def fc(feats):
    return {"type": "FeatureCollection", "nguon": NGUON,
            "can_xac_nhan": True, "features": feats}


def main():
    d = tai()
    els = d["elements"]
    print(f"Tai ve {len(els)} doi tuong tu OSM")

    chc, lan, san_do, nha_ga, dung = [], [], [], [], []
    for e in els:
        t = e.get("tags", {})
        g = e.get("geometry") or []
        if len(g) < 2:
            continue
        co = [[p["lon"], p["lat"]] for p in g]
        kieu = t.get("aeroway") or t.get("building")
        chung = {"osm_id": e["id"], "nguon": NGUON, "can_xac_nhan": True}
        if kieu == "runway":
            chc.append({"type": "Feature", "geometry": {
                "type": "LineString", "coordinates": co},
                "properties": {**chung, "ref": t.get("ref"),
                               "dai_m": round(sum(
                                   m((g[i]["lat"], g[i]["lon"]),
                                     (g[i+1]["lat"], g[i+1]["lon"]))
                                   for i in range(len(g)-1)), 1)}})
        elif kieu in ("taxiway", "taxilane"):
            lan.append({"type": "Feature", "geometry": {
                "type": "LineString", "coordinates": co},
                "properties": {**chung, "loai": kieu, "ten": t.get("ref") or t.get("name")}})
        elif kieu == "apron":
            san_do.append({"type": "Feature", "geometry": {
                "type": "Polygon", "coordinates": [co]},
                "properties": {**chung, "loai": "apron"}})
        elif kieu == "terminal":
            nha_ga.append({"type": "Feature", "geometry": {
                "type": "Polygon", "coordinates": [co]},
                "properties": {**chung, "ten": t.get("name"), "loai": "terminal"}})
        elif kieu == "stopway":
            dung.append({"type": "Feature", "geometry": {
                "type": "LineString", "coordinates": co},
                "properties": {**chung, "loai": "stopway"}})

    if not chc:
        print("[LOI] khong tim thay duong CHC"); sys.exit(1)

    # Nguong: dau BAC = THR 17 (huong 170, ha ve nam) ;
    #         dau NAM = THR 35 (huong 350, ha ve bac).
    co = chc[0]["geometry"]["coordinates"]
    bac, nam = (co[0], co[-1]) if co[0][1] > co[-1][1] else (co[-1], co[0])
    nguong = [
        {"type": "Feature",
         "geometry": {"type": "Point", "coordinates": bac},
         "properties": {"ten": "THR 17", "huong_do": 170, "nguon": NGUON,
                        "can_xac_nhan": True}},
        {"type": "Feature",
         "geometry": {"type": "Point", "coordinates": nam},
         "properties": {"ten": "THR 35", "huong_do": 350, "nguon": NGUON,
                        "can_xac_nhan": True,
                        "kiem_chung_cheo":
                            "Trung khit diem ket thuc chang `1050-RWY35` cua "
                            "PBN RNP APCH 35 trong KMZ chinh thuc "
                            "(21.38550, 103.00483) — lech 3 m."}},
    ]

    os.makedirs(RA_DIR, exist_ok=True)
    ghi = {
        "runway_centerlines.geojson": fc(chc),
        "taxiway_centerlines.geojson": fc(lan),
        "pavements.geojson": fc(san_do + nha_ga),
        "runway_thresholds.geojson": fc(nguong),
        "stopways.geojson": fc(dung),
    }
    for ten, noi_dung in ghi.items():
        p = os.path.join(RA_DIR, ten)
        json.dump(noi_dung, open(p, "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        print(f"   {ten:34s} {len(noi_dung['features']):3d} doi tuong")

    dai = chc[0]["properties"]["dai_m"]
    print(f"\nDuong CHC 17/35: dai {dai:.0f} m (cong bo 2.400 m)")
    print(f"   THR 17 (dau bac): {bac[1]:.6f}, {bac[0]:.6f}")
    print(f"   THR 35 (dau nam): {nam[1]:.6f}, {nam[0]:.6f}")
    d35 = m((nam[1], nam[0]), (21.38550, 103.00483))
    print(f"   THR 35 lech so voi chang `1050-RWY35` cua KMZ: {d35:.1f} m")
    print(f"\nDa ghi vao {RA_DIR}")
    print("LUU Y: toan bo gan can_xac_nhan — du lieu cong dong, khong phai AIP.")


if __name__ == "__main__":
    main()
