"""Kiểm cầu nối thoại thật -> mã tác vụ ATWI, và hàng rào bảo mật của nó.

Hai nhóm bài:

1. **Bảo mật** — phần hiệp đồng (tiếng Việt, qua hotline) chỉ được chứa SỐ và MÃ
   cố định. Đây là ràng buộc cứng: hiệp đồng nội bộ là nơi tên người xuất hiện,
   nên không một dòng nguyên văn nào được lọt vào kho mã. Bài kiểm duyệt bằng
   cách khẳng định *kiểu dữ liệu* (mọi lá đều là int, mọi khoá đều nằm trong tập
   mã đã khai báo) thay vì đi dò tên — dò tên thì luôn sót, còn ràng buộc kiểu
   thì không có kẽ hở.

2. **Đúng đắn của bộ nhận diện** — chốt lại hai lỗi dương tính giả ĐÃ ĐO ĐƯỢC
   trên dữ liệu thật, để không ai vô tình đặt lại:
   * `bo_dau` đưa đ -> d, nên `\\bdong\\b` ăn luôn "hiệp đồng / hoạt động /
     đồng ý" — từng thổi tác vụ thời tiết từ 12 lên 97 dòng;
   * `đài chỉ huy` là từ XƯNG HÔ chỉ chính đài TWR, không phải dấu hiệu có tác
     vụ mặt đất — từng ăn 77 dòng.
"""

from __future__ import annotations

import json
import os
import re

import pytest

from tools.trich_huan_lenh_thuc_te import (
    HO_HIEP_DONG,
    HO_HUAN_LENH,
    LOAI_VI_TRI,
    MA_ATWI,
    bang_atwi_theo_vi_tri,
    la_khung_bao_cao,
    thong_ke_hiep_dong,
    xep_ho_hiep_dong,
)

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEP_KQ = os.path.join(GOC, "FTS Server", "data", "huan_lenh_thuc_te.json")
TEP_TAC_VU = os.path.join(GOC, "FTS Server", "data", "atwi_task_index.json")

#: Dấu tiếng Việt — dùng để khẳng định phần số liệu hiệp đồng không có chữ Việt.
_CO_DAU = re.compile(r"[àáâãèéêìíòóôõùúăđĩũơưạảấầẩẫậắằẳẵặẹẻẽếềể"
                     r"ễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹ]", re.IGNORECASE)


@pytest.fixture(scope="module")
def ket_qua() -> dict:
    if not os.path.exists(TEP_KQ):
        pytest.skip(f"chưa có {TEP_KQ}; sinh lại bằng tools/trich_huan_lenh_thuc_te.py")
    with open(TEP_KQ, encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture(scope="module")
def ma_tac_vu_hop_le() -> set[str]:
    with open(TEP_TAC_VU, encoding="utf-8") as f:
        return {t["code"] for t in json.load(f)}


# ---------------------------------------------------------------------------
# 1. Bảo mật: hiệp đồng chỉ được là số + mã
# ---------------------------------------------------------------------------


def _la_so(x: object) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def test_hiep_dong_theo_vi_tri_chi_chua_so(ket_qua: dict) -> None:
    """Mọi lá trong bảng hiệp đồng theo vị trí phải là số nguyên."""
    ma_ho = {ma for ma, _t, _a, _r in HO_HIEP_DONG}
    goi = ket_qua["hiep_dong"]["theo_vi_tri_kiem_soat"]
    assert goi, "bảng hiệp đồng theo vị trí rỗng — bộ nhận diện không chạy?"
    for vi_tri, g in goi.items():
        assert _CO_DAU.search(vi_tri) is None, f"mã vị trí có dấu tiếng Việt: {vi_tri!r}"
        assert _la_so(g["so_luot"])
        for ho, n in g["theo_ho"].items():
            assert ho in ma_ho, f"mã họ lạ: {ho!r}"
            assert _la_so(n), f"{vi_tri}/{ho} không phải số: {n!r}"


def test_hiep_dong_doi_tac_chi_chua_so(ket_qua: dict) -> None:
    ma_ho = {ma for ma, _t, _a, _r in HO_HIEP_DONG}
    for ho, n in ket_qua["hiep_dong"]["doi_tac_khong_quy_duoc_vi_tri"].items():
        assert ho in ma_ho, f"mã họ lạ: {ho!r}"
        assert _la_so(n)


def test_hiep_dong_khong_co_truong_mau_cau(ket_qua: dict) -> None:
    """Phần hiệp đồng tuyệt đối không được có trường chứa nguyên văn."""
    hd = ket_qua["hiep_dong"]
    assert "mau_cau" not in json.dumps(hd, ensure_ascii=False), (
        "phần hiệp đồng có trường mẫu câu — nguyên văn tiếng Việt đã lọt vào kho mã"
    )
    for muc in hd["ho"]:
        assert set(muc) == {"ma", "ten", "ma_atwi", "so_lan"}, (
            f"mục họ hiệp đồng có trường ngoài dự kiến: {sorted(muc)}"
        )


def test_xep_ho_hiep_dong_chi_tra_ve_ma() -> None:
    """Ranh giới bảo mật: hàm phân loại không bao giờ trả lại văn bản đầu vào."""
    ma_ho = {ma for ma, _t, _a, _r in HO_HIEP_DONG}
    cau = "ĐÀI CHỈ HUY GỌI TRỰC PHỤ, XE FOLLOW ME ĐANG RA ĐƯỜNG LĂN"
    ra = xep_ho_hiep_dong(cau)
    assert ra, "câu mẫu phải khớp ít nhất một họ"
    assert set(ra) <= ma_ho
    for ma in ra:
        assert ma not in cau and cau not in ma


def test_mau_cau_huan_lenh_khong_co_tieng_viet(ket_qua: dict) -> None:
    """Mẫu câu nguyên văn chỉ được lấy từ thoại vô tuyến TIẾNG ANH."""
    for ho in ket_qua["ho_huan_lenh"]:
        for mc in ho["mau_cau"]:
            assert _CO_DAU.search(mc["nguyen_van"]) is None, (
                f"{ho['ma']}: mẫu câu có dấu tiếng Việt"
            )


# ---------------------------------------------------------------------------
# 2. Cầu nối sang mã ATWI
# ---------------------------------------------------------------------------


def test_moi_ma_atwi_deu_ton_tai_that(ma_tac_vu_hop_le: set[str]) -> None:
    """Không được ánh xạ sang mã tác vụ không có trong atwi_task_index.json."""
    for ho, ma in MA_ATWI.items():
        if ma is not None:
            assert ma in ma_tac_vu_hop_le, f"{ho} -> {ma} không có trong bộ mã tác vụ"
    for ho, _t, ma, _r in HO_HIEP_DONG:
        if ma is not None:
            assert ma in ma_tac_vu_hop_le, f"{ho} -> {ma} không có trong bộ mã tác vụ"


def test_moi_ho_huan_lenh_deu_co_quyet_dinh_anh_xa() -> None:
    """Mỗi họ phải được quyết định rõ ràng: có mã, hoặc None (không ứng tác vụ).

    Thiếu khoá nghĩa là quên, mà quên thì `MA_ATWI.get()` lặng lẽ trả None và
    tác vụ biến mất khỏi thống kê — đúng kiểu hỏng mà không ai thấy.
    """
    thieu = [ma for ma, _t, _r in HO_HUAN_LENH if ma not in MA_ATWI]
    assert not thieu, f"các họ chưa quyết định ánh xạ ATWI: {thieu}"


def test_sau_tac_vu_engine_mu_deu_co_nguon_tu_thoai(ket_qua: dict) -> None:
    """Đây là lý do tồn tại của cả việc này.

    Sáu mã dưới đây `atwi_analyzer` không sinh ra được từ lệnh engine (engine
    không có tần số / thời tiết / quân sự / suy giảm / huấn lệnh lăn, và
    `CROSS_SECTOR_COORD` còn không có khoá trong `window_counts`). Sau khi trích
    thoại thật thì cả sáu phải có số liệu khác 0 ở ít nhất một loại vị trí.
    """
    can_co = {
        "HANDOFF_COORD", "CROSS_SECTOR_COORD", "WEATHER_DEVIATION",
        "MILITARY_COORD", "SYSTEM_DEGRADED", "AIRPORT_SURFACE_FEEDBACK",
    }
    thay: set[str] = set()
    for g in ket_qua["atwi_theo_vi_tri"]["theo_loai_vi_tri"].values():
        for ma, v in g["tac_vu"].items():
            if v["so_lan"] > 0:
                thay.add(ma)
    assert can_co <= thay, f"vẫn chưa có số liệu cho: {sorted(can_co - thay)}"


def test_co_moc_doi_phuong_phap(ket_qua: dict) -> None:
    """Nguồn này làm 6 mã từ 0 thành đo được -> số mới KHÔNG so với số cũ.

    Phiên làm Virtual ATC nhắc đúng chỗ này: báo cáo ATWI tháng 11/2026 công bố
    kèm ghi chú "con số là CẬN DƯỚI". Nếu không ghi mốc, lần sau có người đặt hai
    bảng cạnh nhau rồi kết luận tải tăng.
    """
    moc = ket_qua["atwi_theo_vi_tri"]["moc_doi_phuong_phap"]
    assert "KHÔNG so sánh trực tiếp" in moc["canh_bao"]
    assert moc["chua_dau_vao_analyzer"] is True, (
        "cờ này phải chuyển False NGAY khi atwi_analyzer bắt đầu đọc nguồn thoại,"
        " nếu không mốc đổi phương pháp sẽ lặng lẽ sai"
    )


def test_bao_cao_he_so_phong_dai_khi_mot_luot_tinh_nhieu_ma(ket_qua: dict) -> None:
    """Một lượt thoại khớp nhiều họ thì cộng vào TẤT CẢ mã — phải nói bằng số.

    Đo được 25,4 % lượt rơi vào ≥2 mã, hệ số phóng đại 1,39×. Không hẳn sai (đơn
    giá ATWI tính theo tác vụ chứ không theo lượt phát), nhưng tổng đơn giá của
    cặp hay gặp nhất `RUNWAY_SEQUENCE + WEATHER_DEVIATION` là 38 s cho một lượt
    phát dài chừng 6 s — người đọc phải biết để còn chia ra.

    Phiên Virtual ATC gặp đúng họ lỗi này ở phía engine: `[WX_AVOID] ... DIRECT`
    khớp cả WEATHER_DEVIATION lẫn VECTOR_OR_DIRECT nên tính hai lần, còn
    `[CB_AVOID] ... DIRECT` thì MẤT hẳn mã thời tiết.
    """
    m = ket_qua["atwi_theo_vi_tri"]["mot_luot_tinh_nhieu_ma"]
    assert m["he_so_phong_dai"] >= 1.0
    assert 0 < m["ty_le_tu_2_ma_tro_len"] < 100
    assert m["cap_ma_hay_di_cung"], "phải liệt kê cặp mã hay đi cùng nhau"
    # Bất biến: nhóm "0 mã" phải BAO HÀM số lượt chưa xếp được họ nào, vì ngoài
    # chúng còn những lượt xếp được họ nhưng họ ấy ánh xạ sang None (xã giao,
    # tiếp thu, xác nhận). Ngược lại là một trong hai phép đếm sai.
    assert (m["so_luot_theo_so_ma"]["0"]
            >= ket_qua["chua_phu"]["so_luot"]), (
        "số lượt không sinh mã ATWI nào phải ≥ số lượt chưa xếp được họ"
    )


def test_cross_sector_coord_chi_den_tu_hiep_dong(ket_qua: dict) -> None:
    """CROSS_SECTOR_COORD không có họ huấn lệnh tiếng Anh nào ánh xạ tới.

    Nên toàn bộ số liệu của nó phải đến từ phần hiệp đồng tiếng Việt. Nếu một
    ngày nó có số từ cột huấn lệnh, nghĩa là ai đó vừa thêm ánh xạ mà không sửa
    bài kiểm này — khi đó hãy đọc lại chứ đừng chỉ nới điều kiện.
    """
    assert "CROSS_SECTOR_COORD" not in set(MA_ATWI.values())
    for loai, g in ket_qua["atwi_theo_vi_tri"]["theo_loai_vi_tri"].items():
        v = g["tac_vu"].get("CROSS_SECTOR_COORD")
        if v:
            assert v["tu_huan_lenh_tieng_anh"] == 0, loai
            assert v["tu_hiep_dong_tieng_viet"] == v["so_lan"], loai


def test_suat_tren_mot_tau_bay_khop_voi_so_lan(ket_qua: dict) -> None:
    """`tren_1_tau_bay` phải đúng bằng so_lan / so_tau_bay — không làm tròn ẩu."""
    for loai, g in ket_qua["atwi_theo_vi_tri"]["theo_loai_vi_tri"].items():
        n = g["so_tau_bay"] or 1
        for ma, v in g["tac_vu"].items():
            assert v["so_lan"] == v["tu_huan_lenh_tieng_anh"] + v["tu_hiep_dong_tieng_viet"]
            assert v["tren_1_tau_bay"] == pytest.approx(
                round(v["so_lan"] / n, 3)
            ), f"{loai}/{ma}"


def test_ho_khong_co_ma_atwi_duoc_neu_ro(ket_qua: dict) -> None:
    """Ba họ lộ ra từ dữ liệu mà bộ mã ATWI chưa có — phải báo chứ không ép mã."""
    chua_co = set(ket_qua["hiep_dong"]["ho_chua_co_ma_atwi"])
    assert "HD_TRUC_PHU" in chua_co
    assert "HD_CO_QUAN" in chua_co


# ---------------------------------------------------------------------------
# 3. Chốt hai lỗi dương tính giả đã đo được
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "cau",
    [
        "HIỆP ĐỒNG VỚI ĐÀ NẴNG",
        "HOẠT ĐỘNG BAY TRONG KHU VỰC",
        "ĐỒNG Ý RỒI",
        "ĐÓNG CỬA ĐƯỜNG LĂN",
    ],
)
def test_dong_khong_bi_nham_la_may_dong(cau: str) -> None:
    """`bo_dau` đưa đ -> d; `\\bdong\\b` trần từng ăn 85/97 dòng thời tiết."""
    assert "HD_THOI_TIET" not in xep_ho_hiep_dong(cau)


def test_may_dong_that_thi_van_nhan_duoc() -> None:
    """Kiểm chiều ngược: chữa dương tính giả mà làm mất dương tính thật thì vô ích."""
    assert "HD_THOI_TIET" in xep_ho_hiep_dong("CÓ MÂY DÔNG PHÍA NAM SÂN")
    assert "HD_THOI_TIET" in xep_ho_hiep_dong("TẦM NHÌN GIẢM CÒN 800 MÉT")


def test_dai_chi_huy_khong_phai_tac_vu_mat_dat() -> None:
    """"Đài chỉ huy" là từ xưng hô chỉ chính đài TWR — từng ăn 77 dòng."""
    assert "HD_MAT_DAT" not in xep_ho_hiep_dong("ĐÀI CHỈ HUY NGHE TỐT")


def test_phuong_tien_khu_bay_that_thi_van_nhan_duoc() -> None:
    assert "HD_MAT_DAT" in xep_ho_hiep_dong("XE FOLLOW ME RA ĐÓN TÀU")
    assert "HD_MAT_DAT" in xep_ho_hiep_dong("TỔ BẢO TRÌ XIN VÀO KIỂM TRA ĐƯỜNG CHC")


def test_mi171_la_hoat_dong_bay_quan_su() -> None:
    """Trực thăng Mi-171 trong thoại thật — bản nháp đầu bỏ sót."""
    assert "HD_QUAN_SU" in xep_ho_hiep_dong("MI 171 BAY TỪ HƯỚNG BẮC VÀO")


def test_khung_ban_bao_cao_bi_loai_khoi_mau_so() -> None:
    """Khung văn bản của bản báo cáo không phải lượt thoại."""
    assert la_khung_bao_cao("CỘNG HOÀ XÃ HỘI CHỦ NGHĨA VIỆT NAM")
    assert la_khung_bao_cao("TRÍCH LỤC GHI ÂM NGÀY 12 THÁNG 5")
    assert not la_khung_bao_cao("XE FOLLOW ME RA ĐÓN TÀU")


# ---------------------------------------------------------------------------
# 4. Hai hàm thống kê chạy được trên dữ liệu rỗng / tối giản
# ---------------------------------------------------------------------------


def test_thong_ke_hiep_dong_tren_tap_rong() -> None:
    hd = thong_ke_hiep_dong([])
    assert hd["so_dong_tieng_viet"] == 0
    assert hd["theo_vi_tri_kiem_soat"] == {}
    assert all(h["so_lan"] == 0 for h in hd["ho"])


def test_bang_atwi_khong_chia_cho_khong() -> None:
    """Loại vị trí không có tàu bay nào thì không được vỡ vì chia 0."""
    giu = [
        {
            "nguoi_noi": "TWR", "vai_tro": "kiem_soat", "loai": "huan_lenh",
            "noi_dung": "CLEARED TO LAND RUNWAY 25", "nguon": "x.docx",
        }
    ]
    bang = bang_atwi_theo_vi_tri(giu, thong_ke_hiep_dong([]))
    g = bang["theo_loai_vi_tri"]["TWR"]
    assert g["so_tau_bay"] == 0
    assert g["tac_vu"]["RUNWAY_SEQUENCE"]["so_lan"] == 1


def test_chu_dao_uu_tien_vi_tri_cu_the_hon_nhan_chung() -> None:
    """Tệp có cả "KSV" lẫn "TWR" thì vị trí chủ đạo phải là TWR.

    Nếu lấy theo số lượt đông nhất một cách máy móc thì nhãn chung "ATC" thắng
    (vì bản chép hay ghi "KSV" nhiều hơn), và cả tệp bị dồn vào
    KHONG_RO_VI_TRI — từng làm CROSS_SECTOR_COORD của ACC tụt về 1.
    """
    from tools.trich_huan_lenh_thuc_te import vi_tri_chu_dao, vi_tri_cua_luot

    def luot(nguoi_noi: str) -> dict:
        return {
            "nguoi_noi": nguoi_noi, "vai_tro": "kiem_soat",
            "loai": "huan_lenh", "noi_dung": "X", "nguon": "a.docx",
        }

    ban_ghi = [luot("ATC")] * 9 + [luot("TWR")]
    chu_dao = vi_tri_chu_dao(ban_ghi)
    assert chu_dao["a.docx"] == "TWR"
    assert vi_tri_cua_luot(luot("ATC"), chu_dao) == "TWR"
    # vị trí đã ghi rõ thì không bị phép phân giải đụng vào
    assert vi_tri_cua_luot(luot("GCU"), chu_dao) == "GCU"


def test_chu_dao_giu_nhan_chung_khi_tep_khong_co_vi_tri_cu_the() -> None:
    """Không bịa: tệp không hề có vị trí cụ thể thì vẫn phải là nhãn chung."""
    from tools.trich_huan_lenh_thuc_te import vi_tri_chu_dao, vi_tri_cua_luot

    b = {
        "nguoi_noi": "ATC", "vai_tro": "kiem_soat",
        "loai": "huan_lenh", "noi_dung": "X", "nguon": "b.docx",
    }
    chu_dao = vi_tri_chu_dao([b])
    assert chu_dao["b.docx"] == "ATC"
    assert LOAI_VI_TRI[vi_tri_cua_luot(b, chu_dao)] == "KHONG_RO_VI_TRI"


def test_loai_vi_tri_phu_het_cac_ma_vi_tri() -> None:
    """Mọi mã vị trí mà bộ phân loại người nói sinh ra đều phải quy được loại."""
    from tools.trich_huan_lenh_thuc_te import VI_TRI_KIEM_SOAT

    thieu = sorted(set(VI_TRI_KIEM_SOAT.values()) - set(LOAI_VI_TRI))
    assert not thieu, f"mã vị trí chưa có trong LOAI_VI_TRI: {thieu}"
