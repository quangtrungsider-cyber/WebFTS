"""Hieu chuan BADA cho nhanh VVTS cua TSNLT-25-23-48X2.

Do THOI GIAN BAY THUC TE duoi mo hinh hieu nang BADA tu diem vao STAR toi diem
hoi tu TS754 cho 24 chuyen HA CANH, roi tinh nguoc thoi diem tha (t_spawn) sao
cho cac chuyen qua TS754 cach nhau dung 150,0 s.

    t_target_TS754[k] = T_base + (k-1) * 150,0
    t_spawn[k]        = t_target[k] - dt_to_TS754[k]
    T_base            = lam tron LEN boi 30 s cua max_k(dt[k] - (k-1)*150)

Dau vao : tsnlt_48x2_chains.json, tsnlt_48x2_25_23_rules.json
Dau ra  : TSNLT-25-23-48X2.probe.json

PHUONG PHAP -- khong uoc luong, do bang MO PHONG HEADLESS THAT
--------------------------------------------------------------
*  `bs.init(mode='sim', detached=True)`, performance_model = 'bada'; MOI chuyen
   mot TIEN TRINH RIENG -> khong con trang thai thua giua hai lan do.
   Huong dan muc 4.3: "Uoc luong thoi gian bay sai hang chuc giay" (trung binh
   52 s, lon nhat 85 s).
*  Lay mau 0,25 s. Thoi diem qua TS754 lay bang NOI SUY PARABOL tren binh phuong
   cu ly (d^2 la ham bac hai chinh xac theo t khi chuyen dong gan thang) qua 3
   mau quanh cuc tieu.
*  Cu ly do bang VINCENTY tren ellipsoid WGS-84 (dung lai ham cua bo dung chuoi
   -- MOT cong thuc duy nhat).
*  GOM NHOM theo (STAR, loai tau bay, lich toc do tiep can): hai chuyen cung ba
   tri nay bay y het nhau nen chi can do MOT lan.

BAY CUA ENGINE DA XU LY TUONG MINH
----------------------------------
1. `IC` KHONG kem tien to 'scenario/'.
2. Chuoi KEO QUA TS754 het ca doan tiep can chot + cham banh + chay xa 1.600 m
   -- dung ngay tai TS754 thi engine xoa tau tai do, khong con mau de noi suy.
3. TUYET DOI khong phat `SPD` cho tau dang bay. Toc do ban dau truyen qua tham
   so cua `CRE`, phan con lai de `VNAV` dieu khien.
4. MOI `ADDWPT` deu co CA cao do VA toc do (bo dung chuoi da dien nguoc).
5. Khong dung `MOVE` tren khong -- chi `LNAV ON` + `VNAV ON`.
6. Khong dung `ATDIST`/`DELAY`; moi lenh dat theo thoi gian tuyet doi.
7. Duong dan repo co dau tieng Viet: ma cua tien trinh con la ASCII thuan,
   duong dan truyen qua BIEN MOI TRUONG, dat PYTHONUTF8=1 (muc 4.5).
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import math
import os
import subprocess
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _build_tsnlt_chains import THR_25R, vincenty, brg  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
FTS = os.path.join(REPO, "FTS Server")
TEN = "TSNLT-25-23-48X2"
CHAINS = os.path.join(HERE, "tsnlt_48x2_chains.json")
RULES = os.path.join(HERE, "tsnlt_48x2_25_23_rules.json")
OUT = os.path.join(HERE, f"{TEN}.probe.json")

GIAN_CACH_S = 150.0
BOI_T_BASE_S = 30.0
DT_MAU = 0.25
T_END_S = 3000.0

MA_CON = r'''
import os, sys, json
sys.path.insert(0, os.environ["FTS"])
os.chdir(os.environ["FTS"])
import bluesky as bs
bs.init(mode="sim", detached=True)
bs.stack.stack("IC " + os.environ["SCN"])
bs.sim.step()
dt = float(os.environ["DT_MAU"])
bs.sim.simdt = dt
t_end = float(os.environ["T_END"])
acid = os.environ["ACID"]
mau = []
while bs.sim.simt < t_end:
    bs.sim.step()
    if len(bs.traf.id) == 0:
        break
    try:
        i = bs.traf.id.index(acid)
    except ValueError:
        continue
    mau.append([round(float(bs.sim.simt), 3), float(bs.traf.lat[i]),
                float(bs.traf.lon[i]), float(bs.traf.alt[i]) / 0.3048,
                float(bs.traf.cas[i]) / 0.514444, float(bs.traf.hdg[i]),
                float(bs.traf.gs[i]) / 0.514444])
json.dump(mau, open(os.environ["TRACK"], "w"))
'''


def viet_scn(diem, actype, acid, ten_file):
    """Mot chuyen duy nhat, tha tai diem vao STAR luc t = 0."""
    d0, d1 = diem[0], diem[1]
    hdg = brg([d0["lon"], d0["lat"]], [d1["lon"], d1["lat"]])
    L = ["00:00:00.00>DTMULT 1", "00:00:00.00>CDMETHOD OFF", "00:00:00.00>RESO OFF",
         f"00:00:00.00>CRE {acid},{actype},{d0['lat']:.7f},{d0['lon']:.7f},"
         f"{hdg:.1f},{d0['alt_ft']:.0f},{d0['spd_kt']:.0f}"]
    for x in diem[1:]:
        L.append(f"00:00:01.00>ADDWPT {acid} {x['lat']:.7f},{x['lon']:.7f} "
                 f"{x['alt_ft']:.0f} {x['spd_kt']:.0f}")
    L.append(f"00:00:01.00>LNAV {acid} ON")
    L.append(f"00:00:01.00>VNAV {acid} ON")
    open(ten_file, "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")


def noi_suy_qua(mau, muc_tieu):
    """Thoi diem tau qua gan `muc_tieu` nhat -- noi suy PARABOL tren d^2."""
    if not mau:
        return None, None
    d2 = [vincenty([m[2], m[1]], muc_tieu) ** 2 for m in mau]
    i = min(range(len(d2)), key=lambda k: d2[k])
    if i == 0 or i == len(d2) - 1:
        return mau[i][0], math.sqrt(d2[i])
    t0, t1, t2 = mau[i - 1][0], mau[i][0], mau[i + 1][0]
    y0, y1, y2 = d2[i - 1], d2[i], d2[i + 1]
    den = (t0 - t1) * (t0 - t2) * (t1 - t2)
    if abs(den) < 1e-12:
        return t1, math.sqrt(y1)
    A = (t2 * (y1 - y0) + t1 * (y0 - y2) + t0 * (y2 - y1)) / den
    B = (t2 * t2 * (y0 - y1) + t1 * t1 * (y2 - y0) + t0 * t0 * (y1 - y2)) / den
    if abs(A) < 1e-15:
        return t1, math.sqrt(y1)
    t = -B / (2 * A)
    if not (t0 <= t <= t2):
        t = t1
    return t, math.sqrt(max(0.0, y1))


def chay_mot(arg):
    khoa, diem, actype, i_if = arg
    acid = "PROBE"
    scn_dir = os.path.join(FTS, "scenario")
    ten = f"_probe_tsnlt_{abs(hash(khoa)) % 10 ** 10}.scn"
    scn = os.path.join(scn_dir, ten)
    track = os.path.join(tempfile.gettempdir(), ten.replace(".scn", ".json"))
    viet_scn(diem, actype, acid, scn)
    env = dict(os.environ, FTS=FTS, SCN=ten[:-4], ACID=acid, TRACK=track,
               DT_MAU=str(DT_MAU), T_END=str(T_END_S),
               PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    try:
        p = subprocess.run([sys.executable, "-c", MA_CON], env=env,
                           capture_output=True, text=True, timeout=1800)
        if not os.path.exists(track):
            return khoa, None, f"khong co track ({p.stderr.strip()[-300:]})"
        mau = json.load(open(track))
        if not mau:
            return khoa, None, "track rong"
        if_pt = [diem[i_if]["lon"], diem[i_if]["lat"]]
        t_if, sai_m = noi_suy_qua(mau, if_pt)
        t_thr, _ = noi_suy_qua(mau, THR_25R)
        # Do THEM thoi diem qua TS25RTD -- diem CHAM BANH, tuc dung diem ma bo
        # sinh lay lam goc cua chuoi MOVE mat dat. Do toi NGUONG roi lai dat MOVE
        # tai TS25RTD (cach nguong 400 m) chinh la nguon goc cua buoc nhay
        # 523-579 m khi chuyen tu bay sang lan ma nguoi danh gia phat hien
        # 28/12/2026. Nguyen tac: DO DUNG CAI MINH DUNG.
        td_pt = next(([x["lon"], x["lat"]] for x in diem
                      if x.get("ten") == "TS25RTD"), None)
        t_cb = noi_suy_qua(mau, td_pt)[0] if td_pt else None
        # chi so chat luong: cao do + toc do tai TS754
        gan = min(mau, key=lambda m: abs(m[0] - t_if)) if t_if is not None else None
        g_cb = min(mau, key=lambda m: abs(m[0] - t_cb)) if t_cb is not None else None
        return khoa, {
            "dt_to_TS754_s": round(t_if - 1.0, 2) if t_if is not None else None,
            "sai_so_qua_TS754_m": round(sai_m, 1) if sai_m is not None else None,
            "alt_tai_TS754_ft": round(gan[3], 0) if gan else None,
            "cas_tai_TS754_kt": round(gan[4], 1) if gan else None,
            "dt_TS754_den_nguong_s": (round(t_thr - t_if, 2)
                                      if (t_thr and t_if) else None),
            "dt_TS754_den_cham_banh_s": (round(t_cb - t_if, 2)
                                         if (t_cb and t_if) else None),
            "alt_tai_cham_banh_ft": round(g_cb[3], 1) if g_cb else None,
            "so_mau": len(mau), "t_cuoi_s": mau[-1][0],
            "alt_cuoi_ft": round(mau[-1][3], 1),
        }, None
    except subprocess.TimeoutExpired:
        return khoa, None, "qua han 1800 s"
    finally:
        for f in (scn, track):
            try:
                os.remove(f)
            except OSError:
                pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--song-song", type=int, default=4)
    a = ap.parse_args()

    ch = json.load(open(CHAINS, encoding="utf-8"))
    r = json.load(open(RULES, encoding="utf-8"))
    arr = sorted([c for c in r["chuyen_bay_vvts"] if c["loai"] == "ARR"],
                 key=lambda x: x["stt"])

    # gom nhom: hai chuyen cung (STAR, loai tau bay, lich toc do) bay y het nhau
    nhom: dict[str, list[str]] = {}
    for c in arr:
        td = c["toc_do_tiep_can"]
        k = (f"{c['star']}|{c['aircraft_type']}|"
             f"{td['g10']}-{td['g6']}-{td['g5']}-{td['thr']}")
        nhom.setdefault(k, []).append(c["callsign"])
    print(f"24 chuyen den -> {len(nhom)} to hop can do "
          f"(song song {a.song_song} tien trinh)")

    viec = []
    for k, cs in sorted(nhom.items()):
        v = ch["arr"][cs[0]]
        viec.append((k, v["diem"], v["aircraft_type"], v["i_TS754"]))

    kq, loi = {}, []
    with cf.ProcessPoolExecutor(max_workers=a.song_song) as ex:
        for i, (k, d, e) in enumerate(ex.map(chay_mot, viec), 1):
            if e:
                loi.append((k, e))
                print(f"  [{i:2d}/{len(viec)}] {k:45s} LOI: {e}")
            else:
                kq[k] = d
                print(f"  [{i:2d}/{len(viec)}] {k:45s} dt {d['dt_to_TS754_s']:7.2f} s "
                      f"| sai so {d['sai_so_qua_TS754_m']:6.1f} m "
                      f"| {d['alt_tai_TS754_ft']:5.0f} ft {d['cas_tai_TS754_kt']:5.1f} kt")
    if loi:
        raise SystemExit(f"[LOI] {len(loi)} to hop khong do duoc: {loi}")

    # ---- T_base va t_spawn
    dt = {}
    for k, cs in nhom.items():
        for c in cs:
            dt[c] = kq[k]["dt_to_TS754_s"]
    can = max(dt[c["callsign"]] - (c["stt"] - 1) * GIAN_CACH_S for c in arr)
    T_base = math.ceil(max(0.0, can) / BOI_T_BASE_S) * BOI_T_BASE_S

    chuyen = {}
    for c in arr:
        cs = c["callsign"]
        t_tar = T_base + (c["stt"] - 1) * GIAN_CACH_S
        chuyen[cs] = {
            "stt": c["stt"], "star": c["star"], "iaf": c["iaf"],
            "aircraft_type": c["aircraft_type"],
            "dt_to_TS754_s": dt[cs],
            "t_target_TS754_s": round(t_tar, 2),
            "t_spawn_s": round(t_tar - dt[cs], 2),
            "do_kiem": {kk: kq[f"{c['star']}|{c['aircraft_type']}|"
                              f"{c['toc_do_tiep_can']['g10']}-{c['toc_do_tiep_can']['g6']}-"
                              f"{c['toc_do_tiep_can']['g5']}-{c['toc_do_tiep_can']['thr']}"][kk]
                        for kk in ("sai_so_qua_TS754_m", "alt_tai_TS754_ft",
                                   "cas_tai_TS754_kt", "dt_TS754_den_nguong_s",
                                   "dt_TS754_den_cham_banh_s",
                                   "alt_tai_cham_banh_ft")},
        }

    dt_cb = [v["do_kiem"]["dt_TS754_den_cham_banh_s"] for v in chuyen.values()]
    if any(x is None for x in dt_cb):
        raise SystemExit("[LOI] khong do duoc dt TS754 -> cham banh (TS25RTD)")
    am = [c for c, v in chuyen.items() if v["t_spawn_s"] < -0.001]
    out = {
        "ten": TEN, "gian_cach_s": GIAN_CACH_S, "T_base_s": T_base,
        "phuong_phap": ("mo phong headless that, performance_model=bada, mau 0,25 s, "
                        "noi suy parabol tren d^2; moi to hop mot tien trinh rieng"),
        "so_to_hop_do": len(nhom), "to_hop": kq, "chuyen": chuyen,
        "t_spawn_am": am,
        "t_TS754_dau_s": T_base,
        "t_TS754_cuoi_s": round(T_base + 23 * GIAN_CACH_S, 2),
        # Moc CHAM BANH (TS25RTD) -- diem ma chuoi MOVE mat dat lay lam goc. Do
        # toi NGUONG roi dat MOVE tai TS25RTD (cach nguong 400 m) la lech san,
        # thanh buoc nhay vi tri khi chuyen tu bay sang lan.
        "dt_TS754_den_cham_banh_trung_binh_s": round(sum(dt_cb) / len(dt_cb), 2),
        "dt_TS754_den_cham_banh_min_s": round(min(dt_cb), 2),
        "dt_TS754_den_cham_banh_max_s": round(max(dt_cb), 2),
    }
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    print(f"\nT_base = {T_base:.0f} s | TS754 dau {T_base:.0f} s, "
          f"cuoi {T_base + 23 * GIAN_CACH_S:.0f} s "
          f"({(T_base + 23 * GIAN_CACH_S) / 60:.1f} phut)")
    print(f"t_spawn am: {am if am else 'khong co'}")
    print(f"Da ghi {os.path.basename(OUT)}")


if __name__ == "__main__":
    main()
