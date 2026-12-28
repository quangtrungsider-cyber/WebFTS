"""Giới hạn tần suất cho ba route gọi ra ngoài (`WebATM/server/rate_limit.py`).

Quyền trả lời "ai được gọi", không trả lời "được gọi bao nhiêu lần". Ba route
gửi yêu cầu TÍNH PHÍ tới nhà cung cấp AI bằng khoá lưu trên máy chủ:

    POST /api/settings/platform/ai-test   (trực tiếp)
    POST /api/scenarios/ai-generate       (qua ai_scenario_generator)
    POST /api/bluesky/analyze-report       (qua ai_service.analyze_docx)

Không bài nào ở đây gọi ra mạng thật: nhánh `rule_based` của `ai-test` xử lý
hoàn toàn cục bộ, và hai route kia luôn bị chặn ở tầng giới hạn trước khi chạm
tới nhà cung cấp.

Đồng hồ được tiêm bằng `monkeypatch` thay vì `sleep`: cần kiểm cả trần THEO GIỜ,
mà chờ thật một giờ thì không phải là kiểm thử.
"""

from __future__ import annotations

import os
import re

import pytest
from flask import Flask

from WebATM.server import rate_limit as rl
from WebATM.server.auth_manager import create_jwt_token


@pytest.fixture(autouse=True)
def so_sach():
    """Mỗi bài bắt đầu với sổ theo dõi rỗng — nếu không thì thứ tự chạy bài sẽ
    quyết định kết quả, đúng kiểu phụ thuộc ngầm khó truy nhất."""
    rl.xoa_lich_su()
    yield
    rl.xoa_lich_su()


@pytest.fixture
def dong_ho(monkeypatch):
    """Đồng hồ giả, chỉ tiến khi được bảo."""

    class _Dong:
        def __init__(self) -> None:
            self.t = 1000.0

        def tien(self, giay: float) -> None:
            self.t += giay

    d = _Dong()
    monkeypatch.setattr(rl.time, "monotonic", lambda: d.t)
    return d


@pytest.fixture
def client(tmp_path, monkeypatch):
    from WebATM.server import platform_settings_api as psa
    from WebATM.server.platform_settings_api import register_platform_settings_routes

    monkeypatch.setattr(psa, "_SETTINGS_FILE", tmp_path / "platform_settings.json")
    app = Flask(__name__)
    app.config["TESTING"] = True
    register_platform_settings_routes(app)
    return app.test_client()


def _quyen(role: str = "admin", ai: str = "u-admin") -> dict[str, str]:
    # `create_jwt_token` tự đặt `sub` = `user["id"]`, và `rate_limit._danh_tinh`
    # đọc đúng `sub` — đó là mắt xích làm cho hạn mức tách được theo người.
    token = create_jwt_token({"id": ai, "username": ai, "role": role})
    return {"Authorization": f"Bearer {token}"}


def _goi(client, headers=None):
    """Một lượt `ai-test` dùng nhánh rule_based — KHÔNG gọi ra mạng."""
    return client.post(
        "/api/settings/platform/ai-test",
        json={"provider": "rule_based"},
        headers=headers or _quyen(),
    )


# ===========================================================================
# 1. Chặn bấm liên tục
# ===========================================================================


def test_luot_thu_hai_qua_nhanh_bi_tu_choi(client, dong_ho):
    assert _goi(client).status_code == 200
    r = _goi(client)
    assert r.status_code == 429, r.get_data(as_text=True)
    than = r.get_json()
    assert "tính phí" in than["ly_do"]
    assert than["thu_lai_sau_giay"] >= 1


def test_tra_header_retry_after(client, dong_ho):
    """Có `Retry-After` thì công cụ gọi API biết chờ bao lâu thay vì thử lại
    ngay rồi ăn thêm một lượt từ chối."""
    _goi(client)
    r = _goi(client)
    assert r.status_code == 429
    assert r.headers.get("Retry-After") == str(r.get_json()["thu_lai_sau_giay"])


def test_cho_du_lau_thi_goi_lai_duoc(client, dong_ho):
    assert _goi(client).status_code == 200
    dong_ho.tien(rl.GIOI_HAN_AI_TEST.cach_nhau_giay + 0.1)
    assert _goi(client).status_code == 200


# ===========================================================================
# 2. Trần theo giờ — thứ mà chặn khoảng cách KHÔNG bắt được
# ===========================================================================


def test_tran_theo_gio_chan_duoc_kieu_ri_ra(client, dong_ho):
    """Cứ 11 giây một lượt thì qua được tầng chặn khoảng cách, nhưng vẫn là hơn
    300 lượt mỗi giờ. Đây chính là lý do phải có tầng thứ hai."""
    cach = rl.GIOI_HAN_AI_TEST.cach_nhau_giay + 1.0
    for i in range(rl.GIOI_HAN_AI_TEST.moi_gio):
        assert _goi(client).status_code == 200, f"lượt {i + 1} lẽ ra phải qua"
        dong_ho.tien(cach)
    r = _goi(client)
    assert r.status_code == 429
    assert "trong một giờ" in r.get_json()["ly_do"]


def test_qua_mot_gio_thi_hoi_lai_han_muc(client, dong_ho):
    cach = rl.GIOI_HAN_AI_TEST.cach_nhau_giay + 1.0
    for _ in range(rl.GIOI_HAN_AI_TEST.moi_gio):
        _goi(client)
        dong_ho.tien(cach)
    assert _goi(client).status_code == 429
    dong_ho.tien(3601.0)
    assert _goi(client).status_code == 200


# ===========================================================================
# 3. Hạn mức theo TỪNG NGƯỜI, và người lạ không tiêu được hạn mức của ai
# ===========================================================================


def test_han_muc_tach_theo_nguoi_dung(client, dong_ho):
    """Một người gõ nhầm không được phép khoá cả phòng."""
    assert _goi(client, _quyen(ai="u-mot")).status_code == 200
    assert _goi(client, _quyen(ai="u-mot")).status_code == 429
    assert _goi(client, _quyen(ai="u-hai")).status_code == 200


def test_nguoi_la_khong_tieu_han_muc_cua_nguoi_that(client, dong_ho):
    """Hàng rào quyền đứng NGOÀI hàng rào tần suất (thứ tự decorator), nên một
    kẻ bắn liên tục mà không có token chỉ nhận 401 và KHÔNG làm cạn hạn mức.
    Đảo thứ tự hai decorator là mở ra đúng kiểu tấn công đó."""
    for _ in range(50):
        r = client.post("/api/settings/platform/ai-test", json={"provider": "claude"})
        assert r.status_code == 401, r.status_code
    assert _goi(client).status_code == 200


# ===========================================================================
# 4. Ba route gọi ra ngoài đều phải có giới hạn
# ===========================================================================

_GOC_KHO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

#: (tệp, tên hàm route). Danh sách này đến từ phép rà bằng ast: lần theo cả
#: lời gọi gián tiếp qua `ai_service` và `ai_scenario_generator`, không chỉ
#: lời gọi trực tiếp trong thân route.
_ROUTE_GOI_NGOAI = (
    ("WebATM/server/platform_settings_api.py", "test_ai_key"),
    ("WebATM/server/scenarios_api.py", "ai_generate_scenario"),
    ("WebATM/server/routes.py", "analyze_report"),
)


@pytest.mark.parametrize(("tep", "ham"), _ROUTE_GOI_NGOAI, ids=[h for _t, h in _ROUTE_GOI_NGOAI])
def test_moi_route_goi_ngoai_deu_co_gioi_han(tep, ham):
    duong = os.path.join(_GOC_KHO, tep.replace("/", os.sep))
    with open(duong, encoding="utf-8") as f:
        nguon = f.read()
    m = re.search(rf"((?:[ \t]*@[^\n]*\n)+)[ \t]*def {re.escape(ham)}\(", nguon)
    assert m, f"Không tìm thấy {ham} trong {tep}"
    decorator = m.group(1)
    assert "@rate_limit(" in decorator, (
        f"{tep}::{ham} gọi ra dịch vụ AI tính phí nhưng KHÔNG có @rate_limit."
    )
    # Quyền phải nằm TRƯỚC giới hạn (dòng trên), nếu không người lạ làm cạn được
    # hạn mức của người thật.
    vi_tri_quyen = decorator.find("@require_permission")
    vi_tri_han = decorator.find("@rate_limit")
    assert 0 <= vi_tri_quyen < vi_tri_han, (
        f"{tep}::{ham}: @require_permission phải đứng TRƯỚC @rate_limit."
    )


def test_canh_mot_worker_vi_bo_dem_nam_trong_bo_nho():
    """Bộ đếm nằm trong bộ nhớ tiến trình, nên nó chỉ đúng khi máy chủ chạy MỘT
    worker. `script/wsgi.py` ghi `-w 1` vì Flask-SocketIO + eventlet bắt buộc
    thế. Nếu ai đó nâng số worker lên, mỗi worker sẽ giữ một bộ đếm riêng và
    hạn mức thực tế nhân lên theo số worker — bài này đỏ để buộc chuyển bộ đếm
    sang kho dùng chung (Redis) thay vì phát hiện ra qua hoá đơn."""
    duong = os.path.join(_GOC_KHO, "script", "wsgi.py")
    if not os.path.exists(duong):
        pytest.skip("Không tìm thấy script/wsgi.py")
    with open(duong, encoding="utf-8") as f:
        noi_dung = f.read()
    assert re.search(r"-w\s+1\b", noi_dung), (
        "script/wsgi.py không còn ghi `-w 1`. Bộ đếm tần suất trong bộ nhớ chỉ"
        " đúng với một worker — xem docstring của WebATM/server/rate_limit.py."
    )
