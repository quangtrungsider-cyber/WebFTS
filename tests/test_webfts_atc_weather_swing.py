"""Kiểm CT4 — quyết định đổi đầu CHC vì mây (`weather_swing`).

    python -m pytest tests/test_webfts_atc_weather_swing.py -q

Kiểm bằng ĐỒNG HỒ GIẢ, không dựng mô phỏng: mô-đun này cố ý thuần logic, không
tác dụng phụ, nên kiểm được trọn vẹn mà không tốn 10 phút mỗi lượt.

Bài quan trọng nhất là `test_keo_luot_o_may_ngang_duong_bang_KHONG_doi_dau` —
người dùng nêu đích danh tình huống đó ngày 28/12/2026: *"tránh trường hợp bạn
chỉ kéo lướt ổ mây ngang qua đường băng để đặt sang chỗ khác mà hệ thống đã vội
đảo đầu CHC"*.
"""
from __future__ import annotations

import os
import sys

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_FTS = os.path.join(_REPO, "FTS Server")
if _FTS not in sys.path:
    sys.path.insert(0, _FTS)

from bluesky.plugins.webfts_atc.weather_swing import (  # noqa: E402
    GIAY_CHAN_TOI_THIEU,
    NHAN,
    BoDoiDauVIThoiTiet,
)

C_HIEN, C_DOI = "C2", "C1"


def _bo(**kw) -> BoDoiDauVIThoiTiet:
    return BoDoiDauVIThoiTiet(**kw)


def _thong(chan: set):
    """Hàm kiểm giả: cấu hình nào nằm trong `chan` thì coi là bị chắn."""
    return lambda cfg: cfg not in chan


def _co_may(co=True):
    return lambda: co


# ---------------------------------------------------------------------------
# Hàng rào 1 — chắn liên tục
# ---------------------------------------------------------------------------
def test_truc_thong_thi_khong_doi():
    b = _bo()
    q = b.xet(0.0, C_HIEN, C_DOI, _thong(set()), _co_may())
    assert not q.nen_doi and "đang thông" in q.ly_do


def test_chan_du_lau_va_dau_doi_dien_thong_thi_DOI():
    b = _bo()
    for t in range(0, 12):
        q = b.xet(float(t), C_HIEN, C_DOI, _thong({C_HIEN}), _co_may())
    assert q.nen_doi, q.ly_do
    assert q.cfg_moi == C_DOI
    assert q.giay_da_chan >= GIAY_CHAN_TOI_THIEU
    assert q.nhan == NHAN == "WX_AVOID"


def test_chua_du_10_giay_thi_chua_doi():
    b = _bo()
    for t in (0.0, 3.0, 6.0, 9.0):
        q = b.xet(t, C_HIEN, C_DOI, _thong({C_HIEN}), _co_may())
    assert not q.nen_doi
    assert "mới chắn 9s" in q.ly_do


def test_keo_luot_o_may_ngang_duong_bang_KHONG_doi_dau():
    """TÌNH HUỐNG NGƯỜI DÙNG DẶN: ổ mây quét ngang trục rồi đi tiếp.

    Chắn 6 giây — chưa tới ngưỡng — rồi thông trở lại. Sau đó dù có chắn lại
    thì đồng hồ phải đếm TỪ ĐẦU, không cộng dồn 6 giây cũ.
    """
    b = _bo()
    for t in range(0, 7):                       # chắn 0..6 s
        b.xet(float(t), C_HIEN, C_DOI, _thong({C_HIEN}), _co_may())
    assert b.giay_da_chan(C_HIEN) == 6.0

    q = b.xet(7.0, C_HIEN, C_DOI, _thong(set()), _co_may())   # mây đi qua
    assert not q.nen_doi
    assert b.giay_da_chan(C_HIEN) == 0.0, "đồng hồ phải về 0 khi trục thông lại"

    # Chắn lại 6 giây nữa: tổng cộng 12 s nhưng KHÔNG liên tục -> vẫn KHÔNG đổi.
    #
    # Bản đầu của bài này khẳng định `q.nen_doi` — mâu thuẫn với chính tên bài.
    # Mã chạy đúng, test viết sai. Giữ lại ghi chú vì đây là cái bẫy dễ mắc:
    # tổng thời gian chắn KHÔNG phải là tiêu chí, chỉ chuỗi LIÊN TỤC mới là.
    for t in range(8, 15):
        q = b.xet(float(t), C_HIEN, C_DOI, _thong({C_HIEN}), _co_may())
    assert not q.nen_doi, (
        f"6+6 giây không liên tục mà đã đổi đầu CHC — đúng ca kéo lướt phải chặn. "
        f"Đoạn thứ hai mới {q.giay_da_chan:.0f}s."
    )
    assert q.giay_da_chan == 6.0

    # Và nếu ổ mây ĐỨNG YÊN đủ lâu thì mới được đổi — để chắc hàng rào không
    # chặn cả trường hợp thật.
    for t in range(15, 21):
        q = b.xet(float(t), C_HIEN, C_DOI, _thong({C_HIEN}), _co_may())
    assert q.nen_doi, f"chắn liên tục {q.giay_da_chan:.0f}s mà vẫn không đổi"


def test_ngat_giua_chung_lam_dong_ho_ve_0():
    """Chắn 9s, thông 1 tick, rồi chắn 9s nữa — tổng 18s nhưng không bao giờ đổi."""
    b = _bo()
    for t in range(0, 10):
        b.xet(float(t), C_HIEN, C_DOI, _thong({C_HIEN}), _co_may())
    b.xet(10.0, C_HIEN, C_DOI, _thong(set()), _co_may())
    q = None
    for t in range(11, 20):
        q = b.xet(float(t), C_HIEN, C_DOI, _thong({C_HIEN}), _co_may())
    assert not q.nen_doi, "chuỗi thứ hai mới 8s mà đã đổi"


# ---------------------------------------------------------------------------
# Hàng rào 2 — đầu đối diện phải thông
# ---------------------------------------------------------------------------
def test_ca_hai_dau_bi_chan_thi_khong_doi():
    b = _bo()
    q = None
    for t in range(0, 15):
        q = b.xet(float(t), C_HIEN, C_DOI, _thong({C_HIEN, C_DOI}), _co_may())
    assert not q.nen_doi
    assert "cũng bị chắn" in q.ly_do


# ---------------------------------------------------------------------------
# Hàng rào 3 — nguội sau khi đổi
# ---------------------------------------------------------------------------
def test_vua_doi_xong_khong_dao_lai_ngay():
    b = _bo(giay_nguoi=120.0)
    for t in range(0, 12):
        q = b.xet(float(t), C_HIEN, C_DOI, _thong({C_HIEN}), _co_may())
    assert q.nen_doi
    b.da_doi(11.0)

    # Giờ đầu MỚI lại bị chắn, đủ 10s. Nhưng còn nguội -> không đảo lại.
    q = None
    for t in range(12, 30):
        q = b.xet(float(t), C_DOI, C_HIEN, _thong({C_DOI}), _co_may())
    assert not q.nen_doi and "nguội" in q.ly_do

    # Qua thời gian nguội thì mới cho đổi.
    q = None
    for t in range(140, 155):
        q = b.xet(float(t), C_DOI, C_HIEN, _thong({C_DOI}), _co_may())
    assert q.nen_doi, q.ly_do


def test_xet_khong_co_tac_dung_phu():
    """Gọi `xet()` nhiều lần KHÔNG được tự coi như đã đổi.

    `VATC_STATUS` cũng gọi `xet()` để báo cáo; nếu nó đặt mốc nguội thì một
    lệnh chỉ-đọc sẽ làm hỏng trạng thái.
    """
    b = _bo()
    for t in range(0, 15):
        b.xet(float(t), C_HIEN, C_DOI, _thong({C_HIEN}), _co_may())
    assert b.t_doi_gan_nhat_s is None, "`xet()` đã tự đặt mốc đổi"


# ---------------------------------------------------------------------------
# Phạm vi — CT4 chỉ nói về thời tiết
# ---------------------------------------------------------------------------
def test_chan_nhung_khong_co_may_thi_khong_phai_viec_cua_CT4():
    """Vùng cấm vừa bật làm chắn trục — đó là việc của lớp tránh vùng cấm."""
    b = _bo()
    q = None
    for t in range(0, 15):
        q = b.xet(float(t), C_HIEN, C_DOI, _thong({C_HIEN}), _co_may(False))
    assert not q.nen_doi and "không có ổ mây" in q.ly_do


def test_moi_lan_tu_choi_deu_co_ly_do_doc_duoc():
    b = _bo()
    for cfg_chan, may in (({}, True), ({C_HIEN}, False), ({C_HIEN, C_DOI}, True)):
        q = b.xet(0.0, C_HIEN, C_DOI, _thong(set(cfg_chan)), _co_may(may))
        assert not q.nen_doi
        assert q.ly_do.strip(), "từ chối mà không ghi lý do"


def test_dat_lai_xoa_sach_dong_ho():
    b = _bo()
    for t in range(0, 8):
        b.xet(float(t), C_HIEN, C_DOI, _thong({C_HIEN}), _co_may())
    assert b.giay_da_chan(C_HIEN) > 0
    b.dat_lai()
    assert b.giay_da_chan(C_HIEN) == 0.0 and b.t_doi_gan_nhat_s is None


def test_nguong_lay_tu_hang_so_chu_khong_go_tay():
    assert GIAY_CHAN_TOI_THIEU == 10.0, "đề bài Milestone 2 chốt 10 giây"
