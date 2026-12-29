"""Dung chuoi diem bay cho nhanh VVTS cua TSNLT-25-23-48X2 (PTB V4.1 series-9).

Dau vao : tsnlt_48x2_25_23_rules.json
          WebATM/static/data/vatm_kmz/procedures_by_airport/vatm_procedures_VVTS.geojson
Dau ra  : tsnlt_48x2_chains.json

CAU TRUC CHUOI
--------------
ARR: <diem vao STAR> ... <IAF @7000> --mach IAF->IF-- <TS754 +3000>
     --doan tiep can chot-- <TS752 +2000> ... <RW25R> <TS25RTD> <TS25RRO>
DEP: <diem roi dat tren CHC 25L> <... chang SID ... fix cuoi>

BAY CUA ENGINE DA XU LY TUONG MINH (HUONG_DAN_TAO_KICH_BAN.md)
--------------------------------------------------------------
muc 4.3 "Mot phuong thuc trong KMZ co the chua NHIEU PHUONG AN khoi dau thay the
  nhau": MOI SID 25L/R cua V4.1 deu co HAI chang 'Initial climb RWY 25L' va
  'Initial climb RWY 25R'. Noi ca hai thanh mot chuoi se cho tau bay het phuong
  an nay sang phuong an kia. Cau hinh C2 cat canh 25L -> CHI lay nhanh 'RWY 25L'.
  Da kiem chung bang HINH HOC (khong chi bang ten): do do lech vuong goc so voi
  tim keo dai cua tung duong CHC -- xem `kiem_nhanh_chc()`.
muc 4.3 "Chuoi SID bat dau ngoai duong CHC": chang dau cua SID bat dau tai DER,
  tuc DA RA KHOI duong CHC. Phai chen diem ROI DAT nam TRONG pham vi duong CHC
  (cu ly chay da that theo BADA, cao do 35 ft).
muc 4.3 "Waypoint khong co toc do: engine tang toi VMO": DIEN NGUOC de moi
  waypoint deu co CA cao do VA toc do.
muc 4.1 "Tau bay bi xoa khi toi waypoint cuoi" + "waypoint cuoi phai nam xa hon
  su kien cuoi can do": them TS25RTD (cham banh) va TS25RRO (chay xa 1.600 m).
muc 4.1 "Lo trinh chi co DUNG MOT waypoint thi tau KHONG BAO GIO bi xoa": moi
  chuoi deu duoc kiem co >= 2 diem.
muc 4.3 "Mot diem co the mang hai ten khac nhau giua hai nguon": noi chang bang
  TOA DO (nguong 1,0 m), khong noi bang ten.
"""
from __future__ import annotations

import json
import math
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
RULES = os.path.join(HERE, "tsnlt_48x2_25_23_rules.json")
PROC_TS = os.path.join(REPO, "WebATM", "static", "data", "vatm_kmz",
                       "procedures_by_airport", "vatm_procedures_VVTS.geojson")
BADA = os.path.join(REPO, "FTS Server", "bluesky", "resources", "performance", "BADA")
OUT = os.path.join(HERE, "tsnlt_48x2_chains.json")

FT_PER_M = 1.0 / 0.3048
NM_M = 1852.0
IAP = "RNP Z RWY25R"

# --- Nguong / DER duong CHC TSN -------------------------------------------
# Nguong: FTS Server/data/ptb/base/AIRAC-2026-10-29/VVTS.json (nguon AIP AD 2
# VVTS, truong `src` ghi ro trang AD2-VVTS-13-xx). Doi chieu
# runway_centerlines.geojson: lech <= 3 m.
# DER: dau phia Tay cua tim duong CHC trong runway_centerlines.geojson.
THR_25R = [106.663176, 10.824856]
DER_25R = [106.637124, 10.815021]
THR_25L = [106.669531, 10.823714]
DER_25L = [106.63682522, 10.81135885]
HDG_CHC = 249.1                 # course_true cua doan tiep can chot IAP 25R
DAI_CHC_M = 3048.0              # 25L/07R -- chi dung de kiem diem roi dat

# Moc cao do mat dat: 0 ft. KHONG phai lua chon tham my ma la RANG BUOC ENGINE
# (bluesky/traffic/performance/legacy/performance.py::phases() chi vao pha GND
# khi alt <= 1 ft). Giong het nhanh VVLT. Xem can_xac_nhan trong ho so luat.
THR_FT = 0.0
TCH_FT = 50.0                   # SUY DIEN -- tri tieu chuan ICAO cho RNP APCH
GOC_HA_DO = 3.0                 # Bang 41: "6,0 NM / 3,0 do"

TOC_DO_CAO_KT = 250.0           # SUY DIEN: tran 250 kt duoi FL100, ICAO Doc 4444
MOC_CU_LY_NM = (25.0, 15.0)     # chen moc toc do theo cu ly CON LAI doc vet
MOC_TOI_THIEU_NM = 1.0

# --- Tran cao do luong den TSN tren STAR: FL110 ---------------------------
# Bang 38 / P425 cua Thuyet minh: "gioi han cao toi da cua khu cho cua vao la
# FL120"; ca ba cua vao TSN (VAVLA, GUTAX, MOXEB) deu ghi "7000 ft - FL120".
# Bang 39 danh dau BIXEX va ANHOA la "Dung chung - TACH THEO DO CAO" giua TSN va
# LT; Bang 38 cho MOXEB noi ro quy uoc: "7000 ft - FL120 uu tien tau bay ve TSN;
# tu FL130 tro len uu tien tau bay ve LT". P67: "tach theo ... do cao (SID o
# duoi, STAR va khu cho o tren, PHAN CACH TOI THIEU 1000 ft)".
#
# Vi V4.1 da BO khong che +FL130 tren chang dau STAR (chuyen sang thuoc tinh khu
# cho -- xem docs/LT_TSN_V4_1_CHANGELOG_FOR_WEBFTS.md muc 2.1), cao do chang dau
# roi ve z CUA NET VE trong KMZ = 13.000 ft cho CA hai san bay. Do la z cua net
# ve, KHONG phai khong che. De dung o 13.000 ft ca hai ben thi luong den TSN va
# LT bay NGANG NHAU tai BIXEX -- da do duoc: HVN1177T (TSN) x HVN123 (LT) cach
# 2,63 NM voi chenh cao 0 ft luc t = 830 s, la cap MAT PHAN CACH KHAC SAN duy
# nhat trong 5.700 s.
#
# Vi vay: cac diem tren STAR cua TSN KHONG CO khong che duoc KEP XUONG, de
# FL130 lai cho luong LT. Diem CO khong che cong bo (vd ANHOA +FL135 cua
# VEPKI 9F, SAPEN +8000) thi GIU NGUYEN.
#
# CHON FL110 CHU KHONG PHAI FL120 -- DU TRU 2.000 ft:
# Lan dung FL120 (= dung tran cua vao TSN) da do duoc HVN1177T x HVN123 bay
# cach ngang 1,93 NM voi chenh cao DUNG 1.000,0 ft. Ve khai thac thi dat (bang
# dung phan cach toi thieu), nhung DU TRU BANG KHONG: bo phat hien xung dot cua
# chinh engine van ghi cap nay la LOS vi phep so sanh `dalt < ZONEDH` chay tren
# don vi met (304,80000000000018 m so voi 304,8 m) nam dung tren bien. Huong dan
# muc 4.3 da day bai nay: "de du tru 300 ft ve phia trong cua so". FL110 van nam
# TRONG dai cong bo cua cua vao TSN (7000 ft - FL120) nen khong kem can cu hon
# FL120, ma cho 2.000 ft phan cach voi luong LT o FL130.
TRAN_STAR_TSN_FT = 11000.0

# --- NGOAI LE BIXEX 9F: FL130 (chu du an chot 28/12/2026) ------------------
# Kep ca nam STAR ve FL110 da sinh ra MOT xung dot MOI ma lan truoc chua do:
# BIXEX vua la diem RA cua SID BIXEX 9D (+FL110) vua la diem VAO cua STAR
# BIXEX 9F; sau khi kep, CA HAI deu o 11.000 ft va bay NGUOC CHIEU qua cung mot
# fix. Do duoc tren ban 27/12: VJC1378 (di) x HVN1858 (den) cach ngang 3,45 NM
# voi chenh cao 0 ft, keo dai 47 s -- dat neu ap 3 NM, KHONG dat neu ap 5 NM.
#
# Chu du an dinh chinh can cu: SUBRY (gom luong ve TSN) va UNVOR (gom luong ve
# LT) la HAI khu cho TACH BIET, deu +FL130 -- nen de STAR BIXEX 9F o FL130
# KHONG lam hai luong den hai san bay bay ngang nhau, ma lai tach dung 2.000 ft
# khoi luong di qua BIXEX o +FL110.
TRAN_STAR_RIENG_FT = {"BIXEX 9F": 13000.0}



# ----------------------------------------------------------- hinh hoc
def vincenty(a, b):
    """Cu ly WGS-84 giua hai diem [lon, lat], met. MOT cong thuc duy nhat cho
    moi phep do cu ly trong file nay."""
    f = 1.0 / 298.257223563
    A, B = 6378137.0, 6356752.314245
    L = math.radians(b[0] - a[0])
    U1 = math.atan((1 - f) * math.tan(math.radians(a[1])))
    U2 = math.atan((1 - f) * math.tan(math.radians(b[1])))
    sU1, cU1, sU2, cU2 = math.sin(U1), math.cos(U1), math.sin(U2), math.cos(U2)
    lam, lam0, it = L, 2 * math.pi, 0
    while abs(lam - lam0) > 1e-12 and it < 200:
        sl, cl = math.sin(lam), math.cos(lam)
        ss = math.sqrt((cU2 * sl) ** 2 + (cU1 * sU2 - sU1 * cU2 * cl) ** 2)
        if ss == 0.0:
            return 0.0
        cs = sU1 * sU2 + cU1 * cU2 * cl
        sig = math.atan2(ss, cs)
        sa = cU1 * cU2 * sl / ss
        c2 = 1 - sa * sa
        c2m = cs - 2 * sU1 * sU2 / c2 if c2 != 0 else 0.0
        C = f / 16 * c2 * (4 + f * (4 - 3 * c2))
        lam0 = lam
        lam = L + (1 - C) * f * sa * (
            sig + C * ss * (c2m + C * cs * (-1 + 2 * c2m * c2m)))
        it += 1
    u2 = c2 * (A * A - B * B) / (B * B)
    Ac = 1 + u2 / 16384 * (4096 + u2 * (-768 + u2 * (320 - 175 * u2)))
    Bc = u2 / 1024 * (256 + u2 * (-128 + u2 * (74 - 47 * u2)))
    dsig = Bc * ss * (c2m + Bc / 4 * (cs * (-1 + 2 * c2m * c2m) - Bc / 6 * c2m
                      * (-3 + 4 * ss * ss) * (-3 + 4 * c2m * c2m)))
    return B * Ac * (sig - dsig)


def brg(a, b):
    p1, p2 = math.radians(a[1]), math.radians(b[1])
    dl = math.radians(b[0] - a[0])
    y = math.sin(dl) * math.cos(p2)
    x = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    return (math.degrees(math.atan2(y, x)) + 360.0) % 360.0


def diem_xa(a, d_m, bearing):
    R = 6371000.0
    p1, l1, th = math.radians(a[1]), math.radians(a[0]), math.radians(bearing)
    p2 = math.asin(math.sin(p1) * math.cos(d_m / R)
                   + math.cos(p1) * math.sin(d_m / R) * math.cos(th))
    l2 = l1 + math.atan2(math.sin(th) * math.sin(d_m / R) * math.cos(p1),
                         math.cos(d_m / R) - math.sin(p1) * math.sin(p2))
    return [math.degrees(l2), math.degrees(p2)]


def lech_tim(p, thr, der):
    """Do lech VUONG GOC cua p so voi tim keo dai thr->der, met."""
    co = math.cos(math.radians(thr[1]))
    ax = (der[0] - thr[0]) * 111320.0 * co
    ay = (der[1] - thr[1]) * 111132.0
    px = (p[0] - thr[0]) * 111320.0 * co
    py = (p[1] - thr[1]) * 111132.0
    L = math.hypot(ax, ay)
    return abs(px * ay - py * ax) / L


# ----------------------------------------------------------- doc PTB
def alt_ft(raw):
    """'+FL130' -> 13000 | '@7000' -> 7000 | '-5000/+4000' -> 4000 (bien DUOI)."""
    if raw in (None, "", "None"):
        return None
    s = str(raw).strip()
    if "/" in s:
        # BETWEEN: '-5000/+4000' = duoi 5000 VA tren 4000 -> lay bien DUOI
        # (4000) lam muc tieu: day la tri tau PHAI dat, bien tren chi la tran.
        for phan in s.split("/"):
            if phan.strip().startswith("+"):
                s = phan.strip()
                break
        else:
            s = s.split("/")[0]
    s = s.lstrip("+-@").strip()
    if s.upper().startswith("FL"):
        return float(s[2:]) * 100.0
    return float(s)


def spd_kt(raw):
    if raw in (None, "", "None"):
        return None
    return float(str(raw).lstrip("+-@").strip())


# --- Cung luon ve trong KMZ: PHAI giu cac dinh trung gian ------------------
# BAY DA TRA GIA (28/12/2026). Chang 'Initial climb RWY 25L -> TS910' cua
# PATMA 9D va BIXEX 9D KHONG phai duong thang: no la mot CUNG LUON duoc ve bang
# 79 diem, mach dai 25,98 NM so voi 14,21 NM duong thang hai dau (ti le 1,83).
# Lay `co[-1]` lam waypoint duy nhat thi cung bien thanh mot GAP KHUC 160,03 do
# ngay tai diem "muc cao +3000 ft".
#
# Hau qua do duoc tren chinh engine: LNAV chuyen fix TRUOC khi toi noi mot cu ly
#     turndist = R x tan(delta/2)      (activewpdata.py:173)
# va KHONG co tran -- du chu thich dong 84 cua chinh ham do ghi "but max 4 times
# radius", tran ay chua bao gio duoc cai. Voi delta = 160,03 do thi
# tan(80,02) = 5,68; con `ap.bankdef` bi bang pha BADA GHI DE TAI CHO ve 15 do
# trong pha cat canh (performance.py:133 + traffic.py:159 bphase[0]), nen
# R = (140 kt)^2 / (g x tan 15) = 1.979 m va turndist = 11.241 m = 6,07 NM.
# Do duoc: 15/19 chuyen di cua TSN re 160 do ngay o 1.072-1.377 ft, chi
# 3,9-4,9 NM sau khi roi dat, KHONG BAO GIO toi diem +3000 ft (o 10,85 NM), roi
# bay thang TS910 -- tuc cat nguoc TRO LAI qua san bay thay vi vong phia tay.
#
# Phep kiem "cao do don dieu khong giam" cua muc 4.3 KHONG bat duoc loi nay
# (35 -> 3000 -> 4272 -> 6000 -> 29000 deu tang). Phep kiem re tien dung la
# TI LE MACH/THANG cua tung chang.
TI_LE_CUNG = 1.03        # mach/thang vuot tri nay => chang la CUNG, phai giu dinh
BUOC_CUNG_NM = 1.0       # cu ly toi thieu giua hai dinh giu lai
BUOC_CUNG_DO = 15.0      # goc doi huong toi da giua hai dinh giu lai

# --- Gradient thiet ke phuong thuc (PDG) toi thieu 3,3 % ------------------
# ICAO Doc 8168 (PANS-OPS) Vol II, muc 2.2: PDG danh dinh 3,3 % tinh TU DER o
# 5 m (16 ft) tren cao do DER. Nguoi danh gia 28/12/2026 phat hien cao do TS900
# cua NIXIV/DADEM/POTIX 9C KHONG dat tri nay, va phat hien do DUNG: cao do ay
# khong phai khong che cong bo ma la z CUA NET VE trong KMZ -- cung diem TS900
# mang 473 ft tren NIXIV 9C nhung 911 ft tren DADEM/POTIX 9C, tu no da cho thay
# day la so lieu ve, khong phai so lieu phuong thuc.
#
# Chu du an chot 28/12/2026: NANG cac diem KHONG CO khong che cong bo len dung
# PDG 3,3 %, gan can_xac_nhan: true, cho toi khi tra duoc bang ma hoa PTB.
#
# PDG CHI ap dung tu DER toi diem CO khong che cong bo dau tien. Sau diem do
# phuong thuc da duoc phep bay bang theo tri cong bo, ap 3,3 % tiep la sai
# (vi du cung luon cua PATMA 9D o 4.272 ft tai 25 NM -- dung sau khong che
# "+3000", khong phai doan leo ban dau).
PDG_PHAN_TRAM = 3.3
PDG_FT_TREN_NM = 200.0          # 3,3 % ~ 200 ft/NM
PDG_GOC_FT = 16.0               # 5 m tren cao do DER


def phuong_vi(a, b):
    """Phuong vi dau (do) tu [lon, lat] a toi b."""
    p1, p2 = math.radians(a[1]), math.radians(b[1])
    dl = math.radians(b[0] - a[0])
    y = math.sin(dl) * math.cos(p2)
    x = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    return math.degrees(math.atan2(y, x)) % 360.0


def lech_goc(a, b):
    """Do lech huong tuyet doi giua hai phuong vi, 0..180 do."""
    return abs((a - b + 180.0) % 360.0 - 180.0)


def la_cung(co):
    """Chang nay co phai CUNG LUON khong? Tra (bool, ti_le mach/thang)."""
    if len(co) < 3:
        return False, 1.0
    mach = sum(vincenty(co[i], co[i + 1]) for i in range(len(co) - 1))
    thang = vincenty(co[0], co[-1])
    if thang < 1.0:
        return False, 1.0
    return (mach / thang) > TI_LE_CUNG, mach / thang


def dinh_cung(co):
    """Chi so cac dinh TRUNG GIAN phai giu de khong mat hinh dang cung luon.

    Giu THUA dinh cung hai: `reached()` chuyen fix khi fix nam trong 4 giay bay
    (activewpdata.py:96) nen waypoint qua day se bi engine bo qua. Giu THIEU
    dinh thi cung thanh gap khuc. Quy tac: giu mot dinh moi khi DA DI
    >= BUOC_CUNG_NM hoac DA DOI HUONG >= BUOC_CUNG_DO so voi dinh giu truoc do.
    Diem cuoi KHONG nam trong ket qua -- no do chinh `chuoi_dep` them vao.
    """
    giu = []
    moc = 0                                     # dinh giu gan nhat
    for j in range(1, len(co) - 1):
        d = sum(vincenty(co[k], co[k + 1]) for k in range(moc, j))
        goc = lech_goc(phuong_vi(co[moc], co[moc + 1]), phuong_vi(co[j], co[j + 1]))
        if d >= BUOC_CUNG_NM * NM_M or goc >= BUOC_CUNG_DO:
            giu.append(j)
            moc = j
    return giu


def chang_cua(proc, ten_pt, loc_segment=None, bo_segment=None):
    """Cac chang cua mot phuong thuc, giu nguyen thu tu serial."""
    out = []
    for f in proc["features"]:
        pr = f["properties"]
        if pr.get("procedure_name") != ten_pt:
            continue
        seg = str(pr.get("segment", ""))
        if loc_segment and loc_segment not in seg:
            continue
        if bo_segment and any(b in seg for b in bo_segment):
            continue
        co = f["geometry"]["coordinates"]
        if f["geometry"]["type"] == "MultiLineString":
            co = co[0]
        out.append((pr, co))
    out.sort(key=lambda z: str(z[0].get("serial")))
    return out


def _alt_chang(pr, co, lay_dau=False):
    """Cao do mot dau chang: uu tien bang ma hoa, neu khong co thi lay z cua
    chinh duong 3D trong KMZ (van la so lieu cong bo, KHONG phai bia)."""
    raw = pr.get("start_alt_raw") if lay_dau else pr.get("alt_raw")
    a = alt_ft(raw)
    if a is not None:
        return a, f"bang ma hoa ({raw})"
    p = co[0] if lay_dau else co[-1]
    if len(p) >= 3 and p[2] is not None:
        return round(p[2] * FT_PER_M, 0), "duong 3D KMZ (khong co khong che)"
    raise SystemExit(f"[LOI] chang toi {pr.get('end_fix')} khong co cao do o ca hai nguon")


_BADA_TO = json.load(open(os.path.join(HERE, "tsn48_bada_toc_do_cat_canh.json"),
                          encoding="utf-8"))


def toc_do_cat_canh(loai):
    """Toc do roi dat (kt) = 1,2 x Vstall(TO) + 5, trich tu BADA .OPF.

    Dung LAI tsn48_bada_toc_do_cat_canh.json -- bang da trich tu cac tep .OPF va
    da duoc kiem chung cung kich ban VVTS-48F tren chinh duong CHC 25L nay. Dat
    tay hai tri tron 160/180 kt lech toi 41 kt so voi BADA (bay muc 4.3).
    """
    if loai not in _BADA_TO:
        raise SystemExit(f"[LOI] khong co toc do cat canh BADA cho {loai} -- "
                         f"bo sung vao tsn48_bada_toc_do_cat_canh.json "
                         f"(doi chieu SYNONYM.NEW truoc)")
    return float(_BADA_TO[loai]["v_cat_canh_kt"])


def tach_tim_chc_m():
    """Khoang cach VUONG GOC giua hai tim duong CHC 25L/25R, met.

    KHONG dung cu ly nguong-nguong: hai nguong lech nhau CA theo chieu doc
    (so le) nen cu ly thang giua chung (706 m) khong phai cu ly tach tim.
    """
    return (lech_tim(THR_25L, THR_25R, DER_25R) + lech_tim(DER_25L, THR_25R, DER_25R)) / 2.0


# ----------------------------------------------------------- chuoi ARR
def kiem_nhanh_chc(co):
    """Nhanh 'Initial climb' nay thuoc duong CHC nao? Tra ('25L'|'25R', lech_m).

    Khong tin ten segment: do DO LECH VUONG GOC cua diem dau so voi tim keo dai
    cua tung duong CHC (bay muc 4.3 -- TS612/TS614 cua BIXEX 5C).
    """
    p = co[0]
    l_l = lech_tim(p, THR_25L, DER_25L)
    l_r = lech_tim(p, THR_25R, DER_25R)
    return ("25L", l_l) if l_l < l_r else ("25R", l_r)


def chuoi_arr(proc, star, iaf, segment, toc_do):
    """Chuoi diem bay <diem vao STAR> -> TS754 -> cham banh -> chay xa.

    Tra (diem, i_if). `rem_nm` = cu ly CON LAI DOC THEO VET BAY toi nguong 25R
    (khong phai cu ly duong chim bay) -- bac thang toc do phai dung tri nay.
    """
    vet = []

    def noi_vet(poly):
        for p in poly:
            if vet and vincenty(vet[-1], p) < 1.0:
                continue
            vet.append([p[0], p[1]])
        return len(vet) - 1

    # ---- STAR
    legs = chang_cua(proc, star)
    if not legs:
        raise SystemExit(f"[LOI] khong thay chang nao cua STAR {star}")
    a0, s0 = _alt_chang(legs[0][0], legs[0][1], lay_dau=True)
    vet.append([legs[0][1][0][0], legs[0][1][0][1]])
    diem = [{"ten": None, "lon": vet[0][0], "lat": vet[0][1], "alt_ft": a0,
             "spd_kt": None, "nguon": f"STAR {star} diem vao -- {s0}", "ivet": 0}]
    for pr, co in legs:
        a, s = _alt_chang(pr, co)
        iv = noi_vet(co)
        diem.append({"ten": pr.get("end_fix"), "lon": co[-1][0], "lat": co[-1][1],
                     "alt_ft": a, "spd_kt": spd_kt(pr.get("speed_raw")),
                     "nguon": f"STAR {star} -- {s}", "ivet": iv})
    # KEP ve FL120 cac diem KHONG CO khong che cong bo (tach do cao voi luong
    # den LT o BIXEX/ANHOA -- xem TRAN_STAR_TSN_FT). Diem co khong che thi GIU.
    tran = TRAN_STAR_RIENG_FT.get(star, TRAN_STAR_TSN_FT)
    kep = []
    for x in diem:
        if "khong co khong che" in x["nguon"] and x["alt_ft"] > tran:
            kep.append((x["ten"], x["alt_ft"]))
            x["alt_ft"] = tran
            x["nguon"] += (f" (KEP ve FL{tran / 100:.0f} -- xem TRAN_STAR_TSN_FT / "
                           f"TRAN_STAR_RIENG_FT)")

    # KHONG de tau LEO o chang dau (giong gia dinh C cua nhanh VVLT).
    leo = None
    if diem[0]["alt_ft"] < diem[1]["alt_ft"]:
        leo = (diem[0]["alt_ft"], diem[1]["alt_ft"])
        diem[0]["alt_ft"] = diem[1]["alt_ft"]
        diem[0]["nguon"] += f" (KEP len {diem[1]['alt_ft']:.0f} ft, tranh leo)"
    if diem[-1]["ten"] != iaf:
        raise SystemExit(f"[LOI] STAR {star} ket thuc tai {diem[-1]['ten']}, cho doi {iaf}")

    # ---- mach IAF -> IF (Bang 42a)
    tr = chang_cua(proc, IAP, segment)
    if not tr:
        raise SystemExit(f"[LOI] khong thay mach '{segment}' cua {IAP}")
    for pr, co in tr:
        a, s = _alt_chang(pr, co)
        iv = noi_vet(co)
        diem.append({"ten": pr.get("end_fix"), "lon": co[-1][0], "lat": co[-1][1],
                     "alt_ft": a, "spd_kt": spd_kt(pr.get("speed_raw")),
                     "nguon": f"IAP {segment} -- {s}", "ivet": iv})
    if diem[-1]["ten"] != "TS754":
        raise SystemExit(f"[LOI] mach '{segment}' ket thuc tai {diem[-1]['ten']}, cho TS754")
    i_if = len(diem) - 1

    # ---- doan tiep can chot: GIU hinh hoc ngang cong bo, DUNG LAI cao do
    # tren goc 3,0 do / TCH 50 ft (khong che '@280' cua KMZ la DA/OCA -- xem
    # can_xac_nhan trong ho so luat).
    fin = chang_cua(proc, IAP, "Final approach")
    pr0, co0 = fin[0]                                   # TS754 -> TS752
    a, s = _alt_chang(pr0, co0)
    iv = noi_vet(co0)
    diem.append({"ten": pr0.get("end_fix"), "lon": co0[-1][0], "lat": co0[-1][1],
                 "alt_ft": a, "spd_kt": spd_kt(pr0.get("speed_raw")),
                 "nguon": f"IAP final -- {s}", "ivet": iv})
    pr1, co1 = fin[1]                                   # TS752 -> RW25R
    goc = math.radians(GOC_HA_DO)
    for p in co1[1:]:
        iv = noi_vet([p])
        d = vincenty(p, THR_25R)
        diem.append({"ten": "RW25R" if d < 30.0 else None, "lon": p[0], "lat": p[1],
                     "alt_ft": round(THR_FT + TCH_FT + d * math.tan(goc) * FT_PER_M, 0),
                     "spd_kt": None,
                     "nguon": "IAP final (cao do dung lai tren 3,0 do -- SUY DIEN)",
                     "ivet": iv})
    # cham banh + chay xa (bay muc 4.1: waypoint cuoi phai xa hon su kien cuoi)
    for ten, dd in (("TS25RTD", 400.0), ("TS25RRO", 1600.0)):
        q = diem_xa(THR_25R, dd, HDG_CHC)
        diem.append({"ten": ten, "lon": q[0], "lat": q[1], "alt_ft": THR_FT,
                     "spd_kt": None, "nguon": "diem sau nguong (mau TSTD/TSRO)",
                     "ivet": None})

    # ---- cu ly con lai doc vet
    cum = [0.0]
    for j in range(1, len(vet)):
        cum.append(cum[-1] + vincenty(vet[j - 1], vet[j]))
    tong = cum[-1]
    rem_vet = [(tong - c) / NM_M for c in cum]
    for x in diem:
        x["d_thr_nm"] = vincenty([x["lon"], x["lat"]], THR_25R) / NM_M
        x["rem_nm"] = rem_vet[x["ivet"]] if x["ivet"] is not None else -x["d_thr_nm"]

    diem, i_if = chen_moc(diem, i_if, vet, cum, rem_vet)
    gan_toc_do(diem, i_if, toc_do)
    return diem, i_if, leo, kep


def chen_moc(diem, i_if, vet, cum, rem_vet):
    """Chen diem tai cac moc MOC_CU_LY_NM cu ly CON LAI, NAM TREN vet cong bo.

    Ly do (bay muc 4.3): engine bat dau doi toc do TRUOC fix mot cu ly theo
    `distaccel`. Mach VAVLA -> IF chi co MOT chang 12 NM nen khong co fix nao
    de dat moc giam toc.
    """
    them = []
    for moc in MOC_CU_LY_NM:
        if any(abs(x["rem_nm"] - moc) < MOC_TOI_THIEU_NM for x in diem
               if x["ivet"] is not None):
            continue
        j = next((k for k in range(1, len(vet)) if rem_vet[k] <= moc), None)
        if j is None or rem_vet[0] < moc:
            continue
        f = (rem_vet[j - 1] - moc) / (rem_vet[j - 1] - rem_vet[j])
        p = [vet[j - 1][0] + (vet[j][0] - vet[j - 1][0]) * f,
             vet[j - 1][1] + (vet[j][1] - vet[j - 1][1]) * f]
        # cao do: noi suy TUYEN TINH theo cu ly tich luy giua hai diem co cao do
        truoc = max((x for x in diem if x["ivet"] is not None and x["ivet"] < j),
                    key=lambda x: x["ivet"], default=None)
        sau = min((x for x in diem if x["ivet"] is not None and x["ivet"] >= j),
                  key=lambda x: x["ivet"], default=None)
        if truoc is None or sau is None or sau["ivet"] == truoc["ivet"]:
            continue
        g = ((cum[j] - cum[truoc["ivet"]]) / (cum[sau["ivet"]] - cum[truoc["ivet"]]))
        them.append({"ten": None, "lon": p[0], "lat": p[1],
                     "alt_ft": round(truoc["alt_ft"] + (sau["alt_ft"] - truoc["alt_ft"]) * g, 0),
                     "spd_kt": None, "nguon": f"moc toc do {moc:.0f} NM (noi suy tren vet)",
                     "ivet": j, "d_thr_nm": vincenty(p, THR_25R) / NM_M, "rem_nm": moc})
    if not them:
        return diem, i_if
    ra = sorted(diem + them, key=lambda x: (x["ivet"] if x["ivet"] is not None else 10 ** 9))
    return ra, next(k for k, x in enumerate(ra) if x["ten"] == "TS754")


def gan_toc_do(diem, i_if, toc_do):
    """Bac thang toc do theo cu ly CON LAI doc vet (quy dinh 3.10.2).

    `toc_do` = {g10, g6, g5, thr} rieng tung chuyen, lay nguyen tu
    vvts_48f_rules.json (da dung quy dinh 3.10.2, co bien thien theo loai tau).
    """
    for x in diem:
        if x["spd_kt"] is not None:        # giu khong che cua bang ma hoa
            continue
        r = x["rem_nm"]
        if r >= 25.0:
            x["spd_kt"] = TOC_DO_CAO_KT
        elif r >= 10.0:
            x["spd_kt"] = float(toc_do["g10"])
        elif r >= 5.0:
            x["spd_kt"] = float(toc_do["g6"] if r >= 6.0 else toc_do["g5"])
        elif r >= 0.0:
            x["spd_kt"] = float(toc_do["thr"])
        else:
            x["spd_kt"] = float(toc_do["thr"])
    # DIEN NGUOC: khong waypoint nao duoc thieu cao do/toc do (bay VMO)
    for x in diem:
        if x["alt_ft"] is None or x["spd_kt"] is None:
            raise SystemExit(f"[LOI] waypoint thieu alt/spd: {x}")


# ----------------------------------------------------------- chuoi DEP
def chuoi_dep(proc, sid, loai):
    """Chuoi <diem roi dat tren 25L> -> cac fix cua SID.

    Chi lay nhanh 'Initial climb RWY 25L' (cau hinh C2 cat canh 25L) -- xem
    `kiem_nhanh_chc`. Cu ly chay da va toc do roi dat lay tu BADA Vstall(TO):
    lich toc do cat canh jet 1,2 x Vstall(TO) + 5 kt (bay muc 4.3).
    """
    legs_all = chang_cua(proc, sid)
    # phan loai nhanh khoi dau theo HINH HOC
    nhanh, than = [], []
    for pr, co in legs_all:
        seg = str(pr.get("segment", ""))
        if "Initial climb RWY 25" in seg:
            nhanh.append((pr, co, *kiem_nhanh_chc(co)))
        else:
            than.append((pr, co))
    giu = [(pr, co) for pr, co, chc, _ in nhanh if chc == "25L"]
    bo = [(str(pr.get("segment")), round(l, 1)) for pr, co, chc, l in nhanh if chc != "25L"]
    if not giu:
        raise SystemExit(f"[LOI] SID {sid} khong co nhanh khoi dau 25L")
    legs = giu + than
    legs.sort(key=lambda z: str(z[0].get("serial")))

    v_cat = toc_do_cat_canh(loai)
    # cu ly chay da: lay theo `chay_da_m` cua VVTS-48F (2.222 m) -- da hieu
    # chuan va kiem chung tren chinh duong CHC 25L nay.
    lift = diem_xa(THR_25L, 2222.0, HDG_CHC)
    if vincenty(lift, THR_25L) > DAI_CHC_M:
        raise SystemExit(f"[LOI] diem roi dat ra ngoai duong CHC 25L")
    diem = [{"ten": "TS25LLIFT", "lon": lift[0], "lat": lift[1], "alt_ft": 35.0,
             "spd_kt": round(v_cat, 0),
             "nguon": "diem roi dat tren CHC 25L (BADA 1,2 x Vstall(TO) + 5 kt)"}]
    cung = []
    for pr, co in legs:
        a, s = _alt_chang(pr, co)
        ten = pr.get("end_fix")
        if not ten:
            ten = str(pr.get("segment", "")).split("/")[-1].strip() or None
        v = spd_kt(pr.get("speed_raw"))
        # CUNG LUON: giu cac dinh trung gian truoc khi them diem cuoi chang.
        # Cao do lay tu CHINH z cua duong 3D (cung nguon voi `_alt_chang`); neu
        # dinh khong co z thi noi suy tuyen tinh theo cu ly doc mach.
        co_cung, ti_le = la_cung(co)
        if co_cung:
            idx = dinh_cung(co)
            a_dau = diem[-1]["alt_ft"]
            tong = sum(vincenty(co[k], co[k + 1]) for k in range(len(co) - 1))
            for j in idx:
                p = co[j]
                if len(p) >= 3 and p[2] is not None:
                    aj = round(p[2] * FT_PER_M, 0)
                else:
                    d = sum(vincenty(co[k], co[k + 1]) for k in range(j))
                    aj = round(a_dau + (a - a_dau) * (d / tong), 0)
                diem.append({"ten": None, "lon": p[0], "lat": p[1], "alt_ft": aj,
                             "spd_kt": v, "dinh_cung": True,
                             "nguon": f"SID {sid} -- dinh cung luon {j}/{len(co) - 1} "
                                      f"cua chang toi {ten} (z duong 3D KMZ)"})
            cung.append({"chang": ten, "so_diem_kmz": len(co),
                         "ti_le_mach_tren_thang": round(ti_le, 3),
                         "so_dinh_giu": len(idx)})
        diem.append({"ten": ten, "lon": co[-1][0], "lat": co[-1][1], "alt_ft": a,
                     "spd_kt": v,
                     "nguon": f"SID {sid} -- {s}"})
    # NANG cac diem KHONG CO khong che cong bo len dung PDG 3,3 % tu DER. Dung
    # NGAY TRUOC diem co khong che cong bo dau tien (xem PDG_PHAN_TRAM).
    i_cong_bo = next((k for k, x in enumerate(diem)
                      if k > 0 and "bang ma hoa" in x["nguon"]), len(diem))
    pdg = []
    for x in diem[1:i_cong_bo]:
        if "khong co khong che" not in x["nguon"]:
            continue
        d_nm = vincenty([x["lon"], x["lat"]], DER_25L) / NM_M
        can = round(PDG_GOC_FT + PDG_FT_TREN_NM * d_nm, 0)
        if x["alt_ft"] < can:
            pdg.append({"diem": x["ten"], "cu_ly_tu_DER_nm": round(d_nm, 2),
                        "z_duong_ve_ft": x["alt_ft"], "pdg_3_3_ft": can,
                        "thieu_ft": round(can - x["alt_ft"], 0)})
            x["alt_ft"] = can
            x["nguon"] = (f"PDG 3,3 % tu DER 25L ({d_nm:.2f} NM) -- SUY DIEN, "
                          f"thay cho z duong ve KMZ {pdg[-1]['z_duong_ve_ft']:.0f} ft "
                          f"(khong phai khong che cong bo)")
            x["can_xac_nhan"] = True

    # DIEN NGUOC toc do: giu gioi han gan nhat da biet, mac dinh 250 kt duoi
    # FL100 / khong gioi han o tren (bay VMO -> phai co gia tri)
    sau = None
    for x in reversed(diem):
        if x["spd_kt"] is None:
            x["spd_kt"] = sau if sau is not None else TOC_DO_CAO_KT
            x["ke_thua_spd"] = True
        sau = x["spd_kt"]
    # kiem cao do DON DIEU KHONG GIAM (phep kiem re tien cua muc 4.3)
    vi_pham = [(diem[k - 1]["ten"], diem[k]["ten"], diem[k - 1]["alt_ft"], diem[k]["alt_ft"])
               for k in range(1, len(diem)) if diem[k]["alt_ft"] < diem[k - 1]["alt_ft"]]
    if len(diem) < 2:
        raise SystemExit(f"[LOI] SID {sid} chi co {len(diem)} diem (bay lo trinh 1 waypoint)")
    # kiem GOC RE giua hai chang lien tiep -- phep kiem re tien bat cung luon bi
    # nen. Tren 120 do thi turndist = R x tan(goc/2) vuot 1,7 lan ban kinh vong
    # va engine cat goc tu rat xa; tren 90 do da dang ngo.
    goc_max = 0.0
    for k in range(1, len(diem) - 1):
        a1 = phuong_vi([diem[k - 1]["lon"], diem[k - 1]["lat"]], [diem[k]["lon"], diem[k]["lat"]])
        a2 = phuong_vi([diem[k]["lon"], diem[k]["lat"]], [diem[k + 1]["lon"], diem[k + 1]["lat"]])
        goc_max = max(goc_max, lech_goc(a1, a2))
    return diem, bo, vi_pham, v_cat, cung, round(goc_max, 1), pdg


# ----------------------------------------------------------------- main
def main():
    r = json.load(open(RULES, encoding="utf-8"))
    proc = json.load(open(PROC_TS, encoding="utf-8"))
    arr = [c for c in r["chuyen_bay_vvts"] if c["loai"] == "ARR"]
    dep = [c for c in r["chuyen_bay_vvts"] if c["loai"] == "DEP"]

    # kiem moc hinh hoc truoc khi dung chuoi: tach tim hai duong CHC phai khop
    # tri cong bo 365 m (Thuyet minh P106: "Hai duong CHC cach tim khoang 365 m,
    # khong du tieu chuan khai thac doc lap dong thoi").
    tach = tach_tim_chc_m()
    print(f"Kiem moc: tach tim 25L <-> 25R = {tach:.1f} m (cong bo 365 m, "
          f"lech {abs(tach - 365.0):.1f} m)")
    if abs(tach - 365.0) > 25.0:
        raise SystemExit(f"[LOI] tach tim {tach:.1f} m lech qua xa tri cong bo 365 m")

    out = {"ten": r["ten"], "nguon": r["nguon"], "arr": {}, "dep": {}, "canh_bao": []}

    # ---- ARR: moi CHUYEN mot chuoi rieng (toc do tiep can khac nhau)
    for a in arr:
        diem, i_if, leo, kep = chuoi_arr(proc, a["star"], a["iaf"], a["mach_iaf_if"],
                                         a["toc_do_tiep_can"])
        out["arr"][a["callsign"]] = {
            "star": a["star"], "iaf": a["iaf"], "mach": a["mach_iaf_if"],
            "aircraft_type": a["aircraft_type"], "i_TS754": i_if,
            "so_diem": len(diem), "diem": diem,
            "cu_ly_vao_toi_TS754_nm": round(diem[0]["rem_nm"] - diem[i_if]["rem_nm"], 3),
            "cu_ly_TS754_toi_nguong_nm": round(diem[i_if]["rem_nm"], 3),
            "da_kep_cao_do": kep,
        }
        if leo:
            out["canh_bao"].append(
                f"{a['callsign']} STAR {a['star']}: diem vao {leo[0]:.0f} ft thap hon "
                f"fix ke {leo[1]:.0f} ft -> da KEP len de tranh leo tren STAR")

    # ---- DEP: moi PHUONG THUC + loai tau bay mot chuoi
    for d in dep:
        khoa = f"{d['sid']}|{d['aircraft_type']}"
        if khoa in out["dep"]:
            continue
        diem, bo, vi_pham, v_cat, cung, goc_max, pdg = chuoi_dep(
            proc, d["sid"], d["aircraft_type"])
        out["dep"][khoa] = {
            "sid": d["sid"], "aircraft_type": d["aircraft_type"],
            "v_cat_canh_kt": round(v_cat, 1), "so_diem": len(diem), "diem": diem,
            "nhanh_khoi_dau_da_bo": bo,
            "cung_luon_da_giu_dinh": cung,
            "goc_re_lon_nhat_do": goc_max,
            "da_nang_theo_PDG_3_3": pdg,
        }
        for z in pdg:
            out["canh_bao"].append(
                f"{d['sid']}: {z['diem']} o {z['cu_ly_tu_DER_nm']:.2f} NM tu DER chi co "
                f"{z['z_duong_ve_ft']:.0f} ft tren duong ve KMZ, thieu {z['thieu_ft']:.0f} ft "
                f"so voi PDG 3,3 % -> DA NANG len {z['pdg_3_3_ft']:.0f} ft (can_xac_nhan)")
        if vi_pham:
            out["canh_bao"].append(f"{d['sid']}: cao do GIAM tren SID {vi_pham}")
        if goc_max > 120.0:
            out["canh_bao"].append(
                f"{d['sid']}: goc re {goc_max:.0f} do giua hai chang lien tiep -- "
                f"engine se cat goc tu R x tan({goc_max / 2:.0f} do) = "
                f"{math.tan(math.radians(goc_max / 2)):.1f} lan ban kinh vong. "
                f"Nhieu kha nang mot CUNG LUON cua KMZ bi nen thanh mot diem.")

    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    print(f"\nDa ghi {os.path.basename(OUT)}: {len(out['arr'])} chuoi ARR, "
          f"{len(out['dep'])} chuoi DEP")
    print("\n--- ARR (mau theo STAR) ---")
    da = set()
    for cs, v in out["arr"].items():
        if v["star"] in da:
            continue
        da.add(v["star"])
        print(f"  {v['star']:9s} {v['iaf']:6s} -> {v['mach']:28s} "
              f"{v['so_diem']:3d} diem | vao->TS754 {v['cu_ly_vao_toi_TS754_nm']:7.2f} NM "
              f"| TS754->nguong {v['cu_ly_TS754_toi_nguong_nm']:5.2f} NM")
    print("\n--- DEP ---")
    for k, v in sorted(out["dep"].items()):
        print(f"  {v['sid']:9s} {v['aircraft_type']:5s} v_cat {v['v_cat_canh_kt']:5.1f} kt | "
              f"{v['so_diem']:3d} diem | goc re max {v['goc_re_lon_nhat_do']:5.1f} do | "
              f"cung {v['cung_luon_da_giu_dinh']} | bo nhanh {v['nhanh_khoi_dau_da_bo']}")
    if out["canh_bao"]:
        print("\n--- CANH BAO ---")
        for c in out["canh_bao"]:
            print("  !", c)


if __name__ == "__main__":
    main()
