# Giao diện nền tảng — ảnh chụp SAU khi chỉnh (2026-12-09)

Ảnh chụp 1440×900 bằng `frontend/scripts/ui-screenshots.py` (bản build production), tài khoản demo
`admin`, ngôn ngữ VI, dữ liệu thật của máy phát triển. Ảnh `live-simulation-*.png` chụp bằng kịch bản
kiểm tra riêng để xác nhận màn hình bản đồ không đổi (body 12 px, màu theo `style.css`).

| Trang | Dark | Light |
|---|---|---|
| Đăng nhập | `login-dark.png` | `login-light.png` |
| Tổng quan | `dashboard-dark.png` | `dashboard-light.png` |
| Nghiên cứu | `studies-dark.png` | `studies-light.png` |
| Kịch bản | `scenarios-dark.png` | `scenarios-light.png` |
| Kịch bản › Sân bay | `airports-dark.png` | `airports-light.png` |
| Kịch bản › Phân khu | `sectors-dark.png` | `sectors-light.png` |
| Kịch bản › Điểm báo cáo | `waypoints-dark.png` | `waypoints-light.png` |
| Kịch bản › BADA | `bada-dark.png` | `bada-light.png` |
| Mô phỏng trực tiếp (bản đồ + lớp phủ) | `live-simulation-dark.png` | `live-simulation-light.png` |
| Xem lại mô phỏng | `replay-dark.png` | `replay-light.png` |
| Mô phỏng (hàng đợi) | `simulations-dark.png` | `simulations-light.png` |
| Dữ liệu AIXM | `aixm-manager-dark.png` | `aixm-manager-light.png` |
| Monte Carlo | `monte-carlo-dark.png` | `monte-carlo-light.png` |
| Báo cáo KPI | `kpi-reports-dark.png` | `kpi-reports-light.png` |
| Tải công việc ATWI | `atwi-workload-dark.png` | `atwi-workload-light.png` |
| Hồ sơ minh chứng | `evidence-dark.png` | `evidence-light.png` |
| Cổng trưởng thành | `maturity-gate-dark.png` | `maturity-gate-light.png` |
| Cài đặt | `settings-dark.png` | `settings-light.png` |

Chụp lại: khởi động server (`WEB_PORT=8090`), rồi
`WEBFTS_URL=http://localhost:8090 python frontend/scripts/ui-screenshots.py frontend/docs/ui-after`.
