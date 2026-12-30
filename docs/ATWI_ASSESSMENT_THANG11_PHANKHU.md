# Đánh giá tải công việc kiểm soát viên không lưu (ATWI) — tháng 11/2026, 30 ngày, 01/11–30/11/2026

> **Tài liệu hỗ trợ quyết định. Không phải số liệu KPI.** Mô hình `atwi-model-vietnam-default-draft` đang ở trạng thái `draft`, `approvedForKpi = False`. Xem mục **D**.

*Sinh tự động bởi `FTS Server/tools/bao_cao_atwi_thang11.py` lúc 2026-12-29 10:41 UTC. Mọi con số trong tài liệu này do script tính trực tiếp từ kết quả chạy mô phỏng, không gõ tay.*

---

## A. Tóm tắt điều hành

### Phạm vi và độ tin cậy — đọc trước khi dùng số

| Hạng mục | Nội dung |
|---|---|
| Phạm vi | **Đủ 30/30 ngày tháng 11/2026** (2026-11-01 → 2026-11-30). Mỗi ngày là một lần chạy mô phỏng riêng trên kế hoạch bay của chính ngày đó. |
| Cách gộp | Chỉ số của từng **cửa sổ 5 phút** là của hàm sản phẩm `analyze_recording_atwi()`; báo cáo này **gộp** các cửa sổ đó lại. Mỗi ngày đóng góp đúng **288 cửa sổ** (24 giờ ÷ 5 phút) — phần đuôi kịch bản vượt mốc 24 giờ bị cắt để ngày D và ngày D+1 không đếm trùng cùng một khoảng thời gian lịch. Tổng mẫu số: **8.640 cửa sổ mỗi cơ sở** (bản ghi của cơ sở đầy nhất có 8.638 cửa sổ; chênh lệch là cửa sổ không có tàu bay nào — xem mục **B-bis**). |
| Cơ sở đánh giá | 23 sân bay + 2 ACC (toàn trung tâm) + 11 phân khu ACC = **54 cơ sở** (gồm 18 nhánh TWR/APP tách riêng). |
| Dữ liệu gốc | 30 tệp vết bay mô phỏng `FTS Server/scenario/thang11_atwi/*.track.json`. Tệp tham chiếu cho phần phân rã tác vụ: `D:\Coding\Dự án FTS\WebFTS v4\FTS Server\scenario\thang11_atwi\TOANQUOC-DAY-20261130.track.json` (ngày 2026-11-30). |
| Khối lượng | Cộng dồn cả tháng: **160.347 lượt tàu bay** được đếm ở 21 sân bay và 2 ACC (một chuyến bay qua nhiều cơ sở thì được đếm ở từng cơ sở). |
| Ngưỡng phân mức | Bình thường < 60 % · Cần theo dõi < 75 % · Tải cao < 85 % · Nguy cấp ≥ 85 % (đọc từ `mo_hinh_ATWI.thresholds`). |
| Mức tin cậy | **Trung bình–thấp.** Toàn bộ 15 trọng số tác vụ ở mức `evidenceLevel: "assumed"`, chưa đo thực tế. Dùng để **so sánh tương đối giữa các cơ sở và các khung giờ**, không dùng làm con số tuyệt đối. |

### Năm phát hiện chính

**1. Nút nghẽn nằm ở kiểm soát đường dài, không nằm ở sân bay.** Phân khu căng nhất là **ACC Hà Nội — Phân khu 4** với ATWI trung bình **40,4 %** (p95 77,3 %, đỉnh 128,6 %), trong khi sân bay căng nhất — Nội Bài (VVNB) — chỉ đạt **12,8 %** trung bình (p95 25,9 %, đỉnh 53,0 %), tức chênh **3,2 lần** về tải thường xuyên. Không một sân bay nào chạm tới ngưỡng đầu tiên (60 %) **ở cột đỉnh**.

**2. 8/11 phân khu ACC chạm mức *Nguy cấp*.** Danh sách theo **ATWI trung bình** giảm dần (cùng thứ tự xếp hạng của Bảng 2 và Bảng 3), kèm đỉnh cả tháng: ACC Hà Nội — Phân khu 4 — TB 40,4 %, đỉnh 128,6 %; ACC Hồ Chí Minh — Phân khu 5 — TB 30,7 %, đỉnh 90,1 %; ACC Hồ Chí Minh — Phân khu 3 — TB 28,8 %, đỉnh 110,9 %; ACC Hồ Chí Minh — Phân khu 2 — TB 27,8 %, đỉnh 104,2 %; ACC Hồ Chí Minh — Phân khu 1 — TB 26,4 %, đỉnh 97,8 %; ACC Hà Nội — Phân khu 3 — TB 24,2 %, đỉnh 88,4 %; ACC Hà Nội — Phân khu 2 — TB 23,8 %, đỉnh 90,6 %; ACC Hà Nội — Phân khu 1 — TB 20,2 %, đỉnh 85,5 %.

**3. Toàn bộ 4/4 phân khu ACC Hà Nội ở mức *Nguy cấp* (tỷ lệ 4/4), so với 4/7 ở ACC Hồ Chí Minh.** ACC Hà Nội (toàn trung tâm) đạt ATWI đỉnh **68,1 %** với **8 KSVKL**, so với ACC Hồ Chí Minh **45,6 %** với **14 KSVKL** — tức Hà Nội gánh tải cao hơn trên biên chế nhỏ hơn.

**4. Nguyên nhân cơ cấu: ACC Hà Nội là vùng trời quá cảnh.** **48,1 %** tàu bay qua FIR Hà Nội là quá cảnh (không cất/hạ tại sân bay Việt Nam), so với **31,2 %** ở FIR Hồ Chí Minh. Tàu bay quá cảnh không làm tăng tải sân bay nhưng chiếm trọn tải phân khu đường dài.

**5. Quá tải tập trung vào ban ngày giờ Việt Nam.** Các khung giờ có nhiều phân khu vượt ngưỡng 85 % nhất: **10–11 giờ** (6/8 phân khu), **16–17 giờ** (6/8 phân khu), **19–20 giờ** (5/8 phân khu), **11–12 giờ** (3/8 phân khu), **14–15 giờ** (3/8 phân khu), **17–18 giờ** (3/8 phân khu).

### Khuyến nghị hành động

| Ưu tiên | Cơ sở | Khung giờ Việt Nam **có ít nhất một cửa sổ 5 phút ≥ 85 %** | Tỷ lệ thời gian ≥ 85 % | Hiện trạng | Đề xuất |
|---|---|---|---:|---|---|
| 1 | **ACC Hà Nội — Phân khu 4** | 09–24h — 15 giờ | 2,4 % | 2 KSVKL · ATWI đỉnh 128,6 % · trung bình 40,4 % | Xem xét tăng cường vị trí trực trong khung giờ nêu bên trái |
| 2 | **ACC Hồ Chí Minh — Phân khu 5** | 01–02h, 10–11h, 19–20h — 3 giờ | 0,0 % | 2 KSVKL · ATWI đỉnh 90,1 % · trung bình 30,7 % | Xem xét tăng cường vị trí trực trong khung giờ nêu bên trái |
| 3 | **ACC Hồ Chí Minh — Phân khu 3** | 09–15h, 16–18h, 19–21h — 10 giờ | 0,5 % | 2 KSVKL · ATWI đỉnh 110,9 % · trung bình 28,8 % | Xem xét tăng cường vị trí trực trong khung giờ nêu bên trái |
| 4 | **ACC Hồ Chí Minh — Phân khu 2** | 10–11h, 14–15h, 16–18h, 22–23h — 5 giờ | 0,1 % | 2 KSVKL · ATWI đỉnh 104,2 % · trung bình 27,8 % | Xem xét tăng cường vị trí trực trong khung giờ nêu bên trái |
| 5 | **ACC Hồ Chí Minh — Phân khu 1** | 10–12h, 16–17h — 3 giờ | 0,1 % | 2 KSVKL · ATWI đỉnh 97,8 % · trung bình 26,4 % | Xem xét tăng cường vị trí trực trong khung giờ nêu bên trái |
| 6 | **ACC Hà Nội — Phân khu 3** | 19–20h — 1 giờ | 0,0 % | 2 KSVKL · ATWI đỉnh 88,4 % · trung bình 24,2 % | Xem xét tăng cường vị trí trực trong khung giờ nêu bên trái |

> **Cách đọc cột khung giờ:** một giờ được liệt kê khi **ít nhất một cửa sổ 5 phút** trong giờ đó vượt ngưỡng 85 % — **không** có nghĩa là quá tải suốt cả giờ. Cột *Tỷ lệ thời gian* cho biết thực tế bao nhiêu phần trăm số cửa sổ 5 phút của cả bản ghi vượt ngưỡng. Hai con số phải đọc cùng nhau.

- **Không đề xuất tăng người cho bất kỳ sân bay nào.** Quy theo p95, sân có nhu cầu lớn nhất là Nội Bài (VVNB): 1,30 vị trí trên biên chế hiện có 05 KSVKL — **chưa có sân nào vượt biên chế**. Xem lưu ý về đo tải đài chỉ huy ở mục **D**.
- **Cân nhắc tái phân bổ giữa hai trung tâm trước khi tăng biên chế.** ACC Hà Nội 8 KSVKL cho 4 phân khu (2,0 người/phân khu) so với ACC Hồ Chí Minh 14 KSVKL cho 7 phân khu (2,0 người/phân khu).
- **Chạy nốt 29 ngày còn lại trước khi ra quyết định biên chế.** Một ngày cao điểm cho biết *đỉnh*, không cho biết *tần suất lặp lại của đỉnh* — mà biên chế phải căn theo tần suất.

---

## B. Ba bảng số liệu

### Bảng 1 — Xếp hạng 23 sân bay theo ATWI trung bình

> **Vì sao không xếp theo ATWI đỉnh.** Bản báo cáo trước xếp theo cột đỉnh và cho ra kết quả vô lý: **Liên Khương đứng trên Đà Nẵng và Phú Quốc** — trong khi Liên Khương có 1126 tàu bay cả ngày còn Đà Nẵng 7421 và Phú Quốc 4240. Nguyên nhân: sức chứa một cửa sổ 5 phút ở nhóm biên chế nhỏ nhất (02 KSVKL) chỉ là 600 giây công, nên **một tàu bay duy nhất** đã đẩy đỉnh lên hàng chục phần trăm. Đỉnh là **sự kiện đơn lẻ**, không phải tải thường xuyên. Bảng này xếp theo **ATWI trung bình** (chính) và **p95** (phụ); cột đỉnh vẫn giữ vì là thông tin khai thác thật, nhưng **không dùng để sắp thứ tự**.

**Nhóm biên chế 06 KSVKL — 1 sân bay, xếp theo ATWI trung bình giảm dần**

| # | Sân bay | KSVKL | ATWI TB (%) | p95 (%) | ATWI đỉnh (%) | đỉnh/TB | Tải tuyệt đối (giờ công) | Số chuyến | KSVKL cần (p95) | Thiếu hụt | Giờ đỉnh VN | Tàu bay đồng thời đỉnh | Mức tải |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---|
| 1 | Tân Sơn Nhất (VVTS) ⚠ | 6 | **7,9** | 18,1 | 54,9 | 7× | 340,0 | 20679 | 1,08 | — | 2026-11-28 12:51:20 | 7 | Bình thường |

**Nhóm biên chế 05 KSVKL — 1 sân bay, xếp theo ATWI trung bình giảm dần**

| # | Sân bay | KSVKL | ATWI TB (%) | p95 (%) | ATWI đỉnh (%) | đỉnh/TB | Tải tuyệt đối (giờ công) | Số chuyến | KSVKL cần (p95) | Thiếu hụt | Giờ đỉnh VN | Tàu bay đồng thời đỉnh | Mức tải |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---|
| 1 | Nội Bài (VVNB) | 5 | **12,8** | 25,9 | 53,0 | 4× | 458,8 | 18219 | 1,30 | — | 2026-11-28 18:41:20 | 9 | Bình thường |

**Nhóm biên chế 04 KSVKL — 4 sân bay, xếp theo ATWI trung bình giảm dần**

| # | Sân bay | KSVKL | ATWI TB (%) | p95 (%) | ATWI đỉnh (%) | đỉnh/TB | Tải tuyệt đối (giờ công) | Số chuyến | KSVKL cần (p95) | Thiếu hụt | Giờ đỉnh VN | Tàu bay đồng thời đỉnh | Mức tải |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---|
| 1 | Đà Nẵng (VVDN) ⚠ | 4 | **8,1** | 19,7 | 50,3 | 6× | 232,4 | 7421 | 0,79 | — | 2026-11-13 13:16:10 | 7 | Bình thường |
| 2 | Phú Quốc (VVPQ) ⚠ | 4 | **3,5** | 10,7 | 24,1 | 7× | 100,0 | 4240 | 0,43 | — | 2026-11-18 10:48:10 | 5 | Bình thường |
| 3 | Cam Ranh (VVCR) ⚠ | 4 | **2,8** | 9,2 | 24,8 | 9× | 79,4 | 2811 | 0,37 | — | 2026-11-02 17:16:10 | 4 | Bình thường |
| 4 | Cat Bi Intl (VVCI) ⚠ | 4 | **2,5** | 8,5 | 45,8 ‼ | 18× | 73,1 | 2508 | 0,34 | — | 2026-11-15 20:43:10 | 4 | Bình thường |

**Nhóm biên chế 02 KSVKL — 17 sân bay, xếp theo ATWI trung bình giảm dần**

| # | Sân bay | KSVKL | ATWI TB (%) | p95 (%) | ATWI đỉnh (%) | đỉnh/TB | Tải tuyệt đối (giờ công) | Số chuyến | KSVKL cần (p95) | Thiếu hụt | Giờ đỉnh VN | Tàu bay đồng thời đỉnh | Mức tải |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---|
| 1 | Liên Khương — PLC (VVDL) | 2 | **2,1** | 12,2 | 33,3 ‼ | 16× | 30,5 | 1126 | 0,24 | — | 2026-11-19 06:53:10 | 3 | Bình thường |
| 2 | Pleiku — PLC (VVPK) | 2 | **1,9** | 8,8 | 27,5 ‼ | 15× | 27,2 | 1363 | 0,18 | — | 2026-11-20 18:06:10 | 3 | Bình thường |
| 3 | Vinh — PLC (VVVH) ⚠ | 2 | **1,5** | 9,6 | 27,2 ‼ | 18× | 21,1 | 988 | 0,19 | — | 2026-11-30 17:29:40 | 4 | Bình thường |
| 4 | Đồng Hới — PLC (VVDH) | 2 | **1,3** | 7,6 | 27,4 ‼ | 20× | 19,3 | 644 | 0,15 | — | 2026-11-05 09:10:10 | 4 | Bình thường |
| 5 | Côn Sơn — PLC (VVCS) | 2 | **1,3** | 9,6 | 32,7 ‼ | 25× | 19,2 | 709 | 0,19 | — | 2026-11-29 11:59:10 | 3 | Bình thường |
| 6 | Cần Thơ — PLC (VVCT) ⚠ | 2 | **1,2** | 9,6 | 23,0 ‼ | 19× | 17,3 | 660 | 0,19 | — | 2026-11-13 15:15:10 | 3 | Bình thường |
| 7 | Phú Bài — PLC (VVPB) | 2 | **1,2** | 9,6 | 27,5 ‼ | 24× | 16,8 | 690 | 0,19 | — | 2026-11-28 18:46:20 | 3 | Bình thường |
| 8 | Phù Cát — PLC (VVPC) | 2 | **0,9** | 9,6 | 23,0 ‼ | 26× | 13,0 | 416 | 0,19 | — | 2026-11-11 08:10:10 | 3 | Bình thường |
| 9 | Buôn Ma Thuột — PLC (VVBM) | 2 | **0,9** | 9,6 | 20,4 ‼ | 23× | 12,8 | 520 | 0,19 | — | 2026-11-05 08:55:10 | 2 | Bình thường |
| 10 | Thọ Xuân — PLC (VVTX) | 2 | **0,7** | 7,6 | 25,2 ‼ | 38× | 9,5 | 441 | 0,15 | — | 2026-11-15 10:25:20 | 3 | Bình thường |
| 11 | Chu Lai — PLC (VVCA) | 2 | **0,5** | 7,6 | 20,9 ‼ | 40× | 7,6 | 281 | 0,15 | — | 2026-11-23 10:40:10 | 2 | Bình thường |
| 12 | Rạch Giá — PLC (VVRG) | 2 | **0,3** | 0,0 | 16,1 ‼ | 58× | 1,8 | 55 | 0,00 | — | 2026-11-19 10:45:30 | 2 | Bình thường |
| 13 | Tuy Hoà — PLC (VVTH) | 2 | **0,2** | 0,0 | 17,7 ‼ | 104× | 2,2 | 88 | 0,00 | — | 2026-11-29 13:34:10 | 2 | Bình thường |
| 14 | Dien Bien (VVDB) ⚠ | 2 | **0,1** | 0,0 | 10,2 ‼ | 85× | 1,7 | 84 | 0,00 | — | 2026-11-02 15:41:10 | 1 | Bình thường |
| 15 | Van Don Intl (VVVD) ⚠ | 2 | **0,1** | 0,0 | 18,9 ‼ | 236× | 0,8 | 45 | 0,00 | — | 2026-11-02 11:56:10 | 2 | Bình thường |
| 16 | VVCM ⚠ | 2 | **0,0** | 0,0 | 0,0 | —× | 0,0 | 0 | 0,00 | — |  | 0 | Bình thường |
| 17 | VVLT ⚠ | 2 | **0,0** | 0,0 | 0,0 | —× | 0,0 | 0 | 0,00 | — |  | 0 | Bình thường |

‼ = **16/23 sân có tỷ lệ đỉnh/trung bình vượt 10 lần**: đỉnh là **sự kiện đơn lẻ**, không phản ánh tải thường xuyên. Cụ thể: Van Don Intl (VVVD) đỉnh 18,9 % nhưng trung bình 0,1 % (236× — 45 tàu bay cả ngày); Tuy Hoà — PLC (VVTH) đỉnh 17,7 % nhưng trung bình 0,2 % (104× — 88 tàu bay cả ngày); Dien Bien (VVDB) đỉnh 10,2 % nhưng trung bình 0,1 % (85× — 84 tàu bay cả ngày); Rạch Giá — PLC (VVRG) đỉnh 16,1 % nhưng trung bình 0,3 % (58× — 55 tàu bay cả ngày); Chu Lai — PLC (VVCA) đỉnh 20,9 % nhưng trung bình 0,5 % (40× — 281 tàu bay cả ngày); Thọ Xuân — PLC (VVTX) đỉnh 25,2 % nhưng trung bình 0,7 % (38× — 441 tàu bay cả ngày).

⚠ = **11 sân có ít nhất một tham số cần xác nhận** (giới hạn cao bỏ trống, sàn ghi là một khoảng, hoặc phải mượn của nguồn cũ) — xem mục **D**. Đây **không** đồng nghĩa với việc dùng vòng tròn thay thế.

Số sân **thực sự dùng vòng tròn thay thế 10 NM** quanh điểm quy chiếu sân bay thay cho đa giác CTR thật (trần 7.054 ft): **1** (Dien Bien (VVDB)). Xếp hạng của sân này phụ thuộc vào bán kính — xem mục **D.3**.

**Cột *Tải tuyệt đối*** là tổng giây công cả ngày quy ra giờ, cộng từ chuỗi thời gian. Đây là **đại lượng duy nhất so sánh được giữa các cơ sở có biên chế khác nhau**: ATWI là tỷ lệ phần trăm trên sức chứa *riêng* của từng cơ sở, nên mẫu số chênh đúng 5 lần giữa cơ sở 5 KSVKL và cơ sở 1 KSVKL. Cột *Số chuyến* đặt ngay cạnh để đối chiếu tải với lưu lượng.

**Cột *KSVKL cần (p95)*** = số KSVKL hiện có × p95 / 100 — số vị trí trực cần để đưa chỉ số về 100 %. Lấy cơ sở quy đổi là **p95**, không phải đỉnh (đỉnh là sự kiện đơn lẻ, quy đổi theo đỉnh sẽ đề xuất thêm người cho sân có một chuyến bay) và cũng không phải trung bình (trung bình tính trên trọn bản ghi kể cả ban đêm nên dưới ước; xem mục **E.1**).

**Đọc bảng:** không sân bay nào chạm mức *Cần theo dõi* theo cột đỉnh. Sân có tải **thường xuyên** cao nhất là **Nội Bài (VVNB)** (trung bình 12,8 %, p95 25,9 %, 18219 tàu bay, 458,8 giờ công). Giá trị trung bình thấp hơn đỉnh rất nhiều vì tải sân bay dồn vào vài cửa sổ 5 phút quanh lượt cất/hạ, phần lớn thời gian còn lại gần bằng không.

> **⚠ Đọc kèm Bảng 1 — độ nhạy của cột *Mức tải*.**
> Thời điểm kiểm soát viên **thực hiện hiệp đồng** không có trong dữ liệu quỹ đạo; bộ tính đặt sự kiện hiệp đồng đúng lúc tàu bay cắt ranh giới. Đã đo riêng bằng cách dịch toàn bộ sự kiện hiệp đồng sớm đi 120/180/300 giây trên cùng một vết bay:
>
> | Chỉ số | Lệch lớn nhất | Trung vị | Hệ quả |
> |---|---:|---:|---|
> | `ATWI_mean` (cột xếp hạng) | **1,21 %** | 0,12 % | Thứ hạng **vững** |
> | `ATWI_max` (cột phân mức tải) | **25,48 %** | 11,83 % | Nhãn mức tải **có thể xê dịch** |
>
> **Hệ quả thực tế:** **8/45 cơ sở đổi mức tải** chỉ vì đổi giả thiết này — nặng nhất nhảy **2 bậc** (ACC Hồ Chí Minh – phân khu 2 (`VVHM-2`)). Vì vậy: **cột *Mức tải* của một cơ sở nằm sát ngưỡng phải đọc như một nhãn có sai số một bậc**, không phải một kết luận chắc chắn. Ngược lại, **thứ hạng theo *ATWI TB* thì vững** — top 5 và top 10 giữ nguyên cả thứ tự lẫn thành phần ở cả bốn giả thiết. Phép đo đầy đủ: `docs/DO_NHAY_THOI_DIEM_HIEP_DONG.md`.

### Bảng 1b — Tách theo vị trí trực trong sân bay (TWR / APP)

| Vị trí trực | KSVKL | ATWI TB (%) | p95 (%) | ATWI đỉnh (%) | Tải tuyệt đối (giờ công) | Số chuyến | Mức tải |
|---|---:|---:|---:|---:|---:|---:|---|
| VVNB_TMC_EC | 1 | **44,5** | 98,2 | 202,4 | 320,2 | 16061 | Nguy cấp |
| VVNB_APP_PLC | 1 | **42,8** | 82,5 | 162,2 | 308,3 | 18249 | Nguy cấp |
| VVTS_TMC | 2 | **39,7** | 80,0 | 137,6 | 571,9 | 20833 | Nguy cấp |
| Nội Bài — Đài kiểm soát tại sân (VVNB-TWR) | 2 | **31,9** | 64,8 | 132,4 | 458,8 | 18219 | Nguy cấp |
| Tân Sơn Nhất — Đài kiểm soát tại sân (VVTS-TWR) | 2 | **23,6** | 54,1 | 164,8 | 340,0 | 20679 | Nguy cấp |
| VVTS_ARR | 2 | **16,3** | 38,7 | 71,5 | 234,6 | 7982 | Cần theo dõi |
| Đà Nẵng — Kiểm soát tiếp cận (VVDN-APP) | 2 | **12,2** | 30,9 | 61,4 | 175,3 | 7421 | Cần theo dõi |
| VVNB_ARR_EC | 1 | **11,2** | 36,9 | 96,8 | 80,3 | 6598 | Nguy cấp |
| Đà Nẵng — Đài kiểm soát tại sân (VVDN-TWR) | 2 | **9,8** | 27,2 | 69,3 | 140,8 | 7170 | Cần theo dõi |
| VVNB_APP_COMBINED_EC | 1 | **7,2** | 49,8 | 146,4 | 52,0 | 2279 | Nguy cấp |
| Phú Quốc — Kiểm soát tiếp cận (VVPQ-APP) | 2 | **6,4** | 20,6 | 50,9 | 91,7 | 4240 | Bình thường |
| Cam Ranh — Kiểm soát tiếp cận (VVCR-APP) | 2 | **4,9** | 17,0 | 49,6 | 70,7 | 2811 | Bình thường |
| Phú Quốc — Đài kiểm soát tại sân (VVPQ-TWR) | 2 | **4,6** | 16,5 | 35,7 | 65,9 | 4181 | Bình thường |
| Cat Bi Intl — Kiểm soát tiếp cận (VVCI-APP) | 2 | **4,2** | 15,6 | 37,1 | 59,8 | 2508 | Bình thường |
| Cam Ranh — Đài kiểm soát tại sân (VVCR-TWR) | 2 | **3,4** | 12,7 | 43,3 | 48,7 | 2759 | Bình thường |
| Cat Bi Intl — Đài kiểm soát tại sân (VVCI-TWR) | 2 | **1,9** | 11,3 | 39,9 | 27,6 | 1178 | Bình thường |
| Nội Bài — Kiểm soát tiếp cận (VVNB-APP) | 3 | **0,0** | 0,0 | 0,0 | 0,0 | 0 | Bình thường |
| Tân Sơn Nhất — Kiểm soát tiếp cận (VVTS-APP) | 4 | **0,0** | 0,0 | 0,0 | 0,0 | 0 | Bình thường |

**Đọc bảng:** vị trí trực có tải thường xuyên cao nhất là **VVNB_TMC_EC** — trung bình **44,5 %**, p95 **98,2 %**, đỉnh **202,4 %** trên biên chế **1 KSVKL**. Bảng 1 ở trên tính gộp cả sân nên con số bị trung bình hoá; tách ra mới thấy điểm nghẽn nằm ở vị trí nào.

### Bảng 2 — ACC Hà Nội: toàn trung tâm và từng phân khu

| Đơn vị | KSVKL | ATWI TB (%) | p95 (%) | ATWI đỉnh (%) | Tải tuyệt đối (giờ công) | Số chuyến | KSVKL cần (p95) | Thiếu hụt | Giờ đỉnh VN | Tàu bay đồng thời đỉnh | Mẫu bay bằng (%) | Chuyển giao vào | Mức tải |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---|
| **ACC Hà Nội (toàn ACC)** | 8 | **29,2** | 46,9 | 68,1 | 1.681,8 | 51977 | 3,76 | — | 2026-11-14 18:55:10 | 51 | 88,0 | 720 | Cần theo dõi |
| ACC Hà Nội — Phân khu 4 | 2 | **40,4** | 77,3 | 128,6 | 581,2 | 27531 | 1,55 | — | 2026-11-06 18:55:10 | 24 | 88,0 | 538 | Nguy cấp |
| ACC Hà Nội — Phân khu 3 | 2 | **24,2** | 48,0 | 88,4 | 347,9 | 22056 | 0,96 | — | 2026-11-01 19:05:10 | 22 | 97,7 | 380 | Nguy cấp |
| ACC Hà Nội — Phân khu 2 | 2 | **23,8** | 52,0 | 90,6 | 343,1 | 14178 | 1,04 | — | 2026-11-07 16:45:10 | 16 | 78,0 | 459 | Nguy cấp |
| ACC Hà Nội — Phân khu 1 | 2 | **20,2** | 43,5 | 85,5 | 291,4 | 13403 | 0,87 | — | 2026-11-12 16:35:10 | 15 | 80,4 | 168 | Nguy cấp |

**Quy phần vượt ra số vị trí trực — cơ sở p95 (dùng cho định biên): không phân khu nào của ACC Hà Nội thiếu vị trí.** Phân khu có nhu cầu lớn nhất là ACC Hà Nội — Phân khu 4: p95 77,3 % trên biên chế 02 KSVKL ⇒ cần 1,55 người, vẫn **trong** biên chế hiện có.

**Ở riêng cửa sổ 5 phút cao điểm nhất** (sự kiện đơn lẻ, **không** phải cơ sở định biên): ACC Hà Nội — Phân khu 4 — nhu cầu 128,6 % trên biên chế 02 KSVKL ⇒ cần 2,57 người để về ngưỡng 100 %, tức **thiếu 0,57 vị trí ở khung giờ cao điểm**.

**Tách tỷ trọng quá cảnh — mức toàn trung tâm:** trong 1.860 tàu bay đi qua ACC Hà Nội, **965 chuyến (51,9 %)** có cất hoặc hạ tại một sân bay Việt Nam, còn **895 chuyến (48,1 %)** là quá cảnh. Số lần chuyển giao giữa các phân khu: **825**.

> ⚠ **Giới hạn:** tỷ trọng quá cảnh chỉ tính được ở **mức toàn trung tâm**, không tách được xuống từng phân khu — bộ tính không xuất chỉ số này theo phân khu. Cột *Mẫu bay bằng* là chỉ báo thay thế (tỷ lệ mẫu vị trí có tốc độ lên/xuống dưới 300 ft/phút), **không phải** tỷ trọng quá cảnh. Cột *Chuyển giao vào* của dòng toàn trung tâm bằng 0 là **đúng theo định nghĩa** — chỉ số này đếm lần tàu bay đi qua ranh giới giữa hai phân khu, nên không áp dụng cho mức toàn ACC. Ghi chú của bộ tính: "'cat_ha' = mau DAU hoac mau CUOI cua tau bay nam trong mot da giac CTR. Tau bay cat/ha tai san bay KHONG co da giac CTR se bi xep nham thanh 'qua_canh' — xem mu…"

### Bảng 3 — ACC Hồ Chí Minh: toàn trung tâm và từng phân khu

| Đơn vị | KSVKL | ATWI TB (%) | p95 (%) | ATWI đỉnh (%) | Tải tuyệt đối (giờ công) | Số chuyến | KSVKL cần (p95) | Thiếu hụt | Giờ đỉnh VN | Tàu bay đồng thời đỉnh | Mẫu bay bằng (%) | Chuyển giao vào | Mức tải |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---|
| **ACC Hồ Chí Minh (toàn ACC)** | 14 | **22,5** | 34,7 | 45,6 | 2.265,8 | 44382 | 4,86 | — | 2026-11-22 10:45:10 | 75 | 92,7 | 999 | Bình thường |
| ACC Hồ Chí Minh — Phân khu 5 | 2 | **30,7** | 55,0 | 90,1 | 442,4 | 15774 | 1,10 | — | 2026-11-25 10:30:10 | 25 | 98,4 | 371 | Nguy cấp |
| ACC Hồ Chí Minh — Phân khu 3 | 2 | **28,8** | 62,0 | 110,9 | 413,9 | 18289 | 1,24 | — | 2026-11-26 17:10:10 | 23 | 92,9 | 439 | Nguy cấp |
| ACC Hồ Chí Minh — Phân khu 2 | 2 | **27,8** | 54,3 | 104,2 | 399,7 | 21559 | 1,09 | — | 2026-11-19 22:15:30 | 20 | 89,8 | 712 | Nguy cấp |
| ACC Hồ Chí Minh — Phân khu 1 | 2 | **26,4** | 53,5 | 97,8 | 380,0 | 22328 | 1,07 | — | 2026-11-19 16:15:30 | 21 | 96,3 | 605 | Nguy cấp |
| ACC Hồ Chí Minh — Phân khu 6 | 2 | **16,6** | 38,0 | 75,1 | 238,2 | 7598 | 0,76 | — | 2026-11-26 20:35:10 | 11 | 65,2 | 377 | Tải cao |
| ACC Hồ Chí Minh — Phân khu 7 | 2 | **14,8** | 37,0 | 71,5 | 213,5 | 14290 | 0,74 | — | 2026-11-30 15:39:40 | 8 | 58,1 | 507 | Cần theo dõi |
| ACC Hồ Chí Minh — Phân khu 4 | 2 | **14,0** | 28,4 | 56,2 | 201,2 | 11535 | 0,57 | — | 2026-11-09 17:05:30 | 18 | 99,9 | 198 | Bình thường |

**Quy phần vượt ra số vị trí trực — cơ sở p95 (dùng cho định biên): không phân khu nào của ACC Hồ Chí Minh thiếu vị trí.** Phân khu có nhu cầu lớn nhất là ACC Hồ Chí Minh — Phân khu 5: p95 55,0 % trên biên chế 02 KSVKL ⇒ cần 1,10 người, vẫn **trong** biên chế hiện có.

**Ở riêng cửa sổ 5 phút cao điểm nhất** (sự kiện đơn lẻ, **không** phải cơ sở định biên): ACC Hồ Chí Minh — Phân khu 3 — nhu cầu 110,9 % trên biên chế 02 KSVKL ⇒ cần 2,22 người để về ngưỡng 100 %, tức **thiếu 0,22 vị trí ở khung giờ cao điểm**; ACC Hồ Chí Minh — Phân khu 2 — nhu cầu 104,2 % trên biên chế 02 KSVKL ⇒ cần 2,08 người để về ngưỡng 100 %, tức **thiếu 0,08 vị trí ở khung giờ cao điểm**.

**Tách tỷ trọng quá cảnh — mức toàn trung tâm:** trong 1.438 tàu bay đi qua ACC Hồ Chí Minh, **989 chuyến (68,8 %)** có cất hoặc hạ tại một sân bay Việt Nam, còn **449 chuyến (31,2 %)** là quá cảnh. Số lần chuyển giao giữa các phân khu: **2.210**.

> ⚠ **Giới hạn:** tỷ trọng quá cảnh chỉ tính được ở **mức toàn trung tâm**, không tách được xuống từng phân khu — bộ tính không xuất chỉ số này theo phân khu. Cột *Mẫu bay bằng* là chỉ báo thay thế (tỷ lệ mẫu vị trí có tốc độ lên/xuống dưới 300 ft/phút), **không phải** tỷ trọng quá cảnh. Cột *Chuyển giao vào* của dòng toàn trung tâm bằng 0 là **đúng theo định nghĩa** — chỉ số này đếm lần tàu bay đi qua ranh giới giữa hai phân khu, nên không áp dụng cho mức toàn ACC. Ghi chú của bộ tính: "'cat_ha' = mau DAU hoac mau CUOI cua tau bay nam trong mot da giac CTR. Tau bay cat/ha tai san bay KHONG co da giac CTR se bi xep nham thanh 'qua_canh' — xem mu…"

---

## B-bis. Phân bố cả tháng — 30 ngày, 8.640 cửa sổ 5 phút mỗi cơ sở

> **Đây là phần mà báo cáo một ngày không cho được.** Một cơ sở đạt đỉnh 164,8 % đúng một lần trong tháng và một cơ sở vượt ngưỡng ở cùng một khung giờ gần như mọi ngày là **hai bài toán nhân lực khác hẳn nhau** — cột *tỷ lệ thời gian ở mỗi mức* và cột *Số ngày chạm* dưới đây tách được hai trường hợp đó, cột *ATWI đỉnh* thì không.

Ngưỡng phân mức: Bình thường < 60 % · Cần theo dõi < 75 % · Tải cao < 85 % · Nguy cấp ≥ 85 %. Mẫu số của mọi tỷ lệ là **mẫu số lịch 8.640 cửa sổ 5 phút** (288 cửa sổ × 30 ngày). Số cửa sổ thực sự có trong bản ghi của cơ sở đầy nhất là 8.638; phần chênh là các cửa sổ mà bộ tính không sinh ra vì **không có tàu bay nào** (lưới cửa sổ lệch, hoặc bản ghi của cơ sở hẹp hơn ngày), nên được tính vào mức *Bình thường* — lấy mẫu số thực tế thay vì mẫu số lịch sẽ làm tỷ lệ của một cơ sở vắng khách không còn so sánh được với cơ sở khác.

**B-bis.1 — ACC và phân khu ACC (13 cơ sở), xếp theo ATWI trung bình tháng giảm dần**

| # | Cơ sở | KSVKL | ATWI TB tháng (%) | Dải TB theo ngày (%) | Bình thường (%) | Cần theo dõi (%) | Tải cao (%) | Nguy cấp (%) | Số ngày chạm Nguy cấp | Số ngày vượt ngưỡng | Khung giờ vượt thường xuyên |
|---:|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---|
| 1 | ACC Hà Nội — Phân khu 4 | 2 | **40,37** | 33,34 – 48,07 | 80,6 | 13,0 | 3,9 | **2,4** | **28/30** | 30/30 | 09–20h, 21–23h |
| 2 | ACC Hồ Chí Minh — Phân khu 5 | 2 | **30,73** | 25,18 – 33,55 | 97,8 | 2,0 | 0,1 | **0,1** | **4/30** | 30/30 | — |
| 3 | ACC Hà Nội (toàn ACC) | 8 | **29,20** | 25,84 – 32,71 | 99,9 | 0,1 | 0,0 | 0,0 | 0/30 | 7/30 | — |
| 4 | ACC Hồ Chí Minh — Phân khu 3 | 2 | **28,75** | 26,48 – 30,80 | 93,8 | 4,6 | 1,0 | **0,5** | **19/30** | 30/30 | 14–15h, 16–18h |
| 5 | ACC Hồ Chí Minh — Phân khu 2 | 2 | **27,76** | 24,57 – 30,37 | 97,6 | 2,0 | 0,4 | **0,1** | **5/30** | 30/30 | — |
| 6 | ACC Hồ Chí Minh — Phân khu 1 | 2 | **26,40** | 24,42 – 28,27 | 97,8 | 2,0 | 0,2 | **0,1** | **5/30** | 30/30 | — |
| 7 | ACC Hà Nội — Phân khu 3 | 2 | **24,16** | 20,40 – 26,42 | 99,0 | 0,9 | 0,1 | **0,0** | **1/30** | 27/30 | — |
| 8 | ACC Hà Nội — Phân khu 2 | 2 | **23,83** | 19,39 – 27,21 | 98,0 | 1,7 | 0,2 | **0,1** | **4/30** | 30/30 | — |
| 9 | ACC Hồ Chí Minh (toàn ACC) | 14 | **22,49** | 19,48 – 30,59 | 100,0 | 0,0 | 0,0 | 0,0 | 0/30 | 0/30 | — |
| 10 | ACC Hà Nội — Phân khu 1 | 2 | **20,24** | 18,88 – 24,79 | 99,3 | 0,6 | 0,1 | **0,0** | **1/30** | 23/30 | — |
| 11 | ACC Hồ Chí Minh — Phân khu 6 | 2 | **16,55** | 14,21 – 18,10 | 99,8 | 0,2 | 0,0 | 0,0 | 0/30 | 14/30 | — |
| 12 | ACC Hồ Chí Minh — Phân khu 7 | 2 | **14,83** | 11,77 – 16,44 | 100,0 | 0,0 | 0,0 | 0,0 | 0/30 | 3/30 | — |
| 13 | ACC Hồ Chí Minh — Phân khu 4 | 2 | **13,98** | 11,03 – 15,30 | 100,0 | 0,0 | 0,0 | 0,0 | 0/30 | 0/30 | — |

**B-bis.2 — Vị trí trực tại sân bay có tách TWR/APP (12 vị trí)**

| # | Cơ sở | KSVKL | ATWI TB tháng (%) | Dải TB theo ngày (%) | Bình thường (%) | Cần theo dõi (%) | Tải cao (%) | Nguy cấp (%) | Số ngày chạm Nguy cấp | Số ngày vượt ngưỡng | Khung giờ vượt thường xuyên |
|---:|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---|
| 1 | Nội Bài — Đài kiểm soát tại sân (VVNB-TWR) | 2 | **31,87** | 27,63 – 34,41 | 92,7 | 5,2 | 1,1 | **0,9** | **25/30** | 30/30 | 20–21h |
| 2 | Tân Sơn Nhất — Đài kiểm soát tại sân (VVTS-TWR) | 2 | **23,61** | 20,54 – 25,70 | 96,9 | 2,2 | 0,5 | **0,4** | **21/30** | 30/30 | — |
| 3 | Đà Nẵng — Kiểm soát tiếp cận (VVDN-APP) | 2 | **12,17** | 10,45 – 13,35 | 100,0 | 0,0 | 0,0 | 0,0 | 0/30 | 1/30 | — |
| 4 | Đà Nẵng — Đài kiểm soát tại sân (VVDN-TWR) | 2 | **9,78** | 8,17 – 10,76 | 100,0 | 0,1 | 0,0 | 0,0 | 0/30 | 3/30 | — |
| 5 | Phú Quốc — Kiểm soát tiếp cận (VVPQ-APP) | 2 | **6,37** | 5,99 – 7,11 | 100,0 | 0,0 | 0,0 | 0,0 | 0/30 | 0/30 | — |
| 6 | Cam Ranh — Kiểm soát tiếp cận (VVCR-APP) | 2 | **4,91** | 3,91 – 6,07 | 100,0 | 0,0 | 0,0 | 0,0 | 0/30 | 0/30 | — |
| 7 | Phú Quốc — Đài kiểm soát tại sân (VVPQ-TWR) | 2 | **4,58** | 4,17 – 4,98 | 100,0 | 0,0 | 0,0 | 0,0 | 0/30 | 0/30 | — |
| 8 | Cat Bi Intl — Kiểm soát tiếp cận (VVCI-APP) | 2 | **4,16** | 3,63 – 4,77 | 100,0 | 0,0 | 0,0 | 0,0 | 0/30 | 0/30 | — |
| 9 | Cam Ranh — Đài kiểm soát tại sân (VVCR-TWR) | 2 | **3,38** | 2,61 – 4,00 | 100,0 | 0,0 | 0,0 | 0,0 | 0/30 | 0/30 | — |
| 10 | Cat Bi Intl — Đài kiểm soát tại sân (VVCI-TWR) | 2 | **1,92** | 1,55 – 2,25 | 100,0 | 0,0 | 0,0 | 0,0 | 0/30 | 0/30 | — |
| 11 | Nội Bài — Kiểm soát tiếp cận (VVNB-APP) | 3 | **0,00** | — | — | — | — | — | 0/30 | 0/30 | — |
| 12 | Tân Sơn Nhất — Kiểm soát tiếp cận (VVTS-APP) | 4 | **0,00** | — | — | — | — | — | 0/30 | 0/30 | — |

**B-bis.3 — Sân bay không tách vị trí trực (17 sân)**

| # | Cơ sở | KSVKL | ATWI TB tháng (%) | Dải TB theo ngày (%) | Bình thường (%) | Cần theo dõi (%) | Tải cao (%) | Nguy cấp (%) | Số ngày chạm Nguy cấp | Số ngày vượt ngưỡng | Khung giờ vượt thường xuyên |
|---:|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---|
| 1 | Liên Khương — PLC (VVDL) | 2 | **2,12** | 1,66 – 2,59 | 100,0 | 0,0 | 0,0 | 0,0 | 0/30 | 0/30 | — |
| 2 | Pleiku — PLC (VVPK) | 2 | **1,89** | 1,60 – 2,22 | 100,0 | 0,0 | 0,0 | 0,0 | 0/30 | 0/30 | — |
| 3 | Vinh — PLC (VVVH) | 2 | **1,47** | 1,20 – 1,65 | 100,0 | 0,0 | 0,0 | 0,0 | 0/30 | 0/30 | — |
| 4 | Đồng Hới — PLC (VVDH) | 2 | **1,34** | 1,02 – 1,72 | 100,0 | 0,0 | 0,0 | 0,0 | 0/30 | 0/30 | — |
| 5 | Côn Sơn — PLC (VVCS) | 2 | **1,33** | 0,67 – 1,99 | 100,0 | 0,0 | 0,0 | 0,0 | 0/30 | 0/30 | — |
| 6 | Cần Thơ — PLC (VVCT) | 2 | **1,20** | 0,70 – 2,36 | 100,0 | 0,0 | 0,0 | 0,0 | 0/30 | 0/30 | — |
| 7 | Phú Bài — PLC (VVPB) | 2 | **1,17** | 0,97 – 1,50 | 100,0 | 0,0 | 0,0 | 0,0 | 0/30 | 0/30 | — |
| 8 | Phù Cát — PLC (VVPC) | 2 | **0,90** | 0,64 – 1,21 | 100,0 | 0,0 | 0,0 | 0,0 | 0/30 | 0/30 | — |
| 9 | Buôn Ma Thuột — PLC (VVBM) | 2 | **0,89** | 0,65 – 1,08 | 100,0 | 0,0 | 0,0 | 0,0 | 0/30 | 0/30 | — |
| 10 | Thọ Xuân — PLC (VVTX) | 2 | **0,66** | 0,56 – 0,82 | 100,0 | 0,0 | 0,0 | 0,0 | 0/30 | 0/30 | — |
| 11 | Chu Lai — PLC (VVCA) | 2 | **0,53** | 0,36 – 0,73 | 100,0 | 0,0 | 0,0 | 0,0 | 0/30 | 0/30 | — |
| 12 | Rạch Giá — PLC (VVRG) | 2 | **0,28** | 0,06 – 0,79 | 100,0 | 0,0 | 0,0 | 0,0 | 0/30 | 0/30 | — |
| 13 | Tuy Hoà — PLC (VVTH) | 2 | **0,17** | 0,07 – 0,33 | 100,0 | 0,0 | 0,0 | 0,0 | 0/30 | 0/30 | — |
| 14 | Dien Bien (VVDB) | 2 | **0,12** | 0,06 – 0,19 | 100,0 | 0,0 | 0,0 | 0,0 | 0/30 | 0/30 | — |
| 15 | Van Don Intl (VVVD) | 2 | **0,08** | 0,00 – 0,13 | 100,0 | 0,0 | 0,0 | 0,0 | 0/30 | 0/30 | — |
| 16 | VVCM | 2 | **0,00** | — | — | — | — | — | 0/30 | 0/30 | — |
| 17 | VVLT | 2 | **0,00** | — | — | — | — | — | 0/30 | 0/30 | — |

**Cột *Khung giờ vượt thường xuyên*** liệt kê các giờ (giờ Việt Nam) mà cơ sở vượt ngưỡng 60 % ở **ít nhất 20 %** số cửa sổ của chính giờ đó trên cả tháng. Khác hẳn cột *Giờ đỉnh* của Bảng 1: giờ đỉnh là **một** cửa sổ duy nhất trong cả tháng, còn cột này đòi hỏi tình trạng **lặp lại**. Đây là cột dùng để xếp ca.

**10/42 cơ sở có ít nhất một cửa sổ ở mức *Nguy cấp*** trong tháng. Sáu cơ sở căng nhất theo tỷ lệ thời gian ở mức Nguy cấp:

- **ACC Hà Nội — Phân khu 4** — ở mức *Nguy cấp* **2,4 %** số khung giờ, chạm mức đó **28/30 ngày**, tập trung **09–20h, 21–23h**. ATWI trung bình tháng 40,37 % (dải theo ngày 33,34–48,07 %).
- **Nội Bài — Đài kiểm soát tại sân (VVNB-TWR)** — ở mức *Nguy cấp* **0,9 %** số khung giờ, chạm mức đó **25/30 ngày**, tập trung **20–21h**. ATWI trung bình tháng 31,87 % (dải theo ngày 27,63–34,41 %).
- **ACC Hồ Chí Minh — Phân khu 3** — ở mức *Nguy cấp* **0,5 %** số khung giờ, chạm mức đó **19/30 ngày**, tập trung **14–15h, 16–18h**. ATWI trung bình tháng 28,75 % (dải theo ngày 26,48–30,80 %).
- **Tân Sơn Nhất — Đài kiểm soát tại sân (VVTS-TWR)** — ở mức *Nguy cấp* **0,4 %** số khung giờ, chạm mức đó **21/30 ngày**. ATWI trung bình tháng 23,61 % (dải theo ngày 20,54–25,70 %).
- **ACC Hồ Chí Minh — Phân khu 2** — ở mức *Nguy cấp* **0,1 %** số khung giờ, chạm mức đó **5/30 ngày**. ATWI trung bình tháng 27,76 % (dải theo ngày 24,57–30,37 %).
- **ACC Hà Nội — Phân khu 2** — ở mức *Nguy cấp* **0,1 %** số khung giờ, chạm mức đó **4/30 ngày**. ATWI trung bình tháng 23,83 % (dải theo ngày 19,39–27,21 %).

**Biên độ ngày qua ngày.** Cơ sở dao động mạnh nhất là **ACC Hà Nội — Phân khu 4**: ATWI trung bình ngày đi từ 33,34 % đến 48,07 % (chênh 14,73 điểm phần trăm). Ngày giữ đỉnh cao nhất tháng của cơ sở này: **2026-11-06**. Dải min–max này là lý do **không được suy từ một ngày ra cả tháng** — và cũng là lý do bảng trên ghi cả dải chứ không chỉ ghi số trung bình.

> **Cảnh báo khi gộp:** 102 cặp (ngày, cơ sở) không đủ 288 cửa sổ 5 phút trong 24 giờ: 2026-11-02/VVBM=287, 2026-11-02/VVCA=287, 2026-11-02/VVCI=287, 2026-11-02/VVCI-APP=287, 2026-11-02/VVCI-TWR=287, 2026-11-02/VVCR=287 …. Nguyên nhân là lưới cửa sổ lệch hoặc bản ghi chỉ trải dài bằng chính hoạt động bay của cơ sở — cửa sổ vắng mặt đều là cửa sổ tải bằng không, nên phân bố cả tháng vẫn lấy mẫu số lịch 288 × số ngày và tính phần thiếu vào mức Bình thường.

> **Cảnh báo khi gộp:** 48 cot le ra phai BAT BIEN theo ngay lai lech giua cac ngay — bang thang dung gia tri cua ngay dau: VVRG.nguon_ranh_gioi: 2026-11-01='ctr_tma_chuan.geojson (service=CTR)' vs 2026-11-02=''; VVRG.can_xac_nhan: 2026-11-01='False' vs 2026-11-02='True'; VVRG.nguon_ranh_gioi: 2026-11-01='ctr_tma_chuan.geojson (service=CTR)' vs 2026-11-03=''; VVRG.can_xac_nhan: 2026-11-01='False' vs 2026-11-03='True'; VVVD.nguon_ranh_gioi: 2026-11-01='ctr_tma_chuan.geojson (service=CTR)' vs 2026-11-03='' …

---

## C. Phân tích điểm nghẽn

### C.1 Cơ sở và khung giờ vượt ngưỡng

| Cơ sở | Số cửa sổ 5 phút ≥ 85 % | Tỷ lệ thời gian (%) | Khung giờ VN ≥ 85 % | Khung giờ VN ≥ 75 % |
|---|---:|---:|---|---|
| ACC Hà Nội — Phân khu 4 | 210 / 8638 | 2,4 | 09–24h | 00–01h, 08–24h |
| ACC Hồ Chí Minh — Phân khu 5 | 4 / 8638 | 0,0 | 01–02h, 10–11h, 19–20h | 01–03h, 09–13h, 15–16h, 19–20h |
| ACC Hồ Chí Minh — Phân khu 3 | 40 / 8638 | 0,5 | 09–15h, 16–18h, 19–21h | 09–18h, 19–21h |
| ACC Hồ Chí Minh — Phân khu 2 | 6 / 8638 | 0,1 | 10–11h, 14–15h, 16–18h, 22–23h | 08–15h, 16–21h, 22–24h |
| ACC Hồ Chí Minh — Phân khu 1 | 5 / 8638 | 0,1 | 10–12h, 16–17h | 10–17h, 19–21h |
| ACC Hà Nội — Phân khu 3 | 1 / 8638 | 0,0 | 19–20h | 09–11h, 16–17h, 18–20h, 22–23h |
| ACC Hà Nội — Phân khu 2 | 6 / 8638 | 0,1 | 10–11h, 16–17h, 19–20h, 22–23h | 09–12h, 15–18h, 19–23h |
| ACC Hà Nội — Phân khu 1 | 1 / 8638 | 0,0 | 16–17h | 00–03h, 12–13h, 16–17h |

Không sân bay nào có cửa sổ nào đạt mức *Nguy cấp*; số cửa sổ ≥ 60 % của toàn bộ 23 sân bay là **0**.

### C.2 Nguyên nhân kỹ thuật — lấy trực tiếp từ phân rã tác vụ của bộ tính

Bảng dưới là tỷ trọng thời gian làm việc theo từng loại tác vụ, do `atwi_analyzer` ghi ra trong `atwi_result.json` của từng cơ sở. Đây là số của chính phép tính đã sinh ra ATWI, không phải ước lượng lại.

**ACC Hà Nội — Phân khu 4** — tổng tải **80.818 giây** trên sức chứa **113.900 giây × 2 KSVKL = 227.800 giây**, tức ATWI toàn cuộc **35,5 %** (xấp xỉ cột *ATWI TB* 40,4 % ở bảng 2/3. Con số đỉnh 128,6 % là của cửa sổ 5 phút cao nhất, không phải trung bình cả bản ghi):

| Tác vụ | Số lần | Đơn giá (giây) | Tổng (giây) | Tỷ trọng (%) |
|---|---:|---:|---:|---:|
| TRAFFIC_COUNT_MONITOR | 3.835 | 5,0 | 23.602 | 29,2 |
| SURV_SCAN | 3.835 | 4,0 | 18.882 | 23,4 |
| VECTOR_OR_DIRECT | 739 | 12,0 | 10.911 | 13,5 |
| HANDOFF_COORD | 538 | 15,0 | 9.958 | 12,3 |
| ALTITUDE_CHANGE | 612 | 10,0 | 7.565 | 9,4 |
| SPEED_CONTROL | 473 | 8,0 | 4.668 | 5,8 |
| STCA_RESPONSE | 148 | 15,0 | 2.762 | 3,4 |
| CONFLICT_CHECK | 246 | 8,0 | 2.468 | 3,0 |

**ACC Hồ Chí Minh — Phân khu 5** — tổng tải **52.750 giây** trên sức chứa **113.900 giây × 2 KSVKL = 227.800 giây**, tức ATWI toàn cuộc **23,2 %** (xấp xỉ cột *ATWI TB* 30,7 % ở bảng 2/3. Con số đỉnh 90,1 % là của cửa sổ 5 phút cao nhất, không phải trung bình cả bản ghi):

| Tác vụ | Số lần | Đơn giá (giây) | Tổng (giây) | Tỷ trọng (%) |
|---|---:|---:|---:|---:|
| TRAFFIC_COUNT_MONITOR | 3.458 | 5,0 | 20.735 | 39,3 |
| SURV_SCAN | 3.458 | 4,0 | 16.588 | 31,4 |
| HANDOFF_COORD | 371 | 15,0 | 6.657 | 12,6 |
| VECTOR_OR_DIRECT | 260 | 12,0 | 3.677 | 7,0 |
| ALTITUDE_CHANGE | 198 | 10,0 | 2.337 | 4,4 |
| SPEED_CONTROL | 147 | 8,0 | 1.384 | 2,6 |
| STCA_RESPONSE | 47 | 15,0 | 857 | 1,6 |
| CONFLICT_CHECK | 53 | 8,0 | 516 | 1,0 |

**ACC Hồ Chí Minh — Phân khu 3** — tổng tải **48.073 giây** trên sức chứa **113.900 giây × 2 KSVKL = 227.800 giây**, tức ATWI toàn cuộc **21,1 %** (xấp xỉ cột *ATWI TB* 28,8 % ở bảng 2/3. Con số đỉnh 110,9 % là của cửa sổ 5 phút cao nhất, không phải trung bình cả bản ghi):

| Tác vụ | Số lần | Đơn giá (giây) | Tổng (giây) | Tỷ trọng (%) |
|---|---:|---:|---:|---:|
| TRAFFIC_COUNT_MONITOR | 2.462 | 5,0 | 14.281 | 29,7 |
| SURV_SCAN | 2.462 | 4,0 | 11.425 | 23,8 |
| HANDOFF_COORD | 439 | 15,0 | 7.642 | 15,9 |
| ALTITUDE_CHANGE | 445 | 10,0 | 5.177 | 10,8 |
| VECTOR_OR_DIRECT | 346 | 12,0 | 4.835 | 10,1 |
| SPEED_CONTROL | 389 | 8,0 | 3.618 | 7,5 |
| STCA_RESPONSE | 39 | 15,0 | 695 | 1,4 |
| CONFLICT_CHECK | 42 | 8,0 | 400 | 0,8 |

**ACC Hà Nội (toàn ACC)** — tổng tải **219.794 giây** trên sức chứa **113.900 giây × 8 KSVKL = 911.200 giây**, tức ATWI toàn cuộc **24,1 %** (xấp xỉ cột *ATWI TB* 29,2 % ở bảng 2/3. Con số đỉnh 68,1 % là của cửa sổ 5 phút cao nhất, không phải trung bình cả bản ghi):

| Tác vụ | Số lần | Đơn giá (giây) | Tổng (giây) | Tỷ trọng (%) |
|---|---:|---:|---:|---:|
| TRAFFIC_COUNT_MONITOR | 9.722 | 5,0 | 68.970 | 31,4 |
| SURV_SCAN | 9.722 | 4,0 | 55.176 | 25,1 |
| VECTOR_OR_DIRECT | 1.577 | 12,0 | 26.924 | 12,2 |
| ALTITUDE_CHANGE | 1.750 | 10,0 | 24.834 | 11,3 |
| SPEED_CONTROL | 1.453 | 8,0 | 16.457 | 7,5 |
| HANDOFF_COORD | 720 | 15,0 | 15.366 | 7,0 |
| CONFLICT_CHECK | 559 | 8,0 | 6.428 | 2,9 |
| STCA_RESPONSE | 263 | 15,0 | 5.639 | 2,6 |

**Nguyên nhân 1 — tải đến từ *số lượng tàu bay phải theo dõi*, không đến từ số huấn lệnh.** Ở ACC Hà Nội — Phân khu 4, hai tác vụ giám sát thuần tuý (`SURV_SCAN` + `TRAFFIC_COUNT_MONITOR`, tính một lần cho mỗi tàu bay trong mỗi cửa sổ) chiếm **52,6 %** tổng tải, trong khi toàn bộ nhóm phát hiện/giải quyết xung đột chỉ chiếm **6,5 %**. Phân khu này có **24 tàu bay đồng thời** ở thời điểm đỉnh và **27.531 chuyến** trong cả bản ghi.

**Nguyên nhân 2 — hiệp đồng chuyển giao giữa các phân khu.** `HANDOFF_COORD` chiếm **12,3 %** tải của ACC Hà Nội — Phân khu 4, với **538 lần chuyển giao vào cơ sở**. Đây là chi phí trực tiếp của việc chia vùng trời thành nhiều phân khu.

**Cảnh báo quan trọng khi đọc hai bảng trên:** tác vụ `RUNWAY_SEQUENCE` chiếm **0,0 %** tải của ACC Hà Nội — Phân khu 4 — nhưng **phân khu đường dài không sắp xếp đường cất hạ cánh**. Con số này sinh ra từ một quy tắc mặc định trong hàm sản phẩm: cửa sổ nào có tàu bay mà không có huấn lệnh `RUNWAY_SEQUENCE` thì được gán `max(1, 0,2 × số tàu bay)` lần. Nếu bỏ số hạng này, ATWI của phân khu này giảm khoảng **0,0 %** giá trị hiện tại — đỉnh 128,6 % còn khoảng **128,6 %**, vẫn trên ngưỡng 85 %. Kết luận "ACC là nút nghẽn" vì vậy vẫn đứng vững sau khi trừ (xem mục **D.7**), nhưng **con số tuyệt đối thì không**.

### C.3 Vì sao sân bay không phải nút nghẽn

Tải sân bay được tính trong vùng CTR. Trong bản ghi này, tàu bay đồng thời đỉnh ở sân bay bận nhất chỉ là **9 chiếc** (so với **25 chiếc** ở phân khu ACC cao nhất), và các sân lớn được khai báo **6 KSVKL** chia cho 5 vị trí trực (TWR, GCU, APP, hai vị trí hiệp đồng), nên mẫu số lớn.

> ⚠ **Con số sân bay là CẬN DƯỚI, không phải giá trị thật.** Mô hình 15 tác vụ hiện tại **chưa có** tác vụ huấn lệnh cất/hạ cánh và băng qua đường CHC theo từng chuyến; tác vụ **quan sát trực tiếp đường cất hạ cánh** (`RUNWAY_VISUAL_SCAN`, bổ sung 27/12/2026 theo xác nhận của chuyên gia vận hành) đã được khai báo nhưng **chưa có đơn giá nên chưa đóng góp vào con số nào**; và kịch bản **chưa mô phỏng giai đoạn lăn bánh**, nên tải của vị trí TWR và GCU đo được gần bằng không. Điều này được khai báo sẵn trong `atwi_positions.json`. **Không được kết luận "đài chỉ huy nhàn" từ bảng 1.**

---

## D. Giới hạn dữ liệu — điều gì chưa chắc chắn và nó ảnh hưởng tới quyết định nào

**Bốn điều người ký báo cáo cần biết trước khi dùng số liệu này.**

**1. Mô hình chưa được duyệt dùng cho chỉ tiêu, và chưa ai bấm giờ thực tế tại đài.** Mô hình `atwi-model-vietnam-default-draft` mang cờ `approvedForKpi = False`, trạng thái `draft`. **15/15 trọng số tác vụ** đều ở mức bằng chứng `assumed`, nguồn `system_seed` — tức **chưa một tác vụ nào được bấm giờ trên kiểm soát viên Việt Nam**. Hệ quả quản lý: con số phần trăm **dùng để xếp thứ tự ưu tiên xem xét**, không dùng để định biên, không dùng để đánh giá đơn vị hay cá nhân.

**2. Tải của kiểm soát viên hiệp đồng là cận dưới — mô hình mới phủ được 4/33 nhóm nhiệm vụ.** Rà soát tài liệu hướng dẫn khai thác (MANOP) của bốn cơ sở cho thấy **27/33 nhóm nhiệm vụ giao cho vị trí hiệp đồng không có mã tác vụ tương ứng** trong mô hình. **Nhóm thiếu lớn nhất là công tác khai thác hệ thống sắp xếp thứ tự tàu bay đến và đi (AMAN/DMAN)** — MANOP của cả Nội Bài, Tân Sơn Nhất và hai trung tâm đường dài đều giao việc này cho vị trí hiệp đồng, mô hình không có mã nào cho nó. Ngoài ra mã `CROSS_SECTOR_COORD` **đã khai báo đơn giá nhưng bộ tính chưa có luật đếm**, nên đóng góp đúng 0 giây. Hệ quả quản lý: **mọi con số của vị trí hiệp đồng phải đọc là cận dưới** — thực tế cao hơn, không thấp hơn.

**3. Một đơn giá duy nhất đang dùng cho 3 cơ chế chuyển giao khác hẳn nhau.** Tác vụ `HANDOFF_COORD` tính **15,0 giây/lần** cho cả ba: (a) hiệp đồng **thoại** qua hệ thống chuyển mạch thoại VCCS — cụm Tân Sơn Nhất hiện vẫn hoàn toàn bằng thoại; (b) hiệp đồng bằng **băng phi diễn điện tử**, hiệu lực từ 05/05/2024; (c) **điện văn AIDC** giữa hai trung tâm đường dài Hà Nội và Hồ Chí Minh, áp dụng từ 12/7/2022. Chi phí thao tác của ba cơ chế xếp theo mô tả MANOP là (a) > (b) > (c), nhưng **không tài liệu nào cho thời lượng từng cơ chế**. Khoản này chiếm **40,9 %** tải của nhóm vị trí hiệp đồng thuần. Hệ quả quản lý: **cần ba đơn giá riêng; chưa có nguồn để đặt ba con số đó** — hạ đơn giá chung mà chưa lấp 27 nhóm thiếu ở điểm 2 sẽ làm sai lệch xa hơn, không gần hơn.

**4. Nhãn *mức tải* có sai số một bậc; thứ hạng thì không.** Thời điểm kiểm soát viên thực hiện hiệp đồng không có trong dữ liệu. Đo độ nhạy bằng cách dịch toàn bộ sự kiện hiệp đồng sớm 120/180/300 giây: `ATWI_mean` — **cột dùng để xếp hạng** — lệch nhiều nhất **1,21 %**, nhưng `ATWI_max` — **cột dùng để phân mức tải** — lệch tới **25,48 %**, và **8/45 cơ sở đổi mức tải** (nặng nhất 2 bậc). Hệ quả quản lý: **đọc cột *Mức tải* như một nhãn có thể xê dịch một bậc**, còn **thứ hạng theo *ATWI trung bình* thì vững** — đã đặt cảnh báo này ngay dưới Bảng 1 để người đọc thấy tại chỗ.

### D.0 Bảng đầy đủ các khoản chưa chắc chắn

| # | Điều chưa chắc chắn | Ảnh hưởng tới quyết định nào |
|---:|---|---|
| 1 | Mô hình `atwi-model-vietnam-default-draft` phiên bản `0.1-draft`, trạng thái `draft`, `approvedForKpi = False` | **Không dùng số này để đánh giá đơn vị hay cá nhân, không đưa vào báo cáo KPI.** Chỉ dùng để xếp thứ tự ưu tiên xem xét. |
| 2 | **15/15 trọng số tác vụ** ở mức `evidenceLevel: "assumed"`, nguồn `system_seed`, chưa đo thực tế trên kiểm soát viên Việt Nam | Mức tải tuyệt đối (%) **không đáng tin**. So sánh **tương đối** giữa các cơ sở vẫn dùng được vì mọi cơ sở dùng chung một bộ trọng số. Muốn có con số tuyệt đối thì phải đo thời gian thao tác thật. |
| 3 | **1 sân** dùng vòng tròn thay thế 10 NM thay cho đa giác CTR thật | Xếp hạng của 1 sân này **phụ thuộc vào bán kính chọn**. Xem bảng độ nhạy ngay dưới. |
| 4 | Xung đột được **tính từ vết bay bằng hình học CPA**, không phải xung đột do kiểm soát viên ghi nhận. Chuẩn phân cách 5,0 NM / 1.000 ft / tầm nhìn 300 s lấy mặc định của engine (`settings.cfg`), `can_xac_nhan = True` | **Chưa có phép đối chứng recall/precision nào trong kho mã.** Không thể dẫn số độ nhạy / độ chính xác của khâu phát hiện xung đột. Hai tác vụ xung đột chỉ chiếm 6,5 % tải ở phân khu căng nhất, nên sai số ở đây **không lật được** kết luận chính. |
| 5 | Dữ liệu quá cảnh thực chất là **tháng 11/2025**; kho nguồn dừng ở tháng 10/2026, không có tệp quá cảnh 11/2026. Người dùng chốt 25/12/2026 coi như tháng 11/2026 | Lưu lượng quá cảnh năm 2026 có thể khác. Vì quá cảnh chiếm 48,1 % tàu bay ở FIR Hà Nội, **sai số ở đây tác động trực tiếp lên kết luận về ACC Hà Nội**. Đây là rủi ro lớn nhất của báo cáo. |
| 6 | **Mực bay của các chuyến cất/hạ là suy diễn** — nguồn kế hoạch bay tháng 11 không có cột mực bay (đã quét `ROUTE`/`ROUTE_FPL`/`VIA`/`REMARK`, 0 kết quả). Đã kiểm chứng độc lập bằng ADS-B ngày 05/06/2026 (626 chuyến, không tham gia dựng mô hình): **lệch trung vị +50 ft** | Mực bay sai làm tàu bay rơi nhầm phân khu (các phân khu chia theo tầng). Lệch trung vị nhỏ, nhưng độ trải lớn — xem `docs/KICH_BAN_TOAN_QUOC_CHUAN_BI.md` mục 3.4. |
| 7 | Tác vụ `RUNWAY_SEQUENCE` **từng** được gán mặc định cho **mọi** cửa sổ có tàu bay, kể cả phân khu đường dài | **Đã khắc phục 26/12/2026.** Bộ tính nay chỉ gán tác vụ này cho cơ sở có vị trí trực mang mã đó (đài sân bay có, phân khu ACC không). Đối chứng trên lần chạy này: ACC Hà Nội — Phân khu 4 có 0 lần, chiếm 0,0 % tải. Số liệu các bản trước 26/12 **không so trực tiếp được**. |
| 8 | Huấn lệnh HDG/ALT/SPD **suy từ biến đổi quỹ đạo**, không phải huấn lệnh đã xác nhận (`do_duoc + proxy_quy_dao`) | Số huấn lệnh có thể cao hơn thực tế. Chạy lại với `--khong-suy-dien-lenh` để lấy cận dưới. |
| 9 | Đa giác phân khu ACC lấy từ **bộ dữ liệu vùng trời chính thức ngày 21/12/2026** | **Đã khắc phục.** Bản trước phải mượn đa giác từ KMZ tháng 4/2026 tự gắn nhãn *Decision-support / Non-operational*. Đối chiếu dấu vân tay hình học cho thấy hai đa giác trùng khớp, nên số liệu bản trước vẫn đứng vững; điểm khác là nay đã có nguồn chính thức để viện dẫn. |
| 10 | Phép **kẹp 150 %** đã được gỡ bỏ | **Đã khắc phục.** Trước đây mọi giá trị ATWI bị kẹp ở 150 %, làm một phân khu 151 % và một phân khu 206 % hiện ra y hệt nhau. Nay báo cáo dùng **giá trị thật, không kẹp trần** — đọc theo nghĩa *nhu cầu / năng lực* thì chỉ số không có trần. Số liệu các bản trước **không so trực tiếp được** với bản này ở những cơ sở từng chạm trần. |
| 11 | **Bản báo cáo trước xếp hạng cơ sở theo `ATWI_max`** — tức xếp theo **sự kiện đơn lẻ** | **Đã khắc phục ở bản này.** Hậu quả của cách xếp cũ: **Liên Khương đứng trên Đà Nẵng và Phú Quốc**, trong khi Liên Khương chỉ có 1126 tàu bay cả ngày so với 7421 của Đà Nẵng và 4240 của Phú Quốc. Hai nguyên nhân chồng nhau: (a) sức chứa một cửa sổ 5 phút ở nhóm biên chế nhỏ nhất (02 KSVKL) chỉ là 600 giây công nên **một tàu bay duy nhất** đẩy đỉnh lên hàng chục phần trăm — Van Don Intl (VVVD) có tỷ lệ đỉnh/trung bình **236×** với 45 tàu bay cả ngày; (b) **mẫu số tỷ lệ thuận với biên chế** — nhóm 06 KSVKL so với nhóm 02 KSVKL chênh 3,0 lần, nên phần trăm của hai nhóm không so trực tiếp được. Bản này xếp theo `ATWI_mean` (chính) và `ATWI_p95` (phụ), **tách bảng theo biên chế**, và thêm cột **tải tuyệt đối (giờ công)** là đại lượng duy nhất so sánh được giữa các cơ sở khác biên chế. Dữ liệu số tàu bay của bản trước **đúng** — lỗi nằm ở chỉ số, không ở dữ liệu. |
| 12 | **ĐÍNH CHÍNH — công tác giám sát tính theo từng tàu bay là ĐÚNG bản chất khai thác** (`SURV_SCAN` 4,0 giây + `TRAFFIC_COUNT_MONITOR` 5,0 giây = **9,0 giây công cho mỗi tàu bay trong mỗi cửa sổ 5 phút**) | **Đây là đính chính so với mọi bản trước ngày 27/12/2026.** Các bản trước liệt kê khoản này là *khiếm khuyết chưa sửa*, lập luận rằng quét màn hình là hoạt động song song nên không được nhân với số mục tiêu. **Khẳng định đó sai và nay được rút lại.** Chuyên gia vận hành xác nhận 27/12/2026: với **mỗi** tàu bay thì KSVKL phải nhìn màn hình (APP, ACC); riêng TWR thì ngoài màn hình giám sát còn **phải nhìn đường cất hạ cánh**. Mô hình **không** bị thổi phồng ở khoản này. Hệ quả ngược lại: **tải của đài chỉ huy đang bị tính THIẾU** — mã `RUNWAY_VISUAL_SCAN` đã được bổ sung 27/12/2026 nhưng **chưa có đơn giá** (đã khai báo, đơn giá 0,0 giây — chưa đóng góp vào con số nào), nên mọi số liệu TWR vẫn là **cận dưới**. |
| 13 | **Tải của vị trí kiểm soát viên hiệp đồng (PLC) là CẬN DƯỚI** — quỹ đạo chỉ suy được hiệp đồng **gắn với sự kiện lưu lượng** | Đo trên 11 vị trí `*-plc` của các phân khu ACC (bảng đầy đủ cho mọi cơ sở nằm trong tài liệu độ nhạy dẫn ở cuối khoản này): phần hiệp đồng chiếm **trung vị 34,9 %** (thấp nhất 22,6 %, cao nhất 65,5 %, gộp chung 35,2 %) tải của vị trí đó, và **toàn bộ** phần ấy là `HANDOFF_COORD` — chuyển giao tàu bay. Năm loại hiệp đồng còn lại **bằng 0 vì không có nguồn**: thời tiết, mở/đóng vùng trời quân sự, kỹ thuật, quản lý luồng (ATFM), và **cuộc gọi ĐẾN từ đơn vị khác** (quỹ đạo chỉ thấy tàu bay trong vùng của mình). Riêng `CROSS_SECTOR_COORD` đã khai báo đơn giá 18,0 giây/lần và có trong bộ mã của mọi vị trí PLC, nhưng `atwi_analyzer.py` **chưa có luật suy ra số lần** nên đếm được 0 lần — đó là **ô trống đã khai báo**, không phải phép đo bằng 0. Hệ quả: không quy được thiếu hụt này thành một hệ số, vì chưa có nguồn nào cho biết tỷ lệ giữa hiệp đồng gắn lưu lượng và hiệp đồng không gắn lưu lượng tại Việt Nam. **Thời điểm** hiệp đồng cũng không có trong dữ liệu; độ nhạy theo giả thiết thời điểm đã được đo riêng — xem `docs/DO_NHAY_THOI_DIEM_HIEP_DONG.md`. |

### D.3 Độ nhạy theo bán kính vòng tròn thay thế

Hai phương án: **10 NM** (dùng trong báo cáo) và **16,2 NM**.

| Sân bay | ATWI đỉnh ở bán kính chính (%) | ATWI đỉnh ở bán kính độ nhạy (%) | Chênh (điểm %) |
|---|---:|---:|---:|
| Dien Bien (VVDB) | 10,2 | 10,2 | **0,0** |

Trường hợp nhạy nhất là Dien Bien (VVDB): chênh **0,0 điểm phần trăm** giữa hai bán kính. Ngay ở phương án bán kính lớn hơn, không sân nào vượt ngưỡng 85 %, nên **kết luận "sân bay không phải nút nghẽn" không bị lật bởi lựa chọn bán kính**.

### D.7 Kết luận nào vững, kết luận nào không

| Kết luận | Mức vững |
|---|---|
| Nút nghẽn nằm ở ACC chứ không ở sân bay | **Vững.** Chênh lệch 3,2 lần về tải thường xuyên (ATWI trung bình), lớn hơn mọi biên độ sai số đã liệt kê cộng lại. |
| ACC Hà Nội căng hơn ACC Hồ Chí Minh trên biên chế nhỏ hơn | **Khá vững.** Dựa trên tỷ trọng quá cảnh đo được, không phải trọng số giả định. |
| Thứ tự ưu tiên giữa các phân khu trong cùng một ACC | **Yếu.** Phụ thuộc ranh giới phân khu lấy từ KMZ phi khai thác. |
| Giá trị ATWI tuyệt đối (ví dụ "128,6 %") | **Chưa dùng làm căn cứ định biên.** Không phải vì vượt 100 % — đọc theo nghĩa *nhu cầu / năng lực* thì chỉ số không có trần và phần vượt chính là thiếu hụt nhân lực đo được. Lý do còn lại là **bằng chứng của bộ trọng số**: 15/15 đơn giá vẫn ở mức giả định (khoản 2). Số hạng `RUNWAY_SEQUENCE` gán mặc định đã khắc phục (khoản 7), và khẳng định về cách tính giám sát đã được rút lại (khoản 12). |
| Sân bay nào cũng dưới ngưỡng | **Chỉ đúng cho tải đường dài/tiếp cận.** Tải đài chỉ huy là **cận dưới**: chưa có đơn giá cho công tác nhìn đường cất hạ cánh, và chưa mô phỏng giai đoạn lăn bánh. |
| Thứ hạng giữa các cơ sở khác biên chế | **Chỉ so được bằng cột tải tuyệt đối.** ATWI là tỷ lệ trên sức chứa riêng của từng cơ sở; mẫu số chênh 5 lần giữa cơ sở 5 KSVKL và cơ sở 1 KSVKL nên hai nhóm phải xếp riêng — xem **Bảng 1**. |
| Tải của vị trí hiệp đồng (PLC) | **Cận dưới.** Chỉ đo được hiệp đồng gắn lưu lượng; thời tiết, quân sự, kỹ thuật, ATFM và cuộc gọi đến từ đơn vị khác đều bằng 0 vì không có nguồn — khoản 13. |
| Xếp hạng theo `ATWI_mean` trước giả thiết thời điểm hiệp đồng | **Vững.** Đo riêng ngày 27/12/2026 trên cùng vết bay này, dịch toàn bộ sự kiện hiệp đồng sớm 120/180/300 giây: `ATWI_mean` lệch nhiều nhất 1,21 %, tải tuyệt đối 0,36 %, top 5 và top 10 giữ nguyên cả thứ tự lẫn thành phần. |
| Xếp hạng theo `ATWI_p95` và mức tải trước cùng giả thiết đó | **Kém vững.** Cùng phép đo 27/12/2026: `ATWI_p95` lệch trung vị 4,67 % (lớn nhất 20,85 %), `ATWI_max` lệch trung vị 11,83 %, và 8/45 cơ sở đổi mức tải — nặng nhất là **ACC Hồ Chí Minh phân khu 2 nhảy 2 bậc** (*Nguy cấp* → *Cần theo dõi*). Cột mức tải được phân từ `ATWI_max` nên nó thừa hưởng trọn độ nhạy của chỉ số đó. Bảng đầy đủ và cách tái lập: `docs/DO_NHAY_THOI_DIEM_HIEP_DONG.md`. |

---

## Biểu đồ

### Xếp hạng ATWI theo cơ sở (xếp theo ATWI trung bình), tách nhóm ACC và nhóm sân bay

![Xếp hạng ATWI theo cơ sở (xếp theo ATWI trung bình), tách nhóm ACC và nhóm sân bay](hinh/atwi_thang11/01_xep_hang_atwi.png)

*Thanh màu là **ATWI trung bình** — đại lượng dùng để xếp hạng; dấu nhọn là ATWI đỉnh, vẽ kèm để thấy biên độ nhưng **không** dùng sắp thứ tự. Hai nhóm phải vẽ trên hai thang riêng: phân khu ACC cao nhất (40,4 %) gấp 3,2 lần sân bay cao nhất (12,8 %) — vẽ chung một thang thì toàn bộ 23 sân bay dẹt thành một vạch.*

### Nhiệt đồ cơ sở × 24 giờ (nhãn cả giờ UTC và giờ Việt Nam)

![Nhiệt đồ cơ sở × 24 giờ (nhãn cả giờ UTC và giờ Việt Nam)](hinh/atwi_thang11/02_nhiet_do_co_so_gio.png)

*Biểu đồ dùng cho bố trí ca trực: mảng đỏ tập trung ở nửa trên (các phân khu ACC) và trong khung 10–12h, 14–15h, 16–18h, 19–20h giờ Việt Nam; toàn bộ nửa dưới (sân bay) gần như xanh suốt 24 giờ.*

### Diễn biến ATWI trong ngày — các cơ sở có tải thường xuyên cao nhất (chọn theo ATWI trung bình)

![Diễn biến ATWI trong ngày — các cơ sở có tải thường xuyên cao nhất (chọn theo ATWI trung bình)](hinh/atwi_thang11/03_dien_bien_trong_ngay.png)

*Tải không phải một đỉnh duy nhất mà là chuỗi đỉnh nhọn nối nhau suốt từ sáng tới khuya giờ Việt Nam; vùng xám bên phải là đuôi kịch bản sau mốc 24 giờ, tải thấp, không dùng để kết luận.*

### ACC Hà Nội và ACC Hồ Chí Minh theo phân khu, kèm số KSVKL

![ACC Hà Nội và ACC Hồ Chí Minh theo phân khu, kèm số KSVKL](hinh/atwi_thang11/04_so_sanh_acc_phan_khu.png)

*Cả 4 phân khu Hà Nội đều vượt ngưỡng 85 % với cùng 2 KSVKL mỗi phân khu, trong khi Hồ Chí Minh có phân khu còn dưới ngưỡng; cột bên phải cho thấy nguyên nhân cơ cấu — tỷ trọng quá cảnh của Hà Nội cao hơn hẳn.*

### Phân bố mức tải theo số cửa sổ 5 phút

![Phân bố mức tải theo số cửa sổ 5 phút](hinh/atwi_thang11/05_phan_bo_muc_tai.png)

*Cho biết mỗi cơ sở ở mỗi mức tải trong bao nhiêu phần trăm thời gian — phân biệt cơ sở thỉnh thoảng chạm đỉnh với cơ sở thường xuyên nặng.*

### Diễn biến ATWI đỉnh theo từng ngày — 30 ngày, các cơ sở bận nhất

![Diễn biến ATWI đỉnh theo từng ngày — 30 ngày, các cơ sở bận nhất](hinh/atwi_thang11/06_dien_bien_nhieu_ngay.png)

*Biểu đồ trả lời câu hỏi *đỉnh có lặp lại không*: một cơ sở có đường gần như phẳng trên ngưỡng là vấn đề cơ cấu, còn một cơ sở chỉ nhô lên một hai ngày là sự kiện đơn lẻ. Ba đường kẻ ngang là ba ngưỡng phân mức. Số liệu từng điểm nằm trong `docs/hinh/atwi_thang11/bieu_do_so_lieu.json`, khoá `h6_dien_bien_nhieu_ngay`.*

> Toàn bộ con số đã vẽ trên 5 biểu đồ được ghi lại trong `docs/hinh/atwi_thang11/bieu_do_so_lieu.json` để trích dẫn lại mà không phải gõ tay.

---

## E. Phụ lục kỹ thuật

### E.1 Công thức

```
ATWI(cửa sổ) = Σ(số lần tác vụ × đơn giá giây × hệ số địa phương hoá)
               ────────────────────────────────────────────────────── × 100
                     300 giây × số KSVKL của cơ sở

kẹp trong khoảng [0 ; 150] %
```

- Hàm được gọi: `WebATM.server.atwi_analyzer.analyze_recording_atwi`
- Phân mức: `WebATM.server.atwi_api.get_atwi_band` — báo cáo và biểu đồ **gọi chính hàm sản phẩm**, không chép lại công thức.
- Ngưỡng đọc từ kết quả chạy, **không lấy mặc định của hàm** (mặc định `highMax = 90`, mô hình đang dùng `highMax = 85` — lấy sai thì mọi phân mức lệch một bậc).

### E.2 Tham số chạy

| Tham số | Giá trị |
|---|---|
| `cua_so_giay` | 300.0 |
| `nguon_ctr` | chinh |
| `uu_tien` | ctr |
| `cat_nm` | 8.0 |
| `ban_kinh_thay_the_nm` | 10.0 |
| `ban_kinh_do_nhay_nm` | 16.2 |
| `tran_thay_the_ft` | 7053.8 |
| `nguong_leo_ha_fpm` | 300.0 |
| `tai_kich_hoat_s` | 300.0 |
| `nguong_doi_huong_deg` | 15.0 |
| `nguong_doi_cao_ft` | 500.0 |
| `nguong_doi_toc_kt` | 15.0 |
| `hiep_dong_truoc_s` | 0.0 |
| `khong_suy_dien_lenh` | False |
| `khong_phat_hien_tiem_can` | False |
| `khong_gan_tma` | False |
| `bo_vung_troi` | 20261221 |
| `tep_ctr_tma` | FTS Server/data/vungtroi_20261221/ctr_tma_chuan.geojson |
| `tep_phan_khu_acc` | FTS Server/data/acc_sectors_unified_20261221.geojson |
| Mô hình | `atwi-model-vietnam-default-draft` v0.1-draft |
| `atcoOnPosition` | 1 |
| `availableSecondsPerAtcoPerHour` | 3600 |

### E.3 Mười bốn tác vụ và đơn giá

| Mã | Tên | Nhóm | Đơn giá (giây) | Mức bằng chứng | Nguồn |
|---|---|---|---:|---|---|
| `SURV_SCAN` | Surveillance scan | surveillance | 4,0 | `assumed` | `system_seed` |
| `TRAFFIC_COUNT_MONITOR` | Traffic count monitoring | surveillance | 5,0 | `assumed` | `system_seed` |
| `CONFLICT_CHECK` | Conflict check | conflict_monitoring | 8,0 | `assumed` | `system_seed` |
| `STCA_RESPONSE` | STCA response assessment | conflict_monitoring | 15,0 | `assumed` | `system_seed` |
| `VECTOR_OR_DIRECT` | Vector or direct routing instruction | communication | 12,0 | `assumed` | `system_seed` |
| `ALTITUDE_CHANGE` | Altitude change instruction | communication | 10,0 | `assumed` | `system_seed` |
| `SPEED_CONTROL` | Speed control instruction | communication | 8,0 | `assumed` | `system_seed` |
| `HANDOFF_COORD` | Handoff coordination | coordination | 15,0 | `assumed` | `system_seed` |
| `CROSS_SECTOR_COORD` | Cross-sector coordination | coordination | 18,0 | `assumed` | `system_seed` |
| `RUNWAY_SEQUENCE` | Runway sequencing decision | planning | 18,0 | `assumed` | `system_seed` |
| `WEATHER_DEVIATION` | Weather deviation handling | weather | 20,0 | `assumed` | `system_seed` |
| `MILITARY_COORD` | Military coordination | military_sua | 20,0 | `assumed` | `system_seed` |
| `SYSTEM_DEGRADED` | Degraded system handling | system | 25,0 | `assumed` | `system_seed` |
| `AIRPORT_SURFACE_FEEDBACK` | Airport surface feedback handling | airport_surface | 16,0 | `assumed` | `system_seed` |
| `RUNWAY_VISUAL_SCAN` | Runway visual scan | surveillance | 0,0 | `assumed` | `expert_confirmation_20261227` |

> `CROSS_SECTOR_COORD` có định nghĩa trong `atwi_task_index.json` nhưng **luôn bằng 0** vì bộ đếm cửa sổ của hàm sản phẩm không sinh mã này (`atwi_analyzer.py:327`).

### E.4 Bất biến số mẫu — kiểm tra không mất mẫu

| Hạng mục | Số mẫu |
|---|---:|
| `tong_mau_dau_vao` | 784.981 |
| `tong_mau_da_gan_cho_don_vi_la` | 700.186 |
| `mau_bi_cat_8nm` | 0 |
| `mau_phan_khu_tiep_can_thieu_moc_cat` | 0 |
| `mau_ngoai_moi_co_so` | 84.795 |
| `mau_thuoc_CTR_khong_co_vi_tri_truc` | 0 |
| `mau_vung_CTR` | 45.914 |
| `mau_vung_TMA` | 74.541 |
| `mau_vung_phan_khu_ACC` | 579.731 |
| `dat` | ĐẠT |

### E.6 Cảnh báo do chính bộ tính phát ra

1. Mo hinh 'atwi-model-vietnam-default-draft' CHUA duoc duyet dung cho KPI (approvedForKpi=False, status=draft). Con so chi dung de ho tro quyet dinh.

2. 1 san dung VONG TRON THAY THE 10 NM thay cho da giac CTR that (VVDB), tran 7054 ft. can_xac_nhan=true — xep hang tai cua cac san nay PHU THUOC vao ban kinh, xem atwi_do_nhay_ban_kinh_ctr.csv.

3. Xung dot duoc TINH TU VET BAY bang hinh hoc CPA cua WebATM/training/conflict.py (ban chuyen the statebased.py cua engine), KHONG phai xung dot do kiem soat vien ghi nhan. Chuan phan cach: 5.0 NM / 1000 ft / tam nhin 300 s, nguon 'D:\Coding\Dự án FTS\WebFTS v4\FTS Server\settings.cfg', can_xac_nhan=True. Bo buoc nay thi CONFLICT_CHECK va STCA_RESPONSE (hai tac vu nang nhat: 8,0 s va 15,0 s) deu bang 0 ma con so ATWI van ra.

4. 1 da giac vung tiep can bi BO QUA vi khong gan duoc 1-1 ve mot co so: TMA TSN (VVTS da co vung tiep can 'TMA TSN 16500FT' — chi giu da giac dau tien)

5. VVCI: dai do cao cua 'TMA CÁT BI' can_xac_nhan=true — nguồn không ghi giá trị cao độ; nguồn không ghi giá trị cao độ; nguồn vẽ vùng này bằng <LineString> chứ không phải <Polygon>; vòng hở 0.064 NM (~119 m) trên vùng bán kính 39.0 NM — đã nối điểm cuối về điểm đầu, KHÔNG nội suy đỉnh nào; cần xác nhận; có 2 ARP bên trong (['VVCI', 'VVVD']), trong đó 2 có vị trí trực (['VVCI', 'VVVD']) — chưa giải được 1-1; KHÔNG nguồn nào ghi trần cho vùng này; đang dùng TRUNG VỊ trần của 6 vùng TMA có dữ liệu trong cùng nguồn = 15500 ft (dải 9022-16500 ft). Đây là giá trị THAY THẾ, không phải trần thật — đổi bằng `--tran-thieu none`. Dang dung san None ft / tran 15500.0 ft.

6. VVCI: da giac 'TMA CÁT BI' phu 2 san bay (VVCI, VVVD) nhung chi VVCI co vi tri APP trong atwi_positions.json — TOAN BO tai trong da giac nay duoc tinh cho VVCI-APP, ke ca luu luong cua VVVD.

7. VVCR: dai do cao cua 'TMA CAM RANH' can_xac_nhan=true — nguồn không ghi giá trị cao độ; nguồn không ghi giá trị cao độ; KMZ 21/12/2026 bỏ trống giới hạn cao; đang MƯỢN sàn 1500 ft và trần 15500 ft của vùng 'Cam Ranh - TMA (APP) (450-750 m (1500-2500 ft) - FL155)' trong nguồn AIP cũ — hình học hai bên trùng khít (IoU 100.00 %) nên chắc chắn cùng một vùng, nhưng giá trị là của nguồn CŨ. Dang dung san 1500.0 ft / tran 15500.0 ft.

8. VVDN: dai do cao cua 'TMA ĐÀ NẴNG' can_xac_nhan=true — nguồn TỰ MÂU THUẪN: tên placemark là 'TMA ĐÀ NẴNG' (loại TMA) nhưng thuộc tính Name_Txt ghi 'CTR ĐÀ NẴNG' (loại CTR); Đà Nẵng là điểm hai nguồn MÂU THUẪN: KMZ 21/12/2026 gọi hình 32.5 NM này là 'TMA ĐÀ NẴNG' (loại TMA), nguồn AIP cũ gọi nó là loại CTR. Đang theo nguồn KMZ mới (`--danang kmz`); đổi bằng `--danang aip`. Dang dung san 0.0 ft / tran 9022.3 ft.

9. VVPQ: dai do cao cua 'TMA PHÚ QUỐC' can_xac_nhan=true — nguồn TỰ MÂU THUẪN: tên placemark là 'Style3' (loại KHAC) nhưng thuộc tính Name_Txt ghi 'TMA PHÚ QUỐC' (loại TMA); tên placemark 'Style3' không cho biết loại vùng; đang dùng thuộc tính Name_Txt = 'TMA PHÚ QUỐC'; nguồn vẽ vùng này bằng <LineString> chứ không phải <Polygon>; vòng kín sẵn (điểm đầu trùng điểm cuối) nên khép lại thành đa giác — KHÔNG nội suy thêm đỉnh nào. Dang dung san 1500.0 ft / tran 15500.0 ft.

10. VVTS: dai do cao cua 'TMA TSN 16500FT' can_xac_nhan=true — nguồn không ghi giá trị cao độ; nguồn không ghi giá trị cao độ; trần 16500 ft đọc TỪ TÊN vùng ('TMA TSN 16500FT') vì trường DistVertUpper_Val bỏ trống — tên không phải trường dữ liệu có lược đồ, cần xác nhận; KMZ 21/12/2026 bỏ trống giới hạn cao; đang MƯỢN sàn 1500 ft của vùng 'TSN - Long Thành - TMA (457 m (1500 ft) - FL165)' trong nguồn AIP cũ — hình học hai bên trùng khít (IoU 100.00 %) nên chắc chắn cùng một vùng, nhưng giá trị là của nguồn CŨ. Dang dung san 1500.0 ft / tran 16500.0 ft.

11. VVTS: da giac 'TMA TSN 16500FT' phu 2 san bay (VVLT, VVTS) nhung chi VVTS co vi tri APP trong atwi_positions.json — TOAN BO tai trong da giac nay duoc tinh cho VVTS-APP, ke ca luu luong cua VVLT.

12. Diem chuyen giao 8 NM cua VVCI lay moc tu DIEM QUY CHIEU SAN BAY chu khong phai them duong CHC — khong co tep FTS Server/data/runway_geometry/<ICAO>.json da xac thuc cho cac san nay. Sai lech toi da ~1 NM. Phan chia hai ben diem chuyen giao: VVCI: ngoai 8 NM -> VVCI-APP (vung tiep can 'TMA CÁT BI' tru hinh tron 8 NM); trong 8 NM -> VVCI-TWR.

13. Da xoa 6 ban ghi do chinh cong cu nay sinh o lan chay truoc (giu --giu-ban-ghi-cu de khong xoa).

### E.7 Hành vi hàm sản phẩm cần biết

1. atwi_analyzer.py:349 — cua so nao co tau bay ma KHONG co lenh RUNWAY_SEQUENCE thi duoc gan mac dinh max(1, 0.2 x so_tau_bay). Voi phan khu ACC duong dai day la tac vu KHONG co that (khong ai sap xep duong CHC o FL350) nhung tep nay KHONG sua ma san pham.

2. atwi_analyzer.py:344 — STCA_RESPONSE = 0 ma co xung dot thi duoc gan max(1, 0.5 x so_xung_dot).

3. atwi_analyzer.py:417 — moi con so ATWI bi kep o 150 %. Cot ATWI_*_chua_kep la con so truoc khi kep.

4. atwi_analyzer.py:288 — bo vi tri truc duoc loc theo MA ICAO, nen ban ghi cua mot phan khu ACC van cham diem cho ca 8/14 vi tri cua ACC do. Chi cac vi tri trong truong `vi_tri_truc` o day moi thuoc dung co so.

5. atwi_analyzer.py:327 — window_counts KHONG co CROSS_SECTOR_COORD, nen tac vu nay luon = 0 du atwi_task_index.json co dinh nghia no.

### E.8 Tệp nguồn

| Tệp | Nội dung |
|---|---|
| `results/atwi_thang11/atwi_summary_all_units.csv` | 54 cơ sở — ATWI trung bình / p95 / đỉnh, giờ đỉnh, mức tải (cột đầu có BOM, đọc bằng `utf-8-sig`) |
| `results/atwi_thang11/atwi_timeseries_by_unit.csv` | chuỗi ATWI theo cửa sổ 300 giây |
| `results/atwi_thang11/atwi_chi_so_thanh_phan.json` | chỉ số thành phần, tham số, cảnh báo, bất biến số mẫu |
| `results/atwi_thang11/atwi_do_nhay_ban_kinh_ctr.csv` | độ nhạy theo bán kính vòng tròn thay thế |
| `results/atwi_thang11/scenario_quality_audit.json` | kiểm định chất lượng kịch bản, độc lập với bộ sinh |
| `docs/hinh/atwi_thang11/bieu_do_so_lieu.json` | toàn bộ con số đã vẽ trên biểu đồ |
| `FTS Server/tools/tinh_atwi_moi_co_so.py` | bộ tính ATWI |
| `FTS Server/tools/ve_bieu_do_atwi_thang11.py` | bộ vẽ biểu đồ |
| `FTS Server/tools/bao_cao_atwi_thang11.py` | bộ sinh báo cáo này |

> ATWI la chi so ho tro quyet dinh cho mo phong. Khong phai cong cu khai thac, khong phai phe chuan an toan, khong dung de danh gia nang luc tung kiem soat vien.

