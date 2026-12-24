"""Khoa cong thuc ATWI theo DAC TA GOC v2.1.

Nguon: FTS_ATWI_Vietnam_Localized_Task_Index_v2_1_Guided.xlsx, trang
`Workload_Model` — 13 dong mau co san ca dau vao lan ket qua.

CONG THUC DA GIAI MA VA KIEM CHUNG (khop 13/13 dong, sai so < 0,0005):

    Localized = Base x (1 + 0,18 x Weather_Level
                          + 0,22 x Military_Level
                          + 0,14 x Airport_Surface_Level
                          + 0,30 x Degraded_Level)

    ATWI%     = Localized / (so_KSVKL x 3600)

DIEU NAY CHUNG MINH MA DANG SAI VE BAN CHAT:
Cac yeu to boi canh la MUC DO 0-3, khong phai co/khong. Ma hien tai trong
`atwi_analyzer.py` va `atwi_api.py` viet:

    + weatherCoeff * (1.0 if window_counts["WEATHER_DEVIATION"] > 0 else 0.0)

tuc LUON coi moi tinh huong thoi tiet la MUC 1, bat ke thuc te la muc 2 hay 3.
Voi dong W06 (thoi tiet 3 + quan su 3 + suy giam 2), ma tinh he so 1,70 thay
vi 2,80 — THIEU 39 % tai. Dong do trong dac ta la muc **Critical, ATWI
103,8 %**; ma hien tai se bao ~63 % va xep nham vao muc "Binh thuong".

CHO VUONG KHI CAI DAT (chua lam):
Cong thuc can MUC DO 0-3 lam dau vao, nhung mo phong chi sinh ra SO DEM su
kien (`window_counts`). Muc do la danh gia cua chuyen gia ve tinh huong,
khong suy ra duoc tu vet bay. Muon cai dung thi phai co cho nhap muc do cho
tung cua so hoac gan muc do cho kich ban — doi ca giao dien lan cau truc du
lieu.

Chay: .venv/Scripts/python.exe -m pytest tests/test_atwi_dac_ta_v21.py -q
"""
from __future__ import annotations

import pytest

# He so lay tu trang `Params` cua dac ta v2.1 (da sua vao ma o commit fbe6767)
CW, CM, CA, CD = 0.18, 0.22, 0.14, 0.30
GIAY_MOI_KSVKL_GIO = 3600.0

# 13 dong mau: (id, so_KSVKL, weather, military, airport_surface, degraded,
#               base_sec, localized_sec, atwi_percent)
MAU = [
    ("W01", 2, 0, 0, 0, 0, 1512, 1512, 21.0),
    ("W02", 3, 2, 0, 3, 1, 2864, 5957, 55.2),
    ("W03", 3, 3, 0, 1, 1, 3556, 7041, 65.2),
    ("W04", 4, 3, 1, 1, 1, 4860, 10692, 74.3),
    ("W05", 3, 0, 3, 0, 1, 3390, 6644, 61.5),
    ("W06", 4, 3, 3, 0, 2, 5336, 14941, 103.8),
    ("W07", 4, 1, 0, 3, 2, 3897, 8573, 59.5),
    ("W08", 2, 1, 1, 0, 1, 3504, 5957, 82.7),
    ("W09", 3, 0, 2, 1, 1, 3010, 5659, 52.4),
    ("W10", 3, 1, 2, 0, 3, 3162, 7968, 73.8),
    ("W11", 3, 1, 0, 3, 1, 3236, 6148, 56.9),
    ("W12", 3, 1, 0, 2, 1, 3236, 5695, 52.7),
    ("W13", 4, 0, 0, 0, 3, 3600, 6840, 47.5),
]


def he_so(weather: int, military: int, surface: int, degraded: int) -> float:
    """He so dia phuong hoa theo dac ta v2.1 — nhan voi MUC DO, khong phai co/khong."""
    return 1.0 + CW * weather + CM * military + CA * surface + CD * degraded


@pytest.mark.parametrize("dong", MAU, ids=[m[0] for m in MAU])
def test_he_so_khop_dac_ta(dong):
    _id, _n, wl, ml, al, dl, base, loc, _atwi = dong
    assert he_so(wl, ml, al, dl) == pytest.approx(loc / base, abs=0.002)


@pytest.mark.parametrize("dong", MAU, ids=[m[0] for m in MAU])
def test_atwi_phan_tram_khop_dac_ta(dong):
    _id, n, _wl, _ml, _al, _dl, _base, loc, atwi = dong
    assert loc / (n * GIAY_MOI_KSVKL_GIO) * 100.0 == pytest.approx(atwi, abs=0.1)


def test_cach_tinh_nhi_phan_hien_tai_lam_thieu_tai():
    """Chung minh bang so: cach tinh nhi phan cua ma lam THIEU tai bao nhieu.

    Day khong phai test hoi quy ma la BANG CHUNG dinh luong cho bao cao —
    neu ai do 'sua' cach tinh nhi phan thanh dung muc do thi test nay se hong
    va do la dau hieu TOT, hay xoa no di luc ay.
    """
    _id, n, wl, ml, al, dl, base, loc, _ = MAU[5]        # W06, muc Critical
    dung = he_so(wl, ml, al, dl)
    # Cach nhi phan: moi yeu to > 0 deu chi tinh 1 lan
    nhi_phan = 1.0 + CW * (wl > 0) + CM * (ml > 0) + CA * (al > 0) + CD * (dl > 0)
    assert dung == pytest.approx(2.80, abs=0.001)
    assert nhi_phan == pytest.approx(1.70, abs=0.001)
    # Thieu 39 % tai, va xep nham band: 103,8 % (Critical) -> ~63 % (Normal)
    assert (dung - nhi_phan) / dung == pytest.approx(0.393, abs=0.005)
    atwi_nhi_phan = base * nhi_phan / (n * GIAY_MOI_KSVKL_GIO) * 100.0
    assert atwi_nhi_phan < 70.0 < 103.8
