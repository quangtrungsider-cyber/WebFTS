"""
Bước 4c -- So kết quả chạy engine headless (scn/*.engine.json, *.track.json) với Bước 3.

1. Độ trung thực tái hiện: vị trí engine (MOVE 10 s) so với npz nội suy -- lệch ngang lớn nhất / trung vị (NM).
2. Vi phạm phân cách do engine phát hiện (STATEBASED, 5 NM / 1000 ft, lospairs) trong 07:00-08:00Z
   so với sự kiện xung đột của Bước 3 trong cùng khung: số cặp, phần giao, và hiệu S1 − B0'.
Ghi scn/so_sanh_engine.json.
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
KB = HERE / "out" / "kich_ban_0630_0830Z"; SCN = HERE / "scn"
COT = {"B0": "DSS-B0-0700-0800Z", "B0p": "DSS-B0P-0700-0800Z", "S1": "DSS-S1-0700-0800Z"}
T0 = 111300.0; W = (111600.0, 115200.0)   # engine t=0 ứng 06:55Z; khung so sánh 07:00-08:00Z
R_NM = 3440.065


def hav(a1, o1, a2, o2):
    p1, p2 = np.radians(a1), np.radians(a2); dl = np.radians(np.asarray(o2) - np.asarray(o1))
    x = np.sin((p2 - p1) / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return 2 * R_NM * np.arcsin(np.sqrt(np.clip(x, 0, 1)))


def main():
    kq = {}
    for cot, ten in COT.items():
        eng = json.load(open(SCN / f"{ten}.engine.json", encoding="utf-8"))
        track = json.load(open(SCN / f"{ten}.track.json", encoding="utf-8"))
        with np.load(KB / f"{cot}.npz", allow_pickle=False) as zz:
            z = {k: zz[k] for k in zz.files}
        ids = [str(i) for i in z["id_chang"]]
        # 1) trung thực: acid -> id_chang (callsign đầu tiên trùng; acid có hậu tố X bỏ qua)
        cs_to_k = {}
        for k, i in enumerate(ids):
            cs_to_k.setdefault(i.split("-")[0], k)
        lech = []
        for acid, pts in track.items():
            if "X" in acid[len(acid.rstrip("0123456789X")):] or acid not in cs_to_k:
                continue
            k = cs_to_k[acid]; a, b = z["offset"][k], z["offset"][k + 1]; t = z["t"][a:b].astype(float)
            P = np.array(pts); te = P[:, 0] + T0
            ok = (te >= t[0]) & (te <= t[-1]) & (P[:, 3] > 10)
            if ok.sum() < 3:
                continue
            la = np.interp(te[ok], t, z["lat"][a:b]); lo = np.interp(te[ok], t, z["lon"][a:b])
            lech.append(hav(P[ok, 1], P[ok, 2], la, lo))
        L = np.concatenate(lech) if lech else np.array([0.0])
        # 2) LoS engine trong khung vs sự kiện Bước 3
        los = {frozenset(e["cap"]) for e in eng["los"] if W[0] <= e["t"] + T0 <= W[1]}
        ev = [e for e in csv.DictReader(open(KB / "kpi" / f"xung_dot_{cot}.csv", encoding="utf-8")) if W[0] <= float(e["t_bat_dau_s"]) <= W[1]]
        b3 = {frozenset((e["id_a"].split("-")[0], e["id_b"].split("-")[0])) for e in ev}
        b3_fl200 = {frozenset((e["id_a"].split("-")[0], e["id_b"].split("-")[0])) for e in ev if e["ca_hai_tren_FL200"] == "True"}
        kq[cot] = {
            "so_tau_engine": eng["so_tau_co_track"],
            "trung_thuc_vi_tri_nm": {"so_mau": int(len(L)), "trung_vi": round(float(np.median(L)), 3), "p95": round(float(np.percentile(L, 95)), 3), "max": round(float(L.max()), 3)},
            "los_engine_cap_0700_0800": len(los), "xung_dot_buoc3_cap_0700_0800": len(b3),
            "giao": len(los & b3), "chi_engine": sorted(["-".join(sorted(p)) for p in (los - b3)])[:40], "chi_buoc3": sorted(["-".join(sorted(p)) for p in (b3 - los)])[:40],
            "xung_dot_buoc3_cap_FL200": len(b3_fl200), "los_engine_trung_cap_FL200": len(los & b3_fl200),
            "_los": sorted(["-".join(sorted(p)) for p in los]),
        }
        print(f"[{cot}] engine {eng['so_tau_co_track']} tàu; lệch vị trí trung vị {kq[cot]['trung_thuc_vi_tri_nm']['trung_vi']} NM, max {kq[cot]['trung_thuc_vi_tri_nm']['max']} NM; "
              f"LoS engine {len(los)} cặp / Bước 3 {len(b3)} cặp, giao {len(los & b3)}; chỉ engine {len(los - b3)}, chỉ Bước 3 {len(b3 - los)}")
    for a, b in (("B0p", "B0"), ("S1", "B0"), ("S1", "B0p")):
        A, B = set(kq[a]["_los"]), set(kq[b]["_los"])
        kq[f"{a}_tru_{b}"] = {"los_engine": kq[a]["los_engine_cap_0700_0800"] - kq[b]["los_engine_cap_0700_0800"], "buoc3": kq[a]["xung_dot_buoc3_cap_0700_0800"] - kq[b]["xung_dot_buoc3_cap_0700_0800"],
                             "cap_moi_theo_engine": sorted(A - B), "cap_mat_theo_engine": sorted(B - A)}
        print(f"{a}−{b}: engine {kq[f'{a}_tru_{b}']['los_engine']:+d} cặp, Bước 3 {kq[f'{a}_tru_{b}']['buoc3']:+d} cặp; cặp mới theo engine: {sorted(A - B)}")
    for c in COT:
        kq[c].pop("_los")
    json.dump(kq, open(SCN / "so_sanh_engine.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
