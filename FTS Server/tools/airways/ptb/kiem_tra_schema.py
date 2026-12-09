"""Kiem tra moi file PTB canonical trong FTS Server/data/ptb (base/, sup/, vi_du/).

Hai lop kiem tra:
  1. JSON Schema (ptb_canonical.schema.json, draft 2020-12) -- cau truc, kieu, enum.
  2. Bat bien ngu nghia (README.md muc 9): id khop icao/kind/name va duy nhat; seq tang dan
     trong mot doan; AT co hai bien bang nhau; BETWEEN lower < upper; ft/kt khop quy doi tu src;
     chang CA/VA khong co fix; fix co trong waypoints hoac PTB co ghi chu; holding speed[]
     khong co hai dieu kien trung; lop SUP: status withdrawn -> segments rong.

Dung:
  python kiem_tra_schema.py                 # toan bo thu muc data/ptb
  python kiem_tra_schema.py <file.json>...  # tung file
Thoat 0 khi sach, 1 khi co loi. Khong sua file.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import jsonschema

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
DATA = REPO / "FTS Server" / "data" / "ptb"
SCHEMA = DATA / "ptb_canonical.schema.json"

M2FT, KMH2KT = 3.28084, 0.539957


def ft_tu(q: dict | None) -> int | None:
    """Quy doi mot quantity do cao sang ft dung quy tac README muc 3."""
    if q is None:
        return None
    u, v = q["unit"], q["value"]
    if u == "m":
        return round(v * M2FT)
    if u == "FL":
        return round(v * 100)
    if u == "ft":
        return round(v)
    return None


def kt_tu(q: dict) -> int | None:
    if q["unit"] == "km/h":
        return round(q["value"] * KMH2KT)
    if q["unit"] == "kt":
        return round(q["value"])
    return None


def loi_alt(alt: dict, o: str, loi: list[str]) -> None:
    t = alt["type"]
    lo, hi = alt["lower_ft"], alt["upper_ft"]
    if t == "AT" and lo != hi:
        loi.append(f"{o}: AT nhung lower_ft {lo} != upper_ft {hi}")
    if t == "BETWEEN" and not (lo is not None and hi is not None and lo < hi):
        loi.append(f"{o}: BETWEEN can lower_ft < upper_ft, co {lo} / {hi}")
    for ten, gia_tri, src in (("lower_ft", lo, alt["src"]["lower"]), ("upper_ft", hi, alt["src"]["upper"])):
        if gia_tri is None and src is None:
            continue
        if (gia_tri is None) != (src is None):
            loi.append(f"{o}: {ten}={gia_tri} nhung src={src}")
            continue
        if ft_tu(src) != gia_tri:
            loi.append(f"{o}: {ten}={gia_tri} khong khop quy doi tu {src} (= {ft_tu(src)})")


def loi_speed(sp: dict, o: str, loi: list[str]) -> None:
    if kt_tu(sp["src"]) != sp["kt"]:
        loi.append(f"{o}: kt={sp['kt']} khong khop quy doi tu {sp['src']} (= {kt_tu(sp['src'])})")


def kiem_tra_ngu_nghia(d: dict, ten_file: str) -> list[str]:
    loi: list[str] = []
    icao = d["icao"]
    if not ten_file.startswith(icao):
        loi.append(f"ten file {ten_file} khong bat dau bang icao {icao}")
    wps = d["waypoints"]
    ids: set[str] = set()
    for p in d["procedures"]:
        pid = p["id"]
        if pid != f"{icao}/{p['kind']}/{p['name']}":
            loi.append(f"{pid}: id khong khop icao/kind/name ({icao}/{p['kind']}/{p['name']})")
        if pid in ids:
            loi.append(f"{pid}: id trung trong file")
        ids.add(pid)
        if p["status"] == "withdrawn" and p["segments"]:
            loi.append(f"{pid}: withdrawn nhung con segments")
        if p["status"] == "withdrawn" and d["layer"]["kind"] != "sup":
            loi.append(f"{pid}: withdrawn chi duoc dung trong lop sup")
        if not p["runways"] and p["status"] == "published" and not p["can_xac_nhan"]:
            loi.append(f"{pid}: khong co runways ma khong can_xac_nhan")
        thieu_toa_do: list[str] = []
        for si, s in enumerate(p["segments"]):
            seq_truoc = 0
            for leg in s["legs"]:
                o = f"{pid} doan {si} ({s['name']}) chang {leg['seq']}"
                if leg["seq"] <= seq_truoc:
                    loi.append(f"{o}: seq khong tang dan (truoc do {seq_truoc})")
                seq_truoc = leg["seq"]
                if leg["path_terminator"] in ("CA", "VA") and leg["fix"] is not None:
                    loi.append(f"{o}: chang {leg['path_terminator']} phai co fix=null")
                if leg["path_terminator"] not in ("CA", "VA", "VM", "FM", "VI", "CI", "VD", "VR", "CD", "CR", "FC", "FD") and leg["fix"] is None:
                    loi.append(f"{o}: chang {leg['path_terminator']} thieu fix")
                if leg["fix"] and leg["fix"] not in wps and leg.get("fix_role") not in ("MAPT", "THR"):
                    thieu_toa_do.append(leg["fix"])
                if leg["alt"]:
                    loi_alt(leg["alt"], o, loi)
                if leg["speed"]:
                    loi_speed(leg["speed"], o, loi)
                if leg.get("can_xac_nhan") and not leg.get("ly_do"):
                    loi.append(f"{o}: can_xac_nhan nhung khong co ly_do")
        if thieu_toa_do and not p.get("ghi_chu"):
            loi.append(f"{pid}: fix khong co toa do trong waypoints ma PTB khong co ghi_chu: {sorted(set(thieu_toa_do))}")
        if p["category"] == "CONVENTIONAL" and p["source"]["method"] != "manual":
            loi.append(f"{pid}: CONVENTIONAL phai co source.method=manual")
        if p["source"]["method"] == "manual":
            for s in p["segments"]:
                for leg in s["legs"]:
                    if not leg.get("can_xac_nhan"):
                        loi.append(f"{pid}: nhap tay nhung chang {leg['seq']} khong can_xac_nhan")
    for h in d["holdings"]:
        hid = h["id"]
        if not hid.startswith(f"{icao}/HOLDING/{h['fix']}"):
            loi.append(f"{hid}: id khong khop icao/HOLDING/fix")
        if hid in ids:
            loi.append(f"{hid}: id trung trong file")
        ids.add(hid)
        if h["alt"]:
            loi_alt(h["alt"], hid, loi)
        dk: set[str] = set()
        for sp in h["speed"]:
            loi_speed(sp, hid, loi)
            k = json.dumps(sp.get("when"), sort_keys=True)
            if k in dk:
                loi.append(f"{hid}: hai toc do cung dieu kien {k}")
            dk.add(k)
        if h["can_xac_nhan"] and not h.get("ly_do"):
            loi.append(f"{hid}: can_xac_nhan nhung khong co ly_do")
    if d["layer"]["kind"] == "base" and not d["layer"]["id"].startswith("AIRAC-"):
        loi.append("lop base phai co id AIRAC-...")
    if d["layer"]["kind"] == "sup" and not d["layer"]["id"].startswith("SUP-"):
        loi.append("lop sup phai co id SUP-...")
    return loi


def kiem_tra_file(path: Path, validator: jsonschema.Draft202012Validator) -> list[str]:
    try:
        d = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        return [f"JSON hong: {e}"]
    loi = [f"schema: {'/'.join(str(x) for x in e.absolute_path)}: {e.message[:160]}"
           for e in sorted(validator.iter_errors(d), key=lambda e: list(e.absolute_path))]
    if loi:
        return loi
    return kiem_tra_ngu_nghia(d, path.name)


def main(argv: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    validator = jsonschema.Draft202012Validator(schema, format_checker=jsonschema.FormatChecker())
    files = [Path(a) for a in argv] or sorted(
        p for sub in ("base", "sup", "vi_du") for p in (DATA / sub).rglob("*.json")
    )
    tong = 0
    for f in files:
        loi = kiem_tra_file(f, validator)
        tong += len(loi)
        print(f"{'OK ' if not loi else 'LOI'} {f.relative_to(REPO) if f.is_relative_to(REPO) else f}" + (f"  ({len(loi)} loi)" if loi else ""))
        for x in loi[:40]:
            print("    -", x)
        if len(loi) > 40:
            print(f"    ... va {len(loi) - 40} loi nua")
    print(f"{len(files)} file, {tong} loi")
    return 1 if tong else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
