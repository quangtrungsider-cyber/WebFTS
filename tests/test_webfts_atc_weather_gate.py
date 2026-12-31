"""Kiểm CT2 + CT3 — mây phủ cửa vào (`weather_gate`).

    python -m pytest tests/test_webfts_atc_weather_gate.py -q

Kiểm bằng dữ liệu giả: mô-đun cố ý thuần logic nên không cần dựng mô phỏng.
Riêng một bài đọc bảng thay thế THẬT từ `lt_tsn_v41_rules.json` — để nếu bảng
đó đổi thì bài kiểm gãy chứ không im lặng chạy trên giả định cũ.
"""
from __future__ import annotations

import json
import os
import sys

import pytest

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_FTS = os.path.join(_REPO, "FTS Server")
if _FTS not in sys.path:
    sys.path.insert(0, _FTS)

from bluesky.plugins.webfts_atc.weather_gate import (  # noqa: E402
    NHAN,
    TU_KHOA_ATWI,
    BoDoiCuaVIThoiTiet,
)

BANG = {
    "TEGAR": {"thay_bang": "UNVOR", "khi": "KV466C hoạt động"},
    "AKVUK": {"thay_bang": "XOBAV", "khi": "KV88 hoạt động"},
    "MOXEB": {"thay_bang": "GUTAX", "khi": "MOXEB không dùng được"},
}


def _bo(phu: set, bang=None) -> BoDoiCuaVIThoiTiet:
    return BoDoiCuaVIThoiTiet(lambda t: t in phu, lambda: bang if bang is not None else BANG)


# ---------------------------------------------------------------------------
# Không phải làm gì
# ---------------------------------------------------------------------------
def test_cua_thoang_thi_khong_lam_gi():
    q = _bo(set()).xet("TEGAR")
    assert q.hanh_dong == "KHONG" and not q.phai_lam_gi
    assert "đang thoáng" in q.ly_do


def test_chua_gan_cua_thi_khong_lam_gi():
    q = _bo({"TEGAR"}).xet("")
    assert q.hanh_dong == "KHONG"


# ---------------------------------------------------------------------------
# CT2 — đổi cửa vào
# ---------------------------------------------------------------------------
def test_may_phu_cua_va_co_thay_the_thoang_thi_DOI():
    q = _bo({"TEGAR"}).xet("TEGAR")
    assert q.hanh_dong == "DOI_CUA" and q.cua_moi == "UNVOR"
    assert q.nhan == NHAN == "WX_AVOID"


def test_quyet_dinh_doi_cua_mang_co_can_xac_nhan():
    """Bảng thay thế viết cho ca QUÂN SỰ — dùng cho thời tiết là suy diễn."""
    q = _bo({"TEGAR"}).xet("TEGAR")
    assert q.can_xac_nhan, "thiếu cờ can_xac_nhan cho một suy diễn"
    assert "SUY DIỄN" in q.ly_do
    assert "KV466C" in q.ly_do, "lý do phải nêu điều kiện GỐC của bảng"


def test_MOXEB_khong_can_xac_nhan():
    """Điều kiện gốc là "MOXEB không dùng được" — không gắn vùng quân sự nào."""
    q = _bo({"MOXEB"}).xet("MOXEB")
    assert q.hanh_dong == "DOI_CUA" and q.cua_moi == "GUTAX"
    assert not q.can_xac_nhan
    assert "SUY DIỄN" not in q.ly_do


# ---------------------------------------------------------------------------
# CT3 — vòng chờ
# ---------------------------------------------------------------------------
def test_khong_co_thay_the_thi_VONG_CHO():
    q = _bo({"BIXEX"}, bang={}).xet("BIXEX")
    assert q.hanh_dong == "VONG_CHO"
    assert "không có khu chờ thay thế" in q.ly_do


def test_thay_the_cung_bi_phu_thi_VONG_CHO():
    q = _bo({"TEGAR", "UNVOR"}).xet("TEGAR")
    assert q.hanh_dong == "VONG_CHO"
    assert "UNVOR" in q.ly_do, "lý do phải nói rõ khu chờ thay thế cũng bị phủ"


# ---------------------------------------------------------------------------
# Nhãn ATWI
# ---------------------------------------------------------------------------
def test_moi_ly_do_hanh_dong_deu_chua_tu_khoa_WX():
    """Bên tiêu thụ có thể ghép `lenh + tham_so` mà bỏ nhãn — lý do phải giữ dấu vết."""
    for phu, cua in (({"TEGAR"}, "TEGAR"), ({"TEGAR", "UNVOR"}, "TEGAR")):
        q = _bo(phu).xet(cua)
        assert q.phai_lam_gi
        assert TU_KHOA_ATWI in q.ly_do


def test_ly_do_khop_dung_MOT_ma_atwi():
    """Chạy qua chính bảng `patterns` của `atwi_analyzer`, không chép tay regex."""
    import re
    import WebATM.server.atwi_analyzer as _aa  # noqa: F401  (chỉ để chắc tệp tồn tại)

    nguon = open(os.path.join(_REPO, "WebATM", "server", "atwi_analyzer.py"),
                 encoding="utf-8").read()
    pat = {}
    for m in re.finditer(r'"(\w+)": re\.compile\(r"\(([^"]+)\)", re\.IGNORECASE\)',
                         nguon):
        pat[m.group(1)] = re.compile(f"({m.group(2)})", re.I)
    assert "WEATHER_DEVIATION" in pat, "không đọc được bảng patterns từ mã nguồn"

    q = _bo({"TEGAR"}).xet("TEGAR")
    khop = [k for k, r in pat.items() if r.search(q.ly_do)]
    assert "WEATHER_DEVIATION" in khop, f"lý do không khớp mã thời tiết: {q.ly_do}"
    assert khop == ["WEATHER_DEVIATION"], (
        f"lý do khớp NHIỀU mã {khop} — vòng khớp không có `break` nên sẽ đếm "
        f"vào tất cả: {q.ly_do}"
    )


def test_ly_do_khong_dung_chu_MILES():
    """Regex `MIL` không có `\\b` nên ăn luôn "MILES" → đếm nhầm MILITARY_COORD."""
    for phu, cua in (({"TEGAR"}, "TEGAR"), ({"TEGAR", "UNVOR"}, "TEGAR")):
        assert "MILES" not in _bo(phu).xet(cua).ly_do.upper()


# ---------------------------------------------------------------------------
# Bảng thật
# ---------------------------------------------------------------------------
_CFG = os.path.join(_FTS, "bluesky", "plugins", "webfts_atc", "configs",
                    "lt_tsn_v41_rules.json")


@pytest.mark.skipif(not os.path.exists(_CFG), reason="không có tệp cấu hình")
def test_bang_thay_the_that_van_dung_duoc():
    """Đọc `khu_cho.thay_the_fua` THẬT — bảng đổi thì bài này gãy, không im lặng."""
    with open(_CFG, encoding="utf-8") as f:
        j = json.load(f)

    def tim(o, k, d=0):
        if d > 6:
            return
        if isinstance(o, dict):
            for a, b in o.items():
                if a == k:
                    yield b
                yield from tim(b, k, d + 1)
        elif isinstance(o, list):
            for x in o:
                yield from tim(x, k, d + 1)

    bang = next(tim(j, "thay_the_fua"), None)
    assert bang, "không còn `khu_cho.thay_the_fua` — CT2 mất nguồn thay thế"
    thuc = {k: v for k, v in bang.items() if not k.startswith("_")}
    assert "TEGAR" in thuc and "AKVUK" in thuc

    bo = BoDoiCuaVIThoiTiet(lambda t: t == "TEGAR", lambda: thuc)
    q = bo.xet("TEGAR")
    assert q.hanh_dong == "DOI_CUA" and q.cua_moi == "UNVOR"
    assert q.can_xac_nhan


def test_ba_star_chuyen_tiep_cua_de_bai_VAN_chua_co():
    """`9S`/`9T`/`9R` chưa có trong kho — khi nào có thì bỏ cờ `can_xac_nhan`.

    Bài này CỐ Ý khẳng định điều còn thiếu. Nếu ai đó thêm bảng chuyển tiếp
    thật, bài gãy và nhắc đúng việc cần làm: đổi nguồn, bỏ suy diễn.
    """
    if not os.path.exists(_CFG):
        pytest.skip("không có tệp cấu hình")
    s = open(_CFG, encoding="utf-8").read()
    co = [k for k in ("9S", "9T", "9R") if k in s]
    assert not co, (
        f"Đã có {co} trong cấu hình — CT2 nên dùng bảng chuyển tiếp THẬT thay "
        f"cho `thay_the_fua`, và bỏ cờ can_xac_nhan."
    )


# ---------------------------------------------------------------------------
# chốt cái bẫy đã làm CẢ NHÁNH CT2/CT3 CHÍNH chết lặng
# ---------------------------------------------------------------------------


def test_khu_cho_dung_truong_diem_chu_khong_phai_ten():
    """`KhuCho` KHÔNG có trường `ten` — tên khu chờ nằm ở `diem`.

    Đây là bài chốt một lỗi đã sống nhiều ngày mà cả bộ kiểm vẫn xanh.
    `delay_tiers.chay` truyền `getattr(khu, "ten", "")` làm `ten_hoi` cho
    `_ap_dung_cua_may`; `KhuCho` là dataclass đông cứng và không hề có trường
    đó, nên biểu thức LUÔN trả `""` và hàm thoát ngay ở phép kiểm
    ``if bo is None or not ten_hoi``. Hệ quả: nhánh CT2/CT3 **chính** — hỏi về
    cửa vào mà `chon_diem` vừa chọn — chưa từng chạy một lần nào.

    HAI THỨ ĐÃ CHE LỖI NÀY, cả hai đều đáng nhớ:

    1. Giá trị mặc định của `getattr` biến một `AttributeError` ồn ào (nổ ngay
       lần chạy đầu) thành một nhánh chết im lặng.
    2. Nhánh LEO THANG truyền thẳng TÊN lộ điểm nên vẫn chạy, và nó sinh đủ
       bản ghi `GATE_REROUTE` để `test_co_doi_cua_hoac_giu_cho_vi_may` xanh.
       Bài kiểm xanh **nhờ đường vòng**, che mất đường chính đang hỏng.

    Vì sao chốt ở đây chứ không chốt bằng phép đo đầu–cuối: đã thử hai cách và
    cả hai đều không dùng được. Đếm bản ghi `GATE_REROUTE` theo mốc thời gian
    KHÔNG phân biệt được hai nhánh — đo 30/12/2026, cả lần chạy khi đường chính
    còn hỏng cũng có đủ 6 bản ghi ở giây 481, vì ổ mây chặn mạch của cả 6 chuyến
    cùng lúc nên nhánh leo thang tự nổ hết. Còn cờ `ghi_chu["cua_may"]
    ["da_biet_bi_phu"]` thì chỉ là ẢNH CHỤP tick cuối: đo được 1/6 chuyến mang
    `False`, dựng khẳng định trên một mẫu như thế là bài kiểm sẽ lật bất cứ lúc
    nào. Nên chốt thẳng vào sự thật cấu trúc.
    """
    from bluesky.plugins.webfts_atc.airport_model import KhuCho

    k = KhuCho(diem="TEGAR", loai="cua_vao_tmc")
    assert k.diem == "TEGAR"
    assert not hasattr(k, "ten"), (
        "`KhuCho` vừa mọc thêm trường `ten` — nếu đó là chủ ý thì sửa luôn ghi "
        "chú ở `delay_tiers.chay`, đừng để hai tên cùng tồn tại"
    )
    assert getattr(k, "ten", "") == "", (
        "`getattr(khu, 'ten', '')` trả rỗng — bất kỳ chỗ nào dùng nó làm tên "
        "khu chờ đều đang tắt lặng lẽ cả một nhánh quyết định"
    )
