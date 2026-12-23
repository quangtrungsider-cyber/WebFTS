# Chất vấn nhóm thiết kế — toạ độ ngưỡng RW07R (VVTS)

**Ngày lập:** 24/12/2026
**Người lập:** đội WebFTS
**Mức độ:** cần trả lời trước khi dựng kịch bản mô phỏng cho cấu hình TSN 07L/07R

---

## 1. Tóm tắt

Trong **cùng một tài liệu** `2026.12.23 Thuyết minh PTB VT cụm LT-TSN_V4.1.docx`, toạ độ ngưỡng
`RW07R` của Tân Sơn Nhất xuất hiện ở hai nơi với **hai giá trị khác nhau, lệch 69,17 m**.

Ngoài ra, **cả hai giá trị đều không khớp** với bộ AIRAC đang hiệu lực mà WebFTS đang dùng.

Chúng tôi **không tự chọn giá trị nào**. Đề nghị nhóm thiết kế xác nhận giá trị chuẩn.

---

## 2. Số liệu đối chiếu

### 2.1 Hai nguồn trong cùng tài liệu

| Ngưỡng | Bảng 7 (Số liệu đường CHC TSN) | Phụ lục A (bảng 97 lộ điểm) | Lệch |
|---|---|---|---|
| RW07L | 10°48'54.07"N – 106°38'13.65"E | 10°48'54,07"N – 106°38'13,65"E | **0,00 m** |
| **RW07R** | **10°48'41.61"N – 106°38'14.75"E** | **10°48'40,93"N – 106°38'12,58"E** | **69,17 m** |
| RW25L | 10°49'25.40"N – 106°40'10.37"E | 10°49'25,37"N – 106°40'10,31"E | 2,04 m |
| RW25R | 10°49'29.52"N – 106°39'47.57"E | 10°49'29,48"N – 106°39'47,43"E | 4,43 m |

`RW07L` khớp **tuyệt đối**. Điều này **loại trừ khả năng lệch hệ quy chiếu hay datum** —
nếu đổi datum thì cả bốn ngưỡng đều phải lệch.

### 2.2 Kiểm chéo bằng chính kích thước đường CHC do Bảng 7 công bố

Bảng 7 ghi: `07L/25R = 3050 × 45 m`, `07R/25L = 3828 × 45 m`, hướng thực `069,10°`.

Tính khoảng cách giữa hai ngưỡng của cùng một đường CHC từ mỗi nguồn:

| Nguồn toạ độ | 07L → 25R (công bố 3.050 m) | 07R → 25L (công bố 3.828 m) |
|---|---|---|
| **Bảng 7** | 3.055,3 m (lệch +5,3) | **3.762,9 m (lệch −65,1)** |
| **Phụ lục A** | 3.050,9 m (lệch +0,9) | **3.829,9 m (lệch +1,9)** |

**Toạ độ `RW07R` của Bảng 7 cho ra đường CHC ngắn hơn 65 m so với chính kích thước
mà Bảng 7 tự ghi ở cùng dòng.** Phụ lục A khớp trong vòng 2 m.

Hướng thực tính được: cả hai nguồn đều cho ~069,0°, khớp công bố 069,10°.

> **Nhận định của WebFTS:** Phụ lục A tự nhất quán, Bảng 7 tự mâu thuẫn.
> Nhiều khả năng **Bảng 7 là nơi có lỗi**. Đề nghị xác nhận.

---

## 3. Vấn đề lớn hơn: cả hai đều lệch so với AIRAC đang hiệu lực

Bộ AIRAC `AIRAC-2026-10-29` mà WebFTS đang dùng ghi `RW07R = 10.813849, 106.643395`.

| So với | Khoảng cách |
|---|---|
| Bảng 7 | 700,09 m |
| Phụ lục A | 769,14 m |

Và kiểm chéo chính bộ AIRAC đó:

| Cặp ngưỡng AIRAC | Khoảng cách tính được | Công bố | Lệch |
|---|---|---|---|
| RW07L → RW25R | 3.051,0 m | 3.050 m | +1,0 m ✔ |
| **RW07R → RW25L** | **3.060,8 m** | **3.828 m** | **−767,2 m** |

Tức trong bộ AIRAC, **cả hai đường CHC đều dài khoảng 3.050 m**, trong khi 07R/25L
phải dài 3.828 m.

---

## 4. Câu hỏi đề nghị nhóm thiết kế trả lời

1. **Giá trị `RW07R` nào là chuẩn** — Bảng 7 hay Phụ lục A? (Phép kiểm ở mục 2.2 chỉ ra
   Phụ lục A, xin xác nhận chính thức.)
2. Bảng 7 sẽ được **đính chính** trong bản phát hành tiếp theo chứ?
3. Toạ độ `RW07R` trong V4.1 **cách AIRAC đang hiệu lực khoảng 700–770 m**. Đây là:
   - (a) ngưỡng **dịch chuyển có chủ đích** theo thiết kế mới, hay
   - (b) bộ AIRAC WebFTS đang dùng đã **lỗi thời / sai**, hay
   - (c) hai nguồn đang nói về **hai điểm khác nhau** (ví dụ ngưỡng hạ cánh so với đầu
     đường CHC, hoặc ngưỡng dịch chuyển)?
4. Nếu là (a), **từ AIRAC nào** thì toạ độ mới có hiệu lực?
5. Hai lệch nhỏ ở `RW25L` (2,04 m) và `RW25R` (4,43 m) là **sai số làm tròn chấp nhận
   được**, hay cũng cần đính chính?

---

## 5. Ảnh hưởng tới WebFTS nếu chưa có trả lời

- **Chưa ảnh hưởng kịch bản đang chạy**: không kịch bản nào trong repo hiện dùng cấu
  hình TSN 07L/07R (các kịch bản TSN đang dùng 25L/25R).
- **Sẽ ảnh hưởng ngay** khi dựng kịch bản cấu hình hướng Đông cho TSN: sai 69 m ở ngưỡng
  làm lệch toàn bộ hồ sơ tiếp cận chót, các cổng đo tốc độ và điểm chạm bánh. Sai 700 m
  thì kịch bản không dùng được.
- Hiện WebFTS **giữ nguyên bộ AIRAC** và đã gắn cờ `can_xac_nhan` cho mục này; chưa ghi
  đè bằng giá trị nào của V4.1.

---

## 6. Cách tái lập các con số trong tài liệu này

Mọi số liệu trên tính bằng công thức phẳng cục bộ
(`dy = Δlat × 111132,95`, `dx = Δlon × 111319,49 × cos(lat_tb)`),
sai khác không đáng kể so với Vincenty ở cự ly vài km.

Nguồn đọc trực tiếp từ hai bảng của tệp
`2026.12.23 Thuyết minh PTB VT cụm LT-TSN_V4.1.docx` (Bảng 7 ở chỉ số bảng 7;
Phụ lục A ở chỉ số bảng 61, 98 hàng) và
`FTS Server/data/ptb/base/AIRAC-2026-10-29/VVTS.json`.
