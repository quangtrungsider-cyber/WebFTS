# Quy tắc khai thác, phân định chức năng và chia tải TMC – ARR
## APP Tân Sơn Nhất (VVTS) và APP Nội Bài (VVNB) — đường cơ sở hiện hành

> **Tệp cấu hình máy đọc:** [`FTS Server/data/app_tmc_arr_rules_vvts_vvnb.json`](../FTS%20Server/data/app_tmc_arr_rules_vvts_vvnb.json)
> **Lập:** 28/12/2026 · **Nguồn:** đặc tả nghiệp vụ do người dùng cung cấp cùng ngày.

---

## 0. Ba ràng buộc không được vi phạm

**0.1 — Không trộn với phương án tương lai.** Toàn bộ tài liệu này là **đường cơ
sở hiện hành** của VVTS và VVNB. Phương án thiết kế **LT–TSN ConOps V4.1** (ARR
TSN cố định trần 7.500 ft, TMC chia 3 phân khu trần FL185) là **một bộ số khác
hẳn**. Không dùng số của bên này cho bên kia theo bất kỳ chiều nào.

**0.2 — Zero-Assumption.** Chỉ dùng đúng con số trong đặc tả. Mục nào tài liệu
gốc không ghi rõ thì gắn `can_xac_nhan: true` kèm lý do và **hỏi lại người
dùng**. Tệp JSON hiện có **11 mục** mang cờ này — liệt kê ở §4.

**0.3 — Giữ nguyên kiến trúc.** Không sửa mã lõi BlueSky, không gỡ lớp LLM.

---

## 1. Đối chiếu toạ độ với dữ liệu trong repo

Đo ngày 28/12/2026 trên `FTS Server/data/aixm/**/normalized/` (990 điểm có tên).

### 1.1 Tân Sơn Nhất — 19 điểm biên ARR/TMC

| Hạng mục | Kết quả |
|---|---|
| `TSH`, `AS-01` … `AS-18` | **0/19 có toạ độ trong repo** |
| `TSH` trong `navaids.json` | Có bản ghi, **chỉ `designator`/`id`/`name`, không có toạ độ** |
| Toạ độ dùng được | **Có** — đặc tả cho đủ 19 điểm dạng DMS, đã đổi sang thập phân và nạp vào JSON |

**Đánh giá:** không phải thiếu dữ liệu. Đặc tả tự đủ để dựng 5 khối đa giác
ARR TSN (34 đỉnh). Việc cần làm là **nạp 19 điểm này vào kho AIXM** của repo để
mọi module dùng chung một nguồn, thay vì mỗi nơi chép lại một bản.

### 1.2 Khu chờ RNAV 1 Tân Sơn Nhất — khớp tuyệt đối

| Điểm | Lệch so với repo |
|---|---|
| `TUNBI` | 0,0 m |
| `BITIS` | 0,4 m |
| `VICAL` | 0,1 m |
| `DALAP` | 0,0 m |
| `NOKUM` | 0,0 m |

Năm điểm này đã có sẵn trong AIXM và **trùng khít** đặc tả. Đây là bằng chứng
độc lập cho thấy bộ toạ độ trong đặc tả chính xác tới từng mét — làm tăng độ
tin cậy cho 19 điểm `AS-*` chưa đối chiếu được.

### 1.3 Nội Bài — điểm ranh giới và bàn giao

| Điểm | Trạng thái | Toạ độ |
|---|---|---|
| `BISAX` | **CÓ** | 21,022780 N · 105,636390 E |
| `SUBUP` | **CÓ** | 21,383889 N · 105,816944 E |
| `PHUTA` | **CÓ** | 20,929720 N · 106,460560 E |
| `NOB` | **THIẾU TOẠ ĐỘ** | bản ghi có trong `navaids.json`, không có vị trí |
| `A1` … `A6` | **KHÔNG CÓ** | theo Sơ đồ Phụ lục 2 / AIP Việt Nam |

---

## 2. Phát hiện: `BISAX`/`SUBUP` chính là `SONTA`/`SUDON` đổi tên

MANOP Nội Bài **PB 04** (2024) gọi hai điểm bàn giao TMC→ARR là `SONTA` và
`SUDON`. TLKT **PB 07** (hiệu lực 03/9/2026) gọi là `BISAX` và `SUBUP`. Cả bốn
tên đều có trong AIXM của repo, và khi so toạ độ:

| Cặp | Khoảng cách |
|---|---|
| `BISAX` ↔ `SONTA` | **17,4 m** |
| `SUBUP` ↔ `SUDON` | **8,4 m** |

**Cùng một vị trí, chỉ đổi tên giữa hai phiên bản tài liệu.** Điều kiện 6.000 ft
cũng giống nhau ở cả hai bản.

**Hệ quả cho bộ dữ liệu tháng 11/2026:** dữ liệu nằm **sau** ngày hiệu lực
03/9/2026, nên áp dụng **PB 07** — dùng tên `BISAX`/`SUBUP`. Hai tên cũ giữ lại
trong JSON ở mục `doi_ten_diem_giua_hai_phien_ban` để truy vết, không dùng để
tính.

---

## 3. Khác biệt cốt lõi giữa hai cơ sở

Ba khác biệt dưới đây **thay đổi cách tính ATWI**, không chỉ là chi tiết mô tả.

**3.1 — Biên chế hiệp đồng.** VVTS: mỗi phân khu **01 EC + 01 PLC** (4 KSVKL).
VVNB: **01 EC cho TMC, 01 EC cho ARR, và 01 KSVKL hiệp đồng DÙNG CHUNG** cho cả
hai phân khu. Nghĩa là mẫu số của VVNB-TMC và VVNB-ARR **không chia đều được** —
tải hiệp đồng thuộc về một người phục vụ cả hai.

**3.2 — Điều kiện nhập phân khu.** VVNB nhập theo **khung giờ cố định
17:00–22:00 UTC** hằng ngày → tái lập được từ vệt bay mà không cần giả thiết.
VVTS nhập theo **trạng thái tức thời** (≤ 8 tàu bay, không chuyên cơ, thời tiết
tốt, không bay quân sự) → ba trong bốn điều kiện **không có trong vệt bay**.

**3.3 — Định mức năng lực.** VVTS có số phê duyệt (ARR 20, TMC 32 tàu bay/giờ,
CV 1140/CHK-QLHĐB). VVNB **không có** số riêng cho TMC/ARR trong PB 07.

---

## 4. Danh mục `can_xac_nhan` — 11 mục cần người dùng chốt

| # | Hạng mục | Vì sao chặn |
|---|---|---|
| 1–6 | `A1` … `A6` (VVNB) | Đỉnh đa giác ARR Nội Bài cả hai hướng CHC. **Thiếu là không dựng được hình.** |
| 7 | `NOB` toạ độ | Tâm vòng tròn 75 km của TMC Nội Bài. Thiếu thì không dựng được TMC, và không giải được hai đỉnh `D25/R287`, `D16/R287`. |
| 8 | Khu dẫn dắt giám sát VVNB | Hai đỉnh dạng cự ly/phương vị, phụ thuộc mục 7. |
| 9 | Năng lực tàu bay/giờ VVNB | PB 07 không ghi riêng cho TMC/ARR. |
| 10 | `TSH` toạ độ | Đặc tả có cho; repo không có. Dùng số của đặc tả — cần xác nhận khớp AIP. |
| 11 | Cách đếm "≤ 8 tàu bay" của VVTS | Đếm trong toàn khu vực APP hay trong từng phân khu? Đặc tả không nói rõ. |

---

## 5. Ba quyết định của người dùng (28/12/2026) — chốt để triển khai

### 5.1 Phân bổ tải PLC dùng chung tại Nội Bài

**Không** chia đều 50/50, **không** cộng gộp vào mẫu số chung với EC — mỗi vị trí
trực là **01 con người độc lập** với ngưỡng tải 70 %/100 % riêng. Tách đúng **03
vị trí thực tế**:

| Vị trí | Mẫu số | Tải |
|---|---|---|
| `VVNB_TMC_EC` | 1 người | 100 % tác vụ điều hành của TMC |
| `VVNB_ARR_EC` | 1 người | 100 % tác vụ điều hành của ARR |
| `VVNB_APP_PLC` | 1 người | 100 % hiệp đồng + BPD + AMAN/DMAN của **cả hai** phân khu |

Trong khung **17:00–22:00 UTC**: gộp `VVNB_TMC_EC + VVNB_ARR_EC` →
`VVNB_APP_COMBINED_EC` (01 EC, tần số 125.1 MHz). `VVNB_APP_PLC` **giữ nguyên**.

#### Đo thực tế tỷ lệ qua `BISAX`/`SUBUP`

886 chuyến đến Nội Bài, 3 ngày (01–03/11/2026), xét khoảng cách gần nhất tới
`BISAX` hoặc `SUBUP` khi tàu bay còn ≥ 5.500 ft:

| Bán kính | Qua điểm | Dùng quy tắc dự phòng |
|---|---|---|
| 2,0 NM | 90,0 % | 10,0 % |
| **3,0 NM** | **91,6 %** | **8,4 %** |
| 5,0 NM | 91,6 % | 8,4 % |
| 8,0 NM | 91,6 % | 8,4 % |

**Chốt 3,0 NM.** Từ 3 NM trở đi con số **đứng yên** — nới bán kính không thêm
được chuyến nào, nên 8,4 % còn lại thật sự không bay gần hai điểm đó chứ không
phải do bán kính hẹp.

**Quy tắc dự phòng** cho 8,4 % đó (bay tắt, vectoring, đến từ hướng khác): cắt
tại thời điểm tàu bay **giảm qua 6.000 ft**, hoặc vào cự ly tương đương điểm bàn
giao. Tỷ lệ áp dụng dự phòng **phải ghi trong ghi chú báo cáo**.

### 5.2 Suy hướng đường CHC Tân Sơn Nhất

Suy theo **cửa sổ thời gian trượt 15–30 phút**, không suy rời rạc từng chuyến.
Căn cứ: hướng bay trên đoạn tiếp cận chót (< 10 NM tới ngưỡng) và hướng rời đất
sau cất cánh.

- `~249° ± 25°` → kích hoạt đa giác **`25L/R`**
- `~069° ± 25°` → kích hoạt đa giác **`07L/R`**

**Chống nhấp nháy:** chỉ chuyển cấu hình khi có **03 chuyến liên tiếp** theo
hướng mới. Bảng mốc thời gian đổi hướng suy luận được **phải đưa vào phụ lục
kiểm chứng**.

**Khi chạy từ FPL thuần** (không có vệt bay thực): mặc định **`25L/R`** (~75 %
thời gian khai thác thực tế), và **ghi rõ đây là giả định**, không phải đo được.

### 5.3 Chế độ gộp phân khu Tân Sơn Nhất — và một đính chính

> **ĐÍNH CHÍNH.** Bản trước của tài liệu này viết **ngược chiều sai số**. Người
> dùng sửa 28/12/2026.
>
> **Đúng:** nếu coi 2 phân khu **luôn tách rời** trong giờ thấp tải thì tải được
> chia cho 2 người, nên ATWI từng phân khu ở các giờ đó **THẤP HƠN** tải thực tế
> của 1 người khi gộp.
>
> **Sai (đã bỏ):** "cao hơn thực tế".
>
> **Hệ quả:** `ATWI_max` và `ATWI_p95` rơi vào khung giờ cao điểm (số tàu bay
> đồng thời **≫ 8**, 100 % phải tách phân khu) nên **giá trị đỉnh không bị ảnh
> hưởng**. Chỉ phần trung bình của giờ thấp tải bị ước thấp.

**Cách xuất kết quả — minh bạch 2 lớp:**

1. **Bảng chính** (dùng đánh giá năng lực & đỉnh tải): `VVTS_TMC` và `VVTS_ARR`
   tính tách riêng **xuyên suốt 24 h**, mỗi phân khu có EC và PLC riêng theo
   MANOPS PB 04/2025.
2. **Dòng tham chiếu** `VVTS_APP_MERGED_LOW`: ở các cửa sổ có tổng số tàu bay
   đồng thời **≤ 8**, tính thêm chỉ số gộp (TMC + ARR về 1 EC + 1 PLC), kèm chú
   thích bắt buộc: *"Ước lượng chế độ gộp theo ngưỡng lưu lượng ≤ 8 chiếc với
   giả định không có chuyên cơ, thời tiết VMC và không có huấn luyện quân sự —
   3 điều kiện này không có trong dữ liệu quỹ đạo."*

---

## 6. Năm đơn vị báo cáo sau khi triển khai

| Đơn vị | Mẫu số | Ghi chú |
|---|---|---|
| `VVNB_TMC_EC` | 1 | gộp vào `VVNB_APP_COMBINED_EC` trong 17:00–22:00 UTC |
| `VVNB_ARR_EC` | 1 | như trên |
| `VVNB_APP_PLC` | 1 | không gộp, luôn độc lập |
| `VVTS_TMC` | EC + PLC | 24 h |
| `VVTS_ARR` | EC + PLC | 24 h |
| `VVTS_APP_MERGED_LOW` | EC + PLC | chỉ ở cửa sổ ≤ 8 tàu bay, là **dòng tham chiếu** |

---

## 7. Trạng thái

Đặc tả và ba quyết định đã chốt. Mười mục còn mang `can_xac_nhan` (§4) **không
chặn** phần Nội Bài — phần đó chỉ cần `BISAX`/`SUBUP`, đều đã có toạ độ thật.
Chúng chặn phần dựng **đa giác** Nội Bài (`A1`–`A6`, `NOB`), vốn không cần cho
cách cắt theo điểm bàn giao.
