"""Buoc 0b — Do do PHU cua du lieu PTB chuan cho 22 san bay.

Cau hoi: moi san bay co DU du lieu de dung mot chuoi bay thuc te khong?
  - Chuoi DEN: STAR (co toa do + khong che) noi voi IAP ket thuc tai nguong CHC.
  - Chuoi DI : SID bat dau tai/gan nguong CHC, do cao tang dan.

In ra ty le diem CO TOA DO va CO KHONG CHE cho tung loai PTB, de bao cao ghi
dung muc GIOI HAN DU LIEU thay vi doan.

Chay: .venv/Scripts/python.exe "FTS Server/scenario/_khao_sat_ptb_22san.py"
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO))

from WebATM.server.ptb_resolver import tap_hieu_luc            # noqa: E402
from WebATM.server.ptb_targets import (                         # noqa: E402
    diem_cua_ptb, doc_diem_hien_thi, khong_che_kich_ban,
)

NGAY = "2026-12-21"
GEO = REPO / "WebATM" / "static" / "data" / "vatm_kmz" / "procedures_by_airport"
NGUONG_AIP = REPO / "FTS Server" / "data" / "runway_geometry" / "nguong_chc_tu_aip.json"
LO_DIEM = REPO / "FTS Server" / "data" / "ptb" / "lo_diem_tu_aip.json"
RWG = REPO / "FTS Server" / "data" / "runway_geometry"
RA = HERE / "KHAOSAT-PTB-22SAN.json"


def nguong_cua_san(icao: str) -> dict:
    """Nguong CHC tu HAI nguon doc lap, uu tien nguon da KIEM CHUNG hinh hoc.

    1. `runway_geometry/<ICAO>.json`  — geometryStatus=verified, tim duong CHC
       do tu runways.geojson cua bo so do mat dat.
    2. `nguong_chc_tu_aip.json`       — toa do AIP AD 2.12, tu kiem chung bang
       chieu dai + phuong vi cong bo.
    Tra ve {'RW35': (lat, lon), ...} + nguon.
    """
    ra, nguon = {}, {}
    f = RWG / f"{icao}.json"
    if f.exists():
        d = json.load(open(f, encoding="utf-8"))
        if d.get("geometryStatus") == "verified":
            for r in d.get("runways", []):
                ra[f"RW{r['designator']}"] = (r["thresholdLat"], r["thresholdLon"])
                nguon[f"RW{r['designator']}"] = "runway_geometry (verified)"
    aip = json.load(open(NGUONG_AIP, encoding="utf-8"))["san_bay"].get(icao, {})
    for so, v in aip.items():
        k = f"RW{so}"
        if k in ra:
            # Hai nguon cung co -> DO LECH. Day la phep doi chieu doc lap.
            dlat = (v["lat"] - ra[k][0]) * 60 * 1852
            dlon = (v["lon"] - ra[k][1]) * 60 * 1852 * 0.9
            nguon[k] += f" | AIP lech {(dlat ** 2 + dlon ** 2) ** 0.5:.0f} m"
        else:
            ra[k] = (v["lat"], v["lon"])
            nguon[k] = f"AIP AD 2.12 ({v['nguon']})"
    return {"nguong": ra, "nguon": nguon}


def main():
    icaos = sorted(f[:-5] for f in
                   os.listdir(REPO / "FTS Server/data/ptb/base/AIRAC-2026-10-29"))
    lo_diem = json.load(open(LO_DIEM, encoding="utf-8"))["san_bay"]
    bang = []
    print(f"{'ICAO':5s} {'nguong':>7s} | {'SID: diem/co toa do/co KC':>26s} | "
          f"{'STAR':>20s} | {'IAP':>20s}")
    print("-" * 95)
    for ic in icaos:
        t = tap_hieu_luc(ic, NGAY)
        # Hai nguon toa do phu, uu tien AIP AD 2 (lo diem cong bo) hon hinh hoc
        # hien thi: `lo_diem_tu_aip.json` da tu kiem chung bang cu ly/phuong vi
        # cong bo cua tung chang.
        diem_phu = doc_diem_hien_thi(GEO / f"vatm_procedures_{ic}.geojson")
        for ten, v in lo_diem.get(ic, {}).get("lo_diem", {}).items():
            diem_phu[ten] = (v["lat"], v["lon"])
        ng = nguong_cua_san(ic)
        dem = {k: {"ptb": 0, "diem": 0, "toa_do": 0, "kc": 0, "ptb_du": 0}
               for k in ("SID", "STAR", "IAP")}
        chi_tiet = {}
        for p in t.procedures:
            k = p["kind"]
            if k not in dem:
                continue
            kq = diem_cua_ptb(p, t.waypoints, diem_phu, ng["nguong"])
            ds = kq["diem"]
            n_td = sum(1 for d in ds if d["lat"] is not None)
            n_kc = sum(1 for d in ds if khong_che_kich_ban(d))
            dem[k]["ptb"] += 1
            dem[k]["diem"] += len(ds)
            dem[k]["toa_do"] += n_td
            dem[k]["kc"] += n_kc
            # "Du dung" = MOI diem co toa do va it nhat 2 diem co khong che.
            du = len(ds) >= 2 and n_td == len(ds) and n_kc >= 2
            if du:
                dem[k]["ptb_du"] += 1
            chi_tiet[p["id"]] = {
                "kind": k, "name": p["name"], "runways": p.get("runways"),
                "so_diem": len(ds), "co_toa_do": n_td, "co_khong_che": n_kc,
                "du_dung": du,
            }
        bang.append({"icao": ic, "nguong": ng["nguong"], "nguong_nguon": ng["nguon"],
                     "dem": dem, "ptb": chi_tiet})

        def o(k):
            d = dem[k]
            return (f"{d['ptb_du']}/{d['ptb']}ptb {d['toa_do']}/{d['diem']}td "
                    f"{d['kc']}kc")
        print(f"{ic:5s} {len(ng['nguong']):7d} | {o('SID'):>26s} | "
              f"{o('STAR'):>20s} | {o('IAP'):>20s}")

    json.dump({"ngay": NGAY, "san_bay": bang}, open(RA, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    du_ca_ba = [b["icao"] for b in bang
                if all(b["dem"][k]["ptb_du"] > 0 for k in ("SID", "STAR", "IAP"))
                and b["nguong"]]
    print(f"\nDu ca SID+STAR+IAP 'du dung' VA co nguong CHC: {len(du_ca_ba)}/22")
    print("  " + " ".join(du_ca_ba))
    thieu = [b["icao"] for b in bang if b["icao"] not in du_ca_ba]
    if thieu:
        print("Thieu:")
        for b in bang:
            if b["icao"] in thieu:
                ly = []
                if not b["nguong"]:
                    ly.append("khong co nguong CHC")
                for k in ("SID", "STAR", "IAP"):
                    if b["dem"][k]["ptb_du"] == 0:
                        ly.append(f"khong {k} nao du dung "
                                  f"({b['dem'][k]['toa_do']}/{b['dem'][k]['diem']} diem co toa do)")
                print(f"   {b['icao']}: {'; '.join(ly)}")
    print(f"\n-> {RA.name}")


if __name__ == "__main__":
    main()
