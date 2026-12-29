"""Bo loc Safety Net tren ENGINE THAT — so bo dem truoc va sau khi bat loc.

22 test con lai chay tren ham thuan `phan_loai`. Tep nay di xa hon: dung engine
BlueSky that, tao tau bay that, roi doc CHINH cac bien ma `screenio.py` dung de
dung bo dem tren HUD (`confpairs`, `lospairs`, `inconf`). Day la phan duy nhat
chung minh duoc lop noi `WebftsCD.detect()` chay dung — loc mang `confpairs`,
dung lai `inconf`/`tcpamax` tu cac cap con lai.

KHONG CAN DUNG DICH VU PRODUCTION
`bs.init(mode="sim", detached=True)` chay engine TRONG TIEN TRINH va KHONG mo
cong 11000/11001, nen chay song song voi ban production dang phuc vu nguoi dung
that qua fts.vatmfts.com cung khong sao. Day cung la cach
`FTS Server/scenario/kiem_tra_moi_truong.py` va `tests/nlu_headless_harness.py`
van lam. Ghi chu du an noi "verify kich ban headless song song voi production la
xung dot cau truc" — dieu do dung voi che do SERVER (mo cong), KHONG dung voi
`detached`.

BA CAI BAY DA MAC, de nguoi sau khoi mat thoi gian nhu minh (28/12/2026):

1. PHAI BUOC DU NHIP CHO BO HEN GIO ASAS.
   `traffic.py:405` goi bo phat hien trong `if self.asastimer.readynext:` —
   tuc theo nhip ASAS (1 giay mo phong), khong phai moi buoc. Buoc 3 nhip
   (~0,15 giay) thi `detect()` KHONG CHAY LAN NAO va moi so dem deu bang 0,
   trong khi hai tau bay dang mat phan cach ro rang.
   DAU HIEU NHAN BIET: `cd.rpz` con bang 5 NM. `update()` dat `rpz` thanh
   3 NM cho tau bay duoi FL160; thay 5 NM nghia la `update()` chua tung chay.

2. `bs.traf.cd` LA DOI TUONG `Proxy` cua co che `replaceable`.
   `type(bs.traf.cd).__name__` tra ve "Proxy" chu khong phai ten lop da chon.
   Hoi thang `ConflictDetection.selected().__name__`, y het `detection.py:101`.

3. DO CAO PHAI DU THAP DE TAI HIEN DUOC BAO GIA.
   Dat tau bay tiep can o 1 500 ft thi chenh cao voi tau bay duoi dat la
   1 468 ft, VUOT nguong phan cach doc 1 000 ft nen engine khong bao — kich
   ban khong tai hien duoc van de va phep thu thanh vo nghia. Tren chot that
   o ~1,3 NM thi tau bay o 400-700 ft, dung luc bao gia xay ra.

Chay trong TIEN TRINH CON vi `bs.init()` dung trang thai toan cuc.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
FTS = GOC / "FTS Server"

#: So nhip mo phong. Phai du de bo hen gio ASAS (1 giay mo phong) kich it nhat
#: mot lan — xem bay so 1 o dau tep.
SO_NHIP = 120

KICH_BAN = r'''
import os, sys, json
sys.path.insert(0, os.environ["FTS_DIR"])
sys.path.insert(0, os.path.join(os.environ["FTS_DIR"],
                                "bluesky", "plugins", "webfts_atc"))
import bluesky as bs
bs.init(mode="sim", detached=True)

FT_SANG_M = 0.3048
KT_SANG_MS = 0.514444
SO_NHIP = int(os.environ["SO_NHIP"])


def dung_canh():
    """Tau bay tiep can chot 25L vs tau bay DANG DO tren duong CHC 25L.

    Dung dung tinh huong trong anh man hinh nguoi dung gui 28/12/2026: panel
    CONFLICTS bao tau bay tiep can xung dot voi tau bay o mat dat.

    Toa do that: VVTS 25L o 10.823722 / 106.669547 (AIP AD 2.12), cao do
    nguong 9,8 m. Tau bay tiep can dat cach nguong ~1,3 NM tren truc, 700 ft.
    """
    bs.traf.reset()
    bs.traf.cre("HVN1265", "A321", 10.8300, 106.6920, 249.1,
                700 * FT_SANG_M, 140 * KT_SANG_MS)
    bs.traf.cre("VJC1282", "A320", 10.823722, 106.669547, 249.1,
                32 * FT_SANG_M, 0.0)
    bs.stack.stack("OP")
    bs.stack.process()
    for _ in range(SO_NHIP):
        bs.sim.step()
    cd = bs.traf.cd
    return {
        "conf": len(cd.confpairs), "los": len(cd.lospairs),
        "inconf": int(sum(bool(x) for x in cd.inconf)),
        # `rpz` la bang chung `update()` da chay: no dat 3 NM cho tau bay
        # duoi FL160. Con 5 NM nghia la bo phat hien chua chay lan nao.
        "rpz_nm": round(float(cd.rpz[0]) / 1852.0, 2),
    }


def ten_cd():
    from bluesky.traffic.asas import ConflictDetection
    return ConflictDetection.selected().__name__


bs.stack.stack("CDMETHOD STATEBASED")
bs.stack.process()
goc = dung_canh()
ten_goc = ten_cd()

from safety_net_cd import _dang_ky
_dang_ky()
sau = dung_canh()

print("KETQUA" + json.dumps({"goc": goc, "sau": sau,
                             "ten_goc": ten_goc, "ten_sau": ten_cd()}))
'''


def _chay() -> dict:
    moi = dict(os.environ, FTS_DIR=str(FTS), SO_NHIP=str(SO_NHIP),
               PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    r = subprocess.run([sys.executable, "-c", KICH_BAN], capture_output=True,
                       text=True, encoding="utf-8", errors="replace",
                       cwd=str(FTS), env=moi, timeout=900)
    for d in (r.stdout or "").splitlines():
        if d.startswith("KETQUA"):
            return json.loads(d[len("KETQUA"):])
    raise AssertionError(
        f"engine khong tra ket qua (ma thoat {r.returncode}).\n"
        f"--- stdout ---\n{(r.stdout or '')[-1500:]}\n"
        f"--- stderr ---\n{(r.stderr or '')[-1500:]}")


def test_engine_that_loc_duoc_bao_gia_tau_bay_mat_dat():
    """Truoc khi loc CO xung dot, sau khi loc HET — do tren engine that."""
    kq = _chay()

    # --- Phep thu co y nghia khong? ---------------------------------------
    # Ba khang dinh nay KHONG phai thu tuc: chung chan kieu "xanh gia" nguy
    # hiem nhat — bo loc trong co ve hoan hao vi bo phat hien chua he chay.
    assert kq["goc"]["rpz_nm"] == 3.0, (
        f"`update()` cua bo phat hien CHUA CHAY (rpz = {kq['goc']['rpz_nm']} NM, "
        f"dang le 3,0 NM duoi FL160) — co the SO_NHIP qua nho cho bo hen gio "
        f"ASAS. Moi so dem duoi day deu vo nghia neu khong sua cho nay.")
    assert kq["ten_goc"] == "StateBased", f"nen goc sai: {kq['ten_goc']}"
    assert kq["goc"]["conf"] > 0 and kq["goc"]["los"] > 0, (
        f"engine goc KHONG bao xung dot — kich ban khong tai hien duoc bao gia "
        f"nen phep thu vo nghia: {kq['goc']}")

    # --- Bo loc co duoc chon khong? ---------------------------------------
    assert kq["ten_sau"] == "WebftsCD", f"bo loc chua duoc chon: {kq['ten_sau']}"

    # --- Va no loc dung khong? --------------------------------------------
    assert kq["sau"]["conf"] == 0, (
        f"bo loc KHONG loai duoc cap tau-bay-bay / tau-bay-do: {kq['sau']}")
    assert kq["sau"]["los"] == 0, (
        f"`lospairs` chua duoc loc — bo dem Intrusions van doi len: {kq['sau']}")
    assert kq["sau"]["inconf"] == 0, (
        f"co `inconf` chua duoc dung lai tu cac cap con lai — tau bay van sang "
        f"do tren man hinh du da bi loai khoi bo dem: {kq['sau']}")
