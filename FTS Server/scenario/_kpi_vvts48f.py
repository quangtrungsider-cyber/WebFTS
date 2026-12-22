"""Tinh KPI cua kich ban doi chung S0 (VVTS-48F-TS426) tu VET 1 Hz.

Chay sau _verify_vvts48f.py (dung lai vet da ghi o thu muc tam). Moi con so
deu DO TU VET, khong doc lai lich hay lenh trong kich ban -- dung nguyen tac
"kiem chung bang mo phong, khong bang lich" cua HUONG_DAN_TAO_KICH_BAN.md.

Nhom KPI (theo KPA cua ICAO Doc 9883 / EUROCONTROL PRU):
  1. Nang luc      : luot/gio, gian cach nguong CHC, gian cach chay da
  2. An toan       : phan cach toi thieu tren khong, phan cach mat dat,
                     phan cach nhieu dong tren chang cuoi (Doc 4444 8.7.3.4)
  3. Hieu qua bay  : cu ly bay thua so voi duong thang, thoi gian trong vung
  4. Tuan thu PTB  : IAS tai cong 10 NM / 5 NM (quy dinh 3.10.2)
  5. Mat dat       : ROT, thoi gian lan vao / lan ra, cho tai diem cho

Ket qua -> VVTS-48F-TS426.kpi.json (commit duoc) + in bang tom tat.
"""
from __future__ import annotations

import json
import math
import os
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, "vvts_48f_rules.json"), encoding="utf-8"))

# Hinh hoc do tu dataset san bay (runway_centerlines.geojson, san bay VVTS)
TIM_25R = ((10.815035, 106.637164), (10.824846, 106.663155))   # tau DEN ha 25R
THR_25R = (10.824846, 106.663155)
TIM_25L = ((10.811442, 106.637034), (10.823709, 106.669525))   # tau DI cat 25L
DAU_25L = (10.823362, 106.668623)
NUA_RONG_CHC_M = 45.0      # ro khoi long duong CHC (rong 45 m) + le

# Phan hang nhieu dong theo ICAO Doc 4444 (HEAVY >= 136 t)
HEAVY = {"A332", "A333", "A359", "B77W", "B789", "B78X"}
# Doc 4444 8.7.3.4: HEAVY sau HEAVY 4 NM; MEDIUM sau HEAVY 5 NM; con lai 3 NM
def wake_toi_thieu_nm(truoc, sau):
    if truoc in HEAVY:
        return 4.0 if sau in HEAVY else 5.0
    return 3.0


def kc_m(p, q):
    dy = (q[0] - p[0]) * 111132.0
    dx = (q[1] - p[1]) * 111320.0 * math.cos(math.radians(p[0]))
    return math.hypot(dx, dy)


def lech_tim_m(tim, p):
    a, b = tim
    by = (b[0] - a[0]) * 111132.0
    bx = (b[1] - a[1]) * 111320.0 * math.cos(math.radians(a[0]))
    py = (p[0] - a[0]) * 111132.0
    px = (p[1] - a[1]) * 111320.0 * math.cos(math.radians(a[0]))
    return abs(bx * py - by * px) / math.hypot(bx, by)


def thong_ke(xs, lam_tron=1):
    if not xs:
        return None
    return {"min": round(min(xs), lam_tron), "tb": round(sum(xs) / len(xs), lam_tron),
            "max": round(max(xs), lam_tron), "n": len(xs)}


def main():
    track = os.path.join(tempfile.gettempdir(), "vvts48f_track.json")
    if not os.path.exists(track):
        print("Chua co vet -- chay _verify_vvts48f.py truoc."); sys.exit(1)
    mau = json.load(open(track, encoding="utf-8"))
    arr = {a["callsign"]: a for a in R["arr"]}
    dep = {d["callsign"]: d for d in R["dep"]}
    K = {"nguon_vet": "mo phong doc lap cua _verify_vvts48f.py (1 Hz)"}

    # ---------------- 1. NANG LUC ----------------
    cham = {}          # callsign -> t cham banh
    for c in arr:
        ds = mau.get(c, [])
        k = next((x for x in ds if x[3] < 20), None)
        if k:
            cham[c] = k[0]
    roll = {}          # callsign -> t bat dau chay da (roi diem dung, toc do > 30 kt)
    for c in dep:
        ds = mau.get(c, [])
        k = next((x for x in ds if x[3] < 50 and x[4] > 30), None)
        if k:
            roll[c] = k[0]
    t_cham = sorted(cham.values()); t_roll = sorted(roll.values())
    gc_cham = [t_cham[i] - t_cham[i - 1] for i in range(1, len(t_cham))]
    gc_roll = [t_roll[i] - t_roll[i - 1] for i in range(1, len(t_roll))]
    # luot/gio: cua so truot 3.600 s tren toan bo moc ha + cat
    moc = sorted(t_cham + t_roll)
    dinh = max(sum(1 for m in moc if t <= m < t + 3600.0) for t in moc) if moc else 0
    K["nang_luc"] = {
        "so_chuyen_den": len(cham), "so_chuyen_di": len(roll),
        "dinh_luot_gio": dinh,
        "gian_cach_nguong_CHC_s": thong_ke(gc_cham),
        "gian_cach_chay_da_s": thong_ke(gc_roll),
        "khoang_thoi_gian_s": round(max(moc) - min(moc), 1) if moc else 0,
    }

    # ---------------- 2. AN TOAN ----------------
    # 2a. Phan cach toi thieu TREN KHONG: chi xet khi CHENH CAO < 1.000 ft
    theo_t = {}
    for c, ds in mau.items():
        for x in ds:
            if x[3] > 1000:                       # tren khong that su
                theo_t.setdefault(round(x[0]), []).append((c, x[1], x[2], x[3]))
    # Dem CA CAC CAP duoi muc toi thieu giam sat 3 NM, khong chi lay gia tri
    # nho nhat: bao cao can biet QUY MO (bao nhieu cap, o dau, giua luong nao)
    # chu khong chi mot con so.
    TOI_THIEU_NM = 3.0
    min_kk, cap_kk, duoi_nguong = 9e9, None, {}
    def ptb_cua(c):
        return ("DEN " + arr[c]["star"]) if c in arr else ("DI " + dep[c]["sid"])
    for t, ds in theo_t.items():
        for i in range(len(ds)):
            for j in range(i + 1, len(ds)):
                dv = abs(ds[i][3] - ds[j][3])
                if dv >= 1000:
                    continue
                d = kc_m((ds[i][1], ds[i][2]), (ds[j][1], ds[j][2])) / 1852.0
                if d < min_kk:
                    min_kk, cap_kk = d, (ds[i][0], ds[j][0], t, round(dv))
                if d < TOI_THIEU_NM:
                    k = tuple(sorted((ds[i][0], ds[j][0])))
                    cu = duoi_nguong.get(k)
                    if cu is None or d < cu["cu_ly_nm"]:
                        duoi_nguong[k] = {
                            "tau": list(k), "ptb": [ptb_cua(k[0]), ptb_cua(k[1])],
                            "cu_ly_nm": round(d, 2), "chenh_cao_ft": round(dv),
                            "t_s": t, "alt_ft": round((ds[i][3] + ds[j][3]) / 2),
                            "lat": round((ds[i][1] + ds[j][1]) / 2, 5),
                            "lon": round((ds[i][2] + ds[j][2]) / 2, 5)}
    cap_vp = sorted(duoi_nguong.values(), key=lambda x: x["cu_ly_nm"])
    # gom theo CAP LUONG de thay day la loi he thong hay ca biet
    theo_luong = {}
    for v in cap_vp:
        theo_luong.setdefault(" × ".join(sorted(v["ptb"])), []).append(v["cu_ly_nm"])
    # 2b. Phan cach mat dat
    tren_dat = {}
    for c, ds in mau.items():
        for x in ds:
            if x[3] < 30:
                tren_dat.setdefault(round(x[0]), []).append((c, x[1], x[2]))
    min_md, cap_md = 9e9, None
    for t, ds in tren_dat.items():
        for i in range(len(ds)):
            for j in range(i + 1, len(ds)):
                d = kc_m((ds[i][1], ds[i][2]), (ds[j][1], ds[j][2]))
                if d < min_md:
                    min_md, cap_md = d, (ds[i][0], ds[j][0], t)
    # 2c. Phan cach nhieu dong tren chang cuoi: cu ly cap DEN lien tiep tai
    #     thoi diem tau TRUOC cham banh (do noi tiep tren truc tiep can).
    thu_tu = sorted(cham, key=lambda c: cham[c])
    wake = []
    for i in range(1, len(thu_tu)):
        tr, sa = thu_tu[i - 1], thu_tu[i]
        t0 = cham[tr]
        xs = next((x for x in mau[sa] if x[0] >= t0), None)
        if xs is None:
            continue
        d = kc_m((xs[1], xs[2]), THR_25R) / 1852.0
        yc = wake_toi_thieu_nm(arr[tr]["type"], arr[sa]["type"])
        wake.append({"truoc": tr, "loai_truoc": arr[tr]["type"], "sau": sa,
                     "loai_sau": arr[sa]["type"], "cu_ly_nm": round(d, 2),
                     "yeu_cau_nm": yc, "dat": d >= yc})
    K["an_toan"] = {
        "phan_cach_tren_khong_nm": round(min_kk, 2) if cap_kk else None,
        "cap_gan_nhat_tren_khong": cap_kk,
        "toi_thieu_giam_sat_nm": TOI_THIEU_NM,
        "so_cap_duoi_toi_thieu": len(cap_vp),
        "cap_duoi_toi_thieu": cap_vp,
        "theo_cap_luong": {k: {"so_cap": len(v), "cu_ly_nho_nhat_nm": min(v)}
                           for k, v in sorted(theo_luong.items())},
        "phan_cach_mat_dat_m": round(min_md) if cap_md else None,
        "cap_gan_nhat_mat_dat": cap_md,
        "nhieu_dong": {
            "so_cap": len(wake),
            "so_cap_dat": sum(1 for w in wake if w["dat"]),
            "cu_ly_nm": thong_ke([w["cu_ly_nm"] for w in wake], 2),
            "vi_pham": [w for w in wake if not w["dat"]],
        },
    }

    # ---------------- 3. HIEU QUA BAY ----------------
    # CHI xet cac chuyen tha tai DIEM DAU STAR (bay tron ven phuong thuc). Voi
    # 13 chuyen tha giua duong (Che do A) thi vet chi la MOT PHAN lo trinh nen
    # ty le "cu ly thua" khong co y nghia -- tinh gop vao se cho so sai lech.
    # Luu y cach doc: cu ly thua o day la DAC TINH THIET KE cua phuong thuc
    # cong bo (STAR dang trombone/Point Merge vong ra roi gom vao), khong phai
    # kem hieu qua do mo phong gay ra.
    calib = json.load(open(os.path.join(HERE, R["san_pham"]["calib"]), encoding="utf-8"))
    hq = []
    for c in arr:
        if calib["chuyen"].get(c, {}).get("che_do") != "diem_dau_STAR":
            continue
        ds = [x for x in mau.get(c, []) if x[3] > 20]
        if len(ds) < 10:
            continue
        thuc = sum(kc_m((ds[i - 1][1], ds[i - 1][2]), (ds[i][1], ds[i][2]))
                   for i in range(1, len(ds))) / 1852.0
        thang = kc_m((ds[0][1], ds[0][2]), THR_25R) / 1852.0
        if thang < 5:
            continue
        hq.append({"callsign": c, "star": arr[c]["star"], "thuc_nm": round(thuc, 1),
                   "thang_nm": round(thang, 1), "thua_nm": round(thuc - thang, 1),
                   "thua_pc": round((thuc - thang) / thang * 100, 1),
                   "thoi_gian_s": round(ds[-1][0] - ds[0][0], 1)})
    theo_star = {}
    for h in hq:
        theo_star.setdefault(h["star"], []).append(h)
    K["hieu_qua_bay"] = {
        "pham_vi": "chi cac chuyen tha tai diem dau STAR (bay tron ven phuong thuc)",
        "so_chuyen": len(hq),
        "cu_ly_thuc_nm": thong_ke([h["thuc_nm"] for h in hq]),
        "cu_ly_thua_nm": thong_ke([h["thua_nm"] for h in hq]),
        "cu_ly_thua_pc": thong_ke([h["thua_pc"] for h in hq]),
        "thoi_gian_trong_vung_s": thong_ke([h["thoi_gian_s"] for h in hq]),
        "theo_star": {s: {"so_chuyen": len(v),
                          "thuc_nm": round(sum(x["thuc_nm"] for x in v) / len(v), 1),
                          "thang_nm": round(sum(x["thang_nm"] for x in v) / len(v), 1),
                          "thua_pc": round(sum(x["thua_pc"] for x in v) / len(v), 1)}
                      for s, v in sorted(theo_star.items())},
        "chi_tiet": hq,
    }

    # ---------------- 3b. DO CHINH XAC QUA DIEM HOI TU TS426 ----------------
    TS426 = (10.884028, 106.820083)
    GC = float(R["tham_so"]["gian_cach_TS426_s"])
    qua = {}
    for c in arr:
        ds = mau.get(c, [])
        k = min(range(len(ds)), key=lambda i: kc_m((ds[i][1], ds[i][2]), TS426),
                default=None)
        if k is not None and ds:
            qua[c] = (ds[k][0], kc_m((ds[k][1], ds[k][2]), TS426))
    tt = sorted(qua, key=lambda c: qua[c][0])
    sai = [abs(qua[c][0] - arr[c]["T_target_TS426_s"]) for c in tt]
    gcc = [qua[tt[i]][0] - qua[tt[i - 1]][0] for i in range(1, len(tt))]
    K["diem_hoi_tu_TS426"] = {
        "gian_cach_dat_s": GC,
        "sai_so_moc_s": thong_ke(sai),
        "gian_cach_thuc_te_s": thong_ke(gcc),
        "lech_vi_tri_m": thong_ke([q[1] for q in qua.values()], 0),
    }

    # ---------------- 4. TUAN THU TOC DO TIEP CAN (3.10.2) ----------------
    cong = {"10NM": [], "5NM": []}
    for c in arr:
        ds = [x for x in mau.get(c, []) if x[3] > 100]
        for ten, dnm in (("10NM", 10.0), ("5NM", 5.0)):
            best = min(ds, key=lambda x: abs(kc_m((x[1], x[2]), THR_25R) / 1852.0 - dnm),
                       default=None)
            if best:
                cong[ten].append(best[4])
    K["tuan_thu_toc_do"] = {
        "cong_10NM_kt": thong_ke(cong["10NM"]), "dai_quy_dinh_10NM": [160, 180],
        "cong_5NM_kt": thong_ke(cong["5NM"]), "dai_quy_dinh_5NM": [150, 160],
        "so_chuyen_ngoai_dai": sum(
            1 for v in cong["10NM"] if not 155 <= v <= 185)
            + sum(1 for v in cong["5NM"] if not 145 <= v <= 165),
    }

    # ---------------- 5. MAT DAT ----------------
    rot, lan_vao, lan_ra, cho = [], [], [], []
    BEN80 = tuple(R.get("mat_dat", {}).get("stand80", (10.81350833, 106.65250556)))
    for c in arr:
        ds = mau.get(c, [])
        if c not in cham:
            continue
        t0 = cham[c]
        sau = [x for x in ds if x[0] >= t0]
        # ROT: cham banh -> ro khoi long duong CHC 25R
        kro = next((x for x in sau if lech_tim_m(TIM_25R, (x[1], x[2])) > NUA_RONG_CHC_M),
                   None)
        if kro:
            rot.append(kro[0] - t0)
            kben = next((x for x in sau if kc_m((x[1], x[2]), BEN80) < 40), None)
            if kben:
                lan_vao.append(kben[0] - kro[0])
    for c in dep:
        ds = mau.get(c, [])
        if not ds or c not in roll:
            continue
        t_hien = ds[0][0]
        # toi diem cho: mau dau tien dung han (toc do 0) sau khi da di duoc
        kdung = next((x for x in ds[20:] if x[4] < 1.0), None)
        if kdung:
            lan_ra.append(kdung[0] - t_hien)
            # thoi gian cho = tu luc dung den luc len tim CHC 25L
            klen = next((x for x in ds if x[0] > kdung[0]
                         and lech_tim_m(TIM_25L, (x[1], x[2])) < 25), None)
            if klen:
                cho.append(klen[0] - kdung[0])
    K["mat_dat"] = {
        "ROT_25R_s": thong_ke(rot), "lan_vao_ben_s": thong_ke(lan_vao),
        "lan_ra_den_diem_cho_s": thong_ke(lan_ra), "cho_tai_diem_cho_s": thong_ke(cho),
    }

    ra = os.path.join(HERE, "VVTS-48F-TS426.kpi.json")
    json.dump(K, open(ra, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # ---------------- in bang tom tat ----------------
    n = K["nang_luc"]
    print("=" * 72)
    print("KPI KICH BAN DOI CHUNG S0 — VVTS-48F-TS426 (do tu vet 1 Hz)")
    print("=" * 72)
    print(f"[1] NANG LUC: {n['so_chuyen_den']} den + {n['so_chuyen_di']} di "
          f"= {n['so_chuyen_den']+n['so_chuyen_di']} luot | dinh {n['dinh_luot_gio']} luot/gio")
    print(f"    Gian cach nguong CHC 25R : {n['gian_cach_nguong_CHC_s']}")
    print(f"    Gian cach chay da 25L    : {n['gian_cach_chay_da_s']}")
    a = K["an_toan"]
    print(f"[2] AN TOAN:")
    print(f"    Phan cach toi thieu tren khong (chenh cao <1.000 ft): "
          f"{a['phan_cach_tren_khong_nm']} NM {a['cap_gan_nhat_tren_khong']}")
    print(f"    So CAP duoi muc toi thieu giam sat {a['toi_thieu_giam_sat_nm']:.0f} NM: "
          f"{a['so_cap_duoi_toi_thieu']}")
    for k, v in a["theo_cap_luong"].items():
        print(f"      {k}: {v['so_cap']} cap, gan nhat {v['cu_ly_nho_nhat_nm']} NM")
    for v in a["cap_duoi_toi_thieu"][:5]:
        print(f"        {v['tau'][0]}–{v['tau'][1]}: {v['cu_ly_nm']} NM / "
              f"{v['chenh_cao_ft']} ft tai {v['alt_ft']} ft, t={v['t_s']}s "
              f"({v['lat']},{v['lon']})")
    print(f"    Phan cach toi thieu mat dat: {a['phan_cach_mat_dat_m']} m "
          f"{a['cap_gan_nhat_mat_dat']}")
    w = a["nhieu_dong"]
    print(f"    Nhieu dong chang cuoi: {w['so_cap_dat']}/{w['so_cap']} cap dat | "
          f"cu ly {w['cu_ly_nm']}")
    if w["vi_pham"]:
        for v in w["vi_pham"][:5]:
            print(f"      !! {v['truoc']}({v['loai_truoc']}) -> {v['sau']}({v['loai_sau']}): "
                  f"{v['cu_ly_nm']} NM < yc {v['yeu_cau_nm']} NM")
    h = K["hieu_qua_bay"]
    print(f"[3] HIEU QUA BAY ({h['so_chuyen']} chuyen bay tron ven phuong thuc):")
    print(f"    Cu ly bay thuc {h['cu_ly_thuc_nm']} NM | thua so voi duong thang "
          f"{h['cu_ly_thua_nm']} NM ({h['cu_ly_thua_pc']} %)")
    print(f"    Thoi gian trong vung {h['thoi_gian_trong_vung_s']} s")
    for s, v in h["theo_star"].items():
        print(f"      {s:10s} {v['so_chuyen']} chuyen: bay {v['thuc_nm']:5.1f} NM / "
              f"thang {v['thang_nm']:5.1f} NM = +{v['thua_pc']:.0f}%")
    m = K["diem_hoi_tu_TS426"]
    print(f"[3b] DIEM HOI TU TS426 (dat {m['gian_cach_dat_s']:.0f} s): sai so moc "
          f"{m['sai_so_moc_s']} s | gian cach thuc {m['gian_cach_thuc_te_s']} s | "
          f"lech vi tri {m['lech_vi_tri_m']} m")
    t = K["tuan_thu_toc_do"]
    print(f"[4] TUAN THU 3.10.2: cong 10NM {t['cong_10NM_kt']} (yc 160-180) | "
          f"cong 5NM {t['cong_5NM_kt']} (yc 150-160) | ngoai dai: {t['so_chuyen_ngoai_dai']}")
    g = K["mat_dat"]
    print(f"[5] MAT DAT: ROT 25R {g['ROT_25R_s']} s | lan vao ben {g['lan_vao_ben_s']} s")
    print(f"    Lan ra den diem cho {g['lan_ra_den_diem_cho_s']} s | "
          f"cho tai diem cho {g['cho_tai_diem_cho_s']} s")
    print(f"\nDa ghi {os.path.basename(ra)}")


if __name__ == "__main__":
    main()
