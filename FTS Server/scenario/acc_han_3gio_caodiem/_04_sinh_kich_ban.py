"""
Buoc 4 -- Sinh kich ban BlueSky (.scn) cho 3 khung gio dong nhat.

BA BAY DA MAC PHAI TRUOC DAY, deu da xu ly o day:

1. TOC DO. BlueSky doc tham so toc do cua CRE/MOVE la CAS (toc do chi thi hieu
   chinh), KHONG phai GS. Nap thang GS vao se lam tau bay o muc bay cao nhanh
   hon thuc te 1,4-1,7 lan (480 kt o FL350 thanh ~751 kt TAS, vuot toc do am
   thanh). Quy doi bang windkit.gs_to_cas_kt().

2. DINH DANH THEO HO HIEU. Trong tep nay 301 ho hieu ung voi nhieu dia chi ICAO
   khac nhau; vi du KYE4955 la HAI tau bay cach nhau 800 km bay cung luc. Dung
   dia chi ICAO lam dinh danh, chi dung ho hieu lam NHAN hien thi (them hau to
   khi trung).

3. BAN TIN TRUNG DAU THOI GIAN. Nguon gui nhieu ban tin cho cung mot tau trong
   cung mot giay (50% cap co dt < 1 s). Neu de nguyen, vspd = (dalt)/(dt/60) no
   ra hang ty ft/phut. Lay mau ve 1 Hz.

Chay:
    python scenario/acc_han_3gio_caodiem/_04_sinh_kich_ban.py
"""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
FTS = HERE.parent.parent
sys.path.insert(0, str(FTS))
from windkit import gs_to_cas_kt  # noqa: E402

TRACKS = HERE / "han_tracks_20261125.csv"
KQUA = json.loads((HERE / "kqua_kpi.json").read_text(encoding="utf-8"))
PB = json.loads((HERE / "phan_bo_theo_gio.json").read_text(encoding="utf-8"))
MAP_GIO = {b["gio_utc"]: b["gio_epoch"] for b in PB}

LOAI_MAC_DINH = "A320"
BIEN_S = 300.0         # dem 5 phut moi dau
MIN_DT_S = 1.0
GS_TOI_DA_KT = 700.0


def fmt_t(giay: float) -> str:
    giay = max(0.0, giay)
    return f"{int(giay // 3600):02d}:{int((giay % 3600) // 60):02d}:{giay % 60:05.2f}"


def nap_khung(t0: float, t1: float):
    """Nap diem trong khung, nhom theo dia chi ICAO, lay mau 1 Hz."""
    tho = defaultdict(list)
    nhan = {}
    giay_cuoi = {}
    with open(TRACKS, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            t = datetime.fromisoformat(row["received_at_utc"]).timestamp()
            if not (t0 <= t <= t1):
                continue
            try:
                gs = float(row["gs_kt"]) if row["gs_kt"] else 0.0
            except ValueError:
                continue
            if gs > GS_TOI_DA_KT:
                continue
            k = row["icao24"] or f'{row["callsign"]}#{row["track_number"]}'
            giay = int(t)
            if giay_cuoi.get(k) == giay:
                continue
            giay_cuoi[k] = giay
            nhan.setdefault(k, row["callsign"] or f'TRK{row["track_number"]}')
            tho[k].append((t, float(row["lat"]), float(row["lon"]),
                           float(row["alt_ft"]), gs,
                           float(row["heading_deg"]) if row["heading_deg"] else 0.0))
    for k in tho:
        tho[k].sort(key=lambda r: r[0])
    return tho, nhan


def ho_hieu_duy_nhat(nhan):
    """BlueSky doi ho hieu duy nhat. Them hau to khi mot ho hieu ung voi
    nhieu dia chi ICAO (truong hop that trong tep nay)."""
    dem = Counter(nhan.values())
    trung = {c for c, n in dem.items() if n > 1}
    da_dung = Counter()
    ra = {}
    for k in sorted(nhan):
        c = nhan[k]
        if c in trung:
            da_dung[c] += 1
            c = f"{c}X{da_dung[c]}"
        # BlueSky: ho hieu chi gom chu va so
        ra[k] = "".join(ch for ch in c if ch.isalnum())[:10] or f"AC{len(ra)}"
    return ra


def sinh(gio_utc: str):
    g = MAP_GIO[gio_utc]
    t0, t1 = g - BIEN_S, g + 3600 + BIEN_S
    tho, nhan = nap_khung(t0, t1)
    ten = ho_hieu_duy_nhat(nhan)

    dong = []
    n_cre = n_move = 0
    for k, pts in sorted(tho.items()):
        if len(pts) < 2:
            continue
        acid = ten[k]
        t, la, lo, alt, gs, hdg = pts[0]
        cas = float(gs_to_cas_kt(gs, alt))
        dong.append((t - t0, f"CRE {acid},{LOAI_MAC_DINH},{la:.6f},{lo:.6f},{hdg:.1f},{alt:.0f},{cas:.1f}"))
        dong.append((t - t0, f"LNAV {acid} OFF"))
        dong.append((t - t0, f"VNAV {acid} OFF"))
        n_cre += 1
        for i in range(1, len(pts)):
            t, la, lo, alt, gs, hdg = pts[i]
            t_tr, _la, _lo, alt_tr, _gs, _h = pts[i - 1]
            dt = t - t_tr
            if dt < MIN_DT_S:
                continue
            vspd = (alt - alt_tr) / (dt / 60.0)
            cas = float(gs_to_cas_kt(gs, alt))
            dong.append((t - t0,
                         f"MOVE {acid},{la:.6f},{lo:.6f},{alt:.0f},{hdg:.1f},{cas:.1f},{vspd:.0f}"))
            n_move += 1
    dong.sort(key=lambda x: x[0])

    nhan_tep = datetime.fromtimestamp(g, tz=timezone.utc).strftime("%Y%m%d_%H%MZ")
    out = HERE / f"HAN_{nhan_tep}.scn"
    vn = datetime.fromtimestamp(g + 7 * 3600, tz=timezone.utc).strftime("%d/%m/%Y %H:%M")
    with open(out, "w", encoding="utf-8") as f:
        f.write(f"# Kich ban danh gia phan khu ACC Ha Noi -- khung gio {gio_utc} UTC (gio VN {vn})\n")
        f.write("# Nguon: MRT_gwlan_25112026.pcap (ASTERIX Cat062 that)\n")
        f.write(f"# {n_cre} tau bay that, {n_move} lenh MOVE; dem {BIEN_S/60:.0f} phut moi dau\n")
        f.write("# TOC DO: da quy doi GS that -> CAS bang windkit.gs_to_cas_kt(),\n")
        f.write("#         vi BlueSky doc tham so toc do cua CRE/MOVE la CAS.\n")
        f.write("# DINH DANH: nhom theo dia chi ICAO (Mode S), khong theo ho hieu --\n")
        f.write("#         trong tep nay 301 ho hieu ung voi nhieu dia chi ICAO khac nhau.\n")
        f.write("# LAY MAU: 1 Hz (nguon gui nhieu ban tin trong cung mot giay).\n")
        for rel, cmd in dong:
            f.write(f"{fmt_t(rel)}>{cmd}\n")
    print(f"  {out.name}: {n_cre} tau bay, {n_move} lenh MOVE, {out.stat().st_size/1e6:.1f} MB")
    return {"gio_utc": gio_utc, "tep": out.name, "so_tau_bay": n_cre,
            "so_lenh_move": n_move, "thoi_luong_s": t1 - t0}


def main():
    print("Sinh kich ban cho 3 khung gio dong nhat:\n")
    ds = [sinh(g["gio_utc"]) for g in KQUA["ba_gio_cao_diem"]]
    json.dump(ds, open(HERE / "danh_muc_kich_ban.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print(f"\nDa ghi danh_muc_kich_ban.json")


if __name__ == "__main__":
    main()
