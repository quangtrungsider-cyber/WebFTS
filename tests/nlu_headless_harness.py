"""Đồ gá chạy engine headless cho nhóm huấn lệnh MỞ RỘNG.

KHÔNG phải tệp kiểm thử (pytest chỉ thu `test_*.py`): đây là phần *hạ tầng* mà
`tests/test_nlu_headless_extended.py` dùng — bảng ca, ảnh chụp phiên, hai kịch
bản chạy engine và các hàm đo. Tách ra để mỗi tệp ở dưới trần 500 dòng của dự
án, và để phần "đo thế nào" không lẫn với phần "kết luận gì".

Toàn bộ quy ước đo (dung sai, nhịp lấy mẫu, bẫy đo lường) ghi ở đầu
`tests/test_nlu_headless_extended.py`.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile

import pytest

from WebATM.nlu import AirwayNavigationData, NluPipeline, Status, TrafficSnapshot

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FTS_DIR = os.path.join(_REPO, "FTS Server")

pytest.importorskip("numpy")
if not os.path.isdir(os.path.join(FTS_DIR, "bluesky")):
    pytest.skip("Không tìm thấy engine Vatm-Engine", allow_module_level=True)

FT = 3.280839895
KT = 1.0 / 0.514444
FPM = 60.0 / 0.3048
DT_MAU = 0.25
T_CMD = 20.0
T_CMD2 = 60.0
T_END = 300.0
FL_CRUISE = 300
CAS_CRUISE = 280

#: Đường bay thật, có trong cả dữ liệu dự án lẫn navdb của engine.
RTE_NEAR = ["XONUS", "ITBAM", "BUNTA"]
RTE_FAR = ["LAVAN", "GONLY"]
COND_FIX = "XONUS"
#: 15 NM trước XONUS trên phương vị VILAO→XONUS (057°) — đo được tàu bay qua
#: XONUS vào khoảng t = 101,5 s, tức là trong tầm T_END.
NEAR_LAT, NEAR_LON, NEAR_HDG = 17.9354, 107.0111, 57

TOL_HDG_DEG = 1.0
TOL_ALT_FT = 50.0
TOL_SPD_KT = 2.0
#: Dung sai tốc độ lên/xuống. Rộng hơn các dung sai khác vì mô hình tính năng
#: điều chỉnh lực đẩy liên tục; sai số dư đo được là dưới 60 ft/phút.
TOL_VS_FPM = 150.0

#: Tốc độ lên/xuống của tàu bay ca VS tại thời điểm lớp kiểm chứng nhìn vào.
#: Phải KHÁC 0 và đúng chiều, nếu không lệnh bị chặn — đó chính là luật đang
#: được kiểm (`rules_advanced.check_vertical_speed`).
VS_CURRENT_FPM = -1500.0

# (số hiệu, loại, câu gõ vào, nhóm)
CASES: list[tuple[str, str, str, str]] = [
    # --- nhiều mệnh đề trong một câu ------------------------------------
    ("HVN501", "A359", "HVN501 descend flight level 280 speed 250", "multi"),
    # --- mực bay KÈM tốc độ xuống ----------------------------------------
    (
        "VJC502",
        "A320",
        "VJC502 descend flight level 280 rate of descent 1500 feet per minute",
        "altrate",
    ),
    # --- tốc độ xuống đứng một mình (tàu bay ĐANG hạ độ cao) -------------
    ("VJC503", "A320", "VJC503 descend at 3000 feet per minute", "vs"),
    # --- huấn lệnh điều kiện ---------------------------------------------
    ("QTR504", "B77W", "QTR504 after passing XONUS descend flight level 240", "at_alt"),
    ("HVN505", "A359", "HVN505 after passing XONUS reduce speed 250 knots", "at_spd"),
    ("VJC506", "A320", "VJC506 after passing XONUS turn right heading 270", "at_hdg"),
    # --- chuyển tần số: hợp lệ nhưng KHÔNG sinh lệnh engine --------------
    ("HVN507", "A359", "HVN507 contact Ho Chi Minh Control on 125.5", "com"),
]

#: Lệnh bị lớp kiểm chứng TỪ CHỐI, cố tình bắn thẳng vào engine để đo hậu quả
#: thật. (số hiệu, loại, nhóm vị trí, danh sách (t, lệnh thô))
REJECTED: list[tuple[str, str, str, list[tuple[float, str]]]] = [
    # VS không có mực bay đích -> engine nhận rồi KHÔNG làm gì
    ("BAD11", "A320", "far", [(T_CMD, "VS BAD11 1500")]),
    # Dấu của VS bị bỏ qua: hai tàu bay cùng hạ độ cao, dấu ngược nhau
    ("BAD12", "A320", "far", [(T_CMD, "ALT BAD12 FL240"), (T_CMD2, "VS BAD12 3000")]),
    ("BAD13", "A320", "far", [(T_CMD, "ALT BAD13 FL240"), (T_CMD2, "VS BAD13 -3000")]),
    # Lệnh lồng thiếu số hiệu tàu bay -> hỏng âm thầm lúc qua điểm
    ("BAD14", "A320", "near", [(T_CMD, "AT BAD14 XONUS DO ALT FL240")]),
    # Dạng kết hợp alt/spd -> engine ghi TỐC ĐỘ vào ô ĐỘ CAO (lỗi engine)
    ("BAD15", "A320", "near", [(T_CMD, "AT BAD15 ITBAM FL240/250")]),
    # Điểm điều kiện ngoài đường bay -> không có gì được xếp hàng
    ("BAD16", "A320", "near", [(T_CMD, "AT BAD16 LAVAN DO ALT BAD16 FL240")]),
    # AT bật lại dẫn đường ngang trên một tàu bay đang bay vector
    (
        "BAD17",
        "A320",
        "near",
        [(T_CMD, "HDG BAD17 180"), (T_CMD + 5.0, "AT BAD17 XONUS DO ALT BAD17 FL240")],
    ),
]

NEAR_KINDS = {"at_alt", "at_spd", "at_hdg"}


def kind_of(callsign: str) -> str:
    return next(c[3] for c in CASES if c[0] == callsign)


def ids(*kinds: str) -> list[str]:
    return [c[0] for c in CASES if c[3] in kinds]


# ---------------------------------------------------------------------------
# Lớp NLU sinh lệnh (không gõ tay chuỗi lệnh nào)
# ---------------------------------------------------------------------------


def _snapshot() -> TrafficSnapshot:
    """Ảnh chụp phiên khớp với kịch bản sắp dựng (ACDATA dùng đơn vị SI)."""
    acids = [c[0] for c in CASES]
    return TrafficSnapshot.from_traffic_data(
        {
            "id": acids,
            "actype": [c[1] for c in CASES],
            "alt": [FL_CRUISE * 100 / FT] * len(acids),
            "tas": [CAS_CRUISE / KT] * len(acids),
            "trk": [
                float(NEAR_HDG if c[3] in NEAR_KINDS else 90) for c in CASES
            ],
            "vs": [
                (VS_CURRENT_FPM / FPM) if c[3] == "vs" else 0.0 for c in CASES
            ],
        },
        {acid: {"wpname": list(RTE_NEAR)} for acid in ids(*NEAR_KINDS)},
    )


@pytest.fixture(scope="session")
def nlu_output() -> dict[str, dict]:
    """Chạy lớp NLU cho từng câu, trả về lệnh + readback theo từng tàu bay."""
    pipe = NluPipeline(
        traffic=_snapshot(), navdata=AirwayNavigationData(), use_llm=False
    )
    out: dict[str, dict] = {}
    for callsign, _actype, sentence, kind in CASES:
        outcome = pipe.parse(sentence)
        assert outcome.status is Status.OK, (
            f"{sentence!r} -> {outcome.status.value}: "
            f"{[i.code for i in outcome.issues]}"
        )
        out[callsign] = {
            "sentence": sentence,
            "kind": kind,
            "commands": [c.engine_command for c in outcome.commands],
            "advisory": [c.advisory for c in outcome.commands],
            "readback": outcome.readback.text,
            "warnings": list(outcome.readback.warnings),
        }
    return out


# ---------------------------------------------------------------------------
# Chạy engine headless đúng một lần
# ---------------------------------------------------------------------------

_SIM_TEMPLATE = r'''
import json, os, sys
sys.path.insert(0, os.environ["FTS_DIR"])
import bluesky as bs

CFG = json.loads(os.environ["SIM_CFG"])
bs.init(mode="sim", detached=True)

FT = 3.280839895
KT = 1.0 / 0.514444
FPM = 60.0 / 0.3048

for ac in CFG["aircraft"]:
    bs.stack.stack("CRE {},{},{},{},{},{},{}".format(
        ac["id"], ac["type"], ac["lat"], ac["lon"], ac["hdg"], ac["alt_ft"], ac["cas_kt"]))
    for fix in ac["route"]:
        bs.stack.stack("ADDWPT {},{},{},{}".format(
            ac["id"], fix, ac["alt_ft"], ac["cas_kt"]))
    # VNAV ON de ba co swlnav/swvnav/swvnavspd deu True TRUOC khi phat lenh.
    bs.stack.stack("VNAV {} ON".format(ac["id"]))

for _ in range(40):
    bs.sim.step()

t0 = float(bs.sim.simt)
pending = sorted([(float(t), c) for t, c in CFG["commands"]], key=lambda x: x[0])
mau = {}
next_sample = 0.0
while bs.sim.simt - t0 < CFG["t_end"]:
    bs.sim.step()
    t = float(bs.sim.simt) - t0
    while pending and t >= pending[0][0]:
        bs.stack.stack(pending.pop(0)[1])
    if t >= next_sample:
        next_sample += CFG["dt"]
        for i, acid in enumerate(bs.traf.id):
            rte = bs.traf.ap.route[i]
            mau.setdefault(acid, []).append({
                "t": round(t, 3),
                "alt_ft": round(float(bs.traf.alt[i]) * FT, 2),
                "selalt_ft": round(float(bs.traf.selalt[i]) * FT, 2),
                "vs_fpm": round(float(bs.traf.vs[i]) * FPM, 1),
                "selvs_fpm": round(float(bs.traf.selvs[i]) * FPM, 1),
                "cas_kt": round(float(bs.traf.cas[i]) * KT, 3),
                "selspd_kt": round(float(bs.traf.selspd[i]) * KT, 3),
                "hdg": round(float(bs.traf.hdg[i]), 4),
                "lnav": bool(bs.traf.swlnav[i]),
                "vnav": bool(bs.traf.swvnav[i]),
                "vnavspd": bool(bs.traf.swvnavspd[i]),
                "iactwp": int(rte.iactwp),
                "wpname": list(rte.wpname),
                "wpalt_ft": [round(float(x) * FT, 1) for x in rte.wpalt],
                "wpspd_kt": [round(float(x) * KT, 1) for x in rte.wpspd],
                "wpstack": [list(s) for s in rte.wpstack],
            })

json.dump({"track": mau, "alive": list(bs.traf.id)}, open(os.environ["TRACK_OUT"], "w"))
'''

#: Do RIENG: lenh HOLD dong bang mo phong nen phai chan cung so buoc step.
_HOLD_TEMPLATE = r'''
import json, os, sys
sys.path.insert(0, os.environ["FTS_DIR"])
import bluesky as bs
bs.init(mode="sim", detached=True)

bs.stack.stack("CRE HOLD01,A320,16.0,106.0,90,30000,280")
bs.stack.stack("ADDWPT HOLD01,VILAO,30000,280")
bs.stack.stack("ADDWPT HOLD01,XONUS,30000,280")
bs.stack.stack("VNAV HOLD01 ON")
for _ in range(40):
    bs.sim.step()

out = {}
t = float(bs.sim.simt)
bs.stack.stack("HOLD HOLD01 VILAO LEFT")
for _ in range(200):
    bs.sim.step()
out["with_args"] = {"state": int(bs.sim.state), "simt_before": t,
                    "simt_after": float(bs.sim.simt)}

bs.stack.stack("OP")
for _ in range(10):
    bs.sim.step()
t = float(bs.sim.simt)
bs.stack.stack("HOLD")
for _ in range(200):
    bs.sim.step()
out["bare"] = {"state": int(bs.sim.state), "simt_before": t,
               "simt_after": float(bs.sim.simt)}
out["OP"] = int(bs.OP)
out["HOLD"] = int(bs.HOLD)
json.dump(out, open(os.environ["TRACK_OUT"], "w"))
'''


def _run_engine(script: str, filename: str, cfg: dict | None = None) -> dict:
    path = os.path.join(tempfile.gettempdir(), filename)
    if os.environ.get("NLU_HEADLESS_REUSE") == "1" and os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    env = {
        **os.environ,
        "FTS_DIR": FTS_DIR,
        "TRACK_OUT": path,
        "SIM_CFG": json.dumps(cfg or {}),
        "PYTHONUTF8": "1",
        "PYTHONIOENCODING": "utf-8",
    }
    proc = subprocess.run(
        [sys.executable, "-c", script],
        cwd=FTS_DIR,
        env=env,
        capture_output=True,
        text=True,
        timeout=2400,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0 or not os.path.exists(path):
        pytest.fail(
            f"Chạy engine headless thất bại:\n{proc.stdout[-2000:]}\n{proc.stderr[-2000:]}"
        )
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _aircraft(callsign: str, actype: str, where: str, n: int) -> dict:
    if where == "near":
        lat, lon, hdg, route = NEAR_LAT, NEAR_LON, NEAR_HDG, list(RTE_NEAR)
    else:
        lat, lon, hdg, route = 12.0 + n * 0.30, 104.0, 90, list(RTE_FAR)
    return {
        "id": callsign,
        "type": actype,
        "lat": lat,
        "lon": lon,
        "hdg": hdg,
        "alt_ft": FL_CRUISE * 100,
        "cas_kt": CAS_CRUISE,
        "route": route,
    }


@pytest.fixture(scope="session")
def sim(nlu_output) -> dict:
    """Chạy engine một lần, trả về vết bay đã lấy mẫu."""
    aircraft: list[dict] = []
    commands: list[tuple[float, str]] = []
    for n, (callsign, actype, _say, kind) in enumerate(CASES):
        where = "near" if kind in NEAR_KINDS else "far"
        aircraft.append(_aircraft(callsign, actype, where, n))
        for cmd in nlu_output[callsign]["commands"]:
            if cmd is None:
                continue  # lệnh chỉ GHI NHẬN: không có gì để gửi
            commands.append((T_CMD, cmd))
        if kind == "vs":
            # Lệnh VS chỉ có tác dụng khi tàu bay ĐANG lên/xuống, nên phải tạo
            # đúng trạng thái đó trước — bằng một huấn lệnh mực bay do chính lớp
            # NLU sinh ra chứ không phải chuỗi gõ tay.
            commands.insert(0, (T_CMD - 10.0, f"ALT {callsign} FL240"))
            commands[-1] = (T_CMD2, commands[-1][1])
    for n, (callsign, actype, where, schedule) in enumerate(REJECTED):
        aircraft.append(_aircraft(callsign, actype, where, 20 + n))
        commands.extend(schedule)

    cfg = {
        "aircraft": aircraft,
        "commands": [[t, c] for t, c in commands],
        "t_end": T_END,
        "dt": DT_MAU,
    }
    return _run_engine(_SIM_TEMPLATE, "webfts_nlu_headless_ext.json", cfg)


@pytest.fixture(scope="session")
def hold_probe() -> dict:
    return _run_engine(_HOLD_TEMPLATE, "webfts_nlu_headless_hold.json")


# ---------------------------------------------------------------------------
# Tiện ích đo
# ---------------------------------------------------------------------------


def samples(sim: dict, acid: str) -> list[dict]:
    rows = sim["track"].get(acid)
    assert rows, f"Không có vết bay cho {acid}"
    return rows


def at(rows: list[dict], t: float) -> dict:
    return min(rows, key=lambda r: abs(r["t"] - t))


def window(rows: list[dict], t_from: float, t_to: float) -> list[dict]:
    return [r for r in rows if t_from <= r["t"] <= t_to]


def before(rows: list[dict], t: float) -> dict:
    earlier = [r for r in rows if r["t"] < t - DT_MAU]
    assert earlier, f"Không có mẫu nào trước t={t}"
    return earlier[-1]


def pass_time(rows: list[dict]) -> float:
    """Thời điểm điểm hoạt động đổi = thời điểm tàu bay qua lộ điểm."""
    first = rows[0]["iactwp"]
    switched = next((r for r in rows if r["iactwp"] != first), None)
    assert switched is not None, "Tàu bay chưa qua lộ điểm nào trong cửa sổ đo"
    return switched["t"]


def ang_diff(a: float, b: float) -> float:
    return (a - b + 180.0) % 360.0 - 180.0


