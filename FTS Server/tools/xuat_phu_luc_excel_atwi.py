"""Xuat phu luc Excel cho bao cao ATWI — tach bang chi tiet khoi ban Word.

    PYTHONUTF8=1 .venv/Scripts/python.exe "FTS Server/tools/xuat_phu_luc_excel_atwi.py"

VI SAO TACH: ban Word the thuc co 14 bang so lieu — qua nhieu de Tong giam doc
doc. Nguoi dung yeu cau 27/12/2026: "bang bieu va bieu do so sanh neu nhieu qua
thi cho vao phu luc excel".

Ban Word GIU lai bang dieu hanh (xep hang, ACC, khuyen nghi, han che). Phu luc
Excel mang bang CHI TIET: chuoi thoi gian, phan bo ca thang, do nhay, tac vu.

MOI CON SO doc tu `results/atwi_thang11/`, khong go tay.
"""
from __future__ import annotations

import csv
import json
import os
import sys
from collections import defaultdict

sys.stdout.reconfigure(encoding="utf-8")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                    "..", ".."))
KQ = os.path.join(REPO, "results", "atwi_thang11")
RA = os.path.join(REPO, "docs", "PhuLuc_ATWI_Thang11_2026.xlsx")
#: Chuoi thoi gian 5 phut cho 30 ngay x 46 don vi = ~542.000 hang, rieng no da
#: lam tep phinh len 16 MB — qua nang de commit va vo dung voi nguoi doc cap
#: quan ly. Tach sang tep rieng, de trong `.gitignore`, tai tao bang script nay.
RA_CHUOI = os.path.join(REPO, "docs", "PhuLuc_ATWI_ChuoiThoiGian.xlsx")

TEN_MUC = {"normal": "Bình thường", "watch": "Cần theo dõi",
           "high": "Tải cao", "critical": "Nguy cấp"}


def ngay_co() -> list[str]:
    """Thu muc con dang YYYY-MM-DD. Bo thu muc khac (vi du ban mot ngay cu)."""
    import re
    return sorted(d for d in os.listdir(KQ)
                  if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d)
                  and os.path.isdir(os.path.join(KQ, d)))


def doc(p):
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def so(x, md=None):
    try:
        return float(x)
    except (TypeError, ValueError):
        return md


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bao_cao_atwi_thang11 import GIAY_TRONG_NGAY, phan_vi  # noqa: E402


def chuoi_cat(d: str) -> list[dict]:
    """Chuoi thoi gian MOT ngay, da CAT o moc 24 gio.

    VI SAO (27/12/2026): ban ghi moi ngay dai ~30,4 gio (365 cua so) chu khong
    phai 24 gio — kich ban chay tiep cho den khi chuyen bay cuoi ha canh. Phan
    duoi cua ngay D trung voi phan dau ngay D+1, nen khong cat thi dem hai lan
    cung mot khoang thoi gian lich.

    Hau qua da do o bo ve bieu do: `ATWI_mean` cua Phan khu 4 ACC Ha Noi ra
    30,19 % trong khi bang ghi 40,37 % — lech 1,34 lan trong CUNG mot van ban.
    Phu luc nay truoc do mac y het: cot "ATWI TB" lay tu bang tom tat (tinh
    tren toan ban ghi), con phan tram phan bo muc tai dem tren ~365 cua so.
    """
    return [r for r in doc(os.path.join(KQ, d, "atwi_timeseries_by_unit.csv"))
            if so(r.get("cua_so_bat_dau_giay"), GIAY_TRONG_NGAY)
            < GIAY_TRONG_NGAY]


def tb_cat(hang_chuoi: list[dict]) -> dict:
    """{don_vi: ATWI trung binh} tinh TU CHUOI DA CAT, khong lay tu bang tom tat."""
    t, n = defaultdict(float), defaultdict(int)
    for r in hang_chuoi:
        dv, v = r.get("don_vi"), so(r.get("ATWI_percent"))
        if dv and v is not None:
            t[dv] += v
            n[dv] += 1
    return {dv: t[dv] / n[dv] for dv in n if n[dv]}


def main():
    # Ba duong dan nay doc o nhieu ham khac nhau duoi dang BIEN TOAN CUC, nen
    # cach nho nhat de chay duoc tren mot bo ket qua khac la rebind chung ngay
    # dau `main()` — khong phai luon tham so qua sau ham. Can tu 30/12/2026, khi
    # `--tach-phan-khu-app` thanh mac dinh va ket qua moi ghi sang
    # `results/atwi_thang11_phankhu/`: khong co tuy chon thi tep nay se DE LEN
    # dung phu luc cua ban bao cao da trinh.
    import argparse

    global KQ, RA, RA_CHUOI
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--thu-muc", dest="thu_muc", default=KQ,
                    help=f"thu muc ket qua ATWI (mac dinh {KQ})")
    ap.add_argument("--ra", default=RA, help=f"tep .xlsx (mac dinh {RA})")
    ap.add_argument("--ra-chuoi", dest="ra_chuoi", default=RA_CHUOI,
                    help="tep .xlsx chuoi thoi gian 5 phut")
    a = ap.parse_args()
    KQ, RA, RA_CHUOI = a.thu_muc, a.ra, a.ra_chuoi

    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    ngays = ngay_co()
    if not ngays:
        raise SystemExit(f"Khong tim thay thu muc ngay nao trong {KQ}")

    wb = Workbook()
    dam = Font(bold=True, name="Calibri", size=10)
    nen = PatternFill("solid", fgColor="1F4E79")
    trang = Font(bold=True, color="FFFFFF", name="Calibri", size=10)

    def sheet(ten, cot, hang, rong=None):
        ws = wb.create_sheet(ten[:31])
        ws.append(cot)
        for c in ws[1]:
            c.fill, c.font = nen, trang
            c.alignment = Alignment(horizontal="center", wrap_text=True)
        for r in hang:
            ws.append(r)
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = (f"A1:{get_column_letter(len(cot))}"
                              f"{len(hang) + 1}")
        for i, w in enumerate(rong or [14] * len(cot), 1):
            ws.column_dimensions[get_column_letter(i)].width = w
        return ws

    # Doc chuoi DA CAT mot lan, dung cho ca sheet 1, 2 va 3. Chuoi la nguon
    # duy nhat cua mean/p95/max — giong het `tinh()` cua bo sinh bao cao
    # (bao_cao_atwi_thang11.py dong 370-372), nen phu luc khong the lech
    # ban Word duoc nua.
    chuoi_ngay = {d: chuoi_cat(d) for d in ngays}

    # ---- 1. Tong hop tung ngay x tung co so -------------------------------
    hang = []
    for d in ngays:
        gt = defaultdict(list)
        for r in chuoi_ngay[d]:
            v = so(r.get("ATWI_percent"))
            if r.get("don_vi") and v is not None:
                gt[r["don_vi"]].append(v)
        for r in doc(os.path.join(KQ, d, "atwi_summary_all_units.csv")):
            v = gt.get(r.get("don_vi")) or []
            hang.append([
                d, r.get("don_vi"), r.get("loai"), so(r.get("so_KSVKL")),
                round(sum(v) / len(v), 2) if v else None,
                phan_vi(v, 0.95) if v else None,
                round(max(v), 2) if v else None,
                TEN_MUC.get(r.get("muc_tai"), r.get("muc_tai")),
                so(r.get("so_tau_bay")), so(r.get("tai_tuyet_doi_gio")),
                r.get("gio_dinh_VN"),
            ])
    sheet("1-Tung ngay", ["Ngày", "Đơn vị", "Loại", "KSVKL", "ATWI TB (%)",
                          "p95 (%)", "Đỉnh (%)", "Mức tải", "Số chuyến",
                          "Giờ công", "Giờ đỉnh (VN)"],
          hang, [11, 13, 14, 7, 11, 9, 9, 13, 10, 9, 17])
    print(f"  1-Tung ngay        : {len(hang):,} dòng")

    # ---- 2. Phan bo ca thang theo muc tai ---------------------------------
    cs = defaultdict(lambda: defaultdict(int))
    tong = defaultdict(int)
    ngay_cham = defaultdict(set)
    tb = defaultdict(list)
    for d in ngays:
        for dv, v in tb_cat(chuoi_ngay[d]).items():
            tb[dv].append(v)
        for r in chuoi_ngay[d]:
            dv = r.get("don_vi")
            v = so(r.get("ATWI_percent"))
            if dv is None or v is None:
                continue
            m = ("critical" if v >= 85 else "high" if v >= 75
                 else "watch" if v >= 60 else "normal")
            cs[dv][m] += 1
            tong[dv] += 1
            if m == "critical":
                ngay_cham[dv].add(d)

    hang = []
    for dv in sorted(tong, key=lambda k: -(sum(tb[k]) / len(tb[k]) if tb[k] else 0)):
        n = tong[dv] or 1
        t = tb[dv]
        hang.append([
            dv,
            round(cs[dv]["critical"] * 100 / n, 2),
            round(cs[dv]["high"] * 100 / n, 2),
            round(cs[dv]["watch"] * 100 / n, 2),
            round(cs[dv]["normal"] * 100 / n, 2),
            len(ngay_cham[dv]), len(ngays),
            round(sum(t) / len(t), 2) if t else None,
            round(min(t), 2) if t else None,
            round(max(t), 2) if t else None,
            n,
        ])
    sheet("2-Phan bo ca thang",
          ["Đơn vị", "Nguy cấp (%)", "Tải cao (%)", "Cần theo dõi (%)",
           "Bình thường (%)", "Số ngày chạm Nguy cấp", "Tổng số ngày",
           "ATWI TB tháng (%)", "Thấp nhất", "Cao nhất", "Số cửa sổ"],
          hang, [13, 12, 11, 14, 14, 17, 11, 15, 10, 10, 11])
    print(f"  2-Phan bo ca thang : {len(hang)} đơn vị")

    # ---- 3. Chuoi thoi gian day du ----------------------------------------
    hang = []
    for d in ngays:
        for r in chuoi_ngay[d]:
            hang.append([d, r.get("don_vi"), r.get("cua_so_bat_dau_UTC"),
                         so(r.get("ATWI_percent")),
                         so(r.get("ATWI_percent_dac_ta")),
                         so(r.get("so_tau_bay")), so(r.get("tong_tai_giay"))])
    chuoi_hang = hang

    # ---- 4. Do nhay ban kinh CTR ------------------------------------------
    hang = []
    for d in ngays:
        for r in doc(os.path.join(KQ, d, "atwi_do_nhay_ban_kinh_ctr.csv")):
            hang.append([d] + [r.get(k) for k in r])
    if hang:
        cot = ["Ngày"] + list(doc(os.path.join(KQ, ngays[0],
                                               "atwi_do_nhay_ban_kinh_ctr.csv"))[0])
        sheet("4-Do nhay ban kinh", cot, hang)
        print(f"  4-Do nhay ban kinh : {len(hang)} dòng")

    # ---- 5. Nguon va cach tai lap -----------------------------------------
    ws = wb.create_sheet("5-Nguon so lieu")
    for r in [
        ["PHỤ LỤC SỐ LIỆU — BÁO CÁO ATWI THÁNG 11/2026"],
        [],
        ["Phạm vi", f"{len(ngays)} ngày: {ngays[0]} … {ngays[-1]}"],
        ["Số đơn vị", f"{len(tong)} (21 sân bay + 2 ACC + 11 phân khu + nhánh TWR/APP)"],
        ["Nguồn số liệu", "results/atwi_thang11/<YYYY-MM-DD>/"],
        [],
        ["CÁCH TÁI LẬP"],
        ["1. Sinh kịch bản", 'FTS Server/scenario/_gen_toan_quoc_thang11.py'],
        ["2. Chạy mô phỏng", 'FTS Server/scenario/thang11_atwi/_chay_ca_thang.py --song-song 8'],
        ["3. Tính ATWI", 'FTS Server/tools/tinh_atwi_moi_co_so.py --track <...>'],
        ["4. Sinh báo cáo", 'FTS Server/tools/bao_cao_atwi_thang11.py'],
        ["5. Phụ lục này", 'FTS Server/tools/xuat_phu_luc_excel_atwi.py'],
        [],
        ["GIỚI HẠN — đọc trước khi dùng số"],
        ["Mô hình", "atwi-model-vietnam-default-draft, approvedForKpi = FALSE"],
        ["Trọng số tác vụ", "15/15 ở mức evidenceLevel = assumed, chưa bấm giờ thực tế"],
        ["Tải PLC", "27/33 nhóm tác vụ trong MANOP chưa có mã — con số là CẬN DƯỚI"],
        ["HANDOFF_COORD", "một đơn giá 15,0 s cho ba cơ chế: thoại VCCS, BPD điện tử, AIDC"],
        ["Cột Mức tải", "phân theo ATWI đỉnh — chỉ số nhạy nhất với thời điểm hiệp đồng "
                        "(lệch tới 25,5%). Thứ hạng theo ATWI trung bình thì vững."],
        ["Vùng trời", "KMZ VATM 21/12/2026; đa giác Cát Bi/Vân Đồn lệch AIP (xem "
                      "docs/DOI_CHIEU_AIP_VUNGTROI.md)"],
        ["Cắt 24 giờ", "Bản ghi mỗi ngày dài ~30,4 giờ (chạy tiếp tới khi chuyến cuối "
                       "hạ cánh). Mọi con số chỉ tính trên 288 cửa sổ nằm trong 24 giờ "
                       "lịch — không cắt thì phần đuôi ngày D trùng phần đầu ngày D+1."],
        ["Ô trống ở sheet 1", "28/1.380 hàng (Rạch Giá, Vân Đồn, Tuy Hoà) trống cột ATWI: "
                              "những ngày đó toàn bộ hoạt động của sân rơi vào phần đuôi "
                              "sau mốc 24 giờ, tức thuộc ngày hôm sau. KHÔNG phải mất dữ liệu."],
    ]:
        ws.append(r)
    ws["A1"].font = Font(bold=True, size=13)
    for c in ("A7", "A14"):
        ws[c].font = Font(bold=True, size=11)
    ws.column_dimensions["A"].width = 19
    ws.column_dimensions["B"].width = 95
    for row in ws.iter_rows(min_col=2, max_col=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")

    del wb["Sheet"]
    wb.save(RA)
    print(f"\nDa ghi {RA}  ({os.path.getsize(RA) / 1024:,.0f} KB, "
          f"{len(wb.sheetnames)} sheet)")


if __name__ == "__main__":
    # Doc tham so NGAY TRONG `main()` — xem chu thich o do. Truoc 30/12/2026 cho
    # nay tung co MOT KHOI argparse THU HAI: hai phien cung them tuy chon cho
    # cung mot viec, auto-merge giu ca hai, va khoi o day chay TRUOC nen nuot mat
    # `--ra-chuoi` (lenh co co do bao "unrecognized arguments"). Gop lam mot.
    main()
