"""Ham doc/chuan hoa dung chung cho chuan_hoa_ptb.py (khong doc file, khong ghi file).

Moi ham la ham thuan tuy: nhan chuoi/dict cua Phase 1 (procedures.json, holdings.json),
tra ve gia tri canonical (README.md cua FTS Server/data/ptb) va ly do can_xac_nhan neu co.
"""
from __future__ import annotations

import re
from collections import Counter

M2FT, KMH2KT, NM = 3.28084, 0.539957, 1.852
ALT_UNITS = ("m", "FL", "ft")
DASH = "-–—‒−\ufffd"
RWY_TOK = r"\d{2}[LRC]?"
NAV_FIX = {"RNP1": "RNP 1", "RNAV1": "RNAV 1", "RNP ACPH": "RNP APCH"}
OPS = {"≤": "<=", "<=": "<=", "=": "<=", "<": "<", "≥": ">=", ">=": ">=", ">": ">"}
COND_RE = re.compile(
    r"([+\-@]?)\s*(\d+(?:\.\d+)?)\s*(≤|<=|=|<|≥|>=|>)\s*FL\s*(\d+)")


def num(v: float | int) -> int | float:
    """So nguyen neu la so nguyen (2450.0 -> 2450), nguoc lai giu nguyen."""
    f = float(v)
    return int(f) if f.is_integer() else f


def clean(s) -> str:
    return re.sub(r"\s+", " ", str(s or "")).strip()


def is_dash(s) -> bool:
    c = clean(s)
    return c == "" or all(ch in DASH for ch in c)


def norm_name(raw: str) -> str:
    """'ILS Y RWY 27' -> 'ILS Y 27': hoa, mot dau cach, bo token RWY."""
    toks = [t for t in clean(raw).upper().split(" ") if t != "RWY"]
    return " ".join(toks)


def parse_runways(text: str | None) -> list[str]:
    """'RWY 35L/R' -> ['35L','35R']; 'RWY 10L/10R'; 'RWY 09'. Khong co RWY -> []."""
    m = re.search(rf"RWY\s*({RWY_TOK}(?:\s*/\s*(?:\d{{2}})?[LRC]?)*)", (text or "").upper())
    if not m:
        return []
    out: list[str] = []
    base = ""
    for i, tok in enumerate(t.strip() for t in m.group(1).split("/")):
        if not tok:
            continue
        if i == 0:
            base = tok[:2]
        elif re.fullmatch(r"[LRC]", tok):
            tok = base + tok
        if re.fullmatch(RWY_TOK, tok) and tok not in out:
            out.append(tok)
    return out


def valid_runways(rws) -> list[str]:
    """Giu duong CHC dung mau schema (^[0-3][0-9][LRC]?$), bo trung, giu thu tu."""
    out: list[str] = []
    for r in rws or []:
        if re.fullmatch(r"[0-3]\d[LRC]?", r) and r not in out:
            out.append(r)
    return out


def segment_role(title: str | None) -> tuple[str, list[str]]:
    """Tieu de doan -> (role, runways cua doan)."""
    if title is None:
        return "common", []
    t = clean(title).upper()
    if t.startswith("INITIAL CLIMB"):
        return "initial_climb", valid_runways(parse_runways(t))
    if t.endswith("TRANSITION"):
        return "transition", []
    if t.startswith("FROM "):
        return "from_fix", []
    if re.match(r"^RWY ?\d\d[LRC]?", t):
        return "runway", valid_runways(parse_runways(t))
    for key, role in (("INITIAL APPROACH", "initial"), ("INTERMEDIATE APPROACH", "intermediate"),
                      ("FINAL APPROACH", "final"), ("MISSED APPROACH", "missed")):
        if t == key:
            return role, []
    return "unknown", []


def parse_fix(wp: str | None) -> tuple[str | None, str | None, str | None]:
    """wp AIP -> (fix, fix_role, ly_do). Bon dang MAPT, THR, RWxx, ten thuong."""
    s = clean(wp).upper()
    if not s:
        return None, None, None
    rw = r"(\d{2}[LRCD]?)"
    m = re.fullmatch(rf"(?:RWY|THR|RW) ?{rw} ?\(MAPT\)(?: [A-Z]+)?", s)
    if m:
        return "RW" + m[1], "MAPT", None
    m = re.fullmatch(rf"MAPT ?\((?:THR|RWY) ?{rw}\)", s) or re.fullmatch(rf"MAPT RWY ?{rw}", s)
    if m:
        return "RW" + m[1], "MAPT", None
    m = re.fullmatch(rf"(RWY|THR) ?{rw}", s)
    if m:
        return "RW" + m[2], ("THR" if m[1] == "THR" else None), None
    m = re.fullmatch(r"([A-Z0-9]+) ?\(MAPT\)(?: [A-Z]+)?", s)
    if m:
        return m[1], "MAPT", None
    if s == "MAPT":
        return "MAPT", "MAPT", None
    m = re.fullmatch(r"([A-Z0-9]+) ?\((?:LNAV|VNAV|LNAV/VNAV)\)", s)
    if m:
        return m[1], None, None
    if re.fullmatch(r"[A-Z0-9]+", s):
        return s, None, None
    return s, None, f"Ten fix khong theo mau da biet: {wp}"


def _angle(x: str | None) -> float | None:
    if x is None or x == "":
        return None
    v = float(x)
    return v if 0 <= v <= 360 else None


def parse_course(s, true_track=None) -> tuple[int | float | None, int | float | None, str | None]:
    """'126(125.0)' / '223 (222.6)' / '233°(232.4°)' / '126' -> (mag, true, ly_do)."""
    c = clean(s).replace("°", "")
    mag = tru = None
    why = None
    if c and not is_dash(c):
        m = re.fullmatch(r"(\d+(?:\.\d+)?)\s*(?:\(\s*(\d+(?:\.\d+)?)?\s*\)?)?", c)
        if m:
            mag, tru = _angle(m[1]), _angle(m[2])
            if "(" in c and tru is None:
                why = f"Huong in bi cat/khong doc het: {s}"
            if mag is None:
                why = f"Huong ngoai 0-360: {s}"
        else:
            why = f"Huong khong doc duoc: {s}"
    if tru is None and true_track and not is_dash(true_track):
        t = clean(true_track).replace("°", "")
        m = re.fullmatch(r"(\d+(?:\.\d+)?)\s*(?:\(\s*(\d+(?:\.\d+)?)\s*\))?", t)
        if m:
            tru = _angle(m[2] or m[1])
            if tru is not None and mag is not None:
                why = None
    return (num(mag) if mag is not None else None, float(tru) if tru is not None else None, why)


def ft_of(q: dict | None) -> int | None:
    if q is None:
        return None
    if q["unit"] == "ft":
        return round(q["value"])
    return round(q["value"] * M2FT) if q["unit"] == "m" else round(q["value"] * 100)


def _qty(v, unit: str) -> dict:
    return {"value": num(v), "unit": unit}


def parse_alt(c: dict | None, raw_cell: str | None) -> tuple[dict | None, str | None]:
    """Rang buoc do cao Phase 1 -> alt_constraint canonical (ft quy doi mot lan)."""
    if c is None:
        if not is_dash(raw_cell):
            return None, f"Do cao in '{clean(raw_cell)}' nhung parser Phase 1 khong doc ra rang buoc"
        return None, None
    t = c["type"]
    if t == "RAW":
        return None, f"Rang buoc do cao khong doc duoc: {c['raw']}"
    if t == "BETWEEN":
        lu = c.get("lower_unit", c["unit"])
        uu = c.get("upper_unit", c["unit"])
        lo, hi = _qty(c["lower"], lu), _qty(c["upper"], uu)
        if lu not in ALT_UNITS or uu not in ALT_UNITS:
            return None, f"Don vi do cao la: {c['raw']}"
        if not ft_of(lo) < ft_of(hi):
            return None, f"BETWEEN co bien duoi >= bien tren: {c['raw']}"
        return {"type": t, "lower_ft": ft_of(lo), "upper_ft": ft_of(hi),
                "src": {"lower": lo, "upper": hi}, "raw": c["raw"]}, None
    if c["unit"] not in ALT_UNITS:
        return None, f"Don vi do cao la: {c['raw']}"
    q = _qty(c["value"], c["unit"])
    f = ft_of(q)
    lo, hi = {"AT": (q, q), "AT_OR_ABOVE": (q, None), "AT_OR_BELOW": (None, q)}[t]
    return {"type": t, "lower_ft": f if lo else None, "upper_ft": f if hi else None,
            "src": {"lower": lo, "upper": hi}, "raw": c["raw"]}, None


def speed_of(typ: str, v, unit: str, raw: str, when=None) -> dict | None:
    if unit not in ("km/h", "kt") or typ not in ("AT", "AT_OR_ABOVE", "AT_OR_BELOW"):
        return None
    kt = round(float(v) * KMH2KT) if unit == "km/h" else round(float(v))
    out = {"type": typ, "kt": kt, "src": _qty(v, unit), "raw": raw}
    if when is not None:
        out["when"] = when
    return out


def parse_speed(c: dict | None, raw_cell: str | None) -> tuple[dict | None, str | None]:
    if c is None:
        if not is_dash(raw_cell):
            return None, f"Toc do in '{clean(raw_cell)}' nhung parser Phase 1 khong doc ra rang buoc"
        return None, None
    if c["type"] == "RAW":
        return None, f"Rang buoc toc do khong doc duoc: {c['raw']}"
    sp = speed_of(c["type"], c["value"], c["unit"], c["raw"])
    return (sp, None) if sp else (None, f"Don vi toc do la: {c['raw']}")


def norm_nav(n) -> tuple[str | None, str | None]:
    s = clean(n).upper()
    if not s or is_dash(s) or s == "X":
        return None, None
    if s in NAV_FIX:
        why = f"Nav spec in sai chinh ta '{s}', doc thanh '{NAV_FIX[s]}'" if s == "RNP ACPH" else None
        return NAV_FIX[s], why
    return s, None


def mode_nav(navs: list[str | None]) -> str | None:
    c = Counter(n for n in navs if n)
    return c.most_common(1)[0][0] if c else None


def parse_vpa(s, kind: str) -> tuple[float | None, float | None, float | None, float | None, str | None]:
    """vpa_cg -> (vpa_deg, tch_m, climb_gradient_pct, descent_gradient_pct, ly_do).

    '-3.00°/ 15.25' -> vpa -3.0, tch 15.25; SID '5.1' hoac '6.0%' -> climb gradient (%);
    IAP '-6.1%' -> descent gradient 6.1 (%).
    """
    c = clean(s).replace("−", "-")
    if is_dash(c):
        return None, None, None, None, None
    m = re.fullmatch(r"(-?\d+(?:\.\d+)?)\s*(°|%)?\s*(?:/\s*(\d+(?:\.\d+)?))?", c)
    if not m:
        return None, None, None, None, f"VPA khong doc duoc: {c}"
    v, unit = float(m[1]), m[2]
    tch = float(m[3]) if m[3] else None
    if unit == "%":
        if tch is not None:
            return None, None, None, None, f"Do doc kem TCH in dang % (khong co truong): {c}"
        if v < 0:
            return None, None, None, -v, None
        return None, None, v, None, None
    if unit is None and not c.startswith("-"):
        if kind == "SID" and tch is None:
            return None, None, v, None, None
        return None, None, None, None, f"VPA khong dau/khong don vi: {c}"
    return v, tch, None, None, None


def precision_s(lat: float, lon: float) -> float | None:
    """Do phan giai (giay cung) suy tu so thap phan: 1 / 0.1 / 0.01; khong suy duoc -> None."""
    for p in (1, 0.1, 0.01):
        if all(abs(x * 3600 / p - round(x * 3600 / p)) * p < 0.003 for x in (lat, lon)):
            return p
    return None


def parse_conditions(text: str | None) -> tuple[list[tuple[str, float, str, int, str]], str]:
    """'-425 <= FL140 -445 > FL140' -> ([(dau, so, op, fl, op_goc)], phan con lai chua doc)."""
    t = clean(text)
    found = [(m[1], float(m[2]), OPS[m[3]], int(m[4]), m[3]) for m in COND_RE.finditer(t)]
    return found, clean(COND_RE.sub("", t))
