"""Kiểm thử LOGIC của nhóm huấn lệnh mở rộng (`WebATM/nlu/`).

Bổ sung cho `tests/test_nlu.py` (bốn lệnh gốc). Không cần engine và không gọi
mạng: trạng thái phiên được tiêm bằng `TrafficSnapshot.from_traffic_data`, tầng
2 luôn tắt. Phần chứng minh "lệnh sinh ra có đúng làm tàu bay như readback đã
hứa hay không" nằm ở `tests/test_nlu_headless_extended.py`.

Huấn lệnh chỉ còn **tiếng Anh**; thông báo lỗi và cảnh báo vẫn là tiếng Việt —
các assert dưới đây kiểm đúng sự phân vai đó.
"""

from __future__ import annotations

from typing import Any

import pytest

from WebATM.nlu import (
    ADVISORY_VERBS,
    ALLOWED_ENGINE_HEADS,
    ALLOWED_VERBS,
    FORBIDDEN_COMMANDS,
    Intent,
    NluPipeline,
    StaticNavigationData,
    Status,
    TrafficSnapshot,
    Verb,
)
from WebATM.nlu.lexicon import normalize
from WebATM.nlu.readback import frequency_words

_FPM = 60.0 / 0.3048

#: ACDATA dùng đơn vị SI: alt theo mét, tas theo m/s, vs theo m/s.
#: DSC01 đang hạ 1500 ft/phút, CLB01 đang leo 1200 ft/phút, LVL01 bay bằng.
_ACDATA: dict[str, Any] = {
    "id": ["DSC01", "CLB01", "LVL01", "RTE01"],
    "actype": ["A320", "A320", "A320", "A320"],
    "alt": [10668.0, 7620.0, 10668.0, 10668.0],
    "tas": [230.0, 220.0, 230.0, 230.0],
    "vs": [-1500.0 / _FPM, 1200.0 / _FPM, 0.0, -1500.0 / _FPM],
}

_ROUTES: dict[str, Any] = {"RTE01": {"wpname": ["DOVIN", "NOBID", "VILAO"]}}
_FIXES = ["DOVIN", "NOBID", "VILAO", "LT754"]


@pytest.fixture
def pipeline() -> NluPipeline:
    return NluPipeline(
        traffic=TrafficSnapshot.from_traffic_data(_ACDATA, _ROUTES),
        navdata=StaticNavigationData(_FIXES),
        use_llm=False,
    )


def _commands(outcome) -> list[str | None]:
    return [c.engine_command for c in outcome.commands]


def _codes(outcome) -> set[str]:
    return {i.code for i in outcome.issues}


def _warning_codes(outcome) -> set[str]:
    return {i.code for c in outcome.commands for i in c.warnings}


# ---------------------------------------------------------------------------
# Chuẩn hoá tần số
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("said", "expected"),
    [
        ("contact approach on 125.5", "CONTACT APPROACH ON 125.5"),
        ("contact approach on one two five decimal five", "CONTACT APPROACH ON 125.5"),
        ("contact approach on one two five point five", "CONTACT APPROACH ON 125.5"),
        # Dấu chấm KHÔNG nằm giữa hai chữ số vẫn bị bỏ như cũ.
        ("descend flight level 200.", "DESCEND FLIGHT LEVEL 200"),
    ],
)
def test_decimal_point_survives_normalisation(said, expected):
    assert normalize(said) == expected


@pytest.mark.parametrize(
    ("mhz", "expected"),
    [
        (125.5, "one two five decimal five"),
        (120.0, "one two zero"),
        (118.105, "one one eight decimal one zero five"),
    ],
)
def test_frequency_is_read_digit_by_digit(mhz, expected):
    assert frequency_words(mhz) == expected


# ---------------------------------------------------------------------------
# Tốc độ lên/xuống KÈM mực bay — dạng an toàn
# ---------------------------------------------------------------------------


def test_level_and_rate_become_one_command(pipeline):
    outcome = pipeline.parse(
        "LVL01 descend flight level 200 rate of descent 1500 feet per minute"
    )
    assert outcome.status is Status.OK
    assert _commands(outcome) == ["ALT LVL01 FL200 -1500"]
    assert "rate of descent 1500 feet per minute" in outcome.readback.text


def test_climb_rate_keeps_a_positive_sign(pipeline):
    outcome = pipeline.parse(
        "LVL01 climb flight level 350 rate of climb 1200 feet per minute"
    )
    assert _commands(outcome) == ["ALT LVL01 FL350 1200"]


def test_rate_without_a_direction_word_is_rejected(pipeline):
    """Không nói rõ lên/xuống thì không đặt được dấu — phải từ chối, không đoán."""
    outcome = pipeline.parse("LVL01 flight level 200 at 1500 feet per minute")
    assert outcome.status is not Status.OK
    assert "alt_rate_direction_missing" in _codes(outcome) or outcome.commands == []


def test_absurd_rate_is_rejected(pipeline):
    outcome = pipeline.parse(
        "LVL01 descend flight level 200 rate of descent 90000 feet per minute"
    )
    assert outcome.status is Status.REJECTED
    assert "vs_out_of_range" in _codes(outcome)


def test_contradictory_level_and_rate_direction_is_rejected(pipeline):
    """"climb FL350 rate of descent 1500" là câu tự mâu thuẫn."""
    outcome = pipeline.parse(
        "LVL01 climb flight level 350 rate of descent 1500 feet per minute"
    )
    assert outcome.status is not Status.OK
    assert _commands(outcome) != ["ALT LVL01 FL350 -1500"]


# ---------------------------------------------------------------------------
# Tốc độ lên/xuống ĐỨNG MỘT MÌNH — nhóm bẫy nặng nhất
# ---------------------------------------------------------------------------


def test_bare_rate_is_allowed_when_already_descending(pipeline):
    outcome = pipeline.parse("DSC01 descend at 3000 feet per minute")
    assert outcome.status is Status.OK, _codes(outcome)
    assert _commands(outcome) == ["VS DSC01 -3000"]
    assert outcome.readback.text == "DSC01, descend at 3000 feet per minute."
    assert "vs_disables_vnav" in _warning_codes(outcome)
    assert "vs_keeps_current_target" in _warning_codes(outcome)


def test_bare_rate_on_level_aircraft_is_blocked(pipeline):
    """Bẫy: engine nhận trị số rồi KHÔNG làm gì khi không có mực bay đích."""
    outcome = pipeline.parse("LVL01 descend at 2000 feet per minute")
    assert outcome.status is Status.REJECTED
    assert "vs_no_target_altitude" in _codes(outcome)
    assert _commands(outcome) == [None]
    message = next(i.message for i in outcome.issues if i.code == "vs_no_target_altitude")
    assert "30000,0 ft" in message, "Thông báo phải kèm SỐ ĐO, không nói chung chung"


def test_bare_rate_against_the_current_direction_is_blocked(pipeline):
    """Bẫy: engine bỏ qua DẤU, nên lệnh này chỉ làm tàu bay leo nhanh hơn."""
    outcome = pipeline.parse("CLB01 descend at 2000 feet per minute")
    assert outcome.status is Status.REJECTED
    assert "vs_direction_conflict" in _codes(outcome)
    message = next(
        i.message for i in outcome.issues if i.code == "vs_direction_conflict"
    )
    assert "LEO" in message and "29031,9 ft" in message


def test_bare_rate_without_traffic_data_is_blocked():
    """Không xác minh được thì CHẶN, không cảnh báo rồi gửi đi may rủi."""
    pipe = NluPipeline(
        traffic=TrafficSnapshot.empty(),
        navdata=StaticNavigationData(_FIXES),
        use_llm=False,
    )
    outcome = pipe.parse("DSC01 descend at 2000 feet per minute")
    assert outcome.status is Status.REJECTED
    assert "vs_state_unverified" in _codes(outcome)


def test_expedite_without_a_value_is_ambiguous(pipeline):
    outcome = pipeline.parse("DSC01 expedite descent")
    assert outcome.status is Status.AMBIGUOUS
    assert _codes(outcome) == {"missing_value"}


# ---------------------------------------------------------------------------
# Chuyển tần số — engine không có khái niệm này
# ---------------------------------------------------------------------------


def test_frequency_change_is_acknowledged_without_an_engine_command(pipeline):
    outcome = pipeline.parse("LVL01 contact Ho Chi Minh Control on 125.5")
    assert outcome.status is Status.OK
    assert _commands(outcome) == [None]
    assert outcome.commands[0].advisory is True
    assert outcome.commands[0].ok is True
    assert "one two five decimal five" in outcome.readback.text
    assert "com_no_engine_effect" in _warning_codes(outcome)


def test_frequency_change_says_plainly_that_nothing_happens(pipeline):
    outcome = pipeline.parse("LVL01 contact approach 125.5")
    message = next(
        i.message
        for c in outcome.commands
        for i in c.warnings
        if i.code == "com_no_engine_effect"
    )
    assert "206" in message, "Phải nêu đã rà bao nhiêu lệnh của engine"
    assert "KHÔNG có bất kỳ tác dụng nào" in message


def test_facility_without_a_frequency_is_accepted(pipeline):
    outcome = pipeline.parse("LVL01 contact approach")
    assert outcome.status is Status.OK
    assert outcome.commands[0].intent.params["facility"] == "APPROACH"
    assert outcome.commands[0].intent.params["frequency_mhz"] is None


def test_frequency_outside_the_vhf_band_never_reaches_a_command(pipeline):
    """Trị số ngoài dải thoại không được hiểu thành huấn lệnh tần số."""
    outcome = pipeline.parse("LVL01 contact approach on 99.5")
    assert outcome.status is not Status.OK or _commands(outcome) == [None]
    if outcome.commands:
        assert outcome.commands[0].intent.params.get("frequency_mhz") != 99.5


def test_frequency_out_of_band_is_rejected_at_the_validator():
    """Tầng 2 có thể bịa ra tần số ngoài dải — lớp kiểm chứng phải chặn."""
    pipe = NluPipeline(
        traffic=TrafficSnapshot.from_traffic_data(_ACDATA, _ROUTES),
        navdata=StaticNavigationData(_FIXES),
        use_llm=False,
    )
    command = pipe.validate_intent(
        Intent(
            verb=Verb.COM,
            callsign="LVL01",
            params={"facility": "APPROACH", "frequency_mhz": 99.5},
        )
    )
    assert not command.ok
    assert {i.code for i in command.errors} == {"com_frequency_out_of_band"}


# ---------------------------------------------------------------------------
# Huấn lệnh điều kiện
# ---------------------------------------------------------------------------


def test_conditional_wraps_the_base_command_with_the_callsign(pipeline):
    outcome = pipeline.parse("RTE01 after passing NOBID descend flight level 200")
    assert outcome.status is Status.OK, _codes(outcome)
    assert _commands(outcome) == ["AT RTE01 NOBID DO ALT RTE01 FL200"]
    assert outcome.readback.text.startswith("RTE01, after passing NOBID,")
    assert "at_enables_lnav" in _warning_codes(outcome)
    assert "at_deferred_side_effects" in _warning_codes(outcome)


@pytest.mark.parametrize(
    "said",
    [
        "RTE01 when passing NOBID reduce speed 250 knots",
        "RTE01 passing NOBID reduce speed 250 knots",
        "RTE01 after NOBID reduce speed 250 knots",
    ],
)
def test_conditional_phrasings(pipeline, said):
    assert _commands(pipeline.parse(said)) == ["AT RTE01 NOBID DO SPD RTE01 250"]


def test_conditional_never_produces_the_buggy_combined_form(pipeline):
    """`AT acid fix FL240/250` ghi tốc độ vào ô độ cao — không bao giờ được sinh."""
    outcome = pipeline.parse(
        "RTE01 after passing NOBID descend flight level 200 speed 250"
    )
    assert outcome.status is Status.OK
    for command in _commands(outcome):
        assert command is not None and "/" not in command
    assert _commands(outcome) == [
        "AT RTE01 NOBID DO ALT RTE01 FL200",
        "AT RTE01 NOBID DO SPD RTE01 250",
    ]


def test_conditional_applies_only_to_clauses_after_the_marker(pipeline):
    """Điều kiện đặt giữa câu chỉ trì hoãn phần ĐỨNG SAU nó."""
    outcome = pipeline.parse(
        "RTE01 descend flight level 200 after passing NOBID reduce speed 250 knots"
    )
    assert outcome.status is Status.OK, _codes(outcome)
    assert _commands(outcome) == [
        "ALT RTE01 FL200",
        "AT RTE01 NOBID DO SPD RTE01 250",
    ]


def test_conditional_fix_outside_the_route_is_blocked(pipeline):
    outcome = pipeline.parse("RTE01 after passing DOVIN turn right heading 270")
    assert outcome.status is Status.OK  # DOVIN CÓ trong đường bay
    outcome = pipeline.parse("RTE01 after passing LT754 turn right heading 270")
    assert outcome.status is Status.REJECTED
    assert "at_fix_not_in_route" in _codes(outcome)


def test_conditional_without_route_data_is_blocked(pipeline):
    """Không có dữ liệu đường bay thì không xác minh được -> chặn."""
    outcome = pipeline.parse("LVL01 after passing NOBID descend flight level 200")
    assert outcome.status is Status.REJECTED
    assert "at_route_unverified" in _codes(outcome)


def test_conditional_on_an_unknown_fix_is_blocked(pipeline):
    outcome = pipeline.parse("RTE01 after passing ZZZZZ descend flight level 200")
    assert outcome.status is Status.REJECTED
    assert "at_unknown_fix" in _codes(outcome)


def test_conditional_vertical_speed_is_blocked(pipeline):
    command = pipeline.validate_intent(
        Intent(
            verb=Verb.VS,
            callsign="RTE01",
            params={
                "vertical_speed_fpm": 2000,
                "direction": "descend",
                "at_fix": "NOBID",
            },
        )
    )
    assert not command.ok
    assert "at_vs_not_allowed" in {i.code for i in command.errors}


def test_conditional_frequency_change_is_blocked(pipeline):
    command = pipeline.validate_intent(
        Intent(
            verb=Verb.COM,
            callsign="RTE01",
            params={"facility": "APPROACH", "frequency_mhz": 125.5, "at_fix": "NOBID"},
        )
    )
    assert not command.ok
    assert "at_com_not_allowed" in {i.code for i in command.errors}


def test_two_conditions_in_one_sentence_are_ambiguous(pipeline):
    outcome = pipeline.parse(
        "RTE01 after passing NOBID descend flight level 200 after passing VILAO"
        " reduce speed 250 knots"
    )
    assert outcome.status is Status.AMBIGUOUS
    assert "multiple_conditions" in _codes(outcome)


def test_condition_without_a_clause_is_ambiguous(pipeline):
    outcome = pipeline.parse("RTE01 reduce speed 250 knots after passing NOBID")
    assert outcome.status is Status.AMBIGUOUS
    assert "condition_without_clause" in _codes(outcome)


def test_fix_name_in_the_condition_is_not_mistaken_for_a_callsign(pipeline):
    """Tên điểm thật của dự án có dạng chữ-rồi-số, y hệt một số hiệu tàu bay."""
    outcome = pipeline.parse("RTE01 after passing LT754 descend flight level 200")
    assert "multiple_callsigns" not in _codes(outcome)
    assert outcome.status is Status.REJECTED  # LT754 ngoài đường bay
    assert "at_fix_not_in_route" in _codes(outcome)


# ---------------------------------------------------------------------------
# Nhiều mệnh đề trong một câu
# ---------------------------------------------------------------------------


def test_two_clauses_for_one_aircraft(pipeline):
    outcome = pipeline.parse("LVL01 descend flight level 200 speed 250")
    assert _commands(outcome) == ["ALT LVL01 FL200", "SPD LVL01 250"]
    assert outcome.readback.text.count("LVL01") == 1


def test_three_clauses_for_one_aircraft(pipeline):
    outcome = pipeline.parse(
        "LVL01 turn right heading 090 descend flight level 200 reduce speed 250 knots"
    )
    assert _commands(outcome) == [
        "HDG LVL01 90",
        "ALT LVL01 FL200",
        "SPD LVL01 250",
    ]


def test_heading_and_direct_in_one_sentence_are_rejected(pipeline):
    """HDG tắt dẫn đường ngang, DIRECT bật lại — thứ tự gửi quyết định kết quả."""
    outcome = pipeline.parse("RTE01 turn right heading 090 direct NOBID")
    assert outcome.status is Status.AMBIGUOUS
    assert "contradictory_clauses" in _codes(outcome)
    assert _commands(outcome) == []


# ---------------------------------------------------------------------------
# Vòng chờ — engine không hỗ trợ
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "said",
    [
        "RTE01 hold at NOBID",
        "RTE01 hold over NOBID left turns one minute legs",
        "RTE01 enter the holding pattern at NOBID",
        "RTE01 holding at NOBID as published",
        "RTE01 hold",
    ],
)
def test_holding_is_rejected_with_a_reason(pipeline, said):
    outcome = pipeline.parse(said)
    assert outcome.status is Status.REJECTED
    assert _codes(outcome) == {"holding_not_supported"}
    assert outcome.commands == []
    message = outcome.issues[0].message
    assert "TẠM DỪNG MÔ PHỎNG" in message
    assert "12,45 s" in message, "Lý do phải kèm SỐ ĐO"


def test_holding_blocks_the_whole_sentence(pipeline):
    """Thực hiện một nửa huấn lệnh còn nguy hiểm hơn là không làm gì."""
    outcome = pipeline.parse("RTE01 descend flight level 200 and hold at NOBID")
    assert outcome.status is Status.REJECTED
    assert _commands(outcome) == []


# ---------------------------------------------------------------------------
# Bất biến của danh sách trắng
# ---------------------------------------------------------------------------


def test_whitelists_stay_consistent():
    """Điều PHẢI giữ nguyên khi tập lệnh lớn lên: tập TIỀN TỐ lệnh engine.

    Từ 25/12 có thêm 12 lệnh tại sân/mặt đất, nhưng cả 12 đều chỉ ghi nhận nên
    `ALLOWED_ENGINE_HEADS` không được nhúc nhích — đó mới là hàng rào thật.
    """
    sau_lenh_duong_dai = {"HDG", "ALT", "SPD", "DCT", "VS", "COM"}
    muoi_hai_lenh_mat_dat = {
        "CLEARED_TAKEOFF", "CANCEL_TAKEOFF", "CLEARED_LAND", "GO_AROUND",
        "LINE_UP", "BACKTRACK", "CROSS_RWY", "VACATE", "HOLD_SHORT", "TAXI",
        "START_UP", "CONTINUE_APPROACH",
    }
    assert ALLOWED_VERBS == sau_lenh_duong_dai | muoi_hai_lenh_mat_dat
    assert ADVISORY_VERBS == {"COM"} | muoi_hai_lenh_mat_dat
    assert ALLOWED_ENGINE_HEADS == {"HDG", "ALT", "SPD", "DCT", "VS", "AT"}
    assert not (ALLOWED_ENGINE_HEADS & FORBIDDEN_COMMANDS)
    # `HOLD` phải nằm trong danh sách đen: nó TẠM DỪNG cả mô phỏng.
    assert "HOLD" in FORBIDDEN_COMMANDS
    for dangerous in ("MOVE", "DELRTE", "DEL", "IC", "RESET"):
        assert dangerous in FORBIDDEN_COMMANDS


def test_every_generated_command_starts_with_an_allowed_head(pipeline):
    corpus = [
        "DSC01 descend at 3000 feet per minute",
        "LVL01 descend flight level 200 rate of descent 1500 feet per minute",
        "LVL01 contact Ho Chi Minh Control on 125.5",
        "RTE01 after passing NOBID descend flight level 200 speed 250",
        "LVL01 turn right heading 090 descend flight level 200",
    ]
    generated = [
        cmd
        for text in corpus
        for cmd in _commands(pipeline.parse(text))
        if cmd is not None
    ]
    assert generated
    for command in generated:
        head = command.split(" ", 1)[0]
        assert head in ALLOWED_ENGINE_HEADS
        assert head not in FORBIDDEN_COMMANDS
        if head == "AT":
            nested = command.partition(" DO ")[2].split(" ", 1)[0]
            assert nested in ALLOWED_ENGINE_HEADS - {"AT"}


def test_conditional_cannot_smuggle_a_forbidden_command(pipeline):
    """`AT … DO …` là cửa duy nhất lồng được lệnh thứ hai — phải khoá lại."""
    for verb in ("MOVE", "DEL", "RESET"):
        outcome = pipeline.parse(f"RTE01 after passing NOBID {verb.lower()} 10")
        for command in _commands(outcome):
            assert command is None or verb not in command
