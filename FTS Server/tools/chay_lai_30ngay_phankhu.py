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

# `CU`/`MOI` suy tu vi tri CHINH TEP NAY, nen chi dung duoc o cay co san ca
# `results/` lan 1,4 GB `.track.json` — ca hai deu gitignore. Chay tu mot
# worktree thi khong co, trong khi `BO_TINH` o worktree moi la ban dang can
# kiem. Vi vay `--cu`/`--ra` cho phep tro sang cay khac; mac dinh giu nguyen.
#
# `--vet-bay` thi CAN, du `tham_so_cu()` da doc truong `tep_vet_bay` cua lan chay
# cu: truong do KHONG nhat quan. Do 30/12/2026 tren chinh bo ket qua thang 11 —
# `2026-11-29` ghi duong dan TUYET DOI con `2026-11-01` ghi TUONG DOI
# (`FTS Server\scenario\thang11_atwi\TOANQUOC-DAY-20261101.track.json`). Chay tu
# cay khac thi duong dan tuong doi tro vao hu vo. Nen: dung duong dan cu neu no
# TON TAI, con khong thi ghep lai tu `--vet-bay` + ten tep.


def ngay_co(cu: Path) -> list[str]:
    return sorted(d.name for d in cu.iterdir()
                  if d.is_dir() and re.fullmatch(r"\d{4}-\d{2}-\d{2}", d.name)
                  and (d / "atwi_chi_so_thanh_phan.json").exists())


def duong_track(ghi: str, vet_bay: Path | None) -> str:
    """Duong dan track dung duoc tu cay DANG CHAY.

    `tep_vet_bay` trong ket qua cu khong nhat quan (xem ghi chu dau tep), nen
    phai tu phan giai lai thay vi tin no.
    """
    p = Path(ghi)
    if p.is_file():
        return str(p)
    ghep = (vet_bay or VET_BAY) / p.name
    if ghep.is_file():
        return str(ghep)
    raise SystemExit(
        f"khong tim thay track: ghi trong ket qua cu la {ghi!r}, da thu ca "
        f"{ghep}. Dung --vet-bay de tro dung thu muc chua 30 tep .track.json.")


def tham_so_cu(ngay: str, cu: Path | None = None,
               vet_bay: Path | None = None) -> list[str]:
    """Doc lai DUNG tham so lan chay truoc, de hai bo ket qua so sanh duoc."""
    j = json.loads(((cu or CU) / ngay / "atwi_chi_so_thanh_phan.json")
                   .read_text(encoding="utf-8"))
    t = j.get("tham_so") or {}
    ra = [
        "--track", duong_track(j["tep_vet_bay"], vet_bay),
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
    p.add_argument("--cu", default=str(CU),
                   help="thu muc ket qua LAN CHAY CU (lay danh sach ngay + "
                        "tham so). Mac dinh: results/atwi_thang11 cua chinh "
                        "cay chua tep nay.")
    p.add_argument("--vet-bay", dest="vet_bay", default=str(VET_BAY),
                   help="thu muc chua 30 tep .track.json (dung khi duong dan "
                        "ghi trong ket qua cu khong con dung)")
    p.add_argument("--ra", default=str(MOI),
                   help="thu muc ghi ket qua MOI (mac dinh "
                        "results/atwi_thang11_phankhu)")
    a = p.parse_args()

    cu, moi, vb = Path(a.cu), Path(a.ra), Path(a.vet_bay)
    if not cu.is_dir():
        sys.exit(f"THIEU thu muc ket qua cu: {cu}\n"
                 f"Dung --cu de tro sang cay co san results/atwi_thang11.")
    ds = ngay_co(cu)
    if a.chi:
        ds = ds[:a.chi]
    moi.mkdir(parents=True, exist_ok=True)
    nhat_ky = moi / "_nhat_ky"
    nhat_ky.mkdir(exist_ok=True)

    print(f"Tinh lai {len(ds)} ngay, song song {a.song_song}")
    print(f"Ghi vao: {moi}")
    t0 = time.time()
    dang_chay: list[tuple[str, subprocess.Popen, object]] = []
    xong, hong = [], []
    cho = list(ds)

    while cho or dang_chay:
        while cho and len(dang_chay) < a.song_song:
            ngay = cho.pop(0)
            ra = moi / ngay
            ra.mkdir(exist_ok=True)
            lg = open(nhat_ky / f"{ngay}.log", "w", encoding="utf-8")
            lenh = [sys.executable, str(BO_TINH), *tham_so_cu(ngay, cu, vb),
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
