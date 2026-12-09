# Báo cáo kiểm chứng — VVDN-35L-ONLY-60MIN-5PHUT (bản sửa lần 2)

**Kịch bản:** chỉ dùng đường CHC 35L cho cả cất và hạ cánh. 26 chuyến lấy theo `Kịch bản/Bang_dieu_chinh_gio_bay.docx`.
**Ngày:** 05/12/2026 · **Seed:** 20261204 · **Chưa commit**
**Kịch bản cùng họ:** `VVDN-35L-ONLY-60MIN-4P3PHUT`, xem `BaoCao_KiemChung_VVDN_35L_60Min_4p3Phut.md`.

| Vai trò | Tệp |
|---|---|
| Quy tắc | `vvdn_35l_60min_5phut_rules.json` |
| Generator (dùng chung cho bản 4,3 phút) | `_gen_vvdn_35l_5phut.py`, `_star_vvdn.py` |
| Hiệu chuẩn | `_calib_vvdn_35l_5phut.py` |
| Kiểm chứng độc lập | `_verify_vvdn_35l_5phut.py` |
| Đầu ra | `VVDN-35L-ONLY-60MIN-5PHUT.scn` (4 854 lệnh), `.plan.json`, `.calib.json` |

---

## I. Những gì đã sửa theo ý kiến anh/chị

### 1. Nơi tàu đến xuất hiện

| | Bản trước | Bản này |
|---|---|---|
| Tàu đến đầu tiên (THA594) | xuất hiện ở IAF (PAPRA), bay hết STAR | **xuất hiện tại CADAS** |
| Mỗi tàu sau | xuất hiện ở IAF | **xuất hiện trên STAR của chính nó, tại điểm cách CADAS đúng 5 phút bay**, đúng lúc tàu trước qua CADAS |

Điểm "cách CADAS 5 phút bay" của từng tàu được đo trong mô phỏng, không tự đặt:
1. Vòng hiệu chuẩn đầu cho tàu bay hết STAR từ IAF và ghi lại hồ sơ bay thật: cự ly dọc STAR, thời gian, độ cao, CAS.
2. Lấy điểm tàu có mặt 300 s trước khi qua CADAS.
3. Các vòng sau dịch điểm đó dọc STAR cho tới khi thời gian bay tới CADAS đúng 300 s.

Độ cao và tốc độ lúc xuất hiện là giá trị tàu thực sự có tại điểm đó trong hồ sơ bay.

| STAR | Xuất hiện trước điểm | Tàu |
|---|---|---|
| LATOM 2K | VIDAN | HVN140, SPQ929, SIA176 |
| CAHEO 2K | TAWAN | VJC519, VAG200, HVN187 |
| BUNTA 2M | ZATON | VJC5885, TTW551 |
| PAPRA 2K | VIDAN (lùi ra mép vùng cấm, xem dưới) | AIQ638 |
| VILOT 2K | DOTEN | KHV842 |
| SADIN 2K | VIDAN | TLM164 |

**Trường hợp AIQ638.** Điểm "5 phút trước CADAS" của AIQ638 rơi vào khoảng 300–500 m ngay trước VIDAN. Đã đo bằng 17 bản sao AIQ638 tạo ở các vị trí khác nhau: trong khoảng đó, FMS của BlueSky lúc thì chuyển ngay sang điểm kế tiếp, lúc thì không. Điều này tùy vào giờ tạo tàu, và thời gian tới CADAS nhảy 11–17 s nên hiệu chuẩn không hội tụ. Cách xử lý: không cho tàu xuất hiện trong vùng 600 m ngay trước một điểm STAR. AIQ638 được lùi ra mép vùng, bay tới CADAS mất 302,5 s, và xuất hiện sớm hơn lúc tàu trước qua CADAS **3 s**. Giờ qua CADAS vẫn đúng.

### 2. Tàu hạ cánh dừng trước 35R, không lăn về bến

**Nguyên nhân:** log WebATM ghi lúc 18:24:10 đã chạy `IC VVDN-35L-ONLY-60MIN-5PHUT_HIEUCHUAN`. Đó là **bản hiệu chuẩn nội bộ**, không phải kịch bản chính. Trong bản hiệu chuẩn, tàu đến cố ý không có lệnh lăn về bến, nên đứng lại ở điểm chờ giữa 35L và 35R. Trong kịch bản chính, tàu đến lăn qua 35R về bến 26/11. Vết mô phỏng xác nhận cả 12 tàu đều tới bến.

**Đã sửa:** công cụ hiệu chuẩn giờ **xóa bản `_HIEUCHUAN` ngay sau khi đo xong**, nên nó không còn trong danh sách kịch bản trên web. Bản `VVDN-35L-ONLY-2CAP-DROUTE_HIEUCHUAN` còn sót từ trước đã được chuyển vào `Backup/`.

---

## II. Kết quả kiểm chứng

> **28 mục: 26 ĐẠT, 0 không đạt, 2 mục số liệu (B7, B11).** Kết quả có được từ mô phỏng BlueSky thật (BADA 3.16).

| | Yêu cầu | Đo trong mô phỏng |
|---|---|---|
| Tàu đến đầu tiên xuất hiện tại CADAS (A3, B19) | có | THA594 xuất hiện tại CADAS, qua CADAS ngay (0 s) |
| Tàu sau xuất hiện trên STAR, lệch tuyến ≤ 50 m (A3) | 11/11 | **11/11** |
| Tàu sau xuất hiện đúng lúc tàu trước qua CADAS (B19) | ± 5 s | **−3 … +1 s** |
| Thời gian bay từ nơi xuất hiện tới CADAS (B19) | 300 ± 5 s | **300–302 s** |
| Giãn cách tại CADAS (B12) | 300 ± 5 s | **299–301 s** (11 khoảng) |
| Giãn cách bắt đầu chạy đà (B14) | 300 s | **300 s** (13 khoảng) |
| Bay theo STAR từ nơi xuất hiện (B17) | ≤ 2 NM mỗi điểm | xa nhất **1,83 NM** (TLM164 tại DOTEN, vòng fly-by) |
| Tàu đi rời hết 35L trước khi tàu đến sau qua ngưỡng (B15) | có | dự trữ nhỏ nhất **70 s** |
| Chạy đà sau khi đuôi tàu đến vượt mốc thoát ly ≥ 30 s (B8) | có | nhỏ nhất **+36 s** |
| Xung đột trên cùng đường lăn (B3) | 0 | **0** |
| Đối đầu trên E (B10) | không | không; 6 tàu đi lăn tuyến D |
| Phân cách trên không (B16) | 3 NM hoặc 1000 ft | đạt; sát nhất **3,8 NM / 996 ft** (VJC633–TTW551) |
| Hạ cánh liên tiếp (B18) | ≥ 3 NM | **13,2–15,7 NM** |
| Tàu đi lên tới mức bay cuối SID (B9) | 14/14 | **14/14** |

Cặp VJC633–TTW551 ở bản trước chỉ đạt sát ngưỡng (3,0 NM). Bản này đạt rộng hơn (3,8 NM): lịch dịch sớm hơn nên hai tàu không còn gặp nhau ở cùng chỗ như trước.

---

## III. Lịch bay

Kịch bản dài **khoảng 1 giờ 15 phút**: tàu đi cuối là VAG212, bắt đầu chạy đà lúc 01:15:27.

| Dòng | Tàu đến | Loại | STAR | Xuất hiện | Qua CADAS | Chạm bánh | Thoát ly |
|---|---|---|---|---|---|---|---|
| 1 | THA594 | A320 | PAPRA 2K | 00:00:00 (tại CADAS) | 00:00:01 | 00:08:09 | G4 |
| 3 | HVN140 | A321 | LATOM 2K | 00:00:01 | 00:05:01 | 00:12:57 | G6 |
| 5 | SPQ929 | A21N | LATOM 2K | 00:05:01 | 00:10:01 | 00:17:44 | G4 |
| 7 | VJC519 | A21N | CAHEO 2K | 00:10:01 | 00:15:01 | 00:22:45 | G6 |
| 9 | VJC5885 | A321 | BUNTA 2M | 00:15:01 | 00:20:01 | 00:27:59 | G4 |
| 11 | AIQ638 | A320 | PAPRA 2K | 00:19:58 | 00:25:01 | 00:33:03 | G6 |
| 13 | VAG200 | A321 | CAHEO 2K | 00:25:01 | 00:30:01 | 00:37:58 | G4 |
| 15 | KHV842 | AT76 | VILOT 2K | 00:30:01 | 00:35:01 | 00:43:16 | G6 |
| 17 | TTW551 | A20N | BUNTA 2M | 00:35:01 | 00:40:01 | 00:48:03 | G4 |
| 19 | HVN187 | A20N | CAHEO 2K | 00:40:01 | 00:45:01 | 00:53:02 | G6 |
| 21 | SIA176 | B38M | LATOM 2K | 00:45:01 | 00:50:01 | 00:57:27 | G4 |
| 23 | TLM164 | B738 | SADIN 2K | 00:50:01 | 00:55:01 | 01:02:53 | G6 |

| Dòng | Tàu đi | Loại | SID | Rời bến | Tuyến | Chạy đà |
|---|---|---|---|---|---|---|
| 2 | HVN180 | A20N | VIDEN 2G | 00:00:18 | E | 00:10:27 |
| 4 | VAG204 | A321 | VIDEN 2G | 00:05:06 | E | 00:15:27 |
| 6 | BAV148 | A321 | VIDEN 2G | 00:09:21 | D | 00:20:27 |
| 8 | VJC633 | A21N | SADIN 1G | 00:14:54 | E | 00:25:27 |
| 10 | VJC729 | A321 | SADIN 1G | 00:19:36 | D | 00:30:27 |
| 12 | SJX704 | A21N | BUNTA 2G | 00:25:12 | E | 00:35:27 |
| 14 | HKE559 | A20N | BUNTA 2G | 00:29:35 | D | 00:40:27 |
| 16 | SPQ963 | A21N | SADIN 1G | 00:35:25 | E | 00:45:27 |
| 18 | VJC520 | A321 | VIDEN 2G | 00:39:40 | D | 00:50:27 |
| 20 | HVN141 | A321 | SADIN 1G | 00:45:11 | E | 00:55:27 |
| 22 | KHV841 | A320 | PAPRA 2G | 00:49:04 | D | 01:00:27 |
| 24 | SPQ934 | A21N | SADIN 1G | 00:55:02 | E | 01:05:27 |
| 25 | AIQ639 | A320 | PAPRA 2G | 00:57:54 | D | 01:10:27 |
| 26 | VAG212 | A321 | VIDEN 2G | 01:03:26 | E | 01:15:27 |

---

## IV. Lỗi trong generator phát hiện khi làm bản 4,3 phút (đã sửa, dùng chung)

| Lỗi | Hậu quả | Đã sửa |
|---|---|---|
| Phép kiểm đối đầu tính giờ tàu đến lăn về bến từ `t_thoat_ly`, trong khi chuỗi MOVE thật bắt đầu từ `t_toi_G` (sớm hơn 16–18 s) | bỏ sót HKE559 / VJC5885 đối đầu trên E ở bản 4,3 phút | dùng `t_toi_G` |
| Vùng xét chỉ là đoạn E phía bắc ngã E4 | bỏ sót giao cắt **ngay tại ngã E4**: AIQ639–SIA176 cách 15 m, BAV148–THA594 cách 54 m | vùng xét mở rộng: dải 25 m dọc E từ vĩ độ 16.0480 tới Nhập E và đoạn nối bến 26, cộng vòng tròn 120 m quanh ngã E4. Thử E rồi D; nếu cả hai đều vướng thì cho tàu đi **rời bến sớm hơn**, mỗi bước 15 s, và chờ lâu hơn ở điểm chờ 35R |

Với bản 5 phút, hai lỗi này không đổi kết quả (đã đối chiếu: tệp `.scn` sinh lại giống hệt từng byte). Chúng chỉ lộ ra khi nhịp dày hơn.

---

## V. Vẫn cần anh/chị xác nhận

- **Ba thủ tục thay thế:**
  - VJC519 dùng **CAHEO 2K** thay cho VIDEN2G, vì VIDEN chỉ có SID.
  - VJC633 và HVN141 dùng **SADIN 1G** thay cho LATOM2K, vì LATOM chỉ có STAR.
- **Loại tàu chưa xác nhận được:**
  - VAG200 (A321) và TLM164 (B738): không tìm thấy chuyến.
  - BAV148 (A321) và SPQ963 (A21N): loại tàu được suy ra, và Trip.com ghi chuyến 05/12 bị hủy.
- **AT76:** khống chế tốc độ được hạ xuống 230 kt (VMO 250 kt).
- **Giá trị chưa phải số liệu AIP:**
  - độ cao IAF và tốc độ 280 kt ở các điểm STAR xa;
  - mức bay cuối SID (15 000 / 18 000 ft);
  - ILS V 35L dùng chung hình học với ILS U;
  - số mục Doc 4444;
  - ngưỡng khoảng hở đầu cánh khi đi qua nhau trên E/D (B11).

Chi tiết nguồn loại tàu từng chuyến nằm trong `lich_bay[].loai_tau_nguon` của tệp quy tắc.

## VI. Chạy lại

```powershell
cd "D:\Coding\WebFTS\FTS Server\scenario"
..\..\.venv\Scripts\python.exe -X utf8 _calib_vvdn_35l_5phut.py --rules=vvdn_35l_60min_5phut_rules.json
..\..\.venv\Scripts\python.exe -X utf8 _verify_vvdn_35l_5phut.py --rules=vvdn_35l_60min_5phut_rules.json
```
