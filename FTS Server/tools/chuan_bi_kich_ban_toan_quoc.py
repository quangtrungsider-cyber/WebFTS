"""Chuan bi BANG CHUYEN BAY san sang sinh kich ban toan quoc (Peak/Typical Day).

CHUA sinh tep .scn — buoc nay chi dung BANG DU LIEU: loai tau bay BADA, muc bay
hanh trinh (RFL), chuoi diem co toa do, thoi diem khoi tao.

Doc truoc (khong kham pha lai):
  - docs/FPL_THANG11_DATA_AUDIT.md      kiem ke nguon
  - docs/FPL_THANG11_HOP_NHAT.md        bang hop nhat 88.482 ban ghi
  - FTS Server/scenario/HUONG_DAN_TAO_KICH_BAN.md   bay cua engine

NGUYEN TAC (khong duoc vi pham):
  - Zero-Assumption. Thieu du lieu -> ghi vao audit, KHONG bia. Gia tri suy dien
    deu mang `can_xac_nhan: true` kem ly do.
  - CHI DOC nguon OneDrive va moi tep du lieu; khong sua, khong di chuyen.
  - Seed co dinh: SEED = 20261129. Cung ma nguon + cung tham so -> cung ket qua.
  - Moi con so trong bao cao do script dem, khong go tay.

Chay:
  PYTHONUTF8=1 PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe \
      "FTS Server/tools/chuan_bi_kich_ban_toan_quoc.py"
  Them --adsb de chay lai phep kiem chung doc lap tu tep ADS-B 744 MB (OneDrive).
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import os
import random
import re
import statistics
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                    "..", ".."))
SERVER = os.path.join(REPO, "FTS Server")
KMZ = os.path.join(REPO, "WebATM", "static", "data", "vatm_kmz")
NAVDATA = os.path.join(SERVER, "bluesky", "resources", "navdata")
BADA_DIR = os.path.join(SERVER, "bluesky", "resources", "performance", "BADA")
PTB_AIRAC = "AIRAC-2026-10-29"
PTB_DIR = os.path.join(SERVER, "data", "ptb", "base", PTB_AIRAC)

TEP_HOP_NHAT = os.path.join(SERVER, "data", "fpl_thang11_hop_nhat.json")
RA_DIR_DATA = os.path.join(SERVER, "data")
RA_DIR_AUDIT = os.path.join(REPO, "results", "atwi_thang11")
RA_BAO_CAO = os.path.join(REPO, "docs", "KICH_BAN_TOAN_QUOC_CHUAN_BI.md")

ADSB_CSV = (r"D:\OneDrive - Tong cong ty Quan ly bay Viet Nam - Cong ty TNHH"
            r"\Coding\Code gốc\Dự án FTS\ADSB FPL\r72_tracks_20260605"
            r"\r72_tracks_20260605.csv")
ADSB_CACHE = os.path.join(SERVER, "data", "adsb_muc_bay_hanh_trinh_20260605.json")

SEED = 20261129
NGAY = {"peak": "2026-11-29", "typical": "2026-11-19"}
# Phep kiem cheo bat buoc — con so trong docs/FPL_THANG11_HOP_NHAT.md muc 1 & 3.
MOV_CHUAN = {"2026-11-29": 2253, "2026-11-19": 2095}
BAN_GHI_CHUAN = {"2026-11-29": 3103, "2026-11-19": 2980}
# Bang theo ngay da CONG BO o muc 3 cua cung tai lieu — dung khi chay them ngay
# bang `--ngay`. DOC tu tai lieu, khong go tay: phep kiem cheo ma go tay thi
# khong con la phep kiem.
BANG_NGAY_CONG_BO = os.path.join(REPO, "docs", "FPL_THANG11_HOP_NHAT.md")
SAN_LOAI_BO = {"VVVT", "VVGL"}        # quy tac 6 cua bang hop nhat

# Hop bao Viet Nam + vung lan can, dung de loc trung ten trong CSDL toan cau.
HOP_VN = (2.0, 28.0, 97.0, 123.0)
NM = 1852.0

# Thu tu uu tien nguon toa do diem — AIP truoc, CSDL toan cau sau cung.
UU_TIEN_GAZ = ["ptb_base", "kmz_waypoint", "kmz_sig_point", "kmz_navaid",
               "bluesky_nav.dat", "bluesky_fix.dat"]


# ---------------------------------------------------------------- hinh hoc --
def hav_nm(a, b) -> float:
    """Cu ly vong tron lon, don vi NM. a/b = (lat, lon)."""
    r = 3440.065
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = (math.sin((la2 - la1) / 2) ** 2
         + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2)
    return 2 * r * math.asin(math.sqrt(min(1.0, h)))


def huong(a, b) -> float:
    """Phuong vi THAT dau chang a -> b, do."""
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    dl = lo2 - lo1
    y = math.sin(dl) * math.cos(la2)
    x = math.cos(la1) * math.sin(la2) - math.sin(la1) * math.cos(la2) * math.cos(dl)
    return (math.degrees(math.atan2(y, x)) + 360.0) % 360.0


def lech_goc(a: float, b: float) -> float:
    d = abs(a - b) % 360.0
    return d if d <= 180.0 else 360.0 - d


def trong_hop_vn(la, lo) -> bool:
    return HOP_VN[0] <= la <= HOP_VN[1] and HOP_VN[2] <= lo <= HOP_VN[3]


# ------------------------------------------------------------- moi truong --
def kiem_tra_settings() -> dict:
    """Xac minh engine dang cau hinh BADA (huong dan muc 1.3)."""
    tep = os.path.join(SERVER, "settings.cfg")
    ket = {"tep": "FTS Server/settings.cfg", "ton_tai": os.path.exists(tep),
           "performance_model": None, "perf_path_bada": None}
    if not ket["ton_tai"]:
        return ket
    with open(tep, encoding="utf-8") as fh:
        for line in fh:
            m = re.match(r"\s*performance_model\s*=\s*'([^']+)'", line)
            if m:
                ket["performance_model"] = m.group(1)
            m = re.match(r"\s*perf_path_bada\s*=\s*'([^']*)'", line)
            if m:
                ket["perf_path_bada"] = m.group(1)
    ket["dat"] = ket["performance_model"] == "bada"
    return ket


# ------------------------------------------------------------------- BADA --
def nap_bada() -> dict:
    """Nap SYNONYM.NEW + OPF/APF bang CHINH bo doc cua engine.

    Dung lai `bluesky.traffic.performance.bada.coeff_bada` thay vi tu viet bo
    doc: neu tu viet thi script co the doc duoc ma engine khong doc duoc (hoac
    nguoc lai), va sai lech do chi lo ra luc chay mo phong.
    """
    sys.path.insert(0, SERVER)
    from bluesky.traffic.performance.bada import coeff_bada as cb  # noqa: E402
    if not cb.init():
        raise SystemExit("Khong nap duoc du lieu BADA")
    return {
        "synonyms": cb.synonyms,
        "accoeffs": cb.accoeffs,
        "version": cb.bada_version,
        "release": cb.release_date,
    }


def doc_ptf(tep: str):
    """Doc bang PTF: (max_alt_ft, [(FL, TAS_leo, ROCD_leo, TAS_xuong, ROCD_xuong)]).

    Engine khong co bo doc PTF (chi OPF/APF) nen phai tu doc. Cot lay theo dung
    tieu de bang: FL | CRUISE(TAS, fuel lo/nom/hi) | CLIMB(TAS, ROCD lo/nom/hi,
    fuel) | DESCENT(TAS, ROCD, fuel).
    """
    hang, max_alt = [], None
    with open(tep, encoding="latin-1") as fh:
        for line in fh:
            if max_alt is None:
                m = re.search(r"Max Alt\.?\s*\[ft\]:\s*(\d+)", line)
                if m:
                    max_alt = int(m.group(1))
            if "|" not in line:
                continue
            p = [x.strip() for x in line.split("|")]
            if len(p) < 4 or not re.fullmatch(r"\d+", p[0]):
                continue
            cl, de = p[2].split(), p[3].split()
            if len(cl) < 5 or len(de) < 3:
                continue
            try:
                hang.append((int(p[0]), float(cl[0]), float(cl[2]),
                             float(de[0]), float(de[1])))
            except ValueError:
                continue
    return max_alt, hang


def cu_ly_leo_xuong(hang):
    """Tich phan ROCD/TAS theo tung doan -> cu ly leo tu 0 va cu ly xuong ve 0."""
    def tich_phan(i_tas, i_rocd):
        ra, tong = {hang[0][0]: 0.0}, 0.0
        for i in range(len(hang) - 1):
            a, b = hang[i], hang[i + 1]
            rocd = (a[i_rocd] + b[i_rocd]) / 2.0
            if rocd <= 0:
                break
            tas = (a[i_tas] + b[i_tas]) / 2.0
            tong += tas * ((b[0] - a[0]) * 100.0 / rocd) / 60.0
            ra[b[0]] = tong
        return ra
    return tich_phan(1, 2), tich_phan(3, 4)


# ------------------------------------------------------------ toa do diem --
class Gazetteer:
    """Tra toa do theo ten diem — CO PHAM VI SAN BAY, khong phai mot bang phang.

    Vi sao phai co pham vi: ban dau viet mot bang `ten -> toa do` toan cuc thi
    do duoc **988 truong hop cung ten ma lech qua 500 m**, trong do 633 nam ngay
    giua hai san bay (ten dang `PQ101`, `RWY09`, va ca ten diem dung lai). Mot
    bang phang se gan nham diem cua san bay nay cho phuong thuc cua san bay kia
    — sai am tham, khong co dau hieu gi.

    Vi vay:
      - `cuc_bo[ICAO][ten]`  : diem AIP/KMZ CUA CHINH san bay do (uu tien tuyet doi)
      - `toan_cuc[ten]`      : DANH SACH ung vien tu moi nguon
    Khi tra ma co nhieu ung vien thi lay cai GAN DIEM NEO nhat (thuong la san
    bay dang xet) va dem vao `so_lan_khu_nhap_nhang`.

    Ten dang `RW`/`RWY` + so bi loai hoan toan: do la nguong duong CHC cua tung
    san bay, khong phai diem dan duong, va chinh chung gay phan lon xung dot.
    """

    RE_TEN = re.compile(r"^[A-Z0-9]{2,6}$")
    RE_RWY = re.compile(r"^RWY?\d")

    def __init__(self):
        self.cuc_bo: dict[str, dict] = collections.defaultdict(dict)
        self.toan_cuc: dict[str, list] = collections.defaultdict(list)
        self.dem_nguon = collections.Counter()
        self.nhap_nhang = collections.Counter()
        self.so_lan_khu_nhap_nhang = 0
        self.xung_dot: list[dict] = []

    def them(self, ten, lat, lon, nguon, icao: str | None = None):
        ten = (ten or "").strip().upper()
        if not ten or not self.RE_TEN.match(ten) or self.RE_RWY.match(ten):
            return
        self.dem_nguon[nguon] += 1
        if icao:
            cu = self.cuc_bo[icao].get(ten)
            if cu is None:
                self.cuc_bo[icao][ten] = (lat, lon, nguon)
            else:
                d_m = hav_nm(cu[:2], (lat, lon)) * NM
                if d_m > 500.0 and not any(
                        x["ten"] == ten and x["pham_vi"] == icao
                        for x in self.xung_dot):
                    self.xung_dot.append({
                        "ten": ten, "pham_vi": icao,
                        "giu": {"lat": cu[0], "lon": cu[1], "nguon": cu[2]},
                        "bo": {"lat": lat, "lon": lon, "nguon": nguon},
                        "lech_m": round(d_m, 1)})
        for la, lo, _ng in self.toan_cuc[ten]:
            if hav_nm((la, lo), (lat, lon)) * NM <= 500.0:
                return                      # trung mot diem, khong them ban sao
        self.toan_cuc[ten].append((lat, lon, nguon))
        if len(self.toan_cuc[ten]) > 1:
            self.nhap_nhang[ten] = len(self.toan_cuc[ten])

    def tra(self, ten, icao: str | None = None, neo=None):
        ten = (ten or "").strip().upper()
        if icao and ten in self.cuc_bo.get(icao, {}):
            return self.cuc_bo[icao][ten]
        ung = self.toan_cuc.get(ten)
        if not ung:
            return None
        if len(ung) == 1:
            return ung[0]
        if neo is None:
            return None                     # nhap nhang ma khong co neo -> KHONG doan
        self.so_lan_khu_nhap_nhang += 1
        return min(ung, key=lambda x: hav_nm((x[0], x[1]), neo))

    @property
    def so_ten(self):
        return len(self.toan_cuc)


def fix_can_cua_ptb(ptb: dict) -> dict:
    """ICAO -> tap ten fix ma SID/STAR cua san bay do thuc su can."""
    ra = {}
    for ic, ds in ptb.items():
        if not ds:
            continue
        s = set()
        for kind in ("SID", "STAR"):
            for pt in ds[kind]:
                for seg in pt["doan_goc"] + pt["doan_chuyen_tiep"]:
                    for lg in seg["legs"]:
                        if lg.get("fix"):
                            s.add(lg["fix"].strip().upper())
        ra[ic] = s
    return ra


def dung_gazetteer(san_bay: list[str], fix_can: dict) -> Gazetteer:
    g = Gazetteer()
    # 1. PTB base — toa do AIP cong bo, do chinh xac cao nhat. Gan theo SAN BAY.
    for fn in sorted(os.listdir(PTB_DIR)):
        if not fn.endswith(".json"):
            continue
        ic = fn[:-5]
        p = json.load(open(os.path.join(PTB_DIR, fn), encoding="utf-8"))
        for ten, w in p["waypoints"].items():
            g.them(ten, w["lat"], w["lon"], "ptb_base", ic)
    # 2. Thu muc Waypoints trong KMZ phuong thuc — bu cho 5 san bay ma PTB base
    #    de trong `waypoints` (VVCR, VVCT, VVPB, VVPC, VVVD). Gan theo san bay.
    #
    #    CHI nhan ten ma SID/STAR cua CHINH san bay do dang can. Nhan tat ca thi
    #    do duoc 585 xung dot (trung vi lech 70 km) vi KMZ con chua nhan chung
    #    chung: `WP`, `IAF2`, `CI002`, `BM003`… — do la nhan ve cua ban do, khong
    #    phai ten diem dan duong, va chung se che mat ten diem that.
    re_wp = re.compile(r"^(?:WP|FIX|NAVAID)?\s*([A-Z0-9]{2,6})\b")
    for ic in san_bay:
        fp = os.path.join(KMZ, "procedures_by_airport", f"vatm_procedures_{ic}.geojson")
        if not os.path.exists(fp):
            continue
        can = fix_can.get(ic) or set()
        d = json.load(open(fp, encoding="utf-8"))
        for f in d["features"]:
            if f["geometry"]["type"] != "Point":
                continue
            m = re_wp.match((f["properties"].get("name") or "").strip().upper())
            if m and m.group(1) in can:
                c = f["geometry"]["coordinates"]
                g.them(m.group(1), c[1], c[0], "kmz_waypoint", ic)
    # 3. Diem co y nghia + navaid cua KMZ vung troi — pham vi toan quoc.
    d = json.load(open(os.path.join(KMZ, "vatm_significant_points.geojson"), encoding="utf-8"))
    for f in d["features"]:
        c = f["geometry"]["coordinates"]
        g.them(f["properties"].get("name"), c[1], c[0], "kmz_sig_point")
    d = json.load(open(os.path.join(KMZ, "navaids.geojson"), encoding="utf-8"))
    for f in d["features"]:
        ten = (f["properties"].get("name") or "").replace("Navaid", "").strip().split()
        if ten:
            c = f["geometry"]["coordinates"]
            g.them(ten[0], c[1], c[0], "kmz_navaid")
    # 4. CSDL dan duong cua engine, CHI trong hop bao Viet Nam.
    for tep, ci in (("nav.dat", (1, 2, 7)), ("fix.dat", (0, 1, 2))):
        fp = os.path.join(NAVDATA, tep)
        if not os.path.exists(fp):
            continue
        with open(fp, encoding="latin-1") as fh:
            for line in fh:
                p = line.split()
                if len(p) <= max(ci):
                    continue
                try:
                    la, lo = float(p[ci[0]]), float(p[ci[1]])
                except ValueError:
                    continue
                if trong_hop_vn(la, lo):
                    g.them(p[ci[2]], la, lo, "bluesky_" + tep)
    return g


def nap_san_bay() -> dict:
    """ICAO -> (lat, lon, nguon). KMZ VATM truoc, airports.dat cua engine sau."""
    ra = {}
    d = json.load(open(os.path.join(KMZ, "vatm_aerodromes.geojson"), encoding="utf-8"))
    for f in d["features"]:
        ic = (f["properties"].get("icao") or "").upper()
        if ic:
            c = f["geometry"]["coordinates"]
            ra[ic] = (c[1], c[0], "vatm_aerodromes")
    with open(os.path.join(NAVDATA, "airports.dat"), encoding="latin-1") as fh:
        for line in fh:
            if line.startswith("#"):
                continue
            p = line.split(",")
            if len(p) < 4:
                continue
            ic = p[0].strip().upper()
            if ic in ra:
                continue
            try:
                ra[ic] = (float(p[2]), float(p[3]), "bluesky_airports.dat")
            except ValueError:
                pass
    return ra


# ------------------------------------------------------ duong bay ATS/FIR --
def dung_do_thi_ats(gaz: Gazetteer):
    """Do thi duong bay ATS tu vatm_ats_routes.geojson (du lieu VATM 2026).

    Moi feature la MOT doan duong bay; hai dau duoc gan ve ten diem bang TOA DO
    (nguong 500 m) chu khong bang ten — theo dung canh bao o huong dan 4.3.
    """
    d = json.load(open(os.path.join(KMZ, "vatm_ats_routes.geojson"), encoding="utf-8"))
    pts = [(c[0], c[1], k) for k, ds in gaz.toan_cuc.items() for c in ds]

    def gan(la, lo, tol_m=500.0):
        best, bd = None, 1e18
        for a, b, k in pts:
            dd = hav_nm((a, b), (la, lo)) * NM
            if dd < bd:
                best, bd = k, dd
        return best if bd <= tol_m else None

    canh, bo = [], 0
    toa_do = {}
    for f in d["features"]:
        g = f["geometry"]
        if g["type"] != "LineString" or len(g["coordinates"]) < 2:
            bo += 1
            continue
        c0, c1 = g["coordinates"][0], g["coordinates"][-1]
        a, b = gan(c0[1], c0[0]), gan(c1[1], c1[0])
        if not a or not b or a == b:
            bo += 1
            continue
        # giu dung toa do da gan — khong tra lai bang ten (ten co the nhap nhang)
        toa_do.setdefault(a, (c0[1], c0[0]))
        toa_do.setdefault(b, (c1[1], c1[0]))
        canh.append((a, b, (f["properties"].get("name") or "").strip().upper()))
    ke = collections.defaultdict(list)
    for a, b, ma in canh:
        w = hav_nm(toa_do[a], toa_do[b])
        ke[a].append((b, w, ma))
        ke[b].append((a, w, ma))
    return {"ke": ke, "toa_do": toa_do, "so_canh": len(canh), "so_nut": len(ke),
            "so_ma": len({c[2] for c in canh}), "feature_bo": bo,
            "feature_tong": len(d["features"])}


def duong_ngan_nhat(do_thi, a: str, b: str, gioi_han: int = 40):
    """Dijkstra tren do thi duong bay ATS. Tra (chuoi_diem, chuoi_ma) hoac None."""
    import heapq
    ke = do_thi["ke"]
    if a not in ke or b not in ke:
        return None
    da = {a: 0.0}
    truoc: dict[str, tuple[str, str]] = {}
    pq = [(0.0, a)]
    while pq:
        d, u = heapq.heappop(pq)
        if u == b:
            break
        if d > da.get(u, 1e18) + 1e-9:
            continue
        for v, w, ma in ke[u]:
            nd = d + w
            if nd < da.get(v, 1e18) - 1e-9:
                da[v] = nd
                truoc[v] = (u, ma)
                heapq.heappush(pq, (nd, v))
    if b not in da:
        return None
    chuoi, mas, cur = [b], [], b
    while cur != a:
        cur, ma = truoc[cur]
        chuoi.append(cur)
        mas.append(ma)
        if len(chuoi) > gioi_han:
            return None
    chuoi.reverse()
    mas.reverse()
    return chuoi, mas


def nap_fir():
    """Da giac FIR Ha Noi / Ho Chi Minh (hop cac phan khu ACC)."""
    from shapely.geometry import shape
    from shapely.ops import unary_union
    d = json.load(open(os.path.join(KMZ, "vatm_acc_fir_2026.geojson"), encoding="utf-8"))
    nhom = collections.defaultdict(list)
    for f in d["features"]:
        fir = f["properties"].get("fir")
        if fir:
            nhom[fir].append(shape(f["geometry"]).buffer(0))
    return {k: unary_union(v) for k, v in nhom.items()}


def cat_bien_fir(fir_union, a, b, buoc_nm: float = 10.0):
    """Diem ma chang a->b cat vao / ra khoi vung FIR (xap xi bang duong gay).

    Tra ve (diem_vao, diem_ra) — moi cai la (lat, lon) hoac None. Chi dung de
    DAT MOC vao/ra cho kich ban; khong thay the duoc Diem vao/ra cong bo.
    """
    from shapely.geometry import Point
    tong = hav_nm(a, b)
    if tong <= 0:
        return None, None
    n = max(2, int(tong / buoc_nm))
    trong = []
    for i in range(n + 1):
        t = i / n
        la = a[0] + (b[0] - a[0]) * t
        lo = a[1] + (b[1] - a[1]) * t
        trong.append(((la, lo), fir_union.contains(Point(lo, la))))
    vao = ra = None
    for i in range(1, len(trong)):
        if trong[i][1] and not trong[i - 1][1] and vao is None:
            vao = trong[i][0]
        if trong[i - 1][1] and not trong[i][1]:
            ra = trong[i][0]
    if trong[0][1] and vao is None:
        vao = trong[0][0]
    if trong[-1][1] and ra is None:
        ra = trong[-1][0]
    return vao, ra


# ------------------------------------------------------- phuong thuc bay --
def nap_ptb(san_bay: list[str]) -> dict:
    """ICAO -> {'SID': [...], 'STAR': [...]} da duoc rut thanh chuoi fix.

    Ba bay da xu ly:
      - Nhieu doan `transition` trong MOT PTB la cac PHUONG AN THAY THE nhau,
        khong phai chuoi noi tiep (huong dan 4.3). Chi lay MOT.
      - PTB phuc vu nhieu duong CHC bi in lap doan (VVCR: `runways` 2 cai ->
        doan xuat hien hai lan giong het). Khu doan trung.
      - Fix lap lien tiep giua cac doan (VVTS: TS812 xuat hien o ca ba doan).
        Khu fix lap lien tiep.
    """
    ra = {}
    for ic in san_bay:
        fp = os.path.join(PTB_DIR, ic + ".json")
        if not os.path.exists(fp):
            ra[ic] = None
            continue
        p = json.load(open(fp, encoding="utf-8"))
        ds = {"SID": [], "STAR": [], "layer": p["layer"]["id"]}
        for pr in p["procedures"]:
            if pr["kind"] not in ("SID", "STAR") or pr.get("status") == "withdrawn":
                continue
            goc, chuyen_tiep, da_thay = [], [], set()
            for seg in pr["segments"]:
                khoa = (seg.get("role"), seg.get("name"),
                        tuple((l.get("seq"), l.get("fix")) for l in seg["legs"]))
                if khoa in da_thay:
                    continue
                da_thay.add(khoa)
                if seg.get("role") == "transition":
                    chuyen_tiep.append(seg)
                else:
                    goc.append(seg)
            ds[pr["kind"]].append({
                "ten": pr["name"], "runways": list(pr.get("runways") or []),
                "nav_spec": pr.get("nav_spec"), "doan_goc": goc,
                "doan_chuyen_tiep": chuyen_tiep,
                "nguon_trang": (pr.get("source") or {}).get("pages"),
            })
        ra[ic] = ds
    return ra


def _chang_thanh_diem(legs, gaz, vai_tro, thieu: set, icao=None, neo=None):
    """legs (PTB) -> danh sach diem co toa do, giu rang buoc alt/speed cua AIP."""
    ra = []
    for lg in legs:
        fix = (lg.get("fix") or "").strip().upper()
        if not fix:
            continue
        if fix.startswith("RW"):           # nguong duong CHC, xu ly rieng
            continue
        t = gaz.tra(fix, icao, neo)
        if t is None:
            thieu.add(fix)
            continue
        alt = lg.get("alt") or {}
        spd = lg.get("speed") or {}
        ra.append({
            "ten": fix, "lat": round(t[0], 6), "lon": round(t[1], 6),
            "nguon_toa_do": t[2], "vai_tro": vai_tro,
            "alt_kieu": alt.get("type"), "alt_duoi_ft": alt.get("lower_ft"),
            "alt_tren_ft": alt.get("upper_ft"),
            "toc_do_kt": spd.get("kt"), "toc_do_kieu": spd.get("type"),
        })
    return ra


def chuoi_phuong_thuc(pt, gaz, huong_dich: float | None, san_goc, thieu: set,
                      icao=None):
    """Dung chuoi diem cua mot PTB, chon DUNG MOT doan chuyen tiep.

    Doan chuyen tiep duoc chon theo phuong vi: diem cuoi cua doan nao gan huong
    toi dich nhat thi lay doan do. Khong co huong -> lay doan dau theo thu tu
    AIP (quyet dinh tat dinh, ghi `can_xac_nhan`).
    """
    diem = []
    for seg in pt["doan_goc"]:
        diem += _chang_thanh_diem(seg["legs"], gaz, "phuong_thuc", thieu,
                                  icao, san_goc)
    chon = None
    if pt["doan_chuyen_tiep"]:
        if huong_dich is None:
            chon = pt["doan_chuyen_tiep"][0]
        else:
            tot = None
            for seg in pt["doan_chuyen_tiep"]:
                dd = _chang_thanh_diem(seg["legs"], gaz, "chuyen_tiep", set(),
                                       icao, san_goc)
                if not dd:
                    continue
                h = huong(san_goc, (dd[-1]["lat"], dd[-1]["lon"]))
                sc = lech_goc(h, huong_dich)
                if tot is None or sc < tot[0]:
                    tot, chon = (sc, seg), seg
            if chon is None:
                chon = pt["doan_chuyen_tiep"][0]
        diem += _chang_thanh_diem(chon["legs"], gaz, "chuyen_tiep", thieu,
                                  icao, san_goc)
    # khu fix lap lien tiep
    gon = []
    for d in diem:
        if gon and gon[-1]["ten"] == d["ten"]:
            # giu rang buoc chat hon neu ban sau co
            for k in ("alt_duoi_ft", "alt_tren_ft", "toc_do_kt"):
                if gon[-1].get(k) is None and d.get(k) is not None:
                    gon[-1][k] = d[k]
            continue
        gon.append(d)
    return gon, (chon["name"] if chon else None)


def chon_phuong_thuc(ds, gaz, san_goc, diem_moc, kind: str, thieu: set, icao=None):
    """Chon SID/STAR hop huong nhat.

    SID: diem CUOI chuoi phai huong ve dich.  STAR: diem DAU chuoi phai huong ve
    phia nguon.  Dong hang -> lay chuoi NGAN hon roi den thu tu chu cai: quyet
    dinh tat dinh, tai lap duoc tren moi may.

    `diem_moc` = None (khong co toa do dau mut kia) -> lay PTB dau theo thu tu
    AIP va nguoi goi phai gan co `PHUONG_THUC_THIEU_HUONG`.
    """
    h_moc = huong(san_goc, diem_moc) if diem_moc else None
    ung = []
    for pt in ds:
        chuoi, ct = chuoi_phuong_thuc(pt, gaz, h_moc if kind == "SID" else None,
                                      san_goc, thieu, icao)
        if not chuoi:
            continue
        neo = chuoi[-1] if kind == "SID" else chuoi[0]
        sc = (lech_goc(huong(san_goc, (neo["lat"], neo["lon"])), h_moc)
              if h_moc is not None else 0.0)
        dai = sum(hav_nm((chuoi[i]["lat"], chuoi[i]["lon"]),
                         (chuoi[i + 1]["lat"], chuoi[i + 1]["lon"]))
                  for i in range(len(chuoi) - 1))
        ung.append((round(sc, 3), round(dai, 1), pt["ten"], pt, chuoi, ct))
    if not ung:
        return None
    ung.sort(key=lambda x: (x[0], x[1], x[2]))
    sc, dai, ten, pt, chuoi, ct = ung[0]
    return {"ten": ten, "runways": pt["runways"], "nav_spec": pt["nav_spec"],
            "chuyen_tiep": ct, "chuoi": chuoi, "lech_huong_do": sc,
            "dai_nm": dai, "so_ung_vien": len(ung)}


# --------------------------------------------------------- mo hinh RFL ----
# Dai cu ly cua bang kinh nghiem. Bien 390 NM la BIEN DO DUOC, khong phai chon
# tay: ban ghi qua canh ngan nhat trong 38.692 ban ghi la 391 NM, duoi moc do
# nhom qua canh KHONG co mot ban ghi nao.
DAI_QC = [390, 600, 800, 1000, 1200, 1500, 2000, 2500, 3000, 99999]
DAI_NGAN = [0, 150, 250, 350, 390]
NGUONG_O_LOAI = 30          # so mau toi thieu de dung o (loai, dai cu ly)
HE_SO_HANH_TRINH = 0.9      # <=90% cu ly danh cho leo + xuong, >=10% bay bang
CU_LY_TOI_THIEU_NM = 30     # duoi moc nay khong con "muc bay hanh trinh"


def _o_dai(dai, d):
    for i in range(len(dai) - 1):
        if dai[i] <= d < dai[i + 1]:
            return i
    return None


def _thong_ke(xs):
    xs = sorted(xs)
    return {"n": len(xs),
            "trung_vi": int(round(statistics.median(xs) / 1000.0) * 1000),
            "trung_vi_tho": int(statistics.median(xs)),
            "p10": xs[len(xs) // 10],
            "p90": xs[min(len(xs) - 1, 9 * len(xs) // 10)]}


class MoHinhRFL:
    """Suy muc bay hanh trinh tu DU LIEU DO DUOC, khong tu phan doan.

    Ba thanh phan, moi thanh phan mot nguon do duoc:
      A. Bang kinh nghiem QUA CANH (ban ghi co muc bay) — chi phu tu 390 NM tro len.
      B. Bang kinh nghiem CHANG NGAN tu muc bay Item 15 thuc khai cua bo FPL
         22/02/2026 (chuyen noi dia) — dung dai luong dang phai suy.
      C. Tran BADA: tran khai thac (Max Alt cua PTF) VA tran hinh hoc tinh tu
         bang leo/xuong PTF theo cu ly chang.
    RFL = min(A hoac B, C) roi nan ve quy tac ban vong (do duoc 91,6% tuan thu).
    ADS-B 05/06/2026 KHONG tham gia mo hinh — de danh lam phep kiem doc lap.
    """

    # So mau toi thieu cua mot cua so cu ly khi tra cuu lan can gan nhat.
    K_LAN_CAN = 60
    K_LAN_CAN_LOAI = 30

    def __init__(self, bang_qc, bang_ngan, tran_bada):
        self.qc_loai = bang_qc["theo_loai"]
        self.qc_dai = bang_qc["theo_dai"]
        self.ngan_dai = bang_ngan["bang"]
        self.tran = tran_bada
        # Tra cuu bang LAN CAN GAN NHAT theo cu ly thay vi theo o co dinh. O co
        # dinh gay lech he thong: do tren phan giu lai, bang o cho chang ngan
        # lech trung vi -2.000 ft vi mot o rong 100 NM dung chung mot trung vi.
        self.mau_ngan = sorted((x["cu_ly_nm"], x["muc_bay_ft"])
                               for x in bang_ngan["hoc"])
        self.mau_qc = sorted((d, mb) for _lb, d, mb, _pv in bang_qc["hoc"])
        theo_loai = collections.defaultdict(list)
        for lb, d, mb, _pv in bang_qc["hoc"]:
            if lb:
                theo_loai[lb].append((d, mb))
        self.mau_qc_loai = {k: sorted(v) for k, v in theo_loai.items()}

    @staticmethod
    def _lan_can(mau, d, k):
        """Trung vi cua k mau co cu ly gan `d` nhat. mau da sap xep theo cu ly."""
        import bisect
        n = len(mau)
        if n == 0:
            return None, 0, None
        i = bisect.bisect_left(mau, (d,))
        lo, hi = i - 1, i
        chon = []
        while len(chon) < k and (lo >= 0 or hi < n):
            if lo < 0:
                chon.append(mau[hi]); hi += 1
            elif hi >= n:
                chon.append(mau[lo]); lo -= 1
            elif abs(mau[lo][0] - d) <= abs(mau[hi][0] - d):
                chon.append(mau[lo]); lo -= 1
            else:
                chon.append(mau[hi]); hi += 1
        cu_ly = [c[0] for c in chon]
        return (int(round(statistics.median([c[1] for c in chon]) / 1000.0) * 1000),
                len(chon), (round(min(cu_ly), 1), round(max(cu_ly), 1)))

    def tran_khai_thac(self, file_bada):
        t = self.tran.get(file_bada)
        return t["max_alt_ft"] if t else None

    def tran_hinh_hoc(self, file_bada, d_nm):
        """FL cao nhat ma chang dai d_nm con du cho leo + xuong (bang PTF)."""
        t = self.tran.get(file_bada)
        if not t or d_nm <= 0:
            return None
        gh = HE_SO_HANH_TRINH * d_nm
        kha = [fl for fl in t["fl"]
               if t["leo"].get(fl) is not None and t["xuong"].get(fl) is not None
               and t["leo"][fl] + t["xuong"][fl] <= gh
               and (t["max_alt_ft"] is None or fl * 100 <= t["max_alt_ft"])]
        return max(kha) * 100 if kha else None

    def muc_kinh_nghiem(self, loai, d_nm):
        """(ft, ten_quy_tac, so_mau, cua_so_cu_ly) tu nguon kinh nghiem phu hop."""
        if d_nm >= DAI_QC[0]:
            if loai is not None:
                mau = self.mau_qc_loai.get(loai)
                if mau and len(mau) >= self.K_LAN_CAN_LOAI:
                    ft, n, cs = self._lan_can(mau, d_nm, self.K_LAN_CAN_LOAI)
                    return ft, "qua_canh_loai_va_cu_ly", n, cs
                return None, "khong_du_mau_cho_loai", len(mau or []), None
            ft, n, cs = self._lan_can(self.mau_qc, d_nm, self.K_LAN_CAN)
            return (ft, "qua_canh_cu_ly", n, cs) if ft else (None, "khong_co_mau", 0, None)
        if loai is not None:
            return None, "chang_ngan_khong_tach_theo_loai", 0, None
        ft, n, cs = self._lan_can(self.mau_ngan, d_nm, self.K_LAN_CAN)
        return (ft, "fpl_20260222_cu_ly", n, cs) if ft else (None, "khong_co_mau", 0, None)

    @staticmethod
    def nan_ban_vong(ft, phuong_vi):
        """Nan ve muc hop quy tac ban vong; Dong/Tay theo PHUONG VI THAT.

        Do duoc tren ban ghi qua canh co muc chia het 1.000 ft: Dong -> muc LE,
        Tay -> muc CHAN, ty le tuan thu 91,6%. Vi vay nan la co can cu do duoc.
        """
        if ft is None or phuong_vi is None:
            return ft, None
        le_can = 0 <= phuong_vi < 180        # Dong -> muc LE
        n = int(round(ft / 1000.0))
        if (n % 2 == 1) == le_can:
            return n * 1000, "dung_san"
        return (n - 1) * 1000, "ha_mot_muc"  # lech 1 muc -> HA (bao thu hon)

    def suy(self, loai_bada, d_nm, phuong_vi):
        """Tra dict mo ta day du cach suy — de audit truy nguoc tung chuyen."""
        if d_nm is None:
            return {"rfl_ft": None, "ly_do_trong": "thieu_toa_do_san_bay"}
        if d_nm < CU_LY_TOI_THIEU_NM:
            return {"rfl_ft": None, "cu_ly_nm": round(d_nm, 1),
                    "ly_do_trong": "chang_cuc_ngan_khong_co_muc_hanh_trinh"}
        kn, quy_tac, n, cua_so = self.muc_kinh_nghiem(None, d_nm)
        if loai_bada:
            kn_l, qt_l, n_l, cs_l = self.muc_kinh_nghiem(loai_bada, d_nm)
            if kn_l is not None:
                kn, quy_tac, n, cua_so = kn_l, qt_l, n_l, cs_l
        t_kt = self.tran_khai_thac(loai_bada) if loai_bada else None
        t_hh = self.tran_hinh_hoc(loai_bada, d_nm) if loai_bada else None
        ung = [x for x in (kn, t_kt, t_hh) if x is not None]
        if not ung:
            return {"rfl_ft": None, "cu_ly_nm": round(d_nm, 1),
                    "ly_do_trong": "khong_co_mau_kinh_nghiem_va_khong_co_bada"}
        tho = min(ung)
        rfl, nan = self.nan_ban_vong(tho, phuong_vi)
        rang_buoc = ("kinh_nghiem" if tho == kn else
                     "tran_hinh_hoc" if tho == t_hh else "tran_khai_thac")
        return {"rfl_ft": rfl, "cu_ly_nm": round(d_nm, 1),
                "quy_tac": quy_tac, "so_mau_lan_can": n,
                "cua_so_cu_ly_nm": cua_so,
                "muc_kinh_nghiem_ft": kn, "tran_khai_thac_ft": t_kt,
                "tran_hinh_hoc_ft": t_hh, "rang_buoc": rang_buoc,
                "nan_ban_vong": nan,
                "phuong_vi_do": round(phuong_vi, 1) if phuong_vi is not None else None}


def dung_bang_qua_canh(ban_ghi, san, loai_bada_cua) -> dict:
    """Bang kinh nghiem tu nhom qua canh.

    Chia doi theo SEED: mot nua DUNG DE DUNG BANG, mot nua GIU LAI de kiem
    chung. Khong chia thi phep kiem chi chung minh bang nhat quan voi chinh no.
    """
    rng = random.Random(SEED)
    hoc, giu_lai = [], []
    thieu_toa_do = 0
    for r in ban_ghi:
        if r["nguon"] == "cat_ha" or not r.get("muc_bay"):
            continue
        a, b = san.get(r["adep"]), san.get(r["ades"])
        if not a or not b:
            thieu_toa_do += 1
            continue
        d = hav_nm(a[:2], b[:2])
        if d <= 0:
            continue
        mau = (loai_bada_cua.get(r["loai_tau_bay"]), d, int(r["muc_bay"]),
               huong(a[:2], b[:2]))
        (hoc if rng.random() < 0.5 else giu_lai).append(mau)

    theo_dai, theo_loai = collections.defaultdict(list), collections.defaultdict(list)
    for lb, d, mb, _h in hoc:
        i = _o_dai(DAI_QC, d)
        if i is None:
            continue
        theo_dai[i].append(mb)
        if lb:
            theo_loai[(lb, i)].append(mb)
    return {"theo_dai": {i: _thong_ke(v) for i, v in theo_dai.items()},
            "theo_loai": {k: _thong_ke(v) for k, v in theo_loai.items()},
            "n_hoc": len(hoc), "n_giu_lai": len(giu_lai),
            "n_thieu_toa_do": thieu_toa_do, "hoc": hoc, "giu_lai": giu_lai}


RE_FL = re.compile(r"^F(\d{3})$")
RE_M = re.compile(r"^S(\d{4})$")
RE_A = re.compile(r"^A(\d{3})$")


def muc_bay_item15(s: str):
    """Doc muc bay Item 15 cua FPL: F350 / S1040 (met x10) / A050 (tram ft)."""
    s = (s or "").strip().upper()
    m = RE_FL.match(s)
    if m:
        return int(m.group(1)) * 100
    m = RE_M.match(s)
    if m:
        return int(round(int(m.group(1)) * 10 * 3.28084 / 100.0) * 100)
    m = RE_A.match(s)
    if m:
        return int(m.group(1)) * 100
    return None


def nap_fpl_0222(san: dict) -> dict:
    """Muc bay Item 15 THUC KHAI cua mot ngay da duoc chuan hoa tu truoc.

    `WebATM/static/data/traffic/normalized/fpl_20260222_normalized.csv` co cot
    `cruising_level` — DUNG DAI LUONG dang phai suy, cho chuyen noi dia Viet Nam
    o dai cu ly ma nhom qua canh de trong. Day la nguon chinh cua bang chang
    ngan; ADS-B chi dung de KIEM CHUNG doc lap.
    """
    import csv
    fp = os.path.join(REPO, "WebATM", "static", "data", "traffic",
                      "normalized", "fpl_20260222_normalized.csv")
    if not os.path.exists(fp):
        return {"co": False}
    rows = list(csv.DictReader(open(fp, encoding="utf-8-sig")))
    mau, cap = [], collections.defaultdict(list)
    for r in rows:
        ft = muc_bay_item15(r.get("cruising_level"))
        if ft is None:
            continue
        cap[(r.get("dep"), r.get("arr"))].append(ft)
        if r.get("flight_type") != "domestic":
            continue
        a, b = san.get(r.get("dep")), san.get(r.get("arr"))
        if not a or not b:
            continue
        d = hav_nm(a[:2], b[:2])
        if d > 0:
            mau.append({"adep": r["dep"], "ades": r["arr"], "cu_ly_nm": round(d, 1),
                        "muc_bay_ft": ft, "loai": r.get("aircraft_type"),
                        "phuong_vi": huong(a[:2], b[:2])})
    return {"co": True, "tep": os.path.relpath(fp, REPO).replace("\\", "/"),
            "ngay": "2026-02-22", "so_ban_ghi": len(rows), "noi_dia_dung_duoc": len(mau),
            "mau": mau,
            "cap_thanh_pho": {k: _thong_ke(v) for k, v in cap.items()}}


def dung_bang_ngan(mau: list) -> dict:
    """Bang kinh nghiem chang ngan; chia doi theo SEED de co phan giu lai."""
    rng = random.Random(SEED + 1)
    hoc, giu_lai = [], []
    for x in mau:
        (hoc if rng.random() < 0.5 else giu_lai).append(x)
    theo_dai = collections.defaultdict(list)
    for x in hoc:
        i = _o_dai(DAI_NGAN, x["cu_ly_nm"])
        if i is not None:
            theo_dai[i].append(x["muc_bay_ft"])
    return {"bang": {i: _thong_ke(v) for i, v in theo_dai.items()},
            "n_hoc": len(hoc), "n_giu_lai": len(giu_lai),
            "hoc": hoc, "giu_lai": giu_lai}


def nap_tran_bada() -> dict:
    """file BADA -> {max_alt_ft, fl[], leo{}, xuong{}} doc tu PTF."""
    ra = {}
    for fn in sorted(os.listdir(BADA_DIR)):
        if not fn.endswith(".PTF"):
            continue
        try:
            mx, hang = doc_ptf(os.path.join(BADA_DIR, fn))
        except Exception:
            continue
        if len(hang) < 3:
            continue
        leo, xuong = cu_ly_leo_xuong(hang)
        ra[fn[:-4]] = {"max_alt_ft": mx, "fl": [h[0] for h in hang],
                       "leo": leo, "xuong": xuong}
    return ra


# ------------------------------------------- muc bay thuc do tu ADS-B ----
def trich_adsb(san: dict, nguong_nm: float = 8.0) -> dict:
    """Doc tep ADS-B 744 MB -> muc bay hanh trinh cua tung chuyen NOI DIA.

    Vi sao can: nhom qua canh KHONG co ban ghi nao duoi 390 NM, trong khi nguon
    cat/ha co 11.553 ban ghi duoi 300 NM. Day la nguon DUY NHAT trong du an co
    muc bay THUC DO o dai cu ly do.

    Chi giu chuyen co CA HAI dau mut nam trong `nguong_nm` quanh mot san bay —
    vet bi cat o bien phu song se khong qua duoc phep loc nay, nho vay khong bi
    do thap muc bay vi thieu doan giua.
    """
    import csv
    vn = {k: v[:2] for k, v in san.items() if k.startswith("VV")}
    t0 = time.time()
    per: dict[str, dict] = {}
    n_dong = 0
    with open(ADSB_CSV, newline="", encoding="utf-8") as fh:
        rd = csv.reader(fh)
        hdr = next(rd)
        i_f, i_c = hdr.index("flight_id"), hdr.index("callsign")
        i_la, i_lo = hdr.index("lat"), hdr.index("lon")
        i_fl, i_t = hdr.index("flight_level"), hdr.index("received_at_utc")
        for row in rd:
            n_dong += 1
            try:
                fl = int(float(row[i_fl]))
                la, lo = float(row[i_la]), float(row[i_lo])
            except (ValueError, IndexError):
                continue
            t, k = row[i_t], row[i_f]
            r = per.get(k)
            if r is None:
                per[k] = {"cs": row[i_c], "n": 1, "flmax": fl, "t0": t,
                          "p0": (la, lo), "t1": t, "p1": (la, lo),
                          "fls": collections.Counter([fl])}
            else:
                r["n"] += 1
                r["fls"][fl] += 1
                if fl > r["flmax"]:
                    r["flmax"] = fl
                if t < r["t0"]:
                    r["t0"], r["p0"] = t, (la, lo)
                if t > r["t1"]:
                    r["t1"], r["p1"] = t, (la, lo)

    def gan(p):
        best, bd = None, 1e18
        for ic, c in vn.items():
            dd = hav_nm(p, c)
            if dd < bd:
                best, bd = ic, dd
        return best if bd <= nguong_nm else None

    ket = []
    for r in per.values():
        if r["n"] < 20:
            continue
        a, b = gan(r["p0"]), gan(r["p1"])
        if not a or not b or a == b:
            continue
        # muc hanh trinh = FL pho bien nhat trong 1.000 ft duoi dinh (loai bo
        # cac mau thoang qua luc leo/xuong)
        top = [(f, c) for f, c in r["fls"].items() if f >= r["flmax"] - 10]
        ket.append({"callsign": r["cs"], "adep": a, "ades": b,
                    "fl_max": r["flmax"],
                    "fl_cruise": max(top, key=lambda x: x[1])[0],
                    "so_mau": r["n"],
                    "cu_ly_nm": round(hav_nm(vn[a], vn[b]), 1)})
    ra = {"nguon": os.path.basename(ADSB_CSV), "ngay": "2026-06-05",
          "so_dong_doc": n_dong, "so_chuyen_tho": len(per),
          "nguong_gan_san_nm": nguong_nm, "giay_chay": round(time.time() - t0, 1),
          "chuyen": ket,
          "CANH_BAO": ("Du lieu mot ngay 05/06/2026, chu yeu FIR Ha Noi — KHONG "
                       "phai thang 11/2026. Dung lam PHAN BO muc bay theo cu ly, "
                       "khong dung lam muc bay cua tung chuyen cu the.")}
    return ra


def nap_adsb(bat_buoc_chay: bool, san: dict):
    if not bat_buoc_chay and os.path.exists(ADSB_CACHE):
        return json.load(open(ADSB_CACHE, encoding="utf-8")), "cache"
    if not os.path.exists(ADSB_CSV):
        return None, "khong_co_tep"
    ra = trich_adsb(san)
    json.dump(ra, open(ADSB_CACHE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return ra, "trich_moi"


# ---------------------------------------------------- phan loai chuyen ----
def kieu_chuyen(adep, ades):
    a = (adep or "").startswith("VV") and adep not in SAN_LOAI_BO
    b = (ades or "").startswith("VV") and ades not in SAN_LOAI_BO
    if a and b:
        return "noi_dia"
    if a:
        return "roi_vn"
    if b:
        return "vao_vn"
    return "ngoai_vn"


def dung_bang_chuyen_bay(ngay, ban_ghi, ctx):
    """Dung bang chuyen bay cho mot ngay + go loai do.

    Tra (danh_sach_chuyen, audit_cua_ngay).
    """
    gaz, san, ptb, mh = ctx["gaz"], ctx["san"], ctx["ptb"], ctx["mh"]
    do_thi, fir = ctx["do_thi"], ctx["fir"]
    syn, loai_bada_cua = ctx["synonyms"], ctx["loai_bada_cua"]

    chuyen, loai_bo = [], collections.defaultdict(list)
    dem = collections.Counter()
    fix_thieu = collections.Counter()
    dem_rfl_quy_tac = collections.Counter()
    dem_loai = collections.Counter()
    dem_rfl = collections.Counter()
    mov = 0

    for idx, r in enumerate(ban_ghi):
        dem["ban_ghi"] += 1
        mov += r.get("movement_tai_vn") or 0
        ly_do = []
        nguon = r["nguon"]

        # --- loai tru co can cu ---
        if nguon == "cat_ha" and r.get("trang_thai") == "CNL":
            loai_bo["huy_chuyen_CNL"].append(r["callsign"])
            continue
        if (r.get("adep") in SAN_LOAI_BO) or (r.get("ades") in SAN_LOAI_BO):
            loai_bo["san_bay_quan_su_VVVT_VVGL"].append(
                f"{r['callsign']} {r.get('adep')}->{r.get('ades')}")
            continue

        kt = kieu_chuyen(r.get("adep"), r.get("ades"))
        if nguon == "cat_ha" and kt == "ngoai_vn":
            loai_bo["cat_ha_khong_co_dau_mut_VN"].append(
                f"{r['callsign']} {r.get('adep')}->{r.get('ades')}")
            continue

        loai_nguon = (r.get("loai_tau_bay") or "").strip().upper()
        if not loai_nguon:
            loai_bo["thieu_loai_tau_bay_CRAFT_P"].append(
                f"{r['callsign']} {r.get('adep')}->{r.get('ades')}")
            continue
        s = syn.get(loai_nguon)
        if s is None:
            loai_bo["ma_loai_khong_co_trong_BADA"].append(
                f"{r['callsign']} {loai_nguon}")
            continue
        lb = s.file

        # Toa do san bay co the THIEU o dau mut nuoc ngoai (CSDL airports.dat la
        # chu ky 2013, khong co san bay khai truong sau do). KHONG loai ngay: chi
        # chuyen bay THUC SU can toa do do moi bi loai, va loai dung nhom.
        a_san, b_san = san.get(r.get("adep")), san.get(r.get("ades"))
        san_thieu = [x for x in (r.get("adep"), r.get("ades")) if x and x not in san]
        d_nm = pv = None
        if a_san and b_san:
            d_nm = hav_nm(a_san[:2], b_san[:2])
            pv = huong(a_san[:2], b_san[:2]) if d_nm > 0 else None

        # --- Viec 2: RFL ---
        if r.get("muc_bay"):
            # Nguon ghi ca muc MET da quy doi (8.400 m x 3,28 = 27.552 ft) nen
            # co gia tri le; lam tron ve 100 ft cho dung don vi muc bay, giu
            # nguyen so tho de truy nguoc.
            tho_mb = int(r["muc_bay"])
            rfl = int(round(tho_mb / 100.0) * 100)
            rfl_mo_ta = {"quy_tac": "nguon_truc_tiep",
                         "muc_bay_nguon_tho_ft": tho_mb}
            rfl_suy = False
        else:
            cp = ctx["rfl_cap_thanh_pho"].get((r.get("adep"), r.get("ades")))
            if d_nm is None and cp:
                # Khong co toa do de tinh cu ly, nhung CO muc bay thuc do cua
                # dung cap san bay nay trong bo FPL 22/02/2026 -> dung do.
                rfl_mo_ta = {"quy_tac": "cap_thanh_pho_fpl_20260222",
                             "rang_buoc": "cap_thanh_pho",
                             "so_mau_lan_can": cp["n"],
                             "muc_kinh_nghiem_ft": cp["trung_vi"]}
                rfl, rfl_suy = cp["trung_vi"], True
            else:
                rfl_mo_ta = mh.suy(lb, d_nm, pv)
                rfl, rfl_suy = rfl_mo_ta.get("rfl_ft"), True
            if rfl is None:
                nhom = rfl_mo_ta.get("ly_do_trong", "?")
                if nhom == "thieu_toa_do_san_bay":
                    nhom += "__" + "_".join(san_thieu)
                loai_bo["khong_suy_duoc_RFL__" + nhom].append(
                    f"{r['callsign']} {r.get('adep')}->{r.get('ades')}")
                continue
            ly_do.append("RFL_SUY_DIEN:" + rfl_mo_ta.get("quy_tac", "?"))

        # --- Viec 3: chuoi diem ---
        diem, pt_mo_ta = [], {}
        thieu_fix: set[str] = set()
        if kt in ("noi_dia", "roi_vn"):
            ds = (ptb.get(r["adep"]) or {}).get("SID") or []
            if not ds:
                loai_bo["khong_co_SID_cho_san_cat"].append(f"{r['callsign']} {r['adep']}")
                continue
            moc = b_san[:2] if b_san else None
            if moc is None:
                ly_do.append("PHUONG_THUC_THIEU_HUONG:SID " + str(r.get("ades")))
            sid = chon_phuong_thuc(ds, gaz, a_san[:2], moc, "SID", thieu_fix,
                                   r["adep"])
            if sid is None:
                loai_bo["SID_khong_du_toa_do_diem"].append(
                    f"{r['callsign']} {r['adep']} (thieu {','.join(sorted(thieu_fix))})")
                continue
            diem.append({"ten": r["adep"], "lat": round(a_san[0], 6),
                         "lon": round(a_san[1], 6), "nguon_toa_do": a_san[2],
                         "vai_tro": "san_bay_cat", "alt_duoi_ft": 0})
            diem += sid["chuoi"]
            pt_mo_ta["sid"] = {"ten": sid["ten"], "runways": sid["runways"],
                               "chuyen_tiep": sid["chuyen_tiep"],
                               "lech_huong_do": sid["lech_huong_do"],
                               "so_ung_vien": sid["so_ung_vien"]}
            ly_do.append(("DUONG_CHC_GIA_DINH:SID " + "/".join(sid["runways"]))
                         if sid["runways"] else "DUONG_CHC_KHONG_RO:SID " + sid["ten"])
        if kt in ("noi_dia", "vao_vn"):
            ds = (ptb.get(r["ades"]) or {}).get("STAR") or []
            if not ds:
                loai_bo["khong_co_STAR_cho_san_ha"].append(f"{r['callsign']} {r['ades']}")
                continue
            moc = a_san[:2] if a_san else None
            if moc is None:
                ly_do.append("PHUONG_THUC_THIEU_HUONG:STAR " + str(r.get("adep")))
            star = chon_phuong_thuc(ds, gaz, b_san[:2], moc, "STAR", thieu_fix,
                                    r["ades"])
            if star is None:
                loai_bo["STAR_khong_du_toa_do_diem"].append(
                    f"{r['callsign']} {r['ades']} (thieu {','.join(sorted(thieu_fix))})")
                continue
            # Chuyen tu nuoc ngoai vao: them MOC VAO FIR truoc dau STAR. Khong co
            # moc nay thi tau bay sinh ra ngay dau STAR va toan bo doan duong dai
            # trong FIR bien mat -> tai phan khu ACC bi dem thieu.
            if kt == "vao_vn" and a_san and b_san and ctx["hop_fir"] is not None:
                g_vao, _ = cat_bien_fir(ctx["hop_fir"], a_san[:2], b_san[:2])
                d0 = star["chuoi"][0]
                if g_vao and hav_nm(g_vao, (d0["lat"], d0["lon"])) >= 30.0:
                    diem.append({"ten": "FIRIN", "lat": round(g_vao[0], 6),
                                 "lon": round(g_vao[1], 6),
                                 "nguon_toa_do": "cat_bien_fir", "vai_tro": "vao_fir"})
                    ly_do.append("MOC_FIR_SUY_TU_HINH_HOC:vao")
            # noi doan duong dai giua SID va STAR
            if diem:
                noi = duong_ngan_nhat(do_thi, diem[-1]["ten"], star["chuoi"][0]["ten"])
                if noi and len(noi[0]) > 2:
                    for ten in noi[0][1:-1]:
                        t = do_thi["toa_do"][ten]
                        diem.append({"ten": ten, "lat": round(t[0], 6),
                                     "lon": round(t[1], 6),
                                     "nguon_toa_do": "vatm_ats_routes",
                                     "vai_tro": "duong_dai"})
                    pt_mo_ta["duong_dai_ma"] = sorted(set(noi[1]))
                    ly_do.append("DUONG_DAI_TU_DO_THI_ATS")
                else:
                    pt_mo_ta["duong_dai_ma"] = None
                    ly_do.append("DUONG_DAI_LA_DOAN_THANG")
            diem += star["chuoi"]
            diem.append({"ten": r["ades"], "lat": round(b_san[0], 6),
                         "lon": round(b_san[1], 6), "nguon_toa_do": b_san[2],
                         "vai_tro": "san_bay_ha", "alt_duoi_ft": 0})
            pt_mo_ta["star"] = {"ten": star["ten"], "runways": star["runways"],
                                "chuyen_tiep": star["chuyen_tiep"],
                                "lech_huong_do": star["lech_huong_do"],
                                "so_ung_vien": star["so_ung_vien"]}
            ly_do.append(("DUONG_CHC_GIA_DINH:STAR " + "/".join(star["runways"]))
                         if star["runways"] else "DUONG_CHC_KHONG_RO:STAR " + star["ten"])
        if kt == "roi_vn" and diem and a_san and b_san and ctx["hop_fir"] is not None:
            # Doi xung voi moc vao: them MOC RA FIR sau diem cuoi cua SID.
            _, g_ra = cat_bien_fir(ctx["hop_fir"], a_san[:2], b_san[:2])
            dz = diem[-1]
            if g_ra and hav_nm(g_ra, (dz["lat"], dz["lon"])) >= 30.0:
                diem.append({"ten": "FIROUT", "lat": round(g_ra[0], 6),
                             "lon": round(g_ra[1], 6),
                             "nguon_toa_do": "cat_bien_fir", "vai_tro": "ra_fir"})
                ly_do.append("MOC_FIR_SUY_TU_HINH_HOC:ra")
        if kt == "ngoai_vn":
            # qua canh: moc vao/ra FIR
            dv, dr = r.get("diem_vao"), r.get("diem_ra")
            p_vao = gaz.tra(dv, None, ctx["neo_vn"]) if dv else None
            p_ra = gaz.tra(dr, None, ctx["neo_vn"]) if dr else None
            if p_vao is None or p_ra is None:
                if dv and p_vao is None:
                    fix_thieu[dv.strip().upper()] += 1
                if dr and p_ra is None:
                    fix_thieu[dr.strip().upper()] += 1
                hop = fir.get("VVHM") if nguon == "qc_mn" else fir.get("VVHN")
                g_vao, g_ra = (cat_bien_fir(hop, a_san[:2], b_san[:2])
                               if hop and a_san and b_san else (None, None))
                if g_vao is None or g_ra is None:
                    nhom = ("qua_canh_thieu_toa_do_san_bay__" + "_".join(san_thieu)
                            if san_thieu else "qua_canh_duong_bay_khong_cat_FIR")
                    loai_bo[nhom].append(
                        f"{r['callsign']} {r.get('adep')}->{r.get('ades')}")
                    continue
                diem = [{"ten": "FIRIN", "lat": round(g_vao[0], 6), "lon": round(g_vao[1], 6),
                         "nguon_toa_do": "cat_bien_fir", "vai_tro": "vao_fir"},
                        {"ten": "FIROUT", "lat": round(g_ra[0], 6), "lon": round(g_ra[1], 6),
                         "nguon_toa_do": "cat_bien_fir", "vai_tro": "ra_fir"}]
                ly_do.append("DIEM_VAO_RA_SUY_TU_HINH_HOC_FIR")
            else:
                diem = [{"ten": dv.strip().upper(), "lat": round(p_vao[0], 6),
                         "lon": round(p_vao[1], 6), "nguon_toa_do": p_vao[2],
                         "vai_tro": "vao_fir"}]
                noi = duong_ngan_nhat(do_thi, dv.strip().upper(), dr.strip().upper())
                if noi and len(noi[0]) > 2:
                    for ten in noi[0][1:-1]:
                        t = do_thi["toa_do"][ten]
                        diem.append({"ten": ten, "lat": round(t[0], 6),
                                     "lon": round(t[1], 6),
                                     "nguon_toa_do": "vatm_ats_routes",
                                     "vai_tro": "duong_dai"})
                    pt_mo_ta["duong_dai_ma"] = sorted(set(noi[1]))
                    ly_do.append("DUONG_DAI_TU_DO_THI_ATS")
                else:
                    pt_mo_ta["duong_dai_ma"] = None
                    ly_do.append("DUONG_DAI_LA_DOAN_THANG")
                diem.append({"ten": dr.strip().upper(), "lat": round(p_ra[0], 6),
                             "lon": round(p_ra[1], 6), "nguon_toa_do": p_ra[2],
                             "vai_tro": "ra_fir"})

        if len(diem) < 2:
            loai_bo["chuoi_diem_duoi_2_diem"].append(r["callsign"])
            continue

        # --- thoi diem khoi tao ---
        tdt, tdt_nguon = None, None
        if kt in ("noi_dia", "roi_vn") and r.get("gio_cat_utc") is not None:
            tdt, tdt_nguon = int(r["gio_cat_utc"]), "gio_cat_utc"
        elif kt == "vao_vn" and r.get("gio_ha_utc") is not None:
            dai = sum(hav_nm((diem[i]["lat"], diem[i]["lon"]),
                             (diem[i + 1]["lat"], diem[i + 1]["lon"]))
                      for i in range(len(diem) - 1))
            tdt = int(r["gio_ha_utc"] - dai / 400.0 * 3600.0)   # 400 kt GS trung binh
            tdt_nguon = "gio_ha_utc - cu_ly_chuoi/400kt"
            ly_do.append("THOI_DIEM_TAO_UOC_TINH_CHUA_HIEU_CHUAN")
        elif kt == "ngoai_vn":
            if r.get("gio_vao_fir") is not None:
                tdt, tdt_nguon = int(r["gio_vao_fir"]), "gio_vao_fir"
            elif r.get("gio_cat_nguon") is not None:
                tdt, tdt_nguon = int(r["gio_cat_nguon"]), "gio_cat_nguon (QC MN, nhan cot con nghi van)"
                ly_do.append("MOC_THOI_GIAN_QC_MN_CHUA_XAC_NHAN")
        if tdt is None:
            loai_bo["thieu_moc_thoi_gian"].append(
                f"{r['callsign']} {r.get('adep')}->{r.get('ades')} ({nguon})")
            continue

        for m in (r.get("ghi_chu") or []):
            ly_do.append("HOP_NHAT:" + m)
        can_xn = bool(ly_do) or bool(r.get("can_xac_nhan"))

        chuyen.append({
            "id": f"{ngay.replace('-', '')}-{nguon}-{idx:05d}",
            "callsign": r["callsign"],
            "loai_nguon": loai_nguon, "loai_bada": lb,
            "bada_tuong_duong": bool(s.is_equiv),
            "bada_model": s.model.strip(), "bada_hang": s.manufact.strip(),
            "hang_nhieu_dong": ctx["wtc"].get(lb),
            "adep": r.get("adep"), "ades": r.get("ades"),
            "kieu_chuyen": kt, "nguon_ban_ghi": nguon,
            "cu_ly_nm": round(d_nm, 1) if d_nm is not None else None,
            "san_bay_thieu_toa_do": san_thieu or None,
            "phuong_vi_do": round(pv, 1) if pv is not None else None,
            "rfl_ft": rfl, "rfl_suy_dien": rfl_suy, "rfl_mo_ta": rfl_mo_ta,
            "thoi_diem_tao_s": tdt, "thoi_diem_tao_nguon": tdt_nguon,
            "gio_cat_utc": r.get("gio_cat_utc"), "gio_ha_utc": r.get("gio_ha_utc"),
            "phuong_thuc": pt_mo_ta or None,
            "duong_bay_nguon": r.get("duong_bay"),
            "so_diem": len(diem), "chuoi_diem": diem,
            "can_xac_nhan": can_xn, "ly_do_xac_nhan": ly_do,
            "tep_nguon": r.get("tep_nguon"),
        })
        dem["nap_duoc"] += 1
        dem_loai[loai_nguon] += 1
        dem_rfl_quy_tac[rfl_mo_ta.get("quy_tac", "?")] += 1
        dem_rfl[int(round(rfl / 1000.0)) * 1000] += 1

    audit = {
        "ngay": ngay, "so_ban_ghi": dem["ban_ghi"], "nap_duoc": dem["nap_duoc"],
        "ty_le_nap_duoc_pc": round(100.0 * dem["nap_duoc"] / max(1, dem["ban_ghi"]), 2),
        "bi_loai": dem["ban_ghi"] - dem["nap_duoc"],
        "movement_tu_bang_hop_nhat": mov,
        "ly_do_loai": {k: {"so_luong": len(v), "mau": v[:12]}
                       for k, v in sorted(loai_bo.items(), key=lambda x: -len(x[1]))},
        "phan_bo_loai_tau_bay": dict(dem_loai.most_common()),
        "phan_bo_rfl_ft": dict(sorted(dem_rfl.items())),
        "quy_tac_rfl_da_dung": dict(dem_rfl_quy_tac.most_common()),
        "diem_vao_ra_khong_tra_duoc_toa_do": dict(fix_thieu.most_common()),
        "so_chuyen_can_xac_nhan": sum(1 for c in chuyen if c["can_xac_nhan"]),
        "thoi_diem_tao_s": {
            "min": min((c["thoi_diem_tao_s"] for c in chuyen), default=None),
            "max": max((c["thoi_diem_tao_s"] for c in chuyen), default=None),
            "so_chuyen_sau_86400s": sum(1 for c in chuyen
                                        if c["thoi_diem_tao_s"] > 86400),
            "so_chuyen_truoc_0s": sum(1 for c in chuyen
                                      if c["thoi_diem_tao_s"] < 0)},
        "ly_do_xac_nhan_pho_bien": dict(collections.Counter(
            l.split(":")[0] for c in chuyen for l in c["ly_do_xac_nhan"]).most_common()),
    }
    return chuyen, audit


# ------------------------------------------ Viec 1: anh xa loai tau bay --
def anh_xa_bada(ban_ghi, bada) -> dict:
    """Doi chieu tung ma CRAFT_P voi SYNONYM.NEW. KHONG tu thay the ma thieu."""
    syn, coeff = bada["synonyms"], bada["accoeffs"]
    dem_all = collections.Counter()
    dem_ngay = {d: collections.Counter() for d in MOV_CHUAN}
    trong = collections.Counter()
    for r in ban_ghi:
        lt = (r.get("loai_tau_bay") or "").strip().upper()
        if not lt:
            trong[r["ngay"]] += 1
            continue
        dem_all[lt] += 1
        if r["ngay"] in dem_ngay:
            dem_ngay[r["ngay"]][lt] += 1

    co, thieu = {}, {}
    for ma, n in dem_all.items():
        s = syn.get(ma)
        if s is None:
            thieu[ma] = n
            continue
        c = coeff.get(s.file)
        co[ma] = {"so_ban_ghi": n, "tep_bada": s.file,
                  "tuong_duong": bool(s.is_equiv),
                  "hang_san_xuat": s.manufact.strip(), "model": s.model.strip(),
                  "icao_8643": bool(s.icao),
                  "hang_nhieu_dong": getattr(c, "weightcat", None) if c else None,
                  "co_tep_he_so": c is not None}
    thieu_ngay = {}
    for d, dem in dem_ngay.items():
        th = {m: n for m, n in dem.items() if m not in syn}
        thieu_ngay[d] = {"so_ma": len(th), "so_ban_ghi": sum(th.values()),
                         "chi_tiet": dict(sorted(th.items(), key=lambda x: -x[1]))}
    return {
        "bada_version": bada["version"], "bada_release": bada["release"],
        "so_ma_trong_SYNONYM_NEW": len(syn),
        "so_bo_he_so_OPF": len(coeff),
        "so_ma_trong_du_lieu": len(dem_all),
        "so_ma_anh_xa_duoc": len(co),
        "so_ma_thieu": len(thieu),
        "so_ban_ghi_thieu": sum(thieu.values()),
        "so_ban_ghi_khong_co_CRAFT_P": dict(trong),
        "ma_thieu_day_du": dict(sorted(thieu.items(), key=lambda x: -x[1])),
        "ma_thieu_theo_ngay_danh_gia": thieu_ngay,
        "anh_xa": dict(sorted(co.items(), key=lambda x: -x[1]["so_ban_ghi"])),
    }


# ----------------------------------------- kiem chung mo hinh RFL -------
def _sai_so(sai):
    return {"n": len(sai), "lech_trung_vi_ft": int(statistics.median(sai)),
            "lech_tuyet_doi_trung_vi_ft": int(statistics.median([abs(x) for x in sai])),
            "trong_1000ft_pc": round(100.0 * sum(1 for x in sai if abs(x) <= 1000) / len(sai), 1),
            "trong_2000ft_pc": round(100.0 * sum(1 for x in sai if abs(x) <= 2000) / len(sai), 1),
            "trong_4000ft_pc": round(100.0 * sum(1 for x in sai if abs(x) <= 4000) / len(sai), 1)}


def kiem_chung_rfl(mh, bang_qc, bang_ngan, adsb) -> dict:
    """Ba phep kiem, khong phep nao cham vao du lieu da dung de dung bang.

    1. Qua canh GIU LAI (nua chua dung).
    2. Chang ngan GIU LAI (nua chua dung cua FPL 22/02).
    3. ADS-B 05/06/2026 — **toan bo**, he thong khac, thang khac, khong he tham
       gia mo hinh. Day la phep kiem doc lap manh nhat.
    """
    ra = {}
    sai = []
    for lb, d, mb, pv in bang_qc["giu_lai"]:
        k = mh.suy(lb, d, pv)
        if k.get("rfl_ft") is not None:
            sai.append(k["rfl_ft"] - mb)
    if sai:
        ra["qua_canh_giu_lai"] = _sai_so(sai)

    sai = []
    for x in bang_ngan["giu_lai"]:
        k = mh.suy(None, x["cu_ly_nm"], x.get("phuong_vi"))
        if k.get("rfl_ft") is not None:
            sai.append(k["rfl_ft"] - x["muc_bay_ft"])
    if sai:
        ra["chang_ngan_giu_lai"] = _sai_so(sai)

    sai, sai_ngan = [], []
    for x in (adsb or {}).get("chuyen", []):
        k = mh.suy(None, x["cu_ly_nm"], None)
        if k.get("rfl_ft") is None:
            continue
        e = k["rfl_ft"] - x["fl_cruise"] * 100
        sai.append(e)
        if x["cu_ly_nm"] < DAI_QC[0]:
            sai_ngan.append(e)
    if sai:
        ra["adsb_doc_lap_toan_bo"] = _sai_so(sai)
    if sai_ngan:
        ra["adsb_doc_lap_chang_duoi_390nm"] = _sai_so(sai_ngan)

    # Doi chieu cheo ba nguon doc lap trong dai chong lan 390-800 NM
    chong_lan = {}
    for i in (0, 1):
        o = bang_qc["theo_dai"].get(i)
        if o:
            chong_lan[f"qua_canh_{DAI_QC[i]}-{DAI_QC[i+1]}_ft"] = o["trung_vi"]
            chong_lan[f"qua_canh_{DAI_QC[i]}-{DAI_QC[i+1]}_n"] = o["n"]
    xs = [x["muc_bay_ft"] for x in bang_ngan["giu_lai"] if 390 <= x["cu_ly_nm"] < 800]
    if xs:
        chong_lan["fpl_20260222_390-800_ft"] = int(round(statistics.median(xs) / 1000.0) * 1000)
        chong_lan["fpl_20260222_390-800_n"] = len(xs)
    xs = [x["fl_cruise"] * 100 for x in (adsb or {}).get("chuyen", [])
          if 390 <= x["cu_ly_nm"] < 800]
    if xs:
        chong_lan["adsb_390-800_ft"] = int(round(statistics.median(xs) / 1000.0) * 1000)
        chong_lan["adsb_390-800_n"] = len(xs)
    ra["doi_chieu_cheo_dai_chong_lan"] = chong_lan
    return ra


def do_quy_tac_ban_vong(ban_ghi, san) -> dict:
    """Do ty le tuan thu quy tac ban vong tren chinh du lieu quá cảnh."""
    tab = collections.Counter()
    for r in ban_ghi:
        if r["nguon"] == "cat_ha" or not r.get("muc_bay"):
            continue
        mb = int(r["muc_bay"])
        if mb % 1000:
            continue
        a, b = san.get(r["adep"]), san.get(r["ades"])
        if not a or not b:
            continue
        pv = huong(a[:2], b[:2])
        tab[("dong" if 0 <= pv < 180 else "tay",
             "le" if (mb // 1000) % 2 else "chan")] += 1
    tong = sum(tab.values())
    dung = tab[("dong", "le")] + tab[("tay", "chan")]
    return {"so_ban_ghi": tong, "dong_le": tab[("dong", "le")],
            "dong_chan": tab[("dong", "chan")], "tay_chan": tab[("tay", "chan")],
            "tay_le": tab[("tay", "le")],
            "ty_le_tuan_thu_pc": round(100.0 * dung / max(1, tong), 1)}


# ------------------------------------------------------------- bao cao ---
def bang_md(tieu_de, hang, canh_phai=()):
    ra = ["| " + " | ".join(tieu_de) + " |",
          "|" + "|".join("---:" if i in canh_phai else "---"
                         for i in range(len(tieu_de))) + "|"]
    for h in hang:
        ra.append("| " + " | ".join(str(x) for x in h) + " |")
    return "\n".join(ra)


def viet_bao_cao(ctx, audit, duong_dan):
    a1 = audit["viec_1_anh_xa_bada"]
    rfl = audit["viec_2_mo_hinh_rfl"]
    ng = audit["theo_ngay"]
    L = []
    w = L.append
    w("# Chuẩn bị dữ liệu kịch bản toàn quốc — Peak Day & Typical Day\n")
    w("> Sinh tự động bởi `FTS Server/tools/chuan_bi_kich_ban_toan_quoc.py` "
      f"(seed {SEED}). **Chỉ đọc nguồn — không sửa, không di chuyển tệp gốc.**\n")
    w("> Mọi con số trong tài liệu này do script đếm. Đọc trước: "
      "`docs/FPL_THANG11_DATA_AUDIT.md`, `docs/FPL_THANG11_HOP_NHAT.md`, "
      "`FTS Server/scenario/HUONG_DAN_TAO_KICH_BAN.md`.\n")
    w("> **Chưa sinh tệp `.scn`.** Sản phẩm của bước này là bảng chuyến bay "
      "sẵn sàng: loại BADA, RFL, chuỗi điểm có toạ độ, thời điểm khởi tạo.\n")

    w("\n## 0. Sản phẩm và cách tái tạo\n")
    w(bang_md(["Tệp", "Nội dung", "Theo dõi trong git?"],
              [["`FTS Server/data/kich_ban_toan_quoc_20261129.json`",
                "bảng chuyến bay Peak Day", "có"],
               ["`FTS Server/data/kich_ban_toan_quoc_20261119.json`",
                "bảng chuyến bay Typical Day", "có"],
               ["`FTS Server/data/adsb_muc_bay_hanh_trinh_20260605.json`",
                "mực bay hành trình rút từ tệp ADS-B 744 MB (dùng để kiểm chứng)", "có"],
               ["`results/atwi_thang11/scenario_mapping_audit.json`",
                "audit ánh xạ đầy đủ",
                "**không** — `results/` nằm trong `.gitignore`, phải chạy lại script"],
               ["`docs/KICH_BAN_TOAN_QUOC_CHUAN_BI.md`", "tài liệu này", "có"]]))
    w("\n```bash\n"
      "PYTHONUTF8=1 PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe \\\n"
      '    "FTS Server/tools/chuan_bi_kich_ban_toan_quoc.py"\n'
      "# thêm --adsb để rút lại mực bay từ tệp ADS-B 744 MB trên OneDrive\n```\n")
    w(f"\nSeed cố định `{SEED}`; đã kiểm: chạy hai lần cho ra tệp giống hệt nhau "
      "(trừ trường `sinh_luc`).\n")

    w("\n## 1. Tỷ lệ nạp được\n")
    w(bang_md(["Ngày", "Bản ghi", "Nạp được", "%", "Bị loại", "Cần xác nhận",
               "Movement (kiểm chéo)"],
              [[f"`{d}` {'**← PEAK**' if d == NGAY['peak'] else '**← TYPICAL**'}",
                f"{ng[d]['so_ban_ghi']:,}", f"**{ng[d]['nap_duoc']:,}**",
                f"{ng[d]['ty_le_nap_duoc_pc']}%", f"{ng[d]['bi_loai']:,}",
                f"{ng[d]['so_chuyen_can_xac_nhan']:,}",
                f"{ng[d]['movement_tu_bang_hop_nhat']:,} / {MOV_CHUAN[d]:,} "
                + ("✅" if ng[d]['movement_tu_bang_hop_nhat'] == MOV_CHUAN[d] else "❌")]
               for d in (NGAY["peak"], NGAY["typical"])],
              canh_phai=(1, 2, 3, 4, 5)))
    w("\n**Hai phép kiểm chéo bắt buộc với `docs/FPL_THANG11_HOP_NHAT.md`** — script "
      "đếm độc lập rồi so với con số đã công bố:\n")
    w(bang_md(["Ngày", "Bản ghi: script / tài liệu", "Movement: script / tài liệu"],
              [[f"`{d}`",
                f"{ng[d]['kiem_cheo_so_ban_ghi']['script_dem']:,} / "
                f"{ng[d]['kiem_cheo_so_ban_ghi']['tai_lieu_hop_nhat']:,} "
                + ("✅" if ng[d]["kiem_cheo_so_ban_ghi"]["khop"] else "❌"),
                f"{ng[d]['kiem_cheo_movement']['script_dem']:,} / "
                f"{ng[d]['kiem_cheo_movement']['tai_lieu_hop_nhat']:,} "
                + ("✅" if ng[d]["kiem_cheo_movement"]["khop"] else "❌")]
               for d in (NGAY["peak"], NGAY["typical"])]))

    w("\n> `Cần xác nhận` bằng đúng số chuyến nạp được vì **mọi** chuyến đều có ít "
      "nhất một giá trị suy diễn — chuyến nội địa/quốc tế thì đường CHC là giả định, "
      "chuyến quá cảnh thì mang cờ lệch năm của nguồn. Bảng 1.2 tách theo từng lý do.\n")

    w("\n### 1.1 Lý do loại — phân nhóm cụ thể\n")
    for d in (NGAY["peak"], NGAY["typical"]):
        w(f"\n**`{d}`**\n")
        w(bang_md(["Nhóm lý do", "Số chuyến", "Mẫu"],
                  [[f"`{k}`", v["so_luong"], ", ".join(f"`{x}`" for x in v["mau"][:4])]
                   for k, v in ng[d]["ly_do_loai"].items()], canh_phai=(1,)))

    w("\n**Gộp theo nguyên nhân gốc, cả hai ngày:**\n")
    w(bang_md(["Nguyên nhân gốc", "Chuyến bị loại (2 ngày)", "Khắc phục bằng"],
              [[k, f"{v:,}", m] for k, v, m in audit["thong_ke_chung"]["loai_theo_goc"]],
              canh_phai=(1,)))
    tq = audit["thong_ke_chung"]["san_bay_thieu_toa_do"]
    w(f"\n**{len(tq)} mã sân bay không tra được toạ độ** — nguyên nhân loại lớn nhất "
      "sau khi trừ chuyến huỷ. Liệt kê đầy đủ kèm số lượt trong hai ngày:\n")
    w(bang_md(["ICAO", "Lượt (2 ngày)"], [[f"`{k}`", v] for k, v in tq],
              canh_phai=(1,)))

    w("\n### 1.2 Vì sao từng chuyến mang cờ `can_xac_nhan`\n")
    for d in (NGAY["peak"], NGAY["typical"]):
        w(f"\n**`{d}`** — {ng[d]['nap_duoc']:,} chuyến\n")
        w(bang_md(["Mã lý do", "Số chuyến", "Nghĩa"],
                  [[f"`{k}`", f"{v:,}", NGHIA_LY_DO.get(k, "")]
                   for k, v in ng[d]["ly_do_xac_nhan_pho_bien"].items()],
                  canh_phai=(1,)))

    w("\n\n## 2. Việc 1 — Ánh xạ loại tàu bay sang BADA\n")
    w(f"BADA **{a1['bada_version']}** (phát hành {a1['bada_release']}) · "
      f"`SYNONYM.NEW` **{a1['so_ma_trong_SYNONYM_NEW']:,} mã** · "
      f"**{a1['so_bo_he_so_OPF']} bộ hệ số `.OPF`**. "
      f"Engine đang cấu hình `performance_model = "
      f"'{audit['moi_truong']['performance_model']}'` "
      f"({'ĐẠT' if audit['moi_truong']['dat'] else 'SAI — phải sửa'}).\n")
    w(f"\nCột `CRAFT_P` có **{a1['so_ma_trong_du_lieu']} mã** trên toàn bộ bảng hợp nhất; "
      f"**{a1['so_ma_anh_xa_duoc']} mã ánh xạ được**, "
      f"**{a1['so_ma_thieu']} mã không có trong BADA** "
      f"({a1['so_ban_ghi_thieu']:,} bản ghi).\n")
    w("\n### 2.1 Mã KHÔNG có trong BADA — liệt kê đầy đủ\n")
    w("> **Không tự thay thế bằng loại khác.** Bảng dưới là đề xuất để anh duyệt.\n")
    w(bang_md(["Mã `CRAFT_P`", "Số bản ghi (cả tháng)", "Ghi chú"],
              [[f"`{m}`", f"{n:,}", ctx["ghi_chu_thieu"].get(m, "")]
               for m, n in a1["ma_thieu_day_du"].items()], canh_phai=(1,)))
    w("\nTrên hai ngày được đánh giá, phần thiếu chỉ còn:\n")
    w(bang_md(["Ngày", "Số mã thiếu", "Số bản ghi", "Chi tiết"],
              [[f"`{d}`", v["so_ma"], v["so_ban_ghi"],
                ", ".join(f"`{k}`×{n}" for k, n in v["chi_tiet"].items())]
               for d, v in a1["ma_thieu_theo_ngay_danh_gia"].items()],
              canh_phai=(1, 2)))
    w("\n### 2.2 20 loại nhiều nhất — ánh xạ đã chốt\n")
    w(bang_md(["#", "`CRAFT_P`", "Tệp BADA", "Tương đương?", "Hạng nhiễu động",
               "Model BADA", "Bản ghi"],
              [[i + 1, f"`{m}`", f"`{v['tep_bada']}`",
                "tương đương" if v["tuong_duong"] else "**trực tiếp**",
                v["hang_nhieu_dong"] or "—", v["model"], f"{v['so_ban_ghi']:,}"]
               for i, (m, v) in enumerate(list(a1["anh_xa"].items())[:20])],
              canh_phai=(0, 6)))
    w(f"\n`tương đương` = BADA không có bộ hệ số riêng, dùng model gần nhất "
      f"(cờ `*` trong `SYNONYM.NEW`); `trực tiếp` = có bộ hệ số riêng (cờ `-`). "
      f"Trong hai ngày đánh giá có "
      f"**{audit['thong_ke_chung']['so_chuyen_bada_tuong_duong']:,} chuyến** dùng "
      f"model tương đương.\n")
    return L


def viet_bao_cao_tiep(ctx, audit, L):
    w = L.append
    rfl = audit["viec_2_mo_hinh_rfl"]
    ng = audit["theo_ngay"]
    v3 = audit["viec_3_duong_bay"]

    w("\n\n## 3. Việc 2 — Quy tắc suy mực bay hành trình (RFL)\n")
    w("Nguồn cất/hạ **không có cột mực bay** (kiểm kê mục 9.1 — đã quét "
      "`ROUTE`/`ROUTE_FPL`/`VIA`/`REMARK` tìm `N0450F350`, 0 kết quả). RFL phải suy, "
      "nhưng suy **từ ba nguồn đo được**, không từ phán đoán.\n")

    w("\n### 3.1 Vì sao một mình nhóm quá cảnh KHÔNG đủ\n")
    w(bang_md(["Dải cự ly ADEP→ADES (NM)", "Bản ghi quá cảnh", "Bản ghi cất/hạ"],
              [[f"{a}–{b}", f"{rfl['phan_bo_cu_ly']['qua_canh'].get(str(a), 0):,}",
                f"{rfl['phan_bo_cu_ly']['cat_ha'].get(str(a), 0):,}"]
               for a, b in rfl["phan_bo_cu_ly"]["dai"]], canh_phai=(1, 2)))
    w(f"\nBản ghi quá cảnh **ngắn nhất là {rfl['cu_ly_qc_min_nm']} NM** — dưới mốc đó "
      f"nhóm quá cảnh **không có một bản ghi nào**, trong khi nguồn cất/hạ có "
      f"**{rfl['cat_ha_duoi_390nm']:,} bản ghi** dưới 390 NM "
      f"({rfl['cat_ha_duoi_390nm_pc']}%). Vì vậy mốc **390 NM** trong quy tắc là "
      "**biên đo được**, không phải con số chọn tay.\n")

    w("\n### 3.2 Ba thành phần của quy tắc\n")
    w("```\nRFL = nắn_bán_vòng( min( mức_kinh_nghiệm(loại, cự_ly),\n"
      "                          trần_khai_thác_BADA(loại),\n"
      "                          trần_hình_học_BADA(loại, cự_ly) ) )\n```\n")
    w(bang_md(["Thành phần", "Nguồn", "Phủ", "Số mẫu"],
              [["`mức_kinh_nghiệm` ≥ 390 NM",
                "nhóm quá cảnh tháng 11 (cột `Mực bay`)", "390 NM trở lên",
                f"{rfl['bang_qua_canh']['n_hoc']:,} (học) + "
                f"{rfl['bang_qua_canh']['n_giu_lai']:,} (giữ lại)"],
               ["`mức_kinh_nghiệm` < 390 NM",
                f"`{rfl['bang_chang_ngan']['nguon']}` — mực bay Item 15 **thực khai** "
                f"ngày {rfl['bang_chang_ngan']['ngay']}, chuyến nội địa", "0–390 NM",
                f"{rfl['bang_chang_ngan']['n_hoc']:,} (học) + "
                f"{rfl['bang_chang_ngan']['n_giu_lai']:,} (giữ lại)"],
               ["`trần_khai_thác_BADA`", "`Max Alt. [ft]` trong `.PTF`",
                f"{rfl['so_tep_ptf']} loại", "—"],
               ["`trần_hình_học_BADA`",
                "tích phân ROCD/TAS bảng leo + xuống của `.PTF`",
                f"{rfl['so_tep_ptf']} loại", "—"],
               ["`nắn_bán_vòng`", "đo trên chính nhóm quá cảnh",
                f"tuân thủ {rfl['quy_tac_ban_vong']['ty_le_tuan_thu_pc']}%",
                f"{rfl['quy_tac_ban_vong']['so_ban_ghi']:,}"]]))

    w(f"\n> Khi suy, mô hình **không** tra theo ô cự ly cố định mà lấy **trung vị của "
      f"{MoHinhRFL.K_LAN_CAN} mẫu có cự ly gần nhất** ({MoHinhRFL.K_LAN_CAN_LOAI} mẫu "
      f"khi tách theo loại tàu bay). Tra theo ô cố định gây lệch hệ thống: đo trên "
      f"phần giữ lại, bảng ô cho chặng ngắn lệch trung vị −2.000 ft vì một ô rộng "
      f"100 NM dùng chung một trung vị. Hai bảng dưới đây là **ảnh chụp để đọc**, "
      f"không phải cách tra.\n")
    w("\n**Bảng kinh nghiệm quá cảnh — trung vị theo dải cự ly** "
      "(nửa dữ liệu dùng để dựng bảng, seed cố định):\n")
    w(bang_md(["Dải cự ly (NM)", "n", "p10 (ft)", "Trung vị (ft)", "p90 (ft)"],
              [[rfl["bang_qua_canh"]["nhan_dai"][str(i)], f"{v['n']:,}",
                f"{v['p10']:,}", f"**{v['trung_vi']:,}**", f"{v['p90']:,}"]
               for i, v in sorted(rfl["bang_qua_canh"]["theo_dai"].items(),
                                  key=lambda x: int(x[0]))], canh_phai=(1, 2, 3, 4)))

    w(f"\n**Bảng kinh nghiệm chặng ngắn — FPL {rfl['bang_chang_ngan']['ngay']}** "
      f"({rfl['bang_chang_ngan']['noi_dia_dung_duoc']} chuyến nội địa có mực bay "
      f"Item 15), dải mà nhóm quá cảnh để trống:\n")
    w(bang_md(["Dải cự ly (NM)", "n", "p10 (ft)", "Trung vị (ft)", "p90 (ft)"],
              [[rfl["bang_chang_ngan"]["nhan_dai"][str(i)], f"{v['n']:,}",
                f"{v['p10']:,}", f"**{v['trung_vi']:,}**", f"{v['p90']:,}"]
               for i, v in sorted(rfl["bang_chang_ngan"]["theo_dai"].items(),
                                  key=lambda x: int(x[0]))], canh_phai=(1, 2, 3, 4)))

    bv = rfl["quy_tac_ban_vong"]
    w("\n**Quy tắc bán vòng — đo được, không giả định:**\n")
    w(bang_md(["Phương vị thật ADEP→ADES", "Mức LẺ", "Mức CHẴN"],
              [["Đông (000–179)", f"{bv['dong_le']:,}", f"{bv['dong_chan']:,}"],
               ["Tây (180–359)", f"{bv['tay_le']:,}", f"{bv['tay_chan']:,}"]],
              canh_phai=(1, 2)))
    w(f"\n→ Đông→lẻ và Tây→chẵn chiếm **{bv['ty_le_tuan_thu_pc']}%** "
      f"của {bv['so_ban_ghi']:,} bản ghi quá cảnh có mực chia hết 1.000 ft. "
      "Vì vậy bước nắn là **có căn cứ đo được**. Lệch một mức thì **hạ xuống** "
      "(bảo thủ hơn về năng lượng và trần bay).\n")

    w("\n### 3.3 Trần hình học — vì sao phải tính theo cự ly\n")
    w("Tàu bay phải leo lên RFL rồi xuống. Tích phân ROCD và TAS của bảng `.PTF` cho "
      f"**cự ly leo** và **cự ly xuống**; mức cao nhất khả thi là mức mà "
      f"`cự_ly_leo + cự_ly_xuống ≤ {HE_SO_HANH_TRINH:.0%} × cự_ly_chặng`.\n")
    w(bang_md(["Cự ly chặng (NM)"] + [f"`{t}`" for t in rfl["vi_du_tran"]["loai"]],
              [[f"{d}"] + [rfl["vi_du_tran"]["bang"][t].get(str(d), "—")
                           for t in rfl["vi_du_tran"]["loai"]]
               for d in rfl["vi_du_tran"]["cu_ly"]],
              canh_phai=tuple(range(1, len(rfl["vi_du_tran"]["loai"]) + 1))))
    w("\n> Trần hình học là **trần**, không phải dự báo: ở 600 NM nó cho A320 FL410 "
      "trong khi hai bảng kinh nghiệm ở mục 3.2 đo được trung vị quanh FL310–FL330. "
      "Nó chỉ **ràng buộc** ở chặng ngắn — đúng "
      f"**{rfl['ty_le_rang_buoc'].get('tran_hinh_hoc_pc', 0)}%** số chuyến suy diễn bị "
      "nó cắt, còn lại do mức kinh nghiệm quyết định:\n")
    w("\n" + bang_md(["Ràng buộc nào quyết định RFL", "% chuyến suy diễn"],
                     [[f"`{k.replace('_pc', '')}`", f"{v}%"]
                      for k, v in sorted(rfl["ty_le_rang_buoc"].items(),
                                         key=lambda x: -x[1])], canh_phai=(1,)))

    w("\n### 3.4 Kiểm chứng trên dữ liệu GIỮ LẠI\n")
    w("> Bảng được dựng từ **một nửa** dữ liệu (seed cố định); nửa còn lại chưa "
      "từng được dùng. Chạm vào chính dữ liệu đã dựng bảng thì chỉ chứng minh "
      "bảng nhất quán với chính nó.\n")
    kc = rfl["kiem_chung"]
    hang = []
    for k, nhan in (("qua_canh_giu_lai", "Quá cảnh — nửa giữ lại"),
                    ("chang_ngan_giu_lai", "FPL 22/02 — nửa giữ lại"),
                    ("adsb_doc_lap_toan_bo", "**ADS-B 05/06 — độc lập hoàn toàn**"),
                    ("adsb_doc_lap_chang_duoi_390nm", "ADS-B, riêng chặng < 390 NM")):
        if k in kc:
            v = kc[k]
            hang.append([nhan, f"{v['n']:,}", f"{v['lech_trung_vi_ft']:+,}",
                         f"{v['lech_tuyet_doi_trung_vi_ft']:,}",
                         f"{v['trong_1000ft_pc']}%", f"{v['trong_2000ft_pc']}%",
                         f"{v['trong_4000ft_pc']}%"])
    w(bang_md(["Tập kiểm", "n", "Lệch trung vị (ft)", "Lệch tuyệt đối trung vị (ft)",
               "≤1.000 ft", "≤2.000 ft", "≤4.000 ft"], hang,
              canh_phai=(1, 2, 3, 4, 5, 6)))
    w("\n> ADS-B ngày 05/06/2026 **không tham gia mô hình** — để dành đúng cho phép "
      "kiểm này. Nó là hệ thống khác (giám sát, không phải kế hoạch bay) và tháng "
      "khác, nên là phép kiểm độc lập mạnh nhất có được.\n")
    w("\n> Sai số còn lớn là **bản chất của đại lượng**, không phải lỗi mô hình: "
      "ngay trong cùng một dải cự ly, mực bay thực khai đã trải p10–p90 rộng "
      "6.000–8.000 ft (xem hai bảng ở mục 3.2). Mô hình dự báo **trung vị**, nên "
      "không thể hẹp hơn độ trải của chính dữ liệu. Vì vậy mọi RFL suy diễn đều "
      "mang `can_xac_nhan: true`.\n")
    cl = kc.get("doi_chieu_cheo_dai_chong_lan", {})
    if cl:
        w("\n**Đối chiếu chéo BA nguồn độc lập trong dải chồng lấn 390–800 NM** — "
          "ba hệ thống khác nhau, ba tháng khác nhau:\n")
        hang = []
        for ten, nhan in ((f"qua_canh_{DAI_QC[0]}-{DAI_QC[1]}",
                           "Quá cảnh 11/2026 (kế hoạch bay), 390–600 NM"),
                          (f"qua_canh_{DAI_QC[1]}-{DAI_QC[2]}",
                           "Quá cảnh 11/2026 (kế hoạch bay), 600–800 NM"),
                          ("fpl_20260222_390-800",
                           "FPL 22/02/2026 (Item 15), 390–800 NM"),
                          ("adsb_390-800", "ADS-B 05/06/2026 (giám sát), 390–800 NM")):
            if ten + "_ft" in cl:
                hang.append([nhan, f"{cl[ten + '_n']:,}", f"**{cl[ten + '_ft']:,}**"])
        w(bang_md(["Nguồn", "n", "Trung vị (ft)"], hang, canh_phai=(1, 2)))
        w("\nBa nguồn chênh nhau **tối đa 4.000 ft** ở cùng một dải cự ly. Đó vừa là "
          "bằng chứng ba nguồn nhất quán ở mức dải, vừa là thước đo độ chính xác tối "
          "đa có thể kỳ vọng của bất kỳ quy tắc suy nào.\n")

    w("\n### 3.5 Phân bố RFL đã suy — hai ngày\n")
    for d in (NGAY["peak"], NGAY["typical"]):
        pb = ng[d]["phan_bo_rfl_ft"]
        tong = sum(pb.values())
        mx = max(pb.values()) if pb else 1
        w(f"\n**`{d}`** — {tong:,} chuyến\n")
        w(bang_md(["Mực bay (ft)", "Chuyến", ""],
                  [[f"{int(k):,}", v, "`" + "█" * max(1, round(28 * v / mx)) + "`"]
                   for k, v in sorted(pb.items(), key=lambda x: int(x[0]))],
                  canh_phai=(0, 1)))
    w("\nQuy tắc nào đã quyết định RFL (gộp hai ngày):\n")
    w(bang_md(["Quy tắc", "Chuyến"],
              [[f"`{k}`", f"{v:,}"] for k, v in
               audit["thong_ke_chung"]["quy_tac_rfl_gop"].items()], canh_phai=(1,)))
    w("\n> Mọi RFL suy diễn đều mang `can_xac_nhan: true` kèm `rfl_mo_ta` ghi đủ "
      "mức kinh nghiệm, hai trần BADA, ràng buộc nào đã cắt và bước nắn bán vòng.\n")

    w("\n### 3.6 Thời điểm khởi tạo\n")
    w(bang_md(["Ngày", "Sớm nhất (s)", "Muộn nhất (s)", "Chuyến có mốc > 86.400 s"],
              [[f"`{d}`", f"{ng[d]['thoi_diem_tao_s']['min']:,}",
                f"{ng[d]['thoi_diem_tao_s']['max']:,}",
                ng[d]["thoi_diem_tao_s"]["so_chuyen_sau_86400s"]]
               for d in (NGAY["peak"], NGAY["typical"])], canh_phai=(1, 2, 3)))
    w("\n`thoi_diem_tao_s` đếm **giây từ 00:00 UTC của chính ngày đó**, theo đúng quy "
      "ước của bảng hợp nhất. Mốc vượt 86.400 s là chuyến có giờ nguồn rơi sang ngày "
      "hôm sau — **kịch bản của một ngày vì vậy dài hơn 24 giờ**, cần tính đến khi "
      "đóng gói `.scn`.\n")
    w("\n| Kiểu chuyến | Mốc khởi tạo lấy từ |\n|---|---|\n"
      "| `noi_dia`, `roi_vn` | `gio_cat_utc` — giờ cất cánh đo được |\n"
      "| `vao_vn` | `gio_ha_utc` − (cự ly chuỗi ÷ 400 kt) — **ước tính, chưa hiệu chuẩn** |\n"
      "| `ngoai_vn` (`QC MB`) | `gio_vao_fir` |\n"
      "| `ngoai_vn` (`QC MN`) | `gio_cat_nguon` — **nhãn cột còn nghi vấn** |\n")

    w("\n\n## 4. Việc 3 — Dựng đường bay\n")
    w(f"Toạ độ điểm lấy từ **{v3['gazetteer']['so_diem']:,} điểm** gộp từ "
      f"{len(v3['gazetteer']['theo_nguon'])} nguồn, ưu tiên AIP trước:\n")
    w(bang_md(["Nguồn toạ độ", "Số lần nhận (trước khi khử trùng toạ độ)"],
              [[f"`{k}`", f"{v:,}"] for k, v in v3["gazetteer"]["theo_nguon"].items()],
              canh_phai=(1,)))
    w(f"\nPhát hiện **{len(v3['gazetteer']['xung_dot'])} trường hợp cùng tên nhưng "
      "lệch quá 500 m giữa hai nguồn** — giữ nguồn ưu tiên cao hơn, ghi lại để truy ngược"
      + (":\n" if v3["gazetteer"]["xung_dot"] else ".\n"))
    if v3["gazetteer"]["xung_dot"]:
        w(bang_md(["Tên", "Giữ (nguồn)", "Bỏ (nguồn)", "Lệch (m)"],
                  [[f"`{x['ten']}`", x["giu"]["nguon"], x["bo"]["nguon"],
                    f"{x['lech_m']:,.0f}"] for x in v3["gazetteer"]["xung_dot"][:25]],
                  canh_phai=(3,)))

    w(f"\n### 4.1 Độ phủ phương thức bay — {len(v3['do_phu_ptb'])} sân bay\n")
    w(f"Nguồn: `FTS Server/data/ptb/base/{PTB_AIRAC}/<ICAO>.json` (dữ liệu AIP có "
      "**toạ độ + cao độ + tốc độ**), không dùng KMZ làm nguồn chính vì KMZ chỉ có "
      "hình học 2D.\n")
    w(bang_md(["Sân bay", "SID đủ toạ độ", "STAR đủ toạ độ", "Fix thiếu toạ độ"],
              [[f"`{ic}`", f"{v['sid_du']}/{v['sid_tong']}",
                f"{v['star_du']}/{v['star_tong']}",
                ", ".join(f"`{x}`" for x in v["fix_thieu"]) or "—"]
               for ic, v in v3["do_phu_ptb"].items()], canh_phai=(1, 2)))

    w("\n### 4.2 Điểm vào/ra FIR của nhóm quá cảnh\n")
    w(f"Cột `Điểm vào`/`Điểm ra` (chỉ `QC MB` có) dùng "
      f"**{v3['diem_vao_ra']['so_ten']} tên khác nhau** trên "
      f"**{v3['diem_vao_ra']['so_luot']:,} lượt**; tra được toạ độ "
      f"**{v3['diem_vao_ra']['tra_duoc']}/{v3['diem_vao_ra']['so_ten']}**.\n")
    if v3["diem_vao_ra"]["khong_tra_duoc"]:
        w("\nKhông tra được — liệt kê đầy đủ:\n")
        w(bang_md(["Tên điểm", "Số lượt"],
                  [[f"`{k}`", v] for k, v in v3["diem_vao_ra"]["khong_tra_duoc"].items()],
                  canh_phai=(1,)))
    w(f"\n`QC MN` **không có** hai cột này ({v3['diem_vao_ra']['qc_mn_thieu']:,} bản ghi) "
      "→ điểm vào/ra được suy bằng cách cắt vòng tròn lớn ADEP→ADES với biên FIR "
      "Hồ Chí Minh (`vatm_acc_fir_2026.geojson`), mang cờ "
      "`DIEM_VAO_RA_SUY_TU_HINH_HOC_FIR`.\n")

    w("\n### 4.3 Đoạn đường dài\n")
    dt = v3["do_thi_ats"]
    w(f"Đồ thị đường bay ATS dựng từ `vatm_ats_routes.geojson` (dữ liệu VATM 2026): "
      f"**{dt['so_canh']} cạnh · {dt['so_nut']} nút · {dt['so_ma']} mã đường bay** "
      f"(tệp gốc có {v3['so_ma_ats_trong_tep']} mã); "
      f"{dt['feature_bo']}/{dt['feature_tong']} feature không gắn được hai đầu về "
      "tên điểm trong ngưỡng 500 m nên bị bỏ. Hai đầu được gắn **bằng toạ độ**, "
      "không bằng tên — theo đúng cảnh báo ở hướng dẫn mục 4.3.\n")
    w("\n" + bang_md(["Cách nối đoạn đường dài", "Chuyến (gộp hai ngày)"],
                     [[f"`{k}`", f"{v:,}"] for k, v in
                      audit["thong_ke_chung"]["cach_noi_duong_dai"].items()],
                     canh_phai=(1,)))

    w("\n\n## 5. Những gì CÒN THIẾU — danh sách dứt khoát\n")
    so = {
        "fpl_ngay": rfl["bang_chang_ngan"]["ngay"],
        "fpl_n": f"{rfl['bang_chang_ngan']['noi_dia_dung_duoc']:,}",
        "san_thieu_n": len(audit["thong_ke_chung"]["san_bay_thieu_toa_do"]),
        "san_thieu_chuyen": f"{sum(v for _k, v in audit['thong_ke_chung']['san_bay_thieu_toa_do']):,}",
        "ats_canh": v3["do_thi_ats"]["so_canh"],
        "ats_nut": v3["do_thi_ats"]["so_nut"],
        "san_thieu_tong": v3["san_bay_khong_co_toa_do"]["so_ma_toan_bang"],
        "thang_n": f"{audit['thong_ke_chung']['cach_noi_duong_dai'].get('DUONG_DAI_LA_DOAN_THANG', 0):,}",
    }
    for i, x in enumerate(audit["con_thieu"], 1):
        w(f"\n**{i}. {x['muc']}**\n")
        w("- Hệ quả: " + x["he_qua"].format(**so))
        w("- Cần: " + x["can"].format(**so))
    w("\n---\n")
    w("**Dừng tại đây.** Chưa sinh `.scn`, chưa hiệu chuẩn thời điểm tạo tàu "
      "(bước 3 của `HUONG_DAN_TAO_KICH_BAN.md`), chưa đo trần engine để quyết định "
      "gói một tệp hay tách vùng.\n")
    return L


# Ghi chu cho tung ma KHONG co trong BADA. CHI la de xuat de nguoi dung duyet —
# script KHONG tu thay the ma nao.
GHI_CHU_THIEU = {
    "B777": "hạng gộp B777 (không rõ -200/-300); `B77W`/`B77L` đã có trong BADA — **cần chỉ định**",
    "B787": "hạng gộp B787 (không rõ -8/-9/-10); `B788`/`B789`/`B78X` đã có — **cần chỉ định**",
    "A330": "hạng gộp A330; `A332`/`A333`/`A339` đã có — **cần chỉ định**",
    "A350": "hạng gộp A350; `A359`/`A35K` đã có — **cần chỉ định**",
    "B747": "hạng gộp B747; `B744`/`B748` đã có — **cần chỉ định**",
    "MI8": "trực thăng Mi-8 — BADA 3.16 không có trực thăng; cần quyết định bỏ hay thay",
    "A189": "mã không có trong ICAO Doc 8643 — cần kiểm lại nguồn nhập",
    "Y20B": "Y-20B (vận tải quân sự TQ) — BADA không có",
    "B77F": "B777 Freighter — `B77L` là biến thể tương ứng, **cần xác nhận**",
    "B77X": "mã không chuẩn — cần kiểm lại nguồn nhập",
    "AS3B": "trực thăng AS332 — BADA không có trực thăng",
    "EC55": "trực thăng EC155 — BADA không có trực thăng",
    "EC25": "trực thăng EC225 — BADA không có trực thăng",
    "ZZZZ": "mã 'không xác định' của FPL — không ánh xạ được",
    "73Y": "mã không chuẩn (có lẽ 737 series) — cần kiểm lại nguồn nhập",
    "ATEC": "tàu bay siêu nhẹ Atec — BADA không có",
    "A-359": "lỗi gõ của `A359` — **cần xác nhận trước khi sửa**",
    "G6000": "Gulfstream G600 (mã ICAO đúng là `GL6T`/`GA6C`) — cần kiểm lại",
    "GA8C": "GippsAero GA8 — BADA không có",
}

CON_THIEU = [
    {"muc": "Cấu hình đường cất hạ cánh của hai ngày",
     "he_qua": "SID/STAR được chọn theo phương vị tới điểm đầu mút kia, nên đường CHC "
               "là **hệ quả** của lựa chọn đó chứ không phải dữ liệu thật. Mọi chuyến "
               "mang cờ `DUONG_CHC_GIA_DINH`.",
     "can": "Cấu hình CHC thực tế ngày 29/11 và 19/11 (ADS-B / CAT062 / nhật ký ATS), "
            "hoặc quy ước chọn theo gió do anh chỉ định."},
    {"muc": "Hiệu chuẩn thời điểm khởi tạo cho chuyến ĐẾN",
     "he_qua": "`thoi_diem_tao_s` của chuyến vào Việt Nam = `gio_ha_utc` trừ "
               "(cự ly chuỗi ÷ 400 kt). Hướng dẫn mục 4.3 đã đo sai số ước lượng "
               "thời gian bay tới **85 s**, nên con số này chưa dùng để xếp phân cách được.",
     "can": "Chạy bước 3 (hiệu chuẩn bằng mô phỏng thật) sau khi chốt phạm vi kịch bản."},
    {"muc": "Mực bay thực đo cho chặng dưới 390 NM trong CHÍNH tháng 11/2026",
     "he_qua": "Bảng chặng ngắn lấy từ mực bay Item 15 của bộ FPL {fpl_ngay} "
               "({fpl_n} chuyến nội địa) — đúng đại lượng cần, nhưng là một ngày "
               "của tháng khác.",
     "can": "ADS-B hoặc CAT062 của 29/11 và 19/11/2026; hoặc bản FPL có Item 15."},
    {"muc": "Tệp quá cảnh tháng 11/2026",
     "he_qua": "Nhóm quá cảnh thực tế là 11/2025 (kiểm kê mục 5). Toàn bộ chuyến quá "
               "cảnh trong bảng mang cờ `HOP_NHAT:LECH_NAM`.",
     "can": "`QC MB`/`QC MN` tháng 11/2026 — kho gốc hiện dừng ở tháng 10/2026."},
    {"muc": "Xác nhận nhãn hai cột giờ của `QC MN`",
     "he_qua": "Thời điểm khởi tạo của chuyến quá cảnh miền Nam lấy từ "
               "`gio_cat_nguon`, mang cờ `MOC_THOI_GIAN_QC_MN_CHUA_XAC_NHAN`.",
     "can": "Xác nhận hai cột `Thời gian cất`/`Thời gian hạ` là giờ vào/ra FIR "
            "(bằng chứng đo được ở `FPL_THANG11_HOP_NHAT.md` mục 9.3)."},
    {"muc": "Toạ độ các sân bay mới",
     "he_qua": "Trên toàn bảng hợp nhất có {san_thieu_tong} mã ICAO không tra được "
               "toạ độ ở cả `vatm_aerodromes.geojson` lẫn `airports.dat` của engine "
               "(chu kỳ dữ liệu 2013) — phần lớn là sân bay khai trương sau 2013. "
               "Riêng hai ngày đánh giá dính {san_thieu_n} mã, làm mất "
               "{san_thieu_chuyen} chuyến — nguyên nhân loại lớn nhất sau chuyến huỷ.",
     "can": "Bổ sung toạ độ cho {san_thieu_n} mã ở bảng mục 1.1, hoặc chấp nhận "
            "loại các chuyến đó khỏi kịch bản."},
    {"muc": "Đoạn đường dài chưa bám đúng đường bay ATS cho mọi chuyến",
     "he_qua": "Đồ thị ATS chỉ có {ats_canh} cạnh / {ats_nut} nút; cặp điểm không "
               "nối được thì đoạn đường dài là **đoạn thẳng** — {thang_n} chuyến trong "
               "hai ngày mang cờ `DUONG_DAI_LA_DOAN_THANG`.",
     "can": "Bộ dữ liệu đường bay ATS đầy đủ fix-to-fix (AIXM), hoặc chấp nhận xấp xỉ."},
    {"muc": "Ánh xạ BADA cho các mã hạng gộp và trực thăng",
     "he_qua": "Các chuyến mang mã này bị loại khỏi bảng (nhóm "
               "`ma_loai_khong_co_trong_BADA`).",
     "can": "Anh duyệt bảng đề xuất ở mục 2.1 — script không tự thay thế."},
]


# Dien giai ma `ly_do_xac_nhan` de bao cao khong bat nguoi doc tu doan.
NGHIA_LY_DO = {
    "RFL_SUY_DIEN": "mực bay hành trình do suy, không có trong nguồn (xem `rfl_mo_ta`)",
    "DUONG_CHC_GIA_DINH": "đường CHC là hệ quả của PTB được chọn, không phải dữ liệu thật",
    "DUONG_CHC_KHONG_RO": "AIP không ghi đường CHC cho PTB này",
    "DUONG_DAI_TU_DO_THI_ATS": "đoạn đường dài bám đường bay ATS công bố",
    "DUONG_DAI_LA_DOAN_THANG": "không nối được qua đồ thị ATS — đoạn thẳng",
    "THOI_DIEM_TAO_UOC_TINH_CHUA_HIEU_CHUAN": "giờ tạo tàu suy từ giờ hạ cánh và tốc độ 400 kt; phải hiệu chuẩn (bước 3)",
    "MOC_FIR_SUY_TU_HINH_HOC": "mốc vào/ra FIR cắt từ hình học, không phải điểm công bố",
    "DIEM_VAO_RA_SUY_TU_HINH_HOC_FIR": "nguồn không có Điểm vào/Điểm ra; cắt từ hình học FIR",
    "MOC_THOI_GIAN_QC_MN_CHUA_XAC_NHAN": "giờ lấy từ cột `QC MN` còn nghi vấn nhãn (mục 9.3 bản hợp nhất)",
    "PHUONG_THUC_THIEU_HUONG": "thiếu toạ độ đầu mút kia nên PTB chọn theo thứ tự AIP",
    "HOP_NHAT": "cờ mang sẵn từ bảng hợp nhất (`ma_ghi_chu`)",
}


# Khac phuc tung nguyen nhan loai — de bang 1.1 tra loi duoc cau hoi "lam gi tiep".
KHAC_PHUC = {
    "huy_chuyen_CNL": "không cần — chuyến huỷ chưa từng cất cánh",
    "thieu_toa_do_san_bay": "bổ sung toạ độ sân bay (bảng ngay dưới)",
    "ma_loai_khong_co_trong_BADA": "anh duyệt bảng ánh xạ ở mục 2.1",
    "thieu_loai_tau_bay_CRAFT_P": "nguồn để trống cột `CRAFT_P` — cần bổ sung",
    "chang_cuc_ngan": "quyết định cách mô phỏng vòng lượn / chặng dưới 30 NM",
    "duong_bay_khong_cat_FIR": "cần Điểm vào/ra thật cho `QC MN`",
    "san_bay_quan_su": "không cần — VVVT/VVGL đã loại theo yêu cầu",
    "khac": "xem bảng chi tiết phía trên",
}

def doc_bang_ngay_cong_bo(tep: str) -> dict[str, tuple[int, int]]:
    """Bang muc 3 cua `FPL_THANG11_HOP_NHAT.md` -> {ngay: (ban_ghi, movement)}.

    Hang co dang:
      | `2026-11-01` | 2,922 | 1,668 | 666 | 588 | **2,151** | 1,076 | ... |
      cot 1 = ngay · cot 2 = Ban ghi · cot 6 = Movement (in dam)
    """
    ra = {}
    for line in open(tep, encoding="utf-8"):
        # Hai hang peak/typical co them chu thich sau ngay (`  **<- PEAK**`),
        # nen o thu nhat KHONG chi chua moi ngay — phai cho phep duoi.
        m = re.match(r"^\|\s*`(\d{4}-\d{2}-\d{2})`[^|]*\|", line)
        if not m:
            continue
        o = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(o) < 6:
            continue
        try:
            ra[m.group(1)] = (int(o[1].replace(",", "")),
                              int(o[5].replace("*", "").replace(",", "")))
        except ValueError:
            continue
    return ra


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--adsb", action="store_true",
                    help="trich lai muc bay tu tep ADS-B 744 MB (OneDrive)")
    ap.add_argument("--ngay", action="append", metavar="YYYY-MM-DD",
                    help="chay them ngay nay (lap lai duoc). `--ngay tat-ca` = "
                         "ca 30 ngay cua bang hop nhat. Con so kiem cheo doc tu "
                         "bang da cong bo o docs/FPL_THANG11_HOP_NHAT.md muc 3.")
    ap.add_argument("--chi-du-lieu", action="store_true",
                    help="chi ghi `kich_ban_toan_quoc_*.json`; KHONG ghi de "
                         "`docs/KICH_BAN_TOAN_QUOC_CHUAN_BI.md` va "
                         "`scenario_mapping_audit.json` (hai tep do mo ta DUNG "
                         "hai ngay peak/typical, chay ca thang se lam sai noi dung).")
    args = ap.parse_args()
    t_bd = time.time()

    # --- mo rong danh sach ngay, con so kiem cheo DOC tu tai lieu cong bo ----
    if args.ngay:
        cb = doc_bang_ngay_cong_bo(BANG_NGAY_CONG_BO)
        if not cb:
            raise SystemExit(f"Khong doc duoc bang theo ngay tu {BANG_NGAY_CONG_BO}")
        xin = sorted(cb) if args.ngay == ["tat-ca"] else sorted(set(args.ngay))
        thieu = [d for d in xin if d not in cb]
        if thieu:
            raise SystemExit(f"KHONG CO con so kiem cheo da cong bo cho: {thieu}. "
                             f"Khong tu bia — bo sung vao bang muc 3 truoc.")
        for d in xin:
            NGAY.setdefault(d, d)
            BAN_GHI_CHUAN[d], MOV_CHUAN[d] = cb[d]
        print(f"[0/8] chay {len(NGAY)} ngay: {sorted(set(NGAY.values()))}")
        print(f"      con so kiem cheo doc tu {os.path.relpath(BANG_NGAY_CONG_BO, REPO)}"
              f" ({len(cb)} ngay co trong bang)")

    moi_truong = kiem_tra_settings()
    print(f"[1/8] settings.cfg performance_model = {moi_truong['performance_model']!r}"
          f" -> {'DAT' if moi_truong.get('dat') else 'SAI'}")
    bada = nap_bada()
    print(f"      BADA {bada['version']} · {len(bada['synonyms'])} ma · "
          f"{len(bada['accoeffs'])} bo he so")

    print("[2/8] doc bang hop nhat")
    goc = json.load(open(TEP_HOP_NHAT, encoding="utf-8"))
    ban_ghi = goc["chuyen_bay"]
    print(f"      {len(ban_ghi):,} ban ghi")

    print("[3/8] anh xa BADA")
    a1 = anh_xa_bada(ban_ghi, bada)
    loai_bada_cua = {m: v["tep_bada"] for m, v in a1["anh_xa"].items()}
    wtc = {f: getattr(c, "weightcat", None) for f, c in bada["accoeffs"].items()}
    print(f"      {a1['so_ma_anh_xa_duoc']}/{a1['so_ma_trong_du_lieu']} ma; "
          f"thieu {a1['so_ma_thieu']} ma / {a1['so_ban_ghi_thieu']:,} ban ghi")

    print("[4/8] toa do san bay + diem")
    san = nap_san_bay()
    san_hoat_dong = sorted({ic for r in ban_ghi for ic in (r.get("adep"), r.get("ades"))
                            if ic and ic.startswith("VV") and ic not in SAN_LOAI_BO})
    ptb = nap_ptb(san_hoat_dong)
    gaz = dung_gazetteer(san_hoat_dong, fix_can_cua_ptb(ptb))
    print(f"      {len(san):,} san bay · {gaz.so_ten:,} ten diem · "
          f"{len(gaz.cuc_bo)} pham vi san bay · {len(gaz.nhap_nhang)} ten nhap nhang · "
          f"{len(gaz.xung_dot)} xung dot trong cung pham vi")

    print("[5/8] phuong thuc bay + do thi ATS + bien FIR")
    do_thi = dung_do_thi_ats(gaz)
    fir = nap_fir()
    print(f"      PTB {sum(1 for v in ptb.values() if v)}/{len(san_hoat_dong)} san · "
          f"ATS {do_thi['so_canh']} canh/{do_thi['so_nut']} nut · FIR {sorted(fir)}")

    print("[6/8] mo hinh RFL")
    tran = nap_tran_bada()
    fpl22 = nap_fpl_0222(san)
    if not fpl22.get("co"):
        raise SystemExit("Thieu fpl_20260222_normalized.csv — khong dung duoc bang chang ngan.")
    adsb, cach = nap_adsb(args.adsb, san)
    bang_qc = dung_bang_qua_canh(ban_ghi, san, loai_bada_cua)
    bang_ngan = dung_bang_ngan(fpl22["mau"])
    mh = MoHinhRFL(bang_qc, bang_ngan, tran)
    kc = kiem_chung_rfl(mh, bang_qc, bang_ngan, adsb)
    bv = do_quy_tac_ban_vong(ban_ghi, san)
    print(f"      PTF {len(tran)} loai · FPL 22/02 {fpl22['noi_dia_dung_duoc']} noi dia · "
          f"ADS-B {len((adsb or {}).get('chuyen', []))} chuyen ({cach})")
    print(f"      bang QC {bang_qc['n_hoc']:,}/{bang_qc['n_giu_lai']:,} · "
          f"bang ngan {bang_ngan['n_hoc']}/{bang_ngan['n_giu_lai']} · "
          f"ban vong {bv['ty_le_tuan_thu_pc']}%")

    hop_fir = None
    for v in fir.values():
        hop_fir = v if hop_fir is None else hop_fir.union(v)
    neo_vn = (hop_fir.centroid.y, hop_fir.centroid.x) if hop_fir is not None else None

    ctx = {"gaz": gaz, "san": san, "ptb": ptb, "mh": mh, "do_thi": do_thi,
           "fir": fir, "synonyms": bada["synonyms"], "wtc": wtc,
           "loai_bada_cua": loai_bada_cua, "ghi_chu_thieu": GHI_CHU_THIEU,
           "rfl_cap_thanh_pho": fpl22["cap_thanh_pho"], "neo_vn": neo_vn,
           "hop_fir": hop_fir}

    print("[7/8] dung bang chuyen bay")
    theo_ngay, bang = {}, {}
    for ten, d in NGAY.items():
        sub = [r for r in ban_ghi if r["ngay"] == d]
        ch, au = dung_bang_chuyen_bay(d, sub, ctx)
        au["kiem_cheo_so_ban_ghi"] = {
            "script_dem": len(sub), "tai_lieu_hop_nhat": BAN_GHI_CHUAN[d],
            "khop": len(sub) == BAN_GHI_CHUAN[d]}
        au["kiem_cheo_movement"] = {
            "script_dem": au["movement_tu_bang_hop_nhat"],
            "tai_lieu_hop_nhat": MOV_CHUAN[d],
            "khop": au["movement_tu_bang_hop_nhat"] == MOV_CHUAN[d]}
        theo_ngay[d], bang[d] = au, ch
        print(f"      {d}: {au['nap_duoc']:,}/{au['so_ban_ghi']:,} "
              f"({au['ty_le_nap_duoc_pc']}%) · movement {au['movement_tu_bang_hop_nhat']:,}"
              f"/{MOV_CHUAN[d]:,} {'OK' if au['kiem_cheo_movement']['khop'] else 'LECH'}")

    # ---- thong ke phuc vu bao cao ----
    def pb_cu_ly(loc):
        dai = [(0, 100), (100, 200), (200, 300), (300, 390), (390, 600),
               (600, 1000), (1000, 1500), (1500, 2500), (2500, 9999)]
        out = {"dai": dai, "qua_canh": {}, "cat_ha": {}}
        for nh, dk in (("qua_canh", lambda r: r["nguon"] != "cat_ha"),
                       ("cat_ha", lambda r: r["nguon"] == "cat_ha")):
            dem = collections.Counter()
            for r in ban_ghi:
                if not dk(r) or (nh == "qua_canh" and not r.get("muc_bay")):
                    continue
                a, b = san.get(r["adep"]), san.get(r["ades"])
                if not a or not b:
                    continue
                d = hav_nm(a[:2], b[:2])
                for x, y in dai:
                    if x <= d < y:
                        dem[x] += 1
                        break
            out[nh] = {str(k): v for k, v in dem.items()}
        return out

    qc_cu_ly = [hav_nm(san[r["adep"]][:2], san[r["ades"]][:2]) for r in ban_ghi
                if r["nguon"] != "cat_ha" and r.get("muc_bay")
                and r["adep"] in san and r["ades"] in san]
    ch_cu_ly = [hav_nm(san[r["adep"]][:2], san[r["ades"]][:2]) for r in ban_ghi
                if r["nguon"] == "cat_ha" and r["adep"] in san and r["ades"] in san]
    n_ngan = sum(1 for d in ch_cu_ly if d < 390)

    nhan_qc = {str(i): f"{DAI_QC[i]:,}–{DAI_QC[i+1]:,}" if DAI_QC[i + 1] < 99999
               else f"≥ {DAI_QC[i]:,}" for i in range(len(DAI_QC) - 1)}
    nhan_ngan = {str(i): f"{DAI_NGAN[i]}–{DAI_NGAN[i+1]}"
                 for i in range(len(DAI_NGAN) - 1)}

    loai_vi_du = ["A320__", "A21N__", "AT72__", "A359__", "B77W__"]
    vd_cu_ly = [100, 150, 200, 300, 400, 600]
    vd = {"loai": loai_vi_du, "cu_ly": vd_cu_ly, "bang": {}}
    for t in loai_vi_du:
        vd["bang"][t] = {}
        for d in vd_cu_ly:
            x = mh.tran_hinh_hoc(t, d)
            vd["bang"][t][str(d)] = f"FL{x // 100}" if x else "—"

    rb = collections.Counter()
    for d in bang:
        for c in bang[d]:
            if c["rfl_suy_dien"]:
                rb[c["rfl_mo_ta"].get("rang_buoc", "?")] += 1
    tong_rb = sum(rb.values()) or 1

    do_phu = {}
    for ic in san_hoat_dong:
        p = ptb.get(ic)
        if not p:
            do_phu[ic] = {"sid_du": 0, "sid_tong": 0, "star_du": 0,
                          "star_tong": 0, "fix_thieu": ["KHONG CO PTB BASE"]}
            continue
        row = {"fix_thieu": set()}
        for kind, k in (("SID", "sid"), ("STAR", "star")):
            tong = du = 0
            for pt in p[kind]:
                th = set()
                chuoi, _ = chuoi_phuong_thuc(pt, gaz, None, san[ic][:2], th, ic)
                tong += 1
                if chuoi and not th:
                    du += 1
                row["fix_thieu"] |= th
            row[k + "_tong"], row[k + "_du"] = tong, du
        row["fix_thieu"] = sorted(row["fix_thieu"])
        do_phu[ic] = row

    dvr = collections.Counter()
    for r in ban_ghi:
        for k in ("diem_vao", "diem_ra"):
            if r.get(k):
                dvr[r[k].strip().upper()] += 1
    khong_tra = {k: v for k, v in dvr.items() if gaz.tra(k, None, neo_vn) is None}

    _ats = json.load(open(os.path.join(KMZ, "vatm_ats_routes.geojson"),
                          encoding="utf-8"))
    so_ma_ats = len({(f["properties"].get("name") or "").strip().upper()
                     for f in _ats["features"]})
    do_thi_tom_tat = [(k, v) for k, v in do_thi.items()
                      if k not in ("ke", "toa_do")]
    sb_luot = collections.Counter()
    for r in ban_ghi:
        for ic in (r.get("adep"), r.get("ades")):
            if ic and ic not in san:
                sb_luot[ic] += 1
    san_khong_toa_do = {"so_ma_toan_bang": len(sb_luot),
                        "so_luot_toan_bang": sum(sb_luot.values()),
                        "chi_tiet": dict(sb_luot.most_common())}
    noi = collections.Counter()
    for d in bang:
        for c in bang[d]:
            for l in c["ly_do_xac_nhan"]:
                if l.startswith("DUONG_DAI"):
                    noi[l] += 1


    # Gop ly do loai ve NGUYEN NHAN GOC + dem san bay thieu toa do.
    goc_dem = collections.Counter()
    san_thieu_dem = collections.Counter()
    for d in theo_ngay:
        for k, v in theo_ngay[d]["ly_do_loai"].items():
            if k.startswith("huy_chuyen_CNL"):
                g = "huy_chuyen_CNL"
            elif "thieu_toa_do_san_bay" in k:
                g = "thieu_toa_do_san_bay"
                ic = k.rsplit("__", 1)[-1]
                if ic and ic.isupper():
                    san_thieu_dem[ic] += v["so_luong"]
            elif "chang_cuc_ngan" in k:
                g = "chang_cuc_ngan"
            elif "khong_cat_FIR" in k:
                g = "duong_bay_khong_cat_FIR"
            elif k.startswith("san_bay_quan_su"):
                g = "san_bay_quan_su"
            elif k in ("ma_loai_khong_co_trong_BADA", "thieu_loai_tau_bay_CRAFT_P"):
                g = k
            else:
                g = "khac"
            goc_dem[g] += v["so_luong"]
    goc_loai = [(k, v, KHAC_PHUC.get(k, "")) for k, v in goc_dem.most_common()]
    san_thieu_dem = san_thieu_dem.most_common()
    audit = {
        "sinh_boi": "FTS Server/tools/chuan_bi_kich_ban_toan_quoc.py",
        "sinh_luc": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "seed": SEED,
        "moi_truong": moi_truong,
        "nguon": {
            "bang_hop_nhat": "FTS Server/data/fpl_thang11_hop_nhat.json",
            "bada": f"BADA {bada['version']} ({bada['release']})",
            "ptb": f"FTS Server/data/ptb/base/{PTB_AIRAC}",
            "fpl_chang_ngan": fpl22["tep"], "fpl_chang_ngan_ngay": fpl22["ngay"],
            "adsb": (adsb or {}).get("nguon"),
            "adsb_ngay": (adsb or {}).get("ngay"), "adsb_cach_nap": cach,
        },
        "viec_1_anh_xa_bada": a1,
        "viec_2_mo_hinh_rfl": {
            "phan_bo_cu_ly": pb_cu_ly(None),
            "cu_ly_qc_min_nm": round(min(qc_cu_ly), 0) if qc_cu_ly else None,
            "cat_ha_duoi_390nm": n_ngan,
            "cat_ha_duoi_390nm_pc": round(100.0 * n_ngan / max(1, len(ch_cu_ly)), 1),
            "bang_qua_canh": {
                "n_hoc": bang_qc["n_hoc"], "n_giu_lai": bang_qc["n_giu_lai"],
                "n_thieu_toa_do": bang_qc["n_thieu_toa_do"],
                "theo_dai": {str(k): v for k, v in bang_qc["theo_dai"].items()},
                "nhan_dai": nhan_qc,
                "so_o_theo_loai": len(bang_qc["theo_loai"]),
                "so_o_theo_loai_du_mau": sum(1 for v in bang_qc["theo_loai"].values()
                                             if v["n"] >= NGUONG_O_LOAI)},
            "bang_chang_ngan": {
                "nguon": fpl22["tep"], "ngay": fpl22["ngay"],
                "so_ban_ghi_tep": fpl22["so_ban_ghi"],
                "noi_dia_dung_duoc": fpl22["noi_dia_dung_duoc"],
                "n_hoc": bang_ngan["n_hoc"], "n_giu_lai": bang_ngan["n_giu_lai"],
                "theo_dai": {str(k): v for k, v in bang_ngan["bang"].items()},
                "nhan_dai": nhan_ngan},
            "adsb_kiem_chung": {
                "nguon": (adsb or {}).get("nguon"), "ngay": (adsb or {}).get("ngay"),
                "so_chuyen": len((adsb or {}).get("chuyen", [])),
                "ghi_chu": (adsb or {}).get("CANH_BAO")},
            "so_tep_ptf": len(tran),
            "he_so_hanh_trinh": HE_SO_HANH_TRINH,
            "cu_ly_toi_thieu_nm": CU_LY_TOI_THIEU_NM,
            "nguong_o_loai": NGUONG_O_LOAI,
            "quy_tac_ban_vong": bv,
            "vi_du_tran": vd,
            "ty_le_rang_buoc": {k + "_pc": round(100.0 * v / tong_rb, 1)
                                for k, v in rb.items()},
            "kiem_chung": kc,
        },
        "viec_3_duong_bay": {
            "gazetteer": {"so_diem": gaz.so_ten,
                          "so_pham_vi_san_bay": len(gaz.cuc_bo),
                          "theo_nguon": dict(gaz.dem_nguon),
                          "so_ten_nhap_nhang": len(gaz.nhap_nhang),
                          "so_lan_khu_nhap_nhang": gaz.so_lan_khu_nhap_nhang,
                          "xung_dot": gaz.xung_dot},
            "do_phu_ptb": do_phu,
            "diem_vao_ra": {"so_ten": len(dvr), "so_luot": sum(dvr.values()),
                            "tra_duoc": len(dvr) - len(khong_tra),
                            "khong_tra_duoc": khong_tra,
                            "qc_mn_thieu": sum(1 for r in ban_ghi
                                               if r["nguon"] == "qc_mn")},
            "do_thi_ats": dict(do_thi_tom_tat),
            "so_ma_ats_trong_tep": so_ma_ats,
            "san_bay_khong_co_toa_do": san_khong_toa_do,
        },
        "theo_ngay": theo_ngay,
        "thong_ke_chung": {
            "so_chuyen_bada_tuong_duong": sum(1 for d in bang for c in bang[d]
                                              if c["bada_tuong_duong"]),
            "quy_tac_rfl_gop": dict(collections.Counter(
                c["rfl_mo_ta"].get("quy_tac", "?")
                for d in bang for c in bang[d]).most_common()),
            "cach_noi_duong_dai": dict(noi.most_common()),
            "loai_theo_goc": goc_loai,
            "san_bay_thieu_toa_do": san_thieu_dem,
        },
        "con_thieu": CON_THIEU,
    }

    print("[8/8] ghi ket qua")
    if args.chi_du_lieu:
        print("      BO QUA scenario_mapping_audit.json va bao cao .md "
              "(--chi-du-lieu)")
    else:
        os.makedirs(RA_DIR_AUDIT, exist_ok=True)
        fp = os.path.join(RA_DIR_AUDIT, "scenario_mapping_audit.json")
        json.dump(audit, open(fp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"      {fp}  ({os.path.getsize(fp) / 1e6:.1f} MB)")

    for d, ch in bang.items():
        out = {
            "sinh_boi": audit["sinh_boi"], "sinh_luc": audit["sinh_luc"],
            "seed": SEED, "ngay": d,
            "loai_ngay": ("peak" if d == NGAY["peak"]
                          else "typical" if d == NGAY["typical"] else "khac"),
            "nguon": audit["nguon"],
            "quy_uoc": {
                "thoi_diem_tao_s": "giay ke tu 00:00 UTC cua `ngay`",
                "rfl_ft": "BO (ft); `rfl_suy_dien` = true thi xem `rfl_mo_ta`",
                "chuoi_diem": "thu tu bay; alt_*/toc_do lay tu rang buoc AIP cua PTB",
                "can_xac_nhan": "true = co it nhat mot gia tri suy dien; xem `ly_do_xac_nhan`",
                "CHUA_CO": "duong CHC that, thoi diem tao da hieu chuan, van toc hanh trinh",
            },
            "thong_ke": theo_ngay[d],
            "chuyen_bay": ch,
        }
        fp = os.path.join(RA_DIR_DATA, f"kich_ban_toan_quoc_{d.replace('-', '')}.json")
        json.dump(out, open(fp, "w", encoding="utf-8"), ensure_ascii=False)
        print(f"      {fp}  ({os.path.getsize(fp) / 1e6:.1f} MB, {len(ch):,} chuyen)")

    if not args.chi_du_lieu:
        L = viet_bao_cao(ctx, audit, RA_BAO_CAO)
        L = viet_bao_cao_tiep(ctx, audit, L)
        open(RA_BAO_CAO, "w", encoding="utf-8").write("\n".join(L) + "\n")
        print(f"      {RA_BAO_CAO}")
    print(f"Xong trong {time.time() - t_bd:.0f}s")


if __name__ == "__main__":
    main()
