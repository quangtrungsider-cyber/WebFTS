"""Danh gia ATWI cho hai co so KIEM SOAT DUONG DAI: ACC Ha Noi va ACC HCM.

Khac han cac san bay: ACC chia vung troi FIR thanh phan khu, moi phan khu mot
cap vi tri dieu hanh (EC) + hiep dong (PLC). Khong co duong CHC, khong co khu
di chuyen mat dat.

NGUON DU LIEU -- vet bay THAT, khong phai mo phong:
  ACC Ha Noi  : acc_han_sectorization/han_tracks_20260605.csv
                823.255 ban ghi ADS-B, 1.639 tau bay, ngay 05/6/2026
                (00:53-23:59 UTC), DA CO san cot `sector` = PK1..PK4.
  ACC HCM     : sector_kpi_hcm_s1_s5/HCM_S1S5_KPI_...track.json
                CHI co 2/7 phan khu (Sector 1 va 5) trong 20 phut
                (07:30-07:50 ngay 05/6/2026) -> KHONG du de danh gia toan ky.
                Da ghi ro trong ket qua thay vi bia so lieu cho 5 phan khu kia.

CONG THUC -- dac ta goc v2.1, khoa boi tests/test_atwi_dac_ta_v21.py:
    Localized = Base x (1 + 0,18*Weather + 0,22*Military + 0,14*Surface
                          + 0,30*Degraded)
    ATWI%     = Localized / (so_KSVKL x 3600)
Vet bay thuc te khong kem nhan boi canh nao, nen ca bon muc = 0 va he so = 1,00.

PHAN BIET THAT / PROXY (ghi vao truong `can_cu` cua ket qua):
  THAT  -- so tau hien dien trong phan khu; so lan tau VAO phan khu; cap tau
           that su vi pham phan cach duong dai.
  PROXY -- doi huong > 15 do, doi muc bay > 500 ft, doi toc do > 15 kt giua dau
           va cuoi cua so. KHONG phai huan lenh KSVKL da xac nhan -- vet bay
           ADS-B khong kem nhat ky huan lenh.
  KHONG -- RUNWAY_SEQUENCE, AIRPORT_SURFACE_FEEDBACK, WEATHER_DEVIATION,
           MILITARY_COORD, SYSTEM_DEGRADED: luon 0, khong ap dung/khong co du
           lieu. Khong bia.

Chay: .venv/Scripts/python.exe -X utf8 "FTS Server/scenario/_atwi_acc.py"
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA = REPO / "FTS Server" / "data"
RA_DIR = HERE / "atwi_acc"

CSV_HAN = HERE / "acc_han_sectorization" / "han_tracks_20260605.csv"
TRACK_HCM = (HERE / "sector_kpi_hcm_s1_s5"
             / "HCM_S1S5_KPI_20260605_0730-0750.track.json")

CUA_SO_S = 3600.0        # 60 phut -- khop bo danh gia 21 san bay
GIAY_MOI_KSVKL_GIO = 3600.0

# Phan cach toi thieu DUONG DAI (ICAO Doc 4444): 5 NM ngang / 1000 ft doc RVSM.
# Khac khu vuc tiep can (3 NM) da dung trong _atwi_tsn_lt_48chuyen.py.
PC_NGANG_NM = 5.0
PC_DOC_FT = 1000.0
STCA_NGANG_NM = 2.5
STCA_DOC_FT = 500.0

PROXY_HDG_DEG = 15.0
PROXY_ALT_FT = 500.0
PROXY_SPD_KT = 15.0
TAC_VU_PROXY = {"VECTOR_OR_DIRECT", "ALTITUDE_CHANGE", "SPEED_CONTROL"}

# Nang luc dieu hanh cong bo trong MANOP (tau bay/gio) -- de doi chieu
NANG_LUC = {
    "VVHN": {"1": 60, "2": 52, "3": 52, "4": 60},
    "VVHM": {"1": 60, "2": 72, "3": 72, "4": 72, "5": 72, "6": 60, "7": 52},
}

CAN_CU = {
    "SURV_SCAN": "THAT: so tau bay hien dien trong phan khu (vet bay ADS-B)",
    "TRAFFIC_COUNT_MONITOR": "THAT: so tau bay hien dien trong phan khu",
    "CONFLICT_CHECK":
        f"THAT: cap tau CAT HUONG (lech > 30 do) duoi {PC_NGANG_NM} NM / "
        f"{PC_DOC_FT:.0f} ft -- phan cach duong dai ICAO Doc 4444. DA LOAI cap "
        f"noi duoi cung tuyen (gian cach binh thuong, khong phai xung dot).",
    "STCA_RESPONSE":
        f"THAT: nhu tren nhung duoi {STCA_NGANG_NM} NM / {STCA_DOC_FT:.0f} ft",
    "VECTOR_OR_DIRECT": f"PROXY: doi huong that > {PROXY_HDG_DEG:.0f} do",
    "ALTITUDE_CHANGE": f"PROXY: doi muc bay that > {PROXY_ALT_FT:.0f} ft",
    "SPEED_CONTROL": f"PROXY: doi toc do that > {PROXY_SPD_KT:.0f} kt",
    "HANDOFF_COORD": "THAT: so lan tau bay VAO phan khu trong cua so",
    "CROSS_SECTOR_COORD": "THAT: so lan tau bay VAO phan khu trong cua so",
    "RUNWAY_SEQUENCE":
        "KHONG AP DUNG: co so kiem soat duong dai khong co duong CHC",
    "AIRPORT_SURFACE_FEEDBACK":
        "KHONG AP DUNG: co so kiem soat duong dai khong co khu di chuyen mat dat",
    "WEATHER_DEVIATION": "KHONG: vet bay ADS-B khong kem nhan boi canh -> muc 0",
    "MILITARY_COORD": "KHONG: vet bay ADS-B khong kem nhan boi canh -> muc 0",
    "SYSTEM_DEGRADED": "KHONG: vet bay ADS-B khong kem nhan boi canh -> muc 0",
}


def kc_nm(a, b) -> float:
    dy = (b[0] - a[0]) * 60.0
    dx = (b[1] - a[1]) * 60.0 * math.cos(math.radians((a[0] + b[0]) / 2))
    return math.hypot(dx, dy)


def lech_huong(h1: float, h2: float) -> float:
    d = abs(h1 - h2) % 360.0
    return min(d, 360.0 - d)


def doc_csv_han() -> tuple[dict, float, float]:
    """{phan_khu: {callsign: [(t, lat, lon, alt_ft, gs_kt, hdg), ...]}}"""
    theo_pk: dict[str, dict[str, list]] = defaultdict(lambda: defaultdict(list))
    t_min = t_max = None
    import datetime as _dt
    with open(CSV_HAN, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            pk = (r.get("sector") or "").strip()
            if not pk.startswith("PK"):
                continue
            ts = _dt.datetime.fromisoformat(
                r["received_at_utc"].replace("Z", "+00:00"))
            t = ts.hour * 3600 + ts.minute * 60 + ts.second + ts.microsecond / 1e6
            if t_min is None or t < t_min:
                t_min = t
            if t_max is None or t > t_max:
                t_max = t
            try:
                theo_pk[pk[2:]][r["callsign"]].append((
                    t, float(r["lat"]), float(r["lon"]),
                    float(r["alt_ft"] or 0), float(r["gs_kt"] or 0),
                    float(r["heading_deg"] or 0)))
            except ValueError:
                continue
    for mau in theo_pk.values():
        for ds in mau.values():
            ds.sort()
    return theo_pk, (t_min or 0.0), (t_max or 0.0)


def dem_tac_vu(mau_pk: dict, t0: float, t1: float, lan_dau: dict) -> dict:
    """Dem tac vu cho MOT phan khu trong MOT cua so."""
    trong_cs: dict[str, list] = {}
    for cs, diem in mau_pk.items():
        ds = [d for d in diem if t0 <= d[0] < t1]
        if ds:
            trong_cs[cs] = ds
    n_tau = len(trong_cs)

    # THAT: vao phan khu trong cua so nay (truoc do chua tung xuat hien)
    vao = sum(1 for cs in trong_cs if lan_dau.get(cs, 1e18) >= t0)

    # THAT: phan cach that giua cac cap tau cung o trong phan khu
    theo_t: dict[int, list] = defaultdict(list)
    for cs, ds in trong_cs.items():
        for d in ds:
            theo_t[int(d[0] // 10)].append((cs, d))   # gom theo buoc 10 s
    cap_gan, cap_stca = set(), set()
    for ds in theo_t.values():
        for i in range(len(ds)):
            for j in range(i + 1, len(ds)):
                (a1, d1), (a2, d2) = ds[i], ds[j]
                # Tau noi duoi cung tuyen cach nhau 5 NM la gian cach toi thieu
                # BINH THUONG, khong phai xung dot. Chi tinh khi huong CAT nhau.
                if lech_huong(d1[5], d2[5]) <= 30.0:
                    continue
                ngang = kc_nm((d1[1], d1[2]), (d2[1], d2[2]))
                doc = abs(d1[3] - d2[3])
                cap = tuple(sorted((a1, a2)))
                if ngang < PC_NGANG_NM and doc < PC_DOC_FT:
                    cap_gan.add(cap)
                if ngang < STCA_NGANG_NM and doc < STCA_DOC_FT:
                    cap_stca.add(cap)

    # PROXY: bien doi that giua dau va cuoi cua so
    px_h = px_a = px_s = 0
    for ds in trong_cs.values():
        d0, dn = ds[0], ds[-1]
        if lech_huong(d0[5], dn[5]) > PROXY_HDG_DEG:
            px_h += 1
        if abs(dn[3] - d0[3]) > PROXY_ALT_FT:
            px_a += 1
        if abs(dn[4] - d0[4]) > PROXY_SPD_KT:
            px_s += 1

    return {
        "SURV_SCAN": n_tau, "TRAFFIC_COUNT_MONITOR": n_tau,
        "CONFLICT_CHECK": len(cap_gan), "STCA_RESPONSE": len(cap_stca),
        "VECTOR_OR_DIRECT": px_h, "ALTITUDE_CHANGE": px_a, "SPEED_CONTROL": px_s,
        "HANDOFF_COORD": vao, "CROSS_SECTOR_COORD": vao,
        "RUNWAY_SEQUENCE": 0, "WEATHER_DEVIATION": 0, "MILITARY_COORD": 0,
        "SYSTEM_DEGRADED": 0, "AIRPORT_SURFACE_FEEDBACK": 0,
    }


def phan_tich(ma: str, theo_pk: dict, t_min: float, t_max: float,
              vi_tri: list, base: dict) -> dict:
    he_so = 1.0            # ca bon muc boi canh = 0
    lan_dau = {}
    for mau in theo_pk.values():
        for cs, ds in mau.items():
            if ds and (cs not in lan_dau or ds[0][0] < lan_dau[cs]):
                lan_dau[cs] = ds[0][0]

    w0 = int(t_min // CUA_SO_S)
    w1 = int(t_max // CUA_SO_S) + 1
    ket_qua = {}
    for p in vi_tri:
        if not p["taskCodes"]:
            continue
        # id dang pos-vvhn-pk3-ec -> lay "3"
        phan = [x for x in p["id"].split("-") if x.startswith("pk")]
        if not phan:
            continue
        so = phan[0][2:]
        mau_pk = theo_pk.get(so)
        if not mau_pk:
            continue
        cua_so = []
        for w in range(w0, w1):
            t0, t1 = w * CUA_SO_S, (w + 1) * CUA_SO_S
            dem = dem_tac_vu(mau_pk, t0, t1, lan_dau)
            if dem["SURV_SCAN"] == 0:
                continue
            tai = sum(base.get(c, 0.0) * he_so * dem.get(c, 0)
                      for c in p["taskCodes"])
            tai_px = sum(base.get(c, 0.0) * he_so * dem.get(c, 0)
                         for c in p["taskCodes"] if c in TAC_VU_PROXY)
            suc = CUA_SO_S / 3600.0 * p["atcoCount"] * GIAY_MOI_KSVKL_GIO
            cua_so.append({
                "gio_utc": f"{w:02d}:00",
                "so_tau": dem["SURV_SCAN"],
                "tai_giay": round(tai, 2),
                "tai_proxy_giay": round(tai_px, 2),
                "tai_that_giay": round(tai - tai_px, 2),
                "suc_giay": round(suc, 2),
                "atwi_phan_tram": round(tai / suc * 100, 2),
                "atwi_chi_tu_du_lieu_that_phan_tram":
                    round((tai - tai_px) / suc * 100, 2),
                "dem_tac_vu": {c: dem[c] for c in p["taskCodes"]},
            })
        if not cua_so:
            continue
        dinh = max(cua_so, key=lambda x: x["atwi_phan_tram"])
        dinh_that = max(cua_so,
                        key=lambda x: x["atwi_chi_tu_du_lieu_that_phan_tram"])
        nl = NANG_LUC.get(ma, {}).get(so)
        dinh_tau = max(x["so_tau"] for x in cua_so)
        ket_qua[p["id"]] = {
            "ten": p["name"], "icao": ma, "phan_khu": so,
            "so_ksvkl": p["atcoCount"],
            "atwi_dinh_phan_tram": dinh["atwi_phan_tram"],
            "atwi_dinh_chi_tu_du_lieu_that_phan_tram":
                dinh_that["atwi_chi_tu_du_lieu_that_phan_tram"],
            "atwi_trung_binh_phan_tram":
                round(sum(x["atwi_phan_tram"] for x in cua_so) / len(cua_so), 2),
            "gio_dinh_utc": dinh["gio_utc"],
            "so_tau_cua_so_dinh": dinh["so_tau"],
            "dinh_so_tau_trong_ngay": dinh_tau,
            "nang_luc_cong_bo_tau_gio": nl,
            "ty_le_dinh_tren_nang_luc_phan_tram":
                round(dinh_tau / nl * 100, 1) if nl else None,
            "cua_so": cua_so,
        }
    return {"icao": ma, "cua_so_giay": CUA_SO_S,
            "he_so_dia_phuong_hoa": he_so, "vi_tri": ket_qua}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ra", default=str(RA_DIR))
    ns = ap.parse_args()
    ra = Path(ns.ra)
    ra.mkdir(parents=True, exist_ok=True)

    vi_tri = json.loads((DATA / "atwi_positions.json").read_text(encoding="utf-8"))
    tac_vu = json.loads((DATA / "atwi_task_index.json").read_text(encoding="utf-8"))
    base = {t["code"]: float(t["baseEffortSec"]) for t in tac_vu}

    # ---------------- ACC Ha Noi: vet bay ADS-B that ca ngay --------------
    print(f"Doc {CSV_HAN.name} ...")
    theo_pk, t_min, t_max = doc_csv_han()
    print(f"  {sum(len(v) for v in theo_pk.values())} luot tau/phan khu, "
          f"t = {t_min/3600:.2f}h .. {t_max/3600:.2f}h UTC")
    kq = phan_tich("VVHN", theo_pk, t_min, t_max,
                   [p for p in vi_tri if p["icao"] == "VVHN"], base)
    kq["nguon"] = (f"Vet bay ADS-B THAT ngay 05/6/2026, tep {CSV_HAN.name}: "
                   f"823.255 ban ghi, 1.639 tau bay, da co san cot sector "
                   f"PK1-PK4. Khong phai mo phong.")
    kq["can_cu_tac_vu"] = CAN_CU
    kq["so_tau_bay"] = len({cs for v in theo_pk.values() for cs in v})
    f = ra / "atwi_vvhn_acc_hanoi.json"
    f.write_text(json.dumps(kq, ensure_ascii=False, indent=1) + "\n",
                 encoding="utf-8")
    print("\n=== ACC HA NOI (vet bay that 05/6/2026) ===")
    for r in sorted(kq["vi_tri"].values(),
                    key=lambda x: -x["atwi_dinh_phan_tram"]):
        tl = r["ty_le_dinh_tren_nang_luc_phan_tram"]
        print(f"  {r['atwi_dinh_phan_tram']:6.2f} % dinh | "
              f"{r['atwi_dinh_chi_tu_du_lieu_that_phan_tram']:6.2f} % that | "
              f"{r['atwi_trung_binh_phan_tram']:6.2f} % tb | "
              f"dinh {r['dinh_so_tau_trong_ngay']:2d} tau @ {r['gio_dinh_utc']} "
              f"({tl:.0f} % nang luc) | {r['ten']}")
    print(f"  -> {f}")

    # ---------------- ACC Ho Chi Minh: du lieu KHONG DU -------------------
    thieu = {
        "icao": "VVHM",
        "danh_gia_duoc": False,
        "ly_do": (
            "KHONG DU DU LIEU. Co so kiem soat duong dai Ho Chi Minh co 07 phan "
            "khu, nhung du lieu vet bay duy nhat co trong du an "
            f"({TRACK_HCM.name}) chi phu 02/07 phan khu (Sector 1 va Sector 5) "
            "va chi trong 20 phut (07:30-07:50 UTC ngay 05/6/2026). Khong the "
            "suy ra tai toan ky cho 7 phan khu tu do. Cac kich ban MANG-<ICAO>-"
            "21122026 cung khong dung duoc: moi kich ban chi mo phong vung quanh "
            "mot san bay, khong co vet bay xuyen FIR nen khong do duoc tai "
            "duong dai."),
        "can_de_danh_gia_duoc": (
            "Vet bay ADS-B toan FIR Ho Chi Minh trong it nhat 24 gio, co gan "
            "phan khu 1-7 -- tuong duong tep han_tracks_20260605.csv da co cho "
            "ACC Ha Noi."),
        "da_co_mot_phan": {
            "nguon": str(TRACK_HCM.relative_to(REPO)),
            "phan_khu_co_du_lieu": ["1", "5"],
            "khoang_thoi_gian": "07:30-07:50 UTC ngay 05/6/2026 (20 phut)",
            "ket_qua_da_co_trong_du_an":
                "sector_kpi_hcm_s1_s5/sector_atwi_result.json va "
                "sector_kpi_hcm_pk1_pk5_split/sector_atwi_result_new.json",
        },
        "nang_luc_cong_bo_tau_gio": NANG_LUC["VVHM"],
        "so_vi_tri_trong_du_lieu": len([p for p in vi_tri
                                        if p["icao"] == "VVHM"]),
    }
    f2 = ra / "atwi_vvhm_acc_hcm.json"
    f2.write_text(json.dumps(thieu, ensure_ascii=False, indent=1) + "\n",
                  encoding="utf-8")
    print("\n=== ACC HO CHI MINH ===")
    print("  KHONG danh gia duoc: du lieu chi phu 2/7 phan khu trong 20 phut.")
    print(f"  -> {f2}")


if __name__ == "__main__":
    main()
