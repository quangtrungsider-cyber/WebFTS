"""So sanh ket qua ATWI giua HAI BO DU LIEU VUNG TROI — bang truoc/sau.

Doc hai tep `atwi_summary_all_units.csv` do `tinh_atwi_moi_co_so.py` sinh (mot
voi `--bo-vung-troi cu`, mot voi `--bo-vung-troi 20261221`) va in bang Markdown:
ATWI dinh, so mau, muc tai, va DANH DAU co so nao DOI MUC PHAN LOAI.

VI SAO LA MOT TEP RIENG chu khong go tay vao bao cao: moi con so trong bao cao
phai do script tinh. Go tay mot lan la lan sau khong ai biet con so den tu dau.

BAT BUOC dung CUNG MA cho ca hai lan chay — chi khac THAM SO `--bo-vung-troi`.
Lay so cu tu mot lan chay cu (ma khac) thi chenh lech se lan ca thay doi ma
vao, khong con do duoc rieng anh huong cua du lieu.

Chay:
  .venv/Scripts/python.exe "FTS Server/tools/so_sanh_atwi_nguon_vung_troi.py" \\
      --truoc results/atwi_thang11_nguon_cu_doi_chung \\
      --sau   results/atwi_thang11_kmz1221
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
REPO = Path(__file__).resolve().parents[2]

#: Xep hang muc tai de biet huong doi (tang hay giam).
BAC = {"normal": 0, "watch": 1, "high": 2, "critical": 3}


def doc(thu_muc: Path) -> dict[str, dict]:
    tep = thu_muc / "atwi_summary_all_units.csv"
    if not tep.exists():
        raise SystemExit(f"khong thay {tep}")
    with tep.open(encoding="utf-8-sig", newline="") as f:
        return {r["don_vi"]: r for r in csv.DictReader(f)}


def _f(x: str | None) -> float | None:
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--truoc", required=True)
    ap.add_argument("--sau", required=True)
    ap.add_argument("--ra-md", default=None,
                    help="ghi bang Markdown ra tep (mac dinh chi in)")
    a = ap.parse_args(argv)

    t, s = doc(Path(a.truoc)), doc(Path(a.sau))
    khoa = sorted(set(t) | set(s))

    dong = []
    doi_bac, moi, mat = [], [], []
    for k in khoa:
        A, B = t.get(k), s.get(k)
        aw = _f(A["ATWI_max"]) if A else None
        bw = _f(B["ATWI_max"]) if B else None
        am = int(A["so_mau"]) if A and A.get("so_mau") else None
        bm = int(B["so_mau"]) if B and B.get("so_mau") else None
        at = A["muc_tai"] if A else None
        bt = B["muc_tai"] if B else None
        if A is None:
            moi.append(k)
        elif B is None:
            mat.append(k)
        elif at != bt:
            doi_bac.append((k, at, bt))
        dong.append({
            "don_vi": k,
            "loai": (B or A)["loai"],
            "so_KSVKL": (B or A)["so_KSVKL"],
            "atwi_truoc": aw, "atwi_sau": bw,
            "mau_truoc": am, "mau_sau": bm,
            "tai_truoc": at, "tai_sau": bt,
            "doi_bac": (at != bt) if (A and B) else None,
        })

    def ft(x, hau=""):
        return "—" if x is None else (f"{x:,.2f}{hau}" if isinstance(x, float)
                                      else f"{x:,}")

    md = ["| Đơn vị | Loại | KSVKL | ATWI đỉnh trước | ATWI đỉnh sau | Δ ATWI "
          "| Mẫu trước | Mẫu sau | Mức trước | Mức sau |",
          "|---|---|---:|---:|---:|---:|---:|---:|---|---|"]
    for d in dong:
        delta = (None if d["atwi_truoc"] is None or d["atwi_sau"] is None
                 else d["atwi_sau"] - d["atwi_truoc"])
        danh = " **←đổi mức**" if d["doi_bac"] else ""
        md.append(
            f"| `{d['don_vi']}` | {d['loai']} | {d['so_KSVKL']} "
            f"| {ft(d['atwi_truoc'], ' %')} | {ft(d['atwi_sau'], ' %')} "
            f"| {'—' if delta is None else f'{delta:+,.2f}'} "
            f"| {ft(d['mau_truoc'])} | {ft(d['mau_sau'])} "
            f"| {d['tai_truoc'] or '—'} | {d['tai_sau'] or '—'}{danh} |")

    tong_truoc = sum(d["mau_truoc"] or 0 for d in dong
                     if not d["don_vi"].startswith(("VVHN", "VVHM"))
                     or "-" in d["don_vi"])
    tong_sau = sum(d["mau_sau"] or 0 for d in dong
                   if not d["don_vi"].startswith(("VVHN", "VVHM"))
                   or "-" in d["don_vi"])

    print("\n".join(md))
    print(f"\nĐổi mức phân loại: {len(doi_bac)}")
    for k, x, y in doi_bac:
        huong = "TĂNG" if BAC.get(y, 0) > BAC.get(x, 0) else "GIẢM"
        print(f"  {k:12s} {x} -> {y}   ({huong})")
    print(f"Đơn vị MỚI tính được : {moi if moi else 'không'}")
    print(f"Đơn vị MẤT           : {mat if mat else 'không'}")
    print(f"\nTổng mẫu đơn vị lá trước / sau: {tong_truoc:,} / {tong_sau:,} "
          f"({tong_sau - tong_truoc:+,})")

    if a.ra_md:
        Path(a.ra_md).write_text("\n".join(md) + "\n", encoding="utf-8")
        print(f"\nĐã ghi {a.ra_md}")

    (Path(a.sau) / "so_sanh_truoc_sau.json").write_text(
        json.dumps({"truoc": a.truoc, "sau": a.sau, "dong": dong,
                    "doi_muc": [{"don_vi": k, "truoc": x, "sau": y}
                                for k, x, y in doi_bac],
                    "don_vi_moi": moi, "don_vi_mat": mat,
                    "tong_mau_don_vi_la": {"truoc": tong_truoc, "sau": tong_sau}},
                   ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
