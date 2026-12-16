# Đánh giá phân khu ACC Hà Nội trước và sau chia tách — 3 khung giờ cao điểm

**Nguồn dữ liệu:** `MRT_gwlan_25112026.pcap` (ASTERIX Cat062 thật, 1,16 GB)
**Bộ KPI:** EUROCONTROL ERNIP Part 1 ed. 3.3 (02/7/2026), đối chiếu đề cương
*2026.11.22 – Tổ chức lại vùng trời ACC HAN* và ba bản vẽ PA1/PA2/PA3

---

## I. Kết luận

> **Lợi ích chính đo được: vị trí bận nhất giảm từ 21–22 xuống 17 tàu bay đồng thời
> (giảm 19–23%)** ở cả ba khung giờ cao điểm. Đo trực tiếp từ quỹ đạo giám sát.
>
> **Về mức phân tầng PK2: PA3 (FL265) là lựa chọn cân đối nhất**, đạt ngưỡng cân
> bằng tải A1 ở 2/3 khung giờ. **PA1 (FL285) bị loại** — thua trên cả hai chỉ tiêu
> quyết định.
>
> Kết quả **trùng khớp với đợt đánh giá trên dữ liệu 05/06/2026** (nguồn khác, ngày
> khác, công cụ khác) — xác nhận độc lập.

> **Cảnh báo về dữ liệu, phải đọc trước khi dùng kết quả:** quỹ đạo giám sát có
> **lệch vị trí hệ thống** (Nội Bài −672 m, Đà Nẵng −96 m, Tân Sơn Nhất −252 m).
> Lệch này **không ảnh hưởng KPI phân khu đường dài** (0,1–1 km so với phân khu
> hàng trăm km) nhưng khiến tàu bay "hạ cánh" lệch tim đường CHC gần 700 m. Ba kịch
> bản đã được sinh lại, ghép đoạn tầm thấp vào hình học phương thức công bố. Chi
> tiết tại Mục III và VI.

---

## II. Nguồn dữ liệu và cách chọn 3 khung giờ

### 2.1. Khảo sát định dạng (làm trước, không giả định)

| Hạng mục | Kết quả |
|---|---|
| Định dạng | pcap chuẩn little-endian, linktype 1 (Ethernet), **không có VLAN tag** |
| Cổng UDP | 5120 → 5201 |
| Nội dung | **Trộn 3 category**: Cat063 (56%), **Cat062 (23%)**, Cat065 (21%) |
| Cấu trúc gói | Mỗi gói UDP chỉ chứa **đúng một** data block — kiểm 200.000 gói, 0 gói nhiều block |
| Phạm vi thời gian | 25/11/2026 08:16:32Z → 26/11/2026 12:33:41Z (**~28 giờ**) |

Xác nhận "mỗi gói một block" là cần thiết: nếu các category trộn trong cùng một gói
thì vòng lặp giải mã (dừng khi gặp category khác 62) sẽ **bỏ sót** dữ liệu.

### 2.2. Khối lượng xử lý

| Hạng mục | Số lượng |
|---|---|
| Gói UDP đọc | 3.806.694 |
| Data block Cat062 | 776.988 |
| Bản ghi giải mã | **10.772.380** |
| Giữ lại trong vùng ACC Hà Nội | **1.860.526 điểm** |
| Loại bỏ | 6.345.704 ngoài bbox · 2.509.184 ngoài 4 phân khu · 54.324 không cao độ · 2.262 tốc độ phi lý |

### 2.3. Chọn 3 khung giờ — và một chỗ dễ sai

Tệp phủ 28 giờ nên **khung giờ đầu (08:00) và cuối (12:00) không trọn giờ**. Nếu để
chung, một giờ 44 phút sẽ bị so ngang với một giờ 60 phút — sai lệch có hệ thống.
**Đã loại hai khung này trước khi chọn.** Cửa sổ 24 giờ: **25/11 12:00 → 26/11 11:00 UTC**.

| Khung giờ UTC | Giờ Việt Nam | Số tàu bay |
|---|---|---|
| **25/11 13:00** | 25/11 20:00 | **196** |
| **26/11 09:00** | 26/11 16:00 | **189** |
| **26/11 02:00** | 26/11 09:00 | **171** |

Ba khung rơi vào ba thời điểm khai thác khác nhau (tối, chiều, sáng) — thuận lợi
kiểm tra tính ổn định của kết luận.

---

## III. Kiểm tra tính toàn vẹn dữ liệu

### 3.1. Giải mã: ĐẠT

Phép kiểm tra **không cần mốc ngoài** — so vị trí (I062/105) với vận tốc báo
(I062/185) trên **949.037 cặp mẫu**:

| Đại lượng | Trung vị | p5 | p95 |
|---|---|---|---|
| (Tốc độ suy từ **vị trí**) / (tốc độ **báo**) | **1,0026** | 0,932 | 1,109 |
| (Hướng suy từ **vị trí**) − (hướng **báo**) | **−0,05°** | −2,32° | +2,44° |

Không sai tỷ lệ, không sai xoay trục → **bộ giải mã Cat062 không có lỗi.**

### 3.2. Nhưng vị trí có lệch hệ thống

Đo lệch ngang so với tim đường CHC kéo dài, 12 km cuối trước ngưỡng, dưới 4000 ft —
**cùng một cách đo cho mọi sân bay**:

| Sân bay | Vĩ độ | Lệch ngang | Tản mát (p5–p95) |
|---|---|---|---|
| **VVNB** | 21,2°N | **−672 m** | 35 m |
| **VVDN** | 16,0°N | **−96 m** | 20 m |
| **VVTS** | 10,8°N | **−252 m** | 77 m |

**Cả ba sân bay đều lệch.** Tản mát chỉ 20–77 m → quỹ đạo rất chuẩn, **cả vệt bị
dịch**, không phải nhiễu đo. Thành phần Bắc **đổi dấu theo vĩ độ** (+641 m ở 21,2°N,
≈0 ở 16,0°N, −576 m ở 10,8°N).

Hai nguồn mốc độc lập tại VVNB **khớp nhau**: tọa độ RW11L công bố (ILS X 11L
Coding) cách tim đường CHC trong sơ đồ KMZ chỉ **8 m** → lỗi **không** nằm ở sơ đồ
sân bay.

> **Một lỗi đo đạc tôi đã mắc và phải đính chính.** Lần đo đầu tôi dùng *khoảng
> cách tới đa giác đường CHC*. Phép đo đó lẫn lộn giữa "đúng trục nhưng còn ở xa"
> và "lệch trục", khiến tôi báo VVDN chỉ lệch 19 m và kết luận **sai** rằng vấn đề
> khu trú ở Nội Bài. Phải đo **lệch ngang so với tim kéo dài** mới đúng.

**Giả thuyết chưa khẳng định được:** nghi sai lệch phép chiếu/quy chiếu của SDPS,
tâm quanh Đà Nẵng. **Ba điểm mốc không đủ** để khẳng định cơ chế hay dựng phép hiệu
chỉnh tin cậy — nên **không áp dụng hiệu chỉnh toàn cục**.

### 3.3. Phạm vi phủ sóng: tiếp cận chót KHÔNG bị mất, nhưng chạm bánh thì có

Đếm điểm theo từng đoạn 2 km cự ly tới ngưỡng:

| Cự ly tới ngưỡng | VVNB 11L | VVDN 35R |
|---|---|---|
| −10…−8 km | 906 điểm / **69 tàu bay** | 280 / 31 |
| −6…−4 km | 954 / **69** | 486 / 31 |
| −2…0 km | 900 / **69** | 466 / 31 |
| **0…+2 km** (trên đường CHC) | **124 / 38** ⬇ | **980 / 45** ⬆ |

**Tiếp cận chót Nội Bài được bắt đầy đủ và liên tục** — 69 tàu bay, mật độ đều suốt
20 km, không có dấu hiệu bị lọc. Cái **mất** là pha **chạm bánh và lăn**: tụt mạnh
ngay tại ngưỡng, trong khi Đà Nẵng vẫn theo dõi qua suốt quá trình xả đà.

Không ảnh hưởng KPI phân khu đường dài; chỉ ảnh hưởng các phân tích cần pha chạm
bánh/lăn.

### 3.4. Kiểm chứng theo thông tin từ đơn vị kỹ thuật

Đơn vị kỹ thuật cho biết ba điều, được kiểm lại bằng số:

> "Tín hiệu ở ACC, bọn em căn chỉnh trên đó" · "Lên phân hệ NB nó lại xử lý lại
> tiếp" · "Capture được nhưng lại không phải Cat62, nó là chuẩn định dạng của Selex"

| Nhận định | Kết quả kiểm | Kết luận |
|---|---|---|
| Luồng này là tín hiệu ở ACC | Toàn tệp chỉ **một SAC/SIC (94/49)** | **Đúng** — một phân hệ, không trộn |
| Không phải Cat062 | **100,000%** data block kết thúc đúng biên (113.698/113.698) | **Không đúng với luồng này** — vẫn là Cat062 chuẩn |
| Định dạng riêng của Selex | **100%** bản ghi có trường SP (Special Purpose), 7–10 octet | **Đúng một phần** — có phần mở rộng riêng |

Phép kiểm cân bằng độ dài là mạnh nhất vì **không cần biết trước định dạng đúng
là gì**: chỉ cần sai một item trong bảng UAP là con trỏ lệch khỏi biên ngay. Sai
0 trên 113.698 block.

Trường SP có tiền tố độ dài nên **bỏ qua an toàn** — và chính phép kiểm cân bằng
chứng minh điều đó. Không có tài liệu định dạng SP nên **không giải mã nội dung**.

**Phát hiện mới, đáng giá nhất:** tâm hệ toạ độ Cartesian (I062/100) nằm ở
**15,99°N 107,00°E — gần Đà Nẵng**, đo từ chính dữ liệu trên 400.000 bản ghi,
không cần mốc mặt đất nào. Đây là lời giải thích vì sao Đà Nẵng lệch ít nhất
(−96 m) còn Nội Bài, cách tâm 593 km, lệch nhiều nhất.

**Nhưng một giả thuyết hấp dẫn đã bị bác bỏ.** Nếu lệch là do "kéo dãn xuyên tâm"
quanh tâm trên, một hệ số duy nhất phải sửa được mọi nơi. Thử hệ số trắc địa
6371,0/6378,137 (không fit từ dữ liệu), tim đường CHC lấy từ sơ đồ sân bay:

| Sân bay | Cự ly tới tâm | Trước | Sau | |
|---|---|---|---|---|
| VVNB 11L | 593 km | −695 m | **−116 m** | tốt hơn |
| VVDN 35R | 129 km | −99 m | **−242 m** | **tệ hơn** |
| VVTS 25L | 572 km | −251 m | **+332 m** | **tệ hơn, đổi dấu** |

1/3 sân bay tốt lên → **bác bỏ**. Nếu chỉ kiểm Nội Bài (−695 → −116 m, giảm 83%)
thì đã kết luận sai rằng đã tìm ra cơ chế. Mọi giả thuyết về cơ chế lệch **phải
kiểm trên cả ba sân bay**.

**Hệ quả thực tế quan trọng nhất:** luồng ta đang dùng là luồng **ACC**, còn căn
chỉnh cho tầm gần nằm ở **phân hệ Nội Bài** — tầng ta không có dữ liệu. Vì vậy
**không nên cố hiệu chỉnh luồng ACC** để dùng cho tầm tiếp cận; hướng đúng là xin
bản capture tại phân hệ Nội Bài. Lưu ý bản đó **không phải Cat062**, nên phải xin
kèm **tài liệu định dạng Selex** trước khi bỏ công viết bộ giải mã mới.

### 3.5. Điều KHÔNG đo được

Đã thử giải mã **I062/290** (tuổi cập nhật theo từng loại cảm biến) để biết track
do PSR/SSR/Mode-S hay ADS-B cập nhật. Không thu được trường nào và số bản ghi giải
mã lại thấp bất thường → **phép đo không tin được, đã bỏ**. Vì vậy **không kết luận
được** cảm biến nào sinh ra lệch vị trí.

---

## IV. Nhóm A — quyết định mức phân tầng Phân khu 2

### A1 — Cân bằng khối lượng công việc 2L/2U (ngưỡng ≤ 1,25)

| Khung giờ | PA1 (FL285) | PA2 (FL245) | PA3 (FL265) |
|---|---|---|---|
| 25/11 13:00 | 1,14 ✅ | 1,29 ❌ | **1,00 ✅** |
| 26/11 02:00 | 1,67 ❌ | **1,00 ✅** | 1,29 ❌ |
| 26/11 09:00 | 1,29 ❌ | 1,33 ❌ | **1,14 ✅** |
| **Số khung đạt** | **0/3** | **1/3** | **2/3** |

### A2 — Thời gian trong mỗi tầng (TB ≥ 5 phút; dưới 3 phút ≤ 10%)

**Cả ba phương án đạt ở cả ba khung giờ.** Thấp nhất 5,9 phút (2U của PA1). Chỉ tiêu
này **không phân biệt được** ba phương án — giống kết quả đợt 05/06/2026.

### A3 — Chuyển giao thêm 2L↔2U (hiện trạng = 0)

| | PA1 | PA2 | PA3 |
|---|---|---|---|
| Gộp 3 khung giờ | 59 lần | 61 lần | 63 lần |

Chênh dưới 7% — **không phân biệt được**. Đây là mức tăng tuyệt đối từ mốc 0 nên
không so trực tiếp với ngưỡng "+20%" của B10.

### A4 — Bay bằng tạm quanh mực phân tầng (CCO/CDO)

| | PA1 (FL285) | PA2 (FL245) | PA3 (FL265) |
|---|---|---|---|
| Gộp 3 khung giờ (114 chuyến qua PK2) | **8,8** /100 chuyến | **0,0** /100 chuyến | **4,4** /100 chuyến |
| Đợt 05/06/2026 (đối chiếu) | 13,0 | 0,5 | 2,6 |

**PA2 vượt trội tuyệt đối.** Thứ tự và độ lớn **trùng với đợt 05/06/2026** trên
nguồn dữ liệu hoàn toàn khác.

> **Cảnh báo cỡ mẫu:** mỗi khung giờ chỉ ~38 chuyến qua PK2, một đoạn bay bằng đã là
> 2,6%. **Chỉ đọc con số gộp 3 khung giờ**, không đọc từng khung.

### A5 — Mực phân tầng không trùng mực bay bằng

| FL245 | FL265 | FL285 | FL305 |
|---|---|---|---|
| **0** | **0** | **0** | **0** |

Không tàu bay nào dùng bốn mực này làm mực bay bằng dài hạn — xác nhận bằng thực
nghiệm khẳng định của đề cương.

### Tổng hợp Nhóm A

| | PA1 (FL285) | PA2 (FL245) | PA3 (FL265) |
|---|---|---|---|
| A1 cân bằng tải | 0/3 ❌ | 1/3 | **2/3 ✅** |
| A2 thời gian trong tầng | đạt | đạt | đạt |
| A4 hiệu quả bay đứng | 8,8 ❌ | **0,0 ✅** | 4,4 |

**PA1 thua cả hai chỉ tiêu quyết định → loại.** Giữa PA2 và PA3 là đánh đổi thật.

---

## V. Nhóm B — chấp thuận phương án 8 phân khu

> **Phân biệt hai đại lượng dễ lẫn:** *thông lượng theo giờ* ≠ *số tàu bay đồng
> thời*. Năng lực công bố 60/52/52/60 theo QĐ 2811 là **thông lượng**.

### Trước khi tách (số đồng thời đỉnh / lượt vào)

| Phân khu | 25/11 13:00 | 26/11 02:00 | 26/11 09:00 | Năng lực |
|---|---|---|---|---|
| PK1 | 20 / 68 | 16 / 51 | 19 / 64 | 60 |
| PK2 | 14 / 41 | 15 / 33 | 12 / 38 | 52 |
| PK3 | 17 / 53 | 16 / 54 | **20 / 60** ⚠ | **52** |
| PK4 | **22** / 79 | **21** / 75 | **22** / 73 | 60 |

PK3 **vượt năng lực công bố** ở khung 09:00 (60 lượt vào/52).

### Lợi ích chính: vị trí bận nhất giảm 19–23%

| Khung giờ | Trước tách | Sau tách | Giảm |
|---|---|---|---|
| 25/11 13:00 | 22 tàu bay | 17 | **−23%** |
| 26/11 02:00 | 21 tàu bay | 17 | **−19%** |
| 26/11 09:00 | 22 tàu bay | 17 | **−23%** |

### B8 — Cân bằng giữa 8 phân khu (ngưỡng ≤ 1,5)

| Khung giờ | Tỷ lệ max/min | Tầng thấp nhất | Tầng cao nhất |
|---|---|---|---|
| 25/11 13:00 | 4,25 | 3L: 4 | 4U: 17 |
| 26/11 02:00 | 2,83 | 3L: 6 | 4U: 17 |
| 26/11 09:00 | 5,67 | 3L: 3 | 3U: 17 |

**Vượt ngưỡng xa — nhưng phải đọc đúng nguyên nhân.** Tỷ lệ bị chi phối bởi **3L gần
như trống** (3–6 tàu bay), **không phải** bởi phân khu nào quá tải (tối đa 14–17,
hoàn toàn trong tầm). ERNIP cảnh báo **quá tải**, không cảnh báo **non tải**. Đây là
câu hỏi về **hiệu quả bố trí nhân lực**, không phải an toàn.

Lặp lại đúng kết quả 05/06/2026 (3L = 7 vs 3U = 20): PK3 chủ yếu quá cảnh tầng cao
nên tách tại FL285 tạo tầng dưới rất nhẹ.

### B15 — Thời gian quá cảnh tối thiểu (tầng trên ≥ 8 phút)

| Khung giờ | 1U | 2U | 3U | 4U | |
|---|---|---|---|---|---|
| 25/11 13:00 | 12,7 | **6,9** | 11,1 | 12,5 | ❌ |
| 26/11 02:00 | 11,9 | 8,9 | 11,5 | 14,1 | ✅ |
| 26/11 09:00 | 14,6 | **7,3** | 11,8 | 12,2 | ❌ |

Chỉ **2U** không đạt, ở 2/3 khung. Nhất quán với bản chất PK2: luồng chủ yếu là tàu
bay đi/đến Nội Bài đang đổi độ cao, không phải quá cảnh.

---

## VI. Ba kịch bản mô phỏng

### 6.1. Bản gốc và bản ghép phương thức

Mỗi khung giờ có hai bản. Bản `_PT` sửa lệch vị trí nêu tại Mục 3.2:

| Kịch bản | Tàu bay | Lệnh MOVE | Ghép phương thức |
|---|---|---|---|
| `HAN_20261125_1300Z.scn` / `_PT` | 167 | 51.679 | 49 tàu bay, 6.343 điểm |
| `HAN_20261126_0200Z.scn` / `_PT` | 155 | 50.077 | 31 tàu bay, 3.847 điểm |
| `HAN_20261126_0900Z.scn` / `_PT` | 168 | 51.547 | 48 tàu bay, 5.867 điểm |

**Cách ghép:** giữ nguyên radar ngoài **25 NM**; trong **12 NM** dùng hoàn toàn hình
học phương thức công bố (8 STAR + 6 SID từ `vvnb_procedures.py`); vuốt tuyến tính ở
giữa. **Chỉ sửa vị trí ngang** — thời điểm, độ cao, tốc độ giữ nguyên.

> **Vì sao 25 NM chứ không phải 30:** đo được VVNB cách ranh giới PK1 gần nhất
> **28,7 NM**. Với 30 NM, vùng ghép sẽ **chạm ranh giới phân khu** — dù độ dịch tại
> đó chỉ còn ~50 m nhờ có vuốt, vẫn có thể làm vài điểm đổi phân khu và lệch KPI.
> Với 25 NM, độ dịch bằng 0 từ 25 NM trở ra, còn 3,7 NM đệm.

### 6.2. Kiểm chứng

**Lệch tim 11L**, đo thẳng trên tệp `.scn` đã sinh:

| Khung giờ | Bản gốc | Bản `_PT` |
|---|---|---|
| 25/11 13:00 | −697 m | **0 m** |
| 26/11 02:00 | −698 m | **0 m** |
| 26/11 09:00 | −697 m | **0 m** |

**Headless** — cả hai bản cho **kết quả giống hệt nhau**, xác nhận chỉ vị trí ngang
thay đổi:

| Khung giờ | Tàu bay | GS trung vị | GS max | Mẫu > 700 kt |
|---|---|---|---|---|
| 25/11 13:00 | **167/167** | 428,1 kt | 678,6 kt | **0 / 95.734** |
| 26/11 02:00 | **155/155** | 432,2 kt | 693,2 kt | **0 / 84.662** |
| 26/11 09:00 | **168/168** | 443,1 kt | 684,7 kt | **0 / 92.746** |

**0 / 273.142 mẫu vượt 700 kt** — xác nhận quy đổi GS → CAS đúng (bẫy từng làm một
loạt kịch bản trước đây bay siêu thanh).

> **Giới hạn của bản `_PT`, đã ghi vào header mỗi tệp:** đoạn trong 25 NM quanh Nội
> Bài **không còn là quỹ đạo radar thật**. Dùng để xem lại trực quan và đánh giá
> hình học phương thức; **không dùng** để đo độ chính xác dẫn đường của tàu bay thật.

### 6.3. Dùng bản nào

| Mục đích | Bản nên dùng |
|---|---|
| KPI phân khu đường dài, đánh giá tách phân khu | **Cả hai đều được** (số liệu giống hệt) |
| Xem lại trực quan, trình bày, kiểm tra hình học SID/STAR | **Bản `_PT`** |
| Phân tích độ chính xác dẫn đường thực tế | **Không bản nào** — dữ liệu có lệch hệ thống |

---

## VII. Hai lỗi phân tích đã phát hiện trong quá trình xử lý

Cả hai lộ ra vì **con số trông sai**, không phải vì phép kiểm tra nào báo lỗi.

### 7.1. Gom theo hô hiệu làm một tàu bay "nhảy" giữa hai phân khu

Lượt vào PK1 = 329 và PK4 = 338 ở khung 09:00 (khung 02:00 chỉ 58/85). Hô hiệu
`KYE4955` thực chất là **hai tàu bay**: ICAO `AC7E18` ở 22,30°N (PK1) và `888217` ở
14,87°N (PK4) — cách nhau **~800 km, bay cùng lúc**, sinh **519 lượt vào giả**. Toàn
tệp có **301 hô hiệu** ứng với nhiều địa chỉ ICAO.

**Sửa:** định danh bằng **địa chỉ ICAO (Mode S)** — có ở 98,9% bản ghi.

### 7.2. Bản tin trùng dấu thời gian làm A4 luôn bằng 0

A4 = 0,0 ở mọi phương án, mọi khung giờ — bất thường. Khoảng cách giữa hai bản tin
liên tiếp trong PK2: **trung vị 0,0 s**, p90 4,0 s, **50% cặp có Δt < 1 s**. Bộ lọc
Δt ≥ 1 s **ngắt đoạn bay bằng** mỗi lần gặp bản tin trùng.

**Sửa:** lấy mẫu về **1 Hz** (đã bỏ 174.756 bản tin trùng).

### 7.3. Kiểm chứng độc lập sau khi sửa

Tính lại toàn bộ số đồng thời đỉnh và chuyển giao bằng **thuật toán khác hẳn** —
lưới thời gian cố định 10 giây với nội suy độ cao, và máy trạng thái trên chuỗi bản
tin gốc (thay cho sweep-line). **Khớp toàn bộ**, lệch tối đa ±1 tàu bay, trên 3
khung giờ × 4 phân khu × 3 phương án.

---

## VIII. Những chỉ tiêu KHÔNG đo được từ dữ liệu giám sát

| Mã | Lý do |
|---|---|
| B1 | FHA/PSSA/Safety Case — hồ sơ |
| B2, B3 | Cần mạng đường bay và phân tích giao cắt |
| **B4, A1(c)** | **Chiếm dụng sóng EC — 2L và 2U chưa tồn tại nên không có vị trí EC để bấm giờ** |
| B7 | Mốc so sánh tính trên 744 khung giờ của 15/4–15/5/2026 |
| B9 | Cần dự báo tăng trưởng đến 2035 |
| B10 | Trọng số phải hiệu chuẩn bằng đo thực tế thời gian hiệp đồng |
| B11 | Hình học — giữ nguyên ranh giới ngang nên = 0, **đạt theo thiết kế** |
| B13, B14 | Mô tả chức năng / định tính |
| B16 | Mô hình — **đạt theo thiết kế** |
| B17, B18, B19 | Văn bản quy trình, kiểm kê, lập luận hồ sơ |

---

## IX. Giới hạn của báo cáo

* **Chỉ một ngày dữ liệu, 3 khung giờ.** Đủ để so sánh tương đối giữa các phương án,
  **không đủ** để kết luận chính thức (ERNIP 6.1.3 tr.136 yêu cầu *"latest data and
  forecasts"*).
* **Chưa chạy kịch bản dự báo 2030 có Gia Bình.** Cơ cấu luồng PK2 sẽ đổi đáng kể.
* **Không có bản vẽ FL305** — đề cương nêu 4 kịch bản, chỉ có 3 bản vẽ.
* **Cỡ mẫu A4 nhỏ** (~38 chuyến/khung giờ qua PK2). Chỉ đọc giá trị gộp.
* **Dữ liệu có lệch vị trí hệ thống chưa giải thích được cơ chế** (Mục 3.2), và chưa
  hiệu chỉnh ở Đà Nẵng / Tân Sơn Nhất.
* Đề cương và ba bản vẽ đều là **dự thảo, chưa ký**.

---

## X. Kiến nghị

1. **Loại PA1 (FL285 cho PK2)** — thua cả hai chỉ tiêu quyết định, nhất quán ở cả
   hai đợt đánh giá trên hai nguồn dữ liệu.
2. **Chọn PA3 (FL265)** nếu ưu tiên tuân thủ ngưỡng cân bằng tải đã công bố.
3. **Cân nhắc PA2 (FL245)** nếu ưu tiên hiệu quả bay theo chiều đứng (CCO/CDO).
4. **Xem lại mức phân tầng riêng cho PK3.** Áp FL285 cho cả PK1/PK3/PK4 tạo tầng 3L
   chỉ 3–6 tàu bay — lãng phí một vị trí trực. Nên tính mức riêng cho PK3, hoặc có
   lịch ghép 3L giờ thấp điểm (phù hợp B17 và ERNIP 6.7.5.3 tr.167).
5. **Báo lệch vị trí cho đơn vị quản lý hệ thống giám sát.** Lệch 672 m tại Nội Bài
   là đáng kể với mọi ứng dụng tầm thấp. Cần đo thêm điểm mốc để xác định cơ chế.
6. **Trước khi chốt:** chạy lại trên khung 15/4–15/5/2026, bổ sung kịch bản 2030 có
   Gia Bình, và rà soát định tính với kiểm soát viên đang trực (B22).

---

## XI. Tệp và cách tái lập

| Tệp | Vai trò |
|---|---|
| `_01_giai_ma_pcap.py` | Giải mã 1,16 GB theo luồng → CSV + phân bố giờ |
| `kpi_rules.json` | Ngưỡng KPI, điều khoản nguồn ERNIP, chỉ tiêu không đo được |
| `_02_tinh_kpi.py` | Tính KPI 3 khung giờ, trước/sau tách |
| `_03_kiem_chung_doc_lap.py` | Kiểm chứng độc lập (lưới 10 s + máy trạng thái) |
| `_04_sinh_kich_ban.py` | Sinh 3 kịch bản bản gốc |
| `_05_chay_headless.py` | Chạy headless bản gốc |
| `_07_ghep_phuong_thuc.py` | Sinh 3 kịch bản bản `_PT` (ghép phương thức công bố) |
| `_08_chay_headless_PT.py` | Chạy headless bản `_PT` |
| `ket_qua_toan_ven.json` | Kết quả kiểm tra toàn vẹn dữ liệu |
| `_06_xuat_word.js` | Xuất báo cáo Word từ các tệp kết quả |

```bash
cd "FTS Server"
.venv/Scripts/python.exe scenario/acc_han_3gio_caodiem/_01_giai_ma_pcap.py
.venv/Scripts/python.exe scenario/acc_han_3gio_caodiem/_02_tinh_kpi.py
.venv/Scripts/python.exe scenario/acc_han_3gio_caodiem/_03_kiem_chung_doc_lap.py
.venv/Scripts/python.exe scenario/acc_han_3gio_caodiem/_04_sinh_kich_ban.py
.venv/Scripts/python.exe scenario/acc_han_3gio_caodiem/_05_chay_headless.py
.venv/Scripts/python.exe scenario/acc_han_3gio_caodiem/_07_ghep_phuong_thuc.py
.venv/Scripts/python.exe scenario/acc_han_3gio_caodiem/_08_chay_headless_PT.py
node scenario/acc_han_3gio_caodiem/_06_xuat_word.js
```
