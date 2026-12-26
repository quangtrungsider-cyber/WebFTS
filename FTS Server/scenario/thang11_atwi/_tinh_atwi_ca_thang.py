"""Tinh ATWI cho tung ngay da co vet bay — goi `tinh_atwi_moi_co_so.py`.

    PYTHONUTF8=1 PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe \
        "FTS Server/scenario/thang11_atwi/_tinh_atwi_ca_thang.py"

Moi ngay ghi vao `results/atwi_thang11/<YYYY-MM-DD>/`. Khong tinh lai ngay da
co ket qua (tru khi `--tinh-lai`).

Chay LAN LUOT mot ngay mot (may nay dong thoi la may production — yeu cau cua
nguoi dung trong de bai: "Chay lan luot, khong chay song song").
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
FTS = HERE.parent.parent
GOC = FTS.parent
PY = GOC / ".venv" / "Scripts" / "python.exe"
CONG_CU = FTS / "tools" / "tinh_atwi_moi_co_so.py"
KQ = GOC / "results" / "atwi_thang11"


def ngay_cua(ten: str) -> str | None:
    m = re.search(r"(\d{4})(\d{2})(\d{2})$", ten)
    return f"{m.group(1)}-{m.group(2)}-{m.group(3)}" if m else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cua-so", type=float, default=300.0)
    ap.add_argument("--hau-to-vet", default="",
                    help="vi du 's30' de dung vet da thua mau")
    ap.add_argument("--tinh-lai", action="store_true")
    ap.add_argument("--ten", action="append")
    a = ap.parse_args()

    hau = f".{a.hau_to_vet}" if a.hau_to_vet else ""
    vets = sorted(HERE.glob(f"TOANQUOC-*{hau}.track.json"))
    if a.ten:
        vets = [p for p in vets if any(t in p.name for t in a.ten)]
    if not vets:
        raise SystemExit(f"KHONG CO vet bay '*{hau}.track.json' trong {HERE}")

    KQ.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    ds = []
    t_all = time.time()
    for i, p in enumerate(vets, 1):
        ten = p.name.split(".")[0]
        d = ngay_cua(ten)
        if not d:
            print(f"  BO QUA {p.name}: khong doc duoc ngay tu ten")
            continue
        ra = KQ / d
        if ra.exists() and (ra / "atwi_summary_all_units.csv").exists() and not a.tinh_lai:
            print(f"[{i}/{len(vets)}] {d}: DA CO, bo qua")
            continue
        ra.mkdir(parents=True, exist_ok=True)
        print(f"[{i}/{len(vets)}] {d}: dang tinh ({p.stat().st_size / 1048576:.0f} MB) ...",
              flush=True)
        t0 = time.time()
        pr = subprocess.run(
            [str(PY), str(CONG_CU), "--track", str(p),
             "--thoi-diem-goc", f"{d}T00:00:00Z", "--cua-so", str(a.cua_so),
             "--thu-muc-ket-qua", str(ra), "--xoa-ban-ghi"],
            cwd=str(GOC), env=env, capture_output=True, text=True,
            encoding="utf-8", errors="replace")
        wall = time.time() - t0
        ok = pr.returncode == 0 and (ra / "atwi_summary_all_units.csv").exists()
        ds.append({"ngay": d, "ten": ten, "wall_s": round(wall, 1),
                   "ma_thoat": pr.returncode, "dat": ok})
        print(f"      {'XONG' if ok else 'LOI'} trong {wall / 60:.1f} phut", flush=True)
        if not ok:
            print((pr.stdout or "")[-2500:])
            print((pr.stderr or "")[-2000:])
    tong = time.time() - t_all
    (KQ / "_nhat_ky_tinh.json").write_text(
        json.dumps({"so_ngay": len(ds), "wall_tong_s": round(tong, 1),
                    "ngay": ds}, ensure_ascii=False, indent=1),
        encoding="utf-8", newline="\n")
    print(f"\nTONG {len(ds)} ngay trong {tong / 60:.1f} phut")
    loi = [x for x in ds if not x["dat"]]
    print(f"  loi: {len(loi)}" + (f" -> {[x['ngay'] for x in loi]}" if loi else ""))


if __name__ == "__main__":
    main()
