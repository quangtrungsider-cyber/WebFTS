# Kiểm kê & chuẩn hoá cấu trúc dữ liệu bay tháng 11

> Sinh tự động bởi `FTS Server/tools/bao_cao_fpl_thang11.py`. **Chỉ đọc nguồn — không sửa, không di chuyển tệp gốc.**

> Mọi con số dưới đây là **đếm trực tiếp từ tệp nguồn**. Chỗ nào phải suy diễn đều ghi rõ `CẦN XÁC NHẬN` kèm bằng chứng đã đo.


## 1. Nguồn và định dạng thật

- Thư mục `Cat ha THANG 11`: **30 tệp**, mỗi tệp một ngày (01–30/11).
- Hai tệp quá cảnh: `QC MB.xls`, `QC MN.xls`.

**Đuôi tệp KHÔNG phản ánh định dạng thật.** Phải nhận dạng bằng *magic bytes* / nội dung, nếu không thì 14/30 tệp không mở được:

| Magic bytes | Định dạng thật | Đuôi ghi trên tệp | Thư viện đọc | Số tệp |
|---|---|---|---|---|
| `d0cf11e0` | OLE2 / BIFF (Excel 97) | `.xls` | `xlrd` | 16 |
| `504b…` | ZIP / OOXML | `.xlsx` | `openpyxl` | 2 |
| `3c7461626c65` (`<table `) | **HTML giả danh** | `.xls` | regex | 12 |

Trong nhóm HTML có hai biến thể, phải kiểm **sau khi bỏ BOM** mới nhận ra: tệp mở bằng `<table` (ví dụ `03112026.xls`) và tệp mở bằng `efbbbf` + `<html` (ví dụ `21112026.xls`). Kiểm mỗi byte đầu thì sót biến thể BOM.

Với nhóm HTML **không dùng được `html.parser`**: đã thử và nó dừng ngay sau hàng tiêu đề — trả về 1 hàng trong khi tệp có 1.606 thẻ `</tr>` và 28.890 thẻ `</td>`. Markup do máy sinh nên trích bằng biểu thức chính quy là đủ và không nghẹn.


## 2. Bẫy đếm: hàng rỗng và hàng tràn cột `ROUTE`

Đếm thô số hàng cho kết quả **sai lệch tới 3 lần** giữa các ngày. Nguyên nhân: 8/30 tệp chèn thêm hai loại hàng không phải chuyến bay.

| Loại hàng | Dấu hiệu | Bản chất |
|---|---|---|
| Rỗng | mọi ô rỗng | hàng đệm của trình xuất |
| Tràn | `CallSign` rỗng nhưng `ROUTE`/`ROUTE_FPL`/`VIA` có nội dung | phần xuống dòng của chuỗi đường bay ở hàng trên |
| **Chuyến bay** | `CallSign` **có giá trị** | bản ghi thật |

**Quy tắc chuẩn hoá đã chốt:** bản ghi chuyến bay = hàng có cột `CallSign` khác rỗng. Sau khi áp quy tắc này, cả 30 ngày về cùng một dải **1,536–1,740 bản ghi/ngày**, bất kể định dạng.

**KHÔNG khử trùng lặp.** Đã kiểm: `VNC919 VVRG→VVRG ETD '010001` xuất hiện 5 lần trong `01112026.xls` với `ATD`/`ATA` **khác nhau** — đó là 5 vòng lượn thật của một P208 tại Rạch Giá. Khử trùng lặp theo (CallSign, FROM, TO, ETD) sẽ xoá mất hoạt động bay có thật.


## 3. Thống kê từng ngày

Tổng **49,790 bản ghi** trong tháng.

| Tệp | Định dạng | Hàng thô | Rỗng | Tràn | **Chuyến** | ARR | DEP | CNL |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `01112026.xls` | xlrd | 4,955 | 1,643 | 1,643 | **1,668** | 1,153 | 389 | 126 |
| `02112026.xls` | xlrd | 4,629 | 1,535 | 1,535 | **1,558** | 1,064 | 357 | 137 |
| `03112026.xls` | regex-html | 1,606 | 0 | 0 | **1,605** | 1,054 | 361 | 189 |
| `04112026.xls` | xlrd | 3,460 | 774 | 1,149 | **1,536** | 989 | 384 | 161 |
| `05112026.xls` | regex-html | 1,585 | 0 | 0 | **1,584** | 1,044 | 373 | 167 |
| `06112026.xlsx` | openpyxl | 4,766 | 1,584 | 1,584 | **1,597** | 1,112 | 364 | 121 |
| `07112026.xls` | xlrd | 5,003 | 1,660 | 1,660 | **1,682** | 1,087 | 390 | 205 |
| `08112026.xls` | xlrd | 4,932 | 1,639 | 1,639 | **1,653** | 1,140 | 381 | 132 |
| `09112026.xls` | regex-html | 1,594 | 0 | 0 | **1,593** | 1,064 | 370 | 159 |
| `10112026.xls` | regex-html | 1,612 | 0 | 0 | **1,611** | 1,062 | 359 | 190 |
| `11112026.xls` | xlrd | 4,871 | 1,614 | 1,614 | **1,642** | 1,096 | 382 | 163 |
| `12112026.xls` | regex-html | 1,656 | 0 | 0 | **1,655** | 1,112 | 380 | 163 |
| `13112026.xls` | regex-html | 1,711 | 0 | 0 | **1,710** | 1,120 | 398 | 192 |
| `14112026.xls` | regex-html | 1,709 | 0 | 0 | **1,708** | 1,113 | 407 | 188 |
| `15112026.xls` | xlrd | 5,160 | 1,711 | 1,711 | **1,737** | 1,163 | 401 | 173 |
| `16112026.xls` | regex-html | 1,632 | 0 | 0 | **1,631** | 1,070 | 398 | 162 |
| `17112026.xls` | regex-html | 1,631 | 0 | 0 | **1,630** | 1,062 | 388 | 180 |
| `18112026.xls` | xlrd | 1,674 | 0 | 0 | **1,673** | 1,096 | 404 | 173 |
| `19112026.xls` | xlrd | 1,689 | 0 | 0 | **1,688** | 1,118 | 394 | 175 |
| `20112026.xls` | xlrd | 1,668 | 0 | 0 | **1,667** | 1,143 | 400 | 122 |
| `21112026.xls` | regex-html | 1,725 | 0 | 0 | **1,724** | 1,089 | 488 | 147 |
| `22112026.xls` | xlrd | 1,708 | 0 | 0 | **1,707** | 1,169 | 408 | 130 |
| `23112026.xls` | xlrd | 1,637 | 0 | 0 | **1,636** | 1,113 | 374 | 149 |
| `24112026.xls` | xlrd | 1,714 | 0 | 0 | **1,713** | 1,175 | 391 | 147 |
| `25112026.xls` | regex-html | 1,702 | 0 | 0 | **1,701** | 1,134 | 398 | 169 |
| `26112026.xls` | xlrd | 1,694 | 0 | 0 | **1,693** | 1,130 | 399 | 164 |
| `27112026.xls` | xlrd | 1,721 | 0 | 0 | **1,720** | 1,158 | 398 | 164 |
| `28112026.xlsx` | openpyxl | 1,692 | 0 | 0 | **1,691** | 1,132 | 413 | 145 |
| `29112026.xls` | regex-html | 1,741 | 0 | 0 | **1,740** | 1,196 | 409 | 135 |
| `30112026.xls` | xlrd | 1,638 | 0 | 0 | **1,637** | 1,104 | 377 | 156 |
| **Tổng** | | | | | **49,790** | 33,262 | 11,735 | 4,784 |

## 4. Lược đồ cột và ngữ nghĩa đo được

Cả 30 tệp cất/hạ dùng **cùng 18 cột**, cùng thứ tự:

```
c0 | PERM | REGIS | CallSign | FROM | TO | ETD | EOBT | ETA | ATD | ATA | ROUTE | ROUTE_FPL | CRAFT_T | CRAFT_P | PUPOSE | VIA | REMARK
```

Cột đầu (không có tiêu đề) là **loại bản ghi**. Ngữ nghĩa dưới đây **suy ra từ tỷ lệ ô có dữ liệu**, không phải từ tài liệu:

| Loại | Số bản ghi | `FROM` là `VV*` | `TO` là `VV*` | `ATD` | `ATA` |
|---|---:|---:|---:|---:|---:|
| `ARR` | 33,262 | 59% | 93% | 99% | 99% |
| `DEP` | 11,735 | 99% | 1% | 100% | 2% |
| `CNL` | 4,784 | 65% | 75% | 0% | 0% |

`ARR` nhiều gấp **2.8 lần** `DEP`. Con số này thoạt nhìn vô lý (chuyến đến phải xấp xỉ chuyến đi) nhưng bằng chứng cho thấy **không phải lỗi dữ liệu**:

- `DEP` có `FROM` là `VV*` tới 99% nhưng `TO` là `VV*` chỉ 1%, và `ATA` chỉ điền 2% → là chuyến **rời Việt Nam**, hệ thống không đóng được bản ghi vì sân đến nằm ngoài vùng quản lý.
- `ARR` có `TO` là `VV*` 93%, điền đủ cả `ATD` lẫn `ATA` (99%) → bản ghi **đã hoàn tất**; trong đó `FROM` là `VV*` 59% là chuyến nội địa.
- `CNL` có `ATD` = 0% và `ATA` = 0% → **huỷ**, chưa từng cất cánh.

> **CẦN XÁC NHẬN (1):** suy diễn trên hàm ý *một lần chuyến nội địa VN→VN chỉ sinh MỘT bản ghi `ARR`*, nên **`ARR` + `DEP` + `CNL` KHÔNG bằng số lần cất/hạ cánh**. Muốn quy ra movement phải nhân đôi phần nội địa — em chưa áp công thức nào cho tới khi anh xác nhận quy ước ghi.


Ngoài ba loại trên còn **9 bản ghi** mang mã khác, trông như điện văn ATS lọt vào bảng:

| Tệp | Mã | REGIS | CallSign | FROM | TO | ETD |
|---|---|---|---|---|---|---|
| `03112026.xls` | `CHG` | VNA870 | HVN63 | VVNB | UUEE | `'030105` |
| `04112026.xls` | `FPL` | HL8366 | ABL776 | VVDN | RKPK | `'041745` |
| `04112026.xls` | `CHG` | JA838A | ANA834 | VVTS | RJAA | `'040030` |
| `11112026.xls` | `FPL` | VNA810 | VJC5381 | UAAA | VVCR | `'112200` |
| `16112026.xls` | `(rỗng)` | LXKCL | CLX5781 | VVNB | PANC | `'160950` |
| `19112026.xls` | `FPL` | B58308 | SJX714 | VVTS | RCTP | `'191100` |
| `20112026.xls` | `DLA` | SPLRB | LOT6567 | LROP | VVPQ | `'201405` |
| `20112026.xls` | `DLA` | 9MAGR | AXM1491 | VVTS | WMKJ | `'200130` |
| `28112026.xlsx` | `CHG` | VNA528 | VJC122 | VVTS | VVNB | `'282300` |

`CHG` = thay đổi, `FPL` = kế hoạch bay, `DLA` = hoãn — là **mã loại điện văn ATS**, không cùng hệ với `ARR`/`DEP`/`CNL`.

> **CẦN XÁC NHẬN (2):** xử lý 9 bản ghi này thế nào — bỏ qua, hay gộp vào chuyến tương ứng?


## 5. Hai tệp quá cảnh

| Tệp | Sheet | Định dạng | Hàng thô | Cột | Tiêu đề ở hàng | **Bản ghi đếm được** | Tệp tự khai | Khớp |
|---|---|---|---:|---:|---:|---:|---:|:---:|
| `QC MB thang 11.2025.xlsx` | SỐ LIỆU ĐHB QUÁ CẢNH | openpyxl | 21,039 | 27 | 3 | **21,034** | — | — |
| `QC MN Thang 11.2025.xls` | ĐỐI CHIẾU KIỂM TRA | xlrd | 17,699 | 16 | 8 | **17,688** | 17,688 | ✅ |

`QC MN` **không để tiêu đề ở hàng 0** — có 8 hàng trống dẫn đầu, tiêu đề ở hàng 8, rồi một hàng `Tổng cộng`. Bộ đọc nào mặc định lấy hàng 0 làm tiêu đề sẽ ra bảng rỗng.

Hàng `Tổng cộng` trong tệp là **phép kiểm chéo độc lập**: con số tệp tự khai trùng khít với số bản ghi đếm được sau khi bỏ hàng trống, hàng tiêu đề và chính hàng tổng — tức quy tắc chuẩn hoá ở mục 2 áp đúng cho cả nhóm quá cảnh.


`QC MB thang 11.2025.xlsx` — tiêu đề cột đọc được:

```
Kiểm tra | Ngày bay | Loại tàu bay | Số hiệu chuyến bay | Đăng ký tàu bay | Đường bay | Sân bay cất cánh | Sân bay hạ cánh | Điểm vào | Điểm ra | Thời gian vào FIR | Thời gian ra FIR | Mực bay | Không thường lệ | Quay lại SB khởi hành | Ghi chú | Kiểu bay | Hãng hàng không | Km điều hành | Mục đích | Lý do trả lại | FIR | Trạng thái | Id chuyến bay | Miền Bắc | Miền Trung | Miền Nam
```

`QC MN Thang 11.2025.xls` — tiêu đề cột đọc được:

```
Stt | Máy bay | Chuyến bay | Đăng ký | Đường bay ATM | Đường bay | Kiểu bay | Mục đích bay | Sân bay cất | Sân bay hạ | Mực bay | Thời gian cất | Thời gian hạ | Ngày bay | Ghi chú | Id chuyến bay
```

Hai tệp này **không cùng lược đồ** với nhóm cất/hạ (18 cột) — số cột đo được: [16, 27]. Không ghép trực tiếp được.


### Lệch năm: đã truy ra nguyên nhân, KHÔNG còn là nghi vấn

Hai tệp quá cảnh trong thư mục `THANG 11` tên là **`QC MB thang 11.2025.xlsx`** và **`QC MN Thang 11.2025.xls`** — tức **tháng 11/2025**, trong khi 30 tệp cất/hạ là **tháng 11/2026**. Lệch đúng một năm.

Nguyên nhân nằm ở kho gốc. Mỗi kho `QC MB/QC/` và `QC MN/QC/` chứa đúng **12 tệp tháng cuốn chiếu**:

```
QC MB:  11.2025  12.2025  01.2026 … 10.2026        (12 tệp)
QC MN:  THG 11.2025  THG12.2025  THG 1.2026 … THG10.2026   (12 tệp)
```

**Không có `QC 11.2026`.** Kho dừng ở tháng 10/2026, nên người gom thư mục `THANG 11` đã lấy tháng 11 *duy nhất có sẵn* — tháng 11/2025.

> **Hệ quả:** không thể đối chiếu quá cảnh với cất/hạ trong cùng tháng bằng bộ dữ liệu hiện có. Muốn ghép phải xin bổ sung tệp quá cảnh tháng 11/2026, hoặc đổi sang dùng một tháng mà cả hai nguồn đều có (01–10/2026).


## 6. Quyết định đã chốt và bằng chứng kèm theo

### 6.1 Múi giờ = **UTC** (người dùng chốt 25/12/2026)

Các cột `ETD`/`EOBT`/`ETA`/`ATD`/`ATA` dạng `'DDHHMM` là **UTC**. Giờ địa phương = UTC + 7.

Biểu đồ dưới đây đếm **mỗi lần cất/hạ cánh xảy ra trên đất Việt Nam một vạch**, không phải mỗi bản ghi một vạch. Lần cất cánh lấy `ATD` (thiếu thì `ETD`), lần hạ cánh lấy `ATA` (thiếu thì `ETA`), và **chỉ tính khi đầu mút đó nằm ở Việt Nam**.

> Đếm `ATD` của mọi bản ghi là **sai**: `ATD` của một chuyến quốc tế bay vào là giờ cất cánh *ở sân nước ngoài*, lần cất cánh đó không diễn ra trong vùng trách nhiệm.

Tổng **62,686 lần cất/hạ cánh** theo giờ UTC:

| Giờ UTC | Giờ VN | Lần cất/hạ | |
|---:|---:|---:|---|
| 00 | 07 | 2,510 | `████████████████████████████` |
| 01 | 08 | 3,172 | `███████████████████████████████████` |
| 02 | 09 | 3,645 | `████████████████████████████████████████` |
| 03 | 10 | 3,379 | `█████████████████████████████████████` |
| 04 | 11 | 3,409 | `█████████████████████████████████████` |
| 05 | 12 | 3,555 | `███████████████████████████████████████` |
| 06 | 13 | 3,532 | `███████████████████████████████████████` |
| 07 | 14 | 3,355 | `█████████████████████████████████████` |
| 08 | 15 | 3,403 | `█████████████████████████████████████` |
| 09 | 16 | 3,520 | `███████████████████████████████████████` |
| 10 | 17 | 3,417 | `█████████████████████████████████████` |
| 11 | 18 | 3,437 | `██████████████████████████████████████` |
| 12 | 19 | 3,220 | `███████████████████████████████████` |
| 13 | 20 | 3,206 | `███████████████████████████████████` |
| 14 | 21 | 2,942 | `████████████████████████████████` |
| 15 | 22 | 2,519 | `████████████████████████████` |
| 16 | 23 | 2,298 | `█████████████████████████` |
| 17 | 00 | 2,035 | `██████████████████████` |
| 18 | 01 | 1,374 | `███████████████` |
| 19 | 02 | 1,017 | `███████████` |
| 20 | 03 | 466 | `█████` |
| 21 | 04 | 451 | `█████` |
| 22 | 05 | 908 | `██████████` |
| 23 | 06 | 1,916 | `█████████████████████` |

Cao điểm **02:00 UTC = 09:00 giờ VN** (3,645 bản ghi); thấp nhất **21:00 UTC = 04:00 giờ VN** (451). Tỷ lệ đỉnh/đáy **8.1 lần** — đây là đầu vào cho ATWI theo giờ.


### 6.2 Phạm vi dữ liệu và cách xử lý lệch năm

Người dùng chốt 25/12/2026: lấy **30 tệp cất/hạ tháng 11/2026 làm nguồn chính**, không chờ bổ sung tệp quá cảnh 11/2026; đồng thời **coi dữ liệu quá cảnh là của tháng 11/2026** và vận dụng bình thường.

> ⚠️ **GIẢ ĐỊNH DO NGƯỜI DÙNG CHỈ ĐỊNH — `can_xac_nhan: true`.** Bằng chứng trong tệp nói ngược lại: tên tệp ghi `11.2025`, và kho gốc **không hề có** `QC 11.2026` (mục 5). Giả định này là **quyết định khai thác**, không phải sự thật đo được. Mọi con số rút ra từ nhóm quá cảnh phải mang theo cảnh báo này; nếu sau đó tệp quá cảnh 11/2026 thật được bổ sung thì phải chạy lại toàn bộ phần liên quan.


### 6.3 Quy ước `ARR`/`DEP` — **đã kiểm chứng bằng số đo**, không còn là suy diễn

Phép kiểm: lấy khoá `(tệp, CallSign, ETD)` của mọi bản ghi `ARR` nội địa (`FROM` và `TO` đều `VV*`) rồi giao với khoá của mọi bản ghi `DEP`.

| Tập hợp | Số khoá duy nhất |
|---|---:|
| `ARR` nội địa | 17,462 |
| `DEP` | 11,728 |
| **Giao nhau** | **1** |

Giao nhau gần như bằng không → **chuyến nội địa VN→VN sinh duy nhất một bản ghi `ARR`, không có `DEP` đi kèm.** Suy diễn ở mục 4 được xác nhận.


#### Cột loại là *trạng thái bản ghi*, không phải *chiều bay*

Có **2.067 bản ghi mang mã `ARR` nhưng đường bay là `VVNB→WMKK`, `VVTS→WMKK`…** — tức **rời** Việt Nam — và chúng điền **đủ cả `ATD` lẫn `ATA`**. Ghép với tỷ lệ ô có dữ liệu ở mục 4 thì nghĩa đúng là:

| Mã | Nghĩa thật (đo được) |
|---|---|
| `ARR` | **đã có `ATA`** — bản ghi hoàn tất (đã hạ cánh ở *đâu đó*) |
| `DEP` | **đã cất cánh, chưa có `ATA`** — bản ghi còn mở |
| `CNL` | huỷ — chưa từng cất cánh |

> Vì vậy **quy đổi movement phải căn theo địa lý đường bay, không được căn theo mã loại.** Căn theo mã loại thì 2.067 bản ghi trên bị bỏ sót, và các bản ghi nội địa mang mã `DEP` bị đếm thiếu một nửa.

**Công thức quy đổi ra lần cất/hạ cánh (movement):**

| Đường bay | Số bản ghi | × movement | Thành |
|---|---:|:---:|---:|
| Nội địa — `FROM` và `TO` đều `VV*` | 17,681 | **× 2** (cất + hạ) | 35,362 |
| Vào Việt Nam — chỉ `TO` là `VV*` | 13,655 | × 1 (hạ) | 13,655 |
| Rời Việt Nam — chỉ `FROM` là `VV*` | 13,670 | × 1 (cất) | 13,670 |
| Huỷ (`CNL`) | 4,784 | × 0 | 0 |
| **Tổng** | | | **62,687** |

→ **62,687 lần cất/hạ cánh trong tháng**, trung bình **2,090 lần/ngày**.


**Hai phép kiểm chéo cho mô hình này:**

1. *Cân bằng quốc tế.* Chuyến vào Việt Nam **13,655** so với chuyến rời Việt Nam **13,670** — lệch **0.1%**. Tàu bay vào phải xấp xỉ tàu bay ra, và đúng là như vậy. Căn theo mã loại thì tỷ lệ này ra 3:1 — chính chỗ đó lộ ra rằng mã loại không phải chiều bay.
2. *Khớp với biểu đồ giờ.* Công thức cho **62,687**, biểu đồ giờ ở mục 6.1 đếm độc lập được **62,686** — lệch **1** lần, do bấy nhiêu đầu mút có mốc thời gian không đọc được (không đủ 6 chữ số `DDHHMM`).


### 6.4 Phạm vi địa lý: **toàn quốc** — đã kiểm chứng

Có **23 sân bay `VV*`** xuất hiện trong bộ dữ liệu, trải đủ ba miền:

| Sân bay | Lượt | | Sân bay | Lượt |
|---|---:|---|---|---:|
| `VVTS` | 22,719 | | `VVBM` | 549 |
| `VVNB` | 20,955 | | `VVTX` | 466 |
| `VVDN` | 7,940 | | `VVPC` | 444 |
| `VVPQ` | 5,618 | | `VVPK` | 350 |
| `VVCR` | 3,185 | | `VVCA` | 315 |
| `VVCI` | 1,263 | | `VVDH` | 298 |
| `VVDL` | 1,133 | | `VVTH` | 142 |
| `VVCS` | 941 | | `VVDB` | 84 |
| `VVVH` | 828 | | `VVVD` | 68 |
| `VVPB` | 750 | | `VVVT` | 33 |
| `VVCT` | 743 | | `VVGL` | 16 |
| `VVRG` | 592 | | | |

Từ `VVNB` (miền Bắc) qua `VVDN` (miền Trung) tới `VVTS` (miền Nam), có cả các sân lẻ `VVDB`, `VVVD`, `VVGL` → **không phải một FIR đơn lẻ mà là toàn mạng cảng hàng không Việt Nam.**


## 7. Còn lại chờ xác nhận

1. **9 bản ghi `CHG`/`FPL`/`DLA`** (mục 4) — bỏ qua hay gộp vào chuyến tương ứng?
2. **Các cột viết tắt nội bộ**: `PERM` (dạng `LD 0039B/W/CHK/2026`), `PUPOSE`, `VIA`, `REMARK`. Quan trọng nhất là **`CRAFT_T` so với `CRAFT_P`** — có hàng ghi `CRAFT_T=B777` nhưng `CRAFT_P=A333`; loại tàu bay thật là cái nào? Việc này quyết định hạng nhiễu động và tốc độ khi sinh kịch bản, nên không suy đoán.

---

**Đã dừng tại đây** — chưa viết mã tích hợp vào WebFTS / `webfts_atc`, chưa sinh kịch bản, chưa tính ATWI từ bộ dữ liệu này.
