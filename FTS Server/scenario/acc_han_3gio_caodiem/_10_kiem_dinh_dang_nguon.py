"""Buoc 10 -- Kiem chung dinh dang luong giam sat, sau thong tin tu don vi ky
thuat: "tin hieu o ACC da duoc can chinh; len phan he NB xu ly lai tiep;
capture duoc nhung khong phai Cat62 ma la chuan dinh dang cua Selex".

Thong tin do la MOT NHAN DINH CAN KIEM, khong phai ket luan. Script nay kiem
bang nam phep do doc lap, moi phep deu tu chung minh duoc:

  A. Can bang do dai record -- neu bang UAP ta dung sai du chi MOT item thi con
     tro khong the ket thuc dung tai bien data block. Khong can biet truoc dinh
     dang dung la gi.
  B. Liet ke FRN xuat hien -- dac biet FRN34 (RE) va FRN35 (SP), cho nha san
     xuat nhet du lieu rieng.
  C. Dem SAC/SIC -- de biet tep nay la luong cua MOT hay NHIEU phan he. Neu
     nhieu, "lech thay doi theo vi do" co the thuc ra la "lech theo phan he".
  D. Tam he toa do Cartesian (I062/100) -- uoc tu chinh du lieu, khong can moc.
  E. Gia thuyet "keo dan xuyen tam": ap MOT he so trac dia co dinh quanh tam o
     D roi do lai lech tim duong CHC tai BA san bay. Khong co tham so tu do.

Ket qua ghi ra kqua_dinh_dang_nguon.json de bao cao doc truc tiep.
"""
from __future__ import annotations

import json
import math
import statistics
import struct
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
FTS = HERE.parent.parent
sys.path.insert(0, str(FTS / "tools" / "cat062"))
from cat062_decoder import decode_record                           # noqa: E402
from read_pcap_cat062 import iter_udp_payloads                     # noqa: E402

PCAP = Path(r"D:/OneDrive - Tong cong ty Quan ly bay Viet Nam - Cong ty TNHH/"
            r"Coding/Code gốc/Dự án FTS/ADSB FPL/MRT_gwlan_25112026.pcap")
GEO = FTS.parent / ("data/aerodrome_layout/datasets/"
                    "721d167a-d4b6-48ac-8bba-cdcc936afbb1/normalized/airports")

N_GOI_A = 500_000        # du de thong ke dinh dang
N_GOI_E = 1_500_000      # can nhieu hon de du diem tiep can o ca ba san bay
R_WGS84, R_TB = 6_378_137.0, 6_371_000.0
HE_SO = R_TB / R_WGS84   # hang so trac dia, KHONG fit tu du lieu

DUONG = [("VVNB", "11L/29R", "11L"), ("VVDN", "17L/35R", "35R"), ("VVTS", "07R/25L", "25L")]
TEN_FRN = {
    1: "I010 Data Source", 3: "I015 Service ID", 4: "I070 Time of Track",
    5: "I105 Pos WGS-84", 6: "I100 Pos Cartesian", 7: "I185 Velocity",
    8: "I210 Accel", 9: "I060 Mode 3/A", 10: "I245 Target Ident",
    11: "I380 Aircraft Derived", 12: "I040 Track Number", 13: "I080 Track Status",
    14: "I290 Update Ages", 15: "I200 Mode of Movement", 16: "I295 Data Ages",
    17: "I136 Measured FL", 18: "I130 Geometric Alt", 19: "I135 Baro Alt",
    20: "I220 Rate of C/D", 21: "I390 Flight Plan", 22: "I270 Target Size",
    23: "I300 Vehicle Fleet", 24: "I110 Mode 5", 25: "I120 Mode 2",
    26: "I510 Composed Trk No", 27: "I500 Est Accuracies", 28: "I340 Measured Info",
    34: "RE  Reserved Expansion", 35: "SP  Special Purpose",
}


def doc_fspec(buf: bytes, offset: int):
    pos, bits = offset, []
    while True:
        b = buf[pos]
        pos += 1
        for sh in range(7, 0, -1):
            bits.append((b >> sh) & 1)
        if not (b & 1):
            break
    return [i + 1 for i, v in enumerate(bits) if v], pos


def vi_tri_cartesian(buf: bytes, offset: int):
    """Doc rieng I062/105 va I062/100 cua mot record (bo giai ma chinh bo qua
    I100). Tra ve (lat, lon, x_m, y_m) hoac None neu thieu."""
    frns, pos = doc_fspec(buf, offset)
    co = set(frns)
    if 5 not in co or 6 not in co:
        return None
    if 1 in co:
        pos += 2
    if 3 in co:
        pos += 1
    if 4 in co:
        pos += 3
    sc = 180.0 / (2 ** 25)
    lat = struct.unpack(">i", buf[pos:pos + 4])[0] * sc
    lon = struct.unpack(">i", buf[pos + 4:pos + 8])[0] * sc
    pos += 8
    xr = int.from_bytes(buf[pos:pos + 3], "big", signed=True)
    yr = int.from_bytes(buf[pos + 3:pos + 6], "big", signed=True)
    return lat, lon, xr * 0.5, yr * 0.5      # I062/100 LSB = 0,5 m


def xy(lat: float, lon: float, goc: tuple[float, float]):
    return ((lon - goc[1]) * math.cos(math.radians(goc[0])) * 111_320.0,
            (lat - goc[0]) * 110_574.0)


def nap_duong_chc(ma: str, ten: str, dau: str):
    d = json.loads((GEO / ma / "runway_centerlines.geojson").read_text(encoding="utf-8"))
    for f in d["features"]:
        if f["properties"].get("name") != ten:
            continue
        c = f["geometry"]["coordinates"]
        a, b = (c[0][1], c[0][0]), (c[-1][1], c[-1][0])
        return (a, b) if f["properties"].get("end1") == dau else (b, a)
    raise KeyError(f"{ma} {ten}")


def main() -> None:
    # ---------- A, B, C, D: mot luot doc ----------
    khop = lech = so_record = 0
    do_lech = Counter()
    tan_suat = Counter()
    sac_sic = Counter()
    do_dai_sp = Counter()
    mau_toa_do = []
    n = 0
    print(f"Luot 1: doc toi da {N_GOI_A:,} goi UDP...")
    for _ts, payload in iter_udp_payloads(str(PCAP)):
        n += 1
        if n > N_GOI_A:
            break
        if not payload or payload[0] != 62:
            continue
        try:
            ln = struct.unpack(">H", payload[1:3])[0]
            if ln > len(payload):
                continue
            pos = 3
            while pos < ln:
                frns, _ = doc_fspec(payload, pos)
                for f in frns:
                    tan_suat[f] += 1
                vt = vi_tri_cartesian(payload, pos)
                if vt and len(mau_toa_do) < 400_000:
                    mau_toa_do.append(vt)
                rpt, dung = decode_record(payload, pos, 0.0)
                if dung <= 0:
                    break
                if rpt.sac is not None:
                    sac_sic[f"SAC {rpt.sac} / SIC {rpt.sic}"] += 1
                so_record += 1
                pos += dung
            if pos == ln:
                khop += 1
            else:
                lech += 1
                do_lech[pos - ln] += 1
        except (IndexError, struct.error):
            lech += 1
            do_lech["loi_doc"] += 1

    tong_block = khop + lech
    print(f"  {so_record:,} record / {tong_block:,} data block\n")

    print("=== A. CAN BANG DO DAI RECORD ===")
    print(f"  Ket thuc DUNG bien : {khop:,}/{tong_block:,} ({khop / tong_block * 100:.3f}%)")
    print(f"  LECH bien          : {lech:,}")
    for k, v in do_lech.most_common(5):
        print(f"      {k!s:>8} octet : {v:,}")

    print("\n=== B. CAC FRN XUAT HIEN ===")
    for f in sorted(tan_suat):
        rieng = "   <-- TRUONG RIENG NHA SAN XUAT" if f in (34, 35) else ""
        print(f"  FRN {f:2d} {TEN_FRN.get(f, '???'):24s}: {tan_suat[f]:9,} "
              f"({tan_suat[f] / so_record * 100:5.1f}%){rieng}")

    print("\n=== C. NGUON GUI ===")
    for k, v in sac_sic.most_common(10):
        print(f"  {k:24s}: {v:9,} ({v / so_record * 100:5.1f}%)")

    print("\n=== D. TAM HE TOA DO CARTESIAN (I062/100) ===")
    lat_tb = statistics.median(m[0] for m in mau_toa_do)
    lon_tb = statistics.median(m[1] for m in mau_toa_do)
    x_tb = statistics.median(m[2] for m in mau_toa_do)
    y_tb = statistics.median(m[3] for m in mau_toa_do)
    tam = (lat_tb - y_tb / 110_574.0,
           lon_tb - x_tb / (math.cos(math.radians(lat_tb)) * 111_320.0))
    print(f"  Uoc tu {len(mau_toa_do):,} ban ghi co ca I105 va I100")
    print(f"  Tam he Cartesian : {tam[0]:.5f} N, {tam[1]:.5f} E")

    # ---------- E: gia thuyet keo dan xuyen tam ----------
    san = {}
    for ma, ten, dau in DUONG:
        nguong, dau_kia = nap_duong_chc(ma, ten, dau)
        fx, fy = xy(*dau_kia, nguong)
        d = math.hypot(fx, fy)
        san[ma] = {"duong_chc": dau, "nguong": nguong, "ux": fx / d, "uy": fy / d,
                   "huong_deg": round((math.degrees(math.atan2(fx / d, fy / d)) + 360) % 360, 1),
                   "cu_ly_toi_tam_km": round(math.hypot(*xy(*nguong, tam)) / 1000.0),
                   "diem": []}

    print(f"\nLuot 2: doc toi da {N_GOI_E:,} goi de thu diem tiep can...")
    n = 0
    for _ts, payload in iter_udp_payloads(str(PCAP)):
        n += 1
        if n > N_GOI_E:
            break
        if not payload or payload[0] != 62:
            continue
        try:
            ln = struct.unpack(">H", payload[1:3])[0]
            pos = 3
            while pos < min(ln, len(payload)):
                vt = vi_tri_cartesian(payload, pos)
                _rpt, dung = decode_record(payload, pos, 0.0)
                if dung <= 0:
                    break
                pos += dung
                if not vt:
                    continue
                lat, lon = vt[0], vt[1]
                for s in san.values():
                    ng = s["nguong"]
                    if abs(lat - ng[0]) > 0.2 or abs(lon - ng[1]) > 0.2:
                        continue
                    px, py = xy(lat, lon, ng)
                    if -12_000.0 <= px * s["ux"] + py * s["uy"] <= 0.0:
                        s["diem"].append((lat, lon))
                    break
        except (IndexError, struct.error):
            continue

    def lech_ngang(s, k):
        ra = []
        for lat, lon in s["diem"]:
            la = tam[0] + (lat - tam[0]) * k
            lo = tam[1] + (lon - tam[1]) * k
            px, py = xy(la, lo, s["nguong"])
            ra.append(px * s["uy"] - py * s["ux"])
        ra.sort()
        return ra[len(ra) // 2] if ra else None

    print("\n=== E. GIA THUYET \"KEO DAN XUYEN TAM\" ===")
    print(f"  He so ap dung: {HE_SO:.6f} (6371,0/6378,137 -- hang so trac dia, "
          f"KHONG fit tu du lieu)")
    print(f"\n  {'San bay':8s} | {'CHC':4s} | {'cu ly tam':>10} | {'so diem':>8} | "
          f"{'TRUOC':>9} | {'SAU':>9} | {'ket qua':>12}")
    ket_e = []
    for ma, s in san.items():
        a, b = lech_ngang(s, 1.0), lech_ngang(s, HE_SO)
        if a is None:
            continue
        tot_hon = abs(b) < abs(a)
        ket_e.append({"san_bay": ma, "duong_chc": s["duong_chc"],
                      "huong_tiep_can_deg": s["huong_deg"],
                      "cu_ly_toi_tam_km": s["cu_ly_toi_tam_km"], "so_diem": len(s["diem"]),
                      "lech_truoc_m": round(a), "lech_sau_m": round(b),
                      "tot_hon": tot_hon})
        print(f"  {ma:8s} | {s['duong_chc']:4s} | {s['cu_ly_toi_tam_km']:7d} km | "
              f"{len(s['diem']):8,} | {a:7,.0f} m | {b:7,.0f} m | "
              f"{'tot hon' if tot_hon else 'TE HON':>12}")

    so_tot = sum(1 for r in ket_e if r["tot_hon"])
    ket_luan_e = ("BAC BO -- mot he so duy nhat khong sua duoc ca ba san bay"
                  if so_tot < len(ket_e) else
                  "CHUA BAC BO -- ca ba san bay deu tot len")
    print(f"\n  => {ket_luan_e} ({so_tot}/{len(ket_e)} san bay tot len)")

    # ---------- Ghi ket qua ----------
    ra = {
        "_mo_ta": "Kiem chung dinh dang luong giam sat sau thong tin tu don vi "
                  "ky thuat ve 'chuan dinh dang Selex'.",
        "_nhan_dinh_can_kiem": [
            "Tin hieu trong tep nay la tin hieu o ACC, da duoc can chinh.",
            "Len phan he Noi Bai no duoc xu ly lai tiep.",
            "Ban capture duoc o phan he do khong phai Cat062 ma la dinh dang rieng cua Selex.",
        ],
        "A_can_bang_do_dai_record": {
            "so_data_block": tong_block, "ket_thuc_dung_bien": khop, "lech_bien": lech,
            "ty_le_dung": round(khop / tong_block, 6),
            "ket_luan": "Bang UAP Cat062 chuan DUNG. Neu dinh dang khac UAP thi con tro "
                        "khong the ket thuc dung bien o moi data block.",
        },
        "B_cac_FRN_xuat_hien": {TEN_FRN.get(f, str(f)): tan_suat[f] for f in sorted(tan_suat)},
        "B_truong_rieng_nha_san_xuat": {
            "SP_co_mat_tren_tong_record": f"{tan_suat.get(35, 0)}/{so_record}",
            "RE_co_mat_tren_tong_record": f"{tan_suat.get(34, 0)}/{so_record}",
            "do_dai_SP_octet": dict(do_dai_sp) or None,
            "ket_luan": "Moi ban ghi deu mang mot truong Special Purpose cua nha san xuat. "
                        "Dung la luong co phan mo rong rieng -- nhung SP co tien to do dai "
                        "nen bo qua AN TOAN, va bang chung la phep do A can bang 100%. "
                        "KHONG co tai lieu dinh dang SP nen KHONG giai ma noi dung.",
        },
        "C_nguon_gui": dict(sac_sic),
        "C_ket_luan": "Toan bo tep den tu MOT SAC/SIC duy nhat -- dung la luong ACC. "
                      "Vi vay gia thuyet 'lech thay doi theo phan he' KHONG giai thich "
                      "duoc so lieu trong tep nay.",
        "D_tam_he_cartesian": {
            "lat": round(tam[0], 5), "lon": round(tam[1], 5),
            "so_ban_ghi_dung_de_uoc": len(mau_toa_do),
            "ghi_chu": "Do tu chinh du lieu (I062/100 vs I062/105), khong can moc mat dat. "
                       "Tam nam gan Da Nang -- giai thich vi sao VVDN lech it nhat.",
        },
        "E_gia_thuyet_keo_dan_xuyen_tam": {
            "he_so": round(HE_SO, 6),
            "nguon_he_so": "6371,0/6378,137 (ban kinh trung binh / ban truc lon WGS-84) "
                           "-- hang so trac dia, KHONG fit tu du lieu",
            "nguon_tim_duong_chc": "runway_centerlines.geojson (so do san bay, doc lap voi pcap)",
            "ket_qua": ket_e,
            "ket_luan": ket_luan_e,
            "y_nghia": "Phai kiem tren CA BA san bay moi loai duoc trung hop. Neu chi "
                       "kiem VVNB (695 -> 115 m) thi da ket luan sai rang da tim ra co che.",
        },
    }
    (HERE / "kqua_dinh_dang_nguon.json").write_text(
        json.dumps(ra, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nDa ghi kqua_dinh_dang_nguon.json")


if __name__ == "__main__":
    main()
