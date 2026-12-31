"""Đo THỜI GIAN TRÊN TẦN SỐ của từng tác vụ ATWI từ bản chép ghi âm.

    python tools/do_thoi_luong_tac_vu_atwi.py --nguon "<thư mục hồ sơ>"         --ra "FTS Server/data/thoi_luong_tac_vu_atwi.json"

Sinh căn cứ cho `baseEffortSec` trong `FTS Server/data/atwi_task_index.json`,
vốn trước nay là `system_seed` / `assumed` cho cả 15 mã.

ĐẠI LƯỢNG ĐO ĐƯỢC, nói cho đúng tên: ``dt`` = mốc giờ của lượt ĐỌC LẠI trừ mốc
giờ của lượt HUẤN LỆNH, ghép theo SỐ HIỆU tàu bay. Đó là *thời gian trên tần số*
của tác vụ — một **CẬN DƯỚI** của `baseEffortSec`, vì phần nghĩ trước khi bấm
PTT không để lại dấu vết nào trong bản chép.

BA GIỚI HẠN, đo được chứ không phỏng đoán (31/12/2026):

1. **75,1% mốc giờ có trường giây** (2.922/3.891 ô). Mốc chỉ tới phút không đo
   được thứ cỡ 8–20 s, nên chỉ lấy cặp có CẢ HAI mốc mang giây
   (:attr:`Luot.gio_co_giay`).
2. **32,9% khoảng giữa hai mốc liên tiếp bằng 0 s** — bản chép đánh dấu theo
   CỤM trao đổi chứ không theo từng lượt. Loại chúng ra thì lệch CAO (mất đúng
   các trao đổi ngắn), coi là 0 thì lệch THẤP. Vì vậy kết quả báo ra một
   KHOẢNG (`tb_can_duoi_s`–`tb_can_tren_s`), không phải một trị số.
3. **Mã GIÁM SÁT không đo được bằng nguồn này.** `SURV_SCAN`,
   `TRAFFIC_COUNT_MONITOR`, `CONFLICT_CHECK`, `STCA_RESPONSE`,
   `RUNWAY_VISUAL_SCAN` không có dấu vết trên tần số; con số chúng ra ở bảng
   dưới là ghép nhầm của regex, KHÔNG phải phép đo. Bên tiêu thụ phải loại theo
   `category`, hàm này cố ý vẫn in ra để thấy mà loại.

HAI LỖI ĐÃ MẮC KHI TỰ VIẾT LẠI BỘ ĐỌC, giữ lại để đừng ai lặp:

* Ghép "lượt tổ bay KẾ TIẾP" thay vì ghép theo số hiệu — một tần số có nhiều tàu
  bay xen kẽ nên nhiều cặp là lệnh của chiếc này với đọc lại của chiếc khác.
  Trung vị ra 33–49 s cho một huấn lệnh độ cao, phi lý rõ ràng.
* Tự dựng danh sách ứng viên: sai thứ tự tuple (`doc_het` cần
  ``(đường_dẫn, đuôi, nhãn)``) nên mọi `.docx` bị đẩy sang `doc_pdf` → 857 cảnh
  báo / 0 lượt; và mất phép lọc `TU_KHOA_TEN` của :func:`quet` nên nạp cả tài
  liệu không phải bản chép. Dùng `quet()` thì ra đúng 115 tệp.

PHẠM VI: chỉ `.docx`. `.pdf` trong `quet` (10 tệp) bị bỏ vì `pdfplumber` quá
chậm — lần chạy đầu treo hơn 20 phút không ra một dòng; `.doc` định dạng cũ
(16 tệp) vốn đã ngoài phạm vi của chính bộ trích. Số tệp bỏ qua được ghi vào
`_pham_vi` của tệp kết quả.

BẢO MẬT: không lưu, không in một dòng nội dung thoại nào. Đầu ra chỉ là số đếm.
"""
import json
import os
import re
import sys
from collections import defaultdict

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools.trich_huan_lenh_thuc_te import (  # noqa: E402
    DUOI_HO_TRO,
    MA_ATWI,
    bo_dau,
    doc_het,
    quet,
    xep_ho,
)

# DUNG `quet()` CUA CHINH BO TRICH, khong tu dung danh sach ung vien.
# Hai loi da mac khi tu dung:
#   * sai thu tu tuple — `doc_het` can (duong_dan, duoi, nhan), truyen nham
#     (dd, nhan, duoi) nen moi .docx bi day sang `doc_pdf` => 857 canh bao, 0 luot;
#   * bo mat phep loc theo TU_KHOA_TEN cua `quet` — no chi nhan tep co ten mang
#     tu khoa "chep ghi am"..., nen con 115 tep chu khong phai 857 tai lieu bat ky.
import argparse
_ap = argparse.ArgumentParser(description=__doc__)
_ap.add_argument("--nguon", required=True, help="Thư mục hồ sơ nguồn")
_ap.add_argument("--ra", required=True, help="Tệp JSON kết quả")
_a = _ap.parse_args()
NGUON = _a.nguon

ung_vien_tat_ca, chua_doc = quet(NGUON)
ung_vien = [x for x in ung_vien_tat_ca if x[1] == ".docx"]
bo_qua = {"pdf_trong_quet": sum(1 for x in ung_vien_tat_ca if x[1] == ".pdf"),
          "doc_cu_chua_doc_duoc": len(chua_doc)}
print(f"quet ra {len(ung_vien_tat_ca)} tep | lay .docx: {len(ung_vien)} | "
      f"bo qua: {bo_qua}", flush=True)

luot, canh_bao = doc_het(ung_vien)
print(f"luot doc duoc: {len(luot)} | canh bao: {len(canh_bao)}", flush=True)


def giay(g: str) -> int:
    h, p, s = (int(x) for x in g.split(":"))
    return h * 3600 + p * 60 + s


# Nhom theo tep de khong ghep xuyen ho so
theo_tep: dict[str, list] = defaultdict(list)
for x in luot:
    theo_tep[x.tep].append(x)

do: dict[str, dict] = defaultdict(
    lambda: {"dt": [], "trung_moc": 0, "moc_thieu_giay": 0, "khong_ghep": 0})
_RE_SO = re.compile(r"\b([A-Z]{2,3}\s?\d{1,4}[A-Z]?)\b")

for tep, ds in theo_tep.items():
    for i, a in enumerate(ds):
        if a.nguoi_noi.vai_tro != "kiem_soat" or a.gio is None:
            continue
        ho = xep_ho(a.noi_dung)
        if not ho:
            continue
        ma_ds = {MA_ATWI.get(h) for h in ho} - {None}
        if not ma_ds:
            continue
        # So hieu duoc goi trong chinh cau huan lenh
        goi = {m.group(1).replace(" ", "")
               for m in _RE_SO.finditer(bo_dau(a.noi_dung).upper())}
        # Luot doc lai: trong 6 luot ke tiep, vai tro to_bay, so hieu khop
        b = None
        for k in range(i + 1, min(i + 7, len(ds))):
            c = ds[k]
            if c.nguoi_noi.vai_tro != "to_bay" or c.gio is None:
                continue
            ma_c = (c.nguoi_noi.ma or "").replace(" ", "").upper()
            if goi and (ma_c in goi
                        or any(s in bo_dau(c.noi_dung).upper() for s in goi)):
                b = c
                break
        for ma in ma_ds:
            if b is None:
                do[ma]["khong_ghep"] += 1
                continue
            if not (a.gio_co_giay and b.gio_co_giay):
                do[ma]["moc_thieu_giay"] += 1
                continue
            d = giay(b.gio) - giay(a.gio)
            if d < 0:
                d += 86400
            if d == 0:
                do[ma]["trung_moc"] += 1
            elif 0 < d <= 60:
                do[ma]["dt"].append(d)

hdr = (f"{'ma ATWI':<26}{'n':>5}{'t.vi':>6}{'p25':>5}{'p75':>5}{'dt=0':>6}"
       f"{'thieu giay':>11}{'khong ghep':>11}{'can duoi–tren':>16}")
print()
print(hdr)
print("-" * len(hdr))
ket = {}
for ma in sorted(do, key=lambda m: -len(do[m]["dt"])):
    v = do[ma]
    ds2 = sorted(v["dt"])
    n0 = v["trung_moc"]
    if not ds2:
        print(f"{ma:<26}{0:>5}{'-':>6}{'-':>5}{'-':>5}{n0:>6}"
              f"{v['moc_thieu_giay']:>11}{v['khong_ghep']:>11}"
              f"{'khong do duoc':>16}")
        continue
    med = ds2[len(ds2) // 2]
    p25 = ds2[int(len(ds2) * 0.25)]
    p75 = ds2[int(len(ds2) * 0.75)]
    thap = sum(ds2) / (len(ds2) + n0)     # coi cap trung moc la 0 s
    cao = sum(ds2) / len(ds2)             # bo cap trung moc di
    print(f"{ma:<26}{len(ds2):>5}{med:>6}{p25:>5}{p75:>5}{n0:>6}"
          f"{v['moc_thieu_giay']:>11}{v['khong_ghep']:>11}"
          f"{thap:>7.1f}–{cao:<8.1f}")
    ket[ma] = {"n_do_duoc": len(ds2), "trung_vi_s": med, "p25_s": p25,
               "p75_s": p75, "so_cap_trung_moc": n0,
               "so_cap_moc_thieu_giay": v["moc_thieu_giay"],
               "so_lenh_khong_ghep_duoc": v["khong_ghep"],
               "tb_can_duoi_s": round(thap, 1), "tb_can_tren_s": round(cao, 1)}

ra = _a.ra
ket["_pham_vi"] = {"tep_docx_xet": len(ung_vien), "tep_quet_ra": len(ung_vien_tat_ca), "bo_qua": bo_qua,
                   "luot_doc_duoc": len(luot)}
json.dump(ket, open(ra, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"\nghi: {ra}")
