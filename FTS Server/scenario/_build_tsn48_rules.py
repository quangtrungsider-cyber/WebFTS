"""Sinh vvts_48f_rules.json tu danh sach 48 chuyen trong Bang_SID_STAR.docx.

Gan loai tau bay TAT DINH theo hang khai thac (khai bao ro, khong ngau nhien)
va chot cac tham so kich ban. Chay lai nhieu lan cho cung ket qua.
"""
from __future__ import annotations

import json
import os
import random
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))

SEED = 20261221          # co dinh -> moi may ra cung thu tu ARR

# Loai tau bay theo hang: noi dia/tam ngan than hep, quoc te than rong.
# Danh sach deu co trong BADA 3.16 cua du an (da kiem).
THEO_HANG = {
    "HVN": ["A321", "A321", "A21N", "A359"],   # Vietnam Airlines
    "VJC": ["A320", "A321", "A21N"],           # VietJet
    "BAV": ["A320", "A321"],                   # Bamboo
    "PIC": ["A320"],                           # Pacific
    "TGW": ["A320"],                           # Scoot/Tigerair
    "VFC": ["A320"],                           # VN Air Services
    "QTR": ["B77W"],                           # Qatar (than rong)
    "SIA": ["A359"],                           # Singapore
    "KAL": ["A333"],                           # Korean Air
    "CSN": ["A333"],                           # China Southern
    "QDA": ["A320"],                           # Qingdao
    "RLH": ["B738"],                           # Ruili
    "RBA": ["B789"],                           # Royal Brunei
}
MAC_DINH = "A320"


# Toc do tiep can theo quy dinh 3.10.2 (IAS): 25NM 200-230, 10NM 160-180,
# 5NM 150-160. BIEN THIEN theo tung chuyen + theo loai tau (than rong bay
# nhanh hon mot chut) va KHONG ghim sat tran -- nguoi dung 21/12: "toc do
# tiep can dang qua cao".
THAN_RONG = {"A332", "A333", "A359", "B77W", "B789", "B78X"}
NEN_TOC_DO = {           # (10NM, 6NM, 5NM, nguong)
    "rong": (174, 164, 156, 142),
    "hep":  (168, 160, 152, 136),
}
BIEN_DO = (4, 3, 2, 2)   # +-kt, van nam trong dai quy dinh


def toc_do_tiep_can(typ: str, idx: int, rnd: random.Random) -> dict:
    nen = NEN_TOC_DO["rong" if typ in THAN_RONG else "hep"]
    g10, g6, g5, thr = (n + rnd.randint(-b, b) for n, b in zip(nen, BIEN_DO))
    # ep ve dung dai quy dinh cho chac
    g10 = max(160, min(180, g10)); g5 = max(150, min(160, g5))
    g6 = max(g5 + 2, min(g10 - 2, g6)); thr = max(130, min(145, thr))
    return {"g10": g10, "g6": g6, "g5": g5, "thr": thr}


def loai_tau(callsign: str, idx: int) -> str:
    for pre, ds in THEO_HANG.items():
        if callsign.startswith(pre):
            return ds[idx % len(ds)]
    return MAC_DINH


def main():
    rows = json.load(open(os.path.join(HERE, "tsn48_nguon_docx.json"), encoding="utf-8"))
    arr = [r for r in rows if r["loai"] == "ARR"]
    dep = [r for r in rows if r["loai"] == "DEP"]

    for i, r in enumerate(rows):
        r["type"] = loai_tau(r["callsign"], i)

    # Thu tu ARR: chuyen #1 o TS426 luc T=0, cac chuyen sau xao TAT DINH
    # theo SEED (yeu cau nguoi dung: ngau nhien nhung tai lap duoc).
    rnd = random.Random(SEED)
    con_lai = arr[1:]
    rnd.shuffle(con_lai)
    thu_tu_arr = [arr[0]] + con_lai

    rules = {
        "kich_ban": "VVTS-48F-TS426",
        "mo_ta": "48 chuyen VVTS (24 ARR / 24 DEP) theo SID-STAR trong "
                 "Bang_SID_STAR.docx; luong den hoi tu tai TS426 gian cach 150 s; "
                 "sau TS426 tha tu do theo tinh nang BADA.",
        "nguon": {
            "danh_sach_chuyen": "Bang_SID_STAR.docx (nguoi dung cung cap 21/12/2026) "
                                "-> tsn48_nguon_docx.json",
            "hinh_hoc_ptb": "tsn48_chains.json (_build_tsn48_chains.py doc KMZ cong bo "
                            "+ khong che do duoc tu vvts52v3nm/S0V)",
            "tiep_can_chung": "SOKAN(=SULUK) -> TS426 -> TS424 -> GATE5NM -> TS25R -> TSTD "
                              "(trung vi do duoc tu vet, nhu TSN-2CAP-25LR)",
            "can_xac_nhan": False,
        },
        "tham_so": {
            "random_seed": SEED,
            "gian_cach_TS426_s": 150.0,
            "che_do_spawn": "A",
            "che_do_A": "T_spawn<0 -> noi suy vi tri/cao do/toc do/huong tren quy dao "
                        "STAR tai T=0 sao cho thoi gian con lai toi TS426 = T_target.",
            "dep_start_time_s": 0.0,
            "dep_interval_s": 150.0,
            "chay_da_m": 2222,
            "nguong_sai_so_TS426_s": 2.0,
        },
        "loai_tau_bay": {
            "quy_tac": "Gan tat dinh theo hang khai thac (bang THEO_HANG trong "
                       "_build_tsn48_rules.py); moi loai deu co trong BADA 3.16.",
            "can_xac_nhan": True,
            "ghi_chu": "Loai tau bay la GIA DINH hop ly theo hang/duong bay, "
                       "khong phai du lieu khai thac that -- can doi chieu lich bay.",
        },
        "toc_do_tiep_can_3_10_2": {
            "nguon": "Quy dinh 3.10.2: 25NM 200-230 kt IAS; 10NM 160-180; 5NM 150-160; "
                     "thoat ly <= 100 s.",
            "cach_ap": "Moi chuyen co profile RIENG, bien thien quanh nen theo loai tau "
                       f"(than rong {NEN_TOC_DO['rong']}, than hep {NEN_TOC_DO['hep']}) "
                       f"voi bien do +-{BIEN_DO} kt, kep lai trong dai quy dinh. "
                       "Khong ghim sat tran (truoc day moi chuyen deu 180 kt tai 10 NM).",
            "can_xac_nhan": False,
        },
        "arr": [{"callsign": r["callsign"], "type": r["type"], "star": r["ptb"],
                 "thu_tu": i + 1, "T_target_TS426_s": i * 150.0,
                 "toc_do_tiep_can": toc_do_tiep_can(r["type"], i, rnd)}
                for i, r in enumerate(thu_tu_arr)],
        "dep": [{"callsign": r["callsign"], "type": r["type"], "sid": r["ptb"],
                 "thu_tu": i + 1, "t_cat_canh_s": i * 150.0}
                for i, r in enumerate(dep)],
        "san_pham": {
            "scn": "Kich_ban_TSN-LT_NEW/VVTS-48F-TS426.scn",
            "plan": "VVTS-48F-TS426.plan.json",
            "calib": "VVTS-48F-TS426.calib.json",
            "csv": "VVTS-48F-TS426.kiemchung.csv",
        },
        "kiem_chung": {"script": "_verify_vvts48f.py",
                       "doc_lap": "tu doc rules + scn + chay sim rieng"},
    }
    ra = os.path.join(HERE, "vvts_48f_rules.json")
    json.dump(rules, open(ra, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"Da ghi vvts_48f_rules.json: {len(rules['arr'])} ARR / {len(rules['dep'])} DEP")
    print(f"ARR #1 (tai TS426 luc T=0): {rules['arr'][0]['callsign']} "
          f"{rules['arr'][0]['type']} / {rules['arr'][0]['star']}")
    print("5 ARR dau:", [(a["callsign"], a["type"], a["star"]) for a in rules["arr"][:5]])
    import collections
    print("Loai tau:", dict(collections.Counter(r["type"] for r in rows).most_common()))


if __name__ == "__main__":
    main()
