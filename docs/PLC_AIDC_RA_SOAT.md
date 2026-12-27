# Rà soát tác vụ PLC theo MANOP — đối chiếu với AIDC

Ngày rà: 27/12/2026. Nguyên tắc **Zero-Assumption**: chỉ ghi những gì MANOP
nêu rõ, kèm số mục + số trang. Chỗ tài liệu không nói thì ghi thẳng
**MANOP KHÔNG NÊU**.

Tài liệu này **chỉ trích dẫn và đề xuất**. Không sửa `atwi_task_index.json`,
không sửa `atwi_positions.json`, không chạy lại mô phỏng.

Bổ trợ cho `docs/MANOP_VI_TRI_TRUC_TSN_NB.md` (cơ cấu vị trí trực) — tài liệu
này đi vào **nội dung công việc** của vị trí hiệp đồng.

---

## 0. Kết luận trong năm dòng

1. **AIDC có thật và đúng như người dùng nói** — nhưng chỉ **giữa ACC với
   ACC**. ACC Hà Nội ↔ ACC Hồ Chí Minh có AIDC từ **12/7/2022**
   (QĐ 1516/QĐ-CHK). AIDC **KHÔNG** áp dụng cho ACC↔APP, APP↔TWR, TWR↔GCU.
2. MANOP của **APP/TWR Tân Sơn Nhất** và **APP/TWR Nội Bài** — hai cơ sở
   chiếm phần lớn vị trí PLC trong cấu hình — **không nhắc tới AIDC một lần
   nào** (0/318 khối đoạn và 0/276 trang).
3. Cái thực sự thay cuộc gọi thoại trong nước **không phải AIDC** mà là
   **hiệp đồng chuyển giao bằng băng phi diễn (BPD) điện tử** — một cơ chế
   khác, nội bộ hệ thống ATM, **đã có hiệu lực từ 05/05/2024** ở Nội Bài và
   từ trước đó ở Tân Sơn Nhất. Đây không phải thay đổi mới.
4. **MANOP giao đích danh việc hiệp đồng chuyển giao cho KSVKL hiệp đồng
   (PLC)**, kể cả khi làm bằng BPD điện tử: *"KSVKL hiệp đồng thực hiện việc
   hiệp đồng chuyển giao kiểm soát"* (ACC Hà Nội PB07 Phụ lục 13, tr.206 —
   bản **đang hiệu lực**; lặp nguyên văn ở PB09 dự thảo).
   → **Không có căn cứ MANOP nào để bỏ `HANDOFF_COORD` khỏi PLC.**
5. Chỗ sai thật sự của mô hình **không phải "có hay không"** mà là **"một
   đơn giá cho ba cơ chế khác nhau"**: chuyển giao bằng thoại VCCS, bằng BPD
   điện tử, và bằng điện văn AIDC có chi phí thao tác rất khác nhau, nhưng
   `HANDOFF_COORD` đang tính tất cả bằng **15,0 giây/lần**.

---

## 1. Nguồn đã rà

| Mã | Tệp | Hiệu lực | Dùng cho |
|---|---|---|---|
| `TSN_PB05_2026` | `Miền Nam\MANOP TSN PB6 T5.2026 BS TMC PQC\…\PB 05 APP TWR TSN bổ sung APP PQ 05.5.2026.docx` | Thân bài ghi PB05 / hiệu lực 15/12/2025. **Bản dự thảo có đánh dấu sửa đổi** | APP/TWR/GCU TSN |
| `NB_PB04_2024` | `Miền bắc\PB 04 APP TWR NOI BAI (05-5-2024)\PB04 APP TWR NOI BAI (05-5-2024).pdf` | PB04, QĐ 934/QĐ-CHK 23/4/2024, hiệu lực **05/05/2024**. 276 tr. | APP/TWR/GCU Nội Bài |
| `ACC_HAN_PB07` | `Miền bắc\MANOP ACC HANOI PB07.pdf` | Chân trang **02/2025**. 260 tr. **ĐANG HIỆU LỰC** | ACC Hà Nội |
| `ACC_HAN_PB09_2026` | `Miền bắc\TLKT_ACC_HAN_PB09_HOAN_CHINH_31-07-2026.docx` | **DỰ THẢO** — bảng sửa đổi ghi `PB 09 \| …./QĐ-CHK ngày …/ .../2026`, số quyết định và ngày **còn để trống** | ACC Hà Nội (tham khảo) |
| `ACC_HCM_PB08_2025` | `Miền Nam\PB 08 ACC HCM (15-12-2025).pdf` | Phiên bản 08, sửa đổi 00, **hiệu lực 15/12/2025**. 588 tr. **ĐANG HIỆU LỰC** | ACC Hồ Chí Minh |
| `ACC_HCM_PB09_DUTHAO` | `Miền Nam\Dự-thảo-TLKT-PB-09-ACC-HCM.pdf` | **DỰ THẢO** | đối chiếu |
| `ACC_HCM_PB07`, `ACC_HCM_PB05_2024`, `TSN_PB04_2025` | — | bản cũ | đối chiếu lịch sử |

**Có MANOP ACC Hồ Chí Minh.** Bản đang hiệu lực là **PB08, 15/12/2025**
(`PB 08 ACC HCM (15-12-2025).pdf`). Đây là tài liệu quan trọng nhất của đợt
rà này vì nó **dùng thẳng hai chữ "EC" và "PLC"** — xem §3.6.

Cách đọc: PDF bằng **PyMuPDF (`fitz`)**, DOCX bằng `python-docx` (số "trang"
của DOCX là chỉ số đoạn `[n]` / số thứ tự bảng, vì tệp không có đánh số trang
cố định).

---

## 2. Việc 1 — AIDC: xác minh và phạm vi

### 2.1 AIDC là gì theo MANOP

**Chỉ một cơ sở định nghĩa viết tắt này**: ACC Hà Nội PB09, bảng quy ước viết
tắt (`table 5`):

> "AIDC | ATS Inter-facility Data Communication | **Liên lạc dữ liệu giữa các
> cơ sở ATS**"

MANOP TSN, MANOP Nội Bài và MANOP ACC HCM PB08 **KHÔNG NÊU** định nghĩa viết
tắt AIDC.

### 2.2 AIDC áp dụng giữa những cơ sở nào, từ khi nào

Hai cơ sở ACC đều có một mục riêng *"Phương thức khai thác AIDC"* liệt kê
đúng các cặp có AIDC, kèm số quyết định của Cục HKVN:

**ACC Hà Nội PB07, mục 4.17 "Phương thức khai thác AIDC", tr.107** (nguyên văn):

> "- Phương thức khai thác AIDC giữa ACC Hà Nội và ACC Hồ Chí Minh (Quyết định
> số **1516/QĐ-CHK ngày 12/7/2022** của Cục HKVN).
> - Phương thức khai thác AIDC giữa ACC Hà Nội và ACC Sanya, ACC Nanning
> (Quyết định số **2302/QĐ-CHK ngày 25/10/2023** của Cục HKVN).
> - Phương thức khai thác AIDC giữa ACC Hà Nội và ACC Vientiane (Quyết định số
> **3071/QĐ-CHK ngày 09/12/2024** của Cục HKVN)."

PB09 dự thảo lặp lại y nguyên ba dòng này (đoạn `[2241-2280]`).

**ACC Hồ Chí Minh PB08, mục 4.4.19 phần 5–6, tr.173–174** (nguyên văn):

> "5. Phương thức khai thác AIDC giữa ACC HCM và ACC Singapore
> Thực hiện theo Quyết định số **1115/QĐ-CHK ngày 23/7/2014** của Cục HKVN về
> việc Phương thức khai thác AIDC giữa ACC Hồ Chí Minh và ACC Singapore.
> 6. Phương thức khai thác AIDC giữa ACC HCM và ACC Hà Nội
> Thực hiện theo Quyết định số **1516/QĐ-CHK ngày 12/7/2022** của Cục HKVN về
> việc Phương thức khai thác AIDC giữa ACC Hà Nội và ACC Hồ Chí Minh."

**Bảng tổng hợp:**

| Cặp cơ sở | Có AIDC | Hiệu lực từ | Căn cứ |
|---|---|---|---|
| **ACC Hà Nội ↔ ACC Hồ Chí Minh** | **Có** | **12/7/2022** | QĐ 1516/QĐ-CHK — nêu ở cả hai MANOP |
| ACC Hồ Chí Minh ↔ ACC Singapore | Có | 23/7/2014 | QĐ 1115/QĐ-CHK |
| ACC Hà Nội ↔ ACC Sanya, ACC Nanning | Có | 25/10/2023 | QĐ 2302/QĐ-CHK |
| ACC Hà Nội ↔ ACC Vientiane | Có | 09/12/2024 | QĐ 3071/QĐ-CHK |
| ACC ↔ APP (HCM↔TSN, HAN↔Nội Bài) | **KHÔNG** | — | không cơ sở nào liệt kê; xem §2.4 |
| APP ↔ TWR | **KHÔNG** | — | không cơ sở nào liệt kê |
| TWR ↔ GCU | **KHÔNG** | — | không cơ sở nào liệt kê |
| ACC Hồ Chí Minh ↔ ACC Phnom Penh / Vientiane / Manila / Kota Kinabalu | **MANOP KHÔNG NÊU** | — | PB08 chỉ liệt kê Singapore và Hà Nội |

Khả năng kỹ thuật của hệ thống khớp với bảng trên. ACC HCM PB08 mục 3.4.4
(tr.100) và 3.8.4 (tr.456): *"Hỗ trợ liên lạc AIDC giữa KSVKL tại ACC HCM và
**KSVKL ACC Singapore và Hà Nội**"* — đúng hai đối tác, không hơn. ACC Hà Nội
PB09 (đoạn `[1121-1160]`): *"Hỗ trợ liên lạc AIDC giữa KSVKL tại ACC Hà Nội và
KSVKL ACC tại **các FIR lân cận**"*, và chức năng FDP: *"**Hiệp đồng với các
FIR lân cận bằng điện văn AIDC**; Hiệp đồng nội bộ và chuyển giao quyền điều
hành"* — hai vế tách bạch: AIDC dành cho **FIR lân cận**, còn **trong nước là
"hiệp đồng nội bộ"**, cơ chế khác.

**Tìm kiếm phủ định đã thực hiện** (toàn văn 9 tài liệu):

| Từ khoá | Kết quả |
|---|---|
| `AIDC` | 0 lần ở MANOP TSN (PB05 và PB04), 0 lần ở MANOP Nội Bài. Chỉ có ở 4 MANOP ACC |
| `OLDI` / `On-Line Data Interchange` | **0 lần ở toàn bộ 9 tài liệu.** (Lần quét đầu báo 13–18 "lần" ở TSN và Nội Bài là **dương tính giả** — chuỗi `OLDI` nằm trong chữ *h-OLDI-ng*. Đã kiểm lại bằng `\bOLDI\b`) |
| `ABI` / `ACT` / `CDN` / `LAM` / `MAC` / `REV` (các loại điện văn AIDC) | **Không tài liệu nào liệt kê tên loại điện văn AIDC.** MANOP chỉ dẫn chiếu sang các Quyết định của Cục HKVN |
| `TOC` / `AOC` | Có, nhưng **không phải điện văn AIDC** — xem §2.4 |
| `CPDLC` | 96–135 lần ở MANOP ACC HCM, nhưng đó là **liên lạc dữ liệu với tổ lái**, không phải giữa các cơ sở |

### 2.3 AIDC nằm ở đâu trong công việc của KSVKL

AIDC **không vô hình**. Nó hiện lên băng phi diễn và KSVKL vẫn phải đọc nó.

ACC Hà Nội PB07 mục 5.4.4 (tr.126) và PB09 (đoạn `[4034-4035]`), nội dung các
ô của BPD:

> "- **AIDC in: Điện văn AIDC nhận**
> - **AIDC out: Điện văn AIDC phát đi**"

ACC HCM PB08, Phụ lục 10 (tr.546), mô tả băng phi diễn:

> "3d: **Ký hiệu chỉ tình trạng điện văn hiệp đồng AIDC**"

Và trong quy trình tác nghiệp, ACC HCM PB08 mục 5.2.2.3 (tr.211), 5.2.2.4
(tr.213), 5.2.2.5 (tr.214) — ba lần lặp cùng một câu:

> "- Nhận chuyển giao những thông tin liên quan đến chuyến bay từ ACC liên
> quan **bằng AIDC hoặc mạch liên lạc thoại** đồng thời thao tác trên hệ thống
> ATM theo các bước như sau:
> + Mở cửa sổ kế hoạch bay FPL Action
> + Sử dụng chức năng "EST" để nhận chuyển giao;
> + Điền các thông tin nhận chuyển giao bao gồm giờ dự kiến đến điểm chuyển
> giao, mực bay, SSR Code, sau khi điền đầy đủ các thông tin vào ô tương ứng
> nhấn "UPDATE""

Hai điểm rút ra, đều quan trọng cho mô hình tải:

- **"bằng AIDC HOẶC mạch liên lạc thoại"** — MANOP đặt hai cách **song song**,
  không nói AIDC thay thế thoại.
- **Dù nhận bằng AIDC, KSVKL vẫn phải thao tác tiếp trên hệ thống ATM**: mở
  cửa sổ FPL Action, dùng chức năng `EST`, điền giờ dự kiến + mực bay + SSR
  Code, nhấn `UPDATE`. **Đây không phải thao tác bằng 0.**

Và ở chiều phát: mục 5.2.2.5 (tr.214):

> "- Chuyển giao những tin tức liên quan đến chuyến bay cho cơ sở cung cấp
> dịch vụ không lưu liên quan **qua đường AIDC hoặc đường thoại**;"

### 2.4 Cái KHÔNG phải AIDC: hiệp đồng chuyển giao bằng BPD điện tử

Đây là điểm dễ nhầm nhất và là lý do nhận định "không cần cầm máy gọi nữa"
đúng về **cảm nhận khai thác** nhưng sai về **cơ chế**.

Trong nước, cái làm thay cuộc gọi là **băng phi diễn điện tử trong cùng một hệ
thống ATM**, có quy trình riêng ở phụ lục của cả ba cơ sở miền Bắc:

**ACC Hà Nội PB07, Phụ lục 13 "QUY TRÌNH HIỆP ĐỒNG CHUYỂN GIAO SỬ DỤNG BĂNG
PHI DIỄN ĐIỆN TỬ", tr.205** (nguyên văn) — và **Nội Bài PB04 Phụ lục 7,
tr.189** gần như y hệt:

> "1. Đối tượng áp dụng
> Hiệp đồng chuyển giao tàu bay bằng băng phi diễn (BPD) điện tử được thực hiện
> **trong hệ thống ATM Hà Nội** áp dụng giữa các cơ sở điều hành bay sau:
> + ACC Hà Nội - APP Nội Bài
> + ACC Hà Nội - TWR Cát Bi
> + ACC Hà Nội - TWR Vinh
> + ACC Hà Nội - TWR Thọ Xuân
> + ACC Hà Nội - TWR Vân Đồn
> + ACC Hà Nội - TWR Đồng Hới
> + ACC Hà Nội - TWR Điện Biên
> + **Các phân khu trong ACC Hà Nội**
> + APP Nội Bài - TWR Nội Bài"

*(Nội Bài PB04 liệt kê 8 cặp — thiếu TWR Điện Biên so với bản ACC Hà Nội.)*

Quy trình (cả hai tài liệu, mục 2.2):

> "- KSVKL chuyển giao Nhấp chuột vào vị trí XFL + chọn FL
> - KSVKL nhận chuyển giao: + Chấp thuận mực bay: Nhấp chuột vào vị trí XFL +
> chọn FL chuyển giao; + Không chấp thuận mực bay: Nhấp chuột vào vị trí XFL +
> chọn FL đề nghị"

**Và đây là câu quyết định cho việc 3** — ghi chú cuối Phụ lục 13 ACC Hà Nội
PB07 (tr.206), lặp nguyên văn ở PB09 dự thảo (đoạn `[4071-4072]`):

> "**Ghi chú:**
> - **KSVKL hiệp đồng thực hiện việc hiệp đồng chuyển giao kiểm soát.**
> - KSVKL điều hành thực hiện việc chuyển giao dấu hiệu nhận dạng ra đa để
> chuyển giao kiểm soát, ngoài ra có thể thực hiện việc thỏa thuận mực bay tại
> vị trí XFL và thông báo lại cho KSVKL hiệp đồng."

Nói cách khác: hiệp đồng chuyển giao **vẫn là việc của PLC**, kể cả khi làm
bằng chuột. Tài liệu còn tách rạch ròi: PLC làm **hiệp đồng điều kiện chuyển
giao**, EC làm **chuyển giao nhận dạng ra đa**.

**Một cơ chế thứ ba** xuất hiện ở ACC Hà Nội: TOC/AOC trên băng phi diễn —
PB07 mục 5.4.3 (tr.124):

> "Giai đoạn chuyển giao chuyến bay từ KSVKL TWR cho KSVKL APP theo phương thức
> (**TOC/AOC - Transfer Of Control/Assumption Of Control**) BPD điện tử sẽ biến
> mất khỏi vị trí TWR và được cập nhật ở vị trí APP và các phân khu ACC liên
> quan."

TOC/AOC ở đây là **trạng thái của băng phi diễn trong hệ thống ATM Hà Nội**,
không phải điện văn AIDC — MANOP không gọi nó là AIDC và nó áp dụng cho các
cặp trong nước.

**Thời điểm:** quy trình BPD điện tử này đã nằm trong MANOP Nội Bài **hiệu lực
05/05/2024** và MANOP ACC Hà Nội **02/2025**. Đây **không phải thay đổi của năm
2026**.

### 2.5 Chuyển giao nào VẪN phải gọi thoại — MANOP nêu rõ

Đây là phần quan trọng nhất và là lý do không thể bỏ `HANDOFF_COORD`.

**(a) Toàn bộ cụm Tân Sơn Nhất: thoại qua VCCS, không AIDC.**

MANOP TSN, mục *"Hiệp đồng chuyển giao kiểm soát giữa APP TSN và ACC HCM"*
(đoạn `[2177-2180]`):

> "Bên chuyển giao thực hiện việc chuyển giao nhận dạng:
> - Chọn chuyến bay cần chuyển giao;
> - Sử dụng chức năng "TRANSFER" và chọn vị trí cần chuyển giao;
> - **Thông báo hướng bay và mực bay đã cấp cho tàu bay qua mạch VCCS.**"

*"Hiệp đồng chuyển giao kiểm soát giữa APP TSN và TWR TSN"*, tàu bay đến
(đoạn `[2201-2202]`):

> "- ARR cập nhật giờ dự tính khi có thay đổi 03 phút trở lên và **thông báo
> cho TWR qua mạch "VCCS"**.
> - ARR thông báo cự ly tàu bay, thứ tự tiếp cận và phương thức tiếp cận cho TWR."

*"Hiệp đồng chuyển giao kiểm soát giữa TWR và GCU 1"*, tàu bay đến
(đoạn `[2238-2239]`):

> "- TWR cập nhật giờ dự tính khi có thay đổi từ 03 phút trở lên và **thông báo
> cho GCU 1 qua mạch "VCCS"**.
> - TWR **thông báo thoại** về thời gian và thứ tự tiếp cận của mỗi chuyến bay
> cho GCU 1."

**(b) Nội Bài: BPD điện tử, nhưng có đường lui bằng thoại ngay trong quy trình.**

Nội Bài PB04, Phụ lục 7 mục 2.2 (tr.189):

> "**Ghi chú: Trong trường hợp không thực hiện được thì KSVKL phải hiệp đồng
> bằng thoại.**"

Và Delivery Nội Bài, mục 2.6.11 (tr.31):

> "Trong trường hợp hệ thống FDP không đảm bảo hoặc đã cấp huấn lệnh đường dài
> cho tàu bay mà chuyến bay bị chậm trễ quá 30 phút so với giờ dự kiến rút chèn
> thì KSVKL cấp huấn lệnh không lưu **hiệp đồng trực tiếp bằng điện thoại với
> ACC Hà Nội**"

**(c) ACC HCM ↔ TMC TSN: tự động, TRỪ khi cường độ bay cao.**

ACC HCM PB08 mục 5.2.2.3(3), tr.212 — câu này rất đáng chú ý vì nó đảo chiều
đúng lúc tải cao nhất:

> "Thông thường giữa ACC HCM và TMC TSN không phải thực hiện chuyển giao nhận
> dạng giám sát ATS vì hệ thống ATM sẽ tự động chuyển, **nhưng trong trường hợp
> cường độ bay cao thì giữa ACC HCM và TMC TSN không áp dụng tự động chuyển
> giao nhận dạng giám sát ATS**."

**(d) Huấn lệnh đường dài cho TWR nội địa: thoại.**

ACC HCM PB08 mục 5.2.2.2(1), tr.210:

> "- **Thông qua mạch thoại thực hiện cấp huấn lệnh cho TWR** với nội dung
> "Huấn lệnh đường dài cho chuyến bay….. đã được chấp thuận"."

**(e) AIDC hỏng → quay về hiệp đồng thoại TỪNG CHUYẾN, và đó là việc của PLC.**

ACC Hà Nội PB09, bảng ứng phó `table 132` (mục 4.14 *"Hỏng AIDC, trực thoại
đất-đất hoặc AMHS"*), cột "Hành động tại ACC Hà Nội" / "Chủ trì":

> "**AIDC** | **Chuyển sang hiệp đồng thoại; xác minh từng chuyến bay, mực bay,
> giờ, điểm chuyển giao và điều kiện đặc biệt; không giả định điện văn tự động
> đã được chấp thuận.** | **PLN.**"
>
> "Khôi phục | Đối chiếu toàn bộ dữ liệu/điện văn tồn, loại bỏ trùng lặp, xác
> nhận với cơ sở liên quan trước khi trở lại tự động. | FDO/PLN/CNS."

(`PLN` = *planner* = KSVKL hiệp đồng; PB09 dùng cặp `EXE`/`PLN` song song với
cặp `EC`/`PLC` của ACC HCM.)

### 2.6 Trả lời bốn câu hỏi của Việc 1

| # | Câu hỏi | Trả lời | Căn cứ |
|---|---|---|---|
| 1 | AIDC áp dụng giữa những cơ sở nào? | **Chỉ ACC↔ACC.** HN↔HCM; HCM↔Singapore; HN↔Sanya + Nanning; HN↔Vientiane. **Không** ACC↔APP, **không** APP↔TWR, **không** APP/TWR↔GCU | ACC HAN PB07 mục 4.17 tr.107; ACC HCM PB08 mục 4.4.19 tr.173–174 |
| 2 | Từ khi nào? | HCM↔Singapore **23/7/2014**; **HN↔HCM 12/7/2022**; HN↔Sanya/Nanning **25/10/2023**; HN↔Vientiane **09/12/2024** | cùng trên |
| 3 | Loại nào vẫn phải thoại? | Toàn bộ cụm TSN (APP↔ACC qua VCCS, APP↔TWR, TWR↔GCU); Nội Bài khi BPD điện tử "không thực hiện được"; huấn lệnh đường dài ACC→TWR nội địa; chuyển giao nhận dạng ACC HCM↔TMC TSN **khi cường độ bay cao**; và toàn bộ khi **AIDC hỏng** (xác minh **từng chuyến bay**) | §2.5 (a)–(e) |
| 4 | Thay thế hoàn toàn hay chỉ giảm thao tác? | **Chỉ giảm.** MANOP viết *"bằng AIDC **hoặc** mạch liên lạc thoại"* và dù nhận bằng AIDC, KSVKL **vẫn phải** mở `FPL Action`, dùng `EST`, điền giờ/mực bay/SSR Code, nhấn `UPDATE`. Nội dung chi tiết phương thức AIDC nằm ở các QĐ của Cục HKVN, **không có trong MANOP** → **MANOP KHÔNG NÊU** AIDC có thay thế hoàn toàn hay không | ACC HCM PB08 tr.211, 213, 214 |

### 2.7 Đối chiếu với nhận định của người dùng

> *"bây giờ fir HN và FIR HCM đã có AIDC rồi nên việc chuyển giao tàu bay ko
> cần PLC cầm máy lên gọi như trước nữa"*

| Vế | Đánh giá | Ghi chú |
|---|---|---|
| "FIR HN và FIR HCM đã có AIDC" | **ĐÚNG, có văn bản** | QĐ 1516/QĐ-CHK 12/7/2022, nêu ở cả hai MANOP ACC |
| "không cần cầm máy gọi như trước nữa" | **ĐÚNG với ranh giới FIR HN–HCM**; **KHÔNG đúng với phần lớn các cặp còn lại** | Cụm TSN vẫn thoại qua VCCS; Nội Bài dùng BPD điện tử (không phải AIDC) và vẫn có đường lui thoại |
| Hệ quả "phần lớn tải PLC hiện tại không có thật" | **Không suy ra được từ MANOP** | AIDC chỉ phủ **ranh giới FIR**. Một PLC phân khu ACC chủ yếu chuyển giao **nội bộ giữa các phân khu** và **xuống APP/TWR** — cả hai đều **ngoài** phạm vi AIDC |

**Phạm vi thực của AIDC trong mẫu số ATWI:** trong 22 vị trí mang bộ mã hiệp
đồng thuần, AIDC chỉ chạm tới **những lần chuyển giao cắt qua ranh giới FIR**
(HN↔HCM và các FIR nước ngoài). Tỷ lệ số lần chuyển giao qua ranh giới FIR
trên tổng số lần chuyển giao của mỗi phân khu **chưa được đo** — bộ số hiện
tại không tách theo cặp cơ sở. Đây là phép đo cần làm **trước** khi đụng vào
đơn giá (xem §4.4).

---

## 3. Việc 2 — Tác vụ PLC đầy đủ theo MANOP

MANOP **không** dùng chữ "PLC" ở hai cơ sở APP/TWR; chỉ ACC Hồ Chí Minh PB08
dùng thẳng (mục 2.7.5 *"KSVKL hiệp đồng (PLC)"*, tr.59) và ACC Hà Nội PB09
dùng `PLN`. Dưới đây trích **nguyên văn** phần "Trách nhiệm" của từng cơ sở.

### 3.1 Tân Sơn Nhất — KSVKL hiệp đồng APP (mục 2.5.4, nhãn `Trang | 2.5-5`, đoạn `[410-434]`)

> "- Phối hợp và cùng chịu trách nhiệm với KSVKL điều hành về việc đảm bảo an
> toàn cho tất cả các hoạt động bay;
> - Thường xuyên kiểm tra bảng kiểm soát, BPD điện tử và phối hợp theo dõi tình
> hình, lưu lượng hoạt động bay để: Kịp thời phát hiện những sai sót dẫn đến
> việc vi phạm an toàn bay và nhắc KSVKL trực tiếp điều hành để có hành động phù
> hợp; Có thể áp dụng các phương thức ứng phó thích hợp khi thiết bị giám sát,
> liên lạc bị hỏng hóc hoặc trục trặc và trong tình huống khẩn nguy;
> - Thực hiện việc hiệp đồng với các phân khu của ACC Hồ Chí Minh, TWR Long
> Thành, cơ sở ATS liên quan nhằm: Thống nhất mực bay, thời gian, thứ tự tàu bay
> sẽ được chuyển giao khi có nhiều tàu bay đến cùng một sân bay; Thống nhất khu
> chờ, phương thức và mực bay tại khu chờ khi dự kiến tàu bay phải bay chờ;
> **Nhận và chuyển giao kiểm soát tàu bay**; Nhận hoặc thay đổi giờ bay, mực bay
> hoặc đường bay; Thông báo các thông tin số liệu khác; Thông báo cho cơ quan
> liên quan, các thông tin liên quan đến: Chuyến bay bay lệch do thời tiết;
> Chuyến bay phải bay chờ ngoài khu chờ đã được công bố; Chuyến bay bay đến sân
> bay dự bị hoặc về sân bay khởi hành;
> - Phối hợp với KSVKL điều hành trong việc: Bảo đảm phân cách và đáp ứng các
> điều kiện đã hợp đồng trước khi chuyển giao trách nhiệm kiểm soát tàu bay cho
> cơ sở ATS liên quan; Bảo đảm phân cách thích hợp khi thay đổi mực bay, giờ ước
> tính; Sắp xếp thứ tự, mực bay, thời gian cho các tàu bay đi/đến; Thông báo khu
> chờ, phương thức và mực bay tại khu chờ; Áp dụng các phương thức ứng phó thích
> hợp khi thiết bị giám sát ATS và liên lạc bị hỏng hóc, trục trặc và trong tình
> huống khẩn nguy;
> Ghi chú: Khi có tình huống khẩn nguy hoặc tình huống hoạt động bay phức tạp,
> KSVKL hiệp đồng có thể tạm dừng các công việc khác để tập trung trợ giúp KSVKL
> điều hành.
> - Báo cáo Kíp trưởng kíp trực: Tất cả các trường hợp bất thường đối với các
> hoạt động bay; Các yêu cầu của tổ lái, cơ sở ATS nằm ngoài thẩm quyền giải
> quyết của mình; Tàu bay trong tình huống khẩn nguy; Các hỏng hóc về hệ thống,
> trang bị, thiết bị đang sử dụng."

### 3.2 Tân Sơn Nhất — KSVKL hiệp đồng TWR (mục 2.5.6, nhãn `Trang | 2.5-8`, đoạn `[467-490]`)

Đây là danh sách **dài nhất và lệch xa bộ mã hiện tại nhất**:

> "- Phối hợp và cùng chịu trách nhiệm với KSVKL điều hành về việc đảm bảo an
> toàn cho tất cả các hoạt động bay;
> - Thường xuyên kiểm tra các màn hình khai thác, BPD điện tử và phối hợp theo
> dõi tình hình, lưu lượng hoạt động bay để kịp thời phát hiện những sai sót dẫn
> đến việc vi phạm an toàn bay và nhắc KSVKL điều hành để có hành động phù hợp.
> - Thực hiện việc hiệp đồng APP TSN, Delivery TSN, GCU TSN, ARO/AIS TSN,
> **chỉ huy bay quân sự** và các cơ sở ATS liên quan nhằm:
> + **Hiệp đồng với Delivery TSN phương thức khởi hành tiêu chuẩn (SID), độ cao, …;**
> + **Hiệp đồng với GCU TSN thứ tự cất cánh, đường lăn cho tàu bay sau khi rời
> đường CHC;**
> + Hiệp đồng với APP TSN thứ tự, phương thức tiếp cận, giờ dự kiến hạ cánh của
> tàu bay đến; các chỉ dẫn sau khi cất cánh cho tàu bay khởi hành;
> + **Cung cấp cho ARO TSN giờ cất/hạ cánh thực tế khi SMR-ASMGCS không tự động
> cập nhật giờ cất/hạ cánh.**
> + **Hiệp đồng với các cơ quan, đơn vị liên quan trong việc bảo đảm chuyến bay
> chuyên cơ tại Cảng HKQT Tân Sơn Nhất;**
> + **Hiệp đồng, thông báo với các cơ quan cung cấp dịch vụ mặt đất về các hoạt
> động thi công, di chuyển trong khu vực trách nhiệm, tình trạng hoạt động của
> trang thiết bị và các dịch vụ theo yêu cầu của tổ lái;**
> + **Hiệp đồng thông báo Cảng vụ, sở chỉ huy khẩn nguy** và các cơ quan liên
> quan khác các tin tức về tình trạng không bình thường của tàu bay, các yêu cầu
> trợ giúp về khẩn nguy, an ninh, y tế… của tàu bay;
> + Hiệp đồng thông báo các cơ quan, đơn vị liên quan về chuyến bay đi sân bay
> dự bị hoặc quay lại sân bay khởi hành;
> + **Hiệp đồng thông báo tin tức với các Hãng hàng không** thông qua tổ lái hoặc
> ARO/AIS,… khi cần thiết;
> - **Duy trì sự quan sát liên tục mọi hoạt động trong khu vực trách nhiệm của
> mình; kịp thời phát hiện và xử lý hỗ trợ KSVKL điều hành các trường hợp người,
> động vật, phương tiện, vật ngoại lai vi phạm khu vực đường CHC;** báo cáo kíp
> trưởng theo quy định;
> - Áp dụng các phương thức ứng phó thích hợp khi hệ thống, thiết bị đảm bảo kỹ
> thuật (CNS) bị hỏng hóc, trục trặc và trong tình huống khẩn nguy;
> […]
> - **Thực hiện soạn/phát hành bản tin ATIS khi trực Kíp trưởng phân công.**"

### 3.3 Tân Sơn Nhất — KSVKL hiệp đồng GCU (mục 2.5.8, nhãn `Trang | 2.5-12`, đoạn `[520-532]`)

> "- Phối hợp và cùng chịu trách nhiệm với KSVKL điều hành về việc đảm bảo an
> toàn cho tất cả các hoạt động bay trong phạm vị trách nhiệm;
> - Trợ giúp KSVKL chính kiểm tra kế hoạch bay, BPD điện tử và phối hợp theo dõi
> tình hình, lưu lượng, hoạt động lăn để: + Cập nhật và điều chỉnh các số liệu
> nhận được lên BPD điện tử; + Kịp thời phát hiện những sai sót dẫn đến việc vi
> phạm an toàn bay và nhắc KSV chính để có hành động phù hợp; + **Lấy bến đỗ để
> KSVKL điều hành GCU điều hành tàu bay đến vào bến đỗ**
> - Thực hiện việc hiệp đồng với **xe dẫn (Follow me)**, **Chỉ huy bay quân sự**,
> cơ sở ATS, đơn vị có liên quan.
> […]
> - Phối hợp với KSVKL TWR và KSVKL cấp huấn lệnh đường dài khi cần thiết."

### 3.4 Nội Bài — KSVKL hiệp đồng (APP) (mục 2.6.4, tr.23–24)

> "- Phối hợp với KSVKL điều hành về việc đảm bảo an toàn cho tất cả các hoạt động bay;
> - **Thông báo cho KSVKL khai thác AMAN/DMAN thời điểm thực hiện và dự kiến thứ
> tự sắp xếp của chuyến bay đến để thực hiện thao tác đưa chuyến bay từ cửa sổ
> "Non-sequenced" vào lại trình tự sắp xếp tàu bay trên cột thời gian (Timeline)
> của hệ thống AMAN/DMAN** theo quyết định của KSVKL điều hành TMC Nội Bài.
> - Thông báo các quyết định của KSVKL điều hành về thứ tự sắp xếp tàu bay về hạ
> cánh và các thay đổi (nếu có) cho KSVKL khai thác AMAN/DMAN tại APP.
> - Thường xuyên kiểm tra màn hình kiểm soát, BPD điện tử và phối hợp theo dõi
> tình hình, lưu lượng hoạt động bay để: + **Ghi các số liệu nhận được trong quá
> trình hiệp đồng lên BPD** và dự kiến thay đổi về huấn lệnh, đồng thời cập nhật
> BPD điện tử; + Kịp thời phát hiện những sai sót…; + Áp dụng các phương thức ứng
> phó…; + Thực hiện việc hiệp đồng với các phân khu của ACC Hà Nội, cơ sở ATS
> liên quan; + Thống nhất mực bay, thời gian, thứ tự tàu bay sẽ được chuyển giao…;
> + Thống nhất khu chờ…; + **Nhận và chuyển giao kiểm soát tàu bay**; + Nhận hoặc
> thay đổi giờ bay, mực bay hoặc đường bay; + Thông báo các thông tin số liệu
> khác; + Thông báo cho cơ quan liên quan, các thông tin liên quan đến: Chuyến
> bay bay lệch do thời tiết; Chuyến bay phải bay chờ ngoài khu chờ đã được công
> bố; Chuyến bay bay đến sân bay dự bị hoặc về sân bay khởi hành.
> - Phối hợp với KSVKL điều hành trong việc: + Bảo đảm phân cách…; + Bảo đảm phân
> cách thích hợp khi thay đổi mực bay, giờ ước tính; + **Hỗ trợ/phối hợp KSVKL
> điều hành TMC/ARR trong thực hiện các khuyến cáo của AMAN** để đạt được thứ tự
> sắp xếp tàu bay theo tính toán; + Thông báo khu chờ…; + Áp dụng các phương thức
> ứng phó…"

### 3.5 Nội Bài — KSVKL hiệp đồng TWR/GCU (mục 2.6.10, tr.29–31)

Dài nhất trong toàn bộ sáu mô tả. Các đầu việc **không** nằm trong bộ mã hiện
tại được in đậm:

> "- Chấp hành nghiêm sự phân công của kíp trưởng… **Nhận ca trực, vị trí trực,
> tiến hành ca trực, và kết thúc bàn giao ca trực**…
> - Phối hợp với các vị trí điều hành TWR và GCU về việc đảm bảo an toàn…
> - Chịu trách nhiệm phối hợp, hiệp đồng với các đầu mối liên quan…
> - Khuyến cáo với KSVKL điều hành TWR và GCU về các hành động cần được thực hiện
> theo các yêu cầu của kết quả hiệp đồng;
> - **Căn cứ vào quyết định chế độ sử dụng đường CHC của trực kíp trưởng, thông
> báo, hiệp đồng với APP về đường CHC sử dụng** nhằm đảm bảo điều hành bay an
> toàn, nhanh chóng, hiệu quả cao;
> - **Thông báo cho KSVKL khai thác AMAN/DMAN thời điểm thực hiện và dự kiến thứ
> tự sắp xếp của chuyến bay khởi hành** để thực hiện đưa chuyến bay từ cửa sổ
> "Non-sequenced" hoặc "Departure List" vào lại trình tự sắp xếp tàu bay khởi
> hành trên cột thời gian (Timeline)…
> - **Hỗ trợ/phối hợp KSVKL điều hành TWR/GCU trong thực hiện các khuyến cáo của
> AMAN/DMAN**…
> - **Phối hợp KSVKL điều hành GCU thông báo cho KSVKL khai thác AMAN/DMAN khi
> nhận được thông tin từ tổ lái về việc thay đổi giờ EOBT hoặc TOBT mới** (trong
> trường hợp chuyến bay quá 05 phút so với giờ TSAT…);
> - **Thông báo cho ARO Nội Bài giờ cất/hạ cánh thực tế của tàu bay (chậm nhất là
> 03 phút sau khi tàu bay cất/hạ cánh);**
> - Thường xuyên kiểm tra bảng kiểm soát, BPD điện tử và phối hợp theo dõi tình
> hình, lưu lượng hoạt động bay để: + Ghi các số liệu nhận được trong quá trình
> hiệp đồng lên BPD…; + Kịp thời phát hiện những sai sót…
> - Thực hiện công tác hiệp đồng với Delivery Nội Bài, APP Nội Bài, ARO/AIS Nội
> Bài, **chỉ huy bay quân sự**, các cơ quan, đơn vị liên quan các nội dung sau:
> + **Hiệp đồng với Delivery Nội Bài thứ tự cất cánh, phương thức khởi hành tiêu
> chuẩn (SID), độ cao, các chỉ dẫn sau khi cất cánh**…;
> + **Phối hợp với Delivery Nội Bài để hiệp đồng lại với ACC Hà Nội về huấn lệnh
> đường dài trong trường hợp… chuyến bay bị chậm trễ quá 30 phút**…;
> + Hiệp đồng với APP Nội Bài thứ tự, phương thức hạ cánh, giờ dự kiến hạ cánh…;
> + **Thông báo cho Đội đánh tín hiệu tàu bay giờ dự kiến hạ cánh (không muộn hơn
> 20 phút trước giờ dự kiến hạ cánh); thông báo lại nếu có thay đổi từ 05 phút
> trở lên**…;
> + **Hiệp đồng, kiểm tra, đối chiếu vị trí đỗ tàu bay với Bộ phận sắp xếp vị trí
> đỗ của Cảng HKQT Nội Bài;**
> + **Nhập dữ liệu vị trí đỗ của tàu bay về hạ cánh lên băng phi diễn theo thông
> tin vị trí đỗ hiển thị trên hệ thống SMIS**…;
> + **Hiệp đồng với các cơ quan, đơn vị liên quan đảm bảo khai thác trong điều
> kiện tầm nhìn hạn chế (LVP) tại Cảng HKQT Nội Bài;**
> + **Hiệp đồng với Trực ban Cảng HKQT Nội Bài… trong công tác bảo đảm chuyến bay
> chuyên cơ, chuyên khoang;**
> + **Hiệp đồng, thông báo với các cơ quan cung cấp dịch vụ mặt đất về các hoạt
> động thi công, di chuyển trong khu vực trách nhiệm**…;
> + **Hiệp đồng thông báo Cảng vụ, Sở chỉ huy khẩn nguy**… các yêu cầu trợ giúp
> về khẩn nguy, an ninh, y tế…;
> + Hiệp đồng thông báo… về chuyến bay đi sân bay dự bị hoặc quay lại sân bay khởi hành;
> + **Hiệp đồng, thông báo tin tức với các hãng hàng không khi cần.**
> - **Kiểm soát người và phương tiện mặt đất trong khu vực sân đỗ tàu bay theo yêu
> cầu của trực KSVKL điều hành GCU;**
> - **Duy trì liên tục canh nghe trên các kênh liên lạc được chỉ định, duy trì sự
> quan sát liên tục mọi hoạt động trong khu vực trách nhiệm của mình; kịp thời
> phát hiện và xử lý các trường hợp người, phương tiện vi phạm khu vực đường CHC;**
> - **Cập nhật những thay đổi, bổ sung về kế hoạch sân đỗ tàu bay;**
> - Áp dụng các phương thức ứng phó thích hợp khi ra đa, VHF bị hỏng hóc…"

### 3.6 ACC Hồ Chí Minh — KSVKL hiệp đồng (PLC) (mục 2.7.5, `Trang | 2.7-5`, tr.59–61)

**Đây là nơi duy nhất MANOP viết thẳng chữ "PLC" và "EC"** (mục 2.7.4 là
*"KSVKL chính (trực tiếp điều hành - EC)"*).

> "a) Trách nhiệm
> - **Cùng chịu trách nhiệm với KSVKL chính về việc đảm bảo an toàn cho tất cả
> các hoạt động bay;**
> - Thường xuyên kiểm tra bảng kiểm soát, BPD điện tử và phối hợp theo dõi tình
> hình, lưu lượng hoạt động bay để: + Ghi chép và điều chỉnh các số liệu nhận
> được lên BPD dự kiến thay đổi về huấn lệnh, đồng thời cập nhật BPD điện tử;
> + Kịp thời phát hiện những sai sót dẫn đến việc vi phạm an toàn bay và nhắc
> KSVKL trực tiếp điều hành để có hành động phù hợp; + Có thể áp dụng các phương
> thức ứng phó thích hợp khi ra đa, VHF bị hỏng hóc hoặc trục trặc và trong tình
> huống khẩn nguy.
> - **Thực hiện việc hiệp đồng với các phân khu của ACC HCM, cơ sở ATS liên quan
> nhằm:** + Thống nhất mực bay, thời gian, thứ tự tàu bay sẽ được chuyển giao khi
> có nhiều tàu bay đến cùng một điểm chuyển giao; + Thống nhất khu chờ, phương
> thức và mực bay tại khu chờ…; + **Nhận và chuyển giao kiểm soát tàu bay;**
> + Nhận hoặc thay đổi giờ bay, mực bay hoặc đường bay; + Thông báo các thông tin
> số liệu khác; + Thông báo cho cơ quan liên quan, các thông tin liên quan đến:
> Chuyến bay bay lệch do thời tiết; Chuyến bay phải bay chờ ngoài khu chờ đã được
> công bố; Chuyến bay bay đến sân bay dự bị hoặc về sân bay khởi hành;
> - Phối hợp với KSVKL chính trong việc: + Bảo đảm phân cách và đáp ứng các điều
> kiện đã hợp đồng trước khi chuyển giao trách nhiệm kiểm soát tàu bay…; + Bảo
> đảm phân cách thích hợp khi thay đổi mực bay, giờ ước tính; + Sắp xếp thứ tự,
> mực bay, thời gian cho các tàu bay đi/đến và bay qua; + Thông báo khu chờ…;
> + Áp dụng các phương thức ứng phó…
> - Báo cáo Kíp trưởng kíp trực: + Tất cả các trường hợp bất thường…; + Các yêu
> cầu bất thường của tổ lái, cơ sở ATS ngoài trách nhiệm giải quyết của mình;
> + Tàu bay trong tình huống khẩn nguy; + Các hỏng hóc về hệ thống, trang bị,
> thiết bị đang sử dụng."

Và trong tình huống bất thường, mục 4.8.4(3) *"KSVKL tại vị trí hiệp đồng
(PLC)"*, tr.202:

> "- Phối hợp với KSVKL chính điều hành để xác định hướng xử lý tiếp theo cho phù
> hợp tình hình hoạt động bay đang diễn ra;
> - Căn cứ từng tình huống cụ thể để thực hiện việc phối hợp hiệp đồng với các cơ
> quan có liên quan nhằm trợ giúp tàu bay có hiệu quả hơn;
> - Báo cáo Kíp trưởng kíp trực và thực hiện theo sự chỉ đạo của Kíp trưởng kíp trực."

Nội Bài PB04 mục 4.13.1(2)(c), tr.97 có đúng ba gạch đầu dòng này, chữ gần như
giống hệt.

**Ghi chú về biên chế:** ACC HCM PB08 mục 4.1.2.8 (tr.116) quy định khi ghép
phân khu *"phân khu ghép phải đảm bảo ít nhất có 02 vị trí trực, trong đó **01
vị trí trực tiếp điều hành (EC) và 01 vị trí trực hiệp đồng (PLC)**"*; và với
chuyên cơ, mục 5.2.3.2 (tr.216): *"Phân khu kiểm soát phải có 03 vị trí gồm:
01 KSVKL điều hành, **01 KSVKL hiệp đồng**, 01 KSVKL giám sát."*

### 3.7 ACC Hà Nội — KSVKL hiệp đồng (mục 2.7.4, PB07 tr.25–26 — bản đang hiệu lực)

Trùng phần lớn với ACC HCM, cộng thêm:

> "- **Chịu trách nhiệm chính trong công tác hiệp đồng** nhằm đảm bảo an toàn cho
> tất cả các hoạt động bay;
> - **Thông báo cho KSVKL khai thác AMAN/DMAN thời điểm thực hiện và dự kiến thứ
> tự sắp xếp của chuyến bay đến** để thực hiện thao tác đưa chuyến bay từ cửa sổ
> "Non-sequenced" vào lại trình tự sắp xếp tàu bay trên Cột thời gian (Timeline)…
> - Phối hợp với KSVKL trực vị trí quản lý khai thác AMAN/DMAN và KSVKL điều hành
> nhằm đạt được thứ tự dự kiến hạ cánh do AMAN đưa ra, đặc biệt khi cần tác nghiệp
> cho tàu bay vào/ra khu chờ, tăng, giảm tốc độ, v.v;
> […]
> - **Khi có tình huống khó vượt quá khả năng, KSVKL hiệp đồng đề nghị KSVKL giám
> sát hoặc Trực kíp trưởng trợ giúp.**"

PB09 **dự thảo** mở rộng mạnh thêm (đoạn `[508-542]`) — PLC trực tiếp khai thác
AMAN/DMAN thay vì chỉ thông báo:

> "- **KSVKL hiệp đồng trực tiếp thao tác AMAN/DMAN** theo quyết định của KSVKL
> điều hành để đưa chuyến bay từ cửa sổ "Non-sequenced" vào Cột thời gian (Timeline).
> - **KSVKL hiệp đồng sử dụng AMAN/DMAN thực hiện thao tác "re-route" hoặc "change
> STAR"** theo phương án đã thống nhất với KSVKL điều hành, sau khi kiểm tra tính
> phù hợp của FPL/STAR và hiệp đồng các vị trí liên quan…
> - **Đặt chế độ "high priority" trên BPD của chuyến bay ưu tiên (VIP, sự cố…) và
> thiết lập gia tăng phân cách… bằng lệnh "additional spacing";**
> - **Phối hợp với nhân viên FDO để cập nhật STAR phù hợp** cho chuyến bay về hạ
> cánh Nội Bài…"

Và PB09 còn gán `PLN` làm **chủ trì hoặc đồng chủ trì ~20 loại tình huống bất
thường** (các bảng `table 117`–`table 132`): hỏng AIDC, hỏng trực thoại, hỏng
AMHS, mất/suy giảm giám sát ATS, hỏng VHF, nhiễu/giả mạo GNSS, xả nhiên liệu,
khẩn cấp y tế, an ninh, LSWD/thời tiết nguy hiểm, tro núi lửa, nguy cơ va
chạm/RA… Bảng `table 118` mô tả vai `PLN` gọn trong một dòng:

> "**KSVKL hiệp đồng (PLN)** | Thực hiện hiệp đồng, gọi đầu mối, cập nhật
> BPD/e-strip, bảo vệ mực bay/đường bay, theo dõi xung đột, khai thác AMAN/DMAN
> theo phân công, duy trì nhật ký tình huống và nhắc việc"

### 3.8 Bảng đối chiếu ba cột

Bộ mã hiện gán cho PLC trong `FTS Server/data/atwi_positions.json` (**22 vị trí**
mang đúng năm mã này):
`HANDOFF_COORD` · `CROSS_SECTOR_COORD` · `MILITARY_COORD` · `SYSTEM_DEGRADED` ·
`TRAFFIC_COUNT_MONITOR`.

| # | Nhiệm vụ MANOP nêu | Mã tác vụ tương ứng | Thiếu / thừa |
|---|---|---|---|
| 1 | **Nhận và chuyển giao kiểm soát tàu bay** (TSN 2.5.4; NB 2.6.4; HCM 2.7.5; HAN 2.7.4) | `HANDOFF_COORD` | **Có mã, đúng.** Nhưng một đơn giá cho ba cơ chế — xem §4 |
| 2 | **Hiệp đồng với các phân khu của ACC / cơ sở ATS liên quan** (cả 4 cơ sở) | `CROSS_SECTOR_COORD` | **Có mã nhưng Ô TRỐNG**: `atwi_analyzer.py` không có luật suy ra số lần ⇒ **0,0 giây trên toàn bộ 53 vị trí mang mã này** (đã đếm lại 27/12/2026: 53 vị trí có `CROSS_SECTOR_COORD`, trong đó **37** vị trí có `id` kết thúc bằng `-plc`; con số "36 vị trí PLC" ở các báo cáo trước là **tập đã đo được**, không phải tổng cấu hình) |
| 3 | **Thống nhất mực bay, thời gian, thứ tự tàu bay khi nhiều tàu bay cùng một điểm chuyển giao** (cả 4 cơ sở) | — (gần `CROSS_SECTOR_COORD`) | **THIẾU** — không có mã riêng, và mã gần nhất đang bằng 0 |
| 4 | **Thống nhất khu chờ, phương thức và mực bay tại khu chờ, giờ dự kiến tiếp cận** (cả 4 cơ sở) | — | **THIẾU** |
| 5 | **Nhận hoặc thay đổi giờ bay, mực bay hoặc đường bay** (cả 4 cơ sở) | — | **THIẾU** |
| 6 | **Thông báo chuyến bay bay lệch do thời tiết** (cả 4 cơ sở) | `WEATHER_DEVIATION` tồn tại | **THIẾU ở PLC** — mã này **không** nằm trong bộ 5 mã của PLC |
| 7 | **Thông báo chuyến bay đi sân bay dự bị / quay lại sân bay khởi hành** (cả 4 cơ sở) | — | **THIẾU** |
| 8 | **Kiểm tra bảng kiểm soát/BPD, phát hiện sai sót, nhắc KSVKL điều hành** (cả 4 cơ sở) | `SURV_SCAN`, `CONFLICT_CHECK` tồn tại | **THIẾU ở PLC** — cả hai mã hiện dồn **toàn bộ** cho EC |
| 9 | **Theo dõi tình hình, lưu lượng hoạt động bay** (cả 4 cơ sở) | `TRAFFIC_COUNT_MONITOR` | **Có mã, đúng** |
| 10 | **Ghi chép/điều chỉnh số liệu hiệp đồng lên BPD, cập nhật BPD điện tử** (cả 4 cơ sở) | — | **THIẾU** — thao tác bắt buộc sau **mỗi** lần hiệp đồng |
| 11 | **Áp dụng phương thức ứng phó khi ra đa/VHF/CNS hỏng** (cả 4 cơ sở) | `SYSTEM_DEGRADED` | **Có mã, đúng** |
| 12 | **Hiệp đồng với chỉ huy bay quân sự** (TSN TWR 2.5.6; TSN GCU 2.5.8; NB TWR/GCU 2.6.10) | `MILITARY_COORD` | **Có mã** — nhưng chỉ đúng cho **TWR/GCU**. Mô tả nhiệm vụ PLC của **APP TSN, APP NB, ACC HCM, ACC HAN đều KHÔNG NÊU** hiệp đồng quân sự ⇒ gán `MILITARY_COORD` cho PLC của APP/ACC là **có thể THỪA, cần xác nhận**. (Riêng Nội Bài, mục 2.2.2 tr.13 giao việc này cho **Trực Kíp trưởng**: *"Đảm nhiệm vai trò là kíp trưởng HKDD chịu toàn bộ trách nhiệm… trong công tác hiệp đồng với chỉ huy bay quân sự"*) |
| 13 | **Khai thác AMAN/DMAN**: đưa chuyến bay từ "Non-sequenced" vào Timeline, `re-route`/`change STAR`, `additional spacing`, phối hợp FDO cập nhật STAR (NB 2.6.4 & 2.6.10; HAN 2.7.4; HAN PB09) | — | **THIẾU — nhóm lớn nhất bị bỏ sót** |
| 14 | **Hiệp đồng chế độ sử dụng đường CHC với APP** (NB TWR/GCU 2.6.10) | `RUNWAY_SEQUENCE` tồn tại | **THIẾU ở PLC** |
| 15 | **Hiệp đồng với Delivery về SID, độ cao, thứ tự cất cánh** (TSN TWR 2.5.6; NB 2.6.10) | — | **THIẾU** |
| 16 | **Hiệp đồng với GCU thứ tự cất cánh, đường lăn** (TSN TWR 2.5.6) | `AIRPORT_SURFACE_FEEDBACK` tồn tại (chỉ gán cho GCU) | **THIẾU ở PLC của TWR** |
| 17 | **Hiệp đồng lại huấn lệnh đường dài với ACC khi chậm > 30 phút** (NB 2.6.10) | — | **THIẾU** |
| 18 | **Cung cấp ARO/AIS giờ cất/hạ cánh thực tế** (TSN TWR: khi SMR-ASMGCS không tự cập nhật; NB: chậm nhất 03 phút sau cất/hạ cánh) | — | **THIẾU** |
| 19 | **Thông báo Đội đánh tín hiệu giờ dự kiến hạ cánh (≤ 20 phút trước)** (NB 2.6.10) | — | **THIẾU** |
| 20 | **Hiệp đồng/đối chiếu vị trí đỗ với Cảng; nhập vị trí đỗ lên BPD theo SMIS; cập nhật kế hoạch sân đỗ** (NB 2.6.10); **"Lấy bến đỗ"** (TSN GCU 2.5.8) | — | **THIẾU** |
| 21 | **Hiệp đồng khai thác tầm nhìn hạn chế (LVP)** (NB 2.6.10) | — | **THIẾU** |
| 22 | **Hiệp đồng bảo đảm chuyến bay chuyên cơ, chuyên khoang** (TSN TWR 2.5.6; NB 2.6.10) | — | **THIẾU** |
| 23 | **Hiệp đồng với cơ quan dịch vụ mặt đất về thi công, di chuyển, tình trạng thiết bị** (TSN TWR; NB) | — | **THIẾU** |
| 24 | **Hiệp đồng Cảng vụ / Sở chỉ huy khẩn nguy về khẩn nguy, an ninh, y tế** (TSN TWR; NB) | — | **THIẾU** |
| 25 | **Hiệp đồng/thông báo tin tức với các hãng hàng không** (TSN TWR; NB) | — | **THIẾU** |
| 26 | **Hiệp đồng với xe dẫn (Follow me)** (TSN GCU 2.5.8) | — | **THIẾU** |
| 27 | **Quan sát liên tục, phát hiện người/động vật/phương tiện/vật ngoại lai vi phạm đường CHC** (TSN TWR 2.5.6; NB 2.6.10) | `RUNWAY_VISUAL_SCAN` (thêm 27/12/2026, đơn giá 0,0 s) | **THIẾU ở PLC** — mã mới chỉ gán cho **TWR-EC**. MANOP nói **PLC của TWR cũng phải nhìn đường CHC** |
| 28 | **Kiểm soát người và phương tiện mặt đất trong sân đỗ** (NB 2.6.10) | `AIRPORT_SURFACE_FEEDBACK` tồn tại | **THIẾU ở PLC** |
| 29 | **Soạn/phát hành bản tin ATIS** (TSN TWR 2.5.6, khi kíp trưởng phân công) | — | **THIẾU** |
| 30 | **Báo cáo Kíp trưởng** (bất thường, khẩn nguy, hỏng hóc, yêu cầu ngoài thẩm quyền) (cả 4 cơ sở) | — | **THIẾU** |
| 31 | **Nhận ca / giao ca / bàn giao vị trí trực** (NB 2.6.10; HCM 2.7.5 qua 2.7.4; HAN 2.7.4) | — | **THIẾU** (tải không theo lưu lượng — có thể cố ý bỏ, nhưng nên ghi rõ) |
| 32 | **Xử lý tình huống khẩn nguy/bất thường**: xác định hướng xử lý, hiệp đồng các cơ quan, báo cáo kíp trưởng (TSN; NB 4.13.1(2)(c) tr.97; HCM 4.8.4(3) tr.202; HAN PB09 ~20 loại tình huống) | `SYSTEM_DEGRADED` chỉ phủ phần **hỏng thiết bị** | **THIẾU phần lớn** — y tế, an ninh, xả nhiên liệu, GNSS, tro núi lửa, RA/va chạm… đều không có mã |
| 33 | **Tạm dừng công việc khác để tập trung trợ giúp EC khi khẩn nguy** (cả 4 cơ sở, ghi chú cuối mục) | — | **THIẾU** — đây là quy tắc **ưu tiên**, mô hình cộng tuyến tính không diễn đạt được |

**Tổng kết đối chiếu: trong 33 nhóm nhiệm vụ MANOP giao cho PLC, chỉ 4 nhóm có
mã đúng và chạy được** (`HANDOFF_COORD`, `TRAFFIC_COUNT_MONITOR`,
`SYSTEM_DEGRADED` một phần, `MILITARY_COORD` ở TWR/GCU), **1 nhóm có mã nhưng
đếm bằng 0** (`CROSS_SECTOR_COORD`), **1 nhóm có thể thừa** (`MILITARY_COORD`
ở APP/ACC), và **27 nhóm không có mã nào**.

---

## 4. Việc 3 — Đề xuất xử lý `HANDOFF_COORD`

### 4.1 Đề xuất chính: **GIỮ**, không bỏ

Căn cứ, theo thứ tự sức nặng:

1. MANOP **đang hiệu lực** giao đích danh việc này cho PLC, **kể cả khi làm bằng
   BPD điện tử**: *"KSVKL hiệp đồng thực hiện việc hiệp đồng chuyển giao kiểm
   soát"* (ACC Hà Nội PB07 Phụ lục 13, tr.206).
2. AIDC **chỉ phủ ranh giới FIR**. Chuyển giao nội bộ giữa các phân khu ACC và
   chuyển giao ACC↔APP↔TWR — tức **phần lớn** số lần chuyển giao của một phân
   khu — hoàn toàn **ngoài** phạm vi AIDC.
3. Cả cụm Tân Sơn Nhất **vẫn thoại qua VCCS** (§2.5a). MANOP TSN **không có chữ
   AIDC nào**.
4. Ngay cả khi nhận bằng AIDC, PLC vẫn phải thao tác `FPL Action` → `EST` →
   điền giờ/mực bay/SSR Code → `UPDATE` (ACC HCM PB08 tr.211). Chi phí **không
   phải 0**.

### 4.2 Chỗ sai thật sự: một đơn giá cho ba cơ chế

MANOP mô tả **ba cơ chế chuyển giao khác hẳn nhau về thao tác**, nhưng
`HANDOFF_COORD` tính cả ba bằng **15,0 giây/lần**:

| Cơ chế | Cặp cơ sở áp dụng | Thao tác theo MANOP | Căn cứ |
|---|---|---|---|
| **A. Thoại qua VCCS** | APP TSN↔ACC HCM; APP TSN↔TWR TSN; TWR↔GCU 1; GCU 1↔GCU 2; APP PQ↔TWR PQ; APP TSN↔TWR LT | Gọi + đọc hướng bay/mực bay/cự ly/thứ tự/phương thức tiếp cận + bên kia nhắc lại | TSN đoạn `[2177-2247]` |
| **B. BPD điện tử (trong cùng hệ thống ATM)** | ACC HAN↔APP NB; APP NB↔TWR NB; ACC HAN↔6–7 TWR địa phương; **các phân khu trong ACC HAN** | Nhấp XFL + chọn FL → bên nhận chấp thuận **hoặc đề nghị FL khác** → xác nhận bằng đổi màu | HAN PB07 PL.13 tr.205–206; NB PB04 PL.7 tr.189–190 |
| **C. Điện văn AIDC** | **ACC HAN↔ACC HCM**; HCM↔Singapore; HAN↔Sanya/Nanning/Vientiane | Điện văn tự động + PLC đọc `AIDC in`/`AIDC out` trên BPD + thao tác `EST`/`UPDATE` trên hệ thống ATM | HCM PB08 tr.211/213/214, 546; HAN PB07 tr.126 |

Chi phí thao tác xếp hạng theo mô tả MANOP: **A > B > C**. Mức chênh lệch cụ
thể: **MANOP KHÔNG NÊU** — không tài liệu nào cho thời lượng.

### 4.3 Hai điểm MANOP nêu mà mô hình hiện **bỏ sót theo chiều tăng**

Nếu chỉ hạ `baseEffortSec` thì sẽ bỏ qua hai điều ngược chiều:

1. **Tự động bị tắt đúng lúc tải cao.** ACC HCM PB08 tr.212: *"trong trường hợp
   **cường độ bay cao** thì giữa ACC HCM và TMC TSN **không áp dụng tự động
   chuyển giao** nhận dạng giám sát ATS"*. Nghĩa là đơn giá/lần **không phải
   hằng số** — nó **tăng** khi lưu lượng tăng. Một con số phẳng sẽ **hạ thấp
   đỉnh**.
2. **Hỏng AIDC đẩy tải lên, không phải xuống.** ACC Hà Nội PB09 `table 132`:
   *"Chuyển sang hiệp đồng thoại; **xác minh từng chuyến bay**, mực bay, giờ,
   điểm chuyển giao và điều kiện đặc biệt; **không giả định điện văn tự động đã
   được chấp thuận**"* — chủ trì: **PLN**. Mô hình hiện không có tương tác
   `SYSTEM_DEGRADED` × `HANDOFF_COORD`.

### 4.4 Ba phương án — người dùng quyết

**Không đề xuất con số.** Đơn giá 15,0 giây hiện tại mang
`evidenceLevel: "assumed"`, `source: "system_seed"` — tức **chưa từng được đo**.
Thay nó bằng một con số khác cũng chưa được đo thì không cải thiện độ tin cậy,
chỉ đổi hướng sai số.

| | Phương án | Việc phải làm | Rủi ro |
|---|---|---|---|
| **PA1** *(đề xuất)* | **Tách `HANDOFF_COORD` theo cơ chế** thành 3 mã: thoại / BPD điện tử / AIDC, mỗi mã một `baseEffortSec` riêng; gán theo **cặp cơ sở** đúng bảng §4.2 | (a) Người dùng cung cấp 3 thời lượng (hoặc xác nhận "chưa đo" ⇒ đặt 0,0 như `RUNWAY_VISUAL_SCAN`); (b) `atwi_analyzer.py` phải **phân loại từng lần chuyển giao theo cặp cơ sở** — hiện **chưa làm được**, luật đếm chỉ khớp chuỗi lệnh | Phải sửa bộ đếm, không chỉ sửa bảng đơn giá |
| **PA2** | **Giữ một mã, hạ `baseEffortSec`** xuống giá trị pha trộn | Người dùng cho một con số | **Che mất** việc TSN vẫn hoàn toàn bằng thoại; làm ATWI của TSN **thấp giả** |
| **PA3** | **Giữ nguyên 15,0 s**, ghi chú rõ là **cận trên** cho cặp có AIDC/BPD điện tử và **cận dưới hoặc đúng** cho cặp thoại | Chỉ sửa `notes` trong `atwi_task_index.json` | Không cải thiện độ chính xác, nhưng **không tạo sai số mới** |

**Nếu chọn đổi `baseEffortSec`:** cần người dùng xác nhận **ba** con số, không
phải một — và nói rõ con số đó là **đo** hay **ước lượng chuyên gia**. Nếu là
ước lượng, nên ghi `evidenceLevel: "expert_estimate"` kèm `canXacNhan: true`
thay vì để `assumed`/`system_seed` như hiện nay.

### 4.5 Phép đo cần làm **trước** khi quyết (chưa chạy — theo ràng buộc)

Để biết AIDC thực sự chạm tới bao nhiêu phần trăm tải PLC, cần đếm **tỷ lệ số
lần chuyển giao cắt qua ranh giới FIR HN–HCM** trên tổng số lần chuyển giao,
theo từng phân khu. Dữ liệu hiện có **không tách theo cặp cơ sở** nên con số
này **chưa tồn tại**. Đề xuất: làm sau khi 29 ngày mô phỏng chạy xong, không
chạy thêm bây giờ.

Dự đoán định tính từ MANOP (không phải phép đo): tỷ lệ này **nhỏ** với phân khu
ACC nội địa — một phân khu như Phân khu 4 ACC Hà Nội chủ yếu chuyển giao sang
phân khu kế cận và xuống APP, cả hai đều thuộc cơ chế **B**, không phải **C**.

### 4.6 Kèm theo: `CROSS_SECTOR_COORD`

Phát hiện này **độc lập với AIDC** nhưng cùng khối:

- MANOP của **cả bốn cơ sở** đều có câu *"Thực hiện việc hiệp đồng với các phân
  khu của ACC …, cơ sở ATS liên quan"* ⇒ nhiệm vụ **có thật, có văn bản**.
- `atwi_task_index.json` khai `CROSS_SECTOR_COORD` = 18,0 s và mọi vị trí PLC
  đều mang mã này.
- `WebATM/server/atwi_analyzer.py` **không có `CROSS_SECTOR_COORD` trong
  `patterns` (dòng ~270–280) lẫn trong `window_counts` (dòng ~327)** ⇒ mã này
  **không bao giờ được đếm**, đóng góp **đúng 0,0 giây** trên toàn bộ **53** vị
  trí mang nó (37 trong số đó là vị trí `-plc`).

Đây là **ô trống đã khai báo**, không phải phép đo bằng 0 — giống hệt tình
trạng của `RUNWAY_VISUAL_SCAN`. **Đề xuất: ghi `chuaDoDuoc: true` + `canXacNhan:
true` vào `atwi_task_index.json` cho mã này** để không ai đọc nhầm, **và chỉ làm
sau khi người dùng đồng ý** — tài liệu này không sửa gì.

Hệ quả cho tranh luận về `HANDOFF_COORD`: hiện `HANDOFF_COORD` **gánh toàn bộ**
phần hiệp đồng của PLC vì bốn nhóm hiệp đồng khác (#2–#5 trong bảng §3.8) đều
bằng 0. Con số ~41% vì thế **không phải** "PLC dành 41% thời gian gọi điện
chuyển giao" mà là "41% là **tất cả những gì mô hình đếm được** của một vị trí
mà MANOP giao 33 nhóm nhiệm vụ". Hạ đơn giá `HANDOFF_COORD` mà không lấp 27
nhóm còn lại sẽ làm tải PLC **sai lệch xa hơn**, chứ không gần hơn.

---

## 5. Tổng hợp "MANOP KHÔNG NÊU"

1. **TSN (PB05 và PB04)**: không nhắc tới AIDC — **0 lần**. Không biết APP TSN
   có nằm trong lộ trình AIDC nào không.
2. **Nội Bài (PB04)**: không nhắc tới AIDC — **0 lần**.
3. **Cả 9 tài liệu**: không nhắc tới **OLDI**, và **không liệt kê tên loại điện
   văn AIDC** (ABI/ACT/CDN/LAM/MAC/REV). Nội dung phương thức AIDC nằm ở các
   Quyết định của Cục HKVN (1115, 1516, 2302, 3071) — **chưa có bản nào trong
   kho tài liệu đã rà**.
4. **Không tài liệu nào** nêu AIDC có **thay thế hoàn toàn** hiệp đồng thoại hay
   không; MANOP chỉ viết *"bằng AIDC **hoặc** mạch liên lạc thoại"*.
5. **Không tài liệu nào** cho **thời lượng** của một lần hiệp đồng chuyển giao —
   bằng thoại, bằng BPD điện tử hay bằng AIDC.
6. **ACC HCM PB08**: chỉ liệt kê AIDC với **Singapore** và **Hà Nội**. Các FIR
   kế cận khác (Phnom Penh, Vientiane, Manila, Kota Kinabalu, Sanya) — **KHÔNG NÊU**.
7. **Nội Bài PB04** (Phụ lục 7) liệt kê **8** cặp dùng BPD điện tử, **ACC Hà Nội
   PB07** (Phụ lục 13) liệt kê **9** (thêm TWR Điện Biên). Tài liệu nào đúng ở
   thời điểm hiện tại — **KHÔNG NÊU**.
8. **Mô tả nhiệm vụ PLC của APP TSN, APP Nội Bài, ACC HCM và ACC Hà Nội đều
   KHÔNG NÊU** hiệp đồng với chỉ huy bay quân sự — việc này chỉ xuất hiện ở PLC
   của **TWR/GCU**, và ở Nội Bài là việc của **Trực Kíp trưởng**.
9. **Trạng thái PB09**: cả `TLKT_ACC_HAN_PB09_HOAN_CHINH_31-07-2026.docx` lẫn
   `Dự-thảo-TLKT-PB-09-ACC-HCM.pdf` đều là **dự thảo chưa có số quyết định**.
   Mọi nội dung chỉ có ở PB09 (PLC trực tiếp thao tác AMAN/DMAN, bảng chủ trì
   `PLN` cho ~20 tình huống bất thường) **chưa có hiệu lực** và được ghi rõ như
   vậy ở §3.7.

---

## 6. Phụ lục — lệnh tái lập

Các tệp tạm nằm trong thư mục scratchpad của phiên, không đưa vào repo. Cách
tái lập:

```python
# PDF: PyMuPDF (cho dấu tiếng Việt đầy đủ)
import pymupdf
d = pymupdf.open(path)
for i in range(d.page_count):
    text = d[i].get_text()     # i+1 = số trang PDF thật

# DOCX: python-docx; "số trang" trong tài liệu này là chỉ số đoạn [n]
import docx
doc = docx.Document(path)
for i, p in enumerate(doc.paragraphs, 1):
    print(f"[{i}] {p.text}")
for ti, t in enumerate(doc.tables, 1):
    ...                        # trích dẫn "table N"
```

Môi trường: `PYTHONUTF8=1 PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe`.

**Bẫy đã gặp, ghi lại để khỏi mất công lần nữa:** quét `OLDI` **không có
word-boundary** cho 13–18 kết quả giả ở MANOP TSN và Nội Bài — toàn bộ nằm
trong chữ *h**oldi**ng* của các mẫu thoại vô tuyến. Phải dùng `\bOLDI\b`.
Tương tự với `ACT`, `EST`, `LAM`, `MAC`, `REV`.
