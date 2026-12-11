# Trang "Tuyến bay SID/STAR" đọc tham số phương thức từ lớp PTB chuẩn (AIP) — 2026-12-11

## 1. Việc đã làm

Trước đây trang `/#/scenarios/routes` chỉ có hai chế độ: dữ liệu engine kịch bản (8 sân bay mã hóa tay trong
`WebATM/server/vv*_procedures.py`) và hình học KMZ thô. Các sân bay còn lại (VVCA, VVCR, VVCS, VVPB, …) chỉ hiện
đường vẽ kèm câu "chưa có bảng điểm báo cáo / độ cao / tốc độ theo thứ tự".

Dữ liệu AIP có cấu trúc đã tồn tại từ 2026-12-09 trong lớp PTB chuẩn `FTS Server/data/ptb/base/AIRAC-2026-10-29/`
(Phase 0–7: 22 sân bay, 607 PTB RNP, 4 560 chặng, 275 vòng chờ, 741 waypoint) và REST `/api/ptb/*`, nhưng trang
chưa đọc. Thay đổi lần này:

| Phần | Thay đổi |
|---|---|
| `WebATM/server/ptb_api.py` | `/api/ptb/<icao>` thêm trường `holding_fixes` (tọa độ fix vòng chờ, từ waypoint list AIP; không có thì từ hình học hiển thị và gắn `can_xac_nhan`; không có ở đâu thì bỏ qua). Bổ sung, không đổi trường cũ. Test trong `tools/airways/ptb/tests/test_ptb_api.py`. |
| `frontend/src/services/ptbApi.ts` | Client `/api/ptb/*`, ghép chặng AIP ↔ điểm mục tiêu của `ptb_targets.diem_cua_ptb`, định dạng ràng buộc giữ dấu AIP. |
| `frontend/src/pages/routes/PtbProcedureDetail.tsx` | Bảng chặng theo đoạn (chung / chuyển tiếp / tiếp cận hụt): fix, PT, hướng, cự ly, tọa độ, độ cao, tốc độ, mục tiêu engine, độ dốc/VPA/TCH; cảnh báo `can_xac_nhan`; bản đồ chuỗi điểm theo từng đoạn, chồng hình học KMZ cùng tên. |
| `frontend/src/pages/routes/PtbHoldingDetail.tsx` | Vòng chờ: hướng vào, vòng rẽ, thời gian/tốc độ theo điều kiện FL, độ cao, PTB dùng vòng chờ, vị trí fix. |
| `frontend/src/pages/RoutesAirwaysPage.tsx` | Ô "Nguồn" (AIP / Kịch bản / Hình học KMZ) khi sân bay có hơn một nguồn; mặc định AIP > kịch bản > KMZ. Hai chế độ cũ giữ nguyên; hợp đồng `/api/airports/*` không đổi. |

Không ghi đè tệp dữ liệu nào (không cần sao lưu). Không đổi mã Python ngoài `ptb_api.py`.

## 2. Nguyên tắc hiển thị

- Độ cao / tốc độ giữ **nguyên dấu AIP**: `≥` (at or above), `≤` (at or below), `=` (at), `A – B` (cửa sổ); dòng mờ
  là chuỗi in trong bảng AIP kèm đơn vị bản in (m, FL, km/h). FL là mức bay (áp suất chuẩn).
- Cột "Mục tiêu engine" là giá trị một điểm theo chính sách **biên có dự trữ** (Phase 7, `ptb_targets.bien_co_du_tru`),
  không phải số AIP; chỉ để đối chiếu với kịch bản.
- Tọa độ có dấu `*` lấy từ nguồn phụ (hình học hiển thị hoặc ngưỡng đường CHC) và được cảnh báo `can_xac_nhan`.
  Fix không có tọa độ ở nguồn nào vẫn có trong bảng nhưng không vẽ lên bản đồ. **Không bịa tọa độ.**
- Mỗi đoạn AIP vẽ một đường riêng; không tự nối đoạn chuyển tiếp vào đoạn chung (thứ tự nối là suy luận).
- Hình học KMZ cùng tên (sau chuẩn hóa R1/R6/R9 của `alias_ten_ptb.json`) được chồng mờ để người đọc đối chiếu
  chuỗi điểm bảng mã hóa với đường vẽ công bố.

## 3. Bao phủ theo sân bay (lớp base AIRAC-2026-10-29, tập hiệu lực 2026-12-11)

Cột "chỉ có KMZ": tên trong `procedures_index.json` không khớp tên PTB nào — PTB truyền thống (VOR/ILS/NDB) không
có bảng mã hóa, hoặc KMZ thuộc AIRAC khác (VVPQ, VVTS, VVNB, VVCM — xem báo cáo đối soát Phase 3).

| ICAO | SID | STAR | IAP | Holding | chặng | có độ cao | có tốc độ | PTB cần xác nhận | WP AIP | fix thiếu tọa độ AIP | KMZ SID/STAR/IAP/HOLD | chỉ có KMZ SID/STAR/IAP |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| VVBM | 12 | 20 | 9 | 17 | 211 | 158 | 7 | 0 | 45 | 2 | 28/36/26/16 | 16/16/17 |
| VVCA | 6 | 6 | 5 | 11 | 107 | 81 | 24 | 0 | 38 | 2 | 14/12/17/13 | 8/6/12 |
| VVCI | 10 | 14 | 6 | 10 | 205 | 139 | 17 | 23 | 3 | 48 | 22/19/12/8 | 22/19/12 |
| VVCM | 2 | 2 | 2 | 7 | 34 | 28 | 1 | 0 | 13 | 2 | 2/1/5/5 | 2/1/3 |
| VVCR | 9 | 9 | 16 | 26 | 285 | 190 | 8 | 0 | 0 | 61 | 19/17/23/14 | 11/8/9 |
| VVCS | 8 | 6 | 4 | 7 | 111 | 80 | 3 | 0 | 27 | 2 | 17/8/11/8 | 9/2/11 |
| VVCT | 18 | 14 | 6 | 17 | 197 | 135 | 14 | 32 | 0 | 48 | 32/15/17/17 | 32/15/11 |
| VVDB | 3 | 2 | 2 | 3 | 46 | 26 | 8 | 1 | 21 | 0 | 7/8/6/5 | 4/6/4 |
| VVDH | 4 | 8 | 6 | 11 | 119 | 77 | 34 | 3 | 42 | 2 | 10/14/15/5 | 6/6/9 |
| VVDL | 6 | 13 | 6 | 13 | 134 | 97 | 37 | 0 | 51 | 1 | 4/13/9/8 | 0/0/3 |
| VVDN | 8 | 24 | 8 | 17 | 291 | 179 | 55 | 3 | 58 | 10 | 26/41/28/21 | 18/17/20 |
| VVNB | 15 | 65 | 16 | 13 | 1044 | 544 | 246 | 12 | 112 | 0 | 7/13/13/15 | 1/5/13 |
| VVPB | 7 | 5 | 3 | 10 | 124 | 104 | 3 | 0 | 0 | 44 | 19/13/5/14 | 14/8/2 |
| VVPC | 8 | 7 | 6 | 19 | 136 | 83 | 20 | 15 | 0 | 46 | 15/12/15/14 | 8/5/14 |
| VVPK | 8 | 8 | 6 | 18 | 148 | 92 | 12 | 0 | 48 | 2 | 20/22/12/17 | 12/14/11 |
| VVPQ | 11 | 11 | 12 | 12 | 221 | 144 | 9 | 1 | 43 | 10 | 9/8/5/16 | 9/8/5 |
| VVRG | 8 | 8 | 3 | 12 | 99 | 71 | 8 | 0 | 27 | 2 | 26/20/15/9 | 18/12/12 |
| VVTH | 4 | 5 | 6 | 12 | 86 | 65 | 28 | 1 | 30 | 1 | 8/11/8/10 | 4/6/2 |
| VVTS | 30 | 13 | 13 | 9 | 631 | 248 | 113 | 13 | 131 | 17 | 84/48/28/17 | 84/48/21 |
| VVTX | 4 | 6 | 6 | 9 | 104 | 70 | 21 | 3 | 32 | 2 | 17/21/32/10 | 17/21/32 |
| VVVD | 7 | 6 | 1 | 8 | 43 | 29 | 4 | 0 | 0 | 18 | 9/10/13/12 | 9/10/13 |
| VVVH | 7 | 12 | 6 | 14 | 184 | 130 | 20 | 12 | 20 | 38 | 21/24/12/10 | 21/24/12 |
| **Tổng** | **195** | **264** | **148** | **275** | **4 560** | **2 770** | **692** | **119** | | | | |

Sân bay chỉ có nguồn kịch bản + KMZ (không có trong eAIP): **VVGB, VVLT** (dữ liệu của hai sân bay này thuộc lớp SUP
theo thiết kế, chưa có tệp SUP).

## 4. Còn thiếu và vì sao

1. **≈ 450 PTB truyền thống** (VOR / ILS / NDB và SID/STAR cũ) không có bảng mã hóa trong eAIP → chỉ có hình học KMZ;
   trang vẫn xem được qua nguồn "Hình học KMZ". Muốn có tham số phải nhập tay từ chart theo mục 8 của
   `FTS Server/data/ptb/README.md` (mọi chặng `can_xac_nhan`).
2. **5 sân bay không có waypoint list trên các trang bảng đã tải** (VVCR 61 fix, VVCT 48, VVCI 48, VVPC 46, VVPB 44;
   thêm VVVH 38, VVVD 18): chặng vẫn đầy đủ độ cao / tốc độ / hướng / cự ly, nhưng tọa độ phải lấy từ hình học hiển thị
   (`*`, `can_xac_nhan`) hoặc không có → không vẽ được điểm đó. Nguồn tọa độ chính thức là trang WAYPOINT LIST / AD 2.24
   của từng sân bay; cần tải thêm các trang đó vào `aip_inventory.json` rồi chạy lại Phase 1–3.
3. **119 PTB có cờ `can_xac_nhan`** (chủ yếu VVCT 32, VVCI 23, VVPC 15, VVTS 13, VVNB 12, VVVH 12): phần lớn là PTB không
   ghi đường CHC trên trang bảng hoặc giá trị suy luận; trang hiển thị cảnh báo kèm lý do, không che.
4. **Hình học KMZ của VVPQ / VVTS / VVNB / VVCM thuộc AIRAC khác** tên PTB (ví dụ VVPQ KMZ `ADBOP 3D` vs AIP `HOTUN 1C`):
   lớp chồng "KMZ cùng tên" không tìm thấy cặp, chỉ còn chuỗi điểm AIP. Việc dựng lại hình học cho 4 sân bay này là việc
   riêng (quyết định 3, README mục 10).
5. Trang dùng tập hiệu lực **hôm nay** (`/api/ptb/<icao>` không truyền `date`); chưa có ô chọn ngày để xem SUP tương lai.

## 5. Kiểm tra đã chạy

- `pytest FTS Server/tools/airways/ptb/tests/test_ptb_api.py test_ptb_targets.py`: 27 → 27 passed (thêm assert `holding_fixes`).
- `cd frontend && npm run type-check && npm run build`: sạch.
- Server dev cổng 8082, đăng nhập admin, mở `/#/scenarios/routes`: VVCA (SID/STAR/IAP/Holding), VVPQ (ba nguồn, STAR,
  Holding PQ210), VVCR (IAP ILS Z 02L với tiếp cận hụt và cảnh báo thiếu tọa độ), nguồn "Kịch bản" và "Hình học KMZ"
  của VVPQ vẫn như cũ. Lỗi console duy nhất: 404 `static/tiles/world.pmtiles` (có sẵn, không liên quan).
- Đối chiếu tay với trang PDF eAIP gốc (`PDF AIP/eAIP_2026-10-29/`): VVCA BANSU 1D, VVPQ TATEM 1B, VVCR ILS Z 02L,
  VVCS BODOD 1E, VVTH KAMGO 1P — khớp từng chặng (fix, PT, hướng, cự ly, độ cao thô, tốc độ thô, độ dốc).
