"""Kiem chung DOC LAP kich ban VVLT-2CHUYEN-23R23L.

DOC LAP nghia la: tu doc vvlt_2chuyen_rules.json, tu doc lai KML/geojson/
routing_network, tu dung lai do thi ke, tu tinh khoang cach bang cong thuc KHAC
generator (WGS-84 thay vi cau ban kinh 6 371 km). KHONG import mot ham nao cua
_gen_vvlt_2chuyen.py -- goi lai ham cua bo sinh thi chi chung minh bo sinh nhat
quan voi chinh no (nguyen tac 3 cua huong dan).

Chay:
  ... _verify_vvlt_2chuyen.py --static   kiem nhanh tren lich (vai giay)
  ... _verify_vvlt_2chuyen.py            kiem day du, co chay mo phong that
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
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
FTS = os.path.abspath(os.path.join(HERE, ".."))

TEN = "VVLT-2CHUYEN-23R23L"
FT_PER_M = 1 / 0.3048
KT_MPS = 1852.0 / 3600.0

# WGS-84 -- cong thuc KHAC generator (generator dung cau R=6371 km)
A_WGS, F_WGS = 6378137.0, 1 / 298.257223563

KQ = []


def kiem(ten, dat, ct=""):
    KQ.append((ten, bool(dat), ct))


def m_per_deg(lat):
    e2 = F_WGS * (2 - F_WGS)
    s = math.sin(math.radians(lat))
    w = math.sqrt(1 - e2 * s * s)
    return (A_WGS * (1 - e2) / w ** 3 * math.pi / 180.0,
            A_WGS / w * math.cos(math.radians(lat)) * math.pi / 180.0)


ML, MO = m_per_deg(10.7844444)


def d_m(la1, lo1, la2, lo2):
    return math.hypot((la2 - la1) * ML, (lo2 - lo1) * MO)


def doc(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def t_giay(s):
    h, m, sec = s.split(":")
    return int(h) * 3600 + int(m) * 60 + float(sec)


def chay_sim(scn_name, t_end):
    # scn_name la duong dan tuong doi cho lenh IC (co the chua '/'), nen phai
    # lam sach truoc khi dung lam ten file track.
    nhan = re.sub(r"[^A-Za-z0-9_.-]", "_", scn_name)
    track = os.path.join(tempfile.gettempdir(), f"verify_{nhan}.json")
    ma = (
        "import os, sys, json\n"
        "sys.path.insert(0, os.environ['FTS_DIR'])\n"
        "import bluesky as bs\n"
        "bs.init(mode='sim', detached=True)\n"
        f"bs.stack.stack('IC {scn_name}')\n"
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
        "                float(bs.traf.gs[i])/0.514444))\n"
        "json.dump(mau, open(os.environ['TRACK'], 'w'))\n"
    )
    env = {**os.environ, "FTS_DIR": FTS, "TRACK": track,
           "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
    r = subprocess.run([sys.executable, "-c", ma], cwd=FTS, env=env,
                       capture_output=True, text=True, timeout=3600,
                       encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print(r.stderr[-800:])
        sys.exit(1)
    return doc(track)


def main():
    tinh_thoi = "--static" in sys.argv
    r = doc(os.path.join(HERE, "vvlt_2chuyen_rules.json"))
    calib_p = os.path.join(HERE, r["san_pham"]["calib"])
    calib = doc(calib_p) if os.path.exists(calib_p) else {}
    scn_p = os.path.join(HERE, r["san_pham"]["scn"])
    lines = [ln.rstrip("\n") for ln in open(scn_p, encoding="utf-8")]
    body = [ln for ln in lines if not ln.startswith("#") and ">" in ln]
    acid_a = r["tau_bay"]["den"]["callsign"]
    acid_d = r["tau_bay"]["di"]["callsign"]

    # ---------- 01-04 cau truc file
    ts = [ln.split(">", 1)[0] for ln in body]
    kiem("01 sap theo moc thoi gian", ts == sorted(ts))
    kiem("02 DTMULT dat tai 00:00:00", any(x.startswith("00:00:00") and "DTMULT" in x for x in body))
    for ac in (acid_a, acid_d):
        i_cre = next((i for i, x in enumerate(body) if f">CRE {ac}" in x), None)
        i_add = [i for i, x in enumerate(body) if f"ADDWPT {ac}" in x]
        kiem(f"03 {ac}: CRE truoc ADDWPT", i_cre is not None and i_add and min(i_add) > i_cre)
    kiem("04 khong co dong '<acid> DEL <acid>'",
         not [ln for ln in body if re.search(r">\s*(\w+)\s+DEL\s+\1\b", ln)])

    # ---------- 05 moi ADDWPT deu co toc do (bay VMO)
    xau = [ln for ln in body if "ADDWPT" in ln and len(ln.split(">", 1)[1].split(",")) < 4]
    kiem("05 moi ADDWPT deu co toc do", not xau, f"{xau[:3]}")

    # ---------- 06-07 chuoi MOVE
    mv = {}
    for ln in body:
        m = re.match(r"([\d:.]+)>MOVE (\w+),([-\d.]+),([-\d.]+),\d+,([-\d.]+),([-\d.]+)", ln)
        if m:
            mv.setdefault(m.group(2), []).append(
                (t_giay(m.group(1)), float(m.group(3)), float(m.group(4)), float(m.group(6))))
    for ac, v in mv.items():
        v.sort()
        khe = max(b[0] - a[0] for a, b in zip(v, v[1:], strict=False))
        kiem(f"06 {ac}: khe MOVE <= 0,5 s", khe <= 0.51, f"khe lon nhat {khe:.2f} s")
        kiem(f"07 {ac}: lenh MOVE cuoi 0 kt", abs(v[-1][3]) < 0.01, f"{v[-1][3]} kt")

    # ---------- 08 SPD chi phat cho tau dung yen tren mat dat
    spd = [ln for ln in body if re.search(r">SPD ", ln)]
    xau2 = []
    for ln in spd:
        ac = ln.split(">SPD ")[1].split(",")[0]
        t = t_giay(ln.split(">")[0])
        v = mv.get(ac, [])
        # CHI xet lenh MOVE phat TRUOC HAN. Lenh MOVE cung moc thoi gian voi SPD
        # la trang thai KE TIEP chu khong phai trang thai truoc do: HVN1231 duoc
        # CRE voi 0 kt luc 00:00:30.00, SPD luc 30.50, va MOVE dau cung o 30.50.
        # Dung '<=' se gop nham lenh nay va bao dong gia (bay muc 4.4).
        truoc = [x for x in v if x[0] < t]
        if truoc and truoc[-1][3] > 1.0:
            xau2.append(ln)
    kiem("08 SPD chi cho tau dung yen", not xau2, f"{xau2[:2]}")

    # ---------- 09 phat lai VNAV ~20 s sau SPD cho tau cat canh
    t_spd = [t_giay(ln.split(">")[0]) for ln in body if f">SPD {acid_d}" in ln]
    t_vnav = [t_giay(ln.split(">")[0]) for ln in body if f">VNAV {acid_d} ON" in ln]
    co = any(15.0 <= tv - tsp <= 30.0 for tsp in t_spd for tv in t_vnav)
    kiem("09 VNAV phat lai 15-30 s sau SPD", co, f"SPD={t_spd} VNAV={t_vnav}")

    # ---------- 10-11 toa do nguong doc lap tu runway_labels.geojson
    rl = doc(os.path.join(REPO, "FTS Server", "data", "aerodrome_layout", "datasets",
                          "vietnam_kml_layout", "normalized", "airports", "VVLT",
                          "runway_labels.geojson"))
    thr = {}
    for f in rl["features"]:
        nm = str(f["properties"].get("name", ""))
        if nm.startswith("THR "):
            thr[nm[4:]] = f["geometry"]["coordinates"]
    for rw in ("23R", "23L"):
        g = r["duong_chc"][rw]
        k = thr.get(rw)
        ok = k and d_m(g["nguong_lat"], g["nguong_lon"], k[1], k[0]) < 1.0
        kiem(f"10 nguong {rw} khop runway_labels", ok,
             f"lech {d_m(g['nguong_lat'], g['nguong_lon'], k[1], k[0]):.2f} m" if k else "khong thay")
    kiem("11 hai CHC dai 4000 m +/- 2 m",
         abs(d_m(r["duong_chc"]["23R"]["nguong_lat"], r["duong_chc"]["23R"]["nguong_lon"],
                 r["duong_chc"]["23R"]["der_lat"], r["duong_chc"]["23R"]["der_lon"]) - 4000.0) < 2.0)

    # ---------- 12-14 chuoi nut lan: dung lai ke tu 09b
    net = doc(os.path.join(REPO, "FTS Server", "data", "aerodrome_layout", "datasets",
                           "vietnam_kml_layout", "normalized", "airports", "VVLT",
                           "routing_network.json"))
    ke = {}
    for e in net["edges"]:
        ke.setdefault(e["tu"], set()).add(e["den"])
        if e["huong"] == "BI_DIR":
            ke.setdefault(e["den"], set()).add(e["tu"])
    c_in = r["lan_mat_dat"]["den_23R"]["ghep_tuyen"]["chuoi_nut_ket_qua"]
    c_out = [f"STAND_{r['ben_do']['di']['id']}"] + \
        r["lan_mat_dat"]["di_23L"]["ghep_tuyen"]["chuoi_nut_ket_qua"][1:]
    for ten, c in (("den", c_in), ("di", c_out)):
        t = [f"{a}->{b}" for a, b in zip(c, c[1:], strict=False)
             if not a.startswith("STAND_") and not b.startswith("STAND_")
             and b not in ke.get(a, set())]
        kiem(f"12 chuoi lan '{ten}' du canh co huong", not t, f"{t[:3]}")
    kiem("13 hai tuyen lan khong dung chung nut", not (set(c_in) & set(c_out)),
         f"{sorted(set(c_in) & set(c_out))}")
    kiem("14 hai chuyen o hai ben khac nhau",
         r["ben_do"]["den"]["id"] != r["ben_do"]["di"]["id"])

    # ---------- 14b ConOps V4: tuyen ARR 23R mac dinh PHAI cat ngang theo TX08
    ov = os.path.join(HERE, "vvlt_conops_v4_overrides.json")
    if os.path.exists(ov):
        qua_chinh = {"N_A2_HOLD_N", "N_B10_HOLD"} <= set(c_in)
        qua_du_phong = {"N_A1_HOLD_N", "N_B12_HOLD"} <= set(c_in)
        kiem("14b ARR 23R di qua cap cat ngang TX08", qua_chinh or qua_du_phong,
             f"chinh={qua_chinh} du_phong={qua_du_phong}")
        kiem("14c ARR 23R KHONG di vong tranh End-Around",
             not ({"N_WEAR_B", "N_EEAR_B"} & set(c_in)),
             f"{sorted({'N_WEAR_B', 'N_EEAR_B'} & set(c_in))}")
        # canh cat ngang phai mang khoa duong CHC TX08
        khoa = set()
        for a, b in zip(c_in, c_in[1:], strict=False):
            for e in net["edges"]:
                if {e["tu"], e["den"]} == {a, b} and e["khoa_xung_dot"]:
                    khoa.add(e["khoa_xung_dot"])
        kiem("14d kich hoat khoa TX08_RWY_05R_23L", "TX08_RWY_05R_23L" in khoa,
             f"khoa tren tuyen: {sorted(khoa)}")

    # ---------- 15 ma ICAO moi canh tren tuyen >= Code E
    thu_tu = {"C": 1, "D": 2, "E": 3, "F": 4}
    can = thu_tu[r["ben_do"]["den"]["ma_icao_max"]]
    nho = []
    for c in (c_in, c_out):
        for a, b in zip(c, c[1:], strict=False):
            for e in net["edges"]:
                if {e["tu"], e["den"]} == {a, b} and thu_tu.get(e["ma_icao_max"], 9) < can:
                    nho.append(f"{e['id']}({e['ma_icao_max']})")
    kiem("15 moi canh tren tuyen chiu duoc Code E", not nho, f"{nho[:3]}")

    # ---------- 16-18 ho so do cao cua chuyen den
    add_a = [ln.split(">", 1)[1] for ln in body if f"ADDWPT {acid_a}," in ln]
    alt_a = [float(x.split(",")[-2]) for x in add_a]
    kiem("16 cao do chuyen den don dieu GIAM", all(a >= b for a, b in zip(alt_a, alt_a[1:], strict=False)),
         f"{alt_a}")
    thr_ft = r["duong_chc"]["23R"]["nguong_elev_m"] * FT_PER_M
    tch = r["phuong_thuc"]["den"]["doan_ha_cuoi"]["tch_ft"]
    i_rw = next((i for i, x in enumerate(add_a) if x.split(",")[1] == "RW23R"), None)
    kiem("17 cao do tai nguong = THR + TCH", i_rw is not None and
         abs(alt_a[i_rw] - (thr_ft + tch)) < 2.0,
         f"{alt_a[i_rw] if i_rw is not None else '?'} vs {thr_ft + tch:.0f}")
    # goc ha thuc te tren doan cuoi
    if i_rw is not None and i_rw >= 1:
        p_truoc = add_a[i_rw - 1].split(",")
        la0, lo0 = float(p_truoc[1]), float(p_truoc[2])
        dd = d_m(la0, lo0, r["duong_chc"]["23R"]["nguong_lat"], r["duong_chc"]["23R"]["nguong_lon"])
        goc = math.degrees(math.atan2((alt_a[i_rw - 1] - alt_a[i_rw]) / FT_PER_M, dd))
        kiem("18 goc ha doan cuoi ~ 3 do", abs(goc - 3.0) < 0.3, f"{goc:.2f} do")

    # ---------- 19-20 chuyen di: SID
    add_d = [ln.split(">", 1)[1] for ln in body if f"ADDWPT {acid_d}," in ln]
    alt_d = [float(x.split(",")[-2]) for x in add_d]
    # phep kiem re tien cua muc 4.3: cao do doc chuoi SID khong duoc GIAM
    kiem("19 cao do chuoi SID don dieu KHONG GIAM",
         all(a <= b for a, b in zip(alt_d, alt_d[1:], strict=False)), f"{alt_d}")
    cre_d = next(x for x in body if f">CRE {acid_d}," in x).split(",")
    ben = r["ben_do"]["di"]
    s_di = net["stands"][ben["id"]]
    kiem("20 chuyen di sinh dung tai ben",
         d_m(float(cre_d[2]), float(cre_d[3]), s_di["lat"], s_di["lon"]) < 2.0)

    # ---------- 21 diem chuyen giao MOVE khop vi tri calib (t_cham + 0,5 s)
    if calib.get("lat_chuyen_giao"):
        v = sorted(mv[acid_a])
        d = d_m(v[0][1], v[0][2], calib["lat_chuyen_giao"], calib["lon_chuyen_giao"])
        kiem("21 MOVE dau khop vi tri tau tai t+0,5 s", d < 5.0, f"lech {d:.2f} m")
    else:
        kiem("21 MOVE dau khop vi tri tau tai t+0,5 s", False, "chua hieu chuan")

    # ---------- 22 diem cuoi chuoi MOVE dung tai ben/diem vao CHC
    s_den = net["stands"][r["ben_do"]["den"]["id"]]
    va = sorted(mv[acid_a])
    kiem("22 chuyen den dung dung tai ben",
         d_m(va[-1][1], va[-1][2], s_den["lat"], s_den["lon"]) < 2.0,
         f"lech {d_m(va[-1][1], va[-1][2], s_den['lat'], s_den['lon']):.2f} m")
    nb = net["nodes"]["N_B1_23L"]
    vd = sorted(mv[acid_d])
    kiem("23 chuyen di dung tai diem vao CHC 23L",
         d_m(vd[-1][1], vd[-1][2], nb["lat"], nb["lon"]) < 5.0,
         f"lech {d_m(vd[-1][1], vd[-1][2], nb['lat'], nb['lon']):.2f} m")

    # ---------- 24 phan cach hai tau khi cung tren mat dat
    dai = 66.80  # A359, AIRCRAFT_LENGTH_M trong _gen_kb5_1hour.py
    can_m = dai + 20.0
    ta = {round(t, 1): (la, lo) for t, la, lo, _s in va}
    gan = []
    for t, la, lo, _s in vd:
        q = ta.get(round(t, 1))
        if q and d_m(la, lo, q[0], q[1]) < can_m:
            gan.append((t, round(d_m(la, lo, q[0], q[1]), 1)))
    kiem(f"24 phan cach khi lan >= {can_m:.0f} m", not gan, f"{gan[:3]}")

    if tinh_thoi:
        bao_cao()
        return

    # ================= kiem dong: chay mo phong that =================
    print("  dang chay mo phong that (co the vai phut)...")
    # IC lay tu rules, KHONG kem tien to "scenario/" (bay muc 4.1)
    mau = chay_sim(r["san_pham"]["scn"][:-4].replace("\\", "/"), 2600)
    kiem("25 ca hai tau deu duoc tao", acid_a in mau and acid_d in mau, f"{list(mau)}")
    if acid_a in mau:
        v = mau[acid_a]
        agl = [(t, a - thr_ft, la, lo, gs) for t, la, lo, a, gs in v]
        thap = min(agl, key=lambda z: z[1])
        kiem("26 chuyen den thuc su cham banh (AGL <= 25 ft)", thap[1] <= 25.0,
             f"thap nhat {thap[1]:.1f} ft")
        # dung yen tai ben o cuoi vet -- do bang DICH CHUYEN giua hai mau,
        # khong dung gs tuc thoi (bay muc 4.4)
        cuoi = v[-20:]
        dich = max(d_m(a[1], a[2], b[1], b[2]) for a, b in zip(cuoi, cuoi[1:], strict=False))
        kiem("27 chuyen den dung han o cuoi vet", dich < 2.0, f"dich chuyen max {dich:.2f} m/mau")
        kiem("28 chuyen den ket thuc dung tai ben",
             d_m(v[-1][1], v[-1][2], s_den["lat"], s_den["lon"]) < 20.0,
             f"lech {d_m(v[-1][1], v[-1][2], s_den['lat'], s_den['lon']):.1f} m")
    if acid_d in mau:
        v = mau[acid_d]
        kiem("29 chuyen di co leo len (AGL > 1000 ft)",
             max(a for _t, _la, _lo, a, _g in v) - thr_ft > 1000.0,
             f"cao nhat {max(a for _t, _la, _lo, a, _g in v) - thr_ft:.0f} ft")
        # khong tau nao 'troi': do bang dich chuyen giua hai mau khi con lan
        lan = [x for x in v if x[3] - thr_ft < 10.0]
        if len(lan) > 2:
            dmax = max(d_m(a[1], a[2], b[1], b[2]) for a, b in zip(lan, lan[1:], strict=False))
            kiem("30 khong troi khi lan (<= 60 m/mau)", dmax <= 60.0, f"max {dmax:.1f} m/mau")
    bao_cao()


def bao_cao():
    dat = sum(1 for _n, ok, _d in KQ if ok)
    print(f"\nKIEM CHUNG DOC LAP {TEN}: {dat}/{len(KQ)} DAT\n")
    for n, ok, d in KQ:
        print(f"  [{'DAT  ' if ok else 'TRUOT'}] {n}" + (f"   -- {d}" if d and not ok else ""))
    if dat != len(KQ):
        sys.exit(1)


if __name__ == "__main__":
    main()
