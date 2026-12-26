"""Doi chieu gioi han cao TMA/CTR giua BO KMZ 21/12/2026 va AIP Viet Nam.

Sinh `docs/DOI_CHIEU_AIP_VUNGTROI.md`.

HAI NGUON, HAI CACH LAY — phai doc ky cho nay:

  * **Cot KMZ**: do TRUC TIEP tu `FTS Server/data/vungtroi_20261221/
    ctr_tma_chuan.geojson` ngay trong script nay (ban kinh nho nhat / lon nhat
    / tuong duong tu dien tich, san va tran). KHONG go tay con so nao.

  * **Cot AIP**: la HANG SO trong `AIP` duoi day, chep nguyen van tu eAIP Viet
    Nam chu ky AIRAC hieu luc 24/12/2026. Day la du lieu NGOAI kho ma, khong
    the tinh ra duoc, nen phai go — bu lai, MOI dong deu mang `nguon` (URL +
    muc) va `hieu_luc`. Phep quy doi m -> ft va KM -> NM thi script tu tinh,
    khong go tay.

Quy tac: cho nao KHONG tra duoc thi ghi dung chu `KHONG TRA DUOC` kem ly do,
TUYET DOI khong suy doan. Cho nao hai nguon lech nhau thi NEU CA HAI.

Chay:
    .venv/Scripts/python.exe "FTS Server/tools/doi_chieu_aip_vungtroi.py"
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

GOC = Path(__file__).resolve().parents[2]
TEP_KMZ = GOC / "FTS Server/data/vungtroi_20261221/ctr_tma_chuan.geojson"
TEP_ARP = GOC / "WebATM/static/data/vatm_kmz/vatm_aerodromes.geojson"
RA = GOC / "docs/DOI_CHIEU_AIP_VUNGTROI.md"

M_SANG_FT = 1.0 / 0.3048
KM_SANG_NM = 1.0 / 1.852
NM_SANG_KM = 1.852

#: Chu ky AIRAC cua ban eAIP da doc.
AIRAC = "hiệu lực 24/12/2026"
URL_GOC = ("https://aim.vatm.vn/images/stories/vnaic.vn/SanPhamDichVu/"
           "AIPVietNam/AIP/2026-12-24-AIRAC/html/eAIP/")

#: AIP Viet Nam — chep nguyen van. `san_m` / `tran_m` la gia tri GOC theo don
#: vi AIP in ra; `ban_kinh_km` la gioi han ngang khi AIP cho duoi dang vong
#: tron. None = AIP khong in gia tri do.
#:
#: `ten_aip` la ten AIP DUNG, khong phai ten trong KMZ — day chinh la cho hai
#: nguon lech nhau o Da Nang.
AIP: list[dict] = [
    # ---- CTR / vung troi san bay (AD 2.17) ----
    {"khoa": "VVTS/CTR", "ten_aip": "Tan Son Nhat CTR", "muc": "AD 2.17 VVTS",
     "tep": "VV-AD-2.VVTS-en-GB.html", "hang": "C",
     "ngang": "vòng tròn bán kính 10 KM tâm DVOR/DME TSH", "ban_kinh_km": 10.0,
     "san_m": 0.0, "san_ghi": "SFC", "tran_m": 750.0, "tran_ft_in": 2500.0, "tran_ghi": "750 M (2 500 FT)"},
    {"khoa": "VVNB/CTR", "ten_aip": "Noi Bai CTR", "muc": "AD 2.17 VVNB",
     "tep": "VV-AD-2.VVNB-en-GB.html", "hang": "C",
     "ngang": "vòng tròn bán kính 30 KM tâm DVOR/DME NOB", "ban_kinh_km": 30.0,
     "san_m": 0.0, "san_ghi": "SFC", "tran_m": 2150.0, "tran_ft_in": 7000.0,
     "tran_ghi": "2 150 M (7000 FT)"},
    {"khoa": "VVDN/CTR", "ten_aip": "Da Nang CTR", "muc": "AD 2.17 VVDN",
     "tep": "VV-AD-2.VVDN-en-GB.html", "hang": "C",
     "ngang": "vòng tròn bán kính 60 KM tâm DVOR/DME DAN", "ban_kinh_km": 60.0,
     "san_m": 0.0, "san_ghi": "SFC", "tran_m": 2750.0,
     "tran_ghi": "2 750 M (trừ vùng trời do Phu Bai TWR kiểm soát)"},
    {"khoa": "VVCR/CTR", "ten_aip": "VVCR TWR (AIP không dùng chữ “CTR”)",
     "muc": "AD 2.17 VVCR", "tep": "VV-AD-2.VVCR-en-GB.html", "hang": "D",
     "ngang": "vòng tròn bán kính 15 KM (8 NM) tâm ARP, trừ khu vực Cam Ranh GCU",
     "ban_kinh_km": 15.0,
     "san_m": 0.0, "san_ghi": "SFC", "tran_m": 750.0, "tran_ft_in": 2500.0,
     "tran_ghi": "750 M (2 500 FT)"},
    {"khoa": "VVPQ/CTR", "ten_aip": "Phu Quoc CTR", "muc": "AD 2.17 VVPQ",
     "tep": "VV-AD-2.VVPQ-en-GB.html", "hang": "D",
     "ngang": "đa giác qua NUMDIT – OSOTAT – TIHAN – HOTUN; đoạn TIHAN–HOTUN là "
              "nửa đường tròn bán kính 40 KM tâm ARP",
     "ban_kinh_km": None,
     "san_m": 0.0, "san_ghi": "SFC", "tran_m": 2590.0, "tran_ft_in": 8500.0,
     "tran_ghi": "2 590 M (8 500 FT) AMSL, trừ khu vực Phu Quoc GCU"},
    {"khoa": "VVCI/CTR", "ten_aip": "Cat Bi CTR", "muc": "AD 2.17 VVCI",
     "tep": "VV-AD-2.VVCI-en-GB.html", "hang": "D",
     "ngang": "vòng tròn bán kính 30 KM tâm ARP (trừ CTA sân bay Kiến An)",
     "ban_kinh_km": 30.0,
     "san_m": None,
     "san_ghi": "**KHÔNG TRA ĐƯỢC** — AD 2.17 chỉ in trần, không in sàn; đã đối "
                "chiếu hai chu kỳ (12/2026 và 10/2025), cả hai đều không in",
     "tran_m": 1500.0, "tran_ghi": "1 500 M above MSL"},
    {"khoa": "VVVD/CTR", "ten_aip": "Van Don CTR", "muc": "AD 2.17 VVVD",
     "tep": "VV-AD-2.VVVD-en-GB.html", "hang": "D",
     "ngang": "vòng tròn bán kính 30 KM tâm DVOR/DME VDO", "ban_kinh_km": 30.0,
     "san_m": 0.0, "san_ghi": "GND/Water", "tran_m": 2750.0, "tran_ft_in": 9000.0,
     "tran_ghi": "2 750 M (9 000 FT) AMSL"},
    {"khoa": "VVRG/CTR", "ten_aip": "Rach Gia CTR", "muc": "AD 2.17 VVRG",
     "tep": "VV-AD-2.VVRG-en-GB.html", "hang": "D",
     "ngang": "vòng tròn bán kính 30 KM tâm NDB “RG”", "ban_kinh_km": 30.0,
     "san_m": 0.0, "san_ghi": "SFC", "tran_m": 1200.0, "tran_ghi": "1 200 M"},
    # ---- TMA / APP (ENR 2.1) ----
    {"khoa": "VVNB/TMA", "ten_aip": "NOI BAI TMA", "muc": "ENR 2.1",
     "tep": "VV-ENR-2.1-en-GB.html", "hang": "C",
     "ngang": "vòng tròn bán kính 75 KM (40 NM) tâm NOB DVOR/DME, trừ Noi Bai "
              "ARR/TWR và TWR Gia Lâm, Kép, Hoà Lạc, Kiến An",
     "ban_kinh_km": 75.0,
     "san_m": 750.0, "san_ghi": "750 M", "tran_m": 4700.0, "tran_fl": 155,
     "tran_ghi": "FL 155 (4 700 M)"},
    {"khoa": "VVTS/TMA", "ten_aip": "Tan Son Nhat TMA", "muc": "ENR 2.1",
     "tep": "VV-ENR-2.1-en-GB.html", "hang": "C",
     "ngang": "vòng tròn bán kính 75 KM (40 NM) tâm DVOR/DME TSH, trừ vùng trời "
              "Biên Hoà, Vũng Tàu, Tân Sơn Nhất và phần trong Phnom Penh FIR",
     "ban_kinh_km": 75.0,
     "san_m": 600.0, "san_ghi": "600 M", "tran_m": 5050.0, "tran_fl": 166,
     "tran_ghi": "FL 166 (5 050 M)"},
    {"khoa": "VVDN/TMA", "ten_aip": "DA NANG APP (AIP **không** gọi là “TMA”)",
     "muc": "ENR 2.1", "tep": "VV-ENR-2.1-en-GB.html", "hang": "không in",
     "ngang": "vòng tròn bán kính 60 KM tâm DAN DVOR/DME", "ban_kinh_km": 60.0,
     "san_m": 600.0, "san_ghi": "600 M (2 000 FT)", "tran_m": 2750.0, "tran_ft_in": 9000.0,
     "tran_ghi": "2 750 M (9 000 FT), trừ khu vực Da Nang TWR, Chu Lai TWR, "
                 "Phu Bai TWR"},
    {"khoa": "VVCR/TMA", "ten_aip": "Cam Ranh Approach (Cam Ranh APP)",
     "muc": "ENR 2.1", "tep": "VV-ENR-2.1-en-GB.html", "hang": "không in",
     "ngang": "đa giác 13 điểm WGS-84, tầm tới 74 KM", "ban_kinh_km": None,
     "san_m": None,
     "san_ghi": "**BẬC THANG**, không phải một mốc: 750 M trong R15 KM · "
                "450 M trong vành 15–30 KM · 750 M trong vành 30–74 KM",
     "tran_m": 4700.0, "tran_fl": 155, "tran_ghi": "FL 155 (4 700 M)"},
    {"khoa": "VVPQ/TMA", "ten_aip": "KHÔNG CÓ", "muc": "ENR 2.1",
     "tep": "VV-ENR-2.1-en-GB.html", "hang": "—",
     "ngang": "**AIP chu kỳ này KHÔNG công bố TMA/APP cho Phú Quốc**",
     "ban_kinh_km": None, "san_m": None, "san_ghi": "—", "tran_m": None,
     "tran_ghi": "—"},
    {"khoa": "VVCI/TMA", "ten_aip": "KHÔNG CÓ", "muc": "ENR 2.1",
     "tep": "VV-ENR-2.1-en-GB.html", "hang": "—",
     "ngang": "**AIP chu kỳ này KHÔNG công bố TMA/APP cho Cát Bi** — chỉ có "
              "Cat Bi CTR và Van Don CTR riêng biệt, bán kính 30 KM mỗi vùng",
     "ban_kinh_km": None, "san_m": None, "san_ghi": "—", "tran_m": None,
     "tran_ghi": "—"},
]

#: Anh xa ten vung trong KMZ -> khoa doi chieu. Lap bang TEN vi KMZ co vung
#: khong co thuoc tinh `icao` (chinh la TMA CÁT BI).
KMZ_SANG_KHOA = {
    "CTR TÂN SƠN NHẤT 2500FT": "VVTS/CTR", "CTR NỘI BÀI": "VVNB/CTR",
    "CTR ĐÀ NẴNG": "VVDN/CTR", "CTR CAM RANH": "VVCR/CTR",
    "CTR PHÚ QUỐC": "VVPQ/CTR", "CTR CÁT BI": "VVCI/CTR",
    "CTR VÂN ĐỒN": "VVVD/CTR", "CTR RẠCH GIÁ": "VVRG/CTR",
    "TMA NỘI BÀI": "VVNB/TMA", "TMA TSN 16500FT": "VVTS/TMA",
    "TMA ĐÀ NẴNG": "VVDN/TMA", "TMA CAM RANH": "VVCR/TMA",
    "TMA PHÚ QUỐC": "VVPQ/TMA", "TMA CÁT BI": "VVCI/TMA",
}

#: ARP dung lam tam do ban kinh cho tung khoa (vung dung chung lay san dau).
TAM_DO = {"VVCI/TMA": "VVCI"}


def vn(x, nd=1) -> str:
    if x is None:
        return "—"
    s = f"{float(x):,.{nd}f}"
    return s.replace(",", "⁣").replace(".", ",").replace("⁣", ".")


def kc_nm(la1, lo1, la2, lo2) -> float:
    r = 6371.0
    p1, p2 = math.radians(la1), math.radians(la2)
    a = (math.sin(math.radians(la2 - la1) / 2) ** 2
         + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lo2 - lo1) / 2) ** 2)
    return (2 * r * math.asin(math.sqrt(a))) / NM_SANG_KM


def nap_arp() -> dict:
    ra = {}
    for f in json.loads(TEP_ARP.read_text(encoding="utf-8"))["features"]:
        g = f.get("geometry") or {}
        ic = (f.get("properties") or {}).get("icao")
        if ic and g.get("type") == "Point":
            ra[ic.upper()] = (g["coordinates"][1], g["coordinates"][0])
    return ra


def do_kmz() -> dict:
    """{khoa: {...}} — DO TRUC TIEP tren da giac KMZ, khong go tay."""
    from shapely.geometry import shape

    arp = nap_arp()
    ra = {}
    for f in json.loads(TEP_KMZ.read_text(encoding="utf-8"))["features"]:
        p = f.get("properties") or {}
        g = f.get("geometry") or {}
        khoa = KMZ_SANG_KHOA.get(str(p.get("name") or ""))
        if not khoa or g.get("type") != "Polygon":
            continue
        h = shape(g)
        icao = TAM_DO.get(khoa) or (p.get("icao") or khoa.split("/")[0])
        tam = arp.get(str(icao).upper()) or (h.centroid.y, h.centroid.x)
        ds = [kc_nm(tam[0], tam[1], y, x) for x, y in h.exterior.coords]
        dt_nm2 = h.area * 3600.0 * math.cos(math.radians(h.centroid.y))
        ra[khoa] = {
            "ten": p.get("name"), "icao": p.get("icao"),
            "san_ft": p.get("san_ft"), "tran_ft": p.get("tran_ft"),
            "r_min": min(ds), "r_max": max(ds),
            "r_td": math.sqrt(max(dt_nm2, 0.0) / math.pi),
            "can_xac_nhan": bool(p.get("can_xac_nhan")),
            "ly_do": str(p.get("ly_do_can_xac_nhan") or ""),
        }
    return ra


def tran_aip_ft(a: dict) -> float | None:
    """Tran AIP quy ve ft — LAY GIA TRI CO THAM QUYEN, khong phai phep quy doi
    may moc tu met.

    AIP in gioi han cao theo BA kieu, va chon nham kieu se de ra chenh lech
    ao hang chuc ft:
      1. Muc bay (`FL 155`) — gia tri co tham quyen la **FL x 100 ft**
         (15 500 ft). Con so met di kem (`4 700 M`) la ban LAM TRON cua chinh
         AIP: 15 500 ft = 4 724,4 m, AIP ghi 4 700 m. Lay 4 700 m x 3,28084 =
         15 420 ft roi so voi 15 500 ft se ra "lech 80 ft" — hoan toan ao.
      2. Met KEM ft (`750 M (2 500 FT)`) — gia tri co tham quyen la **met**,
         nhung con so ft do chinh AIP in ra moi la cai de doi chieu voi mot
         nguon khac cung dung ft. 750 m = 2 460,6 ft, AIP ghi 2 500 ft.
      3. Chi co met (`1 200 M`) — quy doi 1 m = 3,280 84 ft.
    """
    if a.get("tran_fl") is not None:
        return float(a["tran_fl"]) * 100.0
    if a.get("tran_ft_in") is not None:
        return float(a["tran_ft_in"])
    return float(a["tran_m"]) * M_SANG_FT if a.get("tran_m") is not None else None


def _lech(kmz_ft, a: dict) -> str:
    """Chenh lech tran giua hai nguon, tinh bang script."""
    aip_ft = tran_aip_ft(a)
    if kmz_ft is None or aip_ft is None:
        return "—"
    d = float(kmz_ft) - aip_ft
    if abs(d) < 1.0:
        return "**khớp**"
    # Hai nguon cung mot gia tri met, chenh chi do lam tron ft <-> m
    if (a.get("tran_m") is not None
            and abs(float(kmz_ft) - float(a["tran_m"]) * M_SANG_FT) < 1.0):
        return "**khớp** (cùng giá trị mét)"
    return f"**{vn(d, 0)} ft**"


def main() -> int:
    kmz = do_kmz()
    L: list[str] = []
    w = L.append

    w("# Đối chiếu giới hạn cao TMA/CTR — bộ KMZ 21/12/2026 so với AIP Việt Nam")
    w("")
    w(f"> Sinh tự động bởi `FTS Server/tools/doi_chieu_aip_vungtroi.py`. "
      f"**Cột KMZ** do script đo trực tiếp trên `{TEP_KMZ.relative_to(GOC)}` "
      f"(bán kính nhỏ nhất / lớn nhất / tương đương từ diện tích, sàn, trần) — "
      f"không gõ tay. **Cột AIP** chép nguyên văn từ eAIP Việt Nam, mỗi dòng có "
      f"đường dẫn và mục; phép quy đổi m → ft và KM → NM do script tính.")
    w("")
    w("## 1. Nguồn AIP")
    w("")
    w("| Hạng mục | Nội dung |")
    w("|---|---|")
    w(f"| Bản AIP đã đọc | eAIP Việt Nam, chu kỳ **AIRAC {AIRAC}** |")
    w(f"| Thư mục gốc | `{URL_GOC}` |")
    w("| Mục đã đọc | **ENR 2.1** (FIR/UIR/TMA/CTA), **ENR 1.4** (phân loại "
      "vùng trời), **AD 2.17** của VVTS · VVNB · VVDN · VVCR · VVPQ · VVCI · "
      "VVVD · VVRG · VVPB |")
    w("| Truy cập | `vaip.vn` và `aip.vatm.vn` **không kết nối được** (mã curl "
      "000, không phải chặn đăng nhập). Truy cập được qua host `aim.vatm.vn` ở "
      "mức tệp, **không cần đăng nhập**. Host `vnaic.vn` cùng đường dẫn thì "
      "chuyển hướng về cổng tin tức — là **bẫy**, phải dùng `aim.vatm.vn`. |")
    w("| Mẫu URL | `<thư mục gốc>/VV-<MỤC>-en-GB.html`, ví dụ `VV-ENR-2.1-en-GB.html`, "
      "`VV-AD-2.VVDN-en-GB.html` (hậu tố `-AIRAC` trong tên thư mục là bắt buộc) |")
    w("")
    w("**Quy đổi dùng trong tài liệu này** (script tính, không gõ tay): "
      + " · ".join(f"{m:,.0f} m = {vn(m * M_SANG_FT, 1)} ft".replace(",", ".")
                   for m in (2750, 2590, 2150, 1500, 1200, 750, 600, 450))
      + " · " + " · ".join(f"{k:g} KM = {vn(k * KM_SANG_NM, 2)} NM"
                           for k in (10, 15, 30, 60, 74, 75)))
    w("")

    # ---------------- bang doi chieu ----------------
    w("## 2. Bảng đối chiếu")
    w("")
    w("| Vùng | Tên theo AIP | Giới hạn ngang theo AIP | Bán kính AIP (NM) | "
      "Bán kính KMZ (NM, nhỏ–lớn / tương đương) | Sàn AIP | Sàn KMZ (ft) | "
      "Trần AIP | Trần KMZ (ft) | Lệch trần | Mục AIP |")
    w("|---|---|---|---:|---|---|---:|---|---:|---:|---|")
    for a in AIP:
        k = kmz.get(a["khoa"])
        bk_aip = (vn(a["ban_kinh_km"] * KM_SANG_NM, 2)
                  if a["ban_kinh_km"] else "—")
        bk_kmz = (f"{vn(k['r_min'], 1)}–{vn(k['r_max'], 1)} / {vn(k['r_td'], 1)}"
                  if k else "**không có trong KMZ**")
        w(f"| `{a['khoa']}` | {a['ten_aip']} | {a['ngang']} | {bk_aip} | {bk_kmz} "
          f"| {a['san_ghi']} | {vn(k['san_ft'], 0) if k and k['san_ft'] is not None else '—'} "
          f"| {a['tran_ghi']} | "
          f"{vn(k['tran_ft'], 0) if k and k['tran_ft'] is not None else '—'} | "
          f"{_lech(k['tran_ft'] if k else None, a)} | "
          f"[{a['muc']}]({URL_GOC}{a['tep']}) |")
    w("")
    thieu = sorted(set(kmz) - {a["khoa"] for a in AIP})
    if thieu:
        w(f"> Vùng có trong KMZ nhưng **chưa đối chiếu** trong bảng trên: "
          f"{', '.join('`' + x + '`' for x in thieu)}.")
        w("")

    # ---------------- hai tranh chap ----------------
    w("## 3. Hai điểm hai nguồn mâu thuẫn — AIP phân xử")
    w("")
    w("### 3.1 Đà Nẵng — vùng ~32,4 NM là **CTR**, không phải TMA")
    w("")
    kdn_c, kdn_t = kmz.get("VVDN/CTR"), kmz.get("VVDN/TMA")
    w(f"KMZ 21/12/2026 tự mâu thuẫn: tên placemark ghi `TMA ĐÀ NẴNG` còn thuộc "
      f"tính `Name_Txt` ghi `CTR ĐÀ NẴNG`. **AIP đứng về phía `Name_Txt`.** Ba "
      f"chứng cứ độc lập trong cùng một chu kỳ AIP:")
    w("")
    w(f"1. **AD 2.17 VVDN** gọi đích danh *“Da Nang CTR: A circle radius 60 KM, "
      f"centred at DVOR/DME DAN”*. 60 KM = **{vn(60 * KM_SANG_NM, 2)} NM** — "
      f"khớp đa giác KMZ đo được **{vn(kdn_t['r_td'], 1)} NM** "
      f"({vn(kdn_t['r_min'], 1)}–{vn(kdn_t['r_max'], 1)} NM)."
      if kdn_t else "1. **AD 2.17 VVDN** — *“Da Nang CTR: A circle radius 60 KM”*.")
    w(f"2. **ENR 1.4** (phân loại vùng trời) liệt kê dứt khoát: Class C — "
      f"*“**TMA: Noi Bai, Tan Son Nhat. CTR: Noi Bai, Tan Son Nhat, Da Nang**”*, "
      f"và Class D *“…(except **CTR of Noi Bai, Da Nang, Tan Son Nhat**)”*. "
      f"Tức AIP chỉ thừa nhận **đúng hai TMA** trên cả nước (Nội Bài, Tân Sơn "
      f"Nhất) và xếp Đà Nẵng vào nhóm **CTR**.")
    w("3. **ENR 2.1** không có mục nào tên “Da Nang TMA” — chỉ có **“DA NANG APP”**.")
    w("")
    w(f"**Vì sao KMZ có hai vùng gần trùng trần** "
      f"({vn(kdn_c['tran_ft'], 0) if kdn_c else '—'} ft và "
      f"{vn(kdn_t['tran_ft'], 0) if kdn_t else '—'} ft): AIP công bố **cùng một "
      f"vòng tròn 60 KM** thành **hai lớp cao độ chồng nhau** — `Da Nang CTR` "
      f"(SFC – 2 750 M) và `DA NANG APP` (600 M – 2 750 M). Hai con số "
      f"9.022 và 9.000 ft **không phải hai trần khác nhau**: cùng là **2 750 M** "
      f"(2 750 ÷ 0,3048 = {vn(2750 * M_SANG_FT, 1)} ft; “9 000 FT” là cách làm "
      f"tròn của chính AIP, AIP cũng in “9 000 FT” cho 2 750 M ở Vân Đồn). "
      f"Khác biệt thật duy nhất giữa hai lớp là **SÀN**.")
    w("")
    w(f"**Điều này ảnh hưởng số liệu ATWI thế nào.** Bộ tính xếp đa giác "
      f"{vn(kdn_c['r_td'], 1) if kdn_c else '—'} NM (`CTR ĐÀ NẴNG`) cho "
      f"`VVDN-TWR` và đa giác {vn(kdn_t['r_td'], 1) if kdn_t else '—'} NM "
      f"(`TMA ĐÀ NẴNG`) cho `VVDN-APP`. Về **hình học khai thác**, cách chia đó "
      f"**khớp AIP**: vòng trong thuộc đài chỉ huy, vành ngoài thuộc tiếp cận, "
      f"đúng như `DA NANG APP` bán kính 60 KM của ENR 2.1. Chỗ **lệch thật** là "
      f"**SÀN**: KMZ ghi sàn 0 ft cho vùng tiếp cận, AIP ghi **600 M "
      f"({vn(600 * M_SANG_FT, 0)} ft)**. Vì thứ tự ưu tiên của bộ tính là "
      f"CTR → TMA, phần lệch chỉ nằm ở vành ngoài CTR và **dưới "
      f"{vn(600 * M_SANG_FT, 0)} ft** — là dải mà tàu bay hầu như không bay ở "
      f"cự ly 8–32 NM cách sân. **Chưa đổi dữ liệu**: tên vùng thì AIP đúng, "
      f"nhưng việc đổi nhãn CTR/TMA sẽ đảo vai hai đơn vị `VVDN-TWR` và "
      f"`VVDN-APP`, nên phải để đơn vị ban hành KMZ xác nhận trước.")
    w("")
    w("### 3.2 Cam Ranh — trần FL 155 **đúng**, sàn là **bậc thang** chứ không "
      "phải một mốc")
    w("")
    kcr = kmz.get("VVCR/TMA")
    w(f"KMZ 21/12/2026 **bỏ trống** giới hạn cao của `TMA CAM RANH`; bộ tính "
      f"đang mượn sàn {vn(kcr['san_ft'], 0) if kcr else '—'} ft và trần "
      f"{vn(kcr['tran_ft'], 0) if kcr else '—'} ft của nguồn AIP cũ trong kho mã. "
      f"Đối chiếu AIP hiện hành:")
    w("")
    w(f"- **Trần: AIP ghi FL 155 (4 700 M = {vn(4700 * M_SANG_FT, 0)} ft).** "
      f"Giá trị {vn(kcr['tran_ft'], 0) if kcr else '—'} ft đang dùng là **ĐÚNG**, "
      f"khớp AIP hiện hành. Chấm dứt nghi vấn ở đây.")
    w(f"- **Sàn: AIP ghi BA BẬC theo bán kính**, không phải một mốc: "
      f"**750 M ({vn(750 * M_SANG_FT, 0)} ft)** trong vòng tròn R = 15 KM; "
      f"**450 M ({vn(450 * M_SANG_FT, 0)} ft)** trong vành 15–30 KM; "
      f"**750 M** trong vành 30–74 KM. Chuỗi `450-750 m (1500-2500 ft)` của "
      f"nguồn cũ **không phải khoảng bất định** mà là ba bậc này bị ép thành "
      f"một chuỗi.")
    w(f"- Giá trị {vn(kcr['san_ft'], 0) if kcr else '—'} ft đang dùng là làm "
      f"tròn của **450 M** và **chỉ đúng cho vành 15–30 KM**. Phần trong 15 KM "
      f"và phần ngoài 30 KM có sàn **750 M = {vn(750 * M_SANG_FT, 0)} ft**, tức "
      f"sàn phẳng đang **đặt thấp hơn AIP khoảng {vn(750 * M_SANG_FT - 1500, 0)} ft** "
      f"trên phần lớn diện tích vùng. Hệ quả: một số mẫu ở dải "
      f"1.500–2.460 ft đang được tính cho `VVCR-APP` trong khi theo AIP chúng "
      f"nằm **dưới sàn** vùng tiếp cận.")
    w(f"- Các ô mô tả cấu trúc Cam Ranh APP trong eAIP mang chú thích "
      f"*“Effective date: 11 JUN 2026”* — cấu trúc này vừa được sửa giữa năm 2026.")
    w("")
    w(f"**CTR Cam Ranh thì khớp hoàn toàn.** AD 2.17 VVCR: vòng tròn 15 KM "
      f"(= {vn(15 * KM_SANG_NM, 2)} NM), SFC – 750 M (2 500 FT), Class D. KMZ "
      f"đo được bán kính {vn(kmz['VVCR/CTR']['r_td'], 1)} NM và trần "
      f"{vn(kmz['VVCR/CTR']['tran_ft'], 0)} ft — **khớp cả hai**."
      if kmz.get("VVCR/CTR") else "")
    w("")

    # ---------------- lech ngoai hai tranh chap ----------------
    w("## 4. Những chỗ lệch khác mà AIP phát hiện ra")
    w("")
    w("Phần này **không nằm trong câu hỏi ban đầu** nhưng xuất hiện khi đối "
      "chiếu, và lệch đủ lớn để phải nêu. **Chưa sửa dữ liệu** — theo nguyên tắc "
      "nêu cả hai nguồn, chỉ chọn một bên khi bên đó rõ ràng mới hơn.")
    w("")
    # Liet ke TU DONG moi dong lech, khong chon tay: chon tay thi mot vung moi
    # lech se im lang troi qua dung nhu ba don vi tung bien mat.
    w("| Vùng | KMZ 21/12/2026 | AIP (AIRAC 24/12/2026) | Lệch bán kính | Lệch trần |")
    w("|---|---|---|---:|---:|")
    n_lech = 0
    for a in AIP:
        khoa = a["khoa"]
        k = kmz.get(khoa)
        if not k:
            continue
        aip_ft = tran_aip_ft(a)
        d_tran = (None if (aip_ft is None or k["tran_ft"] is None)
                  else float(k["tran_ft"]) - aip_ft)
        bk_a_nm = (a["ban_kinh_km"] * KM_SANG_NM) if a["ban_kinh_km"] else None
        d_bk = None if bk_a_nm is None else k["r_td"] - bk_a_nm
        # "Lech" = tran chenh qua 50 ft (bo qua chenh do lam tron m <-> ft),
        # hoac ban kinh tuong duong chenh qua 10 %.
        lech_tran = d_tran is not None and abs(d_tran) > 50.0
        lech_bk = d_bk is not None and bk_a_nm and abs(d_bk) / bk_a_nm > 0.10
        if not (lech_tran or lech_bk):
            continue
        n_lech += 1
        bk_a = (f"R = {vn(bk_a_nm, 2)} NM" if bk_a_nm else "đa giác")
        tr_a = f"trần {vn(aip_ft, 0)} ft" if aip_ft is not None else "trần —"
        w(f"| `{khoa}` ({a['ten_aip'].split(' (')[0]}) | R ≈ "
          f"{vn(k['r_td'], 1)} NM, trần "
          f"{vn(k['tran_ft'], 0) if k['tran_ft'] is not None else '—'} ft | "
          f"{bk_a}, {tr_a} | "
          f"{('**' + vn(d_bk, 1) + ' NM**') if lech_bk else '—'} | "
          f"{('**' + vn(d_tran, 0) + ' ft**') if lech_tran else '—'} |")
    w("")
    w(f"> Bảng trên do script **tự lọc**, không chọn tay: liệt kê mọi vùng có "
      f"trần chênh quá 50 ft (bỏ qua chênh do làm tròn m ↔ ft) hoặc bán kính "
      f"tương đương chênh quá 10 %. Có **{n_lech}** vùng như vậy.")
    w("")
    kci, kvd = kmz.get("VVCI/CTR"), kmz.get("VVVD/CTR")
    if kci and kvd:
        w(f"**Nặng nhất là Cát Bi và Vân Đồn.** AIP cho cả hai bán kính **30 KM "
          f"= {vn(30 * KM_SANG_NM, 2)} NM**, trong khi KMZ vẽ đa giác bán kính "
          f"tương đương **{vn(kci['r_td'], 1)} NM** và **{vn(kvd['r_td'], 1)} NM** "
          f"— tức diện tích chỉ bằng khoảng "
          f"**1/{(30 * KM_SANG_NM / kci['r_td']) ** 2:.0f}** vùng AIP. Trần cũng "
          f"lệch: AIP ghi Cát Bi **1 500 M = {vn(1500 * M_SANG_FT, 0)} ft** và "
          f"Vân Đồn **2 750 M = {vn(2750 * M_SANG_FT, 0)} ft**, KMZ ghi cả hai "
          f"là {vn(kci['tran_ft'], 0)} ft (= 2 150 m, đúng bằng trần Nội Bài — "
          f"dấu hiệu của giá trị thay thế chứ không phải giá trị đo).")
        w("")
        w(f"Ảnh hưởng tới ATWI: vì phép cắt 8 NM (bàn giao cho TWR) lớn hơn "
          f"chính bán kính CTR mà KMZ vẽ ({vn(kci['r_td'], 1)} NM < 8 NM), "
          f"**toàn bộ CTR Cát Bi và CTR Vân Đồn của KMZ nằm trọn trong phần đã "
          f"bàn giao**, nên hai đa giác này **không đóng góp mẫu nào**. Nếu dùng "
          f"bán kính AIP {vn(30 * KM_SANG_NM, 2)} NM thì sẽ còn vành 8–"
          f"{vn(30 * KM_SANG_NM, 1)} NM có tải thật. Hiện tải của hai cơ sở đến "
          f"**hoàn toàn từ vùng tiếp cận dùng chung `TMA CÁT BI`**.")
        w("")
    w("**`TMA CÁT BI` và `TMA PHÚ QUỐC` không tồn tại trong AIP.** ENR 2.1 chu "
      "kỳ này chỉ công bố bốn vùng tiếp cận: NOI BAI TMA, Tan Son Nhat TMA, "
      "DA NANG APP, Cam Ranh APP. Hai đa giác kia là dữ liệu **chỉ có ở KMZ**. "
      "Với Cát Bi – Vân Đồn, người dùng đã xác nhận đây là **một phân khu tiếp "
      "cận phụ trách cả hai sân**, nên bộ tính vẫn dùng — nhưng **không viện "
      "dẫn được AIP** cho ranh giới và giới hạn cao của nó.")
    w("")

    # ---------------- khong tra duoc ----------------
    w("## 5. Những chỗ KHÔNG TRA ĐƯỢC")
    w("")
    w("| Hạng mục | Lý do |")
    w("|---|---|")
    w("| **Sàn CTR Cát Bi** | AD 2.17 VVCI chỉ in trần “1 500 M above MSL”, "
      "**không in sàn**. Đã đối chiếu hai chu kỳ (12/2026 và 10/2025), cả hai "
      "đều không in. Thông lệ CTR là SFC nhưng AIP không in, nên **không được "
      "điền 0 ft như một dữ kiện**. |")
    w("| **TMA/CTR Long Thành (VVLT)** | `VV-AD-2.VVLT-en-GB.html` trả **404** — "
      "chu kỳ này chưa công bố AD 2 cho Long Thành. AIP chỉ có “Tan Son Nhat "
      "TMA” bán kính 75 KM. |")
    w("| **Phân loại vùng trời của DA NANG APP và Cam Ranh APP** | ENR 2.1 bỏ "
      "trống ô phân loại ở hai dòng này. |")
    w("| **Số thứ tự chu kỳ AIRAC** | AIC 02/26 (lịch AIRAC 2026) **không đánh "
      "số thứ tự chu kỳ**, chỉ ghi ngày hiệu lực. Nên tài liệu này dẫn theo "
      "**ngày hiệu lực 24/12/2026**, không gán số hiệu. |")
    w("")

    # ---------------- ket luan ----------------
    w("## 6. Kết luận — nên theo nguồn nào")
    w("")
    w("| Hạng mục | Theo nguồn nào | Căn cứ |")
    w("|---|---|---|")
    w("| Trần TMA Cam Ranh (FL 155) | **Hai nguồn trùng nhau** | AIP xác nhận "
      "giá trị đang mượn là đúng — nghi vấn khép lại |")
    w("| Sàn TMA Cam Ranh | **AIP** (ba bậc 750/450/750 M) | KMZ bỏ trống; "
      "nguồn cũ ép ba bậc thành một chuỗi. Cần đổi mô hình vùng từ “một sàn "
      "phẳng” sang “sàn theo bán kính” — **chưa làm** |")
    w("| Nhãn CTR/TMA Đà Nẵng | **AIP** (là CTR) | ENR 1.4 + AD 2.17 + ENR 2.1, "
      "ba mục độc lập; và chính `Name_Txt` của KMZ cũng ghi CTR |")
    w("| Sàn vùng tiếp cận Đà Nẵng | **AIP** (600 M) | KMZ ghi 0 ft; AIP ghi "
      "600 M cho DA NANG APP — **chưa đổi**, chờ đơn vị xác nhận |")
    w("| Hình học CTR/TMA đang dùng để tính ATWI | **KMZ** | Là bộ dữ liệu do "
      "Tổng công ty ban hành và người dùng chốt dùng. AIP mới hơn 3 ngày — "
      "**chưa đủ để coi là “rõ ràng mới hơn”** khi hai nguồn khác nhau về bản "
      "chất (AIP mô tả bằng lời, KMZ là hình học đã vẽ) |")
    w("| Ranh giới `TMA CÁT BI` | **KMZ** (không có lựa chọn khác) | AIP không "
      "công bố vùng này. Mọi số liệu của `VVCI`/`VVVD` vì vậy mang "
      "`can_xac_nhan = true` |")
    w("")
    w("> **Chưa thay đổi dữ liệu nào** theo tài liệu này. Mọi con số ATWI trong "
      "`docs/ATWI_ASSESSMENT_THANG11.md` vẫn dựa trên bộ KMZ 21/12/2026. Tài "
      "liệu này nêu đủ hai nguồn để đơn vị ban hành quyết định.")
    w("")

    RA.parent.mkdir(parents=True, exist_ok=True)
    RA.write_text("\n".join(L), encoding="utf-8")
    print(f"Da ghi {RA}  ({RA.stat().st_size // 1024} KB)")
    print(f"  {len(AIP)} dong AIP | {len(kmz)} vung KMZ do duoc")
    return 0


if __name__ == "__main__":
    sys.exit(main())
