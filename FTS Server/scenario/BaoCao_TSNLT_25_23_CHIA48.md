# Kịch bản TSNLT-25-23-CHIA48 — chia 48 lần chuyến của Tân Sơn Nhất ra hai sân bay

**Ngày lập:** 2026-12-27 · **Cập nhật:** 2026-12-28 (thẩm định bản ý kiến — xem mục 5) ·
**Kịch bản:** `TSNLT-25-23-CHIA48` · **Kiểm chứng:** 32 mục, **32 ĐẠT, 0 KHÔNG ĐẠT**

| | |
|---|---|
| Quy mô | **48 lần chuyến** — **33 còn tại VVTS** (14 đến / 19 đi) + **15 chuyển sang VVLT** (10 đến / 5 đi), **cùng một tệp `.scn`** |
| Tỷ lệ chia | Long Thành nhận **15/48 = 31,2 %** số lần chuyến |
| Cấu hình | **C2** — TSN hạ **25R** / cất **25L**; Long Thành hạ **23R** / cất **23L** |
| Phương thức TSN | **MỚI** — lớp `PTB-CONCEPT-V4` (V4.1, 23/12/2026), series-9 |
| Gán phương thức | **Theo PHƯƠNG VỊ hướng bay thật của từng chuyến** (từ 28/12/2026 — trước đó bốc ngẫu nhiên trong túi đúng số suất) |
| Thời lượng | 5 013 s = **83,5 phút** · 16 092 lệnh · 955 692 byte |
| Đỉnh đồng thời | **26 tàu bay** |
| **Cấu hình engine bắt buộc** | **`performance_model = 'bada'`** (`FTS Server/settings.cfg:6`). Tốc độ rời đất của 24 chuyến đi lấy từ BADA `1,2 × Vstall(TO) + 5 kt`; chạy bằng OpenAP thì **18/24 chuyến không rời đất đúng vị trí** — xem mục 5.1 §3.1 |

> **TỔNG VẪN LÀ 48, KHÔNG PHẢI 96.** Đây là điểm khác căn bản so với `TSNLT-25-23-48X2`
> (96 lần chuyến = 48 TSN + 48 LT chạy song song). Kịch bản 96 chuyến **còn nguyên vẹn**
> — xem mục 8.

---

## 1. Bài toán và quy tắc phân chia

Sau khi Long Thành vào khai thác, **48 lần chuyến hiện có của Tân Sơn Nhất được CHIA ra hai
sân bay**. Nhu cầu không đổi, chỉ nơi đến/đi đổi.

Quy tắc phân chia **không nằm trong PDF phụ lục** (PDF `Luồng đi đến TMA (HH & Phân chia QT
LT)` là 11 trang bản đồ, 0 ký tự văn bản — nó cho *kết quả* theo từng đường hàng không chứ
không nêu *tiêu chí*). Tiêu chí nằm ở bốn nguồn độc lập, trích nguyên văn trong
`tsnlt_chia48_rules.json` > `1_quy_tac_phan_chia.tieu_chi_nam_o_dau`:

> **Thuyết minh PTB VT cụm LT-TSN_V4.1.docx, mục 5.6.2 (đoạn P159):** *"Kịch bản phân chia
> được sử dụng cho concept: nội địa giữ tại TSN; quốc tế do hãng nước ngoài khai thác chuyển
> sang LT; quốc tế do hãng Việt Nam khai thác chuyển sang LT, trừ các chặng có cự ly vòng lớn
> từ TSN dưới 1.000 km (Bangkok, Campuchia, Lào, Phuket, Sanya, Langkawi…) tiếp tục ở TSN. Kết
> quả: TSN còn 158.059 lượt (60,6%), LT nhận 102.749 lượt (39,4%)."*

Hai nguồn khác (`CONOPS` P132, xlsx sheet `Nguồn_Phương_pháp`) ghi cùng quy tắc; mã hãng Việt
Nam lấy từ chính xlsx: `HVN, VJC/VJT, BAV, PIC, VFC, VAG, VSA`.

> **Tình trạng pháp lý:** chính nguồn đánh dấu đây là **giả định nghiên cứu**, không phải quyết
> định phân chia khai thác đã ban hành (Thuyết minh P40; CONOPS P132: *"ĐÂY LÀ QUY TẮC PHÂN LOẠI
> CỦA MÔ HÌNH, KHÔNG PHẢI QUYẾT ĐỊNH PHÂN CHIA KHAI THÁC ĐÃ ĐƯỢC BAN HÀNH"*). Kịch bản này là
> **decision-support / non-operational**.

---

## 2. Bảng chia 48 lần chuyến

### 2.1 Tổng hợp

| Nhóm | Căn cứ | → Long Thành | → còn TSN | Tổng |
|---|---|---:|---:|---:|
| 39 chuyến tra được sân bay đi/đến | **dữ liệu kế hoạch bay thật** | 13 | 26 | 39 |
| 9 chuyến thiếu dữ liệu | **quy ước quốc tịch hãng** (người dùng duyệt) | 2 | 7 | 9 |
| **Tổng** | | **15** | **33** | **48** |

Theo chiều: đến **10 LT / 14 TSN** · đi **5 LT / 19 TSN**.

### 2.2 — 39 chuyến XÁC ĐỊNH BẰNG DỮ LIỆU THẬT

Sân bay đối ứng đối chiếu từ **6 bộ kế hoạch bay độc lập** trên máy; chỉ nhận bản ghi khớp
callsign. Cự ly vòng lớn tính Haversine từ `TSH DVOR/DME 10°49'06"N 106°39'02"E`.

**13 chuyến → Long Thành**

| Callsign | Loại | Khe | Sân đối ứng | Phạm vi | Hãng | Cự ly (km) | Nhóm kịch bản |
|---|---|---:|---|---|---|---:|---|
| HVN307 | ARR | 1 | RJAA | Quốc tế | VN | 4 384 | QT hãng VN ≥ 1 000 km |
| HVN650 | ARR | 2 | WSSS | Quốc tế | VN | 1 092 | QT hãng VN ≥ 1 000 km |
| HVN409 | ARR | 14 | RKSI | Quốc tế | VN | 3 562 | QT hãng VN ≥ 1 000 km |
| VJC812 | ARR | 16 | WSSS | Quốc tế | VN | 1 092 | QT hãng VN ≥ 1 000 km |
| VJC826 | ARR | 17 | WMKK | Quốc tế | VN | 1 050 | QT hãng VN ≥ 1 000 km |
| SIA184 | ARR | 19 | WSSS | Quốc tế | nước ngoài | 1 092 | QT hãng nước ngoài |
| CSN373 | ARR | 23 | ZGGG | Quốc tế | nước ngoài | 1 566 | QT hãng nước ngoài |
| VJC863 | ARR | 24 | RKSI | Quốc tế | VN | 3 562 | QT hãng VN ≥ 1 000 km |
| KAL470 | DEP | 2 | RKSI | Quốc tế | nước ngoài | 3 562 | QT hãng nước ngoài |
| QTR970 | DEP | 3 | VDTI | Quốc tế | nước ngoài | 194 | QT hãng nước ngoài |
| RBA382 | DEP | 22 | WBSB | Quốc tế | nước ngoài | 1 121 | QT hãng nước ngoài |
| CSN8466 | DEP | 23 | ZGSZ | Quốc tế | nước ngoài | 1 519 | QT hãng nước ngoài |
| RLH5052 | DEP | 24 | ZPLJ | Quốc tế | nước ngoài | 1 887 | QT hãng nước ngoài |

**26 chuyến → còn tại TSN** — 24 chuyến nội địa, cộng **2 chuyến quốc tế hãng Việt Nam dưới
1 000 km** đúng theo ngoại lệ của mục 5.6.2:

| Callsign | Loại | Khe | Sân đối ứng | Cự ly (km) |
|---|---|---:|---|---:|
| VJC804 | ARR | 13 | VTBS (Bangkok) | **716** |
| HVN921 | ARR | 22 | VDTI (Phnom Penh) | **194** |

24 chuyến nội địa còn lại (khe · callsign · sân đối ứng):
`3 HVN1345 VVCR` · `4 HVN1177 VVCI` · `5 HVN1265 VVVH` · `7 HVN1371 VVPB` · `8 HVN213 VVNB` ·
`10 VJC135 VVNB` · `11 HVN123 VVDN` · `15 VJC307 VVPB` · `18 HVN1858 VVCS` · `21 VJC217 VVVH`
(đến) — `5 VJC1378 VVCA` · `6 VJC1282 VVCI` · `7 HVN1346 VVCR` · `8 VFC8093 VVCS` ·
`9 HVN1885 VVCS` · `11 VJC1630 VVDN` · `12 VJC134 VVNB` · `13 HVN214 VVNB` · `14 HVN250 VVNB` ·
`17 HVN1394 VVPC` · `18 HVN1829 VVPQ` · `19 VJC248 VVTX` · `20 HVN1266 VVVH` · `21 VJC226 VVVH`
(đi).

### 2.3 — 9 chuyến THEO QUY ƯỚC (bảng riêng, tách bạch)

`Bang_SID_STAR.docx` chỉ có 4 cột (STT · Callsign · Loại · SID/STAR) nên **không tra được sân
bay đi/đến** của 9 chuyến này trong bất kỳ bộ nào trong 6 bộ kế hoạch bay trên máy. Người dùng
chốt **phương án 2 — quy ước theo quốc tịch hãng** (27/12/2026).

**Cả 9 chuyến mang `can_xac_nhan: true`** với lý do nguyên văn:

> *"không tìm thấy sân bay đi/đến trong 6 bộ kế hoạch bay trên máy; phân loại theo quy ước quốc
> tịch hãng, KHÔNG theo tiêu chí cự ly của Thuyết minh V4.1 mục 5.6.2"*

| Callsign | Loại | Khe | PTB hiện hành | Hãng | Quy ước → | `can_xac_nhan` |
|---|---|---:|---|---|---|---|
| VJC890 | DEP | 1 | BIXEX 5C | VietJet (VN) | **còn TSN** | ✔ true |
| VJC354 | DEP | 4 | PATMA 5P | VietJet (VN) | **còn TSN** | ✔ true |
| BAV170 | DEP | 10 | PATMA 5P | Bamboo (VN) | **còn TSN** | ✔ true |
| VJC1144 | DEP | 15 | PATMA 5P | VietJet (VN) | **còn TSN** | ✔ true |
| BAV254 | DEP | 16 | PATMA 5P | Bamboo (VN) | **còn TSN** | ✔ true |
| BAV1123 | ARR | 9 | DOVIN 5D | Bamboo (VN) | **còn TSN** | ✔ true |
| PIC6221 | ARR | 12 | DOVIN 5D | Pacific (VN) | **còn TSN** | ✔ true |
| **TGW306** | ARR | 20 | NIXIV 5B | **Scoot (nước ngoài)** | **sang Long Thành** | ✔ true |
| **QDA6189** | ARR | 6 | DOVIN 5D | **Qingdao (nước ngoài)** | **sang Long Thành** | ✔ true |

Mỗi chuyến được đánh dấu trong `.plan.json` (`can_cu_phan_chia`) và trong hồ sơ luật
(`phan_chia_48.bang_48[].can_cu` = `quy_uoc_nguoi_dung_phuong_an_2`). **Có lịch bay gốc thì sửa
duy nhất bảng `QUY_UOC_9` trong `_build_tsnlt_chia48_rules.py` rồi chạy lại chuỗi
rules → chains → probe → gen.**

### 2.4 Phát hiện khi dựng hồ sơ: `Bang_SID_STAR_VVLT.docx` CÓ chặng của cả 9 chuyến

Khi dựng hồ sơ luật (sau khi người dùng đã chốt phương án 2) phát hiện:
**`Bang_SID_STAR_VVLT.docx`** — một bảng **người dùng cung cấp 22/12/2026, 8 cột** — có trường
`chặng` (sân bay đi/đến) cho **cả 48 callsign**, kể cả 9 chuyến mà 6 bộ kế hoạch bay không tra
được. Đối chiếu với quy ước quốc tịch hãng:

| Callsign | Chặng theo `Bang_SID_STAR_VVLT.docx` | Theo tiêu chí 5.6.2 | Theo quy ước | Khớp? |
|---|---|---|---|---|
| VJC354 | SGN → BMV (Buôn Ma Thuột) | nội địa → TSN | TSN | ✔ |
| PIC6221 | VCL → SGN (Chu Lai) | nội địa → TSN | TSN | ✔ |
| BAV170 | SGN → DAD (Đà Nẵng) | nội địa → TSN | TSN | ✔ |
| VJC1144 | SGN → HAN (Hà Nội) | nội địa → TSN | TSN | ✔ |
| BAV254 | SGN → HAN (Hà Nội) | nội địa → TSN | TSN | ✔ |
| BAV1123 | UIH → SGN (Quy Nhơn) | nội địa → TSN | TSN | ✔ |
| TGW306 | SIN → SGN (Singapore) | QT hãng nước ngoài → LT | LT | ✔ |
| QDA6189 | YIH → SGN (Nghi Xương, TQ) | QT hãng nước ngoài → LT | LT | ✔ |
| **VJC890** | **SGN → KHH (Cao Hùng, Đài Loan)\*** | **QT hãng VN > 1 000 km → LT** | **TSN** | ✗ **LỆCH** |

**8/9 khớp. Duy nhất `VJC890` lệch.** Chính bản ghi đó cũng tự đánh dấu không chắc — dấu `*` và
ghi chú *"Chặng gốc từ TP.HCM đi Cao Hùng; cuối 2026 mã VJ890 tái dùng cho SIN→DAD"*.

**Kịch bản giữ đúng quyết định của người dùng** (VJC890 ở lại TSN → 15 LT / 33 TSN = 31,3 %).
Nếu đổi VJC890 sang Long Thành thì thành **16/32 = 33,3 %**. Ghi ở `can_xac_nhan_tong_hop` mã
**CX-B** — cần người dùng xác nhận chọn bản nào.

### 2.5 Vì sao 31,3 % thấp hơn trung bình năm 39,4 % — đặc tính của mẫu, không phải lỗi

Mẫu 48 chuyến là **giờ cao điểm**, nặng nội địa hướng Bắc, mà nội địa thì **giữ tại TSN**.

- Chiều **đi** lệch mạnh nhất: 5/24 = **20,8 %** so với 39,5 % của Bảng 12.
- **Bảng 14a** (giờ cao điểm 07:00–07:59 ngày 24/02/2026) ghi **cửa ra KADUM chiếm 85,2 % luồng
  đi** — đúng là luồng nội địa hướng Bắc.
- Trong 48 chuyến, **24/48 là nội địa thuần** và thêm 2 chuyến quốc tế hãng VN dưới 1 000 km;
  tổng cộng 26 chuyến bị quy tắc giữ lại TSN *trước khi* xét bất cứ điều gì khác.

Ghi ở `can_xac_nhan_tong_hop` mã **CX-F**, `can_xac_nhan: false` (đã giải thích được).

### 2.6 Đối chiếu chéo quy tắc với bảng PDF theo đường hàng không

| Đường HK | PDF (sau phân chia) | Quy tắc áp cho chuyến thật | Kết luận |
|---|---|---|---|
| L637 đến | 100 % LT | SIA184 (WSSS, L642/M753/L637) → LT | **KHỚP** |
| M768 đi | 100 % LT | RBA382 (VVTS→WBSB, M768) → LT | **KHỚP** |
| W17 đi | 100 % TSN | HVN1829 (VVTS→VVPQ, W17) → TSN | **KHỚP** |
| W15 đến | 75,7 % LT | cả 3 chuyến vào bằng W15 (HVN307, HVN409, VJC863) → LT | **KHỚP** |
| R468 đến | 71,8 % LT | HVN921 (194 km) và VJC804 (716 km) đều hãng VN < 1 000 km → TSN, đúng nhóm 28,2 % còn lại | **KHỚP** |
| Q1 đến | 7,0 % LT | cả 8 chuyến vào bằng Q1 đều nội địa → TSN | **KHỚP** |
| W9 đến | 100 % TSN | VJC812/HVN650 hiện bay W9 nhưng thuộc nhóm chuyển LT | **KHÔNG mâu thuẫn** — xem mục 3.3 |

---

## 3. Thiết kế kịch bản

### 3.1 Cấu hình đường CHC — C2

| Nguồn | Trích nguyên văn |
|---|---|
| CONOPS V4.1, bảng cặp cấu hình | `C2 \| Hạ 25R cất 25L \| Hạ 23R cất 23L` |
| Thuyết minh mục 8.7.1 | *"C2 – TSN 25L/R, LT 23L/R (PL1). **Cấu hình danh định chính (≈ 75%)**"* |

**VVR19 KHÔNG hoạt động** (Thuyết minh P358). Kéo theo: cửa vào phía Bắc TSN dùng **VAVLA**,
SID phía Bắc dùng nhánh **9D** qua DONXO, mạch `VAVLA → IF` thẳng dùng được.

### 3.2 Chia tải luồng TSN — tái dùng phương pháp đã kiểm chứng, chỉ đổi tổng suất

> **Hiệu lực từ 28/12/2026.** Hai bảng dưới đây vẫn được tính và ghi vào hồ sơ, nhưng chúng là
> **mốc đối chiếu**, không còn là ràng buộc gán phương thức: phương thức nay được gán theo
> **phương vị hướng bay thật của từng chuyến** (mục 5.2 b). Độ lệch so với bảng được đo và ghi
> trong `chia_tai_luong.do_lech_so_voi_bang` — đến `11 / 1 / 2` so với mốc `11 / 2 / 1`; đi
> `15 / 1 / 2 / 1` so với mốc `13 / 2 / 2 / 2`.

Cùng bộ trọng số và cùng phép chia **phần dư lớn nhất** của lượt 96 chuyến; chỉ đổi tổng từ 24
xuống **14** (đến) và **19** (đi).

**Luồng ĐẾN — Bảng 31 "Phân bổ luồng đến theo cửa vào"** (số lượt STAR/năm):

| Cửa vào | Khu chờ | Lượt/năm | Tỷ lệ TM | → Chuyến | Tỷ lệ đạt | STAR series-9 |
|---|---|---:|---:|---:|---:|---|
| **TS-GA01** | VAVLA / MEPUS | 63 703 | 80,8 % | **11** | 78,6 % | `BMT 9F` 10 · `BIXEX 9F` 1 |
| **TS-GA02** | GUTAX | 10 838 | 13,7 % | **2** | 14,3 % | `TRN 9F` 1 · `VEPKI 9F` 1 |
| **TS-GA03** | MOXEB | 4 293 | 5,4 % | **1** | 7,1 % | `SAPEN 9F` 1 |

**Luồng ĐI — Bảng 12 (cột "Còn tại TSN") + Bảng 40 (hướng từng cửa ra):**

| Hướng | Lượt/năm | → Chuyến | Cửa ra | → Chuyến | SID series-9 |
|---|---:|---:|---|---:|---|
| Bắc/Đông Bắc | 57 546 | **15** | TS-GD01 PATMA (+FL290) | **13** | `PATMA 9D` 13 |
| | | | TS-GD02 BIXEX (+FL110) | **2** | `BIXEX 9D` 2 |
| Nam/Tây Nam | 10 877 | **3** | TS-GD03 XOBAV (−4000) | **2** | `NIXIV 9C` 2 |
| Tây/Tây Bắc | 4 353 | **1** | TS-GD04 SARIP (−5000) | **2** | `DADEM 9C` 1 · `POTIX 9C` 1 |

Hướng **Đông/Đông Nam** (5 775 lượt/năm) **không có cửa ra TSN nào** trong Bảng 40 → đã loại
khỏi phép chia và chuẩn hoá lại trên 3 hướng còn lại (`can_xac_nhan`, giữ nguyên từ lượt 96).

### 3.3 Nhánh Long Thành — CX5 đã được thoả, không chỉ đổi tên sân bay

15 chuyến về LT lấy **nguyên khối lệnh của chính chúng** trong
`VVLT-48CHUYEN-LT754-23R23L.scn` (đã kiểm chứng 18/18 trên đúng bộ V4.1 23/12), chỉ **dời thời
gian một lượng không đổi +300 s** cho cả nhánh (ngoại lệ duy nhất: khối lệnh **trên không** của
`HVN307` được dựng lại để thả tại cửa vào AGSIS — mục 5.2 e). Nhờ vậy mỗi chuyến **bay phương
thức VVLT theo đúng hướng**, không giữ SID/STAR hiện hành của TSN:

| Callsign | Loại | Loại tàu | PTB VVLT | Fix | Cửa | Hướng | Chặng | PTB TSN cũ |
|---|---|---|---|---|---|---|---|---|
| HVN307 | ARR | B789 | `AGSIS 9P` | TEGAR | LT-GA01 | Đông/ĐB | NRT → SGN | PTH 5D |
| HVN409 | ARR | A359 | `AGSIS 9P` | TEGAR | LT-GA01 | Đông/ĐB | ICN → SGN | PTH 5D |
| VJC863 | ARR | A321 | `AGSIS 9P` | TEGAR | LT-GA01 | Đông/ĐB | ICN → SGN | PTH 5D |
| QDA6189 | ARR | A320 | `DOVIN 9P` | TEGAR | LT-GA01 | Bắc | YIH → SGN | DOVIN 5D |
| CSN373 | ARR | A321 | `DOVIN 9P` | TEGAR | LT-GA01 | Bắc | CAN → SGN | DOVIN 5D |
| **VJC812** | ARR | A321 | **`NIXIV 9P`** | **AKVUK** | **LT-GA03** | Nam | **SIN → SGN** | NIXIV 5B |
| **HVN650** | ARR | A321 | **`NIXIV 9P`** | **AKVUK** | **LT-GA03** | Nam | **SIN → SGN** | NIXIV 5B |
| **SIA184** | ARR | A359 | **`NIXIV 9P`** | **AKVUK** | **LT-GA03** | Nam | **SIN → SGN** | NIXIV 5B |
| **TGW306** | ARR | A320 | **`NIXIV 9P`** | **AKVUK** | **LT-GA03** | Nam | **SIN → SGN** | NIXIV 5B |
| VJC826 | ARR | A321 | `ANHOA 9P` | AKVUK | LT-GA03 | Tây Nam | KUL → SGN | ANBOV 5A |
| KAL470 | DEP | B77W | `PTH 9M` | PTH | — | Đông Bắc | SGN → ICN | PTH 5C |
| CSN8466 | DEP | A320 | `PTH 9M` | PTH | — | Bắc/ĐB | SGN → SZX | PATMA 5P |
| QTR970 | DEP | B77W | `DADEM 9M` | DADEM | — | Tây/Tây Bắc | SGN → KTI | SAPEN 5K |
| RLH5052 | DEP | A320 | `DADEM 9M` | DADEM | — | Tây Bắc | SGN → LJG | SAPEN 5K |
| RBA382 | DEP | A320 | `ELSAS 9M` | ELSAS | — | Đông Nam | SGN → BWN | ELSAS 5A |

**Đây chính là điều CX5 đòi hỏi.** Bốn chuyến từ Singapore (`VJC812`, `HVN650`, `SIA184`,
`TGW306`) hiện bay `M771/L644/W9` vào cửa **GUTAX của TSN**; sau phân chia chúng đi `NIXIV 9P`
vào cửa **LT-GA03 AKVUK** — đúng như PL8 cho thấy (luồng đến LT từ phía Nam qua `L637/L643`),
**không còn đi qua W9 nữa**. Đó cũng là lý do bảng PDF ghi "W9 đến: 100 % TSN" mà không mâu
thuẫn với quy tắc: số liệu *sau phân chia* của PDF đã phản ánh việc đổi tuyến.

Chia theo cửa vào LT: **LT-GA01 5 chuyến · LT-GA03 5 chuyến** (không chuyến nào dùng LT-GA02
DUKEK).

### 3.4 Khe thời gian — giữ NGUYÊN khe gốc, khe trống chính là kết quả

Mỗi chuyến giữ đúng **khe 150 s** nó có trong bảng 48 chuyến gốc. Khe nào chuyển sang Long
Thành thì ở TSN **bỏ trống** — đó chính là đại lượng cần đo.

```
Khe đến TSN giữ lại  : 3 4 5 _ 7 8 9 10 11 12 13 _ 15 _ _ 18 _ _ 21 22      (14 khe)
Khe đến chuyển sang LT: 1 2 _ _ _ 6 _ _ _ _ _ 14 _ 16 17 _ 19 20 _ _ 23 24  (10 khe)
Khe đi  TSN giữ lại  : 1 _ _ 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 21 (19 khe)
Khe đi  chuyển sang LT: _ 2 3 _ … 22 23 24                                   (5 khe)
```

Hai luồng đến **chạy gối nhau gần như toàn bộ thời lượng** (TSN 1 741 → 4 591 s; LT 1 441 →
4 440 s), nên phép đo phân cách giữa tàu bay hai sân bay vẫn có ý nghĩa đầy đủ.

### 3.5 Bản vá FL110 — giữ nguyên từ lượt 96 chuyến

V4.1 bỏ khống chế `+FL130` chặng đầu STAR nên cao độ rơi về *z của nét vẽ KMZ* = 13 000 ft cho
**cả hai** sân bay → hai luồng đến cắt nhau đúng 13 000 ft tại BIXEX. Đã **kẹp các điểm không
có khống chế trên STAR của TSN về FL110** (trong dải công bố 7 000 ft – FL120 của cửa vào TSN,
Bảng 38/P425), để FL130 lại cho luồng LT → **dự trữ 2 000 ft**. FL120 chỉ cho chênh đúng
1 000,0 ft, tức dự trữ bằng không.

Đo được trong lượt 27/12 (mục 25): **TSN qua BIXEX ở 11 000 ft, LT ở 13 000 ft.**

#### Ngoại lệ BIXEX 9F → FL130 (28/12/2026)

Chính bản vá trên **sinh ra một xung đột mới** mà lượt 96 chuyến chưa đo tới: **BIXEX vừa là
điểm RA** của SID `BIXEX 9D` (`+FL110`) **vừa là điểm VÀO** của STAR `BIXEX 9F`. Sau khi kẹp cả
năm STAR về FL110 thì luồng đi và luồng đến **cùng ở 11 000 ft và bay ngược chiều qua cùng một
fix** — đo được trên bản 27/12: `VJC1378` × `HVN1858` cách ngang **3,45 NM** với chênh cao
**0 ft**, kéo dài **47 s**. Đạt nếu áp 3 NM, **không đạt** nếu áp 5 NM.

Chủ dự án đính chính căn cứ ngày 28/12/2026: **SUBRY** (gom luồng về TSN) và **UNVOR** (gom
luồng về LT) là **hai khu chờ tách biệt**, đều `+FL130`. Vì vậy để STAR `BIXEX 9F` ở **FL130**
*không* làm hai luồng đến hai sân bay bay ngang nhau, mà lại tách đúng **2 000 ft** khỏi luồng
đi qua BIXEX. Bốn STAR còn lại giữ nguyên FL110.

Đo lại sau khi sửa: **không còn cặp đang bay nào cùng mực ở đường dài** — bốn cặp dưới 5 NM còn
lại đều ở **516–1 387 ft** quanh sân bay (giao cắt đi/đến ở độ cao thấp, nơi áp dụng phân cách
tại sân chứ không phải phân cách ra-đa).

---

## 4. Kết quả kiểm chứng — 32 mục, 32 ĐẠT

> **Cảnh báo về chính con số này.** Lượt 27/12 cũng đạt **28/28** — trong khi kịch bản vẫn có
> 10 chuyến bay sai hướng, 15 chuyến rẽ 160° ngay sau khi rời đất và cả 14 chuyến đến nhảy
> 523–579 m. "Tất cả đều ĐẠT" chỉ có nghĩa *không phép kiểm nào bắt được lỗi*, không có nghĩa
> *không còn lỗi*. Bốn mục 29–32 được thêm ngày 28/12 chính là để lấp những lỗ hổng ấy — xem
> mục 5.3.

Bộ kiểm chứng `_verify_tsnlt_chia48.py` **độc lập hoàn toàn**: không import module nào của bộ
sinh, tự đọc hồ sơ luật + thân `.scn` + vết mô phỏng, một công thức Vincenty duy nhất. **Năm
điều nó tự tính lại thay vì tin hồ sơ luật:**

1. **Nhánh nào là sân nào** — phân loại bằng **hình học** (cự ly nhỏ nhất từ mọi vị trí của tàu
   tới ngưỡng 25R so với ngưỡng 23R), không dùng tên callsign. Biên phân loại nhỏ nhất đo được
   **9,6 NM**.
2. **Phân chia 48 chuyến** — tự áp quy tắc 5.6.2 lên các trường *nguyên thuỷ* của hồ sơ khảo sát
   (`pham_vi` / `hang_VN` / `cu_ly_lon_vong_km`), **không đọc** trường kết luận
   `san_bay_sau_phan_chia`. Khớp **100 %** với hình học đo từ `.scn`.
3. **Bảng chia tải** — tự chép lại Bảng 31 / 12 / 40 và tự viết lại phép chia phần dư lớn nhất.
4. **Cửa nào khớp hướng bay thật** (mục 31) — tự đo phương vị TSN → sân bay đối ứng từ
   `airports.dat` và TSN → điểm vào/ra của từng phương thức từ geojson KMZ, rồi **tự chọn** cửa
   gần nhất. Không đọc trường `star`/`sid` để kết luận, chỉ để đối chiếu.
5. **Fix nào có khống chế công bố** (mục 30) — tự đọc `alt_raw` trong geojson để biết waypoint
   nào được miễn phép kiểm gradient, thay vì hỏi bộ sinh.

### 4.1 Kiểm tĩnh (18 mục)

| # | Mục | Trị đo được |
|---|---|---|
| 1 | `DTMULT` đúng một lần, tại `00:00:00.00` | 1 lần, đúng mốc |
| 2 | Không có `IC scenario/…` | 0 dòng / 16 092 dòng lệnh |
| 3 | **TỔNG ĐÚNG 48 LẦN CHUYẾN** | **48 ACID = 33 VVTS + 15 VVLT (31,2 %)**; 0 ACID trùng; 24 ARR (14+10) / 24 DEP (19+5); biên phân loại hình học ≥ **9,6 NM** |
| 4 | Mọi `ADDWPT` có CẢ cao độ VÀ tốc độ | **777 điểm**, 0 thiếu |
| 5 | `SPD` chỉ phát cho tàu đứng yên | 29 lệnh, 0 vi phạm |
| 6 | `VNAV ON` phát lại sau `SPD` | 24/24, độ trễ đúng 20,00 s |
| 7 | Loại tàu bay là mã ICAO trong `SYNONYM.NEW` | 6 loại, 0 lệch (không có `A21N__`) |
| 8 | Mỗi ACID ≥ 2 `ADDWPT` | 4 – **23** điểm |
| 9 | **Chia tải đến** — lệch Bảng 31 phải do hướng bay | mốc **GA01 11 / GA02 2 / GA03 1**; đo được **11 / 1 / 2**; **0 chuyến** lệch bảng mà không ở cửa gần nhất |
| 10 | **Chia tải đi** — lệch Bảng 12+40 phải do hướng bay | mốc **GD01 13 / GD02 2 / GD03 2 / GD04 2**; đo được **15 / 1 / 2 / 1**; **0 chuyến** lệch bảng mà không ở cửa gần nhất |
| 11 | Cao độ SID đơn điệu không giảm | **410 điểm**, **0 bước giảm**, cao độ cuối 7 000 – 29 000 ft |
| 12 | Khe thời gian là bội số của 150 s | 14 khe `[3,4,5,7…22]`, giãn cách `{150, 300, 450}` s = `{1,2,3} × 150`, span 2 850 s |
| 13 | **LD1** — không dùng mạch TS755 | 0 chuyến; gần nhất **3,79 NM** (kịch bản có SID Bắc rẽ phải nên "No DEP" không thoả) |
| 14 | Thu hồi tàu bay | 24 `DEL`; 0 tàu đọng; waypoint cuối của 24 DEP cách CHC 49–113 NM |
| 15 | **Phân chia 48 chuyến tự áp lại quy tắc 5.6.2** | 39 chuyến dữ liệu thật → 13 LT / 26 TSN; 9 chuyến quy ước → 2 LT / 7 TSN; **0 chuyến lệch** so với hình học; **0 chuyến quy ước thiếu `can_xac_nhan`** |
| **29** | **Góc rẽ giữa hai chặng liên tiếp** | lớn nhất **92,6°** (VJC804, waypoint 4); **0 waypoint** vượt 120° |
| **30** | **Gradient thiết kế đoạn leo 3,3 %** | 3 waypoint thuộc diện kiểm, **0 thiếu gradient** |
| **31** | **Cửa khớp hướng bay thật** | 33 chuyến đối chiếu, **0 chuyến lệch**; lệch hướng còn lại lớn nhất **44,5°** (hình học của chính bộ cửa) |

### 4.2 Kiểm động — mô phỏng headless thật (14 mục)

`performance_model = 'bada'`, lấy mẫu 1,0 s, chạy tới 5 300 s, 48 ACID, không ngoại lệ.

| # | Mục | VVTS (25R/25L) | VVLT (23R/23L) |
|---|---|---|---|
| 16 | Đủ 48 tàu bay | 48/48 có vết, 0 thiếu, 0 lạ | |
| 17 | **Giãn cách thực tại fix hội tụ** | TS754: 14 chuyến, **lệch lưới lớn nhất 0,05 s** | LT754: 10 chuyến, lệch lưới lớn nhất **0,07 s** |
| 18 | Giãn cách tại ngưỡng | 13 cặp · **133,1–449,5 s** · **5,52–19,30 NM** | 9 cặp · 144,2–894,0 s · 5,97–32,54 NM |
| 21 | Cao độ qua fix hội tụ | 3 000 ft, **lệch 0 ft**, 24/24 | |
| 22 | Cổng tốc độ 3.10.2 | 10 NM **164–177 kt** (yêu cầu 160–180) · 5 NM **150–156 kt** (yêu cầu 150–160) — **0 vi phạm / 24 chuyến** | |
| 23 | Chạm bánh và dừng hẳn | **24/24** có mẫu ≤ 1 ft và GS < 5 kt (14 TSN + 10 LT) | |
| 24 | `ntraf` không tăng đơn điệu | 37 bước giảm; đỉnh **26** (t = 2 917 s) | |
| 28 | Không trôi dạt | dịch chuyển lớn nhất giữa hai mẫu **0,102 NM** | |
| **32** | **Bước nhảy bay → lăn** | lớn nhất **16,1 m** ở **0 ft** (HVN921); **0/24** chuyến vượt 50 m | |

### 4.2b Bốn phép đo then chốt — trước và sau khi sửa

| Phép đo | Lượt 27/12 | Lượt 28/12 |
|---|---:|---:|
| Chuyến đi SID Bắc giữ hướng CHC được bao xa trước khi rẽ | **3,9–4,9 NM** ở 1 072–1 377 ft | **11,0–11,2 NM** ở **2 524–2 724 ft** |
| Bước nhảy vị trí khi chuyển bay → lăn (14 chuyến đến TSN) | **523–579 m** ở 65–75 ft | **≤ 16,1 m** ở **0 ft** |
| Cặp đang bay cùng < 5 NM và < 1 000 ft | 7 cặp, nhỏ nhất **3,45 NM** ở **11 000 ft** | 4 cặp, nhỏ nhất **4,01 NM**, **tất cả ở 516–1 387 ft** quanh sân bay — **không còn cặp cùng mực đường dài** |
| Chuyến đi rời đất trong phạm vi đường CHC (BADA) | 24/24, 41–50 s, 1 626–2 385 m | **không đổi** — 24/24, 41–50 s, 1 626–2 385 m |

### 4.3 Mục 19 — phân cách GIỮA tàu bay hai sân bay

```
224 640 lượt cặp-mẫu trên 5 070 mẫu thời gian có cả hai sân cùng bay
→ 0 lượt vi phạm (3 NM ngang VÀ 1000 ft đứng đồng thời), thuộc 0 cặp tàu bay
```

| | Cặp | Thời điểm | Ngang | Chênh cao |
|---|---|---:|---:|---:|
| Gần nhất về **cự ly ngang** | `HVN1885` × `VJC826` | 3 430 s | 1,10 NM | **8 410 ft** (4 000 / 12 410 ft) — vô hại |
| Gần nhất khi **chưa đủ phân cách đứng** | `HVN1371` × `QTR970` | 2 184 s | **12,56 NM** | 999 ft (3 000 / 2 001 ft) |

Xung đột do **chính engine** phát hiện (CDMETHOD STATEBASED, ZONER 3 NM / ZONEDH 1000 ft /
DTLOOK 300 s, RESO OFF):

| | Tổng | Cùng sân | **Khác sân** |
|---|---:|---:|---:|
| Xung đột (dự báo trong 300 s) | 201 | 199 | 2 (`HVN1346 × QTR970`, `VJC804 × VJC812`) |
| **Mất phân cách thực (LOS)** | 125 | 125 | **0** |

> Hai cặp "xung đột khác sân" là **dự báo 300 s về trước** của engine, không phải mất phân cách:
> phép đo độc lập ở trên (224 640 lượt cặp-mẫu, lọc > 10 ft) cho **0 lượt vi phạm**. Dự báo xa
> 5 phút trên hai quỹ đạo đang phân kỳ là bình thường khi `RESO OFF`.

> **So với lượt 96 chuyến:** ở đó cặp gần nhất chưa đủ phân cách đứng là **4,11 NM / 0 ft**. Ở
> đây cặp ấy cách tới **12,56 NM**. Lý do: tổng chỉ còn một nửa số tàu bay, và cặp
> `SIA184 × VJC826` từng chạm nhau tại ANHOA ở lượt 96 thì nay **cả hai cùng về Long Thành**
> nên không còn là cặp khác sân.
>
> **Cách đọc con số 125 LOS cùng sân — bẫy mục 4.4 của hướng dẫn.** Bộ phát hiện của engine
> **không lọc tàu trên mặt đất** (tàu đang lăn, xếp hàng tại điểm chờ, đỗ bến đều bị đếm). Phép
> đo đúng (lọc > 10 ft) nằm ở mục 19 và cho **0** vi phạm khác sân.

### 4.4 Mục 25 — BIXEX và ANHOA, hai điểm "dùng chung – tách theo độ cao"

Bảng 39 đánh dấu cả hai là *"Dùng chung – tách theo độ cao"* giữa TSN và LT; P67: *"SID ở dưới,
STAR và khu chờ ở trên, **phân cách tối thiểu 1000 ft**"*.

| Điểm | Chuyến TSN đi qua (bán kính 20 NM) | Chuyến LT đi qua | Mẫu có cả hai sân | Lượt ngang < 3 NM |
|---|---|---|---:|---:|
| **BIXEX** | 2 chuyến: `HVN1346` (đi) **11 000 ft** · `HVN1345` (đến) **13 000 ft** | 2 chuyến ở **13 000 ft** | 0 | **0** |
| **ANHOA** | 1 chuyến ở 13 500 ft | 1 chuyến ở 13 500 ft | **38** | **0** |

- **BIXEX:** sau ngoại lệ `BIXEX 9F → FL130` (mục 3.5), **luồng đi của TSN ở 11 000 ft còn luồng
  đến ở 13 000 ft — tách đúng 2 000 ft ngay trong nội bộ TSN**, đồng thời luồng đến của LT cũng ở
  13 000 ft nhưng **không trùng thời gian** (cửa sổ của `HVN1345` là 313–551 s, của LT là
  2 854–3 415 s). Đây chính là chỗ bản 27/12 có cặp `VJC1378 × HVN1858` cách **3,45 NM** cùng
  11 000 ft.
- **ANHOA:** hai luồng **cùng ở 13 500 ft** (khống chế **công bố** `+FL135` trên cả `VEPKI 9F`
  của TSN lẫn luồng đến LT qua XOBAV — **không được ghi đè số liệu công bố** nên không kẹp được
  như BIXEX). Lượt này có **38 mẫu thời gian** mà cả hai sân cùng có tàu trong bán kính 20 NM
  quanh ANHOA, nhưng **0 lượt** nào cự ly ngang dưới 3 NM. Dù vậy **rủi ro vẫn còn nguyên về
  thiết kế** — ở lưu lượng cao hơn đây là điểm phải xử lý. Ghi ở `can_xac_nhan`
  (`giao_cat_tai_ANHOA_chua_tach_duoc_bang_do_cao`).

### 4.5 Mục 26 — LD4, cửa ra dùng chung XOBAV và SARIP

| Cửa ra | DEP TSN đi qua (bán kính 15 NM) | DEP LT đi qua | Mẫu có cả hai | Cặp ngang < 3 NM |
|---|---:|---:|---:|---:|
| XOBAV | 2 | 0 | 0 | 0 |
| SARIP | 2 | 1 | 0 | 0 |

Hai luồng không trùng thời gian trong vùng. Cửa sổ thời gian từng chuyến được ghi đầy đủ trong
`.kiemchung.json` > `kiem_dong.ld4_cua_ra_dung_chung` để phép đo "0 cặp vi phạm" không ĐẠT một
cách rỗng tuếch.

---

## 5. Thẩm định bản "Ý kiến kịch bản" ngày 28/12/2026 — và những gì đã sửa

Một bản đánh giá độc lập (`Ý kiến kịch bản.docx`, 28/12/2026) nêu 3 lỗi phải sửa và 5 nội dung
nên điều chỉnh. **Đã kiểm chứng lại từng nhận định bằng số liệu đo, không chấp nhận theo lời.**

### 5.1 Bảng thẩm định — 4 đúng, 3 đúng một nửa, 2 sai

| Mục của bản ý kiến | Kết luận | Số liệu đo lại |
|---|---|---|
| §2 Nội dung đạt (số chuyến, CHC, giãn cách, phân cách, mặt đất) | ✅ **ĐÚNG** | Giãn cách cất cánh 134–166 s; MEDIUM sau A359 HVN250 = **149 s** ≥ 120 s (Doc 4444); **0 cặp** đang bay (cả hai > 500 ft) cùng < 3 NM và < 1 000 ft; mặt đất gần nhau nhất **77,2 m** |
| §3.1 18/24 chuyến đi chạy hết CHC vẫn ở 0 ft | ❌ **SAI** | Người đánh giá chạy bằng **OpenAP**; dự án dùng **BADA** (`FTS Server/settings.cfg:6`). Dưới BADA cả **24/24** rời đất sau **41–50 s**, chạy đà **1 626–2 385 m**, nằm trọn trong đường CHC. Điểm đúng ẩn sau đó: kịch bản **phụ thuộc cấu hình hiệu năng** mà trước đây không ghi ràng buộc ấy ở đâu — nay đã ghi (mục 7) |
| §3.2 Tàu đến nhảy vị trí khi chuyển bay → lăn | ⚠️ **ĐÚNG bản chất, SAI số liệu** | VVTS **14/14** (không phải 11/14): nhảy **523–579 m** ở **65–75 ft**. VVLT **10/10**: nhảy **3–65 m** ở **2–29 ft** (không phải 83 m – 1,1 km) |
| §3.2b "Mốc độ cao LT không thống nhất (252 / 0 ft)" | ❌ **SAI** | 252,16 ft = cao độ ngưỡng 23R công bố **202,16 ft** (Bảng 5 V4.1) **+ TCH 50 ft** ICAO. Lý do đã ghi sẵn trong `vvlt_48chuyen_rules.json` (`cao_do_vuot_nguong_ft`, `hai_moc_nay_khong_mau_thuan`) |
| §3.3 ≥ 4 chuyến hướng vào/ra không khớp chặng bay | ✅ **ĐÚNG — và chưa đủ** | **10 chuyến** lệch chứ không phải 6: ngoài VJC134, HVN214, VJC804, VJC307, HVN921, VJC217 còn có **VJC890** (SGN→KHH, Đông Bắc, bị gán DADEM 9C hướng Nam), **VFC8093** và **HVN1885** (SGN→VCS Côn Đảo, **Nam**, bị gán PATMA 9D hướng Bắc), **HVN1858** (VCS→SGN, **Nam**, bị gán BMT 9F cửa Bắc) |
| §4.1 Cao độ SID thấp hơn gradient 3,3 % | ✅ **ĐÚNG, số liệu khớp chính xác** | TS900 mang **473 ft** trên NIXIV 9C nhưng **911 ft** trên DADEM/POTIX 9C — *cùng một điểm, hai trị khác nhau*, tự nó đã cho thấy đây là **z của nét vẽ KMZ** chứ không phải khống chế công bố |
| §4.2 Vòng ~160° sau cất cánh 25L | ⚠️ **ĐÚNG hiện tượng, SAI số liệu, chưa trúng gốc** | Cắt góc **6,07 NM** chứ không phải 3 NM; điểm ấy **vốn đã là fly-by** nên đề xuất "xác định fly-by hay fly-over" không chạm tới gốc. Gốc rễ: xem 5.2 (a) |
| §4.3 Trùng mực 11 000 ft | ✅ **ĐÚNG, nặng hơn báo cáo** | Đã có sẵn, **không cần** "sau khi sửa 4.1": VJC1378 × HVN1858 tối thiểu **3,45 NM** cùng 11 000 ft, kéo dài **47 s** |
| §4.4 HVN307 ở 3 000 ft, cách ngưỡng ~10 NM | ✅ **ĐÚNG** | **10,5 NM**, trong khi 23 chuyến đến khác ở **30,6–140,0 NM** |
| §4.5 24 chuyến đi không có DEL, tiếp tục bay sau điểm cuối | ⚠️ **Nửa đúng, hệ quả SAI** | Đúng: **0/24** chuyến đi có DEL (cả 24 lệnh DEL đều của chuyến đến). Nhưng engine **tự xoá** tàu đang bay khi hết waypoint (`bluesky/traffic/autopilot.py:182`) — 11/19 chuyến đi TSN bị xoá **đúng tại** waypoint cuối, số còn lại vẫn đang bay khi hết giờ. Không chuyến nào "tiếp tục bay sau điểm cuối" |

**Hai đính chính về lý giải của bản ý kiến:**

1. §3.3 ghi *"có thể thuộc nhóm 9 chuyến thiếu O/D; quy ước quốc tịch hãng không xác định được
   hướng bay"* — **không đúng**. Cả 10 chuyến đều mang `can_cu: "du_lieu_that"`,
   `can_xac_nhan: false`, và **đã có sẵn** `chang_bang_LT` + `huong_bay_bang_LT` trong
   `tsnlt_chia48_25_23_rules.json`. Dữ liệu không thiếu — nó **không được dùng** khi gán cửa.
2. §4.1 đề xuất "phải đạt khoảng 1 200 ft" đo từ mốc cách cuối CHC ~6 NM. PDG của ICAO tính
   **từ DER** chứ không từ điểm rời đất; đo lại đúng mốc DER thì cự ly là **5,16 NM** và trị cần
   là **1 048 ft**.

### 5.2 Năm sửa chữa đã thực hiện

**(a) Cung lượn 79 điểm bị nén thành MỘT điểm — gốc rễ của cú rẽ 160°.**
Trong `vatm_procedures_VVTS.geojson`, chặng `Initial climb RWY 25L → TS910` của PATMA 9D và
BIXEX 9D **không phải đường thẳng**: nó là một **cung lượn phải vẽ bằng 79 điểm** (mạch
**25,98 NM** so với **14,21 NM** đường thẳng hai đầu — tỷ lệ **1,83**), vòng về phía tây/bắc sân
bay rồi mới sang đông vào TS910. `_build_tsnlt_chains.py` chỉ lấy `co[-1]` — toạ độ cuối chặng —
nên cung ấy biến thành một **gấp khúc 160,03°** ngay tại điểm `mực cao +3000 ft`. Đây là **chặng
cong duy nhất** trong cả 18 chặng SID của bộ (17 chặng còn lại tỷ lệ 1,00), nên lỗi chỉ đánh vào
nhóm SID Bắc.

Hệ quả đo được trên chính engine: LNAV chuyển fix trước khi tới nơi một cự ly
`turndist = R × tan(góc/2)` (`bluesky/traffic/activewpdata.py:173`) và **không có trần** — dù
chú thích dòng 84 của chính hàm đó ghi *"but max 4 times radius"*, trần ấy chưa bao giờ được
cài. Với góc 160,03° thì `tan(80,02°) = 5,68`; còn `ap.bankdef` bị bảng pha BADA **ghi đè tại
chỗ** về 15° trong pha cất cánh (`performance/legacy/performance.py:133` +
`traffic/traffic.py:159` `bphase[0]`), nên `R = (140 kt)² / (g × tan 15°) = 1 979 m` và
`turndist = 11 241 m = 6,07 NM`. **Khớp chính xác** số đo: VJC1378 giữ hướng 249,0° cho tới khi
còn 6,07 NM rồi mới bắt đầu rẽ, ở 1 366 ft — chỉ 4,8 NM sau khi rời đất.

Phép kiểm "cao độ đơn điệu không giảm" **không bắt được** lỗi này (35 → 3 000 → 4 272 → 6 000 →
29 000 đều tăng). Phép kiểm rẻ tiền đúng là **tỷ lệ mạch/thẳng của từng chặng**.

Đã sửa: giữ các đỉnh trung gian của mọi chặng có tỷ lệ > 1,05, thưa dần theo quy tắc "1 NM hoặc
15° — cái nào tới trước". Giữ **thừa** đỉnh cũng hại: `reached()` bỏ qua fix nằm trong 4 giây bay
(`activewpdata.py:96`).

| | Trước | Sau |
|---|---:|---:|
| Số điểm của chuỗi PATMA 9D | 5 | **23** |
| Góc rẽ lớn nhất trên chuỗi | **160,0°** | **53,2°** (tại DONXO — fix thật) |
| Góc rẽ tại điểm `+3000 ft` | **160,0°** | **7,6°** |
| `turndist` tại điểm đó | **6,07 NM** | **0,13 NM** |

**(b) Gán phương thức theo PHƯƠNG VỊ, không bốc ngẫu nhiên.**
`_build_tsnlt_chia48_rules.py` trước đây đổ phương thức vào một túi đúng số suất của Bảng 31 /
Bảng 12+40 rồi `random.shuffle` — **tổng** mỗi cửa khớp bảng, nhưng **từng chuyến** rơi vào cửa
bất kỳ. Nay bỏ hẳn phép bốc: với mỗi chuyến, đo phương vị TSN → sân bay đối ứng
(`airports.dat`) và phương vị TSN → điểm vào/ra của từng phương thức (**đo lại từ geojson KMZ
mỗi lần chạy**, không chép tay vào hằng số), rồi chọn phương thức có phương vị gần nhất. Tất
định; hoà thì lấy tên nhỏ hơn theo thứ tự chữ cái.

31/33 chuyến tra được toạ độ sân bay thật; 2 chuyến (`HVN921` → VDTI Techo, `VJC248` → VVTX Thọ
Xuân — hai sân không có trong `airports.dat`) dùng phương vị của **từ chỉ hướng** theo bàn 8
hướng, mang `can_xac_nhan_phuong_vi: true`.

> **Một tiêu chí bị bác bỏ bằng số đo.** Tôi đã thử tiêu chí "vòng thêm ít nhất"
> (`d(TSN→cửa) + d(cửa→đích) − d(TSN→đích)`) và nó cho kết quả **sai rõ rệt cho luồng đến**: 8
> chuyến từ phía Bắc (HAN, VII, HPH, HUE) bị đẩy sang **SAPEN 9F** — cửa TÂY — chỉ vì MOXEB nằm
> cách TSN 31 NM trong khi BMT cách 140 NM. Điểm vào STAR không phải nơi tàu bay "ghé qua": nó là
> fix trên đường hàng không từ hướng đó. Vì vậy tiêu chí dùng là **phương vị cửa**, không phải
> vòng thêm.

Theo đúng quyết định của chủ dự án 28/12/2026 ("hướng bay thật thắng"), tỷ lệ cửa lệch khỏi hai
bảng chia tải — độ lệch được đo và ghi trong `chia_tai_luong.do_lech_so_voi_bang`:

| Luồng | Mốc bảng | Thực tế | Lệch |
|---|---|---|---|
| Đến — TS-GA01 / GA02 / GA03 | 11 / 2 / 1 | **11 / 1 / 2** | 0 / −1 / +1 |
| Đi — TS-GD01 / GD02 / GD03 / GD04 | 13 / 2 / 2 / 2 | **15 / 1 / 2 / 1** | +2 / −1 / 0 / −1 |

Lệch hướng còn lại lớn nhất **44,5°** là **hình học của chính bộ cửa**, không phải gán sai: TSN
**không có cửa nào** nằm trong cung phần tư BẮC (337,5–22,5°). Cửa bắc nhất là PATMA **36,7°**
(đi) và BMT **37,8°** (đến), nên chuyến đi/đến Hà Nội (355,6°) tất yếu còn lệch ~41°. Chọn cửa
gần nhất đã là tối ưu — mục 31 của bộ kiểm chứng **tự tính lại** điều đó và đối chiếu.

**(c) TS900 nâng lên đúng PDG 3,3 %, và BIXEX 9F lên FL130.**
TS900 không có khống chế công bố nên trị cũ là z của nét vẽ. Đã thay bằng
`16 ft + 200 ft/NM × 5,16 NM = 1 048 ft` (ICAO Doc 8168 Vol II mục 2.2), gắn
`can_xac_nhan: true` kèm lý do. PDG **chỉ áp từ DER tới khống chế công bố đầu tiên** — sau điểm
ấy phương thức được phép bay bằng theo trị công bố, nên cung lượn của PATMA 9D ở 4 272 ft tại
25 NM **không** thuộc diện kiểm.

Về mực 11 000 ft: việc kẹp cả năm STAR về FL110 (lượt 96 chuyến) đã **sinh ra** một xung đột mới
mà lượt ấy chưa đo — BIXEX vừa là điểm **ra** của SID BIXEX 9D (+FL110) vừa là điểm **vào** của
STAR BIXEX 9F, nên sau khi kẹp thì cả hai cùng ở 11 000 ft và bay **ngược chiều** qua cùng một
fix. Chủ dự án đính chính căn cứ: **SUBRY** (gom luồng về TSN) và **UNVOR** (gom luồng về LT) là
**hai khu chờ tách biệt**, đều +FL130 — nên để STAR BIXEX 9F ở **FL130** không làm hai luồng đến
hai sân bay bay ngang nhau, mà lại tách đúng **2 000 ft** khỏi luồng đi qua BIXEX.

**(d) Mốc chuyển bay → lăn: đo đúng cái mình dùng.**
`_probe_tsnlt_48x2.py` đo thời điểm qua **NGƯỠNG 25R**, còn bộ sinh lại đặt lệnh MOVE đầu tiên
tại **TS25RTD** — điểm chạm bánh, cách ngưỡng **400 m**. Chênh lệch ấy biến thành bước nhảy vị
trí cho cả 14 chuyến đến. Đã thêm phép đo `dt_TS754_den_cham_banh_s` (đo đúng TS25RTD, trung
bình muộn hơn mốc ngưỡng **5,64 s**) và một bước **hiệu chuẩn 4/7**
(`_calib_tsnlt_chia48.py`) đo phần dư còn lại trên chính vết mô phỏng.

> **Hai bẫy đã trả giá ngay trong lúc viết bộ hiệu chuẩn, ghi lại để không ai lặp.**
> (1) Lần đầu hàm đo đi tìm **cực tiểu** của `d²` trên đoạn vết — nhưng tại thời điểm DELRTE tàu
> bay **vẫn chưa tới nơi** (còn 110–175 m), nên `d²` giảm đơn điệu và cực tiểu luôn rơi vào **mẫu
> cuối**. Sai lệch đo được mang dấu **âm** (−0,04 đến −0,96 s) trong khi thực tế phải **dương**.
> Phải **ngoại suy**, không phải nội suy — và tốc độ khép đích lấy từ **chính dịch chuyển** của
> hai mẫu cuối, không dùng tốc độ tức thời của engine.
> (2) Hiệu chỉnh phải **CỘNG DỒN**: vết dùng để đo là vết của lần sinh trước, đã mang sẵn hiệu
> chỉnh cũ, nên `lech` đo được chỉ là **phần dư**. Ghi đè thay vì cộng dồn thì vòng lặp bật về 0
> và bước nhảy quay lại như cũ. Và dấu của hai đối tượng **ngược nhau**: `t_td` là mốc DELRTE
> (tàu tới muộn ⇒ dời DELRTE muộn theo, `+`), còn `t_spawn` là lúc thả tàu (tàu tới muộn ⇒ thả
> sớm hơn, `−`).

**(e) HVN307 thả tại cửa vào AGSIS thay vì ngay tại LT754.**
`VVLT-48CHUYEN-LT754-23R23L.plan.json` ghi rõ `diem_tha_arr`: `"LT754"` cho HVN307 nhưng
`"AGSIS"` cho HVN409/VJC863 cùng phương thức — tức **hệ quả có ý** của `T_base` nhánh LT: cặp 1
phải qua LT754 lúc 960 s mà bay từ AGSIS hết **1 251,32 s** (đo bằng mô phỏng, không ước lượng
— `_probe_hvn307_agsis.py`), nên thả tại AGSIS sẽ cần `t_spawn` âm. Trong kịch bản ghép thì
nhánh LT đã được dời nên đủ chỗ. Đã kéo dài **riêng khối lệnh trên không của HVN307**, giữ
nguyên từng phần nghìn giây thời điểm qua LT754 — nên pha mặt đất, các khoá liên động DK1–DK5 và
mọi phép đo phân cách của nhánh LT **không hề bị động tới** (đúng quyết định "chỉ sửa HVN307").
Bộ sinh tự kiểm: nếu `t_spawn` ra số âm thì dừng với thông báo rõ phải tăng `T_base`.

### 5.3 Bốn phép kiểm mới — lấp đúng những lỗ hổng vừa lộ ra

Bộ kiểm chứng 28 mục của lượt 27/12 **đạt 28/28** trong khi kịch bản vẫn có 10 chuyến bay sai
hướng, 15 chuyến rẽ 160° ngay sau khi rời đất và cả 14 chuyến đến nhảy 523–579 m. Đó là thước đo
chính xác nhất của lỗ hổng. Bốn mục mới, mỗi mục ghi rõ lỗ hổng nó lấp:

| Mục | Lấp lỗ hổng | Tiêu chí |
|---|---|---|
| **29** Góc rẽ giữa hai chặng liên tiếp | "cao độ đơn điệu không giảm" không bắt được cung lượn bị nén | ≤ 120° tại mọi waypoint |
| **30** Gradient thiết kế đoạn leo | không có phép kiểm nào về PDG | ≥ 16 ft + 200 ft/NM × cự ly từ DER, cho waypoint **không có** khống chế công bố nằm trước khống chế đầu tiên — bộ kiểm **tự đọc geojson** để biết fix nào có khống chế |
| **31** Cửa khớp hướng bay thật | chia tải chỉ soát TỔNG mỗi cửa, không soát từng chuyến | bộ kiểm **tự đo** phương vị và **tự chọn** cửa gần nhất, phải trùng cửa đã gán |
| **32** Bước nhảy bay → lăn | mục 28 chỉ soát trôi dạt giữa hai mẫu liên tiếp *của chính vết*, mà bước nhảy do MOVE gây ra **không nằm trong vết** | ≤ 50 m giữa vị trí lúc DELRTE và đích MOVE đầu tiên |

Mục **9** và **10** cũng được viết lại cho đúng tiêu chí mới: hai bảng chia tải trở thành **mốc
đối chiếu**, và tiêu chí là *mọi chuyến lệch bảng đều phải đang ở cửa gần hướng bay thật nhất*.
Nếu một chuyến vừa lệch bảng **vừa** không ở cửa gần nhất thì vẫn là **LỖI**.

> Một bẫy nữa đã gặp khi viết mục 29: ban đầu nó nối thẳng vị trí `CRE` vào waypoint đầu tiên,
> nên 5 chuyến đi của VVLT báo góc rẽ 131–153°. Nhưng tàu đi được `CRE` tại **bến** rồi **lăn
> bằng MOVE** tới vị trí chờ — vị trí `CRE` không phải điểm đầu lộ trình bay. Đã kiểm lại
> `vatm_procedures_VVLT.geojson`: **không chặng SID nào của VVLT là cung lượn** (tỷ lệ mạch/thẳng
> đều 1,00), nên đó là báo động giả của chính phép kiểm, không phải lỗi kịch bản. Nay mục 29 chỉ
> nối `CRE` vào lộ trình với tàu ĐẾN.

### 5.4 Lỗi thật phát hiện được nhờ chạy mô phỏng lượt 27/12 — và đã sửa

#### Tàu bay đi ĐỨNG TRÊN ĐƯỜNG CHC 25L suốt 291 s trong khi tàu đến cắt qua

**Lần chạy đầu: mục 27 KHÔNG ĐẠT.** Đo được **1 cặp chồng thời gian** trên đường CHC 25L:

```
HVN1345 (đến) cắt qua 25L  2 080 – 2 085 s,  dọc trục 3 045–3 047 m
VJC354  (đi)  chiếm   25L  1 863 – 2 202 s,  dọc trục       107 m  (GS = 0,0 kt)
cự ly giữa hai tàu lúc đó: 2 940 m
```

**Nguyên nhân gốc là hệ quả của việc chia đôi.** Sau khi chia, khe của chuyến ĐI không còn liên
tục: `VJC890` ở khe 1 rồi nhảy thẳng tới `VJC354` ở khe 4, cách nhau 450 s. `VJC354` tới vị trí
chờ lúc 1 842 s và vào ngay đường CHC lúc 1 872 s, nhưng chỉ được chạy đà lúc 2 163 s (khoá DK2)
— nên nó **đứng trên mặt đường CHC 291 s**. Lượt 96 chuyến không bao giờ gặp tình huống này vì
khe nào cũng có chuyến.

**Đã chứng minh đây là lỗi thật, không phải lỗi tiêu chí:** chạy **đúng phép đo đó** trên vết của
kịch bản 96 chuyến (đã kiểm chứng 25/25) cho **0 cặp chồng thời gian** — 24/24 chuyến đến có
đoạn cắt qua 25L, 24/24 chuyến đi chiếm 25L, không cặp nào trùng. Tức chuẩn mực của dự án là
đường CHC **thật sự trống** khi tàu đến cắt qua.

**Cách sửa — chữa gốc chứ không che triệu chứng.** Thêm khoá **DK1b**: tàu đi **vào vị trí dừng
chờ trên đường CHC đúng lúc**, chậm nhất trong hai mốc "đường CHC đã trống" và "trước khi chạy
đà `BIEN_TREN_CHC_S` giây". Trị **25 s** lấy từ nhánh VVLT đã kiểm chứng 18/18
(`_gen_vvlt_48chuyen_23R23L.py`, hằng `BIEN_TREN_CHC_S`) kèm nguyên văn lý do của nó. Đồng thời
cửa sổ "chiếm đường CHC" dùng để soát được tính **từ lúc vào vị trí dừng chờ**, không phải từ
lúc chạy đà — *tàu đứng chờ trên mặt đường vẫn là tàu đang chiếm đường CHC*.

**Sau khi sửa:**

| | Trước | Sau |
|---|---:|---:|
| `VJC354` vào vị trí chờ | 1 872 s | **2 139 s** |
| `VJC354` chạy đà | 2 163 s | 2 163 s (**không đổi**) |
| Thời gian đứng trên CHC | **291 s** | **24 s** |
| Đoạn chiếm 25L dài nhất (cả 33 chuyến TSN) | 354 s | **72 s** |
| Cặp chồng thời gian trên 25L | **1** | **0** |

Lịch cất cánh **không đổi một giây nào** — DK1b chỉ dời thời điểm vào đường CHC. Khoảng trống
nhỏ nhất giữa hai đoạn chiếm của hai tàu khác nhau: **12,0 s** (`HVN1371 × VFC8093`).

Tiêu chí mục 27 cũng được **siết lại** nhân dịp này: soát **mọi cặp** tàu bay của VVTS
(đến×đi, đến×đến, đi×đi) thay vì chỉ đến×đi — hai tàu đến cắt qua cùng một điểm nên chồng thời
gian cũng là va chạm.

> Một lỗi nữa đã gặp và sửa trong quá trình dựng: vòng đẩy mốc cắt qua dùng biên trên `<=` gây
> **lặp vô hạn** (sau khi đẩy `t_cross = t_vuot + lề` thì chính cửa sổ đó vẫn khớp). Đã đổi sang
> một lượt tiến duy nhất với biên trên `<` chặt, ghi chú ngay tại chỗ trong mã.

---

## 6. Các mục CẦN XÁC NHẬN

Ghi đầy đủ trong `tsnlt_chia48_25_23_rules.json` > `can_xac_nhan_tong_hop` (**19 mục** — thêm
CX-I và CX-J ngày 28/12/2026). Sáu mục quan trọng nhất:

| Mã | Vấn đề |
|---|---|
| **CX-A** | **9 chuyến phân loại theo quy ước quốc tịch hãng** — không tra được O/D trong 6 bộ kế hoạch bay. Người dùng chốt phương án 2 ngày 27/12/2026. Sửa bằng cách đổi bảng `QUY_UOC_9` trong `_build_tsnlt_chia48_rules.py`. |
| **CX-B** | **`Bang_SID_STAR_VVLT.docx` CÓ chặng của cả 9 chuyến** — 8/9 khớp quy ước, duy nhất **`VJC890` lệch** (`SGN → KHH` = quốc tế hãng VN > 1 000 km → đáng lẽ sang LT). Xem mục 2.4. Ảnh hưởng: 31,3 % so với 33,3 %. |
| **CX-D** | **Loại tàu bay lệch giữa hai bảng nguồn** — `Bang_SID_STAR.docx` (TSN) và `Bang_SID_STAR_VVLT.docx` (LT) gán loại khác nhau cho cùng callsign (vd `HVN307` = A321 / B789; `HVN650` = A21N / A321). Một lần chuyến chỉ có MỘT loại tàu bay thật. Kịch bản dùng: nhánh TSN lấy loại của bảng TSN, nhánh LT lấy loại của bảng LT (vì khối lệnh LT đã hiệu chuẩn BADA theo đúng loại đó). Cả hai trị đều ghi trong `bang_48`. |
| **CX-H** | **Gán lại phương thức cho nhánh TSN** — 33 chuyến giữ callsign + loại tàu bay nhưng phương thức được gán lại. Không ánh xạ trực tiếp series-5 → series-9 được vì V4.1 **tái cấu trúc điểm vào**: STAR TSN của V4.1 chỉ còn BMT/BIXEX/TRN/VEPKI/SAPEN, trong khi series-5 dùng DOVIN/NIXIV/PTH/ANBOV. Từ 28/12/2026 việc gán dựa trên **phương vị hướng bay thật**, nên trường `huong_bay_thuc` / `chang_thuc` không chỉ để đối chiếu mà là **căn cứ gán**. |
| **CX-I** 🆕 | **Cao độ `TS900` là SUY DIỄN từ PDG 3,3 %** — điểm này không có khống chế trong bảng mã hoá PTB; trị cũ (473 ft trên NIXIV 9C, 911 ft trên DADEM/POTIX 9C) là *z của nét vẽ KMZ*. Đã thay bằng `16 ft + 200 ft/NM × 5,16 NM = 1 048 ft` (ICAO Doc 8168 Vol II mục 2.2). **Cần bảng mã hoá PTB chính thức để thay số suy diễn này.** |
| **CX-J** 🆕 | **Hai chuyến không tra được toạ độ sân bay đối ứng** — `HVN921` (VDTI, Techo Phnom Penh) và `VJC248` (VVTX, Thọ Xuân) không có trong `airports.dat`. Phương vị quy chiếu của hai chuyến này lấy từ **từ chỉ hướng** theo bàn 8 hướng (`Tây Bắc` = 315°, `Bắc` = 0°), mang `can_xac_nhan_phuong_vi: true`. Cả hai vẫn ra/vào cửa gần nhất, nhưng căn cứ yếu hơn 31 chuyến còn lại. |

Ngoài ra, giữ nguyên từ lượt 96 chuyến: hướng Đông/Đông Nam không có cửa ra TSN; không có bảng
chia luồng đi theo cửa ra trong Thuyết minh; đoạn hạ cuối 25R (`@280` ft là DA/OCA chứ không
phải cao độ vượt ngưỡng); độ cao vào STAR của TSN kẹp về FL110 (nay trừ `BIXEX 9F` ở FL130 —
mục 3.5); giao cắt tại ANHOA; tốc độ trên STAR series-9.

> **Một hạn chế kế thừa, CHƯA sửa.** Chín chuyến đến còn lại của nhánh Long Thành vẫn giữ bước
> nhảy **3–65 m** khi chuyển từ bay sang lăn, vì khối lệnh của chúng được nhập **nguyên văn** từ
> `VVLT-48CHUYEN-LT754-23R23L.scn` theo quyết định "chỉ sửa HVN307" (28/12/2026). Bước nhảy này
> nhỏ hơn ngưỡng kiểm 50 m nên mục 32 vẫn ĐẠT, nhưng nguyên nhân gốc — nhánh LT cũng đo mốc
> ngưỡng thay vì mốc chạm bánh — thì **vẫn còn** trong kịch bản nguồn.

**Một mục `can_xac_nhan` của lượt 96 chuyến đã BIẾN MẤT:** vì mỗi callsign nay chỉ khai thác tại
một sân bay, **không còn hậu tố `T`** — mục `callsign_nhanh_TSN` (nặng nhất của lượt trước)
không còn tồn tại.

---

## 7. Tệp sản phẩm và cách chạy lại

| Tệp | Vai trò |
|---|---|
| `tsnlt_chia48_rules.json` | Hồ sơ **khảo sát** bước 0/1 — trích dẫn nguyên văn tiêu chí, bảng PDF PL0–PL9, 39 chuyến + 9 chuyến (**chỉ đọc**, không ghi đè) |
| `tsnlt_chia48_25_23_rules.json` | Hồ sơ luật **hoàn chỉnh** — bảng chia 48, chia tải, cấu hình, `can_xac_nhan` |
| `_build_tsnlt_chia48_rules.py` | Dựng hồ sơ luật (chứa bảng `QUY_UOC_9`) |
| `_build_tsnlt_chia48_chains.py` | Dựng chuỗi điểm bay — **tái dùng nguyên** `_build_tsnlt_chains.py`, chỉ đổi hai đường dẫn |
| `_probe_tsnlt_chia48.py` | Đo thời gian bay bằng BADA (14 tổ hợp, mô phỏng headless thật) — đo tới **TS754** và tới **TS25RTD (chạm bánh)** |
| `_probe_hvn307_agsis.py` 🆕 | Đo thời gian bay `AGSIS → LT754` của HVN307 (B789) để kéo dài lộ trình — **1 251,32 s** |
| `_calib_tsnlt_chia48.py` 🆕 | **Hiệu chuẩn bước 4/7** — đo phần dư của mốc chạm bánh trên chính vết mô phỏng, **cộng dồn** qua các vòng |
| `_gen_tsnlt_chia48.py` | Sinh kịch bản gộp |
| `_verify_tsnlt_chia48.py` | Kiểm chứng độc lập, **32 mục** |
| `tests/test_kich_ban_chia48.py` | **Khoá bất biến** — 7 test, chạy trong CI (0,08 s) |
| `Kich_ban_TSN-LT_NEW/TSNLT-25-23-CHIA48.scn` | **Kịch bản** (955 692 byte) |
| `TSNLT-25-23-CHIA48.plan.json` · `.probe.json` · `.hvn307.json` · `.calib.json` · `.chains.json` · `.kiemchung.json` | Lịch bay, số đo, lộ trình HVN307, hiệu chuẩn, chuỗi điểm, kết quả kiểm chứng |

> **Bắt buộc `performance_model = 'bada'`** (`FTS Server/settings.cfg:6`). Tốc độ rời đất của 24
> chuyến đi lấy từ BADA `1,2 × Vstall(TO) + 5 kt` (140–151 kt tuỳ loại); chạy bằng **OpenAP** thì
> các trị ấy **thấp hơn tốc độ rời đất tối thiểu** của mô hình đó và 18/24 chuyến chạy hết đường
> CHC vẫn ở 0 ft. Đây chính là điều bản ý kiến 28/12 đo được — xem mục 5.1 §3.1.

```bash
# Dùng Python của môi trường ảo: .venv/Scripts/python.exe (Windows)
python "FTS Server/scenario/kiem_tra_moi_truong.py"                    # 12 mục, bắt buộc
python "FTS Server/scenario/_build_tsnlt_chia48_rules.py"
python "FTS Server/scenario/_build_tsnlt_chia48_chains.py"
python "FTS Server/scenario/_probe_tsnlt_chia48.py" --song-song 6      # ~4 phút
python "FTS Server/scenario/_probe_hvn307_agsis.py"                    # ~1 phút
python "FTS Server/scenario/_gen_tsnlt_chia48.py"
python "FTS Server/scenario/_verify_tsnlt_chia48.py" --static          # vài giây
python "FTS Server/scenario/_verify_tsnlt_chia48.py"                   # ~4 phút, có mô phỏng
python "FTS Server/scenario/_calib_tsnlt_chia48.py"                    # hiệu chuẩn bước 4/7
python "FTS Server/scenario/_gen_tsnlt_chia48.py"                      # sinh lại với hiệu chuẩn
python "FTS Server/scenario/_verify_tsnlt_chia48.py"                   # kiểm lại
python -m pytest tests/test_kich_ban_chia48.py                         # khoá bất biến
```

Vòng `verify → calib → gen → verify` lặp cho tới khi `calib` báo phần dư < 0,05 s. Lượt 28/12 cần
**hai vòng**: vòng 1 đưa 14 chuyến đến TSN về phần dư ±0,005 s, vòng 2 xử lý HVN307 (dấu hiệu
chỉnh của `t_spawn` ngược dấu với `t_td` — xem mục 5.2 d).

**Tái lập được:** chạy lại `gen` hai lần liên tiếp cho tệp `.scn` **giống hệt từng byte**
(`sha256 8b6ff4275d63842ea2c6f215196d4f1ffab948ff7d0d34d08a255c8844efbc16`). Seed cố định
`20261227`; phép gán phương thức **tất định** (không còn `random.shuffle`).

`.track.json` (5,6 MB) **không commit** — đã có trong `FTS Server/.gitignore:142`.

### Ghép hai nhánh

```
DELTA_LT = T_base(TSN) − T_base(LT) = 1260 − 960 = +300 s
→ TS754 khe 3 ở 1 560 s … khe 22 ở 4 410 s
→ LT754 khe 1 ở 1 260 s … khe 21 ở 4 260 s
```

> `T_base` giảm từ 1 440 s xuống **1 260 s** so với lượt 27/12 vì tập STAR của 14 chuyến đến đã
> đổi (gán theo phương vị), kéo theo `max(dt − (khe−1)×150)` đổi. Hệ quả: nhánh LT nay chạy sớm
> hơn 180 s so với nhánh TSN, nên **mức độ gối nhau giữa hai luồng khác lượt trước** — phép đo
> phân cách giữa hai sân bay (mục 19) vì thế phải đọc theo số của lượt này, không so với lượt cũ.

Bộ sinh **lọc ra 15 callsign** được chia về LT và nhập nguyên khối lệnh của chúng (3 462 lệnh,
riêng HVN307 được thay khối lệnh trên không — mục 5.2 e),
**bỏ 7 761 dòng** của 33 chuyến không về LT và **3 dòng cấu hình trùng** để chỉ còn **một**
`DTMULT` tại `00:00:00.00`. Bộ sinh **dừng và báo lỗi** nếu có callsign trùng giữa hai nhánh,
nếu tổng ≠ 48, hoặc nếu nhánh LT có lệnh rơi vào thời điểm âm sau khi dời.

> **Vì sao bỏ bớt chuyến của nhánh LT là an toàn:** thời điểm tương đối bên trong nhánh LT giữ
> **nguyên từng giây**, nên mọi khoá liên động mặt đất của nhánh đó (DK1–DK5, phân bổ bến, giải
> xung đột khi lăn) còn nguyên hiệu lực. Bỏ bớt tàu bay chỉ làm **thừa** phân cách, không bao
> giờ làm thiếu — và bộ kiểm chứng vẫn đo lại từ đầu trên vết mô phỏng thật.

---

## 8. Xác nhận: kịch bản 96 chuyến CÒN NGUYÊN

`TSNLT-25-23-48X2` là **một kịch bản khác** và không bị động tới:

```
sha256 Kich_ban_TSN-LT_NEW/TSNLT-25-23-48X2.scn
  = 93736c5317ce5093d5a36b73ffe0435d7b4eb956365c1a4bbf04db4256d0b2f9
```

— **khớp đúng** trị ghi trong `BaoCao_TSNLT_25_23_48x2.md` mục 8. Mọi tệp của lượt đó giữ nguyên
dấu thời gian 27/12 lúc 14:0x–14:5x (phiên làm việc này bắt đầu lúc 22:44):

`TSNLT-25-23-48X2.scn` · `.plan.json` · `.probe.json` · `.kiemchung.json` ·
`tsnlt_48x2_25_23_rules.json` · `tsnlt_48x2_chains.json` · `_build_tsnlt_48x2_rules.py` ·
`_build_tsnlt_chains.py` · `_probe_tsnlt_48x2.py` · `_gen_tsnlt_48x2.py` ·
`_verify_tsnlt_48x2.py` · `BaoCao_TSNLT_25_23_48x2.md`

Kịch bản mới dùng **tên gốc khác hoàn toàn** (`TSNLT-25-23-CHIA48`) và **bộ tệp riêng**; chỉ
`_build_tsnlt_chains.py` được **tái dùng ở chế độ chỉ đọc** (bộ dựng chuỗi CHIA48 nạp nó rồi ghi
đè hai hằng đường dẫn, không sửa một dòng mã nào).

`tests/test_kich_ban_chia48.py::test_kich_ban_96_chuyen_con_nguyen` **khoá điều này bằng test**:
kiểm `.scn` của lượt 96 vẫn còn, vẫn đúng 96 ACID với 48 hậu tố `T`, và bốn tệp then chốt của nó
vẫn tồn tại.

---

## 9. So sánh hai kịch bản

| | `TSNLT-25-23-48X2` | `TSNLT-25-23-CHIA48` |
|---|---|---|
| Câu hỏi mô phỏng | hai sân bay **chạy song song**, mỗi sân 48 lần chuyến | **chia** 48 lần chuyến hiện có của TSN ra hai sân |
| Tổng lần chuyến | 96 (48 + 48) | **48** (33 + 15) |
| Callsign | trùng nhau → phải thêm hậu tố `T` | **mỗi callsign đúng một lần**, không hậu tố |
| Nguồn chia | Bảng 31 / Bảng 12+40 cho mỗi sân, 24 chuyến/luồng | **quy tắc 5.6.2** chia 48 chuyến; rồi Bảng 31 / 12+40 cho 14+19 chuyến TSN |
| Đỉnh đồng thời | 52 tàu bay | **26** tàu bay |
| Cặp gần nhất chưa đủ phân cách đứng | 4,11 NM / 0 ft (ANHOA) | **12,56 NM** / 999 ft (`HVN1371 × QTR970`) |
| Lượt mẫu-cặp đo phân cách hai sân | — | **224 640** lượt, **0 vi phạm** |
| Kiểm chứng | **29 mục, 29 ĐẠT** | **32 mục, 32 ĐẠT** |
| Gán phương thức | theo phương vị (đồng bộ 29/12) | theo phương vị (28/12) |

Hai kịch bản **bổ sung cho nhau**: lượt 96 chuyến trả lời *"nếu cả hai sân bay đều chạy hết công
suất thiết kế thì vùng trời có chịu được không"*; lượt này trả lời *"với đúng nhu cầu hiện có của
TSN, sau khi chia thì mỗi sân bay nhận bao nhiêu và hai luồng có va nhau không"*.

> **Tình trạng pháp lý:** lớp `PTB-CONCEPT-V4` được chính nguồn đánh dấu là **dự thảo thiết kế**
> của nhóm thiết kế 12/2026, **chưa phải AIP công bố**; quy tắc phân chia là **giả định nghiên
> cứu**, chưa phải quyết định khai thác đã ban hành. Kịch bản này là **decision-support /
> non-operational**.
