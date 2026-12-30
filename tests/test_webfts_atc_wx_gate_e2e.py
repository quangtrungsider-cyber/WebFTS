"""Test 3 — vị trí B: ổ mây trùm khu chờ cửa vào (TEGAR).

    python -m pytest tests/test_webfts_atc_wx_gate_e2e.py -q

Đây là bài nghiệm thu ĐẦU–CUỐI trên engine thật, khác với
`test_webfts_atc_weather_gate.py` vốn chỉ kiểm lớp quyết định bằng dữ liệu giả.
Nó chứng minh dây đã nối: ổ mây thả qua lệnh `VATC_CB_ADD` trong kịch bản →
`delay_tiers` hỏi `cua_may` → đổi cửa vào hoặc giữ chờ.

Kịch bản `VVLT-WX-GATE-B.scn` = `VVLT-ORBIT-SEQ` + một dòng `VATC_CB_ADD` thả
ổ mây lên TEGAR ở phút thứ 8. Toạ độ TEGAR đọc từ `lt_tsn_v41_waypoints.json`,
không gõ tay.

VÌ SAO THẢ Ở PHÚT 8 chứ không phải giây 0: đoàn tàu bay rải 75 s/chuyến nên
tới ~phút 8 mới có chuyến thực sự nhắm vào khu chờ. Thả từ giây 0 thì cửa vào
đã bị phủ TRƯỚC khi ai hỏi tới, và bài kiểm không phân biệt được "đổi cửa vì
mây" với "chưa bao giờ chọn cửa đó".
"""
from __future__ import annotations

import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from test_webfts_atc_control import _chay  # noqa: E402

SCN = "Kich_ban_TSN-LT_NEW/VVLT-WX-GATE-B"
_REPO = os.path.dirname(_HERE)
_TEP_SCN = os.path.join(_REPO, "FTS Server", "scenario",
                        "Kich_ban_TSN-LT_NEW", "VVLT-WX-GATE-B.scn")

can_kich_ban = pytest.mark.skipif(
    not os.path.exists(_TEP_SCN),
    reason=f"Chưa sinh {os.path.basename(_TEP_SCN)}",
)


@pytest.fixture(scope="module")
def vet(tmp_path_factory) -> dict:
    tmp = str(tmp_path_factory.mktemp("wx_gate_b"))
    return _chay(tmp, "gate_b", dtmult="20", scn=SCN, t_end=5400.0)


@can_kich_ban
def test_mo_phong_chay_tron_ven(vet):
    assert not vet.get("loi"), vet.get("loi")
    assert vet["enabled"] and vet["che_do"] == "RULE_ONLY"
    assert vet["mau"], "không có vết nào"


@can_kich_ban
def test_o_may_duoc_tao_tu_kich_ban(vet):
    """Lệnh `VATC_CB_ADD` trong `.scn` phải thực sự tạo được ổ mây."""
    bg = vet["ban_ghi"]
    # Dấu hiệu gián tiếp: phải có quyết định thời tiết nào đó sau phút 8.
    wx = [b for b in bg if (b.get("nhan") or "") == "WX_AVOID"
          or b.get("lenh") in ("GATE_REROUTE", "WX_HOLD")]
    assert wx, (
        "Không có quyết định thời tiết nào — ổ mây có thể chưa được tạo. "
        "Kiểm dòng VATC_CB_ADD trong kịch bản và thứ tự so với VATC_ON."
    )


@can_kich_ban
def test_co_doi_cua_hoac_giu_cho_vi_may(vet):
    """CT2 hoặc CT3 phải kích hoạt — ổ mây phủ đúng khu chờ đang dùng."""
    bg = vet["ban_ghi"]
    doi = [b for b in bg if b.get("lenh") == "GATE_REROUTE"]
    giu = [b for b in bg if b.get("lenh") == "WX_HOLD"]
    assert doi or giu, (
        "Mây phủ TEGAR mà không có GATE_REROUTE lẫn WX_HOLD nào. "
        "Có thể không chuyến nào nhắm vào TEGAR trong lượt này — "
        "kiểm lại thời điểm thả mây."
    )


@can_kich_ban
def test_moi_quyet_dinh_thoi_tiet_deu_co_ly_do_mang_tu_khoa_WX(vet):
    """Bên tiêu thụ có thể bỏ nhãn; lý do phải giữ dấu vết cho ATWI."""
    for b in vet["ban_ghi"]:
        if b.get("lenh") in ("GATE_REROUTE", "WX_HOLD"):
            ly = (b.get("ly_do") or "").upper()
            assert "WX" in ly, f"thiếu từ khoá WX: {b.get('ly_do')!r}"
            assert "MILES" not in ly, (
                "chữ MILES làm regex MIL đếm nhầm MILITARY_COORD"
            )


@can_kich_ban
def test_doi_cua_mang_canh_bao_suy_dien(vet):
    """Bảng thay thế viết cho ca quân sự — mọi lần đổi phải nói rõ."""
    doi = [b for b in vet["ban_ghi"] if b.get("lenh") == "GATE_REROUTE"
           and b.get("tham_so")]
    if not doi:
        pytest.skip("lượt này không có GATE_REROUTE (đã giữ chờ thay vì đổi)")
    assert any("SUY DIỄN" in (b.get("ly_do") or "") for b in doi), (
        "Không lần đổi cửa nào nêu rõ đây là suy diễn từ bảng FUA"
    )


@can_kich_ban
def test_khong_tau_bay_nao_xuyen_loi_o_may(vet):
    """Chỉ tiêu an toàn: không vết nào đi vào trong bán kính lõi.

    Lõi 6 NM — KHÔNG tính biên đệm, vì biên đệm là dư địa điều hành, tàu bay
    chạm vào đó không phải vi phạm.
    """
    import json
    import math

    with open(_TEP_SCN, encoding="utf-8") as f:
        dong = [d for d in f if "VATC_CB_ADD" in d]
    assert dong, "không tìm thấy dòng VATC_CB_ADD trong kịch bản"
    pt = dong[0].split(">", 1)[1].split()[1].split(",")
    lat0, lon0, r = float(pt[1]), float(pt[2]), float(pt[3])

    xuyen = []
    for cs, p in vet["mau"].items():
        for t, la, lo, alt, *_ in p:
            if t < 480.0 or alt < 400.0:
                continue
            d = math.hypot((la - lat0) * 60.0,
                           (lo - lon0) * 60.0 * math.cos(math.radians(la)))
            if d < r:
                xuyen.append((cs, round(t), round(d, 2)))
                break
    assert not xuyen, f"{len(xuyen)} chuyến xuyên lõi ổ mây: {xuyen[:4]}"
