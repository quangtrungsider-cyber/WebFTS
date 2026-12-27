"""Sinh kich ban cho TAT CA san bay co chuyen trong ke hoach bay 21/12/2026.

Doc `mang_21122026_rules.json` (moi quy tac, nguon va gia dinh nam o do — file nay
khong tu quyet dinh gi). Moi san bay ra mot tep:

    FTS Server/scenario/mang_21122026/MANG-<ICAO>-21122026.scn
                                     /MANG-<ICAO>-21122026.plan.json

Chuoi bay lay tu DU LIEU PTB CHUAN (AIP, AIRAC 2026-10-29) qua
`WebATM/server/ptb_resolver` + `ptb_targets` — cung duong di da duoc kiem chung o
Phase 6-7 cho VVDN (`_gen_vvdn_ptb_rnp_cuaso.py`). Khong go tay toa do nao.

Chay:
  .venv/Scripts/python.exe -X utf8 "FTS Server/scenario/_gen_mang_21122026.py"
  ... --san VVDB VVDN          chi sinh vai san
  ... --cua-so 06:00-07:00     chi giu chuyen trong khung gio (de kiem chung headless)
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8")

from WebATM.server.ptb_resolver import tap_hieu_luc            # noqa: E402
from WebATM.server.ptb_targets import (                         # noqa: E402
    CHINH_SACH, THAM_SO, ap_dung_chinh_sach, doc_diem_hien_thi,
    huong_bay, muc_tieu_toc_do,
)

RULES = json.loads((HERE / "mang_21122026_rules.json").read_text(encoding="utf-8"))
NGAY = RULES["ngay_hieu_luc_ptb"]
RA_DIR = HERE / "mang_21122026"
GEO_DIR = REPO / "WebATM" / "static" / "data" / "vatm_kmz" / "procedures_by_airport"
PTB_DIR = REPO / "FTS Server" / "data" / "ptb"
RWG_DIR = REPO / "FTS Server" / "data" / "runway_geometry"
BADA_DIR = REPO / "FTS Server" / "bluesky" / "resources" / "performance" / "BADA"
NAVDATA = REPO / "FTS Server" / "bluesky" / "resources" / "navdata" / "airports.dat"

R_EARTH_M = 6371008.8
NM_M = 1852.0
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
# Hai tau toi diem cho cach nhau duoi nguong nay thi phai xep hang
PHAN_CACH_CHO_S = 60.0

# Chuoi diem sau nguong. CHI de tau khong bi xoa ngay tai nguong — KHONG dung de
# giam toc.
#
# Da thu dat bac thang 110/60/30/12/5 kt tren tim duong CHC: KHONG AN THUA. Do
# duoc tren mo phong that, CAS giu DUNG 139,1 kt khong doi suot ca chuoi roi tau
# bi xoa khi con cach diem cuoi 96-126 m. Nguyen nhan: bo gioi han hieu nang
# BADA ghim toc do o `vmin` cua loai tau — day chinh la hien tuong da ghi o muc
# 4.1 ("bi bo gioi han hieu nang BADA day len dung toc do toi thieu sach canh
# roi giu phang o do"), chi khac la lan nay no chan viec GIAM toc.
#
# => Khong the giam toc tau den bang `ADDWPT`/`VNAV`. Pha chay xa phai dieu khien
# bang `MOVE` (MOVE ghi thang vi tri nen khong qua bo gioi han hieu nang). Khuon
# da kiem chung cua du an (TSN-2CAP-25LR): `ADDWPT <nguong> 0 140` -> `DELRTE`
# -> `MOVE` bat dau DUNG toc do that roi giam 1,5 kt moi 0,5 s.
CU_LY_DIEM_HY_SINH_M = 600.0

# Cu ly thoat ly duong CHC sau nguong (m) — GIA DINH. Ho so so do mat dat cua
# VVDN/VVNB/VVTS khong danh dau loi ra nhanh (VVLT co `Dist_from_THR_m` nhung ba
# san nay khong), nen lay 1.500 m: nam giua pham vi thoat ly thuc te cua tau thon
# hep (1.200-1.800 m) theo ICAO Doc 9157 Part 2 muc 2.9 (Rapid exit taxiways).
CU_LY_LOI_RA_M = 1500.0
TOC_DO_THOAT_LY_KT = 15.0


# ------------------------------------------------------------------ hinh hoc
def hav_m(a, b) -> float:
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = (math.sin((la2 - la1) / 2) ** 2
         + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2)
    return 2 * R_EARTH_M * math.asin(math.sqrt(h))


def brg(a, b) -> float:
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    y = math.sin(lo2 - lo1) * math.cos(la2)
    x = math.cos(la1) * math.sin(la2) - math.sin(la1) * math.cos(la2) * math.cos(lo2 - lo1)
    return math.degrees(math.atan2(y, x)) % 360


def dich(a, brg_deg: float, d_m: float):
    la1, lo1, b = math.radians(a[0]), math.radians(a[1]), math.radians(brg_deg)
    dr = d_m / R_EARTH_M
    la2 = math.asin(math.sin(la1) * math.cos(dr) + math.cos(la1) * math.sin(dr) * math.cos(b))
    lo2 = lo1 + math.atan2(math.sin(b) * math.sin(dr) * math.cos(la1),
                           math.cos(dr) - math.sin(la1) * math.sin(la2))
    return round(math.degrees(la2), 6), round(math.degrees(lo2), 6)


def lech_goc(a: float, b: float) -> float:
    return abs((a - b + 180.0) % 360.0 - 180.0)


def fmt_t(t: float) -> str:
    h, r = divmod(max(0.0, t), 3600)
    m, s = divmod(r, 60)
    return f"{int(h):02d}:{int(m):02d}:{s:06.3f}"


# -------------------------------------------------------------- ke hoach bay
def doc_fpl() -> list[dict]:
    z = zipfile.ZipFile(RULES["nguon"]["ke_hoach_bay"]["tep"])
    ss = ["".join(t.text or "" for t in si.iter(NS + "t"))
          for si in ET.fromstring(z.read("xl/sharedStrings.xml"))]
    rows = []
    for row in ET.fromstring(z.read("xl/worksheets/sheet1.xml")).iter(NS + "row"):
        d = {}
        for c in row.iter(NS + "c"):
            col = re.match(r"[A-Z]+", c.get("r")).group()
            v = c.find(NS + "v")
            if v is not None:
                d[col] = ss[int(v.text)] if c.get("t") == "s" else v.text
        rows.append(d)

    def g(r, k):
        return (r.get(k) or "").lstrip("'").strip().upper()

    ra = []
    for r in rows[1:]:
        if not g(r, "D"):
            continue
        # Cot A mang ca ARR/DEP lan CNL. 133 dong `CNL` = chuyen BI HUY: khong
        # co ATD/ATA va khong co cot O (CRAFT_P, loai tau da thuc hien) — chung
        # KHONG duoc tinh vao tai cong viec. Loc xong thi 1.557/1.557 dong con
        # lai deu co CRAFT_P.
        ra.append({"trang_thai": g(r, "A"), "callsign": g(r, "D"),
                   "tu": g(r, "E"), "den": g(r, "F"),
                   "etd": g(r, "G"), "eta": g(r, "I"),
                   "atd": g(r, "J"), "ata": g(r, "K"),
                   "loai_fpl": g(r, "O"), "loai_fpl_ke_hoach": g(r, "N")})
    return ra


def giay(ddhhmm: str):
    """'210729' -> giay tu 00:00 ngay 21/12. Ngay 22 -> cong 86400."""
    if not re.fullmatch(r"\d{6}", ddhhmm or ""):
        return None
    dd, hh, mm = int(ddhhmm[:2]), int(ddhhmm[2:4]), int(ddhhmm[4:6])
    if hh > 23 or mm > 59:
        return None
    return (dd - 21) * 86400 + hh * 3600 + mm * 60


# ----------------------------------------------------------- loai tau / BADA
_OPF_CACHE: dict[str, dict | None] = {}
_SYNONYM: dict[str, str] | None = None


def synonym() -> dict[str, str]:
    global _SYNONYM
    if _SYNONYM is None:
        _SYNONYM = {}
        txt = (BADA_DIR / "SYNONYM.NEW").read_text(encoding="latin-1")
        for ln in txt.splitlines():
            if not (ln.startswith("CD") or ln.startswith("CF")):
                continue
            tk = ln.rstrip("/").split()
            if len(tk) < 5:
                continue
            tep = tk[-2] if tk[-1] in ("Y", "N") else tk[-1]
            _SYNONYM[tk[2]] = tep
    return _SYNONYM


def opf(loai: str) -> dict | None:
    """Vstall KCAS theo cau hinh tu <LOAI>.OPF: {'TO':..., 'LD':..., 'tep':...}."""
    if loai in _OPF_CACHE:
        return _OPF_CACHE[loai]
    tep = None
    for ten in (f"{loai}__.OPF", f"{loai}_.OPF", f"{loai}.OPF"):
        if (BADA_DIR / ten).exists():
            tep = BADA_DIR / ten
            break
    if tep is None:
        syn = synonym().get(loai)
        if syn and (BADA_DIR / f"{syn}.OPF").exists():
            tep = BADA_DIR / f"{syn}.OPF"
    if tep is None:
        _OPF_CACHE[loai] = None
        return None
    ra = {"tep": tep.name}
    for ln in tep.read_text(encoding="latin-1").splitlines():
        m = re.match(r"^CD\s+\d+\s+(CR|IC|TO|AP|LD)\s+\S+\s+(\.\d+E[+-]\d+)", ln)
        if m:
            ra[m.group(1)] = float(m.group(2))
    _OPF_CACHE[loai] = ra if "TO" in ra else None
    return _OPF_CACHE[loai]


def giai_loai(loai_fpl: str) -> tuple[str | None, dict]:
    """Ma FPL -> ma co du lieu BADA. Tra (ma, ghi_chu)."""
    bang = RULES["anh_xa_loai_tau_bay"]["bang"]
    if opf(loai_fpl):
        return loai_fpl, {}
    if loai_fpl in bang:
        b = bang[loai_fpl]
        if b["thanh"] is None:
            return None, {"bo": True, "ly_do": b["ly_do"]}
        if opf(b["thanh"]):
            return b["thanh"], {"anh_xa_tu": loai_fpl, "ly_do": b["ly_do"],
                                "can_xac_nhan": True}
    syn = synonym().get(loai_fpl)
    if syn and opf(loai_fpl):
        return loai_fpl, {"bada_synonym": syn}
    return None, {"bo": True,
                  "ly_do": f"loai {loai_fpl!r} khong co .OPF, khong co trong "
                           f"SYNONYM.NEW, khong co trong bang anh xa cua rules"}


def v_cat_canh(loai: str) -> tuple[float, str]:
    o = opf(loai)
    return round(1.2 * o["TO"] + 5.0), f"1,2 x Vstall(TO) {o['TO']:.1f} + 5 ({o['tep']})"


def v_tiep_can(loai: str) -> tuple[float, str]:
    o = opf(loai)
    v = o.get("LD") or o.get("AP") or o["TO"]
    return round(1.3 * v + 5.0), f"1,3 x Vstall(LD) {v:.1f} + 5 ({o['tep']})"


def nhom_nhieu_dong(loai: str) -> str:
    """MEDIUM/HEAVY/LIGHT theo khoi luong cat canh toi da trong .OPF."""
    tep = BADA_DIR / (opf(loai) or {}).get("tep", "")
    if tep.exists():
        for ln in tep.read_text(encoding="latin-1").splitlines():
            m = re.match(r"^CD\s+(\S+)\s+(J|T|P)\s+(H|M|L)\s", ln)
            if m:
                return {"H": "HEAVY", "M": "MEDIUM", "L": "LIGHT"}[m.group(3)]
    return "MEDIUM"


# ------------------------------------------------------------- san bay doi tac
_APT: dict[str, tuple[float, float]] | None = None


def san_bay_doi_tac() -> dict[str, tuple[float, float]]:
    global _APT
    if _APT is None:
        _APT = {}
        for ln in NAVDATA.read_text(encoding="latin-1").splitlines():
            if ln.startswith("#"):
                continue
            p = [x.strip() for x in ln.split(",")]
            if len(p) >= 4 and re.fullmatch(r"[A-Z]{4}", p[0]):
                try:
                    _APT[p[0]] = (float(p[2]), float(p[3]))
                except ValueError:
                    pass
    return _APT


# ------------------------------------------------------------ nguong duong CHC
def nguong_va_che_do(icao: str) -> dict:
    """Nguong CHC tu HAI nguon + che do duong CHC. Lech > 150 m -> bao loi."""
    nguong, nguon, hdg, modes, dai = {}, {}, {}, [], {}
    f = RWG_DIR / f"{icao}.json"
    if f.exists():
        d = json.loads(f.read_text(encoding="utf-8"))
        if d.get("geometryStatus") == "verified":
            for r in d.get("runways", []):
                k = f"RW{r['designator']}"
                nguong[k] = (r["thresholdLat"], r["thresholdLon"])
                hdg[k] = r["trueHeadingDeg"]
                nguon[k] = "runway_geometry (verified)"
                dai[k] = hav_m(nguong[k], (r["oppositeThresholdLat"],
                                           r["oppositeThresholdLon"]))
            modes = d.get("runwayModes") or []
    aip = json.loads((RWG_DIR / "nguong_chc_tu_aip.json").read_text(encoding="utf-8"))
    for so, v in aip["san_bay"].get(icao, {}).items():
        k = f"RW{so}"
        if k in nguong:
            lech = hav_m(nguong[k], (v["lat"], v["lon"]))
            if lech > 150.0:
                raise SystemExit(
                    f"[LOI] {icao} {k}: nguong tu runway_geometry va tu AIP AD 2.12 "
                    f"lech {lech:.0f} m (> 150 m). Phai doi chieu lai truoc khi sinh.")
            nguon[k] += f" | doi chieu AIP AD 2.12: lech {lech:.0f} m"
        else:
            nguong[k] = (v["lat"], v["lon"])
            hdg[k] = v["true_brg_deg"]
            nguon[k] = f"AIP AD 2.12 ({v['nguon']})"
        dai[k] = float(v["dai_cong_bo_m"])
    return {"nguong": nguong, "hdg": hdg, "nguon": nguon, "modes": modes, "dai": dai}


# ----------------------------------------------------------------- chuoi diem
def diem_tu_legs(legs, kind, role, wps, diem_phu, pid):
    """Moi leg -> mot diem co toa do + cua so AIP. Khong co toa do -> bo_qua."""
    huong = huong_bay(kind, role)
    ra, bo = [], []
    for lg in legs:
        fix = lg.get("fix")
        wp = wps.get(fix) if fix else None
        ng = "AIP"
        if wp is None and fix in diem_phu:
            wp = {"lat": diem_phu[fix][0], "lon": diem_phu[fix][1]}
            ng = "phu"
        alt = lg.get("alt") or {}
        spd = muc_tieu_toc_do(lg.get("speed"))
        d = {"ptb": pid, "ten": fix, "path_terminator": lg["path_terminator"],
             "fix_role": lg.get("fix_role"), "flyover": bool(lg.get("flyover")),
             "huong": huong, "alt_type": alt.get("type"),
             "lower_ft": alt.get("lower_ft"), "upper_ft": alt.get("upper_ft"),
             "alt_raw": alt.get("raw"),
             "spd_aip_kt": spd["spd_kt"] if spd else None,
             "speed_type": spd["type"] if spd else None,
             "vpa_deg": lg.get("vpa_deg"), "tch_m": lg.get("tch_m"),
             "can_xac_nhan": bool(lg.get("can_xac_nhan")), "ly_do": lg.get("ly_do")}
        if wp is None or lg["path_terminator"] == "HM":
            d["vi_sao_bo"] = ("HM (vong cho, khong bay)"
                              if lg["path_terminator"] == "HM" else "khong co toa do")
            bo.append(d)
            continue
        d["lat"], d["lon"], d["toa_do_nguon"] = wp["lat"], wp["lon"], ng
        if ng != "AIP":
            d["can_xac_nhan"] = True
            d["ly_do"] = ((d["ly_do"] + "; ") if d["ly_do"] else "") + \
                "toa do tu nguon phu (AIP AD 2 lo diem / geojson hien thi)"
        ra.append(d)
    return ra, bo


def nhanh_cua(p: dict, rwy: str | None) -> list[tuple[str, list[dict]]]:
    """Tach mot SID/STAR thanh cac NHANH BAY DUOC — moi nhanh mot chuoi leg.

    Bay 'nhieu phuong an khoi dau thay the nhau' (HUONG_DAN_TAO_KICH_BAN.md muc
    4.3): gop het cac doan cua mot PTB thanh mot chuoi la NOI CAC NHANH THAY THE
    NOI TIEP NHAU — do duoc o VVTS: SID MALAY 2B cho do cao tut tu 12.959 ft
    xuong 9.022 ft giua hai doan transition khac nhau.

    Cau truc doan trong du lieu chuan (`role`):
      `initial_climb`  doan leo ban dau, TEN co so hieu duong CHC ("INITIAL
                       CLIMB RWY 25R") -> loc theo duong CHC dang dung
      `common`         than chung
      `from_fix`       diem vao thay the (moi cai mot nhanh rieng)
      `transition`     nhanh re ra (moi cai mot nhanh rieng)
    Nhanh = [initial_climb hop le] + [common] + [MOT transition] (hoac khong co).
    """
    segs = []
    thay = set()
    for s in p.get("segments") or []:
        vai = (s.get("role") or "").lower()
        if vai == "missed" or not s.get("legs"):
            continue
        if vai == "initial_climb" and rwy and rwy not in (s.get("name") or ""):
            continue          # doan leo cua duong CHC KHAC
        khoa = tuple((lg.get("fix"), lg.get("path_terminator")) for lg in s["legs"])
        if khoa in thay:
            continue          # AIP in lai cung mot doan o nhieu trang
        thay.add(khoa)
        segs.append({"ten": s.get("name"), "vai": vai, "legs": s["legs"],
                     "dau": s["legs"][0].get("fix"), "cuoi": s["legs"][-1].get("fix")})
    if not segs:
        return []

    # Noi hai doan CHI KHI doan sau bat dau dung cho doan truoc ket thuc — do la
    # ngu nghia cua bang AIP. Doan khong noi duoc vao dau la mot PHUONG AN RIENG.
    sau = {i: [j for j, b in enumerate(segs)
               if j != i and b["dau"] and b["dau"] == a["cuoi"]]
           for i, a in enumerate(segs)}
    co_truoc = {j for js in sau.values() for j in js}
    goc = [i for i in range(len(segs)) if i not in co_truoc] or list(range(len(segs)))

    ra: list[tuple[str, list[dict]]] = []

    def di(i: int, da_qua: tuple[int, ...]):
        if len(ra) >= 64:
            return
        duong = da_qua + (i,)
        tiep = [j for j in sau[i] if j not in duong]
        if not tiep:
            legs: list[dict] = []
            ten = []
            for k in duong:
                lg = list(segs[k]["legs"])
                if legs and lg and lg[0].get("fix") == legs[-1].get("fix"):
                    lg = lg[1:]       # fix noi chi giu mot lan (giu rang buoc truoc)
                legs += lg
                if segs[k]["ten"] and segs[k]["vai"] != "initial_climb":
                    ten.append(segs[k]["ten"])
            if len(legs) >= 2:
                ra.append((" + ".join(ten), legs))
            return
        for j in tiep:
            di(j, duong)

    for i in goc:
        di(i, ())
    return ra


def don_dieu_cong_bo(diem, chieu: str) -> str | None:
    """Kiem do cao CONG BO cua mot chuoi. Tra ly do neu KHONG don dieu."""
    cb = [(d["ten"], d["upper_ft"] if d.get("upper_ft") is not None else d.get("lower_ft"))
          for d in diem if d.get("alt_type")]
    cb = [(x, v) for x, v in cb if v is not None]
    for i in range(1, len(cb)):
        if chieu == "xuong" and cb[i][1] > cb[i - 1][1] + 1.0:
            return (f"do cao cong bo khong don dieu giam: {cb[i-1][0]} "
                    f"{cb[i-1][1]:.0f} ft -> {cb[i][0]} {cb[i][1]:.0f} ft")
        if chieu == "len" and cb[i][1] < cb[i - 1][1] - 1.0:
            return (f"do cao cong bo khong don dieu tang: {cb[i-1][0]} "
                    f"{cb[i-1][1]:.0f} ft -> {cb[i][0]} {cb[i][1]:.0f} ft")
    return None


def chuoi_iap(iap, fix_vao, wps, diem_phu):
    """Doan IAP bat dau tu `fix_vao`, noi tiep doan chua MAPT, cat tai MAPT."""
    segs = iap["segments"]
    seg_vao = [s for s in segs if s["legs"] and s["legs"][0]["fix"] == fix_vao]
    seg_mapt = [s for s in segs if any(lg.get("fix_role") == "MAPT" for lg in s["legs"])]
    if not seg_vao or not seg_mapt:
        return None, [], None
    legs = list(seg_vao[0]["legs"])
    if seg_vao[0] is not seg_mapt[0]:
        cuoi = legs[-1]["fix"]
        lm = seg_mapt[0]["legs"]
        if lm and lm[0]["fix"] == cuoi:
            lm = lm[1:]
        legs += lm
    i = next((i for i, lg in enumerate(legs) if lg.get("fix_role") == "MAPT"), None)
    if i is None:
        return None, [], None
    diem, bo = diem_tu_legs(legs[:i + 1], "IAP", "common", wps, diem_phu, iap["id"])
    return diem, bo, f"{iap['name']} tu {fix_vao}"


def iaf_cua(iap) -> set[str]:
    """Fix dau cua moi doan IAP. Chang `CA`/`VA` co `fix = None` (bay theo huong
    toi cao do) — khong phai diem vao, bo qua."""
    return {s["legs"][0]["fix"] for s in iap["segments"]
            if s["legs"] and s["legs"][0].get("fix")}


def tim_fix_noi(cuoi_star: dict, iaps, wps, diem_phu):
    """IAP noi vao `cuoi_star`, DA KIEM CHUNG la dung duoc.

    - Khop theo TEN truoc, roi theo TOA DO (< 50 m) — bay 'SOKAN/SULUK': cung
      mot diem mang hai ten o hai nguon, doi chieu bang toa do chu khong chi
      bang ten.
    - Uu tien IAP RNP (co bang mo ta chang trong AIP); IAP truyen thong
      (ILS/VOR/NDB) thuong CHUA duoc nhap bang nen dung chuoi se rong.
    - Chi nhan ung vien ma `chuoi_iap` dung duoc >= 2 diem co toa do.
    """
    def hang(q):
        return 0 if (q.get("nav_spec") or "").upper().startswith("RNP") else 1

    for theo_toa_do in (False, True):
        for q in sorted(iaps, key=hang):
            for f in sorted(iaf_cua(q)):
                if not theo_toa_do:
                    if f != cuoi_star["ten"]:
                        continue
                    ghi = None
                else:
                    w = wps.get(f) or ({"lat": diem_phu[f][0], "lon": diem_phu[f][1]}
                                       if f in diem_phu else None)
                    if not w:
                        continue
                    lech = hav_m((cuoi_star["lat"], cuoi_star["lon"]),
                                 (w["lat"], w["lon"]))
                    if lech >= 50.0:
                        continue
                    ghi = f"khop theo TOA DO: {cuoi_star['ten']} = {f} (lech {lech:.0f} m)"
                d, _, _ = chuoi_iap(q, f, wps, diem_phu)
                if d and len(d) >= 2:
                    return q, f, ghi
    return None, None, None


# ----------------------------------------------- dien do cao / toc do con thieu
def dien_do_cao(diem, alt_dau_ft, alt_cuoi_ft):
    """Diem khong co muc tieu do cao -> noi suy TUYEN TINH theo cu ly doc tuyen
    giua hai diem co muc tieu gan nhat. Khong co diem truoc/sau -> dung bien."""
    s = [0.0]
    for i in range(1, len(diem)):
        s.append(s[-1] + hav_m((diem[i - 1]["lat"], diem[i - 1]["lon"]),
                               (diem[i]["lat"], diem[i]["lon"])) / NM_M)
    biet = [(s[i], d["alt_ft"]) for i, d in enumerate(diem) if d.get("alt_ft") is not None]
    if not biet:
        biet = [(s[0], alt_dau_ft), (s[-1], alt_cuoi_ft)]
    if biet[0][0] > s[0]:
        biet.insert(0, (s[0], alt_dau_ft))
    if biet[-1][0] < s[-1]:
        biet.append((s[-1], alt_cuoi_ft))
    for i, d in enumerate(diem):
        if d.get("alt_ft") is not None:
            d["alt_nguon"] = d.get("alt_nguon") or "AIP (chinh sach bien co du tru)"
            continue
        x = s[i]
        tr = max((b for b in biet if b[0] <= x), key=lambda b: b[0], default=biet[0])
        sa = min((b for b in biet if b[0] >= x), key=lambda b: b[0], default=biet[-1])
        if sa[0] == tr[0]:
            d["alt_ft"] = float(tr[1])
        else:
            f = (x - tr[0]) / (sa[0] - tr[0])
            d["alt_ft"] = round(tr[1] + f * (sa[1] - tr[1]))
        d["alt_nguon"] = "noi suy tuyen tinh theo cu ly giua hai diem co rang buoc AIP"
        d["can_xac_nhan"] = True
    return diem


def dien_toc_do_den(diem, thr, loai, v_td):
    """Toc do tung diem = MIN(tran AIP dang giu, profile tiep can theo cu ly).

    Tri so toc do AIP luon la `-425` (km/h, AT_OR_BELOW) = TRAN, khong phai tri
    so phai bay; chinh sach `giu_toc_do` keo tran do xuong tan nguong. Tha tau
    om 229 kt vao nguong la sai — do duoc o VVDB ban dau. Profile moc
    25 / 10 / 5 NM / cham banh, tri so cham banh tu BADA cua dung loai tau.
    """
    moc = [(25.0, min(280.0, v_td * 1.85)), (10.0, v_td * 1.25),
           (5.0, v_td * 1.08), (0.0, v_td)]

    def theo_cu_ly(c: float) -> float:
        if c >= moc[0][0]:
            return moc[0][1]
        for a, b in zip(moc, moc[1:]):
            if b[0] <= c <= a[0]:
                f = (a[0] - c) / (a[0] - b[0]) if a[0] != b[0] else 0.0
                return a[1] + f * (b[1] - a[1])
        return moc[-1][1]

    for d in diem:
        c = hav_m((d["lat"], d["lon"]), thr) / NM_M
        v_pr = theo_cu_ly(c)
        tran = d.get("spd_kt")
        if tran is None:
            d["spd_kt"] = round(v_pr)
            d["spd_nguon"] = (f"profile tiep can theo cu ly ({c:.1f} NM toi nguong), "
                              f"moc tu BADA {loai}")
            d["can_xac_nhan"] = True
        elif v_pr < tran:
            d["spd_kt"] = round(v_pr)
            d["spd_nguon"] = (f"profile tiep can ({c:.1f} NM, BADA {loai}) thap hon "
                              f"tran AIP {tran:.0f} kt")
            d["can_xac_nhan"] = True
        else:
            d["spd_kt"] = round(tran)
            d["spd_nguon"] = d.get("spd_nguon") or "tran AIP / chinh sach"
    return diem


def dien_toc_do_di(diem, v_cc):
    """SID: diem khong co toc do -> giu gioi han truoc do; dau chuoi = v cat canh."""
    giu = v_cc
    for d in diem:
        if d.get("spd_kt") is not None:
            giu = d["spd_kt"]
            d["spd_nguon"] = d.get("spd_nguon") or "AIP / chinh sach"
        else:
            d["spd_kt"] = giu
            d["spd_nguon"] = "giu gioi han truoc do (SID khong ghi toc do tai diem nay)"
    return diem


def kiem_don_dieu(diem, chieu: str, nhan: str):
    """Bay so 5: DO CAO CONG BO khong don dieu = dau hieu ghep nham nhanh -> BAO LOI.

    Kiem tren BIEN AIP (`upper_ft`, thieu thi `lower_ft`) chu khong tren muc tieu
    engine: chinh sach `bien_co_du_tru` cong them du tru vao bien duoi, nen muc
    tieu co the nhinh hon diem lien truoc ma van dung — do la dac tinh cua chinh
    sach, khong phai loi ghep nhanh.
    """
    cb = [(d["ten"], d["upper_ft"] if d.get("upper_ft") is not None else d.get("lower_ft"))
          for d in diem if d.get("alt_type")]
    cb = [(t, v) for t, v in cb if v is not None]
    for i in range(1, len(cb)):
        if chieu == "xuong" and cb[i][1] > cb[i - 1][1] + 1.0:
            raise SystemExit(
                f"[LOI] {nhan}: do cao CONG BO khong don dieu giam — {cb[i-1][0]} "
                f"{cb[i-1][1]:.0f} ft -> {cb[i][0]} {cb[i][1]:.0f} ft. Nhieu kha "
                f"nang ghep nham nhanh phuong thuc.")
        if chieu == "len" and cb[i][1] < cb[i - 1][1] - 1.0:
            raise SystemExit(
                f"[LOI] {nhan}: do cao CONG BO khong don dieu tang — {cb[i-1][0]} "
                f"{cb[i-1][1]:.0f} ft -> {cb[i][0]} {cb[i][1]:.0f} ft.")
    # Muc tieu engine: cho phep lech trong pham vi du tru cua chinh sach, qua
    # nguong do la loi noi suy chu khong phai dac tinh chinh sach.
    du_tru = max([abs(v) for v in THAM_SO.values() if isinstance(v, (int, float))] or [500])
    for i in range(1, len(diem)):
        a, b = diem[i - 1]["alt_ft"], diem[i]["alt_ft"]
        if chieu == "xuong" and b > a + du_tru:
            raise SystemExit(
                f"[LOI] {nhan}: muc tieu engine tang {b - a:.0f} ft (> du tru "
                f"{du_tru:.0f} ft) tu {diem[i-1]['ten']} toi {diem[i]['ten']}.")
        if chieu == "len" and b < a - du_tru:
            raise SystemExit(
                f"[LOI] {nhan}: muc tieu engine giam {a - b:.0f} ft (> du tru "
                f"{du_tru:.0f} ft) tu {diem[i-1]['ten']} toi {diem[i]['ten']}.")


# ------------------------------------------------------------------- mot san bay
def dung_chuoi(icao: str) -> dict:
    """Dung MOI chuoi den va di dung duoc cua mot san bay."""
    t = tap_hieu_luc(icao, NGAY)
    wps = t.waypoints
    diem_phu = doc_diem_hien_thi(GEO_DIR / f"vatm_procedures_{icao}.geojson")
    lo = json.loads((PTB_DIR / "lo_diem_tu_aip.json").read_text(encoding="utf-8"))
    for ten, v in lo["san_bay"].get(icao, {}).get("lo_diem", {}).items():
        diem_phu[ten] = (v["lat"], v["lon"])

    rw = nguong_va_che_do(icao)
    # Fix dau/cuoi duong CHC trong du lieu chuan mang ten `RW<so hieu>` (quy uoc
    # ARINC 424, README muc 1). Khong nap toa do nguong vao day thi chang chot
    # `...-RW35` bi bo va chuoi tiep can DUNG TRUOC NGUONG — do la loi da gap.
    for k, v in rw["nguong"].items():
        diem_phu[k] = v
    iaps_all = list(t.theo_loai("IAP"))
    # Cao do CONG BO tai fix nguong `RW<so hieu>` — AIP in no o chang chot cua
    # cac IAP ket thuc dung tai nguong. Day la nguon TOT NHAT cho cao do mat
    # duong CHC: khong phu thuoc airports.dat (thieu 5/21 san).
    alt_nguong: dict[str, float] = {}
    for q in iaps_all:
        for sg in q.get("segments") or []:
            for lg in sg.get("legs") or []:
                f = lg.get("fix") or ""
                a = (lg.get("alt") or {})
                v = a.get("upper_ft") if a.get("upper_ft") is not None else a.get("lower_ft")
                if f.startswith("RW") and v is not None:
                    m = re.match(r"RW(\d{2}[LRC]?)", f)
                    if m:
                        k = f"RW{m.group(1)}"
                        alt_nguong[k] = min(alt_nguong.get(k, 1e9), float(v))

    # --- duong CHC su dung
    def pho_bien(ds, nhan):
        dem = defaultdict(int)
        for p in ds:
            for r in (p.get("runways") or []):
                if f"RW{r}" in rw["nguong"]:
                    dem[f"RW{r}"] += 1
        if not dem:
            return None, f"khong co {nhan} nao gan voi nguong CHC da biet"
        k = max(sorted(dem), key=lambda x: dem[x])
        return k, f"huong co nhieu {nhan} nhat ({dem[k]} cai)"

    def rwy_cua_iap(q: dict) -> list[str]:
        """Duong CHC cua mot IAP. Thieu `runways` -> suy tu TEN FIX cua MAPT.

        Bo PTB chuan dat ten fix dau/cuoi duong CHC la `RW<so hieu>` (quy uoc
        ARINC 424), nen MAPT `RW13` noi ro IAP do phuc vu duong 13. Khong suy thi
        IAP co `runways: []` duoc dung cho MOI duong CHC — do duoc o VVTX: `RNP Z
        13` bi dung cho duong 31, chuoi tiep can ket thuc cach nguong 3.203 m,
        dung bang cu ly giua hai dau duong CHC.
        """
        if q.get("runways"):
            return list(q["runways"])
        for s in q.get("segments") or []:
            for lg in s.get("legs") or []:
                if lg.get("fix_role") == "MAPT" and (lg.get("fix") or "").startswith("RW"):
                    m = re.match(r"RW(\d{2}[LRC]?)", lg["fix"])
                    if m:
                        return [m.group(1)]
        return []

    def chuoi_den_cho(rwy: str, canh_bao: list) -> list[dict]:
        """STAR (tung nhanh) noi vao IAP cua `rwy`."""
        iaps = [p for p in iaps_all if rwy[2:] in rwy_cua_iap(p)]
        ra_: list[dict] = []
        for p in sorted(t.theo_loai("STAR"), key=lambda x: x["name"]):
            if p["runways"] and rwy[2:] not in p["runways"]:
                continue
            for ten_nhanh, legs in nhanh_cua(p, rwy[2:]):
                diem, bo = diem_tu_legs(legs, "STAR", "common", wps, diem_phu, p["id"])
                if len(diem) < 2:
                    canh_bao.append(f"STAR {p['name']} {ten_nhanh}: < 2 diem co toa do")
                    continue
                vi_pham = don_dieu_cong_bo(diem, "xuong")
                if vi_pham:
                    canh_bao.append(f"STAR {p['name']} {ten_nhanh}: BO — {vi_pham}")
                    continue
                q, fix_noi, ghi = tim_fix_noi(diem[-1], iaps, wps, diem_phu)
                if q is None:
                    canh_bao.append(f"STAR {p['name']} {ten_nhanh}: khong co IAP "
                                    f"{rwy[2:]} dung duoc bat dau tu {diem[-1]['ten']}")
                    continue
                d_iap, _, mo_ta = chuoi_iap(q, fix_noi, wps, diem_phu)
                nhan = f"STAR {p['name']}" + (f" ({ten_nhanh})" if ten_nhanh else "")
                ra_.append({
                    "ptb": [p["id"], q["id"]], "mo_ta": f"{nhan} -> IAP {mo_ta}",
                    "khop_toa_do": ghi, "star_khong_ghi_rwy": not p["runways"],
                    "diem": diem + d_iap[1:], "bo_qua": bo})
        return ra_

    def chuoi_di_cho(rwy: str, canh_bao: list) -> list[dict]:
        ra_: list[dict] = []
        for p in sorted(t.theo_loai("SID"), key=lambda x: x["name"]):
            if p.get("runways") and rwy[2:] not in p["runways"]:
                continue
            nh = nhanh_cua(p, rwy[2:])
            if not nh:
                canh_bao.append(f"SID {p['name']}: khong co nhanh nao cho {rwy[2:]}")
                continue
            for ten_nhanh, legs in nh:
                diem, bo = diem_tu_legs(legs, "SID", "common", wps, diem_phu, p["id"])
                if len(diem) < 2:
                    canh_bao.append(f"SID {p['name']} {ten_nhanh}: < 2 diem co toa do")
                    continue
                vi_pham = don_dieu_cong_bo(diem, "len")
                if vi_pham:
                    canh_bao.append(f"SID {p['name']} {ten_nhanh}: BO — {vi_pham}")
                    continue
                nhan = f"SID {p['name']}" + (f" ({ten_nhanh})" if ten_nhanh else "")
                ra_.append({"ptb": [p["id"]], "mo_ta": f"{nhan} {rwy[2:]}",
                            "sid_khong_ghi_rwy": not p.get("runways"),
                            "diem": diem, "bo_qua": bo})
        return ra_

    # --- Chon duong CHC: thu moi phuong an, lay phuong an dung duoc NHIEU chuoi
    # nhat cho CA HAI chieu. Khong co du lieu gio nen day la gia dinh ky thuat,
    # khong phai so lieu khai thac.
    # Thu tu uu tien: (1) phu duoc ca hai chieu, (2) la che do khai thac cong bo
    # trong runway_geometry, (3) nhieu chuoi nhat. Che do cong bo duoc uu tien
    # hon so luong chuoi vi no la thong tin KHAI THAC, con so chuoi chi la do
    # phu du lieu.
    ung_vien: list[tuple[str, str, str, int]] = []
    for m in rw["modes"]:
        a, d = f"RW{m['arrivalRunway']}", f"RW{m['departureRunway']}"
        if a in rw["nguong"] and d in rw["nguong"]:
            ung_vien.append((a, d, f"che do khai thac '{m['mode']}' "
                                   f"(runway_geometry/{icao}.json)", 1))
    pa, ly_a = pho_bien([{"runways": rwy_cua_iap(p)} for p in iaps_all], "IAP")
    pd, ly_d = pho_bien(t.theo_loai("SID"), "SID")
    if pa and pd:
        ung_vien.append((pa, pd, f"ARR: {ly_a}; DEP: {ly_d}", 0))
    for k in sorted(rw["nguong"]):
        for k2 in sorted(rw["nguong"]):
            ung_vien.append((k, k2, f"thu to hop ARR {k[2:]} / DEP {k2[2:]}", 0))
    if not ung_vien:
        return {"icao": icao, "loi": "khong co nguong duong CHC nao de thu"}

    tot = None
    for a, d, ly, uu in ung_vien:
        cb: list[str] = []
        den = chuoi_den_cho(a, cb)
        di = chuoi_di_cho(d, cb)
        # CUNG CHIEU la tieu chi manh: ha canh huong nay ma cat canh huong
        # nguoc lai la cau hinh doi dau, khong khai thac duoc trong thuc te va
        # sinh ra xung dot gia. Do duoc o VVNB: chon 11L-ARR/29L-DEP cho 976
        # cap CONFLICT_CHECK va day ATWI len cao hon Tan Son Nhat du it chuyen
        # hon. VVNB khong co SID cong bo cho 11R nen che do khai thac
        # 11L-ARR/11R-DEP khong dung duoc; phuong an dung la 11L cho ca hai.
        cung_chieu = 1 if lech_goc(rw["hdg"][a], rw["hdg"][d]) < 90.0 else 0
        diem_so = (min(len(den), 1) + min(len(di), 1), uu, cung_chieu,
                   len(den) + len(di))
        if tot is None or diem_so > tot[0]:
            tot = (diem_so, a, d, ly, den, di, cb)
    _, rwy_arr, rwy_dep, ly_do_rwy, den, di, canh_bao = tot
    ly_do_rwy += "; khong co du lieu gio ngay 21/12/2026 nen day la GIA DINH"
    if lech_goc(rw["hdg"][rwy_arr], rw["hdg"][rwy_dep]) >= 90.0:
        ly_do_rwy += (f" — CANH BAO: {rwy_arr[2:]} (den) va {rwy_dep[2:]} (di) la "
                      f"hai huong NGUOC NHAU, khong phai cau hinh khai thac thuc "
                      f"te; khong co to hop cung chieu nao dung duoc chuoi cho ca "
                      f"hai pha. So xung dot cua san nay bi thoi phong")
    return {"icao": icao, "lop": list(t.lop), "rwy_arr": rwy_arr, "rwy_dep": rwy_dep,
            "ly_do_rwy": ly_do_rwy, "nguong": rw["nguong"],
            "nguong_nguon": rw["nguon"], "hdg": rw["hdg"], "dai": rw["dai"],
            "alt_nguong": alt_nguong,
            "den": den, "di": di, "canh_bao": canh_bao[:40],
            "thr_arr": rw["nguong"][rwy_arr], "thr_dep": rw["nguong"][rwy_dep]}


def hoan_thien_chuoi(ch: dict, loai: str, chieu: str, thr, hdg_thr: float,
                     cao_dat_ft: float, dai_chc_m: float | None = None,
                     alt_rw: float | None = None, rwy_ten: str = "") -> dict | None:
    """Dien muc tieu do cao/toc do cho mot chuoi + mot loai tau, tra ban sao."""
    import copy
    diem = copy.deepcopy(ch["diem"])
    gd = RULES["do_cao_toc_do_xuat_hien"]
    if chieu == "ARR":
        v_td, ng_v = v_tiep_can(loai)
        alt0 = float(gd["den"]["cao_do_ft"])
        # Ha cao do xuat hien neu bien tren AIP cua fix dau tien doi doc hon gh.
        gh = gd["den"]["ha_neu_qua_doc_ft_per_nm"]
        d_nm = 0.0
        for i in range(1, len(diem)):
            d_nm += hav_m((diem[i - 1]["lat"], diem[i - 1]["lon"]),
                          (diem[i]["lat"], diem[i]["lon"])) / NM_M
            if diem[i]["upper_ft"] is not None:
                if d_nm > 0 and (alt0 - diem[i]["upper_ft"]) / d_nm > gh:
                    alt0 = math.floor((diem[i]["upper_ft"] + gh * d_nm) / 100) * 100
                break
        ap_dung_chinh_sach(diem, float(gd["den"]["toc_do_kt"]))
        # Do cao xuat hien phai KHONG THAP HON muc tieu cua diem co rang buoc
        # dau tien, neu khong doan noi suy tu diem xuat hien toi do se LEO —
        # bay da gap o VVDB: BQ/BEKLI/KAGMA khong co rang buoc nao, DOXIG
        # `+FL120` cho muc tieu 12.328 ft (bien duoi + du tru) > 12.000 ft.
        dau_rb = next((d["alt_ft"] for d in diem if d.get("alt_ft") is not None), None)
        if dau_rb is not None and dau_rb > alt0:
            alt0 = float(dau_rb)
        # MAPT cua tiep can khong chinh xac nam TRUOC nguong va o cao do toi
        # thieu (VVDB: DB556 @771 m = 2.530 ft, con cach nguong 2,4 NM). Cat tai
        # MAPT roi noi thang xuong diem chay xa lam doan cuoi doc 767 ft/NM —
        # tau khong ha duoc. Chen diem NGUONG o cao do san bay + 50 ft (TCH
        # tieu chuan ICAO) de doan cuoi con ~3,4 do.
        cuoi = diem[-1]
        d_thr = hav_m((cuoi["lat"], cuoi["lon"]), thr)
        phia_truoc = lech_goc(brg((cuoi["lat"], cuoi["lon"]), thr), hdg_thr) < 60.0
        if d_thr > 200.0 and phia_truoc:
            d_nm = d_thr / NM_M
            # Thu tu uu tien cho CAO DO tai nguong — tri so CONG BO truoc, suy
            # dien sau cung. Lay `cao_dat_ft + 50` lam lua chon duy nhat la SAI:
            # airports.dat khong co VVDH/VVDL/VVRG/VVTX/VVVD nen tra ve 0 ft,
            # VVDL (san cao 3.153 ft) bi dat nguong o 50 ft trong khi diem cong
            # bo lien truoc o 3.744 ft cach 2,01 NM -> doan cuoi doi 1.834 ft/NM,
            # tau qua nguong khi con 323 ft AGL. Do duoc tren mo phong that.
            # Hai ung vien doc lap, lay cai nao qua duoc PHEP DOI CHIEU.
            ung_vpa = ung_rw = None
            if cuoi.get("vpa_deg"):
                tch = (cuoi.get("tch_m") or 15.24) * 3.28084
                ung_vpa = (cuoi["alt_ft"]
                           - abs(math.tan(math.radians(cuoi["vpa_deg"])))
                           * d_nm * 6076.12 + tch)
            if alt_rw is not None:
                ung_rw = float(alt_rw)
            # Tri so CONG BO tai fix `RW<so hieu>` KHONG phai luc nao cung la cao
            # do qua nguong: VVPQ `RNP Y/Z 28` ghi chang `TF RW28` o 320 m
            # (= 1.050 ft) trong khi san cao 23 ft — do la cao do LEN THANG cua
            # phuong thuc tiep can hut, gan vao chinh fix nguong theo quy uoc
            # ARINC, va khong phan biet duoc bang cau truc doan. Phai doi chieu
            # voi mot nguon doc lap truoc khi dung; lech > 300 ft thi bo.
            moc = (cao_dat_ft + 50.0) if cao_dat_ft > 0 else ung_vpa
            bo_rw = None
            if ung_rw is not None and moc is not None and abs(ung_rw - moc) > 300.0:
                bo_rw = (f"bo tri so cong bo tai RW{rwy_ten} ({ung_rw:.0f} ft): "
                         f"lech {abs(ung_rw - moc):.0f} ft so voi moc doi chieu "
                         f"{moc:.0f} ft — nhieu kha nang la cao do len thang cua "
                         f"phuong thuc tiep can hut")
                ung_rw = None
            alt_thr, ng_alt = None, None
            if ung_rw is not None:
                alt_thr = ung_rw
                ng_alt = (f"do cao CONG BO tai fix nguong RW{rwy_ten} cua mot IAP "
                          f"cung san, doi chieu voi moc {moc:.0f} ft"
                          if moc is not None else
                          f"do cao CONG BO tai fix nguong RW{rwy_ten}")
            elif ung_vpa is not None:
                alt_thr = ung_vpa
                ng_alt = (f"suy tu MAPT {cuoi['ten']} ({cuoi['alt_ft']:.0f} ft) theo "
                          f"GOC HA CONG BO {abs(cuoi['vpa_deg']):.1f} deg qua "
                          f"{d_nm:.2f} NM + TCH "
                          f"{(cuoi.get('tch_m') or 15.24) * 3.28084:.0f} ft")
            elif cao_dat_ft > 0:
                alt_thr = cao_dat_ft + 50.0
                ng_alt = "cao do san bay (airports.dat) + TCH 50 ft"
            if alt_thr is None:
                return None          # khong co nguon nao -> KHONG bia, bo chuyen
            diem.append({
                "ten": "NGUONG", "lat": thr[0], "lon": thr[1],
                "alt_ft": round(alt_thr), "spd_kt": None,
                "toa_do_nguon": "nguong duong CHC (hai nguon, xem duong_chc.nguong_nguon)",
                "alt_nguon": ng_alt, "can_xac_nhan": True,
                "ly_do": f"MAPT {cuoi['ten']} con cach nguong {d_nm:.2f} NM; "
                         f"chen diem nguong de doan cuoi khong qua doc"
                         + (f". {bo_rw}" if bo_rw else "")})
            # Do doc tinh toi MAT DUONG CHC tai diem chay xa, khong phai toi
            # nguong: tau con 1.600 m duong CHC de hoan tat viec ha. Do toi
            # nguong thoi thi QUA CHAT — VVTS co MAPT `TS510` o 377 ft cach
            # nguong 0,53 NM (do la muc toi thieu LNAV, nam TREN duong ha vi tu
            # do phi cong bay bang mat), cho 552 ft/NM va bo sach 352 chuyen den,
            # trong khi mo phong that da do duoc ca 22 chuyen deu cham banh.
            mat_chc = max(0.0, alt_thr - 50.0)
        else:
            # Chuoi da ket thuc ngay tai nguong. Do cao cong bo o do co the la
            # MUC GIAM TOI THIEU (MDA) chu khong phai cao do qua nguong: VVPB
            # `RNP Z 09` ghi MAPT `RW09` o 275 m (902 ft) trong khi san cao 48 ft
            # — tu do phi cong phai bay bang mat. Engine khong co "bay bang mat"
            # nen giu 902 ft tai nguong lam tau qua nguong o 848 ft tren mat
            # duong CHC (do duoc tren mo phong that). Ha ve cao do qua nguong
            # that khi biet cao do san bay, va ghi ro ly do.
            mat_chc = max(0.0, cao_dat_ft) if cao_dat_ft > 0 else None
            if (mat_chc is not None and cuoi.get("alt_ft") is not None
                    and cuoi["alt_ft"] > mat_chc + 50.0 + 200.0):
                cu = cuoi["alt_ft"]
                cuoi["alt_ft"] = mat_chc + 50.0
                cuoi["alt_nguon"] = (
                    f"ha tu tri so cong bo {cu:.0f} ft ve cao do san bay "
                    f"{mat_chc:.0f} ft + TCH 50 ft: tri so cong bo tai MAPT nam "
                    f"ngay tai nguong la MUC GIAM TOI THIEU, khong phai cao do "
                    f"qua nguong")
                cuoi["can_xac_nhan"] = True
        # MAPT nam GAN nguong cung la MUC GIAM TOI THIEU, khong phai do cao phai
        # bay. Da xu ly ca "MAPT dung tai nguong" (VVPB) o tren; day la ca MAPT
        # cach nguong duoi 1,5 NM: VVTS `TS510` o 377 ft cach nguong 0,53 NM, doi
        # 557 ft/NM de toi nguong — tau khong ha kip va 352 chuyen den bi bo. Ha
        # ve duong 3 do danh muc + TCH, cung cach da lam cho VVPB.
        if mat_chc is not None:
            for dd in diem:
                if not dd.get("alt_type") or dd.get("alt_ft") is None:
                    continue
                c_nm = hav_m((dd["lat"], dd["lon"]), thr) / NM_M
                if not (0.05 < c_nm <= 1.5):
                    continue
                danh_muc = (mat_chc + 50.0
                            + c_nm * 6076.12 * math.tan(math.radians(3.0)))
                if dd["alt_ft"] > danh_muc + 100.0:
                    cu = dd["alt_ft"]
                    dd["alt_ft"] = round(danh_muc)
                    dd["alt_nguon"] = (
                        f"ha tu tri so cong bo {cu:.0f} ft ve duong 3 do + TCH "
                        f"({danh_muc:.0f} ft tai {c_nm:.2f} NM): tri so cong bo "
                        f"tai MAPT gan nguong la MUC GIAM TOI THIEU, khong phai "
                        f"do cao phai bay")
                    dd["can_xac_nhan"] = True
        dien_do_cao(diem, alt0, cao_dat_ft)
        dien_toc_do_den(diem, thr, loai, v_td)
        kiem_don_dieu(diem, "xuong", f"{ch['mo_ta']} / {loai}")
        # Diem chay xa sau nguong: tau tiep dat THAT va dung han, khong bao gio
        # toi waypoint cuoi (hai bay cung luc, xem rules.quy_tac_bat_buoc).
        # Mat duong CHC (MSL) = cao do diem nguong tru TCH. Ghim 0 ft cho san
        # tren cao la sai: VVDL cao 3.153 ft, lenh xuong 0 ft bat tau bay xuyen
        # qua mat dat (engine khong co mo hinh dia hinh) thay vi dung lai tren
        # duong CHC.
        # CHUOI CHAY XA — nhieu moc giam toc, khong phai mot diem duy nhat.
        #
        # Ban truoc chi co MOT diem CHAYXA o +1.600 m voi 30 kt. Do duoc tren mo
        # phong that: tau bi engine XOA tai waypoint cuoi khi VAN DANG 139 kt va
        # 52 ft, cach CHAYXA 51-124 m — no chua he dung, chua he tiep dat. Dung
        # bay 4.1: "dat waypoint cuoi dung ngay diem cham banh thi tau bi xoa
        # truoc khi kip tiep dat". Mot moc 30 k) cach nguong 1.600 m la qua xa de
        # giam tu 139 kt, nen tau toi noi van nhanh roi bi xoa.
        #
        # Nay trai thanh bac thang tren tim duong CHC roi NOI them diem HY SINH
        # o cuoi: tau se dung han truoc khi toi diem do nen khong bao gio bi xoa.
        mat = mat_chc if mat_chc is not None else max(0.0, cao_dat_ft)
        q = dich(thr, hdg_thr, CU_LY_DIEM_HY_SINH_M)
        diem.append({
            "ten": "HYSINH", "lat": q[0], "lon": q[1], "alt_ft": mat,
            "spd_kt": diem[-1].get("spd_kt") or v_td,
            "toa_do_nguon": f"tinh tu nguong + {CU_LY_DIEM_HY_SINH_M:.0f} m tren tim CHC",
            "alt_nguon": "mat duong CHC", "spd_nguon": "giu toc do cham banh",
            "can_xac_nhan": True,
            "ly_do": "diem HY SINH de tau khong bi engine xoa ngay tai nguong; "
                     "pha chay xa va pha lan dieu khien bang MOVE, khong qua day"})
        xa = (q[0], q[1])
        # PHEP KIEM CUOI CUNG — ap cho MOI chuoi den, du co chen diem nguong hay
        # khong: tu diem CONG BO cuoi cung toi mat duong CHC phai <= 400 ft/NM.
        cb_cuoi = next((d for d in reversed(diem)
                        if d.get("alt_type") and d.get("alt_ft") is not None), None)
        if cb_cuoi is not None:
            d_het = hav_m((cb_cuoi["lat"], cb_cuoi["lon"]), (xa[0], xa[1])) / NM_M
            doc = (cb_cuoi["alt_ft"] - mat) / max(d_het, 0.01)
            if doc > 400.0:
                raise SystemExit(
                    f"[LOI] {ch['mo_ta']} / {loai}: tu {cb_cuoi['ten']} "
                    f"({cb_cuoi['alt_ft']:.0f} ft) toi mat duong CHC ({mat:.0f} ft) "
                    f"qua {d_het:.2f} NM doi {doc:.0f} ft/NM — tau khong ha kip.")
        xh = {"lat": diem[0]["lat"], "lon": diem[0]["lon"],
              "hdg_deg": round(brg((diem[0]["lat"], diem[0]["lon"]),
                                   (diem[1]["lat"], diem[1]["lon"])), 1),
              "alt_ft": alt0,
              "spd_kt": min(float(gd["den"]["toc_do_kt"]), diem[0]["spd_kt"]),
              "ghi_chu": f"tai {diem[0]['ten']}; toc do cham banh {v_td:.0f} kt ({ng_v})"}
        bay = diem[1:]
    else:
        v_cc, ng_v = v_cat_canh(loai)
        nhom = nhom_nhieu_dong(loai)
        cl = float(RULES["do_cao_toc_do_xuat_hien"]["di"]["cu_ly_roi_dat_m"].get(nhom, 2000))
        ghi_cl = ""
        # Cu ly chay da theo nhom tau co the DAI HON duong CHC: VVCS dai 1.829 m
        # trong khi MEDIUM la 2.000 m -> diem roi dat roi ra NGOAI duong CHC. Kep
        # ve 85 % chieu dai cong bo (chua TODA/khu bao hiem, nen day la can duoi
        # an toan chu khong phai cu ly chay da that).
        if dai_chc_m and cl > 0.85 * dai_chc_m:
            cl = round(0.85 * dai_chc_m)
            ghi_cl = (f"; kep ve 85 % chieu dai CHC cong bo {dai_chc_m:.0f} m "
                      f"(cu ly chay da {nhom} vuot duong CHC)")
        rd = dich(thr, hdg_thr, float(cl))
        ap_dung_chinh_sach(diem)
        # Diem cuoi SID thuong KHONG co rang buoc (chuyen tiep sang duong bay).
        # Dat moc cuoi = muc tieu cuoi cung DA BIET, neu khong noi suy se KEO TAU
        # XUONG — do duoc o VVNB: IKOLU +FL160 (16.300 ft) roi NAH khong rang
        # buoc bi keo ve 10.000 ft, tuc tut 6.300 ft ngay sau khi leo.
        biet_cuoi = next((d["alt_ft"] for d in reversed(diem)
                          if d.get("alt_ft") is not None), None)
        dien_do_cao(diem, cao_dat_ft + 35.0,
                    biet_cuoi if biet_cuoi is not None else 10000.0)
        dien_toc_do_di(diem, v_cc)
        kiem_don_dieu(diem, "len", f"{ch['mo_ta']} / {loai}")
        xh = {"lat": rd[0], "lon": rd[1], "hdg_deg": hdg_thr, "alt_ft": 0.0,
              "spd_kt": 0.0,
              "ghi_chu": f"diem roi dat {cl:.0f} m tu nguong ({nhom}); "
                         f"toc do cat canh {v_cc:.0f} kt ({ng_v}){ghi_cl}",
              "v_cat_canh": v_cc}
        bay = diem
    if any(d.get("alt_ft") is None or d.get("spd_kt") is None for d in bay):
        return None
    return {"xuat_hien": xh, "diem_bay": bay}


_DAI_THAN_CACHE: dict[str, float] = {}


def dai_than_m(loai: str) -> float:
    """Chieu dai than tau (m) tu bang `AIRCRAFT_LENGTH_M` cua `_gen_kb5_1hour.py`.

    Doc bang AST chu khong `import` — tep do KHONG co `if __name__ == '__main__'`
    nen import thang se sinh 61 tep rac (bay o muc 4.5 cua huong dan).
    """
    if not _DAI_THAN_CACHE:
        import ast
        src = (HERE / "_gen_kb5_1hour.py").read_text(encoding="utf-8")
        for n in ast.parse(src).body:
            if (isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
                    and n.targets[0].id == "AIRCRAFT_LENGTH_M"):
                _DAI_THAN_CACHE.update(ast.literal_eval(n.value))
        _DAI_THAN_CACHE.setdefault("_mac_dinh", 45.0)
    return _DAI_THAN_CACHE.get(loai, _DAI_THAN_CACHE["_mac_dinh"])


def chuan_bi_lan(icao: str, rwy_dep: str, thr):
    """Do thi mat dat + ben do + diem cho cua duong CHC di. None neu khong du.

    Tra {'do_thi', 'ben': [...], 'nut_cho': int, 'tuyen': {ten_ben: (duong, dai)}}.
    Chi dung cho san co CA taxiway_centerlines lan gates, va mang duong lan phai
    cham duong CHC — xem `_khao_sat_mat_dat.py`.
    """
    try:
        import _do_thi_lan as DT
        import _pha_lan as PL
    except ImportError:
        sys.path.insert(0, str(HERE))
        import _do_thi_lan as DT
        import _pha_lan as PL
    if not (DT.LAYOUT / icao / "taxiway_centerlines.geojson").exists():
        return None, f"{icao}: khong co taxiway_centerlines.geojson"
    ben = DT.doc_ben(icao)
    if not ben:
        return None, f"{icao}: khong co ben do (gates.geojson)"
    chc = DT.doc_duong_chc(icao)
    so = rwy_dep[2:]
    if so not in chc:
        return None, f"{icao}: khong co hinh hoc duong CHC {so}"
    g = DT.DoThiLan(icao)
    quanh = g.nut_quanh_tim_chc(*chc[so])
    if not quanh:
        return None, f"{icao}: mang duong lan khong cham duong CHC {so}"
    # Diem cho = nut tren tim duong CHC GAN NGUONG NHAT. Lay nut bat ky tren tim
    # thi tau co the vao duong CHC o giua dai, bo mat phan chay da.
    pt = g.sang_met(*thr)
    nut_cho = min(quanh, key=lambda i: math.dist(g.nut[i], pt))
    tuyen = {}
    for b in ben:
        i, d0 = g.nut_gan(b["lat"], b["lon"])
        if d0 > 120.0:
            continue
        duong, dai = g.duong_di(i, nut_cho)
        if duong and len(duong) >= 3:
            tuyen[b["ten"]] = (duong, dai, i)
    if not tuyen:
        return None, f"{icao}: khong ben nao co duong lan toi {so}"
    return {"do_thi": g, "PL": PL, "ben": ben, "nut_cho": nut_cho,
            "tuyen": tuyen, "cu_ly_nguong_m": math.dist(g.nut[nut_cho], pt)}, None


def chuan_bi_lan_den(lan: dict, icao: str, rwy_arr: str, thr_arr):
    """Bo sung cho pha lan CHIEU DEN: tuyen tu LOI RA ve tung ben do.

    Loi ra = nut tren mang duong lan gan tim duong CHC nhat o cu ly
    `CU_LY_LOI_RA_M` sau nguong — day la cu ly thoat ly dien hinh cua tau thuong
    mai, GIA DINH vi ho so khong ghi vi tri loi ra nhanh cho cac san nay.
    """
    import _do_thi_lan as DT
    g = lan["do_thi"]
    chc = DT.doc_duong_chc(icao)
    so = rwy_arr[2:]
    if so not in chc:
        return None, f"{icao}: khong co hinh hoc duong CHC den {so}"
    t1, t2 = chc[so]
    hdg = brg(t1, t2)
    diem_ra = dich(thr_arr, hdg, CU_LY_LOI_RA_M)
    p_ra = g.sang_met(*diem_ra)
    quanh = g.nut_quanh_tim_chc(t1, t2, trong_m=60.0)
    if not quanh:
        return None, f"{icao}: mang duong lan khong cham duong CHC den {so}"
    nut_ra = min(quanh, key=lambda i: math.dist(g.nut[i], p_ra))
    # Tap canh ma MOI tuyen DI dung — phat trong so khi dinh tuyen chuyen DEN de
    # tach hai luong sang duong lan khac nhau. 133/140 moc vi pham phan cach mat
    # dat do duoc o VVDN la cap ARR-DEP DOI DAU tren cung duong lan.
    canh_di = set()
    for duong_di_, _d, _i in lan["tuyen"].values():
        for a, b in zip(duong_di_, duong_di_[1:]):
            canh_di.add(frozenset((a, b)))
    tuyen_ve = {}
    for b in lan["ben"]:
        i, d0 = g.nut_gan(b["lat"], b["lon"])
        if d0 > 120.0:
            continue
        duong, dai = g.duong_di(nut_ra, i, phat=canh_di)
        if duong and len(duong) >= 3:
            tuyen_ve[b["ten"]] = (duong, dai)
    if not tuyen_ve:
        return None, f"{icao}: khong co duong tu loi ra ve ben nao"
    return {"nut_ra": nut_ra, "hdg_chc": hdg, "tuyen_ve": tuyen_ve,
            "so_canh_di_bi_phat": len(canh_di),
            "cu_ly_loi_ra_m": CU_LY_LOI_RA_M,
            "lech_loi_ra_m": math.dist(g.nut[nut_ra], p_ra)}, None


def cao_dat_ft(icao: str) -> tuple[float, str]:
    """Cao do san bay (ft) tu airports.dat (cot cuoi)."""
    for ln in NAVDATA.read_text(encoding="latin-1").splitlines():
        p = [x.strip() for x in ln.split(",")]
        if p and p[0] == icao and len(p) >= 8 and p[7]:
            try:
                return float(p[7]), "airports.dat (navdata)"
            except ValueError:
                pass
    return 0.0, "khong co trong airports.dat, dung 0 ft (can_xac_nhan)"


def chon_chuoi(ch_list, thr, doi_tac, chi_so: int):
    """Chon chuoi co huong khop nhat voi san bay doi tac; khong biet -> vong tron."""
    if not ch_list:
        return None, None
    if doi_tac is None:
        return ch_list[chi_so % len(ch_list)], "vong tron (khong co toa do san doi tac)"
    muc = brg(thr, doi_tac)
    tot, best = None, 1e9
    for ch in ch_list:
        d = ch["diem"]
        moc = ((d[0]["lat"], d[0]["lon"]) if ch.get("_chieu") == "ARR"
               else (d[-1]["lat"], d[-1]["lon"]))
        e = lech_goc(brg(thr, moc), muc)
        if e < best:
            tot, best = ch, e
    return tot, f"lech {best:.0f} deg so voi phuong vi {muc:.0f} deg toi san doi tac"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--san", nargs="*", default=None)
    ap.add_argument("--cua-so", default=None, help="HH:MM-HH:MM, chi giu chuyen trong khung")
    ap.add_argument("--pha-lan", action="store_true",
                    help="Them pha lan tu ben do ra diem cho cho chuyen DI "
                         "(chi san co so do mat dat dung duoc)")
    ap.add_argument("--pha-lan-den", action="store_true",
                    help="CHUA DUNG DUOC. Them pha lan chieu den (chay xa + ve "
                         "ben). Co che da chay dung: hieu chuan moc qua nguong, "
                         "DELRTE roi MOVE tu dung trang thai da do, vet bam tim "
                         "mat duong. Nhung LAP LICH chua giai duoc xung dot: ca "
                         "141 chuyen den dung MOT nut loi ra va ca 141 chuyen di "
                         "hoi tu ve MOT nut cho tren mang duong lan vo huong, "
                         "nen moi cach noi tiep hoa deu tao nut that. Do duoc o "
                         "VVDN: khong giai 140 moc vi pham, chen dung giua tuyen "
                         "1.424, giu tai loi ra 4.523. Can dinh tuyen theo DAT "
                         "CHO (khoa nut/canh theo cua so thoi gian) va du lieu "
                         "loi ra nhanh / nhieu vi tri cho.")
    ns = ap.parse_args()

    fpl = doc_fpl()
    apt = san_bay_doi_tac()
    RA_DIR.mkdir(exist_ok=True)

    co_ptb = {f[:-5] for f in os.listdir(PTB_DIR / "base" / "AIRAC-2026-10-29")}
    theo_san: dict[str, list[dict]] = defaultdict(list)
    huy = sum(1 for r in fpl if r["trang_thai"] == "CNL")
    for r in fpl:
        if r["trang_thai"] == "CNL":
            continue
        for ic, chieu in ((r["tu"], "DEP"), (r["den"], "ARR")):
            if ic not in co_ptb:
                continue
            t_that = giay(r["atd"] if chieu == "DEP" else r["ata"])
            t_kh = giay(r["etd"] if chieu == "DEP" else r["eta"])
            theo_san[ic].append({
                **r, "chieu": chieu,
                "t": t_that if t_that is not None else t_kh,
                "gio_ke_hoach": t_that is None,
                "doi_tac": r["den"] if chieu == "DEP" else r["tu"]})

    chon = sorted(ns.san) if ns.san else sorted(theo_san)
    cs = None
    if ns.cua_so:
        a, b = ns.cua_so.split("-")
        cs = (int(a[:2]) * 3600 + int(a[3:5]) * 60, int(b[:2]) * 3600 + int(b[3:5]) * 60)

    tong = {"san": 0, "chuyen": 0, "bo": 0, "lenh": 0}
    tomtat = []
    for icao in chon:
        # Chuyen DI xep TRUOC chuyen DEN: chuyen DI buoc phai toi diem cho dung
        # vao ATD nen khong co du dia doi thoi gian, con chuyen DEN thi co (du an
        # khong mo hinh hoa moc vao ben). Giai xung dot mat dat vi vay phai chen
        # dung cho vao chuyen DEN, nen chuyen DI can duoc xep lich truoc.
        # Thu tu phat lenh trong tep khong doi vi `dong` duoc sap theo moc thoi
        # gian o cuoi.
        ds = sorted(theo_san.get(icao, []),
                    key=lambda r: (r["chieu"] == "ARR",
                                   r["t"] if r["t"] is not None else 0,
                                   r["callsign"]))
        if cs:
            ds = [r for r in ds if r["t"] is not None and cs[0] <= r["t"] < cs[1]]
        if not ds:
            continue
        info = dung_chuoi(icao)
        if info.get("loi"):
            tomtat.append({"icao": icao, "bo_toan_bo": info["loi"], "so_chuyen": len(ds)})
            print(f"{icao}: BO TOAN BO — {info['loi']} ({len(ds)} chuyen)")
            continue
        for c in info["den"]:
            c["_chieu"] = "ARR"
        for c in info["di"]:
            c["_chieu"] = "DEP"
        elev, elev_ng = cao_dat_ft(icao)

        lan, lan_loi = (chuan_bi_lan(icao, info["rwy_dep"], info["thr_dep"])
                        if ns.pha_lan else (None, "khong bat --pha-lan"))
        if ns.pha_lan and lan is None:
            print(f"   [pha lan] {lan_loi}")
        # Pha lan CHIEU DEN can them tep hieu chuan (buoc 3). Khong co thi bo
        # qua chieu den chu khong doan moc cham banh.
        lan_den, calib = None, None
        if lan and ns.pha_lan_den:
            f_cal = RA_DIR / f"HIEUCHUAN-{icao}.json"
            if f_cal.exists():
                calib = json.loads(f_cal.read_text(encoding="utf-8"))["to_hop"]
                lan_den, loi_den = chuan_bi_lan_den(
                    lan, icao, info["rwy_arr"], info["thr_arr"])
                if lan_den is None:
                    print(f"   [pha lan den] {loi_den}")
            else:
                print(f"   [pha lan den] chua co HIEUCHUAN-{icao}.json — chay "
                      f"_hieu_chuan_den.py truoc; bo qua chieu den")
        vet_lan: dict[str, list] = {}       # acid -> [(t_abs, x, y)] de soat phan cach
        cho_ban: dict[str, float] = {}      # acid -> thoi diem toi diem cho
        chiem: dict[int, list] = {}         # giay -> [(acid, x, y)] da xep lich
        dai_tau_da: dict[str, float] = {}

        dong, chuyen, bo = [], [], []
        dem_arr = dem_dep = 0
        # Mot callsign co the bay NHIEU luot trong ngay qua cung mot san (VVRG:
        # VNC919 bay 6 luot = 3 vong). Moi luot la mot tau rieng trong mo phong,
        # nen acid phai DUY NHAT — neu khong lenh CRE thu hai bi engine tu choi
        # va bang ke hoach dem thua so tau.
        lan_so: dict[str, int] = {}
        for r in ds:
            loai, ghi_loai = giai_loai(r["loai_fpl"])
            if loai is None:
                bo.append({"callsign": r["callsign"], "chieu": r["chieu"],
                           "loai_fpl": r["loai_fpl"], "t": r["t"], **ghi_loai})
                continue
            if r["t"] is None:
                bo.append({"callsign": r["callsign"], "chieu": r["chieu"],
                           "ly_do": "khong co ca gio thuc te lan gio ke hoach"})
                continue
            nhom = info["den"] if r["chieu"] == "ARR" else info["di"]
            thr = info["thr_arr"] if r["chieu"] == "ARR" else info["thr_dep"]
            rwy = info["rwy_arr"] if r["chieu"] == "ARR" else info["rwy_dep"]
            i_vong = dem_arr if r["chieu"] == "ARR" else dem_dep
            ch, ghi_chon = chon_chuoi(nhom, thr, apt.get(r["doi_tac"]), i_vong)
            if ch is None:
                bo.append({"callsign": r["callsign"], "chieu": r["chieu"],
                           "ly_do": f"khong co chuoi {r['chieu']} dung duoc cho {rwy}"})
                continue
            try:
                hc = hoan_thien_chuoi(ch, loai, r["chieu"], thr, info["hdg"][rwy],
                                      elev, info["dai"].get(rwy),
                                      info["alt_nguong"].get(rwy), rwy[2:])
            except SystemExit as e:
                bo.append({"callsign": r["callsign"], "chieu": r["chieu"], "ly_do": str(e)})
                continue
            if hc is None:
                bo.append({"callsign": r["callsign"], "chieu": r["chieu"],
                           "ly_do": "con diem thieu do cao hoac toc do sau khi dien"})
                continue
            if r["chieu"] == "ARR":
                dem_arr += 1
            else:
                dem_dep += 1

            lan_so[r["callsign"]] = lan_so.get(r["callsign"], 0) + 1
            acid = (r["callsign"] if lan_so[r["callsign"]] == 1
                    else f"{r['callsign']}X{lan_so[r['callsign']]}")
            xh, bay = hc["xuat_hien"], hc["diem_bay"]
            ghi_lan = None
            if r["chieu"] == "ARR":
                tt = 0.0
                for i in range(len(bay)):
                    a = ((xh["lat"], xh["lon"]) if i == 0
                         else (bay[i - 1]["lat"], bay[i - 1]["lon"]))
                    v = xh["spd_kt"] if i == 0 else (bay[i - 1]["spd_kt"] or 200.0)
                    tt += hav_m(a, (bay[i]["lat"], bay[i]["lon"])) / NM_M / max(v, 30.0) * 3600.0
                t0 = r["t"] - tt
                kep = t0 < 0
                t0 = max(0.0, t0)
                dong.append(f"{fmt_t(t0)}># {acid} ARR {icao} {rwy[2:]} | {ch['mo_ta']}")
                dong.append(f"{fmt_t(t0)}>CRE {acid},{loai},{xh['lat']:.6f},{xh['lon']:.6f},"
                            f"{xh['hdg_deg']:.1f},{xh['alt_ft']:.0f},{xh['spd_kt']:.0f}")
                for d in bay:
                    dong.append(f"{fmt_t(t0 + 1)}>{acid} ADDWPT {d['lat']:.6f},{d['lon']:.6f},"
                                f"{d['alt_ft']:.0f},{d['spd_kt']:.0f}")
                dong.append(f"{fmt_t(t0 + 1)}>{acid} LNAV ON")
                dong.append(f"{fmt_t(t0 + 1)}>{acid} VNAV ON")
                # --- pha chay xa + lan ve ben, dung moc DA HIEU CHUAN
                if lan_den and calib:
                    hc = calib.get(f"{ch['mo_ta']}||{loai}")
                    if hc:
                        G, PL = lan["do_thi"], lan["PL"]
                        tens = sorted(lan_den["tuyen_ve"])
                        ten_ben = tens[(dem_arr - 1) % len(tens)]
                        duong_ve, dai_ve = lan_den["tuyen_ve"][ten_ben]
                        # Chay xa: bat dau DUNG tai mau da hieu chuan, DUNG toc do
                        # that -> khong co cu keo nao khi chuyen giao.
                        p0 = G.sang_met(hc["lat"], hc["lon"])
                        xa = PL.mau_chay_xa(p0, hc["hdg_deg"],
                                            hc["gs_kt"] * PL.KT_MS,
                                            TOC_DO_THOAT_LY_KT * PL.KT_MS)
                        # Noi tu cuoi chay xa vao nut loi ra roi ve ben
                        dv = [(xa[-1][1], xa[-1][2])] + [G.nut[k] for k in duong_ve]
                        vv = PL.ho_so_toc_do(dv, PL.TOC_DO_LAN_KT * PL.KT_MS,
                                             PL.TOC_DO_BEN_KT * PL.KT_MS,
                                             PL.GIA_TOC_MPS2,
                                             PL.GIA_TOC_NGANG_G * 9.80665)
                        vv[0] = TOC_DO_THOAT_LY_KT * PL.KT_MS
                        mv = PL.mau_theo_nhip(dv, vv, PL.NHIP_MOVE_S)
                        mau = PL.noi_chay_xa_va_lan(xa, mv)
                        t_cham = t0 + hc["dt_s"]
                        PL.ghi_chiem(chiem, acid, mau, t_cham)
                        dai_tau_da[acid] = dai_than_m(loai)
                        dong.append(f"{fmt_t(t_cham)}>DELRTE {acid}")
                        dong += PL.chuoi_move(acid, mau, G, t_cham,
                                              hc["alt_ft"], fmt_t)
                        vet_lan[acid] = [(t_cham + t, x, y)
                                         for t, x, y, _h, _v in mau]
                        ghi_lan = {
                            "ben": ten_ben, "cu_ly_lan_m": round(dai_ve, 1),
                            "cu_ly_chay_xa_m": round(
                                math.dist(p0, (xa[-1][1], xa[-1][2])), 1),
                            "thoi_gian_lan_s": round(PL.thoi_gian_lan(mau), 1),
                            "so_lenh_move": len(mau),
                            "t_qua_nguong_s": round(t_cham, 1),
                            "hieu_chuan": {k: hc[k] for k in
                                           ("dt_s", "gs_kt", "cu_ly_toi_nguong_m")},
                            "can_xac_nhan": True,
                            "ly_do": "ben do phan bo vong tron; cu ly loi ra "
                                     f"{CU_LY_LOI_RA_M:.0f} m la gia dinh (ho so "
                                     "khong danh dau loi ra nhanh)"}
            else:
                t0 = float(r["t"])
                kep, tt = False, 0.0
                dong.append(f"{fmt_t(t0)}># {acid} DEP {icao} {rwy[2:]} | {ch['mo_ta']}")
                ghi_lan = None
                if lan:
                    # Ben do phan bo VONG TRON theo thu tu chuyen (seed co dinh
                    # trong rules) — ke hoach bay khong ghi so hieu ben do.
                    tens = sorted(lan["tuyen"])
                    ten_ben = tens[(dem_dep - 1) % len(tens)]
                    duong, dai_tuyen, _i0 = lan["tuyen"][ten_ben]
                    G, PL = lan["do_thi"], lan["PL"]
                    dm = [G.nut[k] for k in duong]
                    # HANG CHO TAI DIEM CHO. Moi chuyen DI deu ket thuc tai CUNG
                    # MOT nut cho, nen hai tau co ATD trung nhau den tung giay se
                    # dung chong len nhau — do duoc o VVTS: MAS751 va VJC809 cach
                    # 0 m. `MOVE` vo hieu hoa plugin tranh va cham nen khong ai
                    # nhuong ai. Tau toi sau dung LUI LAI doc tuyen, dung nhu hang
                    # cho that; moi vi tri cho cach nhau >= phan cach yeu cau.
                    thu_tu = sum(1 for tt in cho_ban.values()
                                 if abs(tt - t0) < PHAN_CACH_CHO_S)
                    if thu_tu:
                        # Lui DU: vong lap phai tru TRUOC roi moi xet tiep, neu
                        # dung khi doan cuoi >= phan con lai thi tau van thieu toi
                        # mot doan — do duoc 58 m / yeu cau 62 m.
                        lui = thu_tu * (dai_than_m(loai) + 20.0) * 1.2
                        while len(dm) > 3 and lui > 0.0:
                            lui -= math.dist(dm[-1], dm[-2])
                            dm = dm[:-1]
                    cho_ban[acid] = t0
                    vd = PL.ho_so_toc_do(dm, PL.TOC_DO_LAN_KT * PL.KT_MS,
                                         PL.TOC_DO_BEN_KT * PL.KT_MS,
                                         PL.GIA_TOC_MPS2,
                                         PL.GIA_TOC_NGANG_G * 9.80665)
                    mau = PL.mau_theo_nhip(dm, vd, PL.NHIP_MOVE_S)
                    # Day lui thoi diem roi ben de TOI DIEM CHO dung vao ATD.
                    # KHONG duoc kep ve 0 khi `t0 - t_lan` am: kep lam MOI tau co
                    # ATD som deu roi ben luc 0 va do do TOI DIEM CHO CUNG MOT
                    # LUC — do duoc o VVTS, HVN1404 va SPQ1955 cham nhau 0 m tai
                    # diem cho. Thay vi kep, CAT BO phan dau chuoi lan: tau xuat
                    # hien giua chung tuyen, dung cho no le ra da toi vao thoi
                    # diem 0. Dung cach huong dan chi: bu vao moc di qua diem vao
                    # chu khong bu vao thoi diem tao tau.
                    t_ben = t0 - PL.thoi_gian_lan(mau)
                    cat_dau = 0
                    if t_ben < 0.0:
                        while (cat_dau < len(mau) - 2
                               and t_ben + mau[cat_dau][0] < 0.0):
                            cat_dau += 1
                        g0 = mau[cat_dau][0]
                        mau = [(t - g0, x, y, h, v)
                               for t, x, y, h, v in mau[cat_dau:]]
                    t_lan = PL.thoi_gian_lan(mau)
                    t_ben = max(0.0, t0 - t_lan)
                    la0, lo0 = G.sang_do(mau[0][1], mau[0][2])
                    dong.append(f"{fmt_t(t_ben)}>CRE {acid},{loai},{la0:.7f},"
                                f"{lo0:.7f},{mau[0][3]:.1f},0,0")
                    dong += PL.chuoi_move(acid, mau, G, t_ben, 0.0, fmt_t)
                    vet_lan[acid] = [(t_ben + t, x, y) for t, x, y, _h, _v in mau]
                    PL.ghi_chiem(chiem, acid, mau, t_ben)
                    dai_tau_da[acid] = dai_than_m(loai)
                    ghi_lan = {"ben": ten_ben, "cu_ly_lan_m": round(dai_tuyen, 1),
                               "thoi_gian_lan_s": round(t_lan, 1),
                               "so_lenh_move": len(mau),
                               "t_roi_ben_s": round(t_ben, 1),
                               "cat_dau_mau": cat_dau,
                               "thu_tu_hang_cho": thu_tu,
                               "can_xac_nhan": True,
                               "ly_do": "ben do phan bo vong tron (ke hoach bay "
                                        "khong ghi so hieu ben); toc do lan la "
                                        "gia dinh, xem _pha_lan.py"}
                else:
                    dong.append(f"{fmt_t(t0)}>CRE {acid},{loai},{xh['lat']:.6f},"
                                f"{xh['lon']:.6f},{xh['hdg_deg']:.1f},0,0")
                dong.append(f"{fmt_t(t0 + 1)}>{acid} SPD {xh['v_cat_canh']:.0f}")
                for d in bay:
                    dong.append(f"{fmt_t(t0 + 1)}>{acid} ADDWPT {d['lat']:.6f},{d['lon']:.6f},"
                                f"{d['alt_ft']:.0f},{d['spd_kt']:.0f}")
                dong.append(f"{fmt_t(t0 + 1)}>{acid} LNAV ON")
                dong.append(f"{fmt_t(t0 + 21)}>{acid} VNAV ON")

            chuyen.append({
                "callsign": acid, "callsign_goc": r["callsign"],
                "luot_thu": lan_so[r["callsign"]],
                "chieu": r["chieu"], "loai_fpl": r["loai_fpl"],
                "loai": loai, "anh_xa_loai": ghi_loai or None,
                "tu": r["tu"], "den": r["den"], "doi_tac": r["doi_tac"],
                "gio_ke_hoach": r["gio_ke_hoach"], "t_moc_s": r["t"],
                "t_xuat_hien_s": round(t0, 1), "t_bay_uoc_tinh_s": round(tt, 1),
                "kep_ve_0": kep, "duong_chc": rwy[2:], "ptb": ch["ptb"],
                "mo_ta_ptb": ch["mo_ta"], "chon_ptb": ghi_chon,
                "khop_toa_do": ch.get("khop_toa_do"), "so_diem": len(bay),
                "diem_can_xac_nhan": sum(1 for d in bay if d.get("can_xac_nhan")),
                "pha_lan": ghi_lan if r["chieu"] == "DEP" else None,
            })

        if not chuyen:
            tomtat.append({"icao": icao, "bo_toan_bo": "khong chuyen nao sinh duoc",
                           "so_chuyen": len(ds), "bo": bo[:5],
                           "canh_bao": info["canh_bao"]})
            print(f"{icao}: 0/{len(ds)} chuyen — xem TOMTAT.json")
            continue

        # Soat phan cach MAT DAT. `MOVE` vo hieu hoa plugin tranh va cham
        # (`surfacetaxi.py` co y khong can thiep vao tau dang dieu khien bang
        # MOVE, dong 201-212) nen neu ca hai tau deu lan thi KHONG AI NHUONG AI —
        # day la phep soat duy nhat bat duoc loi do. Yeu cau = nua tong chieu dai
        # hai tau + 20 m (muc 4.2 cua huong dan).
        soat_lan = None
        if vet_lan:
            dai_tau = {c["callsign"]: dai_than_m(c["loai"]) for c in chuyen}
            soat_lan = lan["PL"].soat_phan_cach(vet_lan, dai_tau)
            gn = soat_lan["gan_nhat"]
            print(f"   [pha lan] {len(vet_lan)} tau lan, soat "
                  f"{soat_lan['so_cap_da_soat']} cap-giay; "
                  + (f"gan nhat {gn['cu_ly_m']:.0f} m (yeu cau {gn['yeu_cau_m']:.0f} m) "
                     f"luc {gn['t_s'] // 3600:02.0f}:{gn['t_s'] % 3600 // 60:02.0f} "
                     f"giua {gn['a']} va {gn['b']}" if gn else "khong cap nao cung luc")
                  + f"; {len(soat_lan['vi_pham'])} moc vi pham")

        dong.sort(key=lambda s: s.split(">")[0])
        dau = [f"00:00:00.000># {RULES['ten_kich_ban']} {icao} — ke hoach bay 21/12/2026, GIO KHAI THAC THAT",
               f"00:00:00.000># Nguon PTB: {', '.join(info['lop'])}; chinh sach bien {CHINH_SACH} {json.dumps(THAM_SO)}",
               f"00:00:00.000># Duong CHC: ARR {info['rwy_arr'][2:]} / DEP {info['rwy_dep'][2:]} — {info['ly_do_rwy']}",
               "00:00:00.000># t=0 ung voi 00:00:00 UTC ngay 21/12/2026",
               "00:00:00.000>DTMULT 1",
               "00:00:00.000>CDMETHOD STATEBASED",
               "00:00:00.000>RESO OFF"]
        ten = f"MANG-{icao}-21122026"
        scn = RA_DIR / f"{ten}.scn"
        if scn.exists():
            (HERE / "Backup").mkdir(exist_ok=True)
            (HERE / "Backup" / f"{scn.name}.bak").write_text(
                scn.read_text(encoding="utf-8"), encoding="utf-8")
        scn.write_text("\n".join(dau + dong) + "\n", encoding="utf-8", newline="\n")

        plan = {
            "_nguon": "sinh boi _gen_mang_21122026.py theo mang_21122026_rules.json",
            "ten": ten, "icao": icao, "ngay": RULES["ngay"], "lop_ptb": info["lop"],
            "chinh_sach_bien": CHINH_SACH, "tham_so": dict(THAM_SO),
            "duong_chc": {"arr": info["rwy_arr"][2:], "dep": info["rwy_dep"][2:],
                          "ly_do": info["ly_do_rwy"], "can_xac_nhan": True,
                          "nguong_nguon": info["nguong_nguon"]},
            "cao_do_san_bay_ft": elev, "cao_do_nguon": elev_ng,
            "so_chuoi_den": len(info["den"]), "so_chuoi_di": len(info["di"]),
            "canh_bao_chuoi": info["canh_bao"],
            "pha_lan_soat_phan_cach": soat_lan,
            "chuyen": chuyen, "bo_chuyen": bo,
            "tong": {"chuyen": len(chuyen),
                     "arr": sum(1 for c in chuyen if c["chieu"] == "ARR"),
                     "dep": sum(1 for c in chuyen if c["chieu"] == "DEP"),
                     "bo": len(bo), "lenh": len(dong),
                     "gio_ke_hoach": sum(1 for c in chuyen if c["gio_ke_hoach"]),
                     "kep_ve_0": sum(1 for c in chuyen if c["kep_ve_0"])},
        }
        (RA_DIR / f"{ten}.plan.json").write_text(
            json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")

        tong["san"] += 1
        tong["chuyen"] += len(chuyen)
        tong["bo"] += len(bo)
        tong["lenh"] += len(dong)
        tomtat.append({"icao": icao, **plan["tong"],
                       "rwy": f"{info['rwy_arr'][2:]}/{info['rwy_dep'][2:]}",
                       "chuoi_den": len(info["den"]), "chuoi_di": len(info["di"])})
        print(f"{icao}: {len(chuyen):4d} chuyen ({plan['tong']['arr']} ARR + "
              f"{plan['tong']['dep']} DEP), bo {len(bo):3d}, {len(dong):5d} lenh, "
              f"CHC {info['rwy_arr'][2:]}/{info['rwy_dep'][2:]}, "
              f"chuoi {len(info['den'])}den/{len(info['di'])}di")

    (RA_DIR / "TOMTAT.json").write_text(
        json.dumps({"ngay": RULES["ngay"], "tong": tong,
                    "chuyen_bi_huy_CNL": huy, "san_bay": tomtat},
                   ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n{tong['san']} san bay, {tong['chuyen']} chuyen, bo {tong['bo']}, "
          f"{tong['lenh']} lenh -> {RA_DIR.name}/")


if __name__ == "__main__":
    main()
