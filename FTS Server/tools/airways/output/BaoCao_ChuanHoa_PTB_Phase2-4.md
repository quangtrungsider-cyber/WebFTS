# Báo cáo Phase 2–4: schema PTB chuẩn, chuẩn hóa 22 sân bay, lớp SUP

Ngày: 2026-12-09. Nguồn: eAIP AIRAC 2026-10-29, kết quả trích xuất Phase 1 (`PDF AIP/eAIP_2026-10-29/_out/<ICAO>/`, không đưa vào git).
Tiếp nối `BaoCao_KhaoSat_AIP_Phase0.md` và `BaoCao_TrichXuat_AIP_Phase1.md`.

## 1. Kết quả tóm tắt

| Hạng mục | Kết quả |
|---|---|
| Schema chuẩn | `FTS Server/data/ptb/ptb_canonical.schema.json` (JSON Schema 2020-12) + `README.md` (10 mục) |
| Dữ liệu base | `FTS Server/data/ptb/base/AIRAC-2026-10-29/<ICAO>.json` × 22, 4,4 MB |
| PTB | 607 (SID 195 / STAR 264 / IAP 148), 0 PTB không tên, tất cả loại RNP (có bảng mã hóa) |
| Chặng | 4 560; 2 770 có ràng buộc độ cao (AT 730, AT_OR_ABOVE 1 602, AT_OR_BELOW 222, BETWEEN 216); 692 có tốc độ (đều AT_OR_BELOW); 0 RAW |
| Holding | 275 dòng; waypoint có tọa độ AIP: 741 |
| Validator schema + bất biến ngữ nghĩa | 25 file (22 base + 3 ví dụ), 0 lỗi |
| Kiểm chứng độc lập từ bảng thô | 4 560 chặng thô = 4 560 chặng canonical, 0 ràng buộc lệch, 0 trang lệch chưa giải thích |
| `can_xac_nhan` | 145 mục (mục 4) |
| Test | 150 pass (62 parser AIP + 88 công cụ PTB/resolver); `ruff check` sạch cho `tools/airways/ptb` và `ptb_resolver.py` |

So với báo cáo Phase 1 (566 PTB / 4 526 chặng): tăng 41 PTB và 34 chặng do sửa parser (mục 5), không phải do thêm nguồn.

## 2. Phase 2 — schema chuẩn

Mô hình: một file cho một sân bay trong một lớp (`layer`: base hoặc sup, cửa sổ hiệu lực, `supersedes`).
Mỗi PTB có `id` = `<ICAO>/<kind>/<tên>` (khóa ghi đè giữa các lớp), `runways`, `category` (RNP hoặc CONVENTIONAL),
`status` (published hoặc withdrawn), `source` (tài liệu, phương pháp bảng hoặc nhập tay, trang, mã, ngày chart),
`segments[]` với vai trò (common, transition, initial, intermediate, final, missed...) và `legs[]`.
Holding có `id` = `<ICAO>/HOLDING/<fix>[#n]`, thời gian theo phút kèm điều kiện mực bay.

Ràng buộc giữ nguyên dấu của AIP: `AT`, `AT_OR_ABOVE`, `AT_OR_BELOW`, `BETWEEN` với `lower_ft`/`upper_ft`,
kèm giá trị nguồn (m, FL, ft; km/h, kt) và chuỗi thô. Quy đổi: ft = round(m × 3,28084), FL × 100, kt = round(km/h × 0,539957).
Fix đầu/cuối đường CHC đặt tên `RW<rwy>` kèm `fix_role` (MAPT hoặc THR). Chặng còn giữ `tch_m`, `climb_gradient_pct`, `descent_gradient_pct`.

Ví dụ kèm theo (đều qua validator): `vi_du/VVDN_nhap_tay_truyen_thong.json` (PTB truyền thống nhập tay),
`vi_du/VVDN_rnp_trich_tu_base.json`, `vi_du/sup/SUP-VD01-2026/VVDN.json` (lớp SUP mẫu).

## 3. Phase 3 — chuẩn hóa, đối soát, kiểm chứng

### 3.1 Chuẩn hóa

`chuan_hoa_ptb.py` đọc `procedures.json`, `holdings.json`, `waypoints.json` của Phase 1 và ghi `base/AIRAC-2026-10-29/<ICAO>.json`
cùng `chuan_hoa_bao_cao.json`. Không có PTB nào bị loại (`loai_tru` = 0).

| ICAO | PTB (SID/STAR/IAP) | chặng | độ cao | BETWEEN | tốc độ | holding | waypoint | can_xac_nhan |
|---|---|--:|--:|--:|--:|--:|--:|--:|
| VVBM | 41 (12/20/9) | 211 | 158 | 0 | 7 | 17 | 45 | 0 |
| VVCA | 17 (6/6/5) | 107 | 81 | 5 | 24 | 11 | 38 | 0 |
| VVCI | 30 (12/14/4) | 205 | 139 | 3 | 17 | 10 | 3 | 23 |
| VVCM | 6 (2/2/2) | 34 | 28 | 2 | 1 | 7 | 13 | 0 |
| VVCR | 34 (8/10/16) | 285 | 190 | 9 | 8 | 26 | 0 | 2 |
| VVCS | 18 (6/8/4) | 111 | 80 | 0 | 3 | 11 | 27 | 0 |
| VVCT | 38 (13/19/6) | 197 | 135 | 19 | 14 | 12 | 0 | 32 |
| VVDB | 7 (2/3/2) | 46 | 26 | 2 | 8 | 4 | 21 | 1 |
| VVDH | 18 (4/8/6) | 119 | 77 | 6 | 34 | 14 | 43 | 3 |
| VVDL | 25 (6/13/6) | 134 | 97 | 5 | 37 | 16 | 51 | 0 |
| VVDN | 40 (8/24/8) | 291 | 179 | 14 | 55 | 38 | 60 | 3 |
| VVNB | 96 (15/65/16) | 1 044 | 544 | 61 | 246 | 72 | 112 | 13 |
| VVPB | 15 (7/5/3) | 124 | 104 | 9 | 3 | 13 | 0 | 0 |
| VVPC | 21 (8/7/6) | 136 | 83 | 21 | 20 | 25 | 0 | 15 |
| VVPK | 22 (8/8/6) | 148 | 92 | 4 | 12 | 18 | 48 | 7 |
| VVPQ | 34 (11/11/12) | 221 | 144 | 17 | 9 | 12 | 43 | 1 |
| VVRG | 19 (8/8/3) | 99 | 71 | 5 | 8 | 12 | 27 | 0 |
| VVTH | 15 (4/5/6) | 86 | 65 | 0 | 28 | 12 | 30 | 1 |
| VVTS | 56 (30/13/13) | 631 | 248 | 29 | 113 | 9 | 131 | 13 |
| VVTX | 16 (4/6/6) | 104 | 70 | 2 | 21 | 9 | 32 | 3 |
| VVVD | 14 (7/6/1) | 43 | 29 | 0 | 4 | 8 | 0 | 8 |
| VVVH | 25 (7/12/6) | 184 | 130 | 3 | 20 | 14 | 20 | 20 |
| **Tổng** | **607 (195/264/148)** | **4 560** | **2 770** | **216** | **692** | **275** | **741** | **145** |

Cột holding là số dòng holding sau khi gộp theo fix và điều kiện (Phase 1 đếm 475 dòng thô).

### 3.2 Đối soát với hình học hiển thị (`doi_soat_ptb.py`, chi tiết trong `BaoCao_DoiSoat_Phase3.md`)

- Tên PTB: 275 khớp đúng tên, 144 khớp qua 138 quy tắc alias (`FTS Server/data/ptb/alias_ten_ptb.json`, R1–R10), 188 không khớp. 702 PTB hiển thị không có trong AIP (phần lớn là PTB truyền thống và biến thể hiển thị).
- Hình học hiển thị thuộc chu kỳ AIRAC khác: VVPQ (0 PTB khớp kể cả alias); VVCM, VVNB, VVTS khớp dưới một nửa (ví dụ VVTS 'AC 7A' so với 'AC 1P' của AIP).
- Tọa độ waypoint: 741 điểm AIP, 453 trùng geojson trong 30 m, 0 lệch 30–185 m, 1 lệch trên 185 m (VVDN KANGU, 548 m), 287 không có điểm cùng tên trong geojson.
- Fix chặng thiếu tọa độ AIP: 308 có điểm cùng tên trong geojson (có thể lấy ở Phase 5, bắt buộc `can_xac_nhan`), 13 không có ở đâu (VVPQ 8, VVTS 5). Năm sân bay không có tọa độ AIP nào trong bảng: VVCR, VVCT, VVPB, VVPC, VVVD.
- Nghi vấn logic độ cao: 25 (4 "mạnh", đều ở VVPQ RNP X/Y/Z 10: MIHER 220 m rồi PQ501 900 m; cần xem chart).

### 3.3 Kiểm chứng độc lập (`_verify_ptb_canonical.py`)

Script không dùng parser lẫn bộ chuẩn hóa: đọc lại từng ô của `*.tables.json`, tự nhận dạng loại ràng buộc, đơn vị
và quy đổi, rồi so với file canonical. Kết quả 22 sân bay: chặng thô = chặng canonical (4 560), ràng buộc khớp 100 %, 0 lệch, exit 0.
Chi tiết trong `FTS Server/tools/airways/ptb/verify_phase3.json`.

## 4. `can_xac_nhan` (145 mục, `chuan_hoa_bao_cao.json`)

| Lý do | Số mục | Ghi chú |
|---|--:|---|
| AIP không ghi đường CHC trên trang bảng | 119 | PTB có `runways` rỗng; lấy từ chart ở Phase 5 hoặc người dùng xác nhận |
| Thời gian holding lỗi font (cid), chỉ giữ phần đọc được | 12 | VVPK, VVVH |
| Hướng in bị cắt, không đọc hết | 7 | giữ phần đọc được |
| Không xác định đơn vị cột thời gian/cự ly (bảng holding không tiêu đề) | 3 | |
| Thời gian: dấu '=' đọc như '<=' (lỗi font) | 2 | |
| Nav spec in sai chính tả 'RNP ACPH' | 1 | đọc thành RNP APCH |
| BETWEEN có biên dưới ≥ biên trên: VVVH/STAR/GUKAL 1H, IDOTA `+FL130 -2150` | 1 | để `alt` = null, giữ chuỗi thô; cần đối chiếu chart |

Theo sân bay: VVCT 32, VVCI 23, VVVH 20, VVPC 15, VVNB 13, VVTS 13, VVVD 8, VVPK 7, VVDH 3, VVDN 3, VVTX 3, VVCR 2, VVDB 1, VVPQ 1, VVTH 1; 7 sân bay còn lại 0.

## 5. Sửa parser Phase 1 trong đợt này (`parse_aip_tables.py`, 62 test)

- Đơn vị theo tiêu đề bảng (VVDL in ft / NM / kt, các sân bay khác m / km / km/h); quy đổi NM → km, giữ `dist_raw`.
- Tiêu đề cột bị cắt, cột "MaxSpeed"; ô hai dòng chỉ có gạch ngang; dòng tiêu đề mảnh ('Speed') không còn bị coi là tên.
- Dấu mốc ngoài bảng ('KAMGO 1A TRANSITION', 'FROM TS812') gán đúng đoạn cho VVCR, VVTS; tên dính ('DAN 1QARRIVAL') ở VVPK.
- Bảng chặng không tiêu đề cột (trang tiếp theo, MISSED APPROACH) dùng lại bộ cột của bảng trước; holding không tiêu đề có tiêu đề tổng hợp và bị gắn cờ đơn vị.
- Bảng IAP trên trang sau trang STAR không còn bị nối vào STAR (VVCA, VVTX); mỗi trang IAP là một PTB, tên lấy từ phần đầu trang khi bảng không có tên (VVNB 2 → 16 IAP, VVDB, VVDH, VVPQ, VVTH, VVTX).
- Tên IAP có chữ APPROACH trước RWY (VVPB 2021: 'RNP Z APPROACH RWY 09'): trước đây 24 chặng RNP Z 09 bị gộp vào RNP Z 27.
- Lỗi một byte backspace lọt vào regex `^\s*INITIAL\b` khi vá bằng heredoc làm 8 IAP mất tên; đã sửa, mọi file nguồn được quét lại không còn byte điều khiển.

Kiểm tra chéo sau cùng: 148 IAP, tên mỗi PTB đều xuất hiện trong phần đầu trang của mọi trang thuộc nó (0 lệch).

## 6. Phase 4 — lớp SUP và tập hiệu lực

`WebATM/server/ptb_resolver.py` (chỉ dùng thư viện chuẩn, 11 test): `tap_hieu_luc(icao, ngay, data_dir)` chọn lớp base mới nhất
có `effective_from` ≤ ngày, rồi áp các SUP có `effective_from` ≤ ngày < `effective_to` theo thứ tự; ghi đè theo `id` PTB,
`withdrawn` gỡ PTB, `supersedes` bỏ cả một lớp; mỗi PTB mang `lineage` (lớp, loại, file). `lich_su` liệt kê các lớp,
`san_bay_co_du_lieu` liệt kê sân bay. VVGB và VVLT (chỉ có trong SUP) sẽ vào bằng cơ chế này khi có tài liệu.
Quy trình thêm SUP mô tả ở README mục 6.

## 7. Chạy lại toàn bộ (thứ tự)

```
python -I -X utf8 "FTS Server/tools/airways/aip_pdf/parse_aip_tables.py" "PDF AIP/eAIP_2026-10-29/_out/<ICAO>"   # 22 lần
python -I -X utf8 "FTS Server/tools/airways/aip_pdf/kiem_ke_phase1.py"
python -I -X utf8 "FTS Server/tools/airways/ptb/chuan_hoa_ptb.py"
python -I -X utf8 "FTS Server/tools/airways/ptb/kiem_tra_schema.py"
python -I -X utf8 "FTS Server/tools/airways/ptb/doi_soat_ptb.py"
python -I -X utf8 "FTS Server/tools/airways/ptb/_verify_ptb_canonical.py"
python -m pytest -q "FTS Server/tools/airways/aip_pdf/tests" "FTS Server/tools/airways/ptb/tests"
```

Mọi bước xác định (không dùng giờ hệ thống); cùng nguồn cho cùng kết quả.

## 8. Quyết định còn mở (cần người dùng trước Phase 5)

1. Phạm vi: chỉ 607 PTB RNP có bảng, hay nhập tay thêm khoảng 450 PTB truyền thống (ILS/VOR/NDB, SID/STAR cũ) theo mẫu `vi_du/VVDN_nhap_tay_truyen_thong.json`.
2. Chính sách áp ràng buộc có dấu vào engine (ADDWPT chỉ nhận một độ cao/tốc độ = AT): nhắm biên chặt, kiểm tra sau mô phỏng, hay mở rộng engine.
3. Hình học hiển thị khác chu kỳ AIRAC ở VVPQ, VVTS, VVNB, VVCM: dựng lại từ waypoint AIP hay giữ kèm cảnh báo.
4. Bốn điểm dữ liệu cần đối chiếu chart: VVVH GUKAL 1H tại IDOTA (`+FL130 -2150`), VVDN KANGU lệch 548 m, VVPQ RNP X/Y/Z 10 (MIHER 220 m → PQ501 900 m), 119 PTB không ghi đường CHC.
