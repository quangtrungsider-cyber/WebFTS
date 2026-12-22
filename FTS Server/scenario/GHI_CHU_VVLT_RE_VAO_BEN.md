# Việc còn treo — cú rẽ 155° khi tàu đến vào bến 2 (VVLT-2CAP)

**Trạng thái**: kịch bản `VVLT-2CAP-LT754-23R23L` đang **9/9 mục kiểm chứng ĐẠT**
(commit `573c8ef`). Cú rẽ này **không làm hỏng mục kiểm nào** — nó chỉ xấu khi
nhìn trên bản đồ. Đừng vì sửa nó mà làm hỏng chỉ số khác.

## Hiện tượng
Tàu đến vào **bến 2** có một cú rẽ **155°** tại `N_TXL_D29_E` — chỗ quay từ bãi
lăn vào vị trí đỗ. Bến 6 không bị (góc rẽ lớn nhất 91°).

## Ba cách ĐÃ THỬ và đều thất bại — đừng thử lại

| Cách | Kết quả |
|---|---|
| Chọn đầu bãi lăn gần **lối vào** nhất | bến 2 quay ngoắt **180°** tại `_M` |
| Chọn đầu bãi lăn gần **chân vuông góc** nhất | hết 180° ở `_M`, còn **155°** ở `_E` |
| Thêm sắp nút TWY B theo **hình chiếu** | hết quay ngoắt tại D26, nhưng lệch tim tăng **26,4 → 55,7 m**, mục 9 KHÔNG ĐẠT |

Cách thứ ba có giá trị riêng (bỏ được đoạn B10 → D26 → D28 đi ngược rồi quay
lại), nhưng đổi lấy sai lệch lớn hơn nên đã hoàn tác.

## Gốc rễ — đã chứng minh bằng số liệu
Mạng định tuyến tả **mỗi bãi lăn bằng đúng hai nút** (`N_TXL_<lan>_M` và `_E`)
cách nhau hàng trăm mét. Với mô hình thô như vậy, mọi thuật toán chiếu đều phải
đẻ ra một cú rẽ gắt ở đâu đó.

Bằng chứng (chạy `tools/sinh_vach_dan_ben_vvlt.py`):
- **17/28 bến** không suy được vạch dẫn — chân vuông góc rơi ra ngoài đoạn bãi lăn
- **11 bến** còn lại ra vạch dài **85–206 m** (TB 156 m), trong khi vạch dẫn thật
  thường chỉ **50–80 m** — sai gấp 2–3 lần

Số liệu cụ thể cho bến 2: chân vuông góc cách `_E` **64 m** nhưng cách `_M`
**411 m**; `N_D_D29` cách chân vuông góc **790 m**.

## Hướng xử lý đúng
**Chờ dữ liệu vạch dẫn vào bến thật** từ đơn vị thiết kế. Bộ dữ liệu VVLT hiện
KHÔNG có (đã kiểm 22/12/2026):
- `gates.geojson` — 28 bến nhưng chỉ là **điểm**
- `ground_markings.geojson` — chỉ có lề/dải/RESA/vạch đường CHC
- `routing_network.json` — **0/78 cạnh** nối vào bến

Khi có lớp đó, đoạn vào bến chỉ là **đọc và bám**, không phải suy diễn — và cả
ba vấn đề hình học vào bến (cắt chéo, vạch dẫn 200 m, rẽ gắt) sẽ hết cùng lúc.

Hồ sơ kiến nghị kèm số liệu: `routing_stand_leadin_SUY_DIEN.json` (commit
`573c8ef`) — dùng làm căn cứ làm việc với đơn vị thiết kế, **không dùng cho
kịch bản khai thác**.

## Nếu buộc phải sửa trước khi có dữ liệu
Cách duy nhất chưa thử: **chèn thêm nút trung gian trên bãi lăn** (chia đoạn
`_M`–`_E` thành nhiều đoạn con) để tàu bám sát tim bãi lăn hơn trước khi quay
vào bến. Nhưng đó cũng là suy diễn hình học — phải gắn `can_xac_nhan: true` và
ghi rõ trong báo cáo, giống cách đã làm với tệp vạch dẫn suy diễn.

**Tiêu chí nghiệm thu**: góc rẽ lớn nhất trên cả hai tuyến vào bến **dưới 120°**
VÀ mục kiểm 9 (lệch tim) **không tệ hơn 26,4 m**. Thiếu một trong hai thì chưa
phải là sửa xong.
