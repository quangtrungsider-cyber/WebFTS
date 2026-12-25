"""Phan tich ADS-B mot ngay cua FIR Ha Noi — 4 muc KHONG can ke hoach bay.

NGUON: ADSB FPL/r72_tracks_20260605/r72_tracks_20260605.csv
  4.134.175 ban ghi · 6.326 chuyen · 99,94 % la FIR VVHN · du 24 gio.

BON MUC (chon vi deu suy duoc tu MOT MINH quy dao, khong can FPL):
  1. Diem doi huong / doi muc bay thuong gap — noi hay xay ra can thiep.
  2. Hinh thai ha do cao thuc te vao tung san bay.
  3. Gian cach thuc dat duoc tren chang tiep can chot.
  4. Mat do theo gio va theo khu vuc — dau vao cho ATWI.

NHUNG GI BON MUC NAY KHONG NOI DUOC — ghi ro de khong ai doc nham:
Du lieu cho biet tau bay DA LAM GI, khong cho biet kiem soat vien DA BAO GI.
Mot cu re 30 do chi la "vector cua kiem soat vien" neu no LECH KHOI duong bay
du dinh; neu do la khuc cua co san trong phuong thuc thi khong phai hanh dong
dieu hanh nao ca. Muon phan biet thi PHAI co ke hoach bay (FPL) ngay 05/06 —
da yeu cau nguoi dung bo sung.

Chay: .venv/Scripts/python.exe "FTS Server/tools/phan_tich_adsb_vvhn.py"
"""
from __future__ import annotations

import collections
import csv
import json
import math
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                    "..", ".."))
CSV_PATH = (r"D:\OneDrive - Tong cong ty Quan ly bay Viet Nam - Cong ty TNHH"
            r"\Coding\Code gốc\Dự án FTS\ADSB FPL\r72_tracks_20260605"
            r"\r72_tracks_20260605.csv")
RA = os.path.join(REPO, "FTS Server", "data", "phan_tich_adsb_20260605.json")

# San bay trong/ganh FIR Ha Noi — toa do tu vatm_aerodromes.geojson.
SAN_BAY = {
    "VVNB": (21.221194, 105.807178), "VVVH": (18.736111, 105.670833),
    "VVTX": (19.901667, 105.467778), "VVDH": (17.515000, 106.590556),
    "VVPB": (16.401389, 107.702778), "VVDN": (16.043889, 108.199444),
    "VVCI": (20.819444, 106.724722), "VVVD": (21.117778, 107.414167),
    "VVDB": (21.385527, 103.004835), "VVCA": (15.405833, 108.706111),
}
NGUONG_RE_DO = 15.0          # doi huong >= 15 do giua hai mau = cu RE
NGUONG_DOI_FL = 10.0         # doi >= 1.000 ft = doi MUC BAY
BAN_KINH_SAN_NM = 40.0       # pham vi coi la "vao vung san bay"
O_LUOI_DO = 0.5              # kich thuoc o luoi mat do (do)

# LOC BO DU LIEU KHONG PHAI TAU BAY (24/12, nguoi dung xac nhan).
# Lan chay dau cho ket qua SAI hoan toan o Muc 1: hai o dung dau bang "diem re
# thuong gap" (10,0N/107,0E va 9,5N/107,0E) co 12.861 va 12.460 cu re. Truy ra
# thi bon "chuyen" QLBMN1 (18.913 ban ghi), QLBMN2 (18.847), TEST2, TEST1
# chiem 41.585/59.596 ban ghi trong o do, muc bay trung vi -10 — tuc DUNG YEN
# DUOI MUC NUOC BIEN. Day la thiet bi thu nghiem / tram mat dat cua Quan ly
# bay mien Nam; chung dung yen nen huong dao dong lien tuc, de ra hang chuc
# nghin "cu re" gia.
TIEN_TO_BO = ("QLBMN", "TEST")
FL_TOI_THIEU = 0            # bo ban ghi muc bay am


def bo_qua(callsign: str, fl: int) -> bool:
    return callsign.upper().startswith(TIEN_TO_BO) or fl < FL_TOI_THIEU


def nm(a, b):
    dy = (b[0] - a[0]) * 60.0
    dx = (b[1] - a[1]) * 60.0 * math.cos(math.radians(a[0]))
    return math.hypot(dx, dy)


def lech_huong(a, b):
    return abs((b - a + 180.0) % 360.0 - 180.0)


def main():
    print("Doc CSV (710 MB, 4,13 trieu ban ghi) — mat vai phut...")
    vet: dict[str, list] = collections.defaultdict(list)
    mat_do_gio = collections.Counter()
    mat_do_o = collections.Counter()
    n = 0
    with open(CSV_PATH, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            n += 1
            try:
                la, lo = float(r["lat"]), float(r["lon"])
                fl = int(r["flight_level"])
                gs = float(r["ground_speed_kt"] or 0)
                hd = float(r["heading_deg"] or 0)
            except (ValueError, TypeError):
                continue
            if bo_qua(r["callsign"], fl):
                continue
            t = r["received_at_utc"]
            gio = t[11:13]
            if gio.isdigit():
                mat_do_gio[int(gio)] += 1
            mat_do_o[(round(la / O_LUOI_DO) * O_LUOI_DO,
                      round(lo / O_LUOI_DO) * O_LUOI_DO)] += 1
            vet[r["flight_id"]].append((t, la, lo, fl, gs, hd))
    print(f"Doc xong {n:,} ban ghi, {len(vet):,} chuyen bay\n")

    # ---- MUC 1: diem doi huong / doi muc bay thuong gap ----
    o_re = collections.Counter()
    o_doi_fl = collections.Counter()
    for v in vet.values():
        v.sort()
        for i in range(1, len(v)):
            a, b = v[i - 1], v[i]
            o = (round(b[1] / O_LUOI_DO) * O_LUOI_DO,
                 round(b[2] / O_LUOI_DO) * O_LUOI_DO)
            if lech_huong(a[5], b[5]) >= NGUONG_RE_DO:
                o_re[o] += 1
            if abs(b[3] - a[3]) >= NGUONG_DOI_FL:
                o_doi_fl[o] += 1

    # ---- MUC 2: hinh thai ha do cao vao tung san bay ----
    ho_so_ha = {}
    for icao, thr in SAN_BAY.items():
        mau = collections.defaultdict(list)   # cu ly (NM) -> [FL]
        for v in vet.values():
            # Chi lay chuyen co DIEM GAN NHAT < 5 NM (tuc that su ha o day)
            gan = min((nm((x[1], x[2]), thr), i) for i, x in enumerate(v))
            if gan[0] > 5.0:
                continue
            for x in v[:gan[1] + 1]:
                d = nm((x[1], x[2]), thr)
                if d <= BAN_KINH_SAN_NM and x[3] >= 0:
                    mau[round(d / 5.0) * 5].append(x[3])
        if not mau:
            continue
        ho_so_ha[icao] = {
            "so_chuyen_ha": sum(1 for v in vet.values()
                                if min(nm((x[1], x[2]), thr) for x in v) <= 5.0),
            "ho_so": {str(k): {
                "so_mau": len(vs),
                "FL_trung_vi": sorted(vs)[len(vs) // 2],
                "FL_min": min(vs), "FL_max": max(vs),
            } for k, vs in sorted(mau.items()) if len(vs) >= 20},
        }

    # ---- MUC 3: gian cach thuc tren chang tiep can chot ----
    gian_cach = {}
    for icao, thr in SAN_BAY.items():
        qua = []        # (thoi diem qua cong 10 NM, flight_id)
        for fid, v in vet.items():
            truoc = None
            for x in v:
                d = nm((x[1], x[2]), thr)
                if truoc is not None and truoc > 10.0 >= d and x[3] < 100:
                    qua.append((x[0], fid))
                    break
                truoc = d
        qua.sort()
        if len(qua) < 3:
            continue
        from datetime import datetime
        ts = [datetime.fromisoformat(t.replace("Z", "+00:00")) for t, _ in qua]
        cach = [(ts[i] - ts[i - 1]).total_seconds() for i in range(1, len(ts))]
        cach = [c for c in cach if 0 < c < 3600]
        if not cach:
            continue
        cach.sort()
        gian_cach[icao] = {
            "so_luot_qua_cong_10NM": len(qua),
            "gian_cach_s": {
                "min": round(cach[0], 1),
                "p25": round(cach[len(cach) // 4], 1),
                "trung_vi": round(cach[len(cach) // 2], 1),
                "p75": round(cach[3 * len(cach) // 4], 1),
                "max": round(cach[-1], 1),
            },
            "duoi_120s": sum(1 for c in cach if c < 120),
        }

    ket = {
        "nguon": os.path.basename(CSV_PATH),
        "ngay": "2026-06-05",
        "so_ban_ghi_doc": n,
        "da_loc": {"tien_to": list(TIEN_TO_BO), "FL_toi_thieu": FL_TOI_THIEU,
                   "ly_do": "QLBMN/TEST la thiet bi thu nghiem dung yen duoi "
                            "muc nuoc bien, sinh ra cu re gia"},
        "so_chuyen": len(vet),
        "CANH_BAO": (
            "Du lieu cho biet tau bay DA LAM GI, khong cho biet kiem soat vien "
            "DA BAO GI. Cac diem 're' va 'doi muc bay' duoi day la HANH VI QUAN "
            "SAT DUOC, chua phan biet duoc dau la vector cua kiem soat vien, "
            "dau la khuc cua co san trong phuong thuc. Muon phan biet PHAI co "
            "ke hoach bay (FPL) ngay 05/06/2026."
        ),
        "tham_so": {"nguong_re_do": NGUONG_RE_DO,
                    "nguong_doi_FL": NGUONG_DOI_FL,
                    "ban_kinh_san_NM": BAN_KINH_SAN_NM,
                    "o_luoi_do": O_LUOI_DO},
        "muc1_diem_re_thuong_gap": [
            {"lat": k[0], "lon": k[1], "so_lan": v}
            for k, v in o_re.most_common(25)],
        "muc1_diem_doi_muc_bay": [
            {"lat": k[0], "lon": k[1], "so_lan": v}
            for k, v in o_doi_fl.most_common(25)],
        "muc2_ho_so_ha_do_cao": ho_so_ha,
        "muc3_gian_cach_tiep_can": gian_cach,
        "muc4_mat_do_theo_gio": {str(k): v for k, v in sorted(mat_do_gio.items())},
        "muc4_o_dong_nhat": [
            {"lat": k[0], "lon": k[1], "so_ban_ghi": v}
            for k, v in mat_do_o.most_common(20)],
    }
    json.dump(ket, open(RA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    print("=== MUC 1: 8 o hay xay ra CU RE nhat ===")
    for x in ket["muc1_diem_re_thuong_gap"][:8]:
        print(f"   {x['lat']:7.2f}, {x['lon']:7.2f}   {x['so_lan']:6d} lan")
    print("\n=== MUC 3: gian cach tai cong 10 NM (giay) ===")
    for icao, g in sorted(gian_cach.items()):
        s = g["gian_cach_s"]
        print(f"   {icao}: {g['so_luot_qua_cong_10NM']:4d} luot | "
              f"trung vi {s['trung_vi']:6.0f} | p25 {s['p25']:6.0f} | "
              f"min {s['min']:5.0f} | duoi 120 s: {g['duoi_120s']}")
    print("\n=== MUC 2: so chuyen ha tung san ===")
    for icao, h in sorted(ho_so_ha.items()):
        print(f"   {icao}: {h['so_chuyen_ha']:4d} chuyen, "
              f"{len(h['ho_so'])} vanh dai co du mau")
    print(f"\nDa ghi {RA}")


if __name__ == "__main__":
    main()
