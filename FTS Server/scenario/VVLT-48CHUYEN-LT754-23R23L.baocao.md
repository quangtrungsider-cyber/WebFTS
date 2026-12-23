# Báo cáo nghiệm thu — VVLT-48CHUYEN-LT754-23R23L

> ## ⚠ BÁO CÁO NÀY ĐÃ CŨ — CHƯA VIẾT LẠI THEO BẢN 23/12/2026
>
> Kịch bản đã được **sinh lại ngày 23/12/2026** theo bộ hồ sơ thiết kế **V4.1**:
> cao độ ngưỡng 23R đổi **50,0 → 61,617 m** (Bảng 5 của Thuyết minh PTB V4.1),
> SID `NIXIV 9M` / `ANHOA 9M` đổi **`LT820` → `LT810`**, và bộ KMZ phương thức
> thay bằng bản **22/12**. Mọi số liệu dưới đây đo trên **bản cũ**.
>
> | | Báo cáo này | Bản 23/12/2026 |
> |---|---|---|
> | Kết quả kiểm chứng | 15/17 ĐẠT, 2 KHÔNG ĐẠT | **18 mục, 18 ĐẠT, 0 KHÔNG ĐẠT** |
> | Cao độ vượt ngưỡng 23R | 214 ft (= +11,9 ft trên mặt đường thật) | **250,7–252,8 ft (= +48,5…+50,6 ft)** |
>
> Số liệu đúng hiện nằm ở `VVLT-48CHUYEN-LT754-23R23L.kiemchung.json` (18/18) và
> `docs/LT_TSN_V4_1_CHANGELOG_FOR_WEBFTS.md`. Báo cáo nghiệm thu này cần được
> viết lại — **chưa làm**.

**Kịch bản:** 48 chuyến tại Long Thành (VVLT), cấu hình `LT2_C2_23R_ARR_23L_DEP` — 24 chuyến
hạ cánh 23R qua điểm hội tụ **LT754** giãn cách 150 s, 24 chuyến cất cánh 23L theo SID `*9M`.

| Hạng mục | Giá trị |
|---|---|
| Tệp kịch bản | `FTS Server/scenario/Kich_ban_TSN-LT_NEW/VVLT-48CHUYEN-LT754-23R23L.scn` |
| Bộ sinh | `_gen_vvlt_48chuyen_23R23L.py` (tất định, seed 20261222) |
| Bộ kiểm chứng (độc lập) | `_verify_vvlt_48chuyen.py` |
| Kết quả thô | `VVLT-48CHUYEN-LT754-23R23L.kiemchung.json` |
| Ngày kiểm chứng | 2026-12-22 |
| Phương pháp | Tự chạy mô phỏng headless `bs.init(mode='sim', detached=True)` tới 5 260 s, lấy mẫu **0,25 s** (346 797 mẫu / 48 tàu), tự tính lại toàn bộ số liệu từ vết bay |
| **Kết quả tổng** | **15/17 mục ĐẠT — 2 mục KHÔNG ĐẠT (mục 3 và mục 7/DK2, cùng một gốc rễ)** |

> **Nguyên tắc độc lập.** Bộ kiểm chứng **không gọi lại bất kỳ hàm nào** của bộ sinh. Hình học
> đối chiếu lấy trực tiếp từ nguồn: `runways.geojson`, `pavements.geojson`,
> `taxiway_centerlines.geojson`, `runway_centerlines.geojson`, `gates.geojson`,
> `routing_network.json` (chỉ toạ độ nút) và phương thức công bố
> `vatm_procedures_VVLT.geojson`. Các tệp `.plan.json` / `.calib.json` / `.probe.json` /
> hồ sơ luật chỉ dùng làm **kỳ vọng để đối chiếu**.

---

## Bảng 1 — 24 chuyến đến: mốc LT754 và giãn cách

Mốc qua LT754 lấy theo **thời điểm cự ly tới tâm LT754 đạt cực tiểu** (thống nhất cho cả 24
chuyến). Các chuyến qua transition AKVUK/DUKEK đổi hướng gần 90° tại LT754 nên engine **cắt góc
fly-by**, chỉ đi cách tâm fix 860–983 m — xem cột cuối.

| # | Callsign | Type | STAR | IAF | t_spawn (s) | dt_to_LT754 BADA (s) | t_LT754 đo được (s) | Giãn cách (s) | Sai số vs 150 s | dt LT754→chạm bánh (s) | Cự ly cực tiểu LT754 (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | HVN307 | B789 | AGSIS 9P | AGSIS | 960,00 | 0,00 (thả tại LT754) | 960,25 | – | – | 238,75 | 22,9 |
| 2 | HVN123 | A321 | DOVIN 9P | DOVIN | 3,42 | 1 106,58 | 1 110,25 | 150,00 | +0,00 | 245,50 | 11,2 |
| 3 | VJC804 | A320 | SAPEN 9P | SAPEN | 225,42 | 1 034,58 | 1 260,00 | 149,75 | −0,25 | 242,50 | 895,9 |
| 4 | BAV1123 | A320 | DOVIN 9P | DOVIN | 303,42 | 1 106,58 | 1 410,25 | 150,25 | +0,25 | 247,75 | 11,2 |
| 5 | TGW306 | A320 | NIXIV 9P | NIXIV | 183,74 | 1 376,26 | 1 561,00 | 150,75 | +0,75 | 242,00 | 891,3 |
| 6 | HVN409 | A359 | AGSIS 9P | AGSIS | 457,71 | 1 252,29 | 1 710,00 | 149,00 | −1,00 | 239,00 | 11,8 |
| 7 | VJC135 | A321 | DOVIN 9P | DOVIN | 753,42 | 1 106,58 | 1 860,25 | 150,25 | +0,25 | 245,50 | 11,2 |
| 8 | HVN1371 | A321 | DOVIN 9P | DOVIN | 903,42 | 1 106,58 | 2 010,25 | 150,00 | +0,00 | 245,50 | 11,2 |
| 9 | HVN1858 | E190 | NIXIV 9P | NIXIV | 778,44 | 1 381,56 | 2 161,00 | 150,75 | +0,75 | 246,75 | 863,0 |
| 10 | VJC307 | A320 | DOVIN 9P | DOVIN | 1 203,42 | 1 106,58 | 2 310,25 | 149,25 | −0,75 | 247,75 | 11,2 |
| 11 | HVN1177 | A321 | DOVIN 9P | DOVIN | 1 353,42 | 1 106,58 | 2 460,25 | 150,00 | +0,00 | 245,50 | 11,2 |
| 12 | SIA184 | A359 | NIXIV 9P | NIXIV | 1 246,49 | 1 363,51 | 2 611,00 | 150,75 | +0,75 | 232,75 | 982,5 |
| 13 | VJC217 | A321 | DOVIN 9P | DOVIN | 1 653,42 | 1 106,58 | 2 760,25 | 149,25 | −0,75 | 245,50 | 11,2 |
| 14 | VJC863 | A321 | AGSIS 9P | AGSIS | 1 652,27 | 1 257,73 | 2 910,00 | 149,75 | −0,25 | 245,75 | 10,0 |
| 15 | VJC812 | A321 | NIXIV 9P | NIXIV | 1 683,74 | 1 376,26 | 3 061,00 | 151,00 | +1,00 | 239,75 | 891,3 |
| 16 | HVN213 | A359 | DOVIN 9P | DOVIN | 2 108,85 | 1 101,15 | 3 210,25 | 149,25 | −0,75 | 238,75 | 13,0 |
| 17 | PIC6221 | A320 | DOVIN 9P | DOVIN | 2 253,42 | 1 106,58 | 3 360,25 | 150,00 | +0,00 | 247,75 | 11,2 |
| 18 | HVN650 | A321 | NIXIV 9P | NIXIV | 2 133,74 | 1 376,26 | 3 511,00 | 150,75 | +0,75 | 239,75 | 891,3 |
| 19 | QDA6189 | A320 | DOVIN 9P | DOVIN | 2 553,42 | 1 106,58 | 3 660,25 | 149,25 | −0,75 | 247,75 | 11,2 |
| 20 | CSN373 | A321 | DOVIN 9P | DOVIN | 2 703,42 | 1 106,58 | 3 810,25 | 150,00 | +0,00 | 245,50 | 11,2 |
| 21 | VJC826 | A321 | ANHOA 9P | ANHOA | 2 543,75 | 1 416,25 | 3 960,00 | 149,75 | −0,25 | 240,25 | 890,1 |
| 22 | HVN921 | A321 | SAPEN 9P | SAPEN | 3 075,42 | 1 034,58 | 4 110,00 | 150,00 | +0,00 | 240,25 | 895,9 |
| 23 | HVN1345 | A321 | BIXEX 9P | BIXEX | 3 332,29 | 927,71 | 4 260,00 | 150,00 | +0,00 | 245,50 | 9,3 |
| 24 | HVN1265 | A321 | DOVIN 9P | DOVIN | 3 303,42 | 1 106,58 | 4 410,25 | 150,25 | +0,25 | 245,50 | 11,2 |

**Kết luận bảng 1 — ĐẠT.** 24/24 chuyến hiện diện, giãn cách đo được **149,00–151,00 s**, sai số
lớn nhất **1,00 s** (ngưỡng ±2,0 s). Toàn bộ sai số ±0,75…±1,00 s tập trung ở 5 chuyến STAR
**NIXIV 9P** — xem phần chẩn đoán.

---

## Bảng 2 — Khoá liên động và an toàn mặt đất

| Hạng mục kiểm | Tiêu chí | Số vi phạm | Giá trị đo được | Kết quả |
|---|---|---|---|---|
| **DK1** — không chờ tàu hạ cánh vượt thềm | thời gian **dừng chờ** tại điểm chờ B1 ≤ 3 s | 0/24 | **1,00 s** cho cả 24/24 cặp (lăn tiếp từ điểm chờ vào mặt 23L mất thêm 15,50–15,75 s — quãng đường vật lý 90 m) | ĐẠT |
| **DK2** — chạy đà sau chạm càng chính | ≥ chạm bánh + 30 s | **5/24** | 29,00 · 29,25 · 29,25 · 29,50 · 29,50 s (5 cặp sát ngưỡng); 24 cặp: 29,00–101,75 s | **KHÔNG ĐẠT** |
| **DK3** — ARR cắt ngang sau khi DEP qua điểm cắt A2 | ≥ 0 s | 0/24 | 14,25–142,75 s (lề nhỏ nhất 14,25 s) | ĐẠT |
| **DK4** — xoá tàu đến sau khi dừng hẳn tại bến | 20 s ± 0,5 s | 0/24 | **19,72–19,93 s** (24/24, lấy mẫu 0,25 s) | ĐẠT |
| **DK5** — không chạy đà khi 23L còn tàu khác chiếm dụng | 0 vi phạm | **0** | lề nhỏ nhất giữa "rời hẳn 23L" và "chạy đà" = **12,00 s** (24 lượt chạy đà) | ĐẠT |
| **Cắt ngang 23L khi có tàu chạy đà** | 0 vi phạm | **0** | lề nhỏ nhất giữa "DEP rời mặt đất" và "ARR vào 23L" = **30,50 s** | ĐẠT |
| **Phân cách mặt đất** (mọi cặp cùng ở mặt đất) | tâm–tâm ≥ chiều dài thân + 30 m | 0 / 276 284 lượt cặp-mẫu | nhỏ nhất **76,5 m** / yêu cầu 74,5 m → **dư +2,03 m** (VJC1630–VJC134, t = 2 340,25 s) | ĐẠT |
| **Nhảy vị trí** (phần vượt `gs·dt`) | ≤ 15 m | **5/48 tàu** | lớn nhất **45,34 m** (SIA184, t = 2 843,75 s); 5 tàu 37,27–45,34 m; 43 tàu còn lại 4,9–10,4 m | **KHÔNG ĐẠT** |
| **Tụt cao độ đột ngột** | ≤ 50 ft / bước 0,25 s | 0/48 | lớn nhất **26,6 ft** | ĐẠT |
| **Lăn trên mặt đường lăn** | lệch tim ≤ 45 m | 0/48 | lệch lớn nhất **40,18 m** (HVN1345, t = 4 846,5 s), đo với 1 070 đoạn tim thật | ĐẠT |
| **Cắt đảo cỏ** (số đoạn vị trí lăn ngoài mặt đường) | 0 đoạn | **0 đoạn** | 25 422 mẫu mặt đất; 5 428 mẫu (21,4 %) nằm ngoài 11 đa giác `pavements.geojson` nhưng **đều trong hành lang tim ≤ 34,9 m** → **thiếu dữ liệu nguồn**, không phải tàu lăn sai (xem ghi chú) | ĐẠT (có bảo lưu dữ liệu) |
| **Trùng bến** | không 2 tàu / 1 bến cùng lúc | 0 | 48 lượt đỗ tại 16 bến, 0 cặp chồng lấn (R = 25 m, gs < 1 kt) | ĐẠT |
| **Cao độ mặt đất** | — | — | Pha mặt đất **ghim đúng 0 ft** trên toàn bộ 25 422 mẫu. Đây là **ràng buộc của engine** (`performance.py phases()` chỉ vào pha GND khi `alt ≤ 1 ft`), không phải lựa chọn: ở chế độ cao độ thật, cả 24 chuyến đến vẫn tự tăng tốc 16–19 kt và trôi 92–100 m trong 20 s chờ. Cao độ thật theo dữ liệu nguồn: **164,3–164,4 ft** tại bến, **197,5 ft** ngưỡng 23L (`can_xac_nhan: true` — cao độ hai đầu 23R là giá trị mặc định của KML quy hoạch) | Ghi nhận |
| **Bám SID/STAR công bố** | mọi fix công bố trên đoạn đã bay | 0 | **247/257 fix** đã bay qua, cự ly lớn nhất **0,69 NM** (dung sai 2,0 NM fly-by; 0,15 NM tại ngưỡng CHC). 10 fix còn lại nằm **ngoài đoạn đã bay**: 2 fix đầu của HVN307 (thả ngay tại LT754 theo thiết kế) + 8 fix cuối SID của 5 chuyến còn đang leo lúc t = 5 260 s | ĐẠT |

**Ghi chú thiếu dữ liệu nguồn (mục cắt đảo cỏ).** `pavements.geojson` chỉ có 11 đa giác và
**không có đa giác nào cho bãi lăn sân đỗ** (taxilane TXL D24–D29) lẫn sân bảo dưỡng. Bằng chứng
độc lập: **5/28 bến công bố** (bến 133 và 1H–4H) **cũng nằm ngoài** mọi đa giác, và 100 % mẫu
"ngoài mặt đường" đều gom tại các nút `N_TXL_D24…D29`, `N_IHP_DT1` của chính
`routing_network.json`. Vì vậy phép đo chính thức là **hợp**: trong đa giác **hoặc** trong hành
lang tim đường lăn/taxilane công bố (≤ 45 m, cùng ngưỡng với mục 9). **Cần đơn vị thiết kế bổ
sung đa giác mặt đường sân đỗ** để kết luận bằng tiêu chí đa giác thuần.

---

## Bảng 3 — Thống kê `.scn` và KPI khai thác

| Chỉ số | Giá trị |
|---|---|
| Tổng dòng lệnh | **9 684** |
| Trong đó `MOVE` | **8 884** |
| Các lệnh khác | 533 `ADDWPT` · 72 `VNAV` · 48 `CRE` · 48 `LNAV` · 48 `SPD` · 24 `DELRTE` · 24 `DEL` · 3 lệnh cấu hình |
| Thời gian lăn cộng dồn (đo từ vết) | 25 389 s |
| Nếu phát `MOVE` nhịp đều 0,5 s | ~**50 778** lệnh → MOVE thích ứng **giảm 82,5 %** |
| (Kỳ vọng của bộ sinh, đối chiếu) | 46 232 lệnh nhịp đều → cùng bậc độ lớn |
| Lệnh cuối cùng | t = **5 170,7 s** (1 h 26 min 10,7 s) |
| Thời gian chạy mô phỏng kiểm chứng | 5 260 s mô phỏng, lấy mẫu 0,25 s, 346 797 mẫu / 48 tàu |
| Hàng chờ tối đa tại `HP CAT I B1` | **1 tàu** (t = 1 194 s); trung bình 0,008 tàu |
| Hàng chờ tối đa tại `N_A2_HOLD_N` | **1 tàu** (t = 1 360 s); trung bình 0,037 tàu |
| Tốc độ tiếp cận — cổng 10 NM | **165–170 kt CAS** (quy định 3.10.2: 160–180 kt) — 24/24 ĐẠT |
| Tốc độ tiếp cận — cổng 5 NM | **156 kt CAS** cho cả 24 chuyến (quy định: 150–160 kt) — 24/24 ĐẠT |
| **Thông lượng thực tế** | 48 lượt (24 chạm bánh + 24 chạy đà) trong **58,3 phút** → **49,4 chuyến/giờ** trung bình |
| **Cao điểm trượt 60 phút** | **48 chuyến/giờ** |
| Thông lượng theo thiết kế (giãn 150 s tại LT754) | 24 chuyến đến/giờ ghép 24 chuyến đi/giờ |

---

## Chẩn đoán hai mục KHÔNG ĐẠT

**Phân loại cả hai: lỗi KỊCH BẢN (bộ sinh) — không phải phép đo sai.** Cả hai đều quy về một
điểm chung: bộ sinh neo khoá liên động và mốc phát `MOVE` vào **mốc thời gian kế hoạch của
chính nó**, trong khi sự kiện vật lý tương ứng trong engine đến **muộn hơn ~1 s**.

### Mục 7 / DK2 — biên 29,00–29,50 s thay vì 30,0 s (5/24 cặp)

| Cặp | ARR (STAR) | DEP | DK2 kế hoạch | DK2 đo được | t_td − plan_td | t_roll − plan_roll |
|---|---|---|---|---|---|---|
| 1 | HVN307 (AGSIS 9P) | VJC890 | 30,0 | **29,50** | +0,80 | +0,30 |
| 5 | TGW306 (NIXIV 9P) | VJC1378 | 30,0 | **29,00** | +1,20 | +0,20 |
| 13 | VJC217 (DOVIN 9P) | HVN214 | 30,0 | **29,25** | +1,05 | +0,30 |
| 17 | PIC6221 (DOVIN 9P) | HVN1394 | 30,0 | **29,25** | +1,00 | +0,25 |
| 23 | HVN1345 (BIXEX 9P) | CSN8466 | 30,0 | **29,50** | +0,70 | +0,20 |

Đúng 5 cặp này là **toàn bộ** số cặp có `DK2 kế hoạch = 30,0 s` — tức các cặp mà DK2 là ràng
buộc quyết định. 19 cặp còn lại có biên 31,25–101,75 s nên độ hao mòn không lộ ra.

**Gốc rễ.** Bộ sinh áp 30 s lên mốc `t_arr_cham_banh_s` **kế hoạch** của nó, nhưng chạm bánh
**thực hiện** (mẫu đầu tiên `alt ≤ 1 ft`) luôn đến **sau mốc ấy 0,70–1,25 s trên cả 24/24 chuyến
đến** — vì chính bộ sinh phát `DELRTE` ở +0,52 s và `MOVE` mặt đất đầu tiên ở +1,02 s so với mốc
kế hoạch, nên cao độ không thể về 0 sớm hơn. Trong khi đó `t_roll` chỉ trễ +0,20…+0,30 s. Hiệu
hai độ trễ chính là phần hao mòn 0,50–1,00 s. Đã loại trừ sai số lấy mẫu: nội suy ngược đường hạ
(SIA184 còn 26,6 ft lúc 2 843,50 s, tốc độ hạ ~9,5 ft mỗi 0,25 s) cho chạm bánh **khí động học
còn muộn hơn nữa**, tức biên thực còn nhỏ hơn chứ không lớn hơn.

### Mục 3 — nhảy vị trí 37,27–45,34 m (5/48 tàu)

Cả 5 tàu đều là STAR **NIXIV 9P**: `SIA184` 45,34 m · `HVN1858` 37,88 · `VJC812` 37,88 ·
`HVN650` 37,88 · `TGW306` 37,27. 19 chuyến đến còn lại chỉ 8,4–10,0 m và **cả 24 chuyến đi chỉ
4,9–10,4 m** — đều dưới ngưỡng 15 m.

**Gốc rễ riêng.** 5 chuyến NIXIV 9P qua LT754 **chậm đúng 1,00 s** so với mốc kế hoạch, trong
khi mọi STAR khác lệch ≤ 0,25 s. Đã loại trừ sai số lấy mẫu: đo lại bằng **nội suy parabol trên
d²** (đúng cách của `.calib.json`) vẫn ra 1,00 s. Đối chiếu trực tiếp với probe bước 2:

| Chuyến | STAR | t_spawn + dt_to_LT754 (probe) | t_LT754 đo được | Lệch |
|---|---|---|---|---|
| TGW306 | NIXIV 9P | 183,42 + 1 376,26 = 1 559,68 | 1 561,06 | **+1,38 s** |
| HVN123 | DOVIN 9P | 3,42 + 1 106,58 = 1 110,00 | 1 110,18 | +0,18 s |

Toàn bộ mốc tiếp cận chót trễ theo, nên khi lệnh `MOVE` mặt đất đầu tiên phát ra, engine vẫn còn
cách điểm chạm bánh kế hoạch 37–49 m; lệnh `MOVE` kéo tàu nhảy tới trước chừng ấy mét **trong
đúng một mẫu 0,25 s** (SIA184: 64,1 m thực tế so với 18,8 m kỳ vọng ở 146 kt → vượt 45,3 m).

### Phạm vi ảnh hưởng và đề xuất

Không mục nào khác bị kéo theo: giãn cách LT754 vẫn 149–151 s (ngưỡng ±2 s), DK5 và cắt ngang
23L vẫn sạch (lề 12,00 s và 30,50 s), phân cách mặt đất vẫn dư +2,03 m.

**Đề xuất cho bước 3/4 — không sửa trong bước 5:**

1. **DK2:** neo 30 s vào chạm bánh **thực hiện** (sự kiện `alt ≤ 1 ft` đo được) thay vì mốc kế
   hoạch; hoặc cộng thêm ~1,1 s dự trữ, đúng bằng chính độ trễ `DELRTE`/`MOVE` mà bộ sinh tự đặt.
2. **Mục 3:** đối chiếu lại `dt_to_LT754` của 4 tổ hợp `NIXIV9P-*`. Giả định
   `C_cao_do_tha_tai_IAF` trong `.probe.json` đang `can_xac_nhan: true` và **chỉ áp dụng cho 4 tổ
   hợp NIXIV9P** (thả tại +FL130 thay vì +7000 để tàu không phải leo 6 000 ft) — đó là khác biệt
   duy nhất giữa NIXIV 9P và các STAR còn lại.

---

## Các bẫy đo lường đã xử lý trong bộ kiểm chứng

Ghi lại để lần sau không lặp (đầy đủ trong docstring của `_verify_vvlt_48chuyen.py`):

1. **Nhảy vị trí** phải đo phần **VƯỢT** so với `gs·dt`, không phải quãng đường thuần (đo sai báo
   75,4 m; đo đúng 4,6 m ở bộ 2 cặp).
2. **Mốc xoá 20 s** phải lấy mẫu **≤ 0,25 s**; nhịp 1 Hz nuốt mất dung sai ±0,5 s.
3. **Phân cách mặt đất** phải lọc `alt ≤ 1 ft`, **không phải `alt ≤ 200 ft`** như khuôn mẫu 2 cặp.
   Lần đo đầu ngưỡng 200 ft bắt nhầm `KAL470` (B77W **đang leo qua 172 ft** trên trục 23L) "vi
   phạm phân cách 1,6 m" với `HVN123` đang dừng chờ tại `N_A2_HOLD_N` bên dưới.
4. **DK5** phải ràng buộc tàu đang tăng tốc **chính trên 23L**; thiếu điều kiện này sẽ bắt nhầm
   tàu hạ cánh đang chạy xả trên 23R.
5. **MỚI — cổng 10 NM của quy định 3.10.2** phải đo **trên đoạn tiếp cận chót** (chỉ mẫu **sau**
   thời điểm qua LT754). Cự ly đường thẳng tới ngưỡng 23R **không đơn điệu** dọc lộ trình của ba
   transition AKVUK/DUKEK: NIXIV 9P đi LT482 (13,1 NM) → điểm trung gian (**9,2 NM**) → LT760
   (11,7 NM) → LT754 (10,5 NM) → chót. Lấy "mẫu gần cổng 10 NM nhất" trên **toàn** vết sẽ bắt
   trúng điểm 9,2 NM ở đoạn hành trình — nơi tàu còn bay 204–242 kt — và báo **7/24 chuyến vi phạm
   một cách oan**. Đo đúng: cả 24 chuyến 165–170 kt.
6. **MỚI — giãn cách tại LT754** phải lấy "thời điểm cự ly tới LT754 cực tiểu", không phải "bay
   xuyên tâm". 8/24 chuyến cắt góc fly-by, chỉ đi cách tâm fix 860–983 m.
7. **MỚI — DK1** không đo được bằng "thời điểm tâm tàu vào mặt đường CHC trừ thời điểm tới điểm
   chờ". Điểm chờ `N_B1_HOLD` cách lối vào 23L 90 m, tàu lăn 9–12 kt nên **riêng quãng đường vật
   lý đã ngốn 15,5–20,8 s**; đo kiểu ấy báo 24/24 cặp "lineup chậm 20,3–20,8 s" trong khi tàu
   **không hề dừng chờ**. Tiêu chí thật của DK1 là "không chờ tàu hạ cánh vượt thềm", nên phải đo
   **thời gian dừng (dwell) tại điểm chờ** → 1,00 s cho cả 24 cặp.
8. **MỚI — bám SID/STAR** phải bỏ qua các fix nằm **ngoài đoạn đã bay**, cả hai đầu: HVN307 được
   **thả ngay tại LT754** (thiết kế: chuyến mở đầu luồng `T_base`) nên không hề bay AGSIS/TEGAR;
   5 chuyến đi cuối còn đang leo trên SID lúc `t = T_END` nên chưa tới fix cuối. Chỉ tính vi phạm
   khi một fix bị bỏ qua **mà cả fix trước lẫn fix sau đều đã bay qua**.
9. **MỚI — cắt đảo cỏ** không kết luận được chỉ bằng lớp đa giác (xem ghi chú ở Bảng 2).

---

## Bảo lưu / cần xác nhận

- **Đa giác mặt đường sân đỗ thiếu trong dữ liệu nguồn** — cần đơn vị thiết kế bổ sung (ảnh hưởng
  tiêu chí "cắt đảo cỏ").
- **Mâu thuẫn dữ liệu nguồn về hình học bãi lăn** — lệch tim 36–41 m giữa mạng định tuyến
  (`routing_network.json`) và `taxiway_centerlines.geojson` (đã truy ra ở bộ 2 cặp, tái hiện ở đây
  với 40,18 m). Cần chốt mạng định tuyến hay KML làm chuẩn.
- **CHC 23R thuộc pha quy hoạch `2CHC_BAC` — chưa xây**; cao độ hai đầu 23R (50,0 m) là giá trị
  mặc định của KML quy hoạch.
- 30 mục `can_xac_nhan: true` trong `vvlt_48chuyen_rules.json` (phân bổ bến, cách ghép cặp
  ARR/DEP, tốc độ trên SID khi không có `speed_raw`, cự ly chạy đà, biên trên CHC…).
- Toàn bộ lớp phương thức `PTB-CONCEPT-V4` được chính nguồn đánh dấu là **dự thảo** của nhóm
  thiết kế (12/2026).

**Phân loại sản phẩm:** Decision-support / Non-operational.
