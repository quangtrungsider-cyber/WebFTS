"""Kiem chung DOC LAP kich ban MANG-<ICAO>-21122026.

DOC LAP nghia la: script nay KHONG goi mot ham nao cua `_gen_mang_21122026.py`.
No doc lai tep `.scn` nhu DU LIEU, doc lai ke hoach bay tu xlsx, doc lai nguong
duong CHC tu AIP AD 2.12 va rang buoc tu du lieu PTB chuan, roi TINH LAI tu dau.
Neu no goi lai ham cua bo sinh thi no chi xac nhan bo sinh nhat quan voi chinh no.

Phan A — tinh tren tep (vai giay).
Phan B — chay mo phong headless va DO (chi khi co `--mo-phong`).
  Kich ban thuc giu gio khai thac that nen dai toi 33 gio; de chay headless,
  phan B cat mot CUA SO (mac dinh gio cao diem) va DOI MOC VE 0. Viec doi moc
  chi phuc vu kiem chung KY THUAT, khong dung de danh gia tai (xem rules muc
  `thoi_gian.khong_don_lich`).

Chay:
  .venv/Scripts/python.exe -X utf8 "FTS Server/scenario/_verify_mang_21122026.py"
  ... --san VVDB --mo-phong
  ... --san VVDN --mo-phong --cua-so 05:30-06:30
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
FTS = REPO / "FTS Server"
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8")

RULES = json.loads((HERE / "mang_21122026_rules.json").read_text(encoding="utf-8"))
RA_DIR = HERE / "mang_21122026"
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
R_M = 6371008.8
NM_M = 1852.0
FT_M = 0.3048
KT_MS = 0.514444

KQ: list[tuple[str, bool | None, str]] = []


def ghi(ma: str, ok: bool | None, mo_ta: str) -> None:
    KQ.append((ma, ok, mo_ta))
    nhan = "SO LIEU" if ok is None else ("DAT    " if ok else "KHONG DAT")
    print(f"  [{nhan}] {ma}: {mo_ta}")


def hav(a, b) -> float:
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = (math.sin((la2 - la1) / 2) ** 2
         + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2)
    return 2 * R_M * math.asin(math.sqrt(h))


def brg(a, b) -> float:
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    y = math.sin(lo2 - lo1) * math.cos(la2)
    x = math.cos(la1) * math.sin(la2) - math.sin(la1) * math.cos(la2) * math.cos(lo2 - lo1)
    return math.degrees(math.atan2(y, x)) % 360


# ------------------------------------------------------ doc lai nguon doc lap
def fpl_lai() -> dict[tuple[str, str], list[dict]]:
    """Doc lai 21122026.xlsx tu dau. Khoa = (callsign, ARR|DEP) -> DANH SACH.

    Phai la danh sach chu khong phai mot ban ghi: mot callsign bay nhieu luot
    trong ngay (VVRG: VNC919 sau luot). Gom lai thanh mot ban ghi thi ban ghi
    sau de len ban ghi truoc, va moi phep doi chieu thoi gian deu sai — do la
    nguyen nhan cua 'CRE 34080 != ATD 47400' chu khong phai loi kich ban.
    """
    z = zipfile.ZipFile(RULES["nguon"]["ke_hoach_bay"]["tep"])
    ss = ["".join(t.text or "" for t in si.iter(NS + "t"))
          for si in ET.fromstring(z.read("xl/sharedStrings.xml"))]
    ra: dict[tuple[str, str], list[dict]] = {}
    for row in ET.fromstring(z.read("xl/worksheets/sheet1.xml")).iter(NS + "row"):
        d = {}
        for c in row.iter(NS + "c"):
            col = re.match(r"[A-Z]+", c.get("r")).group()
            v = c.find(NS + "v")
            if v is not None:
                d[col] = ss[int(v.text)] if c.get("t") == "s" else v.text
        g = {k: (d.get(k) or "").lstrip("'").strip().upper() for k in "ADEFGIJKNO"}
        if not g["D"] or g["D"] == "CALLSIGN":
            continue
        for chieu, cot, cot_kh in (("DEP", "J", "G"), ("ARR", "K", "I")):
            ra.setdefault((g["D"], chieu), []).append(
                {"trang_thai": g["A"], "tu": g["E"], "den": g["F"],
                 "t_raw": g[cot], "t_raw_ke_hoach": g[cot_kh], "loai": g["O"]})
    for v in ra.values():
        v.sort(key=lambda r: giay_lai(r["t_raw"]) if giay_lai(r["t_raw"]) is not None
               else 10 ** 9)
    return ra


def giay_lai(s: str):
    if not re.fullmatch(r"\d{6}", s or ""):
        return None
    dd, hh, mm = int(s[:2]), int(s[2:4]), int(s[4:6])
    if hh > 23 or mm > 59:
        return None
    return (dd - 21) * 86400 + hh * 3600 + mm * 60


def nguong_aip_lai(icao: str) -> dict:
    """Doc THANG tu nguon AIP AD 2.12 — khong qua bo sinh."""
    d = json.loads((FTS / "data/runway_geometry/nguong_chc_tu_aip.json")
                   .read_text(encoding="utf-8"))
    return {f"RW{k}": (v["lat"], v["lon"], v["true_brg_deg"], v["dai_cong_bo_m"])
            for k, v in d["san_bay"].get(icao, {}).items()}


def nguong_hinh_hoc_lai(icao: str) -> dict:
    f = FTS / f"data/runway_geometry/{icao}.json"
    if not f.exists():
        return {}
    d = json.loads(f.read_text(encoding="utf-8"))
    if d.get("geometryStatus") != "verified":
        return {}
    return {f"RW{r['designator']}": (r["thresholdLat"], r["thresholdLon"],
                                     r["trueHeadingDeg"], None)
            for r in d.get("runways", [])}


def doc_scn(p: Path) -> tuple[list[tuple[float, str]], dict]:
    """(thoi diem, lenh) + {callsign: {chieu, rwy, mo_ta}} tu dong chu thich."""
    dong, nhan = [], {}
    re_nhan = re.compile(r"^#\s*(\S+)\s+(ARR|DEP)\s+(\S+)\s+(\S+)\s*\|\s*(.*)$")
    for ln in p.read_text(encoding="utf-8").splitlines():
        if ">" not in ln:
            continue
        tp, cmd = ln.split(">", 1)
        h, m, s = tp.split(":")
        t = float(h) * 3600 + float(m) * 60 + float(s)
        cmd = cmd.strip()
        mm = re_nhan.match(cmd)
        if mm:
            nhan[mm.group(1)] = {"chieu": mm.group(2), "icao": mm.group(3),
                                 "rwy": mm.group(4), "mo_ta": mm.group(5), "t": t}
            continue
        if cmd.startswith("#"):
            continue
        dong.append((t, cmd))
    return dong, nhan


def tach_chuyen(dong) -> dict[str, dict]:
    """Gom lenh theo callsign: CRE + chuoi ADDWPT + SPD."""
    ra: dict[str, dict] = {}
    for t, cmd in dong:
        tk = cmd.split()
        if tk[0].upper() == "CRE":
            a = cmd[4:].split(",")
            ra[a[0].strip().upper()] = {
                "t_cre": t, "loai": a[1].strip().upper(),
                "lat": float(a[2]), "lon": float(a[3]), "hdg": float(a[4]),
                "alt": float(a[5]), "spd": float(a[6]), "wpt": [], "spd_lenh": []}
        elif len(tk) >= 3 and tk[1].upper() == "ADDWPT":
            acid = tk[0].upper()
            if acid in ra:
                a = tk[2].split(",")
                ra[acid]["wpt"].append({
                    "lat": float(a[0]), "lon": float(a[1]),
                    "alt": float(a[2]) if len(a) > 2 and a[2] else None,
                    "spd": float(a[3]) if len(a) > 3 and a[3] else None,
                    "so_truong": len(a)})
        elif len(tk) >= 3 and tk[1].upper() == "SPD":
            if tk[0].upper() in ra:
                ra[tk[0].upper()]["spd_lenh"].append(float(tk[2]))
        elif tk and tk[0].upper() == "MOVE":
            a = cmd[4:].split(",")
            acid = a[0].strip().upper()
            if acid in ra:
                ra[acid].setdefault("move", []).append(
                    (t, float(a[1]), float(a[2]), float(a[5])))
    return ra


# ------------------------------------------------------------------- phan A
def phan_A(icao: str) -> dict:
    scn = RA_DIR / f"MANG-{icao}-21122026.scn"
    plan = json.loads((RA_DIR / f"MANG-{icao}-21122026.plan.json")
                      .read_text(encoding="utf-8"))
    dong, nhan = doc_scn(scn)
    ch = tach_chuyen(dong)
    print(f"\n=== {icao}: {scn.name} ({scn.stat().st_size} byte, {len(dong)} lenh, "
          f"{len(ch)} tau) ===")

    ghi("A0", len(ch) == plan["tong"]["chuyen"],
        f"So tau trong .scn = so chuyen trong plan: {len(ch)}/{plan['tong']['chuyen']}")

    # A1 — moi ADDWPT phai co DU 4 truong (lat,lon,alt,spd).
    thieu = [(a, w["so_truong"]) for a, c in ch.items() for w in c["wpt"]
             if w["so_truong"] != 4 or w["alt"] is None or w["spd"] is None]
    ghi("A1", not thieu,
        f"Moi ADDWPT du 4 truong lat,lon,alt,spd ({sum(len(c['wpt']) for c in ch.values())} "
        f"waypoint)" + (f"; thieu: {thieu[:3]}" if thieu else ""))

    # A2 — do cao don dieu theo chieu bay.
    xau = []
    for a, c in ch.items():
        chieu = nhan.get(a, {}).get("chieu")
        alts = [c["alt"]] + [w["alt"] for w in c["wpt"]]
        if chieu == "ARR":
            alts = alts[:-1]        # diem chay xa ghim 0 ft, khong tinh
            if any(alts[i] > alts[i - 1] + 600 for i in range(1, len(alts))):
                xau.append((a, "ARR tang > 600 ft"))
        elif chieu == "DEP":
            if any(alts[i] < alts[i - 1] - 600 for i in range(1, len(alts))):
                xau.append((a, "DEP giam > 600 ft"))
    ghi("A2", not xau, "Do cao don dieu theo chieu bay (dung sai 600 ft = du tru "
        "chinh sach)" + (f"; {len(xau)} tau, vd {xau[:2]}" if xau else ""))

    # A3 — chuoi DEN ket thuc dung nguong, do bang NGUON DOC LAP.
    ng_aip, ng_hh = nguong_aip_lai(icao), nguong_hinh_hoc_lai(icao)
    rwy_a = "RW" + plan["duong_chc"]["arr"]
    thr = ng_hh.get(rwy_a) or ng_aip.get(rwy_a)
    lech_nguon = None
    if rwy_a in ng_aip and rwy_a in ng_hh:
        lech_nguon = hav(ng_aip[rwy_a][:2], ng_hh[rwy_a][:2])
    ghi("A3a", thr is not None,
        f"Co toa do nguong {rwy_a} tu nguon doc lap"
        + (f"; hai nguon lech {lech_nguon:.0f} m" if lech_nguon is not None else ""))
    if thr:
        xa = []
        for a, c in ch.items():
            if nhan.get(a, {}).get("chieu") != "ARR" or len(c["wpt"]) < 2:
                continue
            # Diem ap chot (truoc diem chay xa) phai la nguong HOAC nam qua
            # nguong tren tim duong CHC. MAPT cua mot so IAP chinh la diem
            # nguong DOI CHO (VVVH `RW35D`, cach nguong AIP 302 m doc tim) —
            # do la hinh hoc CONG BO, khong phai loi. Do bang doc/ngang tim.
            pt = (c["wpt"][-2]["lat"], c["wpt"][-2]["lon"])
            d = hav(pt, thr[:2])
            db = math.radians((brg(thr[:2], pt) - thr[2] + 180) % 360 - 180)
            doc, ngang = d * math.cos(db), abs(d * math.sin(db))
            if ngang > 50.0 or not (-50.0 <= doc <= 500.0):
                xa.append((a, round(doc), round(ngang)))
        ghi("A3b", not xa, f"Chuoi DEN ket thuc tai nguong {rwy_a} (doc tim "
            f"-50..+500 m, lech ngang <= 50 m)"
            + (f"; {len(xa)} tau lech (doc, ngang) m: {xa[:3]}" if xa else ""))

    # A4 — diem roi dat cua chuyen DI nam TREN duong CHC.
    rwy_d = "RW" + plan["duong_chc"]["dep"]
    thr_d = ng_hh.get(rwy_d) or ng_aip.get(rwy_d)
    if thr_d:
        dai = (ng_aip.get(rwy_d) or (None, None, None, None))[3]
        ngoai, n_lan = [], 0
        for a, c in ch.items():
            if nhan.get(a, {}).get("chieu") != "DEP":
                continue
            # Co pha lan thi tau xuat hien tai BEN DO, khong phai tren duong CHC;
            # diem phai kiem la vi tri lenh MOVE CUOI (diem cho truoc duong CHC).
            mv = c.get("move")
            if mv:
                n_lan += 1
                p = (mv[-1][1], mv[-1][2])
            else:
                p = (c["lat"], c["lon"])
            d = hav(p, thr_d[:2])
            db = abs((brg(thr_d[:2], p) - thr_d[2] + 180) % 360 - 180)
            ngang = d * math.sin(math.radians(db))
            # Diem cho nam CANH duong CHC chu khong tren tim: noi long lech ngang
            # cho tau co pha lan (vach dung cho cach tim 70-120 m tuy san).
            gh_ngang = 130.0 if mv else 30.0
            if ngang > gh_ngang or (dai and d > dai):
                ngoai.append((a, round(ngang), round(d)))
        ghi("A4", not ngoai,
            f"Chuyen DI bat dau dung cho: {n_lan} tau co pha lan kiem tai diem "
            f"cho (lech ngang <= 130 m), {len(ch) - n_lan} tau con lai kiem tai "
            f"diem roi dat tren tim {rwy_d} (<= 30 m); ca hai phai trong chieu "
            f"dai cong bo ({dai} m)"
            + (f"; {len(ngoai)} tau sai, vd {ngoai[:3]}" if ngoai else ""))

    # A5 — thoi diem khop GIO THUC TE doc lai tu xlsx.
    fpl = fpl_lai()

    def goc_cua(a: str, chieu: str) -> str:
        """Acid -> callsign goc. CHI tach hau to `X<n>` khi acid day du KHONG co
        trong ke hoach bay: `SJX703` la callsign THAT, `VNC919X2` thi khong."""
        if (a, chieu) in fpl:
            return a
        m = re.fullmatch(r"(.+?)X(\d+)", a)
        return m.group(1) if m and (m.group(1), chieu) in fpl else a

    # Gom theo (callsign goc, chieu) roi doi chieu BIJECTION voi ke hoach bay:
    # so tau phai bang so dong khong bi huy, va khi xep theo thoi gian thi tung
    # cap phai khop. Doi chieu tung cai mot khong phat hien duoc gan nham luot.
    nhom: dict[tuple[str, str], list[str]] = {}
    for a in ch:
        n = nhan.get(a)
        if n:
            nhom.setdefault((goc_cua(a, n["chieu"]), n["chieu"]), []).append(a)
    sai_t, huy, thieu_fpl, dung_ke_hoach = [], [], [], []

    def thoi_diem_cham_banh(c: dict) -> float:
        tt, prev, v = 0.0, (c["lat"], c["lon"]), c["spd"]
        for w in c["wpt"]:
            tt += hav(prev, (w["lat"], w["lon"])) / NM_M / max(v, 30.0) * 3600.0
            prev, v = (w["lat"], w["lon"]), (w["spd"] or v)
        if len(c["wpt"]) >= 2:      # diem chay xa nam SAU nguong, tru ra
            tt -= hav((c["wpt"][-2]["lat"], c["wpt"][-2]["lon"]),
                      (c["wpt"][-1]["lat"], c["wpt"][-1]["lon"])) / NM_M \
                  / max(c["wpt"][-2]["spd"] or 140.0, 30.0) * 3600.0
        return c["t_cre"] + tt

    for (goc, chieu), acids in nhom.items():
        moi = fpl.get((goc, chieu), [])
        if not moi:
            thieu_fpl += acids
            continue
        # Moi dong FPL sinh MOT luot DEP o san `tu` va MOT luot ARR o san `den`.
        # Loc theo dung san bay dang xet, neu khong thi mot callsign bay
        # VVDN->VVNB->VVDN bi dem hai dong ARR o CA HAI san.
        song = [r for r in moi if r["trang_thai"] != "CNL"
                and (r["den"] if chieu == "ARR" else r["tu"]) == icao]
        if not song:
            huy += acids
            continue
        if len(acids) != len(song):
            thieu_fpl.append(f"{goc}/{chieu}: {len(acids)} tau vs {len(song)} dong FPL")
            continue
        acids.sort(key=lambda a: ch[a]["t_cre"])
        for a, r in zip(acids, song):
            t_that = giay_lai(r["t_raw"])
            nguon_t = "thuc te"
            if t_that is None:
                t_that = giay_lai(r["t_raw_ke_hoach"])
                nguon_t = "ke hoach"
                dung_ke_hoach.append(a)
            if t_that is None:
                sai_t.append((a, "khong co ca gio thuc te lan gio ke hoach"))
                continue
            if chieu == "DEP":
                # Co pha lan thi ATD la luc TOI DIEM CHO (lenh MOVE cuoi), con
                # CRE la luc ROI BEN — som hon dung bang thoi gian lan.
                mv = ch[a].get("move")
                t_do = mv[-1][0] if mv else ch[a]["t_cre"]
                if abs(t_do - t_that) > 2.5:
                    sai_t.append((a, f"{'MOVE cuoi' if mv else 'CRE'} {t_do:.0f} "
                                     f"!= {nguon_t} {t_that}"))
            else:
                tcb = thoi_diem_cham_banh(ch[a])
                if abs(tcb - t_that) > 120.0:
                    sai_t.append((a, f"cham banh uoc tinh {tcb:.0f} != {nguon_t} "
                                     f"{t_that} (lech {abs(tcb - t_that):.0f} s)"))
    ghi("A5a", not huy, "Khong chuyen nao trang thai CNL (bi huy) lot vao kich ban"
        + (f"; {len(huy)} chuyen: {huy[:5]}" if huy else ""))
    ghi("A5b", not thieu_fpl, "Moi callsign trong .scn doi chieu 1-1 voi so dong "
        "khong bi huy cua ke hoach bay"
        + (f"; {len(thieu_fpl)} truong hop: {thieu_fpl[:5]}" if thieu_fpl else ""))
    ghi("A5c", not sai_t, "Thoi diem khop gio doc lai tu xlsx (DEP: CRE = ATD "
        "+-1,5 s; ARR: cham banh uoc tinh = ATA +-120 s)"
        + (f"; {len(dung_ke_hoach)} chuyen phai dung GIO KE HOACH vi xlsx khong "
           f"ghi gio thuc te" if dung_ke_hoach else "")
        + (f"; {len(sai_t)} tau lech, vd {sai_t[:3]}" if sai_t else ""))

    # A6 — loai tau phai giai duoc trong BADA. Engine giai qua SYNONYM.NEW
    # (`bluesky/traffic/performance/bada/coeff_bada.py` dong 79: `synonyms.get`),
    # nen GLF6 -> GLEX__ la hop le du khong co tep GLF6.OPF. Kiem theo DUNG co
    # che cua engine, khong chat hon.
    bada = {f.split(".")[0]
            for f in os.listdir(FTS / "bluesky/resources/performance/BADA")
            if f.endswith(".OPF")}
    syn: dict[str, str] = {}
    for ln in (FTS / "bluesky/resources/performance/BADA/SYNONYM.NEW").read_text(
            encoding="latin-1").splitlines():
        if ln.startswith(("CD", "CF")):
            tk = ln.rstrip("/").split()
            if len(tk) >= 5:
                syn[tk[2]] = tk[-2] if tk[-1] in ("Y", "N") else tk[-1]

    def giai_duoc(m: str) -> bool:
        return (m in bada or f"{m}__" in bada or f"{m}_" in bada
                or syn.get(m) in bada)

    loai_co = {c["loai"] for c in ch.values()}
    khong = sorted(m for m in loai_co if not giai_duoc(m))
    qua_syn = sorted(m for m in loai_co
                     if m not in bada and f"{m}__" not in bada and giai_duoc(m))
    ghi("A6", not khong, f"Moi loai tau giai duoc trong BADA ({len(loai_co)} loai"
        + (f", {len(qua_syn)} loai qua SYNONYM.NEW: "
           f"{', '.join(f'{m}->{syn[m]}' for m in qua_syn)}" if qua_syn else "")
        + ")" + (f"; KHONG giai duoc: {khong}" if khong else ""))

    # A7 — toc do khong vuot tran AIP cong bo CUA DUNG PTB MA CHUYEN DO BAY.
    # Doi chieu theo toa do tren MOI PTB la SAI: NOCKA cua VVDN nam tren 8 STAR
    # nhung chi `KUMUN 2L` cong bo `-410` (221 kt); 7 STAR con lai khong co tran
    # nao tai do. Tieu chi cu bao 55 vi pham deu la bao dong gia.
    from WebATM.server.ptb_resolver import tap_hieu_luc
    t_ptb = tap_hieu_luc(icao, RULES["ngay_hieu_luc_ptb"])
    # Mot fix co the xuat hien o NHIEU chang cua cung mot PTB, co chang co tran
    # co chang khong: TAWAN la chang 50 cua STAR BUNTA 2K (khong tran) va dong
    # thoi la IAF cua RNP Z 35L (`-390` = 211 kt). Chuyen vao IAP tai TAMLA thi
    # khong bay chang IAF do, nen 211 kt khong rang buoc no. Lay tran NOI LONG
    # NHAT (chang khong ghi tran = khong gioi han) de khong bao dong gia; vi
    # pham that — moi chang nhac toi fix deu co tran — van bi bat.
    theo_ptb: dict[str, dict[str, float | None]] = {}
    for p in t_ptb.procedures:
        m: dict[str, float | None] = {}
        for s in p.get("segments") or []:
            for lg in s.get("legs") or []:
                w = t_ptb.waypoints.get(lg.get("fix") or "")
                if not w:
                    continue
                k = f"{w['lat']:.4f},{w['lon']:.4f}"
                v = (lg.get("speed") or {}).get("kt")
                v = float(v) if v else None
                if k in m:
                    m[k] = None if (m[k] is None or v is None) else max(m[k], v)
                else:
                    m[k] = v
        theo_ptb[p["id"]] = m
    ptb_cua = {c["callsign"]: c.get("ptb") or [] for c in plan["chuyen"]}
    vuot, n_tran = [], 0
    for a, c in ch.items():
        tran: dict[str, float | None] = {}
        for pid in ptb_cua.get(a, []):
            for k, v in theo_ptb.get(pid, {}).items():
                if k in tran:
                    tran[k] = None if (tran[k] is None or v is None) else max(tran[k], v)
                else:
                    tran[k] = v
        tran = {k: v for k, v in tran.items() if v is not None}
        n_tran += len(tran)
        for w in c["wpt"]:
            k = f"{w['lat']:.4f},{w['lon']:.4f}"
            if k in tran and w["spd"] and w["spd"] > tran[k] + 1:
                vuot.append((a, k, w["spd"], tran[k]))
    ghi("A7", not vuot, f"Khong waypoint nao vuot tran toc do AIP cua chinh PTB "
        f"ma chuyen do bay ({n_tran} luot diem co tran)"
        + (f"; {len(vuot)} vi pham, vd {vuot[:3]}" if vuot else ""))

    # A8 — so lieu phan bo theo gio (de doi chieu voi bao cao ATWI).
    gio: dict[int, int] = {}
    for a, c in ch.items():
        gio[int(c["t_cre"] // 3600)] = gio.get(int(c["t_cre"] // 3600), 0) + 1
    dinh = max(gio.items(), key=lambda kv: kv[1]) if gio else (0, 0)
    ghi("A8", None, f"Phan bo theo gio: {len(gio)} khung gio co tau, dong nhat "
        f"{dinh[0]:02d}:00 UTC voi {dinh[1]} tau xuat hien")
    return {"plan": plan, "ch": ch, "nhan": nhan, "thr": thr, "thr_d": thr_d}


# ------------------------------------------------------------------- phan B
def cat_cua_so(icao: str, t0: float, t1: float) -> tuple[Path, set[str]]:
    """Cat mot cua so gio va DOI MOC VE 0 -> tep kiem chung rieng."""
    src = RA_DIR / f"MANG-{icao}-21122026.scn"
    dong, nhan = doc_scn(src)
    giu = {a for a, n in nhan.items() if t0 <= n["t"] < t1}
    out, nho = [], None
    for ln in src.read_text(encoding="utf-8").splitlines():
        if ">" not in ln:
            continue
        tp, cmd = ln.split(">", 1)
        h, m, s = tp.split(":")
        t = float(h) * 3600 + float(m) * 60 + float(s)
        if cmd.strip().startswith("#"):
            continue
        tk = cmd.split()
        # `CRE` va `MOVE` dat callsign SAU ten lenh; cac lenh khac dung tien to
        # callsign. Lay `tk[0]` cho moi truong hop lam MOVE bi nhan nham la
        # callsign "MOVE" va BI LOAI SACH khoi tep cat — do duoc: phep kiem pha
        # lan bao "cua so khong co chuyen DI nao dang lan" du kich ban co 141.
        acid = (cmd.split(" ", 1)[1].split(",")[0].strip().upper()
                if tk[0].upper() in ("CRE", "MOVE") and len(tk) > 1
                else tk[0].upper())
        if tk[0].upper() in ("DTMULT", "CDMETHOD", "RESO"):
            out.append((0.0, cmd.strip()))
            continue
        if acid not in giu:
            continue
        nho = t if nho is None else min(nho, t)
        out.append((t, cmd.strip()))
    nho = nho or 0.0
    out = [(max(0.0, t - nho) if t > 0 else t, c) for t, c in out]
    out.sort(key=lambda x: x[0])
    # Tien to `_` theo quy uoc cua du an: tep helper khong hien trong
    # danh sach khoi chay cua giao dien (scenarios_api.collect_visible_scenarios
    # loai tep co stem bat dau bang `_`), nhung `IC` van nap duoc.
    tep = RA_DIR / f"_KIEMCHUNG-{icao}.scn"
    tep.write_text("\n".join(
        f"{int(t // 3600):02d}:{int(t % 3600 // 60):02d}:{t % 60:06.3f}>{c}"
        for t, c in out) + "\n", encoding="utf-8", newline="\n")
    return tep, giu


def chay_headless(ten_scn: str, t_max: float, t_cre_cuoi: float = 0.0) -> dict[str, list]:
    """Chay mo phong headless, lay mau 2 s mot lan.

    `t_cre_cuoi`: thoi diem lenh CRE cuoi cung. KHONG duoc dung vong lap chi vi
    het tau: giua mot chuyen di da roi khoi TMA va chuyen den ke tiep co the co
    khoang trong hang chuc phut (VVBM: 36 phut). Dung som lam tau sau khong bao
    gio duoc tao, va phep kiem bao "thieu tau" — bao dong gia do chinh bo do.
    """
    os.chdir(FTS)
    sys.path.insert(0, str(FTS))
    import bluesky as bs
    bs.init(mode="sim", detached=True)
    bs.stack.stack(f"IC {ten_scn}")
    bs.sim.op()
    vet: dict[str, list] = {}
    nxt, co_tau = 0.0, False
    while bs.sim.simt < t_max:
        bs.sim.step()
        if bs.traf.ntraf:
            co_tau = True
        elif co_tau and bs.sim.simt > t_cre_cuoi + 120:
            break
        if bs.sim.simt < nxt:
            continue
        nxt += 2.0
        for i, acid in enumerate(bs.traf.id):
            vet.setdefault(acid, []).append(
                (round(float(bs.sim.simt), 1), float(bs.traf.lat[i]),
                 float(bs.traf.lon[i]), float(bs.traf.alt[i]) / FT_M,
                 float(bs.traf.cas[i]) / KT_MS, float(bs.traf.gs[i]) / KT_MS))
    return vet


def phan_B(icao: str, A: dict, cua_so, t_max: float) -> None:
    plan = A["plan"]
    if cua_so:
        t0, t1 = cua_so
    else:
        # Chon khung gio dong nhat MA CO CA hai chieu — khung chi co mot chieu
        # khong kiem duoc ca B3 lan B4.
        gio: dict[int, dict[str, int]] = {}
        for a, c in A["ch"].items():
            g = int(c["t_cre"] // 3600)
            gio.setdefault(g, {"ARR": 0, "DEP": 0})[A["nhan"][a]["chieu"]] += 1
        ca_hai = {g: v for g, v in gio.items() if v["ARR"] and v["DEP"]}
        nguon = ca_hai or gio
        g = max(nguon.items(), key=lambda kv: kv[1]["ARR"] + kv[1]["DEP"])[0] if nguon else 0
        t0, t1 = g * 3600.0, (g + 1) * 3600.0
    tep, giu = cat_cua_so(icao, t0, t1)
    print(f"\n--- Phan B: cua so {int(t0//3600):02d}:{int(t0%3600//60):02d}–"
          f"{int(t1//3600):02d}:{int(t1%3600//60):02d} UTC, {len(giu)} tau, "
          f"moc doi ve 0 (chi de kiem chung ky thuat) ---")
    if not giu:
        ghi("B0", False, "Cua so khong co tau nao")
        return
    ghi("B0", None, f"Cua so mo phong {int(t0 // 3600):02d}:{int(t0 % 3600 // 60):02d}"
                    f"-{int(t1 // 3600):02d}:{int(t1 % 3600 // 60):02d} UTC, "
                    f"{len(giu)} tau (moc doi ve 0 de chay headless)")
    t_cre_cuoi = max((t for t, c in doc_scn(tep)[0] if c.split()[0].upper() == "CRE"),
                     default=0.0)
    vet = chay_headless(f"mang_21122026/{tep.stem}", t_max, t_cre_cuoi)
    (RA_DIR / f"_KIEMCHUNG-{icao}.track.json").write_text(
        json.dumps(vet, separators=(",", ":")), encoding="utf-8")

    ghi("B1", set(vet) == giu,
        f"Moi tau trong cua so xuat hien trong mo phong: {len(vet)}/{len(giu)}"
        + (f"; thieu {sorted(giu - set(vet))[:5]}" if giu - set(vet) else ""))

    # B2 — khong tau nao "troi": do bang DICH CHUYEN giua hai mau, khong dung
    # toc do tuc thoi cua engine (bay do dac 4.4).
    troi = []
    for a, v in vet.items():
        for p, q in zip(v, v[1:]):
            dt = q[0] - p[0]
            if dt <= 0:
                continue
            kt = hav((p[1], p[2]), (q[1], q[2])) / NM_M / dt * 3600.0
            if kt > 650:
                troi.append((a, q[0], round(kt)))
                break
    ghi("B2", not troi, "Khong tau nao troi (toc do tinh tu dich chuyen giua hai "
        "mau <= 650 kt)" + (f"; {len(troi)} tau, vd {troi[:3]}" if troi else ""))

    # B3 — chuyen DEN phai ha den gan nguong. MOC MAT DAT lay tu CHINH LO TRINH
    # (cao do waypoint cuoi = mat duong CHC) chu khong tu `cao_do_san_bay_ft`:
    # airports.dat khong co VVDH/VVDL/VVRG/VVTX/VVVD nen moc do bang 0, va VVDL
    # (san cao 3.153 ft) bi bao "con 3.267 ft AGL" trong khi tau da o dung cao
    # do nguong — bao dong gia do chinh bo do.
    bang, kem = [], []
    for a in sorted(giu):
        if A["nhan"][a]["chieu"] != "ARR" or a not in vet or not A["ch"][a]["wpt"]:
            continue
        mat = A["ch"][a]["wpt"][-1]["alt"] or 0.0
        v = vet[a]
        d_min, cao_cuoi = 1e9, None
        for m in v:
            d = hav((m[1], m[2]), A["thr"][:2]) / NM_M
            if d < d_min:
                d_min, cao_cuoi = d, m[3] - mat
        bang.append((a, round(hav((v[0][1], v[0][2]), A["thr"][:2]) / NM_M, 1),
                     round(v[0][3]), round(d_min, 2), round(cao_cuoi), round(mat)))
        if d_min > 0.6 or cao_cuoi > 120:
            kem.append((a, round(d_min, 2), round(cao_cuoi)))
    # Cua so khong co chuyen DEN nao thi phep kiem KHONG AP DUNG, khong phai
    # KHONG DAT: VVVD chi sinh duoc mot luot cat canh (san chi co ILS U 03
    # truyen thong nen khong dung duoc chuoi tiep can) — bao "0 tau khong dat"
    # la bao dong gia.
    co_arr = any(A["nhan"][a]["chieu"] == "ARR" for a in giu)
    ghi("B3", None if not co_arr else not kem,
        (f"Chuyen DEN ha toi nguong: {len(bang)} tau, tat ca toi trong 0,6 NM va "
         f"<= 120 ft tren mat duong CHC"
         + (f"; {len(kem)} tau khong dat: {kem[:4]}" if kem else ""))
        if co_arr else "Cua so khong co chuyen DEN nao — khong ap dung")
    for b in bang[:8]:
        print(f"       {b[0]:9s} tha {b[1]:6.1f} NM / {b[2]:6d} ft -> gan nhat "
              f"{b[3]:5.2f} NM / {b[4]:5d} ft tren mat CHC ({b[5]} ft MSL)")

    # B4 — chuyen DI phai roi dat va leo.
    bang_d, kem_d = [], []
    for a in sorted(giu):
        if A["nhan"][a]["chieu"] != "DEP" or a not in vet:
            continue
        v = vet[a]
        cao = max(m[3] for m in v) - v[0][3]      # so voi cao do luc roi dat
        xa = max(hav((m[1], m[2]), A["thr_d"][:2]) for m in v) / NM_M
        bang_d.append((a, round(cao), round(xa, 1)))
        if cao < 1000:
            kem_d.append((a, round(cao)))
    co_dep = any(A["nhan"][a]["chieu"] == "DEP" for a in giu)
    ghi("B4", None if not co_dep else (not kem_d and bool(bang_d)),
        (f"Chuyen DI roi dat va leo > 1.000 ft AGL: {len(bang_d)} tau"
         + (f"; {len(kem_d)} tau khong dat: {kem_d[:4]}" if kem_d else ""))
        if co_dep else "Cua so khong co chuyen DI nao — khong ap dung")
    for b in bang_d[:8]:
        print(f"       {b[0]:9s} leo toi {b[1]:6d} ft AGL, xa nhat {b[2]:5.1f} NM")

    # B5 — khong tau nao dung yen giua chung (loai tau da xong nhiem vu).
    dung = []
    for a, v in vet.items():
        if len(v) < 10:
            continue
        cuoi = v[-1]
        # Moc mat dat = cao do waypoint cuoi cua chinh tau do (mat duong CHC);
        # chuyen DI khong co moc thi lay cao do luc xuat hien.
        wpt = A["ch"].get(a, {}).get("wpt") or []
        mat_a = (wpt[-1]["alt"] if wpt and wpt[-1]["alt"] is not None else v[0][3])
        if cuoi[3] - mat_a > 200:       # con dang bay ma khong nhuc nhich
            xa = max(hav((m[1], m[2]), (cuoi[1], cuoi[2])) for m in v[-10:])
            if xa < 50:
                dung.append((a, round(cuoi[3])))
    ghi("B5", not dung, "Khong tau nao dang bay ma dung yen (loai tau da cham banh)"
        + (f"; {dung[:4]}" if dung else ""))

    # C — PHA LAN. Do tren VET MO PHONG THAT, khong tren chuoi lenh.
    if any(">MOVE " in l or " MOVE " in l for l in
           (RA_DIR / f"MANG-{icao}-21122026.scn").read_text(encoding="utf-8").splitlines()[:50000]):
        _phan_C(icao, A, giu, vet)

    # B6 — do cao tai fix so voi muc tieu trong .scn.
    lech = []
    for a in sorted(giu):
        if a not in vet:
            continue
        for w in A["ch"][a]["wpt"][:-1]:
            best = min(vet[a], key=lambda m: hav((m[1], m[2]), (w["lat"], w["lon"])))
            if hav((best[1], best[2]), (w["lat"], w["lon"])) < 2000:
                lech.append(abs(best[3] - (w["alt"] or best[3])))
    if lech:
        lech.sort()
        ghi("B6", None, f"Lech do cao tai fix: trung vi {lech[len(lech)//2]:.0f} ft, "
            f"p90 {lech[int(len(lech) * 0.9)]:.0f} ft, lon nhat {lech[-1]:.0f} ft "
            f"({len(lech)} fix)")


def _phan_C(icao: str, A: dict, giu: set, vet: dict) -> None:
    """Pha lan — do tren VET MO PHONG THAT so voi TIM DUONG LAN CONG BO.

    Day la phep kiem chu du an yeu cau. Hai bay do dac cua muc 4.4 deu tranh:
      - Loc theo CUA SO LAN THAT (toc do < 25 kt va con tren mat dat), neu khong
        thi pha chay da va pha bay deu bi tinh vao do lech tim duong lan va cho
        so vo nghia (duong CHC cach moi duong lan hang tram met).
      - Do "troi" bang DICH CHUYEN giua hai mau, khong dung toc do tuc thoi cua
        engine: tai buoc co lenh MOVE, quang duong dich tau bi quy ra toc do cua
        mot buoc 0,05 s -> engine bao 1021 kt du dich that chi 6,2 m/s.
    """
    sys.path.insert(0, str(HERE))
    from _do_thi_lan import LECH_TIM_TOI_DA_M, DoThiLan
    from shapely.geometry import Point

    g = DoThiLan(icao)

    # CUA SO LAN THAT = tu khi tau xuat hien toi lenh MOVE CUOI CUNG cua chinh no,
    # doc tu tep kiem chung (du lieu, khong phai noi bo cua bo sinh). Loc theo
    # toc do < 25 kt la KHONG DU: dau pha chay da tau cung con cham va con tren
    # mat dat, nen bi tinh vao do lech tim duong lan — do duoc 28,34 m trong khi
    # p99 chi 1,55 m. Day dung la bay do dac muc 4.4: "do lech tim duong lan ma
    # gom ca pha chay da -> duong CHC cach moi duong lan hang tram met -> so vo
    # nghia".
    t_move_cuoi: dict[str, float] = {}
    for t, cmd in doc_scn(RA_DIR / f"KIEMCHUNG-{icao}.scn"
                          if (RA_DIR / f"KIEMCHUNG-{icao}.scn").exists()
                          else RA_DIR / f"_KIEMCHUNG-{icao}.scn")[0]:
        tk = cmd.split()
        if tk and tk[0].upper() == "MOVE":
            a = cmd[4:].split(",")[0].strip().upper()
            t_move_cuoi[a] = max(t_move_cuoi.get(a, 0.0), t)

    lech_all, n_tau, troi = [], 0, []
    for a in sorted(giu):
        if A["nhan"][a]["chieu"] != "DEP" or a not in vet:
            continue
        if a not in t_move_cuoi:
            continue
        mau_lan = [m for m in vet[a] if m[0] <= t_move_cuoi[a]]
        if len(mau_lan) < 5:
            continue
        n_tau += 1
        for m in mau_lan:
            lech_all.append(g.lech_tim_duong_lan_m(m[1], m[2]))
        for p, q in zip(mau_lan, mau_lan[1:]):
            dt = q[0] - p[0]
            if dt <= 0:
                continue
            kt = hav((p[1], p[2]), (q[1], q[2])) / NM_M / dt * 3600.0
            if kt > 40.0:
                troi.append((a, q[0], round(kt)))
                break

    if not n_tau:
        ghi("C0", None, "Cua so khong co chuyen DI nao dang lan — khong ap dung")
        return
    lech_all.sort()
    n = len(lech_all)
    ghi("C1", lech_all[-1] <= LECH_TIM_TOI_DA_M + 2.0,
        f"Vet lan bam TIM DUONG LAN CONG BO: {n_tau} tau, {n} mau; trung vi "
        f"{lech_all[n // 2]:.2f} m, p99 {lech_all[int(n * 0.99)]:.2f} m, lon nhat "
        f"{lech_all[-1]:.2f} m (nguong {LECH_TIM_TOI_DA_M + 2.0:.0f} m)")
    ghi("C2", not troi,
        "Khong tau nao troi khi lan (toc do tinh tu dich chuyen giua hai mau "
        "<= 40 kt)" + (f"; {len(troi)} tau, vd {troi[:3]}" if troi else ""))

    # C3 — phan cach mat dat do tren VET, khong tren lich
    # Yeu cau rieng cho tung cap = nua tong chieu dai hai tau + 20 m (muc 4.2),
    # khong phai mot tri phang: A321 + AT72 doi hoi khac A321 + A321.
    sys.path.insert(0, str(HERE))
    from _gen_mang_21122026 import dai_than_m
    loai = {a: A["ch"][a]["loai"] for a in giu if a in A["ch"]}
    luoi: dict[int, dict] = {}
    for a in sorted(giu):
        if A["nhan"][a]["chieu"] != "DEP" or a not in vet or a not in t_move_cuoi:
            continue
        for m in vet[a]:
            if m[0] <= t_move_cuoi[a]:
                luoi.setdefault(int(round(m[0])), {}).setdefault(a, (m[1], m[2]))
    gan, cap, vi_pham = None, 0, []
    for ti, ds in luoi.items():
        it = sorted(ds.items())
        for i in range(len(it)):
            for j in range(i + 1, len(it)):
                cap += 1
                d = hav(it[i][1], it[j][1])
                yc = (dai_than_m(loai.get(it[i][0], ""))
                      + dai_than_m(loai.get(it[j][0], ""))) / 2.0 + 20.0
                if gan is None or d - yc < gan[0] - gan[4]:
                    gan = (d, ti, it[i][0], it[j][0], yc)
                if d < yc:
                    vi_pham.append((ti, it[i][0], it[j][0], round(d), round(yc)))
    ghi("C3", not vi_pham,
        (f"Phan cach mat dat tren VET: {cap} cap-giay, sat nhat {gan[0]:.0f} m / "
         f"yeu cau {gan[4]:.0f} m giua {gan[2]} va {gan[3]}"
         + (f"; {len(vi_pham)} moc vi pham, vd {vi_pham[:3]}" if vi_pham else "")
         if gan else "Khong cap tau nao cung lan mot luc trong cua so"))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--san", nargs="*", default=None)
    ap.add_argument("--mo-phong", action="store_true")
    ap.add_argument("--cua-so", default=None)
    ap.add_argument("--t-max", type=float, default=7200.0)
    ns = ap.parse_args()
    cs = None
    if ns.cua_so:
        a, b = ns.cua_so.split("-")
        cs = (int(a[:2]) * 3600 + int(a[3:5]) * 60, int(b[:2]) * 3600 + int(b[3:5]) * 60)

    san = ns.san or sorted(
        p.stem[5:9] for p in RA_DIR.glob("MANG-*-21122026.scn"))
    for ic in san:
        n0 = len(KQ)
        A = phan_A(ic)
        if ns.mo_phong:
            phan_B(ic, A, cs, ns.t_max)
        (RA_DIR / f"_KIEMCHUNG-{ic}.ketqua.json").write_text(json.dumps({
            "icao": ic, "co_mo_phong": bool(ns.mo_phong),
            "muc": [{"ma": m, "ket_qua": ("DAT" if k is True else
                                          "KHONG DAT" if k is False else "SO LIEU"),
                     "mo_ta": t} for m, k, t in KQ[n0:]],
            "tong": {"dat": sum(1 for _, k, _ in KQ[n0:] if k is True),
                     "khong_dat": sum(1 for _, k, _ in KQ[n0:] if k is False),
                     "so_lieu": sum(1 for _, k, _ in KQ[n0:] if k is None)},
        }, ensure_ascii=False, indent=1), encoding="utf-8")
    khong = [k for k in KQ if k[1] is False]
    print(f"\n{len(KQ)} muc: {sum(1 for k in KQ if k[1] is True)} DAT, "
          f"{len(khong)} KHONG DAT, {sum(1 for k in KQ if k[1] is None)} so lieu")
    if khong:
        print("KHONG DAT:")
        for k in khong:
            print(f"   {k[0]}: {k[2]}")
    sys.exit(1 if khong else 0)


if __name__ == "__main__":
    main()
