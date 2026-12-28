"""Sinh kịch bản VVLT-ORBIT-SEQ — nghiệm thu Test 1 (bậc Orbit của thang M3).

    python "FTS Server/scenario/_gen_vvlt_orbit_seq.py" [--gian-cach 70]

VÌ SAO CÓ KỊCH BẢN NÀY
----------------------
`VVLT-V41-STRESS-DOVIN-CONGESTION` **không kích hoạt Orbit lần nào** (đo
28/12/2026: 227 bản ghi, 0 lần). Nó cho 5 chuyến xuất hiện đồng thời ngay trên
DOVIN, cự ly dọc = 0, nên `thieu_nm` lớn từ giây đầu → `phai_cho` đúng →
rơi vào vòng chờ trước khi chạm nhánh Orbit.

Kịch bản này **rải đoàn theo thời gian**: giãn cách nối đuôi đủ để `thieu_nm`
nhỏ, nhưng ma trận nhiễu động vẫn đẩy STA ra xa nên độ trễ bò lên dải 160–260 s
— đúng cửa sổ của bậc 3.

HÌNH HỌC DÙNG LẠI, KHÔNG GÕ TAY
--------------------------------
Mọi toạ độ đọc từ `configs/lt_tsn_v41_waypoints.json` và `lt_tsn_v41_rules.json`
qua các hàm của `_gen_v41_stress_dovin.py`. Generator được phép tái dùng
generator khác; chỉ **verifier** mới bắt buộc độc lập (nguyên tắc 3 của
`HUONG_DAN_TAO_KICH_BAN.md`).

GIÃN CÁCH SINH LÀ THAM SỐ PHẢI HIỆU CHUẨN
------------------------------------------
Điều kiện chạm Orbit kéo ngược nhau:

    thieu_nm nhỏ   cần  giãn_cách lớn   (cự ly nối đuôi = v_enroute × giãn_cách)
    trễ tăng       cần  giãn_cách nhỏ   (nhỏ hơn thời gian yêu cầu tại ngưỡng)

nên cửa sổ hẹp và **không suy được bằng công thức** — tốc độ thật đổi liên tục
khi bộ điều hành can thiệp. Chạy `_calib_vvlt_orbit.py` để quét dải và chốt trị
số; nó ghi kết quả vào `gian_cach_sinh_s` của tệp quy tắc.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import _gen_v41_stress_dovin as nen  # noqa: E402

TEN = "VVLT-ORBIT-SEQ"
DICH = os.path.join(HERE, "Kich_ban_TSN-LT_NEW", TEN + ".scn")
LUAT = os.path.join(HERE, "vvlt_orbit_seq_rules.json")

#: Giãn cách sinh mặc định (giây). Chỉ là điểm xuất phát cho bộ hiệu chuẩn —
#: trị số chốt nằm trong tệp quy tắc, đọc ở `doc_gian_cach()`.
GIAN_CACH_MAC_DINH_S = 70.0

#: Đoàn tàu bay: (callsign, loại ICAO, mực bay ft).
#:
#: Xen kẽ Heavy/Medium CÓ CHỦ Ý. Ma trận nhiễu động đòi phân cách lớn sau một
#: chiếc Heavy, nên chuỗi H-M-H-M tạo ra chênh lệch giữa "thời gian yêu cầu tại
#: ngưỡng" và "giãn cách đến" — đó chính là nguồn sinh độ trễ. Một đoàn toàn
#: Medium thì yêu cầu đồng đều và trễ gần như không tích luỹ (đã tính tay
#: trước khi viết: cửa sổ giãn cách rỗng).
DOAN = [
    ("HVN1901", "A359", 13000),   # Heavy dẫn đầu
    ("VJC1902", "A321", 14000),
    ("HVN1903", "B789", 15000),   # Heavy
    ("VJC1904", "A321", 16000),
    ("BAV1905", "A320", 17000),
    ("HVN1906", "A359", 13000),   # Heavy khoá đuôi
]


def doc_gian_cach() -> float:
    """Giãn cách sinh đã hiệu chuẩn. Chưa có thì dùng mặc định và BÁO RA."""
    try:
        with open(LUAT, encoding="utf-8") as f:
            v = json.load(f)["doan_tau_bay"].get("gian_cach_sinh_s")
    except (OSError, KeyError, ValueError):
        v = None
    if v is None:
        print(f"  [!] Chưa hiệu chuẩn — dùng mặc định {GIAN_CACH_MAC_DINH_S:.0f} s. "
              f"Chạy _calib_vvlt_orbit.py để chốt trị số.")
        return GIAN_CACH_MAC_DINH_S
    return float(v)


def kiem_ma_icao(cac_loai) -> None:
    """Đối chiếu mã ICAO với `SYNONYM.NEW` — bẫy 4.1 của hướng dẫn.

    `CRE` nhận MÃ ICAO, không nhận tên tệp BADA. Đưa nhầm thì engine KHÔNG báo
    lỗi mà âm thầm rơi về hiệu năng B747-400 (đo được: A21N 83 tấn so với
    A21N__ 286 tấn, gấp 3,4 lần). Kiểm ở đây để dừng ngay chứ không để engine
    tự chọn thay.
    """
    p = os.path.join(nen.FTS, "bluesky", "resources", "performance", "BADA",
                     "SYNONYM.NEW")
    if not os.path.exists(p):
        print(f"  [!] Không có {p} — bỏ qua phép đối chiếu mã ICAO.")
        return
    # Định dạng thật (đã mở tệp ra xem, không đoán):
    #     CD - A320   AIRBUS              A320-231                 A320__  Y /
    #     ^^   ^^^^                                                ^^^^^^
    # Token thứ hai là một dấu phân cách (`-` hoặc `$`) chứ KHÔNG phải mã ICAO.
    # Bản đầu của hàm này lấy token thứ hai nên báo thiếu cả A320/A321/A359/B789
    # — may là nó dừng chứ không cho qua.
    co = set()
    with open(p, encoding="utf-8", errors="replace") as f:
        for d in f:
            c = d.split()
            if len(c) < 3 or c[0] not in ("CD", "CF"):
                continue
            ma = c[2] if len(c[1]) == 1 and not c[1].isalnum() else c[1]
            co.add(ma.upper())
    thieu = sorted(set(cac_loai) - co)
    if thieu:
        raise SystemExit(
            f"Mã ICAO không có trong SYNONYM.NEW: {thieu}. Dừng — nếu để chạy "
            f"tiếp, engine sẽ âm thầm dùng hiệu năng B747-400."
        )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gian-cach", type=float, default=None,
                    help="Giãn cách sinh (giây). Bỏ trống = đọc tệp quy tắc.")
    ap.add_argument("--ra", default=DICH, help="Đường dẫn tệp .scn")
    args = ap.parse_args()
    gian_cach = args.gian_cach if args.gian_cach is not None else doc_gian_cach()

    kiem_ma_icao([x[1] for x in DOAN])

    wp, rules = nen.doc_cau_hinh()
    P = {k: (wp[k]["lat"], wp[k]["lon"]) for k in nen.DIEM_CAN_KHAI}
    n23r = rules["san_bay"]["VVLT"]["nguong_chc"]["23R"]
    thr = (n23r["lat"], n23r["lon"])
    thr_ft = n23r["cao_do_m"] * 3.280839895
    truc_ra = (n23r["huong_thuc_deg"] + 180.0) % 360.0
    alt_thr = round(thr_ft + nen.TCH_FT)

    d = []
    d.append("# @meta-start")
    d.append(f"# @title: VVLT Orbit-Seq — {len(DOAN)} chuyen rai deu, ep bac 3 (Orbit 360)")
    d.append("# @tags: VVLT, 23R, DOVIN, TEGAR, webfts_atc, orbit, nghiem-thu, Test1")
    d.append(
        f"# @desc: {len(DOAN)} chuyen ARR tu DOVIN, rai deu {gian_cach:.0f} s/chuyen, "
        f"xen ke Heavy/Medium. Muc dich: tao do tre 160-260 s MA VAN giu phan cach "
        f"noi duoi (thieu_nm <= 1.5 NM), de thang M3 roi vao bac 3 Orbit 360 chu "
        f"khong phai bac 4 vong cho. Doi chung voi VVLT-V41-STRESS-DOVIN-CONGESTION "
        f"(5 chuyen cung luc, cu ly doc = 0) von chi kich hoat vong cho."
    )
    d.append("# @meta-end")
    d.append("# Sinh boi _gen_vvlt_orbit_seq.py — khong ngau nhien, tai lap duoc.")
    d.append(f"# Gian cach sinh: {gian_cach:.1f} s (tham so hieu chuan, xem "
             f"vvlt_orbit_seq_rules.json).")
    d.append(f"# Hinh hoc doc tu configs/lt_tsn_v41_waypoints.json — khong go tay.")

    d.append("00:00:00.00>DTMULT 1")
    d.append("00:00:00.00>CDMETHOD STATEBASED")
    d.append("00:00:00.00>RESO OFF")
    d.append("00:00:00.00>PLUGIN LOAD WEBFTS_ATC")
    for ten in nen.DIEM_CAN_KHAI:
        d.append(f"00:00:00.00>DEFWPT {ten},{P[ten][0]:.8f},{P[ten][1]:.8f},FIX")
    d.append("00:00:00.00>VATC_ON VVLT,RULE_ONLY,,C2")

    hdg = nen.phuong_vi(P["DOVIN"], P["UNVOR"])
    for i, (cs, loai, muc_ft) in enumerate(DOAN):
        s = nen.APPROACH_SPEEDS[loai]
        s_fap, s_glide = s[2], s[3]
        t_sinh = i * gian_cach
        t, t1 = nen.gio(t_sinh), nen.gio(t_sinh + 1.0)
        d.append(
            f"{t}>CRE {cs},{loai},{P['DOVIN'][0]:.7f},{P['DOVIN'][1]:.7f},"
            f"{hdg:.1f},{muc_ft},{nen.TOC_DO_TREN_FL100_KT}"
        )
        d.append(f"{t1}>ADDWPT {cs} UNVOR {nen.DO_CAO_UNVOR_FT} {nen.TOC_DO_TREN_FL100_KT}")
        d.append(f"{t1}>ADDWPT {cs} TEGAR {nen.DO_CAO_TEGAR_FT} {nen.TOC_DO_TEGAR_KT}")
        d.append(f"{t1}>ADDWPT {cs} LT754 {nen.DO_CAO_IF_FT} {nen.TOC_DO_IF_KT}")
        d.append(f"{t1}>ADDWPT {cs} LT752 {nen.DO_CAO_FAP_FT} {s_fap}")
        for k in range(1, nen.SO_DIEM_GLIDE + 1):
            frac = k / (nen.SO_DIEM_GLIDE + 1)
            p = nen.noi_suy(P["LT752"], thr, frac)
            alt = round(nen.DO_CAO_FAP_FT + (alt_thr - nen.DO_CAO_FAP_FT) * frac)
            d.append(f"{t1}>ADDWPT {cs} {p[0]:.7f},{p[1]:.7f} {alt} {s_glide}")
        d.append(f"{t1}>ADDWPT {cs} {thr[0]:.7f},{thr[1]:.7f} {alt_thr} {s_glide}")
        # Điểm chạy xả: ghim 0 ft để tàu tiếp đất và dừng hẳn, không bao giờ
        # tới waypoint cuối (bẫy 4.1 — xoá ở waypoint cuối / chết `step()`).
        for k, dd in enumerate(nen.CHAY_XA_NM):
            p = nen.diem_sau(thr, (truc_ra + 180.0) % 360.0, dd)
            v = max(nen.TOC_DO_CHAY_XA_KT, s_glide - 5) if k == 0 else nen.TOC_DO_CHAY_XA_KT
            d.append(f"{t1}>ADDWPT {cs} {p[0]:.7f},{p[1]:.7f} 0 {v}")
        d.append(f"{t1}>LNAV {cs} ON")
        d.append(f"{t1}>VNAV {cs} ON")

    os.makedirs(os.path.dirname(args.ra), exist_ok=True)
    if os.path.exists(args.ra):
        bak = args.ra + ".bak"
        os.replace(args.ra, bak)      # nguyên tắc 5: sao lưu trước khi ghi đè
        print(f"  Đã sao lưu bản cũ -> {os.path.basename(bak)}")
    with open(args.ra, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(d) + "\n")

    print(f"Đã sinh {args.ra}")
    print(f"  {len(DOAN)} chuyến, giãn cách {gian_cach:.0f} s, {len(d)} dòng")
    print(f"  Cự ly nối đuôi lý thuyết ở {nen.TOC_DO_TREN_FL100_KT} kt: "
          f"{nen.TOC_DO_TREN_FL100_KT * gian_cach / 3600.0:.2f} NM")


if __name__ == "__main__":
    main()
