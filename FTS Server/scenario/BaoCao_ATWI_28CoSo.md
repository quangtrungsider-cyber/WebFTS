# Bản đánh giá ATWI — toàn bộ 25 cơ sở điều hành bay

**Ngày lập:** 26/12/2026 · **Cập nhật phạm vi và biên chế:** 27/12/2026 · **Trạng thái mô hình:** `draft`, **chưa được phê duyệt cho KPI chính thức**

> **Phạm vi đã đổi từ 28 xuống 25 cơ sở (27/12/2026).** Người dùng chốt *"PR và KP là sân bay quân sự"*,
> nên **Phan Rang (VVPR)** và **Kép (VVKP)** bị loại khỏi phạm vi đánh giá — xử lý giống Vũng Tàu (VVVT)
> và Gia Lâm (VVGL) từ trước. **Gia Bình (VVGB)** cũng được gỡ vì không nằm trong quyết định đó và
> **đang chờ người dùng quyết**. Tên tệp (`*28CoSo*`) giữ nguyên để không kéo theo một loạt đổi đường dẫn.
>
> **Các con số ATWI dưới đây ĐÃ được tính lại ngày 28/12/2026** theo bộ mã tác vụ sau khi sửa biên chế
> (26–27/12/2026) — đã chạy đủ chuỗi `_atwi_mang_21122026.py` → `_atwi_tonghop_28coso.py`, nên **trích dẫn
> được**. Riêng Long Thành còn chạy lại cả mô phỏng headless 48 chuyến (xem
> `BaoCao_ATWI_TSN_LongThanh_48chuyen.md`). Lần tính này đổi khá nhiều con số: khi ba mã
> `MILITARY_COORD`, `SYSTEM_DEGRADED`, `TRAFFIC_COUNT_MONITOR` chuyển từ vị trí **điều hành** sang vị trí
> **hiệp đồng**, vị trí nặng nhất của Tân Sơn Nhất / Nội Bài / Đà Nẵng / Cam Ranh đổi từ vị trí điều hành
> sang `Trực hiệp đồng TWR (PLC)`, còn Phú Quốc sang `Trực hiệp đồng APP`. Đây là **cùng một quy luật** đã
> ghi ở mục 3 cho ACC Hà Nội: tải của vị trí hiệp đồng đến từ dữ liệu đo thật (số lần tàu bay vào phân khu),
> nên khi bộ mã hiệp đồng được gom đúng chỗ thì vị trí hiệp đồng trở thành nơi tải cao nhất.

25 cơ sở = 23 sân bay + 2 cơ sở kiểm soát đường dài (ACC Hà Nội, ACC Hồ Chí Minh).
Tổng **88 vị trí trực**, trong đó **87 vị trí chịu tải** (vị trí còn lại là trực hiệp đồng TWR/GCU Phú Quốc —
chưa có mã tác vụ nào ánh xạ đúng vai trò này, xem mục 5).

**Đánh giá được 23/25 cơ sở.** Hai cơ sở còn lại không đủ dữ liệu, nêu rõ ở mục 4 — **bỏ trống chứ không điền 0**, vì 0 sẽ bị đọc thành "không có tải".

---

## 1. ⚠️ Đọc bảng này thế nào

Ba nguồn dữ liệu vào khác nhau và **hai cỡ cửa sổ khác nhau**. Cửa sổ càng ngắn thì đỉnh càng cao.
**Không xếp hạng trực tiếp giữa các nhóm.**

| Nhóm | Nguồn | Cửa sổ | Cơ sở |
|---|---|---|---|
| 21 sân bay | tệp kịch bản `MANG-<ICAO>-21122026.scn` (kịch bản toàn mạng 21/12/2026, 2.144 chuyến giờ thật) | 60 phút | VVTS, VVNB, VVDN, VVPQ, VVCR, VVCI, … |
| Long Thành | vệt bay mô phỏng headless, kịch bản 48 chuyến | **5 phút** | VVLT |
| ACC Hà Nội | **vệt bay ADS-B THẬT** ngày 05/6/2026 (823.255 bản ghi, 1.639 tàu bay) | 60 phút | VVHN |

ACC Hà Nội là cơ sở **duy nhất** trong cả bảng dùng vệt bay thật, không phải mô phỏng.

---

## 2. Bảng tổng hợp

Ngưỡng: Bình thường ≤ 60 % · Theo dõi ≤ 75 % · Cao ≤ 85 % · **Tới hạn > 85 %**

Bảng dưới đây **do `_atwi_tonghop_28coso.py` tự ghi** từ `ATWI-TONGHOP-28COSO.json` —
không gõ tay, nên không lệch với số liệu gốc. Chạy lại bộ tổng hợp là bảng tự cập nhật.

<!-- BANG-TU-SINH:BAT-DAU -->
| ICAO | Cơ sở | Đỉnh | Toàn kỳ | Vị trí | Cửa sổ | Vị trí nặng nhất |
|---|---|---:|---:|---:|---:|---|
| VVTS | Tân Sơn Nhất | **192,97 %** | **136,67 %** | 7 | 60 ph | Trực hiệp đồng TWR (PLC) |
| VVNB | Nội Bài | **164,09 %** | **111,88 %** | 6 | 60 ph | Trực hiệp đồng TWR (PLC) |
| VVLT | Long Thành | **126,00 %** | — | 2 | **5 ph** | Trực điều hành TWR Long Thành |
| VVDN | Đà Nẵng | **100,53 %** | 50,63 % | 5 | 60 ph | Trực hiệp đồng TWR (PLC) |
| VVHN | ACC Hà Nội | 73,25 % | — | 8 | 60 ph | Trực điều hành Phân khu 1 ACC Hà Nội |
| VVPQ | Phú Quốc | 37,10 % | 16,74 % | 5 | 60 ph | Trực hiệp đồng APP |
| VVCR | Cam Ranh | 21,46 % | 10,10 % | 5 | 60 ph | Trực hiệp đồng TWR (PLC) |
| VVDL | Liên Khương | 11,23 % | 4,05 % | 2 | 60 ph | KSVKL điều hành CTR Liên Khương — EC |
| VVPB | Phú Bài | 11,08 % | 2,53 % | 2 | 60 ph | KSVKL điều hành CTR Phú Bài — EC |
| VVCI | Cát Bi | 8,33 % | 3,89 % | 4 | 60 ph | KSVKL phân khu tiếp cận Cát Bi – Vân Đồn (Cát Bi) — PLC |
| VVVH | Vinh | 7,36 % | 2,69 % | 2 | 60 ph | KSVKL điều hành CTR Vinh — EC |
| VVCS | Côn Đảo | 7,36 % | 2,31 % | 2 | 60 ph | KSVKL điều hành CTR Côn Sơn — EC |
| VVTX | Thọ Xuân | 7,00 % | 1,41 % | 2 | 60 ph | KSVKL điều hành CTR Thọ Xuân — EC |
| VVPK | Pleiku | 7,00 % | 2,22 % | 2 | 60 ph | KSVKL điều hành CTR Pleiku — EC |
| VVCT | Cần Thơ | 6,77 % | 2,08 % | 2 | 60 ph | KSVKL điều hành CTR Cần Thơ — EC |
| VVPC | Phù Cát | 6,51 % | 1,43 % | 2 | 60 ph | KSVKL điều hành CTR Phù Cát — EC |
| VVDH | Đồng Hới | 5,81 % | 3,80 % | 2 | 60 ph | KSVKL điều hành CTR Đồng Hới — EC |
| VVBM | Buôn Ma Thuột | 5,02 % | 2,79 % | 2 | 60 ph | KSVKL điều hành CTR Buôn Ma Thuột — EC |
| VVTH | Tuy Hoà | 5,02 % | 3,49 % | 2 | 60 ph | KSVKL điều hành CTR Tuy Hoà — EC |
| VVCA | Chu Lai | 3,75 % | 1,12 % | 2 | 60 ph | KSVKL điều hành CTR Chu Lai — EC |
| VVRG | Rạch Giá | 3,75 % | 0,70 % | 2 | 60 ph | KSVKL điều hành CTR Rạch Giá — EC |
| VVDB | Điện Biên | 2,98 % | 1,69 % | 2 | 60 ph | KSVKL điều hành CTR Điện Biên — EC |
| VVVD | Vân Đồn | 2,26 % | 1,97 % | 2 | 60 ph | Trực hiệp đồng TWR Vân Đồn |
| VVHM | ACC Hồ Chí Minh | — | — | 14 | — | **không đánh giá được** |
| VVCM | Cà Mau | — | — | 2 | — | **không đánh giá được** |

4 cơ sở vượt ngưỡng tới hạn: **Tân Sơn Nhất, Nội Bài, Long Thành, Đà Nẵng**.
<!-- BANG-TU-SINH:KET-THUC -->

---

## 3. ACC Hà Nội — nguồn duy nhất dùng vệt bay thật

| Vị trí | Đỉnh | **Đỉnh (chỉ tải đo thật)** | Trung bình | Đỉnh lưu lượng | Năng lực công bố | Tỷ lệ |
|---|---:|---:|---:|---:|---:|---:|
| Điều hành Phân khu 1 | 73,25 % | **28,92 %** | 44,11 % | 68 tàu @ 09:00 | 60/giờ | **113 %** |
| Điều hành Phân khu 4 | 53,92 % | **24,86 %** | 36,96 % | 79 tàu @ 10:00 | 60/giờ | **132 %** |
| Hiệp đồng Phân khu 4 | 49,50 % | **49,50 %** | 31,89 % | 79 tàu @ 07:00 | 60/giờ | **132 %** |
| Hiệp đồng Phân khu 3 | 44,92 % | **44,92 %** | 24,29 % | 64 tàu @ 06:00 | 52/giờ | **123 %** |
| Hiệp đồng Phân khu 1 | 40,33 % | **40,33 %** | 23,41 % | 68 tàu @ 09:00 | 60/giờ | **113 %** |
| Điều hành Phân khu 2 | 40,19 % | 13,03 % | 24,17 % | 47 tàu @ 09:00 | 52/giờ | 90 % |
| Điều hành Phân khu 3 | 32,94 % | 16,61 % | 21,46 % | 64 tàu @ 10:00 | 52/giờ | **123 %** |
| Hiệp đồng Phân khu 2 | 30,25 % | **30,25 %** | 14,32 % | 47 tàu @ 09:00 | 52/giờ | 90 % |

**Phát hiện đáng chú ý nhất của cả bản đánh giá:** không vị trí nào của ACC Hà Nội vượt ngưỡng tới hạn
(cao nhất 73,25 %), nhưng **lưu lượng giờ cao điểm vượt năng lực công bố ở 3/4 phân khu** — Phân khu 4
đạt 79 tàu bay/giờ so với năng lực 60 (**132 %**). Hai con số này đo hai thứ khác nhau: ATWI đo *tải công
việc của KSVKL*, còn năng lực công bố là *giới hạn thông qua của phân khu*. Vượt năng lực mà ATWI chưa
tới hạn nghĩa là **giới hạn đang nằm ở năng lực vùng trời, không phải ở sức người**.

Lưu ý khi đọc cột "đỉnh": với **vị trí điều hành**, phần lớn tải là proxy (Phân khu 1: 73,25 % → chỉ
28,92 % là tải đo thật) vì vệt bay ADS-B không kèm nhật ký huấn lệnh. Còn với **vị trí hiệp đồng**, hai
con số **bằng nhau** — toàn bộ tải của chúng đến từ dữ liệu đo thật (số lần tàu bay vào phân khu).
Đây là cùng một quy luật đã thấy ở Tân Sơn Nhất: vị trí hiệp đồng mới là nơi tín hiệu tải đáng tin.

---

## 4. Hai cơ sở không đánh giá được, và cần gì

| Cơ sở | Vì sao | Cần gì |
|---|---|---|
| **ACC Hồ Chí Minh** (14 vị trí) | Có **07 phân khu**, nhưng dữ liệu vệt bay duy nhất trong dự án chỉ phủ **2/7 phân khu** (Sector 1 và 5) trong **20 phút** (07:30–07:50 UTC 05/6/2026). Các kịch bản `MANG-<ICAO>` cũng không dùng được: mỗi kịch bản chỉ mô phỏng vùng quanh một sân bay, không có vệt bay xuyên FIR nên không đo được tải đường dài. | Vệt bay ADS-B toàn FIR Hồ Chí Minh ít nhất 24 giờ, có gán phân khu 1–7 — tương đương tệp `han_tracks_20260605.csv` đã có cho ACC Hà Nội. |
| **Cà Mau** | Không có chuyến bay trong kịch bản mạng ngày 21/12/2026. | Kịch bản cho một ngày *có* chuyến bay tại Cà Mau. |

Ba cơ sở trước đây nằm ở mục này — **Gia Bình, Kép, Phan Rang** — đã **ra khỏi phạm vi** ngày 27/12/2026
(xem khung đầu báo cáo), nên không còn là "khoảng trống dữ liệu" nữa.

ACC Hồ Chí Minh là khoảng trống lớn nhất: **14 vị trí trực** — nhiều hơn cả Tân Sơn Nhất — hoàn toàn chưa
có số liệu, và nó phục vụ FIR có mật độ cao nhất nước.

---

## 5. Mười ba vị trí không chịu tải — và vì sao

Mô hình 15 tác vụ không có tác vụ nào ứng với vai trò quản lý/giám sát kíp trực, nên các vị trí này
không đo được tải. Đây **không phải lỗi dữ liệu** — khác hẳn lỗi cũ (5 vị trí *hiệp đồng* bị bỏ trống
`taskCodes`, nay đã vá; vị trí hiệp đồng là vị trí chịu tải thật).

| Cơ sở | Vị trí |
|---|---|
| Tân Sơn Nhất | Kíp trưởng APP, Kíp trưởng TWR/GCU, Giám sát tăng cường TWR, Kíp trưởng GCU |
| Nội Bài | Kíp trưởng APP, Kíp trưởng TWR/GCU, Giám sát tăng cường TWR, AMAN/DMAN (APP), AMAN/DMAN (TWR) |
| Long Thành | Kíp trưởng |
| Cát Bi | Quản lý, điều hành kíp |
| ACC Hà Nội, ACC HCM | Kíp trưởng (mỗi nơi 1) |

**Cát Bi là ngoại lệ đáng ghi nhận.** Người quản lý kíp ở đó *không* phải giám sát thuần: MANOP mục
2.6.3.1 ghi họ "trực tiếp thực hiện công tác điều hành bay trong ca trực tại vị trí trực điều hành/trực
hiệp đồng". Tải của họ **đã nằm ở chính vị trí họ ngồi**, nên để trống ở đây là để **tránh đếm trùng**,
không phải vì mô hình thiếu tác vụ.

---

## 6. Công thức và tham số

```
Localized = Base × (1 + 0,18·Weather + 0,22·Military + 0,14·Airport_Surface + 0,30·Degraded)
ATWI %    = Localized / (số_KSVKL × 3600)
```

Nguồn: đặc tả gốc v2.1, khoá bằng `tests/test_atwi_dac_ta_v21.py` (khớp 13/13 dòng mẫu).
**Hệ số địa phương hoá = 1,00** ở mọi cơ sở trong bản này: không kịch bản nào và không vệt bay nào kèm
nhãn bối cảnh (thời tiết xấu / hoạt động quân sự / suy giảm hệ thống), nên cả bốn mức đều bằng 0.

Hai tác vụ **không áp dụng cho ACC** và luôn bằng 0, có test chặn: `RUNWAY_SEQUENCE` và
`AIRPORT_SURFACE_FEEDBACK` — cơ sở kiểm soát đường dài không có đường CHC và không có khu di chuyển
mặt đất. Gán vào là bịa tải.

Phân cách dùng để đếm xung đột khác nhau theo loại vùng trời:
**5 NM / 1000 ft** cho đường dài (ACC, ICAO Doc 4444 RVSM) và **3 NM / 1000 ft** cho khu vực tiếp cận.
Cả hai đều loại cặp tàu **nối đuôi cùng tuyến** (lệch hướng ≤ 30°) — đó là giãn cách tối thiểu bình
thường, không phải xung đột.

---

## 7. Tệp sản phẩm

| Tệp | Nội dung |
|---|---|
| `_atwi_acc.py` | Bộ đánh giá hai cơ sở ACC từ vệt bay ADS-B thật |
| `_atwi_tonghop_28coso.py` | Bộ gộp ba nguồn kết quả thành một bảng |
| `atwi_acc/atwi_vvhn_acc_hanoi.json` | Kết quả ACC Hà Nội — từng giờ, từng phân khu, từng tác vụ |
| `atwi_acc/atwi_vvhm_acc_hcm.json` | ACC HCM — ghi rõ vì sao không đánh giá được và cần gì |
| `atwi_acc/ATWI-TONGHOP-28COSO.json` | Bảng tổng hợp 25 cơ sở (tên tệp giữ `28COSO` là lịch sử — số thật đọc ở khoá `tong_so_co_so`) |
| `mang_21122026/ATWI-<ICAO>.json` | Kết quả 21 sân bay |
| `atwi_tsn_lt/atwi_vvlt_48chuyen.json` | Kết quả Long Thành |
| `tests/test_atwi_tonghop_28coso.py` | 16 bài kiểm chứng độc lập |

Tái lập:

```
python "FTS Server/scenario/_atwi_mang_21122026.py"      # 21 sân bay
python "FTS Server/scenario/_atwi_acc.py"                # 2 cơ sở ACC
python "FTS Server/scenario/_atwi_tonghop_28coso.py"     # gộp bảng
```
