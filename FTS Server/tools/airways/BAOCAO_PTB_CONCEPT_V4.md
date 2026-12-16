# Báo cáo: nạp phương thức bay Concept V4 (VVLT + VVTS) vào WebFTS

**Ngày:** 2026-12-15 · **Nguồn:** bảng mã hoá PTB (ARINC 424) + `Full Wpts List.xlsx`
trong `FTS Data/` · **Kết quả kiểm chứng:** 12.171 phép kiểm đạt, 0 lỗi.

> **CẬP NHẬT cùng ngày — xem mục 9:** sau khi nhóm thiết kế cung cấp
> `VVLT_PTB_3D.kmz` / `VVTS_PTB_3D.kmz`, bộ V4 đã được dựng lại từ hình học 3D
> chính thức trong KMZ và **gộp thẳng vào hai khoá `VVLT` / `VVTS`** (bộ cũ giữ
> nguyên, tên mới nằm chung một mục). Hai khoá song song `VVLTPTB` / `VVTSPTB`
> mô tả dưới đây đã được gỡ bỏ. Các mục 1–6 giữ lại làm hồ sơ của bước trung
> gian (toàn bộ kết quả kiểm chứng chéo bảng mã hoá ↔ waypoint vẫn nguyên giá trị).

## 1. Đã làm gì

Dựng hình học phương thức bay **trực tiếp từ bảng mã hoá PTB**, không qua KMZ.
Bộ mới được thêm **song song**; hai khoá `VVLT` / `VVTS` cũ giữ nguyên không đổi
một byte nào.

| Khoá mới | SID | STAR | IAP | Vòng chờ | Feature |
|---|---:|---:|---:|---:|---:|
| `VVLTPTB` | 14 | 7 | 4 | 7 | 88 |
| `VVTSPTB` | 20 | 7 | 4 | 7 | 117 |

Chọn khoá **không có dấu gạch** (`VVLTPTB` chứ không phải `VVLT-PTB`) vì
`ProcedurePerfPopup.ts:19` lọc layer bằng regex `^vatm-kmz-proc-[a-z0-9]+-line$`
— dấu gạch sẽ làm popup cao độ/tốc độ ngừng hoạt động. `VietnamKmlAirspaceControls.ts:162`
lấy danh sách sân bay từ chính khoá của `procedures_index.json`, nên **không phải
sửa dòng code frontend nào**.

### Tệp
- `WebATM/static/data/vatm_kmz/procedures_by_airport/vatm_procedures_VVLTPTB.geojson` (mới)
- `WebATM/static/data/vatm_kmz/procedures_by_airport/vatm_procedures_VVTSPTB.geojson` (mới)
- `WebATM/static/data/vatm_kmz/procedures_index.json` (thêm 2 khoá; backup tại
  `_backup_procedures_kml_rebuild/procedures_index.json.bak_ptb_v4_20261215_113811`)

### Công cụ (đều ở `FTS Server/tools/airways/`)
- `parse_ptb_docx.py` — đọc bảng mã hoá `.docx` → JSON có cấu trúc
- `build_ptb_concept_v4.py` — bộ sinh (mặc định chỉ thử, cần `--apply` để ghi)
- `verify_ptb_concept_v4.py` — bộ kiểm chứng độc lập

## 2. Phát hiện quyết định: bảng mã hoá dùng geodesic WGS-84

Lần dựng đầu dùng công thức mặt cầu (haversine) thì **15/288 leg lệch cự ly**,
tối đa 0,32 NM trên leg 86 NM. Chuyển sang **Vincenty trên ellipsoid WGS-84** thì
khớp tuyệt đối:

| Leg | Bảng mã hoá | Mặt cầu | Ellipsoid |
|---|---:|---:|---:|
| XOBAV→NIXIV | 44,61 | 44,85 | **44,61** |
| DOVIN→UNVOR | 38,07 | 38,23 | **38,07** |
| TS700→DONXO | 36,80 | 36,96 | **36,80** |
| DONXO→PATMA | 74,32 | 74,49 | **74,32** |

Cả bộ sinh và bộ kiểm chứng đều đã chuyển sang ellipsoid. **Bất kỳ công cụ nào
sau này tính cự ly trên bộ dữ liệu này đều phải dùng WGS-84 geodesic**, không
được dùng mặt cầu.

## 3. Kiểm chứng

Bộ kiểm chứng **cài đặt Vincenty riêng**, không import gì từ bộ sinh.

### 3.1 Đối chiếu chéo nguồn (phép kiểm mạnh nhất)
Bảng mã hoá và WAYPOINT LIST là hai phần độc lập trong tài liệu gốc. Lấy toạ độ
waypoint tính lại cự ly + hướng rồi so với cột Distance/Course của bảng:

- **cự ly: 288/288 khớp** (≤ 0,02 NM — bảng làm tròn 2 chữ số)
- **hướng: 288/288 khớp** (≤ 0,2° — bảng làm tròn 0,1°)

Trùng khớp hoàn toàn ⇒ cả hai nguồn đều đúng.

### 3.2 Kiểm hình học độc lập

| Phép kiểm | Kết quả |
|---|---|
| Chiều dài đường CHC Long Thành | **4000,0 m** đúng thiết kế |
| Khoảng cách tim hai đường CHC LT | **401 m** — khớp "~400 m" trong CONOPS |
| Hướng thật đường CHC LT | 54,06° (+1° thiên sai = 055 → đúng tên "05") |
| Hướng thật đường CHC TSN | 69,09° (+1° = 070 → đúng tên "07") |
| Tiếp cận chót trùng trục đường CHC | lệch **0,02–0,05°** (4/4 đường) |
| Điểm đầu leg CF suy ngược vs DER | lệch **2,2–11,3 m** (4/4 đường) |
| Waypoint của bảng hiện diện trong geometry | 49/49 (LT), 59/59 (TSN) |
| Vòng chờ khép kín | 19/19 (LT), 18/18 (TSN) |
| Toạ độ nằm trong Việt Nam, có Z hợp lệ | toàn bộ 3.574 điểm |
| Khoá gốc `VVLT`/`VVTS` còn nguyên | OK |

## 4. Quy ước dựng hình học

| Leg | Cách dựng |
|---|---|
| `IF` | đặt điểm tại fix |
| `TF` | nối fix trước → fix này, chia nhỏ mỗi 10 NM để đường cong đúng trên bản đồ |
| `CF` | **suy ngược điểm đầu từ chính bảng** (fix + ngược hướng + cự ly) — không cần giả định vị trí DER |
| `DF` | nối thẳng từ vị trí hiện tại → fix |
| `HM` | sinh vòng chờ chuẩn: bán kính lấy giá trị lớn hơn giữa rate-1 (3°/s) và góc nghiêng 25° theo Doc 8168 |
| `CA` | **xem mục 5 — hạn chế đã biết** |

Cao độ gán vào toạ độ Z (mét, theo đúng quy ước các sân bay hiện có): `@` lấy
đúng trị, `+` lấy cận dưới, `-` lấy cận trên.

## 5. Hạn chế đã biết — cần xác nhận

**Leg `CA` (Course to Altitude) ở 16 SID của Tân Sơn Nhất** (toàn bộ hướng 07, và
nhánh BIXEX/PATMA hướng 25) **không có cự ly trong bảng mã hoá**, nên không thể
tính được điểm kết thúc. Hiện vẽ thẳng từ DER sang fix kế tiếp.

Đây là xấp xỉ hiển thị, **không phải dữ liệu bịa** — nhưng đoạn lấy độ cao ban
đầu của các SID này chưa phản ánh đúng điểm bắt đầu rẽ thực tế. Muốn chính xác
cần bổ sung gradient lấy độ cao hoặc cự ly của leg CA từ hồ sơ thiết kế.

Danh sách đầy đủ 32 cảnh báo in ra khi chạy `build_ptb_concept_v4.py`.

## 6. Khác biệt so với bộ VVLT đang có trong WebFTS

Không phải bản cập nhật mà là **thế hệ thiết kế khác** — số hiệu nhảy từ series 5
sang series 9.

### Tái cấu trúc cửa ra/vào

| | VVLT hiện có (series 5) | PTB Concept V4 (series 9) |
|---|---|---|
| Cửa ra (SID) | 13: ANBOV, ATGAS, BIXEX, DOVIN, ENPAS, PATMA, POTIX, SAPEN, TRN, PTH, ELSAS, NIXIV, ANHOA | **4**: SARIP, PTH, ELSAS, XOBAV |
| Cửa vào (STAR) | 9: ANBOV, DAGAG, DOVIN, ELSAS, NIXIV, PTH, SAPEN, TRN, VETOM | **3 IAF**: TEGAR, DUKEK, AKVUK |

Bốn cửa ra mới khớp đúng nhãn **LT-GD01…04** và ba IAF khớp **LT-GA01…03** trên
sơ đồ concept. Thiết kế mới gom luồng mạnh thay cho cấu trúc phân tán cũ.

### Thay đổi khác
- **Đảo chiều:** `BIXEX` từ cửa **đi** thành cửa **đến**. `AGSIS` là cửa đến mới.
  `PATMA` rời khỏi LT (sơ đồ concept gán cho TSN là TS-GD01).
- **Biến mất:** ANBOV, ATGAS, POTIX, TRN, ENPAS, DAGAG, VETOM, PATMA.
- **Điểm lấy độ cao SID:** LT601/602/603 → **LT500** (hướng 05), **LT800** (hướng 23).
- **Vòng chờ:** BITIS, DALAP, LTA, NOKUM, VAGTU, VICAL → **AKVUK, DUKEK, TEGAR,
  MOXEB, UNVOR, XOBAV, ELSAS** — không trùng một cái nào.
- **Tiếp cận:** ILS Y + VOR Z (7 bản) → **RNP Z / RNP APCH** (4 bản), bỏ hẳn dẫn
  đường truyền thống.

Chỉ `LT500` trùng tên giữa hai bộ.

## 7. Đã sửa: ARP của VVLT lệch 9,40 km

### Vấn đề
`vatm_aerodromes.geojson` ghi ARP của VVLT là `10,741N 106,967E` — **lệch 9,40 km
về phía tây nam** so với đường CHC thật, tức nằm hẳn ngoài phạm vi sân bay.

Truy nguồn: con số này là **hardcode không ghi xuất xứ** tại
`tools/build_vatm_procedure_index.py:19`. VVLT **không có trong AIXM/AIP base**
(chỉ có ở lớp SUP, xem `FTS Server/data/ptb/README.md:113`), cũng không có trong
`airports.dat` của engine — nên không có ARP công bố nào trong repo để đối chiếu.

### Cách sửa
Nguồn chuẩn duy nhất hiện có là 4 toạ độ ngưỡng đường CHC trong bảng mã hoá PTB
(đã kiểm chứng ở mục 3). Tính ARP theo định nghĩa **ICAO Annex 14** — tâm hình học
khu cất hạ cánh:

| | Giá trị |
|---|---|
| Tâm 05L/23R | 10,787397N 107,038825E |
| Tâm 05R/23L | 10,784470N 107,040973E |
| **ARP** | **10,785934N 107,039899E** (10°47'09,36"N 107°02'23,64"E) |

**Kiểm chứng:** ARP mới cách cả bốn ngưỡng đúng **2010 m**, chênh lệch giữa bốn
cự ly chỉ **0,2 m** ⇒ đúng tâm hình học. Toạ độ VVTS và 21 sân bay còn lại không đổi.

### Đánh dấu cần xác nhận
Đây là **giá trị suy ra, không phải ARP công bố**. Feature đã gắn
`"can_xac_nhan": true` kèm trường `nguon_toa_do` mô tả cách suy ra và
`gia_tri_cu` để truy vết. Cần thay bằng số liệu chính thức khi Cục HKVN/ACV công bố.

### Tệp đã sửa
- `WebATM/static/data/vatm_kmz/vatm_aerodromes.geojson` (feature `aerodrome-vvlt`)
- `tools/build_vatm_procedure_index.py:19` (giá trị dự phòng + ghi chú nguồn)

## 8. Đã sửa: lớp overlay giữ sân bay ngoài AIXM

### Vấn đề
`script/process_aixm_aerodromes.py` **ghi đè toàn bộ** `vatm_aerodromes.geojson`,
`vatm_runways.geojson` và `aerodromes_runways_index.json` từ AIXM. Vì VVLT không
có trong AIXM, **mỗi lần chạy lại script đó sẽ xoá sạch bản ghi VVLT** — kể cả ARP
vừa sửa ở mục 7. Trước đây các bản ghi VVLT phải chèn tay sau mỗi lần chạy.

### Cách sửa
Thêm **`WebATM/static/data/vatm_kmz/aerodromes_overlay.json`** khai báo các sân bay
ngoài AIXM, và hàm `apply_overlay()` trong script merge overlay vào **sau khi parse
AIXM, trước khi ghi file**.

Overlay khai toạ độ **ngưỡng đường CHC thật** (từ bảng mã hoá PTB) nên vẽ thẳng từ
ngưỡng, **không dùng phép suy ra thô** mà script áp cho dữ liệu AIXM (lệch tim 200 m
cố định, hướng = số hiệu × 10, dài theo `nominalLength` đặt quanh ARP).

### Hệ quả phụ: lấp luôn hai tham chiếu treo
`aerodromes_runways_index.json` vốn trỏ tới `runway-vvlt-05l` / `runway-vvlt-05r`
nhưng `vatm_runways.geojson` **không có bản ghi VVLT nào**. Nay đã có:

| Đường CHC | Dài | Hướng thật | Ngưỡng |
|---|---:|---:|---|
| 05L/23R | 4000,0 m | 54,06° | khớp đúng toạ độ PTB |
| 05R/23L | 4000,1 m | 54,06° | khớp đúng toạ độ PTB |

**28/28 tham chiếu đường CHC trong index nay đều có bản ghi thật — 0 treo** (trước là 2).

### Chế độ `--overlay-only`
Bộ EXPORT AIXM gốc không có sẵn trong repo, nên script thêm cờ `--overlay-only`:
merge lại overlay vào ba file đầu ra **đã có**, không cần bộ AIXM. Dùng khi chỉ
muốn cập nhật sân bay ngoài AIXM.

```bash
python script/process_aixm_aerodromes.py --overlay-only
```

### Kiểm chứng

| Kịch bản | Kết quả |
|---|---|
| Chạy `--overlay-only` nhiều lần | sha256 ba file **không đổi** (idempotent) |
| Giả lập AIXM chạy lại, đầu ra sạch trơn | VVLT **được phục hồi đủ** ARP + 2 đường CHC |
| Các trường truy vết sau phục hồi | `can_xac_nhan`, `nguon_toa_do`, `gia_tri_cu` **giữ nguyên** |
| Sân bay AIXM khác (VVTS) | **không bị đụng tới** |
| Thiếu file overlay | chỉ in cảnh báo, **không sập** |
| Tham chiếu đường CHC treo | **0/28** |

### Tệp đã sửa/thêm
- `WebATM/static/data/vatm_kmz/aerodromes_overlay.json` (mới)
- `script/process_aixm_aerodromes.py` (`apply_overlay()`, `overlay_only()`, cờ CLI)
- Ba file đầu ra đã merge lại; backup tại `_backup_procedures_kml_rebuild/*.bak_overlay_20261215_134016`

### Còn tồn tại (chưa sửa)
- 7 IAP hiện có của VVLT chỉ là **đường thẳng 2 điểm** (dữ liệu tạm, không phải
  hình học thật) — bộ `VVLTPTB` đã có 4 IAP RNP Z hình học đầy đủ thay thế được.
- **VVGB** cũng chỉ có ở lớp SUP giống VVLT (`FTS Server/data/ptb/README.md:113`)
  nhưng chưa khai trong overlay; nếu có bản ghi ngoài AIXM thì nên bổ sung tương tự.

## 8. Lưu ý khi sử dụng

Bộ `VVLTPTB` / `VVTSPTB` là **dự thảo thiết kế Concept V4 đang thẩm định**, không
phải phương thức đã công bố. CONOPS kèm theo ghi rõ nhiều thông số là "đầu vào
thiết kế, chưa phải huấn lệnh mặc định" và còn 28 vấn đề mở (OD01–OD28). Dùng để
nghiên cứu, mô phỏng và đối chiếu — **không dùng cho điều hành thực**.

## 9. Chạy lại

```bash
# 1. Bảng mã hoá .docx -> JSON
python "FTS Server/tools/airways/parse_ptb_docx.py" "<FTS Data>/Bảng mã hóa PTB" ptb.json

# 2. Sinh GeoJSON (bỏ --apply để chỉ chạy thử)
python "FTS Server/tools/airways/build_ptb_concept_v4.py" ptb.json --apply

# 3. Kiểm chứng độc lập
python "FTS Server/tools/airways/verify_ptb_concept_v4.py" ptb.json \
    WebATM/static/data/vatm_kmz/procedures_by_airport
```

## 9. Bản cuối: dựng từ KMZ 3D chính thức, gộp thẳng vào VVLT/VVTS

### Nguồn và cách làm
Nhóm thiết kế cung cấp `VVLT_PTB_3D.kmz` / `VVTS_PTB_3D.kmz`: hình học 3D từng
chặng với **cao độ tuyệt đối tại mỗi điểm** (mét), mô tả HTML mỗi chặng là
**nguyên văn bảng mã hoá** (Serial, Path Terminator, Từ/Đến, hướng, cự ly,
Altitude, Speed limit, Nav Spec). Đây là bản hình học chính thức nên thay cho
bộ dựng tổng hợp ở mục 4.

Công cụ: `build_ptb_from_kmz_3d.py` (dựng + gộp, mặc định chạy thử, `--apply`
để ghi) và `verify_ptb_kmz_3d.py` (kiểm chứng độc lập, không import bộ dựng).

### Kết quả gộp (phương thức cũ giữ nguyên từng byte)

| | Feature cũ | Feature V4 thêm | Tên mới (SID/STAR/IAP/HOLDING) |
|---|---:|---:|---|
| VVLT | 465 — nguyên vẹn | **157** | 14 / 7 / 4 / 7 |
| VVTS | 4.815 — nguyên vẹn | **274** | 20 / 7 / 4 / 6 |

Trong Procedures Manager, chọn **VVLT** hoặc **VVTS** như cũ: danh sách giờ có
cả series 5 (cũ) lẫn series 9 (mới) — không trùng tên nào. Hai khoá
`VVLTPTB`/`VVTSPTB` đã gỡ, file cũ chuyển vào backup.

### Ràng buộc cao độ / tốc độ (yêu cầu "nạp dữ liệu độ cao, khống chế tốc độ")
Ghi theo đúng schema của `ProcedurePerfPopup` / `gan_rang_buoc_hien_thi.py`,
nên **bấm vào chặng trên bản đồ là popup hiện ràng buộc**:

- `@7000` → `alt_type=AT, alt_ft=7000`; `+3000` → `AT_OR_ABOVE`; `-6000` → `AT_OR_BELOW`;
  `-FL120/+7000` → `BETWEEN, alt_lower_ft=7000, alt_upper_ft=12000`
- `-250` → `speed_kt=250, speed_type=AT_OR_BELOW`; dạng phức tạp
  (`-230 ≤ FL140 -240 > FL140`) giữ nguyên văn trong `speed_raw`, không tự diễn giải
- Ràng buộc tại IF đầu phương thức (vd BIXEX `+FL135`) gắn vào `start_*` của chặng kế tiếp
- Mỗi chặng kèm `path`, `serial`, `course_mag/true`, `dist_nm`, `nav_spec`,
  `end_fix`, `perf_src` (ghi rõ nguồn dự thảo 12/2026)

**Phát hiện khi kiểm chứng:** một số chặng trong desc KMZ **thiếu giới hạn tốc
độ** mà bảng mã hoá có (vd PATMA 9C/TS920 `-250`). Bộ dựng bù từ bảng mã hoá,
chỉ khi mọi ứng viên trong bảng cho cùng một giá trị (không đoán), đánh dấu
`bu_tu_bang_ma_hoa=true`.

### Quy ước hình học từ KMZ
- 1 LineString → giữ nguyên (đường 3D đã làm mịn).
- Nhiều mảnh ngắn (nét đứt vẽ tiếp cận hụt/DF) → **nối liền** thành một đường,
  đánh dấu `net_dut=true` (các mảnh nằm trên cùng quỹ đạo, khoảng trống chỉ là kiểu vẽ).
- Nhiều mảnh dài khép kín → MultiLineString: **2 vòng chờ ở 2 biên cao độ**
  của cửa sổ (vd 2.133,6 m = 7.000 ft và 3.657,6 m = FL120) — giữ đúng ý đồ 3D.
- `folder_path` = `<ICAO>/PTB-CONCEPT-V4/<loại>/<phương thức>/<đoạn>` để màu
  SID/STAR/IAP/HOLDING trên bản đồ tự đúng theo biểu thức màu hiện có.

### Kiểm chứng độc lập (`verify_ptb_kmz_3d.py` — 13 nhóm phép kiểm, 0 lỗi)

| Phép kiểm | VVLT | VVTS |
|---|---|---|
| Bộ cũ nguyên vẹn (id + nội dung so với backup) | 465/465 | 4.815/4.815 |
| Chặng khớp bảng mã hoá (path/từ/đến) | 150 | 236 |
| Hướng khớp bảng (≤0,05°) | 146/146 có hướng | 202/202 có hướng |
| Ràng buộc cao độ khớp bảng | 150/150 | 236/236 |
| Ràng buộc tốc độ khớp bảng (sau khi bù) | 150/150 | 236/236 |
| Chặng TF trùng toạ độ waypoint (2 đầu) | 107 | 181 |
| Z cuối chặng khớp ràng buộc `@alt` (≤0,6 m) | 32 | 22 |
| Index ↔ geojson khớp 2 chiều (id V4) | 157 | 274 |
| Tên cũ còn đủ trong index | đủ | đủ |

### Tệp
- Đã sửa: `vatm_procedures_VVLT.geojson`, `vatm_procedures_VVTS.geojson`,
  `procedures_index.json` (backup `*.bak_kmz_v4_20261215_145802` và `_145951`)
- Đã gỡ: khoá `VVLTPTB`/`VVTSPTB` (file chuyển vào backup `*_gop_vao_goc_*`)
- Công cụ mới: `build_ptb_from_kmz_3d.py`, `verify_ptb_kmz_3d.py`

### Chạy lại
```bash
python "FTS Server/tools/airways/parse_ptb_docx.py" "<FTS Data>/Bảng mã hóa PTB" ptb.json
python "FTS Server/tools/airways/build_ptb_from_kmz_3d.py" "<FTS Data>" ptb.json --apply
python "FTS Server/tools/airways/verify_ptb_kmz_3d.py" ptb.json <backup_stamp>
```

## 10. Bỏ bộ PTB cũ của VVLT (yêu cầu 2026-12-15, sau mục 9)

Theo yêu cầu, **VVLT chỉ còn bộ Concept V4** (series 9): đã xoá 465 feature cũ
(SID/STAR series 5, ILS Y + VOR Z, vòng chờ BITIS/DALAP/LTA/NOKUM/VAGTU/VICAL,
"Controlling obstacle"/"Protection Areas") khỏi `vatm_procedures_VVLT.geojson`
và 53 tên cũ khỏi index. Còn lại đúng 157 feature V4 — index khớp hai chiều.

**VVTS giữ nguyên cả cũ lẫn mới** (5.089 feature, trong đó 274 V4) vì yêu cầu
chỉ nói VVLT.

Khôi phục bộ cũ nếu cần: backup `vatm_procedures_VVLT.geojson.bak_bo_series5_20261215_150731`
và `procedures_index.json.bak_bo_series5_20261215_150731` trong
`_backup_procedures_kml_rebuild/`.

## 11. Tách vòng chờ khỏi STAR (yêu cầu 2026-12-15)

Trước đây mỗi STAR series 9 chứa luôn leg `HM` (racetrack) ở cuối, trùng hình
với mục HOLDING riêng — tick STAR là vòng chờ hiện theo. Đã sửa
`build_ptb_from_kmz_3d.py`: **STAR chỉ còn tuyến bay** (kết thúc tại IAF),
**vòng chờ chỉ nằm trong mục HOLDING** ("Holding <fix>").

- VVLT: 157 → 150 feature (bỏ 7 leg HM); VVTS V4: 274 → 267 (bỏ 7).
- Bộ dựng tự kiểm: mọi fix có HM bị tách **phải** có "Holding <fix>" tương ứng,
  thiếu là cảnh báo to — lần chạy này 0 cảnh báo.
- Kiểm chứng độc lập chạy lại: **0 lỗi**; VVTS cũ 4.815 feature nguyên vẹn.
- Leg HM trong **tiếp cận hụt của IAP** (vd HM AKVUK +5000) giữ nguyên trong IAP
  vì đó là một phần của phương thức tiếp cận hụt, khác dải cao độ với vòng chờ
  đường dài.

Backup: `*.bak_kmz_v4_20261215_152101`.

## 12. Tách vòng chờ khỏi IAP (V4) và khỏi bộ VVTS cũ (yêu cầu 2026-12-15)

Tiếp mục 11, tách nốt các phần vòng chờ còn lại:

**IAP V4 (cả VVLT lẫn VVTS):** racetrack HM trong tiếp cận hụt chuyển thành mục
HOLDING riêng, đặt tên khác vòng chờ đường dài cùng fix vì dải cao độ khác nhau:
- VVLT: "Holding AKVUK (IAP)" (+5000) — tách khỏi 4 bản RNP Z
- VVTS: "Holding TS500 (IAP)" — tách khỏi 4 bản RNP Z
Không xoá dữ liệu — chỉ đổi mục, bật/tắt độc lập.

**Bộ VVTS cũ:**
- STAR cũ (740 feature): **rà soát không thấy racetrack nào lẫn trong** (quét theo
  tên lẫn hình học khép kín) — vòng chờ cũ vốn đã ở mục HOLDING riêng. Không sửa.
- IAP cũ: 7 leg "R182-HOLD" (đoạn tiếp cận hụt dẫn vào fix HOLD) trong 7 IAP
  ILS/VOR → chuyển sang nhóm "Holding HOLD" có sẵn, giữ nguyên id + ghi
  `iap_goc` để truy vết (script `tach_hold_khoi_iap_vvts_cu.py`, chạy lại an toàn).

**Kết quả kiểm tra:** IAP còn HM = 0, IAP còn R182-HOLD = 0, STAR còn HM = 0
(cả hai sân bay); kiểm chứng độc lập 0 lỗi; index khớp hai chiều.
VVLT HOLDING: 8 mục; VVTS HOLDING: 24 mục.

Backup: `*.bak_tach_hold_20261215_152738` và `*.bak_kmz_v4_20261215_152738`.

## 13. Sơ đồ mặt đất VVLT theo AIP SUP 61/26 + khai thác bản vẽ DWG (2026-12-16)

### Nguồn mới
1. **AIP SUP 61/26** (CAAV phê duyệt, xuất bản 12 NOV 2026) — công bố chính thức
   dữ liệu sân bay VVLT: ARP, đường CHC 05R/23L, cự ly công bố, chướng ngại vật,
   đèn CAT II, quy trình lăn (đường lăn B/B1–B12, vệt lăn D16–D30), vị trí đỗ
   1–16 (VDGS) + 130–136, kèm 4 sơ đồ ICAO (trang 25–28).
2. **DWG MP-000U-V14-1-1010** (bản vẽ cơ sở ACV/JAC): máy không có công cụ đọc
   DWG, nhưng `quy hoạch FS.pdf` cùng thư mục mang **cùng số hiệu bản vẽ** = bản
   xuất PDF vector của chính DWG → trích được toàn bộ. Góc bản vẽ ghi rõ hệ quy
   chiếu: **VN-2000, kinh tuyến trục 107°45', múi 3°, cao độ Hòn Dấu**.
3. QH04 TMB GĐ1 (PDF vector, trình CAAV) — xác nhận 45 m bề rộng, bảng 64 vị trí đỗ GĐ1.

### Xác nhận chéo quyết định
- Ngưỡng 05R/23L trong SUP (104625.89N 1070134.20E / 104742.29N 1070320.81E)
  **trùng từng 0,01 giây** với bảng mã hoá PTB Concept V4 đã nạp; hướng thật
  054.06° trùng số đã tính → toàn bộ chuỗi dữ liệu PTB↔SUP tự xác thực.
- Bản vẽ FS đã quy chiếu về WGS-84 bằng 4 ngưỡng làm điểm khống chế:
  **RMS 0,10 m** (dư ±0,16 m), tỷ lệ 1/15.048, xoay 35,935°. Phép biến đổi lưu
  tại scratchpad `fs_fit.npy` — nền tảng để trích đường lăn/sân đỗ từ DWG.

### Đã cập nhật (chính thức hoá, bỏ can_xac_nhan)
| Hạng mục | Giá trị | Nguồn |
|---|---|---|
| ARP | 10°47'04"N 107°02'28"E (trung điểm 05R/23L; thay giá trị suy ra cũ lệch ~210 m do khác định nghĩa) | SUP 2.2 |
| 05R/23L | 4000×45, PCR 1322/R/A/W/T, THR ELEV 46,8/60,2 m, TRUE BRG 054.06/234.07, TORA/TODA/ASDA/LDA 4000, SWY/CWY NIL | SUP 2.12–2.13 |
| Dải bay | 4120×300 (polygon trong ground_markings) | SUP 2.13 |
| RESA | 180×150 hai đầu (đặt từ cuối dải bay theo Annex 14) | SUP 2.13 |
| Đài KSKL | 104636.86N 1070252.96E, đỉnh 170 m/cao 123 m (+ nhãn TWR trên bản đồ) | SUP 2.10 |
| 7 chướng ngại vật | VVLTOB001–007 (GP 05R/23L, radar, ăng ten, cột) → `obstacles.geojson` | SUP 2.10 |
| AD ELEV / MAG VAR | 60 m / 1°W (2025); geoid undulation NIL | SUP 2.2 |
| 05L/23R | giữ nguồn thiết kế (PTB/FS), đánh dấu "giai đoạn sau, chưa công bố" | — |

Tệp: `aerodromes_overlay.json` (+`diem_khac`), `build_vvlt_ground_layout_minimal.py`
(dải bay/RESA/CNV), ba file aerodrome đã merge lại, fallback ARP trong
`build_vatm_procedure_index.py`.

### Còn lại (nguồn đã sẵn, chưa trích)
- **Đường lăn** (tim + tên B/B1–B12, thoát nhanh) & **sân đỗ/vị trí đỗ** (1–16,
  130–136 + điểm dừng): trích từ FS PDF (đã quy chiếu) + sơ đồ SUP trang 26–28
  (vector, trang 28 có 20.910 nét) — việc kế tiếp.
- Vị trí chờ CAT (DT1… trong lời văn SUP), hotspot: SUP không cho toạ độ — lấy
  từ sơ đồ trang 27 khi trích.
- QH04 cần quy chiếu riêng (trang xoay 270°, đường CHC vẽ bằng nét ngắn — chưa khớp).

## 14. Đường lăn + vị trí đỗ VVLT trích từ sơ đồ SUP 61/26 (2026-12-16)

Công cụ mới `tools/trich_layout_vvlt_sup.py` trích từ hai sơ đồ ICAO trong SUP:
- **Trang 27 (Ground Movement)** → 62 tim đường lăn (nét đen w0.24) + 50 nhãn
  (B, B1–B12, B15, D16–D36) + 10 viền mặt đường.
- **Trang 26 (Parking/Docking)** → **23/23 vị trí đỗ**: 1–16 (VDGS) + 130–136,
  điểm đặt theo nhãn số trên sơ đồ (`can_xac_nhan` cho toạ độ điểm dừng).

**Phép quy chiếu:** neo mỗi trang bằng vạch đen đặc đường CHC 05R/23L
(2 ngưỡng công bố làm điểm khống chế). Kiểm chứng:
- Hai đầu vạch "RWY U/S" (05L/23R đang thi công) trùng ngưỡng thiết kế trong
  **4,6–4,8 m**; góc xoay 35,936° trùng bản vẽ FS (35,935°).
- Đối chiếu chéo 18 nhãn D giữa trang 26 ↔ 27: **trung vị lệch 5,0 m**.
- **Bài học ghi lại trong script:** không dùng nhãn lưới toạ độ của sơ đồ làm
  điểm khống chế — trên trang 27 chúng nằm dọc một đường chéo → fit suy biến,
  trượt tự do theo phương vuông góc (lần đầu lệch ~1,3 km).

Bộ lọc nhiễu: khung viền, hàng rào/ranh giới (chuỗi >2,5 km không nhãn),
nét hatch vùng thi công. Builder `build_vvlt_ground_layout_minimal.py` đã sửa
để **không ghi đè** lớp có dữ liệu khi chạy lại (ghi_khong_de_len).

API đã kiểm: `/api/aerodrome-layout/active/airports/VVLT/layers` trả về
runways 2, centerlines 2, taxiway_centerlines 62, taxiway_labels 50, gates 23,
ground_markings 3 (dải bay + 2 RESA), labels 6 (05L/R, 23L/R, TWR, ARP).

Còn lại: đa giác mặt đường (pavements) + nhà ga từ bản vẽ FS (fill xám, cần
phân lớp màu); điểm chờ CAT/hotspot chưa có toạ độ công bố.

## 15. Tích hợp KML hợp nhất VVLT + đồ thị mặt đất + luật khai thác (2026-12-16)

**Nguồn:** `LongThanh_VVLT_Full_4RWY_4Term_05L_TWY_Clean.kml` (8 thư mục, 166 đối
tượng, ExtendedData đầy đủ). Thay thế các lớp trích từ sơ đồ SUP trước đó bằng
bộ giàu hơn: 291 tim đường lăn, 28 vị trí đỗ (1–16, 130–136, 1E, 1H–4H) kèm
INS/Max_ICAO_Code/VDGS/Taxilane_In-Out/PCR, 13 vạch chờ (CAT I/II-III/IHP),
6 hotspot, NAVAID + CTR, nhà ga T1 + 4 nhà ga quy hoạch, 4 đường CHC.

**Công cụ mới:**
- `tools/import_vvlt_kml_layout.py` — parser giữ nguyên ExtendedData, gắn
  `phase` (GD1/2CHC_BAC/HOAN_THIEN); dựng **surface_graph.json** (1.222 node,
  1.394 cạnh, width/type/oneway RET/phase trên từng cạnh) và
  **operating_rules.json** (toàn bộ luật SUP 61/26 mục 2.20 dạng máy đọc).
- `tools/verify_vvlt_surface.py` — kiểm thử độc lập.

**Ba bước nối đồ thị (thứ tự quan trọng):**
1. `noi_vao_runway` — đầu nhánh B1–B12/RET dừng ở vạch chờ → kéo dài tới điểm
   chiếu trên tim CHC (27 cạnh runway_entry);
2. `noi_cung_ten` — các chuỗi cùng tên (D29 ↔ TXL D29) phải liên thông
   (163 cạnh, chìa khoá gỡ 72 mảnh rời);
3. vá node treo 3 m → 12 m (có cờ `noi_tu_dong` truy vết).
Stand nối đúng vệt lăn khai báo `Taxilane_In/Out`.

**Kiểm thử (12 phép kiểm ĐẠT, 0 LỖI, cả GD1 lẫn 2CHC_BAC):**
- 28/28 vị trí đỗ + 2 ngưỡng khớp KML 100% (sai số 0);
- 28/28 stand có đường ra 05R/23L và nhận tàu về từ RET (RET một chiều);
- Cụm 9–13 (mutex=1): 5/5 tàu hoàn thành, không deadlock; cặp D24/D25 Code F
  khoá/mở đúng trình tự.

**UI:** modal Sơ đồ mặt đất thêm khối "Kịch bản VVLT": 3 preset (GĐ1 /
2 CHC Bắc / Quy hoạch hoàn thiện — lọc theo `phase`), công tắc LVP
(CAT I 90 m ↔ CAT II/III 107,5 m đổi vạch chờ hiển thị), 8 toggle lớp.
Lớp vẽ mới: vạch chờ (đỏ/tím/cam), hotspot, CNV, NAVAID/CTR, và **nhà ga
fill-extrusion 3D** (chiều cao theo thuộc tính nếu có; KML không có số nên
dùng 30 m thuần hiển thị — không phải dữ liệu công bố). Backend thêm 4 lớp
vào `NORMALIZED_LAYERS`.

**Ghi chú:** đồ thị + luật là DỮ LIỆU cho bộ sinh kịch bản/taxi_sim tiêu thụ
(engine BlueSky không có ground routing; taxi chạy bằng lệnh MOVE nhịp 2 s).

### Bổ sung 15b (cùng ngày): nhãn theo zoom + hiển thị mặc định đầy đủ
- Importer sinh **45 nhãn đường lăn** (một nhãn/tên tại trung điểm chuỗi dài nhất)
  và **8 số hiệu đầu CHC** đặt đúng ngưỡng (phân biệt đầu 05/23 bằng so khớp
  hướng bay với số hiệu); nhãn THR rút gọn; stand hiển thị "Stand 11 (E)".
- Phân cấp zoom: số hiệu CHC từ z11.5 (cỡ 18), đường lăn z13.5, stand z14,
  điểm phụ z11.5 cỡ 10 — như sơ đồ sân bay.
- Preset mặc định đổi **GD1 → FULL** (hiện cả 05L/23R + hệ TWY A + 2 CHC Nam
  + 4 nhà ga như Google Earth); thu về GĐ1 bằng nút preset khi chạy kịch bản.
- Thêm nút **"Nghiêng 3D"** trong modal (pitch 58°) — fill-extrusion nhà ga chỉ
  thấy khối khi camera nghiêng, nhìn thẳng đứng sẽ phẳng.
- Lưu ý vận hành: dịch vụ WebFTS cổng 8082 (bản live) chạy từ trước khi sửa
  `aerodrome_layout_api.py` nên giữ danh sách lớp cũ trong bộ nhớ — cần
  **khởi động lại dịch vụ** thì API mới trả 4 lớp bổ sung.

### Bổ sung 15c: panel "Sơ đồ mặt đất" — VVLT thành card chuẩn
- Bỏ khối "Kịch bản VVLT" cố định ở đáy panel. VVLT nay là **card trong danh
  sách sân bay** (hoạt động với ô tìm, Chọn tất cả, Bỏ chọn như mọi card).
- Khi tick VVLT: sub-panel tuỳ chọn (3 preset + nút Nghiêng 3D + công tắc LVP +
  lưới 8 lớp) **lồng bên trong card**, ngăn bằng border-top mảnh. Nút **chevron
  (▸/▾)** ở góc phải thu/mở sub-panel (nhớ qua `webfts_vvlt_panel_expanded`).
- Bỏ tick VVLT: ẩn sub-panel + tắt toàn bộ lớp VVLT trên bản đồ, nhưng
  **giữ nguyên** state preset/LVP/8 lớp (lưu ở module `AerodromeLayoutLayer`)
  nên tick lại không bị reset.
- `type-check` sạch, build production OK; logic đã vào bundle `app.*.js`.

## 16. Trình "Quản lý & Khởi chạy kịch bản" (2 cột master-detail)

Nâng cấp lớp phủ "Khởi chạy kịch bản" (map `/simulations/live`) từ 1 cột phẳng
thành trình quản lý 2 cột 780 px (max 90vw/80vh), nền tối phẳng không glow.

**Backend** (`WebATM/server/scenarios_api.py`):
- Metadata do người dùng đặt (Tiêu đề/Nhãn/Mô tả) lưu thành KHỐI COMMENT bọc
  `# @meta-start … # @meta-end` ở đầu tệp .scn — toàn dòng `#` nên **engine bỏ
  qua, không hỏng lệnh mô phỏng** (đã kiểm: 15/15 dòng lệnh y hệt trước/sau ghi).
- Tự quét: đếm CRE (số tàu bay), mốc thời gian đầu→cuối từ tiền tố `HH:MM:SS>`,
  dung lượng, mtime.
- Endpoint mới: `GET /scenario-files/tree` (nhóm theo thư mục cấp 1, root→""),
  `PUT /scenario-files/metadata/<path>`, `POST /scenario-files/folders`
  (+`/rename`), `/scenario-files/move`, `/scenario-files/duplicate`. Tên thư mục
  tạo mới được làm sạch (bỏ dấu cách/ký tự lạ) để lệnh `IC` chạy được.
- Giữ nguyên các endpoint cũ (list phẳng, GET/PUT/DELETE nội dung, upload) cho
  `AtwiWorkloadPage` và tương thích ngược.

**Frontend** (`ScenarioLauncher.tsx`, `scenarioFileApi.ts`, `scenario-launcher.css`):
- Cột trái 42%: tìm kiếm + cây thư mục accordion (hiện số (n)), mỗi dòng kịch
  bản = Tiêu đề + số tàu bay + ngày. Nút "Thư mục mới"/"Nhập" (admin), nút bút
  đổi tên trên tiêu đề thư mục.
- Cột phải 58%: tiêu đề + tên gốc, 5 chip thông số, khối Nhãn/Mô tả có **sửa nội
  tuyến** (Tiêu đề/Nhãn/Mô tả + Lưu/Hủy), 1 dòng lệnh `IC <path>`, dropdown
  "Chuyển tới…", footer (Xem/sửa .scn, Nhân bản, Xóa, ▶ Chạy kịch bản).

**Kiểm chứng:** test end-to-end có JWT admin trên server thật
(`scratchpad/test_scn_api.py`) — tree/tạo thư mục (làm sạch tên)/nhân bản (giữ
CRE)/ghi metadata (lệnh không đổi)/chuyển (IC + folder đúng, metadata còn)/tree
cập nhật/dọn sạch: ĐẠT. UI xác minh DOM trên preview: panel 780 px, cột 42/58 %,
đủ chip/lệnh/dropdown 14 mục/footer 4 nút, chế độ sửa nội tuyến 3 trường.
`type-check` sạch, build production OK.

### Bổ sung 16b: sửa lỗi nhà ga 3D không nhô khối (đã xác nhận trên live)

Nguyên nhân gốc — bẫy biểu thức MapLibre: `fill-extrusion-height` dùng
`coalesce(to-number(get Height_m), …, 30)`. Khi feature KHÔNG có thuộc tính,
`to-number(null)` trả về **0** (không phải null) → `coalesce` dừng ngay ở 0 →
nhà ga cao 0 m (bẹp), mức mặc định 30 m không bao giờ được dùng.

Sửa: chuyển sang `case` + `has` — chỉ ép số khi thuộc tính tồn tại, không có
thì mới rơi về mặc định (terminal/building/nhà ga 30 m, khác 5 m).

**QUY TẮC:** không bao giờ đặt `to-number`/`to-string` bên trong `coalesce`
để làm fallback — chúng nuốt null thành giá trị mặc định của kiểu. Dùng
`has` + `case` khi cần phân biệt "thiếu thuộc tính" với "giá trị 0".

Đồng thời: dịch vụ 8082 đã khởi động lại (qua Task Scheduler 'WebFTS - tu
khoi dong') — backend trình Quản lý kịch bản (/tree, folders, move, duplicate,
metadata) và 4 lớp sơ đồ mặt đất bổ sung đã hoạt động trên bản live; người
dùng xác nhận nhà ga 3D hiển thị đúng.
