"""Doc bang ma hoa PTB (.docx, chuan ARINC 424) -> JSON co cau truc.

Khong suy dien du lieu: moi truong deu lay nguyen tu bang.
Leg nao thieu toa do waypoint se duoc ghi vao `canh_bao`, khong tu bia.
"""
from __future__ import annotations

import json
import os
import re
import sys

import docx
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph

sys.stdout.reconfigure(encoding="utf-8")

DASH = {"–", "-", "—", ""}


def blocks(doc):
    for ch in doc.element.body.iterchildren():
        if ch.tag == qn("w:p"):
            yield Paragraph(ch, doc)
        elif ch.tag == qn("w:tbl"):
            yield Table(ch, doc)


def cells(row):
    return [c.text.strip().replace("\n", " ") for c in row.cells]


def is_uniform(vals):
    """Hang tieu de/section: moi o giong nhau do merge."""
    nz = [v for v in vals if v]
    return len(nz) > 1 and len(set(nz)) == 1


def clean(v):
    return None if v.strip() in DASH else v.strip()


def parse_course(v):
    """'058(056.6)' -> (058.0 mag, 56.6 true)."""
    if not v:
        return None, None
    m = re.match(r"^\s*(\d+(?:\.\d+)?)\s*\(\s*(\d+(?:\.\d+)?)\s*\)", v)
    if m:
        return float(m.group(1)), float(m.group(2))
    m = re.match(r"^\s*(\d+(?:\.\d+)?)\s*$", v)
    return (float(m.group(1)), None) if m else (None, None)


def _one_alt(tok):
    """'FL135' -> 13500 ; '6000' -> 6000 ; '660' -> 660."""
    tok = tok.strip()
    m = re.match(r"^FL\s*(\d+)$", tok, re.I)
    if m:
        return int(m.group(1)) * 100
    m = re.match(r"^(\d+)$", tok)
    return int(m.group(1)) if m else None


def parse_alt(v):
    """Tra ve dict rang buoc cao do (ft).

    '@7000'        -> at 7000
    '+3000'        -> at-or-above 3000
    '-6000'        -> at-or-below 6000
    '-FL120 +7000' -> window 7000..12000
    """
    if not v:
        return None
    out = {"raw": v}
    for sign, val in re.findall(r"([@+\-])\s*(FL\s*\d+|\d+)", v):
        ft = _one_alt(val)
        if ft is None:
            continue
        out["at" if sign == "@" else ("min" if sign == "+" else "max")] = ft
    return out if len(out) > 1 else {"raw": v}


def parse_speed(v):
    if not v:
        return None
    m = re.search(r"(\d{2,3})", v)
    return {"raw": v, "max": int(m.group(1))} if m else {"raw": v}


def parse_dms(v):
    """'10°46'36.43\"N' -> 10.776786 (am neu S/W)."""
    if not v:
        return None
    m = re.match(
        r"""^\s*(\d+)\s*[°°]\s*(\d+)\s*['’]\s*([\d.]+)\s*["”]?\s*([NSEW])\s*$""",
        v.strip(),
    )
    if not m:
        return None
    d, mi, s, h = m.groups()
    val = int(d) + int(mi) / 60 + float(s) / 3600
    return -val if h in "SW" else val


HDR_TOKENS = ("Serial number", "Path Descriptor", "Waypoint Identifier")


def is_header(vals):
    return any(t in " ".join(vals) for t in HDR_TOKENS)


LEG_COLS = [
    "serial", "path", "wpt", "flyover", "course", "magvar",
    "dist", "turn", "alt", "speed", "mincg", "navspec",
]


def row_to_leg(vals, has_mincg):
    cols = LEG_COLS if has_mincg else [c for c in LEG_COLS if c != "mincg"]
    # IAP co them cot VPA/TCH thay cho mincg
    d = {}
    for i, name in enumerate(cols):
        d[name] = clean(vals[i]) if i < len(vals) else None
    if not d.get("path"):
        return None
    wpt = d["wpt"] or ""
    m = re.match(r"^([A-Z0-9]+)\s*\(([^)]*)\)\s*$", wpt)
    note = None
    if m:
        wpt, note = m.group(1), m.group(2)
    cm, ct = parse_course(d.get("course"))
    leg = {
        "serial": d.get("serial"),
        "path": d["path"].upper(),
        "wpt": wpt or None,
        "flyover": (d.get("flyover") or "").upper() == "Y",
        "course_mag": cm,
        "course_true": ct,
        "dist_nm": float(d["dist"]) if d.get("dist") and re.match(r"^[\d.]+$", d["dist"]) else None,
        "turn": d.get("turn"),
        "alt": parse_alt(d.get("alt")),
        "speed": parse_speed(d.get("speed")),
        "navspec": d.get("navspec"),
    }
    if note:
        leg["note"] = note
    return leg


def parse_file(path, icao, kind):
    doc = docx.Document(path)
    procs, waypoints, holdings = [], {}, []
    section = None  # 'TABULAR' | 'HOLDING' | 'WPT'

    for b in blocks(doc):
        if isinstance(b, Paragraph):
            t = b.text.strip().upper()
            if "TABULAR" in t:
                section = "TABULAR"
            elif "HOLDING PROCEDURE" in t:
                section = "HOLDING"
            elif "WAYPOINT LIST" in t:
                section = "WPT"
            continue

        rows = [cells(r) for r in b.rows]
        if not rows:
            continue

        if section == "WPT":
            for v in rows[1:]:
                for off in (0, 4):  # bang 2 cot doi
                    if len(v) > off + 2 and v[off]:
                        la, lo = parse_dms(v[off + 1]), parse_dms(v[off + 2])
                        if la is not None and lo is not None:
                            waypoints[v[off]] = [round(lo, 8), round(la, 8)]
            continue

        if section == "HOLDING":
            for v in rows[1:]:
                if not v[0] or "Holding Fix" in v[0]:
                    continue
                cm, ct = parse_course(v[1])
                holdings.append({
                    "fix": v[0], "course_mag": cm, "course_true": ct,
                    "time": clean(v[3]), "turn": clean(v[4]),
                    "alt": parse_alt(clean(v[5])), "speed": parse_speed(clean(v[6])),
                })
            continue

        # ---- TABULAR ----
        has_mincg = any("Min CG" in " ".join(v) for v in rows[:3])
        title = rows[0][0].strip() if is_uniform(rows[0]) else None
        cur_sec, legs_by_sec, order = "MAIN", {}, []

        for v in rows:
            if is_header(v) or (title and is_uniform(v) and v[0].strip() == title):
                continue
            if is_uniform(v):
                cur_sec = v[0].strip()
                continue
            if not any(x.strip() for x in v):   # hang trong = ngat block (IAP)
                cur_sec = f"__BLOCK{len(order)}__"
                continue
            leg = row_to_leg(v, has_mincg)
            if not leg:
                continue
            # IAP: serial quay ve 010 => block moi
            if leg["serial"] == "010" and cur_sec in legs_by_sec and legs_by_sec[cur_sec]:
                cur_sec = f"__BLOCK{len(order)}__"
            if cur_sec not in legs_by_sec:
                legs_by_sec[cur_sec] = []
                order.append(cur_sec)
            legs_by_sec[cur_sec].append(leg)

        procs.append({
            "ten": title, "kind": kind, "icao": icao,
            "sections": [{"ten": s, "legs": legs_by_sec[s]} for s in order],
        })

    return procs, waypoints, holdings


def main(root, out_path):
    result = {"airports": {}, "waypoints": {}}
    for icao in sorted(os.listdir(root)):
        d = os.path.join(root, icao)
        if not os.path.isdir(d):
            continue
        all_procs, all_hold = [], []
        for fn in sorted(os.listdir(d)):
            if not fn.lower().endswith(".docx"):
                continue
            up = fn.upper()
            kind = "SID" if "_SID_" in up else "STAR" if "_STAR_" in up else "IAP"
            procs, wpts, holds = parse_file(os.path.join(d, fn), icao, kind)
            for p in procs:
                p["nguon"] = fn
            all_procs += procs
            all_hold += holds
            for k, v in wpts.items():
                result["waypoints"].setdefault(k, v)
        result["airports"][icao] = {"procedures": all_procs, "holdings": all_hold}
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)

    for icao, a in result["airports"].items():
        n = len(a["procedures"])
        by = {}
        for p in a["procedures"]:
            by[p["kind"]] = by.get(p["kind"], 0) + 1
        print(f"{icao}: {n} bang  {by}  holdings={len(a['holdings'])}")
    print(f"waypoints (tu WAYPOINT LIST): {len(result['waypoints'])}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
