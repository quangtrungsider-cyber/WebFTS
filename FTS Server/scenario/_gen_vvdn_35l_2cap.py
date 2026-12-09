"""VVDN-35L-ONLY-2CAP -- 02 cap tau bay cat/ha canh CHI dung duong CHC 35L.

Kich ban do nguoi dung mo ta truc tiep (2026-12-04), kem 13 toa do. MOI toa do
da duoc DO LAI tu aerodrome_layout truoc khi dung (Guide muc 4.3): ca 13 diem
nam tren tim duong lan/CHC, sai lech <= 0,6 m.

Trinh tu:
  - ARR1 xuat hien tai CADAS (25,0 NM tu nguong 35L), bay STAR DOTEN + ILS V 35L.
  - ARR2 cach ARR1 240 s tai CADAS.
  - DEP1 lan tu ben 26 theo E -> E1, dung cho truoc 35R.
  - Khi ARR vuot qua them 35L: DEP1 duoc cat qua 35R, qua G1, lineup dau 35L.
  - Khi DUOI tau den vuot moc thoat ly G4/G6 + 30 s: DEP1 chay da.
  - DEP2 lan ra sau DEP1 240 s, lap lai quy trinh.
  - Tau den thoat qua E4 ve ben 26; thoat qua E6 ve ben 11.

Neu tau den (dang len bac ve ben 26) va tau di (dang xuong nam roi ben 26) gap
nhau tren doan E giua 16.049407 va 16.052437 thi tau di DOI sang lo trinh D.
Phep kiem tra doi dau chay TRONG generator, tren chinh chuoi vi tri se phat ra
bang lenh MOVE -- khong uoc luong tho.

Bay cua engine da tranh (Guide phan 4):
  - Lenh IC khong co tien to 'scenario/' (muc 4.1).
  - MOVE phat deu 2 giay, lenh cuoi 0 kt (muc 4.2).
  - Chen waypoint roi dat TRONG pham vi duong CHC, vi moi SID cua VVDN bat dau
    ngoai duong CHC (muc 4.3).
  - SPD ngay sau VNAV ON (muc 4.1).
  - DEL viet gon, khong kem tien to callsign (muc 4.1).
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO))

def _doi_so(ten: str, mac_dinh: str) -> str:
    """Doc doi so dang --ten=gia-tri tu dong lenh."""
    for a in sys.argv[1:]:
        if a.startswith(f"--{ten}="):
            return a.split("=", 1)[1]
    return mac_dinh


#: Mot generator dung chung cho moi bien the cua kich ban 35L-only. Chi khac
#: nhau o tep quy tac (so cap tau bay, ten kich ban) -- khong nhan ban code.
TEP_QUY_TAC = _doi_so("rules", "vvdn_35l_2cap_rules.json")
RULES = json.loads((HERE / TEP_QUY_TAC).read_text(encoding="utf-8"))
LAYOUT = (HERE / "../data/aerodrome_layout/datasets/vietnam_kml_layout/"
          "normalized/airports/VVDN").resolve()

TEN_KICH_BAN = RULES.get("ten_kich_ban", "VVDN-35L-ONLY-2CAP")
SO_CAP = RULES.get("so_cap_tau_bay", 2)
SEED = RULES["seed"]

#: Che do hieu chuan: sinh ban KHONG co lenh MOVE cho tau den, de do moc thoi
#: gian cua pha dan duong thuan tuy. Xem giai thich trong ham lenh_arr().
CHE_DO_HIEU_CHUAN = "--hieu-chuan" in sys.argv

# --------------------------------------------------------------------------
# Tham so lay tu file quy tac -- khong gan cung o day
# --------------------------------------------------------------------------
ACTYPE = RULES["tau_bay"]["loai"]
THAN_M = RULES["tau_bay"]["chieu_dai_than_m"]
SEP_MAT_DAT_M = RULES["phan_cach_mat_dat"]["gia_tri_cho_A321_A321_m"]
MOVE_DT = RULES["tham_so_lan"]["nhip_lenh_MOVE_s"]
SPD_THANG = RULES["tham_so_lan"]["toc_do_lan_thang_kt"]
SPD_RE = RULES["tham_so_lan"]["toc_do_lan_re_kt"]
TRE_HUAN_LENH_S = RULES["dieu_kien_chuyen_pha"]["B_tau_di_duoc_phep_chay_da"]["tre_30_giay"]["gia_tri_s"]
GIAN_ARR_S = RULES["tau_den"]["gian_cach_hai_tau_den_s"]
GIAN_DEP_S = RULES["tau_di"]["gian_cach_hai_tau_di_s"]
LIFTOFF_FT = RULES["chay_da_cat_canh"]["cao_do_waypoint_roi_dat_ft"]
SID = RULES["tau_di"]["SID"]["ten_su_dung"]
_RD = RULES["tau_di"]["SID"]["diem_roi_dat"]
DIEM_ROI_DAT = (_RD["lat"], _RD["lon"])
#: Muc bay phai dat khi het SID. NGUOI DUNG chi dinh, khong trich AIP -- xem
#: muc cao_do_tung_diem trong file quy tac.
FL_CUOI_SID = RULES["tau_di"]["SID"]["cao_do_tung_diem"]["muc_bay_ket_thuc_SID_ft"]
_TOC = RULES["tau_den"]["toc_do_tiep_can"]["moc_theo_cu_ly_NM"]


def ias_theo_cu_ly(nm: float) -> int:
    """Toc do IAS khong che tai mot cu ly toi nguong, noi suy tu bang quy tac."""
    moc = sorted(_TOC, key=lambda m: m["cu_ly_NM"])
    if nm >= moc[-1]["cu_ly_NM"]:
        return int(moc[-1]["ias_kt"])
    if nm <= moc[0]["cu_ly_NM"]:
        return int(moc[0]["ias_kt"])
    for a, b in zip(moc, moc[1:]):
        if a["cu_ly_NM"] <= nm <= b["cu_ly_NM"]:
            f = (nm - a["cu_ly_NM"]) / (b["cu_ly_NM"] - a["cu_ly_NM"])
            return int(round(a["ias_kt"] + (b["ias_kt"] - a["ias_kt"]) * f))
    return int(moc[-1]["ias_kt"])

NGUONG_35L = (RULES["duong_CHC"]["nguong_35L"]["lat"], RULES["duong_CHC"]["nguong_35L"]["lon"])
LAT0 = 16.04
KT = 0.514444          # kt -> m/s


# --------------------------------------------------------------------------
# Hinh hoc
# --------------------------------------------------------------------------
def xy(la: float, lo: float) -> tuple[float, float]:
    """Toa do phang cuc bo (m), goc tai nguong 35L."""
    return ((lo - NGUONG_35L[1]) * math.cos(math.radians(LAT0)) * 111_320.0,
            (la - NGUONG_35L[0]) * 110_574.0)


def latlon(x: float, y: float) -> tuple[float, float]:
    return (NGUONG_35L[0] + y / 110_574.0,
            NGUONG_35L[1] + x / (math.cos(math.radians(LAT0)) * 111_320.0))


def hav_m(a, b) -> float:
    R = 6_371_000.0
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dp, dl = p2 - p1, math.radians(b[1] - a[1])
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


def _nap_geojson(tep: str) -> list[tuple[str, list[tuple[float, float]]]]:
    d = json.loads((LAYOUT / tep).read_text(encoding="utf-8"))
    ra = []
    for f in d["features"]:
        ten = str(f["properties"].get("name") or "")
        g = f["geometry"]
        lns = [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]
        for ln in lns:
            ra.append((ten, [(c[1], c[0]) for c in ln]))
    return ra


TWY = _nap_geojson("taxiway_centerlines.geojson")
RWY = _nap_geojson("runway_centerlines.geojson")

_r = [p for t, p in RWY if t == "17R/35L"][0]
_a, _b = (_r[0], _r[-1]) if _r[0][0] < _r[-1][0] else (_r[-1], _r[0])
_ax, _ay = xy(*_a)
_bx, _by = xy(*_b)
_L35L = math.hypot(_bx - _ax, _by - _ay)
UX, UY = (_bx - _ax) / _L35L, (_by - _ay) / _L35L
HDG_35L = (math.degrees(math.atan2(UX, UY)) + 360) % 360


def truc_35L(la: float, lo: float) -> tuple[float, float]:
    """(doc tim tu nguong 35L, lech ngang; + = phia dong), don vi met."""
    x, y = xy(la, lo)
    return (x - _ax) * UX + (y - _ay) * UY, (x - _ax) * UY - (y - _ay) * UX


def diem_tren_tim_35L(m: float) -> tuple[float, float]:
    return latlon(_ax + UX * m, _ay + UY * m)


def noi_duong_lan(ten: str) -> list[tuple[float, float]]:
    """Ghep cac doan roi cua mot duong lan thanh MOT polyline lien tuc.

    geojson luu moi doan la mot feature 2 dinh rieng le va khong bao dam thu tu,
    nen phai noi lai bang cach bat cap dau-cuoi. Khong noi lai ma cu di thang tu
    diem dau toi diem cuoi se CAT GOC va lech tim -- duong E cong ro ret.
    """
    doan = [list(p) for t, p in TWY if t == ten]
    if not doan:
        raise KeyError(f"khong tim thay duong lan {ten}")
    chuoi = doan.pop(0)
    thay_doi = True
    while doan and thay_doi:
        thay_doi = False
        for i, d in enumerate(doan):
            if hav_m(chuoi[-1], d[0]) < 1.0:
                chuoi += d[1:]
            elif hav_m(chuoi[-1], d[-1]) < 1.0:
                chuoi += d[::-1][1:]
            elif hav_m(chuoi[0], d[-1]) < 1.0:
                chuoi = d[:-1] + chuoi
            elif hav_m(chuoi[0], d[0]) < 1.0:
                chuoi = d[::-1][:-1] + chuoi
            else:
                continue
            doan.pop(i)
            thay_doi = True
            break
    return [tuple(p) for p in chuoi]


def _chieu_len(poly, p) -> tuple[int, float, tuple[float, float]]:
    """Chieu diem p len polyline -> (chi so doan, ty le trong doan, toa do chieu)."""
    tot = (1e18, 0, 0.0, p)
    for i in range(len(poly) - 1):
        ax_, ay_ = xy(*poly[i])
        bx_, by_ = xy(*poly[i + 1])
        px, py = xy(*p)
        dx, dy = bx_ - ax_, by_ - ay_
        l2 = dx * dx + dy * dy
        f = 0.0 if l2 == 0 else max(0.0, min(1.0, ((px - ax_) * dx + (py - ay_) * dy) / l2))
        qx, qy = ax_ + f * dx, ay_ + f * dy
        d = math.hypot(px - qx, py - qy)
        if d < tot[0]:
            tot = (d, i, f, latlon(qx, qy))
    return tot[1], tot[2], tot[3]


def doan_tuyen(ten_duong: str, tu: tuple[float, float], den: tuple[float, float]
               ) -> list[tuple[float, float]]:
    """Lay doan polyline cua mot duong lan giua hai diem, BAM DUNG TIM that."""
    poly = noi_duong_lan(ten_duong)
    i0, f0, p0 = _chieu_len(poly, tu)
    i1, f1, p1 = _chieu_len(poly, den)
    if (i0, f0) <= (i1, f1):
        giua = poly[i0 + 1:i1 + 1]
        return [p0] + giua + [p1]
    giua = poly[i1 + 1:i0 + 1]
    return [p0] + giua[::-1] + [p1]


# --------------------------------------------------------------------------
# Tuyen lan
# --------------------------------------------------------------------------
R = RULES
BEN26 = (R["tau_di"]["ben_do_xuat_phat"]["lat"], R["tau_di"]["ben_do_xuat_phat"]["lon"])
BEN11 = (R["ben_ve_sau_khi_ha_canh"]["thoat_qua_E6"]["lat"],
         R["ben_ve_sau_khi_ha_canh"]["thoat_qua_E6"]["lon"])


def _d(muc: str, ten: str) -> tuple[float, float]:
    for x in R[muc]["diem"]:
        if x["ten"] == ten:
            return (x["lat"], x["lon"])
    raise KeyError(f"{muc}/{ten}")


NHAP_E = _d("tuyen_lan_ra_mac_dinh_qua_E", "Nhap E")
GIAO_E_E1 = _d("tuyen_lan_ra_mac_dinh_qua_E", "Giao E - E1")
CHO_35R = _d("tuyen_lan_ra_mac_dinh_qua_E", "Diem cho 35R")
CHO_35L = _d("tuyen_tu_diem_cho_len_duong_CHC", "Diem cho 35L tren G1")
LINEUP = _d("tuyen_tu_diem_cho_len_duong_CHC", "Lineup dau 35L")

_dd = R["tuyen_lan_ra_thay_the_qua_D"]
NHAP_D = _d("tuyen_lan_ra_thay_the_qua_D", "Nhap D")
D_NAM = _d("tuyen_lan_ra_thay_the_qua_D", "D xuong nam")
D_SANG_E = _d("tuyen_lan_ra_thay_the_qua_D", "Noi D sang E")
NHAP_E_NAM = _d("tuyen_lan_ra_thay_the_qua_D", "Nhap E phia nam E4")

_de = _dd["dieu_kien_kich_hoat"]["doan_E_xet_doi_dau"]
DOAN_DOI_DAU = ((_de["tu"]["lat"], _de["tu"]["lon"]), (_de["den"]["lat"], _de["den"]["lon"]))

MOC = R["dieu_kien_chuyen_pha"]["B_tau_di_duoc_phep_chay_da"]["moc_thoat_ly"]
MOC_G4 = (MOC["G4"]["lat"], MOC["G4"]["lon"])
MOC_G6 = (MOC["G6"]["lat"], MOC["G6"]["lon"])


def tuyen_ra_qua_E() -> list[tuple[float, float]]:
    """Ben 26 -> nhap E -> xuong nam theo E -> E1 -> diem cho truoc 35R."""
    return ([BEN26]
            + doan_tuyen("E", NHAP_E, GIAO_E_E1)
            + doan_tuyen("E1", GIAO_E_E1, CHO_35R)[1:])


def tuyen_ra_qua_D() -> list[tuple[float, float]]:
    """Lo trinh thay the khi doi dau tren E: ben 26 -> D -> nhap E phia nam E4."""
    return ([BEN26, NHAP_D]
            + doan_tuyen("D", NHAP_D, D_NAM)[1:]
            + [D_SANG_E, NHAP_E_NAM]
            + doan_tuyen("E", NHAP_E_NAM, GIAO_E_E1)[1:]
            + doan_tuyen("E1", GIAO_E_E1, CHO_35R)[1:])


def tuyen_cat_qua_35R() -> list[tuple[float, float]]:
    """Diem cho tren E1 -> cat qua 35R -> DUNG tai diem cho 35L (tren G1).

    Nguoi dung chon phuong an nay (2026-12-04) sau khi do duoc hau qua cua viec
    len thang duong CHC: tau di roi diem cho tren E1 ngay 5 giay sau khi tau den
    qua them -- giu duoc y "cho tau di chuyen dong som" -- nhung DUNG LAI truoc
    35L, khong vao long duong CHC.
    """
    return [CHO_35R] + doan_tuyen("G1", CHO_35R, CHO_35L)[1:]


#: Quy trinh tau di (nguoi dung, 2026-12-06): dung cho tai NUT E/E1
#: (16.031055, 108.203652); khi tau den vuot them 35L thi lan thang len 35L
#: (qua E1, cat 35R, qua G1) va DUNG CHO TREN 35L (line-up and wait) -- khong
#: con dung o diem cho 35L tren G1. Chay da khi tau den thoat ly hoan toan +30 s.
#: Bat bang khoa "quy_trinh_tau_di" trong file quy tac; khong co khoa -> quy
#: trinh ba pha cu (dung o diem cho 35R, roi diem cho 35L).
KIEU_CHO_E1 = "cho_E1_len_35L_khi_qua_them"


def dung_quy_trinh_cho_E1(rules: dict) -> bool:
    return rules.get("quy_trinh_tau_di", {}).get("kieu") == KIEU_CHO_E1


def tuyen_ra_toi_E1(qua: str) -> list[tuple[float, float]]:
    """Ben 26 -> E (hoac D roi nhap lai E) -> E1 -> DUNG tai diem cho 35R tren E1.

    Nguoi dung 2026-12-06 (lan 2): diem cho la diem cho 35R tren E1
    (16.030734, 108.202872), KHONG phai nut E/E1 (16.031055, 108.203652).
    """
    if qua == "D":
        return ([BEN26, NHAP_D]
                + doan_tuyen("D", NHAP_D, D_NAM)[1:]
                + [D_SANG_E, NHAP_E_NAM]
                + doan_tuyen("E", NHAP_E_NAM, GIAO_E_E1)[1:]
                + doan_tuyen("E1", GIAO_E_E1, CHO_35R)[1:])
    return ([BEN26] + doan_tuyen("E", NHAP_E, GIAO_E_E1)
            + doan_tuyen("E1", GIAO_E_E1, CHO_35R)[1:])


def tuyen_E1_len_35L() -> list[tuple[float, float]]:
    """Diem cho 35R tren E1 -> cat 35R -> G1 -> qua diem cho 35L KHONG dung -> lineup dau 35L."""
    return ([CHO_35R]
            + doan_tuyen("G1", CHO_35R, CHO_35L)[1:]
            + [LINEUP])


def huong_cho_E1(tuyen: list) -> float:
    """Huong mui khi dung tai nut E/E1: theo doan cuoi cua tuyen lan toi do."""
    a = next(p for p in reversed(tuyen[:-1]) if hav_m(p, tuyen[-1]) > 2.0)
    return _hdg(a, tuyen[-1])


def tuyen_len_duong_CHC() -> list[tuple[float, float]]:
    """Diem cho 35L (tren G1) -> lineup dau 35L.

    Chi chay khi tau den da THOAT LY han khoi 35L. Do duoc hau qua neu bo dieu
    kien nay: 11 giay co hai tau cung chay tren duong CHC (cach nhau 2.007 m),
    vi tau den can 52 giay moi xa da xong va re khoi 35L.
    """
    return [CHO_35L, LINEUP]


#: Chuoi xa da + thoat ly, LAY NGUYEN VAN tu kich ban tham chieu
#: "VVDN 2026-08-10_08-06-28 (ban 40)" -- cac tep _KB5GEN_ARR_EXIT_G4.scn va
#: _KB5GEN_ARR_EXIT_G6.scn. Nguoi dung chi dinh tham khao ban nay (2026-12-04).
#:
#: VI SAO KHONG TU DUNG: chuoi tu dung (130/110/85/60/35/10 kt rai deu theo ty
#: le doc tim) KHONG keo duoc tau xuong dan -- do duoc tau con tren 400 ft suot
#: doan duong CHC roi moi tiep dat ngay tai diem re, nen luc chuyen sang MOVE bi
#: giat. Chuoi cua ban 40 da chay dung tren kich ban 40 chuyen, co hai diem cuoi
#: dac biet: mot diem 0 kt de GHIM tau dung han, roi mot diem 8 kt de di tiep.
XA_DA_THOAT_LY = {
    "G4": [(16.034580, 108.199721, 122), (16.039028, 108.199071, 102),
           (16.043475, 108.198420, 75), (16.046143, 108.198030, 54),
           (16.047922, 108.197769, 32), (16.048687, 108.197658, 10),
           (16.048950, 108.198100, 8), (16.048900, 108.198600, 0),
           (16.048900, 108.200000, 8)],
    "G6": [(16.034580, 108.199721, 128), (16.039028, 108.199071, 115),
           (16.043475, 108.198420, 100), (16.047922, 108.197769, 83),
           (16.052370, 108.197119, 61), (16.055927, 108.196598, 34),
           (16.057199, 108.196412, 10), (16.057250, 108.196800, 8),
           (16.057200, 108.197400, 0), (16.057200, 108.198800, 8)],
}


# --------------------------------------------------------------------------
# Xa da + thoat ly CHAM (nguoi dung 2026-12-06): khoi "xa_da_thoat_ly" trong
# file quy tac cua tung kich ban. Xa da qua nhanh tai G4/G6; re khoi 35L phai
# duoi 10 kt; G6 mat 80-85 s tu nguong toi khi roi han 35L. Khong co khoi do ->
# giu nguyen chuoi ban 40 va toc do lan chung.
# --------------------------------------------------------------------------
def chuoi_xa_da_tu(xdtl, loi: str) -> list[tuple[float, float, float]]:
    """Chuoi ADDWPT xa da + thoat ly [(lat, lon, spd_kt)] theo khoi quy tac (hoac ban 40)."""
    if not xdtl:
        return list(XA_DA_THOAT_LY[loi])
    ch = [(*diem_tren_tim_35L(m), sp) for m, sp in xdtl["chuoi"][loi]["tren_tim_35L"]]
    # Doan ngoai duong CHC (ghim 0 kt roi di tiep) giu nguyen tu chuoi ban 40.
    return ch + [q for q in XA_DA_THOAT_LY[loi] if abs(truc_35L(q[0], q[1])[1]) > 10.0]


def diem_re_tu(xdtl, loi: str):
    """Diem re khoi 35L (diem cuoi tren tim cua chuoi), None khi dung chuoi ban 40."""
    if not xdtl:
        return None
    return diem_tren_tim_35L(xdtl["chuoi"][loi]["tren_tim_35L"][-1][0])


def tuyen_tu_xong_xa_da(xdtl, loi: str, xong) -> list[tuple[float, float]]:
    """Tuyen MOVE tu diem xong xa da ve ben. Xong xa da truoc diem re (con tren
    tim 35L) thi lan tiep doc tim toi diem re roi moi re, khong cat cheo."""
    tuyen = tuyen_vao_ben(loi)
    if xong is None or xong[0] is None:
        return tuyen
    xong = tuple(xong)
    re = diem_re_tu(xdtl, loi)
    if re is not None and truc_35L(*xong)[0] < truc_35L(*re)[0] - 3.0:
        return [xong, re] + tuyen
    return [xong] + tuyen


def _cat_sau_moc(pts: list, moc: tuple, them_m: float):
    """Chia tuyen tai diem nam SAU diem gan moc nhat them `them_m` met (theo duong di)."""
    s, tot, doan = 0.0, (1e18, 0.0), []
    for a, b in zip(pts, pts[1:]):
        d = hav_m(a, b)
        doan.append((a, b, s, d))
        n = max(1, int(d))
        for k in range(n + 1):
            f = k / n
            kc = hav_m((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f), moc)
            if kc < tot[0]:
                tot = (kc, s + d * f)
        s += d
    s_cat = min(tot[1] + them_m, s)
    for i, (a, b, s0, d) in enumerate(doan):
        if s0 + d >= s_cat:
            f = (s_cat - s0) / d if d > 0 else 1.0
            p = (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)
            return pts[:i + 1] + [p], [p] + pts[i + 1:]
    return pts, [pts[-1]]


#: Tau den coi la "re xong" khi tam tau cach tim 35L tu muc nay (m): mep duong
#: CHC 22,5 m + 7,5 m (cung nguong 30 m cua muc B6 trong kiem chung).
RE_XONG_LECH_TIM_M = 30.0
#: Tang toc sau khi re xong: buoc tang toi da moi nhip MOVE (kt).
TANG_TOC_MOI_NHIP_KT = 3.0


def mau_vacate(tuyen: list, t0: float, moc: tuple, than_m: float, v_kt,
               v_sau_re_kt=None) -> list:
    """Chuoi mau MOVE tau den: tu dau tuyen toi khi DUOI tau vuot moc thoat ly
    them 5 m chay v_kt (re khoi 35L duoi 10 kt); phan con lai dung toc do lan
    chung. v_kt None -> nhu cu.

    v_sau_re_kt (nguoi dung 2026-12-06): khi tam tau da cach tim 35L tu
    RE_XONG_LECH_TIM_M tro len (re xong, ra khoi mep duong CHC) thi tang dan
    len v_sau_re_kt, khong lan 9 kt toi tan moc thoat ly nua.
    """
    if v_kt is None:
        return mau_theo_thoi_gian(tuyen, t0)
    p1, p2 = _cat_sau_moc(tuyen, moc, than_m + 5.0)
    if v_sau_re_kt is None:
        v_sau_re_kt = v_kt
    ra, t = [], t0
    v_now = v_kt
    da_re = False
    for x, y in zip(p1, p1[1:]):
        d = hav_m(x, y)
        if d < 0.5:
            continue
        hdg = _hdg(x, y)
        di = 0.0
        while di < d - 1e-6:
            f = di / d
            la, lo = x[0] + (y[0] - x[0]) * f, x[1] + (y[1] - x[1]) * f
            if not da_re and abs(truc_35L(la, lo)[1]) >= RE_XONG_LECH_TIM_M:
                da_re = True
            if da_re:
                v_now = min(v_sau_re_kt, v_now + TANG_TOC_MOI_NHIP_KT)
            ra.append((t, la, lo, hdg, v_now))
            di += v_now * KT * MOVE_DT
            t += MOVE_DT
    return ra + mau_theo_thoi_gian(p2, t)


def t_duoi_qua_moc(mau: list, moc: tuple, than_m: float, t0: float) -> float:
    """Thoi diem DUOI tau vuot moc: sau diem GAN MOC NHAT tren ca tuyen, lan dau cach moc > than_m.

    Khong dung cuc tieu cuc bo dau tien: khi tau lan doc tim 35L toi diem re,
    khoang cach toi moc giam roi tang nhe -> bao "da qua moc" luc chua re
    (do 2026-12-06: tau di len 35L khi tau den vua re vao G6)."""
    if not mau:
        return t0
    i_gan = min(range(len(mau)), key=lambda i: hav_m((mau[i][1], mau[i][2]), moc))
    for t, la, lo, _h, _s in mau[i_gan:]:
        if hav_m((la, lo), moc) > than_m:
            return t
    return mau[-1][0]


def diem_cuoi_thoat_ly(loi: str) -> tuple[float, float]:
    """Diem cuoi chuoi thoat ly (ban 40) -- noi tau chuyen sang MOVE."""
    la, lo, _s = XA_DA_THOAT_LY[loi][-1]
    return (la, lo)


def tuyen_vao_ben(loi: str) -> list[tuple[float, float]]:
    """Tu diem cuoi chuoi thoat ly, lan DOC duong lan E roi RE VUONG GOC vao ben.

    `doan_tuyen` tra ve diem cuoi la hinh chieu cua ben len tim E -- giu lai
    diem do lam diem re, roi moi noi vao ben. Lan dau toi bo diem chieu di
    (`[:-1]`) nen tau cat cheo tu giua duong lan vao thang ben; nguoi dung chi
    ra day la sai thuc te (2026-12-04): tau phai lan het doc duong lan roi re
    vuong goc vao vi tri do.
    """
    nhap = diem_cuoi_thoat_ly(loi)
    ben = BEN26 if loi == "G4" else BEN11
    doc_E = doan_tuyen("E", nhap, ben)          # diem cuoi = hinh chieu cua ben
    return [nhap] + doc_E[1:] + [ben]


# --------------------------------------------------------------------------
# Thoi gian lan
# --------------------------------------------------------------------------
def _goc(a, b, c) -> float:
    ax_, ay_ = xy(*a)
    bx_, by_ = xy(*b)
    cx_, cy_ = xy(*c)
    v1 = (bx_ - ax_, by_ - ay_)
    v2 = (cx_ - bx_, cy_ - by_)
    n1, n2 = math.hypot(*v1), math.hypot(*v2)
    if n1 < 1e-6 or n2 < 1e-6:
        return 0.0
    cs = max(-1.0, min(1.0, (v1[0] * v2[0] + v1[1] * v2[1]) / (n1 * n2)))
    return math.degrees(math.acos(cs))


def toc_do_tai(pts: list, i: int) -> float:
    """Toc do (m/s) tren doan i -> i+1. Giam toc khi doan toi la khuc re."""
    if 0 < i < len(pts) - 1 and _goc(pts[i - 1], pts[i], pts[i + 1]) > 25.0:
        return SPD_RE * KT
    if i + 2 < len(pts) and _goc(pts[i], pts[i + 1], pts[i + 2]) > 25.0:
        return SPD_RE * KT
    return SPD_THANG * KT


def mau_theo_thoi_gian(pts: list, t0: float) -> list[tuple[float, float, float, float, float]]:
    """Rai tuyen thanh cac mau cach nhau dung MOVE_DT giay.

    Tra ve [(t, lat, lon, hdg_deg, spd_kt)]. Mau cuoi LUON 0 kt (Guide 4.2).
    """
    ra = []
    t = t0
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        d = hav_m(a, b)
        if d < 0.5:
            continue
        v = toc_do_tai(pts, i)
        ax_, ay_ = xy(*a)
        bx_, by_ = xy(*b)
        hdg = (math.degrees(math.atan2(bx_ - ax_, by_ - ay_)) + 360) % 360
        n = max(1, int(math.ceil(d / (v * MOVE_DT))))
        for k in range(n):
            f = k / n
            la = a[0] + (b[0] - a[0]) * f
            lo = a[1] + (b[1] - a[1]) * f
            ra.append((t, la, lo, hdg, v / KT))
            t += MOVE_DT
    # Mau cuoi phai dat DUNG DIEM CUOI TUYEN, 0 kt.
    #
    # Vong lap tren dung f = k/n nen f KHONG BAO GIO bang 1 -- diem cuoi cua moi
    # doan khong duoc phat ra. Truoc day mau cuoi chi lap lai vi tri mau ap chot,
    # nen tau luon dung TRUOC dich. Voi doan ngan (2 diem) sai so chi 0,37 m nen
    # khong ai thay; voi doan dai hon da do duoc tau dung cach dau 35L 6 m va
    # lech tim 8,5 m. Dat thang toa do diem cuoi tuyen vao mau chot.
    if ra:
        cuoi = pts[-1]
        ra.append((t, cuoi[0], cuoi[1], ra[-1][3], 0.0))
    return ra


def vi_tri_luc(mau: list, t: float):
    """Vi tri cua tau tai thoi diem t theo chuoi mau (None neu ngoai khoang)."""
    if not mau or t < mau[0][0] or t > mau[-1][0]:
        return None
    i = min(int((t - mau[0][0]) / MOVE_DT), len(mau) - 1)
    if i + 1 < len(mau) and mau[i + 1][0] > mau[i][0]:
        f = (t - mau[i][0]) / (mau[i + 1][0] - mau[i][0])
        if 0.0 <= f <= 1.0:   # noi suy tuyen tinh giua hai mau MOVE
            return (mau[i][1] + f * (mau[i + 1][1] - mau[i][1]),
                    mau[i][2] + f * (mau[i + 1][2] - mau[i][2]))
    return (mau[i][1], mau[i][2])


# --------------------------------------------------------------------------
# Phat hien doi dau tren doan E
# --------------------------------------------------------------------------
def _tren_doan_E(p) -> bool:
    a, b = DOAN_DOI_DAU
    ax_, ay_ = xy(*a)
    bx_, by_ = xy(*b)
    px, py = xy(*p)
    dx, dy = bx_ - ax_, by_ - ay_
    l2 = dx * dx + dy * dy
    f = ((px - ax_) * dx + (py - ay_) * dy) / l2
    if not (0.0 <= f <= 1.0):
        return False
    return math.hypot(px - (ax_ + f * dx), py - (ay_ + f * dy)) <= 25.0


NGA_E4 = (16.04915, 108.20100)
#: Duoi muc nay thi hai tau chac chan cung duong lan / giao lo (E-D song song ~62 m).
NGUONG_SONG_SONG_M = 55.0
BAN_KINH_NGA_E4_M = 120.0


def _trong_vung_xet(p) -> bool:
    return _tren_doan_E(p) or hav_m(p, NGA_E4) <= BAN_KINH_NGA_E4_M


def co_doi_dau(mau_dep: list, mau_arr: list) -> tuple[bool, float, float]:
    """Hai tau co cung o tren doan E xet doi dau, gan hon muc phan cach khong?

    Do tren CHINH chuoi vi tri se phat ra bang MOVE, khong uoc luong.
    Tra ve (co_doi_dau, thoi_diem, khoang_cach_nho_nhat).
    """
    if not mau_dep or not mau_arr:
        return False, 0.0, 1e9
    t0 = max(mau_dep[0][0], mau_arr[0][0])
    t1 = min(mau_dep[-1][0], mau_arr[-1][0])
    gan_nhat, luc = 1e9, 0.0
    t = t0
    # Buoc 1 s (khong phai MOVE_DT): hai chuoi MOVE co the lech pha 1 s.
    # Xet ca vung NGA E4/E: tau den re tu E4 vao E ve ben 26 cat qua tau di
    # dang lan tren E -- do duoc 14,5 m o kich ban 4 phut (2026-12-06).
    while t <= t1:
        pd = vi_tri_luc(mau_dep, t)
        pa = vi_tri_luc(mau_arr, t)
        if pd and pa and _trong_vung_xet(pd) and _trong_vung_xet(pa):
            d = hav_m(pd, pa)
            if d < gan_nhat:
                gan_nhat, luc = d, t
        t += 1.0
    return gan_nhat < SEP_MAT_DAT_M, luc, gan_nhat


# --------------------------------------------------------------------------
# Sinh lenh .scn
# --------------------------------------------------------------------------
def fmt(t: float) -> str:
    t = max(0.0, t)
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = t % 60
    return f"{h:02d}:{m:02d}:{s:06.3f}"


def lenh_move(acid: str, mau: list) -> list[str]:
    return [f"{fmt(t)}>MOVE {acid},{la:.6f},{lo:.6f},0,{hdg:.1f},{spd:.1f},0"
            for t, la, lo, hdg, spd in mau]


#: Nhip ghim tau dung yen tai diem cho. Ghim bang lenh MOVE 0 kt chu KHONG trai
#: quang duong ngan ra suot thoi gian cho -- Guide muc 4.2 da do duoc tau dao
#: dong qua lai 294 m moi giay khi toc do lenh tut xuong 1,7 kt.
HOLD_DT = 10.0
#: Giu tau di trong mo phong du lau de LEO XONG toi muc bay cuoi SID.
#: 420 s la khong du: do duoc tau bi xoa o 9.480 ft khi dang leo deu 1.500 ft/ph,
#: trong khi leo tu 35 ft len 15.000 ft can gan 10 phut. Tinh theo toc do leo
#: thuc do duoc, cong them du tru.
DEP_KEEP_S = 780.0
ARR_KEEP_S = 30.0       # giu tau den sau khi toi ben roi xoa


def _hdg(a, b) -> float:
    ax_, ay_ = xy(*a)
    bx_, by_ = xy(*b)
    return (math.degrees(math.atan2(bx_ - ax_, by_ - ay_)) + 360) % 360


def t_het(mau: list) -> float:
    return mau[-1][0] if mau else 0.0


#: Khoi xa da / thoat ly cham cua CHINH kich ban nay (None -> chuoi ban 40).
XDTL = RULES.get("xa_da_thoat_ly")


def mau_tau_den(loi: str, xong, t0: float) -> list:
    """Chuoi MOVE tau den (A321 cua kich ban nay) tu diem xong xa da ve ben."""
    moc = MOC_G4 if loi == "G4" else MOC_G6
    return mau_vacate(tuyen_tu_xong_xa_da(XDTL, loi, xong), t0, moc, THAN_M,
                      float(XDTL["toc_do_vacate_kt"]) if XDTL else None,
                      XDTL.get("toc_do_sau_khi_re_xong_kt") if XDTL else None)


def lap_lich() -> dict:
    """Dung lich 4 tau. Tra ve dict mo ta day du de sinh lenh va de kiem chung."""
    calib = {}
    tep_calib = HERE / f"{TEN_KICH_BAN}.calib.json"
    if tep_calib.exists():
        calib = json.loads(tep_calib.read_text(encoding="utf-8"))
    # Thoi gian bay CADAS -> cham banh. Uoc luong ban dau; buoc hieu chuan se
    # DO bang mo phong that roi ghi de (Guide muc 4.3: uoc luong sai 52-85 s).
    t_bay = calib.get("thoi_gian_bay_CADAS_den_cham_banh_s", 450.0)
    def t_duoi_vuot_moc(loi: str, t0: float) -> float:
        """Thoi diem DUOI tau den vuot qua moc thoat ly G4/G6.

        TU TINH tu chuoi MOVE, khong hieu chuan. Ly do: moc nay phu thuoc chinh
        chuoi MOVE ma generator sinh ra, nen generator biet chinh xac. Ban
        HIEUCHUAN khong co MOVE nen tau dung han o cuoi chuoi xa da, cach moc
        G4 con 81 m -- do mai khong bao gio thay duoi vuot moc.
        """
        moc = MOC_G4 if loi == "G4" else MOC_G6
        d = xong_xa_da.get(loi, {})
        mau = mau_tau_den(loi, (d.get("lat"), d.get("lon")), t0)
        return t_duoi_qua_moc(mau, moc, THAN_M, t0)
    # Moc KY THUAT de chuyen tu dan duong sang MOVE: thoi diem tau XONG XA DA
    # (giam con <= 12 kt) KEM VI TRI that luc do. Phai co ca vi tri, vi chuoi
    # MOVE bat buoc bat dau dung cho tau dang dung (Guide muc 4.2).
    xong_xa_da = calib.get("xong_xa_da", {})

    CHO_E1 = dung_quy_trinh_cho_E1(RULES)
    T_RA_E = t_het(mau_theo_thoi_gian(tuyen_ra_toi_E1("E") if CHO_E1 else tuyen_ra_qua_E(), 0.0))
    T_RA_D = t_het(mau_theo_thoi_gian(tuyen_ra_toi_E1("D") if CHO_E1 else tuyen_ra_qua_D(), 0.0))
    T_CAT_35R = t_het(mau_theo_thoi_gian(tuyen_cat_qua_35R(), 0.0))
    T_LEN_CHC = t_het(mau_theo_thoi_gian(tuyen_len_duong_CHC(), 0.0))
    #: Quy trinh cho o E1: lan mot mach tu nut E/E1 len toi dau 35L.
    T_E1_LEN = t_het(mau_theo_thoi_gian(tuyen_E1_len_35L(), 0.0))
    TRE_QUA_THEM_S = RULES["dieu_kien_chuyen_pha"]["A_tau_di_duoc_phep_len_35L"]["pha_1_cat_qua_35R"][
        "tre_sau_khi_qua_them_s"]
    if CHO_E1:
        TRE_QUA_THEM_S = RULES["quy_trinh_tau_di"]["tre_sau_khi_tau_den_vuot_them_s"]

    DEM_TOI_CHO_S = 60.0     # tau di phai toi diem cho truoc khi tau den vuot them

    # Moc goc la TAU DI, khong phai tau den. Ly do: do duoc thoi gian lan ra
    # (416 s qua E, 448 s qua D) DAI HON thoi gian bay CADAS -> cham banh
    # (406 s do bang mo phong). Neu neo tau den vao t=0 thi tau di buoc phai
    # xuat phat truoc thoi diem 0 -- khong bieu dien duoc.
    def dung_lich(tuyen_dep: list[str], dem_toi_cho_s: float = DEM_TOI_CHO_S) -> dict:
        arr, dep = [], []
        # Ca HAI gian cach deu co dinh theo yeu cau: tau den cach nhau GIAN_ARR_S
        # tai CADAS, tau di cach nhau GIAN_DEP_S luc roi ben. Truoc 2026-12-05,
        # moc cham banh cua tau den i duoc neo vao thoi gian lan ra cua TAU DI i,
        # nen khi tau di doi sang tuyen D (dai hon E 32 s) thi tau den cung bi
        # day muon 32 s -- do duoc 572 s thay vi 540 s o bien the DROUTE. Loi an
        # suot thoi gian nhanh D chua kich hoat lan nao.
        # Nay: chenh lech do dai tuyen do thoi gian cho o diem cho hap thu. Moc
        # chung lay theo tau di can nhieu thoi gian nhat (bu >= 0), de MOI tau di
        # van toi diem cho truoc khi tau den vuot them it nhat DEM_TOI_CHO_S.
        # Khi moi tau di cung tuyen va GIAN_ARR_S == GIAN_DEP_S thi bu = 0.0 va
        # bieu thuc duoi day trung tung phep tinh voi ban cu (giu nguyen byte).
        t_ra = [T_RA_D if tuyen_dep[i] == "D" else T_RA_E for i in range(SO_CAP)]
        # Quy trinh cho o E1: moc chung KHONG phu thuoc lua chon E/D (lay tuyen
        # dai nhat cho moi tau). Neu khong, doi mot tau sang D lam ca lich tau den
        # truot so voi tau di 32 s -> ly do doi tuyen mat hieu luc, con tuyen D
        # lai cat tau den o nga E4 (do duoc 14,5 m o ban 4 phut 2026-12-06).
        t_ra_bu = [max(T_RA_D, T_RA_E)] * SO_CAP if CHO_E1 else t_ra
        bu = max([0.0] + [(t_ra_bu[i] - t_ra_bu[0]) + i * (GIAN_DEP_S - GIAN_ARR_S)
                          for i in range(SO_CAP)])
        for i in range(SO_CAP):
            T_RA = t_ra[i]
            t_roi_ben = i * GIAN_DEP_S
            t_vuot_them = i * GIAN_ARR_S + t_ra_bu[0] + dem_toi_cho_s + bu
            loi = "G4" if i % 2 == 0 else "G6"   # luan phien, dung quy luat cap 1-2
            t_toi_G = t_vuot_them + xong_xa_da.get(loi, {}).get("tre_s", 55.0)
            t_tl = t_duoi_vuot_moc(loi, t_toi_G)   # duoi tau den vuot moc thoat ly
            arr.append({
                "id": f"VN{101 + i}", "loai": ACTYPE, "loi_thoat": loi,
                "t_cadas": t_vuot_them - t_bay,
                "t_cham_banh": t_vuot_them, "t_vuot_them": t_vuot_them,
                "t_thoat_ly": t_tl,
                "t_toi_G": t_toi_G,
                "diem_xong_xa_da": (xong_xa_da.get(loi, {}).get("lat"),
                                    xong_xa_da.get(loi, {}).get("lon")),
                "ben_ve": "Gate 26" if loi == "G4" else "Gate 11",
            })
            # Ba pha tach biet (phuong an nguoi dung chon 2026-12-04):
            #  1) Roi diem cho tren E1 sau khi tau den qua them 5 giay, cat qua
            #     35R, DUNG tai diem cho 35L tren G1.
            #  2) Len long duong CHC chi khi tau den da thoat ly han.
            #  3) Chay da khi duoi tau den vuot moc thoat ly + 30 s.
            t_cat = t_vuot_them + TRE_QUA_THEM_S
            if CHO_E1:
                # Quy trinh cho o E1 (2026-12-06): roi E1 ngay khi tau den vuot
                # them, lan mot mach len dau 35L roi dung cho; chay da DUNG luc
                # duoi tau den vuot moc thoat ly + 30 s.
                dep.append({
                    "id": f"VN{201 + i}", "loai": ACTYPE, "sid": SID,
                    "t_roi_ben": t_roi_ben, "t_toi_cho": t_roi_ben + T_RA,
                    "t_cat_35R": t_cat, "t_lineup": t_cat,
                    "t_lineup_xong": t_cat + T_E1_LEN,
                    "t_chay_da": t_tl + TRE_HUAN_LENH_S,
                    "tuyen": tuyen_dep[i], "_doi_tuyen_vi": None,
                })
                continue
            t_len = max(t_tl, t_cat + T_CAT_35R)
            dep.append({
                "id": f"VN{201 + i}", "loai": ACTYPE, "sid": SID,
                "t_roi_ben": t_roi_ben, "t_toi_cho": t_roi_ben + T_RA,
                "t_cat_35R": t_cat,
                "t_lineup": t_len,
                "t_lineup_xong": t_len + T_LEN_CHC,
                "t_chay_da": max(t_tl + TRE_HUAN_LENH_S, t_len + T_LEN_CHC),
                "tuyen": tuyen_dep[i], "_doi_tuyen_vi": None,
            })
        return {"arr": arr, "dep": dep}

    # Chon tuyen E/D LAP DEN KHI HOI TU. Moi vong xet lai MOI tau di (ke ca tau
    # da doi sang D): neu di tuyen E thi co doi dau tren doan E voi lich hien tai
    # khong? Phai xet lai vi doi tuyen lam thay doi moc chung (bien bu trong
    # dung_lich), nen ly do doi tuyen cua vong truoc co the khong con dung voi
    # lich cuoi. Hoi tu = ket qua chon tuyen trung voi chinh lich sinh ra no.
    tuyen_dep = ["E"] * SO_CAP
    ly_do = [None] * SO_CAP
    dem_chon = DEM_TOI_CHO_S
    if CHO_E1:
        # Quy trinh cho o diem cho 35R tren E1 (2026-12-06): tau den ve ben 26 va
        # tau di roi ben 26 dung chung doan ben 26 - E4 - E. Lech pha den/di (thoi
        # gian tau di cho san o diem cho truoc khi tau den vuot them) duoc CHON
        # sao cho toan bo quang lan ra cua moi tau di (tuyen E) cach toan bo quang
        # lan vao cua moi tau den (ke ca ARR_KEEP_S dung o ben) >= SEP_MAT_DAT_M.
        # Do tren CHINH chuoi mau se phat ra MOVE, buoc 1 s, noi suy.
        import bisect

        def _vt(mau, t):
            ts = [m[0] for m in mau]
            if t < ts[0] or t > ts[-1]:
                return None
            k = bisect.bisect_right(ts, t) - 1
            if k >= len(mau) - 1:
                return (mau[-1][1], mau[-1][2])
            f = (t - ts[k]) / max(ts[k + 1] - ts[k], 1e-9)
            return (mau[k][1] + f * (mau[k + 1][1] - mau[k][1]),
                    mau[k][2] + f * (mau[k + 1][2] - mau[k][2]))

        _D_PL = [xy(*q) for q in doan_tuyen("D", NHAP_D, D_NAM)]

        def _tren_D(p_) -> bool:
            """Tau dang tren chinh duong lan D (song song E), khong phai san do
            hay doan sat nut Nhap D (verifier tinh la cung duong lan: do 57 m)."""
            if hav_m(p_, NHAP_D) < 150.0:   # gom ca khuc cua D cach Nhap D ~102 m
                return False
            px_, py_ = xy(*p_)
            for (ax_, ay_), (bx_, by_) in zip(_D_PL, _D_PL[1:]):
                dx_, dy_ = bx_ - ax_, by_ - ay_
                l2_ = dx_ * dx_ + dy_ * dy_
                f_ = max(0.0, min(1.0, ((px_ - ax_) * dx_ + (py_ - ay_) * dy_) / max(l2_, 1e-9)))
                if math.hypot(px_ - ax_ - f_ * dx_, py_ - ay_ - f_ * dy_) <= 15.0:
                    return True
            return False

        def _gan_nhat(m1, m2, song_song=False):
            """Lan vi pham dau tien (khoang cach, luc) hoac (1e9, 0). m1 = tau di.
            song_song: khi tau di dang tren chinh duong lan D thi hai tau di qua
            nhau tren hai duong lan song song (B11) -> nguong NGUONG_SONG_SONG_M."""
            t0, t1 = max(m1[0][0], m2[0][0]), min(m1[-1][0], m2[-1][0])
            best, t = (1e9, 0.0), t0
            while t <= t1:
                p1 = _vt(m1, t)
                d_ = hav_m(p1, _vt(m2, t))
                ng = NGUONG_SONG_SONG_M if (song_song and _tren_D(p1)) else SEP_MAT_DAT_M
                if d_ < ng and d_ < best[0]:
                    best = (d_, t)
                t += 1.0
            return best

        def _chon_tuyen(lich_):
            """Moi tau di: tuyen E neu khong xung dot, khong thi D. Tra ve
            (tuyen, ly_do, None) hoac (None, None, (dep, arr, m, luc)) neu ca
            hai tuyen deu xung dot."""
            mau_a = []
            for a_ in lich_["arr"]:
                ma = mau_tau_den(a_["loi_thoat"], a_["diem_xong_xa_da"], a_["t_toi_G"])
                mau_a.append((a_["id"], ma + [(ma[-1][0] + ARR_KEEP_S,) + tuple(ma[-1][1:])]))
            tuyen_, ly_, mau_truoc = [], [], None
            for d_ in lich_["dep"]:
                xd_E = None
                for q in ("E", "D"):
                    md = mau_theo_thoi_gian(tuyen_ra_toi_E1(q), d_["t_roi_ben"])
                    xd = None
                    doi = list(mau_a) + ([("tau di truoc", mau_truoc)] if mau_truoc else [])
                    for ten, ma in doi:
                        if ma[-1][0] < md[0][0] or md[-1][0] < ma[0][0]:
                            continue
                        gan, luc = _gan_nhat(md, ma, song_song=(q == "D"))
                        if gan < 1e9:
                            xd = (d_["id"], ten, gan, luc)
                            break
                    if xd is None:
                        tuyen_.append(q)
                        ly_.append(None if q == "E" else
                                   f"tuyen E gap {xd_E[1]} luc {fmt(xd_E[3])}, cach nhau {xd_E[2]:.0f} m "
                                   f"< {SEP_MAT_DAT_M:.1f} m")
                        mau_truoc = md
                        break
                    if q == "E":
                        xd_E = xd
                else:
                    return None, None, xd
            return tuyen_, ly_, None

        thu = []
        for dem in range(int(DEM_TOI_CHO_S), int(DEM_TOI_CHO_S) + 241, 2):
            tuyen_moi, ly_moi_, xd = _chon_tuyen(dung_lich(tuyen_dep, float(dem)))
            if xd is None:
                dem_chon = float(dem)
                tuyen_dep, ly_do = tuyen_moi, ly_moi_
                break
            thu.append((dem, xd))
        else:
            raise SystemExit("Khong tim duoc lech pha den/di nao tranh duoc xung dot mat dat: "
                             + "; ".join(f"{x[0]} s: {x[1][0]}-{x[1][1]} {x[1][2]:.0f} m luc {x[1][3]:.0f}" for x in thu[::12]))
        if thu:
            print(f"  Lech pha den/di: tau di cho san o diem cho {dem_chon:.0f} s truoc khi tau den "
                  f"vuot them (thu {len(thu)} gia tri nho hon deu xung dot, vd {thu[0][1][0]}-"
                  f"{thu[0][1][1]} cach {thu[0][1][2]:.0f} m)")
    for _vong in range(6 if not CHO_E1 else 0):
        lich = dung_lich(tuyen_dep)
        moi, ly_moi = [], []
        for i, d in enumerate(lich["dep"]):
            mau_dep = mau_theo_thoi_gian(tuyen_ra_toi_E1("E") if CHO_E1 else tuyen_ra_qua_E(),
                                         d["t_roi_ben"])
            chon, ly = "E", None
            # Quy trinh cho o E1 + thoat ly cham (2026-12-06): doi sang D lam
            # moc chung `bu` doi ca lich, va voi lich moi tuyen E lai khong vuong
            # -> lap E/D vo han. Da doi sang D thi GIU D (don dieu nen hoi tu);
            # tuyen D duoc kiem lai doc lap trong mo phong (B3/B10).
            # (2026-12-06: moc chung khong con phu thuoc E/D o che do cho E1,
            # nen khong can "da D thi giu D" nua; tuyen D cung phai duoc kiem.)
            mau_arrs = [(a, mau_tau_den(a["loi_thoat"], a["diem_xong_xa_da"], a["t_toi_G"]))
                        for a in lich["arr"]]
            for a, mau_arr in mau_arrs:
                va, luc, gan = co_doi_dau(mau_dep, mau_arr)
                if va:
                    chon = "D"
                    ly = (f"doi dau {a['id']} tren doan E/nga E4 luc {fmt(luc)}, "
                          f"cach nhau {gan:.0f} m < {SEP_MAT_DAT_M:.1f} m")
                    break
            if chon == "D" and CHO_E1:
                mau_D = mau_theo_thoi_gian(tuyen_ra_toi_E1("D"), d["t_roi_ben"])
                for a, mau_arr in mau_arrs:
                    va, luc, gan = co_doi_dau(mau_D, mau_arr)
                    if va:
                        raise SystemExit(f"{d['id']}: ca tuyen E ({ly}) lan tuyen D (gap {a['id']} "
                                         f"luc {fmt(luc)}, {gan:.0f} m) deu xung dot.")
            moi.append(chon)
            ly_moi.append(ly)
        if moi == tuyen_dep:
            ly_do = ly_moi
            break
        tuyen_dep, ly_do = moi, ly_moi
    else:
        if not CHO_E1:
            raise SystemExit(f"Chon tuyen E/D khong hoi tu sau 6 vong: {tuyen_dep}")
    lich = dung_lich(tuyen_dep, dem_chon)
    # Doi CA LICH sao cho moc som nhat >= 0. Neu de gia tri am thi ham fmt() kep
    # ve 0 va GIAN CACH BI CO LAI -- da do duoc tau den cach nhau 216 s thay vi
    # 240 s vi tau den #1 tinh ra -24 s.
    som_nhat = min([a["t_cadas"] for a in lich["arr"]] + [d["t_roi_ben"] for d in lich["dep"]])
    if som_nhat < 0:
        bu = -som_nhat
        for a in lich["arr"]:
            for k in ("t_cadas", "t_cham_banh", "t_vuot_them", "t_thoat_ly", "t_toi_G"):
                a[k] += bu
        for d in lich["dep"]:
            for k in ("t_roi_ben", "t_toi_cho", "t_cat_35R", "t_lineup",
                      "t_lineup_xong", "t_chay_da"):
                d[k] += bu
    for i, d in enumerate(lich["dep"]):
        d["_doi_tuyen_vi"] = ly_do[i]
        if d["t_toi_cho"] > d["t_cat_35R"] + 0.5:
            raise SystemExit(f"{d['id']}: toi diem cho tren E1 {fmt(d['t_toi_cho'])} > duoc "
                             f"phep cat qua 35R {fmt(d['t_cat_35R'])} -- khong kip.")
        if not CHO_E1 and d["t_cat_35R"] + T_CAT_35R > d["t_lineup"] + 0.5:
            raise SystemExit(f"{d['id']}: cat qua 35R xong {fmt(d['t_cat_35R'] + T_CAT_35R)} > "
                             f"duoc phep len 35L {fmt(d['t_lineup'])} -- khong kip.")
        if d["t_lineup_xong"] > d["t_chay_da"] + 0.5:
            raise SystemExit(f"{d['id']}: len toi dau 35L {fmt(d['t_lineup_xong'])} > duoc phep "
                             f"chay da {fmt(d['t_chay_da'])} -- khong kip.")
    lich.update({"t_bay": t_bay, "xong_xa_da": xong_xa_da,
                 "T_RA_E": T_RA_E, "T_RA_D": T_RA_D,
                 "T_LEN_CHC": T_E1_LEN if CHO_E1 else T_LEN_CHC,
                 "quy_trinh_tau_di": KIEU_CHO_E1 if CHO_E1 else "ba_pha_cho_35R_cho_35L",
                 "tre_qua_them_s": TRE_QUA_THEM_S})
    return lich


def lenh_arr(a: dict, star: list, alt: dict, coords: dict) -> list[tuple[float, str]]:
    """CRE tai CADAS -> STAR + ILS V 35L -> thoat ly -> lan ve ben -> DEL."""
    L = []
    la, lo = coords[star[0]]
    nxt = coords[star[1]]
    nguong = NGUONG_35L
    spd0 = ias_theo_cu_ly(hav_m((la, lo), nguong) / 1852.0)
    L.append((a["t_cadas"], f"# {a['id']} {a['loai']} -- xuat hien CADAS, STAR DOTEN + "
                            f"{RULES['tau_den']['phuong_thuc_tiep_can']}; thoat ly {a['loi_thoat']} "
                            f"ve {a['ben_ve']}"))
    L.append((a["t_cadas"], f"CRE {a['id']},{a['loai']},{la:.6f},{lo:.6f},"
                            f"{_hdg((la, lo), nxt):.1f},{alt[star[0]]:.0f},{spd0}"))
    # Khong che CA cao do VA toc do tai tung diem. Chi dat cao do roi tha toc do
    # cho VNAV tu lo thi tau giu nguyen toc do ban dau den tan nguong -- nguoi
    # dung chi ra "toc do tiep can chua chinh xac" (2026-12-04). Toc do noi suy
    # tu Vstall that cua A321 trong BADA, xem file quy tac.
    for ten in star[1:]:
        p = coords[ten]
        spd = ias_theo_cu_ly(hav_m(p, nguong) / 1852.0)
        L.append((a["t_cadas"], f"{a['id']} ADDWPT {p[0]:.6f},{p[1]:.6f} {alt[ten]:.0f} {spd}"))
    # Noi tiep chuoi XA DA + THOAT LY (nguyen van tu ban 40). Khong co doan nay
    # thi nguong 35L la waypoint cuoi va engine XOA TAU ngay khi toi noi
    # (Guide muc 4.1).
    for la_, lo_, spd in chuoi_xa_da_tu(XDTL, a["loi_thoat"]):
        L.append((a["t_cadas"], f"{a['id']} ADDWPT {la_:.6f},{lo_:.6f} 0 {spd}"))
    L.append((a["t_cadas"], f"{a['id']} LNAV ON"))
    L.append((a["t_cadas"], f"{a['id']} VNAV ON"))

    # CHE DO HIEU CHUAN: khong phat lenh MOVE nao cho tau den, chi de dan duong
    # chay. BAT BUOC phai co che do nay -- neu do moc "tau toi cuoi chuoi thoat
    # ly" tren tep DA CO lenh MOVE thi phep do ghi lai chinh HAU QUA cua viec
    # MOVE keo tau, roi lan sinh sau keo con som hon: mot vong lap tu cung co.
    # Da do duoc hau qua: MOVE dat tau o doc 2100 m trong khi tau that moi o doc
    # 715 m va con 120 kt -- bi keo 1400 m trong 1 giay (2962 kt).
    if CHE_DO_HIEU_CHUAN:
        L.append((a["t_cham_banh"] + 600.0, f"DEL {a['id']}"))
        return L

    # Dan duong chay het chuoi thoat ly cua ban 40 (ket thuc bang diem 0 kt roi
    # 8 kt), roi moi chuyen sang MOVE de lan ve ben.
    L.append((a["t_toi_G"], f"{a['id']} LNAV OFF"))
    L.append((a["t_toi_G"], f"{a['id']} VNAV OFF"))
    # Tuyen MOVE bat dau tu DUNG VI TRI tau dang dung (do bang hieu chuan), roi
    # moi noi ve duong lan E. Truoc day tuyen bat dau tai diem cuoi chuoi ADDWPT
    # cua ban 40 -- cho tau CHUA BAO GIO toi, nen lenh MOVE dau tien keo tau
    # 1.400 m trong 1 giay (2962 kt), dung hien tuong nguoi dung thay: tau bien
    # mat luc con 120 kt roi hien ra o G4/G6.
    mau = mau_tau_den(a["loi_thoat"], a.get("diem_xong_xa_da"), a["t_toi_G"])
    L += mau_thanh_lenh(a["id"], mau)
    L.append((t_het(mau) + ARR_KEEP_S, f"DEL {a['id']}"))
    return L


def mau_thanh_lenh(acid: str, mau: list) -> list[tuple[float, str]]:
    """Chuoi mau -> [(thoi diem, lenh MOVE)] de tron chung voi cac lenh khac."""
    return [(t, f"MOVE {acid},{la:.6f},{lo:.6f},0,{hdg:.1f},{spd:.1f},0")
            for t, la, lo, hdg, spd in mau]


def ghim_thanh_lenh(acid: str, p, hdg: float, t0: float, t1: float
                    ) -> list[tuple[float, str]]:
    """Ghim tau dung yen tai cho tu t0 den t1 (lenh MOVE 0 kt)."""
    ra, t = [], t0
    while t < t1 - 1e-6:
        ra.append((t, f"MOVE {acid},{p[0]:.6f},{p[1]:.6f},0,{hdg:.1f},0.0,0"))
        t += HOLD_DT
    return ra


def lenh_dep(d: dict, sid_chain: list) -> list[tuple[float, str]]:
    """CRE tai ben -> lan ra -> cho -> len 35L -> chay da -> SID -> DEL."""
    L = []
    cho_E1 = dung_quy_trinh_cho_E1(RULES)
    if cho_E1:
        tuyen = tuyen_ra_toi_E1(d["tuyen"])
    else:
        tuyen = tuyen_ra_qua_D() if d["tuyen"] == "D" else tuyen_ra_qua_E()
    ghi_chu = f"tuyen {d['tuyen']}"
    if d["_doi_tuyen_vi"]:
        ghi_chu += f" (doi tu E sang D: {d['_doi_tuyen_vi']})"
    L.append((d["t_roi_ben"], f"# {d['id']} {d['loai']} -- ben 26, SID {d['sid']}, {ghi_chu}; "
                              f"toi diem cho {fmt(d['t_toi_cho'])}, len 35L {fmt(d['t_lineup'])}, "
                              f"chay da {fmt(d['t_chay_da'])}"))
    L.append((d["t_roi_ben"], f"CRE {d['id']},{d['loai']},{BEN26[0]:.6f},{BEN26[1]:.6f},"
                              f"{_hdg(BEN26, tuyen[1]):.1f},0,0"))
    L.append((d["t_roi_ben"], f"TAXIOFF {d['id']}"))

    mau = mau_theo_thoi_gian(tuyen, d["t_roi_ben"])
    L += mau_thanh_lenh(d["id"], mau)
    if cho_E1:
        L += lenh_cho_E1_len_35L(d, tuyen, t_het(mau))
        return L + lenh_chay_da(d, sid_chain)
    # 1) Cho tai diem cho tren E1 den khi tau den bay qua them 35L duoc 5 giay.
    hdg_cho = RULES["tuyen_lan_ra_mac_dinh_qua_E"]["diem"][-1]["huong_mui_deg"]
    L += ghim_thanh_lenh(d["id"], CHO_35R, hdg_cho, t_het(mau), d["t_cat_35R"])
    # 2) Cat qua 35R, DUNG tai diem cho 35L tren G1 -- chua vao long duong CHC.
    mau2 = mau_theo_thoi_gian(tuyen_cat_qua_35R(), d["t_cat_35R"])
    L += mau_thanh_lenh(d["id"], mau2)
    L += ghim_thanh_lenh(d["id"], CHO_35L, _hdg(CHO_35R, CHO_35L),
                         t_het(mau2), d["t_lineup"])
    # 3) Len long duong CHC khi tau den da thoat ly han, roi dung cho chay da.
    mau3 = mau_theo_thoi_gian(tuyen_len_duong_CHC(), d["t_lineup"])
    L += mau_thanh_lenh(d["id"], mau3)
    L += ghim_thanh_lenh(d["id"], LINEUP, HDG_35L, t_het(mau3), d["t_chay_da"])
    return L + lenh_chay_da(d, sid_chain)


def lenh_cho_E1_len_35L(d: dict, tuyen_ra: list, t_toi_E1: float, rules: dict | None = None
                        ) -> list[tuple[float, str]]:
    """Dung cho tai diem cho 35R tren E1 -> lan len 35L -> dung cho tren 35L toi luc chay da."""
    # Huong mui khi dung cho: lay tu quy tac (nguoi dung 2026-12-06: 263 do),
    # neu khong co thi theo doan cuoi cua tuyen lan toi.
    hdg = (rules or RULES).get("quy_trinh_tau_di", {}).get("diem_cho", {}).get("huong_mui_deg")
    hdg = float(hdg) if hdg is not None else huong_cho_E1(tuyen_ra)
    L = ghim_thanh_lenh(d["id"], CHO_35R, hdg, t_toi_E1, d["t_lineup"])
    mau = mau_theo_thoi_gian(tuyen_E1_len_35L(), d["t_lineup"])
    L += mau_thanh_lenh(d["id"], mau)
    L += ghim_thanh_lenh(d["id"], LINEUP, HDG_35L, t_het(mau), d["t_chay_da"])
    return L


def lenh_chay_da(d: dict, sid_chain: list) -> list[tuple[float, str]]:
    """Chay da + SID (dung chung cho ca hai quy trinh len duong CHC)."""
    L = []
    # Chay da theo SID BUNTA 2G. Diem dau cua SID (DN456) nam NGAY TREN tim 35L
    # cach nguong 2089 m -- do chinh la diem roi dat that cua phuong thuc, nen
    # KHONG phai tu chen diem roi dat nhu khi dung SADIN1G. Tau chay thang doc
    # truc toi do roi moi leo theo SID, khong re ngay sau khi roi dat.
    spd0 = 250
    L.append((d["t_chay_da"], f"{d['id']} DELRTE"))
    L.append((d["t_chay_da"], f"{d['id']} ADDWPT {DIEM_ROI_DAT[0]:.6f},{DIEM_ROI_DAT[1]:.6f} "
                              f"{LIFTOFF_FT:.0f} {spd0}"))
    # Cac diem SID phia sau chi co hinh hoc (KMZ khong co cao do). Phai dat MOT
    # rang buoc cao do o cuoi SID, neu khong VNAV khong co muc tieu nao de leo:
    # da do duoc tau giu nguyen 35 ft suot 16 NM o 250 kt. Gia tri FL150 do
    # NGUOI DUNG chi dinh, khong phai trich AIP -- xem file quy tac.
    for i, (la, lo) in enumerate(sid_chain):
        cuoi = i == len(sid_chain) - 1
        if cuoi:
            L.append((d["t_chay_da"], f"{d['id']} ADDWPT {la:.6f},{lo:.6f} {FL_CUOI_SID:.0f}"))
        else:
            L.append((d["t_chay_da"], f"{d['id']} ADDWPT {la:.6f},{lo:.6f}"))
    L.append((d["t_chay_da"], f"{d['id']} LNAV ON"))
    L.append((d["t_chay_da"], f"{d['id']} VNAV ON"))
    # Guide 4.1: thieu SPD ngay sau VNAV ON thi toc do ket o gia tri rong.
    L.append((d["t_chay_da"], f"{d['id']} SPD {spd0}"))
    # Dat cao do muc tieu de tau leo voi toc do leo tu nhien cua BADA, thay vi
    # trai deu doan leo suot ca chang SID dai 70 km.
    L.append((d["t_chay_da"], f"{d['id']} ALT {FL_CUOI_SID:.0f}"))
    L.append((d["t_chay_da"] + DEP_KEEP_S, f"DEL {d['id']}"))
    return L


def nap_sid_kmz(ten: str) -> list[tuple[float, float]]:
    """Hinh hoc SID tu du lieu KMZ, xep theo chieu bay RA khoi san bay.

    KMZ luu moi chang la mot feature rieng, chieu khong bao dam, va KHONG co cao
    do (Guide Phan 5). O day chi lay HINH HOC; cao do de VNAV tu lo.
    """
    idx = json.loads((REPO / "WebATM/static/data/vatm_kmz/procedures_index.json")
                     .read_text(encoding="utf-8"))
    ids = set(idx["VVDN"]["SID"][ten])
    g = json.loads((REPO / "WebATM/static/data/vatm_kmz/procedures_by_airport/"
                           "vatm_procedures_VVDN.geojson").read_text(encoding="utf-8"))
    doan = []
    for f in g["features"]:
        if f["properties"].get("id") not in ids:
            continue
        c = f["geometry"]["coordinates"]
        pts = c if f["geometry"]["type"] == "LineString" else c[0]
        doan.append([(p[1], p[0]) for p in pts])
    # KMZ co chang TRUNG TEN nhung KHAC HINH HOC: 'CF DN456' co hai ban, mot ban
    # tu doc 32,8 km va mot ban tu doc 28,5 km, deu ket thuc tai DN456. Chi MOT
    # trong hai noi tiep duoc voi chang 'DN456-HOKIN' phia sau; ban kia la nhanh
    # khac cua phuong thuc. Xep theo cu ly tang dan KHONG giai quyet duoc (da
    # thu: chuoi di ra 32,8 km roi quay nguoc ve 28,8 km).
    #
    # Cach dung: tim CHUOI NOI LIEN MACH DAI NHAT xuat phat tu diem roi dat.
    # So chang rat it nen duyet vet can la du.
    def noi_duoc(a, b):
        return hav_m(a, b) < 50.0

    # Khu chang TRUNG LAP truoc khi noi: 'DN456-HOKIN' co hai ban gan nhu giong
    # het nhau (chi khac chu so thap phan cuoi). De ca hai thi chuoi "dai nhat"
    # se di ra HOKIN roi QUAY NGUOC ve bang ban kia -- da do duoc chuoi 68 diem
    # vong lai nhu vay. Hai chang coi la trung neu CA HAI MUT khop nhau.
    loc = []
    for d in doan:
        trung = False
        for e in loc:
            if ((noi_duoc(d[0], e[0]) and noi_duoc(d[-1], e[-1]))
                    or (noi_duoc(d[0], e[-1]) and noi_duoc(d[-1], e[0]))):
                trung = True
                break
        if not trung:
            loc.append(d)
    doan = loc

    def duyet(chuoi, con_lai):
        tot = chuoi
        for i, d in enumerate(con_lai):
            for nguoc in (False, True):
                dd = d[::-1] if nguoc else d
                if not noi_duoc(chuoi[-1], dd[0]):
                    continue
                thu = duyet(chuoi + dd[1:], con_lai[:i] + con_lai[i + 1:])
                if len(thu) > len(tot):
                    tot = thu
        return tot

    # Chang khoi dau: chang co mut trung diem roi dat.
    bat_dau = []
    for i, d in enumerate(doan):
        for nguoc in (False, True):
            dd = d[::-1] if nguoc else d
            if noi_duoc(dd[0], DIEM_ROI_DAT):
                bat_dau.append((dd, doan[:i] + doan[i + 1:]))
    if not bat_dau:
        raise SystemExit(f"SID {ten}: khong chang nao bat dau tu diem roi dat.")
    chuoi = max((duyet(dd, con) for dd, con in bat_dau), key=len)

    ra = []
    for p in chuoi:
        if hav_m(p, DIEM_ROI_DAT) < 50:
            continue
        if ra and hav_m(ra[-1], p) < 50:
            continue
        ra.append(p)
    # Kiem tra don dieu: moi buoc phai di xa them, va khong duoc re gap qua.
    for i in range(len(ra) - 2):
        a, b, c = ra[i], ra[i + 1], ra[i + 2]
        ax_, ay_ = xy(*a)
        bx_, by_ = xy(*b)
        cx_, cy_ = xy(*c)
        v1 = (bx_ - ax_, by_ - ay_)
        v2 = (cx_ - bx_, cy_ - by_)
        n1, n2 = math.hypot(*v1), math.hypot(*v2)
        if n1 < 1 or n2 < 1:
            continue
        cs = (v1[0] * v2[0] + v1[1] * v2[1]) / (n1 * n2)
        if cs < -0.5:        # doi chieu hon 120 do -> chuoi bi xep sai
            raise SystemExit(
                f"SID {ten}: chuoi diem khong don dieu tai diem {i + 1} "
                f"({b[0]:.5f},{b[1]:.5f}) -- cach xep theo cu ly khong dung cho "
                f"phuong thuc nay, phai noi chang theo thu tu that.")
    return ra


def main() -> None:
    from WebATM.server.vvdn_procedures import _ALT_FT, _WP_COORDS

    star = RULES["tau_den"]["chuoi_STAR"]
    lich = lap_lich()
    sid_chain = nap_sid_kmz(SID)

    L: list[tuple[float, str]] = []
    for a in lich["arr"]:
        L += lenh_arr(a, star, _ALT_FT, _WP_COORDS)
    for d in lich["dep"]:
        L += lenh_dep(d, sid_chain)
    L.sort(key=lambda x: (x[0], not x[1].startswith("#")))

    dong = [f"00:00:00.000>DTMULT 1"]
    dong += [f"{fmt(t)}>{c}" for t, c in L]

    tep = HERE / (f"{TEN_KICH_BAN}_HIEUCHUAN.scn" if CHE_DO_HIEU_CHUAN
                  else f"{TEN_KICH_BAN}.scn")
    if tep.exists():
        bak = HERE / "Backup"
        bak.mkdir(exist_ok=True)
        (bak / f"{TEN_KICH_BAN}.scn.bak").write_text(tep.read_text(encoding="utf-8"),
                                                     encoding="utf-8")
    tep.write_text("\n".join(dong) + "\n", encoding="utf-8")

    (HERE / f"{TEN_KICH_BAN}.plan.json").write_text(
        json.dumps(lich, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"\nDa ghi {tep.name}: {len(dong)} lenh, {tep.stat().st_size:,} byte")
    print(f"  Thoi gian lan ra qua E: {lich['T_RA_E']:.0f} s | qua D: {lich['T_RA_D']:.0f} s"
          f" | len CHC: {lich['T_LEN_CHC']:.0f} s")
    for a in lich["arr"]:
        print(f"  {a['id']}: CADAS {fmt(a['t_cadas'])} -> cham banh {fmt(a['t_cham_banh'])}"
              f" -> thoat ly {a['loi_thoat']} {fmt(a['t_thoat_ly'])} -> {a['ben_ve']}")
    for d in lich["dep"]:
        print(f"  {d['id']}: roi ben {fmt(d['t_roi_ben'])} (tuyen {d['tuyen']})"
              f" -> diem cho {fmt(d['t_toi_cho'])} -> lineup {fmt(d['t_lineup'])}"
              f" -> chay da {fmt(d['t_chay_da'])}")
        if d["_doi_tuyen_vi"]:
            print(f"        ly do doi tuyen: {d['_doi_tuyen_vi']}")


if __name__ == "__main__":
    main()
