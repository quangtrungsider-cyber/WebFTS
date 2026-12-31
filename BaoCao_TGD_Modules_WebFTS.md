# BÁO CÁO TỔNG GIÁM ĐỐC
## Các module đã bổ sung cho Hệ thống Mô phỏng Thời gian nhanh (WebFTS)

**Ngày báo cáo:** 30/12/2026
**Kỳ báo cáo:** cập nhật kỳ 15/10/2026 → 30/12/2026
**Đơn vị thực hiện:** Trung tâm/Tổ phát triển WebFTS

---

## I. TÓM TẮT

Từ kỳ báo cáo trước (15/10/2026) đến nay, WebFTS được bổ sung **300 lượt cập nhật mã nguồn**, hình thành **5 nhóm năng lực hoàn toàn mới** và mở rộng đáng kể các nhóm đã có. Hệ thống chuyển từ nền tảng phân tích năng lực sang nền tảng **phân tích năng lực kết hợp điều hành mô phỏng và huấn luyện**.

### Năng lực mới trong kỳ

| Nhóm năng lực mới | Quy mô | Giá trị chính |
|---|---|---|
| **Kiểm soát viên không lưu ảo (KSVKL ảo)** | 33 mô-đun, 10.195 dòng | Hệ thống tự điều hành tàu bay trong mô phỏng: sắp xếp thứ tự đến, phân cách, tránh vùng cấm và ổ mây |
| **Nhận dạng huấn lệnh bằng giọng nói** | 19 mô-đun, 5.044 dòng | Đọc huấn lệnh bằng lời, hệ thống tự hiểu và đọc lại để xác nhận trước khi thực hiện |
| **Buồng huấn luyện KSVKL** | 10 mô-đun, 2.541 dòng | Chạy bài huấn luyện trên máy chủ riêng, độc lập với nền tảng phân tích |
| **Vùng trời quân sự và ổ mây đối lưu** | tích hợp trong KSVKL ảo | 74 vùng P/R/D thật; ổ mây vẽ được trên bản đồ, trôi theo gió |
| **Chỉ số KPI quỹ đạo** | 5 mô-đun | Hiệu quả đường bay, xung đột, chiếm dụng phân khu, khoảng cách biên giới |

### Số liệu then chốt

| Chỉ tiêu | 15/10/2026 | 30/12/2026 |
|---|---|---|
| Mô-đun nghiệp vụ backend | 38 | **77** |
| Màn hình chức năng | 22 | **23 trang chính + 12 thành phần trang con** |
| Phép kiểm thử tự động | — | **1.354** (chạy ngày 30/12: **1.350 đạt / 4 bỏ qua / 0 trượt**) |
| Sân bay có dữ liệu phương thức bay | 24 | **24** |
| Phương thức bay đã số hóa | — | **903 phương thức công bố** (xem ghi chú II.1) |
| Sân bay sinh kịch bản tự động | 7 | **8** (bổ sung VVBM Bình Minh) |
| Vị trí trực được mô hình hóa (ATWI) | — | **88 vị trí / 25 cơ sở** |
| Vùng trời quân sự P/R/D | — | **74 vùng** |
| Tổng quy mô mã nguồn | — | **~169.000 dòng** |

---

## II. CẬP NHẬT CÁC MODULE ĐÃ BÁO CÁO KỲ TRƯỚC

### 1. Cơ sở dữ liệu phương thức bay — ghi chú về cách đếm

Hiện có **hai bộ dữ liệu phương thức bay song song**, phục vụ hai mục đích khác nhau:

| Bộ dữ liệu | Nguồn | Sân bay | Nội dung |
|---|---|---|---|
| Bộ AIXM (28/05/2026) | AIXM 5.1 của Cục HKVN | 24 | **903 phương thức công bố**: 251 SID, 342 STAR, 197 IAP, 113 Holding |
| Bộ PTB (AIRAC 29/10/2026) | Tài liệu phương thức bay | 22 | **882 bản ghi**: 607 phương thức, 275 vòng chờ |

**Ghi chú minh bạch về số liệu:** con số *"1.470 phương thức"* trong báo cáo kỳ 15/10 **không tái lập được** từ dữ liệu hiện tại theo bất kỳ cách đếm nào. Kỳ này chúng tôi công bố cách đếm rõ ràng để các kỳ sau đối chiếu được:

- **903** = số phương thức công bố, đếm theo **tên phương thức** (ví dụ "LATOM 2K" tính là 1)
- **17.049** = số bản ghi đoạn phương thức, đếm theo **từng đoạn/điểm** của phương thức

Hai cách đếm chênh nhau gần 19 lần, nên mọi báo cáo về sau đều phải ghi rõ đang đếm theo cách nào.

**Phân bố theo sân bay (bộ AIXM, đếm theo tên phương thức):**

| Sân bay | SID | STAR | IAP | Holding | Tổng |
|---|---|---|---|---|---|
| Nội Bài (VVNB) | 34 | 82 | 28 | 15 | **159** |
| Tân Sơn Nhất (VVTS) | 84 | 53 | 14 | 0 | **151** |
| Đà Nẵng (VVDN) | 26 | 41 | 28 | 36 | **131** |
| Bình Minh (VVBM) | 2 | 26 | 25 | 4 | **57** |
| Cát Bi (VVCI) | 21 | 19 | 12 | 3 | **55** |
| Vinh (VVVH) | 15 | 18 | 9 | 3 | **45** |
| Long Thành (VVLT) | 11 | 6 | 8 | 7 | **32** |
| Vân Đồn (VVVD) | 9 | 7 | 13 | 2 | **31** |
| Cần Thơ (VVCT) | 2 | 14 | 7 | 5 | **28** |
| Cam Ranh (VVCR) | 11 | 11 | 2 | 2 | **26** |
| Pleiku (VVPK) | 2 | 17 | 3 | 4 | **26** |
| Cà Mau (VVCA) | 2 | 3 | 11 | 7 | **23** |
| Phú Quốc (VVPQ) | 9 | 8 | 4 | 0 | **21** |
| Rạch Giá (VVRG) | 6 | 5 | 7 | 1 | **19** |
| Liên Khương (VVDL) | 2 | 2 | 8 | 4 | **16** |
| 9 sân bay còn lại | 15 | 30 | 18 | 20 | **83** |
| **TỔNG 24 sân bay** | **251** | **342** | **197** | **113** | **903** |

### 2. Module sinh kịch bản mô phỏng tự động — mở rộng lên 8 sân bay

Bổ sung **Bình Minh (VVBM)**, nâng tổng lên 8 sân bay: VVBM, VVCM, VVDL, VVDN, VVGB, VVLT, VVNB, VVPQ. Mỗi sân bay có một mô-đun phương thức riêng với tọa độ điểm đường bay thật.

Kho kịch bản hiện có **410 kịch bản chuẩn** được quản lý phiên bản trong kho mã nguồn (ngoài ra còn khoảng 2.250 tệp kịch bản sinh ra trong quá trình thử nghiệm, không quản lý phiên bản).

### 3. Module Monte Carlo — giữ nguyên phạm vi, bổ sung chú thích dữ liệu

Hai nghiên cứu xác suất đang vận hành, chạy trên **11.752 bản tin khí tượng METAR thực tế** của Đà Nẵng:

| Nghiên cứu | Nội dung | Kết quả |
|---|---|---|
| Điểm kích hoạt phân cách nhiễu động xoáy | B777 cất cánh từ ngưỡng CHC 35R thật, đo thời gian và độ cao khi đạt 6,065 NM | Phân vị P50/P95/P99 |
| Phân cách tối thiểu 3 NM cất cánh liên tiếp | 1.000 lần chạy, gió lấy mẫu lặp từ METAR + độ trễ huấn lệnh | Phân vị P50/P95 |

**Ghi chú về phạm vi dữ liệu:** bộ METAR trải từ 01/01/2026 đến 03/09/2026, **chưa bao gồm tháng 10–12 là cao điểm gió mùa Đông Bắc**. Hạn chế này đã được ghi nhận ngay trong tệp dữ liệu để bổ sung.

### 4–7. Các module khác

Module đánh giá tuân thủ, KPI/ATWI, quản lý dữ liệu hàng không và ghi–phát lại mô phỏng tiếp tục vận hành. Phần mở rộng của ATWI trình bày tại mục III.4.

---

## III. NĂM NHÓM NĂNG LỰC MỚI TRONG KỲ

### 1. Kiểm soát viên không lưu ảo (KSVKL ảo)

**Quy mô:** 33 mô-đun, 10.195 dòng, 13 bộ kiểm thử riêng.

Đây là năng lực lớn nhất bổ sung trong kỳ. Hệ thống **tự điều hành tàu bay trong mô phỏng** theo logic nghiệp vụ của kiểm soát viên, thay vì chỉ cho tàu bay bay theo kế hoạch định sẵn. Cấu trúc 5 tầng quyết định:

| Tầng | Chức năng | Nội dung nghiệp vụ |
|---|---|---|
| **M1** | Phân tầng tại điểm vào | Khi nhiều tàu bay cùng vào một điểm, tự phân tầng cách nhau 1.000 ft; giữ tầng cho tới khi đạt 5 NM ngang hoặc 2.000 ft đứng |
| **M2–M3** | Sắp xếp thứ tự đến (AMAN) | Tính giờ đến dự kiến, sắp thứ tự hạ cánh, bảo đảm giãn cách 4 NM; đóng băng thứ tự tại 20 NM |
| **M4** | Giám sát giai đoạn cuối | Phát lệnh bay lại khi phân cách xuống dưới ngưỡng và tốc độ đã về tối thiểu |
| **M5** | Lưới an toàn chiến thuật | Bốn lớp can thiệp theo cự ly: cảnh báo 8 NM → nới giãn cách 5 NM → điều chỉnh tốc độ/độ cao/hướng tại 3,5 NM → ghi nhận mất phân cách dưới 3 NM |
| **M4-RR** | Vòng tránh vùng nguy hiểm | Hai tầng: đổi phương thức theo tên, và tính đường vòng hình học; **kiểm cả hai chặng của đường vòng đều phải thông mọi vùng** |

**Cổng kiểm soát huấn lệnh** — mọi huấn lệnh đều phải qua 4 rào trước khi phát, bảo đảm hệ thống không "nói liên tục" như máy:

1. **Thời gian chờ** 12 giây (5 giây với trường hợp khẩn)
2. **Ngưỡng thay đổi tối thiểu**: 5 kt tốc độ / 5° hướng / 400 ft độ cao — không phát lại cùng một giá trị
3. **Làm tròn theo chuẩn phát thoại**: tốc độ làm tròn 10 kt
4. **Luật an toàn TC-20**: hướng bay phải giữ tàu bay đúng phía so với tim đường bay

**Chế độ chạy bóng (SHADOW):** hệ thống tính toán và ghi nhận "lẽ ra sẽ phát lệnh gì" nhưng không can thiệp vào mô phỏng — phục vụ thẩm định logic trước khi cho phép điều hành thật.

**Giá trị:** cho phép mô phỏng vùng trời có **hành vi điều hành thực tế**, là điều kiện để đánh giá năng lực phân khu và tải công việc kiểm soát viên một cách có cơ sở.

### 2. Nhận dạng huấn lệnh bằng giọng nói

**Quy mô:** 19 mô-đun (14 xử lý ngôn ngữ + 5 nhận dạng tiếng nói), 5.044 dòng, 22 lượt cập nhật trong kỳ.

Người dùng **đọc huấn lệnh bằng lời**, hệ thống nhận dạng, hiểu nội dung và **đọc lại để xác nhận** trước khi thực hiện — mô phỏng đúng quy trình đọc lại huấn lệnh trong khai thác thực tế.

**Bốn lớp xử lý:**

| Lớp | Chức năng |
|---|---|
| 1. Nhận dạng theo mẫu | **18 mẫu câu** chuẩn ICAO, độ tin cậy tuyệt đối. Nhận: 6 lệnh đường dài (hướng, độ cao, tốc độ, bay thẳng, tốc độ lên xuống, chuyển tần số) và 12 lệnh mặt đất (cất cánh, hủy cất cánh, hạ cánh, bay lại, vào đường CHC, lăn ngược, băng qua CHC, thoát ly, chờ trước CHC, lăn, nổ máy, tiếp tục tiếp cận) |
| 2. Mô hình ngôn ngữ | Chỉ xử lý câu mà lớp 1 không khớp; độ tin cậy đặt ở mức 0,7 để báo rõ "đây là phán đoán" và **luôn phải xác nhận** |
| 3. Kiểm tra mâu thuẫn | Bắt lệnh thiếu tham số, lệnh trái nhau (vừa rẽ trái vừa bay thẳng), độ cao và tốc độ lên xuống không khớp |
| 4. Đọc lại | Sinh câu đọc lại theo Annex 10 (đọc từng chữ số: "heading two three four"), kèm cảnh báo tiếng Việt về hệ quả của lệnh |

**Bảo đảm an toàn:** nhận dạng tiếng nói chạy **cục bộ trên máy**, dữ liệu âm thanh không gửi ra ngoài. Huấn lệnh chỉ được thực hiện qua ba bước tách biệt: nhận dạng → đọc lại → người dùng xác nhận bằng mã có chữ ký. Danh sách lệnh cấm (xóa, đặt lại, di chuyển tàu bay) không bao giờ được nhận qua giọng nói.

**Giá trị:** giảm thời gian nhập liệu khi chạy kịch bản nhiều tàu bay; là nền tảng cho buồng huấn luyện.

### 3. Buồng huấn luyện kiểm soát viên

**Quy mô:** 10 mô-đun, 2.541 dòng.

Chạy bài huấn luyện trên **máy chủ mô phỏng riêng** (cổng độc lập), tách hoàn toàn khỏi nền tảng phân tích — nhờ vậy học viên thao tác không ảnh hưởng tới số liệu nghiên cứu đang chạy.

**Hai bài huấn luyện mẫu:**

| Bài | Sân bay | Nội dung |
|---|---|---|
| VVTS-DEN-SUBRY | Tân Sơn Nhất | 6 tàu bay đến hội tụ tại SUBRY và ANBOV; mục tiêu: xử lý vi phạm phân cách 500 ft tại ANBOV và sắp thứ tự luồng phía bắc |
| VVLT-DEN-DI-23R23L | Long Thành | Luồng đến và đi đồng thời trên cặp CHC 23R/23L |

Mỗi bài gồm 6–7 tàu bay với phương thức công bố, độ cao, tốc độ và lộ trình đầy đủ; 4 mục tiêu học tập; tiêu chuẩn phân cách áp dụng. **Toàn bộ tọa độ tra cứu từ cơ sở dữ liệu 97 điểm đường bay WGS-84, không ghi cứng trong tệp bài tập** — bảo đảm bài huấn luyện luôn khớp dữ liệu hàng không hiện hành.

Bài chạy theo thời gian thực (tỷ lệ 1:1) để học viên ra quyết định trong điều kiện sát thực tế.

**Giá trị:** tái sử dụng toàn bộ nền tảng mô phỏng và nhận dạng giọng nói cho công tác huấn luyện, không phải đầu tư hệ thống riêng.

### 4. Mở rộng chỉ số tải công việc KSVKL (ATWI)

**43 lượt cập nhật trong kỳ** — nhóm được đầu tư nhiều nhất.

| Nội dung mở rộng | Kết quả |
|---|---|
| Mô hình vị trí trực | **88 vị trí trực tại 25 cơ sở** (23 sân bay + ACC Hà Nội 8 vị trí + ACC Hồ Chí Minh 14 vị trí), định biên 88 kiểm soát viên |
| Tách phân khu tiếp cận | Tách riêng vị trí TMC và ARR — bản gộp trước đây che mất điểm nghẽn thật |
| Chạy cả tháng | Tính tải từng vị trí trực liên tục **30 ngày**, cho cả sân bay và ACC |
| Tính từ kế hoạch bay | Ước lượng tải từng vị trí **không cần chạy mô phỏng**, chỉ từ dữ liệu kế hoạch bay |
| Bổ sung nguồn cho 6 chỉ số | Sáu chỉ số trước đây mô phỏng không sinh ra được, nay lấy từ bản chép ghi âm thoại điều hành thực tế |
| Bộ biểu đồ phân tích | 6 thành phần: bản đồ nhiệt, xu hướng ngày, phân bố, bảng xếp hạng, so sánh 3 nhóm, bảng đánh giá |

**Nguyên tắc minh bạch được giữ nghiêm:** mức độ bối cảnh (thời tiết, hoạt động quân sự, suy giảm thiết bị) là **đánh giá chuyên gia thang 0–3, không suy diễn từ dữ liệu vết bay**; vị trí nào chưa có định mức thời gian thực tế thì **ghi rõ là cận dưới**, không ước lượng.

### 5. Vùng trời quân sự, ổ mây đối lưu và chỉ số KPI quỹ đạo

**Vùng trời quân sự (16 lượt cập nhật):**
- Nạp **74 vùng P/R/D thật** từ dữ liệu AIXM, phân loại theo ba hạng cấm/hạn chế/nguy hiểm dựa trên tiền tố mã vùng
- Quy đổi giới hạn cao từ dữ liệu thô (74/74 vùng có trường độ cao trống, phải tách từ chuỗi mô tả, phân biệt độ cao so mực nước biển và so mặt đất)
- Bảng điều khiển SUA/FUA trên giao diện: bật/tắt trạng thái hoạt động từng vùng
- Dựng thêm **10 vùng trời phân khu dự thảo** của ACC Hồ Chí Minh

**Ổ mây đối lưu (12 lượt cập nhật):**
- Vẽ ổ mây trực tiếp trên bản đồ bằng thao tác kéo–thả
- Ổ mây **trôi theo gió** theo công thức dạng đóng, bảo đảm giao diện và mô phỏng khớp tuyệt đối
- Bốn kịch bản ứng xử: đổi cửa vào, vòng chờ, vòng tránh, và **tự đổi đầu đường CHC khi mây chắn trục tiếp cận cuối**

**Chỉ số KPI quỹ đạo (5 mô-đun):**

| Chỉ số | Đơn vị | Nội dung |
|---|---|---|
| Hiệu quả đường bay ngang | % | (quãng đường bay thực / quãng đường vòng tròn lớn − 1) × 100 |
| Nhiên liệu tiêu thụ | kg/phút | Tra từ bảng hiệu năng BADA 3 theo loại tàu bay, mực bay và tỷ lệ lên/xuống |
| Xung đột | NM, ft, giây | Phát hiện khi đồng thời dưới 5 NM ngang và 1.000 ft đứng; phân loại cùng chiều/ngược chiều/cắt ngang |
| Chiếm dụng phân khu | lượt, phút | Số tàu bay đồng thời cao nhất, lượt vào/giờ, tổng phút–tàu bay, tỷ lệ lên/xuống |
| Khoảng cách biên giới | km | Khoảng cách gần nhất tới ranh giới FIR Lào/Campuchia; âm nếu đã vượt biên |

---

## IV. BẢO ĐẢM CHẤT LƯỢNG

| Hạng mục | Kết quả kiểm chứng ngày 30/12/2026 |
|---|---|
| Số phép kiểm tự động | **1.354** |
| Kết quả chạy toàn bộ | **1.350 đạt · 4 bỏ qua · 0 trượt** |
| Thời gian chạy | 12 phút 12 giây |
| Phạm vi | Vòng điều hành KSVKL ảo, vùng cấm, ổ mây, vòng chờ, đổi đầu CHC, nhận dạng huấn lệnh, buồng huấn luyện, ATWI 28 cơ sở, phân khu, tuân thủ phân cách |

**Nguyên tắc dữ liệu được giữ nghiêm trong toàn kỳ:** không suy đoán số liệu thiếu. Khi thiếu tọa độ, độ cao hoặc định mức, hệ thống **ghi nhận là thiếu và cảnh báo**, không điền giá trị ước lượng. Nhiều ghi chú trong mã nguồn nêu rõ hạn chế của từng nguồn dữ liệu để người dùng biết phạm vi tin cậy.

---

## V. TỒN TẠI VÀ ĐỀ XUẤT

### Tồn tại đã tự phát hiện

| Tồn tại | Mức độ | Hướng xử lý | Công sức |
|---|---|---|---|
| Ba màn hình ("Cổng trưởng thành", "Hồ sơ bằng chứng", "Danh sách mô phỏng") đang hiển thị số liệu mẫu thay vì dữ liệu hệ thống | Cao | Nối vào dữ liệu thật | 1–2 ngày |
| Bộ 1.354 phép kiểm chưa chạy tự động khi cập nhật mã, phải chạy tay | Trung bình | Bật bước kiểm tự động | 0,5 ngày |
| Huấn lệnh do hệ thống sinh chưa gắn nhãn "Mô phỏng – Không dùng cho khai thác" | Cao | Gắn nhãn toàn hệ thống | 1 ngày |
| Chỉ số ATWI xuất báo cáo chưa kèm khoảng tin cậy | Cao | Bổ sung khoảng tin cậy bằng lấy mẫu lặp | 2–3 ngày |
| Chưa đo sai số của mô phỏng so với dữ liệu ra-đa thực tế | Cao | Lập báo cáo sai số theo loại tàu bay và giai đoạn bay | 3–5 ngày |

### Đề xuất

1. **Cho phép ưu tiên xử lý năm tồn tại trên (7–12 ngày công) trước khi phát triển tính năng mới.** Các số liệu WebFTS đang xuất ra phục vụ công tác chuyên môn, nên việc xác lập độ tin cậy cần đi trước mở rộng chức năng.

2. **Bổ sung dữ liệu khí tượng tháng 10–12** để hoàn thiện bộ METAR phục vụ phân tích xác suất trong mùa gió mùa Đông Bắc.

3. **Bổ sung định mức thời gian cho các vị trí trực chưa có nguồn** (trực hiệp đồng TWR/GCU, quan sát đường CHC) — hiện số liệu các vị trí này là cận dưới, chưa phản ánh đủ tải thực tế.

4. **Triển khai sử dụng thử buồng huấn luyện** tại một cơ sở để thu thập phản hồi của kiểm soát viên, phục vụ hiệu chỉnh mô hình tải công việc.

5. **Mở rộng sinh kịch bản tự động** cho các sân bay còn lại (hiện 8/24 sân bay).

---

*Ghi chú: toàn bộ số liệu trong báo cáo được trích xuất và kiểm chứng trực tiếp từ mã nguồn, dữ liệu và kết quả chạy kiểm thử của hệ thống tại thời điểm báo cáo. Cách đếm từng chỉ tiêu được ghi rõ để các kỳ báo cáo sau đối chiếu được.*
