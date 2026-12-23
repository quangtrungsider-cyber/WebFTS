"""Hieu chuan doan LT754 -> cham banh 23R cho kich ban VVLT-2CAP.

Khac _calib_vvlt_2chuyen.py: o day tau DEN xuat hien ngay tai LT754 (10,5 NM
truoc nguong 23R) chu khong tu dau STAR DOVIN 9P, nen thoi gian bay ngan hon
rat nhieu va phai do lai.

Do bang mo phong THAT (bs.init detached, lay mau 0,5 s), khong uoc luong:
guide muc 4.3 — uoc luong thoi gian bay sai hang chuc giay.

Ket qua -> VVLT-2CAP-LT754-23R23L.calib.json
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
sys.path.insert(0, HERE)

import _gen_vvlt_2chuyen as G  # noqa: E402  (dung lai ham doc du lieu)

TEN = "VVLT-2CAP-LT754-23R23L"
FIX_THA = "LT754"
NGUONG_CHAM_FT = 25.0
FT_PER_M = 3.280839895
LOAI = "A359"


def chay_sim(scn_text, ten, t_end):
    scn = os.path.join(HERE, f"_CALIB_{ten}.scn")
    open(scn, "w", encoding="utf-8", newline="\n").write(scn_text)
    track = os.path.join(tempfile.gettempdir(), f"calib_{ten}.json")
    ma = (
        "import os, sys, json\n"
        "sys.path.insert(0, os.environ['FTS_DIR'])\n"
        "import bluesky as bs\n"
        "bs.init(mode='sim', detached=True)\n"
        f"bs.stack.stack('IC _CALIB_{ten}')\n"
        "bs.sim.op()\n"
        "mau, nl = [], 0.0\n"
        f"while bs.sim.simt < {t_end}:\n"
        "    bs.sim.step()\n"
        "    t = float(bs.sim.simt)\n"
        "    if t >= nl and len(bs.traf.id) > 0:\n"
        "        nl += 0.5\n"
        "        mau.append((round(t,2), round(float(bs.traf.lat[0]),7),\n"
        "                    round(float(bs.traf.lon[0]),7),\n"
        "                    round(float(bs.traf.alt[0])*3.280839895,1),\n"
        "                    round(float(bs.traf.gs[0])/0.514444,1),\n"
        "                    round(float(bs.traf.hdg[0]),1)))\n"
        "json.dump(mau, open(os.environ['TRACK'], 'w'))\n"
    )
    env = {**os.environ, "FTS_DIR": FTS, "TRACK": track,
           "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
    r = subprocess.run([sys.executable, "-c", ma], cwd=FTS, env=env,
                       capture_output=True, text=True, timeout=900,
                       encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print(r.stderr[-900:]); sys.exit(1)
    out = json.load(open(track))
    os.remove(scn)
    return out


def chuoi_tu_LT754(proc, r):
    """Chuoi diem bay tu LT754 tro di (cat bo phan STAR + transition phia truoc).

    LT754 la diem DAU cua chang LT754-LT752 nen khong nam trong danh sach
    end_fix ma chuoi_den() dung -- phai lay toa do tu chinh chang do, va lay
    cao do tu `start_alt_raw` cua no (cong bo: +3000).
    """
    full = G.chuoi_den(proc, r)
    idx = next((i for i, x in enumerate(full) if x[0] == "LT752"), None)
    if idx is None:
        raise SystemExit(f"[LOI] khong thay LT752 trong chuoi den: "
                         f"{[x[0] for x in full]}")
    chang = [f for f in proc["features"]
             if str(f["properties"].get("name")) == f"{FIX_THA}-LT752"]
    if not chang:
        raise SystemExit(f"[LOI] khong thay chang {FIX_THA}-LT752 trong KMZ")
    p = chang[0]["properties"]
    co = chang[0]["geometry"]["coordinates"][0]       # (lon, lat) diem dau
    alt = G.alt_ft(p.get("start_alt_raw"))
    spd = G.spd_kt(p.get("start_speed_raw")) or 210.0
    ra = [(FIX_THA, co[0], co[1], alt, spd,
           f"IAP dau chang ({p.get('start_alt_raw')})")] + full[idx:]
    # Hai diem cuoi (cham banh + chay xa) ha ve 0 ft cho KHOP voi pha MOVE mat
    # dat cua bo sinh. Bat buoc phai lam o DAY chu khong chi trong generator:
    # neu hieu chuan do tren chuoi ket thuc o cao do nguong (202 ft tu 23/12,
    # truoc do 164 ft) con kich ban bay ve 0 ft thi hinh thai ha thap doi, moc
    # 204 s khong con dung va tau bi TUT ngay luc chuyen giao (do duoc 22/12).
    ra = [x[:3] + (0.0 if i >= len(ra) - 2 else x[3],) + x[4:]
          for i, x in enumerate(ra)]

    # DIEN NGUOC toc do: MOI waypoint phai co ca alt VA spd.
    # Bay 4.3 cua guide — waypoint khong co toc do thi engine giu nguyen toc do
    # vao. LT752 trong bang ma hoa KHONG co speed_raw, nen tau tha o LT754 voi
    # 210 kt bay suot 5 NM toi LT752 van 210 kt; nguoi dung bat duoc tren ban
    # do 22/12: con 8,4 NM van 210 kt. Dung LOI CUA EM — da ghi bay nay vao
    # guide tu bo VVTS-48F ma quen ap cho VVLT.
    sau = None
    for i in range(len(ra) - 1, -1, -1):
        if ra[i][4] is None and sau is not None:
            ra[i] = ra[i][:4] + (sau,) + ra[i][5:]
        elif ra[i][4] is not None:
            sau = ra[i][4]

    # QUY DINH 3.10.2 (nguoi dung xac nhan 22/12: AP DUNG CA cho Long Thanh):
    #   cong 10 NM : 160-180 kt      cong 5 NM : 150-160 kt
    # Bang ma hoa ghi 210 kt tai LT754 (10,50 NM) -- VUOT TRAN 30 kt; va toc do
    # ke thua xuong 5 NM chi con 146 kt -- DUOI SAN 4 kt. Dat lai hai cong theo
    # quy dinh, lay giua dai de con du tru cho bay distaccel cua engine.
    # Ap theo CU LY chu khong theo "diem gan cong nhat": lan dau dat theo diem
    # gan nhat thi 155 kt roi vao diem 4,5 NM con LT752 (5,49 NM) van 145 kt,
    # nen tau da cham lai truoc khi toi cong 5 NM — do duoc 147 kt, duoi san.
    thr = (r["duong_chc"]["23R"]["nguong_lat"], r["duong_chc"]["23R"]["nguong_lon"])
    for i in range(len(ra)):
        d = G.haversine([ra[i][1], ra[i][2]], [thr[1], thr[0]]) / 1852.0
        v = ra[i][4]
        if v is None:
            continue
        if d >= 9.0:                      # vung cong 10 NM: 160-180
            v = min(max(v, 165.0), 178.0)
        elif d >= 4.8:                    # vung cong 5 NM: 150-160
            v = min(max(v, 155.0), 158.0)
        ra[i] = ra[i][:4] + (v,) + ra[i][5:]
    return ra


def main():
    r = G.doc(G.RULES)
    proc = G.doc(G.PROC)
    chuoi = chuoi_tu_LT754(proc, r)
    print(f"Chuoi tu {FIX_THA}: {len(chuoi)} diem")
    for ten, lon, lat, a, s, src in chuoi:
        print(f"   {str(ten):>8s} ({lat:.6f},{lon:.6f}) alt={a} spd={s}  [{src}]")

    thr = (r["duong_chc"]["23R"]["nguong_lat"], r["duong_chc"]["23R"]["nguong_lon"])
    # Moc MAT DAT cua kich ban la 0 ft (xem ghi chu trong chuoi_tu_LT754), nen
    # AGL phai do so voi 0, khong phai so voi cao do nguong 23R (202,15 ft theo
    # Bang 5 V4.1; truoc 23/12 la 164 ft). Tru cao do nguong thi AGL am dung
    # bang tri do va moc cham banh bi bat som (do duoc 22/12 o 189 ft).
    thr_ft = 0.0
    d_nm = G.haversine([chuoi[0][1], chuoi[0][2]], [thr[1], thr[0]]) / 1852.0
    print(f"\n{FIX_THA} cach nguong 23R: {d_nm:.2f} NM (dac ta: 10,51 NM)")

    acid = "CALIB"
    t0, lon0, lat0, alt0, spd0, _ = chuoi[0]
    hdg0 = G.brg([lon0, lat0], [chuoi[1][1], chuoi[1][2]])
    dong = ["00:00:00.00>DTMULT 1", "00:00:00.00>CDMETHOD STATEBASED",
            "00:00:00.00>RESO OFF",
            f"00:00:00.00>CRE {acid},{LOAI},{lat0:.7f},{lon0:.7f},"
            f"{hdg0:.1f},{alt0:.0f},{spd0 or 180:.0f}"]
    for ten, lon, lat, a, s, _src in chuoi[1:]:
        nm = f"{lat:.7f},{lon:.7f}"
        if a is not None and s is not None:
            dong.append(f"00:00:01.00>ADDWPT {acid} {nm} {a:.0f} {s:.0f}")
        elif a is not None:
            dong.append(f"00:00:01.00>ADDWPT {acid} {nm} {a:.0f}")
        else:
            dong.append(f"00:00:01.00>ADDWPT {acid} {nm}")
    # Diem chay xa SAU nguong: engine xoa tau tai waypoint cuoi (guide muc 4.1),
    # neu dung ngay tai nguong thi khong bao gio bat duoc moc cham banh.
    der = [r["duong_chc"]["23R"]["der_lon"], r["duong_chc"]["23R"]["der_lat"]]
    dong.append(f"00:00:01.00>ADDWPT {acid} {der[1]:.7f},{der[0]:.7f} "
                f"{thr_ft:.0f} 60")
    dong.append(f"00:00:01.00>LNAV {acid} ON")
    dong.append(f"00:00:01.00>VNAV {acid} ON")
    # KHONG phat SPD cho tau dang bay: SPD khoa quyen quan ly toc do cua VNAV
    # (da chung minh o VVTS-48F 21/12) -- tau se bo qua moi khong che.

    print(f"\nChay mo phong hieu chuan ({len(dong)} lenh)...")
    mau = chay_sim("\n".join(dong) + "\n", "LT754", 900)
    if not mau:
        raise SystemExit("[LOI] khong co mau -- tau khong duoc tao?")
    print(f"  {len(mau)} mau, t tu {mau[0][0]:.1f} den {mau[-1][0]:.1f} s")

    agl = [(t, a - thr_ft, la, lo, gs, h) for t, la, lo, a, gs, h in mau]
    thap = min(agl, key=lambda z: z[1])
    print(f"  cao do AGL thap nhat: {thap[1]:.1f} ft tai t={thap[0]:.1f} s, gs={thap[4]:.0f} kt")
    cham = next((z for z in agl if z[1] <= NGUONG_CHAM_FT), None)
    if cham is None:
        raise SystemExit(f"[TRUOT] tau khong xuong duoi {NGUONG_CHAM_FT} ft AGL")
    t_cham, _a, la, lo, gs, hdg = cham
    hs = next((z for z in agl if z[0] >= t_cham + 0.5 - 1e-6), None)

    dy = (la - thr[0]) * 111132.0
    dx = (lo - thr[1]) * 111320.0 * math.cos(math.radians(thr[0]))
    out = {
        "ten": TEN,
        "nguon": "mo phong headless that (bs.init detached), lay mau 0,5 s",
        "fix_tha": FIX_THA,
        "fix_tha_lat": lat0, "fix_tha_lon": lon0,
        "fix_tha_alt_ft": alt0,
        "fix_tha_cach_nguong_nm": round(d_nm, 3),
        "nguong_cham_ft_agl": NGUONG_CHAM_FT,
        "t_cham_banh_s": round(t_cham, 1),
        "lat_cham_banh": la, "lon_cham_banh": lo,
        "hdg_cham_banh": hdg,
        "gs_cham_banh_kt": gs,
        "lat_chuyen_giao": hs[2] if hs else la,
        "lon_chuyen_giao": hs[3] if hs else lo,
        "dt_chuyen_giao_s": 0.5,
        "cu_ly_ngang_toi_nguong_m": round(math.hypot(dx, dy), 1),
        "so_mau": len(mau),
    }
    p = os.path.join(HERE, f"{TEN}.calib.json")
    json.dump(out, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"\n  cham banh t={t_cham:.1f} s, gs={gs:.0f} kt, cach nguong "
          f"{out['cu_ly_ngang_toi_nguong_m']:.0f} m")
    print(f"  da ghi {os.path.basename(p)}")


if __name__ == "__main__":
    main()
