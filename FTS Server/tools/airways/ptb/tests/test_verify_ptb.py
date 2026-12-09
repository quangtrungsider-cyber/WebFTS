"""Test ham thuan cua _verify_ptb_canonical.py: bo doc o tho, don vi, quy doi."""

import _verify_ptb_canonical as v


def test_la_chang_va_holding():
    assert v.is_leg_row(["010", "TF", "HUE", "-"])
    assert v.is_leg_row(["", "TF", "SAGUL"])  # serial rong: o khong-rong dau la TF
    assert v.is_leg_row(["IF", "CR201", "-"])  # bang khong co cot serial
    assert not v.is_leg_row([None, None, "+1500"])  # hang noi tiep cua cua so BETWEEN
    assert not v.is_leg_row(["HUE", "126(125.0)", "+1", "1", "R"])
    assert v.is_holding_row(["HUE", "126(125.0)", "+1", "1", "R"])
    assert v.is_holding_row(["CR201", "Y", "290\u00b0(288.9\u00b0)", "0", "x"])
    assert v.is_holding_row(["TUNBI", "Y", "001", "360.0", "+1"])
    assert v.huong_vao(["TUNBI", "Y", "001", "360.0"]) == 1


def test_dau_alt_m():
    assert v.derive_alt("+2750", "m") == {
        "type": "AT_OR_ABOVE",
        "lower_ft": 9022,
        "upper_ft": None,
    }
    assert v.derive_alt("-2450", "m")["type"] == "AT_OR_BELOW"
    assert v.derive_alt("-2450", "m")["upper_ft"] == 8038
    d = v.derive_alt("@790", "m")
    assert d == {"type": "AT", "lower_ft": 2592, "upper_ft": 2592}
    assert v.derive_alt("790", "m")["type"] == "AT"


def test_alt_fl_va_hon_hop():
    assert v.derive_alt("- FL110", "m")["upper_ft"] == 11000
    assert v.derive_alt("+FL130", "m")["lower_ft"] == 13000
    d = v.derive_alt("-FL130\n+2750", "m")
    assert d == {"type": "BETWEEN", "lower_ft": 9022, "upper_ft": 13000}
    d = v.derive_alt("-2450 +1850", "m")
    assert d["type"] == "BETWEEN" and d["lower_ft"] == 6070 and d["upper_ft"] == 8038


def test_alt_ft_giu_nguyen():
    assert v.derive_alt("+3000", "ft")["lower_ft"] == 3000


def test_alt_khong_rang_buoc_va_loi():
    assert v.derive_alt("-", "m") is None
    assert v.derive_alt("\u2013", "m") is None
    assert v.derive_alt("", "m") is None
    assert v.derive_alt("+1000 +2000", "m") == "ERR"


def test_toc_do():
    assert v.derive_speed("-425", "km/h") == {"type": "AT_OR_BELOW", "kt": 229}
    assert v.derive_speed("- 465", "km/h") == {"type": "AT_OR_BELOW", "kt": 251}
    assert v.derive_speed("-250", "kt") == {"type": "AT_OR_BELOW", "kt": 250}
    assert v.derive_speed("-", "km/h") is None


def test_don_vi_tu_tieu_de():
    assert v.unit_alt("Altitude (m)") == "m"
    assert v.unit_alt("Altitude\n(FT)") == "ft"
    assert v.unit_alt("Altitude (FFT)") == "ft"
    assert v.unit_speed("Speed limit (km/h)") == "km/h"
    assert v.unit_speed("Speed limit (KT)") == "kt"


def test_header_tach_nhieu_hang():
    row = [
        "Serial",
        "Path",
        "Waypoint",
        "Fly-",
        "Course",
        None,
        "Mag",
        "Dist",
        "Turn",
        "Altitude",
        None,
        None,
    ]
    nxt = [[None] * 9 + ["(m)", "(km/h)", None]]
    h = v.Header(row, nxt)
    assert (h.alt, h.speed) == (9, 10)
    assert h.u_alt == "m"
    assert h.cols(12) == (9, 10)
    assert h.cols(11) == (8, 9)  # hang du lieu thieu mot cot: neo tu ben phai


def test_la_tieu_de_chang():
    assert v.la_tieu_de_chang(["Serial", "Path", "Altitude\n(m)"])
    assert v.la_tieu_de_chang(["RCMD.PATH", "FIX ID", "ALTITUDE\n(M)"])
    assert not v.la_tieu_de_chang(["Holding Fix", "Inbound", "Altitude\n(m)"])


def test_mau_thuan_nguon():
    t = {"type": "BETWEEN", "lower_ft": 13000, "upper_ft": 7054}
    assert v.mau_thuan_nguon(t, None)
    assert not v.mau_thuan_nguon(t, {"type": "AT"})
    assert not v.mau_thuan_nguon({"type": "AT"}, None)


def test_kiem_chang_khop_va_lech():
    hdr = v.Header(
        [
            "Serial",
            "Path",
            "Wpt",
            "Fly",
            "Crs",
            "Mag",
            "Dist",
            "Turn",
            "Altitude (m)",
            "Speed (km/h)",
            "Nav",
        ],
        [],
    )
    row = [
        "020",
        "TF",
        "HINTA",
        "-",
        "126(125.0)",
        "+1",
        "45.27",
        "-",
        "+2750",
        "-420",
        "R",
    ]
    rec = {"row": row, "next": None, "hdr": hdr}
    leg = {
        "seq": 20,
        "path_terminator": "TF",
        "fix": "HINTA",
        "raw": {"fix": "HINTA"},
        "alt": {"type": "AT_OR_ABOVE", "lower_ft": 9022, "upper_ft": None},
        "speed": {"type": "AT_OR_BELOW", "kt": 227},
    }
    assert v.kiem_chang([rec], leg)[0] == "khop"
    leg_sai = dict(leg, alt={"type": "AT_OR_ABOVE", "lower_ft": 9000, "upper_ft": None})
    assert v.kiem_chang([rec], leg_sai)[0] == "lech"
    leg_none = dict(leg, alt=None, speed=None)
    assert v.kiem_chang([rec], leg_none)[0] == "lech"  # canonical bo sot rang buoc
    assert v.kiem_chang([], leg)[0] == "khong_thay"


def test_cell_noi_tiep_cua_cua_so_between():
    hdr = v.Header(["Serial", "Path", "Wpt", "Altitude (m)", "Speed (km/h)"], [])
    row = ["010", "TF", "SAGUL", "-FL100", "-"]
    nxt = [None, None, None, "+6000", None]
    rec = {"row": row, "next": nxt, "hdr": hdr}
    at, _st, _ua, _us = v.cell_pair(rec)
    assert v.derive_alt(at, "m")["type"] == "BETWEEN"
