"""Khoa bat bien: he so ATWI chi duoc khai o MOT cho.

Boi canh. Den 29/12/2026 co SAU cho trong ma tu viet mac dinh he so, chia lam
hai bo khac nhau (`atwi_analyzer` 0,16/0,12 · `atwi_scenario` 0,12 ·
`atwi_api` ba cho: 0,12/0,16 va 0,15/0,16), trong khi
`FTS Server/data/atwi_models.json` ghi 0,15/0,12. Lech nay KHONG lam sai con so
bao cao nao -- da do: chay lai ca 21 san sau khi sua, dung 0 dong so lieu thay
doi, chi `generatedAt` doi -- vi tep mo hinh khai du ca sau khoa nen mac dinh
khong bao gio duoc dung toi. Nhung chi can ai xoa mot khoa khoi tep la ket qua
nhay am tham.

Nguoi dung chot 29/12/2026: complexity 0,15 va coordination 0,12.

Bai test nay canh hai thu:
  1. Gia tri da chot khong bi doi le.
  2. KHONG ai them lai mot mac dinh viet cung o cho khac -- day moi la phan
     quan trong, vi do la cach loi cu da sinh ra.
"""
from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parents[1]
if str(GOC) not in sys.path:
    sys.path.insert(0, str(GOC))

from WebATM.server.atwi_he_so import HE_SO_MAC_DINH  # noqa: E402

TEP_MO_HINH = GOC / "FTS Server" / "data" / "atwi_models.json"
MO_HINH_MAC_DINH = "atwi-model-vietnam-default-draft"

#: Tep duy nhat duoc phep chua so he so.
NGUON_DUY_NHAT = GOC / "WebATM" / "server" / "atwi_he_so.py"

#: Bon he so CUA dac ta v2.1 -- 13 dong mau cua dac ta khop chinh xac voi chung.
DAC_TA_V21 = {
    "weatherCoeff": 0.18,
    "militaryCoeff": 0.22,
    "airportCoeff": 0.14,
    "degradedCoeff": 0.30,
}

#: Hai so hang MO RONG ngoai dac ta, do nguoi dung chot.
MO_RONG = {
    "coordinationCoeff": 0.12,
    "complexityCoeff": 0.15,
}


@pytest.mark.parametrize("khoa,gt", sorted({**DAC_TA_V21, **MO_RONG}.items()))
def test_gia_tri_da_chot(khoa, gt):
    assert HE_SO_MAC_DINH[khoa] == pytest.approx(gt), (
        f"{khoa} da bi doi khoi gia tri chot. Bon he so dac ta v2.1 khong duoc "
        f"doi; hai he so mo rong chi doi khi nguoi dung chot lai -- va phai "
        f"tinh lai toan bo bang xep hang ATWI."
    )


def test_khong_thieu_khong_thua_khoa():
    assert set(HE_SO_MAC_DINH) == set(DAC_TA_V21) | set(MO_RONG)


def test_khop_tep_mo_hinh():
    """Mac dinh trong ma phai trung mo hinh mac dinh trong tep du lieu.

    Day la chinh cho da lech: tep ghi 0,15/0,12 con ma khai 0,12/0,16.
    """
    ds = json.loads(TEP_MO_HINH.read_text(encoding="utf-8"))
    mh = [x for x in ds if x.get("id") == MO_HINH_MAC_DINH]
    assert mh, f"khong thay mo hinh {MO_HINH_MAC_DINH} trong {TEP_MO_HINH.name}"
    he_so = mh[0].get("coefficients") or {}
    lech = {k: (HE_SO_MAC_DINH[k], he_so.get(k))
            for k in HE_SO_MAC_DINH
            if k in he_so and he_so[k] != pytest.approx(HE_SO_MAC_DINH[k])}
    assert not lech, f"mac dinh trong ma lech voi tep mo hinh: {lech}"


def _so_viet_cung(tep: Path) -> list[tuple[int, str]]:
    """Tim `...get("<ten>Coeff", <so>)` va `{"<ten>Coeff": <so>}` trong mot tep.

    Doc bang AST chu khong bang regex: regex se dinh ca chuoi trong docstring va
    chu thich, ma cac tep nay co rat nhieu chu thich noi ve chinh cac con so do.
    """
    cay = ast.parse(tep.read_text(encoding="utf-8"))
    thay: list[tuple[int, str]] = []

    def la_ten_he_so(nut) -> bool:
        return isinstance(nut, ast.Constant) and isinstance(nut.value, str) \
            and nut.value.endswith("Coeff")

    for nut in ast.walk(cay):
        # dang  coefficients.get("xCoeff", 0.12)
        if (isinstance(nut, ast.Call) and isinstance(nut.func, ast.Attribute)
                and nut.func.attr == "get" and len(nut.args) == 2
                and la_ten_he_so(nut.args[0])
                and isinstance(nut.args[1], ast.Constant)
                and isinstance(nut.args[1].value, (int, float))):
            thay.append((nut.lineno, nut.args[0].value))
        # dang  {"xCoeff": 0.12, ...}
        if isinstance(nut, ast.Dict):
            for k, v in zip(nut.keys, nut.values):
                if (k is not None and la_ten_he_so(k)
                        and isinstance(v, ast.Constant)
                        and isinstance(v.value, (int, float))):
                    thay.append((k.lineno, k.value))
    return thay


def test_chi_mot_tep_duoc_chua_so_he_so():
    """Khong module nao trong WebATM/ duoc tu khai lai mac dinh he so."""
    pham = []
    for tep in sorted((GOC / "WebATM").rglob("*.py")):
        if tep.resolve() == NGUON_DUY_NHAT.resolve():
            continue
        for dong, ten in _so_viet_cung(tep):
            pham.append(f"{tep.relative_to(GOC)}:{dong} -> {ten}")
    assert not pham, (
        "Co mac dinh he so viet cung ngoai atwi_he_so.py:\n  "
        + "\n  ".join(pham)
        + "\nDung `HE_SO_MAC_DINH[khoa]` thay vi go lai so."
    )


def test_nguon_duy_nhat_co_du_sau_so():
    """Chinh tep nguon thi PHAI chua so -- de khoi ai 'don dep' nham no di."""
    thay = {ten for _, ten in _so_viet_cung(NGUON_DUY_NHAT)}
    assert thay == set(HE_SO_MAC_DINH), (
        f"atwi_he_so.py phai khai du {len(HE_SO_MAC_DINH)} he so bang so; "
        f"dang thay: {sorted(thay)}"
    )
