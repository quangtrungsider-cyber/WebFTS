# Trần quy mô của engine Vatm-Engine — phép đo thật

**Ngày đo:** 26/12/2026 · **Bộ đo:** `FTS Server/scenario/_capacity_probe/do_tran_engine.py`
**Số liệu thô:** `FTS Server/scenario/_capacity_probe/ket_qua_do_tran.json` (24 phép đo)

Trước phép đo này, quy mô lớn nhất từng kiểm chứng trong dự án là **196 tàu bay/giờ**
(`FTS Server/scenario/acc_han_3gio_caodiem/`) và **chưa có phép đo nào về trần số tàu bay
đồng thời**. Tài liệu này lấp chỗ trống đó trước khi sinh kịch bản toàn quốc
(~2.090 lần cất/hạ cánh một ngày, 21 sân bay + 2 ACC).

> Con số ~2.090 lần cất/hạ cánh khớp bậc độ lớn với bảng chuyến bay mà dự án vừa dựng
> (`docs/KICH_BAN_TOAN_QUOC_CHUAN_BI.md`): ngày cao điểm 29/11/2026 đếm được **2.253 lượt**
> (`thong_ke.movement_tu_bang_hop_nhat`, đã đối chiếu chéo). Trong 2.844 chuyến của bảng có
> 1.279 chuyến **quá cảnh** không sinh lượt cất/hạ cánh nào — đó là lý do số chuyến lớn hơn
> số lượt.

> **Mọi con số về hiệu năng engine đều đến từ một lần chạy `bs.sim.step()` thật.** Chỗ nào
> là nội suy hay ngoại suy thì ghi rõ. Riêng mục 7B là **đếm trên lịch chuyến bay**, không
> phải đo trong mô phỏng — chỗ đó cũng nói rõ.

---

## 1. Kết luận trước, số liệu sau

| Câu hỏi | Trả lời |
|---|---|
| Trần tàu bay đồng thời còn dùng được (tỷ lệ thời gian thực ≥ 1)? | **Từ 1.900 đến dưới 2.000 tàu bay** — đo trực tiếp: 1.900 → **1,092×** (đo hai lần, lần kia 1,064×), 2.000 → **0,974×** |
| Engine có sập ở quy mô lớn không? | **Không.** 24/24 phép đo, 0 lần sập, tới tận 3.200 tàu bay. Quá ngưỡng thì chỉ **chậm dần**, không vỡ |
| Kịch bản toàn quốc: một tệp hay tách? | **MỘT TỆP DUY NHẤT.** Đỉnh thật đo được ở FIR Hà Nội là 280 tàu bay đồng thời; bảng chuyến bay toàn quốc của dự án cho 142 — còn cách trần 1.900 từ **7 đến 13 lần** |
| Nút cổ chai nằm ở đâu? | **Phát hiện xung đột `STATEBASED`**, chi phí O(N²) thuần: `148,9 µs × N²` cho mỗi 600 s giờ mô phỏng. Tắt nó đi thì 3.200 tàu bay vẫn chạy **14,6×** |

---

## 2. Cấu hình máy đo

Ghi lại để lần sau so sánh được. Đây là **máy dev kiêm máy production** của dự án —
dịch vụ WebFTS (cổng 8082/11000/11001) vẫn chạy nền trong suốt phép đo, nên các con số
dưới đây là **điều kiện khai thác thật**, không phải điều kiện phòng thí nghiệm.

| Hạng mục | Giá trị |
|---|---|
| CPU | 12th Gen Intel Core i5-12500 — 6 nhân vật lý / 12 luồng, 3,0 GHz |
| RAM | 31,69 GB (lúc bắt đầu đo còn trống ~10,9 GB) |
| Hệ điều hành | Windows 11 Pro 10.0.26300 |
| Python | 3.14.7 (`.venv` của dự án) |
| `performance_model` | `bada` (xác nhận trong từng tiến trình con) |
| `simdt` | 0,05 s → 12.000 bước cho 600 s giờ mô phỏng |
| `asas_dt` | 1,0 s → phát hiện xung đột chạy **mỗi 20 bước** |
| RPZ / HPZ / DTLOOK | 5,0 NM / 1.000 ft / 300 s (đo lại trong engine, không giả định) |
| `cstatebased` (bản C) | **KHÔNG biên dịch** — engine dùng bản NumPy thuần |
| Hàm `geo` bản C | **KHÔNG biên dịch** — `Using Python-based geo functions` |

Hai dòng cuối quan trọng: **toàn bộ trần đo được là trần của bản NumPy thuần.**
Nếu sau này biên dịch `bluesky/traffic/asas/src_cpp` thì trần sẽ khác, và phép đo này
phải chạy lại.

---

## 3. Thiết kế phép đo

Kịch bản thăm dò là **tổng hợp**, không bám phương thức bay thật — mục tiêu là đo
**tải tính toán**, không phải tính đúng đắn khai thác.

- N tàu bay A320 rải đều trên lưới `ceil(√N) × ceil(N/ceil(√N))` trong vùng
  lat 8–23 / lon 102–110 (vùng trời Việt Nam).
- Mỗi tàu một **hướng bay riêng** (quạt đều 360°/N + nhiễu loạn có seed) và một
  **mực bay** trong dải FL200–FL350 bước 1.000 ft. CAS 280 kt.
- `CDMETHOD STATEBASED`, `RESO OFF`, `DTLOOK 300`. `DTMULT` đặt đúng mốc `00:00:00.00`.
- Mô phỏng **600 giây giờ mô phỏng**; ngân sách **600 giây thời gian thực** mỗi mức,
  quá thì cắt và ghi lại đã tới được bao nhiêu giây mô phỏng.
- Mỗi mức N chạy trong **một tiến trình con riêng** (`subprocess`) — một lần sập không
  giết cả bộ đo, và RAM đỉnh đo được là của riêng tiến trình đó.
- RAM đỉnh lấy bằng `K32GetProcessMemoryInfo` (`PeakWorkingSetSize`). `psutil` **không
  có** trong `.venv` của dự án; `tracemalloc` thì **bỏ sót buffer của NumPy** nên không
  dùng được cho phép đo này.

**Ba chế độ** chạy song hành để tách được chi phí:

| Mã | Nội dung | Dùng để |
|---|---|---|
| `CD` | `STATEBASED`, hướng/mực xếp theo chỉ số ô lưới | Phép đo chính |
| `NOCD` | `CDMETHOD OFF`, cùng bố trí | Đối chứng — tách chi phí phát hiện xung đột khỏi chi phí cập nhật tàu bay |
| `CDR` | `STATEBASED`, hướng và mực bay **xáo trộn có seed** | Vì chế độ `CD` cho **0 cặp xung đột ở mọi mức N** (xem mục 6) |

**Bẫy engine đã tránh** (theo `HUONG_DAN_TAO_KICH_BAN.md` mục 4.1/4.5):
`IC _capacity_probe/<TÊN>` không có tiền tố `scenario/` thừa; `DTMULT` đúng mốc 0;
**không xoá tàu bay nào** trong lúc đo (tàu không có lộ trình, `LNAV`/`VNAV OFF`, nên
không bao giờ tới waypoint cuối — tránh sạch bẫy `ntraf → 0` làm `step()` văng
`ValueError`); chạy headless riêng, không trong tiến trình Flask; đường dẫn truyền qua
biến môi trường với `PYTHONUTF8=1`.

---

## 4. Bảng số liệu

`ty_le` = giây mô phỏng ÷ giây thời gian thực. `≥ 1` nghĩa là engine theo kịp đồng hồ thật.

### 4.1 Phép đo chính — `CDMETHOD STATEBASED`

| N | wall-clock (s) | simt đạt (s) | **tỷ lệ thời gian thực** | RAM đỉnh (MB) | bước/giây | bước trung vị (ms) | bước p95 (ms) | bước max (ms) | Sập? |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| 50 | 7,93 | 600 | **75,71×** | 263 | 1.514 | 0,55 | 1,08 | 3,13 | không |
| 100 | 8,50 | 600 | **70,57×** | 264 | 1.411 | 0,57 | 1,65 | 3,08 | không |
| 200 | 14,56 | 600 | **41,21×** | 264 | 824 | 0,83 | 5,17 | 17,5 | không |
| 400 | 33,16 | 600 | **18,09×** | 266 | 362 | 0,81 | 33,1 | 71,9 | không |
| 800 | 111,32 | 600 | **5,39×** | 378 | 108 | 1,18 | 136,7 | 340,5 | không |
| 1600 | 402,68 | 600 | **1,49×** | 810 | 29,8 | 1,72 | 586,5 | 900,0 | không |
| **1900** | 549,24 | 600 | **1,092×** | 1.045 | 21,8 | 1,95 | 817,0 | 1.076,9 | không |
| **2000** | 600,71 | **585** (cắt) | **0,974×** | 1.130 | 19,5 | 2,10 | 929,6 | 1.243,7 | không |
| 2400 | 600,02 | **407** (cắt) | **0,678×** | 1.527 | 13,6 | 2,46 | 1.336,8 | 2.005,9 | không |
| 3200 | 600,76 | **230** (cắt) | **0,383×** | 2.528 | 7,7 | 3,32 | 2.390,3 | 3.068,1 | không |

Ba mức bị cắt ghi nguyên văn trong JSON, ví dụ N=3200:
`"qua cham, da cat o 230.0 giay mo phong (ngan sach 600 s thoi gian thuc)"`.
Tỷ lệ thời gian thực của các mức bị cắt vẫn là **số đo hợp lệ** — chỉ là đo trên
quãng giờ mô phỏng ngắn hơn.

### 4.2 Đối chứng — `CDMETHOD OFF` (cùng kịch bản, cùng số tàu bay)

| N | wall-clock (s) | tỷ lệ thời gian thực | RAM đỉnh (MB) | bước trung vị (ms) | bước p95 (ms) |
|---:|---:|---:|---:|---:|---:|
| 50 | 7,49 | 80,09× | 263 | 0,54 | 0,96 |
| 100 | 8,22 | 73,03× | 263 | 0,59 | 1,07 |
| 200 | 8,95 | 67,00× | 263 | 0,65 | 1,14 |
| 400 | 11,66 | 51,46× | 263 | 0,85 | 1,47 |
| 800 | 15,37 | 39,04× | 264 | 1,15 | 1,98 |
| 1600 | 21,49 | 27,92× | 263 | 1,66 | 2,46 |
| 1900 | 23,87 | 25,14× | 263 | 1,86 | 2,72 |
| 2000 | 28,73 | 20,88× | 263 | 2,11 | 3,77 |
| 2400 | 31,22 | 19,22× | 264 | 2,42 | 3,66 |
| 3200 | 40,97 | **14,64×** | 264 | 3,18 | 4,70 |

**3.200 tàu bay không bật phát hiện xung đột vẫn chạy nhanh hơn thời gian thực 14,6 lần,
và RAM không nhúc nhích khỏi 264 MB.** Toàn bộ trần nằm ở phát hiện xung đột.

### 4.3 Chế độ `CDR` — có xung đột thật

| N | cặp xung đột đỉnh | tỷ lệ (CDR) | tỷ lệ (CD) | RAM CDR / CD (MB) |
|---:|---:|---:|---:|---:|
| 200 | 12 | 34,99× | 41,21× | 264 / 264 |
| 400 | 26 | 15,07× | 18,09× | 267 / 266 |
| 800 | 90 | 5,10× | 5,39× | 377 / 378 |
| 1600 | 308 | **1,42×** | **1,49×** | 809 / 810 |

**Kết luận: xung đột thật không làm engine chậm thêm đáng kể.** Chi phí nằm ở phép toán
ma trận N×N — có xung đột hay không cũng phải tính hết. Phần Python thuần (dựng
`confpairs`, `frozenset` từng cặp, hiệu tập hợp) **không** là nút cổ chai, và RAM không
đổi dù có 308 cặp xung đột.

> **Đọc bảng này cẩn thận — hai cột tỷ lệ đo ở hai phiên khác nhau.** Máy đo là máy dev
> kiêm production nên tải nền thay đổi giữa các phiên. Đo lặp lại cho thấy mức dao động:
> N=1900 cho **1,064×** rồi **1,092×** (±1,3 %); nhưng N=200 chế độ CDR cho **46,84×**
> rồi **34,99×** (−25 %). Quy luật: **N càng nhỏ, phép đo càng nhiễu** — ở N nhỏ phép
> chạy chỉ mất vài giây nên tải nền chiếm tỷ trọng lớn; ở N lớn phép chạy bị giới hạn bởi
> CPU nên ổn định. Chênh lệch CDR/CD ở N=1600 (−4,6 %) **nằm trong dải nhiễu này**, nên
> kết luận ở trên dựa vào mức N=1600 (ổn định nhất) chứ không dựa vào các mức N nhỏ.
> Hệ quả thực tế: **đừng rút kết luận hiệu năng từ các mức N ≤ 400 của bảng 4.1/4.2** —
> sai số ở đó tới hàng chục phần trăm.

---

## 5. Nút cổ chai: O(N²) đúng nghĩa sách giáo khoa

Lấy `wall_CD = wall(STATEBASED) − wall(OFF)` (chuẩn hoá về 600 s mô phỏng với các mức bị cắt):

| N | wall_CD (s) | **wall_CD / N² (µs)** |
|---:|---:|---:|
| 200 | 5,6 | 140,1 |
| 400 | 21,5 | 134,4 |
| 800 | 96,0 | 149,9 |
| 1600 | 381,2 | 148,9 |
| 1900 | 525,4 | 145,5 |
| 2000 | 587,4 | 146,8 |
| 2400 | 853,3 | 148,1 |
| 3200 | 1.526,2 | 149,0 |

Hằng số **134–150 µs/N²** giữ nguyên qua **hệ số 16 lần về N** (200 → 3.200), và bám sát
**≈ 149 µs** ở mọi mức N ≥ 800 (nơi phép đo ổn định — xem ghi chú nhiễu ở mục 4.3). Đúng
O(N²), không có bậc ẩn nào khác. Hệ số khi N gấp đôi: ×3,84 · ×4,46 · ×3,97 — đều quanh 4.

Vì sao: `bluesky/traffic/asas/statebased.py` dựng khoảng **25–29 ma trận N×N** mỗi lần
gọi `detect()` (`qdr`, `dist`, `dx`, `dy`, `du`, `dv`, `tcpa`, `dcpa2`, `tinhor`,
`touthor`, `dalt`, `dvs`, `tcrosshi`, `tcrosslo`, …), và `detect()` chạy **mỗi 1 giây
giờ mô phỏng** (`asas_dt = 1.0`) → **600 lần** cho một lần chạy 600 s.

Điều này cũng giải thích **phân bố thời gian bước rất lệch**: ở N=1600, trung vị
**1,72 ms** nhưng p95 **586,5 ms** — 19/20 bước chỉ cập nhật tàu bay, bước thứ 20 gánh
cả phép phát hiện xung đột. Khi chẩn đoán hiệu năng, **đừng nhìn thời gian bước trung
bình** — nó che mất đúng cái tốn kém.

RAM cũng bám N²: 264 MB nền + ~`8 byte × 29 × N²`. Đo được 2.528 MB ở N=3200
(`3200² × 8 × 29 = 2,4 GB`, khớp).

---

## 6. Một bẫy đo đạc đã sập và đã sửa

Vòng đo đầu tiên cho **0 cặp xung đột ở mọi mức N, kể cả 1.600 tàu bay**. Con số đó
trông "sạch" nhưng là **dấu hiệu hỏng**: nó có nghĩa toàn bộ nhánh lập danh sách xung
đột chưa hề được chạy, nên phép đo chỉ bao phủ một nửa engine.

Nguyên nhân: hướng bay gán theo công thức `i × 360/N` **đơn điệu theo chỉ số ô lưới**.
Mực bay gán theo `i % 16` nên hai tàu cùng mực bay cách nhau 16 (hoặc 80) đơn vị chỉ số
— tức lệch hướng chỉ 3,6°–18°. **Tàu cùng mực bay gần như bay song song, không bao giờ
hội tụ.** Thêm nữa, tàu ở ô kề nhau lệch đúng 1.000 ft = đúng bằng HPZ, rơi vào nhánh
`dvs = 0` sinh `nan` trong `statebased.py` → tự loại khỏi xung đột.

Sửa bằng chế độ `CDR`: xáo trộn cả hướng bay lẫn mực bay bằng seed cố định. Kết quả:
12 → 308 cặp xung đột theo N, và mục 4.3 chứng minh được (chứ không phải giả định)
rằng chi phí này không đáng kể.

> Bài học hợp với mục 4.4 của `HUONG_DAN_TAO_KICH_BAN.md`: khi một phép đo cho ra con số
> tròn trịa đáng ngờ (ở đây là số 0), hãy nghi ngờ **phép đo** trước — nhưng phải
> *chứng minh* bằng số liệu, không mặc định vậy.

---

## 7. Đối chiếu với thực tế: 1.900 là nhiều hay ít?

Hai nguồn **độc lập nhau**, cùng tính bằng `_do_dong_thoi_thuc_te.py`
(kết quả: `dong_thoi_thuc_te.json`).

### A. ADS-B thật — FIR Hà Nội, 05/06/2026

Nguồn `vietnam_ats_routes_pack/ADSB 05.6.2026/r72_tracks_20260605/r72_tracks_20260605.csv`,
**4.134.175 bản ghi**; đếm số `flight_id` khác nhau trong từng phút.

| Chỉ số | Số tàu bay đồng thời |
|---|---:|
| **Đỉnh (12:40 UTC)** | **280** |
| p99 | 274 |
| p95 | 268 |
| Trung vị | 229 |

**Cận dưới** — tàu bay không phát bản tin nào trong phút đó sẽ bị bỏ sót — và chỉ là
**FIR Hà Nội** (99,94 % bản ghi là `VVHN`; tệp này hầu như không có `VVHM`). **Chưa đo
FIR Hồ Chí Minh.**

### B. Bảng chuyến bay toàn quốc của chính dự án

`FTS Server/data/kich_ban_toan_quoc_*.json` (do `chuan_bi_kich_ban_toan_quoc.py` sinh —
xem `docs/KICH_BAN_TOAN_QUOC_CHUAN_BI.md`). Tàu bay được coi là đang hoạt động từ
`thoi_diem_tao_s` trong `chiều_dài(chuoi_diem) / 400 kt`.

| Ngày | Số chuyến | Chuỗi điểm TB | **Đỉnh đồng thời** | p95 | Trung vị |
|---|---:|---:|---:|---:|---:|
| 2026-11-29 (**peak**) | 2.844 | 338 NM | **142** (12:12 UTC) | 131 | 92 |
| 2026-11-19 (typical) | 2.660 | 340 NM | 141 (12:00 UTC) | 125 | 88 |

Đây là **đếm trên lịch, không phải đo trong mô phỏng**, và cũng là **cận dưới** vì hai lý
do mà chính bảng đó ghi ra: `chuoi_diem` rất thưa (trung bình ~338 NM, ngắn hơn đường bay
thật) và bảng ghi rõ `"CHUA_CO": "... vận tốc hành trình"` — nên phải mượn quy ước
**400 kt** mà chính script đó đã dùng cho trường
`thoi_diem_tao_nguon = "gio_ha_utc - cu_ly_chuoi/400kt"`.

### Kết luận đối chiếu

Hai nguồn lệch nhau (280 so với 142) vì đo hai thứ khác nhau: ADS-B bắt **mọi** vệt bay
có phát bản tin trong FIR Hà Nội (kể cả ngoài kế hoạch bay), còn bảng chuyến bay chỉ có
các chuyến nạp được từ FPL với chuỗi điểm thưa. **Lấy con số lớn hơn để an toàn: 280.**
Cộng thêm FIR Hồ Chí Minh với giả định bi quan là nó gấp rưỡi Hà Nội thì toàn quốc vào
khoảng **700**, tức còn **cách trần 1.900 gần 3 lần** và chạy ở khoảng **7× thời gian
thực** (nội suy từ hai mức đo thật kề bên: 400 → 18,1× và 800 → 5,39×).

Mốc tham chiếu cũ của dự án — 196 tàu bay/giờ của ACC Hà Nội — nằm giữa mức 100 và 200
của bảng, tức **40–70× thời gian thực**. Phù hợp với việc 3 kịch bản đó chạy trơn.

---

## 8. Khuyến nghị dứt khoát cho kịch bản toàn quốc

### 8.1 Một tệp duy nhất

**Sinh kịch bản toàn quốc thành MỘT tệp `.scn` duy nhất. Không tách theo vùng, không
tách theo khung giờ.**

Lý do định lượng:

1. Đỉnh đồng thời cao nhất trong hai nguồn đối chiếu là **280** (ADS-B thật, FIR Hà Nội);
   bảng chuyến bay toàn quốc của chính dự án chỉ cho **142**. Trần đo được là **1.900**.
   Dự phòng từ **7 đến 13 lần**.
2. Ngay cả khi toàn quốc đạt **800** tàu bay đồng thời — gấp 2,9 lần đỉnh thật đã đo —
   engine vẫn chạy **5,39× thời gian thực** với **378 MB RAM**. Một ngày 24 giờ mô phỏng
   mất khoảng **4,5 giờ** thời gian thực, chạy qua đêm là xong.
3. Tách tệp **tốn thêm chi phí mà không mua được gì**: tàu bay bay xuyên ranh giới vùng
   phải được bàn giao thủ công, và bẫy đã biết ở mục 4.1 của hướng dẫn (tàu bị xoá tại
   waypoint cuối; `ATDIST` + `DELAY` ghép chuỗi làm tàu biến mất sớm) **chính là loại
   bẫy mà cơ chế bàn giao giữa các tệp sẽ dẫm phải**. Chia nhỏ làm tăng rủi ro đúng
   trong vùng engine yếu nhất.
4. Nạp kịch bản không phải vấn đề: 3.200 tàu bay nạp hết trong **5,05 giây**
   (`wall_nap_kich_ban_s`), tuyến tính theo N.
5. **Không có tàu bay nào bị xoá** trong cả 24 phép đo (`ntraf_cuoi == N` ở mọi lần chạy),
   kể cả ở 3.200 tàu bay — nên không có dấu hiệu nào cho thấy quy mô lớn làm engine đánh
   rơi tàu bay.

### 8.2 Khi nào thì mới phải tách — và tách thế nào

Chỉ tách khi **đo được** số tàu bay đồng thời vượt **1.200** (tức dưới 3× thời gian thực,
chạm vùng khó chịu khi cần chạy lặp). Khi đó, theo thứ tự ưu tiên:

**Phương án 1 — Nới `asas_dt` trước khi nghĩ tới tách tệp.** Phát hiện xung đột đang
chạy **mỗi 1 giây giờ mô phỏng**, tức 600 lần cho 600 s. Với tàu bay đường dài, 5 giây
là thừa đủ. `asas_dt = 5.0` cắt thẳng chi phí phát hiện xung đột **xuống 1/5**, đẩy trần
từ 1.900 lên **khoảng 4.300** (ngoại suy từ hằng số 149 µs/N², **chưa đo** — phải đo lại
nếu dùng). Một dòng cấu hình, không đụng kịch bản.

**Phương án 2 — Tắt phát hiện xung đột ở những lượt chạy không cần nó.** Nhiều phép
kiểm chứng (quỹ đạo, giờ chạm bánh, giãn cách lăn) không dùng tới `confpairs`.
Số liệu mục 4.2: **3.200 tàu bay chạy 14,6× thời gian thực** khi tắt. Bật lại chỉ ở
lượt chạy cần đếm xung đột.

**Phương án 3 — Tách theo KHUNG GIỜ, không tách theo vùng.** Nếu buộc phải tách, cắt
theo thời gian (ví dụ 4 tệp × 6 giờ) chứ **đừng cắt theo vùng địa lý**:

- Cắt theo giờ thì ranh giới là **thời điểm**, mỗi tệp tự sinh tàu bay của nó bằng `CRE`
  — không cần bàn giao trạng thái giữa các tệp, không dẫm vào bẫy xoá tàu ở waypoint cuối.
- Cắt theo vùng thì mọi chuyến bay nội địa đều **cắt ngang ranh giới** (VVNB–VVTS đi qua
  cả hai FIR), buộc phải bàn giao vị trí/độ cao/tốc độ giữa hai tệp — đúng cơ chế
  `ATDIST`/`DELAY` mà hướng dẫn đã ghi là **vỡ**.
- Chi phí ghép: cắt theo giờ chỉ mất **phần tàu bay đang bay dở ở mốc cắt** (~280 tàu bay
  theo đo đạc), xử lý bằng cách cho mỗi tệp một pha khởi động: `CRE` tàu bay đang bay dở
  tại đúng vị trí/độ cao/tốc độ ở mốc cắt. Chọn mốc cắt vào **giờ thấp điểm** — cả hai
  nguồn đã đo đều chỉ cùng một khung: `acc_han_3gio_caodiem/phan_bo_theo_gio.json`
  (ACC Hà Nội) cho 21:00–22:00 UTC thấp nhất (49–51 tàu bay/giờ, so với 196 lúc đỉnh), và
  `phan_tich_adsb_20260605.json` mục `muc4_mat_do_theo_gio` cũng cho 20:00–22:00 UTC ít
  bản tin nhất. Cắt ở đó rẻ nhất.

### 8.3 Ngân sách cần chuẩn bị cho kịch bản toàn quốc một ngày

Dòng N=800 là **đo thật**; các dòng còn lại là **nội suy** từ mô hình
`wall = 148,9 µs × N² + chi_phí_nền(N)` của mục 5. Mô hình này tái tạo đúng các điểm đã
đo (N=800 → 5,42× so với 5,39× đo được; N=1900 → 1,06× so với 1,064–1,092×; N=2000 →
0,96× so với 0,974×), nên dùng để nội suy được — nhưng **chưa ai chạy thật kịch bản toàn
quốc**, và với N nhỏ phải cộng thêm dải nhiễu ±25 % của mục 4.3.

| Số tàu bay đồng thời đỉnh | Tỷ lệ thời gian thực | Thời gian thực cho 24 h mô phỏng | RAM đỉnh |
|---:|---:|---:|---:|
| 150 (bảng chuyến bay toàn quốc, mục 7B) | ~60× | ~24 phút | ~270 MB |
| 300 (sát đỉnh ADS-B FIR Hà Nội, mục 7A) | ~25× | ~57 phút | ~285 MB |
| 600 | ~9× | ~2,7 giờ | ~350 MB |
| **800 (đo thật)** | **5,39×** | **~4,5 giờ** | **378 MB** |
| 1.200 | ~2,6× | ~9,3 giờ | ~600 MB |

Kết luận ngân sách: **một máy như máy đo là đủ**, không cần hạ tầng mới. RAM không phải
ràng buộc ở bất kỳ quy mô nào dự án sắp chạy (31,69 GB so với 378 MB cần cho 800 tàu bay).

---

## 9. Tái lập phép đo

```bash
# Sinh lại toàn bộ kịch bản thăm dò (seed cố định -> giống hệt trên mọi máy)
.venv/Scripts/python.exe "FTS Server/scenario/_capacity_probe/do_tran_engine.py" --sinh-kich-ban

# Chạy lại toàn bộ (khoảng 2 giờ thời gian thực)
.venv/Scripts/python.exe "FTS Server/scenario/_capacity_probe/do_tran_engine.py"

# Bổ sung / đo lại một mức N mà không đụng các mức khác (mặc định là GỘP)
CAPPROBE_N=1900 CAPPROBE_DUNG_SOM=0 \
  .venv/Scripts/python.exe "FTS Server/scenario/_capacity_probe/do_tran_engine.py"

# Đối chiếu số tàu bay đồng thời thật (chạy SAU khi đo xong, đừng chạy song song)
.venv/Scripts/python.exe "FTS Server/scenario/_capacity_probe/_do_dong_thoi_thuc_te.py"
```

Biến môi trường: `CAPPROBE_N` (danh sách mức N), `CAPPROBE_MODES` (`CD,NOCD,CDR`),
`CAPPROBE_TEND` (giây mô phỏng), `CAPPROBE_BUDGET` (ngân sách thời gian thực mỗi mức),
`CAPPROBE_DUNG_SOM=0` (đo tiếp cả khi mức trước bị cắt).

> **`CAPPROBE_MERGE` mặc định là `1` (gộp) — có lý do.** Trong lúc làm phép đo này, một
> lần chạy thử 20 giây với `CAPPROBE_MERGE=0` đã **xoá sạch** tệp kết quả của 2 giờ đo
> trước đó (phải khôi phục từ bản lưu rồi đo lại 6 mức). Vì vậy mặc định được đổi thành
> gộp: mỗi lần chạy chỉ ghi đè đúng những mức nó vừa đo. Chỉ đặt `CAPPROBE_MERGE=0` khi
> thực sự muốn bỏ toàn bộ số liệu cũ.
>
> Cũng vì vậy, **chạy thử thì đừng dùng tên tệp kết quả thật** — hoặc sao lưu
> `ket_qua_do_tran.json` trước.

Các tệp `.scn` thăm dò **không commit** (3,6 MB tàu bay tổng hợp, sinh lại được bằng một
lệnh — xem `.gitignore`). `ket_qua_do_tran.json` và `dong_thoi_thuc_te.json` **thì commit**:
đó là số liệu đã đo, không tái tạo được nếu không chạy lại 2 giờ.

**Khi nào phải đo lại:** đổi máy · đổi `performance_model` · đổi `asas_dt` hoặc `simdt` ·
**biên dịch được `cstatebased`/`cgeo` bản C** (sẽ làm toàn bộ mục 5 lỗi thời) · nâng cấp
NumPy lên phiên bản đổi cách cấp phát mảng tạm.
