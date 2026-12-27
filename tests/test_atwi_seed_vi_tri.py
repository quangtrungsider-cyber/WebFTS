"""Khoa: seed vi tri truc du phong PHAI khop cau hinh that.

Chay: .venv/Scripts/python.exe -m pytest tests/test_atwi_seed_vi_tri.py -q

VI SAO CAN TEP NAY
------------------
`atwi_api._seed_positions()` la ban du phong dung khi `atwi_positions.json`
vang mat. Truoc 27/12/2026 no la ~110 dong VIET TAY phu 6 san bay / 30 vi tri,
trong khi cau hinh that da len 84 vi tri / 23 co so. Seed lech han: thieu
`RUNWAY_VISUAL_SCAN`, thieu to chuc lai Cat Bi/Van Don, thieu cap EC/PLC o 15
co so, con khai Dien Bien 5 vi tri nhu cang quoc te.

Khong ai phat hien duoc vi seed chi chay khi tep cau hinh mat — tuc gan nhu
khong bao gio. Day la kieu hong TE NHAT: nam im cho toi dung luc can nhat.

Nay seed sinh tu chinh cau hinh bang
`FTS Server/tools/dong_bo_seed_vi_tri.py`, va tep nay khoa hai ben bang nhau.
Sua cau hinh ma quen dong bo thi test do ngay.
"""
from __future__ import annotations

import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO not in sys.path:
    sys.path.insert(0, REPO)

from WebATM.server.atwi_api import _seed_positions, read_positions  # noqa: E402

CAU_HINH = os.path.join(REPO, "FTS Server", "data", "atwi_positions.json")
ANH_CHUP = os.path.join(REPO, "WebATM", "server", "atwi_positions_seed.json")
#: Hai truong nay doi moi lan ghi tep, khong thuoc ve dinh nghia vi tri truc.
BO_TRUONG = ("createdAt", "updatedAt")


def _chuan(ds):
    return sorted(
        ({k: v for k, v in p.items() if k not in BO_TRUONG} for p in ds),
        key=lambda x: x["id"])


def test_anh_chup_ton_tai():
    assert os.path.exists(ANH_CHUP), (
        "Thieu anh chup seed. Chay: .venv/Scripts/python.exe "
        '"FTS Server/tools/dong_bo_seed_vi_tri.py"')


def test_seed_khop_cau_hinh_that():
    """Bat bien chinh: seed == cau hinh, bo qua truong thoi gian."""
    cfg = json.load(open(CAU_HINH, encoding="utf-8"))
    seed = _seed_positions()
    assert len(seed) == len(cfg), (
        f"seed co {len(seed)} vi tri, cau hinh that co {len(cfg)}. "
        f'Chay: .venv/Scripts/python.exe "FTS Server/tools/dong_bo_seed_vi_tri.py"')
    assert _chuan(seed) == _chuan(cfg), (
        "Noi dung seed KHAC cau hinh that. Chay: "
        '.venv/Scripts/python.exe "FTS Server/tools/dong_bo_seed_vi_tri.py"')


def test_seed_giu_dung_bien_che_da_chot():
    """Khoa vai con so bien che nguoi dung da xac nhan, doc TU SEED.

    Neu seed lech thi cac khang dinh nay do — do la tang chan thu hai, phong
    truong hop ai do sua ca hai ben cung luc theo huong sai.
    """
    import collections
    nguoi = collections.Counter()
    for p in _seed_positions():
        nguoi[p["icao"]] += int(p.get("atcoCount", 1))
    # Nguoi dung xac nhan 26-27/12/2026
    assert nguoi["VVHN"] == 8, "ACC Ha Noi: 4 phan khu x (EC+PLC)"
    assert nguoi["VVHM"] == 14, "ACC Ho Chi Minh: 7 phan khu x (EC+PLC)"
    assert nguoi["VVTS"] == 7, "Tan Son Nhat: APP 4 (ARR+TMC) + TWR 2 + GCU 1"
    assert nguoi["VVNB"] == 6, "Noi Bai: APP 3 + TWR 2 + GCU 1"
    assert nguoi["VVCI"] == 4, "Cat Bi: APP 2 + TWR 2"
    assert nguoi["VVVD"] == 2, "Van Don: chi mot vi tri TWR (EC+PLC)"
    assert nguoi["VVDB"] == 2, "Dien Bien la san le, khong phai cang quoc te"
    # San bay quan su — khong danh gia
    assert "VVVT" not in nguoi and "VVGL" not in nguoi


def test_seed_khong_con_la_ban_viet_tay_6_san():
    """Chan tai pham: seed cu chi phu 6 san bay va 30 vi tri."""
    import collections
    seed = _seed_positions()
    c = collections.Counter(p["icao"] for p in seed)
    assert len(c) > 6, (
        f"seed chi phu {len(c)} co so — nghi ngo da quay ve ban viet tay cu")
    assert len(seed) > 30, f"seed chi co {len(seed)} vi tri"


def test_read_positions_tra_ve_cau_hinh_khi_tep_ton_tai():
    """Seed CHI dung khi tep cau hinh vang mat — binh thuong phai doc tep."""
    assert os.path.exists(CAU_HINH)
    cfg = json.load(open(CAU_HINH, encoding="utf-8"))
    assert _chuan(read_positions()) == _chuan(cfg)
