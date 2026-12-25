"""Đo TRÊN ENGINE THẬT cái khẳng định mà nhóm huấn lệnh tại sân dựa vào.

`WebATM/nlu/ground.py` nói rằng mười hai huấn lệnh tại sân/mặt đất chỉ được GHI
NHẬN vì engine Vatm-Engine không có lệnh nào thực hiện được chúng. Đó là một
khẳng định về engine, nên phải ĐO chứ không phải đọc mã rồi tin.

Ba phép đo, chạy trong MỘT tiến trình engine riêng (subprocess, giống
`tests/nlu_headless_harness.py`) để không nạp engine hai lần trong cùng phiên
pytest:

1. Bảng lệnh của engine KHÔNG chứa tên nào cho cất cánh, hạ cánh, vào vị trí,
   chạy ngược, thoát ly, chờ ngoài đường CHC, nổ máy, đẩy lùi hay bay lại.
2. `TAXI` CÓ trong bảng lệnh, nhưng là công tắc toàn cục kiểu bool của plugin
   AREA — phát `TAXI <tàu bay> <đường lăn>` thì engine từ chối.
3. Bắn cả loạt chuỗi lệnh "trông như huấn lệnh mặt đất" vào engine: toàn bộ
   trạng thái điều khiển của tàu bay KHÔNG đổi và không tàu bay nào biến mất.

BẪY ĐO LƯỜNG: không được so sánh `lat`/`lon`. Tàu bay vẫn đang bay nên toạ độ
luôn đổi giữa hai lần chụp, dù chẳng lệnh nào có tác dụng — so toạ độ thì phép đo
sẽ "phát hiện" một thay đổi không hề tồn tại. Chỉ so các ô ĐIỀU KHIỂN: độ cao/tốc
độ ấn định, hướng, và hai công tắc dẫn đường.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile

import pytest

from WebATM.nlu.ground import GROUND_VERBS

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FTS_DIR = os.path.join(_REPO, "FTS Server")

pytest.importorskip("numpy")
if not os.path.isdir(os.path.join(FTS_DIR, "bluesky")):
    pytest.skip("Không tìm thấy engine Vatm-Engine", allow_module_level=True)

pytestmark = pytest.mark.headless

#: Tên lệnh engine mà nhóm huấn lệnh tại sân sẽ cần — nếu một cái bất ngờ xuất
#: hiện thì thiết kế "chỉ ghi nhận" phải được xem lại, không im lặng giữ nguyên.
TEN_KHONG_DUOC_CO = (
    "LAND", "LANDING", "TAKEOFF", "TKOF", "LINEUP", "BACKTRACK",
    "HOLDSHORT", "VACATE", "STARTUP", "PUSHBACK", "GOAROUND", "CROSS",
)

#: Chuỗi lệnh "trông như huấn lệnh mặt đất" — thứ mà lớp NLU sẽ dựng nếu ai đó
#: gỡ bất biến "chỉ ghi nhận" đi.
LENH_BAN_THU = (
    "TAXI TEST01 E",
    "LAND TEST01 35R",
    "LINEUP TEST01 35R",
    "BACKTRACK TEST01",
    "VACATE TEST01 E4",
    "STARTUP TEST01",
    "GOAROUND TEST01",
    "HOLDSHORT TEST01 35R",
)

_O_DIEU_KHIEN = ("alt_m", "selalt_m", "selspd", "hdg", "swlnav", "swvnav")

_SIM_TEMPLATE = r'''
import json, os, sys
sys.path.insert(0, os.environ["FTS_DIR"])
os.chdir(os.environ["FTS_DIR"])
import bluesky as bs

bs.init(mode="sim", detached=True)

bang = getattr(bs.stack, "cmddict", None)
if not isinstance(bang, dict):
    from bluesky.stack import cmdparser
    bang = getattr(cmdparser.Command, "cmddict", {})
ten_lenh = sorted({k.upper() for k in bang})

bs.stack.stack("CRE TEST01,A320,16.0439,108.1994,0,2000,180")
for _ in range(40):
    bs.sim.step()

def chup():
    i = bs.traf.id.index("TEST01")
    return {
        "alt_m": round(float(bs.traf.alt[i]), 2),
        "selalt_m": round(float(bs.traf.selalt[i]), 2),
        "selspd": round(float(bs.traf.selspd[i]), 2),
        "hdg": round(float(bs.traf.hdg[i]), 2),
        "swlnav": bool(bs.traf.swlnav[i]),
        "swvnav": bool(bs.traf.swvnav[i]),
    }

truoc = chup()
# Mỗi lệnh phát xong thì BƯỚC mô phỏng ngay: `stack()` chỉ xếp hàng, lỗi tham số
# nổ ra lúc `sim.step()` xử lý hàng đợi. Gộp cả loạt rồi mới bước thì lệnh sau có
# thể bị bỏ qua khi lệnh trước làm hỏng lượt xử lý.
for cmd in json.loads(os.environ["LENH"]):
    bs.stack.stack(cmd)
    for _ in range(4):
        bs.sim.step()
for _ in range(40):
    bs.sim.step()

json.dump(
    {
        "ten_lenh": ten_lenh,
        "so_lenh": len(ten_lenh),
        "truoc": truoc,
        "sau": chup(),
        "ntraf": int(bs.traf.ntraf),
        "ids": list(bs.traf.id),
    },
    open(os.environ["OUT"], "w", encoding="utf-8"),
)
'''


@pytest.fixture(scope="module")
def engine() -> dict:
    """Chạy engine đúng một lần cho cả tệp."""
    with tempfile.TemporaryDirectory() as tmp:
        script = os.path.join(tmp, "do_ground.py")
        out = os.path.join(tmp, "ra.json")
        with open(script, "w", encoding="utf-8") as f:
            f.write(_SIM_TEMPLATE)
        env = {
            **os.environ,
            "FTS_DIR": FTS_DIR,
            "OUT": out,
            "LENH": json.dumps(list(LENH_BAN_THU)),
            "PYTHONIOENCODING": "utf-8",
        }
        proc = subprocess.run(
            [sys.executable, script],
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=600,
        )
        if not os.path.exists(out):
            pytest.fail(
                f"Engine không chạy được (mã {proc.returncode}):\n"
                f"{(proc.stderr or '')[-2000:]}"
            )
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        # Engine KHÔNG ném ngoại lệ ngay lúc `stack()` xếp lệnh: nó chỉ xếp vào
        # hàng đợi, và lỗi tham số nổ ra lúc `sim.step()` xử lý hàng đợi — ở đó
        # engine tự bắt rồi in ra. Nên lời từ chối phải đọc từ đầu ra tiến
        # trình, không phải từ `loi_nem`.
        data["dau_ra"] = (proc.stdout or "") + (proc.stderr or "")
        return data


# ===========================================================================
# 1. Engine không có lệnh nào cho nhóm này
# ===========================================================================


def test_engine_khong_co_lenh_cat_ha_canh_hay_lan(engine):
    """Căn cứ số 1 của `GROUND_ADVISORY`. Nếu một ngày engine có thật lệnh
    `LAND` hay `LINEUP`, bài này đỏ và buộc phải xem lại thiết kế "chỉ ghi
    nhận" — thay vì để nó âm thầm lạc hậu."""
    co = [t for t in TEN_KHONG_DUOC_CO if t in set(engine["ten_lenh"])]
    assert not co, (
        f"Engine nay ĐÃ có {co} — phải xem lại thiết kế 'chỉ ghi nhận' của"
        f" WebATM/nlu/ground.py"
    )


def test_so_lenh_engine_dung_nhu_tai_lieu_trong_ma(engine):
    """`GROUND_ADVISORY` và `COM_ADVISORY` đều nói "đã rà toàn bộ 206 lệnh".
    Con số ấy phải đúng, nếu không hai đoạn giải thích gửi cho kiểm soát viên
    là sai sự thật."""
    assert engine["so_lenh"] == 206, (
        f"Engine có {engine['so_lenh']} lệnh, không phải 206 — hãy cập nhật"
        f" COM_ADVISORY và GROUND_ADVISORY cho khớp."
    )


def test_TAXI_cua_engine_la_cong_tac_toan_cuc_chu_khong_phai_huan_lenh(engine):
    """Căn cứ số 2: `TAXI` CÓ trong bảng lệnh — đó chính là chỗ nguy hiểm. Nó là
    `TAXI ON/OFF [alt]` của plugin AREA, tham số kiểu bool; dựng `TAXI <tàu bay>
    <đường lăn>` vừa vô tác dụng vừa nhắm vào một công tắc chung của cả buồng
    tập. Engine phải TỪ CHỐI chuỗi đó, và lời từ chối nêu đúng lý do: tham số
    đầu tiên của `TAXI` là một giá trị bool, không phải số hiệu tàu bay."""
    assert "TAXI" in set(engine["ten_lenh"])
    assert "as bool" in engine["dau_ra"], (
        "Engine lẽ ra phải từ chối 'TAXI TEST01 E' vì tham số kiểu bool;"
        f" đầu ra thực tế:\n{engine['dau_ra'][-1500:]}"
    )


# ===========================================================================
# 2. Bắn thẳng vào engine thì không có gì xảy ra
# ===========================================================================


def test_khong_lenh_mat_dat_nao_doi_duoc_trang_thai_dieu_khien(engine):
    """Căn cứ số 3. So từng ô ĐIỀU KHIỂN chứ không so toạ độ — xem bẫy đo lường
    ở đầu tệp."""
    khac = {
        k: (engine["truoc"][k], engine["sau"][k])
        for k in _O_DIEU_KHIEN
        if engine["truoc"][k] != engine["sau"][k]
    }
    assert not khac, f"Có ô điều khiển đổi sau khi bắn lệnh mặt đất: {khac}"


def test_khong_tau_bay_nao_bien_mat(engine):
    """`TAXI OFF` của plugin AREA liên quan tới cơ chế tự xoá tàu bay dưới
    1.500 ft. Đo để chắc rằng loạt lệnh trên không xoá mất tàu bay nào."""
    assert engine["ntraf"] == 1
    assert engine["ids"] == ["TEST01"]


# ===========================================================================
# 3. Tập lệnh nhóm mặt đất đúng bằng 12
# ===========================================================================


def test_du_muoi_hai_lenh(engine):
    """Giữ con số khớp với phần mô tả trong `ground.py` và trong thông điệp gửi
    kiểm soát viên."""
    assert len(GROUND_VERBS) == 12
