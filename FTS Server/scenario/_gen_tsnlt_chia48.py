"""Sinh TSNLT-25-23-CHIA48.scn -- 48 LAN CHUYEN cua TSN CHIA RA HAI SAN BAY.

    33 chuyen con tai VVTS (14 ha 25R / 19 cat 25L)
  + 15 chuyen sang VVLT (10 ha 23R /  5 cat 23L)
  = 48  <- BAT BIEN quan trong nhat cua kich ban nay

KHONG phai 96. Kich ban 96 chuyen (TSNLT-25-23-48X2) duoc GIU NGUYEN.

Dau vao : tsnlt_chia48_25_23_rules.json, tsnlt_chia48_chains.json,
          TSNLT-25-23-CHIA48.probe.json,
          Kich_ban_TSN-LT_NEW/VVLT-48CHUYEN-LT754-23R23L.scn  (nhanh LT)
Dau ra  : Kich_ban_TSN-LT_NEW/TSNLT-25-23-CHIA48.scn + TSNLT-25-23-CHIA48.plan.json

NGUYEN TAC
----------
*  Moi callsign xuat hien DUNG MOT LAN -- mot lan chuyen chi khai thac tai MOT
   san bay. Vi the KHONG con hau to 'T' nhu lan 96 chuyen.
*  Moi chuyen GIU NGUYEN khe 150 s cua no trong bang 48 chuyen goc. Khe nao
   khong con chuyen thi BO TRONG -- do chinh la ket qua can do.
*  Nhanh VVTS dung bo PTB V4.1 series-9 (cau hinh C2: ha 25R, cat 25L), pha mat
   dat lay nguyen tu TSN-2CAP-25LR / VVTS-48F (da kiem chung).
*  Nhanh VVLT: LOC RA 15 callsign duoc chia ve LT va NHAP NGUYEN khoi lenh cua
   chinh chung trong VVLT-48CHUYEN-LT754-23R23L.scn (da kiem chung 18/18), chi
   DOI THOI GIAN mot luong KHONG DOI cho ca nhanh:
       DELTA_LT_S = T_base(TSN) - T_base(LT)
   Nho vay nhip noi bo cua nhanh LT giu NGUYEN TUNG GIAY. BO BOT chuyen chi lam
   THUA phan cach, khong bao gio lam thieu -- va bo kiem chung van do lai tu dau.
*  Tat dinh 100%: cung dau vao -> cung tep ra tung byte.

HAI DIEM KHAC _gen_tsnlt_48x2.py (he qua cua viec chia doi, da xu ly tuong minh)
-------------------------------------------------------------------------------
(a) 7/19 chuyen DI cua TSN KHONG con chuyen DEN cung khe (chuyen den do da ve
    LT). Lan 96 chuyen khong bao gio gap tinh huong nay nen nhanh du phong cu
    `(i-1)*150` la moc tuyet doi tu 0 s -- dung o day se cho tau chay da truoc
    ca khi san bay bat dau hoat dong. Thay bang moc CHAM BANH AO:
        T_base + (stt-1)*150 + dt_TS754_den_cham_banh_trung_binh + 30
    `dt..._trung_binh` do tu chinh mo phong (probe), KHONG phai so dat ra.
(b) Khoa DK3 cua lan 96 chuyen chi xet DUNG MOT chuyen di (chuyen cung khe).
    Sau khi chia, cap khe khong con day du nen phai soat voi MOI chuyen di: tau
    den chi duoc cat qua 25L khi KHONG co tau nao dang tren duong CHC do.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
from datetime import datetime

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _tsn48_common import (DAU_25L, HDG_25L, bearing, chuoi_move,  # noqa: E402
                           diem_theo_hdg, doc_mat_dat, in_gio, kc_m)

HERE = os.path.dirname(os.path.abspath(__file__))
TEN = "TSNLT-25-23-CHIA48"
RULES = os.path.join(HERE, "tsnlt_chia48_25_23_rules.json")
CHAINS = os.path.join(HERE, "tsnlt_chia48_chains.json")
PROBE = os.path.join(HERE, f"{TEN}.probe.json")
HVN307 = os.path.join(HERE, f"{TEN}.hvn307.json")
CALIB = os.path.join(HERE, f"{TEN}.calib.json")
SCN_LT = os.path.join(HERE, "Kich_ban_TSN-LT_NEW",
                      "VVLT-48CHUYEN-LT754-23R23L.scn")
OUT = os.path.join(HERE, "Kich_ban_TSN-LT_NEW", f"{TEN}.scn")
PLAN = os.path.join(HERE, f"{TEN}.plan.json")

T_BASE_LT_S = 960.0        # T_base cua nhanh VVLT (plan.json cua kich ban do)
GIAN_CACH_S = 150.0
CHAY_DA_M = 2222.0         # cu ly chay da 25L (VVTS-48F, da hieu chuan)
LE_VAO_CHO_S = 10.0        # le an toan truoc khi tau sau toi vi tri dung cho S1
LE_VAO_CHC_S = 10.0        # le an toan truoc khi tau sau vao duong CHC 25L
LE_CAT_QUA_S = 10.0        # le an toan truoc khi tau den cat qua 25L
LE_CAT_QUA_NHAU_S = 20.0   # le giua hai lan cat qua 25L cua hai tau DEN lien tiep
TRE_CHAY_DA_S = 30.0       # DK2 -- chay da sau khi tau den cham banh
VUOT_CUOI_CHC_S = 62.0     # tau di vuot cuoi duong CHC sau khi bat dau chay da
# DK1b -- VAO VI TRI DUNG CHO DUNG LUC, khong vao som. Tau DI chi duoc dung tren
# mat 25L khoang nay truoc khi chay da.
#
# VI SAO PHAI CO (lan chay dau 27/12 muc 27 KHONG DAT): sau khi chia, khe cua
# chuyen DI khong con lien tuc -- VJC890 o khe 1 roi nhay thang toi VJC354 o khe
# 4, cach nhau 450 s. VJC354 toi vi tri cho luc 1.872 s nhung chi duoc chay da
# luc 2.163 s (DK2), nen voi quy tac cu no DUNG TREN DUONG CHC 291 s. Trong khi
# do HVN1345 ha canh 25R luc 1.991 s va cat qua 25L luc 2.080-2.085 s -- do duoc
# 1 cap CHONG THOI GIAN tren duong CHC, dieu ma kich ban 96 chuyen (da kiem
# chung 25/25) KHONG he co (do lai bang DUNG phep do: 0 cap). Day la LOI THAT do
# viec chia doi sinh ra, khong phai loi tieu chi.
#
# Tri 25 s lay tu nhanh VVLT da kiem chung 18/18 (_gen_vvlt_48chuyen_23R23L.py,
# BIEN_TREN_CHC_S) kem nguyen van ly do: "25 s chu khong phai 10 s: voi 10 s thi
# tau roi diem cho SAU luc tau den vuot them 23R, nhin vao so lieu khong phan
# biet duoc voi 'cho tau ha canh vuot them'".
BIEN_TREN_CHC_S = 25.0
RE_GIO = re.compile(r"^(\d{2}):(\d{2}):(\d{2}(?:\.\d+)?)>(.*)$")

# Dong cau hinh toan cuc cua nhanh LT phai BO: kich ban gop phat MOT khoi duy
# nhat o 00:00:00.00 (bay muc 4.1 -- DTMULT dat sai cho se ghi de toc do mo
# phong nguoi dung chon giua chung).
BO_CAU_HINH = ("DTMULT", "CDMETHOD", "RESO", "ZONER", "ZONEDH", "DTLOOK",
               "TRAILS", "IC ", "PAN", "ZOOM")


def acid_cua(lenh):
    """ACID ma mot lenh tac dong toi, hoac None neu la lenh toan cuc."""
    t = lenh.split()
    if not t:
        return None
    if t[0].upper() in ("CRE", "MOVE", "DEL", "DELRTE", "ADDWPT", "LNAV", "VNAV",
                        "SPD", "ALT", "HDG", "DEST", "ORIG"):
        rest = lenh[len(t[0]):].strip()
        return rest.split(",")[0].split()[0] if rest else None
    return None


def doc_scn_lt(path, giu: set[str], delta_s: float):
    """Doc .scn nhanh LT -> [(t, lenh)] CHI cua cac ACID trong `giu`, da doi
    thoi gian +delta_s.

    Tra ve (lenh, thong_ke). `thong_ke` ghi ro da bo bao nhieu dong cau hinh,
    bao nhieu dong cua cac chuyen KHONG duoc chia ve LT, va ACID nao da gap --
    de bo kiem chung doi chieu duoc.
    """
    ra, n_cau_hinh, n_bo_chuyen, gap = [], 0, 0, set()
    for d in open(path, encoding="utf-8"):
        d = d.rstrip("\n")
        if not d.strip() or d.lstrip().startswith("#"):
            continue
        m = RE_GIO.match(d.strip())
        if not m:
            raise SystemExit(f"[LOI] dong khong doc duoc trong {path}: {d[:80]}")
        t = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
        lenh = m.group(4).strip()
        if lenh.upper().startswith(BO_CAU_HINH):
            n_cau_hinh += 1
            continue
        a = acid_cua(lenh)
        if a is None:
            raise SystemExit(f"[LOI] lenh khong gan duoc ACID: {lenh[:80]}")
        if a not in giu:
            n_bo_chuyen += 1
            continue
        gap.add(a)
        ra.append((t + delta_s, lenh))
    thieu = sorted(giu - gap)
    if thieu:
        raise SystemExit(f"[LOI] {len(thieu)} callsign khong co trong "
                         f"{os.path.basename(path)}: {thieu}")
    return ra, {"so_dong_cau_hinh_da_bo": n_cau_hinh,
                "so_dong_chuyen_khong_ve_LT_da_bo": n_bo_chuyen,
                "so_acid": len(gap)}


def keo_dai_hvn307(lenh_lt, hieu_chinh_s=0.0):
    """Tha HVN307 tai diem vao STAR AGSIS thay vi ngay tai LT754.

    Trong .scn nhanh LT, HVN307 (cap 1) duoc tha NGAY TAI LT754 o 3.000 ft, chi
    cach nguong 23R 10,5 NM -- 23 chuyen den con lai duoc tha o 30,6-140,0 NM.
    Truong `diem_tha_arr` cua VVLT-48CHUYEN-LT754-23R23L.plan.json ghi ro: HVN307
    = "LT754", HVN409/VJC863 (cung AGSIS 9P / Transition TEGAR) = "AGSIS". Do la
    HE QUA CO Y cua T_base nhanh LT: cap 1 phai qua LT754 luc 960 s ma bay tu
    AGSIS het 1.251,32 s, nen tha tai AGSIS se can t_spawn AM.

    Kich ban gop thi khac: nhanh LT da duoc doi mot luong khong doi nen HVN307
    qua LT754 muon hon, DU cho de tha tai AGSIS. Ham nay chi doi KHOI LENH TREN
    KHONG cua rieng HVN307; moi lenh mat dat cua no va toan bo 14 chuyen LT con
    lai KHONG he bi dung toi -- dung quyet dinh "chi sua HVN307" (28/12/2026).

    Thoi diem qua LT754 duoc GIU NGUYEN TUNG PHAN NGHIN GIAY, nen pha mat dat,
    cac khoa lien dong DK1-DK5 va moi phep do phan cach cua nhanh LT van y nguyen.
    """
    h = json.load(open(HVN307, encoding="utf-8"))
    acid = h["callsign"]
    dt = float(h["dt_AGSIS_den_LT754_s"])
    diem = h["lo_trinh_day_du"]

    cu = [(t, c) for t, c in lenh_lt if acid_cua(c) == acid]
    if not cu:
        raise SystemExit(f"[LOI] khong thay lenh nao cua {acid} trong nhanh LT")
    tren_khong = [(t, c) for t, c in cu
                  if c.upper().startswith(("CRE ", "ADDWPT ", "LNAV ", "VNAV "))]
    if not tren_khong:
        raise SystemExit(f"[LOI] {acid} khong co khoi lenh tren khong")
    t_lt754 = min(t for t, _ in tren_khong)      # tha NGAY TAI LT754 -> t = t_qua
    t_spawn = t_lt754 - dt + hieu_chinh_s        # + hieu chuan buoc 4/7
    if t_spawn < 0.0:
        raise SystemExit(
            f"[LOI] keo dai {acid} can t_spawn = {t_spawn:.2f} s (AM). Qua LT754 luc "
            f"{t_lt754:.2f} s, bay tu AGSIS het {dt:.2f} s. Phai tang T_base cua "
            f"nhanh TSN hoac giu nguyen cach tha tai LT754.")

    d0, d1 = diem[0], diem[1]
    hdg = bearing((d0["lat"], d0["lon"]), (d1["lat"], d1["lon"]))
    moi = [(t_spawn, f"CRE {acid},{h['aircraft_type']},{d0['lat']:.7f},"
                     f"{d0['lon']:.7f},{hdg:.1f},{d0['alt_ft']:.0f},"
                     f"{d0['spd_kt']:.0f}")]
    for x in diem[1:]:
        moi.append((t_spawn + 1.0, f"ADDWPT {acid} {x['lat']:.7f},{x['lon']:.7f} "
                                   f"{x['alt_ft']:.0f} {x['spd_kt']:.0f}"))
    moi.append((t_spawn + 1.0, f"LNAV {acid} ON"))
    moi.append((t_spawn + 1.0, f"VNAV {acid} ON"))

    giu = [(t, c) for t, c in lenh_lt if (t, c) not in set(tren_khong)]
    return giu + moi, {
        "callsign": acid, "t_qua_LT754_s": round(t_lt754, 2),
        "dt_AGSIS_den_LT754_s": dt, "t_spawn_moi_s": round(t_spawn, 2),
        "hieu_chinh_buoc_4_s": round(hieu_chinh_s, 3),
        "so_lenh_tren_khong_cu": len(tren_khong), "so_lenh_tren_khong_moi": len(moi),
        "cao_do_tha_cu_ft": 3000.0, "cao_do_tha_moi_ft": d0["alt_ft"],
        "nguon_dt": os.path.basename(HVN307),
    }


def main():
    r = json.load(open(RULES, encoding="utf-8"))
    ch = json.load(open(CHAINS, encoding="utf-8"))
    pb = json.load(open(PROBE, encoding="utf-8"))

    arr = sorted([c for c in r["chuyen_bay_vvts"] if c["loai"] == "ARR"],
                 key=lambda x: x["stt"])
    dep = sorted([c for c in r["chuyen_bay_vvts"] if c["loai"] == "DEP"],
                 key=lambda x: x["stt"])
    lt_giu = {c["callsign"] for c in r["chuyen_bay_vvlt"]}
    tong = len(arr) + len(dep) + len(lt_giu)
    if tong != 48:
        raise SystemExit(f"[LOI] TONG LAN CHUYEN = {tong}, phai la 48 "
                         f"(TSN {len(arr)}+{len(dep)}, LT {len(lt_giu)})")

    T_base = float(pb["T_base_s"])
    # Moc cham banh TRUNG BINH (TS25RTD), dung cho khe KHONG con chuyen den.
    # Cung ly do voi `t_td`: phai la moc CHAM BANH, khong phai moc NGUONG.
    dt_thr_tb = float(pb["dt_TS754_den_cham_banh_trung_binh_s"])
    # Hieu chuan buoc 4/7: sai lech con lai giua moc cham banh DU BAO (do tu probe
    # chay RIENG LE) va moc THUC TE trong kich ban day du. Tep calib do tren chinh
    # vet mo phong cua lan sinh truoc; chua co thi coi nhu 0 (lan sinh dau tien).
    hc = {}
    if os.path.exists(CALIB):
        cb = json.load(open(CALIB, encoding="utf-8"))
        hc = {a: float(x["cong_them_s"]) for a, x in cb["hieu_chinh"].items()}
    delta_lt = T_base - T_BASE_LT_S

    lenh: list[tuple[float, str]] = []
    plan = {
        "ten": TEN,
        "buoc": "3/7 -- bo sinh (generator)",
        "tong_lan_chuyen": 48,
        "vvts": {"arr": [], "dep": []},
        "vvlt": {"nguon": os.path.basename(SCN_LT), "delta_s": delta_lt,
                 "callsign": sorted(lt_giu)},
    }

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
        # Moc nay phai la thoi diem tau bay qua DUNG TS25RTD -- diem ma chuoi
        # MOVE lay lam goc. Truoc 28/12/2026 o day dung `dt_TS754_den_nguong_s`
        # (thoi diem qua NGUONG 25R), trong khi MOVE dau tien lai dat tau tai
        # TS25RTD cach nguong 400 m: chenh lech ay bien thanh mot BUOC NHAY
        # vi tri 523-579 m o 65-75 ft cho CA 14 chuyen den TSN.
        t_td = (p["t_target_TS754_s"] + p["do_kiem"]["dt_TS754_den_cham_banh_s"]
                + hc.get(acid, 0.0))
        em(t_td, f"DELRTE {acid}")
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
            "callsign": acid, "stt_khe_goc": a["stt"],
            "type": a["aircraft_type"], "star": a["star"], "iaf": a["iaf"],
            "cua_vao": a["cua_vao"], "mach": a["mach_iaf_if"],
            "can_cu_phan_chia": a["can_cu_phan_chia"],
            "t_spawn_s": round(t0, 2), "dt_to_TS754_s": p["dt_to_TS754_s"],
            "t_TS754_s": p["t_target_TS754_s"], "t_cham_banh_s": round(t_td, 2),
            "so_diem": len(diem),
        })

    # ======================= LUONG DI VVTS (25L) ==========================
    # DK1: vao duong CHC 25L khi duong CHC TRONG (tau DI truoc da vuot cuoi).
    #      KHONG phu thuoc tau DEN -- 25L va 25R la HAI duong CHC rieng (tach
    #      tim 367,8 m do duoc).
    # DK2: chay da sau khi tau DEN cung khe cham banh + 30 s; khe khong con tau
    #      den thi dung MOC CHAM BANH AO (xem docstring).
    t_ra_truoc = t_tren_chc_truoc = t_vuot_cuoi_truoc = None
    chiem_chc: list[tuple[float, float, str]] = []   # (t_roll, t_vuot_cuoi, acid)
    for d in dep:
        acid, i = d["callsign"], d["stt"]
        khoa = f"{d['sid']}|{d['aircraft_type']}"
        v = ch["dep"][khoa]
        diem = v["diem"]
        spd_roll = float(v["v_cat_canh_kt"])
        m = moc.get(i)
        if m:
            t_chay_da_can = m["t_td"] + TRE_CHAY_DA_S
            nguon_moc = f"DK2 — 30 s sau khi {m['acid']} chạm bánh"
        else:
            t_chay_da_can = (T_base + (i - 1) * GIAN_CACH_S + dt_thr_tb
                             + TRE_CHAY_DA_S)
            nguon_moc = ("mốc chạm bánh ẢO — khe này không còn chuyến đến "
                         "(đã chia sang Long Thành)")
        _t, T_ra = chuoi_move(acid, 0.0, duong_lan_ra, 0,
                              float(LAN["v_thang_kt"]), 0.0, nhip=NHIP)
        _t2, T_len = chuoi_move(acid, 0.0, duong_len_chc, 0,
                                float(LAN["v_len_chc_kt"]), 0.0, nhip=NHIP)
        t_muon_nhat = max(0.0, t_chay_da_can - 2 * NHIP - T_len - T_ra - 2.0)
        t_bat_dau = t_muon_nhat
        if t_tren_chc_truoc is not None:
            t_bat_dau = min(t_muon_nhat,
                            max(0.0, t_tren_chc_truoc + LE_VAO_CHO_S - T_ra))
            t_bat_dau = max(t_bat_dau, t_ra_truoc + GIAN_CACH_S)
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
        # DK1b: vao duong CHC DUNG LUC -- cham nhat trong hai moc "duong CHC da
        # trong" va "truoc khi chay da BIEN_TREN_CHC_S giay". Khong vao som de
        # khong chiem duong CHC khi chua co huan lenh cat canh.
        t_len = max(t_len, t_chay_da_can - BIEN_TREN_CHC_S - T_len)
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
        t_vuot_cuoi = t_roll + VUOT_CUOI_CHC_S
        # Cua so CHIEM duong CHC tinh tu luc VAO VI TRI DUNG CHO (t_tren_chc),
        # KHONG phai tu luc chay da: tau dung cho tren mat duong van la tau DANG
        # CHIEM duong CHC.
        chiem_chc.append((t_tren_chc, t_vuot_cuoi, acid))
        t_tren_chc_truoc, t_vuot_cuoi_truoc = t_tren_chc, t_vuot_cuoi
        plan["vvts"]["dep"].append({
            "callsign": acid, "stt_khe_goc": i,
            "type": d["aircraft_type"], "sid": d["sid"], "cua_ra": d["cua_ra"],
            "huong_bay": d["huong_bay"],
            "can_cu_phan_chia": d["can_cu_phan_chia"],
            "nguon_moc_chay_da": nguon_moc,
            "t_lan_ra_s": round(t_bat_dau, 2),
            "t_toi_cho_s": round(t_toi_cho, 2),
            "t_len_chc_s": round(t_tren_chc, 2),
            "t_chay_da_s": round(t_roll, 2),
            "t_vuot_cuoi_chc_s": round(t_vuot_cuoi, 2),
            "t_cho_tai_S1_s": round(t_len - t_toi_cho, 2),
            "v_cat_canh_kt": spd_roll, "so_diem": len(diem),
        })

    # ---- DK3: tau DEN cat qua 25L -> ben 80 -> DEL (thu hoi, bay muc 4.1) --
    # Soat voi MOI chuyen di, khong chi chuyen cung khe: sau khi chia, cap khe
    # khong con day du nen quy tac cu cua lan 96 chuyen khong con du.
    chiem_chc.sort()
    t_cross_truoc = None
    for a in sorted(arr, key=lambda x: moc[x["stt"]]["t_cho_P5"]):
        m = moc[a["stt"]]
        acid = m["acid"]
        t_cross = m["t_cho_P5"] + NHIP
        if t_cross_truoc is not None:          # hai tau DEN khong cat qua cung luc
            t_cross = max(t_cross, t_cross_truoc + LE_CAT_QUA_NHAU_S)
        day = []
        # MOT luot tien duy nhat: `chiem_chc` da sap theo moc vao vi tri cho tang
        # dan va `t_cross` chi tang, nen moi cua so bi chan duoc xu ly dung mot
        # lan. KHONG dung vong `while` lap lai: sau khi day t_cross = t_vuot + le
        # thi chinh cua so do VAN khop neu bien tren lay dau '<=' -> lap vo han
        # (da mac phai 27/12). Bien tren dung '<' chat.
        for t_vao, t_vuot, cs_dep in chiem_chc:
            if t_vao - LE_CAT_QUA_S <= t_cross < t_vuot + LE_CAT_QUA_S:
                t_cross = t_vuot + LE_CAT_QUA_S
                day.append(cs_dep)
        t_cross_truoc = t_cross
        mv3, t_ben = chuoi_move(acid, t_cross, duong_cat_qua, 0,
                                float(LAN["v_thang_kt"]), 0.0, nhip=NHIP)
        for t, x in mv3:
            em(t, x)
        em(t_ben + NHIP,
           f"MOVE {acid},{BEN['stand80'][0]},{BEN['stand80'][1]},0,161.0,0.0")
        em(t_ben + NHIP + 10.0, f"DEL {acid}")
        for q in plan["vvts"]["arr"]:
            if q["callsign"] == acid:
                q["t_cho_P5_s"] = round(m["t_cho_P5"], 2)
                q["t_cat_qua_s"] = round(t_cross, 2)
                q["t_ve_ben80_s"] = round(t_ben, 2)
                q["day_cat_qua_vi_tau_di"] = day

    n_ts = len(lenh)
    acid_ts = {acid_cua(x) for _, x in lenh} - {None}

    # ======================= NHAP NGUYEN NHANH VVLT =======================
    if not os.path.exists(SCN_LT):
        raise SystemExit(f"[LOI] khong thay {SCN_LT}")
    lenh_lt, tk_lt = doc_scn_lt(SCN_LT, lt_giu, delta_lt)
    lenh_lt, tk_307 = keo_dai_hvn307(lenh_lt, hc.get("HVN307", 0.0))
    acid_lt = {acid_cua(x) for _, x in lenh_lt} - {None}
    trung = sorted(acid_ts & acid_lt)
    if trung:
        raise SystemExit(f"[LOI] {len(trung)} callsign TRUNG giua hai nhanh: {trung}")
    if min(t for t, _ in lenh_lt) < 0.0:
        raise SystemExit(f"[LOI] nhanh LT co lenh o thoi diem AM sau khi doi "
                         f"{delta_lt:+.0f} s")
    lenh += lenh_lt

    if len(acid_ts) + len(acid_lt) != 48:
        raise SystemExit(f"[LOI] {len(acid_ts)} + {len(acid_lt)} ACID != 48")

    # ---------------------------- xuat ------------------------------------
    lenh.sort(key=lambda x: x[0])
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    if os.path.exists(OUT):
        bk = os.path.join(HERE, "Backup",
                          f"{TEN}_{datetime.now():%Y%m%d_%H%M%S}.scn")
        os.makedirs(os.path.dirname(bk), exist_ok=True)
        shutil.copy2(OUT, bk)

    pc = r["phan_chia_48"]
    t_het = max(t for t, _ in lenh)
    dong = [
        "# @meta-start",
        "# @title: CHIA 48 lan chuyen cua Tan Son Nhat ra HAI san bay — TSN 25R/25L + Long Thanh 23R/23L",
        "# @tags: VVTS, VVLT, C2, 25R-25L, 23R-23L, chia-48, PTB-V4.1, series-9, phan-chia-LT",
        f"# @desc: 48 LAN CHUYEN hien huu cua TSN duoc CHIA ra hai san bay sau khi Long "
        f"Thanh vao khai thac: {pc['con_tai_TSN']} con tai VVTS "
        f"({pc['theo_loai']['ARR']['TSN']} den / {pc['theo_loai']['DEP']['TSN']} di) va "
        f"{pc['chuyen_sang_LT']} chuyen sang VVLT "
        f"({pc['theo_loai']['ARR']['LT']} den / {pc['theo_loai']['DEP']['LT']} di). "
        f"TONG VAN LA 48 — khong phai 96. Cau hinh C2: TSN ha 25R / cat 25L, Long Thanh "
        f"ha 23R / cat 23L.",
        f"# @desc: Quy tac phan chia: Thuyet minh PTB VT cum LT-TSN V4.1 muc 5.6.2 — noi "
        f"dia giu tai TSN; quoc te hang nuoc ngoai sang LT; quoc te hang Viet Nam sang LT "
        f"tru chang duoi 1.000 km. 39/48 chuyen xac dinh bang du lieu ke hoach bay that; "
        f"9 chuyen thieu O/D phan loai theo QUY UOC QUOC TICH HANG do nguoi dung duyet "
        f"(can_xac_nhan: true). Ket qua LT nhan {pc['pct_LT']:.1f}% so lan chuyen.",
        f"# @desc: Nhanh TSN dung PHUONG THUC MOI (lop PTB-CONCEPT-V4 series-9: STAR *9F, "
        f"SID *9C/*9D, IAP RNP Z RWY25R), chia tai theo Bang 31 / Bang 12 + Bang 40. Nhanh "
        f"VVLT nhap nguyen tu VVLT-48CHUYEN-LT754-23R23L.scn (da kiem chung 18/18), doi "
        f"thoi gian {delta_lt:+.0f} s; chuyen ve LT bay phuong thuc VVLT theo huong — bon "
        f"chuyen tu Singapore vao cua LT-GA03 AKVUK. VVR19 KHONG hoat dong. "
        f"Decision-support / Non-operational.",
        "# @meta-end",
        f"# {TEN} — sinh boi _gen_tsnlt_chia48.py (tat dinh, seed {r['seed']})",
    ]
    for t, x in lenh:
        dong.append(f"{in_gio(t)}>{x}")
    open(OUT, "w", encoding="utf-8", newline="\n").write("\n".join(dong) + "\n")

    stt_arr = [a["stt"] for a in arr]
    stt_dep = [d["stt"] for d in dep]
    plan["tong_ket"] = {
        "tong_lan_chuyen": 48,
        "con_tai_TSN": len(arr) + len(dep), "chuyen_sang_LT": len(lt_giu),
        "pct_LT": round(len(lt_giu) / 48 * 100, 2),
        "so_lenh": len(lenh), "so_lenh_vvts": n_ts, "so_lenh_vvlt": len(lenh_lt),
        **{f"vvlt_{k}": v for k, v in tk_lt.items()},
        "vvlt_hvn307_keo_dai_toi_AGSIS": tk_307,
        "T_base_tsn_s": T_base, "T_base_lt_goc_s": T_BASE_LT_S,
        "delta_lt_s": delta_lt,
        "dt_TS754_den_cham_banh_trung_binh_s": dt_thr_tb,
        "khe_den_TSN": stt_arr, "khe_di_TSN": stt_dep,
        "t_TS754_dau_s": pb["t_TS754_dau_s"], "t_TS754_cuoi_s": pb["t_TS754_cuoi_s"],
        "t_het_s": round(t_het, 2), "t_het_phut": round(t_het / 60.0, 1),
        "so_acid_vvts": len(acid_ts), "so_acid_vvlt": len(acid_lt),
    }
    json.dump(plan, open(PLAN, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    print(f"Da sinh {os.path.relpath(OUT, HERE)}")
    print(f"  TONG {len(acid_ts) + len(acid_lt)} LAN CHUYEN = "
          f"{len(acid_ts)} VVTS + {len(acid_lt)} VVLT "
          f"(LT chiem {len(lt_giu) / 48 * 100:.1f}%)")
    print(f"  {len(lenh)} lenh ({n_ts} VVTS + {len(lenh_lt)} VVLT); bo "
          f"{tk_lt['so_dong_cau_hinh_da_bo']} dong cau hinh + "
          f"{tk_lt['so_dong_chuyen_khong_ve_LT_da_bo']} dong cua 33 chuyen "
          f"khong ve LT")
    print(f"  TS754: khe {min(stt_arr)} o {pb['t_TS754_dau_s']:.0f} s -> khe "
          f"{max(stt_arr)} o {pb['t_TS754_cuoi_s']:.0f} s")
    print(f"  LT754: delta {delta_lt:+.0f} s (T_base TSN {T_base:.0f} - LT "
          f"{T_BASE_LT_S:.0f})")
    print(f"  Ket thuc {t_het:.0f} s = {t_het / 60:.1f} phut")
    print(f"  {os.path.getsize(OUT)} byte")
    day = {q["callsign"]: q["day_cat_qua_vi_tau_di"]
           for q in plan["vvts"]["arr"] if q.get("day_cat_qua_vi_tau_di")}
    print(f"  DK3 day moc cat qua 25L: {day if day else 'khong chuyen nao'}")


if __name__ == "__main__":
    main()
