"""Kiểm kênh đẩy nhật ký huấn lệnh lên giao diện (`ClearanceLogger.dat_bo_phat`).

    python -m pytest tests/test_webfts_atc_log_day.py -q

Ba tính chất phải giữ, và cả ba đều là bài học đã trả giá ở chỗ khác:
 1. Bản ghi KHÔNG nhãn thì không đẩy — nếu không, 8 lệnh/giây sẽ ngập màn hình
    và nghẽn kênh ECHO dùng chung.
 2. Van tốc độ chỉ chặn việc HIỂN THỊ, không được làm mất bản ghi trong tệp.
 3. Bộ phát hỏng KHÔNG được làm sập mô phỏng — lời hứa của `clearance_logger`.
"""
from __future__ import annotations

import os
import sys

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_FTS = os.path.join(_REPO, "FTS Server")
if _FTS not in sys.path:
    sys.path.insert(0, _FTS)

from bluesky.plugins.webfts_atc.clearance_logger import ClearanceLogger  # noqa: E402


def _ghi(lg, t, nhan="", callsign="VJC001"):
    return lg.ghi(t_sim=t, callsign=callsign, lenh="SPD", tham_so="250",
                  che_do="RULE_ONLY", da_phat=True, nhan=nhan)


def test_chi_day_ban_ghi_co_nhan():
    lg = ClearanceLogger()
    thu = []
    lg.dat_bo_phat(thu.append)
    _ghi(lg, 1.0)                      # không nhãn
    _ghi(lg, 1.0, "ORBIT")
    _ghi(lg, 1.0, "CB_AVOID")
    assert [b["nhan"] for b in thu] == ["ORBIT", "CB_AVOID"]


def test_nhan_duoc_viet_hoa():
    lg = ClearanceLogger()
    thu = []
    lg.dat_bo_phat(thu.append)
    _ghi(lg, 1.0, "cb_avoid")
    assert thu[0]["nhan"] == "CB_AVOID"


def test_van_toc_do_chan_hien_thi_nhung_khong_mat_ban_ghi():
    """Phần vượt hạn mức không được hiển thị, nhưng PHẢI còn trong nhật ký."""
    lg = ClearanceLogger()
    thu = []
    lg.dat_bo_phat(thu.append, moi_giay_toi_da=3)
    for i in range(10):
        _ghi(lg, 5.0, "HOLD")          # cùng một giây sim
    assert len(thu) == 3, f"đẩy {len(thu)} bản ghi, chờ 3"
    assert lg.so_phat_bo_qua == 7
    assert lg.so_luong() == 10, "van tốc độ đã làm MẤT bản ghi trong nhật ký"


def test_sang_giay_moi_thi_mo_lai_van():
    lg = ClearanceLogger()
    thu = []
    lg.dat_bo_phat(thu.append, moi_giay_toi_da=2)
    for _ in range(5):
        _ghi(lg, 5.0, "HOLD")
    for _ in range(5):
        _ghi(lg, 6.0, "HOLD")
    assert len(thu) == 4, "mỗi giây sim phải được 2 bản ghi"


def test_bo_phat_hong_khong_lam_sap_mo_phong():
    lg = ClearanceLogger()

    def _no(_):
        raise RuntimeError("giao diện rụng")

    lg.dat_bo_phat(_no)
    bg = _ghi(lg, 1.0, "ORBIT")        # không được ném
    assert bg.nhan == "ORBIT"
    assert lg.so_loi_phat == 1
    _ghi(lg, 2.0, "ORBIT")
    assert lg.so_loi_phat == 2, "phải đếm đủ số lần hỏng"
    assert lg.so_luong() == 2, "bộ phát hỏng mà nhật ký cũng mất bản ghi"


def test_khong_dang_ky_bo_phat_thi_van_ghi_binh_thuong():
    """Hành vi cũ không đổi khi chưa ai gọi `dat_bo_phat`."""
    lg = ClearanceLogger()
    _ghi(lg, 1.0, "ORBIT")
    assert lg.so_luong() == 1 and lg.so_loi_phat == 0


def test_reset_dat_lai_van_nhung_giu_bo_phat():
    """Sau RESET thời gian sim về 0 nên cửa sổ đếm cũ vô nghĩa; giao diện vẫn nghe."""
    lg = ClearanceLogger()
    thu = []
    lg.dat_bo_phat(thu.append, moi_giay_toi_da=2)
    for _ in range(5):
        _ghi(lg, 5.0, "HOLD")
    assert len(thu) == 2
    lg.xoa_sach()
    for _ in range(5):
        _ghi(lg, 5.0, "HOLD")          # lại giây 5, nhưng là lần chạy mới
    assert len(thu) == 4, "sau RESET van phải mở lại"


def test_ban_ghi_day_di_co_du_truong_de_hien_thi():
    lg = ClearanceLogger()
    thu = []
    lg.dat_bo_phat(thu.append)
    lg.ghi(t_sim=12.5, callsign="VN123", lenh="HDG", tham_so="270",
           che_do="RULE_ONLY", da_phat=True, nhan="FUA_AVOID",
           ly_do="VVD32 ACTIVE — vòng tránh phía nam")
    d = thu[0]
    for k in ("t_sim", "callsign", "lenh", "tham_so", "nhan", "da_phat", "ly_do"):
        assert k in d, f"thiếu trường {k}"
    assert d["callsign"] == "VN123" and d["da_phat"] is True


def test_ly_do_qua_dai_bi_cat_truoc_khi_day():
    """ECHO là kênh văn bản dùng chung, dòng quá dài có thể bị cắt giữa chừng."""
    lg = ClearanceLogger()
    thu = []
    lg.dat_bo_phat(thu.append)
    lg.ghi(t_sim=1.0, callsign="VN1", lenh="HDG", che_do="RULE_ONLY",
           da_phat=True, nhan="ORBIT", ly_do="x" * 500)
    # Bản ghi đẩy đi giữ nguyên; việc cắt nằm ở `entry._day_len_giao_dien`.
    # Ở đây chỉ chốt rằng nhật ký KHÔNG tự cắt — tệp JSONL là bản gốc đầy đủ.
    assert len(lg.ban_ghi[-1].ly_do) == 500


def test_tu_choi_lenh_cung_duoc_day_neu_co_nhan():
    """"Vì sao KHÔNG làm gì" cũng là quyết định cần giải trình."""
    lg = ClearanceLogger()
    thu = []
    lg.dat_bo_phat(thu.append)
    lg.ghi(t_sim=1.0, callsign="VN1", lenh="HDG", che_do="RULE_ONLY",
           da_phat=False, nhan="CB_AVOID", ly_do="không còn đường lọt an toàn")
    assert len(thu) == 1 and thu[0]["da_phat"] is False
