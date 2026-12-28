"""Chay hai kich ban 48 chuyen qua Vatm-Engine headless va ghi vet bay cho ATWI.

San pham: `<TEN>.track.json` — {acid: [[t, lat, lon, alt_ft, cas_kt, hdg_deg,
gs_kt], ...]}, dung dinh dang `_atwi_tsn_lt_48chuyen.doc_track` (bo phan tich
chi doc 6 phan tu dau; `gs_kt` la phan tu thua, giu lai de kiem chung doc lap
cac phep do dung toc do mat dat).

    PYTHONUTF8=1 PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe \
        "FTS Server/scenario/_chay_headless_tsn_lt_48chuyen.py" --ra <thu_muc>

Buoc nay la phan "Tai lap" cua `BaoCao_ATWI_TSN_LongThanh_48chuyen.md`, truoc
day chi duoc mo ta bang loi. Chay xong thi dua hai tep track vao bo phan tich:

    _atwi_tsn_lt_48chuyen.py --track-vvts <...> --track-vvlt <...> --ra <...>


HAI THU CO Y KHONG LAM (neu lam se DOI CON SO ATWI)
---------------------------------------------------
  * KHONG them tau neo `SENTINEL`. Tau neo giu `ntraf` khong ve 0 nen mo phong
    chay het 6.200 s; nhung kich ban VVTS tu nhien ket thuc o 5.187,0 s khi
    chiec cuoi cung bi engine xoa, va `thoi_luong_giay` do quyet dinh SO CUA SO
    5 phut (18 thay vi 21) — tuc doi thang `atwi_trung_binh_phan_tram`.
  * KHONG thu don tau bang `DEL` nhu `thang11_atwi/_chay_headless_toan_quoc.py`.
    Thu don lam giam `ntraf`, ma `ntraf` CHINH LA so dem cua `SURV_SCAN` va
    `TRAFFIC_COUNT_MONITOR`. Hai kich ban nay chi dai ~1,5 gio va da co san 24
    lenh `DEL` tai moc ban giao nen tau khong bi dong lai.


BAY CUA ENGINE DA TRANH (HUONG_DAN_TAO_KICH_BAN.md muc 4.1 / 4.5)
-----------------------------------------------------------------
  * `IC Kich_ban_TSN-LT_NEW/<TEN>` — KHONG them tien to `scenario/`
    (`settings.cfg` da co `scenario_path = 'scenario'`; viet thua -> mo phong
    treo o thoi diem 0 VINH VIEN, khong bao loi gi).
  * `bs.sim.step()` duoc boc `try/except`: xoa chiec tau CUOI CUNG lam
    `bluesky/traffic/asas/statebased.py` vang `ValueError: zero-size array to
    reduction ...`, va ngoai le nem ra TU BEN TRONG `step()` nen kiem
    `len(bs.traf.id) == 0` o vong lay mau khong do duoc. O day ngoai le la
    KET THUC BINH THUONG duoc mong doi (xem ghi chu ve tau neo o tren): vet bay
    thu duoc toi thoi diem do van du va dung. Van ghi nguyen van traceback vao
    `.run.json` de nguoi doc phan biet duoc "het tau" voi mot loi that.
  * Chay headless rieng, KHONG trong tien trinh Flask (muc 4.5).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent          # FTS Server/scenario
FTS = HERE.parent                               # FTS Server

T_END_S = 6200.0        # moc trong "Tai lap" cua bao cao ATWI
DT_MAU_S = 1.0          # 1 mau/giay — dung nhip bao cao da ghi

KICH_BAN = [
    ("VVTS-48F-TS426", "vvts"),
    ("VVLT-48CHUYEN-LT754-23R23L", "vvlt"),
]


def chay(ten: str, ra: Path) -> dict:
    os.chdir(FTS)
    sys.path.insert(0, str(FTS))
    import bluesky as bs

    bs.init(mode="sim", detached=True)
    # `IC <duong dan trong scenario/>` — tien to `scenario/` da nam trong
    # `settings.cfg`, viet them se treo mo phong vinh vien (muc 4.1).
    bs.stack.stack(f"IC Kich_ban_TSN-LT_NEW/{ten}")
    bs.sim.op()
    print(f"  performance_model = {bs.settings.performance_model}", flush=True)
    print(f"  simdt             = {bs.sim.simdt} s", flush=True)

    vet: dict[str, list] = {}
    loi = None
    n_buoc = 0
    moc = 0.0
    t_batdau = time.perf_counter()
    simt = 0.0

    try:
        while bs.sim.simt < T_END_S:
            bs.sim.step()
            n_buoc += 1
            simt = float(bs.sim.simt)
            if simt < moc:
                continue
            moc += DT_MAU_S
            for i, acid in enumerate(bs.traf.id):
                vet.setdefault(acid, []).append((
                    round(simt, 1),
                    round(float(bs.traf.lat[i]), 6),
                    round(float(bs.traf.lon[i]), 6),
                    round(float(bs.traf.alt[i]) / 0.3048, 1),
                    round(float(bs.traf.cas[i]) / 0.514444, 1),
                    round(float(bs.traf.hdg[i]), 1),
                    round(float(bs.traf.gs[i]) / 0.514444, 1),
                ))
    except Exception:
        # Thuong la "het tau bay" chu khong phai loi — xem docstring.
        loi = traceback.format_exc()
        print("  NGOAI LE TRONG VONG MO PHONG (xem docstring):\n" + loi,
              flush=True)

    wall = time.perf_counter() - t_batdau
    t_max = max((d[0] for ds in vet.values() for d in ds), default=0.0)

    f = ra / f"{ten}.track.json"
    f.write_text(json.dumps(vet, ensure_ascii=False), encoding="utf-8")

    bc = {
        "kich_ban": ten,
        "t_end_yeu_cau_s": T_END_S,
        "t_max_thuc_te_s": round(t_max, 1),
        "dt_mau_s": DT_MAU_S,
        "so_tau_bay": len(vet),
        "so_buoc": n_buoc,
        "wall_s": round(wall, 1),
        "ty_le_mo_phong_tren_thuc": round(simt / wall, 2) if wall > 0 else None,
        "performance_model": str(bs.settings.performance_model),
        "ngoai_le": loi,
        "track": str(f),
    }
    (ra / f"{ten}.run.json").write_text(
        json.dumps(bc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"  -> {len(vet)} tau bay, t_max {t_max:.1f} s, "
          f"wall {wall / 60:.1f} ph, {f}", flush=True)
    return bc


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ra", required=True, help="thu muc ghi track + bao cao")
    ap.add_argument("--chi", choices=[k for _, k in KICH_BAN],
                    help="chi chay mot kich ban")
    a = ap.parse_args()

    ra = Path(a.ra).resolve()
    ra.mkdir(parents=True, exist_ok=True)
    for ten, khoa in KICH_BAN:
        if a.chi and a.chi != khoa:
            continue
        print(f"\n=== {ten} -> toi {T_END_S:.0f} s mo phong ===", flush=True)
        chay(ten, ra)


if __name__ == "__main__":
    main()
