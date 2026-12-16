"""Dung so do mat dat cho VVLT trong dataset vietnam_kml_layout.

Nguon (doc qua aerodromes_overlay.json -- noi luu chuan):
- Duong CHC 05R/23L: SO LIEU CONG BO AIP SUP 61/26 (CAAV phe duyet 12 NOV 2026)
  -- nguong + cao do nguong, huong that, 4000x45, dai bay 4120x300, RESA 180x150.
  Toa do nguong trong SUP trung khop tung 0,01 giay voi bang ma hoa PTB.
- Duong CHC 05L/23R: du lieu thiet ke (PTB Concept V4 + ban ve FS), giai doan sau,
  chua cong bo -- can_xac_nhan=true.
- Dai KSKL + chuong ngai vat: SUP 61/26 muc 2.10 (quan diem_khac cua overlay).

Sinh ra (normalized + dang KML goc dataset):
    runways.geojson            da giac mat duong 4000x45
    runway_centerlines.geojson tim nguong->nguong
    runway_labels.geojson      nhan dau duong + TWR/ARP
    ground_markings.geojson    vien DAI BAY 4120x300 + RESA 180x150 (chi 05R/23L,
                               vi tri dat theo dinh nghia Annex 14: RESA bat dau
                               tu cuoi dai bay, doi xung tim keo dai)
    obstacles.geojson          7 CNV theo SUP (chua co layer hien thi -- du lieu cho sau)
    cac lop con thieu          RONG: duong lan/san do/vi tri do -- dang trich tu
                               ban ve FS (MP-000U-V14-1-1010) va so do SUP trang 26-28

Chay lai nhieu lan cho cung ket qua.
"""
from __future__ import annotations

import json
import math
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OVERLAY = os.path.join(REPO, "WebATM", "static", "data", "vatm_kmz", "aerodromes_overlay.json")
DS = os.path.join(REPO, "FTS Server", "data", "aerodrome_layout", "datasets", "vietnam_kml_layout")

WIDTH_M = 45.0          # SUP 61/26: ca hai duong 4 000 x 45 (05L/23R theo ban ve FS)
NGUON_TIM = "Nguong tu bang ma hoa PTB Concept V4; voi 05R/23L trung khop AIP SUP 61/26 muc 2.12"

R = 6371008.8


def dest(lat, lon, brg, d):
    p1, l1, b = math.radians(lat), math.radians(lon), math.radians(brg)
    dr = d / R
    p2 = math.asin(math.sin(p1) * math.cos(dr) + math.cos(p1) * math.sin(dr) * math.cos(b))
    l2 = l1 + math.atan2(math.sin(b) * math.sin(dr) * math.cos(p1),
                         math.cos(dr) - math.sin(p1) * math.sin(p2))
    return math.degrees(p2), (math.degrees(l2) + 540) % 360 - 180


def brg(a1, o1, a2, o2):
    p1, p2 = math.radians(a1), math.radians(a2)
    dl = math.radians(o2 - o1)
    y = math.sin(dl) * math.cos(p2)
    x = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    return (math.degrees(math.atan2(y, x)) + 360) % 360


def fc(features):
    return {"type": "FeatureCollection", "features": features}


def feat(geom, **props):
    return {"type": "Feature", "properties": props, "geometry": geom}


def main():
    with open(OVERLAY, encoding="utf-8") as f:
        ov = json.load(f)
    apt = next(a for a in ov["aerodromes"] if a["icao"] == "VVLT")

    def strip_rect(laA, loA, laB, loB, az, dai_vuot_moi_dau, nua_rong):
        """Hinh chu nhat doi xung tim: keo dai ca hai dau them dai_vuot_moi_dau."""
        a0 = dest(laA, loA, (az + 180) % 360, dai_vuot_moi_dau)
        b0 = dest(laB, loB, az, dai_vuot_moi_dau)
        corners = []
        for (la, lo), sgn in ((a0, -1), (a0, 1), (b0, 1), (b0, -1)):
            p = dest(la, lo, (az + sgn * 90) % 360, nua_rong)
            corners.append([round(p[1], 8), round(p[0], 8)])
        corners.append(corners[0])
        return corners

    runways, centerlines, labels, markings = [], [], [], []
    for rwy in apt["runways"]:
        a, b = rwy["thu_tu_ve"]
        (loA, laA), (loB, laB) = rwy["nguong"][a], rwy["nguong"][b]
        az = brg(laA, loA, laB, loB)
        chinh_thuc = not rwy.get("can_xac_nhan", False)
        elev = rwy.get("thr_elev_m") or {}

        centerlines.append(feat(
            {"type": "LineString", "coordinates": [[loA, laA], [loB, laB]]},
            name=rwy["designator"], type="runway_centerline",
            thr_elev_m=elev or None, nguon=rwy.get("nguon", NGUON_TIM)))

        runways.append(feat(
            {"type": "Polygon",
             "coordinates": [strip_rect(laA, loA, laB, loB, az, 0.0, WIDTH_M / 2)]},
            name=rwy["designator"], type="runway",
            be_rong_m=WIDTH_M,
            can_xac_nhan=(None if chinh_thuc else True),
            pcr=rwy.get("pcr"), tora_m=rwy.get("tora_m"), lda_m=rwy.get("lda_m"),
            nguon=rwy.get("nguon", NGUON_TIM)))

        for dau, (lo, la) in ((a, (loA, laA)), (b, (loB, laB))):
            labels.append(feat({"type": "Point", "coordinates": [lo, la]},
                               name=dau, type="runway_label",
                               thr_elev_m=elev.get(dau)))

        # Dai bay + RESA: chi duong da cong bo (SUP cho 05R/23L)
        if chinh_thuc and rwy.get("dai_bay_m"):
            dai, rong = rwy["dai_bay_m"]
            vuot = (dai - 4000.0) / 2          # 4120 -> 60 m moi dau
            markings.append(feat(
                {"type": "Polygon",
                 "coordinates": [strip_rect(laA, loA, laB, loB, az, vuot, rong / 2)]},
                name=f"Dai bay {rwy['designator']}", type="strip",
                kich_thuoc=f"{dai:.0f} x {rong:.0f} m", nguon="SUP 61/26 muc 2.13"))
        if chinh_thuc and rwy.get("resa_m"):
            r_dai, r_rong = rwy["resa_m"]
            vuot = (rwy["dai_bay_m"][0] - 4000.0) / 2 if rwy.get("dai_bay_m") else 60.0
            for dau, (la0, lo0), huong in ((a, (laA, loA), (az + 180) % 360),
                                           (b, (laB, loB), az)):
                g0 = dest(la0, lo0, huong, vuot)               # cuoi dai bay
                g1 = dest(g0[0], g0[1], huong, r_dai)          # het RESA
                corners = []
                for (la, lo), sgn in ((g0, -1), (g0, 1), (g1, 1), (g1, -1)):
                    p = dest(la, lo, (az + sgn * 90) % 360, r_rong / 2)
                    corners.append([round(p[1], 8), round(p[0], 8)])
                corners.append(corners[0])
                markings.append(feat(
                    {"type": "Polygon", "coordinates": [corners]},
                    name=f"RESA {dau}", type="resa",
                    kich_thuoc=f"{r_dai:.0f} x {r_rong:.0f} m",
                    ghi_chu="Vi tri dat theo Annex 14: bat dau tu cuoi dai bay, doi xung tim keo dai",
                    nguon="SUP 61/26 muc 2.13"))

    # Dai KSKL + ARP vao lop nhan; toan bo CNV vao obstacles.geojson (du lieu)
    obstacles = []
    for dk in apt.get("diem_khac", []):
        lo, la = dk["toa_do"]
        obstacles.append(feat({"type": "Point", "coordinates": [lo, la]},
                              name=dk["ten"], type=dk["loai"],
                              dinh_m=dk.get("dinh_m"), cao_m=dk.get("cao_m"),
                              nguon=dk.get("nguon", "")))
        if dk["loai"] == "TWR":
            labels.append(feat({"type": "Point", "coordinates": [lo, la]},
                               name="TWR", type="twr_label", cao_m=dk.get("cao_m")))
    labels.append(feat({"type": "Point", "coordinates": apt["arp"]},
                       name="ARP", type="arp_label",
                       nguon=apt["properties"].get("nguon_toa_do", "")[:80]))

    empty_note = fc([])

    norm = os.path.join(DS, "normalized", "airports", "VVLT")
    root = os.path.join(DS, "VVLT")
    os.makedirs(norm, exist_ok=True)
    os.makedirs(root, exist_ok=True)

    norm_files = {
        "runways.geojson": fc(runways),
        "runway_centerlines.geojson": fc(centerlines),
        "runway_labels.geojson": fc(labels),
        "ground_markings.geojson": fc(markings),
        "obstacles.geojson": fc(obstacles),
        # Chua co nguon hinh hoc -> de RONG, tuyet doi khong ve bia.
        "pavements.geojson": empty_note,
        "taxiway_centerlines.geojson": empty_note,
        "taxiway_labels.geojson": empty_note,
        "gates.geojson": empty_note,
        "taxiway_signs.geojson": empty_note,
        "boundaries.geojson": empty_note,
        "helipads.geojson": empty_note,
    }
    def ghi_khong_de_len(path, data):
        """Lop rong chi la cho giu cho: neu file da co du lieu (vd do
        trich_layout_vvlt_sup.py ghi) thi KHONG ghi de."""
        if not data["features"] and os.path.exists(path):
            try:
                with open(path, encoding="utf-8") as f:
                    if json.load(f).get("features"):
                        return False
            except Exception:
                pass
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
        return True

    for fn, data in norm_files.items():
        ghi_khong_de_len(os.path.join(norm, fn), data)

    # Dang KML o goc dataset: bat buoc phai co de _list_airports liet ke VVLT.
    root_files = {
        "runways.geojson": fc(runways),
        "lines.geojson": fc(centerlines),
        "labels.geojson": fc(labels),
        "aprons.geojson": empty_note,
        "taxiways.geojson": empty_note,
        "stands.geojson": empty_note,
    }
    for fn, data in root_files.items():
        ghi_khong_de_len(os.path.join(root, fn), data)

    with open(os.path.join(norm, "README.md"), "w", encoding="utf-8") as f:
        f.write(
            "# So do mat dat VVLT -- ban TOI THIEU (2026-12-15)\n\n"
            "Chi gom duong CHC, dung tu toa do nguong bang ma hoa PTB Concept V4\n"
            "(nguon da kiem chung 12.171 phep kiem; trung tim duong trong\n"
            "VVLT_PTB_3D.kmz). Be rong 45 m CAN XAC NHAN (khong co trong nguon).\n\n"
            "CHUA CO (khong co nguon du lieu, khong ve bia): duong lan, san do,\n"
            "vi tri do, vach son, ranh gioi. Dang cho so do mat bang tu Cuc HKVN\n"
            "(cong van de nghi dinh dang AIXM/AMDB/Shapefile/KMZ, 12/2026).\n"
            "Khi co du lieu: thay cac file rong o day va o ../../../VVLT/.\n"
            "Sinh boi tools/build_vvlt_ground_layout_minimal.py\n")

    print(f"VVLT: {len(runways)} duong CHC, {len(centerlines)} tim, {len(labels)} nhan, "
          f"{len(markings)} dai bay/RESA, {len(obstacles)} CNV (SUP 61/26)")
    print("  ->", os.path.relpath(norm, REPO))
    print("  ->", os.path.relpath(root, REPO))


if __name__ == "__main__":
    main()
