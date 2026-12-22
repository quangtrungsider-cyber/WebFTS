# Báo cáo kiểm chứng — TSN-2CAP-25LR (17/12/2026)

2 cặp cất/hạ TSN: hạ ILS 25R từ TS426 (giãn 150 s), cất 25L (B78X/PATMA 5P,
A321/NIXIV 5A) với 4 huấn lệnh điều kiện DK1–DK4 và tuyến lăn người dùng vẽ
(Stand 14 →N→S1→25L; thoát P5→S8→V→Stand 80). Đặc tả nguyên văn:
`tsn_2cap_25lr_spec.md`. Decision-support / Non-operational.

## Phương pháp
- Điều kiện sự kiện quy về **lịch hẹn giờ tuyệt đối sau hiệu chuẩn**
  (`_calib`: THR 209,5 s; chạm đất 214 s @140 kt; chạy đà vượt cuối CHC
  B78X 61 s / A321 63 s) — né bẫy ATDIST/DELAY (guide 4.1).
- Lăn bằng **MOVE nhịp 2 s, tốc độ luôn 0.0** (BlueSky hiểu nhầm đơn vị khi
  MOVE có tốc độ ≠ 0 — đã tái xác nhận: bay tự do ~1.050 kt trong 2 s).
- B78X cần **SPD 180 kt** mới xoay đầu (160 kt → lăn mãi 0 ft).

## Kết quả: 14/14 mục ĐẠT (verifier độc lập, đo từ vết 1 Hz)
C1 giãn cách TS426 đúng 150,0 s · DK1 lên CHC sau vượt thềm (222≥210;
372≥360) · DK2 chạy đà sau đuôi-qua-P5 +30 s (đệm đo được 45,1 s cả 2 cặp)
· DK3 cắt qua 25L sau vượt-cuối-CHC (442≥430; 594≥582) · C5 phân cách DEP
min 145 m ≥ 30 m · C8 wake B78X→A321 150 s ≥ 120 s · C7 ARR về đúng bến 80
(lệch 0 m) + DEP leo 13.294/6.884 ft · C6 không giật vị trí (cửa sổ 4 s).

## Bẫy mới ghi nhận
1. MOVE tốc độ ≠0 → vọt ~540 m/s một chu kỳ (đúng ghi chú bộ VVDN_2A2D).
2. HEAVY không bốc nếu SPD cất cánh đặt đúng 160 kt.
3. Tiêu chí teleport phải đo cửa sổ ≥2 chu kỳ pin (140 kt lăn thật = 140
   m/mẫu xen kẽ 0 — không phải lỗi).

Chạy: `IC TSN-2CAP-25LR` (toàn cảnh ~13 phút, ARR2 về bến t=767 s).

## Cập nhật 18/12/2026 — nhịp MOVE 0,5 s (yêu cầu người dùng)
Nhịp 2 s hiển thị giật từng nấc (bước ghim 15 m khi lăn, 140 m lúc xả đà).
Hạ `nhip_move_s` 2,0 → **0,5 s** (bước ~2–4 m, mượt như bộ VVDN); file từ 608
→ 2.152 dòng; toàn bộ mốc DK1–DK4 giữ nguyên bản chất, kiểm chứng lại
**14/14 mục ĐẠT** (DEP1 lên CHC 210,0 s ≥ THR 209,5; roll 367,5 = đuôi+30 s;
wake 150 s; ARR về bến 80 lúc 602/754 s).

## Cập nhật 18/12/2026 (lần 2) — DK2 mới + bốc 1,2 NM + vào bến 80
Theo người dùng: **DK2 = càng chính chạm 25R + 30 s → chạy đà** (lệnh phát
đúng 244,0/394,0 s = chạm + 30; verifier đo ngưỡng v>39 kt nên hiển thị
255/405 s); **nhấc bánh mũi ~1,2 NM** (2.222 m) từ ngưỡng 25L cho cả hai loại
(gia tốc BADA tự tính — B78X vượt cuối CHC 65,5 s, leo 16.578 ft); lăn lên
CHC 15 kt; cắt-qua chỉ khi tàu hạ đã về P5_cho; **vào bến 80 xoay mũi 161°
và DEL sau 10 s** (biến mất tại t=542/692). Kiểm chứng lại **14/14 ĐẠT**.

## Cập nhật 18/12/2026 (lần 3) — SID công bố + tốc độ lăn hiển thị: 16/16 ĐẠT
1. **Vá engine `traffic.move()`** ("hố Mach"): tốc độ 0,1–2 m/s ở mặt đất bị
   `vcasormach` hiểu thành số Mach (3 kt → Mach 1,6 ≈ 540 m/s — đo được, trùng
   ghi chú bộ VVDN). Nay MOVE mang **tốc độ thật** → nhãn hiện tốc độ lăn
   (C9: 4/4 tàu, ≥80% mẫu). Lăn thẳng 20 kt.
2. **PATMA 5P dựng theo hình học CÔNG BỐ** (người dùng chỉ đúng): chặng CA
   giữ trục **11,6 NM** + cung rẽ 65 điểm (mẫu 12) → TS638; điểm bốc + cuối
   CHC + CA-end đều FLYOVER. C10 xác nhận DEP1 giữ trục ≥8,5 NM mới rẽ.
3. **Bẫy đo mới (4.4)**: trục đầu→cuối 25L theo toạ độ người dùng có bearing
   252° — lệch ~3° so với track CA 249° công bố → XTK tích luỹ 300 m ở 5,7 NM
   dù tàu bay thẳng. C10 phải đo theo **trục chặng đầu SID công bố**
   (`can_xac_nhan`: đề nghị rà lại cặp toạ độ đầu/cuối 25L).

## Cập nhật 21/12/2026 (lần 2) — 19/19 ĐẠT
1. **Tốc độ tiếp cận biến thiên trong dải 3.10.2** (người dùng): ARR1
   178/164/156/140 kt — ARR2 168/160/152/137 kt tại 10NM/6NM/5NM/thềm;
   hiệu chuẩn mốc chạm RIÊNG từng profile (218,5 s vs 226,0 s sau CRE).
2. **cuoi_25L sửa về tim CHC dataset** (toạ độ cũ lệch tim 186 m → trục hoá
   252°; trục mới = 249,0° khớp track CA công bố — hết "lệch SID").
3. **Vacate theo yêu cầu mới**: 50 kt trước điểm vacate, từ 20 m trước P5_a
   giảm DẦN liên tục (~0,75 m/s²) về 0 kt tại P5_cho; C13 đo tính đơn điệu.
4. Ảnh người dùng gửi: tàu khoanh là DEP1/PATMA 5P — vệt PATMA chưa tick
   trong Procedures Manager nên trông "lệch" so với vệt ELSAS/NIXIV đang vẽ.

## Cập nhật 21/12/2026 (lần 3) — 20/20 ĐẠT
Người dùng phát hiện ARR2 (~00:07:55) và ARR1 "quay ngoắt mũi ~1 giây" khi
rời điểm chờ P5. Đo được: `sau_cat_a` cách `P5_cho` **0,7 m và lệch về phía
sau** → đoạn đầu chuỗi cắt qua mang hướng **18°**, ngược **154°** so với
hướng đỗ 172° (hướng đúng phải là 157° về S8). Vá tổng quát: `chuoi_move()`
lọc mọi điểm cách điểm trước <3 m (bảo vệ mọi tuyến, không chỉ chỗ này);
thêm mục kiểm **C14** đo hướng mũi từ vết — cấm đổi >90°/giây khi ở mặt đất
(các lần ghim hướng có chủ đích chỉ lệch 15–34°).

## Cập nhật 21/12/2026 (lần 4) — 20/20 ĐẠT
Lỗi phát hiện khi làm bộ VVTS-48F, kịch bản này dính y hệt: **lệnh `SPD` cần
thiết để tàu 0 kt lăn bánh lại đặt `swvnavspd = False`** (`autopilot.selspdcmd`),
nên sau khi rời đất `VNAV` không còn quyền quản lý tốc độ — tàu **không bám
khống chế tốc độ của SID** mà bị bộ giới hạn hiệu năng BADA giữ ở **tốc độ tối
thiểu sạch cánh** (đo được A320 183 kt phẳng lì từ 3.000 ft tới 10.000 ft trong
khi SID khống chế 210–230 kt).

Khó nhận ra vì con số đo được **không bằng** giá trị `SPD` đã phát (140 kt), rất
dễ tưởng `VNAV` vẫn đang làm việc. Dấu hiệu đúng: **IAS phẳng theo độ cao và
khác nhau theo loại tàu** — đó là `vmin` của BADA.

Vá: phát lại `VNAV <acid> ON` **20 s sau `SPD`** để trả quyền cho VNAV. Thí
nghiệm cách ly trên cùng một SID: trước 183 kt ở mọi độ cao; sau **201 kt tại
3.000 ft và 230 kt tại 6.000 ft**, khớp đúng khống chế. Sinh lại kịch bản và
chạy lại toàn bộ: **20/20 mục ĐẠT**, không mục nào thoái lui.
Chi tiết: `BaoCao_KiemChung_VVTS_48F.md` mục 7.

## Cập nhật 22/12/2026 (lần 5) — 21/21 ĐẠT: đính chính DK1
Người dùng định chính **đặc tả do chính mình đưa ra trước đó**: *"Sau khi tàu bay
hạ cánh thứ 1 vượt qua đầu thềm đường CHC 25R thì tàu bay cất cánh thứ 1 được
phép lăn đến điểm 10.823362, 106.668623 và dừng chờ…"* — điều kiện này **sai**.

**25L và 25R là hai đường CHC riêng biệt** (tim cách 365 m). Tàu bay vào 25L và
dừng chờ tại đầu 25L **không xung đột** với tàu đang hạ cánh trên 25R; sự phụ
thuộc giữa hai đường CHC là về **tiếp cận song song**, không phải về việc vào vị
trí chờ. Không có cơ sở khai thác nào buộc tàu đi phải chờ tàu đến vượt thềm.

**Ràng buộc thật sự bắt buộc** là một đường CHC không thể có hai tàu cùng lúc.
DK1 nay: *DEP vào đường CHC 25L và dừng chờ mũi 249° ngay khi tới điểm chờ, chỉ
đợi nếu tàu cất cánh trước chưa vượt cuối đường CHC* (lề 10 giây).

| | Trước | Sau |
|---|---|---|
| DEP1 rời điểm chờ | 223 s (sau mốc ARR1 vượt thềm 214 s) | **137 s** — trước 77 s |
| DEP2 rời điểm chờ | 381 s (sau mốc ARR2 vượt thềm 371 s) | **330 s** — trước 41 s |
| Chạy đà DEP1 / DEP2 | 259 / 417 s | 259 / 417 s — **không đổi** (DK2 giữ nguyên) |

Hai mục kiểm chứng đổi/thêm:
- **DK1.1 / DK1.2** đảo chiều: nay kiểm *tàu đi lên đường CHC **không phải chờ**
  tàu đến vượt thềm*. Nếu ràng buộc cũ lẻn lại thì tàu đi luôn rời chờ **sau**
  mốc đó và mục kiểm báo hỏng. (DK1.1 chỉ ghi nhận số đo vì chuyến đầu lăn từ
  bến lúc t=0; DK1.2 mới là mục chặn lỗi — đo được **330 s < 371 s**.)
- **C15 mới**: không có hai tàu đi cùng lúc trên đường CHC 25L — đo khoảng chiếm
  dụng 25L từ vết, cách nhau **44,0 giây**.

Không mục nào thoái lui: ROT, vacate, wake, phân cách mặt đất, tốc độ tiếp cận
đều giữ nguyên kết quả. Bộ 48 lần chuyến đã sửa cùng lúc (xem
`BaoCao_KiemChung_VVTS_48F.md` mục 10).
