"""Dung ho so luat cho TSNLT-25-23-48X2 -- 48 chuyen TSN + 48 chuyen VVLT SONG SONG.

Dau vao  : vvts_48f_rules.json      (danh sach 48 chuyen TSN -- Bang_SID_STAR.docx)
           vvlt_48chuyen_rules.json (nhanh VVLT da kiem chung 18/18, giu nguyen)
           Thuyet minh PTB VT cum LT-TSN_V4.1 (23/12/2026) -- so lieu chia tai
Dau ra   : tsnlt_48x2_25_23_rules.json

CHIA TAI THEO THUYET MINH -- nguon tung con so
----------------------------------------------
LUONG DEN (Bang 31 "Phan bo luong den theo cua vao", so luot STAR/nam):
    TS-GA01 VAVLA/MEPUS  63.703  80,8%
    TS-GA02 GUTAX        10.838  13,7%
    TS-GA03 MOXEB         4.293   5,4%   (tong TSN 78.834)
=> 24 chuyen den chia theo PHAN DU LON NHAT tren chinh so luot/nam:
    63703/78834*24 = 19,396 | 10838/78834*24 = 3,300 | 4293/78834*24 = 1,307
    phan nguyen 19+3+1 = 23; du .396/.300/.307 -> +1 cho TS-GA01
    => TS-GA01 20 | TS-GA02 3 | TS-GA03 1

LUONG DI (Bang 12 "Phan chia luong den/di theo huong", cot "Con tai TSN"):
    Bac/Dong Bac  57.546 | Dong/Dong Nam 5.775 | Nam/Tay Nam 10.877
    Tay/Tay Bac    4.353 | Tong 78.889
    Cua ra TSN (Bang 40): TS-GD01 PATMA "Bac - Q2"; TS-GD02 BIXEX "Dong Bac - W15";
                          TS-GD03 XOBAV "Nam - W9"; TS-GD04 SARIP "Tay Nam - R468/L637/W8..."
    => huong Dong/Dong Nam KHONG CO cua ra TSN nao (xem can_xac_nhan). Chuan hoa
       lai tren 3 huong co cua ra (tong 73.114):
    57546/73114*24 = 18,888 | 10877/73114*24 = 3,570 | 4353/73114*24 = 1,429
    phan nguyen 18+3+1 = 22; du .888/.570/.429 -> +1 Bac/DB, +1 Nam/TN
    => Bac/Dong Bac 19 | Nam/Tay Nam 4 | Tay/Tay Bac 1

CHON PHUONG THUC -- bo V4.1 (PTB-CONCEPT-V4, series 9), cau hinh C2
--------------------------------------------------------------------
Cau hinh C2 (CONOPS V4.1 Bang "Cap cau hinh"): TSN "Ha 25R cat 25L",
LT "Ha 23R cat 23L" -- DUNG cau hinh nguoi dung yeu cau (CHC 25 cho TSN,
23 cho LT). Thuyet minh muc 8.7.1: "C2 - TSN 25L/R, LT 23L/R (PL1). Cau hinh
danh dinh chinh (~75%)".

Trang thai khu vuc quan su: VVR19 KHONG hoat dong (Thuyet minh P358: "Phuong an
VVR19 khong hoat dong duoc chot truoc"). He qua theo Bang 32/33/40b/42a:
  * STAR ve TS-GA01 dung VAVLA (khong dung MEPUS/PIDOG)  -> BMT 9F, BIXEX 9F
  * SID phia Bac dung nhanh 9D qua DONXO                  -> PATMA 9D, BIXEX 9D
  * Mach IAF->IF: VAVLA -> IF thang (11,9 NM)
  * MOXEB -> TS755 -> IF KHONG DUNG DUOC: Bang 42a ghi dieu kien "No DEP: khong
    co tau bay cat canh TSN 25L/R theo SID phia Bac re phai (PATMA, BIXEX 9C,
    9D, 9E)" -- kich ban nay co 19 chuyen di 9D nen phai dung mach
    MOXEB -> TS760 (+7000) -> TS756 (+4000, -210) -> IF (41,8 NM, "Luon su dung duoc").
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Dung lai phep gan phuong thuc THEO PHUONG VI cua nhanh CHIA48 thay vi chep
# sang day -- chep la tao ra hai ban co the lech nhau. Hai kich ban dung CUNG bo
# STAR/SID (da doi chieu: STAR_CUA_VAO va SID_CUA_RA trung khit).
import _build_tsnlt_chia48_rules as C  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
TEN = "TSNLT-25-23-48X2"
SEED = 20261227

# ------------------------------------------------------------------ nguon
TM = "2026.12.23 Thuyet minh PTB VT cum LT-TSN_V4.1.docx"
CONOPS = "2026.12.23 CONOPS TSN_Long Thanh_V4.1.docx"

# Bang 31 -- luot STAR/nam theo cua vao (NGUYEN VAN)
BANG31_TSN = {
    "TS-GA01": {"khu_cho": "VAVLA / MEPUS", "luot_nam": 63703, "ty_le_tm": "80,8%",
                "duong_hk": "Q1 55.757; W15 5.854; W1 2.066; W2, W12, Q2"},
    "TS-GA02": {"khu_cho": "GUTAX", "luot_nam": 10838, "ty_le_tm": "13,7%",
                "duong_hk": "W16 5.856; W9 4.629; W17 232; W8 108; khac"},
    "TS-GA03": {"khu_cho": "MOXEB", "luot_nam": 4293, "ty_le_tm": "5,4%",
                "duong_hk": "R468 4.293"},
}
# Bang 12 -- luot di/nam con tai TSN theo huong (NGUYEN VAN)
BANG12_DI_TSN = {
    "Bac/Dong Bac": 57546, "Dong/Dong Nam": 5775,
    "Nam/Tay Nam": 10877, "Tay/Tay Bac": 4353,
}
# Bang 40 -- cua ra TSN va huong (NGUYEN VAN)
BANG40_CUA_RA = {
    "TS-GD01": {"diem": "PATMA", "khong_che": "+FL290", "huong": "Bac - Q2 (di BMT)"},
    "TS-GD02": {"diem": "BIXEX", "khong_che": "+FL110", "huong": "Dong Bac - W15"},
    "TS-GD03": {"diem": "XOBAV", "khong_che": "-4000", "huong": "Nam - W9"},
    "TS-GD04": {"diem": "SARIP", "khong_che": "-5000", "huong": "Tay Nam - R468/L637/W8..."},
}

# STAR series-9 cua VVTS -> cua vao (XAC MINH BANG HINH HOC: end_fix cua chang
# cuoi trong vatm_procedures_VVTS.geojson, doi chieu Bang 39 cua Thuyet minh)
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
# SID series-9 cho 25L/R -> cua ra (Bang 40 + Bang 40b)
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
# Trong so chia TRONG tung cua vao -- lay tu chinh cot "Duong HK phuc vu" cua
# Bang 31, anh xa duong HK -> STAR bang Bang 39. Duong HK khong co STAR TSN nao
# trong bo V4.1 (Q1, W1 cua DOVIN; W9 cua XOBAV) duoc don vao STAR chu dao cung
# cua -- ghi ro o can_xac_nhan.
TRONG_SO_STAR = {
    # TS-GA01: W15 -> BIXEX 9F; Q1 + W1 (+ Q2 khong tach so) -> BMT 9F
    "BMT 9F": 55757 + 2066,          # Q1 55.757 + W1 2.066
    "BIXEX 9F": 5854,                # W15
    # TS-GA02: W16 + W17 + W8 -> TRN 9F; phan con lai (gom W9 4.629) -> VEPKI 9F
    "TRN 9F": 5856 + 232 + 108,      # W16 + W17 + W8
    "VEPKI 9F": 10838 - (5856 + 232 + 108),
    # TS-GA03: chi co R468 -> SAPEN 9F
    "SAPEN 9F": 4293,
}
# Trong so chia TRONG tung huong di -- DIEM RA THUC TE cua chinh 24 chuyen di
# (SID series-5 trong vvts_48f_rules.json, goc Bang_SID_STAR.docx), anh xa sang
# cua ra V4.1 theo huong o Bang 40:
#   PATMA 5P x15 -> TS-GD01 (Bac) | BIXEX 5C x2 -> TS-GD02 (Dong Bac)
#   NIXIV 5A x2  -> TS-GD03 (Nam) | SAPEN 5K x2 -> TS-GD04 (Tay/Tay Nam)
#   PTH 5C x1, ELSAS 5A x1 -> huong Dong/Dong Nam, V4.1 KHONG co cua ra TSN
#   BACHU 5A x1 -> Bang 14a xep vao "Ket noi qua cua vao/ra va duong HK"
TRONG_SO_CUA_RA = {"TS-GD01": 15, "TS-GD02": 2, "TS-GD03": 2, "TS-GD04": 2}
# Huong cua Bang 12 gom nhung huong nao cua Bang 40
HUONG_GOM = {
    "Bac/Dong Bac": {"Bac", "Dong Bac"},
    "Nam/Tay Nam": {"Nam", "Tay Nam"},
    "Tay/Tay Bac": {"Tay Nam"},      # SARIP phuc vu R468 = huong Tay (Bang 40)
}

# Mach IAF -> IF TS754 (Bang 42a, cau hinh C2, VVR19 khong hoat dong)
MACH_IAF_IF = {
    "VAVLA": {"segment": "Transition VAVLA", "cu_ly_tm_nm": 11.9,
              "dieu_kien": "VVR19 khong hoat dong"},
    "GUTAX": {"segment": "Transition GUTAX", "cu_ly_tm_nm": 35.9,
              "dieu_kien": "Luon su dung duoc"},
    "MOXEB": {"segment": "Transition MOXEB qua TS760", "cu_ly_tm_nm": 41.8,
              "dieu_kien": "Luon su dung duoc (mach qua TS755 bi chan boi SID 9D)"},
}


def phan_du_lon_nhat(trong_so: dict, tong: int) -> dict:
    """Chia `tong` suat theo trong so bang phuong phap PHAN DU LON NHAT."""
    S = sum(trong_so.values())
    tho = {k: v / S * tong for k, v in trong_so.items()}
    ra = {k: int(v) for k, v in tho.items()}
    con = tong - sum(ra.values())
    for k, _ in sorted(tho.items(), key=lambda t: t[1] - int(t[1]), reverse=True)[:con]:
        ra[k] += 1
    return ra


def o_d_theo_callsign():
    """{callsign_goc: hang cua bang 48 chuyen} -- chang va huong bay THAT.

    `vvts_48f_rules.json` (nguon cua nhanh TSN o day) CHI co callsign, loai tau
    bay va phuong thuc series-5; no KHONG co san bay di/den. Viec tra O/D cho 48
    chuyen ay da lam MOT LAN trong pipeline CHIA48 -- cung dung 48 lan chuyen ay,
    cung mot bang nguon (Bang_SID_STAR.docx + Bang_SID_STAR_VVLT.docx) -- nen o
    day doc lai ket qua do thay vi tra lai lan hai.

    Chu y chieu phu thuoc: 48X2 doc ho so luat cua CHIA48. Hai kich ban doc lap
    ve noi dung nhung dung chung bang O/D nay; neu bang doi thi phai dung lai CA
    HAI. Ham tu dung neu thieu bat ky callsign nao.
    """
    p = os.path.join(HERE, "tsnlt_chia48_25_23_rules.json")
    if not os.path.exists(p):
        raise SystemExit(
            f"[LOI] can {os.path.basename(p)} de tra chang/huong bay that cua 48 "
            f"chuyen. Chay _build_tsnlt_chia48_rules.py truoc.")
    return {x["callsign"]: x
            for x in json.load(open(p, encoding="utf-8"))["phan_chia_48"]["bang_48"]}


def main():
    ts = json.load(open(os.path.join(HERE, "vvts_48f_rules.json"), encoding="utf-8"))
    lt = json.load(open(os.path.join(HERE, "vvlt_48chuyen_rules.json"), encoding="utf-8"))

    # ---------------- chia tai LUONG DEN theo Bang 31 ----------------
    cua_arr = phan_du_lon_nhat({k: v["luot_nam"] for k, v in BANG31_TSN.items()}, 24)
    # Trong tung cua vao, chia tiep theo LUU LUONG DUONG HK ma chinh Bang 31 liet
    # ke, anh xa sang STAR bang Bang 39 ("Diem vao STAR va cua vao tuong ung").
    arr_theo_star: dict[str, int] = {}
    for cua, n in cua_arr.items():
        w = {s: TRONG_SO_STAR[s] for s in STAR_CUA_VAO if STAR_CUA_VAO[s]["cua"] == cua}
        arr_theo_star.update(phan_du_lon_nhat(w, n))

    # ---------------- chia tai LUONG DI theo Bang 12 ----------------
    co_cua_ra = {h: v for h, v in BANG12_DI_TSN.items() if h != "Dong/Dong Nam"}
    huong_dep = phan_du_lon_nhat(co_cua_ra, 24)
    # Trong tung huong, chia theo DIEM RA THUC TE cua chinh 24 chuyen di nay
    # (SID series-5 trong Bang_SID_STAR.docx), anh xa sang cua ra V4.1.
    # CONG DON: TS-GD04 (SARIP) phuc vu CA "Nam/Tay Nam" lan "Tay/Tay Bac"
    # (Bang 40: "Tay Nam - R468/L637/W8..."), nen xuat hien o hai huong.
    dep_theo_cua: dict[str, int] = {}
    for huong, n in sorted(huong_dep.items()):
        w = {c: v for c, v in TRONG_SO_CUA_RA.items()
             if BANG40_CUA_RA[c]["huong"].split(" - ")[0] in HUONG_GOM[huong]}
        for c, k in phan_du_lon_nhat(w, n).items():
            dep_theo_cua[c] = dep_theo_cua.get(c, 0) + k
    # Mot cua ra co the co nhieu SID V4.1 cung lo trinh (Bang 40b gom "DADEM,
    # TRN, POTIX, ATGAS 9C" thanh MOT hang, chung doan TS900 - SARIP, chi khac
    # nhau sau SARIP). Rai deu cac suat cua cua do cho cac SID, theo thu tu
    # bang chu cai -> tat dinh.
    dep_theo_sid: dict[str, int] = {}
    for cua, n in sorted(dep_theo_cua.items()):
        sids = sorted(s for s, v in SID_CUA_RA.items() if v["cua"] == cua)
        for j in range(n):
            s = sids[j % len(sids)]
            dep_theo_sid[s] = dep_theo_sid.get(s, 0) + 1

    assert sum(arr_theo_star.values()) == 24, arr_theo_star
    assert sum(dep_theo_sid.values()) == 24, dep_theo_sid

    # ---------------- gan phuong thuc cho tung chuyen ----------------
    # Giu NGUYEN callsign + loai tau bay cua 48 chuyen TSN (Bang_SID_STAR.docx),
    # chi GAN LAI phuong thuc.
    #
    # TU 29/12/2026: gan theo PHUONG VI, khong boc ngau nhien. Truoc do o day la
    #     tui_arr = [...]; rnd.shuffle(tui_arr)
    # tuc do phuong thuc vao mot tui co dung so suat cua Bang 31 / Bang 12+40 roi
    # boc ngau nhien theo thu tu khe: TONG moi cua khop bang tuyet doi -- va vi
    # the moi phep kiem chia tai deu DAT -- nhung TUNG CHUYEN thi roi vao cua bat
    # ky. Chinh bay nay da duoc do tren nhanh CHIA48 ngay 28/12: 10/33 chuyen bay
    # sai huong, trong do hai chuyen di Ha Noi ra cua NAM. Xem khoi chu thich cua
    # `_build_tsnlt_chia48_rules.phuong_vi`.
    #
    # Hai bang chia tai o tren VAN duoc tinh va ghi vao ho so, nhung tu nay la
    # MOC DOI CHIEU chu khong con la rang buoc. Do lech ghi o
    # `chia_tai_luong.do_lech_so_voi_bang`.
    proc_ts = json.load(open(C.PROC_TS, encoding="utf-8"))
    pv_pt = C.phuong_vi_phuong_thuc(proc_ts)
    san_bay = C.doc_san_bay()
    b48 = o_d_theo_callsign()
    # Ngoac BAT BUOC: `-` buoc chat hon `|` nen thieu ngoac se tinh thanh
    # arr | (dep - b48) va bao nham ca 24 chuyen den la thieu.
    thieu = sorted(({a["callsign"] for a in ts["arr"]}
                    | {d["callsign"] for d in ts["dep"]}) - set(b48))
    if thieu:
        raise SystemExit(f"[LOI] {len(thieu)} callsign khong co trong bang 48 chuyen: "
                         f"{thieu}")

    arr = []
    for a in sorted(ts["arr"], key=lambda x: x["thu_tu"]):
        pv_d, nguon_pv, suy_dien = C.phuong_vi_dich(b48[a["callsign"]], san_bay)
        star = C.chon_phuong_thuc(pv_d, pv_pt, list(STAR_CUA_VAO))
        iaf = STAR_CUA_VAO[star]["iaf"]
        arr.append({
            "stt": a["thu_tu"], "callsign": a["callsign"] + "T", "callsign_goc": a["callsign"],
            "loai": "ARR", "san_bay": "VVTS", "aircraft_type": a["type"],
            "star": star, "cua_vao": STAR_CUA_VAO[star]["cua"], "iaf": iaf,
            "diem_vao_star": STAR_CUA_VAO[star]["diem_vao"],
            "mach_iaf_if": MACH_IAF_IF[iaf]["segment"],
            "iap": "RNP Z RWY25R", "fix_hoi_tu": "TS754",
            "t_target_TS754_s": (a["thu_tu"] - 1) * 150.0,
            "toc_do_tiep_can": a["toc_do_tiep_can"],
            "star_series5_cu": a["star"],
            "huong_bay_thuc": b48[a["callsign"]]["huong_bay_bang_LT"],
            "chang_thuc": b48[a["callsign"]]["chang_bang_LT"],
            "phuong_vi_dich_do": round(pv_d, 1),
            "phuong_vi_diem_vao_do": pv_pt[star],
            "lech_huong_do": round(C.lech_goc(pv_pt[star], pv_d), 1),
            "nguon_phuong_vi": nguon_pv,
            "can_xac_nhan_phuong_vi": suy_dien,
        })
    dep = []
    for d in sorted(ts["dep"], key=lambda x: x["thu_tu"]):
        pv_d, nguon_pv, suy_dien = C.phuong_vi_dich(b48[d["callsign"]], san_bay)
        sid = C.chon_phuong_thuc(pv_d, pv_pt, list(SID_CUA_RA))
        dep.append({
            "stt": d["thu_tu"], "callsign": d["callsign"] + "T", "callsign_goc": d["callsign"],
            "loai": "DEP", "san_bay": "VVTS", "aircraft_type": d["type"],
            "sid": sid, "cua_ra": SID_CUA_RA[sid]["cua"],
            "huong_bay": SID_CUA_RA[sid]["huong"],
            "lo_trinh_sid": SID_CUA_RA[sid]["lo_trinh"],
            "duong_chc": "25L", "t_cat_canh_du_kien_s": (d["thu_tu"] - 1) * 150.0,
            "sid_series5_cu": d["sid"],
            "huong_bay_thuc": b48[d["callsign"]]["huong_bay_bang_LT"],
            "chang_thuc": b48[d["callsign"]]["chang_bang_LT"],
            "phuong_vi_dich_do": round(pv_d, 1),
            "phuong_vi_diem_ra_do": pv_pt[sid],
            "lech_huong_do": round(C.lech_goc(pv_pt[sid], pv_d), 1),
            "nguon_phuong_vi": nguon_pv,
            "can_xac_nhan_phuong_vi": suy_dien,
        })

    # ---- do lech so suat tung cua so voi hai bang chia tai (chi de BAO CAO)
    def _dem(ds, khoa, bang):
        th = {}
        for c in ds:
            th[c[khoa]] = th.get(c[khoa], 0) + 1
        return {k: {"bang": bang.get(k, 0), "thuc_te": th.get(k, 0),
                    "lech": th.get(k, 0) - bang.get(k, 0)}
                for k in sorted(set(bang) | set(th))}

    lech_chia_tai = {
        "den_theo_cua": _dem(arr, "cua_vao", cua_arr),
        "den_theo_star": _dem(arr, "star", arr_theo_star),
        "di_theo_cua_ra": _dem(dep, "cua_ra", dep_theo_cua),
        "di_theo_sid": _dem(dep, "sid", dep_theo_sid),
        "lech_huong_lon_nhat_do": max(c["lech_huong_do"] for c in arr + dep),
        "so_chuyen_can_xac_nhan_phuong_vi": sum(1 for c in arr + dep
                                                if c["can_xac_nhan_phuong_vi"]),
        "ghi_chu_lech_huong": (
            "Do lech huong con lai la HINH HOC CUA CHINH BO CUA, khong phai gan sai: "
            "TSN khong co cua ra/vao nao nam trong cung phan tu BAC (337,5-22,5 do). "
            "Cua bac nhat la PATMA 36,7 do (di) va BMT 37,8 do (den), nen chuyen di/den "
            "Ha Noi (355,6 do) tat yeu con lech ~41 do. Chon cua GAN NHAT da la toi uu."),
    }

    r = {
        "ten": TEN,
        "mo_ta": ("48 chuyen VVTS (24 ha 25R / 24 cat 25L, phuong thuc V4.1 series-9) "
                  "CHAY SONG SONG voi 48 chuyen VVLT (24 ha 23R / 24 cat 23L) trong "
                  "CUNG MOT tep .scn. Cau hinh C2 cua CONOPS V4.1."),
        "seed": SEED,
        "ngay_tao": datetime.now().strftime("%Y-%m-%d"),
        "nguon": {
            "thuyet_minh": TM,
            "conops": CONOPS,
            "duong_dan_goc": ("D:/OneDrive - Tong cong ty Quan ly bay Viet Nam - Cong ty "
                              "TNHH/Coding/Code goc/Du an FTS/Tao kich ban/Kich ban TSN-LT/V4.1/"),
            "hinh_hoc_ptb": ("WebATM/static/data/vatm_kmz/procedures_by_airport/"
                             "vatm_procedures_VVTS.geojson (lop PTB-CONCEPT-V4, KMZ 22/12/2026) "
                             "va .../vatm_procedures_VVLT.geojson"),
            "danh_sach_chuyen_TSN": "vvts_48f_rules.json (goc: Bang_SID_STAR.docx 21/12/2026)",
            "nhanh_VVLT": "vvlt_48chuyen_rules.json (da kiem chung 18/18 muc, giu NGUYEN)",
            "nguong_chc_TSN": ("FTS Server/data/ptb/base/AIRAC-2026-10-29/VVTS.json "
                               "(RW25R 10,824856 / 106,663176 -- nguon AIP AD 2 VVTS; khop "
                               "runway_centerlines.geojson trong 3 m)"),
        },
        "cau_hinh": {
            "ma": "C2",
            "trich_dan_conops": ("Bang cap cau hinh: C2 | Ha 25R cat 25L (TSN) | "
                                 "Ha 23R cat 23L (LT) | 'Tai lap ma tran theo huong nay'"),
            "trich_dan_thuyet_minh": ("muc 8.7.1: 'C2 - TSN 25L/R, LT 23L/R (PL1). "
                                      "Cau hinh danh dinh chinh (~75%)'"),
            "vvts": {"ha_canh": "25R", "cat_canh": "25L", "iap": "RNP Z RWY25R",
                     "if": "TS754", "fap": "TS752"},
            "vvlt": {"ha_canh": "23R", "cat_canh": "23L", "iap": "RNP Z RWY23R",
                     "if": "LT754", "fap": "LT752"},
            "giai_doan_LT": "LT-2 (02 duong CHC phia Bac) -- theo nhanh VVLT da co",
            "trang_thai_quan_su": {
                "VVR19": "KHONG hoat dong",
                "trich_dan": ("Thuyet minh P358: 'Phuong an VVR19 khong hoat dong duoc "
                              "chot truoc, sau do xay dung phuong an VVR19 hoat dong tren "
                              "cung cau truc'"),
                "he_qua": [
                    "TS-GA01 = VAVLA (khu cho 7000 ft - FL120); KHONG dung MEPUS/PIDOG",
                    "SID phia Bac TSN dung nhanh 'VVR19 Off' qua DONXO: PATMA 9D, BIXEX 9D",
                    "Mach VAVLA -> IF thang dung duoc (Bang 42a)",
                ],
            },
        },
        "chia_tai_luong": {
            "ghi_chu": ("Day la bang CHIA TAI theo luong cua Thuyet minh -- yeu cau "
                        "'chia tai cua TSN 48 lan chuyen theo dung luong thuyet minh'."),
            "VAI_TRO_TU_29_12_2026": (
                "Hai bang chia tai duoi day khong con la RANG BUOC gan phuong thuc. "
                "Phuong thuc duoc gan theo PHUONG VI huong bay that cua tung chuyen "
                "(xem `phuong_vi_dich_do` / `lech_huong_do`); hai bang giu lai lam MOC "
                "DOI CHIEU. Do lech thuc te: xem `do_lech_so_voi_bang`. Cung quyet dinh "
                "voi nhanh CHIA48 (chu du an chot 28/12/2026)."),
            "do_lech_so_voi_bang": lech_chia_tai,
            "nguon_O_D": (
                "chang va huong bay that cua 48 chuyen lay tu `phan_chia_48.bang_48` "
                "cua tsnlt_chia48_25_23_rules.json -- cung 48 lan chuyen ay, cung bang "
                "nguon. `vvts_48f_rules.json` khong co truong san bay di/den."),
            "den": {
                "nguon": "Bang 31 'Phan bo luong den theo cua vao' (luot STAR/nam)",
                "bang_goc": BANG31_TSN,
                "phuong_phap": "phan du lon nhat tren so luot/nam, tong 24 chuyen",
                "ket_qua_theo_cua": cua_arr,
                "ket_qua_theo_star": arr_theo_star,
                "trong_so_trong_cua": TRONG_SO_STAR,
                "ty_le_dat_duoc": {k: f"{v / 24 * 100:.1f}%" for k, v in cua_arr.items()},
            },
            "di": {
                "nguon": ("Bang 12 'Phan chia luong den/di theo huong' cot 'Con tai TSN' "
                          "+ Bang 40 'Cua ra va khong che do cao'"),
                "bang_goc": BANG12_DI_TSN,
                "cua_ra": BANG40_CUA_RA,
                "phuong_phap": ("phan du lon nhat tren 3 huong CO cua ra TSN "
                                "(da loai Dong/Dong Nam -- xem can_xac_nhan), tong 24 chuyen"),
                "ket_qua_theo_huong": huong_dep,
                "ket_qua_theo_cua_ra": dep_theo_cua,
                "ket_qua_theo_sid": dep_theo_sid,
                "trong_so_trong_huong": TRONG_SO_CUA_RA,
            },
        },
        "gian_cach_s": {
            "tai_TS754_s": 150.0,
            "tai_LT754_s": 150.0,
            "nguon": ("Giu dung nhip cua hai kich ban 48 chuyen da kiem chung "
                      "(VVTS-48F-TS426, VVLT-48CHUYEN-LT754-23R23L)"),
        },
        "phuong_thuc": {
            "lop": "PTB-CONCEPT-V4 (series 9) -- V4.1 ngay 23/12/2026",
            "star": STAR_CUA_VAO,
            "sid": SID_CUA_RA,
            "mach_iaf_if": MACH_IAF_IF,
            "khoa_lien_dong_tu_thuyet_minh": [
                {"ma": "LD1",
                 "noi_dung": ("Mach IAP 'MOXEB -> TS755 -> IF' KHONG duoc dung: Bang 42a "
                              "ghi dieu kien 'No DEP: khong co tau bay cat canh TSN 25L/R "
                              "theo SID phia Bac re phai (PATMA, BIXEX 9C, 9D, 9E)'. Kich "
                              "ban co 19 chuyen di 9D -> bat buoc dung mach MOXEB -> TS760 "
                              "(+7000) -> TS756 (+4000, -210 kt) -> IF."),
                 "da_ap_dung": True},
                {"ma": "LD2",
                 "noi_dung": ("SID PATMA 9D / BIXEX 9D chi dung khi 'VVR19, KV82 - KV83 "
                              "khong hoat dong' (Bang 40b) -- khop trang thai nen cua "
                              "kich ban."),
                 "da_ap_dung": True},
                {"ma": "LD3",
                 "noi_dung": ("Mach VAVLA -> IF 'cat nhanh SID TS911 - TS912 (chi dung khi "
                              "VVR19 hoat dong) nen khong dong thoi; cach SID 9D "
                              "(TS910 - DONXO @6000) 8,7 NM, tach ngang' (Bang 42a). Kich "
                              "ban khong dung nhanh 9E -> khong co giao cat."),
                 "da_ap_dung": True},
                {"ma": "LD4",
                 "noi_dung": ("Cua ra XOBAV va SARIP DUNG CHUNG giua TSN va LT (Bang 40, "
                              "Bang 43, TC-14). TSN: XOBAV -4000, SARIP -5000; LT: @6000. "
                              "Chenh cao thiet ke >= 1000 ft giua SID va luong den. "
                              "Verifier PHAI do giãn cach thuc tai hai cua ra nay."),
                 "da_ap_dung": "kiem_trong_verifier"},
            ],
        },
        "chuyen_bay_vvts": arr + dep,
        "chuyen_bay_vvlt": {
            "nguon": "vvlt_48chuyen_rules.json > chuyen_bay (48 chuyen)",
            "so_chuyen": len(lt["chuyen_bay"]),
            "giu_nguyen": True,
            "ly_do": ("Nhanh VVLT da duoc hieu chuan va kiem chung day du (18/18 muc, "
                      "xem docs/LT_TSN_V4_1_CHANGELOG_FOR_WEBFTS.md muc 1.2b) tren dung "
                      "bo V4.1 23/12. Sinh lai se lam mat tinh truy vet ma khong them "
                      "gia tri -- kich ban gop NHAP NGUYEN khoi lenh cua nhanh nay."),
        },
        "can_xac_nhan_tong_hop": [
            {"muc": "callsign_nhanh_TSN",
             "can_xac_nhan": True,
             "ly_do": ("CA 48 callsign cua vvts_48f_rules.json TRUNG HOAN TOAN voi 48 "
                       "callsign cua vvlt_48chuyen_rules.json -- hai kich ban cu deu lay "
                       "tu cung mot Bang_SID_STAR.docx roi gan cho hai san bay khac nhau "
                       "(loai tau bay khac nhau, vd HVN307 = A321 o TSN va B789 o LT). "
                       "Chay SONG SONG thi engine khong the co hai ACID trung. Da them "
                       "hau to 'T' cho nhanh TSN (HVN307 -> HVN307T); callsign goc giu o "
                       "truong `callsign_goc`. Day la DINH DANH ky thuat, khong phai so "
                       "lieu khai thac -- can nguoi dung cho danh sach 96 chuyen that "
                       "neu muon so lieu dung thuc te.")},
            {"muc": "luong_di_huong_Dong/Dong_Nam",
             "can_xac_nhan": True,
             "ly_do": ("Bang 12 ghi 5.775 luot di/nam con tai TSN theo huong Dong/Dong Nam "
                       "(7,3%), nhung Bang 40 KHONG co cua ra TSN nao cho huong do (PATMA "
                       "Bac, BIXEX Dong Bac, XOBAV Nam, SARIP Tay Nam). Bang 14a xep cac "
                       "diem ra con lai vao 'Ket noi qua cua vao/ra (GA, GD) va duong HK'. "
                       "Da LOAI huong nay khoi phep chia va chuan hoa lai tren 3 huong con "
                       "lai. Can nhom thiet ke xac nhan cua ra nao phuc vu huong Dong/Dong "
                       "Nam cua TSN.")},
            {"muc": "chia_trong_tung_cua_vao / cua_ra",
             "can_xac_nhan": True,
             "ly_do": ("Thuyet minh chia tai den MUC CUA VAO (Bang 31) va MUC HUONG "
                       "(Bang 12), KHONG co bang chia theo tung STAR/SID. Khi mot cua co "
                       "nhieu phuong thuc V4.1, da ap quy tac: moi phuong thuc it nhat 1 "
                       "chuyen, phan con lai don cho phuong thuc co duong HK luu luong lon "
                       "nhat theo Bang 31. Muc CUA VAO/HUONG thi khop dung Thuyet minh.")},
            {"muc": "khong_co_bang_chia_luong_di_theo_cua_ra",
             "can_xac_nhan": True,
             "ly_do": ("Thuyet minh CO Bang 31 chia luong DEN theo cua vao nhung KHONG co "
                       "bang tuong duong cho luong DI theo cua ra. Da kiem toan bo 65 bang. "
                       "Vi vay luong di phai suy tu Bang 12 (theo huong) + Bang 40 (huong "
                       "cua tung cua ra).")},
            {"muc": "gan_lai_phuong_thuc_cho_tung_chuyen",
             "can_xac_nhan": True,
             "ly_do": ("48 chuyen giu nguyen callsign + loai tau bay tu Bang_SID_STAR.docx "
                       "nhung PHUONG THUC duoc GAN LAI theo bang chia tai (truong "
                       "`star_series5_cu` / `sid_series5_cu` giu phuong thuc cu de truy "
                       "vet). Diem den that cua tung chuyen co the khong khop cua ra moi "
                       "-- kich ban nay mo phong PHAN BO TAI theo luong, khong phai lich "
                       "bay that.")},
            {"muc": "doan_ha_cuoi_25R",
             "can_xac_nhan": True,
             "ly_do": ("IAP RNP Z RWY25R ket thuc tai RW25R voi khong che '@280' ft "
                       "(z KMZ 85,3 m). TSN co cao do san bay ~33 ft nen 280 ft KHONG phai "
                       "cao do vuot nguong ma nhieu kha nang la DA/OCA cua ban du thao "
                       "(dung bay cua nhanh VVLT: '@670 ft tai RW23R'). Dung nguyen van thi "
                       "tau KHONG tiep dat. Da dung lai doan ha cuoi tren goc 3,0 do / "
                       "TCH 50 ft (tri tieu chuan ICAO cho RNP APCH, KHONG phai so lieu "
                       "cong bo cua VVTS) tren moc nguong 0 ft -- giu dung quy uoc cua hai "
                       "kich ban TSN da kiem chung (TSN-2CAP-25LR, VVTS-48F).")},
            {"muc": "cao_do_vao_STAR_cua_TSN_kep_ve_FL110",
             "can_xac_nhan": True,
             "ly_do": ("Bang 39 danh dau BIXEX va ANHOA la 'Dung chung - TACH THEO DO CAO' "
                       "giua luong den TSN va LT, nhung V4.1 da BO khong che +FL130 tren "
                       "chang dau STAR (chuyen thanh thuoc tinh KHU CHO) va do cao chuyen "
                       "giao ACC -> TMC tai SUBRY/UNVOR/ANBOV/XOBAV/BIXEX nam trong VBHD "
                       "-- KHONG co trong bo ho so. Hau qua: cao do chang dau roi ve z cua "
                       "NET VE trong KMZ = 13.000 ft cho CA HAI san bay, va hai luong bay "
                       "ngang nhau. DA DO DUOC trong mo phong: HVN1177T (TSN) x HVN123 (LT) "
                       "cach ngang 2,63 NM voi chenh cao 0 ft luc t = 830 s -- cap MAT PHAN "
                       "CACH KHAC SAN duy nhat. Da sua bang cach KEP cac diem KHONG CO "
                       "khong che tren STAR cua TSN ve FL110, giu FL130 cho luong LT, theo "
                       "dung quy uoc Bang 38 ('MOXEB: 7000 ft - FL120 uu tien tau ve TSN; "
                       "tu FL130 tro len uu tien tau ve LT') va P67 ('phan cach toi thieu "
                       "1000 ft'). FL110 nam TRONG dai cong bo 7000 ft - FL120 cua cua vao "
                       "TSN. Chon FL110 chu khong phai FL120 vi o FL120 chenh cao DUNG "
                       "1.000,0 ft -- du tru bang khong, va bo phat hien xung dot cua chinh "
                       "engine van ghi la LOS (phep so sanh chay tren met, nam dung tren "
                       "bien). Sau khi sua: 0 cap mat phan cach khac san. CAN nhom thiet ke "
                       "cho do cao chuyen giao THAT trong VBHD de thay tri suy dien nay.")},
            {"muc": "giao_cat_tai_ANHOA_chua_tach_duoc_bang_do_cao",
             "can_xac_nhan": True,
             "ly_do": ("Bang 39 cung danh dau ANHOA la 'Dung chung - tach theo do cao', "
                       "nhung ANHOA co khong che CONG BO '+FL135' tren CA STAR VEPKI 9F "
                       "(TSN) lan luong den LT qua XOBAV. Khong duoc ghi de khong che cong "
                       "bo, nen khong kep duoc nhu truong hop BIXEX. Do duoc: SIA184T (TSN) "
                       "x VJC826 (LT) cach ngang 4,11 NM voi chenh cao 0 ft tai 13.500 ft "
                       "luc t = 3174 s -- DAT tieu chuan 3 NM ngang nhung KHONG co phan "
                       "cach dung. Day la cap gan nhat trong so cac cap chua du phan cach "
                       "dung. Kich ban chi co 1 chuyen dung VEPKI 9F nen rui ro thap, nhung "
                       "o luu luong cao hon thi day la diem phai xu ly. CAN nhom thiet ke "
                       "xac nhan cach tach luong tai ANHOA (do cao chuyen giao trong VBHD, "
                       "hoac tach bang thu tu/dan dat cua KSVKL).")},
            {"muc": "cao_do_mat_dat_ghim_0_ft",
             "can_xac_nhan": False,
             "ly_do": ("RANG BUOC ENGINE, khong phai lua chon: "
                       "bluesky/traffic/performance/legacy/performance.py::phases() chi vao "
                       "pha GND khi alt <= 1 ft. O cao do khac, tau dung yen bi xep vao pha "
                       "AP/LD va engine TU TANG TOC. Giong het nhanh VVLT.")},
            {"muc": "toc_do_tren_STAR_series9",
             "can_xac_nhan": True,
             "ly_do": ("Cac chang STAR *9F phan lon KHONG co `speed_raw` (chi BMT 9G/BIXEX "
                       "9G co -210 kt tren cung PMS). Phai tu dat bac thang toc do theo cu "
                       "ly con lai (quy dinh 3.10.2 + tran 250 kt duoi FL100 cua ICAO Doc "
                       "4444 -- SUY DIEN). Thieu toc do thi engine tang toi VMO (bay muc "
                       "4.3 cua huong dan).")},
            {"muc": "cao_do_TS900_khac_nhau_theo_SID",
             "can_xac_nhan": True,
             "ly_do": ("Chang 'Initial climb -> TS900' KHONG co `alt_raw` o bat ky SID nao, "
                       "nen cao do roi ve z cua duong 3D -- va z do KHAC NHAU theo SID "
                       "(DADEM 9C 277,8 m; NIXIV 9C 144,1 m; TRN 9C 277,8 m). Cung mot lo "
                       "diem, nhieu cao do. Day la z cua net ve, KHONG phai khong che. "
                       "Trung voi phat hien 'LT800 co ba cao do' da bao o muc 3.3 cua "
                       "docs/LT_TSN_V4_1_CHANGELOG_FOR_WEBFTS.md.")},
        ],
        "quy_tac_engine_phai_tuan_thu": [
            "IC KHONG kem tien to 'scenario/' (settings.cfg da co scenario_path)",
            "DTMULT dat o dung 00:00:00.00",
            "Moi ADDWPT phai co CA cao do VA toc do (bay VMO, muc 4.3)",
            "KHONG phat SPD cho tau DANG BAY (SPD dat swvnavspd=False); chi phat cho tau 0 kt",
            "Sau SPD cho tau di, phat LAI VNAV ON ~20 s de tra quyen toc do cho VNAV",
            "CRE nhan MA ICAO, khong nhan ten tep BADA (A21N chu khong phai A21N__)",
            "Moi lo trinh phai co it nhat HAI ADDWPT (lo trinh 1 diem -> tau khong bao gio bi xoa)",
            "Waypoint cuoi phai nam XA HON su kien cuoi can do (them diem chay xa sau cham banh)",
            "Thu hoi tau da hoan tat bang DEL; giu it nhat mot tau de ntraf khong ve 0",
            "Khong dung ATDIST/DELAY ghep chuoi; moi lenh dat theo thoi gian tuyet doi",
        ],
        "san_pham_du_kien": {
            "scn": "Kich_ban_TSN-LT_NEW/TSNLT-25-23-48X2.scn",
            "plan": "TSNLT-25-23-48X2.plan.json",
            "chains": "tsnlt_48x2_chains.json",
            "probe": "TSNLT-25-23-48X2.probe.json",
            "kiemchung": "TSNLT-25-23-48X2.kiemchung.json",
            "bao_cao": "BaoCao_TSNLT_25_23_48x2.md",
        },
    }

    out = os.path.join(HERE, "tsnlt_48x2_25_23_rules.json")
    json.dump(r, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    print(f"Da ghi {os.path.basename(out)}")
    print(f"\nCHIA TAI LUONG DEN (Bang 31) -- 24 chuyen:")
    for cua, n in sorted(cua_arr.items()):
        b = BANG31_TSN[cua]
        print(f"  {cua} {b['khu_cho']:14s} {b['ty_le_tm']:>6s} -> {n:2d} chuyen "
              f"({n / 24 * 100:4.1f}%)")
    for s, n in sorted(arr_theo_star.items()):
        print(f"      {s:9s} ({STAR_CUA_VAO[s]['cua']}) {n:2d}")
    print(f"\nCHIA TAI LUONG DI (Bang 12 + Bang 40) -- 24 chuyen:")
    for h, n in sorted(huong_dep.items()):
        print(f"  {h:14s} {BANG12_DI_TSN[h]:6d} luot/nam -> {n:2d} chuyen")
    for c, n in sorted(dep_theo_cua.items()):
        print(f"      {c} {BANG40_CUA_RA[c]['diem']:6s} {n:2d}")
    for s, n in sorted(dep_theo_sid.items()):
        print(f"        {s:9s} ({SID_CUA_RA[s]['cua']}) {n:2d}")
    print(f"\n  Huong Dong/Dong Nam {BANG12_DI_TSN['Dong/Dong Nam']} luot/nam "
          f"({BANG12_DI_TSN['Dong/Dong Nam'] / sum(BANG12_DI_TSN.values()) * 100:.1f}%): "
          f"KHONG co cua ra TSN -> da loai khoi phep chia (can_xac_nhan)")


if __name__ == "__main__":
    main()
