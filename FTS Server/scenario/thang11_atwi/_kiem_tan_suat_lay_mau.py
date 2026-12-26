"""Phep kiem TAN SUAT LAY MAU: 30 s co cho cung ket qua ATWI nhu 10 s khong?

    PYTHONUTF8=1 PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe \
        "FTS Server/scenario/thang11_atwi/_kiem_tan_suat_lay_mau.py" \
        --ten TOANQUOC-PEAK-20261129 --goc 2026-11-29T00:00:00Z

VI SAO KHONG PHAI CHAY LAI MO PHONG
-----------------------------------
Bo chay headless lay mau tai cac moc la BOI cua `dt_log` tinh tu 0, nen luoi
30 s la TAP CON DUNG cua luoi 10 s (0, 30, 60... nam trong 0, 10, 20, 30...).
Vi vay vet bay 30 s duoc suy TRUC TIEP tu vet 10 s bang cach lay moi mau thu
ba — khong can chay lai mo phong, va phep so sanh co lap duoc dung MOT bien
(tan suat lay mau), khong lan them khac biet cua lan chay thu hai.

Khac biet con lai da biet: bo chay thu don tau hoan tat nhiem vu tai moi moc
lay mau, nen chay THAT o 30 s se de tau nan lai lau hon toi 20 s. Phep kiem
nay KHONG do phan do — no do dung anh huong cua tan suat len con so ATWI.

TIEU CHI (do nguoi dieu phoi dat, khong tu noi):
  * lech ATWI (diem phan tram tuyet doi) va lech so lan CHUYEN GIAO PHAN KHU
    — dai luong nhay nhat — deu phai duoi 5 %.
  * Truot thi GIU 10 s.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
FTS = HERE.parent.parent
GOC = FTS.parent
PY = GOC / ".venv" / "Scripts" / "python.exe"
CONG_CU = FTS / "tools" / "tinh_atwi_moi_co_so.py"
NGUONG_PC = 5.0


def subsample(vet: dict, buoc: int) -> dict:
    """Giu mau co `t` chia het cho `buoc` — luoi 30 s la tap con cua luoi 10 s."""
    ra = {}
    for acid, ms in vet.items():
        giu = [m for m in ms if abs(m[0] / buoc - round(m[0] / buoc)) < 1e-9]
        if giu:
            ra[acid] = giu
    return ra


def chay_atwi(track: Path, thu_muc: Path, goc: str, cua_so: float) -> dict:
    thu_muc.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    t0 = time.perf_counter()
    pr = subprocess.run(
        [str(PY), str(CONG_CU), "--track", str(track),
         "--thoi-diem-goc", goc, "--cua-so", str(cua_so),
         "--thu-muc-ket-qua", str(thu_muc), "--xoa-ban-ghi"],
        cwd=str(GOC), env=env, capture_output=True, text=True, encoding="utf-8",
        errors="replace")
    wall = time.perf_counter() - t0
    return {"wall_s": round(wall, 1), "ma_thoat": pr.returncode,
            "stdout_duoi": (pr.stdout or "")[-3000:],
            "stderr_duoi": (pr.stderr or "")[-3000:]}


def doc_tom_tat(thu_muc: Path) -> dict:
    p = thu_muc / "atwi_summary_all_units.csv"
    if not p.exists():
        return {}
    with open(p, encoding="utf-8-sig", newline="") as f:
        return {r["don_vi"]: r for r in csv.DictReader(f)}


def doc_thanh_phan(thu_muc: Path) -> dict:
    p = thu_muc / "atwi_chi_so_thanh_phan.json"
    if not p.exists():
        return {}
    return json.loads(p.read_text(encoding="utf-8"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ten", required=True)
    ap.add_argument("--goc", required=True, help="vi du 2026-11-29T00:00:00Z")
    ap.add_argument("--cua-so", type=float, default=300.0)
    ap.add_argument("--buoc-tho", type=int, default=30)
    a = ap.parse_args()

    p_tr = HERE / f"{a.ten}.track.json"
    if not p_tr.exists():
        raise SystemExit(f"KHONG CO {p_tr}")
    vet = json.loads(p_tr.read_text(encoding="utf-8"))
    n10 = sum(len(v) for v in vet.values())

    tho = subsample(vet, a.buoc_tho)
    n30 = sum(len(v) for v in tho.values())
    p_tho = HERE / f"{a.ten}.s{a.buoc_tho}.track.json"
    p_tho.write_text(json.dumps(tho, separators=(",", ":")), encoding="utf-8",
                     newline="\n")
    print(f"Vet 10 s : {len(vet):,} tau · {n10:,} mau · "
          f"{p_tr.stat().st_size / 1048576:.1f} MB")
    print(f"Vet {a.buoc_tho} s : {len(tho):,} tau · {n30:,} mau · "
          f"{p_tho.stat().st_size / 1048576:.1f} MB  "
          f"(= {n30 / n10 * 100:.1f}% so mau)")

    base = HERE / "_kiem_tan_suat"
    print(f"\nTinh ATWI cho vet 10 s ...", flush=True)
    r10 = chay_atwi(p_tr, base / "s10", a.goc, a.cua_so)
    print(f"  wall {r10['wall_s']:,.1f} s · ma_thoat {r10['ma_thoat']}", flush=True)
    print(f"Tinh ATWI cho vet {a.buoc_tho} s ...", flush=True)
    r30 = chay_atwi(p_tho, base / f"s{a.buoc_tho}", a.goc, a.cua_so)
    print(f"  wall {r30['wall_s']:,.1f} s · ma_thoat {r30['ma_thoat']}", flush=True)

    if r10["ma_thoat"] != 0:
        print("\nATWI 10 s LOI:\n" + r10["stdout_duoi"][-2000:] + "\n" + r10["stderr_duoi"][-1500:])
    if r30["ma_thoat"] != 0:
        print(f"\nATWI {a.buoc_tho} s LOI:\n" + r30["stdout_duoi"][-2000:] + "\n" + r30["stderr_duoi"][-1500:])

    t10, t30 = doc_tom_tat(base / "s10"), doc_tom_tat(base / f"s{a.buoc_tho}")
    c10, c30 = doc_thanh_phan(base / "s10"), doc_thanh_phan(base / f"s{a.buoc_tho}")

    hang = []
    for dv in sorted(set(t10) | set(t30)):
        A, B = t10.get(dv), t30.get(dv)
        if not A or not B:
            hang.append({"don_vi": dv, "thieu_o_mot_ben": True})
            continue
        r = {"don_vi": dv, "loai": A["loai"]}
        for c in ("ATWI_mean", "ATWI_p95", "ATWI_max"):
            try:
                x, y = float(A[c]), float(B[c])
            except (ValueError, KeyError):
                continue
            r[f"{c}_10s"], r[f"{c}_{a.buoc_tho}s"] = x, y
            r[f"{c}_lech_diem"] = round(y - x, 3)
            r[f"{c}_lech_pc"] = round(abs(y - x) / x * 100, 2) if x else None
        hang.append(r)

    # chuyen giao phan khu — dai luong nhay nhat
    cg = []
    tp10, tp30 = c10.get("don_vi") or {}, c30.get("don_vi") or {}
    for dv in sorted(set(tp10) | set(tp30)):
        a1 = (tp10.get(dv) or {}).get("so_lan_chuyen_giao_phan_khu_vao_co_so")
        b1 = (tp30.get(dv) or {}).get("so_lan_chuyen_giao_phan_khu_vao_co_so")
        if a1 is None and b1 is None:
            continue
        a1, b1 = a1 or 0, b1 or 0
        cg.append({"don_vi": dv, "chuyen_giao_10s": a1,
                   f"chuyen_giao_{a.buoc_tho}s": b1,
                   "lech": b1 - a1,
                   "lech_pc": round(abs(b1 - a1) / a1 * 100, 2) if a1 else None})
    # Chuyen giao GIUA cac phan khu cua moi ACC — dai luong nhay nhat.
    for acc in sorted(set(c10.get("acc") or {}) | set(c30.get("acc") or {})):
        a1 = ((c10.get("acc") or {}).get(acc) or {}).get(
            "so_lan_chuyen_giao_giua_cac_phan_khu", 0)
        b1 = ((c30.get("acc") or {}).get(acc) or {}).get(
            "so_lan_chuyen_giao_giua_cac_phan_khu", 0)
        cg.append({"don_vi": f"{acc} (giua cac phan khu)", "chuyen_giao_10s": a1,
                   f"chuyen_giao_{a.buoc_tho}s": b1, "lech": b1 - a1,
                   "lech_pc": round(abs(b1 - a1) / a1 * 100, 2) if a1 else None})

    lech_atwi = [r["ATWI_mean_lech_pc"] for r in hang
                 if r.get("ATWI_mean_lech_pc") is not None]
    lech_cg = [r["lech_pc"] for r in cg if r["lech_pc"] is not None]
    kq = {
        "ten": a.ten, "cua_so_s": a.cua_so, "buoc_tho_s": a.buoc_tho,
        "nguong_dat_pc": NGUONG_PC,
        "so_mau": {"s10": n10, f"s{a.buoc_tho}": n30,
                   "ty_le_pc": round(n30 / n10 * 100, 2)},
        "thoi_gian_tinh_atwi": {"s10_wall_s": r10["wall_s"],
                                f"s{a.buoc_tho}_wall_s": r30["wall_s"],
                                "ty_le_nhanh_hon": (round(r10["wall_s"] / r30["wall_s"], 2)
                                                    if r30["wall_s"] else None)},
        "lech_ATWI_mean_pc": {
            "lon_nhat": round(max(lech_atwi), 2) if lech_atwi else None,
            "trung_binh": round(sum(lech_atwi) / len(lech_atwi), 2) if lech_atwi else None,
            "so_don_vi_vuot_nguong": sum(1 for x in lech_atwi if x > NGUONG_PC),
        },
        "lech_chuyen_giao_pc": {
            "lon_nhat": round(max(lech_cg), 2) if lech_cg else None,
            "trung_binh": round(sum(lech_cg) / len(lech_cg), 2) if lech_cg else None,
            "so_don_vi_vuot_nguong": sum(1 for x in lech_cg if x > NGUONG_PC),
        },
        "theo_don_vi": hang,
        "chuyen_giao_theo_don_vi": cg,
    }
    dat = (kq["lech_ATWI_mean_pc"]["so_don_vi_vuot_nguong"] == 0
           and kq["lech_chuyen_giao_pc"]["so_don_vi_vuot_nguong"] == 0
           and r10["ma_thoat"] == 0 and r30["ma_thoat"] == 0)
    kq["ket_luan"] = ("DUNG DUOC 30 s" if dat else f"GIU 10 s")
    (HERE / f"{a.ten}.kiem_tan_suat.json").write_text(
        json.dumps(kq, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")

    print(f"\n{'don vi':26s} {'ATWI_mean 10s':>14s} {'30s':>8s} {'lech d':>8s} {'lech %':>8s}")
    for r in hang:
        if r.get("thieu_o_mot_ben") or "ATWI_mean_10s" not in r:
            continue
        print(f"{r['don_vi']:26s} {r['ATWI_mean_10s']:14.2f} "
              f"{r[f'ATWI_mean_{a.buoc_tho}s']:8.2f} "
              f"{r['ATWI_mean_lech_diem']:8.2f} "
              f"{(r['ATWI_mean_lech_pc'] if r['ATWI_mean_lech_pc'] is not None else -1):8.2f}")
    print(f"\n{'don vi':26s} {'chuyen giao 10s':>16s} {'30s':>8s} {'lech':>7s} {'lech %':>8s}")
    for r in cg:
        print(f"{r['don_vi']:26s} {r['chuyen_giao_10s']:16d} "
              f"{r[f'chuyen_giao_{a.buoc_tho}s']:8d} {r['lech']:7d} "
              f"{(r['lech_pc'] if r['lech_pc'] is not None else -1):8.2f}")

    print(f"\nLech ATWI_mean      : lon nhat {kq['lech_ATWI_mean_pc']['lon_nhat']}% · "
          f"vuot nguong {kq['lech_ATWI_mean_pc']['so_don_vi_vuot_nguong']} don vi")
    print(f"Lech chuyen giao    : lon nhat {kq['lech_chuyen_giao_pc']['lon_nhat']}% · "
          f"vuot nguong {kq['lech_chuyen_giao_pc']['so_don_vi_vuot_nguong']} don vi")
    print(f"Thoi gian tinh ATWI : 10 s -> {r10['wall_s']:,.1f} s · "
          f"{a.buoc_tho} s -> {r30['wall_s']:,.1f} s "
          f"(nhanh hon {kq['thoi_gian_tinh_atwi']['ty_le_nhanh_hon']}x)")
    print(f"KET LUAN            : {kq['ket_luan']}")


if __name__ == "__main__":
    main()
