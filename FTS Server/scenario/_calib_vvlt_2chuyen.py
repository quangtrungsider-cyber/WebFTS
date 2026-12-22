"""Hieu chuan moc cham banh cho VVLT-2CHUYEN-23R23L bang MO PHONG THAT.

Vi sao bat buoc: generator dat moc cham banh bang UOC LUONG. Neu chuoi MOVE lan
vao ben khoi dong khi tau chua toi noi, lenh MOVE dau tien KEO TAU DI -- bay muc
4.2 do duoc 11.669 m trong 1 giay. Huong dan muc 4.3 cung ghi uoc luong thoi gian
bay lech trung binh 52 s, lon nhat 85 s.

Cach lam: dung mot kich ban THAM DO chi co pha bay cua chuyen den (CRE + ADDWPT +
LNAV/VNAV, co diem chay xa sau diem cham banh de tau khong bi xoa som), chay
headless, lay mau 0,5 s roi do thoi diem tau xuong duoi nguong do.

Ghi ra VVLT-2CHUYEN-23R23L.calib.json; chay lai _gen_vvlt_2chuyen.py de ap dung.

Chay:  .venv/Scripts/python.exe "FTS Server/scenario/_calib_vvlt_2chuyen.py"
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
FTS = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, REPO)

TEN = "VVLT-2CHUYEN-23R23L"
FT_PER_M = 1 / 0.3048

# Nguong do cham banh. Huong dan muc 4.1: 6/24 chuyen cua VVTS-48F bi xoa khi
# con 20-24 ft nen hut nguong do "< 20 ft". Dung 25 ft cho co bien, va van co
# diem chay xa giu tau song nen khong lo bi xoa.
NGUONG_CHAM_FT = 25.0


def doc(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def chay_sim(scn_text, ten, t_end):
    """Chay headless mot kich ban tham do, tra {acid: [(t, lat, lon, alt_ft, gs_kt, hdg)]}."""
    scn_path = os.path.join(HERE, f"_PROBE_{ten}.scn")
    with open(scn_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(scn_text)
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
    # Duong dan repo co dau tieng Viet -> truyen qua BIEN MOI TRUONG va dat
    # PYTHONUTF8=1, khong nhung vao -c (bay muc 4.5).
    env = {**os.environ, "FTS_DIR": FTS, "TRACK": track,
           "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
    r = subprocess.run([sys.executable, "-c", ma], cwd=FTS, env=env,
                       capture_output=True, text=True, timeout=1800,
                       encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print(r.stderr[-800:])
        sys.exit(1)
    out = doc(track)
    os.remove(scn_path)
    return out


def tach_pha_bay(scn_lines, acid):
    """Lay cac lenh thuoc PHA BAY cua mot tau (bo het MOVE/DELRTE va tau kia)."""
    ra = []
    for ln in scn_lines:
        if ln.startswith("#"):
            continue
        if ">" not in ln:
            continue
        t, cmd = ln.split(">", 1)
        c = cmd.strip()
        if c.split()[0] in ("DTMULT", "CDMETHOD", "ZONER", "ZONEDH", "DTLOOK", "TRAILS", "DEFWPT"):
            ra.append(ln)
            continue
        if acid not in c:
            continue
        if c.startswith(("MOVE", "DELRTE")):
            continue
        ra.append(ln)
    return ra


def main():
    r = doc(os.path.join(HERE, "vvlt_2chuyen_rules.json"))
    scn = os.path.join(HERE, r["san_pham"]["scn"])
    if not os.path.exists(scn):
        raise SystemExit("[LOI] chua co .scn -- chay _gen_vvlt_2chuyen.py truoc")
    lines = [ln.rstrip("\n") for ln in open(scn, encoding="utf-8")]

    acid = r["tau_bay"]["den"]["callsign"]
    probe = tach_pha_bay(lines, acid)
    thr = (r["duong_chc"]["23R"]["nguong_lat"], r["duong_chc"]["23R"]["nguong_lon"])
    thr_ft = r["duong_chc"]["23R"]["nguong_elev_m"] * FT_PER_M

    print(f"  kich ban tham do: {len(probe)} lenh (chi pha bay cua {acid})")
    mau = chay_sim("\n".join(probe) + "\n", TEN, 2400)
    if acid not in mau:
        raise SystemExit(f"[LOI] khong co mau nao cua {acid} -- tau khong duoc tao?")
    v = mau[acid]
    print(f"  do duoc {len(v)} mau, t tu {v[0][0]:.1f} den {v[-1][0]:.1f} s")

    # cao do thap nhat dat duoc (de chan doan neu khong cham banh)
    agl = [(t, a - thr_ft, la, lo, gs) for t, la, lo, a, gs, _h in v]
    thap = min(agl, key=lambda z: z[1])
    print(f"  cao do AGL thap nhat: {thap[1]:.1f} ft tai t={thap[0]:.1f} s, gs={thap[4]:.0f} kt")

    cham = next((z for z in agl if z[1] <= NGUONG_CHAM_FT), None)
    if cham is None:
        print(f"  [TRUOT] tau KHONG xuong duoi {NGUONG_CHAM_FT:.0f} ft AGL -- khong co moc cham banh.")
        print("          Kiem: doan ha cuoi, diem chay xa, hoac tau bi xoa som.")
        sys.exit(1)

    t_cham, _agl0, la, lo, gs = cham
    # vi tri tai moc chuyen giao (t_cham + 0,5 s) de buoc 4 kiem truc tiep
    hs = next((z for z in agl if z[0] >= t_cham + 0.5 - 1e-6), None)
    la_hs, lo_hs = (hs[2], hs[3]) if hs else (None, None)
    # cu ly ngang so voi nguong tai moc cham banh
    dy = (la - thr[0]) * 111132.0
    dx = (lo - thr[1]) * 111320.0 * math.cos(math.radians(thr[0]))
    d_thr = math.hypot(dx, dy)

    out = {
        "ten": TEN,
        "nguon": "mo phong headless that (bs.init detached), lay mau 0,5 s",
        "nguong_cham_ft_agl": NGUONG_CHAM_FT,
        "t_cham_banh_s": round(t_cham, 1),
        # Toa do THAT tai moc cham banh. Generator phai khoi dong chuoi MOVE
        # chay xa tu dung diem nay, khong phai tu nguong: lan do dau tau cham
        # banh cach nguong 264 m, neu MOVE bat dau o nguong thi lenh dau tien
        # giat tau lui 264 m (bay muc 4.2 do duoc 11.669 m trong 1 giay).
        "lat_cham_banh": round(la, 7),
        "lon_cham_banh": round(lo, 7),
        # Vi tri tau 0,5 s SAU moc cham banh. integrate_path tra mau dau tien o
        # t_rel = dt (docstring: "starting at t_rel_s=dt"), nen lenh MOVE dau
        # duoc phat tai t_cham + 0,5 s va phai khop voi vi tri NAY -- khong phai
        # voi vi tri cham banh. So nham hai moc nay ra lech 37 m va de bi tuong
        # la loi keo tau (bay muc 4.4: nghi ngo tieu chi do truoc).
        "lat_chuyen_giao": round(la_hs, 7) if la_hs is not None else None,
        "lon_chuyen_giao": round(lo_hs, 7) if lo_hs is not None else None,
        "dt_chuyen_giao_s": 0.5,
        "t_day_lui_s": 30.0,
        "do_duoc": {
            "cao_do_agl_thap_nhat_ft": round(thap[1], 1),
            "t_cao_do_thap_nhat_s": round(thap[0], 1),
            "gs_tai_cham_banh_kt": round(gs, 1),
            "cu_ly_ngang_toi_nguong_m": round(d_thr, 1),
            "so_mau": len(v),
        },
        "ghi_chu": "t_day_lui_s la tham so kich ban (chon), khong phai gia tri do. "
                   "Pha lan deu dieu khien bang MOVE nen thoi gian la tat dinh.",
    }
    with open(os.path.join(HERE, r["san_pham"]["calib"]), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)

    print(f"  MOC CHAM BANH = {t_cham:.1f} s  (gs {gs:.0f} kt, cach nguong {d_thr:.0f} m)")
    print(f"  uoc luong cu trong generator = 900,0 s -> lech {t_cham - 900.0:+.1f} s")
    print(f"  da ghi {TEN}.calib.json -- chay lai _gen_vvlt_2chuyen.py de ap dung")


if __name__ == "__main__":
    main()
