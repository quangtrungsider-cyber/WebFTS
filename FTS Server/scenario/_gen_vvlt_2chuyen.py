"""Sinh kich ban VVLT-2CHUYEN-23R23L (tat dinh, seed co dinh).

Hai chuyen tai Long Thanh, cau hinh LT2_C2_23R_ARR_23L_DEP:
  HVN1230 (A359)  ha canh 23R theo STAR DOVIN 9P + IAP RNP Z RWY23R
                  roi lan ve ben 2 theo hanh lang ROUTE_ARR_23R_RET2_WEAR_T1
  HVN1231 (A359)  day lui khoi ben 3, lan ra 23L theo ROUTE_DEP_23L_T1_D28_B1
                  roi cat canh theo SID PTH 9M

KHONG go tay mot toa do nao: moi diem deu doc tu
  - FTS Server/.../airports/VVLT/routing_network.json   (nut/canh/hanh lang/ben do)
  - WebATM/static/data/vatm_kmz/procedures_by_airport/vatm_procedures_VVLT.geojson
  - FTS Server/bluesky/resources/performance/BADA/A359__.OPF  (Vstall de tinh toc do chay da)
va quy tac o vvlt_2chuyen_rules.json.

Chay:  .venv/Scripts/python.exe "FTS Server/scenario/_gen_vvlt_2chuyen.py"
"""
from __future__ import annotations

import json
import math
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, REPO)

from WebATM.server.taxi_kinematics import integrate_path  # noqa: E402

TEN = "VVLT-2CHUYEN-23R23L"
RULES = os.path.join(HERE, "vvlt_2chuyen_rules.json")
NET = os.path.join(REPO, "FTS Server", "data", "aerodrome_layout", "datasets",
                   "vietnam_kml_layout", "normalized", "airports", "VVLT", "routing_network.json")
PROC = os.path.join(REPO, "WebATM", "static", "data", "vatm_kmz",
                    "procedures_by_airport", "vatm_procedures_VVLT.geojson")
BADA = os.path.join(REPO, "FTS Server", "bluesky", "resources", "performance", "BADA")

# Nhip MOVE 0,5 s -- theo kich ban tham chieu moi nhat TSN-2CAP-25LR (commit
# 8ce3ca4 "nhip MOVE 0,5s cho chuyen dong lan muot"), chat hon muc 2 s cua
# huong dan: khe thoi gian cang nho thi engine cang it co co hoi bay tu do.
DT_MOVE = 0.5

# Phanh khi chay xa tren duong CHC. Mac dinh 0,5 m/s2 cua taxi_kinematics la
# gia tri LAN, khong du de ha tu 145 kt ve 45 kt trong 2 050 m (can ~4 650 m).
DEC_ROLLOUT = 1.5
DEC_TAXI = 0.5

FT_PER_M = 1 / 0.3048
NM_M = 1852.0


def doc(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def alt_ft(raw):
    """'+FL130' -> 13000 | '@7000' -> 7000 | '-6000' -> 6000 | None -> None."""
    if raw in (None, "", "None"):
        return None
    s = str(raw).lstrip("+-@").strip()
    if s.upper().startswith("FL"):
        return float(s[2:]) * 100.0
    return float(s)


def alt_chang(pr, co):
    """Cao do diem cuoi mot chang: uu tien bang ma hoa (alt_raw); neu bang khong
    ghi (LT800/LT801 cua PTH 9M) thi lay cao do cua chinh duong 3D trong KMZ --
    van la so lieu cong bo, khong phai bia."""
    a = alt_ft(pr.get("alt_raw"))
    if a is not None:
        return a, "bang ma hoa"
    p = co[-1]
    if len(p) >= 3 and p[2] is not None:
        return round(p[2] * FT_PER_M, 0), "duong 3D KMZ"
    raise SystemExit(f"[LOI] chang toi {pr.get('end_fix')} khong co cao do o ca hai nguon")


def spd_kt(raw):
    if raw in (None, "", "None"):
        return None
    return float(str(raw).lstrip("+-@").strip())


def haversine(a, b):
    R = 6371000.0
    p1, p2 = math.radians(a[1]), math.radians(b[1])
    dp = math.radians(b[1] - a[1])
    dl = math.radians(b[0] - a[0])
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


def brg(a, b):
    p1, p2 = math.radians(a[1]), math.radians(b[1])
    dl = math.radians(b[0] - a[0])
    y = math.sin(dl) * math.cos(p2)
    x = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    return (math.degrees(math.atan2(y, x)) + 360.0) % 360.0


def diem_xa(a, d_m, bearing):
    R = 6371000.0
    p1, l1, th = math.radians(a[1]), math.radians(a[0]), math.radians(bearing)
    p2 = math.asin(math.sin(p1) * math.cos(d_m / R) + math.cos(p1) * math.sin(d_m / R) * math.cos(th))
    l2 = l1 + math.atan2(math.sin(th) * math.sin(d_m / R) * math.cos(p1),
                         math.cos(d_m / R) - math.sin(p1) * math.sin(p2))
    return [math.degrees(l2), math.degrees(p2)]


def fmt_t(t):
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = t % 60
    return f"{h:02d}:{m:02d}:{s:05.2f}"


def vstall_to(loai):
    """Vstall(TO) tu file .OPF cua BADA -- khong dat tay (bay muc 4.3)."""
    p = os.path.join(BADA, f"{loai}__.OPF")
    with open(p, encoding="utf-8", errors="replace") as f:
        for ln in f:
            t = ln.split()
            if len(t) >= 5 and t[0] == "CD" and t[2] == "TO":
                return float(t[4].replace("E+", "e").replace("E-", "e-")) if "E" in t[4] else float(t[4])
    raise SystemExit(f"[LOI] khong doc duoc Vstall(TO) cua {loai}")


# ------------------------------------------------------------- phuong thuc
def chang_cua(proc, ten_pt, loc_segment=None):
    """Cac chang cua mot phuong thuc, giu nguyen thu tu serial."""
    out = []
    for f in proc["features"]:
        pr = f["properties"]
        if pr.get("procedure_name") != ten_pt:
            continue
        if loc_segment and loc_segment not in str(pr.get("segment", "")):
            continue
        out.append((pr, f["geometry"]["coordinates"]))
    out.sort(key=lambda z: str(z[0].get("serial")))
    return out


def chuoi_den(proc, r):
    """STAR DOVIN 9P + IAP RNP Z RWY23R (transition TEGAR) + doan ha 3 do.

    Tra [(ten, lon, lat, alt_ft, spd_kt, nguon), ...]
    """
    ra = []
    star = chang_cua(proc, r["phuong_thuc"]["den"]["star"])
    # diem vao STAR = toa do dau cua chang dau
    c0 = star[0][1][0]
    ra.append(("LTENTRY", c0[0], c0[1], alt_ft(star[0][0].get("start_alt_raw")) or 13000.0, 215.0, "STAR dau"))
    for pr, co in star:
        a, src = alt_chang(pr, co)
        ra.append((pr["end_fix"], co[-1][0], co[-1][1], a, None, f"STAR ({src})"))

    iap = chang_cua(proc, r["phuong_thuc"]["den"]["iap"], "Transition TEGAR (@7000)")
    for pr, co in iap:
        a, src = alt_chang(pr, co)
        ra.append((pr["end_fix"], co[-1][0], co[-1][1], a,
                   spd_kt(pr.get("speed_raw")), f"IAP transition ({src})"))

    fin = chang_cua(proc, r["phuong_thuc"]["den"]["iap"], "Final approach")
    # chang 020: LT754 -> LT752 (giu nguyen cong bo)
    pr0, co0 = fin[0]
    a0, src0 = alt_chang(pr0, co0)
    ra.append((pr0["end_fix"], co0[-1][0], co0[-1][1], a0, None, f"IAP final ({src0})"))

    # chang 030: GIU hinh hoc ngang cong bo, THAY cao do phang bang duong 3 do
    pr1, co1 = fin[1]
    thr = [r["duong_chc"]["23R"]["nguong_lon"], r["duong_chc"]["23R"]["nguong_lat"]]
    thr_ft = r["duong_chc"]["23R"]["nguong_elev_m"] * FT_PER_M
    tch = r["phuong_thuc"]["den"]["doan_ha_cuoi"]["tch_ft"]
    goc = math.radians(r["phuong_thuc"]["den"]["doan_ha_cuoi"]["goc_ha_do"])
    for p in co1[1:]:
        d = haversine(p, thr)
        a = thr_ft + tch + d * math.tan(goc) * FT_PER_M
        ten = "RW23R" if d < 1.0 else None
        ra.append((ten, p[0], p[1], round(a, 0), 145.0, "IAP final (cao do suy dien 3 do)"))

    # Hai diem sau nguong, theo dung mau TSTD/TSRO cua VVTS-48F:
    #   LT23RTD -- diem CHAM BANH, cach nguong 400 m, o dung cao do nguong.
    #       Thieu diem nay thi tau tu 50 ft TCH tai nguong noi thang toi diem chay
    #       xa cach 1 600 m cung cao do -> thanh doc ~0,5 do va tau LUOT het duong
    #       bang: lan hieu chuan dau do duoc 15,2 ft AGL o 1 545 m sau nguong,
    #       van con 146 kt, tuc la khong he tiep dat.
    #   LT23RRO -- diem chay xa 1 600 m, chi de tau song du lau ma tiep dat that
    #       (bay muc 4.1: waypoint cuoi dung ngay diem cham banh thi engine xoa
    #       tau truoc khi no kip cham dat). Kich ban chinh thuc phat DELRTE ngay
    #       tai moc cham banh nen khong bao gio bay toi day.
    der = [r["duong_chc"]["23R"]["der_lon"], r["duong_chc"]["23R"]["der_lat"]]
    hdg_rwy = brg(thr, der)
    td = diem_xa(thr, 400.0, hdg_rwy)
    ra.append(("LT23RTD", td[0], td[1], round(thr_ft, 0), 140.0, "diem cham banh (suy dien)"))
    xa = diem_xa(thr, 1600.0, hdg_rwy)
    ra.append(("LT23RRO", xa[0], xa[1], round(thr_ft, 0), 60.0, "diem chay xa (suy dien)"))
    return ra


def chuoi_di(proc, r):
    """SID PTH 9M, chon dung phuong an khoi dau tai DER 23L + diem roi dat."""
    der = [r["duong_chc"]["23L"]["der_lon"], r["duong_chc"]["23L"]["der_lat"]]
    thr = [r["duong_chc"]["23L"]["nguong_lon"], r["duong_chc"]["23L"]["nguong_lat"]]
    chang = chang_cua(proc, r["phuong_thuc"]["di"]["sid"])
    # serial 010 co HAI phuong an -- giu phuong an bat dau tai DER 23L
    cf = [(pr, co) for pr, co in chang if str(pr.get("serial")) == "010"]
    chon = min(cf, key=lambda z: haversine(z[1][0], der))
    if haversine(chon[1][0], der) > 5.0:
        raise SystemExit("[LOI] khong phuong an SID nao bat dau tai DER 23L")
    con_lai = [(pr, co) for pr, co in chang if str(pr.get("serial")) != "010"]

    ra = []
    # diem roi dat TRONG pham vi CHC (bay muc 4.3): HEAVY ~2 600 m tu nguong, 35 ft
    hdg = brg(thr, der)
    lift = diem_xa(thr, 2600.0, hdg)
    thr_ft = r["duong_chc"]["23L"]["nguong_elev_m"] * FT_PER_M
    ra.append(("LT23LLO", lift[0], lift[1], round(thr_ft + 35.0, 0), 144.6, "diem roi dat (suy dien)"))
    pr, co = chon
    a, src = alt_chang(pr, co)
    ra.append((pr["end_fix"], co[-1][0], co[-1][1], a, spd_kt(pr.get("speed_raw")), f"SID CF ({src})"))
    for pr, co in con_lai:
        a, src = alt_chang(pr, co)
        ra.append((pr["end_fix"], co[-1][0], co[-1][1], a,
                   spd_kt(pr.get("speed_raw")), f"SID ({src})"))
    return ra


# ------------------------------------------------------------- lan mat dat
def toa_do_nut(net, nid, stands):
    if nid.startswith("STAND_"):
        s = stands[nid[6:]]
        return [s["lon"], s["lat"]]
    n = net["nodes"][nid]
    return [n["lon"], n["lat"]]


def toc_do_nut(net, nid, bang):
    if nid.startswith("STAND_"):
        return bang["Apron"]
    v = net["nodes"][nid].get("gioi_han_kt")
    return float(v) if v else bang["Apron"]


def chuoi_lan(net, chuoi, bang, stands):
    """[(lat, lon, target_kt), ...] cho integrate_path."""
    out = []
    for nid in chuoi:
        p = toa_do_nut(net, nid, stands)
        v = max(toc_do_nut(net, nid, bang), 5.0)
        out.append((p[1], p[0], v))
    return out


def kiem_lien_tuc(net, chuoi):
    """Moi cap nut lien tiep phai co canh CO HUONG trong 09b (tru doan ben do)."""
    ke = {}
    for e in net["edges"]:
        ke.setdefault(e["tu"], set()).add(e["den"])
        if e["huong"] == "BI_DIR":
            ke.setdefault(e["den"], set()).add(e["tu"])
    thieu = []
    for a, b in zip(chuoi, chuoi[1:], strict=False):
        if a.startswith("STAND_") or b.startswith("STAND_"):
            continue
        if b not in ke.get(a, set()):
            thieu.append(f"{a} -> {b}")
    return thieu


def main():
    r = doc(RULES)
    net = doc(NET)
    proc = doc(PROC)
    stands = net["stands"]
    assert r["ben_do"]["den"]["id"] != r["ben_do"]["di"]["id"],         "hai chuyen khong duoc dung cung mot bai do (tranh chap cho dau)"
    bang = r["lan_mat_dat"]["bang_toc_do_kt"]

    # --- moc thoi gian: lay tu hieu chuan neu da co (buoc 3), neu chua thi uoc luong
    calib_p = os.path.join(HERE, r["san_pham"]["calib"])
    calib = doc(calib_p) if os.path.exists(calib_p) else {}
    t_cham = float(calib.get("t_cham_banh_s", 900.0))
    t_day_lui = float(calib.get("t_day_lui_s", 30.0))

    vs = vstall_to("A359")
    v_to = 1.2 * vs + 5.0
    v_cham = 145.0          # APPROACH_SPEEDS['A359'][3] trong _gen_kb5_1hour.py

    den = chuoi_den(proc, r)
    di = chuoi_di(proc, r)

    # --- chuoi nut lan, lay tu rules (da ghep hanh lang 09c + duoi san do)
    c_in = r["lan_mat_dat"]["den_23R"]["ghep_tuyen"]["chuoi_nut_ket_qua"]
    c_out = r["lan_mat_dat"]["di_23L"]["ghep_tuyen"]["chuoi_nut_ket_qua"]
    for ten, c in (("den", c_in), ("di", c_out)):
        t = kiem_lien_tuc(net, c)
        if t:
            raise SystemExit(f"[LOI] chuoi lan '{ten}' thieu canh co huong: {t}")

    ben_di = r["ben_do"]["di"]["id"]
    c_out = [f"STAND_{ben_di}"] + c_out[1:]

    chong = set(c_in) & set(c_out)
    print(f"  nut dung chung giua hai tuyen lan: {sorted(chong) or 'khong co'}")

    # --- pha chay xa tren CHC 23R: tu nguong toi loi ra RET-2
    # Diem bat dau chay xa = toa do THAT do duoc luc cham banh (calib), khong
    # phai nguong: lech 264 m thi lenh MOVE dau tien giat tau lui (bay muc 4.2).
    if "lat_cham_banh" in calib:
        p_cham = [calib["lon_cham_banh"], calib["lat_cham_banh"]]
        nguon_cham = "do tu mo phong"
    else:
        p_cham = [r["duong_chc"]["23R"]["nguong_lon"], r["duong_chc"]["23R"]["nguong_lat"]]
        nguon_cham = "NGUONG (chua hieu chuan)"
    ret = toa_do_nut(net, "N_RET2_RWY", stands)
    wp_roll = [(p_cham[1], p_cham[0], v_cham), (ret[1], ret[0], bang["RET"])]
    s_roll = integrate_path(wp_roll, v0_kt=v_cham, dt=DT_MOVE, max_dec_mps2=DEC_ROLLOUT)

    # --- pha lan vao ben (bat dau tu RET-2, ket thuc dung yen tai ben)
    wp_in = chuoi_lan(net, c_in, bang, stands)
    wp_in[-1] = (wp_in[-1][0], wp_in[-1][1], 5.0)
    s_in = integrate_path(wp_in, v0_kt=bang["RET"], dt=DT_MOVE, max_dec_mps2=DEC_TAXI)

    # --- pha day lui + lan ra (tu ben 3 toi diem vao CHC 23L)
    wp_out = chuoi_lan(net, c_out, bang, stands)
    wp_out[-1] = (wp_out[-1][0], wp_out[-1][1], 5.0)
    s_out = integrate_path(wp_out, v0_kt=bang["Pushback"], dt=DT_MOVE, max_dec_mps2=DEC_TAXI)

    L = []
    A = L.append
    A("# @meta-start")
    A(f"# @title: 2 chuyen VVLT — ha 23R ve ben {r['ben_do']['den']['id']} / cat 23L tu ben {r['ben_do']['di']['id']}")
    A("# @tags: VVLT, 23R-23L, STAR-DOVIN-9P, IAP-RNP-Z-23R, SID-PTH-9M, taxi, ben-do")
    A("# @desc: HVN1230 ha canh 23R theo DOVIN 9P + RNP Z RWY23R roi lan ve ben {ben_den} "
      "(ROUTE_ARR_23R_RET2_WEAR_T1, vong tranh West End-Around, khong cat ngang CHC). "
      "HVN1231 day lui khoi ben 3, lan ra 23L (ROUTE_DEP_23L_T1_D28_B1) va cat canh theo PTH 9M.")
    A("# @desc: Cau hinh LT2_C2_23R_ARR_23L_DEP. Doan ha cuoi IAP va cao do nguong 23R la "
      "GIA TRI SUY DIEN (xem can_xac_nhan trong vvlt_2chuyen_rules.json). Decision-support / Non-operational.")
    A("# @meta-end")
    A(f"# {TEN} -- sinh boi _gen_vvlt_2chuyen.py (tat dinh, seed {r['seed']})")
    A("00:00:00.00>DTMULT 1")
    A("00:00:00.00>CDMETHOD STATEBASED")
    A("00:00:00.00>ZONER 3")
    A("00:00:00.00>ZONEDH 1000")
    A("00:00:00.00>DTLOOK 300")
    A("00:00:00.00>TRAILS ON")

    # DEFWPT cho moi diem co ten
    dinh = {}
    for ten, lon, lat, *_ in den + di:
        if ten and ten not in dinh:
            dinh[ten] = (lat, lon)
    for ten, (lat, lon) in dinh.items():
        A(f"00:00:00.00>DEFWPT {ten},{lat:.7f},{lon:.7f}")

    # ---------------- chuyen den
    acid_a = r["tau_bay"]["den"]["callsign"]
    t0, lon0, lat0, a0, v0, _ = den[0]
    hdg0 = brg([lon0, lat0], [den[1][1], den[1][2]])
    A(f"00:00:00.00>CRE {acid_a},A359,{lat0:.6f},{lon0:.6f},{hdg0:.0f},{a0:.0f},{v0:.0f}")
    for ten, lon, lat, alt, spd, _src in den[1:]:
        # moi ADDWPT deu co toc do (bay muc 4.3: thieu toc do -> engine len VMO)
        sp = spd if spd else v0
        v0 = sp
        tgt = ten if ten else f"{lat:.7f},{lon:.7f}"
        A(f"00:00:00.00>ADDWPT {acid_a},{tgt},{alt:.0f},{sp:.0f}")
    A(f"00:00:01.00>LNAV {acid_a} ON")
    A(f"00:00:01.00>VNAV {acid_a} ON")

    # chay xa + lan vao ben, bat dau tai moc cham banh
    A(f"{fmt_t(t_cham)}>DELRTE {acid_a}")
    for t_rel, lat, lon, hdg, sp in s_roll:
        A(f"{fmt_t(t_cham + t_rel)}>MOVE {acid_a},{lat:.7f},{lon:.7f},0,{hdg:.1f},{sp:.1f}")
    t_ret = t_cham + (s_roll[-1][0] if s_roll else 0.0)
    for t_rel, lat, lon, hdg, sp in s_in:
        A(f"{fmt_t(t_ret + t_rel)}>MOVE {acid_a},{lat:.7f},{lon:.7f},0,{hdg:.1f},{sp:.1f}")
    t_do = t_ret + (s_in[-1][0] if s_in else 0.0)
    lat_e, lon_e, _ = wp_in[-1]
    hdg_e = s_in[-1][3] if s_in else 0.0
    # lenh cuoi chuoi dat 0 kt -> tau dung yen tuyet doi (bay muc 4.2)
    A(f"{fmt_t(t_do + DT_MOVE)}>MOVE {acid_a},{lat_e:.7f},{lon_e:.7f},0,{hdg_e:.1f},0.0")

    # ---------------- chuyen di
    acid_d = r["tau_bay"]["di"]["callsign"]
    s3 = stands[ben_di]
    hdg_s = brg([s3["lon"], s3["lat"]], toa_do_nut(net, c_out[1], stands))
    A(f"{fmt_t(t_day_lui)}>CRE {acid_d},A359,{s3['lat']:.6f},{s3['lon']:.6f},{hdg_s:.0f},0,0")
    # tau dang DUNG YEN tren mat dat -> bat buoc co SPD moi lan duoc (bay muc 4.1)
    A(f"{fmt_t(t_day_lui + 0.5)}>SPD {acid_d},{bang['Pushback']:.0f}")
    for t_rel, lat, lon, hdg, sp in s_out:
        A(f"{fmt_t(t_day_lui + t_rel)}>MOVE {acid_d},{lat:.7f},{lon:.7f},0,{hdg:.1f},{sp:.1f}")
    t_cho = t_day_lui + (s_out[-1][0] if s_out else 0.0)
    lat_h, lon_h, _ = wp_out[-1]
    hdg_h = s_out[-1][3] if s_out else 0.0
    A(f"{fmt_t(t_cho + DT_MOVE)}>MOVE {acid_d},{lat_h:.7f},{lon_h:.7f},0,{hdg_h:.1f},0.0")

    # cat canh: nap SID roi tra quyen cho VNAV
    t_cat = t_cho + 30.0
    A(f"{fmt_t(t_cat)}>DELRTE {acid_d}")
    v_prev = v_to
    for ten, lon, lat, alt, spd, _src in di:
        sp = spd if spd else v_prev
        v_prev = sp
        tgt = ten if ten else f"{lat:.7f},{lon:.7f}"
        A(f"{fmt_t(t_cat)}>ADDWPT {acid_d},{tgt},{alt:.0f},{sp:.0f}")
    A(f"{fmt_t(t_cat + 0.5)}>LNAV {acid_d} ON")
    A(f"{fmt_t(t_cat + 0.5)}>VNAV {acid_d} ON")
    A(f"{fmt_t(t_cat + 1.0)}>SPD {acid_d},{v_to:.0f}")
    # phat lai VNAV ~20 s sau SPD, neu khong tau ket o vmin BADA (bay muc 4.1)
    A(f"{fmt_t(t_cat + 21.0)}>VNAV {acid_d} ON")

    # sap xep theo moc thoi gian, giu nguyen khoi chu thich o dau va thu tu
    # cac lenh cung moc (engine doc tuan tu nen ADDWPT phai sau CRE)
    dau = [x for x in L if x.startswith("#")]
    than = [x for x in L if not x.startswith("#")]
    than = sorted(than, key=lambda x: (x.split(">", 1)[0],))
    L = dau + than

    scn = os.path.join(HERE, r["san_pham"]["scn"])
    os.makedirs(os.path.dirname(scn), exist_ok=True)
    if os.path.exists(scn):
        bak = os.path.join(HERE, "Backup")
        os.makedirs(bak, exist_ok=True)
        os.replace(scn, os.path.join(bak, f"{TEN}.scn"))
        print(f"  da backup ban cu vao Backup/{TEN}.scn")
    with open(scn, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L) + "\n")

    plan = {
        "ten": TEN, "seed": r["seed"],
        "cau_hinh": r["cau_hinh"]["id"],
        "vstall_to_kt": vs, "toc_do_chay_da_kt": round(v_to, 1), "toc_do_cham_banh_kt": v_cham,
        "nhip_move_s": DT_MOVE,
        "den": {"callsign": acid_a, "ben": r["ben_do"]["den"]["id"], "so_diem_bay": len(den),
                "t_cham_banh_s": t_cham, "t_toi_ben_s": round(t_do, 1),
                "dai_chay_xa_s": round(s_roll[-1][0], 1) if s_roll else 0,
                "dai_lan_s": round(s_in[-1][0], 1) if s_in else 0,
                "chuoi_nut": c_in},
        "di": {"callsign": acid_d, "ben": ben_di, "so_diem_bay": len(di),
               "t_day_lui_s": t_day_lui, "t_toi_diem_cho_s": round(t_cho, 1),
               "t_cat_canh_s": round(t_cat, 1),
               "dai_lan_s": round(s_out[-1][0], 1) if s_out else 0,
               "chuoi_nut": c_out},
        "nut_dung_chung": sorted(chong),
        "so_lenh": len(L),
    }
    with open(os.path.join(HERE, r["san_pham"]["plan"]), "w", encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=False, indent=1)

    print(f"  diem bat dau chay xa {nguon_cham}")
    print(f"  Vstall(TO) A359      {vs:.2f} kt -> chay da {v_to:.1f} kt")
    print(f"  chuyen den           {len(den)} diem bay, cham banh {fmt_t(t_cham)}, "
          f"toi ben {fmt_t(t_do)}")
    print(f"  chuyen di            {len(di)} diem bay, day lui {fmt_t(t_day_lui)}, "
          f"diem cho {fmt_t(t_cho)}, cat canh {fmt_t(t_cat)}")
    print(f"  {TEN}.scn   {len(L)} lenh, {os.path.getsize(scn)} byte")


if __name__ == "__main__":
    main()
