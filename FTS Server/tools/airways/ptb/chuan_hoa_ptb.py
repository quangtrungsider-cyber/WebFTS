"""Chuan hoa dau ra Phase 1 (procedures/holdings/waypoints .json) -> PTB canonical.

Doc  : PDF AIP/eAIP_2026-10-29/_out/<ICAO>/{procedures,holdings,waypoints,waypoints_by_page}.json
       (+ <trang>.tables.json de doc don vi cot thoi gian cua bang holding)
Ghi  : FTS Server/data/ptb/base/AIRAC-2026-10-29/<ICAO>.json  (schema ptb_canonical 1.0)
       FTS Server/tools/airways/ptb/chuan_hoa_bao_cao.json     (so lieu + moi muc can_xac_nhan)
Luat : README.md cua FTS Server/data/ptb. Khong bia: mo ho -> null + can_xac_nhan + ly_do.
Xac dinh: khong dung gio he thong; --at mac dinh = effective_from cua lop; chay lai cho byte giong het.

Dung: chuan_hoa_ptb.py [--in DIR] [--out DIR] [--at ISO] [--report FILE] [ICAO ...]
Chay voi `python -I` vi dau vao la file trich tu PDF tai ve.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # python -I khong tu them thu muc script
import ptb_common as pc  # noqa: E402

REPO = HERE.parents[3]
DEF_IN = REPO / "PDF AIP" / "eAIP_2026-10-29" / "_out"
DEF_OUT = REPO / "FTS Server" / "data" / "ptb" / "base" / "AIRAC-2026-10-29"
DEF_REPORT = HERE / "chuan_hoa_bao_cao.json"
DEF_AT = "2026-10-29T00:00:00Z"
ALIAS = REPO / "FTS Server" / "data" / "ptb" / "alias_ten_ptb.json"
DOC = "eAIP Viet Nam AIRAC 2026-10-29"
LAYER = {
    "kind": "base", "id": "AIRAC-2026-10-29", "source_doc": DOC,
    "source_url": "https://aim.vatm.vn/images/stories/vnaic.vn/SanPhamDichVu/AIPVietNam/AIP/2026-10-29-AIRAC/html/index-en-GB.html",
    "effective_from": "2026-10-29", "effective_to": None,
}
KIND_ORDER = {"SID": 0, "STAR": 1, "IAP": 2}
# path terminator co the khong co fix (theo kiem_tra_schema.py)
NO_FIX_OK = {"CA", "VA", "VM", "FM", "VI", "CI", "VD", "VR", "CD", "CR", "FC", "FD"}
WPT_NAME = re.compile(r"^[A-Z0-9][A-Z0-9 ()/.-]{0,30}$")


class Ctx:
    """Theo doi dau vao da doc va cac muc can_xac_nhan cua mot san bay."""

    def __init__(self, icao: str, in_dir: Path) -> None:
        self.icao, self.dir = icao, in_dir
        self.inputs: dict[str, str] = {}
        self.items: list[dict] = []
        self.excluded: list[dict] = []
        self._units: dict[str, set[str]] = {}

    def rel(self, p: Path) -> str:
        try:
            return p.resolve().relative_to(REPO).as_posix()
        except ValueError:
            return p.as_posix()

    def read(self, name: str, optional: bool = False):
        p = self.dir / name
        if not p.exists() and optional:
            return None
        raw = p.read_bytes()
        self.inputs[self.rel(p)] = hashlib.sha256(raw).hexdigest()
        return json.loads(raw.decode("utf-8"))

    def flag(self, ident: str, why: str) -> None:
        self.items.append({"id": ident, "ly_do": why})

    def units(self, page: str) -> set[str]:
        """Don vi cot thoi gian/cu ly cua bang holding tren trang (min/s/km/nm)."""
        if page not in self._units:
            data = self.read(f"{page}.tables.json", optional=True) or []
            out: set[str] = set()
            for t in data if isinstance(data, list) else data.get("tables", []):
                rows = t if isinstance(t, list) else t.get("rows", [])
                for r in rows[:3]:
                    cells = [pc.clean(c).lower() for c in r]
                    if not any(c.startswith("holding") for c in cells):
                        continue
                    for c in cells:
                        if c.startswith(("time", "distance", "leg")):
                            for k, u in (("(min", "min"), ("(s)", "s"), ("(sec", "s"), ("(km", "km"), ("(nm", "nm")):
                                if k in c:
                                    out.add(u)
            self._units[page] = out
        return self._units[page]


def dump(d: dict) -> str:
    return json.dumps(d, indent=1, ensure_ascii=False) + "\n"


# ---------------------------------------------------------------- waypoints

def build_waypoints(ctx: Ctx) -> dict:
    flat = ctx.read("waypoints.json") or {}
    by_page = ctx.read("waypoints_by_page.json") or {}
    cands: dict[str, list[tuple[str, float, float]]] = {}
    for page in sorted(by_page):
        for name, w in by_page[page].items():
            cands.setdefault(name.upper(), []).append((page, w["lat"], w["lon"]))
    for name, w in flat.items():
        c = cands.setdefault(name.upper(), [])
        if w.get("src") and all(x[0] != w["src"] for x in c):
            c.append((w["src"], w["lat"], w["lon"]))
    out: dict[str, dict] = {}
    for name in sorted(cands):
        c = [x for x in cands[name] if 5 <= x[1] <= 25 and 100 <= x[2] <= 120]
        if not c or not WPT_NAME.match(name):
            continue
        scored = sorted(c, key=lambda x: (pc.precision_s(x[1], x[2]) or 9, x[0]))
        page, lat, lon = scored[0]
        w = {"lat": lat, "lon": lon, "src": sorted({x[0] for x in c})}
        p = pc.precision_s(lat, lon)
        if p is not None:
            w["precision_s"] = p
        if max(abs(x[1] - lat) for x in c) > 0.0006 or max(abs(x[2] - lon) for x in c) > 0.0006:
            w["can_xac_nhan"] = True
            w["ly_do"] = "Toa do lech > 0.0006 do giua cac trang: " + ", ".join(
                f"{x[0]}=({x[1]},{x[2]})" for x in sorted(c))
            ctx.flag(f"{ctx.icao}/WPT/{name}", w["ly_do"])
        out[name] = w
    return out


# ---------------------------------------------------------------- procedures

def build_leg(rw: dict, kind: str, seq: int) -> tuple[dict, str | None]:
    why: list[str] = []
    pt = rw["path"]
    fix, role, w = pc.parse_fix(rw.get("wp"))
    if w:
        why.append(w)
    if pt in ("CA", "VA") and fix is not None:
        why.append(f"Chang {pt} co wp in '{rw['wp']}': dat fix=null theo README")
        fix, role = None, None
    if fix is None and pt not in NO_FIX_OK:
        why.append(f"Chang {pt} khong co ten fix trong bang AIP")
    mag, tru, w = pc.parse_course(rw.get("course"), rw.get("true_track"))
    if w:
        why.append(w)
    dist = rw.get("dist_km")
    dist = float(dist) if dist not in (None, "") else None
    alt, w = pc.parse_alt(rw.get("alt"), rw.get("alt_raw"))
    if w:
        why.append(w)
    spd, w = pc.parse_speed(rw.get("speed"), rw.get("speed_raw"))
    if w:
        why.append(w)
    vpa, tch, cgp, dgp, w = pc.parse_vpa(rw.get("vpa_cg"), kind)
    if w:
        why.append(w)
    nav, w = pc.norm_nav(rw.get("nav"))
    if w:
        why.append(w)
    leg = {
        "seq": seq, "path_terminator": pt, "fix": fix, "fix_role": role,
        "flyover": bool(rw.get("flyover")), "course_mag": mag, "course_true": tru,
        "dist_km": dist, "dist_nm": round(dist / pc.NM, 2) if dist is not None else None,
        "turn": rw.get("turn") if rw.get("turn") in ("L", "R") else None,
        "alt": alt, "speed": spd, "vpa_deg": vpa, "tch_m": tch,
        "climb_gradient_pct": cgp, "descent_gradient_pct": dgp, "nav_spec": nav,
        "raw": {"fix": rw.get("wp"), "alt": rw.get("alt_raw"), "speed": rw.get("speed_raw"),
                "course": rw.get("course")},
    }
    if why:
        leg["can_xac_nhan"] = True
        leg["ly_do"] = "; ".join(why)
    return leg, leg.get("ly_do")


def seqs_of(legs: list[dict]) -> tuple[list[int], bool]:
    """seq theo so thu tu AIP; thieu/khong tang dan -> thu tu hang (tra them co 'da thay')."""
    try:
        s = [int(str(x["serial"]).strip()) for x in legs]
    except (TypeError, ValueError):
        return list(range(1, len(legs) + 1)), True
    ok = all(a < b for a, b in zip(s, s[1:], strict=False)) and all(x >= 1 for x in s)
    return (s, False) if ok else (list(range(1, len(legs) + 1)), True)


def build_procedure(p: dict, ctx: Ctx, wps: dict) -> dict | None:
    icao, kind = ctx.icao, p["kind"]
    name = pc.norm_name(p["procedure_name"])
    pid = f"{icao}/{kind}/{name}"
    pages = list(p.get("page_files") or ([p["page_file"]] if p.get("page_file") else []))
    runways = pc.valid_runways(p.get("runways") or pc.parse_runways(p.get("chart")))
    n_items = len(ctx.items)
    notes: list[str] = []
    reasons: list[str] = []
    segs, navs, no_coord = [], [], []
    for si, s in enumerate(p["segments"]):
        role, srw = pc.segment_role(s.get("title"))
        seqs, replaced = seqs_of(s["legs"])
        if replaced:
            notes.append(f"Doan {s.get('title') or 'chung'}: bang AIP khong in so thu tu chang, seq = thu tu hang")
        legs = []
        for rw, q in zip(s["legs"], seqs, strict=True):
            leg, why = build_leg(rw, kind, q)
            if why:
                ctx.flag(f"{pid} doan {si} chang {q}", why)
            if leg["fix"] is None and leg["path_terminator"] not in NO_FIX_OK:
                ctx.excluded.append({"id": pid, "ly_do": f"Chang {q} ({leg['path_terminator']}) khong co fix: "
                                     "bang Phase 1 bi lech cot/lan bang, khong the chuan hoa dung"})
                del ctx.items[n_items:]  # PTB bi loai: bo cac muc can_xac_nhan da ghi
                return None
            if leg["fix"] and leg["fix"] not in wps and leg["fix_role"] not in ("MAPT", "THR"):
                no_coord.append(leg["fix"])
            navs.append(leg["nav_spec"])
            legs.append(leg)
        seg = {"name": s.get("title"), "role": role}
        if srw:
            seg["runways"] = srw
        seg["legs"] = legs
        segs.append(seg)
        if role == "unknown":
            msg = f"Tieu de doan khong nhan dang duoc: '{s.get('title')}'"
            notes.append(msg)
            reasons.append(msg)
    if no_coord:
        notes.insert(0, "Fix khong co toa do trong AIP: " + ", ".join(sorted(set(no_coord))))
    if not runways:
        msg = "AIP khong ghi duong CHC tren trang bang"
        notes.append(msg)
        reasons.append(msg)
    for r in reasons:
        ctx.flag(pid, r)
    leg_flags = sum(1 for s in segs for g in s["legs"] if g.get("can_xac_nhan"))
    if leg_flags:
        notes.append(f"{leg_flags} chang can_xac_nhan (xem ly_do tung chang)")
    out = {
        "id": pid, "kind": kind, "name": name, "runways": runways, "nav_spec": pc.mode_nav(navs),
        "category": "RNP", "status": "published",
        "source": {"doc": DOC, "method": "table", "pages": pages, "code": p.get("code") or None,
                   "chart_date": p.get("date") or None, "chart_title": p.get("chart")},
        "segments": segs, "can_xac_nhan": bool(reasons or leg_flags),
    }
    if notes:
        out["ghi_chu"] = notes
    return out


# ---------------------------------------------------------------- holdings

def _entries(text, reasons: list[str], what: str):
    """'1 <= FL140 1.5 > FL140' -> [(gia tri, when)]. Khong doc duoc -> []."""
    t = pc.clean(text)
    if not t:
        return []
    conds, rest = pc.parse_conditions(t)
    garbled = "(cid:" in t
    if garbled:
        reasons.append(f"{what} bi loi font (cid), chi giu phan doc duoc: {t}")
        rest = pc.clean(re.sub(r"\(cid:\d+\)", "", rest)).strip("-+@ ")
    if conds:
        if any(c[4] == "=" for c in conds):
            reasons.append(f"{what}: dau '=' doc nhu '<=' (loi font): {t}")
        if rest:
            reasons.append(f"{what} con phan chua doc: {rest}")
        return [(c, {"fl_op": c[2], "fl": c[3]}) for c in conds]
    m = re.fullmatch(r"(\d+(?:\.\d+)?)", t)
    if m:
        return [((None, float(t)), None)]
    reasons.append(f"{what} khong doc duoc: {t}")
    return []


def build_holding(h: dict, hid: str, pages: list[str], ctx: Ctx, procs: list[dict]) -> dict:
    reasons: list[str] = []
    page = pages[0]
    mag, tru, w = pc.parse_course(h.get("inbound"))
    if w:
        reasons.append(w)
    alt, w = pc.parse_alt(h.get("alt"), h.get("alt_raw"))
    if w:
        reasons.append(w)
    nav, w = pc.norm_nav(h.get("nav"))
    if w:
        reasons.append(w)
    units = set().union(*(ctx.units(pg) for pg in pages))
    unit = next(iter(units)) if len(units) == 1 else None
    tm, dist = [], []
    ents = _entries(h.get("time_raw"), reasons, "Thoi gian")
    if ents and unit is None:
        reasons.append(f"Khong xac dinh don vi cot thoi gian/cu ly (tieu de bang) tren trang {page}")
        ents = []
    for e, when in ents:
        v = e[1]
        if unit in ("min", "s"):
            tm.append({"value": pc.num(round(v / 60, 4) if unit == "s" else v), "when": when})
        else:
            dist.append({"value": pc.num(round(v * (pc.NM if unit == "nm" else 1), 3)), "when": when})
    speeds = []
    sp = h.get("speed")
    if sp and sp["type"] == "RAW":
        for e, when in _entries(sp["raw"], reasons, "Toc do"):
            s = pc.speed_of({"-": "AT_OR_BELOW", "+": "AT_OR_ABOVE"}.get(e[0], "AT"), e[1], "km/h",
                            f"{e[0]}{pc.num(e[1])} {e[4]} FL{e[3]}", when)
            if s:
                speeds.append(s)
    elif sp:
        s, w = pc.parse_speed(sp, h.get("speed_raw"))
        if s:
            speeds.append(s)
        if w:
            reasons.append(w)
    elif not pc.is_dash(h.get("speed_raw")):
        reasons.append(f"Toc do in '{pc.clean(h.get('speed_raw'))}' nhung khong doc ra")
    out = {
        "id": hid, "fix": h["fix"].upper(), "inbound_mag": mag, "inbound_true": tru,
        "turn": h.get("turn") if h.get("turn") in ("L", "R") else None,
        "leg_time_min": tm, "leg_dist_km": dist, "alt": alt, "speed": speeds, "nav_spec": nav,
        "procedures": sorted({p["id"] for p in procs if set(pages) & set(p["source"]["pages"])}),
        "source": {"doc": DOC, "method": "table", "pages": pages, "code": h.get("code") or None,
                   "chart_date": None, "chart_title": h.get("chart")},
        "raw": {"inbound": h.get("inbound"), "time": h.get("time_raw"), "alt": h.get("alt_raw"),
                "speed": h.get("speed_raw")},
        "can_xac_nhan": bool(reasons),
    }
    if reasons:
        out["ly_do"] = "; ".join(reasons)
        ctx.flag(hid, out["ly_do"])
    return out


def build_holdings(ctx: Ctx, procs: list[dict]) -> list[dict]:
    raw = ctx.read("holdings.json") or []
    groups: dict[str, dict[tuple, dict]] = {}
    for h in raw:  # thu tu file = thu tu trang
        key = tuple(pc.clean(h.get(k)) for k in ("inbound", "magvar", "time_raw", "turn", "alt_raw",
                                                  "speed_raw", "nav"))
        g = groups.setdefault(h["fix"].upper(), {}).setdefault(key, {"h": h, "pages": []})
        if h["page_file"] not in g["pages"]:
            g["pages"].append(h["page_file"])
    out = []
    for fix, variants in groups.items():
        for n, g in enumerate(variants.values(), 1):
            hid = f"{ctx.icao}/HOLDING/{fix}" + (f"#{n}" if n > 1 else "")
            out.append(build_holding(g["h"], hid, g["pages"], ctx, procs))
    return sorted(out, key=lambda x: (x["fix"], x["id"]))


# ---------------------------------------------------------------- san bay

def process_airport(icao: str, in_dir: Path, at: str) -> tuple[dict, dict]:
    ctx = Ctx(icao, in_dir / icao)
    wps = build_waypoints(ctx)
    merged: dict[str, dict] = {}
    for p in ctx.read("procedures.json"):
        built = build_procedure(p, ctx, wps)
        if built is None:
            continue
        old = merged.get(built["id"])
        if old:
            ctx.flag(built["id"], "Hai PTB Phase 1 trung id sau chuan hoa ten: giu ban dau, bo ban sau")
            continue
        merged[built["id"]] = built
    procs = sorted(merged.values(), key=lambda x: (KIND_ORDER[x["kind"]], x["name"]))
    holds = build_holdings(ctx, procs)
    ctx.read("holdings.json")
    doc = {
        "schema_version": "1.0", "icao": icao, "layer": LAYER,
        "generated": {"tool": "chuan_hoa_ptb.py", "at": at, "inputs": sorted(ctx.inputs),
                      "input_sha256": dict(sorted(ctx.inputs.items()))},
        "waypoints": wps, "procedures": procs, "holdings": holds,
    }
    legs = [g for p in procs for s in p["segments"] for g in s["legs"]]
    alts = [g["alt"] for g in legs if g["alt"]]
    stats = {
        "procedures": len(procs), "legs": len(legs), "alt": len(alts),
        "BETWEEN": sum(1 for a in alts if a["type"] == "BETWEEN"),
        "speed": sum(1 for g in legs if g["speed"]), "holdings": len(holds), "waypoints": len(wps),
        "can_xac_nhan": len(ctx.items), "loai_tru": len(ctx.excluded),
    }
    return doc, {"stats": stats, "items": ctx.items, "excluded": ctx.excluded}


def main(argv: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("icao", nargs="*")
    ap.add_argument("--in", dest="inp", type=Path, default=DEF_IN)
    ap.add_argument("--out", type=Path, default=DEF_OUT)
    ap.add_argument("--at", default=DEF_AT)
    ap.add_argument("--report", type=Path, default=DEF_REPORT)
    a = ap.parse_args(argv)
    icaos = [x.upper() for x in a.icao] or sorted(
        d.name for d in a.inp.iterdir() if (d / "procedures.json").exists())
    a.out.mkdir(parents=True, exist_ok=True)
    rep: dict = {"airports": {}, "can_xac_nhan": [], "loai_tru": []}
    for icao in icaos:
        doc, info = process_airport(icao, a.inp, a.at)
        with open(a.out / f"{icao}.json", "w", encoding="utf-8", newline="\n") as f:
            f.write(dump(doc))
        rep["airports"][icao] = info["stats"]
        rep["can_xac_nhan"] += info["items"]
        rep["loai_tru"] += info["excluded"]
        print(icao, " ".join(f"{k}={v}" for k, v in info["stats"].items()))
    rep["tong"] = dict(Counter({k: sum(s[k] for s in rep["airports"].values())
                                for k in next(iter(rep["airports"].values()))}))
    with open(a.report, "w", encoding="utf-8", newline="\n") as f:
        f.write(dump(rep))
    if not ALIAS.exists():
        ALIAS.write_text(dump({"_mo_ta": "Bang alias ten PTB giua AIP va du lieu hinh hoc "
                               "(Phase 3 se dien); khoa = ten trong du lieu hinh hoc, gia tri = id PTB canonical",
                               "alias": {}}), encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
