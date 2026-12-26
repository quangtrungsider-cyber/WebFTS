# Hợp nhất dữ liệu bay tháng 11 — bảng chuẩn hoá, Peak Day & Typical Day

> Sinh tự động bởi `FTS Server/tools/hop_nhat_fpl_thang11.py`. **Chỉ đọc nguồn — không sửa, không di chuyển tệp gốc.**

> Mọi con số trong tài liệu này do script đếm. Tiền đề và các bẫy của bộ dữ liệu nằm ở `docs/FPL_THANG11_DATA_AUDIT.md` — đọc tệp đó trước.

> Bảng chuẩn hoá: `FTS Server/data/fpl_thang11_hop_nhat.json` — **88,482 bản ghi** (49,790 cất/hạ + 21,004 quá cảnh MB + 17,688 quá cảnh MN).


## 1. Peak Day và Typical Day

| | Ngày | Movement | Vị trí trong 30 ngày |
|---|---|---:|---|
| **Peak Day** | **2026-11-29** | **2,253** | hạng 1/30 (cao nhất) |
| **Typical Day** | **2026-11-19** | **2,095** | hạng 15/30 tính từ thấp lên |

**Tiêu chí định lượng**

- *Peak Day* = ngày có **nhiều movement nhất**. `2026-11-29` đạt **2,253** lần cất/hạ cánh trên đất Việt Nam, so với trung bình **2,088**/ngày (**+7.9%**) và so với ngày thấp nhất `2026-11-04` (1,847).
- *Typical Day* = ngày **gần trung vị nhất**. Trung vị 30 ngày là **2,096.0** movement; `2026-11-19` đạt **2,095** — lệch **1.0** movement (**0.05%**), nhỏ nhất trong 30 ngày.
- Dải movement/ngày: **1,847 – 2,253**; độ lệch chuẩn **93** (**4.5%** so với trung bình) → tháng này **không có ngày nào đột biến**; chênh đỉnh-đáy chỉ **1.22 lần**.

> ⚠️ Hai con số này **chỉ tính từ nguồn cất/hạ**. Nhóm quá cảnh không sinh movement nào (mục 4) nên không ảnh hưởng tới việc chọn ngày; nhưng tải quá cảnh của hai ngày được chọn vẫn liệt ở bảng mục 3.


## 2. Kiểm chứng chéo với bản kiểm kê

| Đại lượng | Script này đếm | `FPL_THANG11_DATA_AUDIT.md` | Khớp |
|---|---:|---:|:---:|
| Bản ghi cất/hạ | 49,790 | 49,790 | ✅ |
| Movement **trước** khi loại `VVVT`/`VVGL` | 62,687 | 62,687 | ✅ |
| Movement **sau** khi loại (quy tắc 6) | **62,642** | — | — |
| Chênh lệch do loại 2 sân quân sự | 45 | — | — |

Hai sân bay quân sự xuất hiện ở **49 lượt đầu mút** (`VVVT` 33 + `VVGL` 16) trải trên **45 bản ghi**. Trong đó **45 lượt là movement thật**; 4 lượt còn lại nằm trên bản ghi `CNL` nên vốn đã × 0. Trừ đi đúng bấy nhiêu: 62,687 − 45 = **62,642** — khớp tuyệt đối với con số script đếm độc lập.

Hai phép kiểm chéo độc lập của nhóm quá cảnh (tệp tự khai số bản ghi):

| Tệp | Script đếm | Tệp tự khai | Khớp |
|---|---:|---:|:---:|
| `QC MB thang 11.2025.xlsx` (30 hàng `Ngày bay: … (N)`) | 21,004 | 21,004 | ✅ |
| `QC MN Thang 11.2025.xls` (hàng `Tổng cộng`) | 17,688 | 17,688 | ✅ |

`QC MB` tự khai số chuyến **cho từng ngày** ở hàng phân cách — cả **30/30 ngày** khớp với số script đếm (0 ngày lệch). Đây là phép kiểm mạnh hơn tổng số: nó bắt được cả lỗi gán nhầm ngày.

Hai tệp quá cảnh dùng **chung một dải `Id chuyến bay`** nhưng **giao nhau = 0** (21,004 Id của MB và 17,688 Id của MN hoàn toàn rời nhau, mỗi Id xuất hiện đúng 1 lần) → ghép hai tệp lại **không** đếm trùng chuyến nào.


## 3. Bảng từng ngày

`Bản ghi` = tổng cả 3 nguồn. `Movement` = lần cất/hạ cánh trên đất Việt Nam (chỉ nguồn cất/hạ sinh ra). `Cất`/`Hạ` tách từ movement.

| Ngày | Bản ghi | ├ cất/hạ | ├ QC MB | ├ QC MN | **Movement** | Cất | Hạ | Huỷ (CNL) | |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `2026-11-01` | 2,922 | 1,668 | 666 | 588 | **2,151** | 1,076 | 1,075 | 126 | `███████████████████████████` |
| `2026-11-02` | 2,829 | 1,558 | 680 | 591 | **1,985** | 994 | 991 | 137 | `█████████████████████████` |
| `2026-11-03` | 2,841 | 1,605 | 647 | 589 | **1,959** | 977 | 982 | 189 | `████████████████████████` |
| `2026-11-04` | 2,834 | 1,536 | 656 | 642 | **1,847** | 934 | 913 | 161 | `███████████████████████` |
| `2026-11-05` | 2,932 | 1,584 | 744 | 604 | **1,936** | 967 | 969 | 167 | `████████████████████████` |
| `2026-11-06` | 2,802 | 1,597 | 733 | 472 | **2,066** | 1,032 | 1,034 | 121 | `██████████████████████████` |
| `2026-11-07` | 2,944 | 1,682 | 645 | 617 | **2,019** | 1,009 | 1,010 | 205 | `█████████████████████████` |
| `2026-11-08` | 2,931 | 1,653 | 657 | 621 | **2,124** | 1,066 | 1,058 | 132 | `██████████████████████████` |
| `2026-11-09` | 2,931 | 1,593 | 693 | 645 | **2,003** | 1,004 | 999 | 159 | `█████████████████████████` |
| `2026-11-10` | 2,884 | 1,611 | 717 | 556 | **1,963** | 977 | 986 | 190 | `████████████████████████` |
| `2026-11-11` | 2,864 | 1,642 | 668 | 554 | **2,028** | 1,012 | 1,016 | 163 | `█████████████████████████` |
| `2026-11-12` | 2,898 | 1,655 | 669 | 574 | **2,071** | 1,032 | 1,039 | 163 | `██████████████████████████` |
| `2026-11-13` | 2,952 | 1,710 | 649 | 593 | **2,127** | 1,069 | 1,058 | 192 | `██████████████████████████` |
| `2026-11-14` | 3,028 | 1,708 | 684 | 636 | **2,110** | 1,054 | 1,056 | 188 | `██████████████████████████` |
| `2026-11-15` | 3,005 | 1,737 | 679 | 589 | **2,188** | 1,089 | 1,099 | 173 | `███████████████████████████` |
| `2026-11-16` | 2,944 | 1,631 | 703 | 610 | **2,055** | 1,031 | 1,024 | 162 | `██████████████████████████` |
| `2026-11-17` | 2,912 | 1,630 | 678 | 604 | **2,006** | 1,001 | 1,005 | 180 | `█████████████████████████` |
| `2026-11-18` | 2,927 | 1,673 | 673 | 581 | **2,078** | 1,045 | 1,033 | 173 | `██████████████████████████` |
| `2026-11-19`  **← TYPICAL** | 2,980 | 1,688 | 681 | 611 | **2,095** | 1,042 | 1,053 | 175 | `██████████████████████████` |
| `2026-11-20` | 2,943 | 1,667 | 670 | 606 | **2,175** | 1,084 | 1,091 | 122 | `███████████████████████████` |
| `2026-11-21` | 3,025 | 1,724 | 685 | 616 | **2,205** | 1,105 | 1,100 | 147 | `███████████████████████████` |
| `2026-11-22` | 2,999 | 1,707 | 694 | 598 | **2,205** | 1,106 | 1,099 | 130 | `███████████████████████████` |
| `2026-11-23` | 2,932 | 1,636 | 684 | 612 | **2,092** | 1,045 | 1,047 | 149 | `██████████████████████████` |
| `2026-11-24` | 2,984 | 1,713 | 663 | 608 | **2,208** | 1,103 | 1,105 | 147 | `███████████████████████████` |
| `2026-11-25` | 3,041 | 1,701 | 697 | 643 | **2,141** | 1,072 | 1,069 | 169 | `███████████████████████████` |
| `2026-11-26` | 3,014 | 1,693 | 738 | 583 | **2,121** | 1,055 | 1,066 | 164 | `██████████████████████████` |
| `2026-11-27` | 3,028 | 1,720 | 779 | 529 | **2,195** | 1,102 | 1,093 | 164 | `███████████████████████████` |
| `2026-11-28` | 3,045 | 1,691 | 805 | 549 | **2,139** | 1,068 | 1,071 | 145 | `███████████████████████████` |
| `2026-11-29`  **← PEAK** | 3,103 | 1,740 | 823 | 540 | **2,253** | 1,126 | 1,127 | 135 | `████████████████████████████` |
| `2026-11-30` | 3,008 | 1,637 | 844 | 527 | **2,097** | 1,052 | 1,045 | 156 | `██████████████████████████` |
| **Tổng** | **88,482** | 49,790 | 21,004 | 17,688 | **62,642** | 31,329 | 31,313 | 4,784 | |

> Ngày của nhóm quá cảnh đã được **ánh xạ 11/2025 → 11/2026 theo đúng ngày-trong-tháng** (quy tắc 7). Trường `ngay_nguon` trong JSON vẫn giữ ngày gốc để truy ngược.


## 4. Vì sao quá cảnh đóng góp 0 movement

Đã quét toàn bộ **38,692 bản ghi quá cảnh**: số bản ghi có ít nhất một đầu mút là sân bay `VV*` = **0** — kể cả khi tính luôn `VVVT`/`VVGL`. Đúng theo định nghĩa: chuyến quá cảnh bay xuyên FIR mà **không hạ cánh** ở Việt Nam, nên `movement_tai_vn` = 0 cho cả hai nguồn. Hai ngày được chọn ở mục 1 vì vậy **không phụ thuộc** vào giả định lệch năm của nhóm quá cảnh (mục 9.4).

Giá trị của nhóm quá cảnh **không nằm ở movement** mà ở **tải FIR**: trung bình **1,290 chuyến xuyên FIR/ngày** (700 FIR Hà Nội + 590 FIR Hồ Chí Minh) — bằng **62%** so với số movement, tức khối lượng điều hành đáng kể mà bảng cất/hạ không thấy.

`QC MB` ghi cột `FIR` = `Hà Nội` 21,004 bản ghi → đây là dữ liệu **FIR Hà Nội**, một giá trị duy nhất cho toàn tệp. `QC MN` không có cột `FIR`.


## 5a. Từng sân bay — Peak Day `2026-11-29`

21 sân bay có hoạt động · **2,253 movement** · giờ cao điểm toàn mạng **10:00 UTC = 17:00 giờ VN** (133 movement)

| Sân bay | Cất | Hạ | Tổng | Giờ cao điểm cất (UTC/VN) | Giờ cao điểm hạ (UTC/VN) | Giờ cao điểm chung |
|---|---:|---:|---:|---|---|---|
| `VVTS` | 373 | 376 | **749** | 23/06 (24) | 12/19 (25) | 03/10 (44) |
| `VVNB` | 342 | 340 | **682** | 10/17 (21) | 07/14 (22) | 10/17 (43) |
| `VVDN` | 127 | 126 | **253** | 11/18 (12) | 05/12 (11) | 05/12 (19) |
| `VVPQ` | 84 | 82 | **166** | 05/12 (9) | 08/15 (8) | 05/12 (16) |
| `VVCR` | 53 | 53 | **106** | 07/14 (5) | 02/09 (7) | 02/09 (11) |
| `VVDL` | 22 | 23 | **45** | 02/09 (3) | 00/07 (3) | 00/07 (5) |
| `VVCI` | 20 | 20 | **40** | 14/21 (4) | 13/20 (4) | 13/20 (5) |
| `VVCS` | 16 | 17 | **33** | 02/09 (2) | 09/16 (3) | 09/16 (5) |
| `VVVH` | 14 | 14 | **28** | 02/09 (3) | 00/07 (2) | 02/09 (4) |
| `VVPB` | 14 | 14 | **28** | 11/18 (2) | 00/07 (2) | 00/07 (3) |
| `VVCT` | 10 | 10 | **20** | 08/15 (3) | 07/14 (3) | 01/08 (3) |
| `VVBM` | 9 | 8 | **17** | 02/09 (2) | 01/08 (2) | 01/08 (3) |
| `VVTX` | 8 | 9 | **17** | 16/23 (2) | 15/22 (3) | 15/22 (4) |
| `VVPC` | 8 | 7 | **15** | 01/08 (2) | 11/18 (2) | 01/08 (3) |
| `VVRG` | 6 | 6 | **12** | 00/07 (1) | 01/08 (2) | 01/08 (2) |
| `VVDH` | 6 | 6 | **12** | 03/10 (2) | 02/09 (2) | 03/10 (3) |
| `VVCA` | 5 | 6 | **11** | 04/11 (2) | 03/10 (2) | 03/10 (2) |
| `VVPK` | 5 | 5 | **10** | 00/07 (1) | 00/07 (1) | 00/07 (2) |
| `VVTH` | 2 | 2 | **4** | 06/13 (1) | 05/12 (1) | 06/13 (2) |
| `VVVD` | 1 | 2 | **3** | 04/11 (1) | 03/10 (1) | 03/10 (1) |
| `VVDB` | 1 | 1 | **2** | 08/15 (1) | 08/15 (1) | 08/15 (2) |

Phân bố movement theo giờ UTC — `2026-11-29`:

| Giờ UTC | Giờ VN | Movement | |
|---:|---:|---:|---|
| 00 | 07 | 87 | `██████████████████████` |
| 01 | 08 | 105 | `███████████████████████████` |
| 02 | 09 | 129 | `█████████████████████████████████` |
| 03 | 10 | 116 | `██████████████████████████████` |
| 04 | 11 | 116 | `██████████████████████████████` |
| 05 | 12 | 118 | `██████████████████████████████` |
| 06 | 13 | 116 | `██████████████████████████████` |
| 07 | 14 | 128 | `█████████████████████████████████` |
| 08 | 15 | 120 | `███████████████████████████████` |
| 09 | 16 | 121 | `███████████████████████████████` |
| 10 | 17 | 133 | `██████████████████████████████████` |
| 11 | 18 | 116 | `██████████████████████████████` |
| 12 | 19 | 117 | `██████████████████████████████` |
| 13 | 20 | 121 | `███████████████████████████████` |
| 14 | 21 | 111 | `████████████████████████████` |
| 15 | 22 | 92 | `████████████████████████` |
| 16 | 23 | 82 | `█████████████████████` |
| 17 | 00 | 86 | `██████████████████████` |
| 18 | 01 | 55 | `██████████████` |
| 19 | 02 | 45 | `████████████` |
| 20 | 03 | 24 | `██████` |
| 21 | 04 | 16 | `████` |
| 22 | 05 | 30 | `████████` |
| 23 | 06 | 69 | `██████████████████` |

## 5b. Từng sân bay — Typical Day `2026-11-19`

20 sân bay có hoạt động · **2,095 movement** · giờ cao điểm toàn mạng **05:00 UTC = 12:00 giờ VN** (127 movement)

| Sân bay | Cất | Hạ | Tổng | Giờ cao điểm cất (UTC/VN) | Giờ cao điểm hạ (UTC/VN) | Giờ cao điểm chung |
|---|---:|---:|---:|---|---|---|
| `VVTS` | 341 | 341 | **682** | 23/06 (23) | 05/12 (25) | 05/12 (46) |
| `VVNB` | 324 | 327 | **651** | 11/18 (20) | 13/20 (23) | 13/20 (39) |
| `VVDN` | 123 | 120 | **243** | 07/14 (10) | 04/11 (10) | 05/12 (19) |
| `VVPQ` | 81 | 82 | **163** | 04/11 (9) | 08/15 (9) | 04/11 (16) |
| `VVCR` | 51 | 55 | **106** | 14/21 (6) | 02/09 (7) | 17/00 (10) |
| `VVCI` | 18 | 19 | **37** | 08/15 (3) | 12/19 (3) | 08/15 (5) |
| `VVDL` | 15 | 15 | **30** | 01/08 (3) | 00/07 (3) | 00/07 (4) |
| `VVCT` | 13 | 13 | **26** | 03/10 (3) | 01/08 (2) | 03/10 (4) |
| `VVVH` | 12 | 12 | **24** | 11/18 (3) | 00/07 (2) | 11/18 (4) |
| `VVPB` | 12 | 11 | **23** | 01/08 (3) | 00/07 (2) | 01/08 (3) |
| `VVBM` | 8 | 10 | **18** | 08/15 (2) | 00/07 (2) | 01/08 (3) |
| `VVCS` | 9 | 9 | **18** | 06/13 (2) | 06/13 (2) | 06/13 (4) |
| `VVRG` | 7 | 8 | **15** | 23/06 (2) | 00/07 (1) | 01/08 (2) |
| `VVTX` | 7 | 7 | **14** | 02/09 (2) | 01/08 (2) | 01/08 (3) |
| `VVPC` | 6 | 7 | **13** | 07/14 (2) | 00/07 (2) | 00/07 (3) |
| `VVDH` | 5 | 5 | **10** | 02/09 (3) | 01/08 (3) | 01/08 (3) |
| `VVPK` | 4 | 4 | **8** | 01/08 (1) | 01/08 (1) | 01/08 (2) |
| `VVCA` | 4 | 4 | **8** | 04/11 (2) | 03/10 (2) | 03/10 (2) |
| `VVTH` | 1 | 3 | **4** | 07/14 (1) | 01/08 (1) | 01/08 (1) |
| `VVDB` | 1 | 1 | **2** | 08/15 (1) | 08/15 (1) | 08/15 (2) |

Phân bố movement theo giờ UTC — `2026-11-19`:

| Giờ UTC | Giờ VN | Movement | |
|---:|---:|---:|---|
| 00 | 07 | 85 | `███████████████████████` |
| 01 | 08 | 113 | `██████████████████████████████` |
| 02 | 09 | 112 | `██████████████████████████████` |
| 03 | 10 | 109 | `█████████████████████████████` |
| 04 | 11 | 110 | `█████████████████████████████` |
| 05 | 12 | 127 | `██████████████████████████████████` |
| 06 | 13 | 111 | `██████████████████████████████` |
| 07 | 14 | 109 | `█████████████████████████████` |
| 08 | 15 | 125 | `█████████████████████████████████` |
| 09 | 16 | 116 | `███████████████████████████████` |
| 10 | 17 | 111 | `██████████████████████████████` |
| 11 | 18 | 115 | `███████████████████████████████` |
| 12 | 19 | 111 | `██████████████████████████████` |
| 13 | 20 | 104 | `████████████████████████████` |
| 14 | 21 | 102 | `███████████████████████████` |
| 15 | 22 | 78 | `█████████████████████` |
| 16 | 23 | 70 | `███████████████████` |
| 17 | 00 | 77 | `█████████████████████` |
| 18 | 01 | 41 | `███████████` |
| 19 | 02 | 33 | `█████████` |
| 20 | 03 | 21 | `██████` |
| 21 | 04 | 14 | `████` |
| 22 | 05 | 31 | `████████` |
| 23 | 06 | 70 | `███████████████████` |

## 6. Đo lường quyết định: `CRAFT_T` hay `CRAFT_P` là loại tàu bay thật?

Bản kiểm kê để ngỏ câu hỏi này (mục 7 ý 2) vì 64% bản ghi có hai cột khác nhau. **Đã giải bằng phép đo, không bằng suy đoán**: một *số đăng ký* chỉ ứng với **đúng một** loại tàu bay thật, nên cột nào nhất quán hơn theo số đăng ký thì cột đó là loại thật.

| Cột | Số đăng ký | Số đăng ký có >1 giá trị | Bản ghi lệch | **Nhất quán** |
|---|---:|---:|---:|---:|
| `CRAFT_T` | 2,679 | 330 (12.3%) | 6,343/45,009 | **85.9%** |
| `CRAFT_P` | 2,693 | 94 (3.5%) | 175/45,155 | **99.6%** |

**Bằng chứng cụ thể** — vài số đăng ký Vietnam Airlines:

| Số đăng ký | `CRAFT_T` ghi | `CRAFT_P` ghi |
|---|---|---|
| `VNA879` | `A350`×100 · `A321`×6 · `A320`×2 | `B78X`×108 |
| `VNA871` | `A350`×60 · `B787`×3 · `A321`×2 · `B789`×1 | `B789`×66 |
| `VNA331` | `A350`×95 · `A321`×73 · `A320`×1 · `B787`×1 | `A321`×170 |
| `VNA811` | `A321`×48 · `A320`×27 · `A330`×3 · `A333`×2 | `A333`×81 |

`VNA879` là Boeing 787-10 (`B78X`) — `CRAFT_P` ghi đúng 108/108 lần, `CRAFT_T` ghi `A350` 100 lần. Cột `CRAFT_T` đi kèm cột `PERM` (`LD 0039B/W/CHK/2026` — số giấy phép) và cột `VIA` (`A350/A330/A320/A321` — **danh sách** loại tàu bay) → `CRAFT_T` là **hạng tàu bay trên giấy phép**, không phải tàu bay thực hiện chuyến.

→ Trong bảng hợp nhất, `loai_tau_bay` = **`CRAFT_P`**; `CRAFT_T` giữ nguyên ở `loai_tau_bay_perm` để truy ngược. **Đây là kết luận có số đo, nhưng vẫn nên được anh xác nhận** vì nó quyết định hạng nhiễu động cho toàn bộ kịch bản về sau.


## 7. Phân bố loại tàu bay (đầu vào cho ánh xạ BADA)


### Nguồn cất/hạ — theo `CRAFT_P` (loại thật)

90 loại khác nhau trên 45,186 bản ghi có giá trị.

| # | Loại | Bản ghi | % | Luỹ kế % |
|---:|---|---:|---:|---:|
| 1 | `A321` | 12,612 | 27.9% | 27.9% |
| 2 | `A21N` | 10,254 | 22.7% | 50.6% |
| 3 | `A320` | 4,722 | 10.5% | 61.1% |
| 4 | `A20N` | 2,905 | 6.4% | 67.5% |
| 5 | `B38M` | 1,706 | 3.8% | 71.3% |
| 6 | `A359` | 1,681 | 3.7% | 75.0% |
| 7 | `B738` | 1,677 | 3.7% | 78.7% |
| 8 | `A333` | 1,528 | 3.4% | 82.1% |
| 9 | `B789` | 1,175 | 2.6% | 84.7% |
| 10 | `AT72` | 917 | 2.0% | 86.7% |
| 11 | `B78X` | 711 | 1.6% | 88.3% |
| 12 | `B77W` | 650 | 1.4% | 89.7% |
| 13 | `B77L` | 611 | 1.4% | 91.1% |
| 14 | `A332` | 512 | 1.1% | 92.2% |
| 15 | `B744` | 501 | 1.1% | 93.3% |
| 16 | `AT76` | 501 | 1.1% | 94.4% |
| 17 | `B763` | 423 | 0.9% | 95.4% |
| 18 | `B788` | 322 | 0.7% | 96.1% |
| 19 | `P208` | 280 | 0.6% | 96.7% |
| 20 | `B748` | 154 | 0.3% | 97.0% |

→ Top 20 phủ **97.0%** số bản ghi; còn **70 loại** ở đuôi dài chiếm 3.0%.

### Nhóm quá cảnh — cột `Loại tàu bay`

83 loại khác nhau trên 38,692 bản ghi có giá trị.

| # | Loại | Bản ghi | % | Luỹ kế % |
|---:|---|---:|---:|---:|
| 1 | `B738` | 4,822 | 12.5% | 12.5% |
| 2 | `A320` | 4,789 | 12.4% | 24.8% |
| 3 | `A333` | 4,221 | 10.9% | 35.7% |
| 4 | `B38M` | 3,922 | 10.1% | 45.9% |
| 5 | `A21N` | 3,028 | 7.8% | 53.7% |
| 6 | `A20N` | 3,002 | 7.8% | 61.5% |
| 7 | `A359` | 2,612 | 6.8% | 68.2% |
| 8 | `B77W` | 2,072 | 5.4% | 73.6% |
| 9 | `B789` | 1,363 | 3.5% | 77.1% |
| 10 | `A321` | 1,213 | 3.1% | 80.2% |
| 11 | `B788` | 1,012 | 2.6% | 82.8% |
| 12 | `B77L` | 923 | 2.4% | 85.2% |
| 13 | `B763` | 855 | 2.2% | 87.4% |
| 14 | `B78X` | 826 | 2.1% | 89.6% |
| 15 | `B744` | 807 | 2.1% | 91.7% |
| 16 | `A332` | 583 | 1.5% | 93.2% |
| 17 | `A319` | 321 | 0.8% | 94.0% |
| 18 | `B762` | 306 | 0.8% | 94.8% |
| 19 | `B739` | 244 | 0.6% | 95.4% |
| 20 | `A339` | 238 | 0.6% | 96.0% |

→ Top 20 phủ **96.0%** số bản ghi; còn **63 loại** ở đuôi dài chiếm 4.0%.

### Đối chiếu: cùng nguồn cất/hạ nhưng đọc cột `CRAFT_T`

| # | Loại | Bản ghi |
|---:|---|---:|
| 1 | `A321` | 19,830 |
| 2 | `A350` | 7,784 |
| 3 | `A320` | 7,715 |
| 4 | `B738` | 2,298 |
| 5 | `AT72` | 1,202 |
| 6 | `B788` | 1,039 |
| 7 | `B789` | 835 |
| 8 | `A332` | 760 |
| 9 | `A333` | 714 |
| 10 | `B777` | 688 |

Hai cột có số loại gần nhau (118 so với 90) nên **không** thể kết luận bằng cách đếm số loại. Dấu hiệu nằm ở chỗ khác: ba giá trị đầu của `CRAFT_T` nuốt **71%** số bản ghi (`A321` + `A350` + `A320`) trong khi ba giá trị đầu của `CRAFT_P` chỉ **61%** — và **các mã thế hệ mới** (`A21N`, `A20N`, `B38M`, `B78X`) chiếm **15,576 bản ghi (34.5%)** ở `CRAFT_P` nhưng chỉ **3 bản ghi (0.01%)** ở `CRAFT_T`. Tức `CRAFT_T` gán phần lớn A321neo thành `A321`, B737 MAX thành `B738`, B787-10 thành `A350` — đúng kiểu **hạng gộp trên giấy phép**, sai hạng nhiễu động và sai cả đường cong hiệu năng BADA.


## 8. Chất lượng dữ liệu đã đo

| Hiện tượng | Số lượng | Xử lý trong bảng hợp nhất |
|---|---:|---|
| Ô mốc thời gian ghi `------` thay vì để trống | 1,018 (`ATD`) + 16 (`ATA`) | coi như rỗng, rơi xuống `ETD`/`ETA` |
| Đầu mút cất ở VN nhưng **không có mốc nào đọc được** | 0 | `gio_cat_utc` = `null`, movement **vẫn đếm** |
| Đầu mút hạ ở VN nhưng **không có mốc nào đọc được** | 1 | `gio_ha_utc` = `null`, movement **vẫn đếm** |
| Bản ghi mang mã điện văn ATS (`CHG`/`FPL`/`DLA`/rỗng) | 9 | giữ lại, `can_xac_nhan: true` |
| `QC MB` — `Thời gian ra FIR` không phải datetime | 17 | `gio_ra_fir` = `null` |
| `QC MB` — `Thời gian vào FIR` không phải datetime | 1 | `gio_vao_fir` = `null` |
| `QC MB` — `Điểm vào` rỗng | 8 | `diem_vao` = `null` |
| `QC MB` — `Điểm ra` rỗng | 0 | `diem_ra` = `null` |
| `QC MB` — giờ vào FIR **không cùng ngày** với `Ngày bay` | 33 | giữ nguyên, `gio_vao_fir` nằm ngoài \[0; 86400) |
| `QC MN` — sân bay ghi `ZZZZ` (không xác định) | 4 | giữ nguyên chuỗi `ZZZZ` |
| `QC MN` — `Mực bay` không đọc được | 0 | `muc_bay` = `null` |

**Mốc thời gian vượt ngày** đã xử lý đúng: mốc `'DDHHMM` chỉ mang ngày-trong-tháng, nên bản ghi trong tệp `30112026` có `ATA` là `'01…` (mùng 1 **tháng sau**) và bản ghi trong tệp `01112026` có `ATD` là `'31…` (31 **tháng trước**). Trừ thẳng số ngày sẽ sai 29–30 ngày; script chọn tháng **gần nhất** trong {tháng trước, tháng này, tháng sau} rồi mới tính độ lệch.

9 bản ghi mã điện văn ATS đóng góp đúng **10/62,642 movement = 0.016%**. Đã chạy lại phép chọn ngày sau khi **bỏ hẳn** chúng: Peak Day = `2026-11-29` (2,253), Typical Day = `2026-11-19` (2,094) → **không đổi**, kết luận ở mục 1 không nhạy với câu hỏi còn treo này.

| Tệp | Mã | CallSign | FROM | TO |
|---|---|---|---|---|
| `03112026.xls` | `CHG` | HVN63 | VVNB | UUEE |
| `04112026.xls` | `FPL` | ABL776 | VVDN | RKPK |
| `04112026.xls` | `CHG` | ANA834 | VVTS | RJAA |
| `11112026.xls` | `FPL` | VJC5381 | UAAA | VVCR |
| `16112026.xls` | `(rỗng)` | CLX5781 | VVNB | PANC |
| `19112026.xls` | `FPL` | SJX714 | VVTS | RCTP |
| `20112026.xls` | `DLA` | LOT6567 | LROP | VVPQ |
| `20112026.xls` | `DLA` | AXM1491 | VVTS | WMKJ |
| `28112026.xlsx` | `CHG` | VJC122 | VVTS | VVNB |

## 9. Những gì KHÔNG làm được — và vì sao

Phần này là bắt buộc đọc trước khi dùng bảng hợp nhất cho bất kỳ phép tính nào.

### 9.1 Không có mực bay cho nguồn cất/hạ

Lược đồ 18 cột của 30 tệp cất/hạ **không có cột mực bay**. Đã quét cả `ROUTE`, `ROUTE_FPL`, `VIA`, `REMARK` tìm dạng `N0450F350` của Item 15 FPL — **không có bản ghi nào**. `ROUTE` chỉ chứa câu giấy phép (`ALL/ATS/ROUTE/IN/AIP`), `ROUTE_FPL`/`REMARK` chứa danh sách đường bay (`N891/R334`), `VIA` chứa danh sách loại tàu bay.

→ `muc_bay` = `null` cho toàn bộ **49,790 bản ghi cất/hạ**; chỉ 38,692 bản ghi quá cảnh có mực bay. Muốn mô phỏng profile độ cao của chuyến cất/hạ thì phải lấy từ nguồn khác (ADS-B, CAT062) hoặc suy từ BADA theo chặng — **không có trong bộ FPL này**.

### 9.2 Không xác định được múi giờ của hai tệp quá cảnh

Nguồn cất/hạ đã chốt là UTC (người dùng xác nhận 25/12/2026). Hai tệp quá cảnh **không có tài liệu kèm theo** và dữ liệu **không tự lộ** múi giờ:

- `Ngày bay` và `Thời gian vào FIR` của `QC MB` **cùng một gốc thời gian** (20,970/21,004 bản ghi trùng ngày; nếu lệch 7 giờ thì ~29% phải lệch ngày) — nhưng điều đó chỉ chứng minh hai cột **nhất quán với nhau**, không nói gốc là UTC hay giờ VN.

- Phân bố giờ của lưu lượng quá cảnh **quá phẳng** (đỉnh/đáy chỉ ~4 lần, so với 8.1 lần của nhóm cất/hạ) nên không dùng được nhịp ngày-đêm để suy ngược múi giờ.

→ **Không trộn giờ quá cảnh vào biểu đồ giờ cao điểm** ở mục 5 cho tới khi có xác nhận. Mục 5 chỉ đếm movement của nguồn cất/hạ.

### 9.3 `QC MN` thiếu điểm vào/ra FIR, và hai cột giờ bị dán nhãn sai

`QC MN` **không có** `Điểm vào`/`Điểm ra` → `diem_vao`/`diem_ra` = `null` cho toàn bộ 17,688 bản ghi. Không thể dựng luồng vào/ra FIR Hồ Chí Minh ở mức chi tiết như FIR Hà Nội.

Nặng hơn: hai cột `Thời gian cất`/`Thời gian hạ` mang nhãn **sân bay** nhưng **không thể là giờ sân bay**:

| | `QC MB` (nhãn rõ: vào/ra FIR) | `QC MN` (nhãn: cất/hạ sân bay) |
|---|---:|---:|
| Trung vị thời lượng | 18.4 phút | **71.0 phút** |
| Đỉnh phân bố | 10–19 phút (13,359 = 64%) | 70–79 phút (7,471 = 42%) |
| Tối đa | 110 phút | 1,324 phút |

Ví dụ `ZUTF→RPLL` (Thành Đô → Manila, ~2.800 km) ghi `15:55 → 16:47` = **52 phút** — bất khả thi với chuyến bay thật, nhưng hợp lý cho một lần **xuyên FIR Hồ Chí Minh**. Đỉnh nhọn 70–79 phút chính là chữ ký của một hình học cố định (chiều ngang FIR), không phải của hàng nghìn cặp sân bay khác nhau.

→ Theo đúng quy tắc đã chốt, `gio_vao_fir`/`gio_ra_fir` của `QC MN` để `null`; giá trị thô nằm ở `gio_cat_nguon`/`gio_ha_nguon` kèm ghi chú trong từng bản ghi. **Cần anh xác nhận** hai cột này thực sự là giờ vào/ra FIR trước khi dùng chúng như vậy.

### 9.4 Lệch năm của nhóm quá cảnh là giả định khai thác

Tên tệp ghi `11.2025`, kho gốc **không hề có** `QC 11.2026` (kiểm kê mục 5). Người dùng chỉ định coi như 11/2026. Vì vậy:

- Mọi bản ghi quá cảnh (38,692) mang `can_xac_nhan: true`.
- Trường `ngay` là ngày **đã ánh xạ** (2026-11-DD), `ngay_nguon` giữ ngày gốc (2025-11-DD).
- **Không được** ghép chuyến quá cảnh với chuyến cất/hạ theo `callsign` + ngày để dựng hành trình liên FIR: hai nguồn cách nhau tròn một năm, trùng callsign chỉ là trùng lịch bay mùa, không phải cùng một chuyến.
- Thứ trong tuần **không khớp**: 2025-11-01 là Thứ Bảy, 2026-11-01 là Chủ Nhật. Mọi phân tích theo thứ trong tuần mà trộn hai nhóm đều sai.

### 9.5 Những thứ bộ dữ liệu này không chứa

| Thiếu | Hệ quả |
|---|---|
| Đường cất hạ cánh (RWY) sử dụng | không suy được cấu hình đường CHC của Peak Day; phải lấy từ ADS-B/CAT062 hoặc giả định theo gió |
| Vệt bay / toạ độ | không dựng được quỹ đạo; `duong_bay` chỉ là chuỗi tên đường bay ATS |
| Giờ bánh lăn (off-block/on-block) | `EOBT` có nhưng là **dự kiến**; không có thời gian lăn thật |
| Hạng nhiễu động (WTC) | phải ánh xạ từ `loai_tau_bay` sang `FTS Server/data/aircraft_wake_categories.json` ở bước sau |
| Sân bay `VVVT`, `VVGL` | **đã loại theo yêu cầu** — mọi con số trong tài liệu này không bao gồm hai sân đó |
| Dữ liệu quá cảnh miền **Trung** | chỉ có MB (FIR Hà Nội) và MN (FIR Hồ Chí Minh); `QC MB` có sẵn cột `Miền Trung` nhưng là cột phân bổ nội bộ, không phải nguồn riêng |

### 9.6 Câu hỏi còn treo từ bản kiểm kê

1. **9 bản ghi mã `CHG`/`FPL`/`DLA`** — bỏ hay gộp? Hiện **giữ lại** và tính movement theo địa lý như mọi bản ghi khác. Mục 8 đã chạy phép thử độ nhạy: bỏ hẳn chúng **không đổi** Peak/Typical Day.
2. **`CRAFT_T` vs `CRAFT_P`** — mục 6 đã giải bằng số đo (chọn `CRAFT_P`), nhưng vì nó quyết định hạng nhiễu động nên vẫn chờ anh gật đầu.
3. **`PERM`, `PUPOSE`, `VIA`, `REMARK`** — viết tắt nội bộ, chưa có từ điển. `PUPOSE` đã quan sát được: `PAX` 45,728 · `CAR` 2,897 · `FER` 370 · `TRN` 338 · `CHT` 104 · `OTH` 100 · `BUS` 74 · `VIP` 47 · `TECH` 45 · `AMB` 23. Chưa dùng cột nào trong số này để lọc.


## 10. Lược đồ `fpl_thang11_hop_nhat.json`

Kích thước **44 MB** — 88,482 bản ghi, ghi gọn (không thụt lề). `ghi_chu` của từng bản ghi chỉ chứa **mã**; nội dung đầy đủ nằm một lần ở `ma_ghi_chu`.

```
{ sinh_boi, sinh_luc, nguon{}, quy_uoc{}, ma_ghi_chu{},
  canh_bao[], thong_ke{}, chuyen_bay: [ … ] }
```

| Trường | Kiểu | Ý nghĩa |
|---|---|---|
| `ngay` | str | `YYYY-MM-DD`; quá cảnh đã ánh xạ sang 2026 |
| `ngay_nguon` | str | ngày đọc được từ nguồn, chưa ánh xạ |
| `callsign` | str | cột `CallSign` / `Số hiệu chuyến bay` / `Chuyến bay` |
| `loai_tau_bay` | str \| null | cất/hạ: `CRAFT_P`; quá cảnh: `Loại tàu bay` |
| `loai_tau_bay_perm` | str \| null | cất/hạ: `CRAFT_T` (hạng trên giấy phép) |
| `dang_ky` | str \| null | số đăng ký tàu bay |
| `adep` | str \| null | sân bay cất cánh (ICAO) |
| `ades` | str \| null | sân bay hạ cánh (ICAO) |
| `muc_bay` | int \| null | BỘ (ft); `null` cho toàn bộ nguồn cất/hạ |
| `gio_cat_utc` | int \| null | giây từ 00:00 UTC của `ngay`; CHỈ khi cất cánh tại VN |
| `gio_ha_utc` | int \| null | giây từ 00:00 UTC của `ngay`; CHỈ khi hạ cánh tại VN |
| `gio_cat_nguon` | int \| null | mốc thô của nguồn, không lọc địa lý |
| `gio_ha_nguon` | int \| null | mốc thô của nguồn, không lọc địa lý |
| `movement_tai_vn` | int | 0 / 1 / 2 |
| `nguon` | str | `cat_ha` / `qc_mb` / `qc_mn` |
| `trang_thai` | str \| null | `ARR`/`DEP`/`CNL` — **trạng thái bản ghi**, không phải chiều bay |
| `duong_bay` | str \| null | chuỗi tên đường bay ATS |
| `diem_vao` | str \| null | điểm vào FIR — chỉ `qc_mb` |
| `diem_ra` | str \| null | điểm ra FIR — chỉ `qc_mb` |
| `gio_vao_fir` | int \| null | giây từ 00:00 của `ngay_nguon` — chỉ `qc_mb` |
| `gio_ra_fir` | int \| null | giây từ 00:00 của `ngay_nguon` — chỉ `qc_mb` |
| `muc_dich` | str \| null | `PUPOSE` / `Mục đích` |
| `tep_nguon` | str | tên tệp gốc — để truy ngược |
| `can_xac_nhan` | bool | `true` = số liệu dựa trên giả định chưa kiểm chứng được |
| `ghi_chu` | list[str] | **mã** ghi chú; nội dung đầy đủ ở `ma_ghi_chu` đầu tệp |

---

**Dừng tại đây.** Chưa ánh xạ BADA, chưa sinh kịch bản `.scn`, chưa tính ATWI — bảng hợp nhất và hai ngày đã chọn là đầu vào cho các bước đó.
