"""Cấu hình node Vatm-Engine dành RIÊNG cho huấn luyện thời gian thực.

Vì sao phải có node thứ hai (xem `WebATM/training/__init__.py` để biết đầy đủ):
nền tảng fast-time cam kết sinh lại kịch bản cho md5 giống hệt, nên không thể
cho người nói huấn lệnh chen vào giữa. Module huấn luyện vì thế chạy trên một
tiến trình engine KHÁC, cổng KHÁC, cache KHÁC, nhật ký KHÁC.

Bốn thứ phải tách khỏi FTS, và tách ở đâu:

================  ==========  ==============  ===========================
thứ               FTS         huấn luyện      tách bằng cách nào
================  ==========  ==============  ===========================
cổng lệnh (TCP)   11000       11010           `recv_port` trong cfg riêng
cổng dữ liệu(TCP) 11001       11011           `send_port` trong cfg riêng
cổng dò (UDP)     11000       11012           `discovery_port`
cache navdata     `cache/`    `cache_hl/`     `cache_path`
nhật ký           `output/`   `output_hl/`    `log_path`
================  ==========  ==============  ===========================

Cổng dò UDP là cái dễ quên nhất: `bluesky/network/discovery.py` mặc định
`discovery_port=11000` và `--headless` LUÔN bật chế độ dò, lại còn bind socket
với `SO_REUSEADDR`. Nghĩa là nếu để nguyên, node huấn luyện sẽ bind đè UDP
11000 mà **không báo lỗi**, rồi hai engine cùng nhận gói dò của nhau. Đặt
`discovery_port` riêng là cách duy nhất loại hẳn chuyện đó mà không phải sửa
một dòng nào trong `FTS Server/bluesky/`.

Tệp cấu hình được SINH LẠI từ `settings.cfg` của FTS mỗi lần khởi động node
(xem `render_config_text`), chỉ ghi đè đúng năm khoá trên. Nhờ vậy mọi thay đổi
khác của FTS (mô hình tính năng BADA, danh sách plugin, simdt…) tự động theo
sang mà không phải chép tay — và ngược lại, module này không bao giờ ghi vào
`settings.cfg` của FTS.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

#: Cổng của nền tảng fast-time. Hằng số này chỉ dùng để TỪ CHỐI cấu hình trùng
#: cổng — không bao giờ dùng để kết nối tới FTS từ module huấn luyện.
FTS_PORTS: frozenset[int] = frozenset({11000, 11001})

#: Mặc định cho node huấn luyện. Chọn 1101x chứ không phải 1100x để chừa hẳn
#: dải 11002–11009 làm khoảng đệm: engine đặt cổng gửi = cổng nhận + 1, nên hai
#: cặp cổng sát nhau rất dễ chồng lấn khi về sau thêm node thứ ba.
DEFAULT_RECV_PORT = 11010
DEFAULT_SEND_PORT = 11011
DEFAULT_DISCOVERY_PORT = 11012

#: Thư mục gốc kho mã (chứa cả `WebATM/` lẫn `FTS Server/`).
_REPO_ROOT = Path(__file__).resolve().parent.parent.parent

#: Tên các khoá bị ghi đè khi sinh cfg huấn luyện từ cfg của FTS.
_OVERRIDDEN_KEYS = (
    "recv_port",
    "send_port",
    "discovery_port",
    "cache_path",
    "log_path",
)


def _env_port(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if not raw:
        return default
    try:
        port = int(raw)
    except ValueError as exc:
        raise ValueError(f"{name}={raw!r} không phải số cổng hợp lệ.") from exc
    if not (1024 <= port <= 65535):
        raise ValueError(f"{name}={port} nằm ngoài dải cổng cho phép (1024–65535).")
    return port


@dataclass(frozen=True)
class TrainingConfig:
    """Mọi tham số của node huấn luyện, gom về một chỗ và bất biến."""

    host: str = "localhost"
    recv_port: int = DEFAULT_RECV_PORT
    send_port: int = DEFAULT_SEND_PORT
    discovery_port: int = DEFAULT_DISCOVERY_PORT
    engine_dir: Path = _REPO_ROOT / "FTS Server"
    #: Tên (không phải đường dẫn) của thư mục cache/nhật ký riêng, tính tương
    #: đối so với `engine_dir` đúng như engine hiểu `cache_path`/`log_path`.
    cache_dirname: str = "cache_huanluyen"
    log_dirname: str = "output_huanluyen"

    # -- dựng ---------------------------------------------------------------
    @classmethod
    def from_env(cls) -> TrainingConfig:
        """Đọc cấu hình từ biến môi trường, rồi tự kiểm tính hợp lệ.

        Biến môi trường (đặt tên theo lối `BLUESKY_SERVER_HOST` đã có):

        * `TRAINING_ENGINE_HOST`    — máy chạy node huấn luyện (mặc định localhost)
        * `TRAINING_RECV_PORT`      — cổng lệnh  (mặc định 11010)
        * `TRAINING_SEND_PORT`      — cổng dữ liệu (mặc định 11011)
        * `TRAINING_DISCOVERY_PORT` — cổng dò UDP (mặc định 11012)
        """
        config = cls(
            host=os.environ.get("TRAINING_ENGINE_HOST", "localhost").strip() or "localhost",
            recv_port=_env_port("TRAINING_RECV_PORT", DEFAULT_RECV_PORT),
            send_port=_env_port("TRAINING_SEND_PORT", DEFAULT_SEND_PORT),
            discovery_port=_env_port("TRAINING_DISCOVERY_PORT", DEFAULT_DISCOVERY_PORT),
        )
        config.validate()
        return config

    def validate(self) -> None:
        """Chặn mọi cấu hình có thể đụng tới nền tảng fast-time đang chạy thật.

        Đây là hàng rào quan trọng nhất của cả module: máy chạy mã này đồng thời
        là máy chạy thật. Một lỗi đánh máy trong biến môi trường mà lọt qua đây
        sẽ khiến node huấn luyện bind đè cổng của FTS và hạ dịch vụ đang khai
        thác.
        """
        ports = (self.recv_port, self.send_port, self.discovery_port)
        clash = sorted(set(ports) & FTS_PORTS)
        if clash:
            raise ValueError(
                f"Cổng {clash} đang là cổng của nền tảng fast-time"
                f" ({sorted(FTS_PORTS)}); node huấn luyện phải dùng cổng khác."
            )
        if len(set(ports)) != len(ports):
            raise ValueError(
                f"Ba cổng huấn luyện phải khác nhau, hiện là {ports}."
                " (Cổng dò là UDP nên về kỹ thuật có thể trùng cổng TCP, nhưng"
                " trùng số chỉ làm người đọc nhật ký hiểu nhầm.)"
            )

    # -- đường dẫn ----------------------------------------------------------
    @property
    def engine_script(self) -> Path:
        return self.engine_dir / "BlueSky.py"

    @property
    def fts_config_file(self) -> Path:
        """Cfg của nền tảng fast-time. CHỈ ĐỌC, không bao giờ ghi."""
        return self.engine_dir / "settings.cfg"

    @property
    def config_file(self) -> Path:
        """Cfg sinh ra cho node huấn luyện."""
        return self.engine_dir / "settings_huanluyen.cfg"

    @property
    def cache_dir(self) -> Path:
        return self.engine_dir / self.cache_dirname

    @property
    def log_dir(self) -> Path:
        return self.engine_dir / self.log_dirname

    @property
    def node_log_file(self) -> Path:
        """Nơi hứng stdout/stderr của tiến trình engine huấn luyện.

        Phải chuyển hướng ra tệp chứ không để chung console với WebATM: đã có
        tiền lệ tiến trình chết lặng với mã 0xC000013A vì dùng chung console.
        """
        return self.log_dir / "node.log"

    @property
    def state_file(self) -> Path:
        """Nơi ghi lai lịch tiến trình do CHÍNH module này sinh ra.

        Có tệp này thì sau khi WebATM khởi động lại vẫn nhận lại được node cũ
        của mình, thay vì thấy một tiến trình lạ chiếm cổng rồi không dám làm
        gì. Đây cũng là bằng chứng duy nhất cho phép `node.py` dừng một tiến
        trình: không có lai lịch thì không được đụng tới.
        """
        return self.log_dir / "node_state.json"

    # -- sinh tệp cấu hình ---------------------------------------------------
    def render_config_text(self, source_text: str) -> str:
        """Dựng nội dung cfg huấn luyện từ nội dung cfg của FTS.

        Hàm thuần (không chạm đĩa) để test được: bỏ đi mọi dòng gán năm khoá
        bị ghi đè rồi nối thêm khối ghi đè ở cuối. Chú thích nhiều dòng của cfg
        gốc giữ nguyên — chỉ dòng gán bị loại.
        """
        kept: list[str] = []
        for line in source_text.splitlines():
            key = line.split("=", 1)[0].strip()
            if key in _OVERRIDDEN_KEYS:
                continue
            kept.append(line)

        overrides = [
            "",
            "# " + "=" * 72,
            "# SINH TỰ ĐỘNG bởi WebATM/training/config.py — ĐỪNG SỬA TAY.",
            "# Tệp này được viết lại từ settings.cfg mỗi lần khởi động node",
            "# huấn luyện; mọi sửa đổi thủ công sẽ mất.",
            "# " + "=" * 72,
            f"recv_port = {self.recv_port}",
            f"send_port = {self.send_port}",
            f"discovery_port = {self.discovery_port}",
            f"cache_path = '{self.cache_dirname}'",
            f"log_path = '{self.log_dirname}'",
            "",
        ]
        return "\n".join(kept + overrides)

    def to_dict(self) -> dict[str, object]:
        return {
            "host": self.host,
            "recv_port": self.recv_port,
            "send_port": self.send_port,
            "discovery_port": self.discovery_port,
            "fts_ports": sorted(FTS_PORTS),
            "config_file": str(self.config_file),
            "log_file": str(self.node_log_file),
        }
