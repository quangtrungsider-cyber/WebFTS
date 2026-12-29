"""Danh gia ATWI tu TEP KICH BAN (.scn) — khong can ghi mo phong.

Tach ra tu `atwi_api.evaluate_scenario_file` (truoc day nam trong than mot route
Flask dai 670 dong, khong goi duoc tu script). Chuyen sang module cho phep:
  - chay hang loat cho nhieu san bay ngoai tien trinh web,
  - viet test cho bo phan tich cu phap va cong thuc.

HAI SUA CO Y SO VOI BAN TRONG ROUTE (xem `tests/test_atwi_tep_kich_ban.py`):

1. `ADDWPT` theo TOA DO va theo tien to callsign truoc day bi BO HET.
   Ban cu chi tra waypoint theo TEN da khai bao bang `DEFWPT`, va tach doi so
   bang dau phay sau khi cat tu dau tien lam ten lenh. Voi
       `HVN1804 ADDWPT 21.385503,103.004831,1661,139`
   ten lenh doc ra la `HVN1804`, con voi
       `ADDWPT HVN1804 21.385503,103.004831 1661 139`
   doi so dau tien doc ra la `HVN1804 21.385503`. Ca hai deu khong khop callsign
   nao nen MOI waypoint bi bo: quy dao con DUNG MOT DIEM tai cho tau xuat hien,
   `t_max == t_min`, va tau chi duoc dem trong DUNG MOT cua so. Moi kich ban
   viet tay cua du an (VVDN-XENKE, VVTS-48F, MANG-*) deu dung mot trong hai dang
   nay, nen tai cong viec deu bi tinh thieu nghiem trong.

2. He so dia phuong hoa tinh theo MUC DO 0-3 thay vi nhi phan, dung dac ta goc
   v2.1 (`tests/test_atwi_dac_ta_v21.py`, khop 13/13 dong mau):
       Localized = Base x (1 + 0,18 x Weather + 0,22 x Military
                             + 0,14 x Airport_Surface + 0,30 x Degraded)
   Muc do la DANH GIA CUA CHUYEN GIA, khong suy duoc tu vet bay, nen phai truyen
   vao qua `muc_boi_canh`. Khong truyen -> tat ca bang 0 va ket qua ghi
   `mucBoiCanhNguon: "mac_dinh_0"` de bao cao noi ro dieu do.
"""
from __future__ import annotations

import datetime
import math
import re
from pathlib import Path

try:
    from server.atwi_he_so import HE_SO_MAC_DINH
except (ImportError, ModuleNotFoundError):
    from .atwi_he_so import HE_SO_MAC_DINH

MA_MUC = ("weather", "military", "airportSurface", "degraded")
HE_SO_MUC = {"weather": "weatherCoeff", "military": "militaryCoeff",
             "airportSurface": "airportCoeff", "degraded": "degradedCoeff"}
NM_BAN_KINH = 3440.065


def he_so_dia_phuong_hoa(muc: dict, coefficients: dict,
                         complexity_factor: float = 0.0) -> float:
    """He so nhan vao `baseEffortSec` theo dac ta v2.1.

    `muc`: {'weather': 0..3, 'military': 0..3, 'airportSurface': 0..3,
            'degraded': 0..3}. Gia tri bi kep ve [0, 3].
    `complexity_factor`: PHAN MO RONG cua du an, KHONG co trong dac ta v2.1 —
    13 dong mau khop chinh xac voi bon so hang tren. Giu lai vi day la cho duy
    nhat ma duong 'Tep kich ban' phan anh mat do giao thong; bao cao phai ghi ro
    no khong thuoc dac ta goc.

    Gia tri du phong lay tu `atwi_he_so.HE_SO_MAC_DINH`, KHONG viet lai o day
    (truoc 29/12/2026 ham nay tu khai 0,12 trong khi tep mo hinh ghi 0,15).
    """
    h = 1.0 + float(coefficients.get(
        "complexityCoeff", HE_SO_MAC_DINH["complexityCoeff"])) * complexity_factor
    for k in MA_MUC:
        m = max(0.0, min(3.0, float(muc.get(k, 0) or 0)))
        h += float(coefficients.get(HE_SO_MUC[k], 0.0)) * m
    return h


def chuan_hoa_muc(muc: dict | None) -> tuple[dict, str]:
    if not muc:
        return {k: 0 for k in MA_MUC}, "mac_dinh_0"
    return ({k: max(0, min(3, int(muc.get(k, 0) or 0))) for k in MA_MUC},
            "nguoi_dung_nhap")


# ------------------------------------------------------------ phan tich .scn
def tach_lenh(cmd: str) -> tuple[str, list[str]]:
    """Mot dong lenh -> (TEN_LENH, [doi so]) cho CA BA dang engine chap nhan.

      `CRE HVN1,A321,21.3,103.0,350,0,0`     dang chuan, phay
      `HVN1 ADDWPT 21.3,103.0,1661,139`      tien to callsign (stack prefix)
      `ADDWPT HVN1 21.3,103.0 1661 139`      cach bang dau cach

    Tra doi so da gop: voi dang tien to, callsign duoc dua len dau danh sach.
    """
    cmd = cmd.strip()
    if not cmd:
        return "", []
    tk = cmd.split()
    LENH = {"CRE", "ADDWPT", "SPD", "ALT", "HDG", "LNAV", "VNAV", "ORIG", "DEST",
            "DEL", "DELRTE", "MOVE", "DEFWPT", "DTMULT", "CDMETHOD", "RESO",
            "AT", "ATDIST", "ATALT", "DIRECT"}
    if len(tk) >= 2 and tk[1].upper() in LENH and tk[0].upper() not in LENH:
        ten = tk[1].upper()
        phan = [tk[0].upper()]
        for t in tk[2:]:
            phan += [x.strip() for x in t.split(",")]
        return ten, [x for x in phan if x]
    ten = tk[0].upper()
    phan: list[str] = []
    for t in tk[1:]:
        phan += [x.strip() for x in t.split(",")]
    return ten, [x for x in phan if x]


def _so(s: str):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


def _do_cao(s: str) -> float | None:
    s = (s or "").strip().upper()
    if not s:
        return None
    if s.startswith("FL"):
        v = _so(s[2:])
        return v * 100.0 if v is not None else None
    return _so(s)


def doc_kich_ban(noi_dung: str) -> dict:
    """Phan tich .scn -> {waypoints, aircraft, commands}."""
    waypoints: dict[str, tuple[float, float]] = {}
    aircraft: dict[str, dict] = {}
    commands: list[dict] = []
    goi_y = re.compile(r"^#\s*-*\s*(\S+)\s+(DEP|ARR)\s+(\S+)(?:\s+(?:RWY\s*)?(\S+))?",
                       re.IGNORECASE)
    goi_y_map: dict[str, tuple[str, str]] = {}

    for ln in noi_dung.splitlines():
        ln = ln.strip()
        if not ln:
            continue
        if ln.startswith("#"):
            m = goi_y.match(ln)
            if m:
                goi_y_map[m.group(1).upper()] = (m.group(2).upper(), m.group(3).upper())
            continue
        if ">" not in ln:
            continue
        tp, cmd = ln.split(">", 1)
        ph = tp.strip().split(":")
        try:
            t = (float(ph[0]) * 3600 + float(ph[1]) * 60 + float(ph[2])
                 if len(ph) == 3 else
                 float(ph[0]) * 60 + float(ph[1]) if len(ph) == 2 else float(ph[0]))
        except (ValueError, IndexError):
            t = 0.0
        cmd = cmd.strip()
        if cmd.startswith("#"):
            m = goi_y.match(cmd)
            if m:
                goi_y_map[m.group(1).upper()] = (m.group(2).upper(), m.group(3).upper())
            continue
        ten, args = tach_lenh(cmd)
        if not ten:
            continue
        commands.append({"t": t, "cmd": ten, "args": args})

        if ten == "DEFWPT" and len(args) >= 3:
            la, lo = _so(args[1]), _so(args[2])
            if la is not None and lo is not None:
                waypoints[args[0].upper()] = (la, lo)
        elif ten == "CRE" and len(args) >= 7:
            la, lo = _so(args[2]), _so(args[3])
            if la is None or lo is None:
                continue
            cs = args[0].upper()
            aircraft[cs] = {
                "callsign": cs, "type": args[1].upper(), "spawn_time": t,
                "lat_spawn": la, "lon_spawn": lo, "heading": _so(args[4]) or 0.0,
                "alt_spawn": _do_cao(args[5]) or 0.0,
                "spd_spawn": _so(args[6]) if _so(args[6]) is not None else 250.0,
                "origin": None, "destination": None, "waypoints": [], "updates": []}
            g = goi_y_map.get(cs)
            if g:
                if g[0] == "DEP":
                    aircraft[cs]["origin"] = g[1]
                else:
                    aircraft[cs]["destination"] = g[1]
        elif ten in ("SPD", "ALT", "ORIG", "DEST", "ADDWPT") and len(args) >= 2:
            cs = args[0].upper()
            ac = aircraft.get(cs)
            if ac is None:
                continue
            if ten == "ORIG":
                ac["origin"] = args[1].upper()
            elif ten == "DEST":
                ac["destination"] = args[1].upper()
            elif ten == "SPD":
                ac["updates"].append((t, "SPD", _so(args[1]) or 0.0))
            elif ten == "ALT":
                ac["updates"].append((t, "ALT", _do_cao(args[1]) or 0.0))
            else:
                # ADDWPT: doi so thu 2 co the la TEN waypoint (DEFWPT) hoac VI DO
                # cua mot cap toa do. Day la cho ban cu bo sot toan bo waypoint.
                la = _so(args[1])
                if la is not None and len(args) >= 3 and _so(args[2]) is not None:
                    ac["waypoints"].append({
                        "t_cmd": t, "ten": None, "lat": la, "lon": _so(args[2]),
                        "alt": _do_cao(args[3]) if len(args) > 3 else None,
                        "spd": _so(args[4]) if len(args) > 4 else None})
                else:
                    ac["waypoints"].append({
                        "t_cmd": t, "ten": args[1].upper(), "lat": None, "lon": None,
                        "alt": _do_cao(args[2]) if len(args) > 2 else None,
                        "spd": _so(args[3]) if len(args) > 3 else None})
    return {"waypoints": waypoints, "aircraft": aircraft, "commands": commands,
            "goi_y": goi_y_map}


def hav_nm(a, b) -> float:
    la1, la2 = math.radians(a[0]), math.radians(b[0])
    dla, dlo = math.radians(b[0] - a[0]), math.radians(b[1] - a[1])
    h = (math.sin(dla / 2) ** 2
         + math.cos(la1) * math.cos(la2) * math.sin(dlo / 2) ** 2)
    return NM_BAN_KINH * 2 * math.asin(math.sqrt(h))


def dung_quy_dao(kb: dict) -> dict[str, list[tuple]]:
    """4D: [(t, lat, lon, alt, spd)] cho tung tau."""
    wps = kb["waypoints"]
    ra: dict[str, list[tuple]] = {}
    for cs, ac in kb["aircraft"].items():
        lat, lon = ac["lat_spawn"], ac["lon_spawn"]
        alt, spd = ac["alt_spawn"], ac["spd_spawn"]
        for t, loai, v in ac["updates"]:
            if t == ac["spawn_time"]:
                if loai == "SPD":
                    spd = v
                elif loai == "ALT":
                    alt = v
        traj = [(ac["spawn_time"], lat, lon, alt, spd)]
        ct, cla, clo, cal, csp = ac["spawn_time"], lat, lon, alt, spd
        for w in ac["waypoints"]:
            if w["lat"] is not None:
                wla, wlo = w["lat"], w["lon"]
            elif w["ten"] in wps:
                wla, wlo = wps[w["ten"]]
            else:
                continue
            t_spd = w["spd"] if w["spd"] is not None else csp
            t_alt = w["alt"] if w["alt"] is not None else cal
            d = hav_nm((cla, clo), (wla, wlo))
            if d < 0.01:
                continue
            v = t_spd if t_spd and t_spd > 0 else 150.0
            dt = d / v * 3600.0
            if dt <= 0:
                continue
            ct += dt
            traj.append((ct, wla, wlo, t_alt, v))
            cla, clo, cal, csp = wla, wlo, t_alt, v
        ra[cs] = traj
    return ra


def trang_thai(traj: list[tuple], t: float):
    if not traj or t < traj[0][0] or t > traj[-1][0]:
        return None
    if traj[0][0] == traj[-1][0]:
        return traj[0][1:]
    for j in range(1, len(traj)):
        t0, la0, lo0, al0, sp0 = traj[j - 1]
        t1, la1, lo1, al1, sp1 = traj[j]
        if t0 <= t <= t1:
            if t1 == t0:
                return (la1, lo1, al1, sp1)
            f = (t - t0) / (t1 - t0)
            return (la0 + f * (la1 - la0), lo0 + f * (lo1 - lo0),
                    al0 + f * (al1 - al0), sp0 + f * (sp1 - sp0))
    return None


def _wake(loai: str) -> str:
    nang = {"B744", "B77W", "B773", "A359", "A350", "A339", "B788", "B78X",
            "B772", "B748", "B77L", "A35K", "B763", "A332", "A333"}
    return "H" if loai.upper() in nang else "M"


def danh_gia_tep_kich_ban(noi_dung: str, model: dict, task_definitions: list,
                          positions: list, scenario_icao: str | None,
                          window_duration_sec: float = 300.0,
                          muc_boi_canh: dict | None = None,
                          lay_mau_s: float = 10.0,
                          moc_goc_s: float | None = None,
                          nap_lo_trinh_s: float = 30.0) -> dict:
    """Tinh ATWI cho mot tep kich ban. Khong doc dia, khong dung Flask."""
    kb = doc_kich_ban(noi_dung)
    aircraft = kb["aircraft"]
    if not aircraft:
        raise ValueError("Khong tim thay tau bay nao trong tep kich ban")
    traj = dung_quy_dao(kb)
    muc, muc_nguon = chuan_hoa_muc(muc_boi_canh)
    coefficients = model.get("coefficients") or {}
    thresholds = model.get("thresholds") or {}
    task_dict = {t["code"]: t for t in task_definitions}

    t_min = min(a["spawn_time"] for a in aircraft.values())
    t_max = max(v[-1][0] for v in traj.values() if v)
    duration = t_max - t_min
    if duration <= 0:
        duration = 3600.0
        t_max = t_min + duration

    # Xung dot: lay mau deu, chi xet tau con tren khong (> 10 ft) — bay do dac
    # 4.4 cua HUONG_DAN_TAO_KICH_BAN.md: tinh ca tau da cham banh cho 49 cap bao
    # dong gia.
    xung_dot, canh_bao_wake = [], []
    n_tick = int(duration / lay_mau_s) + 1
    for i in range(n_tick):
        t = t_min + i * lay_mau_s
        hd = {}
        for cs, v in traj.items():
            st = trang_thai(v, t)
            if st and st[2] > 10.0:
                hd[cs] = st
        ds = list(hd)
        for i1 in range(len(ds)):
            for i2 in range(i1 + 1, len(ds)):
                a1, a2 = ds[i1], ds[i2]
                la1, lo1, al1, _ = hd[a1]
                la2, lo2, al2, _ = hd[a2]
                d = hav_nm((la1, lo1), (la2, lo2))
                dz = abs(al1 - al2)
                if d < 3.0 and dz < 1000.0:
                    xung_dot.append({"t": t, "ac1": a1, "ac2": a2})
                if dz < 1000.0 and d < 6.0:
                    o1, d1 = aircraft[a1]["origin"], aircraft[a1]["destination"]
                    o2, d2 = aircraft[a2]["origin"], aircraft[a2]["destination"]
                    w1, w2 = _wake(aircraft[a1]["type"]), _wake(aircraft[a2]["type"])
                    if (o1 and w1 == "H" and d2 and w2 == "M") or \
                       (o2 and w2 == "H" and d1 and w1 == "M"):
                        canh_bao_wake.append({"t": t, "ac1": a1, "ac2": a2})

    # Moc chia cua so. `moc_goc_s=0` cho cua so TRUNG KHOP DONG HO (kich ban
    # MANG-* dat t=0 ung voi 00:00 UTC), nho the moi so sanh duoc tai tung gio
    # giua cac san bay ma khong phai quy doi.
    # `ADDWPT` phat trong `nap_lo_trinh_s` giay dau cua mot tau la NAP LO TRINH
    # (dinh nghia duong bay cho mo phong), KHONG phai huan lenh dan dat. Dem moi
    # waypoint thanh mot tac vu VECTOR_OR_DIRECT lam no chiem 61,5 % tong tai o
    # VVTS (7.423 waypoint) va bien do phu du lieu phuong thuc thanh tai cong
    # viec: san co chuoi PTB dai trong hon ban ron bat ke luu luong. Tinh MOT
    # tac vu moi tau cho huan lenh bay theo phuong thuc cong bo, con `ADDWPT`
    # phat ve sau (doi lo trinh giua chung) van dem tung cai.
    nap_xong: dict[str, float] = {cs: a["spawn_time"] + nap_lo_trinh_s
                                  for cs, a in aircraft.items()}
    nap_lo_trinh = 0
    for c in kb["commands"]:
        if c["cmd"] == "ADDWPT" and c["args"]:
            cs = c["args"][0].upper()
            if cs in nap_xong and c["t"] <= nap_xong[cs]:
                c["_nap_lo_trinh"] = True
                nap_lo_trinh += 1
    huan_lenh_ptb = {cs: a["spawn_time"] for cs, a in aircraft.items()
                     if any(c.get("_nap_lo_trinh") and c["args"]
                            and c["args"][0].upper() == cs for c in kb["commands"])}

    goc = t_min if moc_goc_s is None else float(moc_goc_s)
    i_dau = int(math.floor((t_min - goc) / window_duration_sec))
    n_win = int(math.ceil((t_max - goc) / window_duration_sec)) - i_dau
    n_win = max(1, n_win)
    chuoi, dem_tong = [], {}
    tai_vi_tri: dict[str, list[float]] = {p["id"]: [] for p in positions}
    atco = max(1, int(model.get("atcoOnPosition", 1)))
    giay_gio = max(1, int(model.get("availableSecondsPerAtcoPerHour", 3600)))

    for i in range(n_win):
        w0 = goc + (i_dau + i) * window_duration_sec
        w1 = w0 + window_duration_sec
        # KHONG cat ngan cua so cuoi. Ban cu lay `w1 = min(t_max, ...)` nen cua
        # so cuoi co the chi dai vai giay: suc lam viec ti le voi do dai nen
        # ATWI% vot len vo nghia (do duoc 114,6 % cho MOT tau o VVDB). Cua so
        # dai bang nhau con la dieu kien de so sanh giua cac san bay.
        wd = window_duration_sec
        hd, vao, ra_ = set(), 0, 0
        for cs, v in traj.items():
            a0, a1 = v[0][0], v[-1][0]
            if max(w0, a0) <= min(w1, a1):
                hd.add(cs)
            if w0 <= a0 < w1:
                vao += 1
            if w0 <= a1 < w1:
                ra_ += 1
        n_ac = len(hd)
        lenh_w = [c for c in kb["commands"] if w0 <= c["t"] < w1]
        n_alt = sum(1 for c in lenh_w if c["cmd"] == "ALT")
        n_spd = sum(1 for c in lenh_w if c["cmd"] == "SPD")
        # Dan dat = ADDWPT phat ve sau + mot huan lenh bay theo PTB moi tau
        n_wpt = (sum(1 for c in lenh_w
                     if c["cmd"] == "ADDWPT" and not c.get("_nap_lo_trinh"))
                 + sum(1 for t0 in huan_lenh_ptb.values() if w0 <= t0 < w1))
        cap = {frozenset({c["ac1"], c["ac2"]}) for c in xung_dot if w0 <= c["t"] < w1}
        n_xd = len(cap)
        n_hdoff = vao + ra_
        dem = {
            "SURV_SCAN": n_ac, "TRAFFIC_COUNT_MONITOR": n_ac,
            "CONFLICT_CHECK": n_xd,
            "STCA_RESPONSE": max(1, int(n_xd * 0.5)) if n_xd else 0,
            "VECTOR_OR_DIRECT": n_wpt, "ALTITUDE_CHANGE": n_alt,
            "SPEED_CONTROL": n_spd, "HANDOFF_COORD": n_hdoff,
            "CROSS_SECTOR_COORD": max(1, int(n_hdoff * 0.5)) if n_hdoff else 0,
            "RUNWAY_SEQUENCE": max(1, int(n_ac * 0.2)) if n_ac else 0,
            "WEATHER_DEVIATION": 0, "MILITARY_COORD": 0,
            "SYSTEM_DEGRADED": 0,
            # Tai khu vuc mat dat: MOT tac vu hiep dong cho MOI TAU dang lan
            # trong cua so, khong phai mot tac vu moi lenh `MOVE`. Dem tung lenh
            # se lap lai dung sai lam cua `ADDWPT` o tren: mot chuyen lan 3 km
            # phat 285 lenh MOVE, bien DO DAI TUYEN LAN thanh tai cong viec.
            "AIRPORT_SURFACE_FEEDBACK": len(
                {c["args"][0].upper() for c in lenh_w
                 if c["cmd"] == "MOVE" and c["args"]}),
        }
        dem = {k: v for k, v in dem.items() if k in task_dict}
        for k, v in dem.items():
            dem_tong[k] = dem_tong.get(k, 0) + v

        cx = min(3.0, n_ac / 10.0)
        he_so = he_so_dia_phuong_hoa(muc, coefficients, cx)
        tong_s, chi_tiet = 0.0, []
        for ma, sl in dem.items():
            td = task_dict[ma]
            base = float(td.get("baseEffortSec", 5.0))
            don = base * he_so
            s = don * sl
            tong_s += s
            chi_tiet.append({"taskDefinitionId": td.get("id"), "taskCode": ma,
                             "taskName": td.get("name"), "category": td.get("category"),
                             "count": sl, "baseEffortSec": base,
                             "localizedSingleTaskSec": round(don, 2),
                             "totalSeconds": round(s, 2), "workloadSharePercent": 0.0})
        for tb in chi_tiet:
            if tong_s > 0:
                tb["workloadSharePercent"] = round(tb["totalSeconds"] / tong_s * 100, 2)

        suc = (wd / 3600.0) * atco * giay_gio
        kq_vt = []
        for p in positions:
            tai = sum(tb["totalSeconds"] for tb in chi_tiet
                      if tb["taskCode"] in p["taskCodes"])
            suc_p = (wd / 3600.0) * p["atcoCount"] * giay_gio
            pct = round(min(150.0, max(0.0, tai / suc_p * 100)), 2) if suc_p > 0 else 0.0
            tai_vi_tri[p["id"]].append(tai)
            kq_vt.append({"positionId": p["id"], "positionName": p["name"],
                          "totalSeconds": round(tai, 2),
                          "availableCapacitySec": round(suc_p, 2),
                          "atwiPercent": pct,
                          # Tri so CHUA KEP: kep o 150 % lam mat thu tu giua cac
                          # san qua tai (VVTS va VVNB deu ra 150 %), ma so sanh
                          # thu tu lai la muc dich cua bao cao.
                          "atwiPercentChuaKep": round(tai / suc_p * 100, 2) if suc_p else 0.0,
                          "band": _band(pct, thresholds),
                          "hasMappedTasks": bool(p["taskCodes"])})
        pct_tho = tong_s / suc * 100 if suc > 0 else 0.0
        pct = round(min(150.0, max(0.0, pct_tho)), 2)
        chuoi.append({
            "windowIndex": i, "startTime": round(w0, 1), "endTime": round(w1, 1),
            # Nhan gio phai kem so NGAY khi kich ban dai hon 24 gio: ke hoach bay
            # mot ngay van co chuyen ha canh sang ngay hom sau (21/12 trai toi
            # 09:30 ngay 22). Chi lay `% 24` thi `00:00` xuat hien hai lan va bang
            # so sanh theo gio gop nham hai ngay vao mot dong.
            "timestampLabel": (f"{int(w0 // 3600) % 24:02d}:{int(w0 % 3600 // 60):02d}"
                               + (f" (+{int(w0 // 86400)})" if w0 >= 86400 else "")),
            "dayOffset": int(w0 // 86400),
            "activeAircraftCount": n_ac, "conflictCount": n_xd,
            "spawns": vao, "exits": ra_,
            "totalLocalizedLoadSec": round(tong_s, 2),
            "availableCapacitySec": round(suc, 2),
            "atwiPercent": pct, "atwiPercentChuaKep": round(pct_tho, 2),
            "band": _band(pct, thresholds),
            "taskResults": chi_tiet, "positionResults": kq_vt})

    suc_tong = (n_win * window_duration_sec / 3600.0) * atco * giay_gio
    tai_tong = sum(w["totalLocalizedLoadSec"] for w in chuoi)
    pct_tong_tho = tai_tong / suc_tong * 100 if suc_tong else 0.0
    pct_tong = round(min(150.0, max(0.0, pct_tong_tho)), 2)
    dinh = max(chuoi, key=lambda x: x["atwiPercentChuaKep"]) if chuoi else None

    tt_vi_tri = []
    for p in positions:
        tai = sum(tai_vi_tri.get(p["id"], []))
        suc_p = (n_win * window_duration_sec / 3600.0) * p["atcoCount"] * giay_gio
        pct_p_tho = tai / suc_p * 100 if suc_p else 0.0
        pct_p = round(min(150.0, max(0.0, pct_p_tho)), 2)
        d = None
        for w in chuoi:
            for pr in w["positionResults"]:
                if pr["positionId"] == p["id"] and (
                        d is None or pr["atwiPercentChuaKep"] > d[2]):
                    d = (pr["atwiPercent"], w["timestampLabel"],
                         pr["atwiPercentChuaKep"])
        tt_vi_tri.append({
            "positionId": p["id"], "positionName": p["name"],
            "positionNameEn": p.get("nameEn"), "description": p.get("description", ""),
            "atcoCount": p["atcoCount"], "taskCodes": p["taskCodes"],
            "hasMappedTasks": bool(p["taskCodes"]),
            "totalLocalizedLoadSec": round(tai, 2),
            "availableCapacitySec": round(suc_p, 2),
            "overallAtwiPercent": pct_p,
            "overallAtwiPercentChuaKep": round(pct_p_tho, 2),
            "overallBand": _band(pct_p, thresholds),
            "peakAtwiPercent": d[0] if d else 0.0,
            "peakAtwiPercentChuaKep": d[2] if d else 0.0,
            "peakTimeLabel": d[1] if d else None})

    pha = []
    for ma, sl in dem_tong.items():
        if not sl:
            continue
        s = sum(next((tb["totalSeconds"] for tb in w["taskResults"]
                      if tb["taskCode"] == ma), 0.0) for w in chuoi)
        td = task_dict[ma]
        pha.append({"taskDefinitionId": td.get("id"), "taskCode": ma,
                    "taskName": td.get("name"), "category": td.get("category"),
                    "count": sl, "totalSeconds": round(s, 2),
                    "workloadSharePercent": 0.0})
    tong_pha = sum(x["totalSeconds"] for x in pha)
    for x in pha:
        if tong_pha > 0:
            x["workloadSharePercent"] = round(x["totalSeconds"] / tong_pha * 100, 2)
    pha.sort(key=lambda x: x["workloadSharePercent"], reverse=True)

    cb = sorted({(f"{int((w['t'] - t_min) // window_duration_sec)}", w["ac1"], w["ac2"])
                 for w in canh_bao_wake})
    dep = sum(1 for a in aircraft.values() if a["origin"])
    arr = sum(1 for a in aircraft.values() if not a["origin"] and a["destination"])
    return {
        "modelId": model["id"], "modelName": model["name"],
        "modelVersion": model["metadata"]["version"],
        "modelStatus": model["metadata"]["status"],
        "approvedForKpi": model["metadata"]["approvedForKpi"],
        "simulationDurationSec": round(duration, 2),
        "windowDurationSec": window_duration_sec,
        "overallAtwiPercent": pct_tong,
        "overallAtwiPercentChuaKep": round(pct_tong_tho, 2),
        "overallBand": _band(pct_tong, thresholds),
        "peakAtwiPercent": dinh["atwiPercent"] if dinh else 0.0,
        "peakAtwiPercentChuaKep": dinh["atwiPercentChuaKep"] if dinh else 0.0,
        "peakTimeLabel": dinh["timestampLabel"] if dinh else None,
        "totalLocalizedLoadSec": round(tai_tong, 2),
        "availableCapacitySec": round(suc_tong, 2),
        "aircraftCount": len(aircraft), "departuresCount": dep, "arrivalsCount": arr,
        "heavyWakeCount": sum(1 for a in aircraft.values() if _wake(a["type"]) == "H"),
        "mediumWakeCount": sum(1 for a in aircraft.values() if _wake(a["type"]) == "M"),
        "waypointCount": sum(len(a["waypoints"]) for a in aircraft.values()),
        "waypointNapLoTrinh": nap_lo_trinh,
        "napLoTrinhNguongS": nap_lo_trinh_s,
        "mucBoiCanh": muc, "mucBoiCanhNguon": muc_nguon,
        "heSoDiaPhuongHoaBoiCanh": round(he_so_dia_phuong_hoa(muc, coefficients, 0.0), 4),
        "taskResults": pha, "timeseries": chuoi, "positions": tt_vi_tri,
        "scenarioIcao": scenario_icao,
        "warnings": [f"Vi phạm phân cách dòng khí động (< 6 NM) giữa {x[1]} và {x[2]}"
                     for x in cb[:50]],
        "generatedAt": datetime.datetime.now().isoformat() + "Z",
    }


def _band(pct: float, thresholds: dict) -> str:
    if pct < thresholds.get("normalMax", 60):
        return "normal"
    if pct < thresholds.get("watchMax", 75):
        return "watch"
    if pct < thresholds.get("highMax", 90):
        return "high"
    return "critical"


def danh_gia_tep(duong_dan: Path, model: dict, task_definitions: list,
                 positions: list, scenario_icao: str | None, **kw) -> dict:
    return danh_gia_tep_kich_ban(
        Path(duong_dan).read_text(encoding="utf-8"), model, task_definitions,
        positions, scenario_icao, **kw)
