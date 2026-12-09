# Báo cáo kiểm chứng VVDN-PTB-RNP-CUASO (Phase 6: ràng buộc PTB qua engine)

Ngày: 2026-12-09. Tiếp nối Phase 5 (`FTS Server/tools/airways/output/BaoCao_TichHop_PTB_Phase5.md`).

> **Ghi chú Phase 7 (2026-12-09):** khuyến nghị ở mục 6 đã được chốt thành chính sách mặc định `bien_co_du_tru`
> (`WebATM/server/ptb_targets.py`), xem `FTS Server/tools/airways/output/BaoCao_ChotChinhSach_PTB_Phase7.md`.
> Bộ file `VVDN-PTB-RNP-CUASO.*` trong thư mục này nay là kết quả chạy với chính sách mới; kết quả CS1 và biến thể
> CS2 mô tả dưới đây nằm ở commit `c6c4776` (`VVDN-PTB-RNP-CUASO.*` và `VVDN-PTB-RNP-CUASO-CS2.*`). Tùy chọn
> `--bien-the=CS2` của bộ sinh và bộ kiểm chứng không còn.

## 1. Câu hỏi kiểm chứng

Dữ liệu PTB chuẩn (`FTS Server/data/ptb`, AIRAC 2026-10-29) đưa vào engine Vatm-Engine theo chính sách **biên ít thay đổi nhất** (`WebATM/server/ptb_targets.py`): mỗi điểm chỉ nhận MỘT độ cao và MỘT tốc độ (`ADDWPT lat,lon,alt,spd`). Câu hỏi: tàu bay mô phỏng có đi qua từng fix **trong cả cửa sổ ràng buộc của AIP** (biên dưới và biên trên) hay không, không chỉ đạt giá trị mục tiêu.

Phạm vi: sân bay VVDN, đường CHC 35L, 33 tàu A320, mỗi tàu một PTB RNP:

| Nhóm | Số tàu | Cách bay |
|---|--:|---|
| SID 35L | 8 | tạo tàu đã rời đất tại điểm cách ngưỡng RW35L 2 000 m trên tim 35L (35 ft, 160 kt), bay hết SID |
| STAR 35L → RNP Z 35L | 24 | tạo tàu tại fix đầu STAR (16 000 ft, 280 kt; hạ xuống 12 900 ft cho CQ 2K/2L vì tới TAMKY cần 519 ft/NM), bay STAR, nối đoạn RNP Z 35L có fix đầu trùng fix cuối STAR, tới MAPT RW35L |
| IAP bay riêng | 1 | RNP Y 35L từ KONGA (không STAR 35L nào kết thúc tại KONGA) |

Ba STAR không ghi đường CHC trên trang bảng AIP (CQ 2K, KUMUN 2K, SADIN 2K) vẫn bay vì kết thúc tại TAMLA như các STAR 35L khác; kết quả gắn `can_xac_nhan`. Không bay holding, không bay missed approach, không có phân cách hay lăn. Ba PTB truyền thống (ILS U/V) ngoài phạm vi RNP.

Tổng: 260 điểm bay, 192 điểm có ràng buộc độ cao, 35 điểm có ràng buộc tốc độ. 240 điểm có tọa độ AIP; 20 điểm trên 10 fix SID (DN456, HOKIN, KEMSY, KONCO, LAIKA, PHULU, TANNA, TRABE, VIDEN, XAQUA) AIP không ghi tọa độ trong bảng mã hóa, lấy từ geojson hiển thị (KMZ) và đánh dấu `can_xac_nhan`.

## 2. Bộ file

| File | Vai trò |
|---|---|
| `vvdn_ptb_rnp_cuaso_rules.json` | Tham số thử nghiệm (điều kiện ban đầu, dung sai), quy tắc nối STAR→IAP, mô tả chữ của chính sách `chinh_sach` (Phase 7; trước đó là biến thể CS2). Ghi rõ từng giả định. |
| `_gen_vvdn_ptb_rnp_cuaso.py` | Bộ sinh: đọc PTB chuẩn qua resolver, mục tiêu qua `ptb_targets.ap_dung_chinh_sach` trên chuỗi STAR→IAP đã nối. Sinh lại cho cùng md5. |
| `_verify_vvdn_ptb_rnp_cuaso.py` | Kiểm chứng **độc lập**: đọc thẳng JSON PTB chuẩn và geojson, tự dựng lại chuỗi fix, cửa sổ và mục tiêu theo chính sách; không import bộ sinh, `ptb_targets` hay `ptb_resolver`. Chạy mô phỏng headless, ghi `.track.json` (1 mẫu/s), đo tại điểm gần fix nhất. |
| `VVDN-PTB-RNP-CUASO.scn`, `.plan.json`, `.ketqua.json` | Kịch bản, kế hoạch (tàu → PTB → điểm → cửa sổ), kết quả đo từng fix (từ Phase 7: theo chính sách `bien_co_du_tru`) |

Chạy lại:

```
.venv\Scripts\python.exe -X utf8 "FTS Server\scenario\_gen_vvdn_ptb_rnp_cuaso.py"
.venv\Scripts\python.exe -X utf8 "FTS Server\scenario\_verify_vvdn_ptb_rnp_cuaso.py"            # ~5 phút, có mô phỏng; --static: chỉ phần A
```

## 3. Tiêu chí đo

- Vị trí qua fix = mẫu quỹ đạo gần fix nhất. Lệch ngang cho phép 2,5 NM với fix fly-by (engine cắt góc) và 1,0 NM với fix fly-over.
- Độ cao đạt khi `biên dưới − 150 ft ≤ độ cao ≤ biên trên + 150 ft`. Tốc độ đạt khi `CAS ≤ giới hạn + 10 kt`.
- Fix đầu (nơi tạo tàu) không tính vì độ cao/tốc độ ở đó là điều kiện ban đầu.

## 4. Kết quả

### 4.1 Chính sách gốc (CS1, biên ít thay đổi nhất)

| Mục | Kết quả | Nội dung |
|---|---|---|
| A1–A5 | ĐẠT | 33 tàu, chuỗi fix trùng chuỗi tự tính, 260 ADDWPT trùng tọa độ AIP trong 5 m, 196 mục tiêu đúng chính sách tái hiện độc lập, điểm xuất hiện đúng tham số |
| B1–B4 | ĐẠT | 33/33 tàu xuất hiện, không tàu nào "trôi", mọi tàu tới fix cuối, 260/260 lượt qua fix trong lệch ngang cho phép |
| B5 | KHÔNG ĐẠT | Độ cao: **190/192** fix trong cửa sổ. STA12 HUE 1N tại LINDA 11 526 ft (AIP +FL120); STA20 PAPRA 2L tại JUMUP 8 280 ft (AIP −2450 +1700 m = 5 577–8 038 ft) |
| B6 | KHÔNG ĐẠT | Tốc độ: **22/35** fix đạt. 13 fix vượt 12–94 kt (DN369, MONRY, LOLUC, TAWAN, VIDAN, NOCKA) |
| B7 | ĐẠT | 25/25 tàu đến qua ngưỡng RW35L trong 0,3 NM, độ cao trong cửa sổ (@23 m) |

Theo loại biên (CS1): AT 75/75 (sai số lớn nhất 72 ft); AT_OR_BELOW→biên trên 17/17; BETWEEN→biên dưới (SID) 4/4; AT_OR_ABOVE→biên dưới 85/86; BETWEEN→biên trên (STAR) 9/10. Dư so với biên dưới khi xuống: trung vị 0 ft, 17/90 fix âm (thấp hơn biên), thấp nhất −474 ft. Dư so với biên trên: trung vị 0 ft, 6/27 fix âm, nhất −242 ft.

### 4.2 Biến thể CS2 (biên có dự trữ 300 ft + giảm tốc sớm một chặng + giữ tốc độ)

| Mục | Kết quả | Nội dung |
|---|---|---|
| A1–A5, B1–B4, B7 | ĐẠT | như CS1 (251 mục tiêu đúng chính sách CS2 tái hiện độc lập) |
| B5 | KHÔNG ĐẠT | Độ cao **190/192**: STA06 CAHEO 1N và STA12 HUE 1N tại LINDA 11 819 / 11 788 ft (mục tiêu 12 300, AIP +FL120). JUMUP đạt (biên trên 27/27 đều dư ≥ 173 ft) |
| B6 | KHÔNG ĐẠT | Tốc độ **34/35**: còn STA16 KUMUN 2L tại NOCKA 283 kt (AIP −410 km/h = 221 kt) |

Dư so với biên dưới khi xuống: trung vị +300 ft, chỉ 3/90 âm (nhất −212). Dư so với biên trên: trung vị +300, không fix nào âm. CAS − giới hạn: trung vị 0, chỉ 1 fix vượt quá 10 kt. CAS tối đa dưới 10 000 ft giảm từ 350 kt (CS1, 11/24 tàu STAR) xuống 297 kt.

### 4.3 Bảng theo tàu (CS1)

| Tàu | PTB | fix qua | độ cao đạt | tốc độ đạt | vi phạm |
|---|---|--:|--:|--:|---|
| SID01–SID08 | 8 SID 35L | 44 | 17/17 | 4/4 | – |
| STA01 | BUNTA 2K → RNP Z (TAMLA) | 12 | 9/9 | 1/2 | DN369 259 kt / −420 km/h |
| STA02 | BUNTA 2L → RNP Z (TAWAN) | 7 | 7/7 | 1/2 | DN369 259 kt |
| STA03 | BUNTA 2M → RNP Z (TAMLA) | 12 | 8/8 | 0/1 | MONRY 276 kt / −390 |
| STA04 | BUNTA 2N → RNP Z (LOLUC) | 7 | 7/7 | 0/1 | LOLUC 231 kt / −390 |
| STA05 | CAHEO 1L → RNP Z (TAWAN) | 6 | 6/6 | 2/2 | – |
| STA06 | CAHEO 1N → RNP Z (LOLUC) | 7 | 6/6 | 0/1 | LOLUC 228 kt |
| STA07 | CAHEO 2K → RNP Z (TAMLA) | 11 | 8/8 | 2/2 | – |
| STA08 | CAHEO 2M → RNP Z (TAMLA) | 12 | 7/7 | 0/1 | MONRY 276 kt |
| STA09 | CQ 2K → RNP Z (TAMLA) [can_xac_nhan] | 8 | 6/6 | 0/1 | MONRY 279 kt |
| STA10 | CQ 2L → RNP Z (TAMLA) | 5 | 5/5 | 0/0 | – |
| STA11 | HUE 1L → RNP Z (TAWAN) | 6 | 6/6 | 2/2 | – |
| STA12 | HUE 1N → RNP Z (LOLUC) | 7 | 5/6 | 1/1 | LINDA 11 526 ft / +FL120 |
| STA13 | HUE 2K → RNP Z (TAMLA) | 11 | 8/8 | 2/2 | – |
| STA14 | HUE 2M → RNP Z (TAMLA) | 12 | 7/7 | 1/1 | – |
| STA15 | KUMUN 2K → RNP Z (TAMLA) [can_xac_nhan] | 11 | 8/8 | 1/2 | VIDAN 282 kt / −420 |
| STA16 | KUMUN 2L → RNP Z (TAMLA) | 6 | 6/6 | 0/1 | NOCKA 283 kt / −410 |
| STA17 | LATOM 2K → RNP Z (TAMLA) | 12 | 9/9 | 1/2 | VIDAN 239 kt |
| STA18 | LATOM 2L → RNP Z (TAMLA) | 7 | 7/7 | 0/0 | – |
| STA19 | PAPRA 2K → RNP Z (TAMLA) | 10 | 8/8 | 2/2 | – |
| STA20 | PAPRA 2L → RNP Z (TAWAN) | 6 | 5/6 | 0/1 | JUMUP 8 280 ft / −2450 +1700 m; TAWAN 305 kt / −390 |
| STA21 | SADIN 2K → RNP Z (TAMLA) [can_xac_nhan] | 12 | 9/9 | 1/2 | VIDAN 239 kt |
| STA22 | SADIN 2L → RNP Z (TAMLA) | 7 | 7/7 | 0/0 | – |
| STA23 | VILOT 2K → RNP Z (TAMLA) | 12 | 9/9 | 1/2 | VIDAN 239 kt |
| STA24 | VILOT 2L → RNP Z (TAMLA) | 7 | 7/7 | 0/0 | – |
| IAP01 | RNP Y 35L từ KONGA | 3 | 3/3 | 0/0 | – |

Chi tiết từng fix (thời điểm, lệch ngang, độ cao, CAS, cửa sổ, mục tiêu) trong `VVDN-PTB-RNP-CUASO.ketqua.json` và `VVDN-PTB-RNP-CUASO-CS2.ketqua.json` tại commit `c6c4776`.

## 5. Nguyên nhân đã đo được (hành vi engine, không phải lỗi dữ liệu)

Dữ liệu AIP và chính sách được tái hiện độc lập trùng 100 % (A3, A4). Mọi điểm AT (75) đạt với sai số ≤ 72 ft. Các sai lệch còn lại đến từ cách engine thực hiện VNAV:

1. **Ràng buộc tốc độ "đạt tại fix" được engine hiểu là "bắt đầu đổi tốc độ trước fix một cự ly tính theo gia tốc tối đa"** (`bluesky/traffic/autopilot.py` dòng 433, `distaccel(tas, nexttas, axmax)`). Khi đang xuống ~1 600 ft/phút, A320 chỉ giảm được ~0,8 kt/s nên tới fix vẫn nhanh hơn giới hạn 12–94 kt (STA02: HINTA 337 kt → DN369 259 kt, giới hạn 227). Đặt giới hạn tốc độ ở fix liền trước (CS2) đưa 13 vi phạm về 1.
2. **Đoạn không có mốc tốc độ: engine tăng tới VMO** (350 kt CAS, `A320__.OPF`), kể cả dưới 10 000 ft (11/24 tàu STAR trong CS1, ví dụ STA20 từ 286 lên 350 kt khi bay bằng ở 9 022 ft). Đây là lý do thứ hai khiến giảm tốc không kịp. Giữ tốc độ ràng buộc trước đó (hoặc tốc độ xuất hiện) trên mọi fix (CS2) đưa CAS tối đa dưới 10 000 ft về 297 kt.
3. **Mục tiêu đúng bằng biên dưới khi xuống: engine bắt đầu xuống về ràng buộc kế tiếp ngay tại điểm bắt đầu rẽ fly-by, trước khi qua fix.** LINDA (+FL120) rồi KONGA (−1850 m): ToD cho KONGA nằm đúng tại LINDA nên tàu rời 12 000 ft từ điểm rẽ (1,3–1,5 km trước fix) và ở ngang fix đã thấp hơn 212–474 ft. Dự trữ 300 ft (CS2) chưa đủ cho hai tàu này; cần 500 ft hoặc sửa engine để giữ ràng buộc đến khi qua fix.
4. **Mục tiêu đúng bằng biên trên khi xuống: ToD tính theo góc cố định 300 ft/NM** (`autopilot.py` dòng 27 và 603) không xét V/S đạt được; ở 392 kt GS tàu không xuống kịp nên cao hơn biên trên 242 ft (STA20 JUMUP). Dự trữ 300 ft (CS2) giải quyết hết 27/27 fix biên trên.
5. **Ràng buộc tại fix đầu tiên sau điểm xuất hiện** (STA16 KUMUN → NOCKA: 16 000 ft, 280 kt → +FL100, −410 km/h): không có fix nào trước để giảm tốc sớm, và NOCKA là fix fly-by góc lớn (điểm gần nhất cách 3,8 km). Đây là giới hạn của điều kiện ban đầu thử nghiệm, không phải của dữ liệu.

## 6. Kết luận cho chính sách Phase 5

- Chính sách **biên ít thay đổi nhất** đúng về dữ liệu và đủ cho **độ cao tại điểm AT** và **SID** (100 %). Với STAR/IAP, 190/192 fix độ cao đạt nhưng phần dư trung vị bằng 0: tàu bay sát biên, không có dự trữ cho sai số bay.
- Khuyến nghị (cần người dùng chốt, Phase 7): (a) thêm dự trữ 300 ft về phía trong cửa sổ cho biên dưới/biên trên khi xuống (BETWEEN hẹp → trung điểm), cân nhắc 500 ft cho biên dưới trước đoạn xuống dài; (b) đặt mỗi giới hạn tốc độ ở cả fix liền trước; (c) luôn truyền tốc độ cho mọi waypoint (giữ giới hạn trước đó), vì engine không có tốc độ xuống mặc định hợp lý. Ba điều này đã được thử trong CS2: tốc độ 34/35, biên trên 27/27, biên dưới 87/90.
- Hai sửa engine đáng cân nhắc thay cho dự trữ: giữ ràng buộc độ cao tới khi qua fix (không xuống từ điểm rẽ fly-by); tính ToD theo V/S đạt được thay cho góc cố định.

## 7. Giả định và việc còn mở

- Điều kiện ban đầu (16 000 ft / 280 kt cho STAR; 35 ft / 160 kt tại 2 000 m cho SID; 300 ft dự trữ; dung sai 150 ft / 10 kt / 2,5 NM) là tham số thử nghiệm, ghi trong `gia_dinh_kiem_chung` của rules, không phải dữ liệu AIP.
- 10 fix SID lấy tọa độ từ KMZ (AIP không ghi trong bảng mã hóa): cần đối chiếu trang waypoint list của AIP (việc của Phase 2–4 bổ sung).
- Chưa kiểm: holding (275 holding của 22 sân bay), missed approach, 35R, tàu HEAVY/ATR, các sân bay khác (chạy lại bộ sinh với `san_bay` khác cần geojson/IAP nối được: VVBM, VVCT, VVPB, VVDN khớp tốt nhất).
- Chưa nối bộ sinh kịch bản khai thác (`capacity_scenario_engine.py`, `_gen_vvdn_*`) sang dữ liệu chuẩn; kịch bản này chỉ kiểm chứng ràng buộc.
