"""Danh gia ATWI cho Tan Son Nhat va Long Thanh tu kich ban 48 chuyen.

Doc track THAT do duoc tu mo phong headless (khong phai lich du kien), roi
tinh chi so tai cong viec KSVKL theo tung VI TRI TRUC lay tu MANOP.

CONG THUC -- dac ta goc v2.1 (da khoa bang tests/test_atwi_dac_ta_v21.py):

    Localized = Base x (1 + 0,18 x Weather_Level
                          + 0,22 x Military_Level
                          + 0,14 x Airport_Surface_Level
                          + 0,30 x Degraded_Level)
    ATWI%     = Localized / (so_KSVKL x 3600)

Hai kich ban nay deu la dieu kien BINH THUONG (khong thoi tiet xau, khong hoat
dong quan su, khong suy giam he thong) nen ca bon muc do = 0 va he so dia
phuong hoa = 1,00. Vi vay ket qua KHONG phu thuoc vao loi "tinh nhi phan thay
vi theo muc do" con ton tai trong WebATM/server/atwi_analyzer.py -- loi do chi
sai lech khi co yeu to boi canh.

PHAN BIET DU LIEU THAT / SUY RA (ghi vao truong "can_cu" cua moi tac vu):
  THAT  -- do truc tiep tu track: so tau hien dien, vao/ra vung trach nhiem,
           phan cach that giua cac cap tau, so lan cat/ha canh.
  PROXY -- suy tu bien doi that cua tau bay giua dau va cuoi cua so (doi huong
           > 15 do, doi muc bay > 500 ft, doi toc do > 15 kt). KHONG phai
           huan lenh da duoc KSVKL xac nhan.
  KHONG -- khong co trong kich ban, luon bang 0, khong bia.

Chay:
    python "FTS Server/scenario/_atwi_tsn_lt_48chuyen.py" \
        --track-vvts <track_vvts.json> --track-vvlt <track_vvlt.json> \
        --ra <thu_muc_ket_qua>
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

GOC = Path(__file__).resolve().parents[2]
DATA = GOC / "FTS Server" / "data"

CUA_SO_S = 300.0          # cua so 5 phut
NM_M = 1852.0

# --- Vung trach nhiem ------------------------------------------------------
# CTR Tan Son Nhat -- MANOP APP/TWR TSN PB 05, Chuong 4: duong khep kin noi
# TS01..TS04; gioi han cao tu mat dat/nuoc den va bao gom 2500 FT.
CTR_VVTS = [
    (10 + 44/60 + 1/3600,  106 + 32/60 + 58/3600),   # TS01
    (10 + 49/60 + 45/3600, 106 + 48/60 +  9/3600),   # TS02
    (10 + 54/60 + 26/3600, 106 + 46/60 + 20/3600),   # TS03
    (10 + 48/60 + 42/3600, 106 + 31/60 +  9/3600),   # TS04
]
# CTR Long Thanh -- TLKT.QLBMN-LT muc 4.1: da giac khep kin LT04-LT01-LT02-AS26;
# gioi han cao tu mat dat/nuoc den va bao gom 2500 FT.
CTR_VVLT = [
    (10 + 44/60 + 23/3600, 106 + 54/60 + 23/3600),   # LT04
    (10 + 40/60 + 19/3600, 106 + 57/60 + 22/3600),   # LT01
    (10 + 49/60 + 45/3600, 107 + 10/60 + 32/3600),   # LT02
    (10 + 53/60 + 49/3600, 107 +  7/60 + 33/3600),   # AS26
]
TRAN_CTR_FT = 2500.0

# Vung TMC Tan Son Nhat -- MANOP: cung tron ban kinh 75 KM (40NM) tam dai TSH
# DVOR/DME, gioi han cao tu 1500 FT den va bao gom FL165.
# XAP XI: toa do dai TSH DVOR/DME KHONG co trong navdata cua du an, nen dung
# diem tham chieu san bay VVTS (airports.dat: 10.819 / 106.652) lam tam. Dai
# DVOR dat trong pham vi san bay nen sai so tam < 1 NM tren ban kinh 40 NM --
# khong lam doi ket qua DEM so tau trong vung, nhung van la xap xi.
TAM_TMC = (10.819, 106.652)
BK_TMC_NM = 40.0
TMC_DAY_FT, TMC_TRAN_FT = 1500.0, 16500.0

# --- Nguong phat hien (ICAO Doc 4444, vung tiep can/tai san) ---------------
PC_NGANG_NM = 3.0         # phan cach ra da toi thieu khu vuc tiep can
PC_DOC_FT = 1000.0
STCA_NGANG_NM = 1.5       # canh bao xung dot ngan han: duoi nua nguong
STCA_DOC_FT = 500.0

# --- Nguong PROXY cho tac vu huan lenh -------------------------------------
PROXY_HDG_DEG = 15.0
PROXY_ALT_FT = 500.0
PROXY_SPD_KT = 15.0

# Tac vu SUY RA tu hanh vi bay (proxy), KHONG phai huan lenh KSVKL xac nhan
TAC_VU_PROXY = {"VECTOR_OR_DIRECT", "ALTITUDE_CHANGE", "SPEED_CONTROL"}

# --- He so dac ta v2.1 -----------------------------------------------------
HE_SO = {"weather": 0.18, "military": 0.22, "surface": 0.14, "degraded": 0.30}
GIAY_MOI_KSVKL_GIO = 3600.0


def trong_da_giac(lat: float, lon: float, dg: list[tuple[float, float]]) -> bool:
    """Ray casting -- da giac nho (< 20 NM) nen coi toa do nhu mat phang."""
    n, trong = len(dg), False
    j = n - 1
    for i in range(n):
        yi, xi = dg[i]
        yj, xj = dg[j]
        if (xi > lon) != (xj > lon):
            if lat < (yj - yi) * (lon - xi) / (xj - xi) + yi:
                trong = not trong
        j = i
    return trong


def kc_nm(a: tuple[float, float], b: tuple[float, float]) -> float:
    dy = (b[0] - a[0]) * 60.0
    dx = (b[1] - a[1]) * 60.0 * math.cos(math.radians((a[0] + b[0]) / 2))
    return math.hypot(dx, dy)


def lech_huong(h1: float, h2: float) -> float:
    d = abs(h1 - h2) % 360.0
    return min(d, 360.0 - d)


class Vung:
    """Mot vung trach nhiem: da giac/vong tron + dai do cao."""

    def __init__(self, ten, day_ft, tran_ft, da_giac=None, tam=None, bk_nm=None):
        self.ten, self.day, self.tran = ten, day_ft, tran_ft
        self.da_giac, self.tam, self.bk = da_giac, tam, bk_nm

    def chua(self, lat, lon, alt_ft) -> bool:
        if not (self.day <= alt_ft <= self.tran):
            return False
        if self.da_giac is not None:
            return trong_da_giac(lat, lon, self.da_giac)
        return kc_nm(self.tam, (lat, lon)) <= self.bk


def doc_track(p: Path) -> dict[str, list[tuple]]:
    """{acid: [(t, lat, lon, alt_ft, cas_kt, hdg_deg), ...]}"""
    thô = json.loads(p.read_text(encoding="utf-8"))
    return {k: [tuple(x) for x in v] for k, v in thô.items()}


def dem_tac_vu(mau: dict, vung: Vung, t0: float, t1: float) -> dict:
    """Dem so lan phat sinh tung tac vu trong mot cua so thoi gian."""
    # Loc mau nam trong cua so VA trong vung
    trong_vung: dict[str, list[tuple]] = {}
    for acid, diem in mau.items():
        ds = [d for d in diem if t0 <= d[0] < t1 and vung.chua(d[1], d[2], d[3])]
        if ds:
            trong_vung[acid] = ds

    n_tau = len(trong_vung)

    # --- THAT: vao vung trong cua so nay (truoc do chua tung o trong vung) ---
    vao_vung = 0
    for acid in trong_vung:
        truoc = [d for d in mau[acid]
                 if d[0] < t0 and vung.chua(d[1], d[2], d[3])]
        if not truoc:
            vao_vung += 1

    # --- THAT: cat/ha canh -- cat qua nguong 50 ft AGL trong cua so ----------
    cat_ha = 0
    for diem in mau.values():
        ds = [d for d in diem if t0 <= d[0] < t1]
        for a, b in zip(ds, ds[1:], strict=False):
            if (a[3] < 50.0) != (b[3] < 50.0):
                cat_ha += 1

    # --- THAT: phan cach that giua cac cap tau cung o trong vung -------------
    # Gom mau theo moc thoi gian de so sanh dong thoi
    theo_t: dict[float, list[tuple]] = {}
    for acid, ds in trong_vung.items():
        for d in ds:
            theo_t.setdefault(d[0], []).append((acid, d))
    cap_gan, cap_stca = set(), set()
    for ds in theo_t.values():
        for i in range(len(ds)):
            for j in range(i + 1, len(ds)):
                (a1, d1), (a2, d2) = ds[i], ds[j]
                # BAY DO LUONG 1 -- phan cach tai san KHONG do bang chuan ra da.
                # Neu MOT trong hai tau o duoi 50 ft AGL thi no dang tren hoac
                # sat duong CHC; luc do phan cach do quy tac duong CHC bao dam
                # (mot tau mot luc), khong phai 3 NM ra da. Tinh vao day se dem
                # moi lan cat/ha canh thanh mot "xung dot".
                if d1[3] < 50.0 or d2[3] < 50.0:
                    continue
                # BAY DO LUONG 2 -- tau NOI DUOI nhau tren cung tuyen tiep can
                # cach nhau 3 NM la GIAN CACH TOI THIEU BINH THUONG, khong phai
                # xung dot. Chi coi la xung dot khi hai huong bay CAT nhau
                # (lech > 30 do). Khong loc buoc nay thi mot luong tiep can xep
                # hang dung chuan se bi dem thanh hang chuc xung dot.
                if lech_huong(d1[5], d2[5]) <= 30.0:
                    continue
                ngang = kc_nm((d1[1], d1[2]), (d2[1], d2[2]))
                doc = abs(d1[3] - d2[3])
                cap = tuple(sorted((a1, a2)))
                if ngang < PC_NGANG_NM and doc < PC_DOC_FT:
                    cap_gan.add(cap)
                if ngang < STCA_NGANG_NM and doc < STCA_DOC_FT:
                    cap_stca.add(cap)

    # --- PROXY: bien doi that giua dau va cuoi cua so -----------------------
    px_hdg = px_alt = px_spd = 0
    for ds in trong_vung.values():
        d_dau, d_cuoi = ds[0], ds[-1]
        if lech_huong(d_dau[5], d_cuoi[5]) > PROXY_HDG_DEG:
            px_hdg += 1
        if abs(d_cuoi[3] - d_dau[3]) > PROXY_ALT_FT:
            px_alt += 1
        if abs(d_cuoi[4] - d_dau[4]) > PROXY_SPD_KT:
            px_spd += 1

    return {
        "SURV_SCAN": n_tau,
        "TRAFFIC_COUNT_MONITOR": n_tau,
        "CONFLICT_CHECK": len(cap_gan),
        "STCA_RESPONSE": len(cap_stca),
        "VECTOR_OR_DIRECT": px_hdg,
        "ALTITUDE_CHANGE": px_alt,
        "SPEED_CONTROL": px_spd,
        "HANDOFF_COORD": vao_vung,
        "CROSS_SECTOR_COORD": vao_vung,
        "RUNWAY_SEQUENCE": cat_ha,
        # Them 27/12/2026 cung luc voi ma RUNWAY_VISUAL_SCAN. LUON 0: chua xac
        # dinh duoc pham vi "tau bay trong tam nhin duong CHC" tu du lieu vet
        # bay, va don gia (baseEffortSec) cung dang la 0,0 -- suy ra so lan o
        # day se la BIA. Khi co ca luat suy ra lan don gia that thi sua o day.
        "RUNWAY_VISUAL_SCAN": 0,
        "WEATHER_DEVIATION": 0,
        "MILITARY_COORD": 0,
        "SYSTEM_DEGRADED": 0,
        "AIRPORT_SURFACE_FEEDBACK": 0,
    }


GHI_CHU_VI_TRI = {
    "pos-vvts-app-arr-ec": (
        "CAN TREN. MANOP tach ARR TSN va TMC TSN thanh HAI phan khu rieng, "
        "nhung ranh gioi ARR TSN la CAU HINH DONG theo huong duong CHC su dung "
        "(nhieu da giac theo tang do cao) va du an chua so hoa duoc. Vi vay ca "
        "hai vi tri deu do tren CUNG vung TMC 40 NM -- con so nay la tai NEU "
        "mot vi tri ganh toan bo vung, KHONG phai tai thuc te sau khi chia hai "
        "phan khu. Tai thuc te moi vi tri se THAP HON."),
    "pos-vvts-app-tmc-ec": None,
    "pos-vvts-app-arr-plc": None,
    "pos-vvts-app-tmc-plc": None,
}
GHI_CHU_VI_TRI = {k: (v if v is not None else GHI_CHU_VI_TRI["pos-vvts-app-arr-ec"])
                  for k, v in GHI_CHU_VI_TRI.items()}

CAN_CU = {
    "SURV_SCAN": "THAT: so tau hien dien trong vung trach nhiem",
    "TRAFFIC_COUNT_MONITOR": "THAT: so tau hien dien trong vung trach nhiem",
    "CONFLICT_CHECK": f"THAT: cap tau CAT HUONG (lech > 30 do), ca hai tren 50 ft AGL, duoi {PC_NGANG_NM} NM / {PC_DOC_FT:.0f} ft (ICAO Doc 4444 khu vuc tiep can). DA LOAI: cap noi duoi cung tuyen (gian cach binh thuong) va cap co tau duoi 50 ft (phan cach do quy tac duong CHC)",
    "STCA_RESPONSE": f"THAT: nhu tren nhung duoi {STCA_NGANG_NM} NM / {STCA_DOC_FT:.0f} ft",
    "VECTOR_OR_DIRECT": f"PROXY: doi huong that > {PROXY_HDG_DEG:.0f} do trong cua so",
    "ALTITUDE_CHANGE": f"PROXY: doi muc bay that > {PROXY_ALT_FT:.0f} ft trong cua so",
    "SPEED_CONTROL": f"PROXY: doi toc do that > {PROXY_SPD_KT:.0f} kt trong cua so",
    "HANDOFF_COORD": "THAT: so lan tau vao vung trach nhiem",
    "CROSS_SECTOR_COORD": "THAT: so lan tau vao vung trach nhiem",
    "RUNWAY_SEQUENCE": "THAT: so lan cat qua nguong 50 ft AGL (cat/ha canh)",
    "RUNWAY_VISUAL_SCAN": (
        "KHONG: chua xac dinh duoc pham vi \"tau bay trong tam nhin duong CHC\" "
        "tu du lieu vet bay, va don gia (baseEffortSec) dang la 0,0 -> luon bang "
        "0. KHONG bia so lan. Ma nay them 27/12/2026 theo xac nhan cua chuyen "
        "gia van hanh (KSVKL dai kiem soat tai san con phai NHIN DUONG CHC); moi "
        "con so cua vi tri dai san vi vay van la CAN DUOI."),
    "WEATHER_DEVIATION": "KHONG: kich ban khong co thoi tiet xau -> muc do 0",
    "MILITARY_COORD": "KHONG: kich ban khong co hoat dong quan su -> muc do 0",
    "SYSTEM_DEGRADED": "KHONG: kich ban khong co suy giam he thong -> muc do 0",
    "AIRPORT_SURFACE_FEEDBACK": "KHONG: kich ban chua mo phong pha lan/gate",
}


def phan_tich(ten_kb, mau, vung_theo_vi_tri, vi_tri, tac_vu, t_max):
    """Tinh ATWI cho tung vi tri qua tung cua so."""
    base = {t["code"]: float(t["baseEffortSec"]) for t in tac_vu}
    # He so dia phuong hoa: ca 4 muc do = 0 trong hai kich ban nay
    he_so = 1.0 + sum(HE_SO[k] * 0 for k in HE_SO)

    so_cua_so = int(math.ceil(t_max / CUA_SO_S))
    ket_qua = {}
    for p in vi_tri:
        vung = vung_theo_vi_tri.get(p["id"])
        if vung is None or not p["taskCodes"]:
            continue
        cua_so = []
        for w in range(so_cua_so):
            t0, t1 = w * CUA_SO_S, min((w + 1) * CUA_SO_S, t_max)
            if t1 <= t0:
                continue
            dem = dem_tac_vu(mau, vung, t0, t1)
            tai = sum(base.get(c, 0.0) * he_so * dem.get(c, 0)
                      for c in p["taskCodes"])
            # Tach tai do tu du lieu THAT va tai suy tu PROXY. Voi kich ban tha
            # tu do theo hieu nang BADA, tau bay tu doi huong/muc bay/toc do
            # theo phuong thuc chu KHONG do KSVKL huan lenh -- nen phan proxy la
            # CAN TREN bi quan, khong phai tai da duoc xac nhan.
            tai_proxy = sum(base.get(c, 0.0) * he_so * dem.get(c, 0)
                            for c in p["taskCodes"] if c in TAC_VU_PROXY)
            suc = (t1 - t0) / 3600.0 * p["atcoCount"] * GIAY_MOI_KSVKL_GIO
            cua_so.append({
                "tu_giay": round(t0, 1), "den_giay": round(t1, 1),
                "so_tau": dem["SURV_SCAN"],
                "tai_giay": round(tai, 2),
                "tai_proxy_giay": round(tai_proxy, 2),
                "tai_that_giay": round(tai - tai_proxy, 2),
                "suc_giay": round(suc, 2),
                "atwi_phan_tram": round(tai / suc * 100, 2) if suc > 0 else 0.0,
                "atwi_chi_tu_du_lieu_that_phan_tram":
                    round((tai - tai_proxy) / suc * 100, 2) if suc > 0 else 0.0,
                "dem_tac_vu": {c: dem[c] for c in p["taskCodes"]},
            })
        if not cua_so:
            continue
        dinh = max(cua_so, key=lambda x: x["atwi_phan_tram"])
        dinh_that = max(cua_so,
                        key=lambda x: x["atwi_chi_tu_du_lieu_that_phan_tram"])
        tb = sum(x["atwi_phan_tram"] for x in cua_so) / len(cua_so)
        ket_qua[p["id"]] = {
            "ten": p["name"],
            "ten_en": p["nameEn"],
            "icao": p["icao"],
            "so_ksvkl": p["atcoCount"],
            "vung": vung.ten,
            "tac_vu": p["taskCodes"],
            "atwi_dinh_phan_tram": dinh["atwi_phan_tram"],
            "cua_so_dinh": [dinh["tu_giay"], dinh["den_giay"]],
            "so_tau_cua_so_dinh": dinh["so_tau"],
            "atwi_trung_binh_phan_tram": round(tb, 2),
            "atwi_dinh_chi_tu_du_lieu_that_phan_tram":
                dinh_that["atwi_chi_tu_du_lieu_that_phan_tram"],
            "ghi_chu": GHI_CHU_VI_TRI.get(p["id"], ""),
            "cua_so": cua_so,
        }
    return {"kich_ban": ten_kb, "he_so_dia_phuong_hoa": he_so,
            "cua_so_giay": CUA_SO_S, "vi_tri": ket_qua}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--track-vvts", required=True)
    ap.add_argument("--track-vvlt", required=True)
    ap.add_argument("--ra", required=True)
    a = ap.parse_args()

    vi_tri = json.loads((DATA / "atwi_positions.json").read_text(encoding="utf-8"))
    tac_vu = json.loads((DATA / "atwi_task_index.json").read_text(encoding="utf-8"))

    # Vung trach nhiem gan cho tung vi tri truc
    v_ctr_ts = Vung("CTR Tan Son Nhat (mat dat - 2500 ft)", 0.0, TRAN_CTR_FT,
                    da_giac=CTR_VVTS)
    v_tmc = Vung("TMC Tan Son Nhat (40 NM, 1500 ft - FL165)",
                 TMC_DAY_FT, TMC_TRAN_FT, tam=TAM_TMC, bk_nm=BK_TMC_NM)
    v_ctr_lt = Vung("CTR Long Thanh (mat dat - 2500 ft)", 0.0, TRAN_CTR_FT,
                    da_giac=CTR_VVLT)

    # Ma vi tri PHAI khop atwi_positions.json, neu khong bao cao se dan ra
    # nhung vi tri khong ton tai. Da doi 27/12/2026 cho khop cau hinh that:
    #   pos-vvts-tmc-*      -> pos-vvts-app-tmc-*   (bat buoc chua '-app', vi
    #   pos-vvts-arr-*      -> pos-vvts-app-arr-*    `la_vi_tri_app()` nhan dien
    #                                                APP bang chuoi '-app')
    #   pos-vvts-gcu1/gcu2-* -> pos-vvts-gcu        (cau hinh chi mo hinh hoa 01
    #                                                vi tri GCU; GCU bi loai khoi
    #                                                mau so nen khong chia nho)
    #   pos-vvts-delivery   -> BO                   (cau hinh khong mo hinh hoa
    #                                                Delivery: mo hinh 15 tac vu
    #                                                chua co ma tuong ung)
    #   pos-vvlt-{ec,plc}   -> pos-vvlt-twr-{ec,plc}
    vung_ts = {
        "pos-vvts-twr-ec": v_ctr_ts, "pos-vvts-twr-plc": v_ctr_ts,
        "pos-vvts-gcu": v_ctr_ts,
        "pos-vvts-app-tmc-ec": v_tmc, "pos-vvts-app-tmc-plc": v_tmc,
        "pos-vvts-app-arr-ec": v_tmc, "pos-vvts-app-arr-plc": v_tmc,
    }
    vung_lt = {
        "pos-vvlt-twr-ec": v_ctr_lt, "pos-vvlt-twr-plc": v_ctr_lt,
    }

    ra = Path(a.ra)
    ra.mkdir(parents=True, exist_ok=True)

    for ten, tr, vung_map, loc in (
        ("VVTS-48F-TS426", a.track_vvts, vung_ts, "VVTS"),
        ("VVLT-48CHUYEN-LT754-23R23L", a.track_vvlt, vung_lt, "VVLT"),
    ):
        mau = doc_track(Path(tr))
        t_max = max(d[0] for ds in mau.values() for d in ds)
        kq = phan_tich(ten, mau, vung_map,
                       [p for p in vi_tri if p["icao"] == loc], tac_vu, t_max)
        kq["so_tau_bay"] = len(mau)
        kq["thoi_luong_giay"] = round(t_max, 1)
        kq["can_cu_tac_vu"] = CAN_CU
        f = ra / f"atwi_{loc.lower()}_48chuyen.json"
        f.write_text(json.dumps(kq, ensure_ascii=False, indent=2) + "\n",
                     encoding="utf-8")
        print(f"\n=== {ten} -- {len(mau)} tau bay, {t_max:.0f} s ===")
        for r in sorted(kq["vi_tri"].values(),
                        key=lambda x: -x["atwi_dinh_phan_tram"]):
            print(f"  {r['atwi_dinh_phan_tram']:6.2f} % dinh | "
                  f"{r['atwi_trung_binh_phan_tram']:6.2f} % tb | "
                  f"{r['so_tau_cua_so_dinh']:2d} tau | {r['ten']}")
        print(f"  -> {f}")


if __name__ == "__main__":
    main()
