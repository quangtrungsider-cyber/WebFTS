"""Chay kich ban toan quoc qua Vatm-Engine headless va ghi vet bay + phep do.

    PYTHONUTF8=1 PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe \
        "FTS Server/scenario/thang11_atwi/_chay_headless_toan_quoc.py" \
        --ten TOANQUOC-PEAK-20261129 --cdmethod STATEBASED

San pham:
  `<TEN>[.<hau_to>].track.json`  {acid: [(t, lat, lon, alt_ft, gs_kt, hdg_deg)]}
                                 — dung dinh dang `tinh_atwi_moi_co_so.nap_vet_bay`
  `<TEN>[.<hau_to>].run.json`    toan bo phep do (khong gõ tay con nao)

Theo mau `FTS Server/scenario/sector_kpi_hcm_s1_s5/_run_headless.py`.


DO DUOC NHUNG GI
----------------
  * so tau bay dong thoi theo thoi gian (dinh that, p95, trung vi)
  * wall-clock, ty le gio mo phong / thoi gian thuc — ca TOAN CUOC lan
    THEO TUNG DOAN (de ra duoc duong cong ty_le theo N tren giao thong THAT,
    khong phai tren kich ban tong hop cua `_capacity_probe`)
  * RAM dinh (PeakWorkingSetSize qua Win32 — `psutil` khong co trong `.venv`)
  * cap xung dot engine bao (`bs.traf.cd.confpairs`) -> de DOI CHUNG voi CPA
    do bo tinh ATWI tu tinh. Chi co y nghia khi `--cdmethod STATEBASED`.
  * tau bay bi xoa som / dung yen / toc do phi ly -> cho buoc audit


BAY CUA ENGINE DA TRANH (HUONG_DAN_TAO_KICH_BAN.md muc 4.1 / 4.5)
-----------------------------------------------------------------
  * `IC thang11_atwi/<TEN>` — TUYET DOI khong them tien to `scenario/`
    (`settings.cfg` da co `scenario_path = 'scenario'`; viet thua -> mo phong
    treo o thoi diem 0 VINH VIEN, khong bao loi gi).
  * `bs.sim.step()` duoc boc `try/except`: xoa chiec tau CUOI CUNG lam
    `statebased.py` vang `ValueError: zero-size array to reduction ...`, va
    ngoai le nem ra TU BEN TRONG `step()` nen kiem `len(bs.traf.id) == 0` o
    vong lay mau khong do duoc. Kich ban da co tau neo `SENTINEL` de `ntraf`
    khong bao gio ve 0, nhung van bat de ghi NGUYEN VAN traceback neu co.
  * Chay headless rieng, KHONG trong tien trinh Flask (muc 4.5).
  * Duong dan repo co dau tieng Viet -> `PYTHONUTF8=1`, khong nhung vao `-c`.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent          # FTS Server/scenario/thang11_atwi
FTS = HERE.parent.parent                        # FTS Server
NEO = "SENTINEL"                                # tau neo — LOAI khoi moi phep do
TUOI_TOI_THIEU_S = 60.0   # tau phai song it nhat ngan nay moi duoc thu don


def doc_ram():
    """(peak_working_set_MB, working_set_MB, peak_pagefile_MB) hoac None.

    Cung cach do voi `_capacity_probe/do_tran_engine.py`: `psutil` KHONG co
    trong `.venv` cua du an, con `tracemalloc` BO SOT buffer cua NumPy.
    """
    try:
        import ctypes
        import ctypes.wintypes as w

        class PMC(ctypes.Structure):
            _fields_ = [("cb", w.DWORD), ("PageFaultCount", w.DWORD),
                        ("PeakWorkingSetSize", ctypes.c_size_t),
                        ("WorkingSetSize", ctypes.c_size_t),
                        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                        ("PagefileUsage", ctypes.c_size_t),
                        ("PeakPagefileUsage", ctypes.c_size_t)]

        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        fn = k32.K32GetProcessMemoryInfo
        fn.argtypes = [w.HANDLE, ctypes.POINTER(PMC), w.DWORD]
        fn.restype = w.BOOL
        p = PMC()
        p.cb = ctypes.sizeof(PMC)
        if not fn(k32.GetCurrentProcess(), ctypes.byref(p), p.cb):
            return None
        return (p.PeakWorkingSetSize / 1048576.0, p.WorkingSetSize / 1048576.0,
                p.PeakPagefileUsage / 1048576.0)
    except Exception:
        return None


def ten_cd(bs) -> str:
    """Ten bo phat hien xung dot engine DANG dung (khong phai lua chon da yeu cau)."""
    cd = getattr(bs.traf, "cd", None)
    if cd is None:
        return "?"
    try:
        return str(cd.name())
    except Exception:
        return type(cd).__name__


def chay(ten: str, t_end: float, dt_log: float, cd: str, ngan_sach_s: float,
         dt_doan: float, ghi_vet: bool, thu_don: bool):
    import os
    os.chdir(FTS)
    sys.path.insert(0, str(FTS))
    import bluesky as bs

    t_imp = time.perf_counter()
    bs.init(mode="sim", detached=True)
    wall_init = time.perf_counter() - t_imp

    t0 = time.perf_counter()
    # `IC <ten>` — KHONG co tien to `scenario/` (bay muc 4.1).
    bs.stack.stack(f"IC thang11_atwi/{ten}")
    if cd != "SCN":                       # ghi de lua chon trong `.scn`
        bs.stack.stack(f"CDMETHOD {cd}")
    bs.sim.op()
    wall_nap = time.perf_counter() - t0

    print(f"  performance_model = {bs.settings.performance_model}", flush=True)
    print(f"  CDMETHOD          = {ten_cd(bs)}", flush=True)
    print(f"  simdt             = {bs.sim.simdt} s", flush=True)

    vet: dict[str, list] = {}
    dong_thoi: list[tuple[float, int]] = []     # (simt, ntraf khong tinh tau neo)
    doan: list[dict] = []                       # ty le theo tung doan gio mo phong
    cap_xd: dict[str, int] = {}                 # cap xung dot engine bao -> so lan
    cap_dinh = 0
    loi = None
    n_buoc = 0
    tung_thay: set[str] = set()
    tuoi: dict[str, float] = {}                 # acid -> simt lan dau thay
    da_thu_don: dict[str, dict] = {}            # acid -> {t_s, ly_do}

    t_batdau = time.perf_counter()
    moc_log = 0.0
    moc_doan = dt_doan
    wall_doan = t_batdau
    simt_doan = 0.0
    bi_cat = None

    try:
        while bs.sim.simt < t_end:
            bs.sim.step()
            n_buoc += 1
            simt = float(bs.sim.simt)

            # --- cap xung dot engine bao (chi co khi STATEBASED) -------------
            cd_obj = getattr(bs.traf, "cd", None)
            for pair in (getattr(cd_obj, "confpairs_unique", None) or ()):
                k = "|".join(sorted(pair))
                cap_xd[k] = cap_xd.get(k, 0) + 1
            n_now = len(getattr(cd_obj, "confpairs_unique", None) or ())
            cap_dinh = max(cap_dinh, n_now)

            if simt >= moc_log:
                # --- THU DON tau da hoan tat nhiem vu -----------------------
                # Engine (autopilot.py dong 182) CHI xoa tau o cuoi lo trinh khi
                # no con TREN 10 ft. Tau ha canh xong nam lai VINH VIEN o 0 ft /
                # 0 kt — day la sua doi CO Y cua du an cho kich ban lan (tau lan
                # het doan duoc cap van phai dung cho, khong duoc bien mat).
                # Voi kich ban ca ngay thi hau qua la tau do dong lai mai: do
                # duoc `ntraf` tang don dieu 49 -> 126 -> 216 -> 295 -> 369 qua
                # 5 gio dau, trong khi lich chi co ~111 tau thuc su dang bay.
                # Tau dong lai vua lam phinh so lieu ATWI (dem them tau o CTR
                # san bay) vua lam chi phi phat hien xung dot O(N^2) tang vot.
                #
                # Thu don bang `DEL <acid>` — viet GON, khong co tien to callsign
                # (bay muc 4.1: `<acid> DEL <acid>` lam stack bung thanh xoa cung
                # mot tau hai lan). Tau neo SENTINEL khong bao gio bi thu don nen
                # `ntraf` khong ve 0.
                if thu_don:
                    bo = []
                    for i, acid in enumerate(bs.traf.id):
                        if acid == NEO or simt - tuoi.get(acid, simt) < TUOI_TOI_THIEU_S:
                            continue
                        alt_ft = float(bs.traf.alt[i]) / 0.3048
                        gs_kt = float(bs.traf.gs[i]) / 0.514444
                        if alt_ft <= 10.0 and gs_kt < 5.0:
                            bo.append((acid, "ha_canh_va_dung_han"))
                        elif not bool(bs.traf.swlnav[i]):
                            # Het lo trinh ma engine khong xoa (vi du lo trinh
                            # mot waypoint) -> tau ma bay thang vo han.
                            bo.append((acid, "het_dan_duong_lnav_tat"))
                    for acid, ly_do in bo:
                        bs.stack.stack(f"DEL {acid}")
                        da_thu_don[acid] = {"t_s": round(simt, 1), "ly_do": ly_do}

                ids = bs.traf.id
                n = 0
                for i, acid in enumerate(ids):
                    if acid == NEO:
                        continue
                    n += 1
                    tuoi.setdefault(acid, simt)
                    tung_thay.add(acid)
                    if ghi_vet:
                        vet.setdefault(acid, []).append((
                            round(simt, 2),
                            round(float(bs.traf.lat[i]), 6),
                            round(float(bs.traf.lon[i]), 6),
                            round(float(bs.traf.alt[i]) / 0.3048, 1),
                            round(float(bs.traf.gs[i]) / 0.514444, 1),
                            round(float(bs.traf.hdg[i]), 1),
                        ))
                    else:
                        tung_thay.add(acid)
                dong_thoi.append((round(simt, 1), n))
                moc_log += dt_log

            if simt >= moc_doan:
                w = time.perf_counter()
                ds = simt - simt_doan
                dw = w - wall_doan
                doan.append({
                    "simt_s": round(simt, 1),
                    "ntraf": dong_thoi[-1][1] if dong_thoi else 0,
                    "wall_s": round(dw, 3),
                    "ty_le": round(ds / dw, 3) if dw > 0 else None,
                })
                simt_doan, wall_doan, moc_doan = simt, w, moc_doan + dt_doan
                el = w - t_batdau
                print(f"    simt {simt / 3600:6.2f} h · N={doan[-1]['ntraf']:4d} · "
                      f"doan {doan[-1]['ty_le']:8.2f}x · tich luy "
                      f"{simt / el:7.2f}x · wall {el / 60:6.1f} ph", flush=True)
                if el > ngan_sach_s:
                    bi_cat = (f"qua cham, da cat o {round(simt, 1)} giay mo phong "
                              f"(ngan sach {ngan_sach_s} s thoi gian thuc)")
                    break
    except Exception:
        loi = traceback.format_exc()
        print("NGOAI LE TRONG VONG MO PHONG:\n" + loi, flush=True)

    wall = time.perf_counter() - t_batdau
    simt_dat = float(bs.sim.simt)
    ns = [n for _, n in dong_thoi]
    ram = doc_ram()
    kq = {
        "ten_kich_ban": ten,
        "cdmethod_yeu_cau": cd,
        "cdmethod_engine": ten_cd(bs),
        "performance_model": bs.settings.performance_model,
        "simdt_s": float(bs.sim.simdt),
        "asas_dt_s": float(getattr(bs.settings, "asas_dt", 0) or 0),
        "t_end_yeu_cau_s": t_end,
        "dt_lay_mau_s": dt_log,
        "ghi_vet_bay": ghi_vet,
        "wall_init_s": round(wall_init, 3),
        "wall_nap_kich_ban_s": round(wall_nap, 3),
        "wall_mo_phong_s": round(wall, 2),
        "simt_dat_duoc_s": round(simt_dat, 1),
        "ty_le_thoi_gian_thuc": round(simt_dat / wall, 3) if wall > 0 else None,
        "so_buoc": n_buoc,
        "bi_cat": bi_cat,
        "ngoai_le_traceback": loi,
        "dong_thoi": {
            "dinh": max(ns) if ns else 0,
            "p99": round(statistics.quantiles(ns, n=100)[98], 1) if len(ns) > 2 else None,
            "p95": round(statistics.quantiles(ns, n=20)[18], 1) if len(ns) > 2 else None,
            "trung_vi": round(statistics.median(ns), 1) if ns else None,
            "so_mau": len(ns),
            "simt_tai_dinh_s": (dong_thoi[ns.index(max(ns))][0] if ns else None),
        },
        "so_tau_tung_xuat_hien": len(tung_thay),
        "thu_don": {
            "bat": thu_don,
            "tuoi_toi_thieu_s": TUOI_TOI_THIEU_S,
            "so_tau": len(da_thu_don),
            "theo_ly_do": {r: sum(1 for v in da_thu_don.values()
                                  if v["ly_do"] == r)
                           for r in ("ha_canh_va_dung_han",
                                     "het_dan_duong_lnav_tat")},
        },
        "ntraf_cuoi": int(bs.traf.ntraf),
        "con_lai_cuoi": [a for a in bs.traf.id if a != NEO][:50],
        "xung_dot_engine": {
            "so_cap_rieng_biet": len(cap_xd),
            "cap_dinh_dong_thoi": cap_dinh,
            "tong_luot_buoc_co_cap": sum(cap_xd.values()),
        },
        "ram_dinh_mb": round(ram[0], 1) if ram else None,
        "ram_cuoi_mb": round(ram[1], 1) if ram else None,
    }
    return vet, kq, dong_thoi, doan, cap_xd, da_thu_don


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ten", required=True, help="vi du TOANQUOC-PEAK-20261129")
    ap.add_argument("--t-end", type=float, default=0.0,
                    help="giay gio mo phong; 0 = tu doc tu `.plan.json` "
                         "(moc tao muon nhat + --du-duoi)")
    ap.add_argument("--du-duoi", type=float, default=10800.0,
                    help="giay chay them sau moc tao cuoi cung (mac dinh 3 gio)")
    ap.add_argument("--dt-log", type=float, default=10.0,
                    help="buoc lay mau vet bay (giay gio mo phong)")
    ap.add_argument("--dt-doan", type=float, default=3600.0,
                    help="buoc bao tien do / do ty le theo doan")
    ap.add_argument("--cdmethod", default="SCN",
                    choices=["SCN", "STATEBASED", "OFF"],
                    help="SCN = giu nguyen lua chon trong tep `.scn`")
    ap.add_argument("--ngan-sach-s", type=float, default=86400.0,
                    help="tran thoi gian thuc; qua thi cat va ghi lai")
    ap.add_argument("--hau-to", default="", help="hau to them vao ten tep ra")
    ap.add_argument("--khong-ghi-vet", action="store_true",
                    help="chi do toc do, khong ghi `.track.json`")
    ap.add_argument("--khong-thu-don", action="store_true",
                    help="KHONG phat `DEL` cho tau da hoan tat nhiem vu "
                         "(de do lai anh huong cua viec tau dong lai)")
    ap.add_argument("--moc-tao-toi-da-s", type=float, default=172800.0,
                    help="bo qua chuyen co moc tao vuot nguong nay khi tinh "
                         "t_end. Mac dinh 48 h: ca thang chi co 2 chuyen vuot "
                         "(QNT862 239,8 h va SIA7952 72,0 h — gio vao FIR cua "
                         "nguon qua canh 11/2025, xem bao cao).")
    a = ap.parse_args()

    plan = HERE / f"{a.ten}.plan.json"
    t_end = a.t_end
    if t_end <= 0:
        if not plan.exists():
            raise SystemExit(f"KHONG CO {plan} — phai truyen --t-end")
        p = json.loads(plan.read_text(encoding="utf-8"))
        moc = [k["thoi_diem_tao_s"] for k in p["chuyen_bay"]]
        trong = [m for m in moc if m <= a.moc_tao_toi_da_s]
        ngoai = len(moc) - len(trong)
        t_end = max(trong) + a.du_duoi
        if ngoai:
            print(f"  NGOAI PHAM VI: {ngoai} chuyen co moc tao > "
                  f"{a.moc_tao_toi_da_s:,.0f} s -> se KHONG duoc tao trong "
                  f"lan chay nay (ghi vao audit)", flush=True)

    hau = f".{a.hau_to}" if a.hau_to else ""
    print(f"Chay {a.ten}{hau}: t_end={t_end:,.0f} s ({t_end / 3600:.2f} h gio mo phong), "
          f"dt_log={a.dt_log} s, CDMETHOD={a.cdmethod}", flush=True)

    vet, kq, dong_thoi, doan, cap_xd, da_thu_don = chay(
        a.ten, t_end, a.dt_log, a.cdmethod, a.ngan_sach_s, a.dt_doan,
        not a.khong_ghi_vet, not a.khong_thu_don)
    kq["thu_don"]["chi_tiet"] = da_thu_don

    kq["dong_thoi_chuoi"] = dong_thoi
    kq["doan"] = doan
    kq["xung_dot_engine"]["cap"] = cap_xd
    (HERE / f"{a.ten}{hau}.run.json").write_text(
        json.dumps(kq, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8", newline="\n")

    if vet:
        p_tr = HERE / f"{a.ten}{hau}.track.json"
        p_tr.write_text(json.dumps(vet, separators=(",", ":")),
                        encoding="utf-8", newline="\n")
        mb = p_tr.stat().st_size / 1048576.0
        n_mau = sum(len(v) for v in vet.values())
        kq["vet_bay"] = {"tep": p_tr.name, "mb": round(mb, 1),
                         "so_tau": len(vet), "so_mau": n_mau}
        (HERE / f"{a.ten}{hau}.run.json").write_text(
            json.dumps(kq, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8", newline="\n")
        print(f"  vet bay: {p_tr.name} — {len(vet):,} tau, {n_mau:,} mau, {mb:,.1f} MB",
              flush=True)

    d = kq["dong_thoi"]
    print(f"\nKET QUA {a.ten}{hau}")
    print(f"  simt dat        {kq['simt_dat_duoc_s']:,.0f} s "
          f"({kq['simt_dat_duoc_s'] / 3600:.2f} h)")
    print(f"  wall-clock      {kq['wall_mo_phong_s']:,.0f} s "
          f"({kq['wall_mo_phong_s'] / 60:.1f} phut)")
    print(f"  ty le thuc      {kq['ty_le_thoi_gian_thuc']}x")
    print(f"  dong thoi       dinh {d['dinh']} (t={d['simt_tai_dinh_s']}s) · "
          f"p95 {d['p95']} · trung vi {d['trung_vi']}")
    print(f"  tau tung thay   {kq['so_tau_tung_xuat_hien']:,}")
    print(f"  RAM dinh        {kq['ram_dinh_mb']} MB")
    print(f"  xung dot engine {kq['xung_dot_engine']['so_cap_rieng_biet']:,} cap rieng biet"
          f" · dinh dong thoi {kq['xung_dot_engine']['cap_dinh_dong_thoi']}")
    if kq["bi_cat"]:
        print(f"  BI CAT: {kq['bi_cat']}")
    if kq["ngoai_le_traceback"]:
        print("  CO NGOAI LE — xem `ngoai_le_traceback` trong `.run.json`")


if __name__ == "__main__":
    main()
