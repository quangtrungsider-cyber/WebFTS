"""
Kiem chung DOC LAP toan bo cac polygon phan khu DU THAO ACC Ho Chi Minh
(PK1A/1B, PK2, PK3, PK4, PK5A/5B, PK6, PK7) trong vatm_acc_fir_sectors.geojson.

DOC LAP: khong import gi tu cac script sinh. Vanh diem va dai muc bay duoi
day go lai tu van ban goc; toa do diem go lai tu AIP.

Nguon:
  [PL8]         "Phu luc 8 - Du thao so do phan chia vung troi moi" tr.65-74
                -- dinh nghia 10 vung troi cua PK1..PK7 (tru 2.1, 6.1 can
                P02/P03/P04 chua co toa do)
  [BC3354-I-1]  BC 3354/BC-QLBMN 06/10/2026 Phu luc I tr.1 -- bien FIR HCM
  [AIP]         AIP ENR 2.1 / ENR 3.3 qua vietnam_acc_sector_boundaries.geojson
                va vietnam_ats_route_points.csv

Phep kiem quan trong nhat: CHONG LAN. Hai phan khu chi duoc phep trung nhau
theo phuong ngang NEU dai muc bay cua chung khong giao -- tuc xep tang. Neu
vua trung ngang vua giao cao do thi la loi that.

Chay:  python "FTS Server/tools/airways/_verify_pk_new_toan_bo.py"
"""
import json
import math
import sys
from itertools import combinations
from pathlib import Path

import shapely
from shapely.geometry import Polygon

ROOT = Path(__file__).resolve().parents[3]
GEOJSON_PATH = ROOT / "WebATM/static/data/vatm_kmz/vatm_acc_fir_sectors.geojson"
INDEX_PATH = ROOT / "WebATM/static/data/vatm_kmz/airspace_index.json"

NM = 1852.0
R = 6371008.8


def dms(d, m, s=0.0):
    return d + m / 60.0 + s / 3600.0


PT = {
    "D01": (13.305556, 107.607778), "D02": (14.686111, 107.556667),
    "D04": (16.000000, 110.345278), "D05": (15.679444, 110.698056),
    "D08": (9.564722, 112.368889), "D15": (11.262500, 105.910278),
    "D21": (11.904444, 109.492778), "D23": (13.363889, 108.506111),
    "D24": (13.260556, 108.657500), "D25": (8.241389, 106.772778),
    "D26": (8.571667, 105.889722), "D27": (8.843333, 104.559167),
    "D28": (10.718611, 105.094722), "DN2": (7.000000, 104.843056),
    "DN4": (12.509722, 108.648611), "E01": (13.330833, 107.990833),
    "VIGEN": (7.995556, 105.369444), "TULTU": (9.683056, 106.897778),
    "RUNOP": (11.088056, 106.638333), "RG": (9.959444, 105.133056),
    "P01": (12.101944, 108.406667), "P05": (10.590833, 107.447222),
    "P06": (9.575833, 108.995000), "P07": (10.634444, 110.017778),
    "P08": (11.062778, 109.148056), "P09": (11.543889, 109.219722),
    "P10": (15.236944, 108.425278), "P11": (9.555000, 109.333889),
    "P12": (11.942222, 108.641389),
    "VIMUT": (dms(13, 57, 45), dms(109, 31, 17)),
    "OSIXA": (dms(9, 31, 20), dms(109, 50, 38)),
    "UDOSI": (dms(9, 32, 49), dms(111, 10, 53)),
    "RUTIT": (dms(10, 27, 15), dms(107, 45, 27)),
    "ESDOB": (dms(10, 53, 19), dms(106, 57, 50)),
    "NIXIV": (dms(9, 23, 36), dms(106, 38, 2)),
    "VEPKI": (dms(9, 6, 21), dms(106, 22, 25)),
    "DONDA": (dms(14, 42, 12), dms(112, 1, 18)),
    "D29": (dms(14, 42, 12), 112.638333),
    "FIR_SE": (dms(10, 30), dms(114, 0)),
    "FIR_NE": (dms(14, 42, 12), dms(114, 0)),
    "FIR_7N_108E": (7.000000, 108.000000),
    "FIR_7N_103E": (7.000000, 103.000000),
    "FIR_9N_102E": (9.000000, dms(102, 40)),
    "FIR_1022N": (dms(10, 22), dms(103, 44)),
}

# id -> (vanh diem [PL8], FL duoi, FL tren)
VUNG_TROI = {
    "PK1NEW_1A":  (["D02", "P10", "D23", "E01", "D01"], 0, 460),
    "PK1NEW_1B1": (["P10", "D04", "D05", "VIMUT", "DN4", "D24", "D23"], 0, 460),
    "PK1NEW_1B2": (["DN4", "VIMUT", "D21", "P09", "P12"], 0, 265),
    "PK2NEW_22":  (["DN4", "P12", "P01"], 0, 305),
    "PK3NEW_31":  (["D28", "RG", "D27", "D26", "VIGEN", "DN2",
                    "FIR_7N_103E", "FIR_9N_102E", "FIR_1022N"], 0, 460),
    "PK3NEW_32":  (["D28", "D15", "RUNOP", "ESDOB", "P05", "TULTU", "D26", "D27", "RG"], 305, 460),
    "PK4NEW_41":  (["DN2", "VIGEN", "D26", "D25", "P06", "P11", "OSIXA", "UDOSI",
                    "D08", "FIR_7N_108E"], 0, 460),
    "PK4NEW_42":  (["P05", "TULTU", "NIXIV", "VEPKI", "D26", "D25", "P06", "RUTIT"], 305, 460),
    "PK5NEW_5A1": (["D05", "DONDA", "D29", "P07", "P08", "P09", "D21", "VIMUT"], 0, 460),
    "PK5NEW_5A2": (["DN4", "VIMUT", "D21", "P09", "P12"], 265, 460),
    "PK5NEW_5A3": (["DN4", "P12", "P09", "P08", "P07", "P11", "P06", "RUTIT", "P05", "P01"], 305, 460),
    "PK5NEW_5B":  (["D29", "P07", "P11", "OSIXA", "UDOSI", "D08", "FIR_SE", "FIR_NE"], 0, 460),
    "PK6NEW_62":  (["P01", "P12", "P09", "P08", "P05"], 0, 305),
    "PK6NEW_63":  (["P08", "P07", "P11", "P06", "RUTIT", "P05"], 0, 305),
    "PK7NEW_7":   (["D15", "RUNOP", "ESDOB", "P05", "RUTIT", "P06", "D25", "D26",
                    "D27", "RG", "D28"], 0, 305),
}

MUC_CHON = {
    "Phân khu 1A New (dự thảo tách)": ["PK1NEW_1A"],
    "Phân khu 1B New (dự thảo tách)": ["PK1NEW_1B1", "PK1NEW_1B2"],
    "Phân khu 2 New (dự thảo)": ["PK2NEW_22"],
    "Phân khu 3 New (dự thảo)": ["PK3NEW_31", "PK3NEW_32"],
    "Phân khu 4 New (dự thảo)": ["PK4NEW_41", "PK4NEW_42"],
    "Phân khu 5A New (dự thảo tách)": ["PK5NEW_5A1", "PK5NEW_5A2", "PK5NEW_5A3"],
    "Phân khu 5B New (dự thảo tách)": ["PK5NEW_5B"],
    "Phân khu 6 New (dự thảo)": ["PK6NEW_62", "PK6NEW_63"],
    "Phân khu 7 New (dự thảo)": ["PK7NEW_7"],
}


def poly(names):
    return Polygon([(PT[n][1], PT[n][0]) for n in names])


def km2(p):
    if p.is_empty:
        return 0.0
    return abs(shapely.transform(p, lambda a: [
        [math.radians(x) * R * math.cos(math.radians(12.0)), math.radians(y) * R]
        for x, y in a]).area) / 1e6


def haversine_nm(a, b):
    (la1, lo1), (la2, lo2) = a, b
    p1, p2 = math.radians(la1), math.radians(la2)
    h = (math.sin((p2 - p1) / 2) ** 2
         + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lo2 - lo1) / 2) ** 2)
    return 2 * R * math.asin(math.sqrt(h)) / NM


def main():
    kq = []

    def kiem(ten, dat, ct=""):
        kq.append((dat, ten, ct))

    geo = json.loads(GEOJSON_PATH.read_text(encoding="utf-8"))
    feats, trung = {}, []
    for f in geo["features"]:
        fid = f["properties"]["id"]
        if fid.startswith(("PK1NEW_", "PK2NEW_", "PK3NEW_", "PK4NEW_",
                           "PK5NEW_", "PK6NEW_", "PK7NEW_")):
            if fid in feats:
                trung.append(fid)
            feats[fid] = f

    kiem(f"co du {len(VUNG_TROI)} vung troi du thao",
         len(feats) == len(VUNG_TROI), f"co {len(feats)}")
    kiem("khong feature nao trung lap", not trung, str(trung))

    # 1. vanh khop tung diem voi van ban
    for fid, (names, _, _) in VUNG_TROI.items():
        if fid not in feats:
            kiem(f"{fid}: co trong geojson", False)
            continue
        ring = feats[fid]["geometry"]["coordinates"][0]
        kiem(f"{fid}: vanh khep kin", ring[0] == ring[-1])
        mong = [(c[1], c[0]) for c in ring[:-1]]
        can = [PT[n] for n in names]
        lech = [f"{names[i]} lech {haversine_nm(can[i], mong[i]):.2f} NM"
                for i in range(min(len(can), len(mong)))
                if haversine_nm(can[i], mong[i]) > 0.05]
        kiem(f"{fid}: {len(names)} dinh dung thu tu [PL8]",
             len(mong) == len(can) and not lech,
             f"{len(mong)} dinh; {lech}" if (len(mong) != len(can) or lech) else "")
        kiem(f"{fid}: hinh hoc hop le", Polygon(ring).is_valid)

    # 2. dai muc bay trong description khop van ban
    for fid, (_, lo, hi) in VUNG_TROI.items():
        if fid not in feats:
            continue
        d = feats[fid]["properties"].get("description", "")
        kiem(f"{fid}: dai muc bay FL{lo}-{hi}",
             f"DistVertUpper_Val {hi} " in d and f"DistVertLower_Val {lo} " in d)

    # 3. CHONG LAN -- chi duoc trung ngang neu dai muc bay KHONG giao
    G = {k: (poly(v[0]), v[1], v[2]) for k, v in VUNG_TROI.items()}

    # Cap duy nhat duoc phep chong, kem ly do va nguong do duoc:
    #   PK3NEW_32 x PK4NEW_42 -- [PL8] ta CUNG MOT duong ranh gioi theo hai
    #   cach: 3.2 ghi "TULTU - D26", 4.2 ghi "TULTU - NIXIV - VEPKI - D26".
    #   NIXIV va VEPKI la diem AIP that tren duong bay L643/W9/W23, nam lech
    #   ve phia TAY cua doan thang TULTU-D26 trong he kinh-vi do: 0,065 NM
    #   (~120 m) va 0,036 NM (~67 m). Chenh do tao mot dai mong ~7 km2. Day
    #   la hien vat cua phep ve duong thang trong he kinh-vi do, KHONG phai
    #   xung dot vung troi that.
    #
    #   NGUOI DUNG DA CHOT 29/12/2026: GIU NGUYEN THEO VAN BAN, khong sua
    #   vanh 3.2. Tuc KHONG duoc them NIXIV/VEPKI vao danh sach diem cua
    #   PK3NEW_32 de "lam khit" -- lam vay la sua danh sach diem ma Phu luc 8
    #   ghi ro. Dai 7 km2 nay la co y, khong phai loi bo sot.
    CHO_PHEP = {("PK3NEW_32", "PK4NEW_42"): 20.0}

    chong, da_biet = [], []
    for a, b in combinations(sorted(G), 2):
        pa, la, ha = G[a]
        pb, lb, hb = G[b]
        if not pa.intersects(pb):
            continue
        s = km2(pa.intersection(pb))
        if s < 1.0:                       # duoi 1 km2 = cham bien, khong tinh
            continue
        if min(ha, hb) - max(la, lb) <= 0:
            continue                      # xep tang, hop le
        nguong = CHO_PHEP.get((a, b))
        if nguong is not None and s <= nguong:
            da_biet.append(f"{a} x {b}: {s:.0f} km2 (da biet, nguong {nguong:.0f})")
            continue
        chong.append(f"{a} x {b}: {s:.0f} km2, FL{la}-{ha} vs FL{lb}-{hb}")
    kiem("khong cap nao vua trung ngang vua giao cao do (ngoai cap da biet)",
         not chong, "; ".join(chong))
    for d in da_biet:
        kiem(f"chong lan da biet trong nguong: {d}", True)

    # 4. khong tran ra ngoai FIR HCM (phia bien -- phia tay la bien gioi tren bo)
    fir = Polygon([(PT[n][1], PT[n][0]) for n in
                   ("FIR_1022N", "FIR_9N_102E", "FIR_7N_103E", "FIR_7N_108E",
                    "FIR_SE", "FIR_NE")]
                  + [(dms(114, 0), dms(16, 40)), (dms(114, 15), 17.0),
                     (dms(111, 30), 17.0), (dms(109, 40), dms(17, 40)),
                     (dms(108, 0), dms(17, 13)), (dms(107, 18), 17.0),
                     (dms(106, 24), 17.0)])
    bien = Polygon([(106.5, 5), (116, 5), (116, 18), (106.5, 18)])
    for fid in sorted(feats):
        p = Polygon(feats[fid]["geometry"]["coordinates"][0])
        ngoai = p.difference(fir).intersection(bien)
        kiem(f"{fid}: khong tran ra ngoai FIR HCM (phia bien)",
             ngoai.is_empty or km2(ngoai) < 1.0,
             "" if ngoai.is_empty else f"tran {km2(ngoai):.0f} km2")

    # 5. airspace_index tro dung feature
    hcm = json.loads(INDEX_PATH.read_text(encoding="utf-8"))["ACC"]["ACC Hồ Chí Minh"]
    for k, v in MUC_CHON.items():
        kiem(f"airspace_index: {k}", hcm.get(k) == v, str(hcm.get(k)))

    # 6. Khoang ho theo tung dai muc bay. Phai trung voi cho cua 2.1 va 6.1 --
    #    neu ho o cho khac la co van de.
    #
    #    Moc so sanh la VUNG TRACH NHIEM ACC HCM, KHONG phai ca FIR HCM:
    #    BC 3354 tr.1 ghi ro AOR = "FIR HCM sau khi da uy quyen mot phan vung
    #    troi Phan khu 1 cho ACC Ha Noi". Lan dau viet phep kiem nay toi lay
    #    ca FIR lam moc va ra khoang ho 360.510 km2 -- con so vo nghia, phan
    #    lon la vung da uy quyen cho ACC Ha Noi chu khong phai thieu sot.
    #    Nay lay hop cac da giac phan khu HIEN HANH trong chinh geojson nay.
    aor = shapely.union_all([
        Polygon(f["geometry"]["coordinates"][0]) for f in geo["features"]
        if "HO CHI MINH ACC" in (f["properties"].get("description") or "")
        and not f["properties"]["id"].startswith(
            ("PK1NEW_", "PK2NEW_", "PK3NEW_", "PK4NEW_",
             "PK5NEW_", "PK6NEW_", "PK7NEW_"))
    ])
    print("Khoang ho (vung trach nhiem ACC HCM chua co phan khu du thao phu):")
    for lo, hi in ((0, 265), (265, 305), (305, 460)):
        phu = [G[k][0] for k in G if G[k][1] <= lo and G[k][2] >= hi]
        ho = aor.difference(shapely.union_all(phu))
        manh = [m for m in (list(ho.geoms) if ho.geom_type == "MultiPolygon" else [ho])
                if km2(m) > 50]
        manh.sort(key=km2, reverse=True)
        print(f"  FL{lo}-{hi}: tong {km2(ho):8.0f} km2, {len(manh)} manh > 50 km2")
        for m in manh[:3]:
            b = m.bounds
            print(f"      {km2(m):8.0f} km2  lon {b[0]:.2f}..{b[2]:.2f}  lat {b[1]:.2f}..{b[3]:.2f}")
    print()

    # --- bao cao ---
    print("Dien tich tung vung troi du thao:")
    for fid in sorted(G):
        p, lo, hi = G[fid]
        print(f"  {fid:<12} FL{lo:>3}-{hi:<3} {km2(p):9.0f} km2")
    print()
    truot = sum(1 for d, _, _ in kq if not d)
    for d, ten, ct in kq:
        print(f"  [{'OK  ' if d else 'TRUOT'}] {ten}" + (f"  -- {ct}" if ct else ""))
    print(f"\n{len(kq) - truot}/{len(kq)} phep kiem DAT")
    print("Luu y: vung troi 2.1 va 6.1 CHUA dung (thieu toa do P02, P03, P04)")
    return 1 if truot else 0


if __name__ == "__main__":
    sys.exit(main())
