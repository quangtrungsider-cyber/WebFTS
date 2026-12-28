# Báo cáo so sánh tải công việc KSVKL giữa các sân bay — 21/12/2026

Nguồn: Vietnam ATWI Default Draft Model v0.1-draft (draft); cửa sổ 60 phút; t=0 ứng với 00:00 UTC 21/12/2026.

| ICAO | Sân bay | Lượt (đến/đi) | CHC | Tàu trong giờ đông nhất | Giờ đông nhất | ATWI toàn kỳ | ATWI đỉnh | Mức tải |
|---|---|---|---|---|---|---|---|---|
| VVTS | Tân Sơn Nhất | 703 (352/351) | 07R/07L | 65 | 10:00 | 136.7 % | 193.0 % | Tới hạn |
| VVNB | Nội Bài | 639 (319/320) | 11L/11L | 52 | 13:00 | 111.9 % | 164.1 % | Tới hạn |
| VVDN | Đà Nẵng | 282 (141/141) | 35L/35L | 30 | 06:00 | 50.6 % | 100.5 % | Bình thường |
| VVPQ | Phú Quốc | 163 (80/83) | 28/28 | 16 | 05:00 | 16.7 % | 37.1 % | Bình thường |
| VVCR | Cam Ranh | 100 (48/52) | 20L/20R | 11 | 15:00 | 10.1 % | 21.5 % | Bình thường |
| VVDL | Liên Khương | 41 (20/21) | 09/09 | 6 | 13:00 | 4.0 % | 11.2 % | Bình thường |
| VVCI | Cát Bi | 38 (19/19) | 25/25 | 6 | 13:00 | 3.9 % | 8.3 % | Bình thường |
| VVVH | Vinh | 26 (13/13) | 35/35 | 5 | 02:00 | 2.7 % | 7.4 % | Bình thường |
| VVCS | Côn Đảo | 24 (12/12) | 11/11 | 4 | 03:00 | 2.3 % | 7.4 % | Bình thường |
| VVPB | Phú Bài | 24 (12/12) | 09/09 | 5 | 10:00 | 2.5 % | 11.1 % | Bình thường |
| VVCT | Cần Thơ | 20 (10/10) | 06/06 | 4 | 08:00 | 2.1 % | 6.8 % | Bình thường |
| VVTX | Thọ Xuân | 16 (8/8) | 13/13 | 3 | 02:00 | 1.4 % | 7.0 % | Bình thường |
| VVBM | Buôn Ma Thuột | 15 (7/8) | 09/09 | 3 | 09:00 | 2.8 % | 5.0 % | Bình thường |
| VVPC | Phù Cát | 12 (6/6) | 15/15 | 5 | 07:00 | 1.4 % | 6.5 % | Bình thường |
| VVCA | Chu Lai | 10 (5/5) | 14/14 | 2 | 01:00 | 1.1 % | 3.8 % | Bình thường |
| VVPK | Pleiku | 10 (4/6) | 09/09 | 3 | 01:00 | 2.2 % | 7.0 % | Bình thường |
| VVDH | Đồng Hới | 6 (3/3) | 11/11 | 3 | 02:00 | 3.8 % | 5.8 % | Bình thường |
| VVRG | Rạch Giá | 6 (3/3) | 08/08 | 2 | 07:00 | 0.7 % | 3.8 % | Bình thường |
| VVDB | Điện Biên | 4 (2/2) | 35/17 | 2 | 08:00 | 1.7 % | 3.0 % | Bình thường |
| VVTH | Tuy Hoà | 4 (2/2) | 21/21 | 3 | 06:00 | 3.5 % | 5.0 % | Bình thường |
| VVVD | Vân Đồn | 1 (0/1) | 03/03 | 1 | 04:00 | 2.0 % | 2.3 % | Bình thường |

## Giới hạn dữ liệu

1. **Chỉ 3/21 sân có tải khu vực mặt đất — cột ATWI KHÔNG đồng nhất giữa các sân.** Pha lăn chỉ dựng được ở VVDN, VVNB, VVTS: đó là những sân vừa có tim đường lăn vừa có bến đỗ, và mạng đường lăn chạm được đường CHC. Ba sân còn lại trong nhóm 6 sân có sơ đồ mặt đất đều thiếu một mảnh: Buôn Ma Thuột không có tim đường lăn, Điện Biên không có bến đỗ (chỉ có 9 đoạn đường lăn từ OpenStreetMap), Long Thành có đủ tệp nhưng không có chuyến nào ngày 21/12. 18 sân không có sơ đồ mặt đất. Hệ quả: hạng mục AIRPORT_SURFACE_FEEDBACK chiếm khoảng 8 % tổng tải ở ba sân có pha lăn và bằng 0 ở 18 sân còn lại, nên ba sân đó bị tính CAO HƠN một cách hệ thống. So sánh công bằng thì phải trừ hạng mục này ra, hoặc chờ bổ sung sơ đồ mặt đất cho các sân còn lại.
2. **Pha lăn chỉ có chiều ĐI, chưa có chiều ĐẾN.** Chuyến đi lăn từ bến ra điểm chờ; chuyến đến dừng tại điểm chạy xả trên đường CHC và chưa lăn về bến. Lý do: thời điểm chuyển sang điều khiển bằng MOVE phải khớp vị trí thật, nếu sớm thì lệnh đầu tiên kéo tàu đi (đã đo 11.669 m trong 1 giây ở lần trước). Với chuyến đi, thời điểm rời bến do kịch bản tự định nên khớp chắc chắn; với chuyến đến thì phải biết mốc chạm bánh THẬT, tức phải chạy hiệu chuẩn một lượt mô phỏng cho từng sân trước. Tải mặt đất vì vậy mới có khoảng một nửa.
3. **Số hiệu bến đỗ là quy tắc PHÂN BỔ, không phải dữ liệu.** Kế hoạch bay không ghi bến đỗ. Mỗi chuyến đi được gán bến theo vòng tròn với seed cố định. Cự ly lăn vì vậy đúng về phân bố nhưng không đúng cho từng chuyến cụ thể.
4. **Tốc độ lăn là GIẢ ĐỊNH.** Long Thành có bảng giới hạn tốc độ cho từng nút trong hồ sơ định tuyến (10 kt tại bến, 15 kt tại nút giao, 20 kt trên đường lăn chính); ba sân có pha lăn ở đây KHÔNG có dữ liệu tương đương, nên lấy theo bộ trị số của Long Thành để ít nhất nhất quán trong dự án. Gia tốc ngang giới hạn 0,10 g cũng lấy từ Long Thành: hai cung bo cua có thật trong hồ sơ thiết kế (End-Around 15 kt/60,4 m và RET 45 kt/536,6 m) đều cho 0,1006–0,1019 g — hai cung độc lập cho cùng một trị nên đó là hằng số thiết kế, nhưng áp sang sân khác vẫn là diễn giải.
5. **Bối cảnh khai thác đặt bằng 0.** Thời tiết, hoạt động quân sự và suy giảm hệ thống đều ở mức 0 vì dự án không có dữ liệu khí tượng/quân sự ngày 21/12/2026. Theo đặc tả ATWI v2.1 các yếu tố này nhân tải lên tới 2,80 lần ở mức cao nhất. Bảng so sánh vì vậy chỉ phản ánh TẢI GIAO THÔNG, không phản ánh bối cảnh khai thác.
6. **Đường CHC sử dụng là GIẢ ĐỊNH.** Không có dữ liệu gió (METAR/TAF) ngày 21/12/2026 nên không suy được đường CHC thực tế đang khai thác. Thứ tự chọn: (1) dựng được chuỗi cho cả hai chiều, (2) là chế độ khai thác công bố trong runway_geometry, (3) đến và đi CÙNG CHIỀU, (4) nhiều chuỗi phương thức nhất. Đường CHC khác có thể cho chuỗi dài ngắn khác và do đó tải khác. Riêng Điện Biên buộc phải dùng hai đầu ngược nhau (hạ 35, cất 17) vì bộ PTB RNP công bố chỉ có IAP cho đầu 35 và SID cho đầu 17 — đã ghi cảnh báo trong plan.json.
7. **Phương thức bay cho từng chuyến là quy tắc CHỌN, không phải dữ liệu.** Kế hoạch bay không ghi SID/STAR thực tế được cấp. Mỗi chuyến chọn phương thức có hướng khớp nhất với sân bay đối tác (theo phương vị); không biết toạ độ sân đối tác thì phân bố vòng tròn với seed cố định.
8. **Năm lượt không sinh được kịch bản.** Bốn lượt loại tàu 'ATEC' (không phải mã loại ICAO, không có trong BADA và không có trong bảng ánh xạ) và một lượt đến Vân Đồn: sân này chỉ công bố ILS U 03 là phương thức dẫn đường truyền thống, chưa được nhập bảng mô tả, nên không dựng được chuỗi tiếp cận.
9. **Vân Đồn chỉ có chuyến đi.** Hệ quả của mục trên: ATWI của VVVD chỉ phản ánh một lượt cất cánh.
10. **Không có sân bay Gia Lâm (VVGL).** Kế hoạch bay có 1 lượt cất cánh từ VVGL nhưng dự án không có phương thức bay lẫn ngưỡng đường CHC của sân này.
11. **Mô hình ATWI chưa được duyệt cho KPI.** Vietnam ATWI Default Draft Model đang ở trạng thái 'draft', approvedForKpi = False. Hệ số và ngưỡng có thể còn thay đổi; thứ tự giữa các sân bền hơn trị số tuyệt đối.
12. **Hệ số complexity không nằm trong đặc tả v2.1.** Mô hình có thêm complexityCoeff = 0.15 nhân với mật độ giao thông. Mười ba dòng mẫu của đặc tả gốc khớp chính xác với bốn số hạng bối cảnh mà không cần số hạng này; đây là phần mở rộng của dự án.
13. **Mọi con số của vị trí đài chỉ huy là CẬN DƯỚI.** Bảng tác vụ có 1 mã đơn giá = 0 giây (RUNWAY_VISUAL_SCAN), tức mã đó KHÔNG đóng góp gì vào ATWI. Mã này được gán cho 38/88 vị trí trực, trải 23 cơ sở. RUNWAY_VISUAL_SCAN (nhìn đường CHC bằng mắt, bổ sung 27/12/2026 theo xác nhận của chuyên gia vận hành) chưa có nguồn nào cho thời lượng thật và cũng chưa có luật suy ra số lần từ dữ liệu vết bay, nên đơn giá 0 là CHỖ TRỐNG chứ không phải ước lượng. Hệ quả cho bảng so sánh: sân nào tải nghiêng về phần đài chỉ huy bị tính thiếu nhiều hơn sân nào tải nghiêng về tiếp cận và hiệp đồng, nên thứ hạng giữa hai nhóm đó chưa kết luận được.
14. **Chỉ số ATWI gộp KHÔNG phải mức dùng hết biên chế.** Mẫu số của cột ATWI gộp là atcoOnPosition = 1 KSVKL × 1 giờ, lấy từ mô hình chứ không lấy từ số người trực thực tế. Vì vậy phải đọc là "khối lượng công việc quy ra bao nhiêu KSVKL-giờ": ATWI gộp 120 % nghĩa là việc đo được cần 1,2 người làm liên tục, KHÔNG phải biên chế đã dùng hết 120 %. Hệ quả tốt: thay đổi biên chế không làm xê dịch thứ hạng giữa các sân. Muốn biết mức dùng hết biên chế thì xem bảng tải theo từng vị trí — ở đó mẫu số là atcoCount của chính vị trí đó.
15. **Mỗi vị trí trực khai 01 KSVKL; EC và PLC là hai vị trí riêng.** atwi_positions.json đặt atcoCount = 1 cho tất cả 88 vị trí. Từ 26/12/2026 EC và PLC được khai thành HAI vị trí riêng chứ không phải hai người trên một vị trí: 16 cơ sở có đúng một cặp EC/PLC, và 16/16 cặp mang Y HỆT bộ mã tác vụ. Chỗ hai mã trùng nhau thì ATWI của EC và của PLC BẰNG NHAU — tải không chia đôi, vì mô hình coi cả hai người cùng làm trọn bộ việc. Phân công chi tiết theo MANOP riêng của từng đài chưa được đối chiếu.
16. **Chia vị trí trực chưa đồng nhất giữa các phân khu tiếp cận.** Theo quy tắc của chủ dự án, ba phân khu tiếp cận (Cát Bi–Vân Đồn, Cam Ranh, Phú Quốc) mỗi nơi 01 KSVKL đảm nhiệm tới điểm chuyển giao TWR ở 8 NM. Số vị trí thực tế đang khai báo trong atwi_positions.json: VVCI 4 vị trí/4 KSVKL; VVVD 2 vị trí/2 KSVKL; VVCR 5 vị trí/5 KSVKL; VVPQ 5 vị trí/5 KSVKL. Nguồn khai báo của từng nơi cũng khác nhau: VVCI (user_2026_12_26_ec_plc); VVVD (user_2026_12_26_ec_plc); VVCR (system_seed); VVPQ (system_seed), Hai hệ quả: (a) bảng tải theo vị trí của bốn sân này không so sánh trực tiếp được với nhau; (b) giả định về số người trực lệch nhau tới 2,5 lần (2–5 KSVKL), nên sân chia nhiều vị trí trông nhẹ tải hơn ở bảng mục 5 dù tổng khối lượng công việc như nhau. Cột ATWI gộp ở bảng chính KHÔNG bị ảnh hưởng vì nó tính theo giả định 01 KSVKL làm tất cả. Cách chia nào đúng là quyết định của chủ dự án.
17. **Giờ thực tế.** 2144/2144 chuyến dùng GIỜ THỰC TẾ (ATD/ATA). Số chuyến phải lùi về giờ kế hoạch ETD/ETA: 0. Số chuyến bị kẹp về mốc 0 vì thời điểm thả rơi vào trước 00:00: 0.

Chuyến bị huỷ (CNL) đã loại: 133 dòng.
Sân bay có chuyến nhưng không sinh được kịch bản: 1.
