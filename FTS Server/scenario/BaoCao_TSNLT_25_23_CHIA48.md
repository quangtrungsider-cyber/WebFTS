# Kịch bản TSNLT-25-23-CHIA48 — chia 48 lần chuyến của Tân Sơn Nhất ra hai sân bay

**Ngày lập:** 2026-12-27 · **Kịch bản:** `TSNLT-25-23-CHIA48` · **Kiểm chứng:** 28 mục, **28 ĐẠT, 0 KHÔNG ĐẠT**

| | |
|---|---|
| Quy mô | **48 lần chuyến** — **33 còn tại VVTS** (14 đến / 19 đi) + **15 chuyển sang VVLT** (10 đến / 5 đi), **cùng một tệp `.scn`** |
| Tỷ lệ chia | Long Thành nhận **15/48 = 31,3 %** số lần chuyến |
| Cấu hình | **C2** — TSN hạ **25R** / cất **25L**; Long Thành hạ **23R** / cất **23L** |
| Phương thức TSN | **MỚI** — lớp `PTB-CONCEPT-V4` (V4.1, 23/12/2026), series-9 |
| Thời lượng | 5 193 s = **86,5 phút** · 15 800 lệnh · 938 623 byte |
| Đỉnh đồng thời | **26 tàu bay** (t = 3 690 s) |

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
gian một lượng không đổi +480 s** cho cả nhánh. Nhờ vậy mỗi chuyến **bay phương thức VVLT theo
đúng hướng**, không giữ SID/STAR hiện hành của TSN:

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

Đo được trong lượt này (mục 25): **TSN qua BIXEX ở 11 000 ft, LT ở 13 000 ft.**

---

## 4. Kết quả kiểm chứng — 28 mục, 28 ĐẠT

Bộ kiểm chứng `_verify_tsnlt_chia48.py` **độc lập hoàn toàn**: không import module nào của bộ
sinh, tự đọc hồ sơ luật + thân `.scn` + vết mô phỏng, một công thức Vincenty duy nhất. **Ba
điều nó tự tính lại thay vì tin hồ sơ luật:**

1. **Nhánh nào là sân nào** — phân loại bằng **hình học** (cự ly nhỏ nhất từ mọi vị trí của tàu
   tới ngưỡng 25R so với ngưỡng 23R), không dùng tên callsign. Biên phân loại nhỏ nhất đo được
   **9,6 NM**.
2. **Phân chia 48 chuyến** — tự áp quy tắc 5.6.2 lên các trường *nguyên thuỷ* của hồ sơ khảo sát
   (`pham_vi` / `hang_VN` / `cu_ly_lon_vong_km`), **không đọc** trường kết luận
   `san_bay_sau_phan_chia`. Khớp **100 %** với hình học đo từ `.scn`.
3. **Bảng chia tải** — tự chép lại Bảng 31 / 12 / 40 và tự viết lại phép chia phần dư lớn nhất.

### 4.1 Kiểm tĩnh (15 mục)

| # | Mục | Trị đo được |
|---|---|---|
| 1 | `DTMULT` đúng một lần, tại `00:00:00.00` | 1 lần, đúng mốc |
| 2 | Không có `IC scenario/…` | 0 dòng / 15 800 dòng lệnh |
| 3 | **TỔNG ĐÚNG 48 LẦN CHUYẾN** | **48 ACID = 33 VVTS + 15 VVLT (31,2 %)**; 0 ACID trùng; 24 ARR (14+10) / 24 DEP (19+5); biên phân loại hình học ≥ **9,6 NM** |
| 4 | Mọi `ADDWPT` có CẢ cao độ VÀ tốc độ | 485 điểm, 0 thiếu |
| 5 | `SPD` chỉ phát cho tàu đứng yên | 29 lệnh, 0 vi phạm |
| 6 | `VNAV ON` phát lại sau `SPD` | 24/24, độ trễ đúng 20,00 s |
| 7 | Loại tàu bay là mã ICAO trong `SYNONYM.NEW` | 6 loại, 0 lệch (không có `A21N__`) |
| 8 | Mỗi ACID ≥ 2 `ADDWPT` | 4 – 18 điểm |
| 9 | **Chia tải đến** — tính lại từ Bảng 31 | mong đợi **GA01 11 / GA02 2 / GA03 1** = đo được |
| 10 | **Chia tải đi** — tính lại từ Bảng 12+40 | mong đợi **GD01 13 / GD02 2 / GD03 2 / GD04 2** = đo được |
| 11 | Cao độ SID đơn điệu không giảm | 121 điểm, **0 bước giảm** |
| 12 | Khe thời gian là bội số của 150 s | 14 khe `[3,4,5,7…22]`, giãn cách `{150, 300, 450}` s = `{1,2,3} × 150` |
| 13 | **LD1** — không dùng mạch TS755 | 0 chuyến; gần nhất **3,79 NM** (kịch bản có 15 chuyến SID Bắc rẽ phải nên "No DEP" không thoả) |
| 14 | Thu hồi tàu bay | 24 `DEL`; 0 tàu đọng; waypoint cuối của 24 DEP cách CHC 49–113 NM |
| 15 | **Phân chia 48 chuyến tự áp lại quy tắc 5.6.2** | 39 chuyến dữ liệu thật → 13 LT / 26 TSN; 9 chuyến quy ước → 2 LT / 7 TSN; **0 chuyến lệch** so với hình học; **0 chuyến quy ước thiếu `can_xac_nhan`** |

### 4.2 Kiểm động — mô phỏng headless thật (13 mục)

`performance_model = 'bada'`, lấy mẫu 1,0 s, chạy tới 5 300 s, 48 ACID, **84 901 mẫu**, không
ngoại lệ.

| # | Mục | VVTS (25R/25L) | VVLT (23R/23L) |
|---|---|---|---|
| 16 | Đủ 48 tàu bay | 48/48 có vết, 0 thiếu, 0 lạ | |
| 17 | **Giãn cách thực tại fix hội tụ** | TS754: 14 chuyến, khe `[1,2,3,5,…,20]`, **lệch lưới lớn nhất 0,03 s** | LT754: 10 chuyến, khe `[1,5,6,12,…,21]`, lệch lưới lớn nhất **0,99 s** |
| 18 | Giãn cách tại ngưỡng | 13 cặp · **134,0–454,0 s** · **5,83–19,64 NM** | 9 cặp · 144,2–894,0 s · 5,97–32,54 NM |
| 21 | Cao độ qua fix hội tụ | 3 000 ft, **lệch 0 ft**, 24/24 | |
| 22 | Cổng tốc độ 3.10.2 | 10 NM **164–177 kt** (yêu cầu 160–180) · 5 NM **150–156 kt** (yêu cầu 150–160) — **0 vi phạm / 24 chuyến** | |
| 23 | Chạm bánh và dừng hẳn | **24/24** có mẫu ≤ 1 ft và GS < 5 kt (14 TSN + 10 LT) | |
| 24 | `ntraf` không tăng đơn điệu | 37 bước giảm; đỉnh **26** (t = 3 690 s); chuỗi/300 s `0,1,2,6,9,13,19,20,22,23,22,23,24,24,20,21,17,11` | |
| 28 | Không trôi dạt | dịch chuyển lớn nhất giữa hai mẫu **0,297 NM** | |

### 4.3 Mục 19 — phân cách GIỮA tàu bay hai sân bay

```
204 654 lượt cặp-mẫu trên 4 414 mẫu thời gian có cả hai sân cùng bay
→ 0 lượt vi phạm (3 NM ngang VÀ 1000 ft đứng đồng thời), thuộc 0 cặp tàu bay
```

| | Cặp | Thời điểm | Ngang | Chênh cao |
|---|---|---:|---:|---:|
| Gần nhất về **cự ly ngang** | `VJC307` × `QTR970` | 2 943 s | 2,95 NM | **3 409 ft** (9 409 / 6 000 ft) — vô hại |
| Gần nhất khi **chưa đủ phân cách đứng** | `HVN1371` × `QTR970` | 2 364 s | **12,56 NM** | 999 ft (3 000 / 2 001 ft) |

Xung đột do **chính engine** phát hiện (CDMETHOD STATEBASED, ZONER 3 NM / ZONEDH 1000 ft /
DTLOOK 300 s, RESO OFF):

| | Tổng | Cùng sân | **Khác sân** |
|---|---:|---:|---:|
| Xung đột (dự báo trong 300 s) | 191 | 191 | **0** |
| **Mất phân cách thực (LOS)** | 122 | 122 | **0** |

> **So với lượt 96 chuyến:** ở đó có **1** xung đột khác sân và cặp gần nhất chưa đủ phân cách
> đứng là **4,11 NM / 0 ft**. Ở đây **0 xung đột khác sân** và cặp gần nhất chưa đủ phân cách
> đứng cách tới **12,56 NM**. Lý do: tổng chỉ còn một nửa số tàu bay, và cặp
> `SIA184 × VJC826` từng chạm nhau tại ANHOA ở lượt 96 thì nay **cả hai cùng về Long Thành**
> nên không còn là cặp khác sân.
>
> **Cách đọc con số 122 LOS cùng sân — bẫy mục 4.4 của hướng dẫn.** Bộ phát hiện của engine
> **không lọc tàu trên mặt đất** (tàu đang lăn, xếp hàng tại điểm chờ, đỗ bến đều bị đếm). Phép
> đo đúng (lọc > 10 ft) nằm ở mục 19 và cho **0** vi phạm khác sân.

### 4.4 Mục 25 — BIXEX và ANHOA, hai điểm "dùng chung – tách theo độ cao"

Bảng 39 đánh dấu cả hai là *"Dùng chung – tách theo độ cao"* giữa TSN và LT; P67: *"SID ở dưới,
STAR và khu chờ ở trên, **phân cách tối thiểu 1000 ft**"*.

| Điểm | Chuyến TSN đi qua (bán kính 20 NM) | Chuyến LT đi qua | Mẫu có cả hai sân | Lượt ngang < 3 NM |
|---|---|---|---:|---:|
| **BIXEX** | 3 chuyến ở **11 000 ft** | 2 chuyến ở **13 000 ft** | 0 | **0** |
| **ANHOA** | 1 chuyến ở 13 500 ft | 1 chuyến ở 13 500 ft | 0 | **0** |

- **BIXEX:** bản vá FL110 làm việc đúng như thiết kế — hai luồng **tách 2 000 ft**, và ngay cả
  khi trùng thời gian cũng đã đủ phân cách đứng.
- **ANHOA:** hai luồng **cùng ở 13 500 ft** (khống chế **công bố** `+FL135` trên cả `VEPKI 9F`
  của TSN lẫn luồng đến LT qua XOBAV — **không được ghi đè số liệu công bố** nên không kẹp được
  như BIXEX). Lượt này **không trùng thời gian** nên không có cặp nào; nhưng **rủi ro vẫn còn
  nguyên về thiết kế** — ở lưu lượng cao hơn đây là điểm phải xử lý. Ghi ở `can_xac_nhan`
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

## 5. Lỗi thật phát hiện được nhờ chạy mô phỏng — và đã sửa

### Tàu bay đi ĐỨNG TRÊN ĐƯỜNG CHC 25L suốt 291 s trong khi tàu đến cắt qua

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

Ghi đầy đủ trong `tsnlt_chia48_25_23_rules.json` > `can_xac_nhan_tong_hop` (17 mục). Bốn mục
quan trọng nhất:

| Mã | Vấn đề |
|---|---|
| **CX-A** | **9 chuyến phân loại theo quy ước quốc tịch hãng** — không tra được O/D trong 6 bộ kế hoạch bay. Người dùng chốt phương án 2 ngày 27/12/2026. Sửa bằng cách đổi bảng `QUY_UOC_9` trong `_build_tsnlt_chia48_rules.py`. |
| **CX-B** | **`Bang_SID_STAR_VVLT.docx` CÓ chặng của cả 9 chuyến** — 8/9 khớp quy ước, duy nhất **`VJC890` lệch** (`SGN → KHH` = quốc tế hãng VN > 1 000 km → đáng lẽ sang LT). Xem mục 2.4. Ảnh hưởng: 31,3 % so với 33,3 %. |
| **CX-D** | **Loại tàu bay lệch giữa hai bảng nguồn** — `Bang_SID_STAR.docx` (TSN) và `Bang_SID_STAR_VVLT.docx` (LT) gán loại khác nhau cho cùng callsign (vd `HVN307` = A321 / B789; `HVN650` = A21N / A321). Một lần chuyến chỉ có MỘT loại tàu bay thật. Kịch bản dùng: nhánh TSN lấy loại của bảng TSN, nhánh LT lấy loại của bảng LT (vì khối lệnh LT đã hiệu chuẩn BADA theo đúng loại đó). Cả hai trị đều ghi trong `bang_48`. |
| **CX-H** | **Gán lại phương thức cho nhánh TSN** — 33 chuyến giữ callsign + loại tàu bay nhưng phương thức được gán lại theo bảng chia tải. Không ánh xạ trực tiếp series-5 → series-9 được vì V4.1 **tái cấu trúc điểm vào**: STAR TSN của V4.1 chỉ còn BMT/BIXEX/TRN/VEPKI/SAPEN, trong khi series-5 dùng DOVIN/NIXIV/PTH/ANBOV. Trường `huong_bay_thuc` / `chang_thuc` ghi hướng và chặng thật để đối chiếu. |

Ngoài ra, giữ nguyên từ lượt 96 chuyến: hướng Đông/Đông Nam không có cửa ra TSN; không có bảng
chia luồng đi theo cửa ra trong Thuyết minh; đoạn hạ cuối 25R (`@280` ft là DA/OCA chứ không
phải cao độ vượt ngưỡng); độ cao vào STAR của TSN kẹp về FL110; giao cắt tại ANHOA; tốc độ trên
STAR series-9; cao độ `TS900` khác nhau theo từng SID.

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
| `_probe_tsnlt_chia48.py` | Hiệu chuẩn BADA (14 tổ hợp, mô phỏng headless thật) |
| `_gen_tsnlt_chia48.py` | Sinh kịch bản gộp |
| `_verify_tsnlt_chia48.py` | Kiểm chứng độc lập, 28 mục |
| `tests/test_kich_ban_chia48.py` | **Khoá bất biến** — 7 test, chạy trong CI (0,09 s) |
| `Kich_ban_TSN-LT_NEW/TSNLT-25-23-CHIA48.scn` | **Kịch bản** (938 623 byte) |
| `TSNLT-25-23-CHIA48.plan.json` · `.probe.json` · `.chains.json` · `.kiemchung.json` | Lịch bay, hiệu chuẩn, chuỗi điểm, kết quả kiểm chứng |

```bash
python "FTS Server/scenario/_build_tsnlt_chia48_rules.py"
python "FTS Server/scenario/_build_tsnlt_chia48_chains.py"
python "FTS Server/scenario/_probe_tsnlt_chia48.py" --song-song 6      # ~4 phút
python "FTS Server/scenario/_gen_tsnlt_chia48.py"
python "FTS Server/scenario/_verify_tsnlt_chia48.py" --static          # vài giây
python "FTS Server/scenario/_verify_tsnlt_chia48.py"                   # ~5 phút, có mô phỏng
python -m pytest tests/test_kich_ban_chia48.py                         # khoá bất biến
```

**Tái lập được:** chạy lại cả chuỗi `rules → chains → gen` cho tệp `.scn` **giống hệt từng byte**
(`sha256 f8da78e8c18424826854b17009046d9547479db6e2085ab86295b1eb1ece3e6d`). Seed cố định
`20261227`. Đã kiểm chứng bằng hai lần chạy liên tiếp.

`.track.json` (5,6 MB) **không commit** — đã có trong `FTS Server/.gitignore:142`.

### Ghép hai nhánh

```
DELTA_LT = T_base(TSN) − T_base(LT) = 1440 − 960 = +480 s
→ TS754 khe 3 ở 1 740 s … khe 22 ở 4 590 s
→ LT754 khe 1 ở 1 440 s … khe 21 ở 4 440 s
```

Bộ sinh **lọc ra 15 callsign** được chia về LT và nhập nguyên khối lệnh của chúng (3 458 lệnh),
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
| Đỉnh đồng thời | 51 tàu bay | **26** tàu bay |
| Xung đột khác sân | 1 cặp (đã sửa bằng FL110) | **0 cặp** |
| Cặp gần nhất chưa đủ phân cách đứng | 4,11 NM / 0 ft (ANHOA) | **12,56 NM** / 999 ft |
| Kiểm chứng | 25 mục, 25 ĐẠT | **28 mục, 28 ĐẠT** |

Hai kịch bản **bổ sung cho nhau**: lượt 96 chuyến trả lời *"nếu cả hai sân bay đều chạy hết công
suất thiết kế thì vùng trời có chịu được không"*; lượt này trả lời *"với đúng nhu cầu hiện có của
TSN, sau khi chia thì mỗi sân bay nhận bao nhiêu và hai luồng có va nhau không"*.

> **Tình trạng pháp lý:** lớp `PTB-CONCEPT-V4` được chính nguồn đánh dấu là **dự thảo thiết kế**
> của nhóm thiết kế 12/2026, **chưa phải AIP công bố**; quy tắc phân chia là **giả định nghiên
> cứu**, chưa phải quyết định khai thác đã ban hành. Kịch bản này là **decision-support /
> non-operational**.
