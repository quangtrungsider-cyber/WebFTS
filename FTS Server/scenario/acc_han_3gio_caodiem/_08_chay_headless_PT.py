"""
Buoc 5 -- Chay 3 kich ban qua BlueSky headless, kiem tra toc do va quy dao
hop ly. Khong tin vao lich: phai do trong mo phong chay that.

Kiem tra:
  - Moi tau bay deu duoc tao ra va chay duoc
  - Toc do mat dat mo phong so voi toc do THAT trong du lieu nguon
  - Khong co mau vuot 700 kt (dan hieu nap GS vao o CAS)
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FTS = HERE.parent.parent
DS = json.loads((HERE / "danh_muc_kich_ban_PT.json").read_text(encoding="utf-8"))
OUT = HERE / "kqua_headless_PT.json"


def chay(ten_scn: str, t_end: float, dt_log: float = 5.0):
    os.chdir(FTS)
    if str(FTS) not in sys.path:
        sys.path.insert(0, str(FTS))
    import bluesky as bs

    bs.init(mode="sim", detached=True)
    bs.stack.stack(f"IC acc_han_3gio_caodiem/{ten_scn[:-4]}")
    bs.sim.op()

    gs_mau = []
    cas_max = gs_max = 0.0
    thay = set()
    n_step = 0
    moc = 0.0
    while bs.sim.simt < t_end:
        bs.sim.step()
        n_step += 1
        if bs.sim.simt >= moc:
            for i, acid in enumerate(bs.traf.id):
                thay.add(acid)
                gs = float(bs.traf.gs[i]) / 0.514444
                cas = float(bs.traf.cas[i]) / 0.514444
                gs_max = max(gs_max, gs)
                cas_max = max(cas_max, cas)
                gs_mau.append(gs)
            moc += dt_log
    gs_mau.sort()
    n = len(gs_mau)
    return {
        "tep": ten_scn,
        "so_step": n_step,
        "so_tau_bay_xuat_hien": len(thay),
        "gs_trung_vi_kt": round(gs_mau[n // 2], 1) if n else 0.0,
        "gs_p95_kt": round(gs_mau[int(n * 0.95)], 1) if n else 0.0,
        "gs_max_kt": round(gs_max, 1),
        "cas_max_kt": round(cas_max, 1),
        "so_mau_vuot_700kt": sum(1 for g in gs_mau if g > 700.0),
        "tong_mau": n,
    }


def main():
    kq = []
    for d in DS:
        print(f"Dang chay {d['tep']} (den t={d['thoi_luong_s']:.0f}s) ...", flush=True)
        r = chay(d["tep"], d["thoi_luong_s"])
        r["so_tau_bay_trong_kich_ban"] = d["so_tau_bay"]
        r["gio_utc"] = d["gio_utc"]
        kq.append(r)
        print(f"  {r['so_tau_bay_xuat_hien']}/{d['so_tau_bay']} tau bay | "
              f"GS trung vi {r['gs_trung_vi_kt']} kt, p95 {r['gs_p95_kt']} kt, "
              f"max {r['gs_max_kt']} kt | vuot 700kt: {r['so_mau_vuot_700kt']}/{r['tong_mau']}",
              flush=True)
    json.dump(kq, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"\nDa ghi {OUT}")


if __name__ == "__main__":
    main()
