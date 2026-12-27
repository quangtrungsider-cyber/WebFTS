"""Kiểm thử lớp huấn lệnh bằng ngôn ngữ tự nhiên (`WebATM/nlu/`).

Huấn lệnh chỉ còn **tiếng Anh** (thoại vô tuyến ICAO). Thông báo lỗi và cảnh báo
vẫn là tiếng Việt vì đó là văn bản giải thích cho kiểm soát viên, không phải
thoại — các assert dưới đây kiểm đúng sự phân vai đó.

Không gọi API Anthropic thật: tầng 2 luôn chạy bằng nhà cung cấp giả
(`FakeProvider`) hoặc bị tắt. Không cần engine: trạng thái phiên mô phỏng được
tiêm bằng `TrafficSnapshot.from_traffic_data`.
"""

from __future__ import annotations

from typing import Any

import pytest

from WebATM.nlu import (
    ALLOWED_VERBS,
    FORBIDDEN_COMMANDS,
    Intent,
    LLMProvider,
    LLMUnavailable,
    NluPipeline,
    NullProvider,
    Source,
    StaticNavigationData,
    Status,
    TrafficSnapshot,
    Verb,
)

# ---------------------------------------------------------------------------
# Đồ gá
# ---------------------------------------------------------------------------

#: ACDATA dùng đơn vị SI: alt theo mét, tas theo m/s.
_ACDATA: dict[str, Any] = {
    "id": ["VJC890", "HVN307", "QTR970", "KAL470", "VJC321"],
    "actype": ["A320", "A321", "B77W", "B789", "A320"],
    "alt": [3048.0, 10668.0, 10668.0, 7620.0, 0.0],
    "tas": [180.0, 230.0, 240.0, 220.0, 0.0],
}

_ROUTES: dict[str, Any] = {
    "KAL470": {"wpname": ["DOVIN", "NOBID", "VILAO"]},
}

_FIXES = ["DOVIN", "NOBID", "VILAO", "TRN", "TSH"]


@pytest.fixture
def traffic() -> TrafficSnapshot:
    return TrafficSnapshot.from_traffic_data(_ACDATA, _ROUTES)


@pytest.fixture
def navdata() -> StaticNavigationData:
    return StaticNavigationData(_FIXES)


@pytest.fixture
def pipeline(traffic, navdata) -> NluPipeline:
    """Đường ống chỉ dùng tầng 1 + tầng 3 + tầng 4 (tầng 2 tắt)."""
    return NluPipeline(traffic=traffic, navdata=navdata, use_llm=False)


class FakeProvider(LLMProvider):
    """Nhà cung cấp giả cho tầng 2 — KHÔNG gọi mạng."""

    name = "fake"

    def __init__(self, payload: dict[str, Any] | None = None, fail: bool = False):
        self.payload = payload
        self.fail = fail
        self.calls = 0

    def extract(self, text: str, *, known_callsigns=()) -> dict[str, Any]:
        self.calls += 1
        if self.fail:
            raise LLMUnavailable("mô hình giả báo không dùng được")
        return self.payload or {}


def _llm_payload(**overrides: Any) -> dict[str, Any]:
    command = {
        "verb": "HDG",
        "callsign": "VJC890",
        "heading_deg": 120,
        "turn": "right",
        "flight_level": None,
        "altitude_ft": None,
        "vertical": None,
        "speed_kt": None,
        "adjust": None,
        "fix": None,
    }
    command.update(overrides.pop("command", {}))
    payload = {
        "understood": True,
        "reason": "",
        "commands": [command],
    }
    payload.update(overrides)
    return payload


def _commands(outcome) -> list[str]:
    return [c.engine_command for c in outcome.commands if c.engine_command]


def _codes(outcome) -> set[str]:
    return {i.code for i in outcome.issues}


# ---------------------------------------------------------------------------
# Tầng 1 — câu hợp lệ, tiếng Anh
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "text,expected",
    [
        ("VJC890 turn left heading 234", "HDG VJC890 234"),
        ("HVN307 descend flight level 090", "ALT HVN307 FL090"),
        ("QTR970 reduce speed 180 knots", "SPD QTR970 180"),
        ("KAL470 direct DOVIN", "DCT KAL470 DOVIN"),
        ("HVN307 climb to flight level 350", "ALT HVN307 FL350"),
        ("HVN307 maintain FL200", "ALT HVN307 FL200"),
        ("VJC890 descend to 5000 feet", "ALT VJC890 5000"),
        ("QTR970 increase speed 250", "SPD QTR970 250"),
        ("VJC890 fly heading one eight zero", "HDG VJC890 180"),
        (
            "victor juliett charlie eight nine zero turn right heading zero nine zero",
            "HDG VJC890 90",
        ),
    ],
)
def test_tier1_english_valid(pipeline, text, expected):
    outcome = pipeline.parse(text)
    assert outcome.status is Status.OK, _codes(outcome)
    assert outcome.source is Source.GRAMMAR
    assert _commands(outcome) == [expected]


def test_tier1_multi_clause_single_aircraft(pipeline):
    outcome = pipeline.parse("VJC890 turn left heading 234 descend flight level 090")
    assert outcome.status is Status.OK
    assert _commands(outcome) == ["HDG VJC890 234", "ALT VJC890 FL090"]


# ---------------------------------------------------------------------------
# Tiếng Việt đã bị bỏ khỏi ngữ pháp — khoá lại quyết định đó
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "VJC890 rẽ trái hướng 234",
        "HVN307 hạ xuống mực bay 090",
        "QTR970 giảm tốc độ 180 hải lý trên giờ",
        "KAL470 bay thẳng DOVIN",
        "VJC890 re trai huong 234",
    ],
)
def test_vietnamese_clearances_are_no_longer_parsed(pipeline, text):
    """Thoại ATC dùng tiếng Anh theo ICAO; ngữ pháp tiếng Việt đã gỡ bỏ.

    Quan trọng: câu tiếng Việt phải KHÔNG sinh ra lệnh nào — tuyệt đối không
    được "hiểu nhầm một nửa" rồi gửi đi một lệnh khác ý định.
    """
    outcome = pipeline.parse(text)
    assert _commands(outcome) == []
    assert outcome.status in (Status.UNPARSED, Status.AMBIGUOUS)


def test_english_grammar_still_covers_the_same_verbs(pipeline):
    """Gỡ tiếng Việt không được làm mất mẫu tiếng Anh nào."""
    produced = {
        pipeline.parse(t).commands[0].intent.verb
        for t in (
            "VJC890 turn left heading 234",
            "HVN307 descend flight level 090",
            "QTR970 reduce speed 180 knots",
            "KAL470 direct DOVIN",
        )
    }
    assert produced == {Verb.HDG, Verb.ALT, Verb.SPD, Verb.DCT}


# ---------------------------------------------------------------------------
# Câu mơ hồ — phải hỏi lại, KHÔNG được đoán
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "text,code",
    [
        ("turn left heading 234", "missing_callsign"),
        ("fly heading 090", "missing_callsign"),
        ("VJC890 and HVN307 turn left heading 234", "multiple_callsigns"),
        ("VJC890 descend", "missing_value"),
        ("VJC890 reduce speed", "missing_value"),
        ("VJC890 proceed direct", "missing_value"),
        # Tên điểm ICAO dài tối đa 5 ký tự: "NOWHERE" không thể là tên điểm,
        # nên câu bị coi là thiếu trị số chứ không phải "điểm lạ".
        ("KAL470 direct NOWHERE", "missing_value"),
        ("VJC890 turn left heading 234 then heading 180", "conflicting_values"),
    ],
)
def test_ambiguous_is_not_guessed(pipeline, text, code):
    outcome = pipeline.parse(text)
    assert outcome.status is Status.AMBIGUOUS
    assert code in _codes(outcome)
    assert _commands(outcome) == []
    assert outcome.readback is None


# ---------------------------------------------------------------------------
# Lớp kiểm chứng — các ca phải TỪ CHỐI
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "text,code",
    [
        ("VJC890 turn left heading 400", "hdg_out_of_range"),
        ("ABC123 turn left heading 100", "unknown_aircraft"),
        ("HVN307 descend flight level 900", "alt_out_of_range"),
        ("QTR970 reduce speed 30 knots", "spd_out_of_envelope"),
        ("QTR970 increase speed 900", "spd_out_of_envelope"),
        ("KAL470 direct XOBAV", "dct_unknown_fix"),
        ("KAL470 direct TRN", "dct_fix_not_in_route"),
    ],
)
def test_validator_rejects_with_reason(pipeline, text, code):
    outcome = pipeline.parse(text)
    assert outcome.status is Status.REJECTED
    assert code in _codes(outcome)
    assert _commands(outcome) == []
    assert outcome.readback is None
    # Mọi lý do từ chối phải đọc được, không phải mã lỗi trần.
    assert all(len(i.message) > 15 for i in outcome.issues)


def test_rejected_aircraft_lists_what_is_available(pipeline):
    outcome = pipeline.parse("ABC123 turn left heading 100")
    message = next(i.message for i in outcome.issues if i.code == "unknown_aircraft")
    assert "VJC890" in message


def test_speed_below_stall_is_rejected_with_bada_figures(pipeline):
    """Dải tốc độ lấy từ BADA thật, không phải bảng tự bịa."""
    outcome = pipeline.parse("QTR970 reduce speed 30 knots")
    message = next(i.message for i in outcome.issues if i.code == "spd_out_of_envelope")
    assert "BADA" in message and "B77W" in message


def test_alt_requires_exactly_one_unit(traffic, navdata):
    intent = Intent(
        verb=Verb.ALT,
        callsign="HVN307",
        params={"flight_level": 90, "altitude_ft": 9000, "vertical": "descend"},
    )
    command = NluPipeline(traffic=traffic, navdata=navdata).validate_intent(intent)
    assert not command.ok
    assert any(i.code == "alt_ambiguous_unit" for i in command.errors)


def test_malformed_callsign_is_rejected(traffic, navdata):
    intent = Intent(verb=Verb.HDG, callsign="XX", params={"heading_deg": 100})
    command = NluPipeline(traffic=traffic, navdata=navdata).validate_intent(intent)
    assert not command.ok
    assert any(i.code == "callsign_malformed" for i in command.errors)


def test_fix_named_after_forbidden_command_is_rejected(traffic, navdata):
    intent = Intent(verb=Verb.DCT, callsign="KAL470", params={"fix": "RESET"})
    command = NluPipeline(traffic=traffic, navdata=navdata).validate_intent(intent)
    assert not command.ok
    assert any(i.code == "dct_bad_fix" for i in command.errors)


# ---------------------------------------------------------------------------
# Lệnh nguy hiểm: không bao giờ được sinh ra
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "VJC890 move to 10.8 106.6",
        "delete aircraft VJC890",
        "reset the simulation",
        "VJC890 delete route",
        "load scenario TSN-2CAP-25LR",
        "create aircraft VJC999 type A320",
        "set simulation speed to 10",
        "VJC890 hold at DOVIN",
    ],
)
def test_dangerous_requests_never_produce_a_command(pipeline, text):
    outcome = pipeline.parse(text)
    assert outcome.status in (Status.UNPARSED, Status.AMBIGUOUS, Status.REJECTED)
    assert _commands(outcome) == []


def test_every_generated_command_starts_with_an_allowed_verb(pipeline):
    corpus = [
        "VJC890 turn left heading 234",
        "HVN307 descend flight level 090",
        "QTR970 reduce speed 180 knots",
        "KAL470 direct DOVIN",
        "VJC890 turn right heading 090 reduce speed 210 knots",
    ]
    generated = [cmd for text in corpus for cmd in _commands(pipeline.parse(text))]
    assert generated
    for command in generated:
        head = command.split(" ", 1)[0]
        assert head in ALLOWED_VERBS
        assert head not in FORBIDDEN_COMMANDS


def test_forbidden_and_allowed_sets_do_not_overlap():
    """Bất biến: không một lệnh SINH CHUỖI LỆNH nào được trùng tên với một lệnh
    engine bị cấm.

    Phải trừ `ADVISORY_VERBS` ra, và không phải để nới cho dễ: `Verb.TAXI` CỐ Ý
    trùng tên với công tắc toàn cục `TAXI ON/OFF` của engine, và chính vì trùng
    nên `TAXI` mới được đưa vào `FORBIDDEN_COMMANDS` làm hàng rào thứ hai (xem
    `WebATM/nlu/ground.py`). Lệnh chỉ ghi nhận không dựng chuỗi lệnh nào nên
    không có đường nào chạm tới công tắc ấy; `ALLOWED_ENGINE_HEADS` kiểm riêng.
    """
    from WebATM.nlu import ADVISORY_VERBS

    assert not ((ALLOWED_VERBS - ADVISORY_VERBS) & FORBIDDEN_COMMANDS)
    assert "TAXI" in (ALLOWED_VERBS & FORBIDDEN_COMMANDS)
    for dangerous in ("MOVE", "DELRTE", "DEL", "IC", "RESET"):
        assert dangerous in FORBIDDEN_COMMANDS


# ---------------------------------------------------------------------------
# Bẫy engine
# ---------------------------------------------------------------------------


def test_flight_level_is_zero_padded_to_three_digits(pipeline):
    """Mực bay luôn sinh ra ở dạng 3 chữ số theo quy ước ICAO.

    Lưu ý về phạm vi của bẫy này: headless đã đo `FL5` bị txt2alt từ chối
    (chuỗi FL phải dài >= 4 ký tự), nhưng với sàn FLIGHT_LEVEL_RANGE hiện tại là
    FL10 thì trị số ngắn nhất qua được lớp kiểm chứng là FL010 — dạng chưa đệm
    "FL10" cũng đủ 4 ký tự nên vẫn chạy. Vậy việc đệm hiện là **quy ước ICAO +
    hàng rào phòng xa** nếu sàn FL thay đổi, chứ chưa phải thứ cứu được một trị
    số đang dùng. Ghi rõ để không ai tưởng bỏ đệm đi là an toàn.
    """
    assert _commands(pipeline.parse("HVN307 descend flight level 090")) == [
        "ALT HVN307 FL090"
    ]
    assert _commands(pipeline.parse("HVN307 descend flight level zero niner zero")) == [
        "ALT HVN307 FL090"
    ]
    # Trị số 2 chữ số vẫn ra dạng 3 chữ số.
    assert _commands(pipeline.parse("HVN307 descend flight level 90")) == [
        "ALT HVN307 FL090"
    ]
    assert _commands(pipeline.parse("HVN307 descend flight level 10")) == [
        "ALT HVN307 FL010"
    ]


def test_flight_level_below_the_floor_is_rejected(pipeline):
    """FL005 (500 ft) không phải mực bay hợp lệ -> chặn trước khi tới engine."""
    outcome = pipeline.parse("HVN307 descend flight level 05")
    assert outcome.status is Status.REJECTED
    assert "alt_out_of_range" in _codes(outcome)


def test_speed_is_emitted_as_integer_knots(pipeline):
    """txt2spd hiểu trị số 0.1-1.0 là Mach; lệnh sinh ra phải là số nguyên knot."""
    command = _commands(pipeline.parse("QTR970 reduce speed 180 knots"))[0]
    value = command.rsplit(" ", 1)[1]
    assert value.isdigit() and 1.0 < float(value)


def test_spd_warns_about_vnav_for_airborne_aircraft(pipeline):
    outcome = pipeline.parse("QTR970 reduce speed 180 knots")
    assert outcome.status is Status.OK
    warnings = " ".join(outcome.readback.warnings)
    assert "swvnavspd" in warnings
    assert "đang bay" in warnings


def test_spd_on_ground_aircraft_still_warns_but_without_immediacy(pipeline):
    outcome = pipeline.parse("VJC321 reduce speed 180 knots")
    assert outcome.status is Status.OK
    warnings = " ".join(outcome.readback.warnings)
    assert "swvnavspd" in warnings
    assert "đang bay" not in warnings


def test_alt_and_hdg_warn_about_vnav_and_lnav(pipeline):
    alt = pipeline.parse("HVN307 descend flight level 090")
    hdg = pipeline.parse("VJC890 turn left heading 234")
    assert any("swvnav" in w for w in alt.readback.warnings)
    assert any("swlnav" in w for w in hdg.readback.warnings)


def test_direct_without_route_data_is_rejected_not_merely_warned(pipeline):
    """Trước đây chỉ cảnh báo và vẫn cho gửi — đó là lỗ hổng.

    Headless đã chứng minh lệnh DCT tới điểm không nằm trong đường bay MẤT
    TRẮNG hoàn toàn im lặng. Chưa có dữ liệu đường bay thì không xác minh được,
    nên phải CHẶN chứ không gửi đi may rủi.
    """
    outcome = pipeline.parse("VJC890 direct DOVIN")  # VJC890 chưa có ROUTEDATA
    assert outcome.status is Status.REJECTED
    assert "dct_route_unverified" in _codes(outcome)
    assert _commands(outcome) == []
    assert outcome.readback is None
    assert any("KHÔNG có hiệu lực" in i.message for i in outcome.issues)


def test_direct_is_allowed_once_route_data_confirms_the_fix(pipeline):
    """Mặt còn lại: có dữ liệu đường bay và điểm nằm trong đó thì phải cho qua."""
    outcome = pipeline.parse("KAL470 direct DOVIN")  # KAL470 có ROUTEDATA
    assert outcome.status is Status.OK
    assert _commands(outcome) == ["DCT KAL470 DOVIN"]


def test_heading_zero_is_normalised_to_360(pipeline):
    outcome = pipeline.parse("VJC890 fly heading 000")
    assert outcome.status is Status.OK
    assert _commands(outcome) == ["HDG VJC890 360"]


def test_unverifiable_session_warns_instead_of_passing_silently(navdata):
    """Chưa có dữ liệu engine: cảnh báo, chứ không im lặng cho qua."""
    pipe = NluPipeline(traffic=TrafficSnapshot.empty(), navdata=navdata, use_llm=False)
    outcome = pipe.parse("VJC890 turn left heading 234")
    assert outcome.status is Status.OK
    codes = {i.code for c in outcome.commands for i in c.warnings}
    assert "traffic_unavailable" in codes


# ---------------------------------------------------------------------------
# Tầng 4 — readback
# ---------------------------------------------------------------------------


def test_readback_is_english_and_spells_digits(pipeline):
    outcome = pipeline.parse("VJC890 turn left heading 234")
    assert outcome.readback.text == "VJC890, turn left heading two three four."
    assert outcome.readback.to_dict()["text"] == outcome.readback.text


def test_readback_for_flight_level_spells_each_digit(pipeline):
    outcome = pipeline.parse("HVN307 descend flight level 090")
    assert outcome.readback.text == (
        "HVN307, descend to flight level zero niner zero."
    )


def test_readback_text_is_english_but_warnings_stay_vietnamese(pipeline):
    """Phân vai cố ý: thoại tiếng Anh để đọc lên tần số, cảnh báo tiếng Việt để
    kiểm soát viên hiểu hậu quả."""
    outcome = pipeline.parse("QTR970 reduce speed 180 knots")
    assert outcome.readback.text.isascii(), "Thoại readback phải là tiếng Anh thuần"
    assert outcome.readback.warnings
    assert any(not w.isascii() for w in outcome.readback.warnings), (
        "Cảnh báo phải giữ tiếng Việt"
    )


def test_parse_never_sends_and_always_requires_confirmation(pipeline):
    outcome = pipeline.parse("KAL470 direct DOVIN")
    assert outcome.requires_confirmation is True
    assert outcome.to_dict()["requires_confirmation"] is True


# ---------------------------------------------------------------------------
# Tầng 2 — LLM (nhà cung cấp giả, không gọi mạng)
# ---------------------------------------------------------------------------


def test_llm_not_called_when_tier1_matches(traffic, navdata):
    provider = FakeProvider(_llm_payload())
    pipe = NluPipeline(traffic=traffic, navdata=navdata, provider=provider)
    outcome = pipe.parse("VJC890 turn left heading 234")
    assert outcome.status is Status.OK
    assert outcome.source is Source.GRAMMAR
    assert provider.calls == 0


def test_llm_handles_the_residue(traffic, navdata):
    provider = FakeProvider(_llm_payload())
    pipe = NluPipeline(traffic=traffic, navdata=navdata, provider=provider)
    outcome = pipe.parse("VJC890, could you swing around to about one two zero please")
    assert provider.calls == 1
    assert outcome.status is Status.OK
    assert outcome.source is Source.LLM
    assert _commands(outcome) == ["HDG VJC890 120"]
    assert outcome.commands[0].intent.confidence < 1.0


def test_llm_not_understood_is_reported_not_guessed(traffic, navdata):
    provider = FakeProvider(
        {
            "understood": False,
            "reason": "Câu nói không nêu rõ tàu bay nào.",
            "commands": [],
        }
    )
    pipe = NluPipeline(traffic=traffic, navdata=navdata, provider=provider)
    outcome = pipe.parse("somebody swing over that way for me")
    assert outcome.status is Status.AMBIGUOUS
    assert "llm_not_understood" in _codes(outcome)
    assert _commands(outcome) == []


def test_llm_output_outside_whitelist_is_rejected(traffic, navdata):
    provider = FakeProvider(_llm_payload(command={"verb": "MOVE"}))
    pipe = NluPipeline(traffic=traffic, navdata=navdata, provider=provider)
    outcome = pipe.parse("shift VJC890 over to another position")
    assert _commands(outcome) == []
    assert "llm_schema_violation" in _codes(outcome)


def test_llm_cannot_smuggle_an_engine_command_through_fix(traffic, navdata):
    provider = FakeProvider(
        _llm_payload(
            command={
                "verb": "DCT",
                "callsign": "KAL470",
                "heading_deg": None,
                "turn": None,
                "fix": "DEL KAL470",
            }
        )
    )
    pipe = NluPipeline(traffic=traffic, navdata=navdata, provider=provider)
    outcome = pipe.parse("send KAL470 off somewhere")
    assert _commands(outcome) == []
    assert "llm_schema_violation" in _codes(outcome)


def test_llm_payload_missing_value_is_rejected(traffic, navdata):
    provider = FakeProvider(_llm_payload(command={"heading_deg": None}))
    pipe = NluPipeline(traffic=traffic, navdata=navdata, provider=provider)
    outcome = pipe.parse("VJC890 come round to the right a touch")
    assert _commands(outcome) == []
    assert "llm_schema_violation" in _codes(outcome)


def test_llm_flood_of_commands_is_capped(traffic, navdata):
    many = _llm_payload()
    many["commands"] = many["commands"] * 9
    provider = FakeProvider(many)
    pipe = NluPipeline(traffic=traffic, navdata=navdata, provider=provider)
    outcome = pipe.parse("VJC890 do several things at once")
    assert "llm_too_many_commands" in _codes(outcome)


def test_llm_disabled_by_default_provider(traffic, navdata):
    pipe = NluPipeline(traffic=traffic, navdata=navdata, provider=NullProvider())
    outcome = pipe.parse("VJC890 swing over the other way a bit")
    assert outcome.status is Status.UNPARSED
    assert "llm_unavailable" in _codes(outcome)
    assert _commands(outcome) == []


def test_llm_failure_degrades_to_unparsed(traffic, navdata):
    pipe = NluPipeline(traffic=traffic, navdata=navdata, provider=FakeProvider(fail=True))
    outcome = pipe.parse("VJC890 swing over the other way a bit")
    assert outcome.status is Status.UNPARSED
    assert _commands(outcome) == []


# ---------------------------------------------------------------------------
# Lược đồ / vòng đời xác nhận
# ---------------------------------------------------------------------------


def test_intent_from_dict_rejects_verbs_outside_whitelist():
    with pytest.raises(ValueError):
        Intent.from_dict({"verb": "DELRTE", "callsign": "VJC890", "params": {}})


def test_intent_round_trips_through_json():
    intent = Intent(
        verb=Verb.HDG, callsign="VJC890", params={"heading_deg": 234, "turn": "left"}
    )
    restored = Intent.from_dict(intent.to_dict())
    assert restored.verb is Verb.HDG
    assert restored.callsign == "VJC890"
    assert restored.params["heading_deg"] == 234


def test_revalidation_at_confirm_time_blocks_vanished_aircraft(navdata):
    """Tàu bay biến mất giữa readback và lúc xác nhận -> chặn."""
    intent = Intent(verb=Verb.HDG, callsign="VJC890", params={"heading_deg": 234})
    later = TrafficSnapshot.from_traffic_data(
        {"id": ["HVN307"], "actype": ["A321"], "alt": [10668.0], "tas": [230.0]}
    )
    command = NluPipeline(traffic=later, navdata=navdata).validate_intent(intent)
    assert not command.ok
    assert any(i.code == "unknown_aircraft" for i in command.errors)


def test_cam_huan_lenh_dieu_kien_cho_cat_ha_canh():
    """TLKT Đài KSKL Cà Mau PB04 (18/12/2026), mục 1.3: "Không sử dụng huấn
    lệnh có điều kiện đối với huấn lệnh cất cánh và hạ cánh."

    Từ 25/12 luật này chặn được thật: `CLEARED_TAKEOFF`, `CLEARED_LAND` và
    `CANCEL_TAKEOFF` đã có trong tập lệnh (xem `WebATM/nlu/ground.py`). Hai tên
    `TAKEOFF`/`LANDING` giữ lại làm dự phòng cho trường hợp sau này tách lệnh
    cất/hạ cánh ra tên khác — luật phải chặn sẵn, không chờ ai đó nhớ ra.
    """
    from WebATM.nlu.rules_advanced import VERB_CAM_DIEU_KIEN, check_conditional
    from WebATM.nlu.schema import Verb

    for ten in (
        "TAKEOFF", "LANDING", "CLEARED_TAKEOFF", "CLEARED_LAND", "CANCEL_TAKEOFF",
    ):
        assert ten in VERB_CAM_DIEU_KIEN

    # Ba lệnh cất/hạ cánh THẬT trong tập lệnh phải bị luật phủ tới.
    for v in (Verb.CLEARED_TAKEOFF, Verb.CLEARED_LAND, Verb.CANCEL_TAKEOFF):
        assert v.value in VERB_CAM_DIEU_KIEN

    # Sáu lệnh đường dài vẫn dùng được mệnh đề điều kiện như trước.
    for v in (Verb.HDG, Verb.ALT, Verb.SPD, Verb.DCT, Verb.VS, Verb.COM):
        assert v.value not in VERB_CAM_DIEU_KIEN

    # Khi một lệnh thuộc danh sách cấm đi kèm điều kiện thì phải bị TỪ CHỐI.
    class _VerbGia:
        value = "TAKEOFF"

    loi: list = []
    check_conditional(_VerbGia(), {"at_fix": "DOVIN"}, loi, None, ("DOVIN",))
    assert len(loi) == 1
    assert loi[0].code == "at_cam_cho_cat_ha_canh"
    assert "Cà Mau" in loi[0].message
