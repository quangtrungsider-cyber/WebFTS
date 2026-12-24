"""Sinh CUNG BO CUA (fillet) tai cac dinh gay cua polyline tuyen lan VVLT.

VAN DE DA DO DUOC (23/12/2026)
------------------------------
`duong_di_chi_tiet` bam DUNG dinh gay cua mang dinh tuyen, nen quy dao chuan
doi huong 90 do trong MOT mau 0,5 s. `traf.move()` cua engine
(`bluesky/traffic/traffic.py` dong 545-547) dat `hdg` VA `ap.trk` TUC THOI, nen
huong mui la ham BAC THANG: no doi dung bang buoc nhay cua hai lenh MOVE lien
tiep. Do truc tiep tren chuoi lenh cua ban .scn truoc khi sua:

    VVLT-2CAP      : 180,0 do/s  (90,00 do trong 0,50 s);  29/1135 buoc > 10 do/s
    VVLT-48CHUYEN  : 209,0 do/s  (104,50 do trong 0,50 s); 309/9949 buoc > 10 do/s

(Do tren engine cho cung mot ban: buoc 0,05 s bat duoc 3600 do/s = 180 do mot
buoc — do la BAY DO LUONG cua muc 4.4 HUONG_DAN_TAO_KICH_BAN.md ap cho huong
thay vi cho toc do: chia mot gia tri DAT TUC THOI cho buoc tich phan 0,05 s.
Dai luong co nghia la buoc doi huong chia cho NHIP giua hai lenh MOVE — do la
toc do ma nguoi dung thuc su thay mui tau quay.)

BAN KINH BO CUA — LAY TU DU LIEU THAT CUA CHINH VVLT
----------------------------------------------------
`routing_network.json` co 14/78 canh mang hinh CONG ve san trong KML quy hoach.
Hai nhom trong so do la CUNG BO CUA THAT, do duoc bang chinh module nay:

  * `E_WEST_EAR` / `E_EAST_EAR` (End-Around TWY): cu re ~86,5 do, 15 dinh,
    ban kinh tim duong 60,0-60,8 m. Gioi han toc do cong bo cho nhom nay:
    `bang_toc_do_kt["EndAround"] = 15 kt`.
  * `E_RET1/2/3_EXIT` (loi ra nhanh): cu re 58,4 do, 40 dinh, ban kinh
    534,8-537,9 m. Gioi han toc do cong bo: `bang_toc_do_kt["RET"] = 45 kt`.

Quy hai cap (ban kinh, toc do) ve GIA TOC NGANG v^2/R:
    End-Around : (15 kt)^2 / 60,4 m  = 0,986 m/s^2 = 0,1006 g
    RET        : (45 kt)^2 / 536,6 m = 0,999 m/s^2 = 0,1019 g
Hai cung do HOAN TOAN DOC LAP nhau trong ho so thiet ke ma cho cung mot tri —
nen day la hang so thiet ke cua chinh san bay, khong phai tri bia. Module tinh
lai no tu du lieu moi lan chay (`gia_toc_ngang_tu_du_lieu`), khong go tay.

>> SUY DIEN (can_xac_nhan): viec AP tri gia toc ngang do duoc o hai cung CO
   THAT sang cac dinh gay KHAC (noi ho so khong ve cung) la DIEN GIAI. Du lieu
   nguon khong co cung bo cua tai cac nut giao duong lan: da soat 46 dinh gay
   >= 20 do tren ca 23 ben x 2 huong, feature `taxiway_centerlines.geojson` gan
   nhat deu la doan THANG 2 dinh cach 0-50 m. Can don vi thiet ke xac nhan ban
   kinh bo cua tung nut. Tham chieu doi chieu: ICAO Doc 9157 Part 2 (Taxiways,
   Aprons and Holding Bays) quy dinh ban kinh toi thieu cua cung tim duong lan
   theo ma chu cai — moi nut cua VVLT deu khai bao `ma_icao_max = 'F'`, va
   ban kinh do duoc 60 m o cung End-Around phu hop voi muc do lon cua ma F.

TOC DO TRONG CUA
----------------
Toc do muc tieu tai dinh lay NGUYEN tu `gioi_han_kt` cua nut trong
`routing_network.json` (qua `toc_do_nut`) — 15 kt tai cac nut giao, 20 kt tren
TWY B/D, 10 kt tai ben. Module chi HA THEM khi hinh hoc bat buoc:
    v_cua = min(v_nut, sqrt(a_ngang * R), w_toi_da * R)
Rang buoc thu ba la tran TOC DO DOI HUONG: w = v/R, nen v <= w_toi_da * R.

NGUONG TOC DO DOI HUONG
-----------------------
Tri thiet ke lay tu chinh du lieu: tai cung End-Around that,
    w = v/R = (15 kt) / 60,4 m = 0,1278 rad/s = 7,32 do/s.
Day la toc do quay ma ho so thiet ke cua VVLT CHAP NHAN cho mot cu re 90 do
tren duong lan. Module dung `W_TOI_DA_DO_S = 7.5` (lam tron len de cung
End-Around khong bi chinh nguong cua minh phat). Nguong NGHIEM THU cua bo kiem
chung de o 10 do/s theo yeu cau de bai — tuc con 25 % du tru.

DINH KHONG BO CUA DUOC
----------------------
Hai loai dinh khong the thay bang cung tron:
 1. DINH LAT NGUOC (>= 150 do) — tuyen di qua roi quay nguoc lai. Khong phai
    cu re ma la LOI DUONG DI: no sinh ra tu cach mang dinh tuyen ta moi bai lan
    bang dung HAI nut `_M`/`_E` cach nhau hang tram met (xem
    GHI_CHU_VVLT_RE_VAO_BEN.md). Xu ly: BO dinh do. An toan vi dinh lat nguoc
    gan nhu NAM TREN duong noi hai dinh ke no (goc 180 do => thang hang), nen
    bo no khong lam tang lech tim: phan cat bo chi la doan di qua roi quay lai.
 2. DINH QUA CHAT — khong du cu ly tiep tuyen de R dat muc can cho w <= tran
    ngay ca o toc do san 5 kt (R >= 5 kt / w_toi_da = 19,6 m). Van DUNG CUNG
    (cung ban kinh nho van hon han mot dinh gay 90 do), chi danh dau
    `qua_chat: true` trong bao cao de biet cho nao sat nguong. Do duoc tren
    VVLT-48CHUYEN: 2/286 dinh roi vao nhom nay (R = 18,0 m thay vi 19,7 m can,
    w = 8,2 do/s thay vi 7,5) — deu la cap re DOI cach nhau 30,7 m tren bai lan
    ben 5, tuc gioi han cua CHINH HINH HOC mang dinh tuyen.

 3. MOC BAN GIAO giua hai chuoi MOVE (day lui | cho tai B1 | len CHC; chay xa |
    lan vao | cho tai A2 | cat ngang | ve ben) la dinh NAM TAI RANH GIOI nen
    khong khau bo cua nao cham toi. Tai do tau da dung han, nen dung
    `chen_quay_tai_cho`: phat chuoi lenh 0 kt tai dung mot vi tri, moi lenh doi
    huong mot buoc nho, xep sao cho ket thuc ngay truoc lenh ke tiep (khong lam
    cham lenh nao). Dung o 0 kt la hanh vi DA KIEM CHUNG (muc 4.2 cua huong
    dan: sau lenh 0 kt tau dung yen tuyet doi).
"""
from __future__ import annotations

import math

KT = 1852.0 / 3600.0

# Tran toc do doi huong khi SINH (do/s). Lay tu cung End-Around that cua VVLT
# (7,32 do/s), lam tron len. Nguong nghiem thu cua bo kiem chung la 10 do/s.
W_TOI_DA_DO_S = 7.5
# Duoi goc nay thi khong can bo cua: buoc doi huong mot lan da nho hon muc
# `GOC_TOI_DA_DO` = 3 do cua bo rut gon nen khong sinh buoc nhay nao.
GOC_TOI_THIEU_DO = 4.0
# Tu goc nay tro len coi la DINH LAT NGUOC (xem docstring muc 1).
GOC_LAT_NGUOC_DO = 150.0
# Buoc goc khi lay mau cung (do). `integrate_path` lay mau 0,5 s va lay huong =
# huong CUA DAY CUNG dang di, nen buoc doi huong giua hai lenh MOVE bi LAM TRON
# len mot so nguyen day cung: w_do <= w_thiet_ke + buoc_cung / dt_mau. Do duoc
# tren chinh VVLT-48CHUYEN: buoc 2,0 do -> dinh 8,0 do/s; buoc 1,0 do -> dinh
# 10,0 do/s tai mot dinh thieu cu ly (w thiet ke 8,2 do/s + 1,0/0,5 = 10,2).
# 0,5 do dua tran lam tron ve 1,0 do/s.
BUOC_CUNG_DO = 0.5
# Phan cu ly canh duoc phep dung lam tiep tuyen khi CA HAI dau canh deu co cung
# (0,49 chu khong phai 0,5 de hai cung ke nhau khong bao gio cham nhau du co sai
# so lam tron). Canh chi co MOT dau co cung duoc dung toi 90 %.
TY_LE_TIEP_TUYEN = 0.49
# Buoc goc khi QUAY TAI CHO (do). To hon buoc lay mau cung vi o day khong co
# noi suy vi tri: yeu to quyet dinh la nhip LENH phai thua thot hon nhip lay mau
# cua bo kiem chung (0,25 s) va phai lon hon buoc tich phan cua engine (0,05 s).
# 2,0 do o 7,5 do/s cho nhip 0,27 s — vua du. Thu 0,5 do cho nhip 0,067 s, lam
# tron moc gio ve 0,01 s day toc do do duoc len 8,33 do/s.
BUOC_QUAY_DO = 2.0
# San toc do cua engine (xem taxi_kinematics.DEFAULT_MIN_SPEED_KT).
V_SAN_KT = 5.0


# ----------------------------------------------------------- hinh hoc phang
def _m_tren_do(lat0: float) -> tuple[float, float]:
    return 111132.0, 111320.0 * math.cos(math.radians(lat0))


def _goc_lech(a, b, c, my, mx) -> float:
    """Goc DOI HUONG tai dinh b (0 = thang, 180 = lat nguoc), theo do."""
    v1x, v1y = (b[1] - a[1]) * mx, (b[0] - a[0]) * my
    v2x, v2y = (c[1] - b[1]) * mx, (c[0] - b[0]) * my
    n1 = math.hypot(v1x, v1y)
    n2 = math.hypot(v2x, v2y)
    if n1 < 1e-6 or n2 < 1e-6:
        return 0.0
    cs = max(-1.0, min(1.0, (v1x * v2x + v1y * v2y) / (n1 * n2)))
    return math.degrees(math.acos(cs))


def _dai(a, b, my, mx) -> float:
    return math.hypot((b[0] - a[0]) * my, (b[1] - a[1]) * mx)


def _goc_quanh(p, tam, my, mx) -> float:
    """Goc cuc cua diem `p` quanh `tam` (0 = ve bac, +90 = ve dong)."""
    return math.atan2((p[1] - tam[1]) * mx, (p[0] - tam[0]) * my)


# ----------------------------------- ban kinh/gia toc ngang tu du lieu THAT
def _ban_kinh_polyline(coords, my, mx) -> tuple[float, float]:
    """(ban kinh trung vi, tong goc doi huong) cua mot polyline [(lat, lon)]."""
    rs, tong = [], 0.0
    for i in range(len(coords) - 2):
        d1 = _dai(coords[i], coords[i + 1], my, mx)
        d2 = _dai(coords[i + 1], coords[i + 2], my, mx)
        if d1 < 0.5 or d2 < 0.5:
            continue
        dh = _goc_lech(coords[i], coords[i + 1], coords[i + 2], my, mx)
        tong += dh
        if dh < 0.5:
            continue
        rs.append(((d1 + d2) / 2.0) / math.radians(dh))
    if not rs:
        return (float("inf"), tong)
    rs.sort()
    return (rs[len(rs) // 2], tong)


def gia_toc_ngang_tu_du_lieu(net: dict, bang_toc_do_kt: dict) -> dict:
    """Do gia toc ngang thiet ke tu CAC CUNG BO CUA CO THAT trong du lieu VVLT.

    Tra dict de ghi vao plan.json — khong giau phep do o dau ca.
    """
    nhom = {
        "EndAround": [e for e in net["edges"] if e["vai_tro"] == "END_AROUND"],
        "RET": [e for e in net["edges"]
                if e["id"].startswith("E_RET") and e["id"].endswith("_EXIT")],
    }
    ra, tri = {}, []
    for ten, canh in nhom.items():
        v_kt = float(bang_toc_do_kt[ten])
        for e in canh:
            co = [(c[1], c[0]) for c in (e.get("coords_so_do") or [])]
            if len(co) < 4:
                continue
            my, mx = _m_tren_do(co[0][0])
            R, tong = _ban_kinh_polyline(co, my, mx)
            if not math.isfinite(R):
                continue
            a = (v_kt * KT) ** 2 / R
            tri.append(a)
            ra[e["id"]] = {"ban_kinh_trung_vi_m": round(R, 1),
                           "tong_goc_doi_huong_do": round(tong, 1),
                           "so_dinh": len(co),
                           "toc_do_cong_bo_kt": v_kt,
                           "gia_toc_ngang_mps2": round(a, 4),
                           "gia_toc_ngang_g": round(a / 9.80665, 4),
                           "toc_do_doi_huong_do_s": round(
                               math.degrees(v_kt * KT / R), 2)}
    if not tri:
        raise SystemExit("[LOI] khong do duoc cung bo cua nao trong routing_network")
    a_tb = sum(tri) / len(tri)
    return {"cung_do_duoc": ra,
            "gia_toc_ngang_mps2": round(a_tb, 4),
            "gia_toc_ngang_g": round(a_tb / 9.80665, 4),
            "nguon": "routing_network.json (coords_so_do cua canh END_AROUND va "
                     "E_RET*_EXIT, ve san trong LongThanh_VVLT_FTS_Routing_v2.kml) "
                     "+ bang_toc_do_kt cua ho so luat",
            "can_xac_nhan": True,
            "ly_do_can_xac_nhan":
                "Ap tri gia toc ngang do duoc o hai cung CO THAT sang cac dinh gay "
                "ma ho so KHONG ve cung la DIEN GIAI. Da soat: 46 dinh gay >= 20 do "
                "tren 23 ben x 2 huong, feature taxiway_centerlines.geojson gan "
                "nhat deu la doan THANG 2 dinh. Can don vi thiet ke xac nhan ban "
                "kinh bo cua tung nut giao. Doi chieu: ICAO Doc 9157 Part 2 quy "
                "dinh ban kinh toi thieu cung tim duong lan theo ma chu cai; moi "
                "nut VVLT deu ma_icao_max = 'F'."}


# -------------------------------------------------------- bo dinh lat nguoc
LECH_CHO_PHEP_KHI_BO_M = 10.0


def bo_dinh_lat_nguoc(wp, goc=GOC_LAT_NGUOC_DO,
                      lech_cho_phep=LECH_CHO_PHEP_KHI_BO_M, bao_cao=None):
    """Bo cac dinh lam tuyen di qua roi QUAY NGUOC lai (>= `goc`).

    Chi bo khi doan bi cat bo gan nhu NAM TREN doan con lai: do lech ngang
    `d_ngan * sin(180 - goc)` phai <= `lech_cho_phep`. Nho the viec bo dinh
    KHONG the lam tang lech tim duong lan — phan bo di dung bang doan tuyen da
    di qua roi quay lai. Dinh lat nguoc khong thoa dieu kien nay duoc giu lai
    va se roi vao khau bo cua / quay tai cho.

    Lap lai den khi khong con dinh nao — bo mot dinh co the lam dinh ke no tro
    thanh dinh lat nguoc moi. Giu NGUYEN diem dau va diem cuoi (ben do / moc
    ban giao), chi bo dinh TRONG.
    """
    ra = list(wp)
    while len(ra) >= 3:
        my, mx = _m_tren_do(ra[0][0])
        xau = None
        for i in range(1, len(ra) - 1):
            dh = _goc_lech(ra[i - 1], ra[i], ra[i + 1], my, mx)
            if dh < goc:
                continue
            d_ngan = min(_dai(ra[i - 1], ra[i], my, mx),
                         _dai(ra[i], ra[i + 1], my, mx))
            lech = d_ngan * math.sin(math.radians(180.0 - dh))
            if lech > lech_cho_phep:
                continue
            xau = (dh, i, d_ngan, lech)
            break
        if xau is None:
            break
        if bao_cao is not None:
            bao_cao.append({"goc_do": round(xau[0], 1), "chi_so": xau[1],
                            "doan_ngan_m": round(xau[2], 1),
                            "lech_ngang_m": round(xau[3], 2)})
        del ra[xau[1]]
    return ra


# --------------------------------------------------------------- bo cua
def bo_cua(wp, a_ngang_mps2, w_toi_da_do_s=W_TOI_DA_DO_S,
           goc_toi_thieu=GOC_TOI_THIEU_DO, buoc_cung=BUOC_CUNG_DO,
           v_san_kt=V_SAN_KT, bao_cao=None):
    """[(lat, lon, spd_kt)] -> polyline da chen CUNG TRON TIEP TUYEN tai dinh gay.

    Moi dinh co goc doi huong >= `goc_toi_thieu` duoc thay bang mot cung tron
    tiep tuyen voi CA HAI canh: diem vao cung cach dinh `T = R*tan(delta/2)`
    nguoc huong canh vao, diem ra cung cach dinh `T` theo huong canh ra.

    BAN KINH CAN co — hai rang buoc, lay tri LON HON (R cang lon cang muot):
      * `v^2 / a_ngang`  — gia toc ngang khong vuot tri do duoc o cung bo cua
        THAT cua VVLT;
      * `v / w_toi_da`   — tran TOC DO DOI HUONG (w = v/R).
    Ban kinh DUNG DUOC thi bi gioi han boi NGAN SACH TIEP TUYEN: tren moi canh,
    tong hai tiep tuyen cua hai dinh dau-cuoi khong duoc vuot `TY_LE_TIEP_TUYEN`
    nhan cu ly canh (canh DAU/CUOI tuyen duoc dung toi 90 % vi dau kia khong co
    cung nao). Thieu ngan sach thi HA TOC DO:
        v_cung = min(v, sqrt(a_ngang * R), w_toi_da * R), san la `v_san_kt`.

    Dinh van khong dat `w <= w_toi_da` ngay o toc do san (tuc `R` nho hon
    `v_san / w_toi_da` ~ 19,6 m) duoc danh dau `qua_chat` trong `bao_cao` va GIU
    NGUYEN hinh hoc.
    """
    if len(wp) < 3:
        return list(wp)
    w_rad = math.radians(w_toi_da_do_s)
    my, mx = _m_tren_do(wp[0][0])
    n = len(wp)
    d = [_dai(wp[i], wp[i + 1], my, mx) for i in range(n - 1)]

    # --- buoc 1: nhu cau tiep tuyen cua tung dinh (chua xet ngan sach) -------
    dh = [0.0] * n
    T_can = [0.0] * n
    for i in range(1, n - 1):
        if d[i - 1] < 1e-6 or d[i] < 1e-6:
            continue
        g = _goc_lech(wp[i - 1], wp[i], wp[i + 1], my, mx)
        if g < goc_toi_thieu:
            continue
        dh[i] = g
        v_ms = max(float(wp[i][2]), v_san_kt) * KT
        R_can = max((v_ms * v_ms) / a_ngang_mps2, v_ms / w_rad)
        T_can[i] = R_can * math.tan(math.radians(min(g, 179.0) / 2.0))

    # --- buoc 2: chia ngan sach tiep tuyen tren tung canh -------------------
    # Canh dau/cuoi tuyen chi co MOT dinh doi hoi tiep tuyen nen duoc dung toi
    # 90 %; canh giua chia doi theo ty le nhu cau.
    he_so = [1.0] * n
    for j in range(n - 1):
        ta, tb = T_can[j], T_can[j + 1]
        tong = ta + tb
        if tong <= 1e-9:
            continue
        tran = (0.90 if (ta <= 1e-9 or tb <= 1e-9) else TY_LE_TIEP_TUYEN * 2.0) * d[j]
        if tong > tran:
            k = tran / tong
            if ta > 1e-9:
                he_so[j] = min(he_so[j], k)
            if tb > 1e-9:
                he_so[j + 1] = min(he_so[j + 1], k)

    # --- buoc 3: dung cung --------------------------------------------------
    ra = [wp[0]]
    R_toi_thieu = (v_san_kt * KT) / w_rad
    for i in range(1, n - 1):
        a, b, c = wp[i - 1], wp[i], wp[i + 1]
        if dh[i] <= 0.0:
            ra.append(b)
            continue
        d1, d2 = d[i - 1], d[i]
        nua = math.radians(min(dh[i], 179.0) / 2.0)
        tan_nua = math.tan(nua)
        v_kt = float(b[2])
        T = T_can[i] * he_so[i]
        R = T / tan_nua
        v_cua_ms = min(max(v_kt, v_san_kt) * KT,
                       math.sqrt(a_ngang_mps2 * R), w_rad * R)
        v_cua_kt = max(v_cua_ms / KT, v_san_kt)
        # Toc do doi huong DAT DUOC: o dinh thieu ngan sach, `v_cua_kt` bi san
        # 5 kt chan lai nen w = v_san/R vuot tri thiet ke. Van DUNG CUNG — cung
        # ban kinh nho van tot hon han mot dinh gay 90 do; `qua_chat` chi de
        # BAO CAO (va de bo kiem chung biet cho nao sat nguong).
        w_dat = math.degrees(max(v_cua_kt, v_san_kt) * KT / R) if R > 1e-9 else None
        qua_chat = R < R_toi_thieu - 1e-9
        if bao_cao is not None:
            bao_cao.append({
                "goc_do": round(dh[i], 2), "d_vao_m": round(d1, 1),
                "d_ra_m": round(d2, 1), "v_nut_kt": round(v_kt, 1),
                "R_m": round(R, 1), "R_can_m": round(T_can[i] / tan_nua, 1),
                "T_m": round(T, 1), "he_so_ngan_sach": round(he_so[i], 3),
                "v_cung_kt": round(v_cua_kt, 1),
                "w_do_s": None if w_dat is None else round(w_dat, 2),
                "qua_chat": qua_chat})
        if R < 1.0:
            # Duoi 1 m thi cung khong con y nghia hinh hoc — giu dinh gay o toc
            # do san, khau phat lenh se quay tai cho (`chen_quay_tai_cho`).
            ra.append((b[0], b[1], v_san_kt))
            continue
        # diem vao / ra cung
        u1 = ((b[0] - a[0]) * my / d1, (b[1] - a[1]) * mx / d1)
        u2 = ((c[0] - b[0]) * my / d2, (c[1] - b[1]) * mx / d2)
        p_vao = (b[0] - u1[0] * T / my, b[1] - u1[1] * T / mx)
        p_ra = (b[0] + u2[0] * T / my, b[1] + u2[1] * T / mx)
        # tam cung: tu b di theo phan giac vao phia TRONG goc, cu ly R/cos(nua)
        bx, by = u2[0] - u1[0], u2[1] - u1[1]       # (dy, dx) theo thu tu tren
        nb = math.hypot(bx, by)
        if nb < 1e-9:
            ra.append(b)
            continue
        d_tam = R / math.cos(nua)
        tam = (b[0] + (bx / nb) * d_tam / my, b[1] + (by / nb) * d_tam / mx)
        # goc cua p_vao / p_ra quanh tam, chay theo chieu ngan
        g0, g1 = (_goc_quanh(p, tam, my, mx) for p in (p_vao, p_ra))
        dg = (g1 - g0 + math.pi) % (2.0 * math.pi) - math.pi
        n_cung = max(2, int(math.ceil(abs(math.degrees(dg)) / buoc_cung)))
        ra.append((p_vao[0], p_vao[1], v_cua_kt))
        for k in range(1, n_cung):
            g = g0 + dg * k / n_cung
            ra.append((tam[0] + R * math.cos(g) / my,
                       tam[1] + R * math.sin(g) / mx, v_cua_kt))
        ra.append((p_ra[0], p_ra[1], v_cua_kt))
    ra.append(wp[-1])
    # bo diem trung nhau
    gon = [ra[0]]
    for p in ra[1:]:
        if _dai(gon[-1], p, my, mx) >= 0.05:
            gon.append(p)
        else:
            gon[-1] = (gon[-1][0], gon[-1][1], min(gon[-1][2], p[2]))
    return gon


# ------------------------------------------------------- quay tai cho (0 kt)
def _gio(s: str) -> float:
    h, m, sec = s.split(":")
    return int(h) * 3600 + int(m) * 60 + float(sec)


def chen_quay_tai_cho(lenh, fmt_t, w_do_s=W_TOI_DA_DO_S, buoc_do=BUOC_QUAY_DO,
                      bao_cao=None):
    """Chen lenh QUAY MUI TAI CHO vao nhung cho tau DANG DUNG ma huong nhay.

    Cac moc BAN GIAO giua hai pha (day lui -> cho tai B1 -> len CHC; chay xa ->
    lan vao -> cho tai A2 -> cat ngang -> ve ben) la dinh gay nam DUNG tai ranh
    gioi hai chuoi MOVE, nen khong khau bo cua nao cham toi duoc: moi chuoi chi
    bo cua cac dinh TRONG cua no. Nhung tai dung cac moc do tau da DUNG HAN
    (lenh 0 kt) va cho san hang chuc giay, nen quay mui tai cho la dung thuc te
    khai thac — va KHONG lam cham bat ky lenh nao: chuoi quay duoc xep sao cho
    KET THUC ngay truoc lenh ke tiep.

    `lenh` = danh sach dong lenh cua .scn (bat ky thu tu). Tra danh sach MOI
    (da chen), khong sua tai cho.
    """
    moc = []                       # (t, acid, lat, lon, cao, hdg, spd, chi_so)
    for i, ln in enumerate(lenh):
        if ">MOVE " not in ln:
            continue
        t = _gio(ln.split(">", 1)[0])
        arg = ln.split(">MOVE ", 1)[1].split(",")
        if len(arg) < 6:
            continue
        moc.append((t, arg[0], float(arg[1]), float(arg[2]), arg[3],
                    float(arg[4]), float(arg[5]), i))
    theo_tau = {}
    for m in moc:
        theo_tau.setdefault(m[1], []).append(m)

    them = []
    for acid, v in theo_tau.items():
        v.sort(key=lambda m: (m[0], m[7]))
        for i in range(len(v) - 1):
            a, b = v[i], v[i + 1]
            if a[6] > 1e-9:                       # chi quay khi DANG DUNG HAN
                continue
            d = (b[5] - a[5] + 180.0) % 360.0 - 180.0
            dt_cho = b[0] - a[0]
            if abs(d) <= buoc_do or dt_cho <= 0.05:
                continue
            n = max(1, int(math.ceil(abs(d) / buoc_do)))
            can = abs(d) / w_do_s                 # thoi gian can de quay
            if can > dt_cho - 0.05:               # khong du cho -> quay het muc
                can = dt_cho - 0.05
                n = max(1, int(math.floor(can * w_do_s / buoc_do)))
            t_bat_dau = b[0] - 0.05 - can
            for k in range(1, n + 1):
                h = (a[5] + d * k / n) % 360.0
                them.append(
                    f"{fmt_t(t_bat_dau + can * k / n)}>MOVE {acid},"
                    f"{a[2]:.7f},{a[3]:.7f},{a[4]},{h:.1f},0.0")
            if bao_cao is not None:
                bao_cao.append({"tau": acid, "t_s": round(a[0], 2),
                                "hdg_tu": round(a[5], 1), "hdg_den": round(b[5], 1),
                                "d_hdg_do": round(abs(d), 1),
                                "so_lenh_chen": n,
                                "thoi_gian_quay_s": round(can, 2),
                                "w_do_s": round(abs(d) / can, 2) if can > 0 else None,
                                "thoi_gian_cho_s": round(dt_cho, 2)})
    return list(lenh) + them
