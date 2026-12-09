# Giao diện nền tảng — ảnh chụp TRƯỚC khi chỉnh (2026-12-09)

Ảnh chụp 1440×900 bằng `frontend/scripts/ui-screenshots.py`, tài khoản demo `admin`,
ngôn ngữ VI, dữ liệu thật của máy phát triển (gần như rỗng: 1 study seed, chưa có bản ghi mô phỏng).

| Trang | Dark | Light |
|---|---|---|
| Đăng nhập | `login-dark.png` | `login-light.png` |
| Tổng quan | `dashboard-dark.png` | `dashboard-light.png` |
| Studies | `studies-dark.png` | `studies-light.png` |
| Scenarios | `scenarios-dark.png` | `scenarios-light.png` |
| AIXM Manager | `aixm-manager-dark.png` | `aixm-manager-light.png` |
| KPI Reports | `kpi-reports-dark.png` | `kpi-reports-light.png` |

## Dấu vết "AI làm" ghi nhận được

- Emoji làm icon dù FontAwesome 6 đã vendored: 80 chỗ ở `kpi/AtwiWorkloadPage`, 59 ở `KpiReportsPage`,
  18 ở `AixmManagerPage`, 8 `MonteCarloPage`, 7 `ScenariosPage`, 4 `DashboardPage` (📁 🎬 📹 📊 làm nền thẻ `opacity: 0.05`).
- Ngôn ngữ tiếp thị: "Executive Operations Dashboard", "Initializing Executive Dashboard...", "Platform Readiness",
  "Launch Live Console", "Quick demo sign-in", đoạn giới thiệu sản phẩm + radar quay ở trang đăng nhập.
- Trộn ngôn ngữ: sidebar "Tổng quan" cạnh "Studies / Scenarios / Live Simulation"; "TOTAL STUDIES";
  trạng thái enum thô `DRAFT / REVIEW / IN_ANALYSIS / FROZEN`; nhãn form tiếng Anh trong trang tiếng Việt.
- Trang trí kiểu landing page: bo góc 16 px, bóng/glow nút, chấm trạng thái phát sáng, nhãn in hoa giãn cách,
  tiêu đề 28 px / 800, 4 thẻ KPI số 42 px bằng 0.
- Trang Tổng quan: "Quick Actions" lặp sidebar, "Environment Status" toàn OPERATIONAL/CONNECTED cứng,
  "Last Data Sync" là `new Date()` lúc render.
- Style inline `style={{…}}`: AtwiWorkloadPage 535, KpiReportsPage 220, ScenariosPage 177, AixmManagerPage 171,
  DashboardPage 100, MonteCarloPage 89, BadaPage 85, ScenarioLauncher 83, StudiesPage 82 (xem bảng đầy đủ ở báo cáo cuối).
- Bảng màu slate rất đậm (`#0b1120`, `#111827`, `#38bdf8`), chữ trắng tinh `#f8fafc`; nhiều mã màu cứng
  (`#1e293b`, `#38bdf8`, `#94a3b8`) trong AixmManagerPage nên theme light không đổi màu được.
- Header có 3 nút "+ Studies / + Scenarios / Live Simulation" lặp sidebar; ô tìm kiếm bo tròn 20 px.
- Font Inter được khai báo trong `--font-family` nhưng không được tải (không có @font-face, không CDN) → rơi về Segoe UI.
- MUI (`@mui/material`) chỉ dùng ở LoginPage, UnauthorizedPage, ProtectedRoute, UserManagementTab; các trang còn lại không dùng.

## Thành phần lặp giữa các trang (ứng viên dùng chung)

| Thành phần | Xuất hiện ở | Cách làm hiện tại |
|---|---|---|
| Tiêu đề trang (h1 24 px/700 + mô tả) | mọi trang | mỗi trang tự viết inline, cỡ/độ đậm lệch nhau (24–28 px, 700–800) |
| Thẻ/panel (nền card, viền, bo 16 px, padding 24) | mọi trang | inline, lặp ~60 lần |
| Bố cục danh sách trái + chi tiết phải (320px / 1fr) | Studies, Scenarios, Evidence, Replay, KPI | inline grid |
| Hàng danh sách chọn được (viền trái 4 px khi chọn) | Studies, Scenarios, Evidence, KPI tabs | inline, màu khác nhau |
| Nhãn trạng thái (pill) | Dashboard, Studies, Scenarios, AIXM, KPI, Evidence | inline rgba theo từng trang, chữ in hoa enum thô |
| Thanh tab ngang (gạch chân 2 px) | AIXM, ScenarioDataTabs, Settings, KPI | inline, màu cứng ở AIXM |
| Tab dọc bên trái | KPI Reports | inline |
| Nút chính / phụ / nguy hiểm | mọi trang | inline, bo 6–8 px, có bóng |
| Trường form (label 13 px + input/select/textarea) | Studies, Scenarios, Settings, AIXM import | inline lặp ~40 lần |
| Thanh bộ lọc (select + checkbox) | Studies, Scenarios, KPI catalogue | inline |
| Trạng thái rỗng (icon lớn mờ + câu) | Dashboard, Studies, Scenarios, ComingSoonPage | inline, câu tiếng Anh |
| Trạng thái tải / lỗi | mọi trang | chữ "Đang tải..." hoặc spinner inline, banner đỏ inline |
| Toast thông báo | AIXM, Settings | inline fixed |
| Lưới "ô thông tin" (nhãn in hoa 12 px + giá trị) | Studies chi tiết, Scenarios chi tiết, AIXM drawer | inline |
| Bảng dữ liệu | AIXM (datasets, files), KPI (vector, catalogue), Replay | `<table>` inline hoặc div-grid |
