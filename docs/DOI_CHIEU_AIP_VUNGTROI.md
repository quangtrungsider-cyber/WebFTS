# Đối chiếu giới hạn cao TMA/CTR — bộ KMZ 21/12/2026 so với AIP Việt Nam

> Sinh tự động bởi `FTS Server/tools/doi_chieu_aip_vungtroi.py`. **Cột KMZ** do script đo trực tiếp trên `FTS Server\data\vungtroi_20261221\ctr_tma_chuan.geojson` (bán kính nhỏ nhất / lớn nhất / tương đương từ diện tích, sàn, trần) — không gõ tay. **Cột AIP** chép nguyên văn từ eAIP Việt Nam, mỗi dòng có đường dẫn và mục; phép quy đổi m → ft và KM → NM do script tính.

## 1. Nguồn AIP

| Hạng mục | Nội dung |
|---|---|
| Bản AIP đã đọc | eAIP Việt Nam, chu kỳ **AIRAC hiệu lực 24/12/2026** |
| Thư mục gốc | `https://aim.vatm.vn/images/stories/vnaic.vn/SanPhamDichVu/AIPVietNam/AIP/2026-12-24-AIRAC/html/eAIP/` |
| Mục đã đọc | **ENR 2.1** (FIR/UIR/TMA/CTA), **ENR 1.4** (phân loại vùng trời), **AD 2.17** của VVTS · VVNB · VVDN · VVCR · VVPQ · VVCI · VVVD · VVRG · VVPB |
| Truy cập | `vaip.vn` và `aip.vatm.vn` **không kết nối được** (mã curl 000, không phải chặn đăng nhập). Truy cập được qua host `aim.vatm.vn` ở mức tệp, **không cần đăng nhập**. Host `vnaic.vn` cùng đường dẫn thì chuyển hướng về cổng tin tức — là **bẫy**, phải dùng `aim.vatm.vn`. |
| Mẫu URL | `<thư mục gốc>/VV-<MỤC>-en-GB.html`, ví dụ `VV-ENR-2.1-en-GB.html`, `VV-AD-2.VVDN-en-GB.html` (hậu tố `-AIRAC` trong tên thư mục là bắt buộc) |

**Quy đổi dùng trong tài liệu này** (script tính, không gõ tay): 2.750 m = 9.022.3 ft · 2.590 m = 8.497.4 ft · 2.150 m = 7.053.8 ft · 1.500 m = 4.921.3 ft · 1.200 m = 3.937.0 ft · 750 m = 2.460.6 ft · 600 m = 1.968.5 ft · 450 m = 1.476.4 ft · 10 KM = 5,40 NM · 15 KM = 8,10 NM · 30 KM = 16,20 NM · 60 KM = 32,40 NM · 74 KM = 39,96 NM · 75 KM = 40,50 NM

## 2. Bảng đối chiếu

| Vùng | Tên theo AIP | Giới hạn ngang theo AIP | Bán kính AIP (NM) | Bán kính KMZ (NM, nhỏ–lớn / tương đương) | Sàn AIP | Sàn KMZ (ft) | Trần AIP | Trần KMZ (ft) | Lệch trần | Mục AIP |
|---|---|---|---:|---|---|---:|---|---:|---:|---|
| `VVTS/CTR` | Tan Son Nhat CTR | vòng tròn bán kính 10 KM tâm DVOR/DME TSH | 5,40 | 2,5–8,4 / 5,1 | SFC | 0 | 750 M (2 500 FT) | 2.500 | **khớp** | [AD 2.17 VVTS](https://aim.vatm.vn/images/stories/vnaic.vn/SanPhamDichVu/AIPVietNam/AIP/2026-12-24-AIRAC/html/eAIP/VV-AD-2.VVTS-en-GB.html) |
| `VVNB/CTR` | Noi Bai CTR | vòng tròn bán kính 30 KM tâm DVOR/DME NOB | 16,20 | 14,4–17,9 / 16,2 | SFC | 0 | 2 150 M (7000 FT) | 7.054 | **khớp** (cùng giá trị mét) | [AD 2.17 VVNB](https://aim.vatm.vn/images/stories/vnaic.vn/SanPhamDichVu/AIPVietNam/AIP/2026-12-24-AIRAC/html/eAIP/VV-AD-2.VVNB-en-GB.html) |
| `VVDN/CTR` | Da Nang CTR | vòng tròn bán kính 60 KM tâm DVOR/DME DAN | 32,40 | 7,6–8,7 / 8,1 | SFC | 0 | 2 750 M (trừ vùng trời do Phu Bai TWR kiểm soát) | 9.000 | **-22 ft** | [AD 2.17 VVDN](https://aim.vatm.vn/images/stories/vnaic.vn/SanPhamDichVu/AIPVietNam/AIP/2026-12-24-AIRAC/html/eAIP/VV-AD-2.VVDN-en-GB.html) |
| `VVCR/CTR` | VVCR TWR (AIP không dùng chữ “CTR”) | vòng tròn bán kính 15 KM (8 NM) tâm ARP, trừ khu vực Cam Ranh GCU | 8,10 | 8,1–8,1 / 8,1 | SFC | 0 | 750 M (2 500 FT) | 2.500 | **khớp** | [AD 2.17 VVCR](https://aim.vatm.vn/images/stories/vnaic.vn/SanPhamDichVu/AIPVietNam/AIP/2026-12-24-AIRAC/html/eAIP/VV-AD-2.VVCR-en-GB.html) |
| `VVPQ/CTR` | Phu Quoc CTR | đa giác qua NUMDIT – OSOTAT – TIHAN – HOTUN; đoạn TIHAN–HOTUN là nửa đường tròn bán kính 40 KM tâm ARP | — | 13,8–13,9 / 6,8 | SFC | 0 | 2 590 M (8 500 FT) AMSL, trừ khu vực Phu Quoc GCU | 2.500 | **-6.000 ft** | [AD 2.17 VVPQ](https://aim.vatm.vn/images/stories/vnaic.vn/SanPhamDichVu/AIPVietNam/AIP/2026-12-24-AIRAC/html/eAIP/VV-AD-2.VVPQ-en-GB.html) |
| `VVCI/CTR` | Cat Bi CTR | vòng tròn bán kính 30 KM tâm ARP (trừ CTA sân bay Kiến An) | 16,20 | 5,3–5,5 / 5,4 | **KHÔNG TRA ĐƯỢC** — AD 2.17 chỉ in trần, không in sàn; đã đối chiếu hai chu kỳ (12/2026 và 10/2025), cả hai đều không in | 0 | 1 500 M above MSL | 7.054 | **2.133 ft** | [AD 2.17 VVCI](https://aim.vatm.vn/images/stories/vnaic.vn/SanPhamDichVu/AIPVietNam/AIP/2026-12-24-AIRAC/html/eAIP/VV-AD-2.VVCI-en-GB.html) |
| `VVVD/CTR` | Van Don CTR | vòng tròn bán kính 30 KM tâm DVOR/DME VDO | 16,20 | 2,4–8,4 / 5,4 | GND/Water | 0 | 2 750 M (9 000 FT) AMSL | 7.054 | **-1.946 ft** | [AD 2.17 VVVD](https://aim.vatm.vn/images/stories/vnaic.vn/SanPhamDichVu/AIPVietNam/AIP/2026-12-24-AIRAC/html/eAIP/VV-AD-2.VVVD-en-GB.html) |
| `VVRG/CTR` | Rach Gia CTR | vòng tròn bán kính 30 KM tâm NDB “RG” | 16,20 | 15,9–16,3 / 16,2 | SFC | 0 | 1 200 M | 3.937 | **khớp** | [AD 2.17 VVRG](https://aim.vatm.vn/images/stories/vnaic.vn/SanPhamDichVu/AIPVietNam/AIP/2026-12-24-AIRAC/html/eAIP/VV-AD-2.VVRG-en-GB.html) |
| `VVNB/TMA` | NOI BAI TMA | vòng tròn bán kính 75 KM (40 NM) tâm NOB DVOR/DME, trừ Noi Bai ARR/TWR và TWR Gia Lâm, Kép, Hoà Lạc, Kiến An | 40,50 | 38,7–42,2 / 40,5 | 750 M | 2.461 | FL 155 (4 700 M) | 15.500 | **khớp** | [ENR 2.1](https://aim.vatm.vn/images/stories/vnaic.vn/SanPhamDichVu/AIPVietNam/AIP/2026-12-24-AIRAC/html/eAIP/VV-ENR-2.1-en-GB.html) |
| `VVTS/TMA` | Tan Son Nhat TMA | vòng tròn bán kính 75 KM (40 NM) tâm DVOR/DME TSH, trừ vùng trời Biên Hoà, Vũng Tàu, Tân Sơn Nhất và phần trong Phnom Penh FIR | 40,50 | 27,2–45,9 / 39,8 | 600 M | 1.500 | FL 166 (5 050 M) | 16.500 | **-100 ft** | [ENR 2.1](https://aim.vatm.vn/images/stories/vnaic.vn/SanPhamDichVu/AIPVietNam/AIP/2026-12-24-AIRAC/html/eAIP/VV-ENR-2.1-en-GB.html) |
| `VVDN/TMA` | DA NANG APP (AIP **không** gọi là “TMA”) | vòng tròn bán kính 60 KM tâm DAN DVOR/DME | 32,40 | 32,0–33,1 / 32,4 | 600 M (2 000 FT) | 0 | 2 750 M (9 000 FT), trừ khu vực Da Nang TWR, Chu Lai TWR, Phu Bai TWR | 9.022 | **khớp** (cùng giá trị mét) | [ENR 2.1](https://aim.vatm.vn/images/stories/vnaic.vn/SanPhamDichVu/AIPVietNam/AIP/2026-12-24-AIRAC/html/eAIP/VV-ENR-2.1-en-GB.html) |
| `VVCR/TMA` | Cam Ranh Approach (Cam Ranh APP) | đa giác 13 điểm WGS-84, tầm tới 74 KM | — | 21,6–40,2 / 32,9 | **BẬC THANG**, không phải một mốc: 750 M trong R15 KM · 450 M trong vành 15–30 KM · 750 M trong vành 30–74 KM | 1.500 | FL 155 (4 700 M) | 15.500 | **khớp** | [ENR 2.1](https://aim.vatm.vn/images/stories/vnaic.vn/SanPhamDichVu/AIPVietNam/AIP/2026-12-24-AIRAC/html/eAIP/VV-ENR-2.1-en-GB.html) |
| `VVPQ/TMA` | KHÔNG CÓ | **AIP chu kỳ này KHÔNG công bố TMA/APP cho Phú Quốc** | — | 19,3–39,9 / 27,3 | — | 1.500 | — | 15.500 | — | [ENR 2.1](https://aim.vatm.vn/images/stories/vnaic.vn/SanPhamDichVu/AIPVietNam/AIP/2026-12-24-AIRAC/html/eAIP/VV-ENR-2.1-en-GB.html) |
| `VVCI/TMA` | KHÔNG CÓ | **AIP chu kỳ này KHÔNG công bố TMA/APP cho Cát Bi** — chỉ có Cat Bi CTR và Van Don CTR riêng biệt, bán kính 30 KM mỗi vùng | — | 14,7–70,2 / 38,9 | — | — | — | 15.500 | — | [ENR 2.1](https://aim.vatm.vn/images/stories/vnaic.vn/SanPhamDichVu/AIPVietNam/AIP/2026-12-24-AIRAC/html/eAIP/VV-ENR-2.1-en-GB.html) |

## 3. Hai điểm hai nguồn mâu thuẫn — AIP phân xử

### 3.1 Đà Nẵng — vùng ~32,4 NM là **CTR**, không phải TMA

KMZ 21/12/2026 tự mâu thuẫn: tên placemark ghi `TMA ĐÀ NẴNG` còn thuộc tính `Name_Txt` ghi `CTR ĐÀ NẴNG`. **AIP đứng về phía `Name_Txt`.** Ba chứng cứ độc lập trong cùng một chu kỳ AIP:

1. **AD 2.17 VVDN** gọi đích danh *“Da Nang CTR: A circle radius 60 KM, centred at DVOR/DME DAN”*. 60 KM = **32,40 NM** — khớp đa giác KMZ đo được **32,4 NM** (32,0–33,1 NM).
2. **ENR 1.4** (phân loại vùng trời) liệt kê dứt khoát: Class C — *“**TMA: Noi Bai, Tan Son Nhat. CTR: Noi Bai, Tan Son Nhat, Da Nang**”*, và Class D *“…(except **CTR of Noi Bai, Da Nang, Tan Son Nhat**)”*. Tức AIP chỉ thừa nhận **đúng hai TMA** trên cả nước (Nội Bài, Tân Sơn Nhất) và xếp Đà Nẵng vào nhóm **CTR**.
3. **ENR 2.1** không có mục nào tên “Da Nang TMA” — chỉ có **“DA NANG APP”**.

**Vì sao KMZ có hai vùng gần trùng trần** (9.000 ft và 9.022 ft): AIP công bố **cùng một vòng tròn 60 KM** thành **hai lớp cao độ chồng nhau** — `Da Nang CTR` (SFC – 2 750 M) và `DA NANG APP` (600 M – 2 750 M). Hai con số 9.022 và 9.000 ft **không phải hai trần khác nhau**: cùng là **2 750 M** (2 750 ÷ 0,3048 = 9.022,3 ft; “9 000 FT” là cách làm tròn của chính AIP, AIP cũng in “9 000 FT” cho 2 750 M ở Vân Đồn). Khác biệt thật duy nhất giữa hai lớp là **SÀN**.

**Điều này ảnh hưởng số liệu ATWI thế nào.** Bộ tính xếp đa giác 8,1 NM (`CTR ĐÀ NẴNG`) cho `VVDN-TWR` và đa giác 32,4 NM (`TMA ĐÀ NẴNG`) cho `VVDN-APP`. Về **hình học khai thác**, cách chia đó **khớp AIP**: vòng trong thuộc đài chỉ huy, vành ngoài thuộc tiếp cận, đúng như `DA NANG APP` bán kính 60 KM của ENR 2.1. Chỗ **lệch thật** là **SÀN**: KMZ ghi sàn 0 ft cho vùng tiếp cận, AIP ghi **600 M (1.969 ft)**. Vì thứ tự ưu tiên của bộ tính là CTR → TMA, phần lệch chỉ nằm ở vành ngoài CTR và **dưới 1.969 ft** — là dải mà tàu bay hầu như không bay ở cự ly 8–32 NM cách sân. **Chưa đổi dữ liệu**: tên vùng thì AIP đúng, nhưng việc đổi nhãn CTR/TMA sẽ đảo vai hai đơn vị `VVDN-TWR` và `VVDN-APP`, nên phải để đơn vị ban hành KMZ xác nhận trước.

### 3.2 Cam Ranh — trần FL 155 **đúng**, sàn là **bậc thang** chứ không phải một mốc

KMZ 21/12/2026 **bỏ trống** giới hạn cao của `TMA CAM RANH`; bộ tính đang mượn sàn 1.500 ft và trần 15.500 ft của nguồn AIP cũ trong kho mã. Đối chiếu AIP hiện hành:

- **Trần: AIP ghi FL 155 (4 700 M = 15.420 ft).** Giá trị 15.500 ft đang dùng là **ĐÚNG**, khớp AIP hiện hành. Chấm dứt nghi vấn ở đây.
- **Sàn: AIP ghi BA BẬC theo bán kính**, không phải một mốc: **750 M (2.461 ft)** trong vòng tròn R = 15 KM; **450 M (1.476 ft)** trong vành 15–30 KM; **750 M** trong vành 30–74 KM. Chuỗi `450-750 m (1500-2500 ft)` của nguồn cũ **không phải khoảng bất định** mà là ba bậc này bị ép thành một chuỗi.
- Giá trị 1.500 ft đang dùng là làm tròn của **450 M** và **chỉ đúng cho vành 15–30 KM**. Phần trong 15 KM và phần ngoài 30 KM có sàn **750 M = 2.461 ft**, tức sàn phẳng đang **đặt thấp hơn AIP khoảng 961 ft** trên phần lớn diện tích vùng. Hệ quả: một số mẫu ở dải 1.500–2.460 ft đang được tính cho `VVCR-APP` trong khi theo AIP chúng nằm **dưới sàn** vùng tiếp cận.
- Các ô mô tả cấu trúc Cam Ranh APP trong eAIP mang chú thích *“Effective date: 11 JUN 2026”* — cấu trúc này vừa được sửa giữa năm 2026.

**CTR Cam Ranh thì khớp hoàn toàn.** AD 2.17 VVCR: vòng tròn 15 KM (= 8,10 NM), SFC – 750 M (2 500 FT), Class D. KMZ đo được bán kính 8,1 NM và trần 2.500 ft — **khớp cả hai**.

## 4. Những chỗ lệch khác mà AIP phát hiện ra

Phần này **không nằm trong câu hỏi ban đầu** nhưng xuất hiện khi đối chiếu, và lệch đủ lớn để phải nêu. **Chưa sửa dữ liệu** — theo nguyên tắc nêu cả hai nguồn, chỉ chọn một bên khi bên đó rõ ràng mới hơn.

| Vùng | KMZ 21/12/2026 | AIP (AIRAC 24/12/2026) | Lệch bán kính | Lệch trần |
|---|---|---|---:|---:|
| `VVNB/CTR` (Noi Bai CTR) | R ≈ 16,2 NM, trần 7.054 ft | R = 16,20 NM, trần 7.000 ft | — | **54 ft** |
| `VVDN/CTR` (Da Nang CTR) | R ≈ 8,1 NM, trần 9.000 ft | R = 32,40 NM, trần 9.022 ft | **-24,3 NM** | — |
| `VVPQ/CTR` (Phu Quoc CTR) | R ≈ 6,8 NM, trần 2.500 ft | đa giác, trần 8.500 ft | — | **-6.000 ft** |
| `VVCI/CTR` (Cat Bi CTR) | R ≈ 5,4 NM, trần 7.054 ft | R = 16,20 NM, trần 4.921 ft | **-10,8 NM** | **2.133 ft** |
| `VVVD/CTR` (Van Don CTR) | R ≈ 5,4 NM, trần 7.054 ft | R = 16,20 NM, trần 9.000 ft | **-10,8 NM** | **-1.946 ft** |
| `VVTS/TMA` (Tan Son Nhat TMA) | R ≈ 39,8 NM, trần 16.500 ft | R = 40,50 NM, trần 16.600 ft | — | **-100 ft** |

> Bảng trên do script **tự lọc**, không chọn tay: liệt kê mọi vùng có trần chênh quá 50 ft (bỏ qua chênh do làm tròn m ↔ ft) hoặc bán kính tương đương chênh quá 10 %. Có **6** vùng như vậy.

**Nặng nhất là Cát Bi và Vân Đồn.** AIP cho cả hai bán kính **30 KM = 16,20 NM**, trong khi KMZ vẽ đa giác bán kính tương đương **5,4 NM** và **5,4 NM** — tức diện tích chỉ bằng khoảng **1/9** vùng AIP. Trần cũng lệch: AIP ghi Cát Bi **1 500 M = 4.921 ft** và Vân Đồn **2 750 M = 9.022 ft**, KMZ ghi cả hai là 7.054 ft (= 2 150 m, đúng bằng trần Nội Bài — dấu hiệu của giá trị thay thế chứ không phải giá trị đo).

Ảnh hưởng tới ATWI: vì phép cắt 8 NM (bàn giao cho TWR) lớn hơn chính bán kính CTR mà KMZ vẽ (5,4 NM < 8 NM), **toàn bộ CTR Cát Bi và CTR Vân Đồn của KMZ nằm trọn trong phần đã bàn giao**, nên hai đa giác này **không đóng góp mẫu nào**. Nếu dùng bán kính AIP 16,20 NM thì sẽ còn vành 8–16,2 NM có tải thật. Hiện tải của hai cơ sở đến **hoàn toàn từ vùng tiếp cận dùng chung `TMA CÁT BI`**.

**`TMA CÁT BI` và `TMA PHÚ QUỐC` không tồn tại trong AIP.** ENR 2.1 chu kỳ này chỉ công bố bốn vùng tiếp cận: NOI BAI TMA, Tan Son Nhat TMA, DA NANG APP, Cam Ranh APP. Hai đa giác kia là dữ liệu **chỉ có ở KMZ**. Với Cát Bi – Vân Đồn, người dùng đã xác nhận đây là **một phân khu tiếp cận phụ trách cả hai sân**, nên bộ tính vẫn dùng — nhưng **không viện dẫn được AIP** cho ranh giới và giới hạn cao của nó.

## 5. Những chỗ KHÔNG TRA ĐƯỢC

| Hạng mục | Lý do |
|---|---|
| **Sàn CTR Cát Bi** | AD 2.17 VVCI chỉ in trần “1 500 M above MSL”, **không in sàn**. Đã đối chiếu hai chu kỳ (12/2026 và 10/2025), cả hai đều không in. Thông lệ CTR là SFC nhưng AIP không in, nên **không được điền 0 ft như một dữ kiện**. |
| **TMA/CTR Long Thành (VVLT)** | `VV-AD-2.VVLT-en-GB.html` trả **404** — chu kỳ này chưa công bố AD 2 cho Long Thành. AIP chỉ có “Tan Son Nhat TMA” bán kính 75 KM. |
| **Phân loại vùng trời của DA NANG APP và Cam Ranh APP** | ENR 2.1 bỏ trống ô phân loại ở hai dòng này. |
| **Số thứ tự chu kỳ AIRAC** | AIC 02/26 (lịch AIRAC 2026) **không đánh số thứ tự chu kỳ**, chỉ ghi ngày hiệu lực. Nên tài liệu này dẫn theo **ngày hiệu lực 24/12/2026**, không gán số hiệu. |

## 6. Kết luận — nên theo nguồn nào

| Hạng mục | Theo nguồn nào | Căn cứ |
|---|---|---|
| Trần TMA Cam Ranh (FL 155) | **Hai nguồn trùng nhau** | AIP xác nhận giá trị đang mượn là đúng — nghi vấn khép lại |
| Sàn TMA Cam Ranh | **AIP** (ba bậc 750/450/750 M) | KMZ bỏ trống; nguồn cũ ép ba bậc thành một chuỗi. Cần đổi mô hình vùng từ “một sàn phẳng” sang “sàn theo bán kính” — **chưa làm** |
| Nhãn CTR/TMA Đà Nẵng | **AIP** (là CTR) | ENR 1.4 + AD 2.17 + ENR 2.1, ba mục độc lập; và chính `Name_Txt` của KMZ cũng ghi CTR |
| Sàn vùng tiếp cận Đà Nẵng | **AIP** (600 M) | KMZ ghi 0 ft; AIP ghi 600 M cho DA NANG APP — **chưa đổi**, chờ đơn vị xác nhận |
| Hình học CTR/TMA đang dùng để tính ATWI | **KMZ** | Là bộ dữ liệu do Tổng công ty ban hành và người dùng chốt dùng. AIP mới hơn 3 ngày — **chưa đủ để coi là “rõ ràng mới hơn”** khi hai nguồn khác nhau về bản chất (AIP mô tả bằng lời, KMZ là hình học đã vẽ) |
| Ranh giới `TMA CÁT BI` | **KMZ** (không có lựa chọn khác) | AIP không công bố vùng này. Mọi số liệu của `VVCI`/`VVVD` vì vậy mang `can_xac_nhan = true` |

> **Chưa thay đổi dữ liệu nào** theo tài liệu này. Mọi con số ATWI trong `docs/ATWI_ASSESSMENT_THANG11.md` vẫn dựa trên bộ KMZ 21/12/2026. Tài liệu này nêu đủ hai nguồn để đơn vị ban hành quyết định.
