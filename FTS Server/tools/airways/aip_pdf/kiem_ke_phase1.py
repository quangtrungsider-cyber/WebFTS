"""Phase 1 - kiem ke ket qua parse cua 22 san bay (PDF AIP/eAIP_2026-10-29/_out/<ICAO>/procedures.json ...)
va doi chieu DOC LAP ten phuong thuc voi tieu de chart tren eAIP (aip_inventory.json, lay tu trang HTML eAIP,
khong qua parser). In bang markdown; ghi kiem_ke_phase1.json cung thu muc. Chi doc."""
from __future__ import annotations

import collections
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
OUT = os.path.join(REPO, "PDF AIP", "eAIP_2026-10-29", "_out")
inv = json.load(open(os.path.join(HERE, "aip_inventory.json"), encoding="utf-8"))
DES = re.compile(r"\b([A-Z]{2,5}) ?(\d[A-Z])\b")
IAP = re.compile(r"\b(ILS|LOC|VOR|NDB|RNP|RNAV)(?:\s*\(GNSS\))?\s*([A-Z])?\s*RWY\s*(\d{2}[LRC]?)\b")
NOISE = {"RWY", "ICAO", "AD", "VN", "FL"}

res = {}
tot = collections.Counter()
for icao in sorted(d for d in os.listdir(OUT) if re.fullmatch(r"VV[A-Z]{2}", d)):
    d = os.path.join(OUT, icao)
    if not os.path.exists(os.path.join(d, "procedures.json")):
        res[icao] = {"loi": "chua parse"}
        continue
    P = json.load(open(os.path.join(d, "procedures.json"), encoding="utf-8"))
    H = json.load(open(os.path.join(d, "holdings.json"), encoding="utf-8"))
    qc = json.load(open(os.path.join(d, "parse_qc.json"), encoding="utf-8"))
    titles = " | ".join(c["title"].upper() for c in inv.get(icao, []))
    chart_names = {f"{x} {y}" for x, y in DES.findall(titles) if x not in NOISE}
    chart_names |= {f"{n} {l} {r}".replace("  ", " ") for n, l, r in IAP.findall(titles)}
    names = {p["procedure_name"] for p in P if p["procedure_name"]}
    khong_ten = sum(1 for p in P if not p["procedure_name"])
    not_on_chart = sorted(n for n in names if n not in chart_names)
    chart_only = sorted(n for n in chart_names if n not in names and not re.match(r"(ILS|LOC|VOR|NDB)", n))  # PTB truyen thong khong co bang
    legs = [l for p in P for l in p["legs"]]
    r = {
        "phuong_thuc": len(P), "phuong_thuc_khong_ten": khong_ten, "theo_loai": dict(collections.Counter(p["kind"] for p in P)),
        "doan": sum(len(p["segments"]) for p in P), "chang": len(legs),
        "chang_alt": qc["chang_alt"], "chang_between": qc["chang_alt_between"], "chang_alt_raw": qc["chang_alt_raw"],
        "chang_spd": qc["chang_spd"], "chang_spd_raw": qc["chang_spd_raw"],
        "holding": len(H), "holding_alt": qc["holding_alt"], "diem_toa_do": qc["diem_toa_do"], "ghi_chu": qc["ghi_chu"],
        "ten_tren_chart": len(chart_names), "ten_khop_chart": len(names & chart_names),
        "ten_khong_tren_chart": not_on_chart, "chart_khong_co_bang": chart_only,
        "chang_khong_wp": sum(1 for l in legs if not l["wp"] and l["path"] not in ("CA", "VA", "FA", "FM", "VM", "VI", "HM")),
    }
    res[icao] = r
    for k in ("phuong_thuc", "doan", "chang", "chang_alt", "chang_between", "chang_spd", "holding", "diem_toa_do", "ghi_chu"):
        tot[k] += r[k]
    tot["khong_chart"] += len(not_on_chart)

json.dump(res, open(os.path.join(HERE, "kiem_ke_phase1.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("| ICAO | PTB (SID/STAR/IAP) | Đoạn | Chặng | Có alt | BETWEEN | Có spd | Holding | Điểm tọa độ | Ghi chú | Tên khớp chart | Tên không có trên chart | Chart không có bảng |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for i, r in res.items():
    if "loi" in r:
        print(f"| {i} | {r['loi']} |")
        continue
    k = r["theo_loai"]
    print(f"| {i} | {r['phuong_thuc']} ({k.get('SID',0)}/{k.get('STAR',0)}/{k.get('IAP',0)}) | {r['doan']} | {r['chang']} | {r['chang_alt']} | {r['chang_between']} | {r['chang_spd']} | {r['holding']} | {r['diem_toa_do']} | {r['ghi_chu']} | {r['ten_khop_chart']}/{r['ten_tren_chart']} | {' '.join(r['ten_khong_tren_chart'][:6])} | {len(r['chart_khong_co_bang'])} |")
print(f"| **Tổng** | {tot['phuong_thuc']} | {tot['doan']} | {tot['chang']} | {tot['chang_alt']} | {tot['chang_between']} | {tot['chang_spd']} | {tot['holding']} | {tot['diem_toa_do']} | {tot['ghi_chu']} | | {tot['khong_chart']} | |")
