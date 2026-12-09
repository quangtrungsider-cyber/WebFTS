# Báo cáo khảo sát Phase 0 — Dữ liệu PTB trong AIP 22 sân bay

Ngày khảo sát: 2026-12-08. Nguồn: 22 file `VV-AD-2.<ICAO>-en.pdf` (597 MB) trong thư mục OneDrive
`...\vietnam_ats_routes_pack\Dữ liệu PTB + code\AIP all Airport`, đã copy vào `PDF AIP\<ICAO>\` (ngoài git).

Công cụ: `trich_aip_pdf.py` → `parse_aip_tables.py` (có sẵn) rồi `khao_sat_aip.py` (mới, cùng thư mục `aip_pdf/`).
Kết quả trích xuất nằm ở `PDF AIP\_out\<ICAO>\`; số liệu chi tiết ở `aip_pdf/khao_sat_aip.json`.
Khảo sát chỉ đọc, không sửa dữ liệu PTB nào.

## 1. Kết luận chính

1. **Phiên bản AIP:** cả 22 PDF có ngày hiệu lực mới nhất là **19 MAR 2026** (AIRAC 2603). eAIP trực tuyến của VATM
   đang ở AIRAC **2026-10-29**, tức mới hơn 8 chu kỳ. Cần chốt dùng bộ nào làm "base".
2. **6 sân bay có bảng mô tả là ảnh quét trong bộ PDF 19 MAR 2026:** VVBM, VVCM, VVCT, VVPB, VVTS, VVVD.
   Toàn bộ văn bản của các PDF này không chứa từ "Serial" (tiêu đề cột của bảng mô tả).
   **Đã giải quyết:** các trang bảng tương ứng trên eAIP 2026-10-29 là PDF vector, trích được bảng (xem mục 4).
3. **3 sân bay có bảng nhưng parser hiện tại không đọc được:** VVCI, VVCR, VVPC. Bảng dùng số thứ tự chặng
   1, 2, 3… (parser chỉ nhận dạng `010`, `020`…) và dấu gạch `-` thay vì `–`. Sửa parser là đủ (Phase 1).
4. **13 sân bay parser đọc được:** VVCA, VVCS, VVDB, VVDH, VVDL, VVDN, VVNB, VVPK, VVPQ, VVRG, VVTH, VVTX, VVVH
   (VVPQ và VVVH chỉ đọc được một phần vì trộn hai kiểu số thứ tự). Tổng **2 110 chặng, 1 240 có độ cao, 472 có tốc độ**.
5. **Hai dạng ràng buộc parser chưa hiểu (đang để `RAW`, 340 ô):**
   - Mức bay: `+FL140`, `-FL150`, `@FL120` (parser chỉ nhận số mét).
   - **Cửa sổ BETWEEN:** `-2450 +1850` (≤ 2450 m và ≥ 1850 m), `-FL150 +FL140`. Xuất hiện ở VVNB, VVDN, VVDH,
     VVPK, VVPQ, VVRG, VVVH, VVCA. Schema Phase 2 bắt buộc phải có kiểu BETWEEN.
6. **Holding:** parser bỏ qua mọi bảng holding (≈190 bảng, VVNB 38, VVPQ 25, VVCR 19). Chặng `HM` (55 chặng) nằm trong
   chuỗi STAR/IAP cũng chưa được dùng.
7. **Tên PTB trong AIP lệch nhiều với dữ liệu hình học đang hiển thị** (`procedures_index.json`), dấu hiệu hai bộ
   dữ liệu khác chu kỳ AIRAC:
   - VVTS: AIP có `AC 1P/1Q`, `ANRAN 1P`…; bản đồ có `AC 7A/7B`, `ANRAN 7A`… → 0/84 SID khớp.
   - VVNB: AIP 46 SID; bản đồ chỉ 7 (`29LR`, `DILEN 3A`…). IAP bản đồ đặt tên kiểu `11L ILS`.
   - VVDL: AIP `BMT 1E/1F`, `CRA 1A`…; bản đồ `BMT 2J`, `CRA 2B`…
   - VVPQ, VVVH, VVTX, VVVD: khớp rất thấp. VVCI chỉ lệch vì bản đồ thêm tiền tố `SID `/`STAR `/`IAP `.
   - Khớp tốt: VVBM, VVDN, VVDH, VVDB, VVCR, VVCA, VVCS, VVPK, VVTH.
   Phase 3 cần bảng alias và có thể phải dựng lại hình học cho VVTS, VVNB, VVDL từ waypoint list của AIP.
8. Chạy song song 4 tiến trình trích xuất gây lỗi ghi file (`Errno 22`) ở VVTX, VVVD, VVCT; chạy lại tuần tự thì ổn.
   Phase 1 nên chạy tuần tự hoặc ghi vào file tạm rồi đổi tên.

## 2. Bảng số liệu theo sân bay

Cột "Trang bảng Serial" = số trang pdfplumber tách được bảng có tiêu đề `Serial`. "Chuỗi chặng" = số chuỗi parser
đọc ra. "RAW" = ô độ cao/tốc độ parser chưa hiểu. "SID/STAR/IAP" = số tên trong AIP / số tên trên bản đồ / số khớp.

| ICAO | Trang | Trang bảng Serial | Dạng số TT | Chuỗi chặng | Chặng | Có alt | Có spd | RAW | SID | STAR | IAP | Nhóm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| VVBM | 132 | 0 | – | 0 | 0 | 0 | 0 | 0 | 26/28/25 | 34/36/33 | 24/26/24 | A ảnh quét |
| VVCA | 82 | 9 | 010 | 23 | 99 | 75 | 22 | 13 | 12/14/12 | 9/12/9 | 11/17/5 | C đọc được |
| VVCI | 116 | 16 | 1,2,3 | 0 | 0 | 0 | 0 | 0 | 27/22/0 | 20/19/0 | 12/12/0 | B sửa parser |
| VVCM | 52 | 0 | – | 0 | 0 | 0 | 0 | 0 | 4/2/0 | 3/1/0 | 4/5/0 | A ảnh quét |
| VVCR | 126 | 8 | 1,2,3 | 0 | 0 | 0 | 0 | 0 | 20/19/17 | 26/17/15 | 23/23/19 | B sửa parser |
| VVCS | 76 | 9 | 010 | 26 | 111 | 80 | 3 | 8 | 15/17/14 | 8/8/6 | 7/11/0 | C đọc được |
| VVCT | 94 | 0 | – | 0 | 0 | 0 | 0 | 0 | 31/32/12 | 20/15/0 | 9/17/9 | A ảnh quét |
| VVDB | 56 | 2 | 010 | 4 | 29 | 20 | 5 | 1 | 6/7/6 | 7/8/7 | 5/6/5 | C đọc được |
| VVDH | 94 | 12 | 010 | 25 | 119 | 77 | 34 | 12 | 8/10/8 | 12/14/12 | 11/15/11 | C đọc được |
| VVDL | 88 | 6 | 010 | 12 | 43 | 38 | 18 | 0 | 12/4/0 | 18/13/0 | 11/9/0 | C đọc được, tên lệch |
| VVDN | 150 | 15 | 010 | 52 | 273 | 167 | 51 | 51 | 24/26/24 | 39/41/38 | 29/28/28 | C đọc được |
| VVNB | 298 | 56 | 010 | 156 | 1044 | 544 | 246 | 196 | 46/7/6 | 83/13/8 | 27/13/1 | C đọc được, bản đồ thiếu |
| VVPB | 90 | 0 | – | 0 | 0 | 0 | 0 | 0 | 16/19/14 | 12/13/12 | 5/5/0 | A ảnh quét |
| VVPC | 82 | 10 | 1,2,3 | 0 | 0 | 0 | 0 | 0 | 21/15/11 | 10/12/10 | 10/15/1 | B sửa parser |
| VVPK | 96 | 11 | 010 | 23 | 119 | 76 | 10 | 16 | 18/20/17 | 18/22/15 | 15/12/4 | C đọc được |
| VVPQ | 104 | 8 | trộn | 14 | 48 | 38 | 0 | 6 | 24/9/0 | 24/8/0 | 16/5/0 | C một phần, tên lệch |
| VVRG | 82 | 7 | 010 | 24 | 99 | 71 | 8 | 15 | 18/26/12 | 16/20/9 | 8/15/8 | C đọc được |
| VVTH | 66 | 10 | 010 | 17 | 80 | 59 | 24 | 7 | 8/8/5 | 9/11/8 | 8/8/6 | C đọc được |
| VVTS | 256 | 0 | – | 0 | 0 | 0 | 0 | 0 | 66/84/0 | 32/48/0 | 22/28/11 | A ảnh quét, tên lệch |
| VVTX | 86 | 12 | 010 | 23 | 104 | 70 | 21 | 7 | 8/17/0 | 10/21/0 | 13/32/0 | C đọc được, tên lệch |
| VVVD | 92 | 0 | – | 0 | 0 | 0 | 0 | 0 | 15/9/0 | 9/10/3 | 13/13/0 | A ảnh quét |
| VVVH | 116 | 7 | trộn | 16 | 46 | 25 | 5 | 9 | 22/21/0 | 24/24/6 | 13/12/0 | C một phần, tên lệch |

Ghi chú: cột tên SID/STAR lấy bằng regex trên toàn văn bản nên có thể đếm dư (VVNB STAR 83 gồm cả transition);
cột IAP của bản đồ dùng nhiều kiểu đặt tên (`ILS V 35L`, `11L ILS`, `DL001 (ILS 09 CV)`) nên số khớp chỉ để tham khảo.

## 3. Phát hiện kỹ thuật cho Phase 1 (parser)

- Số thứ tự chặng: nhận cả `\d{1,3}` (VVCI, VVCR, VVPC dùng 1, 2, 3; VVPQ, VVVH trộn).
- Dấu "không có": thêm `-` ASCII và ký tự lạ pdfplumber trả về trong VVTX (hiện hiển thị `�`), kiểm tra bằng mã Unicode.
- Độ cao: nhận `FL\d{3}` với dấu `+ - @`; cửa sổ `-A +B` → BETWEEN(B, A); giữ `alt_raw`.
- Tiêu đề cột tốc độ có hai dạng: `Speed (km/h)` và `Speed limit (km/h)` (đã khớp vì dùng `startswith("speed")`).
- Tên PTB: trang bảng VVTX có dòng tiêu đề riêng `NAH 1M DEPARTURE` ngay trên hàng `Serial` → lấy `procedure_name` từ đó.
- Holding: bảng có tiêu đề `Holding` + các cột `Fix, Inbound track, Turn, Time/Distance, Min/Max alt, Max speed` chưa được parse.
- Cột `Path` có `HM` (holding trong chuỗi), `CA`, `FA`, `DF`, `IF` ngoài `TF/CF`; `add_perf_from_aip.py` hiện chỉ xử lý `TF/RF/AF`.

## 4. Kết quả tải thử eAIP 2026-10-29 cho 6 sân bay ảnh quét (bổ sung 2026-12-08)

Tải các trang "Tabular description / Procedure coding / Connecting track / holding / waypoint list" (không tải chart)
từ `aim.vatm.vn/.../2026-10-29-AIRAC/graphics/<id>` vào `PDF AIP\eAIP_2026-10-29\<ICAO>\`, rồi chạy cùng bộ
`trich_aip_pdf.py` + `parse_aip_tables.py` (kết quả ở `PDF AIP\eAIP_2026-10-29\_out\<ICAO>\`).

**Kết luận: cả 6 sân bay đều có PDF vector với lớp chữ và bảng `Serial` tách được → không cần OCR.**
Parser hiện tại chỉ đọc được 2 sân bay vì khác định dạng số thứ tự (sửa ở Phase 1, cùng lỗi với nhóm B).

| ICAO | Trang bảng tải | Dung lượng | Bảng có `Serial` | Dạng số TT | Parser hiện tại đọc được |
|---|---|---|---|---|---|
| VVBM | 35 | 2,7 MB | 44 | 010 | 54 chuỗi, 211 chặng, 158 có alt, 7 có spd |
| VVCM | 4 | 0,3 MB | 6 | 010 | 10 chuỗi, 34 chặng, 28 có alt |
| VVCT | 23 | 1,9 MB | 50 | 1, 2, 3 | 0 (sửa parser) |
| VVPB | 19 | 1,5 MB | 33 | 1, 2, 3 (trộn) | 2 chuỗi (sửa parser) |
| VVTS | 53 | 4,3 MB | 64 | 010 + 211 ô khác | 170 chuỗi, 509 chặng, 182 có alt, 78 có spd; 277 ghi chú |
| VVVD | 11 | 1,5 MB | 14 | 1, 2, 3 | 0 (sửa parser) |

Phát hiện thêm từ các trang eAIP:
- Ràng buộc BETWEEN ở VVCT, VVPB, VVVD được in thành **hai dòng trong cùng ô** (`+300` rồi `-1500`), pdfplumber tách thành
  hai hàng bảng → hàng thứ hai có số thứ tự rỗng (211 ô "khác" ở VVTS cũng là dạng này). Parser Phase 1 phải gộp hàng
  tiếp nối vào chặng trước.
- Tiêu đề PTB nằm ngay trên bảng: `1. MOXEB ONE ECHO DEPARTURE (MOXEB 1E)` → lấy được `procedure_name` chắc chắn,
  không cần suy từ tên chart.
- Ngày trên trang eAIP là ngày hiệu lực của chart (30 NOV 2022, 30 JUL 2018…), tức chart không đổi từ đó; bộ PDF
  19 MAR 2026 trong thư mục có cùng chart nhưng in thành ảnh.
- eAIP 2026-10-29 dùng được làm nguồn cho **cả 22 sân bay** (1.070 trang SID/STAR/IAP, ≈358 MB nếu tải cả chart;
  chỉ bảng thì ≈30 MB). Khuyến nghị: lấy eAIP làm base, PDF 19 MAR 2026 chỉ để đối chiếu.

## 5. Câu hỏi cần chốt trước Phase 1

1. Base dùng PDF 19 MAR 2026 trong thư mục, hay tải eAIP 2026-10-29 (mới hơn, mỗi trang một PDF, ≈358 MB cho 22 sân bay)?
2. Với 6 sân bay ảnh quét (VVBM, VVCM, VVCT, VVPB, VVTS, VVVD): thử PDF từng trang của eAIP trước (có thể là vector),
   nếu vẫn là ảnh thì OCR hay nhập tay?
3. Phạm vi đợt này: chỉ PTB RNP có bảng, hay gồm cả PTB truyền thống (chỉ có chart) và holding?
4. Với VVTS, VVNB, VVDL (tên lệch hoàn toàn): dựng lại hình học từ waypoint list AIP, hay giữ hình học cũ và chỉ gắn ràng buộc cho PTB khớp tên?
