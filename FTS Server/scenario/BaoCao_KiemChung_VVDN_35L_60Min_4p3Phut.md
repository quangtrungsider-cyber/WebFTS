# Báo cáo kiểm chứng — VVDN-35L-ONLY-60MIN-4P3PHUT

**Yêu cầu:** "Dựa vào kịch bản 5 phút, tạo kịch bản tương tự 1 giờ nhưng giãn cách 4,3 phút tại CADAS."
**Ngày:** 05/12/2026 · **Seed:** 20261204 · **Chưa commit**

| Vai trò | Tệp |
|---|---|
| Quy tắc | `vvdn_35l_60min_4p3phut_rules.json` (sao từ bản 5 phút; chỉ khác gián cách và tên) |
| Generator / hiệu chuẩn / kiểm chứng | dùng chung với bản 5 phút, chạy với `--rules=vvdn_35l_60min_4p3phut_rules.json` |
| Đầu ra | `VVDN-35L-ONLY-60MIN-4P3PHUT.scn` (4 854 lệnh), `.plan.json`, `.calib.json` |

Bản này giống bản 5 phút ở:
- 26 chuyến, callsign, loại tàu, SID/STAR (kể cả 3 thủ tục thay thế);
- hạ tầng sân bay, ba pha lên đường CHC, điều kiện chạy đà;
- cách tàu đến xuất hiện: tàu đầu tiên tại CADAS, mỗi tàu sau trên STAR tại điểm cách CADAS đúng một giãn cách bay, đúng lúc tàu trước qua CADAS.

Chi tiết các điểm chung xem `BaoCao_KiemChung_VVDN_35L_60Min_5Phut.md`.

## I. Tham số khác bản 5 phút

| | Bản 5 phút | Bản này |
|---|---|---|
| Giãn cách tại CADAS | 300 s | **258 s** (4,3 phút) |
| Giãn cách bắt đầu chạy đà | 300 s | **258 s** (đã xác nhận) |
| Điểm xuất hiện của tàu sau | cách CADAS 300 s bay | cách CADAS **258 s** bay |
| Độ dài kịch bản | ~1 giờ 15 phút | **~1 giờ 6 phút** (tàu đi cuối chạy đà 01:06:21) |

**Giãn cách cất cánh:** 258 s, cùng nhịp với giãn cách tại CADAS, để tàu đến và tàu đi xen kẽ như bản 5 phút. Anh/chị đã xác nhận giữ 258 s ngày 05/12/2026.

## II. Kết quả kiểm chứng

> **28 mục: 26 ĐẠT, 0 không đạt, 2 mục số liệu (B7, B11).** Kiểm chứng độc lập, chạy mô phỏng thật.

| | Yêu cầu | Đo trong mô phỏng |
|---|---|---|
| Tàu đến đầu tiên xuất hiện tại CADAS | có | THA594, qua CADAS ngay |
| Tàu sau xuất hiện trên STAR (lệch ≤ 50 m) | 11/11 | **11/11**: LATOM/CAHEO/PAPRA/VILOT/SADIN trước DOTEN, BUNTA 2M trước ZATON |
| Xuất hiện đúng lúc tàu trước qua CADAS | ± 5 s | **+1 s** cả 11 tàu |
| Bay từ nơi xuất hiện tới CADAS | 258 ± 5 s | **257 s** |
| Giãn cách tại CADAS | 258 ± 5 s | **258 s** (11 khoảng) |
| Giãn cách bắt đầu chạy đà | 258 s | **258 s** (13 khoảng) |
| Tàu đi rời hết 35L trước khi tàu đến sau qua ngưỡng | có | dự trữ nhỏ nhất **29 s** (HVN141 trước SIA176) |
| Chạy đà sau khi đuôi tàu đến vượt mốc thoát ly ≥ 30 s | có | nhỏ nhất **+36 s** (SPQ963 sau KHV842) |
| Xung đột trên cùng đường lăn | 0 | **0** |
| Đối đầu trên E | không | không; 6 tàu đi lăn tuyến D |
| Đi qua nhau trên hai đường lăn song song (B11) | số liệu | không có lần nào |
| Phân cách trên không | 3 NM hoặc 1000 ft | đạt; sát nhất 7,5 NM khi chênh cao dưới 1000 ft |
| Hạ cánh liên tiếp | ≥ 3 NM | **10,9–13,4 NM** |
| Chiếm dụng 35L của tàu đến | ≤ 120 s | 51–77 s |
| Tàu đi lên tới mức bay cuối SID | 14/14 | **14/14** |

**Lưu ý về nhịp dày:** dự trữ "tàu đi rời hết 35L trước khi tàu đến sau qua ngưỡng" giảm từ 70 s (bản 5 phút) xuống **29 s**. Kịch bản vẫn đạt, nhưng gần giới hạn của việc khai thác hỗn hợp một đường CHC ở nhịp này.

## III. Điều chỉnh mặt đất riêng của bản này

Ở nhịp 4,3 phút, tàu đi rời bến 26 thường gặp tàu đến vừa thoát ly qua G4 rẽ vào E. Generator đã được sửa để kiểm tra cả **ngã E4**, không chỉ đoạn E phía bắc (xem mục IV của báo cáo 5 phút). Kết quả:

| Tàu đi | Tuyến | Rời bến sớm hơn | Vì gặp |
|---|---|---|---|
| BAV148 | D | 15 s | THA594 |
| VJC729 | D | 45 s | SPQ929 |
| HKE559 | D | 30 s | VJC5885 |
| VJC520 | D | 45 s | VAG200 |
| KHV841 | D | 0 | TTW551 |
| AIQ639 | D | 0 | SIA176 |

"Rời bến sớm hơn" nghĩa là tàu đi chờ lâu hơn ở điểm chờ trước 35R. Giờ chạy đà không đổi.

## IV. Lịch bay

| Dòng | Tàu đến | Loại | STAR | Xuất hiện | Qua CADAS | Chạm bánh | Thoát ly |
|---|---|---|---|---|---|---|---|
| 1 | THA594 | A320 | PAPRA 2K | 00:00:00 (tại CADAS) | 00:00:01 | 00:08:09 | G4 |
| 3 | HVN140 | A321 | LATOM 2K | 00:00:01 | 00:04:19 | 00:12:16 | G6 |
| 5 | SPQ929 | A21N | LATOM 2K | 00:04:19 | 00:08:37 | 00:16:21 | G4 |
| 7 | VJC519 | A21N | CAHEO 2K | 00:08:37 | 00:12:55 | 00:20:39 | G6 |
| 9 | VJC5885 | A321 | BUNTA 2M | 00:12:55 | 00:17:13 | 00:25:10 | G4 |
| 11 | AIQ638 | A320 | PAPRA 2K | 00:17:13 | 00:21:31 | 00:29:32 | G6 |
| 13 | VAG200 | A321 | CAHEO 2K | 00:21:31 | 00:25:49 | 00:33:46 | G4 |
| 15 | KHV842 | AT76 | VILOT 2K | 00:25:49 | 00:30:07 | 00:38:22 | G6 |
| 17 | TTW551 | A20N | BUNTA 2M | 00:30:07 | 00:34:25 | 00:42:26 | G4 |
| 19 | HVN187 | A20N | CAHEO 2K | 00:34:25 | 00:38:43 | 00:46:44 | G6 |
| 21 | SIA176 | B38M | LATOM 2K | 00:38:43 | 00:43:01 | 00:50:28 | G4 |
| 23 | TLM164 | B738 | SADIN 2K | 00:43:01 | 00:47:19 | 00:55:13 | G6 |

| Dòng | Tàu đi | Loại | SID | Rời bến | Tuyến | Chạy đà |
|---|---|---|---|---|---|---|
| 2 | HVN180 | A20N | VIDEN 2G | 00:00:18 | E | 00:10:27 |
| 4 | VAG204 | A321 | VIDEN 2G | 00:04:25 | E | 00:14:45 |
| 6 | BAV148 | A321 | VIDEN 2G | 00:07:43 | D | 00:19:03 |
| 8 | VJC633 | A21N | SADIN 1G | 00:12:48 | E | 00:23:21 |
| 10 | VJC729 | A321 | SADIN 1G | 00:16:02 | D | 00:27:39 |
| 12 | SJX704 | A21N | BUNTA 2G | 00:21:41 | E | 00:31:57 |
| 14 | HKE559 | A20N | BUNTA 2G | 00:24:53 | D | 00:36:15 |
| 16 | SPQ963 | A21N | SADIN 1G | 00:30:31 | E | 00:40:33 |
| 18 | VJC520 | A321 | VIDEN 2G | 00:33:18 | D | 00:44:51 |
| 20 | HVN141 | A321 | SADIN 1G | 00:38:53 | E | 00:49:09 |
| 22 | KHV841 | A320 | PAPRA 2G | 00:42:05 | D | 00:53:27 |
| 24 | SPQ934 | A21N | SADIN 1G | 00:47:22 | E | 00:57:45 |
| 25 | AIQ639 | A320 | PAPRA 2G | 00:50:12 | D | 01:02:03 |
| 26 | VAG212 | A321 | VIDEN 2G | 00:55:02 | E | 01:06:21 |

## V. Chạy lại

```powershell
cd "D:\Coding\WebFTS\FTS Server\scenario"
..\..\.venv\Scripts\python.exe -X utf8 _calib_vvdn_35l_5phut.py --rules=vvdn_35l_60min_4p3phut_rules.json
..\..\.venv\Scripts\python.exe -X utf8 _verify_vvdn_35l_5phut.py --rules=vvdn_35l_60min_4p3phut_rules.json
```

Hiệu chuẩn được khởi tạo từ hồ sơ bay STAR đo ở bản 5 phút (cùng chuyến, cùng loại tàu, cùng STAR). Sau đó toàn bộ được đo lại trong mô phỏng và hội tụ sau 3 vòng.
