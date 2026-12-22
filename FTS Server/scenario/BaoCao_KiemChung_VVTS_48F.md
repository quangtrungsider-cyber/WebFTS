# Báo cáo kiểm chứng — VVTS-48F-TS426 (21/12/2026)

48 chuyến Tân Sơn Nhất (24 ARR / 24 DEP) theo SID/STAR trong
`Bang_SID_STAR.docx`; luồng đến hội tụ tại **TS426 giãn cách 150 giây**, sau
TS426 thả tự do theo hiệu năng BADA. Decision-support / Non-operational.

Chạy: `IC Kich_ban_TSN-LT_NEW/VVTS-48F-TS426`

## 1. Bộ file

| File | Vai trò |
|---|---|
| `tsn48_nguon_docx.json` | 48 chuyến trích nguyên văn từ file Word |
| `_build_tsn48_chains.py` → `tsn48_chains.json` | Chuỗi waypoint có thứ tự cho 12 PTB |
| `_build_tsn48_rules.py` → `vvts_48f_rules.json` | Loại tàu bay + tham số + lịch mục tiêu |
| `_tsn48_common.py` | Hàm dùng chung (calib + gen); verifier KHÔNG dùng |
| `_calib_vvts48f.py` → `.calib.json` | Đo ETE tới TS426 + tính ngược mốc thả |
| `_gen_vvts48f.py` → `VVTS-48F-TS426.scn` | Sinh kịch bản (19.715 dòng) |
| `_verify_vvts48f.py` → `.kiemchung.csv` | Kiểm chứng độc lập 17 mục + CSV |
| `tsn48_bada_toc_do_cat_canh.json` | Tốc độ cất cánh trích từ file `.OPF` của BADA 3.16 |

## 2. Bốn phát hiện về dữ liệu nguồn (đo được, không phải giả định)

1. **Hình học KMZ vẽ NGƯỢC chiều bay**: chặng tên `A-B` (bay A→B) có toạ độ
   đi từ B về A; mỗi chặng còn có 2 bản (thẳng 2 điểm + cung rẽ ở đầu chặng).
   Bộ dựng nối *thẳng + cung* rồi đảo lại.
2. **SOKAN (KMZ) = SULUK (kịch bản dự án)** — trùng toạ độ trong 3 m. Cả 5
   STAR đều kết thúc tại điểm này rồi nhập tiếp cận chung qua TS426.
3. **PTH 5D không tồn tại trong KMZ** (họ PTH chỉ có 5E/5M/6B) → người dùng
   chốt dùng **PTH 5E** thay thế, gắn `can_xac_nhan` trong rules.
   **ANBOV 5A** trong KMZ chỉ số hoá từ **BITIS** (không có chặng ANBOV–BITIS)
   → điểm thả của STAR này là BITIS, cũng gắn `can_xac_nhan`.
4. **Một phương thức trong KMZ có thể chứa NHIỀU phương án khởi đầu thay thế
   nhau, không phải một chuỗi nối tiếp.** BIXEX 5C có cả `CF TS612`, `CF TS614`
   và `CF TS616`; ELSAS 5A có `CF TS612` + `CF TS614`. Phân biệt được bằng cách
   đo độ lệch vuông góc so với tim kéo dài của đường CHC (lấy từ dataset sân bay
   `runway_centerlines.geojson`): **TS612 lệch tim 25L 0,6 m**, còn **TS614 lệch
   367 m** so với 25L nhưng chỉ **1,1 m** so với 25R — đúng bằng cự ly hai đường
   CHC song song của Tân Sơn Nhất (365 m). Vậy TS612 là của **25L**, TS614 là của
   **25R**. Xem mục 7, phát hiện 6 về hậu quả khi nối nhầm.
   Lưu ý: `CA` **không** phải phương án thay thế mà là một *kiểu chặng* (bay theo
   hướng tới cao độ) — PATMA 5P và SAPEN 5K dùng `CA` + `DF` nối tiếp hợp lệ.

## 3. Hiệu chuẩn (bước 3) — một lượt mô phỏng, 24 chuyến

Từ 21/12 mỗi **chuyến** có một hồ sơ tốc độ tiếp cận riêng (quy định 3.10.2,
mục 6) nên phải hiệu chuẩn theo từng chuyến, không gộp theo cặp (STAR, loại tàu).

| STAR | Số chuyến | ETE tới TS426 | Chạm bánh sau TS426 |
|---|---|---|---|
| PTH 5D (dùng 5E) | 3 | 1.456–1.457 s | 222–229 s |
| ANBOV 5A | 1 | 1.592 s | 226 s |
| NIXIV 5B | 5 | 1.758–1.759 s | 222–229 s |
| SAPEN 5B | 2 | 1.767–1.768 s | 225–227 s |
| DOVIN 5D | 13 | 2.617–2.619 s | 219–229 s |

- **ETE gần như không đổi theo loại tàu bay** (chênh ≤ 2 s trong cùng STAR) —
  đúng bản chất: STAR khống chế tốc độ tại mọi điểm. Khác biệt giữa các loại
  dồn vào pha tiếp cận cuối, thể hiện qua mốc chạm bánh (dải 10 s) và giãn cách
  tại ngưỡng CHC (mục 4).
- **Ghim FLYOVER tại TS426**: trước khi ghim, khúc quặt 30° (SOKAN 279° →
  TS424 249°) làm fly-by cắt góc **367 m**; sau khi ghim còn **1–7 m**.
- Chế độ A: **13 chuyến** thả giữa đường lúc T=0 (ETE > mốc mục tiêu),
  **11 chuyến** thả tại đúng điểm đầu STAR với T_spawn ≥ 0.
- Cửa sổ hiệu chuẩn phải đủ dài để probe **chạm bánh**, không chỉ tới TS426:
  ETE dài nhất 2.619 s + 229 s tiếp cận = 2.848 s. Mốc 2.800 s ban đầu cắt mất
  15/24 chuyến; nay để **3.600 s**.

## 4. Kết quả kiểm chứng — 17/17 mục ĐẠT

| # | Mục | Kết quả |
|---|---|---|
| 1 | Đủ 48 chuyến xuất hiện | 48/48 |
| 2 | **Sai số qua TS426 ≤ ±2 s** | **24/24 chuyến đạt** (hầu hết 0,0 s) |
| 3 | Giãn cách liên tiếp tại TS426 | min 149,0 / max 151,0 s |
| 4 | Bay qua đúng TS426 (FLYOVER) | lệch lớn nhất 72 m |
| 5 | Tàu đến chạm đất | 24/24 |
| 6 | **Giãn cách tại ngưỡng CHC** | **min 140 / TB 150 / max 158 s** |
| 7 | Chuyến đi cất cánh + leo > 3.000 ft | 24/24 |
| 8 | Không tàu kẹt trên không | 0 |
| 13 | **IAS cổng 10 NM / 5 NM theo quy định 3.10.2** | **10 NM: 167–179 kt (TB 171) · 5 NM: 150–157 kt (TB 153)** |
| 14 | **Chuyến đi bám khống chế tốc độ SID khi leo** | 22/24 chuyến có khống chế tăng dần, **IAS tăng 25–93 kt**; không chuyến nào vượt trần quá 15 kt |
| 15 | **Tàu đi kế tiếp đã lăn trước khi tàu trước lineup** | 23/23 cặp đạt, tàu sau đã lăn được **104–105 s** trước mốc lineup |
| 16 | **Không có hai tàu đi cùng lúc trên đường CHC 25L** | 24/24 đo được, khoảng chiếm dụng cách nhau ít nhất **42 s** |
| 17 | **Tàu đi vào 25L không phải chờ tàu đến vượt thềm** | **23/24** tàu vào đường CHC **trước** khi tàu đến cùng cặp vượt thềm |

Mục 13 đo **IAS thật trích từ vết**, không đọc lại lệnh trong kịch bản: cả 24
chuyến nằm trong dải quy định (10 NM 160–180 kt, 5 NM 150–160 kt) và phân tán
tự nhiên theo từng chuyến chứ không dán vào trần dải.

**Mục 6 — đính chính kết luận của bản báo cáo trước.** Bản trước ghi giãn cách
tại ngưỡng CHC là **103–197 s** và diễn giải rằng giãn cách tại điểm hội tụ
*"không bảo toàn tới ngưỡng CHC, biến thiên ±31% do hiệu năng BADA"*.
**Kết luận đó không hợp lệ**: tốc độ của các chuyến khi ấy bị khoá ở giá trị
khởi tạo khác nhau (xem mục 7, phát hiện 1) nên biến thiên đo được phản ánh lỗi
điều khiển tốc độ, không phản ánh hiệu năng tàu bay. Sau khi sửa, giãn cách tại
ngưỡng CHC là **140–158 s quanh giá trị đặt 150 s (±8 s, tức ±5%)**. Kết luận
đúng là ngược lại: **khi tốc độ tiếp cận được điều khiển đúng quy định 3.10.2,
giãn cách 150 s tại TS426 bảo toàn khá tốt tới ngưỡng đường CHC**; phần dôi
±8 s mới là phần do chênh lệch hiệu năng BADA giữa các loại tàu bay.

## 5. Giới hạn / cần xác nhận
- `PTH 5D` → dùng hình học `PTH 5E`; `ANBOV 5A` thả từ `BITIS`.
- **Loại tàu bay là giả định hợp lý theo hãng/đường bay**, không phải dữ liệu
  khai thác thật — cần đối chiếu lịch bay thực tế nếu dùng cho báo cáo chính thức.
- Khống chế alt/speed tại các điểm cung rẽ kế thừa từ điểm có số liệu phía sau
  (`nguon_khong_che: ke_thua_diem_sau`, `can_xac_nhan: true`).

## 6. Bổ sung pha mặt đất — nhân biên đạo TSN-2CAP-25LR cho 24 cặp (21/12)

Theo yêu cầu người dùng, kịch bản 48 chuyến nay **lặp đúng biên đạo của
TSN-2CAP-25LR** cho từng cặp i = 1…24:

| Pha | Diễn biến |
|---|---|
| DEP(i) | Lăn từ **bến 14** → đường N → S1 → dừng chờ **mũi 326°** |
| DK1 | DEP(i) vào đường CHC 25L và dừng chờ **mũi 249°** ngay khi đường CHC trống — **không** chờ tàu đến vượt thềm (sửa 22/12, xem mục 10) |
| DK2 | ARR(i) chạm bánh **+30 s** → DEP(i) chạy đà, bốc tại 1,2 NM, bay SID |
| ARR(i) | Thoát P5 ~50 kt → giảm dần về 0 tại điểm chờ trước 25L |
| DK3 | DEP(i) vượt cuối CHC → ARR(i) **cắt qua 25L** → S8 → V → **bến 80**, xoay **161°**, **DEL sau 10 s** |

Hiệu chuẩn bổ sung (đo thật, không đặt tay):
- **Chạm bánh sau TS426**: **219–229 s** tuỳ chuyến. (Bản báo cáo trước ghi
  116–162 s — số đó đo khi tốc độ tiếp cận còn bị khoá ở 180 kt sát trần; nay
  tàu giảm tốc đúng quy định nên đoạn tiếp cận cuối dài thêm ~100 s.)
- **Chạy đà vượt cuối 25L**: 63 s (thân rộng A333/A359/B77W/B789) · 65 s
  (thân hẹp A320/A321/A21N/B738).
- Bẫy ghi nhận: probe cất cánh **bị engine xoá ngay tại waypoint cuối** trước
  khi kịp ghi mẫu vượt cuối CHC → phải thêm điểm xa 20 NM mới đo được. Bẫy này
  quay lại lần hai ở phía tàu đến — xem mục 7, phát hiện 4.

File kịch bản từ 1.495 → **19.715 dòng** (phần tăng là chuỗi MOVE lăn 0,5 s/lệnh).

### Bốn mục kiểm chứng mặt đất
| # | Mục | Kết quả |
|---|---|---|
| 9 | ARR về bến 80 và biến mất sau ~10 s | 24/24 |
| 10 | DEP lăn ra từ bến 14 | 24/24 |
| 11 | ARR cắt qua 25L chỉ sau khi DEP cùng cặp vượt cuối CHC | 24/24 cặp |
| 12 | Phân cách trên mặt đất ≥ 30 m | **min 164 m** (QTR970–VJC354, t=522 s) |

Mục 12: khoảng cách gần nhất **164 m**, giữa hai chuyến đi liên tiếp lúc t=522 s
(tàu trước đang trên đường CHC, tàu sau đang lăn tới điểm chờ) — vẫn gấp gần 6
lần ngưỡng 30 m. Trước khi dời mốc rời bến (mục 8) con số này là 302 m, vì khi
ấy mặt đất mỗi lúc chỉ có một tàu.

## 7. Sáu phát hiện khi sửa tốc độ tiếp cận và tốc độ chạy đà (21/12)

Người dùng báo hai lỗi: *tốc độ tiếp cận quá cao so với quy định* và *tốc độ
chạy đà chưa đúng BADA*. Truy nguyên ra năm nguyên nhân độc lập, bốn trong số đó
là bẫy của engine chưa có trong `HUONG_DAN_TAO_KICH_BAN.md`; phát hiện thứ sáu
lộ ra khi mục kiểm chứng mới chạy lần đầu.

**1. Lệnh `SPD` khoá quyền quản lý tốc độ của VNAV.** Đây là nguyên nhân nặng
nhất. Khi phát `SPD` cho một tàu **đang bay**, tàu giữ nguyên tốc độ đó và bỏ
qua mọi khống chế tốc độ trên lộ trình. Chứng minh bằng thí nghiệm cách ly trên
cùng một lộ trình: **có `SPD` → qua điểm khống chế 172 kt ở 240 kt; bỏ `SPD` →
184 kt** (VNAV lại nhận quyền). Nhưng mặt khác, tàu **đứng yên 0 kt lại bắt buộc
cần `SPD`** mới lăn bánh — thí nghiệm bỏ `SPD` thì tàu không nhúc nhích. Quy tắc
rút ra: **phát `SPD` cho tàu mặt đất, tuyệt đối không phát cho tàu đang bay** —
tốc độ ban đầu của tàu bay đặt qua tham số của `CRE`.

**2. Thiếu alias `SOKAN` = `SULUK` trong bộ dựng chuỗi.** Hai tên trỏ cùng một
điểm (lệch 3 m) nhưng mã chỉ tra theo tên nên không khớp. Hệ quả: cả đoạn từ
25,8 NM đến 14,5 NM **không có khống chế alt/spd nào**, engine tăng tốc tới VMO
đúng như bẫy 4.3 của guide, lao qua cổng 10 NM ở **290 kt**.

**3. Tốc độ chạy đà đặt tay, lệch tới 41 kt so với BADA.** Trước đó dùng hai giá
trị tròn 160 kt (thân hẹp) / 180 kt (thân rộng). Trích `Vstall(TO)` từ file
`.OPF` của BADA 3.16 rồi áp lịch tốc độ cất cánh jet `1,2 × Vstall(TO) + 5 kt`:

| Loại | Vstall(TO) | BADA | Đặt tay cũ | Lệch |
|---|---|---|---|---|
| A320 | 112,1 | 140 | 160 | +20 |
| A321 | 118,0 | 147 | 160 | +13 |
| A21N | 121,5 | 151 | 160 | +9 |
| A333 | 112,0 | **139** | 180 | **+41** |
| A359 | 116,3 | 145 | 180 | +35 |
| B738 | 117,0 | 145 | 160 | +15 |
| B77W | 139,0 | 172 | 180 | +8 |
| B789 | 121,0 | 150 | 180 | +30 |
| B78X | 135,0 | **167** | 160 | **−7** |

B78X giải thích luôn một hiện tượng quan sát được trước đó: ở 160 kt tàu không
bốc được (thiếu 7 kt), còn A333 thì 180 kt là thừa 41 kt.

**4. Tàu bị xoá tại waypoint cuối, hụt mốc chạm bánh đúng vài feet.** Lộ trình
tiếp cận kết thúc tại TSTD (điểm chạm bánh, alt 0). 6/24 chuyến bị engine xoá
ngay tại TSTD khi **còn 20–24 ft**, hụt ngưỡng đo `< 20 ft`, nên hiệu chuẩn
không bắt được mốc chạm bánh → mất toàn bộ pha lăn. Thêm 2 chuyến nữa có mốc
nhưng vết kết thúc **đúng 1 giây trước** lệnh `DELRTE` bàn giao. Khắc phục bằng
cách nối thêm điểm chạy xả **TSRO** trên tim đường CHC, 1.600 m sau TSTD — không
phải mốc khai thác, chỉ để tàu sống đủ lâu mà tiếp đất thật. Trong kịch bản
chính thức, `DELRTE` phát ngay tại mốc chạm bánh nên tàu không bao giờ bay tới
điểm này.

**5. Cùng khoá `SPD` đó kéo dài sang pha leo của tàu cất cánh.** Phát hiện khi
soi lại IAS leo sau khi đã sửa xong bốn lỗi trên. Tàu đi *bắt buộc* cần `SPD`
để rời vị trí 0 kt, nhưng khoá vẫn còn sau khi rời đất nên tàu **không bám khống
chế tốc độ của SID** mà bị bộ giới hạn hiệu năng BADA đẩy lên đúng **tốc độ tối
thiểu sạch cánh** rồi giữ phẳng ở đó:

| Loại | IAS đo được 3.000 → 10.000 ft | SID khống chế |
|---|---|---|
| A320 | 183 kt (phẳng) | 210 → 230 kt |
| A333 | 174 kt (phẳng) | — |
| A21N | 202 kt (phẳng) | — |
| B77W | 229–231 kt | — |

Rất khó nhận ra vì con số **không bằng** giá trị `SPD` đã phát (140 kt), dễ
tưởng `VNAV` vẫn đang làm việc. Dấu hiệu đúng là **IAS phẳng lì theo độ cao và
khác nhau theo loại tàu** — đó là `vmin` của BADA, không phải tốc độ kịch bản.
Khắc phục: phát lại `VNAV <acid> ON` **20 s sau `SPD`** (lúc tàu đã lăn) để trả
quyền cho VNAV. Thí nghiệm cách ly trên cùng một SID: **trước 183 kt tại mọi độ
cao; sau 201 kt tại 3.000 ft và 230 kt tại 6.000 ft** — khớp đúng khống chế
Q704 (6.000 ft / 230 kt). Kịch bản TSN-2CAP-25LR dính cùng lỗi, đã vá chung và
chạy lại đủ **20/20 mục ĐẠT**. Thêm **mục kiểm chứng 14** đọc lại khống chế
tốc độ từ chính file `.scn` rồi đối chiếu với IAS đo được, để lỗi này không
tái diễn âm thầm. Sau khi vá, IAS tăng **25–93 kt** dọc chặng leo (trước là
0 kt — phẳng lì).

> **Hai lần sửa tiêu chí của chính mục 14** (đúng bẫy 4.4 của guide: nghi tiêu
> chí trước, nhưng phải chứng minh bằng số liệu).
> *Lần 1* — dóng khống chế theo **độ cao**: sai, vì một độ cao ứng với nhiều
> waypoint (SID có điểm 4.000 ft nằm *sau* điểm 6.000 ft). Đổi sang dóng theo
> **vị trí waypoint**.
> *Lần 2* — đòi "IAS phải tăng dọc chặng leo" cho mọi chuyến: sai với **SAPEN
> 5K**, vì SID này khống chế **220 kt ở mọi điểm** nên IAS phẳng mới là đúng.
> Chỉ xét điều kiện này khi chính khống chế có tăng (≥ 20 kt).
> Cùng lúc đó, QTR970 (B77W) đo được **231 kt tại các điểm khống chế 220 kt**.
> Em đã nghi là **sàn tốc độ hiệu năng** và **thử bác bỏ trước**: ép `SPD 200`
> ở chế độ **bay bằng** tại 8.000 ft thì B77W giữ đúng 200 kt → giả thuyết
> *"B77W không bay nổi dưới 231 kt"* **bị bác bỏ**. Thử lại ở chế độ **đang
> leo**: B77W vẫn bay **231 kt** dù bị ép 200, còn A321 tuân đúng 200 kt. Vết
> QTR970 xác nhận: **231 kt suốt đoạn leo 3.000 → 8.000 ft, rồi về đúng 220 kt
> ngay khi bay bằng**. Kết luận đúng: đó là **sàn tốc độ khi LEO** của B77W
> trong BADA (không phải sàn khi bay bằng) — giới hạn vật lý, không phải lỗi
> kịch bản. 5 chuyến vượt khống chế, nhiều nhất 11 kt, đều do nguyên nhân này.

**6. Đường bay đi của 4/24 chuyến nối nhầm cả ba phương án khởi đầu thành một
chuỗi.** Phát hiện ngay khi mục kiểm chứng 14 chạy lần đầu: nó báo waypoint
`Q718` khống chế **4.000 ft** lại nằm **sau** `Q717` ở **16.212 ft**. Soi ngược
lên hình học mới thấy chuỗi `BIXEX 5C` bay hết `CF TS612` sang `CF TS614` rồi
`CF TS616`, sau đó vòng ~60 NM xuống tây nam (tới 106,08°E) rồi quay lại qua
sân bay để đi tiếp về đông — và độ cao **tụt từ 21.350 ft tại TS634 xuống 4.000
ft tại TS626**, bất khả thi với một đường bay đi.

Nguyên nhân: `xep_thu_tu()` coi mọi chặng `CF`/`DF` là phần mở đầu **nối tiếp**
nhau, trong khi chúng là **phương án thay thế** theo đường CHC (phát hiện 4 ở
mục 2). Khắc phục: giữ đúng một phương án — phương án có điểm cuối nằm trên tim
kéo dài của đường CHC cất cánh (25L). Kết quả: BIXEX 5C từ 27 còn **16 điểm**,
PTH 5C 26 → 15, ELSAS 5A 17 → 16; cả **7/7 SID nay đều có hình thái leo đơn
điệu**:

| SID | Chuyến | Độ cao đầu → cuối | Dài |
|---|---|---|---|
| PATMA 5P | 15 | 11.000 → 29.000 ft | 139,9 NM |
| BIXEX 5C | 2 | 3.000 → 29.000 ft | 127,7 NM |
| PTH 5C | 1 | 3.000 → 13.500 ft | 102,1 NM |
| ELSAS 5A | 1 | 3.000 → 13.500 ft | 81,5 NM |
| NIXIV 5A | 2 | 4.000 → 20.000 ft | 88,7 NM |
| BACHU 5A | 1 | 4.000 → 9.000 ft | 20,8 NM |
| SAPEN 5K | 2 | 8.000 → 8.000 ft | 37,8 NM |

Năm STAR và bốn SID còn lại **không đổi một byte nào**, nên hiệu chuẩn tàu đến
vẫn hợp lệ (không phải chạy lại 70 phút).

> **Còn một điểm cần xác nhận với đơn vị thiết kế.** Với BIXEX 5C và PTH 5C, sau
> khi loại nhánh 25R vẫn còn **hai** phương án cùng nằm trên tim 25L: `CF TS612`
> (3,8 NM, lệch tim 0,6 m) và `CF TS616` (6,3 NM, lệch 27 m). Em giữ `CF TS612`
> vì chỉ nhánh này cho hình thái độ cao nối đơn điệu với phần chung, và đã ghi
> `can_xac_nhan: true` kèm lý do trong `tsn48_chains.json`. **Đây là suy diễn từ
> hình học, không phải dữ liệu công bố** — cần đối chiếu sơ đồ gốc BIXEX 5C /
> PTH 5C để chốt.

**Bài học phương pháp:** cả sáu lỗi đều **vô hình với kiểm tra tĩnh** — kịch bản
ghi đúng khống chế 172 kt, lịch bay đúng, nhưng tàu bay 290 kt. Chỉ có đo IAS
thật từ vết (mục 13) mới lộ ra. Lần đầu mục 13 cho hai cổng trùng số y hệt nhau,
dễ tưởng lỗi đo — soi vết 1 Hz thì đúng là lỗi thật.

## 8. Thời điểm rời bến của chuyến đi (21/12, người dùng phát hiện)

Người dùng quan sát trên bản đồ: *"tàu bay đã lineup lên đường CHC rồi mà tàu
sau chưa xuất hiện"*, và hỏi lại nhịp 2,5 phút có đúng không.

**Nhịp thì đúng.** Đo lại: giãn cách chạy đà giữa hai chuyến đi liên tiếp
**140–158 s, trung bình 150,1 s**; nhịp xuất hiện tại bến 149–153 s.

**Nhưng quan sát cũng đúng, và nó chỉ ra một điểm chưa thực tế.** Một chuyến đi
mất **162 giây** từ lúc hiện ở bến 14 tới lúc chạy đà (lăn 127,5 s + chờ/lên
đường CHC 34,5 s) — **dài hơn nhịp 150 s**. Mốc rời bến khi ấy đặt theo công
thức *"tới điểm chờ đúng lúc được phép vào đường CHC"*, tức tàu **không chờ giây
nào** tại S1. Hệ quả đo được: tàu sau chỉ hiện ra **sau** mốc lineup của tàu
trước **2,5–6,5 giây**, nên mặt đất lúc nào cũng chỉ có một tàu.

Theo quyết định của người dùng, nay **tàu sau rời bến ngay khi tàu trước đã lên
đường CHC** (cộng lề 10 s để không có hai tàu cùng ở vị trí dừng chờ — đường lăn
chưa mô hình hoá hàng chờ nhiều vị trí). Đây là mức sớm tối đa mà vẫn chỉ cần
một vị trí dừng chờ.

| | Trước | Sau |
|---|---|---|
| Tàu sau rời bến | **sau** mốc lineup 2,5–6,5 s | **trước** mốc lineup 99–117 s |
| Chờ tại điểm chờ S1 | ~0 s | 99–117 s (chuyến đầu 0,5 s) |
| Nhịp chạy đà | 145–157 s (TB 150,1) | 140–158 s (TB 150,1) — **không đổi** |
| Số tàu trên mặt đất | 1 | 1 đang lăn/chờ + 1 trên đường CHC |

Thêm **mục kiểm chứng 15**: đo mốc lineup từ vết (mẫu đầu tiên nằm trong 60 m
quanh đầu đường CHC 25L) rồi đòi tàu đi kế tiếp phải đã xuất hiện trước đó.
Kết quả đo thật: **23/23 cặp đạt, tàu sau đã lăn được 105 giây** trước mốc
lineup của tàu trước.

Kịch bản TSN-2CAP-25LR **không** dính lỗi này: DEP2 hiện lúc 150 s và đã lăn
khoảng 95 giây trước khi DEP1 lineup.

## 9. Dùng làm kịch bản đối chứng S0 và bộ KPI (22/12)

Theo yêu cầu, kịch bản 48 lần chuyến này được dùng làm **kịch bản mô phỏng đối
chứng S0** trong báo cáo Tổng giám đốc (bản v7). Bộ tính KPI `_kpi_vvts48f.py`
đọc vết 1 Hz của lượt kiểm chứng và tính 5 nhóm chỉ số theo KPA của ICAO
Doc 9883 / EUROCONTROL PRU → `VVTS-48F-TS426.kpi.json`.

| Nhóm | Chỉ số | Kết quả |
|---|---|---|
| Năng lực | Lưu lượng giờ cao điểm | **48 lượt/giờ** (24 đến + 24 đi) — thực tế 24/02/2026 đỉnh 49 |
| | Giãn cách ngưỡng CHC 25R / chạy đà 25L | 140–158 s (TB 150,1) |
| An toàn | Phân cách tối thiểu trên không | **2,04 NM** — dưới mức tối thiểu giám sát 3 NM |
| | Số cặp dưới 3 NM | **3 cặp/giờ, đều tại cùng một điểm** |
| | Nhiễu động chặng cuối (Doc 4444 8.7.3.4) | 23/23 cặp đạt, cự ly 5,94–6,58 NM |
| | Phân cách mặt đất | 164 m |
| Tuân thủ | IAS cổng 10 NM / 5 NM | 167–179 / 150–157 kt — đúng 3.10.2 |
| | Sai số & lệch vị trí qua TS426 | 0–1 s · 1–72 m |
| Mặt đất | ROT 25R | 44–53 s (TB 49,7) — thực tế qua P5: 66 s |
| | Lăn vào bến / lăn ra / chờ tại điểm chờ | 169–178 s · 127 s · 21–137 s |

> Nhóm **hiệu quả bay** (cự ly bay thực 116–210,5 NM, dài hơn đường thẳng
> 39–308%) vẫn được tính và lưu trong `VVTS-48F-TS426.kpi.json` nhưng **không
> đưa vào bảng KPI của báo cáo TGĐ** theo chỉ đạo của người dùng (22/12): phần
> dài hơn đường thẳng là đặc tính thiết kế của STAR dạng trombone / Point Merge,
> rất dễ bị đọc nhầm thành chỉ số hiệu năng của phương án.

### Phát hiện 7 — điểm giao cắt có hệ thống giữa hai luồng tàu bay đến

Chỉ số an toàn lộ ra kết quả đáng giá nhất của cả bộ kịch bản. Khi tàu bay bay
**đúng phương thức công bố, không can thiệp dẫn dắt radar** (đúng định nghĩa của
S0), có **3 cặp tàu bay trong một giờ** phân cách dưới mức tối thiểu giám sát
3 NM, nhỏ nhất còn **2,04 NM với chênh cao gần như bằng không**.

Điều khiến đây là phát hiện chứ không phải sự cố: **cả 3 cặp xảy ra tại đúng một
điểm** (≈ 10,6176°N / 107,1423°E, 5.995 ft) và **với cùng một cự ly 2,04 NM** —
tức là đặc điểm hình học, không phải trùng hợp. Đó là nơi luồng đến phía đông
(**DOVIN 5D**, chặng TS436 → TS434, khống chế 6.000 → 5.000 ft) cắt qua luồng
phía nam/tây (**NIXIV 5B / SAPEN 5B**, chặng TS488 → TS458, khống chế
6.500 → 6.000 ft). Hai chặng này chạy gần như ngược chiều nhau.

> **Giới hạn phải nói rõ:** bộ KMZ phương thức **không kèm loại khống chế độ cao**
> (bằng / từ trở lên / từ trở xuống) cho các chặng STAR — mọi trị số đều lấy từ
> kịch bản cũ của dự án dưới dạng **một giá trị đơn**. Vì vậy chưa thể khẳng định
> hai luồng thực sự cùng mực bay theo thiết kế công bố. Cần đơn vị thiết kế xác
> nhận; đã ghi vào Mục IV nhóm C của báo cáo TGĐ.

### Phát hiện 8 — khống chế độ cao bị nhiễm giữa các phương thức dùng chung điểm

Khống chế alt/spd tra theo **tên** waypoint, nên một điểm thuộc nhiều phương thức
sẽ lấy nhầm trị số của phương thức kia. Đo được: **SAPEN** vừa là điểm *ra* của
SID SAPEN 5K (dừng 8.000 ft) vừa là điểm *vào* của STAR SAPEN 5B. Chuỗi STAR
nhận 8.000 ft trong khi điểm kế tiếp TS498 là FL150 → **tàu bay ĐẾN phải leo
6.500 ft** (vết đo được: tạo ở 8.000 ft, leo tới 14.558 ft) trước khi hạ xuống.

Phép kiểm rẻ tiền phát hiện ra: **độ cao dọc STAR phải đơn điệu không tăng, dọc
SID phải đơn điệu không giảm**. Bộ dựng chuỗi nay tự loại trị số phá vỡ tính đơn
điệu, kế thừa điểm kế tiếp và gắn `can_xac_nhan: true` kèm lý do. Sau khi vá, cả
**12/12 phương thức đều đơn điệu**.

Hai phát hiện này cùng một gốc với phát hiện 6 (mục 7): **bộ dữ liệu phương thức
thiếu ngữ cảnh** — thiếu thuộc tính đường CHC cho các phương án khởi đầu, thiếu
loại khống chế độ cao, và khống chế phải tra theo tên thay vì theo phương thức.
Đã kiến nghị bổ sung trong báo cáo TGĐ.

## 10. Đính chính điều kiện DK1 (22/12, người dùng định chính đặc tả)

Người dùng tự rà lại và phát hiện **đặc tả ban đầu do chính mình đưa ra là sai**:

> *"Sau khi tàu bay hạ cánh thứ 1 vượt qua đầu thềm đường CHC 25R thì tàu bay cất
> cánh thứ 1 được phép lăn đến điểm 10.823362, 106.668623 và dừng chờ tại điểm
> đầu đường CHC 25L, hướng mũi 249°."*

Lý do sai: **25L và 25R là hai đường CHC riêng biệt** (tim cách 365 m). Tàu bay
vào đường CHC 25L và dừng chờ tại đầu 25L **không xung đột** với tàu bay đang hạ
cánh trên 25R, nên không có cơ sở khai thác nào buộc nó phải chờ tàu đến vượt
thềm. Ràng buộc phụ thuộc giữa hai đường CHC là về **tiếp cận song song**, không
phải về việc vào vị trí chờ.

**Ràng buộc thật sự bắt buộc** là một đường CHC không thể có hai tàu cùng lúc.
Vì vậy DK1 nay đổi thành: *DEP(i) vào đường CHC 25L và dừng chờ mũi 249° ngay khi
tới điểm chờ, chỉ phải đợi nếu **tàu cất cánh trước** chưa vượt cuối đường CHC*
(lề an toàn 10 giây).

| | Trước (đặc tả sai) | Sau |
|---|---|---|
| Điều kiện vào 25L | ARR cùng cặp vượt thềm 25R | Đường CHC 25L trống (tàu DI trước đã vượt cuối) |
| Vào 25L so với mốc ARR vượt thềm | luôn **sau** | **trước 10–12 s** (từ cặp thứ 2 trở đi) |
| Chờ tại điểm chờ S1 | 99–117 s | 0–117 s (đo trên vết: 21–137 s) |
| Nhịp chạy đà | TB 150,1 s | TB 150,1 s — **không đổi** |

Mốc rời bến muộn nhất cũng phải tính lại: trước đây suy từ thời điểm ARR vượt
thềm, nay suy ngược từ mốc chạy đà của DK2 (chạm bánh + 30 giây) trừ đi thời gian
lăn ra và thời gian vào đường CHC.

Hai mục kiểm chứng mới:
- **Mục 16** — không có hai tàu đi cùng lúc trên đường CHC 25L (ràng buộc thay
  thế cho DK1 cũ): đo khoảng chiếm dụng 25L của từng tàu từ vết.
- **Mục 17** — chặn lỗi tái diễn: đếm số tàu đi vào 25L **trước** khi tàu đến
  cùng cặp vượt thềm. Nếu ràng buộc cũ còn tồn tại thì con số này bằng 0.

> **Kịch bản TSN-2CAP-25LR dính cùng đặc tả sai này** (`_gen_tsn_2cap_25lr.py`
> dòng 210: `t_dk1 = max(ab["t_thr"], t_het)`) vì bộ 48 chuyến nhân ra từ nó.
> Chưa sửa — chờ người dùng quyết định, vì kịch bản đó đã có báo cáo kiểm chứng
> 20/20 riêng và có thể đã được dùng để trình bày.
