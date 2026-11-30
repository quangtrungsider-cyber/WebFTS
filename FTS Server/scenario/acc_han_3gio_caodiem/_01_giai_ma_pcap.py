"""
Buoc 1 -- Giai ma MRT_gwlan_25112026.pcap (ASTERIX Cat062) THEO LUONG, loc ve
vung trach nhiem ACC Ha Noi, xuat CSV + bang phan bo theo gio.

KHAO SAT DINH DANG DA LAM TRUOC (khong gia dinh):
  - pcap chuan little-endian, linktype 1 (Ethernet), KHONG co VLAN tag
  - UDP 5120 -> 5201
  - Tron 3 category: Cat063 (56%), Cat062 (23%), Cat065 (21%).
    Moi goi UDP chi chua DUNG MOT data block, khong tron category trong mot
    goi -- da kiem tra 200.000 goi: 0 goi co nhieu block. Vi vay bo qua goi
    khong phai Cat062 la an toan, khong bo sot du lieu.
  - Pham vi thoi gian: 2026-11-25 08:16:32Z -> 2026-11-26 12:33:41Z (~28 gio)

GHI THEO LUONG, khong nap het vao RAM: tep 1,16 GB sinh ra khoang 10 trieu ban
ghi, nap het se het bo nho.

Chay:
    python scenario/acc_han_3gio_caodiem/_01_giai_ma_pcap.py
"""
from __future__ import annotations

import csv
import json
import math
import struct
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from shapely.geometry import Point, Polygon
from shapely.prepared import prep

HERE = Path(__file__).resolve().parent
FTS = HERE.parent.parent
ROOT = FTS.parent

sys.path.insert(0, str(FTS / "tools" / "cat062"))
from cat062_decoder import decode_data_block  # noqa: E402
from read_pcap_cat062 import iter_udp_payloads  # noqa: E402

PCAP = Path(r"D:/OneDrive - Tong cong ty Quan ly bay Viet Nam - Cong ty TNHH/"
            r"Coding/Code gốc/Dự án FTS/ADSB FPL/MRT_gwlan_25112026.pcap")
SECTORS_GEOJSON = ROOT / "WebATM" / "static" / "data" / "vatm_kmz" / "vatm_acc_fir_sectors.geojson"
OUT_CSV = HERE / "han_tracks_20261125.csv"
OUT_GIO = HERE / "phan_bo_theo_gio.json"

SECTOR_IDS = {
    "PK1": "VATM_000587",
    "PK2": "VATM_000588",
    "PK3": "VATM_000589",
    "PK4": "VATM_000590",
}
# VATM_000591 bi bo: manh polygon 37 diem, bbox 106.44-106.54E/16.97-17.00N --
# artifact tach lop khi xuat KMZ, khong phai Phan khu 4 that.

MS_TO_KT = 1.0 / 0.514444
TRAN_FL = 460.0           # gioi han cao ACC Ha Noi
GS_PHI_LY_KT = 700.0      # loc ban tin giai ma sai van toc (da thay 2993 kt)

# Loc tho theo bbox gop ca 4 phan khu truoc khi test polygon (nhanh hon nhieu)
BBOX = (14.0, 23.5, 102.0, 110.5)  # lat_min, lat_max, lon_min, lon_max


def nap_polygon():
    d = json.load(open(SECTORS_GEOJSON, encoding="utf-8"))
    by_id = {f["properties"]["id"]: f for f in d["features"]}
    return {ten: prep(Polygon(by_id[fid]["geometry"]["coordinates"][0]))
            for ten, fid in SECTOR_IDS.items()}


def phan_khu(lon, lat, polys):
    pt = Point(lon, lat)
    for ten, poly in polys.items():
        if poly.contains(pt):
            return ten
    return None


def main():
    polys = nap_polygon()
    print(f"Da nap {len(polys)} polygon phan khu ACC Ha Noi")
    print(f"Dang giai ma {PCAP.name} ({PCAP.stat().st_size / 1e9:.2f} GB)...", flush=True)

    n_goi = n_block = n_rec = n_giu = 0
    n_ngoai_bbox = n_ngoai_pk = n_gs_phi_ly = n_khong_cao_do = 0
    gio_tau = defaultdict(set)      # gio epoch -> tap ho hieu
    gio_diem = defaultdict(int)     # gio epoch -> so diem

    with open(OUT_CSV, "w", encoding="utf-8", newline="") as fo:
        w = csv.writer(fo)
        w.writerow(["callsign", "icao24", "track_number", "received_at_utc",
                    "lat", "lon", "flight_level", "alt_ft", "gs_kt", "heading_deg", "sector"])

        for ts, payload in iter_udp_payloads(str(PCAP)):
            n_goi += 1
            if n_goi % 500_000 == 0:
                print(f"  ... {n_goi:,} goi | {n_rec:,} ban ghi | giu {n_giu:,} trong ACC HAN",
                      flush=True)
            if not payload or payload[0] != 62:
                continue
            try:
                reports, _next = decode_data_block(payload, 0, None)
            except (IndexError, struct.error):
                continue
            n_block += 1
            for r in reports:
                n_rec += 1
                if r.lat_deg is None or r.lon_deg is None:
                    continue
                lat, lon = r.lat_deg, r.lon_deg
                if not (BBOX[0] < lat < BBOX[1] and BBOX[2] < lon < BBOX[3]):
                    n_ngoai_bbox += 1
                    continue
                fl = r.baro_alt_fl
                if fl is None:
                    fl = r.measured_fl
                if fl is None and r.geo_alt_ft is not None:
                    fl = r.geo_alt_ft / 100.0
                if fl is None:
                    n_khong_cao_do += 1
                    continue
                if fl > TRAN_FL:
                    continue
                pk = phan_khu(lon, lat, polys)
                if pk is None:
                    n_ngoai_pk += 1
                    continue
                gs_kt = hdg = None
                if r.vx_ms is not None and r.vy_ms is not None:
                    gs_kt = math.hypot(r.vx_ms, r.vy_ms) * MS_TO_KT
                    hdg = math.degrees(math.atan2(r.vx_ms, r.vy_ms)) % 360.0
                if gs_kt is not None and gs_kt > GS_PHI_LY_KT:
                    n_gs_phi_ly += 1
                    continue
                cs = (r.callsign_390 or r.callsign_380 or r.callsign_245 or "").strip()
                if not cs:
                    cs = f"TRK{r.track_number}"
                n_giu += 1
                gio = int(ts // 3600) * 3600
                gio_tau[gio].add(cs)
                gio_diem[gio] += 1
                w.writerow([
                    cs,
                    f"{r.target_address:06X}" if r.target_address else "",
                    r.track_number,
                    datetime.fromtimestamp(ts, tz=timezone.utc).isoformat(),
                    f"{lat:.6f}", f"{lon:.6f}", f"{fl:.2f}", f"{fl * 100:.0f}",
                    f"{gs_kt:.1f}" if gs_kt is not None else "",
                    f"{hdg:.1f}" if hdg is not None else "",
                    pk,
                ])

    print(f"\nTong {n_goi:,} goi UDP | {n_block:,} data block Cat062 | {n_rec:,} ban ghi")
    print(f"Giu lai {n_giu:,} diem trong vung ACC Ha Noi -> {OUT_CSV.name}")
    print(f"  Loai bo: {n_ngoai_bbox:,} ngoai bbox | {n_ngoai_pk:,} ngoai 4 phan khu | "
          f"{n_gs_phi_ly:,} toc do phi ly (>{GS_PHI_LY_KT:.0f} kt) | {n_khong_cao_do:,} khong co cao do")

    # Ghi lai thong ke de bao cao doc duoc, khong phai chep tay tu console
    tk_path = HERE / "thong_ke_giai_ma.json"
    tk = json.loads(tk_path.read_text(encoding="utf-8")) if tk_path.exists() else {}
    tk.update({
        "tep_pcap": PCAP.name,
        "kich_thuoc_gb": round(PCAP.stat().st_size / 1e9, 2),
        "goi_udp": n_goi,
        "data_block_cat062": n_block,
        "ban_ghi_giai_ma": n_rec,
        "diem_giu_lai_trong_acc_han": n_giu,
        "loai_bo": {
            "ngoai_bbox": n_ngoai_bbox,
            "ngoai_4_phan_khu": n_ngoai_pk,
            "toc_do_phi_ly_tren_700kt": n_gs_phi_ly,
            "khong_co_cao_do": n_khong_cao_do,
        },
    })
    json.dump(tk, open(tk_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    bang = []
    for gio in sorted(gio_tau):
        bang.append({
            "gio_epoch": gio,
            "gio_utc": datetime.fromtimestamp(gio, tz=timezone.utc).strftime("%Y-%m-%d %H:%M"),
            "gio_vn": datetime.fromtimestamp(gio + 7 * 3600, tz=timezone.utc).strftime("%Y-%m-%d %H:%M"),
            "so_tau_bay": len(gio_tau[gio]),
            "so_diem": gio_diem[gio],
        })
    json.dump(bang, open(OUT_GIO, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    print(f"\n{'Gio UTC':>18} {'Gio VN':>18} {'So tau bay':>11} {'So diem':>10}")
    for b in bang:
        print(f"{b['gio_utc']:>18} {b['gio_vn']:>18} {b['so_tau_bay']:>11} {b['so_diem']:>10}")
    print(f"\nDa ghi {OUT_GIO.name}")


if __name__ == "__main__":
    main()
