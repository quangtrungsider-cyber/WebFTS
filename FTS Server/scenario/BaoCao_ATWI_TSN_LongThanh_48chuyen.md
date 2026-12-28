# Bản đánh giá ATWI — Tân Sơn Nhất và Long Thành (kịch bản 48 chuyến)

**Ngày lập:** 25/12/2026 · **Trạng thái mô hình:** `draft`, **chưa được phê duyệt cho KPI chính thức**

Hai kịch bản 48 chuyến:

| Kịch bản | Tệp | Tàu bay | Thời lượng đo |
|---|---|---|---|
| Tân Sơn Nhất | `Kich_ban_TSN-LT_NEW/VVTS-48F-TS426.scn` | 48 (24 ARR / 24 DEP) | 5.145 s (18 cửa sổ) |
| Long Thành | `Kich_ban_TSN-LT_NEW/VVLT-48CHUYEN-LT754-23R23L.scn` | 48 | 6.200 s (21 cửa sổ) |

Dữ liệu vào là **vệt bay thật đo từ mô phỏng headless** (1 mẫu/giây), không phải lịch dự kiến.
Bộ phân tích: `_atwi_tsn_lt_48chuyen.py`. Kiểm chứng độc lập: `tests/test_atwi_tsn_lt_48chuyen.py` (14 bài).

---

## 1. Kết luận ngắn

**Không kết luận được là quá tải.** Các vị trí **điều hành** (APP TSN, TWR TSN, EC Long Thành) báo vượt ngưỡng tới hạn
ở 11/18, 11/18 và 10/21 cửa sổ, nhưng **toàn bộ phần vượt ngưỡng đến từ tác vụ suy ra (proxy), không từ dữ liệu đo thật**.
Nếu chỉ tính tải đo được thật thì **không cửa sổ nào** của ba vị trí này vượt 85 %.

**Tín hiệu thật duy nhất nằm ở vị trí hiệp đồng, không phải vị trí điều hành.**
`Trực hiệp đồng ARR/TMC Tân Sơn Nhất` đạt **126,7 %** — và con số này **100 % từ dữ liệu đo thật**
(10 tàu bay vào vùng trách nhiệm trong 5 phút × (15 s chuyển giao + 18 s hiệp đồng liên phân khu) = 330 s,
cộng 10 tàu × 5 s đếm/theo dõi luồng = 50 s, tổng **380 s > 300 s** khả dụng).
Đây là điểm đáng xem xét về định biên, không phải nhiễu đo.

> **Số liệu đã tính lại ngày 28/12/2026** theo bộ mã tác vụ sau khi người dùng chốt biên chế 26–27/12/2026
> (EC = điều hành bay, PLC = hiệp đồng). Ba mã `MILITARY_COORD`, `SYSTEM_DEGRADED`,
> `TRAFFIC_COUNT_MONITOR` chuyển từ vị trí **điều hành** sang vị trí **hiệp đồng**, nên tải của các vị trí
> hiệp đồng **tăng** (110 → 126,7 %) còn tải của APP **giảm** (198 → 165,3 %); ngược lại `Trực điều hành TWR`
> đổi từ 04 mã lên 09 mã — nhận thêm sáu mã giám sát/huấn lệnh (`SURV_SCAN` giữ nguyên, thêm
> `CONFLICT_CHECK`, `STCA_RESPONSE`, `VECTOR_OR_DIRECT`, `ALTITUDE_CHANGE`, `SPEED_CONTROL`,
> `RUNWAY_VISUAL_SCAN`) và nhường `TRAFFIC_COUNT_MONITOR` cho vị trí hiệp đồng — nên **tăng từ 54 %
> lên 99,3 %** và lần đầu vượt ngưỡng tới hạn.
> Vệt bay dùng lại đúng hai kịch bản cũ (tệp `.scn` không đổi) — xem mục 8.

---

## 2. Kết quả theo vị trí trực

Ngưỡng mô hình: Bình thường ≤ 60 % · Theo dõi ≤ 75 % · Cao ≤ 85 % · **Tới hạn > 85 %**

### 2.1 Tân Sơn Nhất

| Vị trí trực | Đỉnh | **Đỉnh (chỉ tải đo thật)** | Trung bình | Tàu bay lúc đỉnh | Số cửa sổ > 85 % | Mức |
|---|---:|---:|---:|---:|---:|---|
| Trực điều hành ARR TSN ¹ | 165,3 % | **26,7 %** | 89,9 % | 16 | 11/18 (thật: **0**) | Tới hạn |
| Trực điều hành TMC TSN ¹ | 165,3 % | **26,7 %** | 89,9 % | 16 | 11/18 (thật: **0**) | Tới hạn |
| Trực hiệp đồng ARR TSN ¹ | 126,7 % | **126,7 %** | 45,8 % | 10 | 2/18 (thật: **2**) | Tới hạn |
| Trực hiệp đồng TMC TSN ¹ | 126,7 % | **126,7 %** | 45,8 % | 10 | 2/18 (thật: **2**) | Tới hạn |
| Trực điều hành TWR TSN | 99,3 % | **37,3 %** | 64,1 % | 10 | 11/18 (thật: **0**) | Tới hạn |
| Trực hiệp đồng TWR TSN | 63,3 % | 63,3 % | 40,4 % | 5 | 0/18 | Theo dõi |
| Trực điều hành GCU | 0,0 % ² | 0,0 % | 0,0 % | 5 | 0/18 | — |

¹ **Cận trên — không cộng dồn hai dòng.** MANOP tách ARR TSN và TMC TSN thành **hai** phân khu riêng,
nhưng ranh giới ARR TSN là **cấu hình động theo hướng đường CHC đang dùng** (nhiều đa giác theo tầng độ cao)
và dự án chưa số hoá được. Vì vậy cả hai vị trí đều đo trên **cùng** vùng TMC 40 NM. Con số là tải *nếu một vị trí gánh toàn bộ vùng*;
tải thực tế sau khi chia hai phân khu sẽ **thấp hơn**.

² Bằng 0 là **đúng bản chất**, không phải lỗi dữ liệu: vị trí GCU chỉ mang **đúng một** mã tác vụ
(`AIRPORT_SURFACE_FEEDBACK`), mà kịch bản chưa mô phỏng pha lăn/gate. Đã ghi rõ trong trường căn cứ
(`AIRPORT_SURFACE_FEEDBACK: KHONG`).

> **Bảng này rút từ 11 dòng xuống 7 dòng ngày 28/12/2026.** Bản trước liệt kê `Trực cấp huấn lệnh
> (Delivery)`, `Trực điều hành/hiệp đồng GCU 1` và `GCU 2` — cấu hình biên chế **không mô hình hoá**
> những vị trí đó: Tân Sơn Nhất chỉ có **01** vị trí GCU (`pos-vvts-gcu`) và **không** có vị trí
> Delivery (mô hình 15 tác vụ chưa có mã nào cho việc cấp huấn lệnh đường dài). Bốn dòng kia không
> bị gộp hay chia lại — chúng đơn giản là **không tồn tại** trong `atwi_positions.json`.

Bốn vị trí không xuất hiện trong bảng — `Trực Kíp trưởng APP`, `Trực Kíp trưởng TWR/GCU`,
`Trực giám sát tăng cường TWR`, `Trực Kíp trưởng GCU` — là **vị trí giám sát**, mô hình 15 tác vụ
hiện tại không có tác vụ nào ứng với vai trò quản lý kíp trực nên không đo được tải. Đã gắn cờ
`can_xac_nhan` kèm lý do trong `atwi_positions.json`.

### 2.2 Long Thành

| Vị trí trực | Đỉnh | **Đỉnh (chỉ tải đo thật)** | Trung bình | Tàu bay lúc đỉnh | Số cửa sổ > 85 % | Mức |
|---|---:|---:|---:|---:|---:|---|
| Trực điều hành TWR Long Thành (EC) | 126,0 % | **50,0 %** | 65,2 % | 15 | 10/21 (thật: **0**) | Tới hạn |
| Trực hiệp đồng TWR Long Thành (PLC) | 84,3 % | 84,3 % | 38,5 % | 11 | 0/21 | Cao |

Long Thành **không có vị trí APP** — dịch vụ tiếp cận do phân khu ARR Long Thành thuộc APP Tân Sơn Nhất
đảm nhiệm (TLKT mục 2.3.1). Cũng **không bố trí trực riêng GCU/Delivery**, dù hạ tầng có cấp tần số
GND 1/GND 2/Delivery.

---

## 3. Vì sao con số "đỉnh" cao hơn hẳn "đỉnh chỉ tải đo thật"

Mô hình 15 tác vụ cần biết KSVKL **đã phát bao nhiêu huấn lệnh**. Hai kịch bản này thả tàu bay
**tự do theo hiệu năng BADA** sau điểm hội tụ, nên không có nhật ký huấn lệnh nào. Ba tác vụ
truyền thông vì thế phải **suy ra từ chính biến đổi thật của vệt bay** giữa đầu và cuối mỗi cửa sổ:

| Tác vụ | Ngưỡng suy ra | Phân loại |
|---|---|---|
| `VECTOR_OR_DIRECT` (12 s) | đổi hướng > 15° | PROXY |
| `ALTITUDE_CHANGE` (10 s) | đổi mực bay > 500 ft | PROXY |
| `SPEED_CONTROL` (8 s) | đổi tốc độ > 15 kt | PROXY |

Tàu bay bay SID/STAR **tự nó** đổi hướng, hạ độ cao và giảm tốc theo phương thức — không cần
KSVKL can thiệp. Vì vậy ba tác vụ này bị đếm cho gần như **mọi** tàu bay trong **mọi** cửa sổ.
Ở cửa sổ đỉnh của ARR TSN: 15 lượt đổi hướng + 15 lượt đổi mực + 14 lượt đổi tốc độ = **442 s trên 594 s**,
tức **74 % tải là proxy**.

**Hệ quả:** cột "đỉnh" là **cận trên bi quan**. Muốn con số dùng được cho quyết định định biên thì
phải chạy kịch bản có **nhật ký huấn lệnh thật** của KSVKL (`command_log.jsonl`), hoặc có chuyên gia
gán số huấn lệnh cho từng cửa sổ.

---

## 4. Những gì đo được THẬT (dùng được ngay)

| Tác vụ | Căn cứ |
|---|---|
| `SURV_SCAN`, `TRAFFIC_COUNT_MONITOR` | số tàu bay hiện diện thật trong vùng trách nhiệm |
| `HANDOFF_COORD`, `CROSS_SECTOR_COORD` | số lần tàu bay **thật sự** vào vùng trách nhiệm |
| `RUNWAY_SEQUENCE` | số lần cắt qua ngưỡng 50 ft AGL (cất/hạ cánh thật) |
| `CONFLICT_CHECK`, `STCA_RESPONSE` | cặp tàu bay **cắt hướng** vi phạm phân cách thật |

### Hai bẫy đo lường đã phải gỡ

Lần chạy đầu cho Long Thành ra **399,67 %** — sai, do đếm xung đột:

1. **Phân cách tại sân không đo bằng chuẩn ra đa.** Tàu bay dưới 50 ft AGL đang trên/sát đường CHC;
   lúc đó phân cách do **quy tắc đường CHC** bảo đảm (một tàu một lúc), không phải 3 NM ra đa.
   Không loại thì mỗi lần cất/hạ cánh thành một "xung đột".
2. **Tàu nối đuôi cách nhau 3 NM là giãn cách tối thiểu bình thường, không phải xung đột.**
   Chỉ tính khi hai hướng bay **cắt nhau** (lệch > 30°).

Sau khi gỡ: 38 "xung đột"/13 tàu bay → 1. Đỉnh Long Thành: 399,67 % → **153,0 %**.

---

## 5. Công thức và tham số

```
Localized = Base × (1 + 0,18·Weather + 0,22·Military + 0,14·Airport_Surface + 0,30·Degraded)
ATWI %    = Localized / (số_KSVKL × 3600)
```

Nguồn: đặc tả gốc v2.1 (`FTS_ATWI_Vietnam_Localized_Task_Index_v2_1_Guided.xlsx`, trang `Params`),
đã khoá bằng `tests/test_atwi_dac_ta_v21.py` (khớp 13/13 dòng mẫu).

**Hệ số địa phương hoá trong hai kịch bản này = 1,00** vì cả bốn yếu tố bối cảnh đều ở mức 0
(không thời tiết xấu, không hoạt động quân sự, không suy giảm hệ thống, chưa mô phỏng mặt đất).
Nhờ vậy kết quả **không bị ảnh hưởng** bởi lỗi "tính nhị phân thay vì theo mức độ 0–3" còn tồn tại
trong `WebATM/server/atwi_analyzer.py` — lỗi đó chỉ sai lệch khi có yếu tố bối cảnh.

### Lỗi đã sửa trong lần này: bản vá hệ số trước đó vô hiệu

Commit `fbe6767` sửa sáu hệ số cho khớp đặc tả v2.1, nhưng **chỉ sửa giá trị mặc định trong mã**.
Mã đọc bằng `coefficients.get("weatherCoeff", 0.18)` — mà khoá **vẫn tồn tại** trong
`FTS Server/data/atwi_models.json` với giá trị cũ, nên mặc định mới **không bao giờ được dùng**:

| Hệ số | File dữ liệu (trước 25/12) | Đặc tả v2.1 |
|---|---:|---:|
| `complexityCoeff` | 0,15 | **0,12** |
| `weatherCoeff` | 0,10 | **0,18** |
| `militaryCoeff` | 0,10 | **0,22** |
| `coordinationCoeff` | 0,12 | **0,16** |
| `airportCoeff` | 0,10 | **0,14** |
| `degradedCoeff` | 0,20 | **0,30** |
| Ngưỡng tới hạn | 90 % | **85 %** |

Đã đồng bộ file dữ liệu ngày 25/12/2026.

---

## 6. Vùng trách nhiệm dùng để đo

| Vùng | Giới hạn | Nguồn |
|---|---|---|
| CTR Tân Sơn Nhất | đường khép kín TS01–TS04; mặt đất/nước → 2500 ft; loại C | MANOP APP/TWR TSN PB 05, Chương 4 |
| TMC Tân Sơn Nhất | bán kính 40 NM tâm đài TSH DVOR/DME; 1500 ft → FL165; loại C | MANOP APP/TWR TSN PB 05, Chương 4 |
| CTR Long Thành | đa giác LT04–LT01–LT02–AS26; mặt đất/nước → 2500 ft; loại C | TLKT.QLBMN-LT mục 4.1 |

**Xấp xỉ đã dùng:** toạ độ đài **TSH DVOR/DME không có trong navdata của dự án**, nên tâm vùng TMC
lấy theo điểm tham chiếu sân bay VVTS (`airports.dat`: 10,819 / 106,652). Đài DVOR nằm trong phạm vi
sân bay nên sai số tâm < 1 NM trên bán kính 40 NM — không làm đổi kết quả đếm tàu bay, nhưng vẫn là xấp xỉ.

---

## 7. Cần xác nhận

1. **Ranh giới phân khu ARR Tân Sơn Nhất** — cấu hình động theo hướng CHC, chưa số hoá. Không có nó thì
   không tách được tải ARR và TMC, chỉ báo được cận trên chung.
2. **Toạ độ đài TSH DVOR/DME** — để thay xấp xỉ bằng tâm thật.
3. **Nhật ký huấn lệnh thật** cho hai kịch bản — để thay ba tác vụ proxy bằng số đếm thật. Đây là
   điều kiện bắt buộc nếu muốn dùng con số cho quyết định định biên.
4. **Mâu thuẫn trong bản thảo MANOP PB 06** về việc phân khu ARR Long Thành còn tồn tại hay đã bị
   thay bằng APP Phú Quốc: mục "Các vị trí làm việc" ghi 03 phân khu *có* APP PQ và *không* có ARR LT,
   nhưng mục mô tả phân khu ARR LT **vẫn còn nguyên**, Bảng 005 vẫn liệt kê tần số ARR LT 125.575,
   và quy trình hiệp đồng APP TSN ↔ TWR LT vẫn còn. Ảnh hưởng trực tiếp đến việc Long Thành được
   phục vụ bởi phân khu nào.

---

## 8. Tệp sản phẩm

| Tệp | Nội dung |
|---|---|
| `_chay_headless_tsn_lt_48chuyen.py` | Bộ chạy mô phỏng headless + ghi vệt bay (bước 1) |
| `_atwi_tsn_lt_48chuyen.py` | Bộ phân tích (đọc track, đếm tác vụ, tính ATWI theo vị trí) |
| `atwi_tsn_lt/atwi_vvts_48chuyen.json` | Kết quả Tân Sơn Nhất — từng cửa sổ, từng vị trí, số đếm từng tác vụ |
| `atwi_tsn_lt/atwi_vvlt_48chuyen.json` | Kết quả Long Thành — như trên |
| `tests/test_atwi_tsn_lt_48chuyen.py` | 14 bài kiểm chứng độc lập (tự tính lại tải từ bảng tác vụ gốc) |

Tái lập — hai bước, **không còn mô tả bằng lời**. Vệt bay (`*.track.json`, ~5 MB mỗi kịch bản) nằm
trong `.gitignore` theo mục 3.3 của hướng dẫn, nên phải sinh lại trước:

```
PYTHONUTF8=1 .venv/Scripts/python.exe \
    "FTS Server/scenario/_chay_headless_tsn_lt_48chuyen.py" --ra <thư_mục_track>

PYTHONUTF8=1 .venv/Scripts/python.exe \
    "FTS Server/scenario/_atwi_tsn_lt_48chuyen.py" \
    --track-vvts <thư_mục_track>/VVTS-48F-TS426.track.json \
    --track-vvlt <thư_mục_track>/VVLT-48CHUYEN-LT754-23R23L.track.json \
    --ra "FTS Server/scenario/atwi_tsn_lt"
```

Mô phỏng **tất định**: chạy hai lần cho vệt bay trùng từng byte (đã kiểm MD5 ngày 28/12/2026), mỗi kịch
bản khoảng 1,6 phút. Tân Sơn Nhất dừng ghi ở **5.145 s** vì chiếc cuối cùng bị engine xoá tại waypoint
cuối, không phải vì mô phỏng lỗi — bộ chạy vẫn quay hết 6.200 s.

> **Vệt bay 28/12/2026 không trùng tuyệt đối với vệt bay sinh ngày 27/12/2026** (bản 27/12 đo được
> Tân Sơn Nhất tới 5.187 s, và lệch ±1 tàu ở một vài cửa sổ đuôi). Tệp `.scn`, `settings.cfg`, dữ liệu
> dẫn đường và lõi engine **đều không đổi** kể từ đó, còn bộ chạy ngày 27/12 thì không được commit nên
> không truy lại được nhịp lấy mẫu của nó. Phần lệch này **không** giải thích thay đổi số liệu: áp bộ mã
> tác vụ **cũ** lên vệt bay **mới** cho lại đúng 54,00 / 55,00 / 110,00 / 66,00 % ở 4/6 vị trí và lệch
> 2–6 điểm ở hai vị trí còn lại — toàn bộ phần thay đổi lớn là do **chia lại mã tác vụ** theo biên chế
> 26–27/12/2026. Từ nay bộ chạy đã nằm trong repo nên lần tái lập sau sẽ khớp từng byte.
