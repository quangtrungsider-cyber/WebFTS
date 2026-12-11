"""Hiệu quả khai thác: chiều dài quỹ đạo, HFE, nhiên liệu theo bảng BADA PTF."""
from __future__ import annotations

import math
import re
from pathlib import Path

import numpy as np

from .lay_mau import NM_KM, xy_km


def chieu_dai_nm(lon, lat) -> float:
    x, y = xy_km(lon, lat)
    return float(np.sum(np.hypot(np.diff(x), np.diff(y)))) / NM_KM


def vong_tron_lon_nm(lat1, lon1, lat2, lon2) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * 3440.065 * math.asin(math.sqrt(a))


def hfe_chuyen(lon, lat, lat_dep, lon_dep, lat_arr, lon_arr) -> dict:
    """Hiệu quả quỹ đạo ngang: (chiều dài bay / vòng tròn lớn ADEP-ADES - 1)."""
    L = chieu_dai_nm(lon, lat); gc = vong_tron_lon_nm(lat_dep, lon_dep, lat_arr, lon_arr)
    return {"chieu_dai_nm": round(L, 1), "vong_tron_lon_nm": round(gc, 1), "them_nm": round(L - gc, 1), "hfe_pct": round((L / gc - 1) * 100, 2) if gc > 1 else None}


class BadaPTF:
    """Đọc bảng PTF của BADA 3 (FTS Server/bluesky/data/performance/bada): nhiên liệu kg/phút theo FL
    cho bay bằng (nominal), lấy độ cao và giảm độ cao; kèm bảng đồng nghĩa SYNONYM.NEW."""

    def __init__(self, bada_dir: Path):
        self.dir = Path(bada_dir)
        self.syn = {}
        for line in open(self.dir / "SYNONYM.NEW", encoding="latin1"):
            if not line.startswith("CD"):
                continue
            m = re.match(r"CD\s+[-*]\s+(\S+)\s+.*?\s([A-Z0-9]{1,6}_*)\s+[YN]\s+/", line)
            if m:
                self.syn[m.group(1)] = m.group(2)
        self.cache = {}
        self.khong_co = set()

    def _file(self, loai: str):
        for cand in (self.syn.get(loai), (loai + "______")[:6]):
            if cand and (self.dir / f"{cand}.PTF").exists():
                return self.dir / f"{cand}.PTF"
        return None

    def bang(self, loai: str):
        if loai in self.cache:
            return self.cache[loai]
        f = self._file(loai)
        if f is None:
            self.khong_co.add(loai); self.cache[loai] = None
            return None
        fl, cr, cl, de = [], [], [], []
        for line in open(f, encoding="latin1"):
            parts = line.split("|")
            if len(parts) != 4 or not parts[0].strip().isdigit():
                continue
            c = parts[1].split(); u = parts[2].split(); d = parts[3].split()
            if len(u) < 5 or len(d) < 3:
                continue
            fl.append(float(parts[0])); cr.append(float(c[2]) if len(c) >= 4 else np.nan)
            cl.append(float(u[4])); de.append(float(d[2]))
        bang = {"fl": np.array(fl), "cruise": np.array(cr), "climb": np.array(cl), "descent": np.array(de)}
        ok = ~np.isnan(bang["cruise"])
        bang["cruise_fl"], bang["cruise_v"] = bang["fl"][ok], bang["cruise"][ok]
        self.cache[loai] = bang
        return bang

    @staticmethod
    def toc_do_dung(t: np.ndarray, fl: np.ndarray, nua_cua_so_s: float = 30.0) -> np.ndarray:
        """ft/min bằng sai phân trung tâm ±nua_cua_so_s (nội suy theo thời gian), khử nhiễu bậc 100 ft của FL nguyên."""
        f = fl.astype(float)
        fp = np.interp(np.minimum(t + nua_cua_so_s, t[-1]), t, f); fm = np.interp(np.maximum(t - nua_cua_so_s, t[0]), t, f)
        dt = np.minimum(t + nua_cua_so_s, t[-1]) - np.maximum(t - nua_cua_so_s, t[0])
        return (fp - fm) * 100.0 / np.maximum(dt, 1.0) * 60.0

    def kg_phut(self, loai: str, fl: np.ndarray, vs: np.ndarray) -> np.ndarray | None:
        b = self.bang(loai)
        if b is None:
            return None
        cl = np.interp(fl, b["fl"], b["climb"]); de = np.interp(fl, b["fl"], b["descent"])
        cr = np.interp(fl, b["cruise_fl"], b["cruise_v"]) if len(b["cruise_fl"]) else cl
        return np.where(vs > 300, cl, np.where(vs < -300, de, cr))
