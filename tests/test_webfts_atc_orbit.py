"""Kiểm M3 tầng 3 — Orbit 360° (`orbit.BoOrbit`).

    python -m pytest tests/test_webfts_atc_orbit.py -q

Kiểm ở mức mô-đun với một `ctl` giả, vì cái cần chốt là **luật ra quyết định**:
khi nào được vòng, vòng chiều nào, chuỗi `HDG` có đủ 360° không, và kết thúc có
trả `LNAV` về không. Bài đầu-cuối trên engine thật nằm ở
`test_webfts_atc_orbit_e2e.py`.
"""
from __future__ import annotations

import math
import os
import sys

import pytest

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_FTS = os.path.join(_REPO, "FTS Server")
if _FTS not in sys.path:
    sys.path.insert(0, _FTS)

from bluesky.plugins.webfts_atc import traffic_view as tv  # noqa: E402
from bluesky.plugins.webfts_atc.hazard_manager import (  # noqa: E402
    LOAI_PRD,
    SoVungNguyHiem,
    VungNguyHiem,
)
from bluesky.plugins.webfts_atc.orbit import (  # noqa: E402
    DUNG_SAI_BUOC_DEG,
    GOC_MOI_BUOC_DEG,
    HET_HAN_BUOC_S,
    TRONG_NGANG_TOI_THIEU_NM,
    BoOrbit,
    ban_kinh_nm,
)
from bluesky.plugins.webfts_atc.prd_limits import GioiHanCao  # noqa: E402


# ---------------------------------------------------------------------------
# Khung giả
# ---------------------------------------------------------------------------
class CtlGia:
    """`AppController` tối giản: ghi lại lệnh thay vì phát xuống engine."""

    def __init__(self, so=None):
        self.vung_nguy_hiem = so if so is not None else SoVungNguyHiem()
        self.lenh: list[tuple] = []
        self.chan_hdg = False

    def dat_hdg(self, t_sim, cs, deg, ly_do, khan=False, nhan=""):
        if self.chan_hdg:
            return False
        self.lenh.append(("HDG", cs, round(deg) % 360.0, nhan, ly_do))
        return True

    def gui_direct_lnav(self, t_sim, cs, ten_diem, ly_do, nhan=""):
        self.lenh.append(("DIRECT", cs, ten_diem, nhan, ly_do))
        self.lenh.append(("LNAV", cs, "ON", nhan, ""))
        return True

    def hdg_da_cap(self):
        return [x[2] for x in self.lenh if x[0] == "HDG"]


def _tau(cs="VN1", lat=10.0, lon=106.0, alt=9000.0, trk=90.0, gs=190.0):
    return tv.TauBay(
        callsign=cs, idx=0, loai_tb="A320", lat=lat, lon=lon, alt_ft=alt,
        hdg_deg=trk, trk_deg=trk, cas_kt=gs, tas_kt=gs, gs_kt=gs, vs_fpm=0.0,
        mtow_kg=78000.0, lnav=True, vnav=True,
    )


class TrucGia:
    """Trục CHC giả: lệch Nam = số dương, tính thô theo chênh vĩ độ."""

    def __init__(self, lat_truc=10.0):
        self.lat_truc = lat_truc

    def lech_nam_nm(self, lat, lon):
        # Nam = vĩ độ NHỎ hơn trục ⇒ lệch Nam dương.
        return (self.lat_truc - lat) * 60.0

    def cu_ly_toi_nguong_nm(self, lat, lon):
        return abs(lon - 106.0) * 60.0 * math.cos(math.radians(lat))


# ---------------------------------------------------------------------------
# Bán kính
# ---------------------------------------------------------------------------
def test_ban_kinh_suy_tu_toc_do_khong_go_tay():
    """Vòng chuẩn 3°/s: 360° trong 120 s ⇒ r = GS/(60π)."""
    assert ban_kinh_nm(180.0) == pytest.approx(0.955, abs=0.01)
    assert ban_kinh_nm(210.0) == pytest.approx(1.114, abs=0.01)
    assert ban_kinh_nm(190.0) < ban_kinh_nm(210.0), "nhanh hơn thì vòng rộng hơn"


# ---------------------------------------------------------------------------
# Hàng rào an toàn
# ---------------------------------------------------------------------------
def test_tu_choi_khi_co_tau_cung_tang_qua_gan():
    ctl = CtlGia()
    bo = BoOrbit(ctl)
    tb = _tau("VN1", lat=9.9)
    # Chiếc kia cách ~3 NM, cùng mực bay.
    kia = _tau("VN2", lat=9.9 + 3.0 / 60.0, alt=9000.0)
    chieu, vi_sao = bo.co_the_vong(tb, {"VN1": tb, "VN2": kia}, TrucGia())
    assert chieu == 0
    assert "VN2" in vi_sao and "cùng tầng" in vi_sao


def test_chap_nhan_khi_tau_kia_khac_tang():
    """Chênh 1000 ft trở lên thì không còn là 'cùng tầng'."""
    ctl = CtlGia()
    bo = BoOrbit(ctl)
    tb = _tau("VN1", lat=9.9)
    kia = _tau("VN2", lat=9.9 + 3.0 / 60.0, alt=10500.0)
    chieu, vi_sao = bo.co_the_vong(tb, {"VN1": tb, "VN2": kia}, TrucGia())
    assert chieu != 0, vi_sao


def test_chap_nhan_khi_tau_kia_du_xa():
    ctl = CtlGia()
    bo = BoOrbit(ctl)
    tb = _tau("VN1", lat=9.9)
    xa = _tau("VN2", lat=9.9 + (TRONG_NGANG_TOI_THIEU_NM + 2.0) / 60.0)
    chieu, vi_sao = bo.co_the_vong(tb, {"VN1": tb, "VN2": xa}, TrucGia())
    assert chieu != 0, vi_sao


def test_tu_choi_khi_ca_hai_chieu_deu_cham_vung_cam():
    so = SoVungNguyHiem()
    # Vùng rộng trùm cả vị trí tàu bay.
    so.dang_ky(VungNguyHiem(
        ma="VVD-T", loai=LOAI_PRD, bat=True, buffer_nm=3.0,
        gioi_han=GioiHanCao(0.0, math.inf, False, "", "test"),
        dinh=((9.7, 105.8), (9.7, 106.2), (10.1, 106.2), (10.1, 105.8)),
    ))
    bo = BoOrbit(CtlGia(so))
    tb = _tau("VN1", lat=9.9)
    chieu, vi_sao = bo.co_the_vong(tb, {"VN1": tb}, TrucGia())
    assert chieu == 0 and "VVD-T" in vi_sao


def test_chon_chieu_ve_phia_thoang_hon():
    """Vùng cấm nằm phía BẮC ⇒ phải chọn chiều vòng đẩy tâm xuống NAM.

    Tàu bay hướng 090 (đông). Vòng PHẢI đặt tâm ở phương vị 180 (nam), vòng
    TRÁI đặt tâm ở 000 (bắc). Vùng ở phía bắc nên chiều phải mới là chiều
    thoáng.
    """
    so = SoVungNguyHiem()
    so.dang_ky(VungNguyHiem(
        ma="VVD-BAC", loai=LOAI_PRD, bat=True, buffer_nm=0.5,
        gioi_han=GioiHanCao(0.0, math.inf, False, "", "test"),
        dinh=((9.93, 105.9), (9.93, 106.1), (10.05, 106.1), (10.05, 105.9)),
    ))
    bo = BoOrbit(CtlGia(so))
    tb = _tau("VN1", lat=9.9, trk=90.0)
    chieu, vi_sao = bo.co_the_vong(tb, {"VN1": tb}, TrucGia(lat_truc=10.2))
    assert chieu == 1, f"chờ vòng PHẢI (về phía nam, xa vùng), được {chieu}: {vi_sao}"


def test_TC20_chan_vong_cat_len_bac_truc():
    """Tàu bay chỉ lệch Nam 0,5 NM: vòng bán kính ~1 NM sẽ cắt lên Bắc trục."""
    bo = BoOrbit(CtlGia())
    truc = TrucGia(lat_truc=10.0)
    tb = _tau("VN1", lat=10.0 - 0.5 / 60.0, trk=90.0)
    chieu, vi_sao = bo.co_the_vong(tb, {"VN1": tb}, truc)
    assert chieu == 0 and "TC-20" in vi_sao


def test_TC20_bo_qua_duoc_khi_khong_ap_dung():
    bo = BoOrbit(CtlGia())
    tb = _tau("VN1", lat=10.0 - 0.5 / 60.0, trk=90.0)
    chieu, _ = bo.co_the_vong(tb, {"VN1": tb}, TrucGia(), giu_phia_nam=False)
    assert chieu != 0


# ---------------------------------------------------------------------------
# Chuỗi quay
# ---------------------------------------------------------------------------
def test_chuoi_hdg_du_360_do():
    """Bốn bước 90° phải quét đủ vòng và kết thúc đúng hướng vào."""
    ctl = CtlGia()
    bo = BoOrbit(ctl)
    tb = _tau("VN1", lat=9.8, trk=90.0)
    assert bo.bat_dau(0.0, "VN1", tb, chieu=1, tre=200.0)
    assert bo.dang_vong("VN1")

    t = 0.0
    for _ in range(4):
        t += 30.0
        # Giả lập tàu bay đã đạt hướng bước hiện tại.
        tb = _tau("VN1", lat=9.8, trk=bo._vong["VN1"].hdg_buoc_deg)
        bo.tiep(t, "VN1", tb, "LT754")

    hdg = ctl.hdg_da_cap()
    assert hdg == [180.0, 270.0, 0.0, 90.0], f"chuỗi hướng sai: {hdg}"
    assert not bo.dang_vong("VN1"), "đủ 360° rồi mà vẫn còn trong vòng"
    assert ("DIRECT", "VN1", "LT754", "ORBIT", ctl.lenh[-2][4]) == ctl.lenh[-2]
    assert ctl.lenh[-1][0] == "LNAV", "kết thúc Orbit phải bật lại LNAV"


def test_vong_trai_quay_nguoc_chieu():
    ctl = CtlGia()
    bo = BoOrbit(ctl)
    tb = _tau("VN1", lat=9.8, trk=90.0)
    bo.bat_dau(0.0, "VN1", tb, chieu=-1, tre=200.0)
    t = 0.0
    for _ in range(4):
        t += 30.0
        tb = _tau("VN1", lat=9.8, trk=bo._vong["VN1"].hdg_buoc_deg)
        bo.tiep(t, "VN1", tb, "LT754")
    assert ctl.hdg_da_cap() == [0.0, 270.0, 180.0, 90.0]


def test_chua_dat_huong_thi_khong_sang_buoc_ke():
    ctl = CtlGia()
    bo = BoOrbit(ctl)
    tb = _tau("VN1", lat=9.8, trk=90.0)
    bo.bat_dau(0.0, "VN1", tb, chieu=1, tre=200.0)
    # Mới quay được 40° trong khi bước nhắm 180° — còn lệch quá dung sai.
    giua = _tau("VN1", lat=9.8, trk=130.0)
    assert bo.tiep(10.0, "VN1", giua, "LT754"), "phải vẫn đang trong vòng"
    assert len(ctl.hdg_da_cap()) == 1, "chưa đạt hướng mà đã cấp bước kế"


def test_dung_sai_buoc_lon_hon_hysteresis_cong_phat():
    """Dung sai < 5° sẽ bị chính hysteresis của cổng phát chặn, vòng đứng im."""
    assert DUNG_SAI_BUOC_DEG > 5.0


def test_het_han_buoc_thi_thoat_vong_chu_khong_treo():
    ctl = CtlGia()
    bo = BoOrbit(ctl)
    tb = _tau("VN1", lat=9.8, trk=90.0)
    bo.bat_dau(0.0, "VN1", tb, chieu=1, tre=200.0)
    ket = _tau("VN1", lat=9.8, trk=95.0)          # không quay nổi
    assert not bo.tiep(HET_HAN_BUOC_S + 1.0, "VN1", ket, "LT754")
    assert not bo.dang_vong("VN1")
    assert ctl.lenh[-1][0] == "LNAV", "thoát vòng vẫn phải trả LNAV"


def test_lenh_orbit_deu_mang_nhan_de_len_giao_dien():
    ctl = CtlGia()
    bo = BoOrbit(ctl)
    tb = _tau("VN1", lat=9.8, trk=90.0)
    bo.bat_dau(0.0, "VN1", tb, chieu=1, tre=200.0)
    assert all(x[3] == "ORBIT" for x in ctl.lenh), ctl.lenh


def test_cong_phat_tu_choi_thi_khong_ghi_nhan_dang_vong():
    """Không được coi là đang vòng khi lệnh đầu tiên còn chưa đi ra."""
    ctl = CtlGia()
    ctl.chan_hdg = True
    bo = BoOrbit(ctl)
    tb = _tau("VN1", lat=9.8, trk=90.0)
    assert not bo.bat_dau(0.0, "VN1", tb, chieu=1, tre=200.0)
    assert not bo.dang_vong("VN1")


def test_goc_moi_buoc_chia_het_360():
    assert 360.0 % GOC_MOI_BUOC_DEG == 0.0
