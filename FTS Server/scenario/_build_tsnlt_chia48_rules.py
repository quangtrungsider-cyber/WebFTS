"""Dung ho so luat HOAN CHINH cho TSNLT-25-23-CHIA48.

48 lan chuyen hien huu cua Tan Son Nhat duoc CHIA ra HAI san bay sau khi Long
Thanh vao khai thac. TONG VAN LA 48 -- khong phai 96. Day la diem khac can ban
so voi TSNLT-25-23-48X2 (96 chuyen = 48 TSN + 48 LT chay song song), kich ban do
duoc GIU NGUYEN, khong xoa, khong ghi de.

Dau vao  (tat ca chi DOC)
-------------------------
  tsnlt_chia48_rules.json        -- ho so KHAO SAT buoc 0/1 (phien truoc): trich
                                   dan nguyen van tieu chi phan chia, bang PDF
                                   PL0-PL9, 39 chuyen da xac dinh O/D, 9 chuyen
                                   thieu O/D, 6 muc can_xac_nhan.
  vvts_48f_rules.json           -- 48 chuyen goc (Bang_SID_STAR.docx): callsign,
                                   loai tau bay, thu_tu, lich toc do 3.10.2.
  vvlt_48chuyen_rules.json      -- nhanh VVLT da kiem chung 18/18: phuong thuc
                                   VVLT theo huong bay cho CA 48 callsign.
  VVLT-48CHUYEN-LT754-23R23L.plan.json -- khe thoi gian tung chuyen cua nhanh LT.
  tsnlt_48x2_25_23_rules.json   -- bang chia tai Bang 31 / Bang 12 / Bang 40.

Dau ra   : tsnlt_chia48_25_23_rules.json

PHAN CHIA 48 LAN CHUYEN -- nguon tung chuyen
--------------------------------------------
39 chuyen: XAC DINH BANG DU LIEU THAT. O/D doi chieu tu 6 bo ke hoach bay tren
  may, roi ap quy tac Thuyet minh V4.1 muc 5.6.2 (P159, nguyen van trong ho so
  khao sat): "noi dia giu tai TSN; quoc te do hang nuoc ngoai khai thac chuyen
  sang LT; quoc te do hang Viet Nam khai thac chuyen sang LT, tru cac chang co
  cu ly vong lon tu TSN duoi 1.000 km ... tiep tuc o TSN".
   -> 13 chuyen sang LT, 26 chuyen con tai TSN.

 9 chuyen: THEO QUY UOC NGUOI DUNG DUYET (phuong an 2, chot 27/12/2026).
  Bang_SID_STAR.docx chi co 4 cot nen khong tra duoc O/D trong 6 bo ke hoach bay
  tren may. Nguoi dung chon phan loai theo QUOC TICH HANG:
      hang Viet Nam  -> o lai TSN : VJC890 VJC354 VJC1144 BAV170 BAV254
                                    PIC6221 BAV1123
      hang nuoc ngoai -> sang LT  : TGW306 (Scoot)  QDA6189 (Qingdao)
   ->  2 chuyen sang LT, 7 chuyen con tai TSN.
  CA 9 CHUYEN deu mang can_xac_nhan: true voi ly do nguyen van (truong
  `ly_do_can_xac_nhan`), va duoc liet ke RIENG MOT BANG trong bao cao.

TONG: 15 Long Thanh / 33 Tan Son Nhat = 31,3% ve LT.

KHE THOI GIAN -- giu NGUYEN khe goc cua tung chuyen
---------------------------------------------------
Moi chuyen giu dung `thu_tu` (khe 150 s) ma no co trong bang 48 chuyen goc. Sau
khi chia, chuyen nao ve LT thi khai thac tai LT DUNG VAO KHE DO. Khong tai danh
so, khong don lich: day la mo hinh dung cua "chia mot nhu cau co san ra hai san
bay" -- nhu cau khong doi, chi noi den/di doi.
He qua do duoc (xem `khe_thoi_gian` trong ho so ra): luong den TSN giu 14 khe
trong day 3..22, luong den LT giu 10 khe trong day 1..21 cua chinh no -> HAI
LUONG CHAY GOI NHAU gan nhu toan bo thoi luong, nen phep do phan cach giua tau
bay hai san bay (muc then chot cua lan truoc, 987.046 luot cap-mau) van co y
nghia.

CHIA TAI LUONG TSN -- tai dung phuong phap da kiem chung cua lan 96 chuyen
--------------------------------------------------------------------------
Cung ham `phan_du_lon_nhat` va cung bo trong so (Bang 31 cho luong den; Bang 12
cot "Con tai TSN" + Bang 40 cho luong di), chi doi TONG SUAT tu 24 xuong 14 (den)
va 19 (di).

NHANH LONG THANH -- NHAP NGUYEN khoi lenh da kiem chung
-------------------------------------------------------
15 chuyen ve LT lay NGUYEN khoi lenh cua chinh chung trong
VVLT-48CHUYEN-LT754-23R23L.scn (da kiem chung 18/18 muc tren dung bo V4.1
23/12), chi DOI THOI GIAN mot luong KHONG DOI cho ca nhanh. Vi the:
  * CX5 duoc thoa man san: chuyen ve LT KHONG giu SID/STAR hien hanh cua TSN ma
    bay phuong thuc VVLT theo dung huong. Bon chuyen tu Singapore (VJC812,
    HVN650, SIA184, TGW306) di NIXIV 9P vao cua LT-GA03 AKVUK -- dung dieu CX5
    doi hoi, khong phai chi doi ten san bay.
  * Moi khoa lien dong mat dat cua nhanh LT (DK1-DK5, phan bo ben, giai xung dot
    khi lan) giu nguyen tung giay. BO BOT chuyen chi lam THUA phan cach, khong
    bao gio lam thieu -- va bo kiem chung van do lai tu dau.
"""
from __future__ import annotations

import json
import math
import os
import sys
from datetime import datetime

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
TEN = "TSNLT-25-23-CHIA48"
SEED = 20261227

PROC_TS = os.path.join(REPO, "WebATM", "static", "data", "vatm_kmz",
                       "procedures_by_airport", "vatm_procedures_VVTS.geojson")
SAN_BAY_DAT = os.path.join(REPO, "FTS Server", "bluesky", "resources", "navdata",
                           "airports.dat")
ARP_VVTS = (10.819, 106.652)        # airports.dat, dong VVTS

# IATA -> ICAO cho cac chang KHONG co truong `san_bay_doi_ung`. Chi ghi nhung ma
# da DOI CHIEU DUOC voi chinh airports.dat; khong suy dien ma nao khac.
IATA_ICAO = {
    "HAN": "VVNB", "DAD": "VVDN", "UIH": "VVPC", "VCL": "VVCA", "HPH": "VVCI",
    "VII": "VVVH", "CXR": "VVCR", "VCS": "VVCS", "PQC": "VVPQ", "HUI": "VVPB",
    "BKK": "VTBS", "BMV": "VVBM", "KHH": "RCKH", "SIN": "WSSS", "YIH": "ZHYC",
}
# Ban 8 huong -- DINH NGHIA cua tu chi huong, khong phai so lieu. Chi dung lam
# phuong vi quy chieu cho chuyen KHONG tra duoc toa do san bay doi ung.
# Cac nhan ghep ("Bac / DB") lay DIEM GIUA hai huong thanh phan. Bang nay phu
# cho CA 48 chuyen vi `_build_tsnlt_48x2_rules.py` dung lai no: nhanh TSN cua
# 48X2 la ca 48 chuyen goc (gom ca nhung chuyen ma CHIA48 chia ve LT), nen co
# them ba nhan ma CHIA48 khong gap.
BAN_8_HUONG = {
    "Bắc": 0.0, "Đông Bắc": 45.0, "Đông": 90.0, "Đông Nam": 135.0,
    "Nam": 180.0, "Tây Nam": 225.0, "Tây": 270.0, "Tây Bắc": 315.0,
    "Bắc / ĐB": 22.5, "Đông / ĐB": 67.5, "Tây / Tây Bắc": 292.5,
}

KHAO_SAT = os.path.join(HERE, "tsnlt_chia48_rules.json")
R_TSN48 = os.path.join(HERE, "vvts_48f_rules.json")
R_VVLT = os.path.join(HERE, "vvlt_48chuyen_rules.json")
PLAN_LT = os.path.join(HERE, "VVLT-48CHUYEN-LT754-23R23L.plan.json")
R_48X2 = os.path.join(HERE, "tsnlt_48x2_25_23_rules.json")
OUT = os.path.join(HERE, "tsnlt_chia48_25_23_rules.json")

# --------------------------------------------------------------- quy uoc 9 chuyen
# Phuong an 2 do NGUOI DUNG chot 27/12/2026. Khoa cung o day de bat ky ai cung
# doc duoc chinh xac quyet dinh, va de doi lai chi can sua MOT bang.
QUY_UOC_9 = {
    "VJC890":  "VVTS", "VJC354":  "VVTS", "VJC1144": "VVTS", "BAV170": "VVTS",
    "BAV254":  "VVTS", "PIC6221": "VVTS", "BAV1123": "VVTS",
    "TGW306":  "VVLT", "QDA6189": "VVLT",
}
HANG_VN = {"HVN", "VJC", "VJT", "BAV", "PIC", "VFC", "VAG", "VSA"}
LY_DO_QUY_UOC = (
    "không tìm thấy sân bay đi/đến trong 6 bộ kế hoạch bay trên máy; phân loại "
    "theo quy ước quốc tịch hãng, KHÔNG theo tiêu chí cự ly của Thuyết minh "
    "V4.1 mục 5.6.2"
)

# ------------------------------------------------------------- bang chia tai
# NGUYEN VAN -- cung bo so lieu da dung cho lan 96 chuyen (nguon: Thuyet minh
# PTB VT cum LT-TSN_V4.1.docx, Bang 31 / Bang 12 / Bang 40).
BANG31_TSN = {
    "TS-GA01": {"khu_cho": "VAVLA / MEPUS", "luot_nam": 63703, "ty_le_tm": "80,8%",
                "duong_hk": "Q1 55.757; W15 5.854; W1 2.066; W2, W12, Q2"},
    "TS-GA02": {"khu_cho": "GUTAX", "luot_nam": 10838, "ty_le_tm": "13,7%",
                "duong_hk": "W16 5.856; W9 4.629; W17 232; W8 108; khac"},
    "TS-GA03": {"khu_cho": "MOXEB", "luot_nam": 4293, "ty_le_tm": "5,4%",
                "duong_hk": "R468 4.293"},
}
BANG12_DI_TSN = {"Bac/Dong Bac": 57546, "Dong/Dong Nam": 5775,
                 "Nam/Tay Nam": 10877, "Tay/Tay Bac": 4353}
BANG40_CUA_RA = {
    "TS-GD01": {"diem": "PATMA", "khong_che": "+FL290", "huong": "Bac - Q2 (di BMT)"},
    "TS-GD02": {"diem": "BIXEX", "khong_che": "+FL110", "huong": "Dong Bac - W15"},
    "TS-GD03": {"diem": "XOBAV", "khong_che": "-4000", "huong": "Nam - W9"},
    "TS-GD04": {"diem": "SARIP", "khong_che": "-5000",
                "huong": "Tay Nam - R468/L637/W8..."},
}
STAR_CUA_VAO = {
    "BMT 9F":   {"cua": "TS-GA01", "iaf": "VAVLA", "diem_vao": "BMT",
                 "duong_hk": "Bac - Q2 (tu BMT, qua SUBRY)"},
    "BIXEX 9F": {"cua": "TS-GA01", "iaf": "VAVLA", "diem_vao": "BIXEX",
                 "duong_hk": "Dong Bac - W15 (qua SUBRY)"},
    "TRN 9F":   {"cua": "TS-GA02", "iaf": "GUTAX", "diem_vao": "TRN",
                 "duong_hk": "Tay Nam - W8, W16, W17 (qua ANBOV)"},
    "VEPKI 9F": {"cua": "TS-GA02", "iaf": "GUTAX", "diem_vao": "VEPKI",
                 "duong_hk": "Tay Nam - L637 (qua ANHOA, ANBOV)"},
    "SAPEN 9F": {"cua": "TS-GA03", "iaf": "MOXEB", "diem_vao": "SAPEN",
                 "duong_hk": "Tay - R468"},
}
SID_CUA_RA = {
    "PATMA 9D": {"cua": "TS-GD01", "huong": "Bac/Dong Bac",
                 "lo_trinh": "CA +3000 - TS910 - DONXO (@6000) - PATMA (+FL290)"},
    "BIXEX 9D": {"cua": "TS-GD02", "huong": "Bac/Dong Bac",
                 "lo_trinh": "CA +3000 - TS910 - DONXO (@6000) - BIXEX (+FL110)"},
    "NIXIV 9C": {"cua": "TS-GD03", "huong": "Nam/Tay Nam",
                 "lo_trinh": "TS900 - XOBAV (-4000) - NIXIV (+7000)"},
    "DADEM 9C": {"cua": "TS-GD04", "huong": "Nam/Tay Nam",
                 "lo_trinh": "TS900 - SARIP (-5000/+4000) - MUKUG (+8000) - DADEM"},
    "TRN 9C":   {"cua": "TS-GD04", "huong": "Nam/Tay Nam",
                 "lo_trinh": "TS900 - SARIP (-5000/+4000) - TRN"},
    "POTIX 9C": {"cua": "TS-GD04", "huong": "Tay/Tay Bac",
                 "lo_trinh": "TS900 - SARIP (-5000/+4000) - POTIX"},
}
TRONG_SO_STAR = {
    "BMT 9F": 55757 + 2066, "BIXEX 9F": 5854,
    "TRN 9F": 5856 + 232 + 108, "VEPKI 9F": 10838 - (5856 + 232 + 108),
    "SAPEN 9F": 4293,
}
TRONG_SO_CUA_RA = {"TS-GD01": 15, "TS-GD02": 2, "TS-GD03": 2, "TS-GD04": 2}
HUONG_GOM = {"Bac/Dong Bac": {"Bac", "Dong Bac"}, "Nam/Tay Nam": {"Nam", "Tay Nam"},
             "Tay/Tay Bac": {"Tay Nam"}}
MACH_IAF_IF = {
    "VAVLA": {"segment": "Transition VAVLA", "cu_ly_tm_nm": 11.9,
              "dieu_kien": "VVR19 khong hoat dong"},
    "GUTAX": {"segment": "Transition GUTAX", "cu_ly_tm_nm": 35.9,
              "dieu_kien": "Luon su dung duoc"},
    "MOXEB": {"segment": "Transition MOXEB qua TS760", "cu_ly_tm_nm": 41.8,
              "dieu_kien": "Luon su dung duoc (mach qua TS755 bi chan boi SID 9D)"},
}
# Cua vao Long Thanh theo IAF cua IAP RNP Z RWY23R.
CUA_VAO_LT = {"TEGAR": "LT-GA01", "DUKEK": "LT-GA02", "AKVUK": "LT-GA03"}


def phan_du_lon_nhat(trong_so: dict, tong: int) -> dict:
    """Chia `tong` suat theo trong so bang phuong phap PHAN DU LON NHAT."""
    S = sum(trong_so.values())
    tho = {k: v / S * tong for k, v in trong_so.items()}
    ra = {k: int(v) for k, v in tho.items()}
    con = tong - sum(ra.values())
    for k, _ in sorted(tho.items(), key=lambda t: t[1] - int(t[1]),
                       reverse=True)[:con]:
        ra[k] += 1
    return ra


def ma_hang(callsign: str) -> str:
    return callsign[:3]


# ------------------------------------------------------- phuong vi cua ra/vao
# BAY DA TRA GIA (28/12/2026). Truoc day phuong thuc duoc boc NGAU NHIEN
# (`random.shuffle`) tu mot tui co dung so suat cua Bang 31 / Bang 12+40: TONG
# so chuyen moi cua thi khop bang, nhung TUNG CHUYEN thi roi vao cua bat ky.
# Do duoc tren ban 27/12: 10/33 chuyen TSN bay sai huong -- VJC134 va HVN214 di
# Ha Noi nhung ra cua NAM (NIXIV 9C), VFC8093 va HVN1885 di Con Dao nhung ra cua
# BAC (PATMA 9D), HVN1858 tu Con Dao nhung vao cua BAC (BMT 9F)...
# Du lieu de lam dung DA CO SAN trong chinh ho so: moi chuyen deu mang
# `chang_bang_LT` + `huong_bay_bang_LT` voi `can_cu = du_lieu_that`.
#
# Tu 28/12: gan phuong thuc theo PHUONG VI, khong boc ngau nhien nua.
def phuong_vi(a, b):
    """Phuong vi dau (do) tu (lat, lon) a toi b."""
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dl = math.radians(b[1] - a[1])
    y = math.sin(dl) * math.cos(p2)
    x = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    return math.degrees(math.atan2(y, x)) % 360.0


def lech_goc(a, b):
    return abs((a - b + 180.0) % 360.0 - 180.0)


def doc_san_bay():
    """{ICAO: (lat, lon)} tu bluesky/resources/navdata/airports.dat."""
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


def phuong_vi_phuong_thuc(proc):
    """Phuong vi tu san bay TSN toi diem VAO cua moi STAR / diem RA cua moi SID.

    DO LAI tu chinh hinh hoc KMZ moi lan chay, khong chep tay vao hang so -- de
    bang nay khong bao gio lech khoi bo phuong thuc nguon.
    """
    chang = {}
    for f in proc["features"]:
        pr = f["properties"]
        ten = pr.get("procedure_name")
        if not ten:
            continue
        co = f["geometry"]["coordinates"]
        if f["geometry"]["type"] == "MultiLineString":
            co = co[0]
        chang.setdefault(ten, []).append((str(pr.get("serial")), co))
    ra = {}
    for ten, ds in chang.items():
        ds.sort(key=lambda z: z[0])
        if ten in STAR_CUA_VAO:                 # ARR: diem VAO = dau chang dau
            p = ds[0][1][0]
        elif ten in SID_CUA_RA:                 # DEP: diem RA = cuoi chang cuoi
            p = ds[-1][1][-1]
        else:
            continue
        ra[ten] = round(phuong_vi(ARP_VVTS, (p[1], p[0])), 1)
    return ra


def phuong_vi_dich(b, san_bay):
    """Phuong vi quy chieu cua mot chuyen: tu TSN toi san bay doi ung.

    Thu tu nguon: (1) `san_bay_doi_ung` trong airports.dat; (2) ma IATA trong
    `chang_bang_LT` doi sang ICAO bang IATA_ICAO roi tra airports.dat; (3) neu
    van khong co thi lay phuong vi cua TU CHI HUONG theo ban 8 huong -- truong
    hop nay PHAI mang can_xac_nhan.
    """
    ic = b.get("san_bay_doi_ung")
    if ic in san_bay:
        return phuong_vi(ARP_VVTS, san_bay[ic]), f"san bay {ic} (airports.dat)", False
    chang = str(b.get("chang_bang_LT") or "")
    if "→" in chang:
        ia = (chang.split("→")[1] if b["loai"] == "DEP" else chang.split("→")[0])
        ia = ia.strip().split()[0].strip()
        ic2 = IATA_ICAO.get(ia)
        if ic2 in san_bay:
            return (phuong_vi(ARP_VVTS, san_bay[ic2]),
                    f"san bay {ic2} (IATA {ia} -> ICAO, airports.dat)", False)
    h = b["huong_bay_bang_LT"]
    return (BAN_8_HUONG[h], f'tu chi huong "{h}" theo ban 8 huong (KHONG tra duoc '
                            f'toa do san bay {b.get("san_bay_doi_ung") or "?"})', True)


def chon_phuong_thuc(pv_dich, pv_pt, ung_vien):
    """Phuong thuc co phuong vi cua GAN NHAT phuong vi dich. Tat dinh: hoa thi
    lay ten nho hon theo thu tu chu cai."""
    return min(ung_vien, key=lambda k: (lech_goc(pv_pt[k], pv_dich), k))


def main():
    ks = json.load(open(KHAO_SAT, encoding="utf-8"))
    ts48 = json.load(open(R_TSN48, encoding="utf-8"))
    rlt = json.load(open(R_VVLT, encoding="utf-8"))
    plt_ = json.load(open(PLAN_LT, encoding="utf-8"))
    r96 = json.load(open(R_48X2, encoding="utf-8"))

    # ============================ 1. PHAN CHIA 48 LAN CHUYEN =================
    pc = ks["3_phan_chia_48_chuyen"]
    xd = {c["callsign"]: c for c in pc["da_xac_dinh"]["chuyen"]}
    cxd = {c["callsign"] for c in pc["chua_xac_dinh"]["chuyen"]}
    assert len(xd) == 39 and len(cxd) == 9, (len(xd), len(cxd))
    assert set(QUY_UOC_9) == cxd, sorted(set(QUY_UOC_9) ^ cxd)

    # phuong thuc + huong bay cua nhanh LT (cho CA 48 callsign)
    lt_tt = {c["callsign"]: c for c in rlt["chuyen_bay"]}
    # khe thoi gian cua tung chuyen trong nhanh LT da kiem chung
    khe_lt_arr, khe_lt_dep = {}, {}
    for c in plt_["cap"]:
        khe_lt_arr[c["arr"]] = c["cap"]
        khe_lt_dep[c["dep"]] = c["cap"]

    goc = {}            # callsign -> ban ghi goc cua bang 48 chuyen
    for a in ts48["arr"]:
        goc[a["callsign"]] = dict(a, loai="ARR")
    for d in ts48["dep"]:
        goc[d["callsign"]] = dict(d, loai="DEP")
    assert len(goc) == 48, len(goc)
    assert set(goc) == set(xd) | cxd, sorted(set(goc) ^ (set(xd) | cxd))

    bang48 = []
    for cs, g in sorted(goc.items(), key=lambda kv: (kv[1]["loai"], kv[1]["thu_tu"])):
        if cs in xd:
            v = xd[cs]
            san = "VVLT" if v["san_bay_sau_phan_chia"].startswith("Chuyển") else "VVTS"
            rec = {
                "callsign": cs, "loai": g["loai"], "thu_tu_goc": g["thu_tu"],
                "san_bay_sau_phan_chia": san,
                "can_cu": "du_lieu_that",
                "san_bay_doi_ung": v["san_bay_doi_ung"],
                "pham_vi": v["pham_vi"], "hang_VN": v["hang_VN"],
                "cu_ly_lon_vong_km": v["cu_ly_lon_vong_km"],
                "nhom_kich_ban": v["nhom_kich_ban"],
                "can_xac_nhan": False,
            }
        else:
            san = QUY_UOC_9[cs]
            rec = {
                "callsign": cs, "loai": g["loai"], "thu_tu_goc": g["thu_tu"],
                "san_bay_sau_phan_chia": san,
                "can_cu": "quy_uoc_nguoi_dung_phuong_an_2",
                "san_bay_doi_ung": None, "pham_vi": None,
                "hang_VN": ma_hang(cs) in HANG_VN,
                "cu_ly_lon_vong_km": None,
                "nhom_kich_ban": ("Quy ước quốc tịch hãng: hãng Việt Nam giữ TSN"
                                  if ma_hang(cs) in HANG_VN
                                  else "Quy ước quốc tịch hãng: hãng nước ngoài sang LT"),
                "can_xac_nhan": True,
                "ly_do_can_xac_nhan": LY_DO_QUY_UOC,
            }
        rec["ptb_hien_hanh_series5"] = g.get("star") or g.get("sid")
        rec["loai_tau_bay_bang_TSN"] = g["type"]
        rec["loai_tau_bay_bang_LT"] = lt_tt[cs]["aircraft_type"]
        rec["huong_bay_bang_LT"] = lt_tt[cs]["huong_bay"]
        rec["chang_bang_LT"] = lt_tt[cs]["chang"]
        bang48.append(rec)

    tsn = [b for b in bang48 if b["san_bay_sau_phan_chia"] == "VVTS"]
    lt = [b for b in bang48 if b["san_bay_sau_phan_chia"] == "VVLT"]
    assert len(bang48) == 48 and len(tsn) + len(lt) == 48
    n_arr_ts = len([b for b in tsn if b["loai"] == "ARR"])
    n_dep_ts = len([b for b in tsn if b["loai"] == "DEP"])
    n_arr_lt = len([b for b in lt if b["loai"] == "ARR"])
    n_dep_lt = len([b for b in lt if b["loai"] == "DEP"])

    # ============================ 2. CHIA TAI LUONG TSN ======================
    cua_arr = phan_du_lon_nhat({k: v["luot_nam"] for k, v in BANG31_TSN.items()},
                               n_arr_ts)
    arr_theo_star: dict[str, int] = {}
    for cua, n in cua_arr.items():
        w = {s: TRONG_SO_STAR[s] for s in STAR_CUA_VAO
             if STAR_CUA_VAO[s]["cua"] == cua}
        arr_theo_star.update(phan_du_lon_nhat(w, n))

    co_cua_ra = {h: v for h, v in BANG12_DI_TSN.items() if h != "Dong/Dong Nam"}
    huong_dep = phan_du_lon_nhat(co_cua_ra, n_dep_ts)
    dep_theo_cua: dict[str, int] = {}
    for huong, n in sorted(huong_dep.items()):
        w = {c: v for c, v in TRONG_SO_CUA_RA.items()
             if BANG40_CUA_RA[c]["huong"].split(" - ")[0] in HUONG_GOM[huong]}
        for c, k in phan_du_lon_nhat(w, n).items():
            dep_theo_cua[c] = dep_theo_cua.get(c, 0) + k
    dep_theo_sid: dict[str, int] = {}
    for cua, n in sorted(dep_theo_cua.items()):
        sids = sorted(s for s, v in SID_CUA_RA.items() if v["cua"] == cua)
        for j in range(n):
            s = sids[j % len(sids)]
            dep_theo_sid[s] = dep_theo_sid.get(s, 0) + 1
    assert sum(arr_theo_star.values()) == n_arr_ts, arr_theo_star
    assert sum(dep_theo_sid.values()) == n_dep_ts, dep_theo_sid

    # ============================ 3. GAN PHUONG THUC CHO NHANH TSN ===========
    # THEO PHUONG VI, khong boc ngau nhien (xem khoi chu thich o `phuong_vi`).
    # Hai bang chia tai o tren VAN DUOC TINH va ghi vao ho so ra, nhung bay gio
    # chung la MOC DOI CHIEU chu khong con la rang buoc: chu du an chot 28/12
    # "huong bay that thang". Do lech so suat tung cua so voi bang duoc do va
    # ghi lai trong `chia_tai_luong.do_lech_so_voi_bang`.
    proc_ts = json.load(open(PROC_TS, encoding="utf-8"))
    pv_pt = phuong_vi_phuong_thuc(proc_ts)
    san_bay = doc_san_bay()
    thieu = [s for s in list(STAR_CUA_VAO) + list(SID_CUA_RA) if s not in pv_pt]
    if thieu:
        raise SystemExit(f"[LOI] khong do duoc phuong vi cua cho: {thieu}")

    toc_do = {a["callsign"]: a["toc_do_tiep_can"] for a in ts48["arr"]}
    chuyen_ts = []
    arr_ts = sorted([b for b in tsn if b["loai"] == "ARR"],
                    key=lambda b: b["thu_tu_goc"])
    dep_ts = sorted([b for b in tsn if b["loai"] == "DEP"],
                    key=lambda b: b["thu_tu_goc"])
    for b in arr_ts:
        pv_d, nguon_pv, suy_dien = phuong_vi_dich(b, san_bay)
        star = chon_phuong_thuc(pv_d, pv_pt, list(STAR_CUA_VAO))
        iaf = STAR_CUA_VAO[star]["iaf"]
        chuyen_ts.append({
            "stt": b["thu_tu_goc"], "callsign": b["callsign"],
            "callsign_goc": b["callsign"],         # KHONG con hau to T
            "loai": "ARR", "san_bay": "VVTS",
            "aircraft_type": b["loai_tau_bay_bang_TSN"],
            "star": star, "cua_vao": STAR_CUA_VAO[star]["cua"], "iaf": iaf,
            "diem_vao_star": STAR_CUA_VAO[star]["diem_vao"],
            "mach_iaf_if": MACH_IAF_IF[iaf]["segment"],
            "iap": "RNP Z RWY25R", "fix_hoi_tu": "TS754",
            "t_target_TS754_s": (b["thu_tu_goc"] - 1) * 150.0,
            "toc_do_tiep_can": toc_do[b["callsign"]],
            "star_series5_cu": b["ptb_hien_hanh_series5"],
            "can_cu_phan_chia": b["can_cu"],
            "huong_bay_thuc": b["huong_bay_bang_LT"],
            "chang_thuc": b["chang_bang_LT"],
            "phuong_vi_dich_do": round(pv_d, 1),
            "phuong_vi_diem_vao_do": pv_pt[star],
            "lech_huong_do": round(lech_goc(pv_pt[star], pv_d), 1),
            "nguon_phuong_vi": nguon_pv,
            "can_xac_nhan_phuong_vi": suy_dien,
        })
    for b in dep_ts:
        pv_d, nguon_pv, suy_dien = phuong_vi_dich(b, san_bay)
        sid = chon_phuong_thuc(pv_d, pv_pt, list(SID_CUA_RA))
        chuyen_ts.append({
            "stt": b["thu_tu_goc"], "callsign": b["callsign"],
            "callsign_goc": b["callsign"],
            "loai": "DEP", "san_bay": "VVTS",
            "aircraft_type": b["loai_tau_bay_bang_TSN"],
            "sid": sid, "cua_ra": SID_CUA_RA[sid]["cua"],
            "huong_bay": SID_CUA_RA[sid]["huong"],
            "lo_trinh_sid": SID_CUA_RA[sid]["lo_trinh"],
            "duong_chc": "25L",
            "t_cat_canh_du_kien_s": (b["thu_tu_goc"] - 1) * 150.0,
            "sid_series5_cu": b["ptb_hien_hanh_series5"],
            "can_cu_phan_chia": b["can_cu"],
            "huong_bay_thuc": b["huong_bay_bang_LT"],
            "chang_thuc": b["chang_bang_LT"],
            "phuong_vi_dich_do": round(pv_d, 1),
            "phuong_vi_diem_ra_do": pv_pt[sid],
            "lech_huong_do": round(lech_goc(pv_pt[sid], pv_d), 1),
            "nguon_phuong_vi": nguon_pv,
            "can_xac_nhan_phuong_vi": suy_dien,
        })

    # ---- do lech so suat tung cua so voi hai bang chia tai (chi de BAO CAO)
    def _dem(loai, khoa, bang):
        th = {}
        for c in chuyen_ts:
            if c["loai"] == loai:
                th[c[khoa]] = th.get(c[khoa], 0) + 1
        return {k: {"bang": bang.get(k, 0), "thuc_te": th.get(k, 0),
                    "lech": th.get(k, 0) - bang.get(k, 0)}
                for k in sorted(set(bang) | set(th))}

    lech_chia_tai = {
        "den_theo_cua": _dem("ARR", "cua_vao", cua_arr),
        "den_theo_star": _dem("ARR", "star", arr_theo_star),
        "di_theo_cua_ra": _dem("DEP", "cua_ra", dep_theo_cua),
        "di_theo_sid": _dem("DEP", "sid", dep_theo_sid),
        "lech_huong_lon_nhat_do": max(c["lech_huong_do"] for c in chuyen_ts),
        "ghi_chu_lech_huong": (
            "Do lech huong con lai la HINH HOC CUA CHINH BO CUA, khong phai gan sai: "
            "TSN khong co cua ra/vao nao nam trong cung phan tu BAC (337,5-22,5 do). "
            "Cua bac nhat la PATMA 36,7 do (di) va BMT 37,8 do (den), nen chuyen di/den "
            "Ha Noi (355,6 do) tat yeu con lech ~41 do. Chon cua GAN NHAT da la toi uu."),
    }

    # ============================ 4. NHANH LONG THANH ========================
    chuyen_lt = []
    for b in sorted(lt, key=lambda x: (x["loai"], x["thu_tu_goc"])):
        cs = b["callsign"]
        v = lt_tt[cs]
        khe = khe_lt_arr.get(cs) if b["loai"] == "ARR" else khe_lt_dep.get(cs)
        assert khe is not None, cs
        end_fix = v["iaf_hoac_end_fix"]
        chuyen_lt.append({
            "callsign": cs, "loai": b["loai"], "stt_bang_48_goc": b["thu_tu_goc"],
            "cap_trong_nhanh_LT": khe, "san_bay": "VVLT",
            "aircraft_type": v["aircraft_type"],
            "phuong_thuc_vvlt": v["phuong_thuc_vvlt"],
            "iaf_hoac_end_fix": end_fix,
            "cua_vao_LT": CUA_VAO_LT.get(end_fix) if b["loai"] == "ARR" else None,
            "iap": v.get("iap"), "iap_transition": v.get("iap_transition"),
            "huong_bay": v["huong_bay"], "chang": v["chang"],
            "phuong_thuc_vvts_cu_series5": v["phuong_thuc_vvts_cu"],
            "can_cu_phan_chia": b["can_cu"],
            "can_xac_nhan": b["can_xac_nhan"],
            **({"ly_do_can_xac_nhan": b["ly_do_can_xac_nhan"]}
               if b.get("ly_do_can_xac_nhan") else {}),
        })

    # ============================ 5. XUAT HO SO ==============================
    r = {
        "ten": TEN,
        "buoc": "1/7 -- ho so luat HOAN CHINH (buoc 0 khao sat: tsnlt_chia48_rules.json)",
        "mo_ta": (f"48 LAN CHUYEN hien huu cua Tan Son Nhat duoc CHIA ra hai san "
                  f"bay sau khi Long Thanh vao khai thac: {len(tsn)} con tai VVTS "
                  f"({n_arr_ts} den / {n_dep_ts} di, ha 25R cat 25L) + {len(lt)} "
                  f"chuyen sang VVLT ({n_arr_lt} den / {n_dep_lt} di, ha 23R cat "
                  f"23L) trong CUNG MOT tep .scn. TONG VAN LA 48, khong phai 96."),
        "seed": SEED,
        "ngay_tao": datetime.now().strftime("%Y-%m-%d"),
        "khac_voi_TSNLT_25_23_48X2": {
            "48X2": "96 lan chuyen = 48 TSN + 48 LT (hai bo chuyen bay KHAC NHAU chay song song)",
            "CHIA48": "48 lan chuyen = 33 TSN + 15 LT (MOT bo chuyen bay duy nhat, chia doi)",
            "giu_nguyen": ("TSNLT-25-23-48X2.scn / .plan.json / "
                           "tsnlt_48x2_25_23_rules.json / _verify_tsnlt_48x2.py / "
                           "BaoCao_TSNLT_25_23_48x2.md -- KHONG xoa, KHONG ghi de"),
            "he_qua_tot": ("Khong con callsign TRUNG giua hai nhanh (moi callsign "
                           "chi xuat hien dung MOT lan), nen BO duoc hau to 'T' -- "
                           "muc can_xac_nhan nang nhat cua lan 96 chuyen bien mat."),
        },
        "nguon": {
            "ho_so_khao_sat": "tsnlt_chia48_rules.json (buoc 0/1, phien 27/12/2026)",
            "thuyet_minh": r96["nguon"]["thuyet_minh"],
            "conops": r96["nguon"]["conops"],
            "duong_dan_goc": r96["nguon"]["duong_dan_goc"],
            "hinh_hoc_ptb": r96["nguon"]["hinh_hoc_ptb"],
            "danh_sach_48_chuyen": ("vvts_48f_rules.json (goc: Bang_SID_STAR.docx "
                                    "21/12/2026) -- callsign, loai tau bay, thu_tu, "
                                    "lich toc do tiep can 3.10.2"),
            "phuong_thuc_nhanh_LT": ("vvlt_48chuyen_rules.json (goc: "
                                     "Bang_SID_STAR_VVLT.docx nguoi dung cung cap "
                                     "22/12/2026, bang 49 hang x 8 cot)"),
            "khoi_lenh_nhanh_LT": ("Kich_ban_TSN-LT_NEW/"
                                   "VVLT-48CHUYEN-LT754-23R23L.scn (da kiem chung "
                                   "18/18 muc)"),
            "nguong_chc_TSN": r96["nguon"]["nguong_chc_TSN"],
        },
        "cau_hinh": r96["cau_hinh"],
        "quy_tac_phan_chia": {
            "nguon_tieu_chi": ks["1_quy_tac_phan_chia"]["tieu_chi_nam_o_dau"],
            "ty_le_tong_nam": ks["1_quy_tac_phan_chia"]["ty_le_tong"],
            "Bang_11_theo_nhom": ks["1_quy_tac_phan_chia"]["Bang_11_theo_nhom_chuyen_bay"],
            "Bang_12_theo_huong": ks["1_quy_tac_phan_chia"]["Bang_12_theo_huong"],
            "bang_PDF_theo_duong_HK": ks["2_bang_phan_chia_theo_duong_HK_doc_tu_PDF"],
            "doi_chieu_cheo_quy_tac_vs_PDF": ks["doi_chieu_cheo_quy_tac_vs_PDF"],
        },
        "phan_chia_48": {
            "tong_lan_chuyen": 48,
            "BAT_BIEN": "TONG = 48. Day la bat bien quan trong nhat cua kich ban nay.",
            "con_tai_TSN": len(tsn), "chuyen_sang_LT": len(lt),
            "pct_LT": round(len(lt) / 48 * 100, 2),
            "theo_loai": {
                "ARR": {"TSN": n_arr_ts, "LT": n_arr_lt, "tong": n_arr_ts + n_arr_lt},
                "DEP": {"TSN": n_dep_ts, "LT": n_dep_lt, "tong": n_dep_ts + n_dep_lt},
            },
            "xac_dinh_bang_du_lieu": {
                "so_chuyen": len(xd),
                "LT": len([b for b in bang48
                           if b["can_cu"] == "du_lieu_that"
                           and b["san_bay_sau_phan_chia"] == "VVLT"]),
                "TSN": len([b for b in bang48
                            if b["can_cu"] == "du_lieu_that"
                            and b["san_bay_sau_phan_chia"] == "VVTS"]),
                "cach_lay_O_D": pc["cach_lay_O_D"],
                "nguon_O_D": pc["nguon_O_D"],
                "bang_tra_san_bay": pc["bang_tra_san_bay"],
            },
            "theo_quy_uoc_nguoi_dung": {
                "so_chuyen": len(QUY_UOC_9),
                "phuong_an": ("phuong an 2 -- quy uoc theo QUOC TICH HANG "
                              "(nguoi dung chot 27/12/2026)"),
                "LT": sorted(k for k, v in QUY_UOC_9.items() if v == "VVLT"),
                "TSN": sorted(k for k, v in QUY_UOC_9.items() if v == "VVTS"),
                "ly_do_can_xac_nhan_nguyen_van": LY_DO_QUY_UOC,
                "ma_hang_viet_nam": sorted(HANG_VN),
                "nguon_ma_hang_VN": ("tsnlt_chia48_rules.json > "
                                     "1_quy_tac_phan_chia.tieu_chi_nam_o_dau[3]."
                                     "ma_hang_VN (xlsx sheet Nguon_Phuong_phap)"),
                "phai_tach_bang_rieng_trong_bao_cao": True,
            },
            "bang_48": bang48,
        },
        "khe_thoi_gian": {
            "nguyen_tac": ("Moi chuyen GIU NGUYEN khe 150 s ma no co trong bang 48 "
                           "chuyen goc; chuyen ve LT khai thac tai LT DUNG VAO KHE "
                           "DO. Khong tai danh so, khong don lich -- nhu cau khong "
                           "doi, chi noi den/di doi."),
            "khe_den_TSN": sorted(b["thu_tu_goc"] for b in tsn if b["loai"] == "ARR"),
            "khe_di_TSN": sorted(b["thu_tu_goc"] for b in tsn if b["loai"] == "DEP"),
            "khe_den_LT_trong_bang_48_goc": sorted(b["thu_tu_goc"] for b in lt
                                                   if b["loai"] == "ARR"),
            "khe_di_LT_trong_bang_48_goc": sorted(b["thu_tu_goc"] for b in lt
                                                  if b["loai"] == "DEP"),
            "cap_giu_lai_trong_nhanh_LT": sorted({c["cap_trong_nhanh_LT"]
                                                  for c in chuyen_lt}),
            "ghi_chu_nhanh_LT": ("Nhanh LT giu NGUYEN thoi diem tuong doi cua "
                                 "VVLT-48CHUYEN-LT754-23R23L.scn (chi doi mot "
                                 "luong khong doi cho ca nhanh), nen khe cua tung "
                                 "chuyen LT la khe trong NHANH DO, khong phai khe "
                                 "trong bang 48 chuyen goc. Bo bot chuyen chi lam "
                                 "THUA phan cach."),
        },
        "chia_tai_luong": {
            "ghi_chu": (f"Tai dung phuong phap da kiem chung cua lan 96 chuyen, chi "
                        f"doi tong suat: {n_arr_ts} chuyen den (thay vi 24) va "
                        f"{n_dep_ts} chuyen di (thay vi 24)."),
            "VAI_TRO_TU_28_12_2026": (
                "Hai bang chia tai duoi day khong con la RANG BUOC gan phuong thuc. "
                "Chu du an chot 28/12/2026: huong bay that cua tung chuyen THANG ty le "
                "chia tai theo cua. Phuong thuc duoc gan theo PHUONG VI (xem truong "
                "`phuong_vi_dich_do` / `lech_huong_do` cua tung chuyen); hai bang nay "
                "giu lai lam MOC DOI CHIEU. Do lech thuc te: xem `do_lech_so_voi_bang`."),
            "do_lech_so_voi_bang": lech_chia_tai,
            "den": {
                "nguon": "Bang 31 'Phan bo luong den theo cua vao' (luot STAR/nam)",
                "bang_goc": BANG31_TSN,
                "phuong_phap": (f"phan du lon nhat tren so luot/nam, tong "
                                f"{n_arr_ts} chuyen"),
                "ket_qua_theo_cua": cua_arr,
                "ket_qua_theo_star": arr_theo_star,
                "trong_so_trong_cua": TRONG_SO_STAR,
                "ty_le_dat_duoc": {k: f"{v / n_arr_ts * 100:.1f}%"
                                   for k, v in cua_arr.items()},
            },
            "di": {
                "nguon": ("Bang 12 'Phan chia luong den/di theo huong' cot "
                          "'Con tai TSN' + Bang 40 'Cua ra va khong che do cao'"),
                "bang_goc": BANG12_DI_TSN,
                "cua_ra": BANG40_CUA_RA,
                "phuong_phap": (f"phan du lon nhat tren 3 huong CO cua ra TSN (da "
                                f"loai Dong/Dong Nam -- xem can_xac_nhan), tong "
                                f"{n_dep_ts} chuyen"),
                "ket_qua_theo_huong": huong_dep,
                "ket_qua_theo_cua_ra": dep_theo_cua,
                "ket_qua_theo_sid": dep_theo_sid,
                "trong_so_trong_huong": TRONG_SO_CUA_RA,
            },
            "nhanh_LT": {
                "nguon": ("PL8/PL9 cua PDF 'Luong di den TMA (HH & Phan chia QT "
                          "LT)' + phuong thuc VVLT theo huong bay trong "
                          "vvlt_48chuyen_rules.json"),
                "cua_vao": CUA_VAO_LT,
                "ket_qua_theo_cua_vao": {
                    CUA_VAO_LT[c["iaf_hoac_end_fix"]]: len(
                        [x for x in chuyen_lt if x["loai"] == "ARR"
                         and x["iaf_hoac_end_fix"] == c["iaf_hoac_end_fix"]])
                    for c in chuyen_lt if c["loai"] == "ARR"},
                "ket_qua_theo_phuong_thuc": {
                    p: len([x for x in chuyen_lt if x["phuong_thuc_vvlt"] == p])
                    for p in sorted({x["phuong_thuc_vvlt"] for x in chuyen_lt})},
            },
        },
        "gian_cach_s": {
            "tai_TS754_s": 150.0, "tai_LT754_s": 150.0,
            "nguon": ("Giu dung nhip cua hai kich ban 48 chuyen da kiem chung "
                      "(VVTS-48F-TS426, VVLT-48CHUYEN-LT754-23R23L). Sau khi chia, "
                      "khe nao khong con chuyen thi BO TRONG -- gian cach thuc te "
                      "giua hai chuyen lien tiep cua CUNG MOT san la boi so cua "
                      "150 s."),
        },
        "phuong_thuc": {
            "lop": "PTB-CONCEPT-V4 (series 9) -- V4.1 ngay 23/12/2026",
            "star_tsn": STAR_CUA_VAO, "sid_tsn": SID_CUA_RA,
            "mach_iaf_if": MACH_IAF_IF,
            "cua_vao_lt": CUA_VAO_LT,
            "khoa_lien_dong_tu_thuyet_minh":
                r96["phuong_thuc"]["khoa_lien_dong_tu_thuyet_minh"],
            "tran_star_tsn_ft": 11000.0,
            "ly_do_tran_star_tsn": (
                "Ban va FL110 cua lan 96 chuyen, GIU NGUYEN. V4.1 bo khong che "
                "+FL130 chang dau STAR nen cao do roi ve z cua net ve KMZ = 13.000 "
                "ft cho CA hai san bay -> hai luong den cat nhau dung 13.000 ft tai "
                "BIXEX (do duoc 2,63 NM / chenh 0 ft). Kep cac diem KHONG CO khong "
                "che cua STAR TSN ve FL110 (trong dai cong bo 7000 ft - FL120 cua "
                "cua vao TSN, Bang 38/P425), de FL130 lai cho luong LT -> du tru "
                "2.000 ft. FL120 cho chenh dung 1.000,0 ft = du tru bang khong."),
        },
        "chuyen_bay_vvts": chuyen_ts,
        "chuyen_bay_vvlt": chuyen_lt,
        "can_xac_nhan_tong_hop": [
            {"ma": "CX-A",
             "muc": "9_chuyen_phan_loai_theo_quy_uoc_quoc_tich_hang",
             "can_xac_nhan": True,
             "so_chuyen": 9,
             "danh_sach": sorted(QUY_UOC_9),
             "ly_do": LY_DO_QUY_UOC,
             "quyet_dinh": ("Nguoi dung chot phuong an 2 ngay 27/12/2026. 7 chuyen "
                            "hang Viet Nam (VJC890, VJC354, VJC1144, BAV170, "
                            "BAV254, PIC6221, BAV1123) o lai TSN; 2 chuyen hang "
                            "nuoc ngoai (TGW306 Scoot, QDA6189 Qingdao) sang LT."),
             "cach_sua_khi_co_du_lieu": ("Sua bang QUY_UOC_9 trong "
                                         "_build_tsnlt_chia48_rules.py roi chay lai "
                                         "ca chuoi rules -> chains -> probe -> gen."),
             },
            {"ma": "CX-B",
             "muc": "Bang_SID_STAR_VVLT_docx_CO_chang_cua_ca_9_chuyen",
             "can_xac_nhan": True,
             "ly_do": (
                 "PHAT HIEN khi dung ho so luat (27/12/2026, sau khi nguoi dung da "
                 "chot phuong an 2): Bang_SID_STAR_VVLT.docx -- mot bang NGUOI DUNG "
                 "CUNG CAP 22/12/2026, 8 cot -- CO truong 'chang' (san bay di/den) "
                 "cho CA 48 callsign, ke ca 9 chuyen ma 6 bo ke hoach bay tren may "
                 "khong tra duoc. Doi chieu voi quy uoc quoc tich hang: 8/9 chuyen "
                 "KHOP (VJC354 SGN-BMV, PIC6221 VCL-SGN, BAV170 SGN-DAD, VJC1144 "
                 "SGN-HAN, BAV254 SGN-HAN, BAV1123 UIH-SGN deu NOI DIA -> TSN; "
                 "TGW306 SIN-SGN va QDA6189 YIH-SGN deu QUOC TE hang nuoc ngoai -> "
                 "LT). DUY NHAT VJC890 LECH: bang ghi 'SGN -> KHH (Cao Hung, Dai "
                 "Loan)*' tuc QUOC TE, hang Viet Nam, cu ly lon vong > 1.000 km -> "
                 "theo tieu chi muc 5.6.2 thi phai SANG LONG THANH, trong khi quy "
                 "uoc quoc tich hang giu no o TSN. Chinh ban ghi do cung tu danh "
                 "dau khong chac (dau '*' va ghi chu 'Chang goc tu TP.HCM di Cao "
                 "Hung; cuoi 2026 ma VJ890 tai dung cho SIN->DAD'). KICH BAN GIU "
                 "DUNG QUYET DINH CUA NGUOI DUNG (VJC890 o lai TSN, ket qua 15 LT / "
                 "33 TSN = 31,3%); neu doi VJC890 sang LT thi thanh 16/32 = 33,3%. "
                 "CAN nguoi dung xac nhan chon ban nao."),
             "anh_huong": "1 lan chuyen (VJC890, DEP, khe 1) -- 31,3% so voi 33,3%",
             },
            {"ma": "CX-C",
             "muc": "O_D_cua_39_chuyen_lay_tu_ngay_khac",
             "can_xac_nhan": True,
             "ly_do": ks["can_xac_nhan_tong_hop"][1]["noi_dung"],
             },
            {"ma": "CX-D",
             "muc": "loai_tau_bay_LECH_giua_hai_bang_nguon",
             "can_xac_nhan": True,
             "ly_do": (
                 "Bang_SID_STAR.docx (TSN) va Bang_SID_STAR_VVLT.docx (LT) gan loai "
                 "tau bay KHAC NHAU cho cung mot callsign (vd HVN307 = A321 o bang "
                 "TSN, B789 o bang LT; HVN650 = A21N / A321). Mot lan chuyen chi co "
                 "MOT loai tau bay thuc. Kich ban dung: nhanh TSN lay loai cua bang "
                 "TSN, nhanh LT lay loai cua bang LT -- vi khoi lenh cua nhanh LT "
                 "duoc NHAP NGUYEN tu kich ban da hieu chuan BADA theo dung loai do. "
                 "Ca hai tri deu duoc ghi trong `bang_48` (loai_tau_bay_bang_TSN / "
                 "loai_tau_bay_bang_LT) de doi chieu. CAN nguoi dung cho danh sach "
                 "loai tau bay that cua 48 lan chuyen."),
             },
            {"ma": "CX-E",
             "muc": "quy_tac_phan_chia_la_GIA_DINH_NGHIEN_CUU",
             "can_xac_nhan": False,
             "ly_do": ks["can_xac_nhan_tong_hop"][2]["noi_dung"],
             },
            {"ma": "CX-F",
             "muc": "mau_48_chuyen_la_GIO_CAO_DIEM_nen_31_3_pct_thap_hon_39_4_pct",
             "can_xac_nhan": False,
             "ly_do": (
                 "Mau 48 chuyen KHONG dai dien cho co cau ca nam: 31,3% ve LT so "
                 "voi ty le nam 39,4% (Thuyet minh Bang 11). Rieng chieu DI lech "
                 "manh (5/24 = 20,8% so voi 39,5% cua Bang 12). DAY LA DAC TINH CUA "
                 "MAU, KHONG PHAI LOI: Bang 14a cho gio cao diem 07:00-07:59 ngay "
                 "24/02/2026 ghi cua ra KADUM chiem 85,2% luong di -- gio cao diem "
                 "cua TSN nang ve noi dia huong Bac, ma noi dia thi GIU TAI TSN."),
             },
            {"ma": "CX-G",
             "muc": "chuyen_ve_LT_DOI_duong_bay_va_cua_vao",
             "can_xac_nhan": False,
             "ly_do": (
                 "CX5 cua ho so khao sat: chuyen ve LT KHONG duoc giu nguyen "
                 "SID/STAR hien hanh cua TSN. DA AP DUNG cho CA 15 chuyen: khoi "
                 "lenh lay tu VVLT-48CHUYEN-LT754-23R23L.scn nen moi chuyen bay "
                 "phuong thuc VVLT theo dung huong. Kiem chung: 4 chuyen tu "
                 "Singapore (VJC812, HVN650, SIA184, TGW306) di NIXIV 9P vao cua "
                 "LT-GA03 AKVUK -- dung dieu CX5 doi hoi (PL8: luong den LT tu phia "
                 "Nam qua L637/L643 vao LT-GA03), KHONG con di qua W9/GUTAX cua "
                 "TSN nhu hien hanh."),
             },
            {"ma": "CX-H",
             "muc": "gan_lai_phuong_thuc_cho_tung_chuyen_nhanh_TSN",
             "can_xac_nhan": True,
             "ly_do": (
                 "33 chuyen con tai TSN giu nguyen callsign + loai tau bay tu "
                 "Bang_SID_STAR.docx nhung PHUONG THUC duoc GAN LAI theo bang chia "
                 "tai Bang 31 / Bang 12+40 (truong `star_series5_cu` / "
                 "`sid_series5_cu` giu phuong thuc cu de truy vet; truong "
                 "`huong_bay_thuc` / `chang_thuc` ghi huong va chang that de doi "
                 "chieu). Khong anh xa truc tiep duoc series-5 -> series-9 vi V4.1 "
                 "TAI CAU TRUC diem vao: STAR TSN cua V4.1 chi con BMT/BIXEX/TRN/"
                 "VEPKI/SAPEN, trong khi series-5 dung DOVIN/NIXIV/PTH/ANBOV. Tu "
                 "28/12/2026 viec gan dua tren PHUONG VI huong bay that, nen "
                 "`huong_bay_thuc` / `chang_thuc` khong con la truong doi chieu ma la "
                 "CAN CU GAN."),
             },
            {"ma": "CX-I",
             "muc": "cao_do_TS900_la_SUY_DIEN_tu_PDG_3_3",
             "can_xac_nhan": True,
             "ly_do": (
                 "TS900 KHONG co khong che trong bang ma hoa PTB. Tri cu la z CUA NET "
                 "VE trong KMZ -- cung mot diem nhung mang 473 ft tren NIXIV 9C va "
                 "911 ft tren DADEM/POTIX 9C, tu no da cho thay day khong phai so lieu "
                 "phuong thuc. Da thay bang PDG 3,3 % tinh tu DER 25L (ICAO Doc 8168 "
                 "Vol II muc 2.2): 16 ft + 200 ft/NM x 5,16 NM = 1.048 ft. CAN bang ma "
                 "hoa PTB chinh thuc de thay so suy dien nay. Phat hien tu ban danh gia "
                 "doc lap 28/12/2026; chu du an chot phuong an nang theo PDG cung ngay."),
             },
            {"ma": "CX-J",
             "muc": "hai_chuyen_khong_tra_duoc_toa_do_san_bay_doi_ung",
             "can_xac_nhan": True,
             "so_chuyen": 2,
             "danh_sach": ["HVN921", "VJC248"],
             "ly_do": (
                 "VDTI (Techo, Phnom Penh) va VVTX (Tho Xuan) KHONG co trong "
                 "bluesky/resources/navdata/airports.dat. Phuong vi quy chieu cua hai "
                 "chuyen nay lay tu TU CHI HUONG theo ban 8 huong (Tay Bac = 315 do, "
                 "Bac = 0 do) thay vi do tu toa do san bay that -- xem truong "
                 "`can_xac_nhan_phuong_vi` cua tung chuyen. Ca hai van ra/vao cua gan "
                 "nhat, nhung can cu yeu hon 31 chuyen con lai."),
             },
            *[m for m in r96["can_xac_nhan_tong_hop"]
              if m["muc"] in ("luong_di_huong_Dong/Dong_Nam",
                              "chia_trong_tung_cua_vao / cua_ra",
                              "khong_co_bang_chia_luong_di_theo_cua_ra",
                              "doan_ha_cuoi_25R",
                              "cao_do_vao_STAR_cua_TSN_kep_ve_FL110",
                              "giao_cat_tai_ANHOA_chua_tach_duoc_bang_do_cao",
                              "cao_do_mat_dat_ghim_0_ft",
                              "toc_do_tren_STAR_series9",
                              "cao_do_TS900_khac_nhau_theo_SID")],
        ],
        "quy_tac_engine_phai_tuan_thu": r96["quy_tac_engine_phai_tuan_thu"],
        "san_pham_du_kien": {
            "scn": f"Kich_ban_TSN-LT_NEW/{TEN}.scn",
            "plan": f"{TEN}.plan.json",
            "chains": "tsnlt_chia48_chains.json",
            "probe": f"{TEN}.probe.json",
            "kiemchung": f"{TEN}.kiemchung.json",
            "bao_cao": "BaoCao_TSNLT_25_23_CHIA48.md",
            "test_khoa_bat_bien": "tests/test_kich_ban_chia48.py",
        },
    }

    json.dump(r, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # ------------------------------------------------------------- in ket qua
    print(f"Da ghi {os.path.basename(OUT)}")
    print(f"\nPHAN CHIA 48 LAN CHUYEN")
    print(f"  Con tai TSN : {len(tsn):2d} ({n_arr_ts} den / {n_dep_ts} di)")
    print(f"  Sang LT     : {len(lt):2d} ({n_arr_lt} den / {n_dep_lt} di)")
    print(f"  TONG        : {len(bang48):2d}   -> LT chiem {len(lt) / 48 * 100:.1f}%")
    print(f"  Xac dinh bang du lieu : 39 chuyen "
          f"({len([b for b in bang48 if b['can_cu'] == 'du_lieu_that' and b['san_bay_sau_phan_chia'] == 'VVLT'])} LT / "
          f"{len([b for b in bang48 if b['can_cu'] == 'du_lieu_that' and b['san_bay_sau_phan_chia'] == 'VVTS'])} TSN)")
    print(f"  Theo quy uoc nguoi dung: 9 chuyen (2 LT / 7 TSN) -- can_xac_nhan: true")

    print(f"\nCHIA TAI LUONG DEN TSN (Bang 31) -- {n_arr_ts} chuyen:")
    for cua, n in sorted(cua_arr.items()):
        b = BANG31_TSN[cua]
        print(f"  {cua} {b['khu_cho']:14s} {b['ty_le_tm']:>6s} -> {n:2d} chuyen "
              f"({n / n_arr_ts * 100:4.1f}%)")
    for s, n in sorted(arr_theo_star.items()):
        print(f"      {s:9s} ({STAR_CUA_VAO[s]['cua']}) {n:2d}")
    print(f"\nCHIA TAI LUONG DI TSN (Bang 12 + Bang 40) -- {n_dep_ts} chuyen:")
    for h, n in sorted(huong_dep.items()):
        print(f"  {h:14s} {BANG12_DI_TSN[h]:6d} luot/nam -> {n:2d} chuyen")
    for c, n in sorted(dep_theo_cua.items()):
        print(f"      {c} {BANG40_CUA_RA[c]['diem']:6s} {n:2d}")
    for s, n in sorted(dep_theo_sid.items()):
        print(f"        {s:9s} ({SID_CUA_RA[s]['cua']}) {n:2d}")

    print(f"\nNHANH LONG THANH -- {len(chuyen_lt)} chuyen, cap giu lai trong "
          f"nhanh LT: {sorted({c['cap_trong_nhanh_LT'] for c in chuyen_lt})}")
    for c in chuyen_lt:
        print(f"  {c['callsign']:9s} {c['loai']} cap{c['cap_trong_nhanh_LT']:3d} "
              f"{c['phuong_thuc_vvlt']:9s} -> {str(c['iaf_hoac_end_fix']):6s} "
              f"{str(c['cua_vao_LT'] or ''):8s} {c['huong_bay']:14s} {c['chang']}")

    print(f"\nKHE THOI GIAN (bang 48 chuyen goc)")
    print(f"  den TSN: {sorted(b['thu_tu_goc'] for b in tsn if b['loai'] == 'ARR')}")
    print(f"  den LT : {sorted(b['thu_tu_goc'] for b in lt if b['loai'] == 'ARR')}")
    print(f"  di  TSN: {sorted(b['thu_tu_goc'] for b in tsn if b['loai'] == 'DEP')}")
    print(f"  di  LT : {sorted(b['thu_tu_goc'] for b in lt if b['loai'] == 'DEP')}")


if __name__ == "__main__":
    main()
