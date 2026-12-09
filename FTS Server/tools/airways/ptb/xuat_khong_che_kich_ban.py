"""Phase 5 - xuat diem + `khong_che` cua PTB chuan cho bo sinh kich ban (`*_rules.json`).

Dau ra la mot JSON de bo sinh kich ban (FTS Server/scenario/_gen_*.py) doc vao muc
`phuong_thuc` cua rules: moi PTB co danh sach `diem` theo thu tu bay, moi diem co lat/lon,
`khong_che` ({alt_ft (muc tieu engine), loai: bang|toi_thieu|toi_da|khoang, alt_ft_duoi/alt_ft_tren
(bien AIP), du_tru_ft, spd_kt, spd_loai, spd_nguon, spd_kt_aip}) theo chinh sach `ptb_targets`
(bien co du tru, Phase 7), va `can_xac_nhan` + `ly_do` khi toa do khong lay tu AIP hoac rang buoc
co ghi chu. Khong bia gia tri: diem khong co rang buoc -> khong co `khong_che`; diem khong co toa
do -> lat/lon null + can_xac_nhan. Toc do "giu" chi bat dau tu gioi han AIP dau tien cua PTB: bo
sinh kich ban co toc do vao thi tu dat tren cac diem truoc do (xem `ap_dung_chinh_sach`).

Dung:
  python xuat_khong_che_kich_ban.py VVDN [--date 2026-12-09] [--kind STAR] [--name "BUNTA 2K" ...]
                                    [--out rules_ptb_VVDN.json] [--nguong RW35L=16.010556,108.184444 ...]
Mac dinh in ra stdout. `--nguong` cho toa do nguong duong CHC (fix RWxx) khi kich ban da co.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path.insert(0, str(REPO))
from WebATM.server.ptb_resolver import DATA_DIR, tap_hieu_luc  # noqa: E402
from WebATM.server.ptb_targets import (  # noqa: E402
    CHINH_SACH,
    CHINH_SACH_MO_TA,
    THAM_SO,
    diem_cua_ptb,
    doc_diem_hien_thi,
    khong_che_kich_ban,
)

GEOJSON_DIR = REPO / "WebATM" / "static" / "data" / "vatm_kmz" / "procedures_by_airport"


def xuat(icao: str, ngay: str, kinds: list[str] | None = None, names: list[str] | None = None,
         nguong: dict[str, tuple[float, float]] | None = None, data_dir: Path = DATA_DIR,
         geojson_dir: Path = GEOJSON_DIR) -> dict:
    icao = icao.upper()
    t = tap_hieu_luc(icao, ngay, data_dir)
    diem_phu = doc_diem_hien_thi(geojson_dir / f"vatm_procedures_{icao}.geojson")
    ten_chon = {n.upper() for n in names} if names else None
    out: dict = {
        "_nguon": {"du_lieu": "FTS Server/data/ptb (schema chuan, resolver base+SUP)", "lop": t.lop, "ngay_hieu_luc": ngay,
                   "chinh_sach_bien": CHINH_SACH, "tham_so": dict(THAM_SO), "mo_ta": CHINH_SACH_MO_TA},
        "icao": icao, "phuong_thuc": {}, "tong": {"ptb": 0, "diem": 0, "co_khong_che": 0, "can_xac_nhan": 0, "khong_toa_do": 0},
    }
    for p in t.procedures:
        if kinds and p["kind"] not in kinds:
            continue
        if ten_chon and p["name"].upper() not in ten_chon:
            continue
        kq = diem_cua_ptb(p, t.waypoints, diem_phu, nguong)
        ds = []
        for d in kq["diem"]:
            r = {"ten": d["ten"], "lat": d["lat"], "lon": d["lon"], "path_terminator": d["path_terminator"],
                 "doan": d["doan"], "vai_tro_doan": d["vai_tro_doan"], "toa_do_nguon": d["toa_do_nguon"]}
            if d["fix_role"]:
                r["fix_role"] = d["fix_role"]
            if d["flyover"]:
                r["flyover"] = True
            kc = khong_che_kich_ban(d)
            if kc:
                r["khong_che"] = kc
                out["tong"]["co_khong_che"] += 1
            if d["can_xac_nhan"]:
                r["can_xac_nhan"], r["ly_do"] = True, d["ly_do"]
                out["tong"]["can_xac_nhan"] += 1
            if d["lat"] is None:
                out["tong"]["khong_toa_do"] += 1
            ds.append(r)
        out["phuong_thuc"][p["id"]] = {
            "kind": p["kind"], "name": p["name"], "runways": p.get("runways", []), "nav_spec": p.get("nav_spec"),
            "lineage": p.get("lineage"), "source": p.get("source"), "can_xac_nhan_ptb": bool(p.get("can_xac_nhan")),
            "diem": ds, "chang_bo_qua": kq["bo_qua"],
        }
        out["tong"]["ptb"] += 1
        out["tong"]["diem"] += len(ds)
    return out


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("icao")
    ap.add_argument("--date", default="2026-10-29")
    ap.add_argument("--kind", action="append", choices=["SID", "STAR", "IAP"])
    ap.add_argument("--name", action="append")
    ap.add_argument("--nguong", action="append", default=[], metavar="RWxx=lat,lon")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    nguong = {}
    for s in a.nguong:
        k, v = s.split("=", 1)
        lat, lon = v.split(",")
        nguong[k.upper()] = (float(lat), float(lon))
    kq = xuat(a.icao, a.date, a.kind, a.name, nguong)
    txt = json.dumps(kq, ensure_ascii=False, indent=1)
    if a.out:
        Path(a.out).write_text(txt, encoding="utf-8")
        print(f"{a.icao.upper()}: {kq['tong']} -> {a.out}")
    else:
        print(txt)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
