"""Tinh chi so ATWI cho MOI CO SO ATS tu mot tep vet bay mo phong.

Pham vi: 21 san bay co cau hinh vi tri truc + ACC Ha Noi (tong va 4 phan khu)
+ ACC Ho Chi Minh (tong va 7 phan khu).

RANG BUOC SO MOT — cong thuc ATWI KHONG duoc chep lai o day.
    Tep nay KHONG tinh ATWI. No chi (1) tach vet bay theo co so, (2) ghi mot
    ban ghi dung dinh dang `FTS Server/simulation_results/<id>/` cho tung co
    so, (3) GOI `WebATM.server.atwi_analyzer.analyze_recording_atwi()` — ham
    SAN PHAM — roi (4) gop ket qua ra CSV/JSON.

    Ly do: `tests/test_atwi_dac_ta_v21.py` tung tu chep cong thuc ngay trong
    file test, nen suot mot thoi gian dai KHONG ai phat hien ma san pham dung
    co nhi phan thay vi muc do 0-3 (thieu 39,3 % tai o dong mau W06). Chep
    lai cong thuc o day se lap lai dung sai lam do.

    Cho DUY NHAT khong lay thang tu ham san pham la MAU SO: ham san pham
    chuan hoa theo `model.atcoOnPosition` (= 1 nguoi). Moi co so lai co so
    KSVKL rieng (ACC: 2 nguoi/phan khu = EC + PLC). Tep nay thay so nguoi
    trong mau so — DUNG CACH ma chinh `atwi_analyzer.py:433` lam cho tung vi
    tri truc (`p_capacity = ... * p["atcoCount"] * ...`). Tu so, he so dia
    phuong hoa va nguong phan loai van la cua ham san pham. Khi mot co so chi
    co 1 KSVKL thi con so phai TRUNG KHIT voi ham san pham — test khoa dieu
    nay.

GAN CO SO (khong co diem nao tu bia):
  - Phan khu ACC: `FTS Server/tools/gan_sector.py` (`BoGanSector`).
  - Vung CTR san bay: da giac `service == "CTR"` trong
    `WebATM/static/data/vietnam_tma_app_control_areas.geojson`, gan ve ICAO
    bang phep DIEM-QUY-CHIEU-TRONG-DA-GIAC (ARP tu `vatm_aerodromes.geojson`)
    chu khong doi chieu ten tieng Viet. Tran do cao doc tu truong `vertical`.
    Quy dinh nguoi dung 24/12/2026: "tai cua KSVKL chi tinh cho 01 nguoi
    trong toan bo CTR, dieu hanh tau bay tu khi vao CTR den khi ha canh".
  - Vung TMA (tiep can): da giac `service == "TMA"` trong CUNG tep do, gan ve
    ICAO bang CUNG phep ARP-trong-da-giac, nhung chi giu cac ICAO CO VI TRI
    APP trong `atwi_positions.json` (xem `BoGanTMA`). Doc CA SAN lan TRAN tu
    truong `vertical` — TMA la mot TANG khong gian, khong phai hinh hop tu
    mat dat (vi du Noi Bai TMA: 2500 ft - FL155).

    LOI DA SUA (26/12/2026): truoc ban nay tep KHONG he nhac toi TMA — chi
    gan theo da giac CTR. Hau qua kep: (1) san bay bi tinh THIEU, vi du Tan
    Son Nhat chi duoc tinh tau bay vua trong 5,1 NM vua duoi 2500 ft, nen hai
    vi tri APP cua VVTS KHONG nhan mot tau bay nao; (2) ACC bi tinh THUA, vi
    da giac phan khu ACC deu bat dau tu FL0 nen toan bo luu luong trong TMA
    bi quy thanh tai cua ACC.
  - THU TU UU TIEN VUNG (`THU_TU_UU_TIEN`, moi mau chi thuoc DUNG MOT don vi
    la): CTR (dai san) -> TMA (tiep can) -> phan khu ACC (duong dai). Can cu:
    (a) da giac ACC trong KMZ deu bat dau tu FL0 nen mot mau o 2000 ft trong
    CTR Noi Bai cung nam trong Sector 1 Ha Noi; (b) CTR nam TRON trong TMA o
    4/5 cap da do duoc (Noi Bai, Cam Ranh, Phu Quoc, Tan Son Nhat), nen neu
    TMA thang CTR thi cac vi tri TWR/GCU se rong. Dao thu tu bang `--uu-tien`.
  - Phan khu tiep can (`nhom == "phan_khu_tiep_can"` trong atwi_positions):
    diem chuyen giao o 8 NM cach THEM DUONG CHC
    (`FTS Server/data/runway_geometry/*.json`, chi dung tep
    `geometryStatus == "verified"`), theo quy dinh "01 nguoi dieu hanh tu khi
    tau bay vao CTR den khi chuyen giao cho TWR tai 8 NM". Vong 8 NM la RANH
    GIOI CHIA DOI chu khong phai phep loai bo: NGOAI 8 NM -> `<ICAO>-APP`,
    TRONG 8 NM -> `<ICAO>-TWR`. Chi khi san do khong co vi tri truc TWR thi
    phan trong 8 NM moi bi loai (ly do `cat_8nm`).
  - TACH TWR/APP: san bay nao vua co vi tri APP vua co vi tri khac (TWR/GCU)
    thi duoc tach thanh HAI DON VI LA — `<ICAO>-TWR` nhan tai CTR, `<ICAO>-APP`
    nhan tai TMA — cong mot dong GOP `<ICAO>` (khong phai don vi la, dung mau
    cua ACC tong). Khong tach thi tai TMA van bi chia cho ca TWR lan GCU.

Chay thu:
    .venv/Scripts/python.exe "FTS Server/tools/tinh_atwi_moi_co_so.py" --help
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import re
import shutil
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
THU_MUC_TOOLS = Path(__file__).resolve().parent
for _p in (str(REPO), str(THU_MUC_TOOLS)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

# --------------------------------------------------------------------------
# Duong dan (tat ca TUONG DOI voi goc repo — ham san pham cung dung duong dan
# tuong doi nen bat buoc phai chdir ve goc repo truoc khi goi, xem dat_goc()).
# --------------------------------------------------------------------------
TEP_CTR_CHINH = "WebATM/static/data/vietnam_tma_app_control_areas.geojson"
TEP_CTR_PHU = "WebATM/static/data/vatm_kmz/vatm_tma_ctr.geojson"

#: Bo vung troi tu KMZ CHINH THUC 21/12/2026 (`gop_vungtroi_20261221.py` sinh).
#: Cung luoc do `name`/`service`/`vertical` voi `TEP_CTR_CHINH` nen doc duoc
#: bang cung ma, CONG THEM `san_ft`/`tran_ft`/`icao` da giai san. Chon bang
#: `--bo-vung-troi 20261221`. Tep cu GIU NGUYEN de do truoc/sau.
TEP_CTR_20261221 = "FTS Server/data/vungtroi_20261221/ctr_tma_chuan.geojson"
TEP_SECTOR_20261221 = "FTS Server/data/acc_sectors_unified_20261221.geojson"
TEP_ARP = "WebATM/static/data/vatm_kmz/vatm_aerodromes.geojson"
THU_MUC_CHC = "FTS Server/data/runway_geometry"
THU_MUC_BAN_GHI = "FTS Server/simulation_results"
THU_MUC_KET_QUA_MD = "results/atwi_thang11"

NM_SANG_KM = 1.852
VN_OFFSET = timedelta(hours=7)

#: BAY san bay KHONG co da giac CTR trong bat ky nguon nao cua repo. Nguoi dung
#: chot 26/12/2026 dung VONG TRON BAN KINH thay the. Ca hai phuong an ban kinh
#: deu mang `can_xac_nhan: true` — day la hinh tron thay the, KHONG phai ranh
#: gioi CTR that.
#:
#: Ban dau danh sach nay co 5 san (theo docs/ATWI_READINESS_CHECK.md ban cu). Da
#: do lai bang phep ARP-trong-da-giac: bao cao do SOT VVCI (Cat Bi) va VVVD (Van
#: Don) — nguon phu `vatm_kmz/vatm_tma_ctr.geojson` co "CTR CAT BI"/"CTR VAN DON"
#: nhung la LineString chu khong phai da giac kin. Nguoi dung chot 26/12/2026 mo
#: rong danh sach len 7 san, cung ban kinh cung tran.
SAN_THAY_THE = ("VVCS", "VVVH", "VVRG", "VVTX", "VVDB", "VVCI", "VVVD")
BAN_KINH_CHOT_NM = 10.0      # nguoi dung chot 26/12/2026
BAN_KINH_DO_NHAY_NM = 16.2   # trung vi ban kinh tuong duong cua 15 CTR that

# Ten truong cua mot mau trong replay_track.jsonl — doc tu
# atwi_analyzer.load_recording_dataset + mot ban ghi that trong
# FTS Server/simulation_results/recording_20261224_160328/replay_track.jsonl
TRUONG_MAU = ("t", "callsign", "lat", "lon", "altitudeFt", "speedKt",
              "headingDeg", "verticalSpeedFpm", "status", "conflictStatus")


def dat_goc() -> Path:
    """chdir ve goc repo. BAT BUOC truoc khi goi ham san pham: `atwi_api`
    va `recordings_api` deu dung `Path("FTS Server/...")` tuong doi."""
    os.chdir(REPO)
    return REPO


# ==========================================================================
# PHAN 1 — Nap hinh hoc
# ==========================================================================

def _ft_tu_chuoi_vertical(v: str | None) -> float | None:
    """'SFC - 2150 m (7000 ft)' -> 7000.0. Khong doc duoc -> None.

    CHI DUNG CHO CTR: CTR luon bat dau tu SFC nen chi can tran, va chuoi
    `vertical` cua CTR chi co DUNG MOT gia tri ft. Vung TMA thi KHAC — no co
    ca san lan tran va chuoi co HAI gia tri, lay gia tri dau tien se ra SAN
    chu khong phai tran. Dung `_dai_cao_tu_chuoi_vertical` cho TMA.
    """
    if not v:
        return None
    m = re.search(r"\(\s*([0-9]+)\s*ft\s*\)", str(v), re.IGNORECASE)
    return float(m.group(1)) if m else None


def _moc_cao_ft(doan: str) -> tuple[float | None, bool, str]:
    """Mot ve cua chuoi `vertical` -> (ft, can_xac_nhan, ly_do).

    Ba dang co thuc trong `vietnam_tma_app_control_areas.geojson`:
      'SFC'                 -> 0 ft
      'FL155'               -> 15500 ft
      '750 m (2500 ft)'     -> 2500 ft
      '450-750 m (1500-2500 ft)' -> KHOANG: lay can DUOI (1500) va danh dau
    """
    s = str(doan).strip()
    if re.fullmatch(r"(?i)\s*(SFC|GND|MSL)\s*", s):
        return 0.0, False, ""
    m_fl = re.search(r"(?i)\bFL\s*([0-9]{2,3})\b", s)
    if m_fl:
        return float(m_fl.group(1)) * 100.0, False, ""
    m_kh = re.search(r"(?i)\(\s*([0-9]+)\s*-\s*([0-9]+)\s*ft\s*\)", s)
    if m_kh:
        lo, hi = float(m_kh.group(1)), float(m_kh.group(2))
        return lo, True, (f"nguon ghi mot KHOANG '{s.strip()}' chu khong phai mot "
                          f"moc — dang lay can DUOI {lo:.0f} ft (bao gom nhieu mau "
                          f"hon); phuong an kia la {hi:.0f} ft")
    m_ft = re.search(r"(?i)\(\s*([0-9]+)\s*ft\s*\)", s)
    if m_ft:
        return float(m_ft.group(1)), False, ""
    return None, True, f"khong doc duoc moc do cao tu '{s.strip()}'"


def _dai_cao_tu_chuoi_vertical(v: str | None
                               ) -> tuple[float | None, float | None, bool, str]:
    """'750 m (2500 ft) - FL155' -> (2500.0, 15500.0, False, '').

    Tra ve (san_ft, tran_ft, can_xac_nhan, ly_do). Tach o dau '-' CO KHOANG
    TRANG HAI BEN: moi dau '-' ben trong mot ve ('450-750 m') deu khong co
    khoang trang, nen phep tach nay dung cho ca 6 chuoi `vertical` cua
    TMA/CTL trong nguon.
    """
    if not v:
        return None, None, True, "nguon khong co truong 'vertical'"
    ve = re.split(r"\s+-\s+", str(v).strip())
    if len(ve) != 2:
        return None, None, True, (f"chuoi 'vertical' = '{v}' khong tach duoc thanh "
                                  f"dung hai ve san/tran (duoc {len(ve)} ve)")
    san, cx_s, ly_s = _moc_cao_ft(ve[0])
    tran, cx_t, ly_t = _moc_cao_ft(ve[1])
    ly = "; ".join(x for x in (ly_s, ly_t) if x)
    if san is not None and tran is not None and san >= tran:
        return san, tran, True, (f"{ly}; san {san:.0f} ft >= tran {tran:.0f} ft — "
                                 f"dai do cao rong, khong mau nao lot vao").strip("; ")
    return san, tran, (cx_s or cx_t or san is None or tran is None), ly


def nap_arp(tep: str = TEP_ARP) -> dict[str, tuple[float, float]]:
    """{ICAO: (lat, lon)} tu diem quy chieu san bay."""
    d = json.loads(Path(tep).read_text(encoding="utf-8"))
    ra = {}
    for f in d["features"]:
        g = f.get("geometry") or {}
        icao = (f.get("properties") or {}).get("icao")
        if icao and g.get("type") == "Point":
            lon, lat = g["coordinates"][0], g["coordinates"][1]
            ra[icao.upper()] = (float(lat), float(lon))
    return ra


@dataclass
class VungCTR:
    icao: str
    ten: str
    tran_ft: float | None
    nguon: str
    hinh: object = None          # shapely prepared geometry
    can_xac_nhan: bool = False
    ly_do: str = ""


def da_giac_tron(lat: float, lon: float, ban_kinh_nm: float, so_dinh: int = 180):
    """Vong tron ban kinh N NM quanh (lat, lon), xap xi equirectangular (sai so
    < 0,1 % o vi do Viet Nam). Dung cho CAC SAN KHONG CO DA GIAC CTR THAT."""
    from shapely.geometry import Polygon

    d_lat = ban_kinh_nm / 60.0
    d_lon = ban_kinh_nm / 60.0 / max(0.2, math.cos(math.radians(lat)))
    return Polygon([
        (lon + d_lon * math.sin(2 * math.pi * i / so_dinh),
         lat + d_lat * math.cos(2 * math.pi * i / so_dinh))
        for i in range(so_dinh)])


class BoGanCTR:
    """Nap da giac CTR va gan ve ICAO bang ARP-trong-da-giac.

    `ban_kinh_thay_the_nm > 0` thi bo sung VONG TRON thay the cho cac san
    trong `san_thay_the` ma khong co da giac CTR that. Tran do cao cua vong
    tron: `tran_thay_the_ft`, hoac TRUNG VI tran cua cac CTR that da nap
    (do tu chinh du lieu repo, khong go tay).
    """

    def __init__(self, nguon: str = "chinh", arp: dict | None = None,
                 ban_kinh_thay_the_nm: float = 0.0,
                 san_thay_the: tuple[str, ...] = SAN_THAY_THE,
                 tran_thay_the_ft: float | None = None,
                 tep: str | None = None):
        from shapely.geometry import Point, shape
        from shapely.prepared import prep

        self.arp = arp if arp is not None else nap_arp()
        self.canh_bao: list[str] = []
        self.vung: dict[str, VungCTR] = {}
        self.bo_qua: list[dict] = []
        self.ban_kinh_thay_the_nm = ban_kinh_thay_the_nm
        self.tran_thay_the_ft: float | None = None

        def nap(tep: str, loc, nhan: str, tran_mac_dinh_none: bool):
            d = json.loads(Path(tep).read_text(encoding="utf-8"))
            for f in d.get("features", []):
                p = f.get("properties") or {}
                if not loc(p):
                    continue
                ten = str(p.get("name") or "?")
                g = f.get("geometry") or {}
                if g.get("type") not in ("Polygon", "MultiPolygon"):
                    self.bo_qua.append({"ten": ten, "nguon": nhan,
                                        "ly_do": f"hinh hoc la {g.get('type')}, "
                                                 f"khong phai da giac kin"})
                    continue
                hinh = shape(g)
                # Nguon moi (KMZ 21/12/2026) GIAI SAN ICAO va ghi vao thuoc tinh
                # `icao`, vi co vung chi giai duoc bang `Name_Txt` chu khong phai
                # bang ten placemark. Ton trong gia tri do; nguon nao khong co
                # thi van dung ARP-trong-da-giac nhu cu.
                if p.get("icao"):
                    icao = str(p["icao"]).upper()
                else:
                    ben_trong = [k for k, (la, lo) in self.arp.items()
                                 if hinh.contains(Point(lo, la))]
                    if len(ben_trong) != 1:
                        self.bo_qua.append({
                            "ten": ten, "nguon": nhan,
                            "ly_do": f"co {len(ben_trong)} ARP ben trong "
                                     f"({ben_trong}) — khong gan duoc 1-1"})
                        continue
                    icao = ben_trong[0]
                if icao in self.vung:
                    continue          # nguon chinh thang nguon phu
                # `tran_ft` so hoc (nguon moi) thang viec doc lai chuoi
                # `vertical`: chuoi la ban DUNG LAI de tuong thich nguoc, con
                # `tran_ft` moi la gia tri goc.
                tran = p.get("tran_ft")
                tran = (float(tran) if tran is not None
                        else _ft_tu_chuoi_vertical(p.get("vertical")))
                self.vung[icao] = VungCTR(
                    icao=icao, ten=ten, tran_ft=tran, nguon=nhan, hinh=prep(hinh),
                    can_xac_nhan=(tran is None or bool(p.get("can_xac_nhan"))),
                    ly_do=(str(p.get("ly_do_can_xac_nhan") or "")
                           if tran is not None else
                           "khong doc duoc tran do cao tu nguon — coi nhu khong gioi "
                           "han tran, co the gop nham mau o muc bay cao vao CTR"),
                )

        if tep:
            nap(tep, lambda p: str(p.get("service", "")).upper() == "CTR",
                f"{Path(tep).name} (service=CTR)", False)
        else:
            nap(TEP_CTR_CHINH, lambda p: str(p.get("service", "")).upper() == "CTR",
                "vietnam_tma_app_control_areas.geojson (service=CTR)", False)
        if nguon == "gop":
            nap(TEP_CTR_PHU, lambda p: "CTR" in str(p.get("name", "")).upper(),
                "vatm_kmz/vatm_tma_ctr.geojson (KMZ, Decision-support/Non-operational)",
                True)

        # --- vong tron thay the cho cac san khong co da giac CTR that ---
        if ban_kinh_thay_the_nm and ban_kinh_thay_the_nm > 0:
            tran_that = sorted(v.tran_ft for v in self.vung.values()
                               if v.tran_ft is not None)
            if tran_the := tran_thay_the_ft:
                tran = float(tran_the)
                goc_tran = "tham so --tran-thay-the-ft"
            elif tran_that:
                tran = float(tran_that[len(tran_that) // 2])
                goc_tran = (f"TRUNG VI tran cua {len(tran_that)} CTR that da nap "
                            f"({tran_that[0]:.0f}-{tran_that[-1]:.0f} ft)")
            else:
                tran = None
                goc_tran = "khong co CTR that nao de lay trung vi — KHONG gioi han tran"
            self.tran_thay_the_ft = tran
            for icao in san_thay_the:
                if icao in self.vung:
                    continue
                if icao not in self.arp:
                    self.bo_qua.append({
                        "ten": icao, "nguon": "vong tron thay the",
                        "ly_do": "khong co diem quy chieu san bay (ARP) trong "
                                 "vatm_aerodromes.geojson"})
                    continue
                la, lo = self.arp[icao]
                self.vung[icao] = VungCTR(
                    icao=icao, ten=f"{icao} — vong tron thay the "
                                   f"{ban_kinh_thay_the_nm:g} NM",
                    tran_ft=tran,
                    nguon=f"VONG TRON THAY THE {ban_kinh_thay_the_nm:g} NM quanh ARP",
                    hinh=prep(da_giac_tron(la, lo, ban_kinh_thay_the_nm)),
                    can_xac_nhan=True,
                    ly_do=(f"KHONG co da giac CTR that cho {icao} trong repo. "
                           f"Nguoi dung chot 26/12/2026 dung ban kinh thay the; "
                           f"ban kinh dang dung {ban_kinh_thay_the_nm:g} NM, tran "
                           f"{tran if tran is not None else 'khong gioi han'} ft "
                           f"({goc_tran}). Con so ATWI cua san nay PHU THUOC vao "
                           f"lua chon ban kinh — xem atwi_do_nhay_ban_kinh_ctr.csv."),
                )

    def tim(self, lat: float, lon: float, alt_ft: float) -> str | None:
        """ICAO cua CTR chua diem nay, hoac None."""
        from shapely.geometry import Point

        pt = Point(lon, lat)
        for icao, v in self.vung.items():
            if v.tran_ft is not None and alt_ft > v.tran_ft:
                continue
            if v.hinh.contains(pt):
                return icao
        return None


@dataclass
class VungTMA:
    icao: str
    ten: str
    dich_vu: str                 # 'TMA' | 'CTL'
    san_ft: float | None         # SAN (day) cua tang khong gian
    tran_ft: float | None        # TRAN
    nguon: str
    hinh: object = None          # shapely prepared geometry
    can_xac_nhan: bool = False
    ly_do: str = ""
    arp_ben_trong: tuple[str, ...] = ()
    #: Ten PHAN KHU TIEP CAN DUNG CHUNG (truong `phanKhuChung` trong
    #: `atwi_positions.json`) khi da giac nay phuc vu NHIEU san bay. None =
    #: da giac cua rieng mot san.
    phan_khu_chung: str | None = None
    #: Cac ICAO cung dung da giac nay. Do dai > 1 nghia la vung tiep can dung
    #: chung; luc do `tim()` chia mau theo ARP GAN NHAT.
    thanh_vien: tuple[str, ...] = ()


class BoGanTMA:
    """Nap da giac TMA va gan ve ICAO bang ARP-trong-da-giac.

    VI SAO KHONG DUNG LAI `BoGanCTR`: TMA la mot TANG khong gian (co SAN, vi
    du Noi Bai TMA 2500 ft - FL155) con CTR luon bat dau tu SFC. Dung chung
    mot lop se phai bo truong `san_ft` cho CTR va lang le coi san = 0 cho TMA.

    PHEP GIAI TEN -> ICAO (khong doi chieu ten tieng Viet bang tay):
      1. Liet ke moi ARP nam TRONG da giac (y nhu `BoGanCTR`).
      2. Giao voi `icao_co_app` = cac ICAO CO VI TRI APP trong
         `atwi_positions.json`. Mot vung tiep can chi gan duoc cho co so nao
         co nguoi truc APP — khong co vi tri thi khong co mau so.
      3. Dung MOT ICAO con lai -> gan.
      4. Con NHIEU ICAO: neu TAT CA deu khai bao CUNG MOT `phanKhuChung`
         trong `atwi_positions.json` thi day la VUNG TIEP CAN DUNG CHUNG —
         gan da giac cho TUNG thanh vien va chia mau theo ARP GAN NHAT
         (xem `tim()`). Khac phan khu chung -> BO QUA va ghi ly do.

    Buoc 2 la cho khac dau tien so voi `BoGanCTR`, va no la cho xu ly tuong
    minh cua `TSN - Long Thanh - TMA`: da giac nay chua HAI ARP (VVTS va
    VVLT). VVLT khong co bat ky vi tri truc nao trong `atwi_positions.json`,
    nen sau buoc 2 chi con VVTS -> toan bo tai trong TMA nay thuoc VVTS-APP,
    dung nhu ten da giac ('TSN - Long Thanh' la MOT vung tiep can chung).

    Buoc 4 (them 26/12/2026) la cho xu ly `TMA CÁT BI`: da giac nay chua HAI
    ARP (VVCI va VVVD) va CA HAI deu co vi tri APP, nen buoc 3 that bai va
    truoc day ca da giac bi BO QUA — keo theo VVCI lan VVVD bien mat khoi ket
    qua. Nguoi dung xac nhan Cat Bi va Van Don la MOT phan khu tiep can phu
    trach CA HAI san; dieu do da duoc ghi san trong `atwi_positions.json`
    bang truong `phanKhuChung: "CATBI_VANDON"` tren ca bon vi tri. Buoc 4 doc
    dung truong do chu khong doi chieu ten tieng Viet.

    LOAI DICH VU (`dich_vu`) la MOT QUYET DINH, khong phai suy dien: mac dinh
    chi lay `service == "TMA"`. Nguon con mot da giac `service == "CTL"` (Da
    Nang, SFC-FL245, ban kinh tuong duong 103,1 NM, chua 5 ARP) — buoc 2 van
    giai duoc no ve VVDN, nen chinh bo loc dich vu moi la cho chan. Ly do
    chan: no khong phai vung tiep can cua RIENG mot san, no phu CTR cua Phu
    Bai / Chu Lai / Phu Cat / Pleiku va phan lon vung duong dai mien Trung tu
    MAT DAT den FL245. Doi y thi dua 'CTL' vao `--dich-vu-app`.

    Hai da giac cung giai ve mot ICAO thi da giac cua dich vu DUNG TRUOC
    trong `dich_vu` thang, da giac sau bi ghi vao `bo_qua`. Nho vay
    `--dich-vu-app CTL,TMA` do duoc phuong an "VVDN-APP om CTL thay vi TMA"
    ma khong phai sua ma.
    """

    def __init__(self, icao_co_app: set[str], arp: dict | None = None,
                 dich_vu: tuple[str, ...] = ("TMA",),
                 tep: str = TEP_CTR_CHINH,
                 phan_khu_chung: dict[str, str] | None = None):
        from shapely.geometry import Point, shape
        from shapely.prepared import prep

        self.arp = arp if arp is not None else nap_arp()
        self.icao_co_app = {s.upper() for s in icao_co_app}
        self.dich_vu = tuple(s.upper() for s in dich_vu)
        #: {ICAO: ten phan khu tiep can dung chung} doc tu `atwi_positions.json`
        self.phan_khu_chung = {k.upper(): v for k, v in
                               (phan_khu_chung or {}).items() if v}
        self.vung: dict[str, VungTMA] = {}
        self.bo_qua: list[dict] = []
        #: {ten phan khu chung: (ICAO, ...)} — cac vung tiep can dung chung da gan
        self.vung_dung_chung: dict[str, tuple[str, ...]] = {}

        d = json.loads(Path(tep).read_text(encoding="utf-8"))
        # Duyet theo THU TU DICH VU do nguoi goi dat ra, roi moi den thu tu
        # trong tep — de `--dich-vu-app CTL,TMA` cho ket qua khac 'TMA,CTL'
        # mot cach tuong minh thay vi phu thuoc thu tu feature trong GeoJSON.
        ds_feature = [f for dv in self.dich_vu for f in d.get("features", [])
                      if str((f.get("properties") or {}).get("service", "")).upper()
                      == dv]
        for f in ds_feature:
            p = f.get("properties") or {}
            dv = str(p.get("service", "")).upper()
            ten = str(p.get("name") or "?")
            g = f.get("geometry") or {}
            if g.get("type") not in ("Polygon", "MultiPolygon"):
                self.bo_qua.append({"ten": ten, "dich_vu": dv,
                                    "ly_do": f"hinh hoc la {g.get('type')}, khong "
                                             f"phai da giac kin"})
                continue
            hinh = shape(g)
            ben_trong = sorted(k for k, (la, lo) in self.arp.items()
                               if hinh.contains(Point(lo, la)))
            ung_vien = [k for k in ben_trong if k in self.icao_co_app]
            # Nguon moi da giai san `icao` (xem `BoGanCTR`). Chi dung khi no
            # CUNG nam trong tap co vi tri APP — khong co nguoi truc APP thi
            # khong co mau so, y nhu nhanh cu.
            if p.get("icao") and str(p["icao"]).upper() in self.icao_co_app:
                ung_vien = [str(p["icao"]).upper()]
            # --- Buoc 4: vung tiep can DUNG CHUNG cho nhieu san bay ---
            # Khong doi chieu ten tieng Viet: chi chap nhan khi MOI ung vien
            # deu khai bao CUNG MOT `phanKhuChung` trong atwi_positions.json.
            pkc = None
            if len(ung_vien) > 1:
                nhan = {self.phan_khu_chung.get(k) for k in ung_vien}
                if len(nhan) == 1 and None not in nhan:
                    pkc = nhan.pop()
            if len(ung_vien) != 1 and pkc is None:
                self.bo_qua.append({
                    "ten": ten, "dich_vu": dv, "arp_ben_trong": ben_trong,
                    "arp_co_vi_tri_APP": ung_vien,
                    "ly_do": (f"co {len(ben_trong)} ARP ben trong ({ben_trong}), "
                              f"trong do {len(ung_vien)} ARP co vi tri APP "
                              f"({ung_vien}) — khong gan duoc 1-1 ve mot co so"
                              + ("" if len(ung_vien) < 2 else
                                 f"; cac ung vien KHONG cung mot `phanKhuChung` "
                                 f"trong atwi_positions.json ("
                                 f"{ {k: self.phan_khu_chung.get(k) for k in ung_vien} })"
                                 f" nen khong coi la vung tiep can dung chung"))})
                continue
            if p.get("san_ft") is not None or p.get("tran_ft") is not None:
                san = (float(p["san_ft"]) if p.get("san_ft") is not None else None)
                tran = (float(p["tran_ft"]) if p.get("tran_ft") is not None else None)
                cx = bool(p.get("can_xac_nhan")) or san is None or tran is None
                ly = str(p.get("ly_do_can_xac_nhan") or "")
            else:
                san, tran, cx, ly = _dai_cao_tu_chuoi_vertical(p.get("vertical"))
            da_co = [k for k in ung_vien if k in self.vung]
            if da_co:
                self.bo_qua.append({
                    "ten": ten, "dich_vu": dv, "arp_ben_trong": ben_trong,
                    "ly_do": f"{', '.join(da_co)} da co vung tiep can "
                             f"'{self.vung[da_co[0]].ten}' — chi giu da giac dau tien"})
                continue
            if pkc is not None:
                self.vung_dung_chung[pkc] = tuple(ung_vien)
                cx = True
                ly = ((ly + "; ") if ly else "") + (
                    f"VUNG TIEP CAN DUNG CHUNG: da giac '{ten}' phu "
                    f"{len(ung_vien)} san bay ({', '.join(ung_vien)}) va ca "
                    f"{len(ung_vien)} deu khai bao phanKhuChung='{pkc}' trong "
                    f"atwi_positions.json, nen day la MOT phan khu tiep can phu "
                    f"trach ca {len(ung_vien)} san (nguoi dung xac nhan "
                    f"26/12/2026). Mau trong da giac duoc chia ve ARP GAN NHAT "
                    f"— day la QUY UOC BAO CAO de quy tai ve tung san, khong "
                    f"phai su that khai thac: ca {len(ung_vien)} san do CUNG "
                    f"mot kip truc dieu hanh. Con so dung de danh gia bien che "
                    f"phan khu la TONG cua {', '.join(ung_vien)}.")
            for icao in ung_vien:
                self.vung[icao] = VungTMA(
                    icao=icao, ten=ten, dich_vu=dv, san_ft=san, tran_ft=tran,
                    nguon=f"{Path(tep).name} (service={dv})", hinh=prep(hinh),
                    can_xac_nhan=cx, ly_do=ly, arp_ben_trong=tuple(ben_trong),
                    phan_khu_chung=pkc,
                    thanh_vien=tuple(ung_vien) if pkc is not None else (icao,))

    def tim(self, lat: float, lon: float, alt_ft: float) -> str | None:
        """ICAO cua vung tiep can chua diem nay, hoac None.

        Voi VUNG TIEP CAN DUNG CHUNG (`len(v.thanh_vien) > 1`) thi tra ve
        thanh vien co ARP GAN NHAT — nho vay moi mau van thuoc DUNG MOT don vi
        la, khong bi dem hai lan cho ca hai san. Thu tu duyet `self.vung`
        khong anh huong ket qua vi moi thanh vien deu tro toi cung da giac.
        """
        from shapely.geometry import Point

        pt = Point(lon, lat)
        for icao, v in self.vung.items():
            if v.san_ft is not None and alt_ft < v.san_ft:
                continue
            if v.tran_ft is not None and alt_ft > v.tran_ft:
                continue
            if v.hinh.contains(pt):
                if len(v.thanh_vien) > 1:
                    return min(
                        (k for k in v.thanh_vien if k in self.arp),
                        key=lambda k: khoang_cach_nm(lat, lon, *self.arp[k]),
                        default=icao)
                return icao
        return None


def nap_nguong_chc(thu_muc: str = THU_MUC_CHC) -> dict[str, list[tuple[float, float]]]:
    """{ICAO: [(lat, lon) cua tung them duong CHC]} — CHI lay tep
    `geometryStatus == "verified"`. Nguong trong `vatm_runways.geojson` la
    hinh hoc TONG HOP (phuong vi = so hieu x 10, VVDB lech 700 m) nen khong
    dung o day."""
    ra: dict[str, list[tuple[float, float]]] = {}
    p = Path(thu_muc)
    if not p.exists():
        return ra
    for tep in sorted(p.glob("*.json")):
        d = json.loads(tep.read_text(encoding="utf-8"))
        if d.get("geometryStatus") != "verified":
            continue
        diem = [(float(r["thresholdLat"]), float(r["thresholdLon"]))
                for r in d.get("runways", [])
                if r.get("thresholdLat") is not None and r.get("thresholdLon") is not None]
        if diem:
            ra[tep.stem.upper()] = diem
    return ra


def khoang_cach_nm(lat1, lon1, lat2, lon2) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return (2 * r * math.asin(math.sqrt(a))) / NM_SANG_KM


def tam_cat_8nm(icao_cat: set[str], nguong_chc: dict, arp: dict
                ) -> tuple[dict[str, list[tuple[float, float]]], dict[str, str]]:
    """Diem lay moc cho phep cat 8 NM cua cac phan khu tiep can.

    Uu tien THEM DUONG CHC da xac thuc (`runway_geometry/*.json`,
    `geometryStatus == "verified"`). Khong co thi lui ve DIEM QUY CHIEU SAN BAY
    (ARP) va danh dau — sai lech so voi them that toi da bang nua chieu dai
    duong CHC (~1 NM), tuc vong 8 NM thanh 8 NM +/- 1 NM.

    VI SAO CAN LUI: VVCI va VVVD KHONG co tep runway_geometry nao. Khong lui
    thi toan bo mau cua hai san bi loai va hai phan khu tiep can Cat Bi - Van
    Don khong tinh duoc — trong khi nguoi dung da chot 26/12/2026 la phai tinh.
    """
    tam: dict[str, list[tuple[float, float]]] = {}
    nguon: dict[str, str] = {}
    for icao in sorted(icao_cat):
        if icao in nguong_chc:
            tam[icao] = nguong_chc[icao]
            nguon[icao] = (f"them duong CHC da xac thuc "
                           f"({len(nguong_chc[icao])} them, {THU_MUC_CHC}/{icao}.json)")
        elif icao in arp:
            tam[icao] = [arp[icao]]
            nguon[icao] = ("DIEM QUY CHIEU SAN BAY (ARP) — khong co them duong "
                           "CHC da xac thuc; sai lech toi da ~1 NM so voi them that")
        else:
            nguon[icao] = "khong co ca them CHC lan ARP"
    return tam, nguon


# ==========================================================================
# PHAN 2 — Danh muc co so (lay tu atwi_positions.json, khong go tay)
# ==========================================================================

#: Cac loai don vi SAN BAY. `san_bay` la dong GOP (hoac don vi la duy nhat khi
#: san do khong tach duoc); `san_bay_twr`/`san_bay_app` la hai don vi LA cua
#: san bay co ca hai nhom vi tri; `app_phan_khu` la phan khu tiep can tach ra
#: khi bat `--tach-phan-khu-app` (`VVTS_ARR`, `VVNB_TMC_EC`, ...).
#:
#: PHAI co `app_phan_khu` o day. `la_san_bay` quyet dinh cach dem cat/ha trong
#: cua so dinh: don vi SAN BAY dem cat/ha TAI CHINH san do, con ACC/phan khu
#: dem tai BAT KY san VN nao. Phan khu tiep can thuoc dung mot san, nen thieu
#: no o day thi sau don vi con roi vao nhanh ACC va `so_cat_ha` sai han ban
#: chat. Do duoc 30/12/2026 khi ra soat het cac bo loc `loai` sau khi lat mac
#: dinh `--tach-phan-khu-app`.
LOAI_SAN_BAY = ("san_bay", "san_bay_twr", "san_bay_app", "app_phan_khu")


@dataclass
class CoSo:
    khoa: str                # 'VVTS' | 'VVTS-TWR' | 'VVHN' | 'VVHN-1'
    loai: str                # LOAI_SAN_BAY | 'acc' | 'acc_phan_khu'
    icao_truc: str           # gia tri dat vao metadata['airport']
    so_ksvkl: int
    vi_tri: list[str] = field(default_factory=list)
    nhom: str | None = None
    phan_khu: str | None = None
    la_don_vi_la: bool = True   # don vi LA = don vi duoc gan mau truc tiep

    @property
    def la_san_bay(self) -> bool:
        return self.loai in LOAI_SAN_BAY


def la_vi_tri_app(p: dict) -> bool:
    """Vi tri nay co phai vi tri TIEP CAN (APP) khong?

    Nhan dang bang MA VI TRI chu khong phai ten tieng Viet: moi vi tri APP
    trong `atwi_positions.json` deu co doan '-app' trong `id`
    (pos-vvts-app-ec, pos-vvts-app-plc, pos-vvpq-app-exec, pos-vvpq-app-coord,
    pos-vvci-app-phankhu, ...). GCU va TWR khong co doan nay, cac san le chi
    co 'pos-<icao>-ctr'.
    """
    return "-app" in str(p.get("id", "")).lower()


def danh_muc_co_so(vi_tri: list[dict], phan_khu_acc: dict[str, set[str]],
                   tach_phan_khu_app: bool = False) -> list[CoSo]:
    """Dung danh muc co so TU `atwi_positions.json` + danh sach phan khu that
    trong `acc_sectors_unified.geojson`. So KSVKL = TONG `atcoCount` cua cac
    vi tri truc thuoc co so do — khong go tay con so nao.

    San bay co CA vi tri APP lan vi tri khac (TWR/GCU) duoc tach lam ba dong,
    dung mau cua ACC tong / phan khu ACC:
        `<ICAO>`      — dong GOP, khong phai don vi la, du ca 5 vi tri
        `<ICAO>-TWR`  — don vi la, nhan tai trong CTR (GCU + TWR)
        `<ICAO>-APP`  — don vi la, nhan tai trong TMA
    Khong tach thi tai trong TMA bi chia cho ca GCU (chi co tac vu mat san) va
    TWR, lam loang dung phan tai ma hai vi tri APP phai ganh.

    San bay chi co MOT nhom (san le `pos-<icao>-ctr`, hay `phan_khu_tiep_can`
    cua Cat Bi / Van Don voi duy nhat mot vi tri APP) KHONG tach — giu nguyen
    mot dong `<ICAO>` la don vi la, y nhu truoc.
    """
    theo_icao: dict[str, list[dict]] = defaultdict(list)
    for p in vi_tri:
        if p.get("icao"):
            theo_icao[p["icao"].upper()].append(p)

    def _la_gcu(p: dict) -> bool:
        """Vi tri kiem soat mat dat (Ground Control Unit)."""
        return str(p.get("id", "")).lower().endswith("-gcu")

    def _so(ds: list[dict]) -> int:
        """Tong so KSVKL, BO QUA vi tri GCU.

        VI SAO BO GCU (nguoi dung chot 26/12/2026): kich ban sinh tu ke hoach
        bay KHONG mo phong pha lan banh, nen GCU khong co mot tac vu nao. Do
        duoc tren cua so dinh cua VVTS: GCU tai **0,0 giay / ATWI 0,0 %**,
        trong khi TWR-EC 828,3 s va APP-EC 760,5 s.

        De GCU trong mau so thi no mang DU suc chua ma khong co viec — rieng
        dieu do keo con so gop cua cac cang 5 vi tri xuong 1/5 (20 %). Day la
        mot phan ly do VVTS chi ra 19,57 % du la cang ban nhat nuoc.

        Khi nao kich ban mo phong ca lan banh/san do thi BO DIEU KIEN NAY.
        """
        return sum(int(p.get("atcoCount", 1)) for p in ds if not _la_gcu(p))

    ra: list[CoSo] = []
    for icao in sorted(theo_icao):
        ds = theo_icao[icao]
        nhom = next((p.get("nhom") for p in ds if p.get("nhom")), None)
        if nhom == "acc":
            # ACC tong
            ra.append(CoSo(khoa=icao, loai="acc", icao_truc=icao,
                           so_ksvkl=_so(ds),
                           vi_tri=[p["id"] for p in ds], nhom=nhom,
                           la_don_vi_la=False))
            # Tung phan khu: chi lay phan khu CO THAT trong da giac
            theo_pk: dict[str, list[dict]] = defaultdict(list)
            for p in ds:
                if p.get("phanKhu"):
                    theo_pk[str(p["phanKhu"])].append(p)
            for pk in sorted(theo_pk, key=lambda z: (len(z), z)):
                if pk not in phan_khu_acc.get(icao, set()):
                    continue
                ra.append(CoSo(khoa=f"{icao}-{pk}", loai="acc_phan_khu",
                               icao_truc=icao,
                               so_ksvkl=_so(theo_pk[pk]),
                               vi_tri=[p["id"] for p in theo_pk[pk]],
                               nhom=nhom, phan_khu=pk))
            continue

        app = [p for p in ds if la_vi_tri_app(p)]
        dai = [p for p in ds if not la_vi_tri_app(p)]
        if app and dai:
            ra.append(CoSo(khoa=icao, loai="san_bay", icao_truc=icao,
                           so_ksvkl=_so(ds), vi_tri=[p["id"] for p in ds],
                           nhom=nhom, la_don_vi_la=False))
            ra.append(CoSo(khoa=f"{icao}-TWR", loai="san_bay_twr", icao_truc=icao,
                           so_ksvkl=_so(dai), vi_tri=[p["id"] for p in dai],
                           nhom=nhom))
            ra.append(CoSo(khoa=f"{icao}-APP", loai="san_bay_app", icao_truc=icao,
                           so_ksvkl=_so(app), vi_tri=[p["id"] for p in app],
                           nhom=nhom))
            # Phan khu TMC/ARR — chi dung khi vi tri co the `phan_khu_atwi`
            # (gan o buoc 2, xem app_tmc_arr_rules_vvts_vvnb.json). Khong co
            # the thi khong sinh dong nao, moi san khac giu nguyen.
            theo_pk_app: dict[str, list[dict]] = defaultdict(list)
            for p in (app if tach_phan_khu_app else []):
                if p.get("phan_khu_atwi"):
                    theo_pk_app[str(p["phan_khu_atwi"])].append(p)
            for pk in sorted(theo_pk_app):
                ra.append(CoSo(khoa=pk, loai="app_phan_khu", icao_truc=icao,
                               so_ksvkl=_so(theo_pk_app[pk]),
                               vi_tri=[p["id"] for p in theo_pk_app[pk]],
                               nhom=nhom))
            # Don vi GOP theo khung gio (Noi Bai 17:00-22:00 UTC): mot EC duy
            # nhat lam ca hai phan khu. Mau so 1 nguoi, KHONG phai tong hai EC.
            gop = {str(p["gop_khung_gio"]["don_vi_gop"])
                   for p in (app if tach_phan_khu_app else [])
                   if p.get("gop_khung_gio")}
            for g in sorted(gop):
                ra.append(CoSo(khoa=g, loai="app_phan_khu", icao_truc=icao,
                               so_ksvkl=1,
                               vi_tri=[p["id"] for p in app
                                       if p.get("gop_khung_gio")],
                               nhom=nhom))
        else:
            ra.append(CoSo(khoa=icao, loai="san_bay", icao_truc=icao,
                           so_ksvkl=_so(ds), vi_tri=[p["id"] for p in ds],
                           nhom=nhom))
    return ra


#: Dinh danh DUY NHAT cua tien trinh dang chay, gan vao duoi ma ban ghi.
#:
#: LOI DA SUA (27/12/2026) — DOC TRUOC KHI BO: `dau_thoi_gian` chi co do phan
#: giai MOT GIAY (`%Y%m%d_%H%M%S`). Khi chay NHIEU NGAY SONG SONG, hai tien
#: trinh khoi dong trong cung mot giay sinh ra ma ban ghi GIONG HET nhau cho
#: cung mot co so, nen cung ghi vao `simulation_results/recording_<ts>_<co so>/`
#: roi de len nhau; ham san pham doc cai con lai va TRA VE KET QUA CUA NGAY KIA.
#:
#: Hau qua do duoc truoc khi sua: chay 30 ngay voi 4 tien trinh song song thi
#: ngay 02/03/05 trung mot dau thoi gian va ngay 14/15 trung mot dau thoi gian
#: khac — ACC Ha Noi ngay 02 va ngay 05 ra con so GIONG HET (mean 23,05 %, max
#: 60,17 %), ngay 14 va 15 cung vay, con ACC Ha Noi phan khu 1 ngay 05 nhay len
#: 81,71 % trong khi 14 ngay khac deu quanh 15 % voi cung luu luong. Khong co
#: ma nao bao loi — ket qua van du cot, van ra so, chi la SO CUA NGAY KHAC.
#:
#: `RECORDING_ID_PATTERN` cho phep hau to la `[a-zA-Z0-9]+` nen nhet PID vao
#: duoc ma khong pha mau.
TOKEN_TIEN_TRINH = f"p{os.getpid()}"


def ma_ban_ghi(khoa: str, dau_thoi_gian: str) -> str:
    """recording_<YYYYMMDD>_<HHMMSS>_<hau to alnum> — dung mau cua
    recordings_api.RECORDING_ID_PATTERN.

    Hau to mang ca khoa co so lan PID: khoa tach cac co so trong CUNG mot lan
    chay, PID tach cac LAN CHAY SONG SONG khoi nhau (xem TOKEN_TIEN_TRINH)."""
    hau = khoa.replace("-", "pk")
    hau = re.sub(r"[^A-Za-z0-9]", "", hau)
    return f"recording_{dau_thoi_gian}_{hau}{TOKEN_TIEN_TRINH}"


# ==========================================================================
# PHAN 3 — Doc vet bay + gan co so
# ==========================================================================

def nap_vet_bay(tep: str) -> dict[str, list[tuple]]:
    """`<ten>.track.json` -> {acid: [(t, lat, lon, alt_ft, gs_kt, hdg_deg), ...]}"""
    d = json.loads(Path(tep).read_text(encoding="utf-8"))
    if not isinstance(d, dict):
        raise SystemExit(f"{tep}: mong doi dict {{acid: [mau,...]}}, nhan "
                         f"{type(d).__name__}")
    ra = {}
    for acid, ds in d.items():
        mau = []
        for m in ds:
            if len(m) < 6:
                raise SystemExit(f"{tep}: mau cua {acid} chi co {len(m)} trường, "
                                 f"can 6 (t, lat, lon, alt_ft, gs_kt, hdg_deg)")
            mau.append((float(m[0]), float(m[1]), float(m[2]), float(m[3]),
                        float(m[4]), float(m[5])))
        mau.sort(key=lambda x: x[0])
        ra[acid] = mau
    return ra


#: THU TU UU TIEN GAN VUNG — moi mau chi thuoc DUNG MOT don vi la.
#:
#: CAN CU (do duoc, khong phai gia dinh):
#:   - ACC phai xuong cuoi: moi khoi phan khu ACC trong `acc_sectors_unified`
#:     deu co `fl_lo == 0`, nen mot mau o 2000 ft trong CTR Noi Bai dong thoi
#:     nam trong Sector 1 Ha Noi. De ACC len truoc thi ca san bay lan tiep can
#:     deu rong.
#:   - CTR phai tren TMA: do bang shapely tren chinh nguon, CTR nam TRON trong
#:     TMA o 4/5 cap (Noi Bai, Cam Ranh, Phu Quoc, Tan Son Nhat —
#:     `ctr.within(tma) == True`). Neu TMA thang CTR thi cac vi tri TWR/GCU
#:     cua bon san nay khong nhan duoc mau nao.
#:   - Hệ quả cua thu tu nay (phai ghi ro): Da Nang di NGUOC — `Da Nang - TMA`
#:     nam TRON trong `Da Nang - CTR` (`tma.within(ctr) == True`, 8,1 NM so voi
#:     32,4 NM, cung tran 9000 ft), nen VVDN-APP khong nhan duoc mau nao. Day
#:     la dac diem cua NGUON du lieu, khong phai cua thu tu uu tien.
THU_TU_UU_TIEN = ("ctr", "tma", "acc")


def _khoa_san_bay(icao: str, vung: str, icao_tach: set[str]) -> str:
    """ICAO + vung ('ctr'|'tma') -> khoa don vi LA.

    San bay duoc tach TWR/APP thi tai CTR ve `<ICAO>-TWR` va tai TMA ve
    `<ICAO>-APP`. San khong tach (san le, phan khu tiep can) giu khoa `<ICAO>`.
    """
    if icao not in icao_tach:
        return icao
    return f"{icao}-TWR" if vung == "ctr" else f"{icao}-APP"


def _khoa_don_vi(lat: float, lon: float, alt: float, bo_ctr: BoGanCTR, bo_sector,
                 tam_cat: dict, cat_nm: float, icao_cat: set[str],
                 uu_tien: str, *, bo_tma, icao_tach: set[str]
                 ) -> tuple[str | None, str, str]:
    """Mot mau -> (khoa don vi la, ly do neu khong gan duoc, ten vung).

    Thu tu quyet dinh: `THU_TU_UU_TIEN` = CTR -> TMA -> ACC. `--uu-tien=acc`
    dua ACC len dau (CTR va TMA giu nguyen thu tu tuong doi).

    Vong `cat_nm` la RANH GIOI GIUA APP VA TWR, khong phai mot phep loai bo.
    Voi san thuoc `icao_cat` (trung tam tiep can tai san), diem chuyen giao
    `cat_nm` chia khong gian lam DOI:

        - TRONG `cat_nm`  -> TWR cua chinh san do (`<ICAO>-TWR`);
        - NGOAI `cat_nm`  -> phan khu tiep can  (`<ICAO>-APP`).

    Phep chia nay thay cho da giac CTR/TMA o cac san do — chinh diem chuyen
    giao moi la ranh gioi truc, con da giac CTR cua Cat Bi / Van Don (~5,4 NM
    ban kinh tuong duong, nho hon `cat_nm`) khong trung voi no.

    LOI DA SUA (27/12/2026): truoc ban nay phep cat ap CUNG MOT CHIEU cho ca
    hai nhanh — mau trong `cat_nm` bi LOAI o ca nhanh CTR lan nhanh TMA, con
    phan ngoai `cat_nm` trong CTR lai duoc tra ve khoa `<ICAO>-TWR`. Tuc TWR
    nhan dung phan dang le thuoc APP, va phan that su cua TWR thi bi vut di.
    Hau qua do duoc: `VVCI-TWR` nhan 0 mau, bo tinh tu giai thich la "khong co
    mau nao roi vao vanh khan 8-10 NM" — mot vanh khan chi ton tai vi phep cat
    bi ap nguoc chieu.

    San thuoc `icao_cat` ma KHONG duoc tach TWR/APP (khong co vi tri truc TWR
    trong `atwi_positions.json`) thi phan trong `cat_nm` van bi LOAI — khong co
    vi tri nao trong pham vi tinh de nhan no. Day la truong hop duy nhat con
    lai cua ly do `cat_8nm`.

    `tam_cat` do `tam_cat_8nm()` dung san (them CHC da xac thuc, hoac ARP khi
    khong co them) — khong tra cuu/lui trong vong lap nong nay.

    `bo_tma=None` nghia la KHONG gan vung TMA — day la hanh vi SAI da ton tai
    truoc 26/12/2026, chi giu lai de do truoc/sau. Doi so la keyword bat buoc
    de khong ai vo tinh roi lai vao no.
    """
    icao_ctr = bo_ctr.tim(lat, lon, alt)
    icao_tma = bo_tma.tim(lat, lon, alt) if bo_tma is not None else None

    # --- Trung tam tiep can tai san: ranh gioi APP/TWR la VONG `cat_nm` -----
    # Xet CA hai nhanh (CTR truoc, roi TMA) vi o Cat Bi da giac CTR NHO HON ban
    # kinh cat, nen phan trong `cat_nm` con den tu ca vung tiep can.
    #
    # `not icao_ctr` o nhanh TMA la BAT BUOC, giu dung THU_TU_UU_TIEN: mau nam
    # trong CTR CUA MOT SAN KHAC van phai ve san do. Khong co dieu kien nay thi
    # vung tiep can dung chung Cat Bi - Van Don nuot ca tai dai Van Don: da giac
    # 'TMA CÁT BI' phu ca hai san va nay chi gan duoc cho VVCI (Van Don khong
    # con vi tri APP tu 27/12/2026), nen mau trong CTR Van Don se bi do thanh
    # VVCI-APP. Do duoc tren TOANQUOC-PEAK-20261129: 44 mau cua VVVD.
    icao_pk = (icao_ctr if icao_ctr in icao_cat
               else (icao_tma if (icao_tma in icao_cat and not icao_ctr)
                     else None))
    if icao_pk:
        tam = tam_cat.get(icao_pk)
        if not tam:
            return None, "phan_khu_tiep_can_thieu_moc_cat", ""
        if min(khoang_cach_nm(lat, lon, a, b) for a, b in tam) <= cat_nm:
            # Trong diem chuyen giao: tai cua DAI KIEM SOAT TAI SAN — nhung chi
            # len toi TRAN CTR DA CONG BO. Tren tran do la tau bay bay QUA PHIA
            # TREN dai, khong phai tau bay dai dieu hanh.
            #
            # Do duoc tren TOANQUOC-PEAK-20261129 tai Cat Bi (tran CTR 7 053,8 ft
            # trong bo vung troi chinh thuc 21/12/2026): trong 8 NM co 688 mau
            # duoi tran va 156 mau tren tran, trong do 6 tau bay CHI xuat hien o
            # tren tran (CCA408, CEB744, CEB746, HVN642, HVN646, PAL595) — toan
            # bo la bay qua. Khong chan tran thi 156 mau do thanh tai cua TWR.
            #
            # `tran_ft` doc tu chinh du lieu vung troi da cong bo, KHONG phai so
            # tu dat ra. San dung VONG TRON THAY THE thi tran la tran thay the,
            # da mang san `can_xac_nhan`.
            v_ctr = bo_ctr.vung.get(icao_pk)
            tran_ctr = v_ctr.tran_ft if v_ctr is not None else None
            if tran_ctr is None or alt <= tran_ctr:
                if icao_pk in icao_tach:
                    return _khoa_san_bay(icao_pk, "ctr", icao_tach), "", "ctr"
                return None, "cat_8nm", ""
        # Ngoai diem chuyen giao, HOAC tren tran CTR: tai cua PHAN KHU TIEP CAN.
        # Nhan vung ghi "tma" theo VAI TRUC (tiep can) chu khong theo da giac —
        # mau trong CTR nhung ngoai `cat_nm` cung roi vao nhanh nay.
        return _khoa_san_bay(icao_pk, "tma", icao_tach), "", "tma"

    pk = bo_sector.mot(lat, lon, alt) if bo_sector is not None else None

    thu_tu = (THU_TU_UU_TIEN if uu_tien == "ctr"
              else ("acc",) + tuple(v for v in THU_TU_UU_TIEN if v != "acc"))
    for vung in thu_tu:
        if vung == "ctr" and icao_ctr:
            return _khoa_san_bay(icao_ctr, "ctr", icao_tach), "", "ctr"
        if vung == "tma" and icao_tma:
            return _khoa_san_bay(icao_tma, "tma", icao_tach), "", "tma"
        if vung == "acc" and pk:
            return f"{pk[0]}-{pk[1]}", "", "acc"
    return None, "ngoai_moi_co_so", ""


def gan_co_so(vet: dict[str, list[tuple]], bo_ctr: BoGanCTR, bo_sector,
              tam_cat: dict, cat_nm: float, icao_cat: set[str],
              uu_tien: str, *, bo_tma, icao_tach: set[str] | None = None,
              tach_phan_khu_app: bool = False, goc_utc_gio: float = 0.0
              ) -> tuple[dict[str, list[dict]], dict]:
    """Gan tung mau cho DUNG MOT don vi la (san bay, phan khu tiep can hoac
    phan khu ACC).

    Tra ve ({khoa_don_vi_la: [mau dang dict]}, phu) voi `phu["tk"]` la bo dem
    de kiem bat bien "tong mau sau khi tach <= tong mau dau vao" va
    `phu["chuoi"]` la chuoi don vi theo thoi gian cua tung tau bay (dung de
    dem chuyen giao phan khu).

    `bo_tma` la keyword BAT BUOC — truyen `None` la tuyen bo tuong minh "khong
    gan TMA" (hanh vi sai truoc 26/12/2026, chi dung de do truoc/sau).

    `tach_phan_khu_app=True` thi hai cum `VVNB-APP` va `VVTS-APP` duoc TACH
    TIEP thanh phan khu TMC/ARR theo `phan_khu_app.nhan_phan_khu_ca_ngay()`.
    MAC DINH TAT: bat len la doi khoa don vi, moi bang so va moi bai test dang
    doi chieu `VVTS-APP` se lech. Bat bang co dong lenh `--tach-phan-khu-app`.
    """
    icao_tach = set(icao_tach or ())

    # Bang nhan phan khu TMC/ARR — tinh TRUOC ca ngay, vi Noi Bai khong cat
    # duoc tu mot mau: phai biet ca hanh trinh moi biet tau bay qua BISAX/
    # SUBUP chua. Xem `phan_khu_app.nhan_phan_khu_ca_ngay()`.
    nhan_pk: dict[str, list] = {}
    bao_cao_pk: dict = {}
    if tach_phan_khu_app:
        import sys as _sys
        _sys.path.insert(0, str(Path(__file__).resolve().parent))
        from phan_khu_app import ThieuARP, nap_quy_tac, nhan_phan_khu_ca_ngay
        try:
            nhan_pk, bao_cao_pk = nhan_phan_khu_ca_ngay(
                vet, nap_quy_tac(), goc_utc_gio=goc_utc_gio)
        except ThieuARP as e:
            # LUI VE KHONG TACH thay vi nga. Cat phan khu can toa do ARP tu bo
            # AIXM, ma bo do KHONG nam trong git — mot ban sao kho ma sach se
            # khong co. Nga o day thi TOAN BO phep tinh ATWI bien mat chi vi mot
            # tinh nang phu.
            #
            # Phat hien 29/12/2026 ngay khi lat mac dinh co sang BAT: hai bai
            # `test_tinh_atwi_moi_co_so.py` do voi `KeyError: 'VVTS'` tran —
            # khong noi thieu tep gi, lay o dau. Nay lui co GHI LAI: bao cao mang
            # nguyen van ly do va ben goi dat `tham_so.tach_phan_khu_app` = False
            # nen tep ket qua khai DUNG trang thai THAT, khong phai trang thai
            # duoc yeu cau.
            bao_cao_pk = {"lui_ve_khong_tach": str(e)}
            nhan_pk = {}

    mau_theo_don_vi: dict[str, list[dict]] = defaultdict(list)
    chuoi_theo_acid: dict[str, list[tuple[float, str | None]]] = {}
    tk = {"tong_mau_dau_vao": 0, "mau_da_gan": 0, "mau_cat_8nm": 0,
          "mau_ngoai_moi_co_so": 0, "mau_thieu_moc_cat": 0,
          "mau_ctr_khong_co_vi_tri": 0,
          "mau_vung_ctr": 0, "mau_vung_tma": 0, "mau_vung_acc": 0}

    for acid, ds in vet.items():
        chuoi: list[tuple[float, str | None]] = []
        truoc_alt = truoc_t = None
        for _i, (t, lat, lon, alt, gs, hdg) in enumerate(ds):
            tk["tong_mau_dau_vao"] += 1
            vs = 0.0
            if truoc_alt is not None and t > truoc_t:
                vs = (alt - truoc_alt) / (t - truoc_t) * 60.0
            truoc_alt, truoc_t = alt, t

            khoa, ly_do, vung = _khoa_don_vi(
                lat, lon, alt, bo_ctr, bo_sector, tam_cat, cat_nm, icao_cat,
                uu_tien, bo_tma=bo_tma, icao_tach=icao_tach)
            # Tinh chinh cum APP thanh phan khu TMC/ARR. CHI dung vao hai
            # cum do; moi khoa khac giu nguyen tuyet doi.
            #
            # `khoa_them` la vi tri HIEP DONG DUNG CHUNG cua Noi Bai: nguoi do
            # an theo CHINH mau nay, chi khac bo ma tac vu. Mot mau vao HAI
            # don vi la dung — hai con nguoi khac nhau, hai mau so rieng.
            khoa_them = None
            if khoa in nhan_pk:
                # Tra bang nhan CUA DUNG SAN DO. Dung mot bang chung thi mau
                # cua san nay lot sang san kia — xem ghi chu trong phan_khu_app.
                x = (nhan_pk[khoa].get(acid) or [None] * len(ds))[_i]
                if x:
                    if khoa == "VVNB-APP":
                        khoa_them = "VVNB_APP_PLC"
                    khoa = x
            chuoi.append((t, khoa))
            if khoa is None:
                if ly_do == "cat_8nm":
                    tk["mau_cat_8nm"] += 1
                elif ly_do == "phan_khu_tiep_can_thieu_moc_cat":
                    tk["mau_thieu_moc_cat"] += 1
                else:
                    tk["mau_ngoai_moi_co_so"] += 1
                continue
            tk["mau_da_gan"] += 1
            tk[f"mau_vung_{vung}"] += 1
            _m = {
                "t": round(t, 2), "callsign": acid, "lat": lat, "lon": lon,
                "altitudeFt": alt, "speedKt": gs, "headingDeg": hdg,
                "verticalSpeedFpm": round(vs, 1), "status": "active",
                "conflictStatus": "normal",
            }
            mau_theo_don_vi[khoa].append(_m)
            if khoa_them:
                mau_theo_don_vi[khoa_them].append(dict(_m))
        chuoi_theo_acid[acid] = chuoi

    phu = {"tk": tk, "chuoi": chuoi_theo_acid}
    if bao_cao_pk:
        phu["phan_khu_app"] = bao_cao_pk
    return mau_theo_don_vi, phu


#: Don vi la la KENH NHAN BAN — mau cua no la ban sao cua mau da nam o don vi
#: khac, nen KHONG duoc cong vao don vi gop.
#:
#: `VVNB_APP_PLC`: Noi Bai chi co MOT truc hiep dong dung chung cho ca hai phan
#: khu, nguoi do an theo CHINH nhung mau da gan cho TMC_EC/ARR_EC — mot mau nuoi
#: HAI con nguoi, hai mau so rieng, nen ton tai nhu mot don vi rieng la dung.
#: Nhung khi GOP ve muc san bay thi phai bo, khong thi dem hai lan.
#:
#: Do 30/12/2026 tren ngay 01/11: `VVNB_APP_PLC` = 19.689 mau = DUNG BANG tong
#: ba don vi EC (2.266 + 1.056 + 16.367). Khong bo thi khoa `VVNB` tu 40.330
#: vot len 60.019.
#:
#: Tan Son Nhat KHONG co khoa nao kieu nay: moi phan khu co PLC rieng nen hai
#: vai nam trong CUNG mot don vi (`VVTS_ARR` chua ca `-arr-ec` lan `-arr-plc`).
KHOA_LA_NHAN_BAN: frozenset[str] = frozenset({"VVNB_APP_PLC"})


def la_thuoc_gop(khoa_la: str, khoa_gop: str) -> bool:
    """Khoa don vi LA nay co duoc cong vao don vi GOP kia khong.

    PHAI nhan ca HAI dau phan cach. Don vi la thong thuong dung GACH NGANG
    (`VVTS-TWR`, `VVHN-1`) nhung phan khu tiep can tach ra dung GACH DUOI
    (`VVTS_ARR`, `VVNB_TMC_EC`). Chi khop gach ngang thi phan khu con KHONG
    duoc gop vao san — do duoc 30/12/2026 ngay khi chay lai 30 ngay: khoa `VVTS`
    tu 48.894 mau (TWR 8.536 + APP 40.358) tut con 8.536, tuc CHI CON PHAN DAI,
    va bang xep hang co so se ghi Tan Son Nhat 6,04 thay vi 14,57 — doc len
    nhu tai giam mot nua trong khi that ra chi la mat nua APP.

    Va PHAI bo kenh nhan ban (`KHOA_LA_NHAN_BAN`), neu khong thi sua xong chieu
    thieu lai sinh ra chieu thua: `VVNB` vot tu 40.330 len 60.019.
    """
    if khoa_la in KHOA_LA_NHAN_BAN:
        return False
    return khoa_la.startswith(khoa_gop + "-") or khoa_la.startswith(khoa_gop + "_")


def anh_xa_la_sang_gop(co_so_ds: list[CoSo]) -> dict[str, str]:
    """{khoa don vi la: khoa don vi gop}. Dung de quy chuoi don vi cua tung tau
    bay ve muc GOP truoc khi dem chuyen giao."""
    ra: dict[str, str] = {}
    for g in co_so_ds:
        if g.la_don_vi_la:
            continue
        for c in co_so_ds:
            if c.la_don_vi_la and la_thuoc_gop(c.khoa, g.khoa):
                ra[c.khoa] = g.khoa
    return ra


def chuyen_giao_tu_chuoi(chuoi: dict[str, list[tuple[float, str | None]]],
                         anh_xa: dict[str, str] | None = None
                         ) -> dict[str, list[float]]:
    """Chuoi don vi theo thoi gian -> {khoa: [moc t tau bay VAO don vi do]}.

    `anh_xa` (tuy chon) doi khoa don vi LA sang khoa don vi GOP TRUOC khi dem.
    Nho vay chuyen giao NOI BO cua mot don vi gop (giua hai phan khu cua cung
    mot ACC, hay giua TWR va APP cua cung mot san) KHONG bi dem thanh chuyen
    giao VAO don vi gop — chi con cac lan vao tu ben ngoai.

    VI SAO CAN: truoc 26/12/2026 ACC tong luon co 0 chuyen giao, vi
    `chuyen_giao_theo_don_vi` chi mang khoa cua don vi LA ('VVHN-1'...) con ban
    ghi ACC tong tra cuu bang khoa 'VVHN'. Hau qua: HANDOFF_COORD cua hai ACC
    tong = 0 trong khi tong cac phan khu > 2000. Sau khi tach TWR/APP thi dong
    gop `<ICAO>` dinh dung cai bay do, va con te hon: `VVDN` (18,27 %) lech han
    `VVDN-TWR` (34,13 % x 3/5 = 20,48 %) du HAI ban ghi co cung bo mau.
    """
    ra: dict[str, list[float]] = defaultdict(list)
    for ds in chuoi.values():
        truoc: str | None = None
        for t, khoa in ds:
            k = (anh_xa.get(khoa, khoa) if (anh_xa and khoa) else khoa)
            if k != truoc:
                if truoc is not None and k is not None:
                    ra[k].append(t)
                truoc = k
    return dict(ra)      # dict thuong: tra cuu nham khong duoc lang le tao khoa


def dich_som_hiep_dong(chuyen_giao: dict[str, list[float]], truoc_s: float,
                       moc_t: float, het_t: float
                       ) -> tuple[dict[str, list[float]], dict]:
    """Dich MOI su kien hiep dong SOM di `truoc_s` giay so voi moc cat ranh gioi.

    VI SAO: chuoi don vi cua tung tau bay chi cho biet thoi diem tau bay DOI
    phan khu. KSVKL hiep dong (PLC) nhac may TRUOC do — "estimate" va thoa
    thuan diem/muc chuyen giao di truoc viec bam chuyen tan so. Thoi diem thuc
    KHONG co trong du lieu quy dao, nen day la THAM SO DO DO NHAY, khong phai
    mot phep do. Mac dinh 0 = giu nguyen hanh vi cu.

    PHAI CAT HAI DAU, khong duoc de su kien tran ra ngoai [moc_t, het_t]:
    `analyze_recording_atwi` lay min/max t tu CA command_log de chia cua so
    (atwi_analyzer.py:240-241). Mot su kien o t < moc_t se keo min_t xuong va
    LECH TOAN BO luoi cua so — luc do ATWI doi vi doi luoi, khong phai vi tai
    dich cho, tuc phep do do nhay tu bac bo chinh no. Su kien bi cat duoc DEM
    va bao cao, khong am tham bo.

    Tra ve (chuyen_giao_da_dich, thong_ke).
    """
    ra: dict[str, list[float]] = {}
    roi_truoc = roi_sau = giu = 0
    roi_theo_don_vi: dict[str, int] = {}
    for k, ds in chuyen_giao.items():
        moi: list[float] = []
        rot_k = 0
        for t in ds:
            t2 = t - truoc_s
            if t2 < moc_t:
                roi_truoc += 1
                rot_k += 1
            elif t2 > het_t:
                roi_sau += 1
                rot_k += 1
            else:
                moi.append(round(t2, 2))
                giu += 1
        ra[k] = moi
        if rot_k:
            roi_theo_don_vi[k] = rot_k
    tong = roi_truoc + roi_sau + giu
    return ra, {
        "hiep_dong_truoc_s": truoc_s,
        "tong_su_kien_truoc_khi_dich": tong,
        "so_su_kien_giu_lai": giu,
        "so_su_kien_roi_ngoai_ban_ghi": roi_truoc + roi_sau,
        "so_roi_truoc_moc_dau": roi_truoc,
        "so_roi_sau_moc_cuoi": roi_sau,
        "ty_le_roi_ngoai": round((roi_truoc + roi_sau) / tong, 6) if tong else 0.0,
        "roi_theo_don_vi": dict(sorted(roi_theo_don_vi.items())),
        "pham_vi_ban_ghi_giay": [round(moc_t, 2), round(het_t, 2)],
        "ly_do_cat": ("su kien ngoai [moc_t, het_t] se keo min/max t cua "
                      "analyze_recording_atwi va LECH TOAN BO luoi cua so"),
    }


def gop_don_vi_khong_phai_la(co_so_ds: list[CoSo],
                             mau_theo_don_vi: dict[str, list[dict]]) -> None:
    """Dien mau cho cac don vi GOP (`la_don_vi_la == False`) tai cho.

    Don vi gop = ACC tong (gop tu cac phan khu) va san bay tach TWR/APP (gop tu
    `<ICAO>-TWR` + `<ICAO>-APP`, va `<ICAO>_ARR`/`<ICAO>_TMC`/... khi bat
    `--tach-phan-khu-app`). Ca hai deu la tien to cua khoa cac don vi la cua
    minh, nen mot phep gop chung la du — mien la nhan CA HAI dau phan cach, xem
    `la_thuoc_gop()`.

    KHONG dem trung: don vi gop khong duoc coi la don vi la, nen bat bien "moi
    mau thuoc toi da mot don vi la" van giu nguyen.
    """
    for c in co_so_ds:
        if c.la_don_vi_la:
            continue
        gop: list[dict] = []
        for k, v in mau_theo_don_vi.items():
            if la_thuoc_gop(k, c.khoa):
                gop.extend(v)
        if gop:
            gop.sort(key=lambda m: (m["t"], m["callsign"]))
            mau_theo_don_vi[c.khoa] = gop


# ==========================================================================
# PHAN 4 — Su kien do duoc tu vet bay (tiem can, chuyen giao, lenh proxy)
# ==========================================================================

def chuan_phan_cach(ngang_nm: float | None, doc_ft: float | None,
                    tam_nhin_s: float | None):
    """Chuan phan cach dung cho phat hien xung dot.

    Mac dinh doc THANG tu cau hinh engine qua
    `WebATM.training.separation.load_separation_standard()` — cung bo so ma
    node huan luyen va `ASAS` cua engine dung, kem lai lich (`source`) va co
    `can_xac_nhan`. Chi ghi de khi nguoi dung truyen tham so dong lenh.
    """
    from WebATM.training.separation import load_separation_standard, override

    chuan = load_separation_standard()
    if any(v is not None for v in (ngang_nm, doc_ft, tam_nhin_s)):
        chuan = override(chuan, rpz_nm=ngang_nm, hpz_ft=doc_ft,
                         lookahead_s=tam_nhin_s)
    return chuan


def su_kien_tiem_can(mau: list[dict], chuan,
                     tai_kich_hoat_s: float | None = None) -> list[dict]:
    """Dem LAN BAT DAU xung dot cua tung cap tau bay.

    TAI DUNG hinh hoc CPA cua `WebATM/training/conflict.py` (`detect`) — ban
    chuyen the nguyen van `bluesky/traffic/asas/statebased.py` cua engine —
    thay vi tu viet lai phep do khoang cach. Ly do la bai hoc da ghi trong
    chinh tep do: "doi dau tcpa thi canh bao van hien, chi la cho cap tau DANG
    ROI XA NHAU".

    VI SAO BAT BUOC PHAI CO: `atwi_analyzer.py:330-331` lay CONFLICT_CHECK va
    STCA_RESPONSE tu `conflict_log.jsonl`, KHONG tu truong `conflictStatus`
    cua mau vet bay. Chay headless chi sinh vet bay, khong sinh nhat ky xung
    dot — de `conflict_log.jsonl` rong thi hai tac vu nang nhat trong bang
    (baseEffortSec 8,0 s va 15,0 s) BIEN MAT ma con so ATWI van ra va van
    trong hop ly.

    Chi dem LAN BAT DAU (chuyen tu 'khong xung dot' sang 'xung dot'): mot cap
    bay canh nhau 10 phut la MOT su kien, khong phai 300.

    CHONG RUNG (`tai_kich_hoat_s`): du bao CPA la NGOAI SUY THANG, nen mot cap
    dang re se nhay ra/vao trang thai xung dot lien tuc. Do that tren vet bay
    that: phan khu 1 HCM cho 153 "su kien" tu chi 15 CAP tau bay trong 20 phut
    — tuc moi cap bi dem lai ~10 lan. Mot cap da duoc dem roi thi phai im lang
    du `tai_kich_hoat_s` giay moi duoc dem lai. Mac dinh lay dung
    `lookahead_s` cua chuan phan cach: hai du bao cho cung mot cap trong cung
    mot tam nhin truoc la cung MOT tinh huong, khong phai hai.
    """
    from WebATM.training.conflict import ConflictTrack, detect

    if tai_kich_hoat_s is None:
        tai_kich_hoat_s = float(chuan.lookahead_s)
    theo_t: dict[float, list[dict]] = defaultdict(list)
    for m in mau:
        theo_t[m["t"]].append(m)
    dang_xung_dot: set[tuple[str, str]] = set()
    lan_cuoi: dict[tuple[str, str], float] = {}
    ra: list[dict] = []
    for t in sorted(theo_t):
        ds = theo_t[t]
        if len(ds) < 2:
            dang_xung_dot = set()
            continue
        tracks = [ConflictTrack(callsign=m["callsign"], lat=m["lat"], lon=m["lon"],
                                altitude_ft=m["altitudeFt"], speed_kt=m["speedKt"],
                                track_deg=m["headingDeg"],
                                vertical_speed_fpm=m.get("verticalSpeedFpm", 0.0))
                  for m in ds]
        cap_t: set[tuple[str, str]] = set()
        chi_tiet: dict[tuple[str, str], object] = {}
        for p in detect(tracks, chuan):
            cap = tuple(sorted((p.first, p.second)))
            cap_t.add(cap)
            chi_tiet[cap] = p
        for cap in cap_t - dang_xung_dot:
            # `lan_cuoi` con la trang thai TRUOC moc nay (cap nhat o cuoi vong),
            # nen day dung la do dai khoang im lang cua cap do.
            truoc = lan_cuoi.get(cap)
            if truoc is not None and (t - truoc) <= tai_kich_hoat_s:
                continue          # cung mot tinh huong, chi la du bao rung
            p = chi_tiet[cap]
            ra.append({
                "t": t,
                # 'stca' trong `type` de atwi_analyzer.py:331 dem duoc
                # STCA_RESPONSE cho VI PHAM THAT SU, con du bao thi khong.
                "type": ("stca_violation" if p.is_violation else "conflict_predicted"),
                "aircraft": list(cap),
                "message": (f"{'Vi pham' if p.is_violation else 'Du bao'} phan cach "
                            f"{chuan.rpz_nm} NM / {chuan.hpz_ft:.0f} ft: "
                            f"{cap[0]} - {cap[1]} (dcpa {p.dcpa_nm} NM, "
                            f"tcpa {p.tcpa_s:.0f} s)"),
                "isViolation": p.is_violation,
                "dcpaNm": p.dcpa_nm,
                "tcpaS": round(p.tcpa_s, 1),
                "basis": "tinh tu vet bay mo phong (CPA ngoai suy thang), KHONG "
                         "phai xung dot do kiem soat vien ghi nhan",
                "source": "WebATM.training.conflict.detect",
            })
        for cap in cap_t:
            lan_cuoi[cap] = t
        dang_xung_dot = cap_t
    return ra


def lenh_suy_dien(mau: list[dict], cua_so: float, moc_t: float,
                  d_hdg: float, d_alt: float, d_gs: float,
                  chuyen_giao: list[float]) -> list[dict]:
    """Sinh `command_log.jsonl` cho ban ghi.

    HAI LOAI KHAC NHAU, ghi ro trong truong `basis`:
      - `do_duoc`: HANDOFF — tau bay THAT SU doi phan khu giua hai mau lien
        tiep. Day la quan sat, khong phai suy dien.
      - `proxy_quy_dao`: HDG/ALT/SPD — suy ra tu BIEN DOI THAT cua quy dao
        giua dau va cuoi moi cua so (cung cach `scenario/sector_kpi_hcm_s1_s5/
        sector_atwi_analyzer.py` lam). KHONG phai huan lenh da xac nhan.
    """
    ra: list[dict] = []
    for t in chuyen_giao:
        ra.append({"t": round(t, 2), "command": "HANDOFF",
                   "basis": "do_duoc", "source": "sector_change"})
    theo_acid: dict[str, list[dict]] = defaultdict(list)
    for m in mau:
        theo_acid[m["callsign"]].append(m)
    for acid, ds in theo_acid.items():
        ds.sort(key=lambda m: m["t"])
        theo_cs: dict[int, list[dict]] = defaultdict(list)
        for m in ds:
            theo_cs[int((m["t"] - moc_t) // cua_so)].append(m)
        for _idx, nhom in theo_cs.items():
            if len(nhom) < 2:
                continue
            a, b = nhom[0], nhom[-1]
            t_lenh = round(a["t"], 2)
            dh = abs((b["headingDeg"] - a["headingDeg"] + 180) % 360 - 180)
            if dh > d_hdg:
                ra.append({"t": t_lenh, "command": f"HDG {round(b['headingDeg'])}",
                           "callsign": acid, "basis": "proxy_quy_dao",
                           "source": "heading_change"})
            if abs(b["altitudeFt"] - a["altitudeFt"]) > d_alt:
                ra.append({"t": t_lenh, "command": f"ALT {round(b['altitudeFt'])}",
                           "callsign": acid, "basis": "proxy_quy_dao",
                           "source": "altitude_change"})
            if abs(b["speedKt"] - a["speedKt"]) > d_gs:
                ra.append({"t": t_lenh, "command": f"SPD {round(b['speedKt'])}",
                           "callsign": acid, "basis": "proxy_quy_dao",
                           "source": "speed_change"})
    ra.sort(key=lambda c: c["t"])
    return ra


# ==========================================================================
# PHAN 5 — Ghi ban ghi dung dinh dang san pham
# ==========================================================================

def ghi_ban_ghi(ma: str, co_so: CoSo, mau: list[dict], lenh: list[dict],
                tiem_can: list[dict], moc_t: float, het_t: float,
                ten_kich_ban: str, ghi_chu: dict) -> Path:
    """Ghi run_metadata.json + 4 tep .jsonl. `metadata["airport"]` = ma co so
    de `compliance_airport_detector.detect_airport()` chon dung bo vi tri truc.

    event_log.jsonl chua DUNG HAI moc thoi gian [moc_t, het_t] cua TOAN BO vet
    bay dau vao. Ly do: `analyze_recording_atwi` lay min/max t tu ca
    track+event+command+conflict de chia cua so. Khong co hai moc nay thi moi
    co so se co luoi cua so LECH NHAU (co so it tau bay bat dau muon hon) va
    khong dat canh nhau de so sanh duoc. Su kien khong dong gop vao bat ky
    task count nao — xem atwi_analyzer.py:238-241.
    """
    tm = Path(THU_MUC_BAN_GHI) / ma
    tm.mkdir(parents=True, exist_ok=True)
    now = datetime.now(UTC).isoformat().replace("+00:00", "Z")
    metadata = {
        "recordingId": ma,
        "runId": f"run_{ma.split('_', 1)[1]}",
        "studyId": None,
        "scenarioId": None,
        "scenarioName": ten_kich_ban,
        "scenarioFileName": None,
        "scenarioBaseName": None,
        "icCommand": None,
        "route": "/simulations/offline",
        "status": "stopped",
        "startedAt": now,
        "stoppedAt": now,
        "savedAt": now,
        "softwareVersion": "dev",
        "watermark": "Decision-support / Non-operational",
        "limitations": [
            "Fast-time simulation recording for decision-support only.",
            "Not an operational ATC tool.",
            "Not for individual controller performance assessment.",
            "Not a safety approval or automatic Means of Compliance.",
        ],
        "postRunAnalyticsStatus": "not_started",
        # --- truong quyet dinh viec chon bo vi tri truc ---
        "airport": co_so.icao_truc,
        # --- ngu canh 0-3: KHONG co du lieu thoi tiet/quan su/mat san/suy giam
        #     trong vet bay, nen de nguyen 0 (xem MUC_DO_BOI_CANH_0) ---
        "contextLevels": {"weather": 0, "military": 0, "airport": 0,
                          "degraded": 0, "coordination": 0},
        "coSoFTS": {
            "khoa": co_so.khoa, "loai": co_so.loai, "soKSVKL": co_so.so_ksvkl,
            "viTri": co_so.vi_tri, "phanKhu": co_so.phan_khu,
            "sinhBoi": SINH_BOI,
            **ghi_chu,
        },
    }
    (tm / "run_metadata.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")

    with open(tm / "replay_track.jsonl", "w", encoding="utf-8") as f:
        for m in mau:
            f.write(json.dumps({k: m[k] for k in TRUONG_MAU if k in m},
                               ensure_ascii=False) + "\n")
    with open(tm / "event_log.jsonl", "w", encoding="utf-8") as f:
        for t, nhan in ((moc_t, "run_start"), (het_t, "run_end")):
            f.write(json.dumps({"t": round(t, 2), "type": "analysis_window_anchor",
                                "message": nhan,
                                "data": {}}, ensure_ascii=False) + "\n")
    with open(tm / "command_log.jsonl", "w", encoding="utf-8") as f:
        for c in lenh:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    with open(tm / "conflict_log.jsonl", "w", encoding="utf-8") as f:
        for c in tiem_can:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    return tm


# ==========================================================================
# PHAN 6 — Mau so theo so KSVKL that cua co so
# ==========================================================================

#: Tran kep CU cua ham san pham. Da BO ngay 26/12/2026 (xem ghi chu dai trong
#: `atwi_analyzer.py` cho tinh `atwi_percent`): ATWI doc theo nghia nhu cau /
#: nang luc thi khong co tran, va phan vuot 100 % chinh la thieu hut nhan luc
#: do duoc. Phep kep cu lam mot phan khu 151 % va mot phan khu 206 % hien ra y
#: het nhau.
#:
#: Dat `None` de khong kep. Giu lai hang so (thay vi xoa) de cac cot
#: `ATWI_*_chua_kep` van con y nghia lich su va de doi chung duoc voi so lieu
#: cac ban bao cao truoc. Khi `None`, `da_kep == chua_kep`.
TRAN_KEP = None


def atwi_theo_so_ksvkl(tai_giay: float, thoi_luong_giay: float, so_ksvkl: int,
                       giay_kha_dung_moi_gio: float) -> tuple[float, float]:
    """Thay SO NGUOI trong mau so. Tu so `tai_giay` la cua ham san pham.

    Day KHONG phai cong thuc ATWI chep lai — `atwi_analyzer.py:433` lam dung
    phep nay cho tung vi tri truc:
        p_capacity = (dur/3600) * p["atcoCount"] * avail_sec_per_hour
    Khi so_ksvkl == 1 va model.atcoOnPosition == 1 thi ket qua TRUNG KHIT voi
    `atwiPercent` cua ham san pham trong pham vi 0,011 diem phan tram —
    tests/test_tinh_atwi_moi_co_so.py khoa. (Khong khit tuyet doi vi ham san
    pham tinh phan tram tu tai CHUA lam tron nhung CONG BO tai da lam tron 2
    chu so: atwi_analyzer.py:415 so voi :452.)

    Tra ve (da_kep, chua_kep).
    """
    cap = (thoi_luong_giay / 3600.0) * max(1, so_ksvkl) * giay_kha_dung_moi_gio
    if cap <= 0:
        return 0.0, 0.0
    tho = max(0.0, tai_giay / cap * 100.0)
    kep = tho if TRAN_KEP is None else min(TRAN_KEP, tho)
    return round(kep, 2), round(tho, 2)


def phan_vi(ds: list[float], q: float) -> float:
    """Phan vi tuyen tinh (giong numpy.percentile, phuong phap 'linear')."""
    if not ds:
        return 0.0
    s = sorted(ds)
    if len(s) == 1:
        return round(s[0], 2)
    k = (len(s) - 1) * q
    lo, hi = math.floor(k), math.ceil(k)
    if lo == hi:
        return round(s[int(k)], 2)
    return round(s[lo] + (s[hi] - s[lo]) * (k - lo), 2)


# ==========================================================================
# PHAN 7 — Chay
# ==========================================================================

SINH_BOI = "FTS Server/tools/tinh_atwi_moi_co_so.py"


def don_ban_ghi_cu(giu: str | None = None) -> list[str]:
    """Xoa cac ban ghi do CHINH tep nay sinh ra o lan chay truoc.

    Chi dong vao thu muc co `run_metadata.json -> coSoFTS.sinhBoi == SINH_BOI`
    — ban ghi mo phong that cua nguoi dung KHONG mang truong nay nen khong bao
    gio bi dung toi. Khong co buoc nay thi moi lan chay lai lai de them ~44 MB
    ban ghi trung lap vao `FTS Server/simulation_results/`.

    CHAY SONG SONG: ham nay xoa ban ghi cua MOI lan chay khac, ke ca lan chay
    DANG DIEN RA o tien trinh khac (dau thoi gian khac nen khong lot qua `giu`).
    Vi vay nhieu tien trinh chay cung luc BAT BUOC dung `--giu-ban-ghi-cu`.
    Ngoai dau thoi gian, ban ghi cua CHINH tien trinh nay cung duoc giu lai
    (hau to PID) de mot lan chay khong bao gio tu xoa ban ghi cua minh.
    """
    da_xoa = []
    goc = Path(THU_MUC_BAN_GHI)
    if not goc.exists():
        return da_xoa
    for tm in sorted(goc.iterdir()):
        if not tm.is_dir() or (giu and tm.name.startswith(f"recording_{giu}")):
            continue
        if tm.name.endswith(TOKEN_TIEN_TRINH):
            continue
        tep = tm / "run_metadata.json"
        if not tep.exists():
            continue
        try:
            md = json.loads(tep.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if (md.get("coSoFTS") or {}).get("sinhBoi") != SINH_BOI:
            continue
        shutil.rmtree(tm, ignore_errors=True)
        da_xoa.append(tm.name)
    return da_xoa


def _mot_co_so(c: CoSo, mau: list[dict], moc_t: float, het_t: float,
               dau_thoi_gian: str, hau_to: str, args, model: dict,
               chuyen_giao: list[float], ham_phan_tich, chuan) -> dict:
    """Ghi ban ghi cho mot co so roi GOI HAM SAN PHAM. Tra ve dict ket qua
    (hoac {'error': ...})."""
    ma = ma_ban_ghi(c.khoa + hau_to, dau_thoi_gian)
    tiem_can = ([] if args.khong_phat_hien_tiem_can else
                su_kien_tiem_can(mau, chuan, args.tai_kich_hoat_s))
    lenh = ([] if args.khong_suy_dien_lenh else
            lenh_suy_dien(mau, args.cua_so, moc_t, args.nguong_doi_huong_deg,
                          args.nguong_doi_cao_ft, args.nguong_doi_toc_kt,
                          chuyen_giao))
    ghi_ban_ghi(ma, c, mau, lenh, tiem_can, moc_t, het_t,
                f"ATWI {c.khoa}{hau_to} tu {Path(args.track).name}",
                {"tepVetBay": args.track, "nguonCTR": args.nguon_ctr,
                 "lenhSuyDien": not args.khong_suy_dien_lenh,
                 "phatHienTiemCan": not args.khong_phat_hien_tiem_can,
                 # Gia dinh thoi diem hiep dong da dung de sinh ban ghi NAY.
                 # Thieu truong nay thi hai lan chay do nhay de ra hai bo ban
                 # ghi khong phan biet duoc, va bang ty trong PLC co the lay
                 # nham ban ghi cua gia dinh khac.
                 "hiepDongTruocS": args.hiep_dong_truoc_s,
                 "hauTo": hau_to})
    kq = ham_phan_tich(ma, model["id"], window_duration_sec=args.cua_so)
    if "error" in kq:
        return {"error": kq["error"]}
    if args.xoa_ban_ghi:
        shutil.rmtree(Path(THU_MUC_BAN_GHI) / ma, ignore_errors=True)
    return {"co_so": c, "ma_ban_ghi": ma, "kq": kq, "mau": mau,
            "tiem_can": tiem_can, "lenh": lenh}


def _thoi_diem_goc(tham_so: str | None, ten_tep: str) -> tuple[datetime | None, str]:
    if tham_so:
        s = tham_so.replace("Z", "+00:00")
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=UTC)
        return dt.astimezone(UTC), "tham_so_dong_lenh"
    m = re.search(r"(\d{8})[_-](\d{4})", Path(ten_tep).name)
    if m:
        dt = datetime.strptime(m.group(1) + m.group(2), "%Y%m%d%H%M")
        return dt.replace(tzinfo=UTC), f"suy tu ten tep ({m.group(0)})"
    return None, "khong xac dinh duoc"


def chay(args) -> dict:
    dat_goc()
    from WebATM.server.atwi_analyzer import analyze_recording_atwi
    from WebATM.server.atwi_api import get_atwi_band, read_models, read_positions

    canh_bao: list[str] = []
    if os.environ.get("FORCE_WINDOWS"):
        canh_bao.append(
            f"FORCE_WINDOWS={os.environ['FORCE_WINDOWS']} dang dat trong moi "
            f"truong — ham san pham se ep so cua so, bo qua --cua-so. Da go bo.")
        os.environ.pop("FORCE_WINDOWS")

    # --- mo hinh ATWI (san pham) ---
    models = read_models()
    if not models:
        raise SystemExit("Khong co mo hinh ATWI nao trong FTS Server/data/atwi_models.json")
    model = (next((m for m in models if m["id"] == args.model), None)
             if args.model else models[0])
    if model is None:
        raise SystemExit(f"Khong tim thay mo hinh '{args.model}'. Co: "
                         f"{[m['id'] for m in models]}")
    giay_kha_dung = float(model.get("availableSecondsPerAtcoPerHour", 3600))
    nguong_model = model.get("thresholds", {})
    if not model.get("metadata", {}).get("approvedForKpi"):
        canh_bao.append(
            f"Mo hinh '{model['id']}' CHUA duoc duyet dung cho KPI "
            f"(approvedForKpi={model.get('metadata', {}).get('approvedForKpi')}, "
            f"status={model.get('metadata', {}).get('status')}). Con so chi dung "
            f"de ho tro quyet dinh.")

    # --- hinh hoc ---
    from gan_sector import BoGanSector  # noqa: E402
    # `--bo-vung-troi 20261221` doi CA phan khu ACC lan CTR/TMA sang bo KMZ
    # chinh thuc 21/12/2026. Hai tep CU GIU NGUYEN tren dia nen chay lai voi
    # `--bo-vung-troi cu` cho lai dung so cu — do la cach do truoc/sau.
    tep_sector = (TEP_SECTOR_20261221 if args.bo_vung_troi == "20261221" else None)
    tep_ctr_tma = (TEP_CTR_20261221 if args.bo_vung_troi == "20261221" else None)
    bo_sector = BoGanSector(tep_sector) if tep_sector else BoGanSector()
    san_thay_the = tuple(s.strip().upper()
                         for s in (args.san_thay_the or "").split(",")
                         if s.strip()) or SAN_THAY_THE
    bo_ctr = BoGanCTR(tep=tep_ctr_tma, nguon=args.nguon_ctr,
                      ban_kinh_thay_the_nm=args.ban_kinh_thay_the_nm,
                      san_thay_the=san_thay_the,
                      tran_thay_the_ft=args.tran_thay_the_ft)
    thay_the_dang_dung = sorted(
        icao for icao, v in bo_ctr.vung.items() if "VONG TRON THAY THE" in v.nguon)
    if thay_the_dang_dung:
        canh_bao.append(
            f"{len(thay_the_dang_dung)} san dung VONG TRON THAY THE "
            f"{args.ban_kinh_thay_the_nm:g} NM thay cho da giac CTR that "
            f"({', '.join(thay_the_dang_dung)}), tran "
            f"{bo_ctr.tran_thay_the_ft:.0f} ft. can_xac_nhan=true — xep hang tai "
            f"cua cac san nay PHU THUOC vao ban kinh, xem "
            f"atwi_do_nhay_ban_kinh_ctr.csv.")
    # Canh bao "dang tach" KHONG dat o day duoc: luc nay moi biet co duoc YEU
    # CAU, chua biet co tach duoc that khong (thieu ARP thi lui ve khong tach).
    # Dat som thi hai canh bao da nhau — mot noi "cam cong phan khu con", mot noi
    # "da lui ve khong tach" — va ai chi doc cai dau se bi dan sai. Dat SAU khi
    # biet ket qua that, ngay duoi cho xu `lui_ve_khong_tach`.
    nguong_chc = nap_nguong_chc()

    # --- chuan phan cach cho phat hien xung dot ---
    chuan = chuan_phan_cach(args.nguong_ngang_nm, args.nguong_doc_ft,
                            args.tam_nhin_truoc_s)
    if not args.khong_phat_hien_tiem_can:
        canh_bao.append(
            f"Xung dot duoc TINH TU VET BAY bang hinh hoc CPA cua "
            f"WebATM/training/conflict.py (ban chuyen the statebased.py cua "
            f"engine), KHONG phai xung dot do kiem soat vien ghi nhan. Chuan "
            f"phan cach: {chuan.rpz_nm} NM / {chuan.hpz_ft:.0f} ft / tam nhin "
            f"{chuan.lookahead_s:.0f} s, nguon '{chuan.source}', "
            f"can_xac_nhan={chuan.can_xac_nhan}. Bo buoc nay thi "
            f"CONFLICT_CHECK va STCA_RESPONSE (hai tac vu nang nhat: 8,0 s va "
            f"15,0 s) deu bang 0 ma con so ATWI van ra.")
    else:
        canh_bao.append(
            "--khong-phat-hien-tiem-can dang bat: conflict_log.jsonl rong nen "
            "CONFLICT_CHECK = STCA_RESPONSE = 0. ATWI se THAP HON thuc te mot "
            "cach he thong vi day la hai tac vu nang nhat trong bang tac vu.")

    vi_tri = read_positions()
    co_so_ds = danh_muc_co_so(vi_tri, bo_sector.phan_khu,
                             getattr(args, "tach_phan_khu_app", False))
    icao_tach = {c.icao_truc for c in co_so_ds if c.loai == "san_bay_app"}

    # --- vung tiep can (TMA) ---
    dich_vu_app = tuple(s.strip().upper()
                        for s in (args.dich_vu_app or "TMA").split(",") if s.strip())
    # `icao_co_app` phai doc TU VI TRI TRUC, khong duoc suy tu `loai ==
    # "san_bay_app"`: loai do chi sinh ra khi san bay co CA vi tri APP lan vi
    # tri khac (TWR/GCU). Cat Bi / Van Don CHI co vi tri APP nen khong bao gio
    # duoc tach, do do truoc 26/12/2026 chung khong bao gio nam trong tap nay
    # va vung tiep can cua chung khong bao gio gan duoc — chinh la loi lam mat
    # VVCI va VVVD khoi ket qua.
    icao_co_app = {p["icao"].upper() for p in vi_tri
                   if p.get("icao") and la_vi_tri_app(p)}
    bo_tma = BoGanTMA(icao_co_app=icao_co_app,
                      arp=bo_ctr.arp, dich_vu=dich_vu_app,
                      tep=(tep_ctr_tma or TEP_CTR_CHINH),
                      phan_khu_chung={p["icao"].upper(): p["phanKhuChung"]
                                      for p in vi_tri
                                      if p.get("icao") and p.get("phanKhuChung")})
    if args.khong_gan_tma:
        canh_bao.append(
            "--khong-gan-tma dang bat: TAI DUNG hanh vi SAI truoc 26/12/2026 "
            "(khong gan vung TMA cho ai ca). Con so ra se tinh THIEU cho cac vi "
            "tri APP va tinh THUA cho cac phan khu ACC. Chi dung de do chenh "
            "lech truoc/sau, TUYET DOI khong dung de bao cao.")
        bo_tma_dung = None
    else:
        bo_tma_dung = bo_tma
    san_khong_tma = sorted(icao_co_app - set(bo_tma.vung))
    if san_khong_tma:
        canh_bao.append(
            f"{len(san_khong_tma)} san co vi tri APP nhung KHONG co da giac vung "
            f"tiep can nao gan duoc trong nguon ({', '.join(san_khong_tma)}) — "
            f"don vi <ICAO>-APP cua cac san nay khong nhan duoc mau nao. KHONG "
            f"dung vong tron thay the cho TMA: khac voi CTR, khong co ban kinh "
            f"nao duoc nguoi dung chot cho vung tiep can.")
    if bo_tma.bo_qua:
        canh_bao.append(
            f"{len(bo_tma.bo_qua)} da giac vung tiep can bi BO QUA vi khong gan "
            f"duoc 1-1 ve mot co so: "
            + "; ".join(f"{x['ten']} ({x['ly_do']})" for x in bo_tma.bo_qua))
    for icao, v in sorted(bo_tma.vung.items()):
        if v.can_xac_nhan:
            canh_bao.append(
                f"{icao}: dai do cao cua '{v.ten}' can_xac_nhan=true — {v.ly_do}. "
                f"Dang dung san {v.san_ft} ft / tran {v.tran_ft} ft.")
        if len(v.arp_ben_trong) > 1 and len(v.thanh_vien) <= 1:
            canh_bao.append(
                f"{icao}: da giac '{v.ten}' phu {len(v.arp_ben_trong)} san bay "
                f"({', '.join(v.arp_ben_trong)}) nhung chi {icao} co vi tri APP "
                f"trong atwi_positions.json — TOAN BO tai trong da giac nay duoc "
                f"tinh cho {icao}-APP, ke ca luu luong cua "
                f"{', '.join(x for x in v.arp_ben_trong if x != icao)}.")
    for pkc, tv in sorted(bo_tma.vung_dung_chung.items()):
        ks = {k: sum(int(p.get("atcoCount", 1)) for p in vi_tri
                     if (p.get("icao") or "").upper() == k) for k in tv}
        canh_bao.append(
            f"VUNG TIEP CAN DUNG CHUNG '{pkc}': da giac "
            f"'{bo_tma.vung[tv[0]].ten}' duoc gan cho ca {len(tv)} san "
            f"({', '.join(tv)}) vi ca {len(tv)} deu khai bao "
            f"phanKhuChung='{pkc}'. Mau trong da giac chia ve ARP GAN NHAT nen "
            f"moi mau van chi thuoc MOT don vi. CANH BAO can_xac_nhan: day la "
            f"MOT phan khu truc, nhung atwi_positions.json khai bao bien che "
            f"RIENG cho tung san ({', '.join(f'{k}={v} KSVKL' for k, v in ks.items())}) "
            f"= tong {sum(ks.values())} KSVKL. Neu phan khu nay thuc te chi co "
            f"EC + PLC = 2 KSVKL cho CA {len(tv)} san thi mau so dang LON GAP "
            f"{sum(ks.values()) / 2:g} LAN va ATWI cua "
            f"{', '.join(tv)} dang bi tinh THAP di tuong ung — CAN NGUOI DUNG "
            f"XAC NHAN bien che thuc te cua phan khu '{pkc}'.")

    icao_cat = {p["icao"].upper() for p in vi_tri
                if p.get("nhom") == "phan_khu_tiep_can"}
    if args.phan_khu_tiep_can is not None:
        icao_cat = {s.strip().upper() for s in args.phan_khu_tiep_can.split(",")
                    if s.strip()}
    tam_cat, nguon_tam_cat = tam_cat_8nm(icao_cat, nguong_chc, bo_ctr.arp)
    lui_ve_arp = sorted(k for k, v in nguon_tam_cat.items() if v.startswith("DIEM"))
    if lui_ve_arp:
        # Diem chuyen giao chia doi khong gian, nen phai noi RO phan nao ve APP
        # va phan nao ve TWR — khong duoc noi "vung con do duoc" nhu truoc
        # (cach noi do la di san cua loi ap cat cung chieu, da sua 27/12/2026).
        chi_tiet = []
        for k in lui_ve_arp:
            co_tma = k in bo_tma.vung
            ngoai = (f"vung tiep can '{bo_tma.vung[k].ten}'" if co_tma
                     else f"phan CTR ngoai {args.cat_nm:g} NM")
            if k in icao_tach:
                chi_tiet.append(
                    f"{k}: ngoai {args.cat_nm:g} NM -> {k}-APP ({ngoai} tru hinh "
                    f"tron {args.cat_nm:g} NM); trong {args.cat_nm:g} NM -> {k}-TWR")
            else:
                chi_tiet.append(
                    f"{k}: ngoai {args.cat_nm:g} NM -> {k} ({ngoai} tru hinh tron "
                    f"{args.cat_nm:g} NM); trong {args.cat_nm:g} NM bi LOAI vi {k} "
                    f"khong co vi tri truc TWR trong atwi_positions.json")
        canh_bao.append(
            f"Diem chuyen giao {args.cat_nm:g} NM cua {', '.join(lui_ve_arp)} lay moc "
            f"tu DIEM QUY CHIEU SAN BAY chu khong phai them duong CHC — khong co tep "
            f"{THU_MUC_CHC}/<ICAO>.json da xac thuc cho cac san nay. Sai lech toi "
            f"da ~1 NM. Phan chia hai ben diem chuyen giao: " + "; ".join(chi_tiet) + ".")

    # --- vet bay ---
    vet = nap_vet_bay(args.track)
    if not vet:
        raise SystemExit(f"{args.track}: khong co tau bay nao")
    moc_t = min(m[0] for ds in vet.values() for m in ds)
    het_t = max(m[0] for ds in vet.values() for m in ds)
    goc_utc, nguon_goc = _thoi_diem_goc(args.thoi_diem_goc, args.track)
    if goc_utc is None:
        canh_bao.append(
            "Khong xac dinh duoc thoi diem goc UTC (khong co --thoi-diem-goc va "
            "ten tep khong chua YYYYMMDD_HHMM). Cot gio se ghi giay tuong doi.")

    mau_theo_don_vi, phu = gan_co_so(vet, bo_ctr, bo_sector, tam_cat,
                                     args.cat_nm, icao_cat, args.uu_tien,
                                     bo_tma=bo_tma_dung,
                                     icao_tach=icao_tach,
                                     tach_phan_khu_app=getattr(args, "tach_phan_khu_app", False))
    tk = phu["tk"]
    chuoi = phu["chuoi"]

    # Neu `gan_co_so()` da LUI VE KHONG TACH vi thieu ARP thi sua lai chinh co
    # tren `args` — `tham_so` duoc dung tu do, nen tep ket qua phai khai dung
    # trang thai THAT chu khong phai trang thai duoc yeu cau.
    _lui = (phu.get("phan_khu_app") or {}).get("lui_ve_khong_tach")
    if _lui:
        args.tach_phan_khu_app = False
        canh_bao.append(
            f"YEU CAU tach phan khu APP nhung DA LUI VE KHONG TACH: {_lui} "
            f"=> khoa don vi van la `VVTS-APP`/`VVNB-APP`, va `app-arr` voi "
            f"`app-tmc` se ra SO Y HET NHAU. `tham_so.tach_phan_khu_app` da duoc "
            f"dat False cho dung trang thai that.")
    elif args.tach_phan_khu_app:
        canh_bao.append(
            "Tach phan khu APP DANG AP DUNG: `VVTS-APP`/`VVNB-APP` bi thay bang "
            "cac don vi con (`VVTS_ARR`, `VVTS_TMC`, ...), moi don vi mot tap "
            "mau rieng — nho do `app-arr` va `app-tmc` KHONG con ra so y het "
            "nhau. CAM CONG tai cac don vi con lai de ra 'tong APP': mot tau bay "
            "dang duoc ban giao TMC->ARR nam o CA HAI phan khu trong cung mot "
            "cua so va duoc tinh o ca hai (dung, vi ca hai KSVKL deu nhin no). "
            "Do 29/12/2026: so mau duoc BAO TOAN (22.572 + 29.787 = 52.359) "
            "nhung so (tau bay x cua so) tang 1,42 lan va tong tai tang 1,26 "
            "lan. Day KHONG phai loi — xem hanh_vi_ham_san_pham_can_biet.")

    # CTR co da giac nhung khong co vi tri truc -> khong tinh duoc ATWI
    khoa_co_so = {c.khoa for c in co_so_ds}
    for khoa in sorted(set(mau_theo_don_vi) - khoa_co_so):
        tk["mau_ctr_khong_co_vi_tri"] += len(mau_theo_don_vi[khoa])
        canh_bao.append(f"{khoa}: co da giac CTR va co mau bay nhung KHONG co vi "
                        f"tri truc trong atwi_positions.json -> khong co mau so, "
                        f"bo qua ({len(mau_theo_don_vi[khoa])} mau).")

    # --- diem dau/cuoi cua tung tau bay (cat canh / ha canh) ---
    cat_ha: dict[str, list[tuple[str, float]]] = defaultdict(list)   # icao -> [(loai,t)]
    phan_loai_tau: dict[str, dict] = {}
    for acid, ds in vet.items():
        dau, cuoi = ds[0], ds[-1]
        ctr_dau = bo_ctr.tim(dau[1], dau[2], dau[3])
        ctr_cuoi = bo_ctr.tim(cuoi[1], cuoi[2], cuoi[3])
        if ctr_dau:
            cat_ha[ctr_dau].append(("cat", dau[0]))
        if ctr_cuoi:
            cat_ha[ctr_cuoi].append(("ha", cuoi[0]))
        phan_loai_tau[acid] = {"ctr_dau": ctr_dau, "ctr_cuoi": ctr_cuoi,
                               "cat_ha": bool(ctr_dau or ctr_cuoi)}

    # --- chuyen giao phan khu (do duoc) ---
    icao_acc = {c.icao_truc for c in co_so_ds if c.loai == "acc"}
    anh_xa_gop = anh_xa_la_sang_gop(co_so_ds)
    chuyen_giao_theo_don_vi = chuyen_giao_tu_chuoi(chuoi)
    # Don vi GOP dem o muc gop: chuyen giao noi bo khong tinh la vao don vi gop
    chuyen_giao_theo_don_vi.update(
        {k: v for k, v in chuyen_giao_tu_chuoi(chuoi, anh_xa_gop).items()
         if k in set(anh_xa_gop.values())})
    #: So lan chuyen giao DO DUOC — giu truoc khi dich de bao cao duoc ca hai
    #: con so (truoc/sau khi dich) trong atwi_chi_so_thanh_phan.json.
    chuyen_giao_goc = {k: list(v) for k, v in chuyen_giao_theo_don_vi.items()}
    chuyen_giao_theo_don_vi, tk_hiep_dong = dich_som_hiep_dong(
        chuyen_giao_theo_don_vi, args.hiep_dong_truoc_s, moc_t, het_t)
    if tk_hiep_dong["so_su_kien_roi_ngoai_ban_ghi"]:
        canh_bao.append(
            f"--hiep-dong-truoc-s {args.hiep_dong_truoc_s:g}: "
            f"{tk_hiep_dong['so_su_kien_roi_ngoai_ban_ghi']}/"
            f"{tk_hiep_dong['tong_su_kien_truoc_khi_dich']} su kien hiep dong "
            f"({tk_hiep_dong['ty_le_roi_ngoai'] * 100:.3f} %) bi DICH RA NGOAI "
            f"pham vi ban ghi va da bi cat — xem muc do_nhay_hiep_dong trong "
            f"atwi_chi_so_thanh_phan.json.")

    chuyen_giao_acc: dict[str, int] = defaultdict(int)
    for _acid, ds in chuoi.items():
        truoc = None
        for _t, khoa in ds:
            if khoa != truoc:
                if truoc is not None and khoa is not None:
                    # Chi dem chuyen giao GIUA HAI PHAN KHU CUA CUNG MOT ACC.
                    # Phai kiem tien to co phai ma ACC that khong: tu khi san
                    # bay duoc tach TWR/APP thi 'VVTS-TWR' -> 'VVTS-APP' cung
                    # co dang '<tien to>-<hau to>' va se bi dem nham.
                    acc_m, acc_t = khoa.split("-")[0], str(truoc).split("-")[0]
                    if ("-" in khoa and "-" in str(truoc)
                            and acc_m == acc_t and acc_m in icao_acc):
                        chuyen_giao_acc[acc_m] += 1
                truoc = khoa

    # --- gop mau cho cac don vi KHONG PHAI don vi la ---
    # (ACC tong gop tu cac phan khu; san bay tach TWR/APP gop tu hai nhanh)
    gop_don_vi_khong_phai_la(co_so_ds, mau_theo_don_vi)

    # --- chay tung co so ---
    dau_thoi_gian = datetime.now().strftime("%Y%m%d_%H%M%S")
    if not args.giu_ban_ghi_cu:
        cu = don_ban_ghi_cu(giu=dau_thoi_gian)
        if cu:
            canh_bao.append(f"Da xoa {len(cu)} ban ghi do chinh cong cu nay sinh "
                            f"o lan chay truoc (giu --giu-ban-ghi-cu de khong xoa).")
    ket_qua: dict[str, dict] = {}
    khong_tinh_duoc: list[dict] = []
    chi = ({s.strip().upper() for s in args.chi.split(",")} if args.chi else None)

    for c in co_so_ds:
        if chi and c.khoa.upper() not in chi:
            continue
        mau = mau_theo_don_vi.get(c.khoa) or []
        if not mau:
            # "Khong co mau" la KET LUAN, khong phai LY DO. Phai noi duoc vi
            # sao: khong co ranh gioi, hay co ranh gioi ma khong tau bay nao
            # roi vao trong dai do cao cua no. Hai truong hop doi hoi hai
            # hanh dong hoan toan khac nhau cua don vi khai thac.
            from shapely.geometry import Point as _Point
            v0 = bo_ctr.vung.get(c.icao_truc)
            if (c.loai in ("san_bay", "san_bay_twr")
                    and c.icao_truc not in bo_ctr.vung):
                ly_do = "khong co da giac CTR trong nguon da chon"
            elif v0 is not None:
                n_tau = sum(1 for acid, ds in vet.items()
                            if any(v0.hinh.contains(_Point(m[2], m[1]))
                                   for m in ds))
                ly_do = (
                    f"co da giac CTR '{v0.ten}' (tran "
                    f"{v0.tran_ft:.0f} ft" if v0.tran_ft is not None else
                    f"co da giac CTR '{v0.ten}' (khong gioi han tran")
                ly_do += (
                    f", nguon: {v0.nguon}) nhung KHONG mau nao vua nam trong da "
                    f"giac vua nam duoi tran: {n_tau} tau bay co bay qua pham vi "
                    f"ngang cua da giac nay, tat ca deu o TREN tran. Hai kha "
                    f"nang: (a) khong co chuyen bay nao di/den san nay trong "
                    f"kich ban, chi co bay qua; (b) tran trong nguon thap hon "
                    f"thuc te. Kiem bang danh sach chuyen bay cua kich ban "
                    f"truoc khi ket luan.")
            else:
                ly_do = "khong co mau bay nao roi vao co so nay trong vet bay dau vao"
            if c.loai == "san_bay_app":
                v_tma = bo_tma.vung.get(c.icao_truc)
                if v_tma is None:
                    ly_do = (f"KHONG co da giac vung tiep can nao gan duoc cho "
                             f"{c.icao_truc} trong nguon (dich vu da chon: "
                             f"{','.join(dich_vu_app)}) — khong co ranh gioi thi "
                             f"khong co mau; KHONG dung vong tron thay the cho TMA")
                else:
                    ly_do = (f"co da giac '{v_tma.ten}' (san {v_tma.san_ft} ft, tran "
                             f"{v_tma.tran_ft} ft) nhung khong mau nao roi vao phan "
                             f"NGOAI CTR cua no — CTR uu tien hon TMA (xem "
                             f"THU_TU_UU_TIEN)")
            if c.loai in ("san_bay", "san_bay_twr") and c.icao_truc in icao_cat:
                if c.icao_truc not in tam_cat:
                    ly_do = (f"la trung tam tiep can tai san nhung khong co ca them "
                             f"duong CHC da xac thuc lan ARP de lay moc chuyen giao "
                             f"{args.cat_nm:g} NM")
                elif c.loai == "san_bay_twr":
                    ly_do = (f"khong co mau nao roi vao TRONG {args.cat_nm:g} NM cach "
                             f"moc chuyen giao — do la phan khong gian cua dai kiem "
                             f"soat tai san; phan ngoai {args.cat_nm:g} NM thuoc "
                             f"{c.icao_truc}-APP")
                else:
                    ly_do = (f"la trung tam tiep can tai san khong tach TWR/APP: phan "
                             f"trong {args.cat_nm:g} NM bi loai (khong co vi tri truc "
                             f"TWR trong atwi_positions.json) va khong co mau nao "
                             f"ngoai {args.cat_nm:g} NM")
            khong_tinh_duoc.append({"don_vi": c.khoa, "loai": c.loai,
                                    "so_KSVKL": c.so_ksvkl, "ly_do": ly_do})
            continue

        g = _mot_co_so(c, mau, moc_t, het_t, dau_thoi_gian, "", args, model,
                       chuyen_giao_theo_don_vi.get(c.khoa, []),
                       analyze_recording_atwi, chuan)
        if "error" in g:
            khong_tinh_duoc.append({"don_vi": c.khoa, "loai": c.loai,
                                    "so_KSVKL": c.so_ksvkl,
                                    "ly_do": f"ham san pham bao loi: {g['error']}"})
            continue
        ket_qua[c.khoa] = g

    # ======================================================================
    # Phep do do nhay ban kinh CTR — CHI cho cac san dung vong tron thay the
    # ======================================================================
    do_nhay: dict[str, dict] = {}
    #: Khoa DON VI (khong phai ICAO) dang dung vong tron CTR thay the.
    khoa_thay_the = sorted(c.khoa for c in co_so_ds
                           if c.icao_truc in thay_the_dang_dung
                           and c.loai in ("san_bay", "san_bay_twr"))
    if thay_the_dang_dung and args.ban_kinh_do_nhay and args.ban_kinh_do_nhay > 0:
        bo_ctr2 = BoGanCTR(tep=tep_ctr_tma, nguon=args.nguon_ctr,
                           ban_kinh_thay_the_nm=args.ban_kinh_do_nhay,
                           san_thay_the=san_thay_the,
                           tran_thay_the_ft=args.tran_thay_the_ft)
        mau2, phu2 = gan_co_so(vet, bo_ctr2, bo_sector, tam_cat,
                               args.cat_nm, icao_cat, args.uu_tien,
                               bo_tma=bo_tma_dung, icao_tach=icao_tach)
        gop_don_vi_khong_phai_la(co_so_ds, mau2)
        cg2 = chuyen_giao_tu_chuoi(phu2["chuoi"])
        cg2.update({k: v for k, v
                    in chuyen_giao_tu_chuoi(phu2["chuoi"], anh_xa_gop).items()
                    if k in set(anh_xa_gop.values())})
        # Cung phep dich som — khong thi nhanh do nhay ban kinh se chay voi mot
        # gia dinh hiep dong KHAC nhanh chinh va hai con so het so sanh duoc.
        cg2, _ = dich_som_hiep_dong(cg2, args.hiep_dong_truoc_s, moc_t, het_t)
        # Ban kinh thay the la mot vong tron CTR, nen no chi doi tai cua cac don
        # vi NHAN MAU TU CTR: dong gop `<ICAO>` va nhanh `<ICAO>-TWR`. Nhanh
        # `<ICAO>-APP` lay mau tu TMA, khong lien quan den ban kinh nay.
        for c in co_so_ds:
            if (c.icao_truc not in thay_the_dang_dung
                    or c.loai not in ("san_bay", "san_bay_twr")):
                continue
            m2 = mau2.get(c.khoa) or []
            if not m2:
                do_nhay[c.khoa] = {"so_mau": 0, "ATWI_max": 0.0,
                                   "ATWI_max_chua_kep": 0.0, "ATWI_mean": 0.0}
                continue
            g2 = _mot_co_so(c, m2, moc_t, het_t, dau_thoi_gian,
                            "r" + f"{args.ban_kinh_do_nhay:g}".replace(".", ""),
                            args, model, cg2.get(c.khoa, []),
                            analyze_recording_atwi, chuan)
            if "error" in g2:
                continue
            gt, gt_tho = [], []
            for w in g2["kq"]["timeseries"]:
                a, a_tho = atwi_theo_so_ksvkl(
                    w["totalLocalizedLoadSec"],
                    max(1.0, w["endTime"] - w["startTime"]), c.so_ksvkl,
                    giay_kha_dung)
                gt.append(a)
                gt_tho.append(a_tho)
            do_nhay[c.khoa] = {
                "so_mau": len(m2),
                "so_tau_bay": len({m["callsign"] for m in m2}),
                "ATWI_mean": round(sum(gt) / len(gt), 2) if gt else 0.0,
                "ATWI_max": round(max(gt), 2) if gt else 0.0,
                "ATWI_max_chua_kep": round(max(gt_tho), 2) if gt_tho else 0.0,
                "ma_ban_ghi": g2["ma_ban_ghi"],
            }

    # ======================================================================
    # Tong hop
    # ======================================================================
    thu_muc = Path(args.thu_muc_ket_qua)
    thu_muc.mkdir(parents=True, exist_ok=True)

    def gio(t_rel: float, vn: bool) -> str:
        if goc_utc is None:
            return f"+{round(t_rel)}s"
        dt = goc_utc + timedelta(seconds=float(t_rel)) + (VN_OFFSET if vn else timedelta())
        return dt.strftime("%Y-%m-%d %H:%M:%S") + (" +07" if vn else "Z")

    dong_tom_tat: list[dict] = []
    dong_chuoi: list[dict] = []
    thanh_phan: dict[str, dict] = {}

    for khoa, g in ket_qua.items():
        c: CoSo = g["co_so"]
        kq, mau = g["kq"], g["mau"]
        ts = kq["timeseries"]

        gia_tri, gia_tri_dac_ta, gia_tri_tho = [], [], []
        for w in ts:
            dt_w = max(1.0, w["endTime"] - w["startTime"])
            a, a_tho = atwi_theo_so_ksvkl(w["totalLocalizedLoadSec"], dt_w,
                                          c.so_ksvkl, giay_kha_dung)
            a_dt, _ = atwi_theo_so_ksvkl(w["totalLocalizedLoadDacTaSec"], dt_w,
                                         c.so_ksvkl, giay_kha_dung)
            gia_tri.append(a)
            gia_tri_dac_ta.append(a_dt)
            gia_tri_tho.append(a_tho)
            dong_chuoi.append({
                "don_vi": khoa,
                "cua_so_bat_dau_UTC": gio(w["startTime"], False),
                "ATWI_percent": a,
                "ATWI_percent_dac_ta": a_dt,
                "so_tau_bay": w["activeAircraftCount"],
                "tong_tai_giay": w["totalLocalizedLoadSec"],
                "ATWI_percent_chua_kep": a_tho,
                "ATWI_percent_1nguoi_hamSanPham": w["atwiPercent"],
                "cua_so_bat_dau_giay": w["startTime"],
            })

        # Dinh lay theo con so CHUA KEP: neu lay con so da kep thi nhieu cua so
        # cung bang 150 va "gio dinh" se la cua so dau tien cham tran, khong
        # phai cua so nang nhat.
        i_dinh = (max(range(len(gia_tri_tho)), key=lambda i: gia_tri_tho[i])
                  if gia_tri_tho else 0)
        w_dinh = ts[i_dinh] if ts else {"startTime": moc_t, "endTime": het_t}
        d0, d1 = w_dinh["startTime"], w_dinh["endTime"]

        # tau bay dong thoi THAT (dem theo tung moc t, khong phai so tau/cua so)
        dem_t: dict[float, set] = defaultdict(set)
        for m in mau:
            dem_t[m["t"]].add(m["callsign"])
        dinh_dong_thoi = max((len(v) for v in dem_t.values()), default=0)

        # cat/ha trong cua so dinh
        if c.la_san_bay:
            # cat/ha TAI san bay nay, trong cua so dinh
            so_cat_ha = sum(1 for _l, t in cat_ha.get(c.icao_truc, [])
                            if d0 <= t < d1)
        else:
            # ACC / phan khu: cat/ha TAI BAT KY san bay VN nao, cua cac tau bay
            # co mat trong co so nay o cua so dinh — do ty trong tai dau cuoi
            # so voi qua canh (xem ghi_chu trong atwi_chi_so_thanh_phan.json)
            so_cat_ha = 0
            for acid in {m["callsign"] for m in mau if d0 <= m["t"] < d1}:
                pl = phan_loai_tau.get(acid, {})
                if pl.get("ctr_dau") and d0 <= vet[acid][0][0] < d1:
                    so_cat_ha += 1
                if pl.get("ctr_cuoi") and d0 <= vet[acid][-1][0] < d1:
                    so_cat_ha += 1

        muc = get_atwi_band(max(gia_tri) if gia_tri else 0.0, nguong_model)
        # Vi tri truc cua CHINH co so nay (ham san pham tra ve ca bo vi tri cua
        # ma ICAO, ke ca vi tri thuoc phan khu khac — loc lai o day).
        vi_tri_co_so = [p for p in kq.get("positions", [])
                        if p["positionId"] in c.vi_tri]
        v_ctr = bo_ctr.vung.get(c.icao_truc)
        v_tma = bo_tma.vung.get(c.icao_truc)
        # Nguon ranh gioi theo DUNG vung ma don vi nay nhan mau
        if c.loai == "san_bay_app":
            nguon_rg = v_tma.nguon if v_tma else ""
            cxn_rg = bool(v_tma.can_xac_nhan) if v_tma else True
        elif c.loai == "san_bay_twr":
            nguon_rg = v_ctr.nguon if v_ctr else ""
            cxn_rg = bool(v_ctr.can_xac_nhan) if v_ctr else True
        elif c.loai == "san_bay":
            # Dong GOP cua san tach TWR/APP lay ca hai nguon. San KHONG tach ma
            # VAN co vi tri APP (phan khu tiep can Cat Bi / Van Don) cung nhan
            # mau tu vung tiep can, nen phai ghi ca nguon TMA — dieu kien cu chi
            # kiem `icao_tach` nen bo sot dung hai san nay va ghi thieu nguon
            # chinh cua phan lon so mau.
            co_tma = c.icao_truc in icao_tach or c.icao_truc in icao_co_app
            nguon_rg = " + ".join(x for x in (
                v_ctr.nguon if v_ctr else "",
                (v_tma.nguon if v_tma else "") if co_tma else "",
            ) if x)
            cxn_rg = bool((v_ctr.can_xac_nhan if v_ctr else True)
                          or (co_tma and (v_tma.can_xac_nhan if v_tma else True)))
        else:
            nguon_rg = "acc_sectors_unified.geojson (KMZ VATM 2026-04-20)"
            cxn_rg = True
        dong_tom_tat.append({
            "don_vi": khoa,
            "loai": c.loai,
            "so_KSVKL": c.so_ksvkl,
            "ATWI_mean": round(sum(gia_tri) / len(gia_tri), 2) if gia_tri else 0.0,
            "ATWI_p95": phan_vi(gia_tri, 0.95),
            "ATWI_max": round(max(gia_tri), 2) if gia_tri else 0.0,
            "ATWI_max_chua_kep": round(max(gia_tri_tho), 2) if gia_tri_tho else 0.0,
            "gio_dinh_UTC": gio(d0, False),
            "gio_dinh_VN": gio(d0, True),
            "so_lan_cat_ha_gio_dinh": so_cat_ha,
            "peak_concurrent_aircraft": dinh_dong_thoi,
            "muc_tai": muc,
            # --- cot bo sung, khong thay the cot nao o tren ---
            "ATWI_mean_dac_ta": (round(sum(gia_tri_dac_ta) / len(gia_tri_dac_ta), 2)
                                 if gia_tri_dac_ta else 0.0),
            "ATWI_max_1nguoi_hamSanPham": round(max((w["atwiPercent"] for w in ts),
                                                    default=0.0), 2),
            "so_tau_bay": len({m["callsign"] for m in mau}),
            "so_mau": len(mau),
            "so_cua_so": len(ts),
            "nguon_lenh": ("khong_co" if args.khong_suy_dien_lenh
                           else "do_duoc + proxy_quy_dao"),
            "nguon_ranh_gioi": nguon_rg,
            "ban_kinh_ctr_NM": (args.ban_kinh_thay_the_nm
                                if khoa in khoa_thay_the else ""),
            "ATWI_max_ban_kinh_do_nhay": (
                do_nhay.get(khoa, {}).get("ATWI_max", "")
                if khoa in khoa_thay_the else ""),
            "can_xac_nhan": cxn_rg,
            "ma_ban_ghi": g["ma_ban_ghi"],
        })

        # ---- chi so thanh phan ----
        leo = ha = bang = 0
        for m in mau:
            vs = m["verticalSpeedFpm"]
            if vs > args.nguong_leo_ha_fpm:
                leo += 1
            elif vs < -args.nguong_leo_ha_fpm:
                ha += 1
            else:
                bang += 1
        n = max(1, len(mau))
        thanh_phan[khoa] = {
            "loai": c.loai,
            "so_KSVKL": c.so_ksvkl,
            "so_mau": len(mau),
            "so_tau_bay": len({m["callsign"] for m in mau}),
            "ty_le_mau_dang_leo": round(leo / n, 4),
            "ty_le_mau_dang_ha": round(ha / n, 4),
            "ty_le_mau_bay_bang": round(bang / n, 4),
            "so_lan_chuyen_giao_phan_khu_vao_co_so":
                len(chuyen_giao_goc.get(khoa, [])),
            # Sau khi dich som (--hiep-dong-truoc-s). Bang con so tren khi
            # tham so = 0; thap hon neu co su kien bi dich ra ngoai ban ghi.
            "so_su_kien_hiep_dong_dua_vao_tinh":
                len(chuyen_giao_theo_don_vi.get(khoa, [])),
            "so_su_kien_tiem_can": len(g["tiem_can"]),
            "so_cap_tiem_can": len({tuple(x["aircraft"]) for x in g["tiem_can"]}),
            "so_lenh_do_duoc": sum(1 for x in g["lenh"] if x.get("basis") == "do_duoc"),
            "so_lenh_proxy_quy_dao": sum(1 for x in g["lenh"]
                                         if x.get("basis") == "proxy_quy_dao"),
            "ATWI_max_chua_kep": round(max(gia_tri_tho), 2) if gia_tri_tho else 0.0,
            "vi_tri_truc": [
                {"id": p["positionId"], "ten": p["positionName"],
                 "soKSVKL": p["atcoCount"], "ATWI_toan_cuoc": p["overallAtwiPercent"],
                 "ATWI_dinh": p["peakAtwiPercent"], "muc_tai": p["overallBand"],
                 "so_ma_tac_vu": len(p["taskCodes"])}
                for p in vi_tri_co_so],
        }

    # --- ty trong cat-ha vs qua canh cho hai ACC ---
    acc_thanh_phan = {}
    for acc in sorted({c.icao_truc for c in co_so_ds if c.loai == "acc"}):
        tau = {m["callsign"] for k, v in mau_theo_don_vi.items()
               if k == acc or k.startswith(acc + "-") for m in v}
        n_ch = sum(1 for a in tau if phan_loai_tau.get(a, {}).get("cat_ha"))
        tong = max(1, len(tau))
        acc_thanh_phan[acc] = {
            "so_tau_bay": len(tau),
            "so_tau_cat_ha_tai_san_bay_VN": n_ch,
            "so_tau_qua_canh": len(tau) - n_ch,
            "ty_trong_cat_ha": round(n_ch / tong, 4),
            "ty_trong_qua_canh": round((len(tau) - n_ch) / tong, 4),
            "so_lan_chuyen_giao_giua_cac_phan_khu": chuyen_giao_acc.get(acc, 0),
            "ghi_chu": ("'cat_ha' = mau DAU hoac mau CUOI cua tau bay nam trong "
                        "mot da giac CTR. Tau bay cat/ha tai san bay KHONG co da "
                        "giac CTR se bi xep nham thanh 'qua_canh' — xem muc "
                        "san_bay_khong_co_CTR."),
        }

    # ======================================================================
    # Xuat
    # ======================================================================
    # ---- Cot dan xuat: tai tuyet doi va so KSVKL can thiet -----------------
    # Tinh o DAY, mot cho duy nhat, sau khi `dong_tom_tat` va `dong_chuoi` da
    # day du — khong rai rac trong ba nhanh dung bang o tren.
    #
    # `tai_tuyet_doi_giay` = tong giay cong ca ngay, cong tu chinh chuoi thoi
    # gian. Day la dai luong DUY NHAT so sanh duoc giua cac co so co bien che
    # khac nhau: ATWI la ty le phan tram tren suc chua RIENG cua tung co so,
    # nen mau so chenh 5 lan giua co so 5 KSVKL va co so 1 KSVKL.
    #
    # `ksvkl_can_thiet_*` = so_KSVKL x ATWI/100 — so vi tri truc can de dua chi
    # so ve 100 %. Co so quy doi chinh la `ATWI_p95`, KHONG phai `ATWI_max`
    # (max la su kien don le: Tuy Hoa 4 tau bay ca ngay ma dinh 35,36 %) va
    # cung khong phai `ATWI_mean` (mean tinh tren tron ban ghi ke ca ban dem
    # nen duoi uoc; giu lam can duoi).
    tai_dv: dict[str, float] = defaultdict(float)
    for r in dong_chuoi:
        tai_dv[r["don_vi"]] += float(r["tong_tai_giay"] or 0.0)
    for r in dong_tom_tat:
        ksv = float(r.get("so_KSVKL") or 0)
        tb, p95 = float(r.get("ATWI_mean") or 0.0), float(r.get("ATWI_p95") or 0.0)
        mx = float(r.get("ATWI_max") or 0.0)
        ct = ksv * p95 / 100.0
        r["tai_tuyet_doi_giay"] = round(tai_dv.get(r["don_vi"], 0.0), 1)
        r["tai_tuyet_doi_gio"] = round(tai_dv.get(r["don_vi"], 0.0) / 3600.0, 2)
        r["ksvkl_can_thiet_p95"] = round(ct, 2)
        r["ksvkl_can_thiet_tb"] = round(ksv * tb / 100.0, 2)
        r["thieu_hut_vi_tri"] = round(max(0.0, ct - ksv), 2)
        # Ty le dinh/trung binh: cang lon thi dinh cang la su kien don le.
        r["ty_le_dinh_tren_tb"] = round(mx / tb, 1) if tb else ""

    # ------------------------------------------------------------------
    # MOI CO SO TRONG DANH MUC DEU PHAI CO MOT DONG — ke ca khi khong do duoc
    # ------------------------------------------------------------------
    # Truoc 26/12/2026 co so khong co mau nao chi duoc ghi vao
    # `khong_tinh_duoc` trong atwi_chi_so_thanh_phan.json roi BIEN MAT khoi
    # atwi_summary_all_units.csv. Hau qua thuc te: doi nguon vung troi sang
    # KMZ 21/12/2026 lam VVCI, VVRG, VVVD lang le roi khoi bang xep hang va
    # pham vi bao cao THU HEP ma khong co bat ky dau hieu nao trong chinh
    # bang do. Nay moi co so deu co dong; co so khong do duoc thi cac cot so
    # de TRONG (khong phai 0 — 0 la mot phep do, trong la khong co phep do)
    # va cot `ly_do_khong_tinh_duoc` noi ro vi sao.
    cot_so_de_trong = [
        "ATWI_mean", "ATWI_p95", "ATWI_max", "ty_le_dinh_tren_tb",
        "tai_tuyet_doi_giay", "tai_tuyet_doi_gio", "ksvkl_can_thiet_p95",
        "ksvkl_can_thiet_tb", "thieu_hut_vi_tri", "gio_dinh_UTC", "gio_dinh_VN",
        "so_lan_cat_ha_gio_dinh", "peak_concurrent_aircraft",
        "ATWI_max_chua_kep", "ATWI_mean_dac_ta", "ATWI_max_1nguoi_hamSanPham",
        "ATWI_max_ban_kinh_do_nhay", "ma_ban_ghi"]
    for x in khong_tinh_duoc:
        r = {"don_vi": x["don_vi"], "loai": x["loai"],
             "so_KSVKL": x["so_KSVKL"],
             "muc_tai": "KHONG DO DUOC",
             "so_tau_bay": 0, "so_mau": 0, "so_cua_so": 0,
             "nguon_lenh": ("khong_co" if args.khong_suy_dien_lenh
                            else "do_duoc + proxy_quy_dao"),
             "nguon_ranh_gioi": "", "ban_kinh_ctr_NM": "",
             "can_xac_nhan": True,
             "ly_do_khong_tinh_duoc": x["ly_do"]}
        r.update(dict.fromkeys(cot_so_de_trong, ""))
        dong_tom_tat.append(r)

    cot_tom_tat = ["don_vi", "loai", "so_KSVKL", "ATWI_mean", "ATWI_p95",
                   "ATWI_max", "ty_le_dinh_tren_tb",
                   "tai_tuyet_doi_giay", "tai_tuyet_doi_gio",
                   "ksvkl_can_thiet_p95", "ksvkl_can_thiet_tb",
                   "thieu_hut_vi_tri", "gio_dinh_UTC", "gio_dinh_VN",
                   "so_lan_cat_ha_gio_dinh", "peak_concurrent_aircraft", "muc_tai",
                   "ATWI_max_chua_kep", "ATWI_mean_dac_ta",
                   "ATWI_max_1nguoi_hamSanPham", "so_tau_bay",
                   "so_mau", "so_cua_so", "nguon_lenh", "nguon_ranh_gioi",
                   "ban_kinh_ctr_NM", "ATWI_max_ban_kinh_do_nhay",
                   "can_xac_nhan", "ma_ban_ghi", "ly_do_khong_tinh_duoc"]
    thu_tu = {"san_bay": 0, "san_bay_twr": 0, "san_bay_app": 0,
              "acc": 1, "acc_phan_khu": 2}
    dong_tom_tat.sort(key=lambda r: (thu_tu.get(r["loai"], 9), r["don_vi"]))
    p1 = thu_muc / "atwi_summary_all_units.csv"
    with open(p1, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cot_tom_tat, restval="")
        w.writeheader()
        w.writerows(dong_tom_tat)

    cot_chuoi = ["don_vi", "cua_so_bat_dau_UTC", "ATWI_percent",
                 "ATWI_percent_dac_ta", "so_tau_bay", "tong_tai_giay",
                 "ATWI_percent_chua_kep", "ATWI_percent_1nguoi_hamSanPham",
                 "cua_so_bat_dau_giay"]
    dong_chuoi.sort(key=lambda r: (r["don_vi"], r["cua_so_bat_dau_giay"]))
    p2 = thu_muc / "atwi_timeseries_by_unit.csv"
    with open(p2, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cot_chuoi)
        w.writeheader()
        w.writerows(dong_chuoi)

    san_khong_ctr = sorted(c.icao_truc for c in co_so_ds
                           if c.loai == "san_bay" and c.icao_truc not in bo_ctr.vung)
    tp = {
        "sinh_luc": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "tep_vet_bay": args.track,
        "thoi_diem_goc_UTC": goc_utc.isoformat().replace("+00:00", "Z") if goc_utc else None,
        "nguon_thoi_diem_goc": nguon_goc,
        "mo_hinh_ATWI": {
            "id": model["id"], "version": model["metadata"]["version"],
            "status": model["metadata"].get("status"),
            "approvedForKpi": model["metadata"].get("approvedForKpi"),
            "atcoOnPosition": model.get("atcoOnPosition"),
            "availableSecondsPerAtcoPerHour": model.get("availableSecondsPerAtcoPerHour"),
            "thresholds": nguong_model,
            "ham_duoc_goi": "WebATM.server.atwi_analyzer.analyze_recording_atwi",
        },
        "tham_so": {
            "cua_so_giay": args.cua_so, "nguon_ctr": args.nguon_ctr,
            "uu_tien": args.uu_tien, "cat_nm": args.cat_nm,
            "dich_vu_app": list(dich_vu_app),
            "thu_tu_uu_tien_vung": list(
                THU_TU_UU_TIEN if args.uu_tien == "ctr"
                else ("acc",) + tuple(v for v in THU_TU_UU_TIEN if v != "acc")),
            "phan_khu_tiep_can": sorted(icao_cat),
            "ban_kinh_thay_the_nm": args.ban_kinh_thay_the_nm,
            "ban_kinh_do_nhay_nm": args.ban_kinh_do_nhay,
            "tran_thay_the_ft": bo_ctr.tran_thay_the_ft,
            "nguong_leo_ha_fpm": args.nguong_leo_ha_fpm,
            "tai_kich_hoat_s": (args.tai_kich_hoat_s
                                if args.tai_kich_hoat_s is not None
                                else chuan.lookahead_s),
            "nguong_doi_huong_deg": args.nguong_doi_huong_deg,
            "nguong_doi_cao_ft": args.nguong_doi_cao_ft,
            "nguong_doi_toc_kt": args.nguong_doi_toc_kt,
            "hiep_dong_truoc_s": args.hiep_dong_truoc_s,
            # GHI CO TACH PHAN KHU VAO KET QUA. Thieu truong nay thi doc mot tep
            # ket qua KHONG the biet no chay o che do nao: ban tach co khoa don
            # vi `VVTS_ARR`/`VVTS_TMC`, ban khong tach co `VVTS-APP`, va hai ban
            # KHONG so truc tiep duoc. Do duoc 29/12/2026 tren
            # TSNLT-25-23-48X2: tach -> 4,80 gio cong, khong tach -> 3,81 (1,26x).
            "tach_phan_khu_app": args.tach_phan_khu_app,
            "khong_suy_dien_lenh": args.khong_suy_dien_lenh,
            "khong_phat_hien_tiem_can": args.khong_phat_hien_tiem_can,
            "khong_gan_tma": args.khong_gan_tma,
            # Bo du lieu vung troi dang dung. Bao cao the thuc doc THANG ba
            # truong nay de ghi dung nguon — khong go tay ten tep vao bao cao.
            "bo_vung_troi": args.bo_vung_troi,
            "tep_ctr_tma": (tep_ctr_tma or TEP_CTR_CHINH),
            "tep_phan_khu_acc": (tep_sector
                                 or "FTS Server/data/acc_sectors_unified.geojson"),
        },
        "chuan_phan_cach": {
            **chuan.to_dict(),
            "ham_duoc_goi": "WebATM.training.conflict.detect (CPA, ban chuyen "
                            "the bluesky/traffic/asas/statebased.py)",
            "co_so_xung_dot": "TINH TU VET BAY MO PHONG, khong phai xung dot do "
                              "kiem soat vien ghi nhan",
            "vi_sao_bat_buoc": "atwi_analyzer.py:330-331 lay CONFLICT_CHECK va "
                               "STCA_RESPONSE tu conflict_log.jsonl chu KHONG tu "
                               "truong conflictStatus cua mau vet bay. De nhat ky "
                               "rong thi hai tac vu nang nhat (8,0 s va 15,0 s) "
                               "bang 0 ma ATWI van ra con so trong hop ly.",
        },
        "phan_khu_tiep_can": {
            "ap_dung_cat_nm": args.cat_nm,
            "san_ap_dung": sorted(icao_cat),
            "moc_cat": nguon_tam_cat,
            "lui_ve_arp": lui_ve_arp,
            "y_nghia_vong_cat": (
                f"Vong {args.cat_nm:g} NM la DIEM CHUYEN GIAO APP -> TWR, tuc ranh "
                f"gioi CHIA DOI khong gian: NGOAI {args.cat_nm:g} NM ve <ICAO>-APP, "
                f"TRONG {args.cat_nm:g} NM ve <ICAO>-TWR. Sua 27/12/2026 — truoc do "
                f"phep cat ap cung mot chieu cho ca hai nhanh nen TWR nhan dung phan "
                f"cua APP con phan that cua TWR bi vut di, lam VVCI-TWR ra 0 mau. "
                f"San trong danh sach ma khong co vi tri truc TWR thi phan trong "
                f"{args.cat_nm:g} NM van bi loai (dem o 'mau_bi_cat_8nm')."),
            "lech_voi_de_bai": (
                "De bai xep Cam Ranh (VVCR) va Phu Quoc (VVPQ) vao nhom phan khu "
                "tiep can, nhung atwi_positions.json xep hai san nay la dai du 5 "
                "vi tri (co TWR va GCU). Nguoi dung chot 26/12/2026 THEO CAU HINH: "
                "khong ap phep cat 8 NM cho VVCR/VVPQ, vi cat se lam cac vi tri "
                "TWR/GCU cua chung rong hoan toan. Phu Quoc co nguon that (CONOPS "
                "APP Phu Quoc muc 5.5). Bat bang --phan-khu-tiep-can neu muon doi."),
        },
        "vung_tiep_can_TMA": {
            "nguon": (tep_ctr_tma or TEP_CTR_CHINH),
            "dich_vu_lay": list(dich_vu_app),
            "phep_gan": ("ARP-trong-da-giac, roi GIAO voi tap ICAO CO VI TRI APP "
                         "trong atwi_positions.json; con dung 1 ICAO thi gan; con "
                         "NHIEU ICAO ma tat ca cung mot `phanKhuChung` thi la VUNG "
                         "TIEP CAN DUNG CHUNG va gan cho tung thanh vien (mau chia "
                         "theo ARP gan nhat); con lai thi bo qua va ghi ly do"),
            "san_co_vi_tri_APP": sorted(icao_co_app),
            "san_duoc_tach_TWR_APP": sorted(icao_tach),
            "da_gan": {
                icao: {
                    "ten_da_giac": v.ten, "dich_vu": v.dich_vu,
                    "san_ft": v.san_ft, "tran_ft": v.tran_ft,
                    "arp_ben_trong": list(v.arp_ben_trong),
                    "phan_khu_chung": v.phan_khu_chung,
                    "thanh_vien_dung_chung": list(v.thanh_vien),
                    "can_xac_nhan": v.can_xac_nhan, "ly_do": v.ly_do,
                } for icao, v in sorted(bo_tma.vung.items())},
            "vung_tiep_can_dung_chung": {
                pkc: {
                    "thanh_vien": list(tv),
                    "ten_da_giac": bo_tma.vung[tv[0]].ten,
                    "so_KSVKL_tong": sum(
                        int(p.get("atcoCount", 1)) for p in vi_tri
                        if (p.get("icao") or "").upper() in tv),
                    "quy_uoc_chia_mau": (
                        "ARP GAN NHAT — moi mau chi thuoc MOT thanh vien, khong "
                        "dem hai lan. Day la QUY UOC BAO CAO de quy tai ve tung "
                        "san, khong phai su that khai thac."),
                    "cach_doc_dung": (
                        f"Con so cua phan khu truc '{pkc}' la TONG cua "
                        f"{' + '.join(tv)} (tai tuyet doi cong duoc; ATWI% thi "
                        f"KHONG cong duoc vi la ty le tren mau so rieng)."),
                    "can_xac_nhan": True,
                    "diem_can_xac_nhan": (
                        "atwi_positions.json khai bao bien che RIENG cho tung "
                        "san thanh vien. Neu phan khu nay thuc te chi co EC + "
                        "PLC = 2 KSVKL cho CA cac san thi mau so dang lon hon "
                        "thuc te va ATWI dang bi tinh THAP di tuong ung."),
                } for pkc, tv in sorted(bo_tma.vung_dung_chung.items())},
            "bo_qua": bo_tma.bo_qua,
            "san_co_vi_tri_APP_nhung_khong_co_TMA": san_khong_tma,
            "vi_sao_khong_dung_vong_tron_thay_the": (
                "Khac CTR (nguoi dung chot ban kinh 10 NM 26/12/2026), KHONG co "
                "ban kinh nao duoc chot cho vung tiep can. Bia mot vong tron TMA "
                "se tu che ra ca mot vung troi — nen cac san thieu TMA duoc bao la "
                "khong tinh duoc thay vi duoc dap so."),
            "quyet_dinh_ve_CTL_Da_Nang": (
                "Da giac 'Da Nang - CTL' (SFC - FL245, ban kinh tuong duong 103,1 "
                "NM) KHONG duoc lay lam vung tiep can o cau hinh mac dinh. Noi ro: "
                "phep gan 1-1 o tren VAN giai duoc no ve VVDN (trong 5 ARP ben "
                "trong — VVPB, VVPK, VVCA, VVPC, VVDN — chi VVDN co vi tri APP), "
                "nen cai chan no la BO LOC DICH VU, va day la mot QUYET DINH chu "
                "khong phai he qua cua phep do. Ba can cu: (1) nguon xep no la "
                "service='CTL', khac han 5 da giac service='TMA'; (2) no bat dau "
                "tu MAT DAT va phu tron CTR cua Phu Bai, Chu Lai, Phu Cat, Pleiku "
                "— tuc khong phai vung tiep can cua rieng mot san; (3) lay no cho "
                "VVDN-APP se don ca vung duong dai mien Trung tu SFC den FL245 cho "
                "2 KSVKL va rut tuong ung khoi cac phan khu ACC. Do thu phuong an "
                "nguoc bang --dich-vu-app CTL,TMA."),
            "da_do_duoc_ve_thu_tu_uu_tien": (
                "ctr.within(tma) == True o Noi Bai, Cam Ranh, Phu Quoc va Tan Son "
                "Nhat — CTR nam tron trong TMA, nen TMA phai xep SAU CTR, neu "
                "khong thi TWR/GCU cua bon san nay rong. Rieng Da Nang nguoc lai: "
                "tma.within(ctr) == True (TMA 8,1 NM nam trong CTR 32,4 NM, cung "
                "tran 9000 ft), nen VVDN-APP khong nhan duoc mau nao."),
        },
        "do_nhay_ban_kinh_ctr": {
            "ban_kinh_chinh_nm": args.ban_kinh_thay_the_nm,
            "ban_kinh_do_nhay_nm": args.ban_kinh_do_nhay,
            "san_ap_dung": thay_the_dang_dung,
            "don_vi_ap_dung": khoa_thay_the,
            "can_xac_nhan": True,
            "ly_do": "Ca hai phuong an ban kinh deu la VONG TRON THAY THE — "
                     "khong san nao trong nhom nay co da giac CTR that trong "
                     "repo. Ban kinh 10 NM do nguoi dung chot 26/12/2026; "
                     "16,2 NM la trung vi ban kinh tuong duong cua 15 CTR that. "
                     "Xep hang tai cua cac san nay PHU THUOC vao lua chon nay.",
            "ket_qua": do_nhay,
        },
        "can_xac_nhan": {
            "nguong_leo_ha_fpm": {
                "gia_tri": args.nguong_leo_ha_fpm, "can_xac_nhan": True,
                "ly_do": "nguong phan loai leo/ha KHONG co trong nguon chuan nao "
                         "cua repo — day la tham so dong lenh, khong phai so do.",
            },
            "da_giac_phan_khu_ACC": {
                "nguon": "acc_sectors_unified.geojson", "can_xac_nhan": True,
                "ly_do": bo_sector.metadata.get("ly_do_can_xac_nhan", ""),
            },
            "lenh_proxy_quy_dao": {
                "can_xac_nhan": not args.khong_suy_dien_lenh,
                "ly_do": "HDG/ALT/SPD duoc suy tu BIEN DOI THAT cua quy dao giua "
                         "dau va cuoi moi cua so, KHONG phai huan lenh da xac nhan. "
                         "Chay lai voi --khong-suy-dien-lenh de chi lay phan do duoc.",
            },
        },
        "bat_bien_so_mau": {
            "tong_mau_dau_vao": tk["tong_mau_dau_vao"],
            "tong_mau_da_gan_cho_don_vi_la": tk["mau_da_gan"],
            "mau_bi_cat_8nm": tk["mau_cat_8nm"],
            "mau_phan_khu_tiep_can_thieu_moc_cat": tk["mau_thieu_moc_cat"],
            "mau_ngoai_moi_co_so": tk["mau_ngoai_moi_co_so"],
            "mau_thuoc_CTR_khong_co_vi_tri_truc": tk["mau_ctr_khong_co_vi_tri"],
            # Tach theo VUNG da gan — cho thay TMA keo bao nhieu mau khoi ACC
            "mau_vung_CTR": tk["mau_vung_ctr"],
            "mau_vung_TMA": tk["mau_vung_tma"],
            "mau_vung_phan_khu_ACC": tk["mau_vung_acc"],
            "dat": (tk["mau_da_gan"] <= tk["tong_mau_dau_vao"]
                    and tk["mau_da_gan"] + tk["mau_cat_8nm"]
                    + tk["mau_thieu_moc_cat"] + tk["mau_ngoai_moi_co_so"]
                    == tk["tong_mau_dau_vao"]
                    and tk["mau_vung_ctr"] + tk["mau_vung_tma"]
                    + tk["mau_vung_acc"] == tk["mau_da_gan"]),
        },
        "don_vi": thanh_phan,
        "acc": acc_thanh_phan,
        # Phep dich som su kien hiep dong (--hiep-dong-truoc-s). Thoi diem
        # KSVKL hiep dong THAT SU khong co trong du lieu quy dao; day la tham
        # so do do nhay, khong phai phep do. `so_su_kien_roi_ngoai_ban_ghi`
        # phai bang 0 thi hai lan chay moi so duoc so lan hiep dong voi nhau.
        "do_nhay_hiep_dong": tk_hiep_dong,
        "khong_tinh_duoc": khong_tinh_duoc,
        "san_bay_khong_co_CTR": {
            "danh_sach": san_khong_ctr,
            "ly_do": f"khong co da giac CTR trong nguon '{args.nguon_ctr}'",
            "khong_gan_ban_kinh_thay_the": True,
        },
        "ctr_bi_bo_qua": bo_ctr.bo_qua,
        "hanh_vi_ham_san_pham_can_biet": [
            "atwi_analyzer.py:349 — cua so nao co tau bay ma KHONG co lenh "
            "RUNWAY_SEQUENCE thi duoc gan mac dinh max(1, 0.2 x so_tau_bay). "
            "Voi phan khu ACC duong dai day la tac vu KHONG co that (khong ai "
            "sap xep duong CHC o FL350) nhung tep nay KHONG sua ma san pham.",
            "atwi_analyzer.py:344 — STCA_RESPONSE = 0 ma co xung dot thi duoc "
            "gan max(1, 0.5 x so_xung_dot).",
            "atwi_analyzer.py:417 — moi con so ATWI bi kep o 150 %. Cot "
            "ATWI_*_chua_kep la con so truoc khi kep.",
            "atwi_analyzer.py:288 — bo vi tri truc duoc loc theo MA ICAO, nen "
            "ban ghi cua mot phan khu ACC van cham diem cho ca 8/14 vi tri cua "
            "ACC do. Chi cac vi tri trong truong `vi_tri_truc` o day moi thuoc "
            "dung co so.",
            "atwi_analyzer.py:327 — window_counts KHONG co CROSS_SECTOR_COORD, "
            "nen tac vu nay luon = 0 du atwi_task_index.json co dinh nghia no.",
            "atwi_analyzer.py:313 — 'Per-position workload is just the same "
            "per-window task totals, re-summed over whichever taskCodes belong "
            "to each position.' Moi vi tri cua MOT don vi dung chung MOT chuoi "
            "dem tac vu, chi khac bo ma khai bao. Vi `pos-*-app-arr-ec` va "
            "`pos-*-app-tmc-ec` khai taskCodes Y HET NHAU nen chung ra so y het "
            "nhau. Day la HE QUA CUA THIET KE ham san pham, khong phai loi gan "
            "vung. Go bang co `--tach-phan-khu-app`: moi phan khu con thanh mot "
            "DON VI rieng (`VVTS_ARR` / `VVTS_TMC`) voi tap mau rieng.",
            "TONG TAI CAC PHAN KHU CON > TONG CUA CO SO ME LA DUNG, dung coi la "
            "loi. Do 29/12/2026 tren TSNLT-25-23-48X2: tach -> 4,80 gio cong, "
            "khong tach -> 3,81 (1,26x); so (tau bay x cua so) 265 -> 376 "
            "(1,42x); va 16/17 cua so co tau bay o CA HAI phan khu con. Mot tau "
            "bay dang duoc ban giao TMC->ARR thi THAT SU nam o ca hai phan khu "
            "trong cua so do, va CA HAI kiem soat vien that su deu nhin no — nen "
            "SURV_SCAN + TRAFFIC_COUNT_MONITOR duoc tinh o moi phan khu la "
            "DUNG. Cai sai la CONG hai con so lai de ra 'tong APP'. Day cung "
            "chinh la dieu tests/test_atwi_tsn_lt_48chuyen.py::"
            "test_vi_tri_dung_chung_vung_phai_canh_bao da canh bao cho truong "
            "hop KHONG tach: 'cong hai con so lai se ket luan sai ve tong tai "
            "APP Tan Son Nhat'.",
        ],
        "canh_bao": canh_bao,
        "disclaimer": "ATWI la chi so ho tro quyet dinh cho mo phong. Khong phai "
                      "cong cu khai thac, khong phai phe chuan an toan, khong dung "
                      "de danh gia nang luc tung kiem soat vien.",
    }
    p3 = thu_muc / "atwi_chi_so_thanh_phan.json"
    p3.write_text(json.dumps(tp, ensure_ascii=False, indent=2), encoding="utf-8")
    tep_ra = [str(p1), str(p2), str(p3)]

    # --- CSV do nhay ban kinh CTR ---
    dong_do_nhay = []
    for khoa_tt in khoa_thay_the:
        chinh = next((r for r in dong_tom_tat if r["don_vi"] == khoa_tt), None)
        dn = do_nhay.get(khoa_tt, {})
        a_chinh = chinh["ATWI_max"] if chinh else 0.0
        a_tho_chinh = chinh["ATWI_max_chua_kep"] if chinh else 0.0
        a_nhay = dn.get("ATWI_max", 0.0)
        dong_do_nhay.append({
            "don_vi": khoa_tt,
            "so_KSVKL": next((c.so_ksvkl for c in co_so_ds if c.khoa == khoa_tt), ""),
            "ban_kinh_chinh_NM": args.ban_kinh_thay_the_nm,
            "ban_kinh_do_nhay_NM": args.ban_kinh_do_nhay,
            "tran_thay_the_ft": bo_ctr.tran_thay_the_ft,
            "so_mau_ban_kinh_chinh": chinh["so_mau"] if chinh else 0,
            "so_mau_ban_kinh_do_nhay": dn.get("so_mau", 0),
            "ATWI_max_ban_kinh_chinh": a_chinh,
            "ATWI_max_ban_kinh_do_nhay": a_nhay,
            "chenh_lech_diem_phan_tram": round(a_nhay - a_chinh, 2),
            "ATWI_max_chua_kep_ban_kinh_chinh": a_tho_chinh,
            "ATWI_max_chua_kep_ban_kinh_do_nhay": dn.get("ATWI_max_chua_kep", 0.0),
            "ATWI_mean_ban_kinh_chinh": chinh["ATWI_mean"] if chinh else 0.0,
            "ATWI_mean_ban_kinh_do_nhay": dn.get("ATWI_mean", 0.0),
            "can_xac_nhan": True,
            "ly_do": "khong co da giac CTR that cho san nay trong repo — ca hai "
                     "con so deu dung vong tron thay the quanh ARP",
        })
    if dong_do_nhay:
        p4 = thu_muc / "atwi_do_nhay_ban_kinh_ctr.csv"
        with open(p4, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(dong_do_nhay[0]))
            w.writeheader()
            w.writerows(dong_do_nhay)
        tep_ra.append(str(p4))

    return {"tom_tat": dong_tom_tat, "chuoi": dong_chuoi, "thanh_phan": tp,
            "do_nhay": dong_do_nhay, "tep": tep_ra}


def tao_vet_bay_thu_nghiem(duong_dan: str, seed: int = 20261226) -> str:
    """Sinh mot vet bay tong hop NHO de kiem thu khi khong co .track.json that.

    Dat tau bay tai cac toa do THAT (ARP cua san bay trong
    vatm_aerodromes.geojson) nen phep gan co so la kiem duoc, khong phai toa
    do bia. Seed co dinh -> tai lap duoc tren moi may.
    """
    import random

    rnd = random.Random(seed)
    dat_goc()
    arp = nap_arp()
    vet: dict[str, list[list[float]]] = {}
    ke_hoach = [("VVTS", 1200.0, 3), ("VVNB", 1500.0, 3), ("VVDN", 2000.0, 2),
                ("VVPQ", 1800.0, 2)]
    i = 0
    for icao, alt, so in ke_hoach:
        if icao not in arp:
            continue
        la, lo = arp[icao]
        for k in range(so):
            i += 1
            acid = f"TST{i:03d}"
            mau = []
            for s in range(0, 1800, 20):
                f = s / 1800.0
                mau.append([float(s),
                            la + (f - 0.5) * 0.12 + rnd.uniform(-0.002, 0.002),
                            lo + (k - 1) * 0.02 + rnd.uniform(-0.002, 0.002),
                            alt + f * 1500.0, 220.0, 90.0])
            vet[acid] = mau
    # Hai tau bay o muc bay duong dai de cham vao phan khu ACC
    for icao, fl in (("VVNB", 35000.0), ("VVTS", 35000.0)):
        if icao not in arp:
            continue
        la, lo = arp[icao]
        i += 1
        vet[f"TST{i:03d}"] = [[float(s), la + s / 1800.0 * 0.8, lo + s / 1800.0 * 0.4,
                               fl, 450.0, 45.0] for s in range(0, 1800, 20)]

    # Mot tau bay trong VUNG TIEP CAN (TMA) cua moi san co vi tri APP: cach ARP
    # 20 NM (ngoai CTR cua Tan Son Nhat / Phu Quoc / Cam Ranh) va o 8000 ft
    # (tren tran CTR, duoi tran TMA). Khong co nhung mau nay thi vet bay thu
    # nghiem khong chung minh duoc <ICAO>-APP tinh duoc.
    for icao in ("VVTS", "VVNB", "VVCR", "VVPQ"):
        if icao not in arp:
            continue
        la, lo = arp[icao]
        i += 1
        vet[f"TST{i:03d}"] = [
            [float(s), la + 20.0 / 60.0, lo + rnd.uniform(-0.01, 0.01),
             8000.0 + s / 1800.0 * 500.0, 250.0, 180.0]
            for s in range(0, 1800, 20)]

    # Hai tau bay cho MOI san dung vong tron thay the, dat o hai khoang cach
    # khac nhau so voi ARP:
    #   -  9 NM: NGOAI diem chuyen giao 8 NM nhung TRONG vong tron thay the
    #            10 NM — tuc phan thuoc PHAN KHU TIEP CAN (`<ICAO>-APP`).
    #            Truoc ban sua 27/12/2026 day la "vanh khan 8-10 NM", vung duy
    #            nhat con lai sau khi phep cat bi ap NGUOC CHIEU; nay phan trong
    #            8 NM thuoc dai kiem soat tai san chu khong bi vut di nua.
    #   - 12 NM: NGOAI vong 10 NM nhung TRONG vong 16,2 NM — lam phep do do
    #            nhay ban kinh co so lieu doi chieu, thay vi lap luan suong.
    for icao in SAN_THAY_THE:
        if icao not in arp:
            continue
        la, lo = arp[icao]
        for d_nm in (9.0, 12.0):
            i += 1
            vet[f"TST{i:03d}"] = [
                [float(s), la + d_nm / 60.0, lo + rnd.uniform(-0.01, 0.01),
                 3000.0 + s / 1800.0 * 1000.0, 200.0, 180.0]
                for s in range(0, 1800, 20)]
    Path(duong_dan).parent.mkdir(parents=True, exist_ok=True)
    Path(duong_dan).write_text(json.dumps(vet), encoding="utf-8")
    return duong_dan


def bo_phan_tich() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="tinh_atwi_moi_co_so.py",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--track", help="tep <ten>.track.json do bo chay headless sinh")
    p.add_argument("--thoi-diem-goc", dest="thoi_diem_goc",
                   help="thoi diem UTC ung voi t=0, dang ISO (vi du "
                        "2026-06-05T07:30:00Z). Khong co thi thu suy tu ten tep.")
    p.add_argument("--cua-so", dest="cua_so", type=float, default=300.0,
                   help="do dai cua so phan tich, giay (mac dinh 300)")
    p.add_argument("--model", help="id mo hinh ATWI (mac dinh: mo hinh dau tien "
                                   "trong atwi_models.json)")
    # MAC DINH BAT ke tu 29/12/2026. Truoc do TAT vi tuong "tach co so ra ma
    # tong tai lai TANG la sai". Da do va ket luan nguoc lai: tang la DUNG — xem
    # `hanh_vi_ham_san_pham_can_biet`. Tat thi `pos-*-app-arr-ec` va
    # `pos-*-app-tmc-ec` ra SO Y HET NHAU, vi moi vi tri cua mot don vi dung
    # chung mot chuoi dem tac vu (atwi_analyzer.py:313) ma hai vi tri nay khai
    # taskCodes giong het nhau.
    #
    # CHU Y: mac dinh cua HAM `gan_co_so()` van la False. Doi o day chu khong
    # doi o do la co y — cac bai test goi thang ham de ghim hanh vi KHONG tach
    # (vi du `mau["VVTS-APP"]` co 180 mau), doi chu ky ham la lam hong chung ma
    # khong lien quan gi den quyet dinh nay.
    p.add_argument("--tach-phan-khu-app", dest="tach_phan_khu_app",
                   action="store_true", default=True,
                   help="Tach VVNB-APP va VVTS-APP thanh phan khu TMC/ARR theo "
                        "app_tmc_arr_rules_vvts_vvnb.json. MAC DINH BAT ke tu "
                        "29/12/2026.")
    p.add_argument("--khong-tach-phan-khu-app", dest="tach_phan_khu_app",
                   action="store_false",
                   help="Tro ve hanh vi cu: KHONG tach, khoa don vi la "
                        "`VVTS-APP`/`VVNB-APP`. Can cai nay de TAI LAP bao cao "
                        "thang 11/2026 — ban do sinh truoc khi lat mac dinh.")
    p.add_argument("--thu-muc-ket-qua", dest="thu_muc_ket_qua",
                   default=THU_MUC_KET_QUA_MD,
                   help=f"thu muc xuat CSV/JSON (mac dinh {THU_MUC_KET_QUA_MD})")
    # MAC DINH la '20261221' ke tu 26/12/2026: du an da chuyen han sang bo du
    # lieu vung troi chinh thuc 21/12/2026 (xem docs/KMZ_VUNGTROI_20261221_
    # KIEM_KE.md). De mac dinh la 'cu' thi mot lenh KHONG co co nay se lang le
    # sinh bao cao tren nguon cu — dung cai bay da lam bao cao bi ghi de bang
    # so lieu nguon cu ngay 26/12/2026.
    p.add_argument("--bo-vung-troi", dest="bo_vung_troi",
                   choices=("cu", "20261221"), default="20261221",
                   help="bo du lieu vung troi: '20261221' (MAC DINH) = bo KMZ "
                        "chinh thuc 21/12/2026 (ctr_tma_chuan.geojson + "
                        "acc_sectors_unified_20261221.geojson); 'cu' = "
                        "vietnam_tma_app_control_areas.geojson + "
                        "acc_sectors_unified.geojson, CHI de do truoc/sau")
    p.add_argument("--nguon-ctr", dest="nguon_ctr", choices=("chinh", "gop"),
                   default="chinh",
                   help="'chinh' = chi vietnam_tma_app_control_areas.geojson; "
                        "'gop' = bu them da giac tu vatm_kmz/vatm_tma_ctr.geojson "
                        "(KMZ, khong co tran do cao, tu gan nhan Non-operational)")
    p.add_argument("--uu-tien", dest="uu_tien", choices=("ctr", "acc"), default="ctr",
                   help="thu tu uu tien vung khi mot mau nam trong nhieu vung: "
                        "'ctr' = CTR -> TMA -> phan khu ACC (mac dinh); 'acc' = "
                        "phan khu ACC -> CTR -> TMA")
    p.add_argument("--dich-vu-app", dest="dich_vu_app", default="TMA",
                   help="loai dich vu lay lam VUNG TIEP CAN, phan cach bang dau "
                        "phay, DICH VU DUNG TRUOC THANG khi hai da giac cung giai "
                        "ve mot san (mac dinh TMA). 'CTL,TMA' se cho VVDN-APP om "
                        "da giac 'Da Nang - CTL' (SFC-FL245, 103 NM, phu 5 san) "
                        "thay vi 'Da Nang - TMA' (8,1 NM) — dung de do do nhay.")
    p.add_argument("--cat-nm", dest="cat_nm", type=float, default=8.0,
                   help="trung tam tiep can tai san: diem chuyen giao APP -> TWR o "
                        "N NM cach them CHC (mac dinh 8). Ngoai vong nay ve "
                        "<ICAO>-APP, trong vong nay ve <ICAO>-TWR")
    p.add_argument("--phan-khu-tiep-can", dest="phan_khu_tiep_can",
                   help="danh sach ICAO ap dung diem chuyen giao 8 NM, phan cach "
                        "bang dau phay. Mac dinh: cac co so co "
                        "nhom='phan_khu_tiep_can' trong atwi_positions.json")
    p.add_argument("--ban-kinh-thay-the-nm", dest="ban_kinh_thay_the_nm",
                   type=float, default=BAN_KINH_CHOT_NM,
                   help=f"ban kinh vong tron thay the cho san KHONG co da giac "
                        f"CTR (mac dinh {BAN_KINH_CHOT_NM:g} — nguoi dung chot "
                        f"26/12/2026; 0 = khong dung vong tron thay the). Luon "
                        f"mang can_xac_nhan=true.")
    p.add_argument("--ban-kinh-do-nhay", dest="ban_kinh_do_nhay", type=float,
                   default=BAN_KINH_DO_NHAY_NM,
                   help=f"ban kinh thu hai de do DO NHAY cho dung cac san thay "
                        f"the (mac dinh {BAN_KINH_DO_NHAY_NM:g} = trung vi ban "
                        f"kinh tuong duong cua 15 CTR that; 0 = bo qua)")
    p.add_argument("--san-thay-the", dest="san_thay_the",
                   help=f"danh sach ICAO dung vong tron thay the, phan cach bang "
                        f"dau phay (mac dinh {','.join(SAN_THAY_THE)})")
    p.add_argument("--tran-thay-the-ft", dest="tran_thay_the_ft", type=float,
                   help="tran do cao cua vong tron thay the, ft (mac dinh: TRUNG "
                        "VI tran cua cac CTR that da nap)")
    p.add_argument("--nguong-ngang-nm", dest="nguong_ngang_nm", type=float,
                   help="phan cach ngang, NM. MAC DINH: doc tu cau hinh engine "
                        "(FTS Server/settings.cfg -> asas_pzr) qua "
                        "WebATM.training.separation, khong go tay.")
    p.add_argument("--nguong-doc-ft", dest="nguong_doc_ft", type=float,
                   help="phan cach doc, ft. MAC DINH: asas_pzh tu cau hinh engine.")
    p.add_argument("--tam-nhin-truoc-s", dest="tam_nhin_truoc_s", type=float,
                   help="tam nhin truoc cua phep du bao CPA, giay. MAC DINH: "
                        "asas_dtlookahead tu cau hinh engine.")
    p.add_argument("--tai-kich-hoat-s", dest="tai_kich_hoat_s", type=float,
                   help="chong rung du bao: mot cap tau bay phai im lang bao "
                        "nhieu giay moi duoc dem la su kien xung dot MOI. MAC "
                        "DINH: bang tam nhin truoc cua chuan phan cach.")
    p.add_argument("--nguong-leo-ha-fpm", dest="nguong_leo_ha_fpm", type=float,
                   default=300.0,
                   help="nguong phan loai leo/ha, ft/phut (mac dinh 300 — THAM SO, "
                        "khong phai so do, duoc gan can_xac_nhan trong ket qua)")
    p.add_argument("--nguong-doi-huong-deg", dest="nguong_doi_huong_deg", type=float,
                   default=15.0, help="proxy VECTOR_OR_DIRECT (mac dinh 15 do)")
    p.add_argument("--nguong-doi-cao-ft", dest="nguong_doi_cao_ft", type=float,
                   default=500.0, help="proxy ALTITUDE_CHANGE (mac dinh 500 ft)")
    p.add_argument("--nguong-doi-toc-kt", dest="nguong_doi_toc_kt", type=float,
                   default=15.0, help="proxy SPEED_CONTROL (mac dinh 15 kt)")
    p.add_argument("--hiep-dong-truoc-s", dest="hiep_dong_truoc_s", type=float,
                   default=0.0,
                   help="dich MOI su kien hiep dong SOM di N giay so voi moc "
                        "tau bay cat ranh gioi (mac dinh 0 = giu nguyen hanh vi "
                        "hien tai). KSVKL hiep dong TRUOC khi ban giao, nhung "
                        "thoi diem that khong co trong vet bay — day la THAM SO "
                        "DO DO NHAY, khong phai phep do. Su kien bi dich ra "
                        "ngoai pham vi ban ghi se bi CAT va dem lai (xem "
                        "do_nhay_hiep_dong trong atwi_chi_so_thanh_phan.json).")
    p.add_argument("--khong-suy-dien-lenh", dest="khong_suy_dien_lenh",
                   action="store_true",
                   help="khong sinh command_log -> chi con tac vu giam sat va "
                        "xung dot (so lieu 'tinh khiet' nhat)")
    p.add_argument("--khong-phat-hien-tiem-can", dest="khong_phat_hien_tiem_can",
                   action="store_true", help="khong sinh conflict_log")
    p.add_argument("--khong-gan-tma", dest="khong_gan_tma", action="store_true",
                   help="CHI DE DO CHENH LECH: tai dung hanh vi SAI truoc "
                        "26/12/2026 — khong gan vung TMA cho ai ca, nen cac vi "
                        "tri APP tinh thieu con phan khu ACC tinh thua. KHONG "
                        "dung de bao cao.")
    p.add_argument("--chi", help="chi tinh cac co so nay (vi du VVTS,VVHN-1)")
    p.add_argument("--xoa-ban-ghi", dest="xoa_ban_ghi", action="store_true",
                   help="xoa ban ghi trung gian trong simulation_results sau khi tinh")
    p.add_argument("--giu-ban-ghi-cu", dest="giu_ban_ghi_cu", action="store_true",
                   help="khong xoa cac ban ghi do chinh cong cu nay sinh o lan "
                        "chay truoc (mac dinh la xoa, de khong chat dia). Chi dong "
                        "vao thu muc co coSoFTS.sinhBoi tro ve dung tep nay.")
    p.add_argument("--tao-vet-bay-thu-nghiem", dest="tao_thu_nghiem",
                   help="sinh mot vet bay tong hop nho ra duong dan nay roi thoat")
    p.add_argument("--seed", type=int, default=20261226,
                   help="seed cho vet bay tong hop (mac dinh 20261226)")
    return p


def main(argv=None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    args = bo_phan_tich().parse_args(argv)
    if args.tao_thu_nghiem:
        print(f"Da ghi vet bay tong hop: "
              f"{tao_vet_bay_thu_nghiem(args.tao_thu_nghiem, args.seed)}")
        return 0
    if not args.track:
        bo_phan_tich().print_usage()
        print("\nThieu --track (hoac --tao-vet-bay-thu-nghiem).")
        return 2

    ra = chay(args)
    tp = ra["thanh_phan"]
    print(f"\nVet bay      : {args.track}")
    print(f"Mo hinh ATWI : {tp['mo_hinh_ATWI']['id']} "
          f"(approvedForKpi={tp['mo_hinh_ATWI']['approvedForKpi']})")
    print(f"Co so tinh duoc    : {len(ra['tom_tat'])}")
    print(f"Co so KHONG tinh duoc: {len(tp['khong_tinh_duoc'])}")
    bb = tp["bat_bien_so_mau"]
    print(f"Mau: dau vao {bb['tong_mau_dau_vao']:,} | da gan "
          f"{bb['tong_mau_da_gan_cho_don_vi_la']:,} | cat 8 NM "
          f"{bb['mau_bi_cat_8nm']:,} | ngoai moi co so "
          f"{bb['mau_ngoai_moi_co_so']:,} -> bat bien "
          f"{'DAT' if bb['dat'] else 'TRUOT'}")
    print(f"     theo vung: CTR {bb['mau_vung_CTR']:,} | TMA "
          f"{bb['mau_vung_TMA']:,} | phan khu ACC {bb['mau_vung_phan_khu_ACC']:,}")
    hd = tp["do_nhay_hiep_dong"]
    print(f"Hiep dong    : dich som {hd['hiep_dong_truoc_s']:g} s | su kien "
          f"{hd['tong_su_kien_truoc_khi_dich']:,} -> giu "
          f"{hd['so_su_kien_giu_lai']:,} | roi ngoai ban ghi "
          f"{hd['so_su_kien_roi_ngoai_ban_ghi']:,} "
          f"({hd['ty_le_roi_ngoai'] * 100:.3f} %)")
    vt = tp["vung_tiep_can_TMA"]
    print(f"Vung tiep can: gan duoc {len(vt['da_gan'])} "
          f"({', '.join(sorted(vt['da_gan']))}) | bo qua {len(vt['bo_qua'])} | "
          f"san co APP nhung thieu TMA: "
          f"{', '.join(vt['san_co_vi_tri_APP_nhung_khong_co_TMA']) or 'khong co'}")
    print("\n{:<12} {:<14} {:>6} {:>8} {:>8} {:>8} {:>10}  {:<9} {}".format(
        "don_vi", "loai", "KSVKL", "mean%", "p95%", "max%", "max_tho%",
        "muc_tai", "gio_dinh_VN"))
    for r in ra["tom_tat"]:
        print("{:<12} {:<14} {:>6} {:>8} {:>8} {:>8} {:>10}  {:<9} {}".format(
            r["don_vi"], r["loai"], r["so_KSVKL"], r["ATWI_mean"],
            r["ATWI_p95"], r["ATWI_max"], r["ATWI_max_chua_kep"],
            r["muc_tai"], r["gio_dinh_VN"]))
    if ra["do_nhay"]:
        r0 = ra["do_nhay"][0]
        print("\nDO NHAY BAN KINH CTR (chi cac san KHONG co da giac CTR that "
              "— ca hai con so deu can_xac_nhan=true):")
        print("{:<8} {:>10} {:>12} {:>12}  {}".format(
            "don_vi", f"{r0['ban_kinh_chinh_NM']:g}NM%",
            f"{r0['ban_kinh_do_nhay_NM']:g}NM%", "chenh_lech", "ghi chu"))
        for r in ra["do_nhay"]:
            print("{:<8} {:>10} {:>12} {:>12}  {}".format(
                r["don_vi"], r["ATWI_max_ban_kinh_chinh"],
                r["ATWI_max_ban_kinh_do_nhay"], r["chenh_lech_diem_phan_tram"],
                f"{r['so_mau_ban_kinh_chinh']} -> "
                f"{r['so_mau_ban_kinh_do_nhay']} mau"))
    if tp["khong_tinh_duoc"]:
        print("\nKHONG TINH DUOC:")
        for r in tp["khong_tinh_duoc"]:
            print(f"  {r['don_vi']:<12} {r['ly_do']}")
    for c in tp["canh_bao"]:
        print(f"\n[CANH BAO] {c}")
    print("\nDa ghi:")
    for t in ra["tep"]:
        print(f"  {t}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
