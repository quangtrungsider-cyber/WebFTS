"""Kiểm bộ ước lượng tải bổ sung cho vị trí trực ACC.

Chốt lại các bẫy ĐÃ GẶP khi dựng bộ này:

* **Bẫy đơn vị** — suất thoại tính theo TÀU BAY PHÂN BIỆT, nên phải nhân với
  `so_tau_bay` cả ngày của phân khu, KHÔNG nhân với số tàu bay từng cửa sổ. Một
  tàu bay hiện diện qua hàng chục cửa sổ.
* **Bẫy tính hai lần** — `atwi_analyzer.py:288` lọc vị trí trực theo MÃ ICAO, nên
  bản ghi tổng trung tâm (`VVHN`) liệt đủ 8 vị trí kèm `so_tau_bay` của CẢ ACC.
  Bản đầu lấy hết → mỗi vị trí ra hai dòng, dòng dưới gán nhầm 1.920 tàu bay cho
  một phân khu.
* **Bẫy ánh xạ** — họ `STANDBY` từng gộp cả "stand by" lẫn "radio check" rồi ánh
  xạ sang `SYSTEM_DEGRADED` (25 s/lần). Đo được 79/126 lượt (63 %) là "stand by"
  TRẦN — câu hoãn lại thường gặp nhất, không phải sự cố. Tách ra làm ACC
  `SYSTEM_DEGRADED` giảm từ 1,933 xuống 0,867 lần/tàu bay.
"""

from __future__ import annotations

import importlib.util
import json
import os
import sys

import pytest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_TEP = os.path.join(GOC, "FTS Server", "tools", "tai_acc_bo_sung_tu_thoai.py")
_spec = importlib.util.spec_from_file_location("tai_acc_bo_sung_tu_thoai", _TEP)
assert _spec and _spec.loader
T = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = T
_spec.loader.exec_module(T)

TEP_VI_TRI = os.path.join(GOC, "FTS Server", "data", "atwi_positions.json")
TEP_THOAI = os.path.join(GOC, "FTS Server", "data", "huan_lenh_thuc_te.json")


@pytest.fixture(scope="module")
def vi_tri_ds() -> list[dict]:
    return T.nap_json(TEP_VI_TRI)


@pytest.fixture(scope="module")
def thoai() -> dict:
    if not os.path.exists(TEP_THOAI):
        pytest.skip(f"chưa có {TEP_THOAI}")
    return T.nap_json(TEP_THOAI)


# ---------------------------------------------------------------------------
# Không tính hai lần
# ---------------------------------------------------------------------------


def _dv(loai: str, tau_bay: int, vi_tri: list[dict]) -> dict:
    return {"loai": loai, "so_tau_bay": tau_bay, "vi_tri_truc": vi_tri}


def test_bo_qua_ban_ghi_tong_trung_tam(vi_tri_ds: list[dict]) -> None:
    """Bản ghi `VVHN` trần phải bị bỏ — nếu không mỗi vị trí ra hai dòng."""
    vt = [{"id": "pos-vvhn-pk4-ec", "soKSVKL": 1, "ATWI_toan_cuoc": 10.0,
           "ATWI_dinh": 20.0}]
    don_vi = {
        "VVHN": _dv("acc_tong", 1920, vt),       # tổng trung tâm — phải bỏ
        "VVHN-4": _dv("acc_phan_khu", 1063, vt),  # phân khu — phải tính
    }
    chuoi = {"VVHN": [{"so_tau_bay": 5, "atwi_chua_kep": 10.0}],
             "VVHN-4": [{"so_tau_bay": 5, "atwi_chua_kep": 10.0}]}
    ra = T.tinh_bo_sung(don_vi, chuoi, vi_tri_ds,
                        {"WEATHER_DEVIATION": 0.667},
                        {"WEATHER_DEVIATION": 20.0},
                        {"availableSecondsPerAtcoPerHour": 3600}, 300.0)
    assert len(ra) == 1, f"phải đúng một dòng, đang có {len(ra)}"
    assert ra[0]["don_vi"] == "VVHN-4"
    assert ra[0]["so_tau_bay_ngay"] == 1063, "phải lấy số tàu bay của PHÂN KHU"


def test_vi_tri_cua_phan_khu_khac_khong_duoc_tinh(vi_tri_ds: list[dict]) -> None:
    """Bản ghi phân khu 4 vẫn liệt cả 8 vị trí của ACC — chỉ nhận `pk4`."""
    vt = [
        {"id": "pos-vvhn-pk1-ec", "soKSVKL": 1, "ATWI_toan_cuoc": 1.0, "ATWI_dinh": 2.0},
        {"id": "pos-vvhn-pk4-ec", "soKSVKL": 1, "ATWI_toan_cuoc": 1.0, "ATWI_dinh": 2.0},
        {"id": "pos-vvhn-pk4-plc", "soKSVKL": 1, "ATWI_toan_cuoc": 1.0, "ATWI_dinh": 2.0},
    ]
    don_vi = {"VVHN-4": _dv("acc_phan_khu", 1063, vt)}
    chuoi = {"VVHN-4": [{"so_tau_bay": 5, "atwi_chua_kep": 1.0}]}
    ra = T.tinh_bo_sung(don_vi, chuoi, vi_tri_ds,
                        {"WEATHER_DEVIATION": 0.5, "MILITARY_COORD": 0.5},
                        {"WEATHER_DEVIATION": 20.0, "MILITARY_COORD": 20.0},
                        {"availableSecondsPerAtcoPerHour": 3600}, 300.0)
    assert {r["vi_tri"] for r in ra} == {"pos-vvhn-pk4-ec", "pos-vvhn-pk4-plc"}


def test_moi_vi_tri_acc_that_chi_ra_mot_dong(vi_tri_ds: list[dict]) -> None:
    """Chạy trên đúng 22 vị trí ACC thật: không vị trí nào lặp."""
    tep = os.path.join(GOC, "results", "atwi_thang11", T.NGAY_DINH,
                       "atwi_chi_so_thanh_phan.json")
    if not os.path.exists(tep):
        pytest.skip("chưa có bản chạy track-based để đối chiếu")
    tp = T.nap_json(tep)
    chuoi = {k: [{"so_tau_bay": 1, "atwi_chua_kep": 0.0}] for k in tp["don_vi"]}
    ra = T.tinh_bo_sung(tp["don_vi"], chuoi, vi_tri_ds,
                        {"WEATHER_DEVIATION": 0.667},
                        {"WEATHER_DEVIATION": 20.0},
                        {"availableSecondsPerAtcoPerHour": 3600}, 300.0)
    ids = [r["vi_tri"] for r in ra]
    assert len(ids) == len(set(ids)), "có vị trí bị tính nhiều lần"


# ---------------------------------------------------------------------------
# Không tính chồng lên đường track
# ---------------------------------------------------------------------------


def test_handoff_coord_khong_duoc_bo_sung() -> None:
    """Đường track đo HANDOFF_COORD bằng số lần chuyển giao phân khu THẬT.

    VVHN-4: `so_lan_chuyen_giao_phan_khu_vao_co_so` = 574. Cộng thêm suất thoại
    là tính hai lần đúng một đại lượng.
    """
    assert "HANDOFF_COORD" in T.MA_TRACK_DA_PHU


@pytest.mark.parametrize(
    "ma", ["SURV_SCAN", "TRAFFIC_COUNT_MONITOR", "CONFLICT_CHECK", "STCA_RESPONSE",
           "VECTOR_OR_DIRECT", "ALTITUDE_CHANGE", "SPEED_CONTROL"])
def test_ma_duong_track_da_phu_khong_duoc_bo_sung(ma: str) -> None:
    assert ma in T.MA_TRACK_DA_PHU


def test_suat_acc_chi_giu_ma_vi_tri_acc_co_khai(thoai: dict,
                                                vi_tri_ds: list[dict]) -> None:
    """Không được bổ sung mã mà ACC không khai.

    `tests/test_atwi_vi_tri_ksvkl.py` cấm gán RUNWAY_SEQUENCE /
    RUNWAY_VISUAL_SCAN / AIRPORT_SURFACE_FEEDBACK cho ACC. Bảng suất thoại của
    bàn ACC vẫn có hai mã đầu (vì bản chép có sân bay lẫn vào), nên phải lọc.
    """
    suat = T.suat_acc(thoai, vi_tri_ds)
    assert suat, "phải có ít nhất một mã bổ sung được"
    for cam in ("AIRPORT_SURFACE_FEEDBACK", "RUNWAY_SEQUENCE",
                "RUNWAY_VISUAL_SCAN"):
        assert cam not in suat, f"{cam} không được bổ sung cho ACC"
    assert set(suat) <= {"WEATHER_DEVIATION", "MILITARY_COORD",
                         "SYSTEM_DEGRADED", "CROSS_SECTOR_COORD"}


# ---------------------------------------------------------------------------
# Bẫy đơn vị: nhân theo NGÀY, không theo cửa sổ
# ---------------------------------------------------------------------------


def test_nhan_theo_so_tau_bay_ca_ngay_khong_theo_cua_so(
        vi_tri_ds: list[dict]) -> None:
    """Số lần tác vụ = suất × `so_tau_bay` CẢ NGÀY, bất kể có bao nhiêu cửa sổ.

    Nhân theo từng cửa sổ sẽ đếm thừa đúng bằng số cửa sổ mà tàu bay hiện diện.
    """
    vt = [{"id": "pos-vvhn-pk4-ec", "soKSVKL": 1, "ATWI_toan_cuoc": 0.0,
           "ATWI_dinh": 0.0}]
    don_vi = {"VVHN-4": _dv("acc_phan_khu", 100, vt)}
    it_cua_so = {"VVHN-4": [{"so_tau_bay": 10, "atwi_chua_kep": 0.0}]}
    nhieu_cua_so = {"VVHN-4": [{"so_tau_bay": 10, "atwi_chua_kep": 0.0}] * 20}
    args = (vi_tri_ds, {"WEATHER_DEVIATION": 2.0}, {"WEATHER_DEVIATION": 20.0},
            {"availableSecondsPerAtcoPerHour": 3600}, 300.0)
    a = T.tinh_bo_sung(don_vi, it_cua_so, *args)[0]
    b = T.tinh_bo_sung(don_vi, nhieu_cua_so, *args)[0]
    assert a["tac_vu_bo_sung"]["WEATHER_DEVIATION"]["so_lan_uoc_luong"] == 200.0
    assert (a["tac_vu_bo_sung"]["WEATHER_DEVIATION"]["so_lan_uoc_luong"]
            == b["tac_vu_bo_sung"]["WEATHER_DEVIATION"]["so_lan_uoc_luong"]), \
        "số lần KHÔNG được phụ thuộc số cửa sổ"
    assert a["giay_bo_sung"] == b["giay_bo_sung"] == pytest.approx(4000.0)


def test_rai_theo_cua_so_giu_nguyen_tong_ngay(vi_tri_ds: list[dict]) -> None:
    """Phép rải chỉ phân bổ, không được tạo thêm hay làm mất giây công việc."""
    vt = [{"id": "pos-vvhn-pk4-ec", "soKSVKL": 1, "ATWI_toan_cuoc": 0.0,
           "ATWI_dinh": 0.0}]
    don_vi = {"VVHN-4": _dv("acc_phan_khu", 100, vt)}
    # phân bố rất lệch: một cửa sổ đông, ba cửa sổ vắng
    chuoi = {"VVHN-4": [{"so_tau_bay": n, "atwi_chua_kep": 0.0}
                        for n in (40, 1, 1, 1)]}
    r = T.tinh_bo_sung(don_vi, chuoi, vi_tri_ds, {"WEATHER_DEVIATION": 1.0},
                       {"WEATHER_DEVIATION": 20.0},
                       {"availableSecondsPerAtcoPerHour": 3600}, 300.0)[0]
    assert r["giay_bo_sung"] == pytest.approx(100 * 1.0 * 20.0)
    # đỉnh phải rơi vào cửa sổ đông nhất: 40/43 phần của 2000 s trên 300 s
    assert r["ATWI_bo_sung_dinh"] == pytest.approx(
        100.0 * (2000.0 * 40 / 43) / 300.0, rel=1e-3)


def test_khong_vo_khi_phan_khu_khong_co_cua_so_nao(vi_tri_ds: list[dict]) -> None:
    vt = [{"id": "pos-vvhn-pk4-ec", "soKSVKL": 1, "ATWI_toan_cuoc": 0.0,
           "ATWI_dinh": 0.0}]
    ra = T.tinh_bo_sung({"VVHN-4": _dv("acc_phan_khu", 100, vt)}, {},
                        vi_tri_ds, {"WEATHER_DEVIATION": 1.0},
                        {"WEATHER_DEVIATION": 20.0},
                        {"availableSecondsPerAtcoPerHour": 3600}, 300.0)
    assert ra[0]["ATWI_bo_sung_toan_cuoc"] == 0.0
    assert ra[0]["so_cua_so"] == 0


# ---------------------------------------------------------------------------
# Bẫy ánh xạ: "stand by" không phải sự cố hệ thống
# ---------------------------------------------------------------------------


def test_stand_by_khong_phai_system_degraded() -> None:
    """Đo được 79/126 lượt họ cũ là "stand by" trần — câu hoãn lại, không phải sự cố."""
    from tools.trich_huan_lenh_thuc_te import MA_ATWI, xep_ho

    assert MA_ATWI["STANDBY"] is None
    assert MA_ATWI["RADIO_DEGRADED"] == "SYSTEM_DEGRADED"
    assert xep_ho("VN123 STAND BY") == ["STANDBY"]
    assert "RADIO_DEGRADED" not in xep_ho("VN123 STAND BY")


def test_dau_hieu_lien_lac_hong_van_vao_system_degraded() -> None:
    """Kiểm chiều ngược: chữa dương tính giả mà mất dương tính thật thì vô ích."""
    from tools.trich_huan_lenh_thuc_te import xep_ho

    for cau in ("VN123 SAY AGAIN", "RADIO CHECK ON 125 DECIMAL 5",
                "HOW DO YOU READ ME"):
        assert "RADIO_DEGRADED" in xep_ho(cau), cau


def test_suat_system_degraded_acc_da_giam_sau_khi_tach(thoai: dict) -> None:
    """Trước khi tách: 1,933 lần/tàu bay. Sau: phải thấp hơn rõ rệt."""
    acc = thoai["atwi_theo_vi_tri"]["theo_loai_vi_tri"]["ACC"]["tac_vu"]
    v = acc.get("SYSTEM_DEGRADED")
    assert v is not None
    assert v["tren_1_tau_bay"] < 1.5, (
        "suất SYSTEM_DEGRADED của ACC đang cao như trước khi tách họ STANDBY —"
        " kiểm lại xem 'stand by' có bị gộp lại vào SYSTEM_DEGRADED không"
    )


# ---------------------------------------------------------------------------
# Ranh giới: không được gộp vào con số chính thức
# ---------------------------------------------------------------------------


def test_ket_qua_tach_bach_chinh_thuc_va_uoc_luong(vi_tri_ds: list[dict]) -> None:
    """Ba cột phải tách bạch, và cột ước lượng đúng bằng tổng hai cột kia."""
    vt = [{"id": "pos-vvhn-pk4-plc", "soKSVKL": 1, "ATWI_toan_cuoc": 30.56,
           "ATWI_dinh": 105.38}]
    don_vi = {"VVHN-4": _dv("acc_phan_khu", 1063, vt)}
    chuoi = {"VVHN-4": [{"so_tau_bay": 5, "atwi_chua_kep": 50.0}] * 10}
    r = T.tinh_bo_sung(don_vi, chuoi, vi_tri_ds, {"MILITARY_COORD": 0.467},
                       {"MILITARY_COORD": 20.0},
                       {"availableSecondsPerAtcoPerHour": 3600}, 300.0)[0]
    assert r["ATWI_chinh_thuc_toan_cuoc"] == 30.56
    assert r["ATWI_uoc_luong_toan_cuoc"] == pytest.approx(
        r["ATWI_chinh_thuc_toan_cuoc"] + r["ATWI_bo_sung_toan_cuoc"], abs=0.02)


def test_khong_dau_vao_duong_track() -> None:
    """Phép khoá bên đường track phải còn nguyên — xem docstring của bộ tính."""
    tep = os.path.join(GOC, "tests", "test_atwi_tsn_lt_48chuyen.py")
    if not os.path.exists(tep):
        pytest.skip(f"chưa có {tep}")
    with open(tep, encoding="utf-8") as f:
        nguon = f.read()
    assert "def test_tac_vu_khong_co_trong_kich_ban_phai_bang_0" in nguon, (
        "phép khoá 'không được bịa tải cho thời tiết/quân sự/suy giảm/mặt đất'"
        " đã biến mất — đọc lại trước khi coi là được phép đấu nguồn thoại vào"
        " bản ghi kịch bản"
    )


def test_tep_ket_qua_neu_ro_la_uoc_luong() -> None:
    tep = os.path.join(GOC, "FTS Server", "data", "tai_acc_bo_sung.json")
    if not os.path.exists(tep):
        pytest.skip(f"chưa có {tep}")
    with open(tep, encoding="utf-8") as f:
        d = json.load(f)
    assert "ƯỚC LƯỢNG" in d["mo_ta"]
    assert "KHÔNG sửa và KHÔNG thay con số chính thức" in d["mo_ta"]
    assert d["ma_track_da_phu_khong_bo_sung"]
    assert len(d["han_che"]) >= 5


# ---------------------------------------------------------------------------
# Gộp nhiều ngày
# ---------------------------------------------------------------------------


def test_gop_giu_tach_bach_ba_cot() -> None:
    """Gộp nhiều ngày KHÔNG được trộn phần đo được với phần ước lượng.

    `ty_trong_bo_sung_percent` là thước đo mức phụ thuộc vào nguồn mềm — mất nó
    thì người đọc không biết bao nhiêu phần con số dựa trên mẫu 15 tàu bay.
    """
    theo_ngay = {
        "2026-11-01": [{"don_vi": "VVHN-4", "vi_tri": "pos-vvhn-pk4-plc",
                        "ten": "", "vai_tro": "PLC", "so_ksvkl": 1,
                        "so_tau_bay_ngay": 1000,
                        "ATWI_chinh_thuc_toan_cuoc": 20.0,
                        "ATWI_bo_sung_toan_cuoc": 30.0,
                        "ATWI_uoc_luong_toan_cuoc": 50.0,
                        "ATWI_uoc_luong_dinh": 90.0}],
        "2026-11-02": [{"don_vi": "VVHN-4", "vi_tri": "pos-vvhn-pk4-plc",
                        "ten": "", "vai_tro": "PLC", "so_ksvkl": 1,
                        "so_tau_bay_ngay": 800,
                        "ATWI_chinh_thuc_toan_cuoc": 20.0,
                        "ATWI_bo_sung_toan_cuoc": 10.0,
                        "ATWI_uoc_luong_toan_cuoc": 30.0,
                        "ATWI_uoc_luong_dinh": 50.0}],
    }
    r = T.gop_nhieu_ngay(theo_ngay, 85.0)[0]
    assert r["chinh_thuc_tb"] == 20.0
    assert r["bo_sung_tb"] == 20.0
    assert r["uoc_luong_tb"] == 40.0
    assert r["ty_trong_bo_sung_percent"] == 50.0
    assert r["so_ngay_dinh_vuot_nguong"] == 1
    assert r["uoc_luong_dinh_ngay"] == "2026-11-01"
    assert r["so_tau_bay_tb_moi_ngay"] == 900.0
