"""Doc ket qua cua trich_aip_pdf.py (thu muc _out/<ICAO>) va tao du lieu co cau truc:

    _out/<ICAO>/procedures.json   cac phuong thuc (SID/STAR/IAP) va tung chang (leg)
    _out/<ICAO>/holdings.json     cac bang phuong thuc bay cho (holding)
    _out/<ICAO>/waypoints.json    toa do cac diem (WGS-84) lay tu bang "WAYPOINT LIST"
    _out/<ICAO>/parse_report.txt  nhung cho khong doc duoc / de nghi xac nhan
    _out/<ICAO>/parse_qc.json     so lieu kiem ke (so chang, so o doc duoc / RAW ...)

Khong doan so lieu: o nao la "-" thi de None, o nao khong hieu thi giu nguyen chu voi type RAW.
Don vi giu nguyen goc (met, FL, km/h); viec doi sang feet/knots lam o buoc chuan hoa.

Rang buoc (alt / speed) la dict:
    {"type": "AT" | "AT_OR_ABOVE" | "AT_OR_BELOW" | "BETWEEN" | "RAW",
     "value": so, "unit": "m" | "FL" | "km/h",          (AT / AT_OR_ABOVE / AT_OR_BELOW)
     "lower": so, "upper": so, "unit": ...,             (BETWEEN: "-2450 +1850" -> lower 1850, upper 2450)
     "raw": chu goc trong o}
Cac dang AIP da gap (xem BaoCao_KhaoSat_AIP_Phase0.md): "+1850", "-2450", "@1350", "1350", "+FL140", "@FL120",
"-2450 +1850", "-FL150 +FL140", o in hai dong "+300" / "-1500", hang tiep noi khong co so thu tu.

Dung:  .venv\\Scripts\\python.exe -I "FTS Server\\tools\\airways\\aip_pdf\\parse_aip_tables.py" "PDF AIP\\eAIP_2026-10-29\\_out\\VVBM"
(chay sau trich_aip_pdf.py)
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

DASH_CHARS = "-–—‒−�"          # cac ky tu "khong co" (ke ca ky tu loi font U+FFFD)
CODE_RE = re.compile(r"AD\s*2\.\d+\s*-\s*(\w+)\s*-\s*\w+")
RWY_RE = re.compile(r"RWY\s*(\d{2}[LRC]?)")
DMS_RE = re.compile(r"(\d{1,3})°\s*(\d{1,2})['’′]\s*([\d.]+)\s*(?:''|’’|[\"”″])?\s*([NS])\s*(\d{1,3})°\s*(\d{1,2})['’′]\s*([\d.]+)\s*(?:''|’’|[\"”″])?\s*([EW])")
PATH_TERMS = {"IF", "TF", "CF", "DF", "CA", "FA", "FM", "VA", "VI", "VM", "HM", "HA", "HF", "RF", "AF", "PI", "CI", "CD", "VD", "FD", "CR", "VR"}
DESIG_RE = re.compile(r"\b([A-Z]{2,5})\s?(\d[A-Z])\b")
NAME_PAREN_RE = re.compile(r"\(([A-Z]{2,5}\s?\d[A-Z])\)")
NAME_DEP_RE = re.compile(r"\b([A-Z]{2,5}\s?\d[A-Z])\s+(DEPARTURE|ARRIVAL)\b")
IAP_RE = re.compile(r"\b(ILS|LOC|VOR|NDB|RNP|RNAV|GNSS)\b(?:\s*\(GNSS\))?(?:\s*(?:DME|APCH))?\s*([A-Z])?\s*(?:RWY\s*(?:CHC\s*)?)?(\d{2}[LRC]?)\b")
TOKEN_RE = re.compile(r"([+\-@]?)\s*(FL\s*\d{2,3}|\d+(?:\.\d+)?)")
NOISE = {"RWY", "ICAO", "AD", "VN", "FL", "DME", "ATC", "ATS", "AIP", "NM", "KM", "GP", "MSA", "VAR", "CAT", "APCH"}


def clean(c) -> str:
    return re.sub(r"\s+", " ", (c or "").replace("\n", " ")).strip()


def is_dash(s: str) -> bool:
    s = clean(s)
    return s == "" or all(ch in DASH_CHARS for ch in s)


def dms(m) -> tuple[float, float]:
    la = int(m[1]) + int(m[2]) / 60 + float(m[3]) / 3600
    lo = int(m[5]) + int(m[6]) / 60 + float(m[7]) / 3600
    return (round(-la if m[4] == "S" else la, 6), round(-lo if m[8] == "W" else lo, 6))


def _num(tok: str) -> tuple[float, str]:
    t = tok.replace(" ", "").upper()
    if t.startswith("FL"):
        return float(t[2:]), "FL"
    return float(t), None


def constraint(cell: str, unit_default: str):
    """Doc o rang buoc do cao / toc do. Tra ve None (o trong / gach), hoac dict (xem docstring module)."""
    s = clean(cell)
    if is_dash(s):
        return None
    s = s.replace("−", "-")  # dau tru unicode
    toks = TOKEN_RE.findall(s)
    rest = TOKEN_RE.sub("", s).replace("≤", "").replace("≥", "").strip(" ,;/")
    if not toks or rest:
        return {"type": "RAW", "raw": s}
    vals = []
    for sign, tok in toks:
        v, u = _num(tok)
        vals.append((sign, v, u or unit_default))
    if len(vals) == 1:
        sign, v, u = vals[0]
        return {"type": {"+": "AT_OR_ABOVE", "-": "AT_OR_BELOW", "@": "AT", "": "AT"}[sign], "value": v, "unit": u, "raw": s}
    if len(vals) == 2 and {vals[0][0], vals[1][0]} == {"+", "-"}:
        lo = next(x for x in vals if x[0] == "+")
        hi = next(x for x in vals if x[0] == "-")
        if lo[2] == hi[2]:
            return {"type": "BETWEEN", "lower": lo[1], "upper": hi[1], "unit": lo[2], "raw": s}
        return {"type": "BETWEEN", "lower": lo[1], "lower_unit": lo[2], "upper": hi[1], "upper_unit": hi[2], "unit": "mixed", "raw": s}
    return {"type": "RAW", "raw": s}


# ---------------------------------------------------------------- bang chang (leg table)

def header_rows(rows: list[list]) -> tuple[int, int] | None:
    """Tim khoi tieu de: tu hang dau tien co o 'path' (hoac 'serial') toi truoc hang du lieu dau tien.
    Tra ve (i_dau, i_cuoi_ke_tiep) hoac None neu khong phai bang chang."""
    start = None
    for i, r in enumerate(rows[:5]):
        cells = [clean(c).lower() for c in r]
        if any(c.startswith("serial") or c.startswith("path") or c.startswith("rcmd") for c in cells) and \
           any("path" in c or "waypoint" in c or "fix" in c for c in cells):
            start = i
            break
    if start is None:
        return None
    end = start + 1
    while end < len(rows) and not data_row(rows[end]):
        end += 1
        if end - start > 5:
            break
    return start, end


def data_row(r: list) -> bool:
    cells = [clean(c) for c in r]
    return any(c.upper() in PATH_TERMS for c in cells[:3]) and not all(c == "" for c in cells[3:])


def col_index(rows: list[list], h0: int, h1: int) -> dict[str, int]:
    """Ghep cac hang tieu de theo cot roi nhan dien cot."""
    ncol = max(len(r) for r in rows[h0:h1])
    merged = []
    for j in range(ncol):
        merged.append(" ".join(clean(r[j]) for r in rows[h0:h1] if j < len(r) and clean(r[j])).lower())
    idx: dict[str, int] = {}
    for i, t in enumerate(merged):
        if not t:
            continue
        if t.startswith("serial") or t.startswith("number") or t.startswith("no"):
            idx.setdefault("serial", i)
        elif "path" in t or t.startswith("rcmd"):
            idx.setdefault("path", i)
        elif t.startswith("waypoint") or t.startswith("fix"):
            idx.setdefault("wp", i)
        elif t.replace(" ", "").startswith("fly"):
            idx.setdefault("flyover", i)
        elif t.startswith("course") or (t.startswith("track") and "true" not in t) or t.startswith("mag track"):
            idx.setdefault("course", i)
        elif "true" in t and "track" in t:
            idx.setdefault("true_track", i)
        elif t.startswith("magnetic"):
            idx.setdefault("magvar", i)
        elif t.startswith("distance"):
            idx.setdefault("dist", i)
        elif t.startswith("turn"):
            idx.setdefault("turn", i)
        elif t.startswith("altitude"):
            idx.setdefault("alt", i)
        elif t.startswith("speed"):
            idx.setdefault("speed", i)
        elif t.startswith("min cg") or t.startswith("vpa") or t.startswith("ver"):
            idx.setdefault("vpa_cg", i)
        elif t.startswith("nav"):
            idx.setdefault("nav", i)
    # cot "true track" co tieu de o hang 2 nam duoi cot "track" trong, tim lai theo hang thu 2
    if "true_track" not in idx:
        for r in rows[h0:h1]:
            for i, c in enumerate(r):
                if "true" in clean(c).lower():
                    idx["true_track"] = i
    return idx


def title_in_row(r: list) -> str | None:
    """Hang chi co 1 o chu = tieu de (ten PTB / ten doan). O chi chua rang buoc ('-1500', '+FL100') khong phai tieu de."""
    cells = [clean(c) for c in r if clean(c)]
    if len(cells) != 1 or len(cells[0]) <= 3:
        return None
    t = cells[0]
    if TOKEN_RE.fullmatch(t.replace(" ", "")) or re.fullmatch(r"[+\-@]?\s*(FL\s*)?\d+(\.\d+)?", t) or not re.search(r"[A-Za-z]{2}", t):
        return None
    return t


def parse_leg_table(rows, idx, h1, report, stem, h0: int = 0):
    """Tra ve list cac chuoi chang [(tieu_de_trong_bang | None, [leg,...]), ...].
    rows[:h0] la cac hang truoc tieu de cot (co the chua ten PTB, vd 'MEVON 2E DEPARTURE')."""
    seqs: list[tuple[str | None, list[dict]]] = []
    cur: list[dict] = []
    cur_title: str | None = next((t for t in (title_in_row(r) for r in rows[:h0]) if t), None)
    prev_serial: int | None = None

    def g(r, k):
        return clean(r[idx[k]]) if k in idx and idx[k] < len(r) else ""

    def raw(r, k):
        return (r[idx[k]] or "") if k in idx and idx[k] < len(r) else ""

    def flush():
        nonlocal cur
        if cur:
            seqs.append((cur_title, cur))
        cur = []

    for r in rows[h1:]:
        if not r or not any(clean(c) for c in r):
            continue
        if any(clean(c).lower().startswith(("serial", "path", "rcmd")) for c in r[:2]):
            continue  # hang tieu de lap lai giua bang
        t = title_in_row(r)
        if t:
            flush()
            cur_title = t
            prev_serial = None
            continue
        if data_row(r):
            s = g(r, "serial")
            n = int(s) if re.fullmatch(r"\d{1,3}", s) else None
            if n is not None and prev_serial is not None and n <= prev_serial:
                flush()  # so thu tu quay lai -> chuoi moi
            prev_serial = n if n is not None else prev_serial
            path = next((clean(c).upper() for c in r[:3] if clean(c).upper() in PATH_TERMS), "")
            leg = {
                "serial": s or None, "path": path,
                "wp": None if is_dash(g(r, "wp")) else g(r, "wp"),
                "flyover": g(r, "flyover").upper() == "Y",
                "course": None if is_dash(g(r, "course")) else g(r, "course"),
                "true_track": None if is_dash(g(r, "true_track")) else g(r, "true_track"),
                "dist_km": None,
                "turn": None if is_dash(g(r, "turn")) else g(r, "turn"),
                "alt_raw": raw(r, "alt"), "speed_raw": raw(r, "speed"),
                "vpa_cg": g(r, "vpa_cg") or None, "nav": g(r, "nav") or None,
            }
            d = g(r, "dist")
            if not is_dash(d):
                m = re.search(r"\d+(?:\.\d+)?", d)
                leg["dist_km"] = float(m[0]) if m else None
                if not m:
                    report.append(f"[{stem}] cu ly khong doc duoc: {d!r}")
            cur.append(leg)
        else:
            # hang tiep noi (khong co path): ghep o vao chang truoc (vd dong thu hai cua rang buoc BETWEEN)
            if cur and any(clean(c) for c in r):
                for k in ("alt_raw", "speed_raw"):
                    extra = raw(r, k.replace("_raw", ""))
                    if clean(extra):
                        cur[-1][k] = (cur[-1][k] + "\n" + extra).strip()
                for k in ("wp", "nav", "course"):
                    extra = g(r, k)
                    if extra and not cur[-1].get(k):
                        cur[-1][k] = extra
            elif not cur and any(clean(c) for c in r):
                report.append(f"[{stem}] hang bo qua (khong co path): {[clean(c) for c in r if clean(c)][:4]}")
    flush()
    for _, legs in seqs:
        for leg in legs:
            leg["alt"] = constraint(leg["alt_raw"], "m")
            leg["speed"] = constraint(leg["speed_raw"], "km/h")
    return seqs


# ---------------------------------------------------------------- ten phuong thuc

def kind_from(code_mid: str, text: str, stem: str = "") -> str:
    """SID / STAR / IAP: truoc het tu ten file trang eAIP 'AD2-VVDN-9-6_...' (9 = SID, 11 = STAR, 13 = IAP),
    roi tu ma trang AD 2.24-8x / 9x / 11x, cuoi cung tu chu."""
    m = re.search(r"-(\d+)-\d+_\d+$", stem or "")
    if m and int(m[1]) in (9, 11, 13):
        return {9: "SID", 11: "STAR", 13: "IAP"}[int(m[1])]
    m = re.match(r"(\d+)", code_mid or "")
    if m:
        n = int(m[1])
        if n == 8:
            return "SID"
        if n == 9:
            return "STAR"
        if n == 11:
            return "IAP"
    u = text.upper()
    if "DEPARTURE" in u or "(SID)" in u:
        return "SID"
    if "ARRIVAL" in u or "(STAR)" in u:
        return "STAR"
    return "IAP"


def names_in_text(text: str, kind: str) -> list[str]:
    """Cac dong tieu de phuong thuc theo thu tu xuat hien trong trang."""
    out: list[str] = []
    for ln in text.splitlines():
        if kind in ("SID", "STAR"):
            m = NAME_PAREN_RE.search(ln) or NAME_DEP_RE.search(ln)
            if m:
                out.append(norm_name(m[1]))
                continue
            m = re.match(r"^\s*(?:\d+\.\s*)?([A-Z]{2,5}\s?\d[A-Z])\s*$", ln)
            if m:
                out.append(norm_name(m[1]))
        else:
            if re.match(r"^\s*\d+\.", ln) or "APPROACH" in ln.upper() or "RWY" in ln.upper():
                m = IAP_RE.search(ln.upper())
                if m and (re.match(r"^\s*\d+\.", ln) or "CODING" in ln.upper() or "APPROACH" in ln.upper()):
                    out.append(f"{m[1]} {m[2] or ''} {m[3]}".replace("  ", " ").strip())
    # bo trung lien tiep
    res: list[str] = []
    for n in out:
        if not res or res[-1] != n:
            res.append(n)
    return res


def norm_name(n: str) -> str:
    """'NAKHA1A' -> 'NAKHA 1A'; bo khoang trang thua."""
    n = re.sub(r"\s+", " ", n).strip()
    return re.sub(r"^([A-Z]{2,5})\s?(\d[A-Z])$", r"\1 \2", n)


def name_from_title(title: str | None, kind: str) -> str | None:
    """Ten phuong thuc tu tieu de ('MEVON 2E DEPARTURE', '1. ... (MOXEB 1E)', 'ILS Y RWY 27').
    Tieu de DOAN ('RG 1A TRANSITION', 'INITIAL APPROACH', 'FROM TS812') -> None."""
    if not title or re.search(r"\bTRANSITION\b|\bAPPROACH\b(?!\s+(?:CHART|TO))|\bCLIMB\b|^FROM\b|\bSEGMENT\b", title.upper()) \
            and not (NAME_PAREN_RE.search(title) or NAME_DEP_RE.search(title)):
        return None
    m = NAME_PAREN_RE.search(title) or NAME_DEP_RE.search(title)
    if m:
        return norm_name(m[1])
    if kind == "IAP":
        m = IAP_RE.search(title.upper())
        if m:
            return f"{m[1]} {m[2] or ''} {m[3]}".replace("  ", " ").strip()
    m = re.match(r"^(?:\d+\.\s*)?([A-Z]{2,5}\s?\d[A-Z])\b", title)
    return norm_name(m[1]) if m else None


# ---------------------------------------------------------------- holding

def parse_holding(rows, report, stem):
    hdr = [clean(c).lower() for c in rows[0]]
    idx = {}
    for i, h in enumerate(hdr):
        if h.startswith("holding") or h.startswith("fix"):
            idx.setdefault("fix", i)
        elif h.startswith("inbound"):
            idx.setdefault("inbound", i)
        elif h.startswith("magnetic"):
            idx.setdefault("magvar", i)
        elif h.startswith("time") or h.startswith("distance") or h.startswith("leg"):
            idx.setdefault("time", i)
        elif h.startswith("turn"):
            idx.setdefault("turn", i)
        elif h.startswith("altitude") or h.startswith("min") or h.startswith("max"):
            idx.setdefault("alt", i)
        elif h.startswith("speed"):
            idx.setdefault("speed", i)
        elif h.startswith("nav"):
            idx.setdefault("nav", i)
    out = []
    for r in rows[1:]:
        g = lambda k: (r[idx[k]] or "") if k in idx and idx[k] < len(r) else ""  # noqa: E731
        fix = clean(g("fix"))
        if not fix:
            continue
        out.append({
            "fix": fix, "inbound": clean(g("inbound")) or None, "magvar": clean(g("magvar")) or None,
            "time_raw": clean(g("time")) or None, "turn": clean(g("turn")) or None,
            "alt": constraint(g("alt"), "m"), "speed": constraint(g("speed"), "km/h"),
            "alt_raw": g("alt"), "speed_raw": g("speed"), "nav": clean(g("nav")) or None,
        })
    if not out:
        report.append(f"[{stem}] bang HOLDING khong doc duoc hang nao: {hdr[:4]}")
    return out


# ---------------------------------------------------------------- main

def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    out = Path(sys.argv[1]).resolve()
    icao = out.name
    procs: list[dict] = []
    holdings: list[dict] = []
    wps: dict[str, dict] = {}
    wps_page: dict[str, dict] = {}
    report: list[str] = []
    qc = {"bang": 0, "bang_chang": 0, "bang_holding": 0, "bang_waypoint": 0, "bang_bo_qua": 0}
    last_proc: dict | None = None

    def sort_key(p: Path):
        m = re.search(r"-(\d+)-(\d+)_", p.name)  # AD2-VVBM-9-4_17058 -> (9, 4)
        return (int(m[1]), int(m[2])) if m else (999, 0)

    for tj in sorted(out.glob("*.tables.json"), key=sort_key):
        stem = tj.name[: -len(".tables.json")]
        txt = (out / f"{stem}.txt").read_text(encoding="utf-8")
        head = "\n".join(txt.splitlines()[:12])
        m = CODE_RE.search(txt)
        code = re.sub(r"\s+", "", m.group(0)) if m else ""
        kind = kind_from(m[1] if m else "", head, stem)
        date = re.search(r"\b(\d{1,2} [A-Z]{3} 20\d\d)\b", head)
        title_lines = [ln for ln in head.splitlines()[1:8] if not re.match(r"\d{1,2} [A-Z]{3} 20\d\d", ln) and not ln.startswith(("DAP", "AIP", "====="))]
        chart = " ".join(title_lines[:3])
        rwy = RWY_RE.search(chart.upper())
        is_cont = "cont" in chart.lower()
        page_names = names_in_text(txt, kind)
        name_i = 0
        tables = json.loads(tj.read_text(encoding="utf-8"))
        for tb in tables:
            rows = tb["rows"]
            if not rows or not any(clean(c) for r in rows for c in r):
                continue
            qc["bang"] += 1
            first = clean(rows[0][0]) if rows[0] else ""
            flat0 = " ".join(clean(c) for c in rows[0]).upper()
            if first.upper().startswith(("WAYPOINT", "WPT", "FIX")) and "COORD" in flat0:
                qc["bang_waypoint"] += 1
                for r in rows[1:]:
                    if len(r) < 2:
                        continue
                    name = clean(r[0])
                    mm = DMS_RE.search(clean(r[1])) or DMS_RE.search(" ".join(clean(c) for c in r[1:]))
                    if not name or not mm:
                        if name:
                            report.append(f"[{stem}] diem khong doc duoc toa do: {[clean(c) for c in r][:3]}")
                        continue
                    wid = re.split(r"\s+\(|\s+[–-]\s+BRG", name)[0].strip()
                    lat, lon = dms(mm)
                    if wid in wps and (abs(wps[wid]["lat"] - lat) > 1e-4 or abs(wps[wid]["lon"] - lon) > 1e-4):
                        report.append(f"[{stem}] diem {wid} lech toa do so voi trang {wps[wid]['src']}")
                    wps.setdefault(wid, {"lat": lat, "lon": lon, "src": stem, "label": name})
                    wps_page.setdefault(stem, {})[wid] = {"lat": lat, "lon": lon, "label": name}
                continue
            if first.lower().startswith("holding") or "HOLDING FIX" in flat0:
                qc["bang_holding"] += 1
                for h in parse_holding(rows, report, stem):
                    h.update({"page_file": stem, "code": code, "chart": chart, "kind": kind})
                    holdings.append(h)
                continue
            hr = header_rows(rows)
            if hr is None:
                qc["bang_bo_qua"] += 1
                if "CONNECTING" not in flat0 and "TRACK" not in flat0 and not is_cont:
                    report.append(f"[{stem}] bang bo qua (khong nhan dang): {[clean(c) for c in rows[0] if clean(c)][:4]}")
                continue
            qc["bang_chang"] += 1
            idx = col_index(rows, *hr)
            if "alt" not in idx:
                report.append(f"[{stem}] bang chang KHONG co cot Altitude: {list(idx)}")
            seqs = parse_leg_table(rows, idx, hr[1], report, stem, hr[0])
            # Mo hinh: 1 phuong thuc = 1 ten (tu tieu de trong bang hoac tieu de trong chu cua trang, moi bang 1 ten)
            # + nhieu DOAN (INITIAL CLIMB, ... TRANSITION, INITIAL/INTERMEDIATE/FINAL/MISSED APPROACH, hoac so thu tu quay lai).
            START = (None, "1", "01", "010")
            # Bang khong co ten trong bang va bat dau bang so thu tu dau -> dung 1 ten cua trang (theo thu tu xuat hien).
            # Bang bat dau giua chung (so thu tu tiep) = phan tiep cua PTB truoc (pdfplumber tach 1 bang lam 2, trang cont.).
            in_table_names = any(name_from_title(t, kind) for t, _ in seqs)
            consumes_name = not in_table_names and seqs and seqs[0][1][0]["serial"] in START
            table_name = page_names[name_i] if (consumes_name and name_i < len(page_names)) else None
            if consumes_name:
                name_i += 1
            for seq_i, (title, legs) in enumerate(seqs):
                name = name_from_title(title, kind)
                starts_new = name is not None and (last_proc is None or name != last_proc["procedure_name"] or last_proc["kind"] != kind)
                if name is None and seq_i == 0 and table_name is not None \
                        and (last_proc is None or table_name != last_proc["procedure_name"] or last_proc["kind"] != kind):
                    name, starts_new = table_name, True   # bang moi, ten moi tu chu cua trang
                if not starts_new and last_proc is None:
                    name, starts_new = table_name, True
                if starts_new and name is not None:
                    same = next((p for p in procs if p["procedure_name"] == name and p["kind"] == kind), None)
                    if same is not None:   # cung ten + loai trong 1 san bay = cung 1 phuong thuc (them doan / trang khac)
                        last_proc, starts_new = same, False
                        if rwy and rwy.group(1) not in same["runways"]:
                            same["runways"].append(rwy.group(1))
                if starts_new:
                    if name is None:
                        report.append(f"[{stem}] chuoi chang khong xac dinh duoc ten phuong thuc (tieu de bang: {title!r}); chart: {chart[:80]!r}")
                    proc = {
                        "procedure_name": name, "kind": kind, "runway": rwy.group(1) if rwy else "",
                        "runways": [rwy.group(1)] if rwy else [],
                        "page_file": stem, "page_files": [stem], "code": code,
                        "date": date.group(1) if date else "", "chart": chart, "segments": [],
                    }
                    procs.append(proc)
                    last_proc = proc
                seg_title = title if (title and name_from_title(title, kind) is None) else None
                last_proc["segments"].append({"title": seg_title, "page_file": stem, "legs": legs})
                if stem not in last_proc["page_files"]:
                    last_proc["page_files"].append(stem)
    for p in procs:
        p["legs"] = [l for s in p["segments"] for l in s["legs"]]

    (out / "procedures.json").write_text(json.dumps(procs, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "holdings.json").write_text(json.dumps(holdings, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "waypoints.json").write_text(json.dumps(wps, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "waypoints_by_page.json").write_text(json.dumps(wps_page, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "parse_report.txt").write_text("\n".join(report), encoding="utf-8")
    legs = [l for p in procs for l in p["legs"]]
    qc.update({
        "icao": icao, "phuong_thuc": len(procs), "phuong_thuc_khong_ten": sum(1 for p in procs if not p["procedure_name"]),
        "chang": len(legs),
        "chang_alt": sum(1 for l in legs if l["alt"] and l["alt"]["type"] != "RAW"),
        "chang_alt_between": sum(1 for l in legs if l["alt"] and l["alt"]["type"] == "BETWEEN"),
        "chang_alt_raw": sum(1 for l in legs if l["alt"] and l["alt"]["type"] == "RAW"),
        "chang_spd": sum(1 for l in legs if l["speed"] and l["speed"]["type"] != "RAW"),
        "chang_spd_raw": sum(1 for l in legs if l["speed"] and l["speed"]["type"] == "RAW"),
        "holding": len(holdings), "holding_alt": sum(1 for h in holdings if h["alt"] and h["alt"]["type"] != "RAW"),
        "diem_toa_do": len(wps), "ghi_chu": len(report),
    })
    (out / "parse_qc.json").write_text(json.dumps(qc, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{icao}: {qc['phuong_thuc']} phuong thuc ({qc['phuong_thuc_khong_ten']} khong ten), {qc['chang']} chang, "
          f"{qc['chang_alt']} co do cao ({qc['chang_alt_between']} BETWEEN, {qc['chang_alt_raw']} RAW), "
          f"{qc['chang_spd']} co toc do ({qc['chang_spd_raw']} RAW), {qc['holding']} holding, "
          f"{qc['diem_toa_do']} diem co toa do, {qc['ghi_chu']} ghi chu")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
