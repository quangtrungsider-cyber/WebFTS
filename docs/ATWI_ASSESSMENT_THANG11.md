# Đánh giá tải công việc kiểm soát viên không lưu (ATWI) — ngày cao điểm 29/11/2026

> **Tài liệu hỗ trợ quyết định. Không phải số liệu KPI.** Mô hình `atwi-model-vietnam-default-draft` đang ở trạng thái `draft`, `approvedForKpi = False`. Xem mục **D**.

*Sinh tự động bởi `FTS Server/tools/bao_cao_atwi_thang11.py` lúc 2026-12-26 14:59 UTC. Mọi con số trong tài liệu này do script tính trực tiếp từ kết quả chạy mô phỏng, không gõ tay.*

---

## A. Tóm tắt điều hành

### Phạm vi và độ tin cậy — đọc trước khi dùng số

| Hạng mục | Nội dung |
|---|---|
| Phạm vi | **Một ngày cao điểm duy nhất: 29/11/2026**. Không phải trung bình tháng 11/2026. |
| 29 ngày còn lại | **Chưa chạy.** Kịch bản đã sinh đủ 30 ngày (`FTS Server/data/kich_ban_toan_quoc_2026112*.json`), nhưng mới chạy mô phỏng và tính ATWI cho ngày này. |
| Cơ sở đánh giá | 21 sân bay + 2 ACC (toàn trung tâm) + 11 phân khu ACC = **44 cơ sở**. |
| Dữ liệu gốc | Vết bay mô phỏng `FTS Server/scenario/thang11_atwi/TOANQUOC-PEAK-20261129.track.json` — **2.844 chuyến**, 823.649 mẫu vị trí. |
| Độ dài bản ghi | 32,1 giờ (29/11 00:04Z → 30/11 08:09Z), 386 cửa sổ 5 phút mỗi cơ sở. Trong đó **98 cửa sổ nằm sau mốc 24 giờ** — đuôi kịch bản do các chuyến khởi tạo muộn, tải rất thấp. |
| Ngưỡng phân mức | Bình thường < 60 % · Cần theo dõi < 75 % · Tải cao < 85 % · Nguy cấp ≥ 85 % (đọc từ `mo_hinh_ATWI.thresholds`). |
| Mức tin cậy | **Trung bình–thấp.** Toàn bộ 14 trọng số tác vụ ở mức `evidenceLevel: "assumed"`, chưa đo thực tế. Dùng để **so sánh tương đối giữa các cơ sở và các khung giờ**, không dùng làm con số tuyệt đối. |

### Năm phát hiện chính

**1. Nút nghẽn nằm ở kiểm soát đường dài, không nằm ở sân bay.** Phân khu căng nhất là **ACC Hà Nội — Phân khu 4** với ATWI trung bình **36,6 %** (p95 84,5 %, đỉnh 126,7 %), trong khi sân bay căng nhất — Tân Sơn Nhất (VVTS) — chỉ đạt **16,3 %** trung bình (p95 37,4 %, đỉnh 57,2 %), tức chênh **2,2 lần** về tải thường xuyên. Chỉ 1/21 sân bay chạm tới ngưỡng đầu tiên (60 %) **ở cột đỉnh**.

**2. 4/11 phân khu ACC chạm mức *Nguy cấp*.** Danh sách theo ATWI đỉnh giảm dần: ACC Hà Nội — Phân khu 4 126,7 %; ACC Hồ Chí Minh — Phân khu 3 85,6 %; ACC Hồ Chí Minh — Phân khu 2 89,3 %; ACC Hà Nội — Phân khu 2 86,5 %.

**3. 2/4 phân khu ACC Hà Nội ở mức *Nguy cấp* (tỷ lệ 2/4), so với 2/7 ở ACC Hồ Chí Minh.** ACC Hà Nội (toàn trung tâm) đạt ATWI đỉnh **60,6 %** với **8 KSVKL**, so với ACC Hồ Chí Minh **37,9 %** với **14 KSVKL** — tức Hà Nội gánh tải cao hơn trên biên chế nhỏ hơn.

**4. Nguyên nhân cơ cấu: ACC Hà Nội là vùng trời quá cảnh.** **46,2 %** tàu bay qua FIR Hà Nội là quá cảnh (không cất/hạ tại sân bay Việt Nam), so với **29,9 %** ở FIR Hồ Chí Minh. Tàu bay quá cảnh không làm tăng tải sân bay nhưng chiếm trọn tải phân khu đường dài.

**5. Quá tải tập trung vào ban ngày giờ Việt Nam.** Các khung giờ có nhiều phân khu vượt ngưỡng 85 % nhất: **17–18 giờ** (3/4 phân khu), **11–12 giờ** (1/4 phân khu), **13–14 giờ** (1/4 phân khu), **14–15 giờ** (1/4 phân khu), **16–17 giờ** (1/4 phân khu), **18–19 giờ** (1/4 phân khu).

### Khuyến nghị hành động

| Ưu tiên | Cơ sở | Khung giờ Việt Nam **có ít nhất một cửa sổ 5 phút ≥ 85 %** | Tỷ lệ thời gian ≥ 85 % | Hiện trạng | Đề xuất |
|---|---|---|---:|---|---|
| 1 | **ACC Hà Nội — Phân khu 4** | 11–12h, 13–15h, 16–19h, 20–22h — 8 giờ | 5,2 % | 2 KSVKL · ATWI đỉnh 126,7 % · trung bình 36,6 % | Xem xét tăng cường vị trí trực trong khung giờ nêu bên trái |
| 2 | **ACC Hồ Chí Minh — Phân khu 3** | 17–18h — 1 giờ | 0,3 % | 2 KSVKL · ATWI đỉnh 85,6 % · trung bình 23,8 % | Xem xét tăng cường vị trí trực trong khung giờ nêu bên trái |
| 3 | **ACC Hồ Chí Minh — Phân khu 2** | 17–18h — 1 giờ | 0,3 % | 2 KSVKL · ATWI đỉnh 89,3 % · trung bình 23,4 % | Xem xét tăng cường vị trí trực trong khung giờ nêu bên trái |
| 4 | **ACC Hà Nội — Phân khu 2** | 19–20h — 1 giờ | 0,3 % | 2 KSVKL · ATWI đỉnh 86,5 % · trung bình 20,9 % | Xem xét tăng cường vị trí trực trong khung giờ nêu bên trái |

> **Cách đọc cột khung giờ:** một giờ được liệt kê khi **ít nhất một cửa sổ 5 phút** trong giờ đó vượt ngưỡng 85 % — **không** có nghĩa là quá tải suốt cả giờ. Cột *Tỷ lệ thời gian* cho biết thực tế bao nhiêu phần trăm số cửa sổ 5 phút của cả bản ghi vượt ngưỡng. Hai con số phải đọc cùng nhau.

- **Không đề xuất tăng người cho bất kỳ sân bay nào.** Quy theo p95, sân có nhu cầu lớn nhất là Tân Sơn Nhất (VVTS): 2,24 vị trí trên biên chế hiện có 06 KSVKL — **chưa có sân nào vượt biên chế**. Xem lưu ý về đo tải đài chỉ huy ở mục **D**.
- **Cân nhắc tái phân bổ giữa hai trung tâm trước khi tăng biên chế.** ACC Hà Nội 8 KSVKL cho 4 phân khu (2,0 người/phân khu) so với ACC Hồ Chí Minh 14 KSVKL cho 7 phân khu (2,0 người/phân khu).
- **Chạy nốt 29 ngày còn lại trước khi ra quyết định biên chế.** Một ngày cao điểm cho biết *đỉnh*, không cho biết *tần suất lặp lại của đỉnh* — mà biên chế phải căn theo tần suất.

---

## B. Ba bảng số liệu

### Bảng 1 — Xếp hạng 21 sân bay theo ATWI trung bình

> **Vì sao không xếp theo ATWI đỉnh.** Bản báo cáo trước xếp theo cột đỉnh và cho ra kết quả vô lý: **Liên Khương đứng trên Đà Nẵng và Phú Quốc** — trong khi Liên Khương có 46 tàu bay cả ngày còn Đà Nẵng 263 và Phú Quốc 150. Nguyên nhân: sức chứa một cửa sổ 5 phút ở nhóm biên chế nhỏ nhất (02 KSVKL) chỉ là 600 giây công, nên **một tàu bay duy nhất** đã đẩy đỉnh lên hàng chục phần trăm. Đỉnh là **sự kiện đơn lẻ**, không phải tải thường xuyên. Bảng này xếp theo **ATWI trung bình** (chính) và **p95** (phụ); cột đỉnh vẫn giữ vì là thông tin khai thác thật, nhưng **không dùng để sắp thứ tự**.

**Nhóm biên chế 06 KSVKL — 1 sân bay, xếp theo ATWI trung bình giảm dần**

| # | Sân bay | KSVKL | ATWI TB (%) | p95 (%) | ATWI đỉnh (%) | đỉnh/TB | Tải tuyệt đối (giờ công) | Số chuyến | KSVKL cần (p95) | Thiếu hụt | Giờ đỉnh VN | Tàu bay đồng thời đỉnh | Mức tải |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---|
| 1 | Tân Sơn Nhất (VVTS) ⚠ | 6 | **16,3** | 37,4 | 57,2 | 4× | 31,5 | 753 | 2,24 | — | 2026-11-29 21:19:10 | 14 | Bình thường |

**Nhóm biên chế 05 KSVKL — 1 sân bay, xếp theo ATWI trung bình giảm dần**

| # | Sân bay | KSVKL | ATWI TB (%) | p95 (%) | ATWI đỉnh (%) | đỉnh/TB | Tải tuyệt đối (giờ công) | Số chuyến | KSVKL cần (p95) | Thiếu hụt | Giờ đỉnh VN | Tàu bay đồng thời đỉnh | Mức tải |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---|
| 1 | Nội Bài (VVNB) | 5 | **15,6** | 36,5 | 60,9 | 4× | 25,0 | 651 | 1,83 | — | 2026-11-29 19:29:10 | 13 | Cần theo dõi |

**Nhóm biên chế 04 KSVKL — 3 sân bay, xếp theo ATWI trung bình giảm dần**

| # | Sân bay | KSVKL | ATWI TB (%) | p95 (%) | ATWI đỉnh (%) | đỉnh/TB | Tải tuyệt đối (giờ công) | Số chuyến | KSVKL cần (p95) | Thiếu hụt | Giờ đỉnh VN | Tàu bay đồng thời đỉnh | Mức tải |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---|
| 1 | Đà Nẵng (VVDN) ⚠ | 4 | **6,0** | 16,9 | 25,6 | 4× | 7,7 | 263 | 0,68 | — | 2026-11-29 13:04:10 | 6 | Bình thường |
| 2 | Phú Quốc (VVPQ) ⚠ | 4 | **2,9** | 10,7 | 17,7 | 6× | 3,8 | 150 | 0,43 | — | 2026-11-29 13:29:10 | 4 | Bình thường |
| 3 | Cam Ranh (VVCR) ⚠ | 4 | **2,7** | 9,2 | 18,6 | 7× | 3,4 | 108 | 0,37 | — | 2026-11-29 21:04:10 | 4 | Bình thường |

**Nhóm biên chế 02 KSVKL — 16 sân bay, xếp theo ATWI trung bình giảm dần**

| # | Sân bay | KSVKL | ATWI TB (%) | p95 (%) | ATWI đỉnh (%) | đỉnh/TB | Tải tuyệt đối (giờ công) | Số chuyến | KSVKL cần (p95) | Thiếu hụt | Giờ đỉnh VN | Tàu bay đồng thời đỉnh | Mức tải |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---|
| 1 | Cat Bi Intl (VVCI) ⚠ | 2 | **3,2** | 12,1 | 20,6 | 6× | 2,1 | 87 | 0,24 | — | 2026-11-29 18:19:10 | 3 | Bình thường |
| 2 | Liên Khương — PLC (VVDL) | 2 | **2,1** | 12,2 | 25,6 ‼ | 12× | 1,3 | 46 | 0,24 | — | 2026-11-30 06:49:10 | 3 | Bình thường |
| 3 | Pleiku — PLC (VVPK) | 2 | **1,5** | 8,5 | 17,1 ‼ | 11× | 1,0 | 46 | 0,17 | — | 2026-11-29 11:09:10 | 3 | Bình thường |
| 4 | Côn Sơn — PLC (VVCS) | 2 | **1,4** | 9,6 | 32,7 ‼ | 24× | 0,9 | 31 | 0,19 | — | 2026-11-29 11:59:10 | 3 | Bình thường |
| 5 | Vinh — PLC (VVVH) ⚠ | 2 | **1,4** | 9,6 | 21,6 ‼ | 16× | 0,9 | 37 | 0,19 | — | 2026-11-29 17:29:10 | 2 | Bình thường |
| 6 | Đồng Hới — PLC (VVDH) | 2 | **1,2** | 7,6 | 14,9 ‼ | 12× | 0,8 | 26 | 0,15 | — | 2026-11-29 10:44:10 | 2 | Bình thường |
| 7 | Phú Bài — PLC (VVPB) | 2 | **1,2** | 9,6 | 20,3 ‼ | 17× | 0,8 | 28 | 0,19 | — | 2026-11-29 20:39:10 | 2 | Bình thường |
| 8 | Phù Cát — PLC (VVPC) | 2 | **0,8** | 8,5 | 15,6 ‼ | 19× | 0,5 | 16 | 0,17 | — | 2026-11-29 14:44:10 | 2 | Bình thường |
| 9 | Cần Thơ — PLC (VVCT) ⚠ | 2 | **0,8** | 7,6 | 17,0 ‼ | 20× | 0,5 | 20 | 0,15 | — | 2026-11-30 08:44:10 | 1 | Bình thường |
| 10 | Thọ Xuân — PLC (VVTX) | 2 | **0,7** | 7,6 | 19,6 ‼ | 28× | 0,5 | 17 | 0,15 | — | 2026-11-29 23:24:10 | 2 | Bình thường |
| 11 | Buôn Ma Thuột — PLC (VVBM) | 2 | **0,7** | 7,6 | 12,2 ‼ | 18× | 0,4 | 17 | 0,15 | — | 2026-11-29 08:39:10 | 1 | Bình thường |
| 12 | Chu Lai — PLC (VVCA) | 2 | **0,5** | 0,0 | 20,3 ‼ | 43× | 0,3 | 11 | 0,00 | — | 2026-11-29 10:39:10 | 2 | Bình thường |
| 13 | Tuy Hoà — PLC (VVTH) | 2 | **0,1** | 0,0 | 17,7 ‼ | 118× | 0,1 | 4 | 0,00 | — | 2026-11-29 13:34:10 | 2 | Bình thường |
| 14 | Van Don Intl (VVVD) ⚠ | 2 | **0,1** | 0,0 | 10,8 ‼ | 83× | 0,1 | 4 | 0,00 | — | 2026-11-29 11:44:10 | 1 | Bình thường |
| 15 | Dien Bien (VVDB) ⚠ | 2 | **0,1** | 0,0 | 8,8 ‼ | 110× | 0,1 | 2 | 0,00 | — | 2026-11-29 14:49:10 | 1 | Bình thường |
| 16 | Rạch Giá — PLC (VVRG) ⚠ | 2 | — | — | — | — | — | 0 | — | — | — | — | **Không đo được** |

**Không đo được — 1/21 sân.** Các sân này **vẫn nằm trong phạm vi báo cáo** và vẫn có dòng riêng; ô số để trống vì **không có phép đo**, không phải vì tải bằng 0. Lý do do chính bộ tính ghi lại:

- **Rạch Giá — PLC (VVRG)** (2 KSVKL) — co da giac CTR 'CTR RẠCH GIÁ' (tran 3937 ft, nguon: ctr_tma_chuan.geojson (service=CTR)) nhung KHONG mau nao vua nam trong da giac vua nam duoi tran: 53 tau bay co bay qua pham vi ngang cua da giac nay, tat ca deu o TREN tran. Hai kha nang: (a) khong co chuyen bay nao di/den san nay trong kich ban, chi co bay qua; (b) tran trong nguon thap hon thuc te. Kiem bang danh sach chuyen bay cua kich ban truoc khi ket luan.

‼ = **14/21 sân có tỷ lệ đỉnh/trung bình vượt 10 lần**: đỉnh là **sự kiện đơn lẻ**, không phản ánh tải thường xuyên. Cụ thể: Tuy Hoà — PLC (VVTH) đỉnh 17,7 % nhưng trung bình 0,1 % (118× — 4 tàu bay cả ngày); Dien Bien (VVDB) đỉnh 8,8 % nhưng trung bình 0,1 % (110× — 2 tàu bay cả ngày); Van Don Intl (VVVD) đỉnh 10,8 % nhưng trung bình 0,1 % (83× — 4 tàu bay cả ngày); Chu Lai — PLC (VVCA) đỉnh 20,3 % nhưng trung bình 0,5 % (43× — 11 tàu bay cả ngày); Thọ Xuân — PLC (VVTX) đỉnh 19,6 % nhưng trung bình 0,7 % (28× — 17 tàu bay cả ngày); Côn Sơn — PLC (VVCS) đỉnh 32,7 % nhưng trung bình 1,4 % (24× — 31 tàu bay cả ngày).

⚠ = **10 sân có ít nhất một tham số cần xác nhận** (giới hạn cao bỏ trống, sàn ghi là một khoảng, hoặc phải mượn của nguồn cũ) — xem mục **D**. Đây **không** đồng nghĩa với việc dùng vòng tròn thay thế.

Số sân **thực sự dùng vòng tròn thay thế 10 NM** quanh điểm quy chiếu sân bay thay cho đa giác CTR thật (trần 7.054 ft): **1** (Dien Bien (VVDB)). Xếp hạng của sân này phụ thuộc vào bán kính — xem mục **D.3**.

**Cột *Tải tuyệt đối*** là tổng giây công cả ngày quy ra giờ, cộng từ chuỗi thời gian. Đây là **đại lượng duy nhất so sánh được giữa các cơ sở có biên chế khác nhau**: ATWI là tỷ lệ phần trăm trên sức chứa *riêng* của từng cơ sở, nên mẫu số chênh đúng 5 lần giữa cơ sở 5 KSVKL và cơ sở 1 KSVKL. Cột *Số chuyến* đặt ngay cạnh để đối chiếu tải với lưu lượng.

**Cột *KSVKL cần (p95)*** = số KSVKL hiện có × p95 / 100 — số vị trí trực cần để đưa chỉ số về 100 %. Lấy cơ sở quy đổi là **p95**, không phải đỉnh (đỉnh là sự kiện đơn lẻ, quy đổi theo đỉnh sẽ đề xuất thêm người cho sân có một chuyến bay) và cũng không phải trung bình (trung bình tính trên trọn bản ghi kể cả ban đêm nên dưới ước; xem mục **E.1**).

**Đọc bảng:** **1/21 sân bay** chạm mức *Cần theo dõi* trở lên (Nội Bài (VVNB) 60,9 %) theo cột đỉnh. Sân có tải **thường xuyên** cao nhất là **Tân Sơn Nhất (VVTS)** (trung bình 16,3 %, p95 37,4 %, 753 tàu bay, 31,5 giờ công). Giá trị trung bình thấp hơn đỉnh rất nhiều vì tải sân bay dồn vào vài cửa sổ 5 phút quanh lượt cất/hạ, phần lớn thời gian còn lại gần bằng không.

### Bảng 1b — Tách theo vị trí trực trong sân bay (TWR / APP)

| Vị trí trực | KSVKL | ATWI TB (%) | p95 (%) | ATWI đỉnh (%) | Tải tuyệt đối (giờ công) | Số chuyến | Mức tải |
|---|---:|---:|---:|---:|---:|---:|---|
| VVNB-TWR | 2 | **27,2** | 68,5 | 124,7 | 17,5 | 651 | Nguy cấp |
| VVTS-TWR | 2 | **20,1** | 53,1 | 91,7 | 12,9 | 747 | Nguy cấp |
| VVTS-APP | 4 | **19,7** | 47,0 | 64,4 | 25,4 | 753 | Cần theo dõi |
| VVNB-APP | 3 | **15,2** | 35,1 | 56,1 | 14,7 | 651 | Bình thường |
| VVDN-APP | 2 | **9,9** | 29,5 | 44,6 | 6,4 | 263 | Bình thường |
| VVDN-TWR | 2 | **8,1** | 25,1 | 47,7 | 5,2 | 253 | Bình thường |
| VVPQ-APP | 2 | **5,4** | 19,9 | 33,3 | 3,5 | 150 | Bình thường |
| VVCR-APP | 2 | **4,7** | 17,0 | 37,6 | 3,0 | 108 | Bình thường |
| VVPQ-TWR | 2 | **4,0** | 16,3 | 31,9 | 2,5 | 147 | Bình thường |
| VVCR-TWR | 2 | **3,1** | 13,5 | 31,4 | 2,0 | 106 | Bình thường |

**Đọc bảng:** vị trí trực có tải thường xuyên cao nhất là **VVNB-TWR** — trung bình **27,2 %**, p95 **68,5 %**, đỉnh **124,7 %** trên biên chế **2 KSVKL**. Bảng 1 ở trên tính gộp cả sân nên con số bị trung bình hoá; tách ra mới thấy điểm nghẽn nằm ở vị trí nào.

### Bảng 2 — ACC Hà Nội: toàn trung tâm và từng phân khu

| Đơn vị | KSVKL | ATWI TB (%) | p95 (%) | ATWI đỉnh (%) | Tải tuyệt đối (giờ công) | Số chuyến | KSVKL cần (p95) | Thiếu hụt | Giờ đỉnh VN | Tàu bay đồng thời đỉnh | Mẫu bay bằng (%) | Chuyển giao vào | Mức tải |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---|
| **ACC Hà Nội (toàn ACC)** | 8 | **25,0** | 50,8 | 60,6 | 64,3 | 1920 | 4,06 | — | 2026-11-29 18:39:10 | 50 | 87,3 | 775 | Cần theo dõi |
| ACC Hà Nội — Phân khu 4 | 2 | **36,6** | 84,5 | 126,7 | 23,6 | 1063 | 1,69 | — | 2026-11-29 16:04:10 | 22 | 87,7 | 574 | Nguy cấp |
| ACC Hà Nội — Phân khu 2 | 2 | **20,9** | 52,9 | 86,5 | 13,5 | 533 | 1,06 | — | 2026-11-29 19:19:10 | 13 | 77,8 | 500 | Nguy cấp |
| ACC Hà Nội — Phân khu 3 | 2 | **20,2** | 48,2 | 73,0 | 13,0 | 796 | 0,96 | — | 2026-11-29 10:49:10 | 20 | 97,6 | 416 | Cần theo dõi |
| ACC Hà Nội — Phân khu 1 | 2 | **16,8** | 43,6 | 67,7 | 10,8 | 475 | 0,87 | — | 2026-11-29 12:54:10 | 13 | 78,8 | 186 | Cần theo dõi |

**Quy phần vượt ra số vị trí trực — cơ sở p95 (dùng cho định biên): không phân khu nào của ACC Hà Nội thiếu vị trí.** Phân khu có nhu cầu lớn nhất là ACC Hà Nội — Phân khu 4: p95 84,5 % trên biên chế 02 KSVKL ⇒ cần 1,69 người, vẫn **trong** biên chế hiện có.

**Ở riêng cửa sổ 5 phút cao điểm nhất** (sự kiện đơn lẻ, **không** phải cơ sở định biên): ACC Hà Nội — Phân khu 4 — nhu cầu 126,7 % trên biên chế 02 KSVKL ⇒ cần 2,53 người để về ngưỡng 100 %, tức **thiếu 0,53 vị trí ở khung giờ cao điểm**.

**Tách tỷ trọng quá cảnh — mức toàn trung tâm:** trong 1.920 tàu bay đi qua ACC Hà Nội, **1.032 chuyến (53,8 %)** có cất hoặc hạ tại một sân bay Việt Nam, còn **888 chuyến (46,2 %)** là quá cảnh. Số lần chuyển giao giữa các phân khu: **901**.

> ⚠ **Giới hạn:** tỷ trọng quá cảnh chỉ tính được ở **mức toàn trung tâm**, không tách được xuống từng phân khu — bộ tính không xuất chỉ số này theo phân khu. Cột *Mẫu bay bằng* là chỉ báo thay thế (tỷ lệ mẫu vị trí có tốc độ lên/xuống dưới 300 ft/phút), **không phải** tỷ trọng quá cảnh. Cột *Chuyển giao vào* của dòng toàn trung tâm bằng 0 là **đúng theo định nghĩa** — chỉ số này đếm lần tàu bay đi qua ranh giới giữa hai phân khu, nên không áp dụng cho mức toàn ACC. Ghi chú của bộ tính: "'cat_ha' = mau DAU hoac mau CUOI cua tau bay nam trong mot da giac CTR. Tau bay cat/ha tai san bay KHONG co da giac CTR se bi xep nham thanh 'qua_canh' — xem mu…"

### Bảng 3 — ACC Hồ Chí Minh: toàn trung tâm và từng phân khu

| Đơn vị | KSVKL | ATWI TB (%) | p95 (%) | ATWI đỉnh (%) | Tải tuyệt đối (giờ công) | Số chuyến | KSVKL cần (p95) | Thiếu hụt | Giờ đỉnh VN | Tàu bay đồng thời đỉnh | Mẫu bay bằng (%) | Chuyển giao vào | Mức tải |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---|
| **ACC Hồ Chí Minh (toàn ACC)** | 14 | **17,5** | 33,3 | 37,9 | 79,0 | 1537 | 4,66 | — | 2026-11-29 12:49:10 | 63 | 92,5 | 1068 | Bình thường |
| ACC Hồ Chí Minh — Phân khu 3 | 2 | **23,8** | 63,9 | 85,6 | 15,3 | 654 | 1,28 | — | 2026-11-29 17:09:10 | 18 | 93,5 | 469 | Nguy cấp |
| ACC Hồ Chí Minh — Phân khu 5 | 2 | **23,5** | 49,4 | 66,7 | 15,1 | 510 | 0,99 | — | 2026-11-29 10:24:10 | 19 | 98,0 | 384 | Cần theo dõi |
| ACC Hồ Chí Minh — Phân khu 2 | 2 | **23,4** | 53,0 | 89,3 | 15,0 | 772 | 1,06 | — | 2026-11-29 17:44:10 | 16 | 90,1 | 738 | Nguy cấp |
| ACC Hồ Chí Minh — Phân khu 1 | 2 | **21,8** | 51,5 | 79,8 | 14,0 | 787 | 1,03 | — | 2026-11-29 19:04:10 | 18 | 96,2 | 648 | Tải cao |
| ACC Hồ Chí Minh — Phân khu 6 | 2 | **14,1** | 38,5 | 51,3 | 9,1 | 266 | 0,77 | — | 2026-11-29 08:24:10 | 9 | 64,2 | 382 | Bình thường |
| ACC Hồ Chí Minh — Phân khu 7 | 2 | **12,6** | 37,6 | 53,0 | 8,1 | 514 | 0,75 | — | 2026-11-29 10:19:10 | 6 | 56,1 | 552 | Bình thường |
| ACC Hồ Chí Minh — Phân khu 4 | 2 | **10,1** | 25,3 | 51,2 | 6,5 | 370 | 0,51 | — | 2026-11-29 17:09:10 | 16 | 99,9 | 192 | Bình thường |

**Quy phần vượt ra số vị trí trực — cơ sở p95 (dùng cho định biên): không phân khu nào của ACC Hồ Chí Minh thiếu vị trí.** Phân khu có nhu cầu lớn nhất là ACC Hồ Chí Minh — Phân khu 3: p95 63,9 % trên biên chế 02 KSVKL ⇒ cần 1,28 người, vẫn **trong** biên chế hiện có.

**Tách tỷ trọng quá cảnh — mức toàn trung tâm:** trong 1.537 tàu bay đi qua ACC Hồ Chí Minh, **1.078 chuyến (70,1 %)** có cất hoặc hạ tại một sân bay Việt Nam, còn **459 chuyến (29,9 %)** là quá cảnh. Số lần chuyển giao giữa các phân khu: **2.297**.

> ⚠ **Giới hạn:** tỷ trọng quá cảnh chỉ tính được ở **mức toàn trung tâm**, không tách được xuống từng phân khu — bộ tính không xuất chỉ số này theo phân khu. Cột *Mẫu bay bằng* là chỉ báo thay thế (tỷ lệ mẫu vị trí có tốc độ lên/xuống dưới 300 ft/phút), **không phải** tỷ trọng quá cảnh. Cột *Chuyển giao vào* của dòng toàn trung tâm bằng 0 là **đúng theo định nghĩa** — chỉ số này đếm lần tàu bay đi qua ranh giới giữa hai phân khu, nên không áp dụng cho mức toàn ACC. Ghi chú của bộ tính: "'cat_ha' = mau DAU hoac mau CUOI cua tau bay nam trong mot da giac CTR. Tau bay cat/ha tai san bay KHONG co da giac CTR se bi xep nham thanh 'qua_canh' — xem mu…"

---

## C. Phân tích điểm nghẽn

### C.1 Cơ sở và khung giờ vượt ngưỡng

| Cơ sở | Số cửa sổ 5 phút ≥ 85 % | Tỷ lệ thời gian (%) | Khung giờ VN ≥ 85 % | Khung giờ VN ≥ 75 % |
|---|---:|---:|---|---|
| ACC Hà Nội — Phân khu 4 | 20 / 386 | 5,2 | 11–12h, 13–15h, 16–19h, 20–22h | 09–12h, 13–24h |
| ACC Hồ Chí Minh — Phân khu 3 | 1 / 386 | 0,3 | 17–18h | 12–13h, 14–15h, 16–18h |
| ACC Hồ Chí Minh — Phân khu 2 | 1 / 386 | 0,3 | 17–18h | 12–13h, 17–18h |
| ACC Hà Nội — Phân khu 2 | 1 / 386 | 0,3 | 19–20h | 17–18h, 19–20h, 21–22h |

Không sân bay nào có cửa sổ nào đạt mức *Nguy cấp*; số cửa sổ ≥ 60 % của toàn bộ 21 sân bay là **1**.

### C.2 Nguyên nhân kỹ thuật — lấy trực tiếp từ phân rã tác vụ của bộ tính

Bảng dưới là tỷ trọng thời gian làm việc theo từng loại tác vụ, do `atwi_analyzer` ghi ra trong `atwi_result.json` của từng cơ sở. Đây là số của chính phép tính đã sinh ra ATWI, không phải ước lượng lại.

**ACC Hà Nội — Phân khu 4** — tổng tải **84.840 giây** trên sức chứa **115.670 giây × 2 KSVKL = 231.340 giây**, tức ATWI toàn cuộc **36,7 %** (xấp xỉ cột *ATWI TB* 36,6 % ở bảng 2/3. Con số đỉnh 126,7 % là của cửa sổ 5 phút cao nhất, không phải trung bình cả bản ghi):

| Tác vụ | Số lần | Đơn giá (giây) | Tổng (giây) | Tỷ trọng (%) |
|---|---:|---:|---:|---:|
| TRAFFIC_COUNT_MONITOR | 4.007 | 5,0 | 24.709 | 29,1 |
| SURV_SCAN | 4.007 | 4,0 | 19.767 | 23,3 |
| VECTOR_OR_DIRECT | 742 | 12,0 | 11.006 | 13,0 |
| HANDOFF_COORD | 574 | 15,0 | 10.644 | 12,6 |
| ALTITUDE_CHANGE | 639 | 10,0 | 7.919 | 9,3 |
| SPEED_CONTROL | 511 | 8,0 | 5.057 | 6,0 |
| STCA_RESPONSE | 162 | 15,0 | 3.030 | 3,6 |
| CONFLICT_CHECK | 269 | 8,0 | 2.709 | 3,2 |

**ACC Hồ Chí Minh — Phân khu 3** — tổng tải **55.097 giây** trên sức chứa **115.670 giây × 2 KSVKL = 231.340 giây**, tức ATWI toàn cuộc **23,8 %** (xấp xỉ cột *ATWI TB* 23,8 % ở bảng 2/3. Con số đỉnh 85,6 % là của cửa sổ 5 phút cao nhất, không phải trung bình cả bản ghi):

| Tác vụ | Số lần | Đơn giá (giây) | Tổng (giây) | Tỷ trọng (%) |
|---|---:|---:|---:|---:|
| TRAFFIC_COUNT_MONITOR | 2.870 | 5,0 | 16.916 | 30,7 |
| SURV_SCAN | 2.870 | 4,0 | 13.533 | 24,6 |
| HANDOFF_COORD | 469 | 15,0 | 8.319 | 15,1 |
| ALTITUDE_CHANGE | 470 | 10,0 | 5.550 | 10,1 |
| VECTOR_OR_DIRECT | 385 | 12,0 | 5.432 | 9,9 |
| SPEED_CONTROL | 431 | 8,0 | 4.068 | 7,4 |
| STCA_RESPONSE | 45 | 15,0 | 815 | 1,5 |
| CONFLICT_CHECK | 48 | 8,0 | 465 | 0,8 |

**ACC Hồ Chí Minh — Phân khu 2** — tổng tải **54.122 giây** trên sức chứa **115.670 giây × 2 KSVKL = 231.340 giây**, tức ATWI toàn cuộc **23,4 %** (xấp xỉ cột *ATWI TB* 23,4 % ở bảng 2/3. Con số đỉnh 89,3 % là của cửa sổ 5 phút cao nhất, không phải trung bình cả bản ghi):

| Tác vụ | Số lần | Đơn giá (giây) | Tổng (giây) | Tỷ trọng (%) |
|---|---:|---:|---:|---:|
| TRAFFIC_COUNT_MONITOR | 2.752 | 5,0 | 15.991 | 29,6 |
| HANDOFF_COORD | 738 | 15,0 | 12.876 | 23,8 |
| SURV_SCAN | 2.752 | 4,0 | 12.793 | 23,6 |
| ALTITUDE_CHANGE | 385 | 10,0 | 4.473 | 8,3 |
| VECTOR_OR_DIRECT | 212 | 12,0 | 2.958 | 5,5 |
| SPEED_CONTROL | 247 | 8,0 | 2.286 | 4,2 |
| STCA_RESPONSE | 90 | 15,0 | 1.583 | 2,9 |
| CONFLICT_CHECK | 123 | 8,0 | 1.161 | 2,1 |

**ACC Hà Nội (toàn ACC)** — tổng tải **231.519 giây** trên sức chứa **115.670 giây × 8 KSVKL = 925.360 giây**, tức ATWI toàn cuộc **25,0 %** (xấp xỉ cột *ATWI TB* 25,0 % ở bảng 2/3. Con số đỉnh 60,6 % là của cửa sổ 5 phút cao nhất, không phải trung bình cả bản ghi):

| Tác vụ | Số lần | Đơn giá (giây) | Tổng (giây) | Tỷ trọng (%) |
|---|---:|---:|---:|---:|
| TRAFFIC_COUNT_MONITOR | 10.077 | 5,0 | 71.498 | 30,9 |
| SURV_SCAN | 10.077 | 4,0 | 57.198 | 24,7 |
| VECTOR_OR_DIRECT | 1.664 | 12,0 | 28.397 | 12,3 |
| ALTITUDE_CHANGE | 1.909 | 10,0 | 27.087 | 11,7 |
| SPEED_CONTROL | 1.605 | 8,0 | 18.195 | 7,9 |
| HANDOFF_COORD | 775 | 15,0 | 16.560 | 7,2 |
| CONFLICT_CHECK | 587 | 8,0 | 6.747 | 2,9 |
| STCA_RESPONSE | 272 | 15,0 | 5.836 | 2,5 |

**Nguyên nhân 1 — tải đến từ *số lượng tàu bay phải theo dõi*, không đến từ số huấn lệnh.** Ở ACC Hà Nội — Phân khu 4, hai tác vụ giám sát thuần tuý (`SURV_SCAN` + `TRAFFIC_COUNT_MONITOR`, tính một lần cho mỗi tàu bay trong mỗi cửa sổ) chiếm **52,4 %** tổng tải, trong khi toàn bộ nhóm phát hiện/giải quyết xung đột chỉ chiếm **6,8 %**. Phân khu này có **22 tàu bay đồng thời** ở thời điểm đỉnh và **1.063 chuyến** trong cả bản ghi.

**Nguyên nhân 2 — hiệp đồng chuyển giao giữa các phân khu.** `HANDOFF_COORD` chiếm **12,6 %** tải của ACC Hà Nội — Phân khu 4, với **574 lần chuyển giao vào cơ sở**. Đây là chi phí trực tiếp của việc chia vùng trời thành nhiều phân khu.

**Cảnh báo quan trọng khi đọc hai bảng trên:** tác vụ `RUNWAY_SEQUENCE` chiếm **0,0 %** tải của ACC Hà Nội — Phân khu 4 — nhưng **phân khu đường dài không sắp xếp đường cất hạ cánh**. Con số này sinh ra từ một quy tắc mặc định trong hàm sản phẩm: cửa sổ nào có tàu bay mà không có huấn lệnh `RUNWAY_SEQUENCE` thì được gán `max(1, 0,2 × số tàu bay)` lần. Nếu bỏ số hạng này, ATWI của phân khu này giảm khoảng **0,0 %** giá trị hiện tại — đỉnh 126,7 % còn khoảng **126,7 %**, vẫn trên ngưỡng 85 %. Kết luận "ACC là nút nghẽn" vì vậy vẫn đứng vững sau khi trừ (xem mục **D.7**), nhưng **con số tuyệt đối thì không**.

### C.3 Vì sao sân bay không phải nút nghẽn

Tải sân bay được tính trong vùng CTR. Trong bản ghi này, tàu bay đồng thời đỉnh ở sân bay bận nhất chỉ là **14 chiếc** (so với **22 chiếc** ở phân khu ACC cao nhất), và các sân lớn được khai báo **6 KSVKL** chia cho 5 vị trí trực (TWR, GCU, APP, hai vị trí hiệp đồng), nên mẫu số lớn.

> ⚠ **Con số sân bay là CẬN DƯỚI, không phải giá trị thật.** Mô hình 14 tác vụ hiện tại **chưa có** tác vụ huấn lệnh cất/hạ cánh và băng qua đường CHC theo từng chuyến, và kịch bản **chưa mô phỏng giai đoạn lăn bánh**, nên tải của vị trí TWR và GCU đo được gần bằng không. Điều này được khai báo sẵn trong `atwi_positions.json`. **Không được kết luận "đài chỉ huy nhàn" từ bảng 1.**

---

## D. Giới hạn dữ liệu — điều gì chưa chắc chắn và nó ảnh hưởng tới quyết định nào

| # | Điều chưa chắc chắn | Ảnh hưởng tới quyết định nào |
|---:|---|---|
| 1 | Mô hình `atwi-model-vietnam-default-draft` phiên bản `0.1-draft`, trạng thái `draft`, `approvedForKpi = False` | **Không dùng số này để đánh giá đơn vị hay cá nhân, không đưa vào báo cáo KPI.** Chỉ dùng để xếp thứ tự ưu tiên xem xét. |
| 2 | **14/14 trọng số tác vụ** ở mức `evidenceLevel: "assumed"`, nguồn `system_seed`, chưa đo thực tế trên kiểm soát viên Việt Nam | Mức tải tuyệt đối (%) **không đáng tin**. So sánh **tương đối** giữa các cơ sở vẫn dùng được vì mọi cơ sở dùng chung một bộ trọng số. Muốn có con số tuyệt đối thì phải đo thời gian thao tác thật. |
| 3 | **1 sân** dùng vòng tròn thay thế 10 NM thay cho đa giác CTR thật | Xếp hạng của 1 sân này **phụ thuộc vào bán kính chọn**. Xem bảng độ nhạy ngay dưới. |
| 4 | Xung đột được **tính từ vết bay bằng hình học CPA**, không phải xung đột do kiểm soát viên ghi nhận. Chuẩn phân cách 5,0 NM / 1.000 ft / tầm nhìn 300 s lấy mặc định của engine (`settings.cfg`), `can_xac_nhan = True` | **Chưa có phép đối chứng recall/precision nào trong kho mã.** Không thể dẫn số độ nhạy / độ chính xác của khâu phát hiện xung đột. Hai tác vụ xung đột chỉ chiếm 6,8 % tải ở phân khu căng nhất, nên sai số ở đây **không lật được** kết luận chính. |
| 5 | Dữ liệu quá cảnh thực chất là **tháng 11/2025**; kho nguồn dừng ở tháng 10/2026, không có tệp quá cảnh 11/2026. Người dùng chốt 25/12/2026 coi như tháng 11/2026 | Lưu lượng quá cảnh năm 2026 có thể khác. Vì quá cảnh chiếm 46,2 % tàu bay ở FIR Hà Nội, **sai số ở đây tác động trực tiếp lên kết luận về ACC Hà Nội**. Đây là rủi ro lớn nhất của báo cáo. |
| 6 | **Mực bay của các chuyến cất/hạ là suy diễn** — nguồn kế hoạch bay tháng 11 không có cột mực bay (đã quét `ROUTE`/`ROUTE_FPL`/`VIA`/`REMARK`, 0 kết quả). Đã kiểm chứng độc lập bằng ADS-B ngày 05/06/2026 (626 chuyến, không tham gia dựng mô hình): **lệch trung vị +50 ft** | Mực bay sai làm tàu bay rơi nhầm phân khu (các phân khu chia theo tầng). Lệch trung vị nhỏ, nhưng độ trải lớn — xem `docs/KICH_BAN_TOAN_QUOC_CHUAN_BI.md` mục 3.4. |
| 7 | Tác vụ `RUNWAY_SEQUENCE` **từng** được gán mặc định cho **mọi** cửa sổ có tàu bay, kể cả phân khu đường dài | **Đã khắc phục 26/12/2026.** Bộ tính nay chỉ gán tác vụ này cho cơ sở có vị trí trực mang mã đó (đài sân bay có, phân khu ACC không). Đối chứng trên lần chạy này: ACC Hà Nội — Phân khu 4 có 0 lần, chiếm 0,0 % tải. Số liệu các bản trước 26/12 **không so trực tiếp được**. |
| 8 | Huấn lệnh HDG/ALT/SPD **suy từ biến đổi quỹ đạo**, không phải huấn lệnh đã xác nhận (`do_duoc + proxy_quy_dao`) | Số huấn lệnh có thể cao hơn thực tế. Chạy lại với `--khong-suy-dien-lenh` để lấy cận dưới. |
| 9 | Đa giác phân khu ACC lấy từ **bộ dữ liệu vùng trời chính thức ngày 21/12/2026** | **Đã khắc phục.** Bản trước phải mượn đa giác từ KMZ tháng 4/2026 tự gắn nhãn *Decision-support / Non-operational*. Đối chiếu dấu vân tay hình học cho thấy hai đa giác trùng khớp, nên số liệu bản trước vẫn đứng vững; điểm khác là nay đã có nguồn chính thức để viện dẫn. |
| 10 | Phép **kẹp 150 %** đã được gỡ bỏ | **Đã khắc phục.** Trước đây mọi giá trị ATWI bị kẹp ở 150 %, làm một phân khu 151 % và một phân khu 206 % hiện ra y hệt nhau. Nay báo cáo dùng **giá trị thật, không kẹp trần** — đọc theo nghĩa *nhu cầu / năng lực* thì chỉ số không có trần. Số liệu các bản trước **không so trực tiếp được** với bản này ở những cơ sở từng chạm trần. |
| 11 | **Bản báo cáo trước xếp hạng cơ sở theo `ATWI_max`** — tức xếp theo **sự kiện đơn lẻ** | **Đã khắc phục ở bản này.** Hậu quả của cách xếp cũ: **Liên Khương đứng trên Đà Nẵng và Phú Quốc**, trong khi Liên Khương chỉ có 46 tàu bay cả ngày so với 263 của Đà Nẵng và 150 của Phú Quốc. Hai nguyên nhân chồng nhau: (a) sức chứa một cửa sổ 5 phút ở nhóm biên chế nhỏ nhất (02 KSVKL) chỉ là 600 giây công nên **một tàu bay duy nhất** đẩy đỉnh lên hàng chục phần trăm — Tuy Hoà — PLC (VVTH) có tỷ lệ đỉnh/trung bình **118×** với 4 tàu bay cả ngày; (b) **mẫu số tỷ lệ thuận với biên chế** — nhóm 06 KSVKL so với nhóm 02 KSVKL chênh 3,0 lần, nên phần trăm của hai nhóm không so trực tiếp được. Bản này xếp theo `ATWI_mean` (chính) và `ATWI_p95` (phụ), **tách bảng theo biên chế**, và thêm cột **tải tuyệt đối (giờ công)** là đại lượng duy nhất so sánh được giữa các cơ sở khác biên chế. Dữ liệu số tàu bay của bản trước **đúng** — lỗi nằm ở chỉ số, không ở dữ liệu. |
| 12 | **Công tác giám sát được tính tuyến tính theo số tàu bay** — `SURV_SCAN` 4,0 giây + `TRAFFIC_COUNT_MONITOR` 5,0 giây = **9,0 giây công cho mỗi tàu bay trong mỗi cửa sổ 5 phút** | **CHƯA SỬA.** Hệ quả số học: với 01 KSVKL, sức chứa một cửa sổ là 300 giây, nên chỉ cần **33,3 tàu bay** là chỉ số đã đạt 100 % **chỉ riêng công tác giám sát**, chưa tính bất kỳ huấn lệnh, hiệp đồng hay xử lý xung đột nào. Quan sát màn hình ra-đa là hoạt động **song song và liên tục**: kiểm soát viên quét toàn bộ màn hình trong một chu kỳ, **không nhân thời gian quét với số mục tiêu hiển thị**. Cách tính hiện nay làm chỉ số **phình lên ở các phân khu mật độ cao**, và phình càng mạnh khi mật độ càng lớn. **Đang chờ người dùng cung cấp chu kỳ quét màn hình thực tế để hiệu chỉnh.** |

### D.3 Độ nhạy theo bán kính vòng tròn thay thế

Hai phương án: **10 NM** (dùng trong báo cáo) và **16,2 NM**.

| Sân bay | ATWI đỉnh ở bán kính chính (%) | ATWI đỉnh ở bán kính độ nhạy (%) | Chênh (điểm %) |
|---|---:|---:|---:|
| Dien Bien (VVDB) | 8,8 | 10,2 | **1,4** |

Trường hợp nhạy nhất là Dien Bien (VVDB): chênh **1,4 điểm phần trăm** giữa hai bán kính. Ngay ở phương án bán kính lớn hơn, không sân nào vượt ngưỡng 85 %, nên **kết luận "sân bay không phải nút nghẽn" không bị lật bởi lựa chọn bán kính**.

### D.7 Kết luận nào vững, kết luận nào không

| Kết luận | Mức vững |
|---|---|
| Nút nghẽn nằm ở ACC chứ không ở sân bay | **Vững.** Chênh lệch 2,2 lần về tải thường xuyên (ATWI trung bình), lớn hơn mọi biên độ sai số đã liệt kê cộng lại. |
| ACC Hà Nội căng hơn ACC Hồ Chí Minh trên biên chế nhỏ hơn | **Khá vững.** Dựa trên tỷ trọng quá cảnh đo được, không phải trọng số giả định. |
| Thứ tự ưu tiên giữa các phân khu trong cùng một ACC | **Yếu.** Phụ thuộc ranh giới phân khu lấy từ KMZ phi khai thác. |
| Giá trị ATWI tuyệt đối (ví dụ "126,7 %") | **Chưa dùng làm căn cứ định biên.** Không phải vì vượt 100 % — đọc theo nghĩa *nhu cầu / năng lực* thì chỉ số không có trần và phần vượt chính là thiếu hụt nhân lực đo được — mà vì **độ lớn** của con số còn bị thổi bởi hai khiếm khuyết chưa sửa: số hạng `RUNWAY_SEQUENCE` gán mặc định (khoản 7) và cách tính giám sát tuyến tính theo số tàu bay (khoản 12). |
| Sân bay nào cũng dưới ngưỡng | **Chỉ đúng cho tải đường dài/tiếp cận.** Tải đài chỉ huy chưa được mô hình hoá. |
| Thứ hạng giữa các cơ sở khác biên chế | **Chỉ so được bằng cột tải tuyệt đối.** ATWI là tỷ lệ trên sức chứa riêng của từng cơ sở; mẫu số chênh 5 lần giữa cơ sở 5 KSVKL và cơ sở 1 KSVKL nên hai nhóm phải xếp riêng — xem **Bảng 1**. |

---

## Biểu đồ

### Xếp hạng ATWI theo cơ sở (xếp theo ATWI trung bình), tách nhóm ACC và nhóm sân bay

![Xếp hạng ATWI theo cơ sở (xếp theo ATWI trung bình), tách nhóm ACC và nhóm sân bay](hinh/atwi_thang11/01_xep_hang_atwi.png)

*Thanh màu là **ATWI trung bình** — đại lượng dùng để xếp hạng; dấu nhọn là ATWI đỉnh, vẽ kèm để thấy biên độ nhưng **không** dùng sắp thứ tự. Hai nhóm phải vẽ trên hai thang riêng: phân khu ACC cao nhất (36,6 %) gấp 2,2 lần sân bay cao nhất (16,3 %) — vẽ chung một thang thì toàn bộ 21 sân bay dẹt thành một vạch.*

### Nhiệt đồ cơ sở × 24 giờ (nhãn cả giờ UTC và giờ Việt Nam)

![Nhiệt đồ cơ sở × 24 giờ (nhãn cả giờ UTC và giờ Việt Nam)](hinh/atwi_thang11/02_nhiet_do_co_so_gio.png)

*Biểu đồ dùng cho bố trí ca trực: mảng đỏ tập trung ở nửa trên (các phân khu ACC) và trong khung 11–12h, 13–15h, 16–19h giờ Việt Nam; toàn bộ nửa dưới (sân bay) gần như xanh suốt 24 giờ.*

### Diễn biến ATWI trong ngày — các cơ sở có tải thường xuyên cao nhất (chọn theo ATWI trung bình)

![Diễn biến ATWI trong ngày — các cơ sở có tải thường xuyên cao nhất (chọn theo ATWI trung bình)](hinh/atwi_thang11/03_dien_bien_trong_ngay.png)

*Tải không phải một đỉnh duy nhất mà là chuỗi đỉnh nhọn nối nhau suốt từ sáng tới khuya giờ Việt Nam; vùng xám bên phải là đuôi kịch bản sau mốc 24 giờ, tải thấp, không dùng để kết luận.*

### ACC Hà Nội và ACC Hồ Chí Minh theo phân khu, kèm số KSVKL

![ACC Hà Nội và ACC Hồ Chí Minh theo phân khu, kèm số KSVKL](hinh/atwi_thang11/04_so_sanh_acc_phan_khu.png)

*Cả 4 phân khu Hà Nội đều vượt ngưỡng 85 % với cùng 2 KSVKL mỗi phân khu, trong khi Hồ Chí Minh có phân khu còn dưới ngưỡng; cột bên phải cho thấy nguyên nhân cơ cấu — tỷ trọng quá cảnh của Hà Nội cao hơn hẳn.*

### Phân bố mức tải theo số cửa sổ 5 phút

![Phân bố mức tải theo số cửa sổ 5 phút](hinh/atwi_thang11/05_phan_bo_muc_tai.png)

*Cho biết mỗi cơ sở ở mỗi mức tải trong bao nhiêu phần trăm thời gian — phân biệt cơ sở thỉnh thoảng chạm đỉnh với cơ sở thường xuyên nặng.*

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

> `CROSS_SECTOR_COORD` có định nghĩa trong `atwi_task_index.json` nhưng **luôn bằng 0** vì bộ đếm cửa sổ của hàm sản phẩm không sinh mã này (`atwi_analyzer.py:327`).

### E.4 Bất biến số mẫu — kiểm tra không mất mẫu

| Hạng mục | Số mẫu |
|---|---:|
| `tong_mau_dau_vao` | 823.649 |
| `tong_mau_da_gan_cho_don_vi_la` | 733.235 |
| `mau_bi_cat_8nm` | 875 |
| `mau_phan_khu_tiep_can_thieu_moc_cat` | 0 |
| `mau_ngoai_moi_co_so` | 89.539 |
| `mau_thuoc_CTR_khong_co_vi_tri_truc` | 0 |
| `mau_vung_CTR` | 48.856 |
| `mau_vung_TMA` | 79.713 |
| `mau_vung_phan_khu_ACC` | 604.666 |
| `dat` | ĐẠT |

### E.5 Kiểm định chất lượng kịch bản (script độc lập với bộ sinh)

| Hạng mục | Kết quả |
|---|---|
| Script kiểm định | `FTS Server/scenario/thang11_atwi/_audit_chat_luong.py` |
| Độc lập với bộ sinh | CÓ |
| Chuyến trong kịch bản | 2.844 |
| Engine tạo được | 2.844 (100,0 %) |
| Hoàn tất lộ trình trong 3 NM | 2.844 |
| Bị xoá sớm | 0 |
| Còn bay khi mô phỏng dừng | 0 |
| Tàu vượt ngưỡng tốc độ 600 kt | 0 (lớn nhất 540 kt) |
| Tàu đứng yên bất thường | 0 |
| Mô hình tính năng | `bada` · phát hiện xung đột `STATEBASED` |
| Tàu bay đồng thời (đỉnh / p95 / trung vị) | 134 / 125 / 69 |

### E.6 Cảnh báo do chính bộ tính phát ra

1. Mo hinh 'atwi-model-vietnam-default-draft' CHUA duoc duyet dung cho KPI (approvedForKpi=False, status=draft). Con so chi dung de ho tro quyet dinh.

2. 1 san dung VONG TRON THAY THE 10 NM thay cho da giac CTR that (VVDB), tran 7054 ft. can_xac_nhan=true — xep hang tai cua cac san nay PHU THUOC vao ban kinh, xem atwi_do_nhay_ban_kinh_ctr.csv.

3. Xung dot duoc TINH TU VET BAY bang hinh hoc CPA cua WebATM/training/conflict.py (ban chuyen the statebased.py cua engine), KHONG phai xung dot do kiem soat vien ghi nhan. Chuan phan cach: 5.0 NM / 1000 ft / tam nhin 300 s, nguon 'D:\Coding\Dự án FTS\WebFTS v4\FTS Server\settings.cfg', can_xac_nhan=True. Bo buoc nay thi CONFLICT_CHECK va STCA_RESPONSE (hai tac vu nang nhat: 8,0 s va 15,0 s) deu bang 0 ma con so ATWI van ra.

4. 1 da giac vung tiep can bi BO QUA vi khong gan duoc 1-1 ve mot co so: TMA TSN (VVTS da co vung tiep can 'TMA TSN 16500FT' — chi giu da giac dau tien)

5. VVCI: dai do cao cua 'TMA CÁT BI' can_xac_nhan=true — nguồn không ghi giá trị cao độ; nguồn không ghi giá trị cao độ; nguồn vẽ vùng này bằng <LineString> chứ không phải <Polygon>; vòng hở 0.064 NM (~119 m) trên vùng bán kính 39.0 NM — đã nối điểm cuối về điểm đầu, KHÔNG nội suy đỉnh nào; cần xác nhận; có 2 ARP bên trong (['VVCI', 'VVVD']), trong đó 2 có vị trí trực (['VVCI', 'VVVD']) — chưa giải được 1-1; KHÔNG nguồn nào ghi trần cho vùng này; đang dùng TRUNG VỊ trần của 6 vùng TMA có dữ liệu trong cùng nguồn = 15500 ft (dải 9022-16500 ft). Đây là giá trị THAY THẾ, không phải trần thật — đổi bằng `--tran-thieu none`; VUNG TIEP CAN DUNG CHUNG: da giac 'TMA CÁT BI' phu 2 san bay (VVCI, VVVD) va ca 2 deu khai bao phanKhuChung='CATBI_VANDON' trong atwi_positions.json, nen day la MOT phan khu tiep can phu trach ca 2 san (nguoi dung xac nhan 26/12/2026). Mau trong da giac duoc chia ve ARP GAN NHAT — day la QUY UOC BAO CAO de quy tai ve tung san, khong phai su that khai thac: ca 2 san do CUNG mot kip truc dieu hanh. Con so dung de danh gia bien che phan khu la TONG cua VVCI, VVVD.. Dang dung san None ft / tran 15500.0 ft.

6. VVCR: dai do cao cua 'TMA CAM RANH' can_xac_nhan=true — nguồn không ghi giá trị cao độ; nguồn không ghi giá trị cao độ; KMZ 21/12/2026 bỏ trống giới hạn cao; đang MƯỢN sàn 1500 ft và trần 15500 ft của vùng 'Cam Ranh - TMA (APP) (450-750 m (1500-2500 ft) - FL155)' trong nguồn AIP cũ — hình học hai bên trùng khít (IoU 100.00 %) nên chắc chắn cùng một vùng, nhưng giá trị là của nguồn CŨ. Dang dung san 1500.0 ft / tran 15500.0 ft.

7. VVDN: dai do cao cua 'TMA ĐÀ NẴNG' can_xac_nhan=true — nguồn TỰ MÂU THUẪN: tên placemark là 'TMA ĐÀ NẴNG' (loại TMA) nhưng thuộc tính Name_Txt ghi 'CTR ĐÀ NẴNG' (loại CTR); Đà Nẵng là điểm hai nguồn MÂU THUẪN: KMZ 21/12/2026 gọi hình 32.5 NM này là 'TMA ĐÀ NẴNG' (loại TMA), nguồn AIP cũ gọi nó là loại CTR. Đang theo nguồn KMZ mới (`--danang kmz`); đổi bằng `--danang aip`. Dang dung san 0.0 ft / tran 9022.3 ft.

8. VVPQ: dai do cao cua 'TMA PHÚ QUỐC' can_xac_nhan=true — nguồn TỰ MÂU THUẪN: tên placemark là 'Style3' (loại KHAC) nhưng thuộc tính Name_Txt ghi 'TMA PHÚ QUỐC' (loại TMA); tên placemark 'Style3' không cho biết loại vùng; đang dùng thuộc tính Name_Txt = 'TMA PHÚ QUỐC'; nguồn vẽ vùng này bằng <LineString> chứ không phải <Polygon>; vòng kín sẵn (điểm đầu trùng điểm cuối) nên khép lại thành đa giác — KHÔNG nội suy thêm đỉnh nào. Dang dung san 1500.0 ft / tran 15500.0 ft.

9. VVTS: dai do cao cua 'TMA TSN 16500FT' can_xac_nhan=true — nguồn không ghi giá trị cao độ; nguồn không ghi giá trị cao độ; trần 16500 ft đọc TỪ TÊN vùng ('TMA TSN 16500FT') vì trường DistVertUpper_Val bỏ trống — tên không phải trường dữ liệu có lược đồ, cần xác nhận; KMZ 21/12/2026 bỏ trống giới hạn cao; đang MƯỢN sàn 1500 ft của vùng 'TSN - Long Thành - TMA (457 m (1500 ft) - FL165)' trong nguồn AIP cũ — hình học hai bên trùng khít (IoU 100.00 %) nên chắc chắn cùng một vùng, nhưng giá trị là của nguồn CŨ. Dang dung san 1500.0 ft / tran 16500.0 ft.

10. VVTS: da giac 'TMA TSN 16500FT' phu 2 san bay (VVLT, VVTS) nhung chi VVTS co vi tri APP trong atwi_positions.json — TOAN BO tai trong da giac nay duoc tinh cho VVTS-APP, ke ca luu luong cua VVLT.

11. VVVD: dai do cao cua 'TMA CÁT BI' can_xac_nhan=true — nguồn không ghi giá trị cao độ; nguồn không ghi giá trị cao độ; nguồn vẽ vùng này bằng <LineString> chứ không phải <Polygon>; vòng hở 0.064 NM (~119 m) trên vùng bán kính 39.0 NM — đã nối điểm cuối về điểm đầu, KHÔNG nội suy đỉnh nào; cần xác nhận; có 2 ARP bên trong (['VVCI', 'VVVD']), trong đó 2 có vị trí trực (['VVCI', 'VVVD']) — chưa giải được 1-1; KHÔNG nguồn nào ghi trần cho vùng này; đang dùng TRUNG VỊ trần của 6 vùng TMA có dữ liệu trong cùng nguồn = 15500 ft (dải 9022-16500 ft). Đây là giá trị THAY THẾ, không phải trần thật — đổi bằng `--tran-thieu none`; VUNG TIEP CAN DUNG CHUNG: da giac 'TMA CÁT BI' phu 2 san bay (VVCI, VVVD) va ca 2 deu khai bao phanKhuChung='CATBI_VANDON' trong atwi_positions.json, nen day la MOT phan khu tiep can phu trach ca 2 san (nguoi dung xac nhan 26/12/2026). Mau trong da giac duoc chia ve ARP GAN NHAT — day la QUY UOC BAO CAO de quy tai ve tung san, khong phai su that khai thac: ca 2 san do CUNG mot kip truc dieu hanh. Con so dung de danh gia bien che phan khu la TONG cua VVCI, VVVD.. Dang dung san None ft / tran 15500.0 ft.

12. VUNG TIEP CAN DUNG CHUNG 'CATBI_VANDON': da giac 'TMA CÁT BI' duoc gan cho ca 2 san (VVCI, VVVD) vi ca 2 deu khai bao phanKhuChung='CATBI_VANDON'. Mau trong da giac chia ve ARP GAN NHAT nen moi mau van chi thuoc MOT don vi. CANH BAO can_xac_nhan: day la MOT phan khu truc, nhung atwi_positions.json khai bao bien che RIENG cho tung san (VVCI=2 KSVKL, VVVD=2 KSVKL) = tong 4 KSVKL. Neu phan khu nay thuc te chi co EC + PLC = 2 KSVKL cho CA 2 san thi mau so dang LON GAP 2 LAN va ATWI cua VVCI, VVVD dang bi tinh THAP di tuong ung — CAN NGUOI DUNG XAC NHAN bien che thuc te cua phan khu 'CATBI_VANDON'.

13. Phep cat 8 NM cua VVCI, VVVD lay moc tu DIEM QUY CHIEU SAN BAY chu khong phai them duong CHC — khong co tep FTS Server/data/runway_geometry/<ICAO>.json da xac thuc cho cac san nay. Sai lech toi da ~1 NM. Vung con do duoc sau phep cat: VVCI: vung do duoc = vung tiep can 'TMA CÁT BI' tru hinh tron 8 NM (da giac CTR that cua san nay nho hon ban kinh cat nen KHONG dong gop mau nao); VVVD: vung do duoc = vung tiep can 'TMA CÁT BI' tru hinh tron 8 NM (da giac CTR that cua san nay nho hon ban kinh cat nen KHONG dong gop mau nao).

14. Da xoa 44 ban ghi do chinh cong cu nay sinh o lan chay truoc (giu --giu-ban-ghi-cu de khong xoa).

### E.7 Hành vi hàm sản phẩm cần biết

1. atwi_analyzer.py:349 — cua so nao co tau bay ma KHONG co lenh RUNWAY_SEQUENCE thi duoc gan mac dinh max(1, 0.2 x so_tau_bay). Voi phan khu ACC duong dai day la tac vu KHONG co that (khong ai sap xep duong CHC o FL350) nhung tep nay KHONG sua ma san pham.

2. atwi_analyzer.py:344 — STCA_RESPONSE = 0 ma co xung dot thi duoc gan max(1, 0.5 x so_xung_dot).

3. atwi_analyzer.py:417 — moi con so ATWI bi kep o 150 %. Cot ATWI_*_chua_kep la con so truoc khi kep.

4. atwi_analyzer.py:288 — bo vi tri truc duoc loc theo MA ICAO, nen ban ghi cua mot phan khu ACC van cham diem cho ca 8/14 vi tri cua ACC do. Chi cac vi tri trong truong `vi_tri_truc` o day moi thuoc dung co so.

5. atwi_analyzer.py:327 — window_counts KHONG co CROSS_SECTOR_COORD, nen tac vu nay luon = 0 du atwi_task_index.json co dinh nghia no.

### E.8 Tệp nguồn

| Tệp | Nội dung |
|---|---|
| `results/atwi_thang11/atwi_summary_all_units.csv` | 44 cơ sở — ATWI trung bình / p95 / đỉnh, giờ đỉnh, mức tải (cột đầu có BOM, đọc bằng `utf-8-sig`) |
| `results/atwi_thang11/atwi_timeseries_by_unit.csv` | chuỗi ATWI theo cửa sổ 300 giây |
| `results/atwi_thang11/atwi_chi_so_thanh_phan.json` | chỉ số thành phần, tham số, cảnh báo, bất biến số mẫu |
| `results/atwi_thang11/atwi_do_nhay_ban_kinh_ctr.csv` | độ nhạy theo bán kính vòng tròn thay thế |
| `results/atwi_thang11/scenario_quality_audit.json` | kiểm định chất lượng kịch bản, độc lập với bộ sinh |
| `docs/hinh/atwi_thang11/bieu_do_so_lieu.json` | toàn bộ con số đã vẽ trên biểu đồ |
| `FTS Server/tools/tinh_atwi_moi_co_so.py` | bộ tính ATWI |
| `FTS Server/tools/ve_bieu_do_atwi_thang11.py` | bộ vẽ biểu đồ |
| `FTS Server/tools/bao_cao_atwi_thang11.py` | bộ sinh báo cáo này |

> ATWI la chi so ho tro quyet dinh cho mo phong. Khong phai cong cu khai thac, khong phai phe chuan an toan, khong dung de danh gia nang luc tung kiem soat vien.

