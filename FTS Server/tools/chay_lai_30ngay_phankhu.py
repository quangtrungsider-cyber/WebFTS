"""Tinh lai ATWI 30 ngay thang 11/2026 CO tach phan khu TMC/ARR.

    PYTHONUTF8=1 PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe \
        "FTS Server/tools/chay_lai_30ngay_phankhu.py" --song-song 6

KHONG chay lai mo phong: 30 tep `.track.json` da co san trong
`FTS Server/scenario/thang11_atwi/`. Chi goi lai `tinh_atwi_moi_co_so.py`.

GHI VAO THU MUC MOI `results/atwi_thang11_phankhu/`, KHONG de len
`results/atwi_thang11/`. Ly do: ban bao cao Tong giam doc hien tai dang dung
thu muc cu va van nop duoc; de len la mat kha nang tai lap no, trong khi ket
qua moi chua ai duyet.

THAM SO chay lay nguyen tu `atwi_chi_so_thanh_phan.json` cua lan chay cu —
doc tu du lieu, KHONG go tay. Lech mot tham so la hai bo ket qua khong so
sanh duoc voi nhau nua.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent.parent
VET_BAY = GOC / "FTS Server" / "scenario" / "thang11_atwi"
CU = GOC / "results" / "atwi_thang11"
MOI = GOC / "results" / "atwi_thang11_phankhu"
BO_TINH = GOC / "FTS Server" / "tools" / "tinh_atwi_moi_co_so.py"


def ngay_co() -> list[str]:
    return sorted(d.name for d in CU.iterdir()
                  if d.is_dir() and re.fullmatch(r"\d{4}-\d{2}-\d{2}", d.name)
                  and (d / "atwi_chi_so_thanh_phan.json").exists())


def tham_so_cu(ngay: str) -> list[str]:
    """Doc lai DUNG tham so lan chay truoc, de hai bo ket qua so sanh duoc."""
    j = json.loads((CU / ngay / "atwi_chi_so_thanh_phan.json").read_text(encoding="utf-8"))
    t = j.get("tham_so") or {}
    ra = [
        "--track", j["tep_vet_bay"],
        "--thoi-diem-goc", j["thoi_diem_goc_UTC"],
        "--bo-vung-troi", str(t["bo_vung_troi"]),
        "--nguon-ctr", str(t["nguon_ctr"]),
        "--uu-tien", str(t["uu_tien"]),
        "--cat-nm", str(t["cat_nm"]),
        "--ban-kinh-thay-the-nm", str(t["ban_kinh_thay_the_nm"]),
        "--tran-thay-the-ft", str(t["tran_thay_the_ft"]),
    ]
    for ten, khoa in (("--dich-vu-app", "dich_vu_app"),
                      ("--phan-khu-tiep-can", "phan_khu_tiep_can")):
        v = t.get(khoa)
        if isinstance(v, list):
            for x in v:
                ra += [ten, str(x)]
        elif v:
            ra += [ten, str(v)]
    return ra


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--song-song", type=int, default=6)
    p.add_argument("--chi", type=int, default=0, help="chi chay N ngay dau (thu)")
    a = p.parse_args()

    ds = ngay_co()
    if a.chi:
        ds = ds[:a.chi]
    MOI.mkdir(parents=True, exist_ok=True)
    nhat_ky = MOI / "_nhat_ky"
    nhat_ky.mkdir(exist_ok=True)

    print(f"Tinh lai {len(ds)} ngay, song song {a.song_song}")
    print(f"Ghi vao: {MOI}")
    t0 = time.time()
    dang_chay: list[tuple[str, subprocess.Popen, object]] = []
    xong, hong = [], []
    cho = list(ds)

    while cho or dang_chay:
        while cho and len(dang_chay) < a.song_song:
            ngay = cho.pop(0)
            ra = MOI / ngay
            ra.mkdir(exist_ok=True)
            lg = open(nhat_ky / f"{ngay}.log", "w", encoding="utf-8")
            lenh = [sys.executable, str(BO_TINH), *tham_so_cu(ngay),
                    "--thu-muc-ket-qua", str(ra),
                    "--tach-phan-khu-app"]
            pr = subprocess.Popen(lenh, cwd=str(GOC), stdout=lg,
                                  stderr=subprocess.STDOUT)
            dang_chay.append((ngay, pr, lg))
            print(f"  [{len(xong)+len(hong)+len(dang_chay)}/{len(ds)}] bat dau {ngay}")

        time.sleep(2)
        con = []
        for ngay, pr, lg in dang_chay:
            if pr.poll() is None:
                con.append((ngay, pr, lg))
                continue
            lg.close()
            if pr.returncode == 0:
                xong.append(ngay)
            else:
                hong.append(ngay)
                print(f"  !! {ngay} HONG (ma {pr.returncode}), xem "
                      f"{nhat_ky / (ngay + '.log')}")
        dang_chay = con

    phut = (time.time() - t0) / 60
    print(f"\nXong {len(xong)}/{len(ds)} ngay trong {phut:.1f} phut")
    if hong:
        print(f"HONG {len(hong)} ngay: {', '.join(hong)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
