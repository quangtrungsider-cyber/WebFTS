"""Sinh TSNLT-25-23-48X2.scn -- 48 chuyen VVTS + 48 chuyen VVLT CHAY SONG SONG.

Dau vao : tsnlt_48x2_25_23_rules.json, tsnlt_48x2_chains.json,
          TSNLT-25-23-48X2.probe.json,
          Kich_ban_TSN-LT_NEW/VVLT-48CHUYEN-LT754-23R23L.scn  (nhanh LT, NHAP NGUYEN)
Dau ra  : Kich_ban_TSN-LT_NEW/TSNLT-25-23-48X2.scn + TSNLT-25-23-48X2.plan.json

NGUYEN TAC
----------
*  Nhanh VVTS dung MOI tu bo PTB V4.1 series-9 (cau hinh C2: ha 25R, cat 25L).
*  Nhanh VVLT NHAP NGUYEN khoi lenh cua kich ban da kiem chung 18/18
   (VVLT-48CHUYEN-LT754-23R23L.scn), chi DOI THOI GIAN mot luong khong doi
   DELTA_LT_S de hai luong den cua hai san bay TRUNG DINH nhau:
       DELTA_LT_S = T_base(TSN) - T_base(LT) = 1530 - 960 = 570 s
   Nho vay nhip noi bo cua nhanh LT giu NGUYEN TUNG GIAY -- tinh truy vet con
   nguyen, va hai san bay that su chay song song o dung cao diem.
*  Pha mat dat TSN lay nguyen tu VVTS-48F / TSN-2CAP-25LR (da kiem chung).
*  Tat dinh 100%: cung dau vao -> cung tep ra tung byte.
"""
from __future__ import annotations

import json
import math
import os
import re
import shutil
import sys
from datetime import datetime

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _tsn48_common import (DAU_25L, HDG_25L, bearing, chuoi_move, diem_theo_hdg,
                           doc_mat_dat, in_gio, kc_m)

HERE = os.path.dirname(os.path.abspath(__file__))
TEN = "TSNLT-25-23-48X2"
RULES = os.path.join(HERE, "tsnlt_48x2_25_23_rules.json")
CHAINS = os.path.join(HERE, "tsnlt_48x2_chains.json")
PROBE = os.path.join(HERE, f"{TEN}.probe.json")
CALIB = os.path.join(HERE, f"{TEN}.calib.json")
SCN_LT = os.path.join(HERE, "Kich_ban_TSN-LT_NEW",
                      "VVLT-48CHUYEN-LT754-23R23L.scn")
OUT = os.path.join(HERE, "Kich_ban_TSN-LT_NEW", f"{TEN}.scn")
PLAN = os.path.join(HERE, f"{TEN}.plan.json")

T_BASE_LT_S = 960.0        # T_base cua nhanh VVLT (vvlt_48chuyen .probe/.calib)
CHAY_DA_M = 2222.0         # cu ly chay da 25L (VVTS-48F, da hieu chuan)
LE_VAO_CHO_S = 10.0        # le an toan truoc khi tau sau toi vi tri dung cho S1
LE_VAO_CHC_S = 10.0        # le an toan truoc khi tau sau vao duong CHC 25L
RE_GIO = re.compile(r"^(\d{2}):(\d{2}):(\d{2}(?:\.\d+)?)>(.*)$")


def doc_scn_lt(path, delta_s):
    """Doc .scn nhanh LT -> [(t, lenh)], da doi thoi gian +delta_s.

    BO cac dong cau hinh toan cuc (DTMULT / CDMETHOD / RESO / ZONE* / DTLOOK /
    TRAILS) va moi dong chu thich: kich ban gop phat MOT khoi cau hinh duy nhat
    o 00:00:00.00 (bay muc 4.1 -- DTMULT dat sai cho se ghi de toc do mo phong
    nguoi dung chon giua chung).
    """
    bo = ("DTMULT", "CDMETHOD", "RESO", "ZONER", "ZONEDH", "DTLOOK", "TRAILS",
          "IC ", "PAN", "ZOOM")
    ra, n_bo = [], 0
    for d in open(path, encoding="utf-8"):
        d = d.rstrip("\n")
        if not d.strip() or d.lstrip().startswith("#"):
            continue
        m = RE_GIO.match(d.strip())
        if not m:
            raise SystemExit(f"[LOI] dong khong doc duoc trong {path}: {d[:80]}")
        t = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
        lenh = m.group(4).strip()
        if lenh.upper().startswith(bo):
            n_bo += 1
            continue
        ra.append((t + delta_s, lenh))
    return ra, n_bo


def acid_cua(lenh):
    """ACID ma mot lenh tac dong toi (de dem/kiem), hoac None."""
    t = lenh.split()
    if not t:
        return None
    k = t[0].upper()
    if k in ("CRE", "MOVE", "DEL", "DELRTE", "ADDWPT", "LNAV", "VNAV", "SPD",
             "ALT", "HDG", "DEST", "ORIG"):
        rest = lenh[len(t[0]):].strip()
        return rest.split(",")[0].split()[0] if rest else None
    return None


def main():
    r = json.load(open(RULES, encoding="utf-8"))
    ch = json.load(open(CHAINS, encoding="utf-8"))
    pb = json.load(open(PROBE, encoding="utf-8"))
    arr = sorted([c for c in r["chuyen_bay_vvts"] if c["loai"] == "ARR"],
                 key=lambda x: x["stt"])
    dep = sorted([c for c in r["chuyen_bay_vvts"] if c["loai"] == "DEP"],
                 key=lambda x: x["stt"])

    # Hieu chuan buoc 4/7: sai lech con lai giua moc cham banh DU BAO (do tu
    # probe chay RIENG LE) va moc THUC TE trong kich ban day du. Tep calib do
    # tren chinh vet mo phong cua lan sinh truoc; chua co thi coi nhu 0.
    hc = {}
    if os.path.exists(CALIB):
        cb = json.load(open(CALIB, encoding="utf-8"))
        hc = {a: float(x["cong_them_s"]) for a, x in cb["hieu_chinh"].items()}

    delta_lt = float(pb["T_base_s"]) - T_BASE_LT_S
    lenh: list[tuple[float, str]] = []
    plan = {"ten": TEN, "vvts": {"arr": [], "dep": []},
            "vvlt": {"nguon": os.path.basename(SCN_LT), "delta_s": delta_lt}}

    def em(t, txt):
        lenh.append((float(t), txt))

    # ---------------- khoi cau hinh toan cuc (MOT lan, dung 00:00:00.00) ----
    for x in ("DTMULT 1", "CDMETHOD STATEBASED", "RESO OFF", "ZONER 3",
              "ZONEDH 1000", "DTLOOK 300", "TRAILS ON"):
        em(0.0, x)

    # ---------------- hinh hoc mat dat TSN (nguyen tu TSN-2CAP-25LR) -------
    D, LAN, BEN = doc_mat_dat()
    NHIP = float(LAN["nhip_move_s"])
    duong_lan_ra = [tuple(BEN["stand14"]), tuple(D["dau_N"]), tuple(D["giao_N_S1"]),
                    tuple(D["S1_truoc_cho"]), tuple(D["S1_cho_25L"])]
    duong_len_chc = [tuple(D["S1_cho_25L"]), tuple(D["dau_25L"])]
    duong_cat_qua = [tuple(D["P5_cho"]), tuple(D["sau_cat_a"]), tuple(D["S8"]),
                     tuple(D["S8_b"]), tuple(D["V_cuoi"]), tuple(BEN["stand80"])]
    lift = diem_theo_hdg(DAU_25L, HDG_25L, CHAY_DA_M)
    moc: dict[int, dict] = {}

    # ======================= LUONG DEN VVTS (25R) =========================
    for a in arr:
        acid = a["callsign"]
        v = ch["arr"][acid]
        p = pb["chuyen"][acid]
        diem = v["diem"]
        t0 = p["t_spawn_s"]
        d0, d1 = diem[0], diem[1]
        hdg = bearing((d0["lat"], d0["lon"]), (d1["lat"], d1["lon"]))
        em(t0, f"CRE {acid},{a['aircraft_type']},{d0['lat']:.7f},{d0['lon']:.7f},"
               f"{hdg:.1f},{d0['alt_ft']:.0f},{d0['spd_kt']:.0f}")
        for x in diem[1:]:
            em(t0 + 1, f"ADDWPT {acid} {x['lat']:.7f},{x['lon']:.7f} "
                       f"{x['alt_ft']:.0f} {x['spd_kt']:.0f}")
        em(t0 + 1, f"LNAV {acid} ON")
        em(t0 + 1, f"VNAV {acid} ON")
        # KHONG phat SPD cho tau DANG BAY: SPD dat swvnavspd=False va tau bo qua
        # moi khong che toc do tren lo trinh (bay muc 4.1).

        # ---- pha mat dat: DELRTE tai moc cham banh roi chuyen sang MOVE ----
        # Moc nay phai la thoi diem qua DUNG TS25RTD -- diem ma chuoi MOVE lay
        # lam goc. Truoc 29/12/2026 o day dung `dt_TS754_den_nguong_s` (thoi diem
        # qua NGUONG 25R) trong khi MOVE dau tien lai dat tau tai TS25RTD cach
        # nguong 400 m; chenh lech ay bien thanh mot BUOC NHAY vi tri cho moi
        # chuyen den -- do duoc 523-579 m o 65-75 ft tren nhanh CHIA48.
        # `hc` = hieu chuan buoc 4/7, do tren chinh vet cua lan sinh truoc.
        t_td = (p["t_target_TS754_s"] + p["do_kiem"]["dt_TS754_den_cham_banh_s"]
                + hc.get(acid, 0.0))
        em(t_td, f"DELRTE {acid}")
        # diem cham banh = nguong 25R doi theo huong CHC 400 m (= TS25RTD)
        td = next(x for x in diem if x["ten"] == "TS25RTD")
        p_cham = (td["lat"], td["lon"])
        gs_cham = float(a["toc_do_tiep_can"]["thr"])
        L_ab = kc_m(p_cham, tuple(D["P5_a"]))
        f20 = max(0.0, (L_ab - 20.0) / L_ab)
        p20 = (p_cham[0] + (D["P5_a"][0] - p_cham[0]) * f20,
               p_cham[1] + (D["P5_a"][1] - p_cham[1]) * f20)
        mv_a, t_a = chuoi_move(acid, t_td, [p_cham, p20], gs_cham, 50.0, 50.0,
                               decel_ms2=1.6, nhip=NHIP)
        duong_vao = [p20, tuple(D["P5_a"]), tuple(D["P5_b"]), tuple(D["P5_c"]),
                     tuple(D["P5_cho"])]
        S_b = sum(kc_m(duong_vao[i], duong_vao[i + 1])
                  for i in range(len(duong_vao) - 1))
        mv_b, t_cho = chuoi_move(acid, t_a, duong_vao, 50.0, 50.0, 0.0,
                                 decel_ms2=(50.0 * 0.514444) ** 2 / (2 * S_b),
                                 nhip=NHIP)
        for t, x in mv_a[:-1] + mv_b:
            em(t, x)
        moc[a["stt"]] = {"t_td": t_td, "t_cho_P5": t_cho, "acid": acid}
        plan["vvts"]["arr"].append({
            "callsign": acid, "callsign_goc": a["callsign_goc"],
            "type": a["aircraft_type"], "star": a["star"], "iaf": a["iaf"],
            "cua_vao": a["cua_vao"], "mach": a["mach_iaf_if"],
            "t_spawn_s": round(t0, 2), "dt_to_TS754_s": p["dt_to_TS754_s"],
            "t_TS754_s": p["t_target_TS754_s"], "t_cham_banh_s": round(t_td, 2),
            "so_diem": len(diem),
        })

    # ======================= LUONG DI VVTS (25L) ==========================
    # Khoa lien dong lay NGUYEN tu VVTS-48F (da kiem chung 20/20):
    #   DK1: vao duong CHC 25L khi duong CHC TRONG (tau DI truoc da vuot cuoi).
    #        KHONG phu thuoc tau DEN -- 25L va 25R la HAI duong CHC rieng
    #        (tach tim 367,8 m do duoc), tau vao 25L khong xung dot voi tau ha 25R.
    #   DK2: chay da sau khi ARR cung cap cham banh + 30 s.
    #   DK3: ARR cat qua 25L sau khi DEP da vuot cuoi duong CHC.
    t_ra_truoc = t_tren_chc_truoc = t_vuot_cuoi_truoc = None
    for d in dep:
        acid, i = d["callsign"], d["stt"]
        khoa = f"{d['sid']}|{d['aircraft_type']}"
        v = ch["dep"][khoa]
        diem = v["diem"]
        spd_roll = float(v["v_cat_canh_kt"])
        m = moc.get(i)
        _t, T_ra = chuoi_move(acid, 0.0, duong_lan_ra, 0,
                              float(LAN["v_thang_kt"]), 0.0, nhip=NHIP)
        _t2, T_len = chuoi_move(acid, 0.0, duong_len_chc, 0,
                                float(LAN["v_len_chc_kt"]), 0.0, nhip=NHIP)
        t_chay_da_can = (m["t_td"] + 30.0) if m else (i - 1) * 150.0
        t_muon_nhat = max(0.0, t_chay_da_can - 2 * NHIP - T_len - T_ra - 2.0)
        t_bat_dau = t_muon_nhat
        if t_tren_chc_truoc is not None:
            t_bat_dau = min(t_muon_nhat,
                            max(0.0, t_tren_chc_truoc + LE_VAO_CHO_S - T_ra))
            t_bat_dau = max(t_bat_dau, t_ra_truoc + 150.0)
        t_ra_truoc = t_bat_dau

        hdg0 = bearing(tuple(BEN["stand14"]), tuple(D["dau_N"]))
        em(t_bat_dau, f"CRE {acid},{d['aircraft_type']},{BEN['stand14'][0]},"
                      f"{BEN['stand14'][1]},{hdg0:.1f},0,0")
        mv, t_toi_cho = chuoi_move(acid, t_bat_dau + 2.0, duong_lan_ra, 0,
                                   float(LAN["v_thang_kt"]), 0.0, nhip=NHIP)
        for t, x in mv:
            em(t, x)
        em(t_toi_cho + NHIP, f"MOVE {acid},{D['S1_cho_25L'][0]},"
                             f"{D['S1_cho_25L'][1]},0,{LAN['hdg_cho_S1']},0.0")
        t_len = t_toi_cho
        if t_vuot_cuoi_truoc is not None:
            t_len = max(t_len, t_vuot_cuoi_truoc + LE_VAO_CHC_S)
        t_len += NHIP
        mv2, t_tren_chc = chuoi_move(acid, t_len, duong_len_chc, 0,
                                     float(LAN["v_len_chc_kt"]), 0.0, nhip=NHIP)
        for t, x in mv2:
            em(t, x)
        em(t_tren_chc + NHIP,
           f"MOVE {acid},{DAU_25L[0]},{DAU_25L[1]},0,{HDG_25L},0.0")
        t_roll = max(t_chay_da_can, t_tren_chc + 2 * NHIP)
        # diem roi dat: FLYOVER de tau that su qua diem trong pham vi duong CHC
        em(t_roll, f"ADDWPT {acid} FLYOVER")
        em(t_roll, f"ADDWPT {acid} {lift[0]:.7f},{lift[1]:.7f} 35 {spd_roll:.0f}")
        em(t_roll, f"ADDWPT {acid} FLYBY")
        for x in diem[1:]:          # bo diem roi dat cua chuoi, da phat o tren
            em(t_roll, f"ADDWPT {acid} {x['lat']:.7f},{x['lon']:.7f} "
                       f"{x['alt_ft']:.0f} {x['spd_kt']:.0f}")
        em(t_roll, f"LNAV {acid} ON")
        em(t_roll, f"VNAV {acid} ON")
        # Tau DUNG YEN 0 kt BAT BUOC can SPD moi lan banh. Nhung SPD dat
        # swvnavspd=False nen VNAV mat quyen quan ly toc do -> phat LAI VNAV ON
        # sau 20 s de tra quyen (bay muc 4.1, do duoc 230 kt tai 6.000 ft).
        em(t_roll, f"SPD {acid} {spd_roll:.0f}")
        em(t_roll + 20.0, f"VNAV {acid} ON")
        t_vuot_cuoi = t_roll + 62.0
        if m:
            m["t_vuot_cuoi"] = t_vuot_cuoi
        t_tren_chc_truoc, t_vuot_cuoi_truoc = t_tren_chc, t_vuot_cuoi
        plan["vvts"]["dep"].append({
            "callsign": acid, "callsign_goc": d["callsign_goc"],
            "type": d["aircraft_type"], "sid": d["sid"], "cua_ra": d["cua_ra"],
            "huong_bay": d["huong_bay"], "t_lan_ra_s": round(t_bat_dau, 2),
            "t_toi_cho_s": round(t_toi_cho, 2), "t_len_chc_s": round(t_tren_chc, 2),
            "t_chay_da_s": round(t_roll, 2),
            "t_cho_tai_S1_s": round(t_len - t_toi_cho, 2),
            "v_cat_canh_kt": spd_roll, "so_diem": len(diem),
        })

    # ---- DK3: ARR cat qua 25L -> ben 80 -> DEL (thu hoi, bay muc 4.1) -----
    for a in arr:
        m = moc.get(a["stt"])
        if not m:
            continue
        acid = m["acid"]
        t_cross = max(m.get("t_vuot_cuoi", m["t_cho_P5"]), m["t_cho_P5"]) + NHIP
        mv3, t_ben = chuoi_move(acid, t_cross, duong_cat_qua, 0,
                                float(LAN["v_thang_kt"]), 0.0, nhip=NHIP)
        for t, x in mv3:
            em(t, x)
        em(t_ben + NHIP,
           f"MOVE {acid},{BEN['stand80'][0]},{BEN['stand80'][1]},0,161.0,0.0")
        em(t_ben + NHIP + 10.0, f"DEL {acid}")
        for q in plan["vvts"]["arr"]:
            if q["callsign"] == acid:
                q["t_cat_qua_s"] = round(t_cross, 2)
                q["t_ve_ben80_s"] = round(t_ben, 2)

    n_ts = len(lenh)

    # ======================= NHAP NGUYEN NHANH VVLT =======================
    if not os.path.exists(SCN_LT):
        raise SystemExit(f"[LOI] khong thay {SCN_LT} -- chay "
                         f"_gen_vvlt_48chuyen_23R23L.py truoc")
    lenh_lt, n_bo = doc_scn_lt(SCN_LT, delta_lt)
    acid_ts = {acid_cua(x) for _, x in lenh} - {None}
    acid_lt = {acid_cua(x) for _, x in lenh_lt} - {None}
    trung = sorted(acid_ts & acid_lt)
    if trung:
        raise SystemExit(f"[LOI] {len(trung)} callsign TRUNG giua hai nhanh: {trung}")
    lenh += lenh_lt

    # ---------------------------- xuat ------------------------------------
    lenh.sort(key=lambda x: x[0])
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    if os.path.exists(OUT):
        bk = os.path.join(HERE, "Backup",
                          f"{TEN}_{datetime.now():%Y%m%d_%H%M%S}.scn")
        os.makedirs(os.path.dirname(bk), exist_ok=True)
        shutil.copy2(OUT, bk)

    t_het = max(t for t, _ in lenh)
    dong = [
        "# @meta-start",
        "# @title: TSN + Long Thanh CHAY SONG SONG — 48 chuyen moi san, CHC 25 / 23",
        "# @tags: VVTS, VVLT, C2, 25R-25L, 23R-23L, 48x2, PTB-V4.1, series-9, song-song",
        f"# @desc: Cau hinh C2 cua CONOPS V4.1 — TSN ha 25R / cat 25L, Long Thanh ha 23R / "
        f"cat 23L. 24 chuyen den moi san qua diem hoi tu (TS754 / LT754) gian cach 150 s, "
        f"24 chuyen di moi san. Nhanh TSN dung PHUONG THUC MOI (lop PTB-CONCEPT-V4 "
        f"series-9: STAR *9F, SID *9C/*9D, IAP RNP Z RWY25R).",
        f"# @desc: Chia tai nhanh TSN theo Bang 31 (luong den: TS-GA01 20 / TS-GA02 3 / "
        f"TS-GA03 1 chuyen) va Bang 12 + Bang 40 (luong di: Bac/Dong Bac 19 / Nam/Tay Nam 4 "
        f"/ Tay/Tay Bac 1) cua Thuyet minh PTB VT cum LT-TSN V4.1. VVR19 KHONG hoat dong.",
        f"# @desc: Nhanh VVLT nhap nguyen tu VVLT-48CHUYEN-LT754-23R23L.scn (da kiem chung "
        f"18/18), doi thoi gian +{delta_lt:.0f} s de hai luong den trung dinh. "
        f"Decision-support / Non-operational.",
        "# @meta-end",
        f"# {TEN} — sinh boi _gen_tsnlt_48x2.py (tat dinh, seed {r['seed']})",
    ]
    for t, x in lenh:
        dong.append(f"{in_gio(t)}>{x}")
    open(OUT, "w", encoding="utf-8", newline="\n").write("\n".join(dong) + "\n")

    plan["tong_ket"] = {
        "so_lenh": len(lenh), "so_lenh_vvts": n_ts, "so_lenh_vvlt": len(lenh_lt),
        "so_dong_cau_hinh_lt_da_bo": n_bo,
        "T_base_tsn_s": pb["T_base_s"], "T_base_lt_goc_s": T_BASE_LT_S,
        "delta_lt_s": delta_lt,
        "t_TS754_dau_s": pb["t_TS754_dau_s"], "t_TS754_cuoi_s": pb["t_TS754_cuoi_s"],
        "t_LT754_dau_s": T_BASE_LT_S + delta_lt,
        "t_LT754_cuoi_s": T_BASE_LT_S + delta_lt + 23 * 150.0,
        "t_het_s": round(t_het, 2), "t_het_phut": round(t_het / 60.0, 1),
        "so_chuyen": 96, "so_acid_vvts": len(acid_ts), "so_acid_vvlt": len(acid_lt),
    }
    json.dump(plan, open(PLAN, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    print(f"Da sinh {os.path.relpath(OUT, HERE)}")
    print(f"  {len(lenh)} lenh ({n_ts} VVTS + {len(lenh_lt)} VVLT; "
          f"bo {n_bo} dong cau hinh trung cua nhanh LT)")
    print(f"  {len(acid_ts)} ACID VVTS + {len(acid_lt)} ACID VVLT = "
          f"{len(acid_ts) + len(acid_lt)} (khong trung)")
    print(f"  TS754: {pb['t_TS754_dau_s']:.0f} -> {pb['t_TS754_cuoi_s']:.0f} s")
    print(f"  LT754: {T_BASE_LT_S + delta_lt:.0f} -> "
          f"{T_BASE_LT_S + delta_lt + 23 * 150.0:.0f} s  (delta {delta_lt:+.0f} s)")
    print(f"  Ket thuc {t_het:.0f} s = {t_het / 60:.1f} phut")
    print(f"  {os.path.getsize(OUT)} byte")


if __name__ == "__main__":
    main()
