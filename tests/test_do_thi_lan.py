"""Khoa HINH HOC cua do thi mat dat dung tu `taxiway_centerlines.geojson`.

Yeu cau cua chu du an: tuyen lan phai nam dung tren hinh hoc duong lan cong bo.
Moi phep kiem o day do voi HINH HOC GOC (`tim_goc`) chu khong voi do thi da
phang hoa — do voi chinh do thi thi chi xac nhan no nhat quan voi chinh no.

Nguong trong tep nay deu DO TRUOC roi moi dat, ghi ngay canh tung phep kiem.

Chay: .venv/Scripts/python.exe -m pytest tests/test_do_thi_lan.py -q
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import pytest
from shapely.geometry import Point

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "FTS Server" / "scenario"))

from _do_thi_lan import (  # noqa: E402
    DUNG_SAI_GOP_M, LECH_TIM_TOI_DA_M, DoThiLan, doc_ben, doc_duong_chc,
)

SAN = ["VVDN", "VVNB", "VVTS"]

# Ty le lien thong do duoc sau khi phang hoa + gop 5 m + loc canh lech tim:
#   VVDN 94,9 %   VVNB 100,0 %   VVTS 95,0 %
# Nguong 90 % de con cho du lieu thay doi ma van bat duoc hoi quy that (truoc
# khi phang hoa, ba san chi dat 56,3 / 45,1 / 22,9 %).
TY_LE_LIEN_THONG_TOI_THIEU = 90.0

# Cach mang duong lan qua tri nay thi coi nhu ben do khong noi vao mang. Do
# duoc o VVNB: 4/198 ben (S3 146 m, S5 139 m, VAECON HANGAR 213 m) la nha chua
# hoac bai do xa, khong co duong lan ve tren ho so.
BEN_XA_MANG_M = 120.0

# He so vong = cu ly duong lan / cu ly duong chim bay. Do duoc tren tuyen
# ben -> dau CHC thu nhat: trung vi 1,18-1,30, lon nhat 1,97.
HE_SO_VONG_TOI_DA = 2.5


@pytest.fixture(scope="module", params=SAN)
def do_thi(request) -> DoThiLan:
    return DoThiLan(request.param)


def _lech_doc(g: DoThiLan, a, b) -> float:
    d = math.dist(a, b)
    n = max(2, int(d / 5.0) + 1)
    return max(Point(a[0] + (b[0] - a[0]) * k / n,
                     a[1] + (b[1] - a[1]) * k / n).distance(g.hop_tim)
               for k in range(n + 1))


# --------------------------------------------------------------- do thi
def test_mang_lien_thong_du_de_dinh_tuyen(do_thi):
    tk = do_thi.thong_ke()
    assert tk["ty_le_lien_thong_pct"] >= TY_LE_LIEN_THONG_TOI_THIEU, (
        f"{do_thi.icao}: mang chi lien thong {tk['ty_le_lien_thong_pct']} % "
        f"({tk['nut_mang_chinh']}/{tk['so_nut']} nut)")


def test_moi_nut_nam_tren_tim_duong_lan(do_thi):
    """Nut sinh tu phang hoa nen phai trung tim; gop 5 m co the keo lech toi do."""
    xau = [(i, round(Point(*p).distance(do_thi.hop_tim), 2))
           for i, p in enumerate(do_thi.nut)
           if Point(*p).distance(do_thi.hop_tim) > DUNG_SAI_GOP_M + 0.6]
    assert not xau, f"{do_thi.icao}: {len(xau)} nut lech tim quá dung sai gộp, vd {xau[:5]}"


def test_moi_canh_nam_doc_tren_tim_duong_lan(do_thi):
    """Phep kiem CHINH: canh khong duoc 'nhay qua' cho khong co duong lan.

    Lay mau moi 5 m doc tung canh chu khong chi o trung diem — trung diem co the
    rot trung mot tim duong khac cat ngang ma ca canh van ra ngoai le duong.
    """
    xau = []
    for a, b, _d in do_thi.canh:
        lech = _lech_doc(do_thi, do_thi.nut[a], do_thi.nut[b])
        if lech > LECH_TIM_TOI_DA_M:
            xau.append((a, b, round(lech, 1)))
    assert not xau, (f"{do_thi.icao}: {len(xau)} canh lech tim > "
                     f"{LECH_TIM_TOI_DA_M} m lot qua bo loc, vd {xau[:5]}")


def test_canh_bi_loai_deu_that_su_lech_tim(do_thi):
    """Bo loc khong duoc loai nham canh hop le."""
    for c in do_thi.canh_loai:
        assert c["lech_tim_m"] > LECH_TIM_TOI_DA_M, (
            f"{do_thi.icao}: canh {c} bi loai nhung lech tim khong vuot nguong")


def test_dung_lai_cho_ket_qua_giong_het(do_thi):
    """Seed co dinh: cung du lieu, cung tham so -> cung do thi."""
    lai = DoThiLan(do_thi.icao)
    assert (len(lai.nut), len(lai.canh), len(lai.chinh)) == \
           (len(do_thi.nut), len(do_thi.canh), len(do_thi.chinh))
    assert lai.nut[:50] == do_thi.nut[:50]


# ------------------------------------------------------------- dinh tuyen
@pytest.fixture(scope="module")
def tuyen(do_thi):
    """Tuyen ngan nhat tu moi ben do toi DAU CHC thu nhat (theo so hieu)."""
    ben = doc_ben(do_thi.icao)
    chc = doc_duong_chc(do_thi.icao)
    assert ben, f"{do_thi.icao}: khong co ben do"
    assert chc, f"{do_thi.icao}: khong co du lieu duong CHC da kiem chung"
    so = sorted(chc)[0]
    nut_chc = do_thi.nut_quanh_tim_chc(*chc[so])
    ra = []
    for b in ben:
        i, d0 = do_thi.nut_gan(b["lat"], b["lon"])
        if d0 > BEN_XA_MANG_M:
            ra.append({"ben": b["ten"], "xa_mang_m": round(d0, 1), "duong": None})
            continue
        duong, dai = min((do_thi.duong_di(i, j) for j in nut_chc),
                         key=lambda x: x[1])
        ra.append({"ben": b["ten"], "xa_mang_m": round(d0, 1),
                   "duong": duong, "dai_m": dai, "nut_dau": i})
    return {"rwy": so, "tuyen": ra}


def test_moi_ben_gan_mang_deu_co_duong_toi_duong_chc(do_thi, tuyen):
    thieu = [t["ben"] for t in tuyen["tuyen"]
             if t["duong"] is not None and not t["duong"]]
    assert not thieu, (f"{do_thi.icao}: {len(thieu)} ben khong co duong lan toi "
                       f"{tuyen['rwy']}: {thieu[:5]}")


def test_tuyen_lan_bam_tim_duong_lan_tu_dau_den_cuoi(do_thi, tuyen):
    """Phep kiem chu du an yeu cau: tuyen phai nam tren duong lan THAT."""
    xau = []
    for t in tuyen["tuyen"]:
        if not t["duong"]:
            continue
        for u, v in zip(t["duong"], t["duong"][1:]):
            lech = _lech_doc(do_thi, do_thi.nut[u], do_thi.nut[v])
            if lech > LECH_TIM_TOI_DA_M:
                xau.append((t["ben"], round(lech, 1)))
                break
    assert not xau, (f"{do_thi.icao}: {len(xau)} tuyen ra ngoai tim duong lan, "
                     f"vd {xau[:5]}")


def test_tuyen_khong_vong_vo_ly(do_thi, tuyen):
    xau = []
    for t in tuyen["tuyen"]:
        if not t["duong"] or len(t["duong"]) < 2:
            continue
        thang = math.dist(do_thi.nut[t["duong"][0]], do_thi.nut[t["duong"][-1]])
        if thang < 50.0:
            continue
        hs = t["dai_m"] / thang
        if hs > HE_SO_VONG_TOI_DA:
            xau.append((t["ben"], round(hs, 2)))
    assert not xau, (f"{do_thi.icao}: {len(xau)} tuyen vong > "
                     f"{HE_SO_VONG_TOI_DA} lan duong chim bay, vd {xau[:5]}")


def test_so_lieu_do_duoc(do_thi, tuyen):
    """Khong phai phep kiem dat/khong dat — in so lieu de doi chieu giua cac lan."""
    co = [t for t in tuyen["tuyen"] if t["duong"]]
    dai = sorted(t["dai_m"] for t in co)
    print(f"\n  {do_thi.icao}: {len(co)}/{len(tuyen['tuyen'])} ben co duong toi "
          f"{tuyen['rwy']}; cu ly lan trung vi {dai[len(dai) // 2]:.0f} m, "
          f"xa nhat {dai[-1]:.0f} m; lien thong "
          f"{do_thi.thong_ke()['ty_le_lien_thong_pct']} %; loai "
          f"{len(do_thi.canh_loai)} canh lech tim")
    assert co, f"{do_thi.icao}: khong tuyen nao dung duoc"
