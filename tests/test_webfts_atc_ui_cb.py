"""Giao diện ổ mây CB phải khớp ba lệnh `VATC_CB_*` của engine.

    python -m pytest tests/test_webfts_atc_ui_cb.py -q

`CbCloudLayer.ts` là chỗ giao diện phát `VATC_CB_ADD/MOVE/DEL`, tức nó **đổi
luồng bay thật** (tàu bay vector vòng tránh — CT1; mây chắn trục tiếp cận cuối
liên tục 10 s thì đổi đầu CHC — CT4). TypeScript không tự kiểm được ba thứ:

 1. **Thứ tự tham số** của chuỗi lệnh so với chữ ký Python. Lệch một vị trí là
    bán kính trôi vào trần, hoặc trần trôi vào sàn — engine vẫn nhận, vẫn chạy,
    và không ai thấy cho tới khi ổ mây chắn nhầm tầng.
 2. **Trị số mặc định** phải trùng mặc định phía Python, nếu không cùng một thao
    tác "đặt ổ mây" cho hai kết quả khác nhau tuỳ đi qua giao diện hay Console.
 3. **KHÔNG phát lệnh trong lúc kéo.** Đây là hàng rào thứ nhất cho tình huống
    người dùng nêu 28/12/2026 ("kéo lướt ổ mây ngang qua đường băng"); mất nó
    thì CT4 phải tự lọc hàng trăm vị trí trung gian.

Cùng lối với `test_webfts_atc_ui_fua.py`: đọc mã nguồn TS bằng regex rồi đối
chiếu với `inspect.signature`, thay vì chép lại chữ ký sang một bảng thứ hai.
"""
from __future__ import annotations

import inspect
import os
import re
import sys

import pytest

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_FTS = os.path.join(_REPO, "FTS Server")

pytest.importorskip("numpy")
if not os.path.isdir(os.path.join(_FTS, "bluesky")):
    pytest.skip("Không tìm thấy engine Vatm-Engine", allow_module_level=True)

if _FTS not in sys.path:
    sys.path.insert(0, _FTS)

_TS_LAYER = os.path.join(_REPO, "frontend", "src", "ui", "map", "CbCloudLayer.ts")
_TS_MODAL = os.path.join(_REPO, "frontend", "src", "ui", "modals", "CbCloudModal.ts")


def _nguon(p: str) -> str:
    with open(p, encoding="utf-8") as f:
        return f.read()


def _tham_so(ten_ham: str) -> list[str]:
    from bluesky.plugins.webfts_atc import entry
    return [p for p in inspect.signature(
        getattr(entry.WebftsAtc, ten_ham)).parameters if p != "self"]


class TestThuTuThamSo:
    def test_CB_ADD_dung_thu_tu_chu_ky_python(self):
        """Chuỗi TS phải ghép đúng `cbid,lat,lon,radius,topfl,baseft,buffer,severity`."""
        assert _tham_so("vatc_cb_add") == [
            "cbid", "lat", "lon", "radius", "topfl", "baseft", "buffer", "severity",
        ]
        # Lấy TRỌN thân `phatAdd()`, không chỉ đoạn template đầu: chuỗi lệnh bị
        # cắt làm hai mảnh nối bằng `+` cho vừa chiều dài dòng, nên regex dừng ở
        # backtick đầu tiên sẽ chỉ thấy 4/8 trường (bản đầu của bài này mắc đúng
        # lỗi đó và báo oan là mã sai thứ tự).
        m = re.search(r"function phatAdd\(.*?\n\}", _nguon(_TS_LAYER), re.DOTALL)
        assert m, "không tìm thấy function phatAdd() trong CbCloudLayer.ts"
        assert "VATC_CB_ADD" in m.group(0)
        truong = re.findall(r"o\.(\w+)", m.group(0))
        assert truong == [
            "ma", "lat", "lon", "banKinhNm", "tranFl", "sanFt", "demNm", "mucDo",
        ], f"thứ tự tham số CB_ADD lệch: {truong}"

    def test_CB_MOVE_dung_thu_tu_va_KHONG_gui_ban_kinh(self):
        """`MOVE` chỉ gửi `id,lat,lon` — bán kính để `ADD` lo (nó cũng CẬP NHẬT)."""
        assert _tham_so("vatc_cb_move") == ["cbid", "lat", "lon", "radius"]
        m = re.search(r"VATC_CB_MOVE \$\{(.+?)\`", _nguon(_TS_LAYER), re.DOTALL)
        assert m
        truong = re.findall(r"o\.(\w+)", m.group(1))
        assert truong == ["ma", "lat", "lon"]

    def test_CB_DEL_co_ca_mot_ma_va_ALL(self):
        assert _tham_so("vatc_cb_del") == ["cbid"]
        nguon = _nguon(_TS_LAYER)
        assert "VATC_CB_DEL ${ma}" in nguon
        assert "VATC_CB_DEL ALL" in nguon


class TestTriSoMacDinh:
    """Mặc định của giao diện phải trùng mặc định của lệnh engine."""

    def _mac_dinh_python(self) -> dict:
        from bluesky.plugins.webfts_atc import entry
        return {
            k: v.default
            for k, v in inspect.signature(entry.WebftsAtc.vatc_cb_add).parameters.items()
        }

    def _mac_dinh_ts(self) -> dict:
        m = re.search(r"const MAC_DINH = \{(.+?)\}", _nguon(_TS_LAYER), re.DOTALL)
        assert m, "không tìm thấy MAC_DINH trong CbCloudLayer.ts"
        ra: dict[str, object] = {}
        for k, v in re.findall(r"(\w+):\s*([^,\n}]+)", m.group(1)):
            v = v.strip().strip('"')
            ra[k] = float(v) if re.fullmatch(r"-?\d+(\.\d+)?", v) else v
        return ra

    def test_tran_san_dem_muc_do_trung_python(self):
        py, ts = self._mac_dinh_python(), self._mac_dinh_ts()
        assert ts["tranFl"] == py["topfl"].default if hasattr(py["topfl"], "default") \
            else ts["tranFl"] == py["topfl"]
        assert ts["sanFt"] == py["baseft"]
        assert ts["demNm"] == py["buffer"]
        assert ts["mucDo"] == py["severity"]

    def test_ban_kinh_mac_dinh_duong(self):
        """Python mặc định `radius=0` và TỪ CHỐI 0, nên giao diện phải tự chọn.

        Không so với Python ở trường này: `0` bên đó là "chưa nêu", còn lệnh thì
        bác bán kính không dương. Giao diện phải gửi một trị số dùng được.
        """
        assert self._mac_dinh_ts()["banKinhNm"] > 0


class TestKhongPhatKhiKeo:
    """Hàng rào thứ nhất chống 'kéo lướt ổ mây qua đường băng'."""

    def test_ham_keo_khong_goi_phat(self):
        """`keo()` chỉ được vẽ lại, KHÔNG phát lệnh."""
        nguon = _nguon(_TS_LAYER)
        m = re.search(r"function keo\(.*?\n\}", nguon, re.DOTALL)
        assert m, "không tìm thấy function keo()"
        than = m.group(0)
        assert "phat(" not in than, "keo() phát lệnh trong lúc kéo — sai thiết kế"
        assert "ve()" in than, "keo() phải vẽ lại để người dùng thấy ổ mây đi theo"

    def test_ham_tha_moi_phat_MOVE(self):
        """Đúng MỘT lệnh cho cả thao tác kéo, phát lúc thả."""
        m = re.search(r"function tha\(.*?\n\}", _nguon(_TS_LAYER), re.DOTALL)
        assert m, "không tìm thấy function tha()"
        than = m.group(0)
        assert than.count("phat(") == 1
        assert "VATC_CB_MOVE" in than

    def test_co_ghi_chu_giai_thich_vi_sao(self):
        """Quyết định này dễ bị 'sửa cho mượt' nếu không ai biết lý do."""
        nguon = _nguon(_TS_LAYER)
        assert "kéo lướt" in nguon
        assert "GIAY_CHAN_TOI_THIEU" in nguon or "10 s" in nguon


class TestCanhBaoGiaoDien:
    def test_bang_noi_ro_doi_luong_bay_that(self):
        assert "đổi luồng bay thật" in _nguon(_TS_MODAL)

    def test_co_nut_dong_bo_lai(self):
        """Giao diện không đọc được sổ vùng nên phải có lối kéo hai bên về một mối."""
        assert "Đồng bộ lại" in _nguon(_TS_MODAL)
        assert "dongBoLai" in _nguon(_TS_LAYER)
