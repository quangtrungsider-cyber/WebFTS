"""Kiểm thử cấu hình nền tảng (`WebATM/server/platform_settings_api.py`).

Tệp `FTS Server/data/platform_settings.json` chứa KHOÁ API THẬT của nhà cung cấp
AI, nên từ 25/12 nó bị gỡ khỏi Git và đưa vào `.gitignore` — cùng cách đã làm với
`users.json`. Hai hệ quả kéo theo đúng là hai nhóm bài ở đây:

1. **Mọi bản sao kho mã mới đều KHÔNG có tệp này.** Đường "tệp vắng mặt" từ chỗ
   hiếm khi chạy trở thành đường mặc định, nên phải khoá lại bằng test chứ không
   phải bằng niềm tin vào `try/except`.
2. **Tệp không được phép quay lại Git.** Một lần `git add -A` ở máy production là
   khoá vào lịch sử rồi lên GitHub công khai. Bài cuối tệp này canh đúng việc đó.

Không cần engine, không gọi mạng.
"""

from __future__ import annotations

import json
import os
import subprocess

import pytest
from flask import Flask

from WebATM.server import platform_settings_api as psa
from WebATM.server.auth_manager import create_jwt_token
from WebATM.server.platform_settings_api import (
    _DEFAULTS,
    _load,
    _mask,
    get_raw_ai_config,
    register_platform_settings_routes,
)

#: Khoá giả có ĐÚNG hình dạng khoá thật (tiền tố + phần bí mật đủ dài) để bài
#: kiểm che khoá chứng minh được điều cần chứng minh. Đây là chuỗi bịa.
_KHOA_GIA = "sk-ant-api03-" + "x" * 80 + "ABCD"


@pytest.fixture(autouse=True)
def so_tan_suat_sach():
    """`ai-test` nay có giới hạn tần suất (10 giây giữa hai lượt). Xoá sổ theo
    dõi quanh mỗi bài để kết quả không phụ thuộc vào bài nào chạy trước."""
    from WebATM.server.rate_limit import xoa_lich_su

    xoa_lich_su()
    yield
    xoa_lich_su()


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Ứng dụng Flask trỏ cấu hình vào thư mục tạm — không đụng tệp thật."""
    monkeypatch.setattr(psa, "_SETTINGS_FILE", tmp_path / "platform_settings.json")
    app = Flask(__name__)
    register_platform_settings_routes(app)
    return app.test_client()


# ===========================================================================
# 1. TỆP VẮNG MẶT — đường mặc định của mọi bản sao kho mã mới
# ===========================================================================


def test_tep_vang_mat_van_doc_duoc_mac_dinh(tmp_path, monkeypatch):
    monkeypatch.setattr(psa, "_SETTINGS_FILE", tmp_path / "khong_ton_tai.json")
    assert not (tmp_path / "khong_ton_tai.json").exists()
    assert _load() == _DEFAULTS
    assert get_raw_ai_config() == _DEFAULTS["aiGeneration"]


def test_tep_vang_mat_route_van_tra_200(client):
    """Trước đây tệp luôn có vì Git mang theo. Nay không còn, nên hai route này
    phải sống được với thư mục dữ liệu rỗng — nếu không thì mọi bản sao mới sẽ
    hỏng trang Cài đặt ngay lần mở đầu tiên."""
    r = client.get("/api/settings/platform", headers=_quyen_quan_tri())
    assert r.status_code == 200
    assert r.get_json()["aiGeneration"]["provider"] == "rule_based"

    r = client.get("/api/settings/platform/ai-status", headers=_quyen_quan_tri())
    assert r.status_code == 200
    assert r.get_json() == {
        "provider": "rule_based",
        "claudeConfigured": False,
        "geminiConfigured": False,
    }


def test_tep_hong_cung_lui_ve_mac_dinh(tmp_path, monkeypatch):
    """Tệp không còn do Git quản nên không ai bảo đảm nó đúng JSON — ví dụ bị
    cắt giữa chừng vì mất điện lúc ghi."""
    hong = tmp_path / "platform_settings.json"
    hong.write_text('{"aiGeneration": {"provider": "cla', encoding="utf-8")
    monkeypatch.setattr(psa, "_SETTINGS_FILE", hong)
    assert _load() == _DEFAULTS


def test_tep_thieu_truong_duoc_bu_bang_mac_dinh(tmp_path, monkeypatch):
    p = tmp_path / "platform_settings.json"
    p.write_text('{"aiGeneration": {"provider": "claude"}}', encoding="utf-8")
    monkeypatch.setattr(psa, "_SETTINGS_FILE", p)
    cfg = get_raw_ai_config()
    assert cfg["provider"] == "claude"
    assert cfg["claudeApiKey"] == ""
    assert cfg["geminiApiKey"] == ""


# ===========================================================================
# 2. KHOÁ KHÔNG ĐƯỢC RÒ RA GIAO DIỆN
# ===========================================================================


def test_khoa_bi_che_khi_tra_ve_giao_dien(client, tmp_path):
    """Giao diện chỉ cần biết "đã có khoá hay chưa". Trả nguyên khoá về trình
    duyệt là nhân thêm một chỗ nữa để nó rò ra."""
    (tmp_path / "platform_settings.json").write_text(
        json.dumps({"aiGeneration": {"provider": "claude", "claudeApiKey": _KHOA_GIA}}),
        encoding="utf-8",
    )
    body = client.get(
        "/api/settings/platform", headers=_quyen_quan_tri()
    ).get_json()
    tra_ve = body["aiGeneration"]["claudeApiKey"]
    assert _KHOA_GIA not in json.dumps(body)
    assert tra_ve == "****ABCD"
    # Phía máy chủ thì vẫn phải lấy được khoá nguyên vẹn để gọi nhà cung cấp.
    assert get_raw_ai_config()["claudeApiKey"] == _KHOA_GIA


def test_che_khoa_khong_lo_do_dai_that():
    assert _mask("") == ""
    assert _mask("ngan") == "****"  # dưới 8 ký tự: không lộ ký tự nào
    assert _mask(_KHOA_GIA) == "****ABCD"


def _quyen_quan_tri() -> dict[str, str]:
    token = create_jwt_token({"id": "u-admin", "username": "admin", "role": "admin"})
    return {"Authorization": f"Bearer {token}"}


def test_luu_lai_bang_chuoi_da_che_thi_khong_xoa_mat_khoa(client, tmp_path):
    """Vòng đi-về thật của giao diện: nó NHẬN "****ABCD" ở bước GET, rồi người
    dùng bấm Lưu mà không sửa khoá nên nó GỬI LẠI đúng chuỗi đã che ấy. Nếu lớp
    này coi chuỗi che là khoá mới thì khoá thật bị ghi đè bằng "****ABCD" — hỏng
    hoàn toàn im lặng, chỉ lộ ra khi tính năng AI ngừng chạy."""
    (tmp_path / "platform_settings.json").write_text(
        json.dumps({"aiGeneration": {"provider": "claude", "claudeApiKey": _KHOA_GIA}}),
        encoding="utf-8",
    )
    che = client.get(
        "/api/settings/platform", headers=_quyen_quan_tri()
    ).get_json()["aiGeneration"]
    assert che["claudeApiKey"] == "****ABCD"

    r = client.put(
        "/api/settings/platform",
        json={"aiGeneration": che},  # gửi lại NGUYÊN VĂN cái vừa nhận được
        headers=_quyen_quan_tri(),
    )
    assert r.status_code == 200, r.get_data(as_text=True)
    assert get_raw_ai_config()["claudeApiKey"] == _KHOA_GIA


def test_gui_chuoi_rong_thi_xoa_khoa_that(client, tmp_path):
    """Mặt kia của cùng một luật: người dùng CỐ Ý xoá trắng ô khoá thì phải xoá
    thật, nếu không thì không gỡ được khoá đã lộ qua giao diện."""
    (tmp_path / "platform_settings.json").write_text(
        json.dumps({"aiGeneration": {"provider": "claude", "claudeApiKey": _KHOA_GIA}}),
        encoding="utf-8",
    )
    r = client.put(
        "/api/settings/platform",
        json={"aiGeneration": {"provider": "rule_based", "claudeApiKey": ""}},
        headers=_quyen_quan_tri(),
    )
    assert r.status_code == 200
    assert get_raw_ai_config()["claudeApiKey"] == ""


def test_luu_cau_hinh_doi_quyen_quan_tri(client):
    """Khoá API là bí mật — route ghi phải có quyền, không được để ngỏ."""
    r = client.put("/api/settings/platform", json={"aiGeneration": {}})
    assert r.status_code in (401, 403), r.status_code


def test_kiem_khoa_api_doi_quyen_quan_tri(client):
    """`ai-test` gọi THẬT tới nhà cung cấp bằng khoá đang lưu, nên để ngỏ thì:

    1. **Tốn tiền** — mỗi lượt là một yêu cầu tính phí, ai chạm được tới cổng
       8082 cũng bấm được bao nhiêu lần tuỳ thích. Máy này đang nghe ở
       `0.0.0.0` nên "ai" ở đây là cả mạng, không chỉ người ngồi tại máy.
    2. **Máy dò khoá** — thân yêu cầu nhận `apiKey` tuỳ ý, nên route trả lời hộ
       câu hỏi "khoá này còn sống không". Kẻ lấy trộm được một khoá bất kỳ chỉ
       cần gửi vào đây là biết, mà không để lại dấu vết nào bên phía nhà cung
       cấp mang tên mình.

    Bài này phải chặn TRƯỚC khi vào thân hàm: nếu quyền bị kiểm muộn hơn lệnh
    gọi ra ngoài thì tiền đã mất rồi. Không truyền khoá trong thân yêu cầu nên
    dù hàng rào có thủng, bài kiểm cũng không tự gọi ra mạng thật.
    """
    r = client.post("/api/settings/platform/ai-test", json={"provider": "claude"})
    assert r.status_code in (401, 403), (
        f"ai-test trả {r.status_code} — route này gọi API tính phí nên phải đòi"
        f" quyền settings.manage_platform"
    )


def test_kiem_khoa_api_co_quyen_thi_qua_duoc_hang_rao(client):
    """Mặt kia: có quyền thì phải vào được thân hàm. Dùng `rule_based` để nhánh
    xử lý KHÔNG gọi ra mạng — bài kiểm không bao giờ được tiêu tiền thật."""
    r = client.post(
        "/api/settings/platform/ai-test",
        json={"provider": "rule_based"},
        headers=_quyen_quan_tri(),
    )
    assert r.status_code == 200, r.get_data(as_text=True)
    assert r.get_json()["nha_cung_cap"] == "Rule-based"


# ===========================================================================
# 3. TỆP KHÔNG ĐƯỢC QUAY LẠI GIT
# ===========================================================================

_GOC_KHO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

_TEP_BI_MAT = (
    "FTS Server/data/platform_settings.json",
    "FTS Server/data/users.json",
)


@pytest.mark.parametrize("duong_dan", _TEP_BI_MAT)
def test_tep_bi_mat_khong_duoc_git_theo_doi(duong_dan):
    """Hàng rào cuối cho chính sự cố đã gặp: `platform_settings.json` từng bị
    theo dõi, và bản ở máy production đã được điền khoá Anthropic thật. Khoá
    chưa lọt vào lịch sử (đã quét toàn bộ 5.437 đối tượng git: chỉ có một blob
    mồ côi, không ref nào trỏ tới, nên `git push` không mang đi được) — nhưng
    chỉ cần một lần `git add -A` là lọt. Bài này đỏ ngay nếu tệp quay lại Git.
    """
    try:
        ra = subprocess.run(
            ["git", "ls-files", "--error-unmatch", duong_dan],
            # `cwd` tường minh: đường dẫn truyền cho `git ls-files` là đường dẫn
            # tương đối gốc kho mã, nên bài kiểm không được phụ thuộc vào chỗ
            # người ta gọi `pytest` từ đâu.
            cwd=_GOC_KHO,
            capture_output=True,
            text=True,
            timeout=60,
        )
    except (OSError, subprocess.SubprocessError):  # pragma: no cover
        pytest.skip("Không chạy được git")
    assert ra.returncode != 0, (
        f"{duong_dan} ĐANG bị Git theo dõi. Tệp này chứa bí mật thật:"
        f" `git rm --cached` ngay và kiểm `.gitignore`."
    )
