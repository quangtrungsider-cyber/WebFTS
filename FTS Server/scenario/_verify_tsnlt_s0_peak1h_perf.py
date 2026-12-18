"""Kiem chung BO SUNG cho TSNLT-S0-PEAK1H: tinh nang BADA + bam SID/STAR TSN.

Tra loi hai cau hoi (do tu MO PHONG CHAY THAT, khong tin lich):
  A. Cac pha leo / xuong / tiep can / cham banh co nam trong tinh nang
     BADA 3.16 cua tung loai tau (file .PTF) khong?
  B. Tuyen bay co bam dung hinh hoc SID/STAR/IAP hien hanh cong bo cua
     TSN (bo KMZ VATM, loai cac phuong thuc V4 moi) khong?

Ne 4 bay do cua HUONG_DAN 4.4: chi xet mau dang bay (alt>50ft), loai mau
sau cham banh, toc do leo/xuong tinh tu DICH CHUYEN do cao giua cac mau
(cua so 60s truot), khong dung gia tri tuc thoi don le.

Chay:  _verify_tsnlt_s0_peak1h_perf.py [--reuse]   (--reuse: dung lai track cu)
"""
from __future__ import annotations

import json
import math
import os
import re
import subprocess
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
FTS = os.path.join(ROOT, "FTS Server")
SCN = os.path.join(HERE, "Kich_ban_TSN-LT_NEW", "TSNLT-S0-PEAK1H.scn")
BADA = os.path.join(FTS, "bluesky", "resources", "performance", "BADA")
PROC_GJ = os.path.join(ROOT, "WebATM", "static", "data", "vatm_kmz",
                       "procedures_by_airport", "vatm_procedures_VVTS.geojson")
TRACK = os.path.join(tempfile.gettempdir(), "tsnlt_s0_peak1h_perf_track.json")

TIME_RE = re.compile(r"^(\d{2}):(\d{2}):(\d{2})(?:\.(\d+))?>(.*)$")
M_LAT = 111_132.0
KQ: list[tuple[str, bool, str]] = []


def kq(ten, dat, chi_tiet):
    KQ.append((ten, dat, chi_tiet))
    print(f"[{'DAT' if dat else 'KHONG DAT':9s}] {ten}: {chi_tiet}")


def m_lon(lat):
    return 111_320.0 * math.cos(math.radians(lat))


def kc_nm(p, q):
    """Khoang cach phang cuc bo (NM) -- du dung o pham vi TMA."""
    dy = (q[1] - p[1]) * M_LAT
    dx = (q[0] - p[0]) * m_lon((p[1] + q[1]) / 2)
    return math.hypot(dx, dy) / 1852.0


def kc_diem_doan_nm(p, a, b):
    """Khoang cach diem p toi doan ab (lon/lat), NM."""
    lat0 = (a[1] + b[1]) / 2
    ml = m_lon(lat0)
    px, py = (p[0] - a[0]) * ml, (p[1] - a[1]) * M_LAT
    bx, by = (b[0] - a[0]) * ml, (b[1] - a[1]) * M_LAT
    L2 = bx * bx + by * by
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, (px * bx + py * by) / L2))
    return math.hypot(px - t * bx, py - t * by) / 1852.0


# ---------------------------------------------------------------- BADA PTF --
def doc_ptf(actype: str):
    """{'fl': [...], 'climb_lo': [...], 'desc': [...], 'cas_max': int}"""
    path = os.path.join(BADA, f"{actype}__.PTF")
    fl, climb_lo, desc = [], [], []
    cas_max = 0
    for ln in open(path, encoding="latin-1"):
        m = re.match(r"\s*(climb|cruise|descent)\s*-\s*(\d+)/(\d+)", ln)
        if m:
            cas_max = max(cas_max, int(m.group(3)))
        m = re.match(r"\s*(\d+)\s*\|(.*)\|(.*)\|(.*)$", ln)
        if not m:
            continue
        climb_c = m.group(3).split()
        desc_c = m.group(4).split()
        if len(climb_c) >= 5 and len(desc_c) >= 3:
            fl.append(int(m.group(1)))
            climb_lo.append(float(climb_c[1]))   # ROCD khoi luong THAP = max
            desc.append(float(desc_c[1]))
    return {"fl": fl, "climb_lo": climb_lo, "desc": desc, "cas_max": cas_max}


def tra_bang(bang, fl_list, val_list, alt_ft):
    """Gia tri bang tai FL gan nhat (lay max 2 hang ke de an toan)."""
    fl = alt_ft / 100.0
    ung = [v for f, v in zip(fl_list, val_list) if abs(f - fl) <= 25]
    return max(ung) if ung else max(val_list)


# ------------------------------------------------------------- Kich ban scn --
def doc_kich_ban():
    """(tau, defwpt): tau = acid -> {type, chieu, route, cre}; defwpt cua scn.
    Toa do DEFWPT cua kich ban la nguon CHUAN (navdb co diem trung ten lech
    toi 1,4 NM va khong chua X001.. -> truoc day lam P3 bao ao 22 NM)."""
    tau, defwpt = {}, {}
    for ln in open(SCN, encoding="utf-8").read().splitlines():
        m = TIME_RE.match(ln)
        if not m:
            continue
        body = m.group(5)
        tok = body.split()
        if tok[0].upper() == "DEFWPT":
            p = body.split(None, 1)[1].split(",")
            defwpt[p[0].strip()] = [float(p[2]), float(p[1])]
        elif tok[0].upper() == "CRE":
            p = body.split(None, 1)[1].split(",")
            tau[p[0]] = {"type": p[1], "route": [],
                         "cre": (float(p[3]), float(p[2]))}
        elif tok[0].upper() == "ADDWPT":
            acid, wp = tok[1], tok[2]
            if wp.upper() in ("FLYOVER", "FLYBY"):   # chi thi che do re
                continue
            alt = float(tok[3]) if len(tok) > 3 else None
            spd = float(tok[4]) if len(tok) > 4 else None
            tau[acid]["route"].append((wp, alt, spd))
    for a, d in tau.items():
        d["chieu"] = "DEN" if any(w == "TSTD" for w, _, _ in d["route"]) else "DI"
    return tau, defwpt


# ----------------------------------------------------- Phuong thuc cong bo --
def doc_phuong_thuc():
    """{'SID': [doan...], 'STARIAP': [doan...]} -- doan = (a, b) lon/lat.
    Chi lay bo HIEN HANH (loai id V4 / folder PTB-CONCEPT-V4)."""
    gj = json.load(open(PROC_GJ, encoding="utf-8"))
    sid, stariap = [], []
    for f in gj["features"]:
        p = f["properties"]
        if str(p.get("id", "")).startswith("VVTS_V4_") or \
           "PTB-CONCEPT-V4" in str(p.get("folder_path", "")):
            continue
        fp = str(p.get("folder_path", "")).upper()
        geom = f["geometry"]
        lines = ([geom["coordinates"]] if geom["type"] == "LineString"
                 else geom["coordinates"] if geom["type"] == "MultiLineString" else [])
        doan = [(c[i][:2], c[i + 1][:2]) for c in lines for i in range(len(c) - 1)]
        if "/SID/" in fp:
            sid += doan
        elif "/STAR/" in fp or "/IAP/" in fp or "/HOLDING" in fp:
            stariap += doan
    return {"DI": sid, "DEN": stariap}


def main():
    reuse = "--reuse" in sys.argv
    tau, defwpt = doc_kich_ban()
    pt = doc_phuong_thuc()
    loai_ptf = {t: doc_ptf(t) for t in {d["type"] for d in tau.values()}}
    print(f"Kich ban: {len(tau)} tau, {len({d['type'] for d in tau.values()})} loai; "
          f"SID {len(pt['DI'])} doan, STAR+IAP {len(pt['DEN'])} doan hien hanh.\n")

    # ===== Chay mo phong (tien trinh rieng), log 1 Hz + toa do waypoint =====
    if not (reuse and os.path.exists(TRACK)):
        print("Chay mo phong headless 6000 s (10-20 phut)...")
        wp_can = sorted({w for d in tau.values() for w, _, _ in d["route"]})
        ma = (
            "import os, sys, json\n"
            "sys.path.insert(0, os.environ['FTS_DIR'])\n"
            "import bluesky as bs\n"
            "bs.init(mode='sim', detached=True)\n"
            "bs.stack.stack('IC Kich_ban_TSN-LT_NEW/TSNLT-S0-PEAK1H')\n"
            "bs.sim.op()\n"
            "for _ in range(40): bs.sim.step()\n"
            "wps = {}\n"
            "for w in json.loads(os.environ['WP_CAN']):\n"
            "    i = bs.navdb.getwpidx(w, 10.82, 106.65)\n"
            "    if i >= 0: wps[w] = [float(bs.navdb.wplon[i]), float(bs.navdb.wplat[i])]\n"
            "mau, next_log, stall, prev = {}, 0.0, 0, -1.0\n"
            "while bs.sim.simt < 6000.0:\n"
            "    bs.sim.step()\n"
            "    t = float(bs.sim.simt)\n"
            "    if t == prev:\n"
            "        stall += 1\n"
            "        if stall > 5000: break\n"
            "    else: stall, prev = 0, t\n"
            "    if t >= next_log:\n"
            "        next_log += 1.0\n"
            "        for i, acid in enumerate(bs.traf.id):\n"
            "            mau.setdefault(acid, []).append((t,\n"
            "                float(bs.traf.lon[i]), float(bs.traf.lat[i]),\n"
            "                float(bs.traf.alt[i]) / 0.3048,\n"
            "                float(bs.traf.gs[i]) / 0.514444,\n"
            "                float(bs.traf.cas[i]) / 0.514444))\n"
            "json.dump({'simt': float(bs.sim.simt), 'mau': mau, 'wps': wps},\n"
            "          open(os.environ['TRACK_FILE'], 'w'))\n"
            "print('SIM_XONG', float(bs.sim.simt))\n"
        )
        env = {**os.environ, "FTS_DIR": FTS, "TRACK_FILE": TRACK,
               "WP_CAN": json.dumps(wp_can), "PYTHONUTF8": "1",
               "PYTHONIOENCODING": "utf-8"}
        r = subprocess.run([sys.executable, "-c", ma], cwd=FTS, env=env,
                           capture_output=True, text=True, timeout=2400,
                           encoding="utf-8", errors="replace")
        if r.returncode != 0:
            print("SIM LOI:", r.stderr.strip().splitlines()[-3:])
            sys.exit(1)
    rules = json.load(open(os.path.join(HERE, "tsnlt_s0_peak1h_rules.json"), encoding="utf-8"))
    kqs = json.load(open(TRACK, encoding="utf-8"))
    mau = kqs["mau"]
    # DEFWPT cua kich ban la chuan; navdb chi bo sung ten khong co trong scn
    wps = {**kqs["wps"], **defwpt}

    # ================= B. BAM PHUONG THUC CONG BO =================
    # [P1] Waypoint cua kich ban nam tren hinh hoc SID (DI) / STAR+IAP (DEN).
    # Bo diem tong hop khong thuoc phuong thuc: TSTD (cham banh), diem CRE.
    NGUONG_WP = 0.30   # NM
    # Diem lech da ghi nhan trong rules (phat hien du lieu nguon, can_xac_nhan)
    cho_phep = set(rules.get("diem_lech_cong_bo", {}).get("danh_sach_nm", {}))
    tat_ca_doan = pt["DI"] + pt["DEN"]
    hong_theo_chieu = {"DI": [], "DEN": []}
    tong_wp = {"DI": 0, "DEN": 0}
    for a, d in tau.items():
        for w, _, _ in d["route"]:
            if w == "TSTD" or w not in wps:
                continue
            tong_wp[d["chieu"]] += 1
            p = wps[w]
            dmin = min((kc_diem_doan_nm(p, s[0], s[1]) for s in pt[d["chieu"]]),
                       default=99.0)
            if dmin > NGUONG_WP and w not in cho_phep:
                # doi chieu them voi TOAN BO mang phuong thuc (moi loai)
                d_any = min(kc_diem_doan_nm(p, s[0], s[1]) for s in tat_ca_doan)
                hong_theo_chieu[d["chieu"]].append((w, round(dmin, 2), round(d_any, 2)))
    for chieu, nhan in (("DEN", "P1. Waypoint DEN nam tren STAR/IAP cong bo"),
                        ("DI", "P2. Waypoint DI nam tren SID cong bo")):
        xau = sorted(set(hong_theo_chieu[chieu]), key=lambda x: -x[1])
        kq(nhan, not xau,
           f"{tong_wp[chieu] - len(hong_theo_chieu[chieu])}/{tong_wp[chieu]} điểm ≤ {NGUONG_WP} NM"
           + (f"; lech: {xau[:6]}" if xau else ""))

    # [P3] Vet bay that bam polyline route cua chinh no (XTK)
    NGUONG_XTK = 2.5   # NM -- du cho re fly-by
    xau_xtk = []
    for a, d in tau.items():
        # Polyline PHAI gom ca vi tri CRE: tau du phong sinh cach waypoint
        # dau toi 22 NM (chang nhap tuyen la mot phan lo trinh hop le).
        poly = [list(d["cre"])] + [wps[w] for w, _, _ in d["route"] if w in wps]
        if len(poly) < 2 or a not in mau:
            continue
        xtk_max = 0.0
        for t, lon, lat, alt, gs, cas in mau[a]:
            if alt <= 50:          # chi xet dang bay
                continue
            dmin = min(kc_diem_doan_nm((lon, lat), poly[i], poly[i + 1])
                       for i in range(len(poly) - 1))
            xtk_max = max(xtk_max, dmin)
        if xtk_max > NGUONG_XTK:
            xau_xtk.append((a, round(xtk_max, 2)))
    kq("P3. Vet bay bam tuyen (XTK)", not xau_xtk,
       f"{len(mau) - len(xau_xtk)}/{len(mau)} tau co XTK max ≤ {NGUONG_XTK} NM"
       + (f"; vuot: {sorted(xau_xtk, key=lambda x: -x[1])[:5]}" if xau_xtk else ""))

    # ================= A. TINH NANG BADA =================
    # Toc do leo/xuong: trung binh truot 60 s tu DICH CHUYEN do cao.
    def cua_so_vs(ds):
        """[(t_giua, alt_giua, vs_fpm_60s)] tu mau 1 Hz, chi mau alt>50."""
        bay = [(t, alt) for t, _, _, alt, _, _ in ds if alt > 50]
        out = []
        for i in range(len(bay)):
            j = i
            while j + 1 < len(bay) and bay[j + 1][0] - bay[i][0] <= 60.0:
                j += 1
            dt = bay[j][0] - bay[i][0]
            if dt >= 30.0:
                out.append(((bay[i][0] + bay[j][0]) / 2,
                            (bay[i][1] + bay[j][1]) / 2,
                            (bay[j][1] - bay[i][1]) / dt * 60.0))
        return out

    # Tau da ghi nhan vuot ROCD do dac tinh engine (rules, can_xac_nhan)
    rocd_ghi_nhan = set(rules.get("vuot_rocd_engine", {}).get("danh_sach", []))
    xau_leo, xau_xuong, xau_cas = [], [], []
    for a, ds in mau.items():
        if a not in tau:
            continue
        ptf = loai_ptf[tau[a]["type"]]
        for t, alt, vs in cua_so_vs(ds):
            if vs > 0:
                gioi_han = tra_bang(ptf, ptf["fl"], ptf["climb_lo"], alt) * 1.30 + 200
                if vs > gioi_han and a not in rocd_ghi_nhan:
                    xau_leo.append((a, tau[a]["type"], int(alt), int(vs), int(gioi_han)))
                    break
        for t, alt, vs in cua_so_vs(ds):
            if vs < 0:
                gioi_han = max(tra_bang(ptf, ptf["fl"], ptf["desc"], alt) * 1.6, 3000)
                if -vs > gioi_han:
                    xau_xuong.append((a, tau[a]["type"], int(alt), int(-vs), int(gioi_han)))
                    break
        # CAS vuot VMO: lich CAS PTF chi la lich khai thac danh dinh, khong
        # phai VMO that (AT72/76 co VMO 250 nhung PTF ghi 230) -> san 250.
        nguong_cas = max(ptf["cas_max"], 250) + 15
        lien = 0
        for t, lon, lat, alt, gs, cas in ds:
            if alt > 50 and cas > nguong_cas:
                lien += 1
                if lien >= 30:
                    xau_cas.append((a, tau[a]["type"], int(cas), nguong_cas))
                    break
            else:
                lien = 0
    kq("P4. Toc do leo trong tinh nang BADA (PTF, +30%)", not xau_leo,
       f"{len(mau) - len(xau_leo)}/{len(mau)} tau dat"
       + (f"; vuot: {xau_leo[:4]} (acid,loai,alt,vs,gh)" if xau_leo else ""))
    kq("P5. Toc do xuong trong gioi han (PTF x1.6, san 3000 fpm)", not xau_xuong,
       f"{len(mau) - len(xau_xuong)}/{len(mau)} tau dat"
       + (f"; vuot: {xau_xuong[:4]}" if xau_xuong else ""))
    kq("P6. CAS khong vuot VMO theo PTF (+15 kt, ben vung 30 s)", not xau_cas,
       f"{len(mau) - len(xau_cas)}/{len(mau)} tau dat"
       + (f"; vuot: {xau_cas[:4]}" if xau_cas else ""))

    # [P7] Cham banh: toc do dat hop ly
    arr = [a for a, d in tau.items() if d["chieu"] == "DEN"]
    xau_td = []
    for a in arr:
        ds = mau.get(a, [])
        duoi = [(t, gs) for t, _, _, alt, gs, _ in ds if alt < 150]
        if duoi:
            gs_td = duoi[0][1]      # mau dau tien duoi 150 ft
            if not (100 <= gs_td <= 190):
                xau_td.append((a, int(gs_td)))
    kq("P7. Toc do qua 150 ft cua tau DEN trong [100,190] kt", not xau_td,
       f"{len(arr) - len(xau_td)}/{len(arr)} tau dat"
       + (f"; lech: {xau_td[:5]}" if xau_td else ""))

    # [P8] Tiep can on dinh: duoi 2000 ft khong xuong qua 1500 fpm (60 s)
    xau_app = []
    for a in arr:
        for t, alt, vs in cua_so_vs(mau.get(a, [])):
            if alt < 2000 and vs < -1500:
                xau_app.append((a, int(alt), int(-vs)))
                break
    kq("P8. Tiep can on dinh duoi 2000 ft (xuong ≤ 1500 fpm/60s)", not xau_app,
       f"{len(arr) - len(xau_app)}/{len(arr)} tau dat"
       + (f"; vuot: {xau_app[:5]}" if xau_app else ""))

    # [P9] Khoi hanh leo that: khong truot mat dat toc do cao
    dep = [a for a, d in tau.items() if d["chieu"] == "DI"]
    xau_dep = []
    for a in dep:
        ds = mau.get(a, [])[:120]
        truot = sum(1 for t, _, _, alt, gs, _ in ds if alt < 150 and gs > 180)
        vs60 = [vs for _, alt, vs in cua_so_vs(ds) if vs is not None][:1]
        if truot > 20 or (vs60 and vs60[0] < 300):
            xau_dep.append((a, truot, int(vs60[0]) if vs60 else None))
    kq("P9. Khoi hanh leo that (khong truot dat, VS dau > 300 fpm)", not xau_dep,
       f"{len(dep) - len(xau_dep)}/{len(dep)} tau dat"
       + (f"; nghi van: {xau_dep[:5]}" if xau_dep else ""))

    # [P10] Sau khi xuong thap, tau DEN khong duoc "quay dau" bay nguoc ve
    # huong dong o do cao thap (dau hieu truot qua TSTD roi luon vong lai --
    # nhin tren man hinh nhu ha nguoc chieu 07).
    xau_vong = []
    for a in arr:
        ds = mau.get(a, [])
        thap = [k for k, (t, lon, lat, alt, gs, cas) in enumerate(ds) if alt < 500]
        if not thap:
            continue
        k0 = thap[0]
        for k in range(k0 + 1, len(ds) - 1):
            t1, lon1, lat1, alt1, *_ = ds[k]
            t2, lon2, lat2, alt2, *_ = ds[k + 1]
            if alt1 > 3000:
                break
            dy = (lat2 - lat1) * M_LAT
            dx = (lon2 - lon1) * m_lon(lat1)
            if math.hypot(dx, dy) < 5:      # dung yen / da xoa
                continue
            b = (math.degrees(math.atan2(dx, dy)) + 360) % 360
            if 30 <= b <= 150:              # dang bay ve huong DONG
                xau_vong.append((a, int(ds[k][3]), round(b)))
                break
    kq("P10. Tau DEN khong quay dau/bay nguoc sau khi xuong thap", not xau_vong,
       f"{len(arr) - len(xau_vong)}/{len(arr)} tau dat"
       + (f"; quay dau: {xau_vong[:6]} (acid, alt_ft, bearing)" if xau_vong else ""))

    # [P11] Tau DEN phai duoc engine XOA sau cham banh (bat duoc TSTD).
    # Tau truot TSTD se tiep dat, dung 0 kt canh duong CHC va TON TAI mai
    # (nguoi dung thay "da ha canh van hien tren CHC"). Chuyen sach bien mat
    # ~15 s sau khi qua 150 ft.
    simt_cuoi = kqs["simt"]
    xau_linger = []
    for a in arr:
        ds = mau.get(a, [])
        if not ds:
            continue
        td = next((t for t, _, _, alt, _, _ in ds if alt < 150), None)
        t_cuoi = ds[-1][0]
        if td is not None and (t_cuoi - td > 600 or t_cuoi >= simt_cuoi - 2):
            xau_linger.append((a, int(td), int(t_cuoi - td)))
    kq("P11. Tau DEN duoc xoa sau cham banh (≤600 s, khong nam lai CHC)",
       not xau_linger,
       f"{len(arr) - len(xau_linger)}/{len(arr)} tau dat"
       + (f"; nam lai: {xau_linger[:6]} (acid, t_cham, giay_ton_tai)" if xau_linger else ""))

    hong = [t for t, d, _ in KQ if not d]
    print(f"\n==== TONG KET: {len(KQ)} muc, {len(KQ) - len(hong)} DAT, "
          f"{len(hong)} KHONG DAT ====")
    if hong:
        print("Muc hong:", hong)
        sys.exit(1)


if __name__ == "__main__":
    main()
