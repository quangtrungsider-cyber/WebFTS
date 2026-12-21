"""Hieu chuan VVTS-48F (buoc 3 cua guide) -- do THAT bang mo phong.

Mot luot sim duy nhat tha mot tau "probe" cho moi cap (STAR, loai tau bay)
tai diem dau STAR luc T=0, bay het chuoi (STAR + tiep can chung) voi tinh
nang BADA. Do duoc:
  - ETE(STAR, type)  : thoi gian bay tu diem dau STAR den TS426.
  - quy dao 1 Hz     : de tinh NGUOC vi tri tha cho Che do A.
  - moc qua tung wp  : de biet waypoint nao con lai khi tha giua duong.

Tu do suy ra cho TUNG chuyen ARR trong rules:
  T_target(i) = (i-1) * 150 s
  Neu ETE <= T_target : tha tai diem dau STAR luc T_spawn = T_target - ETE.
  Neu ETE >  T_target : CHE DO A -- tha luc T=0 tai diem tren quy dao co
                        thoi gian con lai den TS426 dung bang T_target.

Ket qua -> VVTS-48F-TS426.calib.json (commit duoc, tai lap duoc).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _tsn48_common import (HERE, KT, TS426, bearing, chuoi_day_du, doc_du_lieu,
                           dong_addwpt, dong_defwpt, kc_m, so_alt)

FTS = os.path.abspath(os.path.join(HERE, ".."))
# Probe phai bay den khi CHAM BANH thi moi do duoc moc ban giao sang pha lan.
# ETE dai nhat (DOVIN 5D) ~2.620 s + ~200 s tiep can = ~2.820 s -> 2.800 s cu
# cat mat 15/24 chuyen (do duoc 21/12), de 3.600 s cho du du tru.
T_END = 3600.0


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
        "        nl += 1.0\n"
        "        for i, acid in enumerate(bs.traf.id):\n"
        "            mau.setdefault(acid, []).append((round(t,1),\n"
        "                round(float(bs.traf.lat[i]),6), round(float(bs.traf.lon[i]),6),\n"
        "                round(float(bs.traf.alt[i])/0.3048), round(float(bs.traf.cas[i])/0.514444),\n"
        "                round(float(bs.traf.hdg[i]),1)))\n"
        "json.dump(mau, open(os.environ['TRACK'], 'w'))\n"
    )
    env = {**os.environ, "FTS_DIR": FTS, "TRACK": track,
           "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
    r = subprocess.run([sys.executable, "-c", ma], cwd=FTS, env=env,
                       capture_output=True, text=True, timeout=3600,
                       encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print(r.stderr[-800:]); sys.exit(1)
    out = json.load(open(track))
    os.remove(scn_path)
    return out


def main():
    rules, chains = doc_du_lieu()
    # 21/12: moi CHUYEN co profile toc do tiep can rieng (quy dinh 3.10.2)
    # -> hieu chuan theo tung chuyen, khong gop theo cap (STAR, loai tau).
    cap = [(a["callsign"], a["star"], a["type"], a.get("toc_do_tiep_can"))
           for a in rules["arr"]]
    print(f"So chuyen can hieu chuan: {len(cap)}")

    dong, da_co, ten_probe = ["00:00:00.00>DTMULT 1",
                              "00:00:00.00>CDMETHOD STATEBASED",
                              "00:00:00.00>RESO OFF"], set(), {}
    for cs, star, typ, td in cap:
        wps = chuoi_day_du(star, chains, td)
        acid = f"P{len(ten_probe):02d}"
        # Ten DEFWPT phai RIENG cho tung chuyen vi toc do khac nhau
        for w in wps:
            w["ten_scn"] = f"{acid}{w['ten_scn']}"[:8]
        for d in dong_defwpt(wps, da_co):
            dong.append(f"00:00:00.00>{d}")
        ten_probe[cs] = (acid, star, typ, td)
        w0, w1 = wps[0], wps[1]
        hdg = bearing((w0["lat"], w0["lon"]), (w1["lat"], w1["lon"]))
        alt0 = so_alt(w0["alt"]) or 20000
        spd0 = w0["spd"] or "280"
        dong.append(f"00:00:00.00>CRE {acid},{typ},{w0['lat']:.6f},{w0['lon']:.6f},"
                    f"{hdg:.1f},{alt0:.0f},{spd0}")
        for d in dong_addwpt(acid, wps[1:]):
            dong.append(f"00:00:01.00>{d}")
        dong.append(f"00:00:01.00>LNAV {acid} ON")
        dong.append(f"00:00:01.00>VNAV {acid} ON")
        # KHONG phat SPD cho tau DANG BAY: lenh SPD khoa quan ly toc do cua
        # VNAV -> tau giu nguyen toc do vao, bo qua moi khong che (do duoc
        # 21/12: 240 kt qua diem khong che 172 kt). CRE da dat toc do ban dau.

    print("Chay mo phong hieu chuan (1 luot, co the 10-20 phut)...")
    mau = chay_sim("\n".join(dong) + "\n", "VVTS48ARR", T_END)

    # --- do ETE + moc qua tung waypoint ---
    do_duoc = {}
    for cs, (acid, star, typ, td_prof) in ten_probe.items():
        ds = mau.get(acid)
        if not ds:
            print(f"  !! {cs} ({star}/{typ}): probe {acid} khong co vet"); continue
        k426 = min(range(len(ds)), key=lambda k: kc_m((ds[k][1], ds[k][2]), TS426))
        d426 = kc_m((ds[k426][1], ds[k426][2]), TS426)
        wps = chuoi_day_du(star, chains, td_prof)
        t_wp = []
        for w in wps:
            kk = min(range(len(ds)), key=lambda k: kc_m((ds[k][1], ds[k][2]), (w["lat"], w["lon"])))
            t_wp.append(ds[kk][0])
        # Moc CHAM BANH + trang thai luc cham: de ban giao sang pha lan MOVE
        # giong TSN-2CAP-25LR (alt < 20 ft, tinh tu sau khi qua TS426).
        k_td = next((k for k in range(k426, len(ds)) if ds[k][3] < 20), None)
        td = None
        if k_td is not None:
            t, la, lo, alt, cas, hdg = ds[k_td]
            td = {"dt_tu_TS426_s": round(t - ds[k426][0], 1), "lat": la, "lon": lo,
                  "hdg": hdg, "gs_kt": cas}
        do_duoc[cs] = {"ete_s": ds[k426][0], "sai_so_m": round(d426),
                       "t_waypoint": t_wp, "vet": ds, "cham": td}
        print(f"  {cs:8s} {star:10s} {typ:5s} {td_prof['g10']}/{td_prof['g5']}kt: "
              f"ETE {ds[k426][0]:7.1f} s (lech {d426:4.0f} m) | cham sau TS426 "
              f"{td['dt_tu_TS426_s'] if td else '?'} s")

    # --- suy ra lich tha cho tung chuyen ARR ---
    ra = {"cap": {}, "chuyen": {}}
    for k, v in do_duoc.items():
        ra["cap"][k] = {"ete_s": v["ete_s"], "sai_so_m": v["sai_so_m"],
                        "cham": v["cham"]}
    # Chay da cua tung loai tau DI do boi script rieng (nhanh, 400 s sim)
    import _calib_vvts48f_dep
    ra["chay_da"] = _calib_vvts48f_dep.do_chay_da(rules, chay_sim)

    for a in rules["arr"]:
        v = do_duoc.get(a["callsign"])
        if not v:
            continue
        tgt, ete, ds = a["T_target_TS426_s"], v["ete_s"], v["vet"]
        if ete <= tgt:
            ra["chuyen"][a["callsign"]] = {
                "che_do": "diem_dau_STAR", "t_spawn_s": round(tgt - ete, 1),
                "ete_s": ete, "wp_bat_dau": 1}
        else:
            tau_ = ete - tgt                       # thoi diem tren vet probe
            k = min(range(len(ds)), key=lambda i: abs(ds[i][0] - tau_))
            t, la, lo, alt, cas, hdg = ds[k]
            con_lai = [i for i, tw in enumerate(v["t_waypoint"]) if tw > t + 1.0]
            ra["chuyen"][a["callsign"]] = {
                "che_do": "A_tha_giua_duong", "t_spawn_s": 0.0, "ete_s": ete,
                "tau_tren_vet_s": round(tau_, 1),
                "vi_tri": {"lat": la, "lon": lo, "alt_ft": alt, "cas_kt": cas, "hdg": hdg},
                "wp_bat_dau": (con_lai[0] if con_lai else len(v["t_waypoint"]) - 1)}

    ra_path = os.path.join(HERE, rules["san_pham"]["calib"])
    json.dump(ra, open(ra_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    n_a = sum(1 for c in ra["chuyen"].values() if c["che_do"].startswith("A_"))
    print(f"\nDa ghi {os.path.basename(ra_path)}: {len(ra['chuyen'])} chuyen "
          f"({n_a} tha giua duong theo Che do A, {len(ra['chuyen'])-n_a} tu diem dau STAR)")


if __name__ == "__main__":
    main()
