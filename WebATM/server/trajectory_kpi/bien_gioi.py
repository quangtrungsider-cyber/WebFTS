"""Khoảng cách tới biên giới quốc gia (GeoJSON trích từ Natural Earth 1:10m)."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from shapely.geometry import LineString, MultiPolygon, Point, Polygon
from shapely.ops import unary_union

from .lay_mau import LAT0, XY_KM, xy_km


class BienGioi:
    def __init__(self, geojson: Path, ma_nuoc=("LAO", "KHM")):
        g = json.load(open(geojson, encoding="utf-8"))
        polys = []
        self.nguon = None
        for f in g["features"]:
            if f["properties"].get("ADM0_A3") not in ma_nuoc:
                continue
            self.nguon = f["properties"].get("nguon")
            for poly in f["geometry"]["coordinates"]:
                ring = np.asarray(poly[0], float)
                x, y = xy_km(ring[:, 0], ring[:, 1])
                polys.append(Polygon(np.column_stack([x, y])))
        self.vung = unary_union(polys)
        self.bien = self.vung.boundary

    def khoang_cach_km(self, lon, lat) -> np.ndarray:
        """Khoảng cách (km) từ từng điểm tới biên giới; âm nếu điểm nằm trong lãnh thổ nước đó."""
        x, y = xy_km(lon, lat)
        out = np.empty(len(x))
        for i in range(len(x)):
            p = Point(x[i], y[i]); d = self.bien.distance(p)
            out[i] = -d if self.vung.contains(p) else d
        return out

    def khoang_cach_duong_km(self, lon, lat, buoc_km: float = 1.0) -> tuple[float, tuple[float, float]]:
        """Khoảng cách nhỏ nhất từ một đường gấp khúc (làm dày mỗi buoc_km) tới biên giới và điểm gần nhất."""
        x, y = xy_km(lon, lat)
        line = LineString(np.column_stack([x, y]))
        n = max(2, int(line.length / buoc_km))
        pts = [line.interpolate(k / (n - 1), normalized=True) for k in range(n)]
        d = np.array([(-self.bien.distance(p) if self.vung.contains(p) else self.bien.distance(p)) for p in pts])
        k = int(np.argmin(d))
        lon_k = pts[k].x / XY_KM[0] + 106.0
        lat_k = pts[k].y / XY_KM[1] + LAT0
        return float(d[k]), (float(lon_k), float(lat_k))
