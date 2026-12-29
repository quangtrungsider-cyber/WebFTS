"""Giao diện bảng SUA/FUA phải khớp với phía engine.

    python -m pytest tests/test_webfts_atc_ui_fua.py -q

Bảng SUA/FUA (`frontend/src/ui/modals/SuaFuaModal.ts`) là chỗ DUY NHẤT trong
giao diện phát lệnh `VATC_FUA` — tức nó đổi luồng bay thật, không chỉ đổi thứ
được vẽ. Ba thứ phải khớp engine mà TypeScript KHÔNG tự kiểm được:

 1. Danh sách 12 vùng "chỉ có tên" bị chép sang TS để giao diện liệt kê được mà
    không phải gọi engine. Nguồn sự thật là `entry.VUNG_CHI_CO_TEN`.
 2. Khoá tra cứu mã vùng trong geojson là `properties.name`, KHÔNG phải
    `ICAO_TXT` (thuộc tính AIXM nằm trong chuỗi `description` phẳng). Dùng nhầm
    thì biểu thức tô đậm không khớp vùng nào và **im lặng không chạy**.
 3. Thứ tự tham số và cách cắt trường rỗng của chuỗi `VATC_FUA`.

Đây là phép kiểm rẻ nhất chặn được kiểu hỏng "hai bên lệch nhau mà không ai
biết" — cùng lối với `test_webfts_atc_reroute.py::_regex_atwi` (đọc regex từ mã
nguồn bộ phân tích thay vì chép lại).
"""
from __future__ import annotations

import json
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

_TS_MODAL = os.path.join(_REPO, "frontend", "src", "ui", "modals", "SuaFuaModal.ts")
_TS_CONTROLS = os.path.join(
    _REPO, "frontend", "src", "ui", "map", "VietnamKmlAirspaceControls.ts"
)
_GEOJSON = os.path.join(
    _REPO, "WebATM", "static", "data", "vatm_kmz", "vatm_prd_airspace.geojson"
)


def _nguon(duong_dan: str) -> str:
    with open(duong_dan, encoding="utf-8") as f:
        return f.read()


def _vung_chi_co_ten_python() -> tuple[str, ...]:
    """Hằng số phía engine — nạp module mà KHÔNG dựng engine."""
    from bluesky.plugins.webfts_atc import entry
    return tuple(entry.WebftsAtc.VUNG_CHI_CO_TEN)


def _vung_chi_co_ten_ts() -> list[str]:
    """Mảng `VUNG_CHI_CO_TEN` đọc từ mã nguồn TypeScript."""
    m = re.search(
        r"export const VUNG_CHI_CO_TEN:\s*readonly string\[\]\s*=\s*\[(.*?)\]",
        _nguon(_TS_CONTROLS),
        re.DOTALL,
    )
    assert m, f"không tìm thấy VUNG_CHI_CO_TEN trong {_TS_CONTROLS}"
    return re.findall(r'"([^"]+)"', m.group(1))


class TestDanhSachVung:
    def test_12_vung_chi_co_ten_khop_hai_ben(self):
        """Lệch một mã là giao diện thiếu/thừa một vùng người trực bật được."""
        assert _vung_chi_co_ten_ts() == list(_vung_chi_co_ten_python())

    def test_dung_12_ma(self):
        assert len(_vung_chi_co_ten_python()) == 12

    def test_khong_ma_nao_trung_voi_vung_co_hinh_hoc(self):
        """12 mã này phải VẮNG MẶT trong geojson — nếu có thì chúng vẽ được rồi.

        Trùng nghĩa là giao diện liệt kê hai lần cùng một vùng, và nhãn "không vẽ
        được" sẽ nói sai.
        """
        geo = json.loads(_nguon(_GEOJSON))
        ten_geo = {
            (f.get("properties") or {}).get("name")
            for f in geo.get("features") or []
        }
        trung = sorted(set(_vung_chi_co_ten_python()) & ten_geo)
        assert not trung, f"vừa có trong geojson vừa bị gắn 'chỉ có tên': {trung}"


class TestHangPRD:
    """Bảng hạng P/R/D của giao diện phải khớp engine.

    Hạng quyết định tầng 2 có bẻ hướng hay không, nên lệch bảng này nghĩa là
    giao diện hứa một đằng engine làm một nẻo.
    """

    def test_bang_tien_to_khop_hai_ben(self):
        from bluesky.plugins.webfts_atc.prd_limits import HANG_THEO_TIEN_TO

        m = re.search(
            r"export const HANG_THEO_TIEN_TO:[^=]*=\s*\{(.*?)\}",
            _nguon(_TS_CONTROLS), re.DOTALL,
        )
        assert m, "không tìm thấy HANG_THEO_TIEN_TO trong TS"
        ts = dict(re.findall(r"(\w+):\s*'([PRD])'", m.group(1)))
        assert ts == dict(HANG_THEO_TIEN_TO)

    def test_hang_duoc_tranh_khop_hai_ben(self):
        from bluesky.plugins.webfts_atc.prd_limits import HANG_TRANH_HINH_HOC

        m = re.search(
            r"export const HANG_TRANH_HINH_HOC:[^=]*=\s*\[(.*?)\]",
            _nguon(_TS_CONTROLS), re.DOTALL,
        )
        assert m, "không tìm thấy HANG_TRANH_HINH_HOC trong TS"
        assert set(re.findall(r"'([PRD])'", m.group(1))) == set(HANG_TRANH_HINH_HOC)

    def test_R_khong_nam_trong_nhom_duoc_tranh(self):
        """Chốt chính quyết định: hạng `R` KHÔNG được tầng 2 vòng tránh."""
        from bluesky.plugins.webfts_atc.prd_limits import HANG_TRANH_HINH_HOC

        assert "R" not in HANG_TRANH_HINH_HOC
        assert {"P", "D"} == set(HANG_TRANH_HINH_HOC)

    def test_ts_gui_AVOID_khi_ep_tranh(self):
        """Ô "ÉP vòng tránh" phải đổi trạng thái gửi đi thành `AVOID`."""
        nguon = _nguon(_TS_MODAL)
        assert "'AVOID'" in nguon
        assert "epTranh" in nguon


class TestKhoaTraCuu:
    def test_geojson_dung_khoa_name_cho_moi_vung(self):
        """`properties.name` phải có đủ, không trùng, và khớp `prd_limits.ma_vung()`."""
        from bluesky.plugins.webfts_atc.prd_limits import ma_vung

        geo = json.loads(_nguon(_GEOJSON))
        fs = geo.get("features") or []
        ten = [(f.get("properties") or {}).get("name") for f in fs]
        assert fs, "geojson P/R/D rỗng"
        assert all(t for t in ten), "có feature thiếu `name`"
        assert len(set(ten)) == len(ten), "có `name` trùng lặp"
        assert ten == [ma_vung(f.get("properties") or {}) for f in fs]

    def test_ts_khong_dung_ICAO_TXT_lam_khoa_ban_do(self):
        """`ICAO_TXT` KHÔNG ở cấp cao nhất; dùng nó thì tô đậm im lặng không chạy."""
        nguon = _nguon(_TS_CONTROLS)
        assert '["get", "name"]' in nguon
        assert '["get", "ICAO_TXT"]' not in nguon

    def test_icao_txt_that_su_khong_o_cap_cao_nhat(self):
        """Chốt lại tiền đề của bài trên bằng chính dữ liệu, không bằng trí nhớ."""
        geo = json.loads(_nguon(_GEOJSON))
        for f in (geo.get("features") or [])[:5]:
            assert "ICAO_TXT" not in (f.get("properties") or {})


class TestLenhPhatRa:
    def test_dung_dung_ten_lenh_cua_engine(self):
        """Tên lệnh trong TS phải đúng lệnh engine đã đăng ký."""
        assert "VATC_FUA" in _nguon(_TS_MODAL)

    def test_thu_tu_tham_so_khop_chu_ky_python(self):
        """TS dựng `ma,state,lower,upper,buffer` — đúng thứ tự `entry.vatc_fua`."""
        import inspect

        from bluesky.plugins.webfts_atc import entry

        tham_so = list(inspect.signature(entry.WebftsAtc.vatc_fua).parameters)
        assert tham_so == ["self", "zone", "state", "lower", "upper", "buffer"]

    def test_chi_cat_truong_rong_o_CUOI(self):
        """Trường rỗng ở GIỮA phải giữ dấu phẩy, nếu không tham số trôi vị trí.

        `VATC_FUA Z,ON,,,8` nghĩa là "giữ dải cao, đặt biên đệm 8 NM". Cắt dấu
        phẩy giữa thành `Z,ON,8` thì 8 trôi vào `lower` — tức đặt SÀN 8 ft.
        Dựng lại đúng thuật toán của TS rồi kiểm trên các tổ hợp đáng ngại.
        """
        def dung(ma, on, lower, upper, buffer):
            phan = [ma, "ON" if on else "OFF",
                    "" if lower is None else str(lower),
                    "" if upper is None else str(upper),
                    "" if buffer is None else str(buffer)]
            while len(phan) > 2 and phan[-1] == "":
                phan.pop()
            return f"VATC_FUA {','.join(phan)}"

        assert dung("VVD32", True, None, None, None) == "VATC_FUA VVD32,ON"
        assert dung("VVD32", False, None, None, None) == "VATC_FUA VVD32,OFF"
        assert dung("VVD32", True, None, None, 8) == "VATC_FUA VVD32,ON,,,8"
        assert dung("VVD32", True, 0, 9000, None) == "VATC_FUA VVD32,ON,0,9000"
        assert dung("VVD32", True, 0, 9000, 5) == "VATC_FUA VVD32,ON,0,9000,5"
        # Sàn 0 là trị số HỢP LỆ, không được biến thành trường rỗng.
        assert dung("VVD32", True, 0, None, None) == "VATC_FUA VVD32,ON,0"

    def test_khong_co_nut_bat_hang_loat(self):
        """Bật hàng loạt vùng cấm bằng một cú nhấp là sai bản chất khai thác.

        Kiểm trên PHÉP GÁN NHÃN NÚT chứ không phải trên cả tệp: bản đầu của bài
        này tìm chuỗi "Bật tất cả" ở bất cứ đâu nên khớp luôn chính dòng chú
        thích giải thích vì sao không có nút đó — một phép kiểm tự báo động vì
        văn xuôi của chính mình.
        """
        nhan = re.findall(r"innerText\s*=\s*'([^']+)'", _nguon(_TS_MODAL))
        assert "Tắt tất cả" in nhan
        assert not [t for t in nhan if t.startswith("Bật tất cả")]
