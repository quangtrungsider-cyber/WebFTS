"""Phase 0: khao sat ket qua trich xuat 22 san bay (PDF AIP/_out/<ICAO>).
Dau ra: khao_sat_aip.json + bang markdown in ra stdout. Chi doc, khong sua."""
import re, json, glob, csv, sys, os
from collections import Counter, defaultdict
sys.stdout.reconfigure(encoding="utf-8")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
ROOT = os.path.join(REPO, "PDF AIP", "_out")
IDX = json.load(open(os.path.join(REPO, "WebATM", "static", "data", "vatm_kmz", "procedures_index.json"), encoding="utf-8"))
HDR = re.compile(r"^===== (.*?) \| trang (\d+) \| (.*?) =====$")
DESIG = re.compile(r"\b([A-Z]{2,5}) ?(\d[A-Z])\b")
IAP_RE = re.compile(r"\b(ILS|LOC|VOR|NDB|RNP|RNAV)(?:\s*\(GNSS\))?\s*(?:DME\s*)?([A-Z])?\s*(?:RWY)?\s*(\d{2}[LRC]?)\b")
DATE_RE = re.compile(r"\b(\d{1,2} [A-Z]{3} 20\d\d)\b")
AMDT_RE = re.compile(r"AIRAC\s+AMDT\s+(\d+/\d+)|AMDT\s+(\d+/\d+)")
NOISE = {"RWY", "ICAO", "AD", "VN", "FL", "DME", "ATC", "ATS", "AIP", "NM", "KM", "GP", "MSA", "VAR"}

def pages(txt):
    out, cur, n = [], [], None
    for ln in txt.splitlines():
        m = HDR.match(ln)
        if m:
            if n is not None: out.append((n, "\n".join(cur)))
            n, cur = int(m[2]), []
        else:
            cur.append(ln)
    if n is not None: out.append((n, "\n".join(cur)))
    return out

res = {}
for d in sorted(glob.glob(os.path.join(ROOT, "VV??"))):
    icao = os.path.basename(d)
    tf = glob.glob(os.path.join(d, "VV-*.txt")); tj = glob.glob(os.path.join(d, "VV-*.tables.json"))
    if not tf or not tj: res[icao] = {"loi": "thieu ket qua trich"}; continue
    pg = pages(open(tf[0], encoding="utf-8").read()); alltxt = "\n".join(t for _, t in pg)
    tb = json.load(open(tj[0], encoding="utf-8"))
    procs = json.load(open(os.path.join(d, "procedures.json"), encoding="utf-8")) if os.path.exists(os.path.join(d, "procedures.json")) else []
    dates = Counter(DATE_RE.findall(alltxt)); amdt = Counter(a or b for a, b in AMDT_RE.findall(alltxt))
    scan = [n for n, t in pg if len(t.strip()) < 80]
    tab_text = sum(1 for _, t in pg if re.search(r"tabular desc|coding table|b[aả]ng mi[eê]u t[aả]", t, re.I))
    serial_tabs = [t for t in tb if any(r and (r[0] or "").strip().lower().startswith("serial") for r in t["rows"][:3])]
    serial_pages = sorted({t["page"] for t in serial_tabs})
    # dinh dang so thu tu chang (010 hay 1) va cac ky tu "gach ngang" la trong cot alt/speed
    ser_fmt = Counter(); dash_chars = Counter()
    for t in serial_tabs:
        hi = next(i for i, r in enumerate(t["rows"][:3]) if r and (r[0] or "").strip().lower().startswith("serial"))
        hdr = [(c or "").lower() for c in t["rows"][hi]]
        cols = [i for i, h in enumerate(hdr) if h.startswith("altitude") or h.startswith("speed")]
        for r in t["rows"][hi + 1:]:
            s = (r[0] or "").strip()
            if re.fullmatch(r"\d{3}", s): ser_fmt["3so"] += 1
            elif re.fullmatch(r"\d{1,2}", s): ser_fmt["1-2so"] += 1
            for i in cols:
                if i < len(r):
                    c = (r[i] or "").strip()
                    if c and not re.search(r"\d", c): dash_chars[repr(c)] += 1
    # ten PTB theo ngu canh dong (chart index + tieu de trang)
    names = {"SID": set(), "STAR": set(), "IAP": set()}; kind = None
    for ln in alltxt.splitlines():
        u = ln.upper()
        if "(SID)" in u or "DEPARTURE" in u: kind = "SID"
        elif "(STAR)" in u or "ARRIVAL" in u: kind = "STAR"
        elif "APPROACH" in u: kind = "IAP"
        if kind in ("SID", "STAR"):
            for a, b in DESIG.findall(ln):
                if a not in NOISE: names[kind].add(f"{a} {b}")
        if kind == "IAP":
            for nav, letter, rwy in IAP_RE.findall(ln):
                names["IAP"].add(f"{nav} {letter} {rwy}".replace("  ", " ").strip())
    # PTB co bang (tu procedures.json)
    with_table = {"SID": set(), "STAR": set(), "IAP": set()}
    for p in procs:
        ctx = (p.get("section", "") + " " + p.get("chart", "")).upper()
        k = "SID" if "DEPARTURE" in ctx or "SID" in ctx else "STAR" if "ARRIVAL" in ctx or "STAR" in ctx else "IAP"
        for a, b in DESIG.findall(ctx):
            if a not in NOISE and k != "IAP": with_table[k].add(f"{a} {b}")
        if k == "IAP":
            for nav, letter, rwy in IAP_RE.findall(ctx): with_table["IAP"].add(f"{nav} {letter} {rwy}".replace("  ", " ").strip())
    idx = IDX.get(icao, {})
    comp = {}
    for k in ("SID", "STAR", "IAP"):
        inidx = set(idx.get(k, {}).keys()); inaip = names[k]
        comp[k] = {"aip": len(inaip), "index": len(inidx), "khop": len(inaip & inidx),
                   "chi_aip": sorted(inaip - inidx)[:15], "chi_index": sorted(inidx - inaip)[:15],
                   "co_bang": len(with_table[k])}
    nleg = sum(len(p["legs"]) for p in procs)
    res[icao] = {
        "trang": len(pg), "trang_it_chu": len(scan), "trang_text_tabular": tab_text,
        "trang_bang_Serial": len(serial_pages), "dinh_dang_serial": dict(ser_fmt), "ky_tu_gach": dash_chars.most_common(4),
        "ngay_pho_bien": dates.most_common(3), "ngay_moi_nhat": max(dates, key=lambda s: __import__("datetime").datetime.strptime(s, "%d %b %Y")) if dates else None,
        "amdt": amdt.most_common(3),
        "chuoi_chang": len(procs), "chang": nleg,
        "chang_alt": sum(1 for p in procs for l in p["legs"] if l["alt"]),
        "chang_spd": sum(1 for p in procs for l in p["legs"] if l["speed"]),
        "chang_RAW": sum(1 for p in procs for l in p["legs"] for c in (l["alt"], l["speed"]) if c and c[0] == "RAW"),
        "holding": len(idx.get("HOLDING", {})),
        "so_sanh": comp,
    }
json.dump(res, open(os.path.join(os.path.dirname(__file__), "khao_sat_aip.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("| ICAO | Trang | Ít chữ | Trang bảng Serial | Serial fmt | Gạch | Chuỗi chặng | Chặng | Có alt | Có spd | RAW | Ngày mới nhất | AMDT | SID aip/idx/khớp/bảng | STAR | IAP |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for i, r in res.items():
    if "loi" in r: print(f"| {i} | {r['loi']} |"); continue
    c = r["so_sanh"]; f = lambda k: f"{c[k]['aip']}/{c[k]['index']}/{c[k]['khop']}/{c[k]['co_bang']}"
    print(f"| {i} | {r['trang']} | {r['trang_it_chu']} | {r['trang_bang_Serial']} | {r['dinh_dang_serial']} | {' '.join(k for k,_ in r['ky_tu_gach'])} | {r['chuoi_chang']} | {r['chang']} | {r['chang_alt']} | {r['chang_spd']} | {r['chang_RAW']} | {r['ngay_moi_nhat']} | {r['amdt'][:1]} | {f('SID')} | {f('STAR')} | {f('IAP')} |")
