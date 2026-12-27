# Độ nhạy của chỉ số ATWI theo thời điểm hiệp đồng

> **Phân loại:** Decision-support / Non-operational. Không dùng để đánh giá đơn vị hoặc cá nhân.

## 0. Câu hỏi và cách trả lời

Chuyên gia vận hành đặt câu hỏi: *đánh giá thế nào khi không biết thời điểm nào người ta thực hiện hiệp đồng.* Đây là câu hỏi đúng chỗ. Tải của kiểm soát viên hiệp đồng (PLC) phụ thuộc vào **thời điểm nhấc máy**, mà thời điểm đó **không có trong dữ liệu quỹ đạo**. Bộ tính ATWI chỉ nhìn thấy thời điểm tàu bay **cắt ranh giới** phân khu, rồi dựng một sự kiện `HANDOFF` tại đúng mốc đó.

Lập luận bảo vệ cách làm hiện tại là: *với cửa sổ 5 phút thì số lần quan trọng hơn thời điểm — hiệp đồng chuyển giao diễn ra trong vài phút quanh lúc tàu bay cắt ranh giới, nên sai lệch chỉ dịch tải giữa các cửa sổ cạnh nhau chứ không đổi tổng theo giờ.* **Đó mới là lập luận.** Tài liệu này đo để xác nhận hoặc bác bỏ nó.

Cách đo: thêm tham số `--hiep-dong-truoc-s N` vào `FTS Server/tools/tinh_atwi_moi_co_so.py`, dịch **toàn bộ** sự kiện hiệp đồng **sớm** đi N giây so với mốc cắt ranh giới (lý do khai thác: KSVKL hiệp đồng *trước* khi bàn giao, không phải đúng lúc bàn giao), rồi chạy lại cùng một vết bay với N = 0, 120, 180, 300 giây và so sánh.

**Mặc định là `--hiep-dong-truoc-s 0`**, tức giữ nguyên hành vi cũ: tham số này là **phép đo độ nhạy, không phải một phép đo thời điểm thật**. Không có nguồn nào cho biết KSVKL Việt Nam hiệp đồng trước bao lâu (xem mục 4).

## 1. Thiết lập phép đo

| Mục | Giá trị |
|---|---|
| Vết bay | `FTS Server/scenario/thang11_atwi/TOANQUOC-PEAK-20261129.track.json` |
| Thời điểm gốc UTC | 2026-11-29T00:00:00Z |
| Cửa sổ phân tích | 300 giây |
| Mô hình ATWI | `atwi-model-vietnam-default-draft` |
| Phạm vi bản ghi | 250 – 115 920 giây |
| Số cơ sở đo được | 45 |
| Hàm tính | `WebATM.server.atwi_analyzer.analyze_recording_atwi` (không viết lại công thức) |

Lệnh đã chạy, bốn lần, khác nhau đúng một tham số:

```bash
PYTHONUTF8=1 PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe \
  "FTS Server/tools/tinh_atwi_moi_co_so.py" \
  --track "FTS Server/scenario/thang11_atwi/TOANQUOC-PEAK-20261129.track.json" \
  --thoi-diem-goc 2026-11-29T00:00:00Z \
  --hiep-dong-truoc-s {0|120|180|300} \
  --thu-muc-ket-qua <thư mục riêng cho từng N> \
  --giu-ban-ghi-cu --xoa-ban-ghi
```

## 2. Điều kiện tiên quyết: phép dịch KHÔNG thêm bớt sự kiện nào

Phép đo chỉ có nghĩa nếu bốn lần chạy khác nhau **duy nhất** ở thời điểm, chứ không ở số lần. Nếu số lần cũng đổi thì không còn quy được chênh lệch ATWI cho riêng thời điểm nữa. Ba lớp kiểm chứng:

### 2.1 Tổng số sự kiện hiệp đồng

| `--hiep-dong-truoc-s` | Tổng sự kiện trước khi dịch | Giữ lại | Rơi ra ngoài bản ghi | Tỷ lệ rơi |
|---:|---:|---:|---:|---:|
| 0 s | 11 330 | 11 330 | 0 | 0,000 % |
| 120 s | 11 330 | 11 326 | 4 | 0,035 % |
| 180 s | 11 330 | 11 326 | 4 | 0,035 % |
| 300 s | 11 330 | 11 326 | 4 | 0,035 % |

Tổng **11 330** sự kiện giữ nguyên ở cả bốn lần chạy. Đây là điều kiện tiên quyết đã **ĐẠT**.

### 2.2 Sự kiện bị dịch ra ngoài phạm vi bản ghi

Tàu bay chuyển giao ở những giây đầu tiên của bản ghi mà dịch sớm vài phút thì mốc thành **âm**. Những sự kiện đó **bắt buộc phải bị cắt** chứ không được để lại: `analyze_recording_atwi` lấy `min_t`/`max_t` từ **cả** `command_log` để chia cửa sổ (`WebATM/server/atwi_analyzer.py` dòng 240–241), nên một sự kiện ở `t < moc_t` sẽ kéo `min_t` xuống và **lệch toàn bộ lưới cửa sổ** — lúc đó ATWI đổi vì đổi lưới, không phải vì tải dịch chỗ, tức phép đo độ nhạy tự bác bỏ chính nó.

Số bị cắt: **4 sự kiện (0,035 %)** ở cả N = 120, 180 và 300 s, thuộc các đơn vị: `VVHM` (1), `VVHM-7` (1), `VVTS` (1), `VVTS-APP` (1).

Bốn dòng này thực chất là **hai** lần chuyển giao tàu bay, mỗi lần được đếm hai cấp: một lần ở đơn vị lá (`VVHM-7`, `VVTS-APP`) và một lần ở đơn vị gộp (`VVHM`, `VVTS`). Con số được ghi tường minh vào mục `do_nhay_hiep_dong` của `atwi_chi_so_thanh_phan.json` và in ra màn hình ở mỗi lần chạy — không âm thầm bỏ.

### 2.3 Số lần `HANDOFF_COORD` mà chính hàm sản phẩm đếm được

Hai mục trên đếm ở **đầu vào**. Còn phải kiểm ở **đầu ra**: hàm sản phẩm đếm `HANDOFF_COORD` theo từng cửa sổ, và cửa sổ cuối cùng của `atwi_analyzer` dùng điều kiện `w_start <= t < w_end` với `w_end = max_t`, nên về nguyên tắc một sự kiện nằm đúng ở `max_t` có thể bị rơi. Đã chạy thêm hai lượt giữ lại bản ghi (`--chi VVCI,VVCI-APP,VVCI-TWR,VVHN-4,VVTS-TWR`) rồi so `atwi_task_counts.json`:

| Đơn vị | `HANDOFF_COORD` tại N = 0 | `HANDOFF_COORD` tại N = 300 | Chênh |
|---|---:|---:|---:|
| ACC Hà Nội – phân khu 4 (`VVHN-4`) | 574 | 574 | 0 |
| Tân Sơn Nhất – TWR (`VVTS-TWR`) | 375 | 375 | 0 |
| Cát Bi – APP (`VVCI-APP`) | 103 | 103 | 0 |
| Cát Bi (`VVCI`) | 70 | 70 | 0 |
| Cát Bi – TWR (`VVCI-TWR`) | 33 | 33 | 0 |

Giống hệt nhau. Phép dịch **chỉ đổi thời điểm**.

## 3. Kết quả đo

### 3.1 Bốn chỉ số, bốn mức nhạy hoàn toàn khác nhau

| Chỉ số | Lệch lớn nhất | Trung vị | Phân vị 90 | Số cơ sở lệch < 5 % | Số cơ sở lệch < 10 % |
|---|---:|---:|---:|---:|---:|
| Tải tuyệt đối (giờ công) | 0,36 % | 0,15 % | 0,25 % | 45/45 | 45/45 |
| `ATWI_mean` | 1,21 % | 0,12 % | 0,43 % | 45/45 | 45/45 |
| `ATWI_p95` | 20,85 % | 4,67 % | 10,47 % | 21/41 | 34/41 |
| `ATWI_max` | 25,48 % | 11,83 % | 21,61 % | 8/45 | 20/45 |

Đọc bảng này theo thứ tự từ trên xuống là thấy ngay cơ chế:

- **Tải tuyệt đối gần như miễn nhiễm** (lệch lớn nhất 0,36 %, trung vị 0,15 %). Đúng như lập luận ban đầu: dịch thời điểm không thêm bớt công việc, chỉ chuyển nó sang cửa sổ khác. Phần lệch còn lại hoàn toàn đến từ **số hạng độ phức tạp** `min(3, số_tàu_bay/10)` tính theo từng cửa sổ — cùng một cuộc hiệp đồng rơi vào cửa sổ đông tàu bay thì đắt hơn rơi vào cửa sổ vắng.
- **`ATWI_mean` cũng gần như miễn nhiễm** (lớn nhất 1,21 %, trung vị 0,12 %, 45/45 cơ sở dưới 5 %).
- **`ATWI_p95` thì nhạy** (lớn nhất 20,85 %, trung vị 4,67 %, chỉ 21/41 cơ sở dưới 5 %).
- **`ATWI_max` nhạy nhất** (lớn nhất 25,48 %, trung vị 11,83 %, chỉ 8/45 cơ sở dưới 5 %). Điều này **không** bất ngờ: `ATWI_max` là giá trị của **một** cửa sổ duy nhất, nên dịch một nhúm sự kiện qua biên cửa sổ là đủ đổi nó.

### 3.2 Thứ hạng giữa các cơ sở

Kết luận của báo cáo tháng 11 dựa trên **thứ hạng** (`ATWI_mean` là chính, `ATWI_p95` là phụ — xem khoản 11 bảng hạn chế của `bao_cao_atwi_thang11.py`), không dựa trên giá trị tuyệt đối. Nên thứ hạng mới là thứ phải kiểm.

| Xếp theo | N | Top 5 đúng thứ tự | Top 5 cùng thành phần | Top 10 cùng thành phần | Số cơ sở đổi vị trí |
|---|---:|:---:|:---:|:---:|---:|
| `ATWI_mean` (chính) | 120 s | ✔ | ✔ | ✔ | 0/45 |
| `ATWI_mean` (chính) | 180 s | ✔ | ✔ | ✔ | 2/45 |
| `ATWI_mean` (chính) | 300 s | ✔ | ✔ | ✔ | 2/45 |
| `ATWI_p95` (phụ) | 120 s | ✘ | ✘ | ✔ | 22/45 |
| `ATWI_p95` (phụ) | 180 s | ✘ | ✘ | ✔ | 24/45 |
| `ATWI_p95` (phụ) | 300 s | ✘ | ✘ | ✔ | 32/45 |

Xếp theo `ATWI_mean`, top 5 — ACC Hà Nội – phân khu 4, Nội Bài – TWR, ACC Hà Nội, ACC Hồ Chí Minh – phân khu 3, ACC Hồ Chí Minh – phân khu 5 — **giữ nguyên cả thứ tự lẫn thành phần ở cả bốn giá trị N**, và nhiều nhất chỉ 2/45 cơ sở đổi vị trí trên toàn bảng.

Xếp theo `ATWI_p95` thì top 5 **có đổi thành phần**: ACC Hà Nội – phân khu 4, Nội Bài – TWR, ACC Hồ Chí Minh – phân khu 3, Tân Sơn Nhất – TWR, ACC Hồ Chí Minh – phân khu 2 ở N = 0 thành ACC Hà Nội – phân khu 4, Nội Bài – TWR, ACC Hồ Chí Minh – phân khu 3, ACC Hà Nội – phân khu 2, ACC Hồ Chí Minh – phân khu 2 ở N = 300 — tức Tân Sơn Nhất – TWR bị ACC Hà Nội – phân khu 2 thế chỗ. Nhưng hai giá trị bị hoán vị cách nhau 0,19 điểm phần trăm ở N = 0 (53,09 so với 52,90) — nhỏ hơn hẳn biên độ độ nhạy đo được. **Top 10 giữ nguyên thành phần ở mọi N.** Nói cách khác: thứ hạng nào có khoảng cách nhỏ hơn biên độ độ nhạy thì hoán vị được, và đó là chuyện bình thường chứ không phải lỗi — chỉ là **không được công bố thứ hạng p95 như một thứ tự chắc chắn**.

### 3.3 Mức tải (band)

**8/45 cơ sở đổi mức tải** khi đổi giả thiết thời điểm hiệp đồng. Đây là phát hiện đáng kể nhất của phép đo, vì mức tải là thứ người đọc nhìn đầu tiên:

| Cơ sở | N = 0 | N = 120 | N = 180 | N = 300 | Số bậc nhảy | `ATWI_max` theo N |
|---|---|---|---|---|---:|---|
| ACC Hồ Chí Minh – phân khu 1 (`VVHM-1`) | high | watch | watch | watch | 1 | 79,78 → 73,20 → 73,20 → 62,54 |
| ACC Hồ Chí Minh – phân khu 2 (`VVHM-2`) | critical | high | high | watch | 2 | 89,32 → 79,80 → 79,80 → 69,21 |
| ACC Hồ Chí Minh – phân khu 3 (`VVHM-3`) | critical | high | high | high | 1 | 85,58 → 79,08 → 80,65 → 75,83 |
| ACC Hồ Chí Minh – phân khu 7 (`VVHM-7`) | normal | normal | watch | normal | 1 | 53,04 → 58,56 → 61,33 → 55,80 |
| ACC Hà Nội (`VVHN`) | watch | normal | normal | normal | 1 | 60,60 → 57,52 → 58,79 → 56,07 |
| ACC Hà Nội – phân khu 2 (`VVHN-2`) | critical | high | high | high | 1 | 86,52 → 83,49 → 83,49 → 77,44 |
| Nội Bài (`VVNB`) | watch | normal | normal | normal | 1 | 60,93 → 57,21 → 57,21 → 58,23 |
| Tân Sơn Nhất – TWR (`VVTS-TWR`) | critical | critical | critical | high | 1 | 91,65 → 86,61 → 86,05 → 83,25 |

**Vì sao mức tải là đầu ra kém vững nhất.** Cột `muc_tai` mà bộ tính xuất ra được phân từ **`ATWI_max`** — tức từ chính chỉ số nhạy nhất trong bảng 3.1 (lệch trung vị 11,83 %), chứ không phải từ `ATWI_mean`. Cộng thêm việc mức tải phân theo **ngưỡng cứng** trên một giá trị liên tục, cơ sở nào nằm sát ngưỡng thì một biến động vài phần trăm là đủ nhảy mức.

Trường hợp nặng nhất nhảy **2 bậc**: ACC Hồ Chí Minh – phân khu 2 (critical → high → high → watch) — `ATWI_max` đi từ 89,32 % xuống dưới ngưỡng `watchMax`, vượt qua hai ngưỡng liền.

> **Hệ quả cần ghi vào báo cáo:** không được công bố mức tải của một cơ sở như một kết luận chắc chắn nếu `ATWI_max` của nó nằm trong khoảng một biên độ độ nhạy quanh ngưỡng. Xếp hạng theo `ATWI_mean` thì không có vấn đề này — xem mục 3.2.

### 3.4 Bảng đầy đủ cho mọi đơn vị

Xếp theo `ATWI_mean` tại N = 0 giảm dần. Cột *Hiệp đồng* là số lần chuyển giao **vào** cơ sở đo được từ vết bay (không đổi theo N). Cột *Lệch* là biên độ lớn nhất trên cả bốn giá trị N so với N = 0.

| Đơn vị | Loại | KSVKL | Tàu bay | Hiệp đồng | mean@0 | mean@300 | p95@0 | p95@120 | p95@180 | p95@300 | Lệch p95 (điểm) | Lệch p95 (%) | max@0 | Lệch max (%) | Tải (giờ)@0 | Lệch tải (%) | Đổi mức |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| VVHN-4 | acc_phan_khu | 2 | 1063 | 574 | 36,63 | 36,58 | 84,50 | 84,93 | 83,37 | 85,12 | 1,13 | 1,34 | 126,69 | 2,78 | 23,57 | 0,149 | – |
| VVNB-TWR | san_bay_twr | 2 | 651 | 325 | 27,20 | 27,17 | 68,49 | 67,29 | 67,21 | 65,42 | 3,07 | 4,48 | 124,69 | 11,83 | 17,49 | 0,106 | – |
| VVHN | acc | 8 | 1920 | 775 | 24,99 | 24,99 | 50,75 | 50,80 | 49,99 | 50,13 | 0,76 | 1,50 | 60,60 | 7,47 | 64,31 | 0,020 | CÓ |
| VVHM-3 | acc_phan_khu | 2 | 654 | 469 | 23,79 | 23,75 | 63,85 | 61,30 | 58,94 | 60,09 | 4,91 | 7,69 | 85,58 | 11,39 | 15,30 | 0,175 | CÓ |
| VVHM-5 | acc_phan_khu | 2 | 510 | 384 | 23,51 | 23,48 | 49,38 | 48,96 | 47,92 | 48,63 | 1,46 | 2,96 | 66,73 | 5,30 | 15,12 | 0,120 | – |
| VVHM-2 | acc_phan_khu | 2 | 772 | 738 | 23,37 | 23,31 | 52,98 | 52,60 | 50,95 | 52,33 | 2,03 | 3,83 | 89,32 | 22,52 | 15,03 | 0,265 | CÓ |
| VVHM-1 | acc_phan_khu | 2 | 787 | 648 | 21,77 | 21,71 | 51,46 | 49,55 | 48,79 | 46,89 | 4,57 | 8,88 | 79,78 | 21,61 | 14,00 | 0,254 | CÓ |
| VVHN-2 | acc_phan_khu | 2 | 533 | 500 | 20,91 | 20,86 | 52,90 | 52,83 | 54,06 | 52,78 | 1,16 | 2,19 | 86,52 | 10,49 | 13,45 | 0,228 | CÓ |
| VVHN-3 | acc_phan_khu | 2 | 796 | 416 | 20,22 | 20,19 | 48,18 | 48,29 | 48,59 | 49,23 | 1,05 | 2,18 | 73,02 | 13,35 | 13,01 | 0,170 | – |
| VVTS-TWR | san_bay_twr | 2 | 747 | 375 | 20,12 | 20,09 | 53,09 | 49,26 | 48,60 | 49,52 | 4,49 | 8,46 | 91,65 | 9,16 | 12,94 | 0,156 | CÓ |
| VVTS-APP | san_bay_app | 4 | 753 | 755 | 19,72 | 19,69 | 46,96 | 45,21 | 45,33 | 43,41 | 3,55 | 7,56 | 64,42 | 4,77 | 25,37 | 0,139 | – |
| VVHM | acc | 14 | 1537 | 1068 | 17,53 | 17,53 | 33,32 | 33,07 | 33,19 | 33,10 | 0,25 | 0,75 | 37,91 | 4,12 | 78,96 | 0,020 | – |
| VVHN-1 | acc_phan_khu | 2 | 475 | 186 | 16,75 | 16,73 | 43,61 | 43,42 | 44,55 | 44,06 | 0,94 | 2,15 | 67,65 | 8,72 | 10,78 | 0,108 | – |
| VVTS | san_bay | 6 | 753 | 594 | 16,31 | 16,30 | 37,41 | 37,11 | 37,29 | 37,08 | 0,33 | 0,88 | 57,17 | 7,31 | 31,48 | 0,075 | – |
| VVNB | san_bay | 5 | 651 | 325 | 15,58 | 15,57 | 36,54 | 36,81 | 37,03 | 36,57 | 0,49 | 1,34 | 60,93 | 6,11 | 25,05 | 0,073 | CÓ |
| VVNB-APP | san_bay_app | 3 | 651 | 651 | 15,25 | 15,22 | 35,08 | 34,03 | 34,03 | 34,72 | 1,05 | 2,99 | 56,12 | 7,02 | 14,72 | 0,186 | – |
| VVHM-6 | acc_phan_khu | 2 | 266 | 382 | 14,12 | 14,09 | 38,49 | 37,09 | 36,94 | 36,12 | 2,37 | 6,16 | 51,26 | 8,51 | 9,08 | 0,203 | – |
| VVHM-7 | acc_phan_khu | 2 | 514 | 552 | 12,63 | 12,58 | 37,64 | 36,17 | 34,31 | 33,36 | 4,28 | 11,37 | 53,04 | 15,63 | 8,12 | 0,364 | CÓ |
| VVHM-4 | acc_phan_khu | 2 | 370 | 192 | 10,14 | 10,13 | 25,31 | 24,19 | 24,19 | 23,69 | 1,62 | 6,40 | 51,19 | 18,83 | 6,53 | 0,157 | – |
| VVDN-APP | san_bay_app | 2 | 263 | 264 | 9,87 | 9,85 | 29,48 | 27,87 | 27,71 | 27,62 | 1,86 | 6,31 | 44,61 | 12,04 | 6,35 | 0,189 | – |
| VVDN-TWR | san_bay_twr | 2 | 253 | 158 | 8,08 | 8,07 | 25,08 | 25,25 | 25,25 | 23,73 | 1,35 | 5,38 | 47,66 | 13,26 | 5,20 | 0,136 | – |
| VVDN | san_bay | 4 | 263 | 136 | 5,95 | 5,95 | 16,95 | 17,34 | 16,66 | 17,02 | 0,39 | 2,30 | 25,60 | 4,57 | 7,66 | 0,091 | – |
| VVPQ-APP | san_bay_app | 2 | 150 | 132 | 5,40 | 5,39 | 19,91 | 18,90 | 18,90 | 18,44 | 1,47 | 7,38 | 33,27 | 7,88 | 3,47 | 0,195 | – |
| VVCR-APP | san_bay_app | 2 | 108 | 109 | 4,68 | 4,66 | 16,99 | 16,66 | 16,48 | 15,62 | 1,37 | 8,06 | 37,63 | 25,48 | 3,01 | 0,230 | – |
| VVPQ-TWR | san_bay_twr | 2 | 147 | 63 | 3,96 | 3,95 | 16,27 | 15,45 | 15,62 | 14,42 | 1,85 | 11,37 | 31,87 | 8,19 | 2,54 | 0,163 | – |
| VVCI-APP | san_bay_app | 2 | 90 | 103 | 3,62 | 3,61 | 13,43 | 13,36 | 13,51 | 12,69 | 0,74 | 5,51 | 23,16 | 8,81 | 2,33 | 0,191 | – |
| VVCR-TWR | san_bay_twr | 2 | 106 | 53 | 3,10 | 3,10 | 13,48 | 12,31 | 12,18 | 12,31 | 1,30 | 9,64 | 31,35 | 16,68 | 2,00 | 0,181 | – |
| VVPQ | san_bay | 4 | 150 | 52 | 2,94 | 2,94 | 10,71 | 10,21 | 10,21 | 10,21 | 0,50 | 4,67 | 17,67 | 0,00 | 3,79 | 0,084 | – |
| VVCR | san_bay | 4 | 108 | 56 | 2,66 | 2,65 | 9,18 | 9,01 | 8,98 | 8,79 | 0,39 | 4,25 | 18,55 | 21,40 | 3,42 | 0,121 | – |
| VVDL | san_bay | 2 | 46 | 32 | 2,06 | 2,05 | 12,18 | 9,64 | 9,64 | 9,64 | 2,54 | 20,85 | 25,58 | 20,13 | 1,32 | 0,180 | – |
| VVCI | san_bay | 4 | 90 | 70 | 1,98 | 1,98 | 7,47 | 7,21 | 7,21 | 7,21 | 0,26 | 3,48 | 10,28 | 4,18 | 2,55 | 0,146 | – |
| VVCI-TWR | san_bay_twr | 2 | 40 | 33 | 1,65 | 1,65 | 10,15 | 10,02 | 10,15 | 9,64 | 0,51 | 5,03 | 23,52 | 19,00 | 1,06 | 0,141 | – |
| VVPK | san_bay | 2 | 46 | 41 | 1,51 | 1,51 | 8,47 | 7,61 | 7,61 | 7,61 | 0,86 | 10,15 | 17,07 | 18,51 | 0,97 | 0,277 | – |
| VVCS | san_bay | 2 | 31 | 16 | 1,37 | 1,36 | 9,64 | 9,64 | 9,64 | 9,43 | 0,21 | 2,18 | 32,74 | 15,94 | 0,88 | 0,136 | – |
| VVVH | san_bay | 2 | 37 | 23 | 1,35 | 1,35 | 9,64 | 9,15 | 9,15 | 8,67 | 0,97 | 10,06 | 21,63 | 11,93 | 0,87 | 0,131 | – |
| VVDH | san_bay | 2 | 26 | 20 | 1,25 | 1,24 | 7,61 | 7,61 | 7,61 | 7,61 | 0,00 | 0,00 | 14,94 | 0,00 | 0,80 | 0,149 | – |
| VVPB | san_bay | 2 | 28 | 14 | 1,17 | 1,17 | 9,64 | 9,64 | 9,64 | 9,64 | 0,00 | 0,00 | 20,26 | 25,42 | 0,75 | 0,133 | – |
| VVCT | san_bay | 2 | 20 | 10 | 0,83 | 0,82 | 7,61 | 7,61 | 7,61 | 7,61 | 0,00 | 0,00 | 16,99 | 15,13 | 0,53 | 0,120 | – |
| VVPC | san_bay | 2 | 16 | 8 | 0,83 | 0,83 | 8,50 | 7,61 | 7,61 | 7,61 | 0,89 | 10,47 | 15,62 | 16,45 | 0,53 | 0,083 | – |
| VVTX | san_bay | 2 | 17 | 9 | 0,70 | 0,70 | 7,61 | 7,61 | 7,61 | 6,26 | 1,35 | 17,74 | 19,57 | 6,13 | 0,45 | 0,111 | – |
| VVBM | san_bay | 2 | 17 | 8 | 0,69 | 0,69 | 7,61 | 7,61 | 7,61 | 7,61 | 0,00 | 0,00 | 12,18 | 2,79 | 0,44 | 0,119 | – |
| VVCA | san_bay | 2 | 11 | 6 | 0,47 | 0,47 | 0,00 | 0,00 | 1,88 | 2,50 | 2,50 | — | 20,26 | 18,66 | 0,30 | 0,166 | – |
| VVTH | san_bay | 2 | 4 | 2 | 0,15 | 0,15 | 0,00 | 0,00 | 0,00 | 0,00 | 0,00 | — | 17,68 | 14,54 | 0,10 | 0,202 | – |
| VVDB | san_bay | 2 | 2 | 1 | 0,08 | 0,08 | 0,00 | 0,00 | 0,00 | 0,00 | 0,00 | — | 8,80 | 13,52 | 0,05 | 0,105 | – |
| VVVD | san_bay | 2 | 3 | 2 | 0,07 | 0,07 | 0,00 | 0,00 | 0,00 | 0,00 | 0,00 | — | 10,15 | 25,02 | 0,05 | 0,299 | – |

Ba cơ sở có tỷ lệ lệch `ATWI_p95` lớn nhất đều là cảng hàng không rất nhỏ, và ở đó con số **tỷ lệ** gây hiểu nhầm:

| Cảng | Tàu bay cả ngày | Hiệp đồng | p95 theo N | Lệch tuyệt đối |
|---|---:|---:|---|---:|
| Liên Khương (`VVDL`) | 46 | 32 | 12,18 → 9,64 → 9,64 → 9,64 | 2,54 điểm |
| Đồng Hới (`VVTX`) | 17 | 9 | 7,61 → 7,61 → 7,61 → 6,26 | 1,35 điểm |
| Chu Lai (`VVCA`) | 11 | 6 | 0,00 → 0,00 → 1,88 → 2,50 | 2,50 điểm |

Liên Khương lệch 20,85 % nghe rất lớn, nhưng tuyệt đối chỉ là 2,54 điểm phần trăm trên một cảng có 46 tàu bay cả ngày và 1,32 giờ công. Ở nhóm biên chế nhỏ nhất, p95 bị **lượng tử hoá** theo từng tàu bay nên nó nhảy theo bậc chứ không trượt mượt — giá trị 7,61 và 9,64 lặp lại ở hàng loạt cảng nhỏ trong bảng trên chính là các bậc đó. Chu Lai đi từ 0,00 lên 2,50 nên không có tỷ lệ nào để ghi.

## 4. Phần hiệp đồng KHÔNG suy được từ quỹ đạo

Mục 3 trả lời câu hỏi *thời điểm*. Còn một câu hỏi nặng hơn: **quỹ đạo chỉ nói ra được những cuộc hiệp đồng gắn với sự kiện lưu lượng.** Các loại sau không để lại dấu vết nào trong vết bay:

| Loại hiệp đồng | Có trong vết bay không | Mã tác vụ tương ứng | Số lần hiện tại |
|---|---|---|---|
| Chuyển giao tàu bay giữa hai cơ sở | **Có** — tàu bay đổi phân khu | `HANDOFF_COORD` | đo được từ quỹ đạo |
| Hiệp đồng thời tiết | Không | `WEATHER_DEVIATION` | 0 |
| Mở/đóng vùng trời quân sự | Không | `MILITARY_COORD` | 0 |
| Hiệp đồng kỹ thuật (hỏng thiết bị, suy giảm hệ thống) | Không | `SYSTEM_DEGRADED` | 0 |
| Quản lý luồng (ATFM) | Không | *chưa có mã* | — |
| **Cuộc gọi ĐẾN từ đơn vị khác** | Không — quỹ đạo chỉ thấy tàu bay trong vùng của mình | `CROSS_SECTOR_COORD` | **0** |

`CROSS_SECTOR_COORD` đáng chú ý riêng. Mã này **có** trong `FTS Server/data/atwi_task_index.json` với đơn giá 18 giây/lần, và **có** trong bộ mã tác vụ của mọi vị trí `*-plc` trong `FTS Server/data/atwi_positions.json`. Nhưng `atwi_analyzer.py` **không có luật nào suy ra số lần** cho nó — mã này không nằm trong `patterns` cũng không nằm trong `window_counts`. Đo trên lần chạy này: `CROSS_SECTOR_COORD` đóng góp đúng **0,0 giây** trên toàn bộ 36 vị trí PLC. Nó là một **ô trống đã khai báo**, không phải một phép đo bằng 0.

### 4.1 Tỷ trọng hiệp đồng trong tải của từng vị trí PLC

Đây là cách định lượng *con số PLC là cận dưới đến mức nào*: với mỗi vị trí `*-plc`, lấy tổng giây của `HANDOFF_COORD` + `CROSS_SECTOR_COORD` chia cho tổng tải của chính vị trí đó. Số liệu đọc từ `taskResults` trong `atwi_result.json` của từng bản ghi, tổng lại theo đúng `taskCodes` của từng vị trí — cùng phép mà `atwi_analyzer.py` dòng 480 làm.

Phải tách **hai họ vị trí PLC** vì bộ mã của chúng khác hẳn nhau; trộn vào một con số là sai:

**Họ 1 — PLC mang bộ mã hiệp đồng thuần (22 vị trí, 05 mã).** Đây là các phân khu ACC và các cảng đã tách TWR/APP, nơi bộ mã đã được chia lại ngày 26/12/2026 theo đúng định nghĩa *EC = điều hành bay, PLC = hiệp đồng*.

| Đơn vị | Vị trí trực | Tải vị trí (giây) | Hiệp đồng (giây) | Tỷ trọng hiệp đồng | `HANDOFF_COORD` | `CROSS_SECTOR_COORD` | Phần còn lại |
|---|---|---:|---:|---:|---:|---:|---|
| Vân Đồn | `pos-vvvd-twr-plc` | 46 | 30 | **66,68 %** | 30 | 0 | `TRAFFIC_COUNT_MONITOR` 15 |
| ACC Hồ Chí Minh – phân khu 7 | `pos-vvhm-pk7-plc` | 13 339 | 8 795 | **65,93 %** | 8 795 | 0 | `TRAFFIC_COUNT_MONITOR` 4 544 |
| Đà Nẵng – APP | `pos-vvdn-app-plc` | 6 629 | 4 118 | **62,12 %** | 4 118 | 0 | `TRAFFIC_COUNT_MONITOR` 2 511 |
| Cam Ranh – APP | `pos-vvcr-app-plc` | 2 749 | 1 674 | **60,91 %** | 1 674 | 0 | `TRAFFIC_COUNT_MONITOR` 1 074 |
| Nội Bài – APP | `pos-vvnb-app-plc` | 17 867 | 10 570 | **59,16 %** | 10 570 | 0 | `TRAFFIC_COUNT_MONITOR` 7 297 |
| Cát Bi – TWR | `pos-vvci-twr-plc` | 860 | 504 | **58,60 %** | 504 | 0 | `TRAFFIC_COUNT_MONITOR` 356 |
| Đà Nẵng – TWR | `pos-vvdn-twr-plc` | 4 514 | 2 454 | **54,36 %** | 2 454 | 0 | `TRAFFIC_COUNT_MONITOR` 2 060 |
| Cam Ranh – TWR | `pos-vvcr-twr-plc` | 1 496 | 812 | **54,29 %** | 812 | 0 | `TRAFFIC_COUNT_MONITOR` 684 |
| Tân Sơn Nhất – TWR | `pos-vvts-twr-plc` | 11 179 | 5 995 | **53,63 %** | 5 995 | 0 | `TRAFFIC_COUNT_MONITOR` 5 184 |
| Tân Sơn Nhất – APP | `pos-vvts-app-arr-plc` | 24 923 | 12 762 | **51,21 %** | 12 762 | 0 | `TRAFFIC_COUNT_MONITOR` 12 161 |
| Tân Sơn Nhất – APP | `pos-vvts-app-tmc-plc` | 24 923 | 12 762 | **51,21 %** | 12 762 | 0 | `TRAFFIC_COUNT_MONITOR` 12 161 |
| ACC Hồ Chí Minh – phân khu 6 | `pos-vvhm-pk6-plc` | 12 330 | 6 151 | **49,88 %** | 6 151 | 0 | `TRAFFIC_COUNT_MONITOR` 6 180 |
| ACC Hồ Chí Minh – phân khu 2 | `pos-vvhm-pk2-plc` | 28 867 | 12 876 | **44,60 %** | 12 876 | 0 | `TRAFFIC_COUNT_MONITOR` 15 991 |
| ACC Hà Nội – phân khu 2 | `pos-vvhn-pk2-plc` | 20 159 | 8 471 | **42,02 %** | 8 471 | 0 | `TRAFFIC_COUNT_MONITOR` 11 688 |
| Nội Bài – TWR | `pos-vvnb-twr-plc` | 12 735 | 5 291 | **41,54 %** | 5 291 | 0 | `TRAFFIC_COUNT_MONITOR` 7 444 |
| ACC Hồ Chí Minh – phân khu 1 | `pos-vvhm-pk1-plc` | 29 300 | 11 460 | **39,11 %** | 11 460 | 0 | `TRAFFIC_COUNT_MONITOR` 17 840 |
| ACC Hồ Chí Minh – phân khu 3 | `pos-vvhm-pk3-plc` | 25 235 | 8 319 | **32,97 %** | 8 319 | 0 | `TRAFFIC_COUNT_MONITOR` 16 916 |
| ACC Hà Nội – phân khu 4 | `pos-vvhn-pk4-plc` | 35 352 | 10 644 | **30,11 %** | 10 644 | 0 | `TRAFFIC_COUNT_MONITOR` 24 709 |
| ACC Hà Nội – phân khu 3 | `pos-vvhn-pk3-plc` | 26 034 | 7 442 | **28,58 %** | 7 442 | 0 | `TRAFFIC_COUNT_MONITOR` 18 593 |
| ACC Hồ Chí Minh – phân khu 5 | `pos-vvhm-pk5-plc` | 27 783 | 6 878 | **24,75 %** | 6 878 | 0 | `TRAFFIC_COUNT_MONITOR` 20 906 |
| ACC Hà Nội – phân khu 1 | `pos-vvhn-pk1-plc` | 12 775 | 3 100 | **24,27 %** | 3 100 | 0 | `TRAFFIC_COUNT_MONITOR` 9 675 |
| ACC Hồ Chí Minh – phân khu 4 | `pos-vvhm-pk4-plc` | 14 086 | 3 232 | **22,94 %** | 3 232 | 0 | `TRAFFIC_COUNT_MONITOR` 10 854 |

Nhỏ nhất **22,94 %**, trung vị **51,21 %**, lớn nhất **66,68 %**; gộp chung toàn họ là **40,87 %** (40,09 giờ công trên tổng 98,11 giờ công).

**Họ 2 — PLC vẫn kiêm cả bộ mã của EC (14 vị trí, 13–14 mã).** Đây là các cảng hàng không chưa tách vai trực; vị trí `*-plc` của chúng mang gần như toàn bộ bộ mã, nên tỷ trọng hiệp đồng thấp **không** vì họ ít hiệp đồng mà vì mẫu số bao gồm cả việc điều hành bay.

| Đơn vị | Vị trí trực | Số mã | Tải vị trí (giây) | Hiệp đồng (giây) | Tỷ trọng hiệp đồng | `HANDOFF_COORD` | `CROSS_SECTOR_COORD` |
|---|---|---:|---:|---:|---:|---:|---:|
| Cát Bi – APP | `pos-vvci-app-phankhu-plc` | 13 | 8 381 | 1 577 | **18,82 %** | 1 577 | 0 |
| Pleiku | `pos-vvpk-ctr-plc` | 14 | 3 506 | 628 | **17,92 %** | 628 | 0 |
| Vinh | `pos-vvvh-ctr-plc` | 14 | 3 137 | 351 | **11,20 %** | 351 | 0 |
| Điện Biên Phủ | `pos-vvdh-ctr-plc` | 14 | 2 883 | 306 | **10,62 %** | 306 | 0 |
| Liên Khương | `pos-vvdl-ctr-plc` | 14 | 4 767 | 491 | **10,30 %** | 491 | 0 |
| Thọ Xuân | `pos-vvth-ctr-plc` | 14 | 347 | 31 | **8,84 %** | 31 | 0 |
| Chu Lai | `pos-vvca-ctr-plc` | 14 | 1 082 | 92 | **8,48 %** | 92 | 0 |
| Đồng Hới | `pos-vvtx-ctr-plc` | 14 | 1 622 | 137 | **8,46 %** | 137 | 0 |
| Điện Biên | `pos-vvdb-ctr-plc` | 14 | 190 | 15 | **8,02 %** | 15 | 0 |
| Cần Thơ | `pos-vvct-ctr-plc` | 14 | 1 912 | 152 | **7,97 %** | 152 | 0 |
| Phù Cát | `pos-vvpb-ctr-plc` | 14 | 2 705 | 214 | **7,90 %** | 214 | 0 |
| Côn Sơn | `pos-vvcs-ctr-plc` | 14 | 3 164 | 245 | **7,74 %** | 245 | 0 |
| Buôn Ma Thuột | `pos-vvbm-ctr-plc` | 14 | 1 600 | 122 | **7,62 %** | 122 | 0 |
| Tuy Hoà | `pos-vvpc-ctr-plc` | 14 | 1 916 | 122 | **6,37 %** | 122 | 0 |

Nhỏ nhất **6,37 %**, trung vị **8,48 %**, lớn nhất **18,82 %**; gộp chung **12,05 %**.

### 4.2 Đọc hai bảng trên như thế nào

Ở họ 1, trung vị **51,21 %** tải của vị trí PLC là hiệp đồng, và **toàn bộ** phần đó là loại gắn với lưu lượng (`HANDOFF_COORD`). Phần còn lại là `TRAFFIC_COUNT_MONITOR` — theo dõi số lượng tàu bay, **không phải** hiệp đồng.

Nên câu *con số PLC là cận dưới đến mức nào* có câu trả lời bằng số: phần hiệp đồng đang đo được là **100 % loại gắn lưu lượng, 0 % năm loại còn lại**. Bốn loại còn lại (thời tiết, quân sự, kỹ thuật, ATFM) có mã nhưng số lần bằng 0 vì không suy được từ quỹ đạo; riêng cuộc gọi đến từ đơn vị khác thì về nguyên tắc **không thể** suy từ quỹ đạo của chính đơn vị mình. Thiếu hụt này **không** quy được thành một hệ số nhân, vì chưa có nguồn nào cho biết tỷ lệ giữa hiệp đồng gắn lưu lượng và hiệp đồng không gắn lưu lượng tại Việt Nam.

## 5. Có nguồn số liệu hiệp đồng thật không?

Đã tìm trong kho tài liệu `D:\OneDrive - Tong cong ty Quan ly bay Viet Nam - Cong ty TNHH\Ban ATCLAN\` và trong repo.

### 5.1 KHÔNG TÌM THẤY: thống kê tổng hợp số cuộc hiệp đồng

Không có nhật ký hotline theo ca, không có biểu mẫu bàn giao ca mang cột đếm, không có báo cáo thống kê công tác điều hành bay nào có cột *số lần hiệp đồng*. Cụ thể đã kiểm và **không có số đếm**:

- `…\Ban ATCLAN\Hoạt đông bay ngày\2026\Tháng 11\17.11 BC T11-2026 ký final (sua).docx` — báo cáo tháng, 76 đoạn văn và 02 bảng, **không nhắc chữ *hiệp đồng* lần nào**.
- `…\Ban ATCLAN\Hoạt đông bay ngày\2026\Tháng 11\Tong_hop_Muc_5_Hoat_dong_bay_16_10_den_15_11_2026.xlsx` — tổng hợp 453 dòng các trường hợp bay chờ / tiếp cận hụt / quay lại sân. Chữ *hiệp đồng* **có** xuất hiện, nhưng chỉ trong **văn tường thuật tự do** của từng vụ việc (*“APP đã hiệp đồng thông báo…”*), **không** thành cột đếm.
- `…\Ban ATCLAN\Văn Bản ATS\Manop\VBHD\MN\fwdloaquocnoi\` — các văn bản hiệp đồng (LoA) giữa ACC HCM, ACC Hà Nội và các đơn vị. Đây là **quy trình và thủ tục**, không kèm số liệu đếm.

Trong repo cũng không có. Lưu ý một bẫy: `docs/ATWI_ASSESSMENT_THANG11.md` **có** cột *Chuyển giao vào* với các con số 574, 775, 1 068… nhưng đó là **sản phẩm của chính bộ tính này**, không phải nguồn độc lập. Lấy nó làm nguồn đối chứng là lập luận vòng tròn.

### 5.2 CÓ nguồn NGUYÊN THUỶ, nhưng chưa ai tổng hợp

Phát hiện đáng giá hơn: **hệ thống ghi âm điện thoại hotline (VCCS) có ghi lại từng cuộc hiệp đồng**, và các bản trích lục đã có **dấu thời gian từng cuộc**. Ví dụ đã mở xem:

- `…\Ban ATCLAN\Sự cố KL\2026 Sự cố\04.IGO1634 VVNB 24.01\Yc 26.01\Trích lục hiệp đồng giữa APP-TWR.docx` — tiêu đề *“Trích lục hiệp đồng Hotline rời TWR-APP”*, nội dung là lời thoại từng cuộc gọi kèm mốc giờ (`10:58:57`, `11:03:32`, …).
- `…\Ban ATCLAN\Sự cố KL\2026 Sự cố\04.IGO1634 VVNB 24.01\du lieu ghi am dien thoai hotline  APP-TWR 24.1.2026\` — dữ liệu ghi âm gốc, tách riêng *hiep dong APP VCCS* và *hiep dong TWR vccs*.
- `…\Ban ATCLAN\Sự cố KL\2025 Sự cố\39.CXA869.B738 ZSAM-VVNB 12.8\…\ghiam_hiepdongtwr.12.08.2025(7h50-8h45)` — ghi âm hiệp đồng TWR trong một cửa sổ 55 phút.
- `…\Ban ATCLAN\Sự cố KL\2024\KL\MN\RAJA01 18.6\BẢN CHÉP GHI ÂM ctac hiệp đồng PK4.doc` — bản chép ghi âm công tác hiệp đồng phân khu 4.

Tất cả đều được trích xuất **theo vụ việc**, trong một cửa sổ vài chục phút, phục vụ điều tra sự cố — **không** theo ca trực và **không** tổng hợp. Nghĩa là dữ liệu gốc **đang tồn tại và đếm được**, chỉ thiếu một lần trích xuất theo ca/ngày.

> **Chưa nạp bất kỳ tệp nào trong mục 5.2 vào dự án.** Đây là hồ sơ điều tra sự cố; việc dùng chúng làm số liệu định biên cần đơn vị quyết định về phạm vi và mục đích sử dụng.

## 6. Kết luận dứt khoát

| Kết luận của báo cáo tháng 11 | Độ bất định thời điểm hiệp đồng có lật được không |
|---|---|
| Nút nghẽn nằm ở ACC chứ không ở cảng hàng không | **Không lật được.** Xếp theo `ATWI_mean`, top 5 và top 10 giữ nguyên cả thứ tự lẫn thành phần ở cả bốn giá trị N; `ATWI_mean` lệch nhiều nhất 1,21 %, tải tuyệt đối lệch nhiều nhất 0,36 %. |
| ACC Hà Nội – phân khu 4 là phân khu căng nhất | **Không lật được.** Đứng đầu ở cả bốn giá trị N theo cả hai chỉ số; `ATWI_mean` lệch 0,14 %, `ATWI_p95` lệch 1,34 %. |
| Số KSVKL cần thiết quy từ `ATWI_p95` | **Phải kèm dải.** `ATWI_p95` lệch trung vị 4,67 %, phân vị 90 là 10,47 %, lớn nhất 20,85 %. Vì `ksvkl_can_thiet_p95` tỷ lệ thuận với `ATWI_p95`, con số này mang nguyên dải đó. |
| Thứ hạng chi tiết theo `ATWI_p95` | **Không vững ở những cặp sát nhau.** Top 5 đổi thành phần ở mọi N ≥ 120 s; top 10 thì không. |
| Mức tải (band) của từng cơ sở | **Không vững với 8/45 cơ sở** nằm sát ngưỡng, nặng nhất nhảy 2 bậc. Mức tải được phân từ `ATWI_max` nên nó thừa hưởng trọn độ nhạy của chỉ số đó — xem mục 3.3. |
| Giá trị `ATWI_max` | **Không dùng được làm căn cứ.** Lệch trung vị 11,83 %, lớn nhất 25,48 % chỉ do đổi một giả thiết. Báo cáo đã không xếp hạng theo chỉ số này. |
| Con số của vị trí PLC | **Là cận dưới.** Phần hiệp đồng đo được chỉ gồm loại gắn lưu lượng, chiếm trung vị 51,21 % tải PLC ở họ bộ mã hiệp đồng thuần (gộp chung 40,87 %). Năm loại hiệp đồng còn lại đều bằng 0 vì không có nguồn — xem mục 4. |

**Trả lời trực tiếp câu hỏi ban đầu.** Lập luận *“với cửa sổ 5 phút thì số lần quan trọng hơn thời điểm”* **đúng với tổng tải và với `ATWI_mean`** (lệch ≤ 0,36 % và ≤ 1,21 %), và vì báo cáo xếp hạng theo `ATWI_mean` nên **kết luận chính của báo cáo không bị lung lay**. Nhưng lập luận đó **không đúng với các chỉ số đỉnh**: `p95` lệch trung vị 4,67 % và `max` lệch trung vị 11,83 %. Lý do là số hạng độ phức tạp `min(3, số_tàu_bay/10)` tính theo từng cửa sổ, nên chuyển một cuộc hiệp đồng sang cửa sổ khác **có** đổi giá của nó — tổng theo giờ không bảo toàn tuyệt đối như lập luận giả định, chỉ gần bảo toàn.

## 7. Tái lập

```bash
# 1. Bốn lần chạy, khác nhau đúng một tham số
for N in 0 120 180 300; do
  PYTHONUTF8=1 PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe \
    "FTS Server/tools/tinh_atwi_moi_co_so.py" \
    --track "FTS Server/scenario/thang11_atwi/TOANQUOC-PEAK-20261129.track.json" \
    --thoi-diem-goc 2026-11-29T00:00:00Z \
    --hiep-dong-truoc-s "$N" \
    --thu-muc-ket-qua "<thư mục>/n$N" \
    --giu-ban-ghi-cu --xoa-ban-ghi
done

# 2. Kiểm bất biến số lần HANDOFF_COORD (giữ bản ghi để đọc task counts)
#    thêm: --chi VVCI,VVCI-APP,VVCI-TWR,VVHN-4,VVTS-TWR  (bỏ --xoa-ban-ghi)

# 3. Bài kiểm khoá hành vi
.venv/Scripts/python.exe -m pytest tests/test_tinh_atwi_moi_co_so.py -k hiep_dong -q
```

Dấu vân tay bộ cấu hình dùng cho phép đo này (SHA-256) — đổi tệp nào thì số liệu trên không so trực tiếp được nữa:

| Tệp | SHA-256 |
|---|---|
| `FTS Server/data/atwi_positions.json` | `9a31d041446a0a88bd8c33da9ffa22e2a7812ee1736a36b7cf3bcf9905d317e6` |
| `FTS Server/data/atwi_task_index.json` | `5db689e1df6cfeb4353812e4d7010af02cd9e065fe4ca51904a7b253ccc94a5e` |
| `FTS Server/data/atwi_models.json` | `99ba069f095838dca38a1565fd729a76287489f63fadbd44b40bff75eaadd77a` |

