"""Chay NHIEU ngay kich ban toan quoc — song song co gioi han, co giam sat dich vu.

    PYTHONUTF8=1 PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe \
        "FTS Server/scenario/thang11_atwi/_chay_ca_thang.py" --song-song 8

Moi ngay chay trong MOT TIEN TRINH CON rieng (`_chay_headless_toan_quoc.py`):
mot lan sap khong giet ca lo, va RAM dinh do duoc la cua rieng tien trinh do.

MAY NAY DONG THOI LA MAY PRODUCTION
-----------------------------------
Dich vu WebFTS (web 8082, Vatm-Engine 11000/11001) chay nen. CPU co 6 nhan vat
ly / 12 luong -> mac dinh chi dung 8 tien trinh, chua 4 luong cho dich vu.
Truoc va sau moi lo, script THU KET NOI cong 8082/11000/11001 va ghi lai; neu
cong 8082 chet giua chung thi DUNG va bao, khong chay tiep.
"""
from __future__ import annotations

import argparse
import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
FTS = HERE.parent.parent
GOC = FTS.parent
PY = GOC / ".venv" / "Scripts" / "python.exe"
RUNNER = HERE / "_chay_headless_toan_quoc.py"
CONG_DICH_VU = [8082, 11000, 11001]


def cong_song(port: int, host: str = "127.0.0.1", timeout: float = 2.0) -> bool:
    try:
        with socket.create_connection((host, port), timeout):
            return True
    except OSError:
        return False


def trang_thai_dich_vu() -> dict:
    return {str(p): cong_song(p) for p in CONG_DICH_VU}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--song-song", type=int, default=8,
                    help="so tien trinh chay cung luc (mac dinh 8; may 12 luong, "
                         "chua 4 cho dich vu production)")
    ap.add_argument("--dt-log", type=float, default=10.0)
    ap.add_argument("--cdmethod", default="STATEBASED")
    ap.add_argument("--ten", action="append",
                    help="chi chay nhung ten nay; mac dinh MOI `.plan.json` co trong thu muc")
    ap.add_argument("--bo-qua-da-co", action="store_true",
                    help="bo qua ngay da co `.run.json` thanh cong")
    ap.add_argument("--thu-muc-log", default=None)
    a = ap.parse_args()

    tens = a.ten or sorted(p.stem.replace(".plan", "") for p in HERE.glob("TOANQUOC-*.plan.json"))
    if a.bo_qua_da_co:
        tens = [t for t in tens if not (HERE / f"{t}.run.json").exists()]
    log_dir = Path(a.thu_muc_log) if a.thu_muc_log else HERE / "_log"
    log_dir.mkdir(parents=True, exist_ok=True)

    dv0 = trang_thai_dich_vu()
    print(f"Dich vu production truoc khi chay: {dv0}")
    if not dv0.get("8082"):
        print("CANH BAO: cong 8082 KHONG phan hoi ngay TU DAU — ghi lai de khong "
              "do oan cho lo chay nay.")
    print(f"{len(tens)} ngay · song song {a.song_song} · dt_log {a.dt_log} s · "
          f"CDMETHOD {a.cdmethod}\n", flush=True)

    dang: dict[str, tuple] = {}
    cho = list(tens)
    xong: list[dict] = []
    t0 = time.time()
    dv_giua = []

    while cho or dang:
        while cho and len(dang) < a.song_song:
            ten = cho.pop(0)
            lg = open(log_dir / f"{ten}.log", "w", encoding="utf-8")
            env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
            pr = subprocess.Popen(
                [str(PY), str(RUNNER), "--ten", ten, "--cdmethod", a.cdmethod,
                 "--dt-log", str(a.dt_log)],
                cwd=str(GOC), stdout=lg, stderr=subprocess.STDOUT, env=env)
            dang[ten] = (pr, lg, time.time())
            print(f"  [{time.strftime('%H:%M:%S')}] KHOI DONG {ten} "
                  f"(dang chay {len(dang)})", flush=True)

        time.sleep(5)
        for ten in list(dang):
            pr, lg, ts = dang[ten]
            if pr.poll() is None:
                continue
            lg.close()
            del dang[ten]
            wall = time.time() - ts
            rj = HERE / f"{ten}.run.json"
            kq = {"ten": ten, "ma_thoat": pr.returncode,
                  "wall_tien_trinh_s": round(wall, 1)}
            if rj.exists():
                r = json.loads(rj.read_text(encoding="utf-8"))
                kq.update({
                    "ty_le": r["ty_le_thoi_gian_thuc"],
                    "simt_s": r["simt_dat_duoc_s"],
                    "dong_thoi_dinh": r["dong_thoi"]["dinh"],
                    "dong_thoi_p95": r["dong_thoi"]["p95"],
                    "ram_mb": r["ram_dinh_mb"],
                    "tau_tung_thay": r["so_tau_tung_xuat_hien"],
                    "thu_don": r.get("thu_don", {}).get("so_tau"),
                    "cap_xung_dot": r["xung_dot_engine"]["so_cap_rieng_biet"],
                    "ngoai_le": bool(r["ngoai_le_traceback"]),
                    "bi_cat": r["bi_cat"],
                    "vet_mb": (r.get("vet_bay") or {}).get("mb"),
                })
            xong.append(kq)
            print(f"  [{time.strftime('%H:%M:%S')}] XONG {ten} ma_thoat="
                  f"{pr.returncode} wall={wall / 60:.1f}ph ty_le={kq.get('ty_le')}x "
                  f"dinh={kq.get('dong_thoi_dinh')} RAM={kq.get('ram_mb')}MB "
                  f"vet={kq.get('vet_mb')}MB"
                  + ("  *** NGOAI LE ***" if kq.get("ngoai_le") else ""), flush=True)
            dv = trang_thai_dich_vu()
            dv_giua.append({"sau_khi_xong": ten, "dich_vu": dv})
            if dv0.get("8082") and not dv.get("8082"):
                print("DUNG: cong 8082 da chet trong luc chay. Khong chay tiep.",
                      flush=True)
                for t2, (p2, l2, _) in dang.items():
                    p2.terminate()
                    l2.close()
                cho.clear()
                dang.clear()
                break

    tong = time.time() - t0
    out = {
        "song_song": a.song_song, "dt_log": a.dt_log, "cdmethod": a.cdmethod,
        "so_ngay": len(xong), "wall_tong_s": round(tong, 1),
        "dich_vu_truoc": dv0, "dich_vu_sau": trang_thai_dich_vu(),
        "dich_vu_giua_chung": dv_giua,
        "ngay": sorted(xong, key=lambda x: x["ten"]),
    }
    (HERE / "_ket_qua_ca_thang.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")

    print(f"\nTONG {len(xong)} ngay trong {tong / 60:.1f} phut "
          f"({tong / 3600:.2f} gio)")
    loi = [x for x in xong if x["ma_thoat"] != 0 or x.get("ngoai_le") or x.get("bi_cat")]
    print(f"  loi/ngoai le/bi cat: {len(loi)}")
    for x in loi:
        print(f"    {x['ten']}: ma_thoat={x['ma_thoat']} ngoai_le={x.get('ngoai_le')} "
              f"bi_cat={x.get('bi_cat')}")
    dinh = [x["dong_thoi_dinh"] for x in xong if x.get("dong_thoi_dinh")]
    if dinh:
        print(f"  dong thoi dinh: max {max(dinh)} · min {min(dinh)}")
    mb = [x["vet_mb"] for x in xong if x.get("vet_mb")]
    if mb:
        print(f"  vet bay: tong {sum(mb):,.0f} MB ({sum(mb) / 1024:.1f} GB)")
    print(f"  dich vu production: truoc {dv0} · sau {out['dich_vu_sau']}")


if __name__ == "__main__":
    main()
