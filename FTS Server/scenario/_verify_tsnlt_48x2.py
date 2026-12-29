"""Kiem chung DOC LAP kich ban TSNLT-25-23-48X2 (TSN 25R/25L + VVLT 23R/23L song song).

Buoc 5/7. Bo kiem nay TU DOC ho so luat + TU DOC tep .scn + TU CHAY mo phong
headless roi TU TINH LAI moi so lieu. KHONG import bat ky module nao cua bo sinh
(_gen_tsnlt_48x2.py, _build_tsnlt_chains.py, _probe_tsnlt_48x2.py,
_tsn48_common.py, _gen_vvlt_*). Tep tsnlt_48x2_chains.json / .plan.json neu co
doc thi CHI de DOI CHIEU, khong bao gio lay lam ket qua.

MOT CONG THUC CU LY DUY NHAT: `cu_ly_m()` = Vincenty inverse tren ellipsoid
WGS-84, vector hoa bang numpy. Moi phep do cu ly trong tep nay (cu ly ngang giua
hai tau, cu ly toi fix, cu ly toi nguong CHC, dich chuyen giua hai mau) deu goi
dung ham nay. Phuong vi dung `phuong_vi_do()` (great-circle initial bearing).

=====================  CAC BAY DO LUONG DA XU LY (muc 4.4)  =====================
(1) TAU DA CHAM BANH KHONG PHAI LA TAU DANG BAY. Muc 18 (phan cach giua tau bay
    hai san bay) va muc 17 chi xet mau co cao do > 10 ft. Khong loc thi tau dang
    do tai ben VVLT va tau dang lan tai TSN deu bi dem vao phep do tren khong.
(2) TROI DAT do bang DICH CHUYEN GIUA HAI MAU, khong dung toc do tuc thoi cua
    engine. Tai buoc co lenh MOVE, engine quy quang duong dich ra toc do cua mot
    buoc 0,05 s -> bao hang nghin kt du dich chuyen that chi vai met.
(3) CONG 10 NM / 5 NM cua quy dinh 3.10.2 chi do TREN DOAN TIEP CAN CHOT, tuc
    chi xet mau SAU thoi diem qua fix hoi tu (TS754 / LT754). Cu ly duong thang
    toi nguong KHONG don dieu doc theo STAR: lay "mau gan cong 10 NM nhat" tren
    toan vet se bat trung diem o doan hanh trinh noi tau con bay 250 kt.
(4) MOC QUA FIX HOI TU lay theo "cu ly toi fix CUC TIEU" (noi suy parabol tren
    BINH PHUONG cu ly), khong doi tau bay xuyen tam fix: fly-by cat goc nen tau
    chi di cach tam fix vai tram met.
(5) XOA CHIEC TAU CUOI CUNG lam bs.sim.step() nem ValueError tu BEN TRONG
    step() (statebased.py: np.max tren mang 0x0). Vong lay mau boc step() trong
    try/except va dung em, ghi lai thoi diem.

Chay:
  .venv/Scripts/python.exe "FTS Server/scenario/_verify_tsnlt_48x2.py" --static
  .venv/Scripts/python.exe "FTS Server/scenario/_verify_tsnlt_48x2.py"
  (them --reuse de dung lai tep .track.json da co)
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Dung lai cac ham do cua bo kiem CHIA48 (phuong vi cua, khong che cong bo cua
# SID, bang san bay) thay vi chep sang day. Chep la tao ra hai ban co the lech
# nhau -- ma hai bo kiem phai do CUNG MOT thu thi ket luan moi so sanh duoc.
import _verify_tsnlt_chia48 as V  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
FTS = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(FTS, ".."))

TEN = "TSNLT-25-23-48X2"
SCN = os.path.join(HERE, "Kich_ban_TSN-LT_NEW", f"{TEN}.scn")
SCN_IC = f"Kich_ban_TSN-LT_NEW/{TEN}"          # KHONG tien to 'scenario/'
RULES = os.path.join(HERE, "tsnlt_48x2_25_23_rules.json")
RULES_LT = os.path.join(HERE, "vvlt_48chuyen_rules.json")
SYNONYM = os.path.join(FTS, "bluesky", "resources", "performance", "BADA", "SYNONYM.NEW")
SETTINGS = os.path.join(FTS, "settings.cfg")
PROC_TS = os.path.join(ROOT, "WebATM", "static", "data", "vatm_kmz",
                       "procedures_by_airport", "vatm_procedures_VVTS.geojson")
PROC_LT = os.path.join(ROOT, "WebATM", "static", "data", "vatm_kmz",
                       "procedures_by_airport", "vatm_procedures_VVLT.geojson")
TRACK = os.path.join(HERE, f"{TEN}.track.json")
OUT = os.path.join(HERE, f"{TEN}.kiemchung.json")

# ------------------------------------------------------------- tham so thiet ke
# Nguon: de bai kich ban + tsnlt_48x2_25_23_rules.json > gian_cach_s / cau_hinh.
T_END = 5900.0            # lenh cuoi cua .scn o 5797 s (sau khi gan lai phuong thuc 29/12)
DT_MAU = 1.0              # du cho moi phep do duoi day (xem docstring)
GIAN_CACH_S = 150.0       # rules > gian_cach_s.tai_TS754_s / tai_LT754_s
T_FIX_DAU_S = 1530.0      # chuyen den dau tien qua fix hoi tu
T_FIX_CUOI_S = 4980.0     # = 1530 + 23 x 150
DUNG_SAI_GIAN_CACH_S = 2.0
CAO_DO_FIX_FT = 3000.0    # TS754 / LT754
DUNG_SAI_CAO_DO_FT = 100.0
VNAV_LAI_MIN_S, VNAV_LAI_MAX_S = 15.0, 30.0
TOL_FIX_NM = 0.20         # dung sai khop toa do waypoint voi toa do fix cong bo
NGUONG_BAY_FT = 10.0      # muc 4.4: chi tau > 10 ft moi la "dang bay"
ZONER_NM = 3.0            # ZONER 3 cua chinh .scn
ZONEDH_FT = 1000.0        # ZONEDH 1000 cua chinh .scn
R_CUA_RA_NM = 15.0        # ban kinh quanh XOBAV / SARIP (muc 24)
CHENH_CAO_LD4_FT = 1000.0 # Bang 43: chenh cao thiet ke giua SID TSN va LT
NHAY_TOI_DA_NM = 2.0      # muc 25
CONG = ((10.0, 160.0, 180.0), (5.0, 150.0, 160.0))   # quy dinh 3.10.2

# Toa do fix cong bo — de bai + vatm_procedures_*.geojson (doi chieu o muc 9/10).
IAF_TSN = {"VAVLA": (11.07298, 106.92295),
           "GUTAX": (10.54533, 106.45138),
           "MOXEB": (10.89944, 106.46278)}
CUA_VAO_TSN = {"VAVLA": "TS-GA01", "GUTAX": "TS-GA02", "MOXEB": "TS-GA03"}
# STAR -> cua vao (Bang 39 "Diem vao STAR va cua vao tuong ung"). TU CHEP LAI,
# can cho muc 28 de doi chieu cua GAN NHAT voi cua DO TU .scn.
B31_STAR_CUA = {"BMT 9F": "TS-GA01", "BIXEX 9F": "TS-GA01", "TRN 9F": "TS-GA02",
                "VEPKI 9F": "TS-GA02", "SAPEN 9F": "TS-GA03"}
FIX_RA_TSN = {"PATMA": (12.33639, 107.81), "BIXEX": (11.60361, 108.13861),
              "NIXIV": (9.39333, 106.63389), "DADEM": (10.89556, 105.22806),
              "TRN": (10.08338, 105.70552), "POTIX": (10.23472, 105.61667)}
CUA_RA_TSN = {"PATMA": "TS-GD01", "BIXEX": "TS-GD02", "NIXIV": "TS-GD03",
              "DADEM": "TS-GD04", "TRN": "TS-GD04", "POTIX": "TS-GD04"}
# Cua ra DUNG CHUNG giua hai san (LD4 — Bang 40 / Bang 43 / TC-14).
XOBAV = (10.14028, 106.6425)
SARIP = (10.65139, 106.19141)
TS755 = (10.98047, 106.80886)     # LD1: mach MOXEB -> TS755 -> IF BI CAM
TS754 = (10.89064, 106.83756)
LT754 = (10.9010472, 107.1975)    # vvlt_48chuyen_rules.json > fix_hoi_tu
# Nguong CHC — de bai (TSN) / vvlt_48chuyen_rules.json > duong_chc (VVLT).
THR = {"25R": (10.824856, 106.663176), "25L": (10.823714, 106.669531),
       "23R": (10.7980091, 107.0536339), "23L": (10.7950806, 107.0557806)}
BRG = {"25R": 249.1, "25L": 249.1, "23R": 234.1, "23L": 234.07}
# Ket qua chia tai PHAI DAT — rules > chia_tai_luong.{den,di}.ket_qua_theo_cua(_ra)
CHIA_DEN = {"TS-GA01": 20, "TS-GA02": 3, "TS-GA03": 1}
CHIA_DI = {"TS-GD01": 17, "TS-GD02": 2, "TS-GD03": 2, "TS-GD04": 3}

# DER 25L -- dau phia Tay cua tim duong CHC trong runway_centerlines.geojson.
# Can cho muc 27 (gradient thiet ke tinh TU DER, khong tu diem roi dat).
DER_25L = (10.81135885, 106.63682522)

KQ: list[tuple[str, bool, str, str]] = []       # (ten, dat, tieu_chi, tri_do_duoc)


def bang_48_goc() -> dict:
    """{callsign goc: hang bang 48 chuyen} -- chang va huong bay THAT.

    Ho so luat cua kich ban nay khong co muc `phan_chia_48`; bang O/D nam trong
    ho so cua nhanh CHIA48 (cung 48 lan chuyen ay, cung bang nguon). Bo kiem doc
    THANG tu do chu khong hoi bo sinh.
    """
    p = os.path.join(HERE, "tsnlt_chia48_25_23_rules.json")
    if not os.path.exists(p):
        raise SystemExit(f"[LOI] thieu {os.path.basename(p)} -- can bang 48 chuyen "
                         f"de doi chieu huong bay (muc 28)")
    return {x["callsign"]: x
            for x in json.load(open(p, encoding="utf-8"))["phan_chia_48"]["bang_48"]}


def kq(ten: str, dat: bool, tieu_chi: str, tri: str) -> None:
    KQ.append((ten, dat, tieu_chi, tri))
    print(f"[{'ĐẠT' if dat else 'KHÔNG ĐẠT':9s}] {ten}\n"
          f"              tiêu chí : {tieu_chi}\n"
          f"              đo được  : {tri}")


# ============================================================ HINH HOC (tu viet)
_A = 6378137.0                     # ban truc lon WGS-84 [m]
_F = 1.0 / 298.257223563           # do det WGS-84
_B = _A * (1.0 - _F)


def cu_ly_m(lat1, lon1, lat2, lon2):
    """Cu ly Vincenty inverse tren ellipsoid WGS-84 [m]. Vector hoa, broadcast.

    CONG THUC CU LY DUY NHAT cua tep nay. Lap toi da 20 vong; cap diem trung
    nhau (sinSigma = 0) tra 0,0 m thay vi NaN.
    """
    lat1, lon1, lat2, lon2 = np.broadcast_arrays(
        np.radians(np.asarray(lat1, dtype=float)),
        np.radians(np.asarray(lon1, dtype=float)),
        np.radians(np.asarray(lat2, dtype=float)),
        np.radians(np.asarray(lon2, dtype=float)))
    u1 = np.arctan((1.0 - _F) * np.tan(lat1))
    u2 = np.arctan((1.0 - _F) * np.tan(lat2))
    su1, cu1, su2, cu2 = np.sin(u1), np.cos(u1), np.sin(u2), np.cos(u2)
    el = lon2 - lon1
    lam = np.array(el, dtype=float, copy=True)
    sin_sigma = cos_sigma = sigma = cos2a = cos2sm = None
    for _ in range(20):
        sl, cl = np.sin(lam), np.cos(lam)
        sin_sigma = np.hypot(cu2 * sl, cu1 * su2 - su1 * cu2 * cl)
        cos_sigma = su1 * su2 + cu1 * cu2 * cl
        sigma = np.arctan2(sin_sigma, cos_sigma)
        an = np.where(sin_sigma == 0.0, 1.0, sin_sigma)
        sin_a = cu1 * cu2 * sl / an
        cos2a = np.clip(1.0 - sin_a * sin_a, 1e-16, 1.0)
        cos2sm = cos_sigma - 2.0 * su1 * su2 / cos2a
        cc = _F / 16.0 * cos2a * (4.0 + _F * (4.0 - 3.0 * cos2a))
        moi = el + (1.0 - cc) * _F * sin_a * (
            sigma + cc * sin_sigma * (cos2sm + cc * cos_sigma
                                      * (-1.0 + 2.0 * cos2sm * cos2sm)))
        # nanmax: o muc 18/24 cot ma tran co NaN (tau chua sinh / da xoa). Dung
        # np.max thi NaN lam phep so hoi tu luon False -> chay du 20 vong vo ich.
        with np.errstate(invalid="ignore"):
            het = np.all(np.isnan(moi - lam)) or np.nanmax(np.abs(moi - lam)) < 1e-12
        lam = moi
        if het:
            break
    usq = cos2a * (_A * _A - _B * _B) / (_B * _B)
    aa = 1.0 + usq / 16384.0 * (4096.0 + usq * (-768.0 + usq * (320.0 - 175.0 * usq)))
    bb = usq / 1024.0 * (256.0 + usq * (-128.0 + usq * (74.0 - 47.0 * usq)))
    dsig = bb * sin_sigma * (
        cos2sm + bb / 4.0 * (cos_sigma * (-1.0 + 2.0 * cos2sm * cos2sm)
                             - bb / 6.0 * cos2sm * (-3.0 + 4.0 * sin_sigma ** 2)
                             * (-3.0 + 4.0 * cos2sm * cos2sm)))
    s = _B * aa * (sigma - dsig)
    return np.where(sin_sigma == 0.0, 0.0, s)


def cu_ly_nm(lat1, lon1, lat2, lon2):
    return cu_ly_m(lat1, lon1, lat2, lon2) / 1852.0


def phuong_vi_do(lat1, lon1, lat2, lon2):
    """Phuong vi dau (great-circle initial bearing) [do], vector hoa."""
    p1 = np.radians(np.asarray(lat1, dtype=float))
    p2 = np.radians(np.asarray(lat2, dtype=float))
    dl = np.radians(np.asarray(lon2, dtype=float) - np.asarray(lon1, dtype=float))
    y = np.sin(dl) * np.cos(p2)
    x = np.cos(p1) * np.sin(p2) - np.sin(p1) * np.cos(p2) * np.cos(dl)
    return np.degrees(np.arctan2(y, x)) % 360.0


def doc_truc_nm(lat, lon, thr, brg_do):
    """Cu ly DOC TRUC tu nguong theo chieu ha canh [NM]; am = con truoc nguong."""
    d = cu_ly_nm(thr[0], thr[1], lat, lon)
    b = phuong_vi_do(thr[0], thr[1], lat, lon)
    return d * np.cos(np.radians(b - brg_do))


def dinh_parabol(t0, t1, t2, y0, y1, y2):
    """Dinh cua parabol qua ba diem; tra (t_dinh, y_dinh). y la BINH PHUONG cu ly."""
    d1, d2 = t1 - t0, t1 - t2
    mau = d1 * (y1 - y2) - d2 * (y1 - y0)
    if abs(mau) < 1e-12:
        return t1, y1
    ts = t1 - 0.5 * (d1 * d1 * (y1 - y2) - d2 * d2 * (y1 - y0)) / mau
    if not (min(t0, t2) <= ts <= max(t0, t2)):
        return t1, y1
    # noi suy Lagrange de lay tri tai dinh
    ys = (y0 * (ts - t1) * (ts - t2) / ((t0 - t1) * (t0 - t2))
          + y1 * (ts - t0) * (ts - t2) / ((t1 - t0) * (t1 - t2))
          + y2 * (ts - t0) * (ts - t1) / ((t2 - t0) * (t2 - t1)))
    return ts, max(ys, 0.0)


def cpa_toi_diem(v: np.ndarray, p: tuple[float, float],
                 t_min: float = -1e9, t_max: float = 1e9):
    """(t_gan_nhat, cu_ly_nm, cao_do_ft) — noi suy parabol tren BINH PHUONG cu ly."""
    m = (v[:, 0] >= t_min) & (v[:, 0] <= t_max)
    if not m.any():
        return None, None, None
    w = v[m]
    d = cu_ly_nm(p[0], p[1], w[:, 1], w[:, 2])
    i = int(np.argmin(d))
    if 0 < i < len(w) - 1:
        ts, y = dinh_parabol(w[i - 1, 0], w[i, 0], w[i + 1, 0],
                             d[i - 1] ** 2, d[i] ** 2, d[i + 1] ** 2)
        alt = float(np.interp(ts, w[:, 0], w[:, 3]))
        return float(ts), float(math.sqrt(y)), alt
    return float(w[i, 0]), float(d[i]), float(w[i, 3])


# ============================================================ DOC .scn (tu viet)
def gio(s: str) -> float:
    h, m, sec = s.split(":")
    return int(h) * 3600 + int(m) * 60 + float(sec)


def doc_scn(path: str) -> dict:
    """Phan tich than .scn thanh cac bang lenh. KHONG dung ham nao cua bo sinh."""
    raw = open(path, encoding="utf-8").read().splitlines()
    than, loi_dinh_dang = [], []
    for i, ln in enumerate(raw, 1):
        s = ln.strip()
        if not s or s.startswith("#"):
            continue
        if ">" not in s:
            loi_dinh_dang.append((i, s[:80]))
            continue
        t, c = s.split(">", 1)
        than.append((i, gio(t), t, c.strip()))
    cre, addwpt, spd, vnav, lnav, move, dele, delrte, cauhinh = {}, {}, [], [], [], {}, {}, {}, []
    for i, t, ts, c in than:
        v = c.split(None, 1)
        verb = v[0].upper()
        arg = v[1] if len(v) > 1 else ""
        if verb == "CRE":
            a = arg.split(",")
            cre[a[0].strip()] = dict(dong=i, t=t, ts=ts, loai_tb=a[1].strip(),
                                     lat=float(a[2]), lon=float(a[3]),
                                     hdg=float(a[4]), alt=float(a[5]), spd=float(a[6]))
        elif verb == "ADDWPT":
            p = arg.split()
            acid = p[0]
            if len(p) >= 2 and "," in p[1]:
                la, lo = p[1].split(",")
                addwpt.setdefault(acid, []).append(
                    dict(dong=i, t=t, lat=float(la), lon=float(lo),
                         alt=(p[2] if len(p) > 2 else None),
                         spd=(p[3] if len(p) > 3 else None), tho=p))
            else:
                addwpt.setdefault(acid, [])      # FLYOVER / FLYBY — bo qua
        elif verb == "SPD":
            p = arg.split()
            spd.append(dict(dong=i, t=t, acid=p[0], v=float(p[1])))
        elif verb == "VNAV":
            p = arg.split()
            vnav.append(dict(dong=i, t=t, acid=p[0], tri=p[1].upper()))
        elif verb == "LNAV":
            lnav.append(dict(dong=i, t=t, acid=arg.split()[0]))
        elif verb == "MOVE":
            a = arg.split(",")
            move.setdefault(a[0].strip(), []).append(
                dict(dong=i, t=t, lat=float(a[1]), lon=float(a[2]),
                     alt=float(a[3]), hdg=float(a[4]), spd=float(a[5])))
        elif verb == "DEL":
            dele.setdefault(arg.split()[0], []).append(t)
        elif verb == "DELRTE":
            delrte.setdefault(arg.split()[0], []).append(t)
        else:
            cauhinh.append((i, t, ts, verb, arg))
    return dict(than=than, raw=raw, cre=cre, addwpt=addwpt, spd=spd, vnav=vnav,
                lnav=lnav, move=move, dele=dele, delrte=delrte, cauhinh=cauhinh,
                loi_dinh_dang=loi_dinh_dang,
                t_cuoi=max(t for _, t, _, _ in than))


def ma_icao_bada(path: str) -> set[str]:
    """Tap MA ICAO (cot 2) cua SYNONYM.NEW — tu phan tich, khong goi engine."""
    out = set()
    for ln in open(path, encoding="latin-1"):
        if not ln.startswith("CD"):
            continue
        p = ln.split()
        if len(p) < 3:
            continue
        out.add(p[2] if p[1] in ("*", "-") else p[1])
    return out


# ============================================================ MO PHONG headless
SIM_CODE = r"""
import os, sys, json
sys.path.insert(0, os.environ['FTS_DIR'])
import bluesky as bs
bs.init(mode='sim', detached=True)
bs.stack.stack('IC ' + os.environ['SCN_IC'])
bs.sim.op()
T_END = float(os.environ['T_END']); DT = float(os.environ['DT_MAU'])
mau = {}; ntraf = []; conf = {}; conf_n = []; nl = 0.0; loi = None
cd = getattr(bs.traf, 'cd', None)
while bs.sim.simt < T_END:
    try:
        bs.sim.step()
    except Exception as e:
        loi = [round(float(bs.sim.simt), 2), type(e).__name__, str(e)[:240]]
        break
    t = float(bs.sim.simt)
    if t < nl:
        continue
    nl += DT
    tr = round(t, 2)
    ntraf.append((tr, int(bs.traf.ntraf)))
    lat = bs.traf.lat; lon = bs.traf.lon; alt = bs.traf.alt
    gs = bs.traf.gs; cas = bs.traf.cas; hdg = bs.traf.hdg
    for i, a in enumerate(bs.traf.id):
        mau.setdefault(a, []).append((tr, round(float(lat[i]), 7),
            round(float(lon[i]), 7), round(float(alt[i]) * 3.280839895, 1),
            round(float(gs[i]) / 0.514444, 2), round(float(cas[i]) / 0.514444, 2),
            round(float(hdg[i]), 1)))
    if cd is not None:
        cp = getattr(cd, 'confpairs_unique', None) or ()
        conf_n.append((tr, len(cp)))
        for pr in cp:
            k = '|'.join(sorted(pr))
            if k in conf:
                conf[k][1] += 1
                conf[k][2] = tr
            else:
                conf[k] = [tr, 1, tr]
out = {'mau': mau, 'ntraf': ntraf, 'conf': conf, 'conf_n': conf_n, 'loi': loi,
       'simt_cuoi': round(float(bs.sim.simt), 2),
       'perf': str(getattr(bs.settings, 'performance_model', '?')),
       'conf_all': ['|'.join(sorted(x)) for x in getattr(cd, 'confpairs_all', [])],
       'los_all': ['|'.join(sorted(x)) for x in getattr(cd, 'lospairs_all', [])]}
json.dump(out, open(os.environ['TRACK'], 'w'))
"""


def chay_sim() -> None:
    env = {**os.environ, "FTS_DIR": FTS, "SCN_IC": SCN_IC, "TRACK": TRACK,
           "T_END": str(T_END), "DT_MAU": str(DT_MAU),
           "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
    r = subprocess.run([sys.executable, "-c", SIM_CODE], cwd=FTS, env=env,
                       capture_output=True, text=True, timeout=7200,
                       encoding="utf-8", errors="replace")
    if r.returncode != 0 or not os.path.exists(TRACK):
        print((r.stdout or "")[-2000:])
        print((r.stderr or "")[-3000:])
        sys.exit(1)


# ============================================================ KIEM TINH (A)
def kiem_tinh(S: dict, R: dict, RLT: dict) -> dict:          # noqa: C901, PLR0915
    """Muc 1-14: chi doc .scn + ho so luat, tu tinh lai. Vai giay."""
    cre = S["cre"]
    addwpt = S["addwpt"]
    acids = sorted(cre)
    tsn = sorted(a for a in acids if a.endswith("T"))
    lt = sorted(a for a in acids if not a.endswith("T"))
    # ARR / DEP suy DOC LAP tu tham so cua CRE: tau sinh tren khong (alt > 0,
    # spd > 0) la ARR; tau sinh tai cho (alt = 0, spd = 0) la DEP.
    arr = sorted(a for a in acids if cre[a]["alt"] > 0.0)
    dep = sorted(a for a in acids if cre[a]["alt"] == 0.0 and cre[a]["spd"] == 0.0)
    arr_tsn = [a for a in arr if a.endswith("T")]
    arr_lt = [a for a in arr if not a.endswith("T")]
    dep_tsn = [a for a in dep if a.endswith("T")]
    dep_lt = [a for a in dep if not a.endswith("T")]
    ghi: dict = {"acid": {"tsn": tsn, "lt": lt},
                 "arr": {"tsn": arr_tsn, "lt": arr_lt},
                 "dep": {"tsn": dep_tsn, "lt": dep_lt}}

    # ---------------------------------------------------------------- [1]
    dt = [(i, ts) for i, _t, ts, c in S["than"] if c.upper().startswith("DTMULT")]
    ok1 = len(dt) == 1 and dt[0][1] == "00:00:00.00"
    kq("1. DTMULT đúng một lần, tại 00:00:00.00",
       ok1, "xuất hiện đúng 1 lần VÀ mốc giờ = 00:00:00.00 (mục 4.1)",
       f"{len(dt)} lần, mốc giờ {[x[1] for x in dt]}")

    # ---------------------------------------------------------------- [2]
    xau = [(i, c) for i, _t, _ts, c in S["than"]
           if c.upper().startswith("IC ") and "scenario/" in c.lower()]
    kq("2. Không dòng IC nào kèm tiền tố scenario/", not xau,
       "0 dòng IC chứa 'scenario/' (settings.cfg đã có scenario_path)",
       f"{len(xau)} dòng vi phạm"
       + (f": {xau[:3]}" if xau else f"; tổng số dòng lệnh {len(S['than'])}"))

    # ---------------------------------------------------------------- [3]
    dem_cre: dict[str, int] = {}
    for _i, _t, _ts, c in S["than"]:
        if c.upper().startswith("CRE "):
            k = c.split(None, 1)[1].split(",")[0].strip()
            dem_cre[k] = dem_cre.get(k, 0) + 1
    dup = sorted(a for a, n in dem_cre.items() if n > 1)
    ok3 = len(acids) == 96 and len(tsn) == 48 and len(lt) == 48 and not dup
    kq("3. Đúng 96 ACID phân biệt — 48 hậu tố T (VVTS) + 48 (VVLT)", ok3,
       "96 ACID phân biệt, 48 kết thúc bằng T, 48 còn lại, 0 ACID trùng",
       f"{len(acids)} ACID ({len(tsn)} hậu tố T + {len(lt)} không hậu tố); "
       f"{len(dup)} ACID trùng; phân loại từ tham số CRE: "
       f"{len(arr)} ARR ({len(arr_tsn)} TSN + {len(arr_lt)} LT) / "
       f"{len(dep)} DEP ({len(dep_tsn)} TSN + {len(dep_lt)} LT)")

    # ---------------------------------------------------------------- [4]
    thieu4, n_wp = [], 0
    for a, ws in S["addwpt"].items():
        for w in ws:
            n_wp += 1
            if w["alt"] is None or w["spd"] is None:
                thieu4.append((a, w["dong"], " ".join(w["tho"])[:60]))
    kq("4. Mọi ADDWPT toạ độ đều có CẢ cao độ VÀ tốc độ", not thieu4,
       "0 ADDWPT toạ độ thiếu alt hoặc spd (bẫy VMO, mục 4.3); bỏ qua FLYOVER/FLYBY",
       f"{n_wp} ADDWPT toạ độ, {len(thieu4)} thiếu"
       + (f": {thieu4[:3]}" if thieu4 else ""))

    # ---------------------------------------------------------------- [5]
    # SPD chi duoc phat cho tau DANG DUNG YEN: lenh MOVE/CRE gan nhat TRUOC do
    # cua chinh acid phai co toc do 0 (muc 4.1 — SPD cho tau DANG BAY khoa
    # swvnavspd va tau bo qua moi khong che toc do tren lo trinh).
    #
    # SUA TIEU CHI 27/12 — THU TU phai la (moc gio, SO DONG), khong phai moc gio
    # don thuan. Lan do dau bao 24 vi pham, toan bo la SPD khoi hanh lan cua
    # nhanh VVLT. Chung minh day la LOI PHEP DO: ba vi du dau (dong .scn)
    #   90: 00:09:30.00>CRE  VJC890,A321,...,0,0        <- toc do 0
    #   91: 00:09:30.50>SPD  VJC890 5
    #   92: 00:09:30.50>MOVE VJC890,...,5.0             <- CUNG moc gio, SAU SPD
    # `simstack` xu ly lenh THEO THU TU TRONG TEP trong cung mot moc gio, nen
    # lenh thuc su co hieu luc TRUOC `SPD` la `CRE` 0 kt — tau dung yen that.
    # Phep so cu dung `m["t"] <= s["t"]` nen keo ca dong 92 vao va bao oan.
    vp5, ct5 = [], []
    for s in S["spd"]:
        a = s["acid"]
        kh = (s["t"], s["dong"])
        truoc = [(cre[a]["t"], cre[a]["dong"], cre[a]["spd"], "CRE")] if a in cre else []
        truoc += [(m["t"], m["dong"], m["spd"], "MOVE") for m in S["move"].get(a, [])]
        truoc = [x for x in truoc if (x[0], x[1]) < kh]
        if not truoc:
            vp5.append((a, s["dong"], "khong co CRE/MOVE truoc do"))
            continue
        tg, dg, vg, ng = max(truoc, key=lambda x: (x[0], x[1]))
        ct5.append([a, round(s["t"], 2), s["v"], ng, round(s["t"] - tg, 2), vg])
        if vg != 0.0:
            vp5.append((a, s["dong"], f"{ng} dong {dg} t={tg:.2f}s co toc do {vg} kt"))
    kq("5. SPD chỉ phát cho tàu đang đứng yên trên mặt đất", not vp5,
       "với mỗi SPD, lệnh MOVE/CRE gần nhất TRƯỚC đó của chính ACID phải có tốc độ 0 kt",
       f"{len(S['spd'])} lệnh SPD, {len(vp5)} vi phạm; độ trễ SPD so với lệnh 0 kt "
       f"{min(x[4] for x in ct5):.2f}–{max(x[4] for x in ct5):.2f} s"
       + (f"; VI PHẠM {vp5[:4]}" if vp5 else ""))

    # ---------------------------------------------------------------- [6]
    # Sau SPD (kem nap lo trinh) phai phat LAI VNAV ON 15-30 s. SPD khoi hanh
    # lan (5 kt, phat khi tau CHUA co lo trinh VNAV nao) khong thuoc dien nay:
    # luc do tau duoc dieu khien bang MOVE, chua co VNAV de tra quyen.
    von: dict[str, list[float]] = {}
    for v in S["vnav"]:
        if v["tri"] == "ON":
            von.setdefault(v["acid"], []).append(v["t"])
    vp6, do6, bo_qua6 = [], [], []
    for s in S["spd"]:
        a = s["acid"]
        if a not in dep:
            vp6.append((a, "SPD phat cho tau KHONG phai DEP"))
            continue
        tr = [t for t in von.get(a, []) if t <= s["t"] + 1e-6]
        if not tr:
            bo_qua6.append([a, round(s["t"], 2), s["v"]])
            continue
        sau = sorted(t - s["t"] for t in von.get(a, []) if t > s["t"] + 1e-6)
        trong = [d for d in sau if VNAV_LAI_MIN_S <= d <= VNAV_LAI_MAX_S]
        if trong:
            do6.append(round(min(trong), 2))
        else:
            vp6.append((a, f"SPD t={s['t']:.2f}s khong co VNAV ON trong "
                           f"{VNAV_LAI_MIN_S:.0f}-{VNAV_LAI_MAX_S:.0f} s "
                           f"(cac moc sau: {[round(d, 1) for d in sau[:3]]})"))
    kq("6. Mỗi SPD nạp lộ trình của tàu DEP đều có VNAV ON phát lại sau 15–30 s",
       not vp6,
       f"mọi SPD phát SAU khi đã có VNAV ON phải có thêm một VNAV ON trong "
       f"{VNAV_LAI_MIN_S:.0f}–{VNAV_LAI_MAX_S:.0f} s (mục 4.1 — trả quyền tốc độ)",
       f"{len(do6)}/{len(do6) + len(vp6)} SPD nạp lộ trình đạt, độ trễ "
       f"{min(do6):.2f}–{max(do6):.2f} s; {len(bo_qua6)} SPD khởi hành lăn "
       f"(tàu chưa có VNAV, điều khiển bằng MOVE) được loại khỏi phép kiểm"
       + (f"; VI PHẠM {vp6[:4]}" if vp6 else ""))

    # ---------------------------------------------------------------- [7]
    ma = ma_icao_bada(SYNONYM)
    xau7 = sorted({c["loai_tb"] for c in cre.values() if c["loai_tb"] not in ma})
    loai = sorted({c["loai_tb"] for c in cre.values()})
    kq("7. Mọi loại tàu bay trong CRE là mã ICAO có trong SYNONYM.NEW", not xau7,
       "mỗi loại trong CRE phải có ở cột 2 của SYNONYM.NEW; KHÔNG được là tên tệp "
       "BADA kiểu A21N__ (bẫy rơi về hiệu năng B747-400, mục 4.1)",
       f"{len(loai)} loại dùng trong kịch bản {loai}; {len(ma)} mã ICAO trong "
       f"SYNONYM.NEW; {len(xau7)} loại không khớp" + (f": {xau7}" if xau7 else ""))

    # ---------------------------------------------------------------- [8]
    so_wp = {a: len(S["addwpt"].get(a, [])) for a in acids}
    it8 = sorted((a, n) for a, n in so_wp.items() if n < 2)
    kq("8. Mỗi ACID có ≥ 2 ADDWPT toạ độ", not it8,
       "≥ 2 ADDWPT toạ độ cho mọi ACID (lộ trình 1 điểm → engine KHÔNG BAO GIỜ xoá "
       "tàu, mục 4.1)",
       f"ít nhất {min(so_wp.values())} điểm, nhiều nhất {max(so_wp.values())} điểm; "
       f"{len(it8)} ACID dưới ngưỡng" + (f": {it8[:5]}" if it8 else ""))

    # ---------------------------------------------------------------- [9]
    # Anh xa moi ARR cua VVTS ve CUA VAO bang TOA DO waypoint so voi toa do IAF.
    dem9 = {k: 0 for k in CHIA_DEN}
    chi9, vp9 = {}, []
    for a in arr_tsn:
        ws = S["addwpt"].get(a, [])
        khop = []
        for ten, p in IAF_TSN.items():
            d = min(float(cu_ly_nm(p[0], p[1], w["lat"], w["lon"])) for w in ws)
            if d <= TOL_FIX_NM:
                khop.append((ten, round(d, 4)))
        if len(khop) != 1:
            vp9.append((a, f"khop {len(khop)} IAF: {khop}"))
            continue
        cua = CUA_VAO_TSN[khop[0][0]]
        dem9[cua] += 1
        chi9[a] = [khop[0][0], cua, khop[0][1]]
    # TU 29/12/2026 tieu chi doi: huong bay THAT cua tung chuyen THANG ty le chia
    # tai theo cua. Bang 31 tro thanh MOC DOI CHIEU. Muc nay khong con doi hoi
    # trung khit bang, ma doi hoi MOI chuyen lech bang phai duoc muc 28 giai thich
    # (cua da gan DUNG LA cua gan huong bay that nhat). Vua lech bang VUA khong o
    # cua gan nhat thi van la LOI.
    _tc9, _l9 = V.chon_cua_doc_lap(R, b48=bang_48_goc())
    lech_kgt_9 = sorted(a for a in arr_tsn
                        if a in _tc9 and _tc9[a]["da_gan"] != _tc9[a]["gan_nhat"])
    kq("9. Chia tải luồng ĐẾN TSN theo cửa vào — lệch Bảng 31 phải do hướng bay",
       not vp9 and not lech_kgt_9,
       f"mốc Bảng 31 là {CHIA_DEN}; từ 29/12/2026 bảng này là MỐC ĐỐI CHIẾU, không "
       f"phải ràng buộc: tiêu chí là mọi chuyến lệch bảng đều phải đang ở cửa GẦN "
       f"HƯỚNG BAY THẬT NHẤT (mục 28). Ánh xạ bằng TOẠ ĐỘ waypoint so với IAF, dung "
       f"sai {TOL_FIX_NM} NM",
       f"mốc {CHIA_DEN}; đo được {dem9}; {len(chi9)}/24 ARR ánh xạ được 1 cửa duy "
       f"nhất; {len(lech_kgt_9)} chuyến lệch bảng mà KHÔNG ở cửa gần nhất"
       + (f"; BẤT THƯỜNG {vp9[:4]}" if vp9 else "")
       + (f"; KHÔNG GIẢI THÍCH ĐƯỢC {lech_kgt_9}" if lech_kgt_9 else ""))

    # ---------------------------------------------------------------- [10]
    # Anh xa moi DEP cua VVTS ve CUA RA bang toa do fix CUOI, roi KIEM CHUNG
    # them bang diem trung gian cong bo cua cua do (XOBAV / SARIP).
    dem10 = {k: 0 for k in CHIA_DI}
    chi10, vp10 = {}, []
    for a in dep_tsn:
        ws = S["addwpt"].get(a, [])
        if not ws:
            vp10.append((a, "khong co ADDWPT"))
            continue
        c_ = ws[-1]
        kh = [(ten, round(float(cu_ly_nm(p[0], p[1], c_["lat"], c_["lon"])), 4))
              for ten, p in FIX_RA_TSN.items()
              if float(cu_ly_nm(p[0], p[1], c_["lat"], c_["lon"])) <= TOL_FIX_NM]
        if len(kh) != 1:
            vp10.append((a, f"fix cuoi ({c_['lat']},{c_['lon']}) khop {kh}"))
            continue
        cua = CUA_RA_TSN[kh[0][0]]
        dem10[cua] += 1
        qua = {}
        for ten, p in (("XOBAV", XOBAV), ("SARIP", SARIP)):
            qua[ten] = round(min(float(cu_ly_nm(p[0], p[1], w["lat"], w["lon"]))
                                 for w in ws), 3)
        chi10[a] = [kh[0][0], cua, kh[0][1], qua]
        if cua == "TS-GD03" and qua["XOBAV"] > TOL_FIX_NM:
            vp10.append((a, f"gan TS-GD03 nhung khong qua XOBAV ({qua['XOBAV']} NM)"))
        if cua == "TS-GD04" and qua["SARIP"] > TOL_FIX_NM:
            vp10.append((a, f"gan TS-GD04 nhung khong qua SARIP ({qua['SARIP']} NM)"))
    # Cung doi tieu chi nhu muc 9.
    lech_kgt_10 = sorted(a for a in dep_tsn
                         if a in _tc9 and _tc9[a]["da_gan"] != _tc9[a]["gan_nhat"])
    kq("10. Chia tải luồng ĐI TSN theo cửa ra — lệch Bảng 12+40 phải do hướng bay",
       not vp10 and not lech_kgt_10,
       f"mốc Bảng 12+40 là {CHIA_DI}; từ 29/12/2026 là MỐC ĐỐI CHIẾU: mọi chuyến lệch "
       f"bảng phải đang ở cửa GẦN HƯỚNG BAY THẬT NHẤT (mục 28). Ánh xạ bằng toạ độ fix "
       f"CUỐI, kiểm chứng chéo bằng XOBAV (GD03) / SARIP (GD04)",
       f"mốc {CHIA_DI}; đo được {dem10}; {len(chi10)}/24 DEP ánh xạ được; "
       f"{len(lech_kgt_10)} chuyến lệch bảng mà KHÔNG ở cửa gần nhất"
       + (f"; BẤT THƯỜNG {vp10[:4]}" if vp10 else "")
       + (f"; KHÔNG GIẢI THÍCH ĐƯỢC {lech_kgt_10}" if lech_kgt_10 else ""))

    # ---------------------------------------------------------------- [11]
    vp11, bang11 = [], {}
    for a in dep:
        alts = [float(w["alt"].lstrip("+-@")) for w in S["addwpt"].get(a, [])
                if w["alt"] is not None]
        bang11[a] = alts
        for i in range(1, len(alts)):
            if alts[i] < alts[i - 1] - 1e-9:
                vp11.append((a, f"{alts[i - 1]:.0f} -> {alts[i]:.0f} ft tai diem {i}"))
    kq("11. Cao độ SID đơn điệu KHÔNG GIẢM cho cả 48 chuyến đi", not vp11,
       "chuỗi cao độ các ADDWPT của mọi DEP không được giảm (phép kiểm rẻ tiền phát "
       "hiện nối nhầm nhiều phương án SID, mục 4.3)",
       f"{len(bang11)} chuyến đi, {sum(len(v) for v in bang11.values())} điểm; "
       f"{len(vp11)} bước giảm" + (f": {vp11[:4]}" if vp11 else "")
       + f"; cao độ cuối {min(v[-1] for v in bang11.values()):.0f}–"
         f"{max(v[-1] for v in bang11.values()):.0f} ft")

    # ---------------------------------------------------------------- [12]
    # LICH tai fix hoi tu. Nguon: rules TSN co t_target_TS754_s tung chuyen;
    # nhanh VVLT chi co gian_cach + tong thoi gian luong den -> suy lai lich.
    tg = sorted(float(c["t_target_TS754_s"]) for c in R["chuyen_bay_vvts"]
                if c["loai"] == "ARR")
    iv_ts = [round(tg[i] - tg[i - 1], 3) for i in range(1, len(tg))]
    gc_lt = float(RLT["gian_cach_s"]["tai_LT754_s"])
    tong_lt = float(RLT["gian_cach_s"]["tong_thoi_gian_luong_den_s"])
    n_iv_lt = int(round(tong_lt / gc_lt))
    ok12 = (len(iv_ts) == 23 and all(abs(x - GIAN_CACH_S) < 1e-6 for x in iv_ts)
            and n_iv_lt == 23 and abs(gc_lt - GIAN_CACH_S) < 1e-6
            and len(arr_tsn) == 24 and len(arr_lt) == 24
            and abs(T_FIX_DAU_S + 23 * GIAN_CACH_S - T_FIX_CUOI_S) < 1e-6)
    drt = {}
    for nm_, g in (("TSN", arr_tsn), ("LT", arr_lt)):
        ts_ = sorted(S["delrte"][a][0] for a in g if a in S["delrte"])
        iv = [round(ts_[i] - ts_[i - 1], 2) for i in range(1, len(ts_))]
        drt[nm_] = dict(n=len(ts_), dau=round(ts_[0], 2), cuoi=round(ts_[-1], 2),
                        iv_min=min(iv), iv_max=max(iv),
                        iv_tb=round(sum(iv) / len(iv), 2), so_khoang=len(iv))
    kq("12. Giãn cách theo LỊCH tại TS754 và LT754 = 150,0 s × 23 khoảng mỗi sân",
       ok12,
       f"23 khoảng đúng {GIAN_CACH_S:.1f} s mỗi sân; đầu {T_FIX_DAU_S:.0f} s, cuối "
       f"{T_FIX_CUOI_S:.0f} s; 24 ARR mỗi sân có mặt trong .scn",
       f"TSN (rules t_target_TS754_s): {len(iv_ts)} khoảng, tất cả = {set(iv_ts)} s, "
       f"span {tg[-1] - tg[0]:.0f} s; VVLT (rules gian_cach_s): {gc_lt:.1f} s × "
       f"{n_iv_lt} khoảng = {tong_lt:.0f} s; .scn có {len(arr_tsn)} + {len(arr_lt)} "
       f"ARR. Mốc lệnh DELRTE (bàn giao chạm bánh — HẠ LƯU của fix hội tụ nên phân "
       f"tán theo tốc độ tiếp cận): TSN {drt['TSN']['iv_min']:.1f}–"
       f"{drt['TSN']['iv_max']:.1f} s (tb {drt['TSN']['iv_tb']:.2f}), LT "
       f"{drt['LT']['iv_min']:.1f}–{drt['LT']['iv_max']:.1f} s "
       f"(tb {drt['LT']['iv_tb']:.2f})")

    # ---------------------------------------------------------------- [13]
    qua755, d755 = [], {}
    for a in arr_tsn:
        d = min(float(cu_ly_nm(TS755[0], TS755[1], w["lat"], w["lon"]))
                for w in S["addwpt"].get(a, []))
        d755[a] = round(d, 3)
        if d <= TOL_FIX_NM:
            qua755.append((a, round(d, 3)))
    kq("13. Khoá liên động LD1 — 0 chuyến đến TSN đi qua TS755", not qua755,
       f"0/24 ARR của VVTS có waypoint trong {TOL_FIX_NM} NM quanh TS755 "
       f"({TS755[0]}/{TS755[1]}) — Bảng 42a cấm mạch MOXEB→TS755→IF khi có tàu cất "
       f"cánh SID Bắc rẽ phải (kịch bản có 19 chuyến 9D)",
       f"{len(qua755)} chuyến dùng TS755; waypoint gần TS755 nhất trong cả 24 chuyến "
       f"= {min(d755.values()):.2f} NM")

    # ---------------------------------------------------------------- [14]
    co_del = {a for a in acids if a in S["dele"]}
    arr_khong_del = sorted(set(arr) - co_del)
    dep_co_del = sorted(set(dep) & co_del)
    # tau DEP khong DEL: phai co lo trinh ROI KHOI vung troi quan tam -> engine
    # tu xoa tai waypoint cuoi, hoac con dang bay khi het kich ban.
    xa = {}
    for a in dep:
        ws = S["addwpt"].get(a, [])
        san = THR["25L"] if a.endswith("T") else THR["23L"]
        xa[a] = round(float(cu_ly_nm(san[0], san[1], ws[-1]["lat"], ws[-1]["lon"])), 1)
    gan = sorted((a, d) for a, d in xa.items() if d < 30.0)
    ok14 = not arr_khong_del and not dep_co_del and not gan
    kq("14. Mọi tàu bay được thu hồi bằng DEL hoặc còn đang bay khi kết thúc", ok14,
       "mọi ARR (tàu hạ cánh — sẽ đọng lại sân) phải có DEL; mọi DEP không DEL phải "
       "có waypoint cuối ≥ 30 NM khỏi CHC cất cánh (mục 4.1)",
       f"{len(co_del)} lệnh DEL; {len(arr_khong_del)} ARR thiếu DEL; "
       f"{len(dep_co_del)} DEP bị DEL; waypoint cuối của 48 DEP cách CHC "
       f"{min(xa.values()):.0f}–{max(xa.values()):.0f} NM, {len(gan)} chuyến < 30 NM"
       + (f"; BẤT THƯỜNG arr_thieu_DEL={arr_khong_del[:3]} gan={gan[:3]}"
          if not ok14 else ""))

    # ======================= BON MUC THEM 29/12/2026 ========================
    # Bo kiem 25 muc cua lan 27/12 DAT 25/25 trong khi kich ban van mang day du
    # ba loi ma ban danh gia doc lap tim ra tren nhanh CHIA48. Bon muc duoi day
    # la ban sao cua muc 29-32 ben do; moi muc ghi ro lo hong no lap.
    cb_fix = V.khong_che_cong_bo_sid()
    tu_chon, lech31 = _tc9, _l9

    # ------------------------------------------------- [26] GOC RE
    goc = []
    for a in acids:
        w = addwpt.get(a) or []
        # Tau DEP duoc CRE tai BEN roi LAN bang MOVE: vi tri CRE KHONG phai diem
        # dau lo trinh bay. Noi no vao waypoint dau se bao goc re gia (da gap:
        # 5 chuyen di cua VVLT bao 131-153 do trong khi khong chang SID nao cua
        # VVLT la cung luon).
        dau = [] if a in dep else [(cre[a]["lat"], cre[a]["lon"])]
        p = dau + [(x["lat"], x["lon"]) for x in w]
        p = [q for k, q in enumerate(p)
             if k == 0 or cu_ly_m(p[k - 1][0], p[k - 1][1], q[0], q[1]) > 1.0]
        for k in range(1, len(p) - 1):
            b1 = phuong_vi_do(p[k - 1][0], p[k - 1][1], p[k][0], p[k][1])
            b2 = phuong_vi_do(p[k][0], p[k][1], p[k + 1][0], p[k + 1][1])
            goc.append((abs((b2 - b1 + 180.0) % 360.0 - 180.0), a, k,
                        round(p[k][0], 5), round(p[k][1], 5)))
    goc.sort(reverse=True)
    vp26 = [x for x in goc if x[0] > V.GOC_RE_TOI_DA_DO]
    kq("26. Không lộ trình nào có góc rẽ quá lớn giữa hai chặng liên tiếp", not vp26,
       f"góc đổi hướng tại MỌI waypoint ≤ {V.GOC_RE_TOI_DA_DO:.0f}° — vượt ngưỡng gần "
       f"như luôn là một CUNG LƯỢN của KMZ bị nén thành một điểm, khiến LNAV cắt góc "
       f"từ R×tan(góc/2) và tàu rẽ ngay sau khi rời đất",
       f"lớn nhất {goc[0][0]:.1f}° ({goc[0][1]} tại waypoint {goc[0][2]}, "
       f"{goc[0][3]:.5f},{goc[0][4]:.5f}); {len(vp26)} waypoint vượt ngưỡng"
       + (f": {[(x[1], round(x[0], 1)) for x in vp26[:6]]}" if vp26 else ""))

    # ------------------------------------------------- [27] PDG 3,3 %
    vp27, ct27 = [], []
    for a in dep_tsn:
        gap_cong_bo = False
        for x in addwpt.get(a) or []:
            if gap_cong_bo:
                break
            if V.gan_khong_che(cb_fix, x["lat"], x["lon"]) is not None:
                gap_cong_bo = True
                continue
            d_nm = float(cu_ly_m(x["lat"], x["lon"],
                                 DER_25L[0], DER_25L[1])) / 1852.0
            alt = float(x["alt"]) if x["alt"] is not None else None
            if alt is None or d_nm < 0.3 or alt <= 35.0:
                continue
            can = V.PDG_GOC_FT + V.PDG_FT_TREN_NM * d_nm
            ct27.append((a, round(d_nm, 2), alt, round(can, 0)))
            if alt < can - 1.0:
                vp27.append((a, round(d_nm, 2), alt, round(can, 0)))
    kq("27. Đoạn leo ban đầu của SID đạt gradient thiết kế 3,3 %", not vp27,
       f"mọi waypoint KHÔNG CÓ khống chế công bố nằm trước khống chế đầu tiên phải có "
       f"cao độ ≥ {V.PDG_GOC_FT:.0f} ft + {V.PDG_FT_TREN_NM:.0f} ft/NM × cự ly từ "
       f"DER 25L (ICAO Doc 8168 Vol II mục 2.2)",
       f"{len(ct27)} waypoint thuộc diện kiểm, {len(vp27)} thiếu gradient"
       + (f": {vp27[:6]}" if vp27 else ""))

    # ------------------------------------------------- [28] CUA KHOP HUONG BAY
    # So voi CUA DO TU .scn (chi9/chi10 anh xa bang TOA DO waypoint), KHONG so voi
    # truong `star`/`sid` cua ho so luat -- neu so voi ho so thi muc nay chi kiem
    # chinh ho so, con bo sinh co bam theo ho so hay khong thi khong ai soat.
    vp28 = []
    for k, v in tu_chon.items():
        do_scn = (chi9.get(k) or chi10.get(k) or [None, None])[1]
        mong = (B31_STAR_CUA.get(v["gan_nhat"])
                or CUA_RA_TSN.get(v["gan_nhat"].split()[0]))
        v["cua_do_tu_scn"] = do_scn
        v["cua_gan_nhat"] = mong
        if do_scn is None or mong is None or do_scn != mong:
            vp28.append((k, do_scn, mong, v["gan_nhat"]))
    kq("28. Mỗi chuyến ra/vào đúng cửa gần hướng bay thật nhất", not vp28,
       "bộ kiểm tự đo phương vị TSN → sân bay đối ứng (airports.dat) và TSN → điểm "
       "vào/ra của từng phương thức (geojson KMZ), tự chọn phương thức có phương vị "
       "gần nhất, rồi so cửa của phương thức ấy với CỬA ĐO TỪ .scn (toạ độ waypoint "
       "so với IAF / fix cuối) — không so với trường star/sid của hồ sơ luật",
       f"{len(tu_chon)} chuyến đối chiếu, {len(vp28)} chuyến lệch; lệch hướng còn lại "
       f"lớn nhất {lech31:.1f}° (hình học của chính bộ cửa — TSN không có cửa nào "
       f"trong cung phần tư BẮC)"
       + (f"; LỆCH (acid, cửa trong .scn, cửa gần nhất, phương thức) {vp28[:6]}"
          if vp28 else ""))

    ghi.update(goc_re_lon_nhat_do=[[x[1], round(x[0], 1), x[2]] for x in goc[:10]],
               pdg_doan_leo=ct27, cua_tu_chon_doc_lap=tu_chon,
               so_wp=so_wp, chia_den=dem9, chia_den_chi_tiet=chi9, chia_di=dem10,
               chia_di_chi_tiet=chi10, cao_do_sid=bang11, lich_tsn_khoang_s=iv_ts,
               delrte=drt, spd_chi_tiet=ct5, vnav_tra_quyen_s=do6,
               spd_khoi_hanh_lan=bo_qua6, loai_tau_bay=loai,
               cu_ly_waypoint_toi_TS755_nm=d755,
               waypoint_cuoi_cach_chc_nm=xa, t_lenh_cuoi_s=round(S["t_cuoi"], 2),
               so_dong_lenh=len(S["than"]))
    return ghi


# ============================================================ KIEM DONG (B)
def ma_tran_vet(A: dict[str, np.ndarray]):
    """Dung ma tran [acid x thoi diem] cho lat/lon/alt/gs/cas — dung chung 18/24/25."""
    ac = sorted(A)
    T = np.array(sorted({float(t) for v in A.values() for t in v[:, 0]}))
    sh = (len(ac), len(T))
    LAT, LON, ALT, GS, CAS = (np.full(sh, np.nan) for _ in range(5))
    lech = 0.0
    for k, a in enumerate(ac):
        v = A[a]
        j = np.searchsorted(T, v[:, 0])
        j = np.clip(j, 0, len(T) - 1)
        lech = max(lech, float(np.max(np.abs(T[j] - v[:, 0]))))
        LAT[k, j], LON[k, j] = v[:, 1], v[:, 2]
        ALT[k, j], GS[k, j], CAS[k, j] = v[:, 3], v[:, 4], v[:, 5]
    return ac, T, LAT, LON, ALT, GS, CAS, lech


def moc_cham_banh(v: np.ndarray, thr, brg_do, t_tu: float):
    """(t_cham_banh, s_cham_banh_nm, s_mau_truoc_nm, alt_mau_truoc_ft).

    "Lan ha canh" = moc CHAM BANH: mau dau tien sau fix hoi tu co cao do <= 1 ft
    (nguong GND cua engine, bluesky/traffic/performance/legacy/performance.py::
    phases()). Thoi diem noi suy tuyen tinh giua mau bay cuoi va mau mat dat dau.

    VI SAO KHONG DUNG "VUOT NGUONG KHI CON DANG BAY" (sua tieu chi 27/12): o
    nhanh TSN, lenh `DELRTE` + chuoi `MOVE` ban giao duoc phat KHI TAU CON O
    58-68 ft va CON TRUOC nguong 25R 37-107 m, nen KHONG co mau nao vua > 10 ft
    vua o sau nguong -> phep so "doi dau s khi alt > 10 ft" khong bao gio bat
    duoc moc nao o ca 24 chuyen TSN. Do tu vet: mau bay cuoi cung o
    s = -0,058..-0,020 NM / 55-68 ft, mau ke tiep da o s = +0,237..+0,273 NM /
    0 ft. Nhanh VVLT thi ban giao muon hon (mau truoc cham banh 2-33 ft, da o
    sau nguong s = +0,271..+0,352 NM) nen phep so cu chi bat duoc 24/48.
    `s` van duoc tra ve de CHUNG MINH tau cham banh TREN mat duong, sau nguong.
    """
    m = (v[:, 0] >= t_tu) & (v[:, 3] <= 1.0)
    if not m.any():
        return None, None, None, None
    i = int(np.where(m)[0][0])
    s_i = float(doc_truc_nm(v[i, 1], v[i, 2], thr, brg_do))
    if i == 0:
        return float(v[i, 0]), s_i, None, None
    a0, a1 = float(v[i - 1, 3]), float(v[i, 3])
    t0, t1 = float(v[i - 1, 0]), float(v[i, 0])
    t_td = t0 + (t1 - t0) * (a0 - 1.0) / max(a0 - a1, 1e-9) if a0 > 1.0 else t0
    s_p = float(doc_truc_nm(v[i - 1, 1], v[i - 1, 2], thr, brg_do))
    return float(min(max(t_td, t0), t1)), s_i, s_p, a0


def vi_tri_tai(v: np.ndarray, t: float):
    """Noi suy (lat, lon, alt) tai thoi diem t; None neu t ngoai vet."""
    if t < v[0, 0] or t > v[-1, 0]:
        return None
    return (float(np.interp(t, v[:, 0], v[:, 1])),
            float(np.interp(t, v[:, 0], v[:, 2])),
            float(np.interp(t, v[:, 0], v[:, 3])))


def kiem_dong(S: dict, ST: dict, A: dict, G: dict) -> dict:   # noqa: C901, PLR0912, PLR0915
    """Muc 15-25: do tu VET MO PHONG that."""
    arr_tsn, arr_lt = G["arr"]["tsn"], G["arr"]["lt"]
    dep_tsn, dep_lt = G["dep"]["tsn"], G["dep"]["lt"]
    acids = G["acid"]["tsn"] + G["acid"]["lt"]
    do: dict = {}

    # ---------------------------------------------------------------- [15]
    thieu = sorted(set(acids) - set(A))
    thua = sorted(set(A) - set(acids))
    kq("15. Đủ 96 tàu bay được tạo trong mô phỏng", not thieu and not thua,
       "mọi ACID của .scn đều xuất hiện trong vết, không có ACID lạ",
       f"{len(A)}/96 ACID có vết; {len(thieu)} thiếu, {len(thua)} lạ; "
       f"mô phỏng dừng tại t={ST['simt_cuoi']:.1f} s, performance_model="
       f"{ST['perf']!r}" + (f"; NGOẠI LỆ engine {ST['loi']}" if ST.get("loi") else
                            "; không ngoại lệ")
       + (f"; thiếu {thieu[:5]}" if thieu else ""))

    # ---------------------------------------------------------------- [16]
    # Bay (4): moc qua fix = thoi diem CU LY TOI FIX CUC TIEU, noi suy parabol
    # tren BINH PHUONG cu ly (fly-by cat goc -> khong bay xuyen tam fix).
    t_fix, d_fix, alt_fix, gc16 = {}, {}, {}, {}
    for nhom, fix, g in (("TS754", TS754, arr_tsn), ("LT754", LT754, arr_lt)):
        for a in g:
            v = A[a]
            vb = v[v[:, 3] > NGUONG_BAY_FT]
            ts, d, al = cpa_toi_diem(vb if len(vb) > 2 else v, fix)
            t_fix[a], d_fix[a], alt_fix[a] = ts, d, al
        thu_tu = sorted((x for x in g if t_fix[x] is not None),
                        key=lambda x: t_fix[x])
        if len(thu_tu) < 2:
            gc16[nhom] = dict(so_khoang=0, min=0.0, max=0.0, tb=0.0, lech_max=1e9,
                              t_dau=0.0, t_cuoi=0.0, cu_ly_tam_fix_m=[0.0],
                              thu_tu=thu_tu, khoang_s=[],
                              loi="khong do duoc moc qua fix")
            continue
        iv = [round(t_fix[thu_tu[i]] - t_fix[thu_tu[i - 1]], 2)
              for i in range(1, len(thu_tu))]
        gc16[nhom] = dict(
            so_khoang=len(iv), min=min(iv), max=max(iv),
            tb=round(sum(iv) / len(iv), 2),
            lech_max=round(max(abs(x - GIAN_CACH_S) for x in iv), 2),
            t_dau=round(t_fix[thu_tu[0]], 2), t_cuoi=round(t_fix[thu_tu[-1]], 2),
            cu_ly_tam_fix_m=[round(d_fix[a] * 1852.0, 1) for a in thu_tu],
            thu_tu=thu_tu, khoang_s=iv)
    vp16 = [(k, v["min"], v["max"]) for k, v in gc16.items()
            if v["lech_max"] > DUNG_SAI_GIAN_CACH_S or v["so_khoang"] != 23]
    kq("16. Giãn cách THỰC tại TS754 / LT754", not vp16,
       f"23 khoảng mỗi sân, mỗi khoảng {GIAN_CACH_S:.0f} ± "
       f"{DUNG_SAI_GIAN_CACH_S:.1f} s (đo từ vết, nội suy parabol trên bình phương "
       f"cự ly tới tâm fix)",
       "; ".join(
           f"{k}: {v['so_khoang']} khoảng {v['min']:.2f}–{v['max']:.2f} s "
           f"(tb {v['tb']:.2f}, lệch lớn nhất {v['lech_max']:.2f} s), "
           f"t {v['t_dau']:.1f}→{v['t_cuoi']:.1f} s, cự ly tới tâm fix "
           f"{min(v['cu_ly_tam_fix_m']):.0f}–{max(v['cu_ly_tam_fix_m']):.0f} m"
           for k, v in gc16.items())
       + (f"; VI PHẠM {vp16}" if vp16 else ""))

    # ---------------------------------------------------------------- [17]
    ng17, vp17 = {}, []
    for nhom, rw, g in (("VVTS 25R", "25R", arr_tsn), ("VVLT 23R", "23R", arr_lt)):
        tt, sd = {}, {}
        for a in g:
            t, s_i, s_p, a_p = moc_cham_banh(A[a], THR[rw], BRG[rw], t_fix[a] or 0.0)
            if t is None:
                vp17.append((a, "khong bat duoc moc cham banh sau fix hoi tu"))
            else:
                tt[a] = t
                sd[a] = [round(s_i, 3), (None if s_p is None else round(s_p, 3)),
                         (None if a_p is None else round(a_p, 1))]
        thu_tu = sorted(tt, key=lambda x: tt[x])
        cap: list[list] = []
        if len(thu_tu) < 2:
            ng17[nhom] = dict(so_cap=0, dt_min=0.0, dt_max=0.0, d_min=0.0, d_max=0.0,
                              gan_nhat=["-", "-", 0.0, 0.0], cap=[],
                              t_cham_banh={a: round(t, 2) for a, t in tt.items()},
                              doc_truc_cham_banh_nm=sd)
            continue
        for i in range(1, len(thu_tu)):
            l_, f_ = thu_tu[i - 1], thu_tu[i]
            dt_ = tt[f_] - tt[l_]
            pl = vi_tri_tai(A[l_], tt[l_])
            pf = vi_tri_tai(A[f_], tt[l_])
            # muc 4.4: tau sau phai CON DANG BAY luc do thi cu ly moi la cu ly
            # "hai lan ha canh lien tiep"; neu no da cham banh thi cap do vo nghia.
            bay_sau = bool(pf and pf[2] > NGUONG_BAY_FT)
            d_ = (float(cu_ly_nm(pl[0], pl[1], pf[0], pf[1]))
                  if pl and pf else float("nan"))
            cap.append([l_, f_, round(dt_, 2), round(d_, 2),
                        (round(pf[2], 0) if pf else None), bay_sau])
        hl = [c for c in cap if c[5]]
        ng17[nhom] = dict(
            so_cap=len(cap), so_cap_tau_sau_dang_bay=len(hl),
            dt_min=min(c[2] for c in cap), dt_max=max(c[2] for c in cap),
            dt_tb=round(sum(c[2] for c in cap) / len(cap), 2),
            d_min=min(c[3] for c in hl) if hl else None,
            d_max=max(c[3] for c in hl) if hl else None,
            gan_nhat=min(hl, key=lambda c: c[3]) if hl else None, cap=cap,
            t_cham_banh={a: round(t, 2) for a, t in tt.items()},
            doc_truc_cham_banh_nm=sd)
    ok17 = not vp17 and all(v["so_cap"] == 23 and v["so_cap_tau_sau_dang_bay"] == 23
                            for v in ng17.values())
    kq("17. Giãn cách tại ngưỡng từng sân (thời gian + cự ly giữa hai lần hạ cánh)",
       ok17,
       "24 mốc chạm bánh mỗi sân → 23 cặp liên tiếp; cự ly đo tại đúng lúc tàu "
       f"trước chạm bánh và CHỈ KHI tàu sau CÒN ĐANG BAY (> {NGUONG_BAY_FT:.0f} ft, "
       "mục 4.4)",
       "; ".join(
           f"{k}: {v['so_cap']} cặp (tàu sau còn bay {v['so_cap_tau_sau_dang_bay']}), "
           f"thời gian {v['dt_min']:.1f}–{v['dt_max']:.1f} s (tb {v['dt_tb']:.1f}), "
           f"cự ly {v['d_min']:.2f}–{v['d_max']:.2f} NM (gần nhất "
           f"{v['gan_nhat'][0]}/{v['gan_nhat'][1]} {v['gan_nhat'][3]:.2f} NM), "
           f"chạm bánh ở dọc trục "
           f"{min(x[0] for x in v['doc_truc_cham_banh_nm'].values()):+.3f}.."
           f"{max(x[0] for x in v['doc_truc_cham_banh_nm'].values()):+.3f} NM sau ngưỡng"
           for k, v in ng17.items())
       + (f"; VI PHẠM {vp17[:4]}" if vp17 else ""))

    # --------------------------------------------------- ma tran vet dung chung
    ac, T, LAT, LON, ALT, GS, CAS, lech_t = ma_tran_vet(A)
    la_tsn = np.array([a.endswith("T") for a in ac])

    # ---------------------------------------------------------------- [18]
    # Bay (1): CHI xet tau dang bay (> 10 ft). Tau da cham banh / dang lan khong
    # phai tau dang tiep can — dem ca vao se bao hang chuc cap oan.
    vi_pham18, gan_nhat18, n_cap18, n_mau18 = [], None, 0, 0
    gan_dung18 = None          # cap gan nhat TRONG SO cac cap chenh cao < ZONEDH
    for jt in range(len(T)):
        alt = ALT[:, jt]
        fly = np.isfinite(alt) & (alt > NGUONG_BAY_FT)
        ia = np.where(fly & la_tsn)[0]
        ib = np.where(fly & ~la_tsn)[0]
        if not len(ia) or not len(ib):
            continue
        n_mau18 += 1
        d = np.asarray(cu_ly_nm(LAT[ia, jt][:, None], LON[ia, jt][:, None],
                                LAT[ib, jt][None, :], LON[ib, jt][None, :]))
        dz = np.abs(alt[ia][:, None] - alt[ib][None, :])
        n_cap18 += d.size
        i, j = np.unravel_index(int(np.argmin(d)), d.shape)
        if gan_nhat18 is None or d[i, j] < gan_nhat18[0]:
            gan_nhat18 = (float(d[i, j]), ac[ia[i]], ac[ib[j]], float(T[jt]),
                          float(dz[i, j]), float(alt[ia[i]]), float(alt[ib[j]]),
                          [round(float(LAT[ia[i], jt]), 5),
                           round(float(LON[ia[i], jt]), 5)],
                          [round(float(LAT[ib[j], jt]), 5),
                           round(float(LON[ib[j], jt]), 5)])
        # cap gan nhat trong so CAC CAP CHUA DUOC PHAN CACH DUNG — day moi la cap
        # co y nghia khai thac: 0,83 NM giua hai tau cach nhau 12.741 ft la vo hai.
        dmask = np.where(dz < ZONEDH_FT, d, np.inf)
        if np.isfinite(dmask).any():
            i, j = np.unravel_index(int(np.argmin(dmask)), dmask.shape)
            if gan_dung18 is None or dmask[i, j] < gan_dung18[0]:
                gan_dung18 = (float(d[i, j]), ac[ia[i]], ac[ib[j]], float(T[jt]),
                              float(dz[i, j]), float(alt[ia[i]]), float(alt[ib[j]]),
                              [round(float(LAT[ia[i], jt]), 5),
                               round(float(LON[ia[i], jt]), 5)],
                              [round(float(LAT[ib[j], jt]), 5),
                               round(float(LON[ib[j], jt]), 5)])
        bad = (d < ZONER_NM) & (dz < ZONEDH_FT)
        for i2, j2 in zip(*np.where(bad)):
            vi_pham18.append([round(float(T[jt]), 2), ac[ia[i2]], ac[ib[j2]],
                              round(float(d[i2, j2]), 3), round(float(dz[i2, j2]), 1),
                              round(float(alt[ia[i2]]), 0), round(float(alt[ib[j2]]), 0)])
    g18, gd18 = gan_nhat18, gan_dung18
    # gop vi pham theo CAP de bao cao gon: (cap) -> (so mau, t dau, t cuoi, d min)
    gop18: dict[str, list] = {}
    for t_, x_, y_, d_, dz_, az_, bz_ in vi_pham18:
        k = f"{x_}|{y_}"
        if k in gop18:
            g_ = gop18[k]
            g_[0] += 1
            g_[2] = t_
            if d_ < g_[3]:
                g_[3], g_[4] = d_, t_
            g_[5] = min(g_[5], dz_)
        else:
            gop18[k] = [1, t_, t_, d_, t_, dz_]
    kq("18. Phân cách giữa tàu bay HAI SÂN BAY (VVTS × VVLT)", not vi_pham18,
       f"0 cặp (tàu VVTS, tàu VVLT) vi phạm ĐỒNG THỜI {ZONER_NM:.0f} NM ngang VÀ "
       f"{ZONEDH_FT:.0f} ft đứng (ZONER/ZONEDH của chính .scn); chỉ xét tàu đang "
       f"bay > {NGUONG_BAY_FT:.0f} ft (mục 4.4)",
       f"{n_cap18} lượt cặp-mẫu trên {n_mau18} mẫu thời gian có cả hai sân cùng bay; "
       f"{len(vi_pham18)} lượt vi phạm thuộc {len(gop18)} cặp tàu bay. "
       f"Cặp GẦN NHẤT (mọi chênh cao): {g18[1]} × {g18[2]} tại t={g18[3]:.1f} s — "
       f"ngang {g18[0]:.2f} NM, chênh cao {g18[4]:.0f} ft (cao độ {g18[5]:.0f} / "
       f"{g18[6]:.0f} ft), vị trí {g18[7]} / {g18[8]}. "
       + (f"Cặp GẦN NHẤT KHI CHƯA ĐỦ PHÂN CÁCH ĐỨNG (< {ZONEDH_FT:.0f} ft): "
          f"{gd18[1]} × {gd18[2]} tại t={gd18[3]:.1f} s — ngang {gd18[0]:.2f} NM, "
          f"chênh cao {gd18[4]:.0f} ft (cao độ {gd18[5]:.0f} / {gd18[6]:.0f} ft), "
          f"vị trí {gd18[7]} / {gd18[8]}" if gd18 else "Không cặp nào chênh cao "
          f"< {ZONEDH_FT:.0f} ft")
       + (f". VI PHẠM theo cặp (số mẫu, t đầu, t cuối, ngang nhỏ nhất, t khi đó, "
          f"chênh cao nhỏ nhất): {gop18}" if gop18 else ""))

    # ---------------------------------------------------------------- [19]
    def phan_loai(k: str) -> str:
        x, y = k.split("|")
        return "cung_san" if x.endswith("T") == y.endswith("T") else "khac_san"

    conf = ST.get("conf") or {}
    cung = {k: v for k, v in conf.items() if phan_loai(k) == "cung_san"}
    khac = {k: v for k, v in conf.items() if phan_loai(k) == "khac_san"}
    los_all = sorted(set(ST.get("los_all") or []))
    los_cung = [k for k in los_all if phan_loai(k) == "cung_san"]
    los_khac = [k for k in los_all if phan_loai(k) == "khac_san"]
    n_dinh = max((n for _t, n in (ST.get("conf_n") or [(0, 0)])), default=0)
    kq("19. Cặp xung đột do chính engine phát hiện (tách cùng sân / khác sân)",
       True,
       "SỐ LIỆU — đếm confpairs_unique tích luỹ của bs.traf.cd (CDMETHOD "
       f"STATEBASED, ZONER {ZONER_NM:.0f} NM / ZONEDH {ZONEDH_FT:.0f} ft / "
       "DTLOOK 300 s, RESO OFF); LOS = vi phạm phân cách thực sự",
       f"xung đột (dự báo trong 300 s): {len(conf)} cặp — {len(cung)} CÙNG SÂN, "
       f"{len(khac)} KHÁC SÂN; đỉnh {n_dinh} cặp đồng thời. "
       f"LOS (vi phạm thực): {len(los_all)} cặp — {len(los_cung)} cùng sân, "
       f"{len(los_khac)} khác sân"
       + (f". 5 cặp KHÁC SÂN dai nhất: "
          f"{sorted(khac.items(), key=lambda x: -x[1][1])[:5]}" if khac else "")
       + (f". LOS khác sân: {los_khac[:6]}" if los_khac else ""))

    # ---------------------------------------------------------------- [20]
    vp20, ca20 = [], {}
    for a in arr_tsn + arr_lt:
        al = alt_fix.get(a)
        if al is None:
            vp20.append((a, "khong do duoc cao do tai fix"))
            continue
        ca20[a] = round(al, 1)
        if abs(al - CAO_DO_FIX_FT) > DUNG_SAI_CAO_DO_FT:
            vp20.append((a, round(al, 1)))
    kq("20. Cao độ khi qua TS754 / LT754 = 3000 ft", not vp20,
       f"{CAO_DO_FIX_FT:.0f} ± {DUNG_SAI_CAO_DO_FT:.0f} ft cho cả 48 chuyến đến "
       f"(nội suy tại thời điểm cự ly tới tâm fix cực tiểu)",
       f"{len(ca20)}/48 đo được; khoảng {min(ca20.values()):.0f}–"
       f"{max(ca20.values()):.0f} ft, lệch lớn nhất "
       f"{max(abs(v - CAO_DO_FIX_FT) for v in ca20.values()):.0f} ft; "
       f"{len(vp20)} chuyến ngoài dung sai" + (f": {vp20[:6]}" if vp20 else ""))

    # ---------------------------------------------------------------- [21]
    # Bay (3): CHI xet mau SAU thoi diem qua fix hoi tu.
    vp21, bang21 = [], {}
    for nhom, rw, g in (("VVTS 25R", "25R", arr_tsn), ("VVLT 23R", "23R", arr_lt)):
        for a in g:
            v = A[a]
            w = v[(v[:, 0] >= (t_fix[a] or 0.0)) & (v[:, 3] > 50.0)]
            bang21[a] = []
            if not len(w):
                vp21.append((a, "không có mẫu sau fix hội tụ"))
                continue
            d = np.asarray(cu_ly_nm(THR[rw][0], THR[rw][1], w[:, 1], w[:, 2]))
            for cu, lo, hi in CONG:
                i = int(np.argmin(np.abs(d - cu)))
                ias = float(w[i, 5])
                bang21[a].append([cu, round(float(d[i]), 2), round(ias, 1)])
                if abs(float(d[i]) - cu) > 0.5:
                    vp21.append((a, f"khong co mau gan cong {cu:.0f} NM "
                                    f"(gan nhat {d[i]:.2f} NM)"))
                elif not (lo <= ias <= hi):
                    vp21.append((a, f"cong {cu:.0f} NM: {ias:.0f} kt ngoai dai "
                                    f"{lo:.0f}-{hi:.0f}"))
    g10 = [bang21[a][0][2] for a in arr_tsn + arr_lt if len(bang21[a]) == 2]
    g5 = [bang21[a][1][2] for a in arr_tsn + arr_lt if len(bang21[a]) == 2]
    kq("21. Tốc độ tại cổng 10 NM / 5 NM trước ngưỡng (quy định 3.10.2)", not vp21,
       "cổng 10 NM 160–180 kt CAS, cổng 5 NM 150–160 kt CAS cho cả hai sân; chỉ đo "
       "TRÊN ĐOẠN TIẾP CẬN CHÓT (sau fix hội tụ) — mục 4.4",
       f"48/48 chuyến: cổng 10 NM {min(g10):.0f}–{max(g10):.0f} kt CAS, cổng 5 NM "
       f"{min(g5):.0f}–{max(g5):.0f} kt CAS; {len(vp21)} vi phạm"
       + (f": {vp21[:6]}" if vp21 else ""))

    # ---------------------------------------------------------------- [22]
    cham, dung, vp22 = {}, {}, []
    for a in arr_tsn + arr_lt:
        v = A[a]
        tf = t_fix[a] or 0.0
        m = (v[:, 0] >= tf) & (v[:, 3] <= 1.0)
        cham[a] = round(float(v[m, 0][0]), 2) if m.any() else None
        m2 = m & (v[:, 4] < 5.0)
        dung[a] = round(float(v[m2, 0][0]), 2) if m2.any() else None
        if dung[a] is None:
            vp22.append((a, f"alt<=1ft {'co' if cham[a] else 'khong'}, "
                            f"gs<5kt khong"))
    n_cham = sum(1 for a in cham if cham[a] is not None)
    n_dung = sum(1 for a in dung if dung[a] is not None)
    kq("22. Mọi chuyến đến thật sự CHẠM BÁNH và dừng hẳn", not vp22,
       "mỗi chuyến đến phải có mẫu cao độ ≤ 1 ft VÀ GS < 5 kt sau khi qua fix hội tụ",
       f"{n_cham}/48 chuyến có mẫu ≤ 1 ft; {n_dung}/48 chuyến có mẫu ≤ 1 ft và "
       f"GS < 5 kt" + (f"; THIẾU {vp22[:6]}" if vp22 else ""))

    # ---------------------------------------------------------------- [23]
    nt = ST["ntraf"]
    tn = np.array([x[0] for x in nt], dtype=float)
    nn = np.array([x[1] for x in nt], dtype=int)
    chuoi300 = [[int(t), int(nn[int(np.argmin(np.abs(tn - t)))])]
                for t in range(0, int(T_END) + 1, 300)]
    dd = np.diff(nn)
    so_giam = int((dd < 0).sum())
    dinh = 0
    for i in range(1, len(nn) - 1):
        if nn[i] > nn[i - 1] and nn[i] >= nn[i + 1] and nn[i] > nn[i + 1]:
            dinh += 1
    kq("23. ntraf KHÔNG tăng đơn điệu (bẫy tàu đọng, mục 4.1)", so_giam > 0,
       "chuỗi ntraf phải có ít nhất một bước GIẢM — tăng đơn điệu nghĩa là tàu hết "
       "nhiệm vụ không được thu hồi",
       f"{so_giam} bước giảm / {len(dd)} bước; {dinh} đỉnh cục bộ; ntraf lớn nhất "
       f"{nn.max()} (t={tn[int(np.argmax(nn))]:.0f} s), cuối cùng {nn[-1]}; "
       f"chuỗi theo 300 s {[x[1] for x in chuoi300]}")

    # ---------------------------------------------------------------- [24]
    tap_dep = set(dep_tsn + dep_lt)
    la_dep = np.array([a in tap_dep for a in ac])
    ld4 = {}
    vp24 = []
    for ten, p in (("XOBAV", XOBAV), ("SARIP", SARIP)):
        # CUA SO THOI GIAN tung chuyen trong vung — bat buoc phai bao, de phep do
        # "0 cap vi pham" khong bao gio DAT mot cach RONG TUECH: doc gia thay
        # duoc co bao nhieu chuyen that su di qua cua ra va vao luc nao.
        cua_so = []
        for a in sorted(tap_dep):
            v = A[a]
            dd = np.asarray(cu_ly_nm(p[0], p[1], v[:, 1], v[:, 2]))
            msk = (dd <= R_CUA_RA_NM) & (v[:, 3] > NGUONG_BAY_FT)
            if not msk.any():
                continue
            w = v[msk]
            cua_so.append(["VVTS" if a.endswith("T") else "VVLT", a,
                           round(float(w[0, 0]), 1), round(float(w[-1, 0]), 1),
                           round(float(w[:, 3].min()), 0),
                           round(float(w[:, 3].max()), 0),
                           round(float(dd[msk].min()), 2)])
        gan, chat, n_m = None, [], 0
        for jt in range(len(T)):
            alt = ALT[:, jt]
            fly = np.isfinite(alt) & (alt > NGUONG_BAY_FT) & la_dep
            if not fly.any():
                continue
            dz0 = np.asarray(cu_ly_nm(p[0], p[1], LAT[:, jt], LON[:, jt]))
            trong = fly & (dz0 <= R_CUA_RA_NM)
            ia = np.where(trong & la_tsn)[0]
            ib = np.where(trong & ~la_tsn)[0]
            if not len(ia) or not len(ib):
                continue
            n_m += 1
            d = np.asarray(cu_ly_nm(LAT[ia, jt][:, None], LON[ia, jt][:, None],
                                    LAT[ib, jt][None, :], LON[ib, jt][None, :]))
            dv = np.abs(alt[ia][:, None] - alt[ib][None, :])
            i, j = np.unravel_index(int(np.argmin(d)), d.shape)
            if gan is None or d[i, j] < gan[0]:
                gan = (float(d[i, j]), ac[ia[i]], ac[ib[j]], float(T[jt]),
                       float(dv[i, j]), float(alt[ia[i]]), float(alt[ib[j]]))
            m2 = d < ZONER_NM
            for i2, j2 in zip(*np.where(m2)):
                chat.append([round(float(T[jt]), 2), ac[ia[i2]], ac[ib[j2]],
                             round(float(d[i2, j2]), 3), round(float(dv[i2, j2]), 1)])
        ld4[ten] = dict(
            so_mau=n_m,
            cua_so_tung_chuyen=cua_so,
            so_chuyen_tsn=sum(1 for x in cua_so if x[0] == "VVTS"),
            so_chuyen_lt=sum(1 for x in cua_so if x[0] == "VVLT"),
            gan_nhat=(None if gan is None else
                      dict(ngang_nm=round(gan[0], 3), tsn=gan[1], lt=gan[2],
                           t_s=round(gan[3], 2), chenh_cao_ft=round(gan[4], 1),
                           alt_tsn_ft=round(gan[5], 0), alt_lt_ft=round(gan[6], 0))),
            so_cap_ngang_duoi_3nm=len(chat),
            chenh_cao_min_khi_ngang_duoi_3nm=(round(min(c[4] for c in chat), 1)
                                              if chat else None),
            chi_tiet=chat[:10])
        for c in chat:
            if c[4] < CHENH_CAO_LD4_FT:
                vp24.append([ten] + c)
    kq("24. LD4 — cửa ra dùng chung XOBAV và SARIP (TSN × LT)", not vp24,
       f"trong bán kính {R_CUA_RA_NM:.0f} NM quanh XOBAV/SARIP, mọi cặp (DEP TSN, "
       f"DEP LT) đang bay phải cách ngang ≥ {ZONER_NM:.0f} NM HOẶC chênh cao ≥ "
       f"{CHENH_CAO_LD4_FT:.0f} ft (Bảng 43)",
       "; ".join(
           f"{k}: {v['so_chuyen_tsn']} chuyến TSN + {v['so_chuyen_lt']} chuyến LT "
           f"thật sự đi qua vùng (cửa sổ "
           + " | ".join(f"{x[1]} {x[0][2:]} {x[2]:.0f}–{x[3]:.0f}s @{x[4]:.0f}–"
                        f"{x[5]:.0f}ft" for x in v["cua_so_tung_chuyen"])
           + f"), {v['so_mau']} mẫu có cả hai sân cùng trong vùng; "
           + ("hai luồng KHÔNG trùng thời gian nên không có cặp nào"
              if v["gan_nhat"] is None else
              f"gần nhất {v['gan_nhat']['tsn']}×{v['gan_nhat']['lt']} "
              f"{v['gan_nhat']['ngang_nm']:.2f} NM ngang / "
              f"{v['gan_nhat']['chenh_cao_ft']:.0f} ft đứng tại "
              f"t={v['gan_nhat']['t_s']:.0f} s "
              f"(alt {v['gan_nhat']['alt_tsn_ft']:.0f} / "
              f"{v['gan_nhat']['alt_lt_ft']:.0f} ft)")
           + f"; {v['so_cap_ngang_duoi_3nm']} lượt cặp ngang < 3 NM"
           + (f", chênh cao nhỏ nhất khi đó "
              f"{v['chenh_cao_min_khi_ngang_duoi_3nm']:.0f} ft"
              if v["chenh_cao_min_khi_ngang_duoi_3nm"] is not None else "")
           for k, v in ld4.items())
       + (f"; VI PHẠM {vp24[:4]}" if vp24 else ""))

    # ---------------------------------------------------------------- [25]
    # Bay (2): do DICH CHUYEN giua hai mau, khong dung toc do tuc thoi cua engine.
    nhay = []
    for a, v in A.items():
        if len(v) < 2:
            continue
        dt = v[1:, 0] - v[:-1, 0]
        d = np.asarray(cu_ly_nm(v[:-1, 1], v[:-1, 2], v[1:, 1], v[1:, 2]))
        ok = (dt > 0) & (dt <= DT_MAU * 1.5)
        d = np.where(ok, d, 0.0)
        i = int(np.argmax(d))
        nhay.append((float(d[i]), a, float(v[i + 1, 0]), float(v[i + 1, 3])))
    nhay.sort(reverse=True)
    vp25 = [x for x in nhay if x[0] > NHAY_TOI_DA_NM]
    kq("25. Không trôi dạt bất thường giữa hai mẫu liên tiếp", not vp25,
       f"dịch chuyển giữa hai mẫu ≤ {NHAY_TOI_DA_NM:.0f} NM với mọi tàu (đo từ DỊCH "
       f"CHUYỂN, KHÔNG dùng tốc độ tức thời của engine — mục 4.4)",
       f"lớn nhất {nhay[0][0]:.3f} NM ({nhay[0][1]} t={nhay[0][2]:.1f} s, "
       f"alt {nhay[0][3]:.0f} ft) ≈ {nhay[0][0] * 3600 / DT_MAU:.0f} kt tương đương; "
       f"{len(vp25)} tàu vượt ngưỡng"
       + (f": {[(x[1], round(x[0], 2)) for x in vp25[:5]]}" if vp25 else ""))

    # ------------------------------------------------- [29] NOI BAY -> LAN
    # Muc 25 o tren CHI soat trôi dạt giữa hai mẫu liên tiếp CUA CHINH VET, ma
    # buoc nhay do MOVE gay ra thi KHONG nam trong vet -- engine ghi vi tri SAU
    # khi da nhay. Vi the phai do rieng: cu ly giua vi tri tau luc DELRTE va dich
    # cua MOVE dau tien.
    nhay29 = []
    for a in arr_tsn + arr_lt:
        ds = S["delrte"].get(a) or []
        if not ds or a not in A:
            continue
        t_dr = min(ds)
        mv = [m for m in S["move"].get(a, []) if m["t"] >= t_dr]
        if not mv:
            continue
        p = vi_tri_tai(A[a], t_dr)
        if p is None:
            continue
        m0 = min(mv, key=lambda m: m["t"])
        nhay29.append((float(cu_ly_m(p[0], p[1], m0["lat"], m0["lon"])), a,
                       round(t_dr, 2), round(p[2], 1)))
    nhay29.sort(reverse=True)
    vp29 = [x for x in nhay29 if x[0] > V.NHAY_BAY_LAN_M]
    kq("29. Không nhảy vị trí khi chuyển từ bay sang lăn", not vp29,
       f"khoảng cách giữa vị trí tàu bay lúc DELRTE và đích của lệnh MOVE đầu tiên "
       f"≤ {V.NHAY_BAY_LAN_M:.0f} m với mọi chuyến đến (mốc đo phải là điểm CHẠM BÁNH "
       f"TS25RTD — chính là gốc của chuỗi MOVE — chứ không phải NGƯỠNG)",
       (f"lớn nhất {nhay29[0][0]:.1f} m ({nhay29[0][1]} t={nhay29[0][2]:.1f} s, "
        f"alt {nhay29[0][3]:.0f} ft); {len(vp29)}/{len(nhay29)} chuyến vượt ngưỡng"
        if nhay29 else "không đo được chuyến nào")
       + (f": {[(x[1], round(x[0])) for x in vp29[:6]]}" if vp29 else ""))

    do.update(
        nhay_bay_sang_lan_m=[[x[1], round(x[0], 1), x[2], x[3]] for x in nhay29],
        t_qua_fix_s={a: (round(t_fix[a], 2) if t_fix[a] is not None else None)
                     for a in t_fix},
        cu_ly_tam_fix_m={a: (round(d_fix[a] * 1852.0, 1)
                             if d_fix[a] is not None else None) for a in d_fix},
        cao_do_tai_fix_ft=ca20,
        gian_cach_thuc_tai_fix=gc16,
        gian_cach_nguong=ng17,
        phan_cach_hai_san=dict(
            tieu_chuan=f"{ZONER_NM:.0f} NM ngang VA {ZONEDH_FT:.0f} ft dung",
            so_luot_cap_mau=n_cap18, so_mau_thoi_gian=n_mau18,
            so_luot_vi_pham=len(vi_pham18), vi_pham_10=vi_pham18[:10],
            vi_pham_theo_cap={k: dict(so_mau=v[0], t_dau_s=v[1], t_cuoi_s=v[2],
                                      ngang_nho_nhat_nm=v[3], t_khi_do_s=v[4],
                                      chenh_cao_nho_nhat_ft=v[5])
                              for k, v in gop18.items()},
            cap_gan_nhat=dict(ngang_nm=round(g18[0], 3), tsn=g18[1], lt=g18[2],
                              t_s=round(g18[3], 2), chenh_cao_ft=round(g18[4], 1),
                              alt_tsn_ft=round(g18[5], 1), alt_lt_ft=round(g18[6], 1),
                              vi_tri_tsn=g18[7], vi_tri_lt=g18[8]),
            cap_gan_nhat_khi_chua_du_phan_cach_dung=(
                None if gd18 is None else
                dict(ngang_nm=round(gd18[0], 3), tsn=gd18[1], lt=gd18[2],
                     t_s=round(gd18[3], 2), chenh_cao_ft=round(gd18[4], 1),
                     alt_tsn_ft=round(gd18[5], 1), alt_lt_ft=round(gd18[6], 1),
                     vi_tri_tsn=gd18[7], vi_tri_lt=gd18[8]))),
        xung_dot_engine=dict(
            tong=len(conf), cung_san=len(cung), khac_san=len(khac),
            dinh_dong_thoi=n_dinh,
            khac_san_chi_tiet=sorted(khac.items(), key=lambda x: -x[1][1])[:20],
            los_tong=len(los_all), los_cung_san=len(los_cung),
            los_khac_san=los_khac[:30]),
        cong_310_2=bang21,
        cham_banh={"alt_le_1ft": cham, "dung_han": dung,
                   "so_cham": n_cham, "so_dung": n_dung},
        ntraf=dict(chuoi_300s=chuoi300, so_buoc_giam=so_giam, so_dinh=dinh,
                   lon_nhat=int(nn.max()), cuoi=int(nn[-1])),
        ld4_cua_ra_dung_chung=ld4,
        troi_dat_nm=[[x[1], round(x[0], 3), round(x[2], 1), round(x[3], 0)]
                     for x in nhay[:10]],
        lech_luoi_thoi_gian_s=round(lech_t, 4),
        simt_cuoi_s=ST["simt_cuoi"], ngoai_le_engine=ST.get("loi"),
        performance_model=ST["perf"])
    return do


# ============================================================ MAIN
def doc_settings() -> dict:
    """Doc settings.cfg tho — khong import engine."""
    out = {}
    if os.path.exists(SETTINGS):
        for ln in open(SETTINGS, encoding="utf-8", errors="replace"):
            if "=" in ln and not ln.strip().startswith("#"):
                k, v = ln.split("=", 1)
                out[k.strip()] = v.strip().strip("'\"")
    return out


def main() -> None:
    tinh_only = "--static" in sys.argv
    print(f"=== KIEM CHUNG DOC LAP {TEN} "
          f"({'chỉ kiểm tĩnh' if tinh_only else 'đầy đủ, có mô phỏng'}) ===\n")
    S = doc_scn(SCN)
    R = json.load(open(RULES, encoding="utf-8"))
    RLT = json.load(open(RULES_LT, encoding="utf-8"))
    cfg = doc_settings()
    print(f"settings.cfg: performance_model={cfg.get('performance_model')!r}, "
          f"scenario_path={cfg.get('scenario_path')!r}, simdt={cfg.get('simdt')}\n")
    if cfg.get("performance_model") != "bada":
        print("CẢNH BÁO: performance_model không phải 'bada' — kết quả sẽ lệch "
              "so với mọi máy khác (mục 1.3 của hướng dẫn).")

    G = kiem_tinh(S, R, RLT)
    do_dong: dict = {}
    if not tinh_only:
        if "--reuse" not in sys.argv or not os.path.exists(TRACK):
            print(f"\nChạy mô phỏng độc lập tới {T_END:.0f} s "
                  f"(IC {SCN_IC}, lấy mẫu {DT_MAU} s)...")
            chay_sim()
        ST = json.load(open(TRACK, encoding="utf-8"))
        A = {a: np.asarray(v, dtype=float) for a, v in ST["mau"].items()}
        print(f"Vết: {len(A)} ACID, "
              f"{sum(len(v) for v in A.values())} mẫu, dừng tại "
              f"t={ST['simt_cuoi']:.1f} s\n")
        do_dong = kiem_dong(S, ST, A, G)

    hong = [t for t, d, _tc, _tr in KQ if not d]
    print(f"\n==== TỔNG KẾT: {len(KQ)} mục, {len(KQ) - len(hong)} ĐẠT, "
          f"{len(hong)} KHÔNG ĐẠT ====")
    if hong:
        for h in hong:
            print(f"   KHÔNG ĐẠT: {h}")

    out = {
        "ten": TEN,
        "buoc": "5/7 - kiem chung doc lap",
        "che_do": "static" if tinh_only else "day_du",
        "tham_so": {
            "T_END_s": T_END, "dt_mau_s": DT_MAU, "gian_cach_s": GIAN_CACH_S,
            "t_fix_dau_s": T_FIX_DAU_S, "t_fix_cuoi_s": T_FIX_CUOI_S,
            "zoner_nm": ZONER_NM, "zonedh_ft": ZONEDH_FT,
            "nguong_dang_bay_ft": NGUONG_BAY_FT,
            "cong_310_2": [list(c) for c in CONG],
            "cong_thuc_cu_ly": "Vincenty inverse WGS-84 (ham cu_ly_m, duy nhat "
                               "trong ca tep)",
            "settings_cfg": cfg,
        },
        "tong": len(KQ), "dat": len(KQ) - len(hong), "khong_dat": len(hong),
        "muc": [{"ten": t, "dat": d, "tieu_chi": tc, "tri_do_duoc": tr}
                for t, d, tc, tr in KQ],
        "kiem_tinh": G,
        "kiem_dong": do_dong,
        "doc_lap": {
            "khong_import": ["_gen_tsnlt_48x2.py", "_build_tsnlt_chains.py",
                             "_probe_tsnlt_48x2.py", "_tsn48_common.py",
                             "_gen_vvlt_48chuyen_23R23L.py"],
            "nguon_doc": [os.path.basename(RULES), os.path.basename(RULES_LT),
                          f"Kich_ban_TSN-LT_NEW/{TEN}.scn",
                          "bluesky/resources/performance/BADA/SYNONYM.NEW",
                          "settings.cfg",
                          "vatm_procedures_VVTS.geojson (doi chieu toa do fix)"],
            "ghi_chu": "Moi dai luong deu duoc tinh lai tu than .scn + ho so luat "
                       "+ vet mo phong. Khong lay bat ky ket qua nao tu "
                       "tsnlt_48x2_chains.json / .plan.json / .probe.json.",
        },
        "phan_tich_muc_khong_dat": PHAN_TICH,
    }
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"\nĐã ghi {OUT}")
    if hong:
        sys.exit(1)


PHAN_TICH: dict = {
    "muc_5_sua_phep_do_27_12": (
        "Lan chay dau tien muc 5 bao 24 VI PHAM — toan bo la lenh `SPD <acid> 5` "
        "khoi hanh lan cua 24 tau DI nhanh VVLT. DAY LA LOI PHEP DO, KHONG phai "
        "loi kich ban. Phep so cu lay 'lenh MOVE/CRE co moc gio <= moc gio cua "
        "SPD', trong khi `.scn` co ba dong lien tiep cung moc gio: CRE (0 kt) o "
        "dong 90 -> SPD o dong 91 -> MOVE (5 kt) o dong 92, hai dong sau CUNG o "
        "00:09:30.50. `simstack` xu ly lenh theo THU TU TRONG TEP trong cung mot "
        "moc gio, nen trang thai tau luc `SPD` chay la trang thai cua `CRE` (0 kt) "
        "— tau dung yen that. Phep so cu keo nham dong 92 (nam SAU SPD) vao va "
        "bao oan. Da sua: sap xep theo khoa (moc gio, SO DONG) va chi xet lenh "
        "dung TRUOC theo khoa do. Chung cu: ca 24 ca deu co dang CRE 0 kt o dong "
        "n, SPD o dong n+1, MOVE 5 kt o dong n+2; do lai cho 0 vi pham. Tieu chi "
        "GIU NGUYEN (SPD chi phat cho tau 0 kt)."
    ),
    "muc_6_pham_vi_tieu_chi": (
        "De bai ghi 'moi tau DEP co SPD thi phai co VNAV ON sau do 15-30 s'. Ap "
        "nguyen van cho CA 72 lenh SPD se bao 24 vi pham o cac lenh `SPD 5` khoi "
        "hanh lan: luc do tau CHUA co lo trinh VNAV nao (dieu khien bang MOVE), "
        "khong co quyen toc do nao de tra lai. Ban than muc 4.1 cua huong dan dat "
        "quy tac nay dung cho tinh huong 'phat lai VNAV ON khoang 20 s sau SPD "
        "(luc tau da lan)' — tuc SPD di kem NAP LO TRINH. Vi vay tieu chi do tren "
        "48 lenh SPD phat sau khi da co `VNAV <acid> ON`; 24 lenh SPD khoi hanh "
        "lan duoc bao rieng, khong cham diem. Ca 48/48 deu dat dung 20,00 s."
    ),
    "muc_17_sua_phep_do_27_12": (
        "Phep do ban dau lay 'moc VUOT NGUONG khi tau con > 10 ft' (doi dau cu ly "
        "DOC TRUC). Phep do do bao 0/24 moc o nhanh TSN va lam muc 17 vo nghia. "
        "DAY LA LOI PHEP DO: do tu vet, nhanh TSN phat `DELRTE` + chuoi `MOVE` ban "
        "giao KHI TAU CON O 55-68 ft va CON TRUOC nguong 25R (doc truc "
        "-0,058..-0,020 NM, tuc 37-107 m truoc nguong); mau ke tiep da o doc truc "
        "+0,237..+0,273 NM va 0 ft. Vi vay KHONG TON TAI mau nao vua o sau nguong "
        "vua con > 10 ft. Nhanh VVLT ban giao muon hon (mau truoc cham banh 2-33 ft, "
        "da o sau nguong +0,271..+0,352 NM) nen phep so cu chi bat duoc 24/48 moc. "
        "Da doi sang moc CHAM BANH (mau dau tien sau fix hoi tu co alt <= 1 ft, noi "
        "suy tuyen tinh qua moc 1 ft) — dung nghia 'hai lan ha canh lien tiep' cua "
        "de bai, do duoc ca 48/48. Dieu kien 'chi xet tau CON DANG BAY' cua muc 4.4 "
        "duoc giu o cho dung cua no: TAU SAU phai > 10 ft thi cu ly moi co nghia. "
        "Vi tri cham banh (+0,24..+0,39 NM sau nguong) duoc bao kem lam chung cu tau "
        "tiep dat TREN mat duong."
    ),
    "muc_18_LOI_KICH_BAN_THAT": (
        "MUC DUY NHAT KHONG DAT — va la LOI KICH BAN THAT, khong phai loi tieu chi. "
        "Chung cu so lieu: (1) Cap HVN1177T (VVTS, A359, STAR BIXEX 9F) x HVN123 "
        "(VVLT, A321) giao cat nhau o DOAN HANH TRINH gan diem sinh, CA HAI deu bay "
        "BANG o DUNG 13.000 ft nen chenh cao = 0,0 ft tuyet doi; cu ly ngang cuc "
        "tieu 2,63 NM tai t = 831 s, nam duoi tieu chuan 3 NM. Vi pham keo dai 30 s "
        "(t = 815-844 s, 30 luot cap-mau lien tuc). (2) CHINH ENGINE xac nhan doc "
        "lap: trong 5.700 s mo phong, `HVN1177T|HVN123` la cap LOS KHAC SAN DUY "
        "NHAT (lospairs_all) va bi bao xung dot suot 109 mau. (3) Nguyen nhan goc: "
        "hai nhanh duoc sinh DOC LAP roi gop lai — nhanh VVLT nhap NGUYEN khoi tu "
        "VVLT-48CHUYEN-LT754-23R23L (rules ghi `giu_nguyen: true`), nhanh TSN sinh "
        "moi; ca hai deu tha tau den o CUNG mot cao do vao 13.000 ft tai fix dau "
        "STAR cua minh. Duong vao TSN tu BIXEX (11,6036/108,1386, huong 272,8 do) "
        "va duong vao VVLT tu phia bac (11,9169/108,1081, huong 202,7 do) cat nhau "
        "quanh (11,60/108,00) ma khong nhanh nao biet nhanh kia ton tai. (4) Tieu "
        "chuan ap dung la ZONER 3 NM / ZONEDH 1000 ft do CHINH .scn khai bao o dong "
        "dau — khong phai tri so verifier tu dat; voi ICAO Doc 4444 thi 3 NM con la "
        "dau LENH NHAT (en-route 5 NM), nen vi pham nay dung o moi cach doc. "
        "DE XUAT SUA (viec cua buoc 4, khong phai cua verifier): tach cao do vao "
        "cua hai luong (vi du TSN giu 13.000 ft, VVLT vao 14.000 ft hoac nguoc lai) "
        "hoac doi delta thoi gian cua nhanh VVLT (hien 570 s) sao cho hai chuyen "
        "nay khong con gap nhau tai diem cat. Luu y: doi delta se lam dich toan bo "
        "lich LT754 nen phai hieu chuan lai; tach cao do vao la cach re hon."
    ),
    "muc_12_vi_sao_khong_do_tu_moc_lenh": (
        "Giãn cach tai fix hoi tu KHONG suy duoc truc tiep tu moc lenh trong .scn: "
        "thoi diem qua TS754/LT754 = thoi diem sinh tau + thoi gian bay, ma thoi "
        "gian bay la ket qua HIEU CHUAN (buoc 3) chu khong co trong than tep. Moc "
        "lenh gan nhat voi su kien la `DELRTE` (ban giao tai cham banh) — nam HA "
        "LUU cua fix hoi tu nen phan tan theo toc do tiep can tung loai tau "
        "(do duoc 133,9-166,1 s o TSN va 138,6-161,4 s o LT, trung binh 150,1 / "
        "150,2 s). Vi vay muc 12 cham LICH (tu ho so luat: 23 khoang x 150,0 s moi "
        "san) + su hien dien du 24 ARR moi san trong .scn, con GIAN CACH THUC tai "
        "chinh fix do bang vet mo phong o muc 16."
    ),
}

if __name__ == "__main__":
    main()
