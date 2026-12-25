"""Trich TOA DO LO DIEM tu AIP AD 2 — co TU KIEM CHUNG bang cu ly/huong cong bo cua PTB.

VI SAO CAN
Bo PTB chuan (`FTS Server/data/ptb/base/<AIRAC>/<ICAO>.json`) co day du khong che do
cao/toc do nhung THIEU toa do cua nhieu lo diem. Do do khong dung duoc PTB: VVPB 0/15,
VVPC 2/21, VVCR 0/34, VVCI 2/30 phuong thuc tron ven. Toa do nam trong AIP AD 2, muc
"Cac lo diem RNP SID/STAR/IAP/Transition" (bang: STT | Ten lo diem | Toa do (WGS-84)).

TU KIEM CHUNG — day la phan quan trong
Khong chi trich roi tin. Moi chang trong PTB chuan deu CONG BO san `dist_nm` va
`course_true`. Sau khi co toa do hai dau chang, tinh lai cu ly + phuong vi roi doi
chieu. Toa do sai (hoac gan nham ten) se lam lech cu ly/huong ngay lap tuc.
Day la cung triet ly voi `nguong_chc_tu_aip.py`: KHONG doan, va neu khong kiem chung
duoc thi BAO `can_xac_nhan` chu khong lam ngo.

Doi chieu them: diem nao PTB chuan DA co toa do thi so sanh — hai nguon phai khop.

Dung:
  .venv/Scripts/python.exe "FTS Server/tools/lo_diem_tu_aip.py" VVVH
  .venv/Scripts/python.exe "FTS Server/tools/lo_diem_tu_aip.py" --tat-ca --out lo_diem.json
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
from pathlib import Path

try:
    import pdfplumber
except ImportError:
    sys.exit("[LOI] thieu pdfplumber. Cai: uv pip install pdfplumber")

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
PTB_DIR = REPO / "FTS Server" / "data" / "ptb" / "base"

AIP_DIR = Path(os.environ.get(
    "WEBFTS_AIP_DIR",
    r"D:\OneDrive - Tong cong ty Quan ly bay Viet Nam - Cong ty TNHH"
    r"\Coding\Code gốc\Dự án FTS\vietnam_ats_routes_pack"
    r"\Dữ liệu PTB + code\AIP all Airport"))

# "1 BAXIK 190001.5N1054133.7E"  /  "2 BIDUM 185019.6N 1054901.2E"
# Vi do va kinh do co the DINH LIEN nhau (khong co dau cach).
RE_DIEM = re.compile(
    r"^\s*(\d{1,3})\s+([A-Z][A-Z0-9]{2,6})\s+"
    r"(\d{6}(?:\.\d+)?)\s*([NS])\s*(\d{7}(?:\.\d+)?)\s*([EW])")

R_DAT = 6371008.8
M_MOI_NM = 1852.0


def dms(d, m, s, hemi) -> float:
    v = int(d) + int(m) / 60 + float(s) / 3600
    return -v if hemi in ("S", "W") else v


def _tach(chuoi: str, rong: int):
    return chuoi[:2], chuoi[2:4], chuoi[4:]


def doc_toa_do(lat_s, lat_h, lon_s, lon_h):
    la = dms(*_tach(lat_s, 2), lat_h)
    lo = dms(lon_s[:3], lon_s[3:5], lon_s[5:], lon_h)
    return la, lo


def cu_ly_m(a, b) -> float:
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = (math.sin((la2 - la1) / 2) ** 2
         + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2)
    return 2 * R_DAT * math.asin(math.sqrt(h))


def phuong_vi(a, b) -> float:
    la1, la2 = math.radians(a[0]), math.radians(b[0])
    dlo = math.radians(b[1] - a[1])
    y = math.sin(dlo) * math.cos(la2)
    x = math.cos(la1) * math.sin(la2) - math.sin(la1) * math.cos(la2) * math.cos(dlo)
    return (math.degrees(math.atan2(y, x)) + 360) % 360


def lech_goc(a, b) -> float:
    return abs((a - b + 180) % 360 - 180)


def trich_lo_diem(icao: str):
    """Doc bang lo diem tu AIP. Tra ve ({ten: (lat, lon)}, so_trang, canh_bao)."""
    f = AIP_DIR / f"VV-AD-2.{icao}-en.pdf"
    if not f.exists():
        return {}, [], [f"khong co {f.name}"]
    diem, trang, canh_bao = {}, [], []
    with pdfplumber.open(f) as pdf:
        for i, pg in enumerate(pdf.pages):
            t = pg.extract_text() or ""
            hits = [m for m in (RE_DIEM.match(ln) for ln in t.splitlines()) if m]
            if not hits:
                continue
            trang.append(i + 1)
            for m in hits:
                _, ten, la_s, la_h, lo_s, lo_h = m.groups()
                la, lo = doc_toa_do(la_s, la_h, lo_s, lo_h)
                if ten in diem and diem[ten] != (la, lo):
                    d = cu_ly_m(diem[ten], (la, lo))
                    if d > 50:
                        canh_bao.append(
                            f"diem {ten} xuat hien 2 lan voi toa do khac nhau ({d:,.0f} m)")
                    continue
                diem[ten] = (round(la, 7), round(lo, 7))
    return diem, trang, canh_bao


def _ptb_moi_nhat():
    lop = sorted(p.name for p in PTB_DIR.glob("AIRAC-*"))
    return PTB_DIR / lop[-1] if lop else None


def diem_kmz(icao: str) -> dict:
    """Lo diem lay tu hinh hoc KMZ chinh thuc — NGUON DOC LAP voi bang toa do AIP."""
    f = (REPO / "WebATM" / "static" / "data" / "vatm_kmz"
         / "procedures_by_airport" / f"vatm_procedures_{icao}.geojson")
    if not f.exists():
        return {}
    ra = {}
    for ft in json.loads(f.read_text(encoding="utf-8")).get("features", []):
        g = ft.get("geometry") or {}
        if g.get("type") != "Point":
            continue
        nm = str(ft.get("properties", {}).get("name") or "")
        m = re.fullmatch(r"(?:WP\s+)?([A-Z][A-Z0-9]{2,6})", nm.strip())
        if m:
            co = g["coordinates"]
            ra.setdefault(m.group(1), (round(co[1], 7), round(co[0], 7)))
    return ra


def _diem_chang_cong_bo(icao: str):
    """[(fix_truoc, fix_sau, dist_nm, course_true)] tu PTB chuan — de cham diem toa do."""
    lop = _ptb_moi_nhat()
    f = (lop / f"{icao}.json") if lop else None
    if not f or not f.exists():
        return []
    d = json.loads(f.read_text(encoding="utf-8"))
    ra = []
    for p in d.get("procedures", []):
        for s in p.get("segments", []):
            legs = s.get("legs", [])
            for k in range(1, len(legs)):
                a, b = legs[k - 1].get("fix"), legs[k].get("fix")
                if a and b and a != b:
                    ra.append((a, b, legs[k].get("dist_nm"), legs[k].get("course_true")))
    return ra


def _diem_so(tra: dict, chang, ten: str, dung_sai_nm=0.3, dung_sai_goc=3.0):
    """Dem so chang DAT / tong so chang do duoc, cho rieng cac chang dung `ten`."""
    dat = tong = 0
    for a, b, dnm, crs in chang:
        if ten not in (a, b) or a not in tra or b not in tra:
            continue
        if dnm is None and crs is None:
            continue
        tong += 1
        ok = True
        if dnm is not None:
            do_nm = cu_ly_m(tra[a], tra[b]) / M_MOI_NM
            if abs(do_nm - dnm) > max(dung_sai_nm, 0.03 * dnm):
                ok = False
        if crs is not None and lech_goc(phuong_vi(tra[a], tra[b]), crs) > dung_sai_goc:
            ok = False
        dat += ok
    return dat, tong


def doi_chieu_kmz(icao: str, diem: dict):
    """So bang toa do AIP voi hinh hoc KMZ; khi lech thi CHAM DIEM bang cu ly/huong
    cong bo cua cac chang di qua diem do va giu ben nao khop hon.

    Vi sao can: bang toa do AIP VVVH ghi VH913 = 1055223.6E trong khi KMZ (va cac
    so cu ly/huong cong bo trong chinh bang ma hoa phuong thuc) deu noi 1055523.6E —
    lech 3 phut kinh do, tuc 5.256 m. Dung so AIP thi hai chang lech 1,3 NM va 30°;
    dung so KMZ thi ca ba chang lech <= 0,02 NM va <= 1,4°. Sai so nay KHONG the
    phat hien bang cach doc ky hon — phai doi chieu nguon.
    """
    kmz = diem_kmz(icao)
    chang = _diem_chang_cong_bo(icao)
    sua, xung_dot = {}, []
    for ten, pt_aip in diem.items():
        pt_kmz = kmz.get(ten)
        if pt_kmz is None:
            sua[ten] = pt_aip
            continue
        d = cu_ly_m(pt_aip, pt_kmz)
        if d <= 100:
            sua[ten] = pt_aip           # hai nguon khop — giu AIP
            continue
        # Lech dang ke: cham diem ca hai bang so CONG BO cua cac chang qua diem nay
        tra_a = {**diem, ten: pt_aip}
        tra_k = {**diem, ten: pt_kmz}
        da, ta = _diem_so(tra_a, chang, ten)
        dk, tk = _diem_so(tra_k, chang, ten)
        if dk > da:
            sua[ten] = pt_kmz
            xung_dot.append({
                "diem": ten, "chon": "KMZ", "lech_m": round(d),
                "aip": {"lat": pt_aip[0], "lon": pt_aip[1]},
                "kmz": {"lat": pt_kmz[0], "lon": pt_kmz[1]},
                "chang_dat_aip": f"{da}/{ta}", "chang_dat_kmz": f"{dk}/{tk}",
                "ly_do": "bang toa do AIP khong khop cu ly/huong CONG BO cua chinh "
                         "bang ma hoa phuong thuc; hinh hoc KMZ thi khop",
                "can_xac_nhan": True,
            })
        else:
            sua[ten] = pt_aip
            if da == dk:
                xung_dot.append({
                    "diem": ten, "chon": "AIP (khong phan dinh duoc)",
                    "lech_m": round(d),
                    "aip": {"lat": pt_aip[0], "lon": pt_aip[1]},
                    "kmz": {"lat": pt_kmz[0], "lon": pt_kmz[1]},
                    "chang_dat_aip": f"{da}/{ta}", "chang_dat_kmz": f"{dk}/{tk}",
                    "ly_do": "hai nguon lech nhung so chang do duoc khong du de "
                             "phan dinh — CAN NGUOI XAC NHAN",
                    "can_xac_nhan": True,
                })
    return sua, xung_dot


def kiem_chung(icao: str, diem: dict, dung_sai_nm=0.3, dung_sai_goc=3.0):
    """Doi chieu voi PTB chuan: toa do san co, va cu ly/huong cong bo cua tung chang."""
    lop = _ptb_moi_nhat()
    f = (lop / f"{icao}.json") if lop else None
    if not f or not f.exists():
        return {"trang_thai": "khong co PTB chuan de kiem chung"}

    d = json.loads(f.read_text(encoding="utf-8"))
    wps = d.get("waypoints", {})

    # (a) doi chieu toa do voi diem PTB da co
    doi_chieu, lech = 0, []
    for ten, v in wps.items():
        if v.get("lat") is None or ten not in diem:
            continue
        doi_chieu += 1
        kc = cu_ly_m((v["lat"], v["lon"]), diem[ten])
        if kc > 50:
            lech.append(f"{ten}: lech {kc:,.0f} m so voi PTB chuan")

    # (b) kiem chung bang cu ly + huong CONG BO cua tung chang
    tra = dict(diem)
    for ten, v in wps.items():
        if v.get("lat") is not None:
            tra.setdefault(ten, (v["lat"], v["lon"]))

    dat = hong = bo_qua = 0
    chi_tiet_hong = []
    for p in d.get("procedures", []):
        for s in p.get("segments", []):
            legs = s.get("legs", [])
            for k in range(1, len(legs)):
                a, b = legs[k - 1].get("fix"), legs[k].get("fix")
                dnm, crs = legs[k].get("dist_nm"), legs[k].get("course_true")
                if not a or not b or a not in tra or b not in tra:
                    bo_qua += 1
                    continue
                # Chang vong cho (HM/HA) lap lai CUNG mot fix: cu ly 0, phuong vi vo
                # nghia. Do o day se bao "huong 0,0° vs cong bo 305,7°" — bao dong gia.
                if a == b:
                    bo_qua += 1
                    continue
                if dnm is None and crs is None:
                    bo_qua += 1
                    continue
                ok = True
                mo_ta = []
                if dnm is not None:
                    do_nm = cu_ly_m(tra[a], tra[b]) / M_MOI_NM
                    if abs(do_nm - dnm) > max(dung_sai_nm, 0.03 * dnm):
                        ok = False
                        mo_ta.append(f"cu ly do {do_nm:.2f} NM vs cong bo {dnm} NM")
                if crs is not None:
                    do_g = phuong_vi(tra[a], tra[b])
                    if lech_goc(do_g, crs) > dung_sai_goc:
                        ok = False
                        mo_ta.append(f"huong do {do_g:.1f}° vs cong bo {crs}°")
                if ok:
                    dat += 1
                else:
                    hong += 1
                    if len(chi_tiet_hong) < 8:
                        chi_tiet_hong.append(
                            f"{p['id']} {a}->{b}: " + "; ".join(mo_ta))
    return {
        "toa_do_doi_chieu_voi_ptb": doi_chieu,
        "toa_do_lech": lech,
        "chang_kiem_chung_dat": dat,
        "chang_kiem_chung_hong": hong,
        "chang_bo_qua_thieu_du_lieu": bo_qua,
        "chi_tiet_hong": chi_tiet_hong,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("icao", nargs="*")
    ap.add_argument("--tat-ca", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args()

    ds = a.icao
    if a.tat_ca or not ds:
        ds = sorted(p.name.split(".")[1].split("-")[0]
                    for p in AIP_DIR.glob("VV-AD-2.*-en.pdf"))

    tong = {}
    print("=" * 104)
    print("LO DIEM tu AIP AD 2 — kiem chung bang cu ly/huong CONG BO cua PTB chuan")
    print("=" * 104)
    print(f"{'ICAO':<6}{'so diem':>8}{'trang':>12}{'khop PTB':>10}"
          f"{'chang DAT':>11}{'chang HONG':>12}{'bo qua':>8}  ghi chu")
    print("-" * 104)
    for ic in ds:
        diem_aip, trang, cb = trich_lo_diem(ic)
        if not diem_aip:
            print(f"{ic:<6}{'—':>8}  {('; '.join(cb) or 'khong thay bang lo diem')}")
            continue
        diem, xung_dot = doi_chieu_kmz(ic, diem_aip)
        kq = kiem_chung(ic, diem)
        tong[ic] = {"lo_diem": {k: {"lat": v[0], "lon": v[1]} for k, v in sorted(diem.items())},
                    "nguon": f"AIP AD 2 muc 'Cac lo diem RNP SID/STAR/IAP/Transition' "
                             f"(trang {trang})",
                    "xung_dot_nguon": xung_dot,
                    "kiem_chung": kq, "canh_bao": cb}
        ghi = []
        if xung_dot:
            ghi.append(f"{len(xung_dot)} xung dot AIP/KMZ")
        if kq.get("toa_do_lech"):
            ghi.append(f"{len(kq['toa_do_lech'])} diem LECH so voi PTB")
        if cb:
            ghi.append(f"{len(cb)} canh bao")
        print(f"{ic:<6}{len(diem):>8}{str(trang):>12}"
              f"{kq.get('toa_do_doi_chieu_voi_ptb', 0):>10}"
              f"{kq.get('chang_kiem_chung_dat', 0):>11}"
              f"{kq.get('chang_kiem_chung_hong', 0):>12}"
              f"{kq.get('chang_bo_qua_thieu_du_lieu', 0):>8}  {'; '.join(ghi)}")
        for x in xung_dot:
            print(f"      [XUNG DOT] {x['diem']}: AIP va KMZ lech {x['lech_m']:,} m — "
                  f"chang dat AIP {x['chang_dat_aip']} vs KMZ {x['chang_dat_kmz']} "
                  f"-> chon {x['chon']}")
        for ln in (kq.get("chi_tiet_hong") or [])[:3]:
            print(f"      [!] {ln}")
        for ln in (kq.get("toa_do_lech") or [])[:3]:
            print(f"      [!] {ln}")

    if a.out:
        Path(a.out).write_text(json.dumps(
            {"_nguon": "AIP AD 2, muc 'Cac lo diem RNP SID/STAR/IAP/Transition'",
             "_kiem_chung": "doi chieu toa do voi PTB chuan, va tinh lai cu ly/phuong vi "
                            "cua tung chang roi so voi dist_nm/course_true CONG BO",
             "san_bay": tong}, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"\n[da ghi] {a.out}")


if __name__ == "__main__":
    main()
