"""Phiên huấn luyện: ghép node + lớp mạng + đường ống NLU thành một mặt tiền.

Route `WebATM/server/training_api.py` chỉ nói chuyện với lớp này, không tự ghép
node với client với NLU — y như `nlu_api.py` chỉ gọi `NluPipeline` chứ không tự
ghép bốn tầng.

Một phiên huấn luyện gồm bốn bước, theo đúng thứ tự:

1. node engine riêng đã chạy (cổng 1101x, xem `config.py`);
2. kết nối ZMQ riêng đã mở và đã thấy node hoạt động;
3. kịch bản sạch, chạy **1x** (`DTMULT 1`) — khác hẳn FTS chạy 8x;
4. có vài tàu bay để gõ huấn lệnh vào.

Bước 3 đáng nói: `RESET` và `DTMULT` nằm trong `FORBIDDEN_COMMANDS` của lớp
kiểm chứng NLU, nghĩa là **huấn lệnh không bao giờ sinh ra được chúng**. Chúng
chỉ được phát ở đây, từ lệnh dựng phiên của người vận hành, qua một route riêng
có quyền riêng. Ranh giới đó là cố ý: thứ kiểm soát viên nói vào micro không
bao giờ chạm tới được cần điều khiển phiên tập.
"""

from __future__ import annotations

import time
from typing import Any

from ..logger import get_logger
from ..nlu import AirwayNavigationData, Intent, NavigationData, NluPipeline, Status
from ..nlu import readback as readback_mod
from . import conflict, ticket
from .aircraft import AircraftSpec, AircraftSpecError, default_fleet, parse_specs
from .client import TrainingClient
from .config import TrainingConfig
from .node import TrainingNode, TrainingNodeError
from .scenario import ScenarioError, TrainingScenario, get_scenario
from .separation import SeparationStandard, load_separation_standard

logger = get_logger()

#: Thời gian chờ node engine báo danh sau khi kết nối ZMQ. Node con của engine
#: khởi sau tiến trình server nên cổng lên trước, node hoạt động lên sau.
_NODE_DISCOVERY_TIMEOUT_S = 25.0


class TrainingSession:
    """Mặt tiền duy nhất của module huấn luyện."""

    def __init__(
        self,
        config: TrainingConfig | None = None,
        *,
        node: TrainingNode | None = None,
        client: TrainingClient | None = None,
        navdata: NavigationData | None = None,
    ) -> None:
        self.config = config or TrainingConfig.from_env()
        self.node = node or TrainingNode(self.config)
        self.client = client or TrainingClient(self.config)
        # Tập điểm dẫn đường nạp một lần rồi dùng lại — cùng nguồn với
        # `/api/nlu/*`, nhưng là thể hiện riêng để hai lối vào không chờ nhau.
        self._navdata = navdata or AirwayNavigationData()
        self._aircraft: list[AircraftSpec] = []
        self._session_started_at: float | None = None
        #: Bài tập đang chạy, `None` khi phiên dựng bằng bộ tàu bay rời rạc.
        self._scenario: TrainingScenario | None = None
        #: Ngưỡng phân cách đang áp. Đọc một lần lúc dựng phiên, không đọc lại
        #: mỗi nhịp thăm dò — `/api/training/traffic` chạy 1 Hz, mà đọc tệp cfg
        #: mỗi giây chỉ để lấy ba con số không đổi là lãng phí thuần tuý.
        self._separation: SeparationStandard = load_separation_standard()

    # ------------------------------------------------------------------
    # Trạng thái
    # ------------------------------------------------------------------
    def status(self) -> dict[str, Any]:
        return {
            "node": self.node.status(),
            "link": self.client.status(),
            "session": {
                "active": self._session_started_at is not None,
                "started_at": self._session_started_at,
                "aircraft": [spec.to_dict() for spec in self._aircraft],
                "scenario": self._scenario.summary_dict() if self._scenario else None,
            },
            "separation": self._separation.to_dict(),
        }

    # ------------------------------------------------------------------
    # Vòng đời phiên
    # ------------------------------------------------------------------
    def _wait_for_active_node(self, timeout_s: float = _NODE_DISCOVERY_TIMEOUT_S) -> bool:
        deadline = time.time() + timeout_s
        while time.time() < deadline:
            if self.client.active_node is not None:
                return True
            time.sleep(0.3)
        return False

    def start(
        self,
        aircraft: Any | None = None,
        *,
        scenario_id: str | None = None,
        wait_s: float = 40.0,
    ) -> dict[str, Any]:
        """Khởi phiên huấn luyện từ đầu tới lúc có tàu bay trên màn hình.

        Ba cách nêu bộ tàu bay, theo thứ tự ưu tiên:

        1. `scenario_id` — một **bài tập** trong `WebATM/training/scenarios/`.
           Đây là đường chính: bài tập mang theo mục tiêu, nguồn dữ liệu và
           ngưỡng phân cách của riêng nó.
        2. `aircraft` — danh sách mô tả tàu bay do client gửi tường minh.
        3. Không nêu gì — bộ mặc định ba tàu bay rời rạc của `aircraft.py`,
           chỉ để gõ thử huấn lệnh.

        Nêu cả hai thì bị từ chối chứ không ưu tiên ngầm: hai nguồn tàu bay cho
        cùng một phiên là mâu thuẫn trong yêu cầu, không phải thứ đoán hộ được.
        """
        if scenario_id and aircraft is not None:
            raise ScenarioError(
                "Nêu đồng thời 'scenario' và 'aircraft' là mâu thuẫn:"
                " hãy chọn một bài tập, hoặc gửi danh sách tàu bay tường minh."
            )

        scenario: TrainingScenario | None = None
        if scenario_id:
            scenario = get_scenario(scenario_id)
            specs = scenario.specs()
        elif aircraft is None:
            specs = default_fleet()
        else:
            specs = parse_specs(aircraft)

        node_result = self.node.start(wait_s=wait_s)

        if not self.client.connect():
            raise TrainingNodeError(
                "Node huấn luyện đã chạy nhưng không mở được kết nối ZMQ tới nó."
            )
        if not self._wait_for_active_node():
            raise TrainingNodeError(
                f"Không nhận được node mô phỏng nào trong {_NODE_DISCOVERY_TIMEOUT_S:.0f}s."
                f" Xem {self.config.node_log_file}."
            )

        # Dựng phiên: kịch bản sạch, chạy thời gian thực 1x, tạo tàu bay, chạy.
        # Gộp vào một chuỗi để engine xử lý liền mạch theo đúng thứ tự.
        setup = ["RESET", "DTMULT 1"]
        setup += [spec.to_command() for spec in specs]
        setup.append("OP")
        sent = all(self.client.send_command(command) for command in setup)
        if not sent:
            raise TrainingNodeError("Gửi lệnh dựng phiên huấn luyện thất bại.")

        self._aircraft = specs
        self._scenario = scenario
        # Bài tập được phép đặt ngưỡng riêng; không có bài tập thì quay về ngưỡng
        # đọc từ cfg của engine.
        self._separation = scenario.separation if scenario else load_separation_standard()
        self._session_started_at = time.time()
        logger.info(
            f"Đã khởi phiên huấn luyện với {len(specs)} tàu bay"
            + (f" theo bài tập {scenario.id}" if scenario else "")
        )
        return {
            "started": True,
            "node_started": node_result.get("started", False),
            "commands": setup,
            **self.status(),
        }

    def add_aircraft(self, aircraft: Any) -> dict[str, Any]:
        """Thêm tàu bay vào phiên đang chạy."""
        specs = parse_specs(aircraft)
        if not self.client.connected:
            raise TrainingNodeError("Chưa kết nối node huấn luyện.")
        results = [
            {"command": spec.to_command(), "success": self.client.send_command(spec.to_command())}
            for spec in specs
        ]
        self._aircraft.extend(specs)
        return {"results": results, "aircraft": [s.to_dict() for s in self._aircraft]}

    def stop(self, stop_node: bool = False) -> dict[str, Any]:
        """Dừng phiên. Mặc định giữ node chạy để khởi phiên mới cho nhanh."""
        if self.client.connected:
            # Tạm dừng đồng hồ mô phỏng trước khi buông kết nối, để node không
            # còn chạy tiếp một mình với tàu bay bay vô định.
            self.client.send_command("HOLD")
        self._aircraft = []
        self._scenario = None
        self._session_started_at = None

        node_result: dict[str, Any] = {"stopped": False, "reason": "Giữ node đang chạy."}
        if stop_node:
            graceful = self.client.send_quit if self.client.connected else None
            node_result = self.node.stop(graceful=graceful)
            self.client.disconnect()
        else:
            self.client.disconnect()
        # Khoá `node_stop` chứ không phải `node`: `status()` bên dưới cũng trả
        # khoá `node` (trạng thái node), nên dùng cùng tên sẽ làm kết quả dừng
        # bị ghi đè mất — đã vấp đúng lỗi đó một lần.
        return {"stopped": True, "node_stop": node_result, **self.status()}

    # ------------------------------------------------------------------
    # Dữ liệu phiên
    # ------------------------------------------------------------------
    def traffic(self) -> dict[str, Any]:
        """Tàu bay đang có, dạng gọn cho bản đồ của trang huấn luyện."""
        data = self.client.traffic_data or {}
        ids = [str(x).upper() for x in (data.get("id") or [])]

        def column(key: str) -> list[Any]:
            values = list(data.get(key) or [])
            return values + [None] * (len(ids) - len(values))

        lat, lon = column("lat"), column("lon")
        alt, trk = column("alt"), column("trk")
        # Tốc độ ĐỐI ĐẤT là thứ màn hình ra-đa hiện và là thứ dự báo CPA cần;
        # `tas` chỉ là phương án dự phòng khi engine chưa phát `gs`. Trước đây
        # chỗ này chỉ đọc `tas`, nên con số trên nhãn vệt là tốc độ thực chứ
        # không phải tốc độ đối đất — lệch đúng bằng gió.
        gs, tas = column("gs"), column("tas")
        vs = column("vs")
        actype = column("actype")

        aircraft = []
        for i, acid in enumerate(ids):
            if not isinstance(lat[i], int | float) or not isinstance(lon[i], int | float):
                continue
            speed_ms = gs[i] if isinstance(gs[i], int | float) else tas[i]
            aircraft.append(
                {
                    "callsign": acid,
                    "actype": str(actype[i]).upper() if actype[i] else None,
                    "lat": float(lat[i]),
                    "lon": float(lon[i]),
                    # ACDATA dùng đơn vị SI; quy đổi bằng đúng hệ số của
                    # `WebATM/nlu/context.py` để hai nơi không lệch nhau.
                    "altitude_ft": float(alt[i]) / 0.3048 if isinstance(alt[i], int | float) else None,
                    "speed_kt": float(speed_ms) / 0.514444 if isinstance(speed_ms, int | float) else None,
                    "track_deg": float(trk[i]) % 360.0 if isinstance(trk[i], int | float) else None,
                    # m/s sang ft/phút. ACDATA CÓ phát `vs` (xem
                    # `bluesky/simulation/screenio.py::send_aircraft_data`); bản
                    # trước bỏ trống trường này nên bảng strip không có mũi tên
                    # leo/hạ và dự báo CPA phải coi mọi tàu bay là bay bằng.
                    "vertical_speed_fpm": (
                        float(vs[i]) / 0.3048 * 60.0 if isinstance(vs[i], int | float) else None
                    ),
                }
            )

        conflicts = conflict.detect(
            conflict.tracks_from_aircraft(aircraft), self._separation
        )
        return {
            "aircraft": aircraft,
            "sim": self.client.sim_data,
            "echo": self.client.echo_log[-20:],
            "conflicts": [pair.to_dict() for pair in conflicts],
            "separation": self._separation.to_dict(),
        }

    # ------------------------------------------------------------------
    # Nối lớp NLU đã có — TÁI DÙNG, KHÔNG SỬA
    # ------------------------------------------------------------------
    def _pipeline(self) -> NluPipeline:
        """Dựng đường ống NLU trên ảnh chụp phiên HUẤN LUYỆN.

        Khác biệt duy nhất so với `/api/nlu/parse`: ảnh chụp lấy từ
        `TrainingClient` chứ không từ proxy fast-time. Bốn tầng hiểu / kiểm
        chứng / readback phía sau là cùng một mã.
        """
        return NluPipeline(
            traffic=self.client.traffic_snapshot(),
            navdata=self._navdata,
        )

    def parse(self, text: str, secret: str) -> dict[str, Any]:
        """Hiểu một câu huấn lệnh gõ tay. KHÔNG gửi gì tới engine."""
        outcome = self._pipeline().parse(text)
        payload = outcome.to_dict()
        payload["confirmation_token"] = None
        if outcome.status is Status.OK and outcome.commands:
            intents = [c.intent.to_dict() for c in outcome.commands]
            token, expires_at = ticket.issue(intents, secret)
            payload["confirmation_token"] = token
            payload["expires_at"] = expires_at
        return payload

    def confirm(
        self,
        raw_intents: Any,
        token: str,
        secret: str,
    ) -> tuple[dict[str, Any], int, list[dict[str, Any]]]:
        """Gửi lệnh đã được đọc lại và xác nhận.

        Trả `(payload, mã HTTP, danh sách lệnh đã phát)`. Thành phần thứ ba để
        route ghi nhật ký kiểm toán mà không phải bóc lại payload.
        """
        if not isinstance(raw_intents, list) or not raw_intents:
            return {"error": "Thiếu danh sách 'intents'."}, 400, []

        reason = ticket.verify(raw_intents, token, secret)
        if reason:
            return {"error": reason}, 400, []

        try:
            intents = [Intent.from_dict(i) for i in raw_intents]
        except ValueError as exc:
            return {"error": str(exc)}, 400, []

        if not self.client.connected:
            return {"error": "Chưa kết nối node huấn luyện."}, 503, []

        # Kiểm chứng LẠI trên trạng thái phiên hiện tại. Một tàu bay biến mất
        # giữa lúc đọc readback và lúc bấm xác nhận vẫn phải bị chặn.
        pipeline = self._pipeline()
        commands = [pipeline.validate_intent(i) for i in intents]
        blocked = [issue.to_dict() for c in commands for issue in c.errors]
        if blocked:
            return (
                {
                    "sent": False,
                    "error": "Lệnh không còn hợp lệ ở thời điểm xác nhận.",
                    "issues": blocked,
                    "commands": [c.to_dict() for c in commands],
                },
                409,
                [],
            )

        results = []
        for command in commands:
            # Lệnh chỉ GHI NHẬN không có chuỗi lệnh engine: chuyển tần số (xem
            # `WebATM/nlu/rules_advanced.COM_ADVISORY`) và cả nhóm huấn lệnh tại
            # sân/mặt đất (xem `WebATM/nlu/ground.GROUND_ADVISORY`). Gửi chuỗi
            # rỗng xuống node huấn luyện thì vừa vô nghĩa vừa báo cáo sai là "đã
            # phát lệnh". Kiểm theo cờ `advisory` nên thêm lệnh ghi nhận mới
            # không phải đụng vào đây.
            if command.advisory:
                results.append(
                    {
                        "command": None,
                        "success": True,
                        "advisory": True,
                        "verb": command.intent.verb.value,
                        "source": command.intent.source.value,
                    }
                )
                continue
            engine_command = command.engine_command or ""
            success = bool(self.client.send_command(engine_command))
            results.append(
                {
                    "command": engine_command,
                    "success": success,
                    "advisory": False,
                    "source": command.intent.source.value,
                }
            )

        readback = readback_mod.build(commands)
        return (
            {
                "sent": all(r["success"] for r in results),
                "results": results,
                "readback": readback.to_dict() if readback is not None else None,
            },
            200,
            results,
        )


# ---------------------------------------------------------------------------
# Thể hiện dùng chung cho tiến trình web
# ---------------------------------------------------------------------------

_session: TrainingSession | None = None


def get_training_session() -> TrainingSession:
    """Lấy (và nếu cần thì dựng) phiên huấn luyện của tiến trình này.

    Dựng lười chứ không dựng lúc `create_app()`: đọc biến môi trường sai hoặc
    thiếu tệp engine sẽ chỉ làm hỏng route huấn luyện, chứ tuyệt đối không được
    làm WebATM không khởi động nổi — máy này đang chạy thật.
    """
    global _session
    if _session is None:
        _session = TrainingSession()
    return _session


def set_training_session(session: TrainingSession | None) -> None:
    """Thay thể hiện dùng chung. Dành cho test."""
    global _session
    _session = session


__all__ = [
    "AircraftSpec",
    "AircraftSpecError",
    "TrainingSession",
    "get_training_session",
    "set_training_session",
]
