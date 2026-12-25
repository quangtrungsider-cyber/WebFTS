"""Buoc 0 cho pha lan — do CHAT LUONG HINH HOC cua so do mat dat.

Cau hoi phai tra loi TRUOC khi viet dong dinh tuyen dau tien:
  1. Cac doan `taxiway_centerlines` co NOI nhau khong (dung chung dau mut), hay
     chi la mot dong LineString roi rac? Khong noi thi khong co do thi.
  2. Ben do (`gates`) co nam gan mot dau mut duong lan khong?
  3. Duong CHC co giao voi mang duong lan khong (loi ra/vao)?
  4. Tu MOI ben co duong toi duong CHC khong?

Khong dung duoc thi noi ro san nao thieu gi, dung bia.

Chay: .venv/Scripts/python.exe -X utf8 "FTS Server/scenario/_khao_sat_mat_dat.py"
"""
from __future__ import annotations

import json
import math
import sys
from collections import defaultdict, deque
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.stdout.reconfigure(encoding="utf-8")

LAYOUT = (REPO / "FTS Server/data/aerodrome_layout/datasets/vietnam_kml_layout"
          / "normalized/airports")
RWG = REPO / "FTS Server/data/runway_geometry"
RA = HERE / "KHAOSAT-MATDAT.json"

# Dung sai gop dau mut. Khong co tri so cong bo; 5 m la ban kinh nho hon moi
# be rong duong lan ma lon hon sai so lam tron toa do cua KML (6 chu so thap
# phan ~ 0,1 m). Phep khao sat thu nhieu tri de thay do nhay cam.
DUNG_SAI_M = (1.0, 2.0, 5.0, 10.0, 20.0)


def m_tren_do(lat0: float) -> tuple[float, float]:
    return 111132.95, 111319.49 * math.cos(math.radians(lat0))


def doc(icao: str, ten: str) -> list[dict]:
    p = LAYOUT / icao / f"{ten}.geojson"
    if not p.exists():
        return []
    return json.loads(p.read_text(encoding="utf-8")).get("features", [])


def nguong_chc(icao: str) -> dict:
    """Tim duong CHC: uu tien runway_geometry da kiem chung, roi den layout."""
    f = RWG / f"{icao}.json"
    if f.exists():
        d = json.loads(f.read_text(encoding="utf-8"))
        if d.get("geometryStatus") == "verified":
            return {r["designator"]: ((r["thresholdLat"], r["thresholdLon"]),
                                      (r["oppositeThresholdLat"],
                                       r["oppositeThresholdLon"]))
                    for r in d.get("runways", [])}
    aip = json.loads((RWG / "nguong_chc_tu_aip.json").read_text(encoding="utf-8"))
    san = aip["san_bay"].get(icao, {})
    ra = {}
    so = sorted(san)
    for a in so:
        for b in so:
            if a == b:
                continue
            # Hai dau doi nhau: phuong vi lech ~180 do
            if abs(abs(san[a]["true_brg_deg"] - san[b]["true_brg_deg"]) - 180) < 5:
                ra[a] = ((san[a]["lat"], san[a]["lon"]), (san[b]["lat"], san[b]["lon"]))
    return ra


def gop_nut(dsan: list, dung_sai_m: float):
    """Gop dau mut gan nhau thanh nut. Tra (nut, canh) voi canh = (i, j, dai_m)."""
    my, mx = m_tren_do(dsan[0][0][0][0]) if dsan else (111132.95, 111319.49)
    nut: list[tuple[float, float]] = []
    o: dict[tuple[int, int], list[int]] = defaultdict(list)
    buoc = dung_sai_m

    def tim_hoac_them(p):
        gx = int(p[1] * mx / buoc)
        gy = int(p[0] * my / buoc)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for k in o[(gx + dx, gy + dy)]:
                    q = nut[k]
                    if math.hypot((p[0] - q[0]) * my, (p[1] - q[1]) * mx) <= dung_sai_m:
                        return k
        nut.append(p)
        o[(gx, gy)].append(len(nut) - 1)
        return len(nut) - 1

    canh = []
    for coords, _ten in dsan:
        idx = [tim_hoac_them(c) for c in coords]
        for a, b, (p, q) in zip(idx, idx[1:], zip(coords, coords[1:])):
            if a == b:
                continue
            d = math.hypot((q[0] - p[0]) * my, (q[1] - p[1]) * mx)
            canh.append((a, b, d))
    return nut, canh


def thanh_phan_lien_thong(n_nut: int, canh) -> list[set[int]]:
    ke = defaultdict(list)
    for a, b, _d in canh:
        ke[a].append(b)
        ke[b].append(a)
    chua = set(range(n_nut))
    ra = []
    while chua:
        g = chua.pop()
        tp = {g}
        q = deque([g])
        while q:
            u = q.popleft()
            for v in ke[u]:
                if v in chua:
                    chua.discard(v)
                    tp.add(v)
                    q.append(v)
        ra.append(tp)
    return sorted(ra, key=len, reverse=True)


def diem_gan_nhat(p, nut, my, mx) -> tuple[int, float]:
    tot, d_tot = -1, float("inf")
    for i, q in enumerate(nut):
        d = math.hypot((p[0] - q[0]) * my, (p[1] - q[1]) * mx)
        if d < d_tot:
            tot, d_tot = i, d
    return tot, d_tot


def cu_ly_toi_doan(p, a, b, my, mx) -> float:
    """Cu ly vuong goc tu p toi doan ab (m)."""
    px, py = (p[1] - a[1]) * mx, (p[0] - a[0]) * my
    bx, by = (b[1] - a[1]) * mx, (b[0] - a[0]) * my
    L2 = bx * bx + by * by
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, (px * bx + py * by) / L2))
    return math.hypot(px - t * bx, py - t * by)


def main() -> None:
    ra = []
    for icao in sorted(d.name for d in LAYOUT.iterdir() if d.is_dir()):
        twy = doc(icao, "taxiway_centerlines")
        gates = doc(icao, "gates")
        dsan = [(f["geometry"]["coordinates"], (f.get("properties") or {}).get("name"))
                for f in twy
                if (f.get("geometry") or {}).get("type") == "LineString"]
        dsan = [([(c[1], c[0]) for c in co], t) for co, t in dsan if len(co) >= 2]
        ben = [((f["geometry"]["coordinates"][1], f["geometry"]["coordinates"][0]),
                (f.get("properties") or {}).get("name"))
               for f in gates if (f.get("geometry") or {}).get("type") == "Point"]
        chc = nguong_chc(icao)

        print(f"\n=== {icao}: {len(dsan)} doan duong lan, {len(ben)} ben do, "
              f"{len(chc)} dau duong CHC")
        if not dsan:
            print("   KHONG CO duong lan -> khong dinh tuyen duoc")
            ra.append({"icao": icao, "dung_duoc": False,
                       "ly_do": "khong co taxiway_centerlines"})
            continue

        my, mx = m_tren_do(dsan[0][0][0][0])
        bang = []
        for ds in DUNG_SAI_M:
            nut, canh = gop_nut(dsan, ds)
            tp = thanh_phan_lien_thong(len(nut), canh)
            bang.append({"dung_sai_m": ds, "nut": len(nut), "canh": len(canh),
                         "thanh_phan": len(tp),
                         "tp_lon_nhat": len(tp[0]) if tp else 0,
                         "ty_le_tp_lon_nhat": round(len(tp[0]) / len(nut) * 100, 1)
                         if nut else 0.0})
            print(f"   dung sai {ds:5.1f} m -> {len(nut):5d} nut, {len(canh):5d} canh, "
                  f"{len(tp):4d} thanh phan lien thong, lon nhat chiem "
                  f"{len(tp[0]) / len(nut) * 100 if nut else 0:5.1f} %")

        # Chon dung sai nho nhat ma thanh phan lon nhat chiem >= 90 % so nut
        chon = next((b for b in bang if b["ty_le_tp_lon_nhat"] >= 90.0), bang[-1])
        nut, canh = gop_nut(dsan, chon["dung_sai_m"])
        tp = thanh_phan_lien_thong(len(nut), canh)
        chinh = tp[0] if tp else set()

        # Ben do co gan mang duong lan khong?
        lech_ben = []
        for p, ten in ben:
            i, d = diem_gan_nhat(p, nut, my, mx)
            lech_ben.append((ten, round(d, 1), i in chinh))
        trong_100 = sum(1 for _t, d, _c in lech_ben if d <= 100.0)
        trong_chinh = sum(1 for _t, d, c in lech_ben if d <= 100.0 and c)
        if ben:
            ds = sorted(d for _t, d, _c in lech_ben)
            print(f"   ben do -> nut duong lan gan nhat: trung vi {ds[len(ds)//2]:.0f} m, "
                  f"xa nhat {ds[-1]:.0f} m; {trong_100}/{len(ben)} ben trong 100 m, "
                  f"{trong_chinh} trong do thuoc mang chinh")

        # Duong CHC co giao mang duong lan khong?
        giao = {}
        for so, (t1, t2) in chc.items():
            gan = 0
            for i in chinh:
                if cu_ly_toi_doan(nut[i], t1, t2, my, mx) <= 30.0:
                    gan += 1
            giao[so] = gan
        print(f"   nut trong 30 m quanh tim tung duong CHC: {giao}")

        du = bool(dsan) and bool(ben) and trong_chinh >= 1 and any(giao.values())
        ra.append({
            "icao": icao, "dung_duoc": du, "do_nhay_dung_sai": bang,
            "dung_sai_chon_m": chon["dung_sai_m"],
            "so_doan": len(dsan), "so_ben": len(ben), "so_dau_chc": len(chc),
            "nut_mang_chinh": len(chinh),
            "ben_trong_100m": trong_100, "ben_thuoc_mang_chinh": trong_chinh,
            "nut_gan_tim_chc": giao,
            "ly_do": None if du else "; ".join(filter(None, [
                None if dsan else "khong co duong lan",
                None if ben else "khong co ben do",
                None if trong_chinh else "khong ben nao noi vao mang duong lan chinh",
                None if any(giao.values()) else "mang duong lan khong cham duong CHC"])),
        })

    RA.write_text(json.dumps({"san_bay": ra}, ensure_ascii=False, indent=1),
                  encoding="utf-8")
    du = [x["icao"] for x in ra if x["dung_duoc"]]
    print(f"\nDung duoc cho pha lan: {len(du)}/{len(ra)} — {', '.join(du)}")
    for x in ra:
        if not x["dung_duoc"]:
            print(f"   {x['icao']}: {x['ly_do']}")
    print(f"-> {RA.name}")


if __name__ == "__main__":
    main()
