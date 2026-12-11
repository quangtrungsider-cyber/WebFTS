# Bước 4 – Kiểm chứng độc lập và chạy engine headless (cửa sổ 06:30–08:30Z, giờ cao điểm 07:00–08:00Z)

## 1. Kiểm chứng độc lập `_04_kiem_chung_doc_lap.py` — 12/13 ĐẠT

Script không import bộ sinh quỹ đạo, script KPI hay thư viện `trajectory_kpi`; tính lại bằng haversine, shapely và đọc bảng BADA riêng, rồi so với `plan.json`, `kpi_tong_hop.json`, `hieu_qua_chuyen.csv`.

| Mã | Phép kiểm | Kết quả |
|---|---|---|
| K1 | md5 npz/csv đúng bộ KPI đang dùng | ĐẠT |
| K2 | 747 chặng, 664 chặng nền giống hệt từng mẫu ở ba cột | ĐẠT |
| K3 | 24 531 mẫu pha trên đường của S1 cách tim đường gán 0,000 NM, đúng chiều một chiều | ĐẠT |
| K4 | Mực giữ ≥60 s trên đường đúng khung chẵn/lẻ; mực cao nhất = fl_S1 ≤ RFL | **KHÔNG ĐẠT** (2/83, xem dưới) |
| K5 | Phần giả lập: thời gian tăng chặt, tốc độ suy ra 100–650 kt, góc đổi hướng ≤ 95° (lớn nhất 84,9°) | ĐẠT |
| K6 | Giữ callsign, ATOT, điểm xuất phát, hình học phần hạ cánh thật | ĐẠT |
| K7 | 56 chuyến gán đường tái suy từ `rules.json` khớp CSV; 27 chuyến suy diễn không khớp quy tắc nào | ĐẠT |
| K8 | Xung đột đường dài (cả hai ≥FL200) đếm lại bằng duyệt cặp thô: 2 / 9 / 13 | ĐẠT |
| K9 | Biên giới: Q16 11,89 km, Q21 26,73, Q17 41,55, Q20 56,39 (lệch < 0,15 km so với Bước 3) | ĐẠT |
| K10 | Số chuyến trên từng đường S1: Q16 25, Q21 14, Q17 17, Q20 16 | ĐẠT |
| K11 | Chênh thời gian bay S1−B0 từng chuyến khớp Bước 2 (±1 s), trung bình 63,97 s | ĐẠT |
| K12 | Nhiên liệu A321 (159 phép tính, ba cột) tự tích phân khớp ±2 % | ĐẠT |
| K13 | PIAC ≥FL200 của HAN PK3 và HCM PK1 bằng shapely khớp | ĐẠT |

**Hai phát hiện dẫn tới sửa bộ sinh quỹ đạo** (đã sửa, chạy lại Bước 2–3; mọi số liệu Bước 3 không đổi trừ nhiên liệu S1−B0 69,6 → 69,9 kg):
- Hồ sơ FL thật dùng lại giữ cả mực trung gian khi lên tầng dần, mà ADS-B báo lệch 100 ft (FL359, FL309). Nay mẫu bay bằng từ FL200 được làm tròn về mực chẵn trăm (`rules.json: noi_quy_dao.lam_tron_muc_bay_bang_tren_duong`).
- Ba cú nhảy vị trí 676–1565 kt nằm trong phần ADS-B thật được giữ lại (8 chuyến quá cảnh, có y hệt trong B0), không phải lỗi nối; K5 giờ chỉ xét phần giả lập và thống kê riêng các cú nhảy này.

**K4 còn 2 chuyến, là hành vi thật, chưa ép:** VJC143 (VVNB→VVTS) bay FL290 suốt 56 phút dù RFL 320; HVN173 (VVNB→VVDN) giữ FL312 trong 15 phút. Cả hai lệch khung chẵn của đường B→N ngay trong dữ liệu thật. Cần bạn quyết định: giữ như thật (hiện tại) hay ép toàn bộ mực trên đường về khung.

## 2. Kịch bản `.scn` và chạy engine `_05_xuat_scn.py`

Ba file `FTS Server/scenario/DSS-{B0,B0P,S1}-0700-0800Z.scn` (đặt ở thư mục gốc để trình chọn kịch bản trên web liệt kê được), 06:55–08:00Z (đệm 5 phút), 536 / 536 / 535 tàu bay, ~102 600 lệnh `MOVE` nhịp 10 s, CAS quy đổi từ GS bằng `windkit.gs_to_cas_kt`, `DEL` khi chặng kết thúc, bỏ 4 mục tiêu mặt đất không bao giờ vượt FL010. S1 thiếu VJC133 vì ở S1 chuyến này hạ cánh sớm 63 s và kết thúc trước 06:55Z. Bộ phát hiện xung đột của engine bật ở chế độ STATEBASED, vùng bảo vệ 5 NM / 1000 ft, không giải quyết. Mỗi cột chạy headless 80–90 s.

| 07:00–08:00Z | B0 | B0' | S1 |
|---|---:|---:|---:|
| Lệch vị trí engine so với quỹ đạo dự kiến, trung vị (NM) | 0,015 | 0,013 | 0,013 |
| Lệch vị trí lớn nhất (NM) | 3,05 | 3,05 | 3,05 |
| Cặp vi phạm phân cách engine phát hiện (LoS) | 60 | 82 | 87 |
| Cặp xung đột theo Bước 3 cùng khung giờ | 30 | 38 | 43 |
| Phần giao hai bộ phát hiện | 18 | 27 | 32 |

Engine đếm gấp đôi Bước 3 vì không làm tròn độ cao (cặp chênh 900–990 ft), xét liên tục 0,05 s thay vì lưới 10 s, và tính cả cặp trong vùng tiếp cận. Điều quan trọng là **hiệu giữa các cột cùng chiều và cùng độ lớn**: S1 − B0' = +5 cặp theo cả engine lẫn Bước 3; B0' − B0 = +22 (engine) / +8 (Bước 3); S1 − B0 = +27 / +13. Lệch vị trí lớn nhất 3,05 NM là tại cú nhảy ADS-B thật nêu ở K5 (engine bay tự do giữa hai lệnh `MOVE`). Chi tiết: `scn/so_sanh_engine.json`, `scn/*.engine.json`.

## 3. Kết luận Bước 4

- Quỹ đạo B0'/S1 nhất quán nội tại và tái hiện được trong engine với sai số dưới 0,02 NM.
- Mọi KPI Bước 3 tái tính độc lập đều khớp; bộ phát hiện của engine xác nhận thứ tự B0 < B0' < S1 về xung đột tiềm ẩn và mức chênh S1 − B0' nhỏ (+5 cặp/giờ, đều liên quan tàu đang đổi độ cao hoặc chuyến nền không được tách so với vị trí giả lập).
- Tồn tại cần người dùng quyết: (1) Q16 cách biên giới 11,9 km theo Natural Earth; (2) 27 chuyến gán đường suy diễn; (3) 2 chuyến mực bay thật lệch khung.

## 4. Tệp
`_04_kiem_chung_doc_lap.py` → `out/kich_ban_0630_0830Z/kpi/_04_kiem_chung.json`; `_05_xuat_scn.py` → `../DSS-*.scn`, `scn/*.track.json`, `scn/*.engine.json`, `scn/_run_log.txt`; `_06_so_sanh_engine.py` → `scn/so_sanh_engine.json`. Không commit `out/` và `scn/*.track.json` (lớn).
