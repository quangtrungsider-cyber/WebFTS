# Đánh giá KPI Nhóm A — ba phương án phân tầng Phân khu 2, ACC Hà Nội

**Nguồn đề xuất:** Đề cương *Tổ chức lại vùng trời ACC Hà Nội* (2026.11.22), ba bản vẽ
*SECTORIZATION ACC HANOI – PA1/PA2/PA3.pdf*, và `KPI_ACC_HAN.md` (bộ KPI theo ERNIP Part 1
ed. 3.3, Nhóm A).

**Dữ liệu dùng để mô phỏng:** quỹ đạo ADS-B thật ngày **05/06/2026** (`r72_tracks_20260605.csv`,
toàn bộ Việt Nam, 710 MB), lọc theo polygon 4 phân khu hiện trạng ACC Hà Nội (nguồn KMZ VATM
2026-04-20, đã đối chiếu khớp 100% — sai lệch 0,00 km — với 4 điểm tọa độ ranh giới PK1/PK2 nêu
trong đề cương).

> **Giới hạn quan trọng:** đây là dữ liệu **một ngày**, không phải khung 15/4–15/5/2026 mà
> `KPI_ACC_HAN.md` dẫn chiếu làm mốc chính thức để trình Cục HKVN. Kết quả dưới đây là **so sánh
> minh họa giữa ba phương án trên cùng một nguồn dữ liệu thật**, dùng để thấy xu hướng và mức độ
> chênh lệch — không thay thế cho việc chạy lại trên khung dữ liệu chính thức trước khi phê duyệt.

---

## 1. Ba phương án đang so sánh

Theo đề cương mục 4.2, cả ba phương án **giữ nguyên ranh giới ngang** của 4 phân khu hiện trạng và
**giữ nguyên mức phân tầng FL285** cho Phân khu 1, 3, 4. Khác biệt duy nhất là mức phân tầng của
**Phân khu 2**, được xác nhận trực tiếp từ ba bản vẽ PDF:

| Phương án | Mức phân tầng PK2 (2L / 2U) |
|---|---|
| PA1 | FL285 |
| PA2 | FL245 |
| PA3 | FL265 |

(FL305 — kịch bản thứ tư đề cương có nhắc tới — không có bản vẽ tương ứng nên không đưa vào
so sánh này.)

## 2. Hai lỗi dữ liệu đã sửa trước khi tính KPI

1. **Cột `fir_id` sai gần như toàn bộ** (đã phát hiện khi làm KPI PK1/PK5 ACC HCM trước đó):
   trong 4.134.175 dòng đọc được, 4.131.858 dòng mang `fir_id=VVHN` bất kể vị trí thật. Phân khu
   được xác định lại bằng polygon + độ cao thật, không dùng cột này.
2. **Cột `ground_speed_kt` thực chất là m/s**: đối chiếu tốc độ đo từ hai tọa độ liên tiếp cho
   tỷ lệ 1,94 ≈ 1,9438 kt/(m/s). Đã quy đổi đúng sang knot trước khi dùng.
3. **Phát hiện mới ở dữ liệu này**: một số cặp bản tin có dấu thời gian gần như trùng nhau (chênh
   lệch cỡ mili-giây, cùng một tàu bay, độ cao lệch nhau vài chục ft) — đặc trưng của ADS-B nhiều
   trạm thu nhận cùng một bản tin. Nếu không lọc, tốc độ đổi độ cao tính ra `(Δalt)/(Δt)` sẽ nổ lên
   hàng tỷ ft/phút. Đã chặn bằng ngưỡng Δt ≥ 1,0 giây.
4. Một số ít bản tin có `ground_speed` phi lý (ví dụ 1263,5 kt tại FL279) — lỗi giải mã vận tốc của
   nguồn ADS-B — đã lọc bỏ khi dựng kịch bản mô phỏng (ngưỡng > 600 kt).
5. **Nhiễu định vị giữa hai mẫu liên tiếp**: kiểm tra tốc độ suy ra từ khoảng cách hai tọa độ liên
   tiếp (thay vì dùng cột tốc độ) cho thấy một số cặp mẫu cách nhau ~4 giây ngụ ý tốc độ tức thời
   700–2000+ kt dù độ cao và tốc độ ghi nhận ổn định (ví dụ UAL821 ở FL370 ổn định nhưng tọa độ dịch
   2,4 NM trong 4 giây). Đây là đặc trưng nhiễu định vị kiểu multilateration/đa trạm thu (không phải
   lỗi của pipeline xử lý) — ảnh hưởng tới **tính chân thực tốc độ tức thời khi replay trực quan qua
   BlueSky**, không ảnh hưởng tới KPI A1–A4 (xem giải thích dưới).

Không có lỗi nào trong năm lỗi trên ảnh hưởng tới các chỉ số A1 (đỉnh đồng thời) và A3 (chuyển
giao) — hai chỉ số này chỉ dùng thời điểm vào/ra phân khu, không dùng Δt hay tốc độ. Đã kiểm chứng
**độc lập** (thuật toán lưới thời gian + máy trạng thái, khác hoàn toàn sweep-line) và khớp tuyệt
đối. A4 (bay bằng tạm) có phụ thuộc Δt nên đã tính lại sau khi sửa lỗi 3; chênh lệch trước/sau sửa
chỉ 80→71 đoạn ở PA1, không đổi kết luận. Lỗi 5 (nhiễu định vị) chỉ xuất hiện trong kết quả headless
replay (xem mục 7) — các chỉ số KPI Nhóm A đều tính trực tiếp từ bộ ba (vị trí, độ cao, thời gian)
của CSV gốc, không đi qua bước mô phỏng động lực học nên không bị ảnh hưởng.

## 3. Bối cảnh: Phân khu 1, 3, 4 (FL285 cố định, giống nhau ở cả ba phương án)

Không phải mục tiêu quyết định (mức phân tầng của ba phân khu này không thay đổi giữa PA1/2/3),
nhưng cho thấy quy mô điển hình của một cặp tầng **chuyên môn hóa chức năng** (khác bản chất với
PK2 — tách để *cân bằng tải*, không phải để *chuyên môn hóa*):

| Phân khu | Tầng dưới: đỉnh đồng thời | Tầng trên: đỉnh đồng thời | Tỷ lệ max/min |
|---|---|---|---|
| PK1 | 1L: 17 | 1U: 9 | 1,89 |
| PK3 | 3L: 7 | 3U: 20 | 2,86 |
| PK4 | 4L: 13 | 4U: 16 | 1,23 |

PK3 lệch rất mạnh (2,86 lần) — **đúng như thiết kế**: phần lớn lưu lượng PK3 là quá cảnh tầng cao
(3U), còn 3L chỉ phục vụ số ít chuyến về Vinh/Đồng Hới/Phú Bài/Đà Nẵng. Đây là ví dụ cho thấy
ngưỡng cân bằng 1,25 (dùng cho PK2) **không áp dụng** cho các phân khu chuyên môn hóa.

## 4. Kết quả Nhóm A cho Phân khu 2 — PA1 vs PA2 vs PA3

### A1 — Cân bằng khối lượng công việc 2L/2U (ngưỡng tỷ lệ max/min ≤ 1,25)

| | PA1 (FL285) | PA2 (FL245) | PA3 (FL265) |
|---|---|---|---|
| Đỉnh đồng thời 2L | 11 | 8 | 9 |
| Đỉnh đồng thời 2U | 8 | 11 | 10 |
| **Tỷ lệ max/min** | **1,38** | **1,38** | **1,11** |
| Đỉnh lượt vào/giờ 2L | 33 | 34 | 34 |
| Đỉnh lượt vào/giờ 2U | 29 | 37 | 34 |
| Tỷ lệ max/min (lượt vào) | 1,14 | 1,09 | 1,00 |
| **Đạt ngưỡng A1?** | ❌ Không | ❌ Không | ✅ **Đạt** |

**PA3 là phương án duy nhất đạt ngưỡng cân bằng 1,25.** PA1 và PA2 lệch cùng mức độ (1,38) nhưng
**ngược hướng nhau**: PA1 đẩy tải sang 2L (tầng dưới), PA2 đẩy tải sang 2U (tầng trên) — đúng quy
luật đề cương đã nêu ở mục 4.2.5 ("mức phân tầng càng cao thì khối lượng công việc càng dịch từ 2U
sang 2L").

### A2 — Thời gian trong mỗi tầng (ngưỡng: TB ≥ 5 phút; tỷ lệ < 3 phút ≤ 10%)

| | PA1 | PA2 | PA3 |
|---|---|---|---|
| TB thời gian 2L (phút) | 10,9 | 8,0 | 9,2 |
| TB thời gian 2U (phút) | 7,9 | 9,8 | 8,8 |
| Tỷ lệ 2L < 3 phút | 0% | 0% | 0% |
| Tỷ lệ 2U < 3 phút | 0% | 10% | 10% |
| **Đạt ngưỡng A2?** | ✅ Đạt | ✅ Đạt | ✅ Đạt |

Cả ba phương án đều đạt A2 — chỉ tiêu này **không phân biệt được** giữa ba phương án trong dữ liệu
một ngày này.

### A3 — Số lần chuyển giao thêm 2L↔2U (so với hiện trạng = 0, vì PK2 hiện là một phân khu)

| | PA1 | PA2 | PA3 |
|---|---|---|---|
| Số lần chuyển giao/ngày | 356 | 411 | 407 |

Dao động trong khoảng hẹp (356–411), không phân biệt rõ ba phương án. Đây là mức tăng tuyệt đối
(không phải tỷ lệ phần trăm) nên không so sánh trực tiếp được với ngưỡng "+20%" của B10 trong
`KPI_ACC_HAN.md` — đúng như mục 6.1 của tài liệu đó đã cảnh báo, chỉ tiêu "+20%" cần đổi đơn vị đo
(chuyển giao có trọng số) trước khi dùng được cho loại so sánh này.

### A4 — Bay bằng tạm quanh mực phân tầng (chỉ tiêu CCO/CDO, không tăng so với hiện trạng, chọn nhỏ nhất)

| | PA1 (FL285) | PA2 (FL245) | PA3 (FL265) |
|---|---|---|---|
| Số đoạn bay bằng tạm (≥60s, ±1000ft quanh mực phân tầng) | 71 | 3 | 14 |
| Trên 100 chuyến qua PK2 | **13,0** | **0,5** | **2,6** |

**PA2 vượt trội ở chỉ tiêu này** — ít hơn PA3 khoảng 5 lần, ít hơn PA1 khoảng 26 lần. Khớp với
nhận định của `KPI_ACC_HAN.md` mục A4: đây là "KPI phân biệt rõ nhất" trong nhóm A, và FL285 (mức
cao nhất trong ba mức) tạo ra nhiều bay bằng tạm nhất vì phần lớn tàu bay đi/đến Nội Bài đang trong
quá trình đổi độ cao đúng ngay quanh FL285.

### A5 — Kiểm chứng thực nghiệm: các mực phân tầng có phải mực bay bằng hay không

Đếm số đoạn bay bằng liên tục ≥ 5 phút tại đúng FL245/265/285/305 trong dữ liệu thật của PK2:

| FL245 | FL265 | FL285 | FL305 |
|---|---|---|---|
| 0 | 0 | 0 | 0 |

**Không tàu bay nào** thực sự dùng bốn mực này làm mực bay bằng dài hạn trong ngày dữ liệu —
**xác nhận bằng thực nghiệm** khẳng định của đề cương rằng cả bốn mực đều nằm giữa hai mực bay
bằng RVSM, không trùng mực khai thác thực tế.

## 5. Mâu thuẫn A1 ↔ A4 — đúng như `KPI_ACC_HAN.md` mục 6.3 đã cảnh báo trước

`KPI_ACC_HAN.md` viết: *"A1 (cân bằng) và A2 (thời gian trong tầng) đối nghịch nhau... khi hai tiêu
chí chính kéo ngược chiều, rất dễ rơi vào tình huống không kịch bản nào thắng rõ."* Trong dữ liệu
thật, sự đối nghịch rõ nhất hóa ra không phải giữa A1 và A2 (cả ba phương án đều đạt A2), mà giữa
**A1 và A4**:

* **PA3** là phương án duy nhất đạt ngưỡng cân bằng tải A1 (1,11 ≤ 1,25).
* **PA2** vượt trội tuyệt đối ở A4 (0,5 so với 2,6 và 13,0 đoạn bay bằng tạm/100 chuyến) nhưng lại
  **không đạt** A1 (1,38, tải dồn sang 2U).
* **PA1** là phương án duy nhất **thua trên cả hai chỉ tiêu quyết định** (không đạt A1, tệ nhất A4)
  — có thể loại trừ với dữ liệu hiện có.

Giữa PA2 và PA3 là một đánh đổi thật: PA3 cân bằng tải tốt hơn nhưng chấp nhận nhiều bay bằng tạm
hơn 5 lần so với PA2; PA2 gần như loại bỏ hoàn toàn bay bằng tạm (tốt cho CCO/CDO) nhưng lệch tải
11% ngoài ngưỡng 25% (vẫn là mức lệch khiêm tốn, không phải lệch nghiêm trọng).

## 6. Khuyến nghị (dựa trên dữ liệu một ngày — cần xác nhận lại trên khung chính thức)

1. **Loại PA1 (FL285 cho PK2)**: là phương án duy nhất không đạt A1 *và* tệ nhất ở A4. Dù FL285
   thống nhất về hình thức với PK1/3/4 (tiêu chí A6), cả hai chỉ tiêu định lượng chính đều không ủng
   hộ.
2. **PA3 (FL265) đáp ứng đầy đủ ngưỡng định lượng đã đặt ra** (A1 đạt, A2 đạt, A4 ở mức trung bình
   thấp 2,6/100 chuyến) — là lựa chọn an toàn nếu ưu tiên đúng ngưỡng cân bằng tải đã công bố.
3. **PA2 (FL245) đáng cân nhắc nếu Tổng công ty coi hiệu quả bay theo chiều đứng (CCO/CDO) là ưu
   tiên cao hơn cân bằng tải tuyệt đối** — mức lệch tải 1,38 so với ngưỡng 1,25 là vượt khiêm tốn
   (phần "thừa" tải rơi vào 2U, tầng ít phức tạp hơn do không có hoạt động cất/hạ cánh cục bộ), trong
   khi lợi ích giảm bay bằng tạm là rất lớn (gấp ~5 lần PA3).
4. Quyết định cuối giữa PA2 và PA3 **cần dữ liệu khung 15/4–15/5/2026 chính thức** (không chỉ một
   ngày) và nên tham khảo thêm Critical Review với kiểm soát viên đang trực (B22 của
   `KPI_ACC_HAN.md`) — đây là loại đánh đổi định tính mà ERNIP (tr.140) lưu ý mô hình định lượng có
   thể bỏ sót.

## 7. Kiểm chứng và tệp đính kèm

* `_01_extract_tracks.py` — trích 823.255 điểm ACC Hà Nội từ 4.134.175 dòng gốc (toàn Việt Nam).
* `_02_kpi_group_a.py` — tính KPI Nhóm A, kết quả: `kpi_group_a_result.json`.
* `_05_verify_independent.py` — kiểm chứng độc lập (thuật toán lưới thời gian 10s + máy trạng thái,
  không dùng lại bất kỳ hàm nào của `_02`): **khớp tuyệt đối** cho A1 và A3 ở cả ba phương án.
* `_03_gen_peak_scn.py` / `HAN_PK2_PEAK_20260605_0950-1110.scn` — kịch bản BlueSky giờ cao điểm PK2
  thật (09:50–11:10 UTC, 166 tàu bay) để chạy headless xác minh tốc độ/quỹ đạo hợp lý.
* `_04_run_headless.py` — chạy kịch bản trên qua BlueSky. Sau khi sửa lỗi 3 và 4 ở mục 2, CAS lệnh
  ghi trong kịch bản (`.scn`) đã sạch (tối đa 407,8 kt, không còn giá trị phi lý hàng tỷ). Kết quả
  headless vẫn ghi nhận 128/112.480 mẫu GS > 700 kt (0,11%) — đã truy ra nguyên nhân là lỗi 5 (nhiễu
  định vị giữa hai mẫu liên tiếp trong dữ liệu gốc, xác minh bằng cách tính tốc độ suy ra từ khoảng
  cách tọa độ độc lập với cột tốc độ), **không phải** do CAS/VSPD ghi sai trong kịch bản. Chỉ ảnh
  hưởng tới độ chân thực tức thời khi xem lại trực quan, không ảnh hưởng tới kết quả KPI Nhóm A ở
  mục 4 (tính thẳng từ CSV gốc, không qua mô phỏng động lực học).
  Xem `HAN_PK2_PEAK_20260605_0950-1110.headless_check.json`.
