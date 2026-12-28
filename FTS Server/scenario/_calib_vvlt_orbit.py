"""Hiệu chuẩn giãn cách sinh cho VVLT-ORBIT-SEQ — bước 3 của quy trình.

    python "FTS Server/scenario/_calib_vvlt_orbit.py" [--dai 55 60 65 70 75 80]

VÌ SAO PHẢI HIỆU CHUẨN BẰNG MÔ PHỎNG THẬT
------------------------------------------
Điều kiện chạm bậc Orbit kéo ngược nhau:

    thieu_nm <= 1,5 NM  cần  giãn cách LỚN  (cự ly nối đuôi = v × giãn cách)
    trễ 160–260 s       cần  giãn cách NHỎ  (nhỏ hơn thời gian yêu cầu tại ngưỡng)

Tính tay chỉ ra cửa sổ, nhưng con số thật phụ thuộc tốc độ **sau khi bộ điều
hành can thiệp** — chính nó chủ động giảm tốc ở bậc 1, làm cự ly nối đuôi co
lại theo cách không mô hình hoá trước được. Nên quét dải và ĐO.

Bộ này ghi trị số chốt vào `vvlt_orbit_seq_rules.json` để generator và verifier
cùng đọc một nguồn — không gõ lại ở hai nơi.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
if os.path.join(REPO, "tests") not in sys.path:
    sys.path.insert(0, os.path.join(REPO, "tests"))

LUAT = os.path.join(HERE, "vvlt_orbit_seq_rules.json")
TEN_SCN = "Kich_ban_TSN-LT_NEW/VVLT-ORBIT-SEQ"


def sinh(gian_cach: float) -> None:
    r = subprocess.run(
        [sys.executable, os.path.join(HERE, "_gen_vvlt_orbit_seq.py"),
         "--gian-cach", str(gian_cach)],
        capture_output=True, text=True,
        env={**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"},
    )
    if r.returncode != 0:
        raise SystemExit(f"Sinh kịch bản thất bại:\n{r.stdout}\n{r.stderr}")


def do(tmp: str, gian_cach: float) -> dict:
    """Chạy mô phỏng một lượt, trả các chỉ số quyết định."""
    import test_webfts_atc_control as T

    v = T._chay(tmp, f"g{gian_cach:.0f}", dtmult="20", scn=TEN_SCN, t_end=5400.0)
    bg = v["ban_ghi"]
    nhan = collections.Counter(b.get("nhan") or "" for b in bg)
    mau = v["mau"]
    ha = [a for a, p in mau.items() if p and p[-1][3] < 400]
    return {
        "gian_cach_s": gian_cach,
        "so_tau": len(mau),
        "so_ban_ghi": len(bg),
        "orbit": nhan.get("ORBIT", 0),
        "so_chuyen_orbit": len({b["callsign"] for b in bg
                                if (b.get("nhan") or "") == "ORBIT"}),
        "vong_cho": sum(1 for b in bg if "vòng chờ" in (b.get("ly_do") or "")),
        "ha_canh": len(ha),
        "loi": v.get("loi") or "",
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dai", type=float, nargs="+",
                    default=[55.0, 65.0, 75.0, 85.0, 95.0])
    ap.add_argument("--ghi", action="store_true",
                    help="Ghi trị số tốt nhất vào tệp quy tắc")
    args = ap.parse_args()

    tmp = tempfile.mkdtemp(prefix="calib_orbit_")
    kq = []
    print(f"{'giãn cách':>10} {'tàu':>4} {'bản ghi':>8} {'Orbit':>6} "
          f"{'chuyến Orbit':>13} {'vòng chờ':>9} {'hạ cánh':>8}")
    for g in args.dai:
        sinh(g)
        r = do(tmp, g)
        kq.append(r)
        print(f"{g:10.0f} {r['so_tau']:4d} {r['so_ban_ghi']:8d} {r['orbit']:6d} "
              f"{r['so_chuyen_orbit']:13d} {r['vong_cho']:9d} {r['ha_canh']:8d}"
              + (f"  LỖI: {r['loi']}" if r["loi"] else ""))

    # Chọn: có Orbit, hạ cánh đủ, và trong số đó lấy giá trị có NHIỀU chuyến
    # Orbit nhất — bài kiểm mạnh hơn khi nhiều chuyến đi qua nhánh cần kiểm.
    tot = [r for r in kq if r["so_chuyen_orbit"] > 0
           and r["ha_canh"] == r["so_tau"] and not r["loi"]]
    if not tot:
        print("\nKHÔNG dải nào vừa chạm Orbit vừa hạ cánh đủ.")
        print("Mở rộng dải hoặc đổi thành phần đoàn (tỷ lệ Heavy/Medium) rồi chạy lại.")
        raise SystemExit(1)
    tot.sort(key=lambda r: (-r["so_chuyen_orbit"], -r["vong_cho"]))
    chon = tot[0]
    print(f"\nChốt giãn cách {chon['gian_cach_s']:.0f} s "
          f"({chon['so_chuyen_orbit']} chuyến Orbit, {chon['vong_cho']} bản ghi "
          f"vòng chờ, hạ cánh {chon['ha_canh']}/{chon['so_tau']})")

    if args.ghi:
        with open(LUAT, encoding="utf-8") as f:
            j = json.load(f)
        j["doan_tau_bay"]["gian_cach_sinh_s"] = chon["gian_cach_s"]
        j["hieu_chuan"] = {
            "ngay": "2026-12-28",
            "dai_da_quet": args.dai,
            "ket_qua": kq,
            "ghi_chu": "Đo bằng mô phỏng thật, DTMULT 20, T_END 5400 s.",
        }
        with open(LUAT, "w", encoding="utf-8", newline="\n") as f:
            json.dump(j, f, ensure_ascii=False, indent=2)
            f.write("\n")
        print(f"Đã ghi vào {os.path.basename(LUAT)}")
        sinh(chon["gian_cach_s"])
        print("Đã sinh lại kịch bản với trị số chốt.")


if __name__ == "__main__":
    main()
