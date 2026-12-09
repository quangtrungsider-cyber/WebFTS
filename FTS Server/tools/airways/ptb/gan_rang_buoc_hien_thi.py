"""Phase 5 - gan do cao / toc do tu PTB chuan (data/ptb, qua resolver) vao hinh hoc hien thi
WebATM/static/data/vatm_kmz/procedures_by_airport/vatm_procedures_<ICAO>.geojson.

Thay the add_perf_from_aip.py (doc procedures.json dang tuple cu). Khong doi ten PTB, khong doi
hinh hoc, khong doi procedures_index.json: chi them/cap nhat thuoc tinh tren feature chang.

Ghep PTB: ten AIP == ten hien thi (chu hoa, gop khoang trang) hoac qua alias_ten_ptb.json
(Phase 3, R2-R10). PTB khong khop -> khong gan (quyet dinh nguoi dung 2026-12-09: khong dung lai
hinh hoc trong Phase 5). Ghep chang: ten feature 'A-B' -> fix cuoi B (chang thang TF/RF/AF/DF),
'CF BM411' -> path + fix, 'VI'/'CA' -> path khong fix. Cung fix nhieu rang buoc khac nhau trong
mot PTB -> KHONG gan (ghi bao cao), khong doan.

Thuoc tinh ghi (chi khi AIP cong bo; thieu = AIP khong ghi):
  end_fix, alt_m, alt_ft, alt_type, alt_lower_ft, alt_upper_ft (BETWEEN), alt_raw,
  speed_kmh, speed_kt, speed_type, speed_raw,
  start_fix, start_alt_*, start_speed_* (rang buoc tai diem IF dau PTB, gan vao dau chang ke tiep),
  target_alt_ft, target_alt_bound, target_alt_reserve_ft, target_spd_kt, target_spd_src
  (muc tieu engine theo chinh sach ptb_targets, tinh tren ca chuoi chang cua PTB),
  perf_src ("<layer_id> <trang AIP>, <ngay chart>"), perf_policy, perf_can_xac_nhan
Moi lan chay xoa het cac thuoc tinh tren roi gan lai -> chay nhieu lan cho cung ket qua.

Dung:
  python gan_rang_buoc_hien_thi.py [--date 2026-12-09] [--apply] [--report out.json] [ICAO ...]
Mac dinh chay thu (khong ghi). Hoan tac: git checkout -- <geojson>.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path.insert(0, str(REPO))
from WebATM.server.ptb_resolver import DATA_DIR, san_bay_co_du_lieu, tap_hieu_luc  # noqa: E402
from WebATM.server.ptb_targets import CHINH_SACH, huong_bay, muc_tieu_chuoi_legs  # noqa: E402

sys.path.insert(0, str(HERE))
from doi_soat_ptb import khop_ten  # noqa: E402  (quy tac R2-R10, cung thu muc)

GEOJSON_DIR = REPO / "WebATM" / "static" / "data" / "vatm_kmz" / "procedures_by_airport"
ALIAS_FILE = DATA_DIR / "alias_ten_ptb.json"
STRAIGHT = {"TF", "RF", "AF", "DF"}
PERF_KEYS = (
    "end_fix", "alt_m", "alt_ft", "alt_type", "alt_lower_ft", "alt_upper_ft", "alt_raw",
    "speed_kmh", "speed_kt", "speed_type", "speed_raw",
    "start_fix", "start_alt_m", "start_alt_ft", "start_alt_type", "start_alt_lower_ft", "start_alt_upper_ft",
    "start_speed_kmh", "start_speed_kt", "start_speed_type",
    "target_alt_ft", "target_alt_bound", "target_alt_reserve_ft", "target_spd_kt", "target_spd_src",
    "perf_src", "perf_policy", "perf_can_xac_nhan",
)


def chuan(ten: str) -> str:
    return re.sub(r"\s+", " ", ten.replace("\u200b", "")).strip().upper()


def feature_key(name: str) -> tuple[str | None, str | None]:
    """-> (path, fix). path None = chang 'A-B'; path '?' = khong hieu."""
    n = re.sub(r"-#\d+$", "", name.replace("\u200b", "").strip())
    m = re.fullmatch(r"([A-Z]{2})\s+(\S+)", n)
    if m:
        return m[1], m[2]
    m = re.fullmatch(r"(\S+)-(\S+)", n)
    if m:
        return None, m[2]
    if re.fullmatch(r"[A-Z]{2}", n):
        return n, None
    return "?", None


IAP_DAO_RE = re.compile(r"^(ILS|LOC|VOR|NDB|RNP|RNAV)\s+(\d{2}[LRC]?)([A-Z])$")


def bien_the_iap(ten: str) -> str | None:
    """'RNP 26Z' (hien thi) -> 'RNP Z 26' (AIP): chu dinh danh in sau so duong CHC."""
    m = IAP_DAO_RE.match(chuan(ten))
    return f"{m[1]} {m[3]} {m[2]}" if m else None


RW_HIEN_THI = re.compile(r"^(THR|MAPT|RWY?\d{2}[LRC]?|THR\d{2}[LRC]?)$")


def fix_tuong_duong(fix: str | None, legs: list) -> str | None:
    """Ten diem hien thi -> ten fix AIP. 'THR' / 'RWY11' / 'RW11' -> fix RWxx duy nhat cua PTB (neu co dung mot)."""
    if fix is None:
        return None
    f = fix.replace("\u200b", "").upper()
    if RW_HIEN_THI.match(f):
        rw = sorted({lg["fix"] for lg, _, _ in legs if lg.get("fix", "") and str(lg["fix"]).startswith("RW")})
        if len(rw) == 1:
            return rw[0]
        m = re.search(r"(\d{2}[LRC]?)$", f)
        if m and f"RW{m[1]}" in rw:
            return f"RW{m[1]}"
    return f


def _alt_m(alt: dict, bien: str) -> int | None:
    """Gia tri met goc cua bien (don vi AIP in); None neu AIP in FL/ft."""
    src = (alt.get("src") or {}).get(bien) or {}
    if src.get("unit") == "m":
        return src.get("value")
    return None   # AIP in FL/ft: khong tu quy doi ra met (popup hien ft)


def thuoc_tinh_alt(alt: dict | None, prefix: str = "") -> dict:
    if not alt or alt.get("type") not in ("AT", "AT_OR_ABOVE", "AT_OR_BELOW", "BETWEEN"):
        return {}
    t = alt["type"]
    out: dict = {f"{prefix}alt_type": t, f"{prefix}alt_raw": alt.get("raw")}
    if t == "BETWEEN":
        out[f"{prefix}alt_lower_ft"], out[f"{prefix}alt_upper_ft"] = alt["lower_ft"], alt["upper_ft"]
        out[f"{prefix}alt_ft"], out[f"{prefix}alt_m"] = alt["lower_ft"], _alt_m(alt, "lower")
    else:
        bien = "upper" if t == "AT_OR_BELOW" else "lower"
        out[f"{prefix}alt_ft"], out[f"{prefix}alt_m"] = alt[f"{bien}_ft"], _alt_m(alt, bien)
    return {k: v for k, v in out.items() if v is not None}


def thuoc_tinh_speed(spd: dict | None, prefix: str = "") -> dict:
    if not spd or spd.get("kt") is None:
        return {}
    out = {f"{prefix}speed_kt": spd["kt"], f"{prefix}speed_type": spd.get("type"), f"{prefix}speed_raw": spd.get("raw")}
    src = spd.get("src") or {}
    if src.get("unit") == "km/h":
        out[f"{prefix}speed_kmh"] = src.get("value")
    return {k: v for k, v in out.items() if v is not None}


def ten_hien_thi_cua(pid: str, icao: str, alias: dict) -> list[str]:
    """Ten PTB trong procedures_index tuong ung voi mot id canonical: ten goc + alias (neu co)."""
    ten = pid.split("/", 2)[2]
    out = [ten]
    a = (alias.get("alias") or {}).get(icao, {}).get(pid)
    if isinstance(a, str):
        out.append(a)
    elif isinstance(a, list):
        out.extend(a)
    return out


def gan_mot_san_bay(icao: str, ngay: str, alias: dict, geojson_dir: Path = GEOJSON_DIR,
                    data_dir: Path = DATA_DIR) -> tuple[dict | None, dict]:
    """-> (geojson da gan hoac None neu khong co file, bao cao)."""
    path = geojson_dir / f"vatm_procedures_{icao}.geojson"
    bc: dict = {"icao": icao, "file": (str(path.relative_to(REPO)) if path.is_relative_to(REPO) else str(path)) if path.exists() else None, "ptb_aip": 0,
                "ptb_khop": 0, "ptb_khong_khop": [], "feature_ptb": 0, "chang_gan": 0, "chang_dau_gan": 0,
                "chang_khong_rang_buoc": 0, "mo_ho": [], "rang_buoc_khong_gan": [], "lop": []}
    if not path.exists():
        bc["ghi_chu"] = "khong co geojson hien thi"
        return None, bc
    t = tap_hieu_luc(icao, ngay, data_dir)
    bc["lop"] = t.lop
    bc["ptb_aip"] = len(t.procedures)
    g = json.loads(path.read_text(encoding="utf-8"))
    # ten hien thi -> PTB canonical
    theo_ten: dict[tuple[str, str], dict] = {}
    for p in t.procedures:
        for ten in ten_hien_thi_cua(p["id"], icao, alias):
            theo_ten[(p["kind"], chuan(ten))] = p
    co_trong_hien_thi = {(f["properties"].get("procedure_type"), chuan(str(f["properties"].get("procedure_name", ""))))
                         for f in g["features"]}
    for kind in ("SID", "STAR", "IAP"):
        ten_aip = {chuan(p["name"]): p for p in t.procedures if p["kind"] == kind}
        for k, ten_ht in co_trong_hien_thi:
            if k != kind or (kind, ten_ht) in theo_ten:
                continue
            ung_vien = [bien_the_iap(ten_ht)] if kind == "IAP" and bien_the_iap(ten_ht) else []
            khop = next((u for u in ung_vien if u in ten_aip), None)
            if khop is None:
                _, khop, _ = khop_ten(ten_ht, set(ten_aip))
                khop = chuan(khop) if khop else None
            if khop and khop in ten_aip:
                theo_ten[(kind, ten_ht)] = ten_aip[khop]
    khop_ids = {p["id"] for k, p in theo_ten.items() if k in co_trong_hien_thi}
    bc["ptb_khop"] = len(khop_ids)
    bc["ptb_khong_khop"] = sorted(p["id"] for p in t.procedures if p["id"] not in khop_ids)

    used: set[tuple[str, int]] = set()
    legs_cua: dict[str, list[tuple[dict, str, str | None]]] = {}
    for p in t.procedures:
        ds = []
        for seg in p["segments"]:
            for leg in seg["legs"]:
                ds.append((leg, huong_bay(p["kind"], seg.get("role")), seg.get("name")))
        legs_cua[p["id"]] = ds
    # muc tieu engine tinh tren CA chuoi chang cua PTB (giam toc som, giu toc do, du tru 500 ft truoc doan xuong)
    muc_tieu_cua = {pid: muc_tieu_chuoi_legs([(lg, h) for lg, h, _ in ds]) for pid, ds in legs_cua.items()}

    for f in g["features"]:
        pr = f["properties"]
        for k in PERF_KEYS:
            pr.pop(k, None)
        if (f.get("geometry") or {}).get("type") != "LineString":
            continue
        p = theo_ten.get((pr.get("procedure_type"), chuan(str(pr.get("procedure_name", "")))))
        if p is None:
            continue
        bc["feature_ptb"] += 1
        legs = legs_cua[p["id"]]
        src = p.get("source") or {}
        nguon = f"{(p.get('lineage') or {}).get('layer_id', '?')} {' '.join(src.get('pages') or [])}" + \
                (f", {src['chart_date']}" if src.get("chart_date") else "")
        path_c, fix = feature_key(str(pr.get("name", "")))
        fix = fix_tuong_duong(fix, legs)
        ten = re.sub(r"-#\d+$", "", str(pr.get("name", "")).replace("\u200b", "").strip())
        m = re.fullmatch(r"(\S+)-(\S+)", ten)
        if m:   # rang buoc tai diem IF dau PTB -> dau chang ke tiep
            dau = fix_tuong_duong(m[1], legs)
            ifs = [(i, lg) for i, (lg, _, _) in enumerate(legs) if lg["path_terminator"] == "IF" and lg["fix"] == dau]
            vals = {(json.dumps(lg["alt"], sort_keys=True), json.dumps(lg["speed"], sort_keys=True)) for _, lg in ifs}
            if ifs and len(vals) == 1 and (ifs[0][1]["alt"] or ifs[0][1]["speed"]):
                lg = ifs[0][1]
                pr.update({"start_fix": lg["fix"], **thuoc_tinh_alt(lg["alt"], "start_"), **thuoc_tinh_speed(lg["speed"], "start_")})
                for i, _ in ifs:
                    used.add((p["id"], i))
                bc["chang_dau_gan"] += 1
        if path_c == "?":
            continue
        cand = []
        for i, (lg, huong, _) in enumerate(legs):
            if fix is not None and lg["fix"] != fix:
                continue
            if fix is None and lg["fix"] is not None:
                continue
            if path_c is None:
                if lg["path_terminator"] not in STRAIGHT:
                    continue
            elif lg["path_terminator"] != path_c:
                continue
            cand.append((i, lg, huong))
        if not cand:
            continue
        vals = {(json.dumps(lg["alt"], sort_keys=True), json.dumps(lg["speed"], sort_keys=True)) for _, lg, _ in cand}
        if len(vals) > 1:
            bc["mo_ho"].append(f"{p['id']}: '{ten}' -> {len(vals)} rang buoc khac nhau")
            continue
        i0, l0, huong = cand[0]
        for i, _, _ in cand:
            used.add((p["id"], i))
        if not l0["alt"] and not l0["speed"] and fix is not None and path_c is None:
            # chang toi fix khong ghi rang buoc nhung doan ke tiep mo dau bang IF tai cung fix co ghi:
            # cung mot diem, cung "tai diem cuoi" -> dung rang buoc cua IF (chi khi duy nhat)
            ifs = [(i, lg, h) for i, (lg, h, _) in enumerate(legs) if lg["path_terminator"] == "IF" and lg["fix"] == fix and (lg["alt"] or lg["speed"])]
            vals_if = {(json.dumps(lg["alt"], sort_keys=True), json.dumps(lg["speed"], sort_keys=True)) for _, lg, _ in ifs}
            if len(vals_if) == 1:
                i0, l0, huong = ifs[0]
                for i, _, _ in ifs:
                    used.add((p["id"], i))
        if not l0["alt"] and not l0["speed"]:
            bc["chang_khong_rang_buoc"] += 1
            continue
        add: dict = {"end_fix": l0["fix"] or fix, **thuoc_tinh_alt(l0["alt"]), **thuoc_tinh_speed(l0["speed"])}
        mt = muc_tieu_cua[p["id"]][i0]
        if mt["alt_ft"] is not None:
            add["target_alt_ft"], add["target_alt_bound"], add["target_alt_reserve_ft"] = mt["alt_ft"], mt["alt_bien"], mt["du_tru_ft"]
        if mt["spd_kt"] is not None:
            add["target_spd_kt"], add["target_spd_src"] = mt["spd_kt"], mt["spd_nguon"]
        if mt["alt_ft"] is not None or mt["spd_kt"] is not None:
            add["perf_policy"] = CHINH_SACH
        add["perf_src"] = nguon
        if l0.get("can_xac_nhan"):
            add["perf_can_xac_nhan"] = True
        pr.update(add)
        bc["chang_gan"] += 1

    # holding: feature 'Holding <fix>' (procedure_type HOLDING hoac ten 'Holding X') <- bang holding AIP cung fix
    hold_theo_fix: dict[str, list[dict]] = {}
    for h in t.holdings:
        hold_theo_fix.setdefault(chuan(h["fix"]), []).append(h)
    bc["holding_gan"] = 0
    for f in g["features"]:
        pr = f["properties"]
        m = re.match(r"^HOLDING\s+(\S+)", chuan(str(pr.get("name", ""))))
        if not m or m[1] not in hold_theo_fix:
            continue
        hs = hold_theo_fix[m[1]]
        vals = {(json.dumps(h.get("alt"), sort_keys=True), json.dumps(h.get("speed"), sort_keys=True)) for h in hs}
        if len(vals) != 1:
            msg = f"HOLDING {m[1]}: {len(vals)} bo rang buoc khac nhau trong AIP (khong gan)"
            if msg not in bc["mo_ho"]:
                bc["mo_ho"].append(msg)
            continue
        h = hs[0]
        add = {"end_fix": h["fix"], **thuoc_tinh_alt(h.get("alt"))}
        spd = [x for x in (h.get("speed") or []) if isinstance(x, dict)]
        if len(spd) == 1 and not spd[0].get("when"):
            add.update(thuoc_tinh_speed(spd[0]))
        elif spd:
            add["speed_raw"] = " | ".join(str(x.get("raw") or "") for x in spd)
        add["perf_src"] = f"{(h.get('lineage') or {}).get('layer_id', '?')} holding {h['id']}"
        if add.get("alt_ft") is not None or add.get("speed_kt") is not None or add.get("speed_raw"):
            pr.update(add)
            bc["holding_gan"] += 1

    for pid in sorted(khop_ids):          # thu tu on dinh giua cac lan chay (set)
        for i, (lg, _, _doan) in enumerate(legs_cua[pid]):
            if (pid, i) not in used and (lg["alt"] or lg["speed"]):
                bc["rang_buoc_khong_gan"].append(
                    f"{pid}: {lg['path_terminator']} {lg['fix'] or '-'} alt={(lg['alt'] or {}).get('raw')} spd={(lg['speed'] or {}).get('raw')}")
    return g, bc


def ghi_geojson(path: Path, g: dict) -> None:
    """Ghi qua file tam roi doi ten (tranh Errno 22 / file hong khi bi doc dong thoi tren Windows)."""
    import os

    raw = path.read_bytes()
    out = json.dumps(g, ensure_ascii=False, indent=2)
    if b"\r\n" in raw[:4000]:
        out = out.replace("\n", "\r\n")
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(out.encode("utf-8"))
    os.replace(tmp, path)


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("icao", nargs="*")
    ap.add_argument("--date", default=None, help="ngay hieu luc (YYYY-MM-DD); mac dinh effective_from cua base moi nhat")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--report", default=str(HERE / "gan_rang_buoc_bao_cao.json"))
    a = ap.parse_args(argv)
    alias = json.loads(ALIAS_FILE.read_text(encoding="utf-8")) if ALIAS_FILE.exists() else {}
    icaos = [i.upper() for i in a.icao] or san_bay_co_du_lieu()
    ngay = a.date
    if ngay is None:
        from WebATM.server.ptb_resolver import liet_ke_lop
        bases = [lop for lop in liet_ke_lop() if lop.kind == "base"]
        ngay = max(lop.effective_from for lop in bases).isoformat() if bases else "2026-10-29"
    tong = {"ptb_aip": 0, "ptb_khop": 0, "feature_ptb": 0, "chang_gan": 0, "chang_dau_gan": 0, "holding_gan": 0, "mo_ho": 0, "rang_buoc_khong_gan": 0}
    bcs = []
    for icao in icaos:
        g, bc = gan_mot_san_bay(icao, ngay, alias)
        bcs.append(bc)
        for k in tong:
            v = bc.get(k, 0)
            tong[k] += len(v) if isinstance(v, list) else v
        print(f"{icao}: PTB AIP {bc['ptb_aip']}, khop hien thi {bc['ptb_khop']}, feature {bc['feature_ptb']}, "
              f"chang gan {bc['chang_gan']} (+{bc['chang_dau_gan']} dau chang), holding {bc.get('holding_gan', 0)}, mo ho {len(bc['mo_ho'])}, "
              f"rang buoc khong gan {len(bc['rang_buoc_khong_gan'])}")
        if g is not None and a.apply:
            ghi_geojson(GEOJSON_DIR / f"vatm_procedures_{icao}.geojson", g)
    Path(a.report).write_text(json.dumps({"date": ngay, "chinh_sach": CHINH_SACH, "tong": tong, "san_bay": bcs},
                                         ensure_ascii=False, indent=1), encoding="utf-8")
    print("TONG", json.dumps(tong), "->", a.report, "(DA GHI geojson)" if a.apply else "(chay thu, chua ghi)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
