# Báo cáo kiểm chứng kịch bản mô phỏng — đóng cửa 35L, chỉ khai thác 35R

**Cảng HKQT Đà Nẵng (VVDN)** — kịch bản `VVDN_35R_ONLY`
Lập theo quy trình 7 bước tại `HUONG_DAN_TAO_KICH_BAN.md`.

---

## I. Kết luận tổng quát

> **Kịch bản CHƯA ĐẠT.** Kiểm chứng phát hiện **5 nhóm lỗi thật**, trong đó có
> **xâm nhập đường CHC nghiêm trọng**: tàu bay đến chạm bánh trong khi tàu bay đi
> đang ở trên cùng đường CHC, cách nhau **11 m**.
>
> **Không được dùng kịch bản này để đánh giá năng lực hay làm cơ sở cho phương án
> khai thác** cho tới khi các lỗi dưới đây được xử lý.

Toàn bộ 5 lỗi đều đã được **chứng minh bằng số liệu đo trong mô phỏng chạy thật**,
không phải lỗi tiêu chí đo. Hướng dẫn của dự án yêu cầu nghi ngờ tiêu chí trước
khi kết luận lỗi — từng mục dưới đây đều ghi rõ bằng chứng phân định.

---

## II. Đối tượng kiểm chứng

### 2.1. Cấu hình khai thác

35L **đóng cửa**. Toàn bộ tàu đến và tàu đi dùng chung đường CHC 35R — khai thác
**một đường CHC chế độ hỗn hợp** (mixed mode).

Đây là khác biệt căn bản so với kịch bản tham chiếu `VVDN-XENKE-60MIN`: ở kịch bản
đó tàu đến hạ cánh 35L còn tàu đi cất cánh 35R — hai đường CHC song song phụ thuộc,
hai tàu **có thể** đồng thời ở trên hai đường khác nhau. Ở đây chỉ còn một đường,
nên mọi ràng buộc đều quy về **chiếm dụng đường CHC**.

Hệ quả về quy định: các bảng phân cách 35L/35R của dự thảo *Phương thức 2 đường CHC
song song Đà Nẵng* (5/6/7/9 NM) **không áp dụng** cho cấu hình này — chúng mô tả
tình huống tàu cất cánh 35R trong khi tàu khác hạ cánh 35L, tình huống không tồn tại
khi 35L đóng.

### 2.2. Thông số kịch bản

| Hạng mục | Giá trị |
|---|---|
| Tệp | `VVDN_35R_ONLY/VVDN_35R_ONLY.scn` |
| Trình sinh | `gen_vvdn_35r_only.py`, seed cố định `20260811` |
| Quy mô | 20 cặp đến/đi = 40 tàu bay, kéo dài ~1 giờ 40 |
| Nhịp theo lịch | 300 s mỗi chuyến đến, 300 s mỗi chuyến đi |
| Cơ cấu đội tàu | 70% MEDIUM / 30% HEAVY |
| Bến xuất phát | G11, G24 · Đường lăn thoát ly: E4, E6 |

### 2.3. Tính độc lập của kiểm chứng

`_verify_vvdn_35r_only.py` **không import và không gọi lại hàm nào** của trình sinh.
Nó tự phân tích tệp `.scn` để lấy lịch, tự đọc tệp quy tắc để lấy ngưỡng, và tự đo
hình học đường CHC/đường lăn từ các tệp `.geojson` gốc.

Một phép **đối chiếu chéo** được cài sẵn để chứng minh tính độc lập đó: bảng chiều
dài thân tàu bay trong tệp quy tắc được đối chiếu với giá trị chiều dài **nhúng sẵn
trong chính tệp `.scn`** (tham số cuối của lệnh `PCALL _KB5GEN_PUSHBACK_*`). Hai
nguồn độc lập nhau — kết quả khớp 20/20.

---

## III. Năm lỗi phát hiện được

### Lỗi 1 — Xâm nhập đường CHC: tàu đi vào 35R đúng lúc tàu đến chạm bánh

**Mức độ: nghiêm trọng nhất.**

Đo được 20 khoảng thời gian có từ hai tàu bay trở lên trên mặt đường CHC 35R.
Trường hợp xấu nhất, ARR001 và DEP001, kéo dài 29 giây với khoảng cách dọc tim nhỏ
nhất **11 m**:

| t (s) | ARR001 (dọc tim / cao độ / GS) | DEP001 (dọc tim / cao độ / GS) | Cách nhau |
|---|---|---|---|
| 458 | 31 m / 0 ft / **130 kt** | 20 m / 0 ft / 5 kt | **11 m** |
| 459 | 98 m / 0 ft / 130 kt | 22 m / 0 ft / 5 kt | 75 m |
| 460 | 164 m / 0 ft / 130 kt | 25 m / 0 ft / 5 kt | 140 m |

ARR001 chạm bánh ở tốc độ 130 kt ngay cạnh DEP001 đang lăn vào đường CHC ở 5 kt.

**Nguyên nhân gốc.** Lệnh điều phối trong kịch bản:

```
ARR001 ATDIST 16.029200,108.202500,0.05 PCALL _KB5GEN_DEP_ENTER_RWY DEP001
```

Tàu đi được lệnh **vào đường CHC khi tàu đến chỉ còn cách ngưỡng 0,05 NM (93 m)** —
tức đúng thời điểm chạm bánh. Ở cấu hình 35L/35R song song, lệnh này **an toàn** vì
tàu đến ở trên 35L còn tàu đi ở trên 35R. Khi chuyển sang cấu hình một đường CHC,
lệnh này **không được sửa**, nên tàu đi vào đúng đường mà tàu đến đang hạ cánh.

Đây là lỗi kế thừa khi chuyển cấu hình, không phải lỗi ngẫu nhiên — nó lặp lại ở
mọi cặp ARR/DEP.

### Lỗi 2 — Hai tàu đi cùng vào đường CHC

Ngoài các cặp đến/đi, còn đo được những khoảng **hai tàu ĐI cùng trên 35R**:
DEP002+DEP003 (12 s, gần nhất 44 m), DEP006+DEP007 (11 s, 45 m),
DEP016+DEP017 (1 s, 69 m).

**Nguyên nhân gốc — hai đồng hồ không khớp nhau.**

Kịch bản dùng **hai mốc thời gian độc lập** cho cùng một cặp tàu bay:

* Tàu đi đẩy lùi theo **lịch cố định** `(i−1) × 300 s` tính từ thời điểm 0.
* Tàu đi chỉ được **vào đường CHC** khi tàu đến **cùng số thứ tự** chạm ngưỡng.

Hai mốc này chỉ khớp nếu tàu đến chạm bánh đúng lịch. Đo thực tế cho thấy **không**:

| Tàu đến | Chạm bánh thật | Lịch dự định | Lệch |
|---|---|---|---|
| ARR001 | 00:07:32 | 00:00:00 | **+452 s** |
| ARR002 | 00:11:34 | 00:05:00 | +394 s |
| ARR003 | 00:16:42 | 00:10:00 | +402 s |
| ARR005 | 00:27:07 | 00:20:00 | +427 s |
| ARR009 | 00:46:04 | 00:40:00 | +364 s |

Toàn bộ tàu đến chạm bánh **muộn hơn lịch từ 364 đến 452 giây** (trung bình +406 s).
Kịch bản **không có bước hiệu chuẩn** (`.calib.json`) như kịch bản tham chiếu, trong
khi hướng dẫn mục 4.3 đã ghi rõ phải hiệu chuẩn nếu cần tàu chạm bánh đúng mốc.

> **Đính chính một giả thuyết sai.** Ban đầu tôi cho rằng nguyên nhân là tàu đến hạ
> cánh **sai thứ tự**. Phép đo bác bỏ điều đó: **0/9 chuyến sai thứ tự** — thứ tự hạ
> cánh hoàn toàn đúng. Vấn đề không phải thứ tự mà là **độ trễ đồng loạt ~400 giây**
> làm luồng đến lệch pha khỏi luồng đi.

Hệ quả đo được: khi tàu đến chạm bánh muộn ~400 s, lệnh cho tàu đi vào đường CHC đến
lúc tàu đi **vẫn còn đang lăn trên đường lăn E**, chưa tới điểm chờ. Lệnh chỉ nối thêm
waypoint vào lộ trình, nên tàu đi **chạy thẳng vào đường CHC không dừng** — và hai tàu
đi liên tiếp dồn vào cùng một lúc:

| Tàu đi | Chạy đà | Cách chuyến trước |
|---|---|---|
| DEP002 | 00:18:31 | 589 s |
| DEP003 | 00:18:21 | **−10 s** (chạy đà **trước** DEP002) |
| DEP004 | 00:28:56 | 635 s |
| DEP005 | 00:28:46 | **−10 s** |
| DEP006 | 00:39:11 | 625 s |
| DEP007 | 00:39:01 | **−10 s** |

**4 cặp tàu đi cất cánh cách nhau dưới 60 giây**, ba cặp trong đó tàu số lớn hơn lại
cất cánh trước.

### Lỗi 3 — Xung đột trên không giữa hai tàu đi

9 cặp cảnh báo xung đột. Nặng nhất DEP002/DEP003 cách nhau **0,09 NM (167 m)** lúc
00:20:26, khi cả hai đã lên 3.000–3.400 ft.

Đây là **hệ quả trực tiếp của Lỗi 2**: hai tàu cất cánh cách nhau 15 giây trên cùng
một đường CHC rồi bay cùng hướng theo chuỗi SID, nên bám sát nhau suốt giai đoạn lấy
độ cao.

### Lỗi 4 — Hai tàu lăn xuyên qua nhau

9 cặp vi phạm cự ly lăn. Nặng nhất DEP002/DEP003 cách nhau **1 m** lúc 00:15:30
(yêu cầu tối thiểu 59 m), và DEP004/DEP005 **0 m** lúc 00:28:22 (yêu cầu 68 m).

Đo vị trí theo thời gian cho thấy DEP003 **đi xuyên qua** DEP002: lúc t=920 s DEP003
ở phía sau (dọc tim 136 m so với 60 m), đến t=940 s đã ở phía trước (19 m so với
59 m).

**Nguyên nhân gốc** — đúng bẫy đã ghi tại hướng dẫn mục 4.2: lệnh `MOVE` vô hiệu hoá
plugin tránh va chạm mặt đất (`surfacetaxi.py` cố ý không can thiệp vào tàu đang điều
khiển bằng `MOVE`). Khi cả hai tàu đều dùng `MOVE` thì **không ai nhường ai**, nên
xung đột phải được giải trong khâu lập lịch — kịch bản này chưa làm.

### Lỗi 5 — Chạy đà không bám tim đường CHC

Điểm bắt đầu chạy đà trong `_KB5GEN_DEP_ENTER_RWY.scn` là `16.030000, 108.202000`.
Đo lại theo `runway_centerlines.geojson`:

| Điểm trong chuỗi vào đường CHC | Dọc tim | **Lệch tim** | Vị trí |
|---|---|---|---|
| `16.029181, 108.202508` | 16,0 m | 0,1 m | trên đường CHC |
| `16.029200, 108.202500` (ngưỡng) | 18,2 m | −0,4 m | trên đường CHC |
| `16.030000, 108.202000` (**chạy đà**) | 113,2 m | **−41,2 m** | **ngoài đường CHC, 19 m ngoài mép** |

Hệ quả đo được trong mô phỏng: **cả 20/20 chuyến đi** đều chạy đà ra ngoài mép
đường CHC, lệch tim lớn nhất **46 m** — tức tàu bay bắt đầu chạy đà bên ngoài mặt
đường CHC rồi chạy chéo vào tim trong khi tăng tốc.

Con số **41,2 m** trùng khít với lỗi đã được ghi sẵn trong hướng dẫn mục 4.3:
*"Tọa độ kế thừa có thể sai. Điểm vào đường CHC lấy từ kịch bản cũ lệch tim 41,2 m."*
Lỗi này **đã được sửa** ở kịch bản tham chiếu `VVDN-XENKE-60MIN`, nhưng
`gen_vvdn_35r_only.py` (sinh ngày 11/8) vẫn mang nguyên tọa độ cũ.

**Ghi chú về phân định lỗi thật / lỗi tiêu chí.** Bản kiểm chứng đầu tiên gộp hiện
tượng này vào một mục "tàu bay bị trôi" và báo 158 lần — cách diễn đạt đó **sai bản
chất**. Sau khi tách thành hai phép đo riêng, kết quả rõ ràng hơn hẳn:

| Phép đo | Kết quả |
|---|---|
| Chạy đà bám tim đường CHC | **20/20 chuyến ra ngoài mép**, lệch tối đa 46 m |
| Trôi do khoảng trống giữa hai lệnh `MOVE` (ngưỡng 250 kt) | **0 lần** |

Nghĩa là toàn bộ 158 cảnh báo ban đầu đến từ **lệch tim**, không có lỗi trôi nào.

### Ghi nhận thêm — hạn chế đường lăn E

3 lần vi phạm: tàu code F (B748) ở trên đường lăn E trong khi tàu khác cất cánh.
Đo được đường lăn E chạy song song cách tim 35R **147–152 m** suốt chiều dài đường
CHC, và tuyến lăn ra của mọi tàu đi đều đi trên chính đường lăn này.

**Cần lưu ý khi đọc:** việc áp hạn chế cho code F là **cách hiểu chặt hơn** của dự án
— dự thảo MANOP không nhắc tới code F. Mục này đã được đánh dấu `can_xac_nhan: true`
trong tệp quy tắc.

---

## IV. Những mục đạt

| Mục | Kết quả |
|---|---|
| Cơ cấu đội tàu (đến và đi) | 14 MEDIUM + 6 HEAVY mỗi chiều, đúng hạn ngạch 70/30 |
| 35L thực sự đóng cửa | 0 toạ độ nào rơi vào vùng 35L — đúng thiết kế |
| Phân cách hai tàu hạ cánh liên tiếp | 19 cặp, nhỏ nhất **9,99 NM** (yêu cầu 3–5 NM) |
| Mọi chuyến đến chạm bánh được | 20/20 |
| Mọi chuyến đi rời mặt đất được | 20/20 |
| Thời gian thoát ly đường CHC | lâu nhất **83 s** (giới hạn 100 s) |
| Mọi chuyến đến lăn về tới bến | 20/20 |
| Không có tàu bay bị trôi do khoảng trống lệnh `MOVE` | 0 lần |
| Bảng chiều dài thân khớp giá trị nhúng trong `.scn` | 20/20 |

Tổng hợp: **19 mục kiểm chứng — 11 đạt, 5 không đạt, 3 mục chỉ báo cáo số liệu.**

Phân cách hạ cánh dư rất nhiều so với yêu cầu — hệ quả của nhịp 300 s/chuyến. Điều
này cho thấy **lỗi của kịch bản không nằm ở mật độ** mà nằm ở cơ chế điều phối tàu đi
vào đường CHC.

---

## V. Khoảng trống quy định cần Tổng công ty chốt

Tình huống đặc trưng nhất của khai thác một đường CHC — **tàu đi xen giữa hai tàu
đến** — lại chưa có ngưỡng định lượng.

Dự thảo MANOP quy định: giãn cách tối thiểu giữa các tàu hạ cánh liên tiếp *"có thể
là 8 NM… nếu có tàu bay khởi hành xen giữa hai tàu bay hạ cánh này thì phải gia tăng
giãn cách cần thiết này một cách thích hợp"* — **không cho con số**.

Vì vậy mục này chỉ **đo và báo cáo**, không chấm đạt/không đạt (chấm điểm khi không có
ngưỡng là bịa ra tiêu chí):

> 11/19 cặp tàu đến có tàu đi xen giữa. Giãn cách giữa hai tàu đến khi đó: nhỏ nhất
> **9,99 NM**, lớn nhất 17,47 NM, trung bình 13,30 NM; cách nhau về thời gian
> 214–362 s.

---

## VI. Năng lực đo được

> 20 chuyến đến + 20 chuyến đi = **40 lần sử dụng đường CHC trong 1,67 giờ
> = 23,9 lần/giờ**.

**Con số này chưa dùng được làm năng lực công bố**, vì nó đạt được bằng một kịch bản
đang có xâm nhập đường CHC. Sau khi sửa Lỗi 1 (tàu đi chỉ được vào đường CHC sau khi
tàu đến đã thoát ly hoàn toàn), nhịp thực tế sẽ **giãn ra** và năng lực sẽ thấp hơn.
Cần chạy lại sau khi sửa mới có số liệu dùng được.

---

## VII. Kiến nghị xử lý

1. **Sửa điều kiện thả tàu đi vào đường CHC** — thay `ATDIST` theo vị trí tàu đến
   bằng điều kiện **tàu đến đã thoát ly hoàn toàn khỏi 35R**. Đây là điều kiện tối
   thiểu để kịch bản phản ánh đúng quy định của MANOP.
2. **Sửa toạ độ điểm bắt đầu chạy đà** về đúng tim 35R (lỗi đã biết, hướng dẫn mục
   4.3, đã có cách sửa ở kịch bản tham chiếu).
3. **Bổ sung bước hiệu chuẩn** (`.calib.json`) như kịch bản tham chiếu, để tàu đến
   chạm bánh đúng mốc thiết kế thay vì muộn đồng loạt ~400 s. Kèm theo đó, **ràng buộc
   tàu đi phải thực sự dừng tại điểm chờ** trước khi nhận lệnh vào đường CHC — hiện
   lệnh chỉ nối thêm waypoint nên tàu chạy thẳng vào đường CHC không dừng.
4. **Giải xung đột lăn trong khâu lập lịch** theo quy tắc ưu tiên của
   `surfacetaxi.py` (tàu còn quãng đường tới đích ngắn hơn được đi trước), vì `MOVE`
   vô hiệu hoá plugin tránh va chạm.
5. **Chốt ngưỡng giãn cách** cho trường hợp tàu đi xen giữa hai tàu đến trên một
   đường CHC (Mục V).
6. Sau khi sửa 1–4, **chạy lại toàn bộ kiểm chứng** rồi mới dùng số liệu năng lực.

---

## VIII. Giới hạn của báo cáo

- Cả hai văn bản nguồn trong nước (dự thảo *Phương thức 2 đường CHC song song Đà Nẵng*
  24/7/2026 và dự thảo *MANOP APP/TWR Đà Nẵng*) đều là **dự thảo, chưa ký ban hành**.
  Kết quả chỉ có giá trị tham khảo kỹ thuật.
- Kịch bản mô phỏng điều kiện thời tiết tốt, đường CHC khô, ban ngày. Chưa mô phỏng
  tầm nhìn hạn chế hoặc đường CHC ướt — hai yếu tố làm tăng thời gian chiếm dụng
  đường CHC và giảm năng lực.
- Cơ cấu đội tàu cố định 70/30 với seed cố định; thay đổi cơ cấu sẽ đổi kết quả phân
  cách nhiễu động.
- Kịch bản chưa theo quy ước đặt tên của dự án (`VVDN-35R-ONLY` theo
  `HUONG_DAN_TAO_KICH_BAN.md` mục 3.1); giữ nguyên tên cũ `VVDN_35R_ONLY` để không
  phá vỡ tham chiếu đang có.

---

## IX. Tệp liên quan và cách tái lập

| Tệp | Vai trò |
|---|---|
| `gen_vvdn_35r_only.py` | Trình sinh kịch bản, seed cố định 20260811 |
| `vvdn_35r_only_rules.json` | Quy tắc phân cách, ghi điều khoản nguồn và các giá trị cần xác nhận |
| `_verify_vvdn_35r_only.py` | Kiểm chứng độc lập, chạy mô phỏng headless |
| `VVDN_35R_ONLY/VVDN_35R_ONLY.verify.json` | Kết quả dạng máy đọc — nguồn số liệu của báo cáo |
| `_baocao_vvdn_35r_only_docx.js` | Xuất báo cáo Word từ tệp kết quả trên |

```bash
cd "FTS Server/scenario"
.venv/Scripts/python.exe _verify_vvdn_35r_only.py --static   # kiểm tra nhanh
.venv/Scripts/python.exe _verify_vvdn_35r_only.py            # đầy đủ, có chạy mô phỏng
node _baocao_vvdn_35r_only_docx.js                           # xuất báo cáo Word
```
