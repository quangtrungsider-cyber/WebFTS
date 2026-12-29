"""Kiểm bộ tính tải từng vị trí trực từ KẾ HOẠCH BAY.

Chốt lại các lỗi ĐÃ ĐO ĐƯỢC trên dữ liệu thật, để không ai vô tình đặt lại:

* Bản nháp đầu phát toàn bộ lượt của sân cho MỌI vị trí, nên `app-arr` và
  `app-tmc` ra **số y hệt nhau** — dấu hiệu rõ ràng là sai, vì phân khu đến và
  phân khu đi không cùng làm một việc. Chiều cất/hạ vốn có sẵn, chỉ bị vứt đi.
* 30/88 vị trí là `-ctr-` (sân lẻ, một người làm cả đài + tiếp cận + mặt đất) và
  bộ phân loại bàn trực đầu tiên bỏ sót hẳn, khiến chúng không nhận suất nào —
  `pos-vvcs-ctr-ec` ra 3,0 % trong khi bản chạy track-based ra 65,5 %.
* Chiều bay phải căn theo ĐỊA LÝ `adep`/`ades`, KHÔNG theo cột `trang_thai` —
  bẫy số 3 của bộ dữ liệu (`docs/FPL_THANG11_DATA_AUDIT.md`).
"""

from __future__ import annotations

import importlib.util
import os
import sys

import pytest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_TEP = os.path.join(GOC, "FTS Server", "tools", "tai_vi_tri_tu_ke_hoach_bay.py")
_spec = importlib.util.spec_from_file_location("tai_vi_tri_tu_ke_hoach_bay", _TEP)
assert _spec and _spec.loader
T = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = T
_spec.loader.exec_module(T)


# ---------------------------------------------------------------------------
# Chiều cất / hạ
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("ma", "mong_doi"),
    [
        ("pos-vvts-app-arr-ec", {"ha"}),
        ("pos-vvts-app-arr-plc", {"ha"}),
        ("pos-vvts-app-tmc-ec", {"cat"}),
        ("pos-vvts-app-tmc-plc", {"cat"}),
        ("pos-vvts-twr-ec", {"cat", "ha"}),
        ("pos-vvts-gcu", {"cat", "ha"}),
        ("pos-vvcs-ctr-ec", {"cat", "ha"}),
    ],
)
def test_chieu_phu_trach(ma: str, mong_doi: set[str]) -> None:
    assert T.chieu_phu_trach(ma) == frozenset(mong_doi)


def test_arr_va_tmc_khong_duoc_ra_so_y_het_nhau() -> None:
    """Lỗi của bản nháp đầu: cả hai cùng nhận toàn bộ lượt của sân."""
    chuyen_bay = [
        {
            "nguon": "cat_ha",
            "ngay": "2026-11-29",
            "movement_tai_vn": 1,
            "adep": "VVTS",
            "ades": "WSSS",
            "gio_cat_utc": 3600,
            "gio_ha_utc": None,
        },
        {
            "nguon": "cat_ha",
            "ngay": "2026-11-29",
            "movement_tai_vn": 1,
            "adep": "WSSS",
            "ades": "VVTS",
            "gio_cat_utc": None,
            "gio_ha_utc": 3600,
        },
        {
            "nguon": "cat_ha",
            "ngay": "2026-11-29",
            "movement_tai_vn": 1,
            "adep": "WSSS",
            "ades": "VVTS",
            "gio_cat_utc": None,
            "gio_ha_utc": 3900,
        },
    ]
    dem, _ = T.phoi_nhiem(chuyen_bay, "2026-11-29", 300.0)
    assert sum(sum(w.values()) for (s, c), w in dem.items() if c == "cat") == 1
    assert sum(sum(w.values()) for (s, c), w in dem.items() if c == "ha") == 2

    vi_tri = [
        {
            "id": "pos-vvts-app-arr-ec",
            "icao": "VVTS",
            "atcoCount": 1,
            "name": "ARR",
            "taskCodes": ["SURV_SCAN"],
        },
        {
            "id": "pos-vvts-app-tmc-ec",
            "icao": "VVTS",
            "atcoCount": 1,
            "name": "TMC",
            "taskCodes": ["SURV_SCAN"],
        },
    ]
    tong_hop, _, _ = T.tinh(
        dem,
        vi_tri,
        {"APP": {}},
        {"SURV_SCAN": 4.0},
        {"availableSecondsPerAtcoPerHour": 3600},
        300.0,
    )
    theo_ma = {r["vi_tri"]: r for r in tong_hop}
    assert theo_ma["pos-vvts-app-arr-ec"]["so_luot"] == 2
    assert theo_ma["pos-vvts-app-tmc-ec"]["so_luot"] == 1
    assert (
        theo_ma["pos-vvts-app-arr-ec"]["tong_giay"]
        != theo_ma["pos-vvts-app-tmc-ec"]["tong_giay"]
    )


def test_chieu_can_theo_dia_ly_khong_theo_trang_thai() -> None:
    """Bẫy 3 của bộ dữ liệu: `trang_thai` là TRẠNG THÁI BẢN GHI.

    Bản ghi mã `ARR` mà đường bay `VVNB→WMKK` là chuyến RỜI Việt Nam — phải tính
    là một lượt CẤT ở VVNB, không phải lượt hạ.
    """
    chuyen_bay = [
        {
            "nguon": "cat_ha",
            "ngay": "2026-11-29",
            "movement_tai_vn": 1,
            "trang_thai": "ARR",
            "adep": "VVNB",
            "ades": "WMKK",
            "gio_cat_utc": 7200,
            "gio_ha_utc": 14400,
        }
    ]
    dem, _ = T.phoi_nhiem(chuyen_bay, "2026-11-29", 300.0)
    assert ("VVNB", "cat") in dem
    assert ("VVNB", "ha") not in dem
    assert ("WMKK", "ha") not in dem, "sân nước ngoài không sinh lượt nào"


def test_bo_qua_ban_ghi_khong_movement() -> None:
    """Bản ghi `CNL` (huỷ) có `movement_tai_vn` = 0 thì không được tính."""
    chuyen_bay = [
        {
            "nguon": "cat_ha",
            "ngay": "2026-11-29",
            "movement_tai_vn": 0,
            "trang_thai": "CNL",
            "adep": "VVTS",
            "ades": "VVNB",
            "gio_cat_utc": 3600,
            "gio_ha_utc": 7200,
        }
    ]
    dem, kk = T.phoi_nhiem(chuyen_bay, "2026-11-29", 300.0)
    assert dem == {}
    assert kk["so_ban_ghi_khong_movement"] == 1


def test_qua_canh_khong_sinh_luot_san_bay() -> None:
    """Nhóm quá cảnh không cất/hạ ở sân nào — phải bị loại khỏi phơi nhiễm."""
    chuyen_bay = [
        {
            "nguon": "qc_mb",
            "ngay": "2026-11-29",
            "movement_tai_vn": 0,
            "adep": "VVTS",
            "ades": "VVNB",
            "gio_cat_utc": 3600,
            "gio_ha_utc": 7200,
        }
    ]
    dem, _ = T.phoi_nhiem(chuyen_bay, "2026-11-29", 300.0)
    assert dem == {}


def test_chuyen_bay_noi_dia_sinh_hai_luot_o_hai_san() -> None:
    chuyen_bay = [
        {
            "nguon": "cat_ha",
            "ngay": "2026-11-29",
            "movement_tai_vn": 2,
            "adep": "VVTS",
            "ades": "VVNB",
            "gio_cat_utc": 3600,
            "gio_ha_utc": 10800,
        }
    ]
    dem, kk = T.phoi_nhiem(chuyen_bay, "2026-11-29", 300.0)
    assert kk["so_luot_tinh_duoc"] == 2
    assert sum(dem[("VVTS", "cat")].values()) == 1
    assert sum(dem[("VVNB", "ha")].values()) == 1


# ---------------------------------------------------------------------------
# Phân loại bàn trực
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("ma", "ban"),
    [
        ("pos-vvts-twr-ec", "TWR"),
        ("pos-vvts-app-arr-ec", "APP"),
        ("pos-vvts-gcu", "GCU"),
        ("pos-vvcs-ctr-ec", "CTR"),
        ("pos-vvhn-acc-pk1-ec", "ACC"),
    ],
)
def test_loai_ban_truc(ma: str, ban: str) -> None:
    assert T.loai_ban_truc(ma, "") == ban


def test_moi_vi_tri_that_deu_phan_loai_duoc() -> None:
    """Không vị trí nào trong 88 vị trí thật được rơi vào KHAC.

    30 vị trí `-ctr-` từng rơi vào đây và vì thế không nhận suất thoại nào.
    """
    tep = os.path.join(GOC, "FTS Server", "data", "atwi_positions.json")
    khac = [
        p["id"]
        for p in T.nap_json(tep)
        if T.loai_ban_truc(p["id"], p.get("name", "")) == "KHAC"
    ]
    assert not khac, f"vị trí chưa phân loại được bàn trực: {khac}"


def test_ctr_muon_suat_cua_twr_va_duoc_danh_dau() -> None:
    """Mượn suất thì phải NÓI RÕ là mượn, không được giấu."""
    assert T.ban_lay_suat("CTR") == "TWR"
    assert T.ban_lay_suat("TWR") == "TWR"

    vi_tri = [
        {
            "id": "pos-vvcs-ctr-ec",
            "icao": "VVCS",
            "atcoCount": 1,
            "name": "CTR Côn Sơn",
            "taskCodes": ["WEATHER_DEVIATION"],
        }
    ]
    dem = {("VVCS", "cat"): __import__("collections").Counter({0: 3})}
    tong_hop, _, _ = T.tinh(
        dem,
        vi_tri,
        {"TWR": {"WEATHER_DEVIATION": 2.0}},
        {"WEATHER_DEVIATION": 20.0},
        {"availableSecondsPerAtcoPerHour": 3600},
        300.0,
    )
    r = tong_hop[0]
    assert r["loai_ban"] == "CTR"
    assert r["suat_lay_tu_ban"] == "TWR"
    assert r["suat_la_bi_danh"] is True
    assert r["tac_vu"]["WEATHER_DEVIATION"]["so_lan"] == pytest.approx(6.0)


def test_ctr_khong_cong_don_ba_ban() -> None:
    """Một tàu bay chỉ cần mỗi tác vụ một lần, dù một người hay ba người làm.

    Cộng TWR+APP+GCU là tính ba lần cùng một việc.
    """
    assert set(T.BI_DANH_BAN_TRUC.values()) == {"TWR"}


# ---------------------------------------------------------------------------
# Phép tính
# ---------------------------------------------------------------------------


def test_khong_chia_cho_khong_khi_khong_co_cua_so() -> None:
    tong_hop, chuoi, _ = T.tinh(
        {},
        [
            {
                "id": "pos-x-twr-ec",
                "icao": "VVTS",
                "atcoCount": 1,
                "taskCodes": ["SURV_SCAN"],
            }
        ],
        {},
        {"SURV_SCAN": 4.0},
        {"availableSecondsPerAtcoPerHour": 3600},
        300.0,
    )
    assert tong_hop == [] and chuoi == []


def test_task_codes_rong_van_ra_ban_ghi_khong_vo() -> None:
    """`pos-vvpq-twr-gcu-coord` có taskCodes rỗng — phải báo chứ không nổ."""
    import collections

    dem = {("VVPQ", "cat"): collections.Counter({0: 2})}
    vi_tri = [
        {
            "id": "pos-vvpq-twr-gcu-coord",
            "icao": "VVPQ",
            "atcoCount": 1,
            "name": "Trực hiệp đồng",
            "taskCodes": [],
        }
    ]
    tong_hop, _, _ = T.tinh(
        dem, vi_tri, {}, {}, {"availableSecondsPerAtcoPerHour": 3600}, 300.0
    )
    assert tong_hop[0]["ATWI_max_percent"] == 0.0
    assert "taskCodes rỗng" in tong_hop[0]["ghi_chu"]


def test_atwi_toan_cuoc_tinh_tren_ca_dai_thoi_gian() -> None:
    """`ATWI_toan_cuoc` phải chia cho sức chứa của CẢ dải, kể cả cửa sổ rỗng.

    Đây là định nghĩa của bản chạy track-based; khác định nghĩa thì hai bảng
    không đặt cạnh nhau so được.
    """
    import collections

    # hai cửa sổ có chuyến, cách nhau 9 cửa sổ rỗng -> dải = 11 cửa sổ
    dem = {("VVTS", "cat"): collections.Counter({0: 1, 10: 1})}
    vi_tri = [
        {
            "id": "pos-vvts-twr-ec",
            "icao": "VVTS",
            "atcoCount": 1,
            "taskCodes": ["SURV_SCAN"],
        }
    ]
    tong_hop, _, _ = T.tinh(
        dem,
        vi_tri,
        {"TWR": {}},
        {"SURV_SCAN": 4.0},
        {"availableSecondsPerAtcoPerHour": 3600},
        300.0,
    )
    r = tong_hop[0]
    assert r["so_cua_so_co_chuyen"] == 2
    assert r["so_cua_so_toan_cuoc"] == 11
    # 2 lượt x 1 lần x 4 s = 8 s; sức chứa mỗi cửa sổ = 300 s
    assert r["tong_giay"] == pytest.approx(8.0)
    assert r["ATWI_toan_cuoc_percent"] == pytest.approx(
        round(100.0 * 8.0 / (11 * 300.0), 2)
    )
    assert r["ATWI_tb_percent"] > r["ATWI_toan_cuoc_percent"]


def test_hai_tac_vu_giam_sat_khong_lay_suat_thoai() -> None:
    """SURV_SCAN / TRAFFIC_COUNT_MONITOR = 1 lần mỗi tàu bay mỗi cửa sổ.

    Đó là định nghĩa của hàm sản phẩm (`atwi_analyzer.py:378-379`). Lấy suất
    thoại cho hai mã này là đổi định nghĩa giữa chừng.
    """
    assert T.TAC_VU_THEO_SO_TAU_BAY == frozenset({"SURV_SCAN", "TRAFFIC_COUNT_MONITOR"})
    thoai = {
        "atwi_theo_vi_tri": {
            "theo_loai_vi_tri": {
                "TWR": {
                    "tac_vu": {
                        "SURV_SCAN": {"tren_1_tau_bay": 9.9},
                        "WEATHER_DEVIATION": {"tren_1_tau_bay": 2.0},
                    }
                }
            }
        }
    }
    assert T.suat_thoai(thoai)["TWR"] == {"WEATHER_DEVIATION": 2.0}


def test_tac_vu_can_quy_dao_khong_duoc_bia() -> None:
    """Kế hoạch bay không có quỹ đạo -> không được đoán xung đột."""
    import collections

    dem = {("VVTS", "cat"): collections.Counter({0: 5})}
    vi_tri = [
        {
            "id": "pos-vvts-twr-ec",
            "icao": "VVTS",
            "atcoCount": 1,
            "taskCodes": ["CONFLICT_CHECK", "STCA_RESPONSE", "SURV_SCAN"],
        }
    ]
    tong_hop, _, _ = T.tinh(
        dem,
        vi_tri,
        {"TWR": {"CONFLICT_CHECK": 0.8}},
        {"CONFLICT_CHECK": 8.0, "STCA_RESPONSE": 15.0, "SURV_SCAN": 4.0},
        {"availableSecondsPerAtcoPerHour": 3600},
        300.0,
    )
    r = tong_hop[0]
    assert sorted(r["khong_do_duoc"]) == ["CONFLICT_CHECK", "STCA_RESPONSE"]
    assert "CONFLICT_CHECK" not in r["tac_vu"], (
        "có suất thoại cũng không được dùng: mã này cần quỹ đạo mới đo đúng,"
        " và bản chạy track-based đã đo rồi — dùng cả hai là tính hai lần"
    )


def test_doi_chung_chi_ra_vi_tri_truoc_day_bang_0() -> None:
    """Phép đối chứng là thứ cho thấy nguồn thoại thay đổi gì.

    Vị trí GCU khai đúng một mã `AIRPORT_SURFACE_FEEDBACK`, mã mà engine không
    bao giờ sinh ra — nên không có nguồn thoại thì nó chấm đúng 0.
    """
    import collections

    dem = {("VVTS", "cat"): collections.Counter({0: 4})}
    vi_tri = [
        {
            "id": "pos-vvts-gcu",
            "icao": "VVTS",
            "atcoCount": 1,
            "name": "GCU",
            "taskCodes": ["AIRPORT_SURFACE_FEEDBACK"],
        }
    ]
    tong_hop, _, _ = T.tinh(
        dem,
        vi_tri,
        {"GCU": {"AIRPORT_SURFACE_FEEDBACK": 6.0}},
        {"AIRPORT_SURFACE_FEEDBACK": 16.0},
        {"availableSecondsPerAtcoPerHour": 3600},
        300.0,
    )
    dc = T.doi_chung_khong_co_thoai(tong_hop, {"AIRPORT_SURFACE_FEEDBACK": 16.0})
    assert dc["so_vi_tri_truoc_day_bang_0"] == 1
    assert dc["vi_tri_truoc_day_bang_0"] == ["pos-vvts-gcu"]
    assert tong_hop[0]["tong_giay"] == pytest.approx(4 * 6.0 * 16.0)


def test_doi_chieu_track_tra_ve_none_khi_thieu_tep() -> None:
    """Thiếu bản chạy đối chiếu thì báo không có, không được giả vờ đã đối chiếu."""
    assert T.doi_chieu_voi_track([], os.path.join(GOC, "khong-ton-tai.json")) is None


def test_phat_hien_cap_ec_plc_trung_task_codes() -> None:
    """Cặp EC/PLC khai trùng khít thì phép tách chỉ có trên tên.

    Đo được trên dữ liệu thật: 16/38 cặp trùng khít, tất cả là sân lẻ `-ctr-`,
    cả hai vị trí nhận đủ 14 mã nên cùng một việc tính hai lần và hai vị trí
    luôn ra số y hệt nhau (cả bộ track-based cũng vậy: VVDB 17,6 cho cả hai).
    """
    ds = [
        {"id": "pos-x-ctr-ec", "taskCodes": ["SURV_SCAN", "HANDOFF_COORD"]},
        {"id": "pos-x-ctr-plc", "taskCodes": ["HANDOFF_COORD", "SURV_SCAN"]},
        {"id": "pos-y-twr-ec", "taskCodes": ["SURV_SCAN"]},
        {"id": "pos-y-twr-plc", "taskCodes": ["HANDOFF_COORD"]},
    ]
    kq = T.cap_ec_plc_trung_task_codes(ds)
    assert kq["tong_so_cap_ec_plc"] == 2
    assert kq["so_cap_trung_khit"] == 1
    assert kq["cap_trung_khit"][0]["ec"] == "pos-x-ctr-ec"


def test_cap_ec_plc_task_codes_rong_khong_tinh_la_trung() -> None:
    """Hai vị trí cùng rỗng thì là thiếu khai báo, không phải trùng khít."""
    ds = [
        {"id": "pos-z-ctr-ec", "taskCodes": []},
        {"id": "pos-z-ctr-plc", "taskCodes": []},
    ]
    assert T.cap_ec_plc_trung_task_codes(ds)["so_cap_trung_khit"] == 0


def test_muc_do_khop_do_tren_toan_bo_vi_tri() -> None:
    """Chỉ nhìn vài dòng đầu bảng là tự lừa mình.

    Sắp theo đỉnh của bản track thì sân lớn lên đầu và trông rất khớp
    (291,9 vs 276,1), trong khi phần đuôi lệch tới 12 lần. Phải có thống kê
    trên CẢ tập.
    """
    import json
    import tempfile

    track = {
        "don_vi": {
            "VVTS": {
                "vi_tri_truc": [
                    {"id": "a", "ATWI_dinh": 100.0, "ATWI_toan_cuoc": 50.0},
                    {"id": "b", "ATWI_dinh": 10.0, "ATWI_toan_cuoc": 5.0},
                ]
            }
        }
    }
    tong_hop = [
        {
            "vi_tri": "a",
            "loai_ban": "TWR",
            "vai_tro": "EC",
            "ATWI_max_percent": 105.0,
            "ATWI_toan_cuoc_percent": 52.0,
        },
        {
            "vi_tri": "b",
            "loai_ban": "TWR",
            "vai_tro": "EC",
            "ATWI_max_percent": 90.0,
            "ATWI_toan_cuoc_percent": 45.0,
        },
    ]
    with tempfile.TemporaryDirectory() as tm:
        tep = os.path.join(tm, "atwi_chi_so_thanh_phan.json")
        with open(tep, "w", encoding="utf-8") as f:
            json.dump(track, f)
        kq = T.doi_chieu_voi_track(tong_hop, tep)
    assert kq is not None
    mk = kq["muc_do_khop"]
    assert mk["so_vi_tri_co_ca_hai_so"] == 2
    assert mk["ty_le_cao_nhat"] == pytest.approx(9.0)  # 90/10 — phần đuôi lệch
    assert mk["so_vi_tri_trong_khoang_25_percent"] == 1
