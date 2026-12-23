"""Kiểm thử bài tập huấn luyện: bộ nạp, hai bài tập đi kèm, và route danh mục.

Tách khỏi `tests/test_training_conflict.py` (hình học CPA + ngưỡng phân cách) để
giữ trần 500 dòng mỗi tệp, và vì hai tệp kiểm hai thứ khác hẳn nhau: bên kia
kiểm **phép tính**, bên này kiểm **dữ liệu**.

Ba nhóm:

1. **Bộ nạp** — mọi trường bắt buộc, mọi lối từ chối. Đặc biệt: lộ điểm không
   tra được thì ném lỗi chứ không thay bằng toạ độ gần đúng, và cửa `CRE` vẫn
   phải kín dù dữ liệu đến từ tệp nằm trong kho mã.
2. **Hai bài tập đi kèm** — lộ điểm phải nằm trong tập `NavigationData` mà lớp
   kiểm chứng NLU dùng cho `DCT`, tệp không được chứa toạ độ nào, và bài tập
   phải thật sự sinh ra xung đột để học viên có việc làm.
3. **Route** — `GET /api/training/scenarios` đúng quyền và trả đúng hình dạng.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest
from flask import Flask

from WebATM.nlu import AirwayNavigationData
from WebATM.server.auth_manager import create_jwt_token
from WebATM.server.training_api import register_training_routes
from WebATM.training import conflict, scenario, separation
from WebATM.training.conflict import ConflictTrack

#: Ngưỡng dùng cho các bài không quan tâm tới nguồn trị số.
STD = separation.SeparationStandard(
    rpz_nm=5.0, hpz_ft=1000.0, lookahead_s=300.0, source="test", note="test"
)

# ---------------------------------------------------------------------------
# 1. Bộ nạp bài tập
# ---------------------------------------------------------------------------

_WAYPOINTS = {"ALFA": (10.0, 106.0), "BRAVO": (11.0, 106.0), "CHARL": (11.0, 107.0)}


def _minimal(**overrides) -> dict:
    data = {
        "schema": scenario.SCHEMA,
        "id": "TEST-1",
        "san_bay": "VVTS",
        "trung_tam_fix": "ALFA",
        "ten": {"vi": "a", "en": "b"},
        "tom_tat": {"vi": "a", "en": "b"},
        "muc_tieu": {"vi": ["a"], "en": ["b"]},
        "nguon": {"phuong_thuc": "x", "can_xac_nhan": True},
        "tau_bay": [
            {
                "callsign": "HVN1",
                "actype": "A321",
                "fix": "ALFA",
                "next_fix": "BRAVO",
                "altitude_ft": 10000,
                "speed_kt": 300,
                "procedure": "TEST 1A",
                "route": ["ALFA", "BRAVO", "CHARL"],
            }
        ],
    }
    data.update(overrides)
    return data


def _parse(data: dict) -> scenario.TrainingScenario:
    return scenario.parse_scenario(
        data, Path("test.json"), waypoints=_WAYPOINTS, base_separation=STD
    )


def test_huong_bay_tinh_tu_toa_do_chu_khong_phai_khai_bao():
    """ALFA → BRAVO là chính bắc, nên hướng bay phải ra 0°."""
    sc = _parse(_minimal())
    assert sc.aircraft[0].spec.heading_deg == 0
    assert sc.aircraft[0].spec.lat == 10.0


def test_lo_diem_khong_co_trong_phu_luc_a_bi_tu_choi():
    data = _minimal()
    data["tau_bay"][0]["next_fix"] = "ZULU"
    with pytest.raises(scenario.ScenarioError, match="Phụ lục A"):
        _parse(data)


def test_route_phai_chua_ca_hai_dau_chang():
    data = _minimal()
    data["tau_bay"][0]["route"] = ["BRAVO", "CHARL"]
    with pytest.raises(scenario.ScenarioError, match="route"):
        _parse(data)


def test_fix_trung_next_fix_bi_tu_choi():
    data = _minimal()
    data["tau_bay"][0]["next_fix"] = "ALFA"
    with pytest.raises(scenario.ScenarioError, match="trùng nhau"):
        _parse(data)


def test_thieu_nguon_bi_tu_choi():
    data = _minimal()
    del data["nguon"]
    with pytest.raises(scenario.ScenarioError, match="nguon"):
        _parse(data)


def test_thieu_mot_ngon_ngu_bi_tu_choi():
    data = _minimal(ten={"vi": "chỉ có tiếng Việt"})
    with pytest.raises(scenario.ScenarioError, match=r"'ten'\.en"):
        _parse(data)


def test_sai_luoc_do_bi_tu_choi():
    with pytest.raises(scenario.ScenarioError, match="lược đồ"):
        _parse(_minimal(schema="khac/9.9"))


def test_so_hieu_lap_bi_tu_choi():
    data = _minimal()
    data["tau_bay"] = data["tau_bay"] + [dict(data["tau_bay"][0])]
    with pytest.raises(scenario.ScenarioError, match="lặp"):
        _parse(data)


def test_so_hieu_chen_lenh_bi_chan():
    """Cửa `CRE` vẫn phải kín dù dữ liệu đến từ tệp trong kho mã."""
    from WebATM.training.aircraft import AircraftSpecError

    data = _minimal()
    data["tau_bay"][0]["callsign"] = "HVN1;DEL HVN1"
    with pytest.raises(AircraftSpecError):
        _parse(data)


def test_kich_ban_dat_nguong_rieng():
    data = _minimal(phan_cach={"rpz_nm": 3.0, "nguon": "ICAO Doc 4444 mục 8.7.3"})
    sc = _parse(data)
    assert sc.separation.rpz_nm == 3.0
    assert "4444" in sc.separation.source


# ---------------------------------------------------------------------------
# 2. Hai bài tập đi kèm — dữ liệu thật
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def shipped() -> list[scenario.TrainingScenario]:
    scenarios, errors = scenario.load_catalogue()
    assert errors == [], f"Có tệp bài tập không nạp được: {errors}"
    return scenarios


def test_co_it_nhat_hai_bai_tap(shipped):
    assert len(shipped) >= 2
    assert {"VVTS-DEN-SUBRY", "VVLT-DEN-DI-23R23L"} <= {s.id for s in shipped}


def test_moi_lo_diem_deu_duoc_nlu_chap_nhan(shipped):
    """Hàng rào quan trọng nhất của Phase 2 về mặt dữ liệu.

    Nếu một lộ điểm của bài tập không nằm trong `NavigationData` thì huấn lệnh
    `DCT` tới chính nó sẽ bị lớp kiểm chứng từ chối, và học viên không có cách
    nào làm bài.
    """
    navdata = AirwayNavigationData()
    for sc in shipped:
        fixes = {f for a in sc.aircraft for f in a.route} | {sc.centre_fix}
        missing = sorted(f for f in fixes if not navdata.has_fix(f))
        assert missing == [], f"{sc.id}: NLU không nhận {missing}"


def test_moi_bai_tap_co_muc_tieu_va_nguon_song_ngu(shipped):
    for sc in shipped:
        assert set(sc.name) == {"vi", "en"}
        assert len(sc.objectives["vi"]) >= 2
        assert len(sc.objectives["vi"]) == len(sc.objectives["en"])
        assert sc.source.get("can_xac_nhan") is True


def test_mat_do_hop_ly(shipped):
    for sc in shipped:
        assert 4 <= len(sc.aircraft) <= scenario.MAX_AIRCRAFT


def test_bai_tap_tu_mang_theo_lo_diem_cua_no(shipped):
    """Mọi lộ điểm bài tập nhắc tới phải có mặt trong `fixes`, kèm toạ độ.

    Nền hải đồ chung (`/api/airports/VVLT/waypoints`) chỉ phủ một phần nhỏ số
    lộ điểm này, nên trang hợp `fixes` vào nền hải đồ. Thiếu một điểm ở đây là
    màn hình yêu cầu `DCT` tới một điểm mà chính nó không vẽ.
    """
    for sc in shipped:
        wanted = {f for a in sc.aircraft for f in a.route} | {sc.centre_fix}
        published = {name for name, _lat, _lon in sc.fixes}
        assert wanted == published, f"{sc.id}: thiếu {sorted(wanted - published)}"
        for name, lat, lon in sc.fixes:
            assert -90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0, name


def test_khong_toa_do_nao_go_tay_trong_tep_bai_tap(shipped):
    """Tệp kịch bản chỉ được nêu TÊN lộ điểm, không được chứa toạ độ."""
    for sc in shipped:
        raw = json.loads(sc.path.read_text(encoding="utf-8"))
        for item in raw["tau_bay"]:
            assert "lat" not in item and "lon" not in item
            assert "heading_deg" not in item


def test_vvlt_co_xung_dot_ngay_khi_dung_phien(shipped):
    """Bài VVLT phải sáng đèn ngay — nếu không thì học viên không có việc gì."""
    sc = next(s for s in shipped if s.id == "VVLT-DEN-DI-23R23L")
    tracks = [
        ConflictTrack(
            a.spec.callsign, a.spec.lat, a.spec.lon,
            float(a.spec.altitude_ft), float(a.spec.speed_kt), float(a.spec.heading_deg),
        )
        for a in sc.aircraft
    ]
    pairs = conflict.detect(tracks, sc.separation)
    assert pairs, "Bài VVLT không sinh ra xung đột nào ở thời điểm dựng phiên"
    # Cặp đã thiết kế: chuyến đi PTH 9M cắt ngang nhánh tiếp cận AKVUK.
    assert {"QH1424", "HVN7"} == {pairs[0].first, pairs[0].second}
    assert pairs[0].vertical_sep_ft == pytest.approx(500.0, abs=1)


def test_vvts_sinh_xung_dot_tai_anbov_trong_vai_phut(shipped):
    """Cặp TRN 9F / VEPKI 9F hội tụ tại ANBOV, cách nhau 500 ft theo công bố."""
    sc = next(s for s in shipped if s.id == "VVTS-DEN-SUBRY")
    base = {
        a.spec.callsign: ConflictTrack(
            a.spec.callsign, a.spec.lat, a.spec.lon,
            float(a.spec.altitude_ft), float(a.spec.speed_kt), float(a.spec.heading_deg),
        )
        for a in sc.aircraft
    }

    def forward(t: ConflictTrack, dt_s: float) -> ConflictTrack:
        """Ngoại suy thẳng, xấp xỉ mặt phẳng — đủ cho bài kiểm này."""
        nm = t.speed_kt * dt_s / 3600.0
        brg = math.radians(t.track_deg)
        return ConflictTrack(
            t.callsign,
            t.lat + nm * math.cos(brg) / 60.0,
            t.lon + nm * math.sin(brg) / (60.0 * math.cos(math.radians(t.lat))),
            t.altitude_ft, t.speed_kt, t.track_deg, t.vertical_speed_fpm,
        )

    found = set()
    for dt in range(0, 601, 30):
        moved = [forward(t, dt) for t in base.values()]
        for pair in conflict.detect(moved, sc.separation):
            found.add(frozenset((pair.first, pair.second)))
    assert frozenset(("HVN1402", "VJC1508")) in found


# ---------------------------------------------------------------------------
# 3. Route danh mục bài tập
# ---------------------------------------------------------------------------


@pytest.fixture
def client(monkeypatch):
    """Ứng dụng Flask tối giản chỉ gắn route huấn luyện.

    `log_audit_event` bị thay bằng hàm rỗng: bộ test không được ghi thêm dòng
    nào vào nhật ký kiểm toán của hệ thống đang khai thác.
    """
    monkeypatch.setattr(
        "WebATM.server.training_api.log_audit_event", lambda *a, **k: None
    )
    app = Flask(__name__)
    app.config["SECRET_KEY"] = "bi-mat-test"
    app.config["TESTING"] = True
    register_training_routes(app)
    return app.test_client()


def _auth(role: str) -> dict[str, str]:
    token = create_jwt_token({"id": f"u-{role}", "username": role, "role": role})
    return {"Authorization": f"Bearer {token}"}


def test_route_danh_muc_doi_dang_nhap(client):
    assert client.get("/api/training/scenarios").status_code == 401


def test_route_danh_muc_doi_quyen_doc(client):
    """`demo` không có `simulation.read` — danh mục bài tập cũng bị chặn."""
    assert client.get("/api/training/scenarios", headers=_auth("demo")).status_code == 403


def test_route_danh_muc_tra_du_truong(client):
    response = client.get("/api/training/scenarios", headers=_auth("analyst"))
    assert response.status_code == 200
    body = response.get_json()
    assert body["errors"] == []
    ids = {item["id"] for item in body["scenarios"]}
    assert {"VVTS-DEN-SUBRY", "VVLT-DEN-DI-23R23L"} <= ids
    for item in body["scenarios"]:
        # Dạng gọn: đủ để dựng danh sách chọn, KHÔNG kèm từng tàu bay.
        assert {"id", "airport", "name", "summary", "objectives", "centre",
                "fixes", "separation", "source"} <= set(item)
        assert item["fixes"], "bài tập phải tự mang theo lộ điểm của nó"
        assert "aircraft" not in item
        assert item["separation"]["can_xac_nhan"] is True
