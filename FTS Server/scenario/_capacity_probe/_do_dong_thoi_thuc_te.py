"""
Doi chieu voi THUC TE: so tau bay DONG THOI cao nhat la bao nhieu?

Dung de tra loi: con so N nao trong phep do tran engine (do_tran_engine.py)
la con so DUNG PHAI QUAN TAM, va con so nao chi la gioi han ly thuyet.

HAI NGUON DOC LAP:

  A. ADS-B that -- FIR Ha Noi ngay 05/06/2026, 4,13 trieu ban ghi.
     Mot luot quet CSV, gom theo PHUT (truong received_at_utc), dem so
     flight_id KHAC NHAU co it nhat mot ban ghi trong phut do.
     La CAN DUOI: tau bay khong phat ban tin nao trong phut do (mat phu song)
     bi bo sot. Chi FIR Ha Noi, CHUA co FIR Ho Chi Minh.

  B. Bang chuyen bay toan quoc do `chuan_bi_kich_ban_toan_quoc.py` sinh ra
     (`FTS Server/data/kich_ban_toan_quoc_*.json`). Tau bay duoc coi la dang
     hoat dong tu `thoi_diem_tao_s` trong `chieu_dai(chuoi_diem) / 400 kt`.
     Cung la CAN DUOI, vi hai ly do do chinh bang do ghi ra:
       - `chuoi_diem` rat THUA (trung binh 4-n diem, ~338 NM) nen ngan hon
         duong bay that;
       - bang do ghi `"CHUA_CO": "... van toc hanh trinh"`, nen phai muon quy
         uoc 400 kt ma chinh script do da dung cho truong
         `thoi_diem_tao_nguon = "gio_ha_utc - cu_ly_chuoi/400kt"`.
     KHONG phai so do duoc tu mo phong -- la so DEM TREN LICH.

CHAY SAU KHI do_tran_engine.py da xong -- chay song song se lam nhieu phep do
thoi gian cua bo do (bay do dac).
"""
from __future__ import annotations

import collections
import csv
import json
import math
import os
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent.parent
CSV_PATH = REPO / "vietnam_ats_routes_pack" / "ADSB 05.6.2026" / \
    "r72_tracks_20260605" / "r72_tracks_20260605.csv"
BANG_TOAN_QUOC = sorted((REPO / "FTS Server" / "data").glob(
    "kich_ban_toan_quoc_*.json"))
TOC_DO_QUY_UOC_KT = 400.0  # quy uoc cua chuan_bi_kich_ban_toan_quoc.py
RA = HERE / "dong_thoi_thuc_te.json"


def _chieu_dai_nm(pts) -> float:
    """Tong chieu dai chuoi diem (NM), cong thuc haversine."""
    r_nm = 3440.065
    s = 0.0
    for a, b in zip(pts, pts[1:]):
        la1, lo1, la2, lo2 = map(math.radians,
                                 (a["lat"], a["lon"], b["lat"], b["lon"]))
        h = (math.sin((la2 - la1) / 2) ** 2
             + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2)
        s += 2 * r_nm * math.asin(min(1.0, math.sqrt(h)))
    return s


def tu_bang_toan_quoc() -> list:
    """Nguon B -- dem tren lich chuyen bay toan quoc."""
    ra = []
    for f in BANG_TOAN_QUOC:
        d = json.loads(f.read_text(encoding="utf-8"))
        ch = d["chuyen_bay"]
        theo_phut: collections.Counter = collections.Counter()
        tong_nm = 0.0
        for c in ch:
            L = _chieu_dai_nm(c["chuoi_diem"])
            tong_nm += L
            t0 = c["thoi_diem_tao_s"]
            t1 = t0 + L / TOC_DO_QUY_UOC_KT * 3600.0
            for m in range(int(t0 // 60), int(t1 // 60) + 1):
                theo_phut[m] += 1
        v = sorted(theo_phut.values())
        dinh = max(theo_phut.items(), key=lambda x: x[1])
        ra.append({
            "tep": f.name,
            "ngay": d["ngay"],
            "loai_ngay": d["loai_ngay"],
            "so_chuyen": len(ch),
            "chuoi_diem_trung_binh_nm": round(tong_nm / len(ch), 1),
            "toc_do_quy_uoc_kt": TOC_DO_QUY_UOC_KT,
            "dong_thoi_dinh": dinh[1],
            "phut_dinh_utc": f"{dinh[0] // 60:02d}:{dinh[0] % 60:02d}",
            "dong_thoi_p95": v[int(len(v) * 0.95)],
            "dong_thoi_trung_vi": v[len(v) // 2],
        })
    return ra


def main():
    ra = {"B_bang_chuyen_bay_toan_quoc": tu_bang_toan_quoc()}
    for r in ra["B_bang_chuyen_bay_toan_quoc"]:
        print(f"[B] {r['ngay']} ({r['loai_ngay']}): {r['so_chuyen']} chuyen -> "
              f"dong thoi dinh {r['dong_thoi_dinh']} luc {r['phut_dinh_utc']} UTC, "
              f"p95 {r['dong_thoi_p95']}, trung vi {r['dong_thoi_trung_vi']}", flush=True)

    if not CSV_PATH.exists():
        print(f"[A] KHONG THAY {CSV_PATH} -- bo qua nguon ADS-B.")
        RA.write_text(json.dumps(ra, ensure_ascii=False, indent=2), encoding="utf-8")
        return 1
    theo_phut: dict[str, set] = collections.defaultdict(set)
    theo_fir: collections.Counter = collections.Counter()
    n = 0
    with open(CSV_PATH, "r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            n += 1
            ts = row["received_at_utc"]  # 2026-06-05T05:55:14.293431Z
            theo_phut[ts[:16]].add(row["flight_id"])
            theo_fir[row["fir_id"]] += 1
            if n % 1_000_000 == 0:
                print(f"  ... {n:,} ban ghi", flush=True)

    dem = sorted(((len(v), k) for k, v in theo_phut.items()), reverse=True)
    tong = sorted(len(v) for v in theo_phut.values())
    ra["A_adsb_fir_ha_noi"] = {
        "nguon": str(CSV_PATH),
        "so_ban_ghi": n,
        "so_phut_co_du_lieu": len(theo_phut),
        "phan_bo_fir": dict(theo_fir.most_common()),
        "dong_thoi_dinh": dem[0][0],
        "phut_dinh_utc": dem[0][1],
        "top10_phut_dong_nhat": [{"phut_utc": k, "so_tau_bay": v} for v, k in dem[:10]],
        "dong_thoi_p99": tong[int(len(tong) * 0.99)],
        "dong_thoi_p95": tong[int(len(tong) * 0.95)],
        "dong_thoi_trung_vi": tong[len(tong) // 2],
        "ghi_chu": ("Dem theo phut, chi tinh tau bay CO ban tin ADS-B trong phut do "
                    "-> la CAN DUOI cua so tau bay dong thoi thuc. Chi FIR Ha Noi, "
                    "CHUA co FIR Ho Chi Minh."),
    }
    RA.write_text(json.dumps(ra, ensure_ascii=False, indent=2), encoding="utf-8")
    a = ra["A_adsb_fir_ha_noi"]
    print(f"[A] ADS-B FIR Ha Noi: {a['so_ban_ghi']:,} ban ghi -> dong thoi dinh "
          f"{a['dong_thoi_dinh']} luc {a['phut_dinh_utc']} UTC, "
          f"p99 {a['dong_thoi_p99']}, p95 {a['dong_thoi_p95']}, "
          f"trung vi {a['dong_thoi_trung_vi']}")
    print(f"Da ghi {RA}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
