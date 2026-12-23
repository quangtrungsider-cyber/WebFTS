"""Lớp mạng của module huấn luyện — ĐỘC LẬP HOÀN TOÀN với `WebATM/proxy/`.

Dùng lại `WebATM/bluesky_client.py` (lớp giao thức thuần, không giữ trạng thái
toàn cục) nhưng **không** dùng lại `WebATM/proxy/`. Lý do rất cụ thể: gói
`proxy` giữ một thể hiện TOÀN CỤC (`set_bluesky_proxy`) và mọi handler trong
`proxy/handlers/` đều ghi vào thể hiện đó. Nếu module huấn luyện đăng ký lại
đúng những handler ấy thì dữ liệu của node huấn luyện sẽ đổ vào bộ nhớ đệm của
nền tảng fast-time, và Socket.IO sẽ phát số liệu phiên huấn luyện ra màn hình
mô phỏng đang khai thác. Vì thế lớp này tự giữ bộ nhớ đệm riêng và tự viết
handler riêng — ngắn, vì nó chỉ cần đúng bốn chủ đề.

Một điểm nhỏ mà quan trọng: `BlueSkyClient.connect()` tạo `zmq.Context()` MỚI
chứ không dùng `zmq.Context.instance()` dùng chung. Nhờ vậy việc đóng kết nối
huấn luyện không bao giờ phá ngữ cảnh ZMQ của FTS.

Tên bộ nhớ đệm (`traffic_data`, `route_data_cache`) cố ý trùng tên thuộc tính
mà `WebATM/nlu/context.py::TrafficSnapshot.from_proxy` đọc bằng `getattr`. Nhờ
vậy lớp kiểm chứng NLU dùng được nguyên xi, không sửa một dòng nào trong
`WebATM/nlu/`.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Mapping
from typing import Any

from ..bluesky_client import BlueSkyClient, safe_decode, seqidx2id
from ..logger import get_logger
from ..nlu import TrafficSnapshot
from ..utils import make_json_serializable
from .config import TrainingConfig

logger = get_logger()

#: Chu kỳ bơm vòng lặp mạng, bằng đúng nhịp của lớp proxy fast-time (20 ms).
_POLL_INTERVAL_S = 0.02

#: Số dòng echo giữ lại để giao diện hiện phản hồi của engine.
_ECHO_LIMIT = 200


class TrainingClient:
    """Kết nối ZMQ tới node huấn luyện + bộ nhớ đệm dữ liệu phiên."""

    def __init__(self, config: TrainingConfig | None = None) -> None:
        self.config = config or TrainingConfig.from_env()
        self._client: BlueSkyClient | None = None
        self._thread: threading.Thread | None = None
        self._stop_event = threading.Event()
        self._lock = threading.Lock()

        # -- bộ nhớ đệm riêng của phiên huấn luyện --------------------------
        self.traffic_data: dict[str, Any] = {}
        self.route_data_cache: dict[str, Any] = {}
        self.sim_data: dict[str, Any] = {}
        self.echo_log: list[dict[str, Any]] = []
        self.last_update: float = 0.0

    # ------------------------------------------------------------------
    # Trạng thái
    # ------------------------------------------------------------------
    @property
    def connected(self) -> bool:
        client = self._client
        return bool(client and client.connected and client.running)

    @property
    def active_node(self) -> str | None:
        client = self._client
        if client is None or client.act_id is None:
            return None
        return safe_decode(client.act_id)

    def status(self) -> dict[str, Any]:
        return {
            "connected": self.connected,
            "active_node": self.active_node,
            "aircraft_count": len(self.traffic_data.get("id") or []),
            "sim_time": self.sim_data.get("simt"),
            "sim_speed": self.sim_data.get("speed"),
            "scenario": self.sim_data.get("scenname"),
            "last_update": self.last_update or None,
        }

    # ------------------------------------------------------------------
    # Vòng đời kết nối
    # ------------------------------------------------------------------
    def connect(self) -> bool:
        """Mở kết nối tới node huấn luyện và bắt đầu bơm vòng lặp mạng."""
        with self._lock:
            if self.connected:
                return True
            client = BlueSkyClient()
            ok = client.connect(
                hostname=self.config.host,
                recv_port=self.config.recv_port,
                send_port=self.config.send_port,
            )
            if not ok:
                logger.error("Không kết nối được tới node huấn luyện")
                return False
            self._client = client
            self._register_subscribers(client)
            self._stop_event.clear()
            self._thread = threading.Thread(
                target=self._poll_loop, name="training-net", daemon=True
            )
            self._thread.start()
            logger.info(
                f"Đã kết nối node huấn luyện {self.config.host}:"
                f"{self.config.recv_port}/{self.config.send_port}"
            )
            return True

    def disconnect(self) -> None:
        """Đóng kết nối và dọn sạch bộ nhớ đệm phiên."""
        with self._lock:
            self._stop_event.set()
            thread, self._thread = self._thread, None
            client, self._client = self._client, None
        if thread is not None and thread.is_alive():
            thread.join(timeout=2.0)
        if client is not None:
            try:
                client.close()
            except Exception as exc:
                logger.warning(f"Lỗi khi đóng kết nối huấn luyện: {exc}")
        self.clear_caches()
        logger.info("Đã ngắt kết nối node huấn luyện")

    def clear_caches(self) -> None:
        self.traffic_data = {}
        self.route_data_cache = {}
        self.sim_data = {}
        self.echo_log = []
        self.last_update = 0.0

    def _poll_loop(self) -> None:
        """Bơm `client.update()` liên tục trên một luồng nền riêng.

        Luồng riêng chứ không dùng `threading.Timer` nối đuôi như lớp proxy
        fast-time: ở đây chỉ cần một luồng sống suốt phiên, dừng bằng cờ, nên
        không phải tạo/huỷ một đối tượng Timer mỗi 20 ms.
        """
        while not self._stop_event.is_set():
            client = self._client
            if client is None:
                break
            try:
                client.update()
            except Exception as exc:
                logger.warning(f"Lỗi vòng lặp mạng huấn luyện: {exc}")
                # Không tự ngắt kết nối: node có thể chỉ tắc nhất thời, và
                # ngắt ở đây sẽ xoá sạch bộ nhớ đệm giữa phiên tập.
            self._stop_event.wait(_POLL_INTERVAL_S)

    # ------------------------------------------------------------------
    # Handler riêng — KHÔNG dùng `WebATM/proxy/handlers/`
    # ------------------------------------------------------------------
    def _register_subscribers(self, client: BlueSkyClient) -> None:
        client.subscribe("ACDATA", self._on_acdata, actonly=True)
        client.subscribe("SIMINFO", self._on_siminfo)
        client.subscribe("ROUTEDATA", self._on_routedata)
        client.subscribe("ECHO", self._on_echo)

    def _on_acdata(self, data: Any) -> None:
        if not isinstance(data, Mapping):
            return
        self.traffic_data = make_json_serializable(dict(data))
        self.last_update = time.time()

    def _on_siminfo(
        self,
        speed: Any = 0.0,
        simdt: Any = 0.0,
        simt: Any = 0.0,
        simutc: Any = "",
        ntraf: Any = 0,
        state: Any = 0,
        scenname: Any = "",
        sender_id: Any = None,
    ) -> None:
        self.sim_data = {
            "speed": float(speed or 0.0),
            "simdt": float(simdt or 0.0),
            "simt": float(simt or 0.0),
            "simutc": str(simutc or ""),
            "ntraf": int(ntraf or 0),
            "state": int(state or 0),
            "scenname": str(scenname or ""),
        }
        self.last_update = time.time()

    def _on_routedata(self, data: Any) -> None:
        if not isinstance(data, Mapping):
            return
        acid = data.get("acid")
        if not acid:
            return
        self.route_data_cache[str(acid).upper()] = make_json_serializable(dict(data))

    def _on_echo(self, text: Any = "", flags: Any = 0, sender_id: Any = None) -> None:
        self.echo_log.append({"text": str(text or ""), "time": time.time()})
        if len(self.echo_log) > _ECHO_LIMIT:
            del self.echo_log[:-_ECHO_LIMIT]

    # ------------------------------------------------------------------
    # Gửi lệnh
    # ------------------------------------------------------------------
    def _server_target(self) -> bytes | None:
        """Định danh tiến trình SERVER của node huấn luyện.

        Lấy từ tập server đã phát hiện; nếu chưa có thì suy ra từ node đang
        hoạt động theo đúng công thức `proxy/managers/node_manager.addnodes`
        dùng (chỉ số tuần tự 0 trong cùng nhóm là server).
        """
        client = self._client
        if client is None:
            return None
        for server_id in client.servers:
            return server_id
        if client.act_id:
            return client.act_id[:-1] + seqidx2id(0)
        return None

    def send_command(self, command: str) -> bool:
        """Đẩy một dòng lệnh vào stack của node huấn luyện.

        Gửi thẳng chủ đề `STACK` tới node đang hoạt động — cố ý KHÔNG đi qua
        `CommandProcessor` của lớp proxy fast-time, vì lớp đó còn xử lý lệnh
        cục bộ, phát echo và đụng vào trạng thái toàn cục của FTS.
        """
        command = (command or "").strip()
        if not command:
            return False
        client = self._client
        if client is None or not client.running:
            logger.warning("Chưa kết nối node huấn luyện — không gửi được lệnh")
            return False
        target = client.act_id or self._server_target()
        if target is None:
            logger.warning("Chưa phát hiện node huấn luyện nào — không gửi được lệnh")
            return False
        ok = bool(client.send("STACK", command, target))
        logger.info(f"Huấn luyện → {safe_decode(target)}: {command} ({'ok' if ok else 'lỗi'})")
        return ok

    def send_quit(self) -> bool:
        """Yêu cầu server huấn luyện thoát êm.

        Engine nhận `QUIT` sẽ thoát vòng lặp rồi tự dừng các node con của nó.
        Đó là lý do phải gửi tới SERVER chứ không phải node: giết thẳng tiến
        trình cha sẽ để node con mồ côi và giữ cổng.
        """
        client = self._client
        target = self._server_target()
        if client is None or target is None:
            return False
        return bool(client.send("QUIT", "", target))

    # ------------------------------------------------------------------
    # Nối sang lớp NLU
    # ------------------------------------------------------------------
    def traffic_snapshot(self) -> TrafficSnapshot:
        """Ảnh chụp phiên để lớp kiểm chứng NLU soi.

        Dùng lại nguyên `TrafficSnapshot.from_traffic_data` của `WebATM/nlu/`:
        nó tự quy đổi đơn vị SI của ACDATA (mét, m/s) sang ft/kt. Chép lại phép
        quy đổi đó ở đây sẽ là nguồn sai lệch thầm lặng kinh điển.
        """
        if not self.connected:
            return TrafficSnapshot.empty()
        return TrafficSnapshot.from_traffic_data(self.traffic_data, self.route_data_cache)
