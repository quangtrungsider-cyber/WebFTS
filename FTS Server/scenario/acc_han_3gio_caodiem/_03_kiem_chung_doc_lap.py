"""
Buoc 3 -- Kiem chung DOC LAP ket qua cua _02_tinh_kpi.py.

Doc lai han_tracks_20261125.csv va kpi_rules.json tu dau, dung THUAT TOAN KHAC
han de tinh lai hai dai luong quan trong nhat, roi doi chieu:

  - Dinh dong thoi : lay mau theo LUOI THOI GIAN co dinh 10 giay, noi suy tuyen
                     tinh do cao giua hai ban tin (thay cho sweep-line theo su
                     kien vao/ra cua _02)
  - Chuyen giao    : MAY TRANG THAI tren chuoi ban tin goc (thay cho so sanh
                     nhan giua hai lan ghe tham lien tiep cua _02)

KHONG import va KHONG goi lai bat ky ham nao cua _02_tinh_kpi.py. Neu hai
phuong phap doc lap cho ket qua lech nhieu thi do la dau hieu loi logic, khong
phai sai so lam tron.

Chay:
    python scenario/acc_han_3gio_caodiem/_03_kiem_chung_doc_lap.py
"""
from __future__ import annotations

import csv
import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
TRACKS = HERE / "han_tracks_20261125.csv"
KQUA = json.loads((HERE / "kqua_kpi.json").read_text(encoding="utf-8"))
RULES = json.loads((HERE / "kpi_rules.json").read_text(encoding="utf-8"))

PA_SPLIT = RULES["phuong_an"]["sau_tach"]["muc_phan_tang_PK2_theo_phuong_an"]
FL_134 = RULES["phuong_an"]["sau_tach"]["muc_phan_tang_PK1_PK3_PK4"]
LUOI_S = 10.0
TACH_GAP_S = 1200.0
BIEN_S = 600.0


def nap(cac_gio):
    """Nap du lieu. Dung CUNG quy tac dinh danh va lay mau 1 Hz nhu _02 --
    day la quyet dinh ve CHUAN BI DU LIEU, khong phai thuat toan; hai ben
    phai thong nhat thi so sanh moi co nghia. Thuat toan TINH TOAN moi la
    cho khac nhau (luoi thoi gian + may trang thai, thay vi sweep-line)."""
    khoang = [(g - BIEN_S, g + 3600 + BIEN_S) for g in cac_gio]
    lo, hi = min(k[0] for k in khoang), max(k[1] for k in khoang)
    tho = defaultdict(list)
    giay_cuoi = {}
    with open(TRACKS, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            t = datetime.fromisoformat(row["received_at_utc"]).timestamp()
            if not (lo <= t <= hi):
                continue
            k = row["icao24"] or f'{row["callsign"]}#{row["track_number"]}'
            giay = int(t)
            if giay_cuoi.get(k) == giay:
                continue
            giay_cuoi[k] = giay
            tho[k].append((t, float(row["alt_ft"]), row["sector"]))
    chuyen = {}
    for k, pts in tho.items():
        pts.sort(key=lambda r: r[0])
        doan, idx = [], 0
        for p in pts:
            if doan and (p[0] - doan[-1][0]) > TACH_GAP_S:
                chuyen[f"{k}__{idx}"] = doan
                idx += 1
                doan = []
            doan.append(p)
        if doan:
            chuyen[f"{k}__{idx}"] = doan
    return chuyen


def dinh_theo_luoi(chuyen, tach, t0, t1):
    """Lay mau tren luoi thoi gian co dinh, noi suy do cao. Tra ve {nhan: dinh}."""
    n = int((t1 - t0) / LUOI_S) + 1
    moc = t0 + np.arange(n) * LUOI_S
    dem = defaultdict(lambda: np.zeros(n, dtype=np.int32))
    for acid, pts in chuyen.items():
        ts = np.array([p[0] for p in pts])
        alts = np.array([p[1] for p in pts])
        secs = [p[2] for p in pts]
        if ts[-1] < moc[0] or ts[0] > moc[-1]:
            continue
        mask = (moc >= ts[0]) & (moc <= ts[-1])
        if not mask.any():
            continue
        idx_moc = np.where(mask)[0]
        alt_i = np.interp(moc[mask], ts, alts)
        # phan khu tai moc: lay ban tin gan nhat (phan khu la nhan roi rac,
        # khong noi suy duoc)
        j = np.searchsorted(ts, moc[mask])
        j = np.clip(j, 0, len(ts) - 1)
        for k, (im, a) in enumerate(zip(idx_moc, alt_i)):
            sec = secs[j[k]]
            if sec not in tach:
                continue
            fl = tach[sec]
            lb = sec if fl is None else f"{sec[-1]}{'L' if a < fl * 100.0 else 'U'}"
            dem[lb][im] += 1
    return {lb: int(v.max()) for lb, v in dem.items()}


def chuyen_giao_may_trang_thai(chuyen, fl2, t0, t1):
    """Dem so lan doi trang thai L<->U trong PK2 bang may trang thai tren
    chuoi ban tin GOC (khong noi suy, khong dung nhan lan ghe tham)."""
    tong = 0
    for acid, pts in chuyen.items():
        trang_thai = [("L" if alt < fl2 * 100.0 else "U")
                      for (t, alt, sec) in pts if sec == "PK2" and t0 <= t <= t1]
        if len(trang_thai) < 2:
            continue
        gom = []
        for s in trang_thai:
            if gom and gom[-1] == s:
                continue
            gom.append(s)
        tong += len(gom) - 1
    return tong


def main():
    # Lay moc thoi gian tu phan_bo_theo_gio.json (da co gio_epoch san),
    # khong tu chuyen doi chuoi ngay -- tranh phu thuoc mui gio cua may.
    pb = json.loads((HERE / "phan_bo_theo_gio.json").read_text(encoding="utf-8"))
    map_gio = {b["gio_utc"]: b["gio_epoch"] for b in pb}
    gio_epoch = [map_gio[g["gio_utc"]] for g in KQUA["ba_gio_cao_diem"]]

    chuyen = nap(gio_epoch)
    print(f"Doc lap: da nap {len(chuyen)} doan quy dao\n")

    lech = []
    for g_ep, mucg in zip(gio_epoch, KQUA["khung_gio"]):
        t0, t1 = g_ep, g_ep + 3600
        print("=" * 74)
        print(f"KHUNG GIO {mucg['gio_utc']} UTC")
        print("=" * 74)

        # --- TRUOC khi tach ---
        tach0 = {pk: None for pk in ("PK1", "PK2", "PK3", "PK4")}
        dl = dinh_theo_luoi(chuyen, tach0, t0, t1)
        print(f"{'Phan khu':>10} {'_02 (sweep-line)':>18} {'doc lap (luoi 10s)':>20} {'lech':>6}")
        for pk in ("PK1", "PK2", "PK3", "PK4"):
            a = mucg["truoc_khi_tach"][pk]["dong_thoi_dinh"]
            b = dl.get(pk, 0)
            print(f"{pk:>10} {a:>18} {b:>20} {b - a:>+6}")
            if abs(a - b) > max(2, 0.15 * max(a, b, 1)):
                lech.append((mucg["gio_utc"], f"TRUOC {pk}", a, b))

        # --- SAU khi tach, tung phuong an ---
        for pa, fl2 in PA_SPLIT.items():
            if pa.startswith("_"):
                continue
            tach = {"PK1": FL_134, "PK2": fl2, "PK3": FL_134, "PK4": FL_134}
            dl = dinh_theo_luoi(chuyen, tach, t0, t1)
            res = mucg["sau_khi_tach"][pa]
            print(f"\n  {pa} (PK2 @ FL{fl2}):")
            for lb in ("1L", "1U", "2L", "2U", "3L", "3U", "4L", "4U"):
                a = res["tang"][lb]["dong_thoi_dinh"]
                b = dl.get(lb, 0)
                dau = "" if abs(a - b) <= max(2, 0.15 * max(a, b, 1)) else "   <-- LECH"
                print(f"    {lb}: _02 {a:3d} | doc lap {b:3d} | lech {b - a:+3d}{dau}")
                if dau:
                    lech.append((mucg["gio_utc"], f"{pa} {lb}", a, b))
            cg_a = res["A3_chuyen_giao_2L_2U"]
            cg_b = chuyen_giao_may_trang_thai(chuyen, fl2, t0, t1)
            dau = "" if abs(cg_a - cg_b) <= max(5, 0.15 * max(cg_a, cg_b, 1)) else "   <-- LECH"
            print(f"    Chuyen giao 2L<->2U: _02 {cg_a} | doc lap {cg_b} | lech {cg_b - cg_a:+d}{dau}")
            if dau:
                lech.append((mucg["gio_utc"], f"{pa} chuyen giao", cg_a, cg_b))
        print()

    print("=" * 74)
    if lech:
        print(f"CANH BAO: {len(lech)} chi so lech qua nguong dung sai giua hai phuong phap:")
        for g, ten, a, b in lech[:15]:
            print(f"  [{g}] {ten}: _02 = {a}, doc lap = {b}")
    else:
        print("KIEM CHUNG DOC LAP: moi chi so khop trong nguong dung sai giua")
        print("sweep-line va luoi thoi gian + may trang thai.")
    print("=" * 74)
    return 1 if lech else 0


if __name__ == "__main__":
    raise SystemExit(main())
