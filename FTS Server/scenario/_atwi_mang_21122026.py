"""Phase 4 — chay danh gia ATWI cho MOI kich ban MANG-<ICAO>-21122026.

Nguon: "Tep kich ban" (khong can ban ghi mo phong). Dung dung ham ma route
`/api/atwi/evaluate-scenario` goi, nen so lieu o day va tren giao dien khop nhau.

Cua so 60 phut, moc goc t = 0 ung voi 00:00 UTC ngay 21/12/2026, nen cua so thu i
la dung khung gio dong ho thu i o MOI san bay — dieu kien de so sanh.

Ket qua: mang_21122026/ATWI-TONGHOP.json (+ ATWI-<ICAO>.json cho tung san).

Chay: .venv/Scripts/python.exe -X utf8 "FTS Server/scenario/_atwi_mang_21122026.py"
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8")

from WebATM.server.atwi_api import read_models, read_positions, read_task_index  # noqa: E402
from WebATM.server.atwi_scenario import danh_gia_tep                             # noqa: E402

RA_DIR = HERE / "mang_21122026"
MO_HINH_ID = "atwi-model-vietnam-default-draft"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cua-so-s", type=float, default=3600.0)
    ap.add_argument("--mo-hinh", default=MO_HINH_ID)
    ns = ap.parse_args()

    models = read_models()
    model = next((m for m in models if m["id"] == ns.mo_hinh), None)
    if not model:
        raise SystemExit(f"Khong tim thay mo hinh {ns.mo_hinh}; co: "
                         f"{[m['id'] for m in models]}")
    task_defs = model.get("taskDefinitions") or read_task_index()
    all_pos = read_positions()

    tong = []
    for scn in sorted(RA_DIR.glob("MANG-*-21122026.scn")):
        icao = scn.stem.split("-")[1]
        plan = json.loads((RA_DIR / f"{scn.stem}.plan.json").read_text(encoding="utf-8"))
        pos = [p for p in all_pos if p.get("icao") == icao]
        r = danh_gia_tep(scn, model, task_defs, pos, icao,
                         window_duration_sec=ns.cua_so_s, moc_goc_s=0.0)
        (RA_DIR / f"ATWI-{icao}.json").write_text(
            json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")

        co_tai = [w for w in r["timeseries"] if w["activeAircraftCount"] > 0]
        dinh_ac = max(r["timeseries"], key=lambda w: w["activeAircraftCount"])
        # "Toan ky" phai la MOT NGAY LICH o moi san thi moi so sanh duoc. Kich
        # ban dai 33 gio (chuyen ha canh sang ngay 22) nen tinh tren toan bo cua
        # so se pha loang: VVTS co 8 gio gan nhu trong o ngay 22. Tach rieng.
        ngay1 = [w for w in r["timeseries"] if w.get("dayOffset", 0) == 0]
        ngay2 = [w for w in r["timeseries"] if w.get("dayOffset", 0) > 0]
        suc_1h = ngay1[0]["availableCapacitySec"] if ngay1 else 3600.0
        atwi_ngay1 = (sum(w["totalLocalizedLoadSec"] for w in ngay1)
                      / (len(ngay1) * suc_1h) * 100) if ngay1 else 0.0
        dinh_ngay1 = max(ngay1, key=lambda w: w["atwiPercentChuaKep"]) if ngay1 else None
        # Vi tri KSVKL co tai cao nhat (tri so tra loi "nguoi NAY co qua tai
        # khong", khac voi ATWI gop giả định 01 KSVKL lam tat ca).
        # Tinh lai tai tung vi tri CHI TREN NGAY 21/12 cho khop voi bang chinh:
        # tri so trong `r["positions"]` tinh tren ca 33 gio kich ban.
        vt = []
        for p in r["positions"]:
            if not p["hasMappedTasks"]:
                continue
            ds = [pr for w in ngay1 for pr in w["positionResults"]
                  if pr["positionId"] == p["positionId"]]
            if not ds:
                continue
            tai = sum(x["totalSeconds"] for x in ds)
            suc = sum(x["availableCapacitySec"] for x in ds)
            pct = tai / suc * 100 if suc else 0.0
            i_dinh = max(range(len(ds)), key=lambda i: ds[i]["atwiPercentChuaKep"])
            vt.append({**p, "pct_ngay1": pct,
                       "dinh_ngay1": ds[i_dinh]["atwiPercentChuaKep"],
                       "gio_dinh_ngay1": ngay1[i_dinh]["timestampLabel"],
                       "muc_ngay1": ("critical" if pct >= 85 else "high" if pct >= 75
                                     else "watch" if pct >= 60 else "normal")})
        vt_dinh = max(vt, key=lambda p: p["dinh_ngay1"]) if vt else None
        vt_ky = max(vt, key=lambda p: p["pct_ngay1"]) if vt else None
        tong.append({
            "icao": icao,
            "so_chuyen": plan["tong"]["chuyen"],
            "arr": plan["tong"]["arr"], "dep": plan["tong"]["dep"],
            "duong_chc": f"{plan['duong_chc']['arr']}/{plan['duong_chc']['dep']}",
            "so_vi_tri_ksvkl": len(pos),
            "so_vi_tri_chua_anh_xa": sum(1 for p in r["positions"]
                                         if not p["hasMappedTasks"]),
            "so_ksvkl": sum(p["atcoCount"] for p in pos),
            "gio_co_tau": len(co_tai),
            "tau_dong_thoi_dinh": dinh_ac["activeAircraftCount"],
            "gio_dinh_tau": dinh_ac["timestampLabel"],
            "atwi_gop_toan_ky": round(atwi_ngay1, 2),
            "atwi_gop_muc": ("critical" if atwi_ngay1 >= 85 else
                             "high" if atwi_ngay1 >= 75 else
                             "watch" if atwi_ngay1 >= 60 else "normal"),
            "atwi_gop_dinh": dinh_ngay1["atwiPercentChuaKep"] if dinh_ngay1 else 0.0,
            "atwi_gop_gio_dinh": dinh_ngay1["timestampLabel"] if dinh_ngay1 else None,
            "so_cua_so_ngay_21": len(ngay1), "so_cua_so_ngay_22": len(ngay2),
            "atwi_gop_ca_kich_ban": r["overallAtwiPercentChuaKep"],
            "vi_tri_tai_cao_nhat_toan_ky": (
                {"ten": vt_ky["positionName"], "pct": round(vt_ky["pct_ngay1"], 2),
                 "muc": vt_ky["muc_ngay1"], "ksvkl": vt_ky["atcoCount"]}
                if vt_ky else None),
            "vi_tri_dinh": (
                {"ten": vt_dinh["positionName"], "pct": vt_dinh["dinh_ngay1"],
                 "gio": vt_dinh["gio_dinh_ngay1"], "ksvkl": vt_dinh["atcoCount"]}
                if vt_dinh else None),
            "tai_tung_vi_tri": [
                {"ten": p["positionName"], "ksvkl": p["atcoCount"],
                 "pct": round(p["pct_ngay1"], 2), "muc": p["muc_ngay1"],
                 "dinh": p["dinh_ngay1"], "gio_dinh": p["gio_dinh_ngay1"]}
                for p in sorted(vt, key=lambda x: -x["pct_ngay1"])],
            "nap_lo_trinh_waypoint": r["waypointNapLoTrinh"],
            "xung_dot_cap": sum(w["conflictCount"] for w in r["timeseries"]),
            "heavy": r["heavyWakeCount"], "medium": r["mediumWakeCount"],
            "waypoint": r["waypointCount"],
            "muc_boi_canh_nguon": r["mucBoiCanhNguon"],
            "theo_gio": [{"gio": w["timestampLabel"], "ngay": w.get("dayOffset", 0),
                          "tau": w["activeAircraftCount"],
                          "atwi": w["atwiPercentChuaKep"], "muc": w["band"],
                          "xung_dot": w["conflictCount"],
                          "vao": w["spawns"], "ra": w["exits"]}
                         for w in r["timeseries"]],
            "ty_trong_tac_vu": [{"ma": t["taskCode"], "so_lan": t["count"],
                                 "ty_trong": t["workloadSharePercent"]}
                                for t in r["taskResults"][:6]],
        })
        print(f"{icao}: {plan['tong']['chuyen']:4d} chuyen | "
              f"dinh {dinh_ac['activeAircraftCount']:3d} tau @ {dinh_ac['timestampLabel']} | "
              f"ATWI ngay 21 {atwi_ngay1:6.2f}% "
              f"dinh {dinh_ngay1['atwiPercentChuaKep'] if dinh_ngay1 else 0:7.2f}% @ "
              f"{dinh_ngay1['timestampLabel'] if dinh_ngay1 else '-'} | "
              f"{len(pos)} vi tri"
              + (f" | nang nhat: {vt_dinh['positionName'][:32]} "
                 f"{vt_dinh['dinh_ngay1']:.0f}%" if vt_dinh else ""))

    tong.sort(key=lambda x: -x["so_chuyen"])
    (RA_DIR / "ATWI-TONGHOP.json").write_text(json.dumps({
        "ngay": "2026-12-21", "mo_hinh": model["id"],
        "mo_hinh_ten": model["name"], "mo_hinh_phien_ban": model["metadata"]["version"],
        "mo_hinh_trang_thai": model["metadata"]["status"],
        "duoc_duyet_cho_kpi": model["metadata"]["approvedForKpi"],
        "he_so": model.get("coefficients"), "nguong": model.get("thresholds"),
        "cua_so_s": ns.cua_so_s, "moc_goc": "t=0 ung voi 00:00 UTC 21/12/2026",
        "san_bay": tong,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n{len(tong)} san bay -> ATWI-TONGHOP.json")


if __name__ == "__main__":
    main()
