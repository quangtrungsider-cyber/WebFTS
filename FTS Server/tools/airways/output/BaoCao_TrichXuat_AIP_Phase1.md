# Báo cáo Phase 1 — Trích xuất thô PTB từ eAIP 2026-10-29 cho 22 sân bay

Ngày: 2026-12-08. Base: eAIP Việt Nam AIRAC 2026-10-29 (quyết định ở Phase 0). Chỉ tải các trang **bảng**
(Tabular description / Procedure coding / Connecting track / holding / waypoint list), không tải chart.

## 1. Quy trình và công cụ (thư mục `FTS Server/tools/airways/aip_pdf/`)

| Bước | Script | Đầu vào → đầu ra |
|---|---|---|
| Tải | `tai_eaip_bang.py <ICAO...>` | `aip_inventory.json` (danh mục trang lấy từ HTML eAIP) → `PDF AIP/eAIP_2026-10-29/<ICAO>/*.pdf` |
| Trích | `trich_aip_pdf.py` (có sẵn) | PDF → `_out/<ICAO>/*.txt`, `*.tables.json`, `index.csv` |
| Parse | `parse_aip_tables.py` (**viết lại**) | → `procedures.json`, `holdings.json`, `waypoints.json`, `parse_report.txt`, `parse_qc.json` |
| Kiểm kê | `kiem_ke_phase1.py` | → bảng QC + đối chiếu tên **độc lập** với tiêu đề chart trên eAIP → `kiem_ke_phase1.json` |
| Test | `tests/test_parse_aip_tables.py` | pytest, bảng mẫu tổng hợp, không cần PDF |

`tai_eaip_bang.py` chạy tuần tự (lượt chạy song song ở Phase 0 gây lỗi ghi file). Tổng đã tải: 22 sân bay,
≈ 530 trang, ≈ 45 MB, nằm ngoài git (`PDF AIP/` trong `.gitignore`).

## 2. Kết quả

| ICAO | PTB (SID/STAR/IAP) | Đoạn | Chặng | Có alt | BETWEEN | Có spd | Holding | Điểm tọa độ | Ghi chú | Tên khớp chart | Chart không có bảng |
|---|---|---|---|---|---|---|---|---|---|---|---|
| VVBM | 41 (12/20/9) | 54 | 211 | 158 | 0 | 7 | 34 | 45 | 7 | 41/86 | 30 |
| VVCA | 12 (6/6/0) | 23 | 99 | 75 | 5 | 22 | 15 | 38 | 3 | 12/34 | 14 |
| VVCI | 30 (10/14/6) | 48 | 205 | 139 | 3 | 17 | 21 | 3 | 1 | 30/54 | 16 |
| VVCM | 6 (2/2/2) | 10 | 34 | 28 | 2 | 1 | 7 | 13 | 0 | 6/12 | 4 |
| VVCR | 33 (9/9/15) | 74 | 285 | 190 | 9 | 0 | 45 | 0 | 0 | 33/61 | 22 |
| VVCS | 18 (8/6/4) | 26 | 111 | 80 | 0 | 3 | 11 | 27 | 1 | 18/31 | 10 |
| VVCT | 38 (18/14/6) | 50 | 197 | 133 | 19 | 14 | 24 | 0 | 0 | 38/61 | 20 |
| VVDB | 6 (3/2/1) | 9 | 46 | 26 | 2 | 8 | 4 | 21 | 2 | 6/20 | 11 |
| VVDH | 15 (4/8/3) | 26 | 119 | 77 | 6 | 34 | 14 | 43 | 7 | 15/35 | 13 |
| VVDL | 25 (6/13/6) | 33 | 134 | 97 | 5 | 37 | 16 | 51 | 0 | 25/39 | 11 |
| VVDN | 34 (8/24/2) | 54 | 291 | 179 | 14 | 55 | 38 | 60 | 2 | 34/92 | 34 |
| VVNB | 82 (15/65/2) | 156 | 1044 | 544 | 61 | 246 | 72 | 112 | 4 | 82/139 | 40 |
| VVPB | 14 (7/5/2) | 40 | 124 | 104 | 9 | 3 | 13 | 0 | 0 | 13/29 | 14 |
| VVPC | 21 (8/7/6) | 30 | 136 | 83 | 21 | 20 | 25 | 0 | 0 | 21/40 | 15 |
| VVPK | 20 (8/6/6) | 27 | 140 | 86 | 4 | 10 | 16 | 48 | 4 | 20/53 | 24 |
| VVPQ | 33 (11/11/11) | 64 | 221 | 144 | 17 | 9 | 28 | 43 | 0 | 33/48 | 11 |
| VVRG | 19 (8/8/3) | 24 | 99 | 71 | 5 | 8 | 13 | 27 | 0 | 19/46 | 22 |
| VVTH | 14 (4/5/5) | 17 | 80 | 59 | 0 | 24 | 16 | 30 | 7 | 14/27 | 11 |
| VVTS | 56 (30/13/13) | 197 | 619 | 244 | 28 | 112 | 23 | 131 | 2 | 56/122 | 57 |
| VVTX | 10 (4/6/0) | 23 | 104 | 70 | 2 | 21 | 12 | 34 | 0 | 10/35 | 16 |
| VVVD | 14 (7/6/1) | 15 | 43 | 29 | 0 | 4 | 8 | 0 | 14 | 14/39 | 17 |
| VVVH | 25 (7/12/6) | 54 | 184 | 131 | 4 | 20 | 15 | 20 | 0 | 25/48 | 16 |
| **Tổng** | **566** | **1 054** | **4 526** | **2 747** | **216** | **675** | **470** | **746** | **54** | | |

Cách đọc:
- **PTB** = phương thức có bảng mô tả (RNP/RNAV). **Đoạn** = INITIAL CLIMB, `<tên> TRANSITION`, FROM `<fix>`,
  INITIAL/INTERMEDIATE/FINAL/MISSED APPROACH… trong cùng PTB. **Chặng** = một hàng Path terminator.
- **Có alt / Có spd**: chặng có ràng buộc đọc được (dấu giữ nguyên). **0 ô RAW** trên toàn bộ 22 sân bay.
- **Tên khớp chart**: tên PTB parser đọc được / số tên PTB trên tiêu đề chart eAIP (lấy độc lập từ HTML).
  **100 % tên parser đọc ra đều có trên chart** (cột "Tên không có trên chart" = 0 ở mọi sân bay).
- **Chart không có bảng**: PTB trên chart mà AIP không công bố bảng (PTB truyền thống VOR/ILS/NDB và SID/STAR cũ).
  Tổng ≈ 450 PTB. Đây là phần còn lại cần nguồn khác (đọc chart) — ngoài phạm vi Phase 1.

## 3. Parser mới xử lý được gì (so với bản Phase 0)

| Vấn đề phát hiện ở Phase 0 | Cách xử lý |
|---|---|
| Số thứ tự chặng `1, 2, 3` (VVCI, VVCR, VVCT, VVPB, VVPC, VVVD) | nhận `\d{1,3}`; chuỗi mới khi số quay lại |
| Mức bay `+FL140`, `@FL120` | `{"type": "AT_OR_ABOVE", "value": 140, "unit": "FL"}` |
| Cửa sổ `-2450 +1850`, `-FL150 +FL140` | `{"type": "BETWEEN", "lower": 1850, "upper": 2450, "unit": "m"}`; trộn đơn vị → `unit: "mixed"` + `lower_unit/upper_unit` |
| BETWEEN in hai dòng, pdfplumber tách thành hàng không có số thứ tự | hàng tiếp nối được ghép vào chặng trước rồi mới đọc ràng buộc |
| Tiêu đề cột 2–3 hàng, cột `Nav Spec` lệch hàng, bảng IAP VVTS không có cột Serial (`Rcmd.Path Terminator`, `Mag/True Track`) | ghép các hàng tiêu đề theo cột trước khi nhận diện |
| Tên PTB | lấy từ tiêu đề trong bảng (`MEVON 2E DEPARTURE`) hoặc dòng tiêu đề của trang (`1. … (MOXEB 1E)`, `ILS Y RWY 27`); mỗi bảng dùng một tên; `NAKHA1A` → `NAKHA 1A` |
| Một PTB nhiều đoạn, nhiều bảng, nhiều trang `(cont.)`, trùng tên giữa các trang | cùng tên + loại trong một sân bay = một PTB; mỗi chuỗi là một `segment` có `title` |
| `RG 1A TRANSITION` bị coi là PTB mới | tiêu đề chứa TRANSITION / APPROACH / CLIMB / FROM / SEGMENT → đoạn của PTB hiện tại |
| Holding bị bỏ qua | `holdings.json`: fix, hướng vào, thời gian/cự ly, vòng rẽ, độ cao, tốc độ (ràng buộc cùng định dạng) |
| Tọa độ `10°35'03.000”N`, `10°23'21.6''N`, `10°10' 06.6'' N`, bảng `WPT ID` | regex DMS mở rộng; nhận cả tiêu đề `WPT ID` / `FIX` |
| Dấu "không có" `-`, `–`, `—`, ký tự lỗi font U+FFFD | `is_dash()` |

Định dạng `procedures.json` (mỗi sân bay):
```
[{"procedure_name": "MOXEB 1E", "kind": "SID", "runway": "06", "runways": ["06"],
  "page_file": "AD2-VVCT-9-6_19321", "page_files": [...], "code": "AD2.24-8b-1", "date": "30 NOV 2022", "chart": "...",
  "segments": [{"title": null | "RG 1A TRANSITION" | "INITIAL APPROACH", "page_file": "...", "legs": [leg...]}],
  "legs": [tất cả chặng theo thứ tự]}]
leg = {"serial", "path", "wp", "flyover", "course", "true_track", "dist_km", "turn",
       "alt": ràng buộc | null, "speed": ràng buộc | null, "alt_raw", "speed_raw", "vpa_cg", "nav"}
```

## 4. Phần chưa đọc được / cần lưu ý

1. **VVVD: 5 trang coding IAP (AD 2-VVVD-13-18/20/22/24/28) dùng font không có bảng mã** (pdfplumber trả `(cid:NN)`).
   Không đọc được bằng text; cần OCR hoặc nhập tay (≈ 5 bảng). VVVD IAP hiện chỉ có 1 PTB.
2. **Tọa độ waypoint = 0 ở VVCR, VVCT, VVPB, VVPC, VVVD**: AIP in danh sách waypoint trên trang chart (không tải)
   hoặc không in. Phase 3 lấy tọa độ từ hình học hiện có hoặc tải thêm trang chart của các sân bay này.
3. **Lệch tọa độ giữa trang STAR và trang IAP** (VVBM BM613/BM912, VVDH BIVOK/ISVAM/VIPID…): 12–17 m, do trang STAR
   làm tròn đến giây còn trang IAP đến 0,1 giây. Không phải lỗi; Phase 3 chọn giá trị chính xác hơn.
4. **Holding**: parse được 470 bảng/hàng, trong đó 470 có độ cao; cột thời gian còn dạng chữ (`1 ≤ FL140 / 1.5 > FL140`)
   vì nhiều biến thể, để Phase 2 quyết định mô hình.
5. **Chặng `HM`** (holding trong chuỗi): giữ như chặng thường, `wp` = fix.
6. `add_perf_from_aip.py` và `gen_vvbm_module.py` (cũ) đọc ràng buộc dạng tuple `(type, value)` nên **không còn chạy
   với procedures.json mới**. Hai script này sẽ được thay bằng bộ chuẩn hóa ở Phase 3; không sửa.
7. Ngày trên trang (`date`) là ngày hiệu lực của từng chart (2018–2026), không phải ngày AIRAC; ngày AIRAC của base là
   2026-10-29 và phải ghi ở lớp dữ liệu (Phase 2/4).

## 5. Kiểm thử

`tests/test_parse_aip_tables.py`: **55 test, 55 pass** (bảng mẫu tổng hợp, không cần PDF). Chạy:
`.venv\Scripts\python.exe -m pytest "FTS Server/tools/airways/aip_pdf/tests" -q` (pytest đã cài vào `.venv`).
Phủ: `constraint()` (mọi dạng ở mục 3, kể cả trộn đơn vị và ô hai dòng), `is_dash()`, `header_rows()`/`col_index()`
(tiêu đề 3 hàng, bảng không có cột Serial), `parse_leg_table()` (tiêu đề trong bảng, hàng tiếp nối, tiêu đề lặp,
số thứ tự quay lại), `name_from_title()`/`names_in_text()`, `kind_from()`, `parse_holding()`, `DMS_RE`/`dms()`.

Test đã bắt được 2 lỗi thật, đã sửa: (1) hàng tiếp nối chỉ có một ô `-1500` bị coi là tiêu đề đoạn;
(2) tiêu đề đặt **trước** hàng tiêu đề cột bị bỏ qua. Sau khi sửa (2), lộ thêm 2 lỗi ở bước gán tên và đã sửa:
bảng mới có tiêu đề đoạn (`INITIAL APPROACH`) bị gộp vào PTB trước; trang không có mã `AD 2.24-…` bị đoán sai loại
(nay lấy loại từ số mục trong tên file eAIP: 9 = SID, 11 = STAR, 13 = IAP). Kết quả cuối: thêm 7 PTB đúng
(VVDN +3 STAR, VVNB +3 STAR, VVTS +1 STAR) so với lượt chạy đầu, 100 % tên vẫn khớp chart.

## 6. Đầu vào cho Phase 2 (schema)

- Ràng buộc có 4 kiểu thật trong AIP: AT, AT_OR_ABOVE, AT_OR_BELOW, BETWEEN; đơn vị m **và** FL, có ô trộn.
- Tốc độ chỉ có AT_OR_BELOW (`-425`), đơn vị km/h; không gặp cửa sổ tốc độ.
- Cấu trúc PTB → đoạn (transition có tên riêng) → chặng; IAP có đoạn INITIAL/INTERMEDIATE/FINAL/MISSED.
- Một PTB có thể áp dụng cho nhiều đường CHC (`runways`), ví dụ SID chung RWY 07L/R.
- Holding là thực thể riêng gắn với fix, có độ cao min/max và tốc độ max.
