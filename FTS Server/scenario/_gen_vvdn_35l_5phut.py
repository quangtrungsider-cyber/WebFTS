"""VVDN-35L-ONLY-60MIN-5PHUT -- 26 chuyen bay that, chi dung duong CHC 35L.

Yeu cau nguoi dung (2026-12-05): tuong tu kich ban gian cach 4 phut
(VVDN-35L-ONLY-60MIN) nhung
  - callsign, loai tau bay, SID, STAR theo bang gio bay that (26 chuyen);
  - gian cach 5 phut tai CADAS; hai tau cat canh lien tiep cach nhau 5 phut.
Sua theo y kien nguoi dung (2026-12-05, lan 2): tau den DAU TIEN xuat hien tai
CADAS; moi tau sau xuat hien tren STAR cua no, tai diem cach CADAS dung mot gian
cach thoi gian bay (xuat hien dung luc tau truoc qua CADAS) -- xem diem_xuat_hien().
Cung generator nay sinh ban 4,3 phut (--rules=vvdn_35l_60min_4p3phut_rules.json):
moi gian cach doc tu file quy tac.

Khac kich ban 4 phut o cho KHONG con "cap" den-di: thu tu tren 35L la thu tu
trong bang (den, di, den, di, ... , di, di, di). Ca hai gian cach deu co dinh,
nen moc chay da cua tau di khong con tinh tu tau den truoc no ma tu MOT moc
chung cho ca day tau di; dieu kien nghiep vu (chay da sau khi duoi tau den
vuot moc thoat ly + 30 s, tau den sau chi qua nguong khi tau di da qua het
duong CHC) tro thanh RANG BUOC ma moc chung phai thoa -- khong thoa thi dung
lai bao loi, khong ep.

Ha tang (tuyen lan, diem cho, chuoi xa da/thoat ly ban 40, nhanh doi tuyen D)
dung LAI ma cua _gen_vvdn_35l_2cap.py -- khong nhan ban. Dau chuong trinh doi
chieu tung toa do trong file quy tac cua kich ban nay voi file quy tac ma
module do dang dung; lech la dung.

Chay:
    .venv\\Scripts\\python.exe _gen_vvdn_35l_5phut.py [--rules=...] [--hieu-chuan]
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def _doi_so(ten: str, mac_dinh: str) -> str:
    for a in sys.argv[1:]:
        if a.startswith(f"--{ten}="):
            return a.split("=", 1)[1]
    return mac_dinh


TEP_QUY_TAC = _doi_so("rules", "vvdn_35l_60min_5phut_rules.json")
RULES = json.loads((HERE / TEP_QUY_TAC).read_text(encoding="utf-8"))
TEN_KICH_BAN = RULES["ten_kich_ban"]
CHE_DO_HIEU_CHUAN = "--hieu-chuan" in sys.argv

# Module dung chung doc --rules / --hieu-chuan tu sys.argv luc import. Cho no
# doc file quy tac MAC DINH cua no (ha tang giong het) roi doi chieu ben duoi.
_argv, sys.argv = sys.argv, sys.argv[:1]
import _gen_vvdn_35l_2cap as G  # noqa: E402
sys.argv = _argv
import _star_vvdn as S  # noqa: E402

for _k in ("tuyen_lan_ra_mac_dinh_qua_E", "tuyen_lan_ra_thay_the_qua_D",
           "tuyen_tu_diem_cho_len_duong_CHC", "ben_ve_sau_khi_ha_canh", "tham_so_lan", "duong_CHC"):
    if RULES[_k] != G.RULES[_k]:
        raise SystemExit(f"Ha tang '{_k}' trong {TEP_QUY_TAC} KHAC file quy tac cua module dung chung.")
for _k in ("moc_thoat_ly", "tre_30_giay"):
    if RULES["dieu_kien_chuyen_pha"]["B_tau_di_duoc_phep_chay_da"][_k] != \
            G.RULES["dieu_kien_chuyen_pha"]["B_tau_di_duoc_phep_chay_da"][_k]:
        raise SystemExit(f"Dieu kien chay da '{_k}' khac module dung chung.")
if RULES["dieu_kien_chuyen_pha"]["A_tau_di_duoc_phep_len_35L"] != \
        G.RULES["dieu_kien_chuyen_pha"]["A_tau_di_duoc_phep_len_35L"]:
    raise SystemExit("Dieu kien len 35L khac module dung chung.")

# --------------------------------------------------------------------------
# Tham so tu file quy tac
# --------------------------------------------------------------------------
LOAI = RULES["loai_tau_bay"]
LICH = RULES["lich_bay"]
STAR = RULES["tau_den"]["STAR"]
SID = RULES["tau_di"]["SID"]
GIAN_ARR_S = RULES["tau_den"]["gian_cach_tai_CADAS_s"]
GIAN_DEP_S = RULES["tau_di"]["gian_cach_cat_canh_s"]
TRE_HUAN_LENH_S = RULES["dieu_kien_chuyen_pha"]["B_tau_di_duoc_phep_chay_da"]["tre_30_giay"]["gia_tri_s"]
TRE_QUA_THEM_S = RULES["dieu_kien_chuyen_pha"]["A_tau_di_duoc_phep_len_35L"]["pha_1_cat_qua_35R"][
    "tre_sau_khi_qua_them_s"]
DEM_DUOI_M = RULES["phan_cach_mat_dat"]["dem_duoi_m"]
TOR_M = RULES["tau_di"]["cu_ly_roi_dat_m"]["MEDIUM"]
LIFTOFF_FT = RULES["tau_di"]["cao_do_waypoint_roi_dat_ft"]
SPD_SID = RULES["tau_di"]["toc_do_sau_cat_canh_kt"]
LINEUP_DOC_M = G.truc_35L(*G.LINEUP)[0]
DIEM_ROI_DAT = G.diem_tren_tim_35L(LINEUP_DOC_M + TOR_M)

DEM_TOI_CHO_S = 60.0    # tau di toi diem cho truoc khi duoc phep cat qua 35R (nhu ban 4 phut)
DEP_KEEP_S = 1200.0     # du de leo toi FL180 (PAPRA 2G) -- muc B9 do lai trong mo phong
ARR_KEEP_S = G.ARR_KEEP_S
CHO_E1 = G.dung_quy_trinh_cho_E1(RULES)


def tuyen_ra(qua: str) -> list:
    """Tuyen lan ra tu ben 26 qua E hoac D, toi noi tau di dung cho."""
    if CHO_E1:
        return G.tuyen_ra_toi_E1(qua)
    return G.tuyen_ra_qua_D() if qua == "D" else G.tuyen_ra_qua_E()


def than(t: str) -> float:
    return LOAI[t]["chieu_dai_than_m"]


def phan_cach(t1: str, t2: str) -> float:
    """Nua chieu dai hai tau + dem duoi (quy tac surfacetaxi)."""
    return (than(t1) + than(t2)) / 2.0 + DEM_DUOI_M


def kep_toc_do(t: str, spd: float) -> int:
    """Kep khong che toc do o VMO - 20 kt (chi tac dung voi AT76 -- xem file quy tac)."""
    return int(min(spd, LOAI[t]["VMO_kcas"] - 20.0))


def ias_tiep_can(t: str, nm: float) -> int:
    """Toc do IAS theo cu ly toi nguong, noi suy 25/10/5/0 NM theo bang cua loai tau."""
    v = LOAI[t]["toc_do_tiep_can_kt"]
    moc = [(0.0, v[3]), (5.0, v[2]), (10.0, v[1]), (25.0, v[0])]
    if nm >= 25.0:
        return int(v[0])
    for (a, va), (b, vb) in zip(moc, moc[1:]):
        if a <= nm <= b:
            return int(round(va + (vb - va) * (nm - a) / (b - a)))
    return int(v[3])


#: Bang khong che toc do tiep can (IAS) cua VVDN -- nguoi dung gui 2026-12-06:
#: 200-230 kt o 25 NM, 160-180 kt o 10 NM, 150-160 kt o 5 NM truoc nguong.
#: Gia tri tung loai trong dai lay theo Vstall BADA (toc_do_tiep_can_kt).
#: Truoc day chi ap cho diem STAR KHONG co toc do AIP, nen tau bay qua vong
#: 25 NM con ~280 kt (do 2026-12-06). Nay trong vong 25 NM lay MIN(AIP, bang)
#: va chen mot diem ngay tren vong 25 NM de tau xa toc truoc khi vao vong.
CU_LY_KHONG_CHE_NM = 25.0


def toc_do_STAR(t: str, p: dict) -> int:
    nm = G.hav_m((p["lat"], p["lon"]), G.NGUONG_35L) / 1852.0
    aip = kep_toc_do(t, p["spd_kt"]) if p["spd_kt"] is not None else None
    if nm <= CU_LY_KHONG_CHE_NM or aip is None:
        v = ias_tiep_can(t, nm)
        return min(aip, v) if aip is not None else v
    return aip


def diem_vong_25NM(a: dict, b: dict):
    """Diem tren doan a->b noi tau bay vao vong 25 NM quanh nguong 35L (None neu khong cat)."""
    da = G.hav_m((a["lat"], a["lon"]), G.NGUONG_35L) / 1852.0
    db = G.hav_m((b["lat"], b["lon"]), G.NGUONG_35L) / 1852.0
    if not (da > CU_LY_KHONG_CHE_NM + 0.2 and db < CU_LY_KHONG_CHE_NM - 0.2):
        return None
    lo_, hi_ = 0.0, 1.0
    for _ in range(40):
        f = (lo_ + hi_) / 2
        p = (a["lat"] + (b["lat"] - a["lat"]) * f, a["lon"] + (b["lon"] - a["lon"]) * f)
        if G.hav_m(p, G.NGUONG_35L) / 1852.0 > CU_LY_KHONG_CHE_NM:
            lo_ = f
        else:
            hi_ = f
    return (p[0], p[1], a["alt_ft"] + (b["alt_ft"] - a["alt_ft"]) * f)


def fmt(t: float) -> str:
    return G.fmt(t)


# --------------------------------------------------------------------------
# Hieu chuan
# --------------------------------------------------------------------------
TEP_CALIB = HERE / f"{TEN_KICH_BAN}.calib.json"
CALIB = json.loads(TEP_CALIB.read_text(encoding="utf-8")) if TEP_CALIB.exists() else {}
CAL_ARR = CALIB.get("tau_den", {})
CAL_DEP = CALIB.get("tau_di", {})


def uoc_luong_IAF_den_CADAS(t: str, diem: list) -> float:
    """Uoc luong ban dau (chi de vong hieu chuan dau tien co cho bat dau)."""
    tong = 0.0
    for a, b in zip(diem, diem[1:]):
        v = (a["spd_kt"] or 220) * (1 + 0.00002 * a["alt_ft"])
        tong += G.hav_m((a["lat"], a["lon"]), (b["lat"], b["lon"])) / (min(v, LOAI[t]["VMO_kcas"]) * G.KT)
        if b["ten"] == "CADAS":
            break
    return tong


def duoi_vuot_moc(loi: str, a: dict, t0: float, t_loai: str) -> float:
    """Thoi diem DUOI tau den vuot moc thoat ly, tu tinh tren chuoi MOVE (than CUA CHINH loai tau)."""
    moc = G.MOC_G4 if loi == "G4" else G.MOC_G6
    return G.t_duoi_qua_moc(mau_den(a, t0), moc, than(t_loai), t0)


def diem_xuat_hien(r: dict, cal: dict, k_den: int) -> dict:
    """Noi tau den xuat hien (yeu cau nguoi dung 2026-12-05, lan 2).

    - Tau den dau tien: tai CADAS.
    - Moi tau sau: tren STAR cua no, tai diem cach CADAS dung GIAN_ARR_S thoi
      gian bay -- tuc la xuat hien dung luc tau truoc qua CADAS.
    Diem do chi biet duoc tu ho so bay THAT cua chinh tau do tren STAR (do o
    vong hieu chuan dau, khi tau con xuat hien tai IAF). Chua co ho so -> tam
    xuat hien tai IAF (chi xay ra o vong hieu chuan dau tien).
    """
    st = STAR[r["thu_tuc"]]
    doan = S.doan_toi_CADAS(st["diem"])
    s_cadas = S.cu_ly_tich_luy(doan)[-1]
    ho_so = cal.get("ho_so_STAR")
    if k_den == 0:
        s = s_cadas
    elif ho_so and "xuat_hien_s_m" in cal:
        s = cal["xuat_hien_s_m"]
    else:
        p0 = st["diem"][0]
        return {"kieu": "IAF", "lat": p0["lat"], "lon": p0["lon"], "i_diem_tiep": 1,
                "hdg": G._hdg((p0["lat"], p0["lon"]), (st["diem"][1]["lat"], st["diem"][1]["lon"])),
                "alt_ft": p0["alt_ft"], "cas_kt": kep_toc_do(r["loai_tau"], p0["spd_kt"]), "s_m": 0.0}
    la, lo, i, hdg = S.diem_tai(doan, s)
    if s >= s_cadas - 1.0:
        # Dung tai CADAS: diem tiep theo la diem ngay sau CADAS.
        i_tiep = len(doan)
        hdg = G._hdg((doan[-1]["lat"], doan[-1]["lon"]), (st["diem"][i_tiep]["lat"], st["diem"][i_tiep]["lon"]))
        la, lo = doan[-1]["lat"], doan[-1]["lon"]
    else:
        i_tiep = i + 1
    if ho_so:
        alt = S.noi_suy(ho_so, s, 2)
        cas = S.noi_suy(ho_so, s, 3)
    else:
        # Tau dau tien o vong dau: chua co ho so -> khong che cua STAR tai CADAS.
        alt = doan[-1]["alt_ft"]
        cas = doan[-1]["spd_kt"] or LOAI[r["loai_tau"]]["toc_do_tiep_can_kt"][0]
    return {"kieu": "CADAS" if k_den == 0 else "STAR", "lat": la, "lon": lo, "i_diem_tiep": i_tiep,
            "hdg": hdg, "alt_ft": round(alt), "cas_kt": kep_toc_do(r["loai_tau"], round(cas)), "s_m": round(s, 1)}


SOM_TOI_DA_S = 300     # roi ben som toi da (cho them o diem cho 35R) khi ca E va D deu vuong

# Vung DUNG CHUNG giua tau di roi ben 26 va tau den lan ve ben 26: doan noi ben
# 26 -> Nhap E, roi doc E xuong qua nga E4 (noi tau den tu G4 do vao) toi vi do
# 16.0480. Ban truoc chi xet doan E phia BAC nga E4 (16.049407 -> 16.052437),
# nen bo sot giao cat NGAY TAI nga E4 -- da do trong mo phong ban 4,3 phut:
# AIQ639 (di, E) va SIA176 (den, tu G4 re vao E) cach nhau 15 m luc 3133 s.
# Tuyen D song song cach E ~62 m nen nam ngoai dai 25 m, tru doan D nhap lai E
# o phia nam E4 (16.049008) -- dung la cho can xet.
_nhap_E = tuple(RULES["tuyen_lan_ra_mac_dinh_qua_E"]["diem"][1][k] for k in ("lat", "lon"))
_giao_E1 = tuple(RULES["tuyen_lan_ra_mac_dinh_qua_E"]["diem"][2][k] for k in ("lat", "lon"))
_f = (_nhap_E[0] - 16.0480) / (_nhap_E[0] - _giao_E1[0])
VUNG_CHUNG = [(16.0480, _nhap_E[1] + (_giao_E1[1] - _nhap_E[1]) * _f), _nhap_E, G.BEN26]
DAI_VUNG_CHUNG_M = 25.0
# Them vong tron quanh nga E4/E: tau den tren E4 sap re vao E van o cach tim E
# ~50 m, ngoai dai 25 m, nhung tau di vua tu D nhap lai E di ngang qua -- da do
# ban 4,3 phut: BAV148 (D) va THA594 (E4) cach nhau 54 m < 61 m luc 590 s.
NGA_E4 = (16.04915, 108.20100)
BAN_KINH_NGA_E4_M = 120.0


#: Vung quanh ben 26: tau den do o ben ARR_KEEP_S truoc khi bi xoa, tau di xuat
#: hien tai chinh ben do -- do duoc SIA176 (den) va VAG212 (di) cach 5 m o ban
#: 4,3 phut (2026-12-06) vi phep kiem cu khong xet ben.
BAN_KINH_BEN26_M = 150.0


def trong_vung_chung(p) -> bool:
    if G.hav_m(p, NGA_E4) <= BAN_KINH_NGA_E4_M:
        return True
    if G.hav_m(p, G.BEN26) <= BAN_KINH_BEN26_M:
        return True
    px, py = G.xy(*p)
    for a, b in zip(VUNG_CHUNG, VUNG_CHUNG[1:]):
        ax_, ay_ = G.xy(*a)
        bx_, by_ = G.xy(*b)
        dx, dy = bx_ - ax_, by_ - ay_
        l2 = dx * dx + dy * dy
        f = max(0.0, min(1.0, ((px - ax_) * dx + (py - ay_) * dy) / l2))
        if math.hypot(px - ax_ - f * dx, py - ay_ - f * dy) <= DAI_VUNG_CHUNG_M:
            return True
    return False


def gan_nhat_vung_chung(md: list, ma: list) -> tuple[float, float]:
    """Khoang cach nho nhat (va thoi diem) khi CA HAI tau cung o trong vung dung chung."""
    if not md or not ma:
        return 1e9, 0.0
    t, t1 = max(md[0][0], ma[0][0]), min(md[-1][0], ma[-1][0])
    tot = (1e9, 0.0)
    # Buoc 1 s va NOI SUY giua hai mau: hai chuoi MOVE co the lech pha 1 s (mot
    # tau o giay chan, mot tau o giay le). Lay mau gan nhat cach 2 s da bo sot
    # AIQ639-SIA176 (ban 5 phut, 2026-12-06): generator tinh >= 58,5 m nhung mo
    # phong do duoc 54,7 m.
    while t <= t1:
        pd, pa = _vi_tri_noi_suy(md, t), _vi_tri_noi_suy(ma, t)
        if pd and pa and trong_vung_chung(pd) and trong_vung_chung(pa):
            tot = min(tot, (G.hav_m(pd, pa), t))
        t += 1.0
    return tot


def _vi_tri_noi_suy(mau: list, t: float):
    """Vi tri tai thoi diem t, noi suy tuyen tinh giua hai mau ke nhau."""
    if not mau or t < mau[0][0] or t > mau[-1][0]:
        return None
    i = min(int((t - mau[0][0]) / G.MOVE_DT), len(mau) - 1)
    while i + 1 < len(mau) and mau[i + 1][0] <= t:
        i += 1
    if i + 1 >= len(mau):
        return (mau[i][1], mau[i][2])
    a, b = mau[i], mau[i + 1]
    f = (t - a[0]) / (b[0] - a[0]) if b[0] > a[0] else 0.0
    return (a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f)


def tuyen_vao_ben_tu(a: dict) -> list:
    return G.tuyen_tu_xong_xa_da(_XDTL, a["loi_thoat"], a["diem_xong_xa_da"])


# Xa da + thoat ly cham (nguoi dung 2026-12-06): khoi "xa_da_thoat_ly" trong
# file quy tac; ham dung chung nam o _gen_vvdn_35l_2cap.py (G).
_XDTL = RULES.get("xa_da_thoat_ly")
V_VACATE_KT = float(_XDTL["toc_do_vacate_kt"]) if _XDTL else None


def chuoi_xa_da(loi: str) -> list[tuple[float, float, float]]:
    return G.chuoi_xa_da_tu(_XDTL, loi)


def mau_den(a: dict, t0: float) -> list:
    """Chuoi mau MOVE cua tau den tu diem xong xa da ve ben (theo loai tau)."""
    moc = G.MOC_G4 if a["loi_thoat"] == "G4" else G.MOC_G6
    return G.mau_vacate(tuyen_vao_ben_tu(a), t0, moc, than(a["loai"]), V_VACATE_KT,
                        _XDTL.get("toc_do_sau_khi_re_xong_kt") if _XDTL else None)


# --------------------------------------------------------------------------
# Lap lich
# --------------------------------------------------------------------------
def lich_tau_di_moc_chung(dep: list, T_CAT_35R: float, T_LEN_CHC: float):
    """Quy trinh ba pha cu: MOT moc chung D0, t_chay_da(j) = D0 + j * GIAN_DEP_S."""
    duoi, tren, giai_thich = [], [], []
    for d in dep:
        a = d["den_truoc"]
        if a is not None:
            t_cat = a["t_cham_banh"] + TRE_QUA_THEM_S
            t_len = max(a["t_thoat_ly"], t_cat + T_CAT_35R)
            lb = max(a["t_thoat_ly"] + TRE_HUAN_LENH_S, t_len + T_LEN_CHC)
            duoi.append(lb - d["j"] * GIAN_DEP_S)
            giai_thich.append((d["id"], a["id"], lb - d["j"] * GIAN_DEP_S))
        b = d["den_sau"]
        if b is not None:
            ub = b["t_cham_banh"] - d["t_het_CHC_s"]
            tren.append((ub - d["j"] * GIAN_DEP_S, d["id"], b["id"]))
    D0 = max(duoi)
    vi_pham = [(x - D0, a, b) for x, a, b in tren if x < D0]
    if vi_pham:
        raise SystemExit(f"Khong co moc chung nao thoa ca hai gian cach ({GIAN_ARR_S:.0f} s / {GIAN_DEP_S:.0f} s): "
                         + "; ".join(f"{a} chua qua het CHC khi {b} qua nguong (thieu {-dx:.0f} s)"
                                     for dx, a, b in vi_pham))
    du_tru = min(x - D0 for x, _a, _b in tren) if tren else None

    tre_truoc = None
    for d in dep:
        d["t_chay_da"] = D0 + d["j"] * GIAN_DEP_S
        a = d["den_truoc"]
        if a is not None:
            d["t_cat_35R"] = a["t_cham_banh"] + TRE_QUA_THEM_S
            d["t_lineup"] = max(a["t_thoat_ly"], d["t_cat_35R"] + T_CAT_35R)
            d["dieu_kien"] = f"sau tau den {a['id']}"
        else:
            # Tau di lien tiep: chi len duong CHC khi tau di truoc da qua het 35L.
            d["t_cat_35R"] = tre_truoc["t_chay_da"] + tre_truoc["t_het_CHC_s"]
            d["t_lineup"] = d["t_cat_35R"] + T_CAT_35R
            d["dieu_kien"] = f"sau tau di {tre_truoc['id']} qua het 35L"
        d["t_lineup_xong"] = d["t_lineup"] + T_LEN_CHC
        if d["t_lineup_xong"] > d["t_chay_da"] + 0.5:
            raise SystemExit(f"{d['id']}: len toi dau 35L {fmt(d['t_lineup_xong'])} > chay da {fmt(d['t_chay_da'])}")
        tre_truoc = d
    return du_tru, "tau di {} phai cho duoi tau den {} vuot moc thoat ly + 30 s".format(
        *max(giai_thich, key=lambda x: x[2])[:2])


def lich_tau_di_cho_E1(dep: list, T_LEN_CHC: float):
    """Quy trinh cho o E1 (nguoi dung 2026-12-06).

    - Tau di ngay sau mot tau den: roi nut E/E1 khi tau den vuot them 35L, lan
      len dau 35L roi dung cho; chay da DUNG luc duoi tau den vuot moc thoat ly
      + 30 s (nguoi dung chon: uu tien moc nay hon gian cach cat canh co dinh).
    - Tau di ngay sau mot tau di: roi E1 khi tau di truoc da qua het 35L; chay
      da cach tau di truoc dung GIAN_DEP_S.
    Rang buoc: tau di phai qua het 35L truoc khi tau den ke sau qua nguong.
    """
    tre_them = RULES["quy_trinh_tau_di"]["tre_sau_khi_tau_den_vuot_them_s"]
    truoc, du = None, []
    for d in dep:
        a = d["den_truoc"]
        if a is not None:
            d["t_cat_35R"] = a["t_cham_banh"] + tre_them
            d["t_chay_da"] = a["t_thoat_ly"] + TRE_HUAN_LENH_S
            d["dieu_kien"] = (f"roi E1 khi tau den {a['id']} vuot them, cho tren 35L, chay da khi "
                              f"{a['id']} thoat ly + {TRE_HUAN_LENH_S:.0f} s")
        else:
            d["t_cat_35R"] = truoc["t_chay_da"] + truoc["t_het_CHC_s"]
            d["t_chay_da"] = truoc["t_chay_da"] + GIAN_DEP_S
            d["dieu_kien"] = (f"roi E1 khi tau di {truoc['id']} qua het 35L, chay da sau "
                              f"{truoc['id']} {GIAN_DEP_S:.0f} s")
        d["t_lineup"] = d["t_cat_35R"]
        d["t_lineup_xong"] = d["t_lineup"] + T_LEN_CHC
        if d["t_lineup_xong"] > d["t_chay_da"] + 0.5:
            raise SystemExit(f"{d['id']}: len toi dau 35L {fmt(d['t_lineup_xong'])} > chay da {fmt(d['t_chay_da'])}")
        b = d["den_sau"]
        if b is not None:
            con = b["t_cham_banh"] - (d["t_chay_da"] + d["t_het_CHC_s"])
            if con < 0:
                raise SystemExit(f"{d['id']} chua qua het 35L khi {b['id']} qua nguong (thieu {-con:.0f} s)")
            du.append(con)
        truoc = d
    return (min(du) if du else None), "tau di chay da dung luc tau den truoc thoat ly + 30 s"


def lap_lich() -> dict:
    T_RA = {k: G.t_het(G.mau_theo_thoi_gian(tuyen_ra(k), 0.0)) for k in ("E", "D")}
    if CHO_E1:
        # Quy trinh cho o E1: khong con pha cat 35R rieng; lan mot mach E1 -> dau 35L.
        T_CAT_35R = 0.0
        T_LEN_CHC = G.t_het(G.mau_theo_thoi_gian(G.tuyen_E1_len_35L(), 0.0))
    else:
        T_CAT_35R = G.t_het(G.mau_theo_thoi_gian(G.tuyen_cat_qua_35R(), 0.0))
        T_LEN_CHC = G.t_het(G.mau_theo_thoi_gian(G.tuyen_len_duong_CHC(), 0.0))

    # ---- tau den: moc qua CADAS co dinh, moi moc khac suy ra tu hieu chuan
    arr, dep, thu_tu = [], [], []
    k_den = 0
    for r in LICH:
        if r["loai_hd"] != "ARR":
            continue
        cs, t = r["callsign"], r["loai_tau"]
        st = STAR[r["thu_tuc"]]
        cal = CAL_ARR.get(cs, {})
        loi = "G4" if k_den % 2 == 0 else "G6"
        t_cadas = k_den * GIAN_ARR_S
        xh = diem_xuat_hien(r, cal, k_den)
        if xh["kieu"] == "IAF":
            t_den_cadas = cal.get("IAF_den_CADAS_s", uoc_luong_IAF_den_CADAS(t, st["diem"]))
        else:
            t_den_cadas = cal.get("xuat_hien_den_CADAS_s", 0.0 if k_den == 0 else GIAN_ARR_S)
        t_bay = cal.get("CADAS_den_cham_banh_s", 410.0)
        xx = cal.get("xong_xa_da", {})
        a = {"id": cs, "stt": r["stt"], "loai": t, "star": r["thu_tuc"], "loi_thoat": loi,
             "ben_ve": "Gate 26" if loi == "G4" else "Gate 11",
             "xuat_hien": xh,
             "t_xuat_hien": t_cadas - t_den_cadas, "t_cadas": t_cadas,
             "t_cham_banh": t_cadas + t_bay,
             "t_toi_G": t_cadas + t_bay + xx.get("tre_s", 55.0),
             "diem_xong_xa_da": (xx.get("lat"), xx.get("lon"))}
        a["t_thoat_ly"] = duoi_vuot_moc(loi, a, a["t_toi_G"], t)
        arr.append(a)
        k_den += 1

    # ---- tau di: tim MOT moc chung D0, t_chay_da(j) = D0 + j * GIAN_DEP_S
    tr_den = {a["stt"]: a for a in arr}
    ops = sorted(LICH, key=lambda r: r["stt"])
    j = 0
    for i, r in enumerate(ops):
        if r["loai_hd"] != "DEP":
            continue
        truoc = ops[i - 1] if i > 0 else None
        sau = next((x for x in ops[i + 1:] if x["loai_hd"] == "ARR"), None)
        sau_ke = ops[i + 1] if i + 1 < len(ops) else None
        dep.append({"id": r["callsign"], "stt": r["stt"], "loai": r["loai_tau"], "sid": r["thu_tuc"],
                    "j": j,
                    "truoc_la": truoc["loai_hd"] if truoc else None,
                    "den_truoc": tr_den.get(truoc["stt"]) if truoc and truoc["loai_hd"] == "ARR" else None,
                    "den_sau": tr_den.get(sau["stt"]) if sau and sau_ke and sau_ke["stt"] == sau["stt"] else None,
                    "t_het_CHC_s": CAL_DEP.get(r["callsign"], {}).get("chay_da_den_het_CHC_s", 50.0)})
        j += 1

    if CHO_E1:
        du_tru, rang_buoc = lich_tau_di_cho_E1(dep, T_LEN_CHC)
    else:
        du_tru, rang_buoc = lich_tau_di_moc_chung(dep, T_CAT_35R, T_LEN_CHC)

    # ---- chon tuyen E/D cho tung tau di (doi dau tren doan E voi tau den lan ve ben)
    # Chuoi vi tri tau den lan ve ben phai bat dau DUNG gio chuoi MOVE that bat
    # dau (t_toi_G, xem lenh_arr). Ban truoc dung t_thoat_ly (muon 16-18 s) nen
    # phep kiem doi dau nhin sai gio va bo sot HKE559 / VJC5885 o ban 4,3 phut.
    # Them ARR_KEEP_S tau den dung yen o ben truoc khi bi xoa (lenh DEL).
    mau_cac_tau_den = [(a, (lambda m: m + [(m[-1][0] + ARR_KEEP_S,) + tuple(m[-1][1:])])(
        mau_den(a, a["t_toi_G"]))) for a in arr]
    tuyen_pts = {k: tuyen_ra(k) for k in ("E", "D")}
    for d in dep:
        # Thu lan luot: (som 0 s, E), (som 0 s, D), (som 15 s, E), ... Tuyen D chi
        # dung khi E vuong (quy tac nguoi dung); roi ben som hon chi dung khi ca
        # hai tuyen deu vuong -- tau di cho lau hon o diem cho 35R.
        chon, vuong_E = None, None
        for som in range(0, SOM_TOI_DA_S + 1, 15):
            for tuyen in ("E", "D"):
                t_rb = d["t_cat_35R"] - DEM_TOI_CHO_S - som - T_RA[tuyen]
                md = G.mau_theo_thoi_gian(tuyen_pts[tuyen], t_rb)
                vuong = None
                for a, ma in mau_cac_tau_den:
                    gan, luc = gan_nhat_vung_chung(md, ma)
                    if gan < phan_cach(d["loai"], a["loai"]):
                        vuong = (a["id"], luc, gan, phan_cach(d["loai"], a["loai"]))
                        break
                if som == 0 and tuyen == "E":
                    vuong_E = vuong
                if vuong is None:
                    chon = (som, tuyen, t_rb)
                    break
            if chon:
                break
        if chon is None:
            raise SystemExit(f"{d['id']}: ca tuyen E va D deu vuong tau den lan ve ben, ke ca khi roi ben som "
                             f"{SOM_TOI_DA_S} s")
        som, d["tuyen"], d["t_roi_ben"] = chon
        d["roi_ben_som_s"] = som
        d["_doi_tuyen_vi"] = vuong_E if (d["tuyen"] == "D" or som) else None
        d["t_toi_cho"] = d["t_roi_ben"] + T_RA[d["tuyen"]]
        d.pop("den_truoc"), d.pop("den_sau")

    # ---- doi ca lich de moc som nhat = 0 (fmt() kep so am ve 0 lam co gian cach)
    som = min([a["t_xuat_hien"] for a in arr] + [d["t_roi_ben"] for d in dep])
    for a in arr:
        for k in ("t_xuat_hien", "t_cadas", "t_cham_banh", "t_toi_G", "t_thoat_ly"):
            a[k] -= som
    for d in dep:
        for k in ("t_roi_ben", "t_toi_cho", "t_cat_35R", "t_lineup", "t_lineup_xong", "t_chay_da"):
            d[k] -= som
        if d["_doi_tuyen_vi"]:      # dinh dang SAU khi doi lich, de gio ghi trung gio trong .scn
            ai, luc, gan, nguong = d["_doi_tuyen_vi"]
            d["_doi_tuyen_vi"] = (f"neu di tuyen E dung gio se gap {ai} tren E/nga E4 luc {fmt(luc - som)}, "
                                  f"cach nhau {gan:.0f} m < {nguong:.1f} m"
                                  + (f"; roi ben som {d['roi_ben_som_s']} s" if d["roi_ben_som_s"] else ""))
    return {"arr": arr, "dep": dep, "T_RA": T_RA, "T_CAT_35R": T_CAT_35R, "T_LEN_CHC": T_LEN_CHC,
            "du_tru_truoc_tau_den_sau_s": du_tru, "rang_buoc_quyet_dinh": rang_buoc,
            "quy_trinh_tau_di": G.KIEU_CHO_E1 if CHO_E1 else "ba_pha_cho_35R_cho_35L"}


# --------------------------------------------------------------------------
# Sinh lenh
# --------------------------------------------------------------------------
def lenh_arr(a: dict) -> list[tuple[float, str]]:
    L = []
    t = a["loai"]
    diem = STAR[a["star"]]["diem"]
    xh = a["xuat_hien"]
    t0 = a["t_xuat_hien"]
    if xh["kieu"] == "IAF":
        noi = f"tu {diem[0]['ten']}"
    elif xh["kieu"] == "CADAS":
        noi = "xuat hien tai CADAS"
    else:
        noi = (f"xuat hien tren STAR truoc {diem[xh['i_diem_tiep']]['ten']}, cach CADAS "
               f"{GIAN_ARR_S:.0f} s bay")
    L.append((t0, f"# {a['id']} {t} -- STAR {a['star']} {noi}, qua CADAS {fmt(a['t_cadas'])}, "
                  f"{RULES['tau_den']['phuong_thuc_tiep_can']}; thoat ly {a['loi_thoat']} ve {a['ben_ve']}"))
    nm0 = G.hav_m((xh["lat"], xh["lon"]), G.NGUONG_35L) / 1852.0
    cas0 = min(xh["cas_kt"], ias_tiep_can(t, nm0)) if nm0 <= CU_LY_KHONG_CHE_NM else xh["cas_kt"]
    L.append((t0, f"CRE {a['id']},{t},{xh['lat']:.6f},{xh['lon']:.6f},"
                  f"{xh['hdg']:.1f},{xh['alt_ft']:.0f},{cas0}"))
    truoc = {"lat": xh["lat"], "lon": xh["lon"], "alt_ft": xh["alt_ft"]}
    for p in diem[xh["i_diem_tiep"]:]:
        moc = diem_vong_25NM(truoc, p)
        if moc is not None:
            L.append((t0, f"{a['id']} ADDWPT {moc[0]:.6f},{moc[1]:.6f} {moc[2]:.0f} "
                          f"{ias_tiep_can(t, CU_LY_KHONG_CHE_NM)}"))
        L.append((t0, f"{a['id']} ADDWPT {p['lat']:.6f},{p['lon']:.6f} {p['alt_ft']:.0f} {toc_do_STAR(t, p)}"))
        truoc = p
    v_td = LOAI[t]["toc_do_tiep_can_kt"][3]
    for la_, lo_, spd in chuoi_xa_da(a["loi_thoat"]):
        L.append((t0, f"{a['id']} ADDWPT {la_:.6f},{lo_:.6f} 0 {min(spd, v_td)}"))
    L.append((t0, f"{a['id']} LNAV ON"))
    L.append((t0, f"{a['id']} VNAV ON"))
    if CHE_DO_HIEU_CHUAN:
        L.append((a["t_cham_banh"] + 600.0, f"DEL {a['id']}"))
        return L
    L.append((a["t_toi_G"], f"{a['id']} LNAV OFF"))
    L.append((a["t_toi_G"], f"{a['id']} VNAV OFF"))
    mau = mau_den(a, a["t_toi_G"])
    L += G.mau_thanh_lenh(a["id"], mau)
    L.append((G.t_het(mau) + ARR_KEEP_S, f"DEL {a['id']}"))
    return L


def lenh_dep(d: dict) -> list[tuple[float, str]]:
    L = []
    t = d["loai"]
    tuyen = tuyen_ra(d["tuyen"])
    ghi = f"tuyen {d['tuyen']}" + (f" ({'doi tu E sang D: ' if d['tuyen'] == 'D' else ''}{d['_doi_tuyen_vi']})"
                                   if d["_doi_tuyen_vi"] else "")
    L.append((d["t_roi_ben"], f"# {d['id']} {t} -- ben 26, SID {d['sid']}, {ghi}; len 35L {d['dieu_kien']}, "
                              f"chay da {fmt(d['t_chay_da'])}"))
    L.append((d["t_roi_ben"], f"CRE {d['id']},{t},{G.BEN26[0]:.6f},{G.BEN26[1]:.6f},"
                              f"{G._hdg(G.BEN26, tuyen[1]):.1f},0,0"))
    L.append((d["t_roi_ben"], f"TAXIOFF {d['id']}"))
    mau = G.mau_theo_thoi_gian(tuyen, d["t_roi_ben"])
    L += G.mau_thanh_lenh(d["id"], mau)
    if CHO_E1:
        L += G.lenh_cho_E1_len_35L(d, tuyen, G.t_het(mau), RULES)
        return L + lenh_chay_da(d)
    hdg_cho = RULES["tuyen_lan_ra_mac_dinh_qua_E"]["diem"][-1]["huong_mui_deg"]
    L += G.ghim_thanh_lenh(d["id"], G.CHO_35R, hdg_cho, G.t_het(mau), d["t_cat_35R"])
    mau2 = G.mau_theo_thoi_gian(G.tuyen_cat_qua_35R(), d["t_cat_35R"])
    L += G.mau_thanh_lenh(d["id"], mau2)
    L += G.ghim_thanh_lenh(d["id"], G.CHO_35L, G._hdg(G.CHO_35R, G.CHO_35L), G.t_het(mau2), d["t_lineup"])
    mau3 = G.mau_theo_thoi_gian(G.tuyen_len_duong_CHC(), d["t_lineup"])
    L += G.mau_thanh_lenh(d["id"], mau3)
    L += G.ghim_thanh_lenh(d["id"], G.LINEUP, G.HDG_35L, G.t_het(mau3), d["t_chay_da"])
    return L + lenh_chay_da(d)


def lenh_chay_da(d: dict) -> list[tuple[float, str]]:
    L = []
    t = d["loai"]
    # Chay da: waypoint roi dat TREN tim 35L (Guide 4.3), roi cac diem SID AIP.
    # Khong co lenh ALT: lenh ALT tat VNAV (autopilot.selaltcmd dat swvnav =
    # False) nen cac khong che cao do tren SID se bi bo qua. VNAV voi logic ToC
    # mac dinh tu leo SOM NHAT toi tung khong che.
    sid = SID[d["sid"]]
    tc = t_c = d["t_chay_da"]
    spd = kep_toc_do(t, SPD_SID)
    L.append((tc, f"{d['id']} DELRTE"))
    L.append((tc, f"{d['id']} ADDWPT {DIEM_ROI_DAT[0]:.6f},{DIEM_ROI_DAT[1]:.6f} {LIFTOFF_FT:.0f} {spd}"))
    for i, p in enumerate(sid["diem"]):
        if i == len(sid["diem"]) - 1:
            L.append((t_c, f"{d['id']} ADDWPT {p['lat']:.6f},{p['lon']:.6f} {sid['muc_bay_ket_thuc_SID_ft']:.0f}"))
        elif "khong_che" in p:
            L.append((t_c, f"{d['id']} ADDWPT {p['lat']:.6f},{p['lon']:.6f} {p['khong_che']['alt_ft']:.0f}"))
        else:
            L.append((t_c, f"{d['id']} ADDWPT {p['lat']:.6f},{p['lon']:.6f}"))
    L.append((tc, f"{d['id']} LNAV ON"))
    L.append((tc, f"{d['id']} VNAV ON"))
    L.append((tc, f"{d['id']} SPD {spd}"))
    L.append((tc + DEP_KEEP_S, f"DEL {d['id']}"))
    return L


def main() -> None:
    lich = lap_lich()
    L: list[tuple[float, str]] = []
    for a in lich["arr"]:
        L += lenh_arr(a)
    for d in lich["dep"]:
        L += lenh_dep(d)
    L.sort(key=lambda x: (x[0], not x[1].startswith("#")))
    dong = ["00:00:00.000>DTMULT 1"] + [f"{fmt(t)}>{c}" for t, c in L]

    tep = HERE / (f"{TEN_KICH_BAN}_HIEUCHUAN.scn" if CHE_DO_HIEU_CHUAN else f"{TEN_KICH_BAN}.scn")
    if tep.exists():
        bak = HERE / "Backup"
        bak.mkdir(exist_ok=True)
        (bak / f"{tep.name}.bak").write_text(tep.read_text(encoding="utf-8"), encoding="utf-8")
    tep.write_text("\n".join(dong) + "\n", encoding="utf-8")
    (HERE / f"{TEN_KICH_BAN}.plan.json").write_text(json.dumps(lich, ensure_ascii=False, indent=1),
                                                    encoding="utf-8")

    print(f"Da ghi {tep.name}: {len(dong)} lenh, {tep.stat().st_size:,} byte")
    print(f"  Lan ra E {lich['T_RA']['E']:.0f} s | D {lich['T_RA']['D']:.0f} s | cat 35R {lich['T_CAT_35R']:.0f} s"
          f" | len CHC {lich['T_LEN_CHC']:.0f} s | du tru nho nhat truoc tau den sau: "
          f"{lich['du_tru_truoc_tau_den_sau_s'] if lich['du_tru_truoc_tau_den_sau_s'] is None else round(lich['du_tru_truoc_tau_den_sau_s'])} s")
    print(f"  Rang buoc quyet dinh moc chung: {lich['rang_buoc_quyet_dinh']}")
    ev = [(a["t_cadas"], f"ARR {a['stt']:2d} {a['id']:8s} {a['loai']} {a['star']}: xuat hien {fmt(a['t_xuat_hien'])}"
                         f" CADAS {fmt(a['t_cadas'])} cham banh {fmt(a['t_cham_banh'])} {a['loi_thoat']}") for a in lich["arr"]]
    ev += [(d["t_chay_da"], f"DEP {d['stt']:2d} {d['id']:8s} {d['loai']} {d['sid']}: roi ben {fmt(d['t_roi_ben'])}"
                            f" tuyen {d['tuyen']} chay da {fmt(d['t_chay_da'])}") for d in lich["dep"]]
    for d in lich["dep"]:
        if d["_doi_tuyen_vi"]:
            ev.append((d["t_chay_da"] + 0.1, f"       {d['id']} doi tuyen: {d['_doi_tuyen_vi']}"))
    for _t, s in sorted(ev):
        print("  " + s)


if __name__ == "__main__":
    main()
