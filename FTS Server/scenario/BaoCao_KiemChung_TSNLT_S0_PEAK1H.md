# Báo cáo kiểm chứng — TSNLT-S0-PEAK1H

**Kịch bản S0 rút gọn 1 giờ cao điểm** (ngày lập: 2026-12-16).
Decision-support / Non-operational.

## 1. Mục đích và nguồn gốc

Người dùng yêu cầu "dựa vào kịch bản vvts52v3nm tạo kịch bản S0". Vì S0 theo
định nghĩa (báo cáo TGĐ 16/12/2026) **bắt buộc dùng lịch bay thật từ vết giám
sát**, không thể giữ lịch nhân tạo 52 chuyến/giờ của `vvts52v3nm`. Phương án
được người dùng chốt: **trích đúng 60 phút cao điểm THẬT** từ kịch bản đối
chứng `TSNLT-S0V-20261125.scn` (dựng từ vết ASTERIX CAT062 của ACC Hồ Chí
Minh, ngày 25/11/2026), kế thừa từ `vvts52v3nm` phạm-vi-1-giờ-chạy-nhanh và
mục đích đối chiếu STCA.

Điểm then chốt: nguồn `TSNLT-S0V` **đã có sẵn** ZONER 3 / ZONEDH 1000 /
DTLOOK 300 — cùng ngưỡng cảnh báo 3 NM / 1000 ft như `vvts52v3nm` — nên bộ
thiết lập được **giữ nguyên 100%** (không thêm ASAS ON/RSZONER để không làm
lệch hành vi so với bản 24 giờ; RESO OFF = chỉ cảnh báo, không tự tránh).

## 2. Bộ file

| File | Vai trò |
|---|---|
| `tsnlt_s0_peak1h_rules.json` | Quy tắc + điều khoản nguồn (không bịa số liệu) |
| `_gen_tsnlt_s0_peak1h.py` | Generator tất định (không ngẫu nhiên, không seed) |
| `TSNLT-S0-PEAK1H.scn` | Kịch bản: 598 dòng, 45 lượt |
| `TSNLT-S0-PEAK1H.plan.json` | Danh sách tàu trích + mốc CRE mới |
| `_verify_tsnlt_s0_peak1h.py` | Kiểm chứng độc lập 12 mục |

Chạy: `IC TSNLT-S0-PEAK1H`

## 3. Cửa sổ cao điểm được chọn

- Định nghĩa: cửa sổ trượt 3.600 s chứa **nhiều lệnh CRE nhất** (mốc tạo tàu
  = mốc đo được từ vết: chuyến hạ qua ranh 40 NM, chuyến cất rời đất).
- Kết quả: `t0 = 43.061,40 s` giờ-sim nguồn = **15:57:41–16:57:41 giờ VN**
  ngày 25/11/2026 — **45 lượt (25 hạ / 20 cất)**, cửa sổ 60 phút đông nhất
  của cả ngày (nền ngày: 671 lượt, trung bình ~28 lượt/giờ).
- Đối chiếu thú vị với `vvts52v3nm`: 45 lượt thật/giờ sát đỉnh 49 lượt/giờ
  của ngày 24/02/2026 trong báo cáo TGĐ, thấp hơn mức ép 52 của bản demo.

## 4. Quy tắc trích (tóm tắt — đầy đủ trong rules.json)

1. Lấy mọi tàu có mốc CRE trong `[t0, t0+3600)`; mang theo **toàn bộ** lệnh
   của tàu (CRE + ADDWPT + LNAV + VNAV — khảo sát nguồn cho thấy mọi lệnh của
   một tàu nằm trọn trong 1 giây sau CRE).
2. Thời gian dịch `t − t0`, giữ nguyên phần thập phân; **phần lệnh sau dấu
   `>` giữ nguyên văn từng ký tự**.
3. 93 dòng thiết lập (DTMULT, CDMETHOD STATEBASED, RESO OFF, ZONER/ZONEDH,
   DTLOOK, TRAILS, 86 DEFWPT) giữ nguyên văn, đúng thứ tự.
4. Hoàn toàn tất định — không ngẫu nhiên; mọi máy sinh ra cùng kết quả.
5. Không hiệu chuẩn lại: các khống chế trong nguồn là **trung vị đo được từ
   vết 6 ngày** (đã hiệu chuẩn ở khâu dựng S0V), phép trích không làm thay
   đổi quan hệ thời gian giữa các chuyến trong cửa sổ.

## 5. Kết quả kiểm chứng — 12/12 mục ĐẠT

Script kiểm chứng **độc lập** với generator: tự đọc rules + nguồn, tính lại
cửa sổ cực đại bằng **two-pointer** (generator dùng quét toàn phần — hai
thuật toán khác nhau cho cùng kết quả), so khớp từng dòng.

| # | Mục | Kết quả |
|---|---|---|
| 1 | Cửa sổ cao điểm (thuật toán độc lập) | t0 = 43.061,40 s / 45 lượt — khớp plan |
| 2 | Tập tàu trích | 45/45, không thiếu không thừa |
| 3 | Nguyên văn từng dòng | 488 dòng; 0 sai nội dung, 0 sai giờ (dung sai 5 ms) |
| 4 | Thiết lập giữ nguyên | 93/93 dòng khớp thứ tự + nội dung |
| 5 | DEFWPT đủ cho điểm TS* | 28/28 điểm dùng đều có định nghĩa |
| 6 | Mốc CRE trong cửa sổ | đầu 0,00 s — cuối 3.585,40 s |
| 7 | Cơ cấu hạ/cất | 25 hạ / 20 cất (đếm độc lập theo waypoint TSTD) |
| 8 | Cấu trúc block | 45/45 block bắt đầu bằng CRE |
| 9 | Mô phỏng chạy trọn (headless 6.000 s) | ĐẠT — dừng đúng 6.000,0 s |
| 10 | Số tàu xuất hiện trong mô phỏng | 45/45 |
| 11 | Tàu kẹt trên không (gs<5 kt >120 s khi >100 ft) | 0 tàu |
| 12 | Tàu ĐẾN về tới đường CHC (<150 ft) | 25/25 |

## 6. Bẫy gặp phải khi kiểm chứng (ghi lại cho người sau)

- **Mô phỏng in-process treo tại simt = 0**: gọi `bs.init()` từ script nằm
  trong `scenario/` (dù đã `os.chdir` về `FTS Server` trước khi import) làm
  engine đọc `settings.cfg` ở HOME và kịch bản không nạp được. Khắc phục:
  chạy phần mô phỏng trong **tiến trình con riêng** với `cwd="FTS Server"`,
  truyền đường dẫn qua biến môi trường (`PYTHONUTF8=1`) — đúng pattern
  `kiem_tra_moi_truong.py` mục 9 và khuyến nghị 4.5 của hướng dẫn.
- Khối `@meta` (trình Quản lý kịch bản) do generator tự ghi — tái sinh không
  mất metadata; toàn dòng `#` nên không ảnh hưởng lệnh (mục 3 đã chứng minh
  488 dòng lệnh nguyên văn).

## 7. Giới hạn sử dụng

- Đây là bản **thử nhanh / đối chiếu STCA**, không thay thế KPI nền chính
  thức: KPI S0 công bố vẫn lấy từ bản 24 giờ (`TSNLT-S0V-20261125`, và mốc đã
  chốt 24/02/2026: 1.058 chuyến, ARR 88,73% / TMC 84,86%).
- Tàu tạo trong 60 phút đầu nhưng mô phỏng cần ~100 phút để chuyến cuối hoàn
  thành (kiểm chứng chạy tới 6.000 s).
- Cửa sổ gắn với ngày 25/11/2026; khi có vết ngày khác (24/02...) chỉ cần đổi
  `kich_ban_goc` trong rules và chạy lại — toàn bộ quy trình tái lập được.

## 8. Vòng hiệu chỉnh theo phản ánh người dùng (16/12/2026, chiều)

Người dùng quan sát: tàu "hạ ngược chiều CHC" và HVN1832/SPQ1970 "nằm lại trên
CHC sau hạ cánh". Chẩn đoán bằng vết mô phỏng, 3 nguyên nhân tách bạch:
1. **Khống chế độ cao nhiễm** (TP08 14.150 ft tại IAF cách 30 NM → 376–392
   ft/NM) → kẹp 18 điểm về ≤300 ft/NM trên 3.000 ft (`hieu_chinh_kha_thi`).
2. **Khúc quặt ~160° tại điểm thưa** (TS484→TS426→TS424): engine cắt góc
   fly-by R·tan(Δ/2) tới 8–13 NM → thiếu quãng → lao 3.800–5.400 fpm → trượt
   TSTD → quay đầu/nằm lại CHC → bọc **FLYOVER/FLYBY** 14 điểm quặt >100°.
3. **Hụt bắt điểm khi lăn** (HVN215 lăn qua TSTD lệch 0,18 NM ở 144 kt) →
   **DEL hẹn giờ** cho từng tàu đến (CRE + ước lượng hành trình + 180 s).

Kết quả cuối: **V1 12/12 ĐẠT** (trích nguyên văn, hiệu chỉnh khớp khai báo
18/18 + FLYOVER 28/28 + DEL lọc đúng) và **V2 11/11 ĐẠT** (bám SID/STAR công
bố 170/170 + 158/158 điểm; XTK 45/45 ≤2,5 NM; BADA leo/xuống/CAS/chạm bánh/
tiếp cận ổn định/không quay đầu/được xoá sau hạ cánh).

Ba phát hiện `can_xac_nhan` ghi trong rules để đối chiếu với đơn vị thiết kế:
`hieu_chinh_kha_thi` (18 điểm), `diem_lech_cong_bo` (TS442 1,69 / TS432 1,53 /
ANSUP 1,01 / VIKEP 0,86 / X026 0,46 NM so hình học KMZ hiện hành), và
`vuot_rocd_engine` (A21N leo vượt bảng PTF ~41% — đặc tính engine, cùng lớp
vấn đề kẹp hiệu năng BlueSky trong báo cáo TGĐ mục I.2).

## 9. Tách giờ VVR19 khỏi baseline (17/12/2026, người dùng chốt)

Phân bố cửa vào theo giờ của cả ngày 25/11 cho thấy giờ 16h VN (cửa sổ cao
điểm cũ, 45 lượt) có **AC=6 / ANSUP=8 / MISAN=2 — đỉnh tuyệt đối cả ngày của
luồng vòng qua AC/Biên Hoà**, dấu hiệu đặc trưng giờ quân sự VVR19 hoạt động
(`can_xac_nhan`: chờ NOTAM/log hiệp đồng xác nhận). Theo chỉ đạo người dùng:
- **TSNLT-S0-PEAK1H** (baseline) đổi quy tắc: cửa sổ đông nhất **không chứa
  chuyến vào qua AC/MISAN** → 13:21–14:21 VN, 43 lượt (24 hạ / 19 cất);
  kiểm chứng lại **V1 12/12 + V2 11/11 ĐẠT** (TS462 và 4 tàu A32x bổ sung vào
  hai mục phát hiện `can_xac_nhan` sẵn có trong rules).
- Bản 16h VN giữ nguyên thành **TSNLT-S0-VVR19ON-1H** — mốc đối chứng hiện
  hành của tình huống VVR19 On, dùng so sánh với kịch bản S2 (concept mới
  MEPUS + PMS) sau này.
