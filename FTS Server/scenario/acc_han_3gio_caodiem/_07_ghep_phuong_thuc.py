"""
Buoc 7 -- Sinh lai kich ban: GIU doan duong dai tu radar that, GHEP doan tam
thap quanh Noi Bai vao hinh hoc PHUONG THUC CONG BO.

VI SAO PHAI LAM:
    Du lieu Cat062 giai ma dung (da kiem chung: toc do suy tu vi tri khop toc
    do bao, ty le 1,0026; huong lech 0,05 deg tren 949.037 cap mau) nhung VI
    TRI co LECH HE THONG, thay doi theo vi tri dia ly:
        VVNB (21,2 N): -672 m   | VVDN (16,0 N): -96 m | VVTS (10,8 N): -252 m
    Tan mat chi 20-77 m -- tau bay bay rat chuan, ca vet bi dich di. Hau qua:
    tau bay "ha canh" cach tim duong CHC gan 700 m.

CACH SUA O DAY (nguoi dung chon 2026-11-30):
    - Ngoai ban kinh R_NGOAI: giu NGUYEN radar that.
    - Trong ban kinh R_TRONG: dua hoan toan ve hinh hoc phuong thuc cong bo.
    - Giua hai ban kinh: tron tuyen tinh de khong co buoc nhay vi tri.
    Chi sua VI TRI NGANG. Thoi diem, do cao va toc do giu nguyen tu radar --
    nen moi chi so KPI phan khu (so dong thoi, thoi gian trong phan khu) KHONG
    doi.

NGUON PHUONG THUC: WebATM/server/vvnb_procedures.py -- so hoa tu tai lieu
cong bo (ILS X 11L Coding.pdf, RNAV RWY 11L/R departure coding), gom 6 SID
transition va 8 STAR transition.

GIOI HAN PHAI GHI RO TRONG BAO CAO:
    Doan tam thap quanh VVNB KHONG con la quy dao radar that ma la hinh hoc
    phuong thuc cong bo. Chi dung duoc de xem lai truc quan va danh gia hinh
    hoc phuong thuc, KHONG dung de do do chinh xac dan duong cua tau bay that.

Chay:
    python scenario/acc_han_3gio_caodiem/_07_ghep_phuong_thuc.py
"""
from __future__ import annotations

import csv
import json
import math
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
FTS = HERE.parent.parent
ROOT = FTS.parent
sys.path.insert(0, str(FTS))
sys.path.insert(0, str(ROOT))
from windkit import gs_to_cas_kt                                   # noqa: E402
from WebATM.server.vvnb_procedures import (                        # noqa: E402
    SID_TRANSITIONS, STAR_TRANSITIONS, sid_route, star_route, wp,
)

TRACKS = HERE / "han_tracks_20261125.csv"
KQUA = json.loads((HERE / "kqua_kpi.json").read_text(encoding="utf-8"))
PB = json.loads((HERE / "phan_bo_theo_gio.json").read_text(encoding="utf-8"))
MAP_GIO = {b["gio_utc"]: b["gio_epoch"] for b in PB}

VVNB = (21.221029, 105.807175)      # diem quy chieu san bay (trung binh 2 nguong)
R_TRONG_NM = 12.0                   # trong ban kinh nay: hoan toan theo phuong thuc
R_NGOAI_NM = 25.0
# Vi sao 25 NM chu khong phai 30: do duoc VVNB cach ranh gioi PK1 gan nhat
# 28,7 NM. Voi 30 NM, vung ghep se CHAM ranh gioi phan khu -- du do dich tai
# do chi con khoang 7% (~50 m) nho co vuot, van co the lam vai diem doi phan
# khu va lam lech chi so KPI. Voi 25 NM, do dich bang 0 tu 25 NM tro ra, tuc
# con du 3,7 NM dem toi ranh gioi: viec ghep KHONG THE anh huong KPI phan khu.
NM = 1852.0
LOAI_MAC_DINH = "A320"
BIEN_S = 300.0
MIN_DT_S = 1.0
GS_TOI_DA_KT = 700.0


def hav_m(a, b):
    R = 6371000.0
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dp, dl = math.radians(b[0] - a[0]), math.radians(b[1] - a[1])
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


def fmt_t(giay: float) -> str:
    giay = max(0.0, giay)
    return f"{int(giay // 3600):02d}:{int((giay % 3600) // 60):02d}:{giay % 60:05.2f}"


# ---------------------------------------------------------------- phuong thuc
def duong_phuong_thuc():
    """{ten: [(lat, lon), ...]} cho moi SID va STAR cong bo."""
    ra = {}
    for t in STAR_TRANSITIONS:
        ra[f"STAR/{t}"] = [(w.lat, w.lon) for w in star_route(t)]
    for t in SID_TRANSITIONS:
        # SID bat dau tu NB110 (diem dau chung sau khi roi duong CHC)
        r = [(w.lat, w.lon) for w in sid_route(t)]
        ra[f"SID/{t}"] = [(wp("NB110").lat, wp("NB110").lon)] + r
    return ra


PT = duong_phuong_thuc()
print(f"Da nap {len(PT)} duong phuong thuc cong bo cua VVNB "
      f"({sum(1 for k in PT if k.startswith('STAR'))} STAR, "
      f"{sum(1 for k in PT if k.startswith('SID'))} SID)")


def chieu_len_duong(p, duong):
    """Chieu diem p len duong gay khuc; tra ve (diem chieu, khoang cach m)."""
    best = (None, float("inf"))
    la0 = p[0]
    k = math.cos(math.radians(la0)) * 111320.0
    px, py = p[1] * k, p[0] * 110574.0
    for i in range(len(duong) - 1):
        ax, ay = duong[i][1] * k, duong[i][0] * 110574.0
        bx, by = duong[i + 1][1] * k, duong[i + 1][0] * 110574.0
        dx, dy = bx - ax, by - ay
        l2 = dx * dx + dy * dy
        t = 0.0 if l2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / l2))
        cx, cy = ax + t * dx, ay + t * dy
        d = math.hypot(px - cx, py - cy)
        if d < best[1]:
            best = ((cy / 110574.0, cx / k), d)
    return best


def chon_phuong_thuc(pts, la_den: bool):
    """Chon duong phuong thuc khop nhat voi doan quy dao tam thap."""
    tien_to = "STAR/" if la_den else "SID/"
    ung = [(k, v) for k, v in PT.items() if k.startswith(tien_to)]
    tot = (None, float("inf"))
    for ten, duong in ung:
        ds = [chieu_len_duong((la, lo), duong)[1] for (_t, la, lo, _a, _g, _h) in pts]
        if not ds:
            continue
        ds.sort()
        tb = ds[len(ds) // 2]
        if tb < tot[1]:
            tot = (ten, tb)
    return tot


# ---------------------------------------------------------------- nap du lieu
def nap_khung(t0, t1):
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
    from collections import Counter
    dem = Counter(nhan.values())
    trung = {c for c, n in dem.items() if n > 1}
    da, ra = Counter(), {}
    for k in sorted(nhan):
        c = nhan[k]
        if c in trung:
            da[c] += 1
            c = f"{c}X{da[c]}"
        ra[k] = "".join(ch for ch in c if ch.isalnum())[:10] or f"AC{len(ra)}"
    return ra


def ghep(pts):
    """Tra ve (pts_moi, ten_phuong_thuc, so_diem_da_sua) -- chi sua VI TRI NGANG."""
    gan = [p for p in pts if hav_m((p[1], p[2]), VVNB) <= R_NGOAI_NM * NM]
    if len(gan) < 10:
        return pts, None, 0
    # den hay di? so sanh do cao dau/cuoi cua doan gan san bay
    la_den = gan[-1][3] < gan[0][3]
    ten, d_tb = chon_phuong_thuc(gan, la_den)
    if ten is None or d_tb > 8000:      # khong khop phuong thuc nao -> giu nguyen
        return pts, None, 0
    duong = PT[ten]
    ra, n_sua = [], 0
    for (t, la, lo, alt, gs, hdg) in pts:
        d = hav_m((la, lo), VVNB)
        if d >= R_NGOAI_NM * NM:
            ra.append((t, la, lo, alt, gs, hdg))
            continue
        q, _dd = chieu_len_duong((la, lo), duong)
        if d <= R_TRONG_NM * NM:
            w = 1.0
        else:
            w = (R_NGOAI_NM * NM - d) / ((R_NGOAI_NM - R_TRONG_NM) * NM)
        la_m = la + (q[0] - la) * w
        lo_m = lo + (q[1] - lo) * w
        ra.append((t, la_m, lo_m, alt, gs, hdg))
        if w > 0.01:
            n_sua += 1
    return ra, ten, n_sua


def sinh(gio_utc):
    g = MAP_GIO[gio_utc]
    t0, t1 = g - BIEN_S, g + 3600 + BIEN_S
    tho, nhan = nap_khung(t0, t1)
    ten_ac = ho_hieu_duy_nhat(nhan)

    dong, n_cre, n_move, n_ghep, n_diem_sua = [], 0, 0, 0, 0
    dung_pt = defaultdict(int)
    for k, pts in sorted(tho.items()):
        if len(pts) < 2:
            continue
        pts2, ten_pt, n_s = ghep(pts)
        if ten_pt:
            n_ghep += 1
            n_diem_sua += n_s
            dung_pt[ten_pt] += 1
        acid = ten_ac[k]
        t, la, lo, alt, gs, hdg = pts2[0]
        cas = float(gs_to_cas_kt(gs, alt))
        dong.append((t - t0, f"CRE {acid},{LOAI_MAC_DINH},{la:.6f},{lo:.6f},{hdg:.1f},{alt:.0f},{cas:.1f}"))
        dong.append((t - t0, f"LNAV {acid} OFF"))
        dong.append((t - t0, f"VNAV {acid} OFF"))
        n_cre += 1
        for i in range(1, len(pts2)):
            t, la, lo, alt, gs, hdg = pts2[i]
            t_tr, _a, _b, alt_tr, _c, _d = pts2[i - 1]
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
    out = HERE / f"HAN_{nhan_tep}_PT.scn"
    vn = datetime.fromtimestamp(g + 7 * 3600, tz=timezone.utc).strftime("%d/%m/%Y %H:%M")
    with open(out, "w", encoding="utf-8") as f:
        f.write(f"# Kich ban phan khu ACC Ha Noi -- khung gio {gio_utc} UTC (gio VN {vn})\n")
        f.write("# BAN GHEP PHUONG THUC CONG BO (hau to _PT)\n")
        f.write(f"# {n_cre} tau bay that, {n_move} lenh MOVE\n")
        f.write("#\n")
        f.write("# Nguon quy dao: MRT_gwlan_25112026.pcap (ASTERIX Cat062 that).\n")
        f.write("# Du lieu goc co LECH VI TRI HE THONG thay doi theo vi tri dia ly\n")
        f.write("#   (do duoc: VVNB -672 m, VVDN -96 m, VVTS -252 m; tan mat 20-77 m),\n")
        f.write("#   khien tau bay 'ha canh' cach tim duong CHC gan 700 m tai Noi Bai.\n")
        f.write(f"# DA SUA: {n_ghep} tau bay duoc ghep vao hinh hoc phuong thuc CONG BO\n")
        f.write(f"#   (vvnb_procedures.py), {n_diem_sua} diem bi dich vi tri ngang.\n")
        f.write(f"#   Trong {R_TRONG_NM:.0f} NM quanh VVNB: hoan toan theo phuong thuc.\n")
        f.write(f"#   Tu {R_TRONG_NM:.0f} den {R_NGOAI_NM:.0f} NM: tron tuyen tinh.\n")
        f.write(f"#   Ngoai {R_NGOAI_NM:.0f} NM: giu nguyen radar that.\n")
        f.write("# CHI SUA VI TRI NGANG -- thoi diem, do cao, toc do giu nguyen tu radar,\n")
        f.write("#   nen cac chi so KPI phan khu khong doi.\n")
        f.write("# GIOI HAN: doan tam thap quanh VVNB KHONG con la quy dao radar that.\n")
        f.write("#   Khong dung de danh gia do chinh xac dan duong cua tau bay that.\n")
        f.write("# TOC DO: da quy doi GS that -> CAS (windkit.gs_to_cas_kt).\n")
        f.write("# DINH DANH: theo dia chi ICAO (Mode S), khong theo ho hieu.\n")
        for rel, cmd in dong:
            f.write(f"{fmt_t(rel)}>{cmd}\n")
    print(f"  {out.name}: {n_cre} tau bay, {n_move} MOVE | ghep phuong thuc cho "
          f"{n_ghep} tau bay ({n_diem_sua:,} diem)")
    if dung_pt:
        top = sorted(dung_pt.items(), key=lambda x: -x[1])[:5]
        print(f"      phuong thuc hay dung: " + ", ".join(f"{k} x{v}" for k, v in top))
    return {"gio_utc": gio_utc, "tep": out.name, "so_tau_bay": n_cre,
            "so_lenh_move": n_move, "so_tau_ghep_phuong_thuc": n_ghep,
            "so_diem_sua": n_diem_sua, "thoi_luong_s": t1 - t0,
            "r_trong_nm": R_TRONG_NM, "r_ngoai_nm": R_NGOAI_NM}


def main():
    print("\nSinh lai 3 kich ban, ghep phuong thuc cong bo quanh Noi Bai:\n")
    ds = [sinh(g["gio_utc"]) for g in KQUA["ba_gio_cao_diem"]]
    json.dump(ds, open(HERE / "danh_muc_kich_ban_PT.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print("\nDa ghi danh_muc_kich_ban_PT.json")


if __name__ == "__main__":
    main()
