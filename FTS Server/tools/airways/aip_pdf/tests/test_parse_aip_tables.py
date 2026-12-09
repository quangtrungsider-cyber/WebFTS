"""Unit test cho parse_aip_tables.py -- du lieu tong hop (list of list of str nhu pdfplumber), khong dung PDF."""
import pytest

import parse_aip_tables as pat

BAD = "�"  # ky tu loi font


# ------------------------------------------------------------------ 1. constraint()

@pytest.mark.parametrize("cell,typ,val,unit", [
    ("+1850", "AT_OR_ABOVE", 1850, "m"),
    ("-2450", "AT_OR_BELOW", 2450, "m"),
    ("@1350", "AT", 1350, "m"),
    ("1350", "AT", 1350, "m"),
    ("+FL140", "AT_OR_ABOVE", 140, "FL"),
])
def test_constraint_don(cell, typ, val, unit):
    c = pat.constraint(cell, "m")
    assert c["type"] == typ and c["value"] == val and c["unit"] == unit


def test_constraint_between_m():
    c = pat.constraint("-2450 +1850", "m")
    assert (c["type"], c["lower"], c["upper"], c["unit"]) == ("BETWEEN", 1850, 2450, "m")


def test_constraint_between_fl():
    c = pat.constraint("-FL150 +FL140", "m")
    assert (c["type"], c["lower"], c["upper"], c["unit"]) == ("BETWEEN", 140, 150, "FL")


def test_constraint_hai_dong_trong_mot_o():
    c = pat.constraint("+300\n-1500", "m")
    assert (c["type"], c["lower"], c["upper"]) == ("BETWEEN", 300, 1500)


@pytest.mark.parametrize("cell", ["–", "-", "", None, BAD])
def test_constraint_rong_la_none(cell):
    assert pat.constraint(cell, "m") is None


def test_constraint_unit_default_speed():
    c = pat.constraint("-425", "km/h")
    assert c["type"] == "AT_OR_BELOW" and c["value"] == 425 and c["unit"] == "km/h"


def test_constraint_khong_hieu_giu_raw():
    c = pat.constraint("+1500 (see note)", "m")
    assert c["type"] == "RAW" and c["raw"] == "+1500 (see note)"


def test_constraint_mixed_unit_hanh_vi_thuc():
    c = pat.constraint("-2450 +FL100", "m")
    assert (c["lower"], c["lower_unit"], c["upper"], c["upper_unit"]) == (100, "FL", 2450, "m")


# ------------------------------------------------------------------ 2. is_dash()

@pytest.mark.parametrize("s", ["-", "–", "—", "", BAD * 2])
def test_is_dash_true(s):
    assert pat.is_dash(s)


def test_is_dash_false():
    assert not pat.is_dash("+1500")


# ------------------------------------------------------------------ 3. header_rows / col_index

def _hdr3():
    e = [""] * 11
    return [
        ["Serial", "Path", "Waypoint", "Fly-", "Course/Track", "Magnetic", "Distance", "Turn", "Altitude", "Speed", ""],
        e[:10] + ["Nav Spec"],
        ["number", "Descriptor", "Identifier", "over", "°M(°T)", "Variation", "(km)", "Direction", "(m)", "(km/h)", ""],
        list(e),
    ]


def test_header_3_hang():
    rows = _hdr3() + [["1", "IF", "DADEM", "", "", "", "", "", "", "", ""]]
    # hang du lieu phai co o khac rong sau 3 o dau
    rows[-1][10] = "RNAV 1"
    assert pat.header_rows(rows) == (0, 4)
    idx = pat.col_index(rows, 0, 4)
    assert idx == {"serial": 0, "path": 1, "wp": 2, "flyover": 3, "course": 4, "magvar": 5,
                   "dist": 6, "turn": 7, "alt": 8, "speed": 9, "nav": 10,
                   "_units": {"alt": "m", "dist": "km", "speed": "km/h"}}


def test_header_vvts_khong_serial():
    rows = [
        ["Rcmd.Path\nTeminator", "Fix ID\n(Wpt\nName)", "Fly-\nOver", "Distance\n(KM)", "Track", "", "Turn\nDirection",
         "Altitude\n(M)", "Speed\nLimit\n(IAS)", "Ver\nAngle", "Nav Spec"],
        ["", "", "", "", "Mag\nTrack", "True\nTrack", "", "", "", "", ""],
        ["IF", "SAMDU", "-", "-", "-", "", "-", "-1500", "-425", "-", "RNP APCH"],
    ]
    assert pat.header_rows(rows) == (0, 2)
    idx = pat.col_index(rows, 0, 2)
    assert "serial" not in idx
    assert (idx["path"], idx["wp"], idx["dist"], idx["course"], idx["true_track"],
            idx["alt"], idx["speed"], idx["vpa_cg"], idx["nav"]) == (0, 1, 3, 4, 5, 7, 8, 9, 10)


def test_header_holding_va_waypoint_la_none():
    holding = [["Holding Fix", "Inbound\nCourse", "Time (s)", "Turn", "Altitude"], ["BITIS", "029", "90", "L", "+2450"]]
    wpt = [["Waypoint", "Coordinates"], ["BITIS", "10°35'03\"N 106°00'25\"E"]]
    assert pat.header_rows(holding) is None
    assert pat.header_rows(wpt) is None


# ------------------------------------------------------------------ 4. parse_leg_table

HDR = ["Serial number", "Path Descriptor", "Waypoint Identifier", "Fly-over", "Course", "Magnetic Variation",
       "Distance (km)", "Turn Direction", "Altitude (m)", "Speed (km/h)", "Nav Spec"]
IDX = {"serial": 0, "path": 1, "wp": 2, "flyover": 3, "course": 4, "magvar": 5,
       "dist": 6, "turn": 7, "alt": 8, "speed": 9, "nav": 10}


def leg(serial, path, wp, fly="", course="-", dist="-", turn="-", alt="", speed="", nav="RNAV 1"):
    return [serial, path, wp, fly, course, "", dist, turn, alt, speed, nav]


def title(t):
    return [t] + [""] * 10


def run(rows, h1=1):
    rep = []
    return pat.parse_leg_table(rows, IDX, h1, rep, "T"), rep


def test_hai_chuoi_co_tieu_de():
    rows = [HDR,
            title("MEVON 2E DEPARTURE"),
            leg("010", "IF", "MEVON", "Y", "-", "-", "-", "", ""),
            leg("020", "TF", "DOVIN", "", "270", "12.5", "L", "+300", "-425"),
            leg("030", "TF", "ABCDE", "", "270", "8", "-", "-FL150 +FL140", ""),
            title("DOVIN TRANSITION"),
            leg("010", "IF", "DOVIN"),
            leg("020", "TF", "XYZAB", dist="3.1", alt="@1350")]
    seqs, _ = run(rows)
    assert [t for t, _ in seqs] == ["MEVON 2E DEPARTURE", "DOVIN TRANSITION"]
    l0 = seqs[0][1]
    assert [l["serial"] for l in l0] == ["010", "020", "030"]
    assert l0[0]["flyover"] is True and l0[0]["wp"] == "MEVON" and l0[0]["dist_km"] is None
    assert l0[1]["dist_km"] == 12.5 and isinstance(l0[1]["dist_km"], float)
    assert l0[1]["turn"] == "L" and l0[1]["path"] == "TF"
    assert l0[1]["alt"]["type"] == "AT_OR_ABOVE" and l0[1]["alt"]["value"] == 300
    assert l0[1]["speed"] == {"type": "AT_OR_BELOW", "value": 425, "unit": "km/h", "raw": "-425"}
    assert l0[2]["alt"]["type"] == "BETWEEN" and l0[2]["alt"]["unit"] == "FL"
    l1 = seqs[1][1]
    assert [l["serial"] for l in l1] == ["010", "020"]
    assert l1[1]["alt"]["type"] == "AT" and l1[1]["alt"]["value"] == 1350 and l1[1]["dist_km"] == 3.1


def test_hang_tiep_noi_chi_co_o_do_cao():
    # hang tiep noi chi co mot o '-1500' o cot altitude (khong path, khong so thu tu)
    rows = [HDR,
            title("MEVON 2E DEPARTURE"),
            leg("010", "IF", "MEVON"),
            leg("020", "TF", "DOVIN", dist="5", alt="+300"),
            ["", "", "", "", "", "", "", "", "-1500", "", ""],
            leg("030", "TF", "ABCDE", dist="4")]
    seqs, _ = run(rows)
    legs = seqs[0][1]
    assert len(legs) == 3
    assert legs[1]["alt"]["type"] == "BETWEEN"
    assert (legs[1]["alt"]["lower"], legs[1]["alt"]["upper"]) == (300, 1500)


def test_hang_tiep_noi_nhieu_o():
    # hang tiep noi con co o khac (nav) nen khong bi nham thanh tieu de
    rows = [HDR,
            leg("1", "IF", "MEVON"),
            leg("2", "TF", "DOVIN", dist="5", alt="+300"),
            ["", "", "", "", "", "", "", "", "-1500", "", "RNAV 1"]]
    seqs, _ = run(rows)
    alt = seqs[0][1][1]["alt"]
    assert alt["type"] == "BETWEEN" and (alt["lower"], alt["upper"]) == (300, 1500)


def test_tieu_de_dat_truoc_header_theo_dung_bo_cuc_user():
    # title -> header -> legs: header_rows/col_index/parse_leg_table noi tiep nhau (tieu de truoc header duoc giu qua h0)
    rows = [title("MEVON 2E DEPARTURE")] + _hdr3() + [leg("010", "IF", "MEVON"), leg("020", "TF", "DOVIN", dist="2")]
    h0, h1 = pat.header_rows(rows)
    idx = pat.col_index(rows, h0, h1)
    seqs = pat.parse_leg_table(rows, idx, h1, [], "T", h0)
    assert seqs[0][0] == "MEVON 2E DEPARTURE"
    assert len(seqs[0][1]) == 2


def test_header_lap_giua_bang_bi_bo_qua():
    rows = [HDR,
            leg("1", "IF", "AAAAA"),
            leg("2", "TF", "BBBBB", dist="1"),
            HDR,
            leg("3", "TF", "CCCCC", dist="2")]
    seqs, _ = run(rows)
    assert len(seqs) == 1
    assert [l["wp"] for l in seqs[0][1]] == ["AAAAA", "BBBBB", "CCCCC"]


def test_serial_quay_lai_khong_tieu_de_tao_chuoi_moi():
    rows = [HDR,
            leg("1", "IF", "AAAAA"), leg("2", "TF", "BBBBB", dist="1"), leg("3", "TF", "CCCCC", dist="1"),
            leg("1", "IF", "DDDDD"), leg("2", "TF", "EEEEE", dist="1")]
    seqs, _ = run(rows)
    assert len(seqs) == 2
    assert [l["wp"] for l in seqs[0][1]] == ["AAAAA", "BBBBB", "CCCCC"]
    assert [l["wp"] for l in seqs[1][1]] == ["DDDDD", "EEEEE"]
    assert seqs[0][0] is None and seqs[1][0] is None


def test_serial_1_2_chu_so():
    rows = [HDR, leg("1", "IF", "AAAAA"), leg("12", "TF", "BBBBB", dist="1")]
    seqs, _ = run(rows)
    assert len(seqs) == 1 and [l["serial"] for l in seqs[0][1]] == ["1", "12"]


def test_ky_tu_loi_font_la_rong():
    rows = [HDR, leg("1", "TF", BAD, course=BAD, dist=BAD, turn=BAD, alt=BAD, speed=BAD)]
    seqs, _ = run(rows)
    l = seqs[0][1][0]
    assert l["wp"] is None and l["course"] is None and l["dist_km"] is None and l["turn"] is None
    assert l["alt"] is None and l["speed"] is None


# ------------------------------------------------------------------ 5. name_from_title / names_in_text

@pytest.mark.parametrize("t,kind,exp", [
    ("MEVON 2E DEPARTURE", "SID", "MEVON 2E"),
    ("1. RNP 1 RWY 27: HUTRO ONE ECHO DEPARTURE (HUTRO 1E)", "SID", "HUTRO 1E"),
    ("NAKHA1A", "STAR", "NAKHA 1A"),
    ("RG 1A TRANSITION", "SID", None),
    ("INITIAL APPROACH", "IAP", None),
    ("FROM TS812", "IAP", None),
    ("INITIAL CLIMB RWY 07R", "SID", None),
    ("ILS Y RWY 27", "IAP", "ILS Y 27"),
    (None, "SID", None),
])
def test_name_from_title(t, kind, exp):
    assert pat.name_from_title(t, kind) == exp


def test_names_in_text_iap():
    txt = "AD 2.24-11a\nAPPROACH HEIGHTS RELATED TO ILS U RWY 09\nsomething else"
    assert pat.names_in_text(txt, "IAP") == ["ILS U 09"]


def test_names_in_text_sid_va_bo_trung():
    txt = "MEVON 2E DEPARTURE\nMEVON 2E DEPARTURE\nNAKHA1A\n"
    assert pat.names_in_text(txt, "SID") == ["MEVON 2E", "NAKHA 1A"]


# ------------------------------------------------------------------ 6. kind_from

@pytest.mark.parametrize("mid,text,exp", [
    ("8b", "", "SID"), ("9a", "", "STAR"), ("11k", "", "IAP"),
    ("", "STANDARD ARRIVAL CHART", "STAR"),
    ("", "STANDARD DEPARTURE CHART", "SID"),
    ("", "something", "IAP"),
])
def test_kind_from(mid, text, exp):
    assert pat.kind_from(mid, text) == exp


# ------------------------------------------------------------------ 7. parse_holding

def test_parse_holding():
    rows = [["Holding Fix", "Inbound\nCourse\n°", "Magnetic\nVariati", "Time (s)", "Turn\nDirection",
             "Altitude\n(m)", "Speed limit\n(km/", "Nav Spec"],
            ["BITIS", "029 (028.0)", "+1", "90", "L", "- FL200\n+2450", "-425", "RNAV 1"]]
    rep = []
    out = pat.parse_holding(rows, rep, "T")
    assert len(out) == 1 and rep == []
    h = out[0]
    assert h["fix"] == "BITIS" and h["turn"] == "L" and h["inbound"] == "029 (028.0)" and h["nav"] == "RNAV 1"
    a = h["alt"]
    assert a["type"] == "BETWEEN" and a["unit"] == "mixed"
    assert (a["lower"], a["lower_unit"], a["upper"], a["upper_unit"]) == (2450, "m", 200, "FL")
    assert (h["speed"]["type"], h["speed"]["value"], h["speed"]["unit"]) == ("AT_OR_BELOW", 425, "km/h")


# ------------------------------------------------------------------ 8. DMS_RE / dms()

@pytest.mark.parametrize("s,lat,lon", [
    ("10°35'03.000”N 106°00'25.000”E", 10.584167, 106.006944),
    ("10°23'21.6''N 104°12'48.2''E", 10.389333, 104.213389),
    ("13°26'31\"N 109°12'55\"E", 13.441944, 109.215278),
])
def test_dms(s, lat, lon):
    m = pat.DMS_RE.search(s)
    assert m is not None
    la, lo = pat.dms(m)
    assert la == pytest.approx(lat, abs=1e-4)
    assert lo == pytest.approx(lon, abs=1e-4)


def test_dms_nam_tay_nam_ban_cau():
    m = pat.DMS_RE.search("10°00'00\"S 020°00'00\"W")
    assert pat.dms(m) == (-10.0, -20.0)


def test_constraint_dong_gach_truoc_rang_buoc():
    # VVCT MOXEB 1H / ENPAS 1H: o "-" cua hang chinh + hang tiep noi "-1850" (AIP in hai dong)
    c = pat.constraint("-" + "\n" + "-1850", "m")
    assert c == {"type": "AT_OR_BELOW", "value": 1850.0, "unit": "m", "raw": "-1850"}
    assert pat.constraint("-" + "\n" + "-", "m") is None


HDR_FT = [["Serial\nnumber", "Path\nDescriptor", "Waypoint\nIdentifier", "Fly-\nover", "Course\n°M(°T)",
           "Magnetic\nVariation", "Distance\n(NM)", "Turn\nDirection", "Altitude\n(FT)", "Speed\nlimit\n(KT)",
           "Min CG\n(%)", "Nav Spec"]]


def test_don_vi_ft_nm_kt_tu_tieu_de():
    # VVDL in ft / NM / kt (AD2-VVDL-9-6): "-FL110 +9000" la cua so 9000 ft .. FL110, KHONG phai 9000 m
    rows = HDR_FT + [["010", "CF", "DL209", "–", "088(087.0)", "+1", "–", "–", "–", "–", "4.2", "RNP 1"],
                     ["030", "TF", "KILEN", "–", "333(331.6)", "+1", "9.77", "–", "-FL110\n+9000", "-210", "4.2", "RNP 1"]]
    h0, h1 = pat.header_rows(rows)
    idx = pat.col_index(rows, h0, h1)
    assert idx["_units"] == {"alt": "ft", "dist": "NM", "speed": "kt"}
    seqs = pat.parse_leg_table(rows, idx, h1, [], "AD2-VVDL-9-6_x", h0)
    leg = seqs[0][1][1]
    assert leg["alt"] == {"type": "BETWEEN", "lower": 9000.0, "upper": 110.0, "lower_unit": "ft", "upper_unit": "FL",
                          "unit": "mixed", "raw": "-FL110 +9000"}
    assert leg["speed"] == {"type": "AT_OR_BELOW", "value": 210.0, "unit": "kt", "raw": "-210"}
    assert leg["dist_km"] == 18.09 and leg["dist_raw"] == "9.77 NM"


def test_tieu_de_bi_cat_van_nhan_cot():
    # VVCR AD2-VVCR-11-6: pdfplumber cat 'Waypoint Identifier' thanh 'Waypoin / Identi' + 't Fly- / over',
    # 'Course/Trac', 'k Magnetic', 'Distanc', 'e Turn'
    rows = [["Serial\nnumber", "Path\nDescripto", "Waypoin\nIdenti", "t Fly-\nover", "Course/Trac\n°M",
             "k Magnetic\nVar", "Distanc\n(km)", "e Turn\nDirecti", "Altitude\n(m)", "Speed\n(km/h)", "VPA/TCH", "Nav\nSpec"],
            ["1", "IF", "HUNTA", "-", "-", "0°45’W", "-", "-", "FL120", "-", "-", "RNP 1"],
            ["2", "TF", "CR026", "-", "233°(232.4°)", "0°45’W", "21.8", "-", "+2750", "-", "-", "RNP 1"]]
    h0, h1 = pat.header_rows(rows)
    idx = pat.col_index(rows, h0, h1)
    assert idx["wp"] == 2 and idx["flyover"] == 3 and idx["course"] == 4 and idx["magvar"] == 5
    assert idx["dist"] == 6 and idx["turn"] == 7 and idx["_units"] == {"alt": "m", "dist": "km", "speed": "km/h"}
    legs = pat.parse_leg_table(rows, idx, h1, [], "x", h0)[0][1]
    assert [lg["wp"] for lg in legs] == ["HUNTA", "CR026"] and legs[1]["dist_km"] == 21.8


def test_speed_ias_km_h_khong_phai_kt():
    assert pat.header_units(["altitude (m)", "distance (km)", "speed limit (ias) km/h"]) == {"alt": "m", "dist": "km", "speed": "km/h"}
    assert pat.header_units(["altitude (fft)", "distance (nm)", "speed limit (kt)"]) == {"alt": "ft", "dist": "NM", "speed": "kt"}
    assert pat.header_units(["altitude", "distance", "speed"]) == {"alt": "m", "dist": "km", "speed": "km/h"}


def test_names_in_text_dau_moc_transition():
    lines = ["1. RNP 1 RWY 02L/R: COTUN TWO ALPHA ARRIVAL (COTUN 2A)", "Serial Path", "KAMGO 1A TRANSITION",
             "Serial", "VEPAM 1A TRANSITION", "2. RNP 1 RWY 02L/R: HUNTA TWO ALPHA ARRIVAL (HUNTA 2A)"]
    txt = "\n".join(lines)
    assert pat.names_in_text(txt, "STAR") == ["COTUN 2A", "KAMGO 1A TRANSITION", "VEPAM 1A TRANSITION", "HUNTA 2A"]
    assert pat.name_from_title("KAMGO 1A TRANSITION", "STAR") is None


def test_title_in_row_bo_manh_tieu_de_cot():
    assert pat.title_in_row(["Speed", None, None, None]) is None
    assert pat.title_in_row(["Nav Spec", "", ""]) is None
    assert pat.title_in_row(["KAMSU 1H TRANSITION", "", ""]) == "KAMSU 1H TRANSITION"


def test_names_in_text_iap_approach_before_rwy():
    # VVPB AD2-VVPB-13-10 (dinh dang 2021): ten PTB co chu APPROACH truoc RWY
    assert pat.names_in_text("1. RNP Z APPROACH RWY 09 FROM PB093" + chr(10) + "2. RNP Z APPROACH RWY 09 FROM HUTRO", "IAP") == ["RNP Z 09"]
    # 'MISSED APPROACH RWY 20L' la tieu de DOAN cua PTB hien tai, khong duoc sinh ten moi
    assert pat.names_in_text("4. ILS Y MISSED APPROACH RWY 20L", "IAP") == []
    assert pat.names_in_text("2. ILS Z MISSED APPROACH PROCEDURE RWY 02L", "IAP") == []
