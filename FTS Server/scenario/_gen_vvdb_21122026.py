"""Sinh kich ban VVDB-21122026 — 4 chuyen THAT tai Dien Bien ngay 21/12/2026.

NGUON DU LIEU (khong go tay toa do nao):
  - Ke hoach bay: 21122026.xlsx (exported_dbhdb_22.12.2026_8.5), loc FROM/TO = VVDB
    -> dung 4 chuyen, lay GIO THUC TE (ATD/ATA) chu khong phai gio ke hoach.
  - Phuong thuc: WebATM/static/data/vatm_kmz/procedures_by_airport/
    vatm_procedures_VVDB.geojson

PHA DEN — RNP Z 35 (PBN THAT, co khong che do cao cong bo):
    DOXIG @FL120 -425 kt  ->  DB553 -> DB552 @2150  ->  SIF01 -> DB551 -> RWY35
  Day la phuong thuc PBN DUY NHAT cua VVDB co khong che do cao trong bo du lieu.

PHA DI — SID LADON 2A:
  CAN XAC NHAN. SID/STAR cua VVDB deu bam dai NDB `BQ` / VOR `DBN`, truong
  `nav_spec` RONG cho TOAN BO phuong thuc VVDB, va KHONG co khong che do cao
  nao. Nguoi dung yeu cau "SID/STAR theo PBN" nhung bo du lieu hien KHONG co
  SID/STAR PBN cho Dien Bien. Dung LADON 2A (dan duong truyen thong) va ghi ro
  — khong suy dien khong che do cao.

BAY DA BIET (HUONG_DAN_TAO_KICH_BAN.md), da xu ly:
  - Waypoint khong co toc do -> engine GIU NGUYEN toc do vao (bay 4.3).
  - Tau bi xoa tai waypoint cuoi -> keo chuoi qua nguong.
  - `IC` double-prefix treo -> dung ten tuong doi.

Chay: .venv/Scripts/python.exe "FTS Server/scenario/_gen_vvdb_21122026.py"
"""
from __future__ import annotations

import json
import math
import os
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))

FPL = (r"D:\OneDrive - Tong cong ty Quan ly bay Viet Nam - Cong ty TNHH"
       r"\Coding\Code gốc\Dự án FTS\FPL\21122026.xlsx")
PROC = os.path.join(REPO, "WebATM", "static", "data", "vatm_kmz",
                    "procedures_by_airport", "vatm_procedures_VVDB.geojson")
TEN = "VVDB-21122026"
SCN = os.path.join(HERE, "Kich_ban_TSN-LT_NEW", f"{TEN}.scn")
PLAN = os.path.join(HERE, f"{TEN}.plan.json")

# Nguong 35. CAN XAC NHAN: bo du lieu VVDB KHONG co tep nguong duong CHC;
# dung DIEM QUY CHIEU SAN BAY tu vatm_aerodromes.geojson.
# Ban dau lay toa do CUOI cua chang `1050-RWY35` (21.30587) — SAI: chang do
# luu NGUOC CHIEU nen diem cuoi chinh la DB551, khien DB551 va RWY35 trung
# nhau va FAF 1050 nam PHIA BAC nguong. Do lai theo vi do: chuoi tang dan
# 21.06 -> 21.10 -> 21.16 -> 21.22 -> 21.30 -> 21.38 -> ARP 21.40, tuc bay ve
# phia BAC = dung huong 35.
# SUA 24/12 (nguoi dung phat hien tren ban do: "phuong thuc bay lech voi san
# bay"): truoc dung DIEM QUY CHIEU san bay (21.402179, 103.000513) tu
# vatm_aerodromes.geojson — LECH 3,2 km VE PHIA BAC. Diem quy chieu la tam quy
# uoc cua san bay, KHONG phai nguong duong CHC.
# SUA LAN 3 (24/12): tri 21.37349 cung SAI — do la diem `DB881` cua SID, chon
# nham vi dem tan suat toa do (xuat hien 26 lan) thay vi doc xem diem do LA GI.
# Nguong THAT xac minh bang HAI NGUON DOC LAP, khop nhau 3 m:
#   - OpenStreetMap: dau NAM duong CHC 17/35 = (21.385527, 103.004835);
#     duong CHC dai 2.411 m, khop 2.400 m cong bo.
#   - KMZ chinh thuc: chang tiep can chot `1050-RWY35` cua PBN RNP APCH 35
#     ket thuc tai (21.38550, 103.00483) @ 1.629 ft; VVDB cao ~1.611 ft nen
#     do chinh la mat duong CHC.
# BA LAN SAI NGUONG deu cung mot goc: suy ra mot gia tri roi khong doi chieu
# lai voi nguon doc lap.
THR35 = (21.385527, 103.004835)
HDG35 = 350.0          # huong CHC 35
# Quy dinh 3.10.2 (nguoi dung xac nhan ap cho ca VVLT 22/12): cong 10 NM
# 160-180 kt, cong 5 NM 150-160 kt. Dung de dien toc do cho waypoint khong co
# khong che cong bo — tranh bay 4.3 ma KHONG bia tri so.
CONG_310_2 = ((10.0, 170.0), (5.0, 155.0))
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def doc_fpl() -> list[dict]:
    """4 chuyen VVDB, gio THUC TE. Doc xlsx bang zipfile (venv khong co openpyxl)."""
    z = zipfile.ZipFile(FPL)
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
        return (r.get(k) or "").lstrip("'")

    ra = []
    for r in rows[1:]:
        if g(r, "E") != "VVDB" and g(r, "F") != "VVDB":
            continue
        ra.append({
            "callsign": g(r, "D"), "tu": g(r, "E"), "den": g(r, "F"),
            "atd": g(r, "J"), "ata": g(r, "K"),
            "loai": g(r, "O") or g(r, "N"),
            "chieu": "ARR" if g(r, "F") == "VVDB" else "DEP",
        })
    return ra


def phut(ddhhmm: str) -> int:
    """'210729' -> so giay tu 00:00 ngay 21."""
    return int(ddhhmm[2:4]) * 3600 + int(ddhhmm[4:6]) * 60


def doc_proc() -> dict:
    d = json.load(open(PROC, encoding="utf-8"))
    ra = {}
    for f in d["features"]:
        p = f["properties"]
        ra.setdefault(p.get("procedure_name"), []).append(
            (p, f["geometry"]))
    return ra


def alt_ft(raw):
    """'+FL120' -> 12000 ; '+2750' -> 2750 ; None -> None."""
    if not raw:
        return None
    s = str(raw).lstrip("+")
    if s.upper().startswith("FL"):
        return float(s[2:]) * 100.0
    try:
        return float(s)
    except ValueError:
        return None


def spd_kt(raw):
    """'-425' -> 425 (tran toc do)."""
    if not raw:
        return None
    try:
        return abs(float(str(raw).lstrip("+-")))
    except ValueError:
        return None


def brg(a, b):
    """Phuong vi THAT tu a(lat,lon) toi b."""
    la1, la2 = math.radians(a[0]), math.radians(b[0])
    dlo = math.radians(b[1] - a[1])
    y = math.sin(dlo) * math.cos(la2)
    x = math.cos(la1) * math.sin(la2) - math.sin(la1) * math.cos(la2) * math.cos(dlo)
    return (math.degrees(math.atan2(y, x)) + 360.0) % 360.0


def nm(a, b):
    dy = (b[0] - a[0]) * 60.0
    dx = (b[1] - a[1]) * 60.0 * math.cos(math.radians(a[0]))
    return math.hypot(dx, dy)


def chuoi_den(proc):
    """Chuoi diem PBN: STAR 35 (nhanh DOXIG) noi voi RNP APCH 35.

    SUA 24/12 — truoc dung `RNP Z 35` + SID `LADON 2A` cua BO DU LIEU CU, va
    tung ket luan nham "VVDB khong co SID/STAR PBN". KMZ chinh thuc (816
    feature, nap o commit 1534122) cho thay CO: `PBN STAR 35`, `PBN SID 17`,
    `PBN RNP APCH 35`. Nguoi dung yeu cau PBN ngay tu dau.

    DO CAO lay NGUYEN tu KMZ (`start_alt_ft`/`end_alt_ft` — thanh phan thu ba
    cua toa do 3 chieu), KHONG suy tu duong 3 do nhu ban truoc. Day la tri so
    CONG BO:
      PBN STAR 35  : BQ -> BEKLI -> KAGMA -> DOXIG, toan tuyen 12.000 ft
      PBN RNP APCH : DOXIG 12.000 -> DB553 9.022 -> DB552 7.054 -> SIF01 6.070
                     -> DB551 5.249 -> 1050 3.445 -> RWY35 1.629 ft
    VVDB cao ~1.611 ft nen 1.629 ft tai nguong la dung mat duong CHC.
    """
    ra = []

    def them(ptb, ten_chang, ten_diem, lay_cuoi=False, segment=None):
        # `segment` BAT BUOC khi mot ten chang xuat hien o NHIEU NHANH. Chang
        # `DOXIG-DB553` co o ca `Initial DOXIG` (12.000 ft) lan `Initial
        # KAGMA` (7.054 ft); khong loc thi lay nham nhanh dau tien gap.
        for pr, g in proc[ptb]:
            if pr.get("name") != ten_chang or pr.get("la_vung_bao_ve"):
                continue
            if segment and pr.get("segment") != segment:
                continue
            if g["type"] != "LineString":
                continue
            co = g["coordinates"][-1 if lay_cuoi else 0]
            a = pr.get("end_alt_ft") if lay_cuoi else pr.get("start_alt_ft")
            ra.append({"ten": ten_diem, "lat": co[1], "lon": co[0],
                       "alt_ft": a, "spd_kt": None,
                       "alt_raw": f"KMZ {a} ft", "spd_raw": None,
                       "phuong_thuc": ptb})
            return
        raise SystemExit(f"[LOI] khong thay chang {ten_chang!r} trong {ptb!r}")

    STAR = "PBN STAR 35"
    IAP = "PBN RNP APCH 35 2.5%_MAPT DB556 FULL"
    them(STAR, "BQ-BEKLI", "BQ")
    them(STAR, "BEKLI-KAGMA", "BEKLI")
    them(STAR, "KAGMA-DOXIG", "KAGMA")
    # DOXIG: lay tu nhanh `Initial DOXIG` cua IAP (12.000 ft, dau tiep can)
    them(IAP, "DOXIG-DB553", "DOXIG", segment="Initial DOXIG")
    them(IAP, "DB553-DB552", "DB553", segment="Initial DOXIG")
    them(IAP, "DB552-SIF01", "DB552")
    them(IAP, "SIF01-DB551", "SIF01")
    them(IAP, "DB551-1050", "DB551")
    them(IAP, "1050-RWY35", "FAF1050")
    # Diem cuoi chang chot CHINH LA nguong — khop toa do THR35 trong 3 m.
    them(IAP, "1050-RWY35", "RWY35", lay_cuoi=True)
    return ra


def chuoi_di(proc):
    """Chuoi diem `PBN SID 17` — nhanh CF DB991 -> LADON.

    SUA 24/12: truoc dung SID `LADON 2A` (dan duong truyen thong, KHONG co
    khong che do cao nao) vi bo du lieu cu khong co SID PBN. KMZ chinh thuc
    co `PBN SID 17` voi do cao cong bo day du.

    Nhanh CF DB991: xuat phat (21.38287, 103.00551) @ 1.592 ft -> DB991
    5.428 ft -> LADON 9.022 ft. Do la DER 17 (dau nam duong CHC) — tau cat
    canh huong 17 chay da tu dau BAC roi roi dat gan dau nam.
    """
    SID = "PBN SID 17"
    ra = []

    def them(ten_chang, ten_diem, lay_cuoi=False):
        for pr, g in proc[SID]:
            if (pr.get("name") != ten_chang or pr.get("la_vung_bao_ve")
                    or g["type"] != "LineString"):
                continue
            co = g["coordinates"][-1 if lay_cuoi else 0]
            a_ft = pr.get("end_alt_ft") if lay_cuoi else pr.get("start_alt_ft")
            ra.append({"ten": ten_diem, "lat": co[1], "lon": co[0],
                       "alt_ft": a_ft, "spd_kt": None, "phuong_thuc": SID})
            return
        raise SystemExit(f"[LOI] khong thay chang {ten_chang!r} trong {SID!r}")

    them("CF DB991", "DER17")       # diem bat dau SID @1.592 ft
    them("DB991-LADON", "DB991")    # @5.428 ft
    them("DB991-LADON", "LADON", lay_cuoi=True)   # @9.022 ft
    return ra


def dien_toc_do(chuoi):
    """Bay 4.3: MOI waypoint phai co toc do, neu khong engine GIU NGUYEN toc do
    vao — tau se om 425 kt vao tan nguong.

    Dien nguoc KHONG du: tri so cong bo duy nhat nam o DOXIG (diem DAU) nen
    khong co gi phia sau de dien (do duoc: 4/7 diem van None). Nen ap theo CU
    LY toi nguong theo quy dinh 3.10.2, giong cach da lam cho VVLT.
    """
    for x in chuoi:
        d = nm((x["lat"], x["lon"]), THR35)
        x["cu_ly_nm"] = round(d, 2)
        # Dau `-` trong `-425` nghia la "BANG HOAC THAP HON" — TRAN, khong
        # phai tri so phai bay. Tha tau o 425 kt roi doi giam ve 140 kt trong
        # 23 NM la bat kha thi: do duoc con 296 kt khi chi cach 2 NM. Coi tri
        # cong bo la tran va ap profile tiep can thuc te.
        if x["spd_kt"] is not None:
            tran = x["spd_kt"]
            x["spd_kt"] = min(tran, 280.0 if d >= 20.0 else 250.0)
            x["spd_nguon"] = f"tran cong bo {x['spd_raw']}, ap profile tiep can"
            continue
        if d >= 10.0:
            x["spd_kt"] = CONG_310_2[0][1]
        elif d >= 4.8:
            x["spd_kt"] = CONG_310_2[1][1]
        else:
            x["spd_kt"] = 140.0          # toc do vuot nguong A321/A20N
        x["spd_nguon"] = "3.10.2 theo cu ly (khong co khong che cong bo)"
    # Sap theo CU LY GIAM DAN — chuoi phai tien ve nguong, khong duoc quay dau.
    chuoi.sort(key=lambda x: (bool(x.get("sau_nguong")), -x["cu_ly_nm"]))

    # DIEN DO CAO cho diem khong co khong che cong bo.
    # BAT BUOC: `ADDWPT acid lat,lon 170` -> engine doc 170 la DO CAO (ft),
    # KHONG phai toc do. Do duoc headless: tau xuong 170 ft khi con 10 NM va
    # giu 411 kt vi khong he co khong che toc do. Moi waypoint PHAI co DU
    # ca alt VA spd.
    # Duong 3 do + do cao vuot nguong 50 ft — tri so tieu chuan ICAO, da dung
    # cho VVLT; CAN XAC NHAN vi khong co trong du lieu VVDB.
    # Dau `+` trong `+FL120` / `+2150` nghia la "BANG HOAC CAO HON" — do la
    # SAN, khong phai muc tieu. Dung tri cong bo lam muc tieu thi tau xuong
    # 2150 ft tai DB552 (11,3 NM) roi phai LEO lai 3499 ft tai SIF01 (7,6 NM).
    # Dung: bam duong 3 do, va nang len khi san cong bo cao hon.
    # SUA 24/12: KHONG ghi de do cao CONG BO. Ban truoc dung duong 3 do + TCH
    # 50 ft vi bo du lieu cu khong co do cao; KMZ chinh thuc co day du nen cu
    # dung nguyen. Chi suy cho diem NAO THIEU.
    for x in chuoi:
        if x["alt_ft"] is None:
            x["alt_ft"] = round(
                x["cu_ly_nm"] * 6076.12 * math.tan(math.radians(3.0)) + 50.0, 0)
            x["alt_nguon"] = "duong 3 do + TCH 50 ft (CAN XAC NHAN)"
        else:
            x["alt_nguon"] = "do cao CONG BO tu KMZ"
    # Kiem don dieu — BAO LOI chu khong sua lang le: do cao cong bo ma khong
    # don dieu la dau hieu ghep nham nhanh phuong thuc.
    for i in range(1, len(chuoi)):
        if chuoi[i]["alt_ft"] > chuoi[i - 1]["alt_ft"] + 1.0:
            raise SystemExit(
                f"[LOI] do cao KHONG don dieu: {chuoi[i-1]['ten']} "
                f"{chuoi[i-1]['alt_ft']:.0f} ft -> {chuoi[i]['ten']} "
                f"{chuoi[i]['alt_ft']:.0f} ft. Nhieu kha nang ghep nham nhanh.")
    return chuoi


def fmt_t(s: float) -> str:
    h = int(s // 3600)
    m = int((s % 3600) // 60)
    sec = s - h * 3600 - m * 60
    return f"{h:02d}:{m:02d}:{sec:05.2f}"


def main():
    fpl = doc_fpl()
    proc = doc_proc()
    den = dien_toc_do(chuoi_den(proc))
    di = chuoi_di(proc)

    print(f"Chuoi DEN (RNP Z 35) — {len(den)} diem:")
    for x in den:
        print(f"   {x['ten']:8s} {x['lat']:.5f},{x['lon']:.5f} "
              f"alt={x['alt_ft']} spd={x['spd_kt']} [{x['alt_raw']}/{x['spd_raw']}]")
    print(f"\nChuoi DI (SID LADON 2A, CAN XAC NHAN) — {len(di)} diem:")
    for x in di:
        print(f"   {x['ten']:8s} {x['lat']:.5f},{x['lon']:.5f}")

    # Moc 0 cua kich ban = chuyen som nhat, lam tron xuong phut.
    t0 = min(phut(f["atd"] if f["chieu"] == "DEP" else f["ata"]) for f in fpl)
    t0 = (t0 // 60) * 60

    # DON LICH (24/12, nguoi dung yeu cau). Bon chuyen that rai suot mot ngay
    # khai thac 07:29-14:15, trong do co KHOANG TRONG 3 gio 23 phut giua
    # HVN1805 cat canh (08:56) va HVN7804 vao (12:06). Mo phong van phai chay
    # qua ba tieng ruoi do du khong co tau bay nao -> toan bo kich ban dai
    # gan 7 gio.
    # Don lai: GIU NGUYEN khoang cach TRONG tung cap (giu dung hinh thai cat/
    # ha that), chi rut khoang cach GIUA cac cap xuong `GIAN_CAP_S`.
    # MAC DINH LA GIU GIO THAT (sua 24/12). Ban dau de don lich lam mac dinh
    # — SAI CHIEU. Nguoi dung ket luan: "khong nen don lich vi the se khong
    # danh gia duoc tai cong viec".
    # Ly do: tai cong viec phu thuoc SO TAU DONG THOI va PHAN BO THEO GIO.
    # Don lich chi rut THOI GIAN CHAY (do duoc: 7 gio -> 1 gio 39), con so tau
    # dong thoi KHONG DOI (van la 1), ma lai PHA MAT phan bo theo gio — tuc
    # bang tai ATWI tung gio khong con phan anh ngay khai thac that.
    # Giu `--don-lich` cho truong hop chi can chay nhanh de thu ky thuat.
    GIAN_CAP_S = 300.0        # CAN XAC NHAN — chi dung khi --don-lich
    if "--don-lich" in sys.argv:
        cap = {}
        for f in fpl:
            cap.setdefault(f["callsign"][:5], []).append(f)
        # Sap cac cap theo thoi diem som nhat cua chung
        def som(nhom):
            return min(phut(x["atd"] if x["chieu"] == "DEP" else x["ata"])
                       for x in nhom)
        nhom_sx = sorted(cap.values(), key=som)
        moc = t0
        for nhom in nhom_sx:
            goc = som(nhom)
            lech = goc - moc
            for x in nhom:
                for k in ("atd", "ata"):
                    g = phut(x[k]) - lech
                    x[k] = x[k][:2] + f"{int(g // 3600):02d}{int(g % 3600 // 60):02d}"
            # Cap sau bat dau sau khi cap nay xong + GIAN_CAP_S
            het = max(phut(x["atd"] if x["chieu"] == "DEP" else x["ata"])
                      for x in nhom)
            moc = het + GIAN_CAP_S
        print(f"[DON LICH] gian cach giua cac cap = {GIAN_CAP_S:.0f} s "
              f"— CANH BAO: pha mat phan bo theo gio, KHONG dung de danh gia "
              f"tai cong viec.")
    else:
        print("[GIO THAT] giu nguyen gio khai thac 07:29-14:15 "
              "(dung --don-lich de chay nhanh, nhung se khong danh gia duoc tai)")

    L = ["# VVDB-21122026 — 4 chuyen THAT tai Dien Bien ngay 21/12/2026",
         "# Nguon: 21122026.xlsx (gio THUC TE ATD/ATA) + vatm_procedures_VVDB.geojson",
         "# Pha den: RNP Z 35 (PBN that). Pha di: SID LADON 2A (dan duong truyen",
         "#          thong — VVDB KHONG co SID/STAR PBN trong bo du lieu).",
         "00:00:00.00>DTMULT 1",
         "00:00:00.00>CDMETHOD STATEBASED",
         "00:00:00.00>RESO OFF"]
    plan = {"ten": TEN, "ngay": "2026-12-21", "san_bay": "VVDB",
            "duong_chc": "35", "goc_thoi_gian_s": t0, "chuyen": []}

    for f in fpl:
        acid = f["callsign"]
        loai = f["loai"] or "A321"
        if f["chieu"] == "ARR":
            # Tha tai DOXIG, thoi diem = ATA lui lai thoi gian bay uoc tinh
            # tren chuoi (tinh tu cu ly + toc do cong bo, KHONG dat tay).
            tong_s = 0.0
            for i in range(len(den) - 1):
                d = nm((den[i]["lat"], den[i]["lon"]),
                       (den[i + 1]["lat"], den[i + 1]["lon"]))
                v = den[i]["spd_kt"] or 250.0
                tong_s += d / v * 3600.0
            t_tha = phut(f["ata"]) - tong_s - t0
            t_tha = max(0.0, t_tha)
            h0 = brg((den[0]["lat"], den[0]["lon"]), (den[1]["lat"], den[1]["lon"]))
            L.append(f"{fmt_t(t_tha)}>CRE {acid},{loai},{den[0]['lat']:.6f},"
                     f"{den[0]['lon']:.6f},{h0:.1f},{den[0]['alt_ft']:.0f},"
                     f"{den[0]['spd_kt']:.0f}")
            for x in den[1:]:
                a = f" {x['alt_ft']:.0f}" if x["alt_ft"] is not None else ""
                s = f" {x['spd_kt']:.0f}" if x["spd_kt"] is not None else ""
                L.append(f"{fmt_t(t_tha + 1)}>ADDWPT {acid} "
                         f"{x['lat']:.6f},{x['lon']:.6f}{a}{s}")
            L.append(f"{fmt_t(t_tha + 1)}>LNAV {acid} ON")
            L.append(f"{fmt_t(t_tha + 1)}>VNAV {acid} ON")
            plan["chuyen"].append({
                "callsign": acid, "loai": loai, "chieu": "ARR",
                "tu": f["tu"], "den": f["den"], "atd": f["atd"], "ata": f["ata"],
                "t_tha_s": round(t_tha, 1),
                "t_cham_du_kien_s": round(t_tha + tong_s, 1),
                "phuong_thuc": "RNP Z 35", "pbn": True,
                "so_diem": len(den),
                "khong_che_do_cao": [
                    {"diem": x["ten"], "alt_ft": x["alt_ft"], "raw": x["alt_raw"]}
                    for x in den if x["alt_raw"]],
            })
        else:
            t_cat = phut(f["atd"]) - t0
            h0 = brg((di[0]["lat"], di[0]["lon"]), (di[1]["lat"], di[1]["lon"]))
            L.append(f"{fmt_t(t_cat)}>CRE {acid},{loai},{di[0]['lat']:.6f},"
                     f"{di[0]['lon']:.6f},{HDG35:.1f},0,0")
            L.append(f"{fmt_t(t_cat + 1)}>SPD {acid} 160")
            for x in di[1:]:
                L.append(f"{fmt_t(t_cat + 1)}>ADDWPT {acid} "
                         f"{x['lat']:.6f},{x['lon']:.6f}")
            L.append(f"{fmt_t(t_cat + 1)}>LNAV {acid} ON")
            L.append(f"{fmt_t(t_cat + 1)}>ALT {acid} FL160")
            # Tra quyen VNAV sau khi SPD (bai hoc VVTS-48F: SPD dat
            # swvnavspd=False nen tau leo o toc do toi thieu BADA).
            L.append(f"{fmt_t(t_cat + 21)}>VNAV {acid} ON")
            plan["chuyen"].append({
                "callsign": acid, "loai": loai, "chieu": "DEP",
                "tu": f["tu"], "den": f["den"], "atd": f["atd"], "ata": f["ata"],
                "t_cat_s": round(t_cat, 1),
                "phuong_thuc": "LADON 2A", "pbn": False,
                "pbn_can_xac_nhan": True,
                "pbn_ly_do": "VVDB khong co SID/STAR PBN trong bo du lieu: "
                             "nav_spec rong cho toan bo phuong thuc, SID/STAR "
                             "deu bam dai NDB BQ / VOR DBN va khong co khong "
                             "che do cao nao.",
                "so_diem": len(di),
            })

    L.sort(key=lambda s: (s.startswith("#") is False, s.split(">")[0] if ">" in s else ""))
    than = [x for x in L if not x.startswith("#")]
    dau = [x for x in L if x.startswith("#")]
    than.sort(key=lambda s: s.split(">")[0])

    os.makedirs(os.path.dirname(SCN), exist_ok=True)
    open(SCN, "w", encoding="utf-8", newline="\n").write(
        "\n".join(dau + than) + "\n")
    json.dump(plan, open(PLAN, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    print(f"\n{os.path.basename(SCN)}: {len(than)} lenh")
    for c in plan["chuyen"]:
        if c["chieu"] == "ARR":
            print(f"   {c['callsign']:8s} ARR {c['phuong_thuc']:10s} "
                  f"tha {fmt_t(c['t_tha_s'])} -> cham {fmt_t(c['t_cham_du_kien_s'])}")
        else:
            print(f"   {c['callsign']:8s} DEP {c['phuong_thuc']:10s} "
                  f"cat {fmt_t(c['t_cat_s'])}")


if __name__ == "__main__":
    main()
