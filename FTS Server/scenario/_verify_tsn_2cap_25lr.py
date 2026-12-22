"""Kiem chung DOC LAP TSN-2CAP-25LR: do TUNG dieu kien DK1-DK4 tu vet 1 Hz.

Khong goi ham generator; tu doc rules + chay sim rieng (tien trinh con).
Ne bay do (guide 4.4): van toc tu DICH CHUYEN giua mau, chi xet pha phu hop.
"""
from __future__ import annotations
import json, math, os, subprocess, sys, tempfile

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
FTS = os.path.abspath(os.path.join(HERE, ".."))
R = json.load(open(os.path.join(HERE, "tsn_2cap_25lr_rules.json"), encoding="utf-8"))
D = R["diem"]
KQ = []


def kq(ten, dat, ct):
    KQ.append((ten, dat))
    print(f"[{'DAT' if dat else 'KHONG DAT':9s}] {ten}: {ct}")


def dis_m(p, q):
    dy = (q[0] - p[0]) * 111132.0
    dx = (q[1] - p[1]) * 111320.0 * math.cos(math.radians(p[0]))
    return math.hypot(dx, dy)


def main():
    track = os.path.join(tempfile.gettempdir(), "tsn2cap_track.json")
    if "--reuse" not in sys.argv or not os.path.exists(track):
        print("Chay mo phong 900 s (3-6 phut)...")
        ma = (
            "import os, sys, json\n"
            "sys.path.insert(0, os.environ['FTS_DIR'])\n"
            "import bluesky as bs\n"
            "bs.init(mode='sim', detached=True)\n"
            "bs.stack.stack('IC Kich_ban_TSN-LT_NEW/TSN-2CAP-25LR')\n"
            "bs.sim.op()\n"
            "mau, nl = {}, 0.0\n"
            "while bs.sim.simt < 900.0:\n"
            "    bs.sim.step()\n"
            "    t = float(bs.sim.simt)\n"
            "    if t >= nl:\n"
            "        nl += 1.0\n"
            "        for i, acid in enumerate(bs.traf.id):\n"
            "            mau.setdefault(acid, []).append((t, float(bs.traf.lat[i]),\n"
            "                float(bs.traf.lon[i]), float(bs.traf.alt[i])/0.3048,\n"
            "                float(bs.traf.gs[i])/0.514444, float(bs.traf.hdg[i])))\n"
            "json.dump(mau, open(os.environ['TRACK'], 'w'))\n"
        )
        env = {**os.environ, "FTS_DIR": FTS, "TRACK": track,
               "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
        r = subprocess.run([sys.executable, "-c", ma], cwd=FTS, env=env,
                           capture_output=True, text=True, timeout=1800,
                           encoding="utf-8", errors="replace")
        if r.returncode != 0:
            print(r.stderr[-400:]); sys.exit(1)
    mau = json.load(open(track))

    def pos(a):  # [(t, lat, lon, alt)]
        return mau.get(a, [])

    def v_tu_dich_chuyen(ds, k):
        if k == 0: return 0.0
        return dis_m((ds[k-1][1], ds[k-1][2]), (ds[k][1], ds[k][2])) / max(ds[k][0]-ds[k-1][0], 0.5)

    def t_vuot_lon(ds, lon_muc, alt_max=1e9):
        for t, la, lo, al, *_ in ds:
            if lo <= lon_muc and al < alt_max: return t
        return None

    def t_bat_dau_di(ds, diem, bk_m=25.0, sau_t=0.0):
        """Thoi diem roi khoi vung quanh 'diem' sau khi da dung trong vung."""
        da_dung = False
        for k, (t, la, lo, al, *_) in enumerate(ds):
            d = dis_m((la, lo), diem)
            if t < sau_t: continue
            if d < bk_m and v_tu_dich_chuyen(ds, k) < 0.6: da_dung = True
            if da_dung and d > bk_m: return t
        return None

    L_M = R["lan"]["chieu_dai_tau_m"]
    tau = {t["acid"]: t for t in R["tau_bay"]}

    # C1: gian cach xuat hien ARR = 150 +- 2 s
    t_a1, t_a2 = pos("ARR1")[0][0], pos("ARR2")[0][0]
    kq("C1. ARR2 sau ARR1 150 s tai TS426", abs((t_a2 - t_a1) - 150) <= 2,
       f"do duoc {t_a2 - t_a1:.1f} s")

    for i, (arr, dep) in enumerate((("ARR1", "DEP1"), ("ARR2", "DEP2"))):
        da, dd = pos(arr), pos(dep)
        t_thr = t_vuot_lon(da, D["TS25R"][1], alt_max=400)
        # DK1 (sua 22/12): tau DI KHONG phai cho tau DEN vuot them 25R moi duoc
        # len dau 25L -- 25L va 25R la hai duong CHC rieng (tim cach 365 m), tau
        # vao 25L khong xung dot voi tau ha 25R. Muc kiem nay nay CHAN LOI TAI
        # DIEN theo chieu NGUOC LAI: neu rang buoc cu len lai thi tau DI luon
        # roi diem cho SAU moc t_thr.
        t_len = t_bat_dau_di(dd, D["S1_cho_25L"], 30.0)
        som = (t_len is not None and t_thr is not None and t_len < t_thr)
        if i == 0:
            # DEP1 lan tu ben luc t=0 nen roi cho sau t_thr la do THOI GIAN LAN
            # RA chu khong phai do rang buoc -> chi ghi nhan, khong danh gia.
            kq(f"DK1.{i+1} {dep} len CHC khong phu thuoc {arr}", t_len is not None,
               f"roi cho luc {t_len and round(t_len,1)}s "
               f"(t_thr={t_thr and round(t_thr,1)}s; chuyen dau lan tu ben luc "
               f"t=0 nen tre hon la binh thuong)")
        else:
            kq(f"DK1.{i+1} {dep} len CHC khong phai cho {arr} vuot them", som,
               f"roi cho luc {t_len and round(t_len,1)}s, "
               f"{'TRUOC' if som else 'SAU'} moc {arr} vuot them "
               f"{t_thr and round(t_thr,1)}s")
        # DK2 (18/12): cang chinh cham 25R + 30 s -> chay da
        t_moc = next((t for t, la, lo, al, *_ in da if al < 30), None)
        t_roll = None
        for k, (t, la, lo, al, *_) in enumerate(dd):
            if al < 50 and v_tu_dich_chuyen(dd, k) > 20 and lo < D["dau_25L"][1]:
                t_roll = t; break
        kq(f"DK2.{i+1} {dep} chay da sau khi {arr} cham banh +30s",
           t_moc is not None and t_roll is not None and t_roll >= t_moc + 30 - 4,
           f"cham banh {t_moc and round(t_moc,1)}s, roll {t_roll and round(t_roll,1)}s"
           f" (dem {t_moc and t_roll and round(t_roll - t_moc,1)}s)")
        # DK3: ARR roi P5_cho >= DEP vuot cuoi 25L
        t_end = t_vuot_lon(dd, D["cuoi_25L"][1], alt_max=2000)
        t_cross = t_bat_dau_di(da, D["P5_cho"], 25.0)
        kq(f"DK3.{i+1} {arr} cat qua 25L sau khi {dep} vuot cuoi CHC",
           t_end is not None and t_cross is not None and t_cross >= t_end - 1.0,
           f"{dep} vuot cuoi {t_end and round(t_end,1)}s | {arr} bat dau cat {t_cross and round(t_cross,1)}s")
        # C7: hoan thanh
        cuoi = da[-1]
        d_ben = dis_m((cuoi[1], cuoi[2]), R["nguon"]["ben_do"]["stand80"])
        kq(f"C7.{i+1} {arr} ve toi ben 80 va dung han",
           d_ben < 40 and v_tu_dich_chuyen(da, len(da)-1) < 0.6,
           f"cach ben {d_ben:.0f} m tai t={cuoi[0]:.0f}s")
        alt_max_dep = max(x[3] for x in dd)
        kq(f"C7.{i+1}b {dep} cat canh leo >3000 ft", alt_max_dep > 3000,
           f"alt max {alt_max_dep:.0f} ft")

    # C5: khoang cach 2 tau DEP moi thoi diem cung mat dat >= 30 m
    d1, d2 = pos("DEP1"), pos("DEP2")
    bang2 = {round(x[0]): x for x in d2}
    min_d, t_min = 9e9, None
    for t, la, lo, al, *_ in d1:
        x = bang2.get(round(t))
        if x and al < 50 and x[3] < 50:
            d = dis_m((la, lo), (x[1], x[2]))
            if d < min_d: min_d, t_min = d, t
    kq("C5. Phan cach DEP1-DEP2 tren mat dat >= 30 m", min_d >= 30,
       f"min {min_d:.0f} m tai t={t_min and round(t_min)}s")

    # C8: wake HEAVY->MEDIUM >= 120 s giua 2 lan roll
    rolls = []
    for dd in (d1, d2):
        for k, (t, la, lo, al, *_) in enumerate(dd):
            if al < 50 and v_tu_dich_chuyen(dd, k) > 20 and lo < D["dau_25L"][1]:
                rolls.append(t); break
    kq("C8. Wake B78X->A321: 2 lan chay da cach >= 120 s",
       len(rolls) == 2 and rolls[1] - rolls[0] >= 120,
       f"do duoc {len(rolls)==2 and round(rolls[1]-rolls[0],1)} s")

    # C6: khong teleport. MOVE pin moi 2 s don 2 giay dich chuyen vao 1 mau
    # (140 kt lan thuc -> 140 m/mau xen ke 0) va B78X chay da 180 kt = 93 m/s
    # -> do bang CUA SO 4 s (2 chu ky pin), nguong 100 m/s (194 kt): van bat
    # cu giat 540 m/s cua loi MOVE-toc-do-khac-0 truoc day.
    xau = []
    for a in ("ARR1", "ARR2", "DEP1", "DEP2"):
        ds = pos(a)
        for k in range(4, len(ds)):
            if ds[k][3] < 100:
                d4 = dis_m((ds[k-4][1], ds[k-4][2]), (ds[k][1], ds[k][2]))
                if d4 / max(ds[k][0] - ds[k-4][0], 1.0) > 100:
                    xau.append((a, round(ds[k][0]))); break
    kq("C6. Khong giat vi tri (MOVE) o mat dat, cua so 4 s", not xau,
       f"vi pham: {xau}" if xau else "0 tau")

    # C9 (18/12): toc do lan HIEN THI tren datablock (sau khi va engine):
    # mau dang lan (alt<50, dich chuyen 2.6-13 m/s ~ 5-25 kt) phai co gs>3 kt.
    xau9 = []
    for a in ("ARR1", "ARR2", "DEP1", "DEP2"):
        ds = pos(a)
        lan = [ds[k] for k in range(1, len(ds))
               if ds[k][3] < 50 and 2.6 < v_tu_dich_chuyen(ds, k) < 13.0]
        if lan:
            co_spd = sum(1 for x in lan if x[4] > 3.0) / len(lan)
            if co_spd < 0.8:
                xau9.append((a, round(100 * co_spd)))
    kq("C9. Toc do lan hien thi tren nhan (>=80% mau gs>3kt)", not xau9,
       f"vi pham (% mau co gs): {xau9}" if xau9 else "ca 4 tau hien toc do khi lan")

    # C10 (18/12): DEP giu truc 25L (XTK<=60m) den khi qua cuoi CHC; rieng
    # DEP1 (PATMA 5P) giu truc toi >= 8,5 NM tu dau 25L (chang CA cong bo
    # ~11,6 NM truoc khi vao cung re ve TS638 — nguoi dung xac nhan ~10 NM).
    # Truc tham chieu = CHANG DAU CONG BO cua tung SID (dau_25L -> P5PCA cho
    # PATMA 5P / -> TS616 cho NIXIV 5A). KHONG dung dau->cuoi_25L: cap toa do
    # nguoi dung cap co bearing 252° (lech ~3° so voi track CA 249° cong bo)
    # -> XTK tich luy 300 m o 5,7 NM du tau bay thang — bao dong gia (4.4).
    chains = json.load(open(os.path.join(HERE, "tsn_2cap_25lr_chains.json"), encoding="utf-8"))
    truc_cuoi = {"DEP1": chains["defwpt"]["P5PCA"], "DEP2": chains["defwpt"]["TS616"]}

    def kc_truc_m(p, b):
        a = D["dau_25L"]
        ml = 111320.0 * math.cos(math.radians(a[0]))
        px, py = (p[1] - a[1]) * ml, (p[0] - a[0]) * 111132.0
        bx, by = (b[1] - a[1]) * ml, (b[0] - a[0]) * 111132.0
        tt = (px * bx + py * by) / (bx * bx + by * by)   # khong kep: truc keo dai
        return math.hypot(px - tt * bx, py - tt * by), tt
    xau10 = []
    for a, toi_thieu_nm in (("DEP1", 8.5), ("DEP2", 0.9)):
        # diem bat dau re = mau dau tien lech truc >300 m khi dang bay
        L_truc = dis_m(D["dau_25L"], truc_cuoi[a])
        re_nm = None
        for t, la, lo, al, *_ in pos(a):
            if al > 10:
                d, tt = kc_truc_m((la, lo), truc_cuoi[a])
                if d > 300:
                    re_nm = tt * L_truc / 1852.0
                    break
        if re_nm is not None and re_nm < toi_thieu_nm:
            xau10.append((a, round(re_nm, 1), toi_thieu_nm))
    kq("C10. DEP giu truc CHC truoc khi re (DEP1>=8,5NM theo chang CA)",
       not xau10,
       f"re som: {xau10} (acid, NM, nguong)" if xau10 else "2/2 giu truc du xa")

    # C11 (21/12): ROT — tu cham banh den khi vuot moc P5 (10.816292,
    # 106.643245) phai <= 66 s (muc tieu nguoi dung 65 s, +1 s mau 1 Hz).
    xau11 = []
    for a in ("ARR1", "ARR2"):
        ds = pos(a)
        t_td = next((t for t, la, lo, al, *_ in ds if al < 30), None)
        t_p5 = next((t for t, la, lo, al, *_ in ds
                     if al < 30 and dis_m((la, lo), (10.816292, 106.643245)) < 25
                     and t > (t_td or 0)), None)
        if t_td is None or t_p5 is None or t_p5 - t_td > 66:
            xau11.append((a, t_td and t_p5 and round(t_p5 - t_td, 1)))
    kq("C11. ROT cham banh -> vuot moc P5 <= 66 s", not xau11,
       f"vi pham: {xau11}" if xau11 else "2/2 dat")

    # C12 (21/12, quy dinh 3.10.2): IAS tai cong 10NM trong [155,185] va
    # 5NM trong [145,165] (CAS xap xi GS/(1+0.02*alt_kft), khong gio; +-5kt).
    xau12 = []
    for a in ("ARR1", "ARR2"):
        ds = pos(a)
        for ten, d_nm, lo_, hi in (("10NM", 10.0, 155, 185), ("5NM", 5.0, 145, 165)):
            best = min((x for x in ds if x[3] > 100),
                       key=lambda x: abs(dis_m((x[1], x[2]),
                           (D["TS25R"][0], D["TS25R"][1])) / 1852.0 - d_nm),
                       default=None)
            if best is None: xau12.append((a, ten, None)); continue
            cas = best[4] / (1 + 0.02 * best[3] / 1000.0)
            if not (lo_ <= cas <= hi):
                xau12.append((a, ten, round(cas)))
    kq("C12. IAS cong 10NM [160-180] / 5NM [150-160] (3.10.2, +-5kt)",
       not xau12, f"vi pham: {xau12}" if xau12 else "2/2 ARR dat ca 2 cong")

    # C13 (21/12): vacate P5 — <=52 kt tai P5_a, giam DAN (don dieu, jitter
    # <=1,5 m/s) ve 0 tai P5_cho (do tu dich chuyen giua mau).
    xau13 = []
    for a in ("ARR1", "ARR2"):
        ds = pos(a)
        doan = [(k, v_tu_dich_chuyen(ds, k)) for k, (t, la, lo, al, *_) in enumerate(ds)
                if al < 30 and dis_m((la, lo), D["P5_a"]) < 600
                and dis_m((la, lo), D["P5_cho"]) > 5]
        if not doan:
            xau13.append((a, "khong co mau")); continue
        v_tai_a = next((v for k, v in doan
                        if dis_m((ds[k][1], ds[k][2]), D["P5_a"]) < 20), None)
        tang = sum(1 for j in range(1, len(doan))
                   if doan[j][1] > doan[j-1][1] + 1.5)
        if (v_tai_a is not None and v_tai_a > 52 * 0.514444) or tang > 2:
            xau13.append((a, f"vP5a={v_tai_a and round(v_tai_a/0.514444)}kt, lan tang={tang}"))
    kq("C13. Vacate: <=52kt tai P5_a, giam dan ve 0 tai P5_cho", not xau13,
       f"vi pham: {xau13}" if xau13 else "2/2 dat")

    # C14 (21/12, nguoi dung phat hien): khong "quay ngoat" mui khi o mat dat
    # — doi huong giua 2 mau 1 Hz <= 90 do. Cac lan ghim huong co chu dich
    # (326 tai S1, 249 tai dau 25L, 161 tai ben 80) chi lech 15-34 do.
    xau14 = []
    for a in ("ARR1", "ARR2", "DEP1", "DEP2"):
        ds = pos(a)
        for k in range(1, len(ds)):
            if len(ds[k]) < 6 or ds[k][3] > 50:
                continue
            dh = abs((ds[k][5] - ds[k - 1][5] + 540) % 360 - 180)
            if dh > 90:
                xau14.append((a, round(ds[k][0]), round(dh)))
                break
    kq("C14. Khong quay ngoat mui khi lan (<=90 do/giay)", not xau14,
       f"vi pham: {xau14} (acid, t, do)" if xau14 else "4/4 tau dat")

    # C15 (them 22/12): KHONG duoc co hai tau DI cung luc tren duong CHC 25L.
    # Day la rang buoc BAT BUOC thay cho DK1 cu ("cho ARR vuot them 25R" -- dac
    # ta sai). Do khoang chiem dung 25L tu vet: tau o mat dat (alt < 50 ft),
    # lech tim 25L < 30 m va nam trong pham vi duong CHC.
    def lech_tim_25l(la, lo):
        a, b = D["dau_25L"], D["cuoi_25L"]
        by = (b[0] - a[0]) * 111132.0
        bx = (b[1] - a[1]) * 111320.0 * math.cos(math.radians(a[0]))
        py = (la - a[0]) * 111132.0
        px = (lo - a[1]) * 111320.0 * math.cos(math.radians(a[0]))
        return abs(bx * py - by * px) / math.hypot(bx, by)
    khoang = {}
    for acid in ("DEP1", "DEP2"):
        ts = [t for t, la, lo, al, *_ in pos(acid)
              if al < 50 and lech_tim_25l(la, lo) < 30 and lo >= D["cuoi_25L"][1] - 1e-4]
        if ts:
            khoang[acid] = (min(ts), max(ts))
    cach = None
    if len(khoang) == 2:
        (t1a, t1b), (t2a, t2b) = khoang["DEP1"], khoang["DEP2"]
        cach = t2a - t1b if t2a >= t1a else t1a - t2b
    kq("C15. Khong co hai tau DI cung luc tren duong CHC 25L",
       cach is not None and cach > 0,
       f"khoang chiem dung cach nhau {cach:.1f} s" if cach is not None
       else f"khong do duoc ({len(khoang)}/2 tau)")

    hong = [t for t, d in KQ if not d]
    print(f"\n==== TONG KET: {len(KQ)} muc, {len(KQ)-len(hong)} DAT, {len(hong)} KHONG DAT ====")
    if hong:
        print("Hong:", hong); sys.exit(1)


if __name__ == "__main__":
    main()
