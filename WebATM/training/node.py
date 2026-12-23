"""Vòng đời tiến trình Vatm-Engine của module huấn luyện.

Tách hẳn khỏi `WebATM/proxy/` và `WebATM/server/bluesky_server_status.py`: hai
chỗ đó quản node fast-time đang KHAI THÁC THẬT, còn chỗ này quản node huấn
luyện. Không chia sẻ một dòng trạng thái nào, nên node này chết thì FTS vẫn
chạy, và ngược lại.

Ba quy tắc an toàn, viết ra vì máy chạy mã này cũng là máy chạy thật:

1. **Chỉ dừng tiến trình do chính mình sinh.** Mỗi lần khởi động, PID và cặp
   cổng được ghi vào `node_state.json`. `stop()` chỉ đụng tới PID có trong lai
   lịch đó, và trước khi giết còn kiểm tên ảnh tiến trình đúng là `python`.
   Không bao giờ tra PID theo cổng rồi giết — đó chính là cách hạ nhầm dịch vụ.
2. **Không giành cổng.** `start()` từ chối nếu cổng huấn luyện đã có người
   nghe mà không phải node của mình, thay vì cứ khởi rồi để engine bind đè.
3. **Dừng êm trước, cưỡng chế sau.** Gọi `QUIT` qua ZMQ để engine tự dọn các
   node con của nó (`bluesky/network/server.py` làm việc đó trong nhánh thoát
   vòng lặp); chỉ khi quá hạn mới `taskkill /T` cả cây tiến trình CỦA MÌNH.
   Giết thẳng tiến trình cha mà bỏ qua bước êm sẽ để lại node con mồ côi.
"""

from __future__ import annotations

import json
import os
import platform
import shutil
import socket
import subprocess
import sys
import time
from collections.abc import Callable

from ..logger import get_logger
from .config import TrainingConfig

logger = get_logger()

#: Chữ ký để nhận ra tệp lai lịch đúng là của module này.
_STATE_KIND = "webfts-training-node"


def is_port_listening(port: int, timeout: float = 0.5, host: str = "localhost") -> bool:
    """Có tiến trình nào đang nghe TCP `port` không.

    Bản sao có chủ ý của `server/bluesky_server_status.py::is_port_listening`:
    module huấn luyện cố ý không import từ lớp quản node fast-time, để một thay
    đổi ở bên đó không bao giờ đổi hành vi bên này.
    """
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(timeout)
            return sock.connect_ex((host, port)) == 0
    except OSError:
        return False


class TrainingNodeError(RuntimeError):
    """Lỗi vòng đời node, thông điệp đã sẵn sàng hiện cho người dùng."""


class TrainingNode:
    """Khởi động / dừng / soi trạng thái một tiến trình engine huấn luyện.

    `spawn` và `port_check` tiêm được từ ngoài vào để test vòng đời mà không
    phải khởi engine thật — thứ không thể làm trên máy đang khai thác.
    """

    def __init__(
        self,
        config: TrainingConfig | None = None,
        *,
        spawn: Callable[[], subprocess.Popen] | None = None,
        port_check: Callable[[int], bool] | None = None,
    ) -> None:
        self.config = config or TrainingConfig.from_env()
        self.config.validate()
        self._spawn = spawn or self._spawn_engine
        self._port_check = port_check or (lambda port: is_port_listening(port, 0.4, self.config.host))
        self._process: subprocess.Popen | None = None
        self._pid: int | None = None
        self._started_at: float | None = None
        self._adopt_state()

    # ------------------------------------------------------------------
    # Lai lịch tiến trình
    # ------------------------------------------------------------------
    def _adopt_state(self) -> None:
        """Nhận lại node do lần chạy WebATM TRƯỚC của chính mình sinh ra.

        Không có bước này thì sau mỗi lần khởi động lại WebATM, node huấn luyện
        cũ vẫn chạy nhưng trở thành "tiến trình lạ" — không dừng được, không
        khởi lại được, chỉ còn cách can thiệp tay.
        """
        try:
            raw = json.loads(self.config.state_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return
        if raw.get("kind") != _STATE_KIND:
            return
        if raw.get("recv_port") != self.config.recv_port:
            # Cổng đã đổi qua biến môi trường: lai lịch cũ không còn nói về
            # node mà cấu hình hiện tại đang nhắm tới.
            return
        pid = raw.get("pid")
        if isinstance(pid, int) and pid > 0:
            self._pid = pid
            started = raw.get("started_at")
            self._started_at = float(started) if isinstance(started, int | float) else None
            logger.info(f"Nhận lại lai lịch node huấn luyện: PID {pid}")

    def _save_state(self) -> None:
        self.config.log_dir.mkdir(parents=True, exist_ok=True)
        payload = {
            "kind": _STATE_KIND,
            "pid": self._pid,
            "recv_port": self.config.recv_port,
            "send_port": self.config.send_port,
            "started_at": self._started_at,
        }
        try:
            self.config.state_file.write_text(
                json.dumps(payload, indent=2), encoding="utf-8"
            )
        except OSError as exc:
            logger.warning(f"Không ghi được lai lịch node huấn luyện: {exc}")

    def _clear_state(self) -> None:
        self._process = None
        self._pid = None
        self._started_at = None
        try:
            self.config.state_file.unlink(missing_ok=True)
        except OSError:
            pass

    # ------------------------------------------------------------------
    # Trạng thái
    # ------------------------------------------------------------------
    def is_running(self) -> bool:
        """Node đã sẵn sàng nhận lệnh chưa — đo bằng cổng, không bằng PID.

        Cổng mới là thứ quyết định: một tiến trình còn sống nhưng chưa bind
        xong cổng thì chưa dùng được, và một tiến trình đã chết thì cổng cũng
        không còn nghe.
        """
        return self._port_check(self.config.recv_port)

    def status(self) -> dict[str, object]:
        running = self.is_running()
        return {
            "running": running,
            "pid": self._pid,
            # `managed` = node này do chính WebATM sinh (có lai lịch). Nếu cổng
            # có người nghe mà không có lai lịch thì ai đó khởi engine bằng tay
            # — báo trung thực và TỪ CHỐI dừng hộ.
            "managed": self._pid is not None,
            "uptime_s": (time.time() - self._started_at) if self._started_at else None,
            **self.config.to_dict(),
        }

    # ------------------------------------------------------------------
    # Khởi động
    # ------------------------------------------------------------------
    def _prepare_workspace(self) -> None:
        """Sinh cfg riêng, tạo thư mục cache/nhật ký riêng, mồi sẵn cache.

        Mồi cache (chép `cache/navdata.p` sang cache huấn luyện) để node mới
        không phải dựng lại cơ sở dữ liệu dẫn đường từ đầu — vừa chậm, vừa là
        lần ghi duy nhất có thể đụng vào cache của FTS nếu dùng chung thư mục.
        """
        if not self.config.engine_script.exists():
            raise TrainingNodeError(
                f"Không tìm thấy {self.config.engine_script} — kiểm tra thư mục engine."
            )
        try:
            source = self.config.fts_config_file.read_text(encoding="utf-8")
        except OSError as exc:
            raise TrainingNodeError(
                f"Không đọc được {self.config.fts_config_file}: {exc}"
            ) from exc

        self.config.cache_dir.mkdir(parents=True, exist_ok=True)
        self.config.log_dir.mkdir(parents=True, exist_ok=True)
        self.config.config_file.write_text(
            self.config.render_config_text(source), encoding="utf-8"
        )

        fts_cache = self.config.engine_dir / "cache" / "navdata.p"
        own_cache = self.config.cache_dir / "navdata.p"
        if fts_cache.is_file() and not own_cache.exists():
            try:
                shutil.copy2(fts_cache, own_cache)
                logger.info("Đã mồi cache dẫn đường cho node huấn luyện")
            except OSError as exc:
                # Không nghiêm trọng: engine sẽ tự dựng lại, chỉ chậm hơn.
                logger.warning(f"Không mồi được cache dẫn đường: {exc}")

    def _spawn_engine(self) -> subprocess.Popen:
        """Khởi `BlueSky.py --headless --configfile <cfg huấn luyện>`.

        Hai cờ môi trường bắt buộc, lý do đã ghi kỹ ở `WebATM/main.py`: đường
        dẫn kho mã này chứa ký tự tiếng Việt, nên `PYTHONUTF8=1` là thứ duy
        nhất cứu được những chỗ engine gọi `open()` không truyền `encoding=`.
        """
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUTF8"] = "1"

        kwargs: dict[str, object] = {}
        if platform.system() == "Windows":
            # Nhóm tiến trình riêng: sự kiện Ctrl+C/Ctrl+Break trên console
            # chung không lọt sang node huấn luyện, và ngược lại. Đồng thời đây
            # là điều kiện để engine gửi được CTRL_BREAK cho các node con của
            # chính nó khi thoát êm.
            kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP

        log_handle = open(self.config.node_log_file, "ab", buffering=0)  # noqa: SIM115
        try:
            return subprocess.Popen(
                [
                    sys.executable,
                    "BlueSky.py",
                    "--headless",
                    "--configfile",
                    str(self.config.config_file),
                ],
                cwd=str(self.config.engine_dir),
                env=env,
                stdout=log_handle,
                stderr=subprocess.STDOUT,
                stdin=subprocess.DEVNULL,
                **kwargs,
            )
        except Exception:
            log_handle.close()
            raise

    def start(self, wait_s: float = 40.0) -> dict[str, object]:
        """Khởi node huấn luyện và chờ cổng lệnh sẵn sàng."""
        if self.is_running():
            logger.info("Node huấn luyện đã chạy sẵn — không khởi thêm")
            return {"started": False, "already_running": True, **self.status()}

        for port in (self.config.send_port, self.config.discovery_port):
            if self._port_check(port):
                raise TrainingNodeError(
                    f"Cổng {port} đã có tiến trình khác chiếm."
                    " Không khởi node huấn luyện để tránh giành cổng."
                )

        self._prepare_workspace()
        logger.info(
            f"Khởi node huấn luyện trên cổng {self.config.recv_port}/{self.config.send_port}"
        )
        process = self._spawn()
        self._process = process
        self._pid = process.pid
        self._started_at = time.time()
        self._save_state()

        deadline = time.time() + wait_s
        while time.time() < deadline:
            if self._port_check(self.config.recv_port):
                logger.info(f"Node huấn luyện sẵn sàng (PID {self._pid})")
                return {"started": True, "already_running": False, **self.status()}
            if process.poll() is not None:
                code = process.returncode
                self._clear_state()
                raise TrainingNodeError(
                    f"Tiến trình engine huấn luyện thoát sớm với mã {code}."
                    f" Xem {self.config.node_log_file}."
                )
            time.sleep(0.5)

        raise TrainingNodeError(
            f"Node huấn luyện đã khởi (PID {self._pid}) nhưng cổng"
            f" {self.config.recv_port} không lên trong {wait_s:.0f}s."
            f" Xem {self.config.node_log_file}."
        )

    # ------------------------------------------------------------------
    # Dừng
    # ------------------------------------------------------------------
    def _is_own_python_process(self, pid: int) -> bool:
        """PID này có còn là một tiến trình Python không.

        Hàng rào cuối trước khi cưỡng chế: PID được hệ điều hành dùng lại, nên
        một lai lịch cũ vài ngày hoàn toàn có thể trỏ vào tiến trình khác —
        đúng loại nhầm lẫn mà quy tắc "không giết tiến trình của người khác"
        sinh ra để chặn.
        """
        if platform.system() != "Windows":
            try:
                os.kill(pid, 0)
                return True
            except OSError:
                return False
        try:
            out = subprocess.run(
                ["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"],
                capture_output=True,
                text=True,
                timeout=10,
            ).stdout
        except Exception as exc:
            logger.warning(f"Không tra được tiến trình PID {pid}: {exc}")
            return False
        return "python" in out.lower()

    def _force_kill(self, pid: int) -> None:
        """Giết cả cây tiến trình của PID này. Chỉ gọi cho PID có lai lịch.

        Phải là CẢ CÂY, không chỉ PID của ta. Đo thật trên máy này (23/12):
        `BlueSky.py --headless` tự sinh một tiến trình con có **cùng dòng lệnh**,
        và chính tiến trình CON mới là tiến trình bind cổng::

            PID 7608 (ta sinh)  python BlueSky.py --headless --configfile ...
             └─ PID 5492        python BlueSky.py --headless --configfile ...
                                 ← cái này mới nghe 11010/11011

        Thêm vào đó, server còn sinh các node mô phỏng riêng (`-m bluesky --sim`).
        Giết mỗi PID của ta sẽ để lại tiến trình con vẫn giữ cổng, và lần khởi
        sau sẽ báo "cổng đã có người chiếm" mà không ai hiểu vì sao.
        """
        if platform.system() == "Windows":
            # `/T` giết đệ quy cả cây — đã kiểm chứng: sau lệnh này cổng
            # 11010/11011 được giải phóng hoàn toàn.
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(pid)],
                capture_output=True,
                timeout=15,
            )
        else:
            try:
                os.killpg(os.getpgid(pid), 9)
            except (OSError, AttributeError):
                try:
                    os.kill(pid, 9)
                except OSError:
                    pass
        logger.info(f"Đã cưỡng chế dừng cây tiến trình node huấn luyện PID {pid}")

    def stop(
        self,
        graceful: Callable[[], bool] | None = None,
        wait_s: float = 12.0,
    ) -> dict[str, object]:
        """Dừng node huấn luyện.

        `graceful` là hàm do `TrainingClient` cung cấp để gửi `QUIT` qua ZMQ.
        Truyền vào thay vì tự gọi để `node.py` không phải biết gì về lớp mạng.
        """
        if not self.is_running() and self._pid is None:
            return {"stopped": False, "reason": "Node huấn luyện không chạy."}

        if self._pid is None:
            # Cổng có người nghe nhưng không phải node của mình. Báo rõ và
            # dừng tay — đây đúng là trường hợp quy tắc an toàn số 1 nhắm tới.
            raise TrainingNodeError(
                f"Cổng {self.config.recv_port} đang có tiến trình mà WebATM không"
                " sinh ra. Từ chối dừng hộ: hãy dừng tiến trình đó bằng tay."
            )

        pid = self._pid
        if graceful is not None:
            try:
                if graceful():
                    logger.info("Đã gửi QUIT cho node huấn luyện, chờ thoát êm")
                    deadline = time.time() + wait_s
                    while time.time() < deadline:
                        if not self.is_running():
                            self._clear_state()
                            return {"stopped": True, "graceful": True, "pid": pid}
                        time.sleep(0.4)
            except Exception as exc:
                logger.warning(f"Gửi QUIT thất bại, chuyển sang cưỡng chế: {exc}")

        if self._is_own_python_process(pid):
            self._force_kill(pid)
        else:
            logger.info(f"PID {pid} không còn là tiến trình Python — không đụng tới")

        deadline = time.time() + 8.0
        while time.time() < deadline and self.is_running():
            time.sleep(0.4)
        still_running = self.is_running()
        self._clear_state()
        if still_running:
            raise TrainingNodeError(
                f"Đã cưỡng chế PID {pid} nhưng cổng {self.config.recv_port} vẫn còn nghe."
            )
        return {"stopped": True, "graceful": False, "pid": pid}
