"""Kiểm thử ngưỡng phân cách và hình học CPA của module huấn luyện.

Tách khỏi `tests/test_training.py` (đã 727 dòng) để giữ trần 500 dòng mỗi tệp.
Phần dữ liệu — bộ nạp bài tập, hai bài tập đi kèm, route danh mục — nằm ở
`tests/test_training_scenarios.py`: tệp này kiểm **phép tính**, tệp kia kiểm
**dữ liệu**.

Hai nhóm, theo đúng hai chỗ có thể sai lặng lẽ:

1. **Ngưỡng phân cách** — phải ĐỌC từ cfg của engine, không được gõ cứng, và
   phải mang theo lai lịch cùng cờ `can_xac_nhan`.
2. **Hình học CPA** — nhất là **dấu của `tcpa`**. Đây là lỗi đã thật sự xảy ra
   khi chuyển thể `StateBased.detect`: chú thích của engine nói `du` là
   "own trừ intruder" nhưng phép broadcast `(1,n) - (n,1)` hoán vị chỉ số nên
   thực chất là "intruder trừ own". Chép theo chú thích thì cảnh báo vẫn hiện,
   chỉ là hiện cho cặp tàu bay **đang rời xa nhau**. Bài
   `test_tcpa_duong_khi_lai_gan` và `test_tcpa_am_khi_roi_xa` đóng đinh đúng chỗ
   đó.
"""

from __future__ import annotations

import pytest

from WebATM.training import conflict, separation
from WebATM.training.conflict import ConflictTrack

# ---------------------------------------------------------------------------
# 1. Ngưỡng phân cách
# ---------------------------------------------------------------------------

_CFG_DU = """
# chú thích phải được bỏ qua
asas_dtlookahead = 300.0
asas_dt = 1.0
asas_pzr = 5.0
asas_pzh = 1000.0
performance_model = 'bada'
"""


def test_doc_du_ba_nguong_tu_cfg(tmp_path):
    path = tmp_path / "settings.cfg"
    path.write_text(_CFG_DU, encoding="utf-8")
    std = separation.load_separation_standard(path, tmp_path / "khong-co.cfg")
    assert (std.rpz_nm, std.hpz_ft, std.lookahead_s) == (5.0, 1000.0, 300.0)
    assert str(path) in std.source


def test_khop_voi_cfg_that_cua_du_an():
    """Ngưỡng mặc định phải đến từ chính cfg mà engine của dự án đang dùng."""
    std = separation.load_separation_standard()
    assert "settings.cfg" in std.source
    assert (std.rpz_nm, std.hpz_ft, std.lookahead_s) == (5.0, 1000.0, 300.0)
    # Chưa phải phân cách công bố của vùng trời đang tập — phải nói ra.
    assert std.can_xac_nhan is True


def test_bu_khoa_thieu_tu_cfg_goc(tmp_path):
    primary = tmp_path / "settings.cfg"
    primary.write_text("asas_pzr = 3.0\n", encoding="utf-8")
    fallback = tmp_path / "default.cfg"
    fallback.write_text("asas_pzh = 1000.0\nasas_dtlookahead = 300.0\n", encoding="utf-8")
    std = separation.load_separation_standard(primary, fallback)
    assert std.rpz_nm == 3.0
    assert std.hpz_ft == 1000.0
    assert str(primary) in std.source and str(fallback) in std.source


def test_khong_doc_duoc_tep_nao_thi_noi_that(tmp_path):
    std = separation.load_separation_standard(tmp_path / "a.cfg", tmp_path / "b.cfg")
    assert std.rpz_nm == 5.0
    assert "không đọc được" in std.source
    assert std.can_xac_nhan is True


def test_ghi_de_khong_nguon_van_la_chua_xac_nhan():
    base = separation.SeparationStandard(5.0, 1000.0, 300.0, "x", "y", can_xac_nhan=False)
    with_source = separation.override(base, rpz_nm=3.0, source="MANOP mục 4.2")
    assert with_source.rpz_nm == 3.0
    assert "MANOP" in with_source.source
    assert with_source.can_xac_nhan is True

    without = separation.override(base, rpz_nm=3.0)
    assert "KHÔNG nêu nguồn" in without.source
    assert without.can_xac_nhan is True


def test_ghi_de_rong_tra_lai_chinh_no():
    base = separation.SeparationStandard(5.0, 1000.0, 300.0, "x", "y")
    assert separation.override(base) is base


# ---------------------------------------------------------------------------
# 2. Hình học CPA
# ---------------------------------------------------------------------------

#: Ngưỡng THẬT của dự án (5 NM / 1000 ft / 300 s).
STD = separation.SeparationStandard(
    rpz_nm=5.0, hpz_ft=1000.0, lookahead_s=300.0, source="test", note="test"
)
#: Cùng vùng bảo vệ nhưng tầm nhìn trước rất xa.
#:
#: Dùng cho các bài kiểm HÌNH HỌC thuần, để mỗi bài chỉ kiểm đúng một thứ. Với
#: tầm nhìn 300 s thật, một cặp đối đầu cách 59 NM khép lại 600 kt cho
#: `tin_conf = 324 s` — bị loại vì ngoài tầm nhìn, chứ không phải vì hình học
#: sai. Trộn hai thứ đó vào một bài thì khi bài đỏ không biết nó đỏ vì đâu.
STD_WIDE = separation.SeparationStandard(
    rpz_nm=5.0, hpz_ft=1000.0, lookahead_s=3600.0, source="test", note="test"
)


def _at(callsign: str, lat: float, lon: float, alt=10000.0, spd=300.0, trk=0.0, vs=0.0):
    return ConflictTrack(callsign, lat, lon, alt, spd, trk, vs)


def test_phuong_vi_va_cu_ly_khop_cong_thuc_engine():
    """Một độ vĩ tuyến ≈ 60 hải lý, phương vị chính bắc."""
    qdr, dist = conflict.kwik_qdr_dist(10.0, 106.0, 11.0, 106.0)
    assert qdr == pytest.approx(0.0, abs=0.01)
    assert dist == pytest.approx(60.0, rel=0.01)


def test_tcpa_duong_khi_lai_gan():
    """Hai tàu bay đối đầu: `tcpa` phải DƯƠNG (CPA còn ở phía trước).

    Đây là bài chặn đúng lỗi dấu đã xảy ra khi chuyển thể từ engine.
    """
    # A ở phía tây bay sang đông; B ở phía đông bay sang tây, cùng vĩ tuyến.
    a = _at("AAA", 10.0, 106.0, trk=90.0, spd=300.0)
    b = _at("BBB", 10.0, 107.0, trk=270.0, spd=300.0)
    pairs = conflict.detect([a, b], STD_WIDE)
    assert len(pairs) == 1
    pair = pairs[0]
    assert pair.tcpa_s > 0
    # ~59 NM cách nhau, khép lại 600 kt → ~354 s. Hai tàu cùng vĩ tuyến nên
    # khoảng cách tại CPA xấp xỉ 0.
    assert pair.tcpa_s == pytest.approx(354.0, rel=0.05)
    assert pair.dcpa_nm == pytest.approx(0.0, abs=0.05)


def test_tcpa_am_khi_roi_xa():
    """Hai tàu bay quay lưng nhau: `tcpa` âm, và không còn là xung đột."""
    a = _at("AAA", 10.0, 106.0, trk=270.0, spd=300.0)
    b = _at("BBB", 10.0, 107.0, trk=90.0, spd=300.0)
    assert conflict.detect([a, b], STD_WIDE) == []


def test_cap_dang_vi_pham_duoc_danh_dau():
    """Cách nhau 2 NM và 0 ft là MẤT phân cách, không phải dự báo."""
    a = _at("AAA", 10.0, 106.0, trk=90.0, spd=300.0)
    b = _at("BBB", 10.0, 106.0338, trk=270.0, spd=300.0)  # ~2 NM về phía đông
    pairs = conflict.detect([a, b], STD)
    assert len(pairs) == 1
    assert pairs[0].is_violation is True
    assert pairs[0].distance_nm == pytest.approx(2.0, rel=0.05)


def test_tach_du_theo_chieu_dung_thi_khong_bao():
    """Đối đầu nhưng cách nhau 2000 ft: không phải xung đột."""
    a = _at("AAA", 10.0, 106.0, alt=10000.0, trk=90.0)
    b = _at("BBB", 10.0, 107.0, alt=12000.0, trk=270.0)
    assert conflict.detect([a, b], STD_WIDE) == []


def test_dung_1000_ft_khong_phai_xung_dot():
    """Biên: `|dalt| < HPZ` là chặt, nên đúng 1000 ft thì KHÔNG báo."""
    a = _at("AAA", 10.0, 106.0, alt=10000.0, trk=90.0)
    b = _at("BBB", 10.0, 107.0, alt=11000.0, trk=270.0)
    assert conflict.detect([a, b], STD_WIDE) == []


def test_dang_leo_cat_mat_phan_cach_thi_bao():
    """Cách 2000 ft nhưng một tàu đang leo 2000 ft/phút → sẽ cắt vào vùng.

    Hai tàu đặt cách nhau ~10 NM để cửa sổ ĐỨNG (t = 30…90 s, lúc chênh cao
    tụt xuống dưới 1000 ft) trùng với cửa sổ NGANG (t = 30…90 s, lúc cự ly tụt
    xuống dưới 5 NM). Tách xa hơn thì hai cửa sổ lệch nhau và engine — đúng
    theo thiết kế — coi là KHÔNG xung đột: lúc đồng mực thì còn cách 50 NM.
    """
    a = _at("AAA", 10.0, 106.0, alt=10000.0, trk=90.0, vs=2000.0)
    b = _at("BBB", 10.0, 106.169, alt=12000.0, trk=270.0, vs=0.0)
    pairs = conflict.detect([a, b], STD_WIDE)
    assert len(pairs) == 1
    assert pairs[0].vertical_sep_ft == pytest.approx(2000.0, abs=1)


def test_dang_leo_nhung_con_qua_xa_thi_khong_bao():
    """Cùng chênh cao và cùng tốc độ leo như bài trên, chỉ khác là cách 59 NM.

    Lúc hai tàu đồng mực thì chúng còn cách nhau ~50 NM, nên đây KHÔNG phải
    xung đột. Giữ bài này ngay cạnh bài trên để ranh giới nằm rõ trong bộ test
    chứ không nằm trong trí nhớ ai đó.
    """
    a = _at("AAA", 10.0, 106.0, alt=10000.0, trk=90.0, vs=2000.0)
    b = _at("BBB", 10.0, 107.0, alt=12000.0, trk=270.0, vs=0.0)
    assert conflict.detect([a, b], STD_WIDE) == []


def test_ngoai_tam_nhin_truoc_thi_khong_bao():
    """Đối đầu nhưng còn hơn 300 s nữa mới chạm vùng → chưa báo."""
    # ~300 NM cách nhau, khép 600 kt → tcpa ≈ 1800 s, ngoài tầm 300 s.
    a = _at("AAA", 10.0, 101.0, trk=90.0, spd=300.0)
    b = _at("BBB", 10.0, 106.0, trk=270.0, spd=300.0)
    assert conflict.detect([a, b], STD) == []


def test_bay_song_song_cung_toc_do_khong_chia_cho_khong():
    """Vận tốc tương đối ≈ 0: phải trả về gọn gàng, không `ZeroDivisionError`.

    Hai tàu bay song song cách nhau 10 NM, cùng vệt bay, cùng tốc độ — cự ly
    không bao giờ đổi, nên không phải xung đột. Engine chặn bằng
    `max(|dv²|, 1e-6)`; bản port giữ nguyên cách chặn đó.
    """
    a = _at("AAA", 10.0, 106.0, trk=90.0, spd=300.0)
    b = _at("BBB", 10.1667, 106.0, trk=90.0, spd=300.0)
    assert conflict.detect([a, b], STD_WIDE) == []


def test_bay_song_song_qua_gan_van_la_mat_phan_cach():
    """Cùng vệt bay cùng tốc độ nhưng chỉ cách 1,2 NM: đang MẤT phân cách.

    Không có `tcpa` nào có nghĩa ở đây (cự ly đứng yên), nhưng phân cách thì
    đang bị vi phạm NGAY — và đó mới là thứ phải hiện lên màn hình.
    """
    a = _at("AAA", 10.0, 106.0, trk=90.0, spd=300.0)
    b = _at("BBB", 10.02, 106.0, trk=90.0, spd=300.0)
    pairs = conflict.detect([a, b], STD_WIDE)
    assert len(pairs) == 1
    assert pairs[0].is_violation is True
    assert pairs[0].distance_nm == pytest.approx(1.2, rel=0.05)


def test_sap_xep_vi_pham_truoc_du_bao():
    """Cặp đang mất phân cách phải đứng trước cặp mới chỉ là dự báo."""
    # Cặp 1: đang mất phân cách.
    a = _at("AAA", 10.0, 106.0, trk=90.0)
    b = _at("BBB", 10.0, 106.0338, trk=270.0)
    # Cặp 2: dự báo, cách xa hơn.
    c = _at("CCC", 12.0, 106.0, trk=90.0)
    d = _at("DDD", 12.0, 106.7, trk=270.0)
    pairs = conflict.detect([c, d, a, b], STD)
    assert len(pairs) == 2
    assert pairs[0].is_violation is True
    assert pairs[1].is_violation is False


def test_bo_qua_tau_bay_thieu_truong():
    """Thiếu vệt bay thì bỏ qua, KHÔNG thay bằng 0 (sẽ sinh cảnh báo bịa)."""
    tracks = conflict.tracks_from_aircraft(
        [
            {"callsign": "A", "lat": 10.0, "lon": 106.0, "altitude_ft": 1e4,
             "speed_kt": 300.0, "track_deg": 90.0},
            {"callsign": "B", "lat": 10.0, "lon": 106.5, "altitude_ft": 1e4,
             "speed_kt": 300.0, "track_deg": None},
        ]
    )
    assert [t.callsign for t in tracks] == ["A"]


def test_vs_thieu_thi_coi_nhu_bay_bang():
    tracks = conflict.tracks_from_aircraft(
        [{"callsign": "A", "lat": 10.0, "lon": 106.0, "altitude_ft": 1e4,
          "speed_kt": 300.0, "track_deg": 90.0, "vertical_speed_fpm": None}]
    )
    assert tracks[0].vertical_speed_fpm == 0.0


def test_mot_tau_bay_khong_co_cap_nao():
    assert conflict.detect([_at("AAA", 10.0, 106.0)], STD) == []
