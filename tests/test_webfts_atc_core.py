"""Kiểm lớp nền của plugin KSVKL ảo `webfts_atc` (Milestone 1).

Trọng tâm KHÔNG phải "mã có chạy không" mà là **hàng rào an toàn có thật sự ép
được không**: plugin mặc định TẮT, chế độ SHADOW không phát lệnh nào, lỗi trong
vòng lặp không làm sập engine, và `RESET` xoá sạch state.

Vì sao nạp plugin qua `Plugin.load()` chứ không `import` thẳng: bộ dò plugin của
engine đăng ký tên module là ``bluesky.plugins.webfts_atc.__init__``, khiến
`__init__.py` chạy HAI lần và sinh ra hai đối tượng module. Chỉ đường nạp thật
mới lộ ra lỗi "hai singleton" — `import` thẳng thì không. Có một test riêng
(:func:`test_nap_qua_duong_that_chi_co_mot_singleton`) canh đúng chỗ đó.

    python -m pytest tests/test_webfts_atc_core.py -q
"""

from __future__ import annotations

import math
import os
import sys

import pytest

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_FTS = os.path.join(_REPO, "FTS Server")

pytest.importorskip("numpy")
if not os.path.isdir(os.path.join(_FTS, "bluesky")):
    pytest.skip("Không tìm thấy engine Vatm-Engine", allow_module_level=True)

if _FTS not in sys.path:
    sys.path.insert(0, _FTS)

import bluesky as bs  # noqa: E402
from bluesky.plugins.webfts_atc import config as vatc_config  # noqa: E402
from bluesky.plugins.webfts_atc.clearance_logger import ClearanceLogger  # noqa: E402
from bluesky.plugins.webfts_atc.flight_state import (  # noqa: E402
    FlightStateStore,
    Loai,
    Pha,
)

SO_LO_DIEM_PHU_LUC_A = 97


# ---------------------------------------------------------------------------
# Fixture: dựng engine MỘT lần cho cả phiên (bs.init tốn vài giây)
# ---------------------------------------------------------------------------


@pytest.fixture(scope="session")
def engine():
    """Dựng engine headless và nạp plugin qua đúng đường nạp của engine."""
    bs.init(mode="sim", detached=True)
    from bluesky.core.plugin import Plugin

    Plugin.find_plugins("sim")
    assert "WEBFTS_ATC" in Plugin.plugins, "Engine không dò thấy plugin WEBFTS_ATC"
    if "WEBFTS_ATC" not in Plugin.loaded_plugins:
        ok, msg = Plugin.load("WEBFTS_ATC")
        assert ok, f"Nạp plugin thất bại: {msg}"
    return bs


@pytest.fixture
def vatc(engine, tmp_path):
    """Singleton plugin, đặt lại về trạng thái TẮT sau mỗi test.

    Nhật ký được chuyển hướng sang `tmp_path`: `VATC_ON` mở tệp nhật ký thật, và
    nếu không đổi thư mục thì mỗi lượt chạy test sẽ rải hàng chục tệp `.jsonl`
    vào `FTS Server/output/vatc` của cây dự án.
    """
    import bluesky.plugins.webfts_atc as pkg

    e = pkg.WebftsAtc.instance()
    thu_muc_that = e.logger.thu_muc
    e.logger.thu_muc = tmp_path
    yield e
    e.logger.dong()
    e.logger.thu_muc = thu_muc_that
    e.enabled = False
    e.che_do = "OFF"
    e.flights.xoa_sach()
    e.logger.xoa_sach()
    e.trang_thai_fua.clear()
    e.so_loi = 0
    e.loi_cuoi = ""
    e._lenh_tick_nay = 0


@pytest.fixture
def bat_lenh(monkeypatch):
    """Chặn mọi lệnh đi xuống engine và ghi lại — để đếm lệnh đã phát."""
    da_phat: list[str] = []
    monkeypatch.setattr(bs.stack, "stack", lambda cmd, *a, **kw: da_phat.append(cmd))
    return da_phat


# ---------------------------------------------------------------------------
# 1. Mặc định TẮT
# ---------------------------------------------------------------------------


def test_mac_dinh_tat_sau_khi_nap_plugin(vatc):
    """Nạp plugin KHÔNG được bật nó."""
    assert vatc.enabled is False
    assert vatc.che_do == "OFF"


def test_tick_khi_tat_khong_lam_gi(vatc, bat_lenh):
    """Vòng lặp 1 Hz phải thoát ở dòng đầu khi chưa bật: 0 tick, 0 lệnh."""
    truoc = vatc.so_tick
    for _ in range(5):
        vatc.update()
    assert vatc.so_tick == truoc, "update() đã chạy thân hàm dù plugin đang TẮT"
    assert bat_lenh == []


def test_cau_hinh_ep_mac_dinh_tat():
    """Bộ nạp cấu hình phải từ chối cấu hình nới lỏng hàng rào an toàn."""
    c = vatc_config.nap_cau_hinh()
    assert c["khoa_cung"]["mac_dinh_tat"] is True
    assert c["khoa_cung"]["tu_tat_khi_loi"] is True
    assert c["khoa_cung"]["xoa_state_khi_reset"] is True


@pytest.mark.parametrize(
    "sua, mong_doi",
    [
        ({"mac_dinh_tat": False}, "mac_dinh_tat"),
        ({"tu_tat_khi_loi": False}, "tu_tat_khi_loi"),
        ({"xoa_state_khi_reset": False}, "xoa_state_khi_reset"),
        ({"lenh_duoc_phep": ["ALT", "MOVE"]}, "MOVE"),
        ({"lenh_duoc_phep": []}, "lenh_duoc_phep"),
    ],
)
def test_cau_hinh_tu_choi_noi_long_khoa_cung(sua, mong_doi):
    """Không được phép tắt hàng rào an toàn bằng cách sửa tệp cấu hình."""
    from bluesky.plugins.webfts_atc.config import LoiCauHinh, _kiem_khoa_cung

    khoa = {
        "mac_dinh_tat": True,
        "tu_tat_khi_loi": True,
        "xoa_state_khi_reset": True,
        "lenh_duoc_phep": ["ALT", "SPD"],
    }
    khoa.update(sua)
    with pytest.raises(LoiCauHinh) as e:
        _kiem_khoa_cung(khoa)
    assert mong_doi in str(e.value)


# ---------------------------------------------------------------------------
# 2. VATC_ON đổi chế độ
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("che_do", ["SHADOW", "RULE_ONLY", "HYBRID_AI"])
def test_vatc_on_doi_che_do(vatc, che_do):
    ok, _ = vatc.vatc_on("VVLT", che_do)
    assert ok
    assert vatc.che_do == che_do
    assert vatc.enabled is True
    assert vatc.san_bay == "VVLT"


def test_vatc_on_che_do_off_khong_bat(vatc):
    ok, _ = vatc.vatc_on("VVLT", "OFF")
    assert ok
    assert vatc.che_do == "OFF"
    assert vatc.enabled is False


def test_vatc_on_qua_duong_stack_that(vatc, engine):
    """Gọi qua stack thật — chứng minh chú thích tham số `'txt'` phân tích được.

    Bẫy đã vấp: `from __future__ import annotations` biến `arg: 'txt'` thành
    chuỗi `"'txt'"`, engine không tìm thấy parser và LẶNG LẼ bỏ qua tham số —
    `VATC_ON VVLT,RULE_ONLY` khi đó chạy với toàn giá trị mặc định mà không báo
    lỗi gì. Test này là chốt chặn cho lỗi đó.
    """
    bs.stack.stack("VATC_ON VVLT,RULE_ONLY,4.5,C1")
    bs.sim.step()
    assert vatc.che_do == "RULE_ONLY", "tham số `mode` không tới được hàm"
    assert vatc.san_bay == "VVLT"
    assert vatc.cau_hinh_chc == "C1", "tham số `cfg` không tới được hàm"
    assert vatc.phan_cach_nm == pytest.approx(4.5), "tham số `sep` không tới được hàm"


def test_vatc_off_tat_han(vatc):
    vatc.vatc_on("VVLT", "RULE_ONLY")
    assert vatc.enabled is True
    ok, _ = vatc.vatc_off()
    assert ok
    assert vatc.enabled is False
    assert vatc.che_do == "OFF"


def test_vatc_on_tu_choi_che_do_la(vatc):
    ok, msg = vatc.vatc_on("VVLT", "TOAN_QUYEN")
    assert ok is False
    assert "TOAN_QUYEN" in msg
    assert vatc.enabled is False


def test_vatc_on_tu_choi_san_bay_la(vatc):
    ok, msg = vatc.vatc_on("VVNB", "SHADOW")
    assert ok is False
    assert "VVNB" in msg
    assert vatc.enabled is False


def test_vatc_on_tu_choi_cau_hinh_chc_la(vatc):
    ok, msg = vatc.vatc_on("VVLT", "SHADOW", -1.0, "C9")
    assert ok is False
    assert "C9" in msg
    assert vatc.enabled is False


def test_vatc_on_mac_dinh_cau_hinh_C2(vatc):
    """Bỏ trống `cfg` thì lấy C2 — cấu hình danh định ≈ 75% (Bảng 26 R2)."""
    vatc.vatc_on("VVLT", "SHADOW")
    assert vatc.cau_hinh_chc == "C2"
    ha, cat = vatc.model.chc_dang_dung("C2")
    assert (ha, cat) == ("23R", "23L")


def test_cac_lenh_chua_hien_thuc_bao_ro_rang(vatc):
    """`VATC_ASK` vẫn thuộc phần sau; `VATC_SWING_RWY` nay đã hiện thực."""
    ok, msg = vatc.vatc_ask("")
    assert ok is False
    assert "chưa hiện thực" in msg


def test_swing_rwy_tu_choi_sach_khi_plugin_dang_tat(vatc):
    """Đã hiện thực (`runway_swing`) nhưng phải từ chối sạch khi plugin chưa bật."""
    vatc.enabled = False
    ok, msg = vatc.vatc_swing_rwy("C1")
    assert ok is False
    assert "Chưa bật" in msg


def test_vatc_fua_ghi_nhan_trang_thai(vatc):
    vatc.vatc_on("VVLT", "SHADOW")
    ok, msg = vatc.vatc_fua("KV466C", "ON")
    assert ok
    assert vatc.trang_thai_fua["KV466C"] == "ON"
    # Khu chờ thay thế khi KV466C hoạt động: TEGAR -> UNVOR (Bảng 30/32, TC-06)
    assert "UNVOR" in msg

    ok, msg = vatc.vatc_fua("KV466C", "KHONG_BIET")
    assert ok is False
    assert vatc.trang_thai_fua["KV466C"] == "ON", "trạng thái bị sửa dù lệnh bị từ chối"


def _vung_tranh_ngang(vatc) -> str:
    """Mã một vùng THẬT đang mang cờ tránh-ngang và CÓ đa giác."""
    so = vatc.controller.vung_nguy_hiem
    return next(m for m, v in sorted(so._vung.items())
                if v.gioi_han.tranh_ngang and v.dinh)


def test_vatc_fua_dat_dai_cao_go_co_tranh_ngang(vatc):
    """Đặt sàn/trần phải GỠ cờ tránh-ngang và ghi rõ nguồn là NGƯỜI DÙNG.

    22/74 vùng mang cờ này vì nguồn AIXM không quy đổi được cao độ, nên chúng
    chắn mọi mực bay. Đây là lối để người trực đưa số thật của NOTAM vào.
    """
    vatc.vatc_on("VVLT", "SHADOW")
    so = vatc.controller.vung_nguy_hiem
    ma = _vung_tranh_ngang(vatc)

    ok, msg = vatc.vatc_fua(ma, "ON", 0.0, 9000.0, 5.0)
    assert ok, msg
    v = so.lay(ma)
    assert v.gioi_han.tranh_ngang is False
    assert (v.gioi_han.san_ft, v.gioi_han.tran_ft) == (0.0, 9000.0)
    assert v.buffer_nm == 5.0
    assert v.gioi_han.nguon == so.NGUON_NGUOI_DUNG
    assert "GỠ" in msg and "NGƯỜI DÙNG" in msg


def test_vatc_fua_dai_cao_that_su_loc_theo_muc_bay(vatc):
    """Không chỉ đổi số: đoạn bay NGOÀI dải cao phải hết bị chặn.

    Đây mới là phép kiểm thật — đổi trường mà hình học không đổi theo thì đúng
    kiểu hỏng "không sập, chỉ là không làm gì".
    """
    vatc.vatc_on("VVLT", "SHADOW")
    so = vatc.controller.vung_nguy_hiem
    ma = _vung_tranh_ngang(vatc)
    tam = so.lay(ma).tam_xap_xi()
    a, b = (tam[0], tam[1] - 0.6), (tam[0], tam[1] + 0.6)

    def chan(alt):
        return bool(so.vung_cat_doan(a[0], a[1], b[0], b[1], alt))

    vatc.vatc_fua(ma, "ON")
    assert chan(5000) and chan(13000) and chan(35000), "tránh ngang phải chắn hết"

    vatc.vatc_fua(ma, "ON", 0.0, 9000.0)
    assert chan(5000) and not chan(13000) and not chan(35000)

    vatc.vatc_fua(ma, "ON", 10000.0, 20000.0)
    assert not chan(5000) and chan(13000) and not chan(35000)


def test_vatc_fua_bien_dem_doi_pham_vi_chan(vatc):
    """Biên đệm rộng ra thì điểm vốn nằm ngoài phải thành nằm trong."""
    vatc.vatc_on("VVLT", "SHADOW")
    so = vatc.controller.vung_nguy_hiem
    ma = _vung_tranh_ngang(vatc)
    tam = so.lay(ma).tam_xap_xi()

    vatc.vatc_fua(ma, "ON", -1.0, -1.0, 3.0)
    lon = tam[1]
    while so.lay(ma).cu_ly_toi_bien_nm(tam[0], lon) < 5.0:
        lon += 0.002
    assert not so.lay(ma).chua_diem(tam[0], lon, 13000.0)

    vatc.vatc_fua(ma, "ON", -1.0, -1.0, 8.0)
    assert so.lay(ma).chua_diem(tam[0], lon, 13000.0)


def test_vatc_fua_san_cao_hon_tran_bi_tu_choi(vatc):
    """Nguồn tự mâu thuẫn thì KHÔNG tự hoán đổi — bắt người dùng gõ lại."""
    vatc.vatc_on("VVLT", "SHADOW")
    so = vatc.controller.vung_nguy_hiem
    ma = _vung_tranh_ngang(vatc)
    truoc = so.lay(ma).gioi_han

    ok, msg = vatc.vatc_fua(ma, "ON", 20000.0, 5000.0)
    assert ok is False
    assert "hoán đổi" in msg
    assert so.lay(ma).gioi_han == truoc, "dải cao bị sửa dù lệnh bị từ chối"


def test_vatc_fua_tu_choi_thi_KHONG_doi_trang_thai_fua(vatc):
    """Lệnh bị từ chối vì dải cao mâu thuẫn phải để `trang_thai_fua` NGUYÊN.

    Hai nguồn trạng thái (dict phẳng cho tầng 1, sổ vùng cho tầng 2) phải cùng
    đúng hoặc cùng không đổi. Nếu dict kịp đổi còn sổ thì không, một lệnh báo
    LỖI vẫn đổi được phương thức khu chờ — đúng kiểu lỗi nửa vời khó thấy nhất.

    Dùng nhánh "chỉ đặt TRẦN thấp hơn sàn đang có": nó đi qua được phép kiểm
    sớm (vì chỉ có một đầu) rồi mới bị sổ vùng bác.
    """
    vatc.vatc_on("VVLT", "SHADOW")
    so = vatc.controller.vung_nguy_hiem
    ma = _vung_tranh_ngang(vatc)

    assert vatc.vatc_fua(ma, "ON", 10000.0, 20000.0)[0]
    assert vatc.trang_thai_fua[ma] == "ON"
    g_truoc = so.lay(ma).gioi_han

    ok, msg = vatc.vatc_fua(ma, "OFF", -1.0, 5000.0)
    assert ok is False, msg
    assert vatc.trang_thai_fua[ma] == "ON", "dict đổi dù lệnh bị từ chối"
    assert so.lay(ma).gioi_han == g_truoc
    assert so.lay(ma).bat is True, "vùng bị tắt dù lệnh bị từ chối"


def test_vatc_fua_san_0_ft_khong_bi_coi_la_bo_qua(vatc):
    """Sàn `0` là trị số HỢP LỆ (mặt đất), không phải "không đặt".

    Quy ước bỏ qua là `-1`. Gộp 0 với "bỏ qua" thì mọi vùng từ mặt đất lên đều
    đặt hụt sàn mà không ai thấy.
    """
    vatc.vatc_on("VVLT", "SHADOW")
    so = vatc.controller.vung_nguy_hiem
    ma = _vung_tranh_ngang(vatc)
    ok, _ = vatc.vatc_fua(ma, "ON", 0.0, 4000.0)
    assert ok
    assert so.lay(ma).gioi_han.san_ft == 0.0
    assert so.lay(ma).gioi_han.tranh_ngang is False


def test_vatc_fua_chi_dat_san_thi_tran_vo_han(vatc):
    """Chỉ biết sàn: trần thành vô hạn, KHÔNG lấy số rác của vùng tránh-ngang."""
    vatc.vatc_on("VVLT", "SHADOW")
    so = vatc.controller.vung_nguy_hiem
    ma = _vung_tranh_ngang(vatc)
    ok, msg = vatc.vatc_fua(ma, "ON", 3000.0)
    assert ok, msg
    g = so.lay(ma).gioi_han
    assert g.san_ft == 3000.0
    assert g.tran_ft == math.inf
    assert "vô hạn" in msg


def test_vatc_fua_vung_chi_co_ten_bao_ro_bo_qua_dai_cao(vatc):
    """Vùng không có đa giác: nhận bật/tắt nhưng phải NÓI RÕ dải cao bị bỏ qua."""
    vatc.vatc_on("VVLT", "SHADOW")
    ok, msg = vatc.vatc_fua("KV466C", "ON", 0.0, 9000.0, 5.0)
    assert ok
    assert "BỊ BỎ QUA" in msg


def test_vatc_fua_vung_han_che_ON_khong_bi_tang_2_chan(vatc):
    """`VVR19,ON` phải bật vùng NHƯNG không bẻ hướng — và nói rõ điều đó.

    Quyết định 29/12/2026 dựa trên vết thật: 18/45 chuyến bay xuyên VVR19
    (Biên Hoà) khi vùng hoạt động, còn 0/45 chuyến vào vùng cấm VVP4.
    """
    vatc.vatc_on("VVLT", "SHADOW")
    so = vatc.controller.vung_nguy_hiem
    ok, msg = vatc.vatc_fua("VVR19", "ON")
    assert ok
    v = so.lay("VVR19")
    lat, lon = v.tam_xap_xi()
    assert so.dang_bat("VVR19") is True, "vùng phải được bật"
    assert so.duong_thong(lat, lon, lat, lon, 10000.0), "hạn chế mà vẫn chặn"
    assert "KHÔNG vòng" in msg and "AVOID" in msg


def test_vatc_fua_AVOID_ep_tranh_vung_han_che(vatc):
    """`VVR19,AVOID` = bật VÀ ép tránh hình học (NOTAM cấm hẳn lần này)."""
    vatc.vatc_on("VVLT", "SHADOW")
    so = vatc.controller.vung_nguy_hiem
    ok, msg = vatc.vatc_fua("VVR19", "AVOID")
    assert ok, msg
    v = so.lay("VVR19")
    lat, lon = v.tam_xap_xi()
    assert so.dang_bat("VVR19") is True
    assert not so.duong_thong(lat, lon, lat, lon, 10000.0), "AVOID mà vẫn lọt"
    assert "SẼ vòng tránh" in msg
    # `AVOID` phải ghi `trang_thai_fua` là ON để tầng 1 vẫn đổi khu chờ.
    assert vatc.trang_thai_fua["VVR19"] == "ON"


def test_vatc_fua_vung_cam_ON_thi_chan(vatc):
    """Đối chứng: `VVP4,ON` (cấm bay) phải chặn ngay, không cần AVOID."""
    vatc.vatc_on("VVLT", "SHADOW")
    so = vatc.controller.vung_nguy_hiem
    ok, msg = vatc.vatc_fua("VVP4", "ON")
    assert ok
    v = so.lay("VVP4")
    lat, lon = v.tam_xap_xi()
    alt = (v.gioi_han.san_ft + v.gioi_han.tran_ft) / 2.0
    assert not so.duong_thong(lat, lon, lat, lon, alt)
    assert "SẼ vòng tránh" in msg


def test_vatc_fua_trang_thai_la_bi_tu_choi_co_goi_y_AVOID(vatc):
    vatc.vatc_on("VVLT", "SHADOW")
    ok, msg = vatc.vatc_fua("VVR19", "KHONG_BIET")
    assert ok is False
    assert "AVOID" in msg


def test_vatc_cb_move_giu_nguyen_loai_vung(vatc):
    """Dời một vùng tròn loại `PRD` KHÔNG được biến nó thành ổ mây.

    `them_cb()` dựng LẠI vùng và mặc định `loai="CB"`, nên `VATC_CB_MOVE` quên
    truyền `loai=cu.loai` sẽ lật nhãn từ `MIL_AVOID` sang `WX_AVOID` — ATWI đếm
    sang mã khác mà không ai thấy. Đúng kiểu hỏng "tròn ≠ mây" mà lớp nhãn theo
    loại vừa sinh ra để chặn.
    """
    from bluesky.plugins.webfts_atc.hazard_manager import LOAI_PRD

    vatc.vatc_on("VVLT", "SHADOW")
    so = vatc.controller.vung_nguy_hiem
    so.them_cb("QS-01", 10.90, 107.20, 8.0, loai=LOAI_PRD)
    assert so.lay("QS-01").loai == LOAI_PRD

    ok, msg = vatc.vatc_cb_move("QS-01", 10.95, 107.25)
    assert ok, msg
    assert so.lay("QS-01").loai == LOAI_PRD, "dời xong bị đổi thành ổ mây"


def test_vatc_status_hien_dong_vung_prd(vatc):
    """`VATC_STATUS` phải nhắc tới vùng P/R/D và nêu vùng đang bật.

    Trước đây dòng này CHỈ có trong trả lời của `VATC_ON`, nên bật `VVD32` xong
    gõ `VATC_STATUS` thì không thấy gì và tưởng chưa bật.
    """
    vatc.vatc_on("VVLT", "SHADOW")
    ma = _vung_tranh_ngang(vatc)
    vatc.vatc_fua(ma, "ON")

    ok, msg = vatc.vatc_status()
    assert ok
    assert "Vùng P/R/D" in msg
    assert ma in msg


def test_vatc_status_neu_ro_dai_cao_de_tay(vatc):
    """Dải cao do người dùng đặt phải HIỆN RA kèm ghi chú không phải số của kho."""
    vatc.vatc_on("VVLT", "SHADOW")
    ma = _vung_tranh_ngang(vatc)

    _, truoc = vatc.vatc_status()
    assert "ĐÈ TAY" not in truoc

    vatc.vatc_fua(ma, "ON", 0.0, 9000.0, 5.0)
    _, sau = vatc.vatc_status()
    assert "ĐÈ TAY" in sau
    assert "không phải số của kho" in sau


def test_vatc_fua_vatc_on_xoa_moi_de_tay(vatc):
    """`VATC_ON` nạp lại sổ từ kho nên đè tay phải MẤT — đã ghi trong trợ giúp."""
    vatc.vatc_on("VVLT", "SHADOW")
    ma = _vung_tranh_ngang(vatc)
    vatc.vatc_fua(ma, "ON", 0.0, 9000.0, 5.0)
    assert vatc.controller.vung_nguy_hiem.lay(ma).gioi_han.tranh_ngang is False

    vatc.vatc_on("VVLT", "SHADOW")
    v = vatc.controller.vung_nguy_hiem.lay(ma)
    assert v.gioi_han.tranh_ngang is True, "đè tay sống sót qua VATC_ON"
    assert v.bat is False, "vùng phải về TẮT sau khi nạp lại"


# ---------------------------------------------------------------------------
# 3. Chế độ SHADOW phát 0 lệnh
# ---------------------------------------------------------------------------


def test_shadow_phat_0_lenh(vatc, bat_lenh):
    """SHADOW phải GHI huấn lệnh nhưng KHÔNG gửi gì xuống engine."""
    vatc.vatc_on("VVLT", "SHADOW")
    bat_lenh.clear()

    vatc.flights.lay_hoac_tao("HVN123", loai=Loai.ARR)
    for lenh, tham_so in (("ALT", "FL120"), ("SPD", "230"), ("HDG", "270")):
        assert vatc.phat_huan_lenh("HVN123", lenh, tham_so) is False

    assert bat_lenh == [], f"SHADOW đã phát lệnh xuống engine: {bat_lenh}"
    assert vatc.logger.so_luong() == 3, "SHADOW phải vẫn ghi nhật ký"
    assert vatc.logger.so_luong(chi_da_phat=True) == 0


def test_rule_only_phat_duoc_lenh(vatc, bat_lenh):
    """Đối chứng cho test trên: RULE_ONLY thì lệnh PHẢI đi xuống engine.

    Không có đối chứng này, `test_shadow_phat_0_lenh` cũng sẽ xanh khi
    `phat_huan_lenh` hỏng hoàn toàn và không bao giờ phát gì.
    """
    vatc.vatc_on("VVLT", "RULE_ONLY")
    bat_lenh.clear()
    vatc.flights.lay_hoac_tao("HVN123", loai=Loai.ARR)
    assert vatc.phat_huan_lenh("HVN123", "ALT", "FL120") is True
    assert bat_lenh == ["ALT HVN123 FL120"]
    assert vatc.logger.so_luong(chi_da_phat=True) == 1


def test_khi_tat_thi_khong_phat_lenh(vatc, bat_lenh):
    vatc.flights.lay_hoac_tao("HVN123")
    assert vatc.phat_huan_lenh("HVN123", "ALT", "FL120") is False
    assert bat_lenh == []


@pytest.mark.parametrize("lenh_cam", ["MOVE", "CRE", "DEL", "RESET", "IC", "POS"])
def test_lenh_ngoai_danh_sach_bi_chan(vatc, bat_lenh, lenh_cam):
    """Lệnh ghi thẳng trạng thái tàu bay phải bị chặn ngay cả ở RULE_ONLY."""
    vatc.vatc_on("VVLT", "RULE_ONLY")
    bat_lenh.clear()
    vatc.flights.lay_hoac_tao("HVN123")
    assert vatc.phat_huan_lenh("HVN123", lenh_cam, "10 10") is False
    assert bat_lenh == [], f"Lệnh cấm {lenh_cam} đã lọt xuống engine"


def test_gian_cach_toi_thieu_giua_hai_huan_lenh(vatc, bat_lenh):
    """Hai huấn lệnh liên tiếp cho cùng tàu bay phải cách nhau tối thiểu."""
    vatc.vatc_on("VVLT", "RULE_ONLY")
    bat_lenh.clear()
    vatc.flights.lay_hoac_tao("HVN123")
    assert vatc.phat_huan_lenh("HVN123", "ALT", "FL120") is True
    assert vatc.phat_huan_lenh("HVN123", "ALT", "FL100") is False, "phát trùng quá sớm"
    assert len(bat_lenh) == 1


def test_han_muc_lenh_moi_tick(vatc, bat_lenh):
    vatc.vatc_on("VVLT", "RULE_ONLY")
    bat_lenh.clear()
    han_muc = int(vatc.khoa_cung["so_lenh_toi_da_moi_tick"])
    for i in range(han_muc + 3):
        vatc.flights.lay_hoac_tao(f"HVN{i:03d}")
        vatc.phat_huan_lenh(f"HVN{i:03d}", "ALT", "FL120")
    assert len(bat_lenh) == han_muc, "hạn mức lệnh/tick không được ép"


def test_moi_lenh_deu_qua_stack_khong_ghi_thuoc_tinh(vatc, bat_lenh):
    """Mọi lệnh phải là chuỗi gửi qua stack, đúng dạng `LENH callsign tham_so`."""
    vatc.vatc_on("VVLT", "RULE_ONLY")
    bat_lenh.clear()
    cam = set(vatc.khoa_cung["cam_ghi_truc_tiep_thuoc_tinh"])
    assert {"lat", "lon"} <= cam

    for i, (lenh, ts) in enumerate((("ALT", "FL120"), ("HDG", "270"), ("LNAV", "ON"))):
        cs = f"HVN{i:03d}"
        vatc.flights.lay_hoac_tao(cs)
        assert vatc.phat_huan_lenh(cs, lenh, ts) is True
    assert bat_lenh == ["ALT HVN000 FL120", "HDG HVN001 270", "LNAV HVN002 ON"]


# ---------------------------------------------------------------------------
# 4. Fail-safe: nuốt ngoại lệ và tự tắt
# ---------------------------------------------------------------------------


def test_fail_safe_nuot_ngoai_le_va_tu_tat(vatc, monkeypatch):
    """Lỗi trong vòng lặp KHÔNG được thoát ra engine; plugin phải tự TẮT."""

    def no_tung(*_a, **_kw):
        raise RuntimeError("lỗi cố ý để kiểm fail-safe")

    monkeypatch.setattr(vatc, "_dong_bo_traffic", no_tung)
    vatc.vatc_on("VVLT", "RULE_ONLY")
    assert vatc.enabled is True

    vatc.update()  # KHÔNG được ném ngoại lệ

    assert vatc.enabled is False, "plugin không tự tắt sau khi lỗi"
    assert vatc.che_do == "OFF"
    assert vatc.so_loi >= 1
    assert "lỗi cố ý" in vatc.loi_cuoi


def test_sau_khi_tu_tat_thi_tick_im_lang(vatc, monkeypatch, bat_lenh):
    """Đã tự tắt thì các tick sau không chạy lại thân hàm (không lặp lỗi mãi)."""
    monkeypatch.setattr(
        vatc,
        "_dong_bo_traffic",
        lambda *_a, **_k: (_ for _ in ()).throw(RuntimeError("x")),
    )
    vatc.vatc_on("VVLT", "RULE_ONLY")
    vatc.update()
    so_loi_sau_lan_dau = vatc.so_loi
    for _ in range(5):
        vatc.update()
    assert vatc.so_loi == so_loi_sau_lan_dau, "vẫn chạy thân hàm sau khi đã tự tắt"


def test_cau_hinh_hong_khong_lam_sap(vatc, monkeypatch):
    """Cấu hình hỏng chỉ làm plugin không bật được, không làm sập tiến trình."""
    monkeypatch.setattr(
        vatc_config,
        "nap_cau_hinh",
        lambda *a, **kw: (_ for _ in ()).throw(vatc_config.LoiCauHinh("tệp hỏng")),
    )
    thong_diep = vatc._nap_cau_hinh_an_toan()
    assert "LỖI" in thong_diep
    assert vatc.model is None
    ok, _ = vatc.vatc_status()
    assert ok is True, "VATC_STATUS phải vẫn trả lời được khi cấu hình hỏng"


def test_nhat_ky_hong_khong_lam_sap(tmp_path):
    """Lỗi ghi nhật ký chỉ được đếm, không được ném ra ngoài."""
    lg = ClearanceLogger(tmp_path)
    lg.bat_dau()
    lg.dong()  # đóng tệp dưới chân chính nó
    lg._f = type("Hong", (), {"write": lambda *a: 1 / 0, "flush": lambda *a: None})()
    bg = lg.ghi(1.0, "HVN1", "ALT", "FL120", che_do="RULE_ONLY", da_phat=True)
    assert bg.lenh == "ALT"
    assert lg.so_loi_ghi >= 1


# ---------------------------------------------------------------------------
# 5. Nạp đủ 97 lộ điểm Phụ lục A
# ---------------------------------------------------------------------------


def test_nap_du_97_lo_diem():
    c = vatc_config.nap_cau_hinh()
    assert len(c["lo_diem"]) == SO_LO_DIEM_PHU_LUC_A
    assert c["_meta_lo_diem"]["so_luong"] == SO_LO_DIEM_PHU_LUC_A


def test_model_thay_du_97_lo_diem(vatc):
    vatc.vatc_on("VVLT", "SHADOW")
    assert vatc.model.so_lo_diem() == SO_LO_DIEM_PHU_LUC_A


def test_lo_diem_khop_nguon_phu_luc_A():
    """Bộ lộ điểm của plugin phải TRÙNG KHỚP tệp nguồn, không lệch một điểm nào."""
    import json

    tep_goc = os.path.join(_FTS, "data", "ptb", "lo_diem_phu_luc_A_V4_1.json")
    with open(tep_goc, encoding="utf-8") as f:
        goc = json.load(f)["lo_diem"]
    cua_plugin = vatc_config.nap_cau_hinh()["lo_diem"]
    assert set(goc) == set(cua_plugin)
    for ten, p in goc.items():
        assert cua_plugin[ten]["lat"] == pytest.approx(p["lat"], abs=1e-9)
        assert cua_plugin[ten]["lon"] == pytest.approx(p["lon"], abs=1e-9)


def test_tra_cuu_lo_diem_khong_doan_mo(vatc):
    vatc.vatc_on("VVLT", "SHADOW")
    m = vatc.model
    assert m.lo_diem("TEGAR") is not None
    assert m.lo_diem("tegar") is not None, "tra cứu phải không phân biệt hoa thường"
    assert m.lo_diem("TEGA") is None, "không được đoán tên gần đúng"
    assert m.lo_diem("") is None


def test_nguong_chc_vvlt_khop_bang_5(vatc):
    """Ngưỡng CHC VVLT phải đúng Bảng 5 Thuyết minh V4.1."""
    vatc.vatc_on("VVLT", "SHADOW")
    m = vatc.model
    assert m.danh_sach_chc == ("05L", "05R", "23L", "23R")
    mong_doi = {
        "05R": (46.785, 54.06),
        "23L": (60.162, 234.07),
        "05L": (46.805, 54.06),
        "23R": (61.617, 234.07),
    }
    for chc, (cao_do, huong) in mong_doi.items():
        n = m.nguong(chc)
        assert n.cao_do_m == pytest.approx(cao_do)
        assert n.huong_thuc_deg == pytest.approx(huong)
        assert n.dai_m == 4000


def test_cu_ly_tinh_lai_khop_bang_42a(vatc):
    """Kiểm chéo toạ độ: cự ly TEGAR→IF 23L/R tính lại phải khớp Bảng 42a R17.

    Bảng in 26,1 NM. Đây là phép kiểm ĐỘC LẬP — cự ly tính từ toạ độ Phụ lục A,
    không lấy từ cột `cu_ly_nm` trong cấu hình.
    """
    vatc.vatc_on("VVLT", "SHADOW")
    d = vatc.model.cu_ly_toi_nm("TEGAR", "LT753")
    assert d == pytest.approx(26.1, abs=0.15)


def test_khu_cho_cua_vao_tmc_khop_bang_38(vatc):
    """Ba khu chờ cửa vào của VVLT phải đúng Bảng 38."""
    vatc.vatc_on("VVLT", "SHADOW")
    m = vatc.model
    mong_doi = {
        "TEGAR": (226, "TRAI", 7000, 220),
        "DUKEK": (323, "TRAI", 7000, 230),
        "AKVUK": (46, "PHAI", 7000, 230),
    }
    assert {h.diem for h in m.danh_sach_khu_cho("cua_vao_tmc")} == set(mong_doi)
    for diem, (huong, phia, tu_ft, kt) in mong_doi.items():
        h = m.khu_cho(diem)
        assert h.huong_vao_deg == huong
        assert h.phia_cho == phia
        assert h.do_cao_tu_ft == tu_ft
        assert h.do_cao_den == "FL120"
        assert h.toc_do_toi_da_kt_ias == kt
        assert "Bảng 38" in h.nguon


def test_khu_cho_acc_danh_dau_can_xac_nhan(vatc):
    """Khu chờ ACC thiếu hình học trong hồ sơ → phải mang cờ `can_xac_nhan`."""
    vatc.vatc_on("VVLT", "SHADOW")
    acc = vatc.model.danh_sach_khu_cho("duong_dai_acc")
    assert {h.diem for h in acc} == {"SUBRY", "UNVOR", "ELSAS", "XOBAV", "ANBOV"}
    for h in acc:
        assert h.can_xac_nhan is True
        assert h.huong_vao_deg is None, "không được bịa hướng vòng chờ"
        assert h.ly_do_can_xac_nhan


def test_ma_tran_nhieu_dong_mang_co_can_xac_nhan():
    """Ma trận nhiễu động không có trong hồ sơ → không được coi là đã xác minh."""
    nd = vatc_config.nap_cau_hinh()["phan_cach"]["nhieu_dong_vmc"]
    assert nd["_can_xac_nhan"] is True
    assert "KHÔNG TÌM THẤY" in nd["_ly_do"]


def test_canh_bao_du_lieu_duoc_bao_cao(vatc):
    vatc.vatc_on("VVLT", "SHADOW")
    cb = vatc.model.canh_bao()
    assert any("nhiễu động" in c for c in cb)
    assert any("DỰ THẢO" in c for c in cb)


# ---------------------------------------------------------------------------
# 6. RESET xoá state
# ---------------------------------------------------------------------------


def test_reset_xoa_sach_state(vatc, engine):
    """`RESET` của engine phải chạy hook và xoá sạch state của plugin."""
    vatc.vatc_on("VVLT", "RULE_ONLY")
    for i in range(4):
        vatc.flights.lay_hoac_tao(f"HVN{i:03d}", loai=Loai.ARR)
    vatc.vatc_fua("KV88", "ON")
    vatc.logger.ghi(1.0, "HVN000", "ALT", "FL120", che_do="RULE_ONLY", da_phat=False)
    assert len(vatc.flights) == 4

    bs.sim.reset()  # đường RESET THẬT của engine, không gọi thẳng on_reset()

    assert len(vatc.flights) == 0, "RESET không xoá bảng trạng thái chuyến bay"
    assert vatc.trang_thai_fua == {}, "RESET không xoá trạng thái FUA"
    assert vatc.logger.ban_ghi == (), "RESET không xoá nhật ký"
    assert vatc.enabled is False, "RESET phải đưa plugin về trạng thái TẮT"
    assert vatc.che_do == "OFF"


def test_reset_lap_lai_khong_loi(vatc, engine):
    for _ in range(3):
        bs.sim.reset()
    assert len(vatc.flights) == 0
    assert vatc.so_loi == 0


def test_dong_bo_go_tau_bay_engine_da_xoa(vatc):
    """Engine xoá tàu bay ở lộ điểm cuối → state phải được gỡ theo."""
    vatc.vatc_on("VVLT", "RULE_ONLY")
    for cs in ("HVN001", "HVN002", "HVN003"):
        vatc.flights.lay_hoac_tao(cs)
    bo = vatc.flights.dong_bo_voi({"HVN002"})
    assert bo == ("HVN001", "HVN003")
    assert len(vatc.flights) == 1


# ---------------------------------------------------------------------------
# Nạp plugin qua đúng đường của engine: chỉ được có MỘT singleton
# ---------------------------------------------------------------------------


def test_nap_qua_duong_that_chi_co_mot_singleton(engine):
    """`__init__.py` chạy hai lần, nhưng lớp và singleton phải là một.

    Nếu đặt lớp Entity trong `__init__.py`, test này sẽ đỏ: hai module → hai lớp
    → hai singleton, và `Command.cmddict` giữ lệnh trỏ vào singleton mồ côi.
    """
    import bluesky.plugins.webfts_atc as pkg

    mod = sys.modules.get("bluesky.plugins.webfts_atc.__init__")
    assert mod is not None, "engine không import qua đường `...webfts_atc.__init__`"
    assert mod is not pkg, "giả định về import hai lần đã sai — xem lại entry.py"
    assert mod.WebftsAtc is pkg.WebftsAtc, "lớp bị định nghĩa hai lần"
    assert pkg.WebftsAtc.instance() is mod.WebftsAtc.instance(), "có hai singleton"


def test_dang_ky_du_sau_lenh_stack(engine):
    from bluesky.stack.cmdparser import Command

    mong_doi = {
        "VATC_ON",
        "VATC_OFF",
        "VATC_STATUS",
        "VATC_FUA",
        "VATC_SWING_RWY",
        "VATC_ASK",
    }
    assert mong_doi <= set(Command.cmddict)


def test_lenh_stack_tro_dung_singleton(engine, vatc):
    """Lệnh trong `cmddict` phải gắn với đúng singleton mà vòng lặp đang chạy."""
    from bluesky.stack.cmdparser import Command

    # `Command.callback` là một FuncObject; hàm thật nằm ở `.func`.
    cb = Command.cmddict["VATC_ON"].callback
    doi_tuong = getattr(cb.func, "__self__", None)
    assert doi_tuong is vatc, "VATC_ON trỏ vào một đối tượng khác singleton"


# ---------------------------------------------------------------------------
# FSM chuyến bay
# ---------------------------------------------------------------------------


def test_fsm_chuoi_arr_hop_le():
    st = FlightStateStore().lay_hoac_tao("HVN123", loai=Loai.ARR)
    chuoi = [
        Pha.DUONG_DAI,
        Pha.VAO_TMC,
        Pha.KHU_CHO,
        Pha.MACH_IAF_IF,
        Pha.TIEP_CAN_GIUA,
        Pha.TIEP_CAN_CHOT,
        Pha.HA_CANH,
        Pha.KET_THUC,
    ]
    for i, pha in enumerate(chuoi):
        assert st.chuyen_pha(pha, float(i)) is True, f"chặn nhầm bước sang {pha}"
    assert st.pha is Pha.KET_THUC
    assert len(st.lich_su_pha) == len(chuoi) + 1


def test_fsm_chuoi_dep_hop_le():
    st = FlightStateStore().lay_hoac_tao("HVN456", loai=Loai.DEP)
    for i, pha in enumerate(
        [Pha.CHO_CAT_CANH, Pha.CAT_CANH, Pha.LEN_CAO, Pha.RA_CUA, Pha.KET_THUC]
    ):
        assert st.chuyen_pha(pha, float(i)) is True
    assert st.da_ket_thuc


def test_fsm_tu_choi_buoc_nhay_la():
    """Bước nhảy không hợp lệ bị TỪ CHỐI (trả False), không ném ngoại lệ."""
    st = FlightStateStore().lay_hoac_tao("HVN123", loai=Loai.ARR)
    assert st.chuyen_pha(Pha.HA_CANH, 1.0) is False
    assert st.pha is Pha.MOI, "pha bị đổi dù bước không hợp lệ"
    st.chuyen_pha(Pha.VAO_TMC, 2.0)
    assert st.chuyen_pha(Pha.CAT_CANH, 3.0) is False, "ARR nhảy được sang pha DEP"


def test_fsm_tiep_can_hut_quay_lai_mach():
    """Tiếp cận hụt phải quay lại được mạch IAF→IF và khu chờ (Bảng 42)."""
    st = FlightStateStore().lay_hoac_tao("HVN123", loai=Loai.ARR)
    for pha in (Pha.VAO_TMC, Pha.MACH_IAF_IF, Pha.TIEP_CAN_GIUA, Pha.TIEP_CAN_CHOT):
        st.chuyen_pha(pha, 0.0)
    assert st.chuyen_pha(Pha.TIEP_CAN_HUT, 1.0) is True
    assert st.chuyen_pha(Pha.KHU_CHO, 2.0) is True
    assert st.chuyen_pha(Pha.MACH_IAF_IF, 3.0) is True


def test_fsm_chuyen_sang_chinh_pha_hien_tai_la_khong_lam_gi():
    st = FlightStateStore().lay_hoac_tao("HVN123")
    st.chuyen_pha(Pha.VAO_TMC, 1.0)
    truoc = len(st.lich_su_pha)
    assert st.chuyen_pha(Pha.VAO_TMC, 2.0) is True
    assert len(st.lich_su_pha) == truoc, "ghi trùng lịch sử pha"


def test_fsm_ket_thuc_la_ngo_cut():
    st = FlightStateStore().lay_hoac_tao("HVN123")
    st.chuyen_pha(Pha.KET_THUC, 1.0)
    assert st.chuyen_pha(Pha.VAO_TMC, 2.0) is False


def test_store_xoa_sach_va_dem_theo_pha():
    store = FlightStateStore()
    for cs in ("A", "B"):
        st = store.lay_hoac_tao(cs, loai=Loai.ARR)
        # MOI không nhảy thẳng sang KHU_CHO được — phải qua VAO_TMC.
        assert st.chuyen_pha(Pha.VAO_TMC, 0.0) is True
        assert st.chuyen_pha(Pha.KHU_CHO, 0.0) is True
    store.lay_hoac_tao("C", loai=Loai.DEP).chuyen_pha(Pha.CHO_CAT_CANH, 0.0)
    assert store.dem_theo_pha() == {"KHU_CHO": 2, "CHO_CAT_CANH": 1}
    assert len(store.arr()) == 2
    assert len(store.dep()) == 1
    assert store.xoa_sach() == 3
    assert len(store) == 0


# ---------------------------------------------------------------------------
# Nhật ký huấn lệnh
# ---------------------------------------------------------------------------


def test_nhat_ky_ghi_jsonl_doc_lai_duoc(tmp_path):
    import json

    lg = ClearanceLogger(tmp_path)
    duong_dan = lg.bat_dau(nhan="test")
    assert duong_dan is not None and duong_dan.exists()
    lg.ghi(
        12.5, "HVN123", "ALT", "FL120", che_do="RULE_ONLY", da_phat=True, pha="KHU_CHO"
    )
    lg.ghi(13.0, "HVN456", "SPD", "230", che_do="SHADOW", da_phat=False)
    lg.dong()

    dong = [json.loads(d) for d in duong_dan.read_text(encoding="utf-8").splitlines()]
    assert len(dong) == 2
    assert dong[0]["callsign"] == "HVN123"
    assert dong[0]["da_phat"] is True
    assert dong[0]["pha"] == "KHU_CHO"
    assert dong[1]["da_phat"] is False


def test_nhat_ky_khong_ghi_khoa_api(tmp_path):
    """Khoá API KHÔNG được lọt vào nhật ký ở bất kỳ tầng nào của `ghi_chu`."""
    import json

    lg = ClearanceLogger(tmp_path)
    duong_dan = lg.bat_dau()
    lg.ghi(
        1.0,
        "HVN1",
        "ALT",
        "FL120",
        ghi_chu={
            "api_key": "sk-ant-BIMAT",
            "lồng": {"ANTHROPIC_API_KEY": "sk-ant-BIMAT2", "ok": "giữ lại"},
            "ds": [{"authorization": "Bearer BIMAT3"}],
        },
    )
    lg.dong()
    noi_dung = duong_dan.read_text(encoding="utf-8")
    assert "BIMAT" not in noi_dung, "khoá API lọt vào nhật ký"
    assert "giữ lại" in noi_dung, "lọc quá tay, mất cả dữ liệu lành"
    assert json.loads(noi_dung)["ghi_chu"]["lồng"]["ok"] == "giữ lại"


def test_xuat_scn_phat_lai(tmp_path):
    lg = ClearanceLogger(tmp_path)
    lg.ghi(3661.5, "HVN123", "ALT", "FL120", da_phat=True)
    lg.ghi(10.0, "HVN456", "SPD", "230", da_phat=True)
    lg.ghi(20.0, "HVN789", "HDG", "270", da_phat=False)  # chỉ dự kiến

    scn = lg.xuat_scn(tmp_path / "phat_lai.scn")
    assert scn is not None
    dong = [
        d for d in scn.read_text(encoding="utf-8").splitlines() if not d.startswith("#")
    ]
    assert dong == ["00:00:10.00>SPD HVN456 230", "01:01:01.50>ALT HVN123 FL120"]
    assert "HVN789" not in "\n".join(dong), "lệnh chưa phát lọt vào .scn phát lại"


def test_xuat_scn_canh_bao_thieu_lenh_khoi_tao(tmp_path):
    lg = ClearanceLogger(tmp_path)
    lg.ghi(1.0, "HVN1", "ALT", "FL120", da_phat=True)
    scn = lg.xuat_scn(tmp_path / "x.scn")
    assert "CHƯA gồm lệnh khởi tạo" in scn.read_text(encoding="utf-8")


def test_nhat_ky_khong_tao_tep_khi_chua_bat(tmp_path):
    """Plugin nạp mà chưa bật thì không được tạo tệp nhật ký nào."""
    lg = ClearanceLogger(tmp_path)
    lg.ghi(1.0, "HVN1", "ALT", "FL120")
    assert lg.dang_mo is False
    assert list(tmp_path.iterdir()) == []
    assert lg.so_luong() == 1, "vẫn phải giữ bản ghi trong bộ nhớ"


# ---------------------------------------------------------------------------
# Khoá API: không bao giờ lộ giá trị
# ---------------------------------------------------------------------------


def test_doc_env_khong_dung_os_environ(tmp_path, monkeypatch):
    tep = tmp_path / ".env"
    tep.write_text(
        "# chú thích\nANTHROPIC_API_KEY='sk-ant-BIMAT'\nTRONG=\nexport X=1\nrác\n",
        encoding="utf-8",
    )
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    env = vatc_config.doc_env(tep)
    assert env["ANTHROPIC_API_KEY"] == "sk-ant-BIMAT"
    assert env["X"] == "1"
    assert "rác" not in env
    assert os.environ.get("ANTHROPIC_API_KEY") is None, "doc_env() đã sửa os.environ"


def test_tom_tat_env_khong_lo_gia_tri(tmp_path, monkeypatch):
    tep = tmp_path / ".env"
    tep.write_text("ANTHROPIC_API_KEY=sk-ant-BIMAT\n", encoding="utf-8")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert vatc_config.co_khoa_api(duong_dan_env=tep) is True
    tom_tat = vatc_config.tom_tat_env(duong_dan_env=tep)
    assert "BIMAT" not in tom_tat
    assert "đã cấu hình" in tom_tat


def test_thieu_khoa_api_bao_ro(tmp_path, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    tep = tmp_path / "khong_co.env"
    assert vatc_config.co_khoa_api(duong_dan_env=tep) is False
    assert "CHƯA có" in vatc_config.tom_tat_env(duong_dan_env=tep)


def test_vatc_status_khong_lo_khoa_api(vatc, monkeypatch):
    monkeypatch.setattr(vatc_config, "lay_khoa_api", lambda *a, **kw: "sk-ant-BIMAT")
    vatc.vatc_on("VVLT", "HYBRID_AI")
    ok, msg = vatc.vatc_status()
    assert ok
    assert "BIMAT" not in msg


def test_env_example_khong_chua_gia_tri():
    """`.env.example` chỉ được liệt kê TÊN biến, không có giá trị thật."""
    duong_dan = os.path.join(_REPO, ".env.example")
    assert os.path.isfile(duong_dan), "thiếu .env.example"
    for dong in open(duong_dan, encoding="utf-8").read().splitlines():
        dong = dong.strip()
        if not dong or dong.startswith("#"):
            continue
        ten, _, gia_tri = dong.partition("=")
        assert gia_tri.strip() == "", f"{ten} có giá trị trong .env.example"


def test_vatc_cb_move_giu_nguyen_gio_troi(vatc):
    """Dời một ổ mây đang TRÔI thì nó phải trôi tiếp, không đứng im.

    Cùng một lớp lỗi với `loai`: `them_cb()` dựng LẠI vùng từ đầu nên MỌI trường
    không truyền đều về mặc định. `VATC_CB_MOVE` quên `troi_*` là ổ mây đang trôi
    bị dừng hẳn sau một lần dời — mà mây dừng giữa trời thì CT4 mất kích hoạt
    thực tế của nó.
    """
    vatc.vatc_on("VVLT", "SHADOW")
    so = vatc.controller.vung_nguy_hiem
    vatc.vatc_cb_add("CB-01", 10.90, 107.20, 8.0)
    vatc.vatc_cb_wind("CB-01", 90.0, 60.0)
    assert so.lay("CB-01").troi_kt == 60.0

    ok, msg = vatc.vatc_cb_move("CB-01", 10.95, 107.30)
    assert ok, msg
    v = so.lay("CB-01")
    assert v.troi_kt == 60.0, "dời xong ổ mây hết trôi"
    assert v.troi_huong_deg == 90.0
    # ...và mốc trôi đặt lại về chỗ vừa dời, nếu không nó nhảy về quỹ đạo cũ.
    assert v.tam_goc == (10.95, 107.30)
