"""Kiểm lớp tránh vùng cho tàu bay ĐI / QUÁ CẢNH (`transit_avoid`) ở mức mô-đun.

    python -m pytest tests/test_webfts_atc_transit_avoid.py -q

Cùng lối chia với `test_webfts_atc_orbit.py`: ở đây chốt **luật ra quyết định**
bằng một `ctl` giả — ai bị bỏ qua, cổng nào chặn, TC-20 áp ở đâu, lấy đoạn sắp
bay từ nguồn nào. Phần đo HỆ QUẢ trên engine thật (cự ly nhỏ nhất tới tâm ổ mây
trước/sau khi có lớp này, và đối chứng tàu ĐẾN không đổi) nằm ở mục
"TRÁNH VÙNG CHO TÀU BAY ĐI VÀ QUÁ CẢNH" trong `test_webfts_atc_control.py`.

Vì sao phải có cả hai: lượt chạy engine trả lời "có tránh được không", nhưng nó
KHÔNG phân biệt được "không can thiệp vì cổng độ cao chặn đúng" với "không can
thiệp vì lớp này chưa bao giờ chạy". Những bài dưới đây phân biệt.
"""
from __future__ import annotations

import math
import os
import sys

import pytest

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_FTS = os.path.join(_REPO, "FTS Server")
if _FTS not in sys.path:
    sys.path.insert(0, _FTS)

from bluesky.plugins.webfts_atc import traffic_view as tv  # noqa: E402
from bluesky.plugins.webfts_atc.control_params import (  # noqa: E402
    KHONG_VECTOR_TRONG_NM,
)
from bluesky.plugins.webfts_atc.hazard_manager import (  # noqa: E402
    BUFFER_CB_NM,
    SoVungNguyHiem,
)
from bluesky.plugins.webfts_atc.reroute_solver import BoGiaiDinhTuyen  # noqa: E402
from bluesky.plugins.webfts_atc.transit_avoid import (  # noqa: E402
    ALT_CAN_THIEP_TOI_THIEU_FT,
    BAN_KINH_TC20_NM,
    GIU_TRANH_TOI_THIEU_S,
    NHIN_TRUOC_CHIEU_TOI_DA_NM,
    NHIN_TRUOC_CHIEU_TOI_THIEU_NM,
    NHIN_TRUOC_S,
    BoTranhVungNgoaiLuongDen,
    trong_khu_tiep_can,
)

#: Ổ mây dùng chung cho cả tệp: tâm, bán kính, dải cao.
CB_TAM = (10.80, 107.60)
CB_R_NM = 8.0
CB_NGUONG_NM = CB_R_NM + BUFFER_CB_NM          # 13,0 NM
CB_TRAN_FL = 250.0
CB_SAN_FT = 2000.0


# ---------------------------------------------------------------------------
# Khung giả
# ---------------------------------------------------------------------------
class ChoGia:
    """`HoldingStack` tối giản — lớp tránh chỉ hỏi `dang_cho`."""

    def __init__(self, ds=()):
        self.ds = set(ds)

    def dang_cho(self, cs):
        return cs in self.ds


class CtlGia:
    """`AppController` tối giản: ghi lại lệnh thay vì phát xuống engine."""

    def __init__(self, so=None, truc=None, chan_tc20=False):
        self.vung_nguy_hiem = so if so is not None else SoVungNguyHiem()
        self.tranh_sua = BoGiaiDinhTuyen(self)
        self.cho = ChoGia()
        self.lenh: list[tuple] = []
        self._truc = truc
        self.chan_tc20 = chan_tc20
        self.hdg_hoi = []                       # mọi hướng đã hỏi TC-20
        self._tt: dict[str, tv.TauBay] = {}
        self.atc = None

    # -- những thứ lớp tránh gọi tới ----------------------------------------
    def truc(self):
        return self._truc

    def tt(self, cs):
        from bluesky.plugins.webfts_atc.command_gate import TrangThaiDieuHanh
        return self._tt.setdefault(cs, TrangThaiDieuHanh())

    def huong_an_toan(self, truc, tb, hdg):
        self.hdg_hoi.append(round(hdg, 1))
        return not self.chan_tc20

    def dat_hdg(self, t_sim, cs, deg, ly_do, khan=False, nhan=""):
        self.lenh.append(("HDG", cs, round(deg) % 360.0, nhan, ly_do))
        return True

    def phat(self, t_sim, cs, lenh, tham_so, ly_do, khan=False, nhan=""):
        self.lenh.append((lenh, cs, tham_so, nhan, ly_do))
        return True

    def gui_direct_lnav(self, t_sim, cs, ten_diem, ly_do, nhan=""):
        self.lenh.append(("DIRECT", cs, ten_diem, nhan, ly_do))
        self.lenh.append(("LNAV", cs, "ON", nhan, ""))
        return True

    # -- tiện ích cho test --------------------------------------------------
    def chi_lenh(self, ten):
        return [x for x in self.lenh if x[0] == ten]


class TrucGia:
    """Trục 23R đơn giản hoá: ngưỡng tại `nguong`, trục kéo dài ra hướng 054°."""

    ten = "23R"

    def __init__(self, nguong=(10.798, 107.054)):
        self.lat, self.lon = nguong
        self.huong_vao_deg = 234.07

    @property
    def truc_ra_deg(self):
        return (self.huong_vao_deg + 180.0) % 360.0

    def cu_ly_toi_nguong_nm(self, lat, lon):
        return tv.cu_ly_nm(self.lat, self.lon, lat, lon)

    def lech_nam_nm(self, lat, lon):
        d = self.cu_ly_toi_nguong_nm(lat, lon)
        brg = tv.phuong_vi_deg(self.lat, self.lon, lat, lon)
        return d * math.sin(math.radians(brg - self.truc_ra_deg))


def _so_co_may(tran_fl=CB_TRAN_FL, san_ft=CB_SAN_FT) -> SoVungNguyHiem:
    so = SoVungNguyHiem()
    so.them_cb("CB-01", CB_TAM[0], CB_TAM[1], CB_R_NM,
               tran_fl=tran_fl, san_ft=san_ft, t_sim=0.0)
    return so


def _tau(cs="VTX1", lat=10.80, lon=108.60, alt=20000.0, trk=270.0, gs=400.0,
         lo_diem=(), iactwp=0, lnav=True, vs=0.0):
    return tv.TauBay(
        callsign=cs, idx=0, loai_tb="A320", lat=lat, lon=lon, alt_ft=alt,
        hdg_deg=trk, trk_deg=trk, cas_kt=280.0, tas_kt=gs, gs_kt=gs, vs_fpm=vs,
        mtow_kg=78000.0, lnav=lnav, vnav=True, lo_diem=lo_diem, iactwp=iactwp,
    )


def _mach(*diem):
    """`(ten, lat, lon)` -> bộ lộ điểm đúng dạng `TauBay.lo_diem`."""
    return tuple((t, la, lo, 0.0, 0.0) for t, la, lo in diem)


#: Mạch QUÁ CẢNH đi xuyên tâm ổ mây: đích cách tâm 32 NM nên KHÔNG dính bẫy
#: "lộ điểm đích nằm trong vùng".
MACH_XUYEN = _mach(("WEST", 10.80, 107.06))


# ---------------------------------------------------------------------------
# Phạm vi TC-20
# ---------------------------------------------------------------------------
def test_tc20_chi_ap_o_phia_tiep_can_cua_nguong():
    """Sau ngưỡng (phía tàu ĐI) thì KHÔNG phải khu vực tiếp cận — xem đầu mô-đun."""
    truc = TrucGia()
    # 20 NM về phía tàu bay đến (hướng 054° từ ngưỡng) -> TRONG khu tiếp cận.
    den = _diem(truc, truc.truc_ra_deg, 20.0)
    assert trong_khu_tiep_can(truc, *den)
    # 20 NM về phía ngược lại (tàu ĐI vừa cất cánh) -> NGOÀI.
    di = _diem(truc, (truc.truc_ra_deg + 180.0) % 360.0, 20.0)
    assert not trong_khu_tiep_can(truc, *di)


def test_tc20_khong_ap_ngoai_ban_kinh():
    truc = TrucGia()
    xa = _diem(truc, truc.truc_ra_deg, BAN_KINH_TC20_NM + 5.0)
    assert not trong_khu_tiep_can(truc, *xa)
    gan = _diem(truc, truc.truc_ra_deg, BAN_KINH_TC20_NM - 5.0)
    assert trong_khu_tiep_can(truc, *gan)


def _diem(truc, phuong_vi, cu_ly_nm_):
    """Điểm cách ngưỡng `cu_ly_nm_` theo phương vị — phép chiếu phẳng địa phương."""
    k = math.cos(math.radians(truc.lat)) or 1e-9
    d = math.radians(phuong_vi)
    return (truc.lat + cu_ly_nm_ * math.cos(d) / 60.0,
            truc.lon + cu_ly_nm_ * math.sin(d) / 60.0 / k)


def test_tc20_duoc_hoi_khi_o_trong_khu_tiep_can():
    """Trong khu tiếp cận thì MỌI hướng ứng viên phải đi qua `huong_an_toan`."""
    truc = TrucGia()
    p = _diem(truc, truc.truc_ra_deg, 25.0)
    so = SoVungNguyHiem()
    # Ổ mây đặt ngay trên đoạn từ `p` ra tiếp 40 NM dọc trục.
    tam = _diem(truc, truc.truc_ra_deg, 45.0)
    so.them_cb("CB-01", tam[0], tam[1], CB_R_NM, tran_fl=CB_TRAN_FL,
               san_ft=CB_SAN_FT, t_sim=0.0)
    ctl = CtlGia(so=so, truc=truc)
    dich = _diem(truc, truc.truc_ra_deg, 70.0)
    tb = _tau(lat=p[0], lon=p[1], trk=truc.truc_ra_deg,
              lo_diem=_mach(("FAR", dich[0], dich[1])))
    ctl.tranh_di = BoTranhVungNgoaiLuongDen(ctl)
    ctl.tranh_di.chay(10.0, {tb.callsign: tb}, set(), set())
    assert ctl.hdg_hoi, "ở trong khu tiếp cận mà TC-20 không hề được hỏi"


def test_tc20_khong_duoc_hoi_khi_o_ngoai_khu_tiep_can():
    """Ngoài khu tiếp cận thì TC-20 không tham gia — nó là luật của khu vực đó."""
    ctl = CtlGia(so=_so_co_may(), truc=TrucGia())
    tb = _tau(lo_diem=MACH_XUYEN)
    BoTranhVungNgoaiLuongDen(ctl).chay(10.0, {tb.callsign: tb}, set(), set())
    assert ctl.chi_lenh("HDG"), "đoạn bay bị chặn mà không có lệnh tránh"
    assert not ctl.hdg_hoi, f"TC-20 bị áp ngoài khu vực của nó: {ctl.hdg_hoi}"


def test_tc20_bac_thi_khong_phat_lenh_va_ghi_ro_ly_do():
    """`huong_an_toan` bác thì KHÔNG vector, và phải nói rõ vì sao."""
    truc = TrucGia()
    p = _diem(truc, truc.truc_ra_deg, 25.0)
    tam = _diem(truc, truc.truc_ra_deg, 45.0)
    so = SoVungNguyHiem()
    so.them_cb("CB-01", tam[0], tam[1], CB_R_NM, tran_fl=CB_TRAN_FL,
               san_ft=CB_SAN_FT, t_sim=0.0)
    ctl = CtlGia(so=so, truc=truc, chan_tc20=True)
    dich = _diem(truc, truc.truc_ra_deg, 70.0)
    tb = _tau(lat=p[0], lon=p[1], trk=truc.truc_ra_deg,
              lo_diem=_mach(("FAR", dich[0], dich[1])))
    BoTranhVungNgoaiLuongDen(ctl).chay(10.0, {tb.callsign: tb}, set(), set())
    assert not ctl.chi_lenh("HDG")
    assert "TC-20" in ctl.tt(tb.callsign).ghi_chu.get("tranh_di_bo_qua", "")


# ---------------------------------------------------------------------------
# Hai cổng chặn: độ cao và cự ly tới ngưỡng
# ---------------------------------------------------------------------------
def test_cong_do_cao_chan_tau_vua_cat_canh_va_ghi_ro():
    """Dưới mực can thiệp thì KHÔNG bẻ hướng, nhưng phải ghi chẩn đoán.

    "Biết mà chưa làm được" phải phân biệt được với "không có vùng nào chặn" —
    cùng nguyên tắc với `tranh_sua_bo_qua` của lớp tàu ĐẾN.
    """
    ctl = CtlGia(so=_so_co_may(san_ft=0.0), truc=TrucGia())
    tb = _tau(alt=ALT_CAN_THIEP_TOI_THIEU_FT - 500.0, lo_diem=MACH_XUYEN, vs=2500.0)
    BoTranhVungNgoaiLuongDen(ctl).chay(10.0, {tb.callsign: tb}, set(), set())
    assert not ctl.lenh, f"đã bẻ hướng chiếc còn ở dưới mực can thiệp: {ctl.lenh}"
    ghi = ctl.tt(tb.callsign).ghi_chu.get("tranh_di_bo_qua", "")
    assert "mực can thiệp" in ghi, ghi


def test_cong_do_cao_mo_khi_da_leo_qua_muc():
    ctl = CtlGia(so=_so_co_may(san_ft=0.0), truc=TrucGia())
    tb = _tau(alt=ALT_CAN_THIEP_TOI_THIEU_FT + 500.0, lo_diem=MACH_XUYEN, vs=2500.0)
    BoTranhVungNgoaiLuongDen(ctl).chay(10.0, {tb.callsign: tb}, set(), set())
    assert ctl.chi_lenh("HDG"), "qua mực can thiệp rồi mà vẫn không tránh"


def test_cong_cu_ly_dung_lai_nguong_cua_lop_tau_den():
    """Trong `KHONG_VECTOR_TRONG_NM` tới ngưỡng thì KHÔNG vector — dùng lại
    đúng ngưỡng của lớp tàu ĐẾN, không đặt ra con số mới."""
    truc = TrucGia()
    # Đặt ổ mây và tàu bay sát ngưỡng, trên trục kéo dài NGƯỢC (phía tàu ĐI).
    nguoc = (truc.truc_ra_deg + 180.0) % 360.0
    p = _diem(truc, nguoc, KHONG_VECTOR_TRONG_NM - 2.0)
    tam = _diem(truc, nguoc, KHONG_VECTOR_TRONG_NM + 18.0)
    dich = _diem(truc, nguoc, KHONG_VECTOR_TRONG_NM + 48.0)
    so = SoVungNguyHiem()
    so.them_cb("CB-01", tam[0], tam[1], CB_R_NM, tran_fl=CB_TRAN_FL,
               san_ft=0.0, t_sim=0.0)
    ctl = CtlGia(so=so, truc=truc)
    tb = _tau(lat=p[0], lon=p[1], alt=6000.0, trk=nguoc,
              lo_diem=_mach(("OUT", dich[0], dich[1])))
    BoTranhVungNgoaiLuongDen(ctl).chay(10.0, {tb.callsign: tb}, set(), set())
    assert not ctl.lenh, ctl.lenh
    assert "tới ngưỡng" in ctl.tt(tb.callsign).ghi_chu.get("tranh_di_bo_qua", "")


# ---------------------------------------------------------------------------
# Ai bị bỏ qua
# ---------------------------------------------------------------------------
def test_bo_qua_tron_ven_luong_den():
    """Chiếc nằm trong luồng ĐẾN là của `delay_tiers._tranh_sua`, không phải của đây."""
    ctl = CtlGia(so=_so_co_may(), truc=TrucGia())
    tb = _tau(lo_diem=MACH_XUYEN)
    BoTranhVungNgoaiLuongDen(ctl).chay(
        10.0, {tb.callsign: tb}, {tb.callsign}, set()
    )
    assert not ctl.lenh, "đã chen vào chiếc thuộc luồng đến"


def test_bo_qua_chiec_da_duoc_xu_ly_trong_tick_nay():
    """`da_xu_ly` là hàng rào chống hai lệnh chồng nhau trong một tick."""
    ctl = CtlGia(so=_so_co_may(), truc=TrucGia())
    tb = _tau(lo_diem=MACH_XUYEN)
    BoTranhVungNgoaiLuongDen(ctl).chay(
        10.0, {tb.callsign: tb}, set(), {tb.callsign}
    )
    assert not ctl.lenh


def test_bo_qua_chiec_tren_mat_dat():
    ctl = CtlGia(so=_so_co_may(san_ft=0.0), truc=TrucGia())
    tb = _tau(alt=5.0, lo_diem=MACH_XUYEN)
    BoTranhVungNgoaiLuongDen(ctl).chay(10.0, {tb.callsign: tb}, set(), set())
    assert not ctl.lenh


def test_khong_vung_nao_bat_thi_khong_quet_gi():
    """Giữ opt-in: sổ vùng rỗng thì lớp này không được chạm vào ai."""
    ctl = CtlGia(so=SoVungNguyHiem(), truc=TrucGia())
    tb = _tau(lo_diem=MACH_XUYEN)
    assert BoTranhVungNgoaiLuongDen(ctl).chay(
        10.0, {tb.callsign: tb}, set(), set()
    ) == 0
    assert not ctl.lenh


# ---------------------------------------------------------------------------
# Dải cao độ của vùng
# ---------------------------------------------------------------------------
#: Sàn dùng riêng cho bài dải cao độ. Phải ĐẶT CAO HƠN
#: :data:`ALT_CAN_THIEP_TOI_THIEU_FT`, nếu không thì mẫu "ngay trên sàn" rơi vào
#: cổng chặn độ cao và bài đo nhầm sang cổng đó — đã dính đúng kiểu này một lần.
CB_SAN_CAO_FT = 5000.0


@pytest.mark.parametrize(
    ("alt_ft", "phai_tranh"),
    [
        (CB_SAN_CAO_FT - 500.0, False),        # dưới sàn
        (CB_SAN_CAO_FT + 500.0, True),         # trong dải, sát sàn
        (CB_TRAN_FL * 100.0 - 500.0, True),    # trong dải, sát trần
        (CB_TRAN_FL * 100.0 + 500.0, False),   # trên trần
    ],
)
def test_dai_cao_do_cua_o_may_duoc_ton_trong(alt_ft, phai_tranh):
    """Trên trần hoặc dưới sàn thì KHÔNG cần tránh, dù nằm đúng trên tâm."""
    ctl = CtlGia(so=_so_co_may(san_ft=CB_SAN_CAO_FT), truc=TrucGia())
    tb = _tau(alt=alt_ft, lo_diem=MACH_XUYEN)
    BoTranhVungNgoaiLuongDen(ctl).chay(10.0, {tb.callsign: tb}, set(), set())
    assert bool(ctl.chi_lenh("HDG")) is phai_tranh, (
        f"ở {alt_ft:.0f} ft (sàn {CB_SAN_CAO_FT:.0f} / trần "
        f"{CB_TRAN_FL * 100:.0f}) mà xử lý sai"
    )


# ---------------------------------------------------------------------------
# Nguồn của "đoạn sắp bay"
# ---------------------------------------------------------------------------
def test_dang_bam_mach_thi_lay_doan_tu_mach_khong_chieu_theo_huong():
    """Bám mạch thì MẠCH là sự thật — phép chiếu theo hướng phải không tham gia.

    Dựng đúng tình huống báo động giả: hướng tức thời chiếu thẳng vào ổ mây,
    nhưng chặng mạch phía trước rẽ đi chỗ khác.
    """
    ctl = CtlGia(so=_so_co_may(), truc=TrucGia())
    g = BoTranhVungNgoaiLuongDen(ctl)
    # Lộ điểm kế nằm ngay bên cạnh, về phía Nam — chặng này KHÔNG chạm ổ mây.
    tb = _tau(lat=CB_TAM[0] + 0.60, lon=CB_TAM[1], trk=180.0,
              lo_diem=_mach(("SE", CB_TAM[0] + 0.60, CB_TAM[1] + 0.60)))
    assert g.doan_sap_bay_bi_chan(tb) is None, (
        "đang bám mạch mà vẫn báo động theo hướng tức thời"
    )
    # Cùng vị trí/hướng nhưng LNAV TẮT -> phép chiếu mới vào cuộc và phát hiện.
    tb2 = _tau(lat=CB_TAM[0] + 0.60, lon=CB_TAM[1], trk=180.0, lnav=False,
               lo_diem=_mach(("SE", CB_TAM[0] + 0.60, CB_TAM[1] + 0.60)))
    chan = g.doan_sap_bay_bi_chan(tb2)
    assert chan is not None and chan[3] == "chieu", chan


def test_quang_chieu_quy_tu_thoi_gian_va_bi_chan_hai_dau():
    """Quãng chiếu = GS × :data:`NHIN_TRUOC_S`, chặn trong dải cho phép."""
    g = BoTranhVungNgoaiLuongDen(CtlGia())
    assert g.quang_chieu_nm(_tau(gs=450.0)) == pytest.approx(
        450.0 * NHIN_TRUOC_S / 3600.0, abs=0.01
    )
    assert g.quang_chieu_nm(_tau(gs=0.0)) >= NHIN_TRUOC_CHIEU_TOI_THIEU_NM
    assert g.quang_chieu_nm(_tau(gs=5000.0)) == NHIN_TRUOC_CHIEU_TOI_DA_NM


def test_khong_co_lo_trinh_thi_van_tranh_duoc_bang_phep_chieu():
    """Tàu bay KHÔNG có lộ trình nào vẫn phải được tránh — đây là lý do có nguồn 2.

    Đặt cách tâm 23,6 NM để ổ mây nằm TRONG quãng chiếu 33,3 NM (GS 400 kt ×
    300 s). Bài này cũng là bài cho :data:`SO_BAC_NOI_CHIEU`: với quãng đó, điểm
    chiếu rơi vào 9,7 NM từ tâm, tức TRONG biên đệm 13 NM — không nới đích ảo ra
    thì bộ giải từ chối dựng vòng tránh và chiếc này không bao giờ được tránh.
    """
    ctl = CtlGia(so=_so_co_may(), truc=TrucGia())
    tb = _tau(lat=CB_TAM[0], lon=CB_TAM[1] + 0.40, lo_diem=(), iactwp=-1,
              lnav=False)
    g = BoTranhVungNgoaiLuongDen(ctl)
    # Điều kiện cần của bài: điểm chiếu THÔ đúng là rơi vào trong vùng.
    tho = g.diem_chieu(tb)
    assert ctl.vung_nguy_hiem.vung_chua_diem(tho[0], tho[1], tb.alt_ft), (
        "điểm chiếu thô không rơi vào vùng — bài không còn kiểm được việc nới đích"
    )
    dich = g.diem_dich_chieu(tb)
    assert not ctl.vung_nguy_hiem.vung_chua_diem(dich[0], dich[1], tb.alt_ft)
    g.chay(10.0, {tb.callsign: tb}, set(), set())
    hdg = ctl.chi_lenh("HDG")
    assert hdg, "không lộ trình thì lớp tránh bó tay — sai"
    assert "điểm chiếu" in hdg[0][4], hdg[0][4]


# ---------------------------------------------------------------------------
# Máy trạng thái: nhãn, vai trò, nhập lại mạch
# ---------------------------------------------------------------------------
def test_nhan_va_tu_khoa_theo_loai_vung():
    """Tránh ổ mây -> `WX_AVOID` + từ khoá `WX`, không phải `SUA`."""
    ctl = CtlGia(so=_so_co_may(), truc=TrucGia())
    tb = _tau(lo_diem=MACH_XUYEN)
    BoTranhVungNgoaiLuongDen(ctl).chay(10.0, {tb.callsign: tb}, set(), set())
    _, _, _, nhan, ly_do = ctl.chi_lenh("HDG")[0]
    assert nhan == "WX_AVOID", nhan
    assert "WX" in ly_do and "SUA" not in ly_do.upper(), ly_do
    assert "MILES" not in ly_do.upper(), ly_do


def test_vai_tro_chi_la_nhan_va_khong_doi_hanh_vi():
    """`vai_tro` chỉ để ghi. Gán nhãn kiểu gì cũng ra đúng một lệnh `HDG`."""
    g = BoTranhVungNgoaiLuongDen(CtlGia())
    assert g.vai_tro(_tau(vs=1500.0), 20.0) == "ĐI"
    assert g.vai_tro(_tau(vs=0.0), 20.0) == "QUÁ CẢNH"
    assert g.vai_tro(_tau(vs=1500.0), 200.0) == "QUÁ CẢNH"
    assert g.vai_tro(_tau(vs=1500.0), None) == "QUÁ CẢNH"


def test_giu_huong_toi_thieu_truoc_khi_duoc_nhap_lai():
    """Chưa đủ :data:`GIU_TRANH_TOI_THIEU_S` thì KHÔNG được trả về mạch.

    Lớp chặn cho bẫy "`bs.stack.stack` chỉ xếp hàng": ngay sau khi phát `HDG`,
    tàu bay vẫn còn nguyên hướng cũ.
    """
    ctl = CtlGia(so=_so_co_may(), truc=TrucGia())
    g = BoTranhVungNgoaiLuongDen(ctl)
    tb = _tau(lo_diem=MACH_XUYEN)
    g.chay(10.0, {tb.callsign: tb}, set(), set())
    assert g.dang_tranh(tb.callsign)
    # Đã ra khỏi vùng (dời sang chỗ thông) nhưng mới 5 s — chưa được nhập lại.
    sach = _tau(lat=CB_TAM[0] + 1.5, lon=CB_TAM[1] + 1.5, trk=45.0, lnav=False,
                lo_diem=_mach(("NE", CB_TAM[0] + 3.0, CB_TAM[1] + 3.0)))
    g.chay(15.0, {sach.callsign: sach}, set(), set())
    assert not ctl.chi_lenh("LNAV"), "nhập lại mạch quá sớm"
    g.chay(10.0 + GIU_TRANH_TOI_THIEU_S + 1.0,
           {sach.callsign: sach}, set(), set())
    assert ctl.chi_lenh("LNAV"), "đủ thời gian rồi mà không nhập lại mạch"
    assert not g.dang_tranh(sach.callsign)


def test_nhap_lai_bang_direct_khi_chang_phia_truoc_con_bi_chan():
    """ĐƯỜNG RA 2: chặng giữa hai lộ điểm còn bị chặn nhưng đã vòng qua được.

    Đây là bài cho lỗi đã đo — chỉ có đường ra `LNAV ON` thì chuyến ĐI thật giữ
    nguyên hướng vector tới hết lượt chạy (xem docstring `transit_avoid`).
    """
    ctl = CtlGia(so=_so_co_may(), truc=TrucGia())
    g = BoTranhVungNgoaiLuongDen(ctl)
    # Mạch: A (Tây Bắc, chặng tới nó THÔNG — cách tâm 26,5 NM) rồi B (phía Tây).
    # Chặng A→B đi cách tâm 7,1 NM, tức TRONG biên đệm 13 NM. Vị trí xuất phát
    # chọn sao cho đoạn THẲNG tới B đã bị chặn (2,6 NM) — nếu không thì đây là
    # trường hợp "chưa tới lúc" và lớp tránh cố ý chưa phát lệnh.
    mach = _mach(("A", CB_TAM[0] + 0.20, CB_TAM[1] + 0.40),
                 ("B", CB_TAM[0], CB_TAM[1] - 0.60))
    tb = _tau(lat=CB_TAM[0] - 0.10, lon=CB_TAM[1] + 0.80, trk=270.0,
              lo_diem=mach, iactwp=0)
    g.chay(10.0, {tb.callsign: tb}, set(), set())
    assert ctl.chi_lenh("HDG"), "chặng A->B bị chặn mà không tránh"
    assert g._dang_tranh[tb.callsign]["ten_den"] == "B"
    # Đã vòng lên phía Bắc ổ mây: đoạn thẳng tới B đã thông (27,8 NM so với tâm,
    # và 30,8 NM sau cú quay), nhưng chặng A→B trên mạch thì VẪN bị chặn — nó
    # không phụ thuộc tàu bay đang ở đâu. Đúng tình huống đường ra 1 bó tay.
    vong = _tau(lat=CB_TAM[0] + 0.50, lon=CB_TAM[1] - 0.20, trk=270.0,
                lnav=False, lo_diem=mach, iactwp=0)
    g.chay(10.0 + GIU_TRANH_TOI_THIEU_S + 1.0,
           {vong.callsign: vong}, set(), set())
    direct = ctl.chi_lenh("DIRECT")
    assert direct and direct[0][2] == "B", ctl.lenh
    assert ctl.chi_lenh("LNAV"), "DIRECT mà không bật lại LNAV"
    assert not g.dang_tranh(vong.callsign)


def test_quen_tau_bay_va_chuyen_sang_luong_den_thi_xoa_state():
    """State không được rò: chiếc rời mô phỏng hoặc vào luồng đến phải bị dọn."""
    ctl = CtlGia(so=_so_co_may(), truc=TrucGia())
    g = BoTranhVungNgoaiLuongDen(ctl)
    tb = _tau(lo_diem=MACH_XUYEN)
    g.chay(10.0, {tb.callsign: tb}, set(), set())
    assert g.dang_tranh(tb.callsign)
    g.chay(11.0, {}, set(), set())                      # đã rời mô phỏng
    assert not g.dang_tranh(tb.callsign)
    g.chay(12.0, {tb.callsign: tb}, set(), set())
    assert g.dang_tranh(tb.callsign)
    g.chay(13.0, {tb.callsign: tb}, {tb.callsign}, set())   # sang luồng đến
    assert not g.dang_tranh(tb.callsign)


def test_chua_toi_luc_thi_noi_ro_chu_khong_bao_la_khong_dung_duoc_vong_tranh():
    """Chặng phía trước bị chặn nhưng đoạn thẳng tới đích còn thông: CHƯA vector.

    Không phát lệnh ở đây là có chủ ý, nhưng nhật ký phải nói đúng bản chất —
    gộp nó vào "không dựng được vòng tránh" là nói sai hẳn, và đó chính là thông
    báo đã làm mất công đi sửa nhầm chỗ khi dựng bài kiểm 30/12/2026.
    """
    ctl = CtlGia(so=_so_co_may(), truc=TrucGia())
    mach = _mach(("A", CB_TAM[0] + 0.20, CB_TAM[1] + 0.40),
                 ("B", CB_TAM[0], CB_TAM[1] - 0.60))
    # Xa về phía Đông Bắc: đoạn thẳng tới B còn vòng ngoài ổ mây.
    tb = _tau(lat=CB_TAM[0] + 0.80, lon=CB_TAM[1] + 0.80, trk=225.0,
              lo_diem=mach, iactwp=0)
    assert ctl.vung_nguy_hiem.duong_thong(
        tb.lat, tb.lon, mach[1][1], mach[1][2], tb.alt_ft
    ), "điều kiện cần của bài: đoạn thẳng tới B phải còn thông"
    BoTranhVungNgoaiLuongDen(ctl).chay(10.0, {tb.callsign: tb}, set(), set())
    assert not ctl.lenh
    ghi = ctl.tt(tb.callsign).ghi_chu.get("tranh_di_bo_qua", "")
    assert "chưa cần vector" in ghi, ghi


def test_dinh_vung_trong_vung_thi_noi_ro_chu_khong_im_lang():
    """Đích nhập lại nằm TRONG ổ mây: vector không gỡ được, nhưng phải nói rõ."""
    ctl = CtlGia(so=_so_co_may(), truc=TrucGia())
    # Lộ điểm đích cách tâm 6 NM < bán kính + biên đệm 13 NM.
    tb = _tau(lo_diem=_mach(("IN", CB_TAM[0] + 0.10, CB_TAM[1])))
    BoTranhVungNgoaiLuongDen(ctl).chay(10.0, {tb.callsign: tb}, set(), set())
    assert not ctl.chi_lenh("HDG")
    ghi = ctl.tt(tb.callsign).ghi_chu.get("tranh_di_bo_qua", "")
    assert "NẰM TRONG vùng" in ghi, ghi
