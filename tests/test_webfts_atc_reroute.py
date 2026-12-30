"""Kiểm bộ giải định tuyến tránh SUA/FUA `reroute_solver` — hai tầng.

    python -m pytest tests/test_webfts_atc_reroute.py -q

Bốn nhóm phép kiểm:
 1. Tầng 1 — chỉ mục tên vùng → thay đổi phương thức, dựng từ hồ sơ luật THẬT.
 2. Nhãn/lý do khớp regex `MILITARY_COORD` của bộ phân tích ATWI. Regex được
    ĐỌC TỪ MÃ NGUỒN `atwi_analyzer.py` chứ không chép lại, nên bên kia đổi mẫu
    thì bài này gãy — thay vì âm thầm đếm 0 như sáu mã tác vụ hiện có.
 3. Tầng 2 — hình học tiếp tuyến trên đa giác dựng tay, đáp số tính được bằng tay.
 4. Tầng 2 trên 74 vùng P/R/D THẬT.

Bài quan trọng nhất là `test_khe_hep_hai_vung_khong_lach_duoc`: vòng tránh phải
kiểm CẢ HAI chặng với MỌI vùng đang bật, không chỉ vùng đang vòng tránh. Né một
vùng mà đâm vào vùng kề bên thì tệ hơn là không né.
"""
from __future__ import annotations

import math
import os
import re
import sys
from types import SimpleNamespace

import pytest

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_FTS = os.path.join(_REPO, "FTS Server")
if _FTS not in sys.path:
    sys.path.insert(0, _FTS)

from bluesky.plugins.webfts_atc.hazard_manager import (  # noqa: E402
    LOAI_PRD,
    SoVungNguyHiem,
    VungNguyHiem,
)
from bluesky.plugins.webfts_atc.prd_limits import GioiHanCao  # noqa: E402
from bluesky.plugins.webfts_atc.reroute_solver import (  # noqa: E402
    MA_TAC_VU_ATWI,
    NHAN,
    TU_KHOA_ATWI,
    BoGiaiDinhTuyen,
    ly_do_sua,
)


#: Mạch bay giả: tên, lat, lon, alt, spd — đúng bộ 5 của `tv.TauBay.lo_diem`.
def _wp(ten: str, lat: float, lon: float):
    return (ten, lat, lon, -999.0, -999.0)

_TEP_LUAT = os.path.join(_FTS, "bluesky", "plugins", "webfts_atc", "configs",
                         "lt_tsn_v41_rules.json")
_TEP_PRD = os.path.join(_REPO, "WebATM", "static", "data", "vatm_kmz",
                        "vatm_prd_airspace.geojson")
_TEP_ATWI = os.path.join(_REPO, "WebATM", "server", "atwi_analyzer.py")

#: Cao độ mọi vùng dựng tay đều chắn — `tranh_ngang` nên `chua_do_cao` luôn True.
_MOI_TANG = GioiHanCao(0.0, math.inf, True, "vùng dựng tay cho phép kiểm", "test")


def _luat() -> dict:
    import json
    with open(_TEP_LUAT, encoding="utf-8") as f:
        return json.load(f)


def _ctl(so: SoVungNguyHiem | None = None, cau_hinh: dict | None = None):
    """Bộ điều hành giả — bộ giải chỉ đọc `vung_nguy_hiem` và `atc.cau_hinh`."""
    return SimpleNamespace(
        vung_nguy_hiem=so if so is not None else SoVungNguyHiem(),
        atc=SimpleNamespace(cau_hinh=cau_hinh if cau_hinh is not None else {}),
    )


def _tb(lat: float, lon: float, alt_ft: float = 10000.0):
    return SimpleNamespace(lat=lat, lon=lon, alt_ft=alt_ft)


def _vuong(ma: str, lat0: float, lon0: float, nua_do: float = 0.05,
           buffer_nm: float = 1.0, bat: bool = True) -> VungNguyHiem:
    """Vùng hình vuông quanh (lat0, lon0). Đỉnh đặt theo chiều kim đồng hồ."""
    return VungNguyHiem(
        ma=ma, loai=LOAI_PRD, gioi_han=_MOI_TANG,
        dinh=((lat0 - nua_do, lon0 - nua_do), (lat0 + nua_do, lon0 - nua_do),
              (lat0 + nua_do, lon0 + nua_do), (lat0 - nua_do, lon0 + nua_do)),
        buffer_nm=buffer_nm, bat=bat,
    )


# ===========================================================================
# 1. TẦNG 1 — chỉ mục tên vùng → thay đổi phương thức
# ===========================================================================
class TestTang1:
    def test_bang_vung_dung_tu_ho_so_luat_that(self):
        """Bốn vùng V4.1 nói rõ là có đổi phương thức đều phải có mặt."""
        g = BoGiaiDinhTuyen(_ctl(cau_hinh=_luat()))
        bang = g.bang_vung()
        assert {"KV466C", "KV88", "VVR19", "VVD32"} <= set(bang)

    @pytest.mark.parametrize(("ma", "doi_tuong", "thay_bang"), [
        ("KV466C", "TEGAR", "UNVOR"),
        ("KV88", "AKVUK", "XOBAV"),
        ("VVR19", "VAVLA", "MEPUS"),
    ])
    def test_thay_the_khu_cho(self, ma, doi_tuong, thay_bang):
        """Bảng 30/32 + TC-06 — đọc ngược từ `khu_cho.thay_the_fua`."""
        bang = BoGiaiDinhTuyen(_ctl(cau_hinh=_luat())).bang_vung()
        ds = [d for d in bang[ma] if d.kieu == "KHU_CHO"]
        assert [(d.doi_tuong, d.thay_bang) for d in ds] == [(doi_tuong, thay_bang)]

    def test_chan_sid_vvd32(self):
        """Bảng 40b: `PTH 9M` dừng khi VVD32 hoạt động. CỜ cần xác nhận còn nguyên."""
        bang = BoGiaiDinhTuyen(_ctl(cau_hinh=_luat())).bang_vung()
        ds = [d for d in bang["VVD32"] if d.kieu == "SID"]
        assert len(ds) == 1
        assert ds[0].doi_tuong == "PTH 9M"
        # SID thay thế là SUY DIỄN, không có trong Bảng 40b -> phải còn cờ.
        assert ds[0].can_xac_nhan is True

    def test_moxeb_khong_phai_vung_quan_su(self):
        """`MOXEB → GUTAX` là khu chờ hỏng, KHÔNG được lọt vào chỉ mục vùng."""
        bang = BoGiaiDinhTuyen(_ctl(cau_hinh=_luat())).bang_vung()
        assert "MOXEB" not in bang
        assert all("MOXEB" not in ds[0].ma_vung for ds in bang.values())

    def test_chi_vung_dang_bat_moi_co_hieu_luc(self):
        g = BoGiaiDinhTuyen(_ctl(cau_hinh=_luat()))
        assert g.doi_phuong_thuc({}) == ()
        ds = g.doi_phuong_thuc({"KV466C": "ON"})
        assert [d.doi_tuong for d in ds] == ["TEGAR"]
        assert g.doi_phuong_thuc({"KV466C": "OFF"}) == ()

    def test_doc_ca_so_vung_chu_khong_chi_dict_fua(self):
        """Bật vùng từ bảng SUA/FUA (sổ vùng) cũng phải ra thay đổi phương thức.

        Đây đúng là lỗ hổng đã vá 29/12: hai nguồn trạng thái song song, đọc
        thiếu một bên thì "trả True mà không gì tránh cả".
        """
        so = SoVungNguyHiem()
        so.dang_ky_khong_hinh_hoc("KV88")
        so.dat_trang_thai("KV88", True)
        g = BoGiaiDinhTuyen(_ctl(so, cau_hinh=_luat()))
        assert [d.doi_tuong for d in g.doi_phuong_thuc()] == ["AKVUK"]

    def test_sid_bi_chan(self):
        g = BoGiaiDinhTuyen(_ctl(cau_hinh=_luat()))
        assert g.sid_bi_chan({"VVD32": "ON"}) == {"PTH 9M": "PTH 9N"}
        assert g.sid_bi_chan({"VVD32": "OFF"}) == {}

    def test_ho_so_luat_rong_khong_lam_sap(self):
        """Chưa nạp hồ sơ luật thì trả rỗng, không ném lỗi."""
        g = BoGiaiDinhTuyen(_ctl())
        assert g.bang_vung() == {}
        assert g.doi_phuong_thuc({"KV88": "ON"}) == ()
        assert g.tom_tat() == []


# ===========================================================================
# 2. KHỚP BỘ PHÂN TÍCH ATWI
# ===========================================================================
def _moi_mau_atwi() -> dict[str, re.Pattern]:
    """TOÀN BỘ bảng `patterns` đọc từ mã nguồn `atwi_analyzer.py`.

    Cần cả bảng chứ không chỉ một mẫu: phải kiểm được câu lý do KHÔNG khớp nhầm
    mã khác, vì vòng khớp bên đó không `break`.
    """
    with open(_TEP_ATWI, encoding="utf-8") as f:
        nguon = f.read()
    ra = {
        m.group(1): re.compile(m.group(2), re.IGNORECASE)
        for m in re.finditer(r'"(\w+)":\s*re\.compile\(r"\(([^"]+)\)"', nguon)
    }
    assert ra, f"không đọc được bảng patterns trong {_TEP_ATWI}"
    return ra


def _regex_atwi(ma_tac_vu: str) -> re.Pattern:
    """Lấy regex của một mã tác vụ TỪ MÃ NGUỒN `atwi_analyzer.py`.

    Đọc bằng regex trên văn bản chứ không `import`: `WebATM` nạp từ CÂY CHÍNH
    khi pytest chạy trong git worktree, nên `import` sẽ kiểm nhầm cây. Đọc theo
    đường dẫn dựng từ `__file__` thì chắc chắn là cây đang sửa.
    """
    with open(_TEP_ATWI, encoding="utf-8") as f:
        nguon = f.read()
    m = re.search(
        rf'"{ma_tac_vu}":\s*re\.compile\(r"\((?P<mau>[^"]+)\)"', nguon
    )
    assert m, f"không tìm thấy regex {ma_tac_vu} trong {_TEP_ATWI}"
    return re.compile(m.group("mau"), re.IGNORECASE)


class TestKhopAtwi:
    def test_tu_khoa_con_trong_regex_atwi(self):
        """Cảnh báo sớm: `SUA` biến khỏi regex thì mọi nhãn ở đây thành vô nghĩa."""
        assert _regex_atwi(MA_TAC_VU_ATWI).search(TU_KHOA_ATWI)

    def test_nhan_tu_khop_con_FUA_AVOID_thi_khong(self):
        """`MIL_AVOID` khớp; tên đặt ban đầu `FUA_AVOID` thì KHÔNG khớp mã nào.

        Chốt lại lý do đổi tên nhãn: regex là `(MIL|MILITARY|SUA|RESTRICTED)`,
        trong đó không hề có "FUA". Giữ bài này để không ai đổi ngược lại.
        """
        mau = _regex_atwi(MA_TAC_VU_ATWI)
        assert mau.search(NHAN)
        assert mau.search("FUA_AVOID") is None

    def test_ly_do_khong_dung_chu_MILES(self):
        """Regex không có `\\b` nên `MIL` ăn luôn "MILES" — lý do phải dùng `NM`.

        Bẫy ngược: một câu lý do vô can chứa "5 MILES" sẽ bị đếm thành
        MILITARY_COORD. Mọi lý do của mô-đun này phải tránh chữ đó.
        """
        g = BoGiaiDinhTuyen(_ctl(cau_hinh=_luat()))
        ds = [d.ly_do for d in g.doi_phuong_thuc({"KV466C": "ON", "VVD32": "ON"})]
        so = SoVungNguyHiem()
        so.dang_ky(_vuong("VVD32", 10.0, 106.0))
        pa = BoGiaiDinhTuyen(_ctl(so)).tranh_hinh_hoc(_tb(10.0, 105.8), 10.0, 106.2)
        ds.append(pa.ly_do)
        for t in ds:
            assert "MILE" not in t.upper(), t

    def test_ly_do_khong_khop_nham_ma_khac(self):
        """Lý do tầng 2 chỉ được khớp ĐÚNG `MILITARY_COORD`.

        Vòng khớp của bộ phân tích KHÔNG `break`, nên một câu chứa thừa từ khoá
        sẽ cộng vào nhiều mã cùng lúc và thổi phồng tải của mã không liên quan.
        """
        so = SoVungNguyHiem()
        so.dang_ky(_vuong("VVD32", 10.0, 106.0))
        pa = BoGiaiDinhTuyen(_ctl(so)).tranh_hinh_hoc(_tb(10.0, 105.8), 10.0, 106.2)
        khop = [ma for ma, mau in _moi_mau_atwi().items() if mau.search(pa.ly_do)]
        assert khop == [MA_TAC_VU_ATWI], khop

    def test_ly_do_tang_1_khop(self):
        g = BoGiaiDinhTuyen(_ctl(cau_hinh=_luat()))
        mau = _regex_atwi(MA_TAC_VU_ATWI)
        ds = g.doi_phuong_thuc({"KV466C": "ON", "KV88": "ON", "VVD32": "ON"})
        assert ds
        for d in ds:
            assert mau.search(d.ly_do), d.ly_do

    def test_ly_do_tang_2_khop(self):
        so = SoVungNguyHiem()
        so.dang_ky(_vuong("VVD32", 10.0, 106.0))
        g = BoGiaiDinhTuyen(_ctl(so))
        pa = g.tranh_hinh_hoc(_tb(10.0, 105.8), 10.0, 106.2)
        assert pa is not None
        assert _regex_atwi(MA_TAC_VU_ATWI).search(pa.ly_do), pa.ly_do

    def test_ly_do_sua_luon_mang_tu_khoa(self):
        assert TU_KHOA_ATWI in ly_do_sua("VVD32", "bất cứ điều gì")

    # -- tránh MÂY phải đếm vào WEATHER_DEVIATION, không phải MILITARY_COORD --
    #
    # VÌ SAO CÓ BA BÀI NÀY (30/12/2026). Nhãn `WX_AVOID` đã đúng từ 29/12, nhưng
    # CÂU LÝ DO thì vẫn cứng từ khoá `SUA`: `TranhHinhHoc.ly_do` gọi `ly_do_sua`
    # mà không truyền `loai`, nên rơi về mặc định `PRD`. Đo trên engine thật ra
    # câu `M3-CB tránh SUA CB-T1 — vòng tiếp tuyến hướng 154°`: tiền tố nói MÂY,
    # lý do nói QUÂN SỰ. Hỏng im lặng — ATWI đếm một lần tránh thời tiết vào
    # phối hợp quân sự, không ai thấy.

    def _pa_may(self):
        """Vòng tránh quanh một ổ MÂY đặt giữa chặng, hai đầu nằm ngoài vùng."""
        so = SoVungNguyHiem()
        so.them_cb("CB-T1", 10.0, 106.0, 4.0)
        pa = BoGiaiDinhTuyen(_ctl(so)).tranh_hinh_hoc(_tb(10.0, 105.8), 10.0, 106.2)
        assert pa is not None, "không dựng được vòng tránh mây để kiểm"
        return pa

    def test_ly_do_tranh_may_mang_tu_khoa_thoi_tiet(self):
        from bluesky.plugins.webfts_atc.reroute_solver import TU_KHOA_THEO_LOAI

        pa = self._pa_may()
        assert TU_KHOA_THEO_LOAI["CB"] in pa.ly_do, pa.ly_do

    def test_ly_do_tranh_may_khop_DUNG_WEATHER_DEVIATION(self):
        """Khớp đúng một mã, và mã đó phải là thời tiết.

        Kiểm trên CẢ bảng mẫu chứ không chỉ một: vòng khớp của bộ phân tích
        KHÔNG `break`, nên câu chứa thừa từ khoá sẽ cộng vào nhiều mã cùng lúc.
        """
        from bluesky.plugins.webfts_atc.reroute_solver import MA_ATWI_THEO_LOAI

        pa = self._pa_may()
        khop = [ma for ma, mau in _moi_mau_atwi().items() if mau.search(pa.ly_do)]
        assert khop == [MA_ATWI_THEO_LOAI["CB"]], (khop, pa.ly_do)

    def test_ly_do_tranh_may_KHONG_bi_dem_vao_quan_su(self):
        """Bài đảo chiều — chính là hồi quy đã xảy ra, viết riêng cho dễ đọc."""
        pa = self._pa_may()
        assert _regex_atwi(MA_TAC_VU_ATWI).search(pa.ly_do) is None, pa.ly_do

    def test_tranh_vung_cam_van_dem_vao_quan_su(self):
        """Chốt chiều ngược lại: sửa cho mây không được làm hỏng đường P/R/D."""
        so = SoVungNguyHiem()
        so.dang_ky(_vuong("VVD32", 10.0, 106.0))
        pa = BoGiaiDinhTuyen(_ctl(so)).tranh_hinh_hoc(_tb(10.0, 105.8), 10.0, 106.2)
        assert pa is not None
        khop = [ma for ma, mau in _moi_mau_atwi().items() if mau.search(pa.ly_do)]
        assert khop == [MA_TAC_VU_ATWI], (khop, pa.ly_do)


# ===========================================================================
# 3. TẦNG 2 — hình học tiếp tuyến
# ===========================================================================
class TestTang2:
    def test_doan_da_thong_tra_None(self):
        """Không cần tránh thì không dựng phương án nào."""
        so = SoVungNguyHiem()
        so.dang_ky(_vuong("VVD32", 10.0, 106.0))
        g = BoGiaiDinhTuyen(_ctl(so))
        assert g.tranh_hinh_hoc(_tb(11.0, 105.8), 11.0, 106.2) is None

    def test_vung_tat_thi_khong_tranh(self):
        """Vùng có hình học nhưng đang TẮT thì đoạn bay coi như thông."""
        so = SoVungNguyHiem()
        so.dang_ky(_vuong("VVD32", 10.0, 106.0, bat=False))
        g = BoGiaiDinhTuyen(_ctl(so))
        assert g.tranh_hinh_hoc(_tb(10.0, 105.8), 10.0, 106.2) is None

    def test_vong_tranh_quanh_da_giac(self):
        so = SoVungNguyHiem()
        so.dang_ky(_vuong("VVD32", 10.0, 106.0))
        g = BoGiaiDinhTuyen(_ctl(so))
        pa = g.tranh_hinh_hoc(_tb(10.0, 105.8), 10.0, 106.2, ten_nhap_lai="PTH")
        assert pa is not None
        assert pa.ma_vung_chan == ("VVD32",)
        assert pa.ten_nhap_lai == "PTH"
        assert pa.them_nm > 0.0
        # Hai chặng của phương án phải THỰC SỰ thông — kiểm lại độc lập.
        c = pa.diem_tiep_tuyen
        assert so.duong_thong(10.0, 105.8, c[0], c[1], 10000.0)
        assert so.duong_thong(c[0], c[1], 10.0, 106.2, 10000.0)

    def test_diem_tiep_tuyen_ra_ngoai_bien_dem(self):
        """Điểm tránh phải nằm NGOÀI biên đệm, không chỉ ngoài đa giác."""
        so = SoVungNguyHiem()
        v = _vuong("VVD32", 10.0, 106.0, buffer_nm=3.0)
        so.dang_ky(v)
        g = BoGiaiDinhTuyen(_ctl(so))
        pa = g.tranh_hinh_hoc(_tb(10.0, 105.6), 10.0, 106.4)
        assert pa is not None
        c = pa.diem_tiep_tuyen
        assert v.cu_ly_toi_bien_nm(c[0], c[1]) > v.buffer_nm

    def test_hinh_tron_tranh_duoc_ca_hai_phia(self):
        """Ổ mây tròn: đỉnh vòng tránh lệch ngang, cách tâm > bán kính + biên đệm."""
        so = SoVungNguyHiem()
        so.them_cb("CB01", 10.0, 106.0, ban_kinh_nm=5.0, buffer_nm=2.0)
        g = BoGiaiDinhTuyen(_ctl(so))
        pa = g.tranh_hinh_hoc(_tb(10.0, 105.7), 10.0, 106.3)
        assert pa is not None
        assert pa.ma_vung_chan == ("CB01",)
        v = so.lay("CB01")
        assert v.cu_ly_toi_bien_nm(*pa.diem_tiep_tuyen) > v.buffer_nm

    def test_tc20_loai_diem_bac_truc(self):
        """TC-20: điểm tránh phía Bắc trục bị loại, phải chọn điểm phía Nam."""
        so = SoVungNguyHiem()
        so.dang_ky(_vuong("VVD32", 10.0, 106.0))
        g = BoGiaiDinhTuyen(_ctl(so))
        # Trục giả: phía Nam = vĩ độ NHỎ hơn 10.0.
        truc = SimpleNamespace(lech_nam_nm=lambda la, lo: (10.0 - la) * 60.0)
        pa = g.tranh_hinh_hoc(_tb(10.0, 105.8), 10.0, 106.2,
                              truc=truc, giu_phia_nam=True)
        assert pa is not None
        assert pa.diem_tiep_tuyen[0] < 10.0
        assert pa.thong_ke["loai_bac_truc"] > 0

    def test_khe_hep_hai_vung_khong_lach_duoc(self):
        """Hai vùng kề nhau: vòng tránh KHÔNG được lách vào khe giữa chúng.

        Vùng B đặt ngay phía Bắc vùng A, biên đệm hai bên chồng lên nhau. Mọi
        ứng viên đi vòng lên Bắc đều phải bị loại vì chạm B; phương án còn lại
        (nếu có) bắt buộc đi vòng xuống Nam.
        """
        so = SoVungNguyHiem()
        so.dang_ky(_vuong("VVD32", 10.0, 106.0, nua_do=0.05, buffer_nm=3.0))
        so.dang_ky(_vuong("VVD33", 10.14, 106.0, nua_do=0.05, buffer_nm=3.0))
        g = BoGiaiDinhTuyen(_ctl(so))
        pa = g.tranh_hinh_hoc(_tb(10.0, 105.6), 10.0, 106.4)
        assert pa is not None
        # Phải vòng xuống Nam; khe giữa hai vùng bị coi là bịt.
        assert pa.diem_tiep_tuyen[0] < 10.0
        assert pa.thong_ke["loai_cham_vung"] > 0
        c = pa.diem_tiep_tuyen
        assert so.duong_thong(10.0, 105.6, c[0], c[1], 10000.0)
        assert so.duong_thong(c[0], c[1], 10.0, 106.4, 10000.0)

    def test_bi_bit_hoan_toan_tra_None(self):
        """Không có phương án một điểm nào thì nói thẳng, không bịa ra vòng sai."""
        so = SoVungNguyHiem()
        # Vùng rất lớn bọc cả hai đầu đoạn bay -> không điểm tiếp tuyến nào thông.
        so.dang_ky(_vuong("VVD99", 10.0, 106.0, nua_do=2.0, buffer_nm=10.0))
        g = BoGiaiDinhTuyen(_ctl(so))
        assert g.tranh_hinh_hoc(_tb(10.0, 105.0), 10.0, 107.0) is None

    def test_dich_NAM_TRONG_vung_bao_rieng(self):
        """Lộ điểm đích nằm trong vùng → None KÈM `dau_cuoi_trong_vung`.

        Phải phân biệt với "không tìm ra vòng tránh": ở đây không đỉnh nào cứu
        được vì chặng cuối luôn kết thúc bên trong vùng. Đã tự bẫy mình
        29/12/2026 — đọc nhầm thông báo rồi đi sửa oan luật TC-20.
        """
        so = SoVungNguyHiem()
        so.dang_ky(_vuong("VVD32", 10.0, 106.0, nua_do=0.05, buffer_nm=3.0))
        g = BoGiaiDinhTuyen(_ctl(so))
        # Đích đặt NGAY TRONG biên đệm của vùng.
        assert g.tranh_hinh_hoc(_tb(10.0, 105.6), 10.0, 106.02) is None
        assert g.dau_cuoi_trong_vung["cuoi"] == ["VVD32"]
        assert g.dau_cuoi_trong_vung["dau"] == []

    def test_vi_tri_hien_tai_trong_vung_bao_rieng(self):
        so = SoVungNguyHiem()
        so.dang_ky(_vuong("VVD32", 10.0, 106.0, nua_do=0.05, buffer_nm=3.0))
        g = BoGiaiDinhTuyen(_ctl(so))
        assert g.tranh_hinh_hoc(_tb(10.0, 106.0), 10.0, 106.6) is None
        assert g.dau_cuoi_trong_vung["dau"] == ["VVD32"]

    def test_dau_cuoi_trong_vung_duoc_XOA_khi_thanh_cong(self):
        """Cờ phải sạch sau lần gọi thành công, nếu không bên gọi báo sai lý do."""
        so = SoVungNguyHiem()
        so.dang_ky(_vuong("VVD32", 10.0, 106.0, nua_do=0.05, buffer_nm=3.0))
        g = BoGiaiDinhTuyen(_ctl(so))
        assert g.tranh_hinh_hoc(_tb(10.0, 105.6), 10.0, 106.02) is None
        assert g.dau_cuoi_trong_vung
        assert g.tranh_hinh_hoc(_tb(10.0, 105.6), 10.0, 106.4) is not None
        assert g.dau_cuoi_trong_vung == {}

    def test_loc_huong_loai_duoc_phuong_an(self):
        """`cho_phep_hdg` phải lọc TRƯỚC khi chấm điểm, không phải sau."""
        so = SoVungNguyHiem()
        so.dang_ky(_vuong("VVD32", 10.0, 106.0))
        g = BoGiaiDinhTuyen(_ctl(so))
        tu_do = g.tranh_hinh_hoc(_tb(10.0, 105.8), 10.0, 106.2)
        assert tu_do is not None
        # Cấm đúng nửa mặt phẳng chứa phương án tự do -> phải ra phương án PHÍA
        # KIA, chứ không phải None.
        # Hai đỉnh đều nằm phía ĐÔNG nên hướng tới chúng đều < 180°: đỉnh Bắc
        # ~62° (đông-bắc), đỉnh Nam ~118° (đông-nam). Mốc chia là 90°, không
        # phải 180° — bản đầu của bài này chia nhầm ở 180° nên cấm sạch cả hai.
        bac = tu_do.diem_tiep_tuyen[0] > 10.0
        khac = g.tranh_hinh_hoc(
            _tb(10.0, 105.8), 10.0, 106.2,
            cho_phep_hdg=lambda h: (h > 90.0) if bac else (h < 90.0),
        )
        assert khac is not None
        assert (khac.diem_tiep_tuyen[0] > 10.0) != bac
        assert khac.thong_ke["loai_huong"] > 0

    def test_loc_huong_cam_het_tra_None(self):
        so = SoVungNguyHiem()
        so.dang_ky(_vuong("VVD32", 10.0, 106.0))
        g = BoGiaiDinhTuyen(_ctl(so))
        assert g.tranh_hinh_hoc(_tb(10.0, 105.8), 10.0, 106.2,
                                cho_phep_hdg=lambda h: False) is None

    def test_khong_co_so_vung_tra_None(self):
        g = BoGiaiDinhTuyen(SimpleNamespace(atc=SimpleNamespace(cau_hinh={})))
        assert g.tranh_hinh_hoc(_tb(10.0, 105.8), 10.0, 106.2) is None

    def test_vung_chi_co_ten_khong_vao_tang_2(self):
        """Vùng chỉ có TÊN không có đa giác -> tầng 2 phải bỏ qua, không ném lỗi."""
        so = SoVungNguyHiem()
        so.dang_ky_khong_hinh_hoc("KV466C")
        so.dat_trang_thai("KV466C", True)
        g = BoGiaiDinhTuyen(_ctl(so, cau_hinh=_luat()))
        assert g.tranh_hinh_hoc(_tb(10.0, 105.8), 10.0, 106.2) is None
        # ...nhưng TẦNG 1 vẫn phải thấy nó.
        assert [d.doi_tuong for d in g.doi_phuong_thuc()] == ["TEGAR"]


# ===========================================================================
# 4. DÒ MẠCH BAY — `doan_bi_chan`
# ===========================================================================
class TestDoMach:
    def _tb_mach(self, lat, lon, mach, iactwp=0, alt_ft=10000.0):
        return SimpleNamespace(lat=lat, lon=lon, alt_ft=alt_ft,
                               lo_diem=tuple(mach), iactwp=iactwp)

    def test_mach_thong_tra_None(self):
        so = SoVungNguyHiem()
        so.dang_ky(_vuong("VVD32", 12.0, 106.0))     # xa mạch
        g = BoGiaiDinhTuyen(_ctl(so))
        tb = self._tb_mach(10.0, 105.8, [_wp("W1", 10.0, 106.0),
                                         _wp("W2", 10.0, 106.2)])
        assert g.doan_bi_chan(tb) is None

    def test_khong_vung_nao_bat_thi_khoi_do(self):
        so = SoVungNguyHiem()
        so.dang_ky(_vuong("VVD32", 10.0, 106.0, bat=False))
        g = BoGiaiDinhTuyen(_ctl(so))
        tb = self._tb_mach(10.0, 105.8, [_wp("W1", 10.0, 106.2)])
        assert g.doan_bi_chan(tb) is None

    def test_bat_duoc_chang_DAU(self):
        """Vùng nằm giữa vị trí hiện tại và lộ điểm đang hoạt động."""
        so = SoVungNguyHiem()
        so.dang_ky(_vuong("VVD32", 10.0, 106.0))
        g = BoGiaiDinhTuyen(_ctl(so))
        tb = self._tb_mach(10.0, 105.8, [_wp("W1", 10.0, 106.2)])
        assert g.doan_bi_chan(tb) == (10.0, 106.2, "W1")

    def test_bat_duoc_chang_GAP_KHUC_phia_truoc(self):
        """Vùng KHÔNG nằm trên đường thẳng tới IF mà trên một chặng gấp khúc.

        Đây là lý do phải dò theo mạch: đường thẳng từ vị trí hiện tại tới lộ
        điểm cuối `W3` không hề chạm vùng, nhưng chặng `W1→W2` thì có.
        """
        so = SoVungNguyHiem()
        so.dang_ky(_vuong("VVD32", 10.6, 106.0, nua_do=0.05, buffer_nm=1.0))
        g = BoGiaiDinhTuyen(_ctl(so))
        mach = [_wp("W1", 10.6, 105.8), _wp("W2", 10.6, 106.2),
                _wp("W3", 10.0, 106.4)]
        tb = self._tb_mach(10.0, 105.6, mach)
        # Đường thẳng từ vị trí hiện tại tới W3 KHÔNG chạm vùng...
        assert so.duong_thong(10.0, 105.6, 10.0, 106.4, 10000.0)
        # ...nhưng mạch thật thì có, và phải bắt đúng chặng W1->W2.
        assert g.doan_bi_chan(tb) == (10.6, 106.2, "W2")

    def test_bo_qua_lo_diem_DA_BAY_QUA(self):
        """`iactwp` trỏ chặng sau thì vùng ở chặng trước không còn là việc nữa."""
        so = SoVungNguyHiem()
        so.dang_ky(_vuong("VVD32", 10.0, 105.9, nua_do=0.03, buffer_nm=1.0))
        g = BoGiaiDinhTuyen(_ctl(so))
        mach = [_wp("W1", 10.0, 105.95), _wp("W2", 10.3, 106.4)]
        tb = self._tb_mach(10.3, 106.2, mach, iactwp=1)
        assert g.doan_bi_chan(tb) is None

    def test_ngoai_tam_nhin_thi_khong_bao(self):
        so = SoVungNguyHiem()
        so.dang_ky(_vuong("VVD32", 10.0, 108.0))
        g = BoGiaiDinhTuyen(_ctl(so))
        mach = [_wp("W1", 10.0, 106.0), _wp("W2", 10.0, 108.2)]
        tb = self._tb_mach(10.0, 105.9, mach)
        assert g.doan_bi_chan(tb, tam_nhin_nm=20.0) is None
        assert g.doan_bi_chan(tb, tam_nhin_nm=400.0) == (10.0, 108.2, "W2")

    def test_khong_co_mach_thi_tra_None(self):
        so = SoVungNguyHiem()
        so.dang_ky(_vuong("VVD32", 10.0, 106.0))
        g = BoGiaiDinhTuyen(_ctl(so))
        assert g.doan_bi_chan(self._tb_mach(10.0, 105.8, [])) is None

    def test_loc_theo_do_cao(self):
        """Vùng có trần thật: bay trên trần thì mạch coi như thông."""
        so = SoVungNguyHiem()
        so.dang_ky(VungNguyHiem(
            ma="VVD41", loai=LOAI_PRD,
            gioi_han=GioiHanCao(0.0, 6000.0, False, "", "test"),
            dinh=((9.95, 105.95), (10.05, 105.95),
                  (10.05, 106.05), (9.95, 106.05)),
            buffer_nm=1.0, bat=True,
        ))
        g = BoGiaiDinhTuyen(_ctl(so))
        mach = [_wp("W1", 10.0, 106.2)]
        assert g.doan_bi_chan(self._tb_mach(10.0, 105.8, mach, alt_ft=3000.0))
        assert g.doan_bi_chan(
            self._tb_mach(10.0, 105.8, mach, alt_ft=20000.0)) is None


# ===========================================================================
# 5. TRÊN DỮ LIỆU P/R/D THẬT
# ===========================================================================
@pytest.mark.skipif(not os.path.exists(_TEP_PRD), reason="thiếu tệp P/R/D")
class TestVungThat:
    def test_tranh_duoc_mot_vung_that(self):
        """Bật một vùng thật, bay xuyên tâm nó, phải dựng được vòng tránh."""
        so = SoVungNguyHiem()
        so.nap_prd(_TEP_PRD)
        ma = next(
            (v.ma for v in so._vung.values()
             if v.dinh and not v.gioi_han.tranh_ngang),
            None,
        )
        if ma is None:
            pytest.skip("không có vùng nào quy đổi được cao độ")
        so.dat_trang_thai(ma, True)
        v = so.lay(ma)
        tam = v.tam_xap_xi()
        alt = (v.gioi_han.san_ft + min(v.gioi_han.tran_ft, 40000.0)) / 2.0

        # Đoạn bay xuyên qua tâm vùng theo hướng đông–tây, hai đầu đủ xa.
        d = 0.6
        g = BoGiaiDinhTuyen(_ctl(so))
        pa = g.tranh_hinh_hoc(_tb(tam[0], tam[1] - d, alt), tam[0], tam[1] + d)
        assert pa is not None, f"{ma}: không dựng được vòng tránh"
        assert ma in pa.ma_vung_chan
        c = pa.diem_tiep_tuyen
        assert so.duong_thong(tam[0], tam[1] - d, c[0], c[1], alt)
        assert so.duong_thong(c[0], c[1], tam[0], tam[1] + d, alt)

    def test_tat_het_thi_khong_vung_nao_chan(self):
        """74 vùng nạp vào đều TẮT -> không đoạn bay nào bị chặn."""
        so = SoVungNguyHiem()
        tk = so.nap_prd(_TEP_PRD)
        assert tk["so_vung"] > 0
        g = BoGiaiDinhTuyen(_ctl(so))
        assert g.tranh_hinh_hoc(_tb(10.8, 106.6), 11.2, 107.2) is None
