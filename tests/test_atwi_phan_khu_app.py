"""Khoa cach gan the phan khu TMC/ARR cho APP Noi Bai va APP Tan Son Nhat.

Nguon quy tac: `FTS Server/data/app_tmc_arr_rules_vvts_vvnb.json`
(tai lieu: `docs/APP_TMC_ARR_RULES_VVTS_VVNB.md`).

VI SAO CAN KHOA: hai co so nay co co che KHAC HAN nhau, va su khac do rat de
bi "don gian hoa" nham khi ai do doc luot:

  Tan Son Nhat — moi phan khu MOT EC + MOT PLC rieng (4 nguoi).
  Noi Bai      — hai EC rieng nhung CHI MOT PLC DUNG CHUNG cho ca hai phan
                 khu (3 nguoi). Day la quyet dinh cua nguoi dung 28/12/2026:
                 KHONG chia deu 50/50, KHONG cong gop PLC vao mau so voi EC —
                 moi vi tri truc la 01 con nguoi doc lap co nguong tai rieng.

Va mot diem nua rat de lam sai: trong khung gop 17:00-22:00 UTC o Noi Bai,
CHI hai vi tri EC gop lai; vi tri PLC dung chung GIU NGUYEN. Gop ca PLC vao
la sai mo hinh nhan su.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parent.parent
VI_TRI = GOC / "FTS Server" / "data" / "atwi_positions.json"
QUY_TAC = GOC / "FTS Server" / "data" / "app_tmc_arr_rules_vvts_vvnb.json"

# `phan_khu_app` nam trong `FTS Server/tools`, khong phai goi package — phai them
# vao sys.path, giong cach `tests/test_tinh_atwi_moi_co_so.py` lam.
_TOOLS = str(GOC / "FTS Server" / "tools")
if _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)


@pytest.fixture(scope="module")
def ds() -> list[dict]:
    j = json.loads(VI_TRI.read_text(encoding="utf-8"))
    if isinstance(j, list):
        return j
    return j.get("positions") or next(v for v in j.values() if isinstance(v, list))


@pytest.fixture(scope="module")
def qt() -> dict:
    return json.loads(QUY_TAC.read_text(encoding="utf-8"))


def _gan(ds: list[dict]) -> dict[str, dict]:
    return {v["id"]: v for v in ds if v.get("phan_khu_atwi")}


def test_du_bay_vi_tri_duoc_gan_the(ds):
    g = _gan(ds)
    assert len(g) == 7, (
        f"Phai co dung 7 vi tri mang `phan_khu_atwi` (4 TSN + 3 Noi Bai), "
        f"dang co {len(g)}: {sorted(g)}"
    )


def test_tan_son_nhat_moi_phan_khu_mot_EC_mot_PLC(ds):
    g = _gan(ds)
    for pk in ("VVTS_TMC", "VVTS_ARR"):
        vai = sorted(v["vai_atwi"] for v in g.values() if v["phan_khu_atwi"] == pk)
        assert vai == ["EC", "PLC"], (
            f"{pk} phai co dung 01 EC + 01 PLC theo MANOPS PB 04/2025, dang co: {vai}"
        )


def test_noi_bai_hai_EC_rieng_va_MOT_PLC_dung_chung(ds):
    g = _gan(ds)
    ec = [k for k, v in g.items() if v["phan_khu_atwi"] in ("VVNB_TMC_EC", "VVNB_ARR_EC")]
    plc = [k for k, v in g.items() if v["phan_khu_atwi"] == "VVNB_APP_PLC"]
    assert len(ec) == 2, f"Noi Bai phai co dung 2 vi tri EC rieng, dang co: {ec}"
    assert len(plc) == 1, (
        f"Noi Bai phai co DUNG MOT vi tri PLC dung chung cho ca hai phan khu "
        f"(khong phai moi phan khu mot PLC nhu TSN), dang co: {plc}"
    )


def test_khung_gop_noi_bai_chi_gop_EC_khong_gop_PLC(ds, qt):
    g = _gan(ds)
    gop = {k: v["gop_khung_gio"] for k, v in g.items() if v.get("gop_khung_gio")}
    assert len(gop) == 2, (
        f"Chi hai vi tri EC cua Noi Bai duoc gop theo khung gio, dang co: {sorted(gop)}"
    )
    for k, v in gop.items():
        assert g[k]["vai_atwi"] == "EC", f"{k} khong phai EC ma lai co `gop_khung_gio`"
        assert g[k]["phan_khu_atwi"] != "VVNB_APP_PLC"

    # Khung gio phai khop quy tac goc, khong go tay lech di.
    nhap = qt["VVNB"]["nhap_phan_khu"]
    tu, den = nhap["khung_gio_co_dinh_UTC"]
    for k, v in gop.items():
        assert (v["tu_UTC"], v["den_UTC"]) == (tu, den), (
            f"{k}: khung gop {v['tu_UTC']}-{v['den_UTC']} lech quy tac goc {tu}-{den}"
        )


def test_gan_the_KHONG_lam_doi_bien_che(ds):
    """Gan the la viec dan nhan, tuyet doi khong duoc dong vao so nguoi."""
    tong = sum(int(v.get("atcoCount") or 0) for v in ds)
    assert tong == 88, (
        f"Tong KSVKL phai van la 88 sau khi gan the, dang la {tong}. "
        f"Gan the chi dan nhan phan khu, khong duoc them/bot nguoi."
    )
    for v in _gan(ds).values():
        assert int(v["atcoCount"]) == 1, (
            f"{v['id']}: moi vi tri truc duoc gan the phai la DUNG 01 nguoi "
            f"(mau so rieng), dang la {v['atcoCount']}"
        )


def test_ma_phan_khu_khop_tai_lieu_quy_tac(ds, qt):
    g = _gan(ds)
    khai = set(k for k in qt["VVNB"]["vi_tri_bao_cao"]
               if not k.startswith("_") and k != "che_do_gop_17_22_UTC")
    dung = {v["phan_khu_atwi"] for v in g.values() if v["phan_khu_atwi"].startswith("VVNB")}
    assert dung == khai, (
        f"Ma phan khu Noi Bai trong atwi_positions.json ({sorted(dung)}) "
        f"khong khop danh sach vi tri bao cao trong quy tac ({sorted(khai)})"
    )


def test_moi_the_deu_chi_ve_tep_quy_tac(ds):
    """Truy vet duoc nguon: moi the phai ghi ro lay quy tac tu dau."""
    for v in _gan(ds).values():
        assert v.get("nguon_quy_tac", "").endswith("app_tmc_arr_rules_vvts_vvnb.json"), (
            f"{v['id']} thieu `nguon_quy_tac` tro ve tep quy tac"
        )


# ---------------------------------------------------------------------------
# app-arr = app-tmc: nguyên nhân và cách gỡ
# ---------------------------------------------------------------------------
#
# Đo 29/12/2026 trên `results/atwi_thang11/*`: `pos-*-app-arr-ec` và
# `pos-*-app-tmc-ec` ra SỐ Y HỆT NHAU (VVTS 253,51/69,0 cả hai).
#
# Nguyên nhân là THIẾT KẾ của hàm sản phẩm, không phải lỗi gán vùng —
# `atwi_analyzer.py:313` ghi nguyên văn: *"Per-position workload is just the same
# per-window task totals, re-summed over whichever taskCodes belong to each
# position."* Mọi vị trí của một đơn vị dùng chung MỘT chuỗi đếm, chỉ khác bộ mã;
# mà hai vị trí này khai taskCodes y hệt nhau.
#
# Cờ `--tach-phan-khu-app` gỡ đúng chỗ đó: mỗi phân khu con thành một ĐƠN VỊ
# riêng với tập mẫu riêng. Đã chạy thử trên `TSNLT-25-23-48X2`:
#     VVTS_ARR  pos-vvts-app-arr-ec  toàn cuộc 80,75  đỉnh 171,42
#     VVTS_TMC  pos-vvts-app-tmc-ec  toàn cuộc 81,76  đỉnh 216,35
#
# Hai bài dưới là GUARD MỨC MÃ NGUỒN, không phải kiểm hành vi: chạy được bộ tính
# cần tệp `.track.json` mà kho mã không chứa (30 tệp track của bản 30 ngày đã
# mất). Chúng chặn việc ai đó gỡ mất hai thứ khiến kết quả không tự mô tả được.

_BO_TINH = GOC / "FTS Server" / "tools" / "tinh_atwi_moi_co_so.py"


def test_ket_qua_phai_ghi_lai_co_tach_phan_khu():
    """Thiếu trường này thì đọc một tệp kết quả không biết nó ở chế độ nào.

    Bản tách có khoá đơn vị `VVTS_ARR`/`VVTS_TMC`, bản không tách có `VVTS-APP`,
    và hai bản KHÔNG so trực tiếp được với nhau.
    """
    nguon = _BO_TINH.read_text(encoding="utf-8")
    assert '"tach_phan_khu_app": args.tach_phan_khu_app' in nguon, (
        "cờ tách phân khu không còn được ghi vào `tham_so` của kết quả"
    )


def test_bat_co_thi_phai_canh_bao_cam_cong_cac_phan_khu_con():
    """Tổng các phân khu con LỚN HƠN tổng cơ sở mẹ là ĐÚNG, không phải lỗi.

    Đo được: số (tàu bay × cửa sổ) 265 → 376 (1,42 lần), tổng tải 3,81 → 4,80
    giờ công (1,26 lần), và 16/17 cửa sổ có tàu bay ở CẢ HAI phân khu con. Một
    tàu bay đang được bàn giao TMC→ARR thật sự nằm ở cả hai phân khu trong cửa
    sổ đó và CẢ HAI kiểm soát viên đều nhìn nó.

    Vì vậy kỳ vọng "tách cơ sở ra mà tổng tải tăng là sai" tự nó mới sai — đúng
    như điều `test_vi_tri_dung_chung_vung_phai_canh_bao` đã cảnh báo cho trường
    hợp KHÔNG tách.
    """
    nguon = _BO_TINH.read_text(encoding="utf-8")
    assert "CAM CONG tai cac don vi con" in nguon, (
        "mất cảnh báo cấm cộng tải các phân khu con — thiếu nó thì người đọc sẽ"
        " cộng lại và kết luận sai về tổng tải APP"
    )
    assert "atwi_analyzer.py:313" in nguon, (
        "mất ghi chú về nguyên nhân gốc (mọi vị trí dùng chung một chuỗi đếm)"
    )


# ---------------------------------------------------------------------------
# Thiếu dữ liệu ARP: phải LÙI VỀ KHÔNG TÁCH, không được ngã
# ---------------------------------------------------------------------------
#
# Cắt phân khu cần toạ độ ARP của VVTS/VVNB từ bộ AIXM, mà bộ đó KHÔNG nằm trong
# git. Lật mặc định `--tach-phan-khu-app` sang BẬT (29/12/2026) làm chỗ này lòi
# ra ngay: hai bài `test_tinh_atwi_moi_co_so.py` đỏ với `KeyError: 'VVTS'` TRẦN —
# không nói thiếu tệp gì, lấy ở đâu.
#
# Ngã ở đây thì TOÀN BỘ phép tính ATWI biến mất chỉ vì một tính năng phụ. Nay lùi
# về không tách, và lùi có GHI LẠI.


def test_thieu_arp_nem_ngoai_le_RIENG_khong_phai_KeyError():
    """"Thiếu dữ liệu đầu vào" và "tính sai" là hai việc, phải báo khác nhau."""
    import phan_khu_app as P

    assert issubclass(P.ThieuARP, RuntimeError)
    assert not issubclass(P.ThieuARP, KeyError), (
        "dùng KeyError thì bên gọi không phân biệt được với lỗi tra khoá thật"
    )


def test_thieu_arp_bao_ro_thieu_tep_gi_va_lay_o_dau():
    """Thông báo phải nêu đường dẫn nguồn và cách đi tiếp."""
    import phan_khu_app as P

    if not P.kiem_arp():
        pytest.skip("máy này CÓ dữ liệu ARP nên không dựng được tình huống thiếu")
    with pytest.raises(P.ThieuARP) as e:
        P.nhan_phan_khu_ca_ngay({"X1": [(0.0, 10.8, 106.7, 1000.0, 200.0, 90.0)] * 6},
                                P.nap_quy_tac())
    tb = str(e.value)
    assert "aerodromes.json" in tb, "không nêu tệp nguồn"
    assert "--khong-tach-phan-khu-app" in tb, "không nêu cách đi tiếp"


def test_kiem_arp_bao_dung_icao_nao_thieu():
    """`kiem_arp()` là phép kiểm TRƯỚC, để bên gọi không phải bắt ngoại lệ."""
    import phan_khu_app as P

    thieu = P.kiem_arp()
    assert isinstance(thieu, list)
    assert set(thieu) <= {"VVTS", "VVNB"}


def test_bo_tinh_lui_ve_khong_tach_thay_vi_nga():
    """Lùi phải GHI LẠI, và `tham_so` phải khai trạng thái THẬT.

    Im lặng lùi còn tệ hơn ngã: người đọc tưởng mình có số đã tách.
    """
    nguon = (GOC / "FTS Server" / "tools" / "tinh_atwi_moi_co_so.py").read_text(
        encoding="utf-8")
    assert "except ThieuARP as e:" in nguon, "không còn bắt ThieuARP để lùi"
    assert 'bao_cao_pk = {"lui_ve_khong_tach": str(e)}' in nguon, (
        "lùi mà không ghi lại lý do"
    )
    assert "args.tach_phan_khu_app = False" in nguon, (
        "`tham_so` sẽ khai trạng thái ĐƯỢC YÊU CẦU chứ không phải trạng thái THẬT"
    )
