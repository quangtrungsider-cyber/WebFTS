# BÁO CÁO TỔNG GIÁM ĐỐC
## Các module đã bổ sung cho Hệ thống Mô phỏng Thời gian nhanh (WebFTS)

**Ngày báo cáo:** 15/10/2026
**Đơn vị thực hiện:** Trung tâm/Tổ phát triển WebFTS

---

## I. TÓM TẮT

Trong thời gian gần đây, WebFTS đã được bổ sung **7 nhóm module nghiệp vụ** mới, nâng hệ thống từ công cụ mô phỏng đơn thuần thành nền tảng **phân tích năng lực và hỗ trợ ra quyết định** cho công tác quản lý hoạt động bay.

Kết quả nổi bật:

| Chỉ tiêu | Số liệu |
|---|---|
| Sân bay có dữ liệu phương thức bay | **24 sân bay** |
| Tổng số phương thức bay đã số hóa | **1.470 phương thức** (SID/STAR/IAP/Holding) |
| Sân bay sinh được kịch bản mô phỏng tự động | **7 sân bay** (VVNB, VVDN, VVPQ, VVCM, VVDL, VVLT, VVGB) |
| Module nghiệp vụ backend | **38 module** |
| Màn hình chức năng | **22 trang** |

---

## II. CÁC MODULE ĐÃ BỔ SUNG

### 1. Cơ sở dữ liệu phương thức bay (SID/STAR/IAP)

Số hóa toàn bộ phương thức bay từ tài liệu AIP và dữ liệu KML chính thức của Cục HKVN:

| Sân bay | SID | STAR | IAP | Holding |
|---|---|---|---|---|
| Đà Nẵng (VVDN) | 26 | 41 | 28 | 21 |
| Long Thành (VVLT) | 22 | 16 | 7 | 8 |
| Liên Khương (VVDL) | 4 | 13 | 9 | 8 |
| Nội Bài (VVNB) | 7 | 13 | 13 | 15 |
| Vân Đồn (VVGB) | 11 | 10 | 3 | 0 |
| Phú Quốc (VVPQ) | 9 | 8 | 5 | 16 |
| Cà Mau (VVCM) | 2 | 1 | 5 | 5 |

**Giá trị:** toàn bộ dữ liệu lấy từ nguồn chính thức, có đối chiếu chéo; các điểm thiếu dữ liệu được ghi nhận minh bạch thay vì suy đoán — bảo đảm độ tin cậy khi dùng cho phân tích phục vụ công tác chuyên môn.

### 2. Module sinh kịch bản mô phỏng tự động

Cho phép tạo kịch bản mô phỏng từ tham số nghiệp vụ (số chuyến/giờ, tỷ lệ đi–đến, loại tàu bay) thay vì soạn thủ công từng chuyến. Hỗ trợ sân bay có **đường CHC song song** (Phú Quốc, Long Thành).

**Giá trị:** rút ngắn thời gian chuẩn bị một kịch bản từ nhiều giờ xuống vài phút.

### 3. Module Monte Carlo — phân tích biên an toàn thống kê

Chạy mô phỏng hàng nghìn lần với dữ liệu gió thực tế (11.752 bản tin METAR) để xác định biên an toàn theo xác suất (P50/P95/P99), phục vụ 2 bài toán:
- Điểm kích hoạt phân cách nhiễu động xoáy
- Phân cách tối thiểu 3NM cho tàu bay cất cánh liên tiếp

**Giá trị:** chuyển từ đánh giá định tính sang **định lượng có cơ sở thống kê**, phục vụ xây dựng/thẩm định phương thức khai thác.

### 4. Module đánh giá tuân thủ (Compliance)

Tự động đối chiếu kết quả mô phỏng với quy định phân cách hiện hành, xuất báo cáo Word.

**Giá trị:** rút ngắn thời gian lập báo cáo thẩm định, giảm sai sót thủ công.

### 5. Module KPI và Tải công việc KSVKL (ATWI)

- **KPI Reports:** thống kê năng lực, chậm chuyến, so sánh giữa các phương án.
- **ATWI Workload:** ước lượng tải công việc theo từng vị trí trực (EC/PLC/GCU/TWR).

**Giá trị:** cung cấp số liệu đầu vào cho bố trí nhân lực và đánh giá phương án tổ chức vùng trời.

### 6. Module quản lý dữ liệu hàng không

- **AIXM Manager:** nhập/chuẩn hóa dữ liệu AIXM 5.1 theo chuẩn quốc tế.
- **Airways / Waypoints / Sectors:** quản lý đường bay, điểm trọng yếu, phân khu (26 phân khu CTR/TMA dựng từ dữ liệu KML chính thức).
- **Aerodrome Layout:** sơ đồ đường lăn, bến đỗ phục vụ mô phỏng hoạt động mặt đất.

### 7. Module ghi và phát lại mô phỏng (Replay)

Ghi lại toàn bộ phiên mô phỏng và phát lại phục vụ phân tích, huấn luyện, giải trình.

---

## III. VÍ DỤ KẾT QUẢ ỨNG DỤNG

Kịch bản mẫu **Phú Quốc → Đà Nẵng** (hoàn thành 15/10/2026) minh họa năng lực tổng hợp của hệ thống:

- 5 tàu bay, **5 loại khác nhau**, tốc độ theo mô hình hiệu năng quốc tế **BADA 3.16** của từng loại
- Bay đúng phương thức công bố: SID RG 3D (Phú Quốc) → đường bay → STAR LATOM 2K (Đà Nẵng, RWY 35L)
- Bảo đảm **giãn cách chính xác 3 phút** tại điểm hội tụ CADAS
- Sau hạ cánh, lăn về bến đỗ **bám đúng tim đường lăn** (sai số 0,3 m)

Toàn bộ kết quả được kiểm chứng bằng mô phỏng độc lập, không chấp nhận số liệu ước lượng.

---

## IV. ĐÁNH GIÁ VÀ ĐỀ XUẤT

**Đánh giá:** hệ thống đã đủ năng lực phục vụ phân tích năng lực sân bay, thẩm định phương thức bay và đánh giá phương án tổ chức vùng trời cho các cảng hàng không trọng điểm.

**Đề xuất:**
1. Mở rộng số hóa phương thức bay cho các sân bay còn lại (hiện 7/24 sân bay sinh được kịch bản tự động).
2. Bổ sung dữ liệu tốc độ/độ cao công bố còn thiếu của một số phương thức để nâng độ chính xác mô phỏng.
3. Triển khai sử dụng thử trong công tác chuyên môn để thu thập phản hồi hoàn thiện.

---

*Ghi chú: các số liệu trong báo cáo được trích xuất trực tiếp từ hệ thống tại thời điểm báo cáo.*
