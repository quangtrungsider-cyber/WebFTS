"""Kiem chung DOC LAP viec gop phuong thuc Concept V4 (tu KMZ 3D) vao VVLT/VVTS.

Khong import gi tu build_ptb_from_kmz_3d.py. Cac phep kiem:
  [1] Bo cu nguyen ven: moi feature id co trong backup van con, thuoc tinh +
      hinh hoc khong doi (so sanh sau).
  [2] Doi chieu CHEO tung chang V4 voi bang ma hoa (ptb.json):
      course/dist/path/serial khop; rang buoc cao do/toc do khop.
  [3] Hinh hoc: hai dau chang TF trung toa do waypoint (Full Wpts List);
      Z khop rang buoc cao do tai fix cuoi (voi chang co rang buoc AT).
  [4] Index: moi id trong index ton tai trong geojson va nguoc lai (phan V4);
      khoa VVLTPTB/VVTSPTB da go; ten cu con nguyen.
Chay: python verify_ptb_kmz_3d.py ptb.json <backup_stamp>   (vd 20261215_140102)
"""
from __future__ import annotations

import json
import math
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
KMZ_DIR = os.path.join(REPO, "WebATM", "static", "data", "vatm_kmz")
PROC_DIR = os.path.join(KMZ_DIR, "procedures_by_airport")
INDEX_PATH = os.path.join(KMZ_DIR, "procedures_index.json")
BACKUP_DIR = os.path.join(KMZ_DIR, "_backup_procedures_kml_rebuild")

FT = 0.3048
loi: list[str] = []
dat = 0


def ok(cond, msg):
    global dat
    if cond:
        dat += 1
    else:
        loi.append(msg)
    return cond


def tolf(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def norm_name(ten, nguon, kind):
    if kind == "IAP" or not ten:
        m = re.search(r"RNP_Z_\w+?_(\w+)\.docx", nguon or "", re.I)
        return f"RNP Z RWY{m.group(1).upper()}" if m else (ten or nguon)
    return re.sub(r"\s+(DEPARTURE|ARRIVAL)$", "", ten).strip()


def main():
    ptb_json, stamp = sys.argv[1], sys.argv[2]
    with open(ptb_json, encoding="utf-8") as f:
        ptb = json.load(f)
    wp = ptb["waypoints"]
    with open(INDEX_PATH, encoding="utf-8") as f:
        index = json.load(f)

    print("=" * 74)
    print("KIEM CHUNG DOC LAP - gop Concept V4 (KMZ 3D) vao VVLT/VVTS")
    print("=" * 74)

    ok("VVLTPTB" not in index and "VVTSPTB" not in index,
       "khoa song song VVLTPTB/VVTSPTB van con trong index")

    for icao in ("VVLT", "VVTS"):
        print(f"\n--- {icao} ---")
        cur_p = os.path.join(PROC_DIR, f"vatm_procedures_{icao}.geojson")
        bak_p = os.path.join(BACKUP_DIR, f"vatm_procedures_{icao}.geojson.bak_kmz_v4_{stamp}")
        with open(cur_p, encoding="utf-8") as f:
            cur = json.load(f)
        with open(bak_p, encoding="utf-8") as f:
            bak = json.load(f)

        # [1] bo cu nguyen ven (bo qua feature V4/PTB cu trong backup neu co)
        cur_by_id = {x["properties"]["id"]: x for x in cur["features"]}
        old_feats = [x for x in bak["features"]
                     if not str(x["properties"].get("id", "")).startswith(f"{icao}_V4_")]
        mat = [x["properties"]["id"] for x in old_feats if x["properties"]["id"] not in cur_by_id]
        ok(not mat, f"{icao}: {len(mat)} feature cu BIEN MAT (vd {mat[:3]})")
        doi = 0
        for x in old_feats:
            y = cur_by_id.get(x["properties"]["id"])
            if y and json.dumps(x, sort_keys=True) != json.dumps(y, sort_keys=True):
                doi += 1
        ok(doi == 0, f"{icao}: {doi} feature cu BI SUA DOI")
        print(f"  [1] bo cu: {len(old_feats)} feature giu nguyen ven")

        v4 = [x for x in cur["features"] if x["properties"]["id"].startswith(f"{icao}_V4_")]
        print(f"  [2] doi chieu {len(v4)} feature V4 voi bang ma hoa")

        # bang tra cuu bang ma hoa: (proc, serial, path) -> leg  (va theo from/to)
        legs_idx = {}
        for pr in ptb["airports"][icao]["procedures"]:
            pname = norm_name(pr["ten"], pr["nguon"], pr["kind"])
            for s in pr["sections"]:
                prev = None
                for lg in s["legs"]:
                    if lg["path"] in ("TF", "CF", "DF", "HM") and lg["wpt"]:
                        legs_idx.setdefault((pname, lg["path"], prev, lg["wpt"]), []).append(lg)
                    if lg["wpt"]:
                        prev = lg["wpt"]

        n_match = n_crs = n_alt = n_spd = 0
        for x in v4:
            p = x["properties"]
            if p["procedure_type"] == "HOLDING":
                continue
            pn, path = p["procedure_name"], p.get("path")
            tu = (p.get("name", "").split("-")[0]
                  if "-" in p.get("name", "") and not p.get("name", "").startswith(("CF ", "DF ", "HM "))
                  else None)
            den = p.get("end_fix")
            if path not in ("TF", "CF", "DF", "HM") or not den:
                continue
            key = (pn, path, tu, den)
            cands = legs_idx.get(key) or legs_idx.get((pn, path, None, den)) or [
                lg for (q, pa, fr, to), v in legs_idx.items() if q == pn and pa == path and to == den
                for lg in v]
            if not cands:
                loi.append(f"{icao}/{pn}: chang {path}->{den} KHONG co trong bang ma hoa")
                continue
            n_match += 1

            # Cua so cao do: KMZ viet '-FL120/+7000', bang viet '-FL120 +7000'
            # -> chuan hoa bo het khoang trang va '/' truoc khi so.
            def nrm(v):
                return re.sub(r"[\s/]+", "", v or "")

            # Hai leg CF cung fix dich co the thuoc hai dau duong CHC khac
            # nhau (course khac nhau) -> DAT neu khop voi BAT KY ung vien nao.
            if p.get("course_true") is not None:
                if any(lg["course_true"] is not None
                       and abs(p["course_true"] - lg["course_true"]) < 0.051
                       for lg in cands):
                    n_crs += 1
                else:
                    loi.append(f"{icao}/{pn}/{den}: course KMZ={p['course_true']} "
                               f"bang={[lg['course_true'] for lg in cands]}")
            raw_kmz = nrm(p.get("alt_raw"))
            tabs = [nrm((lg["alt"] or {}).get("raw")) for lg in cands]
            if raw_kmz in tabs or (not raw_kmz and any(t in ("", "–", "-") for t in tabs)):
                n_alt += 1
            else:
                loi.append(f"{icao}/{pn}/{den}: alt KMZ='{p.get('alt_raw')}' bang={tabs}")
            spd_kmz = nrm(p.get("speed_raw"))
            tabs = [nrm((lg["speed"] or {}).get("raw")) for lg in cands]
            if spd_kmz in tabs or (not spd_kmz and any(t in ("", "–", "-") for t in tabs)):
                n_spd += 1
            else:
                loi.append(f"{icao}/{pn}/{den}: speed KMZ='{p.get('speed_raw')}' bang={tabs}")
        print(f"      khop bang ma hoa: {n_match} chang | course {n_crs} | alt {n_alt} | speed {n_spd}")
        ok(n_match > 0, f"{icao}: khong doi chieu duoc chang nao")

        # [3] hinh hoc: dau/cuoi chang TF trung waypoint; Z tai fix @alt
        n_geo = n_z = 0
        for x in v4:
            p = x["properties"]
            if p.get("path") != "TF" or "-" not in p.get("name", ""):
                continue
            g = x["geometry"]
            if g["type"] != "LineString":
                continue
            tu, den = p["name"].split("-", 1)
            c0, c1 = g["coordinates"][0], g["coordinates"][-1]
            okg = True
            for nm, c in ((tu, c0), (den, c1)):
                if nm in wp:
                    if abs(c[0] - wp[nm][0]) > 2e-4 or abs(c[1] - wp[nm][1]) > 2e-4:
                        okg = False
                        loi.append(f"{icao}/{p['procedure_name']}: dau chang {nm} lech toa do "
                                   f"({c[0]:.5f},{c[1]:.5f} vs {wp[nm][0]:.5f},{wp[nm][1]:.5f})")
            if okg:
                n_geo += 1
            if p.get("alt_type") == "AT" and tolf(p.get("alt_ft")) is not None:
                z_exp = p["alt_ft"] * FT
                if abs(c1[2] - z_exp) <= 0.6:
                    n_z += 1
                else:
                    loi.append(f"{icao}/{p['procedure_name']}/{p.get('end_fix')}: Z cuoi {c1[2]} m "
                               f"!= rang buoc @{p['alt_ft']} ft ({z_exp:.1f} m)")
        print(f"  [3] hinh hoc: {n_geo} chang TF trung toa do waypoint; {n_z} chang Z khop @alt")
        ok(n_geo > 0, f"{icao}: khong chang TF nao kiem tra duoc hinh hoc")

        # [4] index <-> geojson
        ids_v4 = {x["properties"]["id"] for x in v4}
        ids_index = set()
        for t, names in index.get(icao, {}).items():
            for nm, ids in names.items():
                for i in ids:
                    if i.startswith(f"{icao}_V4_"):
                        ids_index.add(i)
        ok(ids_index == ids_v4,
           f"{icao}: index/geojson lech nhau ({len(ids_index - ids_v4)} chi co index, "
           f"{len(ids_v4 - ids_index)} chi co geojson)")
        # ten cu con nguyen
        with open(os.path.join(BACKUP_DIR, f"procedures_index.json.bak_kmz_v4_{stamp}"),
                  encoding="utf-8") as f:
            idx_bak = json.load(f)
        thieu = []
        for t, names in idx_bak.get(icao, {}).items():
            for nm in names:
                if nm not in index.get(icao, {}).get(t, {}):
                    thieu.append(f"{t}/{nm}")
        ok(not thieu, f"{icao}: ten cu bi mat khoi index: {thieu[:5]}")
        print(f"  [4] index: {len(ids_v4)} id V4 khop 2 chieu; ten cu du nguyen")

    print("\n" + "=" * 74)
    print(f"KET QUA: {dat} phep kiem DAT, {len(loi)} LOI")
    for e in loi[:40]:
        print("  [LOI]", e)
    if len(loi) > 40:
        print(f"  ... va {len(loi) - 40} loi nua")
    print("=" * 74)
    return 1 if loi else 0


if __name__ == "__main__":
    sys.exit(main())
