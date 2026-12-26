"""Kiem chung DOC LAP du lieu vi tri KSVKL trong atwi_positions.json.

Doc thang file du lieu va tu tinh lai tu dau -- KHONG dung lai bat ky ham nao
cua bo sinh du lieu. Muc dich: bat loi that, khong phai chung minh bo sinh tu
nhat quan voi chinh no.

Can cu doi chieu:
  1. Quy dinh cua nguoi dung 24/12/2026 (13 san le = 01 nguoi toan CTR;
     03 phan khu tiep can = 01 nguoi, CTR -> chuyen giao TWR tai 8 NM).
  2. MANOP APP/TWR Tan Son Nhat PB 05 / ban thao PB 06.
  3. Tai lieu khai thac Trung tam KSKL Long Thanh TLKT.QLBMN-LT PB 01.

Chay: .venv/Scripts/python.exe -m pytest tests/test_atwi_vi_tri_ksvkl.py -q
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

DATA = Path("FTS Server/data")
F_POS = DATA / "atwi_positions.json"
F_TASK = DATA / "atwi_task_index.json"

# 13 san le: tai tinh cho 01 nguoi trong TOAN BO CTR (quy dinh 24/12/2026)
SAN_LE_13 = {
    "VVDB", "VVVH", "VVTX", "VVDH", "VVPB", "VVCA", "VVPC",
    "VVPK", "VVDL", "VVBM", "VVRG", "VVCM", "VVCS",
}
# 05 san con lai trong kho du lieu du an -- nguoi dung yeu cau tao het
# 25/12/2026. Chua duoc phan loai trong quy dinh 24/12 nen moi san phai co
# ly do xac nhan RIENG (xem test_san_le_them_phai_neu_ly_do_rieng).
SAN_LE_THEM = {"VVCT", "VVTH", "VVGB", "VVKP", "VVPR", "VVVD"}
SAN_LE = SAN_LE_13 | SAN_LE_THEM
# San bay QUAN SU -- chua xac nhan VATM co bo tri KSVKL truc hay khong
SAN_QUAN_SU = {"VVKP", "VVPR"}
# 03 phan khu tiep can: Cat Bi-Van Don (dat tai VVCI), Cam Ranh, Phu Quoc
PHAN_KHU_TIEP_CAN = {"VVCI", "VVCR", "VVPQ"}
# Cam Ranh GOP vi tri tiep can voi vi tri tai san thanh 01 -- nguoi dung xac
# nhan 25/12/2026 ("cam ranh thi giong app cat bi"), nen vi tri cua no mang day
# du 14 tac vu.
PHAN_KHU_GOP_01_NGUOI = {"VVCR"}
# Cat Bi va Phu Quoc TACH APP/TWR, moi ben mot cap dieu hanh + hiep dong:
#   Cat Bi  -- MANOP TLKT.QLBMB-APP/TWR CBI muc 2.8.2.1 ghi 05 vi tri, tach
#              bach ca APP lan TWR (nguoi dung quyet 26/12/2026 sau khi doi
#              chieu tai lieu; truoc do tam gop thanh 01 theo uoc luong ban dau)
#   Phu Quoc-- ban thao MANOP PB 06 dat 02 vi tri APP Phu Quoc tai tang 4 ATCC
#              Ho Chi Minh, KHONG cung nguoi voi TWR Phu Quoc
PHAN_KHU_TACH_APP_TWR = PHAN_KHU_TIEP_CAN - PHAN_KHU_GOP_01_NGUOI
# Moc chuyen giao 8 NM chi co nghia khi APP va TWR la HAI nguoi khac nhau.
# Cam Ranh gop 01 nguoi va khong co san ve tinh -> dieu hanh LIEN TUC, khong co
# buoc chuyen giao nao de ghi moc.
CO_MOC_CHUYEN_GIAO_8NM = PHAN_KHU_TACH_APP_TWR

# Hai co so KIEM SOAT DUONG DAI (ACC) -- khong phai san bay. Ma dung theo quy
# uoc san co cua du an: cot fir_id trong du lieu ADS-B dung VVHN cho FIR Ha Noi
# va VVHM cho FIR Ho Chi Minh (studies.json: "VVHM FIR / HCM ACC").
ACC = {"VVHN", "VVHM"}
SO_PHAN_KHU = {"VVHN": 4, "VVHM": 7}
# Nang luc dieu hanh tung phan khu (tau bay/gio) -- ghi nguyen van trong MANOP
NANG_LUC_PHAN_KHU = {
    "VVHN": {"1": 60, "2": 52, "3": 52, "4": 60},
    "VVHM": {"1": 60, "2": 72, "3": 72, "4": 72, "5": 72, "6": 60, "7": 52},
}
# ACC khong co duong CHC va khong co khu di chuyen mat dat
TAC_VU_KHONG_AP_DUNG_CHO_ACC = {"RUNWAY_SEQUENCE", "AIRPORT_SURFACE_FEEDBACK"}


@pytest.fixture(scope="module")
def vi_tri() -> list[dict]:
    return json.loads(F_POS.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def ma_tac_vu() -> set[str]:
    return {t["code"] for t in json.loads(F_TASK.read_text(encoding="utf-8"))}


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


# -------------------------------------------------- co "chiu tai" nhat quan
def test_co_chiu_tai_khop_voi_viec_co_tac_vu(vi_tri):
    """chiuTaiATWI phai phan anh dung thuc te co tac vu hay khong.

    Day la co de giao dien/bao cao phan biet 'vi tri giam sat khong chiu tai'
    voi 'vi tri chiu tai nhung QUEN anh xa tac vu' -- loi thu hai tung lam 5
    vi tri hiep dong luon bao 0 %.
    """
    for p in vi_tri:
        assert "chiuTaiATWI" in p, f"{p['id']} thieu co chiuTaiATWI"
        assert p["chiuTaiATWI"] == bool(p["taskCodes"]), (
            f"{p['id']}: chiuTaiATWI={p['chiuTaiATWI']} nhung co "
            f"{len(p['taskCodes'])} tac vu"
        )


def test_vi_tri_khong_chiu_tai_phai_giai_trinh(vi_tri):
    """Vi tri bao 0 % phai noi RO vi sao, neu khong se bi hieu la loi du lieu."""
    for p in vi_tri:
        if p["chiuTaiATWI"]:
            continue
        assert p.get("can_xac_nhan") is True, \
            f"{p['id']} khong chiu tai nhung khong gan co can_xac_nhan"
        assert p.get("ly_do_xac_nhan"), \
            f"{p['id']} khong chiu tai nhung khong neu ly do"


def test_khong_con_vi_tri_hiep_dong_bi_bo_trong(vi_tri):
    """Hoi quy cho loi cu: 5 vi tri 'Truc hiep dong' co taskCodes rong.

    Vi tri hiep dong LA vi tri chiu tai (chuyen giao, phoi hop lien co so),
    khac han vi tri Kip truong/giam sat. Bo trong la bo sot, khong phai ban chat.
    """
    loi = [p["id"] for p in vi_tri
           if "hiệp đồng" in p["name"].lower() and not p["taskCodes"]]
    assert not loi, f"vi tri hiep dong bi bo trong tac vu: {loi}"


# ------------------------------------------------------- 13 san le (01 nguoi)
@pytest.mark.parametrize("icao", sorted(SAN_LE))
def test_san_le_co_dung_01_vi_tri_01_nguoi(vi_tri, icao):
    cua_san = [p for p in vi_tri if p["icao"] == icao]
    assert len(cua_san) == 1, (
        f"{icao} la san le -> tai tinh cho 01 nguoi trong toan bo CTR, "
        f"nhung dang co {len(cua_san)} vi tri: {[p['id'] for p in cua_san]}"
    )
    assert cua_san[0]["atcoCount"] == 1


@pytest.mark.parametrize("icao", sorted(SAN_LE))
def test_san_le_gom_du_14_tac_vu(vi_tri, ma_tac_vu, icao):
    """01 nguoi lam HET viec trong CTR -> phai gom du bo tac vu."""
    p = next(x for x in vi_tri if x["icao"] == icao)
    thieu = ma_tac_vu - set(p["taskCodes"])
    assert not thieu, f"{icao} ({p['id']}) thieu tac vu: {sorted(thieu)}"


# --------------------------------------------- 03 phan khu tiep can (01 nguoi)
def _vi_tri_dam_nhiem_tiep_can(vi_tri, icao) -> list[dict]:
    """Vi tri ganh phan tiep can cua san.

    Hoac la vi tri APP rieng (Cam Ranh, Phu Quoc), hoac la vi tri gop 01 nguoi
    kiem ca tiep can lan tai san (Cat Bi).
    """
    if icao in PHAN_KHU_GOP_01_NGUOI:
        return [p for p in vi_tri
                if p["icao"] == icao and p["id"].endswith("-ctr")]
    return [p for p in vi_tri if p["icao"] == icao and "app" in p["id"]]


@pytest.mark.parametrize("icao", sorted(PHAN_KHU_TIEP_CAN))
def test_phan_khu_tiep_can_co_vi_tri_app(vi_tri, icao):
    app = _vi_tri_dam_nhiem_tiep_can(vi_tri, icao)
    assert app, f"{icao} la phan khu tiep can nhung khong co vi tri nao ganh"
    for p in app:
        assert p["atcoCount"] == 1, \
            f"{p['id']}: phan khu tiep can tinh tai cho 01 nguoi"


@pytest.mark.parametrize("icao", sorted(CO_MOC_CHUYEN_GIAO_8NM))
def test_phan_khu_co_chuyen_giao_phai_ghi_moc(vi_tri, icao):
    """Noi APP va TWR la hai nguoi khac nhau thi pham vi phai ghi moc 8 NM.

    Khong ghi thi khong biet vi tri do chiu tai den dau.
    """
    app = _vi_tri_dam_nhiem_tiep_can(vi_tri, icao)
    assert any("8 NM" in (p.get("phamVi") or "") for p in app), (
        f"{icao}: khong vi tri nao ghi moc chuyen giao 8 NM trong phamVi"
    )


@pytest.mark.parametrize("icao",
                         sorted(PHAN_KHU_GOP_01_NGUOI - CO_MOC_CHUYEN_GIAO_8NM))
def test_phan_khu_gop_khong_co_san_ve_tinh_thi_dieu_hanh_lien_tuc(vi_tri, icao):
    """Cam Ranh: 01 nguoi, khong san ve tinh -> KHONG duoc ghi chuyen giao APP->TWR.

    Ghi moc chuyen giao o day la sai su that: chuyen giao cho chinh minh.
    """
    p = next(x for x in vi_tri if x["icao"] == icao)
    pham_vi = p.get("phamVi") or ""
    assert "lien tuc" in pham_vi.lower(), (
        f"{icao}: phai ghi ro la dieu hanh lien tuc, dang la {pham_vi!r}"
    )


def test_dai_le_khac_san_co_app_tai_cho(vi_tri, ma_tac_vu):
    """Chot lai ranh gioi giua hai mo hinh, de khong ai gan nham lan nua.

    Van Don / Ca Mau / Can Tho: KHONG co phan khu tiep can dat tai cho -> 01
    KSVKL lam het viec trong CTR -> day du 14 tac vu.
    Cat Bi / Phu Quoc: CO phan khu tiep can tai cho va vi tri APP tach bach
    -> vi tri TWR KHONG duoc gan du 14 tac vu (se trung voi vi tri APP).
    Cam Ranh nam o nhom GOP nen khong thuoc phep kiem nay.
    """
    for icao in ("VVVD", "VVCM", "VVCT"):
        p = next(x for x in vi_tri if x["icao"] == icao)
        assert set(p["taskCodes"]) == ma_tac_vu, (
            f"{icao} la dai le khong co APP tai cho -> phai du 14 tac vu"
        )
    for icao in sorted(PHAN_KHU_TACH_APP_TWR):
        # id co the la "...-twr" (Phu Quoc) hoac "...-twr-ec" (Cat Bi)
        twrs = [x for x in vi_tri if x["icao"] == icao
                and ("-twr" in x["id"]) and "plc" not in x["id"]]
        assert twrs, f"{icao} tach APP/TWR nhung khong co vi tri TWR nao"
        for twr in twrs:
            assert set(twr["taskCodes"]) != ma_tac_vu, (
                f"{twr['id']}: san nay CO phan khu tiep can tai cho, vi tri TWR "
                f"khong duoc gan du 14 tac vu (se trung voi vi tri APP)"
            )


@pytest.mark.parametrize("icao", sorted(PHAN_KHU_GOP_01_NGUOI))
def test_phan_khu_gop_chi_co_dung_01_vi_tri(vi_tri, ma_tac_vu, icao):
    """Cat Bi: 01 nguoi lam het ca tiep can lan tai san -> dung 01 vi tri.

    Neu de 02 vi tri (APP rieng + TWR rieng) thi bao cao se chia doi tai cua
    cung mot con nguoi, lam ca hai dong deu trong nhe hon thuc te.
    """
    cua_san = [p for p in vi_tri if p["icao"] == icao]
    assert len(cua_san) == 1, (
        f"{icao} gop 01 nguoi nhung dang co {len(cua_san)} vi tri: "
        f"{[p['id'] for p in cua_san]}"
    )
    p = cua_san[0]
    assert p["atcoCount"] == 1
    assert set(p["taskCodes"]) == ma_tac_vu,         f"{icao} kiem ca tiep can lan tai san -> phai du 14 tac vu"


# --------------------------------------------------------- Cat Bi (VVCI)
def test_vvci_du_05_vi_tri_theo_manop(vi_tri):
    """MANOP Cat Bi muc 2.8.2.1: 01 quan ly kip + APP (DH+HD) + TWR (DH+HD).

    Nguyen van: "01 vi tri KSVKL thuc hien nhiem vu quan ly, dieu hanh kip /
    Tai co so Kiem soat tiep can Cat Bi: 01 vi tri truc dieu hanh / 01 vi tri
    truc hiep dong / Tai Co so kiem soat tai san Cat Bi: 01 vi tri truc dieu
    hanh / 01 vi tri truc hiep dong".

    Bon chuc danh duoc mo ta thanh bon muc rieng (2.7.1-2.7.4) voi trach nhiem
    va nang luc rieng; APP va TWR la HAI co so co van ban hiep dong voi nhau va
    chuyen giao kiem soat cho nhau -- khong the do cung mot nguoi dam nhiem.
    """
    ci = {p["id"] for p in vi_tri if p["icao"] == "VVCI"}
    assert len(ci) == 5, f"VVCI phai co 05 vi tri, dang co {len(ci)}: {sorted(ci)}"
    assert ci == {"pos-vvci-quan-ly-kip", "pos-vvci-app-ec", "pos-vvci-app-plc",
                  "pos-vvci-twr-ec", "pos-vvci-twr-plc"}, sorted(ci)


def test_vvci_quan_ly_kip_khong_gan_tac_vu(vi_tri):
    """Nguoi quan ly kip Cat Bi NGOI MOT VI TRI KHAI THAC, khong giam sat thuan.

    Muc 2.6.3.1: "truc tiep thuc hien cong tac dieu hanh bay trong ca truc tai
    vi tri truc dieu hanh/truc hiep dong (tai APP Cat Bi hoac TWR Cat Bi)".
    Tai cua ho DA nam o chinh vi tri ho ngoi, nen gan them tac vu o day se DEM
    TRUNG. Day la ly do khac han voi cac vi tri Kip truong giam sat thuan tuy.
    """
    p = next(x for x in vi_tri if x["id"] == "pos-vvci-quan-ly-kip")
    assert p["taskCodes"] == [], "gan tac vu o day se dem trung tai"
    ly_do = (p.get("ly_do_xac_nhan") or "").lower()
    assert "dem trung" in ly_do, \
        "phai neu RO ly do la tranh dem trung, khong phai vi la vi tri giam sat"


def test_vvci_app_phuc_vu_ca_van_don(vi_tri):
    """APP Cat Bi cung cap dich vu cho CA Cat Bi VA Van Don (MANOP muc 2.1).

    Khu vuc trach nhiem la 02 nua cung tron 30NM tam ARP Cat Bi va DVOR/DME
    Van Don noi bang hai tiep tuyen -- mot vung hop nhat, khong chia phan khu.
    """
    p = next(x for x in vi_tri if x["id"] == "pos-vvci-app-ec")
    assert "Van Don" in p["description"], \
        "pos-vvci-app-ec khong ghi ro co phuc vu Van Don"


def test_vvci_khong_co_truc_rieng_gcu_hay_delivery(vi_tri):
    """MANOP Cat Bi KHONG bo tri truc rieng GCU/Delivery.

    Phan vi du huan lenh (4.4.3.5) co nhac "GCU Cat Bi"/"contact GROUND" nhung
    danh muc vi tri truc (2.8.2.1) khong he co -- nghi sot mau tu MANOP Noi Bai.
    Tao vi tri GCU/Delivery rieng cho Cat Bi la bia dat.
    """
    sai = [p["id"] for p in vi_tri if p["icao"] == "VVCI"
           and ("gcu" in p["id"].lower() or "delivery" in p["id"].lower())]
    assert not sai, f"VVCI khong bo tri truc GCU/Delivery rieng, nhung co: {sai}"


def test_vvci_twr_gom_ca_tac_vu_mat_dat(vi_tri):
    """Khong co truc GCU rieng -> vi tri TWR phai kiem ca di chuyen mat dat.

    Neu khong gan thi tai mat dat cua Cat Bi bien mat khoi bao cao ma khong ai
    biet vi sao.
    """
    p = next(x for x in vi_tri if x["id"] == "pos-vvci-twr-ec")
    assert "AIRPORT_SURFACE_FEEDBACK" in p["taskCodes"], \
        "TWR Cat Bi kiem ca mat dat nen phai co AIRPORT_SURFACE_FEEDBACK"


def test_vvci_canh_bao_du_thao_chua_ky(vi_tri):
    """MANOP Cat Bi trong kho la du thao Phong Khong luu, CHUA KY BAN HANH."""
    for p in [x for x in vi_tri if x["icao"] == "VVCI"]:
        assert "CHUA KY BAN HANH" in (p.get("nguon") or ""), \
            f"{p['id']} khong canh bao ve trang thai du thao"


# ----------------------------------------------------- Long Thanh (VVLT)
def test_vvlt_co_dung_03_vi_tri_theo_tlkt(vi_tri):
    """TLKT.QLBMN-LT muc 2.8.2.1: kip truc dieu hanh bay TOI THIEU 03 vi tri."""
    lt = [p for p in vi_tri if p["icao"] == "VVLT"]
    assert len(lt) == 3, f"VVLT phai co 03 vi tri, dang co {len(lt)}"
    ids = {p["id"] for p in lt}
    assert ids == {"pos-vvlt-kip-truong", "pos-vvlt-ec", "pos-vvlt-plc"}, ids


def test_vvlt_khong_co_vi_tri_app(vi_tri):
    """Long Thanh KHONG cung cap dich vu kiem soat tiep can.

    Dich vu do phan khu ARR Long Thanh thuoc APP Tan Son Nhat dam nhiem
    (TLKT muc 2.3.1 + tr.165, tr.199). Tao vi tri APP cho VVLT la bia dat.
    """
    sai = [p["id"] for p in vi_tri
           if p["icao"] == "VVLT" and "app" in p["id"].lower()]
    assert not sai, f"VVLT khong co dich vu tiep can, nhung co: {sai}"


def test_vvlt_khong_co_gcu_hay_delivery(vi_tri):
    """TLKT khong bo tri truc rieng GCU/Delivery tai Long Thanh."""
    sai = [p["id"] for p in vi_tri if p["icao"] == "VVLT"
           and ("gcu" in p["id"].lower() or "delivery" in p["id"].lower())]
    assert not sai, f"VVLT khong bo tri truc GCU/Delivery, nhung co: {sai}"


# ------------------------------------------------- Tan Son Nhat (VVTS)
def test_vvts_du_vi_tri_theo_manop(vi_tri):
    """MANOP PB 05 Chuong 2 'Cac vi tri lam viec': APP 5 + TWR 5 + GCU 5.

    (02 vi tri APP Phu Quoc cua ban thao PB 06 duoc xep vao VVPQ theo vung
    troi, khong vao VVTS.)
    """
    ts = [p for p in vi_tri if p["icao"] == "VVTS"]
    assert len(ts) == 15, f"VVTS phai co 15 vi tri, dang co {len(ts)}"
    ids = {p["id"] for p in ts}
    for can in ("pos-vvts-arr-ec", "pos-vvts-arr-plc", "pos-vvts-tmc-ec",
                "pos-vvts-tmc-plc", "pos-vvts-twr-ec", "pos-vvts-twr-plc",
                "pos-vvts-delivery", "pos-vvts-gcu1-ec", "pos-vvts-gcu1-plc",
                "pos-vvts-gcu2-ec", "pos-vvts-gcu2-plc"):
        assert can in ids, f"VVTS thieu vi tri {can}"


def test_vvts_co_hai_phan_khu_arr_va_tmc(vi_tri):
    """MANOP tach ro ARR TSN va TMC TSN -- hai phan khu, khong phai mot."""
    ts = {p["id"] for p in vi_tri if p["icao"] == "VVTS"}
    assert {"pos-vvts-arr-ec", "pos-vvts-tmc-ec"} <= ts


def test_vvts_co_hai_phan_khu_gcu(vi_tri):
    """MANOP: 'GCU TSN chia 02 phan khu: GCU 1 va GCU 2'."""
    ts = {p["id"] for p in vi_tri if p["icao"] == "VVTS"}
    assert {"pos-vvts-gcu1-ec", "pos-vvts-gcu2-ec"} <= ts


# --------------------------------------------------------- Phu Quoc (VVPQ)
def test_vvpq_co_hai_vi_tri_app_theo_pb06(vi_tri):
    """Ban thao PB 06: '+ 01 vi tri dieu hanh APP PQ; + 01 vi tri hiep dong APP PQ'."""
    pq = {p["id"] for p in vi_tri if p["icao"] == "VVPQ"}
    assert {"pos-vvpq-app-ec", "pos-vvpq-app-plc"} <= pq, pq


# ------------------------------------------------------- Noi Bai (VVNB)
def test_vvnb_du_vi_tri_theo_manop(vi_tri):
    """MANOP Noi Bai PB 04 muc 2.2.1: APP 05 vi tri + TWR/GCU 07 vi tri.

    Truoc 25/12/2026 Noi Bai chi co 05 vi tri mau cua he thong, khong doi chieu
    MANOP. Con so that la 12.
    """
    nb = {p["id"] for p in vi_tri if p["icao"] == "VVNB"}
    assert len(nb) == 12, f"VVNB phai co 12 vi tri, dang co {len(nb)}"
    for can in ("pos-vvnb-app-kip-truong", "pos-vvnb-tmc-ec", "pos-vvnb-arr-ec",
                "pos-vvnb-app-plc", "pos-vvnb-app-aman",
                "pos-vvnb-twr-kip-truong", "pos-vvnb-twr-ec",
                "pos-vvnb-twr-plc", "pos-vvnb-twr-aman",
                "pos-vvnb-twr-giam-sat", "pos-vvnb-gcu-ec",
                "pos-vvnb-delivery"):
        assert can in nb, f"VVNB thieu vi tri {can}"


def test_vvnb_gcu_khong_chia_phan_khu(vi_tri):
    """KHAC Tan Son Nhat: GCU Noi Bai chi co 01 vi tri dieu hanh.

    Da quet 275 trang MANOP Noi Bai: khong co chuoi GCU1/GCU 1/GCU2 nao. Tao
    GCU1/GCU2 cho Noi Bai la bia dat theo mau Tan Son Nhat.
    """
    sai = [p["id"] for p in vi_tri if p["icao"] == "VVNB"
           and ("gcu1" in p["id"] or "gcu2" in p["id"])]
    assert not sai, f"GCU Noi Bai khong chia phan khu, nhung co: {sai}"


def test_vvnb_chi_co_mot_vi_tri_hiep_dong_app(vi_tri):
    """MANOP Noi Bai bo tri 01 vi tri hiep dong CHUNG cho ca TMC lan ARR.

    Khac Tan Son Nhat (moi phan khu mot vi tri hiep dong rieng). Tao hai vi tri
    hiep dong cho Noi Bai la bia dat.
    """
    hd = [p["id"] for p in vi_tri if p["icao"] == "VVNB"
          and "hiệp đồng" in p["name"].lower() and "APP" in p["name"]]
    assert len(hd) == 1, f"APP Noi Bai phai co dung 01 vi tri hiep dong: {hd}"


# ------------------------------------- ACC: co so kiem soat duong dai
@pytest.mark.parametrize("ma", sorted(ACC))
def test_acc_du_so_phan_khu(vi_tri, ma):
    """ACC Ha Noi 04 phan khu, ACC Ho Chi Minh 07 phan khu."""
    pk = {p["id"].split("-")[2] for p in vi_tri
          if p["icao"] == ma and "-pk" in p["id"]}
    assert len(pk) == SO_PHAN_KHU[ma], (
        f"{ma} phai co {SO_PHAN_KHU[ma]} phan khu, dang co {len(pk)}: "
        f"{sorted(pk)}"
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

    Gan RUNWAY_SEQUENCE hay AIRPORT_SURFACE_FEEDBACK cho ACC la bia tai: khong
    co tac vu do o cơ so kiem soat duong dai.
    """
    for p in [x for x in vi_tri if x["icao"] == ma]:
        thua = set(p["taskCodes"]) & TAC_VU_KHONG_AP_DUNG_CHO_ACC
        assert not thua, f"{p['id']} gan tac vu khong ap dung cho ACC: {sorted(thua)}"


@pytest.mark.parametrize("ma", sorted(ACC))
def test_acc_ghi_nang_luc_tung_phan_khu(vi_tri, ma):
    """Nang luc dieu hanh la con so dinh luong duy nhat MANOP cho san.

    Thieu no thi khong doi chieu duoc ATWI do duoc voi nang luc cong bo.
    """
    for so, nang_luc in NANG_LUC_PHAN_KHU[ma].items():
        p = next(x for x in vi_tri
                 if x["id"] == f"pos-{ma.lower()}-pk{so}-ec")
        assert str(nang_luc) in p["description"], (
            f"{p['id']} khong ghi nang luc {nang_luc} tau bay/gio"
        )


def test_acc_hcm_canh_bao_chua_phe_duyet(vi_tri):
    """Du thao PB 09 ACC HCM co so quyet dinh phe duyet BO TRONG.

    Khong canh bao thi so lieu de bi dung nhu da duoc phe chuan.
    """
    for p in [x for x in vi_tri if x["icao"] == "VVHM"]:
        assert "CHUA DUOC PHE DUYET" in (p.get("nguon") or ""), \
            f"{p['id']} khong canh bao ve trang thai du thao"


def test_acc_ha_noi_pk4_la_vung_uy_quyen(vi_tri):
    """Phan khu 4 ACC Ha Noi la vung troi UY QUYEN cua ACC Ho Chi Minh.

    Khong ghi ro thi se bi dem trung tai khi cong gop hai ACC.
    """
    p = next(x for x in vi_tri if x["id"] == "pos-vvhn-pk4-ec")
    assert "UY QUYEN" in p["description"].upper(), \
        "pos-vvhn-pk4-ec khong ghi ro day la vung troi uy quyen cua ACC HCM"


# ------------------------------------------------------------ bao phu
def test_du_28_co_so(vi_tri):
    """Truoc khi sua chi co 6 san; Long Thanh va 12 san le bi thieu hoan toan.

    28 co so = 26 san bay (toan bo ICAO co trong kho du lieu du an: PTB base
    AIRAC + aerodrome_layout + Long Thanh) + 02 co so kiem soat duong dai.
    """
    icaos = {p["icao"] for p in vi_tri}
    can = SAN_LE | PHAN_KHU_TIEP_CAN | {"VVTS", "VVNB", "VVDN", "VVLT"} | ACC
    assert len(can) == 28, f"danh muc doi chieu phai co 28 co so, dang {len(can)}"
    thieu = can - icaos
    assert not thieu, f"thieu co so: {sorted(thieu)}"


@pytest.mark.parametrize("icao", sorted(SAN_LE_THEM))
def test_san_le_them_phai_neu_ly_do_rieng(vi_tri, icao):
    """5 san ngoai quy dinh 24/12 khong duoc im lang tron vao nhom 13 san le.

    Moi san phai co ly do xac nhan RIENG noi ro vi sao no duoc tao -- neu dung
    chung mot cau voi 13 san le thi nguoi doc se tuong no cung duoc quy dinh
    24/12 bao phu.
    """
    p = next(x for x in vi_tri if x["icao"] == icao)
    assert p.get("can_xac_nhan") is True, f"{icao} thieu co can_xac_nhan"
    ly_do = p.get("ly_do_xac_nhan") or ""
    assert "24/12/2026 cho 13 san le" not in ly_do, (
        f"{icao} dung ly do chung cua 13 san le -- phai neu ly do rieng"
    )
    assert len(ly_do) > 60, f"{icao} ly do qua so sai: {ly_do!r}"


@pytest.mark.parametrize("icao", sorted(SAN_QUAN_SU))
def test_san_quan_su_phai_canh_bao_ro(vi_tri, icao):
    """Kep va Phan Rang la san QUAN SU -- chua xac nhan VATM co truc KSVKL.

    Khong canh bao thi so lieu o day de bi dung lam can cu dinh bien.
    """
    p = next(x for x in vi_tri if x["icao"] == icao)
    ly_do = (p.get("ly_do_xac_nhan") or "").upper()
    assert "QUAN SU" in ly_do, f"{icao} khong neu ro la san bay quan su"
    assert "KHONG DUOC DUNG LAM CAN CU DINH BIEN" in ly_do,         f"{icao} khong canh bao ve viec dung lam can cu dinh bien"


def test_moi_vi_tri_deu_dan_nguon(vi_tri):
    """Du lieu to chuc khong duoc bia -- phai dan nguon hoac gan co xac nhan."""
    for p in vi_tri:
        assert p.get("nguon"), f"{p['id']} khong dan nguon phan cong"
