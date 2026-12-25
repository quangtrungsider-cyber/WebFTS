"""Kiểm chứng đổi hướng đường CHC động (`VATC_SWING_RWY`) — C2 → C1.

Kịch bản `VVLT-V41-RUNWAY-SWING-C2-TO-C1`: 8 chuyến ARR rải từ 60 NM tới 8 NM
về 23R; phút 05:00 phát `VATC_SWING_RWY C1`.

MỌI SỐ LIỆU ĐO TỪ VẾT MÔ PHỎNG THẬT — không đọc biến nội bộ của plugin, không
chốt cứng chuyến nào hạ đầu nào. Quy tắc "Last ARR" được *suy ra từ vết*: tàu
nào đang ở trong `NGUONG_LAST_ARR_NM` tại thời điểm phát lệnh thì phải hạ nốt
đầu cũ; tàu xa hơn phải chuyển sang đầu mới.

BẪY ĐO LƯỜNG đã tránh:

 1. "Hạ ở đầu nào" KHÔNG đọc được từ hướng mũi lúc chạm bánh — 23R và 05L là
    HAI ĐẦU CỦA CÙNG MỘT DẢI, hướng ngược nhau đúng 180°, nhưng tàu chạy xả vẫn
    giữ hướng hạ. Phải so CỰ LY tới từng ngưỡng tại mẫu chạm bánh đầu tiên.
 2. Ngưỡng "đã chạm bánh" lấy 60 ft AMSL chứ không phải 0 ft: cao độ ngưỡng
    23R là 202 ft (Bảng 5 V4.1), nên 0 ft nằm DƯỚI mặt đường và không bao giờ
    đạt tới. Đây đúng bẫy đã trả giá ở bộ kịch bản VVLT (xem
    `docs/LT_TSN_V4_1_CHANGELOG_FOR_WEBFTS.md`).
 3. Xung đột ĐỐI ĐẦU phải lọc theo hướng bay: giai đoạn chuyển tiếp có tàu bay
    về 23R và tàu đã quay sang mạch 05L, hai luồng ngược chiều nhau. Chỉ tính
    là đối đầu khi lệch hướng > 150°.
"""

from __future__ import annotations

import math
import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from test_webfts_atc_control import _chay  # noqa: E402

TEN_KICH_BAN = "Kich_ban_TSN-LT_NEW/VVLT-V41-RUNWAY-SWING-C2-TO-C1"
T_KET_THUC_S = 5400.0
T_PHAT_SWING_S = 300.0
NGUONG_LAST_ARR_NM = 15.0
SO_CHUYEN = 8

# `VATC_SWING_RWY` hiện CHƯA hiện thực: `webfts_atc/entry.py` đăng ký sẵn tên lệnh
# nhưng trả về "chưa hiện thực (thuộc runway_swing, Milestone 1 phần sau)". Vì vậy mô
# phỏng không đổi đầu CHC — cả 8 chuyến hạ 23R. Hai phép kiểm khẳng định hành vi đổi
# đầu được đánh dấu `xfail(strict=True)`: khi `runway_swing` được hiện thực, chúng sẽ
# XPASS và làm bộ kiểm HỎNG, buộc phải bỏ dấu này — không âm thầm trôi qua.
# Sáu phép kiểm còn lại (đủ 8 chuyến hạ, không mất phân cách ở 1x/20x, không đối đầu,
# không dùng MOVE) vẫn đúng và vẫn ĐẠT khi chưa đổi đầu.
CHUA_HIEN_THUC = (
    "VATC_SWING_RWY chưa hiện thực (webfts_atc/entry.py: thuộc runway_swing, "
    "Milestone 1 phần sau) nên mô phỏng không đổi đầu CHC"
)

CHAM_BANH_FT = 60.0          # xem bẫy 2 trong docstring
LOS_NGANG_NM = 3.0
LOS_DOC_FT = 1000.0
DOI_DAU_DO = 150.0           # xem bẫy 3
BO_QUA_DAU_S = 5.0

# Ngưỡng hai đầu của cùng một dải — nguồn: Bảng 5 Thuyết minh PTB V4.1
THR = {
    "23R": (10.7980091, 107.0536339),
    "05L": (10.7765139, 107.0237417),
}


def _nm(a: tuple[float, float], b: tuple[float, float]) -> float:
    dy = (b[0] - a[0]) * 111132.95
    dx = (b[1] - a[1]) * 111319.49 * math.cos(math.radians((a[0] + b[0]) / 2))
    return math.hypot(dx, dy) / 1852.0


@pytest.fixture(scope="module")
def vet_swing(tmp_path_factory) -> dict:
    tmp = str(tmp_path_factory.mktemp("vatc_swing"))
    return {
        "1x": _chay(tmp, "swing_1x", scn=TEN_KICH_BAN, t_end=T_KET_THUC_S),
        "20x": _chay(
            tmp, "swing_20x", scn=TEN_KICH_BAN, dtmult="20", t_end=T_KET_THUC_S
        ),
    }


def _cham_banh(mau: dict) -> dict[str, tuple[float, str]]:
    """{acid: (t_chạm, đầu_CHC)} — suy từ vết, xem bẫy 1 và 2."""
    ra: dict[str, tuple[float, str]] = {}
    for acid, v in mau.items():
        for t, la, lo, alt, *_ in v:
            if alt <= CHAM_BANH_FT:
                dau = min(THR, key=lambda k: _nm((la, lo), THR[k]))
                ra[acid] = (t, dau)
                break
    return ra


def _cu_ly_luc_phat_lenh(mau: dict) -> dict[str, float]:
    """Cự ly tới ngưỡng 23R tại mẫu gần thời điểm phát lệnh swing nhất."""
    ra: dict[str, float] = {}
    for acid, v in mau.items():
        gan = min(v, key=lambda x: abs(x[0] - T_PHAT_SWING_S), default=None)
        if gan is None or abs(gan[0] - T_PHAT_SWING_S) > 2.0:
            continue
        ra[acid] = _nm((gan[1], gan[2]), THR["23R"])
    return ra


def _cac_dot_los(mau: dict) -> list[tuple[str, str, float, float]]:
    """Cặp mất phân cách khi CẢ HAI còn bay. Trả (a, b, ngang_nm, dọc_ft)."""
    theo_t: dict[float, list] = {}
    for acid, v in mau.items():
        for t, la, lo, alt, _gs, _cas, hdg in v:
            if t > BO_QUA_DAU_S and alt > CHAM_BANH_FT:
                theo_t.setdefault(t, []).append((acid, la, lo, alt, hdg))
    xau: dict[tuple[str, str], tuple[float, float]] = {}
    for _t, ds in theo_t.items():
        for i in range(len(ds)):
            for j in range(i + 1, len(ds)):
                a, b = ds[i], ds[j]
                ngang = _nm((a[1], a[2]), (b[1], b[2]))
                doc = abs(a[3] - b[3])
                if ngang < LOS_NGANG_NM and doc < LOS_DOC_FT:
                    k = tuple(sorted((a[0], b[0])))
                    if k not in xau or ngang < xau[k][0]:
                        xau[k] = (ngang, doc)
    return [(k[0], k[1], v[0], v[1]) for k, v in xau.items()]


def test_kich_ban_ton_tai_va_phat_lenh_swing():
    duong = os.path.join(
        _HERE, "..", "FTS Server", "scenario", f"{TEN_KICH_BAN}.scn"
    )
    assert os.path.isfile(duong), "Thiếu kịch bản đổi đầu CHC"
    than = open(duong, encoding="utf-8").read()
    assert "VATC_SWING_RWY C1" in than, "Kịch bản không phát lệnh đổi đầu CHC"
    assert ">MOVE " not in than, "Kịch bản đổi đầu CHC không được dùng MOVE"


def test_du_8_chuyen_deu_ha_canh(vet_swing):
    cb = _cham_banh(vet_swing["1x"]["mau"])
    assert len(cb) == SO_CHUYEN, (
        f"Chỉ {len(cb)}/{SO_CHUYEN} chuyến chạm bánh: {sorted(cb)}"
    )


def test_khong_mat_phan_cach_sau_giay_thu_5(vet_swing):
    dot = _cac_dot_los(vet_swing["1x"]["mau"])
    assert not dot, f"Còn {len(dot)} cặp mất phân cách: {dot[:3]}"


def test_khong_mat_phan_cach_o_dtmult_20(vet_swing):
    dot = _cac_dot_los(vet_swing["20x"]["mau"])
    assert not dot, f"DTMULT 20 còn {len(dot)} cặp mất phân cách: {dot[:3]}"


@pytest.mark.xfail(strict=True, reason=CHUA_HIEN_THUC)
def test_last_arr_ha_not_dau_cu_con_lai_chuyen_dau_moi(vet_swing):
    """Quy tắc Last ARR suy từ vết, không chốt cứng tên chuyến."""
    mau = vet_swing["1x"]["mau"]
    cb, cu_ly = _cham_banh(mau), _cu_ly_luc_phat_lenh(mau)
    sai = []
    for acid, (t_cham, dau) in cb.items():
        if t_cham <= T_PHAT_SWING_S:
            continue                       # đã hạ xong trước khi phát lệnh
        d = cu_ly.get(acid)
        if d is None:
            continue
        mong = "23R" if d < NGUONG_LAST_ARR_NM else "05L"
        if dau != mong:
            sai.append((acid, round(d, 1), dau, mong))
    assert not sai, f"Sai quy tắc Last ARR (acid, NM lúc phát lệnh, thực, mong): {sai}"


@pytest.mark.xfail(strict=True, reason=CHUA_HIEN_THUC)
def test_co_ca_hai_nhom_dau_cu_va_dau_moi(vet_swing):
    """Kịch bản phải thực sự chia hai nhóm — nếu dồn hết một đầu thì vô nghĩa."""
    dau = [d for _t, d in _cham_banh(vet_swing["1x"]["mau"]).values()]
    assert dau.count("23R") >= 1, "Không chuyến nào hạ đầu cũ 23R"
    assert dau.count("05L") >= 1, "Không chuyến nào chuyển sang đầu mới 05L"


def test_khong_xung_dot_doi_dau_trong_giai_doan_chuyen_tiep(vet_swing):
    """23R và 05L ngược hướng nhau — rủi ro lớn nhất của pha chuyển tiếp."""
    mau = vet_swing["1x"]["mau"]
    theo_t: dict[float, list] = {}
    for acid, v in mau.items():
        for t, la, lo, alt, _gs, _cas, hdg in v:
            if t >= T_PHAT_SWING_S and alt > CHAM_BANH_FT:
                theo_t.setdefault(t, []).append((acid, la, lo, alt, hdg))
    xau = []
    for _t, ds in theo_t.items():
        for i in range(len(ds)):
            for j in range(i + 1, len(ds)):
                a, b = ds[i], ds[j]
                lech = abs((a[4] - b[4] + 180.0) % 360.0 - 180.0)
                if lech <= DOI_DAU_DO:
                    continue
                ngang = _nm((a[1], a[2]), (b[1], b[2]))
                if ngang < LOS_NGANG_NM and abs(a[3] - b[3]) < LOS_DOC_FT:
                    xau.append((a[0], b[0], round(ngang, 2), round(lech)))
    assert not xau, f"Có xung đột đối đầu khi chuyển tiếp: {xau[:3]}"


def test_bat_bien_dtmult_vet_trung_khit(vet_swing):
    """Kết quả không được phụ thuộc tốc độ chạy mô phỏng."""
    a, b = vet_swing["1x"]["mau"], vet_swing["20x"]["mau"]
    assert set(a) == set(b), "Hai lượt chạy không cùng tập tàu bay"
    lech_max = 0.0
    for acid in a:
        m2 = {x[0]: x for x in b[acid]}
        for x in a[acid]:
            y = m2.get(x[0])
            if y is None:
                continue
            lech_max = max(lech_max, _nm((x[1], x[2]), (y[1], y[2])) * 1852.0)
    assert lech_max <= 1.0, f"DTMULT 1 và 20 lệch {lech_max:.1f} m"
