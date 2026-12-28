"""Bo loc Safety Net — 5 kich ban nguoi dung liet ke 28/12/2026.

Test chay tren HAM THUAN `phan_loai`, khong dung engine: engine dang giu cong
11000/11001 phuc vu ban chay that nen khong the dung song song (xem ghi chu
dau `safety_net_cd.py`).

Con so trong test lay tu tinh huong THAT trong anh man hinh nguoi dung gui:
tau bay tiep can VVTS xung dot voi tau bay dang do/lan, TCPA 150-250 s.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC / "FTS Server" / "bluesky" / "plugins" / "webfts_atc"))

from safety_net_cd import (                                    # noqa: E402
    BO_DUOI_NGUONG, BO_MAT_DAT, BO_PHEU_CHOT, BO_SONG_SONG, GIU, RUNWAY,
    TrangThai, o_mat_dat, phan_loai,
)
from safety_net_config import MAC_DINH                         # noqa: E402


# --------------------------------------------------------------------------
# 1. Tau bay tiep can (1 500 ft AGL) vs tau bay taxi/do -> KHONG bao
# --------------------------------------------------------------------------
@pytest.mark.parametrize("gs_kt,pha", [
    (0.0, None),            # dang do, chua co pha
    (12.0, None),           # dang lan
    (0.0, "CHO_CAT_CANH"),  # cho tai diem cho, biet pha
    (5.0, "TAXI"),
])
def test_1_tiep_can_vs_mat_dat_khong_bao(gs_kt, pha):
    bay = TrangThai("HVN1265", alt_agl_ft=1500.0, gs_kt=180.0)
    dat = TrangThai("VJC1282", alt_agl_ft=8.0, gs_kt=gs_kt, pha=pha)
    assert phan_loai(bay, dat) == BO_MAT_DAT
    assert phan_loai(dat, bay) == BO_MAT_DAT, "phai doi xung, khong phu thuoc thu tu"


def test_1b_vua_roi_mat_duong_van_duoc_tinh():
    """Chan loi ngu: chi mot minh do cao thi tau bay vua cat canh bi loai oan.

    150 ft AGL nhung 165 kt — dang len cao, KHONG phai mat dat.
    """
    vua_bay = TrangThai("HVN1371", alt_agl_ft=150.0, gs_kt=165.0)
    assert not o_mat_dat(vua_bay)


def test_1c_khong_biet_cao_do_san_thi_khong_ket_luan_mat_dat():
    """`alt_agl_ft=None` = CHUA BIET cao do san, khong phai bang 0.

    Luc do chi con toc do, ma mot minh toc do thi khong du ket luan. Chon an
    toan: van kiem tra xung dot (bo sot canh bao nguy hiem hon bao thua).
    """
    an_so = TrangThai("XXX1", alt_agl_ft=None, gs_kt=0.0)
    assert not o_mat_dat(an_so)


# --------------------------------------------------------------------------
# 2. Vua cham banh -> cap do bien khoi tap hien hanh ngay nhip sau
# --------------------------------------------------------------------------
def test_2_cham_banh_thi_canh_bao_tu_dong_het():
    """`detection.py::update()` dung lai tap hien hanh tu `detect()` MOI NHIP,
    nen chi can cap bi loai la canh bao tu het — khong can ma don dep rieng."""
    truoc = TrangThai("HVN409", alt_agl_ft=300.0, gs_kt=140.0)
    kia = TrangThai("TGW306", alt_agl_ft=900.0, gs_kt=160.0)
    assert phan_loai(truoc, kia) != BO_MAT_DAT, "truoc khi cham banh van xet"

    sau = TrangThai("HVN409", alt_agl_ft=5.0, gs_kt=30.0)   # da cham banh, xa da
    assert phan_loai(sau, kia) == BO_MAT_DAT


# --------------------------------------------------------------------------
# 3. Hai tau bay noi duoi CUNG duong CHC 25R vi pham phan cach -> VAN BAO
# --------------------------------------------------------------------------
def test_3_noi_duoi_cung_duong_chc_van_bao():
    truoc = TrangThai("HVN1265", alt_agl_ft=900.0, gs_kt=150.0, rwy="25R",
                      cach_nguong_nm=3.0, lech_truc_nm=0.05, lech_huong_deg=1.0)
    sau = TrangThai("VJC1282", alt_agl_ft=1200.0, gs_kt=155.0, rwy="25R",
                    cach_nguong_nm=5.0, lech_truc_nm=0.05, lech_huong_deg=1.0)
    assert phan_loai(truoc, sau) == GIU


def test_3b_cung_duong_chc_duoi_nguong_stca_van_bao():
    """Nguong 400 ft AGL KHONG duoc uc che cap cung mot truc tiep can.

    Day la cho de sai nhat: ca hai deu thap nen de bi buoc 'duoi nguong' nuot,
    trong khi do chinh la tinh huong giam cu ly that tren chot.
    """
    a = TrangThai("A", alt_agl_ft=300.0, gs_kt=140.0, rwy="25R",
                  cach_nguong_nm=1.2, lech_truc_nm=0.02, lech_huong_deg=0.5)
    b = TrangThai("B", alt_agl_ft=380.0, gs_kt=145.0, rwy="25R",
                  cach_nguong_nm=1.6, lech_truc_nm=0.02, lech_huong_deg=0.5)
    assert phan_loai(a, b) == GIU


# --------------------------------------------------------------------------
# 4. Tiep can song song on dinh 25L / 25R, cach < 3 NM ngang -> KHONG bao gia
# --------------------------------------------------------------------------
def test_4_song_song_on_dinh_khong_bao_gia():
    trai = TrangThai("HVN1371", alt_agl_ft=1800.0, gs_kt=160.0, rwy="25L",
                     cach_nguong_nm=6.0, lech_truc_nm=0.1, lech_huong_deg=2.0)
    phai = TrangThai("VJC890", alt_agl_ft=1750.0, gs_kt=158.0, rwy="25R",
                     cach_nguong_nm=6.2, lech_truc_nm=-0.1, lech_huong_deg=3.0)
    assert phan_loai(trai, phai) == BO_SONG_SONG


def test_4b_lech_truc_xam_pham_ntz_thi_van_bao():
    """§3.3 — lech truc vuot gioi han la co nguy co lan sang vung dem, PHAI bao."""
    trai = TrangThai("HVN1371", alt_agl_ft=1800.0, gs_kt=160.0, rwy="25L",
                     cach_nguong_nm=6.0, lech_truc_nm=0.1, lech_huong_deg=2.0)
    lech = TrangThai("VJC890", alt_agl_ft=1750.0, gs_kt=158.0, rwy="25R",
                     cach_nguong_nm=6.2,
                     lech_truc_nm=MAC_DINH.parallel_max_offset_nm + 0.2,
                     lech_huong_deg=3.0)
    assert phan_loai(trai, lech) != BO_SONG_SONG


def test_4c_lech_huong_lon_thi_khong_coi_la_on_dinh():
    trai = TrangThai("A", alt_agl_ft=1800.0, gs_kt=160.0, rwy="25L",
                     cach_nguong_nm=6.0, lech_truc_nm=0.1, lech_huong_deg=2.0)
    xeo = TrangThai("B", alt_agl_ft=1750.0, gs_kt=158.0, rwy="25R",
                    cach_nguong_nm=6.2, lech_truc_nm=0.1,
                    lech_huong_deg=MAC_DINH.parallel_max_track_dev_deg + 5.0)
    assert phan_loai(trai, xeo) != BO_SONG_SONG


# --------------------------------------------------------------------------
# 5. Tiep can chot cach nguong 25L 1,0 NM + co tau bay trong hop CHC 25L
#    -> ghi vao runway_conflicts, KHONG cong vao airborne
# --------------------------------------------------------------------------
def test_5_xam_nhap_duong_chc_ghi_rieng():
    chot = TrangThai("HVN1265", alt_agl_ft=320.0, gs_kt=140.0, rwy="25L",
                     cach_nguong_nm=1.0, lech_truc_nm=0.02, lech_huong_deg=1.0)
    tren_chc = TrangThai("VJC1282", alt_agl_ft=6.0, gs_kt=0.0,
                         pha="CHO_CAT_CANH", trong_hop_chc="25L")
    assert phan_loai(chot, tren_chc) == RUNWAY
    assert phan_loai(tren_chc, chot) == RUNWAY


def test_5b_tau_bay_trong_hop_duong_CHC_KHAC_thi_khong_phai_runway():
    """Dung duong CHC dich moi tinh. Tau bay o 07L khong lien quan den 25L.

    (07L va 25L la HAI duong khac nhau o VVTS — 07L/25R va 07R/25L la hai cap.)
    """
    chot = TrangThai("HVN1265", alt_agl_ft=320.0, gs_kt=140.0, rwy="25L",
                     cach_nguong_nm=1.0, lech_truc_nm=0.02, lech_huong_deg=1.0)
    khac = TrangThai("VJC1282", alt_agl_ft=6.0, gs_kt=0.0,
                     pha="CHO_CAT_CANH", trong_hop_chc="07L")
    assert phan_loai(chot, khac) == BO_MAT_DAT   # van bi loai, nhung vi mat dat


# --------------------------------------------------------------------------
# Pheu uc che tiep can chot (§3.2)
# --------------------------------------------------------------------------
def test_pheu_chot_uc_che_voi_tau_bay_chay_da_duong_khac():
    chot = TrangThai("HVN1265", alt_agl_ft=600.0, gs_kt=140.0, rwy="25L",
                     cach_nguong_nm=2.0, lech_truc_nm=0.02, lech_huong_deg=1.0)
    # Dang xa da tren duong KHAC, da roi mat duong nen khong con la "mat dat"
    xa_da = TrangThai("VJC890", alt_agl_ft=120.0, gs_kt=150.0, rwy="07L",
                      trong_hop_chc="07L")
    assert phan_loai(chot, xa_da) in (BO_PHEU_CHOT, RUNWAY)


def test_duoi_nguong_stca_khac_truc_thi_uc_che():
    a = TrangThai("A", alt_agl_ft=250.0, gs_kt=150.0, rwy="25L")
    b = TrangThai("B", alt_agl_ft=2000.0, gs_kt=200.0, rwy=None)
    assert phan_loai(a, b) == BO_DUOI_NGUONG


def test_tren_nguong_va_khong_lien_quan_san_bay_thi_GIU():
    """Chan 'loc qua tay': hai tau bay duong dai phai van duoc bao."""
    a = TrangThai("A", alt_agl_ft=25000.0, gs_kt=450.0)
    b = TrangThai("B", alt_agl_ft=25000.0, gs_kt=460.0)
    assert phan_loai(a, b) == GIU


# --------------------------------------------------------------------------
# Cau hinh
# --------------------------------------------------------------------------
def test_cau_hinh_dung_gia_tri_nguoi_dung_yeu_cau():
    assert MAC_DINH.on_ground_max_agl_ft == 200
    assert MAC_DINH.on_ground_max_gs_kt == 45
    assert MAC_DINH.stca_min_alt_agl_ft == 400
    assert MAC_DINH.final_inhibition_dist_nm == 2.5
    assert MAC_DINH.final_inhibition_max_agl_ft == 1000
    assert MAC_DINH.enable_parallel_rwy_exception is True
    assert MAC_DINH.enable_runway_incursion_net is True


def test_tat_ngoai_le_thi_quay_ve_hanh_vi_cu():
    """Co bat/tat phai that su co tac dung — neu khong thi no la trang tri."""
    import dataclasses
    tat = dataclasses.replace(MAC_DINH, enable_parallel_rwy_exception=False)
    trai = TrangThai("A", alt_agl_ft=1800.0, gs_kt=160.0, rwy="25L",
                     cach_nguong_nm=6.0, lech_truc_nm=0.1, lech_huong_deg=2.0)
    phai = TrangThai("B", alt_agl_ft=1750.0, gs_kt=158.0, rwy="25R",
                     cach_nguong_nm=6.2, lech_truc_nm=-0.1, lech_huong_deg=3.0)
    assert phan_loai(trai, phai, MAC_DINH) == BO_SONG_SONG
    assert phan_loai(trai, phai, tat) != BO_SONG_SONG


# --------------------------------------------------------------------------
# Hai dau cua CUNG MOT duong CHC — loi do duoc bang toa do that cua VVTS
# --------------------------------------------------------------------------
def test_hop_chc_nhan_ca_hai_dau_cua_cung_mot_duong():
    """25L va 07R la HAI DAU cua cung mot duong.

    Diem da qua nguong 25L nam trong hop do `trong_hop()` tra ve duoi ten
    "07R". So bang `==` thi phep kiem xam nhap truot va BO SOT canh bao — do
    chinh la loi phat hien khi thu voi toa do that, 28/12/2026.
    """
    from safety_net_cd import cung_duong_chc
    assert cung_duong_chc("25L", frozenset({"25L", "07R"}))
    assert cung_duong_chc("07R", frozenset({"25L", "07R"}))
    assert not cung_duong_chc("25R", frozenset({"25L", "07R"}))
    assert cung_duong_chc("25L", "25L")          # van nhan chuoi
    assert not cung_duong_chc(None, "25L")
    assert not cung_duong_chc("25L", None)


def test_5c_xam_nhap_khi_hop_mang_ten_dau_doi_dien():
    """Lap lai kich ban 5 nhung hop CHC mang ten dau KIA — van phai bat."""
    chot = TrangThai("HVN1265", alt_agl_ft=320.0, gs_kt=140.0, rwy="25L",
                     cach_nguong_nm=1.0, lech_truc_nm=0.02, lech_huong_deg=1.0)
    tren = TrangThai("VJC1282", alt_agl_ft=6.0, gs_kt=0.0, pha="CHO_CAT_CANH",
                     trong_hop_chc=frozenset({"25L", "07R"}))
    assert phan_loai(chot, tren) == RUNWAY


# --------------------------------------------------------------------------
# Hinh hoc: chieu len truc tiep can bang TOA DO THAT cua VVTS
# --------------------------------------------------------------------------
def test_hinh_hoc_chieu_dung_va_phan_biet_duoc_hai_duong_song_song():
    import math
    from runway_geom import HinhHocCHC, NM_SANG_M

    h = HinhHocCHC()
    n = next(x for x in h.nguong if x.icao == "VVTS" and x.so_hieu == "25L")

    def tren_truc(nm, lech_nm=0.0):
        a = math.radians(n.brg_ha_canh)
        ux, uy = math.sin(a), math.cos(a)
        dx = -ux * nm * NM_SANG_M + uy * lech_nm * NM_SANG_M
        dy = -uy * nm * NM_SANG_M - ux * lech_nm * NM_SANG_M
        return (n.lat + math.degrees(dy / 6371000.0),
                n.lon + math.degrees(dx / (6371000.0 * math.cos(math.radians(n.lat)))))

    # Dat dung tren truc, cach 6 NM -> phai tra ve dung 25L va dung cu ly.
    g = h.gan_truc_tiep_can(*tren_truc(6.0), n.brg_ha_canh)
    assert g is not None
    assert g[0] == "25L"
    assert g[1] == pytest.approx(6.0, abs=0.02)
    assert abs(g[2]) < 0.01
    assert g[3] == pytest.approx(0.0, abs=0.5)

    # Da qua nguong -> KHONG phai dang tiep can nua.
    assert h.gan_truc_tiep_can(*tren_truc(-1.0), n.brg_ha_canh) is None

    # Qua nguong thi nam trong hop duong CHC, va hop phai gom ca hai dau.
    hop = h.trong_hop(*tren_truc(-0.5), 75.0, 4000.0)
    assert "07R" in hop or "25L" in hop
