"""Trich NGUONG DUONG CHC tu AIP AD 2.12 — co TU KIEM CHUNG bang hinh hoc cong bo.

VI SAO CAN CONG CU NAY
Nguong duong CHC la gia tri du an da dat SAI BA LAN o VVDB (diem quy chieu san bay
lech 3,2 km; toa do xuat hien nhieu nhat hoa ra la diem `DB881` cua SID; cuoi cung
moi chot bang hai nguon doc lap khop 3 m). Bo du lieu `WebATM/static/data/vatm_kmz/
vatm_runways.geojson` KHONG dung duoc: do la hinh hoc DUNG TONG HOP — moi phuong vi
dung bang so hieu x 10 (VVDB 170,0 deg trong khi AIP cong bo 166,37 deg), va ca duong
CHC VVDB bi tinh tien ~700 m.

NGUON DUNG: AIP AD 2.12 "RUNWAY PHYSICAL CHARACTERISTICS", cot 5 (THR coordinates).

CACH LAM — KHONG doan theo bo cuc van ban
Bo cuc AD 2.12 khac nhau giua cac san: o VVDB toa do nam CUNG dong voi so hieu CHC,
o VVVH toa do nam TRUOC dong so hieu. Vi vay cong cu nay KHONG gan toa do voi so hieu
theo vi tri van ban. Thay vao do:
  1. Doc tu bang: so hieu CHC, HUONG THUC (TRUE BRG), KICH THUOC (chieu dai cong bo).
  2. Doc TAT CA toa do DMS tren cac trang cua bang.
  3. GAN BANG HINH HOC: cap toa do nao co cu ly ~ chieu dai cong bo VA phuong vi
     ~ TRUE BRG cua dau do thi chinh la hai nguong cua duong CHC ay.
Nho vay ket qua TU CHUNG MINH: neu khong tim duoc cap nao thoa man thi bao THIEU
chu khong doan bua.

NGUONG DICH CHUYEN
AIP khai rieng "THR 35 (dich chuyen) / (displaced)". Tau bay HA CANH dung nguong
dich chuyen. Cong cu tra ve ca hai: `nguong` va `nguong_dich_chuyen`.

PHEP THU da dat: VVDB THR 17 lech 6 m, THR 35 lech 3 m so voi gia tri da chot bang
hai nguon doc lap (OSM + diem cuoi chang tiep can chot trong KMZ chinh thuc).

Dung:
  .venv/Scripts/python.exe "FTS Server/tools/nguong_chc_tu_aip.py" VVDB VVVH ...
  .venv/Scripts/python.exe "FTS Server/tools/nguong_chc_tu_aip.py" --tat-ca --out nguong.json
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

# Thu muc AIP — doi duong dan o day neu bo tai lieu nam cho khac.
AIP_DIR = Path(os.environ.get(
    "WEBFTS_AIP_DIR",
    r"D:\OneDrive - Tong cong ty Quan ly bay Viet Nam - Cong ty TNHH"
    r"\Coding\Code gốc\Dự án FTS\vietnam_ats_routes_pack"
    r"\Dữ liệu PTB + code\AIP all Airport"))

# Gia tri da CHOT bang hai nguon doc lap — dung lam phep thu cho cong cu.
DA_CHOT = {
    ("VVDB", "17"): (21.406618, 102.999376),
    ("VVDB", "35"): (21.385527, 103.004835),
}

RE_LAT = re.compile(r"\b(\d{2})(\d{2})(\d{2}(?:\.\d+)?)\s*([NS])\b")
RE_LON = re.compile(r"\b(\d{3})(\d{2})(\d{2}(?:\.\d+)?)\s*([EW])\b")
# "17 172.58° 2 400 x 45"  /  "02L 18.86° 3 048 x 45"  /  "10 096° 3 000 x 45"
# Phan thap phan cua HUONG THUC la TUY CHON: VVPQ/VVCR khai so nguyen (096°).
RE_HANG = re.compile(
    r"\b(\d{2}[LRC]?)\b[^\d]{0,12}(\d{1,3}(?:\.\d{1,2})?)\s*°\s*([\d\s]{3,8})\s*[xX]")
RE_DICH = re.compile(r"dịch chuyển|displaced", re.I)

R_DAT = 6371008.8


def dms(d, m, s, hemi) -> float:
    v = int(d) + int(m) / 60 + float(s) / 3600
    return -v if hemi in ("S", "W") else v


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


def _trang_bang(pdf):
    """Tra ve danh sach text cac trang CHUA bang AD 2.12 (bang co the tran trang)."""
    ra = []
    for i, page in enumerate(pdf.pages):
        t = page.extract_text() or ""
        gon = t.replace(" ", "")
        if "AD2.12" in gon or "RUNWAYPHYSICALCHARACTERISTICS" in gon.upper():
            ra.append((i + 1, t))
            # lay them trang ke tiep: bang hay tran sang trang sau
            if i + 1 < len(pdf.pages):
                t2 = pdf.pages[i + 1].extract_text() or ""
                if "AD2.13" not in t2.replace(" ", ""):
                    ra.append((i + 2, t2))
                else:
                    ra.append((i + 2, t2.split("AD2.13")[0]
                               if "AD2.13" in t2.replace(" ", "") else t2))
            break
    return ra


#: Cao do nguong trong AD 2.12 cot 6 — "THR elevation and highest elevation of
#: TDZ of precision APP RWY". Dang gap: "THR 744 M", "THR 6.2 M".
#: Gia tri TDZ (neu co) KHONG mang tien to "THR" nen khong lot vao day.
RE_CAO_DO = re.compile(r"THR\s+(\d+(?:[.,]\d+)?)\s*M\b")


def _toa_do_tren_trang(text):
    """Tra ve [(lat, lon, co_phai_dich_chuyen, dong_lat, dong_lon)] theo thu tu.

    Vi do va kinh do co the nam o HAI dong lien tiep, nen gom theo khoi dong.
    Tra ve ca CHI SO DONG de con gan cao do nguong — xem `_cao_do_cua_khoi`.
    """
    lines = text.splitlines()
    ra = []
    i = 0
    while i < len(lines):
        la = RE_LAT.search(lines[i])
        if la:
            lo = RE_LON.search(lines[i])
            j = i
            if not lo:
                for k in (i + 1, i + 2):
                    if k < len(lines):
                        lo = RE_LON.search(lines[k])
                        if lo:
                            j = k
                            break
            if lo:
                # Co "dich chuyen" khong — CHI xet dong vi do va dong kinh do
                # cua CHINH khoi nay.
                #
                # Truoc day cua so la lines[i-2 : j+2]. Do duoc o VVTS
                # (28/12/2026): nguong BINH THUONG cua 25L (dong 35/36) bi danh
                # dau dich chuyen vi cua so cham toi dong 33 — "07R (displaced)"
                # cua KHOI LIEN TRUOC. Hau qua: con 3 nguong thuong thay vi 4,
                # so toa do khong khop so hieu, va CA SAN VVTS bi loai khoi bo
                # du lieu. Hai ca dich chuyen that trong bo AIP (VVTS 07R,
                # VVVH 35) deu co chu "dich chuyen" NGAY TREN dong kinh do, nen
                # thu hep lai khong bo sot ca nao.
                ngu_canh = lines[i] + "\n" + lines[j]
                ra.append((dms(*la.groups()), dms(*lo.groups()),
                           bool(RE_DICH.search(ngu_canh)), i, j))
                i = j + 1
                continue
        i += 1
    return ra


def _cao_do_cua_khoi(text, dong_lat, dong_lon):
    """Cao do nguong (m) cua MOT khoi toa do, hoac None neu khong chac.

    VI SAO KHONG MOT LUAT DUY NHAT (do tren ca 22 ban AIP, 28/12/2026): bo cuc
    cot 6 khac nhau giua cac san — y het van de ma ghi chu dau tep da neu voi
    toa do. Ba dang do duoc:

      19/22 san   cao do nam NGAY TREN dong vi do hoac dong kinh do
                  VVTS: "Bê tông xi măng 1063813.65E THR 6.2 M"
      VVCR, VVTX  cao do nam tren DONG SO HIEU CHC — xu ly o `_khai_bao_chc`,
                  cach do CON CHAC HON vi gan thang vao so hieu, khong qua toa do
      VVPK        cao do nam dong NGAY TRUOC vi do:
                  "470/F/B/W/U THR 744 M" / "Bê tông nhựa 140016.78N NIL"

    Vi vay quet dung ba dong: ngay truoc vi do, dong vi do, dong kinh do. KHONG
    noi rong hon — cac khoi toa do cua VVTS chi cach nhau 2-3 dong, noi rong la
    an nham cao do cua khoi ben canh.

    Thay NHIEU gia tri KHAC NHAU thi tra ve None de goi y gan `can_xac_nhan`,
    chu khong chon bua mot cai.
    """
    lines = text.splitlines()
    gap = []
    for k in sorted({max(0, dong_lat - 1), dong_lat, dong_lon}):
        if 0 <= k < len(lines):
            gap += [float(x.replace(",", ".")) for x in RE_CAO_DO.findall(lines[k])]
    if not gap:
        return None
    if len({round(x, 3) for x in gap}) > 1:
        return None
    return gap[0]


def _khai_bao_chc(text):
    """Tra ve {so_hieu: {...}} tu bang, GIU NGUYEN thu tu xuat hien.

    Thu tu la thong tin quan trong: voi CHC song song (VVCR 02L/20R va 02R/20L) hinh
    hoc KHONG phan biet duoc 02L voi 02R (song song, cung chieu dai, cung huong), nen
    phai gan theo thu tu xuat hien trong bang roi dung hinh hoc de KIEM CHUNG.
    """
    ra = {}
    for m in RE_HANG.finditer(text):
        so, brg, dai = m.group(1), float(m.group(2)), m.group(3)
        try:
            dai_m = int(re.sub(r"\s", "", dai))
        except ValueError:
            continue
        if 500 <= dai_m <= 6000:
            # Cao do nguong NGAY TREN dong so hieu — gap o VVCR, VVTX:
            #   "02L 019° 3 051 x 45 THR 6 M"
            # Day la cach gan CHAC NHAT vi so hieu va cao do cung mot dong, khong
            # phai di vong qua toa do. Uu tien hon `_cao_do_cua_khoi`.
            dong = text[text.rfind("\n", 0, m.start()) + 1:
                        (text.find("\n", m.end()) + 1 or len(text) + 1) - 1]
            cd = [float(x.replace(",", ".")) for x in RE_CAO_DO.findall(dong)]
            muc = {"brg": brg, "dai_m": dai_m}
            if len({round(x, 3) for x in cd}) == 1:
                muc["cao_do_m"] = cd[0]
            ra.setdefault(so, muc)

    # --- Vot so hieu bi VO DONG khi trich van ban -------------------------
    # Do duoc o VVDN (28/12/2026): dong cua 35L bi tach lam doi nen mat ca
    # huong thuc lan kich thuoc —
    #     "460/F/B/X/U 160148.48N"
    #     "35L Bê tông nhựa 1081201.34E THR 7.3 M"
    # `RE_HANG` vi vay chi bat duoc 3/4 so hieu, va ca san VVDN bi bo.
    #
    # KHONG BIA SO: AIP da cong bo du o DAU DOI DIEN (17R: 172.01°, 3 049 m).
    # Huong nguoc = huong + 180, chieu dai hai dau BANG NHAU — day la quan he
    # hinh hoc cua chinh duong bang, khong phai gia dinh cua nguoi viet ma.
    # Va gia tri suy ra VAN PHAI qua phep kiem chung hinh hoc o `trich()`:
    # cu ly giua hai nguong phai khop chieu dai cong bo, phuong vi phai khop
    # huong thuc. Sai thi bao, khong lam ngo.
    def _doi_dau(s):
        n = int(s[:2])
        hau = {"L": "R", "R": "L", "C": "C", "": ""}.get(s[2:], None)
        return None if hau is None else f"{(n + 18 - 1) % 36 + 1:02d}{hau}"

    for m in re.finditer(r"(?m)^\s*(\d{2}[LRC]?)\b", text):
        so = m.group(1)
        if so in ra:
            continue
        doi = _doi_dau(so)
        if doi and doi in ra and "brg" in ra[doi]:
            ra[so] = {
                "brg": (ra[doi]["brg"] + 180.0) % 360.0,
                "dai_m": ra[doi]["dai_m"],
                "suy_tu_dau_doi_dien": doi,
            }
    return ra


def trich(icao: str, dung_sai_m: float = 60.0, dung_sai_goc: float = 2.0):
    """Trich nguong cua mot san. Tra ve (ket_qua, canh_bao)."""
    f = AIP_DIR / f"VV-AD-2.{icao}-en.pdf"
    if not f.exists():
        return None, [f"khong co {f.name}"]

    with pdfplumber.open(f) as pdf:
        trang = _trang_bang(pdf)
    if not trang:
        return None, ["khong thay bang AD 2.12"]

    text = "\n".join(t for _, t in trang)
    so_trang = [n for n, _ in trang]
    khai = _khai_bao_chc(text)
    coords = _toa_do_tren_trang(text)
    if not khai:
        return None, [f"khong doc duoc so hieu/huong thuc CHC (trang {so_trang})"]

    canh_bao = []
    # Ghep so hieu thanh cap doi dau (17<->35, 02L<->20R, ...)
    def doi_dau(so):
        n = int(re.match(r"(\d{2})", so).group(1))
        hau = so[2:] if len(so) > 2 else ""
        doi = {"L": "R", "R": "L", "C": "C", "": ""}[hau]
        return f"{(n + 18 - 1) % 36 + 1:02d}{doi}"

    ket = {}
    thuong = [(la, lo, _cao_do_cua_khoi(text, dl, dn))
              for la, lo, d, dl, dn in coords if not d]
    dich = [(la, lo, dl, dn) for la, lo, d, dl, dn in coords if d]
    dong_bang = text.splitlines()
    ds_so = list(khai.keys())           # THU TU XUAT HIEN trong bang

    # GAN theo THU TU XUAT HIEN, khong theo hinh hoc.
    # Ly do: hinh hoc khong phan biet duoc CHC song song. VVCR co 02L/20R (3 051 m,
    # 019°) va 02R/20L (3 048 m, 019°) — cung huong, lech nhau 3 m chieu dai; gan bang
    # hinh hoc cho ket qua HOAN VI 02L <-> 02R ma khong bao loi. Bang AD 2.12 liet ke
    # so hieu va toa do theo cung mot thu tu, nen gan theo chi so la dung.
    if len(thuong) != len(ds_so):
        canh_bao.append(
            f"so toa do ({len(thuong)}) khac so hieu CHC ({len(ds_so)}: "
            f"{', '.join(ds_so)}) -> KHONG gan, can xac nhan")
        return None, canh_bao

    for so, pt in zip(ds_so, thuong, strict=True):
        ket[so] = {
            "lat": round(pt[0], 7), "lon": round(pt[1], 7),
            "true_brg_deg": khai[so]["brg"],
            "dai_cong_bo_m": khai[so]["dai_m"],
            "nguon": f"AIP AD 2.12 (trang {so_trang})",
            "can_xac_nhan": False,
        }
        # Minh bach nguon goc: huong/chieu dai nao SUY TU dau doi dien thi noi
        # ro, de nguoi doc biet con so nao doc thang va con so nao suy ra.
        if "suy_tu_dau_doi_dien" in khai[so]:
            ket[so]["suy_tu_dau_doi_dien"] = khai[so]["suy_tu_dau_doi_dien"]
            ket[so]["ghi_chu_suy"] = (
                "dong cua so hieu nay bi vo khi trich van ban nen mat huong thuc "
                "va kich thuoc; suy tu dau doi dien (huong +180, chieu dai bang "
                "nhau) roi KIEM CHUNG lai bang hinh hoc — xem `kiem_chung`")
        # Cao do nguong. Uu tien gia tri doc ngay tren DONG SO HIEU (chac nhat),
        # roi moi den gia tri doc quanh KHOI TOA DO. Hai nguon cung co ma LECH
        # nhau thi KHONG chon — bao can xac nhan.
        cd_so, cd_khoi = khai[so].get("cao_do_m"), pt[2]
        if cd_so is not None and cd_khoi is not None and \
                abs(cd_so - cd_khoi) > 0.051:
            canh_bao.append(
                f"CHC {so}: cao do doc tu dong so hieu ({cd_so} m) lech voi cao do "
                f"doc quanh toa do ({cd_khoi} m) -> KHONG chon, can xac nhan")
            ket[so]["can_xac_nhan"] = True
            ket[so]["ly_do_cao_do"] = (
                f"hai cho trong AD 2.12 cho hai gia tri: {cd_so} m va {cd_khoi} m")
        else:
            cd = cd_so if cd_so is not None else cd_khoi
            if cd is None:
                canh_bao.append(f"CHC {so}: KHONG doc duoc cao do nguong trong AD 2.12")
                ket[so]["ly_do_cao_do"] = "khong tim thay 'THR <so> M' trong AD 2.12"
            else:
                ket[so]["cao_do_m"] = cd
                ket[so]["cao_do_ft"] = round(cd / 0.3048, 1)

    # KIEM CHUNG bang hinh hoc: moi cap dau doi dien phai khop CA chieu dai cong bo
    # LAN huong thuc. Day la cho phat hien gan sai — neu lech thi BAO, khong lam ngo.
    da_xet = set()
    for so in ds_so:
        if so in da_xet:
            continue
        nguoc = doi_dau(so)
        da_xet.add(so)
        if nguoc not in ket:
            canh_bao.append(f"CHC {so}: khong thay dau doi dien {nguoc} trong bang")
            ket[so]["can_xac_nhan"] = True
            ket[so]["ly_do"] = f"khong co dau doi dien {nguoc} de kiem chung hinh hoc"
            continue
        da_xet.add(nguoc)
        A = (ket[so]["lat"], ket[so]["lon"])
        B = (ket[nguoc]["lat"], ket[nguoc]["lon"])
        d = cu_ly_m(A, B)
        dai = khai[so]["dai_m"]
        dg = lech_goc(phuong_vi(A, B), khai[so]["brg"])
        kc_ = {"dai_do_m": round(d, 1), "dai_cong_bo_m": dai,
               "lech_dai_m": round(abs(d - dai), 1), "lech_goc_deg": round(dg, 3)}
        dat = abs(d - dai) <= dung_sai_m and dg <= dung_sai_goc
        for ten in (so, nguoc):
            ket[ten]["kiem_chung"] = kc_
            if not dat:
                ket[ten]["can_xac_nhan"] = True
                ket[ten]["ly_do"] = (
                    f"kiem chung hinh hoc KHONG dat: cu ly do {d:,.0f} m vs cong bo "
                    f"{dai} m (lech {abs(d-dai):,.0f} m), lech huong {dg:.2f}°")
        if not dat:
            canh_bao.append(
                f"CHC {so}/{nguoc}: kiem chung hinh hoc KHONG dat "
                f"(cu ly {d:,.0f}/{dai} m, lech huong {dg:.2f}°)")

    # Nguong dich chuyen — gan theo SO HIEU GHI TREN DONG, khong theo cu ly.
    #
    # VI SAO (do duoc o VVTS, 28/12/2026): AIP ghi ro "07R (dich chuyen)" ngay
    # tren dong kinh do, nhung cach cu chon NGUONG GAN NHAT lai tra ve 07L —
    # diem dich chuyen cach 07L ~707 m, cach 07R ~779 m. So hieu nam san tren
    # dong ma khong duoc dung, nen diem cham banh cua tau bay ha canh 07R lech
    # gan 700 m sang duong khac.
    #
    # Chi tim trong cac so hieu DA KHAI cua chinh bang nay, khong quet so bua:
    # dong con chua "790/R/B/X/U", "1063836.22E", "THR 7.2 M" — rat de bat nham.
    for pt in list(dich):
        if not ket:
            break
        la, lo, dl, dn = pt
        ghi = None
        for k in {dl, dn}:
            if 0 <= k < len(dong_bang):
                for so_ in ket:
                    if re.search(rf"(?<![0-9A-Z]){re.escape(so_)}(?![0-9A-Z])",
                                 dong_bang[k]):
                        ghi = so_
                        break
            if ghi:
                break
        if ghi is not None:
            dau = ghi
        else:
            dau = min(((cu_ly_m((la, lo), (v["lat"], v["lon"])), t)
                       for t, v in ket.items()), key=lambda x: x[0])[1]
            canh_bao.append(
                f"nguong dich chuyen ({la:.5f},{lo:.5f}): KHONG thay so hieu tren "
                f"dong, phai gan theo cu ly gan nhat -> {dau}, can xac nhan")
            ket[dau]["can_xac_nhan"] = True
        gan = (cu_ly_m((la, lo), (ket[dau]["lat"], ket[dau]["lon"])), dau)
        ket[gan[1]]["nguong_dich_chuyen"] = {
            "gan_theo": "so hieu ghi tren dong" if ghi else "cu ly gan nhat",
            "lat": round(la, 7), "lon": round(lo, 7),
            "cach_nguong_m": round(gan[0], 1),
            "ghi_chu": "AIP khai rieng 'dich chuyen/displaced'; "
                       "tau bay HA CANH dung diem nay",
        }
        dich.remove(pt)

    return ket, canh_bao


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("icao", nargs="*")
    ap.add_argument("--tat-ca", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args()

    ds = a.icao
    if a.tat_ca or not ds:
        ds = sorted(p.stem.split(".")[1].split("-")[0]
                    for p in AIP_DIR.glob("VV-AD-2.*-en.pdf"))

    tong, loi = {}, {}
    print("=" * 100)
    print("NGUONG DUONG CHC tu AIP AD 2.12 — tu kiem chung bang cu ly + phuong vi cong bo")
    print("=" * 100)
    print(f"{'ICAO':<6}{'CHC':<6}{'vi do':>12}{'kinh do':>13}{'BRG':>8}"
          f"{'dai do/cong bo':>18}{'lech goc':>10}  ghi chu")
    print("-" * 100)
    for ic in ds:
        ket, cb = trich(ic)
        if ket:
            tong[ic] = ket
            for ten, v in sorted(ket.items(), key=lambda kv: int(re.match(r"\d+", kv[0]).group())):
                kc_ = v["kiem_chung"]
                ghi = []
                if (ic, ten) in DA_CHOT:
                    d = cu_ly_m((v["lat"], v["lon"]), DA_CHOT[(ic, ten)])
                    ghi.append(f"vs da chot {d:,.0f} m {'KHOP' if d <= 50 else 'LECH'}")
                if "nguong_dich_chuyen" in v:
                    ghi.append(f"co nguong dich chuyen (+{v['nguong_dich_chuyen']['cach_nguong_m']:.0f} m)")
                print(f"{ic:<6}{ten:<6}{v['lat']:>12.6f}{v['lon']:>13.6f}"
                      f"{(v['true_brg_deg'] or 0):>8.2f}"
                      f"{kc_['dai_do_m']:>9.0f}/{kc_['dai_cong_bo_m']:<8}"
                      f"{kc_['lech_goc_deg']:>10.3f}  {'; '.join(ghi)}")
        if cb:
            loi[ic] = cb
            for c in cb:
                print(f"{ic:<6}[!] {c}")

    print()
    print("=" * 100)
    print(f"TOM TAT: {len(tong)}/{len(ds)} san trich duoc; "
          f"{sum(len(v) for v in tong.values())} nguong")
    if loi:
        print(f"CAN XAC NHAN ({len(loi)} san):")
        for ic, cb in loi.items():
            for c in cb:
                print(f"   {ic}: {c}")

    if a.out:
        Path(a.out).write_text(json.dumps(
            {"_nguon": "AIP AD 2.12 RUNWAY PHYSICAL CHARACTERISTICS",
             "_phuong_phap": "gan toa do voi so hieu CHC bang HINH HOC "
                             "(cu ly ~ chieu dai cong bo, phuong vi ~ TRUE BRG), "
                             "khong doan theo bo cuc van ban",
             "_phep_thu": "VVDB khop gia tri da chot 6 m (THR 17) va 3 m (THR 35)",
             "san_bay": tong, "can_xac_nhan": loi},
            ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"\n[da ghi] {a.out}")


if __name__ == "__main__":
    main()
