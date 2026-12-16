"""Tach phan lien quan vong cho khoi IAP CU cua VVTS (yeu cau 2026-12-15).

Ra soat bo VVTS cu (4.815 feature tu KML AIP):
- STAR cu: KHONG co racetrack nao lan trong (quet theo ten 'hold' va theo hinh
  hoc khep kin) -- vong cho cu von da nam rieng o muc HOLDING.
- IAP cu: 7 leg ten 'R182-HOLD' (doan tiep can hut dan vao fix cho ten HOLD)
  nam trong 7 IAP ILS/VOR. Script nay CHUYEN chung sang nhom HOLDING
  'Holding HOLD' co san -- khong xoa du lieu, chi doi phan loai.

Chay nhieu lan cho cung ket qua (lan 2 khong con gi de chuyen).
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import shutil
import sys

sys.stdout.reconfigure(encoding="utf-8")

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
KMZ_DIR = os.path.join(REPO, "WebATM", "static", "data", "vatm_kmz")
GJ = os.path.join(KMZ_DIR, "procedures_by_airport", "vatm_procedures_VVTS.geojson")
IX = os.path.join(KMZ_DIR, "procedures_index.json")
BK = os.path.join(KMZ_DIR, "_backup_procedures_kml_rebuild")

DICH = "Holding HOLD"          # nhom HOLDING co san cua VVTS cu


def main():
    with open(GJ, encoding="utf-8") as f:
        gj = json.load(f)
    with open(IX, encoding="utf-8") as f:
        ix = json.load(f)

    muc_tieu = [x for x in gj["features"]
                if x["properties"].get("procedure_type") == "IAP"
                and x["properties"].get("name") == "R182-HOLD"
                and not str(x["properties"].get("id", "")).startswith("VVTS_V4_")]
    if not muc_tieu:
        print("Khong con leg R182-HOLD nao trong IAP cu -- da tach truoc do.")
        return

    assert DICH in ix["VVTS"]["HOLDING"], f"thieu nhom '{DICH}' trong index"

    stamp = _dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    os.makedirs(BK, exist_ok=True)
    shutil.copy2(GJ, os.path.join(BK, f"vatm_procedures_VVTS.geojson.bak_tach_hold_{stamp}"))
    shutil.copy2(IX, os.path.join(BK, f"procedures_index.json.bak_tach_hold_{stamp}"))

    for x in muc_tieu:
        p = x["properties"]
        iap_goc = p.get("procedure_name")
        fid = p["id"]
        # go id khoi nhom IAP goc trong index
        ids = ix["VVTS"]["IAP"].get(iap_goc, [])
        if fid in ids:
            ids.remove(fid)
            if not ids:
                del ix["VVTS"]["IAP"][iap_goc]
        # doi phan loai + ghep vao nhom HOLDING dich
        p["procedure_type"] = "HOLDING"
        p["procedure_name"] = DICH
        p["iap_goc"] = iap_goc
        p["ghi_chu"] = ("Doan tiep can hut R182->HOLD, tach khoi IAP cu theo yeu cau "
                        "2026-12-15; hinh racetrack cua fix HOLD van o cung nhom nay.")
        if fid not in ix["VVTS"]["HOLDING"][DICH]:
            ix["VVTS"]["HOLDING"][DICH].append(fid)
        print(f"  {fid}: IAP '{iap_goc}' -> HOLDING '{DICH}'")

    with open(GJ, "w", encoding="utf-8") as f:
        json.dump(gj, f, ensure_ascii=False)
    with open(IX, "w", encoding="utf-8") as f:
        json.dump(ix, f, ensure_ascii=False, indent=1)
    print(f"Da chuyen {len(muc_tieu)} leg (backup *.bak_tach_hold_{stamp})")


if __name__ == "__main__":
    main()
