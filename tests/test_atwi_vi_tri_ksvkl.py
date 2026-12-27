"""Kiem chung DOC LAP du lieu vi tri KSVKL trong atwi_positions.json.

Doc thang file du lieu va tu tinh lai tu dau -- KHONG dung lai bat ky ham nao
cua bo sinh du lieu. Muc dich: bat loi that, khong phai chung minh bo sinh tu
nhat quan voi chinh no.

LICH SU SUA TEP NAY (27/12/2026) -- doc truoc khi sua tiep
---------------------------------------------------------
Ban dau tep nay khoa mo hinh "01 KSVKL lam ca hai vai o dai nho"
(`atcoCount: 1`, moi co so le DUNG 01 vi tri). Nguoi dung DA BAC BO mo hinh do:
cau "o cac dai KSKL nho cong viec cua EC va PLC NHU NHAU" (quy dinh 24/12/2026)
bi doc nham thanh "mot nguoi lam ca hai". Hau qua do luong: Lien Khuong xep tren
Da Nang trong bang ATWI, vi mau so cua Lien Khuong chi con mot nua.

Nguoi dung xac nhan 26/12/2026: MOI vi tri truc deu co ca EC va PLC -- tuc moi
dai le la 02 KSVKL, khong phai 01. Xac nhan 27/12/2026 bo sung bon quyet dinh
bien che con thieu (xem `BIEN_CHE_KSVKL` ben duoi).

Vi vay toan bo phep kiem ve SO vi tri da duoc viet lai theo mo hinh cap EC/PLC.
Cac phep kiem ve NGUON va ve trang thai du thao duoc GIU NGUYEN -- chung khong
dinh gi den bien che va van dang bat loi that.

Can cu doi chieu
----------------
  1. Quy dinh cua nguoi dung 24/12/2026 (san le: tai tinh cho toan bo CTR, tu
     khi vao CTR den khi ha canh; EC va PLC cung bo ma tac vu).
  2. Nguoi dung xac nhan 26/12/2026: moi vi tri truc co ca EC va PLC; chi APP
     Noi Bai va APP Tan Son Nhat tach hai phan khu TMC/ARR.
  3. Nguoi dung xac nhan 27/12/2026: Van Don chi co TWR; vung tiep can Cat Bi
     bao gom ca Van Don; KSVKL dai kiem soat tai san phai NHIN DUONG CHC
     (ma RUNWAY_VISUAL_SCAN); Ca Mau giong Can Tho; Kep va Phan Rang la san
     QUAN SU -> loai khoi pham vi.
  4. MANOP APP/TWR Tan Son Nhat PB 05 / ban thao PB 06; MANOP APP/TWR Noi Bai
     PB 04 (QD 934/QD-CHK). Ban trich: docs/MANOP_VI_TRI_TRUC_TSN_NB.md.
  5. Tai lieu khai thac Trung tam KSKL Long Thanh TLKT.QLBMN-LT PB 01 (hieu luc
     15/12/2025) muc 2.8.2.1.
  6. Tai lieu khai thac Dai KSKL Ca Mau PB 04 (da ky, kem QD 9513/QD-QLB, hieu
     luc 18/12/2026) muc 2.8.2.1.

Chay: .venv/Scripts/python.exe -m pytest tests/test_atwi_vi_tri_ksvkl.py -q
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

DATA = Path("FTS Server/data")
F_POS = DATA / "atwi_positions.json"
F_TASK = DATA / "atwi_task_index.json"

# ---------------------------------------------------------------- bien che
# So KSVKL cua tung co so, KHONG tinh vi tri GCU (GCU bi loai khoi mau so ATWI
# boi `_la_gcu()` trong tools/tinh_atwi_moi_co_so.py). Chot 26-27/12/2026.
BIEN_CHE_KSVKL = {
    # cang quoc te tach phan khu tiep can
    "VVTS": 6,   # APP 4 (ARR: EC+PLC, TMC: EC+PLC) + TWR 2
    "VVNB": 5,   # APP 3 (ARR EC, TMC EC, 01 PLC DUNG CHUNG) + TWR 2
    "VVDN": 4,   # APP 2 + TWR 2
    "VVCR": 4,
    "VVPQ": 4,
    "VVCI": 4,   # APP 2 + TWR 2
    # dai kiem soat tai san, khong co phan khu tiep can tai cho
    "VVVD": 2,
    "VVLT": 2,
    # san le: 01 cap EC + PLC phu trach toan bo CTR
    "VVBM": 2, "VVCA": 2, "VVCM": 2, "VVCS": 2, "VVCT": 2, "VVDB": 2,
    "VVDH": 2, "VVDL": 2, "VVPB": 2, "VVPC": 2, "VVPK": 2, "VVRG": 2,
    "VVTH": 2, "VVTX": 2, "VVVH": 2,
    # co so kiem soat duong dai
    "VVHN": 8,   # 4 phan khu x (EC + PLC)
    "VVHM": 14,  # 7 phan khu x (EC + PLC)
}

# 14 san le: 01 cap EC+PLC phu trach TOAN BO CTR. VVCT va VVTH duoc xep vao
# nhom nay 26/12/2026; VVCM duoc xep vao 27/12/2026 ("CM giong nhu Can tho").
SAN_LE = {
    "VVDB", "VVVH", "VVTX", "VVDH", "VVPB", "VVCA", "VVPC", "VVPK", "VVDL",
    "VVBM", "VVRG", "VVCM", "VVCS", "VVCT", "VVTH",
}
# Dai kiem soat tai san KHONG co phan khu tiep can dat tai cho: tai vung tiep
# can tinh o co so khac, nen vi tri TWR o day KHONG mang du bo ma tac vu.
DAI_SAN_TWR_ONLY = {"VVVD", "VVLT"}
# San bay QUAN SU -- nguoi dung loai khoi pham vi 27/12/2026, giong VVVT/VVGL.
SAN_QUAN_SU_LOAI_TRU = {"VVPR", "VVKP"}
# Nguoi dung CHUA quyet -- khong duoc tu y tao cau hinh (xem test cuoi tep).
CHUA_QUYET = {"VVGB"}
# Co so co phan khu tiep can dat tai cho
CO_APP_TAI_CHO = {"VVTS", "VVNB", "VVDN", "VVCR", "VVPQ", "VVCI"}
# Chi hai co so nay tach APP thanh hai phan khu ARR + TMC (chot 26/12/2026)
TACH_ARR_TMC = {"VVTS", "VVNB"}

# Hai co so KIEM SOAT DUONG DAI (ACC) -- khong phai san bay. Ma dung theo quy
# uoc san co cua du an: cot fir_id trong du lieu ADS-B dung VVHN cho FIR Ha Noi
# va VVHM cho FIR Ho Chi Minh (studies.json: "VVHM FIR / HCM ACC").
ACC = {"VVHN", "VVHM"}
SO_PHAN_KHU = {"VVHN": 4, "VVHM": 7}
# Nang luc dieu hanh tung phan khu (tau bay/gio) -- ghi nguyen van trong MANOP,
# xac minh tai nguon 27/12/2026 bang PyMuPDF (ACC HN PB07 tr.51-53; du thao
# ACC HCM PB09 tr.106-114).
NANG_LUC_PHAN_KHU = {
    "VVHN": {"1": 60, "2": 52, "3": 52, "4": 60},
    "VVHM": {"1": 60, "2": 72, "3": 72, "4": 72, "5": 72, "6": 60, "7": 52},
}
# ACC khong co duong CHC va khong co khu di chuyen mat dat
TAC_VU_KHONG_AP_DUNG_CHO_ACC = {
    "RUNWAY_SEQUENCE", "AIRPORT_SURFACE_FEEDBACK", "RUNWAY_VISUAL_SCAN",
}

# Bo ma tac vu theo VAI, chot 26/12/2026 va bo sung RUNWAY_VISUAL_SCAN
# 27/12/2026. EC = DIEU HANH BAY; PLC = HIEP DONG VOI CAC DON VI LIEN QUAN.
EC_LOI = {
    "SURV_SCAN", "CONFLICT_CHECK", "STCA_RESPONSE", "VECTOR_OR_DIRECT",
    "ALTITUDE_CHANGE", "SPEED_CONTROL", "WEATHER_DEVIATION",
}
PLC_LOI = {
    "HANDOFF_COORD", "CROSS_SECTOR_COORD", "MILITARY_COORD", "SYSTEM_DEGRADED",
    "TRAFFIC_COUNT_MONITOR",
}
# Chi dai kiem soat tai san moi co hai ma nay
CHI_DAI_SAN = {"RUNWAY_SEQUENCE", "RUNWAY_VISUAL_SCAN"}

# NO KY THUAT DA BIET, ghi nhan 27/12/2026 -- KHONG phai ngoai le vinh vien.
# Ba vi tri nay chua duoc ap bo ma theo vai khi nguoi dung chot 26/12/2026; cac
# co so khac (VVCR, VVDN, VVTS, VVNB, ACC) thi da ap. Chung dang DEM TRUNG tai.
# KHONG sua trong dot nay vi se lam lech so lieu ATWI cua VVCI/VVPQ so voi cac
# bao cao da sinh (FTS Server/scenario/BaoCao_ATWI_28CoSo.md va cac tep
# atwi_* khac) -- phai sinh lai bao cao cung luc, la mot viec rieng.
# Phep kiem duoi day GHIM dung ba vi tri nay: them vi tri lech moi se do, ma
# SUA xong mot trong ba cung se do (de buoc go khoi danh sach).
LECH_VAI_DA_BIET = {
    "pos-vvci-app-phankhu-ec": (
        "Cap APP Cat Bi mang bo ma Y HET NHAU (13 ma) -- vai EC/PLC chua duoc "
        "tach. Ngoai ra con mang RUNWAY_SEQUENCE trong khi VVCI DA co cap TWR "
        "rieng cung mang ma do -> tai sap xep thu tu cat/ha canh bi dem 2 lan."
    ),
    "pos-vvci-app-phankhu-plc": (
        "Nhu tren -- hai ban ghi giong het nhau nen tai cua ca hai vai bi dem "
        "day du o CA HAI vi tri."
    ),
    "pos-vvpq-app-exec": (
        "Vi tri dieu hanh APP Phu Quoc mang them 3 ma hiep dong "
        "(MILITARY_COORD, SYSTEM_DEGRADED, TRAFFIC_COUNT_MONITOR) trong khi "
        "pos-vvpq-app-coord chi co 2 ma -- phan cong lech khoi chot 26/12/2026."
    ),
}


@pytest.fixture(scope="module")
def vi_tri() -> list[dict]:
    return json.loads(F_POS.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def ma_tac_vu() -> set[str]:
    return {t["code"] for t in json.loads(F_TASK.read_text(encoding="utf-8"))}


def _cua(vi_tri: list[dict], icao: str) -> list[dict]:
    return [p for p in vi_tri if p["icao"] == icao]


def _la_gcu(p: dict) -> bool:
    """Giong `_la_gcu()` trong tools/tinh_atwi_moi_co_so.py: hau to `-gcu`."""
    return p["id"].endswith("-gcu")


# --------------------------------------------------------------- toan ven
def test_moi_truong_bat_buoc_deu_co(vi_tri):
    bat_buoc = {"id", "icao", "name", "nameEn", "description", "taskCodes",
                "atcoCount", "source", "createdAt", "updatedAt"}
    for p in vi_tri:
        thieu = bat_buoc - set(p)
        assert not thieu, f"{p.get('id')} thieu truong: {sorted(thieu)}"


def test_id_duy_nhat(vi_tri):
    ids = [p["id"] for p in vi_tri]
    trung = {i for i in ids if ids.count(i) > 1}
    assert not trung, f"id bi trung: {sorted(trung)}"


def test_moi_ma_tac_vu_deu_ton_tai_trong_bang_tac_vu(vi_tri, ma_tac_vu):
    """Loi nay lam vi tri am tham bao 0 % ma khong ai biet."""
    for p in vi_tri:
        la = set(p["taskCodes"]) - ma_tac_vu
        assert not la, f"{p['id']} tham chieu ma tac vu khong ton tai: {sorted(la)}"


def test_atco_count_hop_le(vi_tri):
    for p in vi_tri:
        assert isinstance(p["atcoCount"], int) and p["atcoCount"] >= 1, \
            f"{p['id']} co atcoCount khong hop le: {p['atcoCount']!r}"


def test_icao_dung_dinh_dang(vi_tri):
    for p in vi_tri:
        ic = p["icao"]
        assert len(ic) == 4 and ic.isupper() and ic.startswith("VV"), \
            f"{p['id']} co icao la: {ic!r}"


def test_moi_vi_tri_deu_dan_nguon(vi_tri):
    """Du lieu to chuc khong duoc bia -- phai dan nguon phan cong.

    Truong `nguon` ghi ma tai lieu + phien ban + ngay hieu luc + so muc, kem
    canh bao neu ban trong kho la du thao chua ky.
    """
    for p in vi_tri:
        assert p.get("nguon"), f"{p['id']} khong dan nguon phan cong"
        assert len(p["nguon"]) > 80, \
            f"{p['id']} co nguon qua so sai, khong doi chieu duoc: {p['nguon']!r}"


def test_vi_tri_khong_co_tac_vu_phai_giai_trinh(vi_tri):
    """Vi tri bao 0 % phai noi RO vi sao, neu khong se bi hieu la loi du lieu.

    Hai truong hop hop le: (a) vai tro chua co ma tac vu nao anh xa dung trong
    mo hinh 15 tac vu; (b) vi tri giam sat thuan tuy. Ca hai deu phai noi ro
    trong `description`.
    """
    for p in vi_tri:
        if p["taskCodes"]:
            continue
        mo_ta = p["description"].lower()
        assert ("chưa có task" in mo_ta or "chua co task" in mo_ta
                or "chưa có mã" in mo_ta or "chua co ma" in mo_ta), (
            f"{p['id']} khong co tac vu nao nhung description khong giai trinh "
            f"vi sao -- se bi doc nham la loi du lieu"
        )


# ------------------------------------------------------------- bien che
@pytest.mark.parametrize("icao", sorted(BIEN_CHE_KSVKL))
def test_bien_che_ksvkl_dung_nhu_da_chot(vi_tri, icao):
    """So KSVKL (khong tinh GCU) phai dung bang da chot 26-27/12/2026.

    DOI SO 27/12/2026: truoc do tep nay khoa `atcoCount: 1` va DUNG 01 vi tri
    cho moi dai le, tuc mo hinh "mot nguoi lam ca hai vai". Nguoi dung da bac bo
    (xem docstring dau tep): moi vi tri truc co ca EC va PLC.
    """
    cua_san = _cua(vi_tri, icao)
    assert cua_san, f"{icao} khong co vi tri nao trong cau hinh"
    so = sum(p["atcoCount"] for p in cua_san if not _la_gcu(p))
    assert so == BIEN_CHE_KSVKL[icao], (
        f"{icao} phai co {BIEN_CHE_KSVKL[icao]} KSVKL (khong tinh GCU), dang co "
        f"{so}: {sorted(p['id'] for p in cua_san)}"
    )


@pytest.mark.parametrize("icao", sorted(BIEN_CHE_KSVKL))
def test_moi_co_so_deu_co_ca_ec_va_plc(vi_tri, icao):
    """Nguoi dung xac nhan 26/12/2026: MOI vi tri truc deu co ca EC va PLC.

    Day la phep kiem thay cho `test_san_le_co_dung_01_vi_tri_01_nguoi` cu --
    phep kiem do khoa dung mo hinh ma nguoi dung bac bo.
    """
    ids = [p["id"] for p in _cua(vi_tri, icao) if not _la_gcu(p)]
    assert any(i.endswith("-ec") or "-ec-" in i or "-exec" in i for i in ids), \
        f"{icao} khong co vi tri EC nao: {sorted(ids)}"
    assert any(i.endswith("-plc") or "-plc-" in i or "coord" in i for i in ids), \
        f"{icao} khong co vi tri PLC/hiep dong nao: {sorted(ids)}"


@pytest.mark.parametrize("icao", sorted(BIEN_CHE_KSVKL))
def test_moi_vi_tri_chi_khai_01_nguoi(vi_tri, icao):
    """Mot ban ghi = mot cho ngoi. So nguoi the hien bang SO BAN GHI.

    Khai `atcoCount > 1` se lam bao cao chia tai cua nhieu nguoi vao mot dong,
    mat kha nang doi chieu tung vai EC/PLC.
    """
    for p in _cua(vi_tri, icao):
        assert p["atcoCount"] == 1, \
            f"{p['id']} khai atcoCount={p['atcoCount']}, phai la 1"


# ------------------------------------------------------- 14 san le (02 nguoi)
@pytest.mark.parametrize("icao", sorted(SAN_LE))
def test_san_le_dung_mot_cap_ctr_ec_plc(vi_tri, icao):
    """San le: 01 cap EC + PLC phu trach TOAN BO CTR, ma `pos-<icao>-ctr-{ec,plc}`.

    Quy uoc ma phai giu: `la_vi_tri_app()` nhan dien APP bang chuoi `-app`
    trong id, nen ma san le KHONG duoc chua `-app`, neu khong tai se bi xep
    nham vao cum APP.
    """
    ids = {p["id"] for p in _cua(vi_tri, icao)}
    mong = {f"pos-{icao.lower()}-ctr-ec", f"pos-{icao.lower()}-ctr-plc"}
    assert ids == mong, f"{icao}: mong {sorted(mong)}, dang co {sorted(ids)}"
    for p in _cua(vi_tri, icao):
        assert p.get("nhom") == "san_le", \
            f"{p['id']} phai thuoc nhom san_le, dang la {p.get('nhom')!r}"
        assert "-app" not in p["id"], \
            f"{p['id']} chua '-app' -> se bi xep nham vao cum APP"


@pytest.mark.parametrize("icao", sorted(SAN_LE))
def test_san_le_ec_va_plc_cung_bo_ma_tac_vu(vi_tri, ma_tac_vu, icao):
    """Quy dinh 24/12/2026: o dai KSKL nho cong viec EC va PLC NHU NHAU.

    Hai vi tri vi vay mang CUNG bo ma. Khong gan AIRPORT_SURFACE_FEEDBACK vi
    pham vi quy dinh dung o luc ha canh, khong gom di chuyen mat dat.
    """
    cua_san = _cua(vi_tri, icao)
    bo = [set(p["taskCodes"]) for p in cua_san]
    assert bo[0] == bo[1], (
        f"{icao}: EC va PLC phai cung bo ma tac vu, lech: "
        f"{sorted(bo[0] ^ bo[1])}"
    )
    mong = ma_tac_vu - {"AIRPORT_SURFACE_FEEDBACK"}
    assert bo[0] == mong, (
        f"{icao} phai gom du {len(mong)} ma (tru AIRPORT_SURFACE_FEEDBACK), "
        f"lech: {sorted(bo[0] ^ mong)}"
    )


# --------------------------------------- dai kiem soat tai san khong co APP
@pytest.mark.parametrize("icao", sorted(DAI_SAN_TWR_ONLY))
def test_dai_san_twr_only_khong_co_vi_tri_app(vi_tri, icao):
    """Van Don va Long Thanh KHONG co phan khu tiep can dat tai cho.

    Van Don: vung tiep can thuoc Trung tam kiem soat tiep can - tai san Cat Bi
    (nguoi dung xac nhan 27/12/2026), tai tinh vao VVCI-APP.
    Long Thanh: TLKT.QLBMN-LT muc 4.3.14.3.1 (tr.165) goi thang phan khu la
    "APP TSN (ARR Long Thanh)" -- dich vu tiep can do APP Tan Son Nhat dam
    nhiem, tai tinh vao VVTS-APP.
    Tao vi tri APP o day la bia dat VA se dem trung tai da tinh o co so kia.
    """
    sai = [p["id"] for p in _cua(vi_tri, icao) if "app" in p["id"].lower()]
    assert not sai, f"{icao} khong co dich vu tiep can tai cho, nhung co: {sai}"


@pytest.mark.parametrize("icao", sorted(DAI_SAN_TWR_ONLY))
def test_dai_san_twr_only_khong_co_gcu_hay_delivery(vi_tri, icao):
    """Khong tai lieu nao bo tri truc rieng GCU/Delivery cho hai dai nay.

    TLKT.QLBMN-LT muc 2.8.2.1 liet ke du bon loai kip truc (dieu hanh bay 03
    vi tri, ky thuat 07, danh tin hieu 01, an ninh 02) va KHONG co GCU/Delivery.
    """
    sai = [p["id"] for p in _cua(vi_tri, icao)
           if "gcu" in p["id"].lower() or "delivery" in p["id"].lower()]
    assert not sai, f"{icao} khong bo tri truc GCU/Delivery, nhung co: {sai}"


@pytest.mark.parametrize("icao", sorted(DAI_SAN_TWR_ONLY))
def test_dai_san_twr_only_khong_gom_du_bo_ma(vi_tri, ma_tac_vu, icao):
    """Vi tri TWR o day KHONG duoc mang du bo ma tac vu.

    Mang du se dem trung voi vi tri APP cua co so dam nhiem vung tiep can
    (VVCI-APP cho Van Don, VVTS-APP cho Long Thanh).
    """
    for p in _cua(vi_tri, icao):
        assert set(p["taskCodes"]) != ma_tac_vu, (
            f"{p['id']}: vung tiep can do co so khac dam nhiem, vi tri TWR "
            f"khong duoc gan du bo ma (se dem trung tai)"
        )


# ----------------------------------------------------- Long Thanh (VVLT)
def test_vvlt_dung_mot_cap_twr_theo_tlkt(vi_tri):
    """TLKT.QLBMN-LT muc 2.8.2.1 (tr.58): 01 kip truong + 01 dieu hanh + 01 hiep dong.

    Mo hinh hoa thanh 01 cap EC + PLC = 02 KSVKL. Vi tri KIP TRUONG khong duoc
    tao, nhat quan voi quy uoc san co cua cau hinh: mo hinh 15 tac vu chua co ma
    nao cho viec quan ly kip nen them vao chi lam phinh mau so voi tai bang 0
    (docs/MANOP_VI_TRI_TRUC_TSN_NB.md muc 6.2 y 3 -- cung ly do da bo Kip truong
    cua TSN va Noi Bai).
    """
    ids = {p["id"] for p in _cua(vi_tri, "VVLT")}
    assert ids == {"pos-vvlt-twr-ec", "pos-vvlt-twr-plc"}, sorted(ids)


def test_vvlt_gan_co_can_xac_nhan_vi_lech_chi_dao(vi_tri):
    """VVLT lech voi chi dao mieng cua nguoi dung 27/12/2026 -- phai ghi RO.

    Nguoi dung noi "LT giong nhu NB va TSN", ham y APP tach ARR+TMC cong TWR
    cong GCU = 06 KSVKL. Tai lieu khai thac TLKT.QLBMN-LT (DA BAN HANH, hieu
    luc 15/12/2025) noi nguoc lai ca ba y. Cau hinh theo tai lieu, nhung phai
    treo co de nguoi dung thay va xac nhan lai -- khong duoc im lang.
    """
    for p in _cua(vi_tri, "VVLT"):
        assert p.get("can_xac_nhan") is True, \
            f"{p['id']} thieu co can_xac_nhan"
        ly_do = (p.get("can_xac_nhan_ly_do") or "").upper()
        assert "27/12/2026" in ly_do, \
            f"{p['id']} khong dan ngay chi dao bi lech"
        assert "NB VA TSN" in ly_do or "NB VÀ TSN" in ly_do, \
            f"{p['id']} khong trich nguyen van chi dao bi lech"


def test_vvlt_nguon_dan_du_ba_y_cua_tai_lieu(vi_tri):
    """Nguon cua VVLT phai dan du ca ba y lam no khac khuon TSN/Noi Bai."""
    for p in _cua(vi_tri, "VVLT"):
        ng = p["nguon"]
        assert "TLKT.QLBMN-LT" in ng, f"{p['id']} thieu ma tai lieu"
        assert "15/12/2025" in ng, f"{p['id']} thieu ngay hieu luc"
        assert "2.8.2.1" in ng, f"{p['id']} thieu so muc vi tri lam viec"
        assert "APP TSN (ARR Long Thanh)" in ng, \
            f"{p['id']} khong dan cau goi thang phan khu thuoc APP Tan Son Nhat"


# --------------------------------------------------------- Ca Mau (VVCM)
def test_vvcm_co_trong_cau_hinh(vi_tri):
    """Nguoi dung quyet 27/12/2026: "CM giong nhu Can tho".

    Truoc do Ca Mau KHONG he co vi tri truc nao trong cau hinh, du da nam trong
    danh sach san le cua quy dinh 24/12/2026 -- mot lo hong da ghi nhan o
    docs/MANOP_VI_TRI_TRUC_TSN_NB.md muc 6.3.
    """
    assert _cua(vi_tri, "VVCM"), "VVCM khong co vi tri nao trong cau hinh"


def test_vvcm_khop_voi_tai_lieu_da_ky(vi_tri):
    """Tai lieu khai thac Dai KSKL Ca Mau PB 04 DOC LAP xac nhan con so 02.

    Muc 2.8.2.1 (PDF tr.70): "Kip truc dieu hanh bay - Gom 02 vi tri: + 01 vi
    tri dieu hanh (kiem quan ly kip truc). + 01 vi tri hiep dong." Day la ban
    DA KY SO (kem QD 9513/QD-QLB, hieu luc 18/12/2026), khong phai du thao --
    hiem trong bo tai lieu nay, nen phai dan ro trang thai do.
    """
    for p in _cua(vi_tri, "VVCM"):
        ng = p["nguon"]
        assert "9513/QD-QLB" in ng, f"{p['id']} thieu so quyet dinh ban hanh"
        assert "18/12/2026" in ng, f"{p['id']} thieu ngay hieu luc"
        assert "DA KY SO" in ng.upper(), \
            f"{p['id']} khong ghi ro day la ban da ky (khac cac du thao con lai)"


# --------------------------------------------------------- Cat Bi (VVCI)
def test_vvci_tach_app_va_twr(vi_tri):
    """MANOP Cat Bi muc 2.8.2.1 tach bach ca APP lan TWR, moi ben mot cap.

    APP va TWR la HAI co so co van ban hiep dong voi nhau va chuyen giao kiem
    soat cho nhau -- khong the do cung mot nguoi dam nhiem.
    """
    ids = {p["id"] for p in _cua(vi_tri, "VVCI")}
    assert ids == {"pos-vvci-app-phankhu-ec", "pos-vvci-app-phankhu-plc",
                   "pos-vvci-twr-ec", "pos-vvci-twr-plc"}, sorted(ids)


def test_vvci_app_phuc_vu_ca_van_don(vi_tri):
    """APP Cat Bi cung cap dich vu cho CA Cat Bi VA Van Don.

    Khu vuc trach nhiem la 02 nua cung tron 30NM tam ARP Cat Bi va DVOR/DME
    Van Don noi bang hai tiep tuyen -- mot vung hop nhat, khong chia phan khu.
    Nguoi dung xac nhan 27/12/2026.
    """
    p = next(x for x in vi_tri if x["id"] == "pos-vvci-app-phankhu-ec")
    mo_ta = p["description"]
    assert "Van Don" in mo_ta or "Vân Đồn" in mo_ta, \
        "pos-vvci-app-phankhu-ec khong ghi ro co phuc vu Van Don"


def test_vvci_khong_co_truc_rieng_gcu_hay_delivery(vi_tri):
    """MANOP Cat Bi KHONG bo tri truc rieng GCU/Delivery.

    Phan vi du huan lenh co nhac "GCU Cat Bi"/"contact GROUND" nhung danh muc
    vi tri truc (2.8.2.1) khong he co -- nghi sot mau tu MANOP Noi Bai. Tao vi
    tri GCU/Delivery rieng cho Cat Bi la bia dat.
    """
    sai = [p["id"] for p in _cua(vi_tri, "VVCI")
           if "gcu" in p["id"].lower() or "delivery" in p["id"].lower()]
    assert not sai, f"VVCI khong bo tri truc GCU/Delivery rieng, nhung co: {sai}"


def test_vvci_canh_bao_du_thao_chua_ky(vi_tri):
    """MANOP Cat Bi trong kho la du thao Phong Khong luu, CHUA KY BAN HANH."""
    for p in _cua(vi_tri, "VVCI"):
        assert "CHUA KY BAN HANH" in (p.get("nguon") or ""), \
            f"{p['id']} khong canh bao ve trang thai du thao"


# ------------------------------------------------- Tan Son Nhat (VVTS)
def test_vvts_tach_arr_va_tmc_moi_phan_khu_mot_cap(vi_tri):
    """MANOP TSN muc 2.6.2.1: ARR (DH+HD) va TMC (DH+HD) -- hai cap DAY DU.

    Khac Noi Bai (01 hiep dong dung chung). Day la cho de nham nhat giua hai
    co so, xem docs/MANOP_VI_TRI_TRUC_TSN_NB.md muc 4.4.
    """
    ids = {p["id"] for p in _cua(vi_tri, "VVTS")}
    for can in ("pos-vvts-app-arr-ec", "pos-vvts-app-arr-plc",
                "pos-vvts-app-tmc-ec", "pos-vvts-app-tmc-plc",
                "pos-vvts-twr-ec", "pos-vvts-twr-plc"):
        assert can in ids, f"VVTS thieu vi tri {can}"


def test_vvts_nguon_canh_bao_du_thao_pb06(vi_tri):
    """Ban TSN trong kho la du thao PB 06, so quyet dinh phe chuan de trong."""
    for p in _cua(vi_tri, "VVTS"):
        ng = p["nguon"]
        assert "15/12/2025" in ng, f"{p['id']} thieu ngay hieu luc PB 05"
        assert "DE TRONG" in ng.upper(), \
            f"{p['id']} khong canh bao so quyet dinh phe chuan PB 06 con de trong"


# ------------------------------------------------------- Noi Bai (VVNB)
def test_vvnb_app_chi_co_mot_vi_tri_hiep_dong(vi_tri):
    """MANOP Noi Bai PB 04 muc 2.2.1 (tr.11-12): 01 hiep dong DUNG CHUNG.

    APP Noi Bai = 02 dieu hanh (ARR, TMC) + 01 hiep dong = 03 KSVKL, khac Tan
    Son Nhat (04). Tao hai vi tri hiep dong cho Noi Bai la bia dat.
    """
    app = [p for p in _cua(vi_tri, "VVNB") if "-app" in p["id"]]
    hd = [p["id"] for p in app if p["id"].endswith("-plc")]
    assert len(hd) == 1, f"APP Noi Bai phai co dung 01 vi tri hiep dong: {hd}"
    assert len(app) == 3, f"APP Noi Bai phai co 03 vi tri: {sorted(p['id'] for p in app)}"


def test_vvnb_gcu_khong_chia_phan_khu(vi_tri):
    """KHAC Tan Son Nhat: GCU Noi Bai chi co 01 vi tri dieu hanh.

    Da quet 275 trang MANOP Noi Bai: khong co chuoi GCU1/GCU 1/GCU2 nao. Tao
    GCU1/GCU2 cho Noi Bai la bia dat theo mau Tan Son Nhat.
    """
    sai = [p["id"] for p in _cua(vi_tri, "VVNB")
           if "gcu1" in p["id"] or "gcu2" in p["id"]]
    assert not sai, f"GCU Noi Bai khong chia phan khu, nhung co: {sai}"


def test_vvnb_nguon_dan_quyet_dinh_ban_hanh(vi_tri):
    """Noi Bai la mot trong it co so co ban DA BAN HANH -- phai dan so QD."""
    for p in _cua(vi_tri, "VVNB"):
        ng = p["nguon"]
        assert "934/QD-CHK" in ng, f"{p['id']} thieu so quyet dinh ban hanh"
        assert "05/5/2024" in ng, f"{p['id']} thieu ngay hieu luc"


# ------------------------------------------------- phan khu tiep can tai cho
@pytest.mark.parametrize("icao", sorted(CO_APP_TAI_CHO))
def test_co_so_co_app_tai_cho_phai_co_vi_tri_app(vi_tri, icao):
    """Ma vi tri APP phai chua `-app`.

    Bat bien cua bo tinh: `la_vi_tri_app()` nhan dien APP bang chuoi `-app`
    trong id (tools/tinh_atwi_moi_co_so.py). Dat ten khac se lam toan bo tai
    vung tiep can bien mat khoi cum <ICAO>-APP ma khong ai biet.
    """
    app = [p for p in _cua(vi_tri, icao) if "-app" in p["id"]]
    assert app, f"{icao} co phan khu tiep can tai cho nhung khong co vi tri -app"


@pytest.mark.parametrize("icao", sorted(TACH_ARR_TMC))
def test_chi_tsn_va_noi_bai_tach_arr_tmc(vi_tri, icao):
    """Nguoi dung chot 26/12/2026: "chi moi app NB, TSN co 2 phan khu TMC va ARR"."""
    ids = {p["id"] for p in _cua(vi_tri, icao)}
    assert any("arr" in i for i in ids), f"{icao} thieu phan khu ARR"
    assert any("tmc" in i for i in ids), f"{icao} thieu phan khu TMC"


@pytest.mark.parametrize("icao", sorted(CO_APP_TAI_CHO - TACH_ARR_TMC))
def test_co_so_con_lai_khong_tach_arr_tmc(vi_tri, icao):
    """VVDN, VVCR, VVPQ, VVCI giu APP mot phan khu (01 cap EC+PLC).

    Tach them phan khu cho cac co so nay se chia nho mau so ma khong co tai
    lieu nao chong lung -- dung loai loi da lam Dien Bien ngang Da Nang.
    """
    sai = [p["id"] for p in _cua(vi_tri, icao)
           if "arr" in p["id"] or "tmc" in p["id"]]
    assert not sai, f"{icao} khong duoc tach ARR/TMC, nhung co: {sai}"


def test_vvpq_co_hai_vi_tri_app_theo_pb06(vi_tri):
    """Ban thao PB 06: "+ 01 vi tri dieu hanh APP PQ; + 01 vi tri hiep dong APP PQ"."""
    pq = {p["id"] for p in _cua(vi_tri, "VVPQ")}
    assert {"pos-vvpq-app-exec", "pos-vvpq-app-coord"} <= pq, sorted(pq)


def test_vvpq_app_nguon_dan_du_can_cu_phap_ly(vi_tri):
    """APP Phu Quoc la phan khu moi -- phai dan ca hai quyet dinh nen tang."""
    for p in _cua(vi_tri, "VVPQ"):
        if "-app" not in p["id"]:
            continue
        ng = p["nguon"]
        assert "1699/CHK-QLHDB" in ng, f"{p['id']} thieu QD CONOPS vung troi"
        assert "2878/QD-QLB" in ng, f"{p['id']} thieu QD de an thiet lap phan khu"
        assert "CHUA duoc phe chuan" in ng, \
            f"{p['id']} khong canh bao phan APP PQ chua duoc phe chuan"


@pytest.mark.parametrize("icao", ["VVDN", "VVCR"])
def test_co_so_chua_doi_chieu_manop_phai_noi_ro(vi_tri, icao):
    """Da Nang va Cam Ranh CHUA doi chieu MANOP rieng -- khong duoc im lang.

    Neu khong ghi, nguoi doc se tuong bien che o day cung co tai lieu chong
    lung nhu TSN/Noi Bai/Long Thanh/Ca Mau.
    """
    for p in _cua(vi_tri, icao):
        ng = p["nguon"].upper()
        assert "CHUA DOI CHIEU MANOP" in ng, \
            f"{p['id']} khong ghi ro la chua doi chieu MANOP rieng cua co so"


# ------------------------------------- ACC: co so kiem soat duong dai
@pytest.mark.parametrize("ma", sorted(ACC))
def test_acc_du_so_phan_khu(vi_tri, ma):
    """ACC Ha Noi 04 phan khu, ACC Ho Chi Minh 07 phan khu."""
    pk = {str(p["phanKhu"]) for p in _cua(vi_tri, ma) if p.get("phanKhu")}
    assert len(pk) == SO_PHAN_KHU[ma], (
        f"{ma} phai co {SO_PHAN_KHU[ma]} phan khu, dang co {len(pk)}: {sorted(pk)}"
    )


@pytest.mark.parametrize("ma", sorted(ACC))
def test_acc_moi_phan_khu_co_ca_ec_va_plc(vi_tri, ma):
    """MANOP: tai MOI phan khu co 01 vi tri dieu hanh + 01 vi tri hiep dong."""
    for so in NANG_LUC_PHAN_KHU[ma]:
        for vai in ("ec", "plc"):
            pid = f"pos-{ma.lower()}-pk{so}-{vai}"
            assert any(p["id"] == pid for p in vi_tri), f"thieu {pid}"


@pytest.mark.parametrize("ma", sorted(ACC))
def test_acc_khong_gan_tac_vu_duong_chc_va_mat_dat(vi_tri, ma):
    """ACC khong co duong CHC va khong co khu di chuyen mat dat.

    Gan RUNWAY_SEQUENCE / RUNWAY_VISUAL_SCAN / AIRPORT_SURFACE_FEEDBACK cho ACC
    la bia tai: khong co tac vu do o co so kiem soat duong dai.
    """
    for p in _cua(vi_tri, ma):
        thua = set(p["taskCodes"]) & TAC_VU_KHONG_AP_DUNG_CHO_ACC
        assert not thua, f"{p['id']} gan tac vu khong ap dung cho ACC: {sorted(thua)}"


@pytest.mark.parametrize("ma", sorted(ACC))
def test_acc_ghi_nang_luc_tung_phan_khu(vi_tri, ma):
    """Nang luc dieu hanh la con so dinh luong duy nhat MANOP cho rieng phan khu.

    Thieu no thi khong doi chieu duoc ATWI do duoc voi nang luc cong bo. Con so
    nam o truong `nguon` (noi chua trich dan), khong phai `description`.
    """
    for so, nang_luc in NANG_LUC_PHAN_KHU[ma].items():
        for vai in ("ec", "plc"):
            p = next(x for x in vi_tri if x["id"] == f"pos-{ma.lower()}-pk{so}-{vai}")
            assert f"{nang_luc} tau bay/gio" in p["nguon"], (
                f"{p['id']} khong ghi nang luc {nang_luc} tau bay/gio trong nguon"
            )


def test_acc_hcm_canh_bao_chua_phe_duyet(vi_tri):
    """Du thao PB 09 ACC HCM co so quyet dinh phe duyet BO TRONG.

    Khong canh bao thi so lieu de bi dung nhu da duoc phe chuan.
    """
    for p in _cua(vi_tri, "VVHM"):
        assert "CHUA DUOC PHE DUYET" in (p.get("nguon") or ""), \
            f"{p['id']} khong canh bao ve trang thai du thao"


def test_acc_ha_noi_pk4_la_vung_uy_quyen(vi_tri):
    """Phan khu 4 ACC Ha Noi la vung troi UY QUYEN cua ACC Ho Chi Minh.

    MANOP ACC Ha Noi PB 07 muc 4.1.1 (PDF tr.51): ACC Ha Noi chiu trach nhiem
    trong FIR Ha Noi "va phan vung troi uy quyen cua ACC Ho Chi Minh (theo mo ta
    Phan khu 4 cua ACC Ha Noi duoi day)". Khong ghi ro thi se bi dem trung tai
    khi cong gop hai ACC.
    """
    for vai in ("ec", "plc"):
        p = next(x for x in vi_tri if x["id"] == f"pos-vvhn-pk4-{vai}")
        assert "UY QUYEN" in p["nguon"].upper(), \
            f"{p['id']} khong ghi ro day la vung troi uy quyen cua ACC HCM"


# ------------------------------------------------------- bo ma theo vai
def test_ec_khong_mang_ma_hiep_dong_va_nguoc_lai(vi_tri):
    """EC = DIEU HANH BAY, PLC = HIEP DONG. Chot 26/12/2026.

    Hoi quy cho loi cu: PLC tung mang bo ma = EC + HANDOFF_COORD +
    CROSS_SECTOR_COORD, tuc PLC van vector tau bay va cap huan lenh do cao --
    sai ban chat phan cong, va lam tai bi dem hai lan.
    Dai le (nhom san_le) duoc MIEN: quy dinh 24/12/2026 noi ro o dai nho cong
    viec cua EC va PLC NHU NHAU.
    """
    for p in vi_tri:
        if (p.get("nhom") == "san_le" or not p["taskCodes"]
                or p["id"] in LECH_VAI_DA_BIET):
            continue
        tv = set(p["taskCodes"])
        if p["id"].endswith("-ec") or p["id"].endswith("-exec"):
            thua = tv & PLC_LOI
            assert not thua, \
                f"{p['id']} la EC nhung mang ma hiep dong: {sorted(thua)}"
        elif p["id"].endswith("-plc") or p["id"].endswith("-coord"):
            thua = tv & EC_LOI
            assert not thua, \
                f"{p['id']} la PLC nhung mang ma dieu hanh bay: {sorted(thua)}"


def test_chi_dai_san_moi_nhin_duong_chc(vi_tri):
    """RUNWAY_SEQUENCE / RUNWAY_VISUAL_SCAN chi co nghia o dai kiem soat tai san.

    Them 27/12/2026 theo xac nhan cua chuyen gia van hanh: KSVKL dai kiem soat
    tai san ngoai nhin man hinh giam sat con phai NHIN DUONG CHC. Gan ma nay cho
    vi tri APP hay ACC la bia tai -- va o co so co ca APP lan TWR thi con lam
    tai bi dem hai lan.
    """
    for p in vi_tri:
        if not (set(p["taskCodes"]) & CHI_DAI_SAN) or p["id"] in LECH_VAI_DA_BIET:
            continue
        assert "-app" not in p["id"] and p["icao"] not in ACC, (
            f"{p['id']} mang ma dai san ({sorted(set(p['taskCodes']) & CHI_DAI_SAN)}) "
            f"nhung khong phai vi tri dai kiem soat tai san"
        )


@pytest.mark.parametrize("pid", sorted(LECH_VAI_DA_BIET))
def test_lech_vai_da_biet_van_dung_nhu_da_ghi(vi_tri, pid):
    """GHIM no ky thuat: ba vi tri chua ap bo ma theo vai (chi tiet o
    `LECH_VAI_DA_BIET`).

    Phep kiem nay co chu dich DO khi no duoc sua xong -- luc do hay go muc do
    khoi `LECH_VAI_DA_BIET` va sinh lai cac bao cao ATWI cua VVCI/VVPQ. Khong
    dung `skip` vi test bi skip la test chet: no se khong bao gi khi ai do sua
    hay lam hong them.
    """
    p = next((x for x in vi_tri if x["id"] == pid), None)
    assert p is not None, (
        f"{pid} khong con trong cau hinh -- neu da bo han thi go muc nay khoi "
        f"LECH_VAI_DA_BIET"
    )
    tv = set(p["taskCodes"])
    con_lech = bool(
        (tv & PLC_LOI and tv & EC_LOI) or (tv & CHI_DAI_SAN and "-app" in pid)
    )
    assert con_lech, (
        f"{pid} DA DUOC SUA (bo ma hien tai: {sorted(tv)}). Hay go no khoi "
        f"LECH_VAI_DA_BIET va sinh lai bao cao ATWI cua co so nay."
    )


# ------------------------------------------------------------ pham vi
def test_du_25_co_so(vi_tri):
    """25 co so = 23 san bay + 02 co so kiem soat duong dai.

    DOI SO 27/12/2026: truoc do phep kiem nay doi 28 co so, trong do co VVGB
    (Gia Binh) va hai san QUAN SU VVKP (Kep), VVPR (Phan Rang). Nguoi dung
    27/12/2026 loai hai san quan su khoi pham vi (giong VVVT, VVGL) va CHUA
    quyet ve Gia Binh.
    """
    icaos = {p["icao"] for p in vi_tri}
    can = SAN_LE | CO_APP_TAI_CHO | DAI_SAN_TWR_ONLY | ACC
    assert len(can) == 25, f"danh muc doi chieu phai co 25 co so, dang {len(can)}"
    assert icaos == can, (
        f"thieu: {sorted(can - icaos)} | thua: {sorted(icaos - can)}"
    )


@pytest.mark.parametrize("icao", sorted(SAN_QUAN_SU_LOAI_TRU))
def test_san_quan_su_khong_co_trong_cau_hinh(vi_tri, icao):
    """Kep va Phan Rang la san bay QUAN SU -- nguoi dung loai 27/12/2026.

    Nguyen van: "PR va KP la san bay quan su". Xu ly giong VVVT (Vung Tau) va
    VVGL (Gia Lam): KHONG co cau hinh bien che. Truoc do cau hinh tung tao vi
    tri cho hai san nay kem canh bao -- nhung canh bao khong ngan duoc viec so
    lieu bi dung lam can cu dinh bien, nen nguoi dung chon loai han.
    """
    assert not _cua(vi_tri, icao), (
        f"{icao} la san bay quan su, da bi loai khoi pham vi 27/12/2026, nhung "
        f"van co: {[p['id'] for p in _cua(vi_tri, icao)]}"
    )


@pytest.mark.parametrize("icao", sorted(CHUA_QUYET))
def test_khong_tu_y_tao_cau_hinh_khi_nguoi_dung_chua_quyet(vi_tri, icao):
    """Gia Binh: nguoi dung CHUA noi gi -- khong duoc tu quyet thay.

    Quyet dinh 27/12/2026 liet ke Long Thanh, Ca Mau, Phan Rang, Kep nhung
    KHONG nhac Gia Binh. Gia Binh cung chua co du lieu phuong thuc bay (PTB)
    trong du an -- chi co so do mat dat tho -- nen khong suy ra duoc che do khai
    thac. Tu tao cau hinh o day se de lot vao bang xep hang ATWI mot co so khong
    ai xac nhan, dung loai loi da lam Dien Bien ngang Da Nang.
    """
    assert not _cua(vi_tri, icao), (
        f"{icao} chua duoc nguoi dung quyet dinh ma da co cau hinh: "
        f"{[p['id'] for p in _cua(vi_tri, icao)]} -- phai HOI truoc"
    )
