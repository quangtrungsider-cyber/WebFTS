# `WebATM/nlu/` — Lớp huấn lệnh bằng ngôn ngữ tự nhiên

> **ĐÂY LÀ NGUYÊN MẪU.** Backend đã chạy và đã có test, nhưng **chưa nối vào
> giao diện**: không có nút bấm, không có ô nhập trên `frontend/`. Cách dùng
> duy nhất hiện nay là gọi thẳng hai route API hoặc gọi `NluPipeline` trong mã
> Python. **Chưa làm giọng nói** — không Whisper, không TTS, chỉ văn bản.

Người dùng **gõ** một câu huấn lệnh kiểu kiểm soát viên, hệ thống hiểu → sinh
lệnh engine → **bắt người xác nhận (readback)** → mới gửi.

**Chỉ nhận huấn lệnh tiếng Anh** theo thoại vô tuyến ICAO — thoại ATC dùng tiếng
Anh theo quy định, nên giữ thêm ngữ pháp tiếng Việt chỉ làm bộ phân tích phức tạp
mà không dùng tới. Phân vai ngôn ngữ trong gói này:

| Loại văn bản | Ngôn ngữ | Vì sao |
|---|---|---|
| Câu huấn lệnh gõ vào | Tiếng Anh | Thoại vô tuyến theo Annex 10 |
| `readback.text` | Tiếng Anh | Chính là câu đọc lên tần số |
| `Issue.message`, `readback.warnings` | **Tiếng Việt** | Văn bản giải thích hậu quả cho kiểm soát viên đọc, KHÔNG phải thoại |
| Chú thích mã, tài liệu | **Tiếng Việt** | Quy ước dự án |

---

## 1. Kiến trúc bốn tầng

```
   văn bản người dùng gõ
            │
   ┌────────▼─────────────────────────────────────────────┐
   │ Tầng 1 — grammar.py     BỘ PHÂN TÍCH TẤT ĐỊNH        │
   │   regex/văn phạm, KHÔNG gọi LLM, độ trễ ~0            │
   │   phủ toàn bộ mẫu huấn lệnh ICAO chuẩn (tiếng Anh)    │
   └────────┬─────────────────────────┬────────────────────┘
       khớp │                         │ không khớp
            │              ┌──────────▼────────────────────┐
            │              │ Tầng 2 — llm.py  CHỈ PHẦN DƯ   │
            │              │   LLMProvider cắm thay được   │
            │              │   bắt buộc xuất JSON nghiêm    │
            │              │   ngặt, không xuất lệnh thô    │
            │              └──────────┬────────────────────┘
   ┌────────▼─────────────────────────▼────────────────────┐
   │ Tầng 3 — validator.py   LỚP KIỂM CHỨNG (quan trọng     │
   │   nhất): danh sách trắng + kiểm từng tham số +         │
   │   chặn các bẫy engine đã trả giá trong dự án           │
   └────────┬───────────────────────────────────────────────┘
   ┌────────▼───────────────────────────────────────────────┐
   │ Tầng 4 — readback.py    câu đọc lại (thoại tiếng Anh)   │
   │   KHÔNG tự gửi lệnh. Chờ NGƯỜI xác nhận.               │
   └────────────────────────────────────────────────────────┘
```

| Tệp | Vai trò |
|---|---|
| `schema.py` | Lược đồ dùng chung: `Verb`, `Intent`, `Issue`, `ParseOutcome`, danh sách trắng/đen |
| `lexicon.py` | Từ vựng + chuẩn hoá: bảng chữ cái ICAO, số đọc rời, dấu thập phân của tần số |
| `patterns.py` | Tầng 1 — bảng mẫu thoại (phần DỮ LIỆU: thêm cách nói mới chỉ sửa ở đây) |
| `grammar.py` | Tầng 1 — lắp ráp: dò số hiệu, gộp mệnh đề, gắn điều kiện, chặn mâu thuẫn |
| `llm_schema.py` | Tầng 2 — câu nhắc hệ thống + lược đồ JSON nghiêm ngặt |
| `llm.py` | Tầng 2 — `LLMProvider` trừu tượng + 3 cài đặt sẵn |
| `validator.py` | Tầng 3 — điều phối: danh sách trắng, số hiệu tàu bay, hàng rào cuối |
| `rules.py` | Tầng 3 — luật của bốn lệnh gốc + dựng chuỗi lệnh engine |
| `rules_advanced.py` | Tầng 3 — luật của nhóm mở rộng: tốc độ lên/xuống, tần số, điều kiện |
| `ground.py` | Tầng 1 — bảng mẫu thoại nhóm tại sân/mặt đất ("nghe thấy gì") |
| `ground_rules.py` | Tầng 3+4 — kiểm chứng và câu đọc lại nhóm tại sân/mặt đất ("có cho phép không, đọc lại thế nào") |
| `context.py` | Bối cảnh cho tầng 3: `TrafficSnapshot` (phiên mô phỏng), `NavigationData` (điểm trọng yếu) |
| `readback.py` | Tầng 4 — câu đọc lại |
| `__init__.py` | Mặt tiền `NluPipeline` ghép bốn tầng |

### Vì sao tầng 1 phải có trước, và phải tất định

Tham khảo repo `Gotman08/simulateur-controleur-aerien` (MIT) về *hình dạng*
đường ống, nhưng **không mượn mã**. Repo đó đẩy **mọi** câu qua LLM nên chỉ đạt
~76% thực thi đúng. Ngữ pháp huấn lệnh ICAO rất hẹp và đều, nên phần lớn câu
thật xử lý được bằng regex với độ chính xác 100% và độ trễ ~0 — và quan trọng
hơn: **cùng một câu luôn cho cùng một kết quả**. LLM chỉ còn việc xử lý phần dư.

---

## 2. Tập lệnh được phép (danh sách trắng HẸP)

Mười tám loại ý định: **sáu** lệnh tác động lên tàu bay (bảng ngay dưới) và
**mười hai** lệnh tại sân/mặt đất chỉ ghi nhận (mục 2b). Mọi thứ khác bị từ chối.

| Ý định | Chuỗi engine sinh ra | Ví dụ câu huấn lệnh |
|---|---|---|
| `HDG` | `HDG VJC890 234` | "VJC890 turn left heading 234" |
| `ALT` | `ALT HVN307 FL090` | "HVN307 descend flight level 090" |
| `ALT` + tốc độ | `ALT HVN307 FL200 -1500` | "HVN307 descend flight level 200 rate of descent 1500 feet per minute" |
| `SPD` | `SPD QTR970 180` | "QTR970 reduce speed 180 knots" |
| `DCT` | `DCT KAL470 DOVIN` | "KAL470 direct DOVIN" |
| `VS` | `VS KAL470 -3000` | "KAL470 descend at 3000 feet per minute" |
| `COM` | **không có** (chỉ ghi nhận) | "KAL470 contact Ho Chi Minh Control on 125.5" |

Bốn ý định có tác dụng lên tàu bay còn nhận thêm **mệnh đề điều kiện**:

| Điều kiện | Chuỗi engine sinh ra | Ví dụ |
|---|---|---|
| `at_fix` | `AT KAL470 DOVIN DO ALT KAL470 FL200` | "KAL470 after passing DOVIN descend flight level 200" |

Tầng 1 nhận được cả:

* số hiệu viết thẳng (`VJC890`) lẫn đọc theo bảng chữ cái ICAO
  ("victor juliett charlie eight nine zero");
* trị số viết thẳng (`234`) lẫn đọc rời ("two three four", "zero niner zero");
* tần số viết thẳng (`125.5`) lẫn đọc theo thoại ("one two five decimal five");
* đơn vị `feet` / `FL` / `knots` / `feet per minute`;
* nhiều mệnh đề trong một câu cho **cùng một** tàu bay
  ("VJC890 turn left heading 234 descend flight level 090" → 2 lệnh);
* mệnh đề điều kiện đặt ở đầu câu hoặc giữa câu — chỉ những mệnh đề đứng **sau**
  nó mới bị trì hoãn ("descend FL200 after passing DOVIN speed 250" → độ cao có
  hiệu lực ngay, tốc độ chờ qua DOVIN).

## 2b. Nhóm tại sân / mặt đất — mười hai lệnh chỉ GHI NHẬN

Nguồn của tập lệnh này không phải sách thoại mà là **thoại thật**:
`tools/trich_huan_lenh_thuc_te.py` trích 4.102 lượt thoại tiếng Anh từ 115 bản
chép ghi âm trong hồ sơ điều tra sự cố, trong đó 1.799 lượt là của kiểm soát
viên, rồi đếm tần suất từng họ huấn lệnh ra
`FTS Server/data/huan_lenh_thuc_te.json`. Kết quả cho thấy sáu lệnh ban đầu chỉ
phủ 853/1.799 lượt, và **mười hai họ dưới đây đều có tần suất cao hơn `SPD`**
(20 lượt) mà lớp này đã phục vụ từ đầu.

| Ý định | Lượt đếm được | Ví dụ câu thật | Readback |
|---|---:|---|---|
| `HOLD_SHORT` | 107 | "HVN1441 hold possition" · "hold short of RWY35R" | "holding position" |
| `TAXI` | 95 | "VJC423 taxi to stand 6A via N4 and N5" | "taxi to stand 6A via N4 N5" |
| `VACATE` | 90 | "PIC6150 vacate RWY via G3" | "vacate via G3" |
| `CLEARED_LAND` | 60 | "PIC6150 wind 240 6kt RWY20L clear to land" | "runway two zero left cleared to land" |
| `CONTINUE_APPROACH` | 55 | "PIC6150 continue approach RWY20L" | "continue approach runway two zero left" |
| `START_UP` | 33 | "HVN1423 start up approve" · "push back approved face south" | "start up approved" |
| `CLEARED_TAKEOFF` | 32 | "VJC651 wind 360 degree 14 kt RWY35R clear for take off" | "runway three five right cleared for take-off" |
| `LINE_UP` | 31 | "VJC651 line up RWY35R via E" | "line up runway three five right via E" |
| `GO_AROUND` | 28 | "HVN128 go around" | "going around" |
| `CROSS_RWY` | 22 | "VJC651 cross RWY35R" | "cross runway three five right" |
| `BACKTRACK` | 11 | "VJC423 backtrack at the end" | "backtrack" |
| `CANCEL_TAKEOFF` | 3 | "cancel take off" | "cancel take-off" |

**Cả mười hai đều `engine_command = None`, `advisory = True`.** Ba phép đo trên
engine thật (`tests/test_nlu_headless_ground.py`) là căn cứ:

1. Rà cả 206 lệnh của engine: không có `LAND`, `TAKEOFF`, `LINEUP`, `BACKTRACK`,
   `VACATE`, `HOLDSHORT`, `STARTUP`, `PUSHBACK`, `GOAROUND`, `CROSS`.
2. `TAXI` thì **có** — và đó mới là chỗ nguy hiểm. Nó là công tắc **toàn cục**
   của plugin AREA (`TAXI ON/OFF [alt]`, tham số kiểu bool), không phải huấn
   lệnh lăn. Đo: `TAXI VJC651 E` → engine từ chối với lý do "Could not parse
   VJC651 as bool". Vì vậy `TAXI`/`TAXION`/`TAXIOFF`/`TAXIROUTE` nằm trong
   `FORBIDDEN_COMMANDS` làm hàng rào thứ hai.
3. `TAXION acid [spd] [length_m]` (`plugins/surfacetaxi.py`) là lệnh lăn theo
   tàu bay duy nhất, nhưng chỉ nhận tốc độ và chiều dài — **tên đường lăn trong
   huấn lệnh không có chỗ nào để đi vào engine**. Lộ trình lăn thật phải nạp sẵn
   bằng `TAXIROUTE` + `PCALL` từ tệp kịch bản, tức là thứ dựng trước chứ không
   phải một huấn lệnh xác nhận một lần.

Bắn cả loạt chuỗi lệnh "trông như huấn lệnh mặt đất" vào engine: toàn bộ ô điều
khiển (`selalt`, `selspd`, `hdg`, `swlnav`, `swvnav`) không đổi, không tàu bay
nào biến mất. Nên câu readback của nhóm này **luôn** kèm cảnh báo tiếng Việt nói
thẳng rằng tàu bay sẽ không chuyển động.

Ba điểm khác biệt so với nhóm đường dài:

* **Không lệnh nào nhận mệnh đề điều kiện** — không có chuỗi lệnh engine nào để
  trì hoãn. Riêng cất cánh, hạ cánh và huỷ cất cánh còn bị cấm dứt khoát bởi
  TLKT Đài KSKL Cà Mau PB04 mục 1.3 (xem `VERB_CAM_DIEU_KIEN`).
* **`CLEARED_TAKEOFF`, `CLEARED_LAND`, `CROSS_RWY` bắt buộc nêu số hiệu đường
  CHC**; thiếu thì từ chối, không tự điền hộ. Các lệnh còn lại thì đường CHC đã
  rõ trong ngữ cảnh vì tàu bay đang ở ngay trên nó.
* **Tầng 2 (LLM) không được xuất lệnh nhóm này** (`LLM_VERBS` hẹp hơn
  `ALLOWED_VERBS`): ngữ pháp thoại mặt đất cực kỳ khuôn mẫu nên tầng 1 phủ hết,
  đưa vào lược đồ của mô hình chỉ tạo thêm chỗ để nó đoán sai.

### Engine KHÔNG hỗ trợ — nhận ra rồi từ chối kèm lý do

| Nhóm | Vì sao |
|---|---|
| **Vòng chờ** (holding) | Engine không có lệnh vòng chờ. `HOLD` của nó là lệnh **tạm dừng mô phỏng**: đo được `HOLD` trần đưa trạng thái OP → HOLD và thời gian mô phỏng đứng yên ở 12,45 s suốt 200 bước; còn `HOLD <tàu bay> <điểm> LEFT` bị từ chối vì thừa tham số (mô phỏng chạy tiếp, tàu bay không vào vòng chờ nào). Racetrack phải dựng bằng chuỗi HDG/DIRECT theo thời gian (`plugins/webfts_atc/holding_pattern.py`), tức là một bộ điều khiển vòng kín — không thể là một huấn lệnh đơn lẻ xác nhận một lần. |
| **Chuyển tần số** | Engine không có khái niệm tần số liên lạc (đã rà cả 206 lệnh; `wpfreq` trong navdb là tần số đài VOR/NDB). Huấn lệnh vẫn được hiểu và đọc lại để luyện thoại, nhưng `engine_command = None`, `advisory = True`, và **không có gì được gửi xuống engine** — nhật ký kiểm toán ghi `nlu_command_acknowledged` chứ không phải `nlu_command_sent`. |

### Bị cấm tuyệt đối

`MOVE`, `DELRTE`, `DEL`, `DELETE`, `IC`, `RESET`, `CRE`, `ADDWPT`, `DEST`,
`ORIG`, `OP`, `HOLD`, `PCALL`, `SCHEDULE`, `SEED`, `DT`, `FF`, … (xem
`FORBIDDEN_COMMANDS` trong `schema.py`). Đây là **hàng rào thứ hai**: nếu ai đó
lỡ nới danh sách trắng, lớp kiểm chứng vẫn chặn được các lệnh nguy hiểm/có bẫy.

Huấn lệnh điều kiện là cửa **duy nhất** lồng được một chuỗi lệnh thứ hai
(`AT … DO <lệnh>`), nên hàng rào cuối kiểm cả phần lồng: từ đầu tiên sau `DO`
cũng phải nằm trong `ALLOWED_ENGINE_HEADS`.

---

## 3. Lớp kiểm chứng chặn những gì

**Từng tham số**

* tàu bay có thật trong phiên mô phỏng không (đọc từ `ACDATA` qua proxy);
* hướng trong dải 0–360 (000 quy về 360, có ghi chú);
* mực bay FL10–FL600 / độ cao 0–60 000 ft; so thêm với **trần bay công bố của
  BADA** cho đúng loại tàu bay đó (cảnh báo nếu vượt);
* tốc độ nằm trong **chặn tuyệt đối của loại tàu bay**:
  `Vstall(clean) … VMO` lấy thẳng từ tệp `.OPF` của BADA qua
  `WebATM/server/bada_api.py::get_speed_envelope_kt()` — không có bảng tốc độ
  tự bịa. Nếu loại tàu bay không có trong BADA thì dùng dải tạm
  `100–350 kt` và **gắn cảnh báo `can_xac_nhan`**, không im lặng cho qua.
  ⚠️ Dải này là chặn ở **mực nước biển**, KHÔNG phải trị số chắc chắn đạt được
  — xem phát hiện số 1 ở mục 7;
* điểm `DCT` có trong dữ liệu dẫn đường (`WebATM/static/data/airways/*.json`)
  **và** nằm trong đường bay hiện tại của chính tàu bay đó. Không xác minh được
  (chưa có `ROUTEDATA`) thì **từ chối**, không chỉ cảnh báo — xem bên dưới.

**Bẫy engine đã trả giá trong dự án này** — mọi mục dưới đây đã được **đo trực
tiếp trên engine**, xem `tests/test_nlu_headless.py` và mục 7.

| Bẫy | Nơi kiểm chứng xử lý | Số đo |
|---|---|---|
| `SPD` âm thầm đặt `swvnavspd = False` — `autopilot.py::selspdcmd` | Luôn cảnh báo; nếu tàu **đang bay** thì nói rõ "có hiệu lực ngay lập tức" | `True → False` trên cả A320/A359/B77W |
| `ALT` đặt `swvnav = False`, `HDG` đặt `swlnav = False` | Cảnh báo rõ tàu sẽ rời profile/đường bay đã lập | Đúng cờ đó đổi, hai cờ kia **không** đổi |
| `DIRECT` chỉ nhận điểm **đã nằm trong đường bay của chính tàu bay đó** | So với `ROUTEDATA`: **từ chối** cả khi điểm ngoài đường bay (`dct_fix_not_in_route`) lẫn khi chưa có dữ liệu đường bay để xác minh (`dct_route_unverified`) | Engine từ chối ở tầng phân tích tham số; điểm hoạt động **không đổi**, huấn lệnh **không có hiệu lực** nào |
| `txt2alt` chỉ nhận nhánh `FL` khi chuỗi dài ≥ 4 ký tự | Luôn đệm 3 chữ số (quy ước ICAO + phòng xa; với sàn FL10 hiện tại thì dạng chưa đệm cũng đủ 4 ký tự nên chưa cứu trị số nào đang dùng) | `FL5` bị từ chối — độ cao giữ nguyên 20 000 ft; `FL05`/`FL005` đều ra 500 ft |
| `txt2spd` hiểu trị số 0.1–1.0 là **số Mach** | Dải tốc độ loại trừ khoảng đó; lệnh luôn là số nguyên knot | — |
| Lệnh `HDG` **không mang chiều quay** | Cảnh báo `hdg_turn_direction_ignored`, nêu đích danh phía tàu sẽ quay theo vệt bay hiện tại | Phát "turn left heading 234" cho tàu ở 065° → tàu quay **sang phải +169,6°** |
| Dải BADA là chặn ở mực nước biển | Cảnh báo `spd_min_altitude_dependent` trên mọi lệnh SPD | B77W: Vstall công bố 178 kt, nhưng Vmin thật ở FL300 là **231,4 kt** |

**Năm bẫy của nhóm huấn lệnh mở rộng** — đo bằng
`tests/test_nlu_headless_extended.py`.

| Bẫy | Nơi kiểm chứng xử lý | Số đo |
|---|---|---|
| `VS` **không có mực bay đích thì không làm gì**: tốc độ lên/xuống thực tế là `swaltsel × sign(selalt − alt) × \|vs\|`, mà `swaltsel` chỉ bật khi còn chênh lệch độ cao | **Từ chối** `vs_no_target_altitude`; không có dữ liệu `vs` để xác minh thì cũng từ chối (`vs_state_unverified`) | Phát `VS 1500` cho tàu bay bay bằng FL300 → `selvs = 1500 ft/phút`, độ cao đứng yên **30000,0 ft** và `vs = 0,0 ft/phút` suốt 400 s, engine không báo lỗi |
| Engine **bỏ qua DẤU** của `VS` | **Từ chối** `vs_direction_conflict` khi chiều yêu cầu ngược chiều tàu bay đang đi; mọi readback đều nói rõ chiều lấy từ mực bay đích | Hai tàu bay cùng hạ độ cao, một bên `VS +3000` một bên `VS −3000` → vết bay **giống hệt** (cùng 29031,9 ft tại t = 61 s) |
| Lệnh lồng trong `AT … DO …` **bắt buộc mang số hiệu tàu bay**: nhánh "tự chèn số hiệu" của engine là mã chết (nó đọc `Command.annotations`, mà `ALT`/`SPD`/`HDG` đăng ký bằng chú giải kiểu Python nên `annotations` rỗng) | `render_engine_command` luôn dựng `AT <acid> <điểm> DO <LỆNH> <acid> …` | `AT x XONUS DO ALT FL240` xếp hàng đúng chuỗi `ALT FL240`; tới lúc qua XONUS engine báo *"Aircraft with callsign FL240 not found"* và `selalt` **giữ nguyên 30000 ft** |
| `AT` **bật lại dẫn đường ngang**: `route.at()` kết thúc bằng `Route.direct()`, hàm này đặt `swlnav = True` (`route.py` dòng 1134) | Cảnh báo `at_enables_lnav`, nói rõ tàu bay đang bay vector sẽ bỏ vector | Tàu bay vector hướng 180 (swlnav = False từ t = 20 s) nhận lệnh điều kiện lúc t = 25 s → **swlnav True tại t = 25,5 s**, bỏ vector quay về XONUS |
| **Lỗi engine**: `AT acid fix FL240/250` ghi TỐC ĐỘ vào ô ràng buộc ĐỘ CAO (`route.py` dòng 740 dùng `wpalt` thay vì `wpspd`) | Dạng kết hợp **không bao giờ được sinh** — chỉ dựng `AT … DO <lệnh>` | `AT x ITBAM FL240/250` → `wpalt[ITBAM] = 422,0 ft` (chính là 250 kt quy ra m/s rồi đổi sang bộ); tàu bay lao từ FL300 xuống, còn 27332 ft sau 300 s và vẫn đang xuống |

Ngoài ra, tác dụng phụ của lệnh lồng **xảy ra muộn**, đúng lúc qua điểm — cảnh
báo `at_deferred_side_effects`. Đo được độ trễ **81 s** trong kịch bản kiểm
chứng (phát lúc t = 20,0 s, cờ `swvnav` tắt lúc t = 101,5 s).

**Mọi lệnh bị từ chối đều kèm LÝ DO đọc được bằng tiếng Việt**, ví dụ:

```
dct_fix_not_in_route — Điểm TRN không nằm trong đường bay hiện tại của tàu bay
(DOVIN, NOBID, VILAO). Engine chỉ chuyển tới điểm ĐÃ có trong đường bay; lệnh
này sẽ bị từ chối và KHÔNG có hiệu lực — tàu bay vẫn bay tới điểm cũ trong khi
kiểm soát viên tưởng đã cấp huấn lệnh.
```

---

## 4. Cắm mô hình chạy tại chỗ (BẮT BUỘC đọc với môi trường VATM)

> ⚠️ **Môi trường VATM nên trỏ tầng 2 về mô hình nội bộ.** Dữ liệu khai thác
> (số hiệu chuyến bay thật, nội dung huấn lệnh thật) **không được ra khỏi hệ
> thống**. `AnthropicProvider` chỉ dành cho máy phát triển và dữ liệu giả lập.

Mặc định của gói là `NullProvider` — tầng 2 **tắt hẳn**, nên không thể vô tình
gửi dữ liệu ra ngoài do quên cấu hình.

### Biến môi trường

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `WEBFTS_NLU_LLM_PROVIDER` | `none` | `none` \| `local` \| `anthropic` |
| `WEBFTS_NLU_LOCAL_URL` | *(rỗng)* | Điểm cuối HTTP của mô hình nội bộ |
| `WEBFTS_NLU_LOCAL_MODEL` | `local` | Tên model gửi kèm |
| `WEBFTS_NLU_LOCAL_TIMEOUT` | `20` | Giây |
| `WEBFTS_NLU_LLM_MODEL` | `claude-sonnet-5` | Chỉ dùng khi provider = `anthropic` |
| `ANTHROPIC_API_KEY` | — | SDK tự đọc. **Không bao giờ ghi khoá vào mã nguồn.** |

### Cách 1 — điểm cuối HTTP nội bộ (`LocalHTTPProvider`)

```bash
export WEBFTS_NLU_LLM_PROVIDER=local
export WEBFTS_NLU_LOCAL_URL=http://10.0.0.5:8000/atc-intent
```

Giao kèo cố ý tối giản để cắm được vào bất kỳ dịch vụ suy luận nội bộ nào:

```
POST <WEBFTS_NLU_LOCAL_URL>
{
  "model": "...", "system": "<SYSTEM_PROMPT>", "utterance": "<câu người gõ>",
  "schema": { <LLM_INTENT_SCHEMA> }, "known_callsigns": ["VJC890", ...]
}
→ 200 { <payload đúng LLM_INTENT_SCHEMA> }        # hoặc {"json": {...}}
```

### Cách 2 — tự viết provider (ví dụ: mô hình nạp thẳng trong tiến trình)

```python
from WebATM.nlu import LLMProvider, set_provider

class MyInHouseModel(LLMProvider):
    name = "vatm-inhouse"

    def extract(self, text, *, known_callsigns=()):
        # Phải trả về dict đúng LLM_INTENT_SCHEMA. Nếu không gọi được mô hình
        # thì ném LLMUnavailable — đường ống sẽ hạ xuống "unparsed", không đoán.
        return my_model.infer(text, known_callsigns)

set_provider(MyInHouseModel())
```

Dù dùng provider nào, payload trả về **luôn được kiểm lại bằng mã** trong
`llm._validate_payload()`: sai lệnh, sai dạng số hiệu, thiếu trị số, hay cố
nhét chuỗi lệnh engine vào trường `fix` đều bị chặn. Không tin vào việc mô hình
"tự giữ" lược đồ.

---

## 5. API

Cả hai route **đều yêu cầu đăng nhập** như mọi route khác trong
`WebATM/server/` (JWT qua header `Authorization: Bearer <token>`).

### `POST /api/nlu/parse` — quyền `simulation.read`

Hiểu câu, kiểm chứng, trả readback. **KHÔNG gửi gì tới engine.**

```jsonc
// → { "text": "VJC890 turn left heading 234" }
// ←
{
  "status": "ok",                    // ok | ambiguous | rejected | unparsed
  "source": "grammar",               // grammar | llm
  "requires_confirmation": true,
  "commands": [{
    "intent": { "verb": "HDG", "callsign": "VJC890",
                "params": { "heading_deg": 234, "turn": "left" }, "...": "..." },
    "engine_command": "HDG VJC890 234",
    "ok": true,
    "issues": [{ "code": "hdg_disables_lnav", "severity": "warning",
                 "message": "HDG đặt swlnav = False: ..." }]
  }],
  "readback": {
    // Thoại tiếng Anh — thứ kiểm soát viên đọc lên tần số.
    "text": "VJC890, turn left heading two three four.",
    // Giải thích hậu quả bằng tiếng Việt — để hiểu, không phải để phát.
    "warnings": ["HDG đặt swlnav = False: ...",
                 "Chiều quay không được truyền xuống engine..."]
  },
  "issues": [],
  "confirmation_token": "1798006662.5cee6c56...",
  "expires_at": 1798006662
}
```

### `POST /api/nlu/confirm` — quyền `simulation.command_send`

Gửi lệnh **đã được người dùng đọc lại và xác nhận**.

```jsonc
// → {
//     "intents": [ <nguyên các intent do parse trả về> ],
//     "confirmation_token": "1798006662.5cee6c56...",
//     "readback_confirmed": true          // thiếu/false -> 400
//   }
// ← { "sent": true, "results": [{ "command": "HDG VJC890 234", "success": true }],
//     "readback": { ... } }
```

Bước này **không tin chuỗi lệnh do client gửi lên**. Client gửi lại *ý định*;
máy chủ (1) ký lại HMAC để chắc đúng là ý định đã qua `parse`, (2) **chạy lại
toàn bộ lớp kiểm chứng trên trạng thái phiên HIỆN TẠI**, rồi (3) mới dựng chuỗi
lệnh và gửi qua `proxy.send_command()`. Tàu bay biến mất giữa lúc đọc readback
và lúc bấm xác nhận vẫn bị chặn (HTTP 409). Mọi lần gửi đều ghi vào nhật ký
kiểm toán (`nlu_command_sent` / `nlu_command_failed`).

---

## 6. Dùng trực tiếp trong Python

```python
from WebATM.nlu import NluPipeline, TrafficSnapshot, StaticNavigationData

pipe = NluPipeline(
    traffic=TrafficSnapshot.from_proxy(proxy),      # hoặc .from_traffic_data(...)
    navdata=StaticNavigationData(["DOVIN", "NOBID"]),
    use_llm=False,                                   # chỉ chạy tầng tất định
)
outcome = pipe.parse("VJC890 turn left heading 234")
print(outcome.status, [c.engine_command for c in outcome.commands])
print(outcome.readback.text)
```

## 7. Kiểm thử

```bash
python -m pytest -q                                      # 186 ca (121 logic + 65 headless)
python -m pytest tests/test_nlu.py -q                    # 73 ca  — bốn lệnh gốc, thuần logic
python -m pytest tests/test_nlu_extended.py -q           # 48 ca  — nhóm mở rộng, thuần logic
python -m pytest tests/test_nlu_headless.py -q           # 41 ca  — CHẠY ENGINE THẬT, ~8 s
python -m pytest tests/test_nlu_headless_extended.py -q  # 24 ca  — CHẠY ENGINE THẬT, ~9 s
python -m pytest -q -m "not headless"                    # bỏ phần cần engine
```

`tests/test_nlu.py` và `tests/test_nlu_extended.py` **không bao giờ gọi API
Anthropic thật** (dùng `FakeProvider`) và **không cần engine** (trạng thái phiên
tiêm bằng `TrafficSnapshot.from_traffic_data`).

Hai tệp headless dùng chung quy ước đo nhưng kịch bản khác nhau: tệp gốc đo bốn
lệnh cơ bản, tệp `_extended` cần tàu bay **thực sự bay qua một lộ điểm** thì huấn
lệnh điều kiện mới kích hoạt được, nên nó đặt tàu bay cách XONUS 15 NM và đo
quanh thời điểm qua điểm (t ≈ 101,5 s). Phần hạ tầng của nó nằm ở
`tests/nlu_headless_harness.py`. Lệnh `HOLD` được đo trong **một tiến trình
riêng, chặn cứng số bước**: nó đóng băng mô phỏng nên vòng lặp
`while simt < t_end: step()` sẽ treo vĩnh viễn nếu chạy chung.

`tests/test_nlu_headless.py` thì ngược lại: nó **chạy thật** Vatm-Engine
headless (`bs.init(mode='sim', detached=True)`), nạp đúng những chuỗi lệnh do
`NluPipeline` sinh ra (không gõ tay chuỗi nào), lấy mẫu vết bay 0,25 s rồi đo
lại xem tàu bay có đạt đúng trị số đã readback không. Kịch bản tự dựng bằng
`CRE`/`ADDWPT` (16 tàu bay, 300 s mô phỏng) nên chạy xong trong ~8 s.

**Số đo thật, 3 loại tàu bay (A320 / A359 / B77W), dung sai chọn theo sai số dư
đo được chứ không áp đặt:**

| Lệnh | Đo được | Dung sai |
|---|---|---|
| `HDG … 234` | 234,000° cả 3 loại (lệch **0,000°**) | ±1,0° |
| `ALT … FL280` | 28 000,00 ft cả 3 loại (lệch **0,00 ft**) | ±50 ft |
| `SPD … 210/260` | 210,000 / 260,000 kt (lệch **0,000 kt**) | ±2 kt |
| `DCT … ITBAM` | điểm hoạt động 0 → 2; vệt bay lệch phương vị tới điểm **0,45°**; khoảng cách giảm đều | ±2,0° |

### Phát hiện khi đo thật (đã sửa lại lớp NLU cho khớp)

1. **Dải BADA không phải cam kết đạt được.** `Vstall(CR)` của BADA là trị số ở
   mực nước biển. Đo ở FL300: Vmin thật của mô hình tính năng là **182,65 kt**
   (A320), **187,98 kt** (A359), **231,40 kt** (B77W) — trong khi Vstall công bố
   của B77W chỉ 178 kt. Nghĩa là `SPD B77W 210`, dù lớp kiểm chứng coi là nằm
   trong dải, vẫn khiến tàu bay ổn định ở 231,4 kt **mà engine không báo lỗi**.
   → Thêm cảnh báo `spd_min_altitude_dependent` cho mọi lệnh SPD, và đổi chữ
   "dải vật lý" thành "chặn tuyệt đối" để thôi ngầm hứa.
2. **"turn left" không tới được engine.** Lệnh `HDG` của engine chỉ có một tham số
   hướng. Đo được: phát "turn left heading 234" cho tàu đang ở vệt bay 065° thì
   tàu quay **sang phải +169,6°** (phía ngắn hơn) — ngược hẳn câu readback.
   → Thêm cảnh báo `hdg_turn_direction_ignored`, dùng vệt bay thật trong
   `TrafficSnapshot.track_deg` để nêu đích danh phía tàu sẽ quay.

### Nhóm mở rộng — số đo và phát hiện

| Lệnh | Đo được | Dung sai |
|---|---|---|
| `ALT … FL280 -1500` | ổn định đúng **−1500 ft/phút** (lệch nhiều nhất dưới 60 ft/phút trong cửa sổ 35 s), dừng ở 28 000 ft | ±150 ft/phút |
| `VS … -3000` | từ −1500 lên **−3000 ft/phút** sau khi phát | ±150 ft/phút |
| `AT … DO ALT …` | `selalt` 30 000 → **24 000 ft** đúng tại t = 101,5 s (thời điểm qua XONUS) | ±50 ft |
| `AT … DO SPD …` | `selspd` 280 → **250 kt** đúng tại thời điểm qua điểm | ±2 kt |
| `AT … DO HDG …` | bắt đúng hướng **270,0°** sau khi qua điểm | ±1,0° |
| nhiều mệnh đề | `ALT` + `SPD` cùng có hiệu lực: 28 000 ft **và** 250 kt | ±50 ft / ±2 kt |

3. **`VS` đứng một mình là lệnh rỗng nếu tàu bay đang bay bằng.** Xem bảng bẫy ở
   mục 3. → Lớp kiểm chứng đọc `vs` từ `ACDATA` và **từ chối** khi tàu bay không
   lên/xuống, hoặc lên/xuống ngược chiều yêu cầu. `ACDATA` **không** phát
   `selalt`, nên `vs` là dấu hiệu duy nhất cho biết tàu bay có đang bám một mực
   bay đích hay không.
4. **Nhánh "tự chèn số hiệu" của `AT … DO` là mã chết.** Xem bảng bẫy ở mục 3.
   → Chuỗi lệnh lồng luôn được dựng kèm số hiệu tàu bay.
5. **`AT` bật lại `swlnav`.** Xem bảng bẫy ở mục 3. → Cảnh báo
   `at_enables_lnav`. Không chặn được vì `ACDATA` không phát `swlnav`.
6. **`HOLD` đóng băng mô phỏng.** Đo: trạng thái OP → HOLD, thời gian mô phỏng
   đứng yên ở **12,45 s** suốt 200 bước. → Vòng chờ bị từ chối kèm lý do thay vì
   "làm gần đúng", và `HOLD` nằm trong `FORBIDDEN_COMMANDS`.

---

## 8. Còn thiếu gì để dùng thật

1. **Phủ mẫu câu.** Tầng 1 mới phủ các mẫu liệt kê ở mục 2. Còn thiếu: tốc độ
   **Mach**, **QNH/độ cao chuyển tiếp**, huấn lệnh điều kiện theo **cự ly/thời
   gian** ("10 miles before DOVIN", "at 1230 UTC" — engine chỉ có điều kiện theo
   lộ điểm nên hai dạng này cũng sẽ phải từ chối), và **vòng chờ** (engine không
   hỗ trợ, xem mục 2).
2. **`VS` chưa dùng được khi tàu bay đang bay bằng.** Đúng theo hành vi engine,
   nhưng nghĩa là thoại thật kiểu "expedite descent" sau một lệnh mực bay **đã
   ổn định** sẽ bị từ chối. Muốn làm đúng phải biết `selalt`, mà `ACDATA` không
   phát trường đó — cần mở thêm kênh dữ liệu từ proxy.
3. **Điều kiện chỉ gắn theo vị trí trong câu.** Một câu có **hai** mệnh đề điều
   kiện bị trả về "mơ hồ" thay vì xử lý; thoại thật hiếm nhưng không phải không
   có.
4. **Dữ liệu dẫn đường còn hẹp — đã hẹp bớt (23/12/2026).**
   `AirwayNavigationData` nay hợp nhất **hai** nguồn và có **298 điểm**:

   | Nguồn | Số điểm | Phạm vi |
   |---|---:|---|
   | `WebATM/static/data/airways/airways_*.json` | 217 | đường bay **en-route** |
   | `FTS Server/data/ptb/lo_diem_phu_luc_A_V4_1.json` | +81 mới (97 điểm, 16 đã trùng) | lộ điểm thiết kế **cụm LT-TSN** (Phụ lục A, bộ hồ sơ V4.1) |

   `DOVIN` (dùng làm ví dụ trong mô tả nhiệm vụ) **trước đây không có** trong
   tập đang nạp: tầng 1 vẫn phân tích đúng câu "KAL470 direct DOVIN" nhưng lớp
   kiểm chứng từ chối với lý do `dct_unknown_fix`. Nạp Phụ lục A đã vá đúng lỗ
   hổng đó — giờ `DOVIN`, `LT754`, `LT810`, `RW23R`, `TEGAR`, `UNVOR`, `XOBAV`…
   đều tra được. (`LT820` và `TS930` trả `False` — **đúng**, hai điểm này đã bị
   bỏ khỏi thiết kế V4.1.)

   **Vẫn còn hẹp:** chưa gồm điểm SID/STAR của các sân bay **ngoài cụm LT-TSN**,
   nên `DCT` tới một điểm SID/STAR của VVNB, VVDN… vẫn bị từ chối là "điểm lạ".

   > **Cảnh báo:** sáu tên (`TS912`, `TS454`, `TS456`, `TS452`, `TS500`,
   > `RW07R`) tồn tại ở **cả** bộ AIRAC đang hiệu lực lẫn Phụ lục A **nhưng ở vị
   > trí khác nhau** (lệch tới 180 km). Lớp này chỉ trả lời "tên này có phải điểm
   > trọng yếu không" nên không bị ảnh hưởng — nhưng **đừng dùng nó để tra toạ
   > độ**. Chi tiết ở `docs/LT_TSN_V4_1_CHANGELOG_FOR_WEBFTS.md`.

   Thêm nữa, `DCT` nay đòi **có `ROUTEDATA` của đúng tàu bay đó** mới cho gửi;
   WebFTS chỉ nhận `ROUTEDATA` cho tàu bay đang được theo dõi, nên trong thực tế
   phải chọn tàu bay trước khi cấp huấn lệnh `direct`.
5. **Dải tốc độ cho loại ngoài BADA.** Dải tạm `100–350 kt` là ước lượng, đã
   gắn cờ `can_xac_nhan` — cần người có thẩm quyền chốt hoặc bổ sung nguồn.
6. **Chặn dưới của SPD vẫn chưa theo độ cao.** Lớp kiểm chứng mới chỉ *cảnh báo*
   rằng tốc độ tối thiểu tăng theo độ cao (phát hiện số 1 ở mục 7); nó **chưa
   tính được** Vmin thật tại mực bay hiện tại, vì trị số đó do mô hình tính năng
   của engine quyết định chứ không có trong số liệu BADA công bố. Hệ quả: một
   lệnh giảm tốc nằm trong dải vẫn có thể không đạt được, và người dùng chỉ biết
   qua cảnh báo chứ không bị chặn. Muốn chặn đúng thì phải hỏi engine Vmin theo
   từng tàu bay (cần mở thêm kênh dữ liệu từ proxy).
7. **Nhiều tàu bay trong một câu.** Hiện từ chối ("multiple_callsigns").
8. **Chiều quay dài.** Engine không nhận chiều quay, nên muốn ép tàu quay phía
   dài (vì lý do phân cách) thì phải tự dẫn bằng hướng trung gian — lớp NLU mới
   chỉ cảnh báo chứ chưa tự sinh chuỗi hướng trung gian.
