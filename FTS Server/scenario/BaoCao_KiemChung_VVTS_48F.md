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
| `_gen_vvts48f.py` → `VVTS-48F-TS426.scn` | Sinh kịch bản (17.176 dòng) |
| `_verify_vvts48f.py` → `.kiemchung.csv` | Kiểm chứng độc lập 13 mục + CSV |
| `tsn48_bada_toc_do_cat_canh.json` | Tốc độ cất cánh trích từ file `.OPF` của BADA 3.16 |

## 2. Ba phát hiện về dữ liệu nguồn (đo được, không phải giả định)

1. **Hình học KMZ vẽ NGƯỢC chiều bay**: chặng tên `A-B` (bay A→B) có toạ độ
   đi từ B về A; mỗi chặng còn có 2 bản (thẳng 2 điểm + cung rẽ ở đầu chặng).
   Bộ dựng nối *thẳng + cung* rồi đảo lại.
2. **SOKAN (KMZ) = SULUK (kịch bản dự án)** — trùng toạ độ trong 3 m. Cả 5
   STAR đều kết thúc tại điểm này rồi nhập tiếp cận chung qua TS426.
3. **PTH 5D không tồn tại trong KMZ** (họ PTH chỉ có 5E/5M/6B) → người dùng
   chốt dùng **PTH 5E** thay thế, gắn `can_xac_nhan` trong rules.
   **ANBOV 5A** trong KMZ chỉ số hoá từ **BITIS** (không có chặng ANBOV–BITIS)
   → điểm thả của STAR này là BITIS, cũng gắn `can_xac_nhan`.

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

## 4. Kết quả kiểm chứng — 13/13 mục ĐẠT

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
| DK1 | ARR(i) vượt thềm 25R → DEP(i) vào đường CHC, mũi **249°** |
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

File kịch bản từ 1.495 → **19.748 dòng** (phần tăng là chuỗi MOVE lăn 0,5 s/lệnh).

### Kết quả: 12/12 mục ĐẠT (thêm 4 mục mặt đất)
| # | Mục | Kết quả |
|---|---|---|
| 9 | ARR về bến 80 và biến mất sau ~10 s | 24/24 |
| 10 | DEP lăn ra từ bến 14 | 24/24 |
| 11 | ARR cắt qua 25L chỉ sau khi DEP cùng cặp vượt cuối CHC | 24/24 cặp |
| 12 | Phân cách trên mặt đất ≥ 30 m | **min 302 m** (VJC226–RBA382) |

Mục 12 đáng chú ý: dù 48 tàu dùng chung hai tuyến lăn, khoảng cách gần nhất
vẫn **302 m** — nhịp 150 s đủ rộng để không có hai tàu cùng lúc trên một tuyến.

## 7. Bốn phát hiện khi sửa tốc độ tiếp cận và tốc độ chạy đà (21/12)

Người dùng báo hai lỗi: *tốc độ tiếp cận quá cao so với quy định* và *tốc độ
chạy đà chưa đúng BADA*. Truy nguyên ra bốn nguyên nhân độc lập, ba trong số đó
là bẫy của engine chưa có trong `HUONG_DAN_TAO_KICH_BAN.md`.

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

**Bài học phương pháp:** cả bốn lỗi đều **vô hình với kiểm tra tĩnh** — kịch bản
ghi đúng khống chế 172 kt, lịch bay đúng, nhưng tàu bay 290 kt. Chỉ có đo IAS
thật từ vết (mục 13) mới lộ ra. Lần đầu mục 13 cho hai cổng trùng số y hệt nhau,
dễ tưởng lỗi đo — soi vết 1 Hz thì đúng là lỗi thật.
