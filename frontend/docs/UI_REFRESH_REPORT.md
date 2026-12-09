# Báo cáo chỉnh giao diện nền tảng WebFTS (2026-12-09)

Nhánh `claude/charming-babbage-b9398b`, 17 commit, mỗi bước một commit. Phạm vi: phần nền tảng React
(`frontend/src/pages`, `components`, `modules`, `i18n`, `styles`). Màn hình bản đồ mô phỏng
(`frontend/src/ui/**`, `WebATM/static/css/style.css`) không đổi (diff = 0 dòng; kiểm tra bằng
ảnh `ui-after/live-simulation-*.png` và giá trị tính toán: body 12 px, màu panel theo `style.css`).

Tài liệu đi kèm: `UI_STYLE_GUIDE.md` (token, cỡ chữ, bố cục, bảng tương phản), `src/components/ui/README.md`
(cách dùng thành phần), `ui-before/README.md` và `ui-after/README.md` (ảnh trước/sau).

## 1. Các bước và commit

| # | Commit | Nội dung |
|---|---|---|
| 1 | f77b2cb | Khảo sát: 12 ảnh trước, danh sách dấu vết "AI làm", bảng thành phần lặp |
| 2 | 68e9e8c | Token mới (`index.css`), lớp thành phần (`styles/components.css`), `UI_STYLE_GUIDE.md` |
| 3 | 2902e74 | `components/ui/*` (Button, PageHeader, Toolbar, Panel, DataTable, StatusBadge, EmptyState, LoadingState, Alert, FormField, Tabs, DefinitionList, Stat, Modal) + khóa `status.*`, `common.*` |
| 4 | e01d40e | Sidebar, Header (chỉ tìm kiếm/ngôn ngữ/theme/tài khoản), Breadcrumb, Đăng nhập 360 px, bỏ MUI |
| 5 | 9d29ecd | Tổng quan: nghiên cứu đang làm, kịch bản gần đây, lần chạy gần nhất, dữ liệu AIXM hiệu lực |
| 6 | ad33344 | Cỡ chữ nền tảng chỉ áp vào `#react-root` để bản đồ giữ 12 px |
| 7 | ffc71b9 | Nghiên cứu |
| 8 | e24d318 | Khung Mô phỏng trực tiếp (lớp phủ ScenarioLauncher) |
| 9 | 6c2df6b | Kịch bản (+ CapacityConfigEditor, WeatherConfigEditor, SimpleScenarioBuilder) |
| 10 | 34a0207 | Dữ liệu AIXM (+ AerodromeLayoutTab) |
| 11 | 62afb2e | Báo cáo KPI |
| 12 | ddd446e | Xem lại mô phỏng (+ RecordingBrowser, ReplayDetailPanel, ReplayTimelineControls, ReplayMapViewer) |
| 13 | fba6b09 | Mô phỏng, Monte Carlo, Hồ sơ minh chứng, Cổng trưởng thành, Cài đặt, Quản lý người dùng |
| 14 | 4d9a50a | Tải công việc ATWI |
| 15 | ca0ad29 | Nhóm dữ liệu kịch bản: Sân bay, Phân khu, Đường HK, Điểm báo cáo, Tuyến bay SID/STAR, Nhu cầu, Ràng buộc, Quy tắc, Thời tiết, BADA, OfflineMapView, BadaAircraftDetailModal |
| 16 | (commit này) | Ảnh sau, README, báo cáo |

Kiểm tra sau mỗi trang: `npm run type-check` sạch, `npm run build` (production) sạch, ảnh hai theme.

## 2. `style={{` theo file (trước → sau; mục tiêu < 10)

| File | Trước | Sau | Còn lại vì |
|---|---|---|---|
| pages/kpi/AtwiWorkloadPage.tsx | 529 | 2 | độ rộng thanh tỉ trọng theo dữ liệu |
| pages/KpiReportsPage.tsx | 220 | 0 | |
| pages/ScenariosPage.tsx | 177 | 0 | |
| pages/AixmManagerPage.tsx | 171 | 1 | độ rộng thanh tiến trình |
| pages/DashboardPage.tsx | 100 | 0 | |
| pages/MonteCarloPage.tsx | 89 | 1 | độ rộng thanh tiến trình |
| pages/BadaPage.tsx | 85 | 0 | |
| modules/simulation/ScenarioLauncher.tsx | 83 | 2 | tọa độ hai bảng nổi kéo thả |
| pages/StudiesPage.tsx | 82 | 0 | |
| modules/replay/ReplayDetailPanel.tsx | 69 | 0 | |
| pages/AirportsPage.tsx | 61 | 1 | chấm màu phương thức khớp màu đường trên bản đồ |
| pages/RoutesAirwaysPage.tsx | 51 | 2 | chấm màu loại phương thức khớp bản đồ |
| pages/MaturityGatePage.tsx | 49 | 0 | |
| pages/EvidencePage.tsx | 44 | 0 | |
| pages/AirwaysPage.tsx | 44 | 3 | chấm màu dự thảo/chính thức khớp bản đồ |
| pages/AerodromeLayoutTab.tsx | 41 | 0 | |
| pages/TrafficDemandPage.tsx | 39 | 1 | tọa độ menu thao tác (position fixed) |
| pages/SectorsPage.tsx | 32 | 1 | chấm màu phân khu khớp đa giác trên bản đồ |
| pages/ReplayPage.tsx | 31 | 0 | |
| pages/SettingsPage.tsx | 31 | 0 | |
| pages/RulesPage.tsx | 27 | 0 | |
| pages/WeatherPage.tsx | 23 | 0 | |
| pages/ConstraintsPage.tsx | 21 | 0 | |
| modules/replay/ReplayTimelineControls.tsx | 21 | 0 | |
| components/BadaAircraftDetailModal.tsx | 20 | 0 | |
| components/layout/Header.tsx | 20 | 0 | |
| modules/replay/RecordingBrowser.tsx | 20 | 0 | |
| pages/WaypointsPage.tsx | 17 | 0 | |
| components/layout/Sidebar.tsx | 17 | 0 | |
| pages/auth/LoginPage.tsx | 7 | 0 | |
| pages/SimulationsPage.tsx | 5 | 0 | |
| components/OfflineMapView.tsx | 5 | 2 | `height` từ prop; màu vạch chú giải = màu lớp FIR |
| components/ui/DataTable.tsx | – | 1 | `maxHeight` từ prop |
| ui/PlaybackTimeline.tsx (màn hình bản đồ, ngoài phạm vi) | 27 | 27 | không đụng |

Emoji trong phần nền tảng: 0 (trước: 80 ATWI, 59 KPI, 18 AIXM, 8 Monte Carlo, 7 Kịch bản, 6 ScenarioLauncher, 4 Tổng quan).
Còn ký tự `→` chỉ trong chú thích mã và trong `src/core/*`, `src/data/*` (màn hình bản đồ). `@mui/material`: không còn import nào.
Mã màu hex trong TSX nền tảng chỉ còn ở màu đối tượng bản đồ (phân khu, đường bay, FIR, lớp mặt đất) — là dữ liệu hiển thị.

## 3. i18n

Từ điển gộp `vi.ts`/`en.ts` + module theo trang trong `src/i18n/pages/` (đăng ký ở `pages/index.ts`):
auth 15, dashboard 31, studies 14, simulation 50, scenarios 123, aixm 144, kpi 182, replay 65, misc 104,
atwi 304, scenarioData 280 khóa mỗi ngôn ngữ. Khóa cũ giữ nguyên; giá trị VI của một số nhãn điều hướng
đổi (xem mục 5). Không trùng khóa giữa các module; không module nào ghi đè khóa của `vi.ts`.

Chuỗi cố ý không qua i18n (định danh kỹ thuật/dữ liệu): tên nhà cung cấp AI (Rule-based, Claude, Gemini),
công thức và tên biến ATWI (`Localized_Load_sec`…), đơn vị (NM, ft, kt, fpm, FL), mã tab `SID/STAR/IAP/HOLDING`
ở chế độ thô của trang Tuyến bay, placeholder ví dụ (`VVDN`, `sk-ant-...`), giá trị mặc định form Monte Carlo,
đường dẫn mặc định AIXM (`WebFTS v1/AIXM 5.1/AIXM.zip`), tên kịch bản do SimpleScenarioBuilder sinh ra.

Chuỗi tiếng Anh còn hiển thị nhưng ngoài phạm vi (không sửa Python/API/services): thông điệp lỗi `err.message`
từ các `services/*Api.ts` và backend; `utils/atwi.ts validateAtwiModelClientSide()`; nội dung báo cáo tuân thủ
9 mục từ API KPI; ghi chú phân khu trong dữ liệu KMZ.

## 4. Nội dung giả/cứng đã bỏ

- Tổng quan: "Quick Actions", "Environment Status" OPERATIONAL/CONNECTED cứng, "Last Data Sync" = giờ render.
- AIXM: hero/portal, bảng tệp bịa (`EXPORT_Export_AIXM5.1_…`), 4 ô PASSED và console W-003/W-012 giả ở tab Kiểm tra,
  số fallback 22/242/972 ở panel chi tiết → nay hiển thị dữ liệu thật từ `validateDataset`/`features`.
- KPI: "Governance Traceability", "PDF export (coming soon)", "calibration later step".
- ATWI: ô roadmap "Step 13", "Pipeline Locked", "ATWI Workload Foundation"; ngưỡng 60/75/90 cứng → lấy từ mô hình đang chọn.
- Hồ sơ minh chứng: gói "EVP-2024-001" với hash và 4 artifact giả. Cổng trưởng thành: 4 thẻ cổng, checklist,
  sổ rủi ro RSK-01/02, nút "Submit for ERB Review" → bảng cổng từ `gateApi`.
- Cài đặt: form cấu hình hệ thống giá trị cứng (localhost:5000…), 3 mục menu chết. Mô phỏng: "Mock content".
- BADA: ô "Độ phủ 100 %", đoạn "Nhận định…", trường "Wing Type: Fixed Wing" không có trong API.
- Replay: "ATC Replay Terminal", "Outstanding performance!", lớp phủ phát sáng.

## 5. Điểm cần người dùng quyết định

1. **Font Inter chưa cài**: `@font-face` và job vendor đã sẵn, nhưng `npm install @fontsource-variable/inter`
   bị chặn trong phiên tự động. Chạy `cd frontend && npm install @fontsource-variable/inter && npm run build`;
   trước đó giao diện rơi về Segoe UI/system-ui.
2. **Tài khoản demo** ở trang đăng nhập chỉ hiện khi `NODE_ENV !== 'production'`; `npm run build` là bản production.
3. **Nhãn điều hướng VI** mới: Studies = "Nghiên cứu", Scenarios = "Kịch bản", Waypoints = "Điểm báo cáo",
   Routes = "Tuyến bay SID/STAR", Traffic Demand = "Nhu cầu hoạt động bay", Evidence = "Hồ sơ minh chứng".
   Mức tải ATWI: Normal/Watch/High/Critical → Thấp/Trung bình/Cao/Quá tải (`atwi.band.*`).
4. **AIXM**: nhật ký tiến trình nhập là mô phỏng phía client (timer 450 ms) — giữ cơ chế, câu trung tính; bỏ hẳn hay không?
   Fallback summary giả 22/242/972 và dữ liệu so sánh mẫu nằm trong `aixm_api.py` (Python, không sửa).
5. **Mock phía services**: `evidenceApi.ts` (3 gói cứng), `gateApi.ts` (1 cổng cứng) không gọi mạng; nút "Tạo gói minh chứng"
   để `disabled` vì chưa có API. UserManagementTab: Thêm/Sửa/Xóa chưa gắn API (như cũ).
6. **KPI**: bảng vector KPI vẫn ẩn (`SHOW_KPI_VECTOR = false`, giữ điều kiện cũ); trạng thái KPI/tuân thủ đặt ở `kpi.status.*`.
7. **Kịch bản**: chi tiết thêm hai nhóm "Thời tiết" và "Phương thức bay" từ dữ liệu sẵn có; nút primary theo trạng thái
   (Kiểm tra → Đóng băng → Xuất .scn). ScenarioLauncher/Studies/TrafficDemand vẫn dùng `alert()`/`confirm()` của trình duyệt.
8. **ATWI**: giá trị mặc định cứng trong state (`studyId`, `scenarioId`, `reviewUser='VATM FTS Team'`, danh sách sân bay) gửi lên API — giữ nguyên.
9. **Nhu cầu hoạt động bay**: menu còn "Sửa"/"Xóa" chỉ báo "chưa hỗ trợ"; cân nhắc ẩn đến khi có API.
10. **BADA**: hàng Family H vẫn gắn nhãn cố định "Ngoài phạm vi fleet dân dụng" vì API không có trường đánh giá.
