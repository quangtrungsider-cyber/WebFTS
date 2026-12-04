# Báo cáo kiểm chứng — VVDN-35L-ONLY-60MIN

**Kịch bản:** 15 cặp tàu bay cất/hạ cánh liên tiếp trong **60 phút**, chỉ dùng đường CHC 35L
**Ngày:** 05/12/2026 · **Nhánh:** `kich-ban/vvdn-35l-2cap` · **Seed:** 20261204

> Kịch bản này **nhân bản đúng quy luật, giãn cách và logic xử lý xung đột** của
> `VVDN-35L-ONLY-2CAP`. Không đổi một tham số nghiệp vụ nào. Phần mô tả quy trình, nguồn
> dữ liệu và các lỗi engine đã xử lý: xem [BaoCao_KiemChung_VVDN_35L_2Cap.md](BaoCao_KiemChung_VVDN_35L_2Cap.md).
> Báo cáo này chỉ nêu những gì **khác** và những gì **chỉ lộ ra ở quy mô 15 cặp**.

---

## I. Kết quả

> **20 mục: 19 ĐẠT, 0 KHÔNG ĐẠT, 1 mục số liệu.**

| | Đo được |
|---|---|
| Quy mô | **30 tàu bay** (15 đến + 15 đi), tệp 337 KB |
| Giãn cách tàu đến / tàu đi | **240 s** đều, kiểm **mọi** khoảng liên tiếp |
| Lineup lệch tim 35L | **0,37 m** — cả 15/15 tàu |
| Chạy đà sau khi đuôi tàu đến vượt mốc | **+31 s** — cả 15/15 cặp (yêu cầu ≥ 30 s) |
| Leo tới mực bay cuối SID | **15 000 ft** — cả 15/15 tàu |
| Chiếm dụng 35L của tàu đến | 52 s (lối G4) / 71 s (lối G6), đều đặn |
| Xung đột mặt đất | **0 cặp** |
| Hai tàu cùng chạy trên 35L | **không lúc nào** |

---

## II. Nhánh lộ trình D — lần đầu được kiểm chứng

Trong kịch bản 2 cặp, nhánh đổi lộ trình D **không bao giờ kích hoạt**, nên báo cáo trước
ghi rõ là *"cài đặt đầy đủ nhưng chưa được kiểm chứng"*. Ở quy mô 15 cặp nó chạy thật:

| Tàu đi dùng tuyến E | Tàu đi **đổi sang tuyến D** |
|---|---|
| VN201, 202, 204, 206, 208, 210, 212, 214 | **VN203, 205, 207, 209, 211, 213, 215** (7/15) |

**Quy luật:** mọi tàu đi **lẻ từ số 3 trở đi** đều phải đổi tuyến. Nguyên nhân: chúng rời
bến 26 đúng lúc tàu đến thoát ly qua **G4** đang lăn ngược về bến 26 — hai chiều đối đầu
trên cùng đoạn đường lăn E.

**Khoảng cách khi phát hiện đối đầu: 6 m** (ngưỡng phân cách mặt đất 64,5 m). Phép kiểm
chạy trên chính chuỗi vị trí sẽ phát ra bằng lệnh MOVE, không ước lượng.

Kết quả: sau khi đổi tuyến, **B3 vẫn 0 cặp xung đột mặt đất** — nhánh D hoạt động đúng.

---

## III. Mục B7 — số liệu bãi đỗ, KHÔNG phải kết luận

**Quyết định của người dùng (05/12/2026):** giữ nguyên thiết kế dùng chung bến 26 và 11
như kịch bản 2 cặp, **đo và báo cáo** điểm nghẽn thay vì tự đổi sang luân phiên nhiều bến.

Vì vậy B7 được chấm là **mục số liệu**, không đạt/không đạt — xung đột bến ở đây là kết
quả **cần đo**, không phải lỗi kịch bản.

**Số đo:**

```
0 cặp tàu cùng ở trong 100 m quanh bến 26, tổng 0 s.
NHƯNG tàu đến chỉ ở bến trung bình 50 s rồi bị xoá khỏi mô phỏng.
Khe hẹp nhất giữa lúc tàu đến rời bến và tàu đi kế tiếp xuất hiện: 1 s.
```

**Phải đọc đúng con số này.** "0 cặp chồng nhau" **không có nghĩa bãi đỗ không nghẽn**:

| Tàu đến | Ở bến 26 | Tàu đi kế tiếp xuất hiện | Cách nhau |
|---|---|---|---|
| VN101 | 700 → 742 s | VN204 lúc 743 s | **1 giây** |
| VN103 | 1 180 → 1 222 s | VN206 lúc 1 223 s | **1 giây** |
| VN105 | 1 660 → 1 702 s | VN208 lúc 1 703 s | **1 giây** |

Mỗi tàu đến chỉ tồn tại ở bến khoảng **42–50 giây** rồi bị lệnh `DEL` xoá. Thực tế một
A321 đậu tại bến hàng chục phút để quay đầu. Mô hình hiện tại **che mất** điểm nghẽn.

**Để đo thật điểm nghẽn bãi đỗ cần thêm một tham số chưa có:** thời gian quay đầu tối
thiểu của A321 tại VVDN. Khi có con số đó, tàu đến sẽ đậu đúng thời gian thật và xung đột
bến sẽ lộ ra. **Không tự điền** vì đó là tham số khai thác.

---

## IV. Cách tổ chức: một bộ mã, hai kịch bản

Không nhân bản generator. Cả ba script nhận đối số `--rules=<tệp>`; hai kịch bản chỉ khác
nhau ở tệp quy tắc:

| | `vvdn_35l_2cap_rules.json` | `vvdn_35l_60min_rules.json` |
|---|---|---|
| `ten_kich_ban` | VVDN-35L-ONLY-2CAP | VVDN-35L-ONLY-60MIN |
| `so_cap_tau_bay` | 2 | **15** |
| Mọi tham số nghiệp vụ khác | — | **giống hệt** |

Đã kiểm lại kịch bản 2 cặp **không bị hỏng** sau khi tham số hoá.

**Ba chỗ gán cứng cho 2 cặp đã phải sửa:**

1. `A1` kiểm số tàu — nay đọc `so_cap_tau_bay`
2. `A3`/`A4` giãn cách — trước chỉ kiểm **khoảng đầu tiên**; nay kiểm **mọi khoảng liên
   tiếp** và báo khoảng lệch nhất
3. Hàm `sinh()` trong script hiệu chuẩn **không truyền tiếp `--rules`** cho generator.
   Lỗi này nguy hiểm vì **không làm chương trình chết**: hiệu chuẩn sẽ đo kịch bản 60 phút
   trong khi generator sinh ra bản 2 cặp mặc định — đo một đằng, sinh một nẻo.

---

## V. Các mục CẦN XÁC NHẬN

Kế thừa nguyên vẹn từ kịch bản 2 cặp (xem báo cáo gốc, mục V):

- **Cao độ SID BUNTA 2G** — FL150 là giá trị người dùng chỉ định, **không trích AIP**
- **ILS U và ILS V** dùng chung một chuỗi điểm đã số hoá
- **Toạ độ chuỗi thoát ly bản 40** ghi 4 chữ số thập phân (~11 m)

Thêm ở kịch bản này:

- **Thời gian quay đầu tại bến** — chưa có, nên không đo được điểm nghẽn bãi đỗ (mục III)
- **Năng lực 30 lượt/giờ trên một đường CHC** — kịch bản chỉ mô phỏng theo giãn cách 240 s
  do người dùng chỉ định; **không đối chiếu** với năng lực công bố của VVDN

---

## VI. Cách tái lập

```bash
cd "FTS Server/scenario"
R=--rules=vvdn_35l_60min_rules.json
../../.venv/Scripts/python.exe _calib_vvdn_35l_2cap.py  $R   # hiệu chuẩn (hội tụ 2 vòng)
../../.venv/Scripts/python.exe _verify_vvdn_35l_2cap.py $R --static
../../.venv/Scripts/python.exe _verify_vvdn_35l_2cap.py $R   # đầy đủ, có mô phỏng
```

Bỏ `$R` để chạy kịch bản 2 cặp.
