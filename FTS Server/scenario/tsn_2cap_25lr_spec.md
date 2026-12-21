# Đặc tả kịch bản: 2 cặp cất/hạ 25L/25R TSN (người dùng cung cấp 17/12/2026)

Nguyên văn yêu cầu (đã giữ đúng từng toạ độ):

- 2 cặp tàu bay: cất cánh dùng CHC **25L**, hạ cánh dùng CHC **25R** (bay theo SID, STAR và **ILS 25R**).
- **Hạ cánh số 1**: xuất hiện tại **TS426**. **Hạ cánh số 2**: giãn cách **2,5 phút** so với số 1 (cũng tại TS426).
- **Cất cánh số 1**: lăn từ **vị trí đỗ số 14**, lăn thẳng đến điểm **10.818246, 106.662750** (gần giao đường lăn N), rẽ phải theo **đường lăn N** đến giao **đường lăn S1** (**10.820389, 106.668604**), rẽ trái đến **10.822160, 106.670262**, dừng chờ CHC 25L trên S1 tại **10.823020, 106.670080**, hướng mũi **326°**.
- Khi **hạ cánh 1 vượt qua thềm 25R** → cất cánh 1 được lăn đến **10.823362, 106.668623** và dừng chờ **đầu CHC 25L** (cùng toạ độ **10.823362, 106.668623**), hướng mũi **249°**.
- **Hạ cánh 1 thoát ly 25R tại P5**: tuyến thoát **10.817871, 106.644707 → 10.816299, 106.643250 → 10.815500, 106.643070**, dừng chờ trước điểm **10.814648, 106.643192**.
- Khi **đuôi tàu hạ cánh 1 vượt qua 10.816281, 106.643255 + 30 giây** (thời gian cấp huấn lệnh + phản ứng tổ lái) → **cất cánh 1 chạy đà** theo SID.
- Khi **cất cánh 1 vượt điểm cuối CHC 25L** (**10.813643, 106.638115**) → hạ cánh 1 được **cắt qua 25L** lăn về **bến đỗ số 80** theo: từ P5 **10.814654, 106.643194** → S8 **10.812389, 106.644160** → **10.812024, 106.646276** → rẽ trái vào **đường lăn V** đến **10.814194, 106.652031** → rẽ phải vào **bến 80**.
- **Cất cánh số 2**: lăn ra **sau cất cánh 1 đúng 2,5 phút**, lặp quy trình như số 1; khi đến gần điểm dừng chờ 25L nếu có tàu chờ phía trước thì **giữ phân cách 30 m** với tàu trước (tránh mục tiêu đè nhau).
- (Hạ cánh số 2: theo pattern hạ cánh 1 — ILS 25R, thoát P5; phối hợp với cất cánh 2 theo cùng luật.)

## Ghi chú kỹ thuật (đội FTS)
- Điều kiện sự kiện (vượt thềm/thoát ly/+30 s) sẽ hiện thực bằng **lịch hẹn giờ tuyệt đối sau bước hiệu chuẩn** (đo từ mô phỏng thật) — tránh bẫy ATDIST+DELAY của engine (guide 4.1).
- Pha lăn dùng **MOVE nhịp 2 s**, lệnh cuối 0 kt; tự giải xung đột khi lập lịch (MOVE tắt plugin tránh va mặt đất); phân cách hàng chờ 30 m theo yêu cầu.
- Dữ liệu hạ cánh TS426→TSTD lấy trung vị đo được như S0 (TS426 2.825 ft/180 kt, TS424 2.025/162, TS25R 50/140).
- Tên dự kiến: `TSN-2CAP-25LR` (gen/verify/rules theo quy ước guide).
- Cần chốt với người dùng: SID cụ thể cho 2 chuyến cất (từ bảng hiện hành đi 25), loại tàu 4 chuyến, toạ độ bến 14/80 (đối chiếu gates.geojson VVTS).

## Quyết định người dùng chốt (AskUserQuestion 17/12/2026)
- SID: **Cất 1 = PATMA 5P** (Bắc), **Cất 2 = NIXIV 5A** (Nam).
- Loại tàu: **có 1 HEAVY** → chọn Cất 1 = **B78X (HEAVY)** để thử wake HEAVY→MEDIUM 120 s với Cất 2 = A321; Hạ 1 = A321, Hạ 2 = A321 (MEDIUM). (can_xac_nhan: vị trí tàu HEAVY do đội FTS chọn)
- Toạ độ bến (gates.geojson VVTS): **Stand 14 = 10.81715984, 106.66316149**; **Stand 80 = 10.81350833, 106.65250556**.

## Sua doi 18/12/2026 (nguoi dung):
- DK2 moi: 30 s sau khi CANG CHINH tau ha (i) cham 25R -> tau cat (i) chay da tren 25L.
- Dat VR, nhac banh mui ~1,2 NM (2.222 m) tu nguong 25L; cac giai doan theo tinh nang BADA.
- Lap lai tuong tu cap so 2. (Lan len CHC 15 kt de kip moc +30 s.)
- Bo sung 18/12: vao ben 80 mui xoay 161 do, tau bien mat (DEL) sau 10 s.
- 18/12 (tiep): va engine traffic.move (so <2 m/s o mat dat la m/s, khong phai Mach) -> MOVE mang toc do that, datablock hien toc do lan; lan thang 20 kt; diem boc + cuoi CHC FLYOVER de DEP giu truc het duong CHC roi moi re ve SID.

## Sua doi 21/12/2026 (nguoi dung):
- DEP khong duoc re tai diem boc (10.816299,106.649612): BO diem trung gian cuoi-CHC (toa do lech ~3 do khoi truc -> bearing 257 gay re phai 8 do); tu diem boc bay THANG toi P5PCA/TS616 (deu tren truc 249).
- ARR xa da som qua: ROT toi khi vuot (10.816292,106.643245) tren P5 phai <= 65 s. Profile moi: giu toc cao, thoat cung P5 ~50 kt (rapid exit), sau P5_b moi giam ve diem cho. Them muc kiem C11 ROT<=66s.
- 21/12 (tiep): ap toc do tiep can theo quy dinh 3.10.2 — them cong GATE5NM (5NM/1600ft/158kt); 10NM giu 180kt (bien tren); ROT<=65s (chuan 100s); muc kiem C12.
- 21/12 (tiep 2): sau_cat_a cach P5_cho 0,7 m va LECH VE PHIA SAU -> doan dau
  cua chuoi cat qua mang huong 18 do (nguoc 154 do voi huong dung cho 172 do),
  tau quay ngoat 1 nhip (nguoi dung thay luc ~00:07:55 tren ARR2, ARR1 tuong tu).
  Vá: chuoi_move loc moi diem cach nhau <3 m; them muc kiem C14 (<=90 do/giay).
