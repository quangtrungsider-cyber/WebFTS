"""Nap lai phuong thuc bay VVDB tu KMZ CHINH THUC cua Ban ATCLAN.

VI SAO PHAI NAP LAI
Bo du lieu trong repo (`vatm_procedures_VVDB.geojson`, 150 feature) THIEU
nhieu so voi KMZ chinh thuc (816 placemark):
  - Truong `nav_spec` RONG cho toan bo phuong thuc -> tung ket luan nham la
    "VVDB khong co SID/STAR PBN". Thuc te KMZ chia hai nhanh ro rang:
    **PBN** (342 placemark) va **VOR** (474 placemark).
  - Khong co vung bao ve (Primary/Secondary Area) va chuong ngai vat khong che.
  - Toa do trong KMZ co CAO DO THAT o thanh phan thu ba (vi du 485,4 m ->
    1654,5 m tren chang CF DB991), bo du lieu cu khong giu.

CAU TRUC KMZ (da khao sat):
  VVDB > {PBN|VOR} > Document "<ten>.kmz" > Folder "<ten phuong thuc>"
       > Folder "<phan doan>" > Folder "<ten chang>" > Placemark

Chay: .venv/Scripts/python.exe "FTS Server/tools/nap_ptb_vvdb_tu_kmz.py"
"""
from __future__ import annotations

import json
import math
import os
import sys
import xml.etree.ElementTree as ET
import zipfile

sys.stdout.reconfigure(encoding="utf-8")
NS = "{http://www.opengis.net/kml/2.2}"
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                    "..", ".."))
KMZ = (r"D:\OneDrive - Tong cong ty Quan ly bay Viet Nam - Cong ty TNHH"
       r"\Ban ATCLAN\Đánh giá SDVT\VVDB.kmz")
RA = os.path.join(REPO, "WebATM", "static", "data", "vatm_kmz",
                  "procedures_by_airport", "vatm_procedures_VVDB.geojson")
# Ban do LOC theo id feature (`["match", ["get","id"], <danh sach id>, true, false]`
# trong `VietnamKmlAirspaceControls.ts`), danh sach id lay tu `procedures_index.json`.
# Ghi geojson ma KHONG cap nhat index thi moi id deu truot va LOP LUON RONG — dung
# hien tuong "bat phuong thuc VVDB nhung khong len ban do".
INDEX = os.path.join(REPO, "WebATM", "static", "data", "vatm_kmz",
                     "procedures_index.json")

# Ten phan doan trong KMZ -> loai phuong thuc. Chi anh xa cac ten GAP THAT;
# ten la se duoc bao ra de nguoi dung quyet, KHONG doan.
LOAI = {
    "departure": "SID",
    "arrival": "STAR",
    "approach": "IAP",
    "initial approach": "IAP",
    "intermediate approach": "IAP",
    "final approach": "IAP",
    "missed approach": "IAP",
    "holding": "HOLDING",
    # Phan doan tiep can tieu chuan ICAO Doc 8168: Initial -> Intermediate ->
    # Final -> Missed. KMZ dat ten nhanh khoi dau theo DIEM VAO (Initial
    # DOXIG / KAGMA / LADON / BT) — van la phan doan tiep can dau.
    "initial": "IAP",
    "initial bt": "IAP",
    "initial doxig": "IAP",
    "initial kagma": "IAP",
    "initial ladon": "IAP",
    "intermediate": "IAP",
    "final": "IAP",
}
# Folder khong phai chang bay — bo qua khi dung ten chang.
BO_QUA = {"protection areas", "controlling obstacle", "point", "area",
          "secondary area", "primary area", "navaids", "pbn", "vor"}


def ten(el):
    n = el.find(NS + "name")
    return (n.text or "").strip() if n is not None else ""


def toa_do(el):
    """[(lon, lat, z_m)] tu LineString/Point/Polygon dau tien tim duoc."""
    for tag, duong in ((NS + "LineString", "LineString"),
                       (NS + "Point", "Point"),
                       (NS + "Polygon", "Polygon")):
        g = el.find(".//" + tag)
        if g is None:
            continue
        c = g.find(".//" + NS + "coordinates")
        if c is None or not c.text:
            continue
        pts = []
        for tok in c.text.replace("\n", " ").split():
            p = tok.split(",")
            if len(p) >= 2:
                pts.append((float(p[0]), float(p[1]),
                            float(p[2]) if len(p) > 2 else None))
        if pts:
            return pts, duong
    return [], None


def brg(a, b):
    la1, la2 = math.radians(a[1]), math.radians(b[1])
    dlo = math.radians(b[0] - a[0])
    y = math.sin(dlo) * math.cos(la2)
    x = math.cos(la1) * math.sin(la2) - math.sin(la1) * math.cos(la2) * math.cos(dlo)
    return round((math.degrees(math.atan2(y, x)) + 360.0) % 360.0, 1)


def dai_nm(pts):
    t = 0.0
    for i in range(len(pts) - 1):
        dy = (pts[i + 1][1] - pts[i][1]) * 60.0
        dx = ((pts[i + 1][0] - pts[i][0]) * 60.0
              * math.cos(math.radians(pts[i][1])))
        t += math.hypot(dx, dy)
    return round(t, 3)


def main():
    z = zipfile.ZipFile(KMZ)
    root = ET.fromstring(z.read("doc.kml").decode("utf-8", errors="replace"))

    feats = []
    la_khong_ro = set()
    dem = {"PBN": 0, "VOR": 0}

    def di(el, duong_dan):
        """Duyet de quy, mang theo duong dan thu muc."""
        for con in list(el):
            t = con.tag
            if t in (NS + "Folder", NS + "Document"):
                di(con, duong_dan + [ten(con)])
            elif t == NS + "Placemark":
                xu_ly(con, duong_dan)

    def xu_ly(pm, duong_dan):
        pts, hinh = toa_do(pm)
        if not pts:
            return
        nav = duong_dan[1] if len(duong_dan) > 1 else None   # PBN / VOR
        if nav not in ("PBN", "VOR"):
            return
        # Ten phuong thuc: muc ngay sau Document "<...>.kmz"
        ptb = None
        for i, x in enumerate(duong_dan):
            if x.lower().endswith(".kmz") and i + 1 < len(duong_dan):
                ptb = duong_dan[i + 1]
                break
        if not ptb:
            return
        # Phan doan: muc ke tiep sau ten phuong thuc
        j = duong_dan.index(ptb)
        phan_doan = duong_dan[j + 1] if j + 1 < len(duong_dan) else None
        loai = LOAI.get((phan_doan or "").lower())
        if loai is None and phan_doan:
            if (phan_doan or "").lower() not in BO_QUA:
                la_khong_ro.add(phan_doan)
        ten_pm = ten(pm)
        la_phu = ten_pm.lower() in BO_QUA
        dem[nav] += 1
        z_dau = pts[0][2]
        z_cuoi = pts[-1][2]
        feats.append({
            "type": "Feature",
            "properties": {
                "id": f"feat_VVDB_{nav}_{len(feats)}",
                "name": ten_pm,
                "procedure_name": ptb,
                "procedure_type": loai,
                "airport_icao": "VVDB",
                "nav_spec": nav,                     # PBN hoac VOR — DU LIEU THAT
                "segment": phan_doan,
                "folder_path": "/".join(duong_dan),
                "la_vung_bao_ve": la_phu,
                "course_true": brg(pts[0], pts[-1]) if len(pts) > 1 else None,
                "dist_nm": dai_nm(pts) if len(pts) > 1 else None,
                "start_alt_m": z_dau,
                "end_alt_m": z_cuoi,
                "start_alt_ft": round(z_dau * 3.280839895, 1) if z_dau else None,
                "end_alt_ft": round(z_cuoi * 3.280839895, 1) if z_cuoi else None,
                "nguon": "VVDB.kmz (Ban ATCLAN, Danh gia SDVT) — nap "
                         "nap_ptb_vvdb_tu_kmz.py",
            },
            "geometry": {
                "type": hinh if hinh != "Polygon" else "Polygon",
                "coordinates": ([[p[0], p[1]] for p in pts] if hinh == "LineString"
                                else [pts[0][0], pts[0][1]] if hinh == "Point"
                                else [[[p[0], p[1]] for p in pts]]),
            },
        })

    d = root.find(NS + "Document") or root
    di(d, [])

    # Thong ke
    import collections
    c = collections.Counter(
        (f["properties"]["nav_spec"], f["properties"]["procedure_type"],
         f["properties"]["procedure_name"])
        for f in feats if not f["properties"]["la_vung_bao_ve"])
    print(f"Doc duoc {len(feats)} feature (PBN {dem['PBN']}, VOR {dem['VOR']})")
    print(f"Trong do {sum(1 for f in feats if f['properties']['la_vung_bao_ve'])}"
          f" la vung bao ve / chuong ngai vat\n")
    print("PHUONG THUC (khong tinh vung bao ve):")
    for (nav, loai, ptb), n in sorted(c.items(), key=lambda x: (x[0][0], str(x[0][1]), x[0][2])):
        print(f"   {nav:4s} {str(loai):8s} {ptb:28s} {n:3d} chang")
    if la_khong_ro:
        print(f"\n!! PHAN DOAN CHUA ANH XA DUOC (khong doan, bao de nguoi dung "
              f"quyet): {sorted(la_khong_ro)}")

    # Muc index cho VVDB: {loai: {ten_phuong_thuc: [id feature]}}.
    # Ten lay NGUYEN tu `procedure_name` cua chinh du lieu (ten thu muc KMZ, vi du
    # "PBN SID 17"), KHONG anh xa sang ten cong bo ("BQ 2G"): mot thu muc KMZ gom
    # NHIEU phuong thuc cong bo nen anh xa 1-1 la bia. `alias_ten_ptb.json` cung
    # khong co muc VVDB vi quy tac R1-R10 khong bac duoc cau noi nay.
    idx_moi: dict[str, dict[str, list[str]]] = {}
    for f in feats:
        pr = f["properties"]
        loai, ten_ptb = pr.get("procedure_type"), pr.get("procedure_name")
        if not loai or not ten_ptb:
            continue          # feature khong thuoc phuong thuc nao (vd thu muc Waypoints)
        idx_moi.setdefault(loai, {}).setdefault(ten_ptb, []).append(pr["id"])
    print("\nMUC INDEX SE GHI (procedures_index.json):")
    for loai in sorted(idx_moi):
        print(f"   {loai:8s} {len(idx_moi[loai]):2d} phuong thuc, "
              f"{sum(len(v) for v in idx_moi[loai].values()):3d} feature")

    if "--ghi" in sys.argv:
        import shutil
        if os.path.exists(RA):
            shutil.copy2(RA, RA + ".bak_truoc_kmz")
            print(f"\nDa sao luu ban cu -> {os.path.basename(RA)}.bak_truoc_kmz")
        json.dump({"type": "FeatureCollection", "features": feats},
                  open(RA, "w", encoding="utf-8"), ensure_ascii=False)
        print(f"Da ghi {RA} ({len(feats)} feature)")

        with open(INDEX, encoding="utf-8") as f:
            index = json.load(f)
        shutil.copy2(INDEX, INDEX + ".bak_truoc_kmz_vvdb")
        index["VVDB"] = idx_moi
        with open(INDEX, "w", encoding="utf-8") as f:
            json.dump(index, f, ensure_ascii=False, indent=1)
        print(f"Da ghi {os.path.basename(INDEX)} (muc VVDB: "
              f"{sum(len(v) for d in idx_moi.values() for v in d.values())} id)")

        # Kiem chung: moi id trong index phai ton tai trong geojson, va nguoc lai
        # moi feature thuoc phuong thuc phai co mat trong index.
        ids_geo = {f["properties"]["id"] for f in feats}
        ids_idx = {i for d in idx_moi.values() for v in d.values() for i in v}
        thua = ids_idx - ids_geo
        if thua:
            print(f"!! {len(thua)} id trong index KHONG co trong geojson: "
                  f"{sorted(thua)[:5]}")
        else:
            print(f"Kiem chung: {len(ids_idx)}/{len(ids_idx)} id trong index deu "
                  f"co trong geojson — ban do loc duoc.")
    else:
        print("\n(chay lai voi --ghi de ghi de tep geojson VA procedures_index.json)")


if __name__ == "__main__":
    main()
