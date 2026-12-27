"""Mọi route GHI/PHÁ phải đòi xác thực — và route cố ý mở phải vẫn mở.

Ngày 25/12/2026 rà bằng ast toàn bộ `WebATM/server/`: **31 trong 173 route không
có bất kỳ phép kiểm quyền nào**, trong đó có những route xoá tệp, tải tệp lên,
đổi cấu hình máy chủ và khởi động lại engine mô phỏng. Không có hàng rào toàn cục
nào bù vào: `@app.before_request` ở `WebATM/app.py` chỉ lọc phiên. Và máy chủ
nghe ở `0.0.0.0:8082` nên cả mạng gọi tới được, không riêng máy tại chỗ.

Tệp này khoá kết quả của đợt vá lại. Hai nhóm bài, theo đúng hai cách hỏng:

1. **Thủng** — ai đó thêm route GHI/PHÁ mới mà quên decorator, hoặc gỡ decorator
   của một route đã vá. Bài `test_route_ghi_pha_doi_xac_thuc` bắt bằng cách gọi
   thật không kèm token.
2. **Khoá nhầm** — ai đó quét một lượt rồi gắn decorator cho cả `/health` hay
   `/api/auth/login`, làm hỏng health check của Docker hoặc chính đường đăng
   nhập. Bài `test_route_co_y_mo_phai_van_mo` bắt chiều ngược lại.

Không gọi engine, không gọi mạng ngoài: chỉ dựng Flask app rồi gõ cửa từng route.
Thân yêu cầu cố ý để rỗng/không hợp lệ — hàng rào quyền phải chặn TRƯỚC khi vào
thân hàm, nên không bài nào chạm tới việc thật.
"""

from __future__ import annotations

import os
import re

import pytest
from flask import Flask

from WebATM.server.auth_manager import create_jwt_token

# ---------------------------------------------------------------------------
# Route GHI/PHÁ — gọi không token phải bị chặn
# ---------------------------------------------------------------------------

#: (phương thức, đường dẫn). Gom theo đúng thứ tự mức độ nguy hiểm đã đánh giá.
ROUTE_PHAI_CHAN: tuple[tuple[str, str], ...] = (
    # --- phá hoại / thực thi -------------------------------------------
    ("post", "/api/server/restart-engine"),   # giết rồi khởi động lại engine
    ("post", "/api/server/reconnect"),
    ("post", "/api/server/disconnect"),
    ("delete", "/api/bluesky/scenario/x.scn"),  # xoá tệp
    ("post", "/api/simulation/command"),      # phát lệnh tuỳ ý xuống engine
    # --- đổi cấu hình ---------------------------------------------------
    ("post", "/api/server/config"),
    ("post", "/api/bluesky/configure-base-path"),
    ("put", "/api/settings/platform"),
    ("post", "/api/settings/platform/ai-test"),  # gọi API tính phí
    # --- ghi dữ liệu ----------------------------------------------------
    ("post", "/api/bluesky/upload/scenario"),
    ("post", "/api/bluesky/analyze-report"),
    ("post", "/api/aerodrome-layout/import-xplane"),
    ("post", "/api/aerodrome-layout/datasets/x/activate"),
    # --- đọc: lộ cấu trúc thư mục máy chủ / cấu hình --------------------
    ("get", "/api/bluesky/list/scenario"),
    ("get", "/api/bluesky/browse/scenario"),
    ("get", "/api/bluesky/browse/scenario/con"),
    ("get", "/api/bluesky/filestatus"),
    ("get", "/api/server/config"),
    ("get", "/api/settings/platform"),
    ("get", "/api/settings/platform/ai-status"),
    ("get", "/api/simulation/export-word-report"),
    ("get", "/api/aircraft/models"),
    # --- đọc: dữ liệu sân bay -------------------------------------------
    ("get", "/api/aerodrome-layout/datasets"),
    ("get", "/api/aerodrome-layout/active"),
    ("get", "/api/aerodrome-layout/discover"),
    ("get", "/api/aerodrome-layout/datasets/x/airports"),
    ("get", "/api/aerodrome-layout/active/airports/VVTS/layers"),
    # --- dò cổng tới máy tuỳ ý (quét mạng nội bộ) -----------------------
    ("get", "/api/server/status"),
    ("post", "/api/server/status"),
)

#: Route CỐ Ý để ngỏ. Gắn decorator vào đây là hỏng thứ khác.
ROUTE_CO_Y_MO: tuple[tuple[str, str, str], ...] = (
    ("get", "/health", "health check của Docker/giám sát"),
    ("get", "/status", "health check của Docker/giám sát"),
    ("post", "/api/auth/login", "chính đường đăng nhập — khoá là không ai vào được"),
)


@pytest.fixture(scope="module")
def client():
    """Flask app đủ route, KHÔNG nối engine."""
    from WebATM.server.aerodrome_layout_api import register_aerodrome_layout_routes
    from WebATM.server.auth_api import register_auth_routes
    from WebATM.server.bluesky_server_status import register_server_status_routes
    from WebATM.server.platform_settings_api import register_platform_settings_routes
    from WebATM.server.routes import register_basic_routes
    from WebATM.server.session_manager import SessionManager

    app = Flask(__name__)
    app.config["TESTING"] = True
    # `register_basic_routes` cần session_manager; ba bộ còn lại chỉ cần app.
    register_basic_routes(app, SessionManager())
    for dang_ky in (
        register_server_status_routes,
        register_platform_settings_routes,
        register_aerodrome_layout_routes,
        register_auth_routes,
    ):
        dang_ky(app)
    return app.test_client()


@pytest.mark.parametrize(
    ("phuong_thuc", "duong_dan"),
    ROUTE_PHAI_CHAN,
    ids=[f"{m.upper()} {p}" for m, p in ROUTE_PHAI_CHAN],
)
def test_route_ghi_pha_doi_xac_thuc(client, phuong_thuc, duong_dan):
    """Gọi KHÔNG kèm token phải ra 401/403.

    Chấp nhận cả 404: một vài route có tham số đường dẫn mà đồ gá này không dựng
    đủ bối cảnh. Thứ KHÔNG được phép là 2xx hay 5xx — 2xx nghĩa là người lạ làm
    được việc, 5xx nghĩa là yêu cầu đã VÀO tới thân hàm rồi mới nổ, tức là hàng
    rào quyền đứng sai chỗ.
    """
    r = getattr(client, phuong_thuc)(duong_dan, json={})
    assert r.status_code in (401, 403, 404), (
        f"{phuong_thuc.upper()} {duong_dan} trả {r.status_code} khi KHÔNG có"
        f" token — route này phải đòi xác thực."
    )


@pytest.mark.parametrize(
    ("phuong_thuc", "duong_dan", "ly_do"),
    ROUTE_CO_Y_MO,
    ids=[p for _m, p, _r in ROUTE_CO_Y_MO],
)
def test_route_co_y_mo_phai_van_mo(client, phuong_thuc, duong_dan, ly_do):
    """Chiều ngược lại: quét một lượt rồi gắn decorator cho cả ba route này là
    hỏng health check hoặc khoá luôn đường đăng nhập.

    Không so mã trạng thái: `/api/auth/login` trả ĐÚNG 401 cho thân rỗng vì
    không có tài khoản nào khớp — đó là nó làm việc, không phải bị chặn. Phân
    biệt bằng HÌNH DẠNG phản hồi: hàng rào `require_auth`/`require_permission`
    trả `{"error": ...}`, còn `auth_api.login` trả `{"message": ...}`.
    """
    r = getattr(client, phuong_thuc)(duong_dan, json={})
    than = r.get_json(silent=True) or {}
    assert than.get("error") not in ("Unauthorized", "Forbidden"), (
        f"{phuong_thuc.upper()} {duong_dan} bị hàng rào quyền chặn — route này"
        f" phải để ngỏ: {ly_do}."
    )


# ---------------------------------------------------------------------------
# Hàng rào không được đứng SAU việc thật
# ---------------------------------------------------------------------------


def test_chan_truoc_khi_vao_than_ham(client):
    """Với route phá hoại nhất — khởi động lại engine — phải chắc rằng yêu cầu
    của người lạ KHÔNG hề đi vào thân hàm. Nếu quyền bị kiểm muộn hơn
    `_kill_process_on_ports` thì engine đã chết trước khi bị từ chối."""
    r = client.post("/api/server/restart-engine", json={"server_ip": "localhost"})
    assert r.status_code == 401, r.get_data(as_text=True)
    # Thân hàm trả JSON có khoá "success"; hàng rào trả {"error": ...}.
    assert "success" not in (r.get_json() or {})


def test_co_quyen_thi_qua_duoc_hang_rao(client):
    """Mặt kia: admin phải vẫn làm được việc — nếu không thì "vá bảo mật" chỉ là
    làm hỏng tính năng.

    Chọn route ĐỌC cấu hình AI chứ không phải `/api/server/config`: cái sau cần
    `current_app.bluesky_proxy` mà đồ gá này cố ý không nối engine, nên nó trả
    500 vì thiếu bối cảnh — một thất bại của đồ gá, không phải của hàng rào.
    """
    token = create_jwt_token({"id": "u-admin", "username": "admin", "role": "admin"})
    r = client.get(
        "/api/settings/platform", headers={"Authorization": f"Bearer {token}"}
    )
    assert r.status_code == 200, r.get_data(as_text=True)
    assert "aiGeneration" in r.get_json()


# ---------------------------------------------------------------------------
# Phía giao diện: 403 KHÔNG được phá phiên
# ---------------------------------------------------------------------------

_GOC_KHO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_AUTH_PROVIDER = os.path.join(
    _GOC_KHO, "frontend", "src", "auth", "AuthProvider.tsx"
)


def test_bo_chan_fetch_khong_dieu_huong_cung():
    """Bộ chặn fetch TUYỆT ĐỐI không được gán `window.location.href`.

    Trước 26/12 nó gán `'/unauthorized'` khi gặp 403 và `'/login?redirect=…'`
    khi gặp 401. Cả hai đều sai theo hai cách:

    * Ứng dụng dùng `HashRouter`, nên đường dẫn thật nằm sau dấu thăng. Gán một
      đường dẫn KHÔNG có dấu thăng thì Flask trả `index.html` qua nhánh SPA, app
      khởi động lại với hash rỗng rồi nhảy về dashboard — không bao giờ tới được
      trang định tới.
    * Đó là TẢI LẠI TOÀN TRANG. Vòng dò `/api/server/status` chạy 10 giây một
      lần, nên chỉ cần một lượt dò bị từ chối là mất sạch phiên radar đang mở.

    Điều hướng theo quyền là việc của `ProtectedRoute` (dùng `<Navigate>` của
    React Router), không phải của bộ chặn fetch. Bài này kiểm MÃ NGUỒN chứ không
    kiểm bản build: bản build phụ thuộc bộ rút gọn nên chuỗi đổi dạng theo từng
    phiên bản webpack, còn ở nguồn thì ý định hiện rõ ràng.

    Không có bộ chạy test frontend nào trong dự án (`npm test` chỉ `exit 1`),
    nên bất biến này được canh từ đây thay vì dựng cả một khung kiểm thử mới.
    """
    if not os.path.exists(_AUTH_PROVIDER):
        pytest.skip("Không tìm thấy frontend/src/auth/AuthProvider.tsx")
    with open(_AUTH_PROVIDER, encoding="utf-8") as f:
        nguon = f.read()
    # Bỏ phần chú thích khối: chính chú thích giải thích vì sao KHÔNG làm vậy
    # có nhắc lại nguyên văn đoạn mã cũ.
    khong_chu_thich = re.sub(r"/\*.*?\*/", "", nguon, flags=re.DOTALL)
    khong_chu_thich = re.sub(r"//[^\n]*", "", khong_chu_thich)
    assert not re.search(r"location\s*\.\s*href\s*=", khong_chu_thich), (
        "AuthProvider.tsx lại gán `window.location.href` — điều hướng theo quyền"
        " phải đi qua ProtectedRoute/React Router, xem lý do ở docstring."
    )


def test_vai_khong_du_quyen_bi_tu_choi_403(client):
    """`viewer` đăng nhập hợp lệ nhưng không có `simulation.command_send` →
    phải 403 chứ không phải 401: phân biệt "chưa đăng nhập" với "không đủ
    quyền" là thứ người dùng cần để biết phải làm gì tiếp."""
    token = create_jwt_token({"id": "u-v", "username": "v", "role": "viewer"})
    r = client.post(
        "/api/simulation/command",
        json={"command": "HOLD"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 403, r.get_data(as_text=True)
