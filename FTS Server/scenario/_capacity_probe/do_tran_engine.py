"""
Do TRAN QUY MO cua engine Vatm-Engine (BlueSky): bao nhieu tau bay dong thoi
thi engine con chay duoc nhanh hon thoi gian thuc?

Phep do, KHONG phai suy doan. Moi con so trong ket_qua_do_tran.json deu tu mot
lan chay that cua bs.sim.step().

Cach dung:
    .venv/Scripts/python.exe "FTS Server/scenario/_capacity_probe/do_tran_engine.py"
        --> sinh kich ban + chay toan bo cac muc N, ghi ket_qua_do_tran.json

    ... do_tran_engine.py --sinh-kich-ban
        --> chi sinh file .scn, khong chay

    ... do_tran_engine.py --worker <N> <CD|NOCD>
        --> che do tien trinh con (bo do tu goi, khong goi tay)

Thiet ke phep do
----------------
  * Kich ban TONG HOP: rai N tau A320 tren luoi deu trong vung troi Viet Nam
    (lat 8-23, lon 102-110), moi tau mot huong bay rieng va mot muc bay trong
    dai FL200-FL350. KHONG bam phuong thuc bay that -- muc tieu la do TAI TINH
    TOAN cua engine, khong phai tinh dung dan khai thac.
  * Moi muc N chay trong MOT TIEN TRINH CON RIENG (subprocess), de:
      - mot lan sap khong giet ca bo do
      - RAM dinh do duoc sach (PeakWorkingSetSize cua rieng tien trinh do)
  * Do 600 giay gio mo phong (simdt = 0,05 s --> 12.000 buoc).
  * Moi muc chay them mot lan doi chung voi CDMETHOD OFF, de tach duoc phan
    chi phi do phat hien xung dot O(N^2) khoi phan chi phi cap nhat tau bay.

Bay cua engine da tranh (theo HUONG_DAN_TAO_KICH_BAN.md muc 4.1 / 4.5)
---------------------------------------------------------------------
  * `IC` tu them tien to scenario_path --> viet `IC _capacity_probe/<TEN>`,
    TUYET DOI khong viet `IC scenario/_capacity_probe/<TEN>`.
  * `DTMULT` dat dung o moc 00:00:00.00.
  * KHONG xoa tau bay nao trong luc do (tranh bay ntraf -> 0 lam step() vang
    ValueError o statebased.py). Tau bay khong co lo trinh (LNAV/VNAV OFF) nen
    khong bao gio toi waypoint cuoi; plugin `area` mac dinh swtaxi = True nen
    cung khong tu xoa.
  * Chay headless rieng, KHONG trong tien trinh Flask.
  * Duong dan repo co dau tieng Viet --> truyen duong dan qua BIEN MOI TRUONG,
    argv chi mang gia tri ASCII; dat PYTHONUTF8=1.
"""
from __future__ import annotations

import json
import math
import os
import random
import statistics
import subprocess
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
FTS = HERE.parent.parent  # FTS Server/
REPO = FTS.parent

# --- Tham so phep do -------------------------------------------------------
CAC_MUC_N = [int(x) for x in os.environ.get(
    "CAPPROBE_N", "50,100,200,400,800,1600").split(",")]
# CD   = STATEBASED, huong bay quat deu theo chi so o luoi (tau cung muc bay
#        gan nhu song song -> hau nhu khong co xung dot nao)
# NOCD = CDMETHOD OFF, doi chung de tach chi phi phat hien xung dot
# CDR  = STATEBASED, huong bay VA muc bay xao tron co seed -> co xung dot that,
#        do them chi phi lap danh sach confpairs (phan Python thuan)
CAC_CHE_DO = os.environ.get("CAPPROBE_MODES", "CD,NOCD").split(",")
T_END = float(os.environ.get("CAPPROBE_TEND", "600"))  # giay gio mo phong
NGAN_SACH_WALL_S = float(os.environ.get("CAPPROBE_BUDGET", "600"))  # 10 phut
# Mac dinh GOP vao ket qua da co, chi ghi de dung nhung muc vua do lai.
# ket_qua_do_tran.json la SO LIEU DA DO, chay lai mat 2 gio -- khong de mot lan
# chay thu nho cuon sach ca tep. Muon lam lai tu dau: CAPPROBE_MERGE=0.
GOP_KET_QUA = os.environ.get("CAPPROBE_MERGE", "1") == "1"
# CAPPROBE_DUNG_SOM=0 -> van do tiep cac muc N cao hon du muc truoc bi cat/sap
DUNG_SOM = os.environ.get("CAPPROBE_DUNG_SOM", "1") == "1"
SEED = 20261226

LAT_MIN, LAT_MAX = 8.0, 23.0
LON_MIN, LON_MAX = 102.0, 110.0
LOAI_TAU = "A320"
CAS_KT = 280.0
FL_THAP, FL_CAO, FL_BUOC = 20000, 35000, 1000  # ft

TEN_GOC = "CAPPROBE"
FILE_KET_QUA = HERE / "ket_qua_do_tran.json"


# ===========================================================================
# Phan 1 -- Sinh kich ban tham do
# ===========================================================================
def ten_kich_ban(n: int, che_do: str) -> str:
    return f"{TEN_GOC}-N{n:04d}-{che_do}"


def sinh_kich_ban(n: int, che_do: str) -> Path:
    """Sinh file .scn cho muc N.

    che_do:
      'CD'   -- CDMETHOD STATEBASED, huong bay quat deu theo chi so o luoi
      'NOCD' -- CDMETHOD OFF (doi chung)
      'CDR'  -- CDMETHOD STATEBASED, huong bay va muc bay XAO TRON co seed

    Luoi deu: ncol = ceil(sqrt(N)). Seed co dinh --> cung tham so thi moi may
    sinh ra file giong het nhau.
    """
    rng = random.Random(SEED + n)
    ncol = math.ceil(math.sqrt(n))
    nrow = math.ceil(n / ncol)
    so_muc = (FL_CAO - FL_THAP) // FL_BUOC + 1

    # Chia o luoi, dat tau o tam moi o
    dlat = (LAT_MAX - LAT_MIN) / nrow
    dlon = (LON_MAX - LON_MIN) / ncol

    # Huong bay: quat deu 360/N + nhieu loan nho, moi tau mot gia tri rieng.
    # Muc bay: xoay vong qua cac muc.
    huong = [(i * 360.0 / n + rng.uniform(-0.5, 0.5) * (360.0 / n)) % 360.0
             for i in range(n)]
    muc = [FL_THAP + (i % so_muc) * FL_BUOC for i in range(n)]
    if che_do == "CDR":
        # Xao tron de tau o o luoi ke nhau KHONG con gan nhu song song --
        # moi sinh ra xung dot that, nho do do duoc chi phi lap confpairs.
        rng_x = random.Random(SEED + n + 7)
        rng_x.shuffle(huong)
        rng_x.shuffle(muc)

    bat_cd = che_do in ("CD", "CDR")
    dong = ["# Kich ban THAM DO tran quy mo engine -- KHONG phai kich ban khai thac",
            f"# {n} tau bay {LOAI_TAU} rai deu luoi {nrow}x{ncol} trong lat "
            f"{LAT_MIN}-{LAT_MAX}, lon {LON_MIN}-{LON_MAX}",
            f"# Muc bay FL{FL_THAP//100:03d}-FL{FL_CAO//100:03d} buoc {FL_BUOC} ft, "
            f"CAS {CAS_KT:.0f} kt, huong bay rieng tung tau",
            f"# Bo tri huong/muc: {'XAO TRON co seed' if che_do == 'CDR' else 'quat deu theo chi so o luoi'}",
            f"# Phat hien xung dot: {'STATEBASED' if bat_cd else 'OFF'}, "
            f"giai toa xung dot: OFF",
            f"# Seed co dinh = {SEED + n}. Sinh boi do_tran_engine.py -- dung de DO TAI "
            f"TINH TOAN, khong danh gia khai thac.",
            "#",
            "# DTMULT dat dung o moc 00:00:00.00 (bay da biet: dat cho khac se ghi de",
            "# toc do mo phong nguoi dung chon giua chung).",
            "00:00:00.00>DTMULT 1",
            ]
    if bat_cd:
        dong += ["00:00:00.00>CDMETHOD STATEBASED",
                 "00:00:00.00>DTLOOK 300"]
    else:
        dong += ["00:00:00.00>CDMETHOD OFF"]
    dong += ["00:00:00.00>RESO OFF", "#"]

    for i in range(n):
        r, c = divmod(i, ncol)
        lat = LAT_MIN + (r + 0.5) * dlat
        lon = LON_MIN + (c + 0.5) * dlon
        hdg = huong[i]
        alt = muc[i]
        acid = f"PRB{i:04d}"
        dong.append(f"00:00:00.00>CRE {acid},{LOAI_TAU},{lat:.6f},{lon:.6f},"
                    f"{hdg:.1f},{alt},{CAS_KT:.1f}")
        # Khong lo trinh --> khong bao gio toi waypoint cuoi --> khong bi xoa
        dong.append(f"00:00:00.00>LNAV {acid} OFF")
        dong.append(f"00:00:00.00>VNAV {acid} OFF")

    HERE.mkdir(parents=True, exist_ok=True)
    f = HERE / f"{ten_kich_ban(n, che_do)}.scn"
    f.write_text("\n".join(dong) + "\n", encoding="utf-8")
    return f


# ===========================================================================
# Phan 2 -- Do RAM qua Win32 (psutil khong co trong .venv cua du an)
# ===========================================================================
def _doc_ram_win():
    """Tra (peak_working_set_MB, working_set_MB, peak_pagefile_MB) hoac None."""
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
        return (p.PeakWorkingSetSize / 1048576.0,
                p.WorkingSetSize / 1048576.0,
                p.PeakPagefileUsage / 1048576.0)
    except Exception:
        return None


def doc_ram():
    r = _doc_ram_win()
    if r is not None:
        return {"nguon": "win32.GetProcessMemoryInfo",
                "ram_dinh_mb": round(r[0], 1),
                "ram_hien_tai_mb": round(r[1], 1),
                "pagefile_dinh_mb": round(r[2], 1)}
    try:
        import psutil  # du phong neu may khac co psutil
        m = psutil.Process().memory_info()
        return {"nguon": "psutil",
                "ram_dinh_mb": round(getattr(m, "peak_wset", m.rss) / 1048576.0, 1),
                "ram_hien_tai_mb": round(m.rss / 1048576.0, 1)}
    except Exception:
        import tracemalloc
        cur, peak = tracemalloc.get_traced_memory() if tracemalloc.is_tracing() else (0, 0)
        return {"nguon": "tracemalloc (chi dem cap phat qua Python, BO SOT buffer numpy)",
                "ram_dinh_mb": round(peak / 1048576.0, 1),
                "ram_hien_tai_mb": round(cur / 1048576.0, 1)}


# ===========================================================================
# Phan 3 -- Tien trinh con: chay MOT muc N
# ===========================================================================
def chay_mot_muc(n: int, che_do: str) -> dict:
    kq = {
        "n_tau_bay": n,
        "ma_che_do": che_do,
        "che_do_cd": "OFF" if che_do == "NOCD" else "STATEBASED",
        "bo_tri_huong_muc": ("xao tron co seed" if che_do == "CDR"
                             else "quat deu theo chi so o luoi"),
        "t_end_s": T_END,
        "sap": False,
        "traceback": None,
        "bi_cat": False,
    }
    t_all = time.perf_counter()
    try:
        os.chdir(FTS)
        if str(FTS) not in sys.path:
            sys.path.insert(0, str(FTS))

        t0 = time.perf_counter()
        import bluesky as bs
        kq["wall_import_s"] = round(time.perf_counter() - t0, 3)

        t0 = time.perf_counter()
        bs.init(mode="sim", detached=True)
        kq["wall_init_s"] = round(time.perf_counter() - t0, 3)
        kq["simdt_s"] = float(bs.settings.simdt)
        kq["asas_dt_s"] = float(bs.settings.asas_dt)
        kq["performance_model"] = str(bs.settings.performance_model)

        # Nap kich ban. KHONG them tien to 'scenario/' -- IC tu them.
        # Luu y: buoc dau chi doc file, cac lenh CRE o moc 00:00:00.00 duoc
        # thuc thi o mot buoc ke tiep -> lap toi khi du N tau roi moi bam gio.
        t0 = time.perf_counter()
        bs.stack.stack(f"IC _capacity_probe/{ten_kich_ban(n, che_do)}")
        bs.sim.op()
        so_buoc_nap = 0
        while bs.traf.ntraf < n and so_buoc_nap < 200:
            bs.sim.step()
            so_buoc_nap += 1
        kq["wall_nap_kich_ban_s"] = round(time.perf_counter() - t0, 3)
        kq["so_buoc_nap"] = so_buoc_nap
        kq["ntraf_sau_khi_nap"] = int(bs.traf.ntraf)
        kq["simt_sau_khi_nap_s"] = round(float(bs.sim.simt), 3)
        try:
            from bluesky.traffic.asas import ConflictDetection
            sel = ConflictDetection.selected()
            kq["cd_dang_dung"] = ("OFF" if sel is ConflictDetection else sel.__name__)
        except Exception as e:
            kq["cd_dang_dung"] = f"khong xac dinh duoc: {e!r}"
        try:
            import numpy as _np
            from bluesky.tools.aero import nm as _nm
            kq["rpz_nm_trung_vi"] = round(float(_np.median(bs.traf.cd.rpz)) / _nm, 2)
            kq["hpz_ft"] = round(float(_np.median(bs.traf.cd.hpz)) / 0.3048, 0)
            kq["dtlook_s"] = float(_np.median(bs.traf.cd.dtlookahead))
        except Exception:
            pass

        if int(bs.traf.ntraf) != n:
            kq["canh_bao"] = (f"ntraf = {bs.traf.ntraf} khac N = {n} ngay sau khi nap "
                             f"-- kiem tra lai kich ban")

        # --- vong do chinh ---
        simt_bat_dau = float(bs.sim.simt)
        t_mp = time.perf_counter()
        thoi_gian_buoc = []
        so_buoc = 0
        confpairs_dinh = 0
        moc_bao = 0.0
        ram_max_mb = 0.0
        while bs.sim.simt < T_END:
            tb = time.perf_counter()
            bs.sim.step()
            thoi_gian_buoc.append(time.perf_counter() - tb)
            so_buoc += 1
            cp = len(getattr(bs.traf.cd, "confpairs", ()))
            if cp > confpairs_dinh:
                confpairs_dinh = cp
            if bs.sim.simt >= moc_bao:
                r = _doc_ram_win()
                ws = ""
                if r:
                    ram_max_mb = max(ram_max_mb, r[0])
                    ws = f"  WS={r[1]:.0f}MB  peakWS={r[0]:.0f}MB"
                print(f"    [N={n} {che_do}] simt={bs.sim.simt:7.1f}s  "
                      f"wall={time.perf_counter() - t_mp:7.1f}s  "
                      f"ntraf={bs.traf.ntraf}  confpairs={cp}{ws}", flush=True)
                moc_bao += 50.0
            if time.perf_counter() - t_mp > NGAN_SACH_WALL_S:
                kq["bi_cat"] = True
                kq["ghi_chu_cat"] = (f"qua cham, da cat o {bs.sim.simt:.1f} giay mo phong "
                                    f"(ngan sach {NGAN_SACH_WALL_S:.0f} s thoi gian thuc)")
                break

        wall_mp = time.perf_counter() - t_mp
        simt_dat = float(bs.sim.simt)
        simt_mo_phong = simt_dat - simt_bat_dau

        kq["wall_mo_phong_s"] = round(wall_mp, 3)
        kq["simt_dat_duoc_s"] = round(simt_dat, 2)
        kq["so_buoc"] = so_buoc
        kq["ty_le_thoi_gian_thuc"] = (round(simt_mo_phong / wall_mp, 3)
                                      if wall_mp > 0 else None)
        kq["buoc_tren_giay"] = round(so_buoc / wall_mp, 1) if wall_mp > 0 else None
        kq["ntraf_cuoi"] = int(bs.traf.ntraf)
        kq["confpairs_dinh"] = confpairs_dinh
        kq["confpairs_all_tich_luy"] = len(getattr(bs.traf.cd, "confpairs_all", ()))

        if thoi_gian_buoc:
            tb_sorted = sorted(thoi_gian_buoc)
            kq["buoc_trung_vi_ms"] = round(statistics.median(tb_sorted) * 1000, 4)
            kq["buoc_p95_ms"] = round(tb_sorted[int(len(tb_sorted) * 0.95)] * 1000, 4)
            kq["buoc_p99_ms"] = round(tb_sorted[int(len(tb_sorted) * 0.99)] * 1000, 4)
            kq["buoc_max_ms"] = round(tb_sorted[-1] * 1000, 4)
            kq["buoc_trung_binh_ms"] = round(sum(tb_sorted) / len(tb_sorted) * 1000, 4)

    except BaseException:
        kq["sap"] = True
        kq["traceback"] = traceback.format_exc()

    kq["wall_tong_s"] = round(time.perf_counter() - t_all, 3)
    kq["ram"] = doc_ram()
    if "ram" in kq and kq.get("ram"):
        kq["ram_dinh_mb"] = kq["ram"].get("ram_dinh_mb")
    return kq


# ===========================================================================
# Phan 4 -- Tien trinh cha: dieu phoi
# ===========================================================================
def cau_hinh_may() -> dict:
    import platform
    c = {
        "he_dieu_hanh": f"{platform.system()} {platform.release()} {platform.version()}",
        "python": sys.version.split()[0],
        "so_nhan_logic": os.cpu_count(),
        "may": platform.machine(),
        "cpu": platform.processor(),
    }
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "$p=Get-CimInstance Win32_Processor; $o=Get-CimInstance Win32_OperatingSystem; "
             "\"$($p.Name)|$($p.NumberOfCores)|$($p.NumberOfLogicalProcessors)|"
             "$([math]::Round($o.TotalVisibleMemorySize/1MB,2))\""],
            capture_output=True, text=True, timeout=60)
        parts = out.stdout.strip().split("|")
        if len(parts) == 4:
            c["cpu"] = parts[0].strip()
            c["so_nhan_vat_ly"] = int(parts[1])
            c["so_nhan_logic"] = int(parts[2])
            c["ram_tong_gb"] = float(parts[3])
    except Exception as e:  # khong chan duoc thi thoi, ghi nhan
        c["loi_doc_cau_hinh"] = repr(e)
    return c


def goi_tien_trinh_con(n: int, che_do: str) -> dict:
    """Chay mot muc N trong tien trinh con rieng. Duong dan truyen qua env."""
    f_out = HERE / f"_tam_N{n:04d}_{che_do}.json"
    if f_out.exists():
        f_out.unlink()
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env["CAPPROBE_OUT"] = str(f_out)

    # Han cung cho tien trinh con = ngan sach vong do + du cho import/init/nap
    han_cung = NGAN_SACH_WALL_S + 900.0
    t0 = time.perf_counter()
    try:
        p = subprocess.run(
            [sys.executable, str(Path(__file__).resolve()), "--worker", str(n), che_do],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            env=env, timeout=han_cung)
        rc, so, se = p.returncode, p.stdout, p.stderr
        het_gio = False
    except subprocess.TimeoutExpired as e:
        rc, het_gio = None, True
        so = e.stdout if isinstance(e.stdout, str) else (e.stdout or b"").decode("utf-8", "replace")
        se = e.stderr if isinstance(e.stderr, str) else (e.stderr or b"").decode("utf-8", "replace")
    wall_ngoai = time.perf_counter() - t0

    if f_out.exists():
        kq = json.loads(f_out.read_text(encoding="utf-8"))
        f_out.unlink()
    else:
        kq = {"n_tau_bay": n,
              "ma_che_do": che_do,
              "che_do_cd": "OFF" if che_do == "NOCD" else "STATEBASED",
              "sap": True,
              "traceback": "Tien trinh con KHONG ghi duoc ket qua "
                           "(bi he dieu hanh giet, het RAM, hoac vang truoc khi ghi)."}
    kq["ma_thoat_tien_trinh_con"] = rc
    kq["tien_trinh_con_het_gio"] = het_gio
    kq["wall_tien_trinh_con_s"] = round(wall_ngoai, 3)
    if se and se.strip():
        kq["stderr_duoi"] = se.strip()[-4000:]
    if (kq.get("sap") or het_gio) and so:
        kq["stdout_duoi"] = so.strip()[-3000:]
    return kq


def main():
    print("=" * 78)
    print("DO TRAN QUY MO ENGINE Vatm-Engine (BlueSky)")
    print("=" * 78)
    cau_hinh = cau_hinh_may()
    for k, v in cau_hinh.items():
        print(f"  {k}: {v}")
    print()

    # Gop voi ket qua da do truoc do (de bo sung muc N ma khong do lai tu dau)
    cu = {}
    files = {}
    if GOP_KET_QUA and FILE_KET_QUA.exists():
        d_cu = json.loads(FILE_KET_QUA.read_text(encoding="utf-8"))
        files = d_cu.get("kich_ban", {})
        for r in d_cu.get("ket_qua", []):
            kcd = r.get("ma_che_do") or (
                "CD" if r.get("che_do_cd") == "STATEBASED" else "NOCD")
            r.setdefault("ma_che_do", kcd)
            r.setdefault("bo_tri_huong_muc", "quat deu theo chi so o luoi")
            cu[f"{r['n_tau_bay']}-{kcd}"] = r
        print(f"Gop voi {len(cu)} phep do da co trong {FILE_KET_QUA.name}\n")

    print("Dang sinh kich ban tham do ...")
    for n in CAC_MUC_N:
        for che_do in CAC_CHE_DO:
            f = sinh_kich_ban(n, che_do)
            files[f"{n}-{che_do}"] = {"tep": f.name, "byte": f.stat().st_size}
            print(f"  {f.name}  ({f.stat().st_size:,} byte)")
    print()

    moi = {}
    dung_som_cd = False
    for n in CAC_MUC_N:
        for che_do in CAC_CHE_DO:
            if che_do != "NOCD" and dung_som_cd:
                print(f"--- N={n} CD: BO QUA (muc truoc da sap/qua cham) ---")
                moi[f"{n}-{che_do}"] = {
                    "n_tau_bay": n, "ma_che_do": che_do,
                    "che_do_cd": "STATEBASED", "bo_qua": True,
                    "ly_do_bo_qua": "muc N thap hon da sap hoac da bi cat"}
                continue
            print(f"--- Dang do N={n}, CD={che_do} (ngan sach "
                  f"{NGAN_SACH_WALL_S:.0f}s thoi gian thuc) ---", flush=True)
            r = goi_tien_trinh_con(n, che_do)
            moi[f"{n}-{che_do}"] = r
            if r.get("sap"):
                print(f"    SAP: {str(r.get('traceback'))[:300]}", flush=True)
            else:
                print(f"    simt {r.get('simt_dat_duoc_s')}s / wall "
                      f"{r.get('wall_mo_phong_s')}s  -> ty le thoi gian thuc "
                      f"{r.get('ty_le_thoi_gian_thuc')}x | RAM dinh "
                      f"{r.get('ram_dinh_mb')} MB | buoc trung vi "
                      f"{r.get('buoc_trung_vi_ms')} ms | p95 "
                      f"{r.get('buoc_p95_ms')} ms"
                      + ("  [DA CAT: " + str(r.get("ghi_chu_cat")) + "]"
                         if r.get("bi_cat") else ""), flush=True)
            if che_do != "NOCD" and DUNG_SOM and (r.get("sap") or r.get("bi_cat")):
                dung_som_cd = True
            # Ghi tung buoc de khong mat du lieu neu bo do bi ngat
            gop = dict(cu)
            gop.update(moi)
            thu_tu = {"CD": 0, "CDR": 1, "NOCD": 2}
            ket_qua = sorted(gop.values(),
                             key=lambda x: (x["n_tau_bay"],
                                            thu_tu.get(x.get("ma_che_do"), 3)))
            muc_da_do = sorted({x["n_tau_bay"] for x in ket_qua})
            FILE_KET_QUA.write_text(json.dumps(
                {"cau_hinh_may": cau_hinh,
                 "tham_so": {"cac_muc_n": muc_da_do, "t_end_s": T_END,
                             "ngan_sach_wall_s": NGAN_SACH_WALL_S, "seed": SEED,
                             "loai_tau": LOAI_TAU, "cas_kt": CAS_KT,
                             "vung": {"lat": [LAT_MIN, LAT_MAX],
                                      "lon": [LON_MIN, LON_MAX]},
                             "muc_bay_ft": [FL_THAP, FL_CAO, FL_BUOC]},
                 "kich_ban": files,
                 "ket_qua": ket_qua},
                ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nDa ghi {FILE_KET_QUA}")


if __name__ == "__main__":
    if "--worker" in sys.argv:
        i = sys.argv.index("--worker")
        n_ = int(sys.argv[i + 1])
        che_do_ = sys.argv[i + 2]
        r_ = chay_mot_muc(n_, che_do_)
        out_ = os.environ.get("CAPPROBE_OUT")
        if out_:
            Path(out_).write_text(json.dumps(r_, ensure_ascii=False, indent=2),
                                  encoding="utf-8")
        print("KET QUA:", json.dumps({k: v for k, v in r_.items()
                                      if k != "traceback"}, ensure_ascii=False))
    elif "--sinh-kich-ban" in sys.argv:
        for n_ in CAC_MUC_N:
            for cd_ in CAC_CHE_DO:
                f_ = sinh_kich_ban(n_, cd_)
                print(f_.name, f_.stat().st_size)
    else:
        main()
