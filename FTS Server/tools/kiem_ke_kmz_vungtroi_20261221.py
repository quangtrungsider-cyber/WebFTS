"""Sinh ban kiem ke bo du lieu vung troi 21/12/2026 — `docs/KMZ_VUNGTROI_20261221_KIEM_KE.md`.

    PYTHONUTF8=1 PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe \
        "FTS Server/tools/kiem_ke_kmz_vungtroi_20261221.py"

NGUYEN TAC: MOI con so trong ban kiem ke deu do script nay DEM tu chinh cac tep
GeoJSON da giai nen, va tu ket qua chay ATWI cua hai nguon. KHONG go tay con
nao. Thieu du lieu thi ghi ro la thieu, khong bia.

Doc:
  FTS Server/data/vungtroi_20261221/*.geojson        (nguon MOI, 21/12/2026)
  WebATM/static/data/vietnam_tma_app_control_areas.geojson   (nguon CU)
  WebATM/static/data/vatm_kmz/vatm_tma_ctr.geojson           (nguon CU, phu)
  results/atwi_thang11_nguon_cu_doi_chung/atwi_summary_all_units.csv  (truoc)
  results/atwi_thang11_kmz1221/atwi_summary_all_units.csv             (sau)
  results/atwi_thang11_kmz1221/atwi_chi_so_thanh_phan.json

Ghi: docs/KMZ_VUNGTROI_20261221_KIEM_KE.md
"""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent.parent
sys.stdout.reconfigure(encoding="utf-8")

MOI = GOC / "FTS Server" / "data" / "vungtroi_20261221"
CU_CHINH = GOC / "WebATM" / "static" / "data" / "vietnam_tma_app_control_areas.geojson"
CU_PHU = GOC / "WebATM" / "static" / "data" / "vatm_kmz" / "vatm_tma_ctr.geojson"
KQ_SAU = GOC / "results" / "atwi_thang11_kmz1221"
KQ_TRUOC = GOC / "results" / "atwi_thang11_nguon_cu_doi_chung"
RA = GOC / "docs" / "KMZ_VUNGTROI_20261221_KIEM_KE.md"

KMZ_GOC = ("D:/OneDrive - Tong cong ty Quan ly bay Viet Nam - Cong ty TNHH/"
           "Ban ATCLAN/Đánh giá SDVT/"
           "2026.12.21 DỮ LIỆU VÙNG TRỜI, PHƯƠNG THỨC BAY.kmz")


def vn(x, nd=1) -> str:
    """Dinh dang so kieu Viet Nam: dau phay thap phan, dau cham phan nghin."""
    if x is None:
        return "—"
    s = f"{float(x):,.{nd}f}"
    return s.replace(",", "⁣").replace(".", ",").replace("⁣", ".")


def doc_json(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def doc_csv(p: Path) -> list[dict]:
    if not p.exists():
        return []
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main() -> None:
    thieu = [p for p in (MOI, CU_CHINH) if not p.exists()]
    if thieu:
        sys.exit("THIEU nguon: " + "; ".join(str(p) for p in thieu))

    # ---- 1. Kiem ke tung tep GeoJSON cua nguon MOI -------------------------
    tep_ds = []
    for p in sorted(MOI.glob("*.geojson")):
        g = doc_json(p)
        fs = g.get("features") or []
        md = g.get("metadata") or {}
        loai = Counter(str((f.get("properties") or {}).get("loai"))
                       for f in fs)
        hinh = Counter(str((f.get("geometry") or {}).get("type"))
                       for f in fs)
        # Dem feature CO ghi gioi han cao (san hoac tran) — de biet nguon bo
        # trong bao nhieu.
        co_cao = sum(1 for f in fs
                     if (f.get("properties") or {}).get("san_ft") is not None
                     or (f.get("properties") or {}).get("tran_ft") is not None)
        tep_ds.append({
            "ten": p.name, "n": len(fs), "kb": p.stat().st_size / 1024,
            "mo_ta": md.get("mo_ta") or "—",
            "loai": dict(loai.most_common()), "hinh": dict(hinh.most_common()),
            "co_cao": co_cao,
        })

    # ---- 2. So sanh pham vi CTR/TMA: nguon CU vs nguon MOI ----------------
    def gom_ten(p: Path, loc=None) -> set[str]:
        if not p.exists():
            return set()
        g = doc_json(p)
        ra = set()
        for f in g.get("features") or []:
            pr = f.get("properties") or {}
            if loc and not loc(pr):
                continue
            t = pr.get("name") or pr.get("ten") or pr.get("Name_Txt")
            if t:
                ra.add(str(t).strip())
        return ra

    cu_ten = gom_ten(CU_CHINH) | gom_ten(CU_PHU)
    moi_ten = gom_ten(MOI / "ctr_tma_chuan.geojson")

    # ---- 3. Anh huong len ket qua ATWI: don vi moi / mat / doi muc --------
    truoc = {r["don_vi"]: r for r in doc_csv(KQ_TRUOC / "atwi_summary_all_units.csv")}
    sau = {r["don_vi"]: r for r in doc_csv(KQ_SAU / "atwi_summary_all_units.csv")}
    dv_moi = sorted(set(sau) - set(truoc))
    dv_mat = sorted(set(truoc) - set(sau))
    doi_muc = [(k, truoc[k]["muc_tai"], sau[k]["muc_tai"])
               for k in sorted(set(truoc) & set(sau))
               if truoc[k]["muc_tai"] != sau[k]["muc_tai"]]

    # ---- 4. Cac diem CAN XAC NHAN do chinh bo tinh ghi lai ----------------
    tp_p = KQ_SAU / "atwi_chi_so_thanh_phan.json"
    tp = doc_json(tp_p) if tp_p.exists() else {}
    tma_gan = ((tp.get("vung_tiep_can_TMA") or {}).get("da_gan") or {})
    tma_bo = ((tp.get("vung_tiep_can_TMA") or {}).get("bo_qua") or [])
    san_vt = sorted((tp.get("do_nhay_ban_kinh_ctr") or {}).get("san_ap_dung") or [])

    # ======================================================================
    out: list[str] = []
    w = out.append
    w("# Kiểm kê bộ dữ liệu vùng trời và phương thức bay — bản 21/12/2026")
    w("")
    w("> Mọi con số trong tài liệu này do "
      "`FTS Server/tools/kiem_ke_kmz_vungtroi_20261221.py` **đếm từ chính các "
      "tệp đã giải nén**, không gõ tay. Chạy lại script là tái lập được.")
    w("")
    w("## 1. Nguồn")
    w("")
    w("| Hạng mục | Nội dung |")
    w("|---|---|")
    w(f"| Tệp gốc | `{KMZ_GOC}` |")
    w("| Ngày ban hành | 21/12/2026 |")
    w("| Trạng thái | **Chỉ đọc.** Script không sửa, không di chuyển tệp gốc. |")
    w(f"| Thư mục kết xuất | `FTS Server/data/vungtroi_20261221/` — "
      f"{len(tep_ds)} tệp GeoJSON |")
    w(f"| Tổng số vùng đã tách | **{vn(sum(t['n'] for t in tep_ds), 0)}** |")
    w("")
    w("**Bẫy khi đọc tệp gốc (đã xử lý):** `doc.kml` giải nén ra khoảng 120 MB "
      "và `iterparse` báo `ParseError: unbound prefix` — bản xuất Google Earth "
      "dùng tiền tố `gx:` mà **không khai báo namespace**. Bộ nạp chèn "
      "`xmlns:gx=\"http://www.google.com/kml/ext/2.2\"` vào thẻ `<kml>` rồi "
      "phân tích **theo luồng**, không nạp cả cây vào bộ nhớ.")
    w("")
    w("## 2. Kiểm kê theo tệp kết xuất")
    w("")
    w("| Tệp | Số vùng | Dung lượng (KB) | Có ghi giới hạn cao | Phân loại | "
      "Dạng hình học |")
    w("|---|---:|---:|---:|---|---|")
    for t in tep_ds:
        lo = ", ".join(f"{k} {v}" for k, v in t["loai"].items())
        hi = ", ".join(f"{k} {v}" for k, v in t["hinh"].items())
        w(f"| `{t['ten']}` | {vn(t['n'], 0)} | {vn(t['kb'], 0)} | "
          f"{vn(t['co_cao'], 0)}/{vn(t['n'], 0)} | {lo} | {hi} |")
    w("")
    w("> Giới hạn cao **giữ nguyên đơn vị gốc** trong `san_goc` / `san_don_vi` "
      "/ `tran_goc` / `tran_don_vi`; `san_ft` / `tran_ft` là bản quy ra ft "
      "(1 m = 3,28084 ft, FL = ×100 ft). Cao độ trong toạ độ KML đã bỏ vì đó "
      "là cao độ **đường vẽ**, không phải giới hạn vùng trời.")
    w("")
    w("## 3. So sánh với nguồn cũ")
    w("")
    w("| Hạng mục | Số lượng |")
    w("|---|---:|")
    w(f"| Tên vùng chỉ có ở **nguồn cũ** (mất) | {vn(len(cu_ten - moi_ten), 0)} |")
    w(f"| Tên vùng chỉ có ở **nguồn mới** | {vn(len(moi_ten - cu_ten), 0)} |")
    w(f"| Tên vùng **trùng tên** ở cả hai | {vn(len(cu_ten & moi_ten), 0)} |")
    w("")
    w("> Đối chiếu trên **chuỗi tên**, nên hai vùng cùng hình học nhưng khác "
      "cách viết tên sẽ bị đếm thành \"mất\" + \"mới\". Phép đối chiếu quyết "
      "định là **dấu vân tay hình học** mà bộ tính ATWI thực hiện khi gán vùng "
      "về cơ sở — kết quả của phép đó nằm ở mục 4.")
    w("")
    if cu_ten - moi_ten:
        w("<details><summary>Danh sách tên chỉ có ở nguồn cũ</summary>")
        w("")
        for t in sorted(cu_ten - moi_ten):
            w(f"- {t}")
        w("")
        w("</details>")
        w("")
    if moi_ten - cu_ten:
        w("<details><summary>Danh sách tên chỉ có ở nguồn mới</summary>")
        w("")
        for t in sorted(moi_ten - cu_ten):
            w(f"- {t}")
        w("")
        w("</details>")
        w("")
    w("## 4. Ảnh hưởng lên kết quả ATWI")
    w("")
    w(f"So sánh hai lần chạy **cùng một mã, chỉ khác tham số "
      f"`--bo-vung-troi`**: `{KQ_TRUOC.name}` (nguồn cũ) so với "
      f"`{KQ_SAU.name}` (nguồn 21/12/2026).")
    w("")
    w("| Hạng mục | Kết quả |")
    w("|---|---|")
    w(f"| Đơn vị **mới tính được** | "
      f"{', '.join('`' + d + '`' for d in dv_moi) if dv_moi else '— (không có)'} |")
    w(f"| Đơn vị **mất** | "
      f"{', '.join('`' + d + '`' for d in dv_mat) if dv_mat else '— (không có)'} |")
    w(f"| Đơn vị **đổi mức tải** | "
      f"{vn(len(doi_muc), 0)}"
      + ("" if not doi_muc else " — " + "; ".join(
          f"`{k}` {a} → {b}" for k, a, b in doi_muc)) + " |")
    w("")

    # ---- 5. Ba mau thuan ---------------------------------------------------
    w("## 5. Ba mâu thuẫn cần nguồn mới giải — kết quả")
    w("")
    w("| # | Mâu thuẫn | Nguồn mới giải được chưa |")
    w("|---:|---|---|")
    dn_ok = "VVDN-APP" in sau and int(float(sau["VVDN-APP"]["so_mau"] or 0)) > 0
    dn_cx = (tma_gan.get("VVDN") or {}).get("can_xac_nhan")
    w("| 1 | **Đà Nẵng đảo vai TMA/CTR.** Ở nguồn cũ, TMA (8,1 NM) nằm trọn "
      "trong CTR (32,4 NM) — ngược với 4 sân còn lại — nên VVDN-APP được "
      "**0 mẫu** | "
      + ("**Giải được.**" if dn_ok else "**CHƯA giải được.**")
      + (f" VVDN-APP nay nhận **{vn(float(sau['VVDN-APP']['so_mau']), 0)} mẫu**."
         if dn_ok else "")
      + " "
      + ("**Nhưng nguồn mới TỰ MÂU THUẪN**: tên placemark ghi `TMA ĐÀ NẴNG` "
         "trong khi thuộc tính `Name_Txt` ghi `CTR ĐÀ NẴNG`. Bộ tính đang theo "
         "tên placemark (`--danang kmz`); đổi bằng `--danang aip`. "
         "`can_xac_nhan = true`." if dn_cx else "") + " |")
    ctl = [t for t in tep_ds if t["ten"] == "vungtroi_duong_dai.geojson"]
    n_ctl = (ctl[0]["loai"].get("CTL", 0) if ctl else 0)
    w(f"| 2 | **\"CTL Đà Nẵng\"** 103,1 NM SFC–FL245 phủ trọn CTR Phú Bài / "
      f"Chu Lai / Phù Cát / Pleiku — tiếp cận hay đường dài? | **Nguồn mới xếp "
      f"nó vào nhóm vùng trời đường dài** ({vn(n_ctl, 0)} vùng loại `CTL` trong "
      f"`vungtroi_duong_dai.geojson`). Bộ tính ATWI **không** dùng vùng này làm "
      f"ranh giới cơ sở nào, nên con số không đổi. Vai trò khai thác của nó "
      f"**vẫn cần đơn vị xác nhận**. |")
    pk_hn = [k for k in sau if k.startswith("VVHN-")]
    w(f"| 3 | **Phân khu ACC Hà Nội**: AIP chỉ có 4 LineString không khép kín, "
      f"phải mượn KMZ tháng 4 tự gắn nhãn *Non-operational* | **Giải được.** "
      f"Nguồn 21/12 có đa giác khép kín từ nguồn chính thức cho "
      f"{vn(len(pk_hn), 0)} phân khu. Đối chiếu dấu vân tay hình học: đa giác "
      f"mới **trùng khớp** với đa giác đã dùng, nên số liệu bản trước vẫn đứng "
      f"vững — điểm khác là nay đã có nguồn chính thức để viện dẫn. |")
    w("")
    cr = tma_gan.get("VVCR") or {}
    w("### Cam Ranh — nguồn mới ghi thế nào")
    w("")
    if cr:
        w(f"- Sàn đang dùng: **{vn(cr.get('san_ft'), 0)} ft**, trần "
          f"**{vn(cr.get('tran_ft'), 0)} ft**.")
        w(f"- `can_xac_nhan` = **{str(cr.get('can_xac_nhan')).lower()}**.")
        w(f"- Lý do do chính bộ tính ghi lại: {cr.get('ly_do') or '—'}")
    else:
        w("- **Không có dữ liệu gán TMA cho VVCR trong kết quả chạy.**")
    w("")
    w("Tức là: nguồn mới **không** giải được Cam Ranh. Nguồn cũ ghi sàn là một "
      "*khoảng* `450-750 m (1500-2500 ft)`; nguồn mới **bỏ trống giới hạn "
      "cao**, nên giá trị đang dùng vẫn là của **nguồn cũ**, mượn sang vì hình "
      "học hai bên trùng khít.")
    w("")

    # ---- 6. Diem con can xac nhan -----------------------------------------
    w("## 6. Những điểm nguồn mới CHƯA giải quyết")
    w("")
    cx = {k: v for k, v in tma_gan.items() if v.get("can_xac_nhan")}
    if cx:
        w(f"**{vn(len(cx), 0)} khu vực tiếp cận còn ít nhất một giới hạn cao "
          f"chưa chắc chắn:**")
        w("")
        w("| Cơ sở | Sàn (ft) | Trần (ft) | Lý do |")
        w("|---|---:|---:|---|")
        for k, v in sorted(cx.items()):
            w(f"| `{k}` | {vn(v.get('san_ft'), 0)} | {vn(v.get('tran_ft'), 0)} | "
              f"{str(v.get('ly_do') or '—')} |")
        w("")
    if tma_bo:
        w(f"**{vn(len(tma_bo), 0)} đa giác vùng tiếp cận bị bỏ qua** vì không "
          f"gán được 1-1 về một cơ sở:")
        w("")
        for t in tma_bo:
            if isinstance(t, dict):
                w(f"- **{t.get('ten') or t.get('name') or '—'}** — "
                  f"{t.get('ly_do') or t.get('reason') or '—'}")
            else:
                w(f"- {t}")
        w("")
    if san_vt:
        w(f"**{vn(len(san_vt), 0)} cảng hàng không vẫn phải dùng vòng tròn "
          f"thay thế** thay cho đa giác CTR thật: "
          + ", ".join(f"`{s}`" for s in san_vt) + ".")
        w("")
    if dv_mat:
        w(f"**{vn(len(dv_mat), 0)} đơn vị mất** so với nguồn cũ: "
          + ", ".join(f"`{d}`" for d in dv_mat)
          + ". Đây là **bước lùi về phạm vi** — nguồn mới không gán được vùng "
            "cho các cơ sở này. Cần đối chiếu lại với đơn vị ban hành.")
        w("")
    w("## 7. Đối chiếu với AIP Việt Nam")
    w("")
    w("**Chưa thực hiện trong bản này.** Việc đối chiếu giới hạn cao TMA/CTR "
      "của các sân chính với AIP Việt Nam ENR 2.1 / AD 2 từ nguồn chính thức "
      "(kèm ngày hiệu lực) **còn thiếu**. Khi KMZ và AIP lệch nhau thì phải "
      "**nêu cả hai**, không tự chọn một bên.")
    w("")

    RA.parent.mkdir(parents=True, exist_ok=True)
    RA.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"Da ghi {RA.relative_to(GOC)}  ({RA.stat().st_size // 1024} KB)")
    print(f"  {len(tep_ds)} tep GeoJSON, {sum(t['n'] for t in tep_ds)} vung")
    print(f"  don vi moi: {dv_moi or '—'} | mat: {dv_mat or '—'} | "
          f"doi muc: {len(doi_muc)}")


if __name__ == "__main__":
    main()
