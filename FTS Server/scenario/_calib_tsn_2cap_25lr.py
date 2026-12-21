"""Hieu chuan TSN-2CAP-25LR: do moc THAT tu mo phong (guide buoc 3).

Probe A (ha canh A321, ILS 25R tu TS426):
  - t_thr     : thoi diem vuot THR 25R (lon < lon_THR, dang bay thap)
  - handoff   : mau dau tien cham dat (alt<20 ft) -- (t, lat, lon, hdg, gs)
                de chuoi MOVE tiep quan DUNG vi tri/thoi diem (guide 4.2)
Probe B (cat canh tu dau 25L, hdg 249): thoi gian tu bat dau lan den khi
  VUOT cuoi_25L (lon < 106.638115) cho tung loai B78X / A321.

Ket qua -> TSN-2CAP-25LR.calib.json (commit duoc, tai lap duoc).
"""
from __future__ import annotations
import json, math, os, subprocess, sys, tempfile

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
FTS = os.path.abspath(os.path.join(HERE, ".."))
R = json.load(open(os.path.join(HERE, "tsn_2cap_25lr_rules.json"), encoding="utf-8"))
D = R["diem"]


def dis_m(p, q):
    dy = (q[0] - p[0]) * 111132.0
    dx = (q[1] - p[1]) * 111320.0 * math.cos(math.radians(p[0]))
    return math.hypot(dx, dy)


def diem_theo_hdg(p, hdg_deg, d_m):
    la = p[0] + d_m * math.cos(math.radians(hdg_deg)) / 111132.0
    lo = p[1] + d_m * math.sin(math.radians(hdg_deg)) / (111320.0 * math.cos(math.radians(p[0])))
    return [la, lo]


def chay_sim(scn_text, ten, t_end):
    scn_path = os.path.join(HERE, f"_PROBE_{ten}.scn")
    open(scn_path, "w", encoding="utf-8", newline="\n").write(scn_text)
    track = os.path.join(tempfile.gettempdir(), f"probe_{ten}.json")
    ma = (
        "import os, sys, json\n"
        "sys.path.insert(0, os.environ['FTS_DIR'])\n"
        "import bluesky as bs\n"
        "bs.init(mode='sim', detached=True)\n"
        f"bs.stack.stack('IC _PROBE_{ten}')\n"
        "bs.sim.op()\n"
        "mau, nl = {}, 0.0\n"
        f"while bs.sim.simt < {t_end}:\n"
        "    bs.sim.step()\n"
        "    t = float(bs.sim.simt)\n"
        "    if t >= nl:\n"
        "        nl += 0.5\n"
        "        for i, acid in enumerate(bs.traf.id):\n"
        "            mau.setdefault(acid, []).append((t, float(bs.traf.lat[i]),\n"
        "                float(bs.traf.lon[i]), float(bs.traf.alt[i])/0.3048,\n"
        "                float(bs.traf.gs[i])/0.514444, float(bs.traf.hdg[i])))\n"
        "json.dump(mau, open(os.environ['TRACK'], 'w'))\n"
    )
    env = {**os.environ, "FTS_DIR": FTS, "TRACK": track,
           "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
    r = subprocess.run([sys.executable, "-c", ma], cwd=FTS, env=env,
                       capture_output=True, text=True, timeout=1200,
                       encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print(r.stderr[-500:]); sys.exit(1)
    out = json.load(open(track))
    os.remove(scn_path)
    return out


def bearing_(p, q):
    import math as m
    dy=(q[0]-p[0])*111132.0; dx=(q[1]-p[1])*111320.0*m.cos(m.radians(p[0]))
    return (m.degrees(m.atan2(dx,dy))+360)%360


def main():
    g5 = diem_theo_hdg(D["TS25R"], bearing_(D["TS25R"], D["TS424"]), 5*1852.0)
    calib = {}
    for t in R["tau_bay"]:
        if "toc_do_tiep_can" not in t:
            continue
        v = t["toc_do_tiep_can"]
        arr = "\n".join([
            "00:00:00.00>DTMULT 1",
            f"00:00:00.00>DEFWPT TS424,{D['TS424'][0]},{D['TS424'][1]}",
            f"00:00:00.00>DEFWPT TS25R,{D['TS25R'][0]},{D['TS25R'][1]}",
            f"00:00:00.00>DEFWPT TSTD,{D['TSTD'][0]},{D['TSTD'][1]}",
            f"00:00:00.00>DEFWPT GATE5NM,{g5[0]:.7f},{g5[1]:.7f}",
            f"00:00:00.00>CRE PROBA,{t['type']},{D['TS426'][0]},{D['TS426'][1]},249,2825,{v['g10']}",
            f"00:00:01.00>ADDWPT PROBA TS424 2025 {v['giua']}",
            f"00:00:01.00>ADDWPT PROBA GATE5NM 1600 {v['g5']}",
            f"00:00:01.00>ADDWPT PROBA TS25R 50 {v['thr']}",
            f"00:00:01.00>ADDWPT PROBA TSTD 0 {v['thr']}",
            "00:00:01.00>LNAV PROBA ON",
            "00:00:01.00>VNAV PROBA ON",
        ]) + "\n"
        mau = chay_sim(arr, f"ARR{t['acid']}", 600)["PROBA"]
        t_thr = next(tt for tt, la, lo, alt, gs, h in mau
                     if lo <= D["TS25R"][1] and alt < 400)
        cham = next((tt, la, lo, h, gs) for tt, la, lo, alt, gs, h in mau if alt < 20)
        calib[t["acid"].lower()] = {
            "t_thr_s": round(t_thr, 1), "t_cham_s": round(cham[0], 1),
            "cham": {"lat": round(cham[1], 7), "lon": round(cham[2], 7),
                     "hdg": round(cham[3], 1), "gs_kt": round(cham[4], 1)}}
        print(f"[A/{t['acid']}] THR t={t_thr:.1f}s | cham t={cham[0]:.1f}s gs={cham[4]:.0f}kt")

    # ---- Probe B: chay da tung loai --------------------------------------
    chains = json.load(open(os.path.join(HERE, "tsn_2cap_25lr_chains.json"), encoding="utf-8"))
    dep_pass = {}
    for typ, run_m, sid in (("B78X", R["lan"]["chay_da_m"]["HEAVY"], "PATMA5P"),
                            ("A321", R["lan"]["chay_da_m"]["MEDIUM"], "NIXIV5A")):
        lift = diem_theo_hdg(D["dau_25L"], R["lan"]["hdg_dau_25L"], run_m)
        dong = ["00:00:00.00>DTMULT 1"]
        for w, (la, lo) in chains["defwpt"].items():
            dong.append(f"00:00:00.00>DEFWPT {w},{la},{lo}")
        dong.append(f"00:00:00.00>CRE PROBB,{typ},{D['dau_25L'][0]},{D['dau_25L'][1]},249,0,0")
        spd_roll = 180 if typ == "B78X" else 160
        dong.append("00:00:01.00>ADDWPT PROBB FLYOVER")
        dong.append(f"00:00:01.00>ADDWPT PROBB {lift[0]},{lift[1]} 35 {spd_roll}")
        dong.append("00:00:01.00>ADDWPT PROBB FLYBY")
        for leg in chains[sid]["route"]:
            w, alt, spd = leg.split(",")
            dong.append(f"00:00:01.00>ADDWPT PROBB {w} {alt} {spd}")
        dong += ["00:00:01.00>LNAV PROBB ON", "00:00:01.00>VNAV PROBB ON",
                 f"00:00:01.00>SPD PROBB {spd_roll}"]
        mb = chay_sim("\n".join(dong) + "\n", f"DEP{typ}", 300)["PROBB"]
        t_roll = next(t for t, la, lo, alt, gs, h in mb if gs > 3)
        t_end = next(t for t, la, lo, alt, gs, h in mb if lo <= D["cuoi_25L"][1])
        dep_pass[typ] = round(t_end - t_roll, 1)
        alt_max = max(x[3] for x in mb)
        assert alt_max > 1000, f"{typ} khong boc len (alt_max={alt_max:.0f} ft)"
        print(f"[B] {typ}: bat dau lan t={t_roll:.1f}s, vuot cuoi 25L sau {dep_pass[typ]:.1f}s")

    calib["dep_vuot_cuoi_25L_s"] = dep_pass
    json.dump(calib, open(os.path.join(HERE, R["san_pham"]["calib"]), "w",
                          encoding="utf-8"), ensure_ascii=False, indent=1)
    print("Da ghi", R["san_pham"]["calib"])


if __name__ == "__main__":
    main()
