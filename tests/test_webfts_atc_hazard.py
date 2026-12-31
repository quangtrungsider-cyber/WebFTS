"""Kiểm sổ đăng ký vùng nguy hiểm `hazard_manager` — hình học và bật/tắt.

    python -m pytest tests/test_webfts_atc_hazard.py -q

Hai nhóm phép kiểm:
 1. Hình học thuần, trên đa giác/hình tròn dựng tay có đáp số tính được bằng tay.
 2. Nạp 74 vùng P/R/D THẬT và kiểm những tính chất không được phép sai.

Bài quan trọng nhất là `test_khe_hep_giua_o_may_va_vung_prd`: người dùng dặn
ngày 28/12/2026 phải kiểm đúng tình huống một ổ mây CB nằm sát một vùng `VVD`
đang bật, xem thuật toán có tự coi hai vùng là một hành lang bị chặn hay lại cố
lách vào khe giữa chúng.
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

from bluesky.plugins.webfts_atc.airport_model import cu_ly_nm  # noqa: E402
from bluesky.plugins.webfts_atc.hazard_manager import (  # noqa: E402
    BUFFER_CB_NM,
    LOAI_CB,
    LOAI_PRD,
    SoVungNguyHiem,
    VungNguyHiem,
)
from bluesky.plugins.webfts_atc.prd_limits import GioiHanCao  # noqa: E402

#: Xem ghi chú trong `test_webfts_atc_prd_limits.py`: ưu tiên bản trong git.
_TEP_GIT = os.path.join(_REPO, "WebATM", "static", "data", "vatm_kmz",
                        "vatm_prd_airspace.geojson")
_TEP_DAY_DU = os.path.join(_FTS, "data", "vungtroi_20261221", "khu_vuc_prd.geojson")
_TEP_PRD = _TEP_GIT if os.path.exists(_TEP_GIT) else _TEP_DAY_DU

#: Vùng chỉ có tên trong ma trận FUA, không có đa giác trong kho.
CHI_CO_TEN = ("KV80", "KV81", "KV88", "KV466C", "DQ BV", "HL BV")


def _moi_do_cao() -> GioiHanCao:
    """Dải cao phủ mọi mực bay — để phép kiểm hình học không bị lọc theo độ cao."""
    return GioiHanCao(0.0, math.inf, False, "", "test")


def _o_vuong(ma: str, lat: float, lon: float, nua_do: float = 0.1,
             buffer_nm: float = 0.0, bat: bool = True) -> VungNguyHiem:
    """Ô vuông quanh (lat, lon). 0,1 độ vĩ = 6 NM, nên cạnh = 12 NM."""
    return VungNguyHiem(
        ma=ma, loai=LOAI_PRD, gioi_han=_moi_do_cao(), bat=bat, buffer_nm=buffer_nm,
        dinh=((lat - nua_do, lon - nua_do), (lat - nua_do, lon + nua_do),
              (lat + nua_do, lon + nua_do), (lat + nua_do, lon - nua_do)),
    )


# ---------------------------------------------------------------------------
# 1. Hình học
# ---------------------------------------------------------------------------
def test_diem_trong_va_ngoai_da_giac():
    v = _o_vuong("T1", 10.0, 106.0)
    assert v.chua_diem(10.0, 106.0), "tâm phải nằm trong"
    assert not v.chua_diem(10.5, 106.0), "cách 30 NM mà vẫn báo trong"


def test_cu_ly_toi_bien_am_khi_o_trong():
    """Dấu âm là quy ước: trong vùng thì cự ly tới biên âm."""
    v = _o_vuong("T2", 10.0, 106.0)
    assert v.cu_ly_toi_bien_nm(10.0, 106.0) < 0
    assert v.cu_ly_toi_bien_nm(10.5, 106.0) > 0


def test_bien_dem_mo_rong_vung():
    """Điểm cách biên 4 NM: ngoài khi buffer 0, trong khi buffer 5."""
    v = _o_vuong("T3", 10.0, 106.0, buffer_nm=0.0)
    # 0,1 độ vĩ = 6 NM; đặt điểm ở 10,0 + 0,1 + 4/60 độ -> cách biên 4 NM.
    lat = 10.0 + 0.1 + 4.0 / 60.0
    assert not v.chua_diem(lat, 106.0)
    from dataclasses import replace
    assert replace(v, buffer_nm=5.0).chua_diem(lat, 106.0)


def test_doan_di_sat_canh_ma_khong_cat_van_bi_bat():
    """Khả năng (3) trong `cat_doan` — phép lấy mẫu dọc đoạn hay bỏ sót cái này."""
    v = _o_vuong("T4", 10.0, 106.0, buffer_nm=5.0)
    # Đoạn chạy song song, cách biên phải 3 NM, KHÔNG cắt đa giác.
    lon = 106.0 + 0.1 + 3.0 / 60.0 / math.cos(math.radians(10.0))
    assert v.chua_diem(10.0, lon) is not None     # chỉ để chắc toạ độ hợp lệ
    assert v.cat_doan(9.8, lon, 10.2, lon), "đoạn đi sát trong biên đệm mà không bị bắt"


def test_doan_tranh_xa_thi_khong_bi_bat():
    v = _o_vuong("T5", 10.0, 106.0, buffer_nm=3.0)
    assert not v.cat_doan(11.0, 106.0, 11.0, 107.0)


def test_loc_theo_do_cao():
    v = VungNguyHiem(
        ma="T6", loai=LOAI_PRD, bat=True, buffer_nm=0.0,
        gioi_han=GioiHanCao(5000.0, 15000.0, False, "", "test"),
        dinh=_o_vuong("x", 10.0, 106.0).dinh,
    )
    assert v.chua_diem(10.0, 106.0, 10000.0), "trong dải cao mà không bắt"
    assert not v.chua_diem(10.0, 106.0, 30000.0), "trên trần mà vẫn bắt"
    assert not v.chua_diem(10.0, 106.0, 1000.0), "dưới sàn mà vẫn bắt"


def test_tranh_ngang_chan_moi_muc_bay():
    """Vùng mốc HGT: không lọc theo độ cao, chắn hết."""
    v = VungNguyHiem(
        ma="T7", loai=LOAI_PRD, bat=True, buffer_nm=0.0,
        gioi_han=GioiHanCao(0.0, math.inf, True, "mốc HGT", "test"),
        dinh=_o_vuong("x", 10.0, 106.0).dinh,
    )
    assert v.chua_diem(10.0, 106.0, 500.0) and v.chua_diem(10.0, 106.0, 41000.0)


def test_hinh_tron():
    v = VungNguyHiem(ma="CB1", loai=LOAI_CB, gioi_han=_moi_do_cao(), bat=True,
                     tam=(10.0, 106.0), ban_kinh_nm=10.0, buffer_nm=0.0)
    assert v.chua_diem(10.0, 106.0)
    assert v.cu_ly_toi_bien_nm(10.0, 106.0) == pytest.approx(-10.0, abs=0.2)
    assert not v.chua_diem(10.3, 106.0), "cách 18 NM mà bán kính 10 vẫn báo trong"


def test_khong_cho_vua_da_giac_vua_hinh_tron():
    with pytest.raises(ValueError):
        VungNguyHiem(ma="X", loai=LOAI_PRD, gioi_han=_moi_do_cao(),
                     dinh=((10.0, 106.0), (10.1, 106.0), (10.1, 106.1)),
                     tam=(10.0, 106.0), ban_kinh_nm=5.0)


# ---------------------------------------------------------------------------
# 2. Sổ đăng ký
# ---------------------------------------------------------------------------
def test_vung_mac_dinh_tat():
    so = SoVungNguyHiem()
    so.dang_ky(_o_vuong("A", 10.0, 106.0, bat=False))
    assert not so.dang_bat("A")
    assert so.duong_thong(10.0, 105.5, 10.0, 106.5), "vùng đang TẮT mà vẫn chặn"
    so.dat_trang_thai("A", True, t_sim=100.0)
    assert not so.duong_thong(10.0, 105.5, 10.0, 106.5)
    assert so.on_dinh_tu("A") == 100.0


def test_vung_chi_co_ten_bat_tat_duoc_nhung_khong_chan_hinh_hoc():
    """KV466C không có đa giác: tầng 1 dùng được, tầng 2 phải bỏ qua."""
    so = SoVungNguyHiem()
    so.dang_ky_khong_hinh_hoc("KV466C")
    assert "KV466C" in so
    assert so.dat_trang_thai("KV466C", True)
    assert so.dang_bat("KV466C")
    assert so.ten_bat_khong_hinh_hoc() == ["KV466C"]
    assert so.vung_bat() == [], "vùng không hình học không được lọt vào phép tránh"


def test_them_va_xoa_o_may():
    so = SoVungNguyHiem()
    so.dang_ky(_o_vuong("VVD99", 10.0, 106.0, bat=True))
    so.them_cb("CB-01", 11.0, 107.0, 10.0, t_sim=5.0)
    so.them_cb("CB-02", 12.0, 108.0, 8.0, t_sim=5.0)
    assert len(so.vung_bat(LOAI_CB)) == 2
    so.xoa("ALL")
    assert so.vung_bat(LOAI_CB) == []
    assert so.lay("VVD99") is not None, "`xoa ALL` chỉ được xoá mây, không đụng P/R/D"


def test_o_may_bat_ngay_khi_tao():
    so = SoVungNguyHiem()
    v = so.them_cb("CB-01", 10.0, 106.0, 10.0)
    assert v.bat and v.loai == LOAI_CB and v.buffer_nm == BUFFER_CB_NM


def test_o_may_tran_san_dung_don_vi():
    """`tran_fl=380` nghĩa là FL380 = 38.000 ft, không phải 380 ft."""
    so = SoVungNguyHiem()
    v = so.them_cb("CB-01", 10.0, 106.0, 10.0, tran_fl=380.0, san_ft=2000.0)
    assert v.gioi_han.tran_ft == pytest.approx(38000.0)
    assert v.gioi_han.chua_do_cao(20000.0)
    assert not v.gioi_han.chua_do_cao(40000.0)


def test_khe_hep_giua_o_may_va_vung_prd():
    """Ổ mây sát một `VVD` đang bật: khe giữa chúng phải bị coi là BỊT.

    Người dùng dặn 28/12/2026. Đây là lý do hai loại vùng ở chung một sổ: nếu
    tách thành hai phép kiểm riêng thì mỗi phép đều trả "lọt" và tàu bay được
    dẫn vào đúng khe hẹp ở giữa.

    BỐ TRÍ PHẢI CHỌN CẨN THẬN. Bản đầu của bài này xanh vì lý do SAI: đường bay
    đặt cách biên VVD 2 NM trong khi biên đệm VVD đã là 3 NM, nên một mình VVD
    đã chặn — ổ mây không đóng vai trò gì và phép kiểm chẳng chứng minh điều nó
    nói. Bố trí đúng phải thoả: **mỗi vùng riêng lẻ đều chừa lối, chỉ khi gộp
    mới bịt kín.**

    Khe hở thật 7 NM giữa biên phải VVD và mép trái ổ mây:
      - đệm VVD  3 NM  phủ 0–3 NM  -> còn chừa 3–7
      - đệm mây  5 NM  phủ 2–7 NM  -> còn chừa 0–2
      - hợp lại        phủ 0–7 NM  -> không còn lối nào
    """
    do_tren_nm = 1.0 / 60.0 / math.cos(math.radians(10.0))   # 1 NM theo kinh độ
    lon_bien_phai = 106.0 + 0.1
    KHE_NM, R_MAY, DEM_VVD, DEM_MAY = 7.0, 6.0, 3.0, 5.0
    lon_tam_may = lon_bien_phai + (KHE_NM + R_MAY) * do_tren_nm

    def _so(co_vvd: bool, co_may: bool) -> SoVungNguyHiem:
        s = SoVungNguyHiem()
        if co_vvd:
            s.dang_ky(_o_vuong("VVD-T", 10.0, 106.0, nua_do=0.1,
                               buffer_nm=DEM_VVD, bat=True))
        if co_may:
            s.them_cb("CB-T", 10.0, lon_tam_may, ban_kinh_nm=R_MAY,
                      buffer_nm=DEM_MAY)
        return s

    def _lot(s: SoVungNguyHiem, cach_bien_nm: float) -> bool:
        lon = lon_bien_phai + cach_bien_nm * do_tren_nm
        return s.duong_thong(9.7, lon, 10.3, lon, 10000.0)

    # 1. Mỗi vùng RIÊNG LẺ đều còn chừa lối trong khe.
    assert _lot(_so(True, False), 5.0), "chỉ VVD: lối ở 5 NM phải còn trống"
    assert _lot(_so(False, True), 1.0), "chỉ ổ mây: lối ở 1 NM phải còn trống"

    # 2. Gộp lại thì KHÔNG còn lối nào — quét hết chiều ngang khe.
    s = _so(True, True)
    con_lot = [d for d in [x * 0.25 for x in range(0, 29)] if _lot(s, d)]
    assert not con_lot, (
        f"khe {KHE_NM:.0f} NM đáng lẽ bịt kín, nhưng còn lọt ở các cự ly "
        f"{con_lot} NM tính từ biên VVD"
    )

    # 3. Vòng ra ngoài hẳn thì phải lọt — nếu không thì phép kiểm chặn cả trời.
    assert _lot(s, KHE_NM + 2 * R_MAY + DEM_MAY + 5.0), "vòng tránh rộng mà vẫn báo bịt"


# ---------------------------------------------------------------------------
# 3. Dữ liệu thật
# ---------------------------------------------------------------------------
can_du_lieu = pytest.mark.skipif(not os.path.exists(_TEP_PRD),
                                 reason=f"Không có {_TEP_PRD}")


@can_du_lieu
def test_nap_du_74_vung_that():
    so = SoVungNguyHiem()
    tk = so.nap_prd(_TEP_PRD, CHI_CO_TEN)
    assert tk.get("loi") is None
    assert tk["so_vung"] == 74, f"nạp được {tk['so_vung']}/74: {tk}"
    assert tk["so_bo_qua"] == 0
    assert tk["so_tranh_ngang"] == 22, (
        f"chờ 22 vùng tránh ngang (17 HGT + 4 trần chưa điền + 1 thiếu mốc), "
        f"được {tk['so_tranh_ngang']}"
    )
    assert "VVD32" in so and "VVR19" in so
    for m in CHI_CO_TEN:
        assert m in so, f"{m} phải vào sổ chỉ-có-tên để tầng 1 dùng được"


@can_du_lieu
def test_vung_that_mac_dinh_tat_het():
    """Nạp xong không được chặn gì — người dùng phải chủ động bật."""
    so = SoVungNguyHiem()
    so.nap_prd(_TEP_PRD, CHI_CO_TEN)
    assert so.vung_bat() == []
    assert so.trang_thai()["dang_bat"] == []


@can_du_lieu
def test_toa_do_khong_bi_dao_lat_lon():
    """GeoJSON là (lon, lat), nội bộ là (lat, lon). Đảo nhầm thì vùng bay sang Ấn Độ Dương.

    Việt Nam: vĩ 8–24, kinh 102–118. Đảo thứ tự sẽ cho vĩ > 100 — vô lý ngay.
    """
    so = SoVungNguyHiem()
    so.nap_prd(_TEP_PRD, CHI_CO_TEN)
    for ma in ("VVD32", "VVR19", "VVD41"):
        v = so.lay(ma)
        assert v is not None, ma
        lat, lon = v.tam_xap_xi()
        assert 7.0 <= lat <= 24.5, f"{ma}: vĩ độ {lat:.2f} ngoài lãnh thổ — đảo lat/lon?"
        assert 101.0 <= lon <= 118.5, f"{ma}: kinh độ {lon:.2f} ngoài lãnh thổ"


@can_du_lieu
def test_bat_mot_vung_that_thi_tam_cua_no_bi_chan():
    so = SoVungNguyHiem()
    so.nap_prd(_TEP_PRD, CHI_CO_TEN)
    v = so.lay("VVD32")
    lat, lon = v.tam_xap_xi()
    assert so.duong_thong(lat, lon, lat, lon, 10000.0), "chưa bật mà đã chặn"
    so.dat_trang_thai("VVD32", True, t_sim=0.0)
    assert not so.duong_thong(lat, lon, lat, lon, 10000.0), "bật rồi mà tâm vẫn lọt"


# ===========================================================================
# HẠNG P/R/D — vùng nào tầng 2 vòng tránh, vùng nào chỉ hiệp đồng
#
# Quyết định 29/12/2026. Phân loại nằm sẵn trong tiền tố mã (ICAO Annex 15 /
# AIP ENR 5.1) và được chứng thực bằng VẾT BAY THẬT: trong
# `TSNLT-S0-VVR19ON-1H` (45 chuyến CAT062, đã lọc theo dải cao) có 0/45 chuyến
# vào trong vùng CẤM VVP4 nhưng 18/45 chuyến vào sâu tới 15,65 NM trong vùng
# HẠN CHẾ VVR19. Tàu bay thật tránh tuyệt đối vùng cấm và bay xuyên vùng hạn
# chế — đúng nghĩa "hiệp đồng" mà V4.1 ghi cho KV466C/KV88.
# ===========================================================================


def test_hang_suy_tu_tien_to_ma():
    from bluesky.plugins.webfts_atc.prd_limits import hang_han_che

    assert hang_han_che("VVP4") == "P"
    assert hang_han_che("VVR19") == "R"
    assert hang_han_che("VVD32") == "D"
    # Nhóm chỉ có tên không theo quy ước -> không nhận ra hạng.
    assert hang_han_che("KV88") == ""
    assert hang_han_che("DQ BV") == ""
    assert hang_han_che("") == ""


def test_ma_la_thi_van_tranh_hinh_hoc():
    """Không nhận ra hạng thì TRÁNH — thà thừa còn hơn bỏ sót một vùng cấm."""
    from bluesky.plugins.webfts_atc.prd_limits import tranh_hinh_hoc_mac_dinh

    assert tranh_hinh_hoc_mac_dinh("KV88") is True
    assert tranh_hinh_hoc_mac_dinh("VVP4") is True
    assert tranh_hinh_hoc_mac_dinh("VVD32") is True
    assert tranh_hinh_hoc_mac_dinh("VVR19") is False


@can_du_lieu
def test_dem_hang_tren_kho_that():
    """Cả 74/74 vùng phải nhận ra hạng; lệch là kho đổi quy ước đặt mã."""
    from bluesky.plugins.webfts_atc.prd_limits import hang_han_che

    so = SoVungNguyHiem()
    so.nap_prd(_TEP_PRD, CHI_CO_TEN)
    hang = [hang_han_che(m) for m in so._vung]
    assert "" not in hang, "có mã vùng không theo quy ước P/R/D"
    assert hang.count("P") == 4
    assert hang.count("R") == 21
    assert hang.count("D") == 49


@can_du_lieu
def test_vung_han_che_BAT_nhung_tang_2_khong_chan():
    """Đây là chính cái quyết định: `VVR` bật thì KHÔNG bẻ hướng.

    Và phải phân biệt được với "bỏ qua": `vung_bat()` vẫn liệt kê nó, nên
    `VATC_STATUS` không giấu mất vùng đang hoạt động.
    """
    so = SoVungNguyHiem()
    so.nap_prd(_TEP_PRD, CHI_CO_TEN)
    v = so.lay("VVR19")
    assert v.tranh_hinh_hoc is False
    lat, lon = v.tam_xap_xi()

    so.dat_trang_thai("VVR19", True, t_sim=0.0)
    assert [x.ma for x in so.vung_bat()] == ["VVR19"], "phải vẫn được liệt kê"
    assert so.trang_thai()["dang_bat"] == ["VVR19"]
    # ...nhưng tâm vùng KHÔNG bị chặn.
    assert so.duong_thong(lat, lon, lat, lon, 10000.0)
    assert so.vung_cat_doan(lat, lon, lat, lon, 10000.0) == []
    assert so.vung_chua_diem(lat, lon, 10000.0) == []


@can_du_lieu
def test_vung_cam_BAT_thi_tang_2_chan():
    """`VVP` (cấm bay) bật thì phải chặn — đối chứng của bài trên."""
    so = SoVungNguyHiem()
    so.nap_prd(_TEP_PRD, CHI_CO_TEN)
    v = so.lay("VVP4")
    assert v.tranh_hinh_hoc is True
    lat, lon = v.tam_xap_xi()
    alt = (v.gioi_han.san_ft + v.gioi_han.tran_ft) / 2.0
    so.dat_trang_thai("VVP4", True, t_sim=0.0)
    assert not so.duong_thong(lat, lon, lat, lon, alt)


@can_du_lieu
def test_ep_tranh_hinh_hoc_cho_vung_han_che():
    """NOTAM cấm hẳn một vùng hạn chế → ép được, và gỡ lại được."""
    so = SoVungNguyHiem()
    so.nap_prd(_TEP_PRD, CHI_CO_TEN)
    v = so.lay("VVR19")
    lat, lon = v.tam_xap_xi()

    so.dat_trang_thai("VVR19", True, t_sim=0.0, tranh_hinh_hoc=True)
    assert not so.duong_thong(lat, lon, lat, lon, 10000.0), "ép rồi mà vẫn lọt"

    so.dat_trang_thai("VVR19", True, t_sim=0.0, tranh_hinh_hoc=False)
    assert so.duong_thong(lat, lon, lat, lon, 10000.0)


@can_du_lieu
def test_dat_trang_thai_khong_lam_mat_co_ep():
    """Đổi biên đệm/dải cao KHÔNG được âm thầm đặt lại cờ ép tránh."""
    so = SoVungNguyHiem()
    so.nap_prd(_TEP_PRD, CHI_CO_TEN)
    so.dat_trang_thai("VVR19", True, t_sim=0.0, tranh_hinh_hoc=True)
    so.dat_trang_thai("VVR19", True, t_sim=1.0, buffer_nm=7.0)
    v = so.lay("VVR19")
    assert v.buffer_nm == 7.0
    assert v.tranh_hinh_hoc is True, "cờ ép bị mất khi chỉ đổi biên đệm"


def test_o_may_CB_luon_tranh_hinh_hoc():
    """Ổ mây không có hạng P/R/D nhưng dứt khoát phải tránh."""
    so = SoVungNguyHiem()
    so.them_cb("CB01", 10.0, 106.0, ban_kinh_nm=5.0)
    assert so.lay("CB01").tranh_hinh_hoc is True
    assert not so.duong_thong(10.0, 106.0, 10.0, 106.0, 10000.0)


def test_them_cb_theo_hang_cua_ma():
    """Vùng tròn cũng theo hạng P/R/D suy từ mã, không chỉ vùng nạp từ kho.

    Nếu không thì cùng một mã `VVR19` sẽ cư xử hai kiểu tuỳ lối tạo: nạp từ
    geojson thì không tránh, dựng bằng `them_cb` thì tránh.
    """
    so = SoVungNguyHiem()
    so.them_cb("CB-01", 10.0, 106.0, 5.0)
    assert so.lay("CB-01").tranh_hinh_hoc is True
    so.them_cb("VVR19", 11.0, 107.0, 5.0, loai=LOAI_PRD)
    assert so.lay("VVR19").tranh_hinh_hoc is False
    so.them_cb("VVP9", 12.0, 108.0, 5.0, loai=LOAI_PRD)
    assert so.lay("VVP9").tranh_hinh_hoc is True


# ===========================================================================
# TRÔI THEO GIÓ — `troi_huong_deg`/`troi_kt` khai từ P0 mà tới 30/12 chưa gì dùng
#
# Vị trí tính theo DẠNG ĐÓNG (`tâm_gốc + vận_tốc × Δt_sim`), không cộng dồn mỗi
# tick. Cộng dồn thì vị trí phụ thuộc SỐ LẦN gọi: gọi hai lần trong cùng một
# giây sim là ổ mây đi gấp đôi, và `DTMULT` khác nhau cho quỹ đạo khác nhau.
#
# LƯU Ý KHI ĐẶT SỐ LIỆU THỬ: ở đúng `bán kính + biên đệm` thì phép so `<=` do
# dấu phẩy động quyết định — đã gặp 30/12, cùng một độ lệch 0,16667° (= 10,0 NM
# với r=5 + đệm=5) cho kết quả khác nhau tuỳ tâm đặt thẳng hay do trôi tới. Đừng
# đặt mẫu ĐÚNG trên ngưỡng; chừa biên rõ ràng.
# ===========================================================================


def test_troi_dung_quang_duong_theo_toc_do():
    """60 kt phải đi đúng 1 NM mỗi phút sim."""
    so = SoVungNguyHiem()
    so.them_cb("CB-01", 10.0, 106.0, 8.0, t_sim=0.0)
    assert so.dat_gio("CB-01", 90.0, 60.0, t_sim=0.0)
    for giay, mong in ((60, 1.0), (600, 10.0), (3600, 60.0)):
        so.cap_nhat_troi(float(giay))
        v = so.lay("CB-01")
        d = cu_ly_nm(10.0, 106.0, v.tam[0], v.tam[1])
        assert abs(d - mong) < 0.1, f"t={giay}s: đi {d:.2f} NM, mong {mong}"


def test_troi_la_dang_dong_khong_cong_don():
    """Gọi nhiều lần ở CÙNG `t_sim` phải ra đúng một chỗ."""
    so = SoVungNguyHiem()
    so.them_cb("CB-01", 10.0, 106.0, 8.0, t_sim=0.0)
    so.dat_gio("CB-01", 90.0, 60.0, t_sim=0.0)
    so.cap_nhat_troi(1800.0)
    mot_lan = so.lay("CB-01").tam
    for _ in range(5):
        so.cap_nhat_troi(1800.0)
    assert so.lay("CB-01").tam == mot_lan, "cộng dồn: gọi nhiều lần đi xa hơn"


def test_troi_khong_phu_thuoc_nhip_goi():
    """Nhảy thẳng tới t=1800 phải trùng với đi từng bước 60 s tới 1800."""
    a = SoVungNguyHiem()
    a.them_cb("CB-01", 10.0, 106.0, 8.0, t_sim=0.0)
    a.dat_gio("CB-01", 45.0, 40.0, t_sim=0.0)
    a.cap_nhat_troi(1800.0)

    b = SoVungNguyHiem()
    b.them_cb("CB-01", 10.0, 106.0, 8.0, t_sim=0.0)
    b.dat_gio("CB-01", 45.0, 40.0, t_sim=0.0)
    for t in range(0, 1801, 60):
        b.cap_nhat_troi(float(t))

    assert a.lay("CB-01").tam == b.lay("CB-01").tam


def test_troi_KHONG_dung_vao_t_doi_s():
    """`t_doi_s` nghĩa là 'lần gần nhất đổi TRẠNG THÁI' — trôi không được chạm.

    Cập nhật nó mỗi tick thì mọi vùng mãi mãi 'vừa mới đổi' và `on_dinh_tu()`
    (bộ chống dao động) hết tác dụng.
    """
    so = SoVungNguyHiem()
    so.them_cb("CB-01", 10.0, 106.0, 8.0, t_sim=7.0)
    so.dat_gio("CB-01", 90.0, 60.0, t_sim=7.0)
    so.cap_nhat_troi(3600.0)
    assert so.lay("CB-01").t_doi_s == 7.0
    assert so.on_dinh_tu("CB-01") == 7.0


def test_doi_gio_giua_chung_khong_lam_nhay_vi_tri():
    """Đặt gió mới phải ĐẶT LẠI mốc, nếu không ổ mây nhảy sang chỗ khác."""
    so = SoVungNguyHiem()
    so.them_cb("CB-01", 10.0, 106.0, 8.0, t_sim=0.0)
    so.dat_gio("CB-01", 90.0, 60.0, t_sim=0.0)
    so.cap_nhat_troi(1800.0)
    truoc = so.lay("CB-01").tam

    so.dat_gio("CB-01", 180.0, 30.0, t_sim=1800.0)
    so.cap_nhat_troi(1800.0)
    assert so.lay("CB-01").tam == truoc, "đổi gió làm ổ mây nhảy vị trí"


def test_toc_do_0_thi_dung_yen():
    so = SoVungNguyHiem()
    so.them_cb("CB-01", 10.0, 106.0, 8.0, t_sim=0.0)
    so.dat_gio("CB-01", 90.0, 0.0, t_sim=0.0)
    so.cap_nhat_troi(7200.0)
    assert so.lay("CB-01").tam == (10.0, 106.0)
    assert so.dang_troi() == []


def test_vung_PRD_da_giac_khong_troi():
    """Chỉ vùng HÌNH TRÒN mới trôi; đa giác P/R/D đứng yên."""
    so = SoVungNguyHiem()
    so.dang_ky(VungNguyHiem(
        ma="VVD32", loai=LOAI_PRD,
        gioi_han=GioiHanCao(0.0, math.inf, True, "", "test"),
        dinh=((9.95, 105.95), (10.05, 105.95), (10.05, 106.05), (9.95, 106.05)),
        bat=True,
    ))
    assert so.dat_gio("VVD32", 90.0, 60.0, t_sim=0.0) is False
    assert so.cap_nhat_troi(3600.0) == 0


def test_o_may_TROI_toi_thi_doan_bay_bi_chan():
    """Phép kiểm HỆ QUẢ: ổ mây trôi tới thì đoạn bay đang thông hoá bị chặn.

    Đây mới là lý do tính năng này tồn tại — nếu chỉ đổi toạ độ mà hình học
    không đổi theo thì đúng kiểu hỏng "không sập, chỉ là không làm gì".

    Đặt mẫu CHỪA BIÊN rõ ràng khỏi ngưỡng `bán kính + biên đệm` = 10 NM: bắt đầu
    cách 20 NM (thông chắc chắn), kết thúc cách 2 NM (chặn chắc chắn).
    """
    so = SoVungNguyHiem()
    a, b = (10.0, 106.0), (10.0, 106.4)
    # Tâm cách đoạn 20 NM về phía Nam; r=5 + đệm=5 nên còn thoáng 10 NM.
    so.them_cb("CB-01", 10.0 - 20.0 / 60.0, 106.2, 5.0, buffer_nm=5.0, t_sim=0.0)
    assert so.duong_thong(a[0], a[1], b[0], b[1], 10000.0), "chưa trôi mà đã chặn"

    # Trôi lên Bắc 60 kt: sau 18 phút đi 18 NM, còn cách đoạn 2 NM -> chặn.
    so.dat_gio("CB-01", 0.0, 60.0, t_sim=0.0)
    so.cap_nhat_troi(18.0 * 60.0)
    assert not so.duong_thong(a[0], a[1], b[0], b[1], 10000.0), "trôi tới mà không chặn"


# ----------------------------------------------------------------------
# Lọc cửa vào TMC theo vùng nguy hiểm (`holding_stack.chon_diem(..., so=)`)
# ----------------------------------------------------------------------


class _CuaGia:
    """Cửa vào TMC tối giản — chỉ cần `diem`/`lat`/`lon` cho phép lọc."""

    def __init__(self, diem: str, lat: float, lon: float) -> None:
        self.diem, self.lat, self.lon = diem, lat, lon


class _TauGia:
    def __init__(self, lat: float, lon: float, alt_ft: float = 10000.0) -> None:
        self.lat, self.lon, self.alt_ft = lat, lon, alt_ft


def _cua_thong(so, tb, h):
    from bluesky.plugins.webfts_atc.holding_stack import HoldingStack
    return HoldingStack._cua_thong(so, tb, h)


def test_cua_vao_bi_o_may_chan_thi_bi_loai():
    """Chặng thẳng tới cửa vào cắt ổ mây ⇒ cửa đó KHÔNG còn là ứng viên.

    Vì sao phải lọc ngay từ khâu CHỌN: khi tàu bay đã vào hệ khu chờ thì
    `delay_tiers._tranh_sua` tự miễn trừ nó (`if ctl.cho.dang_cho(cs)`), nên
    không còn tầng nào canh chặng vào/ra khu chờ nữa.

    Hình học đặt có biên rõ ràng: tàu bay ở 10,0°N/106,0°E, cửa ở cùng vĩ tuyến
    cách 24 NM về Đông; ổ mây r=5 + đệm=5 = 10 NM đặt ĐÚNG trên đoạn đó.
    """
    so = SoVungNguyHiem()
    tb = _TauGia(10.0, 106.0)
    cua = _CuaGia("TEGAR", 10.0, 106.0 + 24.0 / 60.0)
    assert _cua_thong(so, tb, cua), "sổ rỗng mà đã loại cửa"

    so.them_cb("CB-B", 10.0, 106.0 + 12.0 / 60.0, 5.0, buffer_nm=5.0, t_sim=0.0)
    assert not _cua_thong(so, tb, cua), "mây nằm trên chặng mà cửa vẫn được chọn"


def test_cua_vao_ngoai_tam_may_van_duoc_chon():
    """Phép kiểm ĐỐI CHỨNG — không được loại nhầm cửa còn dùng tốt.

    Đây là nửa thứ hai bắt buộc: một bộ lọc loại SẠCH mọi cửa cũng làm bài trên
    xanh, nhưng khi đó `chon_diem` trả None và M3 rơi xuống tầng 1 ở mọi ca.
    Tái lập đúng ca đã đo trên `VVLT-WX-GATE-B`: UNVOR cách tâm mây 21,2 NM và
    chặng tới nó thoáng, nên bộ lọc PHẢI giữ nó — chính vì giữ mà VJC1902 vẫn
    vào được khu chờ, và lỗ còn lại nằm ở chỗ khác (miễn trừ `dang_cho`).
    """
    so = SoVungNguyHiem()
    so.them_cb("CB-B", 10.0, 106.0, 5.0, buffer_nm=5.0, t_sim=0.0)
    tb = _TauGia(10.0 + 15.0 / 60.0, 106.0 + 15.0 / 60.0)
    # Cửa nằm xa về phía Đông Bắc; đoạn tới nó không đi qua tâm mây.
    cua = _CuaGia("UNVOR", 10.0 + 25.0 / 60.0, 106.0 + 25.0 / 60.0)
    assert _cua_thong(so, tb, cua), "chặng thoáng mà cửa bị loại"


def test_thieu_toa_do_thi_khong_loai_cua():
    """Không đủ dữ liệu thì GIỮ cửa, không loại.

    Loại vì "không biết" sẽ âm thầm bỏ sạch ứng viên ở những sân chưa số hoá
    toạ độ khu chờ, và không ai lần ra vì sao M3 đột nhiên chỉ còn tầng 1.
    """
    so = SoVungNguyHiem()
    so.them_cb("CB-B", 10.0, 106.0, 50.0, buffer_nm=5.0, t_sim=0.0)
    tb = _TauGia(10.0, 106.0)
    assert _cua_thong(so, tb, _CuaGia("X", None, None))
