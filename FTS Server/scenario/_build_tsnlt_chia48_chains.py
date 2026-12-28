"""Dung chuoi diem bay cho nhanh VVTS cua TSNLT-25-23-CHIA48.

TAI DUNG NGUYEN bo dung chuoi da kiem chung cua lan 96 chuyen
(_build_tsnlt_chains.py) -- cung hinh hoc, cung tran FL110, cung cac phep kiem
(tach tim 25L/25R, nhanh khoi dau theo HINH HOC, dien nguoc alt/spd, diem chay
xa sau cham banh). Chi DOI hai duong dan: ho so luat vao va tep chuoi ra.

Lam the nay thay vi chep lai ma nguon vi moi bay cua engine da duoc xu ly tuong
minh trong tep goc; chep lai la tao ra hai ban co the lech nhau.

Dau vao : tsnlt_chia48_25_23_rules.json
Dau ra  : tsnlt_chia48_chains.json
"""
from __future__ import annotations

import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import _build_tsnlt_chains as B  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))

B.RULES = os.path.join(HERE, "tsnlt_chia48_25_23_rules.json")
B.OUT = os.path.join(HERE, "tsnlt_chia48_chains.json")

if __name__ == "__main__":
    print(f"Ho so luat : {os.path.basename(B.RULES)}")
    print(f"Tep chuoi  : {os.path.basename(B.OUT)}")
    B.main()
