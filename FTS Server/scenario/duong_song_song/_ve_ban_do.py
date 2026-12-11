"""Vẽ bản đồ ba cột B0 / B0' / S1 của cửa sổ cao điểm -> out/kich_ban_0630_0830Z/ban_do_B0_B0p_S1.png"""
import csv, importlib.util
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = Path(__file__).resolve().parent; KB = HERE / "out/kich_ban_0630_0830Z"
spec = importlib.util.spec_from_file_location("m", HERE / "_02_sinh_quy_dao.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
dm = m.nap_duong_moi(); q12 = m.nap_q1_q2()
rows = {r["id_chang"]: r for r in csv.DictReader(open(KB / "chuyen_truc.csv", encoding="utf-8"))}
def load(n):
    with np.load(KB / f"{n}.npz") as z: return {k: z[k] for k in z.files}
cols = {n: load(n) for n in ("B0", "B0p", "S1")}
fig, axs = plt.subplots(1, 3, figsize=(18, 13), sharex=True, sharey=True)
mau = {"Q16": "#d62728", "Q21": "#1f77b4", "Q17": "#2ca02c", "Q20": "#9467bd", "Q1": "#555", "Q2": "#999"}
for ax, (n, z) in zip(axs, cols.items()):
    for k, i in enumerate(z["id_chang"]):
        a, b = z["offset"][k], z["offset"][k + 1]
        if i not in rows:
            ax.plot(z["lon"][a:b], z["lat"][a:b], color="#cccccc", lw=0.3, zorder=1); continue
        r = rows[i]; c = mau[r["duong_S1"]] if n == "S1" else ("#e377c2" if r["huong"] == "B->N" else "#17becf")
        ax.plot(z["lon"][a:b], z["lat"][a:b], color=c, lw=0.8, alpha=0.85, zorder=3)
    for d in list(q12.values()) + (list(dm.values()) if n == "S1" else []):
        ax.plot(d.lon, d.lat, "--", color=mau[d.ma], lw=1.4, zorder=2, label=d.ma)
    ax.set_title({"B0": "B0 – ADS-B thật", "B0p": "B0' – nối lại trên Q1 (hồng, B→N) / Q2 (lam, N→B)", "S1": "S1 – Q16 đỏ | Q21 lam | Q17 lục | Q20 tím"}[n])
    ax.set_xlim(102, 112); ax.set_ylim(8, 24); ax.grid(alpha=0.3); ax.set_aspect(1 / np.cos(np.radians(16)))
axs[2].legend(loc="lower left", fontsize=8)
fig.suptitle(f"Cửa sổ 05/06/2026 06:30–08:30Z: {len(rows)} chuyến trục (màu) + {len(cols['B0']['id_chang']) - len(rows)} chuyến nền (xám)")
fig.tight_layout(); fig.savefig(KB / "ban_do_B0_B0p_S1.png", dpi=110); print("saved", KB / "ban_do_B0_B0p_S1.png")
