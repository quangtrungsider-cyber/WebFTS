"""Nap bo KMZ vung troi CHINH THUC 21/12/2026 -> GeoJSON tach theo loai vung.

NGUON (CHI DOC, khong sua, khong di chuyen):
    D:\\OneDrive - .../Ban ATCLAN/Danh gia SDVT/
    2026.12.21 DU LIEU VUNG TROI, PHUONG THUC BAY.kmz
27,6 MB nen -> `doc.kml` 120 MB. BAT BUOC phan tich THEO LUONG.

BA BAY DA TRANH SAN (do dung phai, khong phai de phong):

  1. `xml.etree.ElementTree.iterparse` CHET: `ParseError: unbound prefix` o
     dong 123698. Ban xuat Google Earth dung tien to `gx:` ma KHONG khai bao
     namespace. Dung `lxml` voi `recover=True` + `huge_tree=True`.

  2. 120 MB KHONG nap het vao RAM duoc. Phai `el.clear()` SAU moi Placemark va
     xoa ca cac anh em da duyet (`while el.getprevious() is not None: del
     el.getparent()[0]`) — khong xoa anh em thi cay van phinh den het bo nho.

  3. `description` KHONG phai van ban thuan ma la MOT BANG HTML do ArcGIS xuat
     (`<tr><td>Name_Txt</td><td>CTR BUON MA THUOT</td></tr>`). Thuoc tinh that
     (DistVertUpper_Val / _UOM, DistVertLower_Val / _UOM, Ident_Txt, GFID,
     LastMod_Date...) nam trong cac o `<td>`. Doc bang regex tren cap `<td>`
     lien tiep — giu NGUYEN VAN moi cap, khong loc.

GIOI HAN CAO GIU NGUYEN DON VI GOC. Nguon ghi `DistVertUpper_Val` + `_UOM`
(`Meters` | `FlightLevel` | `Feet`). Tep nay ghi ra CA BA: gia tri goc, don vi
goc, VA ban quy ra ft (`san_ft`/`tran_ft`) de dung duoc ngay. Quy doi 1 m =
3,28084 ft, FL = x100 ft. Khong co `_UOM` -> `san_ft`/`tran_ft` = None va
`can_xac_nhan = true`.

Chay: .venv/Scripts/python.exe "FTS Server/tools/nap_kmz_vungtroi_20261221.py"
"""
from __future__ import annotations

import argparse

import json
import re
import sys
import zipfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

REPO = Path(__file__).resolve().parents[2]
KMZ_MAC_DINH = (
    r"D:\OneDrive - Tong cong ty Quan ly bay Viet Nam - Cong ty TNHH"
    r"\Ban ATCLAN\Đánh giá SDVT"
    r"\2026.12.21 DỮ LIỆU VÙNG TRỜI, PHƯƠNG THỨC BAY.kmz"
)
THU_MUC_RA = REPO / "FTS Server" / "data" / "vungtroi_20261221"

M_SANG_FT = 3.28084

#: Thu muc goc -> (ten tep GeoJSON, nhan nhom). CHI nap cac nhom lien quan
#: vung troi. Nhom `PHUONG THUC BAY (SID, STAR, IAP)` co 53.966 placemark —
#: nap het se ra tep hang tram MB va khong dung cho ATWI, nen MAC DINH BO QUA
#: (bat lai bang `--tat-ca`). Con so cua no van duoc DEM va ghi vao kiem ke.
NHOM = {
    "VÙNG TRỜI SÂN BAY (TMA, CTR)": ("vungtroi_san_bay", "TMA/CTR sân bay"),
    "VÙNG TRỜI ĐƯỜNG DÀI (ACC)": ("vungtroi_duong_dai", "Phân khu ACC"),
    "KHU VỰC P/R/D": ("khu_vuc_prd", "Khu vực cấm/hạn chế/nguy hiểm"),
    "HÀNH LANG BAY ĐƯỜNG HK": ("hanh_lang_bay", "Hành lang bay đường HK"),
    "ĐƯỜNG HÀNG KHÔNG": ("duong_hang_khong", "Đường hàng không + điểm"),
    "KHU CHỜ TRÊN ĐƯỜNG BAY (AIP ENR 3.6)": ("khu_cho", "Khu chờ trên đường bay"),
}
NHOM_NANG = "PHƯƠNG THỨC BAY (SID, STAR, IAP)"


# ==========================================================================
# PHAN 1 — Doc thuoc tinh tu bang HTML trong `description`
# ==========================================================================

def thuoc_tinh_tu_description(mo_ta: str | None) -> dict[str, str]:
    """Bang HTML cua ArcGIS -> {khoa: gia tri}, GIU NGUYEN VAN.

    Bang co dang `<tr><td>Name_Txt</td><td>CTR BUÔN MA THUỘT</td></tr>`.

    BAY DA DINH: cach ghep cac o `<td>` thanh TUNG CAP theo thu tu xuat hien
    cho ket qua LECH DUNG MOT O. Ly do: bang that co HAI tang — mot o tieu de
    (`<td>CTR BUÔN MA THUỘT</td>`) roi mot o BAO ngoai chua ca bang con. Dem
    phang thi o bao bi tinh thanh mot o rieng, nen moi cap khoa/gia tri sau do
    deu lech: ket qua ra `{'CTR BUÔN MA THUỘT': 'GFID', '{BAF...}':
    'Remarks_Txt', '2750': 'DistVertUpper_UOM'}` — khoa thanh gia tri, DistVert
    thanh ten don vi. Nhin thoang van giong du lieu that nen rat de bo qua.

    Cach dung: phan tich cay HTML, chi lay cac `<tr>` co DUNG HAI o `<td>` con
    TRUC TIEP va o thu hai KHONG chua bang long nhau. Cau truc hai tang khong
    con anh huong.

    `<Null>` (tu `&lt;Null&gt;`) duoc coi la KHONG CO GIA TRI va bi loai.
    """
    if not mo_ta:
        return {}
    from lxml import html as lhtml

    try:
        goc = lhtml.fromstring(mo_ta)
    except Exception:
        return {}
    ra: dict[str, str] = {}
    for tr in goc.iter("tr"):
        o = [td for td in tr if td.tag == "td"]
        if len(o) != 2 or o[1].find(".//table") is not None:
            continue
        k = " ".join(o[0].text_content().split())
        v = " ".join(o[1].text_content().split())
        if not k or v in ("<Null>", ""):
            continue
        ra.setdefault(k, v)
    return ra


def _so(v: str | None) -> float | None:
    if v is None:
        return None
    m = re.fullmatch(r"\s*(-?[0-9]+(?:[.,][0-9]+)?)\s*", str(v))
    return float(m.group(1).replace(",", ".")) if m else None


_DV_MET = ("meters", "meter", "m", "metres", "metre")
_DV_FL = ("flightlevel", "fl", "flight level", "flightlevels")
_DV_FT = ("feet", "foot", "ft")


def _quy_ft(x: float, dv: str) -> float | None:
    if dv in _DV_MET:
        return round(x * M_SANG_FT, 1)
    if dv in _DV_FL:
        return x * 100.0
    if dv in _DV_FT:
        return x
    return None


def cao_do_ft(gia_tri: str | None, don_vi: str | None,
              don_vi_anh_em: str | None = None
              ) -> tuple[float | None, bool, str]:
    """(gia tri goc, don vi goc) -> (ft, can_xac_nhan, ly_do).

    Nguon KHONG nhat quan ve cho dat don vi — da gap du bon kieu:
      `2750` + `Meters`      -> truong `_UOM` dung chuan
      `100`  + `Flight Level`/`FL`/`FEET`/`FT`  -> cung `_UOM`, chu khac nhau
      `FL115` + (khong co)   -> DON VI NAM TRONG CHINH GIA TRI
      `2100`  + (khong co)   -> KHONG co don vi o dau ca

    Thu tu xu ly, tu chac chan nhat:
      1. Don vi nam trong gia tri (`FL115`, `2500FT`, `750M`) -> dung no.
      2. Truong `_UOM` nhan dang duoc -> dung no.
      3. Gia tri bang 0 -> 0 ft. KHONG phai suy dien: 0 m = 0 ft = FL0, moi don
         vi deu cho cung ket qua. Day la dang pho bien nhat cua san CTR trong
         nguon (SFC ghi thanh `DistVertLower_Val = 0` khong kem `_UOM`).
      4. Con bo kia cua CUNG vung co don vi -> muon don vi do, nhung danh dau
         `can_xac_nhan` kem ly do. (Vi du HCM SECTOR 5: tran `460 FL`, san chi
         ghi `265` khong don vi.)
      5. Het cach -> None + ly do. KHONG doan.
    """
    s = str(gia_tri).strip() if gia_tri is not None else ""
    if m := re.fullmatch(r"(?i)\s*FL\s*([0-9]+(?:\.[0-9]+)?)\s*", s):
        return float(m.group(1)) * 100.0, False, ""
    if m := re.fullmatch(r"(?i)\s*([0-9]+(?:\.[0-9]+)?)\s*(FT|FEET|M|METERS)\s*", s):
        return _quy_ft(float(m.group(1)), m.group(2).lower()), False, ""

    x = _so(gia_tri)
    if x is None:
        return None, True, (f"không đọc được giá trị cao độ từ {gia_tri!r}"
                            if s else "nguồn không ghi giá trị cao độ")

    dv = (don_vi or "").strip().lower()
    if (ft := _quy_ft(x, dv)) is not None:
        return ft, False, ""
    if x == 0:
        return 0.0, False, ""
    dv2 = (don_vi_anh_em or "").strip().lower()
    if (ft := _quy_ft(x, dv2)) is not None:
        return ft, True, (f"nguồn ghi giá trị {x:g} nhưng KHÔNG ghi đơn vị; đang "
                          f"mượn đơn vị {don_vi_anh_em!r} của bờ cao độ kia trong "
                          f"CÙNG vùng — suy diễn, cần xác nhận")
    return None, True, (f"giá trị {x:g} nhưng đơn vị {don_vi!r} không nhận dạng "
                        f"được và vùng không có đơn vị nào khác để mượn — "
                        f"KHÔNG quy ra ft")


# ==========================================================================
# PHAN 2 — Phan tich KML theo luong
# ==========================================================================

def _toa_do(txt: str | None) -> list[list[float]]:
    """`lon,lat[,alt] lon,lat[,alt] ...` -> [[lon, lat], ...]. BO cao do: KML
    luu cao do cua DUONG VE, khong phai gioi han vung troi (gioi han nam trong
    `DistVert*`). Giu lai se thanh hai nguon cao do mau thuan nhau."""
    if not txt:
        return []
    ra = []
    for cum in txt.replace("\n", " ").split():
        p = cum.split(",")
        if len(p) >= 2:
            try:
                ra.append([float(p[0]), float(p[1])])
            except ValueError:
                continue
    return ra


def duyet_kmz(tep_kmz: str, lay_nhom: set[str] | None = None):
    """Sinh tung placemark: dict(nhanh, ten, thuoc_tinh, hinh_hoc, so_dinh).

    `lay_nhom=None` -> lay het. Dat `lay_nhom` thi placemark ngoai nhom chi
    duoc DEM (tra ve qua `dem_bo_qua`) chu khong dung hinh hoc — do la cho tiet
    kiem bo nho that su, vi nhom phuong thuc bay chiem 97 % placemark.
    """
    from lxml import etree

    z = zipfile.ZipFile(tep_kmz)
    ten_kml = next((n for n in z.namelist() if n.lower().endswith(".kml")), None)
    if ten_kml is None:
        raise SystemExit(f"{tep_kmz}: khong tim thay tep .kml nao ben trong")

    with z.open(ten_kml) as f:
        stack: list[str | None] = []
        cur: dict = {}
        hinh: list[dict] = []     # cac manh hinh hoc cua placemark dang mo
        ngu_canh: list[str] = []  # Polygon/outerBoundaryIs/innerBoundaryIs
        parser = etree.iterparse(f, events=("start", "end"), recover=True,
                                 huge_tree=True)
        for ev, el in parser:
            if el.tag is etree.Comment:
                continue
            tag = etree.QName(el).localname

            if ev == "start":
                if tag in ("Folder", "Document"):
                    stack.append(None)
                elif tag == "Placemark":
                    cur = {"ten": None, "mo_ta": None}
                    hinh, ngu_canh = [], []
                elif tag in ("Polygon", "outerBoundaryIs", "innerBoundaryIs",
                             "MultiGeometry"):
                    ngu_canh.append(tag)
                continue

            # ---- event == 'end' ----
            if tag == "name":
                pa = el.getparent()
                pt = etree.QName(pa).localname if pa is not None else ""
                if pt in ("Folder", "Document") and stack:
                    stack[-1] = (el.text or "").strip()
                elif pt == "Placemark":
                    cur["ten"] = (el.text or "").strip()
            elif tag == "description":
                pa = el.getparent()
                if pa is not None and etree.QName(pa).localname == "Placemark":
                    cur["mo_ta"] = el.text or ""
            elif tag == "coordinates":
                toa = _toa_do(el.text)
                if toa:
                    hinh.append({"toa_do": toa,
                                 "vanh_trong": "innerBoundaryIs" in ngu_canh,
                                 "trong_polygon": "Polygon" in ngu_canh})
            elif tag in ("Polygon", "outerBoundaryIs", "innerBoundaryIs",
                         "MultiGeometry"):
                if ngu_canh and ngu_canh[-1] == tag:
                    ngu_canh.pop()
                elif tag in ngu_canh:
                    ngu_canh.remove(tag)

            if tag in ("Folder", "Document"):
                if stack:
                    stack.pop()
            elif tag == "Placemark":
                nhanh = [x or "?" for x in stack[1:]]
                nhom = nhanh[0] if nhanh else "?"
                if lay_nhom is None or nhom in lay_nhom:
                    yield {"nhom": nhom, "nhanh": nhanh, "ten": cur.get("ten"),
                           "mo_ta": cur.get("mo_ta"), "manh": hinh}
                else:
                    yield {"nhom": nhom, "nhanh": nhanh, "ten": cur.get("ten"),
                           "mo_ta": None, "manh": None}
                el.clear()
                while el.getprevious() is not None:
                    del el.getparent()[0]


def hinh_hoc_geojson(manh: list[dict]) -> tuple[dict | None, int]:
    """Cac manh toa do -> (hinh hoc GeoJSON, so dinh).

    Quy tac: manh nam trong `<Polygon>` -> vanh da giac (`vanh_trong` la lo
    thung); manh ngoai Polygon va >= 2 diem -> LineString; 1 diem -> Point.
    Nhieu da giac -> MultiPolygon. VANH DUOC KHEP KIN neu nguon khong khep.
    """
    if not manh:
        return None, 0
    so_dinh = sum(len(m["toa_do"]) for m in manh)

    da_giac: list[list[list[list[float]]]] = []
    for m in manh:
        if not m["trong_polygon"]:
            continue
        v = m["toa_do"]
        if len(v) < 3:
            continue
        if v[0] != v[-1]:
            v = v + [v[0]]
        if m["vanh_trong"] and da_giac:
            da_giac[-1].append(v)
        else:
            da_giac.append([v])
    if da_giac:
        if len(da_giac) == 1:
            return {"type": "Polygon", "coordinates": da_giac[0]}, so_dinh
        return {"type": "MultiPolygon", "coordinates": da_giac}, so_dinh

    duong = [m["toa_do"] for m in manh if len(m["toa_do"]) >= 2]
    if duong:
        if len(duong) == 1:
            return {"type": "LineString", "coordinates": duong[0]}, so_dinh
        return {"type": "MultiLineString", "coordinates": duong}, so_dinh
    diem = [m["toa_do"][0] for m in manh if len(m["toa_do"]) == 1]
    if len(diem) == 1:
        return {"type": "Point", "coordinates": diem[0]}, so_dinh
    if diem:
        return {"type": "MultiPoint", "coordinates": diem}, so_dinh
    return None, so_dinh


# ==========================================================================
# PHAN 3 — Phan loai vung troi san bay (TMA / CTR / khac)
# ==========================================================================

def loai_vung(ten: str, tt: dict[str, str]) -> str:
    """'CTR BUÔN MA THUỘT' -> 'CTR'. Doc tu TEN (nguon dat tien to nhat quan).

    Khong doan tu hinh hoc hay dien tich — chinh viec suy loai tu hinh hoc la
    cho sinh ra mau thuan "Da Nang dao vai TMA/CTR" o nguon thang 4.
    """
    t = (ten or "").strip().upper()
    for tien_to, nhan in (("CTR", "CTR"), ("TMA", "TMA"), ("CTA", "CTA"),
                          ("CTL", "CTL"), ("FIR", "FIR"), ("ATZ", "ATZ")):
        if t.startswith(tien_to + " ") or t == tien_to:
            return nhan
    for giua in ("CTR", "TMA", "CTA", "CTL", "ATZ"):
        if re.search(rf"\b{giua}\b", t):
            return giua
    return "KHAC"


def thuoc_tinh_vung(ten: str, tt: dict[str, str], nhanh: list[str]) -> dict:
    """Dung khoi `properties` — GIU NGUYEN moi thuoc tinh goc trong `goc`."""
    tren, cx_t, ly_t = cao_do_ft(tt.get("DistVertUpper_Val"),
                                 tt.get("DistVertUpper_UOM"),
                                 tt.get("DistVertLower_UOM"))
    duoi, cx_d, ly_d = cao_do_ft(tt.get("DistVertLower_Val"),
                                 tt.get("DistVertLower_UOM"),
                                 tt.get("DistVertUpper_UOM"))
    ly = [x for x in (ly_d, ly_t) if x]
    cx = bool(cx_t or cx_d)

    # Nguon TU MAU THUAN: ten placemark va `Name_Txt` khong khop loai vung. Da
    # gap that: placemark 'CTR VINH' mang `Name_Txt = TMA VINH`. Phai bao, vi
    # dung ten nao cung ra mot vung hop le nhin ben ngoai.
    nt = (tt.get("Name_Txt") or "").strip()
    if nt and loai_vung(nt, tt) != loai_vung(ten, tt):
        cx = True
        ly.append(f"nguồn TỰ MÂU THUẪN: tên placemark là '{ten}' "
                  f"(loại {loai_vung(ten, tt)}) nhưng thuộc tính Name_Txt ghi "
                  f"'{nt}' (loại {loai_vung(nt, tt)})")

    return {
        "ten": ten,
        "loai": loai_vung(ten, tt),
        "nhanh": " / ".join(nhanh),
        "ident": tt.get("Ident_Txt"),
        "name_txt": tt.get("Name_Txt"),
        "san_goc": tt.get("DistVertLower_Val"),
        "san_don_vi": tt.get("DistVertLower_UOM"),
        "tran_goc": tt.get("DistVertUpper_Val"),
        "tran_don_vi": tt.get("DistVertUpper_UOM"),
        "san_ft": duoi,
        "tran_ft": tren,
        # Ban kinh CHINH THUC do nguon ghi (`Radius_Val`/`Radius_UOM`) — co that
        # trong nguon moi, vi du CTR CAN THO / LIEN KHUONG deu ghi 30 Kilometers.
        # Day la cau tra loi cho cau hoi "ban kinh CTR bao nhieu" ma truoc day
        # phai suy tu dien tich da giac.
        "ban_kinh_goc": tt.get("Radius_Val"),
        "ban_kinh_don_vi": tt.get("Radius_UOM"),
        "hang_vung_troi": tt.get("Class_Code"),
        "gfid": tt.get("GFID"),
        "sua_lan_cuoi": tt.get("LastMod_Date"),
        "ghi_chu_goc": tt.get("Remarks_Txt"),
        "co_thuoc_tinh": bool(tt),
        "can_xac_nhan": cx,
        "ly_do_can_xac_nhan": "; ".join(ly),
        "goc": tt,
    }


# ==========================================================================
# PHAN 4 — Chay
# ==========================================================================

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--kmz", default=KMZ_MAC_DINH)
    ap.add_argument("--ra", default=str(THU_MUC_RA))
    ap.add_argument("--tat-ca", action="store_true",
                    help="nap ca nhom PHUONG THUC BAY (53.966 placemark, "
                         "rat nang) — mac dinh chi dem")
    a = ap.parse_args(argv)

    tep = Path(a.kmz)
    if not tep.exists():
        print(f"KHONG THAY nguon KMZ: {tep}", file=sys.stderr)
        return 2
    thu_muc = Path(a.ra)
    thu_muc.mkdir(parents=True, exist_ok=True)

    lay = set(NHOM) | ({NHOM_NANG} if a.tat_ca else set())
    gom: dict[str, list[dict]] = {k: [] for k in NHOM}
    if a.tat_ca:
        gom[NHOM_NANG] = []
    dem_nhom: dict[str, int] = {}
    dem_hinh: dict[tuple[str, str], int] = {}
    n = 0

    for pm in duyet_kmz(str(tep), lay_nhom=lay):
        n += 1
        nhom = pm["nhom"]
        dem_nhom[nhom] = dem_nhom.get(nhom, 0) + 1
        if pm["manh"] is None:
            continue
        hinh, so_dinh = hinh_hoc_geojson(pm["manh"])
        dem_hinh[(nhom, hinh["type"] if hinh else "KHONG_CO")] = \
            dem_hinh.get((nhom, hinh["type"] if hinh else "KHONG_CO"), 0) + 1
        if hinh is None:
            continue
        tt = thuoc_tinh_tu_description(pm["mo_ta"])
        pr = thuoc_tinh_vung(pm["ten"] or "?", tt, pm["nhanh"])
        pr["so_dinh"] = so_dinh
        gom.setdefault(nhom, []).append(
            {"type": "Feature", "geometry": hinh, "properties": pr})

    # ---- Vung troi san bay: TACH THEM theo loai (TMA / CTR / khac) ----
    sb = gom.get("VÙNG TRỜI SÂN BAY (TMA, CTR)", [])
    theo_loai: dict[str, list[dict]] = {}
    for f in sb:
        theo_loai.setdefault(f["properties"]["loai"], []).append(f)

    def ghi(ten_tep: str, fs: list[dict], mo_ta: str) -> Path:
        p = thu_muc / ten_tep
        p.write_text(json.dumps({
            "type": "FeatureCollection",
            "metadata": {
                "mo_ta": mo_ta,
                "nguon": tep.name,
                "nguon_duong_dan": str(tep),
                "ngay_nguon": "2026-12-21",
                "sinh_boi": "FTS Server/tools/nap_kmz_vungtroi_20261221.py",
                "ghi_chu_cao_do": (
                    "Giới hạn cao GIỮ NGUYÊN đơn vị gốc trong "
                    "`san_goc`/`san_don_vi`/`tran_goc`/`tran_don_vi`; "
                    "`san_ft`/`tran_ft` là bản quy ra ft (1 m = 3,28084 ft, "
                    "FL = ×100 ft). Cao độ trong toạ độ KML đã BỎ vì đó là cao "
                    "độ đường vẽ, không phải giới hạn vùng trời."),
                "so_feature": len(fs),
            },
            "features": fs,
        }, ensure_ascii=False), encoding="utf-8")
        return p

    da_ghi: list[tuple[str, int, int]] = []
    for nhom, (ten_tep, nhan) in NHOM.items():
        fs = gom.get(nhom, [])
        if nhom == "VÙNG TRỜI SÂN BAY (TMA, CTR)":
            for loai in sorted(theo_loai):
                p = ghi(f"{ten_tep}_{loai.lower()}.geojson", theo_loai[loai],
                        f"{nhan} — chỉ loại {loai}")
                da_ghi.append((p.name, len(theo_loai[loai]),
                               p.stat().st_size))
        p = ghi(f"{ten_tep}.geojson", fs, nhan)
        da_ghi.append((p.name, len(fs), p.stat().st_size))
    if a.tat_ca:
        p = ghi("phuong_thuc_bay.geojson", gom.get(NHOM_NANG, []),
                "Phương thức bay SID/STAR/IAP")
        da_ghi.append((p.name, len(gom.get(NHOM_NANG, [])), p.stat().st_size))

    # ---- Bao cao ----
    print(f"Nguon : {tep}")
    print(f"       {tep.stat().st_size:,} byte nen")
    print(f"Tong placemark duyet: {n:,}\n")
    print("Placemark theo nhom goc:")
    for k in sorted(dem_nhom, key=lambda z: -dem_nhom[z]):
        dau = " " if k in lay else "*"
        print(f"  {dau}{dem_nhom[k]:>7,}  {k}")
        for (kk, g), v in sorted(dem_hinh.items()):
            if kk == k:
                print(f"           {g}: {v:,}")
    if not a.tat_ca:
        print("  (* = chi dem, khong nap hinh hoc — bat bang --tat-ca)")

    print(f"\nVung troi san bay tach theo loai:")
    for loai in sorted(theo_loai):
        print(f"  {loai:6s}: {len(theo_loai[loai]):>3d}")

    print(f"\nDa ghi vao {thu_muc}:")
    for ten_tep, so, byte in da_ghi:
        print(f"  {so:>5,} feature  {byte:>12,} byte  {ten_tep}")

    # ---- Tu kiem chung: bao toan so luong ----
    tong_nap = sum(len(v) for k, v in gom.items())
    tong_dem_nhom_nap = sum(v for k, v in dem_nhom.items() if k in lay)
    print(f"\nTu kiem chung:")
    print(f"  placemark thuoc nhom da nap : {tong_dem_nhom_nap:,}")
    print(f"  feature co hinh hoc da ghi  : {tong_nap:,}")
    bo = tong_dem_nhom_nap - tong_nap
    print(f"  bo vi khong co hinh hoc     : {bo:,}")
    assert tong_nap <= tong_dem_nhom_nap, "ghi ra nhieu hon dau vao — dem trung"
    tach = sum(len(v) for v in theo_loai.values())
    assert tach == len(sb), f"tach theo loai mat mau: {tach} != {len(sb)}"
    print(f"  tach theo loai bao toan     : {tach} == {len(sb)} OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
