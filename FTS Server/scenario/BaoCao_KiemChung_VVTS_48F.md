# Báo cáo kiểm chứng — VVTS-48F-TS426 (21/12/2026)

48 chuyến Tân Sơn Nhất (24 ARR / 24 DEP) theo SID/STAR trong
`Bang_SID_STAR.docx`; luồng đến hội tụ tại **TS426 giãn cách 150 giây**, sau
TS426 thả tự do theo hiệu năng BADA. Decision-support / Non-operational.

Chạy: `IC Kich_ban_TSN-LT_NEW/VVTS-48F-TS426`

## 1. Bộ file

| File | Vai trò |
|---|---|
| `tsn48_nguon_docx.json` | 48 chuyến trích nguyên văn từ file Word |
| `_build_tsn48_chains.py` → `tsn48_chains.json` | Chuỗi waypoint có thứ tự cho 12 PTB |
| `_build_tsn48_rules.py` → `vvts_48f_rules.json` | Loại tàu bay + tham số + lịch mục tiêu |
| `_tsn48_common.py` | Hàm dùng chung (calib + gen); verifier KHÔNG dùng |
| `_calib_vvts48f.py` → `.calib.json` | Đo ETE tới TS426 + tính ngược mốc thả |
| `_gen_vvts48f.py` → `VVTS-48F-TS426.scn` | Sinh kịch bản (1.495 dòng) |
| `_verify_vvts48f.py` → `.kiemchung.csv` | Kiểm chứng độc lập 8 mục + CSV |

## 2. Ba phát hiện về dữ liệu nguồn (đo được, không phải giả định)

1. **Hình học KMZ vẽ NGƯỢC chiều bay**: chặng tên `A-B` (bay A→B) có toạ độ
   đi từ B về A; mỗi chặng còn có 2 bản (thẳng 2 điểm + cung rẽ ở đầu chặng).
   Bộ dựng nối *thẳng + cung* rồi đảo lại.
2. **SOKAN (KMZ) = SULUK (kịch bản dự án)** — trùng toạ độ trong 3 m. Cả 5
   STAR đều kết thúc tại điểm này rồi nhập tiếp cận chung qua TS426.
3. **PTH 5D không tồn tại trong KMZ** (họ PTH chỉ có 5E/5M/6B) → người dùng
   chốt dùng **PTH 5E** thay thế, gắn `can_xac_nhan` trong rules.
   **ANBOV 5A** trong KMZ chỉ số hoá từ **BITIS** (không có chặng ANBOV–BITIS)
   → điểm thả của STAR này là BITIS, cũng gắn `can_xac_nhan`.

## 3. Hiệu chuẩn (bước 3) — một lượt mô phỏng, 14 cặp (STAR, loại tàu)

| STAR | ETE tới TS426 | Ghi chú |
|---|---|---|
| PTH 5D (dùng 5E) | 1.157 s | ngắn nhất |
| ANBOV 5A | 1.219 s | |
| NIXIV 5B | 1.333 s | |
| SAPEN 5B | 1.664 s | |
| DOVIN 5D | 2.000 s | dài nhất (vào từ 108 NM) |

- **ETE không đổi theo loại tàu bay** — đúng bản chất: STAR khống chế tốc độ
  tại mọi điểm nên mọi loại bay cùng tốc độ. Khác biệt BADA chỉ xuất hiện
  **sau TS426** (pha thả tự do) — xem mục 4.
- **Ghim FLYOVER tại TS426**: trước khi ghim, khúc quặt 30° (SOKAN 279° →
  TS424 249°) làm fly-by cắt góc **367 m**; sau khi ghim còn **1–7 m**.
- Chế độ A: **12 chuyến** thả giữa đường lúc T=0 (ETE > mốc mục tiêu),
  **12 chuyến** thả tại đúng điểm đầu STAR với T_spawn ≥ 0.

## 4. Kết quả kiểm chứng — 8/8 mục ĐẠT

| # | Mục | Kết quả |
|---|---|---|
| 1 | Đủ 48 chuyến xuất hiện | 48/48 |
| 2 | **Sai số qua TS426 ≤ ±2 s** | **24/24 chuyến đạt** (hầu hết 0,0 s) |
| 3 | Giãn cách liên tiếp tại TS426 | min 149,0 / max 150,0 s |
| 4 | Bay qua đúng TS426 (FLYOVER) | lệch lớn nhất 158 m |
| 5 | Tàu đến chạm đất | 24/24 |
| 6 | **Giãn cách tại ngưỡng CHC** | **min 103 / TB 150 / max 197 s** |
| 7 | Chuyến đi cất cánh + leo > 3.000 ft | 24/24 |
| 8 | Không tàu kẹt trên không | 0 |

**Mục 6 chính là kết quả đáng giá nhất**: vào TS426 đều tăm tắp 150 s, nhưng
tới ngưỡng đường CHC giãn cách **nén còn 103 s hoặc giãn tới 197 s** — biến
thiên **−31% … +31%** hoàn toàn do chênh lệch hiệu năng BADA giữa các loại
tàu bay ở pha tiếp cận (ví dụ cặp nén nhất kết thúc bằng **A333 thân rộng**
bám sau tàu thân hẹp; cặp giãn nhất là **A321 → A21N**). Đây là bằng chứng
định lượng cho thấy giãn cách tại điểm hội tụ **không** bảo toàn tới ngưỡng
CHC — thông tin trực tiếp phục vụ bài toán sequencing.

## 5. Giới hạn / cần xác nhận
- `PTH 5D` → dùng hình học `PTH 5E`; `ANBOV 5A` thả từ `BITIS`.
- **Loại tàu bay là giả định hợp lý theo hãng/đường bay**, không phải dữ liệu
  khai thác thật — cần đối chiếu lịch bay thực tế nếu dùng cho báo cáo chính thức.
- Khống chế alt/speed tại các điểm cung rẽ kế thừa từ điểm có số liệu phía sau
  (`nguon_khong_che: ke_thua_diem_sau`, `can_xac_nhan: true`).

## 6. Bổ sung pha mặt đất — nhân biên đạo TSN-2CAP-25LR cho 24 cặp (21/12)

Theo yêu cầu người dùng, kịch bản 48 chuyến nay **lặp đúng biên đạo của
TSN-2CAP-25LR** cho từng cặp i = 1…24:

| Pha | Diễn biến |
|---|---|
| DEP(i) | Lăn từ **bến 14** → đường N → S1 → dừng chờ **mũi 326°** |
| DK1 | ARR(i) vượt thềm 25R → DEP(i) vào đường CHC, mũi **249°** |
| DK2 | ARR(i) chạm bánh **+30 s** → DEP(i) chạy đà, bốc tại 1,2 NM, bay SID |
| ARR(i) | Thoát P5 ~50 kt → giảm dần về 0 tại điểm chờ trước 25L |
| DK3 | DEP(i) vượt cuối CHC → ARR(i) **cắt qua 25L** → S8 → V → **bến 80**, xoay **161°**, **DEL sau 10 s** |

Hiệu chuẩn bổ sung (đo thật, không đặt tay):
- **Chạm bánh sau TS426**: DOVIN 116 s · NIXIV 120 s · PTH 124 s · SAPEN 162 s.
- **Chạy đà vượt cuối 25L**: 63 s (thân rộng A333/A359/B77W/B789) · 65 s (thân hẹp).
- Bẫy ghi nhận: probe cất cánh **bị engine xoá ngay tại waypoint cuối** trước
  khi kịp ghi mẫu vượt cuối CHC → phải thêm điểm xa 20 NM mới đo được.

File kịch bản từ 1.495 → **17.618 dòng** (phần tăng là chuỗi MOVE lăn 0,5 s/lệnh).

### Kết quả: 12/12 mục ĐẠT (thêm 4 mục mặt đất)
| # | Mục | Kết quả |
|---|---|---|
| 9 | ARR về bến 80 và biến mất sau ~10 s | 24/24 |
| 10 | DEP lăn ra từ bến 14 | 24/24 |
| 11 | ARR cắt qua 25L chỉ sau khi DEP cùng cặp vượt cuối CHC | 24/24 cặp |
| 12 | Phân cách trên mặt đất ≥ 30 m | **min 302 m** (VJC226–RBA382) |

Mục 12 đáng chú ý: dù 48 tàu dùng chung hai tuyến lăn, khoảng cách gần nhất
vẫn **302 m** — nhịp 150 s đủ rộng để không có hai tàu cùng lúc trên một tuyến.
