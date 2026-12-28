# Kịch bản TSNLT-25-23-48X2 — Tân Sơn Nhất và Long Thành chạy song song

**Ngày lập:** 2026-12-27 · **Kịch bản:** `TSNLT-25-23-48X2` · **Kiểm chứng:** 25 mục, **25 ĐẠT, 0 KHÔNG ĐẠT**

| | |
|---|---|
| Quy mô | **96 lần chuyến** — 48 tại VVTS (24 đến / 24 đi) + 48 tại VVLT (24 đến / 24 đi), **cùng một tệp `.scn`** |
| Cấu hình | **C2** — TSN hạ **25R** / cất **25L**; Long Thành hạ **23R** / cất **23L** |
| Phương thức TSN | **MỚI** — lớp `PTB-CONCEPT-V4` (V4.1, 23/12/2026), series-9 |
| Thời lượng | 5 647 s = **94,1 phút** · 29 594 lệnh · 1 772 577 byte |
| Đỉnh đồng thời | **51 tàu bay** (t = 3 367 s) |

---

## 1. Nguồn — "thuyết minh" là tài liệu nào

**Tài liệu chính:**

```
D:\OneDrive - Tong cong ty Quan ly bay Viet Nam - Cong ty TNHH\Coding\Code gốc\
  Dự án FTS\Tạo kịch bản\Kịch bản TSN-LT\V4.1\
    2026.12.23 Thuyết minh PTB VT cụm LT-TSN_V4.1.docx     (20,5 MB — 612 đoạn, 65 bảng)
    2026.12.23 CONOPS TSN_Long Thành_V4.1.docx             (502 KB — 920 đoạn, 38 bảng)
```

Hình học phương thức đã có sẵn trong repo (nạp từ KMZ 22/12/2026, kiểm chứng 13/13 — xem `docs/LT_TSN_V4_1_CHANGELOG_FOR_WEBFTS.md`):
`WebATM/static/data/vatm_kmz/procedures_by_airport/vatm_procedures_VVTS.geojson` và `_VVLT.geojson`.

## 2. Cấu hình đường CHC — vì sao là C2

Người dùng yêu cầu **CHC 25 cho TSN, 23 cho Long Thành**. Đó đúng là **cấu hình C2** đã được định nghĩa sẵn:

| Nguồn | Trích nguyên văn |
|---|---|
| CONOPS V4.1, bảng cặp cấu hình | `C2 \| Hạ 25R cất 25L \| Hạ 23R cất 23L \| Tái lập ma trận theo hướng này; không dùng kết quả C1 thay thế` |
| Thuyết minh mục 8.7.1 | *"C2 – TSN 25L/R, LT 23L/R (PL1). **Cấu hình danh định chính (≈ 75%)**"* |
| CONOPS, nhiệm vụ đường CHC | TSN: *"07L/25R ưu tiên hạ cánh và 07R/25L ưu tiên cất cánh"*; LT-2: *"05L/23R ưu tiên đến và 05R/23L ưu tiên đi"* |

Nên chiều hạ/cất **không phải tự gán**: 25R hạ – 25L cất (TSN), 23R hạ – 23L cất (LT).

**Trạng thái khu vực quân sự: VVR19 KHÔNG hoạt động** — Thuyết minh P358: *"Phương án VVR19 không hoạt động được chốt trước, sau đó xây dựng phương án VVR19 hoạt động trên cùng cấu trúc."* Kéo theo (Bảng 32/33/40b/42a): cửa vào phía Bắc TSN dùng **VAVLA** (không phải MEPUS/PIDOG), SID phía Bắc dùng nhánh **9D** qua DONXO, mạch **VAVLA → IF thẳng** dùng được.

### Kiểm chứng độc lập toạ độ đường CHC

Ngưỡng lấy từ `FTS Server/data/ptb/base/AIRAC-2026-10-29/VVTS.json` (nguồn AIP AD 2, trường `src` ghi rõ trang). Bộ dựng chuỗi tính lại **khoảng cách vuông góc giữa hai tim**: **367,8 m** so với trị công bố **365 m** (Thuyết minh P106) — lệch **2,8 m**. Ba nguồn độc lập (AIP AD 2, `runway_centerlines.geojson`, trị công bố trong thuyết minh) khớp nhau.

> Lưu ý đo đạc: **không** dùng cự ly ngưỡng–ngưỡng (706 m) làm cự ly tách tim — hai ngưỡng so le theo chiều dọc.

## 3. "Phương thức bay mới" của TSN là bộ nào

**Là lớp `PTB-CONCEPT-V4` — series 9 của hồ sơ V4.1.** Căn cứ phân biệt:

> `docs/LT_TSN_V4_1_CHANGELOG_FOR_WEBFTS.md` mục 1.4: *"Mọi kịch bản TSN trong repo (`TSN-2CAP-25LR`, `VVTS-48F-TS426`, `TSNLT-S0-*`) dùng **series 5 (AIP)** — `NIXIV5A`, `PATMA5P`, `NIXIV 5B`"*.

Tức các kịch bản TSN 48 chuyến **hiện có đều dùng phương thức AIP đã công bố (series 5)**; bộ V4.1 series-9 chưa từng được dùng để sinh kịch bản TSN. Đây chính là "phương thức bay mới".

Bộ dùng trong kịch bản này (cấu hình C2, VVR19 off):

| Loại | Phương thức | Vai trò |
|---|---|---|
| STAR | `BMT 9F`, `BIXEX 9F` | → cửa vào **TS-GA01 VAVLA** @7000 |
| STAR | `TRN 9F`, `VEPKI 9F` | → cửa vào **TS-GA02 GUTAX** @7000 |
| STAR | `SAPEN 9F` | → cửa vào **TS-GA03 MOXEB** @7000 |
| IAP | `RNP Z RWY25R` | IF **TS754** (+3000) → FAP TS752 (+2000) → RW25R |
| SID | `PATMA 9D`, `BIXEX 9D` | CA +3000 – TS910 – DONXO @6000 → cửa ra TS-GD01/02 |
| SID | `NIXIV 9C` | TS900 – XOBAV (−4000) → cửa ra TS-GD03 |
| SID | `DADEM 9C`, `TRN 9C`, `POTIX 9C` | TS900 – SARIP (−5000/+4000) → cửa ra TS-GD04 |

**Ánh xạ STAR → cửa vào được xác minh bằng HÌNH HỌC**, không bằng tên: lấy `end_fix` của chặng cuối trong geojson rồi đối chiếu Bảng 39. Cự ly mạch IAF → IF tính lại từ hình học khớp Bảng 42a:

| Mạch | Tính lại từ geojson | Bảng 42a | Lệch |
|---|---:|---:|---:|
| VAVLA → IF | 11,99 NM | 11,9 NM | 0,09 |
| GUTAX → TS760 → TS756 → IF | 36,11 NM | 35,9 NM | 0,21 |
| MOXEB → TS760 → TS756 → IF | 42,06 NM | 41,8 NM | 0,26 |

---

## 4. Bảng chia tải theo luồng — kèm trích dẫn thuyết minh

### 4.1 Luồng ĐẾN — Bảng 31 "Phân bổ luồng đến theo cửa vào"

Trích nguyên văn (số lượt STAR/năm, kịch bản phân chia):

| Cửa vào | Khu chờ | Đường HK phục vụ | Lượt/năm | Tỷ lệ TM |
|---|---|---|---:|---:|
| TS-GA01 | VAVLA / MEPUS | Q1 55.757; W15 5.854; W1 2.066; W2, W12, Q2 | 63.703 | **80,8%** |
| TS-GA02 | GUTAX | W16 5.856; W9 4.629; W17 232; W8 108; khác | 10.838 | **13,7%** |
| TS-GA03 | MOXEB | R468 4.293 | 4.293 | **5,4%** |

Chia 24 chuyến bằng **phần dư lớn nhất** trên chính số lượt/năm
(`63703/78834×24 = 19,396` · `10838/78834×24 = 3,300` · `4293/78834×24 = 1,307`
→ phần nguyên 19+3+1 = 23, dư .396/.300/.307 → +1 cho TS-GA01):

| Cửa vào | Chuyến | Tỷ lệ đạt được | Tỷ lệ TM | STAR |
|---|---:|---:|---:|---|
| **TS-GA01** VAVLA | **20** | 83,3% | 80,8% | `BMT 9F` 18 · `BIXEX 9F` 2 |
| **TS-GA02** GUTAX | **3** | 12,5% | 13,7% | `TRN 9F` 2 · `VEPKI 9F` 1 |
| **TS-GA03** MOXEB | **1** | 4,2% | 5,4% | `SAPEN 9F` 1 |

Chia **trong từng cửa** dùng chính cột "Đường HK phục vụ" của Bảng 31, ánh xạ đường HK → STAR bằng Bảng 39 (W15 → `BIXEX 9F`; Q1+W1 → `BMT 9F`; W16+W17+W8 → `TRN 9F`; phần còn lại → `VEPKI 9F`).

### 4.2 Luồng ĐI — Bảng 12 (hướng) + Bảng 40 (cửa ra)

Thuyết minh **không có** bảng phân bổ luồng ĐI theo cửa ra (đã rà cả 65 bảng). Hai nguồn dùng được:

**Bảng 12 — cột "Còn tại TSN"**, luồng đi:

| Hướng | Lượt/năm | Cửa ra TSN tương ứng (Bảng 40) |
|---|---:|---|
| Bắc/Đông Bắc | 57.546 | TS-GD01 PATMA *"Bắc – Q2"* + TS-GD02 BIXEX *"Đông Bắc – W15"* |
| Nam/Tây Nam | 10.877 | TS-GD03 XOBAV *"Nam – W9"* + TS-GD04 SARIP *"Tây Nam"* |
| Tây/Tây Bắc | 4.353 | TS-GD04 SARIP *"Tây Nam – R468/L637/W8…"* |
| **Đông/Đông Nam** | **5.775** | ⚠ **KHÔNG CÓ cửa ra TSN nào** — xem mục 6 |

Chuẩn hoá trên 3 hướng có cửa ra (73.114), phần dư lớn nhất → **Bắc/Đông Bắc 19 · Nam/Tây Nam 4 · Tây/Tây Bắc 1**.

Chia **trong từng hướng** theo **điểm ra thực tế của chính 24 chuyến đi** (SID series-5 trong `Bang_SID_STAR.docx`): PATMA 5P ×15 → TS-GD01; BIXEX 5C ×2 → TS-GD02; NIXIV 5A ×2 → TS-GD03; SAPEN 5K ×2 → TS-GD04.

| Cửa ra | Chuyến | SID V4.1 |
|---|---:|---|
| **TS-GD01** PATMA (+FL290) | **17** | `PATMA 9D` 17 |
| **TS-GD02** BIXEX (+FL110) | **2** | `BIXEX 9D` 2 |
| **TS-GD03** XOBAV (−4000) | **2** | `NIXIV 9C` 2 |
| **TS-GD04** SARIP (−5000) | **3** | `DADEM 9C` 1 · `TRN 9C` 1 · `POTIX 9C` 1 |

> **Chứng cứ chéo đáng chú ý:** hai chuyến duy nhất trong danh sách gốc có SID đi **PTH 5C** và **ELSAS 5A** (hướng Đông/Đông Nam) — trong V4.1 thì PTH là `LT-GD01` và ELSAS là `LT-GD02`, tức **cửa ra của Long Thành**. Dữ liệu chuyến bay thật tự nó xác nhận phát hiện "TSN không có cửa ra hướng Đông/Đông Nam".

### 4.3 Khoá liên động lấy thẳng từ thuyết minh

| Mã | Nội dung | Trạng thái |
|---|---|---|
| **LD1** | Bảng 42a: mạch `MOXEB → TS755 → IF` chỉ dùng khi *"No DEP: không có tàu bay cất cánh TSN 25L/R theo SID phía Bắc rẽ phải (PATMA, BIXEX 9C, 9D, 9E)"*. Kịch bản có **19 chuyến 9D** → **bắt buộc** dùng mạch `MOXEB → TS760 (+7000) → TS756 (+4000, −210 kt) → IF`. | ✔ áp dụng — kiểm chứng mục 13: 0/24 chuyến qua TS755, waypoint gần TS755 nhất **3,79 NM** |
| **LD2** | Bảng 40b: `PATMA 9D`/`BIXEX 9D` chỉ dùng khi *"VVR19, KV82 – KV83 không hoạt động"* | ✔ khớp trạng thái nền |
| **LD3** | Bảng 42a: mạch VAVLA → IF *"cắt nhánh SID TS911 – TS912 (chỉ dùng khi VVR19 hoạt động) nên không đồng thời; cách SID 9D (TS910 – DONXO @6000) 8,7 NM, tách ngang"* | ✔ không dùng nhánh 9E |
| **LD4** | Bảng 40/43 + TC-14: cửa ra **XOBAV** và **SARIP dùng chung** giữa TSN và LT (TSN −4000/−5000, LT @6000), chênh cao thiết kế ≥ 1000 ft | ✔ đo trong mục 24 |

---

## 5. Kết quả kiểm chứng — 25 mục, 25 ĐẠT

Bộ kiểm chứng `_verify_tsnlt_48x2.py` **độc lập hoàn toàn**: không import generator, tự đọc hồ sơ luật + thân `.scn` + vết mô phỏng, tự viết lại hàm hình học (một công thức Vincenty duy nhất).

### 5.1 Kiểm tĩnh (14 mục)

| # | Mục | Trị đo được |
|---|---|---|
| 1 | `DTMULT` đúng một lần, tại `00:00:00.00` | 1 lần, đúng mốc |
| 2 | Không có `IC scenario/…` | 0 dòng |
| 3 | 96 ACID phân biệt | 48 hậu tố `T` + 48; 0 trùng |
| 4 | Mọi `ADDWPT` có CẢ cao độ VÀ tốc độ | 969 điểm, 0 thiếu |
| 5 | `SPD` chỉ phát cho tàu đứng yên | 72 lệnh, 0 vi phạm |
| 6 | `VNAV ON` phát lại sau `SPD` | 48/48, độ trễ đúng 20,00 s |
| 7 | Loại tàu bay là mã ICAO trong `SYNONYM.NEW` | 10 loại, 0 lệch (không có `A21N__`) |
| 8 | Mỗi ACID ≥ 2 `ADDWPT` | ít nhất 4, nhiều nhất 18 |
| 9 | **Chia tải đến** đếm lại từ `.scn` | **TS-GA01 20 / GA02 3 / GA03 1** — khớp |
| 10 | **Chia tải đi** đếm lại từ `.scn` | **TS-GD01 17 / GD02 2 / GD03 2 / GD04 3** — khớp |
| 11 | Cao độ SID đơn điệu không giảm | 240 điểm, **0 bước giảm** |
| 12 | Giãn cách theo lịch tại fix hội tụ | 23 khoảng × 150,0 s mỗi sân |
| 13 | **LD1** — không dùng mạch TS755 | 0 chuyến; gần nhất 3,79 NM |
| 14 | Thu hồi tàu bay | 48 `DEL`; 0 tàu đọng; waypoint cuối của 48 DEP cách CHC 49–113 NM |

### 5.2 Kiểm động — mô phỏng headless thật (11 mục)

`performance_model = 'bada'`, lấy mẫu 1,0 s, chạy tới 5 700 s, 96 ACID, 171 057 mẫu, không ngoại lệ.

| # | Mục | VVTS (25R/25L) | VVLT (23R/23L) |
|---|---|---|---|
| 16 | **Giãn cách thực tại fix hội tụ** | TS754: 23 khoảng **149,97–150,03 s** (tb 150,00; lệch lớn nhất **0,03 s**) | LT754: **149,03–150,04 s** (tb 149,96; lệch lớn nhất 0,97 s) |
| 17 | Giãn cách tại ngưỡng | 134,0–167,0 s · **5,83–6,83 NM** | 138,1–161,9 s · 5,83–6,82 NM |
| 20 | Cao độ qua fix hội tụ | 3 000 ft, lệch **0 ft**, 24/24 | 3 000 ft, lệch 0 ft, 24/24 |
| 21 | Cổng tốc độ 3.10.2 | 10 NM **164–177 kt** (yêu cầu 160–180) · 5 NM **150–157 kt** (yêu cầu 150–160) — **0 vi phạm / 48 chuyến** | |
| 22 | Chạm bánh và dừng hẳn | **48/48** có mẫu ≤ 1 ft và GS < 5 kt | |
| 23 | `ntraf` không tăng đơn điệu | 79 bước giảm; đỉnh **51** (t = 3 367 s); chuỗi/300 s `0,2,4,11,15,20,25,34,40,43,46,49,49,45,45,39,36,28,21,15` | |
| 25 | Không trôi dạt | dịch chuyển lớn nhất giữa hai mẫu **0,297 NM** | |

### 5.3 Mục 18 — phân cách GIỮA tàu bay hai sân bay

Đây là phép đo mà **chưa kịch bản nào trong dự án thực hiện**, và là lý do chính để chạy song song.

```
987 046 lượt cặp-mẫu trên 5 067 mẫu thời gian có cả hai sân cùng bay
→ 0 lượt vi phạm (3 NM ngang VÀ 1000 ft đứng đồng thời), thuộc 0 cặp tàu bay
```

| | Cặp | Thời điểm | Ngang | Chênh cao |
|---|---|---:|---:|---:|
| Gần nhất về **cự ly ngang** | `VJC812T` × `HVN921` | 4 078 s | 0,83 NM | **12 741 ft** (259 / 13 000 ft) — vô hại |
| Gần nhất khi **chưa đủ phân cách đứng** | `SIA184T` × `VJC826` | 3 174 s | **4,11 NM** | 0 ft (13 500 / 13 500 ft) |

Xung đột do **chính engine** phát hiện (CDMETHOD STATEBASED, ZONER 3 NM / ZONEDH 1000 ft / DTLOOK 300 s, RESO OFF):

| | Tổng | Cùng sân | **Khác sân** |
|---|---:|---:|---:|
| Xung đột (dự báo trong 300 s) | 636 | 635 | **1** |
| **Mất phân cách thực (LOS)** | 426 | 426 | **0** |

> **Cách đọc con số 426 LOS cùng sân — bẫy mục 4.4 của hướng dẫn.** Bộ phát hiện của engine **không lọc tàu trên mặt đất**. Phân tách lại trên vết: **108 155** lượt cặp-mẫu mất phân cách có ít nhất một tàu ở mặt đất (≤ 10 ft) — tàu đang lăn, xếp hàng tại điểm chờ, đỗ bến — so với **2 088** lượt mà **cả hai đang bay**. Phép đo đúng (lọc > 10 ft) nằm ở mục 18 và cho **0** vi phạm khác sân.

---

## 6. Hai lỗi thật phát hiện được nhờ chạy mô phỏng

### 6.1 Luồng đến hai sân bay bay NGANG NHAU tại BIXEX — đã sửa

**Lần chạy đầu: mục 18 KHÔNG ĐẠT.** `HVN1177T` (TSN, STAR `BIXEX 9F`) và `HVN123` (LT) cắt nhau gần (11,60 N / 108,00 E), **cả hai bằng đúng 13 000 ft**, cách ngang **2,63 NM** với chênh cao **0 ft** lúc t = 830 s. Đây là **cặp mất phân cách khác sân duy nhất** trong 5 700 s, và engine cũng tự gắn cờ nó.

Nguyên nhân gốc, và tại sao thuyết minh đã nói trước:

- **Bảng 39** đánh dấu BIXEX (và ANHOA) là ***"Dùng chung – tách theo độ cao"*** giữa TSN và LT.
- **P67**: *"tách theo phương vị … và theo độ cao (SID ở dưới, STAR và khu chờ ở trên, **phân cách tối thiểu 1000 ft**)"*.
- Nhưng V4.1 **đã bỏ khống chế `+FL130`** trên chặng đầu STAR (chuyển thành thuộc tính khu chờ — `LT_TSN_V4_1_CHANGELOG` mục 2.1), và **độ cao chuyển giao ACC → TMC nằm trong VBHĐ, không có trong bộ hồ sơ**. Hệ quả: cao độ chặng đầu rơi về **z của nét vẽ** trong KMZ = 13 000 ft cho **cả hai sân bay**.

**Cách sửa** (ở lớp kịch bản, theo đúng quy ước của chính thuyết minh): kẹp các điểm **không có khống chế** trên STAR của TSN xuống **FL110**, để FL130 lại cho luồng LT. Căn cứ:

- Bảng 38 / P425: cả ba cửa vào TSN (VAVLA, GUTAX, MOXEB) đều là **"7000 ft – FL120"**; *"giới hạn cao tối đa của khu chờ cửa vào là FL120"*.
- Bảng 38 cho MOXEB nêu rõ quy ước trên/dưới: *"7000 ft – FL120 **ưu tiên tàu bay về TSN**; từ FL130 trở lên **ưu tiên tàu bay về LT**"*.
- Điểm **có** khống chế công bố (ANHOA `+FL135`, SAPEN `+8000`) **giữ nguyên** — không ghi đè số liệu công bố.

**Vì sao FL110 chứ không phải FL120:** thử FL120 (đúng trần cửa vào) cho `HVN1177T × HVN123` cách ngang 1,93 NM với chênh cao **đúng 1 000,0 ft** — về khai thác thì đạt, nhưng **dự trữ bằng không**, và bộ phát hiện của engine vẫn ghi là LOS vì phép so sánh `dalt < ZONEDH` chạy trên đơn vị mét (304,800000000000 18 m so với 304,8 m) nằm đúng trên biên. Hướng dẫn mục 4.3 đã dạy bài này (*"để dự trữ 300 ft về phía trong cửa sổ"*). FL110 vẫn nằm **trong** dải công bố 7000 ft – FL120 nên không kém căn cứ hơn FL120, mà cho **2 000 ft** phân cách.

**Sau khi sửa: 0 cặp mất phân cách khác sân, 0 LOS khác sân.**

### 6.2 Dồn 71% luồng đi vào một cửa ra — CHƯA xử lý, là phát hiện cần báo

Chia tải theo Bảng 12 đưa **17/24 chuyến đi (71%) vào cùng cửa ra TS-GD01** trên cùng một SID `PATMA 9D`. Ở nhịp cất cánh đều ~150 s, **10/23 cặp cất cánh liên tiếp dùng CHUNG một SID**, nên hai tàu bay bám cùng một vệt.

Đo được: `KAL470T` (A333) và `QTR970T` (B77W) — hai tàu HEAVY liên tiếp, cách nhau 149 s, cùng `PATMA 9D` — cách ngang **1,92 NM** với chênh cao **986 ft** lúc t = 2 312 s (3 170 / 2 184 ft, cả hai đang leo).

Đây **không phải lỗi dựng kịch bản** mà là hệ quả thật của cơ cấu luồng, và chính thuyết minh đã chỉ ra cách xử lý:

> P476: *"DMAN/A-CDM: **ấn định MDI cho từng SID**; các SID **xen kẽ** để giảm dồn một cửa."*
> Bảng 7 (công cụ): *"DMAN — Ấn định giãn cách khởi hành tối thiểu (MDI) theo từng SID — **Tránh dồn tàu bay vào một cửa ra**"*

Kịch bản hiện **không mô hình hoá MDI theo SID** — nó dùng nhịp đều 150 s. Vì vậy kết quả này chính là **bằng chứng định lượng cho nhu cầu MDI**, một trong chín câu hỏi mà thuyết minh đặt ra cho mô phỏng (P529). Muốn khử, cần một trong hai: ấn định MDI lớn hơn cho `PATMA 9D` (giãn nhịp cất cánh cùng cửa ra), hoặc xen kẽ SID theo đúng khuyến nghị P476.

---

## 7. Các mục CẦN XÁC NHẬN

Ghi đầy đủ trong `tsnlt_48x2_25_23_rules.json` > `can_xac_nhan_tong_hop` (11 mục). Bốn mục quan trọng nhất:

| Mục | Vấn đề |
|---|---|
| **Callsign nhánh TSN** | **CẢ 48 callsign** của `vvts_48f_rules.json` **trùng hoàn toàn** với 48 callsign của `vvlt_48chuyen_rules.json` — hai kịch bản cũ đều lấy từ cùng một `Bang_SID_STAR.docx` rồi gán cho hai sân bay khác nhau (loại tàu bay khác nhau: `HVN307` là A321 ở TSN và B789 ở LT). Chạy song song thì engine không thể có hai ACID trùng, nên đã thêm **hậu tố `T`** cho nhánh TSN (`HVN307` → `HVN307T`), callsign gốc giữ ở trường `callsign_goc`. Đây là **định danh kỹ thuật, không phải số liệu khai thác** — cần danh sách 96 chuyến thật nếu muốn số liệu đúng thực tế. |
| **Hướng Đông/Đông Nam không có cửa ra** | Bảng 12 ghi 5.775 lượt đi/năm (7,4%) còn tại TSN theo hướng Đông/Đông Nam, nhưng Bảng 40 không có cửa ra TSN nào cho hướng đó. Đã loại khỏi phép chia và chuẩn hoá lại trên 3 hướng còn lại. Cần nhóm thiết kế xác nhận cửa ra nào phục vụ hướng này. |
| **Độ cao vào STAR của TSN (FL110)** | Trị suy diễn — xem mục 6.1. Độ cao chuyển giao ACC → TMC thật nằm trong **VBHĐ**, không có trong bộ hồ sơ. |
| **Giao cắt tại ANHOA chưa tách được bằng độ cao** | ANHOA cũng được Bảng 39 đánh dấu *"Dùng chung – tách theo độ cao"*, nhưng có khống chế **công bố** `+FL135` trên cả STAR `VEPKI 9F` (TSN) lẫn luồng đến LT qua XOBAV — **không được ghi đè số liệu công bố** nên không kẹp được như BIXEX. Đo được `SIA184T` × `VJC826` cách ngang **4,11 NM** với chênh cao **0 ft** tại 13 500 ft (đạt 3 NM ngang nhưng không có phân cách đứng). Kịch bản chỉ có 1 chuyến dùng `VEPKI 9F` nên rủi ro thấp; ở lưu lượng cao hơn đây là điểm phải xử lý. |

Ngoài ra: đoạn hạ cuối 25R (khống chế `@280` ft của KMZ là **DA/OCA** chứ không phải cao độ vượt ngưỡng — cùng bẫy với `@670 ft` tại RW23R của nhánh VVLT; đã dựng lại trên 3,0° / TCH 50 ft), tốc độ trên STAR series-9 (phần lớn chặng không có `speed_raw`), và cao độ `TS900` khác nhau theo từng SID (144,1 m ở `NIXIV 9C` so với 277,8 m ở `DADEM 9C` — z của nét vẽ, không phải khống chế; trùng phát hiện "LT800 có ba cao độ").

---

## 8. Tệp sản phẩm và cách chạy lại

| Tệp | Vai trò |
|---|---|
| `tsnlt_48x2_25_23_rules.json` | Hồ sơ luật — chia tải, cấu hình, khoá liên động, `can_xac_nhan` |
| `_build_tsnlt_48x2_rules.py` | Dựng hồ sơ luật từ Bảng 31 / 12 / 40 |
| `_build_tsnlt_chains.py` | Dựng chuỗi điểm bay từ geojson V4.1 series-9 |
| `_probe_tsnlt_48x2.py` | Hiệu chuẩn BADA (24 tổ hợp, mô phỏng headless thật) |
| `_gen_tsnlt_48x2.py` | Sinh kịch bản gộp |
| `_verify_tsnlt_48x2.py` | Kiểm chứng độc lập, 25 mục |
| `Kich_ban_TSN-LT_NEW/TSNLT-25-23-48X2.scn` | **Kịch bản** (1 772 577 byte) |
| `TSNLT-25-23-48X2.plan.json` · `.probe.json` · `.kiemchung.json` | Lịch bay, hiệu chuẩn, kết quả kiểm chứng |

```bash
python "FTS Server/scenario/_build_tsnlt_48x2_rules.py"
python "FTS Server/scenario/_build_tsnlt_chains.py"
python "FTS Server/scenario/_probe_tsnlt_48x2.py" --song-song 6      # ~8 phút
python "FTS Server/scenario/_gen_tsnlt_48x2.py"
python "FTS Server/scenario/_verify_tsnlt_48x2.py" --static          # vài giây
python "FTS Server/scenario/_verify_tsnlt_48x2.py"                   # ~13 phút, có mô phỏng
```

**Tái lập được:** chạy lại cả chuỗi `rules → chains → gen` cho tệp `.scn` **giống hệt từng byte**
(`sha256 93736c5317ce5093d5a36b73ffe0435d7b4eb956365c1a4bbf04db4256d0b2f9`). Seed cố định `20261227`.

`.track.json` (11 MB) **không commit** — đã có trong `FTS Server/.gitignore:142`.

### Ghép hai nhánh

Nhánh VVLT được **nhập nguyên khối lệnh** từ `VVLT-48CHUYEN-LT754-23R23L.scn` (đã kiểm chứng 18/18 trên đúng bộ V4.1 23/12), chỉ **dời thời gian một lượng không đổi +630 s** để hai luồng đến trùng đỉnh nhau:

```
DELTA_LT = T_base(TSN) − T_base(LT) = 1590 − 960 = 630 s
→ TS754: 1590 → 5040 s      LT754: 1590 → 5040 s
```

Nhờ vậy nhịp nội bộ của nhánh LT giữ **nguyên từng giây** (tính truy vết còn nguyên), và hai sân bay thật sự chạy song song ở đúng cao điểm. Generator **kiểm tra trùng ACID** giữa hai nhánh và dừng nếu có, đồng thời loại bỏ khối lệnh cấu hình trùng của nhánh LT (3 dòng) để chỉ còn **một** `DTMULT` tại `00:00:00.00`.

> **Tình trạng pháp lý:** lớp `PTB-CONCEPT-V4` được chính nguồn đánh dấu là **dự thảo thiết kế** của nhóm thiết kế 12/2026, **chưa phải AIP công bố**. Kịch bản này là **decision-support / non-operational**.
