# Bước 3 – KPI ba cột B0 / B0' / S1, cửa sổ 05/06/2026 06:30–08:30Z (13:30–15:30 VN)

Sinh bởi `_03_kpi.py` (thư viện `WebATM/server/trajectory_kpi/`), số liệu gốc trong `out/kich_ban_0630_0830Z/kpi/`.
Ba cột: **B0** quỹ đạo ADS-B thật; **B0'** 83 chuyến trục nối lại trên Q1/Q2 bằng đúng cơ chế giả lập; **S1** 83 chuyến trục gán sang Q16 | Q21 | Q17 | Q20. 664 chặng nền giữ quỹ đạo thật ở cả ba cột.
Cột đối chứng công bằng cho S1 là **B0'** (cùng phương pháp nối); hiệu B0'−B0 là "chi phí phương pháp".

## 1. An toàn

| KPI (cửa sổ 2 h) | B0 | B0' | S1 |
|---|---:|---:|---:|
| Xung đột tiềm ẩn <5 NM & <1000 ft, mọi mực (FL≥010) | 88 | 114 | 112 |
| … bỏ cặp cả hai <FL100 (vùng tiếp cận) | 3 | 15 | 16 |
| … cả hai ≥FL200 (đường dài) | 2 | 9 | 13 |
| … đường dài, có chuyến trục tham gia | 0 | 7 | 11 |
| … đường dài, trục với trục | 0 | 4 | 6 |
| Tiệm cận <7 NM giữa hai đường ngược chiều kề nhau (chỉ pha trên đường) | Q1–Q2: 34 | Q1–Q2: 0 | Q16–Q21: 0, Q17–Q20: 0 |

- Hai xung đột đường dài của B0 là chuyến nền với chuyến nền, có mặt ở cả ba cột.
- Toàn bộ xung đột trục–trục đường dài của B0' và S1 xảy ra khi ít nhất một tàu đang lấy/giảm độ cao (nối vào hoặc rời đường), cách ngang 0,6–4,6 NM, kéo dài 10–40 s. S1 nhiều hơn B0' 2 sự kiện trục–trục và 4 sự kiện trục–nền: các đường mới đi qua chỗ chuyến nền thật đang bay, mà chuyến nền đã được KSVKL tách so với vị trí *thật* của chuyến trục chứ không phải vị trí giả lập.
- Tiệm cận 7 NM bằng 0 ở S1 là hệ quả xây dựng (pha trên đường bám đúng tim đường, cự ly 8 NM); con số 34 của B0 là quỹ đạo thật Q1/Q2 bay tắt.
- Đã làm tròn FL của mẫu bay bằng về mực gần nhất trước khi so sánh (ADS-B báo hai tàu FL330/FL340 chênh 900–990 ft); số đếm trên FL thô ghi kèm trong JSON (91 / 112 / 109).

**Biên giới Lào–Campuchia** (Natural Earth 1:10m, sai số ~1–2 km, không phải biên pháp lý), khoảng cách nhỏ nhất của tim đường:

| Đường | Q16 | Q21 | Q17 | Q20 | Q2 hiện hữu | Q1 hiện hữu |
|---|---:|---:|---:|---:|---:|---:|
| km | **11,86** | 26,67 | 41,44 | 56,25 | 20,69 | 55,27 |

Q16 **dưới ngưỡng 13,7 km** tại 15°15'10"N 107°46'31"E, đoạn MEVOK–ADGAG. Kiểm tra chéo bằng haversine tới đỉnh đường biên: 11,89 km. Cần đối chiếu với đường biên giới chính thức trước khi kết luận.

## 2. Năng lực và tải

Số chuyến trục trên từng đường (pha trên đường, FL≥200):

| | Q1 | Q2 | Q16 | Q21 | Q17 | Q20 |
|---|---:|---:|---:|---:|---:|---:|
| B0' chuyến / 2 h | 31 | 42 | | | | |
| B0' giờ cao điểm 07–08Z | 21 | 25 | | | | |
| B0' đồng thời tối đa | 15 | 17 | | | | |
| S1 chuyến / 2 h | | | 25 | 14 | 17 | 16 |
| S1 giờ cao điểm 07–08Z | | | 19 | 11 | 10 | 13 |
| S1 đồng thời tối đa | | | 12 | 7 | 9 | 9 |

Đoạn đông nhất S1: Q16 PILAB–OKINU và OKINU–DZUKU, 23 chuyến/2 h (19 trong giờ cao điểm). Chi tiết từng đoạn: `mat_do_doan.csv`.

Phân khu (polygon KMZ cho HAN PK1–4; polygon ENR 2.1 đơn giản hoá kèm dải mực bay cho HCM): PIAC và lượt vào **không đổi hoặc lệch ±1–2** giữa ba cột. Khác biệt đáng kể duy nhất là phút-tàu bay: S1 so với B0 tăng ở HAN PK2 (+37 phút) và HCM PK2 (+36 phút), giảm ở HCM PK6 (−16 phút). Chỉ số tải (giây nhiệm vụ theo trọng số ATWI trong 15 phút nặng nhất) S1/B0 nằm trong 0,99–1,10, cao nhất HCM PK6 (1,10) và HAN PK2 (1,05). Tỷ lệ mẫu đang đổi độ cao trên FL200: 16,9 % (B0) và 16,8 % (B0', S1). Bảng đầy đủ: `phan_khu.csv`.

## 3. Hiệu quả (83 chuyến trục; nhiên liệu BADA 3 cho 78 chuyến có loại tàu bay, HFE cho 75 chuyến có đủ ADEP/ADES)

Trung bình mỗi chuyến:

| | S1 − B0' | B0' − B0 | S1 − B0 |
|---|---:|---:|---:|
| Thời gian bay (s) | +10 (trung vị +4) | +53 | +64 |
| Quãng đường (NM) | +1,3 | +5,2 | +6,5 |
| Nhiên liệu (kg) | +1,5 | +68 | +70 |
| CO₂ (kg, ×3,16) | +4,6 | +215 | +220 |
| HFE (điểm %) | +0,19 | +1,11 | +1,31 |

Theo cặp sân bay, S1 so với B0' (thời gian / nhiên liệu):

| Cặp | n | Δt (s) | Δ nhiên liệu (kg) | HFE B0 / B0' / S1 (%) |
|---|---:|---:|---:|---|
| VVNB → VVTS | 10 | −26 | −32 | 14,8 / 15,4 / 14,9 |
| VVTS → VVNB | 8 | −36 | −50 | 14,9 / 16,9 / 16,1 |
| VVNB → VVDN | 6 | +58 | +53 | 13,0 / 13,0 / 15,1 |
| VVDN → VVNB | 8 | +9 | +7 | 15,8 / 15,2 / 15,5 |
| VVDN → VVTS | 3 | −2 | −3 | 20,9 / 18,3 / 18,2 |
| VVTS → VVDN | 3 | −5 | −1 | 10,2 / 14,2 / 14,0 |

Trục Hà Nội–Tân Sơn Nhất lợi khoảng nửa phút mỗi chuyến nhờ Q21/Q16 thẳng hơn Q1/Q2; Hà Nội → Đà Nẵng tốn gần một phút vì Q17 nằm xa Đà Nẵng hơn Q1. Chi tiết từng chuyến: `hieu_qua_chuyen.csv`.

## 4. Giới hạn của kết quả

1. Quỹ đạo B0' và S1 không có can thiệp của KSVKL; chuyến nền giữ nguyên quỹ đạo thật nên không "tránh" chuyến trục giả lập. Xung đột là *tiềm ẩn*, dùng để so sánh tương đối.
2. Số chuyến nhỏ (83 trục, 2 giờ): chênh lệch 2–4 sự kiện hoặc vài chục giây chưa đủ kết luận thống kê; cần lặp cho cửa sổ khác hoặc ngày khác.
3. Nhiên liệu BADA nội suy theo FL với khối lượng danh định, không hiệu chỉnh gió.
4. Chỉ số tải phân khu là tổng giây nhiệm vụ theo trọng số `atwi_task_index.json`, không phải % tải KSVKL.
5. 27 chuyến gán đường theo quy tắc suy diễn (`chuyen_truc.csv`, cột `can_xac_nhan_quy_tac`) chưa được xác nhận.

## 5. Tệp

- `_03_kpi.py`; thư viện `WebATM/server/trajectory_kpi/` (`lay_mau.py`, `xung_dot.py`, `phan_khu.py`, `hieu_qua.py`, `bien_gioi.py`)
- `data/bien_gioi_natural_earth_10m.geojson` (trích VNM/LAO/KHM từ `ne_10m_admin_0_countries`, tải 2026-12-11)
- `out/kich_ban_0630_0830Z/kpi/`: `kpi_tong_hop.json`, `xung_dot_{B0,B0p,S1}.csv`, `tiem_can_{B0,B0p,S1}.csv`, `phan_khu.csv`, `mat_do_doan.csv`, `hieu_qua_chuyen.csv`, `_03_log.txt`
- `rules.json` bổ sung `nguong_kpi.xu_ly_nhieu_do_cao`
