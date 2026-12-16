"""Nap phuong thuc bay Concept V4 tu KMZ 3D chinh thuc vao WebFTS.

Nguon : VVLT_PTB_3D.kmz / VVTS_PTB_3D.kmz (hinh hoc 3D cua nhom thiet ke,
        cao do tuyet doi tung diem, mo ta HTML = nguyen van bang ma hoa)
        + ptb.json (bang ma hoa da parse, de doi chieu cheo va lay IF constraint)
Dich  : GOP THANG vao vatm_procedures_VVLT.geojson / VVTS.geojson va index --
        phuong thuc cu (series 5/AIP) GIU NGUYEN, ten moi (series 9) them vao
        cung mot muc san bay trong Procedures Manager.

Thay the bo VVLTPTB/VVTSPTB truoc day (sinh tong hop tu bang ma hoa):
hinh hoc KMZ la ban chinh thuc cua nhom thiet ke nen dung lam chuan.
Chay lai nhieu lan cho cung ket qua (don sach feature V4 cu truoc khi them).

Rang buoc cao do/toc do ghi theo DUNG schema cua ProcedurePerfPopup
(gan_rang_buoc_hien_thi.py): end_fix, alt_ft/alt_type/alt_raw,
alt_lower_ft/alt_upper_ft (BETWEEN), speed_kt/speed_type/speed_raw,
start_* (rang buoc tai IF dau phuong thuc, gan vao chang ke tiep), perf_src.

Quy uoc hinh hoc tu KMZ:
- Placemark 1 LineString          -> giu nguyen (duong da lam min 3D).
- Nhieu manh NGAN (net dut ve tiep can hut / DF) -> NOI LIEN thanh 1 duong;
  cac manh nam tren cung quy dao, khoang trong chi la kieu ve.
  Danh dau net_dut=true de giu thong tin hien thi.
- Nhieu manh DAI khep kin (>=20 diem) -> MultiLineString: 2 vong cho o 2 bien
  cao do cua cua so (vd -FL120/+7000).
"""
from __future__ import annotations

import argparse
import datetime as _dt
import html as _html
import json
import os
import re
import shutil
import sys
import zipfile
import xml.etree.ElementTree as ET

sys.stdout.reconfigure(encoding="utf-8")

KNS = "{http://www.opengis.net/kml/2.2}"
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
KMZ_DIR_DATA = os.path.join(REPO, "WebATM", "static", "data", "vatm_kmz")
PROC_DIR = os.path.join(KMZ_DIR_DATA, "procedures_by_airport")
INDEX_PATH = os.path.join(KMZ_DIR_DATA, "procedures_index.json")
BACKUP_DIR = os.path.join(KMZ_DIR_DATA, "_backup_procedures_kml_rebuild")

V4_TAG = "PTB-CONCEPT-V4"          # nhan trong folder_path + tien to id
PERF_SRC = "Bang ma hoa PTB Concept V4 + KMZ 3D nhom thiet ke (12/2026, du thao)"

canh_bao: list[str] = []


# ------------------------------------------------------------------ KML utils
def S(tag):
    return tag.split("}")[-1]


def fname(el):
    n = next((c for c in el if S(c.tag) == "name"), None)
    return (n.text or "").strip() if n is not None else ""


def fdesc(el):
    d = next((c for c in el if S(c.tag) == "description"), None)
    return d.text or "" if d is not None else ""


def linestrings(pm):
    """[(coords, closed)] -- coords la [[lon,lat,z], ...]."""
    out = []
    for g in pm.iter():
        if S(g.tag) != "LineString":
            continue
        co = g.find(KNS + "coordinates")
        pts = []
        for tok in (co.text or "").split():
            p = tok.split(",")
            if len(p) >= 2:
                pts.append([float(p[0]), float(p[1]),
                            round(float(p[2]), 1) if len(p) > 2 else 0.0])
        if len(pts) >= 2:
            closed = (abs(pts[0][0] - pts[-1][0]) < 1e-9
                      and abs(pts[0][1] - pts[-1][1]) < 1e-9)
            out.append((pts, closed))
    return out


def merge_parts(parts):
    """Ap quy uoc hinh hoc o docstring -> (geometry, net_dut)."""
    if len(parts) == 1:
        return {"type": "LineString", "coordinates": parts[0][0]}, False
    if all(len(p) >= 20 for p, _ in parts):
        return {"type": "MultiLineString", "coordinates": [p for p, _ in parts]}, False
    joined = []
    for pts, _ in parts:                    # net dut: noi theo thu tu tai lieu
        joined.extend(pts if not joined else pts[0:])
    return {"type": "LineString", "coordinates": joined}, True


# ------------------------------------------------------ mo ta HTML -> du lieu
ROW_RE = re.compile(r"<tr><td>(.*?)</td><td>(.*?)</td></tr>", re.S)


def parse_desc(desc):
    """Bang HTML trong description -> dict truong -> gia tri (da unescape)."""
    out = {}
    for k, v in ROW_RE.findall(desc or ""):
        k = _html.unescape(re.sub(r"<[^>]+>", "", k)).strip()
        v = _html.unescape(re.sub(r"<[^>]+>", "", v)).strip()
        out[k] = v
    m = re.search(r"<b>(.*?)</b>", desc or "")
    if m:
        out["_header"] = _html.unescape(m.group(1)).strip()
    return out


def _alt_one(tok):
    tok = tok.strip()
    m = re.match(r"^FL\s*(\d+)$", tok, re.I)
    if m:
        return int(m.group(1)) * 100
    m = re.match(r"^(\d+)$", tok)
    return int(m.group(1)) if m else None


def alt_props(raw, prefix=""):
    """'@7000' / '+3000' / '-6000' / '-FL120 +7000' -> schema popup."""
    if not raw or raw.strip() in ("–", "-", ""):
        return {}
    found = re.findall(r"([@+\-])\s*(FL\s*\d+|\d+)", raw)
    if not found:
        return {}
    vals = {s: _alt_one(v) for s, v in found}
    out = {f"{prefix}alt_raw": raw.strip()}
    if "@" in vals and vals["@"] is not None:
        out[f"{prefix}alt_type"] = "AT"
        out[f"{prefix}alt_ft"] = vals["@"]
    elif "+" in vals and "-" in vals:
        out[f"{prefix}alt_type"] = "BETWEEN"
        out[f"{prefix}alt_lower_ft"] = vals["+"]
        out[f"{prefix}alt_upper_ft"] = vals["-"]
        out[f"{prefix}alt_ft"] = vals["+"]
    elif "+" in vals:
        out[f"{prefix}alt_type"] = "AT_OR_ABOVE"
        out[f"{prefix}alt_ft"] = vals["+"]
    elif "-" in vals:
        out[f"{prefix}alt_type"] = "AT_OR_BELOW"
        out[f"{prefix}alt_ft"] = vals["-"]
    return out


def speed_props(raw, prefix=""):
    if not raw or raw.strip() in ("–", "-", ""):
        return {}
    m = re.fullmatch(r"\s*-\s*(\d{2,3})\s*", raw)
    if m:                                   # dang don gian '-250'
        return {f"{prefix}speed_kt": int(m.group(1)),
                f"{prefix}speed_type": "AT_OR_BELOW",
                f"{prefix}speed_raw": raw.strip()}
    return {f"{prefix}speed_raw": raw.strip()}   # dang phuc tap: giu nguyen van


def parse_course(v):
    m = re.match(r"^\s*(\d+(?:\.\d+)?)\s*\(\s*(\d+(?:\.\d+)?)\s*\)", v or "")
    return (float(m.group(1)), float(m.group(2))) if m else (None, None)


# ------------------------------------------------------------- doc 1 file KMZ
def read_kmz(path):
    with zipfile.ZipFile(path) as z:
        return ET.fromstring(z.read("doc.kml"))[0]


def leg_features(icao, kind, type_folder, proc_folder, proc_name, ptb_if, ptb_legs):
    """Duyet de quy folder phuong thuc, tra ve list feature chang bay."""
    feats = []

    def walk(el, trail):
        for c in el:
            if S(c.tag) == "Folder":
                nm = fname(c)
                if nm in ("Waypoint", "Path Terminator (hướng, cự ly)"):
                    continue              # diem nhan -- rang buoc lay tu desc
                walk(c, trail + [nm])
            elif S(c.tag) == "Placemark":
                parts = linestrings(c)
                if not parts:
                    continue              # Point nhan tieu de
                geom, net_dut = merge_parts(parts)
                d = parse_desc(fdesc(c))
                nm = fname(c)
                feats.append((nm, trail, d, geom, net_dut))

    walk(proc_folder, [])

    out = []
    for i, (nm, trail, d, geom, net_dut) in enumerate(feats, 1):
        tu, den = d.get("Từ", ""), d.get("Đến", "")
        path = d.get("Path Terminator", "")
        serial = d.get("Serial", "")
        cm, ct = parse_course(d.get("Course °M(°T)", ""))
        dist = d.get("Distance (NM)", "")
        leg_name = (f"{tu}-{den}" if tu and den and not tu.startswith("DER")
                    else (f"{path} {den}" if den else nm))
        props = {
            "name": leg_name,
            "path": path or None,
            "serial": serial or None,
            "course_mag": cm, "course_true": ct,
            "dist_nm": float(dist) if re.fullmatch(r"[\d.]+", dist or "") else None,
            "nav_spec": d.get("Nav Spec") or None,
            "turn": (d.get("Turn direction") or "").strip("–- ") or None,
            "segment": " / ".join(trail) if trail else None,
            "end_fix": den or None,
            **alt_props(d.get("Altitude (FT)", "")),
            **speed_props(d.get("Speed limit (KT)", "")),
            "net_dut": True if net_dut else None,
            "perf_src": PERF_SRC,
            "nguon": f"{icao}_PTB_3D.kmz",
        }
        # rang buoc tai IF dau phuong thuc -> start_* tren chang ke tiep no
        if tu and (proc_name, tu) in ptb_if:
            alt_raw, spd_raw = ptb_if[(proc_name, tu)]
            sp = {**alt_props(alt_raw, "start_"), **speed_props(spd_raw, "start_")}
            if sp:
                props.update(sp, start_fix=tu)

        # BU rang buoc tu bang ma hoa khi mo ta KMZ thieu (phat hien khi kiem
        # chung: mot so leg -250 kt khong duoc in vao desc). Chi bu khi cac
        # ung vien trong bang cho CUNG mot gia tri -- khong doan.
        cands = (ptb_legs.get((proc_name, path, tu or None, den))
                 or [lg for (q, pa, fr, to), v in ptb_legs.items()
                     if q == proc_name and pa == path and to == den for lg in v])
        if cands:
            if "alt_raw" not in props:
                raws = {(lg["alt"] or {}).get("raw") for lg in cands}
                raws.discard(None)
                if len(raws) == 1:
                    bu = alt_props(raws.pop())
                    if bu:
                        props.update(bu, bu_tu_bang_ma_hoa=True)
            if "speed_raw" not in props:
                raws = {(lg["speed"] or {}).get("raw") for lg in cands}
                raws.discard(None)
                if len(raws) == 1:
                    bu = speed_props(raws.pop())
                    if bu:
                        props.update(bu, bu_tu_bang_ma_hoa=True)
        out.append((leg_name, props, geom))
    return out


HOLD_WIN_RE = re.compile(r"Holding\s+(\S+)\s*(.*)$")


def build_airport(icao, kmz_path, ptb):
    doc = read_kmz(kmz_path)
    # Tu bang ma hoa: IF constraint (proc, fix) -> (alt, spd), va bang tra cuu
    # chang (proc, path, from, to) -> [leg] de bu rang buoc khi desc KMZ thieu.
    ptb_if, ptb_legs = {}, {}
    for pr in ptb["airports"][icao]["procedures"]:
        pname = re.sub(r"\s+(DEPARTURE|ARRIVAL)$", "", pr["ten"] or "").strip()
        if not pname:
            m = re.search(r"RNP_Z_\w+?_(\w+)\.docx", pr["nguon"], re.I)
            pname = f"RNP Z RWY {m.group(1).upper()}" if m else pr["nguon"]
        for s in pr["sections"]:
            prev = None
            for lg in s["legs"]:
                if lg["path"] == "IF" and lg["wpt"] and (lg["alt"] or lg["speed"]):
                    a = (lg["alt"] or {}).get("raw", "")
                    v = (lg["speed"] or {}).get("raw", "")
                    ptb_if.setdefault((pname, lg["wpt"]), (a, v))
                if lg["path"] in ("TF", "CF", "DF", "HM") and lg["wpt"]:
                    ptb_legs.setdefault((pname, lg["path"], prev, lg["wpt"]), []).append(lg)
                if lg["wpt"]:
                    prev = lg["wpt"]

    feats, index = [], {"SID": {}, "STAR": {}, "IAP": {}, "HOLDING": {}}
    seq = {}
    hm_cho_doi = {}        # icao -> {fix}: HM da bo khoi STAR, phai co HOLDING rieng

    def add(kind, pname, leg_name, props, geom, folder):
        seq[pname] = seq.get(pname, 0) + 1
        fid = f"{icao}_V4_{kind}_{re.sub(r'[^A-Z0-9]+', '-', pname.upper()).strip('-')}_{seq[pname]:03d}"
        feats.append({
            "type": "Feature",
            "properties": {
                "id": fid,
                "procedure_name": pname, "procedure_type": kind,
                "airport_icao": icao,
                "folder_path": folder,
                **{k: v for k, v in props.items() if v is not None},
            },
            "geometry": geom,
        })
        index[kind].setdefault(pname, []).append(fid)

    for f1 in doc:
        if S(f1.tag) != "Folder":
            continue
        n1 = fname(f1)
        if n1.startswith("SID"):
            for f2 in f1:
                if S(f2.tag) != "Folder":
                    continue
                proc = fname(f2)
                pname = re.sub(r"\s+DEPARTURE$", "", proc).strip()
                for leg_name, props, geom in leg_features(icao, "SID", n1, f2, pname, ptb_if, ptb_legs):
                    add("SID", pname, leg_name, props, geom,
                        f"{icao}/{V4_TAG}/{n1}/{proc}/{props.get('segment') or ''}")
        elif n1 == "STAR":
            for f2 in f1:
                if S(f2.tag) != "Folder":
                    continue
                proc = fname(f2)
                if proc == "Holding procedures":
                    for f3 in f2:
                        if S(f3.tag) != "Folder":
                            continue
                        m = HOLD_WIN_RE.match(fname(f3))
                        if not m:
                            continue
                        fix, win = m.group(1), m.group(2).strip()
                        hname = f"Holding {fix}"
                        for pm in f3:
                            if S(pm.tag) != "Placemark":
                                continue
                            parts = linestrings(pm)
                            if not parts:
                                continue
                            geom, net_dut = merge_parts(parts)
                            props = {
                                "name": hname, "path": "HM", "end_fix": fix,
                                "segment": win or None,
                                **alt_props(win),
                                "net_dut": True if net_dut else None,
                                "perf_src": PERF_SRC,
                                "nguon": f"{icao}_PTB_3D.kmz",
                            }
                            add("HOLDING", hname, hname, props, geom,
                                f"{icao}/{V4_TAG}/HOLDING/{fname(f3)}")
                    continue
                pname = re.sub(r"\s+ARRIVAL$", "", proc).strip()
                for leg_name, props, geom in leg_features(icao, "STAR", n1, f2, pname, ptb_if, ptb_legs):
                    # Tach vong cho khoi STAR (yeu cau 2026-12-15): leg HM cuoi
                    # STAR trung hinh voi muc HOLDING rieng ("Holding <fix>"),
                    # nen STAR chi giu tuyen bay; racetrack chi nam o HOLDING.
                    if props.get("path") == "HM":
                        hm_cho_doi.setdefault(icao, set()).add(props.get("end_fix"))
                        continue
                    add("STAR", pname, leg_name, props, geom,
                        f"{icao}/{V4_TAG}/STAR/{proc}/{props.get('segment') or ''}")
        elif n1.startswith("IAP"):
            for f2 in f1:
                if S(f2.tag) != "Folder":
                    continue
                proc = fname(f2)                      # 'RNP Z RWY 05L'
                pname = proc.replace("RWY ", "RWY")   # 'RNP Z RWY05L' nhu bo cu
                for leg_name, props, geom in leg_features(icao, "IAP", n1, f2, proc, ptb_if, ptb_legs):
                    # Tach vong cho tiep can hut khoi IAP (yeu cau 2026-12-15):
                    # racetrack HM chuyen sang muc HOLDING rieng "Holding <fix>
                    # (IAP)" -- ten khac voi vong cho duong dai cung fix vi dai
                    # cao do khac nhau (vd AKVUK +5000 vs -FL120/+7000).
                    if props.get("path") == "HM":
                        fix = props.get("end_fix") or "?"
                        hname = f"Holding {fix} (IAP)"
                        props["segment"] = f"Tiep can hut {pname}" + (
                            f" ({props['alt_raw']})" if props.get("alt_raw") else "")
                        add("HOLDING", hname, hname, props, geom,
                            f"{icao}/{V4_TAG}/HOLDING/{hname}")
                        continue
                    add("IAP", pname, leg_name, props, geom,
                        f"{icao}/{V4_TAG}/IAP/{proc}/{props.get('segment') or ''}")
        # 'Đường CHC' / 'Danh mục waypoint': da co trong overlay + Full Wpts List

    # Moi vong cho vua tach khoi STAR phai co muc HOLDING rieng tuong ung --
    # neu khong thi nguoi dung mat hinh vong cho, phai bao ro.
    for fix in sorted(hm_cho_doi.get(icao, set())):
        if f"Holding {fix}" not in index["HOLDING"]:
            canh_bao.append(f"{icao}: HM tai '{fix}' da bo khoi STAR nhung KHONG co "
                            f"'Holding {fix}' trong muc HOLDING -- vong cho nay se bien mat!")

    index = {k: v for k, v in index.items() if v}
    return feats, index


# ----------------------------------------------------------------- merge + CLI
def merge_into(icao, feats, idx_new, apply):
    gj_path = os.path.join(PROC_DIR, f"vatm_procedures_{icao}.geojson")
    with open(gj_path, encoding="utf-8") as f:
        gj = json.load(f)
    old_n = len(gj["features"])
    keep = [x for x in gj["features"]
            if not str(x["properties"].get("folder_path", "")).startswith(f"{icao}/{V4_TAG}/")
            and not str(x["properties"].get("id", "")).startswith(f"{icao}_V4_")]
    gj["features"] = keep + feats

    with open(INDEX_PATH, encoding="utf-8") as f:
        index = json.load(f)
    entry = index.setdefault(icao, {})
    # don id V4 cu (chay lai nhieu lan khong nhan doi)
    for t in list(entry):
        for nm in list(entry[t]):
            ids = [i for i in entry[t][nm] if not i.startswith(f"{icao}_V4_")]
            if ids:
                entry[t][nm] = ids
            else:
                del entry[t][nm]
    # kiem tra trung ten voi bo cu
    for t, names in idx_new.items():
        cur = entry.setdefault(t, {})
        for nm, ids in names.items():
            if nm in cur:
                canh_bao.append(f"{icao}: ten '{nm}' ({t}) TRUNG voi bo cu -- giu ca hai, id khac nhau")
                cur[nm] = cur[nm] + ids
            else:
                cur[nm] = ids

    if apply:
        with open(gj_path, "w", encoding="utf-8") as f:
            json.dump(gj, f, ensure_ascii=False)
        with open(INDEX_PATH, "w", encoding="utf-8") as f:
            json.dump(index, f, ensure_ascii=False, indent=1)
    kept_old = sum(1 for x in keep)
    print(f"{icao}: giu nguyen {kept_old} feature cu (truoc: {old_n}), them {len(feats)} feature V4 "
          f"-> {kept_old + len(feats)}")
    for t, names in idx_new.items():
        print(f"   {t}: +{len(names)} ten moi")


def remove_parallel_keys(apply):
    """Bo cac khoa VVLTPTB/VVTSPTB (da duoc thay bang viec gop vao VVLT/VVTS)."""
    with open(INDEX_PATH, encoding="utf-8") as f:
        index = json.load(f)
    removed = []
    for k in ("VVLTPTB", "VVTSPTB"):
        if k in index:
            removed.append(k)
            if apply:
                del index[k]
        p = os.path.join(PROC_DIR, f"vatm_procedures_{k}.geojson")
        if os.path.exists(p) and apply:
            stamp = _dt.datetime.now().strftime("%Y%m%d_%H%M%S")
            shutil.move(p, os.path.join(BACKUP_DIR, f"vatm_procedures_{k}.geojson.bak_gop_vao_goc_{stamp}"))
    if apply and removed:
        with open(INDEX_PATH, "w", encoding="utf-8") as f:
            json.dump(index, f, ensure_ascii=False, indent=1)
    if removed:
        print(f"Da go khoa song song {removed} (bo V4 nay da gop thang vao VVLT/VVTS)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("kmz_dir", help="thu muc chua VVLT_PTB_3D.kmz / VVTS_PTB_3D.kmz")
    ap.add_argument("ptb_json", help="ptb.json tu parse_ptb_docx.py (doi chieu + IF constraint)")
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    with open(args.ptb_json, encoding="utf-8") as f:
        ptb = json.load(f)

    if args.apply:
        os.makedirs(BACKUP_DIR, exist_ok=True)
        stamp = _dt.datetime.now().strftime("%Y%m%d_%H%M%S")
        for icao in ("VVLT", "VVTS"):
            shutil.copy2(os.path.join(PROC_DIR, f"vatm_procedures_{icao}.geojson"),
                         os.path.join(BACKUP_DIR, f"vatm_procedures_{icao}.geojson.bak_kmz_v4_{stamp}"))
        shutil.copy2(INDEX_PATH, os.path.join(BACKUP_DIR, f"procedures_index.json.bak_kmz_v4_{stamp}"))
        print(f"Backup: *.bak_kmz_v4_{stamp}\n")

    for icao in ("VVLT", "VVTS"):
        kmz = os.path.join(args.kmz_dir, f"{icao}_PTB_3D.kmz")
        feats, idx = build_airport(icao, kmz, ptb)
        merge_into(icao, feats, idx, args.apply)

    remove_parallel_keys(args.apply)

    if not args.apply:
        print("\n(thu nghiem -- chua ghi; them --apply de ap dung)")
    if canh_bao:
        print(f"\n--- CANH BAO ({len(canh_bao)}) ---")
        for w in sorted(set(canh_bao)):
            print("  *", w)


if __name__ == "__main__":
    main()
