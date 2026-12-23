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
| `schema.py` | Lược đồ dùng chung: `Verb`, `Intent`, `Issue`, `ParseOutcome`, danh sách trắng/đen, lược đồ JSON cho LLM |
| `lexicon.py` | Từ vựng + chuẩn hoá: bảng chữ cái ICAO, số đọc rời |
| `grammar.py` | Tầng 1 — bộ phân tích tất định |
| `llm.py` | Tầng 2 — `LLMProvider` trừu tượng + 3 cài đặt sẵn |
| `validator.py` | Tầng 3 — điều phối: danh sách trắng, số hiệu tàu bay, hàng rào cuối |
| `rules.py` | Tầng 3 — luật của từng lệnh + dựng chuỗi lệnh engine |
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

Chỉ bốn lệnh. Mọi thứ khác bị từ chối.

| Lệnh | Chuỗi engine sinh ra | Ví dụ câu huấn lệnh |
|---|---|---|
| `HDG` | `HDG VJC890 234` | "VJC890 turn left heading 234" |
| `ALT` | `ALT HVN307 FL090` | "HVN307 descend flight level 090" |
| `SPD` | `SPD QTR970 180` | "QTR970 reduce speed 180 knots" |
| `DCT` | `DCT KAL470 DOVIN` | "KAL470 direct DOVIN" |

Tầng 1 nhận được cả:

* số hiệu viết thẳng (`VJC890`) lẫn đọc theo bảng chữ cái ICAO
  ("victor juliett charlie eight nine zero");
* trị số viết thẳng (`234`) lẫn đọc rời ("two three four", "zero niner zero");
* đơn vị `feet` / `FL` / `knots`;
* nhiều mệnh đề trong một câu cho **cùng một** tàu bay
  ("VJC890 turn left heading 234 descend flight level 090" → 2 lệnh).

### Bị cấm tuyệt đối

`MOVE`, `DELRTE`, `DEL`, `DELETE`, `IC`, `RESET`, `CRE`, `ADDWPT`, `DEST`,
`ORIG`, `OP`, `HOLD`, `PCALL`, `SCHEDULE`, `SEED`, `DT`, `FF`, … (xem
`FORBIDDEN_COMMANDS` trong `schema.py`). Đây là **hàng rào thứ hai**: nếu ai đó
lỡ nới danh sách trắng, lớp kiểm chứng vẫn chặn được các lệnh nguy hiểm/có bẫy.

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
python -m pytest -q                            # 114 ca (73 logic + 41 headless)
python -m pytest tests/test_nlu.py -q          # 73 ca, thuần logic, ~0,5 s
python -m pytest tests/test_nlu_headless.py -q # 41 ca, CHẠY ENGINE THẬT, ~8 s
python -m pytest -q -m "not headless"          # bỏ phần cần engine
```

`tests/test_nlu.py` **không bao giờ gọi API Anthropic thật** (dùng
`FakeProvider`) và **không cần engine** (trạng thái phiên tiêm bằng
`TrafficSnapshot.from_traffic_data`).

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

---

## 8. Còn thiếu gì để dùng thật

1. **Giao diện.** Chưa có ô nhập + hộp readback trên `frontend/`. Luồng hai
   bước parse → confirm đã sẵn sàng cho UI nhưng chưa ai gọi.
2. **Giọng nói.** Cố ý chưa làm. Khi làm, STT chỉ nên thay chỗ "người gõ" —
   bốn tầng phía sau giữ nguyên, và readback vẫn phải bắt xác nhận.
3. **Phủ mẫu câu.** Tầng 1 mới phủ các mẫu liệt kê ở mục 2. Mẫu thật khác
   (huấn lệnh điều kiện "after passing…", tốc độ Mach, QNH, vòng chờ, chuyển
   tần số) chưa có — hiện rơi xuống tầng 2 hoặc báo không hiểu.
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
