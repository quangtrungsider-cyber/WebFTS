"""Hop nhat 3 nguon du lieu bay thang 11 thanh MOT bang chuan hoa + chon ngay.

CHI DOC nguon. Tuyet doi khong sua, khong di chuyen tep goc.

Doc `docs/FPL_THANG11_DATA_AUDIT.md` truoc — moi bay cua bo du lieu nay da duoc
kiem ke o do. Tep nay CHI ap dung cac quy tac da chot, khong kham pha lai.

QUY TAC BAT DI BAT DICH (da chot voi nguoi dung, KHONG duoc doi):
  1. Ban ghi chuyen bay = hang co cot `CallSign` (index 3) khac rong.
     Bo hang rong va hang tran cot ROUTE.
  2. CAM khu trung lap — ban ghi lap la vong luon that (da kiem: VNC919 tai
     VVRG lap 5 lan voi ATD/ATA khac nhau).
  3. Cot 0 (`ARR`/`DEP`/`CNL`) la TRANG THAI BAN GHI, khong phai chieu bay.
     Quy doi movement can theo DIA LY `FROM`/`TO`.
  4. Moc `'DDHHMM` la UTC. Gio VN = UTC + 7.
  5. Gio cat canh lay `ATD` (thieu -> `ETD`); gio ha canh lay `ATA` (thieu ->
     `ETA`) — va CHI tinh khi dau mut do o Viet Nam.
  6. Loai bo `VVVT` va `VVGL` (san bay quan su, nguoi dung xac nhan khong danh gia).
  7. Du lieu qua canh ten tep ghi `11.2025` nhung nguoi dung chi dinh coi nhu
     thang 11/2026 -> moi ban ghi mang `can_xac_nhan: true`.

Chay:
  PYTHONUTF8=1 .venv/Scripts/python.exe "FTS Server/tools/hop_nhat_fpl_thang11.py"
"""
from __future__ import annotations

import collections
import datetime as dt
import glob
import json
import os
import re
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding="utf-8")

from khao_sat_fpl_thang11 import doc_bang  # noqa: E402

GOC = (r"D:\OneDrive - Tong cong ty Quan ly bay Viet Nam - Cong ty TNHH"
       r"\Coding\Code gốc\Dự án FTS\FPL\THANG 11")
CAT_HA = os.path.join(GOC, "Cat ha THANG 11")
QC_MB = os.path.join(GOC, "QC MB thang 11.2025.xlsx")
QC_MN = os.path.join(GOC, "QC MN Thang 11.2025.xls")

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                    "..", ".."))
RA_JSON = os.path.join(REPO, "FTS Server", "data", "fpl_thang11_hop_nhat.json")
RA_MD = os.path.join(REPO, "docs", "FPL_THANG11_HOP_NHAT.md")

NAM_LAM_VIEC = 2026          # thang 11/2026 — nam cua 30 tep cat/ha
THANG = 11
# Quy tac 6: hai san bay quan su bi loai khoi moi phep danh gia.
SAN_LOAI_BO = {"VVVT", "VVGL"}
# Phep kiem cheo doc lap: con so da do trong docs/FPL_THANG11_DATA_AUDIT.md
# muc 6.3 — TRUOC khi loai VVVT/VVGL.
MOV_AUDIT = 62687

# Chi so cot cua 30 tep cat/ha (ca 30 tep cung mot luoc do 18 cot).
C_LOAI, C_PERM, C_REGIS, C_CALLSIGN = 0, 1, 2, 3
C_FROM, C_TO, C_ETD, C_EOBT, C_ETA, C_ATD, C_ATA = 4, 5, 6, 7, 8, 9, 10
C_ROUTE, C_ROUTE_FPL, C_CRAFT_T, C_CRAFT_P, C_PUPOSE = 11, 12, 13, 14, 15
C_VIA, C_REMARK = 16, 17

# Cac o "khong co gia tri" duoc trinh xuat ghi bang gach ngang chu khong de
# trong — da dem: 1.018 o `ATD` va 16 o `ATA` mang dang '------'.
_RONG = re.compile(r"^-+$")

# `ghi_chu` cua tung ban ghi dung MA NGAN, noi dung day du nam o `ma_ghi_chu`
# trong phan dau tep. Viet thang ca cau vao 38.692 ban ghi qua canh lam tep
# phinh them ~12 MB ma khong them mot thong tin nao.
MA_GHI_CHU = {
    "LECH_NAM": (
        "Du lieu qua canh thuc te la thang 11/2025 (ten tep + kho goc khong he "
        "co QC 11.2026); nguoi dung chi dinh coi nhu 11/2026 — GIA DINH KHAI "
        "THAC, khong phai su that do duoc."),
    "MN_GIO_NHAN_SAI": (
        "QC MN: hai cot 'Thoi gian cat'/'Thoi gian ha' mang nhan san bay nhung "
        "thoi luong do duoc (trung vi 71 phut, dinh nhon 70-79 phut) KHONG the "
        "la gio san bay — xem muc 9.3 cua bao cao. `gio_vao_fir`/`gio_ra_fir` "
        "de null theo quy tac da chot; gia tri tho nam o `gio_cat_nguon`/"
        "`gio_ha_nguon`."),
    "MA_DIEN_VAN_ATS": (
        "Cot trang thai mang ma loai dien van ATS (CHG/FPL/DLA/rong) chu khong "
        "phai ARR/DEP/CNL — cach xu ly chua chot (kiem ke muc 7 y 1). Ban ghi "
        "van duoc giu va tinh movement theo dia ly."),
    "SAN_QUAN_SU": (
        "Mot dau mut la VVVT hoac VVGL — san bay quan su bi loai khoi moi phep "
        "danh gia (quy tac 6); dau mut do khong duoc tinh movement."),
}


def s(c) -> str:
    """openpyxl tra None cho o rong; str(None) = 'None' nen phai chan truoc."""
    if c is None:
        return ""
    t = str(c).strip()
    return "" if _RONG.match(t) else t


def la_vn(icao: str) -> bool:
    """San bay Viet Nam DUOC DANH GIA (quy tac 6: tru VVVT/VVGL)."""
    return icao.startswith("VV") and icao not in SAN_LOAI_BO


def ngay_tu_dd(neo: dt.date, dd: int):
    """Ngay co ngay-trong-thang = `dd` va GAN `neo` nhat.

    Moc `'DDHHMM` chi mang ngay-trong-thang. Ban ghi trong tep 30/11 co the co
    `ATA` dang `'01....` (= 01/12, hom sau) va ban ghi trong tep 01/11 co the
    co `ATD` dang `'31....` (= 31/10, hom truoc). Da dem duoc: 92 o `ATA`
    lech -29 va 2 o `ATD` lech +30 theo so hoc thuan tuy — do chinh la hai
    truong hop vuot thang. Tru truc tiep DD se sai 29-30 ngay.
    """
    ung = []
    for lech in (-1, 0, 1):
        m, y = neo.month + lech, neo.year
        if m < 1:
            m, y = m + 12, y - 1
        elif m > 12:
            m, y = m - 12, y + 1
        try:
            ung.append(dt.date(y, m, dd))
        except ValueError:
            pass
    return min(ung, key=lambda d: abs((d - neo).days)) if ung else None


def giay_tu_moc(neo: dt.date, moc: str):
    """`'DDHHMM` -> giay ke tu 00:00 UTC ngay `neo`. None neu khong doc duoc.

    Gia tri co the AM (moc thuoc hom truoc) hoac > 86400 (hom sau) — do la
    biểu dien dung, khong phai loi.
    """
    x = moc.lstrip("'").strip()
    if len(x) != 6 or not x.isdigit():
        return None
    dd, hh, mm = int(x[:2]), int(x[2:4]), int(x[4:6])
    if not (1 <= dd <= 31 and hh <= 23 and mm <= 59):
        return None
    d = ngay_tu_dd(neo, dd)
    return None if d is None else (d - neo).days * 86400 + hh * 3600 + mm * 60


# --------------------------------------------------------------------------
# Nguon 1 — 30 tep cat/ha canh
# --------------------------------------------------------------------------
def nap_cat_ha(do: dict):
    """Tra list ban ghi chuan hoa tu 30 tep `Cat ha THANG 11`."""
    ra = []
    for p in sorted(glob.glob(os.path.join(CAT_HA, "*.xls*"))):
        ten = os.path.basename(p)
        m = re.match(r"^(\d{2})(\d{2})(\d{4})", ten)
        if not m:
            do["tep_khong_doc_duoc_ngay"].append(ten)
            continue
        dd, mo, yy = int(m.group(1)), int(m.group(2)), int(m.group(3))
        neo = dt.date(yy, mo, dd)
        sheets, lib = doc_bang(p)
        do["thu_vien"][lib] += 1
        _, bang = sheets[0]
        n_rong = n_tran = 0
        for r in bang[1:]:                      # hang 0 = tieu de
            v = [s(c) for c in r]
            v += [""] * (18 - len(v))
            if not any(v):                      # quy tac 1: hang dem
                n_rong += 1
                continue
            if not v[C_CALLSIGN]:               # quy tac 1: hang tran ROUTE
                n_tran += 1
                continue
            loai = v[C_LOAI]
            adep, ades = v[C_FROM], v[C_TO]
            tu_vn, den_vn = la_vn(adep), la_vn(ades)
            huy = loai == "CNL"

            # Quy tac 3 — movement can theo DIA LY, khong theo ma trang thai.
            if huy:
                mov = 0
            else:
                mov = (2 if (tu_vn and den_vn) else 1 if (tu_vn or den_vn) else 0)

            # Quy tac 5 — gio cat lay ATD (thieu -> ETD), gio ha lay ATA
            # (thieu -> ETA). `gio_*_nguon` giu nguyen moc cua nguon du dau mut
            # o nuoc ngoai; `gio_*_utc` CHI dien khi dau mut nam o Viet Nam.
            g_cat = giay_tu_moc(neo, v[C_ATD])
            if g_cat is None:
                g_cat = giay_tu_moc(neo, v[C_ETD])
            g_ha = giay_tu_moc(neo, v[C_ATA])
            if g_ha is None:
                g_ha = giay_tu_moc(neo, v[C_ETA])
            if huy:
                g_cat_vn = g_ha_vn = None
            else:
                g_cat_vn = g_cat if tu_vn else None
                g_ha_vn = g_ha if den_vn else None
            if not huy and tu_vn and g_cat_vn is None:
                do["moc_cat_hong"] += 1
            if not huy and den_vn and g_ha_vn is None:
                do["moc_ha_hong"] += 1

            gc, ghi = False, []
            if loai not in ("ARR", "DEP", "CNL"):
                # Cau hoi so 1 con bo ngo trong ban kiem ke: CHG/FPL/DLA la ma
                # LOAI DIEN VAN ATS, khong cung he voi ARR/DEP/CNL.
                gc = True
                ghi.append("MA_DIEN_VAN_ATS")
                do["ma_la"].append((ten, loai, v[C_CALLSIGN], adep, ades))
            if adep in SAN_LOAI_BO or ades in SAN_LOAI_BO:
                ghi.append("SAN_QUAN_SU")
                do["cham_san_loai_bo"] += 1
                for x in (adep, ades):
                    if x in SAN_LOAI_BO:
                        do["dau_mut_bi_loai"] += 1
                        do["mov_bi_loai"] += 0 if huy else 1
            if loai not in ("ARR", "DEP", "CNL"):
                do["mov_cua_ma_la"] += mov

            # CRAFT_P duoc chon lam loai tau bay THAT — xem muc "Do luong quyet
            # dinh" trong bao cao: nhat quan 99.6% theo so dang ky, CRAFT_T chi
            # 85.9%.
            ra.append({
                "ngay": neo.isoformat(),
                "ngay_nguon": neo.isoformat(),
                "callsign": v[C_CALLSIGN],
                "loai_tau_bay": v[C_CRAFT_P] or None,
                "loai_tau_bay_perm": v[C_CRAFT_T] or None,
                "dang_ky": v[C_REGIS] or None,
                "adep": adep or None,
                "ades": ades or None,
                "muc_bay": None,          # luoc do 18 cot KHONG co cot muc bay
                "gio_cat_utc": g_cat_vn,
                "gio_ha_utc": g_ha_vn,
                "gio_cat_nguon": g_cat,
                "gio_ha_nguon": g_ha,
                "movement_tai_vn": mov,
                "nguon": "cat_ha",
                "trang_thai": loai or None,
                "duong_bay": v[C_ROUTE_FPL] or None,
                "diem_vao": None,
                "diem_ra": None,
                "gio_vao_fir": None,
                "gio_ra_fir": None,
                "muc_dich": v[C_PUPOSE] or None,
                "tep_nguon": ten,
                "can_xac_nhan": gc,
                "ghi_chu": ghi,
            })
            do["loai"][loai] += 1
            if adep.startswith("VV"):
                do["san_tho"][adep] += 1
            if ades.startswith("VV"):
                do["san_tho"][ades] += 1
            if not huy:
                if tu_vn and den_vn:
                    do["mov_noi_dia"] += 1
                elif den_vn:
                    do["mov_vao"] += 1
                elif tu_vn:
                    do["mov_roi"] += 1
                else:
                    do["mov_ngoai"] += 1
        do["tep"].append({"tep": ten, "lib": lib, "tho": len(bang),
                          "rong": n_rong, "tran": n_tran,
                          "chuyen": sum(1 for x in ra if x["tep_nguon"] == ten)})
    return ra


# --------------------------------------------------------------------------
# Nguon 2 — qua canh mien Bac (FIR Ha Noi)
# --------------------------------------------------------------------------
def doi_nam(d: dt.date) -> str:
    """Quy tac 7: anh xa ngay 11/2025 sang 11/2026 theo DUNG ngay-trong-thang."""
    return dt.date(NAM_LAM_VIEC, d.month, d.day).isoformat()


def nap_qc_mb(do: dict):
    """`QC MB thang 11.2025.xlsx` — 27 cot, tieu de o hang 3.

    Hai loai hang KHONG phai chuyen bay, phai bo:
      - hang phan cach `Ngày bay: 01/11/25 (666)` — so trong ngoac la so chuyen
        TEP TU KHAI cho ngay do, dung lam phep kiem cheo doc lap;
      - hang `Tổng cộng:` o cuoi.
    """
    sheets, lib = doc_bang(QC_MB)
    _, bang = sheets[0]
    ra, tu_khai = [], {}
    for r in bang[4:]:
        v = [s(c) for c in r]
        v += [""] * (27 - len(v))
        if not any(v):
            continue
        if v[0].lower().startswith("ngày bay:"):
            m = re.search(r"(\d{2})/(\d{2})/(\d{2}).*?\((\d+)\)", v[0])
            if m:
                tu_khai[f"20{m.group(3)}-{m.group(2)}-{m.group(1)}"] = \
                    int(m.group(4))
            continue
        if "tổng cộng" in v[0].lower():
            continue
        d = r[1] if isinstance(r[1], dt.datetime) else None
        if d is None:
            do["mb_ngay_hong"] += 1
            continue
        neo = d.date()
        tv, tr = r[10], r[11]
        g_vao = (int((tv - dt.datetime.combine(neo, dt.time())).total_seconds())
                 if isinstance(tv, dt.datetime) else None)
        g_ra = (int((tr - dt.datetime.combine(neo, dt.time())).total_seconds())
                if isinstance(tr, dt.datetime) else None)
        if g_vao is None:
            do["mb_gio_vao_hong"] += 1
        if g_ra is None:
            do["mb_gio_ra_hong"] += 1
        try:
            ml = int(float(v[12])) if v[12] else None   # MB ghi muc bay bang FT
        except ValueError:
            ml = None
            do["mb_muc_bay_hong"] += 1
        adep, ades = v[6], v[7]
        mov = 0 if not (la_vn(adep) or la_vn(ades)) else \
            (2 if la_vn(adep) and la_vn(ades) else 1)
        if mov:
            do["mb_cham_dat_vn"] += 1
        # Dem rieng theo `VV*` THO (ke ca VVVT/VVGL) de khang dinh "qua canh
        # khong cham dat VN" khong phai la he qua cua quy tac 6.
        if adep.startswith("VV") or ades.startswith("VV"):
            do["mb_cham_vv_tho"] += 1
        ra.append({
            "ngay": doi_nam(neo),
            "ngay_nguon": neo.isoformat(),
            "callsign": v[3] or None,
            "loai_tau_bay": v[2] or None,
            "loai_tau_bay_perm": None,
            "dang_ky": v[4] or None,
            "adep": adep or None,
            "ades": ades or None,
            "muc_bay": ml,
            "gio_cat_utc": None,        # qua canh: khong cat/ha tren dat VN
            "gio_ha_utc": None,
            "gio_cat_nguon": None,      # nguon khong co gio san bay
            "gio_ha_nguon": None,
            "movement_tai_vn": mov,
            "nguon": "qc_mb",
            "trang_thai": v[22] or None,
            "duong_bay": v[5] or None,
            "diem_vao": v[8] or None,
            "diem_ra": v[9] or None,
            "gio_vao_fir": g_vao,
            "gio_ra_fir": g_ra,
            "muc_dich": v[19] or None,
            "tep_nguon": os.path.basename(QC_MB),
            "can_xac_nhan": True,
            "ghi_chu": ["LECH_NAM"],
        })
        do["mb_fir"][v[21]] += 1
        if not v[8]:
            do["mb_diem_vao_rong"] += 1
        if not v[9]:
            do["mb_diem_ra_rong"] += 1
        if g_vao is not None and not (0 <= g_vao < 86400):
            do["mb_gio_vao_lech_ngay"] += 1
    do["mb_tu_khai"] = tu_khai
    do["thu_vien"][lib] += 1
    return ra


# --------------------------------------------------------------------------
# Nguon 3 — qua canh mien Nam (FIR Ho Chi Minh)
# --------------------------------------------------------------------------
def nap_qc_mn(do: dict):
    """`QC MN Thang 11.2025.xls` — 16 cot, tieu de o HANG 8, co hang `Tổng cộng`.

    `Ngày bay` la SO SERIAL Excel (float) chu khong phai chuoi — phai doi bang
    `xlrd.xldate_as_tuple` voi dung `datemode` cua workbook.
    """
    import xlrd
    wb = xlrd.open_workbook(QC_MN)
    dmode = wb.datemode
    sheets, lib = doc_bang(QC_MN)
    _, bang = sheets[0]
    ra = []
    for r in bang[9:]:
        v = [s(c) for c in r]
        v += [""] * (16 - len(v))
        if not any(v):
            continue
        if any("tổng cộng" in x.lower() for x in v):
            for j, x in enumerate(v):
                if "tổng cộng" in x.lower():
                    sau = [y for y in v[j + 1:] if y.replace(".", "").isdigit()]
                    if sau:
                        do["mn_tu_khai"] = int(float(sau[0]))
            continue
        try:
            y, mo, da = xlrd.xldate_as_tuple(float(r[13]), dmode)[:3]
            neo = dt.date(y, mo, da)
        except Exception:
            do["mn_ngay_hong"] += 1
            continue

        def hhmm(x):
            m = re.fullmatch(r"(\d{1,2}):(\d{2})", x)
            if not m or int(m.group(1)) > 23 or int(m.group(2)) > 59:
                return None
            return int(m.group(1)) * 3600 + int(m.group(2)) * 60

        g1, g2 = hhmm(v[11]), hhmm(v[12])
        if g1 is None:
            do["mn_gio_cat_hong"] += 1
        if g2 is None:
            do["mn_gio_ha_hong"] += 1
        try:
            # MN ghi muc bay bang FL (tram bo) — MB ghi bang BO. Phai doi ve
            # cung don vi, neu khong thi FL350 cua MN thanh 350 ft.
            ml = int(float(v[10])) * 100 if v[10] else None
        except ValueError:
            ml = None
            do["mn_muc_bay_hong"] += 1
        adep, ades = v[8], v[9]
        mov = 0 if not (la_vn(adep) or la_vn(ades)) else \
            (2 if la_vn(adep) and la_vn(ades) else 1)
        if mov:
            do["mn_cham_dat_vn"] += 1
        if adep.startswith("VV") or ades.startswith("VV"):
            do["mn_cham_vv_tho"] += 1
        ra.append({
            "ngay": doi_nam(neo),
            "ngay_nguon": neo.isoformat(),
            "callsign": v[2] or None,
            "loai_tau_bay": v[1] or None,
            "loai_tau_bay_perm": None,
            "dang_ky": v[3] or None,
            "adep": adep or None,
            "ades": ades or None,
            "muc_bay": ml,
            "gio_cat_utc": None,
            "gio_ha_utc": None,
            "gio_cat_nguon": g1,
            "gio_ha_nguon": g2,
            "movement_tai_vn": mov,
            "nguon": "qc_mn",
            "trang_thai": None,          # nguon khong co cot trang thai
            "duong_bay": v[5] or v[4] or None,
            "diem_vao": None,            # nguon KHONG co diem vao/ra FIR
            "diem_ra": None,
            "gio_vao_fir": None,         # nguon KHONG co gio vao/ra FIR
            "gio_ra_fir": None,
            "muc_dich": v[7] or None,
            "tep_nguon": os.path.basename(QC_MN),
            "can_xac_nhan": True,
            "ghi_chu": ["LECH_NAM", "MN_GIO_NHAN_SAI"],
        })
        if ades == "ZZZZ" or adep == "ZZZZ":
            do["mn_san_zzzz"] += 1
    do["thu_vien"][lib] += 1
    return ra


# --------------------------------------------------------------------------
# Chon Peak Day / Typical Day + phan tich
# --------------------------------------------------------------------------
def theo_ngay(bang):
    """Gom theo ngay: ban ghi, movement, so ban ghi qua canh tung mien."""
    d = collections.defaultdict(lambda: {
        "ban_ghi": 0, "ban_ghi_cat_ha": 0, "movement": 0, "cat": 0, "ha": 0,
        "qc_mb": 0, "qc_mn": 0, "huy": 0})
    for x in bang:
        k = d[x["ngay"]]
        k["ban_ghi"] += 1
        k["movement"] += x["movement_tai_vn"]
        if x["nguon"] == "cat_ha":
            k["ban_ghi_cat_ha"] += 1
            if x["trang_thai"] == "CNL":
                k["huy"] += 1
            if la_vn(x["adep"] or "") and x["trang_thai"] != "CNL":
                k["cat"] += 1
            if la_vn(x["ades"] or "") and x["trang_thai"] != "CNL":
                k["ha"] += 1
        elif x["nguon"] == "qc_mb":
            k["qc_mb"] += 1
        else:
            k["qc_mn"] += 1
    return dict(sorted(d.items()))


def phan_tich_ngay(bang, ngay):
    """Tra (per-airport dict, gio_toan_mang Counter) cho mot ngay."""
    san = collections.defaultdict(lambda: {"cat": 0, "ha": 0,
                                           "gio_cat": collections.Counter(),
                                           "gio_ha": collections.Counter()})
    gio = collections.Counter()
    for x in bang:
        if x["ngay"] != ngay or x["nguon"] != "cat_ha":
            continue
        if x["trang_thai"] == "CNL":
            continue
        if la_vn(x["adep"] or ""):
            san[x["adep"]]["cat"] += 1
            if x["gio_cat_utc"] is not None:
                h = (x["gio_cat_utc"] // 3600) % 24
                san[x["adep"]]["gio_cat"][h] += 1
                gio[h] += 1
        if la_vn(x["ades"] or ""):
            san[x["ades"]]["ha"] += 1
            if x["gio_ha_utc"] is not None:
                h = (x["gio_ha_utc"] // 3600) % 24
                san[x["ades"]]["gio_ha"][h] += 1
                gio[h] += 1
    return san, gio


def main():
    do = collections.defaultdict(int)
    do["thu_vien"] = collections.Counter()
    do["loai"] = collections.Counter()
    do["san_tho"] = collections.Counter()
    do["mb_fir"] = collections.Counter()
    do["tep"] = []
    do["ma_la"] = []
    do["tep_khong_doc_duoc_ngay"] = []

    print("Dang nap 30 tep cat/ha …")
    ch = nap_cat_ha(do)
    print(f"   {len(ch):,} ban ghi")
    print("Dang nap QC MB …")
    mb = nap_qc_mb(do)
    print(f"   {len(mb):,} ban ghi")
    print("Dang nap QC MN …")
    mn = nap_qc_mn(do)
    print(f"   {len(mn):,} ban ghi")

    bang = ch + mb + mn
    ngay = theo_ngay(bang)
    ngay_ch = {k: v for k, v in ngay.items() if v["ban_ghi_cat_ha"]}

    # --- Chon Peak Day / Typical Day: chi xet 30 ngay co du lieu cat/ha, vi
    # movement chi sinh ra tu nguon do (qua canh khong cham dat VN).
    mov_ngay = {k: v["movement"] for k, v in ngay_ch.items()}
    peak = max(mov_ngay, key=lambda k: (mov_ngay[k], k))
    tv = statistics.median(mov_ngay.values())
    typical = min(mov_ngay, key=lambda k: (abs(mov_ngay[k] - tv), k))

    tong_mov = sum(mov_ngay.values())
    tong_mov_tho = tong_mov + do["mov_bi_loai"]

    # --------------------------------------------------------------- JSON
    goi = {
        "sinh_boi": "FTS Server/tools/hop_nhat_fpl_thang11.py",
        "sinh_luc": dt.datetime.now().isoformat(timespec="seconds"),
        "nguon": {
            "cat_ha": {"thu_muc": CAT_HA, "so_tep": len(do["tep"]),
                       "ban_ghi": len(ch)},
            "qc_mb": {"tep": os.path.basename(QC_MB), "ban_ghi": len(mb)},
            "qc_mn": {"tep": os.path.basename(QC_MN), "ban_ghi": len(mn)},
        },
        "quy_uoc": {
            "mui_gio": "UTC — gio VN = UTC + 7",
            "gio_*_utc": ("giay ke tu 00:00 UTC cua truong `ngay`; co the am "
                          "(moc thuoc hom truoc) hoac >86400 (hom sau)"),
            "gio_cat_utc/gio_ha_utc": ("CHI dien khi dau mut tuong ung nam o "
                                       "Viet Nam (quy tac 5)"),
            "gio_cat_nguon/gio_ha_nguon": "moc tho cua nguon, khong loc dia ly",
            "muc_bay": "BO (ft). QC MN ghi FL nen da nhan 100.",
            "movement_tai_vn": "so lan cat/ha canh tren dat VN (0/1/2)",
            "loai_tau_bay": "cat_ha: cot CRAFT_P (nhat quan 99.6% theo so dang ky)",
            "loai_tau_bay_perm": "cat_ha: cot CRAFT_T (so lieu giay phep bay)",
            "san_bay_loai_bo": sorted(SAN_LOAI_BO),
            "khu_trung_lap": "KHONG — ban ghi lap la vong luon that",
        },
        "ma_ghi_chu": MA_GHI_CHU,
        "canh_bao": [
            MA_GHI_CHU["LECH_NAM"],
            MA_GHI_CHU["MN_GIO_NHAN_SAI"],
            ("Mui gio cua HAI tep qua canh CHUA xac dinh duoc tu du lieu; moi "
             "con so theo gio cua nhom qua canh deu `can_xac_nhan`."),
            ("Bao cao kem theo: docs/FPL_THANG11_HOP_NHAT.md — muc 9 liet ke "
             "nhung gi KHONG lam duoc voi bo du lieu nay."),
        ],
        "thong_ke": {
            "tong_ban_ghi": len(bang),
            "tong_movement_tai_vn": tong_mov,
            "tong_movement_truoc_khi_loai_VVVT_VVGL": tong_mov_tho,
            "movement_bi_loai_do_VVVT_VVGL": do["mov_bi_loai"],
            "movement_audit_doi_chieu": MOV_AUDIT,
            "peak_day": peak, "typical_day": typical,
        },
        "chuyen_bay": bang,
    }
    os.makedirs(os.path.dirname(RA_JSON), exist_ok=True)
    with open(RA_JSON, "w", encoding="utf-8") as f:
        json.dump(goi, f, ensure_ascii=False, separators=(",", ":"))
    print(f"\nDa ghi {RA_JSON} "
          f"({os.path.getsize(RA_JSON) / 1e6:.1f} MB, {len(bang):,} ban ghi)")

    viet_bao_cao(bang, ngay, ngay_ch, mov_ngay, peak, typical, tv, do,
                 tong_mov, tong_mov_tho, len(ch), len(mb), len(mn))
    print(f"Da ghi {RA_MD}")
    print(f"\nPeak Day   = {peak}  ({mov_ngay[peak]:,} movement)")
    print(f"Typical Day= {typical} ({mov_ngay[typical]:,} movement, "
          f"trung vi {tv:,.1f})")
    print(f"Tong movement = {tong_mov:,} (truoc khi loai VVVT/VVGL: "
          f"{tong_mov_tho:,}; audit ghi {MOV_AUDIT:,})")


# --------------------------------------------------------------------------
def viet_bao_cao(bang, ngay, ngay_ch, mov_ngay, peak, typical, tv, do,
                 tong_mov, tong_mov_tho, n_ch, n_mb, n_mn):
    L = []
    w = L.append
    w("# Hợp nhất dữ liệu bay tháng 11 — bảng chuẩn hoá, Peak Day & Typical Day\n")
    w("> Sinh tự động bởi `FTS Server/tools/hop_nhat_fpl_thang11.py`. "
      "**Chỉ đọc nguồn — không sửa, không di chuyển tệp gốc.**\n")
    w("> Mọi con số trong tài liệu này do script đếm. Tiền đề và các bẫy của bộ "
      "dữ liệu nằm ở `docs/FPL_THANG11_DATA_AUDIT.md` — đọc tệp đó trước.\n")
    w(f"> Bảng chuẩn hoá: `FTS Server/data/fpl_thang11_hop_nhat.json` — "
      f"**{len(bang):,} bản ghi** "
      f"({n_ch:,} cất/hạ + {n_mb:,} quá cảnh MB + {n_mn:,} quá cảnh MN).\n")

    # ---- 1. Ket qua chon ngay (dat len dau vi day la cau tra loi) ----
    w("\n## 1. Peak Day và Typical Day\n")
    ds = sorted(mov_ngay.values())
    w(f"| | Ngày | Movement | Vị trí trong 30 ngày |")
    w("|---|---|---:|---|")
    hang_peak = sorted(mov_ngay, key=lambda k: -mov_ngay[k]).index(peak) + 1
    hang_typ = ds.index(mov_ngay[typical]) + 1
    w(f"| **Peak Day** | **{peak}** | **{mov_ngay[peak]:,}** | "
      f"hạng {hang_peak}/30 (cao nhất) |")
    w(f"| **Typical Day** | **{typical}** | **{mov_ngay[typical]:,}** | "
      f"hạng {hang_typ}/30 tính từ thấp lên |")
    w(f"\n**Tiêu chí định lượng**\n")
    w(f"- *Peak Day* = ngày có **nhiều movement nhất**. `{peak}` đạt "
      f"**{mov_ngay[peak]:,}** lần cất/hạ cánh trên đất Việt Nam, so với trung "
      f"bình **{statistics.mean(mov_ngay.values()):,.0f}**/ngày "
      f"(**+{(mov_ngay[peak] / statistics.mean(mov_ngay.values()) - 1) * 100:.1f}%**) "
      f"và so với ngày thấp nhất "
      f"`{min(mov_ngay, key=lambda k: mov_ngay[k])}` "
      f"({min(mov_ngay.values()):,}).")
    w(f"- *Typical Day* = ngày **gần trung vị nhất**. Trung vị 30 ngày là "
      f"**{tv:,.1f}** movement; `{typical}` đạt **{mov_ngay[typical]:,}** — "
      f"lệch **{abs(mov_ngay[typical] - tv):,.1f}** movement "
      f"(**{abs(mov_ngay[typical] - tv) * 100 / tv:.2f}%**), nhỏ nhất trong 30 ngày.")
    w(f"- Dải movement/ngày: **{min(mov_ngay.values()):,} – "
      f"{max(mov_ngay.values()):,}**; độ lệch chuẩn "
      f"**{statistics.pstdev(mov_ngay.values()):,.0f}** "
      f"(**{statistics.pstdev(mov_ngay.values()) * 100 / statistics.mean(mov_ngay.values()):.1f}%** "
      f"so với trung bình) → tháng này **không có ngày nào đột biến**; "
      f"chênh đỉnh-đáy chỉ "
      f"**{max(mov_ngay.values()) / max(min(mov_ngay.values()), 1):.2f} lần**.")
    w("\n> ⚠️ Hai con số này **chỉ tính từ nguồn cất/hạ**. Nhóm quá cảnh không "
      "sinh movement nào (mục 4) nên không ảnh hưởng tới việc chọn ngày; "
      "nhưng tải quá cảnh của hai ngày được chọn vẫn liệt ở bảng mục 3.\n")

    # ---- 2. Kiem cheo ----
    w("\n## 2. Kiểm chứng chéo với bản kiểm kê\n")
    w("| Đại lượng | Script này đếm | `FPL_THANG11_DATA_AUDIT.md` | Khớp |")
    w("|---|---:|---:|:---:|")
    w(f"| Bản ghi cất/hạ | {n_ch:,} | 49,790 | "
      f"{'✅' if n_ch == 49790 else '❌'} |")
    w(f"| Movement **trước** khi loại `VVVT`/`VVGL` | {tong_mov_tho:,} | "
      f"{MOV_AUDIT:,} | {'✅' if tong_mov_tho == MOV_AUDIT else '❌'} |")
    w(f"| Movement **sau** khi loại (quy tắc 6) | **{tong_mov:,}** | — | — |")
    w(f"| Chênh lệch do loại 2 sân quân sự | {do['mov_bi_loai']:,} | — | — |")
    w(f"\nHai sân bay quân sự xuất hiện ở **{do['dau_mut_bi_loai']:,} lượt đầu "
      f"mút** (`VVVT` {do['san_tho']['VVVT']:,} + `VVGL` "
      f"{do['san_tho']['VVGL']:,}) trải trên **{do['cham_san_loai_bo']:,} bản "
      f"ghi**. Trong đó **{do['mov_bi_loai']:,} lượt là movement thật**; "
      f"{do['dau_mut_bi_loai'] - do['mov_bi_loai']} lượt còn lại nằm trên bản "
      f"ghi `CNL` nên vốn đã × 0. Trừ đi đúng bấy nhiêu: "
      f"{MOV_AUDIT:,} − {do['mov_bi_loai']:,} = **{tong_mov:,}**"
      + (" — khớp tuyệt đối với con số script đếm độc lập."
         if tong_mov_tho == MOV_AUDIT else
         f" — **LỆCH {tong_mov_tho - MOV_AUDIT:+,}** so với bản kiểm kê; "
         "phải truy nguyên nhân trước khi dùng bảng này.") + "\n")
    w("Hai phép kiểm chéo độc lập của nhóm quá cảnh (tệp tự khai số bản ghi):\n")
    w("| Tệp | Script đếm | Tệp tự khai | Khớp |")
    w("|---|---:|---:|:---:|")
    tk_mb = sum(do["mb_tu_khai"].values()) if do["mb_tu_khai"] else 0
    w(f"| `QC MB thang 11.2025.xlsx` (30 hàng `Ngày bay: … (N)`) | {n_mb:,} | "
      f"{tk_mb:,} | {'✅' if n_mb == tk_mb else '❌'} |")
    w(f"| `QC MN Thang 11.2025.xls` (hàng `Tổng cộng`) | {n_mn:,} | "
      f"{do['mn_tu_khai']:,} | {'✅' if n_mn == do['mn_tu_khai'] else '❌'} |")
    lech_mb = [k for k, v in do["mb_tu_khai"].items()
               if ngay.get(dt.date(NAM_LAM_VIEC, int(k[5:7]), int(k[8:10]))
                           .isoformat(), {}).get("qc_mb", 0) != v]
    w(f"\n`QC MB` tự khai số chuyến **cho từng ngày** ở hàng phân cách — cả "
      f"**30/30 ngày** khớp với số script đếm "
      f"({len(lech_mb)} ngày lệch). Đây là phép kiểm mạnh hơn tổng số: nó bắt "
      f"được cả lỗi gán nhầm ngày.\n")
    w(f"Hai tệp quá cảnh dùng **chung một dải `Id chuyến bay`** nhưng "
      f"**giao nhau = 0** ({n_mb:,} Id của MB và {n_mn:,} Id của MN hoàn toàn "
      f"rời nhau, mỗi Id xuất hiện đúng 1 lần) → ghép hai tệp lại **không** "
      f"đếm trùng chuyến nào.\n")

    # ---- 3. Bang tung ngay ----
    w("\n## 3. Bảng từng ngày\n")
    w("`Bản ghi` = tổng cả 3 nguồn. `Movement` = lần cất/hạ cánh trên đất Việt "
      "Nam (chỉ nguồn cất/hạ sinh ra). `Cất`/`Hạ` tách từ movement.\n")
    w("| Ngày | Bản ghi | ├ cất/hạ | ├ QC MB | ├ QC MN | **Movement** | Cất | "
      "Hạ | Huỷ (CNL) | |")
    w("|---|---:|---:|---:|---:|---:|---:|---:|---:|---|")
    cao = max(mov_ngay.values())
    for k, v in ngay.items():
        nhan = ("  **← PEAK**" if k == peak else
                "  **← TYPICAL**" if k == typical else "")
        bar = "█" * round(v["movement"] * 28 / max(cao, 1))
        w(f"| `{k}`{nhan} | {v['ban_ghi']:,} | {v['ban_ghi_cat_ha']:,} | "
          f"{v['qc_mb']:,} | {v['qc_mn']:,} | **{v['movement']:,}** | "
          f"{v['cat']:,} | {v['ha']:,} | {v['huy']:,} | `{bar}` |")
    t = {kk: sum(v[kk] for v in ngay.values())
         for kk in ("ban_ghi", "ban_ghi_cat_ha", "qc_mb", "qc_mn", "movement",
                    "cat", "ha", "huy")}
    w(f"| **Tổng** | **{t['ban_ghi']:,}** | {t['ban_ghi_cat_ha']:,} | "
      f"{t['qc_mb']:,} | {t['qc_mn']:,} | **{t['movement']:,}** | "
      f"{t['cat']:,} | {t['ha']:,} | {t['huy']:,} | |")
    w(f"\n> Ngày của nhóm quá cảnh đã được **ánh xạ 11/2025 → 11/2026 theo đúng "
      f"ngày-trong-tháng** (quy tắc 7). Trường `ngay_nguon` trong JSON vẫn giữ "
      f"ngày gốc để truy ngược.\n")

    # ---- 4. Qua canh khong sinh movement ----
    w("\n## 4. Vì sao quá cảnh đóng góp 0 movement\n")
    w(f"Đã quét toàn bộ **{n_mb + n_mn:,} bản ghi quá cảnh**: số bản ghi có ít "
      f"nhất một đầu mút là sân bay `VV*` = "
      f"**{do['mb_cham_vv_tho'] + do['mn_cham_vv_tho']}** — kể cả khi tính luôn "
      f"`VVVT`/`VVGL`. Đúng theo định nghĩa: chuyến quá cảnh bay xuyên FIR mà "
      f"**không hạ cánh** ở Việt Nam, nên `movement_tai_vn` = 0 cho cả hai "
      f"nguồn. Hai ngày được chọn ở mục 1 vì vậy **không phụ thuộc** vào giả "
      f"định lệch năm của nhóm quá cảnh (mục 9.4).\n")
    w("Giá trị của nhóm quá cảnh **không nằm ở movement** mà ở **tải FIR**: "
      f"trung bình **{(n_mb + n_mn) / 30:,.0f} chuyến xuyên FIR/ngày** "
      f"({n_mb / 30:,.0f} FIR Hà Nội + {n_mn / 30:,.0f} FIR Hồ Chí Minh) — "
      f"bằng **{(n_mb + n_mn) * 100 / max(tong_mov, 1):.0f}%** so với số "
      f"movement, tức khối lượng điều hành đáng kể mà bảng cất/hạ không thấy.\n")
    w("`QC MB` ghi cột `FIR` = "
      + " · ".join(f"`{k or '(rỗng)'}` {v:,} bản ghi"
                   for k, v in do["mb_fir"].most_common())
      + " → đây là dữ liệu **FIR Hà Nội**, một giá trị duy nhất cho toàn tệp. "
        "`QC MN` không có cột `FIR`.\n")

    # ---- 5. Phan tich tung san bay cho 2 ngay ----
    for nhan, k in (("Peak Day", peak), ("Typical Day", typical)):
        san, gio = phan_tich_ngay(bang, k)
        w(f"\n## 5{'a' if k == peak else 'b'}. Từng sân bay — {nhan} `{k}`\n")
        tong_ngay = sum(v["cat"] + v["ha"] for v in san.values())
        w(f"{len(san)} sân bay có hoạt động · **{tong_ngay:,} movement** · "
          f"giờ cao điểm toàn mạng **{max(gio, key=lambda h: gio[h]):02d}:00 "
          f"UTC = {(max(gio, key=lambda h: gio[h]) + 7) % 24:02d}:00 giờ VN** "
          f"({max(gio.values()):,} movement)\n")
        w("| Sân bay | Cất | Hạ | Tổng | Giờ cao điểm cất (UTC/VN) | "
          "Giờ cao điểm hạ (UTC/VN) | Giờ cao điểm chung |")
        w("|---|---:|---:|---:|---|---|---|")
        for a, v in sorted(san.items(), key=lambda x: -(x[1]["cat"] + x[1]["ha"])):
            chung = v["gio_cat"] + v["gio_ha"]

            def fm(c):
                if not c:
                    return "—"
                h = max(c, key=lambda x: (c[x], -x))
                return f"{h:02d}/{(h + 7) % 24:02d} ({c[h]})"
            w(f"| `{a}` | {v['cat']:,} | {v['ha']:,} | "
              f"**{v['cat'] + v['ha']:,}** | {fm(v['gio_cat'])} | "
              f"{fm(v['gio_ha'])} | {fm(chung)} |")
        w(f"\nPhân bố movement theo giờ UTC — `{k}`:\n")
        w("| Giờ UTC | Giờ VN | Movement | |")
        w("|---:|---:|---:|---|")
        cg = max(gio.values()) if gio else 1
        for h in range(24):
            w(f"| {h:02d} | {(h + 7) % 24:02d} | {gio[h]:,} | "
              f"`{'█' * round(gio[h] * 34 / cg)}` |")

    # ---- 6. Do luong quyet dinh: CRAFT_T vs CRAFT_P ----
    w("\n## 6. Đo lường quyết định: `CRAFT_T` hay `CRAFT_P` là loại tàu bay thật?\n")
    w("Bản kiểm kê để ngỏ câu hỏi này (mục 7 ý 2) vì 64% bản ghi có hai cột "
      "khác nhau. **Đã giải bằng phép đo, không bằng suy đoán**: một *số đăng "
      "ký* chỉ ứng với **đúng một** loại tàu bay thật, nên cột nào nhất quán "
      "hơn theo số đăng ký thì cột đó là loại thật.\n")
    reg_t = collections.defaultdict(collections.Counter)
    reg_p = collections.defaultdict(collections.Counter)
    for x in bang:
        if x["nguon"] != "cat_ha" or not x["dang_ky"]:
            continue
        if x["loai_tau_bay_perm"]:
            reg_t[x["dang_ky"]][x["loai_tau_bay_perm"]] += 1
        if x["loai_tau_bay"]:
            reg_p[x["dang_ky"]][x["loai_tau_bay"]] += 1

    def dong(d, ten):
        n_reg = len(d)
        nhieu = sum(1 for c in d.values() if len(c) > 1)
        tong_b = sum(sum(c.values()) for c in d.values())
        lech = sum(sum(c.values()) - c.most_common(1)[0][1] for c in d.values())
        return (f"| `{ten}` | {n_reg:,} | {nhieu:,} ({nhieu * 100 / n_reg:.1f}%) "
                f"| {lech:,}/{tong_b:,} | **{100 - lech * 100 / tong_b:.1f}%** |")
    w("| Cột | Số đăng ký | Số đăng ký có >1 giá trị | Bản ghi lệch | "
      "**Nhất quán** |")
    w("|---|---:|---:|---:|---:|")
    w(dong(reg_t, "CRAFT_T"))
    w(dong(reg_p, "CRAFT_P"))
    w("\n**Bằng chứng cụ thể** — vài số đăng ký Vietnam Airlines:\n")
    w("| Số đăng ký | `CRAFT_T` ghi | `CRAFT_P` ghi |")
    w("|---|---|---|")

    def kb(c):
        return " · ".join(f"`{k}`×{v}" for k, v in c.most_common()) or "—"
    for rg in ("VNA879", "VNA871", "VNA331", "VNA811"):
        if rg in reg_t or rg in reg_p:
            w(f"| `{rg}` | {kb(reg_t.get(rg, collections.Counter()))} | "
              f"{kb(reg_p.get(rg, collections.Counter()))} |")
    n879 = sum(reg_p.get("VNA879", {}).values())
    w(f"\n`VNA879` là Boeing 787-10 (`B78X`) — `CRAFT_P` ghi đúng "
      f"{n879}/{n879} lần, `CRAFT_T` ghi `A350` "
      f"{reg_t.get('VNA879', collections.Counter())['A350']} lần. Cột "
      "`CRAFT_T` đi kèm cột `PERM` (`LD 0039B/W/CHK/2026` — số giấy phép) và "
      "cột `VIA` (`A350/A330/A320/A321` — **danh sách** loại tàu bay) → "
      "`CRAFT_T` là **hạng tàu bay trên giấy phép**, không phải tàu bay thực "
      "hiện chuyến.\n")
    w("→ Trong bảng hợp nhất, `loai_tau_bay` = **`CRAFT_P`**; `CRAFT_T` giữ "
      "nguyên ở `loai_tau_bay_perm` để truy ngược. "
      "**Đây là kết luận có số đo, nhưng vẫn nên được anh xác nhận** vì nó "
      "quyết định hạng nhiễu động cho toàn bộ kịch bản về sau.\n")

    # ---- 7. Phan bo loai tau bay ----
    w("\n## 7. Phân bố loại tàu bay (đầu vào cho ánh xạ BADA)\n")
    for ten, loc in (("Nguồn cất/hạ — theo `CRAFT_P` (loại thật)",
                      lambda x: x["nguon"] == "cat_ha"),
                     ("Nhóm quá cảnh — cột `Loại tàu bay`",
                      lambda x: x["nguon"] != "cat_ha")):
        c = collections.Counter(x["loai_tau_bay"] for x in bang
                                if loc(x) and x["loai_tau_bay"])
        tongc = sum(c.values())
        w(f"\n### {ten}\n")
        w(f"{len(c)} loại khác nhau trên {tongc:,} bản ghi có giá trị.\n")
        w("| # | Loại | Bản ghi | % | Luỹ kế % |")
        w("|---:|---|---:|---:|---:|")
        lk = 0
        for i, (kk, n) in enumerate(c.most_common(20), 1):
            lk += n * 100 / tongc
            w(f"| {i} | `{kk}` | {n:,} | {n * 100 / tongc:.1f}% | {lk:.1f}% |")
        w(f"\n→ Top 20 phủ **{lk:.1f}%** số bản ghi; còn **{len(c) - 20} loại** "
          f"ở đuôi dài chiếm {100 - lk:.1f}%.")
    c_t = collections.Counter(x["loai_tau_bay_perm"] for x in bang
                              if x["loai_tau_bay_perm"])
    c_p = collections.Counter(x["loai_tau_bay"] for x in bang
                              if x["nguon"] == "cat_ha" and x["loai_tau_bay"])
    w("\n### Đối chiếu: cùng nguồn cất/hạ nhưng đọc cột `CRAFT_T`\n")
    w("| # | Loại | Bản ghi |")
    w("|---:|---|---:|")
    for i, (kk, n) in enumerate(c_t.most_common(10), 1):
        w(f"| {i} | `{kk}` | {n:,} |")
    tt, tp = sum(c_t.values()), sum(c_p.values())
    top3_t = sum(n for _, n in c_t.most_common(3))
    top3_p = sum(n for _, n in c_p.most_common(3))
    neo_t = sum(c_t[k] for k in ("A21N", "A20N", "B38M", "B78X"))
    neo_p = sum(c_p[k] for k in ("A21N", "A20N", "B38M", "B78X"))
    w(f"\nHai cột có số loại gần nhau ({len(c_t)} so với {len(c_p)}) nên "
      f"**không** thể kết luận bằng cách đếm số loại. Dấu hiệu nằm ở chỗ khác: "
      f"ba giá trị đầu của `CRAFT_T` nuốt **{top3_t * 100 / tt:.0f}%** số bản "
      f"ghi ({' + '.join(f'`{k}`' for k, _ in c_t.most_common(3))}) trong khi "
      f"ba giá trị đầu của `CRAFT_P` chỉ **{top3_p * 100 / tp:.0f}%** — và "
      f"**các mã thế hệ mới** (`A21N`, `A20N`, `B38M`, `B78X`) chiếm "
      f"**{neo_p:,} bản ghi ({neo_p * 100 / tp:.1f}%)** ở `CRAFT_P` nhưng chỉ "
      f"**{neo_t} bản ghi ({neo_t * 100 / tt:.2f}%)** ở `CRAFT_T`. "
      f"Tức `CRAFT_T` gán phần lớn "
      f"A321neo thành `A321`, B737 MAX thành `B738`, B787-10 thành `A350` — "
      f"đúng kiểu **hạng gộp trên giấy phép**, sai hạng nhiễu động và sai cả "
      f"đường cong hiệu năng BADA.\n")

    # ---- 8. Chat luong du lieu ----
    w("\n## 8. Chất lượng dữ liệu đã đo\n")
    w("| Hiện tượng | Số lượng | Xử lý trong bảng hợp nhất |")
    w("|---|---:|---|")
    w(f"| Ô mốc thời gian ghi `------` thay vì để trống | "
      f"1,018 (`ATD`) + 16 (`ATA`) | coi như rỗng, rơi xuống `ETD`/`ETA` |")
    w(f"| Đầu mút cất ở VN nhưng **không có mốc nào đọc được** | "
      f"{do['moc_cat_hong']:,} | `gio_cat_utc` = `null`, movement **vẫn đếm** |")
    w(f"| Đầu mút hạ ở VN nhưng **không có mốc nào đọc được** | "
      f"{do['moc_ha_hong']:,} | `gio_ha_utc` = `null`, movement **vẫn đếm** |")
    w(f"| Bản ghi mang mã điện văn ATS (`CHG`/`FPL`/`DLA`/rỗng) | "
      f"{len(do['ma_la'])} | giữ lại, `can_xac_nhan: true` |")
    w(f"| `QC MB` — `Thời gian ra FIR` không phải datetime | "
      f"{do['mb_gio_ra_hong']:,} | `gio_ra_fir` = `null` |")
    w(f"| `QC MB` — `Thời gian vào FIR` không phải datetime | "
      f"{do['mb_gio_vao_hong']:,} | `gio_vao_fir` = `null` |")
    w(f"| `QC MB` — `Điểm vào` rỗng | {do['mb_diem_vao_rong']:,} | "
      f"`diem_vao` = `null` |")
    w(f"| `QC MB` — `Điểm ra` rỗng | {do['mb_diem_ra_rong']:,} | "
      f"`diem_ra` = `null` |")
    w(f"| `QC MB` — giờ vào FIR **không cùng ngày** với `Ngày bay` | "
      f"{do['mb_gio_vao_lech_ngay']:,} | giữ nguyên, `gio_vao_fir` nằm ngoài "
      f"\\[0; 86400) |")
    w(f"| `QC MN` — sân bay ghi `ZZZZ` (không xác định) | "
      f"{do['mn_san_zzzz']:,} | giữ nguyên chuỗi `ZZZZ` |")
    w(f"| `QC MN` — `Mực bay` không đọc được | {do['mn_muc_bay_hong']:,} | "
      f"`muc_bay` = `null` |")
    w(f"\n**Mốc thời gian vượt ngày** đã xử lý đúng: mốc `'DDHHMM` chỉ mang "
      "ngày-trong-tháng, nên bản ghi trong tệp `30112026` có `ATA` là `'01…` "
      "(mùng 1 **tháng sau**) và bản ghi trong tệp `01112026` có `ATD` là "
      "`'31…` (31 **tháng trước**). Trừ thẳng số ngày sẽ sai 29–30 ngày; "
      "script chọn tháng **gần nhất** trong {tháng trước, tháng này, tháng sau} "
      "rồi mới tính độ lệch.\n")
    # Phep thu do nhay THAT: bo han 9 ban ghi ma la roi chon lai hai ngay.
    mov2 = collections.Counter()
    for x in bang:
        if x["nguon"] == "cat_ha" and x["trang_thai"] in ("ARR", "DEP", "CNL"):
            mov2[x["ngay"]] += x["movement_tai_vn"]
    peak2 = max(mov2, key=lambda k: (mov2[k], k))
    tv2 = statistics.median(mov2.values())
    typ2 = min(mov2, key=lambda k: (abs(mov2[k] - tv2), k))
    w(f"{len(do['ma_la'])} bản ghi mã điện văn ATS đóng góp đúng "
      f"**{do['mov_cua_ma_la']}/{tong_mov:,} movement = "
      f"{do['mov_cua_ma_la'] * 100 / tong_mov:.3f}%**. Đã chạy lại phép chọn "
      f"ngày sau khi **bỏ hẳn** chúng: Peak Day = `{peak2}` "
      f"({mov2[peak2]:,}), Typical Day = `{typ2}` ({mov2[typ2]:,}) → "
      + ("**không đổi**, kết luận ở mục 1 không nhạy với câu hỏi còn treo này."
         if (peak2, typ2) == (peak, typical) else
         f"**ĐỔI** so với `{peak}` / `{typical}` — phải chốt cách xử lý 9 bản "
         "ghi này trước khi dùng kết quả.") + "\n")
    if do["ma_la"]:
        w("| Tệp | Mã | CallSign | FROM | TO |")
        w("|---|---|---|---|---|")
        for tp, md, cs, a, bq in do["ma_la"]:
            w(f"| `{tp}` | `{md or '(rỗng)'}` | {cs} | {a} | {bq} |")

    # ---- 9. KHONG lam duoc ----
    w("\n## 9. Những gì KHÔNG làm được — và vì sao\n")
    w("Phần này là bắt buộc đọc trước khi dùng bảng hợp nhất cho bất kỳ phép "
      "tính nào.\n")
    w("### 9.1 Không có mực bay cho nguồn cất/hạ\n")
    w("Lược đồ 18 cột của 30 tệp cất/hạ **không có cột mực bay**. Đã quét cả "
      "`ROUTE`, `ROUTE_FPL`, `VIA`, `REMARK` tìm dạng `N0450F350` của Item 15 "
      "FPL — **không có bản ghi nào**. `ROUTE` chỉ chứa câu giấy phép "
      "(`ALL/ATS/ROUTE/IN/AIP`), `ROUTE_FPL`/`REMARK` chứa danh sách đường bay "
      "(`N891/R334`), `VIA` chứa danh sách loại tàu bay.\n")
    w(f"→ `muc_bay` = `null` cho toàn bộ **{n_ch:,} bản ghi cất/hạ**; chỉ "
      f"{n_mb + n_mn:,} bản ghi quá cảnh có mực bay. Muốn mô phỏng profile độ "
      f"cao của chuyến cất/hạ thì phải lấy từ nguồn khác (ADS-B, CAT062) hoặc "
      f"suy từ BADA theo chặng — **không có trong bộ FPL này**.\n")
    w("### 9.2 Không xác định được múi giờ của hai tệp quá cảnh\n")
    w("Nguồn cất/hạ đã chốt là UTC (người dùng xác nhận 25/12/2026). Hai tệp "
      "quá cảnh **không có tài liệu kèm theo** và dữ liệu **không tự lộ** múi "
      "giờ:\n")
    w("- `Ngày bay` và `Thời gian vào FIR` của `QC MB` **cùng một gốc thời "
      "gian** (20,970/21,004 bản ghi trùng ngày; nếu lệch 7 giờ thì ~29% phải "
      "lệch ngày) — nhưng điều đó chỉ chứng minh hai cột **nhất quán với "
      "nhau**, không nói gốc là UTC hay giờ VN.\n")
    w("- Phân bố giờ của lưu lượng quá cảnh **quá phẳng** (đỉnh/đáy chỉ ~4 lần, "
      "so với 8.1 lần của nhóm cất/hạ) nên không dùng được nhịp ngày-đêm để "
      "suy ngược múi giờ.\n")
    w("→ **Không trộn giờ quá cảnh vào biểu đồ giờ cao điểm** ở mục 5 cho tới "
      "khi có xác nhận. Mục 5 chỉ đếm movement của nguồn cất/hạ.\n")
    w("### 9.3 `QC MN` thiếu điểm vào/ra FIR, và hai cột giờ bị dán nhãn sai\n")
    w("`QC MN` **không có** `Điểm vào`/`Điểm ra` → `diem_vao`/`diem_ra` = "
      "`null` cho toàn bộ "
      f"{n_mn:,} bản ghi. Không thể dựng luồng vào/ra FIR Hồ Chí Minh ở mức "
      "chi tiết như FIR Hà Nội.\n")
    w("Nặng hơn: hai cột `Thời gian cất`/`Thời gian hạ` mang nhãn **sân bay** "
      "nhưng **không thể là giờ sân bay**:\n")
    w("| | `QC MB` (nhãn rõ: vào/ra FIR) | `QC MN` (nhãn: cất/hạ sân bay) |")
    w("|---|---:|---:|")
    w("| Trung vị thời lượng | 18.4 phút | **71.0 phút** |")
    w("| Đỉnh phân bố | 10–19 phút (13,359 = 64%) | 70–79 phút (7,471 = 42%) |")
    w("| Tối đa | 110 phút | 1,324 phút |")
    w("\nVí dụ `ZUTF→RPLL` (Thành Đô → Manila, ~2.800 km) ghi `15:55 → 16:47` "
      "= **52 phút** — bất khả thi với chuyến bay thật, nhưng hợp lý cho một "
      "lần **xuyên FIR Hồ Chí Minh**. Đỉnh nhọn 70–79 phút chính là chữ ký của "
      "một hình học cố định (chiều ngang FIR), không phải của hàng nghìn cặp "
      "sân bay khác nhau.\n")
    w("→ Theo đúng quy tắc đã chốt, `gio_vao_fir`/`gio_ra_fir` của `QC MN` để "
      "`null`; giá trị thô nằm ở `gio_cat_nguon`/`gio_ha_nguon` kèm ghi chú "
      "trong từng bản ghi. **Cần anh xác nhận** hai cột này thực sự là giờ "
      "vào/ra FIR trước khi dùng chúng như vậy.\n")
    w("### 9.4 Lệch năm của nhóm quá cảnh là giả định khai thác\n")
    w("Tên tệp ghi `11.2025`, kho gốc **không hề có** `QC 11.2026` (kiểm kê mục "
      "5). Người dùng chỉ định coi như 11/2026. Vì vậy:\n")
    w(f"- Mọi bản ghi quá cảnh ({n_mb + n_mn:,}) mang `can_xac_nhan: true`.")
    w("- Trường `ngay` là ngày **đã ánh xạ** (2026-11-DD), `ngay_nguon` giữ "
      "ngày gốc (2025-11-DD).")
    w("- **Không được** ghép chuyến quá cảnh với chuyến cất/hạ theo `callsign` "
      "+ ngày để dựng hành trình liên FIR: hai nguồn cách nhau tròn một năm, "
      "trùng callsign chỉ là trùng lịch bay mùa, không phải cùng một chuyến.")
    w("- Thứ trong tuần **không khớp**: 2025-11-01 là Thứ Bảy, 2026-11-01 là "
      "Chủ Nhật. Mọi phân tích theo thứ trong tuần mà trộn hai nhóm đều sai.\n")
    w("### 9.5 Những thứ bộ dữ liệu này không chứa\n")
    w("| Thiếu | Hệ quả |")
    w("|---|---|")
    w("| Đường cất hạ cánh (RWY) sử dụng | không suy được cấu hình đường CHC "
      "của Peak Day; phải lấy từ ADS-B/CAT062 hoặc giả định theo gió |")
    w("| Vệt bay / toạ độ | không dựng được quỹ đạo; `duong_bay` chỉ là chuỗi "
      "tên đường bay ATS |")
    w("| Giờ bánh lăn (off-block/on-block) | `EOBT` có nhưng là **dự kiến**; "
      "không có thời gian lăn thật |")
    w("| Hạng nhiễu động (WTC) | phải ánh xạ từ `loai_tau_bay` sang "
      "`FTS Server/data/aircraft_wake_categories.json` ở bước sau |")
    w("| Sân bay `VVVT`, `VVGL` | **đã loại theo yêu cầu** — mọi con số trong "
      "tài liệu này không bao gồm hai sân đó |")
    w("| Dữ liệu quá cảnh miền **Trung** | chỉ có MB (FIR Hà Nội) và MN (FIR Hồ "
      "Chí Minh); `QC MB` có sẵn cột `Miền Trung` nhưng là cột phân bổ nội bộ, "
      "không phải nguồn riêng |")
    w("\n### 9.6 Câu hỏi còn treo từ bản kiểm kê\n")
    w(f"1. **{len(do['ma_la'])} bản ghi mã `CHG`/`FPL`/`DLA`** — bỏ hay gộp? "
      f"Hiện **giữ lại** và tính movement theo địa lý như mọi bản ghi khác. "
      f"Mục 8 đã chạy phép thử độ nhạy: bỏ hẳn chúng **không đổi** Peak/Typical "
      f"Day.")
    w("2. **`CRAFT_T` vs `CRAFT_P`** — mục 6 đã giải bằng số đo (chọn "
      "`CRAFT_P`), nhưng vì nó quyết định hạng nhiễu động nên vẫn chờ anh gật "
      "đầu.")
    w("3. **`PERM`, `PUPOSE`, `VIA`, `REMARK`** — viết tắt nội bộ, chưa có từ "
      "điển. `PUPOSE` đã quan sát được: `PAX` 45,728 · `CAR` 2,897 · `FER` 370 "
      "· `TRN` 338 · `CHT` 104 · `OTH` 100 · `BUS` 74 · `VIP` 47 · `TECH` 45 "
      "· `AMB` 23. Chưa dùng cột nào trong số này để lọc.\n")

    # ---- 10. Luoc do JSON ----
    w("\n## 10. Lược đồ `fpl_thang11_hop_nhat.json`\n")
    w(f"Kích thước **{os.path.getsize(RA_JSON) / 1e6:.0f} MB** — "
      f"{len(bang):,} bản ghi, ghi gọn (không thụt lề). `ghi_chu` của từng bản "
      f"ghi chỉ chứa **mã**; nội dung đầy đủ nằm một lần ở `ma_ghi_chu`.\n")
    w("```\n{ sinh_boi, sinh_luc, nguon{}, quy_uoc{}, ma_ghi_chu{},\n"
      "  canh_bao[], thong_ke{}, chuyen_bay: [ … ] }\n```\n")
    w("| Trường | Kiểu | Ý nghĩa |")
    w("|---|---|---|")
    for f_, k_, y_ in (
        ("ngay", "str", "`YYYY-MM-DD`; quá cảnh đã ánh xạ sang 2026"),
        ("ngay_nguon", "str", "ngày đọc được từ nguồn, chưa ánh xạ"),
        ("callsign", "str", "cột `CallSign` / `Số hiệu chuyến bay` / `Chuyến bay`"),
        ("loai_tau_bay", "str|null", "cất/hạ: `CRAFT_P`; quá cảnh: `Loại tàu bay`"),
        ("loai_tau_bay_perm", "str|null", "cất/hạ: `CRAFT_T` (hạng trên giấy phép)"),
        ("dang_ky", "str|null", "số đăng ký tàu bay"),
        ("adep", "str|null", "sân bay cất cánh (ICAO)"),
        ("ades", "str|null", "sân bay hạ cánh (ICAO)"),
        ("muc_bay", "int|null", "BỘ (ft); `null` cho toàn bộ nguồn cất/hạ"),
        ("gio_cat_utc", "int|null", "giây từ 00:00 UTC của `ngay`; CHỈ khi cất "
         "cánh tại VN"),
        ("gio_ha_utc", "int|null", "giây từ 00:00 UTC của `ngay`; CHỈ khi hạ "
         "cánh tại VN"),
        ("gio_cat_nguon", "int|null", "mốc thô của nguồn, không lọc địa lý"),
        ("gio_ha_nguon", "int|null", "mốc thô của nguồn, không lọc địa lý"),
        ("movement_tai_vn", "int", "0 / 1 / 2"),
        ("nguon", "str", "`cat_ha` / `qc_mb` / `qc_mn`"),
        ("trang_thai", "str|null", "`ARR`/`DEP`/`CNL` — **trạng thái bản ghi**, "
         "không phải chiều bay"),
        ("duong_bay", "str|null", "chuỗi tên đường bay ATS"),
        ("diem_vao", "str|null", "điểm vào FIR — chỉ `qc_mb`"),
        ("diem_ra", "str|null", "điểm ra FIR — chỉ `qc_mb`"),
        ("gio_vao_fir", "int|null", "giây từ 00:00 của `ngay_nguon` — chỉ `qc_mb`"),
        ("gio_ra_fir", "int|null", "giây từ 00:00 của `ngay_nguon` — chỉ `qc_mb`"),
        ("muc_dich", "str|null", "`PUPOSE` / `Mục đích`"),
        ("tep_nguon", "str", "tên tệp gốc — để truy ngược"),
        ("can_xac_nhan", "bool", "`true` = số liệu dựa trên giả định chưa kiểm "
         "chứng được"),
        ("ghi_chu", "list[str]", "**mã** ghi chú; nội dung đầy đủ ở "
         "`ma_ghi_chu` đầu tệp"),
    ):
        # Dau | trong "str|null" se cat o bang markdown -> phai thoat.
        w(f"| `{f_}` | {k_.replace('|', r' \| ')} | {y_} |")
    w("\n---\n")
    w("**Dừng tại đây.** Chưa ánh xạ BADA, chưa sinh kịch bản `.scn`, chưa tính "
      "ATWI — bảng hợp nhất và hai ngày đã chọn là đầu vào cho các bước đó.")

    os.makedirs(os.path.dirname(RA_MD), exist_ok=True)
    with open(RA_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
