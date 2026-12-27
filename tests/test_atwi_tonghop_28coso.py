"""Kiem chung DOC LAP bang tong hop ATWI 28 co so.

Doc file ket qua + atwi_positions.json roi TU doi chieu -- khong goi lai ham
nao cua bo tong hop. Muc dich chinh: bat truong hop bang bao "da danh gia"
nhung thuc ra khong co du lieu, va bat truong hop bo sot co so.

Chay: .venv/Scripts/python.exe -m pytest tests/test_atwi_tonghop_28coso.py -q
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

DATA = Path("FTS Server/data")
F_TH = Path("FTS Server/scenario/atwi_acc/ATWI-TONGHOP-28COSO.json")
F_HN = Path("FTS Server/scenario/atwi_acc/atwi_vvhn_acc_hanoi.json")

# ACC khong co duong CHC va khong co khu di chuyen mat dat
TAC_VU_KHONG_AP_DUNG_CHO_ACC = {"RUNWAY_SEQUENCE", "AIRPORT_SURFACE_FEEDBACK"}


@pytest.fixture(scope="module")
def th() -> dict:
    if not F_TH.exists():
        pytest.skip(f"chua chay bo tong hop: thieu {F_TH}")
    return json.loads(F_TH.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def vi_tri() -> list[dict]:
    return json.loads((DATA / "atwi_positions.json").read_text(encoding="utf-8"))


def test_du_25_co_so(th):
    """DOI SO 28 -> 25 ngay 27/12/2026.

    Nguoi dung chot "PR va KP la san bay quan su" -> VVPR va VVKP bi loai khoi
    pham vi danh gia (xu ly giong VVVT/VVGL tu truoc). VVGB (Gia Binh) cung
    duoc go vi khong nam trong quyet dinh do -- phai hoi nguoi dung truoc khi
    dua lai vao. Ten tep van la `*28COSO*` de khong keo theo mot loat doi
    duong dan; con so that doc tu `tong_so_co_so`.
    """
    assert th["tong_so_co_so"] == 25, \
        f"bang phai co du 25 co so, dang co {th['tong_so_co_so']}"
    assert len(th["co_so"]) == 25
    co = {x["icao"] for x in th["co_so"]}
    for loai_tru in ("VVPR", "VVKP", "VVGB", "VVVT", "VVGL"):
        assert loai_tru not in co, f"{loai_tru} da bi loai khoi pham vi danh gia"


def test_bang_phu_het_co_so_trong_du_lieu_vi_tri(th, vi_tri):
    """Khong duoc bo sot co so nao co trong atwi_positions.json."""
    trong_bang = {x["icao"] for x in th["co_so"]}
    trong_du_lieu = {p["icao"] for p in vi_tri}
    thieu = trong_du_lieu - trong_bang
    assert not thieu, f"bang tong hop bo sot co so: {sorted(thieu)}"
    thua = trong_bang - trong_du_lieu
    assert not thua, f"bang co co so khong ton tai trong du lieu: {sorted(thua)}"


def test_so_vi_tri_moi_co_so_khop_du_lieu_goc(th, vi_tri):
    """Tu dem lai tu atwi_positions.json, khong tin con so trong bang."""
    dem = {}
    for p in vi_tri:
        dem.setdefault(p["icao"], [0, 0])
        dem[p["icao"]][0] += 1
        if p["taskCodes"]:
            dem[p["icao"]][1] += 1
    for x in th["co_so"]:
        tong, chiu_tai = dem[x["icao"]]
        assert x["so_vi_tri"] == tong, (
            f"{x['icao']}: bang ghi {x['so_vi_tri']} vi tri, du lieu goc co {tong}"
        )
        assert x["so_vi_tri_chiu_tai"] == chiu_tai, x["icao"]


def test_tong_so_vi_tri_khop(th, vi_tri):
    assert th["tong_so_vi_tri"] == len(vi_tri)
    assert th["tong_so_vi_tri_chiu_tai"] == sum(1 for p in vi_tri if p["taskCodes"])


def test_co_so_danh_gia_duoc_phai_co_nguon_va_cua_so(th):
    """Khong duoc bao 'da danh gia' ma khong noi do tu nguon nao."""
    for x in th["co_so"]:
        if not x["danh_gia_duoc"]:
            continue
        assert x.get("nguon"), f"{x['icao']} danh gia duoc nhung khong ghi nguon"
        assert x.get("cua_so_phut"), f"{x['icao']} khong ghi do dai cua so"
        assert x.get("atwi_gop_dinh") is not None, f"{x['icao']} khong co so dinh"


def test_co_so_khong_danh_gia_duoc_phai_neu_ly_do_va_can_gi(th):
    """Bo trong im lang se bi hieu nham la tai = 0."""
    for x in th["co_so"]:
        if x["danh_gia_duoc"]:
            continue
        assert x.get("ly_do_khong_danh_gia_duoc"), \
            f"{x['icao']} khong neu ly do khong danh gia duoc"
        assert x.get("can_de_danh_gia_duoc"), \
            f"{x['icao']} khong neu can gi de danh gia duoc"
        assert x.get("atwi_gop_dinh") is None, \
            f"{x['icao']} khong danh gia duoc ma lai co so ATWI"


def test_acc_hcm_khong_danh_gia_duoc(th):
    """ACC HCM co 07 phan khu nhung du lieu chi phu 2/7 trong 20 phut.

    Neu bang bao da danh gia duoc thi tuc la ai do da bia so lieu cho 5 phan
    khu khong co du lieu.
    """
    x = next(c for c in th["co_so"] if c["icao"] == "VVHM")
    assert x["danh_gia_duoc"] is False
    ly_do = x["ly_do_khong_danh_gia_duoc"]
    assert "2/07" in ly_do or "02/07" in ly_do, ly_do


def test_canh_bao_khong_so_sanh_truc_tiep(th):
    """Ba nguon va hai co cua so khac nhau -> phai canh bao.

    Khong canh bao thi nguoi doc se xep hang Long Thanh (cua so 5 phut) canh
    cac san 60 phut va ket luan sai.
    """
    cb = th.get("canh_bao_so_sanh") or ""
    assert "KHONG xep hang" in cb or "khong so sanh" in cb.lower(), cb
    cua_so = {x["cua_so_phut"] for x in th["co_so"] if x["danh_gia_duoc"]}
    assert len(cua_so) > 1, "canh bao chi can thiet khi that su co nhieu co cua so"


def test_mo_hinh_van_la_draft_chua_duyet_cho_kpi(th):
    """Mo hinh ATWI chua duoc phe duyet cho KPI chinh thuc -- phai ghi ro."""
    assert th.get("duoc_duyet_cho_kpi") is False, \
        "neu da duyet cho KPI thi phai sua lai ca loat ghi chu trong du an"


# ------------------------------------------------- ACC Ha Noi (vet bay that)
@pytest.fixture(scope="module")
def hn() -> dict:
    if not F_HN.exists():
        pytest.skip(f"chua chay bo ACC: thieu {F_HN}")
    return json.loads(F_HN.read_text(encoding="utf-8"))


def test_acc_hanoi_du_04_phan_khu(hn):
    pk = {r["phan_khu"] for r in hn["vi_tri"].values()}
    assert pk == {"1", "2", "3", "4"}, pk


def test_acc_hanoi_moi_phan_khu_co_ca_ec_va_plc(hn):
    for so in ("1", "2", "3", "4"):
        for vai in ("ec", "plc"):
            assert f"pos-vvhn-pk{so}-{vai}" in hn["vi_tri"], \
                f"thieu pos-vvhn-pk{so}-{vai}"


def test_acc_hanoi_khong_dem_tac_vu_duong_chc_va_mat_dat(hn):
    """ACC khong co duong CHC/khu mat dat -> cac tac vu do phai bang 0."""
    for r in hn["vi_tri"].values():
        for w in r["cua_so"]:
            for c in TAC_VU_KHONG_AP_DUNG_CHO_ACC & set(w["dem_tac_vu"]):
                assert w["dem_tac_vu"][c] == 0, f"{r['ten']} {w['gio_utc']}: {c}"


def test_acc_hanoi_tai_that_cong_proxy_bang_tong(hn):
    for r in hn["vi_tri"].values():
        for w in r["cua_so"]:
            assert w["tai_that_giay"] + w["tai_proxy_giay"] == \
                pytest.approx(w["tai_giay"], abs=0.02), r["ten"]


def test_acc_hanoi_ghi_nang_luc_cong_bo_de_doi_chieu(hn):
    """Thieu nang luc cong bo thi khong biet luu luong do duoc la cao hay thap."""
    for r in hn["vi_tri"].values():
        assert r.get("nang_luc_cong_bo_tau_gio"), \
            f"{r['ten']} khong ghi nang luc cong bo"
        assert r.get("ty_le_dinh_tren_nang_luc_phan_tram") is not None, r["ten"]


def test_acc_hanoi_nguon_la_vet_bay_that(hn):
    """Day la co so DUY NHAT trong ca bang dung vet bay that, phai ghi ro."""
    assert "THAT" in (hn.get("nguon") or ""), hn.get("nguon")
    assert "Khong phai mo phong" in (hn.get("nguon") or "")


def test_acc_hanoi_moi_tac_vu_deu_phan_loai_duoc(hn):
    for c, cc in hn["can_cu_tac_vu"].items():
        assert cc.startswith(("THAT", "PROXY", "KHONG")), f"{c}: {cc!r}"


# ---------------------------------------- bang trong bao cao .md khop JSON
F_MD = Path("FTS Server/scenario/BaoCao_ATWI_28CoSo.md")


def _bang_trong_bao_cao() -> dict[str, tuple[str, str]]:
    """{ICAO: (dinh, toan_ky)} doc tu khoi BANG-TU-SINH cua bao cao."""
    if not F_MD.exists():
        pytest.skip(f"thieu {F_MD}")
    txt = F_MD.read_text(encoding="utf-8")
    i = txt.find("<!-- BANG-TU-SINH:BAT-DAU -->")
    j = txt.find("<!-- BANG-TU-SINH:KET-THUC -->")
    if i < 0 or j < 0:
        pytest.skip("bao cao khong co moc BANG-TU-SINH")
    ra = {}
    for ln in txt[i:j].splitlines():
        if not ln.startswith("| VV"):
            continue
        o = [c.strip() for c in ln.strip("|").split("|")]
        ra[o[0]] = (o[2], o[3])
    return ra


def test_bao_cao_md_phu_het_co_so_trong_json(th):
    """Bang trong bao cao phai phu het co so cua JSON, khong sot dong nao.

    DOI SO 27/12/2026: truoc day phep kiem nay go cung con so 28. Pham vi gio
    la 25 co so (VVPR/VVKP la san quan su, VVGB chua duoc quyet), va con co the
    doi tiep khi nguoi dung chot them. Vi vay lay so dong CHUAN tu chinh JPSON
    ket qua thay vi go cung -- hai ben van bi khoa chat voi nhau, ma khong phai
    sua test moi lan pham vi doi.
    """
    bang = _bang_trong_bao_cao()
    assert len(bang) == th["tong_so_co_so"], (
        f"bao cao co {len(bang)} dong, JSON khai {th['tong_so_co_so']} co so"
    )
    assert set(bang) == {x["icao"] for x in th["co_so"]}


def test_so_trong_bao_cao_md_khop_json(th):
    """Hoi quy cho loi that: bang .md tung duoc GO TAY va da lech voi JSON.

    Luc do bao cao ghi Tan Son Nhat 192,86 % trong khi JSON la 180,99 % --
    chenh 12 diem phan tram, du de ket luan sai. Nay bang do bo tong hop tu
    ghi; test nay chot lai de khong ai go tay de len nua.
    """
    bang = _bang_trong_bao_cao()
    for x in th["co_so"]:
        dinh_md, toan_md = bang[x["icao"]]
        for cot, gia_tri in (("dinh", x.get("atwi_gop_dinh")),
                             ("toan ky", x.get("atwi_gop_toan_ky"))):
            thuc = dinh_md if cot == "dinh" else toan_md
            if gia_tri is None:
                assert thuc == "—", f"{x['icao']} cot {cot}: JSON None, md={thuc!r}"
                continue
            so = thuc.replace("*", "").replace("%", "").replace(",", ".").strip()
            assert float(so) == pytest.approx(gia_tri, abs=0.01), (
                f"{x['icao']} cot {cot}: md={thuc!r} nhung JSON={gia_tri}"
            )
