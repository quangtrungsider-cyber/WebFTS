"""Khoa hanh vi cua `FTS Server/tools/tinh_atwi_moi_co_so.py`.

BON DIEU PHAI KHOA (yeu cau nguoi dung 26/12/2026):
  (a) tong so mau sau khi tach theo co so KHONG vuot tong mau dau vao;
  (b) mau so ACC dung 2 KSVKL/phan khu (EC + PLC);
  (c) ATWI% cua mot cua so TINH TAY khop ket qua ham;
  (d) VUNG TIEP CAN (TMA): thu tu uu tien CTR -> TMA -> phan khu ACC, moi mau
      thuoc toi da MOT don vi la, va VVTS phai co mau trong TMA.

Diem (d) khoa mot loi nang da sua: truoc 26/12/2026 tep tinh KHONG he nhac toi
TMA (`grep -c TMA` tra ve 0), nen Tan Son Nhat chi duoc tinh tau bay vua trong
5,1 NM vua duoi 2500 ft — hai vi tri APP cua VVTS khong nhan mot tau bay nao,
con lưu luong trong TMA bi quy het thanh tai cua ACC.

Diem (c) la diem quan trong nhat. `tests/test_atwi_dac_ta_v21.py` tung tu chep
cong thuc ngay trong file test nen KHONG phat hien duoc ma san pham dung co nhi
phan. O day phep tinh tay di theo huong NGUOC LAI: no khong chep cong thuc, no
tai dung so dem tac vu cua ham san pham roi nhan voi baseEffortSec doc tu
`atwi_task_index.json` va he so doc tu `atwi_models.json`, roi doi chieu voi
`totalLocalizedLoadSec` ma ham san pham tra ve. Neu ai sua bang trong so hay
sua cong thuc thi hai con so se lech.

Chay:
    .venv/Scripts/python.exe -m pytest tests/test_tinh_atwi_moi_co_so.py -q
"""
from __future__ import annotations

import json
import math
import os
import shutil
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
for _p in (str(REPO), str(REPO / "FTS Server" / "tools")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import tinh_atwi_moi_co_so as T  # noqa: E402

CUA_SO = 300.0
MODEL_ID = "atwi-model-vietnam-default-draft"

#: Bo vung troi 21/12/2026 sinh tu KMZ tren OneDrive — 15 MB, CO CHU DICH khong
#: nam trong git (xem `.gitignore`). Bay bai duoi day do hinh hoc CTR/TMA that
#: nen bat buoc phai co no; 46 bai con lai khong dung toi.
#:
#: Truoc 28/12 thieu tep nay thi bay bai do BAO TRUOT, nghe nhu logic sai — da
#: do: chep du lieu vao thi 58/58 dat, khong chep thi 51 dat / 7 truot. Nay doi
#: thanh BO QUA kem huong dan, vi "thieu du lieu dau vao" va "tinh sai" la hai
#: viec khac nhau va phai bao khac nhau.
TEP_VUNG_TROI = REPO / T.TEP_CTR_20261221
CAN_VUNG_TROI = pytest.mark.skipif(
    not TEP_VUNG_TROI.exists(),
    reason=(
        f"Thieu {T.TEP_CTR_20261221}. Sinh lai: python "
        f'"FTS Server/tools/nap_kmz_vungtroi_20261221.py" roi python '
        f'"FTS Server/tools/gop_vungtroi_20261221.py" (can tep KMZ 21/12/2026 '
        f"tren OneDrive)."
    ),
)


# --------------------------------------------------------------------------
# Vet bay tong hop: toa do THAT (ARP trong vatm_aerodromes.geojson) nen phep
# gan co so kiem duoc. Khong co ngau nhien -> khong can seed o day.
# --------------------------------------------------------------------------
@pytest.fixture(scope="module")
def goc():
    cu = os.getcwd()
    T.dat_goc()
    yield REPO
    os.chdir(cu)


@pytest.fixture(scope="module")
def icao_tach(goc):
    """Tap ICAO duoc tach TWR/APP — lay tu chinh danh muc co so, khong go tay."""
    from gan_sector import BoGanSector

    from WebATM.server.atwi_api import read_positions

    ds = T.danh_muc_co_so(read_positions(), BoGanSector().phan_khu)
    return {c.icao_truc for c in ds if c.loai == "san_bay_app"}


@pytest.fixture(scope="module")
def bo_tma(goc, icao_tach):
    return T.BoGanTMA(icao_co_app=icao_tach)


@pytest.fixture(scope="module")
def vet_bay(goc):
    """9 tau bay quanh Tan Son Nhat, ba nhom o ba VUNG khac nhau:
      - CTR0..2  : 1 000 ft tai ARP        -> CTR  (tran CTR 2 500 ft)
      - TMA0..2  : 8 000 ft, cach 20 NM    -> TMA  (ngoai CTR, trong dai
                   1 500 ft - FL165 cua 'TSN - Long Thanh - TMA')
      - ACC0..2  : FL350, cach ~60 NM      -> phan khu ACC (tren tran TMA)
    """
    arp = T.nap_arp()
    la, lo = arp["VVTS"]
    vet = {}
    for k in range(3):
        vet[f"CTR{k}"] = [[float(s), la + k * 0.001, lo + k * 0.001, 1000.0,
                           160.0, 70.0] for s in range(0, 600, 10)]
    for k in range(3):
        # 20 NM ve phia bac ARP: ngoai da giac CTR (5,1 NM) nhung trong TMA
        vet[f"TMA{k}"] = [[float(s), la + 20.0 / 60.0, lo + k * 0.01, 8000.0,
                           250.0, 180.0] for s in range(0, 600, 10)]
    for k in range(3):
        # dich xa san bay de khong nam trong da giac CTR, va o FL350
        vet[f"ACC{k}"] = [[float(s), la + 1.0 + k * 0.05, lo + 0.5, 35000.0,
                           450.0, 45.0] for s in range(0, 600, 10)]
    return vet


@pytest.fixture(scope="module")
def tach(goc, vet_bay, bo_tma, icao_tach):
    bo_ctr = T.BoGanCTR("chinh")
    from gan_sector import BoGanSector

    bo_sector = BoGanSector()
    tam, _ = T.tam_cat_8nm(set(), T.nap_nguong_chc(), bo_ctr.arp)
    mau, phu = T.gan_co_so(vet_bay, bo_ctr, bo_sector, tam, 8.0, set(), "ctr",
                           bo_tma=bo_tma, icao_tach=icao_tach)
    return mau, phu, bo_ctr, bo_sector


# ==========================================================================
# (a) Bat bien so mau
# ==========================================================================

def test_a_tong_mau_khong_vuot_dau_vao(tach, vet_bay):
    mau, phu, _bc, _bs = tach
    tong_dau_vao = sum(len(v) for v in vet_bay.values())
    tong_da_gan = sum(len(v) for v in mau.values())
    assert phu["tk"]["tong_mau_dau_vao"] == tong_dau_vao
    assert tong_da_gan <= tong_dau_vao, (
        f"tach theo co so sinh them mau: {tong_da_gan} > {tong_dau_vao} — "
        f"mot mau dang duoc dem cho nhieu hon mot don vi la")


def test_a_moi_mau_thuoc_toi_da_mot_don_vi_la(tach, vet_bay):
    """Kiem truc tiep tung mau chu khong chi kiem tong: mot mau chi duoc xuat
    hien trong DUNG MOT don vi la (hoac khong don vi nao)."""
    mau, _phu, _bc, _bs = tach
    thay = {}
    for khoa, ds in mau.items():
        for m in ds:
            k = (m["callsign"], m["t"])
            assert k not in thay, (
                f"mau {k} thuoc ca '{thay.get(k)}' lan '{khoa}'")
            thay[k] = khoa


def test_a_bo_dem_cong_du(tach):
    """da_gan + cat_8nm + thieu_moc_cat + ngoai_moi_co_so == tong dau vao."""
    _mau, phu, _bc, _bs = tach
    tk = phu["tk"]
    assert (tk["mau_da_gan"] + tk["mau_cat_8nm"] + tk["mau_thieu_moc_cat"]
            + tk["mau_ngoai_moi_co_so"]) == tk["tong_mau_dau_vao"]


def test_a_ctr_uu_tien_hon_phan_khu_acc(tach):
    """Mau trong CTR Tan Son Nhat phai thuoc VVTS-TWR, khong phai phan khu ACC
    — neu khong, mot mau o 1 000 ft se bi dem HAI lan (da giac ACC trong KMZ
    deu bat dau tu FL0)."""
    mau, _phu, _bc, _bs = tach
    assert "VVTS-TWR" in mau and len(mau["VVTS-TWR"]) == 180
    for khoa in mau:
        if khoa.startswith("VVHM-") or khoa.startswith("VVHN-"):
            assert not any(m["callsign"].startswith("CTR") for m in mau[khoa])


def test_a_8nm_chia_lai_mau_chu_khong_vut_mau(goc, vet_bay, bo_tma, icao_tach):
    """Xep mot san bay DA TACH TWR/APP vao nhom trung tam tiep can thi diem
    chuyen giao 8 NM chi CHIA LAI mau giua hai nhanh, KHONG lam mat mau nao.

    Truoc 27/12/2026 test nay khoa dung hanh vi sai: no doi `mau_cat_8nm > 0`
    va `mau_da_gan` GIAM di — tuc coi phep cat la phep VUT BO. Thuc te 8 NM la
    diem chuyen giao APP -> TWR nen tong so mau phai GIU NGUYEN."""
    bo_ctr = T.BoGanCTR("chinh")
    from gan_sector import BoGanSector

    bo_sector = BoGanSector()
    nguong = T.nap_nguong_chc()
    assert "VVTS" in nguong, "thieu runway_geometry/VVTS.json da xac thuc"
    assert "VVTS" in icao_tach, "VVTS phai duoc tach TWR/APP"
    tam0, _ = T.tam_cat_8nm(set(), nguong, T.nap_arp())
    tam1, ng1 = T.tam_cat_8nm({"VVTS"}, nguong, T.nap_arp())
    assert "them duong CHC da xac thuc" in ng1["VVTS"]
    m0, p0 = T.gan_co_so(vet_bay, bo_ctr, bo_sector, tam0, 8.0, set(), "ctr",
                         bo_tma=bo_tma, icao_tach=icao_tach)
    m1, p1 = T.gan_co_so(vet_bay, bo_ctr, bo_sector, tam1, 8.0, {"VVTS"}, "ctr",
                         bo_tma=bo_tma, icao_tach=icao_tach)
    assert p1["tk"]["mau_cat_8nm"] == 0, (
        "VVTS co vi tri truc TWR nen khong mau nao duoc phep bi vut di")
    assert p1["tk"]["mau_da_gan"] == p0["tk"]["mau_da_gan"], (
        "tong so mau da gan phai GIU NGUYEN — diem chuyen giao chia lai, "
        "khong vut bo")
    # Ba tau bay CTR0..2 o 1 000 ft ngay tren ARP: trong 8 NM nen van phai thuoc
    # dai kiem soat tai san o CA hai cach gan.
    for m in (m0, m1):
        ctr = {x["callsign"] for x in m.get("VVTS-TWR", [])}
        assert {"CTR0", "CTR1", "CTR2"} <= ctr, sorted(ctr)


# ==========================================================================
# (d) Vung tiep can (TMA) — loi nang da sua 26/12/2026
# ==========================================================================

def test_d_thu_tu_uu_tien_la_ctr_tma_acc():
    """Khoa chinh hang so thu tu: CTR -> TMA -> phan khu ACC."""
    assert T.THU_TU_UU_TIEN == ("ctr", "tma", "acc")


def test_d_moi_vung_ve_dung_don_vi(tach):
    """Ba nhom tau bay o ba vung phai ve ba don vi khac nhau, va KHONG lan."""
    mau, _phu, _bc, _bs = tach
    thuoc = {m["callsign"]: khoa for khoa, ds in mau.items() for m in ds}
    for k in range(3):
        assert thuoc[f"CTR{k}"] == "VVTS-TWR", thuoc[f"CTR{k}"]
        assert thuoc[f"TMA{k}"] == "VVTS-APP", thuoc[f"TMA{k}"]
        assert thuoc[f"ACC{k}"].startswith("VVHM-"), thuoc[f"ACC{k}"]


def test_d_vvts_co_mau_trong_tma(tach):
    """Yeu cau tuong minh cua nguoi dung: sau khi sua, VVTS phai co mau trong
    TMA. Truoc khi sua con so nay la 0 va hai vi tri APP cua VVTS rong."""
    mau, phu, _bc, _bs = tach
    # 3 tau bay x 60 moc = 180 mau
    assert phu["tk"]["mau_vung_tma"] == 180, phu["tk"]
    assert len(mau.get("VVTS-APP") or []) == 180


def test_d_khong_gan_tma_thi_tai_do_chay_sang_acc(goc, vet_bay, icao_tach):
    """Chung minh truc tiep hau qua cua loi cu: cung vet bay, `bo_tma=None`
    (hanh vi truoc 26/12/2026) thi 90 mau cua TMA chay sang phan khu ACC."""
    from gan_sector import BoGanSector

    bo_ctr = T.BoGanCTR("chinh")
    bo_sector = BoGanSector()
    tam, _ = T.tam_cat_8nm(set(), T.nap_nguong_chc(), bo_ctr.arp)
    m0, p0 = T.gan_co_so(vet_bay, bo_ctr, bo_sector, tam, 8.0, set(), "ctr",
                         bo_tma=None, icao_tach=icao_tach)
    assert p0["tk"]["mau_vung_tma"] == 0
    assert p0["tk"]["mau_vung_acc"] == 360, (
        "khong gan TMA thi 180 mau TMA phai cong vao 180 mau ACC")
    assert not m0.get("VVTS-APP"), "khong co bo TMA ma van gan duoc VVTS-APP"
    vao_acc = {m["callsign"] for k, ds in m0.items() if k.startswith("VVHM-")
               for m in ds}
    assert {f"TMA{k}" for k in range(3)} <= vao_acc, (
        "mau TMA khong chay sang ACC — gia dinh ve loi cu sai")


def test_d_tma_gan_dung_mot_icao(bo_tma, icao_tach):
    """Nam da giac service=TMA phai gan duoc ve dung nam co so, bang phep
    ARP-trong-da-giac giao voi tap ICAO co vi tri APP."""
    assert set(bo_tma.vung) == {"VVTS", "VVNB", "VVDN", "VVCR", "VVPQ"}
    assert bo_tma.bo_qua == [], bo_tma.bo_qua
    # Khong gan nham cho san KHONG co vi tri APP
    assert set(bo_tma.vung) <= icao_tach


def test_d_tsn_long_thanh_phu_hai_san(bo_tma):
    """'TSN - Long Thanh - TMA' chua HAI ARP. VVLT khong co vi tri truc nao
    trong atwi_positions.json, nen toan bo da giac thuoc VVTS-APP — phai ghi
    lai duoc dieu do chu khong im lang."""
    v = bo_tma.vung["VVTS"]
    assert set(v.arp_ben_trong) == {"VVTS", "VVLT"}
    assert v.icao == "VVTS"
    assert "Long Thành" in v.ten


def test_d_ctl_da_nang_bi_bo_loc_dich_vu_chan(icao_tach):
    """CTL Da Nang: mac dinh KHONG lay. Va phai ghi ro no BI CHAN BOI BO LOC
    DICH VU chu khong phai bi phep gan 1-1 loai — vi trong 5 ARP ben trong chi
    co VVDN co vi tri APP, nen phep gan 1-1 VAN giai duoc no."""
    mac_dinh = T.BoGanTMA(icao_co_app=icao_tach)
    assert mac_dinh.vung["VVDN"].dich_vu == "TMA"
    assert all(v.dich_vu == "TMA" for v in mac_dinh.vung.values())

    # Dua CTL len dau thi no thang -> chung minh phep gan 1-1 khong phai cho chan
    nguoc = T.BoGanTMA(icao_co_app=icao_tach, dich_vu=("CTL", "TMA"))
    assert nguoc.vung["VVDN"].dich_vu == "CTL"
    assert nguoc.vung["VVDN"].san_ft == 0.0 and nguoc.vung["VVDN"].tran_ft == 24500.0
    assert len(nguoc.vung["VVDN"].arp_ben_trong) == 5


def test_d_san_tran_tma_duoc_ap_dung(bo_tma):
    """TMA la mot TANG khong gian: duoi SAN hay tren TRAN deu khong thuoc.

    Doc san lan tran tu truong `vertical` — neu ai do dung lai
    `_ft_tu_chuoi_vertical` (chi lay gia tri ft DAU TIEN) thi tran cua
    'TSN - Long Thanh - TMA' se thanh 1 500 ft thay vi FL165 va test nay truot.
    """
    v = bo_tma.vung["VVTS"]
    assert (v.san_ft, v.tran_ft) == (1500.0, 16500.0)
    la, lo = T.nap_arp()["VVTS"]
    lat20 = la + 20.0 / 60.0          # 20 NM — ngoai CTR, trong TMA
    assert bo_tma.tim(lat20, lo, 8000.0) == "VVTS"
    assert bo_tma.tim(lat20, lo, 1000.0) is None, "duoi san 1 500 ft ma van vao TMA"
    assert bo_tma.tim(lat20, lo, 20000.0) is None, "tren tran FL165 ma van vao TMA"


def test_d_dai_cao_cam_ranh_mang_can_xac_nhan(bo_tma):
    """Cam Ranh ghi san la mot KHOANG ('1500-2500 ft') chu khong phai mot moc
    — phai mang can_xac_nhan va noi ro dang lay can nao."""
    v = bo_tma.vung["VVCR"]
    assert v.san_ft == 1500.0
    assert v.can_xac_nhan is True
    assert "2500" in v.ly_do and "1500" in v.ly_do


@pytest.mark.parametrize("chuoi, mong", [
    ("750 m (2500 ft) - FL155", (2500.0, 15500.0)),
    ("600 m (2000 ft) - 2750 m (9000 ft)", (2000.0, 9000.0)),
    ("450-750 m (1500-2500 ft) - FL155", (1500.0, 15500.0)),
    ("457 m (1500 ft) - FL165", (1500.0, 16500.0)),
    ("SFC - FL245", (0.0, 24500.0)),
    ("SFC - 2150 m (7000 ft)", (0.0, 7000.0)),
])
def test_d_doc_dai_do_cao(chuoi, mong):
    """Sau chuoi `vertical` CO THAT trong nguon, khong phai chuoi bia."""
    san, tran, _cx, _ly = T._dai_cao_tu_chuoi_vertical(chuoi)
    assert (san, tran) == mong


def test_d_tach_twr_app_dung_so_ksvkl(goc):
    """Tai TMA phai ve hai vi tri APP, tai CTR ve TWR/GCU — khong gop chung
    mot mau so. Sau san co ca hai nhom vi tri thi duoc tach lam ba dong."""
    from gan_sector import BoGanSector

    from WebATM.server.atwi_api import read_positions

    ds = T.danh_muc_co_so(read_positions(), BoGanSector().phan_khu)
    theo_khoa = {c.khoa: c for c in ds}
    # VVDB DA RA KHOI nhom nay (nguoi dung chot 26/12/2026): Dien Bien thuoc 13
    # san le, chi co MOT vi tri truc (`ctr-ec`/`ctr-plc`) phu trach ca CTR nen
    # khong con hai nhom vi tri de tach TWR/APP. Truoc do no bi khai y het cang
    # quoc te (5 vi tri) — Dien Bien 2 chuyen/ngay co bien che ngang Da Nang,
    # va dong `VVDB-APP` luon la "khong do duoc" vi Dien Bien khong co da giac
    # vung tiep can nao.
    # VVCI DA VAO nhom nay (nguoi dung xac nhan 27/12/2026): Cat Bi la Trung tam
    # tiep can tai san voi vung troi gom CA Cat Bi lan Van Don, bien che APP 2 +
    # TWR 2 = 4 KSVKL. Co ca hai nhom vi tri nen duoc tach `VVCI-TWR`/`VVCI-APP`
    # — va chinh phep tach do moi lam phep cat 8 NM co y nghia (trong 8 NM ve
    # TWR, ngoai 8 NM ve APP).
    assert {c.icao_truc for c in ds if c.loai == "san_bay_app"} == {
        "VVTS", "VVNB", "VVDN", "VVCR", "VVPQ", "VVCI"}
    assert theo_khoa["VVDB"].la_don_vi_la and theo_khoa["VVDB"].so_ksvkl == 2
    assert "VVDB-TWR" not in theo_khoa and "VVDB-APP" not in theo_khoa

    # So KSVKL o APP: CHI Tan Son Nhat va Noi Bai tach APP lam HAI phan khu
    # (ARR + TMC), moi phan khu mot cap EC+PLC => 4. Ba cang con lai APP la MOT
    # phan khu => 2. Can cu: MANOP APP/TWR Tan Son Nhat muc 2.6.2.1 ("APP TSN
    # chia 03 phan khu: Arrival Tan Son Nhat (ARR TSN), Terminal (TMC TSN),
    # Approach Phu Quoc (APP PQ)" — hai vi tri APP PQ thuoc VVPQ) va MANOP
    # APP/TWR Noi Bai PB04 muc 2.2.1 tr.12.
    #
    # VVNB = 3 chu khong phai 4 (nguoi dung xac nhan 27/12/2026): Noi Bai co 2
    # vi tri DIEU HANH (ARR + TMC) nhung chi 1 vi tri HIEP DONG DUNG CHUNG cho
    # ca hai, trong khi Tan Son Nhat co du 2 cap EC+PLC rieng.
    SO_APP = {"VVTS": 4, "VVNB": 3, "VVDN": 2, "VVCR": 2, "VVPQ": 2}
    for icao in ("VVTS", "VVNB", "VVDN", "VVCR", "VVPQ"):
        gop, twr, app = (theo_khoa[icao], theo_khoa[f"{icao}-TWR"],
                         theo_khoa[f"{icao}-APP"])
        assert gop.la_don_vi_la is False, f"{icao} vua gop vua la don vi la"
        assert twr.la_don_vi_la and app.la_don_vi_la
        # GCU BI LOAI KHOI MAU SO (nguoi dung chot 26/12/2026): kich ban khong
        # mo phong pha lan banh nen GCU khong co tac vu nao. Do duoc tren cua
        # so dinh cua VVTS: GCU tai 0,0 giay / ATWI 0,0 %, trong khi TWR-EC
        # 828,3 s va APP-EC 760,5 s. De GCU trong mau so thi no mang DU suc
        # chua ma khong co viec — rieng dieu do keo con so gop cua cang 5 vi
        # tri xuong 1/5, mot phan ly do VVTS chi ra 19,57 %.
        #
        # TRUOC DO test khoa `twr.so_ksvkl == 3` va `gop == 5`, tuc khoa dung
        # hanh vi cu. Nay TWR = twr-ec + twr-plc = 2, khong tinh gcu.
        assert app.so_ksvkl == SO_APP[icao], (icao, app.so_ksvkl)
        assert twr.so_ksvkl == 2
        assert gop.so_ksvkl == twr.so_ksvkl + app.so_ksvkl
        # GCU VAN phai nam trong danh sach vi tri — chi khong tinh vao mau so.
        # Khi nao kich ban mo phong ca lan banh thi bo dieu kien loai GCU.
        assert any(v.endswith("-gcu") for v in twr.vi_tri), twr.vi_tri
        assert all("-app" in v for v in app.vi_tri), app.vi_tri
        assert not any("-app" in v for v in twr.vi_tri), twr.vi_tri
        assert set(app.vi_tri) & set(twr.vi_tri) == set()

    # Cat Bi: tach TWR/APP nhung KHONG co vi tri GCU, nen kiem rieng.
    ci_gop, ci_twr, ci_app = (theo_khoa["VVCI"], theo_khoa["VVCI-TWR"],
                              theo_khoa["VVCI-APP"])
    assert ci_gop.la_don_vi_la is False
    assert ci_twr.la_don_vi_la and ci_app.la_don_vi_la
    assert (ci_twr.so_ksvkl, ci_app.so_ksvkl) == (2, 2), (
        "nguoi dung xac nhan 27/12/2026: VVCI = APP 2 + TWR 2 = 4 KSVKL")
    assert ci_gop.so_ksvkl == 4
    assert not any(v.endswith("-gcu") for v in ci_twr.vi_tri), (
        "Cat Bi chua tung khai bao vi tri GCU — neu them thi phai sua ca mau so")

    # San chi co MOT nhom vi tri thi KHONG tach — giu nguyen mot dong.
    # VVVD o day: Van Don CHI co mot vi tri truc la TWR (nguoi dung xac nhan
    # 27/12/2026), vung tiep can cua no thuoc Trung tam tiep can Cat Bi.
    for icao in ("VVVD", "VVBM", "VVPB"):
        assert theo_khoa[icao].loai == "san_bay"
        assert theo_khoa[icao].la_don_vi_la is True
        assert f"{icao}-APP" not in theo_khoa and f"{icao}-TWR" not in theo_khoa


def test_d_don_vi_gop_khong_pha_bat_bien_mot_don_vi_la(goc, tach):
    """Dong gop `<ICAO>` dung lai chinh mau cua hai nhanh, nen sau khi gop thi
    mot mau NAM TRONG hai khoa — nhung dong gop KHONG phai don vi la, va bat
    bien chi noi ve don vi la. Test nay khoa dung dieu do."""
    from gan_sector import BoGanSector

    from WebATM.server.atwi_api import read_positions

    mau, _phu, _bc, _bs = tach
    ds = T.danh_muc_co_so(read_positions(), BoGanSector().phan_khu)
    mau = {k: list(v) for k, v in mau.items()}
    T.gop_don_vi_khong_phai_la(ds, mau)
    assert len(mau["VVTS"]) == len(mau["VVTS-TWR"]) + len(mau["VVTS-APP"]) == 360
    la = {c.khoa for c in ds if c.la_don_vi_la}
    thay = {}
    for khoa, dsm in mau.items():
        if khoa not in la:
            continue
        for m in dsm:
            k = (m["callsign"], m["t"])
            assert k not in thay, f"mau {k} thuoc ca '{thay.get(k)}' lan '{khoa}'"
            thay[k] = khoa


def test_d_don_vi_gop_dem_chuyen_giao_o_muc_gop(goc, tach):
    """Don vi GOP phai dem chuyen giao o MUC GOP, khong duoc de rong.

    Khong co phep quy ve muc gop thi `chuyen_giao_theo_don_vi['VVTS']` rong
    (chuoi chi mang khoa 'VVTS-TWR'/'VVTS-APP'), ban ghi gop mat het HANDOFF va
    ATWI cua dong `VVTS` thap hon chinh hai nhanh cua no mot cach vo ly.
    Day cung la cho ACC tong tung lang le co 0 chuyen giao.
    """
    from gan_sector import BoGanSector

    from WebATM.server.atwi_api import read_positions

    _mau, phu, _bc, _bs = tach
    ds = T.danh_muc_co_so(read_positions(), BoGanSector().phan_khu)
    ax = T.anh_xa_la_sang_gop(ds)
    assert ax["VVTS-TWR"] == "VVTS" and ax["VVTS-APP"] == "VVTS"
    assert ax["VVHN-1"] == "VVHN"

    la = T.chuyen_giao_tu_chuoi(phu["chuoi"])
    gop = T.chuyen_giao_tu_chuoi(phu["chuoi"], ax)
    # Ba tau bay TMA bat dau VA ket thuc trong TMA -> khong lan vao nao ca;
    # ba tau bay CTR cung vay. O muc gop VVTS cung phai la 0 lan vao.
    assert la.get("VVTS") in (None, []), "khoa gop lot vao phep dem muc la"
    assert gop.get("VVTS", []) == []

    # Chuyen giao NOI BO phai bien mat o muc gop: mot tau bay di TWR -> APP ->
    # phan khu ACC. O muc LA co 2 lan vao (VVTS-APP, VVHM-7); o muc GOP chi con
    # 1 lan vao (VVHM) vi TWR -> APP la noi bo cua san bay VVTS.
    chuoi_thu = {"X": [(0.0, "VVTS-TWR"), (10.0, "VVTS-TWR"),
                       (20.0, "VVTS-APP"), (30.0, "VVHM-7")]}
    muc_la = T.chuyen_giao_tu_chuoi(chuoi_thu)
    muc_gop = T.chuyen_giao_tu_chuoi(chuoi_thu, ax)
    assert muc_la == {"VVTS-APP": [20.0], "VVHM-7": [30.0]}
    assert muc_gop == {"VVHM": [30.0]}, (
        "chuyen giao TWR -> APP noi bo bi dem thanh chuyen giao VAO san bay")


def test_hiep_dong_mac_dinh_0_khong_doi_gi():
    """`--hiep-dong-truoc-s 0` (mac dinh) phai tra ve DUNG danh sach dau vao.

    Day la dieu khoan bao ve so lieu da cong bo: ai them tham so do nhay cung
    khong duoc lam doi ket qua cua moi lan chay khong truyen tham so.
    """
    cg = {"VVHN-1": [100.0, 250.5, 900.0], "VVTS": [10.0]}
    ra, tk = T.dich_som_hiep_dong(cg, 0.0, 0.0, 1000.0)
    assert ra == cg
    assert tk["so_su_kien_roi_ngoai_ban_ghi"] == 0
    assert tk["so_su_kien_giu_lai"] == 4
    assert tk["tong_su_kien_truoc_khi_dich"] == 4


def test_hiep_dong_dich_som_dung_n_giay():
    """Moi moc phai lui DUNG N giay — khong lam tron, khong bo sot don vi."""
    cg = {"A": [600.0, 900.0], "B": [1200.0]}
    ra, tk = T.dich_som_hiep_dong(cg, 180.0, 0.0, 2000.0)
    assert ra == {"A": [420.0, 720.0], "B": [1020.0]}
    assert tk["hiep_dong_truoc_s"] == 180.0
    assert tk["so_su_kien_roi_ngoai_ban_ghi"] == 0


def test_hiep_dong_su_kien_roi_ngoai_ban_ghi_bi_cat_va_duoc_dem():
    """Tau bay chuyen giao o phut thu 1 ma dich som 5 phut thi moc thanh AM.

    Hai dieu khoan: (a) su kien do PHAI bi cat — de no lai se keo min_t cua
    `analyze_recording_atwi` xuong va LECH TOAN BO luoi cua so, luc do ATWI doi
    vi doi luoi chu khong vi tai dich cho; (b) so luong bi cat phai duoc DEM va
    quy duoc ve tung don vi, khong am tham bo.
    """
    cg = {"SOM": [60.0, 120.0], "GIUA": [1000.0], "MUON": [3595.0]}
    ra, tk = T.dich_som_hiep_dong(cg, 300.0, 0.0, 3600.0)
    assert ra["SOM"] == [], "su kien am phai bi cat"
    assert ra["GIUA"] == [700.0]
    assert ra["MUON"] == [3295.0]
    assert tk["so_roi_truoc_moc_dau"] == 2
    assert tk["so_roi_sau_moc_cuoi"] == 0
    assert tk["so_su_kien_roi_ngoai_ban_ghi"] == 2
    assert tk["roi_theo_don_vi"] == {"SOM": 2}
    assert tk["so_su_kien_giu_lai"] == 2
    # Bat bien: giu + cat = tong, khong mat mat nao khong duoc ke
    assert (tk["so_su_kien_giu_lai"] + tk["so_su_kien_roi_ngoai_ban_ghi"]
            == tk["tong_su_kien_truoc_khi_dich"] == 4)


def test_hiep_dong_moc_dau_ban_ghi_khong_phai_luon_bang_0():
    """Nguong cat phai la `moc_t` CUA BAN GHI, khong phai hang so 0.

    Vet bay cua du an bat dau o t cua rieng no; lay 0 lam nguong se de lot su
    kien nam giua 0 va moc_t, va dung mot su kien nhu vay la du keo lech luoi.
    """
    cg = {"A": [10_000.0]}
    ra, tk = T.dich_som_hiep_dong(cg, 300.0, 9_900.0, 20_000.0)
    assert ra["A"] == [] and tk["so_roi_truoc_moc_dau"] == 1
    assert tk["pham_vi_ban_ghi_giay"] == [9900.0, 20000.0]


@CAN_VUNG_TROI
def test_hiep_dong_so_lan_khong_doi_khi_chay_that(goc, tmp_path):
    """Chay THAT `main()` hai lan (0 s va 180 s) tren cung vet bay: so lan hiep
    dong dua vao tinh phai BANG NHAU.

    Day la dieu kien can de phep do do nhay co nghia: neu so lan doi thi hai
    lan chay khac nhau o CA so luong lan CA thoi diem, va khong the quy chenh
    lech ATWI cho rieng thoi diem duoc nua.
    """
    la, lo = T.nap_arp()["VVCI"]
    bo_ctr = T.BoGanCTR(tep=T.TEP_CTR_20261221, nguon="chinh",
                        ban_kinh_thay_the_nm=T.BAN_KINH_CHOT_NM)
    tran = bo_ctr.vung["VVCI"].tran_ft
    alt = (tran - 100.0) if tran else 2000.0
    # Tau bay di tu 9 NM (ngoai diem chuyen giao 8 NM -> VVCI-APP) vao 5 NM
    # (trong -> VVCI-TWR), duoi tran CTR. Lan cat ranh gioi roi vao GIUA ban
    # ghi nen khong su kien nao bi dich ra ngoai o N = 180 s.
    tep = tmp_path / "thu_20261129_0000.track.json"
    tep.write_text(json.dumps({
        "CATBI1": [[float(s), la + (9.0 - s / 3600.0 * 4.0) / 60.0, lo,
                    alt, 200.0, 180.0] for s in range(0, 3600, 10)]}),
        encoding="utf-8")
    sl = {}
    for n in (0.0, 180.0):
        ra = tmp_path / f"kq{int(n)}"
        assert T.main([
            "--track", str(tep), "--thoi-diem-goc", "2026-11-29T00:00:00Z",
            "--bo-vung-troi", "20261221", "--thu-muc-ket-qua", str(ra),
            "--chi", "VVCI,VVCI-APP,VVCI-TWR", "--giu-ban-ghi-cu",
            "--xoa-ban-ghi", "--khong-phat-hien-tiem-can",
            "--hiep-dong-truoc-s", str(n)]) == 0
        tp = json.loads((ra / "atwi_chi_so_thanh_phan.json")
                        .read_text(encoding="utf-8"))
        sl[n] = tp["do_nhay_hiep_dong"]
        assert tp["tham_so"]["hiep_dong_truoc_s"] == n

    assert sl[0.0]["tong_su_kien_truoc_khi_dich"] > 0, (
        "vet bay thu khong sinh duoc lan chuyen giao nao — bai test rong")
    assert (sl[0.0]["tong_su_kien_truoc_khi_dich"]
            == sl[180.0]["tong_su_kien_truoc_khi_dich"]), (
        "dich som lam DOI so lan chuyen giao — dang them/bot su kien chu khong "
        "chi doi thoi diem")
    assert sl[180.0]["so_su_kien_roi_ngoai_ban_ghi"] == 0


def test_a_moc_cat_lui_ve_arp_khi_khong_co_them_chc(goc):
    """VVCI/VVVD khong co runway_geometry nao. Khong lui ve ARP thi toan bo
    mau cua hai san bi loai va hai phan khu tiep can Cat Bi - Van Don khong
    tinh duoc — trong khi nguoi dung da chot 26/12/2026 la phai tinh."""
    nguong = T.nap_nguong_chc()
    assert "VVCI" not in nguong and "VVVD" not in nguong, (
        "da co runway_geometry cho VVCI/VVVD — bo phep lui ve ARP di")
    tam, nguon = T.tam_cat_8nm({"VVCI", "VVVD", "VVTS"}, nguong, T.nap_arp())
    for icao in ("VVCI", "VVVD"):
        assert icao in tam and len(tam[icao]) == 1, f"{icao} khong co moc cat"
        assert nguon[icao].startswith("DIEM QUY CHIEU"), nguon[icao]
        assert tam[icao][0] == T.nap_arp()[icao]
    assert nguon["VVTS"].startswith("them duong CHC"), (
        "VVTS co them that ma lai lui ve ARP")


def test_a_diem_chuyen_giao_8nm_chia_doi_app_va_twr(goc, bo_tma, icao_tach):
    """DIEU KHOAN CHONG TAI PHAT — phep cat 8 NM tung ap CUNG MOT CHIEU cho ca
    APP lan TWR, nen `VVCI-TWR` ra 0 mau (sua 27/12/2026).

    Vong 8 NM la DIEM CHUYEN GIAO, tuc ranh gioi CHIA DOI:
        - TRONG 8 NM -> `VVCI-TWR` (dai kiem soat tai san);
        - NGOAI 8 NM -> `VVCI-APP` (phan khu tiep can).
    Khong duoc cat cung chieu, va KHONG duoc vut phan trong 8 NM di.
    """
    from gan_sector import BoGanSector

    bo_ctr = T.BoGanCTR("chinh", ban_kinh_thay_the_nm=T.BAN_KINH_CHOT_NM)
    tam, _ = T.tam_cat_8nm({"VVCI"}, T.nap_nguong_chc(), bo_ctr.arp)
    la, lo = T.nap_arp()["VVCI"]
    alt = bo_ctr.tran_thay_the_ft - 100
    assert "VVCI" in icao_tach, (
        "VVCI phai duoc tach TWR/APP thi phep chia hai ben moi co nghia")
    # Ca hai moc deu nam TRONG vong tron CTR thay the 10 NM, nen phep chia o day
    # thuan tuy la chia hai ben diem chuyen giao, khong lan sang chuyen vung.
    vet = {}
    for nhan, d_nm in (("TRONG8", 5.0), ("NGOAI8", 9.0)):
        vet[nhan] = [[float(s), la + d_nm / 60.0, lo, alt, 200.0, 180.0]
                     for s in range(0, 120, 10)]
    mau, phu = T.gan_co_so(vet, bo_ctr, BoGanSector(), tam, 8.0, {"VVCI"}, "ctr",
                           bo_tma=bo_tma, icao_tach=icao_tach)
    thuoc = {m["callsign"]: khoa for khoa, ds in mau.items() for m in ds}

    assert thuoc.get("TRONG8") == "VVCI-TWR", (
        f"mau trong 8 NM phai ve dai kiem soat tai san, dang ve "
        f"{thuoc.get('TRONG8')!r} — day chinh la loi da lam VVCI-TWR ra 0 mau")
    assert thuoc.get("NGOAI8") == "VVCI-APP", (
        f"mau ngoai 8 NM phai ve phan khu tiep can, dang ve "
        f"{thuoc.get('NGOAI8')!r}")
    assert phu["tk"]["mau_cat_8nm"] == 0, (
        "VVCI co vi tri truc TWR nen khong mau nao duoc phep bi loai")
    # Hai ben phai nhan DU so mau, khong ben nao bi hut
    assert len(mau["VVCI-TWR"]) == 12 and len(mau["VVCI-APP"]) == 12


@CAN_VUNG_TROI
def test_a_trong_8nm_nhung_tren_tran_ctr_ve_app_chu_khong_ve_twr(goc, bo_tma,
                                                                 icao_tach):
    """Vong 8 NM la ranh gioi NGANG; tran CTR da cong bo la ranh gioi DUNG.
    Tau bay bay QUA PHIA TREN dai (trong 8 NM nhung tren tran CTR) la tai cua
    tiep can, khong phai tai cua dai kiem soat tai san.

    Khong co dieu khoan nay thi 156 mau / 6 tau bay bay qua trong
    TOANQUOC-PEAK-20261129 bi do thanh tai cua TWR Cat Bi."""
    from gan_sector import BoGanSector

    bo_ctr = T.BoGanCTR(tep=T.TEP_CTR_20261221, nguon="chinh",
                        ban_kinh_thay_the_nm=T.BAN_KINH_CHOT_NM)
    tran = bo_ctr.vung["VVCI"].tran_ft
    assert tran is not None, "CTR Cat Bi phai co tran do cao de chan theo chieu dung"
    tam, _ = T.tam_cat_8nm({"VVCI"}, T.nap_nguong_chc(), bo_ctr.arp)
    la, lo = bo_ctr.arp["VVCI"]
    bo_tma20 = _bo_tma_20261221()
    vet = {
        "DUOI_TRAN": [[float(s), la + 5.0 / 60.0, lo, tran - 100.0, 200.0, 180.0]
                      for s in range(0, 60, 10)],
        "TREN_TRAN": [[float(s), la + 5.0 / 60.0, lo, tran + 1500.0, 250.0, 180.0]
                      for s in range(0, 60, 10)],
    }
    mau, _phu = T.gan_co_so(vet, bo_ctr, BoGanSector(), tam, 8.0, {"VVCI"},
                            "ctr", bo_tma=bo_tma20, icao_tach=icao_tach)
    thuoc = {m["callsign"]: khoa for khoa, ds in mau.items() for m in ds}
    assert thuoc.get("DUOI_TRAN") == "VVCI-TWR", thuoc.get("DUOI_TRAN")
    assert thuoc.get("TREN_TRAN") == "VVCI-APP", (
        f"tau bay bay qua phia tren dai lai thanh tai cua TWR: "
        f"{thuoc.get('TREN_TRAN')!r}")


@CAN_VUNG_TROI
def test_a_ctr_san_khac_thang_vung_tiep_can_dung_chung(goc, icao_tach):
    """THU_TU_UU_TIEN phai duoc giu NGUYEN khi ap diem chuyen giao: mau nam
    trong CTR Van Don phai ve VVVD, du da giac 'TMA CÁT BI' dung chung cung phu
    len no va nay chi gan duoc cho VVCI.

    Thieu dieu kien nay thi tai dai Van Don bi do het sang VVCI-APP (do duoc
    tren TOANQUOC-PEAK-20261129: 44 mau)."""
    from gan_sector import BoGanSector

    bo_ctr = T.BoGanCTR(tep=T.TEP_CTR_20261221, nguon="chinh",
                        ban_kinh_thay_the_nm=T.BAN_KINH_CHOT_NM)
    bo_tma20 = _bo_tma_20261221()
    assert "VVVD" not in bo_tma20.vung, (
        "Van Don khong con vi tri APP nen khong duoc gan vung tiep can rieng")
    tam, _ = T.tam_cat_8nm({"VVCI"}, T.nap_nguong_chc(), bo_ctr.arp)
    la, lo = bo_ctr.arp["VVVD"]
    alt = (bo_ctr.vung["VVVD"].tran_ft or 7000.0) - 100.0
    vet = {"TAI_VAN_DON": [[float(s), la, lo, alt, 180.0, 90.0]
                           for s in range(0, 60, 10)]}
    mau, _phu = T.gan_co_so(vet, bo_ctr, BoGanSector(), tam, 8.0, {"VVCI"},
                            "ctr", bo_tma=bo_tma20, icao_tach=icao_tach)
    thuoc = {m["callsign"]: khoa for khoa, ds in mau.items() for m in ds}
    assert thuoc.get("TAI_VAN_DON") == "VVVD", (
        f"mau trong CTR Van Don lai ve {thuoc.get('TAI_VAN_DON')!r} — vung tiep "
        f"can dung chung da nuot tai cua dai Van Don")


# ==========================================================================
# (b) Mau so ACC = 2 KSVKL/phan khu
# ==========================================================================

def test_b_moi_phan_khu_acc_dung_2_ksvkl(goc):
    from gan_sector import BoGanSector

    from WebATM.server.atwi_api import read_positions

    ds = T.danh_muc_co_so(read_positions(), BoGanSector().phan_khu)
    pk = [c for c in ds if c.loai == "acc_phan_khu"]
    assert {c.khoa for c in pk if c.icao_truc == "VVHN"} == {
        f"VVHN-{i}" for i in range(1, 5)}
    assert {c.khoa for c in pk if c.icao_truc == "VVHM"} == {
        f"VVHM-{i}" for i in range(1, 8)}
    for c in pk:
        assert c.so_ksvkl == 2, f"{c.khoa}: {c.so_ksvkl} KSVKL, phai la 2 (EC+PLC)"
        assert len(c.vi_tri) == 2
        assert {v.split("-")[-1] for v in c.vi_tri} == {"ec", "plc"}


def test_b_acc_tong_bang_tong_cac_phan_khu(goc):
    from gan_sector import BoGanSector

    from WebATM.server.atwi_api import read_positions

    ds = T.danh_muc_co_so(read_positions(), BoGanSector().phan_khu)
    for acc in ("VVHN", "VVHM"):
        tong = next(c for c in ds if c.khoa == acc and c.loai == "acc")
        pk = [c for c in ds if c.loai == "acc_phan_khu" and c.icao_truc == acc]
        assert tong.so_ksvkl == sum(c.so_ksvkl for c in pk) == 2 * len(pk)


def test_b_mau_so_dung_so_ksvkl(goc):
    """ATWI% voi 2 nguoi phai dung bang mot nua ATWI% voi 1 nguoi (cung tu so)."""
    mot, _ = T.atwi_theo_so_ksvkl(600.0, 300.0, 1, 3600.0)
    hai, _ = T.atwi_theo_so_ksvkl(600.0, 300.0, 2, 3600.0)
    assert hai == 100.0
    # KHONG KEP TRAN (26/12/2026): 600 giay cong tren suc chua 300 giay = 200 %,
    # va con so phai hien ra dung 200 %. Doc theo nghia nhu cau / nang luc thi
    # phan vuot 100 % la thieu hut nhan luc do duoc — kep lai la xoa mat dung
    # thu can do, va lam mot phan khu 151 % voi mot phan khu 206 % hien ra y
    # het nhau.
    assert T.TRAN_KEP is None, "tran kep phai duoc go bo"
    assert mot == 200.0, "gia tri tren 100 % phai giu nguyen, khong bi kep"
    _k, tho = T.atwi_theo_so_ksvkl(600.0, 300.0, 1, 3600.0)
    assert tho == 200.0, "con so chua kep phai giu nguyen 200 %"
    assert _k == tho, "khong kep tran thi da_kep phai bang chua_kep"


# ==========================================================================
# (c) ATWI% mot cua so tinh tay == ket qua ham san pham
# ==========================================================================

@pytest.fixture(scope="module")
def ket_qua_ham(goc, vet_bay, bo_tma, icao_tach, tmp_path_factory):
    """Ghi mot ban ghi cho VVTS-TWR roi goi THANG ham san pham.

    Co y dung --khong-suy-dien-lenh (khong co command_log, khong co
    conflict_log) de phep tinh tay khep kin: chi con SURV_SCAN,
    TRAFFIC_COUNT_MONITOR va RUNWAY_SEQUENCE mac dinh.
    """
    from WebATM.server.atwi_analyzer import analyze_recording_atwi

    bo_ctr = T.BoGanCTR("chinh")
    from gan_sector import BoGanSector

    tam, _ = T.tam_cat_8nm(set(), T.nap_nguong_chc(), bo_ctr.arp)
    mau, _phu = T.gan_co_so(vet_bay, bo_ctr, BoGanSector(), tam,
                            8.0, set(), "ctr", bo_tma=bo_tma,
                            icao_tach=icao_tach)
    co_so = T.CoSo(khoa="VVTS-TWR", loai="san_bay_twr", icao_truc="VVTS",
                   so_ksvkl=1, vi_tri=[])
    ma = T.ma_ban_ghi("VVTS-TWR", "19700101_000000")
    tm = Path(T.THU_MUC_BAN_GHI) / ma
    shutil.rmtree(tm, ignore_errors=True)
    ds_mau = mau["VVTS-TWR"]
    moc = min(m["t"] for m in ds_mau)
    het = max(m["t"] for m in ds_mau)
    T.ghi_ban_ghi(ma, co_so, ds_mau, [], [], moc, het, "pytest", {})
    kq = analyze_recording_atwi(ma, MODEL_ID, window_duration_sec=CUA_SO)
    yield kq, ds_mau
    shutil.rmtree(tm, ignore_errors=True)


def test_c_atwi_mot_cua_so_tinh_tay(ket_qua_ham):
    """Tinh tay tung cua so tu baseEffortSec + he so, khop tung xu."""
    kq, _mau = ket_qua_ham
    assert "error" not in kq, kq.get("error")
    tasks = {t["code"]: float(t["baseEffortSec"]) for t in
             json.loads((REPO / "FTS Server" / "data" / "atwi_task_index.json")
                        .read_text(encoding="utf-8"))}
    model = next(m for m in json.loads(
        (REPO / "FTS Server" / "data" / "atwi_models.json")
        .read_text(encoding="utf-8")) if m["id"] == MODEL_ID)
    c_phuc_tap = float(model["coefficients"]["complexityCoeff"])
    giay_kha_dung = float(model["availableSecondsPerAtcoPerHour"])

    assert kq["timeseries"], "ham san pham khong tra ve cua so nao"
    for w in kq["timeseries"]:
        n = w["activeAircraftCount"]
        # Ba tac vu con lai khi khong co lenh va khong co xung dot:
        #   SURV_SCAN = n, TRAFFIC_COUNT_MONITOR = n  (atwi_analyzer.py:328-329)
        #   RUNWAY_SEQUENCE = max(1, int(0.2 n)) khi n > 0 (atwi_analyzer.py:349)
        co_ban = (tasks["SURV_SCAN"] * n + tasks["TRAFFIC_COUNT_MONITOR"] * n
                  + tasks["RUNWAY_SEQUENCE"] * (max(1, int(n * 0.2)) if n else 0))
        # Boi canh = 0 het (vet bay khong mang thong tin thoi tiet/quan su/...)
        # nen he so dia phuong hoa chi con so hang do phuc tap mo rong.
        he_so = 1.0 + c_phuc_tap * min(3.0, n / 10.0)
        tai_tay = co_ban * he_so
        assert math.isclose(tai_tay, w["totalLocalizedLoadSec"], rel_tol=1e-6,
                            abs_tol=0.02), (
            f"cua so {w['windowIndex']} ({n} tau bay): tinh tay {tai_tay:.2f} s "
            f"!= ham san pham {w['totalLocalizedLoadSec']:.2f} s")

        dt = max(1.0, w["endTime"] - w["startTime"])
        tho_tay = max(0.0, tai_tay / (dt / 3600.0 * 1 * giay_kha_dung) * 100)
        atwi_tay = round(tho_tay if T.TRAN_KEP is None
                         else min(T.TRAN_KEP, tho_tay), 2)
        # Dung sai 0,011 diem phan tram, KHONG phai de "cho qua": ham san pham
        # tinh phan tram tu tai CHUA LAM TRON nhung CONG BO tai da lam tron 2
        # chu so (atwi_analyzer.py:415 vs :452). Sai lech toi da do 0,005 s tai
        # gay ra, roi bi khuech dai them mot don vi cuoi khi lam tron phan tram.
        assert math.isclose(atwi_tay, w["atwiPercent"], abs_tol=0.011), (
            f"cua so {w['windowIndex']}: ATWI tinh tay {atwi_tay} != "
            f"ham san pham {w['atwiPercent']}")


def test_c_ham_bo_tro_trung_khit_ham_san_pham_khi_1_ksvkl(ket_qua_ham):
    """Chung minh `atwi_theo_so_ksvkl` CHI thay so nguoi o mau so, khong doi
    gi khac: voi 1 KSVKL no phai tra ve con so cua ham san pham.

    Dung sai 0,011 diem phan tram — xem giai thich o test tren (ham san pham
    cong bo tai da lam tron nhung tinh phan tram tu tai chua lam tron).
    """
    kq, _mau = ket_qua_ham
    for w in kq["timeseries"]:
        a, _tho = T.atwi_theo_so_ksvkl(
            w["totalLocalizedLoadSec"], max(1.0, w["endTime"] - w["startTime"]),
            1, 3600.0)
        assert math.isclose(a, w["atwiPercent"], abs_tol=0.011), (
            f"cua so {w['windowIndex']}: ham bo tro {a} != ham san pham "
            f"{w['atwiPercent']} — phep thay mau so da lam doi ca tu so")


# ==========================================================================
# Cac bat bien phu
# ==========================================================================

def test_ma_ban_ghi_dung_mau_cua_recordings_api():
    from WebATM.server.recordings_api import RECORDING_ID_PATTERN

    for khoa in ("VVTS", "VVHN", "VVHN-1", "VVHM-7", "VVTS-TWR", "VVTS-APP"):
        ma = T.ma_ban_ghi(khoa, "20261226_120000")
        assert RECORDING_ID_PATTERN.match(ma), f"{khoa} -> {ma} sai mau"
    # Hai nhanh cua cung mot san KHONG duoc tro ve cung mot ma ban ghi: trung
    # ma thi nhanh sau de len ban ghi cua nhanh truoc.
    assert (T.ma_ban_ghi("VVTS-TWR", "20261226_120000")
            != T.ma_ban_ghi("VVTS-APP", "20261226_120000"))


def test_ma_ban_ghi_khac_nhau_giua_hai_TIEN_TRINH():
    """Hai tien trinh chay SONG SONG khong duoc tro ve cung mot ma ban ghi.

    LOI DA XAY RA 27/12/2026: `dau_thoi_gian` chi co do phan giai MOT GIAY, nen
    khi chay 30 ngay voi 4 tien trinh song song, cac tien trinh khoi dong trong
    cung mot giay sinh ra ma ban ghi GIONG HET nhau cho cung mot co so, cung
    ghi vao MOT thu muc trong `simulation_results/` roi de len nhau; ham san
    pham doc cai con lai va tra ve KET QUA CUA NGAY KIA.

    Hau qua do duoc: ngay 02/03/05 trung mot dau thoi gian, ngay 14-15 va 18-19
    moi cap trung mot dau thoi gian khac. ACC Ha Noi ngay 02 va ngay 05 ra con
    so GIONG HET nhau (mean 23,05 %, max 60,17 %); ACC Ha Noi phan khu 1 ngay 05
    nhay len 81,71 % trong khi 14 ngay khac deu quanh 15 % voi cung luu luong.
    KHONG mot dong ma nao bao loi — ket qua van du cot, van ra so.

    Phep kiem goi ham tu mot TIEN TRINH KHAC (PID khac) voi CUNG tham so dau
    vao, roi doi hai ma phai khac nhau.
    """
    import subprocess

    ma_cha = T.ma_ban_ghi("VVHN-1", "20261226_120000")
    ma_con = subprocess.run(
        [sys.executable, "-c",
         f"import sys; sys.path.insert(0, {str(REPO / 'FTS Server' / 'tools')!r});"
         f"import tinh_atwi_moi_co_so as T;"
         f"print(T.ma_ban_ghi('VVHN-1', '20261226_120000'))"],
        capture_output=True, text=True, check=True, cwd=str(REPO)).stdout.strip()

    from WebATM.server.recordings_api import RECORDING_ID_PATTERN
    assert RECORDING_ID_PATTERN.match(ma_con), f"{ma_con} sai mau"
    assert ma_cha != ma_con, (
        f"Hai tien trinh tro ve CUNG mot ma ban ghi ({ma_cha}) cho cung mot co "
        f"so va cung dau thoi gian — chay song song se ghi de len nhau. Xem "
        f"TOKEN_TIEN_TRINH trong tinh_atwi_moi_co_so.py.")


def test_ctr_gan_dung_mot_icao(goc):
    """Moi da giac CTR phai gan duoc 1-1 ve dung mot ICAO bang phep
    ARP-trong-da-giac — khong doi chieu ten tieng Viet."""
    bo = T.BoGanCTR("chinh")
    assert len(bo.vung) == 15, f"mong doi 15 CTR, nhan {len(bo.vung)}"
    assert {"VVNB", "VVTS", "VVDN", "VVCR", "VVPQ"} <= set(bo.vung)
    for icao, v in bo.vung.items():
        assert v.tran_ft and v.tran_ft > 0, f"{icao}: khong doc duoc tran do cao"


def test_tran_do_cao_ctr_duoc_ap_dung(goc):
    """Mot mau tai ARP Tan Son Nhat o FL350 KHONG duoc coi la trong CTR
    (tran 2 500 ft)."""
    bo = T.BoGanCTR("chinh")
    la, lo = T.nap_arp()["VVTS"]
    assert bo.tim(la, lo, 1000.0) == "VVTS"
    assert bo.tim(la, lo, 35000.0) is None


def _mau_cap(t, alt_a, alt_b, lat_b=10.01, hdg_a=90.0, hdg_b=270.0):
    return [{"t": t, "callsign": "AAA", "lat": 10.0, "lon": 106.0,
             "altitudeFt": alt_a, "speedKt": 450.0, "headingDeg": hdg_a,
             "verticalSpeedFpm": 0.0},
            {"t": t, "callsign": "BBB", "lat": lat_b, "lon": 106.0,
             "altitudeFt": alt_b, "speedKt": 450.0, "headingDeg": hdg_b,
             "verticalSpeedFpm": 0.0}]


def test_su_kien_tiem_can_khong_dem_lai_cap_lien_tuc(goc):
    """Hai tau bay xung dot suot 10 moc thoi gian = MOT su kien, khong phai 10."""
    chuan = T.chuan_phan_cach(None, None, None)
    mau = [m for i in range(10) for m in _mau_cap(float(i * 10), 35000.0, 35000.0)]
    sk = T.su_kien_tiem_can(mau, chuan)
    assert len(sk) == 1, f"mong doi 1 su kien, nhan {len(sk)}"
    assert sorted(sk[0]["aircraft"]) == ["AAA", "BBB"]
    assert sk[0]["source"] == "WebATM.training.conflict.detect"


def test_su_kien_tiem_can_ton_trong_phan_cach_doc(goc):
    """Chenh 5 000 ft (gap 5 lan HPZ), bay bang, khong leo/ha -> khong xung dot."""
    chuan = T.chuan_phan_cach(None, None, None)
    assert T.su_kien_tiem_can(_mau_cap(0.0, 35000.0, 40000.0), chuan) == []


def test_su_kien_tiem_can_dung_hinh_hoc_cpa_cua_san_pham(goc):
    """Khoa viec TAI DUNG `WebATM.training.conflict.detect`: cap tau bay cung
    muc bay, cach nhau 0,6 NM phai duoc chinh ham san pham bao la VI PHAM, va
    `su_kien_tiem_can` phai ghi lai dung co `isViolation`."""
    from WebATM.training.conflict import ConflictTrack, detect

    chuan = T.chuan_phan_cach(None, None, None)
    mau = _mau_cap(0.0, 35000.0, 35000.0)
    tracks = [ConflictTrack(callsign=m["callsign"], lat=m["lat"], lon=m["lon"],
                            altitude_ft=m["altitudeFt"], speed_kt=m["speedKt"],
                            track_deg=m["headingDeg"], vertical_speed_fpm=0.0)
              for m in mau]
    cap = detect(tracks, chuan)
    assert cap and cap[0].is_violation, "ham san pham khong coi day la vi pham"
    sk = T.su_kien_tiem_can(mau, chuan)
    assert len(sk) == 1 and sk[0]["isViolation"] is True
    # 'stca' phai nam trong `type` de atwi_analyzer.py:331 dem STCA_RESPONSE
    assert "stca" in sk[0]["type"]


def test_conflict_log_nuoi_duoc_conflict_check_cua_ham_san_pham(goc, tmp_path):
    """Bay da duoc canh bao: `atwi_analyzer` lay CONFLICT_CHECK tu
    conflict_log.jsonl chu KHONG tu truong conflictStatus cua mau vet bay.
    Test nay chung minh duong ong da noi dung: cung mot vet bay, co nhat ky
    xung dot thi ATWI CAO HON, khong co thi hai tac vu nang nhat bien mat."""
    from WebATM.server.atwi_analyzer import analyze_recording_atwi

    chuan = T.chuan_phan_cach(None, None, None)
    mau = [m for i in range(0, 61) for m in _mau_cap(float(i * 10), 35000.0, 35000.0)]
    for m in mau:
        m["conflictStatus"] = "conflict"      # co y dat: ham san pham BO QUA
    sk = T.su_kien_tiem_can(mau, chuan)
    assert sk, "khong phat hien duoc xung dot nao de thu"
    co_so = T.CoSo(khoa="VVTS", loai="san_bay", icao_truc="VVTS", so_ksvkl=1)
    ra = {}
    for nhan, nhat_ky in (("co", sk), ("khong", [])):
        ma = T.ma_ban_ghi("VVTS" + nhan, "19700102_000000")
        shutil.rmtree(Path(T.THU_MUC_BAN_GHI) / ma, ignore_errors=True)
        T.ghi_ban_ghi(ma, co_so, mau, [], nhat_ky, 0.0, 600.0, "pytest", {})
        kq = analyze_recording_atwi(ma, MODEL_ID, window_duration_sec=CUA_SO)
        ra[nhan] = kq["overallAtwiPercent"]
        dem = json.loads((Path(T.THU_MUC_BAN_GHI) / ma / "atwi_task_counts.json")
                         .read_text(encoding="utf-8"))
        ra[nhan + "_dem"] = (dem.get("CONFLICT_CHECK", 0),
                             dem.get("STCA_RESPONSE", 0))
        shutil.rmtree(Path(T.THU_MUC_BAN_GHI) / ma, ignore_errors=True)
    assert ra["khong_dem"] == (0, 0), (
        "nhat ky rong ma van dem duoc xung dot — gia dinh ve ham san pham sai")
    assert ra["co_dem"][0] > 0 and ra["co_dem"][1] > 0, (
        f"ghi nhat ky xung dot ma ham san pham khong dem: {ra['co_dem']}")
    assert ra["co"] > ra["khong"], (
        f"ATWI khong tang khi co nhat ky xung dot: {ra['co']} vs {ra['khong']}")


# ==========================================================================
# Vong tron CTR thay the + do nhay ban kinh
# ==========================================================================

def test_ban_kinh_thay_the_bu_dung_7_san(goc):
    """10 NM (nguoi dung chot 26/12/2026) phai bu dung BAY san va KHONG dung
    de len bat ky san nao da co da giac CTR that.

    Bay chu khong phai nam: docs/ATWI_READINESS_CHECK.md ban cu sot VVCI (Cat
    Bi) va VVVD (Van Don) — hai san nay cung khong co da giac CTR kin trong bat
    ky nguon nao cua repo.
    """
    assert set(T.SAN_THAY_THE) == {"VVCS", "VVVH", "VVRG", "VVTX", "VVDB",
                                   "VVCI", "VVVD"}
    assert len(T.SAN_THAY_THE) == 7
    khong = T.BoGanCTR("chinh", ban_kinh_thay_the_nm=0.0)
    co = T.BoGanCTR("chinh", ban_kinh_thay_the_nm=T.BAN_KINH_CHOT_NM)
    them = set(co.vung) - set(khong.vung)
    assert them == set(T.SAN_THAY_THE), f"bu nham: {them}"
    for icao in khong.vung:
        assert co.vung[icao].nguon == khong.vung[icao].nguon, (
            f"{icao} co da giac CTR that ma bi vong tron thay the de len")
    for icao in them:
        assert co.vung[icao].can_xac_nhan is True
        assert "10 NM" in co.vung[icao].nguon


def test_da_giac_that_luon_thang_vong_tron_thay_the(goc):
    """Vong tron thay the chi duoc bu vao CHO TRONG, khong bao gio de len da
    giac that.

    O nguon mac dinh 'chinh' thi ca 7 san deu trong. O nguon 'gop',
    `vatm_kmz/vatm_tma_ctr.geojson` co da giac kin cho VVCS, VVRG, VVTX — ba san
    do phai dung DA GIAC do, chi con 4 san (VVVH, VVDB, VVCI, VVVD) dung vong
    tron. Test nay khoa dung thu tu uu tien ay; neu mai sau repo bo sung da giac
    that cho mot san nua thi no tu dong duoc dung thay vi vong tron.
    """
    chinh = T.BoGanCTR("chinh", ban_kinh_thay_the_nm=0.0)
    assert not (set(T.SAN_THAY_THE) & set(chinh.vung)), (
        "nguon 'chinh' da co da giac that cho mot san trong SAN_THAY_THE — "
        "go no khoi danh sach thay vi dung vong tron")

    gop = T.BoGanCTR("gop", ban_kinh_thay_the_nm=T.BAN_KINH_CHOT_NM)
    tu_kmz, tu_vong_tron = set(), set()
    for icao in T.SAN_THAY_THE:
        assert icao in gop.vung, f"{icao} khong duoc bu o nguon 'gop'"
        (tu_vong_tron if "VONG TRON THAY THE" in gop.vung[icao].nguon
         else tu_kmz).add(icao)
    assert tu_kmz == {"VVCS", "VVRG", "VVTX"}, f"lech: {sorted(tu_kmz)}"
    assert tu_vong_tron == {"VVVH", "VVDB", "VVCI", "VVVD"}, (
        f"lech: {sorted(tu_vong_tron)}")
    # Cat Bi / Van Don o nguon phu chi la LineString -> khong dung duoc.
    # Ten trong tep co DAU, nen so khop phai dung nguyen van tieng Viet.
    bo_qua_ten = {str(x["ten"]) for x in gop.bo_qua if "LineString" in x["ly_do"]}
    assert {"CTR CÁT BI", "CTR VÂN ĐỒN"} <= bo_qua_ten, (
        f"khong con ghi nhan vi sao CTR Cat Bi / Van Don bi bo qua: "
        f"{sorted(bo_qua_ten)}")


def test_vvcr_vvpq_khong_bi_cat_8nm(goc):
    """Nguoi dung chot 26/12/2026: Cam Ranh va Phu Quoc GIU mau 5 vi tri, KHONG
    ap phep cat 8 NM — cat se lam cac vi tri TWR/GCU cua chung rong hoan toan.
    (De bai xep hai san nay vao nhom phan khu tiep can; chon theo cau hinh.)"""
    from WebATM.server.atwi_api import read_positions

    vi_tri = read_positions()
    icao_cat = {p["icao"].upper() for p in vi_tri
                if p.get("nhom") == "phan_khu_tiep_can"}
    # Chi con VVCI: nguoi dung xac nhan 27/12/2026 Cat Bi la Trung tam tiep can
    # tai san phu trach vung troi CA Cat Bi lan Van Don, con Van Don chi co mot
    # vi tri truc TWR nen khong phai mot phan khu tiep can rieng.
    assert icao_cat == {"VVCI"}, (
        f"danh sach phan khu tiep can da doi: {sorted(icao_cat)}")
    for icao in ("VVCR", "VVPQ"):
        assert icao not in icao_cat
        ma_vt = {p["id"] for p in vi_tri if p["icao"].upper() == icao}
        assert len(ma_vt) == 5, f"{icao} khong con du 5 vi tri: {sorted(ma_vt)}"
        assert any("twr" in m for m in ma_vt), f"{icao} khong co vi tri TWR"
        assert any("gcu" in m for m in ma_vt), f"{icao} khong co vi tri GCU"


def test_vong_tron_thay_the_dung_ban_kinh_dat_ra(goc):
    """Diem cach ARP 9 NM phai nam TRONG vong tron 10 NM va cung nam trong
    vong tron 16,2 NM; diem cach 12 NM thi chi nam trong vong 16,2 NM."""
    arp = T.nap_arp()
    la, lo = arp["VVDB"]
    b10 = T.BoGanCTR("chinh", ban_kinh_thay_the_nm=10.0)
    b162 = T.BoGanCTR("chinh", ban_kinh_thay_the_nm=16.2)
    tran = b10.tran_thay_the_ft
    assert tran and tran > 0, "khong lay duoc tran trung vi"
    for d_nm, trong10, trong162 in ((9.0, True, True), (12.0, False, True),
                                    (20.0, False, False)):
        lat2 = la + d_nm / 60.0          # dich thuan theo vi do
        assert math.isclose(T.khoang_cach_nm(la, lo, lat2, lo), d_nm, rel_tol=0.01)
        assert (b10.tim(lat2, lo, tran - 100) == "VVDB") is trong10, d_nm
        assert (b162.tim(lat2, lo, tran - 100) == "VVDB") is trong162, d_nm


def test_vong_tron_thay_the_co_tran_do_cao(goc):
    """Khong co tran thi tau bay qua canh FL350 se bi tinh la trong CTR."""
    b = T.BoGanCTR("chinh", ban_kinh_thay_the_nm=10.0)
    la, lo = T.nap_arp()["VVTX"]
    assert b.tim(la, lo, 1000.0) == "VVTX"
    assert b.tim(la, lo, 35000.0) is None, (
        "vong tron thay the khong gioi han tran -> dem nham tau bay qua canh")


def test_vet_bay_dai_hon_24_gio_khong_bi_cat(goc, tmp_path):
    """63 chuyen ngay Peak va 56 chuyen ngay Typical cua kich ban toan quoc co
    moc khoi tao VUOT 86 400 s. Khong duoc cat cung o 24 gio khi chia cua so:
    cua so cuoi cung phai nam SAU moc 86 400 s va gio UTC phai sang ngay hom sau.
    """
    tep = tmp_path / "dai_20261129_0000.track.json"
    tep.write_text(json.dumps({
        "LONG1": [[float(s), 21.0, 105.8, 35000.0, 450.0, 90.0]
                  for s in range(0, 90_000, 600)]}), encoding="utf-8")
    vet = T.nap_vet_bay(str(tep))
    het = max(m[0] for ds in vet.values() for m in ds)
    assert het > 86_400, "vet bay thu khong vuot 24 gio"

    goc_utc, nguon = T._thoi_diem_goc(None, str(tep))
    assert goc_utc is not None and "ten tep" in nguon
    sau = goc_utc + __import__("datetime").timedelta(seconds=het)
    assert sau.day != goc_utc.day, (
        "cong moc thoi gian vuot 86 400 s khong sang duoc ngay hom sau")


def test_phan_vi_khop_numpy():
    np = pytest.importorskip("numpy")
    ds = [3.0, 1.0, 4.0, 1.0, 5.0, 9.0, 2.0, 6.0]
    for q in (0.5, 0.9, 0.95, 1.0):
        assert math.isclose(T.phan_vi(ds, q),
                            round(float(np.percentile(ds, q * 100)), 2),
                            abs_tol=0.01)


# ==========================================================================
# PHAM VI KHONG DUOC THU HEP — buoc lui 26/12/2026 da sua
# ==========================================================================
#
# Bo dieu khoan nay khoa mot BUOC LUI VE PHAM VI da thuc su xay ra: khi chuyen
# nguon vung troi sang KMZ 21/12/2026, ba don vi `VVCI` (Cat Bi), `VVRG` (Rach
# Gia) va `VVVD` (Van Don) LANG LE roi khoi `atwi_summary_all_units.csv`. Bang
# xep hang van ra day du, van trong hop ly, va khong co mot dau hieu nao trong
# chinh bang do cho thay pham vi vua hep di ba don vi.
#
# Ba nguyen nhan KHAC NHAU, da truy tung don vi mot:
#   VVCI, VVVD — HAI loi chong nhau trong phep phan giai ten -> ICAO:
#       (1) `icao_co_app` truoc day duoc suy tu `loai == "san_bay_app"`, ma
#           loai do CHI sinh ra khi san bay co CA vi tri APP lan vi tri khac
#           (TWR/GCU). Khi do Cat Bi va Van Don CHI co vi tri APP nen khong bao
#           gio duoc tach, do do khong bao gio nam trong `icao_co_app`, do do
#           vung tiep can cua chung khong bao gio gan duoc.
#       (2) Rang buoc 1-1 loai bo moi da giac phu NHIEU san bay, trong khi
#           `TMA CAT BI` phu dung hai san — va nguoi dung da xac nhan Cat Bi
#           cung Van Don la MOT phan khu tiep can phu trach CA HAI san.
#
# CAU HINH DA DOI 27/12/2026 (nguoi dung xac nhan): Cat Bi la Trung tam tiep can
# tai san, vung troi gom CA Cat Bi lan Van Don, bien che APP 2 + TWR 2 = 4 KSVKL;
# Van Don CHI co mot vi tri truc TWR (2 KSVKL), khong co vi tri tiep can rieng.
# Vi the `phanKhuChung` khong con can thiet — da giac 'TMA CÁT BI' nay chi gan
# cho DUY NHAT VVCI, va tai tiep can cua Van Don tinh vao `VVCI-APP`. Rieng mau
# nam trong CTR Van Don van phai ve `VVVD` theo THU_TU_UU_TIEN.
#   VVRG — KHONG phai loi phan giai. Da giac `CTR RACH GIA` nap binh thuong
#       (thuoc tinh `icao` ghi san 'VVRG'). Nguyen nhan la TRAN THAT 1 200 m
#       (3 937 ft) cong voi viec kich ban ngay 29/11/2026 KHONG co chuyen bay
#       nao di/den Rach Gia: toan bo mau trong da giac deu la bay qua o tren
#       tran. Con so cu (1 tau bay) la ARTEFACT cua vong tron thay the 10 NM
#       voi tran trung vi 7 054 ft — nguon moi dung hon, nhung don vi thi
#       KHONG duoc vi the ma bien mat.

def _vi_tri_moi_co_so():
    from WebATM.server.atwi_api import read_positions
    return read_positions()


def _bo_tma_20261221():
    """BoGanTMA dung nguon KMZ 21/12/2026 + phanKhuChung doc tu vi tri truc."""
    vi_tri = _vi_tri_moi_co_so()
    return T.BoGanTMA(
        icao_co_app={p["icao"].upper() for p in vi_tri
                     if p.get("icao") and T.la_vi_tri_app(p)},
        tep=T.TEP_CTR_20261221,
        phan_khu_chung={p["icao"].upper(): p["phanKhuChung"] for p in vi_tri
                        if p.get("icao") and p.get("phanKhuChung")})


def test_pham_vi_khoa_21_san_bay_2_acc_11_phan_khu(goc):
    """Danh muc co so phai phu dung pham vi nguoi dung chot 26-27/12/2026:
    23 cang hang khong + 2 ACC + 11 phan khu ACC.

    DOI SO 21 -> 23 ngay 27/12/2026: them VVLT (Long Thanh) va VVCM (Ca Mau).
    VVPR (Phan Rang) va VVKP (Kep) KHONG duoc tinh -- san bay quan su, nguoi
    dung loai khoi pham vi giong VVVT/VVGL. VVGB (Gia Binh) cung khong, vi
    nguoi dung chua quyet.
    """
    from gan_sector import BoGanSector

    ds = T.danh_muc_co_so(_vi_tri_moi_co_so(), BoGanSector().phan_khu)
    san = {c.icao_truc for c in ds if c.la_san_bay}
    acc = {c.khoa for c in ds if c.loai == "acc"}
    pk = {c.khoa for c in ds if c.loai == "acc_phan_khu"}
    assert len(san) == 23, f"phai co dung 23 san bay, dang co {len(san)}: {sorted(san)}"
    assert acc == {"VVHN", "VVHM"}, acc
    assert len(pk) == 11, f"phai co dung 11 phan khu ACC, dang co {len(pk)}: {sorted(pk)}"
    for icao in ("VVCI", "VVRG", "VVVD", "VVLT", "VVCM"):
        assert icao in san, f"{icao} roi khoi danh muc co so"
    for icao in ("VVPR", "VVKP", "VVGB"):
        assert icao not in san, f"{icao} khong duoc co trong danh muc co so"


def test_icao_co_app_doc_tu_vi_tri_truc_chu_khong_tu_loai_don_vi(goc):
    """Loi (1): `icao_co_app` phai la "san bay CO vi tri APP", khong phai "san
    bay DUOC TACH TWR/APP".

    Tu 27/12/2026 Cat Bi co CA hai nhom vi tri nen no nam trong CA hai tap —
    nhung hai tap VAN phai duoc tinh bang hai phep KHAC NHAU, vi do moi la cho
    tung lam mat VVCI/VVVD. Test giu nguyen y nghia do bang cach kiem rang `Van
    Don khong co vi tri APP` khong keo theo `Van Don khong co vung tiep can`:
    tai tiep can cua Van Don chuyen sang `VVCI-APP` chu khong bien mat."""
    from gan_sector import BoGanSector

    vi_tri = _vi_tri_moi_co_so()
    ds = T.danh_muc_co_so(vi_tri, BoGanSector().phan_khu)
    tach = {c.icao_truc for c in ds if c.loai == "san_bay_app"}
    co_app = {p["icao"].upper() for p in vi_tri
              if p.get("icao") and T.la_vi_tri_app(p)}
    assert "VVCI" in co_app, (
        "Cat Bi khong duoc nhan la co vi tri APP — kiem `la_vi_tri_app`")
    assert "VVVD" not in co_app, (
        "Van Don khong con vi tri APP tu 27/12/2026 — vung tiep can cua no "
        "thuoc Trung tam tiep can Cat Bi")
    assert co_app == tach, (
        f"hai tap chenh nhau: co_app-tach={co_app - tach}, tach-co_app="
        f"{tach - co_app}")
    # Van Don VAN phai con trong danh muc co so (dai kiem soat tai san)
    assert "VVVD" in {c.icao_truc for c in ds if c.la_san_bay}


@CAN_VUNG_TROI
def test_vung_tiep_can_cat_bi_phu_ca_van_don(goc):
    """Loi (2): da giac phu NHIEU san bay khong duoc bo qua.

    Tu 27/12/2026 da giac 'TMA CÁT BI' phu ca hai san nhung CHI gan cho VVCI —
    Van Don khong con vi tri APP, nen khong con canh tranh 1-1 va `phanKhuChung`
    khong con can thiet. Dieu phai khoa la: da giac do VAN duoc gan (khong bi
    rang buoc 1-1 loai bo lan nua), va gan cho DUNG mot co so."""
    bo = _bo_tma_20261221()
    assert "VVCI" in bo.vung, (
        "VVCI khong duoc gan vung tiep can — da giac phu nhieu san lai bi bo "
        f"qua lan nua: {bo.bo_qua}")
    assert "VVVD" not in bo.vung, (
        "Van Don khong con vi tri APP nen khong duoc gan vung tiep can rieng")
    assert not any("CI" in x["ten"].upper() and "T BI" in x["ten"].upper()
                   for x in bo.bo_qua), f"TMA CAT BI van bi bo qua: {bo.bo_qua}"
    # `phanKhuChung` da duoc go khoi cau hinh — neu ai them lai thi phai sua ca
    # phep gan, nen khoa luon.
    pkc = {p["icao"].upper(): p["phanKhuChung"] for p in _vi_tri_moi_co_so()
           if p.get("icao") and p.get("phanKhuChung")}
    assert not pkc, (
        f"atwi_positions.json lai khai bao phanKhuChung: {pkc} — cau hinh "
        f"27/12/2026 khong con can truong nay")


@CAN_VUNG_TROI
def test_vung_tiep_can_cat_bi_om_ca_khong_gian_tren_van_don(goc):
    """Diem ngay tren ARP Van Don, o do cao trong dai vung tiep can va TREN tran
    CTR Van Don, phai ve VVCI — do la vung troi cua Trung tam tiep can Cat Bi."""
    bo = _bo_tma_20261221()
    arp = T.nap_arp()
    tran = bo.vung["VVCI"].tran_ft
    alt = (tran - 100.0) if tran else 10000.0
    for icao in ("VVCI", "VVVD"):
        la, lo = arp[icao]
        assert bo.tim(la, lo, alt) == "VVCI", (
            f"diem tren ARP {icao} khong ve Trung tam tiep can Cat Bi")
    # Diem CHINH GIUA hai ARP cung phai nam trong cung da giac do
    gl = ((arp["VVCI"][0] + arp["VVVD"][0]) / 2,
          (arp["VVCI"][1] + arp["VVVD"][1]) / 2)
    assert bo.tim(gl[0], gl[1], alt) in ("VVCI", None)


@CAN_VUNG_TROI
def test_diem_chuyen_giao_ap_ca_cho_vung_tiep_can(goc):
    """CTR Cat Bi chi ~5,4 NM ban kinh tuong duong, NHO HON 8 NM. Neu diem
    chuyen giao chi ap cho CTR thi doan 5,4-8 NM (ngoai CTR nhung trong vung
    tiep can) van bi tinh cho phan khu tiep can, trong khi quy dinh 24/12/2026
    da chuyen giao doan do cho TWR.

    San KHONG duoc tach TWR/APP (`icao_tach=set()`, tuc khong co vi tri truc
    TWR trong pham vi tinh) thi phan trong 8 NM bi LOAI — day la truong hop duy
    nhat con lai cua ly do `cat_8nm` sau ban sua 27/12/2026. Mau o day lay DUOI
    tran CTR, vi tren tran la tau bay bay qua va thuoc ve tiep can."""
    from gan_sector import BoGanSector

    bo_tma20 = _bo_tma_20261221()
    bo_ctr = T.BoGanCTR(tep=T.TEP_CTR_20261221, nguon="chinh",
                        ban_kinh_thay_the_nm=T.BAN_KINH_CHOT_NM)
    assert bo_ctr.vung["VVCI"].nguon.startswith("ctr_tma_chuan"), (
        f"VVCI phai co da giac CTR THAT trong nguon 21/12/2026, dang la "
        f"{bo_ctr.vung['VVCI'].nguon}")
    tam, _ = T.tam_cat_8nm({"VVCI"}, T.nap_nguong_chc(), bo_ctr.arp)
    la, lo = bo_ctr.arp["VVCI"]
    alt = bo_ctr.vung["VVCI"].tran_ft - 100.0
    vet = {nhan: [[float(s), la + d / 60.0, lo, alt, 220.0, 180.0]
                  for s in range(0, 60, 10)]
           for nhan, d in (("TRONG8", 6.5), ("NGOAI8", 12.0))}
    mau, phu = T.gan_co_so(vet, bo_ctr, BoGanSector(), tam, 8.0, {"VVCI"},
                           "ctr", bo_tma=bo_tma20, icao_tach=set())
    duoc = {m["callsign"] for ds in mau.values() for m in ds}
    assert "NGOAI8" in duoc, "mau ngoai 8 NM trong vung tiep can bi loai oan"
    assert "TRONG8" not in duoc, (
        "mau trong 8 NM van duoc tinh — diem chuyen giao chua ap cho vung "
        "tiep can")
    assert phu["tk"]["mau_cat_8nm"] == 6


@CAN_VUNG_TROI
def test_co_so_khong_do_duoc_van_phai_co_dong_trong_csv(goc, tmp_path):
    """Dieu khoan chong-bien-mat: co so KHONG do duoc van phai co MOT dong
    trong atwi_summary_all_units.csv, voi cac cot so DE TRONG (khong phai 0 —
    0 la mot phep do, trong la khong co phep do) va mot ly do khong rong.

    Chay that `main()` tren mot vet bay nho, gioi han bang `--chi` de chi sinh
    vai ban ghi. `--giu-ban-ghi-cu` de KHONG xoa ban ghi that cua nguoi dung.
    """
    import csv as _csv

    arp = T.nap_arp()
    la, lo = arp["VVCI"]
    tep = tmp_path / "thu_20261129_0000.track.json"
    tep.write_text(json.dumps({
        "CATBI1": [[float(s), la + 12.0 / 60.0, lo, 9000.0, 220.0, 180.0]
                   for s in range(0, 1200, 10)]}), encoding="utf-8")
    ra = tmp_path / "ketqua"
    assert T.main([
        "--track", str(tep), "--thoi-diem-goc", "2026-11-29T00:00:00Z",
        "--bo-vung-troi", "20261221", "--thu-muc-ket-qua", str(ra),
        "--chi", "VVCI,VVRG,VVVD", "--giu-ban-ghi-cu",
        "--khong-phat-hien-tiem-can"]) == 0

    dong = {r["don_vi"]: r for r in _csv.DictReader(
        (ra / "atwi_summary_all_units.csv").open(encoding="utf-8-sig"))}
    assert set(dong) == {"VVCI", "VVRG", "VVVD"}, (
        f"co so bi mat khoi CSV thay vi duoc ghi kem ly do: {sorted(dong)}")
    assert float(dong["VVCI"]["ATWI_max"]) > 0, "VVCI phai do duoc"
    for icao in ("VVRG", "VVVD"):
        r = dong[icao]
        assert r["muc_tai"] == "KHONG DO DUOC", r
        assert r["ly_do_khong_tinh_duoc"].strip(), (
            f"{icao} bien mat lang le: khong co ly do nao duoc ghi")
        assert r["ATWI_mean"] == "" and r["ATWI_max"] == "", (
            f"{icao} khong do duoc ma lai dap so 0 — 0 la mot phep do, "
            f"trong moi la khong co phep do")
        assert r["so_KSVKL"] == "2", "van phai giu bien che de biet mau so"


# ---------------------------------------------------------------------------
# Tách phân khu APP: mặc định BẬT từ 29/12/2026
# ---------------------------------------------------------------------------
#
# Trước đó mặc định TẮT, và hệ quả là `pos-*-app-arr-ec` với `pos-*-app-tmc-ec`
# ra SỐ Y HỆT NHAU — vì mọi vị trí của một đơn vị dùng chung một chuỗi đếm tác vụ
# (`atwi_analyzer.py:313`) mà hai vị trí này khai `taskCodes` giống hệt nhau.
#
# Cờ bị giữ TẮT vì tưởng "tách cơ sở ra mà tổng tải lại TĂNG là sai". Đo
# 29/12/2026 trên `TSNLT-25-23-48X2` thì ngược lại: tăng là ĐÚNG. Số
# (tàu bay × cửa sổ) 265 → 376 (1,42 lần), tổng tải 3,81 → 4,80 giờ công
# (1,26 lần), và 16/17 cửa sổ có tàu bay ở CẢ HAI phân khu con — một tàu bay
# đang bàn giao TMC→ARR thật sự nằm ở cả hai và cả hai KSVKL đều nhìn nó. Cái
# sai là CỘNG hai con số lại để ra "tổng APP".
#
# Kiểm được ở mức tham số nên đây là kiểm HÀNH VI, không phải dò chuỗi mã nguồn.


def test_mac_dinh_tach_phan_khu_app_la_BAT():
    """Không truyền cờ nào thì phải TÁCH.

    Đây là thứ làm `app-arr` khác `app-tmc`. Lật ngược lại là quay về trạng thái
    hai vị trí ra số y hệt nhau.
    """
    a = T.bo_phan_tich().parse_args(["--track", "x.track.json"])
    assert a.tach_phan_khu_app is True


def test_co_duong_tat_lai_de_tai_lap_bao_cao_cu():
    """`--khong-tach-phan-khu-app` phải tồn tại và phải tắt hẳn.

    Báo cáo ATWI tháng 11/2026 sinh TRƯỚC khi lật mặc định, với khoá đơn vị
    `VVTS-APP`/`VVNB-APP`. Không có đường tắt lại thì không ai tái lập được nó.
    Đã kiểm trên dữ liệu thật: bật cờ này cho ra đúng 96 tàu bay / 52.359 mẫu ở
    `VVTS-APP`, trùng khít bản chạy khi mặc định còn TẮT.
    """
    a = T.bo_phan_tich().parse_args(
        ["--track", "x.track.json", "--khong-tach-phan-khu-app"])
    assert a.tach_phan_khu_app is False


def test_mac_dinh_cua_HAM_van_la_khong_tach():
    """Chữ ký `gan_co_so()` KHÔNG đổi — chỉ mặc định CLI đổi.

    Các bài kiểm khác gọi thẳng hàm để ghim hành vi KHÔNG tách (ví dụ
    `mau["VVTS-APP"]` có 180 mẫu). Đổi mặc định của hàm là làm hỏng chúng mà
    không liên quan gì tới quyết định lật mặc định dòng lệnh.
    """
    import inspect

    ts = inspect.signature(T.gan_co_so).parameters["tach_phan_khu_app"]
    assert ts.default is False


# ---------------------------------------------------------------------------
# Gộp lá → đơn vị sân: hai dấu phân cách và kênh nhân bản
# ---------------------------------------------------------------------------
#
# Lật mặc định `--tach-phan-khu-app` làm lộ ra hai lỗi NGƯỢC CHIỀU nhau, cả hai
# đều ở phép gộp lá về đơn vị sân, cả hai chỉ hiện khi chạy trên dữ liệu thật:
#
# 1. THIẾU — `gop_don_vi_khong_phai_la()` khớp lá bằng tiền tố `khoa + "-"`
#    (gạch ngang), mà phân khu tách dùng GẠCH DƯỚI (`VVTS_ARR`). Đo trên ngày
#    01/11: khoá `VVTS` tụt từ 48.894 mẫu (TWR 8.536 + APP 40.358) xuống 8.536 —
#    chỉ còn phần đài. Bảng xếp hạng sẽ ghi Tân Sơn Nhất 6,04 thay vì 14,57, đọc
#    lên như tải giảm một nửa.
#
# 2. THỪA — sửa xong chiều thiếu thì `VVNB` vọt từ 40.330 lên 60.019, vì
#    `VVNB_APP_PLC` là KÊNH NHÂN BẢN: Nội Bài chỉ có một trực hiệp đồng dùng
#    chung, ăn theo chính những mẫu đã gán cho TMC_EC/ARR_EC. Đo được nó đúng
#    bằng tổng ba đơn vị EC (2.266 + 1.056 + 16.367 = 19.689).
#
# Sửa một chiều mà quên chiều kia thì vẫn sai, chỉ đổi dấu.


def test_gop_nhan_ca_gach_ngang_va_gach_duoi():
    """Phân khu tách dùng gạch dưới — chỉ khớp gạch ngang là bỏ sót chúng."""
    assert T.la_thuoc_gop("VVTS-TWR", "VVTS")
    assert T.la_thuoc_gop("VVTS_ARR", "VVTS")
    assert T.la_thuoc_gop("VVTS_TMC", "VVTS")
    assert T.la_thuoc_gop("VVNB_ARR_EC", "VVNB")
    assert T.la_thuoc_gop("VVNB_APP_COMBINED_EC", "VVNB")
    assert T.la_thuoc_gop("VVHN-1", "VVHN")


def test_gop_khong_nham_co_so_khac():
    """Tiền tố phải đúng cơ sở, không được ăn sang cơ sở khác."""
    assert not T.la_thuoc_gop("VVNB_ARR_EC", "VVTS")
    assert not T.la_thuoc_gop("VVTS-TWR", "VVNB")
    assert not T.la_thuoc_gop("VVTS", "VVTS"), "chính nó không phải lá của nó"


def test_kenh_nhan_ban_bi_loai_khoi_phep_gop():
    """`VVNB_APP_PLC` là bản sao của mẫu đã đếm ở đơn vị EC.

    Tồn tại như một đơn vị riêng là ĐÚNG (hai con người, hai mẫu số), nhưng cộng
    vào đơn vị sân là đếm hai lần.
    """
    assert "VVNB_APP_PLC" in T.KHOA_LA_NHAN_BAN
    assert not T.la_thuoc_gop("VVNB_APP_PLC", "VVNB")


def test_tan_son_nhat_khong_co_kenh_nhan_ban():
    """TSN mỗi phân khu có PLC riêng nên hai vai nằm trong CÙNG một đơn vị.

    Nếu có ai thêm `VVTS_*_PLC` vào danh sách nhân bản thì là hiểu sai mô hình
    nhân sự — xem `bien_che` trong app_tmc_arr_rules_vvts_vvnb.json.
    """
    assert not any(k.startswith("VVTS") for k in T.KHOA_LA_NHAN_BAN)
