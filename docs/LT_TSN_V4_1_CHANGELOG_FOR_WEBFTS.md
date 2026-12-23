# Đối chiếu bộ hồ sơ thiết kế V4.1 (23/12/2026) ↔ WebFTS

**Ngày lập:** 2026-12-23 · **Phạm vi:** cụm Long Thành (VVLT) — Tân Sơn Nhất (VVTS)

## 0. Nguồn

| Tệp nguồn | Ngày | Dùng vào việc gì trong WebFTS |
|---|---|---|
| `2026.12.23 Thuyết minh PTB VT cụm LT-TSN_V4.1.docx` | 23/12/2026 | Bảng 5 (cao độ), Bảng 40a (Min CG), Bảng 40b (biến thể SID), Bảng 42/42a (tiếp cận hụt), Bảng 38/44/45 (khu chờ) |
| `2026.12.23 CONOPS TSN_Long Thành_V4.1.docx` | 23/12/2026 | Chưa khai thác trong lần này |
| `Phụ lục Bảng mã hóa PTB/VVLT/*.docx`, `VVTS/*.docx` | 23/12/2026 | Bảng mã hoá ARINC 424 → `ptb.json` (đối chiếu chéo KMZ) |
| `Phụ lục Bảng mã hóa PTB/Full Wpts List.xlsx` | 23/12/2026 | 97 lộ điểm WGS-84 → bộ dẫn đường |
| `Phương thức bay 3D – Long Thành (VVLT).kmz` | **22/12/2026** | Hình học 3D SID/STAR/IAP/HOLDING |
| `Phương thức bay 3D – Tân Sơn Nhất (VVTS).kmz` | **22/12/2026** | Hình học 3D SID/STAR/IAP/HOLDING |

> KMZ đề ngày **22/12**, hai tệp `.docx` và `.xlsx` đề ngày **23/12**. Bộ dựng
> `build_ptb_from_kmz_3d.py` lấy hình học từ KMZ và **bù ràng buộc từ bảng mã
> hoá** khi mô tả KMZ thiếu, nên chênh lệch một ngày này không gây mâu thuẫn —
> bộ kiểm chứng độc lập `verify_ptb_kmz_3d.py` đạt **13/13 phép kiểm, 0 lỗi**.

---

## 1. ĐÃ ĐỒNG BỘ VÀO WEBFTS

### 1.1 Cao độ sân bay và cao độ bốn ngưỡng — Bảng 5

Repo trước đây dùng **50,0 m** cho hai đầu CHC 23R. Đó là **giá trị z mặc định
của KML quy hoạch** (mọi ngưỡng "Master Plan" đều ghi tròn 50,0 m, không có
thuộc tính `Elev_m`) — hồ sơ luật Phase 1 đã gắn `can_xac_nhan` đúng chỗ này.
Bảng 5 cho trị công bố:

| Đối tượng | Trị V4.1 | Trị cũ trong repo | Lệch | Nguồn gốc |
|---|---:|---:|---:|---|
| Cao độ sân bay LT-1 (01 CHC 05R/23L) | **60,0 m** | — (chưa có) | — | AIP SUP 61/26 (hiệu lực 24/12/2026) |
| Cao độ sân bay LT-2 (02 CHC phía Bắc) | **61,6 m (202 ft)** | 50,0 m (164 ft) | **+11,6 m** | Dữ liệu CHC số 2 — ACV 06/8/2026 |
| Ngưỡng **23R** | **61,617 m** | 50,0 m | **+11,617 m = +38,1 ft** | ACV (2026) |
| Ngưỡng **05L** (= DER 23R) | **46,805 m** | 50,0 m | −3,195 m | ACV (2026) |
| Ngưỡng **23L** | **60,162 m** | 60,2 m | −0,038 m | AIP SUP 61/26; QĐ 1097/QĐ-CHK |
| Ngưỡng **05R** (= DER 23L) | **46,785 m** | 46,8 m | −0,015 m | AIP SUP 61/26; QĐ 1097/QĐ-CHK |

**Đã sửa:** `FTS Server/scenario/vvlt_2chuyen_rules.json`,
`FTS Server/scenario/vvlt_48chuyen_rules.json` — trường `duong_chc.*.nguong_elev_m`
/ `der_elev_m`, khối `cao_do_mat_dat` (`thr_23R`, `der_23R`, `thr_23L`, `der_23L`,
`arp`, `doc_duong_chc_23L`, thêm `doc_duong_chc_23R`), thêm
`cao_do_san_bay_theo_giai_doan` (LT-1 / LT-2). Mỗi mục ghi `nguon` trỏ đúng
Bảng 5 + văn bản gốc; giá trị cũ giữ lại trong `cao_do_cu_da_thay` để truy vết.
**Cờ `can_xac_nhan` đã gỡ** ở bốn ngưỡng và ở cao độ sân bay.

**ARP:** bản trước ghi 60,0 m theo `AD_Elev_m` của `runway_labels.geojson`. Đó
là cao độ sân bay **giai đoạn LT-1**; kịch bản mô phỏng LT-2 nên đã đổi sang
61,6 m. Giá trị 60,0 m vẫn đúng — chỉ là đúng cho giai đoạn khác.

### 1.2 Hồ sơ tiếp cận chót đã dựng lại trên mốc mới

Đường hạ 3,0° / TCH 50 ft được tính `thr_ft + TCH + d·tan(3°)`, với `thr_ft` lấy
thẳng từ `duong_chc.23R.nguong_elev_m`. Đổi mốc là đổi cả hồ sơ:

| Đo bằng mô phỏng headless thật | Trước | Sau |
|---|---:|---:|
| Mốc ngưỡng 23R trong hồ sơ luật | 50,0 m = 164,04 ft | **61,617 m = 202,16 ft** |
| Cao độ waypoint `RW23R` | 214 ft | **252 ft** |
| **VVLT-2CAP** — vượt ngưỡng (chạy đủ) | 214,1 ft | **252,5 ft** |
| → so với **mặt đường CHC thật** (202,16 ft) | **+11,9 ft** (thiếu 38,1 ft) | **+50,3 ft** ✔ TCH |
| **VVLT-48CHUYEN** — vượt ngưỡng, 24/24 chuyến | 214 ft | **250,7 – 252,8 ft** |
| → so với mặt đường CHC thật | **+11,9 ft** | **+48,5 … +50,6 ft** ✔ TCH |
| **VVLT-2CHUYEN** — AGL thấp nhất so với mốc ngưỡng | **−38,2 ft** (dưới mặt đường) | **−0,2 ft** ✔ |
| Điểm chạm bánh cách ngưỡng (2CAP) | 532,5 m | 650,6 m |
| Mốc chạm bánh từ LT754 (2CAP) | 238,5 s | 240,0 s |
| Mốc chạm bánh từ LT754 (48CHUYEN, mẫu A321/AGSIS) | +245,53 s | +246,22 s |

> Con số **−38,2 ft** của VVLT-2CHUYEN chính là triệu chứng gốc đã được báo:
> `.scn` dựng trên mốc 164 ft trong khi mốc thật là 202 ft, nên tàu chạm *dưới
> mặt đường CHC* đúng 38 ft. Sau khi dựng lại trên mốc mới, trị này về −0,2 ft.

**Cổng tốc độ 3.10.2 không đổi** (số của chính bộ kiểm chứng):

| | VVLT-2CAP | VVLT-48CHUYEN |
|---|---|---|
| Cổng 10 NM (yêu cầu 160–180 kt) | 178 kt | 165–170 kt CAS (24/24) |
| Cổng 5 NM (yêu cầu 150–160 kt) | 153 kt | 156 kt CAS (24/24) |

### 1.2b Kết quả hai bộ kiểm chứng (chạy ĐẦY ĐỦ, không `--reuse`)

| Bộ kiểm chứng | Kết quả | Ghi chú |
|---|---|---|
| `_verify_vvlt_2cap.py` | **11 mục, 11 ĐẠT, 0 KHÔNG ĐẠT** | bước tụt cao độ lớn nhất 9,7 ft |
| `_verify_vvlt_48chuyen.py` | **18 mục, 18 ĐẠT, 0 KHÔNG ĐẠT** | bước tụt lớn nhất 11,0 ft; 49,5 chuyến/giờ |
| `_verify_vvlt_2chuyen.py` | **38 mục, 0 KHÔNG ĐẠT** | gồm mục 17 *"cao độ tại ngưỡng = THR + TCH"* và mục 18 *"góc hạ đoạn cuối ~ 3 độ"* — hai mục kiểm **trực tiếp** mốc mới |

**Cao độ mặt đất trong kịch bản vẫn ghim 0 ft** — không đổi. Đây là ràng buộc
engine: `bluesky/traffic/performance/legacy/performance.py::phases()` chỉ vào pha
GND khi `alt <= 1 ft`; ở cao độ khác tàu đứng yên bị xếp vào pha AP/LD và engine
**tự tăng tốc** nó (đã đo: trôi 92–100 m trong 20 s chờ). Hai mốc không mâu
thuẫn: cao độ ngưỡng là **số liệu công bố** (hồ sơ tiếp cận, báo cáo, bản đồ);
0 ft là **mốc kỹ thuật** của pha mặt đất. Điểm nối nằm đúng tại mốc chạm bánh —
nơi kịch bản phát `DELRTE` và chuyển sang `MOVE`.

#### Bẫy engine mới phát hiện khi đổi mốc

Bộ đo `_probe_vvlt_48chuyen.py` trước đây **không** ghim 0 ft cho hai điểm sau
chạm bánh — nó để chúng ở đúng cao độ ngưỡng. Với mốc 164 ft điều đó vô hại.
Với mốc **202 ft** thì tàu không bao giờ xuống dưới 1 ft → không vào được pha
GND → bay bằng 202 ft qua hết đường CHC → tới waypoint cuối → **bị engine xoá**.
Và đúng bước engine xoá chiếc tàu bay cuối cùng, `bluesky/traffic/asas/statebased.py`
dòng 96 gọi `np.max(tcpa * swconfl, 1)` trên mảng **0×0**:

```
ValueError: zero-size array to reduction operation maximum which has no identity
```

`bs.sim.step()` văng ngoại lệ — **2/19 tổ hợp chết** (`DOVIN9P-A320`,
`NIXIV9P-E190`), rồi bộ sinh đổ ở `TypeError: ... 'float' and 'NoneType'`. Vòng
lấy mẫu *có* kiểm `len(bs.traf.id) == 0` nhưng không đỡ được, vì ngoại lệ ném ra
từ **bên trong** `step()`.

**Đã sửa ở lớp kịch bản, KHÔNG chạm lõi engine** (`git status` trên
`FTS Server/bluesky` sạch): bộ đo nay ghim 0 ft cho hai điểm cuối **giống hệt bộ
sinh** — tàu tiếp đất và dừng hẳn nên không bao giờ tới waypoint cuối. Việc này
còn làm bộ đo và bộ sinh bay **đúng cùng một chuỗi**, vốn là điều kiện để phép
đối chiếu `t_LT754_s` ↔ `dt_to_LT754_s` của bộ sinh có nghĩa.

**Đã kiểm tính trung lập của cách sửa:** cả **19/19** trị `dt_to_LT754_s` đo
được ở bản trước **giống hệt từng số lẻ**, `T_base` vẫn 960,0 s — đúng như
docstring đã khẳng định ("ba mục này nằm SAU LT754 nên không ảnh hưởng trị dt").
Năm chuyến trước đây `None` nay đều có trị.

Bẫy này đã được ghi vào mục 4.1 của `FTS Server/scenario/HUONG_DAN_TAO_KICH_BAN.md`.

### 1.3 `LT820` đã bị bỏ khỏi thiết kế → thay bằng `LT810`

Xác nhận từ **ba nguồn độc lập** của bộ V4.1:

1. **KMZ 22/12** — `VVLT_V4_SID_{ANHOA,NIXIV}-9M_003`: `end_fix` `LT820` → `LT810`.
2. **Bảng mã hoá** `PL1-2A_SID_VVLT_23.docx` — bộ kiểm chứng đối chiếu 139 chặng
   VVLT khớp bảng mã hoá, 0 lỗi.
3. **Bảng 40a** (Min CG, 34 SID) — hàng `LT 23L/R – NIXIV 9M` và `ANHOA 9M` ghi
   nguyên văn `LT810 @6000 (25,5)`.

| | Cũ (15/12) | Mới (22/12) |
|---|---|---|
| Chặng 020 | `LT800 → LT820`, 30,94 NM, 208,1° | **`LT800 → LT810`, 20,53 NM, 234,1°** |
| Chặng 030 | `LT820 → XOBAV`, 8,63 NM, 208,1° | **`LT810 → XOBAV`, 22,94 NM, 185,0°** |
| Ràng buộc cao độ | `@6000` / `@6000` | `@6000` / `@6000` — **giữ nguyên** |
| Tổng NIXIV 9M | 89,18 NM | **93,08 NM** |
| Tổng ANHOA 9M | 92,88 NM | **96,78 NM** |

Cự ly cộng dồn từ DER khớp Bảng 40a tuyệt đối: LT810 25,53 (bảng 25,5), XOBAV
48,47 (48,5), NIXIV 93,08 (93,1), ANHOA 96,78 (96,8).

**Đã sửa:** `vvlt_48chuyen_rules.json` — `phuong_thuc.sid["NIXIV 9M"]` và
`["ANHOA 9M"]` (chặng + `tong_dist_nm` + khối `doi_theo_V4_1`), ba mục
`chuyen_bay[].ghi_chu`, `do_cao_don_dieu_phai_kiem.da_kiem`. Toàn bộ repo không
còn tham chiếu `LT820` nào. `LT820` cũng không có trong Phụ lục A 97 điểm.

### 1.4 Bộ KMZ phương thức đã thay bằng bản 22/12

Chạy lại đúng chuỗi công cụ sẵn có (không viết lại):

```bash
python "FTS Server/tools/airways/parse_ptb_docx.py" "<V4.1>/Phụ lục Bảng mã hóa PTB" ptb.json
python "FTS Server/tools/airways/build_ptb_from_kmz_3d.py" <thư mục KMZ> ptb.json --apply
python "FTS Server/tools/airways/verify_ptb_kmz_3d.py" ptb.json 20261223_143704
```

(Bộ dựng đòi tên tệp `VVLT_PTB_3D.kmz` / `VVTS_PTB_3D.kmz` nên hai tệp KMZ của
V4.1 được chép sang thư mục dàn dựng với đúng tên đó.)

Kết quả: VVLT 150 feature V4, VVTS 266 (cũ 267); 4.815 feature series-5 của VVTS
**nguyên vẹn từng byte**. Backup `*.bak_kmz_v4_20261223_143704`.
Kiểm chứng độc lập: **13 phép kiểm ĐẠT, 0 lỗi**.

#### Bảng khác biệt 15/12 → 22/12

**Không phương thức nào được thêm hoặc bỏ** (VVLT 14 SID / 7 STAR / 4 IAP /
8 HOLDING; VVTS 20 / 7 / 4 / 7). Khác biệt nằm ở chặng:

| Nhóm | VVLT | VVTS | Nội dung |
|---|---:|---:|---|
| Chặng đổi hình học | 17 | 36 | Lệch **ngang 0,0 m** ở mọi chặng cùng số đỉnh — chỉ đổi **cao độ z** (tối đa 543,7 m VVLT / 2.257,2 m VVTS) và số đỉnh ở các chặng đổi lộ điểm |
| Chặng đổi ràng buộc / thuộc tính | 18 | 23 | Xem bên dưới |
| Feature bị bỏ | 0 | 1 | `VVTS_V4_SID_NIXIV-9C_005` |

Thay đổi theo trường: VVLT `alt_raw/alt_ft/alt_type` ×6, `nav_spec` ×10,
`course` ×4, `dist_nm` ×4, `end_fix` ×2, `start_fix`/`start_alt_raw` ×1.
VVTS `alt_raw/alt_ft` ×23, `alt_type` ×21, `alt_lower/upper_ft` ×1,
`end_fix` ×2, `start_alt_raw` ×2, `course`/`dist_nm` ×1–2.

**Những thay đổi có ý nghĩa khai thác:**

| # | Phương thức | Thay đổi | Ghi chú |
|---|---|---|---|
| 1 | VVLT SID `NIXIV 9M`, `ANHOA 9M` | `LT820` → `LT810` (mục 1.3) | **Ảnh hưởng kịch bản 48 chuyến** |
| 2 | VVLT STAR `ANHOA/BIXEX/DOVIN/NIXIV 9P` | Bỏ `+FL130` ở chặng 001 | **Có chủ ý** — xem mục 2.1 |
| 3 | VVLT STAR `BIXEX 9P` | Bỏ `start_fix BIXEX` + `start_alt_raw +FL135` → cao độ vào STAR 13.500 → **13.000 ft** | Rơi về z của đường 3D |
| 4 | VVLT IAP `RNP Z RWY05L/05R` | `nav_spec` `RNP 1` → **`RNP APCH`** (8 chặng); `RNP Z RWY23L/23R` 1 chặng mỗi bên | Sửa phân loại — khớp mục 8.4 Thuyết minh |
| 5 | VVLT IAP `RNP Z RWY05L/05R` chặng 005 | Thêm `@5000` | Ràng buộc mới |
| 6 | VVTS SID `NIXIV 9C` | **Bỏ hẳn `TS930`**: 4 chặng → 3; `TS900 → XOBAV` thành một chặng 38,59 NM; `−5000` → **`−4000`** | `TS930` cũng không có trong Phụ lục A |
| 7 | VVTS STAR `BIXEX 9F/9G`, `BMT 9F/9G`, `TRN 9F`, `VEPKI 9F` | Bỏ `+FL130` ở chặng đầu | Cùng lý do mục 2.1 |
| 8 | VVTS SID `BIXEX 9D`, `PATMA 9D` | `+6000` chuyển từ chặng 002/004 sang `@6000` ở chặng 005 | Đổi vị trí ràng buộc |
| 9 | VVTS SID `NIXIV 9A` | Bỏ `−5000/+4000` (BETWEEN) ở chặng 008; chặng 009 `−5000` → `−4000` | |
| 10 | VVTS SID `BIXEX 9E` chặng 010 | Thêm `+FL110` | Ràng buộc mới |
| 11 | VVTS IAP `RNP Z RWY07L/07R` | Thêm `+7000` (4 chặng); `RWY25L/25R` bỏ `+4000` ở chặng 018 | |

**Phạm vi ảnh hưởng tới kịch bản:** chỉ hai kịch bản VVLT
(`VVLT-2CAP-LT754-23R23L`, `VVLT-48CHUYEN-LT754-23R23L`) dùng lớp
`PTB-CONCEPT-V4`. Mọi kịch bản TSN trong repo (`TSN-2CAP-25LR`, `VVTS-48F-TS426`,
`TSNLT-S0-*`) dùng **series 5 (AIP)** — `NIXIV5A`, `PATMA5P`, `NIXIV 5B` — và các
feature đó không đổi một byte. **Không phải sinh lại kịch bản TSN nào.**

### 1.5 Phụ lục A — 97 lộ điểm đã nạp vào repo

**Tệp mới:** `FTS Server/data/ptb/lo_diem_phu_luc_A_V4_1.json`
**Công cụ:** `FTS Server/tools/airways/nap_lo_diem_phu_luc_a.py` (chạy lại cho
cùng kết quả).

Mỗi điểm giữ cả chuỗi DMS gốc lẫn độ thập phân. Tệp ghi `nguon`,
`ngay_ban_hanh_ho_so`, `ngay_nap`, `he_toa_do`, và `trang_thai_phap_ly`
(`la_AIP_cong_bo: false`).

**Đối chiếu chéo khi nạp:** bảng mã hoá `.docx` in riêng một bảng
`WAYPOINT LIST`; `parse_ptb_docx.py` trích được **đúng 97 tên giống hệt**, lệch
toạ độ lớn nhất **1,96 m** (do `.docx` làm tròn giây đến 2 chữ số thập phân).
Hai nguồn hoàn toàn độc lập (Excel ↔ bảng Word) nên đây là bằng chứng thực sự.

#### Đối chiếu với bộ điểm đang có trong repo

| Nguồn trong repo | Số điểm | Phụ lục A **thiếu** | Lệch > 50 m |
|---|---:|---:|---:|
| `WebATM/static/data/airways/airways_*.json` (lớp NLU) | 217 | **81 / 97** | 0 |
| `FTS Server/data/ptb/base/AIRAC-2026-10-29/*.json` | 708 | 73 / 97 | **6** |
| `WebATM/static/data/vatm_kmz/navaids.geojson` | 9 | 97 / 97 | 0 |
| `FTS Server/bluesky/resources/navdata/fix.dat` | 115.448 | 94 / 97 | 1 (trùng tên quốc tế) |

**16 điểm Phụ lục A đã có sẵn trong lớp NLU:** AGSIS, ANHOA, ATGAS, DADEM, DONXO,
ELSAS, MATGI, MOXEB, NIXIV, PATMA, POTIX, PTH, TRN, VEPKI, VEPMA, XOBAV.

**Điểm repo có mà Phụ lục A không có:** riêng `VVTS.json` của AIRAC đang hiệu lực
có 131 điểm, **110 điểm** không nằm trong Phụ lục A (TS41x–TS91x, SOKAN, BACHU,
các đài ILS/DME…). Đó là **bình thường và đúng**: Phụ lục A chỉ liệt kê lộ điểm
của *thiết kế V4.1*, không phải toàn bộ lộ điểm đang hiệu lực.

> #### ⚠ CẢNH BÁO TRÙNG TÊN — KHÁC VỊ TRÍ
> Sáu tên tồn tại ở **cả hai bộ nhưng ở chỗ khác nhau**. Tra cứu theo tên giữa
> hai bộ sẽ lấy nhầm điểm:
>
> | Tên | Phụ lục A (V4.1) | AIRAC-2026-10-29 `VVTS.json` | Lệch |
> |---|---|---|---:|
> | `TS912` | 10,90689 N / 106,91075 E | 11,09064 N / 108,54883 E | **180,0 km** |
> | `TS454` | 10,74522 / 106,46176 | 10,86576 / 107,27739 | 90,1 km |
> | `TS456` | 10,66703 / 106,49197 | 10,75127 / 107,25736 | 84,1 km |
> | `TS452` | 10,77511 / 106,54084 | 10,86619 / 107,24351 | 77,4 km |
> | `TS500` | 10,95953 / 106,32403 | 10,95389 / 106,33333 | 1,19 km |
> | `RW07R` | 10,81137 / 106,63683 | 10,81385 / 106,64339 | 768 m |
>
> Cảnh báo này đã được ghi vào trường `canh_bao_trung_ten` của chính tệp dữ liệu.
> Đây đúng là bẫy mục 4.3 của hướng dẫn tạo kịch bản ("một điểm có thể mang hai
> tên khác nhau giữa hai nguồn") **theo chiều ngược lại**: một tên mang hai điểm.

#### `DOVIN` — lỗ hổng của lớp NLU đã được vá

`WebATM/nlu/context.py::AirwayNavigationData` chỉ đọc
`WebATM/static/data/airways/airways_*.json` — 217 điểm en-route, **không có**
`DOVIN` và không có bất kỳ điểm thiết kế mới nào của cụm LT-TSN (`LT7xx`,
`LT8xx`, `TS9xx`, `RW23R`…). Hậu quả: mọi lệnh `DCT` tới một điểm **hợp lệ trên
SID/STAR/IAP của Long Thành** đều bị `_check_direct` từ chối với lý do "không có
trong dữ liệu dẫn đường đang nạp" — **từ chối oan**.

Nạp thêm Phụ lục A **vá được đúng lỗ hổng đó**. Đã nối: `AirwayNavigationData`
hợp nhất hai nguồn, `fix_count()` **217 → 298**. Kiểm:

```
DOVIN True · LT754 True · LT810 True · RW23R True · XOBAV True · TEGAR True
UNVOR True · ANHOA True · NIXIV True · PTH True · LOVBA True · LT800/LT801 True
LT820 False · TS930 False     ← đúng: hai điểm này đã bị bỏ khỏi thiết kế
```

`tests/test_nlu.py`: **73/73 ĐẠT**. Lớp này chỉ trả lời "tên này có phải điểm
trọng yếu không", nên sáu tên trùng ở trên **không ảnh hưởng kết quả** — đã ghi
rõ trong docstring là **đừng dùng lớp này để tra toạ độ**.

---

## 2. CHƯA CÓ CHỖ CHỨA TRONG WEBFTS

Những mục dưới đây là nội dung thiết kế V4.1 **không có cấu trúc dữ liệu nào
trong WebFTS để lưu**. Không bịa chỗ chứa — ghi lại ở đây để quyết định sau.

### 2.1 Ràng buộc `+FL130` chuyển từ STAR sang khu chờ

Thuyết minh V4.1 (đoạn 512 và Bảng 32 hàng 3) ghi nguyên văn: *"tại SUBRY,
UNVOR, ANBOV, XOBAV, V4.1 **bỏ khống chế +FL130 trên STAR** nên độ dốc tính từ
độ cao chờ thấp nhất FL130"* và *"Tại SUBRY, UNVOR, ANBOV, XOBAV, BIXEX, STAR
V4.1 **không ghi khống chế độ cao** (+FL130 chỉ áp dụng cho khu chờ); độ cao
chuyển giao quy định trong VBHĐ"*.

KMZ 22/12 khớp đúng: 4 STAR VVLT + 6 STAR VVTS mất `alt_raw +FL130` ở chặng đầu.
**Đây không phải mất dữ liệu — đây là thay đổi có chủ ý.**

**Chưa có chỗ chứa:** WebFTS mô hình hoá khống chế **trên chặng phương thức**
(`alt_raw`/`alt_ft`/`alt_type` của từng leg). FL130 bây giờ là **thuộc tính của
khu chờ**, và `vatm_procedures_*.geojson` không có trường cho dải cao độ khu chờ.
Hệ quả thực tế: chặng đầu STAR giờ **không có khống chế cao độ**, rơi thẳng vào
bẫy mục 4.3 của hướng dẫn ("waypoint không có cao độ/tốc độ"). Hai kịch bản VVLT
hiện lấp bằng cách **rơi về z của đường 3D KMZ** (`_probe_vvlt_48chuyen._alt_chang`)
— vẫn là số liệu công bố, nhưng là *hình học vẽ* chứ không phải *khống chế*.
Riêng `BIXEX 9P` làm cao độ vào STAR tụt 13.500 → 13.000 ft.

> **CẦN XÁC NHẬN:** độ cao chuyển giao ACC → TMC tại SUBRY / UNVOR / ANBOV /
> XOBAV / BIXEX nằm trong **VBHĐ**, không có trong bộ hồ sơ. Không suy diễn.

### 2.2 Min CG của SID — Bảng 40a (34 SID)

Bảng 40a cho CG sơ bộ của **34 SID**: 21 SID dùng CG tiêu chuẩn 3,3%, 13 SID cần
lớn hơn. Các SID liên quan kịch bản 48 chuyến:

| SID | Điểm có khống chế (cự ly từ DER) | CG đoạn | Kết luận |
|---|---|---|---|
| `LT 23L/R – DADEM 9M` | LT810 @6000 (25,5); SARIP @6000 (62,8); MUKUG +8000 (115,0) | 3,8%; 0,0%; 0,6% | **Min CG 3,8%** |
| `LT 23L/R – NIXIV 9M` | LT810 @6000 (25,5); XOBAV @6000 (48,5); NIXIV +7000 (93,1) | 3,8%; 0,0%; 0,4% | **Min CG 3,8%** |
| `LT 23L/R – ANHOA 9M` | LT810 @6000 (25,5); XOBAV @6000 (48,5); ANHOA +FL135 (96,8) | 3,8%; 0,0%; 2,6% | **Min CG 3,8%** |
| `LT 23L/R – ELSAS 9M` | LOVBA −6000 (35,0); ELSAS +FL135 (57,5) | 2,7%; 5,5% | **Min CG 5,5%** |
| `LT 23L/R – PTH 9M` | LOVBA −6000 (35,0); PTH +FL135 (83,3) | 2,7%; 2,5% | CG tiêu chuẩn 3,3% |

**Chưa có chỗ chứa:** `vatm_procedures_*.geojson` không có trường
`climb_gradient_pct` (schema `ptb_canonical` **có**, nhưng lớp V4 Concept nạp từ
KMZ không đi qua schema đó). Kịch bản cũng **không mô hình hoá độ dốc leo** —
engine để BADA quyết định khả năng leo theo loại tàu bay. Nghĩa là một kịch bản
có thể "chạy được" trong khi loại tàu bay đó **không đạt nổi Min CG 5,5%** của
ELSAS 9M. Chưa có phép kiểm nào bắt việc này.

### 2.3 Điều kiện "SID OFF" / "No DEP" — Bảng 40b và 42a

Bảng 40b (biến thể SID) và Bảng 42a (mạch IAF → IF) định nghĩa điều kiện khai
thác đồng thời. Ví dụ nguyên văn hàng LT 23L/R:

| Hướng CHC | SID | Điều kiện sử dụng | Cấu hình |
|---|---|---|---|
| 23L/R | `PTH 9M` | VVD32 không hoạt động; **tạm dừng khi dùng mạch IAP AKVUK → LT482 → LT760** | C2, C4 |
| 23L/R | `PTH 9N`, `ELSAS 9M` | Luôn sử dụng được; **tạm dừng khi dùng mạch IAP AKVUK → LT482 → LT760** | C2, C4 |
| 23L/R | `DADEM 9M`; `NIXIV`, `ANHOA 9M` | Luôn sử dụng được | C2, C4 |

*"Tạm dừng"* = TWR/TMC không cho cất cánh theo SID đó trong thời gian KSVKL dùng
mạch IAP tương ứng (`SID OFF`, `No DEP`), hoặc chọn SID khác cùng cửa ra.

**Chưa có chỗ chứa:** WebFTS không có mô hình **khoá liên động giữa phương thức
đến và phương thức đi**. Kịch bản 48 chuyến có chuỗi khoá DK1–DK5
(`khoa_lien_dong` trong hồ sơ luật) nhưng chúng là khoá **mặt đất / đường CHC**
(lineup, chạy đà, cắt ngang, chiếm dụng), hoàn toàn không phải khoá *SID ↔ mạch
IAP*. Kịch bản hiện dùng transition `TEGAR` (16 chuyến), `DUKEK` (2),
`AKVUK` (6) — **6 chuyến qua AKVUK về nguyên tắc phải chặn SID `PTH 9M` / `PTH 9N`
/ `ELSAS 9M`**, mà 18/24 chuyến đi lại đang dùng `PTH 9M`. Kịch bản hiện tại
**không áp ràng buộc này**.

> **CẦN XÁC NHẬN:** Bảng 40b/42a ghi *"Điều kiện đã được thống nhất để áp dụng
> cho FTS, sẽ được xác nhận bằng FTS/RTS trước khi đưa vào RAM và MANOPS"* — tức
> chính FTS là nơi phải kiểm. Cần người dùng quyết: có đưa khoá SID ↔ mạch IAP
> vào kịch bản 48 chuyến không, và nếu có thì xử lý 6 chuyến AKVUK thế nào.

### 2.4 Phân tầng khu chờ

Kiến trúc 3 lớp của V4.1 (Bảng 38, 44, 45; đoạn 391/393/415/530/635):

| Lớp | Dải cao độ | Cơ quan | Khu chờ |
|---|---|---|---|
| Khu chờ cửa vào | 7.000 ft – FL120 (MEPUS 8.000 – FL110) | TMC | TS-GA01…03, LT-GA01…03 |
| Khu chờ trong TMA | FL130 – FL180 | TMC | MOXEB từ FL130 (ưu tiên tàu về LT) |
| Khu chờ đường dài (ngoài TMA) | từ **FL130** | ACC HCM | SUBRY, UNVOR, ELSAS, XOBAV, ANBOV |
| Khu chờ trong ranh giới ngang TMA | trên **FL185** | ACC HCM | — |

Thêm: `AKVUK +5000 ft` vừa là khu chờ cửa vào vừa là khu chờ **tiếp cận hụt /
mất liên lạc** của LT. Khi KV466C hoạt động → chờ `UNVOR (FL130+)` thay TEGAR;
khi KV88 hoạt động → chờ `XOBAV (FL130+)` thay AKVUK.

**Chưa có chỗ chứa:** bộ dựng KMZ có tạo feature `HOLDING` (VVLT 8, VVTS 7) và
dùng MultiLineString hai vòng ở hai biên cao độ cửa sổ, nhưng **không có trường
mô tả**: dải cao độ (`alt_lower`/`alt_upper` của khu chờ), cơ quan kiểm soát
(TMC / ACC), vai trò (cửa vào / đường dài / tiếp cận hụt), quy tắc thay thế theo
trạng thái khu vực quân sự, và tốc độ khống chế (Bảng 38). Toàn bộ nằm ngoài
schema hiện có của `procedures_index.json` và `vatm_procedures_*.geojson`.

### 2.5 Tiếp cận hụt — Bảng 42

| Hướng CHC | Tiếp cận hụt công bố | Tiếp cận lại (kể cả mất liên lạc) |
|---|---|---|
| TSN 25L/R | `CA +600` – `DF TS500 @2000` – `HM TS500` (+2000, vòng trái, −210 kt) | TS500 → MOXEB → TS755 → IF TS753/754, hoặc TS500 → MOXEB → TS760 → TS756 → IF |
| TSN 07L/R | `DF TS700` – `TF TS710` (−200 kt) – `TS711` – `TS500 @2000` – `HM TS500` | TS500 → MOXEB → TS457 → TS455 → IF TS453/754 |
| **LT 23L/R** | `DF LT780` – `TF AKVUK @5000` – `HM AKVUK` (+5000, vòng phải) | AKVUK (+5000) → LT482 → LT760 → IF LT753/LT754 |
| LT 05L/R | `DF LT480` – `TF LT481` – `LT482 @5000` – `AKVUK @5000` – `HM AKVUK` | AKVUK (+5000) → IF LT453/LT454 |

V4.1 **bỏ** lộ trình lấy độ cao 2.000 ft trên hướng đường CHC của V3, vì (1) khi
mất liên lạc tổ lái phải tự nhập tay lộ điểm dự phòng, và (2) phía Đông LT không
bảo đảm vượt chướng ngại vật khi giữ hướng CHC lên 2.000 ft.

**Chưa có chỗ chứa:** hai kịch bản VVLT **không mô phỏng tiếp cận hụt** — mọi
chuyến đến đều hạ cánh. Không có tình huống go-around, không có chuyến nào bay
`LT780 → AKVUK`, và không có phép kiểm nào về hành lang tiếp cận hụt. Hình học
tiếp cận hụt *có* trong geojson (nhánh `Missed approach` của IAP) nhưng chưa
sinh kịch bản nào dùng tới. Thuyết minh (đoạn 628) nêu rõ **"tiếp cận hụt đồng
thời hai sân bay"** là một trong 9 câu hỏi đặt ra cho mô phỏng — hiện WebFTS
chưa trả lời được câu nào trong đó.

### 2.6 Các mục khác chưa khai thác

| Mục | Nguồn | Vì sao chưa có chỗ chứa |
|---|---|---|
| Bảng 43a — 30 điểm giao cắt SID–STAR / SID–SID / SID–IAF→IF | Thuyết minh, rà soát 22/12 | Không có mô hình "giao cắt phương thức"; một số hàng ghi *"kiểm tra trong FTS"* |
| Cấu hình C1–C4 | CONOPS + Bảng 28 | Kịch bản gắn cứng một cấu hình (`LT2_C2_23R_ARR_23L_DEP`) |
| 06 trạng thái khai thác (Bình thường…Khẩn nguy) | CONOPS | Không có mô hình trạng thái cụm |
| AMAN / DMAN / XMAN, MDI theo SID | CONOPS đoạn 348 | Không có lớp quản trị luồng |
| Ranh giới ARR TSN / ARR LT 5 NM, trần TMC FL165 vs FL185 | Thuyết minh mục 7.5.3 | Không có mô hình phân khu |
| Trạng thái khu vực quân sự KV466C, KV88, VVP4, VVR19, VVD32, DQ BV | Bảng 32, 36, 37 | Có `airspace_prd_areas.geojson` nhưng không có trạng thái động hay liên kết với phương thức |
| `2026.12.23 CONOPS TSN_Long Thành_V4.1.docx` | — | **Chưa đối chiếu trong lần này** |
| 4 sơ đồ tách SID/STAR/IAP + `Finalize Concept PM_V4.1.pdf/.vsd` | Thư mục `Concept & Chart` | Chưa đối chiếu |

---

## 3. CÁC MỤC CÒN `can_xac_nhan`

### 3.1 Đã gỡ cờ trong lần này

| Mục | Vì sao gỡ được |
|---|---|
| `duong_chc.23R.can_xac_nhan` (cả hai tệp luật) | Bảng 5 cho trị công bố cho cả bốn ngưỡng |
| `duong_chc.23L.can_xac_nhan` | Bảng 5 cho trị đầy đủ 3 chữ số (60,162 / 46,785) |
| `cao_do_mat_dat.thr_23R / der_23R` | Có nguồn ACV 2026 qua Bảng 5 |
| `cao_do_mat_dat.canh_bao_de_bai` | Mâu thuẫn "164 ft hay cao độ thật" đã được Bảng 5 giải quyết |
| `cao_do_mat_dat.arp` | Phân biệt rõ LT-1 (60,0 m) và LT-2 (61,6 m) |
| `phuong_thuc.sid[NIXIV/ANHOA 9M].doi_theo_V4_1` | LT810 xác nhận từ ba nguồn độc lập |

### 3.2 Còn `can_xac_nhan` — có lý do, không bịa

| Mục | Lý do |
|---|---|
| `doan_ha_cuoi` (3,0° / TCH 50 ft) | Góc 3,0° và TCH 50 ft là trị **tiêu chuẩn ICAO** cho RNP APCH, không phải số liệu công bố của VVLT. `@670 ft` tại `RW23R` nhiều khả năng là DA/OCA của bản dự thảo chứ không phải cao độ vượt ngưỡng. **Mốc ngưỡng thì đã hết suy diễn** từ 23/12. Cần bảng mã hoá IAP chính thức. (Người dùng chấp thuận cách suy diễn 22/12.) |
| `diem_cuoi_IAP_RW23R` | 204,2 m = 670 ft, cao hơn ngưỡng 23R (61,617 m) tới 142,6 m (467,9 ft) — dùng nguyên văn thì tàu không tiếp đất |
| `phuong_thuc.can_xac_nhan` (toàn lớp) | Lớp `PTB-CONCEPT-V4` được chính nguồn đánh dấu **dự thảo** của nhóm thiết kế 12/2026, chưa phải AIP công bố |
| `toc_do_tren_STAR` | Mọi chặng của cả 6 STAR `*9P` **không có** `speed_raw`. Phải giữ giới hạn gần nhất đã biết theo chính sách dự án (bẫy mục 4.3), không có số liệu công bố |
| `toc_do_tren_SID` | `DADEM 9M`, `NIXIV 9M`, `ANHOA 9M` không có `speed_raw` nào — phục vụ 5/24 chuyến đi |
| `diem_roi_dat` | Cự ly chạy đà và cao độ 35 ft lấy theo hướng dẫn + BADA `Vstall(TO)`, không có số liệu công bố riêng cho VVLT |
| `he_qua_khai_thac` (ngưỡng 1.035 m của ICAO Doc 4444) | Dự án **không có bản sao** Doc 4444 để trích nguyên văn |
| `gian_cach_s.nhip_tau_di` | Thứ tự ghép cặp 1-đến/1-đi là suy diễn từ kịch bản 2 cặp; thứ tự ghép **chưa được chốt** |
| `cao_do_mat_dat` (cách nội suy) | Nội suy tuyến tính trên CHC + IDW p=2 ngoài CHC là **diễn giải kỹ thuật**, không phải số liệu công bố. *(Bốn cao độ ngưỡng thì nay đã là số liệu công bố.)* |
| `trang_thai_phap_ly` của `lo_diem_phu_luc_A_V4_1.json` | Bộ V4.1 là **dự thảo thiết kế**, không dùng thay dữ liệu AIRAC khi cần số liệu hiệu lực |
| Độ cao chuyển giao ACC → TMC (mục 2.1) | Nằm trong **VBHĐ**, không có trong bộ hồ sơ |
| Điều kiện `SID OFF` (mục 2.3) | Nguồn ghi *"sẽ được xác nhận bằng FTS/RTS"* — chính FTS phải kiểm; chưa chốt có đưa vào kịch bản hay không |

### 3.3 Phát hiện bên lề cần báo

**`LT800` có ba cao độ khác nhau tuỳ SID**, ở **cả hai bản** KMZ:

| SID | z của `LT800` — cũ 15/12 | mới 22/12 |
|---|---:|---:|
| `PTH 9M`, `ELSAS 9M`, `PTH 9N` | 301,7 m (990 ft) | 301,7 m (990 ft) |
| `DADEM 9M` | 396,0 m (1.299 ft) | 396,0 m (1.299 ft) |
| `NIXIV 9M`, `ANHOA 9M` | 294,9 m (968 ft) | **396,0 m (1.299 ft)** |

Chặng `CF LT800` **không có** `alt_raw` ở bất kỳ SID nào, nên cao độ rơi về z của
đường vẽ 3D. V4.1 đã kéo `NIXIV`/`ANHOA 9M` về cùng trị với `DADEM 9M`, nhưng ba
SID còn lại vẫn 990 ft. Cùng một lộ điểm, ba cao độ — **không phải khống chế, chỉ
là z của nét vẽ**. Cần nhóm thiết kế xác nhận đây là hình học leo khác nhau có
chủ ý hay là sai sót khi vẽ.

---

## 4. CHẠY LẠI

```bash
# 1. Nạp lại bộ KMZ phương thức (VVLT + VVTS)
python "FTS Server/tools/airways/parse_ptb_docx.py" "<V4.1>/Phụ lục Bảng mã hóa PTB" ptb.json
#    (bộ dựng đòi tên VVLT_PTB_3D.kmz / VVTS_PTB_3D.kmz — chép hai tệp KMZ sang
#     một thư mục dàn dựng với đúng tên đó)
python "FTS Server/tools/airways/build_ptb_from_kmz_3d.py" <thư mục KMZ> ptb.json --apply
python "FTS Server/tools/airways/verify_ptb_kmz_3d.py" ptb.json <backup_stamp>

# 2. Nạp 97 lộ điểm Phụ lục A
python "FTS Server/tools/airways/nap_lo_diem_phu_luc_a.py" \
    "<V4.1>/Phụ lục Bảng mã hóa PTB/Full Wpts List.xlsx" --ptb ptb.json --apply

# 3. Sinh lại các kịch bản VVLT
python "FTS Server/scenario/_calib_vvlt_2cap.py"
python "FTS Server/scenario/_gen_vvlt_2cap_23R23L.py"
python "FTS Server/scenario/_verify_vvlt_2cap.py"            # 11/11

python "FTS Server/scenario/_probe_vvlt_48chuyen.py" --song-song 4
python "FTS Server/scenario/_gen_vvlt_48chuyen_23R23L.py" --song-song 4 --do-lai-calib
python "FTS Server/scenario/_verify_vvlt_48chuyen.py"        # 18/18

# VVLT-2CHUYEN cũng dùng chung vvlt_2chuyen_rules.json nên phải sinh lại.
# LƯU Ý: _calib_vvlt_2chuyen.py ĐỌC chính tệp .scn đang có để dựng kịch bản
# thăm dò, nên phải chạy calib → gen HAI LẦN mới hội tụ: lần một calib vẫn đo
# trên .scn mốc cũ.
python "FTS Server/scenario/_calib_vvlt_2chuyen.py"
python "FTS Server/scenario/_gen_vvlt_2chuyen.py"
python "FTS Server/scenario/_calib_vvlt_2chuyen.py"          # AGL thấp nhất -0,2 ft
python "FTS Server/scenario/_gen_vvlt_2chuyen.py"
python "FTS Server/scenario/_verify_vvlt_2chuyen.py"         # 38 mục, 0 KHÔNG ĐẠT
```

Backup trước khi ghi đè nằm ở `FTS Server/scenario/Backup/V4_1_20261223/` và
`WebATM/static/data/vatm_kmz/_backup_procedures_kml_rebuild/*.bak_kmz_v4_20261223_143704`.
