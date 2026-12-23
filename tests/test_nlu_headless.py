"""Kiểm chứng lớp NLU bằng cách CHẠY THẬT engine Vatm-Engine headless.

`tests/test_nlu.py` chỉ chứng minh lớp NLU tự nhất quán: câu vào → chuỗi lệnh
ra. Tệp này bịt khoảng trống còn lại: **chuỗi lệnh đó có thực sự làm tàu bay
đúng như câu readback đã hứa với kiểm soát viên hay không.**

Quy trình: lấy chính `NluPipeline` sinh lệnh (không gõ tay chuỗi lệnh) → nạp
đúng những chuỗi ấy vào engine headless → lấy mẫu vết bay 0,25 s → đo lại từ
vết, so với TRỊ SỐ ĐÃ READBACK.

Vì sao là pytest chứ không phải script riêng: một lần `bs.init()` + 300 s mô
phỏng cho 16 tàu bay chỉ mất ~7 s (đo thật), nên không cần tách ra script. Chỉ
cần chạy engine MỘT lần: fixture phạm vi "session" chạy đúng một lượt rồi 41 hàm
test đọc chung một vết — vẫn báo cáo đạt/không đạt theo từng ca như test thường.
Dù vậy cả tệp vẫn mang nhãn `headless` để tách được khỏi phần test thuần logic
(phụ thuộc engine + navdb, không chạy được trên máy không có `FTS Server/`):

    python -m pytest tests/test_nlu_headless.py -q     # chạy (mặc định)
    python -m pytest -q -m "not headless"              # bỏ qua khi làm việc khác
    NLU_HEADLESS_REUSE=1 python -m pytest tests/test_nlu_headless.py -q   # dùng lại vết đã lưu

BẪY ĐO LƯỜNG đã vấp phải khi dựng tệp này (ghi lại để không lặp):
 1. **"Không đổi" bị đọc nhầm thành "thành công".** Lần đo đầu, `ALT x FL9`
    cho `selalt = 9000 ft` và tưởng là chạy đúng — thật ra lệnh ĐÃ BỊ TỪ CHỐI
    và 9000 ft là giá trị còn sót từ lệnh `FL090` ngay trước đó. Mọi phép đo
    "lệnh có hiệu lực không" đều phải đặt trạng thái về một giá trị KHÁC trước,
    rồi mới phát lệnh cần kiểm.
 2. **Đo quá sớm.** Đo tốc độ sau 20 s cho 266 kt và tưởng tàu đang giảm dần
    về trị số đã phát; chạy đủ 720 s mới thấy nó dừng hẳn ở 231,4 kt và không
    bao giờ xuống nữa. Dung sai chỉ có nghĩa sau khi đã ỔN ĐỊNH.
 3. Lấy mẫu 0,25 s (quy ước của dự án) để mốc thời gian và chiều quay đọc được
    chính xác.

DUNG SAI — chọn theo SỐ ĐO, không áp đặt:
 - hướng  ±1,0°  (sai số dư đo được: 0,000° cho cả ba loại sau 300 s)
 - độ cao ±50 ft (sai số dư đo được: 0,00 ft)
 - tốc độ ±2 kt  (sai số dư đo được: 0,000 kt khi trị số nằm trong khả năng)
Dung sai đặt rộng hơn sai số dư một bậc để chịu được nhiễu lấy mẫu, nhưng vẫn
chặt hơn nhiều so với mọi sai lệch đáng kể về khai thác.
"""

from __future__ import annotations

import json
import math
import os
import subprocess
import sys
import tempfile

import pytest

from WebATM.nlu import AirwayNavigationData, NluPipeline, Status, TrafficSnapshot

pytestmark = pytest.mark.headless

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_FTS = os.path.join(_REPO, "FTS Server")

pytest.importorskip("numpy")
if not os.path.isdir(os.path.join(_FTS, "bluesky")):
    pytest.skip("Không tìm thấy engine Vatm-Engine", allow_module_level=True)

FT = 3.280839895
KT = 1.0 / 0.514444
DT_MAU = 0.25
T_CMD = 20.0
T_END = 300.0
FL_CRUISE = 300
CAS_CRUISE = 280

#: Đường bay dùng cho ca DCT: điểm THẬT, có cả trong dữ liệu đường bay của dự
#: án (nên `AirwayNavigationData` chấp nhận) lẫn trong navdb của engine (nên
#: `ADDWPT` giải được toạ độ).
RTE = ["VILAO", "XONUS", "ITBAM", "BUNTA"]
DCT_TARGET = "ITBAM"

TOL_HDG_DEG = 1.0
TOL_ALT_FT = 50.0
TOL_SPD_KT = 2.0


# ---------------------------------------------------------------------------
# Bảng ca: câu người gõ -> hành vi phải quan sát được
# ---------------------------------------------------------------------------

# (callsign, loại tàu bay, câu gõ vào, nhóm, trị số đích)
CASES: list[tuple[str, str, str, str, float]] = [
    # --- HDG: quay sang 234. Tàu bay sinh ra ở hướng 090 nhưng LNAV kéo về
    #     LAVAN nên tới lúc phát lệnh (t=20 s) vệt bay thực đo được là 065°;
    #     phía ngắn hơn sang 234 vẫn là PHẢI (+169,6° đo được). ---
    ("VJC101", "A320", "VJC101 turn left heading 234", "hdg", 234),
    ("HVN102", "A359", "HVN102 rẽ trái hướng 234", "hdg", 234),
    ("QTR103", "B77W", "QTR103 fly heading 234", "hdg", 234),
    # --- ALT: hạ từ FL300 xuống FL280 ---
    ("VJC201", "A320", "VJC201 descend flight level 280", "alt", 28000),
    ("HVN202", "A359", "HVN202 hạ xuống mực bay 280", "alt", 28000),
    ("QTR203", "B77W", "QTR203 descend flight level 280", "alt", 28000),
    # --- SPD: giảm từ 280 kt. B77W dùng 260 kt vì 210 kt KHÔNG đạt được ở
    #     FL300 (xem test_spd_below_engine_vmin_is_silently_unreachable). ---
    ("VJC301", "A320", "VJC301 reduce speed 210 knots", "spd", 210),
    ("HVN302", "A359", "HVN302 giảm tốc độ 210 hải lý trên giờ", "spd", 210),
    ("QTR303", "B77W", "QTR303 reduce speed 260 knots", "spd", 260),
    # --- DCT: bỏ qua XONUS, bay thẳng ITBAM ---
    ("VJC401", "A320", "VJC401 direct ITBAM", "dct", 0),
    ("HVN402", "A359", "HVN402 bay thẳng ITBAM", "dct", 0),
    ("QTR403", "B77W", "QTR403 proceed direct ITBAM", "dct", 0),
]

#: Lệnh bị lớp kiểm chứng TỪ CHỐI, cố tình bắn thẳng vào engine để đo hậu quả
#: thật. Đây là bằng chứng lớp kiểm chứng có giá trị, không phải phòng thủ thừa.
#: (callsign, loại, lệnh thô, ghi chú)
REJECTED: list[tuple[str, str, str]] = [
    ("BAD01", "A320", "DCT BAD01 LAVAN"),  # điểm không nằm trong đường bay
    ("BAD02", "B77W", "SPD BAD02 30"),  # dưới Vstall công bố
    ("BAD03", "A320", "ALT BAD03 FL5"),  # chuỗi FL không được đệm 3 chữ số
    ("BAD04", "A320", "HDG BAD04 400"),  # hướng ngoài dải 0-360
]


def _dct_aircraft() -> list[str]:
    return [c[0] for c in CASES if c[3] == "dct"]


def _initial_heading(callsign: str) -> int:
    # Tàu bay ca DCT bay hướng bắc để cú rẽ sang ITBAM (gần chính đông) đo được rõ.
    return 0 if callsign in _dct_aircraft() else 90


# ---------------------------------------------------------------------------
# Lớp NLU sinh lệnh (không gõ tay chuỗi lệnh nào)
# ---------------------------------------------------------------------------


def _snapshot() -> TrafficSnapshot:
    """Ảnh chụp phiên khớp với kịch bản sắp dựng (ACDATA dùng đơn vị SI)."""
    ids = [c[0] for c in CASES]
    return TrafficSnapshot.from_traffic_data(
        {
            "id": ids,
            "actype": [c[1] for c in CASES],
            "alt": [FL_CRUISE * 100 / FT] * len(ids),
            "tas": [CAS_CRUISE / KT] * len(ids),
            # Vệt bay khớp với hướng ban đầu của kịch bản — lớp kiểm chứng cần
            # nó để nói được tàu bay sẽ quay về phía nào.
            "trk": [float(_initial_heading(c[0])) for c in CASES],
        },
        {acid: {"wpname": list(RTE)} for acid in _dct_aircraft()},
    )


@pytest.fixture(scope="session")
def nlu_output() -> dict[str, dict]:
    """Chạy lớp NLU cho từng câu, trả về lệnh + readback theo từng tàu bay."""
    pipe = NluPipeline(
        traffic=_snapshot(), navdata=AirwayNavigationData(), use_llm=False
    )
    out: dict[str, dict] = {}
    for callsign, _actype, sentence, kind, target in CASES:
        outcome = pipe.parse(sentence)
        assert outcome.status is Status.OK, (
            f"{sentence!r} -> {outcome.status.value}: "
            f"{[i.code for i in outcome.issues]}"
        )
        assert len(outcome.commands) == 1
        out[callsign] = {
            "sentence": sentence,
            "kind": kind,
            "target": target,
            "command": outcome.commands[0].engine_command,
            "readback_vi": outcome.readback.vi,
            "readback_en": outcome.readback.en,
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

for ac in CFG["aircraft"]:
    bs.stack.stack("CRE {},{},{},{},{},{},{}".format(
        ac["id"], ac["type"], ac["lat"], ac["lon"], ac["hdg"], ac["alt_ft"], ac["cas_kt"]))
    for fix in ac["route"]:
        bs.stack.stack("ADDWPT {},{},{},{}".format(
            ac["id"], fix, ac["alt_ft"], ac["cas_kt"]))
    if ac["route"]:
        # VNAV ON de ba co swlnav/swvnav/swvnavspd deu True TRUOC khi phat lenh;
        # neu khong thi khong the chung minh lenh LAM TAT chung.
        bs.stack.stack("VNAV {} ON".format(ac["id"]))

for _ in range(40):
    bs.sim.step()

t0 = float(bs.sim.simt)
mau = {}
issued = False
next_sample = 0.0
while bs.sim.simt - t0 < CFG["t_end"]:
    bs.sim.step()
    t = float(bs.sim.simt) - t0
    if not issued and t >= CFG["t_cmd"]:
        issued = True
        for cmd in CFG["commands"]:
            bs.stack.stack(cmd)
    if t >= next_sample:
        next_sample += CFG["dt"]
        for i, acid in enumerate(bs.traf.id):
            rte = bs.traf.ap.route[i]
            wpn = list(rte.wpname)
            mau.setdefault(acid, []).append({
                "t": round(t, 3),
                "lat": round(float(bs.traf.lat[i]), 7),
                "lon": round(float(bs.traf.lon[i]), 7),
                "alt_ft": round(float(bs.traf.alt[i]) * FT, 2),
                "cas_kt": round(float(bs.traf.cas[i]) * KT, 3),
                "gs_kt": round(float(bs.traf.gs[i]) * KT, 3),
                "hdg": round(float(bs.traf.hdg[i]), 4),
                "trk": round(float(bs.traf.trk[i]), 4),
                "selalt_ft": round(float(bs.traf.selalt[i]) * FT, 2),
                "selspd_kt": round(float(bs.traf.selspd[i]) * KT, 3),
                "lnav": bool(bs.traf.swlnav[i]),
                "vnav": bool(bs.traf.swvnav[i]),
                "vnavspd": bool(bs.traf.swvnavspd[i]),
                "iactwp": int(rte.iactwp),
                "wpname": wpn,
                "wplat": [round(float(x), 7) for x in rte.wplat],
                "wplon": [round(float(x), 7) for x in rte.wplon],
            })

# Vmin that cua mo hinh tinh nang, de giai thich chenh lech toc do
vmin = {}
for i, acid in enumerate(bs.traf.id):
    try:
        vmin[acid] = round(float(bs.traf.perf.vmin[i]) * KT, 2)
    except Exception:
        pass

json.dump({"track": mau, "vmin": vmin, "alive": list(bs.traf.id)},
          open(os.environ["TRACK_OUT"], "w"))
'''


@pytest.fixture(scope="session")
def sim(nlu_output) -> dict:
    """Chạy engine một lần, trả về vết bay đã lấy mẫu."""
    track_path = os.path.join(tempfile.gettempdir(), "webfts_nlu_headless.json")
    if os.environ.get("NLU_HEADLESS_REUSE") == "1" and os.path.exists(track_path):
        with open(track_path, encoding="utf-8") as fh:
            return json.load(fh)

    aircraft = []
    for n, (callsign, actype, _s, kind, _t) in enumerate(CASES):
        aircraft.append(
            {
                "id": callsign,
                "type": actype,
                # Tàu bay ca DCT bám đường bay thật; các ca khác dùng đường bay
                # ngắn chỉ để bật được VNAV.
                "lat": round(16.50 - n * 0.10, 4) if kind == "dct" else 12.0 + n * 0.30,
                "lon": 106.00 if kind == "dct" else 104.00,
                "hdg": _initial_heading(callsign),
                "alt_ft": FL_CRUISE * 100,
                "cas_kt": CAS_CRUISE,
                "route": list(RTE) if kind == "dct" else ["LAVAN", "GONLY"],
            }
        )
    commands = [nlu_output[c[0]]["command"] for c in CASES]

    # Tàu bay cho các lệnh BỊ TỪ CHỐI, cùng chạy trong một lượt mô phỏng.
    for n, (callsign, actype, raw) in enumerate(REJECTED):
        aircraft.append(
            {
                "id": callsign,
                "type": actype,
                "lat": 20.0 + n * 0.3,
                "lon": 104.0,
                "hdg": 90,
                # BAD03 ở FL200 để chứng minh "FL5 không hiệu lực" bằng một giá
                # trị KHÁC FL5 (bẫy đo lường số 1 ở đầu tệp).
                "alt_ft": 20000 if callsign == "BAD03" else FL_CRUISE * 100,
                "cas_kt": 250 if callsign == "BAD03" else CAS_CRUISE,
                "route": list(RTE) if callsign == "BAD01" else ["LAVAN", "GONLY"],
            }
        )
        commands.append(raw)
    commands.append("HDG GHOST9 100")  # tàu bay không tồn tại

    cfg = {
        "aircraft": aircraft,
        "commands": commands,
        "t_cmd": T_CMD,
        "t_end": T_END,
        "dt": DT_MAU,
    }
    env = {
        **os.environ,
        "FTS_DIR": _FTS,
        "TRACK_OUT": track_path,
        "SIM_CFG": json.dumps(cfg),
        "PYTHONUTF8": "1",
        "PYTHONIOENCODING": "utf-8",
    }
    proc = subprocess.run(
        [sys.executable, "-c", _SIM_TEMPLATE],
        cwd=_FTS,
        env=env,
        capture_output=True,
        text=True,
        timeout=2400,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0 or not os.path.exists(track_path):
        pytest.fail(f"Chạy engine headless thất bại:\n{proc.stdout[-2000:]}\n{proc.stderr[-2000:]}")
    with open(track_path, encoding="utf-8") as fh:
        return json.load(fh)


# ---------------------------------------------------------------------------
# Tiện ích đo
# ---------------------------------------------------------------------------


def _samples(sim: dict, acid: str) -> list[dict]:
    rows = sim["track"].get(acid)
    assert rows, f"Không có vết bay cho {acid}"
    return rows


def _at(rows: list[dict], t: float) -> dict:
    """Mẫu gần thời điểm t nhất."""
    return min(rows, key=lambda r: abs(r["t"] - t))


def _before_cmd(rows: list[dict]) -> dict:
    """Mẫu cuối cùng TRƯỚC khi phát lệnh."""
    earlier = [r for r in rows if r["t"] < T_CMD - DT_MAU]
    assert earlier, "Không có mẫu nào trước thời điểm phát lệnh"
    return earlier[-1]


def _settled(rows: list[dict]) -> dict:
    return rows[-1]


def _bearing(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    dy = (lat2 - lat1) * 111132.0
    dx = (lon2 - lon1) * 111320.0 * math.cos(math.radians((lat1 + lat2) / 2))
    return math.degrees(math.atan2(dx, dy)) % 360.0


def _dist_nm(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    dy = (lat2 - lat1) * 111132.0
    dx = (lon2 - lon1) * 111320.0 * math.cos(math.radians((lat1 + lat2) / 2))
    return math.hypot(dx, dy) / 1852.0


def _ang_diff(a: float, b: float) -> float:
    return (a - b + 180.0) % 360.0 - 180.0


def _total_rotation(rows: list[dict], t_from: float, t_to: float) -> float:
    """Tổng góc quay CÓ DẤU (dương = sang phải), cộng dồn từng bước 0,25 s.

    Phải cộng dồn chứ không lấy hiệu đầu-cuối: hiệu đầu-cuối không phân biệt
    được quay trái 216° với quay phải 144°.
    """
    span = [r for r in rows if t_from <= r["t"] <= t_to]
    return sum(
        _ang_diff(span[i + 1]["hdg"], span[i]["hdg"]) for i in range(len(span) - 1)
    )


# ===========================================================================
# 1. Ý ĐỊNH -> HÀNH VI THẬT
# ===========================================================================


@pytest.mark.parametrize("callsign", [c[0] for c in CASES if c[3] == "hdg"])
def test_hdg_reaches_the_readback_heading(sim, nlu_output, callsign):
    rows = _samples(sim, callsign)
    target = nlu_output[callsign]["target"]
    got = _settled(rows)["hdg"]
    err = _ang_diff(got, target)
    assert abs(err) <= TOL_HDG_DEG, (
        f"{nlu_output[callsign]['command']!r}: readback hứa hướng {target},"
        f" đo được {got:.3f}° (lệch {err:+.3f}°)"
    )


@pytest.mark.parametrize("callsign", [c[0] for c in CASES if c[3] == "alt"])
def test_alt_reaches_the_readback_level(sim, nlu_output, callsign):
    rows = _samples(sim, callsign)
    target = nlu_output[callsign]["target"]
    before = _before_cmd(rows)["alt_ft"]
    got = _settled(rows)["alt_ft"]
    assert abs(before - target) > TOL_ALT_FT, "Phải xuất phát từ mực bay KHÁC đích"
    assert abs(got - target) <= TOL_ALT_FT, (
        f"{nlu_output[callsign]['command']!r}: readback hứa {target} ft,"
        f" đo được {got:.2f} ft (lệch {got - target:+.2f} ft)"
    )


@pytest.mark.parametrize("callsign", [c[0] for c in CASES if c[3] == "spd"])
def test_spd_reaches_the_readback_speed(sim, nlu_output, callsign):
    rows = _samples(sim, callsign)
    target = nlu_output[callsign]["target"]
    before = _before_cmd(rows)["cas_kt"]
    got = _settled(rows)["cas_kt"]
    assert abs(before - target) > TOL_SPD_KT, "Phải xuất phát từ tốc độ KHÁC đích"
    assert abs(got - target) <= TOL_SPD_KT, (
        f"{nlu_output[callsign]['command']!r}: readback hứa {target} kt,"
        f" đo được {got:.3f} kt (lệch {got - target:+.3f} kt)"
    )


@pytest.mark.parametrize("callsign", _dct_aircraft())
def test_dct_switches_the_active_waypoint(sim, nlu_output, callsign):
    rows = _samples(sim, callsign)
    before = _before_cmd(rows)
    after = _at(rows, T_CMD + 2.0)
    want = before["wpname"].index(DCT_TARGET)
    assert before["iactwp"] != want, "Phải xuất phát từ điểm hoạt động KHÁC đích"
    assert after["iactwp"] == want, (
        f"{nlu_output[callsign]['command']!r}: điểm hoạt động phải chuyển sang"
        f" {DCT_TARGET} (chỉ số {want}), đo được {after['iactwp']}"
    )


@pytest.mark.parametrize("callsign", _dct_aircraft())
def test_dct_actually_flies_toward_the_fix(sim, callsign):
    """Chuyển chỉ số điểm là chưa đủ — phải thấy tàu bay thật sự hướng về đó."""
    rows = _samples(sim, callsign)
    last = _settled(rows)
    k = last["wpname"].index(DCT_TARGET)
    brg = _bearing(last["lat"], last["lon"], last["wplat"][k], last["wplon"][k])
    err = _ang_diff(last["trk"], brg)
    assert abs(err) <= 2.0, (
        f"{callsign}: vệt bay {last['trk']:.2f}° nhưng phương vị tới"
        f" {DCT_TARGET} là {brg:.2f}° (lệch {err:+.2f}°)"
    )


@pytest.mark.parametrize("callsign", _dct_aircraft())
def test_dct_closes_the_distance_to_the_fix(sim, callsign):
    rows = _samples(sim, callsign)
    after_turn = _at(rows, T_CMD + 90.0)
    last = _settled(rows)
    k = last["wpname"].index(DCT_TARGET)
    d1 = _dist_nm(after_turn["lat"], after_turn["lon"], last["wplat"][k], last["wplon"][k])
    d2 = _dist_nm(last["lat"], last["lon"], last["wplat"][k], last["wplon"][k])
    assert d2 < d1, f"{callsign}: khoảng cách tới {DCT_TARGET} không giảm ({d1:.1f} -> {d2:.1f} NM)"


# ===========================================================================
# 2. TÁC DỤNG PHỤ ĐÃ CẢNH BÁO LÀ CÓ THẬT
# ===========================================================================


def test_all_aircraft_start_with_lnav_vnav_vnavspd_on(sim):
    """Nếu ba cờ không bật từ đầu thì không thể chứng minh lệnh LÀM TẮT chúng."""
    for callsign, _t, _s, _k, _v in CASES:
        before = _before_cmd(_samples(sim, callsign))
        assert (before["lnav"], before["vnav"], before["vnavspd"]) == (True, True, True), (
            f"{callsign}: cờ trước lệnh = "
            f"{(before['lnav'], before['vnav'], before['vnavspd'])}"
        )


@pytest.mark.parametrize("callsign", [c[0] for c in CASES if c[3] == "hdg"])
def test_hdg_turns_lnav_off_as_warned(sim, nlu_output, callsign):
    rows = _samples(sim, callsign)
    before, after = _before_cmd(rows), _at(rows, T_CMD + 2.0)
    assert before["lnav"] is True and after["lnav"] is False, (
        f"{callsign}: swlnav {before['lnav']} -> {after['lnav']}"
    )
    # Cảnh báo chỉ nói tắt LNAV, nên hai cờ kia phải KHÔNG đổi.
    assert (after["vnav"], after["vnavspd"]) == (before["vnav"], before["vnavspd"])
    assert any("swlnav" in w for w in nlu_output[callsign]["warnings"])


@pytest.mark.parametrize("callsign", [c[0] for c in CASES if c[3] == "alt"])
def test_alt_turns_vnav_off_as_warned(sim, nlu_output, callsign):
    rows = _samples(sim, callsign)
    before, after = _before_cmd(rows), _at(rows, T_CMD + 2.0)
    assert before["vnav"] is True and after["vnav"] is False, (
        f"{callsign}: swvnav {before['vnav']} -> {after['vnav']}"
    )
    assert (after["lnav"], after["vnavspd"]) == (before["lnav"], before["vnavspd"])
    assert any("swvnav" in w for w in nlu_output[callsign]["warnings"])


@pytest.mark.parametrize("callsign", [c[0] for c in CASES if c[3] == "spd"])
def test_spd_turns_vnavspd_off_as_warned(sim, nlu_output, callsign):
    rows = _samples(sim, callsign)
    before, after = _before_cmd(rows), _at(rows, T_CMD + 2.0)
    assert before["vnavspd"] is True and after["vnavspd"] is False, (
        f"{callsign}: swvnavspd {before['vnavspd']} -> {after['vnavspd']}"
    )
    assert (after["lnav"], after["vnav"]) == (before["lnav"], before["vnav"])
    assert any("swvnavspd" in w for w in nlu_output[callsign]["warnings"])


@pytest.mark.parametrize("callsign", _dct_aircraft())
def test_dct_leaves_all_three_flags_untouched(sim, nlu_output, callsign):
    """Lớp NLU KHÔNG cảnh báo DCT tắt cờ nào — đo để xác nhận im lặng đó là đúng."""
    rows = _samples(sim, callsign)
    before, after = _before_cmd(rows), _at(rows, T_CMD + 2.0)
    assert (after["lnav"], after["vnav"], after["vnavspd"]) == (
        before["lnav"],
        before["vnav"],
        before["vnavspd"],
    )
    assert not any(
        s in w for w in nlu_output[callsign]["warnings"] for s in ("swlnav", "swvnav")
    )


# ===========================================================================
# 3. LỆNH BỊ TỪ CHỐI THÌ ĐÚNG LÀ NGUY HIỂM
# ===========================================================================


def test_rejected_dct_outside_route_silently_does_nothing(sim):
    """Hậu quả thật: engine từ chối ở tầng phân tích tham số, lệnh KHÔNG có hiệu
    lực, tàu bay tiếp tục bay tới điểm cũ — kiểm soát viên tưởng đã cấp huấn
    lệnh mà thực tế không có gì xảy ra."""
    rows = _samples(sim, "BAD01")
    before, after = _before_cmd(rows), _at(rows, T_CMD + 5.0)
    assert after["iactwp"] == before["iactwp"], "Điểm hoạt động lẽ ra không được đổi"
    assert "LAVAN" not in after["wpname"]
    assert "BAD01" in sim["alive"]


def test_rejected_spd_below_vmin_flies_wildly_different_speed(sim):
    """Hậu quả thật: engine NHẬN lệnh (selspd = 30 kt) nhưng mô hình tính năng
    chặn lại, tàu bay ổn định ở Vmin. Readback hứa 30 kt, tàu bay ~231 kt —
    sai lệch âm thầm, không có thông báo lỗi nào."""
    rows = _samples(sim, "BAD02")
    last = _settled(rows)
    assert abs(last["selspd_kt"] - 30.0) < 1.0, "Engine đã nhận trị số 30 kt"
    assert last["cas_kt"] > 200.0, (
        f"Tàu bay phải ổn định ở Vmin chứ không về 30 kt; đo {last['cas_kt']:.2f} kt"
    )
    vmin = sim["vmin"].get("BAD02")
    assert vmin and abs(last["cas_kt"] - vmin) < TOL_SPD_KT, (
        f"cas {last['cas_kt']:.2f} phải bằng perf.vmin {vmin}"
    )


def test_rejected_unpadded_flight_level_has_no_effect(sim):
    """Hậu quả thật: `FL5` (chuỗi FL dưới 4 ký tự) bị txt2alt từ chối, huấn lệnh
    hạ độ cao KHÔNG có hiệu lực. Đây là lý do lớp NLU luôn đệm 3 chữ số."""
    rows = _samples(sim, "BAD03")
    before, after = _before_cmd(rows), _settled(rows)
    assert abs(before["selalt_ft"] - 20000) < TOL_ALT_FT
    assert abs(after["selalt_ft"] - 20000) < TOL_ALT_FT, (
        f"selalt lẽ ra không đổi, đo {after['selalt_ft']:.1f} ft"
    )
    assert abs(after["alt_ft"] - 20000) < TOL_ALT_FT, "Tàu bay lẽ ra không hạ độ cao"


def test_rejected_out_of_range_heading_is_silently_wrapped(sim):
    """Hậu quả thật: engine KHÔNG từ chối hướng 400 — nó quấn thành 040 và tàu
    bay rẽ sang một hướng kiểm soát viên chưa bao giờ phát."""
    rows = _samples(sim, "BAD04")
    last = _settled(rows)
    assert abs(_ang_diff(last["hdg"], 40.0)) <= TOL_HDG_DEG, (
        f"Hướng 400 phải bị quấn thành 040; đo {last['hdg']:.3f}°"
    )
    assert abs(_ang_diff(last["hdg"], 400.0 % 360.0)) <= TOL_HDG_DEG


def test_command_for_nonexistent_aircraft_creates_nothing(sim):
    assert "GHOST9" not in sim["alive"]
    assert "GHOST9" not in sim["track"]


# ===========================================================================
# 4. PHÁT HIỆN: ENGINE KHÁC VỚI ĐIỀU LỚP NLU ĐANG NÓI VỚI NGƯỜI DÙNG
# ===========================================================================


def test_spd_below_engine_vmin_is_silently_unreachable(sim):
    """PHÁT HIỆN 1 — dải BADA KHÔNG phải cam kết đạt được.

    `Vstall(CR)` của BADA là trị số ở mực nước biển. Ở FL300, Vmin thật của mô
    hình tính năng cao hơn hẳn: B77W công bố Vstall 178 kt nhưng Vmin đo được là
    231,4 kt. Nghĩa là một lệnh "reduce speed 210 knots" — mà lớp kiểm chứng coi
    là NẰM TRONG dải — vẫn không đạt được ở FL300.

    Vì vậy `validator.py` nay gắn cảnh báo `spd_min_altitude_dependent` cho mọi
    lệnh SPD, thay vì ngầm hứa trị số trong dải là bay được.
    """
    vmin = sim["vmin"].get("BAD02")
    assert vmin is not None
    assert vmin > 200.0, f"Vmin B77W ở FL300 đo được {vmin} kt"
    # Vstall(CR) công bố của BADA, để đối chiếu
    from WebATM.server.bada_api import get_speed_envelope_kt

    published = get_speed_envelope_kt("B77W")
    assert published["vStallCrKt"] < vmin, (
        f"Vstall công bố {published['vStallCrKt']} kt < Vmin thật {vmin} kt"
        " -> dải BADA là chặn tuyệt đối, không phải trị số đạt được"
    )


@pytest.mark.parametrize("callsign", [c[0] for c in CASES if c[3] == "hdg"])
def test_engine_ignores_the_commanded_turn_direction(sim, nlu_output, callsign):
    """PHÁT HIỆN 2 — "rẽ trái" trong readback KHÔNG tới được engine.

    Lệnh `HDG` của engine chỉ nhận một trị số hướng, không có tham số chiều quay
    (xem `autopilot.py::selhdgcmd`). Tàu bay luôn quay theo phía ngắn hơn. Với
    090 -> 234, phía ngắn hơn là PHẢI (+144°), nên câu readback "rẽ trái hướng
    234" mô tả sai chiều quay thực tế.

    Vì vậy `readback.py`/`validator.py` nay cảnh báo `hdg_turn_direction_ignored`
    khi câu huấn lệnh có nêu chiều quay.
    """
    rows = _samples(sim, callsign)
    rotation = _total_rotation(rows, T_CMD, T_END)
    assert rotation > 100.0, (
        f"{callsign}: tàu bay quay {rotation:+.1f}° (dương = phải)."
        " Phía ngắn hơn từ 090 sang 234 là phải, engine đã đi phía đó."
    )
    said_left = "rẽ trái" in nlu_output[callsign]["readback_vi"] or (
        "turn left" in nlu_output[callsign]["readback_en"]
    )
    if said_left:
        assert any(
            "chiều quay" in w.lower() for w in nlu_output[callsign]["warnings"]
        ), "Readback nêu chiều quay thì phải kèm cảnh báo engine bỏ qua chiều đó"
        # Cảnh báo phải nói đúng phía tàu bay sẽ quay, không chỉ nói chung chung.
        assert any(
            "PHẢI" in w for w in nlu_output[callsign]["warnings"]
        ), "Cảnh báo phải nêu rõ tàu bay sẽ quay sang PHẢI, ngược chiều đã đọc lại"


def test_every_command_fed_to_the_engine_came_from_the_nlu(nlu_output):
    """Chốt lại: không chuỗi lệnh nào trong phần chứng minh ở mục 1-2 được gõ tay."""
    for callsign, _t, _s, _k, _v in CASES:
        command = nlu_output[callsign]["command"]
        assert command.split(" ", 1)[0] in {"HDG", "ALT", "SPD", "DCT"}
        assert command.split(" ")[1] == callsign
