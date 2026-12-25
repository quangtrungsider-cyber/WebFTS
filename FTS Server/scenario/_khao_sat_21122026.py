"""Buoc 0 — Khao sat nguon cho ke hoach bay 21/12/2026 (TOAN MANG).

Tra loi ba cau hoi truoc khi viet bat ky generator nao:
  1. Ngay 21/12/2026 co nhung san bay nao co chuyen? Moi san bao nhieu?
  2. Moi san co DU du lieu de sinh kich ban khong (nguong CHC + phuong thuc)?
  3. San nao thieu gi — de bao cao ghi dung muc GIOI HAN DU LIEU.

KHONG sinh kich ban. Chi doc va dem.

Chay: .venv/Scripts/python.exe "FTS Server/scenario/_khao_sat_21122026.py"
"""
from __future__ import annotations

import json
import os
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from collections import defaultdict

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))

FPL = (r"D:\OneDrive - Tong cong ty Quan ly bay Viet Nam - Cong ty TNHH"
       r"\Coding\Code gốc\Dự án FTS\FPL\21122026.xlsx")
NGUONG = os.path.join(REPO, "FTS Server", "data", "runway_geometry",
                      "nguong_chc_tu_aip.json")
PROC_DIR = os.path.join(REPO, "WebATM", "static", "data", "vatm_kmz",
                        "procedures_by_airport")
PTB_BASE = os.path.join(REPO, "FTS Server", "data", "ptb", "base")
LAYOUT = os.path.join(REPO, "FTS Server", "data", "aerodrome_layout",
                      "datasets", "vietnam_kml_layout")
ATWI_VT = os.path.join(REPO, "FTS Server", "data", "atwi_positions.json")
RA = os.path.join(HERE, "KHAOSAT-21122026.json")

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def doc_fpl() -> list[dict]:
    """Doc toan bo 21122026.xlsx. venv khong co openpyxl -> zipfile + ElementTree."""
    z = zipfile.ZipFile(FPL)
    ss = ["".join(t.text or "" for t in si.iter(NS + "t"))
          for si in ET.fromstring(z.read("xl/sharedStrings.xml"))]
    rows = []
    for row in ET.fromstring(z.read("xl/worksheets/sheet1.xml")).iter(NS + "row"):
        d = {}
        for c in row.iter(NS + "c"):
            col = re.match(r"[A-Z]+", c.get("r")).group()
            v = c.find(NS + "v")
            if v is not None:
                d[col] = ss[int(v.text)] if c.get("t") == "s" else v.text
        rows.append(d)

    def g(r, k):
        return (r.get(k) or "").lstrip("'").strip()

    ra = []
    for r in rows[1:]:
        cs = g(r, "D")
        if not cs:
            continue
        ra.append({
            "ab": g(r, "A"), "callsign": cs, "tu": g(r, "E"), "den": g(r, "F"),
            "etd": g(r, "G"), "eta": g(r, "I"),
            "atd": g(r, "J"), "ata": g(r, "K"),
            "loai": g(r, "O") or g(r, "N"),
        })
    return ra


def giay(ddhhmm: str):
    """'210729' -> giay tu 00:00 ngay 21. Chuoi khong hop le -> None."""
    if not ddhhmm or not re.fullmatch(r"\d{6}", ddhhmm):
        return None
    dd, hh, mm = int(ddhhmm[:2]), int(ddhhmm[2:4]), int(ddhhmm[4:6])
    if hh > 23 or mm > 59:
        return None
    return (dd - 21) * 86400 + hh * 3600 + mm * 60


def main():
    fpl = doc_fpl()
    print(f"21122026.xlsx: {len(fpl)} dong co callsign\n")

    nguong = json.load(open(NGUONG, encoding="utf-8"))["san_bay"]
    airac = sorted(os.listdir(PTB_BASE))[-1] if os.path.isdir(PTB_BASE) else None
    ptb_dir = os.path.join(PTB_BASE, airac) if airac else None
    co_ptb = set()
    if ptb_dir and os.path.isdir(ptb_dir):
        co_ptb = {f[:-5] for f in os.listdir(ptb_dir) if f.endswith(".json")}
    co_kmz = {f[16:20] for f in os.listdir(PROC_DIR)
              if f.startswith("vatm_procedures_")}
    co_layout = ({d for d in os.listdir(LAYOUT) if re.fullmatch(r"VV[A-Z]{2}", d)}
                 if os.path.isdir(LAYOUT) else set())
    # atwi_positions.json la MOT MANG vi tri, moi vi tri co truong `icao`.
    atwi_vt = json.load(open(ATWI_VT, encoding="utf-8"))
    atwi_san = defaultdict(int)
    for p in atwi_vt:
        atwi_san[p.get("icao", "")] += p.get("atcoCount", 0) or 0

    # Dem chuyen theo san. Mot chuyen VVNB->VVDN tinh 1 DEP cho VVNB va 1 ARR
    # cho VVDN — tai cong viec nam o CA HAI dau.
    san = defaultdict(lambda: {"ARR": [], "DEP": [], "loai": defaultdict(int)})
    thieu_gio = defaultdict(lambda: {"ARR": 0, "DEP": 0})
    for f in fpl:
        if re.fullmatch(r"VV[A-Z]{2}", f["tu"]):
            s = san[f["tu"]]
            t = giay(f["atd"]) if giay(f["atd"]) is not None else giay(f["etd"])
            if giay(f["atd"]) is None:
                thieu_gio[f["tu"]]["DEP"] += 1
            s["DEP"].append({"cs": f["callsign"], "t": t, "loai": f["loai"],
                             "doi": f["den"], "gio_that": giay(f["atd"]) is not None})
            s["loai"][f["loai"]] += 1
        if re.fullmatch(r"VV[A-Z]{2}", f["den"]):
            s = san[f["den"]]
            t = giay(f["ata"]) if giay(f["ata"]) is not None else giay(f["eta"])
            if giay(f["ata"]) is None:
                thieu_gio[f["den"]]["ARR"] += 1
            s["ARR"].append({"cs": f["callsign"], "t": t, "loai": f["loai"],
                             "doi": f["tu"], "gio_that": giay(f["ata"]) is not None})
            s["loai"][f["loai"]] += 1

    # Gio cao diem: cua so truot 60 phut tren moc thoi gian (ARR + DEP).
    def cao_diem(moc):
        ts = sorted(t for t in moc if t is not None)
        if not ts:
            return 0, None
        tot, tai = 0, None
        for t0 in ts:
            n = sum(1 for t in ts if t0 <= t < t0 + 3600)
            if n > tot:
                tot, tai = n, t0
        return tot, tai

    bang = []
    for icao in sorted(san):
        s = san[icao]
        n_arr, n_dep = len(s["ARR"]), len(s["DEP"])
        moc = [x["t"] for x in s["ARR"] + s["DEP"]]
        cd, cd_t = cao_diem(moc)
        hop_le = [t for t in moc if t is not None]
        bang.append({
            "icao": icao, "arr": n_arr, "dep": n_dep, "tong": n_arr + n_dep,
            "cao_diem_60p": cd,
            "cao_diem_tu": (f"{cd_t // 3600:02d}:{cd_t % 3600 // 60:02d}"
                            if cd_t is not None else None),
            "som_nhat": (f"{min(hop_le) // 3600:02d}:{min(hop_le) % 3600 // 60:02d}"
                         if hop_le else None),
            "muon_nhat": (f"{max(hop_le) // 3600:02d}:{max(hop_le) % 3600 // 60:02d}"
                          if hop_le else None),
            "thieu_gio_that": thieu_gio[icao]["ARR"] + thieu_gio[icao]["DEP"],
            "co_nguong_aip": icao in nguong,
            "so_chc": len(nguong.get(icao, {})),
            "co_kmz": icao in co_kmz,
            "co_ptb_rnp": icao in co_ptb,
            "co_so_do_mat_dat": icao in co_layout,
            "so_ksvkl_atwi": atwi_san.get(icao, 0),
            "co_vi_tri_atwi": icao in atwi_san,
            "loai_tau": dict(sorted(s["loai"].items(), key=lambda kv: -kv[1])),
        })

    bang.sort(key=lambda b: -b["tong"])
    print(f"{'ICAO':5s} {'ARR':>4s} {'DEP':>4s} {'TONG':>5s} {'CD/h':>5s} "
          f"{'tu':>5s} {'khung gio':>12s} {'thieu_gio':>9s}  "
          f"nguong KMZ PTB SoDo ATWI")
    print("-" * 95)
    for b in bang:
        print(f"{b['icao']:5s} {b['arr']:4d} {b['dep']:4d} {b['tong']:5d} "
              f"{b['cao_diem_60p']:5d} {str(b['cao_diem_tu'] or '-'):>5s} "
              f"{str(b['som_nhat'] or '-') + '-' + str(b['muon_nhat'] or '-'):>12s} "
              f"{b['thieu_gio_that']:9d}  "
              f"{'co' if b['co_nguong_aip'] else '--':>6s}"
              f"{('  ' + str(b['so_chc'])):>3s} "
              f"{'co' if b['co_kmz'] else '--':>3s} "
              f"{'co' if b['co_ptb_rnp'] else '--':>3s} "
              f"{'co' if b['co_so_do_mat_dat'] else '--':>4s} "
              f"{'co' if b['co_vi_tri_atwi'] else '--':>4s}")

    tong_ca = sum(b["tong"] for b in bang)
    print(f"\n{len(bang)} san bay, {tong_ca} luot (moi chuyen tinh 2 luot neu ca "
          f"hai dau deu la san VN)")

    du = [b for b in bang if b["co_nguong_aip"] and b["co_kmz"]]
    print(f"Du nguong CHC (AIP) + phuong thuc (KMZ): {len(du)}/{len(bang)} san "
          f"= {sum(b['tong'] for b in du)}/{tong_ca} luot "
          f"({sum(b['tong'] for b in du) / tong_ca * 100:.1f}%)")
    thieu = [b for b in bang if not (b["co_nguong_aip"] and b["co_kmz"])]
    if thieu:
        print("\nTHIEU du lieu — khong sinh duoc kich ban:")
        for b in thieu:
            ly = []
            if not b["co_nguong_aip"]:
                ly.append("khong co nguong CHC trong AIP AD 2.12")
            if not b["co_kmz"]:
                ly.append("khong co phuong thuc trong KMZ")
            print(f"   {b['icao']}  {b['tong']:3d} luot — {'; '.join(ly)}")

    json.dump({"ngay": "2026-12-21", "nguon": os.path.basename(FPL),
               "so_dong": len(fpl), "airac_ptb": airac, "san_bay": bang},
              open(RA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"\n-> {os.path.basename(RA)}")


if __name__ == "__main__":
    main()
