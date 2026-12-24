"""Sinh kịch bản ứng suất VVLT-V41-STRESS-DOVIN-CONGESTION.scn.

Mục đích: ép lớp điều hành KSVKL ảo (`bluesky/plugins/webfts_atc`) vào đúng ba
tình huống mà Milestone 1 phải xử lý — chen nhau ở điểm vào STAR, hợp luồng từ
hai cửa vào, và quá tải phải xếp hàng.

    5 chuyến ARR xuất hiện tại giây 00:00:00 NGAY TRÊN DOVIN, KHÔNG pre-spacing
      (cự ly dọc giữa chúng = 0), STAR DOVIN → UNVOR → TEGAR → IF LT754 → 23R.
    2 chuyến ARR xuất hiện tại giây 00:01:00 trên AGSIS, hợp luồng tại TEGAR.
    KHÔNG có lệnh MOVE ở bất kỳ đâu.

VÌ SAO NĂM CHUYẾN Ở NĂM MỰC BAY KHÁC NHAU (FL130–FL170)
--------------------------------------------------------
Đề bài yêu cầu "0 LOS sau giây thứ 5". Nếu cả năm sinh ra ở CÙNG một mực bay thì
yêu cầu đó **không thể đạt về mặt vật lý**: cự ly ngang bằng 0 và chênh cao bằng
0, mà tách 1000 ft ở tốc độ lên/xuống 1500 ft/phút mất ≈ 40 s. Năm chuyến ở năm
mực bay liền kề đúng là thứ ACC bàn giao cho TMC, và vẫn giữ nguyên phần khó của
bài: **cự ly dọc bằng 0** — không có pre-spacing nào cả.

NGUỒN SỐ LIỆU
-------------
Lấy từ hồ sơ V4.1 (qua `plugins/webfts_atc/configs/`):
 - Toạ độ 10 lộ điểm: `lt_tsn_v41_waypoints.json` (Phụ lục A, 97 điểm).
 - Ngưỡng 23R, cao độ 61,617 m: Bảng 5, tệp A.
 - TEGAR = IAF LT-GA01, khu chờ 7000 ft – FL120, ≤ 220 kt IAS: Bảng 38 R7.
 - IF LT754 @3000 ft, FAP LT752 @2000 ft, đoạn giữa 5,0 NM, đoạn chót 5,5 NM,
   góc 3,0°: Bảng 41 + mục 8.5.1.
 - ≤ 250 kt dưới FL100: mục 7.7.
 - FL180 = mực bay IFR cao nhất của TMC; FL130 = đáy khu chờ đường dài ACC:
   mục 9.3 + Bảng 39.
 - Tốc độ tiếp cận theo loại tàu bay: `APPROACH_SPEEDS` của `_gen_kb5_1hour.py`
   (20 loại, trích BADA).

THAM SỐ KỊCH BẢN — KHÔNG có trong hồ sơ V4.1 (can_xac_nhan):
 - Mực bay xuất hiện FL130–FL170 tại DOVIN và FL130/FL140 tại AGSIS: chọn trong
   dải FL130 (đáy khu chờ ACC) – FL180 (trần IFR của TMC), cách nhau đúng 1000 ft.
 - Tốc độ 250 kt trên đoạn DOVIN/AGSIS → UNVOR: áp SỚM giới hạn 250 kt của dải
   dưới FL100; hồ sơ không công bố giới hạn nào trên FL100.
 - Chặng AGSIS → TEGAR: hồ sơ V4.1 KHÔNG có STAR từ AGSIS. Dựng thẳng tới cửa
   vào LT-GA01 để tạo luồng hợp nhất tại TEGAR.
 - Cao độ qua ngưỡng 252 ft = 202 ft (ngưỡng 23R) + 50 ft (TCH), theo đúng cách
   kịch bản VVLT-2CAP đã hiệu chuẩn.

Chạy: .venv/Scripts/python.exe "FTS Server/scenario/_gen_v41_stress_dovin.py"
"""

from __future__ import annotations

import json
import math
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
FTS = os.path.abspath(os.path.join(HERE, ".."))
CAU_HINH = os.path.join(
    FTS, "bluesky", "plugins", "webfts_atc", "configs"
)
TEN = "VVLT-V41-STRESS-DOVIN-CONGESTION"
DICH = os.path.join(HERE, "Kich_ban_TSN-LT_NEW", TEN + ".scn")

R_NM = 3440.065

# -- tốc độ tiếp cận theo loại tàu bay (trích BADA, _gen_kb5_1hour.py) --------
APPROACH_SPEEDS = {
    "A320": (205, 165, 150, 130),
    "A321": (205, 165, 155, 135),
    "A359": (215, 170, 155, 145),
    "B789": (215, 170, 155, 145),
}

# -- đoàn tàu bay ------------------------------------------------------------
# (callsign, loại, mực bay ft, giây xuất hiện, điểm xuất hiện)
DOAN = [
    ("HVN1811", "A359", 13000, 0, "DOVIN"),
    ("VJC1812", "A321", 14000, 0, "DOVIN"),
    ("BAV1813", "A320", 15000, 0, "DOVIN"),
    ("HVN1814", "B789", 16000, 0, "DOVIN"),
    ("VJC1815", "A321", 17000, 0, "DOVIN"),
    ("BAV1816", "A320", 13000, 60, "AGSIS"),
    ("HVN1817", "B789", 14000, 60, "AGSIS"),
]

#: Lộ điểm phải khai báo cho engine (`DEFWPT`) để `ADDWPT`/`DIRECT` dùng được
#: theo TÊN. Ba điểm cuối dành cho phương thức tiếp cận hụt công bố (Bảng 42) mà
#: M4 có thể phải dựng khi chạy.
DIEM_CAN_KHAI = [
    "DOVIN", "AGSIS", "UNVOR", "TEGAR", "LT754", "LT752",
    "LT780", "AKVUK", "LT482", "LT760",
]

TOC_DO_TREN_FL100_KT = 250
DO_CAO_UNVOR_FT = 13000
DO_CAO_TEGAR_FT = 7000
TOC_DO_TEGAR_KT = 220
DO_CAO_IF_FT = 3000
TOC_DO_IF_KT = 180
DO_CAO_FAP_FT = 2000
TCH_FT = 50
SO_DIEM_GLIDE = 6
TOC_DO_CHAY_XA_KT = 60
#: Điểm chạy xả sau ngưỡng — để tàu bay sống đủ lâu mà tiếp đất thật
#: (bẫy 4.1: waypoint cuối phải nằm xa hơn sự kiện cuối cùng cần đo).
CHAY_XA_NM = (0.15, 0.60)


def doc_cau_hinh():
    with open(os.path.join(CAU_HINH, "lt_tsn_v41_waypoints.json"), encoding="utf-8") as f:
        wp = json.load(f)["lo_diem"]
    with open(os.path.join(CAU_HINH, "lt_tsn_v41_rules.json"), encoding="utf-8") as f:
        rules = json.load(f)
    return wp, rules


def cu_ly_nm(a, b):
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dp = p2 - p1
    dl = math.radians(b[1] - a[1])
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R_NM * math.asin(min(1.0, math.sqrt(h)))


def phuong_vi(a, b):
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dl = math.radians(b[1] - a[1])
    y = math.sin(dl) * math.cos(p2)
    x = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    return math.degrees(math.atan2(y, x)) % 360.0


def noi_suy(a, b, t):
    """Nội suy tuyến tính trên mặt cầu (đoạn < 10 NM nên sai số bỏ qua được)."""
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def diem_sau(a, brg_deg, d_nm):
    """Điểm cách ``a`` một cự ly ``d_nm`` theo phương vị ``brg_deg``."""
    p1 = math.radians(a[0])
    l1 = math.radians(a[1])
    th = math.radians(brg_deg)
    dr = d_nm / R_NM
    p2 = math.asin(math.sin(p1) * math.cos(dr) + math.cos(p1) * math.sin(dr) * math.cos(th))
    l2 = l1 + math.atan2(
        math.sin(th) * math.sin(dr) * math.cos(p1),
        math.cos(dr) - math.sin(p1) * math.sin(p2),
    )
    return (math.degrees(p2), math.degrees(l2))


def gio(t_s):
    g, con = divmod(float(t_s), 3600.0)
    p, s = divmod(con, 60.0)
    return f"{int(g):02d}:{int(p):02d}:{s:05.2f}"


def main():
    wp, rules = doc_cau_hinh()
    P = {k: (wp[k]["lat"], wp[k]["lon"]) for k in DIEM_CAN_KHAI}

    n23r = rules["san_bay"]["VVLT"]["nguong_chc"]["23R"]
    thr = (n23r["lat"], n23r["lon"])
    thr_ft = n23r["cao_do_m"] * 3.280839895
    truc_ra = (n23r["huong_thuc_deg"] + 180.0) % 360.0

    d_fap_thr = cu_ly_nm(P["LT752"], thr)
    d_if_fap = cu_ly_nm(P["LT754"], P["LT752"])
    alt_thr = round(thr_ft + TCH_FT)

    dong = []
    desc = (
        f"{len([f for f in DOAN if f[3] == 0])} chuyen ARR xuat hien dong thoi tai "
        f"giay 0 ngay tren DOVIN (khong pre-spacing, cu ly doc = 0) + "
        f"{len([f for f in DOAN if f[3] > 0])} chuyen tai AGSIS luc 00:01:00. "
        f"STAR DOVIN->UNVOR->TEGAR, hop luong tai TEGAR (IAF LT-GA01), "
        f"IF LT754 @3000 -> FAP LT752 @2000 -> ha 23R. Khong co lenh MOVE. "
        f"Kich ban nay de kiem lop dieu hanh M1-M5 cua plugin webfts_atc."
    )
    dong.append("# @meta-start")
    dong.append("# @title: VVLT ung suat — 5 chuyen cung luc tai DOVIN, ha 23R (V4.1)")
    dong.append("# @tags: VVLT, 23R, DOVIN, AGSIS, TEGAR, LT754, webfts_atc, ung-suat")
    dong.append(f"# @desc: {desc}")
    dong.append("# @meta-end")
    dong.append("# Sinh boi _gen_v41_stress_dovin.py — khong ngau nhien, tai lap duoc.")
    dong.append(
        f"# Hinh hoc: IF->FAP {d_if_fap:.2f} NM (Bang 41: 5,0), "
        f"FAP->THR {d_fap_thr:.2f} NM (Bang 41: 5,5), "
        f"THR 23R {thr_ft:.0f} ft + TCH {TCH_FT} ft = {alt_thr} ft."
    )
    dong.append(
        "# THAM SO KICH BAN (khong co trong ho so V4.1, can_xac_nhan): muc bay "
        "xuat hien FL130-FL170 / FL130-FL140; toc do 250 kt tren FL100; chang "
        "AGSIS->TEGAR (V4.1 khong co STAR tu AGSIS)."
    )

    dong.append("00:00:00.00>DTMULT 1")
    dong.append("00:00:00.00>CDMETHOD STATEBASED")
    dong.append("00:00:00.00>RESO OFF")
    # `settings.cfg` chi bat ['area','datafeed'] — plugin KSVKL ao phai nap tay.
    dong.append("00:00:00.00>PLUGIN LOAD WEBFTS_ATC")
    # DEFWPT de ADDWPT/DIRECT dung duoc theo TEN: 10 lo diem V4.1 nay khong co
    # trong navdata toan cau cua engine.
    for ten in DIEM_CAN_KHAI:
        dong.append(f"00:00:00.00>DEFWPT {ten},{P[ten][0]:.8f},{P[ten][1]:.8f},FIX")
    dong.append("00:00:00.00>VATC_ON VVLT,RULE_ONLY,,C2")

    for cs, loai, muc_ft, t_sinh, diem in DOAN:
        s = APPROACH_SPEEDS[loai]
        s_fap, s_glide = s[2], s[3]
        tiep = "UNVOR" if diem == "DOVIN" else "TEGAR"
        hdg = phuong_vi(P[diem], P[tiep])
        t = gio(t_sinh)
        dong.append(
            f"{t}>CRE {cs},{loai},{P[diem][0]:.7f},{P[diem][1]:.7f},"
            f"{hdg:.1f},{muc_ft},{TOC_DO_TREN_FL100_KT}"
        )
        t1 = gio(t_sinh + 1.0)
        if diem == "DOVIN":
            dong.append(
                f"{t1}>ADDWPT {cs} UNVOR {DO_CAO_UNVOR_FT} {TOC_DO_TREN_FL100_KT}"
            )
        dong.append(f"{t1}>ADDWPT {cs} TEGAR {DO_CAO_TEGAR_FT} {TOC_DO_TEGAR_KT}")
        dong.append(f"{t1}>ADDWPT {cs} LT754 {DO_CAO_IF_FT} {TOC_DO_IF_KT}")
        dong.append(f"{t1}>ADDWPT {cs} LT752 {DO_CAO_FAP_FT} {s_fap}")
        for k in range(1, SO_DIEM_GLIDE + 1):
            frac = k / (SO_DIEM_GLIDE + 1)
            p = noi_suy(P["LT752"], thr, frac)
            alt = round(DO_CAO_FAP_FT + (alt_thr - DO_CAO_FAP_FT) * frac)
            dong.append(f"{t1}>ADDWPT {cs} {p[0]:.7f},{p[1]:.7f} {alt} {s_glide}")
        dong.append(f"{t1}>ADDWPT {cs} {thr[0]:.7f},{thr[1]:.7f} {alt_thr} {s_glide}")
        for k, d in enumerate(CHAY_XA_NM):
            p = diem_sau(thr, (truc_ra + 180.0) % 360.0, d)
            v = max(TOC_DO_CHAY_XA_KT, s_glide - 5) if k == 0 else TOC_DO_CHAY_XA_KT
            dong.append(f"{t1}>ADDWPT {cs} {p[0]:.7f},{p[1]:.7f} 0 {v}")
        dong.append(f"{t1}>LNAV {cs} ON")
        dong.append(f"{t1}>VNAV {cs} ON")

    os.makedirs(os.path.dirname(DICH), exist_ok=True)
    with open(DICH, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(dong) + "\n")

    print(f"Da sinh {DICH}")
    print(f"  {len(DOAN)} chuyen, {len(dong)} dong")
    print(f"  DOVIN->UNVOR {cu_ly_nm(P['DOVIN'], P['UNVOR']):.1f} NM, "
          f"UNVOR->TEGAR {cu_ly_nm(P['UNVOR'], P['TEGAR']):.1f} NM, "
          f"TEGAR->LT754 {cu_ly_nm(P['TEGAR'], P['LT754']):.1f} NM, "
          f"LT754->THR {cu_ly_nm(P['LT754'], thr):.1f} NM")
    print(f"  AGSIS->TEGAR {cu_ly_nm(P['AGSIS'], P['TEGAR']):.1f} NM")
    tong = (cu_ly_nm(P["DOVIN"], P["UNVOR"]) + cu_ly_nm(P["UNVOR"], P["TEGAR"])
            + cu_ly_nm(P["TEGAR"], P["LT754"]) + cu_ly_nm(P["LT754"], thr))
    print(f"  Tong duong bay DOVIN->THR 23R: {tong:.1f} NM")


if __name__ == "__main__":
    main()
