"""Kiem chung DOC LAP kich ban VVDN-PTB-RNP-CUASO (Phase 6-7).

DOC LAP (Guide, nguyen tac 3): chi doc file quy tac, du lieu PTB chuan (JSON trong
FTS Server/data/ptb/base), geojson hien thi, tep .scn va plan.json (chi lay danh sach
tau -> PTB). KHONG import _gen_vvdn_ptb_rnp_cuaso.py, ptb_targets.py hay ptb_resolver.py:
chuoi fix, cua so rang buoc va muc tieu theo chinh sach (`rules['chinh_sach']`: bien co du
tru 300/500 ft, giam toc som mot chang, giu toc do) deu duoc tinh lai o day tu mo ta chu.

  A. Tinh  -- doc tep .scn, so voi chuoi fix / cua so tu tinh.
  B. Dong  -- CHAY MO PHONG THAT, do do cao va toc do tai TUNG FIX co rang buoc,
              so voi CA CUA SO (bien duoi, bien tren) cua AIP, khong chi muc tieu.

Chay:
    .venv\\Scripts\\python.exe -X utf8 "FTS Server/scenario/_verify_vvdn_ptb_rnp_cuaso.py" --static
    .venv\\Scripts\\python.exe -X utf8 "FTS Server/scenario/_verify_vvdn_ptb_rnp_cuaso.py"
"""
from __future__ import annotations

import json
import math
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FTS = HERE.parent
REPO = FTS.parent
sys.stdout.reconfigure(encoding="utf-8")

RULES = json.loads((HERE / "vvdn_ptb_rnp_cuaso_rules.json").read_text(encoding="utf-8"))
TEN = RULES["ten_kich_ban"]
GD = RULES["gia_dinh_kiem_chung"]
CS = RULES["chinh_sach"]["tham_so"]          # du_tru_ft, du_tru_bien_duoi_truoc_xuong_ft
TOL = GD["dung_sai_do"]
PLAN = json.loads((HERE / f"{TEN}.plan.json").read_text(encoding="utf-8"))
NM_M = 1852.0
FT_M = 0.3048
KT_MS = 0.514444
R_EARTH_M = 6371008.8

KET_QUA: list[dict] = []
CHI_TIET: dict[str, list] = {}


def ghi(ma: str, dat: bool, mo_ta: str) -> None:
    KET_QUA.append({"ma": ma, "dat": bool(dat), "mo_ta": mo_ta})
    print(f"[{'DAT' if dat else 'KHONG DAT'}] {ma}: {mo_ta}")


def hav_m(a, b) -> float:
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * R_EARTH_M * math.asin(math.sqrt(h))


def dich(a, brg_deg: float, d_m: float):
    la1, lo1, brg = math.radians(a[0]), math.radians(a[1]), math.radians(brg_deg)
    dr = d_m / R_EARTH_M
    la2 = math.asin(math.sin(la1) * math.cos(dr) + math.cos(la1) * math.sin(dr) * math.cos(brg))
    lo2 = lo1 + math.atan2(math.sin(brg) * math.sin(dr) * math.cos(la1), math.cos(dr) - math.sin(la1) * math.sin(la2))
    return math.degrees(la2), math.degrees(lo2)


# ------------------------------------------------------------ du lieu PTB (tu doc)
def doc_du_lieu() -> tuple[dict, dict]:
    lop = PLAN["lop"]
    if len(lop) != 1:
        raise SystemExit(f"Kich ban dung {len(lop)} lop du lieu; bo kiem chung nay chi doc 1 lop base: {lop}")
    if (FTS / "data/ptb/sup").exists():
        raise SystemExit("Co thu muc data/ptb/sup: can mo rong bo kiem chung de xep lop SUP")
    d = json.loads((FTS / "data/ptb/base" / lop[0] / f"{RULES['san_bay']}.json").read_text(encoding="utf-8"))
    g = json.loads((REPO / "WebATM/static/data/vatm_kmz/procedures_by_airport" /
                    f"vatm_procedures_{RULES['san_bay']}.geojson").read_text(encoding="utf-8-sig"))
    hien_thi: dict[str, tuple[float, float]] = {}
    for f in g["features"]:
        if f["geometry"]["type"] != "Point":
            continue
        ten = re.sub(r"^WP\s+", "", str(f["properties"].get("name", ""))).strip()
        lon, lat = f["geometry"]["coordinates"][:2]
        if ten and ten.upper() == ten and " " not in ten:
            hien_thi.setdefault(ten, (lat, lon))
    return d, hien_thi


def cua_so(leg: dict) -> dict | None:
    """Cua so AIP tai fix: (lower_ft, upper_ft) + toc do toi da. Tu doc, khong qua ptb_targets."""
    alt, spd = leg.get("alt"), leg.get("speed")
    if not alt and not spd:
        return None
    return {
        "alt_type": alt["type"] if alt else None,
        "lower_ft": alt.get("lower_ft") if alt else None,
        "upper_ft": alt.get("upper_ft") if alt else None,
        "alt_raw": alt.get("raw") if alt else None,
        "spd_type": spd["type"] if spd else None,
        "spd_kt": spd.get("kt") if spd else None,
        "spd_raw": spd.get("raw") if spd else None,
    }


def muc_tieu_theo_chinh_sach(cs: dict | None, huong: str) -> tuple[float | None, float | None]:
    """Tai hien DOC LAP phan tung-diem cua chinh sach 'bien co du tru' tu rules['chinh_sach'].do_cao
    (du tru chuan). Phan phu thuoc chuoi (500 ft truoc doan xuong, toc do) o `ap_chinh_sach_chuoi`."""
    if cs is None:
        return None, None
    du = CS["du_tru_ft"]
    lo, hi, t = cs["lower_ft"], cs["upper_ft"], cs["alt_type"]
    alt = None
    if t == "AT":
        alt = lo
    elif t == "AT_OR_ABOVE":
        alt = lo + du
    elif t == "AT_OR_BELOW":
        alt = hi - du
    elif t == "BETWEEN":
        alt = ((lo + du) if huong == "len" else (hi - du)) if hi - lo >= 2 * du else round((lo + hi) / 2)
    spd = cs["spd_kt"] if cs["spd_type"] in ("AT_OR_BELOW", "AT") else None
    return alt, spd


def ap_chinh_sach_chuoi(ra: list[dict], spd_xuat_hien: float | None) -> None:
    """Tai hien DOC LAP phan theo-chuoi cua chinh sach tu rules['chinh_sach'] (do_cao cau cuoi, toc_do)."""
    du2 = CS["du_tru_bien_duoi_truoc_xuong_ft"]
    for i, f in enumerate(ra):
        cs = f["cua_so"]
        if not cs or cs["alt_type"] != "AT_OR_ABOVE" or f["huong"] != "xuong":
            continue
        ke = next((x["muc_tieu_alt"] for x in ra[i + 1:] if x["muc_tieu_alt"] is not None), None)
        if ke is not None and ke < cs["lower_ft"]:
            f["muc_tieu_alt"] = cs["lower_ft"] + du2
    goc = [f["cua_so"]["spd_kt"] if f["cua_so"] else None for f in ra]
    giu = spd_xuat_hien
    for i, f in enumerate(ra):
        if goc[i] is not None:
            giu = goc[i]
        ke = goc[i + 1] if i + 1 < len(ra) else None
        f["muc_tieu_spd"] = giu if ke is None else (ke if giu is None else min(giu, ke))


def chuoi_fix(du_lieu: dict, hien_thi: dict, cb: dict) -> list[dict]:
    """Dung lai chuoi fix cua mot chuyen theo quy tac trong rules (noi_STAR_IAP)."""
    ptb = {p["id"]: p for p in du_lieu["procedures"]}
    wps = du_lieu["waypoints"]
    legs: list[tuple[dict, str]] = []
    p0 = ptb[cb["ptb"][0]]
    huong0 = "len" if p0["kind"] == "SID" else "xuong"
    if cb["loai"] == "SID":
        legs = [(lg, huong0) for s in p0["segments"] for lg in s["legs"]]
    else:
        if cb["loai"] == "STAR+IAP":
            legs = [(lg, "xuong") for s in p0["segments"] for lg in s["legs"]]
            iap, fix_vao = ptb[cb["ptb"][1]], legs[-1][0]["fix"]
        else:
            iap = p0
            fix_vao = next(s["legs"][0]["fix"] for s in iap["segments"] if s["legs"])
        seg_vao = next(s for s in iap["segments"] if s["legs"] and s["legs"][0]["fix"] == fix_vao)
        seg_mapt = next(s for s in iap["segments"] if any(lg.get("fix_role") == "MAPT" for lg in s["legs"]))
        l_iap = list(seg_vao["legs"])
        if seg_vao is not seg_mapt:
            lm = seg_mapt["legs"]
            l_iap += lm[1:] if lm[0]["fix"] == l_iap[-1]["fix"] else lm
        i_mapt = next(i for i, lg in enumerate(l_iap) if lg.get("fix_role") == "MAPT")
        l_iap = l_iap[: i_mapt + 1]
        if cb["loai"] == "STAR+IAP":
            l_iap = l_iap[1:]           # fix noi: giu rang buoc cua STAR
        legs += [(lg, "xuong") for lg in l_iap]
    ra = []
    for lg, huong in legs:
        fix = lg.get("fix")
        if lg["path_terminator"] == "HM":
            continue
        if fix in wps:
            lat, lon, nguon = wps[fix]["lat"], wps[fix]["lon"], "AIP"
        elif fix in hien_thi:
            (lat, lon), nguon = hien_thi[fix], "hien_thi"
        else:
            continue
        cs = cua_so(lg)
        alt_mt, spd_mt = muc_tieu_theo_chinh_sach(cs, huong)
        ra.append({"ten": fix, "lat": lat, "lon": lon, "nguon": nguon, "flyover": bool(lg.get("flyover")),
                   "fix_role": lg.get("fix_role"), "cua_so": cs, "muc_tieu_alt": alt_mt, "muc_tieu_spd": spd_mt,
                   "huong": huong})
    spd0 = None if cb["loai"] == "SID" else (GD["STAR"] if cb["loai"] == "STAR+IAP" else GD["IAP_doc_lap"])["toc_do_xuat_hien_kt"]
    ap_chinh_sach_chuoi(ra, spd0)       # ap dung TRUOC khi bo fix dau: rang buoc tai fix xuat hien (IAF) van duoc giu
    if cb["loai"] != "SID":
        FIX_DAU[cb["acid"]] = ra[0]     # de A5 kiem tra toc do CRE = min(tham so, muc tieu chinh sach tai fix xuat hien)
        ra = ra[1:]                     # fix dau = diem xuat hien (CRE), khong co ADDWPT
    return ra


FIX_DAU: dict[str, dict] = {}


# ------------------------------------------------------------------- A. tinh
def doc_scn() -> dict[str, dict]:
    tau: dict[str, dict] = {}
    for line in (HERE / f"{TEN}.scn").read_text(encoding="utf-8").splitlines():
        if ">" not in line:
            continue
        t, cmd = line.split(">", 1)
        if cmd.startswith("#") or cmd.startswith("DTMULT"):
            continue
        parts = cmd.split(" ", 1)
        if parts[0] == "CRE":
            a = parts[1].split(",")
            tau[a[0]] = {"cre": {"type": a[1], "lat": float(a[2]), "lon": float(a[3]), "hdg": float(a[4]),
                                 "alt": float(a[5]), "spd": float(a[6])}, "wpt": [], "lnav": False, "vnav": False}
        elif parts[0] == "DEL":
            tau[parts[1].strip()]["del"] = t
        else:
            acid, rest = parts[0], parts[1]
            if rest.startswith("ADDWPT "):
                a = rest[7:].split(",")
                tau[acid]["wpt"].append({"lat": float(a[0]), "lon": float(a[1]),
                                         "alt": float(a[2]) if len(a) > 2 and a[2] else None,
                                         "spd": float(a[3]) if len(a) > 3 and a[3] else None})
            elif rest == "LNAV ON":
                tau[acid]["lnav"] = True
            elif rest == "VNAV ON":
                tau[acid]["vnav"] = True
    return tau


def phan_A(du_lieu: dict, hien_thi: dict) -> dict[str, list[dict]]:
    scn = doc_scn()
    chuoi = {cb["acid"]: chuoi_fix(du_lieu, hien_thi, cb) for cb in PLAN["chuyen"]}
    ghi("A1", set(scn) == {cb["acid"] for cb in PLAN["chuyen"]} and all(v["lnav"] and v["vnav"] for v in scn.values()),
        f"{len(scn)} tau trong .scn, moi tau co CRE + LNAV ON + VNAV ON; plan.json {len(PLAN['chuyen'])} tau")

    sai_chuoi, sai_toa_do, sai_muc_tieu, dem_wpt, dem_mt = [], [], [], 0, 0
    for cb in PLAN["chuyen"]:
        acid, ch, w = cb["acid"], chuoi[cb["acid"]], scn[cb["acid"]]["wpt"]
        if len(ch) != len(w):
            sai_chuoi.append(f"{acid}: {len(ch)} fix tu tinh, {len(w)} ADDWPT")
            continue
        for f, x in zip(ch, w, strict=True):
            dem_wpt += 1
            d = hav_m((f["lat"], f["lon"]), (x["lat"], x["lon"]))
            if d > 5:
                sai_toa_do.append(f"{acid} {f['ten']}: lech {d:.0f} m")
            if f["muc_tieu_alt"] is not None or f["muc_tieu_spd"] is not None:
                dem_mt += 1
            if f["muc_tieu_alt"] != x["alt"] or f["muc_tieu_spd"] != x["spd"]:
                sai_muc_tieu.append(f"{acid} {f['ten']}: .scn alt={x['alt']} spd={x['spd']}, chinh sach alt={f['muc_tieu_alt']} spd={f['muc_tieu_spd']}")
    ghi("A2", not sai_chuoi, f"Chuoi fix cua {len(PLAN['chuyen'])} tau trung voi chuoi tu tinh theo quy tac noi STAR->IAP"
        + (f"; sai: {sai_chuoi[:3]}" if sai_chuoi else ""))
    ghi("A3", not sai_toa_do, f"{dem_wpt} ADDWPT trung toa do AIP (hoac geojson hien thi cho fix AIP khong co) trong 5 m"
        + (f"; sai: {sai_toa_do[:3]}" if sai_toa_do else ""))
    ghi("A4", not sai_muc_tieu, f"{dem_mt} muc tieu do cao/toc do trong .scn dung chinh sach '{RULES['chinh_sach']['ten']}' {CS} tai hien doc lap"
        + (f"; sai: {sai_muc_tieu[:3]}" if sai_muc_tieu else ""))

    # A5: diem xuat hien
    thr = du_lieu["waypoints"][RULES["duong_CHC"]["nguong_fix"]]
    roi_dat = dich((thr["lat"], thr["lon"]), RULES["duong_CHC"]["huong_that_deg"], GD["SID"]["cu_ly_roi_dat_m"])
    loi = []
    for cb in PLAN["chuyen"]:
        c = scn[cb["acid"]]["cre"]
        if cb["loai"] == "SID":
            if hav_m(roi_dat, (c["lat"], c["lon"])) > 5 or c["alt"] != GD["SID"]["cao_do_xuat_hien_ft"] \
                    or c["spd"] != GD["SID"]["toc_do_xuat_hien_kt"] or c["hdg"] != RULES["duong_CHC"]["huong_that_deg"]:
                loi.append(cb["acid"])
        else:
            ch_full = chuoi_fix(du_lieu, hien_thi, {**cb, "loai": cb["loai"]})
            dau = cb["fix_xuat_hien"]
            if hav_m((dau["lat"], dau["lon"]), (c["lat"], c["lon"])) > 5:
                loi.append(f"{cb['acid']} vi tri")
            gh = GD["STAR"]["cao_do_xuat_hien_ft"] if cb["loai"] == "STAR+IAP" else None
            if cb["loai"] == "STAR+IAP" and c["alt"] > gh:
                loi.append(f"{cb['acid']} cao hon {gh}")
            spd_ts = (GD["STAR"] if cb["loai"] == "STAR+IAP" else GD["IAP_doc_lap"])["toc_do_xuat_hien_kt"]
            mt0 = FIX_DAU[cb["acid"]]["muc_tieu_spd"]
            spd_mong = spd_ts if mt0 is None else min(spd_ts, mt0)
            if c["spd"] != spd_mong:
                loi.append(f"{cb['acid']} toc do CRE {c['spd']} != {spd_mong}")
            # do doc toi bien tren dau tien phai <= gioi han
            d_nm, ok = 0.0, True
            prev = (dau["lat"], dau["lon"])
            for f in ch_full:
                d_nm += hav_m(prev, (f["lat"], f["lon"])) / NM_M
                prev = (f["lat"], f["lon"])
                if f["cua_so"] and f["cua_so"]["upper_ft"] is not None:
                    ok = (c["alt"] - f["cua_so"]["upper_ft"]) / d_nm <= GD["STAR"]["do_doc_xuong_toi_da_ft_per_nm"] + 1e-6
                    break
            if not ok:
                loi.append(f"{cb['acid']} doc qua")
    ghi("A5", not loi, "Diem xuat hien: SID tai diem roi dat tren tim 35L (35 ft, 160 kt); STAR/IAP tai fix dau, "
        f"do doc toi bien tren dau tien <= {GD['STAR']['do_doc_xuong_toi_da_ft_per_nm']} ft/NM, toc do CRE = min(tham so, "
        "muc tieu chinh sach tai fix xuat hien)" + (f"; loi: {loi}" if loi else ""))
    return chuoi


# ------------------------------------------------------------------- B. dong
def chay_mo_phong() -> dict[str, list]:
    os.chdir(FTS)
    sys.path.insert(0, str(FTS))
    import bluesky as bs
    bs.init(mode="sim", detached=True)
    bs.stack.stack(f"IC {TEN}")
    bs.sim.op()
    t_max = GD["thoi_gian_mo_phong_toi_da_s"] + 5
    vet: dict[str, list] = {}
    next_log, da_co_tau = 0.0, False
    while bs.sim.simt < t_max:
        bs.sim.step()
        if bs.traf.ntraf:
            da_co_tau = True
        elif da_co_tau and bs.sim.simt > 60:
            break
        if bs.sim.simt < next_log:
            continue
        next_log += 1.0
        for i, acid in enumerate(bs.traf.id):
            vet.setdefault(acid, []).append((round(float(bs.sim.simt), 2), float(bs.traf.lat[i]), float(bs.traf.lon[i]),
                                             float(bs.traf.alt[i]) / FT_M, float(bs.traf.cas[i]) / KT_MS,
                                             float(bs.traf.gs[i]) / KT_MS))
    json.dump(vet, open(HERE / f"{TEN}.track.json", "w"), separators=(",", ":"))
    return vet


def gan_nhat(v: list, p) -> tuple[float, tuple]:
    best, bm = 1e18, None
    for m in v:
        d = hav_m((m[1], m[2]), p)
        if d < best:
            best, bm = d, m
    return best, bm


def phan_B(chuoi: dict[str, list[dict]]) -> None:
    tep = HERE / f"{TEN}.track.json"
    vet = chay_mo_phong() if "--no-sim" not in sys.argv or not tep.exists() else json.loads(tep.read_text())
    plan = {cb["acid"]: cb for cb in PLAN["chuyen"]}
    ghi("B1", set(vet) == set(plan), f"So tau xuat hien trong mo phong: {len(vet)}/{len(plan)}")

    troi = [(a, m[0], round(m[5])) for a, v in vet.items() for m in v if m[5] > 600]
    ghi("B2", not troi, "Khong tau nao 'troi' (toc do dat > 600 kt)" + (f"; {len(troi)} mau, vd {troi[0]}" if troi else ""))

    chua_toi, lech, vi_pham_alt, vi_pham_spd, n_alt, n_spd, n_fix = [], [], [], [], 0, 0, 0
    bang: list[dict] = []
    for acid, ch in chuoi.items():
        v = vet.get(acid, [])
        if not v:
            chua_toi.append(f"{acid}: khong co quy dao")
            continue
        for f in ch:
            n_fix += 1
            d_m, m = gan_nhat(v, (f["lat"], f["lon"]))
            bk = TOL["ban_kinh_qua_diem_fly_over_nm"] if f["flyover"] else TOL["ban_kinh_qua_diem_fly_by_nm"]
            row = {"acid": acid, "ptb": plan[acid]["mo_ta"], "fix": f["ten"], "nguon_toa_do": f["nguon"],
                   "t_s": m[0], "lech_m": round(d_m), "alt_ft": round(m[3]), "cas_kt": round(m[4]),
                   "cua_so": f["cua_so"], "muc_tieu_alt": f["muc_tieu_alt"], "muc_tieu_spd": f["muc_tieu_spd"], "huong": f["huong"],
                   "alt_dat": None, "spd_dat": None, "lateral_dat": d_m <= bk * NM_M}
            if d_m > bk * NM_M:
                lech.append(f"{acid} {f['ten']}: gan nhat {d_m / NM_M:.1f} NM")
            cs = f["cua_so"]
            if cs and cs["alt_type"]:
                n_alt += 1
                lo = cs["lower_ft"] if cs["lower_ft"] is not None else -1e9
                hi = cs["upper_ft"] if cs["upper_ft"] is not None else 1e9
                row["alt_dat"] = (lo - TOL["do_cao_ft"]) <= m[3] <= (hi + TOL["do_cao_ft"])
                if not row["alt_dat"]:
                    vi_pham_alt.append(f"{acid} {f['ten']}: bay {m[3]:.0f} ft, AIP {cs['alt_raw']} "
                                       f"[{cs['lower_ft']}..{cs['upper_ft']}] ft, muc tieu {f['muc_tieu_alt']}")
            if cs and cs["spd_kt"] is not None:
                n_spd += 1
                row["spd_dat"] = m[4] <= cs["spd_kt"] + TOL["toc_do_kt"]
                if not row["spd_dat"]:
                    vi_pham_spd.append(f"{acid} {f['ten']}: CAS {m[4]:.0f} kt, AIP {cs['spd_raw']} ({cs['spd_kt']} kt)")
            bang.append(row)
        cuoi = ch[-1]
        d_m, _ = gan_nhat(v, (cuoi["lat"], cuoi["lon"]))
        if d_m > TOL["ban_kinh_qua_diem_fly_over_nm"] * NM_M:
            chua_toi.append(f"{acid}: fix cuoi {cuoi['ten']} gan nhat {d_m / NM_M:.1f} NM")
    CHI_TIET["fix"] = bang
    ghi("B3", not chua_toi, f"Moi tau toi fix cuoi cua chuoi (trong {TOL['ban_kinh_qua_diem_fly_over_nm']} NM)"
        + (f"; chua: {chua_toi[:4]}" if chua_toi else ""))
    ghi("B4", not lech, f"{n_fix} luot qua fix: lech ngang <= {TOL['ban_kinh_qua_diem_fly_by_nm']} NM (fly-by) / "
        f"{TOL['ban_kinh_qua_diem_fly_over_nm']} NM (fly-over)" + (f"; {len(lech)} lech: {lech[:4]}" if lech else ""))
    ghi("B5", not vi_pham_alt, f"Do cao tai {n_alt} fix co rang buoc nam trong CUA SO AIP (dung sai {TOL['do_cao_ft']} ft)"
        + (f"; {len(vi_pham_alt)} vi pham: {vi_pham_alt[:5]}" if vi_pham_alt else ""))
    ghi("B6", not vi_pham_spd, f"CAS tai {n_spd} fix co rang buoc toc do <= bien tren AIP (dung sai {TOL['toc_do_kt']} kt)"
        + (f"; {len(vi_pham_spd)} vi pham: {vi_pham_spd[:5]}" if vi_pham_spd else ""))

    mapt = [r for r in bang if r["fix"] == RULES["duong_CHC"]["nguong_fix"]]
    xau = [f"{r['acid']}: {r['alt_ft']} ft, lech {r['lech_m']} m" for r in mapt
           if not r["alt_dat"] or r["lech_m"] > 0.3 * NM_M]
    ghi("B7", bool(mapt) and not xau, f"{len(mapt)} tau den qua nguong {RULES['duong_CHC']['nguong_fix']} trong 0,3 NM "
        f"voi do cao trong cua so AIP" + (f"; loi: {xau[:4]}" if xau else ""))

    # thong ke theo loai bien (de bao cao)
    tk: dict[str, dict] = {}
    for r in bang:
        cs = r["cua_so"]
        if cs and cs["alt_type"]:
            bien = {"AT_OR_ABOVE": "lower", "AT_OR_BELOW": "upper"}.get(cs["alt_type"], "lower" if r["huong"] == "len" else "upper")
            k = f"{cs['alt_type']}/{bien}" if cs["alt_type"] != "AT" else "AT"
            t = tk.setdefault(k, {"n": 0, "dat": 0})
            t["n"] += 1
            t["dat"] += bool(r["alt_dat"])
    CHI_TIET["thong_ke_theo_loai"] = tk


def main() -> None:
    du_lieu, hien_thi = doc_du_lieu()
    chuoi = phan_A(du_lieu, hien_thi)
    if "--static" not in sys.argv:
        phan_B(chuoi)
    n_ok = sum(r["dat"] for r in KET_QUA)
    print(f"\n{n_ok}/{len(KET_QUA)} muc DAT")
    if "--static" not in sys.argv:      # ket qua day du (co phan B) moi ghi; --static khong ghi de khoi de len
        (HERE / f"{TEN}.ketqua.json").write_text(json.dumps({"ket_qua": KET_QUA, **CHI_TIET}, ensure_ascii=False, indent=1),
                                                encoding="utf-8")
    sys.exit(0 if n_ok == len(KET_QUA) else 1)


if __name__ == "__main__":
    main()
