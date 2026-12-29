"""§3.2, §3.3, §3.4 tren ENGINE THAT — ba canh con lai cua bo loc Safety Net.

`test_safety_net_engine_that.py` phu §3.1 (loc tau bay mat dat). Tep nay phu
ba muc con lai, cung cach: dung engine BlueSky that, dung canh bang TOA DO
THAT cua VVTS, so bo dem truoc va sau khi bat loc.

  §3.2  pheu uc che tiep can chot
  §3.3  ngoai le CHC song song 25L / 25R
  §3.4  luoi an toan duong CHC (RIMCAS) — ghi RIENG, khong cong vao bo dem

Ba cai bay cua do ga headless (nhip ASAS, doi tuong Proxy, do cao phai du
thap) da ghi o dau `test_safety_net_engine_that.py` — doc o do truoc khi sua
tep nay.

DIEM KHAC BIET QUAN TRONG cua §3.4: cap tau bay bi loai khoi `confpairs`
NHUNG phai xuat hien trong `runway_conflicts`. Neu chi kiem "conf == 0" thi
khong phan biet duoc "da ghi nhan dung cho" voi "bi nuot mat" — hai ket qua
rat khac nhau ve an toan.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parent.parent
FTS = GOC / "FTS Server"
SO_NHIP = 120

KICH_BAN = r'''
import os, sys, json, math
sys.path.insert(0, os.environ["FTS_DIR"])
sys.path.insert(0, os.path.join(os.environ["FTS_DIR"],
                                "bluesky", "plugins", "webfts_atc"))
import bluesky as bs
bs.init(mode="sim", detached=True)

FT, KT, NM = 0.3048, 0.514444, 1852.0
SO_NHIP = int(os.environ["SO_NHIP"])

from runway_geom import HinhHocCHC
H = HinhHocCHC()


def tren_truc(so, nm, lech_nm=0.0):
    """Diem tren truc tiep can cua CHC `so`, cach nguong `nm`, lech `lech_nm`.

    `nm` AM nghia la da qua nguong — dung de dat tau bay TREN duong CHC.
    """
    n = next(x for x in H.nguong if x.icao == "VVTS" and x.so_hieu == so)
    a = math.radians(n.brg_ha_canh)
    ux, uy = math.sin(a), math.cos(a)
    dx = -ux * nm * NM + uy * lech_nm * NM
    dy = -uy * nm * NM - ux * lech_nm * NM
    return (n.lat + math.degrees(dy / 6371000.0),
            n.lon + math.degrees(dx / (6371000.0 * math.cos(math.radians(n.lat)))),
            n.brg_ha_canh)


CANH = {
    # Hai tau bay tiep can ON DINH tren hai duong song song, cach nhau ~0,2 NM
    # ngang — thua trong ban kinh 3 NM mac dinh nen nen goc CHAC CHAN bao.
    "song_song": [("A", tren_truc("25L", 6.0), 1800, 160),
                  ("B", tren_truc("25R", 6.0), 1800, 158)],
    # Tiep can chot 1,0 NM + tau bay DANG DO tren chinh duong CHC do.
    "rimcas":    [("A", tren_truc("25L", 1.0), 350, 140),
                  ("B", tren_truc("25L", -0.3), 32, 0)],
    # Tiep can chot 2,0 NM / 600 ft + tau bay dang xa da tren duong KHAC.
    "pheu_chot": [("A", tren_truc("25L", 2.0), 600, 140),
                  ("B", tren_truc("25R", 0.2), 150, 150)],
}


def chay(ds):
    bs.traf.reset()
    for ma, (la, lo, br), alt_ft, gs in ds:
        bs.traf.cre(ma, "A320", la, lo, br, alt_ft * FT, gs * KT)
    bs.stack.stack("OP")
    bs.stack.process()
    for _ in range(SO_NHIP):
        bs.sim.step()
    cd = bs.traf.cd
    return {"conf": len(cd.confpairs), "los": len(cd.lospairs),
            "rpz_nm": round(float(cd.rpz[0]) / 1852.0, 2),
            # BlueSky ghi moi cap tu CA HAI PHIA — (A,B) va (B,A). Gom ve
            # cap KHONG THU TU roi khu trung, de khang dinh noi ve "co ghi
            # nhan cap nay khong" chu khong ve so luot ghi.
            "runway": sorted({tuple(sorted(p))
                              for p in getattr(cd, "runway_conflicts", [])})}


bs.stack.stack("CDMETHOD STATEBASED")
bs.stack.process()
goc = {k: chay(v) for k, v in CANH.items()}

from safety_net_cd import _dang_ky
_dang_ky()
sau = {k: chay(v) for k, v in CANH.items()}

print("KETQUA" + json.dumps({"goc": goc, "sau": sau}))
'''


@pytest.fixture(scope="module")
def kq() -> dict:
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


@pytest.mark.parametrize("canh", ["song_song", "rimcas", "pheu_chot"])
def test_nen_goc_co_bao_thi_phep_thu_moi_co_nghia(kq, canh):
    """Chan 'xanh gia': bo loc trong hoan hao neu nen goc von khong bao gi.

    `rpz == 3,0 NM` la bang chung `update()` da chay — xem bay so 1 o dau
    `test_safety_net_engine_that.py`.
    """
    g = kq["goc"][canh]
    assert g["rpz_nm"] == 3.0, (
        f"bo phat hien CHUA CHAY o canh {canh} (rpz={g['rpz_nm']} NM): {g}")
    assert g["conf"] > 0, f"nen goc khong bao xung dot o canh {canh}: {g}"


def test_3_3_song_song_khong_con_bao_gia(kq):
    """§3.3 — hai tau bay tiep can on dinh tren 25L va 25R, cach ~0,2 NM ngang."""
    s = kq["sau"]["song_song"]
    assert s["conf"] == 0 and s["los"] == 0, f"van bao gia: {s}"
    assert not s["runway"], (
        f"tiep can song song KHONG phai xung dot duong CHC: {s['runway']}")


def test_3_4_rimcas_ghi_rieng_khong_cong_vao_bo_dem(kq):
    """§3.4 — xung dot duong CHC phai GHI NHAN, va KHONG cong vao bo dem.

    Day la cho phan biet "da ghi nhan dung cho" voi "bi nuot mat". Chi kiem
    `conf == 0` thi hai truong hop do giong het nhau.
    """
    s = kq["sau"]["rimcas"]
    assert s["conf"] == 0 and s["los"] == 0, (
        f"xung dot duong CHC KHONG duoc cong vao bo dem Airborne: {s}")
    assert s["runway"] == [["A", "B"]], (   # cap khong thu tu, da khu trung
        f"xung dot duong CHC phai duoc ghi vao `runway_conflicts`, "
        f"dang co: {s['runway']}")


def test_3_2_pheu_tiep_can_chot_uc_che(kq):
    """§3.2 — tau bay trong pheu chot vs tau bay dang xa da duong khac."""
    s = kq["sau"]["pheu_chot"]
    assert s["conf"] == 0 and s["los"] == 0, f"van bao gia: {s}"
