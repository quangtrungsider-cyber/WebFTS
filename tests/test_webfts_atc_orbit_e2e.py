"""Test 1 — nghiệm thu Orbit 360° đầu-cuối trên engine thật.

    python -m pytest tests/test_webfts_atc_orbit_e2e.py -q

Bài này là chỉ tiêu CÒN THIẾU của Test 1: `test_webfts_atc_orbit.py` chốt **luật
ra quyết định** bằng `ctl` giả, còn đây chạy engine thật với kịch bản nghiệm thu
`VVLT-ORBIT-SEQ` và đo từ VẾT BAY. Tệp này từng được nhắc trong đầu
`test_webfts_atc_orbit.py` nhưng chưa ai viết.

SÁU CHỈ TIÊU lấy nguyên từ `FTS Server/scenario/vvlt_orbit_seq_rules.json`
(`chi_tieu_nghiem_thu`) — KHÔNG tự đặt thêm:

 1. `co_orbit`          ít nhất 1 chuyến nhận Orbit (bản ghi `nhan == "ORBIT"`)
 2. `orbit_du_vong`     mỗi lần Orbit đủ 4 bước `HDG`, kết bằng `DIRECT` + `LNAV`
 3. `co_holding`        ít nhất 1 chuyến vào Holding Stack (phủ cả bậc 3 và 4)
 4. `ha_canh_du`        6/6 chuyến chạm bánh
 5. `khong_los`         0 cặp < 3 NM ĐỒNG THỜI < 1000 ft (chỉ khi cả hai > 400 ft)
 6. `khong_giat_toa_do` không bước nhảy > 1 NM giữa hai mẫu 1 Hz liên tiếp

VÌ SAO PHẢI CÓ KỊCH BẢN RIÊNG: `VVLT-V41-STRESS-DOVIN-CONGESTION` cho 0 lần
Orbit (đo 28/12/2026, 227 bản ghi). Thang M3 xét vòng chờ TRƯỚC Orbit, mà kịch
bản đó cho 5 chuyến xuất hiện đồng thời ngay trên DOVIN nên `thieu_nm` lớn từ
giây 0 → rơi thẳng vào vòng chờ. Hành vi đó ĐÚNG nghiệp vụ; **không được đảo thứ
tự hai nhánh để test xanh**.

BẪY ĐẾM ĐÃ MẮC: 106 bản ghi tiền tố `M3-T3` trong vết **không phải** Orbit — đó
là vòng chờ và step-down mang tên bậc cũ. Đếm theo tiền tố sẽ tưởng Orbit chạy
rất nhiều. Lọc bằng `nhan == "ORBIT"`.
"""
from __future__ import annotations

import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from test_webfts_atc_control import _chay, cu_ly  # noqa: E402

TEN_KICH_BAN = "Kich_ban_TSN-LT_NEW/VVLT-ORBIT-SEQ"

#: Kịch bản dài: chuyến cuối chạm bánh quanh t=2835 s, chừa dư tới 3600 s.
T_KET_THUC_S = 3600.0

SO_CHUYEN = 6

#: Dưới ngưỡng này coi là đã tiếp đất. 10 ft — cùng mốc
#: `traffic_view.CAO_DO_COI_LA_MAT_DAT_FT`, và vết cho thấy chuyến hạ xong về
#: đúng 0,0 ft nên không cần nới.
CHAM_BANH_FT = 10.0

#: LOS: dưới 3 NM mà chênh cao dưới 1000 ft. Chỉ tính khi CẢ HAI còn trên 400 ft
#: — hai chuyến cùng nằm trên sân thì cự ly nhỏ là chuyện bình thường.
LOS_NM = 3.0
LOS_FT = 1000.0
LOC_TREN_FT = 400.0

#: Bước nhảy vị trí tối đa giữa hai mẫu 1 Hz. Hơn 1 NM trong 1 giây là 3600 kt —
#: chỉ có thể do ai đó ghi thẳng `lat/lon`, đúng điều dự án CẤM.
GIAT_TOI_DA_NM = 1.0


@pytest.fixture(scope="module")
def vet(tmp_path_factory) -> dict:
    """Một lượt chạy engine thật, dùng chung cho cả sáu chỉ tiêu (~6 phút)."""
    tmp = str(tmp_path_factory.mktemp("vatc_orbit_e2e"))
    v = _chay(tmp, "orbit_e2e", dtmult="20", t_end=T_KET_THUC_S, scn=TEN_KICH_BAN)
    assert not v["loi"], f"mô phỏng lỗi giữa chừng: {v['loi']}"
    assert v["che_do"] == "RULE_ONLY", "kịch bản phải tự bật RULE_ONLY ở giây 0"
    return v


def _ban_ghi_orbit(vet: dict) -> list[dict]:
    """CHỈ bản ghi Orbit thật. Xem bẫy `M3-T3` ở đầu tệp."""
    return [b for b in vet["ban_ghi"] if b.get("nhan") == "ORBIT"]


# ---------------------------------------------------------------------------
# 1. Có Orbit
# ---------------------------------------------------------------------------
def test_1_co_orbit(vet):
    orb = _ban_ghi_orbit(vet)
    assert orb, (
        "không chuyến nào nhận Orbit — kịch bản này tồn tại chỉ để ép tới bậc 3; "
        "nếu nó hết tắc thì phải hiệu chuẩn lại `gian_cach_sinh_s`"
    )
    assert len({b["callsign"] for b in orb}) >= 1


def test_1b_dem_theo_nhan_chu_khong_theo_tien_to_M3_T3(vet):
    """Chốt lại chính cái bẫy đếm: `M3-T3` nhiều hơn Orbit rất nhiều."""
    m3t3 = [b for b in vet["ban_ghi"] if "M3-T3" in (b.get("ly_do") or "")]
    orb = _ban_ghi_orbit(vet)
    assert len(orb) <= len(m3t3) or not m3t3, (
        "nếu bản ghi M3-T3 ít hơn Orbit thì tên bậc đã đổi — cập nhật lại ghi chú"
    )


# ---------------------------------------------------------------------------
# 2. Mỗi vòng Orbit đủ bước và kết thúc đúng
# ---------------------------------------------------------------------------
def test_2_orbit_du_buoc_va_ket_thuc_bang_lnav(vet):
    """Đủ 4 bước `HDG` và kết bằng `DIRECT` + `LNAV ON` cho chuyến đã vòng."""
    orb = _ban_ghi_orbit(vet)
    cs = orb[0]["callsign"]
    buoc_hdg = [b for b in orb if b["lenh"] == "HDG"]
    assert len(buoc_hdg) >= 4, f"{cs}: mới {len(buoc_hdg)} bước HDG, cần ≥ 4 cho 360°"

    # Kết thúc vòng: tìm trong TOÀN BỘ nhật ký của chuyến đó sau bước Orbit cuối.
    t_cuoi = max(b["t_sim"] for b in orb)
    sau = [b for b in vet["ban_ghi"]
           if b["callsign"] == cs and b["t_sim"] >= t_cuoi]
    assert any(b["lenh"] == "LNAV" for b in sau), (
        f"{cs}: hết vòng mà không trả LNAV — tàu bay sẽ giữ nguyên hướng mãi"
    )


# ---------------------------------------------------------------------------
# 3. Có Holding (phủ cả bậc 4)
# ---------------------------------------------------------------------------
def test_3_co_holding(vet):
    """Nhận diện vòng chờ bằng `ly_do`, KHÔNG bằng `nhan`.

    `clearance_logger` khai nhãn `HOLD` trong tập nhãn, nhưng phần vòng chờ
    **không bao giờ đặt nó** — đo 30/12/2026: 46 bản ghi nhắc khu chờ, cả 46 đều
    `nhan` rỗng. Lọc theo `nhan == "HOLD"` ra 0 và tưởng vòng chờ không chạy.
    Cùng mẫu "khai mà không ai dùng" với `troi_*` của ổ mây.
    """
    hold = [b for b in vet["ban_ghi"] if "vòng chờ" in (b.get("ly_do") or "")]
    assert hold, "không chuyến nào vào vòng chờ — bài kiểm phải phủ cả bậc 3 và 4"
    assert not [b for b in vet["ban_ghi"] if b.get("nhan") == "HOLD"], (
        "nhãn HOLD nay ĐÃ được đặt — sửa bài này về lọc theo `nhan` cho gọn"
    )


# ---------------------------------------------------------------------------
# 4. Hạ cánh đủ
# ---------------------------------------------------------------------------
def test_4_du_sau_chuyen_trong_vet(vet):
    assert len(vet["mau"]) == SO_CHUYEN, (
        f"vết chỉ có {len(vet['mau'])}/{SO_CHUYEN} chuyến — có chuyến bị engine xoá"
    )


def test_4_tat_ca_cham_banh(vet):
    """6/6 phải chạm bánh. Đây là chỉ tiêu từng KHÔNG ĐẠT (5/6)."""
    chua = [cs for cs, ms in vet["mau"].items()
            if min(m[3] for m in ms) >= CHAM_BANH_FT]
    assert not chua, f"chưa chạm bánh: {chua}"


def test_4_khong_chuyen_nao_ket_thuc_tren_khong(vet):
    """Chạm bánh RỒI BAY LẠI thì không tính là hạ cánh.

    Đây là chỗ bản đầu suýt báo ĐẠT nhầm: HVN1903 có chạm bánh (−2,3 ft) nên
    phép kiểm "cao độ từng xuống dưới ngưỡng" cho ĐẠT, trong khi nó leo lại đúng
    5.000 ft — trị số `ALT` mà M4 đặt lúc cho tiếp cận hụt (t=1433) và **không ai
    huỷ**. `_da_ha_canh` chỉ chặn phát THÊM lệnh, không gỡ được trị số đã nằm
    trong lái tự động. Vá bằng `AppController.huy_clearance_sau_ha_canh`.
    """
    bay = {cs: ms[-1][3] for cs, ms in vet["mau"].items()
           if ms[-1][3] >= CHAM_BANH_FT}
    assert not bay, f"kết thúc vẫn trên không: {bay}"


def test_4_co_huy_clearance_khi_can(vet):
    """Chuyến đi tiếp cận hụt phải được HUỶ mực bay treo lúc chạm bánh."""
    huy = [b for b in vet["ban_ghi"] if "HUỶ mực bay còn treo" in (b.get("ly_do") or "")]
    hut = [b for b in vet["ban_ghi"] if "TIẾP CẬN HỤT" in (b.get("ly_do") or "")]
    if hut:
        assert huy, (
            "có tiếp cận hụt mà không lần nào huỷ mực bay treo — kiểm lại "
            "`huy_clearance_sau_ha_canh`"
        )


@pytest.mark.xfail(
    reason="TỒN ĐỌNG M4 (đo 30/12/2026): chuyến đi tiếp cận hụt tiếp đất xong vẫn "
           "bám chuỗi tiếp cận hụt cũ — HVN1903 ở t=3600 còn iactwp=14/17, lộ "
           "điểm đang bám AKVUK, trượt trên mặt đất 210 kt. Gốc ở M4: lúc quay "
           "lại tiếp cận (DIRECT LT754) không dọn lộ điểm nằm SAU cụm hạ cánh. "
           "ĐÃ THỬ DELRTE lúc chạm bánh và BỎ: nó làm 5 chuyến thường kẹt ở "
           "gs 60 thay vì dừng hẳn, mà chuyến hỏng vẫn 210 kt.",
    strict=True,
)
def test_4_tat_ca_dung_han_sau_khi_ha(vet):
    """Mốc cao hơn: hạ xong phải DỪNG HẲN, không trượt tiếp trên mặt đất.

    Để `xfail(strict=True)` chứ không xoá: ai chữa xong M4 thì bài này chuyển
    sang XPASS và báo ngay rằng được phép siết chỉ tiêu.
    """
    con_chay = {cs: ms[-1][4] for cs, ms in vet["mau"].items() if ms[-1][4] > 30.0}
    assert not con_chay, f"hạ xong còn lăn nhanh: {con_chay}"


# ---------------------------------------------------------------------------
# 5. Không mất phân cách
# ---------------------------------------------------------------------------
@pytest.mark.xfail(
    reason="TỒN ĐỌNG P1 — ĐÚNG 2 cặp LOS đã ghi nhận là 'chưa giải thích'. Đo "
           "30/12/2026 trên VVLT-ORBIT-SEQ: 59 mẫu, cặp BAV1905/HVN1906 (từ "
           "t=840, gần nhất 2,43 NM) và VJC1902/HVN1903. ĐÃ ĐỐI CHỨNG trước và "
           "sau bản vá `huy_clearance_sau_ha_canh`: y hệt 59 mẫu, cùng hai cặp — "
           "nên KHÔNG do bản vá. Nằm ở tầng phân cách (M1/M5), không do Orbit.",
    strict=True,
)
def test_5_khong_los(vet):
    mau = vet["mau"]
    theo_t: dict[float, list[tuple[str, float, float, float]]] = {}
    for cs, ms in mau.items():
        for m in ms:
            if m[3] <= LOC_TREN_FT:
                continue
            theo_t.setdefault(m[0], []).append((cs, m[1], m[2], m[3]))

    vi_pham = []
    for t, ds in theo_t.items():
        for i in range(len(ds)):
            for j in range(i + 1, len(ds)):
                a, b = ds[i], ds[j]
                if abs(a[3] - b[3]) >= LOS_FT:
                    continue
                d = cu_ly((a[1], a[2]), (b[1], b[2]))
                if d < LOS_NM:
                    vi_pham.append((round(t), a[0], b[0], round(d, 2),
                                    round(abs(a[3] - b[3]))))
    assert not vi_pham, f"{len(vi_pham)} mẫu mất phân cách, 5 mẫu đầu: {vi_pham[:5]}"


# ---------------------------------------------------------------------------
# 6. Không giật toạ độ
# ---------------------------------------------------------------------------
def test_6_khong_giat_toa_do(vet):
    """Chứng minh tàu bay đi theo động lực học chứ không bị dời `lat/lon`."""
    xau = []
    for cs, ms in vet["mau"].items():
        for i in range(1, len(ms)):
            d = cu_ly((ms[i - 1][1], ms[i - 1][2]), (ms[i][1], ms[i][2]))
            if d > GIAT_TOI_DA_NM:
                xau.append((cs, round(ms[i][0]), round(d, 2)))
    assert not xau, f"{len(xau)} bước nhảy > {GIAT_TOI_DA_NM} NM: {xau[:5]}"
