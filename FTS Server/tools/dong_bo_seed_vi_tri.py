"""Dong bo anh chup vi tri truc du phong tu cau hinh that.

    PYTHONUTF8=1 .venv/Scripts/python.exe "FTS Server/tools/dong_bo_seed_vi_tri.py"

NGUON  : FTS Server/data/atwi_positions.json      (cau hinh THAT, co trong git)
DICH   : WebATM/server/atwi_positions_seed.json   (anh chup du phong)

VI SAO CAN TEP NAY
------------------
`atwi_api._seed_positions()` tra ve vi tri truc khi `atwi_positions.json` vang
mat. Truoc 27/12/2026 ham do la ~110 dong VIET TAY, phu dung 6 san bay va 30 vi
tri — trong khi cau hinh that da len **84 vi tri / 23 co so**. Seed lech han:
thieu `RUNWAY_VISUAL_SCAN`, thieu to chuc lai Cat Bi/Van Don, thieu cap EC/PLC
o 15 co so, con khai Dien Bien 5 vi tri nhu cang quoc te.

Goc re khong phai ai luoi, ma la **hai ban sao cua cung mot du lieu**: sua mot
ben thi khong ai nho sua ben kia. Cach chua duy nhat ben vung la sinh mot ben
tu ben kia, roi dat mot phep kiem khoa hai ben bang nhau —
`tests/test_atwi_seed_vi_tri.py`. Lech la test do, khong cho ai quen duoc.

BO HAI TRUONG THOI GIAN: `createdAt`/`updatedAt` doi moi lan ghi tep ma khong
thuoc ve dinh nghia vi tri truc. De lai thi test hong vo co.
"""
from __future__ import annotations

import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                    "..", ".."))
NGUON = os.path.join(REPO, "FTS Server", "data", "atwi_positions.json")
DICH = os.path.join(REPO, "WebATM", "server", "atwi_positions_seed.json")
BO_TRUONG = ("createdAt", "updatedAt")


def anh_chup(ds: list[dict]) -> list[dict]:
    return [{k: v for k, v in p.items() if k not in BO_TRUONG} for p in ds]


def main() -> int:
    cfg = json.load(open(NGUON, encoding="utf-8"))
    moi = anh_chup(cfg)

    cu = None
    if os.path.exists(DICH):
        try:
            cu = json.load(open(DICH, encoding="utf-8"))
        except Exception:
            cu = None

    if cu == moi:
        print(f"Da dong bo san — {len(moi)} vi tri, khong co gi de ghi.")
        return 0

    json.dump(moi, open(DICH, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    import collections
    c = collections.Counter(p["icao"] for p in moi)
    nguoi = collections.Counter()
    for p in moi:
        nguoi[p["icao"]] += int(p.get("atcoCount", 1))
    print(f"Da ghi {DICH}")
    print(f"  {len(moi)} vi tri | {sum(nguoi.values())} KSVKL | {len(c)} co so")
    if cu is not None:
        them = {p["id"] for p in moi} - {p["id"] for p in cu}
        bot = {p["id"] for p in cu} - {p["id"] for p in moi}
        if them:
            print(f"  + them {len(them)}: {', '.join(sorted(them)[:6])}"
                  + (" ..." if len(them) > 6 else ""))
        if bot:
            print(f"  - bot  {len(bot)}: {', '.join(sorted(bot)[:6])}"
                  + (" ..." if len(bot) > 6 else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
