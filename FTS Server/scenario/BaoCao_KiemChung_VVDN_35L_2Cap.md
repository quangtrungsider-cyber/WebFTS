# Báo cáo kiểm chứng — VVDN-35L-ONLY-2CAP

**Kịch bản:** 02 cặp tàu bay cất/hạ cánh **chỉ dùng đường CHC 35L** tại Đà Nẵng
**Ngày:** 04/12/2026 · **Nhánh:** `kich-ban/vvdn-35l-2cap` · **Seed:** 20261204

---

## I. Kết quả

> **20/20 mục ĐẠT, 0 mục không đạt** — kiểm chứng độc lập, có chạy mô phỏng thật.

Điều kiện nghiệp vụ then chốt đều đạt bằng số đo trong mô phỏng, không phải trên lịch:

| | Yêu cầu | Đo được |
|---|---|---|
| Chạy đà sau khi đuôi tàu đến vượt mốc thoát ly | ≥ 30 s | **+31 s** (cả hai cặp) |
| Hai tàu trên đường CHC cùng lúc | không được | **không lúc nào** |
| Xung đột mặt đất | 0 | **0 cặp** |
| Tàu "trôi" do lệnh MOVE | 0 | **không có** |
| Lệch tim 35L khi lineup | — | **0,37 m** |
| Tàu đi leo tới mực bay cuối SID | FL150 | **15 000 ft** (cả hai) |

---

## II. Kịch bản mô phỏng tình huống gì

**Tàu đến** (VN101, VN102 — A321): xuất hiện tại **CADAS** (25,0 NM từ ngưỡng 35L),
bay STAR DOTEN + ILS V 35L, giãn cách **240 s**. VN101 thoát ly qua **G4/E4** về
**bến 26**; VN102 qua **G6/E6** về **bến 11**.

**Tàu đi** (VN201, VN202 — A321): lăn từ **bến 26** theo đường lăn E → E1, dừng chờ
trước 35R. Giãn cách **240 s**. Cất cánh theo **SID BUNTA 2G**.

**Ba pha của tàu đi** — tách biệt, mỗi pha một điều kiện:

| Pha | Điều kiện | Hành động |
|---|---|---|
| 1 | Tàu đến qua thềm **+5 s** | Cắt qua 35R, **dừng tại điểm chờ 35L trên G1** |
| 2 | Tàu đến **thoát ly hẳn** khỏi 35L | Lên lòng đường CHC, lineup đầu 35L |
| 3 | Đuôi tàu đến vượt mốc thoát ly **+30 s** | Chạy đà |

**Vì sao tách ba pha:** đo được tàu đến cần **52 s** (lối G4) và **71 s** (lối G6) mới
xả đà xong và rẽ khỏi 35L. Nếu cho tàu đi lên lòng đường CHC ngay sau 5 giây thì có
**11 giây hai tàu cùng chạy trên 35L, cách nhau 2 007 m** — vi phạm quy tắc chiếm dụng
một đường CHC. Người dùng chọn phương án ba pha này sau khi xem số liệu đó.

**Nhánh lộ trình D:** nếu tàu đi (rời bến 26 đi xuống) và tàu đến (lên bắc về bến 26)
gặp nhau trên đoạn E giữa `16.049407` và `16.052437`, tàu đi đổi sang lộ trình D.
Phép kiểm chạy trên **chính chuỗi vị trí sẽ phát ra bằng MOVE**, không ước lượng.
Với giãn cách 4 phút, **tình huống này không xảy ra** — cả hai tàu đi đều dùng tuyến E.
Nhánh D vẫn được cài đặt đầy đủ nhưng **chưa được kiểm chứng trong kịch bản này**.

---

## III. Nguồn dữ liệu

| Hạng mục | Nguồn |
|---|---|
| Tim đường CHC, đường lăn, bến đỗ | `aerodrome_layout/.../VVDN/{runway,taxiway}_centerlines.geojson`, `gates.geojson` |
| STAR DOTEN + cao độ từng điểm | `WebATM/server/vvdn_procedures.py` |
| SID BUNTA 2G (hình học) | `vatm_kmz/procedures_index.json` + `procedures_by_airport/vatm_procedures_VVDN.geojson` |
| Tốc độ tiếp cận | **BADA 3.16** `A321__.OPF`: Vstall AP 106 / LD 103 KCAS |
| Chuỗi xả đà + thoát ly | Kịch bản tham chiếu `VVDN 2026-08-10_08-06-28 (bản 40)` |
| 13 toạ độ tuyến lăn | Người dùng cung cấp — **đã đo lại toàn bộ** |

**Kiểm chứng 13 toạ độ người dùng đưa:** mọi điểm nằm trên tim một đường lăn/CHC, sai
lệch **≤ 0,6 m**; hướng 352° khớp đúng tim 35L đo được. Ghi chú về cách gọi: các điểm
gọi "E4/E6" thực tế nằm trên **G4/G6**, và "điểm chờ 35L trên E1" nằm trên **G1** —
đúng nghiệp vụ, chỉ khác tên.

**Tốc độ tiếp cận** (nội suy theo cự ly tới ngưỡng, từ Vstall thật của A321):

| CADAS | MONRY | TAMLA | KALET | NB2 | DN351 | Ngưỡng |
|---|---|---|---|---|---|---|
| 200 | 187 | 172 | 160 | 150 | 148 | **134 kt** |

134 kt = 1,3 × Vstall_LD (103 KCAS) — cùng công thức `bada_api._derive_approach_speeds`.

---

## IV. Các lỗi đã phát hiện và sửa

Phần này là giá trị chính của báo cáo: **mọi lỗi dưới đây chỉ lộ ra khi chạy mô phỏng
thật**, không phép kiểm tĩnh nào bắt được.

### 4.1. Tàu bị kéo 1 400 m trong 1 giây (người dùng phát hiện)

**Triệu chứng người dùng báo:** *"VN101 hạ cánh nhưng đang xả đà còn khoảng 120 kt thì
đột nhiên biến mất và di chuyển đến gần 16.049043, 108.200260"*.

**Nguyên nhân:** chuỗi MOVE khởi động tại điểm cuối chuỗi thoát ly — một chỗ **tàu chưa
bao giờ tới**. Lệnh MOVE đầu tiên dịch tàu từ doc 715 m sang doc 2 100 m: **2 962 kt**.

**Vì sao hiệu chuẩn không phát hiện:** nó đo trên tệp **đã có lệnh MOVE**, nên ghi lại
chính hậu quả của cú kéo, rồi lần sinh sau kéo còn sớm hơn — **một vòng lặp tự củng cố**.

**Cách sửa:** thêm chế độ `--hieu-chuan` sinh bản `_HIEUCHUAN` **không có lệnh MOVE nào**
cho tàu đến. Đo trên bản đó mới ra số thật: tàu cần **55 s** (G4) và **75 s** (G6) mới
xong xả đà — trong khi đang chuyển sang MOVE ở giây **13** và **38**.

### 4.2. Mốc hiệu chuẩn không tồn tại

Mốc cũ là "tàu tới waypoint cuối". Nhưng engine **xoá tàu ngay khi hết route**
(Guide 4.1), nên tàu biến mất trước khi tới. Đổi sang mốc vật lý **"giảm còn ≤ 12 kt"**,
và ghi **cả vị trí** để chuỗi MOVE bắt đầu đúng chỗ tàu đang đứng (Guide 4.2).

Mốc "đuôi vượt mốc thoát ly" thì **generator tự tính** từ chuỗi MOVE — không hiệu chuẩn
được, vì bản hiệu chuẩn không có MOVE nên tàu dừng cách mốc G4 còn 81 m.

### 4.3. Hàm rải mẫu MOVE không phát điểm cuối tuyến

Vòng lặp dùng `f = k / n` nên `f` **không bao giờ bằng 1** — điểm cuối mỗi đoạn không
được phát ra, tàu luôn dừng **trước** đích. Lỗi có từ đầu, ẩn vì đoạn ngắn (sai 0,37 m);
chỉ lộ khi đoạn dài hơn (8,52 m). Ảnh hưởng **mọi** chuỗi MOVE.

### 4.4. Chuỗi SID BUNTA 2G bị xếp sai thứ tự

Dữ liệu KMZ có **hai nhánh cùng tên `CF DN456`** và **hai bản `DN456-HOKIN` trùng nhau**.
Nối theo cách thông thường cho ra chuỗi đi ra 40 km rồi **quay ngược** về 28 km. Sửa:
khử đoạn trùng, tìm chuỗi nối liền mạch dài nhất, **và giữ phép kiểm đơn điệu** — chính
phép kiểm đó đã bắt được lỗi thay vì âm thầm sinh ra đường bay sai.

### 4.5. SID sai (người dùng phát hiện)

Ban đầu dùng **SADIN1G**: rời đất xong **rẽ phải ngay**. Người dùng chỉ ra đây là sai
thực tế. **BUNTA 2G** có điểm đầu nằm **ngay trên tim 35L** (doc 2 089 m, lệch −2 m) rồi
bay thẳng **26 km** mới rẽ.

### 4.6. Ba tiêu chí đo tôi đặt sai (Guide 4.4)

| Tiêu chí | Cách đo sai | Hậu quả | Cách đo đúng |
|---|---|---|---|
| B5 lệch tim 35L | Lọc theo chiều dọc, không giới hạn chiều ngang | Báo **526 m** cho tàu đang lăn trên đường lăn E | |
| B5 (lần 2) | Lọc theo hành lang 100 m | Vẫn báo **97 m** cho tàu đang rẽ vào G6 | |
| B5 (lần 3) | Lọc theo góc di chuyển < 25° | Vẫn báo **360 m** — vì **đường lăn E song song với 35L** | Lọc theo **mốc thời gian từng pha** đọc từ `.scn` → **15,4 m** |
| A8 lệch tim đường lăn | Tính cả đoạn nối bến đỗ | Bến nằm trên sân đỗ, không có tim đường lăn | Loại vùng 200 m quanh bến |
| A12 chạy đà | Lấy mốc "tàu đến bắt đầu chuỗi MOVE" | Muộn hơn mốc thật 107 s → báo **−77 s** | Đo trong mô phỏng (chuyển thành B8) |

**Bài học:** không dùng hình học để đoán pha. Chỉ mốc thời gian mới phân biệt được
"đang chạy trên đường CHC" với "đang lăn trên đường lăn song song bên cạnh".

### 4.7. Tàu bay bằng ở 35 ft suốt 16 NM (người dùng phát hiện)

**Triệu chứng người dùng báo:** *"tàu bay bay theo SID sao không theo mực bay nào"*.

**Đo ra:** tàu rời đất lên 35 ft rồi **ngừng leo hoàn toàn** — bay bằng ở 35 ft ra khỏi
sân bay **16 NM** ở 250 kt.

**Nguyên nhân:** khi đổi từ SADIN1G sang BUNTA 2G (mục 4.5), lấy được hình học đúng
nhưng **mất toàn bộ ràng buộc cao độ**, vì dữ liệu KMZ chỉ có hình học 2D. Không waypoint
SID nào có cao độ → VNAV không có mục tiêu nào để leo.

**Nghiêm trọng hơn cả lỗi:** bộ **19 mục lúc đó vẫn ĐẠT 19/19**, vì không mục nào kiểm
cao độ tàu đi sau khi cất cánh. Đã thêm mục **B9**.

**Cách sửa:** người dùng chỉ định mực bay **FL150** cho cuối SID (2026-12-05). Đặt một
ràng buộc cao độ ở waypoint cuối SID kèm lệnh `ALT`, để tàu leo với tốc độ leo tự nhiên
của BADA thay vì trải đều suốt chặng 70 km. **FL150 không phải giá trị trích AIP** — xem
mục V.

### 4.8. Ngưỡng kiểm chứng đặt quá lỏng thì "đạt" mà vô nghĩa

B9 lần đầu đặt ngưỡng *"leo ít nhất 1 500 ft trong 10 NM"* — một con số tự chọn cho vừa.
Nó báo **ĐẠT** trong khi tàu thực tế bị xoá khỏi mô phỏng ở **9 480 ft**, tức chưa leo
tới FL150 như yêu cầu. Hai nguyên nhân:

- `DEP_KEEP_S` = 420 s không đủ: leo từ 35 ft lên 15 000 ft ở 1 500 ft/ph cần gần 10 phút.
  Nâng lên **780 s**.
- Ngưỡng B9 phải lấy **thẳng từ giá trị FL150 trong file quy tắc**, không đặt số riêng —
  để tiêu chí không thể lệch khỏi yêu cầu.

Đây là lần thứ hai một mục kiểm chứng "đạt" mà che mất sự thật (lần đầu là 4.7). Cả hai
đều do đặt ngưỡng theo **cái đo được** thay vì theo **cái được yêu cầu**.

### 4.9. Một con số đẹp đến từ chính cái lỗi

Trước khi sửa 4.1, mục B4 (*"chỉ một tàu trên 35L"*) **vẫn ĐẠT** — nhưng chỉ vì tàu đến
bị MOVE kéo tắt khỏi đường CHC sau 8 giây. Sửa lỗi xong, sự thật lộ ra là **11 giây hai
tàu cùng trên đường CHC**. Ghi lại để lần sau ai đọc không tưởng con số đó là thật.

---

## V. Các mục CẦN XÁC NHẬN

| Mục | Nội dung |
|---|---|
| **Cao độ SID BUNTA 2G** | Dữ liệu KMZ **chỉ có hình học 2D**, không có cao độ từng điểm. Kịch bản ép **một** ràng buộc: đạt **FL150 khi hết SID** — **giá trị này do người dùng chỉ định ngày 05/12/2026, KHÔNG trích từ AIP**. Profile leo ở giữa do BADA quyết định, không bịa từng điểm. Nếu AIP có ràng buộc thật (kiểu *"cross DN456 at or above X"*) thì **phải số hoá bổ sung và thay giá trị này**; không được coi FL150 là số liệu phương thức. |
| **ILS V 35L** | Dự án mới số hoá **một** chuỗi điểm tiếp cận chót cho 35L, dùng chung cho cả nhãn "ILS U" và "ILS V" (đã ghi trong `vvdn_procedures.py`). Nếu ILS V có hình học khác thì đoạn tiếp cận chót trong kịch bản **không đúng với ILS V**. |
| **Toạ độ chuỗi thoát ly bản 40** | Ghi 4 chữ số thập phân (`16.0489 / 108.2000`), độ phân giải ~11 m, nên tự nó lệch tim đường lăn 23,6 m. Tiêu chí A8 đã loại vùng 120 m quanh hai điểm này. Muốn sạch hơn thì phải thay bằng giá trị đo từ `taxiway_centerlines.geojson` — đánh đổi là lệch khỏi bản tham chiếu. |
| **Nhánh lộ trình D** | Cài đặt đầy đủ nhưng **không kích hoạt** với giãn cách 4 phút, nên chưa được kiểm chứng bằng mô phỏng. |

---

## VI. Giả định và đơn giản hoá có chủ đích

- **Không áp** ma trận phân cách hai đường CHC song song (dự thảo mục 4.2.1) — kịch bản
  chỉ dùng một đường CHC, áp vào là suy diễn sai phạm vi.
- **Không dùng** `compliance_rulesets/VVDN.json` — bộ này đọc nhầm bảng cất cánh-vs-hạ cánh
  thành ma trận hạ cánh-hạ cánh (Guide 4.3).
- Cả hai tàu đi cùng xuất phát từ **bến 26** theo chỉ định của người dùng. Đã đo: hai tàu
  **không bao giờ** cùng ở trong 100 m quanh bến.
- Tàu đi vẫn phải **cắt qua 35R** vì tuyến E → E1 nằm phía đông 35R. Không mâu thuẫn với
  "chỉ dùng 35L để cất hạ cánh".

---

## VII. Cách tái lập

```bash
cd "FTS Server/scenario"
../../.venv/Scripts/python.exe _calib_vvdn_35l_2cap.py      # hiệu chuẩn (hội tụ 2 vòng)
../../.venv/Scripts/python.exe _verify_vvdn_35l_2cap.py --static   # kiểm tra nhanh
../../.venv/Scripts/python.exe _verify_vvdn_35l_2cap.py            # đầy đủ, có mô phỏng
```

| Tệp | Vai trò |
|---|---|
| `vvdn_35l_2cap_rules.json` | Quy tắc, ghi điều khoản nguồn từng giá trị |
| `_gen_vvdn_35l_2cap.py` | Generator, seed cố định; cờ `--hieu-chuan` sinh bản không MOVE |
| `_calib_vvdn_35l_2cap.py` | Hiệu chuẩn bằng mô phỏng thật |
| `_verify_vvdn_35l_2cap.py` | Kiểm chứng độc lập, 19 mục |
| `VVDN-35L-ONLY-2CAP.scn` | Kịch bản (44,8 KB, 4 tàu bay) |
| `VVDN-35L-ONLY-2CAP.calib.json` | Bảng hiệu chuẩn (đo được, không ước lượng) |

---

## VIII. Cập nhật 05/12/2026

- **Nhánh lộ trình D đã được kiểm chứng** bằng biến thể `VVDN-35L-ONLY-2CAP-DROUTE`
  (giãn cách 570 s) — xem `BaoCao_KiemChung_VVDN_35L_2Cap_DRoute.md`. Mục "Nhánh lộ trình D"
  ở phần V của báo cáo này không còn đúng.
- **Tái lập trên máy thứ hai:** generator sinh lại `VVDN-35L-ONLY-2CAP.scn` **giống hệt từng
  byte** (SHA-256 `41042e2a…`); kiểm chứng mô phỏng cho cùng các số đo.
- **Bộ kiểm chứng nay có 22 mục** (thêm B10 — quy tắc đối đầu trên đoạn E đo trên quỹ đạo;
  B11 — đi qua nhau trên hai đường lăn song song, chỉ báo số liệu; B3 giới hạn ở hai tàu
  trên cùng đường lăn). Kết quả bản này: **21/21 ĐẠT + 1 mục số liệu** (B11: không có lần nào).
- **Generator sửa lỗi giãn cách tàu đến bị lệch khi tàu đi đổi sang tuyến D** — không ảnh
  hưởng bản này (mọi tàu đi dùng tuyến E nên phép tính trùng bản cũ, file không đổi byte nào).
