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

CHẠY LẶP, KHÔNG CHỐT TỪ MỘT MẪU
--------------------------------
Bản đầu (28/12/2026) chạy **một lượt** mỗi giá trị rồi chốt 75 s. Chạy lại cùng
tham số cho kết quả KHÁC: lượt này `HVN1903` tiếp cận hụt rồi mất tích (5/6 hạ
cánh), lượt kia nó hạ cánh bình thường (6/6). Tức 75 s đặt độ trễ sát ngay ranh
giới M4 quyết định có phát tiếp cận hụt hay không.

Vì vậy mỗi giá trị chạy `--luot` lần (mặc định 3), và chỉ chốt giá trị nào cho
**kết quả giống nhau ở mọi lượt**. Hai chỉ số quyết định là *số chuyến đi qua
nhánh Orbit* và *số chuyến hạ cánh* — lệch một lượt là loại, bất kể trung bình
đẹp đến đâu. Nguyên tắc 4 của `HUONG_DAN_TAO_KICH_BAN.md`: cùng tham số thì mọi
máy phải ra kết quả giống hệt.

Phép chạy lặp này còn trả lời một câu hỏi mở: mô phỏng có thật sự bất định
không, hay hai kết quả khác nhau kia đến từ hai khung đo khác nhau. Nếu ba lượt
qua CÙNG một đường `_chay` mà trùng khớp thì engine tất định, và khác biệt đã
quan sát được là do khung đo chứ không do kịch bản.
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


def do(tmp: str, gian_cach: float, luot: int = 0) -> dict:
    """Chạy mô phỏng MỘT lượt, trả các chỉ số quyết định.

    `luot` chỉ để đặt tên tệp vết khác nhau — `_chay` ghi đè theo tên, nên hai
    lượt cùng tên sẽ đọc lại kết quả của nhau mà không ai biết.
    """
    import test_webfts_atc_control as T

    v = T._chay(tmp, f"g{gian_cach:.0f}_l{luot}", dtmult="20", scn=TEN_SCN,
                t_end=9000.0)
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
    ap.add_argument("--luot", type=int, default=3,
                    help="Số lượt chạy mỗi giá trị (mặc định 3)")
    ap.add_argument("--ghi", action="store_true",
                    help="Ghi trị số tốt nhất vào tệp quy tắc")
    args = ap.parse_args()

    tmp = tempfile.mkdtemp(prefix="calib_orbit_")
    kq = []
    print(f"Mỗi giá trị chạy {args.luot} lượt. Chỉ chốt giá trị cho KẾT QUẢ "
          f"GIỐNG NHAU ở mọi lượt.\n")
    print(f"{'giãn cách':>10} {'lượt':>5} {'chuyến Orbit':>13} {'vòng chờ':>9} "
          f"{'hạ cánh':>8}  {'ổn định':>8}")
    for g in args.dai:
        sinh(g)
        luot = [do(tmp, g, i) for i in range(args.luot)]
        # Hai chỉ số QUYẾT ĐỊNH kết luận của bài kiểm: có bao nhiêu chuyến đi
        # qua nhánh Orbit, và có hạ cánh đủ không. Chỉ cần một lượt khác là
        # tham số đó không dùng được, bất kể trung bình đẹp đến đâu.
        van = {(r["so_chuyen_orbit"], r["ha_canh"]) for r in luot}
        on_dinh = len(van) == 1 and not any(r["loi"] for r in luot)
        for i, r in enumerate(luot):
            print(f"{g if i == 0 else '':>10} {i + 1:5d} {r['so_chuyen_orbit']:13d} "
                  f"{r['vong_cho']:9d} {r['ha_canh']:3d}/{r['so_tau']:<4d}"
                  + (f"  LỖI: {r['loi']}" if r["loi"] else ""))
        print(f"{'':>10} {'':>5} {'':>13} {'':>9} {'':>8}  "
              f"{'ỔN ĐỊNH' if on_dinh else 'LỆCH ' + str(sorted(van))}")
        kq.append({"gian_cach_s": g, "on_dinh": on_dinh,
                   "bien_the": sorted(van), "luot": luot})

    # Chọn: ỔN ĐỊNH ở mọi lượt, có Orbit, hạ cánh đủ. Thứ tự ưu tiên trong số
    # đó: nhiều chuyến Orbit hơn thì bài kiểm phủ nhánh cần kiểm mạnh hơn.
    tot = [k for k in kq if k["on_dinh"]
           and k["luot"][0]["so_chuyen_orbit"] > 0
           and k["luot"][0]["ha_canh"] == k["luot"][0]["so_tau"]]
    if not tot:
        co_orbit = [k for k in kq if any(r["so_chuyen_orbit"] > 0 for r in k["luot"])]
        print("\nKHÔNG giá trị nào vừa ỔN ĐỊNH vừa chạm Orbit vừa hạ cánh đủ.")
        if co_orbit:
            print("Có chạm Orbit nhưng KHÔNG ổn định ở: "
                  + ", ".join(f"{k['gian_cach_s']:.0f}s {k['bien_the']}"
                              for k in co_orbit))
            print("=> Kịch bản đang nằm trên ranh giới quyết định. Đẩy ra xa bằng "
                  "cách tăng số chuyến (dải trễ rộng hơn) chứ đừng dò thêm giãn cách.")
        else:
            print("Mở rộng dải hoặc đổi tỷ lệ Heavy/Medium của đoàn rồi chạy lại.")
        raise SystemExit(1)
    tot.sort(key=lambda k: (-k["luot"][0]["so_chuyen_orbit"],
                            -k["luot"][0]["vong_cho"]))
    chon = tot[0]
    c0 = chon["luot"][0]
    print(f"\nChốt giãn cách {chon['gian_cach_s']:.0f} s — ỔN ĐỊNH qua "
          f"{args.luot} lượt ({c0['so_chuyen_orbit']} chuyến Orbit, "
          f"{c0['vong_cho']} bản ghi vòng chờ, hạ cánh "
          f"{c0['ha_canh']}/{c0['so_tau']})")

    if args.ghi:
        with open(LUAT, encoding="utf-8") as f:
            j = json.load(f)
        j["doan_tau_bay"]["gian_cach_sinh_s"] = chon["gian_cach_s"]
        j["hieu_chuan"] = {
            "ngay": "2026-12-28",
            "dai_da_quet": args.dai,
            "so_luot_moi_gia_tri": args.luot,
            "ket_qua": kq,
            "ghi_chu": (f"Đo bằng mô phỏng thật, DTMULT 20, T_END 9000 s, "
                        f"{args.luot} lượt mỗi giá trị. Chỉ chốt giá trị cho kết "
                        f"quả GIỐNG NHAU ở mọi lượt — bản hiệu chuẩn đầu "
                        f"(28/12/2026) chỉ chạy một lượt nên chốt nhầm 75 s, "
                        f"một tham số nằm ngay trên ranh giới quyết định của M4."),
        }
        with open(LUAT, "w", encoding="utf-8", newline="\n") as f:
            json.dump(j, f, ensure_ascii=False, indent=2)
            f.write("\n")
        print(f"Đã ghi vào {os.path.basename(LUAT)}")
        sinh(chon["gian_cach_s"])
        print("Đã sinh lại kịch bản với trị số chốt.")


if __name__ == "__main__":
    main()
