"""Module huấn luyện kiểm soát viên không lưu — THỜI GIAN THỰC, NODE RIÊNG.

Vì sao module này tách hẳn khỏi nền tảng fast-time chứ không ghép vào
`WebATM/proxy/`. Ba lý do, đều là ràng buộc cứng chứ không phải sở thích:

1. **Tính tái lập.** Kịch bản FTS cam kết sinh lại cho md5 giống hệt. Cho người
   nói huấn lệnh chen vào giữa một lượt chạy là mất sạch cam kết đó, cùng với
   giá trị của toàn bộ hồ sơ minh chứng đã dựng trên nó.
2. **Xung khắc với `MOVE`.** Kịch bản FTS dùng hàng nghìn lệnh `MOVE`, mà `MOVE`
   vô hiệu hoá plugin tránh va chạm. Huấn lệnh người chen vào sẽ chọi thẳng với
   lịch đã tính sẵn.
3. **Khác tốc độ.** FTS chạy 8x; buồng tập chạy 1x.

Hệ quả kiến trúc: một tiến trình Vatm-Engine **thứ hai**, cổng khác (1101x thay
vì 11000/11001), cache khác, nhật ký khác. Node huấn luyện chết thì FTS vẫn
chạy bình thường, và ngược lại.

Bản đồ gói::

    config.py    cổng/đường dẫn + sinh settings_huanluyen.cfg; hàng rào chống
                 trùng cổng với FTS
    node.py      vòng đời tiến trình engine (khởi/dừng/soi), chỉ dừng tiến
                 trình do chính mình sinh
    client.py    kết nối ZMQ riêng + bộ nhớ đệm phiên riêng (KHÔNG dùng
                 `WebATM/proxy/`)
    aircraft.py  kiểm tham số và dựng lệnh CRE cho tàu bay tập
    separation.py  ba ngưỡng phân cách, đọc từ cfg của engine kèm lai lịch
    conflict.py  dự báo xung đột / CPA — bản chuyển thể `StateBased` của engine
    scenario.py  bài tập huấn luyện: đọc tệp, kiểm, dựng thành lệnh CRE
    scenarios/   tệp bài tập (JSON), KHÔNG chứa toạ độ — chỉ tên lộ điểm
    ticket.py    phiếu HMAC cho bước xác nhận readback
    session.py   mặt tiền: ghép node + client + `WebATM/nlu/`

Lớp hiểu huấn lệnh **dùng lại nguyên** `WebATM/nlu/` (bốn tầng: văn phạm → LLM
→ kiểm chứng → readback). Module này không sửa gì trong đó; nó chỉ đổi nguồn
ảnh chụp phiên từ proxy fast-time sang `TrainingClient`.
"""

from .aircraft import AircraftSpec, AircraftSpecError, default_fleet, parse_specs
from .client import TrainingClient
from .conflict import ConflictPair, ConflictTrack, detect
from .config import FTS_PORTS, TrainingConfig
from .node import TrainingNode, TrainingNodeError, is_port_listening
from .scenario import ScenarioError, TrainingScenario, get_scenario, load_catalogue
from .separation import SeparationStandard, load_separation_standard
from .session import TrainingSession, get_training_session, set_training_session

__all__ = [
    "FTS_PORTS",
    "AircraftSpec",
    "AircraftSpecError",
    "ConflictPair",
    "ConflictTrack",
    "ScenarioError",
    "SeparationStandard",
    "TrainingClient",
    "TrainingConfig",
    "TrainingNode",
    "TrainingNodeError",
    "TrainingScenario",
    "TrainingSession",
    "default_fleet",
    "detect",
    "get_scenario",
    "get_training_session",
    "is_port_listening",
    "load_catalogue",
    "load_separation_standard",
    "parse_specs",
    "set_training_session",
]
