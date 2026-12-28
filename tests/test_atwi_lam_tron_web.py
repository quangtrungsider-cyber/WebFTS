"""Trang web va ban bao cao Word phai in RA CUNG MOT CHUOI SO.

VI SAO CO BAI TEST NAY (27/12/2026)
-----------------------------------
Man hinh "Danh gia nhieu ngay" hien dung bo so cua `bao_cao_atwi_thang11.py` —
bo so da in ra ban Word giao Tong giam doc. Ngay lan kiem chung dau tien, o
"Binh thuong" cua ACC Ho Chi Minh — Phan khu 3 ra:

    ban Word : 93,8
    trang web: 93,9

Cung mot con so, cung mot nguon. Nguyen nhan KHONG phai sai phep tinh ma la
phep LAM TRON: gia tri la `93.85`, nhung `93.85` luu trong double that ra la
`93.849999999999994`. Python dinh dang theo GIA TRI NHI PHAN nen ra 93,8;
`Number.toLocaleString` cua V8 lam tron theo bieu dien thap phan NGAN NHAT
("93.85") nen ra 93,9.

Day dung la kieu lech ma nguoi doc khong co cach nao truy duoc: hai tai lieu
noi hai con so khac nhau, ca hai deu "dung" theo quy tac rieng cua minh.

Bai test chay ham `lamTronNhuPython` cua giao dien (trich tu
`frontend/src/pages/kpi/atwi/atwiAssessment.ts` bang Node) tren TOAN BO so
thuc cua 46 co so, roi doi chieu voi `bao_cao_atwi_thang11.vn()`. Lech mot
chuoi la hong.

Bo qua test neu may khong co Node hoac chua chay bo tinh ATWI nhieu ngay.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parent.parent
TOOLS = GOC / "FTS Server" / "tools"
TEP_TS = GOC / "frontend" / "src" / "pages" / "kpi" / "atwi" / "atwiAssessment.ts"
KQ = GOC / "results" / "atwi_thang11"

pytestmark = pytest.mark.skipif(
    shutil.which("node") is None, reason="Can Node de chay ham lam tron cua giao dien"
)


def _nap_bo_bao_cao():
    for p in (str(GOC), str(TOOLS)):
        if p not in sys.path:
            sys.path.insert(0, p)
    import bao_cao_atwi_thang11 as B  # noqa: PLC0415
    return B


def _trich_ham_lam_tron() -> str:
    """Lay nguyen van `lamTronNhuPython` tu tep TypeScript.

    TRICH chu khong chep lai: chep lai thi sua mot ben quen ben kia, dung cai
    bay ma `tests/test_atwi_dac_ta_v21.py` da mac (tu chep cong thuc ATWI vao
    test nen suot mot thoi gian dai khong ai thay ma san pham dung nhi phan).
    """
    src = TEP_TS.read_text(encoding="utf-8")
    m = re.search(
        r"const lamTronNhuPython = \(v: number, nd: number\): string => \{.*?\n\};",
        src, re.S)
    assert m, f"Khong tim thay `lamTronNhuPython` trong {TEP_TS}"
    # Go chu thich kieu TypeScript -> JavaScript thuan.
    return (m.group(0)
            .replace("(v: number, nd: number): string", "(v, nd)")
            .replace("const lamTronNhuPython", "function _lt"))


def _chay_node(ham_js: str, gia_tri: list[tuple[float, int]]) -> list[str]:
    ham_js = ham_js.replace("function _lt = ", "const _lt = ")
    ma = f"""
{ham_js}
const ds = {json.dumps(gia_tri)};
console.log(JSON.stringify(ds.map(([v, nd]) => _lt(v, nd))));
"""
    r = subprocess.run([shutil.which("node"), "-e", ma], capture_output=True,
                       text=True, encoding="utf-8")
    assert r.returncode == 0, f"Node loi:\n{r.stderr}"
    return json.loads(r.stdout.strip().splitlines()[-1])


# Cac truong hop bien da biet, kem ket qua Python mong doi. Giu rieng voi bo so
# that de bai test van bao duoc loi ngay ca khi chua chay bo tinh ATWI.
BIEN = [
    (93.85, 1, "93.8"),    # double = 93.849999999999994 -> xuong
    (0.05, 1, "0.1"),      # double = 0.050000000000000003 -> len
    (0.15, 1, "0.1"),      # double = 0.14999999999999999 -> xuong
    (2.435, 1, "2.4"),
    (0.25, 1, "0.2"),      # dung nua, lam tron ve chu so CHAN
    (0.75, 1, "0.8"),      # dung nua, chu so chan la 8
    (2.5, 0, "2"),         # dung nua -> 2 chu khong phai 3
    (3.5, 0, "4"),
    (80.59, 1, "80.6"),
    (40.37, 2, "40.37"),
    (100.0, 1, "100.0"),
    (0.0, 2, "0.00"),
]


def test_lam_tron_truong_hop_bien():
    """Ham lam tron cua giao dien trung Python o moi truong hop bien da biet."""
    ham = _trich_ham_lam_tron()
    ra = _chay_node(ham, [(v, nd) for v, nd, _ in BIEN])
    lech = [(v, nd, mong, thuc)
            for (v, nd, mong), thuc in zip(BIEN, ra) if thuc != mong]
    assert not lech, f"Lech voi Python: {lech}"
    # Va chinh Python cung phai ra dung nhu vay — neu khong thi bang `BIEN` sai.
    sai = [(v, nd, mong, format(v, f".{nd}f"))
           for v, nd, mong in BIEN if format(v, f".{nd}f") != mong]
    assert not sai, f"Bang truong hop bien ghi sai ket qua cua Python: {sai}"


@pytest.mark.skipif(not KQ.is_dir(), reason="Chua co ket qua ATWI nhieu ngay")
def test_lam_tron_tren_so_that_cua_46_co_so():
    """Doi chieu tren TOAN BO so thuc ma man hinh se hien."""
    B = _nap_bo_bao_cao()
    if not B.thu_muc_ngay(KQ):
        pytest.skip("results/atwi_thang11 khong phai bo cuc nhieu ngay")
    D = B.tinh()

    # (gia tri, so chu so thap phan) — dung so chu so ma giao dien dung.
    can_kiem: list[tuple[float, int]] = []
    for u in D["don_vi"].values():
        for cot, nd in (("mean", 2), ("p95", 2), ("max", 2),
                        ("tai_gio", 1), ("ksvkl_can_thiet", 2),
                        ("thieu_hut_vi_tri", 2), ("ty_le_dinh_tb", 0),
                        ("ty_le_normal", 1), ("ty_le_watch", 1),
                        ("ty_le_high", 1), ("ty_le_critical", 1),
                        ("mean_ngay_min", 2), ("mean_ngay_max", 2)):
            v = u.get(cot)
            if isinstance(v, (int, float)):
                # Giao dien nhan gia tri DA lam tron 2 chu so tu API; kiem tren
                # dung gia tri do, khong phai gia tri tho.
                can_kiem.append((round(float(v), 2), nd))
        for mang in ("dinh_tung_gio", "ty_le_vuot_tung_gio"):
            for v in (u.get(mang) or {}).values():
                if isinstance(v, (int, float)):
                    can_kiem.append((round(float(v), 2), 1))

    assert len(can_kiem) > 1000, f"Qua it so de kiem: {len(can_kiem)}"
    ra = _chay_node(_trich_ham_lam_tron(), can_kiem)

    lech = []
    for (v, nd), thuc in zip(can_kiem, ra):
        mong = format(v, f".{nd}f")
        if thuc != mong:
            lech.append({"gia_tri": repr(v), "so_le": nd,
                         "python": mong, "web": thuc})
    assert not lech, (
        f"{len(lech)}/{len(can_kiem)} con so in ra khac nhau giua ban bao cao "
        f"va trang web. Vi du: {lech[:8]}")
