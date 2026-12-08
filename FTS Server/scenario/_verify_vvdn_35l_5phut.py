"""Kiem chung DOC LAP kich ban VVDN-35L-ONLY-60MIN-5PHUT.

DOC LAP: chi doc file quy tac va tep .scn da sinh, roi tu tinh lai. KHONG
import ham nao cua _gen_vvdn_35l_5phut.py hay _gen_vvdn_35l_2cap.py (Guide,
nguyen tac 3). Cac phep do mat dat (B2-B7, B10, B11) theo dung cach do cua bo
kiem chung kich ban 4 phut, mo rong cho nhieu loai tau.

  A. Tinh  -- doc tep .scn.
  B. Dong  -- CHAY MO PHONG THAT roi do tren quy dao.

Chay:
    .venv\\Scripts\\python.exe _verify_vvdn_35l_5phut.py --static
    .venv\\Scripts\\python.exe _verify_vvdn_35l_5phut.py
"""
from __future__ import annotations

import json
import math
import os
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")


def _doi_so(ten: str, mac_dinh: str) -> str:
    for a in sys.argv[1:]:
        if a.startswith(f"--{ten}="):
            return a.split("=", 1)[1]
    return mac_dinh


HERE = Path(__file__).parent
TEP_QUY_TAC = _doi_so("rules", "vvdn_35l_60min_5phut_rules.json")
RULES = json.loads((HERE / TEP_QUY_TAC).read_text(encoding="utf-8"))
TEN = RULES["ten_kich_ban"]
SCN = HERE / f"{TEN}.scn"
LAYOUT = (HERE / "../data/aerodrome_layout/datasets/vietnam_kml_layout/normalized/airports/VVDN").resolve()

NGUONG_35L = (RULES["duong_CHC"]["nguong_35L"]["lat"], RULES["duong_CHC"]["nguong_35L"]["lon"])
LOAI = RULES["loai_tau_bay"]
LICH = sorted(RULES["lich_bay"], key=lambda r: r["stt"])
VAI = {r["callsign"]: r for r in LICH}
DEN = [r["callsign"] for r in LICH if r["loai_hd"] == "ARR"]
DI = [r["callsign"] for r in LICH if r["loai_hd"] == "DEP"]
STAR = RULES["tau_den"]["STAR"]
SID = RULES["tau_di"]["SID"]
GIAN_ARR = RULES["tau_den"]["gian_cach_tai_CADAS_s"]
DS_ARR = RULES["tau_den"]["dung_sai_gian_cach_s"]
GIAN_DEP = RULES["tau_di"]["gian_cach_cat_canh_s"]
TRE_S = RULES["dieu_kien_chuyen_pha"]["B_tau_di_duoc_phep_chay_da"]["tre_30_giay"]["gia_tri_s"]
MOVE_DT = RULES["tham_so_lan"]["nhip_lenh_MOVE_s"]
DEM_M = RULES["phan_cach_mat_dat"]["dem_duoi_m"]
_c = [p for p in STAR["PAPRA 2K"]["diem"] if p["ten"] == "CADAS"][0]
CADAS = (_c["lat"], _c["lon"])
LAT0 = 16.04
NM = 1852.0
#: Quy trinh tau di (nguoi dung 2026-12-06): cho o nut E/E1, len 35L khi tau den
#: vuot them, cho tren 35L, chay da dung luc tau den thoat ly + 30 s.
QT = RULES.get("quy_trinh_tau_di", {})
CHO_E1 = QT.get("kieu") == "cho_E1_len_35L_khi_qua_them"

KQ: list[tuple[str, bool | None, str]] = []


def ghi(ma, dat, mo_ta):
    KQ.append((ma, dat, mo_ta))


def than(acid):
    return LOAI[VAI[acid]["loai_tau"]]["chieu_dai_than_m"]


def sep(a, b):
    return (than(a) + than(b)) / 2.0 + DEM_M


def xy(la, lo):
    return ((lo - NGUONG_35L[1]) * math.cos(math.radians(LAT0)) * 111_320.0, (la - NGUONG_35L[0]) * 110_574.0)


def hav_m(a, b):
    R = 6_371_000.0
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dp, dl = p2 - p1, math.radians(b[1] - a[1])
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


def _geo(tep):
    d = json.loads((LAYOUT / tep).read_text(encoding="utf-8"))
    ra = []
    for f in d["features"]:
        ten = str(f["properties"].get("name") or "")
        g = f["geometry"]
        for ln in ([g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]):
            ra.append((ten, [(c[1], c[0]) for c in ln]))
    return ra


TWY = _geo("taxiway_centerlines.geojson")
RWY = _geo("runway_centerlines.geojson")
_r = [p for t, p in RWY if t == "17R/35L"][0]
_A, _B = (_r[0], _r[-1]) if _r[0][0] < _r[-1][0] else (_r[-1], _r[0])
_ax, _ay = xy(*_A)
_bx, _by = xy(*_B)
_L = math.hypot(_bx - _ax, _by - _ay)
UX, UY = (_bx - _ax) / _L, (_by - _ay) / _L


def truc_35L(la, lo):
    x, y = xy(la, lo)
    return (x - _ax) * UX + (y - _ay) * UY, (x - _ax) * UY - (y - _ay) * UX


def _d_seg(p, a, b):
    px, py = xy(*p)
    ax_, ay_ = xy(*a)
    bx_, by_ = xy(*b)
    dx, dy = bx_ - ax_, by_ - ay_
    l2 = dx * dx + dy * dy
    f = 0.0 if l2 == 0 else max(0.0, min(1.0, ((px - ax_) * dx + (py - ay_) * dy) / l2))
    return math.hypot(px - ax_ - f * dx, py - ay_ - f * dy)


def lech_tim_duong_lan(p):
    return min(_d_seg(p, pts[i], pts[i + 1]) for _t, pts in TWY for i in range(len(pts) - 1))


def chieu_STAR(p, diem):
    """Chieu p len duong gay khuc STAR (tu IAF toi CADAS).

    Tra ve (chi so diem STAR KE TIEP phia sau p, khoang cach vuong goc [m],
    cu ly doc STAR tu IAF [m]). Ti le kinh do lay theo vi do giua TUNG doan
    (STAR dai ~100 km, mot ti le chung lech vai tram met).
    """
    i_c = next(k for k, q in enumerate(diem) if q["ten"] == "CADAS")
    tot, s0 = (float("inf"), None, None), 0.0
    for i in range(i_c):
        a, b = diem[i], diem[i + 1]
        kx = math.cos(math.radians((a["lat"] + b["lat"]) / 2)) * 111_320.0
        ax_, ay_ = a["lon"] * kx, a["lat"] * 110_574.0
        bx_, by_ = b["lon"] * kx, b["lat"] * 110_574.0
        px, py = p[1] * kx, p[0] * 110_574.0
        dx, dy = bx_ - ax_, by_ - ay_
        l2 = dx * dx + dy * dy
        f = 0.0 if l2 == 0 else max(0.0, min(1.0, ((px - ax_) * dx + (py - ay_) * dy) / l2))
        d = math.hypot(px - ax_ - f * dx, py - ay_ - f * dy)
        if d < tot[0]:
            tot = (d, i + 1 if f < 0.999999 else i + 2, s0 + f * math.sqrt(l2))
        s0 += math.sqrt(l2)
    return tot[1], tot[0], tot[2]


RE_T = re.compile(r"^(\d+):(\d+):([\d.]+)>(.*)$")


def phan_tich():
    tau = {}
    for dong in SCN.read_text(encoding="utf-8").splitlines():
        m = RE_T.match(dong.strip())
        if not m:
            continue
        t = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
        c = m.group(4).strip()
        if c.startswith("#"):
            continue
        u = c.upper()
        if u.startswith("CRE "):
            pr = c[4:].split(",")
            tau[pr[0].strip()] = {"id": pr[0].strip(), "loai": pr[1].strip(), "t_cre": t,
                                  "cre": (float(pr[2]), float(pr[3])), "cre_alt": float(pr[5]),
                                  "move": [], "addwpt": [], "roll": None, "del": None}
        elif u.startswith("MOVE "):
            pr = c[5:].split(",")
            if pr[0].strip() in tau:
                tau[pr[0].strip()]["move"].append((t, float(pr[1]), float(pr[2]), float(pr[4]), float(pr[5])))
        elif " ADDWPT " in u:
            acid = c.split()[0]
            pr = c.split(" ADDWPT ", 1)[1].split()
            la, lo = pr[0].split(",")
            if acid in tau:
                tau[acid]["addwpt"].append((t, float(la), float(lo), pr[1:]))
        elif u.endswith(" LNAV OFF"):
            if c.split()[0] in tau:
                tau[c.split()[0]]["lnav_off"] = t
        elif " DELRTE" in u:
            if c.split()[0] in tau:
                tau[c.split()[0]]["roll"] = t
        elif u.startswith("DEL "):
            if c.split()[1] in tau:
                tau[c.split()[1]]["del"] = t
    return tau


# =========================================================================
# NHOM A
# =========================================================================
def nhom_A(tau):
    den = [a for a in tau if tau[a]["cre_alt"] > 0]
    di = [a for a in tau if tau[a]["cre_alt"] == 0]
    ghi("A1", sorted(den) == sorted(DEN) and sorted(di) == sorted(DI),
        f"Chuyen bay: {len(den)} den + {len(di)} di (bang: {len(DEN)} + {len(DI)}); "
        f"{'callsign va chieu bay khop ca 26 dong' if sorted(den) == sorted(DEN) and sorted(di) == sorted(DI) else f'lech: den {sorted(set(den) ^ set(DEN))}, di {sorted(set(di) ^ set(DI))}'}")

    sai = [(a, tau[a]["loai"], VAI[a]["loai_tau"]) for a in tau if a in VAI and tau[a]["loai"] != VAI[a]["loai_tau"]]
    ds = {}
    for a in tau:
        ds.setdefault(tau[a]["loai"], []).append(a)
    ghi("A2", not sai, "Loai tau bay khop bang: " + ("dat -- " if not sai else f"SAI {sai} -- ")
        + ", ".join(f"{t} x{len(v)}" for t, v in sorted(ds.items())))

    # A3 -- noi xuat hien: tau den dau tien TAI CADAS; moi tau sau TREN doan
    # STAR IAF..CADAS cua chinh no (khong phai tai IAF). Sau do di qua DU, DUNG
    # THU TU moi diem STAR phia sau noi xuat hien, dung cao do.
    loi, noi = [], {}
    for k_den, a in enumerate(DEN):
        if a not in tau:
            continue
        diem = STAR[VAI[a]["thu_tuc"]]["diem"]
        i_c = next(k for k, q in enumerate(diem) if q["ten"] == "CADAS")
        if k_den == 0:
            if hav_m(tau[a]["cre"], CADAS) > 50:
                loi.append(f"{a} (tau den dau tien) khong xuat hien tai CADAS "
                           f"(cach {hav_m(tau[a]['cre'], CADAS):.0f} m)")
                continue
            i_tiep = i_c + 1
            noi[a] = "CADAS"
        else:
            i_tiep, lech, s = chieu_STAR(tau[a]["cre"], diem)
            if lech > 50:
                loi.append(f"{a} xuat hien lech STAR {lech:.0f} m")
                continue
            if s < 1000 or hav_m(tau[a]["cre"], CADAS) < 1000:
                loi.append(f"{a} xuat hien tai {'IAF' if s < 1000 else 'CADAS'} thay vi giua STAR")
                continue
            noi[a] = f"truoc {diem[i_tiep]['ten']}"
        wp = [(w[1], w[2]) for w in tau[a]["addwpt"]]
        k = 0
        for p in diem[i_tiep:]:
            while k < len(wp) and hav_m(wp[k], (p["lat"], p["lon"])) > 50:
                k += 1
            if k == len(wp):
                loi.append(f"{a} thieu {p['ten']}")
                break
            alt = float(tau[a]["addwpt"][k][3][0])
            if abs(alt - p["alt_ft"]) > 1:
                loi.append(f"{a} {p['ten']} cao do {alt:.0f} != {p['alt_ft']}")
            k += 1
    ghi("A3", not loi, "Tau den dau tien xuat hien tai CADAS, cac tau sau xuat hien TREN STAR (lech <= 50 m), "
        "roi bay du cac diem STAR con lai dung thu tu, dung cao do: "
        + (f"dat {len(noi)}/{len(DEN)} ({DEN[0]} tai CADAS; cac tau sau: "
           + ", ".join(sorted(set(v for k, v in noi.items() if k != DEN[0]))) + ")" if not loi else "; ".join(loi)))

    # A4 -- tau di: waypoint roi dat trong 35L, roi DU cac diem SID dung thu tu, khong che dung
    loi, roi = [], []
    for a in DI:
        if a not in tau or tau[a]["roll"] is None:
            loi.append(f"{a} khong co lenh chay da")
            continue
        wp = [w for w in tau[a]["addwpt"] if w[0] == tau[a]["roll"]]
        s, n = truc_35L(wp[0][1], wp[0][2])
        roi.append(s)
        if not (0 < s < _L and abs(n) < 10):
            loi.append(f"{a} waypoint roi dat ngoai 35L (doc {s:.0f} m, lech {n:.0f} m)")
        sid = SID[VAI[a]["thu_tuc"]]
        rest = wp[1:]
        if len(rest) != len(sid["diem"]):
            loi.append(f"{a} {len(rest)} diem SID != {len(sid['diem'])}")
            continue
        for w, p in zip(rest, sid["diem"]):
            if hav_m((w[1], w[2]), (p["lat"], p["lon"])) > 50:
                loi.append(f"{a} lech diem {p['ten']}")
            can = (sid["muc_bay_ket_thuc_SID_ft"] if p is sid["diem"][-1]
                   else p.get("khong_che", {}).get("alt_ft"))
            co = float(w[3][0]) if w[3] else None
            if (can is None) != (co is None) or (can is not None and abs(co - can) > 1):
                loi.append(f"{a} {p['ten']} cao do {co} != {can}")
    ghi("A4", not loi, "Tau di bay dung SID trong bang (roi dat trong 35L o doc "
        f"{min(roi):.0f}-{max(roi):.0f} m, du diem, dung khong che cao do AIP): "
        + ("dat 14/14" if not loi else "; ".join(loi[:6])))

    xau = []
    for a in tau.values():
        mv = a["move"]
        for i in range(len(mv) - 1):
            dt = mv[i + 1][0] - mv[i][0]
            if dt > MOVE_DT + 0.01 and dt > 10.01:
                xau.append((a["id"], dt))
    ghi("A5", not xau, f"Nhip lenh MOVE <= {MOVE_DT:.0f} s (hoac 10 s khi ghim): "
        f"{'dat' if not xau else f'{len(xau)} cho ho'}")
    xau = [a["id"] for a in tau.values() if a["move"] and a["move"][-1][4] > 0.01]
    ghi("A6", not xau, f"Lenh MOVE cuoi cung dat 0 kt: {'dat' if not xau else xau}")

    # A7 -- lech tim duong lan (loai doan noi ben va doan noi tu chuoi thoat ly, nhu ban 4 phut)
    DIEM_CUOI_THOAT_LY = [(16.048900, 108.200000), (16.057200, 108.198800)]
    bens = [(RULES["tau_di"]["ben_do_xuat_phat"]["lat"], RULES["tau_di"]["ben_do_xuat_phat"]["lon"]),
            (RULES["ben_ve_sau_khi_ha_canh"]["thoat_qua_E6"]["lat"], RULES["ben_ve_sau_khi_ha_canh"]["thoat_qua_E6"]["lon"])]
    xa, ai, bo = 0.0, "", 0
    for a in tau.values():
        for _t, la, lo, _h, _s in a["move"]:
            s, n = truc_35L(la, lo)
            if 0 <= s <= _L and abs(n) <= 30:
                continue
            if min(hav_m((la, lo), b) for b in bens) < 200 or \
                    min(hav_m((la, lo), b) for b in DIEM_CUOI_THOAT_LY) < 120:
                bo += 1
                continue
            d = lech_tim_duong_lan((la, lo))
            if d > xa:
                xa, ai = d, a["id"]
    ghi("A7", xa <= 15.0, f"Lech tim duong lan lon nhat: {xa:.1f} m ({ai}) [nguong 15 m]; loai {bo} mau doan noi ben/thoat ly")

    lech = []
    for a in DI:
        d = tau.get(a)
        if not d or d["roll"] is None:
            continue
        truoc = [m for m in d["move"] if m[0] <= d["roll"]]
        s, n = truc_35L(truoc[-1][1], truoc[-1][2])
        lech.append((a, s, n))
    ghi("A8", bool(lech) and all(abs(n) <= 5 and 0 <= s <= _L for _, s, n in lech),
        f"Lineup truoc khi chay da: {len(lech)} tau, doc tim {min(x[1] for x in lech):.0f}-{max(x[1] for x in lech):.0f} m, "
        f"lech lon nhat {max(abs(x[2]) for x in lech):.2f} m")

    r = [tau[a]["roll"] for a in DI if a in tau and tau[a]["roll"] is not None]
    if CHO_E1:
        # Chay da theo tau den thoat ly + 30 s: chi hai tau di LIEN TIEP TRONG
        # BANG (khong co tau den xen giua) moi phai cach nhau dung GIAN_DEP.
        kc = [tau[LICH[i + 1]["callsign"]]["roll"] - tau[LICH[i]["callsign"]]["roll"]
              for i in range(len(LICH) - 1)
              if LICH[i]["loai_hd"] == "DEP" and LICH[i + 1]["loai_hd"] == "DEP"]
    else:
        kc = [r[i + 1] - r[i] for i in range(len(r) - 1)]
    d = max(kc, key=lambda x: abs(x - GIAN_DEP)) if kc else 0
    ghi("A9", bool(kc) and abs(d - GIAN_DEP) < 1.0,
        f"Lenh chay da cua hai tau di lien tiep cach nhau ({len(kc)} khoang"
        + (", chi cap DI-DI lien tiep trong bang" if CHO_E1 else ", theo thu tu bang")
        + f"): lech nhat {d:.1f} s (yeu cau {GIAN_DEP} s)")


# =========================================================================
# NHOM B
# =========================================================================
def nhom_B(tau):
    os.chdir(HERE.parent)
    sys.path.insert(0, str(HERE.parent))
    import bluesky as bs
    if getattr(bs, "traf", None) is None:
        bs.init(mode="sim", detached=True)
    else:
        bs.stack.stack("RESET")
        for _ in range(5):
            bs.sim.step()
    bs.stack.stack(f"IC {TEN}")
    bs.sim.op()
    t_end = max(a["del"] or 0 for a in tau.values()) + 30.0
    vet: dict[str, list] = {}
    next_log = 0.0
    while bs.sim.simt < t_end:
        bs.sim.step()
        if bs.sim.simt < next_log:
            continue
        next_log += 1.0
        for i, acid in enumerate(bs.traf.id):
            vet.setdefault(acid, []).append((float(bs.sim.simt), float(bs.traf.lat[i]), float(bs.traf.lon[i]),
                                             float(bs.traf.alt[i]) / 0.3048))
    json.dump(vet, open(HERE / f"{TEN}.track.json", "w"), separators=(",", ":"))

    ghi("B1", sorted(vet) == sorted(tau), f"So tau xuat hien trong mo phong: {len(vet)}/{len(tau)}")

    troi = []
    for acid, v in vet.items():
        for i in range(len(v) - 1):
            dt = v[i + 1][0] - v[i][0]
            if dt > 0:
                gs = hav_m(v[i][1:3], v[i + 1][1:3]) / dt / 0.514444
                if gs > 400 and v[i][3] < 100:
                    troi.append((acid, v[i][0], gs))
    ghi("B2", not troi, f"Tau 'troi' khi con thap (>400 kt duoi 100 ft): "
        f"{'khong co' if not troi else f'{len(troi)} lan, {troi[0]}'}")

    # ---- B3 / B11: xung dot mat dat, nguong theo TUNG CAP loai tau
    _ss = RULES["phan_cach_mat_dat"]["di_qua_nhau_tren_hai_duong_lan_song_song"]["dieu_kien_coi_la_song_song"]
    LECH_MAX, GOC_MAX = float(_ss["lech_tim_moi_tau_toi_da_m"]), float(_ss["goc_lech_hai_doan_toi_da_deg"])

    def doan_gan(p):
        tot = (1e18, "", None, None)
        for ten, pts in TWY:
            for k in range(len(pts) - 1):
                d = _d_seg(p, pts[k], pts[k + 1])
                if d < tot[0]:
                    tot = (d, ten, pts[k], pts[k + 1])
        return tot

    def ngang(p, a, b):
        px, py = xy(*p)
        ax_, ay_ = xy(*a)
        bx_, by_ = xy(*b)
        dx, dy = bx_ - ax_, by_ - ay_
        return abs((px - ax_) * dy - (py - ay_) * dx) / math.hypot(dx, dy)

    def goc(a1, b1, a2, b2):
        h1 = math.degrees(math.atan2(xy(*b1)[0] - xy(*a1)[0], xy(*b1)[1] - xy(*a1)[1])) % 180
        h2 = math.degrees(math.atan2(xy(*b2)[0] - xy(*a2)[0], xy(*b2)[1] - xy(*a2)[1])) % 180
        g = abs(h1 - h2)
        return min(g, 180 - g)

    va, ss = [], []
    ids = sorted(vet)
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            mb = {int(x[0]): x for x in vet[ids[j]]}
            nguong = sep(ids[i], ids[j])
            span = max(LOAI[VAI[ids[i]]["loai_tau"]]["sai_canh_m"], LOAI[VAI[ids[j]]["loai_tau"]]["sai_canh_m"])
            for x in vet[ids[i]]:
                y = mb.get(int(x[0]))
                if not y or x[3] > 10 or y[3] > 10:
                    continue
                d = hav_m(x[1:3], y[1:3])
                if d >= nguong:
                    continue
                da, ta, a1, a2 = doan_gan(x[1:3])
                db, tb, b1, b2 = doan_gan(y[1:3])
                if ta != tb and da <= LECH_MAX and db <= LECH_MAX and goc(a1, a2, b1, b2) <= GOC_MAX:
                    ho = min(ngang(y[1:3], a1, a2), ngang(x[1:3], b1, b2)) - span
                    if ho > 0:
                        ss.append((ids[i], ids[j], x[0], d, ho, ta, tb))
                        continue
                va.append((ids[i], ids[j], x[0], d, nguong))
    ghi("B3", not va, "Xung dot mat dat tren CUNG duong lan (< nua than hai tau + 20 m): "
        + ("0 cap" if not va else f"{len(va)} mau, vd {va[0][0]}-{va[0][1]} luc {va[0][2]:.0f} s cach {va[0][3]:.1f} m < {va[0][4]:.1f} m"))
    if ss:
        cap = sorted({(x[0], x[1], x[5], x[6]) for x in ss})
        ghi("B11", None, f"Di qua nhau tren hai duong lan song song (CAN XAC NHAN nguong): {len(ss)} giay, gan nhat "
            f"{min(x[3] for x in ss):.1f} m tam-tam, khoang ho dau canh nho nhat {min(x[4] for x in ss):.1f} m; "
            + "; ".join(f"{a}/{ta} - {b}/{tb}" for a, b, ta, tb in cap))
    else:
        ghi("B11", None, "Di qua nhau tren hai duong lan song song: khong co lan nao")

    # ---- B4: hai tau cung CHAY tren 35L
    tren = {}
    for acid, v in vet.items():
        # Quy trinh cho o E1: tau di LAN LEN vi tri cho tren 35L (line-up and
        # wait) khi tau den con xa da la DUNG quy trinh nguoi dung chi dinh; chi
        # tinh tau di tu luc co lenh chay da.
        tu = (tau.get(acid, {}).get("roll") or 1e12) - 1 if (CHO_E1 and acid in DI) else -1e12
        for i, (t, la, lo, alt) in enumerate(v):
            if t < tu:
                continue
            s, n = truc_35L(la, lo)
            if not (0 <= s <= _L and abs(n) <= 30 and alt < 35):
                continue
            gs = 0.0
            if i + 1 < len(v) and v[i + 1][0] > t:
                gs = hav_m((la, lo), v[i + 1][1:3]) / (v[i + 1][0] - t) / 0.514444
            tren.setdefault(int(t), []).append((acid, s, gs))
    hai = [t for t, ds in tren.items() if sum(1 for x in ds if x[2] > 5.0) > 1]
    ghi("B4", not hai, ("Khong co hai tau cung CHAY tren 35L (khong tinh tau di dang lan len vi tri cho tren 35L)"
                        if CHO_E1 else "Khong co hai tau cung CHAY tren 35L")
        + f": {'dat' if not hai else f'{len(hai)} giay, tu {min(hai)} s'}")

    # ---- B5: lech tim 35L trong pha chay tren duong CHC
    cua_so = {}
    for acid, a in tau.items():
        if acid in DEN:
            cua_so[acid] = (0.0, a.get("lnav_off", 1e9))
        elif a.get("roll") is not None:
            cua_so[acid] = (a["roll"], 1e9)
    lech = []
    for acid, v in vet.items():
        t0, t1 = cua_so.get(acid, (1e9, -1e9))
        for t, la, lo, alt in v:
            s, n = truc_35L(la, lo)
            if alt < 10 and 0 <= s <= _L and t0 <= t <= t1:
                lech.append((acid, abs(n)))
    mx = max(lech, key=lambda x: x[1], default=("", 0.0))
    ghi("B5", mx[1] <= 30.0, f"Lech tim 35L lon nhat khi chay tren duong CHC: {mx[1]:.1f} m ({mx[0]}) [+/- 30 m]")

    # ---- B6: thoi gian chiem dung 35L cua tau den
    occ = {}
    for acid in DEN:
        tt = [t for t, la, lo, alt in vet.get(acid, []) if 0 <= truc_35L(la, lo)[0] <= _L
              and abs(truc_35L(la, lo)[1]) <= 30 and alt < 35]
        if tt:
            occ[acid] = max(tt) - min(tt)
    ghi("B6", len(occ) == len(DEN) and all(x <= 120 for x in occ.values()),
        f"Chiem dung 35L cua tau den: {min(occ.values()):.0f}-{max(occ.values()):.0f} s (12 tau, nguong 120 s)")

    # ---- B7: ben 26 (so lieu)
    ben26 = (RULES["tau_di"]["ben_do_xuat_phat"]["lat"], RULES["tau_di"]["ben_do_xuat_phat"]["lon"])
    gb = {}
    for acid, v in vet.items():
        for t, la, lo, alt in v:
            if alt < 10 and hav_m((la, lo), ben26) < 100:
                gb.setdefault(acid, set()).add(int(t))
    chung = [(a, b, len(gb[a] & gb[b])) for i, a in enumerate(sorted(gb)) for b in sorted(gb)[i + 1:] if gb[a] & gb[b]]
    ghi("B7", None, f"Ben 26 (SO LIEU): {len(chung)} cap tau cung trong 100 m quanh ben, tong {sum(c[2] for c in chung)} s"
        + (": " + ", ".join(f"{a}-{b} {n} s" for a, b, n in chung) if chung else "")
        + ". Tau den bi xoa 30 s sau khi toi ben nen khong phan anh nang luc bai do.")

    # ---- moc do tren quy dao
    MOC = RULES["dieu_kien_chuyen_pha"]["B_tau_di_duoc_phep_chay_da"]["moc_thoat_ly"]

    def t_vuot_moc(acid):
        # CHI xet tu luc cham banh. Tau den nay bay ca STAR tu IAF, nen tren
        # khong khoang cach toi moc co the TANG (vd CAHEO 2K bay xuong phia nam
        # qua san bay roi moi quay lai) -- ban dau xet ca quy dao va bao sai
        # +853 s vi bat nham doan bay ra xa moc o FL150.
        v0 = vet[acid]
        k = next((i for i, (t, la, lo, alt) in enumerate(v0)
                  if alt < 50 and hav_m((la, lo), NGUONG_35L) < 3000), len(v0))
        v = v0[k:]
        if not v:
            return None, None
        loi = min(MOC, key=lambda g: min(hav_m(x[1:3], (MOC[g]["lat"], MOC[g]["lon"])) for x in v))
        p = (MOC[loi]["lat"], MOC[loi]["lon"])
        # Tu diem GAN MOC NHAT (khong phai cuc tieu cuc bo dau tien: tau lan
        # doc tim 35L toi diem re thi khoang cach giam roi tang nhe vai met).
        k_gan = min(range(len(v)), key=lambda k: hav_m(v[k][1:3], p))
        for t, la, lo, _a in v[k_gan:]:
            if hav_m((la, lo), p) > than(acid):
                return t, loi
        return None, loi

    def t_qua_nguong(acid):
        for t, la, lo, alt in vet[acid]:
            s, n = truc_35L(la, lo)
            if s >= 0 and abs(n) < 300 and alt < 500:
                return t
        return None

    def t_bat_dau_chay(acid):
        """Lan dau tau di roi vi tri lineup qua 30 m doc tim, sau lenh chay da."""
        r = tau[acid]["roll"]
        s0 = None
        for t, la, lo, alt in vet[acid]:
            if t < r - 1:
                continue
            s, _n = truc_35L(la, lo)
            if s0 is None:
                s0 = s
            elif s - s0 > 30:
                return t
        return None

    def t_qua_het_CHC(acid):
        r = tau[acid]["roll"]
        for t, la, lo, alt in vet[acid]:
            if t >= r and truc_35L(la, lo)[0] >= _L:
                return t
        return None

    # ---- B8: chay da sau duoi tau den TRUOC NO trong bang vuot moc + 30 s
    bao = []
    for i, r in enumerate(LICH):
        if r["loai_hd"] != "DEP" or i == 0 or LICH[i - 1]["loai_hd"] != "ARR":
            continue
        a = LICH[i - 1]["callsign"]
        tv, loi = t_vuot_moc(a)
        tc = t_bat_dau_chay(r["callsign"])
        if tv is not None and tc is not None:
            bao.append((r["callsign"], a, loi, tc - tv))
    # Bat dau chay = luc tau di da roi vi tri lineup 30 m (~5-6 s sau lenh
    # chay da). Quy trinh cho o E1: chay da DUNG +30 s -> chan tren 30 + 10 s.
    tren_s = TRE_S + 10 if CHO_E1 else 1e9
    ghi("B8", len(bao) == 12 and all(TRE_S - 2 <= x[3] <= tren_s for x in bao),
        f"Chay da sau khi DUOI tau den truoc vuot moc thoat ly {TRE_S:.0f} s"
        + (f" (do luc tau di da chay 30 m: {TRE_S - 2:.0f}-{tren_s:.0f} s)" if CHO_E1 else " tro len")
        + f": {len(bao)} cap, {min(x[3] for x in bao):+.0f}..{max(x[3] for x in bao):+.0f} s "
        f"(nho nhat {min(bao, key=lambda x: x[3])[0]} sau {min(bao, key=lambda x: x[3])[1]})")

    # ---- B9: leo toi muc bay cuoi SID
    bao = []
    for a in DI:
        can = SID[VAI[a]["thu_tuc"]]["muc_bay_ket_thuc_SID_ft"]
        bao.append((a, VAI[a]["thu_tuc"], max((x[3] for x in vet.get(a, [])), default=0.0), can))
    thieu = [x for x in bao if x[2] < x[3] - 500]
    ghi("B9", not thieu, "Tau di leo toi muc bay cuoi SID (dung sai 500 ft): "
        + ("dat 14/14 (" + ", ".join(sorted({f'{s} {c:,.0f} ft' for _a, s, _m, c in bao})) + ")" if not thieu
           else "; ".join(f"{a} {s} chi {m:,.0f}/{c:,.0f} ft" for a, s, m, c in thieu)))

    # ---- B10: doi dau tren doan E + tuyen thuc te
    _dd = RULES["tuyen_lan_ra_thay_the_qua_D"]
    _de = _dd["dieu_kien_kich_hoat"]["doan_E_xet_doi_dau"]
    E_A, E_B = (_de["tu"]["lat"], _de["tu"]["lon"]), (_de["den"]["lat"], _de["den"]["lon"])
    DIEM_D = [(x["lat"], x["lon"]) for x in _dd["diem"] if x["ten"] in ("Nhap D", "D xuong nam", "Noi D sang E", "Nhap E phia nam E4")]
    NHAP_E = [(x["lat"], x["lon"]) for x in RULES["tuyen_lan_ra_mac_dinh_qua_E"]["diem"] if x["ten"] == "Nhap E"][0]
    eax, eay = xy(*E_A)
    ebx, eby = xy(*E_B)
    edx, edy = ebx - eax, eby - eay
    el = math.hypot(edx, edy)

    def tren_E(la, lo):
        px, py = xy(la, lo)
        doc = ((px - eax) * edx + (py - eay) * edy) / el
        if not (0 <= doc <= el):
            return None
        return doc if abs((px - eax) * edy - (py - eay) * edx) / el <= 25.0 else None

    def chieu(v, i):
        a = tren_E(*v[max(0, i - 1)][1:3])
        b = tren_E(*v[min(len(v) - 1, i + 1)][1:3])
        if a is None or b is None or abs(b - a) < 0.5:
            return 0
        return 1 if b > a else -1

    dd = []
    for d in DI:
        md = {int(x[0]): (k, x) for k, x in enumerate(vet.get(d, []))}
        for a in DEN:
            for k, y in enumerate(vet.get(a, [])):
                h = md.get(int(y[0]))
                if not h or y[3] > 10 or h[1][3] > 10:
                    continue
                if tren_E(*y[1:3]) is None or tren_E(*h[1][1:3]) is None:
                    continue
                if chieu(vet[d], h[0]) * chieu(vet[a], k) < 0:
                    dd.append((d, a, y[0]))
    tuyen = {}
    for d in DI:
        md = [x for x in vet.get(d, []) if x[3] <= 10]

        def gan(p):
            x = min(md, key=lambda s: hav_m(s[1:3], p))
            return hav_m(x[1:3], p), x[0]
        q = [gan(p) for p in DIEM_D]
        if all(k <= 15 for k, _ in q) and all(q[i][1] < q[i + 1][1] for i in range(3)):
            tuyen[d] = "D"
        elif gan(NHAP_E)[0] <= 15:
            tuyen[d] = "E"
        else:
            tuyen[d] = None
    ghi("B10", not dd and all(tuyen.values()),
        "Khong doi dau tren doan E: " + ("khong lan nao" if not dd else f"{len(dd)} giay ({dd[0]})")
        + f"; tuyen do tren quy dao: E {sum(1 for v in tuyen.values() if v == 'E')}, "
        f"D {sum(1 for v in tuyen.values() if v == 'D')} {[d for d, v in tuyen.items() if v == 'D']}"
        + ("" if all(tuyen.values()) else f", KHONG KHOP {[d for d, v in tuyen.items() if not v]}"))

    # ---- B12: gian cach 5 phut tai CADAS (thoi diem gan CADAS nhat)
    qua = {}
    for a in DEN:
        x = min(vet.get(a, [(0, 0, 0, 0)]), key=lambda s: hav_m(s[1:3], CADAS))
        qua[a] = (x[0], hav_m(x[1:3], CADAS))
    kc = [(DEN[i], DEN[i + 1], qua[DEN[i + 1]][0] - qua[DEN[i]][0]) for i in range(len(DEN) - 1)]
    xa = max(kc, key=lambda x: abs(x[2] - GIAN_ARR))
    ghi("B12", all(abs(x[2] - GIAN_ARR) <= DS_ARR for x in kc),
        f"Gian cach tai CADAS (11 khoang): {min(x[2] for x in kc):.0f}-{max(x[2] for x in kc):.0f} s, lech nhat "
        f"{xa[0]}->{xa[1]} {xa[2]:.0f} s (yeu cau {GIAN_ARR} +/- {DS_ARR} s); bay qua CADAS cach diem "
        f"{min(q[1] for q in qua.values()):.0f}-{max(q[1] for q in qua.values()):.0f} m")

    # ---- B13: thu tu tren 35L dung thu tu bang
    moc = []
    for r in LICH:
        t = t_qua_nguong(r["callsign"]) if r["loai_hd"] == "ARR" else t_bat_dau_chay(r["callsign"])
        moc.append((t if t is not None else 1e12, r["stt"], r["callsign"]))
    thu_tu = [x[1] for x in sorted(moc)]
    ghi("B13", thu_tu == [r["stt"] for r in LICH],
        "Thu tu su dung 35L (qua nguong / bat dau chay da) dung thu tu 26 dong cua bang: "
        + ("dat" if thu_tu == [r["stt"] for r in LICH] else f"SAI {thu_tu}"))

    # ---- B14: gian cach cat canh do trong mo phong
    rc = [(a, t_bat_dau_chay(a)) for a in DI]
    kc_tat_ca = [(rc[i][0], rc[i + 1][0], rc[i + 1][1] - rc[i][1]) for i in range(len(rc) - 1)]
    if CHO_E1:
        lien = {(LICH[i]["callsign"], LICH[i + 1]["callsign"]) for i in range(len(LICH) - 1)
                if LICH[i]["loai_hd"] == "DEP" and LICH[i + 1]["loai_hd"] == "DEP"}
        kc = [x for x in kc_tat_ca if (x[0], x[1]) in lien]
    else:
        kc = kc_tat_ca
    ghi("B14", bool(kc) and all(abs(x[2] - GIAN_DEP) <= 2 for x in kc),
        f"Gian cach bat dau chay da do trong mo phong ({len(kc)} khoang"
        + (" DI-DI lien tiep" if CHO_E1 else "") + f"): {min(x[2] for x in kc):.0f}-{max(x[2] for x in kc):.0f} s "
        f"(yeu cau {GIAN_DEP} s, dung sai 2 s = do phan giai mau 1 s)"
        + (f"; moi khoang (ke ca khi co tau den xen giua, chay da theo tau den): "
           f"{min(x[2] for x in kc_tat_ca):.0f}-{max(x[2] for x in kc_tat_ca):.0f} s" if CHO_E1 else ""))

    # ---- B20: quy trinh cho o E1 (nguoi dung 2026-12-06)
    if CHO_E1:
        b20(tau, vet, t_qua_nguong)

    # ---- B15: tau di qua het 35L truoc khi tau den sau no qua nguong
    du = []
    for i, r in enumerate(LICH[:-1]):
        if r["loai_hd"] == "DEP" and LICH[i + 1]["loai_hd"] == "ARR":
            h, q = t_qua_het_CHC(r["callsign"]), t_qua_nguong(LICH[i + 1]["callsign"])
            if h is not None and q is not None:
                du.append((r["callsign"], LICH[i + 1]["callsign"], q - h))
    ghi("B15", len(du) == 11 and all(x[2] > 0 for x in du),
        f"Tau di qua het 35L truoc khi tau den sau qua nguong: {len(du)} cap, du tru nho nhat "
        f"{min(x[2] for x in du):.0f} s ({min(du, key=lambda x: x[2])[0]} truoc {min(du, key=lambda x: x[2])[1]})")

    # ---- B16: phan cach tren khong
    PH = RULES["phan_cach_tren_khong"]
    theo_t = {}
    for acid, v in vet.items():
        for t, la, lo, alt in v:
            if alt > PH["chi_ap_khi_ca_hai_tau_cao_hon_ft"]:
                theo_t.setdefault(int(t), []).append((acid, la, lo, alt))
    vp, gan_nhat = [], (1e9, None)
    for t, ds in theo_t.items():
        for i in range(len(ds)):
            for j in range(i + 1, len(ds)):
                dh = hav_m(ds[i][1:3], ds[j][1:3]) / NM
                dv = abs(ds[i][3] - ds[j][3])
                if dv < PH["toi_thieu_dung_ft"]:
                    if dh < gan_nhat[0]:
                        gan_nhat = (dh, (ds[i][0], ds[j][0], t, round(dv)))
                    if dh < PH["toi_thieu_ngang_NM"]:
                        vp.append((ds[i][0], ds[j][0], t, dh, dv))
    ghi("B16", not vp, f"Phan cach tren khong (>= {PH['toi_thieu_ngang_NM']} NM hoac >= {PH['toi_thieu_dung_ft']} ft, "
        f"ca hai tau tren {PH['chi_ap_khi_ca_hai_tau_cao_hon_ft']} ft): "
        + ("dat" if not vp else f"{len(vp)} giay vi pham, vd {vp[0][0]}-{vp[0][1]} luc {vp[0][2]} s cach {vp[0][3]:.2f} NM / {vp[0][4]:.0f} ft")
        + (f"; gan nhat khi chua du phan cach dung: {gan_nhat[0]:.1f} NM {gan_nhat[1]}" if gan_nhat[1] else ""))

    # ---- B17: tau den bay theo STAR (qua gan tung diem, dung thu tu)
    loi, xa = [], (0.0, "")
    for a in DEN:
        toan_bo = STAR[VAI[a]["thu_tuc"]]["diem"]
        i_c = next(k for k, q in enumerate(toan_bo) if q["ten"] == "CADAS")
        i_tiep = i_c if a == DEN[0] else chieu_STAR(tau[a]["cre"], toan_bo)[0]
        diem = [p for p in toan_bo[i_tiep:] if p["ten"] not in ("KALET", "NB2", "DN351", "RW35L")]
        v = vet.get(a, [])
        tg = []
        for p in diem:
            x = min(v, key=lambda s: hav_m(s[1:3], (p["lat"], p["lon"])))
            d = hav_m(x[1:3], (p["lat"], p["lon"])) / NM
            tg.append(x[0])
            if d > xa[0]:
                xa = (d, f"{a} tai {p['ten']}")
            if d > 2.0:
                loi.append(f"{a} cach {p['ten']} {d:.1f} NM")
        if any(tg[i] > tg[i + 1] for i in range(len(tg) - 1)):
            loi.append(f"{a} sai thu tu diem")
    ghi("B17", not loi, f"Tau den bay theo STAR (moi diem tu noi xuat hien toi TAMLA trong 2 NM, dung thu tu): "
        + (f"dat {len(DEN)}/{len(DEN)}, xa nhat {xa[0]:.2f} NM ({xa[1]})" if not loi else "; ".join(loi[:6])))

    # ---- B19: thoi diem xuat hien (do tren mo phong, doc lap voi .plan.json)
    #   tau dau tien: xuat hien tai CADAS -> qua CADAS ngay (<= 2 s);
    #   tau thu k: xuat hien DUNG LUC tau k-1 qua CADAS (+/- dung sai), va bay
    #   tu noi xuat hien toi CADAS mat dung GIAN_ARR (+/- dung sai).
    loi, chi_tiet = [], []
    xh = {a: vet[a][0][0] for a in DEN if vet.get(a)}
    if DEN[0] in xh and qua[DEN[0]][0] - xh[DEN[0]] > 2.0:
        loi.append(f"{DEN[0]} xuat hien {qua[DEN[0]][0] - xh[DEN[0]]:.0f} s truoc khi qua CADAS")
    lech_xh, lech_bay = [], []
    for p, a in zip(DEN, DEN[1:]):
        if a not in xh:
            loi.append(f"{a} khong xuat hien")
            continue
        d1 = xh[a] - qua[p][0]
        d2 = qua[a][0] - xh[a]
        lech_xh.append((d1, a))
        lech_bay.append((d2, a))
        if abs(d1) > DS_ARR:
            loi.append(f"{a} xuat hien lech {d1:+.0f} s so voi luc {p} qua CADAS")
        if abs(d2 - GIAN_ARR) > DS_ARR:
            loi.append(f"{a} bay tu noi xuat hien toi CADAS {d2:.0f} s (yeu cau {GIAN_ARR})")
    ghi("B19", not loi,
        f"Noi/luc xuat hien: {DEN[0]} xuat hien va qua CADAS cach {qua[DEN[0]][0] - xh.get(DEN[0], 0):.0f} s; "
        f"tau sau xuat hien so voi luc tau truoc qua CADAS {min(x[0] for x in lech_xh):+.0f}..{max(x[0] for x in lech_xh):+.0f} s, "
        f"bay toi CADAS {min(x[0] for x in lech_bay):.0f}-{max(x[0] for x in lech_bay):.0f} s "
        f"(yeu cau {GIAN_ARR} +/- {DS_ARR} s)" + ("" if not loi else " -- " + "; ".join(loi[:5])))

    # ---- B18: phan cach ha canh lien tiep khi tau truoc cham banh
    td = {}
    for a in DEN:
        for t, la, lo, alt in vet.get(a, []):
            if alt < 50 and hav_m((la, lo), NGUONG_35L) < 3000:
                td[a] = t
                break
    kc = []
    for a, b in zip(DEN, DEN[1:]):
        x = next((s for s in vet.get(b, []) if int(s[0]) == int(td[a])), None)
        if x:
            kc.append((a, b, hav_m(x[1:3], NGUONG_35L) / NM))
    MIN_NM = RULES["phan_cach_ha_canh_lien_tiep"]["MEDIUM_sau_MEDIUM_NM"]
    ghi("B18", bool(kc) and all(x[2] >= MIN_NM for x in kc),
        f"Ha canh lien tiep: khi tau truoc cham banh, tau sau con cach nguong {min(x[2] for x in kc):.1f}-"
        f"{max(x[2] for x in kc):.1f} NM (toi thieu MEDIUM sau MEDIUM {MIN_NM} NM, MANOP)")


def b20(tau, vet, t_qua_nguong):
    """Tau di: dung tai diem cho trong quy_trinh_tau_di (diem cho 35R tren E1), roi E1 khi tau den truoc vuot them, KHONG dung
    o diem cho 35L tren G1, dung cho tren 35L roi moi chay da."""
    E1 = (QT["diem_cho"]["lat"], QT["diem_cho"]["lon"])
    _g1 = [x for x in RULES["tuyen_tu_diem_cho_len_duong_CHC"]["diem"] if x["ten"] == "Diem cho 35L tren G1"][0]
    CHO_G1 = (_g1["lat"], _g1["lon"])
    loi, bao = [], []
    for i, r in enumerate(LICH):
        if r["loai_hd"] != "DEP":
            continue
        d = r["callsign"]
        v = [x for x in vet.get(d, []) if x[3] < 10]
        roll = tau[d]["roll"]
        dung = []          # (t, lat, lon) cac giay tau dung yen truoc chay da
        for k in range(len(v) - 1):
            t, la, lo, _a = v[k]
            if t < roll - 1 and hav_m((la, lo), v[k + 1][1:3]) / max(v[k + 1][0] - t, 1e-6) < 1.0:
                dung.append((t, la, lo))
        o_E1 = [t for t, la, lo in dung if hav_m((la, lo), E1) <= 15.0]
        o_G1 = [t for t, la, lo in dung if hav_m((la, lo), CHO_G1) <= 20.0]
        o_35L = [t for t, la, lo in dung
                 if 0 <= truc_35L(la, lo)[0] <= _L and abs(truc_35L(la, lo)[1]) <= 10.0]
        if not o_E1:
            loi.append(f"{d} khong dung cho tai diem cho 35R tren E1")
            continue
        if o_G1:
            loi.append(f"{d} dung o diem cho 35L tren G1 {len(o_G1)} s")
        if not o_35L:
            loi.append(f"{d} khong dung cho tren 35L truoc chay da")
        if i > 0 and LICH[i - 1]["loai_hd"] == "ARR":
            a = LICH[i - 1]["callsign"]
            tq = t_qua_nguong(a)
            roi = max(o_E1) + 1
            if tq is not None:
                bao.append((d, a, roi - tq))
                if roi < tq - 2:
                    loi.append(f"{d} roi diem cho truoc khi {a} vuot them ({roi - tq:+.0f} s)")
    ghi("B20", not loi,
        "Quy trinh cho o E1: tau di dung cho tai diem cho 35R tren E1, roi diem cho khi tau den vuot them, KHONG dung o diem "
        "cho 35L tren G1, dung cho tren 35L roi moi chay da: "
        + (f"dat {len(DI)}/{len(DI)}" if not loi else "; ".join(loi[:6]))
        + (f"; roi diem cho so voi luc tau den truoc vuot them {min(x[2] for x in bao):+.0f}..{max(x[2] for x in bao):+.0f} s"
           if bao else ""))


def main():
    if not SCN.exists():
        raise SystemExit(f"Chua co {SCN.name}")
    tau = phan_tich()
    print(f"=== KIEM CHUNG {TEN} ===\nTep: {SCN.name} ({SCN.stat().st_size:,} byte), {len(tau)} tau bay\n")
    nhom_A(tau)
    if "--static" not in sys.argv:
        nhom_B(tau)
    for ma, dat, mo_ta in KQ:
        nhan = "DAT   " if dat is True else ("KHONG " if dat is False else "SO LIEU")
        print(f"[{nhan}] {ma:4s} {mo_ta}")
    n1 = sum(1 for _, d, _ in KQ if d is True)
    n0 = sum(1 for _, d, _ in KQ if d is False)
    print(f"\n{len(KQ)} muc: {n1} DAT, {n0} KHONG DAT, {len(KQ) - n1 - n0} muc so lieu")
    sys.exit(1 if n0 else 0)


if __name__ == "__main__":
    main()
