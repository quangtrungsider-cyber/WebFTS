"""Ve bieu do ATWI thang 11/2026 cho bao cao cap Tong giam doc.

    PYTHONUTF8=1 PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe \
        "FTS Server/tools/ve_bieu_do_atwi_thang11.py"

Doc   : MOT trong hai bo cuc, tu nhan dang:
        a) MOT NGAY  — CSV/JSON nam THANG trong `results/atwi_thang11/`
        b) NHIEU NGAY — `results/atwi_thang11/<YYYY-MM-DD>/...` (du 30 ngay)
        Ten ngay o bo cuc (a) lay TU DU LIEU (`thoi_diem_goc_UTC`, hoac cua so
        dau tien cua chuoi thoi gian) — KHONG go tay, KHONG suy tu ten thu muc.
Ghi   : `docs/hinh/atwi_thang11/*.png` + `bieu_do_so_lieu.json`

MOI con so tren bieu do deu doc tu CSV/JSON do bo tinh ATWI sinh ra. Khong
go tay con nao. `bieu_do_so_lieu.json` ghi lai DUNG nhung con so da ve, de
bao cao trich dan lai ma khong phai go.

PHONG CHU: 'Segoe UI' — da KIEM bang cach ve thu va MO ANH ra xem, chu khong
chi kiem ten phong co trong danh sach. DejaVu Sans (mac dinh cua matplotlib)
cung co dau tieng Viet nhung net chu xau hon o co nho.

TEN CO SO tieng Viet co dau duoc DUNG TU NGUON TRONG REPO, khong go tay:
 - `FTS Server/data/atwi_positions.json` — ten vi tri truc co chua ten san
 - `WebATM/static/data/vietnam_tma_app_control_areas.geojson` — ten CTR co dau,
   noi ve ma ICAO bang cach do khoang cach tam da giac toi ARP trong AIXM
 - `FTS Server/data/aixm/.../normalized/aerodromes.json` — ten chinh thuc (ASCII)
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                    # noqa: E402
import numpy as np                                                 # noqa: E402
from matplotlib.colors import LinearSegmentedColormap              # noqa: E402
from matplotlib.lines import Line2D                                # noqa: E402
from matplotlib.patches import Patch                               # noqa: E402

GOC = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(GOC))
from WebATM.server.atwi_api import get_atwi_band as _get_atwi_band  # noqa: E402

KQ = GOC / "results" / "atwi_thang11"
RA = GOC / "docs" / "hinh" / "atwi_thang11"

# Nguong muc tai KHONG dat o day — doc tu ket qua that, xem `doc_nguong()`.
MAU = {"normal": "#2E7D32", "watch": "#F9A825", "high": "#EF6C00",
       "critical": "#C62828"}
TEN_MUC = {"normal": "Bình thường", "watch": "Cần theo dõi",
           "high": "Tải cao", "critical": "Nguy cấp"}
TEN_NGUONG = {"normalMax": "Bình thường", "watchMax": "Cần theo dõi",
              "highMax": "Tải cao"}
LECH_VN_GIO = 7          # UTC+7, gio Viet Nam

plt.rcParams.update({
    "font.family": "Segoe UI",
    "font.size": 10,
    "axes.titlesize": 13,
    "axes.titleweight": "bold",
    "axes.labelsize": 10,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "axes.grid": True,
    "grid.alpha": 0.25,
    "grid.linestyle": "-",
    "axes.axisbelow": True,
    "axes.spines.top": False,
    "axes.spines.right": False,
})


# ===========================================================================
# Doc du lieu
# ===========================================================================
def doc_nguong(ngay: dict) -> dict:
    """Nguong phan muc DOC TU ket qua that (`mo_hinh_ATWI.thresholds`).

    KHONG go tay, va cung KHONG lay mac dinh cua `get_atwi_band`: mac dinh do
    la `highMax = 90`, trong khi mo hinh dang dung dat **85** (da doc duoc
    trong `atwi_chi_so_thanh_phan.json`). Lay sai nguong thi moi bieu do phan
    muc deu lech mot bac.
    """
    for d in ngay.values():
        t = ((d.get("thanh_phan") or {}).get("mo_hinh_ATWI") or {}).get("thresholds")
        if t:
            return {k: float(t[k]) for k in ("normalMax", "watchMax", "highMax")}
    raise SystemExit("KHONG doc duoc `mo_hinh_ATWI.thresholds` — khong tu bia nguong.")


def muc(v: float, ng: dict) -> str:
    """GOI ham san pham `WebATM.server.atwi_api.get_atwi_band` — khong chep lai.

    Chep lai cong thuc phan muc o day la lap lai dung sai lam ma
    `tests/test_atwi_dac_ta_v21.py` tung mac (ghi chu dau `tinh_atwi_moi_co_so.py`).
    """
    return _get_atwi_band(v, ng)


def nap(thu_muc: Path) -> dict:
    """Doc ket qua MOT ngay tu mot thu muc."""
    ra = {"tom_tat": {}, "chuoi": [], "thanh_phan": {}, "do_nhay": {}}
    p = thu_muc / "atwi_summary_all_units.csv"
    if p.exists():
        with open(p, encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                ra["tom_tat"][r["don_vi"]] = r
    p = thu_muc / "atwi_timeseries_by_unit.csv"
    if p.exists():
        with open(p, encoding="utf-8-sig", newline="") as f:
            # CAT O MOC 24 GIO — dung chung hang voi bo sinh bao cao.
            #
            # VI SAO (27/12/2026): ban ghi moi ngay dai ~30,4 gio (365 cua so)
            # chu khong phai 24 gio, vi kich ban chay tiep cho den khi chuyen
            # bay cuoi cung ha canh. Khong cat thi phan duoi cua ngay D TRUNG
            # voi phan dau ngay D+1 — dem hai lan cung mot khoang thoi gian
            # lich, bang luu luong THUA cua ngay truoc.
            #
            # Hau qua da do: tep nay truoc day KHONG cat nen mau so la 12.022
            # cua so thay vi 8.640, keo `ATWI_mean` cua Phan khu 4 ACC Ha Noi
            # xuong 30,19 % trong khi BANG (ca ban Word lan giao dien) ghi
            # 40,37 % — lech 1,34 lan. Tuc sau bieu do PNG trong CUNG MOT van
            # ban noi con so khac voi bang ngay ben canh.
            #
            # Nhap `GIAY_TRONG_NGAY` chu khong go lai 86400: hai cho dung
            # chung mot hang thi khong lech duoc nua.
            from bao_cao_atwi_thang11 import GIAY_TRONG_NGAY
            ra["chuoi"] = [
                r for r in csv.DictReader(f)
                if so(r.get("cua_so_bat_dau_giay"), GIAY_TRONG_NGAY)
                < GIAY_TRONG_NGAY
            ]
    p = thu_muc / "atwi_chi_so_thanh_phan.json"
    if p.exists():
        ra["thanh_phan"] = json.loads(p.read_text(encoding="utf-8"))
    p = thu_muc / "atwi_do_nhay_ban_kinh_ctr.csv"
    if p.exists():
        with open(p, encoding="utf-8-sig", newline="") as f:
            ra["do_nhay"] = {r["don_vi"]: r for r in csv.DictReader(f)}
    return ra


def ngay_tu_du_lieu(r: dict) -> str:
    """Ten ngay (YYYY-MM-DD) SUY TU DU LIEU, khong tu ten thu muc.

    Thu tu uu tien: `thoi_diem_goc_UTC` cua bo tinh -> cua so dau tien cua
    chuoi thoi gian -> gio dinh dau tien trong bang tom tat. Het ca ba thi
    bao loi chu khong dat ten bia.
    """
    t = (r.get("thanh_phan") or {}).get("thoi_diem_goc_UTC")
    if t and len(str(t)) >= 10:
        return str(t)[:10]
    for row in r.get("chuoi") or []:
        v = row.get("cua_so_bat_dau_UTC")
        if v and len(str(v)) >= 10:
            return str(v)[:10]
    for row in (r.get("tom_tat") or {}).values():
        v = row.get("gio_dinh_UTC")
        if v and len(str(v)) >= 10:
            return str(v)[:10]
    raise SystemExit("KHONG suy duoc ngay tu du lieu — khong dat ten bia.")


def nap_tat_ca(base: Path) -> tuple[dict, str]:
    """Tu nhan dang bo cuc: nhieu ngay (thu muc con) hay mot ngay (tep thang).

    Tra ve (`{ten_ngay: ket_qua}`, `'nhieu_ngay' | 'mot_ngay'`).
    """
    ngay = {}
    if base.is_dir():
        for d in sorted(base.iterdir()):
            if d.is_dir() and re.fullmatch(r"\d{4}-\d{2}-\d{2}", d.name):
                r = nap(d)
                if r["tom_tat"] or r["chuoi"]:
                    ngay[d.name] = r
    if ngay:
        return ngay, "nhieu_ngay"

    r = nap(base)
    if r["tom_tat"] or r["chuoi"]:
        return {ngay_tu_du_lieu(r): r}, "mot_ngay"
    raise SystemExit(
        f"KHONG CO ket qua ATWI trong {base} — khong thay ca thu muc con theo "
        f"ngay (YYYY-MM-DD) lan atwi_summary_all_units.csv nam thang trong do.")


def so(x, mac_dinh=None):
    try:
        return float(x)
    except (TypeError, ValueError):
        return mac_dinh


def nguyen(x, mac_dinh=None):
    v = so(x)
    return mac_dinh if v is None else int(v)


# ===========================================================================
# Ten co so tieng Viet — LAY TU NGUON TRONG REPO, khong go tay
# ===========================================================================
def _khoang_cach_km(la1, lo1, la2, lo2) -> float:
    r = 6371.0
    p1, p2 = math.radians(la1), math.radians(la2)
    dp, dl = p2 - p1, math.radians(lo2 - lo1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _vanh_da_giac(geom: dict) -> list:
    t, co = geom.get("type"), geom.get("coordinates") or []
    if t == "Polygon" and co:
        return co[0]
    if t == "MultiPolygon":
        return [p for poly in co for p in poly[0]]
    return []


def dung_ten_co_so(goc: Path, ma: list[str]) -> dict:
    """Ghep ten tieng Viet co dau cho tung ma ICAO / phan khu ACC.

    Ba nguon, uu tien giam dan. Ma nao khong co nguon nao thi GIU NGUYEN ma
    ICAO — khong doan ten.
    """
    ten: dict[str, str] = {}

    # (3) AIXM — ten chinh thuc nhung khong dau: 'VVNB - HA NOI/NOI BAI INTL'
    arp: dict[str, tuple[float, float]] = {}
    p = (goc / "FTS Server" / "data" / "aixm" / "datasets"
         / "aixm_20260528_150109" / "normalized" / "aerodromes.json")
    if p.exists():
        for a in json.loads(p.read_text(encoding="utf-8")):
            ic = a.get("icao")
            if not ic:
                continue
            if a.get("lat") is not None and a.get("lon") is not None:
                arp[ic] = (float(a["lat"]), float(a["lon"]))
            n = str(a.get("name") or "")
            n = n.split(" - ", 1)[1] if " - " in n else n
            n = n.split("/")[-1].strip()
            if n:
                ten[ic] = n.title()

    # (2) Da giac CTR — ten CO DAU, noi ve ICAO bang tam da giac gan ARP nhat
    p = goc / "WebATM" / "static" / "data" / "vietnam_tma_app_control_areas.geojson"
    if p.exists() and arp:
        for f in json.loads(p.read_text(encoding="utf-8")).get("features", []):
            pr = f.get("properties") or {}
            if (pr.get("service") or "") != "CTR":
                continue
            vanh = _vanh_da_giac(f.get("geometry") or {})
            if not vanh:
                continue
            lon = sum(x[0] for x in vanh) / len(vanh)
            lat = sum(x[1] for x in vanh) / len(vanh)
            ic, d = min(((k, _khoang_cach_km(lat, lon, *v)) for k, v in arp.items()),
                        key=lambda x: x[1])
            if d > 20.0:          # Long Thanh khop nham VVTS o 39,7 km — loai
                continue
            nm = re.sub(r"\s*-\s*CTR$", "", str(pr.get("name") or "")).strip()
            if nm:
                ten[ic] = nm

    # (1) atwi_positions.json — ten vi tri truc, co dau, uu tien cao nhat
    p = goc / "FTS Server" / "data" / "atwi_positions.json"
    if p.exists():
        for v in json.loads(p.read_text(encoding="utf-8")):
            ic, nm = v.get("icao"), str(v.get("name") or "")
            if not ic:
                continue
            m = re.search(r"điều hành CTR\s+(.+)$", nm)
            if m:
                ten[ic] = m.group(1).strip()
                continue
            m = re.search(r"phân khu tiếp cận .*\(([^)]+)\)\s*$", nm)
            if m:
                ten[ic] = m.group(1).strip()

    # Nhan tieng Viet cua hai NHANH VI TRI TRUC trong san bay. KHONG phai doan
    # ten: hai hau to nay do chinh `tinh_atwi_moi_co_so.py` sinh ra va y nghia
    # da duoc khai o do — `<ICAO>-TWR` nhan tai trong vung CTR (dai kiem soat
    # tai san), `<ICAO>-APP` nhan tai trong vung TMA (kiem soat tiep can).
    #
    # Thieu nhan nay thi 12 don vi hien ra bang MA ICAO THO giua mot bao cao
    # tieng Viet ('VVNB-TWR' nam canh 'ACC Hà Nội — Phân khu 4'), va nguoi doc
    # khong co cach nao biet VVNB-TWR khac VVNB-APP o cho nao.
    NHANH = {"TWR": "Đài kiểm soát tại sân", "APP": "Kiểm soát tiếp cận"}
    # Phan khu tiep can khi `tinh_atwi_moi_co_so.py` chay voi `--tach-phan-khu-
    # app` (MAC DINH BAT tu 29/12/2026): khoa don vi la `VVTS_ARR`, `VVTS_TMC`.
    # Chung dung GACH DUOI chu khong phai gach ngang nen hai nhanh `"-" in m` o
    # duoi KHONG bat duoc — thieu bang nay thi moi bao cao moi se hien `VVTS_ARR`
    # bang MA THO, dung cai ma chu thich ngay tren canh bao.
    # Hai san sinh ra HAI DANG KHOA khac nhau — do duoc 30/12/2026 tren ban chay
    # that, ban va dau chi phu dang Tan Son Nhat nen bon khoa Noi Bai van hien ma
    # tho:
    #     VVTS_ARR · VVTS_TMC
    #     VVNB_ARR_EC · VVNB_TMC_EC · VVNB_APP_PLC · VVNB_APP_COMBINED_EC
    # (Noi Bai co hau to vai vi moi phan khu mot EC nhung CHI MOT PLC dung chung,
    # va co che do gop ca EC trong khung 17-22 UTC.)
    PHAN_KHU_APP = {
        "ARR": "Tiếp cận — phân khu ARR",
        "TMC": "Tiếp cận — phân khu TMC",
        "ARR_EC": "Tiếp cận — phân khu ARR (EC)",
        "TMC_EC": "Tiếp cận — phân khu TMC (EC)",
        "APP_PLC": "Tiếp cận — trực hiệp đồng dùng chung",
        "APP_COMBINED_EC": "Tiếp cận — hai phân khu gộp (EC)",
    }

    ra = {}
    for m in ma:
        if m in ten:
            ra[m] = f"{ten[m]} ({m})"
        elif "-" in m and m.split("-", 1)[1] in NHANH:    # VVNB-TWR -> nhanh
            goc_ma, nh = m.split("-", 1)
            ra[m] = (f"{ten[goc_ma]} — {NHANH[nh]} ({m})" if goc_ma in ten
                     else f"{goc_ma} — {NHANH[nh]}")
        elif "-" in m:                                   # VVHN-4 -> phan khu
            goc_ma, pk = m.split("-", 1)
            nh = {"VVHN": "ACC Hà Nội", "VVHM": "ACC Hồ Chí Minh"}.get(goc_ma)
            ra[m] = f"{nh} — Phân khu {pk}" if nh else m
        elif m in ("VVHN", "VVHM"):
            ra[m] = ("ACC Hà Nội (toàn ACC)" if m == "VVHN"
                     else "ACC Hồ Chí Minh (toàn ACC)")
        elif "_" in m and m.split("_", 1)[1] in PHAN_KHU_APP:
            goc_ma, pk = m.split("_", 1)                 # VVTS_ARR -> phan khu
            ra[m] = (f"{ten[goc_ma]} — {PHAN_KHU_APP[pk]} ({m})" if goc_ma in ten
                     else f"{goc_ma} — {PHAN_KHU_APP[pk]}")
        else:
            ra[m] = m
    return ra


def ten_hien(dv: str, ten_map: dict) -> str:
    return ten_map.get(dv, dv)


def ten_gon(dv: str, ten_map: dict) -> str:
    """Nhan ngan cho truc — bo phan trong ngoac va tien to ACC."""
    t = ten_hien(dv, ten_map)
    t = re.sub(r"\s*\((VV[A-Z]{2}|toàn ACC)\)\s*$", "", t)
    return (t.replace("ACC Hà Nội — ", "HN ").replace("ACC Hồ Chí Minh — ", "HCM ")
            .replace("ACC Hà Nội", "ACC Hà Nội").strip())


# ===========================================================================
# Tien ich thoi gian
# ===========================================================================
def _utc(s: str):
    s = str(s or "").strip().rstrip("Z")
    for f in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
        try:
            return dt.datetime.strptime(s[:19], f)
        except ValueError:
            continue
    return None


def gio_vn(s: str):
    t = _utc(s)
    return None if t is None else t + dt.timedelta(hours=LECH_VN_GIO)


def ve_nguong_doc(ax, ng, cao, nhan=True):
    """Vach nguong doc. CHI ve nguong nam trong pham vi truc x dang hien.

    Nhan xoay doc 90 do de ba nguong 60/75/85 khong de len nhau khi thang x hep.
    """
    xmax = ax.get_xlim()[1]
    for k, c in (("normalMax", "#2E7D32"), ("watchMax", "#F9A825"),
                 ("highMax", "#C62828")):
        if ng[k] > xmax:
            continue
        ax.axvline(ng[k], color=c, ls="--", lw=1.2, alpha=0.8, zorder=1)
        if nhan:
            ax.text(ng[k], 1.004, f"{ng[k]:.0f}", color=c, fontsize=9,
                    va="bottom", ha="center", fontweight="bold",
                    transform=ax.get_xaxis_transform(), clip_on=False)


def nhom_don_vi(ngay: dict) -> tuple[list, list]:
    """Tach (co so ACC, san bay) theo cot `loai` cua bang tom tat."""
    loai = {}
    for d in ngay.values():
        for dv, r in d["tom_tat"].items():
            loai[dv] = r.get("loai")
    acc = sorted(dv for dv, l in loai.items() if l in ("acc", "acc_phan_khu"))
    sb = sorted(dv for dv, l in loai.items() if l == "san_bay")
    return acc, sb


def gom_tom_tat(ngay: dict, cot: str) -> dict:
    """{don_vi: [gia tri tung ngay]} tu mot cot cua bang tom tat.

    CHU Y: cot `ATWI_mean` cua bang tom tat duoc bo tinh sinh ra tren TOAN BO
    ban ghi (~365 cua so, 30,4 gio), KHONG cat o moc 24 gio. Dung ham nay cho
    `ATWI_mean` se ra con so LECH BANG — xem `gom_tb_da_cat()` ngay duoi.
    Cot `ATWI_max` thi dung duoc: da do tren ngay 01/11, 0/46 co so co dinh
    nam trong phan duoi, nen phep cat khong lam mat dinh cua co so nao.
    """
    g = defaultdict(list)
    for d in ngay.values():
        for dv, r in d["tom_tat"].items():
            v = so(r.get(cot))
            if v is not None:
                g[dv].append(v)
    return g


def gom_tb_da_cat(ngay: dict) -> dict:
    """{don_vi: [ATWI trung binh tung ngay]} tinh TU CHUOI DA CAT 24 GIO.

    VI SAO KHONG DUNG `gom_tom_tat(ngay, "ATWI_mean")` (27/12/2026): cot do
    tinh tren toan ban ghi 30,4 gio nen mau so phinh 39 %. Hau qua da do:
    Phan khu 4 ACC Ha Noi ra 30,19 % trong khi BANG — ca ban Word lan giao
    dien — ghi 40,37 %. Lech 1,34 lan, tuc sau bieu do PNG noi con so khac
    voi bang ngay ben canh trong CUNG MOT van ban.

    Cat chuoi thoi gian thoi thi CHUA DU: phep cat chi sua `so_cua_so`, con
    `ATWI_mean` van lay tu bang tom tat. Phai tinh lai trung binh tu chinh
    cac cua so con lai sau khi cat.
    """
    g = defaultdict(list)
    for d in ngay.values():
        tong, dem = defaultdict(float), defaultdict(int)
        for r in d.get("chuoi") or []:
            dv, v = r.get("don_vi"), so(r.get("ATWI_percent"))
            if dv and v is not None:
                tong[dv] += v
                dem[dv] += 1
        for dv, n in dem.items():
            if n:
                g[dv].append(tong[dv] / n)
    return g


# ===========================================================================
# Hinh 1 — Xep hang ATWI, tach hai nhom (ACC / san bay)
# ===========================================================================
def h1_xep_hang(ngay: dict, ng: dict, ten_map: dict, nhan_ky: str) -> dict:
    mx = gom_tom_tat(ngay, "ATWI_max")
    tb = gom_tb_da_cat(ngay)
    if not mx:
        return {}
    acc, sb = nhom_don_vi(ngay)

    def chuan_bi(ds):
        out = []
        for dv in ds:
            if dv not in mx:
                continue
            out.append((dv, float(np.max(mx[dv])),
                        float(np.mean(tb.get(dv, [np.nan])))))
        # Xep theo ATWI TRUNG BINH (x[2]), KHONG theo dinh (x[1]).
        #
        # Xep theo dinh la xep theo SU KIEN DON LE: suc chua mot cua so 5 phut o
        # co so 1 KSVKL chi la 300 giay, nen mot tau bay duy nhat day dinh len
        # 30–40 % va Lien Khuong (46 tau bay ca ngay) nhay len tren Da Nang
        # (263 tau bay). Dinh van duoc VE (dau thoi den) nhung khong sap thu tu.
        #
        # Tang dan -> barh ve tu duoi len. `np.nan` xep cuoi, khong len dau.
        return sorted(out, key=lambda x: (-1e18 if not np.isfinite(x[2])
                                          else x[2], x[1]))

    # TACH NHOM SAN BAY THEO BIEN CHE. Bang so lieu da tach tu truoc, bieu do
    # thi chua — nen ban trong hai nhom van bi doc nhu mot thang do duy nhat.
    # ATWI la ty le tren suc chua RIENG cua tung co so, nen mau so chenh dung
    # ty le bien che: mot thanh 20 % o co so 5 KSVKL va mot thanh 20 % o co so
    # 2 KSVKL KHONG cung mot khoi luong cong viec.
    ksv = {dv: int(v[0]) for dv, v in gom_tom_tat(ngay, "so_KSVKL").items() if v}
    nhom_sb: dict[int, list] = defaultdict(list)
    for dv in sb:
        nhom_sb[ksv.get(dv, 0)].append(dv)

    tam = [("acc", chuan_bi(acc),
            "Cơ sở kiểm soát đường dài (ACC) — toàn ACC và từng phân khu")]
    for k in sorted(nhom_sb, key=lambda z: -z):
        tam.append((f"san_bay_{k:02d}ksvkl", chuan_bi(nhom_sb[k]),
                    f"Sân bay (CTR/APP) — nhóm biên chế {k:02d} KSVKL"))
    tam = [t for t in tam if t[1]]
    if not tam:
        return {}
    # Danh so a) b) c)... sau khi da loai cac nhom rong
    bang = [(k, dl, f"{chr(97 + i)}) {td}")
            for i, (k, dl, td) in enumerate(tam)]
    # Co so co trong danh muc nhung KHONG do duoc: khong ve duoc thanh nao,
    # nen phai GOI TEN ngay tren hinh. Mot don vi vang mat khoi bieu do ma
    # khong ai noi gi chinh la cach ba don vi tung roi khoi pham vi bao cao.
    khong_do = sorted(
        dv for dv in sb
        if not np.isfinite(float(np.mean(tb.get(dv, [np.nan])))))

    cao = [max(1.4, 0.34 * len(dl)) for _k, dl, _t in bang]
    fig, axs = plt.subplots(
        len(bang), 1, figsize=(11.5, sum(cao) + 1.5),
        gridspec_kw={"height_ratios": [max(len(dl), 1) for _k, dl, _t in bang]},
        layout="constrained", squeeze=False)
    axs = axs[:, 0]
    fig.get_layout_engine().set(h_pad=0.03, w_pad=0.02, hspace=0.03, wspace=0.0)

    ket = {}
    for ax, (khoa, dl, tieu_de) in zip(axs, bang):
        if not dl:
            ax.set_visible(False)
            ket[khoa] = []
            continue
        y = np.arange(len(dl))
        v_mx = [x[1] for x in dl]
        v_tb = [x[2] for x in dl]
        # THANH MAU = ATWI TRUNG BINH (dai luong dung de xep hang), to mau theo
        # muc cua chinh trung binh. DINH ve thanh dau nhon rieng — van thay
        # duoc nhung khong con la thu quyet dinh do dai thanh.
        mau = [MAU[muc(v if np.isfinite(v) else 0.0, ng)] for v in v_tb]
        ax.barh(y, [v if np.isfinite(v) else 0.0 for v in v_tb],
                color=mau, height=0.66, zorder=3)
        ax.scatter(v_mx, y, marker="|", s=170, linewidths=1.6, color="#263238",
                   zorder=5)
        ax.set_yticks(y)
        ax.set_yticklabels([ten_hien(x[0], ten_map) for x in dl], fontsize=9)
        gh = max(v_mx) * 1.16
        for i, (a, b) in enumerate(zip(v_mx, v_tb)):
            if np.isfinite(b):
                ax.text(b + gh * 0.008, i, f"{b:.1f}", va="center", fontsize=9,
                        fontweight="bold", zorder=6)
            # Nhan dinh dat canh dau nhon, khong dat cuoi thanh.
            ax.text(a + gh * 0.012, i, f"(đỉnh {a:.1f})", va="center",
                    fontsize=7.5, color="#78909C", zorder=6)
        # Keo thang x du rong de it nhat nguong dau tien (60) nhin thay duoc:
        # neu khong co vach nao thi khong doc duoc nhom nay dang o dau so voi
        # nguong — ma "khong san bay nao cham nguong" chinh la mot ket luan.
        ax.set_xlim(0, max(gh, ng["normalMax"] * 1.08))
        ax.set_ylim(-0.75, len(dl) - 0.25)
        ve_nguong_doc(ax, ng, len(dl) - 0.35)
        ax.set_title(tieu_de, loc="left", pad=8, fontsize=11)
        ket[khoa] = [{"don_vi": x[0], "ten": ten_hien(x[0], ten_map),
                      "ATWI_max": round(x[1], 2),
                      "ATWI_mean": (None if not np.isfinite(x[2])
                                    else round(x[2], 2)),
                      # `muc` to mau thanh = muc cua TRUNG BINH. Muc theo dinh
                      # bao kem rieng de khong mat thong tin.
                      "muc": muc(x[2] if np.isfinite(x[2]) else 0.0, ng),
                      "muc_theo_dinh": muc(x[1], ng)} for x in reversed(dl)]

    cg = [Patch(facecolor=MAU[k], label=TEN_MUC[k])
          for k in ("normal", "watch", "high", "critical")]
    cg.append(Line2D([0], [0], marker="|", color="#263238", linestyle="none",
                     markersize=11, markeredgewidth=1.6, label="ATWI đỉnh"))
    axs[-1].legend(handles=cg, loc="lower right", frameon=False, fontsize=8.5,
                   ncols=5)
    nhan_x = "Chỉ số tải công việc kiểm soát viên ATWI — trung bình (%)"
    if khong_do:
        nhan_x += ("\nKhông vẽ được vì KHÔNG ĐO ĐƯỢC trên bản ghi này (vẫn "
                   "trong phạm vi báo cáo, xem bảng số liệu và lý do): "
                   + ", ".join(ten_hien(dv, ten_map) for dv in khong_do))
    axs[-1].set_xlabel(nhan_x)
    fig.suptitle(f"Xếp hạng tải công việc kiểm soát viên không lưu — {nhan_ky}\n"
                 "Thanh màu = ATWI trung bình (dùng để xếp hạng) · dấu nhọn = ATWI "
                 f"đỉnh (cửa sổ 5 phút cao nhất) · {len(bang)} nhóm vẽ trên "
                 f"{len(bang)} thang riêng — KHÔNG so trực tiếp giữa các nhóm "
                 "biên chế khác nhau\n"
                 f"Vạch đứt và số trên đỉnh trục = ngưỡng {ng['normalMax']:.0f} / "
                 f"{ng['watchMax']:.0f} / {ng['highMax']:.0f} %",
                 x=0.0, ha="left", fontsize=13, fontweight="bold")
    fig.savefig(RA / "01_xep_hang_atwi.png", dpi=140, bbox_inches="tight")
    plt.close(fig)
    return ket


# ===========================================================================
# Hinh 2 — Nhiet do co so x 24 gio
# ===========================================================================
def h2_nhiet_do(ngay: dict, ng: dict, ten_map: dict, nhan_ky: str) -> dict:
    """Nhiet do: hang = co so, cot = gio UTC (kem gio VN), mau = ATWI DINH.

    Dung DINH trong gio chu khong phai trung binh: bo tri ca truc phai chiu
    duoc luc cao nhat, va khi ban ghi trai qua hon mot ngay lich thi trung
    binh se lam loang dung nhung gio chong lan.
    """
    gom = defaultdict(lambda: defaultdict(list))
    ngoai_24h = 0
    for d in ngay.values():
        for r in d["chuoi"]:
            dv = r.get("don_vi") or r.get("unit")
            v = so(r.get("ATWI_percent"))
            t = gio_vn(r.get("cua_so_bat_dau_UTC"))
            if dv is None or v is None or t is None:
                continue
            gom[dv][(t.hour - LECH_VN_GIO) % 24].append(v)
    if not gom:
        return {}

    # Bao nhieu cua so roi sang ngay lich thu hai (duoi cua ban ghi)
    for d in ngay.values():
        ng0 = (d.get("thanh_phan") or {}).get("thoi_diem_goc_UTC")
        t0 = _utc(ng0) if ng0 else None
        if t0 is None:
            continue
        for r in d["chuoi"]:
            t = _utc(r.get("cua_so_bat_dau_UTC"))
            if t is not None and (t - t0).total_seconds() >= 86400:
                ngoai_24h += 1

    acc, sb = nhom_don_vi(ngay)
    # Thu tu DONG = theo ATWI TRUNG BINH ca ngay, giong Hinh 1 va Bang 1 —
    # khong theo dinh. O nhiet do, moi O van la dinh cua gio do; chi THU TU
    # dong doi. Xep dong theo dinh se day co so 1 KSVKL co mot tau bay duy nhat
    # len dau bang, dung loi da lam hong ban bao cao truoc.
    tb_ngay = {dv: float(np.mean([v for h2 in h.values() for v in h2]))
               for dv, h in gom.items()}
    thu_tu = ([dv for dv in sorted(acc, key=lambda x: -tb_ngay.get(x, 0)) if dv in gom]
              + [dv for dv in sorted(sb, key=lambda x: -tb_ngay.get(x, 0)) if dv in gom])
    thu_tu += [dv for dv in gom if dv not in thu_tu]
    ranh = len([dv for dv in sorted(acc, key=lambda x: -tb_ngay.get(x, 0)) if dv in gom])

    M = np.full((len(thu_tu), 24), np.nan)
    for i, dv in enumerate(thu_tu):
        for h, vs in gom[dv].items():
            M[i, h] = float(np.max(vs))

    cmap = LinearSegmentedColormap.from_list(
        "tai", ["#F7FBF7", "#C8E6C9", "#FFF59D", "#FFB74D", "#E53935", "#8E0000"])
    fig, ax = plt.subplots(figsize=(15, max(5.0, 0.345 * len(thu_tu) + 2.6)))
    vmax = float(np.nanmax(M)) if np.isfinite(M).any() else 100.0
    im = ax.imshow(M, aspect="auto", cmap=cmap, vmin=0, vmax=max(vmax, ng["highMax"]))
    ax.set_xticks(range(24))
    ax.set_xticklabels([f"{h:02d}\n{(h + LECH_VN_GIO) % 24:02d}" for h in range(24)],
                       fontsize=8.5)
    ax.set_xlabel("Giờ UTC (dòng trên)   ·   Giờ Việt Nam UTC+7 (dòng dưới)",
                  labelpad=6)
    ax.set_yticks(range(len(thu_tu)))
    ax.set_yticklabels([ten_hien(dv, ten_map) for dv in thu_tu], fontsize=8.5)
    if 0 < ranh < len(thu_tu):
        ax.axhline(ranh - 0.5, color="#37474F", lw=1.8)
        ax.text(23.62, ranh - 0.62, "ACC ↑   Sân bay ↓", fontsize=8,
                color="#37474F", ha="right", va="bottom", fontweight="bold")
    ax.set_title(f"Nhiệt đồ tải công việc theo cơ sở và giờ trong ngày — {nhan_ky}",
                 loc="left", pad=12)
    ax.grid(False)
    for i in range(len(thu_tu)):
        for j in range(24):
            if np.isfinite(M[i, j]) and M[i, j] >= ng["watchMax"]:
                ax.text(j, i, f"{M[i, j]:.0f}", ha="center", va="center",
                        fontsize=6.8, fontweight="bold",
                        color="white" if M[i, j] >= ng["highMax"] else "#263238")
    cb = fig.colorbar(im, ax=ax, pad=0.010, fraction=0.021)
    cb.set_label("ATWI đỉnh trong giờ (%)")
    fig.text(0.008, 0.004,
             "Ô có số = giờ đã chạm ngưỡng cần theo dõi trở lên "
             f"(≥ {ng['watchMax']:.0f} %). Giá trị là ATWI ĐỈNH trong giờ "
             "(cửa sổ 5 phút cao nhất), không phải trung bình.",
             fontsize=8, color="#546E7A")
    fig.tight_layout(rect=(0, 0.014, 1, 1))
    fig.savefig(RA / "02_nhiet_do_co_so_gio.png", dpi=140)
    plt.close(fig)
    return {"co_so": [{"don_vi": dv, "ten": ten_hien(dv, ten_map)}
                      for dv in thu_tu],
            "gio_utc": list(range(24)),
            "gio_vn": [(h + LECH_VN_GIO) % 24 for h in range(24)],
            "thong_ke": "ATWI dinh trong gio (max cua cac cua so 5 phut)",
            "so_cua_so_sang_ngay_lich_thu_hai": ngoai_24h,
            "gia_tri": [[None if not np.isfinite(v) else round(float(v), 2)
                         for v in row] for row in M]}


# ===========================================================================
# Hinh 3 — Dien bien ATWI trong ngay
# ===========================================================================
def h3_trong_ngay(ngay: dict, ng: dict, ten_map: dict, nhan_ky: str,
                  top: int = 8) -> dict:
    """Duong — dien bien ATWI theo truc thoi gian THAT, nhan theo gio VN.

    Ve HAI lop: duong mo la chuoi goc 5 phut (giu nguyen, khong giau nhieu),
    duong dam la DINH TUNG GIO — cung thong ke voi nhiet do, doc duoc.
    """
    gom = defaultdict(list)                   # dv -> [(t_vn, v)]
    for d in ngay.values():
        for r in d["chuoi"]:
            dv = r.get("don_vi") or r.get("unit")
            v = so(r.get("ATWI_percent"))
            t = gio_vn(r.get("cua_so_bat_dau_UTC"))
            if dv is not None and v is not None and t is not None:
                gom[dv].append((t, v))
    if not gom:
        return {}
    for dv in gom:
        gom[dv].sort()
    # Chon `top` co so theo ATWI TRUNG BINH, khong theo dinh — de bieu do dien
    # bien trong ngay noi ve nhung co so co TAI THUONG XUYEN cao nhat, chu
    # khong ve nhung co so co mot cua so dinh ngau nhien.
    xh = sorted(gom, key=lambda dv: -float(np.mean([v for _, v in gom[dv]])))[:top]

    fig, ax = plt.subplots(figsize=(15, 7.0))
    mau_d = plt.get_cmap("tab10")
    kq = {}
    for i, dv in enumerate(xh):
        xs = [t for t, _ in gom[dv]]
        ys = [v for _, v in gom[dv]]
        ax.plot(xs, ys, lw=0.7, color=mau_d(i % 10), zorder=2, alpha=0.20)
        theo_gio = defaultdict(list)
        for t, v in gom[dv]:
            theo_gio[t.replace(minute=0, second=0, microsecond=0)].append(v)
        gx = sorted(theo_gio)
        gy = [max(theo_gio[t]) for t in gx]
        ax.plot(gx, gy, lw=2.1, color=mau_d(i % 10),
                label=ten_hien(dv, ten_map), zorder=3)
        j = int(np.argmax(ys))
        ax.plot([xs[j]], [ys[j]], marker="o", ms=6.5, color=mau_d(i % 10),
                mec="white", mew=1.2, zorder=5)
        kq[dv] = {"ten": ten_hien(dv, ten_map), "ATWI_max": round(ys[j], 2),
                  "thoi_diem_dinh_VN": xs[j].strftime("%Y-%m-%d %H:%M") + " +07",
                  "so_cua_so": len(ys),
                  "dinh_tung_gio_VN": {t.strftime("%Y-%m-%d %H"): round(v, 2)
                                       for t, v in zip(gx, gy)}}
    ax.set_ylim(top=max(v for dv in xh for _, v in gom[dv]) * 1.22)
    for k, c in (("normalMax", "#2E7D32"), ("watchMax", "#F9A825"),
                 ("highMax", "#C62828")):
        ax.axhline(ng[k], color=c, ls="--", lw=1.1, alpha=0.8, zorder=1)
        ax.text(ax.get_xlim()[1], ng[k], f"{TEN_NGUONG[k]} {ng[k]:.0f} ", color=c,
                fontsize=8.5, va="bottom", ha="right", fontweight="bold")

    # Ranh gioi 24 gio ke tu moc goc cua ban ghi — phan sau la duoi cua kich ban
    t0 = None
    for d in ngay.values():
        g = (d.get("thanh_phan") or {}).get("thoi_diem_goc_UTC")
        if g:
            t0 = _utc(g)
            break
    duoi = {}
    if t0 is not None:
        moc = t0 + dt.timedelta(hours=24 + LECH_VN_GIO)
        het = max(t for dv in xh for t, _ in gom[dv])
        if moc < het:
            ax.axvspan(moc, het, color="#ECEFF1", zorder=0)
            ax.axvline(moc, color="#90A4AE", lw=1.2, ls=":", zorder=1)
            ax.text(moc, ax.get_ylim()[1] * 0.985,
                    "  sau 24 giờ mô phỏng (đuôi kịch bản)", fontsize=8.5,
                    color="#607D8B", va="top", ha="left", fontweight="bold")
            duoi = {"moc_24h_VN": moc.strftime("%Y-%m-%d %H:%M") + " +07",
                    "het_ban_ghi_VN": het.strftime("%Y-%m-%d %H:%M") + " +07"}
    ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%H:%M"))
    ax.xaxis.set_major_locator(matplotlib.dates.HourLocator(interval=2))
    ax.set_xlabel("Giờ Việt Nam (UTC+7)")
    ax.set_ylabel("ATWI (%)")
    ax.set_title(f"Diễn biến tải công việc trong ngày — {top} cơ sở có đỉnh cao "
                 f"nhất · {nhan_ky}\nĐường đậm = đỉnh từng giờ · nền mờ = chuỗi "
                 "gốc 5 phút · chấm tròn = đỉnh của cơ sở",
                 loc="left", pad=10, fontsize=13)
    ax.legend(frameon=False, ncols=3, fontsize=9, loc="upper left")
    fig.autofmt_xdate(rotation=0, ha="center")
    fig.savefig(RA / "03_dien_bien_trong_ngay.png", dpi=140, bbox_inches="tight")
    plt.close(fig)
    return {"co_so": kq, "duoi_kich_ban": duoi}


# ===========================================================================
# Hinh 4 — ACC Ha Noi vs ACC Ho Chi Minh theo phan khu
# ===========================================================================
def h4_acc(ngay: dict, ng: dict, ten_map: dict, nhan_ky: str) -> dict:
    mx = gom_tom_tat(ngay, "ATWI_max")
    tb = gom_tb_da_cat(ngay)
    ks = gom_tom_tat(ngay, "so_KSVKL")
    loai = {}
    for d in ngay.values():
        for dv, r in d["tom_tat"].items():
            loai[dv] = r.get("loai")
    pk = [dv for dv, l in loai.items() if l == "acc_phan_khu"]
    if not pk:
        return {}

    def so_pk(dv):
        m = re.search(r"-(\d+)$", dv)
        return int(m.group(1)) if m else 0

    han = sorted([d for d in pk if d.startswith("VVHN")], key=so_pk)
    hcm = sorted([d for d in pk if d.startswith("VVHM")], key=so_pk)

    tt = defaultdict(lambda: {"qua_canh": [], "cat_ha": [], "chuyen_giao": []})
    for d in ngay.values():
        for a, v in ((d["thanh_phan"] or {}).get("acc") or {}).items():
            if isinstance(v, dict) and "ty_trong_qua_canh" in v:
                tt[a]["qua_canh"].append(float(v["ty_trong_qua_canh"]) * 100)
                tt[a]["cat_ha"].append(float(v["ty_trong_cat_ha"]) * 100)
                tt[a]["chuyen_giao"].append(
                    float(v.get("so_lan_chuyen_giao_giua_cac_phan_khu") or 0))

    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(15.5, 7.0),
                                  gridspec_kw={"width_ratios": [2.55, 1]},
                                  layout="constrained")
    nhom = [("ACC Hà Nội", han, "#1565C0", "#64B5F6"),
            ("ACC Hồ Chí Minh", hcm, "#C62828", "#EF9A9A")]
    tran = max([float(np.max(mx.get(dv, [0]))) for dv in han + hcm] + [1.0])
    x0, vitri, nhan, kq_pk = 0, [], [], {}
    for ten, ds, c, c2 in nhom:
        if not ds:
            continue
        xs = np.arange(len(ds)) + x0
        v_mx = [float(np.max(mx.get(dv, [0]))) for dv in ds]
        v_tb = [float(np.mean(tb.get(dv, [0]))) for dv in ds]
        ax.bar(xs - 0.19, v_mx, color=c, width=0.38, label=f"{ten} — đỉnh",
               zorder=3)
        ax.bar(xs + 0.19, v_tb, color=c2, width=0.38,
               label=f"{ten} — trung bình", zorder=3)
        for x, a, b, dv in zip(xs, v_mx, v_tb, ds):
            ax.text(x - 0.19, a + tran * 0.015, f"{a:.0f}", ha="center",
                    fontsize=9, fontweight="bold", zorder=4)
            ax.text(x + 0.19, b + tran * 0.015, f"{b:.0f}", ha="center",
                    fontsize=8.5, color="#546E7A", zorder=4)
            n = int(np.max(ks.get(dv, [0])))
            kq_pk[dv] = {"ten": ten_hien(dv, ten_map),
                         "ATWI_max": round(a, 2), "ATWI_mean": round(b, 2),
                         "so_KSVKL": n, "muc": muc(a, ng)}
            vitri.append(x)
            m = re.search(r"-(\d+)$", dv)
            nhan.append(f"PK {m.group(1) if m else dv}\n{n} KSVKL")
        ax.text(float(np.mean(xs)), -tran * 0.145, ten, ha="center", fontsize=11,
                fontweight="bold", color=c)
        x0 += len(ds) + 1.1
    ax.set_xticks(vitri)
    ax.set_xticklabels(nhan, rotation=0, fontsize=9)
    ax.set_ylim(0, tran * 1.26)
    for k, c in (("normalMax", "#2E7D32"), ("watchMax", "#F9A825"),
                 ("highMax", "#C62828")):
        ax.axhline(ng[k], color=c, ls="--", lw=1.1, alpha=0.8, zorder=1)
        ax.text(ax.get_xlim()[1], ng[k], f"{TEN_NGUONG[k]} {ng[k]:.0f} ", color=c,
                fontsize=8.5, va="bottom", ha="right", fontweight="bold")
    ax.set_ylabel("ATWI (%)")
    ax.set_title("Tải công việc theo phân khu — hai Trung tâm kiểm soát đường dài",
                 loc="left", pad=10)
    ax.legend(frameon=False, fontsize=9, ncols=2, loc="upper center")

    accs = sorted(tt)
    kq_cc = {}
    if accs:
        qc = [float(np.mean(tt[a]["qua_canh"])) for a in accs]
        ch = [float(np.mean(tt[a]["cat_ha"])) for a in accs]
        xs = np.arange(len(accs))
        ax2.bar(xs, ch, color="#1565C0", width=0.5, zorder=3,
                label="Cất/hạ tại sân bay Việt Nam")
        ax2.bar(xs, qc, bottom=ch, color="#90A4AE", width=0.5, zorder=3,
                label="Quá cảnh")
        for x, (a, b, nm) in enumerate(zip(ch, qc, accs)):
            ax2.text(x, a / 2, f"{a:.1f} %", ha="center", va="center",
                     color="white", fontsize=9.5, fontweight="bold", zorder=4)
            ax2.text(x, a + b / 2, f"{b:.1f} %", ha="center", va="center",
                     color="#263238", fontsize=9.5, fontweight="bold", zorder=4)
            kq_cc[nm] = {"cat_ha_pc": round(a, 2), "qua_canh_pc": round(b, 2),
                         "so_lan_chuyen_giao_giua_cac_phan_khu":
                             int(np.sum(tt[nm]["chuyen_giao"])),
                         "ATWI_max_toan_ACC": round(float(np.max(mx.get(nm, [0]))), 2),
                         "so_KSVKL": int(np.max(ks.get(nm, [0])))}
        ax2.set_xticks(xs)
        ax2.set_xticklabels([ten_gon(a, ten_map) for a in accs], fontsize=10)
        ax2.set_ylabel("Tỷ trọng tàu bay (%)")
        ax2.set_ylim(0, 100)
        ax2.set_title("Cơ cấu tàu bay theo chiều bay", loc="left", pad=10)
        ax2.legend(frameon=False, fontsize=9, loc="lower center",
                   bbox_to_anchor=(0.5, -0.20))
    fig.suptitle(f"ACC Hà Nội và ACC Hồ Chí Minh — {nhan_ky}\n"
                 "Số KSVKL dưới mỗi phân khu là biên chế khai báo trong "
                 "atwi_positions.json, dùng làm mẫu số của ATWI",
                 x=0.0, ha="left", fontsize=13, fontweight="bold")
    fig.savefig(RA / "04_so_sanh_acc_phan_khu.png", dpi=140, bbox_inches="tight")
    plt.close(fig)
    return {"phan_khu": kq_pk, "co_cau": kq_cc}


# ===========================================================================
# Hinh 5 (bo sung) — Phan bo muc tai theo so khung gio
# ===========================================================================
def h5_phan_bo(ngay: dict, ng: dict, ten_map: dict, nhan_ky: str,
               top: int = 18) -> dict:
    gom = defaultdict(list)
    for d in ngay.values():
        for r in d["chuoi"]:
            dv = r.get("don_vi") or r.get("unit")
            v = so(r.get("ATWI_percent"))
            if dv is not None and v is not None:
                gom[dv].append(v)
    if not gom:
        return {}
    xh = sorted(gom, key=lambda dv: -float(np.mean(gom[dv])))[:top]
    muc_ds = ("normal", "watch", "high", "critical")
    P = {k: [] for k in muc_ds}
    dem = {}
    for dv in xh:
        n = len(gom[dv])
        c = {k: 0 for k in muc_ds}
        for v in gom[dv]:
            c[muc(v, ng)] += 1
        dem[dv] = dict(c, tong=n)
        for k in muc_ds:
            P[k].append(c[k] / n * 100.0)

    fig, ax = plt.subplots(figsize=(13, max(4.5, 0.4 * len(xh) + 2.4)))
    y = np.arange(len(xh))
    duoi = np.zeros(len(xh))
    for k in muc_ds:
        ax.barh(y, P[k], left=duoi, color=MAU[k], height=0.7, label=TEN_MUC[k],
                zorder=3)
        for i, (v, b) in enumerate(zip(P[k], duoi)):
            if v >= 6:
                ax.text(b + v / 2, i, f"{v:.0f}%", ha="center", va="center",
                        fontsize=8, color="white", fontweight="bold", zorder=4)
        duoi += np.array(P[k])
    ax.set_yticks(y)
    ax.set_yticklabels([ten_hien(dv, ten_map) for dv in xh], fontsize=9)
    ax.set_xlabel("Tỷ lệ số cửa sổ 5 phút (%)")
    ax.set_xlim(0, 100)
    ax.set_title(f"Phân bố mức tải theo cơ sở — {nhan_ky}", loc="left", pad=12)
    ax.legend(loc="lower right", frameon=False, ncols=4, fontsize=9)
    fig.tight_layout()
    fig.savefig(RA / "05_phan_bo_muc_tai.png", dpi=140)
    plt.close(fig)
    return {dv: {"ty_le_pc": {k: round(P[k][i], 2) for k in muc_ds},
                 "so_cua_so": dem[dv]} for i, dv in enumerate(xh)}


# ===========================================================================
# Hinh 6 — Dien bien nhieu ngay (CHI ve khi co >= 2 ngay)
# ===========================================================================
def h6_dien_bien_nhieu_ngay(ngay: dict, ng: dict, ten_map: dict,
                            top: int = 8) -> dict:
    if len(ngay) < 2:
        return {}
    gom = defaultdict(dict)
    for d_ten, d in sorted(ngay.items()):
        for dv, r in d["tom_tat"].items():
            v = so(r.get("ATWI_max"))
            if v is not None:
                gom[dv][d_ten] = v
    if not gom:
        return {}
    xh = sorted(gom, key=lambda dv: -float(np.mean(list(gom[dv].values()))))[:top]
    ngays = sorted({d for dv in xh for d in gom[dv]})

    fig, ax = plt.subplots(figsize=(14, 6))
    mau_d = plt.get_cmap("tab10")
    for i, dv in enumerate(xh):
        ax.plot(range(len(ngays)), [gom[dv].get(d) for d in ngays], marker="o",
                ms=3.6, lw=1.8, color=mau_d(i % 10),
                label=ten_hien(dv, ten_map), zorder=3)
    for k, c in (("normalMax", "#2E7D32"), ("watchMax", "#F9A825"),
                 ("highMax", "#C62828")):
        ax.axhline(ng[k], color=c, ls="--", lw=1, alpha=0.6, zorder=1)
    ax.set_xticks(range(len(ngays)))
    ax.set_xticklabels([d[-5:] for d in ngays], fontsize=8, rotation=45)
    ax.set_xlabel("Ngày")
    ax.set_ylabel("ATWI đỉnh trong ngày (%)")
    ax.set_title("Diễn biến tải công việc theo ngày — các cơ sở bận nhất",
                 loc="left", pad=14)
    ax.legend(frameon=False, ncols=3, fontsize=9)
    fig.tight_layout()
    fig.savefig(RA / "06_dien_bien_nhieu_ngay.png", dpi=140)
    plt.close(fig)
    return {dv: {d: round(gom[dv][d], 2) for d in sorted(gom[dv])} for dv in xh}


# ===========================================================================
def main():
    global RA
    ap = argparse.ArgumentParser()
    ap.add_argument("--thu-muc", default=str(KQ))
    ap.add_argument("--ra", default=str(RA))
    a = ap.parse_args()
    base = Path(a.thu_muc)
    RA = Path(a.ra)
    RA.mkdir(parents=True, exist_ok=True)

    ngay, bo_cuc = nap_tat_ca(base)
    ds_ngay = sorted(ngay)
    print(f"Bo cuc: {bo_cuc} — {len(ngay)} ngay: {ds_ngay[0]} .. {ds_ngay[-1]}")

    if len(ngay) == 1:
        d0 = dt.datetime.strptime(ds_ngay[0], "%Y-%m-%d")
        nhan_ky = f"ngày cao điểm {d0.strftime('%d/%m/%Y')}"
    else:
        a0 = dt.datetime.strptime(ds_ngay[0], "%Y-%m-%d")
        a1 = dt.datetime.strptime(ds_ngay[-1], "%Y-%m-%d")
        nhan_ky = (f"{len(ngay)} ngày, {a0.strftime('%d/%m')}–"
                   f"{a1.strftime('%d/%m/%Y')}")

    ma = sorted({dv for d in ngay.values() for dv in d["tom_tat"]}
                | {r.get("don_vi") for d in ngay.values() for r in d["chuoi"]
                   if r.get("don_vi")})
    ten_map = dung_ten_co_so(GOC, ma)
    thieu = [m for m in ma if ten_map.get(m) == m]
    if thieu:
        print(f"CANH BAO: khong co ten tieng Viet trong nguon cho: {thieu} "
              f"— giu nguyen ma ICAO, khong doan ten.")

    ng = doc_nguong(ngay)
    print(f"Nguong muc tai (doc tu ket qua): {ng}")

    dl = {
        "sinh_luc": dt.datetime.now(dt.timezone.utc)
                      .strftime("%Y-%m-%dT%H:%M:%SZ"),
        "bo_cuc": bo_cuc, "so_ngay": len(ngay), "ngay": ds_ngay,
        "nhan_ky": nhan_ky, "nguong": ng,
        "ten_co_so": ten_map,
        "ten_co_so_khong_co_nguon": thieu,
        "h1_xep_hang": h1_xep_hang(ngay, ng, ten_map, nhan_ky),
        "h2_nhiet_do": h2_nhiet_do(ngay, ng, ten_map, nhan_ky),
        "h3_trong_ngay": h3_trong_ngay(ngay, ng, ten_map, nhan_ky),
        "h4_acc": h4_acc(ngay, ng, ten_map, nhan_ky),
        "h5_phan_bo": h5_phan_bo(ngay, ng, ten_map, nhan_ky),
        "h6_dien_bien_nhieu_ngay": h6_dien_bien_nhieu_ngay(ngay, ng, ten_map),
    }
    (RA / "bieu_do_so_lieu.json").write_text(
        json.dumps(dl, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(f"Da ghi {RA}")
    for p in sorted(RA.glob("*.png")):
        print(f"  {p.name}  ({p.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
