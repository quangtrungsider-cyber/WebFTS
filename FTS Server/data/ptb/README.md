# Dữ liệu PTB chuẩn (`ptb_canonical`) — schema 1.0

Thư mục này là **nguồn sự thật duy nhất** về phương thức bay (SID / STAR / IAP) và vòng chờ (holding)
của các sân bay Việt Nam trong WebFTS. Bản đồ, engine kịch bản năng lực và các generator kịch bản
đều phải đọc từ đây (Phase 5 của lộ trình); ba nơi lưu rời rạc trước đây
(`procedures_by_airport/*.geojson`, `WebATM/server/vv*_procedures.py`, `*_rules.json`) chỉ còn là
đích xuất.

```
FTS Server/data/ptb/
├── README.md                      ← tài liệu này
├── ptb_canonical.schema.json      ← JSON Schema (draft 2020-12), bắt buộc qua khi commit
├── alias_ten_ptb.json             ← bảng alias tên PTB giữa AIP và dữ liệu hình học (Phase 3)
├── vi_du/                         ← ví dụ đầy đủ, được test
├── base/<AIRAC-YYYY-MM-DD>/<ICAO>.json   ← lớp gốc, sinh từ eAIP (Phase 3)
└── sup/<SUP-id>/<ICAO>.json              ← lớp SUP, cùng schema (Phase 4)
```

Kiểm tra toàn bộ thư mục: `.venv\Scripts\python.exe "FTS Server/tools/airways/ptb/kiem_tra_schema.py"`.

## 1. Mô hình thực thể

```
file (một sân bay, một lớp)
├── layer        lớp dữ liệu: base AIRAC hoặc SUP; ngày hiệu lực
├── waypoints    tên điểm → tọa độ (chỉ điểm AIP công bố tọa độ)
├── procedures[] PTB
│   └── segments[]   đoạn: chung / INITIAL CLIMB / <tên> TRANSITION / FROM <fix> / INITIAL…MISSED APPROACH
│       └── legs[]   chặng (một hàng bảng mô tả AIP): path terminator, fix, hướng, cự ly, alt, speed
└── holdings[]   vòng chờ, gắn với fix, độc lập với PTB
```

- **PTB** = một tên trong AIP (`HUE 2K`, `RNP Z 35L`). Một PTB có thể dùng cho nhiều đường CHC
  (`runways: ["07L", "07R"]`) và trải trên nhiều trang (`source.pages`).
- **Đoạn** giữ đúng tiêu đề AIP (`name`) và một `role` để code không phải đoán từ chuỗi.
- **Chặng** giữ nguyên số thứ tự AIP (`seq`: 010 → 10, hoặc 1, 2, 3) và chuỗi gốc (`raw`).
- **Holding** là thực thể riêng vì AIP in bảng riêng; chặng `HM` trong chuỗi vẫn là chặng bình thường.
- **Fix đầu/cuối đường CHC**: AIP in `RWY27 (MAPT)`, `MAPT (THR 20L)`, `THR20R (MAPT) LNAV`. Canonical
  dùng tên `RW<đường CHC>` (`RW27`, `RW20L`, quy ước ARINC 424) và đưa vai trò vào `fix_role`
  (`MAPT`, `THR`); chuỗi gốc giữ ở `raw.fix`. `CS610 (MAPT)` → `fix: "CS610", fix_role: "MAPT"`.
- **Đơn vị bản in**: hầu hết sân bay in m / km / km/h; **VVDL in ft / NM / kt**. Parser đọc đơn vị từ tiêu đề
  cột; canonical quy đổi (`dist_km`, `*_ft`, `kt`) và giữ đơn vị gốc trong `src` / `raw`.
- **Cột VPA/TCH và Min CG**: IAP in `-3.00°/ 15.25` → `vpa_deg: -3.0`, `tch_m: 15.25`; SID in gradient `5.1`
  hoặc `6.0%` → `climb_gradient_pct`.
- **Thời gian vòng chờ**: `leg_time_min` luôn là **phút** (AIP in `1 ≤ FL140 / 1.5 > FL140`); bảng in giây
  (`60`, `90`) được đổi sang phút theo tiêu đề cột của trang đó; không đoán được → `can_xac_nhan`.

## 2. Quy ước ID (khóa ghi đè giữa các lớp)

| Thực thể | ID | Ví dụ |
|---|---|---|
| PTB | `<ICAO>/<kind>/<name>` | `VVDN/STAR/HUE 2K`, `VVTS/IAP/ILS Y 25R` |
| Holding | `<ICAO>/HOLDING/<fix>[#n]` | `VVBM/HOLDING/HINTO`, `VVNB/HOLDING/MC#2` |

Tên viết hoa, một dấu cách, không có tiền tố `SID/STAR/IAP`, không có chữ `RWY`
(`ILS Y RWY 27` → `ILS Y 27`). Đường CHC **không** nằm trong ID vì một PTB phục vụ nhiều đường CHC;
nó là thuộc tính `runways`. Một SUP sửa `HUE 2K` thì ghi đè nguyên PTB có cùng ID (xem mục 6).

## 3. Ràng buộc độ cao và tốc độ

AIP in bốn kiểu thật (Phase 1, 22 sân bay, 2 747 ô độ cao): dấu `+` = at or above, `-` = at or below,
`@` hoặc không dấu = at, hai dấu `-A +B` = cửa sổ. Đơn vị: mét **và** mức bay (FL), có ô trộn
(`-FL130 +2750`). Tốc độ chỉ gặp `-425` (km/h, at or below).

Canonical giữ nguyên **dấu** và **giá trị gốc**, quy đổi một lần sang ft / kt:

```json
"alt": {"type": "BETWEEN", "lower_ft": 6070, "upper_ft": 8038,
        "src": {"lower": {"value": 1850, "unit": "m"}, "upper": {"value": 2450, "unit": "m"}},
        "raw": "-2450 +1850"}
"speed": {"type": "AT_OR_BELOW", "kt": 229, "src": {"value": 425, "unit": "km/h"}, "raw": "-425"}
```

| Kiểu | `lower_ft` | `upper_ft` | Ý nghĩa |
|---|---|---|---|
| `AT` | = `upper_ft` | = `lower_ft` | đúng độ cao |
| `AT_OR_ABOVE` | số | `null` | không thấp hơn |
| `AT_OR_BELOW` | `null` | số | không cao hơn |
| `BETWEEN` | số | số, > lower | trong dải (`-A +B` của AIP: B là biên dưới, A là biên trên) |

Quy đổi (làm tròn **một lần**, số nguyên): `ft = round(m × 3.28084)`; `FL → ft = FL × 100`;
`kt = round(km/h × 0.539957)`. Giá trị FL là **mức bay** (áp suất chuẩn), không phải độ cao QNH;
consumer cần phân biệt thì đọc `src.*.unit`. Không bao giờ ghi một giá trị không có trong `raw`.

## 4. Nguồn, truy vết và `can_xac_nhan`

- `layer`: lớp dữ liệu (base `AIRAC-2026-10-29` hoặc `SUP-A12-2026`), ngày hiệu lực của **lớp**.
- `source` (mỗi PTB, mỗi holding): văn bản, phương pháp (`table` = parser đọc bảng, `manual` = người
  nhập từ chart), trang eAIP (`AD2-VVDN-11-8_16851`), mã mục AIP, ngày in trên trang. Ngày trên trang là
  ngày hiệu lực của **chart** (2018–2026), khác ngày AIRAC của lớp.
- `raw` (mỗi chặng): chuỗi AIP in nguyên bản, để script kiểm chứng độc lập tính lại được.
- `can_xac_nhan: true` ở bất kỳ mức nào (waypoint, PTB, chặng, holding) = giá trị suy luận hoặc nhập
  tay, kèm `ly_do`. Quy tắc dự án: **không bịa dữ liệu** — thiếu thì `null` + `can_xac_nhan`.
  Schema ép buộc: PTB `published` không có `runways` phải `can_xac_nhan: true`.

## 5. Waypoint

`waypoints` chỉ chứa điểm AIP công bố tọa độ (bảng waypoint list). `precision_s` ghi độ phân giải của
bản in (trang STAR làm tròn đến giây, trang IAP đến 0,1 giây — lệch 12–17 m giữa hai trang, không phải
lỗi). Khi cùng một điểm in ở nhiều trang, bộ chuẩn hóa giữ giá trị **chính xác hơn** và ghi mọi trang
vào `src`. Chặng tham chiếu điểm bằng **tên** (`fix`); tọa độ tra ở `waypoints` hoặc ở hình học hiển thị
(Phase 3 đối soát hai nguồn này).

## 6. Lớp SUP và tập hiệu lực (thiết kế cho Phase 4)

- Mỗi SUP là một thư mục `sup/<SUP-id>/` với file cùng schema, `layer.kind = "sup"`,
  `effective_from` / `effective_to` của SUP.
- Ghi đè ở mức **PTB** (cùng `id`): SUP thay toàn bộ PTB, không trộn chặng cũ với chặng mới.
  Rút PTB: `status: "withdrawn"`, `segments: []`.
- Tập hiệu lực tại ngày D = base có `effective_from ≤ D` mới nhất, rồi áp lần lượt các SUP có
  `effective_from ≤ D < effective_to` theo thứ tự `effective_from` tăng dần (SUP mới hơn thắng).
- `ptb_resolver.tap_hieu_luc(icao, ngay)` trả PTB kèm `lineage` (lớp nào cung cấp) — không ghi vào file.
- VVGB và VVLT không có trong AIP: toàn bộ dữ liệu của hai sân bay này nằm ở lớp SUP (không có base).

Dùng trong code (`WebATM/server/ptb_resolver.py`, chỉ thư viện chuẩn):

```python
from WebATM.server.ptb_resolver import tap_hieu_luc, lich_su
t = tap_hieu_luc("VVDN", "2026-12-20")      # TapHieuLuc
t.lop                                        # ['AIRAC-2026-10-29', 'SUP-A12-2026']
t.theo_loai("STAR")                          # PTB kèm 'lineage' {layer_id, kind, file}
t.ptb("VVDN/STAR/HUE 2K"); t.rut             # PTB bị SUP rút
lich_su("VVDN", "VVDN/SID/CU 1A")            # PTB đó ở lớp nào, trạng thái gì, từ ngày nào
```

**Nạp một SUP mới (runbook):**
1. Tạo `sup/SUP-<số>-<năm>/<ICAO>.json` cho từng sân bay SUP đụng tới (chỉ các PTB/holding/waypoint
   SUP thay đổi; PTB rút: `status: "withdrawn"`, `segments: []`). Mọi file của một SUP khai báo
   cùng `layer.effective_from / effective_to / supersedes`, nếu khác nhau resolver từ chối lớp.
2. `source.method`: `table` nếu SUP in bảng mô tả và đã chạy parser; `manual` nếu đọc từ chart
   (mọi chặng `can_xac_nhan` + `ly_do`).
3. Chạy `kiem_tra_schema.py` (0 lỗi) và `pytest FTS Server/tools/airways/ptb/tests`.
4. Kiểm tra tập hiệu lực ở ba ngày: trước, trong, sau SUP (`tap_hieu_luc`), rồi commit kèm SUP gốc (PDF
   ngoài git, ghi `source_url`).
5. Hết hạn SUP không cần xóa file: `effective_to` tự loại nó khỏi tập hiệu lực; giữ lại để tra ngược.

Ví dụ: `vi_du/sup/SUP-VD01-2026/VVDN.json` (ghi đè `HUE 2K`, rút `CU 1A`).

## 7. Ánh xạ sang consumer hiện có — và chỗ mất thông tin

| Canonical | geojson hiển thị (`gan_rang_buoc_hien_thi`) | `Waypoint(alt_ft, spd_kt)` (engine năng lực) | `*_rules.json` `khong_che` | Lệnh engine `ADDWPT` |
|---|---|---|---|---|
| `AT` | `alt_type: AT`, `alt_ft` | `alt_ft` | `{alt_ft, loai: "bang"}` | `alt` |
| `AT_OR_ABOVE` | `alt_type`, `alt_ft = lower_ft` | `alt_ft = lower_ft` — **mất dấu** | `loai: "toi_thieu"` | `alt` — **mất dấu** |
| `AT_OR_BELOW` | `alt_type`, `alt_ft = upper_ft` | `alt_ft = upper_ft` — **mất dấu** | `loai: "toi_da"` | `alt` — **mất dấu** |
| `BETWEEN` | `alt_type: BETWEEN`, `alt_ft = lower_ft`, **thêm** `alt_ft_upper` (popup chưa hiện) | **không có cách biểu diễn** → `None` cho tới khi chốt chính sách (Phase 5) | `loai: "khoang"`, `alt_ft_min/max` (khóa mới) | không gửi được |
| speed `AT_OR_BELOW` | `speed_type`, `speed_kt` | `spd_kt` — **mất dấu** | `spd_kt` | `spd` — **mất dấu** |
| speed có điều kiện FL (holding) | — | — | — | — |
| holding | geojson có tuyến holding nhưng không có thuộc tính | không dùng | không dùng | không dùng |
| `fix_role: MAPT`, `flyover`, `course`, `dist`, `vpa_deg` | không có | không có | không có | không có |

Engine Vatm-Engine (`ADDWPT acid,wpt,[alt],[spd]`) chỉ nhận **một** độ cao, **một** tốc độ = ngữ nghĩa AT.
Chính sách áp dụng biên (mục tiêu VNAV theo biên "chặt" / kiểm tra sau mô phỏng / mở rộng engine) là
quyết định nghiệp vụ của Phase 5; dữ liệu ở đây không phụ thuộc vào quyết định đó.

## 8. Nhập tay PTB truyền thống (VOR / ILS / NDB, SID/STAR cũ)

≈ 450 PTB trên chart eAIP không có bảng mô tả. Khi cần, nhập theo đúng schema với
`category: "CONVENTIONAL"`, `source.method: "manual"`, `source.entered_by/at`, và **mọi chặng**
`can_xac_nhan: true` + `ly_do` ghi vị trí trên chart. Xem `vi_du/VVDN.json` (PTB `VOR W 17L`, độ cao
để `null` vì chưa có ai đọc chart — không điền số giả).

## 9. Công cụ

| Việc | Script |
|---|---|
| Kiểm tra schema + bất biến ngữ nghĩa cho mọi file trong thư mục | `FTS Server/tools/airways/ptb/kiem_tra_schema.py` |
| Chuẩn hóa `procedures.json` (Phase 1) → `base/<AIRAC>/<ICAO>.json` | `FTS Server/tools/airways/ptb/chuan_hoa_ptb.py` |
| Đối soát tên / tọa độ với hình học hiển thị | `FTS Server/tools/airways/ptb/doi_soat_ptb.py` |
| Kiểm chứng độc lập (đọc lại bảng thô, tính lại) | `FTS Server/tools/airways/ptb/_verify_ptb_canonical.py` |
| Tập hiệu lực base + SUP | `WebATM/server/ptb_resolver.py` |
| Chính sách đưa ràng buộc có dấu vào engine (`bien_co_du_tru`, mục 10); dựng danh sách điểm có tọa độ + mục tiêu cho một PTB (`diem_cua_ptb`), áp chính sách lên một chuỗi điểm đã nối (`ap_dung_chinh_sach`) | `WebATM/server/ptb_targets.py` |
| REST `/api/ptb/airports`, `/api/ptb/<ICAO>?date=`, `/api/ptb/<ICAO>/procedures/<kind>/<name>`, `/history/...`, `/api/ptb/policy` (quyền `aixm.read`) | `WebATM/server/ptb_api.py` |
| Gán độ cao/tốc độ vào geojson hiển thị (popup trên bản đồ), chạy lại cho cùng kết quả | `FTS Server/tools/airways/ptb/gan_rang_buoc_hien_thi.py` |
| Xuất điểm + `khong_che` cho `*_rules.json` của bộ sinh kịch bản | `FTS Server/tools/airways/ptb/xuat_khong_che_kich_ban.py` |
| Kiểm chứng Phase 6–7: bay 33 PTB RNP VVDN 35L qua engine, đo độ cao/tốc độ tại fix so với cả cửa sổ | `FTS Server/scenario/_gen_vvdn_ptb_rnp_cuaso.py`, `_verify_vvdn_ptb_rnp_cuaso.py`, báo cáo `scenario/BaoCao_KiemChung_VVDN_PTB_RNP_CuaSo.md` (Phase 6) và `tools/airways/output/BaoCao_ChotChinhSach_PTB_Phase7.md` (Phase 7) |

Bất biến ngữ nghĩa mà `kiem_tra_schema.py` kiểm tra ngoài JSON Schema: `id` khớp `icao/kind/name` và
duy nhất trong file; `seq` tăng dần trong một đoạn; `BETWEEN` có `lower_ft < upper_ft`; `AT` có hai biên
bằng nhau; `ft` khớp quy đổi từ `src`; `kt` khớp quy đổi; `fix` của chặng `CA`/`VA` là `null`;
`fix` có tọa độ trong `waypoints` hoặc PTB có ghi chú; holding `speed[]` không có hai điều kiện trùng.

## 10. Quyết định đã chốt (người dùng, 2026-12-09) và còn mở

Đã chốt:
1. Phạm vi Phase 5: chỉ 607 PTB RNP có bảng mã hóa. PTB truyền thống (≈ 450) chưa nhập tay.
2. Chính sách áp biên vào engine, Phase 5: **biên ít thay đổi nhất** — AT_OR_ABOVE → biên dưới, AT_OR_BELOW → biên trên,
   BETWEEN → biên dưới khi lên (SID, missed approach, chặng sau MAPT), biên trên khi xuống (STAR, IAP);
   tốc độ AT_OR_BELOW → biên trên. **Đã được thay ở Phase 7 (mục 5 dưới)** sau khi Phase 6 đo thấy tàu bay sát biên;
   cách chọn biên theo hướng bay vẫn giữ, chỉ thêm dự trữ và quy tắc tốc độ theo chuỗi.
3. Hình học hiển thị: chỉ gán ràng buộc cho PTB khớp tên (đúng tên, alias, biến thể); không dựng lại hình học
   cho VVPQ / VVTS / VVNB / VVCM trong Phase 5 (việc riêng sau).

4. Kết quả Phase 6 (VVDN 35L, 33 tàu A320, 2026-12-09): chính sách gốc cho độ cao 190/192 fix trong cửa sổ (AT 75/75, sai số
   ≤ 72 ft) nhưng tốc độ chỉ 22/35 và tàu bay sát biên (dư trung vị 0 ft). Biến thể CS2 (dự trữ 300 ft về phía trong cửa sổ,
   giới hạn tốc độ đặt thêm ở fix liền trước, giữ tốc độ trên mọi waypoint) cho tốc độ 34/35, biên trên 27/27, biên dưới
   87/90. Chính sách cuối chốt ở mục 5.
5. Chính sách cuối, Phase 7 (2026-12-09): **biên có dự trữ** (`bien_co_du_tru`, mặc định trong `WebATM/server/ptb_targets.py`,
   tham số `THAM_SO`): AT → đúng giá trị; AT_OR_ABOVE → biên dưới + 300 ft; AT_OR_BELOW → biên trên − 300 ft; BETWEEN rộng
   ≥ 600 ft → như trên theo hướng bay, hẹp hơn → trung điểm (`alt_bien = "giua"`); riêng biên dưới đang xuống mà điểm có mục
   tiêu kế tiếp thấp hơn → + 500 ft (tham số `du_tru_bien_duoi_truoc_xuong_ft`, giả định, `can_xac_nhan`). Tốc độ: giới hạn tại
   fix F đặt cả ở fix liền trước (`spd_nguon = giam_toc_som`), giữ trên mọi điểm sau cho tới giới hạn mới (`giu_toc_do`); tốc độ
   vào do bộ sinh kịch bản cung cấp được giữ trước giới hạn đầu tiên (`xuat_hien`); tốc độ CRE tại fix xuất hiện = min(tham số,
   mục tiêu tại fix đó). Áp trên **chuỗi đã nối** (`ap_dung_chinh_sach`, idempotent). Kết quả chạy lại VVDN 35L: xem báo cáo
   Phase 7. Mọi consumer (API, popup, geojson hiển thị, `xuat_khong_che_kich_ban.py`) dùng chính sách này; mỗi điểm vẫn kèm
   `alt_type`, `lower_ft`, `upper_ft`, `du_tru_ft`, `spd_aip_kt` để người đọc thấy biên AIP gốc.

Còn mở (cần đối chiếu chart): VVVH GUKAL 1H tại IDOTA (`+FL130 -2150`), VVDN KANGU lệch 548 m, VVPQ RNP X/Y/Z 10
(MIHER 220 m → PQ501 900 m), 119 PTB không ghi đường CHC trên trang bảng.
