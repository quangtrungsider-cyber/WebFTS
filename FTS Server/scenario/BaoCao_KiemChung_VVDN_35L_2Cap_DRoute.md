# Báo cáo kiểm chứng — VVDN-35L-ONLY-2CAP-DROUTE

**Biến thể kiểm chứng nhánh lộ trình D** của kịch bản `VVDN-35L-ONLY-2CAP`
**Ngày:** 05/12/2026 · **Nhánh:** `kich-ban/vvdn-35l-2cap` · **Seed:** 20261204

---

## I. Kết quả

> **21/21 mục ĐẠT, 0 không đạt, 1 mục số liệu (B11 — CẦN XÁC NHẬN)** — kiểm chứng độc lập, có chạy mô phỏng thật.

| | Yêu cầu | Đo được trong mô phỏng |
|---|---|---|
| Tàu đi đổi sang tuyến D khi tính ra đối đầu trên đoạn E | có | **VN202 lăn tuyến D** — qua cả 4 điểm D theo đúng thứ tự, lệch lớn nhất **1,7 m** |
| Đối đầu trên đoạn E (`16.049407 → 16.052437`) | không được | **không lần nào** |
| Xung đột trên cùng đường lăn (< 64,5 m) | 0 | **0 cặp** |
| Đi qua nhau trên hai đường lăn song song E/D | — | **62,2 m** tâm–tâm, khoảng hở đầu cánh **26,3 m**, trong **4 giây** (B11) |
| Giãn cách hai tàu đến tại CADAS | 570 s | **570 s** |
| Giãn cách hai tàu đi khi rời bến | 570 s | **570 s** |
| Chạy đà sau khi đuôi tàu đến vượt mốc thoát ly | ≥ 30 s | **+31 s** (cả hai cặp) |

Bản gốc 4 phút chạy lại với bộ kiểm chứng mới: **21/21 ĐẠT** (B11: không có lần đi qua nhau nào; B10: cả hai tàu đi dùng tuyến E).

---

## II. Vì sao cần biến thể này

Với giãn cách 4 phút của bản gốc, tàu đi và tàu đến **không bao giờ** gặp nhau trên đoạn
E, nên nhánh D chưa từng chạy trong mô phỏng. Biến thể này chỉ đổi **một** tham số:
giãn cách hai tàu đến và hai tàu đi **240 s → 570 s**. Mọi tham số khác giữ nguyên.

**Cách chọn 570 s:** quét giãn cách bằng chính hàm `lap_lich()` của generator. Nhánh D
kích hoạt cho VN202 (đối đầu VN101 đang lăn về bến 26) khi giãn cách nằm trong
**530–610 s**; chọn 570 s ở giữa khoảng để kết quả không đổi khi hiệu chuẩn lệch vài giây.

> **570 s không phải giãn cách khai thác** — đó là tham số đưa hai tàu vào đúng tình huống
> mà quy tắc nhánh D mô tả. Giãn cách khai thác vẫn là 4 phút (bản gốc).

Lịch: VN202 rời bến 09:30, nếu đi tuyến E sẽ đối đầu VN101 lúc **10:37, cách nhau 2 m**
→ đổi sang tuyến D.

---

## III. Các lỗi phát hiện được khi nhánh D lần đầu chạy

### 3.1. Giãn cách tàu đến bị đẩy lệch theo tuyến của tàu đi (lỗi generator)

**Triệu chứng:** A3 đo được **572 s** thay vì 540 s (lần thử đầu với giãn cách 540 s).

**Nguyên nhân:** mốc chạm bánh của tàu đến *i* được neo vào thời gian lăn ra của **tàu đi *i***.
Tuyến D dài hơn E **32 s** (448 s so với 416 s) nên khi VN202 đổi sang D thì VN102 cũng bị đẩy
muộn 32 s. Yêu cầu cố định **cả hai** giãn cách. Lỗi ẩn suốt thời gian nhánh D chưa kích hoạt.

**Cách sửa** (`dung_lich()` trong `_gen_vvdn_35l_2cap.py`): hai giãn cách đều lấy đúng từ
file quy tắc; chênh lệch độ dài tuyến được **thời gian chờ ở điểm chờ** hấp thụ. Mốc chung
lấy theo tàu đi cần nhiều thời gian nhất, để mọi tàu đi vẫn tới điểm chờ trước khi tàu đến
qua thềm ít nhất 60 s như cũ. Ở biến thể này VN201 chờ **97 s** thay vì 65 s.

**Hồi quy:** `VVDN-35L-ONLY-2CAP.scn` và `VVDN-35L-ONLY-60MIN.scn` sinh lại **giống hệt từng
byte** (SHA-256 không đổi) — vì khi mọi tàu đi cùng tuyến thì phép tính trùng với bản cũ.

### 3.2. Chọn tuyến E/D phải lặp đến khi hội tụ

Đổi tuyến làm dời mốc chung, nên lý do đổi tuyến ở vòng trước có thể không còn đúng với lịch
cuối. Nay mỗi vòng xét lại **mọi** tàu đi; hội tụ = kết quả chọn tuyến trùng với chính lịch
sinh ra nó.

**Vùng không hội tụ — 500–520 s:** đi E thì đối đầu → đổi D → lịch dời 32 s → đi E lại hết
đối đầu → quay về E. Generator **dừng và báo lỗi** ở vùng này thay vì âm thầm chọn bừa.

### 3.3. Bộ kiểm chứng cũ không chứng minh được tàu thật sự lăn tuyến D

A8 chỉ đo lệch tim đường lăn (tuyến E hay D đều nằm trên tim), B3 chỉ đo khoảng cách. Nếu
tàu vẫn lăn tuyến E mà tình cờ không chạm nhau thì cả 20 mục vẫn ĐẠT. Đã thêm **B10**:
đo trên quỹ đạo mô phỏng, toạ độ đọc thẳng từ file quy tắc, không gọi generator —
(1) không lúc nào tàu đi và tàu đến cùng ở trên đoạn E và **ngược chiều nhau**;
(2) phân loại tuyến từng tàu đi theo các điểm nó thực sự đi qua (≤ 15 m, đúng thứ tự).

### 3.4. Tuyến D không tự giải được xung đột theo ngưỡng 64,5 m

Lượt mô phỏng đầu báo **B3 KHÔNG ĐẠT: 62,2 m** giữa VN101 và VN202. Đo từng mẫu: VN101 nằm
**đúng tim E** (lệch 0,0 m), VN202 **đúng tim D** (0,0–0,1 m), hai đoạn song song (cùng
hướng 172°). 62,2 m chính là **khoảng cách hai tim đường lăn E và D**.

Ngưỡng 64,5 m lấy từ plugin `surfacetaxi.py`, plugin này đo tâm–tâm theo đường thẳng, không
phân biệt chung hay khác đường lăn. Đã đo xem có chỗ nào để chờ nhường không:

| Phương án | Đo được | Kết luận |
|---|---|---|
| VN202 chờ trên tuyến D | Bến 26: **0 m** (là đích của VN101) · Nhập D: **2,4 m** · cả đoạn D song song: **~62 m** · điểm đủ xa đầu tiên (79,6 m) nằm **phía nam nút E4** | Không có chỗ chờ |
| VN101 chờ trước khi nhập E | Quãng duy nhất đủ xa tuyến D nằm **40–60 m phía đông tim 35R** — chưa qua vạch dừng chờ phía đông (93 m); dừng giữa hai CHC thì chặn 35L lúc VN201 chạy đà | Không có chỗ chờ sạch |

**Người dùng quyết định (05/12/2026): chấp nhận hai tàu đi qua nhau trên hai đường lăn song
song.** B3 tách làm hai:

- **B3** — xung đột trên **cùng** đường lăn, ngưỡng 64,5 m giữ nguyên, chấm ĐẠT/KHÔNG.
- **B11** — đi qua nhau trên hai đường lăn song song (khác tên, mỗi tàu lệch tim ≤ 7,5 m, hai
  đoạn lệch ≤ 15°, khoảng hở đầu cánh dương). **Chỉ báo số liệu**, không chấm.

---

## IV. Các mục CẦN XÁC NHẬN (bổ sung so với báo cáo gốc)

| Mục | Nội dung |
|---|---|
| **Ngưỡng khoảng hở đầu cánh khi đi qua nhau trên hai đường lăn song song** | Kịch bản đo được **26,3 m** (sải cánh A321 35,8 m, tim E–D cách 62,2 m). **Chưa có ngưỡng trích từ văn bản** (Annex 14 / MANOP / quy định khai thác sân bay) nên B11 chỉ báo số liệu. Khi có ngưỡng, cần bổ sung vào file quy tắc và chuyển B11 thành mục chấm điểm. |
| **Sải cánh A321 = 35,8 m** | Lấy từ `vvdn_xenke_rules.json` (nguồn: Annex 14 Bảng 1-1 + tài liệu nhà sản xuất) — không phải giá trị mới. |
| **Vùng 500–520 s không hội tụ** | Quy tắc nhánh D chưa nói phải làm gì khi đổi tuyến làm mất chính lý do đổi tuyến. Generator dừng báo lỗi; cần người dùng chọn chính sách nếu muốn dùng giãn cách trong vùng này. |

Các mục CẦN XÁC NHẬN của báo cáo gốc (FL150 cuối SID, ILS V dùng chung hình học, toạ độ
chuỗi thoát ly 4 chữ số) vẫn giữ nguyên.

---

## V. Cách tái lập

```bash
cd "FTS Server/scenario"
../../.venv/Scripts/python.exe _calib_vvdn_35l_2cap.py  --rules=vvdn_35l_2cap_droute_rules.json   # hội tụ 1 vòng
../../.venv/Scripts/python.exe _verify_vvdn_35l_2cap.py --rules=vvdn_35l_2cap_droute_rules.json --static
../../.venv/Scripts/python.exe _verify_vvdn_35l_2cap.py --rules=vvdn_35l_2cap_droute_rules.json
```

| Tệp | Vai trò |
|---|---|
| `vvdn_35l_2cap_droute_rules.json` | Quy tắc biến thể (chỉ khác giãn cách; mục `_bien_the` ghi lý do) |
| `VVDN-35L-ONLY-2CAP-DROUTE.scn` | Kịch bản (46,1 KB, 790 lệnh, 4 tàu bay) |
| `VVDN-35L-ONLY-2CAP-DROUTE.calib.json` | Bảng hiệu chuẩn — đo lại bằng mô phỏng, **trùng khớp** bản gốc |
| `_gen_vvdn_35l_2cap.py` | Generator dùng chung (đã sửa mục 3.1, 3.2) |
| `_verify_vvdn_35l_2cap.py` | Kiểm chứng dùng chung, nay **22 mục** (thêm B10, B11; B3 tách phạm vi) |
