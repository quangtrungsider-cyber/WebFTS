"""Sinh nen man hinh dang nhap: mang duong hang khong FIR Viet Nam (SVG tinh).

Du lieu THAT tu WebATM/static/data/vatm_kmz/:
  - vatm_ats_routes.geojson        298 duong hang khong (net lien, mau xam sang)
  - vatm_acc_fir_sectors.geojson   31 phan khu ACC (net dut mo - nhu so do FIR)
  - vatm_significant_points.geojson  diem bao cao (chon loc ~20 ten quen thuoc)
Trang tri them 3 tau bay + nhan (callsign gia, chi de minh hoa nhu mockup).

Ra: WebATM/static/login_fir_bg.svg  (CSS cua trang dang nhap tham chieu truc tiep;
chay lai script nay la du de cap nhat nen).
"""
from __future__ import annotations

import json
import math
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
D = os.path.join(REPO, "WebATM", "static", "data", "vatm_kmz")
OUT = os.path.join(REPO, "WebATM", "static", "login_fir_bg.svg")

# Khung dia ly: toan FIR Ha Noi + HCM (dat + bien Dong)
LON0, LON1 = 100.0, 118.5
LAT0, LAT1 = 5.5, 24.5
W = 1800.0
MIDLAT = (LAT0 + LAT1) / 2
ASPECT = math.cos(math.radians(MIDLAT))
H = W * (LAT1 - LAT0) / ((LON1 - LON0) * ASPECT)


def xy(lon, lat):
    x = (lon - LON0) / (LON1 - LON0) * W
    y = (LAT1 - lat) / (LAT1 - LAT0) * H
    return round(x, 1), round(y, 1)


def path_of(coords):
    """Luoc bot diem qua day (duoi 2 px tren man hinh) de SVG nhe."""
    pts = [xy(c[0], c[1]) for c in coords]
    keep = [pts[0]]
    for p in pts[1:-1]:
        if abs(p[0] - keep[-1][0]) + abs(p[1] - keep[-1][1]) >= 2.0:
            keep.append(p)
    if len(pts) > 1:
        keep.append(pts[-1])
    return "M" + "L".join(f"{x:g},{y:g}" for x, y in keep)


def load(fn):
    with open(os.path.join(D, fn), encoding="utf-8") as f:
        return json.load(f)["features"]


# Diem bao cao chon loc de ghi ten (trai deu FIR, ten quen thuoc)
SHOW_NAMES = {
    "BIXEX", "MEPUS", "MOXEB", "SAPEN", "DOVIN", "PTH", "ELSAS", "XOBAV",
    "SARIP", "VEPKI", "ANHOA", "MIGUG", "LAOAG", "BUNTA", "DONXO", "PATMA",
    "SUDUN", "NAH", "CN", "DAN", "PCA", "TAMDA", "SAMAP", "ATGAS",
}

svg = []
svg.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {H:.0f}" '
           f'preserveAspectRatio="xMidYMid slice">')
svg.append(f'<rect width="{W:.0f}" height="{H:.0f}" fill="#0a1120"/>')

# 1. Phan khu ACC: net dut rat mo (nhu ranh phan khu tren so do FIR)
svg.append('<g stroke="#334a66" stroke-width="1" stroke-dasharray="7 6" fill="none" opacity="0.5">')
for f in load("vatm_acc_fir_sectors.geojson"):
    g = f["geometry"]
    rings = g["coordinates"] if g["type"] == "Polygon" else [r for p in g["coordinates"] for r in p]
    for ring in rings:
        svg.append(f'<path d="{path_of(ring)}Z"/>')
svg.append("</g>")

# 2. Duong hang khong: net manh, sang hon
svg.append('<g stroke="#44617f" stroke-width="1.1" fill="none" opacity="0.65">')
for f in load("vatm_ats_routes.geojson"):
    g = f["geometry"]
    lines = [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]
    for ln in lines:
        svg.append(f'<path d="{path_of(ln)}"/>')
svg.append("</g>")

# 3. Diem bao cao chon loc: tam giac + ten
pts_drawn = 0
svg.append('<g font-family="Segoe UI, Arial, sans-serif" font-size="15" fill="#8fa3bd">')
seen = set()
for f in load("vatm_significant_points.geojson"):
    nm = f["properties"].get("name", "")
    if nm not in SHOW_NAMES or nm in seen:
        continue
    seen.add(nm)
    lon, lat = f["geometry"]["coordinates"][:2]
    if not (LON0 < lon < LON1 and LAT0 < lat < LAT1):
        continue
    x, y = xy(lon, lat)
    svg.append(f'<path d="M{x},{y - 6}L{x + 5.5},{y + 4}L{x - 5.5},{y + 4}Z" '
               f'fill="none" stroke="#7d93ae" stroke-width="1.4"/>')
    svg.append(f'<text x="{x + 10}" y="{y + 5}" opacity="0.9">{nm}</text>')
    pts_drawn += 1
svg.append("</g>")

# 4. Tau bay trang tri (callsign minh hoa, giong phong cach mockup)
PLANE = ("m 0,-11 c 0.9,0 1.7,0.8 1.7,1.8 l 0,6.3 9.3,5.6 0,2.6 -9.3,-2.9 0,6 2.6,2 "
         "0,2 -4.3,-1.3 -4.3,1.3 0,-2 2.6,-2 0,-6 -9.3,2.9 0,-2.6 9.3,-5.6 0,-6.3 "
         "c 0,-1 0.8,-1.8 1.7,-1.8 z")
AC = [
    ("HVN214", "FL180 280K", 108.95, 14.6, 35),
    ("VJC352", "FL120 250K", 106.1, 9.9, 210),
    ("SIA651", "FL220",      110.9, 8.6, 50),
    ("HVN1546", "FL300 300K", 104.6, 20.6, 120),
]
svg.append('<g font-family="Segoe UI, Arial, sans-serif">')
for cs, lbl, lon, lat, hdg in AC:
    x, y = xy(lon, lat)
    svg.append(f'<g transform="translate({x},{y})">'
               f'<path d="{PLANE}" transform="rotate({hdg}) scale(1.05)" fill="#c6d4e4" opacity="0.95"/>'
               f'<text x="16" y="2" font-size="16" font-weight="600" fill="#dbe5f0">{cs}</text>'
               f'<text x="16" y="21" font-size="14" fill="#8fa3bd" font-family="Consolas, monospace">{lbl}</text>'
               f'</g>')
svg.append("</g>")
svg.append("</svg>")

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(svg))
print(f"Da sinh {os.path.relpath(OUT, REPO)}: {os.path.getsize(OUT) // 1024} KB, "
      f"{pts_drawn} diem bao cao, {len(AC)} tau bay trang tri, viewBox {W:.0f}x{H:.0f}")
