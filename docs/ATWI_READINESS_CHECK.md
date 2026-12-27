# Rà soát độ sẵn sàng — ATWI toàn quốc (tất cả sân bay + ACC HN + ACC HCM)

> Lập 26/12/2026, theo Bước 0 của TASK "Tạo Kịch bản Mô phỏng & Đánh giá Chỉ số ATWI Toàn quốc".
> **Chỉ đọc repo, chưa sinh kịch bản, chưa chạy mô phỏng.**
> Mọi khẳng định dưới đây có đường dẫn + số dòng. Ba khẳng định nặng nhất đã được kiểm chứng lại trực tiếp (không chỉ dựa trên rà soát tự động).

---

## Kết luận một dòng

**CHƯA đủ điều kiện chạy.** Có **4 nút chặn cứng** và **5 khoảng trống làm giảm độ chính xác**. Nếu chạy ngay bây giờ, con số ATWI sẽ sai ở cả tử số lẫn mẫu số, và **toàn bộ phần ACC không tính được** vì thiếu mẫu số.

---

## ⬛ CẬP NHẬT 26/12/2026 — cả 4 nút chặn ĐÃ GỠ

Người dùng trả lời ngày 26/12/2026. Trạng thái hiện tại:

| Nút chặn | Trạng thái | Cách gỡ |
|---|---|---|
| **A1** công thức sai | ✅ **Đã gỡ** | Thay cờ nhị phân bằng mức độ 0–3 khai báo trong `atwi_analyzer.py` (hàm `he_so_dia_phuong_hoa`, `muc_do_boi_canh`). Hệ số trong `atwi_models.json` về đúng đặc tả (0,18/0,22/0,14/0,30; `highMax` 85), sửa cả giá trị dự phòng trong `atwi_api.py`. Kết quả xuất **song song hai con số** (`atwiPercent` và `atwiPercentDacTa`) vì số hạng `complexity` nằm ngoài đặc tả. Test `tests/test_atwi_he_so_san_pham.py` gọi **thẳng hàm sản phẩm**. 515/515 test xanh. |
| **A2** thiếu KSVKL cho ACC | ✅ **Đã gỡ** | Người dùng chốt: mỗi phân khu ACC có **EC + PLC**. ACC HN 4 phân khu = **8 KSVKL**, ACC HCM 7 phân khu = **14 KSVKL**. |
| **A3** thiếu 17/23 sân | ✅ **Đã gỡ** | `VVVT`, `VVGL` là **sân quân sự → loại khỏi phạm vi**; `VVCT`, `VVTH` xếp **sân lẻ như VVCM**. `atwi_positions.json` mở rộng 30 → **67 vị trí, 21 sân bay + 2 ACC**. Bộ mã tác vụ theo đúng tiền lệ VVDB (EC 10 mã, PLC = EC + `HANDOFF_COORD` + `CROSS_SECTOR_COORD`). |
| **A4** sector ACC HN thiếu đa giác | ✅ **Đã gỡ** | Người dùng chốt dùng **KMZ**. Đã trích 4 đa giác HN, bỏ mảnh vỡ `VATM_000591`. **Sau đó phải mở rộng KMZ sang cả ACC HCM** — xem mục "Phát hiện thêm" ngay dưới. Kết quả: `FTS Server/data/acc_sectors_unified.geojson`, 28 khối không gian. |

### Phát hiện thêm khi gỡ A4 — đa giác AIP thủng vùng tây nam

Phép tự kiểm chứng của `FTS Server/tools/gan_sector.py` (chạy trên **toạ độ sân bay thật**) bắt được: **Phú Quốc (10,17 N / 103,99 E) ở FL300 không rơi vào bất kỳ đa giác HCM nào của AIP** — cách đa giác gần nhất **1,06° ≈ 64 NM**.

Đúng như nguồn AIP tự cảnh báo (*"Simplified polygon created from ENR 2.1 named points"*): đa giác chỉ dựng từ các điểm **có tên** dọc đường bay nên vùng tây nam không được phủ. Nếu để nguyên, ACC Hồ Chí Minh sẽ báo **thiếu toàn bộ tải từ Phú Quốc, Rạch Giá, Cà Mau** mà con số vẫn ra và vẫn trông hợp lý.

Kiểm KMZ thì phủ đủ: Phú Quốc → PK3, Rạch Giá → PK3, Côn Sơn → PK4/PK7, Cần Thơ → PK3/PK7, và loại đúng Nội Bài. Nên **hình học lấy từ KMZ cho CẢ HAI ACC**, tần số vẫn lấy từ AIP vì KMZ không có.

### Khoảng trống B — trạng thái

| | Trạng thái |
|---|---|
| **B1** `QC MN` thiếu điểm/giờ vào-ra FIR | ⚠️ Còn. Đã đo: giờ trong `QC MN` **không phải giờ sân bay** mà là giờ cắt FIR (trung vị 71 phút, đỉnh nhọn 70–79 phút chiếm 42%; `ZUTF→RPLL` dài 2.800 km chỉ 52 phút). Đã để `gio_vao_fir`/`gio_ra_fir` null, giữ giá trị thô ở trường riêng. |
| **B2** không có danh sách điểm biên FIR | ⚠️ Còn |
| **B3** 22/23 ngưỡng CHC là hình học suy thô | ⚠️ Còn — không chặn ATWI |
| **B4** VVGL, VVVT, VVCB | ✅ Đã gỡ — `VVVT`/`VVGL` loại (sân quân sự); `VVCB` xác nhận không có trong dữ liệu tháng 11 |
| **B5** chưa đo trần engine | 🔄 **Đang đo thật** ở N = 50 → 1.600 tàu bay |

### Khoảng trống MỚI phát hiện ở bước hợp nhất dữ liệu

**Cả 49.790 bản ghi cất/hạ đều KHÔNG có mực bay.** Lược đồ 18 cột không có trường mực bay; đã quét `ROUTE`/`ROUTE_FPL`/`VIA`/`REMARK` tìm mẫu Item 15 (`N0450F350`) — **không một kết quả nào**. Chỉ 38.692 bản ghi quá cảnh có mực bay.

Ảnh hưởng: phân khu ACC Hồ Chí Minh chia theo **dải mực bay** (24 khối), thiếu mực bay thì gán sai tầng. Đang suy RFL **từ phân bố thực nghiệm của 38.692 bản ghi quá cảnh + mực bay danh định BADA + cự ly chặng**, mọi giá trị suy diễn gắn `can_xac_nhan: true`.

### Bán kính CTR cho 5 sân thiếu đa giác — người dùng chốt 10 NM, kèm cảnh báo đã đo

> ❌ **ĐÍNH CHÍNH 26/12/2026 — con số "5 sân" dưới đây SAI, thực tế là 7.**
> Mục B3 của báo cáo này ghi thiếu **`VVCI` (Cát Bi)** và **`VVVD` (Vân Đồn)** — hai sân cũng không có đa giác CTR trong `vietnam_tma_app_control_areas.geojson`. Phát hiện khi dựng bộ tính ATWI: gán CTR → ICAO bằng phép điểm-quy-chiếu-trong-đa-giác cho đúng 15/15 đa giác, và Cát Bi / Vân Đồn không nằm trong số đó.
> Hệ quả nặng: đây **chính là hai sân của phân khu tiếp cận Cát Bi – Vân Đồn**, nơi quy định cắt 8 NM của người dùng áp dụng. Bán kính 10 NM người dùng chốt chỉ phủ 5 sân nên **hai phân khu tiếp cận này hiện KHÔNG tính được**. Nguồn phụ `vatm_kmz/vatm_tma_ctr.geojson` có "CTR CÁT BI" và "CTR VÂN ĐỒN" nhưng là **LineString**, không khép kín, nên point-in-polygon vô dụng.
> Gốc rễ giống hệt ba lỗi trước trong phiên: nhận danh sách từ một nguồn rồi không đối chiếu lại bằng phép đo độc lập.

Năm sân không có đa giác CTR trong repo: **VVCS, VVVH, VVRG, VVTX, VVDB**. Người dùng chốt 26/12/2026 dùng **bán kính 10 NM**.

Đã đo bán kính tương đương của 15 CTR **đã có đa giác thật** (tính từ diện tích, hiệu chỉnh theo vĩ độ):

| Bán kính tương đương | Sân bay |
|---:|---|
| 32,4 · 32,4 · 31,6 NM | Phù Cát · Đà Nẵng · Đồng Hới |
| 24,2 NM | Pleiku |
| **16,2 NM** | **Liên Khương · Buôn Ma Thuột · Tuy Hoà · Chu Lai · Phú Bài · Nội Bài · Cần Thơ** (8/15) |
| 8,1 · 6,8 NM | Cam Ranh · Phú Quốc |
| 5,1 · 5,1 NM | Tân Sơn Nhất · Long Thành |

Trung vị **16,2 NM** — và 16,2 là cỡ CTR chuẩn của sân bay địa phương Việt Nam, 8 sân trùng khít.

> ⚠️ **Rủi ro đã nêu với người dùng:** `VVVH` (Vinh), `VVTX` (Thọ Xuân), `VVDB` (Điện Biên) cùng hạng với Liên Khương / BMT / Tuy Hoà, tức thuộc cụm 16,2 NM. Dùng 10 NM thì ba sân này **mất vành đai 10–16 NM** nơi tàu bay đã nằm trong CTR và đã phát sinh tác vụ → ATWI thấp hơn **một cách hệ thống** so với các sân cùng hạng, làm hỏng chính phép so sánh tải giữa các sân bay. `VVCS` (Côn Sơn) và `VVRG` (Rạch Giá) là sân đảo/đồng bằng nhỏ nên 10 NM hợp lý hơn.
>
> **Cách xử lý:** 10 NM là phương án chính theo lệnh người dùng; đồng thời tính **phép đo độ nhạy ở 16,2 NM** cho cả 5 sân và báo cáo song song, để người dùng thấy chênh lệch rồi quyết. Cả hai phương án đều gắn `can_xac_nhan: true`.

### Hai câu hỏi cũ đã được GIẢI bằng phép đo

- **`CRAFT_P` là loại tàu bay thật, không phải `CRAFT_T`.** Một số đăng ký chỉ ứng với một loại thật, nên kiểm nhất quán theo số đăng ký: `CRAFT_P` **99,6%** vs `CRAFT_T` **85,9%**. `VNA879` là Boeing 787-10 — `CRAFT_P` ghi `B78X` 108/108 lần, `CRAFT_T` ghi `A350` 100 lần. `CRAFT_T` là hạng giấy phép.
- **9 bản ghi `CHG`/`FPL`/`DLA`**: đã chạy kiểm độ nhạy — bỏ hẳn thì Peak Day và Typical Day **không đổi** (đóng góp 10/62.642 = 0,016%).

---

## A. BỐN NÚT CHẶN CỨNG

### A1. Công thức ATWI đang chạy trong code **không khớp đặc tả v2.1** — sai ở cả cấu trúc lẫn hệ số

Yêu cầu của anh là *"sử dụng đúng công thức… đã cài đặt trong mã nguồn WebFTS hiện tại"*. Vấn đề: **mã nguồn hiện tại có ba công thức khác nhau**, và cái đang thực sự chạy thì sai.

**(a) Sai cấu trúc — dùng cờ nhị phân thay vì mức độ 0–3.** `WebATM/server/atwi_analyzer.py:319-328` (đã tự đọc lại, xác nhận nguyên văn):

```python
+ float(coefficients.get("weatherCoeff", 0.18)) * (1.0 if window_counts["WEATHER_DEVIATION"] > 0 else 0.0)
+ float(coefficients.get("militaryCoeff", 0.22)) * (1.0 if window_counts["MILITARY_COORD"] > 0 else 0.0)
```

Có **1 sự kiện hay 10 sự kiện** trong cửa sổ đều cho **cùng một hệ số**. Đặc tả v2.1 quy định các yếu tố là **MỨC ĐỘ 0–3**.

Mức thiệt hại đã được lượng hoá sẵn trong `tests/test_atwi_dac_ta_v21.py:79-95`: dòng mẫu **W06** (Weather=3, Military=3, Airport=0, Degraded=2) — đặc tả cho **103,8% (Critical)**, cách tính nhị phân cho **~63% (Normal)**. **Thiếu 39,3% tải và xếp sai nhóm.**

**(b) Sai hệ số.** `FTS Server/data/atwi_models.json` — model **duy nhất** trong hệ thống (đã tự đọc lại):

| Hệ số | Đặc tả v2.1 | Đang chạy | Mặc định trong code |
|---|---:|---:|---:|
| `weatherCoeff` | **0,18** | **0,10** | 0,18 |
| `militaryCoeff` | **0,22** | **0,10** | 0,22 |
| `airportCoeff` | **0,14** | **0,10** | 0,14 |
| `degradedCoeff` | **0,30** | **0,20** | 0,30 |
| `thresholds.highMax` | **85** | **90** | 85 |

Mặc định trong code thì đúng đặc tả, nhưng **tệp model ghi đè bằng bộ số sai** — nên giá trị thực thi là cột giữa.

**(c) Model chưa được duyệt dùng cho KPI.** Cùng tệp: `status` và `approvedForKpi` đều **chưa đặt** (`None`), ghi chú nguồn là `ai_generated` / `reviewStatus: not_reviewed`.

**(d) Bảng trọng số tác vụ là giả định.** `FTS Server/data/atwi_task_index.json` — 15 tác vụ, **cả 15 đều mang `evidenceLevel: "assumed"`**. Không dòng nào `measured` hay `validated`. 14 mã đầu có `source: "system_seed"`; mã thứ 15 `RUNWAY_VISUAL_SCAN` (bổ sung 27/12/2026, nguồn `expert_confirmation_20261227`) **chưa có đơn giá** — `baseEffortSec` đang là 0,0 và đó **không** phải một ước lượng mà là "chưa đo được nên chưa đóng góp vào con số nào".

> Em **không tự sửa** công thức theo đặc tả, vì anh đã dặn *"tuyệt đối không tự bịa công thức hoặc giả định ngưỡng"* — mà ở đây hai nguồn (code và đặc tả) mâu thuẫn nhau, nên phải anh chọn.

---

### A2. KHÔNG CÓ cấu hình kiểm soát viên cho ACC → mẫu số ATWI của ACC không tồn tại

`FTS Server/data/atwi_positions.json` có **30 vị trí trực, thuộc đúng 6 sân bay** (đã tự đọc lại):

```
VVPQ: 5   VVDN: 5   VVCR: 5   VVTS: 5   VVNB: 5   VVDB: 5
```

**Không có mục nào cho ACC Hà Nội hoặc ACC Hồ Chí Minh.** Mẫu số ATWI là `(thời_lượng/3600) × số_KSVKL × giây_khả_dụng` (`atwi_analyzer.py:299`) — thiếu số KSVKL thì **không ra được ATWI% cho ACC**, dù tử số tính được.

Đã có bản mở rộng **28 cơ sở** (gồm VVHN 4 phân khu + VVHM 7 phân khu) nhưng nằm ở worktree riêng `work/atwi-vitri-manop`, commit `f4c7a29`, **chưa merge vào nhánh đang làm việc**.

---

### A3. Thiếu cấu hình vị trí trực cho **17/23 sân bay**

Dữ liệu tháng 11 có 23 sân `VV*`. Chỉ 6 sân có cấu hình vị trí (A2). **17 sân sau không tính được ATWI:**

`VVCI`, `VVDL`, `VVCS`, `VVVH`, `VVPB`, `VVCT`, `VVRG`, `VVBM`, `VVTX`, `VVPC`, `VVPK`, `VVCA`, `VVDH`, `VVTH`, `VVVD`, `VVVT`, `VVGL`

Trong đó, 4 sân có cấu hình hiện tại (`VVDN`, `VVCR`, `VVTS`, `VVNB`) cũng chỉ là **mẫu đại diện chưa xác thực** — chính tệp ghi trong `description` rằng đây là template EC/PLC lấy từ SkyBrary, **không phải sơ đồ tổ chức thật**. Chỉ `VVPQ` (trích CONOPS APP Phú Quốc mục 5.5) và `VVDB` (anh cung cấp 24/12) là có nguồn thật.

---

### A4. Phân khu ACC Hà Nội chỉ có **đường biên**, không có **đa giác kín** trong nguồn chuẩn

| Nguồn | ACC Hà Nội | ACC Hồ Chí Minh |
|---|---|---|
| `WebATM/static/data/vietnam_acc_sector_boundaries.geojson` (nguồn chuẩn, có tần số + dải FL, đối chiếu AIP ENR 2.1 / AIRAC SUP A37/23) | **4 LineString** — chỉ là "southern/northern boundary", **không khép kín** | **13 polygon** đầy đủ, có sàn/trần FL |
| `WebATM/static/data/vatm_kmz/vatm_acc_fir_sectors.geojson` (KMZ Google Earth 2026-04-20) | 5 feature Sector 1–4 (có 1 mảnh vỡ 37 đỉnh là artifact xuất) | 18 feature, có feature **trùng lặp** (603/604, 607/608) |

Nguồn KMZ tự gắn nhãn **`"Decision-support / Non-operational"`**. Nguồn chuẩn thì ACC HN **không dùng gán sector được** vì không phải đa giác.

→ Không chọn được nguồn nào mà không có đánh đổi: nguồn chuẩn thiếu đa giác HN, nguồn KMZ thì không phải dữ liệu khai thác.

---

## B. NĂM KHOẢNG TRỐNG LÀM GIẢM ĐỘ CHÍNH XÁC

### B1. Quá cảnh miền Nam (`QC MN`) **thiếu điểm và giờ vào/ra FIR** — không xử lý đối xứng được với miền Bắc

Từ `docs/FPL_THANG11_DATA_AUDIT.md` mục 5:

| Tệp | Cột có | Cột **thiếu** |
|---|---|---|
| `QC MB` (27 cột) | Điểm vào · Điểm ra · Thời gian vào FIR · Thời gian ra FIR · Mực bay · FIR · Miền Bắc/Trung/Nam | — |
| `QC MN` (16 cột) | Sân bay cất · Sân bay hạ · Thời gian cất · Thời gian hạ · Mực bay · Đường bay | **Điểm vào · Điểm ra · Thời gian vào FIR · Thời gian ra FIR** |

`QC MN` chỉ có giờ cất/hạ **tại sân đi và sân đến** (đều là sân nước ngoài với chuyến quá cảnh) — tức **không biết tàu bay vào/ra FIR Hồ Chí Minh lúc nào**. Muốn tính tải quá cảnh cho ACC HCM phải **suy ra** thời điểm cắt biên từ chuỗi đường bay — đó là suy diễn, không phải số đo.

### B2. Không có danh sách điểm vào/ra FIR được đánh dấu

`WebATM/static/data/vatm_kmz/vatm_significant_points.geojson` có **185 điểm** nhưng **không có thuộc tính nào đánh dấu "là điểm biên giới FIR"**. Kiểm 10 điểm biên phổ biến: `DAMVO`, `SAPEN`, `ARESI`, `BUNTA`, `VEPAM`, `SAMAP` — **có**; `IKELA`, `MUMSO`, `LENOV`, `PAKDU` — **không tìm thấy**.

→ Cột "Điểm vào"/"Điểm ra" của `QC MB` có thể chứa tên không tra được toạ độ.

### B3. Ngưỡng đường CHC của **22/23 sân là hình học suy ra thô**

`script/process_aixm_aerodromes.py:199-218` sinh ngưỡng bằng `heading = số_hiệu × 10`, lệch tim 200 m cố định, đặt quanh **điểm quy chiếu sân bay** chứ không phải vị trí đường băng thật. Chỉ **VVLT** có ngưỡng thật (qua overlay, AIP SUP 61/26).

Việc này **không chặn** ATWI (ATWI đếm tác vụ, không đo mét), nhưng làm sai hình học tiếp cận nếu kịch bản bám SID/STAR. VVDB đã có ngưỡng thật `(21.385527, 103.004835)` trong generator nhưng **chưa đưa vào geojson**.

### B4. Ba sân bay không có dữ liệu

| Mã | Trong dữ liệu T11 | Trong repo |
|---|---|---|
| `VVGL` | 16 lượt | Chỉ có toạ độ ở nguồn phụ `bluesky/resources/navdata/airports.dat:12466`; **không** có CTR/TMA/phương thức |
| `VVVT` | 33 lượt | Tương tự — không có trong hệ dữ liệu chính |
| `VVCB` | **0 lượt** (không xuất hiện) | **Không tồn tại ở bất kỳ đâu trong repo** |

Anh có nêu `VVCB` trong danh sách phạm vi — nhưng mã này không có trong dữ liệu tháng 11 lẫn trong repo.

### B5. Chưa từng chạy kịch bản quy mô toàn quốc

- Lớn nhất đã kiểm chứng: `FTS Server/scenario/acc_han_3gio_caodiem/` — **196 tàu bay/giờ** toàn vùng ACC Hà Nội, `.scn` ~3,5 MB, chạy headless ổn định.
- **Chưa có generator nào sinh kịch bản nhiều sân bay toàn quốc trong một tệp `.scn`.**
- **Chưa có phép đo nào về trần số tàu bay engine chịu được.** Phát hiện xung đột dùng ma trận N×N (`bluesky/traffic/asas/statebased.py`) — tăng O(n²).
- Gán sector cho tàu bay (`sector_of()`) **chỉ tồn tại trong script phân tích hậu kỳ**, không chạy trong vòng lặp mô phỏng.

---

## C. NHỮNG GÌ ĐÃ SẴN SÀNG

| Hạng mục | Trạng thái |
|---|---|
| Toạ độ sân bay | **21/23** có trong `vatm_aerodromes.geojson` (thiếu VVGL, VVVT) |
| Phương thức bay SID/STAR/IAP | **21/23** có trong `procedures_index.json` (thiếu VVGL, VVVT) |
| Ranh giới CTR | **18/23** có |
| Ranh giới TMA | 6 vùng (VVNB, VVDN, VVCR, VVTS+VVLT, VVPQ, VVCI) |
| Phân khu ACC HCM | **13 polygon đầy đủ** có sàn/trần + tần số |
| Ranh giới FIR | 2 polygon (VVHN 6 đỉnh, VVHM 13 đỉnh) — bản cũ sai đã bị cô lập vào `_removed_wrong_fir/*.WRONG` |
| Đường hàng không | **84 mã airway**, 298 LineString + 2 tệp có cấu trúc (RNAV2, ENR 3.1) |
| Waypoint | 185 điểm, tra theo tên trực tiếp |
| Ánh xạ loại tàu bay | BADA **1.832 loại** — có đủ `A20N`, `A333`, nhóm `B777`, cả `P208`. `settings.cfg` đang đặt `performance_model = 'bada'` ✅ |
| Hạ tầng chạy headless | Có, tái dùng trực tiếp (`_run_headless.py` pattern → ghi `.track.json`) |
| Ghi lại mô phỏng | Có đầy đủ API `/api/recordings/*` → `FTS Server/simulation_results/<id>/` |
| Script ATWI cho sector ACC | **Có thuật toán** (`sector_kpi_hcm_s1_s5/sector_atwi_analyzer.py`) nhưng là script rời, chưa vào API chính |

---

## D. CẦN ANH QUYẾT — 4 điểm, xếp theo mức chặn

1. **Công thức ATWI (A1).** Chọn một: **(a)** sửa code theo đặc tả v2.1 (mức độ 0–3, hệ số 0,18/0,22/0,14/0,30, `highMax` 85) rồi mới chạy — số liệu đúng chuẩn nhưng phải sửa code sản phẩm; **(b)** chạy nguyên trạng và ghi rõ trong báo cáo rằng kết quả thiếu tải ~39% ở các cửa sổ có nhiều yếu tố bối cảnh; hay **(c)** chạy cả hai rồi đặt cạnh nhau để so.

2. **Số kiểm soát viên ACC (A2).** ACC Hà Nội và ACC Hồ Chí Minh mỗi phân khu trực **mấy người** (EC/PLC/trợ giúp)? Không có con số này thì không ra được ATWI% cho ACC. Hoặc anh cho phép gộp bản 28 cơ sở ở nhánh `work/atwi-vitri-manop` vào (bản đó có VVHN 4 phân khu + VVHM 7 phân khu).

3. **17 sân bay thiếu cấu hình vị trí (A3).** Áp quy định anh đã nêu 24/12 — *"tải của KSVKL chỉ tính cho 01 người trong toàn bộ CTR"* cho 13 sân lẻ, và *"01 người từ khi vào CTR đến khi chuyển giao TWR tại 8 NM"* cho 3 phân khu tiếp cận (Cát Bi–Vân Đồn, Cam Ranh, Phú Quốc) — có đúng không? Và `VVVT`, `VVGL`, `VVCT`, `VVTH` xếp vào nhóm nào?

4. **Nguồn phân khu ACC Hà Nội (A4).** Dùng đa giác từ KMZ Google Earth (tự gắn nhãn *không dùng cho khai thác*), hay anh bổ sung đa giác khép kín 4 phân khu HN từ nguồn chính thức?

Thêm hai điểm nhỏ hơn: cách xử lý **quá cảnh miền Nam thiếu giờ vào/ra FIR (B1)**, và xác nhận **`VVCB`** — mã này không có trong dữ liệu tháng 11 lẫn trong repo, anh có nhầm với `VVCI` (Cát Bi) không?

---

**Đã dừng tại đây theo đúng yêu cầu** — chưa sinh kịch bản, chưa chạy mô phỏng, chưa sửa dòng code nào.
