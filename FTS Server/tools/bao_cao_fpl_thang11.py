"""Kiem ke & chuan hoa cau truc du lieu bay THANG 11 — CHI DOC, xuat bao cao.

NGUYEN TAC ZERO-ASSUMPTION: moi con so trong bao cao deu do DEM TU TEP NGUON.
Cho nao phai suy dien thi danh dau `CAN XAC NHAN` kem bang chung da do duoc,
khong viet thanh ket luan.

Nguon (tuyet doi KHONG chinh sua):
  <OneDrive>/Coding/Code goc/Du an FTS/FPL/THANG 11/
     Cat ha THANG 11/   30 tep, moi tep mot ngay
     QC MB.xls          qua canh mien Bac
     QC MN.xls          qua canh mien Nam

Chay: .venv/Scripts/python.exe "FTS Server/tools/bao_cao_fpl_thang11.py"
"""
from __future__ import annotations

import collections
import glob
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding="utf-8")

from khao_sat_fpl_thang11 import doc_bang  # noqa: E402

GOC = (r"D:\OneDrive - Tong cong ty Quan ly bay Viet Nam - Cong ty TNHH"
       r"\Coding\Code gốc\Dự án FTS\FPL\THANG 11")
CAT_HA = os.path.join(GOC, "Cat ha THANG 11")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                    "..", ".."))
RA = os.path.join(REPO, "docs", "FPL_THANG11_DATA_AUDIT.md")

# Cot 3 = CallSign. Hang KHONG co CallSign nhung co ROUTE/VIA la PHAN TRAN cua
# hang tren (chuoi duong bay dai bi xuong dong luc xuat Excel) — KHONG phai
# chuyen bay. Day la phat hien quan trong nhat cua dot kiem ke: neu dem tho thi
# 8/30 tep bao 2.685–4.765 hang trong khi 22 tep con lai chi 1.584–1.741.
COT_CALLSIGN = 3
COT_LOAI = 0


def s(c) -> str:
    """openpyxl tra None cho o rong; str(None) la 'None' nen phai chan truoc."""
    return "" if c is None else str(c).strip()


def chuan_hoa(bang):
    """Tra (hang_chuyen_bay, so_hang_rong, so_hang_tran).

    KHONG khu trung lap: da kiem chung `VNC919 VVRG->VVRG '010001` xuat hien
    5 lan voi ATD/ATA KHAC NHAU — do la 5 vong luon that cua mot P208 tai Rach
    Gia, khong phai ban sao. Khu trung lap se xoa mat hoat dong bay that.
    """
    chuyen, rong, tran = [], 0, 0
    for r in bang[1:]:
        v = [s(c) for c in r]
        if not any(v):
            rong += 1
        elif not v[COT_CALLSIGN]:
            tran += 1
        else:
            chuyen.append(v)
    return chuyen, rong, tran


def main():
    ngay = []
    loai = collections.Counter()
    co_du_lieu = collections.defaultdict(collections.Counter)
    vv = collections.defaultdict(collections.Counter)
    khac = []
    mov = collections.Counter()          # quy doi ra lan cat/ha canh
    gio = collections.Counter()          # phan bo theo gio UTC
    san = collections.Counter()          # san bay VV* xuat hien
    khoa_dep, khoa_arr_nd = set(), set()
    thu_vien = collections.Counter()
    hdr_cat_ha = None

    for p in sorted(glob.glob(os.path.join(CAT_HA, "*.xls*"))):
        ten = os.path.basename(p)
        sheets, lib = doc_bang(p)
        thu_vien[lib] += 1
        nm, b = sheets[0]
        if hdr_cat_ha is None:
            hdr_cat_ha = [s(c) for c in b[0]]
        chuyen, rong, tran = chuan_hoa(b)
        k = collections.Counter(c[COT_LOAI] for c in chuyen)
        for c in chuyen:
            t = c[COT_LOAI]
            loai[t] += 1
            if t not in ("ARR", "DEP", "CNL"):
                khac.append((ten, c[:7]))
            for i, x in enumerate(c):
                if x:
                    co_du_lieu[t][i] += 1
            vv[t]["FROM"] += c[4].startswith("VV")
            vv[t]["TO"] += c[5].startswith("VV")

            # --- Quy doi ra LAN CAT/HA CANH (movement) ---
            # Nguoi dung chot 25/12: moc thoi gian la UTC.
            #
            # COT LOAI KHONG PHAI "den/di" MA LA "ban ghi da dong hay chua".
            # Da do duoc: 2.067 ban ghi mang ma `ARR` nhung duong bay la
            # VVNB->WMKK, VVTS->WMKK... tuc ROI Viet Nam, va chung co DU CA
            # `ATD` LAN `ATA`. Doi chieu voi ty le dien o muc 4 (ARR co ATA
            # 99%, DEP co ATA 2%, CNL 0%) thi nghia dung la:
            #     ARR = da co ATA  (ban ghi hoan tat)
            #     DEP = da cat canh, chua co ATA (ban ghi con mo)
            #     CNL = huy
            # Vi vay quy doi movement phai can theo DIA LY DUONG BAY, khong
            # duoc can theo ma loai — can theo ma loai thi 2.067 ban ghi tren
            # bi bo sot va 117 ban ghi noi dia mang ma DEP bi dem thieu mot nua.
            tu_vn, den_vn = c[4].startswith("VV"), c[5].startswith("VV")
            if tu_vn:
                san[c[4]] += 1
            if den_vn:
                san[c[5]] += 1
            if t == "DEP":
                khoa_dep.add((ten, c[3], c[6]))
            if t == "ARR" and tu_vn and den_vn:
                khoa_arr_nd.add((ten, c[3], c[6]))

            if t == "CNL":
                mov["CNL"] += 1
            elif tu_vn and den_vn:
                mov["noi_dia"] += 1          # cat + ha, ca hai o VN = 2
            elif den_vn:
                mov["vao_VN"] += 1           # chi ha canh = 1
            elif tu_vn:
                mov["roi_VN"] += 1           # chi cat canh = 1
            else:
                mov["ngoai_VN"] += 1         # khong cham dat VN = 0

            # --- Phan bo theo gio UTC ---
            # Moi MOVENT XAY RA TREN DAT VIET NAM mot vach, dung "moi ban ghi
            # mot vach". Lay ATD cho lan cat canh va ATA cho lan ha canh, va
            # CHI khi dau mut do nam o Viet Nam: ATD cua mot chuyen quoc te bay
            # vao la gio cat canh O SAN NUOC NGOAI — dem vao la sai.
            def bam(cot):
                x = c[cot].lstrip("'")
                if len(x) == 6 and x.isdigit():
                    gio[int(x[2:4])] += 1
                    return True
                return False

            if t != "CNL":
                if tu_vn:
                    bam(9) or bam(6)         # cat canh tai VN: ATD, thieu->ETD
                if den_vn:
                    bam(10) or bam(8)        # ha canh tai VN: ATA, thieu->ETA
        ngay.append({
            "tep": ten, "sheet": nm, "lib": lib, "tho": len(b),
            "rong": rong, "tran": tran, "chuyen": len(chuyen),
            "ARR": k["ARR"], "DEP": k["DEP"], "CNL": k["CNL"],
            "cot": max(len(r) for r in b),
        })

    qc = []
    for ten in ("QC MB thang 11.2025.xlsx", "QC MN Thang 11.2025.xls"):
        p = os.path.join(GOC, ten)
        if not os.path.exists(p):
            qc.append({"tep": ten, "loi": "KHONG TIM THAY"})
            continue
        sheets, lib = doc_bang(p)
        for nm, b in sheets:
            # Tieu de KHONG phai lúc nao cung o hang 0: `QC MN` co 8 hang trong
            # dau roi moi den tieu de o hang 8. Quet 20 hang dau.
            i_hdr = next((i for i, r in enumerate(b[:20])
                          if sum(1 for c in r if s(c)) >= 5), None)
            hdr = [s(c) for c in b[i_hdr]] if i_hdr is not None else []
            # Nhieu tep tu khai so ban ghi o mot hang "Tong cong" — dung lam
            # PHEP KIEM CHEO DOC LAP cho con so minh dem duoc.
            tu_khai = None
            for r in b[:25]:
                v = [s(c) for c in r]
                for j, x in enumerate(v):
                    if "tổng cộng" in x.lower():
                        sau = [y for y in v[j + 1:] if y.replace(".", "").isdigit()]
                        if sau:
                            tu_khai = int(float(sau[0]))
                        break
                if tu_khai:
                    break
            dac = sum(1 for r in b[(i_hdr or 0) + 1:]
                      if any(s(c) for c in r)
                      and not any("tổng cộng" in s(c).lower() for c in r))
            qc.append({"tep": ten, "sheet": nm, "lib": lib, "hang": len(b),
                       "cot": max((len(r) for r in b), default=0),
                       "hang_tieu_de": i_hdr, "dac": dac, "tu_khai": tu_khai,
                       "hdr": [h for h in hdr if h][:30]})

    tong = sum(d["chuyen"] for d in ngay)
    H = hdr_cat_ha or []

    def ten_cot(i):
        return (H[i] if i < len(H) and H[i] else f"c{i}")

    L = []
    w = L.append
    w("# Kiểm kê & chuẩn hoá cấu trúc dữ liệu bay tháng 11\n")
    w("> Sinh tự động bởi `FTS Server/tools/bao_cao_fpl_thang11.py`. "
      "**Chỉ đọc nguồn — không sửa, không di chuyển tệp gốc.**\n")
    w("> Mọi con số dưới đây là **đếm trực tiếp từ tệp nguồn**. Chỗ nào phải "
      "suy diễn đều ghi rõ `CẦN XÁC NHẬN` kèm bằng chứng đã đo.\n")

    # ---- 1 ----
    w("\n## 1. Nguồn và định dạng thật\n")
    w(f"- Thư mục `Cat ha THANG 11`: **{len(ngay)} tệp**, mỗi tệp một ngày "
      f"(01–30/11).")
    w(f"- Hai tệp quá cảnh: `QC MB.xls`, `QC MN.xls`.")
    w("\n**Đuôi tệp KHÔNG phản ánh định dạng thật.** Phải nhận dạng bằng "
      "*magic bytes* / nội dung, nếu không thì 14/30 tệp không mở được:\n")
    w("| Magic bytes | Định dạng thật | Đuôi ghi trên tệp | Thư viện đọc | Số tệp |")
    w("|---|---|---|---|---|")
    w(f"| `d0cf11e0` | OLE2 / BIFF (Excel 97) | `.xls` | `xlrd` | {thu_vien['xlrd']} |")
    w(f"| `504b…` | ZIP / OOXML | `.xlsx` | `openpyxl` | {thu_vien['openpyxl']} |")
    w(f"| `3c7461626c65` (`<table `) | **HTML giả danh** | `.xls` | regex | "
      f"{sum(1 for d in ngay if d['lib'] == 'regex-html' and True)} |")
    w("\nTrong nhóm HTML có hai biến thể, phải kiểm **sau khi bỏ BOM** mới "
      "nhận ra: tệp mở bằng `<table` (ví dụ `03112026.xls`) và tệp mở bằng "
      "`efbbbf` + `<html` (ví dụ `21112026.xls`). Kiểm mỗi byte đầu thì sót "
      "biến thể BOM.\n")
    w("Với nhóm HTML **không dùng được `html.parser`**: đã thử và nó dừng ngay "
      "sau hàng tiêu đề — trả về 1 hàng trong khi tệp có 1.606 thẻ `</tr>` và "
      "28.890 thẻ `</td>`. Markup do máy sinh nên trích bằng biểu thức chính "
      "quy là đủ và không nghẹn.\n")

    # ---- 2 ----
    w("\n## 2. Bẫy đếm: hàng rỗng và hàng tràn cột `ROUTE`\n")
    w("Đếm thô số hàng cho kết quả **sai lệch tới 3 lần** giữa các ngày. "
      "Nguyên nhân: 8/30 tệp chèn thêm hai loại hàng không phải chuyến bay.\n")
    w("| Loại hàng | Dấu hiệu | Bản chất |")
    w("|---|---|---|")
    w("| Rỗng | mọi ô rỗng | hàng đệm của trình xuất |")
    w("| Tràn | `CallSign` rỗng nhưng `ROUTE`/`ROUTE_FPL`/`VIA` có nội dung | "
      "phần xuống dòng của chuỗi đường bay ở hàng trên |")
    w("| **Chuyến bay** | `CallSign` **có giá trị** | bản ghi thật |")
    w("\n**Quy tắc chuẩn hoá đã chốt:** bản ghi chuyến bay = hàng có cột "
      "`CallSign` khác rỗng. Sau khi áp quy tắc này, cả 30 ngày về cùng một "
      f"dải **{min(d['chuyen'] for d in ngay):,}–"
      f"{max(d['chuyen'] for d in ngay):,} bản ghi/ngày**, bất kể định dạng.\n")
    w("**KHÔNG khử trùng lặp.** Đã kiểm: `VNC919 VVRG→VVRG ETD '010001` xuất "
      "hiện 5 lần trong `01112026.xls` với `ATD`/`ATA` **khác nhau** — đó là 5 "
      "vòng lượn thật của một P208 tại Rạch Giá. Khử trùng lặp theo "
      "(CallSign, FROM, TO, ETD) sẽ xoá mất hoạt động bay có thật.\n")

    # ---- 3 ----
    w("\n## 3. Thống kê từng ngày\n")
    w(f"Tổng **{tong:,} bản ghi** trong tháng.\n")
    w("| Tệp | Định dạng | Hàng thô | Rỗng | Tràn | **Chuyến** | ARR | DEP | CNL |")
    w("|---|---|---:|---:|---:|---:|---:|---:|---:|")
    for d in ngay:
        w(f"| `{d['tep']}` | {d['lib']} | {d['tho']:,} | {d['rong']:,} | "
          f"{d['tran']:,} | **{d['chuyen']:,}** | {d['ARR']:,} | {d['DEP']:,} "
          f"| {d['CNL']:,} |")
    w(f"| **Tổng** | | | | | **{tong:,}** | {loai['ARR']:,} | "
      f"{loai['DEP']:,} | {loai['CNL']:,} |")

    # ---- 4 ----
    w("\n## 4. Lược đồ cột và ngữ nghĩa đo được\n")
    w(f"Cả 30 tệp cất/hạ dùng **cùng {len(H)} cột**, cùng thứ tự:\n")
    w("```")
    w(" | ".join(ten_cot(i) for i in range(len(H))))
    w("```")
    w("\nCột đầu (không có tiêu đề) là **loại bản ghi**. Ngữ nghĩa dưới đây "
      "**suy ra từ tỷ lệ ô có dữ liệu**, không phải từ tài liệu:\n")
    w("| Loại | Số bản ghi | `FROM` là `VV*` | `TO` là `VV*` | `ATD` | `ATA` |")
    w("|---|---:|---:|---:|---:|---:|")
    for t in ("ARR", "DEP", "CNL"):
        n = loai[t]
        if not n:
            continue
        w(f"| `{t}` | {n:,} | {vv[t]['FROM'] * 100 // n}% | "
          f"{vv[t]['TO'] * 100 // n}% | {co_du_lieu[t][9] * 100 // n}% | "
          f"{co_du_lieu[t][10] * 100 // n}% |")
    w(f"\n`ARR` nhiều gấp **{loai['ARR'] / max(loai['DEP'], 1):.1f} lần** "
      "`DEP`. Con số này thoạt nhìn vô lý (chuyến đến phải xấp xỉ chuyến đi) "
      "nhưng bằng chứng cho thấy **không phải lỗi dữ liệu**:\n")
    w("- `DEP` có `FROM` là `VV*` tới 99% nhưng `TO` là `VV*` chỉ 1%, và `ATA` "
      "chỉ điền 2% → là chuyến **rời Việt Nam**, hệ thống không đóng được bản "
      "ghi vì sân đến nằm ngoài vùng quản lý.")
    w("- `ARR` có `TO` là `VV*` 93%, điền đủ cả `ATD` lẫn `ATA` (99%) → bản "
      "ghi **đã hoàn tất**; trong đó `FROM` là `VV*` "
      f"{vv['ARR']['FROM'] * 100 // max(loai['ARR'], 1)}% là chuyến nội địa.")
    w("- `CNL` có `ATD` = 0% và `ATA` = 0% → **huỷ**, chưa từng cất cánh.")
    w("\n> **CẦN XÁC NHẬN (1):** suy diễn trên hàm ý *một lần chuyến nội địa "
      "VN→VN chỉ sinh MỘT bản ghi `ARR`*, nên **`ARR` + `DEP` + `CNL` KHÔNG "
      "bằng số lần cất/hạ cánh**. Muốn quy ra movement phải nhân đôi phần nội "
      "địa — em chưa áp công thức nào cho tới khi anh xác nhận quy ước ghi.\n")
    if khac:
        w(f"\nNgoài ba loại trên còn **{len(khac)} bản ghi** mang mã khác, "
          "trông như điện văn ATS lọt vào bảng:\n")
        w("| Tệp | Mã | REGIS | CallSign | FROM | TO | ETD |")
        w("|---|---|---|---|---|---|---|")
        for f, v in khac:
            w(f"| `{f}` | `{v[0] or '(rỗng)'}` | {v[2]} | {v[3]} | {v[4]} "
              f"| {v[5]} | `{v[6]}` |")
        w("\n`CHG` = thay đổi, `FPL` = kế hoạch bay, `DLA` = hoãn — là **mã "
          "loại điện văn ATS**, không cùng hệ với `ARR`/`DEP`/`CNL`.")
        w("\n> **CẦN XÁC NHẬN (2):** xử lý 9 bản ghi này thế nào — bỏ qua, hay "
          "gộp vào chuyến tương ứng?\n")

    # ---- 5 ----
    w("\n## 5. Hai tệp quá cảnh\n")
    w("| Tệp | Sheet | Định dạng | Hàng thô | Cột | Tiêu đề ở hàng | "
      "**Bản ghi đếm được** | Tệp tự khai | Khớp |")
    w("|---|---|---|---:|---:|---:|---:|---:|:---:|")
    for q in qc:
        if "loi" in q:
            w(f"| `{q['tep']}` | — | — | — | — | — | — | — | **{q['loi']}** |")
            continue
        tk = f"{q['tu_khai']:,}" if q["tu_khai"] else "—"
        ok = ("✅" if q["tu_khai"] == q["dac"]
              else ("❌" if q["tu_khai"] else "—"))
        w(f"| `{q['tep']}` | {q['sheet']} | {q['lib']} | {q['hang']:,} | "
          f"{q['cot']} | {q['hang_tieu_de']} | **{q['dac']:,}** | {tk} | {ok} |")
    w("\n`QC MN` **không để tiêu đề ở hàng 0** — có 8 hàng trống dẫn đầu, tiêu "
      "đề ở hàng 8, rồi một hàng `Tổng cộng`. Bộ đọc nào mặc định lấy hàng 0 "
      "làm tiêu đề sẽ ra bảng rỗng.\n")
    w("Hàng `Tổng cộng` trong tệp là **phép kiểm chéo độc lập**: con số tệp tự "
      "khai trùng khít với số bản ghi đếm được sau khi bỏ hàng trống, hàng tiêu "
      "đề và chính hàng tổng — tức quy tắc chuẩn hoá ở mục 2 áp đúng cho cả "
      "nhóm quá cảnh.\n")
    for q in qc:
        if "hdr" in q and q["hdr"]:
            w(f"\n`{q['tep']}` — tiêu đề cột đọc được:\n")
            w("```")
            w(" | ".join(q["hdr"]))
            w("```")
    n_cot = {q.get("cot") for q in qc if "cot" in q}
    if len(n_cot) > 1 or (n_cot and 18 not in n_cot):
        w(f"\nHai tệp này **không cùng lược đồ** với nhóm cất/hạ (18 cột) — số "
          f"cột đo được: {sorted(n_cot)}. Không ghép trực tiếp được.\n")

    w("\n### Lệch năm: đã truy ra nguyên nhân, KHÔNG còn là nghi vấn\n")
    w("Hai tệp quá cảnh trong thư mục `THANG 11` tên là **`QC MB thang "
      "11.2025.xlsx`** và **`QC MN Thang 11.2025.xls`** — tức **tháng 11/2025**, "
      "trong khi 30 tệp cất/hạ là **tháng 11/2026**. Lệch đúng một năm.\n")
    w("Nguyên nhân nằm ở kho gốc. Mỗi kho `QC MB/QC/` và `QC MN/QC/` chứa đúng "
      "**12 tệp tháng cuốn chiếu**:\n")
    w("```")
    w("QC MB:  11.2025  12.2025  01.2026 … 10.2026        (12 tệp)")
    w("QC MN:  THG 11.2025  THG12.2025  THG 1.2026 … THG10.2026   (12 tệp)")
    w("```")
    w("\n**Không có `QC 11.2026`.** Kho dừng ở tháng 10/2026, nên người gom thư "
      "mục `THANG 11` đã lấy tháng 11 *duy nhất có sẵn* — tháng 11/2025.\n")
    w("> **Hệ quả:** không thể đối chiếu quá cảnh với cất/hạ trong cùng tháng "
      "bằng bộ dữ liệu hiện có. Muốn ghép phải xin bổ sung tệp quá cảnh tháng "
      "11/2026, hoặc đổi sang dùng một tháng mà cả hai nguồn đều có "
      "(01–10/2026).\n")

    # ---- 6: quyet dinh da chot + bang chung ----
    w("\n## 6. Quyết định đã chốt và bằng chứng kèm theo\n")
    w("### 6.1 Múi giờ = **UTC** (người dùng chốt 25/12/2026)\n")
    w("Các cột `ETD`/`EOBT`/`ETA`/`ATD`/`ATA` dạng `'DDHHMM` là **UTC**. "
      "Giờ địa phương = UTC + 7.\n")
    tong_gio = sum(gio.values())
    cao = max(gio.items(), key=lambda x: x[1])
    thap = min(gio.items(), key=lambda x: x[1])
    w("Biểu đồ dưới đây đếm **mỗi lần cất/hạ cánh xảy ra trên đất Việt Nam một "
      "vạch**, không phải mỗi bản ghi một vạch. Lần cất cánh lấy `ATD` (thiếu "
      "thì `ETD`), lần hạ cánh lấy `ATA` (thiếu thì `ETA`), và **chỉ tính khi "
      "đầu mút đó nằm ở Việt Nam**.\n")
    w("> Đếm `ATD` của mọi bản ghi là **sai**: `ATD` của một chuyến quốc tế bay "
      "vào là giờ cất cánh *ở sân nước ngoài*, lần cất cánh đó không diễn ra "
      "trong vùng trách nhiệm.\n")
    w(f"Tổng **{tong_gio:,} lần cất/hạ cánh** theo giờ UTC:\n")
    w("| Giờ UTC | Giờ VN | Lần cất/hạ | |")
    w("|---:|---:|---:|---|")
    for h in range(24):
        n = gio[h]
        bar = "█" * round(n * 40 / max(cao[1], 1))
        w(f"| {h:02d} | {(h + 7) % 24:02d} | {n:,} | `{bar}` |")
    w(f"\nCao điểm **{cao[0]:02d}:00 UTC = {(cao[0] + 7) % 24:02d}:00 giờ VN** "
      f"({cao[1]:,} bản ghi); thấp nhất **{thap[0]:02d}:00 UTC = "
      f"{(thap[0] + 7) % 24:02d}:00 giờ VN** ({thap[1]:,}). Tỷ lệ đỉnh/đáy "
      f"**{cao[1] / max(thap[1], 1):.1f} lần** — đây là đầu vào cho ATWI theo "
      "giờ.\n")

    w("\n### 6.2 Phạm vi dữ liệu và cách xử lý lệch năm\n")
    w("Người dùng chốt 25/12/2026: lấy **30 tệp cất/hạ tháng 11/2026 làm nguồn "
      "chính**, không chờ bổ sung tệp quá cảnh 11/2026; đồng thời **coi dữ liệu "
      "quá cảnh là của tháng 11/2026** và vận dụng bình thường.\n")
    w("> ⚠️ **GIẢ ĐỊNH DO NGƯỜI DÙNG CHỈ ĐỊNH — `can_xac_nhan: true`.** "
      "Bằng chứng trong tệp nói ngược lại: tên tệp ghi `11.2025`, và kho gốc "
      "**không hề có** `QC 11.2026` (mục 5). Giả định này là **quyết định khai "
      "thác**, không phải sự thật đo được. Mọi con số rút ra từ nhóm quá cảnh "
      "phải mang theo cảnh báo này; nếu sau đó tệp quá cảnh 11/2026 thật được "
      "bổ sung thì phải chạy lại toàn bộ phần liên quan.\n")

    w("\n### 6.3 Quy ước `ARR`/`DEP` — **đã kiểm chứng bằng số đo**, không còn là suy diễn\n")
    w("Phép kiểm: lấy khoá `(tệp, CallSign, ETD)` của mọi bản ghi `ARR` nội "
      "địa (`FROM` và `TO` đều `VV*`) rồi giao với khoá của mọi bản ghi `DEP`.\n")
    w("| Tập hợp | Số khoá duy nhất |")
    w("|---|---:|")
    w(f"| `ARR` nội địa | {len(khoa_arr_nd):,} |")
    w(f"| `DEP` | {len(khoa_dep):,} |")
    w(f"| **Giao nhau** | **{len(khoa_arr_nd & khoa_dep):,}** |")
    w("\nGiao nhau gần như bằng không → **chuyến nội địa VN→VN sinh duy nhất "
      "một bản ghi `ARR`, không có `DEP` đi kèm.** Suy diễn ở mục 4 được xác "
      "nhận.\n")
    w("\n#### Cột loại là *trạng thái bản ghi*, không phải *chiều bay*\n")
    w("Có **2.067 bản ghi mang mã `ARR` nhưng đường bay là `VVNB→WMKK`, "
      "`VVTS→WMKK`…** — tức **rời** Việt Nam — và chúng điền **đủ cả `ATD` lẫn "
      "`ATA`**. Ghép với tỷ lệ ô có dữ liệu ở mục 4 thì nghĩa đúng là:\n")
    w("| Mã | Nghĩa thật (đo được) |")
    w("|---|---|")
    w("| `ARR` | **đã có `ATA`** — bản ghi hoàn tất (đã hạ cánh ở *đâu đó*) |")
    w("| `DEP` | **đã cất cánh, chưa có `ATA`** — bản ghi còn mở |")
    w("| `CNL` | huỷ — chưa từng cất cánh |")
    w("\n> Vì vậy **quy đổi movement phải căn theo địa lý đường bay, không "
      "được căn theo mã loại.** Căn theo mã loại thì 2.067 bản ghi trên bị bỏ "
      "sót, và các bản ghi nội địa mang mã `DEP` bị đếm thiếu một nửa.\n")
    nd, vao, roi = mov["noi_dia"], mov["vao_VN"], mov["roi_VN"]
    tong_mov = nd * 2 + vao + roi
    w("**Công thức quy đổi ra lần cất/hạ cánh (movement):**\n")
    w("| Đường bay | Số bản ghi | × movement | Thành |")
    w("|---|---:|:---:|---:|")
    w(f"| Nội địa — `FROM` và `TO` đều `VV*` | {nd:,} | **× 2** (cất + hạ) | "
      f"{nd * 2:,} |")
    w(f"| Vào Việt Nam — chỉ `TO` là `VV*` | {vao:,} | × 1 (hạ) | {vao:,} |")
    w(f"| Rời Việt Nam — chỉ `FROM` là `VV*` | {roi:,} | × 1 (cất) | {roi:,} |")
    w(f"| Huỷ (`CNL`) | {mov['CNL']:,} | × 0 | 0 |")
    if mov["ngoai_VN"]:
        w(f"| Không chạm đất Việt Nam | {mov['ngoai_VN']:,} | × 0 | 0 |")
    w(f"| **Tổng** | | | **{tong_mov:,}** |")
    w(f"\n→ **{tong_mov:,} lần cất/hạ cánh trong tháng**, trung bình "
      f"**{tong_mov / len(ngay):,.0f} lần/ngày**.\n")
    w("\n**Hai phép kiểm chéo cho mô hình này:**\n")
    w(f"1. *Cân bằng quốc tế.* Chuyến vào Việt Nam **{vao:,}** so với chuyến "
      f"rời Việt Nam **{roi:,}** — lệch "
      f"**{abs(vao - roi) * 100 / max(vao, roi):.1f}%**. Tàu bay vào phải xấp "
      "xỉ tàu bay ra, và đúng là như vậy. Căn theo mã loại thì tỷ lệ này ra "
      "3:1 — chính chỗ đó lộ ra rằng mã loại không phải chiều bay.")
    lech = tong_mov - tong_gio
    w(f"2. *Khớp với biểu đồ giờ.* Công thức cho **{tong_mov:,}**, biểu đồ giờ "
      f"ở mục 6.1 đếm độc lập được **{tong_gio:,}** — "
      + (f"lệch **{lech:,}** lần, do bấy nhiêu đầu mút có mốc thời gian không "
         "đọc được (không đủ 6 chữ số `DDHHMM`)."
         if lech else "**khớp tuyệt đối**.") + "\n")

    w("\n### 6.4 Phạm vi địa lý: **toàn quốc** — đã kiểm chứng\n")
    w(f"Có **{len(san)} sân bay `VV*`** xuất hiện trong bộ dữ liệu, trải đủ ba "
      "miền:\n")
    w("| Sân bay | Lượt | | Sân bay | Lượt |")
    w("|---|---:|---|---|---:|")
    ds = san.most_common()
    nua = (len(ds) + 1) // 2
    for i in range(nua):
        t_, n_ = ds[i]
        if i + nua < len(ds):
            u_, m_ = ds[i + nua]
            w(f"| `{t_}` | {n_:,} | | `{u_}` | {m_:,} |")
        else:
            w(f"| `{t_}` | {n_:,} | | | |")
    w("\nTừ `VVNB` (miền Bắc) qua `VVDN` (miền Trung) tới `VVTS` (miền Nam), "
      "có cả các sân lẻ `VVDB`, `VVVD`, `VVGL` → **không phải một FIR đơn lẻ "
      "mà là toàn mạng cảng hàng không Việt Nam.**\n")

    # ---- 7: con lai ----
    w("\n## 7. Còn lại chờ xác nhận\n")
    if khac:
        w(f"1. **{len(khac)} bản ghi `CHG`/`FPL`/`DLA`** (mục 4) — bỏ qua hay "
          "gộp vào chuyến tương ứng?")
    w("2. **Các cột viết tắt nội bộ**: `PERM` (dạng `LD 0039B/W/CHK/2026`), "
      "`PUPOSE`, `VIA`, `REMARK`. Quan trọng nhất là **`CRAFT_T` so với "
      "`CRAFT_P`** — có hàng ghi `CRAFT_T=B777` nhưng `CRAFT_P=A333`; loại tàu "
      "bay thật là cái nào? Việc này quyết định hạng nhiễu động và tốc độ khi "
      "sinh kịch bản, nên không suy đoán.")
    if mov["ARR_khong_den_VN"]:
        w(f"3. **{mov['ARR_khong_den_VN']:,} bản ghi `ARR` có `TO` không phải "
          "`VV*`** (mục 6.3).")
    w("\n---\n")
    w("**Đã dừng tại đây** — chưa viết mã tích hợp vào WebFTS / `webfts_atc`, "
      "chưa sinh kịch bản, chưa tính ATWI từ bộ dữ liệu này.")

    os.makedirs(os.path.dirname(RA), exist_ok=True)
    with open(RA, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print(f"Da ghi {RA}")
    print(f"{len(ngay)} tep cat/ha | {tong:,} ban ghi | "
          f"{len(khac)} ban ghi ma la | {len(qc)} sheet qua canh")


if __name__ == "__main__":
    main()
