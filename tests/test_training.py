"""Kiểm thử module huấn luyện kiểm soát viên (`WebATM/training/`).

Không khởi engine thật ở đây. Máy chạy bộ test này đồng thời là máy chạy nền
tảng fast-time, nên mọi bài về vòng đời tiến trình đều tiêm `spawn` và
`port_check` giả: thứ cần kiểm là *logic quyết định* (khi nào được khởi, khi
nào từ chối, giết PID nào), chứ không phải khả năng `subprocess.Popen` chạy
được — điều đó đã kiểm bằng tay một lần với node thật.

Ba nhóm bài, theo đúng ba rủi ro của module:

1. **Cách ly khỏi FTS** — cấu hình không bao giờ trùng cổng 11000/11001, và
   `stop()` không bao giờ đụng tiến trình không có lai lịch.
2. **Route có xác thực** — đúng ba mức quyền, và 401/403 đúng chỗ.
3. **Nối NLU** — lệnh đi tới node HUẤN LUYỆN, không tới proxy fast-time; phiếu
   xác nhận chặn được ý định bị sửa.
"""

from __future__ import annotations

import json
import time
from typing import Any

import pytest
from flask import Flask

from WebATM.nlu import StaticNavigationData, Status, TrafficSnapshot
from WebATM.server.auth_manager import create_jwt_token
from WebATM.server.training_api import register_training_routes
from WebATM.training import ticket
from WebATM.training.aircraft import AircraftSpecError, parse_spec, parse_specs
from WebATM.training.config import FTS_PORTS, TrainingConfig
from WebATM.training.node import TrainingNode, TrainingNodeError
from WebATM.training.session import TrainingSession, set_training_session

# ---------------------------------------------------------------------------
# Đồ gá
# ---------------------------------------------------------------------------

#: ACDATA dùng đơn vị SI (alt: mét, tas: m/s) — giống `tests/test_nlu.py`.
_ACDATA: dict[str, Any] = {
    "id": ["HVN101", "VJC202"],
    "actype": ["A321", "A320"],
    "lat": [10.2663, 10.3191],
    "lon": [106.2483, 106.8244],
    "alt": [4572.0, 3352.8],  # 15000 ft, 11000 ft
    "tas": [144.0, 128.6],
    "trk": [70.0, 250.0],
}


class FakeProcess:
    """Đủ giống `subprocess.Popen` cho phần `TrainingNode` thật sự dùng tới."""

    def __init__(self, pid: int = 424242, exit_code: int | None = None) -> None:
        self.pid = pid
        self.returncode = exit_code
        self._exit_code = exit_code

    def poll(self) -> int | None:
        return self._exit_code


class FakeTrainingClient:
    """Lớp mạng giả: ghi lại lệnh đã gửi thay vì mở ZMQ."""

    def __init__(self, traffic: dict[str, Any] | None = None) -> None:
        self.connected = False
        self.active_node = "fake-node"
        self.traffic_data = traffic or {}
        self.route_data_cache: dict[str, Any] = {}
        self.sim_data: dict[str, Any] = {"simt": 12.0, "speed": 1.0}
        self.echo_log: list[dict[str, Any]] = []
        self.sent: list[str] = []
        self.quit_called = False
        self.disconnected = False

    def connect(self) -> bool:
        self.connected = True
        return True

    def disconnect(self) -> None:
        self.connected = False
        self.disconnected = True

    def send_command(self, command: str) -> bool:
        self.sent.append(command)
        return True

    def send_quit(self) -> bool:
        self.quit_called = True
        return True

    def status(self) -> dict[str, Any]:
        return {"connected": self.connected, "active_node": self.active_node}

    def traffic_snapshot(self) -> TrafficSnapshot:
        if not self.connected:
            return TrafficSnapshot.empty()
        return TrafficSnapshot.from_traffic_data(self.traffic_data, self.route_data_cache)


def make_config(tmp_path, **kwargs) -> TrainingConfig:
    """Cấu hình trỏ vào thư mục tạm để không chạm cây `FTS Server` thật."""
    engine_dir = tmp_path / "engine"
    engine_dir.mkdir(exist_ok=True)
    (engine_dir / "BlueSky.py").write_text("# giả lập", encoding="utf-8")
    (engine_dir / "settings.cfg").write_text(
        "recv_port=11000\nsend_port=11001\ncache_path = 'cache'\n"
        "log_path = 'output'\nperformance_model = 'bada'\n",
        encoding="utf-8",
    )
    return TrainingConfig(engine_dir=engine_dir, **kwargs)


# ---------------------------------------------------------------------------
# 1. Cách ly khỏi nền tảng fast-time
# ---------------------------------------------------------------------------


def test_cong_mac_dinh_khac_han_cong_fts():
    config = TrainingConfig()
    ports = {config.recv_port, config.send_port, config.discovery_port}
    assert not (ports & FTS_PORTS)
    config.validate()  # không được ném


@pytest.mark.parametrize("port", sorted(FTS_PORTS))
def test_tu_choi_cau_hinh_trung_cong_fts(port):
    """Hàng rào quan trọng nhất: không bao giờ bind đè cổng đang khai thác."""
    with pytest.raises(ValueError, match="fast-time"):
        TrainingConfig(recv_port=port).validate()


def test_tu_choi_ba_cong_trung_nhau():
    with pytest.raises(ValueError, match="khác nhau"):
        TrainingConfig(recv_port=11010, send_port=11010).validate()


def test_doc_cong_tu_bien_moi_truong(monkeypatch):
    monkeypatch.setenv("TRAINING_RECV_PORT", "11020")
    monkeypatch.setenv("TRAINING_SEND_PORT", "11021")
    monkeypatch.setenv("TRAINING_DISCOVERY_PORT", "11022")
    config = TrainingConfig.from_env()
    assert (config.recv_port, config.send_port, config.discovery_port) == (11020, 11021, 11022)


def test_bien_moi_truong_trung_cong_fts_bi_chan(monkeypatch):
    monkeypatch.setenv("TRAINING_RECV_PORT", "11000")
    with pytest.raises(ValueError):
        TrainingConfig.from_env()


def test_sinh_cfg_ghi_de_dung_nam_khoa(tmp_path):
    config = make_config(tmp_path)
    source = config.fts_config_file.read_text(encoding="utf-8")
    rendered = config.render_config_text(source)

    # Cấu hình khác của FTS phải theo sang nguyên vẹn...
    assert "performance_model = 'bada'" in rendered
    # ...còn năm khoá bị ghi đè thì chỉ còn đúng một lần, với trị huấn luyện.
    assert rendered.count("recv_port") == 1
    assert f"recv_port = {config.recv_port}" in rendered
    assert f"send_port = {config.send_port}" in rendered
    assert f"discovery_port = {config.discovery_port}" in rendered
    assert f"cache_path = '{config.cache_dirname}'" in rendered
    assert "cache_path = 'cache'\n" not in rendered


# ---------------------------------------------------------------------------
# 2. Vòng đời node
# ---------------------------------------------------------------------------


def test_trang_thai_khi_node_chua_chay(tmp_path):
    node = TrainingNode(make_config(tmp_path), spawn=lambda: FakeProcess(), port_check=lambda p: False)
    status = node.status()
    assert status["running"] is False
    assert status["managed"] is False
    assert status["pid"] is None


def test_khoi_node_ghi_lai_lich_va_sinh_cfg(tmp_path):
    config = make_config(tmp_path)
    spawned: list[FakeProcess] = []

    def spawn() -> FakeProcess:
        process = FakeProcess(pid=1234)
        spawned.append(process)
        return process

    # Cổng chỉ "lên" sau khi đã gọi spawn — đúng trình tự thật.
    node = TrainingNode(config, spawn=spawn, port_check=lambda p: bool(spawned))
    result = node.start(wait_s=5.0)

    assert result["started"] is True
    assert result["pid"] == 1234
    assert result["managed"] is True
    assert config.config_file.is_file()
    assert config.cache_dir.is_dir()
    state = json.loads(config.state_file.read_text(encoding="utf-8"))
    assert state["pid"] == 1234
    assert state["recv_port"] == config.recv_port


def test_khong_khoi_them_khi_node_da_chay(tmp_path):
    calls: list[int] = []

    def spawn() -> FakeProcess:
        calls.append(1)
        return FakeProcess()

    node = TrainingNode(make_config(tmp_path), spawn=spawn, port_check=lambda p: True)
    result = node.start()
    assert result["already_running"] is True
    assert calls == []


def test_tu_choi_khoi_khi_cong_du_lieu_bi_chiem(tmp_path):
    """Không giành cổng: nếu cổng dữ liệu đã có người, dừng tay ngay."""
    config = make_config(tmp_path)
    node = TrainingNode(
        config,
        spawn=lambda: FakeProcess(),
        port_check=lambda p: p == config.send_port,
    )
    with pytest.raises(TrainingNodeError, match="giành cổng"):
        node.start()


def test_bao_loi_khi_tien_trinh_thoat_som(tmp_path):
    config = make_config(tmp_path)
    node = TrainingNode(
        config,
        spawn=lambda: FakeProcess(pid=99, exit_code=3),
        port_check=lambda p: False,
    )
    with pytest.raises(TrainingNodeError, match="thoát sớm"):
        node.start(wait_s=5.0)
    # Lai lịch phải được xoá, nếu không lần sau sẽ tưởng PID 99 là node của mình.
    assert not config.state_file.exists()


def test_dung_em_bang_quit_khong_can_cuong_che(tmp_path):
    config = make_config(tmp_path)
    alive = {"value": False}
    killed: list[int] = []

    def spawn() -> FakeProcess:
        alive["value"] = True
        return FakeProcess(pid=555)

    node = TrainingNode(config, spawn=spawn, port_check=lambda p: alive["value"])
    node._force_kill = lambda pid: killed.append(pid)  # type: ignore[method-assign]
    node.start(wait_s=5.0)

    def graceful() -> bool:
        alive["value"] = False  # engine thoát êm, cổng tắt
        return True

    result = node.stop(graceful=graceful, wait_s=5.0)
    assert result == {"stopped": True, "graceful": True, "pid": 555}
    assert killed == []
    assert not config.state_file.exists()


def test_cuong_che_khi_quit_khong_an(tmp_path):
    config = make_config(tmp_path)
    alive = {"value": False}
    killed: list[int] = []

    def spawn() -> FakeProcess:
        alive["value"] = True
        return FakeProcess(pid=777)

    node = TrainingNode(config, spawn=spawn, port_check=lambda p: alive["value"])
    node._is_own_python_process = lambda pid: True  # type: ignore[method-assign]

    def fake_kill(pid: int) -> None:
        killed.append(pid)
        alive["value"] = False

    node._force_kill = fake_kill  # type: ignore[method-assign]
    node.start(wait_s=5.0)

    result = node.stop(graceful=lambda: False, wait_s=1.0)
    assert result["stopped"] is True
    assert result["graceful"] is False
    assert killed == [777]


def test_tu_choi_dung_tien_trinh_khong_co_lai_lich(tmp_path):
    """Quy tắc an toàn số 1: không giết tiến trình mình không sinh ra."""
    killed: list[int] = []
    node = TrainingNode(make_config(tmp_path), spawn=lambda: FakeProcess(), port_check=lambda p: True)
    node._force_kill = lambda pid: killed.append(pid)  # type: ignore[method-assign]
    with pytest.raises(TrainingNodeError, match="Từ chối dừng hộ"):
        node.stop()
    assert killed == []


def test_khong_dung_khi_pid_da_thanh_tien_trinh_khac(tmp_path):
    """PID được hệ điều hành dùng lại — lai lịch cũ không đủ để giết."""
    config = make_config(tmp_path)
    killed: list[int] = []
    config.log_dir.mkdir(parents=True, exist_ok=True)
    config.state_file.write_text(
        json.dumps(
            {
                "kind": "webfts-training-node",
                "pid": 31337,
                "recv_port": config.recv_port,
                "send_port": config.send_port,
                "started_at": time.time(),
            }
        ),
        encoding="utf-8",
    )
    node = TrainingNode(config, spawn=lambda: FakeProcess(), port_check=lambda p: False)
    assert node.status()["pid"] == 31337  # đã nhận lại lai lịch
    node._is_own_python_process = lambda pid: False  # type: ignore[method-assign]
    node._force_kill = lambda pid: killed.append(pid)  # type: ignore[method-assign]
    node.stop(wait_s=0.1)
    assert killed == []


def test_bo_qua_lai_lich_cua_cau_hinh_cong_khac(tmp_path):
    config = make_config(tmp_path)
    config.log_dir.mkdir(parents=True, exist_ok=True)
    config.state_file.write_text(
        json.dumps({"kind": "webfts-training-node", "pid": 42, "recv_port": 19999}),
        encoding="utf-8",
    )
    node = TrainingNode(config, spawn=lambda: FakeProcess(), port_check=lambda p: False)
    assert node.status()["pid"] is None


# ---------------------------------------------------------------------------
# 3. Kiểm tham số tàu bay tập
# ---------------------------------------------------------------------------


def test_tao_tau_bay_hop_le():
    spec = parse_spec(
        {
            "callsign": "hvn101",
            "actype": "a321",
            "lat": 10.5,
            "lon": 106.5,
            "heading_deg": 70,
            "altitude_ft": 15000,
            "speed_kt": 280,
        }
    )
    assert spec.to_command() == "CRE HVN101,A321,10.500000,106.500000,70,15000,280"


@pytest.mark.parametrize(
    "callsign",
    [
        "HVN101;DEL HVN101",  # chèn lệnh thứ hai
        "HVN 101",  # dấu cách tách tham số
        "HVN101,A321",  # dấu phẩy tách tham số
        "1VN101",  # không bắt đầu bằng chữ
        "H",  # quá ngắn
    ],
)
def test_chan_so_hieu_co_the_chen_lenh(callsign):
    """`CRE` là cửa duy nhất nhận dữ liệu client rồi ghép thành dòng lệnh."""
    with pytest.raises(AircraftSpecError):
        parse_spec({"callsign": callsign, "actype": "A320", "lat": 10, "lon": 106})


@pytest.mark.parametrize(
    "field,value",
    [
        ("lat", 91.0),
        ("lon", -181.0),
        ("altitude_ft", 60000),
        ("speed_kt", 900),
        ("lat", "10.5"),  # chuỗi, không phải số
    ],
)
def test_chan_tri_ngoai_khoang(field, value):
    data = {"callsign": "HVN101", "actype": "A320", "lat": 10.0, "lon": 106.0}
    data[field] = value
    with pytest.raises(AircraftSpecError):
        parse_spec(data)


def test_chan_so_hieu_lap_trong_cung_mot_luot():
    base = {"callsign": "HVN101", "actype": "A320", "lat": 10.0, "lon": 106.0}
    with pytest.raises(AircraftSpecError, match="lặp"):
        parse_specs([base, dict(base)])


# ---------------------------------------------------------------------------
# 4. Phiếu xác nhận
# ---------------------------------------------------------------------------

_INTENT = [{"verb": "HDG", "callsign": "HVN101", "params": {"heading_deg": 234}}]


def test_phieu_hop_le_duoc_chap_nhan():
    token, expires_at = ticket.issue(_INTENT, "bi-mat")
    assert expires_at > time.time()
    assert ticket.verify(_INTENT, token, "bi-mat") is None


def test_phieu_vo_khi_y_dinh_bi_sua():
    token, _ = ticket.issue(_INTENT, "bi-mat")
    sua = [{"verb": "HDG", "callsign": "HVN101", "params": {"heading_deg": 100}}]
    assert ticket.verify(sua, token, "bi-mat") is not None


def test_phieu_vo_khi_sai_khoa():
    token, _ = ticket.issue(_INTENT, "bi-mat")
    assert ticket.verify(_INTENT, token, "khoa-khac") is not None


def test_phieu_het_han_bi_tu_choi():
    token = ticket.sign(_INTENT, "bi-mat", int(time.time()) - 1)
    assert "hết hạn" in (ticket.verify(_INTENT, token, "bi-mat") or "")


def test_phieu_fast_time_khong_dung_duoc_cho_huan_luyen():
    """Tách miền ký: phiếu của `/api/nlu/*` không mở được cửa huấn luyện."""
    from WebATM.server import nlu_api

    expires_at = int(time.time()) + 60
    app = Flask(__name__)
    app.config["SECRET_KEY"] = "bi-mat"
    with app.app_context():
        phieu_fts = nlu_api._sign(_INTENT, expires_at)
    assert ticket.verify(_INTENT, phieu_fts, "bi-mat") is not None


# ---------------------------------------------------------------------------
# 5. Route có xác thực
# ---------------------------------------------------------------------------


@pytest.fixture
def fake_client() -> FakeTrainingClient:
    return FakeTrainingClient(traffic=_ACDATA)


@pytest.fixture
def session(tmp_path, fake_client) -> TrainingSession:
    config = make_config(tmp_path)
    node = TrainingNode(config, spawn=lambda: FakeProcess(), port_check=lambda p: True)
    return TrainingSession(
        config,
        node=node,
        client=fake_client,  # type: ignore[arg-type]
        navdata=StaticNavigationData(["DOVIN", "NOBID"]),
    )


@pytest.fixture
def client(session, monkeypatch):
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
    set_training_session(session)
    try:
        yield app.test_client()
    finally:
        set_training_session(None)


def _token(role: str) -> str:
    return create_jwt_token({"id": f"u-{role}", "username": role, "role": role})


def _auth(role: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {_token(role)}"}


@pytest.mark.parametrize(
    "method,path",
    [
        ("get", "/api/training/status"),
        ("get", "/api/training/traffic"),
        ("post", "/api/training/session/start"),
        ("post", "/api/training/session/stop"),
        ("post", "/api/training/aircraft"),
        ("post", "/api/training/clearance/parse"),
        ("post", "/api/training/clearance/confirm"),
    ],
)
def test_moi_route_doi_dang_nhap(client, method, path):
    response = getattr(client, method)(path, json={})
    assert response.status_code == 401


def test_vai_demo_doc_duoc_nhung_khong_dieu_khien_duoc(client):
    """`demo` không có `simulation.*` nào — chặn cả đọc lẫn điều khiển."""
    assert client.get("/api/training/status", headers=_auth("demo")).status_code == 403
    assert (
        client.post(
            "/api/training/session/start", json={}, headers=_auth("demo")
        ).status_code
        == 403
    )


def test_vai_viewer_khong_phat_duoc_huan_lenh(client):
    """`viewer` có `simulation.read`? Không — nên cả parse cũng bị chặn."""
    response = client.post(
        "/api/training/clearance/confirm",
        json={"readback_confirmed": True, "intents": _INTENT},
        headers=_auth("viewer"),
    )
    assert response.status_code == 403


def test_analyst_doc_duoc_trang_thai(client):
    response = client.get("/api/training/status", headers=_auth("analyst"))
    assert response.status_code == 200
    body = response.get_json()
    assert body["node"]["recv_port"] not in FTS_PORTS
    assert "session" in body and "link" in body


def test_traffic_quy_doi_don_vi_si(client, fake_client):
    fake_client.connect()
    response = client.get("/api/training/traffic", headers=_auth("analyst"))
    assert response.status_code == 200
    aircraft = {a["callsign"]: a for a in response.get_json()["aircraft"]}
    # 4572 m -> 15000 ft, 144 m/s -> 280 kt (làm tròn tới số nguyên gần nhất)
    assert round(aircraft["HVN101"]["altitude_ft"]) == 15000
    assert round(aircraft["HVN101"]["speed_kt"]) == 280


# ---------------------------------------------------------------------------
# 6. Nối lớp NLU: lệnh phải đi tới node HUẤN LUYỆN
# ---------------------------------------------------------------------------


def test_khoi_phien_dung_trinh_tu_reset_dtmult_cre_op(client, fake_client):
    response = client.post(
        "/api/training/session/start",
        json={
            "aircraft": [
                {
                    "callsign": "HVN101",
                    "actype": "A321",
                    "lat": 10.2663,
                    "lon": 106.2483,
                    "heading_deg": 70,
                    "altitude_ft": 15000,
                    "speed_kt": 280,
                }
            ]
        },
        headers=_auth("analyst"),
    )
    assert response.status_code == 200
    assert fake_client.sent[0] == "RESET"
    # 1x chứ không phải 8x — đây là khác biệt cốt lõi so với nền tảng fast-time.
    assert fake_client.sent[1] == "DTMULT 1"
    assert fake_client.sent[2].startswith("CRE HVN101,A321")
    assert fake_client.sent[-1] == "OP"


def test_parse_hieu_duoc_va_cap_phieu_nhung_khong_gui_lenh(client, fake_client):
    fake_client.connect()
    response = client.post(
        "/api/training/clearance/parse",
        json={"text": "HVN101 turn left heading 234"},
        headers=_auth("analyst"),
    )
    assert response.status_code == 200
    body = response.get_json()
    assert body["status"] == Status.OK.value
    assert body["commands"][0]["engine_command"] == "HDG HVN101 234"
    assert body["readback"]["text"]
    assert body["confirmation_token"]
    # Mấu chốt: hiểu xong KHÔNG được phát lệnh nào.
    assert fake_client.sent == []


def test_parse_tu_choi_tau_bay_khong_co_trong_phien(client, fake_client):
    fake_client.connect()
    response = client.post(
        "/api/training/clearance/parse",
        json={"text": "ABC123 turn left heading 234"},
        headers=_auth("analyst"),
    )
    body = response.get_json()
    assert body["status"] == Status.REJECTED.value
    assert body["confirmation_token"] is None


def test_parse_tu_choi_cau_rong_va_cau_qua_dai(client):
    assert (
        client.post(
            "/api/training/clearance/parse", json={"text": "   "}, headers=_auth("analyst")
        ).status_code
        == 400
    )
    assert (
        client.post(
            "/api/training/clearance/parse",
            json={"text": "A" * 501},
            headers=_auth("analyst"),
        ).status_code
        == 400
    )


def test_confirm_phat_lenh_toi_node_huan_luyen(client, fake_client):
    fake_client.connect()
    parsed = client.post(
        "/api/training/clearance/parse",
        json={"text": "HVN101 turn left heading 234"},
        headers=_auth("analyst"),
    ).get_json()

    response = client.post(
        "/api/training/clearance/confirm",
        json={
            "intents": [c["intent"] for c in parsed["commands"]],
            "confirmation_token": parsed["confirmation_token"],
            "readback_confirmed": True,
        },
        headers=_auth("analyst"),
    )
    assert response.status_code == 200
    body = response.get_json()
    assert body["sent"] is True
    assert fake_client.sent == ["HDG HVN101 234"]


def test_confirm_tu_choi_khi_chua_doc_lai(client):
    response = client.post(
        "/api/training/clearance/confirm",
        json={"intents": _INTENT, "confirmation_token": "x"},
        headers=_auth("analyst"),
    )
    assert response.status_code == 400
    assert "readback" in response.get_json()["error"].lower()


def test_confirm_tu_choi_y_dinh_bi_sua_sau_khi_cap_phieu(client, fake_client):
    fake_client.connect()
    parsed = client.post(
        "/api/training/clearance/parse",
        json={"text": "HVN101 turn left heading 234"},
        headers=_auth("analyst"),
    ).get_json()

    tampered = [dict(c["intent"]) for c in parsed["commands"]]
    tampered[0]["params"] = {"heading_deg": 100}

    response = client.post(
        "/api/training/clearance/confirm",
        json={
            "intents": tampered,
            "confirmation_token": parsed["confirmation_token"],
            "readback_confirmed": True,
        },
        headers=_auth("analyst"),
    )
    assert response.status_code == 400
    assert fake_client.sent == []


def test_confirm_chan_khi_tau_bay_bien_mat_giua_chung(client, fake_client):
    """Kiểm chứng LẠI ở bước xác nhận, không tin kết quả lúc phân tích."""
    fake_client.connect()
    parsed = client.post(
        "/api/training/clearance/parse",
        json={"text": "HVN101 turn left heading 234"},
        headers=_auth("analyst"),
    ).get_json()

    # Tàu bay rời phiên giữa lúc đọc readback và lúc bấm xác nhận.
    fake_client.traffic_data = {"id": ["VJC202"], "actype": ["A320"], "alt": [3352.8], "tas": [128.6]}

    response = client.post(
        "/api/training/clearance/confirm",
        json={
            "intents": [c["intent"] for c in parsed["commands"]],
            "confirmation_token": parsed["confirmation_token"],
            "readback_confirmed": True,
        },
        headers=_auth("analyst"),
    )
    assert response.status_code == 409
    assert fake_client.sent == []


def test_dung_phien_giu_node_mac_dinh(client, fake_client, session):
    fake_client.connect()
    response = client.post(
        "/api/training/session/stop", json={}, headers=_auth("analyst")
    )
    assert response.status_code == 200
    assert "HOLD" in fake_client.sent
    assert fake_client.disconnected is True
    body = response.get_json()
    # `node_stop` là kết quả thao tác dừng; `node` là trạng thái node. Hai khoá
    # phải khác tên, nếu không cái sau ghi đè mất cái trước.
    assert body["node_stop"]["stopped"] is False
    assert "running" in body["node"]


def test_khong_dung_node_la_khi_khong_co_lai_lich(client, fake_client):
    """Route phải trả 409 có lý do chứ không phải 500."""
    fake_client.connect()
    response = client.post(
        "/api/training/session/stop", json={"stop_node": True}, headers=_auth("analyst")
    )
    assert response.status_code == 409
    assert "Từ chối dừng hộ" in response.get_json()["error"]
