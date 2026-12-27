"""Kiểm thử LOGIC nhóm huấn lệnh tại sân / mặt đất (`WebATM/nlu/ground.py`).

Mọi câu dùng trong tệp này đều là câu THẬT, chép nguyên văn từ các bản chép ghi
âm thoại vô tuyến đã trích vào `FTS Server/data/huan_lenh_thuc_te.json` (chỉ
thay/giữ số hiệu tàu bay cho khớp phiên mô phỏng giả lập). Đó là chủ ý: bộ phân
tích này được dựng để hiểu cái kiểm soát viên Việt Nam thực sự nói, nên phép thử
cũng phải lấy từ đúng nguồn ấy chứ không phải từ câu mẫu trong sách thoại.

Không cần engine và không gọi mạng. Phần chứng minh "không một lệnh nào của nhóm
này chạm tới engine" nằm ở `tests/test_nlu_headless_ground.py`.
"""

from __future__ import annotations

import json
import os
from typing import Any

import pytest

from WebATM.nlu import (
    ADVISORY_VERBS,
    ALLOWED_ENGINE_HEADS,
    FORBIDDEN_COMMANDS,
    LLM_VERBS,
    NluPipeline,
    StaticNavigationData,
    Status,
    TrafficSnapshot,
    Verb,
)
from WebATM.nlu.ground import GROUND_VERBS
from WebATM.nlu.ground_rules import VERB_BUOC_CO_DUONG_CHC
from WebATM.nlu.rules import render_engine_command
from WebATM.nlu.schema import Intent

_ACIDS = ["VJC651", "HVN1423", "VJC423", "PIC6150", "HVN128", "VJC417", "HVN1441"]

#: Tàu bay ở ngay trên sân: 1.000 ft, 150 kt. ACDATA dùng đơn vị SI.
_ACDATA: dict[str, Any] = {
    "id": _ACIDS,
    "actype": ["A320"] * len(_ACIDS),
    "alt": [304.8] * len(_ACIDS),
    "tas": [77.2] * len(_ACIDS),
    "trk": [90.0] * len(_ACIDS),
    "vs": [0.0] * len(_ACIDS),
}


@pytest.fixture
def pipeline() -> NluPipeline:
    return NluPipeline(
        traffic=TrafficSnapshot.from_traffic_data(_ACDATA, {}),
        navdata=StaticNavigationData(["XONUS", "DOVIN"]),
        use_llm=False,
    )


def _one(pipeline: NluPipeline, text: str):
    """Phân tích một câu, đòi đúng MỘT lệnh và trả về lệnh đó."""
    outcome = pipeline.parse(text)
    assert outcome.status is Status.OK, (
        f"{text!r} -> {outcome.status.value}: {[i.code for i in outcome.issues]}"
    )
    assert len(outcome.commands) == 1, [c.intent.verb.value for c in outcome.commands]
    return outcome.commands[0]


# ===========================================================================
# 1. CÂU THẬT -> ĐÚNG LỆNH, ĐÚNG THAM SỐ
# ===========================================================================

#: (câu thật, lệnh mong đợi, các tham số phải khớp)
CAU_THAT: list[tuple[str, Verb, dict[str, Any]]] = [
    ("HVN1423 start up approve", Verb.START_UP,
     {"kind": "start_up", "approved": True}),
    ("VJC651 push back approved face south", Verb.START_UP,
     {"kind": "push_back", "approved": True, "facing": "SOUTH"}),
    ("VJC423 backtrack at the end", Verb.BACKTRACK, {"runway": None}),
    ("VJC651 line up RWY35R via E", Verb.LINE_UP,
     {"runway": "35R", "via": ("E",)}),
    ("VJC651 wind 360 degree 14 kt RWY35R clear for take off",
     Verb.CLEARED_TAKEOFF, {"runway": "35R"}),
    ("PIC6150 wind 240 6kt RWY20L clear to land", Verb.CLEARED_LAND,
     {"runway": "20L"}),
    ("PIC6150 vacate RWY via G3", Verb.VACATE, {"via": ("G3",)}),
    ("HVN1441 hold position", Verb.HOLD_SHORT, {"point": None, "in_place": True}),
    ("HVN1423 hold short of RWY35R", Verb.HOLD_SHORT,
     {"point": "RWY35R", "in_place": False}),
    ("VJC423 taxi to stand 6A via N4 and N5", Verb.TAXI,
     {"destination": "STAND 6A", "via": ("N4", "N5")}),
    ("PIC6150 continue approach RWY20L", Verb.CONTINUE_APPROACH,
     {"runway": "20L"}),
    ("HVN128 go around", Verb.GO_AROUND, {}),
    ("VJC651 cross RWY35R", Verb.CROSS_RWY, {"runway": "35R"}),
    ("VJC651 cancel take off", Verb.CANCEL_TAKEOFF, {}),
]


@pytest.mark.parametrize(("text", "verb", "expected"), CAU_THAT, ids=[c[0] for c in CAU_THAT])
def test_cau_that_ra_dung_lenh(pipeline, text, verb, expected):
    command = _one(pipeline, text)
    assert command.intent.verb is verb
    for key, value in expected.items():
        assert command.intent.params.get(key) == value, key


def test_hold_possition_sai_chinh_ta_van_hieu(pipeline):
    """"HOLD POSSITION" xuất hiện 27 lần trong bản chép — người chép gõ nhầm thì
    kiểm soát viên gõ tay cũng gõ nhầm y như vậy. Hai cách viết phải ra cùng
    một kết quả, nếu không câu sai chính tả sẽ rơi xuống "không hiểu" rồi bị
    đẩy sang tầng 2 đoán mò."""
    a = _one(pipeline, "HVN1441 hold possition")
    b = _one(pipeline, "HVN1441 hold position")
    assert a.intent.verb is b.intent.verb is Verb.HOLD_SHORT
    assert a.intent.params == b.intent.params


def test_mot_cau_hai_huan_lenh(pipeline):
    """Thoại thật hay ghép hai huấn lệnh vào một lượt phát: câu này lấy nguyên
    văn từ bản chép tại Đà Nẵng TWR."""
    outcome = pipeline.parse("VJC651 taxi at E and hold short CAT I")
    assert outcome.status is Status.OK
    assert {c.intent.verb for c in outcome.commands} == {Verb.TAXI, Verb.HOLD_SHORT}


def test_thu_tu_noi_nao_cung_duoc(pipeline):
    """"taxi via E to holding point" và "taxi to stand 6A via N4" nói ngược thứ
    tự nhau; cả hai đều có thật trong bản chép nên cả hai phải ra đủ tham số."""
    a = _one(pipeline, "VJC651 continue taxi via E to holding point CAT I")
    assert a.intent.params["via"] == ("E",)
    assert a.intent.params["destination"] == "HOLDING POINT CAT I"
    b = _one(pipeline, "VJC423 taxi to stand 6A via N4 and N5")
    assert b.intent.params["via"] == ("N4", "N5")


def test_duong_lan_khong_nuot_mat_chu_TO(pipeline):
    """Bẫy biểu thức chính quy đã mắc một lần: thiếu `\\b` cuối mẫu tên đường lăn
    thì "TO" bị đọc thành đường lăn "T", và "taxi via E to holding point" cho ra
    dãy ('E', 'T')."""
    command = _one(pipeline, "VJC651 continue taxi via E to holding point CAT I")
    assert command.intent.params["via"] == ("E",)
    assert "T" not in command.intent.params["via"]


def test_duong_chc_khong_phia_van_doc_duoc_phan_sau(pipeline):
    """Bẫy thứ hai đã mắc: `\\s*` đặt TRƯỚC nhóm phía (L/R/C) nuốt mất dấu cách
    phân tách khi đường CHC không có phía, làm phần còn lại của câu mất chỗ bám.
    Triệu chứng: "line up RWY35 via E" ra via=None trong khi "RWY35R via E" đúng."""
    command = _one(pipeline, "VJC651 line up RWY35 via E")
    assert command.intent.params == {"runway": "35", "via": ("E",)}


# ===========================================================================
# 2. BẤT BIẾN: KHÔNG MỘT LỆNH NÀO CỦA NHÓM NÀY SINH CHUỖI LỆNH ENGINE
# ===========================================================================


@pytest.mark.parametrize("verb", sorted(GROUND_VERBS, key=lambda v: v.value))
def test_khong_sinh_chuoi_lenh_engine(verb):
    """Bất biến cốt lõi: `render_engine_command` trả về None cho MỌI lệnh nhóm
    này. Nếu một lệnh mới lọt qua, nó sẽ rơi xuống nhánh cuối của `_render_base`
    và bị dựng thành `DCT <tàu bay> None` — chuỗi sai nhưng vẫn lọt hàng rào
    tiền tố vì `DCT` nằm trong danh sách trắng."""
    intent = Intent(verb=verb, callsign="VJC651", params={"runway": "35R"})
    assert render_engine_command(intent) is None


@pytest.mark.parametrize(("text", "_verb", "_expected"), CAU_THAT, ids=[c[0] for c in CAU_THAT])
def test_moi_cau_that_deu_la_lenh_ghi_nhan(pipeline, text, _verb, _expected):
    command = _one(pipeline, text)
    assert command.engine_command is None
    assert command.advisory is True
    assert command.ok is True


def test_tap_tien_to_lenh_engine_khong_bi_noi_rong():
    """Thêm 12 lệnh vào `ALLOWED_VERBS` TUYỆT ĐỐI không được nới danh sách tiền
    tố lệnh engine. Đây là hàng rào cuối của `validator.validate`."""
    assert ALLOWED_ENGINE_HEADS == {"HDG", "ALT", "SPD", "DCT", "VS", "AT"}
    assert GROUND_VERBS <= {Verb(v) for v in ADVISORY_VERBS}


def test_lenh_TAXI_cua_engine_nam_trong_danh_sach_cam():
    """`TAXI` của engine là công tắc TOÀN CỤC của plugin AREA, không phải huấn
    lệnh lăn. Phải nằm trong `FORBIDDEN_COMMANDS` làm hàng rào thứ hai: nếu mai
    này ai đó nới `ALLOWED_VERBS` cho nhóm mặt đất thì chuỗi lệnh vẫn không thể
    chạm vào công tắc chung của cả buồng tập."""
    for name in ("TAXI", "TAXION", "TAXIOFF", "TAXIROUTE"):
        assert name in FORBIDDEN_COMMANDS, name


def test_tang_2_khong_duoc_xuat_lenh_nhom_mat_dat():
    """Tập lệnh của tầng 2 cố ý HẸP hơn `ALLOWED_VERBS`: nhóm mặt đất có ngữ
    pháp khuôn mẫu nên tầng 1 phủ hết, đưa vào lược đồ của mô hình chỉ tạo thêm
    chỗ để nó đoán sai mà không được gì bù lại."""
    assert LLM_VERBS == {"HDG", "ALT", "SPD", "DCT", "VS", "COM"}
    assert not (LLM_VERBS & {v.value for v in GROUND_VERBS})


# ===========================================================================
# 3. TỪ CHỐI KÈM LÝ DO
# ===========================================================================


@pytest.mark.parametrize("verb_text", [
    "VJC651 clear for take off",
    "PIC6150 clear to land",
])
def test_cat_ha_canh_thieu_duong_chc_bi_tu_choi(pipeline, verb_text):
    """Phát huấn lệnh cất/hạ cánh mà không nêu đường CHC là đúng kiểu sự cố mà
    tập dữ liệu này được trích ra từ đó. Mặc định TỪ CHỐI, không tự điền hộ."""
    outcome = pipeline.parse(verb_text)
    assert outcome.status is Status.REJECTED
    codes = [i.code for c in outcome.commands for i in c.errors]
    assert "ground_missing_runway" in codes


def test_duong_chc_ngoai_dai_bi_tu_choi(pipeline):
    outcome = pipeline.parse("VJC651 line up RWY99 via E")
    assert outcome.status is Status.REJECTED
    messages = [i.message for c in outcome.commands for i in c.errors]
    assert any("Annex 14" in m for m in messages), messages


def test_huan_lenh_dieu_kien_bi_tu_choi_cho_ca_nhom(pipeline):
    """Không lệnh nào của nhóm sinh chuỗi lệnh engine nên không có gì để trì
    hoãn. Riêng cất/hạ cánh còn bị cấm dứt khoát bởi luật khai thác."""
    outcome = pipeline.parse("VJC651 after passing XONUS clear to land RWY35R")
    assert outcome.status is Status.REJECTED
    issues = [i for c in outcome.commands for i in c.errors]
    assert [i.code for i in issues] == ["ground_at_not_allowed"]
    assert "Cà Mau PB04" in issues[0].message


def test_huy_cat_canh_khong_bao_gio_bi_doc_thanh_cap_phep(pipeline):
    """Lỗi nguy hiểm nhất mà lớp này có thể mắc: "cancel take off" bị đọc thành
    huấn lệnh cất cánh. Mẫu huỷ BẮT BUỘC đứng trước mẫu cấp phép trong bảng."""
    for text in ("VJC651 cancel take off", "VJC651 cancel take-off"):
        command = _one(pipeline, text)
        assert command.intent.verb is Verb.CANCEL_TAKEOFF, text


def test_canh_bao_khong_tac_dung_luon_co_mat(pipeline):
    """Điều quan trọng nhất kiểm soát viên cần biết về nhóm lệnh này không phải
    là tham số có hợp lệ hay không, mà là tàu bay sẽ không nhúc nhích. Cảnh báo
    đó phải xuất hiện trong readback của MỌI lệnh nhóm này."""
    outcome = pipeline.parse("VJC651 line up RWY35R via E")
    assert outcome.readback is not None
    assert any("KHÔNG chuyển động" in w for w in outcome.readback.warnings)


def test_hold_short_thieu_diem_bao_dung_ly_do(pipeline):
    """Hai cách nói mặt đất bắt đầu bằng cùng chữ "hold" như vòng chờ. Vì
    `parse()` xét vòng chờ TRƯỚC mọi thứ khác, thiếu hàng rào ở `HOLDING_RE` thì
    "hold short" không nêu điểm sẽ bị từ chối với lý do "engine không có vòng
    chờ" — hoàn toàn sai, lỗi thật chỉ là thiếu tên điểm chờ."""
    outcome = pipeline.parse("VJC651 hold short")
    codes = [i.code for i in outcome.issues] + [
        i.code for c in outcome.commands for i in c.errors
    ]
    assert "holding_not_supported" not in codes, codes
    assert "missing_value" in codes, codes


def test_vong_cho_that_van_bi_tu_choi_dung_ly_do(pipeline):
    """Hàng rào trên KHÔNG được làm thủng việc chặn vòng chờ thật."""
    for text in ("HVN128 hold at DOVIN", "HVN128 enter holding pattern at DOVIN"):
        outcome = pipeline.parse(text)
        assert outcome.status is Status.REJECTED, text
        assert [i.code for i in outcome.issues] == ["holding_not_supported"], text


def test_huy_cat_canh_co_canh_bao_khan(pipeline):
    outcome = pipeline.parse("VJC651 cancel take off")
    codes = [i.code for c in outcome.commands for i in c.warnings]
    assert "ground_cancel_takeoff_urgent" in codes


# ===========================================================================
# 4. TẬP LỆNH PHẢI KHỚP VỚI TẬP DỮ LIỆU ĐÃ TRÍCH
# ===========================================================================

_DATASET = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "FTS Server", "data", "huan_lenh_thuc_te.json",
)


def test_moi_lenh_moi_deu_co_can_cu_trong_tap_du_lieu():
    """Mỗi lệnh thêm vào phải đếm được trong thoại thật, không phải thêm vì nghe
    hợp lý. Ngưỡng 10 lượt: dưới mức đó thì một bản chép duy nhất cũng đủ tạo ra
    họ, chưa đủ gọi là cách nói phổ biến. Riêng `CANCEL_TAKEOFF` chỉ 3 lượt
    nhưng được miễn: nó là lệnh an toàn, tần suất thấp chính là điều mong muốn."""
    if not os.path.exists(_DATASET):
        pytest.skip("Chưa trích tập huấn lệnh thật")
    with open(_DATASET, encoding="utf-8") as f:
        data = json.load(f)
    dem = {h["ma"]: h["so_lan"] for h in data["ho_huan_lenh"]}
    mien = {"CANCEL_TAKEOFF"}
    for verb in GROUND_VERBS:
        assert verb.value in dem, f"{verb.value} không có trong tập dữ liệu"
        if verb.value not in mien:
            assert dem[verb.value] >= 10, (
                f"{verb.value} chỉ {dem[verb.value]} lượt — chưa đủ căn cứ"
            )


def test_buoc_co_duong_chc_dung_cho_dung_ba_lenh():
    """Chọn theo HẬU QUẢ chứ không theo ngữ pháp: thiếu đường CHC ở lệnh cất
    cánh, hạ cánh hay cắt qua đường CHC là thiếu thông tin an toàn; còn "backtrack
    at the end" hay "vacate via E4" thì đường CHC đã rõ trong ngữ cảnh vì tàu bay
    đang ở ngay trên nó."""
    assert VERB_BUOC_CO_DUONG_CHC == {
        Verb.CLEARED_TAKEOFF, Verb.CLEARED_LAND, Verb.CROSS_RWY
    }
