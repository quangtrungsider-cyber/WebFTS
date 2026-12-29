"""
Kiem chung DOC LAP cac polygon PK1A/PK1B/PK5A/PK5B New da ghi vao
vatm_acc_fir_sectors.geojson.

DOC LAP nghia la: script nay KHONG import gi tu add_pk1_pk5_new_sectors.py.
Toan bo toa do moc duoi day duoc go lai tu van ban goc:

  [BC3354-I-1]  Phu luc kem BC 3354/BC-QLBMN 06/10/2026, Phu luc I tr.1
                -- danh sach toa do bien FIR Ho Chi Minh
  [BC3354-I-9]  Phu luc I tr.9 -- mo ta Phan khu 5 hien hanh
  [BC3354-III]  Phu luc III tr.30 -- bang ranh gioi cac phan khu moi
  [PL8-71]      "Phu luc 8 - Du thao so do phan chia vung troi moi" tr.71
                -- dinh nghia 5A.1 / 5A.2 / 5A.3 / 5B (nguon day du nhat,
                Phu luc III cua BC 3354 de TRONG o ca 5A)
  [AIP-ENR33]   AIP VN ENR 3.3 (vietnam_ats_route_points.csv) -- OSIXA,
                UDOSI, EXOTO, VIMUT, RUTIT

Chay:  python "FTS Server/tools/airways/_verify_pk1_pk5_new_sectors.py"
"""
import json
import math
import sys
from pathlib import Path

from shapely.geometry import Polygon
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[3]
GEOJSON_PATH = ROOT / "WebATM/static/data/vatm_kmz/vatm_acc_fir_sectors.geojson"
INDEX_PATH = ROOT / "WebATM/static/data/vatm_kmz/airspace_index.json"

NM = 1852.0
R_EARTH = 6371008.8


def dms(d, m, s=0.0):
    return d + m / 60.0 + s / 3600.0


# (lat, lon) go lai tu van ban goc -- KHONG copy tu script sinh
PT = {
    "D01": (13.305556, 107.607778),
    "D02": (14.686111, 107.556667),
    "D04": (16.000000, 110.345278),
    "D05": (15.679444, 110.698056),
    "D08": (9.564722, 112.368889),
    "D19": (10.237222, 108.246944),
    "D20": (11.458056, 109.157500),
    "D21": (11.904444, 109.492778),
    "D23": (13.363889, 108.506111),
    "D24": (13.260556, 108.657500),
    "DN4": (12.509722, 108.648611),
    "E01": (13.330833, 107.990833),
    "P01": (12.101944, 108.406667),
    "P05": (10.590833, 107.447222),
    "P06": (9.575833, 108.995000),
    "P07": (10.634444, 110.017778),
    "P08": (11.062778, 109.148056),
    "P09": (11.543889, 109.219722),
    "P10": (15.236944, 108.425278),
    "P11": (9.555000, 109.333889),
    "P12": (11.942222, 108.641389),
    "VIMUT": (dms(13, 57, 45), dms(109, 31, 17)),      # [AIP-ENR33]
    "OSIXA": (dms(9, 31, 20), dms(109, 50, 38)),       # [AIP-ENR33]
    "UDOSI": (dms(9, 32, 49), dms(111, 10, 53)),       # [AIP-ENR33]
    "EXOTO": (dms(15, 21, 30), dms(111, 3, 0)),        # [AIP-ENR33]
    "RUTIT": (dms(10, 27, 15), dms(107, 45, 27)),      # [AIP-ENR33]
    "DONDA": (dms(14, 42, 12), dms(112, 1, 18)),       # [BC3354-I-9] vi tuyen 14d42'12"
    "D29": (dms(14, 42, 12), 112.638333),              # [BC3354-I-9] + Hinh 12
    "FIR_SE": (dms(10, 30), dms(114, 0)),              # [BC3354-I-1]
    "FIR_NE": (dms(14, 42, 12), dms(114, 0)),          # [BC3354-I-9]
}

VI_TUYEN_BAC = dms(14, 42, 12)
KINH_TUYEN_MANILA = 114.0

# [BC3354-I-1] bien FIR HCM, phan phia dong (bo doan bien gioi tren bo)
FIR_HCM = [
    (dms(10, 22), dms(103, 44)), (dms(9, 0), dms(102, 40)),
    (dms(7, 0), dms(103, 0)), (dms(7, 0), dms(108, 0)),
    (dms(10, 30), dms(114, 0)), (dms(16, 40), dms(114, 0)),
    (dms(17, 0), dms(114, 15)), (dms(17, 0), dms(111, 30)),
    (dms(17, 40), dms(109, 40)), (dms(17, 13), dms(108, 0)),
    (dms(17, 0), dms(107, 18)), (dms(17, 0), dms(106, 24)),
]

# [BC3354-III] vanh cac phan khu moi, nguyen van thu tu diem trong bang
VANH_VAN_BAN = {
    "PK1NEW_1A": ["D02", "P10", "D23", "E01", "D01"],
    "PK1NEW_1B1": ["P10", "D04", "D05", "VIMUT", "DN4", "D24", "D23"],
    "PK1NEW_1B2": ["DN4", "VIMUT", "D21", "P09", "P12"],
    "PK5NEW_5A2": ["DN4", "VIMUT", "D21", "P09", "P12"],
    "PK5NEW_5A3": ["DN4", "P12", "P09", "P08", "P07", "P11", "P06", "RUTIT", "P05", "P01"],
    "PK5NEW_5A1": ["D05", "DONDA", "D29", "P07", "P08", "P09", "D21", "VIMUT"],
    "PK5NEW_5B": ["D29", "P07", "P11", "OSIXA", "UDOSI", "D08", "FIR_SE", "FIR_NE"],
}

# [BC3354-I-9] Phan khu 5 hien hanh, phan GND-FL460
PK5_HIEN_HANH = ["D05", "VIMUT", "D21", "D20", "D19", "OSIXA", "D08",
                 "FIR_SE", "FIR_NE", "DONDA", "EXOTO"]


def poly(names):
    return Polygon([(PT[n][1], PT[n][0]) for n in names])


def km2(p):
    return abs(_proj(p).area) / 1e6


def _proj(p):
    import shapely
    return shapely.transform(p, lambda a: [
        [math.radians(x) * R_EARTH * math.cos(math.radians(12.0)),
         math.radians(y) * R_EARTH] for x, y in a])


def haversine_nm(a, b):
    (la1, lo1), (la2, lo2) = a, b
    p1, p2 = math.radians(la1), math.radians(la2)
    dp, dl = p2 - p1, math.radians(lo2 - lo1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R_EARTH * math.asin(math.sqrt(h)) / NM


def main():
    ket_qua = []

    def kiem(ten, dat, chi_tiet=""):
        ket_qua.append((dat, ten, chi_tiet))

    geo = json.loads(GEOJSON_PATH.read_text(encoding="utf-8"))
    feats = {}
    trung_lap = []
    for f in geo["features"]:
        fid = f["properties"]["id"]
        if fid.startswith(("PK1NEW_", "PK5NEW_")):
            if fid in feats:
                trung_lap.append(fid)
            feats[fid] = f

    kiem("co du 7 feature PK1NEW_/PK5NEW_", len(feats) == 7, f"co {len(feats)}")
    kiem("khong feature nao bi trung lap", not trung_lap, str(trung_lap))

    # 1. tung vanh khop tung diem voi van ban
    for fid, names in VANH_VAN_BAN.items():
        if fid not in feats:
            kiem(f"{fid}: co trong geojson", False)
            continue
        ring = feats[fid]["geometry"]["coordinates"][0]
        kiem(f"{fid}: vanh khep kin", ring[0] == ring[-1])
        mong = [(round(c[1], 6), round(c[0], 6)) for c in ring[:-1]]
        can = [(round(PT[n][0], 6), round(PT[n][1], 6)) for n in names]
        lech = [f"{names[i]} lech {haversine_nm(can[i], mong[i]):.2f} NM"
                for i in range(min(len(can), len(mong)))
                if haversine_nm(can[i], mong[i]) > 0.05]
        kiem(f"{fid}: {len(names)} dinh dung thu tu van ban",
             len(mong) == len(can) and not lech,
             f"{len(mong)} dinh; {lech}" if (len(mong) != len(can) or lech) else "")

    # 2. D29 va DONDA nam dung tren vi tuyen 14d42'12"B
    for n in ("D29", "DONDA", "FIR_NE"):
        kiem(f"{n} nam tren vi tuyen 14d42'12\"B",
             abs(PT[n][0] - VI_TUYEN_BAC) < 1e-6, f"lat={PT[n][0]:.6f}")

    # 3. hai goc FIR nam dung tren kinh tuyen 114 do Dong
    for n in ("FIR_SE", "FIR_NE"):
        kiem(f"{n} nam tren kinh tuyen 114 do Dong",
             abs(PT[n][1] - KINH_TUYEN_MANILA) < 1e-9)

    # 4. D08 phai nam tren doan bien FIR HCM/Singapore (108E/7N -> 114E/10d30N)
    a, b = (dms(7, 0), dms(108, 0)), (dms(10, 30), dms(114, 0))
    t = (PT["D08"][1] - a[1]) / (b[1] - a[1])
    lat_tren_bien = a[0] + (b[0] - a[0]) * t
    d = haversine_nm((lat_tren_bien, PT["D08"][1]), PT["D08"])
    kiem("D08 nam tren bien FIR HCM/Singapore (sai so < 1 NM)", d < 1.0,
         f"lech {d:.2f} NM")

    # 5. khong polygon nao tran ra ngoai FIR HCM
    fir = Polygon([(lo, la) for la, lo in FIR_HCM])
    for fid, f in sorted(feats.items()):
        p = Polygon(f["geometry"]["coordinates"][0])
        kiem(f"{fid}: hinh hoc hop le", p.is_valid)
        ngoai = p.difference(fir)
        # bo qua phan phia tay (doan bien gioi tren bo khong mo hinh duoc)
        ngoai = ngoai if ngoai.is_empty else ngoai.intersection(
            Polygon([(108.5, 5), (116, 5), (116, 18), (108.5, 18)]))
        kiem(f"{fid}: khong tran ra ngoai FIR HCM (phia bien)",
             ngoai.is_empty or km2(ngoai) < 1.0,
             "" if ngoai.is_empty else f"tran {km2(ngoai):.0f} km2")

    # 6. 5A.1 va 5B phu kin PK5 hien hanh, khong chong lan
    pk5 = poly(PK5_HIEN_HANH)
    a1 = Polygon(feats["PK5NEW_5A1"]["geometry"]["coordinates"][0])
    b5 = Polygon(feats["PK5NEW_5B"]["geometry"]["coordinates"][0])
    kiem("5A.1 va 5B khong chong lan", a1.intersection(b5).area < 1e-12,
         f"{km2(a1.intersection(b5)):.1f} km2")

    ho = pk5.difference(unary_union([a1, b5]))
    manh = sorted(list(ho.geoms) if ho.geom_type == "MultiPolygon" else [ho],
                  key=km2, reverse=True)
    manh = [m for m in manh if km2(m) > 1.0]
    # manh duy nhat duoc phep ho: tam giac D19-D20 (5A.3 chi phu tu FL305)
    phia_dong = [m for m in manh if m.bounds[0] > 110.0]
    kiem("khong con khoang ho nao o phia dong PK5", not phia_dong,
         "; ".join(f"{km2(m):.0f} km2 lon {m.bounds[0]:.2f}..{m.bounds[2]:.2f}"
                   for m in phia_dong))
    # Hai mach ho duoc phep, deu do chinh van ban:
    #  (a) tam giac D19-D20 phia tay-nam: [BC3354-III] cho 5A.3 phu vung nay
    #      tu FL305 tro len, tang duoi khong thuoc 5A/5B.
    #  (b) dai mong ~34 km2 doc bien nam: [BC3354-I-9] ta PK5 hien hanh di
    #      OSIXA - D08 thang, con [BC3354-III] ta 5B di OSIXA - UDOSI - D08;
    #      UDOSI nam lech bac ~1.4 NM so voi day cung OSIXA-D08.
    la_tay_nam = [m for m in manh if m.bounds[2] < 110.1]
    la_dai_udosi = [m for m in manh if m.bounds[2] >= 110.1 and km2(m) < 50
                    and m.bounds[3] < 9.7]
    con_lai = [m for m in manh if m not in la_tay_nam and m not in la_dai_udosi]
    kiem("khoang ho chi gom tam giac D19-D20 va dai UDOSI da biet",
         len(la_tay_nam) <= 1 and not con_lai,
         "; ".join(f"{km2(m):.0f} km2 lon {m.bounds[0]:.2f}..{m.bounds[2]:.2f}"
                   for m in con_lai))

    # 7. airspace_index tro dung feature
    idx = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
    hcm = idx["ACC"]["ACC Hồ Chí Minh"]
    mong_doi = {
        "Phân khu 1A New (dự thảo tách)": ["PK1NEW_1A"],
        "Phân khu 1B New (dự thảo tách)": ["PK1NEW_1B1", "PK1NEW_1B2"],
        "Phân khu 5A New (dự thảo tách)": ["PK5NEW_5A1", "PK5NEW_5A2", "PK5NEW_5A3"],
        "Phân khu 5B New (dự thảo tách)": ["PK5NEW_5B"],
    }
    for k, v in mong_doi.items():
        kiem(f"airspace_index: {k}", hcm.get(k) == v, str(hcm.get(k)))

    print(f"PK5 hien hanh (dung lai tu [BC3354-I-9]): {km2(pk5):9.0f} km2")
    print(f"  5A.1 = {km2(a1):9.0f} km2   5B = {km2(b5):9.0f} km2"
          f"   hop = {km2(unary_union([a1, b5])):9.0f} km2")
    print()
    truot = 0
    for dat, ten, ct in ket_qua:
        if not dat:
            truot += 1
        print(f"  [{'OK  ' if dat else 'TRUOT'}] {ten}" + (f"  -- {ct}" if ct else ""))
    print(f"\n{len(ket_qua) - truot}/{len(ket_qua)} phep kiem DAT")
    return 1 if truot else 0


if __name__ == "__main__":
    sys.exit(main())
