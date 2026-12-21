"""Ham dung chung cho bo kich ban VVTS-48F (calib + generator).

KHONG duoc import boi _verify_vvts48f.py -- bo kiem chung phai doc lai .scn
va tu tinh moi thu (quy tac doc lap cua HUONG_DAN_TAO_KICH_BAN.md).
"""
from __future__ import annotations

import json
import math
import os  # noqa: F401  (dung trong doc_du_lieu/doc_mat_dat)

HERE = os.path.dirname(os.path.abspath(__file__))
KT = 0.514444

# Tiep can chung sau khi cac STAR hoi tu tai SOKAN(=SULUK).
# Trung vi DO DUOC tu vet (giong TSN-2CAP-25LR / S0V), khong phai so dat ra.
TS426 = (10.884028, 106.820083)
TIEP_CAN_CHUNG = [
    # TS426 la DIEM HOI TU can do chinh xac -> FLYOVER. Do duoc khi chua ghim:
    # khuc quat 30 do (SOKAN 279 -> TS424 249) lam fly-by cat goc 367 m.
    {"ten": "TS426", "lat": 10.884028, "lon": 106.820083, "alt": "2825", "spd": "180",
     "flyover": True},
    {"ten": "TS424", "lat": 10.860778, "lon": 106.758361, "alt": "2025", "spd": "162"},
    {"ten": "G5NM",  "lat": None,      "lon": None,        "alt": "1600", "spd": "158"},
    {"ten": "TS25R", "lat": 10.824867, "lon": 106.663214, "alt": "50",   "spd": "140"},
    {"ten": "TSTD",  "lat": 10.823580, "lon": 106.659790, "alt": "0",    "spd": "140"},
    # TSRO: diem chay xa tren tim CHC, 1.600 m sau TSTD. Khong phai moc khai
    # thac -- chi de tau KHONG bi xoa tai waypoint cuoi (bay guide muc 2) truoc
    # khi kip tiep dat: do duoc 21/12, 6/24 chuyen bi xoa tai TSTD khi con
    # 20-24 ft nen calib khong bat duoc moc cham banh -> mat ca pha lan.
    # Trong kich ban that, gen phat DELRTE ngay tai moc cham nen khong bao gio
    # bay toi diem nay.
    {"ten": "TSRO",  "lat": None,      "lon": None,        "alt": "0",    "spd": "140"},
]
DAU_25L = (10.823362, 106.668623)
HDG_25L = 249.0

# Ma 2 ky tu cho tung PTB -> ten DEFWPT dang <ma><NN> (vd Q101), tranh trung
# ten fix that trong navdb (da gap: TS462 trong navdb lech 1,3 NM).
MA_PTB = {
    "DOVIN 5D": "Q1", "NIXIV 5B": "Q2", "PTH 5D": "Q3", "SAPEN 5B": "Q4",
    "ANBOV 5A": "Q5", "PATMA 5P": "Q6", "BIXEX 5C": "Q7", "SAPEN 5K": "Q8",
    "NIXIV 5A": "Q9", "PTH 5C": "QA", "BACHU 5A": "QB", "ELSAS 5A": "QC",
}


def kc_m(p, q):
    dy = (q[0] - p[0]) * 111132.0
    dx = (q[1] - p[1]) * 111320.0 * math.cos(math.radians(p[0]))
    return math.hypot(dx, dy)


def bearing(p, q):
    dy = (q[0] - p[0]) * 111132.0
    dx = (q[1] - p[1]) * 111320.0 * math.cos(math.radians(p[0]))
    return (math.degrees(math.atan2(dx, dy)) + 360.0) % 360.0


def diem_theo_hdg(p, hdg, d_m):
    la = p[0] + d_m * math.cos(math.radians(hdg)) / 111132.0
    lo = p[1] + d_m * math.sin(math.radians(hdg)) / (111320.0 * math.cos(math.radians(p[0])))
    return (la, lo)


def in_gio(t):
    h = int(t // 3600); m = int((t % 3600) // 60); s = t - h * 3600 - m * 60
    return f"{h:02d}:{m:02d}:{s:05.2f}"


def doc_du_lieu():
    rules = json.load(open(os.path.join(HERE, "vvts_48f_rules.json"), encoding="utf-8"))
    chains = json.load(open(os.path.join(HERE, "tsn48_chains.json"), encoding="utf-8"))
    return rules, chains


def chuoi_day_du(ten_ptb, chains, toc_do=None):
    """Danh sach waypoint day du cua mot PTB.

    STAR : <chuoi KMZ ... SOKAN> + TS426 -> TS424 -> G5NM -> TS25R -> TSTD
    SID  : <diem roi dat> + <chuoi KMZ ... fix cuoi>
    Moi phan tu: {ten_scn, lat, lon, alt, spd}; ten_scn la ten DEFWPT dat rieng.
    """
    p = chains["ptb"][ten_ptb]
    ma = MA_PTB[ten_ptb]
    ra = []
    for i, w in enumerate(p["waypoints"]):
        ra.append({"ten_scn": f"{ma}{i:02d}", "ten_goc": w.get("ten"),
                   "lat": w["lat"], "lon": w["lon"],
                   "alt": w.get("alt"), "spd": w.get("spd")})
    if p["loai"] == "STAR":
        g5 = diem_theo_hdg(
            (TIEP_CAN_CHUNG[3]["lat"], TIEP_CAN_CHUNG[3]["lon"]),
            bearing((TIEP_CAN_CHUNG[3]["lat"], TIEP_CAN_CHUNG[3]["lon"]),
                    (TIEP_CAN_CHUNG[1]["lat"], TIEP_CAN_CHUNG[1]["lon"])),
            5 * 1852.0)
        # toc_do: profile RIENG cua tung chuyen (quy dinh 3.10.2) -- neu khong
        # truyen thi dung gia tri trung vi do duoc trong TIEP_CAN_CHUNG.
        tstd = (TIEP_CAN_CHUNG[4]["lat"], TIEP_CAN_CHUNG[4]["lon"])
        tsro = diem_theo_hdg(tstd, HDG_25L, 1600.0)
        thay = {"TS426": "g10", "TS424": "g6", "G5NM": "g5",
                "TS25R": "thr", "TSTD": "thr", "TSRO": "thr"}
        tinh = {"G5NM": g5, "TSRO": tsro}
        for j, w in enumerate(TIEP_CAN_CHUNG):
            la, lo = tinh.get(w["ten"], (w["lat"], w["lon"]))
            spd = w["spd"]
            if toc_do and w["ten"] in thay:
                spd = str(toc_do[thay[w["ten"]]])
            ra.append({"ten_scn": w["ten"], "ten_goc": w["ten"], "lat": la, "lon": lo,
                       "alt": w["alt"], "spd": spd,
                       "flyover": bool(w.get("flyover"))})

    # DIEN NGUOC tren chuoi DA NOI DU: moi waypoint phai co alt+spd. Bay 4.3
    # cua guide: waypoint khong co toc do -> engine tang toi VMO (do duoc
    # 290 kt tai cong 10 NM, 21/12) roi khong kip giam ve gioi han.
    sau_alt = sau_spd = None
    for w in reversed(ra):
        if w.get("alt") is None and sau_alt is not None:
            w["alt"], w["ke_thua"] = sau_alt, True
        if w.get("spd") is None and sau_spd is not None:
            w["spd"], w["ke_thua"] = sau_spd, True
        sau_alt = w.get("alt") if w.get("alt") is not None else sau_alt
        sau_spd = w.get("spd") if w.get("spd") is not None else sau_spd
    return ra


def dong_defwpt(wps, da_co=None):
    """Cac dong DEFWPT cho danh sach waypoint (bo trung ten)."""
    da_co = da_co if da_co is not None else set()
    ra = []
    for w in wps:
        if w["ten_scn"] in da_co:
            continue
        da_co.add(w["ten_scn"])
        ra.append(f"DEFWPT {w['ten_scn']},{w['lat']:.7f},{w['lon']:.7f}")
    return ra


def dong_addwpt(acid, wps):
    ra = []
    for w in wps:
        if w.get("flyover"):
            ra.append(f"ADDWPT {acid} FLYOVER")
        if w.get("alt") and w.get("spd"):
            ra.append(f"ADDWPT {acid} {w['ten_scn']} {w['alt']} {w['spd']}")
        else:
            ra.append(f"ADDWPT {acid} {w['ten_scn']}")
        if w.get("flyover"):
            ra.append(f"ADDWPT {acid} FLYBY")
    return ra


# ===================== PHA MAT DAT (lay tu TSN-2CAP-25LR) =====================
# Dung CHUNG mot nguon su that: tsn_2cap_25lr_rules.json (toa do taxi + tham so
# do nguoi dung cung cap va da kiem chung 20/20 muc).
def doc_mat_dat():
    r = json.load(open(os.path.join(HERE, "tsn_2cap_25lr_rules.json"), encoding="utf-8"))
    return r["diem"], r["lan"], r["nguon"]["ben_do"]


def chuoi_move(acid, t0, path, v_vao_kt, v_chay_kt, v_cuoi_kt=0.0,
               decel_ms2=1.2, nhip=0.5, cat_ngan_cuoi_m=0.0):
    """Phat MOVE moi `nhip` giay doc path [(lat,lon)...]; toc do THAT trong
    lenh (engine da va ho-Mach 18/12). Loc diem cach nhau <3 m (bay quay ngoat
    21/12). Tra ve (lenh[], t_ket_thuc)."""
    loc = [path[0]]
    for p in path[1:]:
        if kc_m(loc[-1], p) >= 3.0:
            loc.append(p)
    if len(loc) < 2:
        loc = [path[0], path[-1]]
    path = loc
    seg = [kc_m(path[i], path[i + 1]) for i in range(len(path) - 1)]
    S = sum(seg) - cat_ngan_cuoi_m
    v0, vc, ve = v_vao_kt * KT, v_chay_kt * KT, v_cuoi_kt * KT
    lenh, t, s, v = [], 0.0, 0.0, v0
    while s < S - 0.05:
        d_phanh = max(0.0, (v * v - ve * ve) / (2 * decel_ms2))
        if S - s <= d_phanh + v * nhip:
            v_moi = max(ve, math.sqrt(max(0.0, v * v - 2 * decel_ms2 * v * nhip)))
        elif v > vc:
            v_moi = max(vc, v - decel_ms2 * nhip)
        else:
            v_moi = min(vc, v + 0.8 * nhip)
        s = min(S, s + (v + v_moi) / 2 * nhip)
        v = v_moi
        t += nhip
        du, idx = s, 0
        while idx < len(seg) - 1 and du > seg[idx]:
            du -= seg[idx]; idx += 1
        f = min(1.0, du / seg[idx]) if seg[idx] > 0 else 1.0
        pos = (path[idx][0] + (path[idx + 1][0] - path[idx][0]) * f,
               path[idx][1] + (path[idx + 1][1] - path[idx][1]) * f)
        hdg = bearing(path[idx], path[idx + 1])
        lenh.append((t0 + t, f"MOVE {acid},{pos[0]:.7f},{pos[1]:.7f},0,{hdg:.1f},{v / KT:.1f}"))
        if v <= ve + 0.01 and s >= S - 0.05:
            break
    lenh.append((t0 + t + nhip, lenh[-1][1].rsplit(",", 1)[0] + ",0.0"))
    return lenh, t0 + t + nhip


def so_alt(a):
    """'FL110' / '9000' -> ft."""
    if a is None:
        return None
    a = str(a).upper().strip()
    return float(a[2:]) * 100 if a.startswith("FL") else float(a)
