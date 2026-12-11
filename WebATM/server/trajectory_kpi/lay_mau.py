"""Lấy mẫu lại quỹ đạo trên lưới thời gian chung trong một cửa sổ."""
from __future__ import annotations

import math

import numpy as np

LAT0 = 16.0
XY_KM = (111.32 * math.cos(math.radians(LAT0)), 110.57)
NM_KM = 1.852


def xy_km(lon, lat):
    return (np.asarray(lon, float) - 106.0) * XY_KM[0], (np.asarray(lat, float) - LAT0) * XY_KM[1]


def lay_mau_cot(z: dict, w0: float, w1: float, buoc: float = 10.0, ids_chon=None,
                lam_tron_fl_bay_bang: bool = True, nguong_bay_bang_fpm: float = 300.0) -> dict:
    """
    z: dict npz (offset, id_chang, t, lat, lon, fl, gs_kt, pha) của một cột kịch bản.
    Trả về bộ mẫu: mảng phẳng của mọi mẫu trong [w0, w1] ở các mốc w0 + k*buoc:
      fid (chỉ số chuyến), step (k), lat, lon, x, y (km), fl_tho (FL nội suy gốc), fl (FL đã làm tròn khi bay bằng),
      gs (kt), hdg (độ), vs (ft/min, sai phân ±30 s), pha
    và ids (danh sách id_chang theo fid), n_step.
    """
    ids = [str(i) for i in z["id_chang"]]
    off = z["offset"]
    n_step = int(math.floor((w1 - w0) / buoc)) + 1
    cols = {k: [] for k in ("fid", "step", "lat", "lon", "fl", "gs", "pha")}
    for k, i in enumerate(ids):
        if ids_chon is not None and i not in ids_chon:
            continue
        a, b = off[k], off[k + 1]
        t = z["t"][a:b]
        if len(t) < 2 or t[-1] < w0 or t[0] > w1:
            continue
        k0 = int(math.ceil((max(t[0], w0) - w0) / buoc))
        k1 = int(math.floor((min(t[-1], w1) - w0) / buoc))
        if k1 < k0:
            continue
        g = w0 + np.arange(k0, k1 + 1) * buoc
        cols["fid"].append(np.full(len(g), k, np.int32))
        cols["step"].append(np.arange(k0, k1 + 1, dtype=np.int32))
        cols["lat"].append(np.interp(g, t, z["lat"][a:b]))
        cols["lon"].append(np.interp(g, t, z["lon"][a:b]))
        cols["fl"].append(np.interp(g, t, z["fl"][a:b].astype(float)))
        gs = z["gs_kt"][a:b].astype(float)
        if np.isnan(gs).any():
            ok = ~np.isnan(gs)
            gs = np.interp(np.arange(len(gs)), np.flatnonzero(ok), gs[ok]) if ok.any() else np.full(len(gs), 400.0)
        cols["gs"].append(np.interp(g, t, gs))
        # pha: lấy pha của mẫu gốc đứng ngay trước mốc
        idx = np.clip(np.searchsorted(t, g, side="right") - 1, 0, len(t) - 1)
        cols["pha"].append(z["pha"][a:b][idx].astype(np.int8))
    if not cols["fid"]:
        raise ValueError("không có mẫu nào trong cửa sổ")
    m = {k: np.concatenate(v) for k, v in cols.items()}
    m["fl_tho"] = m.pop("fl")
    m["x"], m["y"] = xy_km(m["lon"], m["lat"])
    # hướng và tốc độ đứng theo từng chuyến (mảng đã xếp theo fid rồi step)
    hdg = np.zeros(len(m["fid"])); vs = np.zeros(len(m["fid"]))
    bounds = np.flatnonzero(np.diff(m["fid"])) + 1
    for s, e in zip(np.concatenate([[0], bounds]), np.concatenate([bounds, [len(m["fid"])]])):
        if e - s < 2:
            continue
        dx = np.diff(m["x"][s:e]); dy = np.diff(m["y"][s:e])
        h = np.degrees(np.arctan2(dx, dy)) % 360
        hdg[s:e] = np.concatenate([h, h[-1:]])
        # tốc độ đứng: sai phân trung tâm ±30 s (loại nhiễu bậc 100 ft của FL nguyên)
        kk = max(1, int(round(30.0 / buoc)))
        f = m["fl_tho"][s:e]
        ip = np.minimum(np.arange(e - s) + kk, e - s - 1); im = np.maximum(np.arange(e - s) - kk, 0)
        vs[s:e] = (f[ip] - f[im]) * 100.0 / np.maximum((ip - im) * buoc, buoc) * 60.0
    m["hdg"], m["vs"] = hdg, vs
    # fl: mẫu bay bằng (|vs| <= nguong_bay_bang_fpm) làm tròn về mực bay gần nhất (bội 1000 ft) để khử nhiễu
    # độ cao ADS-B (hai tàu ở FL330/FL340 thường báo chênh 900-990 ft); mẫu đang đổi cao giữ nguyên. fl_tho = giá trị gốc.
    bay_bang = np.abs(vs) <= nguong_bay_bang_fpm
    m["fl"] = np.where(bay_bang & lam_tron_fl_bay_bang, np.round(m["fl_tho"] / 10.0) * 10.0, m["fl_tho"])
    m["ids"], m["n_step"], m["buoc"], m["w0"] = ids, n_step, buoc, w0
    return m
