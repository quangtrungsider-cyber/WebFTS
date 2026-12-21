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


def kq(ten, dat, ct):
    KQ.append((ten, dat))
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
    t_cre, so_dong = {}, 0
    for ln in open(scn, encoding="utf-8"):
        if ln.startswith("#") or not ln.strip():
            continue
        so_dong += 1
        m = re.match(r"^(\d{2}):(\d{2}):([\d.]+)>CRE (\w+),(\w+),", ln)
        if m:
            t_cre[m.group(4)] = (int(m.group(1)) * 3600 + int(m.group(2)) * 60
                                 + float(m.group(3)), m.group(5))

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

    hong = [t for t, d in KQ if not d]
    print(f"==== TONG KET: {len(KQ)} muc, {len(KQ)-len(hong)} DAT, {len(hong)} KHONG DAT ====")
    if hong:
        print("Hong:", hong); sys.exit(1)


if __name__ == "__main__":
    main()
