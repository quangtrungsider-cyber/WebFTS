"""Hieu chuan BADA cho nhanh VVTS cua TSNLT-25-23-CHIA48 (buoc 3/7).

Do THOI GIAN BAY THUC TE duoi mo hinh hieu nang BADA tu diem vao STAR toi diem
hoi tu TS754, bang MO PHONG HEADLESS THAT -- khong uoc luong (huong dan muc 4.3:
"Uoc luong thoi gian bay sai hang chuc giay", trung binh 52 s, lon nhat 85 s).

    t_target_TS754[k] = T_base + (stt[k] - 1) * 150,0
    t_spawn[k]        = t_target[k] - dt_to_TS754[k]
    T_base            = lam tron LEN boi 30 s cua max_k(dt[k] - (stt[k]-1)*150)

KHAC voi lan 96 chuyen: chi con 14 chuyen DEN tai TSN, va `stt` KHONG lien tuc
(giu nguyen khe goc 3..22 cua bang 48 chuyen, xem `khe_thoi_gian` trong ho so
luat). Vi vay moc cuoi la T_base + (stt_max - 1) * 150 chu khong phai
T_base + 23 * 150.

TAI DUNG nguyen bo do cua lan 96 chuyen (_probe_tsnlt_48x2.chay_mot) -- cung
tien trinh con, cung cach noi suy parabol tren d^2, cung cong thuc Vincenty.
Chi phan tinh T_base / t_spawn la viet lai cho dung tap khe moi.

Dau vao : tsnlt_chia48_chains.json, tsnlt_chia48_25_23_rules.json
Dau ra  : TSNLT-25-23-CHIA48.probe.json
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import math
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from _probe_tsnlt_48x2 import (BOI_T_BASE_S, GIAN_CACH_S,  # noqa: E402
                               chay_mot)

HERE = os.path.dirname(os.path.abspath(__file__))
TEN = "TSNLT-25-23-CHIA48"
CHAINS = os.path.join(HERE, "tsnlt_chia48_chains.json")
RULES = os.path.join(HERE, "tsnlt_chia48_25_23_rules.json")
OUT = os.path.join(HERE, f"{TEN}.probe.json")


def khoa_to_hop(c: dict) -> str:
    td = c["toc_do_tiep_can"]
    return (f"{c['star']}|{c['aircraft_type']}|"
            f"{td['g10']}-{td['g6']}-{td['g5']}-{td['thr']}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--song-song", type=int, default=4)
    a = ap.parse_args()

    ch = json.load(open(CHAINS, encoding="utf-8"))
    r = json.load(open(RULES, encoding="utf-8"))
    arr = sorted([c for c in r["chuyen_bay_vvts"] if c["loai"] == "ARR"],
                 key=lambda x: x["stt"])
    assert arr, "khong co chuyen den nao trong ho so luat"

    nhom: dict[str, list[str]] = {}
    for c in arr:
        nhom.setdefault(khoa_to_hop(c), []).append(c["callsign"])
    print(f"{len(arr)} chuyen den TSN -> {len(nhom)} to hop can do "
          f"(song song {a.song_song} tien trinh)")

    viec = []
    for k, cs in sorted(nhom.items()):
        v = ch["arr"][cs[0]]
        viec.append((k, v["diem"], v["aircraft_type"], v["i_TS754"]))

    kq, loi = {}, []
    with cf.ProcessPoolExecutor(max_workers=a.song_song) as ex:
        for i, (k, d, e) in enumerate(ex.map(chay_mot, viec), 1):
            if e:
                loi.append((k, e))
                print(f"  [{i:2d}/{len(viec)}] {k:45s} LOI: {e}")
            else:
                kq[k] = d
                print(f"  [{i:2d}/{len(viec)}] {k:45s} dt {d['dt_to_TS754_s']:7.2f} s "
                      f"| sai so {d['sai_so_qua_TS754_m']:6.1f} m "
                      f"| {d['alt_tai_TS754_ft']:5.0f} ft "
                      f"{d['cas_tai_TS754_kt']:5.1f} kt")
    if loi:
        raise SystemExit(f"[LOI] {len(loi)} to hop khong do duoc: {loi}")

    dt = {c: kq[k]["dt_to_TS754_s"] for k, cs in nhom.items() for c in cs}
    can = max(dt[c["callsign"]] - (c["stt"] - 1) * GIAN_CACH_S for c in arr)
    T_base = math.ceil(max(0.0, can) / BOI_T_BASE_S) * BOI_T_BASE_S

    chuyen = {}
    for c in arr:
        cs = c["callsign"]
        t_tar = T_base + (c["stt"] - 1) * GIAN_CACH_S
        chuyen[cs] = {
            "stt": c["stt"], "star": c["star"], "iaf": c["iaf"],
            "aircraft_type": c["aircraft_type"],
            "dt_to_TS754_s": dt[cs],
            "t_target_TS754_s": round(t_tar, 2),
            "t_spawn_s": round(t_tar - dt[cs], 2),
            "do_kiem": {kk: kq[khoa_to_hop(c)][kk]
                        for kk in ("sai_so_qua_TS754_m", "alt_tai_TS754_ft",
                                   "cas_tai_TS754_kt", "dt_TS754_den_nguong_s",
                                   "dt_TS754_den_cham_banh_s",
                                   "alt_tai_cham_banh_ft")},
        }

    stt_min = min(c["stt"] for c in arr)
    stt_max = max(c["stt"] for c in arr)
    dt_thr = [chuyen[c["callsign"]]["do_kiem"]["dt_TS754_den_nguong_s"] for c in arr]
    dt_cb = [chuyen[c["callsign"]]["do_kiem"]["dt_TS754_den_cham_banh_s"] for c in arr]
    if any(x is None for x in dt_cb):
        raise SystemExit("[LOI] khong do duoc dt TS754 -> cham banh (TS25RTD)")
    am = [c for c, v in chuyen.items() if v["t_spawn_s"] < -0.001]
    out = {
        "ten": TEN, "gian_cach_s": GIAN_CACH_S, "T_base_s": T_base,
        "phuong_phap": ("mo phong headless that, performance_model=bada, mau 0,25 s, "
                        "noi suy parabol tren d^2; moi to hop mot tien trinh rieng"),
        "so_chuyen_den": len(arr), "so_to_hop_do": len(nhom),
        "khe_den_TSN": [c["stt"] for c in arr],
        "to_hop": kq, "chuyen": chuyen, "t_spawn_am": am,
        "t_TS754_dau_s": round(T_base + (stt_min - 1) * GIAN_CACH_S, 2),
        "t_TS754_cuoi_s": round(T_base + (stt_max - 1) * GIAN_CACH_S, 2),
        # Trung binh dt TS754 -> nguong, dung lam moc chay da cho cac chuyen DI
        # KHONG con chuyen DEN cung khe (sau khi chia, 7/19 chuyen di cua TSN roi
        # vao tinh huong nay). Gia tri TAT DINH, do tu chinh mo phong.
        "dt_TS754_den_nguong_trung_binh_s": round(sum(dt_thr) / len(dt_thr), 2),
        "dt_TS754_den_nguong_min_s": round(min(dt_thr), 2),
        "dt_TS754_den_nguong_max_s": round(max(dt_thr), 2),
        # Tu 28/12/2026 bo sinh dung MOC CHAM BANH (TS25RTD) chu khong dung moc
        # NGUONG: chuoi MOVE mat dat bat dau tai TS25RTD, do toi nguong roi dat
        # MOVE tai TS25RTD la lech san 400 m.
        "dt_TS754_den_cham_banh_trung_binh_s": round(sum(dt_cb) / len(dt_cb), 2),
        "dt_TS754_den_cham_banh_min_s": round(min(dt_cb), 2),
        "dt_TS754_den_cham_banh_max_s": round(max(dt_cb), 2),
        "chenh_nguong_cham_banh_s": round(sum(dt_cb) / len(dt_cb)
                                          - sum(dt_thr) / len(dt_thr), 2),
    }
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    print(f"\nT_base = {T_base:.0f} s | TS754 khe {stt_min} o "
          f"{out['t_TS754_dau_s']:.0f} s, khe {stt_max} o "
          f"{out['t_TS754_cuoi_s']:.0f} s ({out['t_TS754_cuoi_s'] / 60:.1f} phut)")
    print(f"dt TS754 -> nguong: {min(dt_thr):.2f} .. {max(dt_thr):.2f} s "
          f"(tb {sum(dt_thr) / len(dt_thr):.2f})")
    print(f"t_spawn am: {am if am else 'khong co'}")
    print(f"Da ghi {os.path.basename(OUT)}")


if __name__ == "__main__":
    main()
