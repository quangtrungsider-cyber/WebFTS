# Báo cáo Phase 7: chốt chính sách đưa ràng buộc PTB vào engine

Ngày: 2026-12-09. Tiếp nối Phase 6 (`FTS Server/scenario/BaoCao_KiemChung_VVDN_PTB_RNP_CuaSo.md`). Nhánh `ptb/phase7-chinh-sach-bien-du-tru`.

## 1. Quyết định của người dùng (2026-12-09)

Khuyến nghị ở mục 6 của báo cáo Phase 6 được chốt nguyên văn thành chính sách mặc định, tên `bien_co_du_tru`, thay cho `bien_it_thay_doi_nhat` (Phase 5):

| Phần | Quy tắc | Tham số |
|---|---|---|
| AT | đúng giá trị | – |
| AT_OR_ABOVE | biên dưới + dự trữ | `du_tru_ft = 300` |
| AT_OR_BELOW | biên trên − dự trữ | 300 |
| BETWEEN rộng ≥ 2 × dự trữ | theo hướng bay: lên → biên dưới + dự trữ, xuống → biên trên − dự trữ | 300 |
| BETWEEN hẹp hơn | trung điểm cửa sổ (`alt_bien = "giua"`) | – |
| Biên dưới đang xuống, điểm có mục tiêu kế tiếp trong chuỗi thấp hơn biên | biên dưới + dự trữ lớn (tàu sẽ xuống tiếp ngay sau fix, engine rời độ cao từ điểm rẽ fly-by) | `du_tru_bien_duoi_truoc_xuong_ft = 500`, **giả định, `can_xac_nhan`** |
| Tốc độ AIP tại fix F | đặt ở F (`spd_nguon = AIP`) **và** ở fix liền trước (`giam_toc_som`; nếu fix trước đã có giới hạn thấp hơn thì giữ cái thấp hơn) | – |
| Điểm không có tốc độ sau một giới hạn | giữ giới hạn trước đó (`giu_toc_do`) | – |
| Điểm trước giới hạn đầu tiên (STAR/IAP) | tốc độ vào do bộ sinh kịch bản cung cấp (`xuat_hien`); không có thì để trống, không bịa | – |
| Tốc độ CRE tại fix xuất hiện | min(tham số kịch bản, mục tiêu chính sách tại fix đó) | – |

300 ft = 2 lần dung sai đo của Phase 6; 500 ft được suy từ độ hụt 212 ft còn lại ở LINDA với dự trữ 300. Cả hai là tham số, không phải quy định AIP, nên ghi `can_xac_nhan` trong `vvdn_ptb_rnp_cuaso_rules.json`.

## 2. Cài đặt

| Thành phần | Tệp | Thay đổi |
|---|---|---|
| Chính sách | `WebATM/server/ptb_targets.py` | `CHINH_SACH = "bien_co_du_tru"`, `THAM_SO`; `muc_tieu_do_cao(alt, huong, du_tru)` trả thêm `du_tru_ft`, biên `giua`; **`ap_dung_chinh_sach(chuoi, spd_xuat_hien)`** áp phần phụ thuộc chuỗi (500 ft, giảm tốc sớm, giữ tốc độ) lên một danh sách điểm đã nối, idempotent; `muc_tieu_chuoi_legs` cho công cụ hiển thị; `diem_cua_ptb(..., spd_xuat_hien)` và `khong_che_kich_ban` (thêm `du_tru_ft`, `spd_nguon`, `spd_kt_aip`; `spd_loai = "bang"` chỉ khi là AT của AIP) |
| REST API | `WebATM/server/ptb_api.py` | `/api/ptb/policy` trả `tham_so`; `/api/ptb/<ICAO>/procedures/<kind>/<name>` trả điểm theo chính sách mới |
| Geojson hiển thị | `FTS Server/tools/airways/ptb/gan_rang_buoc_hien_thi.py` | mục tiêu tính trên **cả chuỗi chặng** của PTB; thuộc tính mới `target_alt_reserve_ft`, `target_spd_kt`, `target_spd_src`; đã chạy `--apply` cho 22 sân bay (chỉ đổi các thuộc tính `target_*`/`perf_policy`, hình học và số liệu gán trong `gan_rang_buoc_bao_cao.json` giữ nguyên: 1 247 chặng, 407 holding) |
| Popup bản đồ | `frontend/src/ui/map/ProcedurePerfPopup.ts` | nhãn "giữa cửa sổ", hiện dự trữ, dòng "Engine nhắm tốc độ … (giảm tốc sớm cho fix kế / giữ giới hạn trước đó / tốc độ vào)"; `tsc` 0 lỗi, `npm run build` xong |
| Xuất kịch bản | `FTS Server/tools/airways/ptb/xuat_khong_che_kich_ban.py` | `_nguon.tham_so`; `khong_che` mang các trường mới |
| Kiểm chứng | `FTS Server/scenario/vvdn_ptb_rnp_cuaso_rules.json`, `_gen_vvdn_ptb_rnp_cuaso.py`, `_verify_vvdn_ptb_rnp_cuaso.py` | khối `bien_the.CS2` → `chinh_sach` (mô tả chữ để bộ kiểm chứng tái hiện độc lập); bộ sinh gọi `ap_dung_chinh_sach` trên chuỗi STAR→IAP và hạ tốc độ CRE theo quy tắc cuối bảng trên; bộ kiểm chứng tái hiện chính sách từ mô tả chữ (không import `ptb_targets`), A5 kiểm thêm tốc độ CRE; bỏ `--bien-the`; `git rm` ba file `VVDN-PTB-RNP-CUASO-CS2.*` (còn ở commit `c6c4776`) |
| Test | `FTS Server/tools/airways/ptb/tests/` | 118 test pass (`test_ptb_targets` viết lại: tham số hóa `muc_tieu_do_cao`, chuỗi 500 ft, chuỗi tốc độ, idempotent, `muc_tieu_chuoi_legs`; `test_ptb_api`, `test_gan_rang_buoc_hien_thi` ghim giá trị mới); `ruff check` sạch trên các file đổi |

Số liệu ghim trong test (fixture VVXX): TAWAN `+1200` đang xuống trước DN351 → 4 437 ft (`lower`, dự trữ 500); DN351 `-450 +305` (1 000–1 476 ft, hẹp hơn 600) → 1 238 ft (`giua`, dự trữ 238); XXTHR `@23` → 75 ft; DN351 −230 kt (AIP) kéo về TAWAN (`giam_toc_som`) và giữ ở XXTHR (`giu_toc_do`).

## 3. Kiểm chứng lại qua engine (VVDN 35L, 33 tàu A320, cùng kịch bản Phase 6)

Chạy `_gen` rồi `_verify` (mô phỏng headless, 1 mẫu/s, đo tại mẫu gần fix nhất). Phần tĩnh A1–A5 đạt 5/5: 260 ADDWPT trùng tọa độ AIP trong 5 m; **251 mục tiêu độ cao/tốc độ trong `.scn` trùng chính sách tái hiện độc lập**; tốc độ CRE đúng quy tắc. Phần động:

| Mục | CS1 (Phase 5, biên ít thay đổi nhất) | CS2 (thử ở Phase 6) | **Phase 7 (`bien_co_du_tru`)** |
|---|---|---|---|
| B1–B4, B7 (xuất hiện, không trôi, tới fix cuối, lệch ngang, qua ngưỡng) | ĐẠT | ĐẠT | ĐẠT |
| B5 độ cao trong cửa sổ AIP (dung sai 150 ft) | 190/192 | 190/192 | **192/192** |
| B6 CAS ≤ giới hạn AIP + 10 kt | 22/35 | 34/35 | 34/35 |
| Dư so với biên dưới khi xuống: trung vị / số fix âm / thấp nhất | 0 ft / 17 / −474 | +300 / 3 / −212 | **+500 / 2 / −41** |
| Dư so với biên trên: trung vị / số fix âm / thấp nhất | 0 ft / 6 / −242 | +300 / 0 / ≥ +173 | +300 / 0 / +173 |
| Điểm AT (75): sai số lớn nhất | 72 ft | – | 60 ft |
| CAS − giới hạn: trung vị / lớn nhất / số fix > +10 | – / +94 / 13 | 0 / – / 1 | 0 / **+17** / 1 |
| CAS tối đa dưới 10 000 ft (24 tàu STAR) | 350 kt (11 tàu) | 297 kt | 297 kt (0 tàu ≥ 300) |

Theo loại biên: AT 75/75, AT_OR_ABOVE→biên dưới 86/86, AT_OR_BELOW→biên trên 17/17, BETWEEN→biên dưới (SID) 4/4, BETWEEN→biên trên (STAR) 10/10. Quy tắc 500 ft được áp cho 81 mục tiêu; dư thực tế tại fix trung vị 500 ft.

Hai điều còn lại, đều là hành vi engine đã nêu ở Phase 6 mục 5, không phải lỗi dữ liệu hay chính sách:

1. **LINDA (`+FL120`, rồi KONGA `−1850 m`)**: STA06 11 992 ft, STA12 11 959 ft — vẫn thấp hơn biên dưới 8 và 41 ft dù mục tiêu 12 500, vì engine rời độ cao từ điểm bắt đầu rẽ fly-by (1,3–1,5 km trước fix). Dự trữ 500 đưa độ hụt từ 212 ft (CS2) về 41 ft, đạt trong dung sai 150 ft. Sửa gốc là engine giữ ràng buộc đến khi qua fix.
2. **NOCKA (`+FL100`, `−410 km/h` = 221 kt), STA16 KUMUN 2L**: tàu bay 221 kt suốt từ KUMUN (tốc độ CRE đã hạ 280 → 221) nhưng tại mẫu gần fix nhất (2,3 km, fly-by góc lớn) CAS là 238 kt; vết cho thấy CAS nhô 221 → 239 trong ~45 s đúng lúc tàu bằng mức ở 10 500 ft rồi quay về 221. Trong 55 lần bằng mức của 24 tàu STAR chỉ 2 lần nhô > 10 kt, cả hai tại NOCKA (STA15 +17, STA16 +23). Ở CS2 cùng fix đo 283 kt vì tốc độ vào 280 chưa được hạ. Cần soi engine (bằng mức trùng rẽ fly-by góc lớn); chính sách không thể hạ thêm vì không có fix nào trước NOCKA.

Tệp kết quả: `FTS Server/scenario/VVDN-PTB-RNP-CUASO.scn` (md5 `c2c815aae67ab823905686ca4d5542ab`, sinh lại cho cùng md5), `.plan.json`, `.ketqua.json`; `.track.json` sinh lại khi chạy (không commit).

## 4. Chạy lại

```
.venv\Scripts\python.exe -m pytest -q "FTS Server\tools\airways\ptb\tests"
.venv\Scripts\python.exe -X utf8 "FTS Server\scenario\_gen_vvdn_ptb_rnp_cuaso.py"
.venv\Scripts\python.exe -X utf8 "FTS Server\scenario\_verify_vvdn_ptb_rnp_cuaso.py"          # ~5 phút; --static: chỉ A1–A5
.venv\Scripts\python.exe -X utf8 "FTS Server\tools\airways\ptb\gan_rang_buoc_hien_thi.py" --apply
cd frontend && npm run build
```

Bộ sinh dừng nếu `rules['chinh_sach']` (tên, tham số) khác `ptb_targets`, để mô tả chữ cho bộ kiểm chứng không trôi khỏi mã.

## 5. Việc còn mở

- **Xác nhận hai tham số** 300 / 500 ft với người có thẩm quyền về khai thác (hiện là giả định từ số đo engine).
- **Sửa engine** (ngoài phạm vi dữ liệu PTB): giữ ràng buộc độ cao tới khi qua fix thay vì xuống từ điểm rẽ fly-by; ToD theo V/S đạt được thay cho góc cố định 300 ft/NM; soi cú nhô tốc độ khi bằng mức trùng rẽ góc lớn (NOCKA). Khi engine sửa, có thể hạ dự trữ: chỉ cần đổi `THAM_SO` và chạy lại bộ kiểm chứng.
- Kiểm chứng mới chỉ ở VVDN 35L, A320, không holding / missed approach / phân cách. Sân bay khác và loại tàu khác (B787, ATR72) chưa đo.
- Hình học hiển thị dựng lại cho VVDL, VVCM, VVPQ, VVTS, VVNB nằm trên nhánh `claude/gracious-lehmann-b5b86d` (worktree), chưa gộp; sau khi gộp cần chạy lại `gan_rang_buoc_hien_thi.py --apply`.
- ≈ 450 PTB truyền thống (VOR / ILS / NDB) chưa nhập tay; 119 PTB không ghi đường CHC trên trang bảng; các điểm "còn mở" ở README `data/ptb` mục 10 vẫn giữ.
