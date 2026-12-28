"""Kiểm bộ quy đổi giới hạn cao vùng P/R/D — chạy trên DỮ LIỆU THẬT, 74 vùng.

    python -m pytest tests/test_webfts_atc_prd_limits.py -q

VÌ SAO KIỂM TRÊN DỮ LIỆU THẬT CHỨ KHÔNG PHẢI DỮ LIỆU GIẢ: cái hỏng ở đây không
phải là thuật toán mà là **giả định về lược đồ nguồn**. Một test dựng sẵn
`{"UPPERLIMIT": "6700", "DISTVERT_1": "M"}` sẽ xanh mãi mãi kể cả khi nguồn thật
dùng dấu cách phân nghìn, lưu `goc` thành chuỗi repr, hay thêm giá trị
`TO BE SPECIFIED` — đúng ba thứ đã gặp ngày 28/12/2026.
"""
from __future__ import annotations

import json
import math
import os
import sys

import pytest

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_FTS = os.path.join(_REPO, "FTS Server")
if _FTS not in sys.path:
    sys.path.insert(0, _FTS)

from bluesky.plugins.webfts_atc.prd_limits import (  # noqa: E402
    FT_MOI_MET,
    GioiHanCao,
    ma_vung,
    quy_doi,
)

#: Tệp P/R/D dùng cho phép kiểm. Ưu tiên bản NẰM TRONG GIT (`WebATM/static/...`)
#: để chạy được từ một bản sao sạch; bản trong `FTS Server/data` đầy đủ hơn
#: nhưng không được theo dõi, nên nếu chỉ dựa vào nó thì ở worktree mới mọi
#: phép kiểm dữ liệu thật đều bị bỏ qua — đã gặp ngày 28/12/2026, 11 bài skip.
_TEP_GIT = os.path.join(_REPO, "WebATM", "static", "data", "vatm_kmz",
                        "vatm_prd_airspace.geojson")
_TEP_DAY_DU = os.path.join(_FTS, "data", "vungtroi_20261221", "khu_vuc_prd.geojson")
_TEP = _TEP_GIT if os.path.exists(_TEP_GIT) else _TEP_DAY_DU

can_du_lieu = pytest.mark.skipif(
    not os.path.exists(_TEP), reason=f"Không có {_TEP}"
)


def _vung() -> dict[str, dict]:
    """{mã vùng: properties} của toàn bộ tệp P/R/D thật."""
    with open(_TEP, encoding="utf-8") as f:
        j = json.load(f)
    ra = {}
    for ft in j["features"]:
        p = ft["properties"]
        m = ma_vung(p)
        if m:
            ra[m] = p
    return ra


@can_du_lieu
def test_doc_duoc_ma_cua_moi_vung():
    """74/74 vùng phải nhận dạng được mã — mất mã là mất luôn khả năng bật/tắt."""
    v = _vung()
    assert len(v) == 74, f"Chờ 74 vùng, đọc được {len(v)}"
    assert "VVD32" in v and "VVR19" in v


@can_du_lieu
def test_khong_vung_nao_lam_no_ham():
    """`quy_doi` không được ném lỗi với bất kỳ vùng nào, kể cả dữ liệu khuyết."""
    for m, p in _vung().items():
        g = quy_doi(p)
        assert isinstance(g, GioiHanCao), m
        # Khi không quy đổi được thì PHẢI có lý do đọc được, không im lặng.
        if g.tranh_ngang:
            assert g.ly_do.strip(), f"{m}: tránh ngang mà không ghi lý do"


@can_du_lieu
def test_moc_ALT_quy_doi_dung_met_sang_feet():
    """VVD41: trần `6 700` m ALT, sàn SFC → 0 ft đến 21.981 ft AMSL.

    Con số đối chiếu tính tay: 6700 / 0,3048 = 21.981,6 ft. Nếu ai đó đổi hệ số
    sang 3,28 (làm tròn) thì lệch 4 ft — test này bắt được.
    """
    g = quy_doi(_vung()["VVD41"])
    assert not g.tranh_ngang, g.ly_do
    assert g.san_ft == 0.0
    assert g.tran_ft == pytest.approx(6700 * FT_MOI_MET, abs=0.5)
    assert g.tran_ft == pytest.approx(21981.6, abs=0.5)


@can_du_lieu
def test_dau_cach_phan_nghin_khong_lam_hong_phep_doc():
    """Nguồn ghi `"6 700"` chứ không phải `"6700"` — bỏ sót là ra None rồi tránh thừa."""
    g = quy_doi(_vung()["VVD41"])
    assert g.tran_ft > 0, "dấu cách phân nghìn làm hỏng phép đọc số"


@can_du_lieu
def test_moc_HGT_thi_tranh_ngang_chu_khong_doan_cao_do():
    """VVD43 có sàn `200 m HGT` — thiếu địa hình nên phải tránh ngang.

    Đây là quyết định của người dùng 28/12/2026. Nếu sau này ai đó "sửa cho
    gọn" bằng cách coi HGT ≈ AMSL thì test này đỏ — và phải đỏ, vì đổi lại là
    tránh THIẾU ở vùng miền núi.
    """
    g = quy_doi(_vung()["VVD43"])
    assert g.tranh_ngang
    assert "HGT" in g.ly_do
    assert g.chua_do_cao(100.0) and g.chua_do_cao(41000.0), "tránh ngang phải chắn mọi mực bay"


@can_du_lieu
def test_UNL_la_vo_han_con_UNSPECIFIED_la_khong_biet():
    """Hai thứ KHÁC NHAU, gộp lại là bịa ra khẳng định mạnh hơn nguồn.

    LỌC QUA `g.nguon` CHỨ KHÔNG QUA `properties` THÔ: bản đầu của bài này tìm
    chuỗi `"'UPPERLIMIT': 'UNL'"` trong `properties["goc"]`, nên xanh với tệp
    lưu dict và ĐỎ với tệp lưu chuỗi phẳng — bám vào cách lưu thay vì vào dữ
    liệu. `nguon` do chính `quy_doi` dựng sau khi đã phân tích, nên một phép
    kiểm chạy đúng cho mọi lược đồ.
    """
    v = _vung()
    doc = {m: quy_doi(p) for m, p in v.items()}

    unl = [m for m, g in doc.items() if "'UNL'" in g.nguon]
    assert unl, "không tìm thấy vùng nào ghi UNL — kiểm lại dữ liệu"
    g = doc[unl[0]]
    assert not g.tranh_ngang, f"{unl[0]}: UNL là BIẾT (vô hạn), không phải không biết"
    assert g.tran_ft == math.inf

    chua = [m for m, g in doc.items()
            if "UNSPECIFIED" in g.nguon or "TO BE SPECIFIED" in g.nguon]
    assert chua, "không tìm thấy vùng nào ghi UNSPECIFIED — kiểm lại dữ liệu"
    g2 = doc[chua[0]]
    assert g2.tranh_ngang, f"{chua[0]}: trần chưa điền mà vẫn lọc theo độ cao"
    assert "chưa điền" in g2.ly_do


@can_du_lieu
def test_thong_ke_phu_song_de_nguoi_duyet_doc_duoc():
    """In tỷ lệ quy đổi được / phải tránh ngang. Không phải phép kiểm, là báo cáo.

    Vẫn đặt ngưỡng tối thiểu: nếu một thay đổi nào đó làm tụt số vùng quy đổi
    được xuống dưới một nửa thì gần như chắc chắn lược đồ nguồn đã đổi.
    """
    v = _vung()
    duoc = {m: quy_doi(p) for m, p in v.items()}
    so_duoc = sum(1 for g in duoc.values() if not g.tranh_ngang)
    ly_do = {}
    for g in duoc.values():
        if g.tranh_ngang:
            khoa = g.ly_do.split("—")[0].strip()[:48]
            ly_do[khoa] = ly_do.get(khoa, 0) + 1
    print(f"\nQuy đổi được {so_duoc}/{len(v)} vùng. Phải tránh ngang:")
    for k, n in sorted(ly_do.items(), key=lambda x: -x[1]):
        print(f"   {n:3d}  {k}")
    assert so_duoc >= len(v) // 2, (
        f"Chỉ quy đổi được {so_duoc}/{len(v)} — lược đồ nguồn có thể đã đổi"
    )


def test_khong_doc_duoc_thi_tranh_ngang_chu_khong_ngam():
    """Thuộc tính rỗng hoàn toàn: phải ra tránh ngang kèm lý do, không ném lỗi."""
    g = quy_doi({})
    assert g.tranh_ngang and g.ly_do.strip()


def test_goc_la_chuoi_repr_van_doc_duoc():
    """Một số tệp lưu `goc` thành chuỗi repr của dict Python chứ không phải JSON."""
    p = {"goc": "{'UPPERLIMIT': '3 000', 'DISTVERT_1': 'M', 'DISTVERT_2': 'ALT', "
                "'LOWERLIMIT': 'SFC', 'ICAO_TXT': 'TEST1'}"}
    g = quy_doi(p)
    assert not g.tranh_ngang, g.ly_do
    assert g.tran_ft == pytest.approx(3000 * FT_MOI_MET, abs=0.5)
    assert ma_vung(p) == "TEST1"


def test_goc_hong_khong_thanh_lo_hong_thuc_thi_ma():
    """`goc` là chuỗi không phải literal → trả rỗng, không chạy mã."""
    g = quy_doi({"goc": "__import__('os').system('echo hong')"})
    assert g.tranh_ngang


def test_nguon_mau_thuan_thi_tranh_ngang():
    """Sàn cao hơn trần: ghi rõ mâu thuẫn, KHÔNG tự ý hoán đổi hai đầu."""
    g = quy_doi({"goc": {"UPPERLIMIT": "1 000", "DISTVERT_1": "M", "DISTVERT_2": "ALT",
                         "LOWERLIMIT": "3 000", "DISTVERT_3": "M", "DISTVERT_4": "ALT"}})
    assert g.tranh_ngang and "mâu thuẫn" in g.ly_do


def test_don_vi_la_khong_ho_tro_thi_tranh_ngang():
    """Nguồn 28/12 chỉ có 'M'. Gặp đơn vị khác thì báo, không nhận bừa là mét."""
    g = quy_doi({"goc": {"UPPERLIMIT": "10 000", "DISTVERT_1": "FT", "DISTVERT_2": "ALT",
                         "LOWERLIMIT": "SFC"}})
    assert g.tranh_ngang and "FT" in g.ly_do
