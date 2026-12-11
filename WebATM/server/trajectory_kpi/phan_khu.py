"""Phân khu ACC: nạp polygon (+ dải mực bay) và thống kê chiếm dụng / lượt vào / độ phức tạp / tải."""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
from matplotlib.path import Path as MplPath

# Trọng số nhiệm vụ lấy từ FTS Server/data/atwi_task_index.json (baseEffortSec)
NHIEM_VU_ATWI = {"TRAFFIC_COUNT_MONITOR": 5.0, "HANDOFF_COORD": 15.0, "ALTITUDE_CHANGE": 10.0, "CONFLICT_CHECK": 8.0, "STCA_RESPONSE": 15.0}
HAN_IDS = {"HAN PK1": "VATM_000587", "HAN PK2": "VATM_000588", "HAN PK3": "VATM_000589", "HAN PK4": "VATM_000590"}
HCM_KEYS = {"HCM PK1": "HCM ACC Sector 1", "HCM PK2": "HCM ACC Sector 2", "HCM PK3": "HCM ACC Sector 3", "HCM PK6": "HCM ACC Sector 6", "HCM PK7": "HCM ACC Sector 7"}


def _dai_fl(name: str):
    m = re.search(r"<=FL(\d+)$", name)
    if m:
        return (0.0, float(m.group(1)))
    m = re.search(r"FL(\d+)-FL(\d+)$", name)
    if m:
        return (float(m.group(1)), float(m.group(2)))
    return (0.0, 999.0)


def nap_phan_khu(root: Path) -> dict[str, list[tuple[float, float, MplPath, str]]]:
    """-> tên phân khu -> danh sách (fl_lo, fl_hi, polygon, tên nguồn). HAN: mọi mực bay (polygon KMZ VATM);
    HCM: polygon ENR 2.1 đơn giản hoá kèm dải mực bay (vietnam_acc_sector_boundaries.geojson)."""
    out = {}
    g = json.load(open(root / "WebATM/static/data/vatm_kmz/vatm_acc_fir_sectors.geojson", encoding="utf-8"))
    by_id = {f["properties"]["id"]: f for f in g["features"]}
    for ten, fid in HAN_IDS.items():
        out[ten] = [(0.0, 999.0, MplPath(np.asarray(by_id[fid]["geometry"]["coordinates"][0])[:, :2]), fid)]
    g2 = json.load(open(root / "WebATM/static/data/vietnam_acc_sector_boundaries.geojson", encoding="utf-8"))
    for ten, key in HCM_KEYS.items():
        out[ten] = []
        for f in g2["features"]:
            nm = f["properties"]["name"]
            if nm.startswith(key) and f["geometry"]["type"] == "Polygon":
                lo, hi = _dai_fl(nm)
                out[ten].append((lo, hi, MplPath(np.asarray(f["geometry"]["coordinates"][0])[:, :2]), nm))
    return out


def trong_phan_khu(m: dict, dai) -> np.ndarray:
    pts = np.column_stack([m["lon"], m["lat"]])
    inside = np.zeros(len(pts), bool)
    for lo, hi, path, _ in dai:
        inside |= path.contains_points(pts) & (m["fl"] >= lo) & (m["fl"] <= hi)
    return inside


def thong_ke_phan_khu(m: dict, phan_khu: dict, xung_dot: list[dict], cua_so_tai_s: int = 900) -> dict:
    """Mỗi phân khu: PIAC (mọi mực / FL>=200), lượt vào, số chuyến, phút-tàu bay, % mẫu đang đổi cao,
    số lần bắt đầu đổi cao, xung đột định vị trong phân khu (bỏ cặp cả hai <FL100), và chỉ số tải: tổng giây
    nhiệm vụ ATWI trong cửa sổ 15 phút nặng nhất / trung bình."""
    buoc = m["buoc"]; n_step = m["n_step"]
    n_win = max(1, int(np.ceil(n_step * buoc / cua_so_tai_s)))
    kq = {}
    # xung đột định vị trong phân khu: bỏ cặp cả hai dưới FL100 (vùng tiếp cận, phân cách 3 NM, không thuộc ACC)
    xd_pos = np.array([[e["lon"], e["lat"], e["fl_a"], e["t_bat_dau_s"]] for e in xung_dot if not e["ca_hai_duoi_FL100"]]) if xung_dot else np.zeros((0, 4))
    for ten, dai in phan_khu.items():
        inside = trong_phan_khu(m, dai)
        ii = np.flatnonzero(inside)
        dong_thoi = np.bincount(m["step"][ii], minlength=n_step)
        dong_thoi_200 = np.bincount(m["step"][ii][m["fl"][ii] >= 200], minlength=n_step)
        # lượt vào và số lần bắt đầu đổi cao: duyệt từng chuyến
        vao = 0; co_mat_dau = 0; doi_cao = 0
        vao_theo_win = np.zeros(n_win); doicao_theo_win = np.zeros(n_win)
        chuyen = set()
        bounds = np.flatnonzero(np.diff(m["fid"])) + 1
        for s, e in zip(np.concatenate([[0], bounds]), np.concatenate([bounds, [len(m["fid"])]])):
            ins = inside[s:e]
            if not ins.any():
                continue
            chuyen.add(int(m["fid"][s]))
            st = m["step"][s:e]
            if ins[0]:
                co_mat_dau += 1
            ent = np.flatnonzero(ins[1:] & ~ins[:-1]) + 1
            vao += len(ent)
            for k in ent:
                vao_theo_win[min(int(st[k] * buoc // cua_so_tai_s), n_win - 1)] += 1
            trang_thai = np.sign(np.where(np.abs(m["vs"][s:e]) > 300, m["vs"][s:e], 0.0))
            bd = np.flatnonzero((trang_thai[1:] != 0) & (trang_thai[:-1] != trang_thai[1:]) & ins[1:]) + 1
            doi_cao += len(bd)
            for k in bd:
                doicao_theo_win[min(int(st[k] * buoc // cua_so_tai_s), n_win - 1)] += 1
        phut_theo_win = np.zeros(n_win)
        for st_ in m["step"][ii]:
            phut_theo_win[min(int(st_ * buoc // cua_so_tai_s), n_win - 1)] += buoc / 60.0
        # xung đột nằm trong phân khu (theo vị trí/mực của tàu a lúc gần nhất)
        xd_in = 0; xd_theo_win = np.zeros(n_win)
        if len(xd_pos):
            for lo, hi, path, _ in dai:
                mk = path.contains_points(xd_pos[:, :2]) & (xd_pos[:, 2] >= lo) & (xd_pos[:, 2] <= hi)
                xd_in += int(mk.sum())
                for t0 in xd_pos[mk, 3]:
                    xd_theo_win[min(int((t0 - m["w0"]) // cua_so_tai_s), n_win - 1)] += 1
        tai = (phut_theo_win * NHIEM_VU_ATWI["TRAFFIC_COUNT_MONITOR"] + vao_theo_win * 2 * NHIEM_VU_ATWI["HANDOFF_COORD"]
               + doicao_theo_win * NHIEM_VU_ATWI["ALTITUDE_CHANGE"] + xd_theo_win * (NHIEM_VU_ATWI["CONFLICT_CHECK"] + NHIEM_VU_ATWI["STCA_RESPONSE"]))
        kq[ten] = {
            "piac": int(dong_thoi.max()), "piac_FL200": int(dong_thoi_200.max()),
            "so_chuyen": len(chuyen), "luot_vao": vao, "co_mat_luc_dau": co_mat_dau,
            "luot_vao_moi_gio": round(vao / (n_step * buoc / 3600), 1),
            "phut_tau_bay": round(float(len(ii) * buoc / 60), 1),
            "ty_le_mau_doi_cao_pct": round(float((np.abs(m["vs"][ii]) > 300).mean() * 100), 1) if len(ii) else 0.0,
            "so_lan_bat_dau_doi_cao": doi_cao, "xung_dot_trong_phan_khu": xd_in,
            "tai_giay_nhiem_vu_max_15phut": round(float(tai.max())), "tai_giay_nhiem_vu_trung_binh_15phut": round(float(tai.mean())),
            "dong_thoi_theo_buoc_max_index": int(dong_thoi.argmax()),
        }
    kq["_cong_thuc_tai"] = ("giây nhiệm vụ mỗi cửa sổ 15 phút = phút-tàu bay×5 s + lượt vào×2×15 s + lần bắt đầu đổi cao×10 s + xung đột (không tính cặp cả hai <FL100)×(8+15) s; "
                            "trọng số baseEffortSec từ atwi_task_index.json; là chỉ số tương đối để so sánh ba cột (xem ty_so_so_voi_B0), không quy đổi ra % tải KSVKL.")
    return kq
