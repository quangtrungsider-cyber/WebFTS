"""Chuan hoa vung troi tu KMZ 21/12/2026 -> tep dung duoc ngay cho ATWI.

VAO : `FTS Server/data/vungtroi_20261221/*.geojson` (do
      `nap_kmz_vungtroi_20261221.py` sinh)
RA  : `FTS Server/data/vungtroi_20261221/ctr_tma_chuan.geojson`
      Lo­c do CUNG LUOC DO voi `vietnam_tma_app_control_areas.geojson`
      (`name` / `service` / `vertical`) de `BoGanCTR` va `BoGanTMA` doc duoc
      MA KHONG phai sua logic, CONG THEM `san_ft` / `tran_ft` so hoc va `icao`
      da giai san.

BA VIEC TEP NAY LAM, deu la nhung cho nguon tho KHONG dung thang duoc:

  1. KHEP KIN CAC VONG `LineString`. Bay nang nhat cua nguon: 9 vung quan
     trong duoc ve bang `<LineString>` chu khong phai `<Polygon>`, nen moi phep
     point-in-polygon deu truot va cac vung do bi coi nhu KHONG TON TAI. Do lai
     thi 7/9 vong co diem dau TRUNG diem cuoi — tuc da kin san, chi sai KIEU
     THE. Khep lai duoc:
         CTR CAM RANH (8,1 NM) · CTR DA NANG (8,1 NM) · CTR CAT BI (5,4 NM) ·
         CTR VAN DON (5,4 NM) · CTR CA MAU (20,7 NM) · TMA CAT BI (39,0 NM) ·
         Style3 = TMA PHU QUOC (27,3 NM)
     Hai vong con lai (`Style2`, `Style6`) KHONG kin (ho 6-59 NM) -> bo.
     Ket qua: SAU san bay truoc phai thay bang vong tron ban kinh 10 NM
     (VVCS, VVVH, VVRG, VVTX, VVCI, VVVD) nay co da giac THAT. Chi con VVDB.

  2. GAN ICAO BANG DIEM-QUY-CHIEU-TRONG-DA-GIAC, khong doi chieu ten tieng
     Viet. Nguon doi ten giua hai ban ("CTR KIEN GIANG" -> "CTR RACH GIA") va
     co vung mat han ten ("Style3" nhung `Name_Txt` = "TMA PHU QUOC"), nen doi
     chieu ten la cho hong truoc tien. Vung chua NHIEU ARP (TMA TSN chua
     VVTS+VVLT, TMA CAT BI chua VVCI+VVVD) duoc giu CA DANH SACH trong
     `icao_ben_trong`; `icao` chinh chi dat khi giai duoc ve dung mot co so co
     vi tri truc.

  3. CHON BAN THEO NGAY HIEU LUC. `CTR CA MAU` co HAI ban: mot da giac ghi
     "(Hieu luc den 00h00 26/12/2026)" va mot vong moi. Ban nao dung phu thuoc
     NGAY PHAN TICH (`--ngay`), khong phai "ban moi nhat thang". Voi ngay
     29/11/2026 thi ban "hieu luc den 26/12/2026" moi la ban dang hieu luc.

DA NANG — KHONG TU CHON, de nguoi dung quyet (`--danang`):
    Hai nguon GAN NHAN NGUOC NHAU cho CUNG HAI HINH (do bang shapely, IoU
    chinh xac 100,00 % tung cap):
        hinh  8,1 NM : KMZ 21/12 goi la "CTR DA NANG"
                       AIP cu  goi la "Da Nang - TMA" (san 2.000 ft)
        hinh 32,5 NM : KMZ 21/12 goi la "TMA DA NANG" (SFC-2.750 m)
                       AIP cu  goi la "Da Nang - CTR" (SFC-2.750 m)
    Them mot nut: trong CHINH KMZ moi, da giac 32,5 NM mang `Name_Txt =
    'CTR DA NANG'` — tuc TEN placemark va THUOC TINH cua no cung da nguoc nhau.
    `--danang kmz` (mac dinh) theo ten placemark cua nguon moi; `--danang aip`
    theo nguon cu. Ca hai deu gan `can_xac_nhan: true`.

Chay: .venv/Scripts/python.exe "FTS Server/tools/gop_vungtroi_20261221.py"
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from datetime import date
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

REPO = Path(__file__).resolve().parents[2]
VAO = REPO / "FTS Server" / "data" / "vungtroi_20261221"
RA_CTR_TMA = VAO / "ctr_tma_chuan.geojson"
RA_ACC = REPO / "FTS Server" / "data" / "acc_sectors_unified_20261221.geojson"
TEP_ARP = REPO / "WebATM" / "static" / "data" / "vatm_kmz" / "vatm_aerodromes.geojson"
TEP_VI_TRI = REPO / "FTS Server" / "data" / "atwi_positions.json"
TEP_TAN_SO = (REPO / "WebATM" / "static" / "data"
              / "vietnam_acc_sector_boundaries.geojson")

#: Vung ro rang KHONG phai vung troi ATS — la lop ve phu tro cua ban xuat.
#: `ARR *` la cac tang do cao cua phuong thuc den (Point Merge), khong phai
#: ranh gioi don vi dieu hanh. `Style2`/`Style6` la duong khong khep kin.
BO_QUA_TEN = {"Style2", "Style6", "NULL", "?"}

#: Ba da giac TMA TSN co CUNG van tay hinh hoc (`TMA TSN`, `TMA TSN 16500FT`
#: va mot placemark KHONG TEN). Giu ban dau, ghi so ban trung vao bao cao.
NGAY_MAC_DINH = "2026-11-29"


# ==========================================================================
# PHAN 1 — Hinh hoc
# ==========================================================================

#: Khe ho toi da (NM) con chap nhan khep vong. 0,1 NM = 185 m. Moc nay KHONG
#: tuy tien: 7/9 vong trong nguon ho DUNG 0,00 NM (kin san, chi sai kieu the),
#: `TMA CAT BI` ho 0,07 NM tren mot vung ban kinh 39 NM (= 0,05 % chu vi, co
#: mui ve), con hai duong `Style2`/`Style6` ho 6,4 / 43,8 / 58,8 NM — tuc co
#: mot khoang trong ba bac do lon giua "vong kin co mui ve" va "duong that su
#: khong khep". Moc dat vao giua khoang trong do.
HO_TOI_DA_NM = 0.1


def _hinh(g: dict):
    """GeoJSON -> shapely, KHEP KIN `LineString` neu vong gan nhu da kin.

    Tra `(hinh, cach_lay, ho_nm)`. `cach_lay` = 'polygon' | 'vong_khep_kin' |
    None. KHONG 'ha' mot duong thuc su ho thanh da giac — lam the la che mat
    du lieu thieu; do la ly do co `HO_TOI_DA_NM` chu khong phai khep vo dieu
    kien.
    """
    from shapely.geometry import LineString, MultiLineString, Polygon, shape
    from shapely.ops import linemerge

    t = g.get("type")
    if t in ("Polygon", "MultiPolygon"):
        s = shape(g)
        return (s if s.is_valid else s.buffer(0)), "polygon", 0.0
    if t in ("LineString", "MultiLineString"):
        duong = ([g["coordinates"]] if t == "LineString"
                 else [c for c in g["coordinates"] if len(c) >= 2])
        if not duong:
            return None, None, None
        gop = linemerge(MultiLineString([LineString(c) for c in duong]))
        if gop.geom_type != "LineString":
            return None, None, None
        c = list(gop.coords)
        if len(c) < 4:
            return None, None, None
        ho = math.hypot((c[0][0] - c[-1][0]) * math.cos(math.radians(c[0][1])),
                        c[0][1] - c[-1][1]) * 60.0
        if ho > HO_TOI_DA_NM:
            return None, None, ho
        p = Polygon(c if ho == 0 else c + [c[0]])
        return (p if p.is_valid else p.buffer(0)), "vong_khep_kin", ho
    return None, None, None


def tran_tu_ten(ten: str) -> tuple[float | None, str]:
    """`CTR TÂN SƠN NHẤT 2500FT` -> (2500.0, ly do). Khong co -> (None, '').

    KHONG phai suy doan: chinh nguoi lam du lieu viet tran vao ten placemark
    khi truong `DistVertUpper_Val` bo trong. Ba vung trong nguon dung kieu nay:
    `CTR TAN SON NHAT 2500FT`, `CTR LONG THANH 2500FT`, `TMA TSN 16500FT`.
    Van gan `can_xac_nhan` vi ten khong phai truong du lieu co lieu do.
    """
    import re
    m = re.search(r"(?i)\b([0-9]{3,6})\s*FT\b", ten or "")
    if not m:
        return None, ""
    x = float(m.group(1))
    return x, (f"trần {x:.0f} ft đọc TỪ TÊN vùng ('{ten}') vì trường "
               f"DistVertUpper_Val bỏ trống — tên không phải trường dữ liệu có "
               f"lược đồ, cần xác nhận")


def bo_sung_tu_aip(hinh, tep_aip: Path, nguong_iou: float = 0.99):
    """Tim vung AIP cu co CUNG hinh hoc -> (san_ft, tran_ft, ten_cu, iou).

    Chi muon gioi han cao khi HINH HOC TRUNG KHIT (IoU >= nguong). Muon theo
    TEN thi vo nghia o day: chinh cho hai nguon dat ten khac nhau (va voi Da
    Nang la dat NGUOC nhau) moi sinh ra toan bo mo mau thuan nay.
    """
    from shapely.geometry import shape

    if not tep_aip.exists():
        return None, None, None, 0.0
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from tinh_atwi_moi_co_so import (_dai_cao_tu_chuoi_vertical,
                                     _ft_tu_chuoi_vertical)

    tot = (None, None, None, 0.0)
    for f in json.loads(tep_aip.read_text(encoding="utf-8"))["features"]:
        g = f.get("geometry") or {}
        if g.get("type") not in ("Polygon", "MultiPolygon"):
            continue
        s = shape(g)
        if not s.is_valid:
            s = s.buffer(0)
        u = hinh.union(s).area
        iou = hinh.intersection(s).area / u if u else 0.0
        if iou < nguong_iou or iou <= tot[3]:
            continue
        pr = f["properties"]
        dv = str(pr.get("service", "")).upper()
        if dv == "CTR":
            san, tran = 0.0, _ft_tu_chuoi_vertical(pr.get("vertical"))
        else:
            san, tran, _cx, _ly = _dai_cao_tu_chuoi_vertical(pr.get("vertical"))
        tot = (san, tran, f"{pr.get('name')} ({pr.get('vertical')})", iou)
    return tot


def ban_kinh_nm(s) -> float:
    """Ban kinh tuong duong tu dien tich, hieu chinh theo vi do."""
    km2 = s.area * (111.32 ** 2) * math.cos(math.radians(s.centroid.y))
    return math.sqrt(max(km2, 0.0) / math.pi) / 1.852


def chuoi_vertical(san_ft: float | None, tran_ft: float | None) -> str:
    """Dung lai chuoi `vertical` dung dinh dang cua
    `vietnam_tma_app_control_areas.geojson` de ham cu doc duoc.

    `BoGanCTR._ft_tu_chuoi_vertical` bat `(\\d+ ft)` dau tien, con
    `BoGanTMA._dai_cao_tu_chuoi_vertical` tach o ' - ' CO khoang trang hai ben
    — nen chuoi phai co dung mot dau ' - ' phan cach va moi ve chi mot so ft.
    """
    def ve(x: float | None, la_san: bool) -> str:
        if x is None:
            return "UNKNOWN"
        if la_san and x == 0:
            return "SFC"
        if x >= 20000:                       # tren muc chuyen tiep -> ghi FL
            return f"FL{int(round(x / 100))}"
        return f"{int(round(x))} ft ({int(round(x))} ft)" if False else f"({int(round(x))} ft)"
    return f"{ve(san_ft, True)} - {ve(tran_ft, False)}"


# ==========================================================================
# PHAN 2 — Chay
# ==========================================================================

def nap_arp() -> dict[str, tuple[float, float]]:
    d = json.loads(TEP_ARP.read_text(encoding="utf-8"))
    ra = {}
    for f in d["features"]:
        p, g = f.get("properties") or {}, f.get("geometry") or {}
        if p.get("icao") and g.get("type") == "Point":
            ra[p["icao"].upper()] = (g["coordinates"][1], g["coordinates"][0])
    return ra


def icao_co_vi_tri() -> set[str]:
    ds = json.loads(TEP_VI_TRI.read_text(encoding="utf-8"))
    return {str(p["icao"]).upper() for p in ds if p.get("icao")}


def _hieu_luc(ten: str, ngay: date) -> tuple[bool, str]:
    """`CTR CÀ MAU (Hiệu lực đến 00h00 26/12/2026)` + ngay phan tich ->
    (con hieu luc?, ly do). Khong co moc thoi gian trong ten -> luon hieu luc.
    """
    import re
    m = re.search(r"(?i)hiệu\s*lực\s*(đến|từ)\s*[0-9h:]*\s*"
                  r"([0-9]{1,2})/([0-9]{1,2})/([0-9]{4})", ten)
    if not m:
        return True, ""
    moc = date(int(m.group(4)), int(m.group(3)), int(m.group(2)))
    if m.group(1).lower() == "đến":
        return (ngay < moc,
                f"bản này hiệu lực ĐẾN {moc:%d/%m/%Y}; ngày phân tích "
                f"{ngay:%d/%m/%Y} {'nằm trong' if ngay < moc else 'nằm sau'}")
    return (ngay >= moc,
            f"bản này hiệu lực TỪ {moc:%d/%m/%Y}; ngày phân tích "
            f"{ngay:%d/%m/%Y} {'nằm sau' if ngay >= moc else 'nằm trước'}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--vao", default=str(VAO))
    ap.add_argument("--ra-ctr-tma", default=str(RA_CTR_TMA))
    ap.add_argument("--ra-acc", default=str(RA_ACC))
    ap.add_argument("--ngay", default=NGAY_MAC_DINH,
                    help=f"ngay phan tich (YYYY-MM-DD) de chon ban vung theo "
                         f"hieu luc; mac dinh {NGAY_MAC_DINH}")
    ap.add_argument("--danang", choices=("kmz", "aip"), default="kmz",
                    help="gan nhan CTR/TMA Da Nang theo nguon nao (xem docstring)")
    ap.add_argument("--tep-aip", dest="tep_aip",
                    default=str(REPO / "WebATM" / "static" / "data"
                               / "vietnam_tma_app_control_areas.geojson"))
    ap.add_argument("--tran-thieu", dest="tran_thieu",
                    choices=("trung-vi", "none"), default="trung-vi",
                    help="vung khong nguon nao ghi tran: 'trung-vi' (mac dinh) "
                         "lay trung vi tran cua cac vung cung loai; 'none' de "
                         "trong — khi do vung bi coi la KHONG GIOI HAN TRAN")
    ap.add_argument("--khong-bo-sung-aip", dest="bo_sung_aip",
                    action="store_false",
                    help="KHONG muon gioi han cao tu nguon AIP cu cho cac vung "
                         "KMZ bo trong (mac dinh CO muon khi hinh hoc trung khit)")
    a = ap.parse_args(argv)

    from shapely.geometry import Point

    vao = Path(a.vao)
    ngay = date.fromisoformat(a.ngay)
    arp = nap_arp()
    co_vi_tri = icao_co_vi_tri()

    sb = json.loads((vao / "vungtroi_san_bay.geojson").read_text(encoding="utf-8"))
    dd = json.loads((vao / "vungtroi_duong_dai.geojson").read_text(encoding="utf-8"))

    # ---------------- CTR / TMA ----------------
    ra: list[dict] = []
    bo: list[dict] = []
    van_tay: dict[str, str] = {}


    from nap_kmz_vungtroi_20261221 import loai_vung

    for f in sb["features"]:
        p = f["properties"]
        ten = p["ten"]
        # TEN PLACEMARK CO THE DA MAT trong lan xuat ('Style3' du no la TMA PHU
        # QUOC, mot placemark khong co ten nao ca). Khi ten khong cho ra loai
        # vung thi lui ve thuoc tinh `Name_Txt` — do la ten TRONG CO SO DU LIEU,
        # con ten placemark chi la nhan hien thi. KHONG liet ke tay tung truong
        # hop: dieu kien la "ten khong giai duoc loai MA Name_Txt giai duoc".
        ten_hieu_luc, loai = ten, p["loai"]
        ly_ten = ""
        if loai == "KHAC" and (nt := (p.get("name_txt") or "").strip()):
            if (l2 := loai_vung(nt, {})) != "KHAC":
                ten_hieu_luc, loai = nt, l2
                ly_ten = (f"tên placemark '{ten}' không cho biết loại vùng; "
                          f"đang dùng thuộc tính Name_Txt = '{nt}'")

        if ten_hieu_luc in BO_QUA_TEN or ten_hieu_luc.upper().startswith("ARR "):
            bo.append({"ten": ten, "ly_do": "lớp vẽ phụ trợ / tầng phương thức "
                                            "đến, không phải ranh giới đơn vị ATS"})
            continue

        hinh, cach, ho = _hinh(f["geometry"])
        if hinh is None:
            bo.append({"ten": ten, "ly_do": (
                f"hình học {f['geometry']['type']} không khép kín được thành đa "
                f"giác" + (f" (hở {ho:.2f} NM > ngưỡng {HO_TOI_DA_NM} NM)"
                           if ho else ""))})
            continue

        ok, ly_hl = _hieu_luc(ten, ngay)
        if not ok:
            bo.append({"ten": ten, "ly_do": f"ngoài hiệu lực — {ly_hl}"})
            continue

        if loai not in ("CTR", "TMA"):
            bo.append({"ten": ten, "ly_do": f"loại '{loai}' không phải CTR/TMA"})
            continue

        ben = sorted(k for k, (la, lo) in arp.items() if hinh.contains(Point(lo, la)))
        ung = [k for k in ben if k in co_vi_tri]
        icao = ung[0] if len(ung) == 1 else None

        san_ft, tran_ft = p["san_ft"], p["tran_ft"]
        cx, ly = bool(p["can_xac_nhan"]), [p["ly_do_can_xac_nhan"]]

        # --- (a) tran ghi trong CHINH TEN vung ---
        if tran_ft is None and (t_ten := tran_tu_ten(ten))[0] is not None:
            tran_ft, ly_t = t_ten
            if san_ft is None:
                san_ft = 0.0 if loai == "CTR" else san_ft
            ly.append(ly_t)
            cx = True

        # --- (b) muon gioi han cao cua nguon AIP cu khi HINH HOC TRUNG KHIT ---
        if a.bo_sung_aip and (san_ft is None or tran_ft is None):
            s2, t2, ten_cu, iou = bo_sung_tu_aip(hinh, Path(a.tep_aip))
            if ten_cu and (s2 is not None or t2 is not None):
                thieu = []
                # SAN cua CTR KHONG duoc muon. Vung kiem soat tai san bay theo
                # dinh nghia keo tu MAT DAT len; va trong chinh nguon moi, ca
                # 20 CTR co du lieu deu ghi `DistVertLower_Val = 0`. Muon san
                # khong phai so 0 cho mot CTR la dua mau thuan nhan cua nguon
                # kia vao thanh con so.
                #
                # DA XAY RA THAT: `CTR DA NANG` (vong 8,1 NM) nhan san 2.000 ft
                # vi nguon AIP goi dung hinh do la 'Da Nang - TMA' va cho no san
                # 2.000 ft. Mot CTR sat 2.000 ft thi moi tau bay cat/ha canh deu
                # nam NGOAI CTR — VVDN-TWR se rong, y het loi cu nhung o chieu
                # nguoc lai.
                if san_ft is None and loai == "CTR":
                    san_ft = 0.0
                    if s2 not in (None, 0.0):
                        ly.append(
                            f"BẰNG CHỨNG NHÃN BỊ ĐẢO: vùng AIP cũ trùng khít "
                            f"hình học ('{ten_cu}') ghi sàn {s2:.0f} ft, nhưng "
                            f"vùng kiểm soát tại sân bay (CTR) theo định nghĩa "
                            f"kéo từ mặt đất và cả 20 CTR có dữ liệu trong KMZ "
                            f"21/12/2026 đều ghi sàn 0 — đã đặt sàn 0 ft, KHÔNG "
                            f"mượn {s2:.0f} ft")
                        cx = True
                elif san_ft is None and s2 is not None:
                    san_ft = s2
                    thieu.append(f"sàn {s2:.0f} ft")
                if tran_ft is None and t2 is not None:
                    tran_ft = t2
                    thieu.append(f"trần {t2:.0f} ft")
                if thieu:
                    ly.append(f"KMZ 21/12/2026 bỏ trống giới hạn cao; đang MƯỢN "
                              f"{' và '.join(thieu)} của vùng '{ten_cu}' trong "
                              f"nguồn AIP cũ — hình học hai bên trùng khít "
                              f"(IoU {iou * 100:.2f} %) nên chắc chắn cùng một "
                              f"vùng, nhưng giá trị là của nguồn CŨ")
                    cx = True

        # --- (c) CTR khong co san o bat ky dau -> 0 ft (dinh nghia + 20/20 CTR
        #         co du lieu trong chinh nguon nay deu ghi 0) ---
        if san_ft is None and loai == "CTR":
            san_ft = 0.0
            ly.append("nguồn bỏ trống sàn; đặt 0 ft theo định nghĩa CTR (kéo từ "
                      "mặt đất) và theo chính 20 CTR có dữ liệu trong KMZ "
                      "21/12/2026 — tất cả đều ghi sàn 0")
            cx = True

        # --- Da Nang: dao nhan neu nguoi dung chon nguon AIP ---
        if icao == "VVDN":
            doi = {"CTR": "TMA", "TMA": "CTR"}
            if a.danang == "aip":
                loai = doi[loai]
                ly.append(f"ĐẢO NHÃN theo `--danang aip`: nguồn KMZ 21/12/2026 "
                          f"gọi hình này là '{ten}', nguồn AIP cũ gọi là loại "
                          f"{loai} — hai nguồn gán nhãn NGƯỢC NHAU cho cùng hai "
                          f"hình (IoU 100,00 %)")
            else:
                ly.append(f"Đà Nẵng là điểm hai nguồn MÂU THUẪN: KMZ 21/12/2026 "
                          f"gọi hình {ban_kinh_nm(hinh):.1f} NM này là '{ten}' "
                          f"(loại {loai}), nguồn AIP cũ gọi nó là loại "
                          f"{doi[loai]}. Đang theo nguồn KMZ mới "
                          f"(`--danang kmz`); đổi bằng `--danang aip`")
            cx = True

        if ly_ten:
            ly.append(ly_ten)
            cx = True
        if ly_hl:
            ly.append(ly_hl)
        if cach == "vong_khep_kin":
            ly.append(
                f"nguồn vẽ vùng này bằng <LineString> chứ không phải <Polygon>; "
                + ("vòng kín sẵn (điểm đầu trùng điểm cuối) nên khép lại thành "
                   "đa giác — KHÔNG nội suy thêm đỉnh nào"
                   if ho == 0 else
                   f"vòng hở {ho:.3f} NM (~{ho * 1852:.0f} m) trên vùng bán kính "
                   f"{ban_kinh_nm(hinh):.1f} NM — đã nối điểm cuối về điểm đầu, "
                   f"KHÔNG nội suy đỉnh nào; cần xác nhận"))
            if ho:
                cx = True
        if not ben:
            ly.append("KHÔNG có điểm quy chiếu sân bay nào bên trong đa giác")
        if len(ung) != 1:
            ly.append(f"có {len(ben)} ARP bên trong ({ben}), trong đó "
                      f"{len(ung)} có vị trí trực ({ung}) — chưa giải được 1-1")
            cx = True

        vt = hashlib.sha256(
            json.dumps(f["geometry"]["coordinates"]).encode()).hexdigest()[:12]
        trung = van_tay.get(vt)
        van_tay.setdefault(vt, ten)

        ra.append({
            "type": "Feature",
            "geometry": f["geometry"] if cach == "polygon" else
                        {"type": "Polygon",
                         "coordinates": [list(hinh.exterior.coords)]},
            "properties": {
                "name": ten_hieu_luc,
                "service": loai,
                "vertical": chuoi_vertical(san_ft, tran_ft),
                "san_ft": san_ft,
                "tran_ft": tran_ft,
                "icao": icao,
                "icao_ben_trong": ben,
                "icao_co_vi_tri_truc": ung,
                "ban_kinh_tuong_duong_nm": round(ban_kinh_nm(hinh), 1),
                "ban_kinh_nguon": (f"{p['ban_kinh_goc']} {p['ban_kinh_don_vi']}"
                                   if p.get("ban_kinh_goc") else None),
                "hang_vung_troi": p.get("hang_vung_troi"),
                "ten_placemark": ten,
                "name_txt": p.get("name_txt"),
                "cach_lay_hinh_hoc": cach,
                "van_tay_hinh_hoc": vt,
                "trung_hinh_hoc_voi": trung,
                "nguon": "KMZ VATM 2026-12-21",
                "can_xac_nhan": cx,
                "ly_do_can_xac_nhan": "; ".join(x for x in ly if x),
            },
        })

    # ---------------- Phan khu ACC ----------------
    tan_so: dict[tuple[str, str], str] = {}
    import re
    for f in json.loads(TEP_TAN_SO.read_text(encoding="utf-8"))["features"]:
        pr = f["properties"]
        m = re.search(r"(HN|HCM) ACC Sector\s+(\d+)", pr.get("name", ""))
        if m and pr.get("frequency"):
            tan_so.setdefault(("VVHN" if m.group(1) == "HN" else "VVHM",
                               m.group(2)), pr["frequency"])

    ten_acc = {"HA NOI ACC": ("VVHN", "ACC Hà Nội"),
               "HO CHI MINH ACC": ("VVHM", "ACC Hồ Chí Minh")}

    def _vt(f: dict) -> str:
        return hashlib.sha256(
            json.dumps(f["geometry"]["coordinates"]).encode()).hexdigest()[:12]

    # MANH VO = da giac TRUNG DAU VAN TAY HINH HOC voi mot placemark KHONG
    # mang Ident_Txt cua ACC nao (trong nguon la placemark ten 'NULL').
    #
    # BAY DA DINH, phai ghi lai: ban dau loc manh vo bang "<= 40 dinh". Sai, va
    # sai NANG — phan khu ACC Ho Chi Minh von duoc dung tu MOT NAM DIEM CO TEN
    # nen nhieu khoi that chi co 4-12 dinh. Bo loc do nem mat 13/17 khoi HCM,
    # ACC HCM tu 7 phan khu con 4, va con so ATWI van ra binh thuong. Dem dinh
    # KHONG phai dau hieu cua manh vo; TRUNG VAN TAY moi la.
    vt_manh_vo = {_vt(f) for f in dd["features"]
                  if (f["properties"].get("ident") or "").strip() not in ten_acc}
    acc_ra: list[dict] = []
    acc_bo: list[dict] = []
    for f in dd["features"]:
        p = f["properties"]
        ident = (p.get("ident") or "").strip()
        m = re.fullmatch(r"(?i)\s*SECTOR\s*(\d+)\s*", p.get("ten") or "")
        if ident not in ten_acc or not m:
            acc_bo.append({"ten": p.get("ten"), "ident": ident or None,
                           "so_dinh": p["so_dinh"],
                           "ly_do": ("không phải phân khu ACC (không đọc được "
                                     "Ident_Txt = HA NOI/HO CHI MINH ACC hoặc "
                                     "tên không theo mẫu 'SECTOR <n>')")})
            continue
        if _vt(f) in vt_manh_vo:
            acc_bo.append({"ten": p.get("ten"), "ident": ident,
                           "so_dinh": p["so_dinh"],
                           "ly_do": "mảnh vỡ của lần xuất KMZ — trùng dấu vân "
                                    "tay hình học với một placemark không mang "
                                    "Ident_Txt của ACC nào"})
            continue
        acc, ten = ten_acc[ident]
        pk = m.group(1)
        lo = p["san_ft"] / 100.0 if p["san_ft"] is not None else 0.0
        hi = p["tran_ft"] / 100.0 if p["tran_ft"] is not None else 460.0
        acc_ra.append({
            "type": "Feature",
            "geometry": f["geometry"],
            "properties": {
                "acc": acc, "acc_ten": ten, "phan_khu": pk,
                "khoi": f"{acc} Sector {pk} FL{lo:.0f}-FL{hi:.0f} "
                        f"({p.get('gfid')})",
                "fl_lo": lo, "fl_hi": hi,
                "tan_so": tan_so.get((acc, pk)),
                "nguon": "KMZ VATM 2026-12-21",
                "san_ft_goc": p["san_ft"], "tran_ft_goc": p["tran_ft"],
                "so_dinh": p["so_dinh"],
                "can_xac_nhan": bool(p["can_xac_nhan"]),
                "ly_do_can_xac_nhan": p["ly_do_can_xac_nhan"],
            },
        })

    # ---- Tran con bo trong: TRUNG VI tran cua cac vung CUNG LOAI trong CHINH
    # nguon nay. Lam theo dung tien le da co trong `BoGanCTR` (vong tron thay
    # the lay trung vi tran cua cac CTR that). Khong lam gi ca thi
    # `BoGanCTR.tim` coi vung do la KHONG GIOI HAN TRAN va hut ca tau bay o muc
    # bay duong dai vao CTR — vua thoi phong san bay vua lam rong ACC.
    if a.tran_thieu == "trung-vi":
        for loai_v in ("CTR", "TMA"):
            co = sorted(f["properties"]["tran_ft"] for f in ra
                        if f["properties"]["service"] == loai_v
                        and f["properties"]["tran_ft"] is not None)
            if not co:
                continue
            tv = co[len(co) // 2]
            for f in ra:
                q = f["properties"]
                if q["service"] != loai_v or q["tran_ft"] is not None:
                    continue
                q["tran_ft"] = tv
                q["vertical"] = chuoi_vertical(q["san_ft"], tv)
                q["can_xac_nhan"] = True
                q["ly_do_can_xac_nhan"] = "; ".join(filter(None, [
                    q["ly_do_can_xac_nhan"],
                    f"KHÔNG nguồn nào ghi trần cho vùng này; đang dùng TRUNG VỊ "
                    f"trần của {len(co)} vùng {loai_v} có dữ liệu trong cùng "
                    f"nguồn = {tv:.0f} ft (dải {co[0]:.0f}-{co[-1]:.0f} ft). "
                    f"Đây là giá trị THAY THẾ, không phải trần thật — đổi bằng "
                    f"`--tran-thieu none`"]))

    def ghi(tep: Path, fs: list[dict], meta: dict):
        tep.parent.mkdir(parents=True, exist_ok=True)
        tep.write_text(json.dumps({"type": "FeatureCollection",
                                   "metadata": meta, "features": fs},
                                  ensure_ascii=False), encoding="utf-8")

    ghi(Path(a.ra_ctr_tma), ra, {
        "mo_ta": "CTR + TMA chuẩn hoá từ KMZ VATM 21/12/2026, lược đồ tương "
                 "thích vietnam_tma_app_control_areas.geojson",
        "nguon": "KMZ VATM 2026-12-21",
        "sinh_boi": "FTS Server/tools/gop_vungtroi_20261221.py",
        "ngay_phan_tich": a.ngay,
        "nhan_danang": a.danang,
        "so_feature": len(ra),
        "da_bo": bo,
    })
    ghi(Path(a.ra_acc), acc_ra, {
        "mo_ta": "Phân khu ACC Hà Nội + Hồ Chí Minh từ KMZ VATM 21/12/2026",
        "nguon_hinh_hoc": "KMZ VATM 2026-12-21 — CẢ HAI ACC",
        "nguon_tan_so": "AIP ENR 2.1",
        "sinh_boi": "FTS Server/tools/gop_vungtroi_20261221.py",
        "so_feature": len(acc_ra),
        "da_bo": acc_bo,
    })

    # ---------------- Bao cao + tu kiem chung ----------------
    print(f"Ngay phan tich: {ngay:%d/%m/%Y} | nhan Da Nang: --danang {a.danang}\n")
    print(f"=== CTR / TMA -> {a.ra_ctr_tma} ({len(ra)} vung) ===")
    for f in sorted(ra, key=lambda x: (x["properties"]["service"],
                                       x["properties"]["name"])):
        q = f["properties"]
        print(f"  {q['service']:3s} {q['name'][:30]:30s} {str(q['icao'] or '--'):5s} "
              f"{q['ban_kinh_tuong_duong_nm']:6.1f} NM  "
              f"{str(q['san_ft']):>7s}-{str(q['tran_ft']):>8s} ft  "
              f"{q['cach_lay_hinh_hoc']:14s}"
              f"{'  [CX]' if q['can_xac_nhan'] else ''}")
    print(f"\n  Bo {len(bo)} vung:")
    for b in bo:
        print(f"    - {b['ten'][:36]:36s} {b['ly_do'][:84]}")

    print(f"\n=== Phan khu ACC -> {a.ra_acc} ({len(acc_ra)} khoi) ===")
    import collections
    pk = collections.defaultdict(set)
    khoi = collections.Counter()
    for f in acc_ra:
        q = f["properties"]
        pk[q["acc"]].add(q["phan_khu"])
        khoi[q["acc"]] += 1
    for acc in sorted(pk):
        print(f"  {acc}: {len(pk[acc])} phan khu "
              f"({', '.join(sorted(pk[acc], key=int))}) | {khoi[acc]} khoi")
    print(f"  Bo {len(acc_bo)}:")
    for b in acc_bo:
        print(f"    - {str(b['ten'])[:16]:16s} {str(b['ident'] or '-'):16s} "
              f"{b['so_dinh']:>6d} dinh  {b['ly_do'][:60]}")

    # bat bien
    assert len(pk["VVHN"]) == 4, f"ACC HN phai co 4 phan khu, dang {len(pk['VVHN'])}"
    assert len(pk["VVHM"]) == 7, f"ACC HCM phai co 7 phan khu, dang {len(pk['VVHM'])}"
    assert len(ra) + len(bo) == len(sb["features"]), (
        f"mat mau: {len(ra)}+{len(bo)} != {len(sb['features'])}")
    assert len(acc_ra) + len(acc_bo) == len(dd["features"]), (
        f"mat mau ACC: {len(acc_ra)}+{len(acc_bo)} != {len(dd['features'])}")

    icao_ctr = {f["properties"]["icao"] for f in ra
                if f["properties"]["service"] == "CTR" and f["properties"]["icao"]}
    thieu = sorted(co_vi_tri - icao_ctr - {"VVHN", "VVHM"})
    print(f"\nTu kiem chung:")
    print(f"  bao toan vung san bay : {len(ra)} giu + {len(bo)} bo "
          f"= {len(sb['features'])} OK")
    print(f"  bao toan vung ACC     : {len(acc_ra)} giu + {len(acc_bo)} bo "
          f"= {len(dd['features'])} OK")
    print(f"  co so co da giac CTR  : {len(icao_ctr)}")
    print(f"  co so THIEU da giac CTR: {thieu if thieu else 'khong con'}")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    sys.exit(main())
