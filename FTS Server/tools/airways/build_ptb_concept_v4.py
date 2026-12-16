"""Dung GeoJSON phuong thuc bay tu BANG MA HOA PTB (ARINC 424) cua Concept V4.

Nguon  : "FTS Data/Bang ma hoa PTB/{VVLT,VVTS}/*.docx" + "Full Wpts List.xlsx"
Dich   : WebATM/static/data/vatm_kmz/procedures_by_airport/vatm_procedures_{VVLTPTB,VVTSPTB}.geojson
         + bo sung 2 khoa vao procedures_index.json

Bo du lieu nay duoc them SONG SONG; cac khoa VVLT/VVTS cu giu nguyen khong doi.
Dung khoa khong dau gach ("VVLTPTB") vi ProcedurePerfPopup loc layer bang
regex ^vatm-kmz-proc-[a-z0-9]+-line$ -- dau gach se lam popup ngung hoat dong.

Nguyen tac: KHONG bia du lieu. Moi toa do deu truy duoc ve bang ma hoa hoac
WAYPOINT LIST. Leg nao khong du tham so de dung hinh hoc thi ghi vao
`canh_bao` cua bao cao, khong doan.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import math
import os
import re
import shutil
import sys

sys.stdout.reconfigure(encoding="utf-8")

# WGS-84. Da kiem chung: cu ly geodesic Vincenty trung KHOP TUYET DOI (2 chu
# so thap phan) voi cot Distance cua bang ma hoa, trong khi cong thuc mat cau
# lech toi 0.32 NM tren leg dai -- nen bat buoc dung ellipsoid o day.
WGS84_A = 6378137.0
WGS84_F = 1 / 298.257223563
WGS84_B = (1 - WGS84_F) * WGS84_A
NM = 1852.0
FT = 0.3048
G = 9.80665

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
KMZ_DIR = os.path.join(REPO, "WebATM", "static", "data", "vatm_kmz")
PROC_DIR = os.path.join(KMZ_DIR, "procedures_by_airport")
INDEX_PATH = os.path.join(KMZ_DIR, "procedures_index.json")
BACKUP_DIR = os.path.join(KMZ_DIR, "_backup_procedures_kml_rebuild")

SUFFIX = "PTB"          # VVLT -> VVLTPTB
ARC_STEP_DEG = 5.0      # buoc ve cung tron vong cho
DENSIFY_NM = 10.0       # chia nho leg thang de duong cong dung tren ban do

# Dau doi dien cua tung duong CHC -- chi dung cho leg CA (khong co cu ly
# de suy nguoc). Leg CF luon tu suy nguoc tu chinh bang ma hoa.
DER_OF = {
    "05L": "RW23R", "05R": "RW23L", "23L": "RW05R", "23R": "RW05L",
    "07L": "RW25R", "07R": "RW25L", "25L": "RW07R", "25R": "RW07L",
}

canh_bao: list[str] = []


# ----------------------------------------------------------------- hinh hoc
def dest(lat, lon, brg_deg, dist_m):
    """Vincenty thuan: diem den tu (lat, lon) theo phuong vi va cu ly."""
    a, f, b = WGS84_A, WGS84_F, WGS84_B
    al1 = math.radians(brg_deg)
    sa1, ca1 = math.sin(al1), math.cos(al1)
    tU1 = (1 - f) * math.tan(math.radians(lat))
    cU1 = 1 / math.sqrt(1 + tU1 * tU1)
    sU1 = tU1 * cU1
    sig1 = math.atan2(tU1, ca1)
    sa = cU1 * sa1
    c2a = 1 - sa * sa
    u2 = c2a * (a * a - b * b) / (b * b)
    A = 1 + u2 / 16384 * (4096 + u2 * (-768 + u2 * (320 - 175 * u2)))
    B = u2 / 1024 * (256 + u2 * (-128 + u2 * (74 - 47 * u2)))
    sig = dist_m / (b * A)
    for _ in range(200):
        c2sm = math.cos(2 * sig1 + sig)
        ss, cs = math.sin(sig), math.cos(sig)
        dsig = B * ss * (c2sm + B / 4 * (cs * (-1 + 2 * c2sm ** 2)
                         - B / 6 * c2sm * (-3 + 4 * ss ** 2) * (-3 + 4 * c2sm ** 2)))
        new = dist_m / (b * A) + dsig
        if abs(new - sig) < 1e-12:
            sig = new
            break
        sig = new
    c2sm = math.cos(2 * sig1 + sig)
    ss, cs = math.sin(sig), math.cos(sig)
    tmp = sU1 * ss - cU1 * cs * ca1
    p2 = math.atan2(sU1 * cs + cU1 * ss * ca1,
                    (1 - f) * math.sqrt(sa * sa + tmp * tmp))
    lam = math.atan2(ss * sa1, cU1 * cs - sU1 * ss * ca1)
    C = f / 16 * c2a * (4 + f * (4 - 3 * c2a))
    L = lam - (1 - C) * f * sa * (sig + C * ss * (c2sm + C * cs * (-1 + 2 * c2sm ** 2)))
    return math.degrees(p2), (lon + math.degrees(L) + 540) % 360 - 180


def _vincenty_inverse(a1, o1, a2, o2):
    """Tra ve (cu ly m, phuong vi dau do). Dung cho densify va kiem tra."""
    a, f, b = WGS84_A, WGS84_F, WGS84_B
    L = math.radians(o2 - o1)
    U1 = math.atan((1 - f) * math.tan(math.radians(a1)))
    U2 = math.atan((1 - f) * math.tan(math.radians(a2)))
    sU1, cU1, sU2, cU2 = math.sin(U1), math.cos(U1), math.sin(U2), math.cos(U2)
    lam = L
    ss = cs = sig = sa = c2a = c2sm = 0.0
    for _ in range(200):
        sl, cl = math.sin(lam), math.cos(lam)
        ss = math.sqrt((cU2 * sl) ** 2 + (cU1 * sU2 - sU1 * cU2 * cl) ** 2)
        if ss == 0:
            return 0.0, 0.0
        cs = sU1 * sU2 + cU1 * cU2 * cl
        sig = math.atan2(ss, cs)
        sa = cU1 * cU2 * sl / ss
        c2a = 1 - sa * sa
        c2sm = cs - 2 * sU1 * sU2 / c2a if c2a != 0 else 0.0
        C = f / 16 * c2a * (4 + f * (4 - 3 * c2a))
        prev = lam
        lam = L + (1 - C) * f * sa * (sig + C * ss * (c2sm + C * cs * (-1 + 2 * c2sm ** 2)))
        if abs(lam - prev) < 1e-12:
            break
    u2 = c2a * (a * a - b * b) / (b * b)
    A = 1 + u2 / 16384 * (4096 + u2 * (-768 + u2 * (320 - 175 * u2)))
    B = u2 / 1024 * (256 + u2 * (-128 + u2 * (74 - 47 * u2)))
    dsig = B * ss * (c2sm + B / 4 * (cs * (-1 + 2 * c2sm ** 2)
                     - B / 6 * c2sm * (-3 + 4 * ss ** 2) * (-3 + 4 * c2sm ** 2)))
    s = b * A * (sig - dsig)
    az = math.degrees(math.atan2(cU2 * math.sin(lam),
                                 cU1 * sU2 - sU1 * cU2 * math.cos(lam))) % 360
    return s, az


def haversine(a1, o1, a2, o2):
    return _vincenty_inverse(a1, o1, a2, o2)[0]


def bearing(a1, o1, a2, o2):
    return _vincenty_inverse(a1, o1, a2, o2)[1]


def densify(a1, o1, z1, a2, o2, z2):
    """Chia leg thang thanh nhieu diem de ve dung vong cung lon tren ban do."""
    d = haversine(a1, o1, a2, o2)
    n = max(1, int(d / (DENSIFY_NM * NM)))
    brg = bearing(a1, o1, a2, o2)
    pts = []
    for i in range(1, n + 1):
        f = i / n
        la, lo = dest(a1, o1, brg, d * f) if i < n else (a2, o2)
        pts.append([round(lo, 8), round(la, 8), round((z1 + (z2 - z1) * f), 1)])
    return pts


def holding_radius_nm(speed_kt):
    """Ban kinh vong cho: lay gia tri LON hon giua rate-1 va goc nghieng 25 do
    (Doc 8168: toc do quay 3 do/s HOAC nghieng 25 do, chon cai cho toc do quay
    nho hon -- tuc ban kinh lon hon)."""
    v = speed_kt * NM / 3600.0                      # m/s
    r_rate1 = speed_kt / (60 * math.pi)             # NM
    r_bank = (v * v) / (G * math.tan(math.radians(25))) / NM
    return max(r_rate1, r_bank)


def racetrack(lat, lon, inbound_true, turn, leg_min, speed_kt, alt_m):
    """Sinh vong cho chuan: vao fix theo inbound_true, quay 180, bay ra, quay ve.

    Tra ve danh sach toa do khep kin bat dau va ket thuc tai fix.
    """
    sgn = 1.0 if (turn or "R").upper().startswith("R") else -1.0
    r = holding_radius_nm(speed_kt) * NM
    leg = speed_kt * (leg_min / 60.0) * NM
    out_dir = (inbound_true + 180) % 360
    perp = (inbound_true + 90 * sgn) % 360          # ben phai huong bay vao

    pts = [(lat, lon)]
    # Cung 1: quay 180 quanh tam cach fix r ve phia `perp`
    c1 = dest(lat, lon, perp, r)
    b0 = bearing(c1[0], c1[1], lat, lon)
    steps = int(180 / ARC_STEP_DEG)
    for i in range(1, steps + 1):
        pts.append(dest(c1[0], c1[1], (b0 + sgn * 180 * i / steps) % 360, r))
    p1 = pts[-1]
    # Doan ra
    p2 = dest(p1[0], p1[1], out_dir, leg)
    pts.append(p2)
    # Cung 2
    c2 = dest(p2[0], p2[1], (out_dir + 90 * sgn) % 360, r)
    b2 = bearing(c2[0], c2[1], p2[0], p2[1])
    for i in range(1, steps + 1):
        pts.append(dest(c2[0], c2[1], (b2 + sgn * 180 * i / steps) % 360, r))
    pts.append((lat, lon))                           # doan vao, ve fix
    return [[round(o, 8), round(a, 8), round(alt_m, 1)] for a, o in pts]


# ------------------------------------------------------------- cao do / toc do
def alt_to_m(alt):
    """Chon mot cao do dai dien (met) tu rang buoc de gan vao toa do Z."""
    if not alt:
        return None
    for k in ("at", "min", "max"):
        if k in alt:
            return alt[k] * FT
    return None


def speed_of(leg, default=230):
    s = leg.get("speed") or {}
    return s.get("max") or default


# ---------------------------------------------------------------- dung track
class Builder:
    def __init__(self, wpts):
        self.wp = wpts

    def fix(self, name):
        c = self.wp.get(name)
        return (c[1], c[0]) if c else None

    def section_points(self, proc, sec, rwy_hint):
        """Tra ve [(lat, lon, alt_m, leg)] cho mot section; None neu bo qua."""
        pts = []
        cur = None          # (lat, lon)
        cur_z = 0.0
        legs = sec["legs"]

        for i, leg in enumerate(legs):
            path, name = leg["path"], leg["wpt"]
            z = alt_to_m(leg.get("alt"))
            if z is None:
                z = cur_z

            if path in ("IF", "TF", "DF", "CF"):
                f = self.fix(name) if name else None
                if f is None:
                    canh_bao.append(f"{proc['icao']}/{proc['ten']}/{sec['ten']}: leg {path} thieu toa do '{name}'")
                    continue

                if path == "IF":
                    cur, cur_z = f, z
                    pts.append((f[0], f[1], z, leg))
                    continue

                if cur is None:
                    if path == "CF" and leg["course_true"] is not None and leg["dist_nm"]:
                        # Suy nguoc diem dau tu chinh bang ma hoa (fix + nguoc
                        # huong + cu ly). Khong can gia dinh vi tri DER.
                        back = (leg["course_true"] + 180) % 360
                        cur = dest(f[0], f[1], back, leg["dist_nm"] * NM)
                        cur_z = 0.0
                        pts.append((cur[0], cur[1], 0.0, {"path": "ORIGIN", "wpt": None}))
                    elif rwy_hint and DER_OF.get(rwy_hint) in self.wp:
                        d = self.fix(DER_OF[rwy_hint])
                        cur, cur_z = d, 0.0
                        pts.append((d[0], d[1], 0.0, {"path": "ORIGIN", "wpt": DER_OF[rwy_hint]}))
                    else:
                        cur, cur_z = f, z
                        pts.append((f[0], f[1], z, leg))
                        continue

                pts.append((f[0], f[1], z, leg))
                cur, cur_z = f, z
                continue

            if path == "CA":
                # Bay theo huong den mot cao do: bang ma hoa khong cho cu ly
                # => khong dung duoc doan rieng. Ghi nhan va noi thang sang
                # leg sau (thuong la DF toi fix dau tien).
                if cur is None and rwy_hint and DER_OF.get(rwy_hint) in self.wp:
                    d = self.fix(DER_OF[rwy_hint])
                    cur, cur_z = d, 0.0
                    pts.append((d[0], d[1], 0.0, {"path": "ORIGIN", "wpt": DER_OF[rwy_hint]}))
                canh_bao.append(
                    f"{proc['icao']}/{proc['ten']}/{sec['ten']}: leg CA (-> {leg['alt']['raw'] if leg.get('alt') else '?'}) "
                    f"khong co cu ly trong bang; ve thang tu DER sang fix ke tiep")
                continue

            if path == "HM":
                f = self.fix(name)
                if f is None:
                    canh_bao.append(f"{proc['icao']}/{proc['ten']}: HM thieu toa do '{name}'")
                    continue
                pts.append((f[0], f[1], z, leg))
                cur, cur_z = f, z
                continue

            canh_bao.append(f"{proc['icao']}/{proc['ten']}: chua ho tro path '{path}'")
        return pts


def rwy_from_section(ten):
    m = re.search(r"RWY\s*([0-9]{2}[LRC]?)", ten or "", re.I)
    return m.group(1).upper() if m else None


def build_airport(icao, data, wpts, out_icao):
    b = Builder(wpts)
    feats, index = [], {"SID": {}, "STAR": {}, "IAP": {}, "HOLDING": {}}
    counters = {}

    def add(kind, pname, coords, props):
        if len(coords) < 2:
            return
        counters[pname] = counters.get(pname, 0) + 1
        fid = f"{out_icao}_{kind}_{re.sub(r'[^A-Z0-9]+', '-', pname.upper()).strip('-')}_{counters[pname]:03d}"
        feats.append({
            "type": "Feature",
            "properties": {
                "id": fid, "name": props.get("name", pname),
                "procedure_name": pname, "procedure_type": kind,
                "airport_icao": out_icao, "folder_path": props.get("folder_path", ""),
                **{k: v for k, v in props.items() if k not in ("name", "folder_path")},
            },
            "geometry": {"type": "LineString", "coordinates": coords},
        })
        index[kind].setdefault(pname, []).append(fid)

    for proc in data["procedures"]:
        kind = proc["kind"]
        raw = proc["ten"] or ""
        if kind == "IAP":
            m = re.search(r"RNP_Z_\w+_(\w+)\.docx", proc["nguon"], re.I)
            pname = f"RNP Z RWY{m.group(1).upper()}" if m else proc["nguon"]
        else:
            pname = re.sub(r"\s+(DEPARTURE|ARRIVAL)$", "", raw).strip()

        common = [s for s in proc["sections"] if s["ten"].startswith("FROM ")]
        climbs = [s for s in proc["sections"] if "INITIAL CLIMB" in s["ten"]]
        others = [s for s in proc["sections"] if s not in common and s not in climbs]

        def emit(sec, rwy, seg_label):
            pts = b.section_points(proc, sec, rwy)
            if not pts:
                return
            coords, i = [], 0
            while i < len(pts):
                la, lo, z, leg = pts[i]
                if leg.get("path") == "HM":
                    if coords:
                        add(kind, pname, coords, {"segment": seg_label, "runway": rwy,
                                                  "nguon": proc["nguon"]})
                        coords = []
                    add(kind, pname,
                        racetrack(la, lo, leg["course_true"] or 0, leg.get("turn"),
                                  1.0, speed_of(leg), z),
                        {"segment": f"{seg_label} / HOLD {leg['wpt']}", "runway": rwy,
                         "la_vong_cho": True, "nguon": proc["nguon"]})
                    i += 1
                    continue
                if not coords:
                    coords.append([round(lo, 8), round(la, 8), round(z, 1)])
                else:
                    pa, po, pz = coords[-1][1], coords[-1][0], coords[-1][2]
                    coords += densify(pa, po, pz, la, lo, z)
                i += 1
            if coords:
                add(kind, pname, coords, {"segment": seg_label, "runway": rwy,
                                          "nguon": proc["nguon"]})

        if kind == "SID" and climbs:
            for c in climbs:
                rwy = rwy_from_section(c["ten"])
                emit(c, rwy, f"INITIAL CLIMB {rwy}")
            for c in common:
                emit(c, None, c["ten"])
        else:
            for s in proc["sections"]:
                lbl = s["ten"]
                if lbl.startswith("__BLOCK") or lbl == "MAIN":
                    first = next((l["wpt"] for l in s["legs"] if l["wpt"]), "?")
                    last = next((l["wpt"] for l in reversed(s["legs"]) if l["wpt"]), "?")
                    lbl = f"{first} -> {last}"
                emit(s, rwy_from_section(pname), lbl)

    # --- vong cho doc lap tu bang HOLDING PROCEDURES ---
    seen = set()
    for h in data["holdings"]:
        f = b.fix(h["fix"])
        if not f:
            canh_bao.append(f"{icao}: HOLDING thieu toa do '{h['fix']}'")
            continue
        alt = h.get("alt") or {}
        key = (h["fix"], alt.get("raw"), h.get("turn"))
        if key in seen:
            continue
        seen.add(key)
        z = alt_to_m(alt) or 0.0
        t = 1.5 if "1.5" in (h.get("time") or "") else 1.0
        nm = f"Holding {h['fix']}"
        add("HOLDING", nm,
            racetrack(f[0], f[1], h["course_true"] or 0, h.get("turn"), t,
                      speed_of(h), z),
            {"segment": alt.get("raw", ""), "huong_vong": h.get("turn"),
             "thoi_gian_phut": t, "nguon": "HOLDING PROCEDURES"})

    index = {k: v for k, v in index.items() if v}
    return {"type": "FeatureCollection", "features": feats}, index


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ptb_json", help="file JSON sinh boi parse_ptb.py")
    ap.add_argument("--apply", action="store_true", help="ghi vao WebATM/static (mac dinh chi thu)")
    ap.add_argument("--outdir", default=None)
    args = ap.parse_args()

    with open(args.ptb_json, encoding="utf-8") as f:
        src = json.load(f)
    wpts = src["waypoints"]
    outdir = args.outdir or PROC_DIR
    os.makedirs(outdir, exist_ok=True)

    produced = {}
    for icao, data in src["airports"].items():
        out_icao = icao + SUFFIX
        gj, idx = build_airport(icao, data, wpts, out_icao)
        path = os.path.join(outdir, f"vatm_procedures_{out_icao}.geojson")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(gj, f, ensure_ascii=False)
        produced[out_icao] = (path, gj, idx)
        n = {k: len(v) for k, v in idx.items()}
        try:
            shown = os.path.relpath(path, REPO)
        except ValueError:          # outdir nam o o dia khac
            shown = path
        print(f"{out_icao}: {len(gj['features'])} feature | {n} -> {shown}")

    if args.apply:
        stamp = _dt.datetime.now().strftime("%Y%m%d_%H%M%S")
        os.makedirs(BACKUP_DIR, exist_ok=True)
        shutil.copy2(INDEX_PATH, os.path.join(BACKUP_DIR, f"procedures_index.json.bak_ptb_v4_{stamp}"))
        with open(INDEX_PATH, encoding="utf-8") as f:
            index = json.load(f)
        for out_icao, (_, _, idx) in produced.items():
            index[out_icao] = idx
        with open(INDEX_PATH, "w", encoding="utf-8") as f:
            json.dump(index, f, ensure_ascii=False, indent=1)
        print(f"\nDa cap nhat {os.path.relpath(INDEX_PATH, REPO)} (backup: procedures_index.json.bak_ptb_v4_{stamp})")
        print("Khoa hien co:", ", ".join(sorted(index)))
    else:
        print("\n(thu nghiem - chua ghi procedures_index.json; them --apply de ap dung)")

    if canh_bao:
        print(f"\n--- CANH BAO ({len(canh_bao)}) ---")
        for w in sorted(set(canh_bao)):
            print("  *", w)


if __name__ == "__main__":
    main()
