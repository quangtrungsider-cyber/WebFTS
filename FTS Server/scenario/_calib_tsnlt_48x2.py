"""Hieu chuan MOC CHAM BANH cua TSNLT-25-23-48X2 (buoc 4/7).

TAI DUNG NGUYEN bo hieu chuan cua nhanh CHIA48 (`_calib_tsnlt_chia48.py`) --
cung phep do, cung ba bay da tra gia (ngoai suy chu khong noi suy; cong don chu
khong ghi de; dau cua t_td va t_spawn nguoc nhau). Chi doi bon duong dan va pham
vi hieu chinh. Lam the nay thay vi chep lai ma nguon vi chep la tao ra hai ban
co the lech nhau.

PHAM VI
-------
Chi hieu chinh 24 chuyen den cua VVTS (doi `t_td`). 24 chuyen den cua VVLT duoc
nhap NGUYEN VAN tu VVLT-48CHUYEN-LT754-23R23L.scn nen chi DO va ghi lai, khong
sua -- giong het nguyen tac cua nhanh CHIA48. Kich ban nay KHONG co truong hop
nhu HVN307 (khong chuyen LT nao duoc dung lai lo trinh), nen khong co doi tuong
`t_spawn` nao.

Dau vao : Kich_ban_TSN-LT_NEW/TSNLT-25-23-48X2.scn + TSNLT-25-23-48X2.track.json
Dau ra  : TSNLT-25-23-48X2.calib.json
Chay lai: sinh -> kiem chung (co mo phong) -> hieu chuan -> sinh lai -> kiem chung
"""
from __future__ import annotations

import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import _calib_tsnlt_chia48 as C  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
TEN = "TSNLT-25-23-48X2"


def main():
    # Tro bo hieu chuan sang bo tep cua kich ban nay.
    C.TEN = TEN
    C.SCN = os.path.join(HERE, "Kich_ban_TSN-LT_NEW", f"{TEN}.scn")
    C.TRACK = os.path.join(HERE, f"{TEN}.track.json")
    C.RULES = os.path.join(HERE, "tsnlt_48x2_25_23_rules.json")
    C.OUT = os.path.join(HERE, f"{TEN}.calib.json")
    # Nhanh VVLT cua kich ban nay GIU NGUYEN callsign khong hau to 'T', nen CO
    # MOT chuyen ten dung bang 'HVN307' -- nhung do la chuyen cua Long Thanh,
    # nhap nguyen van tu VVLT-48CHUYEN-LT754-23R23L.scn. Khong de bo hieu chuan
    # cua CHIA48 nhan nham no la chuyen duoc keo dai lo trinh.
    C.ACID_HIEU_CHINH_SPAWN = set()
    print(f"Kich ban : {TEN}")
    print(f"Tep calib: {os.path.basename(C.OUT)}")
    C.main()

    # Kich ban nay khong co doi tuong `t_spawn` -- neu co thi la dau hieu bo
    # hieu chuan dang hieu nham pham vi, phai dung lai de xem.
    cb = json.load(open(C.OUT, encoding="utf-8"))
    la = sorted(a for a, x in cb["hieu_chinh"].items() if x["doi_tuong"] != "t_td")
    if la:
        raise SystemExit(f"[LOI] {len(la)} chuyen duoc hieu chinh `t_spawn` nhung "
                         f"kich ban 48X2 khong co truong hop do: {la}")


if __name__ == "__main__":
    main()
