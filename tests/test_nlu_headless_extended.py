"""Kiểm chứng NHÓM HUẤN LỆNH MỞ RỘNG bằng cách CHẠY THẬT engine headless.

Bổ sung cho `tests/test_nlu_headless.py` (bốn lệnh gốc). Ở đây là năm nhóm thêm
vào sau: tốc độ lên/xuống kèm mực bay, tốc độ lên/xuống đứng một mình, huấn lệnh
điều kiện "sau khi qua X", nhiều mệnh đề trong một câu, và hai nhóm engine KHÔNG
hỗ trợ (vòng chờ, chuyển tần số).

Quy trình giống hệt tệp gốc: lấy chính `NluPipeline` sinh lệnh (không gõ tay
chuỗi lệnh nào) → nạp đúng những chuỗi ấy vào engine headless → lấy mẫu vết bay
0,25 s → đo lại từ vết, so với TRỊ SỐ ĐÃ READBACK. Cờ `swlnav`/`swvnav`/
`swvnavspd` được chụp ở cả hai phía mỗi lệnh.

Phần hạ tầng (bảng ca, kịch bản chạy engine, hàm đo) nằm ở
`tests/nlu_headless_harness.py` — tách ra để mỗi tệp dưới trần 500 dòng của dự
án. Nhóm lệnh này cần một kịch bản khác hẳn tệp gốc: tàu bay phải THỰC SỰ bay
qua một lộ điểm thì huấn lệnh điều kiện mới kích hoạt được.

    python -m pytest tests/test_nlu_headless_extended.py -q
    python -m pytest -q -m "not headless"     # bỏ qua khi làm việc khác
    NLU_HEADLESS_REUSE=1 python -m pytest tests/test_nlu_headless_extended.py -q

DUNG SAI — chọn theo SỐ ĐO, không áp đặt:
 - hướng  ±1,0°        - độ cao ±50 ft        - tốc độ ±2 kt
 - tốc độ lên/xuống ±150 ft/phút (sai số dư đo được dưới 60 ft/phút; mô hình
   tính năng điều chỉnh lực đẩy liên tục nên dung sai này rộng hơn các dung sai
   khác một bậc)

BẪY ĐO LƯỜNG riêng của nhóm này:
 1. **Lệnh `HOLD` ĐÓNG BĂNG mô phỏng**, nên không thể chạy chung một lượt với
    các ca khác — nó được đo trong một tiến trình riêng, có chặn cứng số bước.
    Vòng lặp `while simt < t_end: step()` sẽ treo vĩnh viễn nếu dính phải nó.
 2. **Tốc độ lên/xuống tăng dần 300 ft/phút mỗi giây** (`need_az` trong
    `traffic.py`), nên mọi phép đo tốc độ lên/xuống đều lấy ở cửa sổ CÁCH thời
    điểm phát lệnh ít nhất 15 s. Đo ngay sau khi phát sẽ thấy trị số giữa chừng
    rồi kết luận nhầm là lệnh sai.
 3. **Huấn lệnh điều kiện phải đo quanh thời điểm QUA ĐIỂM**, không phải quanh
    thời điểm phát lệnh. Hai mốc này cách nhau 81 s trong kịch bản này; đo nhầm
    mốc thì mọi tác dụng phụ trông như "không xảy ra".
"""

from __future__ import annotations

import pytest

from tests.nlu_headless_harness import (
    CAS_CRUISE,
    CASES,
    COND_FIX,
    DT_MAU,
    FL_CRUISE,
    NEAR_KINDS,
    T_CMD,
    T_CMD2,
    TOL_ALT_FT,
    TOL_HDG_DEG,
    TOL_SPD_KT,
    TOL_VS_FPM,
    ang_diff,
    at,
    before,
    hold_probe,
    ids,
    nlu_output,
    pass_time,
    samples,
    sim,
    window,
)

pytestmark = pytest.mark.headless

# Giữ tên fixture trong không gian tên của mô-đun để pytest nhìn thấy.
__all__ = ["hold_probe", "nlu_output", "sim"]


# ===========================================================================
# 1. Ý ĐỊNH -> HÀNH VI THẬT
# ===========================================================================


def test_multi_clause_sentence_yields_two_commands(nlu_output):
    out = nlu_output["HVN501"]
    assert out["commands"] == ["ALT HVN501 FL280", "SPD HVN501 250"], out["commands"]
    assert "flight level two eight zero" in out["readback"]
    assert "250 knots" in out["readback"]


def test_multi_clause_both_clauses_take_effect(sim, nlu_output):
    """Hai mệnh đề trong một câu phải cùng có hiệu lực, không cái nào nuốt cái nào."""
    rows = samples(sim, "HVN501")
    first, last = before(rows, T_CMD), rows[-1]
    assert abs(first["alt_ft"] - 28000) > TOL_ALT_FT
    assert abs(first["cas_kt"] - 250) > TOL_SPD_KT
    assert abs(last["alt_ft"] - 28000) <= TOL_ALT_FT, (
        f"mệnh đề độ cao: đo {last['alt_ft']:.1f} ft"
    )
    assert abs(last["cas_kt"] - 250) <= TOL_SPD_KT, (
        f"mệnh đề tốc độ: đo {last['cas_kt']:.2f} kt"
    )


def test_altitude_with_rate_is_one_command(nlu_output):
    """Mực bay + tốc độ xuống phải gộp thành MỘT lệnh, dấu âm theo chiều xuống."""
    assert nlu_output["VJC502"]["commands"] == ["ALT VJC502 FL280 -1500"]


def test_altitude_with_rate_flies_the_commanded_rate(sim, nlu_output):
    rows = samples(sim, "VJC502")
    # Cửa sổ cách lệnh 15 s để bỏ qua đoạn tăng dần 300 ft/phút mỗi giây.
    span = window(rows, T_CMD + 15.0, T_CMD + 60.0)
    assert span, "Không có mẫu trong cửa sổ đo"
    worst = max(abs(r["vs_fpm"] + 1500.0) for r in span)
    assert worst <= TOL_VS_FPM, (
        f"{nlu_output['VJC502']['commands'][0]!r}: readback hứa 1500 ft/phút,"
        f" lệch nhiều nhất {worst:.1f} ft/phút trong cửa sổ đo"
    )
    assert abs(rows[-1]["alt_ft"] - 28000) <= TOL_ALT_FT


def test_bare_vertical_speed_changes_the_rate(sim, nlu_output):
    """`VS` đứng một mình CHỈ được phép khi tàu bay đang lên/xuống — đo hiệu lực."""
    assert nlu_output["VJC503"]["commands"] == ["VS VJC503 -3000"]
    rows = samples(sim, "VJC503")
    first = before(rows, T_CMD2)
    span = window(rows, T_CMD2 + 15.0, T_CMD2 + 40.0)
    assert span
    assert abs(first["vs_fpm"]) < 2000.0, (
        f"Phải xuất phát từ tốc độ xuống KHÁC đích: đo {first['vs_fpm']:.0f} ft/phút"
    )
    worst = max(abs(r["vs_fpm"] + 3000.0) for r in span)
    assert worst <= TOL_VS_FPM, (
        f"readback hứa 3000 ft/phút, lệch nhiều nhất {worst:.1f} ft/phút"
    )


@pytest.mark.parametrize("callsign", ids(*NEAR_KINDS))
def test_conditional_command_is_wrapped_with_callsign(nlu_output, callsign):
    """Lệnh lồng BẮT BUỘC mang số hiệu tàu bay (bẫy số 2 của nhóm điều kiện)."""
    commands = nlu_output[callsign]["commands"]
    assert len(commands) == 1
    head, _, nested = commands[0].partition(" DO ")
    assert head == f"AT {callsign} {COND_FIX}", head
    assert nested.split(" ")[1] == callsign, nested
    assert "/" not in commands[0], "Không bao giờ được sinh dạng kết hợp alt/spd"


def test_conditional_altitude_fires_only_after_the_fix(sim, nlu_output):
    rows = samples(sim, "QTR504")
    t_pass = pass_time(rows)
    assert abs(at(rows, t_pass - 2.0)["selalt_ft"] - FL_CRUISE * 100) <= TOL_ALT_FT, (
        "Trước khi qua điểm, mực bay ấn định phải CHƯA đổi"
    )
    assert abs(at(rows, t_pass + 1.0)["selalt_ft"] - 24000) <= TOL_ALT_FT, (
        f"Sau khi qua {COND_FIX}, mực bay ấn định phải là 24000 ft"
    )
    assert rows[-1]["alt_ft"] < FL_CRUISE * 100 - 200, "Tàu bay phải thực sự hạ độ cao"


def test_conditional_speed_fires_only_after_the_fix(sim, nlu_output):
    rows = samples(sim, "HVN505")
    t_pass = pass_time(rows)
    assert abs(at(rows, t_pass - 2.0)["selspd_kt"] - CAS_CRUISE) <= TOL_SPD_KT
    assert abs(at(rows, t_pass + 1.0)["selspd_kt"] - 250) <= TOL_SPD_KT


def test_conditional_heading_fires_only_after_the_fix(sim, nlu_output):
    rows = samples(sim, "VJC506")
    t_pass = pass_time(rows)
    assert abs(ang_diff(at(rows, t_pass - 2.0)["hdg"], 270.0)) > 10.0
    assert abs(ang_diff(rows[-1]["hdg"], 270.0)) <= TOL_HDG_DEG, (
        f"Sau khi qua {COND_FIX} phải bắt hướng 270; đo {rows[-1]['hdg']:.2f}°"
    )


def test_frequency_change_sends_nothing_to_the_engine(nlu_output):
    """Chuyển tần số: hợp lệ, có readback, nhưng KHÔNG có chuỗi lệnh nào."""
    out = nlu_output["HVN507"]
    assert out["commands"] == [None]
    assert out["advisory"] == [True]
    assert "one two five decimal five" in out["readback"]
    assert any("206" in w for w in out["warnings"]), (
        "Cảnh báo phải nêu rõ engine không có lệnh nào về tần số"
    )


def test_no_engine_command_mentions_frequency(nlu_output):
    for out in nlu_output.values():
        for cmd in out["commands"]:
            if cmd is not None:
                assert "125" not in cmd and "COM" not in cmd.split(" ")[0]


# ===========================================================================
# 2. TÁC DỤNG PHỤ ĐÃ CẢNH BÁO LÀ CÓ THẬT
# ===========================================================================


def test_all_aircraft_start_with_lnav_vnav_vnavspd_on(sim):
    for callsign, _t, _s, kind in CASES:
        # Ca VS nhận một huấn lệnh mực bay sớm hơn 10 s để tạo trạng thái đang
        # hạ độ cao, nên mốc "trước lệnh" của nó cũng phải lùi theo.
        t_ref = T_CMD - 10.0 if kind == "vs" else T_CMD
        first = before(samples(sim, callsign), t_ref)
        assert (first["lnav"], first["vnav"], first["vnavspd"]) == (
            True,
            True,
            True,
        ), f"{callsign}: cờ trước lệnh = {first}"


def test_bare_vertical_speed_turns_vnav_off_as_warned(sim, nlu_output):
    rows = samples(sim, "VJC503")
    after = at(rows, T_CMD2 + 2.0)
    assert after["vnav"] is False
    # Cảnh báo chỉ nói tắt VNAV, nên hai cờ kia phải KHÔNG đổi.
    assert (after["lnav"], after["vnavspd"]) == (True, True)
    assert any("swvnav" in w for w in nlu_output["VJC503"]["warnings"])


def test_conditional_side_effects_are_deferred_to_the_fix(sim, nlu_output):
    """Tác dụng phụ xảy ra MUỘN, đúng lúc qua điểm — không phải lúc phát lệnh."""
    for callsign, flag in (("QTR504", "vnav"), ("HVN505", "vnavspd"), ("VJC506", "lnav")):
        rows = samples(sim, callsign)
        t_pass = pass_time(rows)
        assert at(rows, T_CMD + 2.0)[flag] is True, (
            f"{callsign}: {flag} không được đổi ngay lúc phát huấn lệnh điều kiện"
        )
        assert at(rows, t_pass + 1.0)[flag] is False, (
            f"{callsign}: {flag} phải tắt đúng lúc qua {COND_FIX} (t={t_pass:.1f}s)"
        )
        assert t_pass - T_CMD > 30.0, "Phải đo được một độ trễ thật sự đáng kể"
        assert any("qua" in w.lower() for w in nlu_output[callsign]["warnings"])


def test_conditional_command_reenables_lnav_as_warned(sim, nlu_output):
    """PHÁT HIỆN — `AT` đặt swlnav = True ngay khi phát.

    `route.at()` kết thúc bằng `Route.direct()`, mà hàm đó đặt `swlnav = True`
    (`route.py` dòng 1134). Tàu bay đang bay vector sẽ BỎ vector và quay lại bám
    đường bay ngay lập tức — tác dụng phụ không ai yêu cầu.
    """
    rows = samples(sim, "BAD17")
    before = at(rows, T_CMD + 3.0)
    after = at(rows, T_CMD + 7.0)
    assert before["lnav"] is False, "Phải xuất phát từ trạng thái đang bay vector"
    assert after["lnav"] is True, (
        "Huấn lệnh điều kiện phải bật lại swlnav (đo trong vòng 0,5 s)"
    )
    assert any(
        "swlnav = True" in w for w in nlu_output["QTR504"]["warnings"]
    ), "Readback phải cảnh báo đúng tác dụng phụ này"


# ===========================================================================
# 3. LỆNH BỊ TỪ CHỐI THÌ ĐÚNG LÀ NGUY HIỂM
# ===========================================================================


def test_rejected_bare_vs_without_target_does_absolutely_nothing(sim):
    """Hậu quả thật: engine nhận trị số (selvs = 1500) nhưng độ cao ĐỨNG YÊN."""
    rows = samples(sim, "BAD11")
    last = rows[-1]
    assert abs(last["selvs_fpm"] - 1500.0) < 1.0, "Engine đã nhận trị số 1500 ft/phút"
    assert abs(last["alt_ft"] - FL_CRUISE * 100) <= TOL_ALT_FT, (
        f"Độ cao lẽ ra không đổi; đo {last['alt_ft']:.1f} ft"
    )
    assert abs(last["vs_fpm"]) < 1.0, (
        f"Tốc độ lên/xuống thật phải bằng 0; đo {last['vs_fpm']:.1f} ft/phút"
    )


def test_rejected_vs_sign_is_completely_ignored(sim):
    """Hậu quả thật: `VS +3000` và `VS -3000` cho vết bay GIỐNG HỆT nhau."""
    plus = samples(sim, "BAD12")
    minus = samples(sim, "BAD13")
    assert plus[0]["selvs_fpm"] == minus[0]["selvs_fpm"] == 0.0
    after_plus = at(plus, T_CMD2 + 1.0)
    after_minus = at(minus, T_CMD2 + 1.0)
    assert after_plus["selvs_fpm"] > 0 > after_minus["selvs_fpm"], (
        "Engine phải LƯU đúng dấu đã phát (chỉ là không dùng tới)"
    )
    for a, b in zip(plus, minus, strict=True):
        assert abs(a["alt_ft"] - b["alt_ft"]) <= 1.0, (
            f"t={a['t']}: dấu ngược nhau mà độ cao lệch"
            f" {a['alt_ft'] - b['alt_ft']:.2f} ft — lẽ ra phải giống hệt"
        )
    assert min(r["alt_ft"] for r in plus) < FL_CRUISE * 100 - 1000, (
        "Cả hai đều phải HẠ độ cao, theo dấu của chênh lệch độ cao"
    )


def test_rejected_nested_command_without_callsign_fails_silently(sim):
    """Hậu quả thật: chuỗi `ALT FL240` được xếp hàng, tới lúc qua điểm engine
    báo "Aircraft with callsign FL240 not found" và mực bay KHÔNG đổi."""
    rows = samples(sim, "BAD14")
    assert rows[-1]["wpstack"][0] == ["ALT FL240"], "Lệnh đã được xếp hàng"
    t_pass = pass_time(rows)
    assert abs(at(rows, t_pass + 5.0)["selalt_ft"] - FL_CRUISE * 100) <= TOL_ALT_FT, (
        "Mực bay ấn định lẽ ra không đổi"
    )


def test_rejected_combined_alt_spd_writes_speed_into_the_altitude(sim):
    """Hậu quả thật — LỖI ENGINE (`route.py` dòng 740 dùng `wpalt` cho tốc độ).

    `AT x ITBAM FL240/250` ghi 250 kt vào ô ràng buộc ĐỘ CAO: 250 kt = 128,6 m/s
    quy ra bộ là ~422 ft. Tàu bay lao từ FL300 xuống 422 ft. Vì vậy lớp NLU chỉ
    bao giờ dựng dạng `AT … DO <lệnh>`.
    """
    rows = samples(sim, "BAD15")
    itbam = rows[-1]["wpname"].index("ITBAM")
    wpalt = at(rows, T_CMD + 5.0)["wpalt_ft"][itbam]
    assert 300.0 < wpalt < 600.0, (
        f"Ràng buộc độ cao tại ITBAM phải bị ghi đè bằng tốc độ; đo {wpalt:.1f} ft"
    )
    assert rows[-1]["selalt_ft"] < 1000.0, (
        f"Mực bay ấn định bị kéo xuống gần mặt đất; đo {rows[-1]['selalt_ft']:.1f} ft"
    )
    # Đo được: 27331,99 ft tại t = 300 s (mất 2668 ft) và vẫn đang xuống; probe
    # chạy 400 s cho 23687 ft. Ngưỡng đặt ở 1500 ft để không phụ thuộc T_END.
    assert rows[-1]["alt_ft"] < FL_CRUISE * 100 - 1500, "Tàu bay thực sự lao xuống"


def test_rejected_conditional_fix_outside_route_queues_nothing(sim):
    rows = samples(sim, "BAD16")
    for row in rows:
        assert all(not s for s in row["wpstack"]), (
            f"t={row['t']}: lẽ ra không có lệnh nào được xếp hàng, đo {row['wpstack']}"
        )
    assert "LAVAN" not in rows[-1]["wpname"]


def test_hold_command_freezes_the_whole_simulation(hold_probe):
    """PHÁT HIỆN — `HOLD` của engine là lệnh TẠM DỪNG MÔ PHỎNG.

    Đây là lý do vòng chờ bị từ chối thay vì "gần đúng": phát nhầm một lệnh
    `HOLD` là cả buồng tập đóng băng, không phải tàu bay vào vòng chờ.
    """
    bare = hold_probe["bare"]
    assert bare["state"] == hold_probe["HOLD"], "Trạng thái mô phỏng phải thành HOLD"
    assert abs(bare["simt_after"] - bare["simt_before"]) < 1e-6, (
        f"Thời gian mô phỏng phải ĐỨNG YÊN; đo {bare['simt_before']:.2f} ->"
        f" {bare['simt_after']:.2f} sau 200 bước"
    )
    with_args = hold_probe["with_args"]
    assert with_args["state"] == hold_probe["OP"], (
        "Kèm tham số thì lệnh bị từ chối, mô phỏng vẫn chạy"
    )
    assert with_args["simt_after"] > with_args["simt_before"] + 5.0, (
        "…và tàu bay KHÔNG vào vòng chờ nào cả"
    )


def test_every_command_fed_to_the_engine_came_from_the_nlu(nlu_output):
    """Chốt lại: không chuỗi lệnh nào ở mục 1-2 được gõ tay."""
    for callsign, out in nlu_output.items():
        for cmd in out["commands"]:
            if cmd is None:
                continue
            assert cmd.split(" ", 1)[0] in {"HDG", "ALT", "SPD", "DCT", "VS", "AT"}
            assert cmd.split(" ")[1] == callsign
