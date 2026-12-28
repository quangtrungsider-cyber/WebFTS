"""Bo phat hien xung dot co LOC BAO GIA — thay `StateBased` qua `CDMETHOD`.

VAN DE (nguoi dung bao 28/12/2026, kem anh man hinh kich ban TSN/LT): panel
CONFLICTS bao tau bay dang tiep can xung dot voi tau bay DANG DO/LAN o mat dat,
TCPA 150-250 s. Bo dem tren HUD vi vay doi len sai ban chat khai thac.

GOC RE: `traffic/asas/statebased.py` thuan HINH HOC — no khong he biet khai
niem "mat dat". Khai niem do CO trong du an nhung o cho khac
(`traffic_view.py:39`, dung boi `app_controller.py` va `safety_net.py`), con bo
dem HUD thi doc thang tu loi nen khong duoc loc.

CACH SUA — KHONG DUNG MOT TEP LOI NAO:
`ConflictDetection` khai `replaceable=True` (detection.py:14) va BlueSky co lenh
`CDMETHOD` (detection.py:93) de chon bo phat hien. Vi vay chi can dang ky mot
lop con o day. `detection.py::update()` dung lai `confpairs_unique` tu chinh
`detect()` MOI NHIP, nen:
  - bo dem HUD tu dong phan anh ket qua da loc;
  - yeu cau "tau bay cham banh thi xoa canh bao dang treo" duoc thoa TU NHIEN —
    tau bay thanh mat dat la bien khoi tap hien hanh o nhip ke tiep.
Ca hai deu co test rieng chu khong tin suy luan.

BO CUC TEP: logic loc la HAM THUAN tren du lieu thuong (`phan_loai`), lop
`WebftsCD` chi la lop noi mong. Nho vay test chay duoc ma khong can dung engine
— va engine dang giu cong 11000/11001 phuc vu ban chay that nen khong the
dung song song.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from safety_net_config import MAC_DINH, CauHinhSafetyNet

MS_SANG_KT = 1.9438445
M_SANG_FT = 1.0 / 0.3048
NM_SANG_M = 1852.0

# Nhan phan loai cho tung cap.
GIU = "airborne"                 # giu nguyen, tinh vao Conflicts/Intrusions
BO_MAT_DAT = "bo_mat_dat"        # §3.1 — it nhat mot tau bay o mat dat
BO_DUOI_NGUONG = "bo_duoi_nguong"  # §3.2 — duoi nguong kich hoat STCA
BO_PHEU_CHOT = "bo_pheu_chot"    # §3.2 — pheu uc che tiep can chot
BO_SONG_SONG = "bo_song_song"    # §3.3 — hai CHC song song, tiep can on dinh
RUNWAY = "runway"                # §3.4 — xung dot duong CHC (RIMCAS), ghi rieng


@dataclass
class TrangThai:
    """Trang thai mot tau bay, da quy doi san ve don vi hang khong.

    `alt_agl_ft = None` nghia la KHONG BIET cao do san — khong phai bang 0.
    Xem `airport_elev.SoTraCaoDo.agl_ft`.
    """
    ma: str
    lat: float = 0.0
    lon: float = 0.0
    alt_agl_ft: float | None = None
    gs_kt: float = 0.0
    #: Pha bay neu he thong biet (vd `flight_state.Pha`). Uu tien hon dong hoc.
    pha: str | None = None
    #: Duong CHC dich va hinh hoc tiep can chot, neu xac dinh duoc.
    rwy: str | None = None
    cach_nguong_nm: float | None = None
    lech_truc_nm: float | None = None
    lech_huong_deg: float | None = None
    #: Dang nam trong hop duong CHC nao. CHAP NHAN ca chuoi ("25L") lan tap
    #: ({"25L", "07R"}) — xem `cung_duong_chc`.
    trong_hop_chc: object | None = None


#: Pha bay coi la O MAT DAT. Lay tu `flight_state.Pha` — ten tieng Viet khong
#: dau la quy uoc cua plugin nay. CHO_CAT_CANH = dang cho tai diem cho.
PHA_MAT_DAT = frozenset({"CHO_CAT_CANH", "PARKED", "PUSHBACK", "TAXI",
                         "LINEUP", "ROLLOUT", "ON_GROUND"})


def cung_duong_chc(rwy: str | None, hop: object | None) -> bool:
    """`rwy` co nam trong `hop` khong — `hop` la chuoi hoac tap so hieu.

    PHAI dung ham nay thay vi so bang `==`: mot tau bay da qua nguong 25L nam
    trong hop cua 07R, vi 25L va 07R la HAI DAU CUA CUNG MOT DUONG. So bang
    `==` thi phep kiem xam nhap duong CHC truot va bo sot canh bao — da do
    duoc bang toa do that cua VVTS, 28/12/2026.
    """
    if rwy is None or hop is None:
        return False
    if isinstance(hop, str):
        return rwy == hop
    return rwy in hop


def o_mat_dat(t: TrangThai, cfg: CauHinhSafetyNet = MAC_DINH) -> bool:
    """§3.1 — tau bay co dang o mat dat khong.

    Uu tien PHA BAY neu he thong biet; nguoc lai dung dong hoc du phong: phai
    DONG THOI duoi `on_ground_max_agl_ft` VA duoi `on_ground_max_gs_kt`.

    Hai dieu kien phai dong thoi: chi mot minh do cao thi tau bay vua roi mat
    duong o 150 ft, 160 kt cung bi coi la mat dat va mat canh bao that.

    `alt_agl_ft is None` (chua biet cao do san) thi KHONG the ket luan bang do
    cao — luc do chi con toc do, va mot minh toc do thi khong du: tra ve False
    (tuc van kiem tra xung dot) la lua chon AN TOAN HON, vi bo sot canh bao
    nguy hiem hon bao thua.
    """
    if t.pha and t.pha.upper() in PHA_MAT_DAT:
        return True
    if t.alt_agl_ft is None:
        return False
    return t.alt_agl_ft < cfg.on_ground_max_agl_ft and t.gs_kt < cfg.on_ground_max_gs_kt


def _chenh_huong(a: float, b: float) -> float:
    """Lech goc tuyet doi, luon trong [0, 180]."""
    return abs((a - b + 180.0) % 360.0 - 180.0)


def tiep_can_chot_on_dinh(t: TrangThai, cfg: CauHinhSafetyNet = MAC_DINH) -> bool:
    """§3.3 — dang tiep can chot ON DINH tren truc mot duong CHC cu the."""
    return (t.rwy is not None
            and t.lech_huong_deg is not None
            and t.lech_truc_nm is not None
            and t.lech_huong_deg <= cfg.parallel_max_track_dev_deg
            and abs(t.lech_truc_nm) <= cfg.parallel_max_offset_nm)


def trong_pheu_chot(t: TrangThai, cfg: CauHinhSafetyNet = MAC_DINH) -> bool:
    """§3.2 — nam trong pheu uc che tiep can chot cua duong CHC dich."""
    return (t.cach_nguong_nm is not None
            and t.alt_agl_ft is not None
            and t.cach_nguong_nm <= cfg.final_inhibition_dist_nm
            and t.alt_agl_ft < cfg.final_inhibition_max_agl_ft)


def phan_loai(a: TrangThai, b: TrangThai,
              cfg: CauHinhSafetyNet = MAC_DINH) -> str:
    """Phan loai MOT cap tau bay. Tra ve mot trong cac nhan o dau tep.

    THU TU XET la co y va khong duoc doi:
      1. Mat dat        — loai han khoi Airborne Safety Net (§3.1)
      2. Duong CHC      — truoc khi uc che, de con GHI NHAN duoc (§3.4)
      3. Duoi nguong    — §3.2
      4. Pheu chot      — §3.2
      5. CHC song song  — §3.3
    Dat buoc 2 truoc cac buoc uc che vi neu uc che truoc thi xung dot duong CHC
    bien mat luon, khong vao duoc kho `runway_conflicts`.
    """
    a_dat, b_dat = o_mat_dat(a, cfg), o_mat_dat(b, cfg)

    # --- 2. Luoi an toan duong CHC (RIMCAS) -------------------------------
    # Mot tau bay tiep can chot rat gan nguong, trong khi tau bay KIA con nam
    # trong hop duong CHC cua DUNG duong do.
    if cfg.enable_runway_incursion_net:
        for x, y in ((a, b), (b, a)):
            if (x.rwy is not None and cung_duong_chc(x.rwy, y.trong_hop_chc)
                    and x.cach_nguong_nm is not None
                    and (x.cach_nguong_nm <= cfg.runway_incursion_dist_nm
                         or (x.alt_agl_ft is not None
                             and x.alt_agl_ft < cfg.runway_incursion_max_agl_ft))):
                return RUNWAY

    # --- 1. Mat dat -------------------------------------------------------
    if a_dat or b_dat:
        return BO_MAT_DAT

    # --- 5. CHC song song (xet TRUOC nguong do cao) -----------------------
    # Hai tau bay tiep can on dinh tren hai duong song song deu dang o thap, se
    # bi buoc 3 bat het neu khong xet truoc. Ca hai phai CUNG tiep can chot,
    # tren HAI duong KHAC NHAU, va chua lech truc qua gioi han.
    if (cfg.enable_parallel_rwy_exception
            and a.rwy is not None and b.rwy is not None and a.rwy != b.rwy
            and tiep_can_chot_on_dinh(a, cfg) and tiep_can_chot_on_dinh(b, cfg)):
        return BO_SONG_SONG

    # --- 4. Pheu uc che tiep can chot -------------------------------------
    # Mot tau bay trong pheu, tau bay kia dang di chuyen o khu vuc san bay
    # (toc do thap) hoac chay da tren duong CHC KHAC.
    for x, y in ((a, b), (b, a)):
        if trong_pheu_chot(x, cfg) and (
                y.trong_hop_chc is not None
                or (y.alt_agl_ft is not None
                    and y.alt_agl_ft < cfg.final_inhibition_max_agl_ft
                    and y.rwy != x.rwy)):
            return BO_PHEU_CHOT

    # --- 3. Nguong kich hoat STCA -----------------------------------------
    # KHONG uc che neu hai tau bay NOI DUOI tren CUNG mot duong CHC — do la
    # tinh huong giam cu ly that tren chot, phai bao.
    cung_truc = (a.rwy is not None and a.rwy == b.rwy)
    if not cung_truc:
        for t in (a, b):
            if t.alt_agl_ft is not None and t.alt_agl_ft < cfg.stca_min_alt_agl_ft:
                return BO_DUOI_NGUONG

    return GIU


# ===========================================================================
# Lop noi voi engine. Giu mong nhat co the.
# ===========================================================================
def _dang_ky():
    """Dang ky `WebftsCD` voi BlueSky. Goi tu `entry.py` luc nap plugin.

    Nhap BlueSky BEN TRONG ham de tep nay con `import` duoc trong test ma
    khong keo ca engine theo.
    """
    from bluesky.traffic.asas import StateBased

    class WebftsCD(StateBased):
        """StateBased + bo loc bao gia. Ten lenh: `CDMETHOD WEBFTSCD`."""

        def __init__(self):
            super().__init__()
            self.cfg = MAC_DINH
            #: Xung dot duong CHC cua nhip hien tai — KHONG cong vao bo dem.
            self.runway_conflicts: list[tuple[str, str]] = []
            self._tra_cao_do = None
            self._hinh_hoc = None

        def detect(self, ownship, intruder, rpz, hpz, dtlookahead):
            cap, los, inconf, tcpamax, qdr, dist, dcpa, tcpa, tinconf = \
                super().detect(ownship, intruder, rpz, hpz, dtlookahead)
            if not len(cap):
                self.runway_conflicts = []
                return cap, los, inconf, tcpamax, qdr, dist, dcpa, tcpa, tinconf

            tt = self._trang_thai(ownship)
            giu_idx, rwy = [], []
            for i, (x, y) in enumerate(cap):
                nhan = phan_loai(tt.get(x, TrangThai(x)), tt.get(y, TrangThai(y)),
                                 self.cfg)
                if nhan == GIU:
                    giu_idx.append(i)
                elif nhan == RUNWAY:
                    rwy.append((x, y))
            self.runway_conflicts = rwy

            import numpy as np
            cap_moi = [cap[i] for i in giu_idx]
            m = np.array(giu_idx, dtype=int)
            # `inconf`/`tcpamax` dung lai TU CAP CON LAI — khong giu ban cu,
            # neu khong tau bay da duoc loc van sang do tren man hinh.
            inconf_moi = np.zeros(ownship.ntraf, dtype=bool)
            tcpa_moi = np.zeros(ownship.ntraf, dtype=float)
            chi_so = {c: k for k, c in enumerate(ownship.id)}
            for k, i in enumerate(giu_idx):
                j = chi_so.get(cap[i][0])
                if j is not None:
                    inconf_moi[j] = True
                    tcpa_moi[j] = max(tcpa_moi[j], float(tcpa[i]))
            los_moi = [p for p in los
                       if phan_loai(tt.get(p[0], TrangThai(p[0])),
                                    tt.get(p[1], TrangThai(p[1])),
                                    self.cfg) == GIU]
            lay = (lambda v: v[m] if len(m) else v[:0])
            return (cap_moi, los_moi, inconf_moi, tcpa_moi,
                    lay(qdr), lay(dist), lay(dcpa), lay(tcpa), lay(tinconf))

        def _trang_thai(self, ownship) -> dict[str, TrangThai]:
            """Dung trang thai tung tau bay tu `bs.traf`."""
            if self._tra_cao_do is None:
                from airport_elev import SoTraCaoDo
                from runway_geom import HinhHocCHC
                self._tra_cao_do = SoTraCaoDo()
                self._hinh_hoc = HinhHocCHC()
            ra = {}
            for i, ma in enumerate(ownship.id):
                lat, lon = float(ownship.lat[i]), float(ownship.lon[i])
                msl_ft = float(ownship.alt[i]) * M_SANG_FT
                huong = float(ownship.trk[i]) if hasattr(ownship, "trk") else 0.0
                t = TrangThai(
                    ma=ma, lat=lat, lon=lon,
                    alt_agl_ft=self._tra_cao_do.agl_ft(lat, lon, msl_ft),
                    gs_kt=float(ownship.gs[i]) * MS_SANG_KT,
                )
                # Hinh hoc duong CHC — day la phan bat §3.2/§3.3/§3.4. Thieu no
                # thi ba muc do chi nam tren giay: cac truong deu None nen moi
                # nhanh deu khong vao.
                g = self._hinh_hoc.gan_truc_tiep_can(lat, lon, huong)
                if g is not None:
                    t.rwy, t.cach_nguong_nm, t.lech_truc_nm, t.lech_huong_deg = g
                hop = self._hinh_hoc.trong_hop(
                    lat, lon, self.cfg.runway_box_half_width_m,
                    self.cfg.runway_box_length_m)
                t.trong_hop_chc = hop or None
                ra[ma] = t
            return ra

    WebftsCD.select()
    return WebftsCD
