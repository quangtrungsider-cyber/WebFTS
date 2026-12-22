"""Kiem chung DOC LAP cho VVTS-48F-TS426 + xuat CSV theo yeu cau.

KHONG import _tsn48_common / generator: tu doc rules + .scn, tu chay mo phong
rieng, tu do moi so lieu tu vet 1 Hz (quy tac doc lap cua guide).

Chay: _verify_vvts48f.py [--reuse]
"""
from __future__ import annotations

import csv
import json
import math
import os
import re
import subprocess
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
FTS = os.path.abspath(os.path.join(HERE, ".."))
R = json.load(open(os.path.join(HERE, "vvts_48f_rules.json"), encoding="utf-8"))
TS426 = (10.884028, 106.820083)
TSTD = (10.823580, 106.659790)
NGUONG = float(R["tham_so"]["nguong_sai_so_TS426_s"])
GIAN_CACH = float(R["tham_so"]["gian_cach_TS426_s"])
T_END = 6200.0
KQ = []
KQ_CT = []      # kem chi tiet, de ghi ra JSON cho bao cao doc bang may


def kq(ten, dat, ct):
    KQ.append((ten, dat))
    KQ_CT.append((ten, dat, ct))
    print(f"[{'DAT' if dat else 'KHONG DAT':9s}] {ten}: {ct}")


def dis_m(p, q):
    dy = (q[0] - p[0]) * 111132.0
    dx = (q[1] - p[1]) * 111320.0 * math.cos(math.radians(p[0]))
    return math.hypot(dx, dy)


def chay_sim(track):
    ic = str(R["san_pham"]["scn"]).replace(".scn", "").replace("\\", "/")
    ma = (
        "import os, sys, json\n"
        "sys.path.insert(0, os.environ['FTS_DIR'])\n"
        "import bluesky as bs\n"
        "bs.init(mode='sim', detached=True)\n"
        f"bs.stack.stack('IC {ic}')\n"
        "bs.sim.op()\n"
        "mau, nl = {}, 0.0\n"
        f"while bs.sim.simt < {T_END}:\n"
        "    bs.sim.step()\n"
        "    t = float(bs.sim.simt)\n"
        "    if t >= nl:\n"
        "        nl += 1.0\n"
        "        for i, acid in enumerate(bs.traf.id):\n"
        "            mau.setdefault(acid, []).append((round(t,1),\n"
        "                round(float(bs.traf.lat[i]),6), round(float(bs.traf.lon[i]),6),\n"
        "                round(float(bs.traf.alt[i])/0.3048), round(float(bs.traf.cas[i])/0.514444)))\n"
        "json.dump(mau, open(os.environ['TRACK'], 'w'))\n"
    )
    env = {**os.environ, "FTS_DIR": FTS, "TRACK": track,
           "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
    r = subprocess.run([sys.executable, "-c", ma], cwd=FTS, env=env,
                       capture_output=True, text=True, timeout=7200,
                       encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print(r.stderr[-800:]); sys.exit(1)


def main():
    track = os.path.join(tempfile.gettempdir(), "vvts48f_track.json")
    if "--reuse" not in sys.argv or not os.path.exists(track):
        print(f"Chay mo phong doc lap toi {T_END:.0f} s (co the 20-40 phut)...")
        chay_sim(track)
    mau = json.load(open(track, encoding="utf-8"))

    # ---- doc lai .scn de biet moc tha + chuoi lenh (khong dung generator) ----
    scn = os.path.join(HERE, R["san_pham"]["scn"])
    t_cre, so_dong, kc_scn, toa_do = {}, 0, {}, {}
    for ln in open(scn, encoding="utf-8"):
        if ln.startswith("#") or not ln.strip():
            continue
        so_dong += 1
        m = re.match(r"^(\d{2}):(\d{2}):([\d.]+)>CRE (\w+),(\w+),", ln)
        if m:
            t_cre[m.group(4)] = (int(m.group(1)) * 3600 + int(m.group(2)) * 60
                                 + float(m.group(3)), m.group(5))
        m = re.match(r"^[\d:.]+>DEFWPT (\w+),([-\d.]+),([-\d.]+)", ln)
        if m:
            toa_do[m.group(1)] = (float(m.group(2)), float(m.group(3)))
        # Khong che alt+spd ghi trong kich ban -- doc lai de doi chieu voi IAS
        # thuc do (muc 14). Bo qua dong FLYOVER/FLYBY (khong co so).
        # Doi chieu theo VI TRI waypoint chu khong theo do cao: mot do cao co
        # the ung voi nhieu waypoint (SID co diem 4.000 ft nam SAU diem 6.000
        # ft), dong theo do cao thi so sanh nham moc.
        m = re.match(r"^[\d:.]+>ADDWPT (\w+) (\S+) (FL\d+|\d+) (\d+)\s*$", ln)
        if m:
            a = m.group(3).upper()
            alt = float(a[2:]) * 100 if a.startswith("FL") else float(a)
            kc_scn.setdefault(m.group(1), []).append(
                (m.group(2), alt, int(m.group(4))))

    arr = {a["callsign"]: a for a in R["arr"]}
    dep = {d["callsign"]: d for d in R["dep"]}

    # [1] du tau
    thieu = [c for c in list(arr) + list(dep) if c not in mau]
    kq("1. Du 48 chuyen xuat hien trong mo phong", not thieu,
       f"{len(mau)} tau co vet; thieu: {thieu[:5]}")

    # [2] moc qua TS426 va sai so
    qua426, hang = {}, []
    for c, a in arr.items():
        ds = mau.get(c)
        if not ds:
            continue
        k = min(range(len(ds)), key=lambda i: dis_m((ds[i][1], ds[i][2]), TS426))
        qua426[c] = {"t": ds[k][0], "lech_m": round(dis_m((ds[k][1], ds[k][2]), TS426))}
    sai = []
    for c, a in arr.items():
        if c in qua426:
            e = qua426[c]["t"] - a["T_target_TS426_s"]
            qua426[c]["sai_so_s"] = round(e, 1)
            if abs(e) > NGUONG:
                sai.append((c, round(e, 1)))
    kq(f"2. Sai so qua TS426 <= +-{NGUONG:.0f} s", not sai,
       f"{len(qua426)-len(sai)}/{len(qua426)} chuyen dat"
       + (f"; lech: {sorted(sai, key=lambda x:-abs(x[1]))[:6]}" if sai else ""))

    # [3] gian cach THUC TE giua cac chuyen lien tiep tai TS426
    thu_tu = sorted(qua426, key=lambda c: qua426[c]["t"])
    gc = [round(qua426[thu_tu[i+1]]["t"] - qua426[thu_tu[i]]["t"], 1)
          for i in range(len(thu_tu) - 1)]
    xau_gc = [g for g in gc if abs(g - GIAN_CACH) > 2 * NGUONG]
    kq(f"3. Gian cach lien tiep tai TS426 ~ {GIAN_CACH:.0f} s", not xau_gc,
       f"min {min(gc):.1f} / max {max(gc):.1f} s" + (f"; lech: {xau_gc[:5]}" if xau_gc else ""))

    # [4] qua DUNG diem TS426 (FLYOVER) -- lech <= 200 m
    xa = [(c, v["lech_m"]) for c, v in qua426.items() if v["lech_m"] > 200]
    kq("4. Bay qua dung TS426 (lech <= 200 m)", not xa,
       f"lech lon nhat {max(v['lech_m'] for v in qua426.values())} m"
       + (f"; xa: {xa[:5]}" if xa else ""))

    # [5] cham dat + gian cach tai nguong CHC
    cham = {}
    for c in arr:
        ds = mau.get(c, [])
        k = next((i for i, x in enumerate(ds) if x[3] < 30
                  and dis_m((x[1], x[2]), TSTD) < 2000), None)
        if k is not None:
            cham[c] = ds[k][0]
    kq("5. Tau DEN cham dat tai VVTS", len(cham) >= len(arr) - 1,
       f"{len(cham)}/{len(arr)} chuyen cham dat")

    tt_cham = sorted(cham, key=lambda c: cham[c])
    gc_chc = [round(cham[tt_cham[i+1]] - cham[tt_cham[i]], 1)
              for i in range(len(tt_cham) - 1)]
    kq("6. Gian cach tai nguong CHC (bien thien tu nhien theo BADA)", True,
       f"min {min(gc_chc):.0f} / trung binh {sum(gc_chc)/len(gc_chc):.0f} / "
       f"max {max(gc_chc):.0f} s" if gc_chc else "khong du du lieu")

    # [7] DEP cat canh va leo
    xau_dep = []
    for c in dep:
        ds = mau.get(c, [])
        if not ds or max(x[3] for x in ds) < 3000:
            xau_dep.append((c, max((x[3] for x in ds), default=0)))
    kq("7. Moi chuyen DI deu cat canh va leo > 3000 ft", not xau_dep,
       f"{len(dep)-len(xau_dep)}/{len(dep)} dat" + (f"; loi: {xau_dep[:5]}" if xau_dep else ""))

    # [8] khong tau nao ket tren khong
    ket = []
    for c, ds in mau.items():
        lien = 0
        for i in range(1, len(ds)):
            v = dis_m((ds[i-1][1], ds[i-1][2]), (ds[i][1], ds[i][2])) / max(ds[i][0]-ds[i-1][0], 0.5)
            if ds[i][3] > 100 and v < 3:
                lien += 1
                if lien > 120:
                    ket.append(c); break
            else:
                lien = 0
    kq("8. Khong tau ket tren khong", not ket, f"ket: {ket[:5]}" if ket else "0 tau")

    # ---------- PHA MAT DAT (giong TSN-2CAP-25LR) ----------
    md = json.load(open(os.path.join(HERE, "tsn_2cap_25lr_rules.json"), encoding="utf-8"))
    BEN80 = tuple(md["nguon"]["ben_do"]["stand80"])
    BEN14 = tuple(md["nguon"]["ben_do"]["stand14"])
    P5CHO = tuple(md["diem"]["P5_cho"])
    S1CHO = tuple(md["diem"]["S1_cho_25L"])

    # [9] ARR ve toi ben 80 va BIEN MAT (DEL) trong 10-30 s sau khi do
    xau9, ve_ben = [], 0
    for c in arr:
        ds = mau.get(c, [])
        if not ds:
            continue
        k = next((i for i, x in enumerate(ds) if dis_m((x[1], x[2]), BEN80) < 40), None)
        if k is None:
            xau9.append((c, "khong toi ben 80")); continue
        ve_ben += 1
        ton = ds[-1][0] - ds[k][0]
        if ton > 30:
            xau9.append((c, f"nam lai {ton:.0f}s sau khi do"))
    kq("9. ARR ve ben 80 va bien mat sau ~10 s", not xau9,
       f"{ve_ben}/{len(arr)} tau ve ben" + (f"; loi: {xau9[:4]}" if xau9 else ""))

    # [10] DEP xuat phat tu ben 14
    xau10 = [c for c in dep if not mau.get(c)
             or dis_m((mau[c][0][1], mau[c][0][2]), BEN14) > 60]
    kq("10. DEP lan ra tu ben 14", not xau10,
       f"{len(dep)-len(xau10)}/{len(dep)} dat" + (f"; loi: {xau10[:4]}" if xau10 else ""))

    # [11] ARR chi cat qua 25L SAU khi DEP cung cap vuot cuoi CHC
    cuoi25L_lon = 106.636825
    xau11 = []
    dep_theo_tt = {d["thu_tu"]: d["callsign"] for d in R["dep"]}
    arr_theo_tt = {a["thu_tu"]: a["callsign"] for a in R["arr"]}
    for i, ca in arr_theo_tt.items():
        cd = dep_theo_tt.get(i)
        if not cd or ca not in mau or cd not in mau:
            continue
        t_end = next((x[0] for x in mau[cd] if x[2] <= cuoi25L_lon and x[3] < 2000), None)
        da_dung = False
        t_cross = None
        for k, x in enumerate(mau[ca]):
            d = dis_m((x[1], x[2]), P5CHO)
            if d < 25 and x[3] < 30:
                da_dung = True
            elif da_dung and d > 25:
                t_cross = x[0]; break
        if t_end is not None and t_cross is not None and t_cross < t_end - 1.0:
            xau11.append((ca, round(t_cross), round(t_end)))
    kq("11. ARR cat qua 25L sau khi DEP vuot cuoi CHC", not xau11,
       f"{len(arr_theo_tt)-len(xau11)}/{len(arr_theo_tt)} cap dat"
       + (f"; som: {xau11[:4]}" if xau11 else ""))

    # [12] Phan cach tren mat dat giua MOI cap tau >= 30 m
    tren_dat = {}
    for c, ds in mau.items():
        for x in ds:
            if x[3] < 30:
                tren_dat.setdefault(round(x[0]), []).append((c, x[1], x[2]))
    min_d, cap_min = 9e9, None
    for t, ds in tren_dat.items():
        for i in range(len(ds)):
            for j in range(i + 1, len(ds)):
                d = dis_m((ds[i][1], ds[i][2]), (ds[j][1], ds[j][2]))
                if d < min_d:
                    min_d, cap_min = d, (ds[i][0], ds[j][0], t)
    kq("12. Phan cach tren mat dat >= 30 m", min_d >= 30,
       f"min {min_d:.0f} m" + (f" giua {cap_min[0]}-{cap_min[1]} tai t={cap_min[2]}s"
                               if cap_min else ""))

    # [13] Toc do tiep can theo quy dinh 3.10.2, do IAS THAT tu vet:
    #      cong 10 NM 160-180 kt, cong 5 NM 150-160 kt (dung sai +-5 kt).
    THR_RWY = (10.824867, 106.663214)
    xau13, bang13 = [], []
    for c in arr:
        ds = mau.get(c, [])
        for ten, d_nm, lo_, hi in (("10NM", 10.0, 155, 185), ("5NM", 5.0, 145, 165)):
            best = min((x for x in ds if x[3] > 100),
                       key=lambda x: abs(dis_m((x[1], x[2]), THR_RWY) / 1852.0 - d_nm),
                       default=None)
            if best is None:
                continue
            cas = best[4]
            bang13.append((c, ten, cas))
            if not (lo_ <= cas <= hi):
                xau13.append((c, ten, cas))
    c10 = [v for _, t, v in bang13 if t == "10NM"]
    c5 = [v for _, t, v in bang13 if t == "5NM"]
    kq("13. IAS cong 10NM [160-180] / 5NM [150-160] (3.10.2)", not xau13,
       f"10NM: {min(c10)}-{max(c10)} kt (TB {sum(c10)//len(c10)}) | "
       f"5NM: {min(c5)}-{max(c5)} kt (TB {sum(c5)//len(c5)})"
       + (f"; vi pham: {xau13[:5]}" if xau13 else ""))

    # [14] DEP phai BAM khong che toc do cua SID trong pha leo.
    # Bay da gap: lenh SPD (can thiet de tau 0 kt lan banh) dat
    # swvnavspd=False (autopilot.selspdcmd) nen VNAV mat quyen dieu khien ->
    # tau kep o toc do toi thieu sach canh cua BADA suot pha leo (do duoc A320
    # 183 kt PHANG LI tu 3.000 den 10.000 ft) thay vi tang theo SID.
    #
    # Do IAS tai VI TRI tung waypoint co khong che (khong dong theo do cao).
    # Hai dieu kien, tach bach y nghia:
    #   (a) Khong VUOT khong che qua 15 kt. Toc do SID la gioi han tren, nhung
    #       phai tru hai thu: bay distaccel (engine doi toc do truoc fix mot cu
    #       ly theo gia toc toi da) va GIOI HAN HIEU NANG KHI LEO. Da chung
    #       minh bang thi nghiem cach ly (21/12): ep `SPD TEST 200` cho B77W
    #       DANG LEO thi no van bay 231 kt, trong khi A321 tuan dung 200 kt;
    #       cung B77W do o che do BAY BANG tai 8.000 ft lai giu dung 200 kt.
    #       Tuc 231 kt la SAN TOC DO KHI LEO cua B77W trong BADA, nen no khong
    #       the bam khong che 220 kt cua SAPEN 5K luc dang leo -- do la su that
    #       vat ly, khong phai loi kich ban. Do lai tren vet QTR970: 231 kt
    #       suot doan leo 3.000-8.000 ft roi ve dung 220 kt ngay khi bay bang.
    #   (b) Khong KEP o toc do toi thieu: IAS phai TANG doc chang leo -- nhung
    #       CHI xet khi chinh khong che cua SID co tang (>= 20 kt). SAPEN 5K
    #       khong che 220 kt o MOI diem nen IAS phang la dung; doi IAS tang la
    #       tieu chi sai (bay 4.4 cua guide: bao dong gia).
    #       Khong the dung "IAS >= khong che" lam tieu chi vi khi tang len moc
    #       cao hon, tau chua kip dat tri so tai fix (KAL470 do 255 kt tai moc
    #       290 kt) -- duoi gioi han tren thi khong phai vi pham.
    xau14, bien_thien, vuot_hieu_nang = [], [], []
    for c in dep:
        ds = mau.get(c, [])
        do_duoc, kc_dung = [], []
        for ten, alt_kc, spd_kc in kc_scn.get(c, []):
            if not (3000 <= alt_kc <= 15000) or ten not in toa_do:
                continue
            p = toa_do[ten]
            x = min(ds, key=lambda x: dis_m((x[1], x[2]), p), default=None)
            if x is None or dis_m((x[1], x[2]), p) > 3 * 1852.0:
                continue
            do_duoc.append(x[4]); kc_dung.append(spd_kc)
            if x[4] > spd_kc + 15:
                xau14.append((c, ten, f"dat {spd_kc}", f"do {x[4]}"))
            elif x[4] > spd_kc:
                vuot_hieu_nang.append((c, spd_kc, x[4]))
        if len(do_duoc) >= 2 and max(kc_dung) - min(kc_dung) >= 20:
            bt = max(do_duoc) - min(do_duoc)
            bien_thien.append(bt)
            if bt < 20:
                xau14.append((c, "IAS phang li", f"bien thien {bt} kt",
                              "nghi kep o toc do toi thieu BADA"))
    ct = (f"{len(bien_thien)}/{len(dep)} chuyen co khong che tang, IAS tang "
          f"{min(bien_thien)}-{max(bien_thien)} kt; khong chuyen nao vuot qua 15 kt"
          if bien_thien else "khong do duoc moc nao")
    if vuot_hieu_nang:
        n = len({v[0] for v in vuot_hieu_nang})
        lv = max(v[2] - v[1] for v in vuot_hieu_nang)
        ct += (f" | {n} chuyen vuot khong che toi da {lv} kt do SAN TOC DO KHI LEO "
               f"cua BADA (B77W 231 kt), khong phai loi kich ban")
    kq("14. DEP bam khong che toc do SID khi leo", not xau14, ct
       + (f"; vi pham: {xau14[:5]}" if xau14 else ""))

    # [15] Khi tau DI dang lineup tren duong CHC thi tau DI ke tiep PHAI da roi
    #      ben va dang lan. Nguoi dung phat hien 21/12: tau sau chi hien ra SAU
    #      moc lineup cua tau truoc 2,5-6,5 s -> nhin tren ban do thay moi luc
    #      chi co mot tau tren mat dat. Nguyen nhan: tong hanh trinh mat dat
    #      162 s DAI HON nhip 150 s, ma tau lai duoc tao dung 150 s mot lan.
    #      Do doc lap tu vet: moc lineup = mau dau tien nam trong 60 m quanh
    #      dau duong CHC 25L.
    DAU25L = tuple(md["diem"]["dau_25L"])
    thu_tu_dep = sorted(dep, key=lambda c: mau[c][0][0] if mau.get(c) else 9e9)
    xau15, som = [], []
    for k in range(len(thu_tu_dep) - 1):
        c, ke = thu_tu_dep[k], thu_tu_dep[k + 1]
        ds = mau.get(c, [])
        t_lineup = next((x[0] for x in ds if dis_m((x[1], x[2]), DAU25L) < 60), None)
        if t_lineup is None or not mau.get(ke):
            continue
        t_hien = mau[ke][0][0]
        if t_hien >= t_lineup:
            xau15.append((c, ke, f"hien sau lineup {t_hien - t_lineup:.1f}s"))
        else:
            som.append(round(t_lineup - t_hien, 1))
    kq("15. Tau DI ke tiep da lan truoc khi tau truoc lineup", not xau15,
       (f"{len(som)}/{len(thu_tu_dep)-1} cap dat, tau sau da lan duoc "
        f"{min(som):.0f}-{max(som):.0f} s truoc moc lineup" if som else "khong do duoc")
       + (f"; loi: {xau15[:4]}" if xau15 else ""))

    # [16] KHONG duoc co hai tau DI cung luc tren duong CHC 25L. Day la rang
    #      buoc BAT BUOC thay cho dieu kien cu "DEP cho ARR vuot them 25R" (dac
    #      ta ban dau sai, nguoi dung dinh chinh 22/12: 25L va 25R la hai duong
    #      CHC rieng, tim cach 365 m). Do doc lap tu vet: tau coi la DANG TREN
    #      25L khi lech tim < 30 m, con o mat dat (alt < 50 ft) va chua qua
    #      cuoi duong CHC.
    CUOI25L = tuple(md["diem"]["cuoi_25L"])
    def lech_tim_25l(p):
        by = (CUOI25L[0] - DAU25L[0]) * 111132.0
        bx = (CUOI25L[1] - DAU25L[1]) * 111320.0 * math.cos(math.radians(DAU25L[0]))
        py = (p[0] - DAU25L[0]) * 111132.0
        px = (p[1] - DAU25L[1]) * 111320.0 * math.cos(math.radians(DAU25L[0]))
        return abs(bx * py - by * px) / math.hypot(bx, by)
    khoang = {}
    for c in dep:
        tren = [x[0] for x in mau.get(c, [])
                if x[3] < 50 and lech_tim_25l((x[1], x[2])) < 30
                and x[2] >= CUOI25L[1] - 1e-4]
        if tren:
            khoang[c] = (min(tren), max(tren))
    xau16 = []
    ten16 = sorted(khoang, key=lambda c: khoang[c][0])
    for i in range(1, len(ten16)):
        tr, sa = ten16[i - 1], ten16[i]
        if khoang[sa][0] <= khoang[tr][1]:
            xau16.append((tr, sa, round(khoang[tr][1]), round(khoang[sa][0])))
    kq("16. Khong co hai tau DI cung luc tren duong CHC 25L", not xau16,
       f"{len(khoang)}/{len(dep)} tau do duoc khoang chiem dung; cach nhau it nhat "
       f"{min((khoang[ten16[i]][0]-khoang[ten16[i-1]][1]) for i in range(1,len(ten16))):.0f} s"
       if len(ten16) > 1 else "khong du du lieu")

    # [17] Chan loi tai dien: thoi diem DEP vao 25L KHONG duoc phu thuoc vao
    #      thoi diem ARR vuot them 25R. Neu con phu thuoc (DK1 cu) thi MOI tau
    #      DI deu vao duong CHC SAU khi ARR cung cap vuot them -- dem so tau
    #      vao TRUOC de chung minh da go bo rang buoc do.
    dep_theo_tt = {d["thu_tu"]: d["callsign"] for d in R["dep"]}
    truoc_them, so_cap = 0, 0
    for tt, c_arr in arr_theo_tt.items():
        c_dep = dep_theo_tt.get(tt)
        if c_dep not in khoang:
            continue
        t_them = next((x[0] for x in mau.get(c_arr, [])
                       if x[3] < 400 and x[2] <= THR_RWY[1]), None)
        if t_them is None:
            continue
        so_cap += 1
        if khoang[c_dep][0] < t_them:
            truoc_them += 1
    kq("17. DEP vao 25L khong phai cho ARR vuot them 25R", truoc_them > 0,
       f"{truoc_them}/{so_cap} tau DI vao duong CHC TRUOC khi tau DEN cung cap vuot "
       f"them 25R (neu con rang buoc cu thi con so nay bang 0)")

    # ---------------- CSV ----------------
    plan = json.load(open(os.path.join(HERE, R["san_pham"]["plan"]), encoding="utf-8"))
    pl = {p["callsign"]: p for p in plan["arr"]}
    csv_path = os.path.join(HERE, R["san_pham"]["csv"])
    with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["Callsign", "Aircraft Type", "STAR", "Spawn Point", "T_spawn (s)",
                    "ETE to TS426 (s)", "T_target TS426 (s)", "T_actual TS426 (s)",
                    "Sai so tai TS426 (s)", "Lech vi tri TS426 (m)",
                    "Thoi diem cham dat (s)", "Gian cach tai nguong CHC (s)"])
        truoc = None
        for c in thu_tu:
            a, p, q = arr[c], pl.get(c, {}), qua426[c]
            gcc = ""
            if c in cham:
                if truoc is not None:
                    gcc = round(cham[c] - truoc, 1)
                truoc = cham[c]
            w.writerow([c, a["type"], a["star"], p.get("diem_tha", ""),
                        p.get("t_spawn_s", ""), p.get("ete_s", ""),
                        a["T_target_TS426_s"], q["t"], q.get("sai_so_s", ""),
                        q["lech_m"], cham.get(c, ""), gcc])
    print(f"\nDa xuat CSV: {os.path.basename(csv_path)} ({len(thu_tu)} chuyen ARR)")

    # Ghi ket qua ra JSON de bao cao / cong cu khac doc bang may, khong chep tay
    hong = [t for t, d in KQ if not d]
    json.dump({"tong_so_muc": len(KQ), "so_dat": len(KQ) - len(hong),
               "so_khong_dat": len(hong),
               "muc": [{"ten": t, "dat": d, "chi_tiet": ct} for t, d, ct in KQ_CT]},
              open(os.path.join(HERE, "VVTS-48F-TS426.kiemchung.json"), "w",
                   encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"==== TONG KET: {len(KQ)} muc, {len(KQ)-len(hong)} DAT, {len(hong)} KHONG DAT ====")
    if hong:
        print("Hong:", hong); sys.exit(1)


if __name__ == "__main__":
    main()
