"""Sinh kịch bản VVLT-V41-RUNWAY-SWING-C2-TO-C1.scn.

Mục đích: kiểm `runway_swing` của plugin KSVKL ảo — đổi hướng đường CHC GIỮA
CHỪNG từ C2 (hạ 23R / cất 23L) sang C1 (hạ 05L / cất 05R).

    8 chuyến ARR rải từ 60 NM tới 8 NM trước ngưỡng 23R, dọc theo đúng đường bay
      công bố DOVIN → UNVOR → TEGAR → IF LT754 → FAP LT752 → 23R.
    Phút 00:05:00 phát `VATC_SWING_RWY C1`.
    KHÔNG có lệnh MOVE ở bất kỳ đâu.

VÌ SAO ĐÂY LÀ PHÉP THỬ ĐÚNG
---------------------------
23R và 05L là **hai đầu của cùng một dải** (Bảng 5: hai ngưỡng cách nhau
2,162 NM, hướng thực ngược nhau 234,07°/54,06°). Tại phút 05:00, đoàn 8 chuyến
đã giãn ra trên 60 NM nên chắc chắn có cả ba nhóm cùng lúc:
 - vài chuyến đã vào trong 15 NM → **Last ARR**, phải hạ nốt 23R;
 - vài chuyến ở 15–45 NM → phải chuyển mạch sang 05L;
 - vài chuyến còn ngoài 45 NM → còn nguyên dư địa.
Đó chính là tình huống sinh ra rủi ro ĐỐI ĐẦU mà máy trạng thái phải chặn.

NGUỒN SỐ LIỆU
-------------
Lấy từ hồ sơ V4.1 (qua `plugins/webfts_atc/configs/`):
 - Toạ độ lộ điểm: `lt_tsn_v41_waypoints.json` (Phụ lục A, 97 điểm).
 - Ngưỡng 23R/05L: Bảng 5, tệp A.
 - TEGAR = IAF LT-GA01, khu chờ 7000 ft – FL120, ≤ 220 kt IAS: Bảng 38 R7.
 - IF LT754 @3000 ft, FAP LT752 @2000 ft, đoạn giữa 5,0 NM, chót 5,5 NM: Bảng 41.
 - Mạch IAF→IF của 05L (TEGAR → LT461 → LT460 → LT453): Bảng 42a R14.
 - ≤ 250 kt dưới FL100: mục 7.7.

THAM SỐ KỊCH BẢN — KHÔNG có trong hồ sơ V4.1 (can_xac_nhan):
 - Cự ly xuất hiện 60/52/45/38/30/22/15/8 NM: chọn để phủ cả ba nhóm nói trên.
 - Mực bay xuất hiện: nội suy theo biên dạng đứng công bố (TEGAR 7000 → IF 3000
   → FAP 2000 → ngưỡng), ngoài TEGAR thì giữ FL110–FL130.
 - Phút 05:00 phát lệnh đổi hướng: chọn để đoàn đã giãn đủ.

Chạy: .venv/Scripts/python.exe "FTS Server/scenario/_gen_v41_runway_swing.py"
"""

from __future__ import annotations

import json
import math
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
FTS = os.path.abspath(os.path.join(HERE, ".."))
CAU_HINH = os.path.join(FTS, "bluesky", "plugins", "webfts_atc", "configs")
TEN = "VVLT-V41-RUNWAY-SWING-C2-TO-C1"
DICH = os.path.join(HERE, "Kich_ban_TSN-LT_NEW", TEN + ".scn")

R_NM = 3440.065

APPROACH_SPEEDS = {
    "A320": (205, 165, 150, 130),
    "A321": (205, 165, 155, 135),
    "A359": (215, 170, 155, 145),
    "B789": (215, 170, 155, 145),
}

#: (callsign, loại, cự ly xuất hiện tính từ ngưỡng 23R DỌC THEO đường bay, NM)
DOAN = [
    ("HVN1901", "A359", 8.0),
    ("VJC1902", "A321", 15.0),
    ("BAV1903", "A320", 22.0),
    ("HVN1904", "B789", 30.0),
    ("VJC1905", "A321", 38.0),
    ("BAV1906", "A320", 45.0),
    ("HVN1907", "B789", 52.0),
    ("VJC1908", "A321", 60.0),
]

#: Giây phát `VATC_SWING_RWY C1`.
T_SWING_S = 300.0

#: Lộ điểm phải `DEFWPT` — cả mạch 23R (đang dùng), mạch 05L (đầu mới, Bảng 42a
#: R14/R15) và hai phương thức tiếp cận hụt công bố (Bảng 42) mà M4 có thể dựng.
DIEM_CAN_KHAI = [
    "DOVIN", "UNVOR", "TEGAR", "DUKEK", "AKVUK",
    "LT754", "LT752", "LT760", "LT780", "LT482",
    "LT453", "LT451", "LT460", "LT461", "LT480", "LT481",
]

TOC_DO_TREN_FL100_KT = 250
DO_CAO_TEGAR_FT = 7000
TOC_DO_TEGAR_KT = 220
DO_CAO_IF_FT = 3000
TOC_DO_IF_KT = 180
DO_CAO_FAP_FT = 2000
TCH_FT = 50
SO_DIEM_GLIDE = 6
TOC_DO_CHAY_XA_KT = 60
CHAY_XA_NM = (0.15, 0.60)
#: Mực bay giữ ở ngoài TEGAR (ft), giảm dần theo cự ly.
MUC_NGOAI_TEGAR_FT = (13000, 12000, 11000)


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
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def diem_sau(a, brg_deg, d_nm):
    p1, l1 = math.radians(a[0]), math.radians(a[1])
    th, dr = math.radians(brg_deg), d_nm / R_NM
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


def tren_duong_bay(duong, d_tu_nguong):
    """Vị trí cách ngưỡng ``d_tu_nguong`` NM **dọc theo** chuỗi ``duong``.

    ``duong`` là danh sách điểm từ XA tới ngưỡng. Trả về ``(toạ độ, chỉ số chặng
    kế tiếp)`` — chỉ số dùng để cắt phần mạch bay còn lại của chuyến đó.
    """
    # Cự ly tích luỹ từ ngưỡng ngược ra.
    moc = [0.0]
    for i in range(len(duong) - 1, 0, -1):
        moc.append(moc[-1] + cu_ly_nm(duong[i], duong[i - 1]))
    moc.reverse()  # moc[i] = cự ly từ duong[i] tới ngưỡng
    for i in range(len(duong) - 1):
        if moc[i] >= d_tu_nguong >= moc[i + 1]:
            chang = moc[i] - moc[i + 1]
            f = 0.0 if chang <= 0 else (moc[i] - d_tu_nguong) / chang
            return noi_suy(duong[i], duong[i + 1], f), i + 1
    # Xa hơn điểm đầu: kéo dài ngược chặng đầu tiên.
    brg = phuong_vi(duong[1], duong[0])
    return diem_sau(duong[0], brg, d_tu_nguong - moc[0]), 1


def main():
    wp, rules = doc_cau_hinh()
    P = {k: (wp[k]["lat"], wp[k]["lon"]) for k in DIEM_CAN_KHAI}

    n23r = rules["san_bay"]["VVLT"]["nguong_chc"]["23R"]
    n05l = rules["san_bay"]["VVLT"]["nguong_chc"]["05L"]
    thr = (n23r["lat"], n23r["lon"])
    thr_ft = n23r["cao_do_m"] * 3.280839895
    truc_ra = (n23r["huong_thuc_deg"] + 180.0) % 360.0
    alt_thr = round(thr_ft + TCH_FT)

    # Đường bay công bố, từ xa tới ngưỡng. Mỗi chuyến lấy phần còn lại của nó.
    duong = [P["DOVIN"], P["UNVOR"], P["TEGAR"], P["LT754"], P["LT752"], thr]
    ten_chang = ["DOVIN", "UNVOR", "TEGAR", "LT754", "LT752", "THR"]
    d_tegar = cu_ly_nm(P["TEGAR"], P["LT754"]) + cu_ly_nm(P["LT754"], P["LT752"]) + \
        cu_ly_nm(P["LT752"], thr)
    d_if = cu_ly_nm(P["LT754"], P["LT752"]) + cu_ly_nm(P["LT752"], thr)
    d_fap = cu_ly_nm(P["LT752"], thr)

    def muc_tai(d, thu_tu_ngoai):
        """Mực bay xuất hiện tại cự ly ``d``, nội suy theo biên dạng công bố."""
        if d >= d_tegar:
            return MUC_NGOAI_TEGAR_FT[min(thu_tu_ngoai, len(MUC_NGOAI_TEGAR_FT) - 1)]
        if d >= d_if:
            f = (d - d_if) / (d_tegar - d_if)
            return int(round((DO_CAO_IF_FT + (DO_CAO_TEGAR_FT - DO_CAO_IF_FT) * f) / 100) * 100)
        if d >= d_fap:
            f = (d - d_fap) / (d_if - d_fap)
            return int(round((DO_CAO_FAP_FT + (DO_CAO_IF_FT - DO_CAO_FAP_FT) * f) / 100) * 100)
        f = d / d_fap
        return int(round((alt_thr + (DO_CAO_FAP_FT - alt_thr) * f) / 10) * 10)

    dong = []
    dong.append("# @meta-start")
    dong.append(
        "# @title: VVLT doi huong CHC giua chung — C2 (ha 23R) sang C1 (ha 05L), V4.1"
    )
    dong.append(
        "# @tags: VVLT, 23R, 05L, runway-swing, TEGAR, LT754, LT453, webfts_atc"
    )
    dong.append(
        f"# @desc: {len(DOAN)} chuyen ARR rai tu 60 NM toi 8 NM truoc nguong 23R doc "
        f"duong bay cong bo DOVIN->UNVOR->TEGAR->LT754->LT752->23R. Phut "
        f"{gio(T_SWING_S)[:5]} phat VATC_SWING_RWY C1: chuyen < 15 NM (Last ARR) ha "
        f"not 23R, so con lai chuyen mach IAF->IF sang 05L (LT453). 23R va 05L la HAI "
        f"DAU CUA CUNG MOT DAI nen giai doan chuyen tiep phai chan xung dot doi dau. "
        f"Khong co lenh MOVE."
    )
    dong.append("# @meta-end")
    dong.append("# Sinh boi _gen_v41_runway_swing.py — khong ngau nhien, tai lap duoc.")
    dong.append(
        f"# Hinh hoc (Bang 41): TEGAR->THR {d_tegar:.2f} NM, IF LT754->THR {d_if:.2f} NM "
        f"(5,0+5,5=10,5), FAP LT752->THR {d_fap:.2f} NM (5,5), "
        f"THR 23R {thr_ft:.0f} ft + TCH {TCH_FT} ft = {alt_thr} ft."
    )
    dong.append(
        f"# Dau CHC moi (Bang 5): nguong 05L {n05l['lat']:.7f},{n05l['lon']:.7f} "
        f"huong {n05l['huong_thuc_deg']:.2f}deg — nguoc huong 23R, cung mot dai, "
        f"hai nguong cach nhau {cu_ly_nm(thr, (n05l['lat'], n05l['lon'])):.3f} NM."
    )
    dong.append(
        "# THAM SO KICH BAN (khong co trong ho so V4.1, can_xac_nhan): cu ly xuat "
        "hien 60/52/45/38/30/22/15/8 NM; muc bay xuat hien noi suy theo bien dang "
        "dung cong bo; thoi diem phat lenh doi huong."
    )

    dong.append("00:00:00.00>DTMULT 1")
    dong.append("00:00:00.00>CDMETHOD STATEBASED")
    dong.append("00:00:00.00>RESO OFF")
    dong.append("00:00:00.00>PLUGIN LOAD WEBFTS_ATC")
    for ten in DIEM_CAN_KHAI:
        dong.append(f"00:00:00.00>DEFWPT {ten},{P[ten][0]:.8f},{P[ten][1]:.8f},FIX")
    dong.append("00:00:00.00>VATC_ON VVLT,RULE_ONLY,,C2")

    bao_cao = []
    ngoai = 0
    for cs, loai, d0 in DOAN:
        s = APPROACH_SPEEDS[loai]
        s_fap, s_glide = s[2], s[3]
        pos, i_chang = tren_duong_bay(duong, d0)
        if d0 >= d_tegar:
            muc = muc_tai(d0, ngoai)
            ngoai += 1
        else:
            muc = muc_tai(d0, 0)
        v0 = TOC_DO_TREN_FL100_KT if muc > 10000 else TOC_DO_TEGAR_KT
        hdg = phuong_vi(pos, duong[i_chang])
        dong.append(
            f"00:00:00.00>CRE {cs},{loai},{pos[0]:.7f},{pos[1]:.7f},{hdg:.1f},{muc},{v0}"
        )
        t1 = gio(1.0)
        # Phần mạch bay CÒN LẠI của chính chuyến này, theo đúng đường bay công bố.
        if i_chang <= 1:
            dong.append(f"{t1}>ADDWPT {cs} UNVOR {MUC_NGOAI_TEGAR_FT[-1]} {TOC_DO_TREN_FL100_KT}")
        if i_chang <= 2:
            dong.append(f"{t1}>ADDWPT {cs} TEGAR {DO_CAO_TEGAR_FT} {TOC_DO_TEGAR_KT}")
        if i_chang <= 3:
            dong.append(f"{t1}>ADDWPT {cs} LT754 {DO_CAO_IF_FT} {TOC_DO_IF_KT}")
        if i_chang <= 4:
            dong.append(f"{t1}>ADDWPT {cs} LT752 {DO_CAO_FAP_FT} {s_fap}")
        for k in range(1, SO_DIEM_GLIDE + 1):
            frac = k / (SO_DIEM_GLIDE + 1)
            p = noi_suy(P["LT752"], thr, frac)
            alt = round(DO_CAO_FAP_FT + (alt_thr - DO_CAO_FAP_FT) * frac)
            if alt >= muc:
                continue  # đã ở dưới mực này rồi thì bỏ khống chế ngược chiều
            dong.append(f"{t1}>ADDWPT {cs} {p[0]:.7f},{p[1]:.7f} {alt} {s_glide}")
        dong.append(f"{t1}>ADDWPT {cs} {thr[0]:.7f},{thr[1]:.7f} {alt_thr} {s_glide}")
        for k, d in enumerate(CHAY_XA_NM):
            p = diem_sau(thr, (truc_ra + 180.0) % 360.0, d)
            v = max(TOC_DO_CHAY_XA_KT, s_glide - 5) if k == 0 else TOC_DO_CHAY_XA_KT
            dong.append(f"{t1}>ADDWPT {cs} {p[0]:.7f},{p[1]:.7f} 0 {v}")
        dong.append(f"{t1}>LNAV {cs} ON")
        dong.append(f"{t1}>VNAV {cs} ON")
        bao_cao.append((cs, loai, d0, muc, ten_chang[i_chang]))

    dong.append(
        f"{gio(T_SWING_S)}>ECHO [kich ban] Doi huong duong CHC: C2 (ha 23R) -> "
        f"C1 (ha 05L). Chuyen < 15 NM giu dau cu (Last ARR)."
    )
    dong.append(f"{gio(T_SWING_S)}>VATC_SWING_RWY C1")

    os.makedirs(os.path.dirname(DICH), exist_ok=True)
    if os.path.isfile(DICH):
        with open(DICH, encoding="utf-8") as f:
            cu = f.read()
        with open(DICH + ".bak", "w", encoding="utf-8", newline="\n") as f:
            f.write(cu)
        print(f"Da sao luu ban cu sang {DICH}.bak")
    with open(DICH, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(dong) + "\n")

    print(f"Da sinh {DICH}")
    print(f"  {len(DOAN)} chuyen, {len(dong)} dong, lenh swing tai {gio(T_SWING_S)}")
    print(f"  TEGAR->THR 23R {d_tegar:.2f} NM · IF->THR {d_if:.2f} NM · FAP->THR {d_fap:.2f} NM")
    print("  callsign   loai   d(NM)   muc(ft)  chang ke tiep")
    for cs, loai, d0, muc, ch in bao_cao:
        print(f"  {cs:9s} {loai:6s} {d0:6.1f} {muc:9d}  {ch}")


if __name__ == "__main__":
    main()
