"""Kiem chung DOC LAP kich ban TSNLT-25-23-CHIA48 (48 lan chuyen chia ra hai san bay).

Buoc 5/7. Bo kiem nay TU DOC ho so luat + TU DOC tep .scn + TU CHAY mo phong
headless roi TU TINH LAI moi so lieu. KHONG import bat ky module nao cua bo sinh
(_gen_tsnlt_chia48.py, _build_tsnlt_chia48_*.py, _probe_tsnlt_chia48.py,
_tsn48_common.py, _gen_vvlt_*). Tep .chains.json / .plan.json / .probe.json neu
co doc thi CHI de DOI CHIEU, khong bao gio lay lam ket qua.

BA DIEU PHAI TU TINH LAI, KHONG DUOC TIN HO SO LUAT
---------------------------------------------------
(a) NHANH NAO LA SAN NAO. Lan 96 chuyen phan nhanh bang HAU TO 'T' cua callsign.
    Kich ban chia doi KHONG con hau to (moi callsign chi xuat hien mot lan), nen
    bo kiem phan nhanh bang HINH HOC: lay cu ly nho nhat tu MOI vi tri cua tau
    (CRE + ADDWPT + MOVE) toi nguong 25R va toi nguong 23R, gan cho san gan hon.
    Chenh lech phai du lon (do duoc: 0,0-6,4 km so voi 20+ NM) thi moi nhan.
(b) PHAN CHIA 48 LAN CHUYEN. Bo kiem TU AP quy tac muc 5.6.2 len cac truong
    NGUYEN THUY cua ho so khao sat (pham_vi / hang_VN / cu_ly_lon_vong_km), chu
    KHONG doc truong ket luan `san_bay_sau_phan_chia`. Voi 9 chuyen thieu O/D,
    quy uoc quoc tich hang duoc ap lai tu ma hang + danh sach ma hang Viet Nam
    cua chinh ho so khao sat.
(c) BANG CHIA TAI. Bo kiem TU CHEP LAI so lieu Bang 31 / Bang 12 / Bang 40 va TU
    VIET LAI phep chia phan du lon nhat, roi so voi so dem tu than .scn.

=====================  CAC BAY DO LUONG DA XU LY (muc 4.4)  =====================
(1) TAU DA CHAM BANH KHONG PHAI LA TAU DANG BAY. Phep do phan cach giua hai san
    va giua hai lan ha canh chi xet mau co cao do > 10 ft.
(2) TROI DAT do bang DICH CHUYEN GIUA HAI MAU, khong dung toc do tuc thoi cua
    engine (tai buoc co lenh MOVE engine quy quang duong ra toc do cua mot buoc
    0,05 s -> bao hang nghin kt).
(3) CONG 10 NM / 5 NM chi do TREN DOAN TIEP CAN CHOT (sau fix hoi tu).
(4) MOC QUA FIX lay theo cu ly toi fix CUC TIEU (noi suy parabol tren BINH
    PHUONG cu ly) -- fly-by cat goc nen tau khong bay xuyen tam fix.
(5) THU TU LENH trong cung mot moc gio la THU TU TRONG TEP: phep kiem SPD phai
    sap theo khoa (moc gio, SO DONG), neu khong se bao oan 15 lenh SPD khoi hanh.
(6) KHE THOI GIAN KHONG LIEN TUC. Sau khi chia, gian cach giua hai chuyen lien
    tiep CUNG MOT SAN la BOI SO cua 150 s chu khong phai dung 150 s. Phep kiem
    cham "boi so nguyen cua 150 s", khong cham "bang 150 s".

Chay:
  .venv/Scripts/python.exe "FTS Server/scenario/_verify_tsnlt_chia48.py" --static
  .venv/Scripts/python.exe "FTS Server/scenario/_verify_tsnlt_chia48.py"
  (them --reuse de dung lai tep .track.json da co)
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
FTS = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(FTS, ".."))

TEN = "TSNLT-25-23-CHIA48"
SCN = os.path.join(HERE, "Kich_ban_TSN-LT_NEW", f"{TEN}.scn")
SCN_IC = f"Kich_ban_TSN-LT_NEW/{TEN}"          # KHONG tien to 'scenario/'
RULES = os.path.join(HERE, "tsnlt_chia48_25_23_rules.json")
KHAO_SAT = os.path.join(HERE, "tsnlt_chia48_rules.json")
R_TSN48 = os.path.join(HERE, "vvts_48f_rules.json")
SYNONYM = os.path.join(FTS, "bluesky", "resources", "performance", "BADA", "SYNONYM.NEW")
SETTINGS = os.path.join(FTS, "settings.cfg")
TRACK = os.path.join(HERE, f"{TEN}.track.json")
OUT = os.path.join(HERE, f"{TEN}.kiemchung.json")

# ------------------------------------------------------------- tham so thiet ke
TONG_LAN_CHUYEN = 48            # BAT BIEN quan trong nhat cua kich ban nay
T_END = 5300.0                  # lenh cuoi cua .scn o 5192,7 s
DT_MAU = 1.0
GIAN_CACH_S = 150.0
DUNG_SAI_GIAN_CACH_S = 2.0
CAO_DO_FIX_FT = 3000.0
DUNG_SAI_CAO_DO_FT = 100.0
VNAV_LAI_MIN_S, VNAV_LAI_MAX_S = 15.0, 30.0
TOL_FIX_NM = 0.20
NGUONG_BAY_FT = 10.0
ZONER_NM = 3.0
ZONEDH_FT = 1000.0
R_CUA_RA_NM = 15.0
R_DIEM_CHUNG_NM = 20.0          # ban kinh quanh BIXEX / ANHOA (muc 25)
CHENH_CAO_LD4_FT = 1000.0
NHAY_TOI_DA_NM = 2.0
CONG = ((10.0, 160.0, 180.0), (5.0, 150.0, 160.0))
NUA_RONG_CHC_M = 30.0           # nua be rong mat duong + le, de nhan "tren CHC"

# Toa do fix cong bo — vatm_procedures_VVTS/VVLT.geojson (doi chieu o muc 9/10).
IAF_TSN = {"VAVLA": (11.07298, 106.92295), "GUTAX": (10.54533, 106.45138),
           "MOXEB": (10.89944, 106.46278)}
CUA_VAO_TSN = {"VAVLA": "TS-GA01", "GUTAX": "TS-GA02", "MOXEB": "TS-GA03"}
IAF_LT = {"TEGAR": (11.07976, 107.60214), "DUKEK": (10.63721, 107.14898),
          "AKVUK": (10.3191, 106.82448)}
CUA_VAO_LT = {"TEGAR": "LT-GA01", "DUKEK": "LT-GA02", "AKVUK": "LT-GA03"}
FIX_RA_TSN = {"PATMA": (12.33639, 107.81), "BIXEX": (11.60361, 108.13861),
              "NIXIV": (9.39333, 106.63389), "DADEM": (10.89556, 105.22806),
              "TRN": (10.08338, 105.70552), "POTIX": (10.23472, 105.61667)}
CUA_RA_TSN = {"PATMA": "TS-GD01", "BIXEX": "TS-GD02", "NIXIV": "TS-GD03",
              "DADEM": "TS-GD04", "TRN": "TS-GD04", "POTIX": "TS-GD04"}
XOBAV = (10.14028, 106.6425)
SARIP = (10.65139, 106.19141)
# Bang 39: BIXEX va ANHOA la hai diem "Dung chung - tach theo do cao" giua luong
# den/di cua TSN va cua LT. Toa do tu geojson cua CA HAI san bay (trung khit).
BIXEX = (11.60361, 108.13861)
ANHOA = (9.78722, 105.90833)
TS755 = (10.98047, 106.80886)
TS754 = (10.89064, 106.83756)
LT754 = (10.9010472, 107.1975)
THR = {"25R": (10.824856, 106.663176), "25L": (10.823714, 106.669531),
       "23R": (10.7980091, 107.0536339), "23L": (10.7950806, 107.0557806)}
DER = {"25L": (10.81135885, 106.63682522)}
BRG = {"25R": 249.1, "25L": 249.1, "23R": 234.1, "23L": 234.07}

# -------- Bang chia tai: TU CHEP LAI tu Thuyet minh, TU VIET LAI phep chia ----
# (Thuyet minh PTB VT cum LT-TSN_V4.1.docx 23/12/2026 — Bang 31 / Bang 12 / Bang 40)
B31 = {"TS-GA01": 63703, "TS-GA02": 10838, "TS-GA03": 4293}
B31_STAR = {"BMT 9F": 55757 + 2066, "BIXEX 9F": 5854,          # TS-GA01
            "TRN 9F": 5856 + 232 + 108,                        # TS-GA02
            "VEPKI 9F": 10838 - (5856 + 232 + 108),            # TS-GA02
            "SAPEN 9F": 4293}                                  # TS-GA03
B31_STAR_CUA = {"BMT 9F": "TS-GA01", "BIXEX 9F": "TS-GA01", "TRN 9F": "TS-GA02",
                "VEPKI 9F": "TS-GA02", "SAPEN 9F": "TS-GA03"}
B12_DI = {"Bac/Dong Bac": 57546, "Dong/Dong Nam": 5775,
          "Nam/Tay Nam": 10877, "Tay/Tay Bac": 4353}
B40_HUONG = {"TS-GD01": "Bac", "TS-GD02": "Dong Bac", "TS-GD03": "Nam",
             "TS-GD04": "Tay Nam"}
B40_TRONG_SO = {"TS-GD01": 15, "TS-GD02": 2, "TS-GD03": 2, "TS-GD04": 2}
HUONG_GOM = {"Bac/Dong Bac": {"Bac", "Dong Bac"}, "Nam/Tay Nam": {"Nam", "Tay Nam"},
             "Tay/Tay Bac": {"Tay Nam"}}

# -------- Tham so cua ba muc THEM 28/12/2026 (29/30/31) ----------------------
# Ba muc nay ra doi sau khi mot ban danh gia doc lap tim ra ba loi ma bo kiem
# 28 muc truoc do KHONG he bat duoc. Moi muc ghi ro lo hong no lap.
GOC_RE_TOI_DA_DO = 120.0        # muc 29 -- cung luon bi nen thanh mot diem
PDG_GOC_FT = 16.0               # muc 30 -- ICAO Doc 8168 Vol II muc 2.2
PDG_FT_TREN_NM = 200.0          # 3,3 % ~ 200 ft/NM
NGUONG_KHOP_FIX_M = 300.0       # nhan fix theo toa do, khong theo ten
NHAY_BAY_LAN_M = 50.0           # muc 32 -- buoc nhay khi chuyen bay sang lan
DER_25L = DER["25L"]
PROC_TS_GEOJSON = os.path.join(ROOT, "WebATM", "static", "data", "vatm_kmz",
                               "procedures_by_airport", "vatm_procedures_VVTS.geojson")
SAN_BAY_DAT = os.path.join(FTS, "bluesky", "resources", "navdata", "airports.dat")
ARP_VVTS = (10.819, 106.652)
# IATA -> ICAO: TU TRA LAI tu airports.dat, khong chep tu bo sinh.
IATA_ICAO_KIEM = {
    "HAN": "VVNB", "DAD": "VVDN", "UIH": "VVPC", "VCL": "VVCA", "HPH": "VVCI",
    "VII": "VVVH", "CXR": "VVCR", "VCS": "VVCS", "PQC": "VVPQ", "HUI": "VVPB",
    "BKK": "VTBS", "BMV": "VVBM", "KHH": "RCKH", "SIN": "WSSS", "YIH": "ZHYC",
}
# Ban 8 huong -- DINH NGHIA cua tu chi huong, TU CHEP LAI (khong import tu bo
# sinh). Nhan ghep lay diem giua hai huong thanh phan. Ba nhan cuoi chi xuat hien
# o bang 48 chuyen DAY DU (bo kiem cua TSNLT-25-23-48X2 dung lai ham nay).
BAN_8_HUONG_KIEM = {"Bắc": 0.0, "Đông Bắc": 45.0, "Đông": 90.0, "Đông Nam": 135.0,
                    "Nam": 180.0, "Tây Nam": 225.0, "Tây": 270.0, "Tây Bắc": 315.0,
                    "Bắc / ĐB": 22.5, "Đông / ĐB": 67.5, "Tây / Tây Bắc": 292.5}
STAR_TSN_KIEM = ["BMT 9F", "BIXEX 9F", "TRN 9F", "VEPKI 9F", "SAPEN 9F"]
SID_TSN_KIEM = ["PATMA 9D", "BIXEX 9D", "NIXIV 9C", "DADEM 9C", "TRN 9C", "POTIX 9C"]

KQ: list[tuple[str, bool, str, str]] = []


def _chang_geojson():
    """{ten_phuong_thuc: [(serial, coordinates)]} tu geojson KMZ cua VVTS."""
    g = json.load(open(PROC_TS_GEOJSON, encoding="utf-8"))
    ra: dict[str, list] = {}
    for f in g["features"]:
        pr = f["properties"]
        ten = pr.get("procedure_name")
        if not ten:
            continue
        co = f["geometry"]["coordinates"]
        if f["geometry"]["type"] == "MultiLineString":
            co = co[0]
        ra.setdefault(ten, []).append((str(pr.get("serial")), pr, co))
    for v in ra.values():
        v.sort(key=lambda z: z[0])
    return ra


def khong_che_cong_bo_sid():
    """[(lat, lon, alt_raw)] cua moi diem cuoi chang SID CO khong che cong bo.

    Muc 30 can biet fix nao mang khong che trong BANG MA HOA (`alt_raw`) de mien
    phep kiem gradient. Bo kiem TU DOC geojson, khong hoi bo sinh.
    """
    ra = []
    for ten, ds in _chang_geojson().items():
        if ten not in SID_TSN_KIEM:
            continue
        for _s, pr, co in ds:
            raw = pr.get("alt_raw")
            if raw not in (None, "", "None"):
                ra.append((co[-1][1], co[-1][0], str(raw)))
    return ra


def gan_khong_che(cb, lat, lon):
    """Khong che cong bo tai toa do nay (neu co) -- khop theo TOA DO, khong theo ten."""
    for la, lo, raw in cb:
        if float(cu_ly_m(lat, lon, la, lo)) <= NGUONG_KHOP_FIX_M:
            return raw
    return None


def _doc_airports():
    ra = {}
    with open(SAN_BAY_DAT, encoding="utf-8", errors="replace") as f:
        for ln in f:
            if ln.startswith("#"):
                continue
            c = [t.strip() for t in ln.split(",")]
            if len(c) < 4 or not c[0]:
                continue
            try:
                ra[c[0]] = (float(c[2]), float(c[3]))
            except ValueError:
                pass
    return ra


def chon_cua_doc_lap(R: dict, b48: dict | None = None):
    """Tu chon phuong thuc theo phuong vi cho tung chuyen TSN.

    KHONG doc truong `star`/`sid` de KET LUAN -- chi doc de doi chieu. Phuong vi
    diem vao/ra do lai tu geojson KMZ; phuong vi san bay doi ung do tu
    airports.dat. Tra ({callsign: {...}}, lech_huong_lon_nhat).

    `b48` = bang 48 lan chuyen (chang + huong bay that), khoa theo callsign GOC.
    Bo trong thi lay tu chinh `R`. Bo kiem cua TSNLT-25-23-48X2 truyen bang nay
    vao vi ho so luat cua no khong co muc `phan_chia_48`, va callsign cua no mang
    hau to 'T' nen phai tra theo `callsign_goc`.
    """
    chang = _chang_geojson()
    pv = {}
    for ten, ds in chang.items():
        if ten in STAR_TSN_KIEM:
            p = ds[0][2][0]
        elif ten in SID_TSN_KIEM:
            p = ds[-1][2][-1]
        else:
            continue
        pv[ten] = phuong_vi_do(ARP_VVTS[0], ARP_VVTS[1], p[1], p[0])
    apt = _doc_airports()
    if b48 is None:
        b48 = {x["callsign"]: x for x in R["phan_chia_48"]["bang_48"]}
    ra, lech_max = {}, 0.0
    for c in R["chuyen_bay_vvts"]:
        b = b48[c.get("callsign_goc") or c["callsign"]]
        ic = b.get("san_bay_doi_ung")
        if ic not in apt:
            chg = str(b.get("chang_bang_LT") or "")
            if "→" in chg:
                ia = (chg.split("→")[1] if c["loai"] == "DEP" else chg.split("→")[0])
                ic = IATA_ICAO_KIEM.get(ia.strip().split()[0].strip())
        if ic in apt:
            pv_d = phuong_vi_do(ARP_VVTS[0], ARP_VVTS[1], apt[ic][0], apt[ic][1])
            nguon = f"san bay {ic}"
        else:
            pv_d = BAN_8_HUONG_KIEM[b["huong_bay_bang_LT"]]
            nguon = f'tu chi huong "{b["huong_bay_bang_LT"]}"'
        ung = STAR_TSN_KIEM if c["loai"] == "ARR" else SID_TSN_KIEM
        gan = min(ung, key=lambda k: (abs((pv[k] - pv_d + 180.0) % 360.0 - 180.0), k))
        lech = abs((pv[gan] - pv_d + 180.0) % 360.0 - 180.0)
        lech_max = max(lech_max, lech)
        ra[c["callsign"]] = {"loai": c["loai"], "phuong_vi_dich_do": round(pv_d, 1),
                             "nguon_phuong_vi": nguon, "gan_nhat": gan,
                             "phuong_vi_gan_nhat_do": round(pv[gan], 1),
                             "lech_do": round(lech, 1),
                             "da_gan": c.get("star") or c.get("sid")}
    return ra, lech_max


def kq(ten: str, dat: bool, tieu_chi: str, tri: str) -> None:
    KQ.append((ten, dat, tieu_chi, tri))
    print(f"[{'ĐẠT' if dat else 'KHÔNG ĐẠT':9s}] {ten}\n"
          f"              tiêu chí : {tieu_chi}\n"
          f"              đo được  : {tri}")


# ============================================================ HINH HOC (tu viet)
_A = 6378137.0
_F = 1.0 / 298.257223563
_B = _A * (1.0 - _F)


def cu_ly_m(lat1, lon1, lat2, lon2):
    """Cu ly Vincenty inverse tren ellipsoid WGS-84 [m]. CONG THUC DUY NHAT."""
    lat1, lon1, lat2, lon2 = np.broadcast_arrays(
        np.radians(np.asarray(lat1, dtype=float)),
        np.radians(np.asarray(lon1, dtype=float)),
        np.radians(np.asarray(lat2, dtype=float)),
        np.radians(np.asarray(lon2, dtype=float)))
    u1 = np.arctan((1.0 - _F) * np.tan(lat1))
    u2 = np.arctan((1.0 - _F) * np.tan(lat2))
    su1, cu1, su2, cu2 = np.sin(u1), np.cos(u1), np.sin(u2), np.cos(u2)
    el = lon2 - lon1
    lam = np.array(el, dtype=float, copy=True)
    sin_sigma = cos_sigma = sigma = cos2a = cos2sm = None
    for _ in range(20):
        sl, cl = np.sin(lam), np.cos(lam)
        sin_sigma = np.hypot(cu2 * sl, cu1 * su2 - su1 * cu2 * cl)
        cos_sigma = su1 * su2 + cu1 * cu2 * cl
        sigma = np.arctan2(sin_sigma, cos_sigma)
        an = np.where(sin_sigma == 0.0, 1.0, sin_sigma)
        sin_a = cu1 * cu2 * sl / an
        cos2a = np.clip(1.0 - sin_a * sin_a, 1e-16, 1.0)
        cos2sm = cos_sigma - 2.0 * su1 * su2 / cos2a
        cc = _F / 16.0 * cos2a * (4.0 + _F * (4.0 - 3.0 * cos2a))
        moi = el + (1.0 - cc) * _F * sin_a * (
            sigma + cc * sin_sigma * (cos2sm + cc * cos_sigma
                                      * (-1.0 + 2.0 * cos2sm * cos2sm)))
        with np.errstate(invalid="ignore"):
            het = np.all(np.isnan(moi - lam)) or np.nanmax(np.abs(moi - lam)) < 1e-12
        lam = moi
        if het:
            break
    usq = cos2a * (_A * _A - _B * _B) / (_B * _B)
    aa = 1.0 + usq / 16384.0 * (4096.0 + usq * (-768.0 + usq * (320.0 - 175.0 * usq)))
    bb = usq / 1024.0 * (256.0 + usq * (-128.0 + usq * (74.0 - 47.0 * usq)))
    dsig = bb * sin_sigma * (
        cos2sm + bb / 4.0 * (cos_sigma * (-1.0 + 2.0 * cos2sm * cos2sm)
                             - bb / 6.0 * cos2sm * (-3.0 + 4.0 * sin_sigma ** 2)
                             * (-3.0 + 4.0 * cos2sm * cos2sm)))
    s = _B * aa * (sigma - dsig)
    return np.where(sin_sigma == 0.0, 0.0, s)


def cu_ly_nm(lat1, lon1, lat2, lon2):
    return cu_ly_m(lat1, lon1, lat2, lon2) / 1852.0


def phuong_vi_do(lat1, lon1, lat2, lon2):
    p1 = np.radians(np.asarray(lat1, dtype=float))
    p2 = np.radians(np.asarray(lat2, dtype=float))
    dl = np.radians(np.asarray(lon2, dtype=float) - np.asarray(lon1, dtype=float))
    y = np.sin(dl) * np.cos(p2)
    x = np.cos(p1) * np.sin(p2) - np.sin(p1) * np.cos(p2) * np.cos(dl)
    return np.degrees(np.arctan2(y, x)) % 360.0


def doc_truc_nm(lat, lon, thr, brg_do):
    """Cu ly DOC TRUC tu nguong theo chieu ha canh [NM]; am = con truoc nguong."""
    d = cu_ly_nm(thr[0], thr[1], lat, lon)
    b = phuong_vi_do(thr[0], thr[1], lat, lon)
    return d * np.cos(np.radians(b - brg_do))


def lech_tim_m(lat, lon, thr, brg_do):
    """Do lech VUONG GOC so voi tim duong CHC keo dai [m]."""
    d = cu_ly_m(thr[0], thr[1], lat, lon)
    b = phuong_vi_do(thr[0], thr[1], lat, lon)
    return np.abs(d * np.sin(np.radians(b - brg_do)))


def dinh_parabol(t0, t1, t2, y0, y1, y2):
    d1, d2 = t1 - t0, t1 - t2
    mau = d1 * (y1 - y2) - d2 * (y1 - y0)
    if abs(mau) < 1e-12:
        return t1, y1
    ts = t1 - 0.5 * (d1 * d1 * (y1 - y2) - d2 * d2 * (y1 - y0)) / mau
    if not (min(t0, t2) <= ts <= max(t0, t2)):
        return t1, y1
    ys = (y0 * (ts - t1) * (ts - t2) / ((t0 - t1) * (t0 - t2))
          + y1 * (ts - t0) * (ts - t2) / ((t1 - t0) * (t1 - t2))
          + y2 * (ts - t0) * (ts - t1) / ((t2 - t0) * (t2 - t1)))
    return ts, max(ys, 0.0)


def cpa_toi_diem(v: np.ndarray, p, t_min: float = -1e9, t_max: float = 1e9):
    m = (v[:, 0] >= t_min) & (v[:, 0] <= t_max)
    if not m.any():
        return None, None, None
    w = v[m]
    d = cu_ly_nm(p[0], p[1], w[:, 1], w[:, 2])
    i = int(np.argmin(d))
    if 0 < i < len(w) - 1:
        ts, y = dinh_parabol(w[i - 1, 0], w[i, 0], w[i + 1, 0],
                             d[i - 1] ** 2, d[i] ** 2, d[i + 1] ** 2)
        alt = float(np.interp(ts, w[:, 0], w[:, 3]))
        return float(ts), float(math.sqrt(y)), alt
    return float(w[i, 0]), float(d[i]), float(w[i, 3])


# ============================================== phep chia PHAN DU LON NHAT (tu viet)
def phan_du_lon_nhat(trong_so: dict, tong: int) -> dict:
    S = sum(trong_so.values())
    tho = {k: v / S * tong for k, v in trong_so.items()}
    ra = {k: int(v) for k, v in tho.items()}
    con = tong - sum(ra.values())
    for k, _ in sorted(tho.items(), key=lambda t: t[1] - int(t[1]),
                       reverse=True)[:con]:
        ra[k] += 1
    return ra


def chia_tai_mong_doi(n_arr: int, n_dep: int):
    """Tinh LAI bang chia tai tu so lieu Bang 31 / 12 / 40 da chep lai o tren."""
    den = phan_du_lon_nhat(B31, n_arr)
    den_star: dict[str, int] = {}
    for cua, n in den.items():
        w = {s: B31_STAR[s] for s in B31_STAR if B31_STAR_CUA[s] == cua}
        den_star.update(phan_du_lon_nhat(w, n))
    co_cua_ra = {h: v for h, v in B12_DI.items() if h != "Dong/Dong Nam"}
    huong = phan_du_lon_nhat(co_cua_ra, n_dep)
    di: dict[str, int] = {}
    for h, n in sorted(huong.items()):
        w = {c: v for c, v in B40_TRONG_SO.items() if B40_HUONG[c] in HUONG_GOM[h]}
        for c, k in phan_du_lon_nhat(w, n).items():
            di[c] = di.get(c, 0) + k
    return den, den_star, huong, di


# ============================================================ DOC .scn (tu viet)
def gio(s: str) -> float:
    h, m, sec = s.split(":")
    return int(h) * 3600 + int(m) * 60 + float(sec)


def doc_scn(path: str) -> dict:
    raw = open(path, encoding="utf-8").read().splitlines()
    than, loi_dinh_dang = [], []
    for i, ln in enumerate(raw, 1):
        s = ln.strip()
        if not s or s.startswith("#"):
            continue
        if ">" not in s:
            loi_dinh_dang.append((i, s[:80]))
            continue
        t, c = s.split(">", 1)
        than.append((i, gio(t), t, c.strip()))
    cre, addwpt, spd, vnav, lnav, move, dele, delrte, cauhinh = \
        {}, {}, [], [], [], {}, {}, {}, []
    for i, t, ts, c in than:
        v = c.split(None, 1)
        verb = v[0].upper()
        arg = v[1] if len(v) > 1 else ""
        if verb == "CRE":
            a = arg.split(",")
            cre[a[0].strip()] = dict(dong=i, t=t, ts=ts, loai_tb=a[1].strip(),
                                     lat=float(a[2]), lon=float(a[3]),
                                     hdg=float(a[4]), alt=float(a[5]), spd=float(a[6]))
        elif verb == "ADDWPT":
            p = arg.split()
            acid = p[0]
            if len(p) >= 2 and "," in p[1]:
                la, lo = p[1].split(",")
                addwpt.setdefault(acid, []).append(
                    dict(dong=i, t=t, lat=float(la), lon=float(lo),
                         alt=(p[2] if len(p) > 2 else None),
                         spd=(p[3] if len(p) > 3 else None), tho=p))
            else:
                addwpt.setdefault(acid, [])
        elif verb == "SPD":
            p = arg.split()
            spd.append(dict(dong=i, t=t, acid=p[0], v=float(p[1])))
        elif verb == "VNAV":
            p = arg.split()
            vnav.append(dict(dong=i, t=t, acid=p[0], tri=p[1].upper()))
        elif verb == "LNAV":
            lnav.append(dict(dong=i, t=t, acid=arg.split()[0]))
        elif verb == "MOVE":
            a = arg.split(",")
            move.setdefault(a[0].strip(), []).append(
                dict(dong=i, t=t, lat=float(a[1]), lon=float(a[2]),
                     alt=float(a[3]), hdg=float(a[4]), spd=float(a[5])))
        elif verb == "DEL":
            dele.setdefault(arg.split()[0], []).append(t)
        elif verb == "DELRTE":
            delrte.setdefault(arg.split()[0], []).append(t)
        else:
            cauhinh.append((i, t, ts, verb, arg))
    return dict(than=than, raw=raw, cre=cre, addwpt=addwpt, spd=spd, vnav=vnav,
                lnav=lnav, move=move, dele=dele, delrte=delrte, cauhinh=cauhinh,
                loi_dinh_dang=loi_dinh_dang,
                t_cuoi=max(t for _, t, _, _ in than))


def ma_icao_bada(path: str) -> set[str]:
    out = set()
    for ln in open(path, encoding="latin-1"):
        if not ln.startswith("CD"):
            continue
        p = ln.split()
        if len(p) < 3:
            continue
        out.add(p[2] if p[1] in ("*", "-") else p[1])
    return out


def phan_nhanh_hinh_hoc(S: dict) -> tuple[dict, dict]:
    """Gan tung ACID cho MOT san bay bang HINH HOC (khong dung ten callsign).

    Lay cu ly NHO NHAT tu moi vi tri cua tau (CRE + ADDWPT + MOVE) toi nguong
    25R (VVTS) va toi nguong 23R (VVLT); san nao gan hon thi tau thuoc san do.
    """
    san, chi_tiet = {}, {}
    for a in sorted(S["cre"]):
        pts = [(S["cre"][a]["lat"], S["cre"][a]["lon"])]
        pts += [(w["lat"], w["lon"]) for w in S["addwpt"].get(a, [])]
        pts += [(m["lat"], m["lon"]) for m in S["move"].get(a, [])]
        la = np.array([p[0] for p in pts])
        lo = np.array([p[1] for p in pts])
        d_ts = float(np.min(cu_ly_nm(THR["25R"][0], THR["25R"][1], la, lo)))
        d_lt = float(np.min(cu_ly_nm(THR["23R"][0], THR["23R"][1], la, lo)))
        san[a] = "VVTS" if d_ts < d_lt else "VVLT"
        chi_tiet[a] = [san[a], round(d_ts, 3), round(d_lt, 3),
                       round(abs(d_ts - d_lt), 3)]
    return san, chi_tiet


# ========================================== PHAN CHIA 48 CHUYEN (tu ap quy tac)
def phan_chia_mong_doi() -> tuple[dict, dict, dict]:
    """TU AP quy tac muc 5.6.2 len du lieu NGUYEN THUY cua ho so khao sat.

    KHONG doc truong ket luan `san_bay_sau_phan_chia`. Tra ve:
      (san[callsign], can_cu[callsign], thong_tin_9_chuyen)
    """
    ks = json.load(open(KHAO_SAT, encoding="utf-8"))
    pc = ks["3_phan_chia_48_chuyen"]
    ma_vn = {m.strip() for m in
             ks["1_quy_tac_phan_chia"]["tieu_chi_nam_o_dau"][3]["ma_hang_VN"]
             .replace("/", ",").split(",")}
    san, can_cu = {}, {}
    for c in pc["da_xac_dinh"]["chuyen"]:
        cs = c["callsign"]
        if str(c["pham_vi"]).lower().startswith("nội địa"):
            san[cs] = "VVTS"                      # noi dia giu tai TSN
        elif not c["hang_VN"]:
            san[cs] = "VVLT"                      # quoc te hang nuoc ngoai -> LT
        else:
            d = c["cu_ly_lon_vong_km"]
            san[cs] = "VVTS" if (d is not None and d < 1000.0) else "VVLT"
        can_cu[cs] = "du_lieu_that"
    chin = []
    for c in pc["chua_xac_dinh"]["chuyen"]:
        cs = c["callsign"]
        vn = cs[:3] in ma_vn
        san[cs] = "VVTS" if vn else "VVLT"        # quy uoc quoc tich hang
        can_cu[cs] = "quy_uoc_nguoi_dung_phuong_an_2"
        chin.append([cs, c["loai"], c["ptb"], cs[:3], vn, san[cs]])
    return san, can_cu, {"danh_sach": chin, "ma_hang_VN": sorted(ma_vn)}


# ============================================================ MO PHONG headless
SIM_CODE = r"""
import os, sys, json
sys.path.insert(0, os.environ['FTS_DIR'])
import bluesky as bs
bs.init(mode='sim', detached=True)
bs.stack.stack('IC ' + os.environ['SCN_IC'])
bs.sim.op()
T_END = float(os.environ['T_END']); DT = float(os.environ['DT_MAU'])
mau = {}; ntraf = []; conf = {}; conf_n = []; nl = 0.0; loi = None
cd = getattr(bs.traf, 'cd', None)
while bs.sim.simt < T_END:
    try:
        bs.sim.step()
    except Exception as e:
        loi = [round(float(bs.sim.simt), 2), type(e).__name__, str(e)[:240]]
        break
    t = float(bs.sim.simt)
    if t < nl:
        continue
    nl += DT
    tr = round(t, 2)
    ntraf.append((tr, int(bs.traf.ntraf)))
    lat = bs.traf.lat; lon = bs.traf.lon; alt = bs.traf.alt
    gs = bs.traf.gs; cas = bs.traf.cas; hdg = bs.traf.hdg
    for i, a in enumerate(bs.traf.id):
        mau.setdefault(a, []).append((tr, round(float(lat[i]), 7),
            round(float(lon[i]), 7), round(float(alt[i]) * 3.280839895, 1),
            round(float(gs[i]) / 0.514444, 2), round(float(cas[i]) / 0.514444, 2),
            round(float(hdg[i]), 1)))
    if cd is not None:
        cp = getattr(cd, 'confpairs_unique', None) or ()
        conf_n.append((tr, len(cp)))
        for pr in cp:
            k = '|'.join(sorted(pr))
            if k in conf:
                conf[k][1] += 1
                conf[k][2] = tr
            else:
                conf[k] = [tr, 1, tr]
out = {'mau': mau, 'ntraf': ntraf, 'conf': conf, 'conf_n': conf_n, 'loi': loi,
       'simt_cuoi': round(float(bs.sim.simt), 2),
       'perf': str(getattr(bs.settings, 'performance_model', '?')),
       'conf_all': ['|'.join(sorted(x)) for x in getattr(cd, 'confpairs_all', [])],
       'los_all': ['|'.join(sorted(x)) for x in getattr(cd, 'lospairs_all', [])]}
json.dump(out, open(os.environ['TRACK'], 'w'))
"""


def chay_sim() -> None:
    env = {**os.environ, "FTS_DIR": FTS, "SCN_IC": SCN_IC, "TRACK": TRACK,
           "T_END": str(T_END), "DT_MAU": str(DT_MAU),
           "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
    r = subprocess.run([sys.executable, "-c", SIM_CODE], cwd=FTS, env=env,
                       capture_output=True, text=True, timeout=7200,
                       encoding="utf-8", errors="replace")
    if r.returncode != 0 or not os.path.exists(TRACK):
        print((r.stdout or "")[-2000:])
        print((r.stderr or "")[-3000:])
        sys.exit(1)


def doc_settings() -> dict:
    out = {}
    if os.path.exists(SETTINGS):
        for ln in open(SETTINGS, encoding="utf-8", errors="replace"):
            if "=" in ln and not ln.strip().startswith("#"):
                k, v = ln.split("=", 1)
                out[k.strip()] = v.strip().strip("'\"")
    return out


# ============================================================ KIEM TINH (A)
def kiem_tinh(S: dict, R: dict) -> dict:          # noqa: C901, PLR0915
    """Muc 1-15 + 29-31: chi doc .scn + ho so luat/khao sat, tu tinh lai."""
    cre = S["cre"]
    addwpt = S["addwpt"]
    acids = sorted(cre)
    san, chi_san = phan_nhanh_hinh_hoc(S)
    tsn = sorted(a for a in acids if san[a] == "VVTS")
    lt = sorted(a for a in acids if san[a] == "VVLT")
    # ARR / DEP suy DOC LAP tu tham so cua CRE: tau sinh tren khong (alt > 0,
    # spd > 0) la ARR; tau sinh tai cho (alt = 0, spd = 0) la DEP.
    arr = sorted(a for a in acids if cre[a]["alt"] > 0.0)
    dep = sorted(a for a in acids if cre[a]["alt"] == 0.0 and cre[a]["spd"] == 0.0)
    arr_tsn = [a for a in arr if san[a] == "VVTS"]
    arr_lt = [a for a in arr if san[a] == "VVLT"]
    dep_tsn = [a for a in dep if san[a] == "VVTS"]
    dep_lt = [a for a in dep if san[a] == "VVLT"]
    ghi: dict = {"acid": {"tsn": tsn, "lt": lt},
                 "arr": {"tsn": arr_tsn, "lt": arr_lt},
                 "dep": {"tsn": dep_tsn, "lt": dep_lt},
                 "phan_nhanh_hinh_hoc": chi_san}

    # ---------------------------------------------------------------- [1]
    dt = [(i, ts) for i, _t, ts, c in S["than"] if c.upper().startswith("DTMULT")]
    kq("1. DTMULT đúng một lần, tại 00:00:00.00",
       len(dt) == 1 and dt[0][1] == "00:00:00.00",
       "xuất hiện đúng 1 lần VÀ mốc giờ = 00:00:00.00 (mục 4.1)",
       f"{len(dt)} lần, mốc giờ {[x[1] for x in dt]}")

    # ---------------------------------------------------------------- [2]
    xau = [(i, c) for i, _t, _ts, c in S["than"]
           if c.upper().startswith("IC ") and "scenario/" in c.lower()]
    kq("2. Không dòng IC nào kèm tiền tố scenario/", not xau,
       "0 dòng IC chứa 'scenario/' (settings.cfg đã có scenario_path)",
       f"{len(xau)} dòng vi phạm"
       + (f": {xau[:3]}" if xau else f"; tổng số dòng lệnh {len(S['than'])}"))

    # ------------------------------------------------- [3] BAT BIEN: TONG = 48
    dem_cre: dict[str, int] = {}
    for _i, _t, _ts, c in S["than"]:
        if c.upper().startswith("CRE "):
            k = c.split(None, 1)[1].split(",")[0].strip()
            dem_cre[k] = dem_cre.get(k, 0) + 1
    dup = sorted(a for a, n in dem_cre.items() if n > 1)
    bien = min(x[3] for x in chi_san.values())
    ok3 = (len(acids) == TONG_LAN_CHUYEN and len(tsn) == 33 and len(lt) == 15
           and not dup and len(arr) + len(dep) == TONG_LAN_CHUYEN and bien > 5.0)
    kq("3. TỔNG ĐÚNG 48 LẦN CHUYẾN — 33 tại VVTS + 15 tại VVLT (bất biến số một)",
       ok3,
       f"đúng {TONG_LAN_CHUYEN} ACID phân biệt, 0 ACID trùng, mỗi ACID phân về MỘT "
       f"sân bay bằng HÌNH HỌC (không dùng tên callsign); biên phân loại > 5 NM",
       f"{len(acids)} ACID = {len(tsn)} VVTS + {len(lt)} VVLT "
       f"({len(lt) / 48 * 100:.1f}% về Long Thành); {len(dup)} ACID trùng; phân loại "
       f"từ tham số CRE: {len(arr)} ARR ({len(arr_tsn)} TSN + {len(arr_lt)} LT) / "
       f"{len(dep)} DEP ({len(dep_tsn)} TSN + {len(dep_lt)} LT); biên phân loại hình "
       f"học nhỏ nhất {bien:.1f} NM")

    # ---------------------------------------------------------------- [4]
    thieu4, n_wp = [], 0
    for a, ws in S["addwpt"].items():
        for w in ws:
            n_wp += 1
            if w["alt"] is None or w["spd"] is None:
                thieu4.append((a, w["dong"], " ".join(w["tho"])[:60]))
    kq("4. Mọi ADDWPT toạ độ đều có CẢ cao độ VÀ tốc độ", not thieu4,
       "0 ADDWPT toạ độ thiếu alt hoặc spd (bẫy VMO, mục 4.3); bỏ qua FLYOVER/FLYBY",
       f"{n_wp} ADDWPT toạ độ, {len(thieu4)} thiếu"
       + (f": {thieu4[:3]}" if thieu4 else ""))

    # ---------------------------------------------------------------- [5]
    vp5, ct5 = [], []
    for s in S["spd"]:
        a = s["acid"]
        kh = (s["t"], s["dong"])
        truoc = [(cre[a]["t"], cre[a]["dong"], cre[a]["spd"], "CRE")] if a in cre else []
        truoc += [(m["t"], m["dong"], m["spd"], "MOVE") for m in S["move"].get(a, [])]
        truoc = [x for x in truoc if (x[0], x[1]) < kh]
        if not truoc:
            vp5.append((a, s["dong"], "khong co CRE/MOVE truoc do"))
            continue
        tg, dg, vg, ng = max(truoc, key=lambda x: (x[0], x[1]))
        ct5.append([a, round(s["t"], 2), s["v"], ng, round(s["t"] - tg, 2), vg])
        if vg != 0.0:
            vp5.append((a, s["dong"], f"{ng} dong {dg} t={tg:.2f}s co toc do {vg} kt"))
    kq("5. SPD chỉ phát cho tàu đang đứng yên trên mặt đất", not vp5,
       "với mỗi SPD, lệnh MOVE/CRE gần nhất TRƯỚC đó của chính ACID (theo khoá "
       "mốc-giờ + SỐ DÒNG) phải có tốc độ 0 kt",
       f"{len(S['spd'])} lệnh SPD, {len(vp5)} vi phạm; độ trễ SPD so với lệnh 0 kt "
       f"{min(x[4] for x in ct5):.2f}–{max(x[4] for x in ct5):.2f} s"
       + (f"; VI PHẠM {vp5[:4]}" if vp5 else ""))

    # ---------------------------------------------------------------- [6]
    von: dict[str, list[float]] = {}
    for v in S["vnav"]:
        if v["tri"] == "ON":
            von.setdefault(v["acid"], []).append(v["t"])
    vp6, do6, bo_qua6 = [], [], []
    for s in S["spd"]:
        a = s["acid"]
        if a not in dep:
            vp6.append((a, "SPD phat cho tau KHONG phai DEP"))
            continue
        tr = [t for t in von.get(a, []) if t <= s["t"] + 1e-6]
        if not tr:
            bo_qua6.append([a, round(s["t"], 2), s["v"]])
            continue
        sau = sorted(t - s["t"] for t in von.get(a, []) if t > s["t"] + 1e-6)
        trong = [d for d in sau if VNAV_LAI_MIN_S <= d <= VNAV_LAI_MAX_S]
        if trong:
            do6.append(round(min(trong), 2))
        else:
            vp6.append((a, f"SPD t={s['t']:.2f}s khong co VNAV ON trong "
                           f"{VNAV_LAI_MIN_S:.0f}-{VNAV_LAI_MAX_S:.0f} s "
                           f"(cac moc sau: {[round(d, 1) for d in sau[:3]]})"))
    kq("6. Mỗi SPD nạp lộ trình của tàu DEP đều có VNAV ON phát lại sau 15–30 s",
       not vp6,
       f"mọi SPD phát SAU khi đã có VNAV ON phải có thêm một VNAV ON trong "
       f"{VNAV_LAI_MIN_S:.0f}–{VNAV_LAI_MAX_S:.0f} s (mục 4.1 — trả quyền tốc độ)",
       f"{len(do6)}/{len(do6) + len(vp6)} SPD nạp lộ trình đạt, độ trễ "
       f"{(min(do6) if do6 else 0):.2f}–{(max(do6) if do6 else 0):.2f} s; "
       f"{len(bo_qua6)} SPD khởi hành lăn (tàu chưa có VNAV, điều khiển bằng MOVE) "
       f"được loại khỏi phép kiểm" + (f"; VI PHẠM {vp6[:4]}" if vp6 else ""))

    # ---------------------------------------------------------------- [7]
    ma = ma_icao_bada(SYNONYM)
    xau7 = sorted({c["loai_tb"] for c in cre.values() if c["loai_tb"] not in ma})
    loai = sorted({c["loai_tb"] for c in cre.values()})
    kq("7. Mọi loại tàu bay trong CRE là mã ICAO có trong SYNONYM.NEW", not xau7,
       "mỗi loại trong CRE phải có ở cột 2 của SYNONYM.NEW; KHÔNG được là tên tệp "
       "BADA kiểu A21N__ (bẫy rơi về hiệu năng B747-400, mục 4.1)",
       f"{len(loai)} loại dùng trong kịch bản {loai}; {len(ma)} mã ICAO trong "
       f"SYNONYM.NEW; {len(xau7)} loại không khớp" + (f": {xau7}" if xau7 else ""))

    # ---------------------------------------------------------------- [8]
    so_wp = {a: len(S["addwpt"].get(a, [])) for a in acids}
    it8 = sorted((a, n) for a, n in so_wp.items() if n < 2)
    kq("8. Mỗi ACID có ≥ 2 ADDWPT toạ độ", not it8,
       "≥ 2 ADDWPT toạ độ cho mọi ACID (lộ trình 1 điểm → engine KHÔNG BAO GIỜ xoá "
       "tàu, mục 4.1)",
       f"ít nhất {min(so_wp.values())} điểm, nhiều nhất {max(so_wp.values())} điểm; "
       f"{len(it8)} ACID dưới ngưỡng" + (f": {it8[:5]}" if it8 else ""))

    # ------------------------------- [9] chia tai luong DEN (tinh lai Bang 31)
    mong_den, mong_den_star, mong_huong, mong_di = \
        chia_tai_mong_doi(len(arr_tsn), len(dep_tsn))
    dem9 = {k: 0 for k in mong_den}
    chi9, vp9 = {}, []
    for a in arr_tsn:
        ws = S["addwpt"].get(a, [])
        khop = []
        for ten, p in IAF_TSN.items():
            d = min(float(cu_ly_nm(p[0], p[1], w["lat"], w["lon"])) for w in ws)
            if d <= TOL_FIX_NM:
                khop.append((ten, round(d, 4)))
        if len(khop) != 1:
            vp9.append((a, f"khop {len(khop)} IAF: {khop}"))
            continue
        cua = CUA_VAO_TSN[khop[0][0]]
        dem9[cua] += 1
        chi9[a] = [khop[0][0], cua, khop[0][1]]
    # TU 28/12/2026 tieu chi doi: huong bay THAT cua tung chuyen THANG ty le chia
    # tai theo cua. Bang 31 tro thanh MOC DOI CHIEU. Muc nay vi the khong con
    # doi hoi trung khit bang, ma doi hoi: MOI chuyen lech bang phai duoc muc 31
    # giai thich (tuc cua da gan DUNG LA cua gan huong bay that nhat). Neu mot
    # chuyen vua lech bang VUA khong o cua gan nhat thi day van la LOI.
    tc9, _l9 = chon_cua_doc_lap(R)
    lech_khong_giai_thich_9 = sorted(
        a for a in arr_tsn
        if a in tc9 and tc9[a]["da_gan"] != tc9[a]["gan_nhat"])
    kq("9. Chia tải luồng ĐẾN TSN theo cửa vào — lệch Bảng 31 phải do hướng bay",
       not vp9 and not lech_khong_giai_thich_9,
       f"bộ kiểm TỰ chép lại số lượt/năm của Bảng 31 và TỰ viết lại phép chia phần "
       f"dư lớn nhất cho {len(arr_tsn)} chuyến → {mong_den}. Từ 28/12/2026 bảng này là "
       f"MỐC ĐỐI CHIẾU, không phải ràng buộc: tiêu chí là mọi chuyến lệch bảng đều "
       f"phải đang ở cửa GẦN HƯỚNG BAY THẬT NHẤT (mục 31)",
       f"mốc Bảng 31 {mong_den} (theo STAR {mong_den_star}); đo được {dem9}; "
       f"{len(chi9)}/{len(arr_tsn)} ARR ánh xạ được 1 cửa duy nhất; "
       f"{len(lech_khong_giai_thich_9)} chuyến lệch bảng mà KHÔNG ở cửa gần nhất"
       + (f"; BẤT THƯỜNG {vp9[:4]}" if vp9 else "")
       + (f"; KHÔNG GIẢI THÍCH ĐƯỢC {lech_khong_giai_thich_9}"
          if lech_khong_giai_thich_9 else ""))

    # ------------------------------- [10] chia tai luong DI (Bang 12 + Bang 40)
    dem10 = {k: 0 for k in mong_di}
    chi10, vp10 = {}, []
    for a in dep_tsn:
        ws = S["addwpt"].get(a, [])
        if not ws:
            vp10.append((a, "khong co ADDWPT"))
            continue
        c_ = ws[-1]
        kh = [(ten, round(float(cu_ly_nm(p[0], p[1], c_["lat"], c_["lon"])), 4))
              for ten, p in FIX_RA_TSN.items()
              if float(cu_ly_nm(p[0], p[1], c_["lat"], c_["lon"])) <= TOL_FIX_NM]
        if len(kh) != 1:
            vp10.append((a, f"fix cuoi ({c_['lat']},{c_['lon']}) khop {kh}"))
            continue
        cua = CUA_RA_TSN[kh[0][0]]
        dem10[cua] = dem10.get(cua, 0) + 1
        qua = {}
        for ten, p in (("XOBAV", XOBAV), ("SARIP", SARIP)):
            qua[ten] = round(min(float(cu_ly_nm(p[0], p[1], w["lat"], w["lon"]))
                                 for w in ws), 3)
        chi10[a] = [kh[0][0], cua, kh[0][1], qua]
        if cua == "TS-GD03" and qua["XOBAV"] > TOL_FIX_NM:
            vp10.append((a, f"gan TS-GD03 nhung khong qua XOBAV ({qua['XOBAV']} NM)"))
        if cua == "TS-GD04" and qua["SARIP"] > TOL_FIX_NM:
            vp10.append((a, f"gan TS-GD04 nhung khong qua SARIP ({qua['SARIP']} NM)"))
    # Cung doi tieu chi nhu muc 9 (quyet dinh 28/12/2026).
    lech_khong_giai_thich_10 = sorted(
        a for a in dep_tsn
        if a in tc9 and tc9[a]["da_gan"] != tc9[a]["gan_nhat"])
    kq("10. Chia tải luồng ĐI TSN theo cửa ra — lệch Bảng 12+40 phải do hướng bay",
       not vp10 and not lech_khong_giai_thich_10,
       f"bộ kiểm TỰ chép lại Bảng 12 (cột 'Còn tại TSN') + hướng của từng cửa ra ở "
       f"Bảng 40, TỰ chia cho {len(dep_tsn)} chuyến → {mong_di}; ánh xạ bằng toạ độ "
       f"fix CUỐI, kiểm chứng chéo bằng XOBAV (GD03) / SARIP (GD04). Từ 28/12/2026 "
       f"bảng là MỐC ĐỐI CHIẾU: mọi chuyến lệch bảng phải đang ở cửa GẦN HƯỚNG BAY "
       f"THẬT NHẤT (mục 31)",
       f"mốc Bảng 12+40 {mong_di} (theo hướng {mong_huong}); đo được {dem10}; "
       f"{len(chi10)}/{len(dep_tsn)} DEP ánh xạ được; "
       f"{len(lech_khong_giai_thich_10)} chuyến lệch bảng mà KHÔNG ở cửa gần nhất"
       + (f"; BẤT THƯỜNG {vp10[:4]}" if vp10 else "")
       + (f"; KHÔNG GIẢI THÍCH ĐƯỢC {lech_khong_giai_thich_10}"
          if lech_khong_giai_thich_10 else ""))

    # ---------------------------------------------------------------- [11]
    vp11, bang11 = [], {}
    for a in dep:
        alts = [float(w["alt"].lstrip("+-@")) for w in S["addwpt"].get(a, [])
                if w["alt"] is not None]
        bang11[a] = alts
        for i in range(1, len(alts)):
            if alts[i] < alts[i - 1] - 1e-9:
                vp11.append((a, f"{alts[i - 1]:.0f} -> {alts[i]:.0f} ft tai diem {i}"))
    kq(f"11. Cao độ SID đơn điệu KHÔNG GIẢM cho cả {len(dep)} chuyến đi", not vp11,
       "chuỗi cao độ các ADDWPT của mọi DEP không được giảm (phép kiểm rẻ tiền phát "
       "hiện nối nhầm nhiều phương án SID, mục 4.3)",
       f"{len(bang11)} chuyến đi, {sum(len(v) for v in bang11.values())} điểm; "
       f"{len(vp11)} bước giảm" + (f": {vp11[:4]}" if vp11 else "")
       + f"; cao độ cuối {min(v[-1] for v in bang11.values()):.0f}–"
         f"{max(v[-1] for v in bang11.values()):.0f} ft")

    # ----------------------- [12] KHE thoi gian (boi so cua 150 s, khong lien tuc)
    tg = sorted(float(c["t_target_TS754_s"]) for c in R["chuyen_bay_vvts"]
                if c["loai"] == "ARR")
    khe = [int(round(x / GIAN_CACH_S)) + 1 for x in tg]
    iv_ts = [round(tg[i] - tg[i - 1], 3) for i in range(1, len(tg))]
    boi = [x / GIAN_CACH_S for x in iv_ts]
    ok12 = (len(arr_tsn) == len(tg)
            and all(abs(b - round(b)) < 1e-6 and round(b) >= 1 for b in boi)
            and all(abs(x - round(x / GIAN_CACH_S) * GIAN_CACH_S) < 1e-6 for x in tg))
    kq("12. Khe thời gian giữ NGUYÊN từ bảng 48 chuyến gốc (bội số của 150 s)",
       ok12,
       f"mọi mốc t_target tại TS754 phải là bội số nguyên của {GIAN_CACH_S:.0f} s "
       f"tính từ T_base, và giãn cách giữa hai chuyến đến liên tiếp của CÙNG MỘT SÂN "
       f"là BỘI SỐ NGUYÊN của {GIAN_CACH_S:.0f} s — khe nào chuyển sang Long Thành "
       f"thì bỏ trống, đó chính là kết quả cần đo (mục (6) của docstring)",
       f"TSN giữ {len(khe)} khe: {khe}; giãn cách {sorted(set(iv_ts))} s = bội số "
       f"{sorted(set(int(round(b)) for b in boi))} × 150 s; span "
       f"{tg[-1] - tg[0]:.0f} s. Khe đã chuyển sang Long Thành: "
       f"{sorted(set(range(1, 25)) - set(khe))}")

    # ---------------------------------------------------------------- [13]
    qua755, d755 = [], {}
    for a in arr_tsn:
        d = min(float(cu_ly_nm(TS755[0], TS755[1], w["lat"], w["lon"]))
                for w in S["addwpt"].get(a, []))
        d755[a] = round(d, 3)
        if d <= TOL_FIX_NM:
            qua755.append((a, round(d, 3)))
    n9d = sum(1 for a in dep_tsn if chi10.get(a, ["", ""])[1] in ("TS-GD01", "TS-GD02"))
    kq("13. Khoá liên động LD1 — 0 chuyến đến TSN đi qua TS755", not qua755,
       f"0/{len(arr_tsn)} ARR của VVTS có waypoint trong {TOL_FIX_NM} NM quanh TS755 "
       f"({TS755[0]}/{TS755[1]}) — Bảng 42a cấm mạch MOXEB→TS755→IF khi có tàu cất "
       f"cánh SID Bắc rẽ phải",
       f"{len(qua755)} chuyến dùng TS755; waypoint gần TS755 nhất trong cả "
       f"{len(arr_tsn)} chuyến = {min(d755.values()):.2f} NM; kịch bản có {n9d} "
       f"chuyến đi SID Bắc rẽ phải (9D) nên điều kiện 'No DEP' KHÔNG thoả")

    # ---------------------------------------------------------------- [14]
    co_del = {a for a in acids if a in S["dele"]}
    arr_khong_del = sorted(set(arr) - co_del)
    dep_co_del = sorted(set(dep) & co_del)
    xa = {}
    for a in dep:
        ws = S["addwpt"].get(a, [])
        rw = THR["25L"] if san[a] == "VVTS" else THR["23L"]
        xa[a] = round(float(cu_ly_nm(rw[0], rw[1], ws[-1]["lat"], ws[-1]["lon"])), 1)
    gan = sorted((a, d) for a, d in xa.items() if d < 30.0)
    kq("14. Mọi tàu bay được thu hồi bằng DEL hoặc còn đang bay khi kết thúc",
       not arr_khong_del and not dep_co_del and not gan,
       "mọi ARR (tàu hạ cánh — sẽ đọng lại sân) phải có DEL; mọi DEP không DEL phải "
       "có waypoint cuối ≥ 30 NM khỏi CHC cất cánh (mục 4.1)",
       f"{len(co_del)} lệnh DEL; {len(arr_khong_del)} ARR thiếu DEL; "
       f"{len(dep_co_del)} DEP bị DEL; waypoint cuối của {len(dep)} DEP cách CHC "
       f"{min(xa.values()):.0f}–{max(xa.values()):.0f} NM, {len(gan)} chuyến < 30 NM"
       + (f"; BẤT THƯỜNG arr_thieu_DEL={arr_khong_del[:3]} gan={gan[:3]}"
          if (arr_khong_del or dep_co_del or gan) else ""))

    # ----------------------- [15] phan chia 48 chuyen — TU AP LAI quy tac 5.6.2
    mong_san, mong_can_cu, chin = phan_chia_mong_doi()
    lech15 = sorted((a, san[a], mong_san.get(a)) for a in acids
                    if mong_san.get(a) != san[a])
    thieu15 = sorted(set(mong_san) - set(acids))
    n_dl_lt = sum(1 for a in mong_san if mong_can_cu[a] == "du_lieu_that"
                  and mong_san[a] == "VVLT")
    n_dl_ts = sum(1 for a in mong_san if mong_can_cu[a] == "du_lieu_that"
                  and mong_san[a] == "VVTS")
    n_qu_lt = sum(1 for a in mong_san if mong_can_cu[a] != "du_lieu_that"
                  and mong_san[a] == "VVLT")
    n_qu_ts = sum(1 for a in mong_san if mong_can_cu[a] != "du_lieu_that"
                  and mong_san[a] == "VVTS")
    cxn = {c["callsign"]: c.get("can_xac_nhan")
           for c in R["phan_chia_48"]["bang_48"]}
    thieu_cxn = sorted(a for a in mong_san
                       if mong_can_cu[a] != "du_lieu_that" and not cxn.get(a))
    ok15 = not lech15 and not thieu15 and not thieu_cxn and len(mong_san) == 48
    kq("15. Phân chia 48 lần chuyến — bộ kiểm TỰ ÁP LẠI quy tắc mục 5.6.2", ok15,
       "bộ kiểm KHÔNG đọc trường kết luận `san_bay_sau_phan_chia`; nó tự áp quy tắc "
       "lên dữ liệu nguyên thuỷ của hồ sơ khảo sát (pham_vi / hang_VN / "
       "cu_ly_lon_vong_km) cho 39 chuyến, và tự áp quy ước quốc tịch hãng (mã hãng + "
       "danh sách mã hãng Việt Nam của chính hồ sơ) cho 9 chuyến; kết quả phải khớp "
       "100% phân nhánh HÌNH HỌC đo từ .scn, và cả 9 chuyến quy ước phải mang "
       "can_xac_nhan: true",
       f"39 chuyến dữ liệu thật → {n_dl_lt} LT / {n_dl_ts} TSN; 9 chuyến quy ước → "
       f"{n_qu_lt} LT / {n_qu_ts} TSN; tổng {n_dl_lt + n_qu_lt} LT / "
       f"{n_dl_ts + n_qu_ts} TSN = {len(mong_san)} lần chuyến. {len(lech15)} chuyến "
       f"lệch so với hình học đo từ .scn; {len(thieu15)} chuyến thiếu trong .scn; "
       f"{len(thieu_cxn)} chuyến quy ước thiếu can_xac_nhan"
       + (f"; LỆCH {lech15[:6]}" if lech15 else "")
       + (f"; THIẾU can_xac_nhan {thieu_cxn}" if thieu_cxn else ""))

    # ------------------------------------------------- [29] GOC RE TREN LO TRINH
    # Phep kiem RE TIEN bat "cung luon bi nen thanh mot diem". LNAV chuyen fix
    # truoc khi toi noi mot cu ly turndist = R x tan(goc/2) va engine KHONG co
    # tran cho tri nay (activewpdata.py:173 -- chu thich dong 84 ghi "max 4 times
    # radius" nhung chua bao gio duoc cai). Goc 160 do cho he so tan(80) = 5,68,
    # do duoc 6,07 NM cat goc; goc 120 do cho 1,73 lan ban kinh.
    #
    # Phep kiem "cao do don dieu khong giam" KHONG bat duoc loi nay -- ban
    # 27/12/2026 dat muc do nhung 15/19 chuyen di van re 160 do ngay sau khi roi
    # dat. Do la ly do muc nay ton tai.
    goc = []
    for a in acids:
        w = addwpt.get(a) or []
        # Tau DEP duoc CRE tai BEN roi LAN bang MOVE toi vi tri cho: vi tri CRE
        # KHONG phai diem dau cua lo trinh bay, noi no vao waypoint dau se tao ra
        # mot "goc re" ma thuc te la goc giua huong do ben va huong duong CHC.
        # Tau ARR thi nguoc lai: CRE chinh la diem vao STAR.
        dau = ([] if a in dep_tsn or a in dep_lt
               else [(cre[a]["lat"], cre[a]["lon"])])
        p = dau + [(x["lat"], x["lon"]) for x in w]
        p = [q for k, q in enumerate(p)
             if k == 0 or cu_ly_m(p[k - 1][0], p[k - 1][1], q[0], q[1]) > 1.0]
        for k in range(1, len(p) - 1):
            b1 = phuong_vi_do(p[k - 1][0], p[k - 1][1], p[k][0], p[k][1])
            b2 = phuong_vi_do(p[k][0], p[k][1], p[k + 1][0], p[k + 1][1])
            g = abs((b2 - b1 + 180.0) % 360.0 - 180.0)
            goc.append((g, a, k, round(p[k][0], 5), round(p[k][1], 5)))
    goc.sort(reverse=True)
    vp29 = [x for x in goc if x[0] > GOC_RE_TOI_DA_DO]
    kq("29. Không lộ trình nào có góc rẽ quá lớn giữa hai chặng liên tiếp",
       not vp29,
       f"góc đổi hướng tại MỌI waypoint ≤ {GOC_RE_TOI_DA_DO:.0f}° — vượt ngưỡng gần "
       f"như luôn là một CUNG LƯỢN của KMZ bị nén thành một điểm, khiến LNAV cắt góc "
       f"từ R×tan(góc/2) và tàu rẽ ngay sau khi rời đất",
       f"lớn nhất {goc[0][0]:.1f}° ({goc[0][1]} tại waypoint {goc[0][2]}, "
       f"{goc[0][3]:.5f},{goc[0][4]:.5f}); {len(vp29)} waypoint vượt ngưỡng"
       + (f": {[(x[1], round(x[0], 1)) for x in vp29[:6]]}" if vp29 else ""))

    # ------------------------------------------------- [30] PDG 3,3 % DOAN LEO
    # Moi waypoint cua doan LEO BAN DAU (truoc khong che cong bo dau tien) phai
    # dat gradient thiet ke 3,3 % tinh tu DER 25L o 5 m -- ICAO Doc 8168 Vol II
    # muc 2.2. Bo kiem TU DOC geojson KMZ de biet fix nao CO khong che cong bo,
    # khong hoi bo sinh.
    cb_fix = khong_che_cong_bo_sid()
    vp30, ct30 = [], []
    for a in dep_tsn:
        w = addwpt.get(a) or []
        gap_cong_bo = False
        for x in w:
            kh = gan_khong_che(cb_fix, x["lat"], x["lon"])
            if gap_cong_bo:
                break
            d_nm = float(cu_ly_m(x["lat"], x["lon"], DER_25L[0], DER_25L[1])) / 1852.0
            alt = float(x["alt"]) if x["alt"] is not None else None
            if kh is not None:
                gap_cong_bo = True
                continue                      # diem CO khong che -> theo tri cong bo
            if alt is None or d_nm < 0.3 or alt <= 35.0:
                continue                      # diem roi dat tren CHC
            can = PDG_GOC_FT + PDG_FT_TREN_NM * d_nm
            ct30.append((a, round(d_nm, 2), alt, round(can, 0)))
            if alt < can - 1.0:
                vp30.append((a, round(d_nm, 2), alt, round(can, 0)))
    kq("30. Đoạn leo ban đầu của SID đạt gradient thiết kế 3,3 %", not vp30,
       f"mọi waypoint KHÔNG CÓ khống chế công bố nằm trước khống chế đầu tiên phải có "
       f"cao độ ≥ {PDG_GOC_FT:.0f} ft + {PDG_FT_TREN_NM:.0f} ft/NM × cự ly từ DER 25L "
       f"(ICAO Doc 8168 Vol II mục 2.2); điểm CÓ khống chế công bố thì theo trị công bố",
       f"{len(ct30)} waypoint thuộc diện kiểm, {len(vp30)} thiếu gradient"
       + (f": {vp30[:6]}" if vp30 else ""))

    # ------------------------------------------------- [31] CUA KHOP HUONG BAY
    # Bo kiem TU TINH phuong vi tu TSN toi san bay doi ung va toi diem vao/ra cua
    # tung phuong thuc, roi tu chon cua GAN NHAT -- khong doc truong `star`/`sid`
    # cua ho so luat de ket luan, chi doc de DOI CHIEU.
    tu_chon, lech31 = tc9, _l9
    # So voi CUA DO TU .scn (chi9/chi10 anh xa bang TOA DO waypoint), KHONG so voi
    # truong `star`/`sid` cua ho so luat -- neu so voi ho so thi muc nay chi kiem
    # chinh ho so, con bo sinh co bam theo ho so hay khong thi khong ai soat.
    vp31 = []
    for k, v in tu_chon.items():
        do_scn = (chi9.get(k) or chi10.get(k) or [None, None])[1]
        mong = (B31_STAR_CUA.get(v["gan_nhat"])
                or CUA_RA_TSN.get(v["gan_nhat"].split()[0]))
        v["cua_do_tu_scn"] = do_scn
        v["cua_gan_nhat"] = mong
        if do_scn is None or mong is None or do_scn != mong:
            vp31.append((k, do_scn, mong, v["gan_nhat"]))
    kq("31. Mỗi chuyến ra/vào đúng cửa gần hướng bay thật nhất", not vp31,
       "bộ kiểm tự đo phương vị TSN → sân bay đối ứng (airports.dat) và TSN → điểm "
       "vào/ra của từng phương thức (geojson KMZ), tự chọn phương thức có phương vị "
       "gần nhất, rồi so cửa của phương thức ấy với CỬA ĐO TỪ .scn (toạ độ waypoint "
       "so với IAF / fix cuối) — không so với trường star/sid của hồ sơ luật",
       f"{len(tu_chon)} chuyến đối chiếu, {len(vp31)} chuyến lệch; lệch hướng còn lại "
       f"lớn nhất {lech31:.1f}° (hình học của chính bộ cửa — TSN không có cửa nào "
       f"trong cung phần tư BẮC)"
       + (f"; LỆCH (acid, cửa trong .scn, cửa gần nhất, phương thức) {vp31[:6]}"
          if vp31 else ""))

    ghi.update(goc_re_lon_nhat_do=[[x[1], round(x[0], 1), x[2]] for x in goc[:10]],
               pdg_doan_leo=ct30, cua_tu_chon_doc_lap=tu_chon,
               so_wp=so_wp, chia_den=dem9, chia_den_mong_doi=mong_den,
               chia_den_chi_tiet=chi9, chia_di=dem10, chia_di_mong_doi=mong_di,
               chia_di_chi_tiet=chi10, cao_do_sid=bang11,
               khe_den_tsn=khe, khoang_khe_s=iv_ts,
               khe_da_chuyen_sang_LT=sorted(set(range(1, 25)) - set(khe)),
               spd_chi_tiet=ct5, vnav_tra_quyen_s=do6, spd_khoi_hanh_lan=bo_qua6,
               loai_tau_bay=loai, cu_ly_waypoint_toi_TS755_nm=d755,
               waypoint_cuoi_cach_chc_nm=xa,
               phan_chia_tu_ap_quy_tac={"san": mong_san, "can_cu": mong_can_cu,
                                        "chin_chuyen_quy_uoc": chin,
                                        "lech_so_voi_hinh_hoc": lech15},
               t_lenh_cuoi_s=round(S["t_cuoi"], 2), so_dong_lenh=len(S["than"]))
    return ghi


# ============================================================ KIEM DONG (B)
def ma_tran_vet(A: dict[str, np.ndarray]):
    """Ma tran [acid x thoi diem] cho lat/lon/alt/gs/cas — dung chung 19/25/26/28."""
    ac = sorted(A)
    T = np.array(sorted({float(t) for v in A.values() for t in v[:, 0]}))
    sh = (len(ac), len(T))
    LAT, LON, ALT, GS, CAS = (np.full(sh, np.nan) for _ in range(5))
    lech = 0.0
    for k, a in enumerate(ac):
        v = A[a]
        j = np.searchsorted(T, v[:, 0])
        j = np.clip(j, 0, len(T) - 1)
        lech = max(lech, float(np.max(np.abs(T[j] - v[:, 0]))))
        LAT[k, j], LON[k, j] = v[:, 1], v[:, 2]
        ALT[k, j], GS[k, j], CAS[k, j] = v[:, 3], v[:, 4], v[:, 5]
    return ac, T, LAT, LON, ALT, GS, CAS, lech


def moc_cham_banh(v: np.ndarray, thr, brg_do, t_tu: float):
    """(t_cham_banh, s_cham_banh_nm, s_mau_truoc_nm, alt_mau_truoc_ft).

    "Lan ha canh" = moc CHAM BANH: mau dau tien sau fix hoi tu co cao do <= 1 ft
    (nguong GND cua engine). KHONG dung "vuot nguong khi con dang bay": nhanh TSN
    phat DELRTE + chuoi MOVE ban giao khi tau CON TRUOC nguong 25R va con 55-68 ft,
    nen khong ton tai mau nao vua > 10 ft vua o sau nguong.
    """
    m = (v[:, 0] >= t_tu) & (v[:, 3] <= 1.0)
    if not m.any():
        return None, None, None, None
    i = int(np.where(m)[0][0])
    s_i = float(doc_truc_nm(v[i, 1], v[i, 2], thr, brg_do))
    if i == 0:
        return float(v[i, 0]), s_i, None, None
    a0, a1 = float(v[i - 1, 3]), float(v[i, 3])
    t0, t1 = float(v[i - 1, 0]), float(v[i, 0])
    t_td = t0 + (t1 - t0) * (a0 - 1.0) / max(a0 - a1, 1e-9) if a0 > 1.0 else t0
    s_p = float(doc_truc_nm(v[i - 1, 1], v[i - 1, 2], thr, brg_do))
    return float(min(max(t_td, t0), t1)), s_i, s_p, a0


def vi_tri_tai(v: np.ndarray, t: float):
    if t < v[0, 0] or t > v[-1, 0]:
        return None
    return (float(np.interp(t, v[:, 0], v[:, 1])),
            float(np.interp(t, v[:, 0], v[:, 2])),
            float(np.interp(t, v[:, 0], v[:, 3])))


def khe_tu_moc(t_fix: dict, g: list) -> tuple[list, list, float]:
    """Suy KHE tu chinh moc do duoc: khe_i = round((t_i - t_min)/150) + 1.

    Tra (thu_tu_acid, khe, lech_lon_nhat_so_voi_luoi_150s). Hoan toan doc lap voi
    ho so luat — chi dung vet mo phong.
    """
    tt = sorted((x for x in g if t_fix.get(x) is not None), key=lambda x: t_fix[x])
    if not tt:
        return [], [], 1e9
    t0 = t_fix[tt[0]]
    khe = [int(round((t_fix[a] - t0) / GIAN_CACH_S)) + 1 for a in tt]
    lech = max(abs((t_fix[a] - t0) - (k - 1) * GIAN_CACH_S)
               for a, k in zip(tt, khe))
    return tt, khe, lech


def tren_chc(v: np.ndarray, thr, der, brg_do):
    """Mat na mau 'dang o tren duong CHC': lech tim <= 30 m, doc truc trong pham
    vi duong CHC (+/- 100 m), cao do <= 10 ft."""
    L = float(cu_ly_m(thr[0], thr[1], der[0], der[1]))
    s = np.asarray(doc_truc_nm(v[:, 1], v[:, 2], thr, brg_do)) * 1852.0
    e = np.asarray(lech_tim_m(v[:, 1], v[:, 2], thr, brg_do))
    return (e <= NUA_RONG_CHC_M) & (s >= -100.0) & (s <= L + 100.0) \
        & (v[:, 3] <= NGUONG_BAY_FT), L


def kiem_dong(S: dict, ST: dict, A: dict, G: dict) -> dict:   # noqa: C901, PLR0915
    """Muc 16-28: do tu VET MO PHONG that."""
    arr_tsn, arr_lt = G["arr"]["tsn"], G["arr"]["lt"]
    dep_tsn, dep_lt = G["dep"]["tsn"], G["dep"]["lt"]
    acids = G["acid"]["tsn"] + G["acid"]["lt"]
    la_tsn_set = set(G["acid"]["tsn"])
    do: dict = {}

    # ---------------------------------------------------------------- [16]
    thieu = sorted(set(acids) - set(A))
    thua = sorted(set(A) - set(acids))
    kq(f"16. Đủ {TONG_LAN_CHUYEN} tàu bay được tạo trong mô phỏng",
       not thieu and not thua,
       "mọi ACID của .scn đều xuất hiện trong vết, không có ACID lạ",
       f"{len(A)}/{TONG_LAN_CHUYEN} ACID có vết; {len(thieu)} thiếu, {len(thua)} lạ; "
       f"mô phỏng dừng tại t={ST['simt_cuoi']:.1f} s, performance_model="
       f"{ST['perf']!r}" + (f"; NGOẠI LỆ engine {ST['loi']}" if ST.get("loi")
                            else "; không ngoại lệ")
       + (f"; thiếu {thieu[:5]}" if thieu else ""))

    # ---------------------------------------------------------------- [17]
    t_fix, d_fix, alt_fix, gc17 = {}, {}, {}, {}
    for nhom, fix, g in (("TS754", TS754, arr_tsn), ("LT754", LT754, arr_lt)):
        for a in g:
            v = A[a]
            vb = v[v[:, 3] > NGUONG_BAY_FT]
            ts, d, al = cpa_toi_diem(vb if len(vb) > 2 else v, fix)
            t_fix[a], d_fix[a], alt_fix[a] = ts, d, al
        tt, khe, lech = khe_tu_moc(t_fix, g)
        iv = [round(t_fix[tt[i]] - t_fix[tt[i - 1]], 2) for i in range(1, len(tt))]
        gc17[nhom] = dict(
            so_chuyen=len(tt), khe=khe, lech_luoi_s=round(lech, 2),
            so_khoang=len(iv), min=min(iv) if iv else 0.0,
            max=max(iv) if iv else 0.0,
            boi_so=sorted({int(round(x / GIAN_CACH_S)) for x in iv}),
            t_dau=round(t_fix[tt[0]], 2), t_cuoi=round(t_fix[tt[-1]], 2),
            cu_ly_tam_fix_m=[round(d_fix[a] * 1852.0, 1) for a in tt],
            thu_tu=tt, khoang_s=iv)
    vp17 = [(k, v["lech_luoi_s"]) for k, v in gc17.items()
            if v["lech_luoi_s"] > DUNG_SAI_GIAN_CACH_S]
    kq("17. Giãn cách THỰC tại TS754 / LT754 — bám đúng lưới khe 150 s", not vp17,
       f"mọi mốc qua fix hội tụ phải nằm trên lưới {GIAN_CACH_S:.0f} s tính từ "
       f"chuyến đầu tiên của chính sân đó, lệch ≤ {DUNG_SAI_GIAN_CACH_S:.1f} s "
       f"(đo từ vết, nội suy parabol trên bình phương cự ly tới tâm fix). Khe trống "
       f"là KẾT QUẢ của phép chia, không phải lỗi.",
       "; ".join(
           f"{k}: {v['so_chuyen']} chuyến, khe {v['khe']}, lệch lưới lớn nhất "
           f"{v['lech_luoi_s']:.2f} s, giãn cách {v['min']:.1f}–{v['max']:.1f} s "
           f"(= {v['boi_so']} × 150 s), t {v['t_dau']:.0f}→{v['t_cuoi']:.0f} s, "
           f"cự ly tới tâm fix {min(v['cu_ly_tam_fix_m']):.0f}–"
           f"{max(v['cu_ly_tam_fix_m']):.0f} m"
           for k, v in gc17.items())
       + (f"; VI PHẠM {vp17}" if vp17 else ""))

    # ---------------------------------------------------------------- [18]
    ng18, vp18 = {}, []
    for nhom, rw, g in (("VVTS 25R", "25R", arr_tsn), ("VVLT 23R", "23R", arr_lt)):
        tt, sd = {}, {}
        for a in g:
            t, s_i, s_p, a_p = moc_cham_banh(A[a], THR[rw], BRG[rw], t_fix[a] or 0.0)
            if t is None:
                vp18.append((a, "khong bat duoc moc cham banh sau fix hoi tu"))
            else:
                tt[a] = t
                sd[a] = [round(s_i, 3), (None if s_p is None else round(s_p, 3)),
                         (None if a_p is None else round(a_p, 1))]
        thu_tu = sorted(tt, key=lambda x: tt[x])
        cap: list[list] = []
        for i in range(1, len(thu_tu)):
            l_, f_ = thu_tu[i - 1], thu_tu[i]
            pl = vi_tri_tai(A[l_], tt[l_])
            pf = vi_tri_tai(A[f_], tt[l_])
            bay_sau = bool(pf and pf[2] > NGUONG_BAY_FT)
            d_ = (float(cu_ly_nm(pl[0], pl[1], pf[0], pf[1]))
                  if pl and pf else float("nan"))
            cap.append([l_, f_, round(tt[f_] - tt[l_], 2), round(d_, 2),
                        (round(pf[2], 0) if pf else None), bay_sau])
        hl = [c for c in cap if c[5]]
        ng18[nhom] = dict(
            so_chuyen=len(tt), so_cap=len(cap), so_cap_tau_sau_dang_bay=len(hl),
            dt_min=min((c[2] for c in cap), default=0.0),
            dt_max=max((c[2] for c in cap), default=0.0),
            d_min=min((c[3] for c in hl), default=None),
            d_max=max((c[3] for c in hl), default=None),
            gan_nhat=min(hl, key=lambda c: c[3]) if hl else None, cap=cap,
            t_cham_banh={a: round(t, 2) for a, t in tt.items()},
            doc_truc_cham_banh_nm=sd)
    ok18 = (not vp18
            and ng18["VVTS 25R"]["so_chuyen"] == len(arr_tsn)
            and ng18["VVLT 23R"]["so_chuyen"] == len(arr_lt)
            and all(v["so_cap"] == v["so_cap_tau_sau_dang_bay"]
                    for v in ng18.values()))
    kq("18. Giãn cách tại ngưỡng từng sân (thời gian + cự ly giữa hai lần hạ cánh)",
       ok18,
       f"bắt được mốc chạm bánh cho CẢ {len(arr_tsn)} chuyến TSN và {len(arr_lt)} "
       f"chuyến LT; cự ly đo tại đúng lúc tàu trước chạm bánh và CHỈ KHI tàu sau CÒN "
       f"ĐANG BAY (> {NGUONG_BAY_FT:.0f} ft, mục 4.4)",
       "; ".join(
           f"{k}: {v['so_chuyen']} chuyến → {v['so_cap']} cặp (tàu sau còn bay "
           f"{v['so_cap_tau_sau_dang_bay']}), thời gian {v['dt_min']:.1f}–"
           f"{v['dt_max']:.1f} s, cự ly "
           + (f"{v['d_min']:.2f}–{v['d_max']:.2f} NM (gần nhất "
              f"{v['gan_nhat'][0]}/{v['gan_nhat'][1]} {v['gan_nhat'][3]:.2f} NM)"
              if v["gan_nhat"] else "—")
           + f", chạm bánh ở dọc trục "
             f"{min(x[0] for x in v['doc_truc_cham_banh_nm'].values()):+.3f}.."
             f"{max(x[0] for x in v['doc_truc_cham_banh_nm'].values()):+.3f} NM "
             f"sau ngưỡng"
           for k, v in ng18.items())
       + (f"; VI PHẠM {vp18[:4]}" if vp18 else ""))

    # --------------------------------------------------- ma tran vet dung chung
    ac, T, LAT, LON, ALT, GS, CAS, lech_t = ma_tran_vet(A)
    la_tsn = np.array([a in la_tsn_set for a in ac])

    # ---------------------------------------------------------------- [19]
    vi_pham19, gan_nhat19, n_cap19, n_mau19 = [], None, 0, 0
    gan_dung19 = None
    for jt in range(len(T)):
        alt = ALT[:, jt]
        fly = np.isfinite(alt) & (alt > NGUONG_BAY_FT)
        ia = np.where(fly & la_tsn)[0]
        ib = np.where(fly & ~la_tsn)[0]
        if not len(ia) or not len(ib):
            continue
        n_mau19 += 1
        d = np.asarray(cu_ly_nm(LAT[ia, jt][:, None], LON[ia, jt][:, None],
                                LAT[ib, jt][None, :], LON[ib, jt][None, :]))
        dz = np.abs(alt[ia][:, None] - alt[ib][None, :])
        n_cap19 += d.size
        i, j = np.unravel_index(int(np.argmin(d)), d.shape)
        if gan_nhat19 is None or d[i, j] < gan_nhat19[0]:
            gan_nhat19 = (float(d[i, j]), ac[ia[i]], ac[ib[j]], float(T[jt]),
                          float(dz[i, j]), float(alt[ia[i]]), float(alt[ib[j]]),
                          [round(float(LAT[ia[i], jt]), 5),
                           round(float(LON[ia[i], jt]), 5)],
                          [round(float(LAT[ib[j], jt]), 5),
                           round(float(LON[ib[j], jt]), 5)])
        dmask = np.where(dz < ZONEDH_FT, d, np.inf)
        if np.isfinite(dmask).any():
            i, j = np.unravel_index(int(np.argmin(dmask)), dmask.shape)
            if gan_dung19 is None or dmask[i, j] < gan_dung19[0]:
                gan_dung19 = (float(d[i, j]), ac[ia[i]], ac[ib[j]], float(T[jt]),
                              float(dz[i, j]), float(alt[ia[i]]), float(alt[ib[j]]),
                              [round(float(LAT[ia[i], jt]), 5),
                               round(float(LON[ia[i], jt]), 5)],
                              [round(float(LAT[ib[j], jt]), 5),
                               round(float(LON[ib[j], jt]), 5)])
        bad = (d < ZONER_NM) & (dz < ZONEDH_FT)
        for i2, j2 in zip(*np.where(bad)):
            vi_pham19.append([round(float(T[jt]), 2), ac[ia[i2]], ac[ib[j2]],
                              round(float(d[i2, j2]), 3),
                              round(float(dz[i2, j2]), 1),
                              round(float(alt[ia[i2]]), 0),
                              round(float(alt[ib[j2]]), 0)])
    g19, gd19 = gan_nhat19, gan_dung19
    gop19: dict[str, list] = {}
    for t_, x_, y_, d_, dz_, _az, _bz in vi_pham19:
        k = f"{x_}|{y_}"
        if k in gop19:
            g_ = gop19[k]
            g_[0] += 1
            g_[2] = t_
            if d_ < g_[3]:
                g_[3], g_[4] = d_, t_
            g_[5] = min(g_[5], dz_)
        else:
            gop19[k] = [1, t_, t_, d_, t_, dz_]
    kq("19. Phân cách giữa tàu bay HAI SÂN BAY (VVTS × VVLT)", not vi_pham19,
       f"0 cặp (tàu VVTS, tàu VVLT) vi phạm ĐỒNG THỜI {ZONER_NM:.0f} NM ngang VÀ "
       f"{ZONEDH_FT:.0f} ft đứng (ZONER/ZONEDH của chính .scn); chỉ xét tàu đang bay "
       f"> {NGUONG_BAY_FT:.0f} ft (mục 4.4)",
       f"{n_cap19} lượt cặp-mẫu trên {n_mau19} mẫu thời gian có cả hai sân cùng bay; "
       f"{len(vi_pham19)} lượt vi phạm thuộc {len(gop19)} cặp tàu bay. "
       + (f"Cặp GẦN NHẤT (mọi chênh cao): {g19[1]} × {g19[2]} tại t={g19[3]:.1f} s — "
          f"ngang {g19[0]:.2f} NM, chênh cao {g19[4]:.0f} ft (cao độ {g19[5]:.0f} / "
          f"{g19[6]:.0f} ft), vị trí {g19[7]} / {g19[8]}. " if g19 else
          "Không mẫu nào có cả hai sân cùng bay. ")
       + (f"Cặp GẦN NHẤT KHI CHƯA ĐỦ PHÂN CÁCH ĐỨNG (< {ZONEDH_FT:.0f} ft): "
          f"{gd19[1]} × {gd19[2]} tại t={gd19[3]:.1f} s — ngang {gd19[0]:.2f} NM, "
          f"chênh cao {gd19[4]:.0f} ft (cao độ {gd19[5]:.0f} / {gd19[6]:.0f} ft), "
          f"vị trí {gd19[7]} / {gd19[8]}" if gd19 else
          f"Không cặp nào chênh cao < {ZONEDH_FT:.0f} ft")
       + (f". VI PHẠM theo cặp: {gop19}" if gop19 else ""))

    # ---------------------------------------------------------------- [20]
    def phan_loai(k: str) -> str:
        x, y = k.split("|")
        return "cung_san" if (x in la_tsn_set) == (y in la_tsn_set) else "khac_san"

    conf = ST.get("conf") or {}
    cung = {k: v for k, v in conf.items() if phan_loai(k) == "cung_san"}
    khac = {k: v for k, v in conf.items() if phan_loai(k) == "khac_san"}
    los_all = sorted(set(ST.get("los_all") or []))
    los_cung = [k for k in los_all if phan_loai(k) == "cung_san"]
    los_khac = [k for k in los_all if phan_loai(k) == "khac_san"]
    n_dinh = max((n for _t, n in (ST.get("conf_n") or [(0, 0)])), default=0)
    kq("20. Cặp xung đột do chính engine phát hiện (tách cùng sân / khác sân)", True,
       "SỐ LIỆU — đếm confpairs_unique tích luỹ của bs.traf.cd (CDMETHOD STATEBASED, "
       f"ZONER {ZONER_NM:.0f} NM / ZONEDH {ZONEDH_FT:.0f} ft / DTLOOK 300 s, "
       "RESO OFF); LOS = vi phạm phân cách thực sự. Bộ phát hiện của engine KHÔNG "
       "lọc tàu trên mặt đất — phép đo đúng nằm ở mục 19.",
       f"xung đột (dự báo trong 300 s): {len(conf)} cặp — {len(cung)} CÙNG SÂN, "
       f"{len(khac)} KHÁC SÂN; đỉnh {n_dinh} cặp đồng thời. LOS (vi phạm thực): "
       f"{len(los_all)} cặp — {len(los_cung)} cùng sân, {len(los_khac)} khác sân"
       + (f". 5 cặp KHÁC SÂN dai nhất: "
          f"{sorted(khac.items(), key=lambda x: -x[1][1])[:5]}" if khac else "")
       + (f". LOS khác sân: {los_khac[:6]}" if los_khac else ""))

    # ---------------------------------------------------------------- [21]
    vp21, ca21 = [], {}
    for a in arr_tsn + arr_lt:
        al = alt_fix.get(a)
        if al is None:
            vp21.append((a, "khong do duoc cao do tai fix"))
            continue
        ca21[a] = round(al, 1)
        if abs(al - CAO_DO_FIX_FT) > DUNG_SAI_CAO_DO_FT:
            vp21.append((a, round(al, 1)))
    kq("21. Cao độ khi qua TS754 / LT754 = 3000 ft", not vp21,
       f"{CAO_DO_FIX_FT:.0f} ± {DUNG_SAI_CAO_DO_FT:.0f} ft cho cả "
       f"{len(arr_tsn) + len(arr_lt)} chuyến đến (nội suy tại thời điểm cự ly tới "
       f"tâm fix cực tiểu)",
       f"{len(ca21)}/{len(arr_tsn) + len(arr_lt)} đo được; khoảng "
       f"{min(ca21.values()):.0f}–{max(ca21.values()):.0f} ft, lệch lớn nhất "
       f"{max(abs(v - CAO_DO_FIX_FT) for v in ca21.values()):.0f} ft; "
       f"{len(vp21)} chuyến ngoài dung sai" + (f": {vp21[:6]}" if vp21 else ""))

    # ---------------------------------------------------------------- [22]
    vp22, bang22 = [], {}
    for nhom, rw, g in (("VVTS 25R", "25R", arr_tsn), ("VVLT 23R", "23R", arr_lt)):
        for a in g:
            v = A[a]
            w = v[(v[:, 0] >= (t_fix[a] or 0.0)) & (v[:, 3] > 50.0)]
            bang22[a] = []
            if not len(w):
                vp22.append((a, "không có mẫu sau fix hội tụ"))
                continue
            d = np.asarray(cu_ly_nm(THR[rw][0], THR[rw][1], w[:, 1], w[:, 2]))
            for cu, lo, hi in CONG:
                i = int(np.argmin(np.abs(d - cu)))
                ias = float(w[i, 5])
                bang22[a].append([cu, round(float(d[i]), 2), round(ias, 1)])
                if abs(float(d[i]) - cu) > 0.5:
                    vp22.append((a, f"khong co mau gan cong {cu:.0f} NM "
                                    f"(gan nhat {d[i]:.2f} NM)"))
                elif not (lo <= ias <= hi):
                    vp22.append((a, f"cong {cu:.0f} NM: {ias:.0f} kt ngoai dai "
                                    f"{lo:.0f}-{hi:.0f}"))
    g10 = [bang22[a][0][2] for a in arr_tsn + arr_lt if len(bang22[a]) == 2]
    g5 = [bang22[a][1][2] for a in arr_tsn + arr_lt if len(bang22[a]) == 2]
    kq("22. Tốc độ tại cổng 10 NM / 5 NM trước ngưỡng (quy định 3.10.2)", not vp22,
       "cổng 10 NM 160–180 kt CAS, cổng 5 NM 150–160 kt CAS cho cả hai sân; chỉ đo "
       "TRÊN ĐOẠN TIẾP CẬN CHÓT (sau fix hội tụ) — mục 4.4",
       f"{len(g10)}/{len(arr_tsn) + len(arr_lt)} chuyến: cổng 10 NM {min(g10):.0f}–"
       f"{max(g10):.0f} kt CAS, cổng 5 NM {min(g5):.0f}–{max(g5):.0f} kt CAS; "
       f"{len(vp22)} vi phạm" + (f": {vp22[:6]}" if vp22 else ""))

    # ---------------------------------------------------------------- [23]
    cham, dung, vp23 = {}, {}, []
    for a in arr_tsn + arr_lt:
        v = A[a]
        tf = t_fix[a] or 0.0
        m = (v[:, 0] >= tf) & (v[:, 3] <= 1.0)
        cham[a] = round(float(v[m, 0][0]), 2) if m.any() else None
        m2 = m & (v[:, 4] < 5.0)
        dung[a] = round(float(v[m2, 0][0]), 2) if m2.any() else None
        if dung[a] is None:
            vp23.append((a, f"alt<=1ft {'co' if cham[a] else 'khong'}, gs<5kt khong"))
    n_cham = sum(1 for a in cham if cham[a] is not None)
    n_dung = sum(1 for a in dung if dung[a] is not None)
    n_arr = len(arr_tsn) + len(arr_lt)
    kq("23. Mọi chuyến đến thật sự CHẠM BÁNH và dừng hẳn", not vp23,
       "mỗi chuyến đến phải có mẫu cao độ ≤ 1 ft VÀ GS < 5 kt sau khi qua fix hội tụ",
       f"{n_cham}/{n_arr} chuyến có mẫu ≤ 1 ft; {n_dung}/{n_arr} chuyến có mẫu ≤ 1 ft "
       f"và GS < 5 kt ({len(arr_tsn)} đến TSN + {len(arr_lt)} đến LT)"
       + (f"; THIẾU {vp23[:6]}" if vp23 else ""))

    # ---------------------------------------------------------------- [24]
    nt = ST["ntraf"]
    tn = np.array([x[0] for x in nt], dtype=float)
    nn = np.array([x[1] for x in nt], dtype=int)
    chuoi300 = [[int(t), int(nn[int(np.argmin(np.abs(tn - t)))])]
                for t in range(0, int(T_END) + 1, 300)]
    dd = np.diff(nn)
    so_giam = int((dd < 0).sum())
    dinh = sum(1 for i in range(1, len(nn) - 1)
               if nn[i] > nn[i - 1] and nn[i] > nn[i + 1])
    kq("24. ntraf KHÔNG tăng đơn điệu (bẫy tàu đọng, mục 4.1)", so_giam > 0,
       "chuỗi ntraf phải có ít nhất một bước GIẢM — tăng đơn điệu nghĩa là tàu hết "
       "nhiệm vụ không được thu hồi",
       f"{so_giam} bước giảm / {len(dd)} bước; {dinh} đỉnh cục bộ; ntraf lớn nhất "
       f"{nn.max()} (t={tn[int(np.argmax(nn))]:.0f} s), cuối cùng {nn[-1]}; chuỗi "
       f"theo 300 s {[x[1] for x in chuoi300]}")

    # --------------------- [25] BIXEX va ANHOA — hai diem DUNG CHUNG tach do cao
    # Bang 39 danh dau ca hai la "Dung chung - tach theo do cao" giua TSN va LT;
    # P67: "SID o duoi, STAR va khu cho o tren, phan cach toi thieu 1000 ft".
    dc25, vp25 = {}, []
    for ten, p in (("BIXEX", BIXEX), ("ANHOA", ANHOA)):
        cua_so = []
        for a in sorted(acids):
            v = A[a]
            dd_ = np.asarray(cu_ly_nm(p[0], p[1], v[:, 1], v[:, 2]))
            msk = (dd_ <= R_DIEM_CHUNG_NM) & (v[:, 3] > NGUONG_BAY_FT)
            if not msk.any():
                continue
            w = v[msk]
            cua_so.append(["VVTS" if a in la_tsn_set else "VVLT", a,
                           round(float(w[0, 0]), 1), round(float(w[-1, 0]), 1),
                           round(float(w[:, 3].min()), 0),
                           round(float(w[:, 3].max()), 0),
                           round(float(dd_[msk].min()), 2)])
        gan, chat, n_m = None, [], 0
        for jt in range(len(T)):
            alt = ALT[:, jt]
            fly = np.isfinite(alt) & (alt > NGUONG_BAY_FT)
            dz0 = np.asarray(cu_ly_nm(p[0], p[1], LAT[:, jt], LON[:, jt]))
            trong = fly & (dz0 <= R_DIEM_CHUNG_NM)
            ia = np.where(trong & la_tsn)[0]
            ib = np.where(trong & ~la_tsn)[0]
            if not len(ia) or not len(ib):
                continue
            n_m += 1
            d = np.asarray(cu_ly_nm(LAT[ia, jt][:, None], LON[ia, jt][:, None],
                                    LAT[ib, jt][None, :], LON[ib, jt][None, :]))
            dv = np.abs(alt[ia][:, None] - alt[ib][None, :])
            i, j = np.unravel_index(int(np.argmin(d)), d.shape)
            if gan is None or d[i, j] < gan[0]:
                gan = (float(d[i, j]), ac[ia[i]], ac[ib[j]], float(T[jt]),
                       float(dv[i, j]), float(alt[ia[i]]), float(alt[ib[j]]))
            for i2, j2 in zip(*np.where(d < ZONER_NM)):
                chat.append([round(float(T[jt]), 2), ac[ia[i2]], ac[ib[j2]],
                             round(float(d[i2, j2]), 3), round(float(dv[i2, j2]), 1),
                             round(float(alt[ia[i2]]), 0),
                             round(float(alt[ib[j2]]), 0)])
        dc25[ten] = dict(
            ban_kinh_nm=R_DIEM_CHUNG_NM, so_mau_ca_hai_san=n_m,
            cua_so_tung_chuyen=cua_so,
            so_chuyen_tsn=sum(1 for x in cua_so if x[0] == "VVTS"),
            so_chuyen_lt=sum(1 for x in cua_so if x[0] == "VVLT"),
            dai_cao_do_tsn_ft=([min(x[4] for x in cua_so if x[0] == "VVTS"),
                                max(x[5] for x in cua_so if x[0] == "VVTS")]
                               if any(x[0] == "VVTS" for x in cua_so) else None),
            dai_cao_do_lt_ft=([min(x[4] for x in cua_so if x[0] == "VVLT"),
                               max(x[5] for x in cua_so if x[0] == "VVLT")]
                              if any(x[0] == "VVLT" for x in cua_so) else None),
            gan_nhat=(None if gan is None else
                      dict(ngang_nm=round(gan[0], 3), tsn=gan[1], lt=gan[2],
                           t_s=round(gan[3], 2), chenh_cao_ft=round(gan[4], 1),
                           alt_tsn_ft=round(gan[5], 0), alt_lt_ft=round(gan[6], 0))),
            so_luot_ngang_duoi_3nm=len(chat),
            chenh_cao_min_khi_ngang_duoi_3nm=(round(min(c[4] for c in chat), 1)
                                              if chat else None),
            chi_tiet=chat[:10])
        for c in chat:
            if c[4] < CHENH_CAO_LD4_FT:
                vp25.append([ten] + c)
    kq("25. BIXEX và ANHOA — hai điểm DÙNG CHUNG, tách theo độ cao (Bảng 39)",
       not vp25,
       f"trong bán kính {R_DIEM_CHUNG_NM:.0f} NM quanh BIXEX và ANHOA, mọi cặp (tàu "
       f"VVTS, tàu VVLT) đang bay phải cách ngang ≥ {ZONER_NM:.0f} NM HOẶC chênh cao "
       f"≥ {CHENH_CAO_LD4_FT:.0f} ft (Bảng 39 'Dùng chung – tách theo độ cao'; P67 "
       f"'phân cách tối thiểu 1000 ft')",
       "; ".join(
           f"{k}: {v['so_chuyen_tsn']} chuyến TSN (cao độ {v['dai_cao_do_tsn_ft']} ft) "
           f"+ {v['so_chuyen_lt']} chuyến LT (cao độ {v['dai_cao_do_lt_ft']} ft) đi "
           f"qua vùng, {v['so_mau_ca_hai_san']} mẫu có cả hai sân cùng trong vùng; "
           + ("hai luồng KHÔNG trùng thời gian trong vùng nên không có cặp nào"
              if v["gan_nhat"] is None else
              f"gần nhất {v['gan_nhat']['tsn']}×{v['gan_nhat']['lt']} "
              f"{v['gan_nhat']['ngang_nm']:.2f} NM ngang / "
              f"{v['gan_nhat']['chenh_cao_ft']:.0f} ft đứng tại "
              f"t={v['gan_nhat']['t_s']:.0f} s (alt {v['gan_nhat']['alt_tsn_ft']:.0f} / "
              f"{v['gan_nhat']['alt_lt_ft']:.0f} ft)")
           + f"; {v['so_luot_ngang_duoi_3nm']} lượt ngang < 3 NM"
           + (f", chênh cao nhỏ nhất khi đó "
              f"{v['chenh_cao_min_khi_ngang_duoi_3nm']:.0f} ft"
              if v["chenh_cao_min_khi_ngang_duoi_3nm"] is not None else "")
           for k, v in dc25.items())
       + (f"; VI PHẠM {vp25[:4]}" if vp25 else ""))

    # ---------------------------------------------------------------- [26]
    tap_dep = set(dep_tsn + dep_lt)
    la_dep = np.array([a in tap_dep for a in ac])
    ld4, vp26 = {}, []
    for ten, p in (("XOBAV", XOBAV), ("SARIP", SARIP)):
        cua_so = []
        for a in sorted(tap_dep):
            v = A[a]
            dd_ = np.asarray(cu_ly_nm(p[0], p[1], v[:, 1], v[:, 2]))
            msk = (dd_ <= R_CUA_RA_NM) & (v[:, 3] > NGUONG_BAY_FT)
            if not msk.any():
                continue
            w = v[msk]
            cua_so.append(["VVTS" if a in la_tsn_set else "VVLT", a,
                           round(float(w[0, 0]), 1), round(float(w[-1, 0]), 1),
                           round(float(w[:, 3].min()), 0),
                           round(float(w[:, 3].max()), 0),
                           round(float(dd_[msk].min()), 2)])
        gan, chat, n_m = None, [], 0
        for jt in range(len(T)):
            alt = ALT[:, jt]
            fly = np.isfinite(alt) & (alt > NGUONG_BAY_FT) & la_dep
            if not fly.any():
                continue
            dz0 = np.asarray(cu_ly_nm(p[0], p[1], LAT[:, jt], LON[:, jt]))
            trong = fly & (dz0 <= R_CUA_RA_NM)
            ia = np.where(trong & la_tsn)[0]
            ib = np.where(trong & ~la_tsn)[0]
            if not len(ia) or not len(ib):
                continue
            n_m += 1
            d = np.asarray(cu_ly_nm(LAT[ia, jt][:, None], LON[ia, jt][:, None],
                                    LAT[ib, jt][None, :], LON[ib, jt][None, :]))
            dv = np.abs(alt[ia][:, None] - alt[ib][None, :])
            i, j = np.unravel_index(int(np.argmin(d)), d.shape)
            if gan is None or d[i, j] < gan[0]:
                gan = (float(d[i, j]), ac[ia[i]], ac[ib[j]], float(T[jt]),
                       float(dv[i, j]), float(alt[ia[i]]), float(alt[ib[j]]))
            for i2, j2 in zip(*np.where(d < ZONER_NM)):
                chat.append([round(float(T[jt]), 2), ac[ia[i2]], ac[ib[j2]],
                             round(float(d[i2, j2]), 3), round(float(dv[i2, j2]), 1)])
        ld4[ten] = dict(
            so_mau=n_m, cua_so_tung_chuyen=cua_so,
            so_chuyen_tsn=sum(1 for x in cua_so if x[0] == "VVTS"),
            so_chuyen_lt=sum(1 for x in cua_so if x[0] == "VVLT"),
            gan_nhat=(None if gan is None else
                      dict(ngang_nm=round(gan[0], 3), tsn=gan[1], lt=gan[2],
                           t_s=round(gan[3], 2), chenh_cao_ft=round(gan[4], 1),
                           alt_tsn_ft=round(gan[5], 0), alt_lt_ft=round(gan[6], 0))),
            so_cap_ngang_duoi_3nm=len(chat),
            chenh_cao_min_khi_ngang_duoi_3nm=(round(min(c[4] for c in chat), 1)
                                              if chat else None),
            chi_tiet=chat[:10])
        for c in chat:
            if c[4] < CHENH_CAO_LD4_FT:
                vp26.append([ten] + c)
    kq("26. LD4 — cửa ra dùng chung XOBAV và SARIP (DEP TSN × DEP LT)", not vp26,
       f"trong bán kính {R_CUA_RA_NM:.0f} NM quanh XOBAV/SARIP, mọi cặp (DEP TSN, "
       f"DEP LT) đang bay phải cách ngang ≥ {ZONER_NM:.0f} NM HOẶC chênh cao ≥ "
       f"{CHENH_CAO_LD4_FT:.0f} ft (Bảng 43)",
       "; ".join(
           f"{k}: {v['so_chuyen_tsn']} chuyến TSN + {v['so_chuyen_lt']} chuyến LT đi "
           f"qua vùng, {v['so_mau']} mẫu có cả hai sân; "
           + ("hai luồng KHÔNG trùng thời gian nên không có cặp nào"
              if v["gan_nhat"] is None else
              f"gần nhất {v['gan_nhat']['tsn']}×{v['gan_nhat']['lt']} "
              f"{v['gan_nhat']['ngang_nm']:.2f} NM ngang / "
              f"{v['gan_nhat']['chenh_cao_ft']:.0f} ft đứng tại "
              f"t={v['gan_nhat']['t_s']:.0f} s")
           + f"; {v['so_cap_ngang_duoi_3nm']} lượt cặp ngang < 3 NM"
           for k, v in ld4.items())
       + (f"; VI PHẠM {vp26[:4]}" if vp26 else ""))

    # ------------------- [27] DK3 — tau DEN cat qua 25L khi duong CHC con TRONG
    # Sau khi chia, 7/19 chuyen di KHONG con chuyen den cung khe nen quy tac cu
    # (chi soat voi DUNG MOT chuyen di) khong con du. Day la phep do kiem chung
    # cho quy tac moi: soat voi MOI chuyen di.
    chiem: dict[str, list] = {}
    L_chc = 0.0
    for a in arr_tsn + dep_tsn:
        msk, L_chc = tren_chc(A[a], THR["25L"], DER["25L"], BRG["25L"])
        if not msk.any():
            continue
        w = A[a][msk]
        # gom thanh cac doan lien tuc (cach nhau > 5 mau thi tach doan)
        ts_ = w[:, 0]
        doan, dau = [], 0
        for i in range(1, len(ts_)):
            if ts_[i] - ts_[i - 1] > 5.0 * DT_MAU:
                doan.append((float(ts_[dau]), float(ts_[i - 1])))
                dau = i
        doan.append((float(ts_[dau]), float(ts_[-1])))
        chiem[a] = doan
    # Soat MOI CAP tau TSN (den x di, den x den, di x di) — khong chi den x di:
    # hai tau DEN cat qua cung mot diem nen chong thoi gian cung la va cham.
    cham_nhau, khoang = [], []
    ten_tsn = sorted(set(arr_tsn + dep_tsn) & set(chiem))
    for i, a in enumerate(ten_tsn):
        for b in ten_tsn[i + 1:]:
            for (t1, t2) in chiem[a]:
                for (u1, u2) in chiem[b]:
                    if t1 <= u2 and u1 <= t2:
                        cham_nhau.append([a, b, round(t1, 1), round(t2, 1),
                                          round(u1, 1), round(u2, 1),
                                          round(min(t2, u2) - max(t1, u1), 1)])
                    else:
                        khoang.append([round(max(u1 - t2, t1 - u2), 1), a, b])
    khoang.sort()
    chiem_lien_tiep = sorted(
        ((t1, t2, a) for a in ten_tsn for (t1, t2) in chiem[a]))
    kq("27. Đường CHC 25L — không bao giờ có hai tàu bay cùng chiếm", not cham_nhau,
       f"0 cặp tàu bay của VVTS cùng chiếm đường CHC 25L tại cùng một thời điểm "
       f"(xét MỌI cặp: đến×đi, đến×đến, đi×đi). 'Chiếm 25L' = lệch tim ≤ "
       f"{NUA_RONG_CHC_M:.0f} m VÀ dọc trục trong phạm vi đường CHC ({L_chc:.0f} m, "
       f"biên ±100 m) VÀ cao độ ≤ {NGUONG_BAY_FT:.0f} ft. Tàu ĐI đứng chờ tại vị trí "
       f"dừng chờ trên mặt đường VẪN tính là đang chiếm.",
       f"{len([a for a in arr_tsn if a in chiem])}/{len(arr_tsn)} chuyến đến có đoạn "
       f"cắt qua 25L, {len([a for a in dep_tsn if a in chiem])}/{len(dep_tsn)} chuyến "
       f"đi chiếm 25L; {len(chiem_lien_tiep)} đoạn chiếm, thời lượng "
       f"{min(t2 - t1 for t1, t2, _ in chiem_lien_tiep):.0f}–"
       f"{max(t2 - t1 for t1, t2, _ in chiem_lien_tiep):.0f} s; "
       f"{len(cham_nhau)} cặp chồng thời gian"
       + (f"; CHỒNG {cham_nhau[:4]}" if cham_nhau else
          f"; khoảng trống nhỏ nhất giữa hai đoạn chiếm của hai tàu khác nhau = "
          f"{khoang[0][0]:.1f} s ({khoang[0][1]} × {khoang[0][2]})"))

    # ---------------------------------------------------------------- [28]
    nhay = []
    for a, v in A.items():
        if len(v) < 2:
            continue
        dt = v[1:, 0] - v[:-1, 0]
        d = np.asarray(cu_ly_nm(v[:-1, 1], v[:-1, 2], v[1:, 1], v[1:, 2]))
        ok = (dt > 0) & (dt <= DT_MAU * 1.5)
        d = np.where(ok, d, 0.0)
        i = int(np.argmax(d))
        nhay.append((float(d[i]), a, float(v[i + 1, 0]), float(v[i + 1, 3])))
    nhay.sort(reverse=True)
    vp28 = [x for x in nhay if x[0] > NHAY_TOI_DA_NM]
    kq("28. Không trôi dạt bất thường giữa hai mẫu liên tiếp", not vp28,
       f"dịch chuyển giữa hai mẫu ≤ {NHAY_TOI_DA_NM:.0f} NM với mọi tàu (đo từ DỊCH "
       f"CHUYỂN, KHÔNG dùng tốc độ tức thời của engine — mục 4.4)",
       f"lớn nhất {nhay[0][0]:.3f} NM ({nhay[0][1]} t={nhay[0][2]:.1f} s, "
       f"alt {nhay[0][3]:.0f} ft) ≈ {nhay[0][0] * 3600 / DT_MAU:.0f} kt tương đương; "
       f"{len(vp28)} tàu vượt ngưỡng"
       + (f": {[(x[1], round(x[0], 2)) for x in vp28[:5]]}" if vp28 else ""))

    # ------------------------------------------------- [32] NOI BAY -> LAN
    # Tau dang BAY duoc tha lo trinh (DELRTE) roi lap tuc bi MOVE dat vao vi tri
    # mat dat. Neu vi tri MOVE dau tien KHONG trung voi vi tri tau dang co luc
    # do thi tau bay BIEN MAT o cho nay va HIEN RA o cho kia -- do duoc 523-579 m
    # o 65-75 ft cho ca 14 chuyen den TSN tren ban 27/12/2026, vi bo sinh do thoi
    # diem qua NGUONG nhung lai dat MOVE tai TS25RTD cach nguong 400 m.
    # Bo kiem 28 muc truoc do khong co phep kiem nao bat duoc dieu nay: muc 28
    # chi soat "troi dat giua HAI MAU LIEN TIEP cua chinh vet", ma buoc nhay do
    # MOVE gay ra thi KHONG nam trong vet (engine ghi vi tri sau khi da nhay).
    nhay32 = []
    for a in arr_tsn + arr_lt:
        ds = S["delrte"].get(a) or []
        if not ds or a not in A:
            continue
        t_dr = min(ds)
        mv = [m for m in S["move"].get(a, []) if m["t"] >= t_dr]
        if not mv:
            continue
        p = vi_tri_tai(A[a], t_dr)
        if p is None:
            continue
        m0 = min(mv, key=lambda m: m["t"])
        nhay32.append((float(cu_ly_m(p[0], p[1], m0["lat"], m0["lon"])), a,
                       round(t_dr, 2), round(p[2], 1)))
    nhay32.sort(reverse=True)
    vp32 = [x for x in nhay32 if x[0] > NHAY_BAY_LAN_M]
    kq("32. Không nhảy vị trí khi chuyển từ bay sang lăn", not vp32,
       f"khoảng cách giữa vị trí tàu bay lúc DELRTE và đích của lệnh MOVE đầu tiên "
       f"≤ {NHAY_BAY_LAN_M:.0f} m với mọi chuyến đến (mốc đo phải là điểm CHẠM BÁNH "
       f"TS25RTD — chính là gốc của chuỗi MOVE — chứ không phải NGƯỠNG)",
       (f"lớn nhất {nhay32[0][0]:.1f} m ({nhay32[0][1]} t={nhay32[0][2]:.1f} s, "
        f"alt {nhay32[0][3]:.0f} ft); {len(vp32)}/{len(nhay32)} chuyến vượt ngưỡng"
        if nhay32 else "không đo được chuyến nào")
       + (f": {[(x[1], round(x[0])) for x in vp32[:6]]}" if vp32 else ""))

    do.update(
        nhay_bay_sang_lan_m=[[x[1], round(x[0], 1), x[2], x[3]] for x in nhay32],
        t_qua_fix_s={a: (round(t_fix[a], 2) if t_fix[a] is not None else None)
                     for a in t_fix},
        cu_ly_tam_fix_m={a: (round(d_fix[a] * 1852.0, 1)
                             if d_fix[a] is not None else None) for a in d_fix},
        cao_do_tai_fix_ft=ca21,
        gian_cach_thuc_tai_fix=gc17,
        gian_cach_nguong=ng18,
        phan_cach_hai_san=dict(
            tieu_chuan=f"{ZONER_NM:.0f} NM ngang VA {ZONEDH_FT:.0f} ft dung",
            so_luot_cap_mau=n_cap19, so_mau_thoi_gian=n_mau19,
            so_luot_vi_pham=len(vi_pham19), vi_pham_10=vi_pham19[:10],
            vi_pham_theo_cap={k: dict(so_mau=v[0], t_dau_s=v[1], t_cuoi_s=v[2],
                                      ngang_nho_nhat_nm=v[3], t_khi_do_s=v[4],
                                      chenh_cao_nho_nhat_ft=v[5])
                              for k, v in gop19.items()},
            cap_gan_nhat=(None if g19 is None else
                          dict(ngang_nm=round(g19[0], 3), tsn=g19[1], lt=g19[2],
                               t_s=round(g19[3], 2), chenh_cao_ft=round(g19[4], 1),
                               alt_tsn_ft=round(g19[5], 1), alt_lt_ft=round(g19[6], 1),
                               vi_tri_tsn=g19[7], vi_tri_lt=g19[8])),
            cap_gan_nhat_khi_chua_du_phan_cach_dung=(
                None if gd19 is None else
                dict(ngang_nm=round(gd19[0], 3), tsn=gd19[1], lt=gd19[2],
                     t_s=round(gd19[3], 2), chenh_cao_ft=round(gd19[4], 1),
                     alt_tsn_ft=round(gd19[5], 1), alt_lt_ft=round(gd19[6], 1),
                     vi_tri_tsn=gd19[7], vi_tri_lt=gd19[8]))),
        xung_dot_engine=dict(
            tong=len(conf), cung_san=len(cung), khac_san=len(khac),
            dinh_dong_thoi=n_dinh,
            khac_san_chi_tiet=sorted(khac.items(), key=lambda x: -x[1][1])[:20],
            los_tong=len(los_all), los_cung_san=len(los_cung),
            los_khac_san=los_khac[:30]),
        cong_310_2=bang22,
        cham_banh={"alt_le_1ft": cham, "dung_han": dung,
                   "so_cham": n_cham, "so_dung": n_dung},
        ntraf=dict(chuoi_300s=chuoi300, so_buoc_giam=so_giam, so_dinh=dinh,
                   lon_nhat=int(nn.max()), cuoi=int(nn[-1])),
        diem_dung_chung_BIXEX_ANHOA=dc25,
        ld4_cua_ra_dung_chung=ld4,
        dk3_chiem_chc_25L=dict(dai_chc_m=round(L_chc, 1), doan_chiem=chiem,
                               cap_chong_thoi_gian=cham_nhau),
        troi_dat_nm=[[x[1], round(x[0], 3), round(x[2], 1), round(x[3], 0)]
                     for x in nhay[:10]],
        lech_luoi_thoi_gian_s=round(lech_t, 4),
        simt_cuoi_s=ST["simt_cuoi"], ngoai_le_engine=ST.get("loi"),
        performance_model=ST["perf"])
    return do


# ============================================================ MAIN
def main() -> None:
    tinh_only = "--static" in sys.argv
    print(f"=== KIEM CHUNG DOC LAP {TEN} "
          f"({'chỉ kiểm tĩnh' if tinh_only else 'đầy đủ, có mô phỏng'}) ===\n")
    S = doc_scn(SCN)
    R = json.load(open(RULES, encoding="utf-8"))
    cfg = doc_settings()
    print(f"settings.cfg: performance_model={cfg.get('performance_model')!r}, "
          f"scenario_path={cfg.get('scenario_path')!r}, simdt={cfg.get('simdt')}\n")
    if cfg.get("performance_model") != "bada":
        print("CẢNH BÁO: performance_model không phải 'bada' — kết quả sẽ lệch so "
              "với mọi máy khác (mục 1.3 của hướng dẫn).")

    G = kiem_tinh(S, R)
    do_dong: dict = {}
    if not tinh_only:
        if "--reuse" not in sys.argv or not os.path.exists(TRACK):
            print(f"\nChạy mô phỏng độc lập tới {T_END:.0f} s "
                  f"(IC {SCN_IC}, lấy mẫu {DT_MAU} s)...")
            chay_sim()
        ST = json.load(open(TRACK, encoding="utf-8"))
        A = {a: np.asarray(v, dtype=float) for a, v in ST["mau"].items()}
        print(f"Vết: {len(A)} ACID, {sum(len(v) for v in A.values())} mẫu, dừng tại "
              f"t={ST['simt_cuoi']:.1f} s\n")
        do_dong = kiem_dong(S, ST, A, G)

    hong = [t for t, d, _tc, _tr in KQ if not d]
    print(f"\n==== TỔNG KẾT: {len(KQ)} mục, {len(KQ) - len(hong)} ĐẠT, "
          f"{len(hong)} KHÔNG ĐẠT ====")
    for h in hong:
        print(f"   KHÔNG ĐẠT: {h}")

    out = {
        "ten": TEN,
        "buoc": "5/7 - kiem chung doc lap",
        "che_do": "static" if tinh_only else "day_du",
        "bat_bien": {"tong_lan_chuyen": TONG_LAN_CHUYEN,
                     "con_tai_TSN": len(G["acid"]["tsn"]),
                     "chuyen_sang_LT": len(G["acid"]["lt"])},
        "tham_so": {
            "T_END_s": T_END, "dt_mau_s": DT_MAU, "gian_cach_s": GIAN_CACH_S,
            "zoner_nm": ZONER_NM, "zonedh_ft": ZONEDH_FT,
            "nguong_dang_bay_ft": NGUONG_BAY_FT,
            "ban_kinh_diem_dung_chung_nm": R_DIEM_CHUNG_NM,
            "cong_310_2": [list(c) for c in CONG],
            "cong_thuc_cu_ly": "Vincenty inverse WGS-84 (ham cu_ly_m, duy nhat "
                               "trong ca tep)",
            "settings_cfg": cfg,
        },
        "tong": len(KQ), "dat": len(KQ) - len(hong), "khong_dat": len(hong),
        "muc": [{"ten": t, "dat": d, "tieu_chi": tc, "tri_do_duoc": tr}
                for t, d, tc, tr in KQ],
        "kiem_tinh": G,
        "kiem_dong": do_dong,
        "doc_lap": {
            "khong_import": ["_gen_tsnlt_chia48.py", "_build_tsnlt_chia48_rules.py",
                             "_build_tsnlt_chia48_chains.py",
                             "_probe_tsnlt_chia48.py", "_build_tsnlt_chains.py",
                             "_tsn48_common.py", "_gen_vvlt_48chuyen_23R23L.py"],
            "nguon_doc": [os.path.basename(RULES), os.path.basename(KHAO_SAT),
                          f"Kich_ban_TSN-LT_NEW/{TEN}.scn",
                          "bluesky/resources/performance/BADA/SYNONYM.NEW",
                          "settings.cfg"],
            "tu_tinh_lai": [
                "phan nhanh TSN/LT bang HINH HOC (khong dung ten callsign)",
                "phan chia 48 chuyen bang cach TU AP quy tac muc 5.6.2 len du lieu "
                "nguyen thuy cua ho so khao sat",
                "bang chia tai Bang 31 / Bang 12 / Bang 40 bang phep chia phan du "
                "lon nhat TU VIET LAI",
                "khe thoi gian suy TU CHINH MOC DO DUOC tren vet mo phong",
            ],
            "ghi_chu": "Khong lay bat ky ket qua nao tu tsnlt_chia48_chains.json / "
                       ".plan.json / .probe.json.",
        },
    }
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"\nĐã ghi {OUT}")
    if hong:
        sys.exit(1)


if __name__ == "__main__":
    main()
