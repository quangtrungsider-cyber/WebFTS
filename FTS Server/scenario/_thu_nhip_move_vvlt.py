"""Do hanh vi cua loi BlueSky khi GIAN buoc MOVE tren duong lan VVLT.

Muc dich: tra loi cau hoi "giãn bước MOVE lên bao nhieu thi van bam duong lan,
khong bi troi/giat?" bang SO LIEU, truoc khi thiet ke buoc thich ung.

Cach do: lay DUNG tuyen lan that cua chuyen DI (STAND_3 -> ... -> N_B1_HOLD)
tu routing_network.json, dung integrate_path de co quy dao chuan, roi voi tung
buoc dt trong {0,5; 1; 2; 3; 5} giay:
  - phat MOVE theo nhip dt
  - chay mo phong, ghi vet 1 Hz
  - do LECH NGANG lon nhat giua vet that va duong lan chuan (polyline)
  - do BUOC NHAY lon nhat giua hai mau lien tiep (phat hien teleport)
  - do IAS that so voi toc do ra lenh (phat hien BADA keo len Vmin)

Ket qua -> in bang + ghi _thu_nhip_move_vvlt.json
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

from WebATM.server.taxi_kinematics import integrate_path  # noqa: E402
import _gen_vvlt_2chuyen as G  # noqa: E402

NHIP_THU = [0.5, 1.0, 2.0, 3.0, 5.0]
LOAI = "A359"


def kc_m(p, q):
    return G.haversine(p, q)


def lech_ngang_m(p, a, b):
    """Khoang cach tu diem p den DOAN THANG a-b (m)."""
    ay = (a[0] - p[0]) * 111132.0
    ax = (a[1] - p[1]) * 111320.0 * math.cos(math.radians(p[0]))
    by = (b[0] - p[0]) * 111132.0
    bx = (b[1] - p[1]) * 111320.0 * math.cos(math.radians(p[0]))
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    if L2 < 1e-9:
        return math.hypot(ax, ay)
    t = max(0.0, min(1.0, -(ax * dx + ay * dy) / L2))
    return math.hypot(ax + t * dx, ay + t * dy)


def lech_toi_tuyen_m(p, tuyen):
    return min(lech_ngang_m(p, tuyen[i], tuyen[i + 1]) for i in range(len(tuyen) - 1))


def rut_gon_thich_ung(s, goc_toi_da=3.0, t_toi_da=2.0, d_spd_kt=2.0):
    """Rut gon chuoi mau day (0,5 s) thanh chuoi MOVE THICH UNG.

    Giu lai mot mau khi VA CHI KHI can thiet:
      - huong doi >= `goc_toi_da` do so voi mau giu truoc  -> bam cung re
      - toc do doi >= `d_spd_kt`                           -> bam pha tang/giam
      - qua `t_toi_da` giay chua giu mau nao               -> tran tren doan thang
    Nho vay doan thang tu dong thua thot, cung re tu dong day — khong phai
    phan loai doan bang tay, va nguong goc dat truc tiep lech day cung:
    lech ~ R*(1-cos(theta/2)), voi theta = goc giua hai mau lien tiep.
    """
    giu = [s[0]]
    hdg_ref, spd_ref, t_ref = s[0][3], s[0][4], s[0][0]
    for x in s[1:-1]:
        d_hdg = abs((x[3] - hdg_ref + 180.0) % 360.0 - 180.0)
        if (d_hdg >= goc_toi_da or abs(x[4] - spd_ref) >= d_spd_kt
                or x[0] - t_ref >= t_toi_da):
            giu.append(x)
            hdg_ref, spd_ref, t_ref = x[3], x[4], x[0]
    giu.append(s[-1])
    return giu


def chay_sim(scn_text, ten, t_end):
    scn = os.path.join(HERE, f"_THU_{ten}.scn")
    open(scn, "w", encoding="utf-8", newline="\n").write(scn_text)
    track = os.path.join(tempfile.gettempdir(), f"thu_{ten}.json")
    ma = (
        "import os, sys, json\n"
        "sys.path.insert(0, os.environ['FTS_DIR'])\n"
        "import bluesky as bs\n"
        "bs.init(mode='sim', detached=True)\n"
        f"bs.stack.stack('IC _THU_{ten}')\n"
        "bs.sim.op()\n"
        "mau, nl = [], 0.0\n"
        f"while bs.sim.simt < {t_end}:\n"
        "    bs.sim.step()\n"
        "    t = float(bs.sim.simt)\n"
        "    if t >= nl and len(bs.traf.id) > 0:\n"
        "        nl += 1.0\n"
        "        mau.append((round(t,2), round(float(bs.traf.lat[0]),7),\n"
        "                    round(float(bs.traf.lon[0]),7),\n"
        "                    round(float(bs.traf.cas[0])/0.514444,2),\n"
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


def main():
    rules = G.doc(G.RULES)
    net = G.doc(G.NET)
    stands = net["stands"]
    bang = rules["lan_mat_dat"]["bang_toc_do_kt"]

    # Tuyen lan THAT cua chuyen di, lay y nguyen tu bo quy tac + mang dinh tuyen
    chuoi = rules["lan_mat_dat"]["di_23L"]["ghep_tuyen"]["chuoi_nut_ket_qua"]
    chuoi = [f"STAND_{rules['ben_do']['di']['id']}"] + chuoi[1:]
    wp = G.chuoi_lan(net, chuoi, bang, stands)
    tuyen = [(w[0], w[1]) for w in wp]
    dai = sum(kc_m(tuyen[i], tuyen[i + 1]) for i in range(len(tuyen) - 1))
    print(f"Tuyen lan thu: {len(chuoi)} nut, {len(tuyen)} diem, dai {dai:,.0f} m")
    print(f"Nut: {' -> '.join(chuoi[:4])} ... {chuoi[-1]}")
    print()

    cao_ft = 164  # cao do san bay VVLT (~50 m)
    ra = {}
    print(f"{'phuong an':>16s} {'so MOVE':>8s} {'lech ngang max':>15s} {'buoc nhay max':>14s} "
          f"{'IAS lenh/that':>18s}")
    # Chuoi day 0,5 s dung lam goc cho cac phuong an thich ung
    s_day = integrate_path(wp, v0_kt=bang["Pushback"], dt=0.5,
                           max_dec_mps2=G.DEC_TAXI)
    # Ngoai ngat nhip deu, thu cac to hop (goc toi da, tran thoi gian, nguong
    # doi toc do) de tim muc GIAN NHAT ma lech tim van <= 5 m.
    phuong_an = [("deu", dt, None, None) for dt in NHIP_THU] + [
        ("tu", 3.0, 2.0, 2.0), ("tu", 3.0, 4.0, 2.0), ("tu", 3.0, 6.0, 2.0),
        ("tu", 3.0, 6.0, 4.0), ("tu", 5.0, 8.0, 5.0), ("tu", 8.0, 10.0, 8.0)]

    for kieu, a, b, c in phuong_an:
        if kieu == "deu":
            dt = a
            s = integrate_path(wp, v0_kt=bang["Pushback"], dt=dt,
                               max_dec_mps2=G.DEC_TAXI)
            nhan = f"deu {dt:.1f}s"
        else:
            dt = 0.5
            s = rut_gon_thich_ung(s_day, goc_toi_da=a, t_toi_da=b, d_spd_kt=c)
            nhan = f"g{a:.0f} t{b:.0f} v{c:.0f}"
        acid = "THU"
        dong = ["00:00:00.00>DTMULT 1", "00:00:00.00>CDMETHOD STATEBASED",
                "00:00:00.00>RESO OFF",
                f"00:00:00.00>CRE {acid},{LOAI},{wp[0][0]:.7f},{wp[0][1]:.7f},"
                f"{s[0][3]:.1f},{cao_ft},0"]
        # SPD de tau 0 kt bat dau lan (bay da biet tu VVTS-48F)
        dong.append(f"00:00:00.50>SPD {acid} {bang['Pushback']}")
        for t_rel, la, lo, hdg, spd in s:
            dong.append(f"{G.fmt_t(t_rel)}>MOVE {acid},{la:.7f},{lo:.7f},"
                        f"{cao_ft},{hdg:.1f},{spd:.1f}")
        # Lenh cuoi dat 0 kt (bay 4.2 guide: thieu lenh 0 kt thi tau vot di).
        dong.append(f"{G.fmt_t(s[-1][0] + dt)}>MOVE {acid},{s[-1][1]:.7f},"
                    f"{s[-1][2]:.7f},{cao_ft},{s[-1][3]:.1f},0.0")
        t_cuoi = s[-1][0] + dt
        t_end = t_cuoi + 5.0
        mau = chay_sim("\n".join(dong) + "\n",
                       nhan.replace(" ", "").replace("(", "").replace(")", "")
                           .replace(".", "").replace("do", "d"), t_end)
        if not mau:
            print(f"{nhan:>16s} KHONG CO VET"); continue
        # CHI do trong cua so con lenh MOVE: sau lenh cuoi tau khong con bi dieu
        # khien nen moi sai lech la do pha tu do, khong phai do nhip MOVE.
        mau = [m for m in mau if m[0] <= t_cuoi]
        lech = max(lech_toi_tuyen_m((m[1], m[2]), tuyen) for m in mau)
        nhay = max((kc_m((mau[i-1][1], mau[i-1][2]), (mau[i][1], mau[i][2]))
                    for i in range(1, len(mau))), default=0.0)
        ias = [m[3] for m in mau if m[3] > 0.5]
        lenh = [x[4] for x in s]
        ra[nhan] = {"so_move": len(s), "lech_ngang_max_m": round(lech, 2),
                       "buoc_nhay_max_m": round(nhay, 1),
                       "ias_that_min_max": [round(min(ias), 1), round(max(ias), 1)] if ias else None,
                       "ias_lenh_min_max": [round(min(lenh), 1), round(max(lenh), 1)]}
        print(f"{nhan:>16s} {len(s):8d} {lech:12.2f} m {nhay:11.1f} m "
              f"{min(lenh):6.1f}-{max(lenh):4.1f} / {min(ias) if ias else 0:5.1f}-{max(ias) if ias else 0:4.1f}")

    json.dump(ra, open(os.path.join(HERE, "_thu_nhip_move_vvlt.json"), "w",
                       encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"\nDa ghi _thu_nhip_move_vvlt.json")
    print("Doc ket qua: lech ngang la do lech so voi TIM duong lan; buoc nhay lon")
    print("bat thuong = engine cho tau bay tu do giua hai lenh MOVE (bay 4.2 guide).")


if __name__ == "__main__":
    main()
