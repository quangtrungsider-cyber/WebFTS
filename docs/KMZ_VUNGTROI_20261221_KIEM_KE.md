# Kiểm kê bộ dữ liệu vùng trời và phương thức bay — bản 21/12/2026

> Mọi con số trong tài liệu này do `FTS Server/tools/kiem_ke_kmz_vungtroi_20261221.py` **đếm từ chính các tệp đã giải nén**, không gõ tay. Chạy lại script là tái lập được.

## 1. Nguồn

| Hạng mục | Nội dung |
|---|---|
| Tệp gốc | `D:/OneDrive - Tong cong ty Quan ly bay Viet Nam - Cong ty TNHH/Ban ATCLAN/Đánh giá SDVT/2026.12.21 DỮ LIỆU VÙNG TRỜI, PHƯƠNG THỨC BAY.kmz` |
| Ngày ban hành | 21/12/2026 |
| Trạng thái | **Chỉ đọc.** Script không sửa, không di chuyển tệp gốc. |
| Thư mục kết xuất | `FTS Server/data/vungtroi_20261221/` — 10 tệp GeoJSON |
| Tổng số vùng đã tách | **1.677** |

**Bẫy khi đọc tệp gốc (đã xử lý):** `doc.kml` giải nén ra khoảng 120 MB và `iterparse` báo `ParseError: unbound prefix` — bản xuất Google Earth dùng tiền tố `gx:` mà **không khai báo namespace**. Bộ nạp chèn `xmlns:gx="http://www.google.com/kml/ext/2.2"` vào thẻ `<kml>` rồi phân tích **theo luồng**, không nạp cả cây vào bộ nhớ.

## 2. Kiểm kê theo tệp kết xuất

| Tệp | Số vùng | Dung lượng (KB) | Có ghi giới hạn cao | Phân loại | Dạng hình học |
|---|---:|---:|---:|---|---|
| `ctr_tma_chuan.geojson` | 30 | 878 | 30/30 | None 30 | Polygon 30 |
| `duong_hang_khong.geojson` | 479 | 795 | 0/479 | KHAC 479 | LineString 291, Point 188 |
| `hanh_lang_bay.geojson` | 279 | 4.375 | 0/279 | KHAC 279 | Polygon 279 |
| `khu_cho.geojson` | 707 | 2.893 | 0/707 | KHAC 707 | LineString 494, Polygon 108, Point 105 |
| `khu_vuc_prd.geojson` | 74 | 929 | 0/74 | KHAC 74 | Polygon 74 |
| `vungtroi_duong_dai.geojson` | 24 | 1.824 | 23/24 | KHAC 23, CTL 1 | Polygon 24 |
| `vungtroi_san_bay.geojson` | 42 | 1.340 | 19/42 | CTR 23, KHAC 13, TMA 6 | Polygon 33, LineString 7, MultiLineString 2 |
| `vungtroi_san_bay_ctr.geojson` | 23 | 627 | 16/23 | CTR 23 | Polygon 18, LineString 5 |
| `vungtroi_san_bay_khac.geojson` | 13 | 465 | 1/13 | KHAC 13 | Polygon 10, MultiLineString 2, LineString 1 |
| `vungtroi_san_bay_tma.geojson` | 6 | 249 | 2/6 | TMA 6 | Polygon 5, LineString 1 |

> Giới hạn cao **giữ nguyên đơn vị gốc** trong `san_goc` / `san_don_vi` / `tran_goc` / `tran_don_vi`; `san_ft` / `tran_ft` là bản quy ra ft (1 m = 3,28084 ft, FL = ×100 ft). Cao độ trong toạ độ KML đã bỏ vì đó là cao độ **đường vẽ**, không phải giới hạn vùng trời.

## 3. So sánh với nguồn cũ

| Hạng mục | Số lượng |
|---|---:|
| Tên vùng chỉ có ở **nguồn cũ** (mất) | 40 |
| Tên vùng chỉ có ở **nguồn mới** | 5 |
| Tên vùng **trùng tên** ở cả hai | 25 |

> Đối chiếu trên **chuỗi tên**, nên hai vùng cùng hình học nhưng khác cách viết tên sẽ bị đếm thành "mất" + "mới". Phép đối chiếu quyết định là **dấu vân tay hình học** mà bộ tính ATWI thực hiện khi gán vùng về cơ sở — kết quả của phép đó nằm ở mục 4.

<details><summary>Danh sách tên chỉ có ở nguồn cũ</summary>

- ARR LT 3500FT
- ARR LT 5500FT
- ARR LT 6500FT
- ARR TSN 11500
- ARR TSN 12500FT
- ARR TSN 5500FT
- ARR TSN 8500FT
- ARR TSN 9500FT
- Buôn Ma Thuột - CTR
- CTR KIÊN GIANG
- Cam Ranh - CTR
- Cam Ranh - TMA (APP)
- Chu Lai - CTR
- Cần Thơ - CTR
- Liên Khương - CTR
- Long Thành - CTR
- Nội Bài - CTR
- Nội Bài - TMA
- Phù Cát - CTR
- Phú Bài - CTR
- Phú Quốc - CTR
- Phú Quốc - TMA
- Pleiku - CTR
- Style2
- Style6
- TMA CRA
- TMA PHU QUOC
- TMA VINH
- TSN - Long Thành - TMA
- TSN ARR PMS RWY07 2000-12000ft
- TSN ARR PMS RWY07 2000-8000ft
- TSN ARR PMS RWY25 2000-11000ft
- TSN ARR PMS RWY25 2000-5000ft
- TSN ARR PMS RWY25 2000-9000ft
- Tuy Hoà - CTR
- Tân Sơn Nhất - CTR
- Đà Nẵng - CTL
- Đà Nẵng - CTR
- Đà Nẵng - TMA
- Đồng Hới - CTR

</details>

<details><summary>Danh sách tên chỉ có ở nguồn mới</summary>

- CTR CÀ MAU (Hiệu lực đến 00h00 26/12/2026)
- CTR RẠCH GIÁ
- CTR VINH
- TMA CAM RANH
- TMA PHÚ QUỐC

</details>

## 4. Ảnh hưởng lên kết quả ATWI

So sánh hai lần chạy **cùng một mã, chỉ khác tham số `--bo-vung-troi`**: `atwi_thang11_nguon_cu_doi_chung` (nguồn cũ) so với `atwi_thang11_kmz1221` (nguồn 21/12/2026).

| Hạng mục | Kết quả |
|---|---|
| Đơn vị **mới tính được** | `VVDN-APP` |
| Đơn vị **mất** | `VVCI`, `VVRG`, `VVVD` |
| Đơn vị **đổi mức tải** | 0 |

## 5. Ba mâu thuẫn cần nguồn mới giải — kết quả

| # | Mâu thuẫn | Nguồn mới giải được chưa |
|---:|---|---|
| 1 | **Đà Nẵng đảo vai TMA/CTR.** Ở nguồn cũ, TMA (8,1 NM) nằm trọn trong CTR (32,4 NM) — ngược với 4 sân còn lại — nên VVDN-APP được **0 mẫu** | **Giải được.** VVDN-APP nay nhận **7.162 mẫu**. **Nhưng nguồn mới TỰ MÂU THUẪN**: tên placemark ghi `TMA ĐÀ NẴNG` trong khi thuộc tính `Name_Txt` ghi `CTR ĐÀ NẴNG`. Bộ tính đang theo tên placemark (`--danang kmz`); đổi bằng `--danang aip`. `can_xac_nhan = true`. |
| 2 | **"CTL Đà Nẵng"** 103,1 NM SFC–FL245 phủ trọn CTR Phú Bài / Chu Lai / Phù Cát / Pleiku — tiếp cận hay đường dài? | **Nguồn mới xếp nó vào nhóm vùng trời đường dài** (1 vùng loại `CTL` trong `vungtroi_duong_dai.geojson`). Bộ tính ATWI **không** dùng vùng này làm ranh giới cơ sở nào, nên con số không đổi. Vai trò khai thác của nó **vẫn cần đơn vị xác nhận**. |
| 3 | **Phân khu ACC Hà Nội**: AIP chỉ có 4 LineString không khép kín, phải mượn KMZ tháng 4 tự gắn nhãn *Non-operational* | **Giải được.** Nguồn 21/12 có đa giác khép kín từ nguồn chính thức cho 4 phân khu. Đối chiếu dấu vân tay hình học: đa giác mới **trùng khớp** với đa giác đã dùng, nên số liệu bản trước vẫn đứng vững — điểm khác là nay đã có nguồn chính thức để viện dẫn. |

### Cam Ranh — nguồn mới ghi thế nào

- Sàn đang dùng: **1.500 ft**, trần **15.500 ft**.
- `can_xac_nhan` = **true**.
- Lý do do chính bộ tính ghi lại: nguồn không ghi giá trị cao độ; nguồn không ghi giá trị cao độ; KMZ 21/12/2026 bỏ trống giới hạn cao; đang MƯỢN sàn 1500 ft và trần 15500 ft của vùng 'Cam Ranh - TMA (APP) (450-750 m (1500-2500 ft) - FL155)' trong nguồn AIP cũ — hình học hai bên trùng khít (IoU 100.00 %) nên chắc chắn cùng một vùng, nhưng giá trị là của nguồn CŨ

Tức là: nguồn mới **không** giải được Cam Ranh. Nguồn cũ ghi sàn là một *khoảng* `450-750 m (1500-2500 ft)`; nguồn mới **bỏ trống giới hạn cao**, nên giá trị đang dùng vẫn là của **nguồn cũ**, mượn sang vì hình học hai bên trùng khít.

## 6. Những điểm nguồn mới CHƯA giải quyết

**4 khu vực tiếp cận còn ít nhất một giới hạn cao chưa chắc chắn:**

| Cơ sở | Sàn (ft) | Trần (ft) | Lý do |
|---|---:|---:|---|
| `VVCR` | 1.500 | 15.500 | nguồn không ghi giá trị cao độ; nguồn không ghi giá trị cao độ; KMZ 21/12/2026 bỏ trống giới hạn cao; đang MƯỢN sàn 1500 ft và trần 15500 ft của vùng 'Cam Ranh - TMA (APP) (450-750 m (1500-2500 ft) - FL155)' trong nguồn AIP cũ — hình học hai bên trùng khít (IoU 100.00 %) nên chắc chắn cùng một vùng, nhưng giá trị là của nguồn CŨ |
| `VVDN` | 0 | 9.022 | nguồn TỰ MÂU THUẪN: tên placemark là 'TMA ĐÀ NẴNG' (loại TMA) nhưng thuộc tính Name_Txt ghi 'CTR ĐÀ NẴNG' (loại CTR); Đà Nẵng là điểm hai nguồn MÂU THUẪN: KMZ 21/12/2026 gọi hình 32.5 NM này là 'TMA ĐÀ NẴNG' (loại TMA), nguồn AIP cũ gọi nó là loại CTR. Đang theo nguồn KMZ mới (`--danang kmz`); đổi bằng `--danang aip` |
| `VVPQ` | 1.500 | 15.500 | nguồn TỰ MÂU THUẪN: tên placemark là 'Style3' (loại KHAC) nhưng thuộc tính Name_Txt ghi 'TMA PHÚ QUỐC' (loại TMA); tên placemark 'Style3' không cho biết loại vùng; đang dùng thuộc tính Name_Txt = 'TMA PHÚ QUỐC'; nguồn vẽ vùng này bằng <LineString> chứ không phải <Polygon>; vòng kín sẵn (điểm đầu trùng điểm cuối) nên khép lại thành đa giác — KHÔNG nội suy thêm đỉnh nào |
| `VVTS` | 1.500 | 16.500 | nguồn không ghi giá trị cao độ; nguồn không ghi giá trị cao độ; trần 16500 ft đọc TỪ TÊN vùng ('TMA TSN 16500FT') vì trường DistVertUpper_Val bỏ trống — tên không phải trường dữ liệu có lược đồ, cần xác nhận; KMZ 21/12/2026 bỏ trống giới hạn cao; đang MƯỢN sàn 1500 ft của vùng 'TSN - Long Thành - TMA (457 m (1500 ft) - FL165)' trong nguồn AIP cũ — hình học hai bên trùng khít (IoU 100.00 %) nên chắc chắn cùng một vùng, nhưng giá trị là của nguồn CŨ |

**2 đa giác vùng tiếp cận bị bỏ qua** vì không gán được 1-1 về một cơ sở:

- **TMA CÁT BI** — co 2 ARP ben trong (['VVCI', 'VVVD']), trong do 0 ARP co vi tri APP ([]) — khong gan duoc 1-1 ve mot co so
- **TMA TSN** — VVTS da co vung tiep can 'TMA TSN 16500FT' — chi giu da giac dau tien

**1 cảng hàng không vẫn phải dùng vòng tròn thay thế** thay cho đa giác CTR thật: `VVDB`.

**3 đơn vị mất** so với nguồn cũ: `VVCI`, `VVRG`, `VVVD`. Đây là **bước lùi về phạm vi** — nguồn mới không gán được vùng cho các cơ sở này. Cần đối chiếu lại với đơn vị ban hành.

## 7. Đối chiếu với AIP Việt Nam

**Chưa thực hiện trong bản này.** Việc đối chiếu giới hạn cao TMA/CTR của các sân chính với AIP Việt Nam ENR 2.1 / AD 2 từ nguồn chính thức (kèm ngày hiệu lực) **còn thiếu**. Khi KMZ và AIP lệch nhau thì phải **nêu cả hai**, không tự chọn một bên.

