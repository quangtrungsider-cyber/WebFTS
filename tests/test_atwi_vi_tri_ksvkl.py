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
# Cat Bi va Cam Ranh GOP vi tri tiep can voi vi tri tai san thanh 01 -- nguoi
# dung xac nhan 25/12/2026 ("cat bi cung chi 1 nguoi lam het thoi"; "cam ranh
# thi giong app cat bi"), nen vi tri cua chung mang day du 14 tac vu.
PHAN_KHU_GOP_01_NGUOI = {"VVCI", "VVCR"}
# Chi Phu Quoc con tach APP/TWR: ban thao MANOP PB 06 dat 02 vi tri APP Phu
# Quoc tai tang 4 ATCC Ho Chi Minh -- KHONG cung nguoi voi TWR Phu Quoc.
PHAN_KHU_TACH_APP_TWR = PHAN_KHU_TIEP_CAN - PHAN_KHU_GOP_01_NGUOI
# Moc chuyen giao 8 NM chi co nghia khi APP va TWR la HAI nguoi khac nhau:
#   Cat Bi  -> chuyen giao cho TWR Van Don (san ve tinh)
#   Phu Quoc-> chuyen giao cho TWR Phu Quoc (APP dat tai ATCC HCM)
# Cam Ranh gop 01 nguoi va khong co san ve tinh -> dieu hanh LIEN TUC, khong co
# buoc chuyen giao nao de ghi moc.
CO_MOC_CHUYEN_GIAO_8NM = {"VVCI", "VVPQ"}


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
    Cat Bi / Cam Ranh / Phu Quoc: CO phan khu tiep can tai cho -> vi tri TWR
    tach bach khoi APP -> KHONG duoc gan du 14 tac vu (se trung voi APP).
    """
    for icao in ("VVVD", "VVCM", "VVCT"):
        p = next(x for x in vi_tri if x["icao"] == icao)
        assert set(p["taskCodes"]) == ma_tac_vu, (
            f"{icao} la dai le khong co APP tai cho -> phai du 14 tac vu"
        )
    for icao in sorted(PHAN_KHU_TACH_APP_TWR):
        twr = next(x for x in vi_tri
                   if x["icao"] == icao and x["id"].endswith("-twr"))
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


# ------------------------------------------------------------ bao phu
def test_du_26_san_bay(vi_tri):
    """Truoc khi sua chi co 6 san; Long Thanh va 12 san le bi thieu hoan toan.

    26 san = toan bo ICAO co mat trong kho du lieu du an (PTB base AIRAC +
    aerodrome_layout + Long Thanh).
    """
    icaos = {p["icao"] for p in vi_tri}
    can = SAN_LE | PHAN_KHU_TIEP_CAN | {"VVTS", "VVNB", "VVDN", "VVLT"}
    assert len(can) == 26, f"danh muc doi chieu phai co 26 san, dang {len(can)}"
    thieu = can - icaos
    assert not thieu, f"thieu san bay: {sorted(thieu)}"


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
