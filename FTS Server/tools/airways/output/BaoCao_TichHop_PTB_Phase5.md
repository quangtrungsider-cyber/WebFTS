# Báo cáo Phase 5: tích hợp 607 PTB RNP vào WebFTS

Ngày: 2026-12-09. Tiếp nối `BaoCao_ChuanHoa_PTB_Phase2-4.md`. Dữ liệu: `FTS Server/data/ptb/base/AIRAC-2026-10-29/` (22 sân bay) qua resolver `WebATM/server/ptb_resolver.py`.

## 1. Quyết định của người dùng (2026-12-09)

| Câu hỏi | Quyết định |
|---|---|
| Phạm vi | Chỉ 607 PTB RNP có bảng mã hóa; chưa nhập tay ≈ 450 PTB truyền thống |
| Đưa ràng buộc có dấu vào engine (ADDWPT chỉ nhận một giá trị) | **Biên ít thay đổi nhất**: AT_OR_ABOVE → biên dưới; AT_OR_BELOW → biên trên; BETWEEN → biên dưới khi lên (SID, missed approach, chặng sau MAPT), biên trên khi xuống (STAR, IAP); tốc độ AT_OR_BELOW → biên trên. Loại gốc và hai biên đi kèm để Phase 6 kiểm tra cả cửa sổ |
| Hình học hiển thị khác chu kỳ AIRAC (VVPQ, VVTS, VVNB, VVCM) | Chỉ gán cho PTB khớp tên; dựng lại hình học là việc riêng sau |

## 2. Thành phần đã cài đặt

| Thành phần | Tệp | Việc |
|---|---|---|
| Chính sách + dựng điểm | `WebATM/server/ptb_targets.py` | `muc_tieu_do_cao`, `muc_tieu_toc_do`, `diem_cua_ptb` (điểm theo thứ tự bay, tọa độ AIP → ngưỡng CHC → geojson hiển thị, mỗi nguồn phụ gắn `can_xac_nhan`), `khong_che_kich_ban` |
| REST API | `WebATM/server/ptb_api.py` (đăng ký trong `WebATM/app.py`) | `/api/ptb/airports`, `/api/ptb/<ICAO>?date=`, `/api/ptb/<ICAO>/procedures/<kind>/<name>?date=` (PTB + điểm + mục tiêu), `/api/ptb/<ICAO>/history/<kind>/<name>`, `/api/ptb/policy`; quyền `aixm.read` |
| Gán vào bản đồ | `FTS Server/tools/airways/ptb/gan_rang_buoc_hien_thi.py` | Ghi thuộc tính độ cao/tốc độ lên feature chặng và holding của 22 geojson hiển thị; thay `add_perf_from_aip.py` (đã xóa); chạy lại cho cùng kết quả; ghi qua file tạm |
| Xuất cho kịch bản | `FTS Server/tools/airways/ptb/xuat_khong_che_kich_ban.py` | JSON `phuong_thuc → diem[] → khong_che {alt_ft, loai bang/toi_thieu/toi_da/khoang, alt_ft_duoi/tren, spd_kt}` cho `*_rules.json` |
| Popup bản đồ | `frontend/src/ui/map/ProcedurePerfPopup.ts` | Hiện cửa sổ BETWEEN ("giữa … và … m"), dòng "Engine nhắm … ft (biên …)", cảnh báo `can_xac_nhan`; `tsc --noEmit` 0 lỗi, `npm run build` xong |
| Test | `FTS Server/tools/airways/ptb/tests/test_ptb_targets.py`, `test_ptb_api.py`, `test_gan_rang_buoc_hien_thi.py` | 24 test mới; toàn bộ 172 test (parser + PTB) pass; `ruff check` sạch |

Thuộc tính ghi lên feature chặng: `end_fix`, `alt_ft`, `alt_m` (chỉ khi AIP in mét), `alt_type`, `alt_lower_ft`/`alt_upper_ft` (BETWEEN), `alt_raw`, `speed_kt`, `speed_kmh`, `speed_type`, `speed_raw`, `start_*` (ràng buộc tại điểm IF đầu PTB), `target_alt_ft`, `target_alt_bound`, `perf_policy`, `perf_src` (lớp + trang AIP + ngày chart), `perf_can_xac_nhan`. Feature `Holding <fix>` nhận `alt_*`, `speed_raw` (tốc độ theo mực bay) và `perf_src`.

## 3. Kết quả gán vào hình học hiển thị (`gan_rang_buoc_bao_cao.json`)

| ICAO | PTB AIP | PTB khớp hiển thị | feature chặng thuộc PTB khớp | chặng gán | ràng buộc đầu chặng (IF) | holding gán | mơ hồ (bỏ) | ràng buộc không gán được |
|---|--:|--:|--:|--:|--:|--:|--:|--:|
| VVBM | 41 | 41 | 212 | 139 | 23 | 20 | 2 | 19 |
| VVCA | 17 | 17 | 104 | 69 | 15 | 12 | 1 | 9 |
| VVCI | 30 | 30 | 151 | 96 | 20 | 26 | 0 | 20 |
| VVCM | 6 | 2 | 10 | 0 | 0 | 5 | 0 | 20 |
| VVCR | 34 | 31 | 211 | 127 | 34 | 52 | 4 | 11 |
| VVCS | 18 | 18 | 93 | 65 | 17 | 10 | 0 | 9 |
| VVCT | 38 | 38 | 165 | 112 | 29 | 19 | 0 | 11 |
| VVDB | 7 | 7 | 46 | 18 | 9 | 8 | 0 | 8 |
| VVDH | 18 | 18 | 107 | 50 | 11 | 0 | 1 | 24 |
| VVDL | 25 | 23 | 92 | 0 | 0 | 21 | 0 | 97 |
| VVDN | 40 | 40 | 278 | 177 | 26 | 38 | 0 | 12 |
| VVNB | 96 | 14 | 14 | 0 | 0 | 32 | 1 | 70 |
| VVPB | 15 | 15 | 102 | 86 | 24 | 34 | 0 | 9 |
| VVPC | 21 | 20 | 124 | 59 | 15 | 17 | 0 | 21 |
| VVPK | 22 | 17 | 107 | 46 | 3 | 7 | 2 | 14 |
| VVPQ | 34 | 0 | 0 | 0 | 0 | 35 | 1 | 0 |
| VVRG | 19 | 19 | 78 | 58 | 11 | 11 | 1 | 15 |
| VVTH | 15 | 15 | 81 | 43 | 5 | 7 | 1 | 25 |
| VVTS | 56 | 7 | 0 | 0 | 0 | 32 | 1 | 54 |
| VVTX | 16 | 15 | 55 | 16 | 15 | 0 | 2 | 59 |
| VVVD | 14 | 14 | 36 | 24 | 4 | 14 | 1 | 1 |
| VVVH | 25 | 18 | 95 | 62 | 18 | 7 | 1 | 2 |
| **Tổng** | **607** | **419** | **2 161** | **1 247** | **279** | **407** | **19** | **510** |

Ghép tên PTB: đúng tên, bảng alias Phase 3 (`alias_ten_ptb.json`), quy tắc R2–R10 của `doi_soat_ptb.py`, và biến thể IAP "RNP 26Z" → "RNP Z 26". Ghép chặng: `A-B` → fix cuối B (TF/RF/AF/DF), `CF X` → path + fix, `VI`/`CA` → path không fix; `THR`/`RWY11` → fix `RWxx` duy nhất của PTB; hậu tố `-#N` (VVTX) bỏ qua; chặng tới fix không ghi ràng buộc nhưng đoạn kế tiếp mở đầu bằng `IF` tại cùng fix có ghi → dùng ràng buộc đó.

**Vì sao 510 ràng buộc không gán được** (theo path terminator: TF 300, HM 95, IF 58, CF 21, DF 20, CA 10, FA 6):
- VVDL và VVCM: geojson hiển thị chỉ có một LineString cho cả PTB (không có chặng), nên không gán được theo chặng (97 + 20). Cần dựng lại hình học theo chặng.
- VVNB, VVTS, VVPQ: hình học thuộc chu kỳ AIRAC khác (tên PTB và tên fix khác, ví dụ VVDH LUTUT so với LERNU của AIP) → 70 + 54 + 0.
- HM (95): chặng holding trong chuỗi; feature holding hiển thị được gán từ bảng holding riêng (407 feature), nhưng 16 fix có 2–3 bộ ràng buộc holding khác nhau trong AIP (danh sách trong `mo_ho`) nên không gán, không đoán.
- CA/FA (16): chặng không có fix, hiển thị không có feature tương ứng.
- 3 mơ hồ VVCR ILS Y 20L (`CR209/CR201/CR202-CR293`): cùng fix cuối CR293 nhưng hai ràng buộc khác nhau trong AIP → bỏ, ghi báo cáo.

Toàn bộ 510 mục được liệt kê theo PTB trong `FTS Server/tools/airways/ptb/gan_rang_buoc_bao_cao.json` (`rang_buoc_khong_gan`).

## 4. Kiểm tra

- API chạy trên dữ liệu thật: 22 sân bay, VVDN 40 PTB / 17 holding / 58 waypoint; `RNP Z 35L` 14 điểm, 100 % tọa độ AIP, chặng sau `RW35L` (MAPT) nhận hướng "lên".
- Gán geojson chạy hai lần liên tiếp cho cùng md5 trên 22 file (idempotent); thuộc tính cũ của `add_perf_from_aip.py` trên VVBM bị xóa và gán lại.
- 172 test pass (62 parser + 110 công cụ PTB, trong đó 24 test mới); `ruff check` sạch cho `tools/airways/ptb`, `ptb_resolver.py`, `ptb_targets.py`, `ptb_api.py`, `app.py`.
- Frontend: `tsc --noEmit` 0 lỗi; `npm run build` xong (19,7 s). Chưa kiểm tra popup bằng mắt trong ứng dụng đang chạy.

## 5. Chạy lại

```
python -I -X utf8 "FTS Server/tools/airways/ptb/gan_rang_buoc_hien_thi.py" --apply          # 22 geojson
python -I -X utf8 "FTS Server/tools/airways/ptb/xuat_khong_che_kich_ban.py" VVDN --kind STAR --out rules_ptb_VVDN.json
python -m pytest -q "FTS Server/tools/airways/ptb/tests"
cd frontend && npm run build
```

## 6. Việc tiếp theo

1. **Phase 6**: sinh kịch bản từ `xuat_khong_che_kich_ban.py` cho một sân bay khớp tốt (VVDN hoặc VVBM), chạy headless, kiểm tra quỹ đạo so với **cả cửa sổ** (`lower_ft`/`upper_ft`), không chỉ giá trị mục tiêu.
2. Dựng lại hình học hiển thị theo chặng cho VVDL, VVCM (một đường/PTB) và theo AIRAC mới cho VVPQ, VVTS, VVNB (việc riêng, đã chốt để sau).
3. Bốn điểm dữ liệu cần đối chiếu chart: VVVH GUKAL 1H tại IDOTA (`+FL130 -2150`), VVDN KANGU lệch 548 m, VVPQ RNP X/Y/Z 10 (MIHER 220 m → PQ501 900 m), 119 PTB không ghi đường CHC.
4. Nối bộ sinh kịch bản hiện có (`capacity_scenario_engine.py`, các `vv*_procedures.py` viết tay) sang đọc `ptb_targets.diem_cua_ptb` thay cho tuple tay; chưa làm trong Phase 5 vì mỗi module sân bay còn chứa hình học đường CHC và transition riêng.
