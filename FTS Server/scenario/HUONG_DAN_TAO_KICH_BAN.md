# Hướng dẫn tạo kịch bản mô phỏng — WebFTS

Tài liệu này giúp **bất kỳ thành viên nào trên bất kỳ máy nào** tạo được kịch bản mô phỏng với chất lượng như nhau, và nhiều người làm song song không đụng nhau.

Nó cũng là tài liệu để **trợ lý AI đọc** (Claude Code, Cursor, Windsurf, Claude Desktop). Khi nhờ AI tạo kịch bản, hãy bảo nó đọc file này trước.

> **Cách nhờ AI nhanh nhất**
> ```
> Đọc FTS Server/scenario/HUONG_DAN_TAO_KICH_BAN.md rồi tạo cho tôi kịch bản: <mô tả>
> ```

---

## Phần 1 — Chuẩn bị máy (làm một lần)

### 1.1 Lấy mã nguồn

```bash
git clone https://github.com/quangtrungsider-cyber/WebFTS.git
cd WebFTS
```

Nếu gặp lỗi `Filename too long` trên Windows:
```bash
git config --global core.longpaths true
```

### 1.2 Dựng môi trường

Dự án cần **Python 3.13 trở lên**.

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Linux/macOS
pip install -r requirements.txt
pip install python-docx          # để xuất báo cáo Word
```

### 1.3 Dữ liệu BADA — đã có sẵn khi clone

BADA (mô hình hiệu năng tàu bay của EUROCONTROL) **có bản quyền**. Kể từ 2026-11-11, dự án đưa dữ liệu này vào repo theo quyết định tường minh của chủ dự án (phạm vi chia sẻ giới hạn trong các thành viên được mời vào repo riêng tư) — bản clone về sẽ có sẵn đủ **264 bộ file `.APF`/`.OPF`/`.PTF`/`.PTD`** trong `FTS Server/bluesky/resources/performance/BADA/`.

> **Không chuyển tiếp dữ liệu này ra ngoài phạm vi repo** (không đăng công khai, không gửi cho người ngoài dự án). Đây vẫn là dữ liệu có bản quyền, chỉ được chia sẻ trong nhóm vì quyết định nội bộ — không phải license cho phép phân phối tự do.

Chỉ cần kiểm tra `FTS Server/settings.cfg` có dòng:
```
performance_model = 'bada'
```

`settings.cfg` **không có trong repo** — engine **tự sinh** ra nó lần chạy đầu, nhưng bản tự sinh mặc định `performance_model = 'openap'`. Phải sửa lại thành `'bada'`, nếu không thì dù có đủ dữ liệu BADA, engine vẫn không dùng tới.

Vì sao bắt buộc phải đúng mô hình này: đã đo được cùng một file `.scn` **giống nhau từng byte**, máy dùng `'bada'` cho **0 cặp cảnh báo xung đột**, máy lỡ dùng `'openap'` cho **4 cặp**. Sai mô hình hiệu năng thì khả năng leo khác, và **mọi kết quả đều lệch** — không đối chiếu được với ai.

### 1.4 Kiểm tra — bắt buộc

```bash
python "FTS Server/scenario/kiem_tra_moi_truong.py"
```

Script kiểm tra 12 mục và **nói rõ thiếu gì, sửa thế nào**. Phải đạt cả 12 mục mới bắt đầu làm. Hai mục quan trọng nhất:

- **Mục 9** — chạy thử mô phỏng headless. Không chạy được mô phỏng thì không kiểm chứng được kịch bản.
- **Mục 12** — dữ liệu BADA. Không có thì kết quả lệch so với các máy khác.

> Lần chạy đầu mất 1–2 phút để dựng bảng dữ liệu dẫn đường. Những lần sau nhanh.

### 1.5 Tự kiểm chứng: máy bạn có cho ra kết quả giống không?

Chạy lại kịch bản mẫu và so kết quả:

```bash
cd "FTS Server/scenario"
python _gen_vvdn_xenke_60min.py
python _verify_vvdn_xenke.py
```

Phải ra đúng:
- `VVDN-XENKE-60MIN.scn` — **370.190 byte**, 18 ARR + 18 DEP, 6.211 lệnh
- Kiểm chứng: **30 mục, 0 mục KHÔNG ĐẠT** (28 ĐẠT + 2 mục số liệu)
- B2: lệch chạm bánh lớn nhất **0,8 s** · B3: cặp hạ cánh gần nhất **7,44 NM** · B4: **0 cặp** xung đột · B8: **0 cặp** vi phạm khi lăn · B13: thoát ly 35L lâu nhất **94 s**

Lệch bất kỳ con số nào ⇒ môi trường chưa đúng. Thường là thiếu BADA (mục 1.3).

### 1.4 Lưu ý về trình Python

Chạy bằng Python **của môi trường ảo**, đừng dùng lệnh `py`. Trên máy dự án, `py` trỏ tới một bản Python đã bị xoá và làm ứng dụng không khởi động được.

```bash
.venv\Scripts\python.exe <đường dẫn script>        # Windows — luôn đúng
```

---

## Phần 2 — Quy trình tạo kịch bản

Chi tiết kỹ thuật và **toàn bộ bẫy của engine** nằm trong phần 4. Đây là khung tổng thể:

| Bước | Việc | Sản phẩm |
|---|---|---|
| 0 | Khảo sát dữ liệu nguồn — có gì, thiếu gì | Báo cáo cho người yêu cầu |
| 1 | Viết file quy tắc JSON, ghi rõ điều khoản nguồn | `<ten>_rules.json` |
| 2 | Viết generator, seed cố định | `_gen_<ten>.py` → `<TEN>.scn` + `<TEN>.plan.json` |
| 3 | Hiệu chuẩn bằng mô phỏng thật | `<TEN>.calib.json` |
| 4 | Viết script kiểm chứng **độc lập** | `_verify_<ten>.py` |
| 5 | Chạy, sửa đến khi mọi mục ĐẠT | — |
| 6 | Viết báo cáo | `BaoCao_*.md` + `.docx` |

### Năm nguyên tắc không được vi phạm

1. **Không bịa số liệu.** Thiếu tọa độ, cao độ, tốc độ hay quy định → **dừng và hỏi**. Nếu buộc phải suy diễn, đánh dấu `can_xac_nhan: true` kèm lý do trong file quy tắc.
2. **Kiểm chứng bằng mô phỏng chạy thật**, không tin vào lịch. Lịch đúng không có nghĩa tàu bay bay đúng — kịch bản VVDN xen kẽ đạt hết mọi phép kiểm tra trên lịch trong khi vẫn có hai tàu lăn **xuyên qua nhau cách 3 m**.
3. **Script kiểm chứng phải độc lập** với generator: tự đọc file quy tắc, tự tính lại. Nếu nó gọi lại hàm của generator thì nó chỉ xác nhận generator nhất quán với chính nó.
4. **Seed cố định** — cùng mã nguồn, cùng tham số thì mọi máy ra kết quả giống hệt.
5. **Backup trước khi ghi đè** file `.scn` đã có.

### Kịch bản mẫu đầy đủ

**VVDN cất cánh xen kẽ** là bản tham chiếu hoàn chỉnh nhất — có đủ cả 7 bước, 30 mục kiểm chứng. Từ 2026-11-04 kịch bản chạy MỘT pha suốt 60 phút, cất/hạ cánh xen kẽ, xếp sát phân cách tối thiểu theo dự thảo Phương thức 2 CHC song song Đà Nẵng (24.7.2026), dự thảo MANOP APP/TWR Đà Nẵng và ICAO Doc 4444 — **không** dùng `compliance_rulesets/VVDN.json` (xem bẫy ở mục 4.3):

| File | Vai trò |
|---|---|
| `vvdn_xenke_rules.json` | Cấu hình quy tắc phân cách, ghi điều khoản nguồn |
| `_gen_vvdn_xenke_60min.py` | Generator, seed cố định |
| `_calib_vvdn_xenke.py` | Hiệu chuẩn thời điểm tạo tàu |
| `_verify_vvdn_xenke.py` | Kiểm chứng độc lập (30 mục) |
| `_md2docx_baocao.py` | Xuất báo cáo Word |
| `BaoCao_KiemChung_VVDN_XenKe.md` | Báo cáo mẫu |

Chạy thử để xem toàn bộ quy trình:

```bash
cd "FTS Server/scenario"
python _gen_vvdn_xenke_60min.py        # sinh kịch bản
python _verify_vvdn_xenke.py --static  # kiểm tra nhanh trên lịch (vài giây)
python _verify_vvdn_xenke.py           # kiểm chứng đầy đủ, có chạy mô phỏng (~10 phút)
```

Kết quả phải là **30 mục, 0 mục KHÔNG ĐẠT**. Nếu máy bạn ra kết quả khác máy khác, môi trường có vấn đề — chạy lại `kiem_tra_moi_truong.py`.

---

## Phần 3 — Làm việc song song

### 3.1 Quy ước đặt tên

Mỗi kịch bản là **một bộ file dùng chung một tên gốc**, viết HOA, nối bằng gạch ngang:

```
<ICAO>-<NỘI-DUNG>-<ĐẶC-TRƯNG>
```

Ví dụ: `VVDN-XENKE-60MIN`, `VVNB-CAPACITY-3NM`, `VVPQ-VVDN-5ACFT`.

| Loại file | Quy ước |
|---|---|
| Kịch bản | `VVDN-XENKE-60MIN.scn` |
| Generator | `_gen_vvdn_xenke_60min.py` (chữ thường, tiền tố `_gen_`) |
| Kiểm chứng | `_verify_vvdn_xenke.py` |
| Quy tắc | `vvdn_xenke_rules.json` |
| Dữ liệu sinh ra | `VVDN-XENKE-60MIN.plan.json`, `.calib.json` |

**Tên gốc phải là duy nhất trong toàn dự án.** Kiểm tra trước khi đặt:

```bash
ls "FTS Server/scenario" | grep -i "<tên bạn định đặt>"
```

### 3.2 Nhánh git

Mỗi kịch bản làm trên **một nhánh riêng**, không làm thẳng trên `main`:

```bash
git checkout main
git pull                                   # lấy bản mới nhất trước khi tách nhánh
git checkout -b kich-ban/vvdn-xenke
# ... làm việc, commit ...
git push -u origin kich-ban/vvdn-xenke
```

Rồi mở Pull Request trên GitHub. Như vậy hai người cùng làm hai kịch bản sẽ không đụng nhau, vì mỗi bộ file có tên gốc riêng.

### 3.3 File nào **không** commit

Đã có trong `.gitignore`, nhưng cần biết để không thắc mắc:

| File | Vì sao |
|---|---|
| `*.track.json` | Quỹ đạo mô phỏng, 3 MB mỗi lần chạy, **tái tạo được** bằng script kiểm chứng |
| `*.docx` | Báo cáo nội bộ, giữ ngoài GitHub theo quyết định của dự án |
| `Backup/` | Bản lưu cục bộ trước khi ghi đè |
| `FTS Server/data/users.json` | **Dữ liệu tài khoản thật — tuyệt đối không commit** |
| `FTS Server/cache/` | Bảng dữ liệu dẫn đường, máy nào tự dựng của máy đó |

File `.calib.json` thì **nên commit** — nó là một phần của kết quả tái lập được.

### 3.4 Kiểm tra trước khi mở Pull Request

```bash
python "FTS Server/scenario/kiem_tra_moi_truong.py"   # môi trường còn tốt
python _gen_<ten>.py                                  # sinh lại từ đầu
python _verify_<ten>.py                               # mọi mục phải ĐẠT
git status                                            # không có file lạ
```

Trong mô tả Pull Request, ghi rõ:
- Kịch bản mô phỏng tình huống gì
- Kết quả kiểm chứng (số mục ĐẠT / tổng)
- Các mục **CẦN XÁC NHẬN** (nếu có quy tắc phải suy diễn)
- Giả định và đơn giản hoá có chủ đích

---

## Phần 4 — Bẫy của engine mô phỏng

Mỗi mục dưới đây là một lỗi **đã xảy ra thật và đã đo được**. Đọc trước khi viết dòng code đầu tiên — phần này tiết kiệm nhiều giờ chẩn đoán.

### 4.1 Lệnh và cấu hình

**`IC` tự thêm tiền tố.** `settings.cfg` đã có `scenario_path = 'scenario'`. Viết `IC scenario/X` → thành `scenario/scenario/X` → mô phỏng **treo ở thời điểm 0 vĩnh viễn, không báo lỗi gì ra ngoài**. Phải viết `IC X`.

**`DTMULT` đặt ở `00:00:00.000`.** Đặt chỗ khác sẽ ghi đè tốc độ mô phỏng người dùng chọn giữa chừng.

**Tàu bay bị xoá khi tới waypoint cuối.** Engine tự xoá tàu khi hết route. Mọi thiết kế nhiều pha chia bằng lệnh hẹn giờ đều vỡ vì lý do này. Cách xử lý: chuyển sang điều khiển bằng `MOVE` **trước khi** tàu tới waypoint cuối.

> Bẫy này còn cắn ở chỗ không ngờ: **đặt waypoint cuối đúng ngay điểm chạm bánh thì tàu bị xoá trước khi kịp tiếp đất**. Lộ trình tiếp cận VVTS-48F kết thúc tại TSTD (alt 0) — 6/24 chuyến bị xoá tại TSTD khi **còn 20–24 ft**, hụt ngưỡng đo `< 20 ft` đúng vài feet, nên hiệu chuẩn không bắt được mốc chạm bánh và mất sạch pha lăn. Thêm 2 chuyến nữa có mốc nhưng vết kết thúc **đúng 1 giây trước** lệnh `DELRTE` bàn giao. Khắc phục: nối thêm một **điểm chạy xả sau điểm chạm bánh** (VVTS-48F dùng TSRO, 1.600 m sau TSTD trên tim CHC) — không phải mốc khai thác, chỉ để tàu sống đủ lâu mà tiếp đất thật; kịch bản chính thức phát `DELRTE` ngay tại mốc chạm bánh nên không bao giờ bay tới đó. Nguyên tắc chung: **waypoint cuối phải nằm xa hơn sự kiện cuối cùng cần đo**.

**`ATDIST` + `DELAY` ghép chuỗi.** Nhiều tàu cùng chờ điều kiện ghép sẽ biến mất sớm. Dùng lệnh hẹn **theo thời gian tuyệt đối**. Cũng không đăng ký `ATDIST` mới từ bên trong file đang được gọi bởi một điều kiện khác — điều kiện lồng hai tầng bị tính sai và kích hoạt ngay lập tức.

**Đừng viết `DEL` kèm tiền tố callsign.** Dòng `<acid> DEL <acid>` (ví dụ `VAG672 DEL VAG672`) bị stack bung thành lệnh `DEL` mang **cùng một tàu hai lần**, tức `idx = (0, 0)`. `np.delete` bỏ qua trùng lặp, nhưng `del list[i]` chạy lần thứ hai thì văng `IndexError` — và vì engine xoá các đối tượng con **trước** mảng của chính nó, ngoại lệ này làm lệnh xoá đứt gánh giữa chừng: `ap.bankdef` rỗng trong khi `traf.alt` và `ntraf` vẫn đếm là 1. Từ đó **mọi** bước cập nhật hiệu năng BADA đều chết (`perfbada.py` → `phases()` → `bank[gd2]`), mô phỏng không chạy tiếp được. Đã sửa ở `bluesky/core/trafficarrays.py` (chuẩn hoá chỉ số về tập duy nhất, có test hồi quy trong `bluesky/test/traffic/test_trafficarrays.py`), nhưng vẫn nên viết gọn `DEL <acid>` — tiền tố callsign không mang thêm ý nghĩa gì.

**Xoá chiếc tàu bay CUỐI CÙNG làm `bs.sim.step()` văng ngoại lệ.** Khi `ntraf` tụt về 0 ngay trong bước đó, `bluesky/traffic/asas/statebased.py` dòng 96 gọi `np.max(tcpa * swconfl, 1)` trên mảng **0×0** → `ValueError: zero-size array to reduction operation maximum which has no identity`. Kiểm tra `len(bs.traf.id) == 0` trong vòng lấy mẫu **không đỡ được**, vì ngoại lệ ném ra từ *bên trong* `step()`. Đã đo 23/12 trên bộ đo VVLT-48CHUYEN: 2/19 tổ hợp chết, và triệu chứng rất dễ đổ oan cho numpy. Nguyên nhân gốc thường là **tàu tới waypoint cuối rồi bị engine xoá** (bẫy ngay trên) — ở ca này vì cao độ hai điểm cuối đặt đúng cao độ ngưỡng (202 ft) nên tàu không bao giờ xuống dưới 1 ft, không vào được pha mặt đất, bay bằng qua hết đường CHC tới waypoint cuối. Cách xử lý: **ghim 0 ft cho các điểm sau chạm bánh** để tàu tiếp đất và dừng hẳn — nó sẽ không bao giờ tới waypoint cuối. Một kịch bản nhiều tàu chỉ dính bẫy này khi chiếc cuối cùng bị xoá, nên nó hay nằm im cho tới lúc chạy một tổ hợp đơn lẻ.

**Lộ trình chỉ có ĐÚNG MỘT waypoint thì tàu bay KHÔNG BAO GIỜ bị xoá.** Bẫy "tàu bị xoá ở waypoint cuối" ở trên có mặt trái: với lộ trình một điểm, engine **không bao giờ** vào nhánh "đã là waypoint cuối" của `autopilot.py` (dòng 168–190), nên `swlnav` tắt ngay khi qua điểm đó và tàu **bay thẳng vĩnh viễn** — không dẫn đường, không bị xoá. Đo 26/12 trên ba chuyến cùng kết thúc tại điểm ra FIR của kịch bản toàn quốc: `HVN532` 4 waypoint → xoá ở **t = 1.026,7 s**; `VJC895` 2 waypoint → xoá ở **t = 830,5 s**; `CXA8687X1` 1 waypoint → **không bao giờ**, vẫn ở 36.000 ft sau 2 giờ. Triệu chứng ở quy mô ngày: `ntraf` **tăng đơn điệu** và chi phí phát hiện xung đột O(N²) phình theo — kịch bản Peak có **523/2.844** chuyến đúng 2 điểm, tức 523 "tàu ma" tích luỹ. Cách tránh: **bảo đảm mọi lộ trình có ít nhất hai `ADDWPT`**; chặng ngắn thì chèn một điểm giữa nằm đúng trên đường nối hai điểm đã có (hình học không đổi, nhưng FMS có hai chặng nên vào đúng nhánh xoá). Đừng vá engine — `autopilot.py` dùng chung cho mọi kịch bản.

**Tàu bay đã hạ cánh ĐẬU LẠI SÂN VĨNH VIỄN.** `autopilot.py` dòng 182 **chỉ** xoá tàu hết lộ trình khi nó còn **trên 10 ft**; dưới ngưỡng đó tàu bị ghim 0 kt và nằm lại — đây là sửa đổi **có chủ ý** của dự án cho kịch bản lăn (tàu lăn hết đoạn được cấp phải đứng chờ huấn lệnh, không được biến mất). Với kịch bản **cả ngày** thì hệ quả ngược lại: tàu hạ cánh xong đọng lại mãi. Đo trên kịch bản toàn quốc Peak: `ntraf` tăng đơn điệu **49 → 126 → 216 → 295 → 369** qua 5 giờ đầu, trong khi lịch bay chỉ có khoảng **111** tàu thực sự đang bay. Tàu đọng vừa **làm phình số liệu** (đếm thêm tàu trong CTR sân bay) vừa làm mô phỏng chậm dần. Cách tránh: trong vòng lấy mẫu, **thu hồi tàu đã hoàn tất nhiệm vụ bằng `DEL <acid>`** (cao độ ≤ 10 ft và GS < 5 kt, hoặc `swlnav` đã tắt), kèm **một tàu neo** đặt ngoài vùng trời quan tâm để `ntraf` không bao giờ về 0 (bẫy ngay trên). Sau khi thu hồi: N giờ thứ 3 = **114**, khớp đúng con số **114** mà lịch bay dự đoán độc lập.

**`CRE` nhận MÃ ICAO, không nhận tên tệp BADA — đưa nhầm thì tàu âm thầm bay như B747.** Viết `CRE <acid>,A21N__,...` (tên tệp `A21N__.OPF`) thay vì `A21N` thì engine **không báo lỗi**: nó rơi về hiệu năng mặc định **B747-400**. Đo được trên cùng một lệnh: `A21N` → khối lượng **82.999 kg**, VMO 350 kt; `A21N__` → **285.697 kg** (gấp **3,4 lần**), VMO 365 kt. Cả một mẻ hàng nghìn tàu chỉ sinh **một** dòng `Aircraft is using default B747-400 performance.` ở đầu log. Đây là bẫy nguy hiểm nhất trong ba bẫy trên vì **kịch bản không hề trông hỏng** — mọi tàu vẫn bay, vẫn bám lộ trình, chỉ là leo và tăng tốc như tàu nặng gấp ba. Cách tránh: dùng **mã ICAO**, và **đối chiếu với `SYNONYM.NEW`** (`bluesky/resources/performance/BADA/SYNONYM.NEW`; cột 2 là mã ICAO, cột áp chót là tên tệp) ngay trong generator — lệch thì dừng, đừng để engine tự chọn thay.

**`VNAV` không lấy được tốc độ sau `DELRTE`.** `DELRTE` + `ADDWPT` + `LNAV ON` + `VNAV ON` nạp đúng route nhưng tốc độ kẹt ở giá trị rỗng → tàu đứng yên vĩnh viễn. Ép `<acid> SPD <tốc độ mốc đầu>` ngay sau `VNAV ON`.

**Nhưng `SPD` phát cho tàu *đang bay* thì khoá luôn quyền quản lý tốc độ của `VNAV`.** Tàu giữ nguyên tốc độ đã phát và **bỏ qua mọi khống chế tốc độ trên lộ trình**. Đo trên cùng một lộ trình VVTS-48F (21/12): **có `SPD` → qua điểm khống chế 172 kt ở 240 kt; bỏ `SPD` → 184 kt** (`VNAV` nhận lại quyền). Cộng thêm bẫy 4.3 "waypoint không có tốc độ → tăng tới VMO", hai thứ này đã cho tàu lao qua cổng 10 NM ở **290 kt** trong khi kịch bản ghi đúng khống chế. Quy tắc: **chỉ phát `SPD` cho tàu đang đứng yên trên mặt đất** (tàu 0 kt bắt buộc cần `SPD` mới lăn — thí nghiệm bỏ `SPD` thì tàu không nhúc nhích); với tàu bay, đặt tốc độ ban đầu qua tham số của `CRE` rồi để `VNAV` tự điều khiển. Hai mục này **không mâu thuẫn**: cái trên nói về tàu vừa bị `DELRTE` (tốc độ rỗng), cái này nói về tàu đang bay bình thường.

> **Khoá này còn kéo dài sang cả pha leo của tàu cất cánh, và rất khó nhận ra.** Tàu đi bắt buộc phải có `SPD` để rời vị trí 0 kt, nhưng khoá vẫn còn nguyên sau khi rời đất: `VNAV` mất quyền nên tàu **không bám khống chế tốc độ của SID**, mà bị bộ giới hạn hiệu năng BADA đẩy lên đúng **tốc độ tối thiểu sạch cánh** rồi giữ phẳng ở đó — đo được A320 **183 kt**, A333 174 kt, A21N 202 kt, B77W 229 kt từ 3.000 ft lên tới 10.000 ft, trong khi SID khống chế 210–230 kt. Dấu hiệu nhận biết: **IAS phẳng lì theo độ cao và khác nhau theo loại tàu** — đó là `vmin`, không phải tốc độ kịch bản; nó không bằng giá trị `SPD` đã phát nên rất dễ tưởng là `VNAV` vẫn đang làm việc. Cách sửa: **phát lại `VNAV <acid> ON` khoảng 20 s sau `SPD`** (lúc tàu đã lăn) — `autopilot.setVNAV` đặt lại `swvnavspd = True`; đo lại được 230 kt tại 6.000 ft, khớp đúng khống chế SID.

### 4.2 Điều khiển bằng `MOVE` (dùng cho pha lăn)

**Phát theo nhịp thời gian đều, không theo khoảng cách đều.** Phát mỗi 9 m nghe hợp lý, nhưng lúc tàu giảm tốc về 0 thì 9 m đó mất ~29 s. Trong khoảng trống ấy engine cho tàu **bay tự do** — đã đo 350–1138 kt, lệch 5,5 km. Phát đều **2 giây/lệnh**.

**Lệnh cuối chuỗi phải đặt 0 kt.** Lệnh áp chót đặt 5 kt rồi 3,5 s sau mới có lệnh kế → tàu vọt 674 m (hiển thị 1019 kt). Sau lệnh 0 kt, tàu **đứng yên tuyệt đối** — đã kiểm chứng.

**Đừng lăn chậm bất thường.** Trải 130 m ra suốt 240 s làm tốc độ lệnh tụt còn 1,7 kt; engine không giữ nổi tàu — đã đo tàu dao động qua lại 294 m mỗi giây. Lăn ở tốc độ thật rồi **ghim đứng yên** tại chỗ.

**`MOVE` vô hiệu hoá plugin tránh va chạm mặt đất.** `bluesky/plugins/surfacetaxi.py` **cố ý** không can thiệp vào tàu đang điều khiển bằng `MOVE` (dòng 201–212). Nếu cả hai tàu đều dùng `MOVE` thì **không ai nhường ai**. Phải tự giải xung đột trong khâu lập lịch, dùng đúng quy tắc ưu tiên của plugin: *tàu còn quãng đường tới đích ngắn hơn được đi trước*. Khoảng cách yêu cầu = **nửa chiều dài hai tàu + 20 m**.

**Thời điểm chuyển sang `MOVE` phải khớp vị trí thật.** Nếu chuỗi `MOVE` khởi động khi tàu chưa tới nơi, lệnh đầu tiên **kéo tàu đi** — đã đo 11.669 m trong 1 giây.

### 4.3 Dữ liệu và tọa độ

**Tọa độ kế thừa có thể sai.** Điểm vào đường CHC lấy từ kịch bản cũ lệch tim **41,2 m**. Luôn **đo lại** mọi tọa độ kế thừa bằng `runway_centerlines.geojson` / `taxiway_centerlines.geojson`.

**Chuỗi SID bắt đầu ngoài đường CHC.** Mọi SID của VVDN bắt đầu cách ngưỡng 5.343 m ở 1.500 ft — ngoài đường CHC (3.517 m) tới 1.826 m. VNAV trải đoạn leo đều và giữ tàu ở 0 ft suốt chặng: tàu **trượt trên mặt đất ở 180 kt ra ngoài sân bay 1.428 m** rồi mới leo. Chèn waypoint rời đất **trong phạm vi đường CHC** (cự ly chạy đà thật: MEDIUM ~2.000 m, HEAVY ~2.600 m, cao độ 35 ft).

**Bộ quy tắc số hoá có thể đọc sai văn bản gốc — luôn đối chiếu nguyên văn.** `compliance_rulesets/VVDN.json` lấy bảng *cất cánh 35R vs tàu đến 35L* (hàng = tàu cất cánh, cột = tàu hạ cánh: 5/5/6/7 NM) của dự thảo Phương thức 2 CHC song song mục 4.2.1 rồi hiểu nhầm thành ma trận *hạ cánh liên tiếp*. Nó còn đưa vào mức 8 NM tại điểm chờ E, trích từ một văn bản không có trong dự án. Dự thảo không có ma trận hạ cánh liên tiếp. Nguồn đúng là MANOP (mục Phân cách giám sát ATS, trùng ICAO Doc 4444 8.7.3.4): HEAVY sau HEAVY 4, MEDIUM sau HEAVY 5, các cặp còn lại 3 NM. MANOP còn có giãn cách hạ cánh liên tiếp "có thể là 8NM" (hướng dẫn của APP) — kịch bản VVDN xen kẽ **không áp dụng** theo chỉ định của người dùng (lưu ở `gian_cach_toi_thieu_MANOP_khong_ap_dung`). Trước khi dùng bất kỳ giá trị nào trong `compliance_rulesets/`, mở văn bản nguồn và đọc **tiêu đề hàng/cột** của bảng.

**Tàu đến VVDN phải cắt qua 35R.** G4/G6 nằm **giữa** hai CHC (35L/35R cách nhau 214 m). Vạch dừng chờ đo từ `taxiway_centerlines.geojson`: 35R ở −91 m (phía tây) và +94 m (phía đông); 35L ở −122 m. Tàu dài trên 32 m dừng giữa hai CHC luôn lấn vạch của một trong hai đường. Vì vậy MANOP quy định: khi có tàu dừng chờ giữa hai CHC trước 35R thì **không sử dụng 35L**. Điểm cuối cũ của chuỗi thoát ly G6 cách tim 35R chỉ 112 m, nên tàu dài đã lấn mũi qua vạch 35R. Phải tách tuyến lăn vào bến thành ba đoạn: tới vị trí dừng chờ, cắt qua (15 kt, ≤ 45 s), rồi về bến. Chỉ cắt qua sau khi tàu cất cánh đã qua điểm cắt.

**Đường lăn E song song 35R chỉ cách 148 m.** MANOP: khi tàu code D/E cất cánh 35R thì chỉ tàu code C trở xuống được ở trên E. Tàu đi lăn trên E khoảng 300 s, còn nhịp cất cánh khoảng 190 s, nên tàu HEAVY phải tới điểm chờ trước khi tàu HEAVY khác chạy đà. Tàu code F (B748) không được nêu trong MANOP. Cách hiểu chặt là không lên E khi có bất kỳ tàu nào cất cánh, buộc phải bỏ trống một khe cất cánh.

**Ràng buộc tốc độ tại fix: engine không "đạt tại fix" mà "bắt đầu đổi tốc độ trước fix một cự ly tính theo gia tốc tối đa"** (`bluesky/traffic/autopilot.py`, `distaccel`). Khi đang xuống ~1 600 ft/phút A320 chỉ giảm được ~0,8 kt/s, nên tới fix vẫn nhanh hơn giới hạn 12–94 kt — đo trên 13/35 fix của VVDN (`BaoCao_KiemChung_VVDN_PTB_RNP_CuaSo.md`). Đặt giới hạn tốc độ ở **cả fix liền trước** đưa về 1/35.

**Waypoint không có tốc độ: engine tăng tới VMO** (A320: 350 kt CAS) kể cả dưới 10 000 ft — đo trên 11/24 tàu STAR. Luôn truyền tốc độ cho mọi `ADDWPT` (giữ giới hạn trước đó); không có "tốc độ xuống mặc định" hợp lý.

**Một phương thức trong KMZ có thể chứa NHIỀU PHƯƠNG ÁN khởi đầu thay thế nhau, không phải một chuỗi nối tiếp.** BIXEX 5C của VVTS có cả `CF TS612`, `CF TS614`, `CF TS616` trong cùng một thư mục, không có thuộc tính nào ghi đường CHC. Nối cả ba thành một chuỗi (lỗi đã xảy ra) thì tàu bay hết phương án này sang phương án kia rồi vòng **~60 NM xuống tây nam và quay lại qua sân bay**, độ cao tụt từ **21.350 ft xuống 4.000 ft** — bất khả thi. Cách phân biệt là **đo độ lệch vuông góc so với tim kéo dài của đường CHC** (lấy từ `runway_centerlines.geojson` của dataset sân bay): TS612 lệch tim 25L **0,6 m**, TS614 lệch **367 m** so với 25L nhưng chỉ **1,1 m** so với 25R — đúng bằng cự ly hai đường CHC song song của TSN (365 m). Giữ đúng một phương án theo đường CHC đang dùng. Lưu ý `CA` **không** phải phương án thay thế mà là một *kiểu chặng* (bay theo hướng tới cao độ): `CA` + `DF x` là chuỗi nối tiếp hợp lệ. Phép kiểm rẻ tiền phát hiện lỗi này: **độ cao dọc chuỗi SID phải đơn điệu không giảm**.

**Một chặng trong KMZ có thể là CUNG LƯỢN vẽ bằng hàng chục điểm — lấy mỗi toạ độ cuối là nén cung thành một gấp khúc.** Chặng `Initial climb RWY 25L → TS910` của PATMA 9D / BIXEX 9D (VVTS) là một cung lượn phải **79 điểm**, mạch dài **25,98 NM** so với **14,21 NM** đường thẳng hai đầu. Lấy `co[-1]` làm một waypoint duy nhất (lỗi đã xảy ra, 28/12/2026) thì cung biến thành **gấp khúc 160,03°**, và LNAV cắt góc trước fix một cự ly `turndist = R × tan(góc/2)` — **không có trần**, dù chú thích của chính hàm (`bluesky/traffic/activewpdata.py` dòng 84) ghi *"but max 4 times radius"*. Với 160° thì hệ số là **5,68**; cộng thêm việc `ap.bankdef` bị bảng pha BADA **ghi đè tại chỗ** về 15° trong pha cất cánh (`performance/legacy/performance.py::phases` gán `bank[to2] = bphase[0]` ngay trên mảng được truyền vào) thì `turndist = 11,2 km = 6,07 NM`: **15/19 chuyến đi rẽ 160° ở 1.072–1.377 ft, chỉ 3,9–4,9 NM sau khi rời đất**, không bao giờ tới điểm `+3000 ft` ở 10,85 NM, rồi bay thẳng cắt ngược trở lại qua sân bay. Phép kiểm "độ cao đơn điệu không giảm" **không bắt được** (35 → 3.000 → 4.272 → 6.000 → 29.000 đều tăng). Phép kiểm rẻ tiền đúng là **tỷ lệ chiều-dài-mạch / cự-ly-thẳng của từng chặng** (> 1,05 là cung) và **góc rẽ giữa hai chặng liên tiếp** (> 120° gần như luôn là cung bị nén). Giữ lại các đỉnh trung gian, thưa dần theo "1 NM hoặc 15° — cái nào tới trước": giữ **thừa** cũng hại vì `reached()` bỏ qua fix nằm trong 4 giây bay.

**Đo thời điểm tại ĐÚNG điểm mình sẽ dùng, không phải điểm "gần đúng" bên cạnh.** Bộ đo của TSN đo thời điểm qua **ngưỡng 25R** nhưng bộ sinh lại đặt lệnh `MOVE` đầu tiên tại **TS25RTD** cách ngưỡng **400 m**; chênh lệch ấy biến thành **bước nhảy vị trí 523–579 m ở 65–75 ft** cho cả 14 chuyến đến — tàu bay biến mất ở chỗ này và hiện ra ở chỗ kia. Không phép kiểm "trôi dạt giữa hai mẫu liên tiếp" nào bắt được, vì bước nhảy do `MOVE` gây ra **không nằm trong vết** (engine ghi vị trí *sau* khi đã nhảy). Phép kiểm đúng: **cự ly giữa vị trí tàu lúc `DELRTE` và đích của `MOVE` đầu tiên**. Khi hiệu chuẩn phần dư thì có ba bẫy nối tiếp: (a) tại thời điểm `DELRTE` tàu thường **chưa tới** đích nên `d²` giảm đơn điệu — phải **ngoại suy**, tìm cực tiểu sẽ ra **dấu ngược**; (b) hiệu chỉnh phải **cộng dồn** vì vết dùng để đo đã mang sẵn hiệu chỉnh của vòng trước, ghi đè thì vòng lặp bật về 0; (c) dấu của hai đối tượng **ngược nhau** — `t_td` là mốc `DELRTE` (tàu tới muộn ⇒ dời muộn theo, `+`) còn `t_spawn` là lúc thả tàu (tàu tới muộn ⇒ thả sớm hơn, `−`).

**Khớp TỔNG mà không khớp TỪNG CHUYẾN: bốc ngẫu nhiên phương thức trong túi đúng số suất.** Để đạt tỷ lệ chia tải theo cửa, bộ dựng hồ sơ của TSN-LT đổ phương thức vào một túi đúng số suất của bảng rồi `random.shuffle` và chia theo thứ tự khe. **Tổng** mỗi cửa khớp bảng tuyệt đối, nên mọi phép kiểm chia tải đều ĐẠT — nhưng **10/33 chuyến bay sai hướng**: hai chuyến đi Hà Nội ra cửa NAM, hai chuyến đi Côn Đảo ra cửa BẮC, một chuyến từ Côn Đảo vào cửa BẮC. Dữ liệu để làm đúng đã có sẵn trong chính hồ sơ (`chang_bang_LT` + `huong_bay_bang_LT`, `can_cu: du_lieu_that`) — nó chỉ không được dùng. Cách đúng: gán theo **phương vị** từ sân bay tới điểm vào/ra của từng phương thức, đo lại từ geojson mỗi lần chạy. Lưu ý tiêu chí **"vòng thêm ít nhất"** (`d(sân→cửa) + d(cửa→đích) − d(sân→đích)`) **sai rõ rệt cho luồng đến**: điểm vào STAR cách sân bay rất khác nhau (MOXEB 31 NM, BMT 140 NM) nên cửa gần sân luôn thắng — 8 chuyến từ phía Bắc bị đẩy sang cửa TÂY. Điểm vào STAR không phải nơi tàu bay "ghé qua" mà là fix trên đường hàng không từ hướng đó.

**Một điểm có thể mang hai tên khác nhau giữa hai nguồn — thiếu alias là mất cả đoạn khống chế.** `SOKAN` trong KMZ và `SULUK` trong các kịch bản của dự án là **cùng một điểm** (lệch 3 m), nhưng bộ dựng chuỗi tra theo tên nên không khớp. Hậu quả: cả đoạn từ 25,8 NM đến 14,5 NM không tra được khống chế nào, dính ngay bẫy VMO ở trên. Khi nối dữ liệu từ hai nguồn khác nhau, **đối chiếu bằng toạ độ chứ đừng chỉ đối chiếu bằng tên**; điểm cách nhau dưới ~50 m gần như chắc chắn là một.

**Tốc độ chạy đà phải trích từ BADA, không đặt tay.** Dùng hai giá trị tròn 160 kt (thân hẹp) / 180 kt (thân rộng) cho VVTS-48F lệch tới **41 kt** so với BADA (A333: BADA 139 kt). Cách lấy đúng: đọc `Vstall(TO)` từ file `.OPF` của loại tàu rồi áp lịch tốc độ cất cánh jet **`1,2 × Vstall(TO) + 5 kt`** (leo qua 1.500 ft: `1,3 × Vstall(TO) + 10`). Việc này còn giải thích được hiện tượng khó hiểu: B78X cần **167 kt** nên ở 160 kt tàu *không bốc được*.

**Mục tiêu độ cao đúng bằng biên dưới (+FLxxx) rồi xuống tiếp: tàu rời độ cao từ điểm bắt đầu rẽ fly-by, trước khi qua fix** → ở ngang fix thấp hơn biên 200–470 ft. **Mục tiêu bằng biên trên sau đoạn bay bằng: ToD tính theo góc cố định 300 ft/NM** (`autopilot.py` dòng 27, 603), không xét V/S đạt được ở GS cao → cao hơn biên 242 ft. Để dự trữ 300 ft về phía trong cửa sổ (biên dưới + 300 / biên trên − 300), 500 ft cho biên dưới ngay trước một đoạn xuống; với điểm AT engine chính xác (sai số ≤ 72 ft trên 75 điểm).

> Ba bẫy trên đã được đưa vào chính sách mặc định `bien_co_du_tru` của `WebATM/server/ptb_targets.py` (Phase 7, 2026-12-09): lấy điểm qua `diem_cua_ptb` / `xuat_khong_che_kich_ban.py` là có sẵn dự trữ, giảm tốc sớm và giữ tốc độ. Khi **nối** nhiều PTB thành một chuỗi (STAR → IAP) hãy gọi `ap_dung_chinh_sach(chuoi, toc_do_xuat_hien)` trên chuỗi đã nối, để giới hạn tốc độ đầu IAP được đặt sớm ở fix cuối STAR và tốc độ vào được giữ trước giới hạn đầu tiên. Xem `_gen_vvdn_ptb_rnp_cuaso.py`.

**Trị số độ cao tại fix `RWxx` KHÔNG phải lúc nào cũng là độ cao qua ngưỡng — ba nghĩa khác nhau, không phân biệt được bằng cấu trúc đoạn.** Dữ liệu PTB chuẩn đặt tên fix đầu/cuối đường CHC là `RW<số hiệu>` (quy ước ARINC 424), nhưng trị số độ cao gắn vào đó có thể là:

| Nghĩa thật | Ví dụ đo được | Hậu quả nếu dùng thẳng |
|---|---|---|
| Độ cao qua ngưỡng | VVTS `ILS W 07R`: `RW07R @25 m` = 82 ft, sân cao 33 ft | đúng |
| **Mức giảm tối thiểu (MDA)** của tiếp cận LNAV | VVPB `RNP Z 09`: MAPT `RW09 @275 m` = 902 ft, sân cao 48 ft | 4/4 tàu qua ngưỡng ở **846–852 ft** trên mặt đường CHC, không hạ cánh |
| **Độ cao lên thẳng** của phương thức tiếp cận hụt | VVPQ `RNP Y/Z 28`: chặng `TF RW28` ở `320 m` = 1.050 ft, sân cao 23 ft | 6 tàu qua ngưỡng ở **1.027 ft** |

Cả ba đều nằm trong đoạn `role = common`, nên **không lọc được bằng vai trò đoạn**. Cách xử lý đã dùng: đối chiếu trị số công bố với **một nguồn độc lập** (cao độ sân bay, hoặc trị số suy từ `vpa_deg` + `tch_m` công bố của chính chặng đó); lệch quá 300 ft thì bỏ trị số công bố và ghi lý do. Khi chuỗi kết thúc ngay tại ngưỡng mà trị số cao hơn (cao độ sân + TCH) quá 200 ft thì hạ về độ cao qua ngưỡng thật — engine không có "bay bằng mắt" nên giữ nguyên MDA là tàu không bao giờ tiếp đất.

> **Phép kiểm rẻ tiền bắt được cả ba:** độ dốc từ điểm công bố cuối cùng tới **mặt đường CHC tại điểm chạy xả** phải ≤ 400 ft/NM. Đo tới *ngưỡng* thì quá chặt — VVTS có MAPT `TS510` ở 377 ft cách ngưỡng 0,53 NM (đó là mức tối thiểu LNAV, nằm **trên** đường hạ vì từ đó phi công bay bằng mắt), cho 552 ft/NM và loại sạch 352 chuyến đến trong khi mô phỏng thật đo được cả 22 chuyến đều chạm bánh.

**`airports.dat` thiếu 5 sân bay Việt Nam.** VVDH, VVDL, VVRG, VVTX, VVVD không có trong `bluesky/resources/navdata/airports.dat` nên tra cao độ sân bay trả về 0 ft **mà không báo lỗi**. VVDL cao 3.153 ft bị đặt ngưỡng ở 50 ft, trong khi điểm công bố liền trước ở 3.744 ft cách 2,01 NM → đoạn cuối đòi **1.834 ft/NM**, tàu qua ngưỡng khi còn 323 ft. Đừng để một nguồn thiếu dữ liệu trả về giá trị mặc định im lặng: hoặc suy từ trị số công bố (`vpa_deg` + `tch_m`), hoặc dừng và báo.

**Gộp hết các đoạn của một PTB = nối các phương án thay thế nhau.** Đây là bản dữ liệu-chuẩn của bẫy KMZ ở trên. VVTS `SID MALAY 2B` có **sáu** đoạn `role = common`; nối tất cả cho `TS828 12.959 ft → TS822 9.022 ft`. Quy tắc đúng: **chỉ nối hai đoạn khi đoạn sau bắt đầu đúng chỗ đoạn trước kết thúc**; đoạn không nối được vào đâu là một phương án riêng. Mỗi `transition` là một nhánh riêng, không phải phần nối tiếp của nhánh trước. Khử trùng lặp trước khi nối: AIP in lại cùng một đoạn ở nhiều trang.

**Đoạn cuối SID không có ràng buộc thì nội suy sẽ KÉO TÀU XUỐNG.** VVNB `NAH 3C`: `IKOLU +FL160` rồi `NAH` không ràng buộc; lấy mốc cuối mặc định 10.000 ft làm tàu tụt **6.300 ft ngay sau khi leo**. Mốc cuối phải là mục tiêu đã biết gần nhất, không phải một trị số mặc định.

**Ước lượng thời gian bay sai hàng chục giây.** Đã đo: trung bình 52 s, lớn nhất 85 s. Nếu kịch bản cần tàu chạm bánh đúng mốc thì **bắt buộc hiệu chuẩn** (bước 3). Và bù vào *mốc đi qua điểm vào* chứ không bù vào thời điểm tạo tàu — chuyến đầu thường phải sinh ngay tại thời điểm 0 nên giá trị âm bị kẹp và hiệu chuẩn mất tác dụng.

### 4.4 Bẫy khi **đo đạc** — dễ báo động giả

Bốn lỗi dưới đây từng làm kịch bản **đúng** bị báo sai:

| Cách đo sai | Hậu quả | Cách đo đúng |
|---|---|---|
| Dùng tốc độ tức thời của engine để phát hiện tàu "trôi" | Tại bước có lệnh `MOVE`, quãng đường dịch tàu bị quy ra tốc độ của một bước 0,05 s → **1021 kt** dù dịch chuyển thật chỉ 6,2 m/s | Tính từ **dịch chuyển giữa hai mẫu ghi** |
| Coi tàu đã chạm bánh là "đang tiếp cận" | Báo sai **49 cặp** xung đột trên không | Chỉ xét tàu còn đang bay (cao độ > 10 ft) |
| Đo lệch tim đường lăn mà gồm cả pha chạy đà | Đường CHC cách mọi đường lăn hàng trăm mét → số vô nghĩa | Lọc theo **cửa sổ thời gian lăn thật**, hoặc tốc độ < 25 kt |
| Đo lệch tim đường CHC không giới hạn phạm vi | Sau khi rời đất tàu ra khỏi đường CHC → đo được **2.208 m** | Chỉ xét lúc còn lăn bánh (cao độ < 10 ft) |

Và một lỗi kinh điển: tàu **đã hạ cánh xong** bị báo "đứng yên quá 600 s". Luôn loại tàu đã hoàn tất nhiệm vụ khỏi phép kiểm tra.

Bốn lỗi nữa đo được khi kiểm chứng kịch bản toàn mạng 21/12/2026:

| Cách đo sai | Hậu quả | Cách đo đúng |
|---|---|---|
| Dừng vòng lặp mô phỏng ngay khi `ntraf == 0` | Giữa một chuyến đi đã rời TMA và chuyến đến kế tiếp có khoảng trống **36 phút** (VVBM) → tàu sau không bao giờ được tạo, phép kiểm báo "thiếu tàu" | Chỉ dừng khi hết tàu **và** đã qua lệnh `CRE` cuối cùng |
| Lấy mốc mặt đất từ `airports.dat` | Thiếu 5 sân → mốc bằng 0, VVDL (sân cao 3.153 ft) bị báo "còn 3.267 ft AGL" trong khi tàu đã ở đúng độ cao ngưỡng | Lấy từ **chính lộ trình**: cao độ waypoint cuối = mặt đường CHC |
| Đối chiếu trần tốc độ theo toạ độ trên **mọi** PTB của sân | `NOCKA` của VVDN nằm trên 8 STAR nhưng chỉ `KUMUN 2L` công bố `-410` (221 kt) → báo 55 vi phạm đều là báo động giả | Chỉ đối chiếu với PTB mà **chuyến đó thật sự bay**; một fix xuất hiện ở nhiều chặng thì lấy trần nới lỏng nhất |
| Gom nhiều lượt bay cùng callsign thành một bản ghi | VNC919 bay **6 lượt** qua VVRG trong ngày; bản ghi sau đè bản ghi trước nên mọi phép đối chiếu thời gian đều sai | Giữ **danh sách** bản ghi theo (callsign, chiều, sân bay) rồi đối chiếu song ánh theo thứ tự thời gian |

> **Một callsign có thể bay nhiều lượt trong ngày** — mỗi lượt là một tàu riêng trong mô phỏng nên `acid` phải duy nhất, nếu không lệnh `CRE` thứ hai bị engine từ chối và bảng kế hoạch đếm thừa số tàu.

> **Khi kiểm chứng báo lỗi, hãy nghi ngờ tiêu chí trước — nhưng phải *chứng minh* tiêu chí sai bằng số liệu, không mặc định vậy.** Trong kịch bản VVDN xen kẽ: 7 lỗi thật, 4 lỗi tiêu chí.

### 4.5 Môi trường

- **Không** chạy mô phỏng trong tiến trình Flask của ứng dụng web — chạy headless riêng.
- **Phải chạy bằng đúng `.venv` của dự án.** `scipy` là bắt buộc, không phải tuỳ chọn: `bluesky/traffic/traffic.py` nạp `windsim` → `windfield`, mà `windfield` `import scipy.interpolate` ngay ở cấp module — thiếu `scipy` thì **không `import` nổi engine**, lỗi báo ở tận `bs.init()` nên dễ tưởng là hỏng cấu hình. Python hệ thống thường không có `scipy`. Cài đủ bằng `uv pip install -r requirements-dev.txt` (đã khai báo `scipy`, `shapely`, `pytest`).
- Đường dẫn repo chứa dấu tiếng Việt. Khi gọi `subprocess`, truyền đường dẫn qua **biến môi trường** và đặt `PYTHONUTF8=1`; đừng nhúng vào `-c` (Windows mã hoá đối số theo cp1252 và làm vỡ chữ có dấu).
- `_gen_kb5_1hour.py` **không có** `if __name__ == "__main__"` — `import` thẳng nó sẽ sinh ra 61 file rác. Lấy dữ liệu từ nó bằng AST (xem `_gen_vvdn_xenke_60min.py`, hàm `load_source_data`).

---

## Phần 5 — Dữ liệu dùng được

| Cần gì | Lấy ở đâu | Độ phủ |
|---|---|---|
| SID/STAR/IAP (tên + hình học) | `WebATM/static/data/vatm_kmz/procedures_index.json` + `procedures_all_nominal_tracks.geojson` | **24 sân bay, 1.470 phương thức** |
| SID/STAR/IAP RNP có **cao độ + tốc độ + tọa độ AIP** (chuẩn, AIRAC 2026-10-29) | `FTS Server/data/ptb/base/<AIRAC>/<ICAO>.json` qua `WebATM/server/ptb_resolver.py` (`tap_hieu_luc`) + `ptb_targets.diem_cua_ptb` (mục tiêu engine) hoặc `tools/airways/ptb/xuat_khong_che_kich_ban.py` (xuất `khong_che`) | **22 sân bay, 607 PTB RNP, 4 560 chặng**; chưa có PTB truyền thống (ILS/VOR/NDB) |
| SID/STAR có **cao độ + tốc độ** (số hóa tay, cũ) | `WebATM/server/<icao>_procedures.py` | **7 sân bay**: VVNB, VVGB, VVPQ, VVDN, VVCM, VVDL, VVLT |
| Tim đường CHC, đường lăn, bãi đỗ | `FTS Server/data/aerodrome_layout/.../airports/<ICAO>/` | VVDN, VVNB, VVTS |
| Tốc độ tiếp cận theo loại tàu bay | `APPROACH_SPEEDS` trong `_gen_kb5_1hour.py` | 20 loại |
| Chiều dài thân tàu bay | `AIRCRAFT_LENGTH_M` cùng file | 20 loại |
| Quy tắc phân cách đã số hoá | `FTS Server/data/compliance_rulesets/`, các `*_rules.json` | — |

### Kịch bản nhiều sân bay từ một kế hoạch bay

`_gen_mang_21122026.py` + `mang_21122026_rules.json` + `_verify_mang_21122026.py` sinh kịch bản cho **toàn bộ sân bay có chuyến trong một ngày** (21/12/2026: 21 sân, 2.144 lượt, giờ khai thác thật). Dùng lại được cho ngày khác bằng cách đổi đường dẫn kế hoạch bay trong file quy tắc. `_atwi_mang_21122026.py` chấm ATWI cho cả bộ, `_baocao_mang_21122026.py` xuất báo cáo Word so sánh.

Ba điều cần biết khi đọc kế hoạch bay `.xlsx` của dự án:

- **Cột A mang cả `ARR`/`DEP` lẫn `CNL`.** Dòng `CNL` là chuyến **bị huỷ**: không có ATD/ATA và không có `CRAFT_P`. Lọc chúng ra trước, nếu không sẽ tưởng là "dòng thiếu loại tàu" (đúng 133/1.690 dòng của ngày 21/12).
- **Cột N là loại tàu kế hoạch, cột O là loại tàu đã thực hiện.** Dùng cột O.
- **Khoảng 3 % lượt ghi mã loại không phải mã ICAO** (`ATEC`, `A350`, `737`, `B747`, `A32N`...). Giải theo thứ tự: file `.OPF` trực tiếp → `SYNONYM.NEW` của BADA (engine cũng tra ở đây, nên `GLF6 → GLEX__` là hợp lệ) → bảng ánh xạ trong file quy tắc, mỗi dòng kèm lý do và `can_xac_nhan`. Không giải được thì **bỏ chuyến** và ghi vào mục giới hạn dữ liệu.

> **Dữ liệu KMZ không có cao độ và tốc độ** — chỉ hình học 2D. Cao độ/tốc độ nằm trong bảng mã hoá của AIP (docx/PDF). Vì vậy sân bay ngoài 7 cái trên **chưa sinh được kịch bản đầy đủ** nếu chưa số hoá dữ liệu đó.
>
> Muốn thêm sân bay: viết `WebATM/server/<icao>_procedures.py` rồi đăng ký vào `PROCEDURE_REGISTRY` trong `capacity_scenario_engine.py` — **không phải sửa engine** (xem chú thích đầu file đó). Với PTB RNP, lấy điểm và `khong_che` từ dữ liệu chuẩn (`xuat_khong_che_kich_ban.py <ICAO>`) thay vì gõ tay; kịch bản mẫu dùng thẳng dữ liệu chuẩn: `_gen_vvdn_ptb_rnp_cuaso.py` (đọc `FTS Server/data/ptb/README.md` mục 3 về dấu `+`/`-`/`@` trước khi dùng).

---

## Phần 6 — Gặp vấn đề

| Hiện tượng | Nguyên nhân thường gặp |
|---|---|
| Mô phỏng chạy mãi không nhúc nhích | Lệnh `IC` có tiền tố `scenario/` thừa (mục 4.1) |
| Tàu bay biến mất giữa chừng | Tới waypoint cuối, hoặc dùng `ATDIST`+`DELAY` ghép chuỗi (4.1) |
| Tàu bay đứng yên vĩnh viễn | Thiếu lệnh `SPD` sau `VNAV ON` (4.1) |
| **Số tàu bay đồng thời tăng ĐƠN ĐIỆU, mô phỏng chậm dần** | Tàu hết nhiệm vụ không được thu hồi: lộ trình chỉ 1 waypoint, hoặc tàu đã hạ cánh đậu lại sân (4.1) |
| **Tàu bay thẳng mãi ở độ cao hành trình, không rẽ, không xoá** | Lộ trình chỉ có **một** `ADDWPT` — engine không vào nhánh xoá (4.1) |
| **Tàu leo/tăng tốc ì ạch mà kịch bản trông vẫn đúng** | `CRE` nhận tên tệp BADA (`A21N__`) thay vì mã ICAO (`A21N`) → rơi về hiệu năng B747-400 (4.1) |
| Tàu bay vọt đi hàng nghìn mét | Khoảng trống giữa hai lệnh `MOVE` (4.2) |
| Hai tàu lăn chồng lên nhau | Chưa giải xung đột khi lập lịch (4.2) |
| **Kết quả máy mình khác máy người khác** | **Hầu như luôn là `settings.cfg` sai `performance_model` (1.3)** — chạy `kiem_tra_moi_truong.py` mục 12 |
| Ứng dụng web không khởi động | Dùng nhầm `py` thay vì Python của môi trường ảo (1.5) |
| `git clone` báo `Filename too long` | Đặt repo ở đường dẫn ngắn (ví dụ `D:\FTS`) hoặc bật `core.longpaths` (1.1) |
| Clone xong thiếu hàng nghìn file | Cùng nguyên nhân trên — `git status` sẽ liệt kê file `D` (deleted) |

Nếu vẫn tắc: mở một mục trong Issues của repo, kèm **lệnh đã chạy**, **thông báo lỗi đầy đủ**, và kết quả `kiem_tra_moi_truong.py`.
