"""Trich duong lan + vi tri do VVLT tu so do AIP SUP 61/26 (trang 26-27).

Nguon : vv-esup-61-26-approvedbycaav.pdf (duong dan truyen qua tham so)
        - Trang 27: GROUND MOVEMENT CHART -- tim duong lan (net den w0.24),
          vien mat duong (xam 0.651), nhan B/B1-B12/B15, D16-D36.
        - Trang 26: PARKING/DOCKING CHART -- vi tri do 1-16 va 130-136.
Phep quy chieu: moi trang neo bang VACH DEN dac cua duong CHC 05R/23L
(hinh chu nhat det dai ~4000 m) voi 2 nguong cong bo lam diem khong che;
kiem chung bang vach "RWY U/S" cua 05L/23R (phai trung nguong thiet ke).

LUU Y bai hoc: KHONG dung nhan luoi toa do cua so do lam diem khong che --
tren trang 27 chung nam doc mot duong cheo (fit suy bien, truot vuong goc).

Dau ra (ghi thang vao dataset vietnam_kml_layout, ca normalized lan goc):
    taxiway_centerlines.geojson   tim duong lan (name = nhan gan nhat <60 m)
    taxiway_labels.geojson        nhan ten duong lan/vet lan
    gates.geojson                 vi tri do 1-16, 130-136 (diem tai nhan so do)
    pavement_edges.geojson        vien mat duong (du lieu, chua co layer ve)
Chay lai nhieu lan cho cung ket qua.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys

import numpy as np
import pymupdf

sys.stdout.reconfigure(encoding="utf-8")

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DS = os.path.join(REPO, "FTS Server", "data", "aerodrome_layout", "datasets", "vietnam_kml_layout")

THR = {"05R": (10.773858, 107.026167), "23L": (10.795081, 107.055781),
       "05L": (10.776786, 107.024019), "23R": (10.798008, 107.053633)}
LAT0, LON0 = 10.7844444, 107.0411111
M_LAT = 111132.92 - 559.82 * math.cos(2 * math.radians(LAT0))
M_LON = 111412.84 * math.cos(math.radians(LAT0)) - 93.5 * math.cos(3 * math.radians(LAT0))

NGUON = "AIP SUP 61/26 (CAAV phe duyet 12 NOV 2026)"


def enu(lat, lon):
    return ((lon - LON0) * M_LON, (lat - LAT0) * M_LAT)


class Transform:
    def __init__(self, page_pts, ll_pts):
        A, b = [], []
        for (x, y), (la, lo) in zip(page_pts, ll_pts):
            e, n = enu(la, lo)
            yy = -y
            A.append([x, -yy, 1, 0]); b.append(e)
            A.append([yy, x, 0, 1]); b.append(n)
        p, *_ = np.linalg.lstsq(np.array(A), np.array(b), rcond=None)
        self.a, self.b, self.tx, self.ty = p

    def ll(self, x, y):
        e = self.a * x - self.b * (-y) + self.tx
        n = self.b * x + self.a * (-y) + self.ty
        return (LAT0 + n / M_LAT, LON0 + e / M_LON)

    def lonlat(self, x, y):
        la, lo = self.ll(x, y)
        return [round(lo, 7), round(la, 7)]


def hav_m(a1, o1, a2, o2):
    return math.hypot((a2 - a1) * M_LAT, (o2 - o1) * M_LON)


def find_runway_bar(pg):
    """Vach den dac 05R/23L: rect det, dai nhat trong cac ung vien; tra ve
    ((xL,ym),(xR,ym)) va vach U/S ngay phia tren de kiem chung."""
    bars = []
    for d in pg.get_drawings():
        r = d["rect"]
        if r.width > 250 and r.height < 12:
            bars.append((r, d.get("type"), str(d.get("fill"))))
    solid = [b for b in bars if b[1] in ("f", "fs") and b[2].startswith("(0.0")]
    solid.sort(key=lambda b: -b[0].width)
    if not solid:
        raise RuntimeError("khong tim thay vach den duong CHC")
    r = solid[0][0]
    ym = (r.y0 + r.y1) / 2
    us = [b[0] for b in bars if b[1] == "s" and abs(b[0].width - r.width) < 15
          and b[0] is not r and abs(((b[0].y0+b[0].y1)/2) - ym) > 10]
    us_bar = min(us, key=lambda q: abs(((q.y0+q.y1)/2) - ym)) if us else None
    return (r.x0, ym), (r.x1, ym), us_bar


def chains_of(d, tol=0.05):
    out, cur = [], []
    for it in d["items"]:
        if it[0] == "l":
            pts = [it[1], it[2]]
        elif it[0] == "c":
            pts = [it[1], it[4]]
        else:
            continue
        if cur and (abs(cur[-1].x - pts[0].x) > tol or abs(cur[-1].y - pts[0].y) > tol):
            out.append(cur); cur = [pts[0]]
        elif not cur:
            cur = [pts[0]]
        cur.append(pts[1])
    if cur:
        out.append(cur)
    return out


def plen(ch):
    return sum(math.hypot(ch[i+1].x-ch[i].x, ch[i+1].y-ch[i].y) for i in range(len(ch)-1))


def straightness(ch):
    de = math.hypot(ch[-1].x - ch[0].x, ch[-1].y - ch[0].y)
    return de / max(plen(ch), 1e-9)


def axis_coords(la, lo):
    """(doc truc tu 05R [m], vuong goc: >0 ve phia TAY BAC) so voi tim 05R/23L."""
    e0, n0 = enu(*THR["05R"]); e1, n1 = enu(*THR["23L"])
    ux, uy = e1 - e0, n1 - n0
    L = math.hypot(ux, uy); ux, uy = ux / L, uy / L
    e, n = enu(la, lo)
    dx, dy = e - e0, n - n0
    along = dx * ux + dy * uy
    cross = -dx * uy + dy * ux          # >0 = trai huong 054 = tay bac
    return along, cross


def fc(feats):
    return {"type": "FeatureCollection", "features": feats}


def feat(geom, **props):
    return {"type": "Feature",
            "properties": {k: v for k, v in props.items() if v is not None},
            "geometry": geom}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sup_pdf")
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    doc = pymupdf.open(args.sup_pdf)

    # ================= TRANG 27: duong lan =================
    pg = doc[26]
    (xl, ym), (xr, _), us = find_runway_bar(pg)
    T = Transform([(xl, ym), (xr, ym)], [THR["05R"], THR["23L"]])
    scale = math.hypot(T.a, T.b)
    print(f"[p27] vach den x:[{xl:.1f},{xr:.1f}] y={ym:.1f} | {scale:.3f} m/pt")
    if us is not None:
        for nm, x in (("05L", us.x0), ("23R", us.x1)):
            la, lo = T.ll(x, (us.y0 + us.y1) / 2)
            d = hav_m(la, lo, *THR[nm])
            print(f"      kiem chung U/S {nm}: lech {d:.1f} m")
            assert d < 25, "vach U/S lech qua 25 m -- phep neo sai"

    cl, pav = [], []
    for d in pg.get_drawings():
        col = str(d.get("color")); w = round(d.get("width") or 0, 2)
        if d.get("type") != "s":
            continue
        if col == "(0.0, 0.0, 0.0)" and w == 0.24 and str(d.get("dashes")) == "[] 0":
            cl += chains_of(d)
        elif col.startswith("(0.6509") and w in (0.15, 0.24):
            pav += chains_of(d)

    def in_corridor(ch):
        la, lo = T.ll(sum(p.x for p in ch) / len(ch), sum(p.y for p in ch) / len(ch))
        along, cross = axis_coords(la, lo)
        return -1500 < along < 5500 and -2600 < cross < 900

    tim = []
    for ch in cl:
        L = plen(ch)
        if L < 3 or (L > 800 and straightness(ch) > 0.99):
            continue
        if not in_corridor(ch):
            continue
        # bo net gach hatch: ngan + thang tuyet doi + <=2 dinh
        if L < 12 and len(ch) <= 2:
            continue
        tim.append(ch)
    vien = [ch for ch in pav if plen(ch) > 15 and in_corridor(ch)]
    print(f"      tim duong lan: {len(tim)} chuoi | vien mat duong: {len(vien)} chuoi")

    # nhan duong lan trong hanh lang
    labels = []
    for w in pg.get_text("words"):
        if not re.fullmatch(r"[BD]|[BD]\d{1,2}", w[4]):
            continue
        cx, cy = (w[0] + w[2]) / 2, (w[1] + w[3]) / 2
        la, lo = T.ll(cx, cy)
        along, cross = axis_coords(la, lo)
        if not (-1500 < along < 5500 and -2600 < cross < 900):
            continue
        labels.append((w[4], lo, la))
    print(f"      nhan duong lan trong hanh lang: {len(labels)}")

    def nearest_label(ch):
        best, bd = None, 1e9
        for nm, lo, la in labels:
            for p in ch[:: max(1, len(ch) // 6)]:
                pla, plo = T.ll(p.x, p.y)
                d = hav_m(pla, plo, la, lo)
                if d < bd:
                    bd, best = d, nm
        return (best, bd) if bd < 60 else (None, bd)

    def geo_len(ch):
        pts = [T.ll(p.x, p.y) for p in ch]
        return sum(hav_m(*pts[i], *pts[i+1]) for i in range(len(pts)-1))

    f_cl, f_lb, f_pv = [], [], []
    for ch in tim:
        nm, d = nearest_label(ch)
        # ranh gioi/hang rao: rat dai va khong co nhan duong lan nao gan
        if nm is None and geo_len(ch) > 2500:
            continue
        f_cl.append(feat({"type": "LineString",
                          "coordinates": [T.lonlat(p.x, p.y) for p in ch]},
                         name=nm, type="taxiway_centerline",
                         nguon=f"{NGUON}, so do Ground Movement trang 27",
                         do_chinh_xac_m=5))
    for nm, lo, la in labels:
        f_lb.append(feat({"type": "Point", "coordinates": [round(lo, 7), round(la, 7)]},
                         name=nm, type="taxiway_label",
                         nguon=f"{NGUON}, trang 27"))
    for ch in vien:
        # bo net hatch vung thi cong: 2 dinh + thang tuyet doi
        if len(ch) <= 2 and straightness(ch) > 0.995:
            continue
        f_pv.append(feat({"type": "LineString",
                          "coordinates": [T.lonlat(p.x, p.y) for p in ch]},
                         type="pavement_edge",
                         nguon=f"{NGUON}, trang 27", do_chinh_xac_m=5))

    # ================= TRANG 26: vi tri do =================
    pg26 = doc[25]
    (xl2, ym2), (xr2, _), us2 = find_runway_bar(pg26)
    T2 = Transform([(xl2, ym2), (xr2, ym2)], [THR["05R"], THR["23L"]])
    print(f"[p26] vach den x:[{xl2:.1f},{xr2:.1f}] y={ym2:.1f} | {math.hypot(T2.a,T2.b):.3f} m/pt")
    if us2 is not None:
        la, lo = T2.ll(us2.x0, (us2.y0 + us2.y1) / 2)
        print(f"      kiem chung U/S 05L: lech {hav_m(la, lo, *THR['05L']):.1f} m")

    # doi chieu cheo p26<->p27 bang nhan D-series
    d26 = {}
    for w in pg26.get_text("words"):
        if re.fullmatch(r"D\d{2}", w[4]):
            la, lo = T2.ll((w[0] + w[2]) / 2, (w[1] + w[3]) / 2)
            along, cross = axis_coords(la, lo)
            if -1500 < along < 5500 and -2600 < cross < 900:
                d26.setdefault(w[4], (la, lo))
    d27 = {}
    for nm, lo, la in labels:
        if re.fullmatch(r"D\d{2}", nm):
            d27.setdefault(nm, (la, lo))
    chung = sorted(set(d26) & set(d27))
    dists = [hav_m(*d26[k], *d27[k]) for k in chung]
    if dists:
        dists.sort()
        print(f"      doi chieu {len(chung)} nhan D giua p26/p27: trung vi lech "
              f"{dists[len(dists)//2]:.1f} m, max {dists[-1]:.1f} m")

    f_gates = []
    seen = set()
    for w in pg26.get_text("words"):
        if not re.fullmatch(r"([1-9]|1[0-6]|13[0-6])", w[4]):
            continue
        cx, cy = (w[0] + w[2]) / 2, (w[1] + w[3]) / 2
        la, lo = T2.ll(cx, cy)
        along, cross = axis_coords(la, lo)
        # san do nam phia dong nam duong CHC (cross am), trong long khu nha ga
        if not (0 < along < 4200 and -2200 < cross < -150):
            continue
        key = (w[4], round(la, 5), round(lo, 5))
        if key in seen:
            continue
        seen.add(key)
        f_gates.append(feat({"type": "Point", "coordinates": [round(lo, 7), round(la, 7)]},
                            name=w[4], type="gate",
                            ghi_chu="Vi tri lay theo nhan so tren so do Parking/Docking -- "
                                    "chua phai toa do diem dung chinh xac",
                            can_xac_nhan=True,
                            nguon=f"{NGUON}, trang 26"))
    so_do = sorted({f["properties"]["name"] for f in f_gates},
                   key=lambda s: int(s))
    print(f"      vi tri do bat duoc: {len(f_gates)} diem -> {so_do}")

    # ================= ghi file =================
    if not args.apply:
        print("\n(thu nghiem -- them --apply de ghi vao dataset)")
        return

    norm = os.path.join(DS, "normalized", "airports", "VVLT")
    root = os.path.join(DS, "VVLT")
    outs = {
        os.path.join(norm, "taxiway_centerlines.geojson"): fc(f_cl),
        os.path.join(norm, "taxiway_labels.geojson"): fc(f_lb),
        os.path.join(norm, "gates.geojson"): fc(f_gates),
        os.path.join(norm, "pavement_edges.geojson"): fc(f_pv),
        os.path.join(root, "taxiways.geojson"): fc(f_cl),
        os.path.join(root, "labels.geojson"): fc(f_lb),
        os.path.join(root, "stands.geojson"): fc(f_gates),
    }
    for p, data in outs.items():
        with open(p, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
    print(f"\nDa ghi {len(outs)} file vao dataset vietnam_kml_layout/VVLT")


if __name__ == "__main__":
    main()
