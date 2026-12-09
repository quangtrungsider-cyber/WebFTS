"""Test chuan_hoa_ptb / ptb_common voi du lieu tong hop (khong can PDF)."""
from __future__ import annotations

import json

import chuan_hoa_ptb as ch
import ptb_common as pc
import pytest


def test_norm_name():
    assert pc.norm_name("ILS Y RWY 27") == "ILS Y 27"
    assert pc.norm_name("  huE   2k ") == "HUE 2K"
    assert pc.norm_name("RNP Z RWY 35L") == "RNP Z 35L"


@pytest.mark.parametrize("text,exp", [
    ("... RNAV RWY 35L/R 2750", ["35L", "35R"]),
    ("RWY 07L/R", ["07L", "07R"]),
    ("RWY 10L/10R", ["10L", "10R"]),
    ("RWY 09", ["09"]),
    ("Procedure coding 1. LOCHA 1C", []),
    (None, []),
])
def test_parse_runways(text, exp):
    assert pc.parse_runways(text) == exp


@pytest.mark.parametrize("wp,exp", [
    ("RWY27 (MAPT)", ("RW27", "MAPT")),
    ("MAPT (THR 20L)", ("RW20L", "MAPT")),
    ("THR20R (MAPT) LNAV", ("RW20R", "MAPT")),
    ("CS610 (MAPT)", ("CS610", "MAPT")),
    ("MAPT RWY 02L", ("RW02L", "MAPT")),
    ("RW35L (MAPT)", ("RW35L", "MAPT")),
    ("SDF (LNAV)", ("SDF", None)),
    ("hue", ("HUE", None)),
    (None, (None, None)),
    ("", (None, None)),
])
def test_parse_fix(wp, exp):
    fix, role, _ = pc.parse_fix(wp)
    assert (fix, role) == exp


@pytest.mark.parametrize("s,tt,exp", [
    ("126(125.0)", None, (126, 125.0)),
    ("223 (222.6)", None, (223, 222.6)),
    ("233°(232.4°)", None, (233, 232.4)),
    ("126", None, (126, None)),
    ("070", "069.1", (70, 69.1)),
    ("-", None, (None, None)),
    (None, None, (None, None)),
])
def test_parse_course(s, tt, exp):
    mag, tru, _ = pc.parse_course(s, tt)
    assert (mag, tru) == exp


def test_parse_course_truncated_flagged():
    mag, tru, why = pc.parse_course("321 (")
    assert (mag, tru) == (321, None) and why


def test_alt_types():
    at, _ = pc.parse_alt({"type": "AT", "value": 900.0, "unit": "m", "raw": "@900"}, "@900")
    assert at["lower_ft"] == at["upper_ft"] == round(900 * 3.28084)
    above, _ = pc.parse_alt({"type": "AT_OR_ABOVE", "value": 140.0, "unit": "FL", "raw": "+FL140"}, "")
    assert (above["lower_ft"], above["upper_ft"]) == (14000, None)
    assert above["src"] == {"lower": {"value": 140, "unit": "FL"}, "upper": None}
    below, _ = pc.parse_alt({"type": "AT_OR_BELOW", "value": 2450.0, "unit": "m", "raw": "-2450"}, "")
    assert (below["lower_ft"], below["upper_ft"]) == (None, 8038)
    btw, _ = pc.parse_alt({"type": "BETWEEN", "lower": 1850.0, "upper": 2450.0, "unit": "m",
                           "raw": "-2450 +1850"}, "")
    assert (btw["lower_ft"], btw["upper_ft"]) == (6070, 8038)


def test_alt_mixed_between_keeps_each_unit():
    c = {"type": "BETWEEN", "lower": 2750.0, "lower_unit": "m", "upper": 130.0, "upper_unit": "FL",
         "unit": "mixed", "raw": "-FL130 +2750"}
    a, why = pc.parse_alt(c, "")
    assert why is None
    assert a["src"]["lower"] == {"value": 2750, "unit": "m"}
    assert a["src"]["upper"] == {"value": 130, "unit": "FL"}
    assert (a["lower_ft"], a["upper_ft"]) == (9022, 13000)


def test_alt_inverted_between_and_raw_become_null():
    a, why = pc.parse_alt({"type": "BETWEEN", "lower": 9000.0, "lower_unit": "m", "upper": 110.0,
                           "upper_unit": "FL", "unit": "mixed", "raw": "-FL110 +9000"}, "")
    assert a is None and "-FL110 +9000" in why
    a, why = pc.parse_alt({"type": "RAW", "raw": "abc"}, "abc")
    assert a is None and "abc" in why
    assert pc.parse_alt(None, "–") == (None, None)
    assert pc.parse_alt(None, "+500")[1]


def test_speed_conversion():
    s, _ = pc.parse_speed({"type": "AT_OR_BELOW", "value": 425.0, "unit": "km/h", "raw": "-425"}, "-425")
    assert s["kt"] == round(425 * 0.539957) == 229
    assert s["src"] == {"value": 425, "unit": "km/h"} and "when" not in s
    assert pc.parse_speed(None, "-") == (None, None)


@pytest.mark.parametrize("title,role,rws", [
    (None, "common", []),
    ("INITIAL CLIMB", "initial_climb", []),
    ("INITIAL CLIMB RWY 25R", "initial_climb", ["25R"]),
    ("DOVIN TRANSITION", "transition", []),
    ("FROM TS616", "from_fix", []),
    ("RWY 25R", "runway", ["25R"]),
    ("INITIAL APPROACH", "initial", []),
    ("INTERMEDIATE APPROACH", "intermediate", []),
    ("FINAL APPROACH", "final", []),
    ("MISSED APPROACH", "missed", []),
    ("Speed", "unknown", []),
    ("DAN 1QARRIVAL", "unknown", []),
])
def test_segment_role(title, role, rws):
    assert pc.segment_role(title) == (role, rws)


def test_nav_and_vpa():
    assert pc.norm_nav("RNP1")[0] == "RNP 1"
    assert pc.norm_nav("RNAV1")[0] == "RNAV 1"
    assert pc.norm_nav("X") == (None, None) and pc.norm_nav("-") == (None, None)
    assert pc.norm_nav(None) == (None, None)
    assert pc.parse_vpa("-3.00°/ 15.25", "IAP") == (-3.0, 15.25, None, None, None)
    assert pc.parse_vpa("-3°", "IAP") == (-3.0, None, None, None, None)
    assert pc.parse_vpa("6.0%", "SID") == (None, None, 6.0, None, None)
    assert pc.parse_vpa("9.9%", "IAP") == (None, None, 9.9, None, None)
    assert pc.parse_vpa("-6.1%", "IAP") == (None, None, None, 6.1, None)
    assert pc.parse_vpa("5.1", "SID") == (None, None, 5.1, None, None)
    assert pc.parse_vpa("5.1", "IAP")[4]
    assert pc.parse_vpa("–", "SID") == (None, None, None, None, None)


def test_ft_and_kt_passthrough():
    a, _ = pc.parse_alt({"type": "AT_OR_ABOVE", "value": 9000.0, "unit": "ft", "raw": "+9000"}, "")
    assert (a["lower_ft"], a["src"]["lower"]) == (9000, {"value": 9000, "unit": "ft"})
    b, why = pc.parse_alt({"type": "BETWEEN", "lower": 9000.0, "lower_unit": "ft", "upper": 110.0,
                           "upper_unit": "FL", "unit": "mixed", "raw": "-FL110 +9000"}, "")
    assert why is None and (b["lower_ft"], b["upper_ft"]) == (9000, 11000)
    s, _ = pc.parse_speed({"type": "AT_OR_BELOW", "value": 230.0, "unit": "kt", "raw": "-230"}, "")
    assert s["kt"] == 230 and s["src"] == {"value": 230, "unit": "kt"}


def test_leg_dist_raw_tch_and_cg():
    base = _leg("010", "TF", "AAA", dist_km=18.1, dist_raw="9.77 NM", vpa_cg="-3.00°/ 15.25")
    leg, why = ch.build_leg(base, "IAP", 10)
    assert why is None and leg["dist_km"] == 18.1 and leg["dist_nm"] == 9.77
    assert (leg["vpa_deg"], leg["tch_m"], leg["climb_gradient_pct"]) == (-3.0, 15.25, None)
    sid, why = ch.build_leg(_leg("010", "CA", None, vpa_cg="5.1"), "SID", 10)
    assert why is None and (sid["vpa_deg"], sid["climb_gradient_pct"]) == (None, 5.1)


def test_conditions_equals_like_le():
    conds, rest = pc.parse_conditions("1 = FL140 1.5 > FL140")
    assert [(c[2], c[3], c[1]) for c in conds] == [("<=", 140, 1.0), (">", 140, 1.5)] and rest == ""
    conds, _ = pc.parse_conditions("-425 ≤ FL140\n-445 > FL140")
    assert [c[2] for c in conds] == ["<=", ">"]


# ---------------------------------------------------------------- end-to-end tong hop

def _leg(serial, path, wp, **kw):
    base = {"serial": serial, "path": path, "wp": wp, "flyover": False, "course": None,
            "true_track": None, "dist_km": None, "turn": None, "alt": None, "speed": None,
            "alt_raw": "–", "speed_raw": "–", "vpa_cg": "–", "nav": "RNP 1"}
    base.update(kw)
    return base


def _make_input(tmp_path, time_hdr="Time (min)", time_raw="1 ≤ FL140 1.5 > FL140"):
    d = tmp_path / "in" / "VVXX"
    d.mkdir(parents=True)
    legs = [
        _leg("010", "IF", "AAA", alt={"type": "AT_OR_ABOVE", "value": 2750.0, "unit": "m", "raw": "+2750"},
             alt_raw="+2750", nav="RNP1"),
        _leg("020", "TF", "RWY27 (MAPT)", course="126(125.0)", dist_km=18.52,
             alt={"type": "BETWEEN", "lower": 2750.0, "lower_unit": "m", "upper": 130.0,
                  "upper_unit": "FL", "unit": "mixed", "raw": "-FL130 +2750"}, alt_raw="-FL130\n+2750",
             speed={"type": "AT_OR_BELOW", "value": 425.0, "unit": "km/h", "raw": "-425"},
             speed_raw="-425", vpa_cg="-3.00°/ 15.25", nav="RNP 1"),
    ]
    proc = [{"procedure_name": "ils y rwy 27", "kind": "IAP", "runway": "", "runways": [],
             "page_file": "P1", "page_files": ["P1"], "code": "", "date": "20 APR 2023",
             "chart": "CHART RWY 27", "segments": [{"title": None, "page_file": "P1", "legs": legs}],
             "legs": legs}]
    hold = [{"fix": "AAA", "inbound": "230(229.2)", "magvar": "+1", "time_raw": time_raw, "turn": "R",
             "alt": {"type": "AT_OR_ABOVE", "value": 100.0, "unit": "FL", "raw": "+FL100"},
             "speed": {"type": "RAW", "raw": "-425 ≤ FL140 -445 > FL140"}, "alt_raw": "+FL100",
             "speed_raw": "-425 ≤ FL140\n-445 > FL140", "nav": "RNP 1", "page_file": "P1", "code": "",
             "chart": "x", "kind": "STAR"}]
    wps = {"AAA": {"lat": 16.50025, "lon": 108.10025, "src": "P1", "label": "AAA"}}
    byp = {"P1": {"AAA": {"lat": 16.50025, "lon": 108.10025, "label": "AAA"}}}
    tables = [[["Holding Fix", "Inbound", "Magnetic Variation", time_hdr]]]
    for name, obj in (("procedures", proc), ("holdings", hold), ("waypoints", wps),
                      ("waypoints_by_page", byp), ("P1.tables", tables)):
        (d / f"{name}.json").write_text(json.dumps(obj), encoding="utf-8")
    return tmp_path / "in"


def test_end_to_end_and_determinism(tmp_path):
    inp = _make_input(tmp_path)
    doc1, info1 = ch.process_airport("VVXX", inp, "2026-10-29T00:00:00Z")
    doc2, _ = ch.process_airport("VVXX", inp, "2026-10-29T00:00:00Z")
    assert ch.dump(doc1) == ch.dump(doc2)
    p = doc1["procedures"][0]
    assert p["id"] == "VVXX/IAP/ILS Y 27" and p["runways"] == ["27"] and p["nav_spec"] == "RNP 1"
    assert p["can_xac_nhan"] is False
    leg = p["segments"][0]["legs"][1]
    assert (leg["fix"], leg["fix_role"], leg["course_mag"], leg["course_true"]) == ("RW27", "MAPT", 126, 125.0)
    assert leg["dist_nm"] == 10.0 and leg["vpa_deg"] == -3.0 and leg["speed"]["kt"] == 229
    assert leg["raw"]["alt"] == "-FL130\n+2750"
    assert "Fix khong co toa do" not in " ".join(p.get("ghi_chu", []))
    h = doc1["holdings"][0]
    assert h["id"] == "VVXX/HOLDING/AAA" and h["inbound_mag"] == 230 and h["inbound_true"] == 229.2
    assert h["leg_time_min"] == [{"value": 1, "when": {"fl_op": "<=", "fl": 140}},
                                 {"value": 1.5, "when": {"fl_op": ">", "fl": 140}}]
    assert [s["when"]["fl_op"] for s in h["speed"]] == ["<=", ">"] and h["procedures"] == [p["id"]]
    assert h["can_xac_nhan"] is False
    assert info1["stats"]["can_xac_nhan"] == 0
    assert doc1["waypoints"]["AAA"]["precision_s"] == 0.1


def test_holding_seconds_header_converted(tmp_path):
    inp = _make_input(tmp_path, "Time (s)", "60 ≤ FL140 90 > FL140")
    doc, _ = ch.process_airport("VVXX", inp, "t")
    assert [t["value"] for t in doc["holdings"][0]["leg_time_min"]] == [1, 1.5]


def test_holding_unit_unknown_not_guessed(tmp_path):
    inp = _make_input(tmp_path, "Something", "90")
    doc, info = ch.process_airport("VVXX", inp, "t")
    h = doc["holdings"][0]
    assert h["leg_time_min"] == [] and h["can_xac_nhan"] and "P1" in h["ly_do"]
    assert any(i["id"] == h["id"] for i in info["items"])


def test_holding_equals_flagged(tmp_path):
    inp = _make_input(tmp_path, time_raw="1 = FL140 1.5 > FL140")
    doc, _ = ch.process_airport("VVXX", inp, "t")
    h = doc["holdings"][0]
    assert h["leg_time_min"][0]["when"]["fl_op"] == "<=" and h["can_xac_nhan"]


def test_precision_s():
    assert pc.precision_s(16.559722, 108.973056) == 1
    assert pc.precision_s(16.50025, 108.10025) == 0.1
