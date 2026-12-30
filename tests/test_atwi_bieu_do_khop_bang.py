"""Khoa: bieu do, phu luc Excel va bang trong ban Word phai cung mot con so.

VI SAO CO TEP NAY (27/12/2026): cung mot khiem khuyet da tai xuat o BA cho.
Ban ghi moi ngay dai ~30,4 gio (365 cua so) chu khong phai 24 gio, vi kich ban
chay tiep cho den khi chuyen bay cuoi cung ha canh. Ai doc thang cot
`ATWI_mean` cua `atwi_summary_all_units.csv` thi nhan mau so phinh 39 %:

  - `ve_bieu_do_atwi_thang11.py`  -> Phan khu 4 ACC Ha Noi ra 30,19 %
  - `xuat_phu_luc_excel_atwi.py`  -> cot "ATWI TB thang" va ca phan tram
                                      phan bo muc tai cung dem 365 cua so
  - bang trong ban Word           -> 40,37 % (DUNG, vi `tinh()` tu tinh lai)

Hau qua: hinh PNG va bang nam canh nhau trong CUNG MOT van ban trinh Tong giam
doc noi hai con so lech nhau 1,34 lan.

Test nay KHONG chep lai cong thuc. No GOI chinh cac ham cua san pham roi doi
chieu ket qua — neu mai sau co ai lai doc thang cot tom tat, test do.
"""
from __future__ import annotations

import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parent.parent
KQ = GOC / "results" / "atwi_thang11"
sys.path.insert(0, str(GOC / "FTS Server" / "tools"))


def _ngay_co() -> list[Path]:
    if not KQ.is_dir():
        return []
    return sorted(d for d in KQ.iterdir()
                  if d.is_dir() and re.fullmatch(r"\d{4}-\d{2}-\d{2}", d.name)
                  and (d / "atwi_timeseries_by_unit.csv").exists())


can_ket_qua = pytest.mark.skipif(
    not _ngay_co(),
    reason="Chua co ket qua trong results/atwi_thang11/ (thu muc nay ngoai git) — "
           "chay `FTS Server/scenario/thang11_atwi/_chay_ca_thang.py` truoc.",
)


def _tb_doc_thang_bang_tom_tat() -> dict[str, float]:
    """Cach LAM SAI — gop cot `ATWI_mean` cua bang tom tat tung ngay.

    Giu lai trong test de chung minh hai cach ra con so KHAC NHAU. Neu mot
    ngay nao do hai cach trung nhau thi test duoi se tu bao, vi luc do phep
    cat khong con y nghia va can xem lai do dai ban ghi.
    """
    g = defaultdict(list)
    for d in _ngay_co():
        p = d / "atwi_summary_all_units.csv"
        if not p.exists():
            continue
        with open(p, encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                try:
                    g[r["don_vi"]].append(float(r["ATWI_mean"]))
                except (KeyError, TypeError, ValueError):
                    pass
    return {k: sum(v) / len(v) for k, v in g.items() if v}


@can_ket_qua
def test_bo_ve_bieu_do_tinh_trung_binh_tu_chuoi_da_cat():
    """`gom_tb_da_cat` phai khac han cach gop cot tom tat — tuc da thuc su cat."""
    import ve_bieu_do_atwi_thang11 as bd

    ngay, bo_cuc = bd.nap_tat_ca(KQ)
    assert bo_cuc == "nhieu_ngay", f"Bo cuc la {bo_cuc}, test nay viet cho nhieu ngay"

    dung = {k: sum(v) / len(v) for k, v in bd.gom_tb_da_cat(ngay).items() if v}
    sai = _tb_doc_thang_bang_tom_tat()
    assert dung, "gom_tb_da_cat khong tra ve don vi nao"

    chung = set(dung) & set(sai)
    assert chung, "Khong co don vi chung de doi chieu"
    lech = [dv for dv in chung if abs(dung[dv] - sai[dv]) > 0.01]
    assert lech, (
        "Hai cach tinh ra con so Y HET nhau. Nghia la ban ghi dung 24 gio, "
        "hoac phep cat khong con tac dung — xem lai do dai ban ghi truoc khi "
        "xoa test nay."
    )


@can_ket_qua
def test_bieu_do_khop_bang_o_don_vi_cao_nhat():
    """Con so ATWI_mean CAO NHAT tren bieu do phai trung bang, sai so < 0,01 %.

    Day la con so de lo nhat: no la nhan in dam tren hinh 01 va la dong dau
    bang xep hang. Lech o day thi nguoi doc thay ngay.
    """
    import ve_bieu_do_atwi_thang11 as bd

    ngay, _ = bd.nap_tat_ca(KQ)
    tb_bd = {k: sum(v) / len(v) for k, v in bd.gom_tb_da_cat(ngay).items() if v}

    # Bang: tinh lai tu chuoi da cat, doc truc tiep tu CSV — DOC LAP voi
    # duong di cua bo ve bieu do, khong goi lai ham cua no.
    from bao_cao_atwi_thang11 import GIAY_TRONG_NGAY
    tong, dem = defaultdict(float), defaultdict(int)
    for d in _ngay_co():
        with open(d / "atwi_timeseries_by_unit.csv", encoding="utf-8-sig",
                  newline="") as f:
            for r in csv.DictReader(f):
                try:
                    if float(r.get("cua_so_bat_dau_giay") or 0) >= GIAY_TRONG_NGAY:
                        continue
                    tong[r["don_vi"]] += float(r["ATWI_percent"])
                    dem[r["don_vi"]] += 1
                except (KeyError, TypeError, ValueError):
                    pass
    tb_bang = {k: tong[k] / dem[k] for k in dem if dem[k]}

    cao = max(tb_bang, key=tb_bang.get)
    assert cao in tb_bd, f"Bieu do thieu don vi cao nhat {cao}"
    assert tb_bd[cao] == pytest.approx(tb_bang[cao], abs=0.01), (
        f"{cao}: bieu do {tb_bd[cao]:.2f} % vs bang {tb_bang[cao]:.2f} % — "
        f"lech {abs(tb_bd[cao] - tb_bang[cao]):.2f} diem phan tram. "
        f"Kiem xem co cho nao doc thang cot ATWI_mean cua bang tom tat khong."
    )


@can_ket_qua
def test_phu_luc_excel_cat_dung_moc_24_gio():
    """`chuoi_cat` cua bo xuat phu luc phai bo het cua so ngoai 24 gio."""
    import xuat_phu_luc_excel_atwi as px
    from bao_cao_atwi_thang11 import GIAY_TRONG_NGAY

    d = _ngay_co()[0].name
    cat = px.chuoi_cat(d)
    assert cat, f"chuoi_cat({d}) rong"
    ngoai = [r for r in cat
             if float(r.get("cua_so_bat_dau_giay") or 0) >= GIAY_TRONG_NGAY]
    assert not ngoai, f"Con {len(ngoai)} cua so ngoai 24 gio lot qua phep cat"

    tho = px.doc(str(KQ / d / "atwi_timeseries_by_unit.csv"))
    assert len(cat) < len(tho), (
        f"Phep cat khong bo hang nao ({len(tho)} hang) — ban ghi ngay {d} "
        f"co the dung 24 gio, xem lai truoc khi xoa test nay."
    )


# ---------------------------------------------------------------------------
# Nhãn đơn vị cho phân khu tiếp cận ĐÃ TÁCH
# ---------------------------------------------------------------------------
#
# Từ 29/12/2026 `tinh_atwi_moi_co_so.py` mặc định BẬT `--tach-phan-khu-app`, nên
# khoá đơn vị mới là `VVTS_ARR` / `VVTS_TMC` / `VVNB_APP_PLC` — dùng GẠCH DƯỚI.
# `dung_ten_co_so()` nhận diện nhánh bằng GẠCH NGANG (`VVNB-TWR`, `VVNB-APP`),
# nên nếu không có bảng riêng thì ba khoá này rơi xuống nhánh cuối và hiện ra
# bằng MÃ THÔ giữa một báo cáo tiếng Việt — đúng điều chú thích trong chính hàm
# đó cảnh báo: *"người đọc không có cách nào biết VVNB-TWR khác VVNB-APP ở chỗ
# nào"*.


def _ve_bieu_do_module():
    import importlib.util

    tep = GOC / "FTS Server" / "tools" / "ve_bieu_do_atwi_thang11.py"
    if not tep.exists():
        pytest.skip(f"chưa có {tep}")
    spec = importlib.util.spec_from_file_location("ve_bieu_do_atwi_thang11", tep)
    if spec is None or spec.loader is None:
        pytest.skip("không nạp được bộ vẽ")
    m = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(m)
    except ImportError as e:                      # matplotlib/numpy thiếu
        pytest.skip(f"thiếu phụ thuộc của bộ vẽ: {e}")
    return m


@pytest.mark.parametrize(
    ("khoa", "phai_co"),
    [
        # Tan Son Nhat: moi phan khu mot EC + mot PLC rieng
        ("VVTS_ARR", "phân khu ARR"),
        ("VVTS_TMC", "phân khu TMC"),
        # Noi Bai: hau to vai, vi CHI MOT PLC dung chung + che do gop 17-22 UTC.
        # Do duoc 30/12/2026 tren ban chay that — ban va dau chi phu dang Tan Son
        # Nhat nen bon khoa nay van hien ra bang ma tho.
        ("VVNB_ARR_EC", "phân khu ARR"),
        ("VVNB_TMC_EC", "phân khu TMC"),
        ("VVNB_APP_PLC", "hiệp đồng dùng chung"),
        ("VVNB_APP_COMBINED_EC", "hai phân khu gộp"),
    ],
)
def test_phan_khu_app_tach_ra_co_nhan_tieng_viet(khoa: str, phai_co: str) -> None:
    m = _ve_bieu_do_module()
    nhan = m.dung_ten_co_so(GOC, [khoa])[khoa]
    assert nhan != khoa, (
        f"{khoa} hiện ra bằng mã thô — thiếu nhãn thì báo cáo tiếng Việt sẽ có"
        f" mã ICAO trần sau khi lật mặc định --tach-phan-khu-app"
    )
    assert phai_co in nhan, f"{khoa} -> {nhan!r}, thiếu '{phai_co}'"


def test_nhan_cu_khong_bi_pha() -> None:
    """Lật mặc định không được làm hỏng nhãn của các khoá cũ."""
    m = _ve_bieu_do_module()
    ra = m.dung_ten_co_so(GOC, ["VVTS-TWR", "VVTS-APP", "VVHN-4", "VVHN"])
    assert "Đài kiểm soát tại sân" in ra["VVTS-TWR"]
    assert "Kiểm soát tiếp cận" in ra["VVTS-APP"]
    assert ra["VVHN-4"] == "ACC Hà Nội — Phân khu 4"
    assert ra["VVHN"] == "ACC Hà Nội (toàn ACC)"
