"""Phát hiện xung đột tiềm ẩn theo cặp trên bộ mẫu đã lấy lại (lưới thời gian chung)."""
from __future__ import annotations

from collections import defaultdict

import numpy as np

from .lay_mau import NM_KM


def phat_hien_xung_dot(m: dict, d_nm: float = 5.0, dz_fl: float = 10.0, fl_toi_thieu: float = 10.0,
                       nhom_a=None, nhom_b=None, chi_pha=None, gop_toi_da_buoc: int = 2, fl_key: str = "fl") -> list[dict]:
    """
    Trả về danh sách sự kiện: cặp chuyến có khoảng cách ngang < d_nm NM và chênh cao < dz_fl (x100 ft)
    tại cùng mốc thời gian, các mốc liên tiếp (cách nhau <= gop_toi_da_buoc) gộp thành một sự kiện.
    nhom_a / nhom_b: tập fid; nếu cho, chỉ xét cặp (a thuộc nhóm A, b thuộc nhóm B).
    chi_pha: chỉ xét mẫu có mã pha này (ví dụ 3 = ENROUTE_NEW).
    fl_key: "fl" (mặc định, FL làm tròn khi bay bằng) hoặc "fl_tho" (giá trị gốc, đếm chặt theo đúng ngưỡng 1000 ft).
    Phân loại tại thời điểm gần nhất: cung_chieu (|Δhdg| < 45°), nguoc_chieu (> 135°), cat_nhau; cờ dang_doi_cao
    nếu một trong hai |vs| > 300 ft/min; cờ ca_hai_tren_FL200, ca_hai_duoi_FL100.
    """
    FL = m[fl_key]  # "fl" = đã làm tròn khi bay bằng; "fl_tho" = giá trị ADS-B nội suy gốc
    sel = FL >= fl_toi_thieu
    if chi_pha is not None:
        sel &= m["pha"] == chi_pha
    if nhom_a is not None or nhom_b is not None:
        A = np.isin(m["fid"], list(nhom_a)) if nhom_a is not None else np.ones(len(sel), bool)
        B = np.isin(m["fid"], list(nhom_b)) if nhom_b is not None else np.ones(len(sel), bool)
        sel &= A | B
    idx = np.flatnonzero(sel)
    order = idx[np.argsort(m["step"][idx], kind="stable")]
    steps = m["step"][order]
    cuts = np.flatnonzero(np.diff(steps)) + 1
    d_km = d_nm * NM_KM
    cap = defaultdict(list)  # (fa, fb) -> list of (step, d_nm, dz, i_a, i_b)
    for s, e in zip(np.concatenate([[0], cuts]), np.concatenate([cuts, [len(order)]])):
        ii = order[s:e]
        if len(ii) < 2:
            continue
        x, y, fl, f = m["x"][ii], m["y"][ii], FL[ii], m["fid"][ii]
        dx = x[:, None] - x[None, :]; dy = y[:, None] - y[None, :]
        d = np.hypot(dx, dy)
        dz = np.abs(fl[:, None] - fl[None, :])
        hit = (d < d_km) & (dz < dz_fl)
        hit[np.tril_indices(len(ii))] = False
        if nhom_a is not None or nhom_b is not None:
            inA = np.isin(f, list(nhom_a)) if nhom_a is not None else np.ones(len(ii), bool)
            inB = np.isin(f, list(nhom_b)) if nhom_b is not None else np.ones(len(ii), bool)
            hit &= (inA[:, None] & inB[None, :]) | (inB[:, None] & inA[None, :])
        for a, b in zip(*np.nonzero(hit)):
            fa, fb = int(f[a]), int(f[b])
            if fa == fb:
                continue
            key = (fa, fb) if fa < fb else (fb, fa)
            ia, ib = (ii[a], ii[b]) if fa < fb else (ii[b], ii[a])
            cap[key].append((int(steps[s]), float(d[a, b]) / NM_KM, float(dz[a, b]), int(ia), int(ib)))
    events = []
    for (fa, fb), L in cap.items():
        L.sort()
        chunks, cur = [], [L[0]]
        for r in L[1:]:
            if r[0] - cur[-1][0] <= gop_toi_da_buoc:
                cur.append(r)
            else:
                chunks.append(cur); cur = [r]
        chunks.append(cur)
        for c in chunks:
            k = min(range(len(c)), key=lambda j: c[j][1])
            st, dmin, dz, ia, ib = c[k]
            dh = abs((m["hdg"][ia] - m["hdg"][ib] + 180) % 360 - 180)
            loai = "cung_chieu" if dh < 45 else ("nguoc_chieu" if dh > 135 else "cat_nhau")
            events.append({
                "id_a": m["ids"][fa], "id_b": m["ids"][fb],
                "t_bat_dau_s": m["w0"] + c[0][0] * m["buoc"], "t_ket_thuc_s": m["w0"] + c[-1][0] * m["buoc"],
                "thoi_luong_s": (c[-1][0] - c[0][0] + 1) * m["buoc"],
                "d_min_nm": round(dmin, 2), "dz_tai_min_ft": round(dz * 100), "fl_a": round(float(FL[ia])), "fl_b": round(float(FL[ib])), "dz_tho_ft": round(abs(float(m["fl_tho"][ia] - m["fl_tho"][ib])) * 100),
                "lat": round(float(m["lat"][ia]), 4), "lon": round(float(m["lon"][ia]), 4),
                "loai": loai, "dang_doi_cao": bool(abs(m["vs"][ia]) > 300 or abs(m["vs"][ib]) > 300),
                "ca_hai_tren_FL200": bool(FL[ia] >= 200 and FL[ib] >= 200),
                "ca_hai_duoi_FL100": bool(FL[ia] < 100 and FL[ib] < 100),
                "pha_a": int(m["pha"][ia]), "pha_b": int(m["pha"][ib]),
            })
    events.sort(key=lambda e: (e["t_bat_dau_s"], e["id_a"], e["id_b"]))
    return events


def tom_tat_xung_dot(events: list[dict]) -> dict:
    def dem(es):
        return {
            "so_su_kien": len(es),
            "theo_loai": {k: sum(1 for e in es if e["loai"] == k) for k in ("cung_chieu", "nguoc_chieu", "cat_nhau")},
            "dang_doi_cao": sum(1 for e in es if e["dang_doi_cao"]),
            "d_min_nm": min((e["d_min_nm"] for e in es), default=None),
            "thoi_luong_trung_binh_s": round(sum(e["thoi_luong_s"] for e in es) / len(es), 1) if es else None,
        }
    return {
        "toan_tuyen": dem(events),
        "toan_tuyen_tru_ca_hai_duoi_FL100": dem([e for e in events if not e["ca_hai_duoi_FL100"]]),
        "duong_dai_FL200": dem([e for e in events if e["ca_hai_tren_FL200"]]),
    }
