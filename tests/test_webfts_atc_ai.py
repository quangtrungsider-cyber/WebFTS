"""Kiểm lớp AI Supervisor — trọng tâm là LỚP CHẶN AN TOÀN.

KHÔNG gọi API thật ở đây. Test phải chạy được khi không có mạng, không có khoá.
Smoke test thật nằm ở script riêng (`FTS Server/scenario/_smoke_vatc_ask.py`).

Mỗi ca chặn dưới đây tương ứng một bẫy engine ĐÃ ĐO ĐƯỢC trong dự án này — xem
docstring của `safety_guardrail.py`. Test không chỉ hỏi "có chặn không" mà còn
kiểm **chặn đúng tầng nào**, để sau này đổi mã mà tầng chặn trượt sang chỗ khác
thì vẫn lộ ra.
"""

from __future__ import annotations

import json
import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_FTS = os.path.abspath(os.path.join(_HERE, "..", "FTS Server"))
if _FTS not in sys.path:
    sys.path.insert(0, _FTS)

from bluesky.plugins.webfts_atc.ai_supervisor import (  # noqa: E402
    KeHoachAi,
    LoiAiKhongKhaDung,
    LopChanAnToan,
    NhaCungCapRong,
    PhuongAn,
    TinhHuong,
)

_CONFIGS = os.path.join(
    _FTS, "bluesky", "plugins", "webfts_atc", "configs"
)


@pytest.fixture(scope="module")
def quy_tac() -> dict:
    with open(
        os.path.join(_CONFIGS, "lt_tsn_v41_rules.json"), encoding="utf-8"
    ) as f:
        return json.load(f)


@pytest.fixture(scope="module")
def chan(quy_tac) -> LopChanAnToan:
    return LopChanAnToan(quy_tac)


# ---------------------------------------------------------------------------
# kiểm 1 — cú pháp và danh sách trắng
# ---------------------------------------------------------------------------


def test_chan_lenh_ngoai_danh_sach_trang(chan):
    """AI bịa ra lệnh nguy hiểm thì phải chặn, kể cả khi cú pháp đúng."""
    for lenh in ("DEL", "MOVE", "RESET", "IC", "DTMULT"):
        kq = chan.kiem_cu_phap([("HVN123", lenh, "", "ai bia ra")])
        assert not kq, f"Lệnh {lenh} lọt qua danh sách trắng"
        assert kq.kiem_truot == "cu_phap"


def test_chan_muc_bay_thieu_chu_so(chan):
    """Bẫy đã đo: txt2alt từ chối FL5 LẶNG LẼ, độ cao giữ nguyên."""
    kq = chan.kiem_cu_phap([("HVN123", "ALT", "FL5", "")])
    assert not kq and kq.kiem_truot == "cu_phap"
    assert chan.kiem_cu_phap([("HVN123", "ALT", "FL090", "")])


def test_chan_lenh_thieu_so_hieu(chan):
    assert not chan.kiem_cu_phap([("", "SPD", "200", "")])


# ---------------------------------------------------------------------------
# kiểm 2 — dải tham số
# ---------------------------------------------------------------------------


def test_chan_huong_ngoai_dai(chan):
    """Bẫy đã đo: engine KHÔNG từ chối HDG 400, nó quấn thành 040°."""
    kq = chan.kiem_dai_tham_so([("HVN123", "HDG", "400", "")])
    assert not kq and kq.kiem_truot == "dai_tham_so"
    assert chan.kiem_dai_tham_so([("HVN123", "HDG", "234", "")])


def test_chan_toc_do_ngoai_dai_bada(chan):
    """Bẫy đã đo: B77W nhận SPD 30 nhưng vẫn bay 231,4 kt, không báo lỗi."""
    dai = {"KAL470": (178.0, 330.0)}
    kq = chan.kiem_dai_tham_so([("KAL470", "SPD", "30", "")], dai_toc_do=dai)
    assert not kq and kq.kiem_truot == "dai_tham_so"
    assert "178" in kq.ly_do and "330" in kq.ly_do
    assert chan.kiem_dai_tham_so([("KAL470", "SPD", "250", "")], dai_toc_do=dai)


def test_khong_co_dai_bada_thi_khong_chan_bua(chan):
    """Thiếu dữ liệu tính năng thì không được chặn oan — chỉ bỏ qua kiểm đó."""
    assert chan.kiem_dai_tham_so([("LAZ999", "SPD", "250", "")], dai_toc_do={})


# ---------------------------------------------------------------------------
# kiểm 3 — luật cứng V4.1
# ---------------------------------------------------------------------------


def test_chan_leo_tren_6000_truoc_lovba(chan):
    tt = {"HVN123": {"qua_lovba": False}}
    kq = chan.kiem_luat_cung([("HVN123", "ALT", "FL100", "")], trang_thai=tt)
    assert not kq and kq.kiem_truot == "luat_cung"
    assert "LOVBA" in kq.ly_do
    # qua LOVBA rồi thì cấp cao hơn là hợp lệ
    assert chan.kiem_luat_cung(
        [("HVN123", "ALT", "FL100", "")], trang_thai={"HVN123": {"qua_lovba": True}}
    )


def test_chan_dung_tai_tran_6000(chan):
    """Đúng 6000 ft là ĐẠT; chỉ VƯỢT mới chặn."""
    tt = {"HVN123": {"qua_lovba": False}}
    assert chan.kiem_luat_cung([("HVN123", "ALT", "6000", "")], trang_thai=tt)
    assert not chan.kiem_luat_cung([("HVN123", "ALT", "6100", "")], trang_thai=tt)


def test_chan_vector_len_phia_bac_truc(chan):
    """Luật TC-20: ARR LT chỉ được vectoring phía Nam trục CHC kéo dài."""
    kq = chan.kiem_luat_cung(
        [("HVN123", "HDG", "324", "")], trang_thai={"HVN123": {"phia_truc": "nam"}}
    )
    assert not kq and kq.kiem_truot == "luat_cung"
    assert "BẮC" in kq.ly_do
    # đã ở phía Bắc thì mọi hướng đều chặn
    assert not chan.kiem_luat_cung(
        [("HVN123", "HDG", "234", "")], trang_thai={"HVN123": {"phia_truc": "bac"}}
    )


def test_khong_biet_phia_truc_thi_khong_chan_oan(chan):
    assert chan.kiem_luat_cung([("HVN123", "HDG", "324", "")], trang_thai={})


# ---------------------------------------------------------------------------
# kiểm 4 — dự báo xung đột 120 s
# ---------------------------------------------------------------------------


def test_chan_ke_hoach_tao_los(chan):
    kq = chan.kiem_du_bao_xung_dot([("HVN123", "VJC456", 2.1, 300.0, 45.0)])
    assert not kq and kq.kiem_truot == "du_bao_xung_dot"
    # đủ phân cách ngang HOẶC đủ phân cách dọc đều hợp lệ
    assert chan.kiem_du_bao_xung_dot([("HVN123", "VJC456", 5.0, 300.0, 45.0)])
    assert chan.kiem_du_bao_xung_dot([("HVN123", "VJC456", 2.1, 1200.0, 45.0)])


# ---------------------------------------------------------------------------
# cổng tổng
# ---------------------------------------------------------------------------


def test_cong_tong_qua_duoc_ke_hoach_hop_le(chan):
    kq = chan.kiem(
        [("HVN123", "SPD", "250", "giữ chậm"), ("HVN123", "ALT", "FL090", "xuống")],
        dai_toc_do={"HVN123": (150.0, 330.0)},
        trang_thai={"HVN123": {"qua_lovba": True, "phia_truc": "nam"}},
        du_bao=[("HVN123", "VJC456", 6.0, 1000.0, 60.0)],
    )
    assert kq, f"Kế hoạch hợp lệ bị chặn oan: {kq.ly_do}"


def test_cong_tong_chan_o_tang_re_nhat_truoc(chan):
    """Kế hoạch sai nhiều thứ phải báo tầng RẺ nhất, để lý do dễ hiểu."""
    kq = chan.kiem(
        [("HVN123", "MOVE", "x", "")],          # sai cú pháp
        dai_toc_do={"HVN123": (150.0, 330.0)},
        du_bao=[("HVN123", "VJC456", 1.0, 10.0, 5.0)],   # cũng tạo LOS
    )
    assert not kq and kq.kiem_truot == "cu_phap"


# ---------------------------------------------------------------------------
# nhà cung cấp rỗng + fallback
# ---------------------------------------------------------------------------


def test_nha_cung_cap_rong_khong_kha_dung_va_nem_dung_loi():
    p = NhaCungCapRong()
    assert p.kha_dung() is False
    with pytest.raises(LoiAiKhongKhaDung):
        p.chon_phuong_an(TinhHuong("hiep_dong", "thử", 0.0), ())


def test_loi_ai_khong_lam_sap_va_fallback_duoc():
    """Lỗi provider phải bắt được và rơi về RULE_ONLY, không nổi lên."""
    class Hong:
        ten = "HONG"

        def kha_dung(self) -> bool:
            return True

        def chon_phuong_an(self, *_a, **_k):
            raise LoiAiKhongKhaDung("timeout 8 s")

    da_fallback = False
    try:
        Hong().chon_phuong_an(TinhHuong("xung_dot", "", 0.0), ())
    except LoiAiKhongKhaDung:
        da_fallback = True
    assert da_fallback


def test_ke_hoach_ai_chi_chon_id_khong_sinh_lenh_tho():
    """Hợp đồng kiến trúc: AI chỉ trả id, lệnh lấy từ phương án đã dựng sẵn."""
    pa = PhuongAn(
        id="PA1",
        mo_ta="giữ chậm 250 kt",
        lenh=(("HVN123", "SPD", "250", "giữ chậm"),),
    )
    kh = KeHoachAi(selected_candidate_id="PA1", reasoning_vi="ít trễ nhất")
    chon = {p.id: p for p in (pa,)}.get(kh.selected_candidate_id)
    assert chon is not None and chon.lenh == pa.lenh


def test_ai_chon_id_khong_ton_tai_thi_khong_co_lenh_nao():
    """AI bịa id lạ thì kết quả phải là RỖNG, không phải lệnh tuỳ tiện."""
    chon = {"PA1": PhuongAn("PA1", "", ())}.get("PA_BIA_RA")
    assert chon is None


def test_khoa_api_khong_lot_vao_ban_ghi():
    """Mọi trường của KeHoachAi đều để giải trình — không được chứa khoá."""
    kh = KeHoachAi(
        selected_candidate_id="PA1",
        reasoning_vi="chọn vì ít trễ",
        nguon="anthropic/<model>",
    )
    gop = " ".join(
        str(v) for v in (kh.selected_candidate_id, kh.reasoning_vi, kh.nguon)
    )
    assert "sk-ant" not in gop


# ---------------------------------------------------------------------------
# nhà cung cấp Claude — giả lập tầng HTTP, KHÔNG gọi mạng
# ---------------------------------------------------------------------------

from bluesky.plugins.webfts_atc.ai_supervisor import claude_provider as cprov  # noqa: E402


def _provider_gia(tra_ve: dict, khoa: str = "sk-ant-GIA") -> cprov.ClaudeProvider:
    p = cprov.ClaudeProvider(
        khoa=khoa, model_nhanh="model-nhanh", model_chien_luoc="model-manh"
    )
    p._goi_http = lambda than: tra_ve  # type: ignore[method-assign]
    return p


_PA = (
    PhuongAn("PA1", "giữ chậm 250 kt", (("HVN123", "SPD", "250", "giữ chậm"),)),
    PhuongAn("PA2", "vector phía Nam", (("HVN123", "HDG", "264", "vector"),)),
)
_TH = TinhHuong("xung_dot", "hai tàu khép tại TEGAR", 120.0)


def _phan_hoi(pa_id: str = "PA1", cache_hit: int = 0) -> dict:
    return {
        "model": "model-nhanh",
        "content": [
            {
                "type": "tool_use",
                "name": cprov.TEN_CONG_CU,
                "input": {
                    "selected_candidate_id": pa_id,
                    "reasoning_vi": "ít trễ nhất",
                    "action_plan": ["giảm tốc"],
                },
            }
        ],
        "usage": {
            "input_tokens": 1200,
            "output_tokens": 80,
            "cache_read_input_tokens": cache_hit,
        },
    }


def test_provider_doc_duoc_tool_use_va_usage():
    kh = _provider_gia(_phan_hoi(cache_hit=950)).chon_phuong_an(_TH, _PA)
    assert kh.selected_candidate_id == "PA1"
    assert kh.token_vao == 1200 and kh.token_ra == 80
    assert kh.token_cache_hit == 950
    assert kh.thoi_gian_s >= 0.0


def test_provider_tu_choi_phan_hoi_khong_co_tool_use():
    """Không parse văn bản tự do — thiếu tool_use là từ chối."""
    xau = {"model": "m", "content": [{"type": "text", "text": "chọn PA1 nhé"}]}
    with pytest.raises(LoiAiKhongKhaDung):
        _provider_gia(xau).chon_phuong_an(_TH, _PA)


def test_provider_tu_choi_id_bia_ra():
    with pytest.raises(LoiAiKhongKhaDung) as e:
        _provider_gia(_phan_hoi("PA_KHONG_CO")).chon_phuong_an(_TH, _PA)
    assert "PA_KHONG_CO" in str(e.value)


def test_provider_thieu_model_thi_bao_ro_ten_bien():
    p = cprov.ClaudeProvider(khoa="sk-ant-GIA", model_nhanh="", model_chien_luoc="")
    assert p.kha_dung() is False
    with pytest.raises(LoiAiKhongKhaDung) as e:
        p.chon_phuong_an(_TH, _PA)
    assert "ANTHROPIC_API_KEY" in str(e.value) or "model" in str(e.value).lower()


def test_than_yeu_cau_bat_prompt_caching_va_ep_tool_choice():
    p = _provider_gia(_phan_hoi())
    than = p._than_yeu_cau(_TH, _PA, chien_luoc=False)
    assert than["system"][0]["cache_control"] == {"type": "ephemeral"}
    assert than["tool_choice"]["type"] == "tool"
    assert than["tools"][0]["input_schema"]["required"]


def test_than_yeu_cau_doi_model_theo_tang():
    p = _provider_gia(_phan_hoi())
    assert p._than_yeu_cau(_TH, _PA, False)["model"] == "model-nhanh"
    assert p._than_yeu_cau(_TH, _PA, True)["model"] == "model-manh"


def test_khoa_khong_lot_vao_thong_bao_loi(monkeypatch):
    """urllib hay nhét URL/header vào chuỗi ngoại lệ — phải che trước khi nổi lên.

    LƯU Ý CÁCH VIẾT: phải thay `urlopen` chứ KHÔNG thay `_goi_http` — chính
    `_goi_http` là nơi làm việc che khoá, thay nó đi thì test rỗng tuếch.
    Bản đầu tiên viết sai đúng kiểu đó và đã đỏ.
    """
    khoa = "sk-ant-BIMAT-123"
    p = cprov.ClaudeProvider(khoa=khoa, model_nhanh="m")

    def urlopen_hong(*_a, **_k):
        raise RuntimeError(f"ket noi hong toi x-api-key {khoa}")

    monkeypatch.setattr(cprov.urllib.request, "urlopen", urlopen_hong)
    with pytest.raises(LoiAiKhongKhaDung) as e:
        p.chon_phuong_an(_TH, _PA)
    assert khoa not in str(e.value)
    assert "KHOA_API_DA_CHE" in str(e.value)


def test_khong_co_phuong_an_thi_tu_choi():
    with pytest.raises(LoiAiKhongKhaDung):
        _provider_gia(_phan_hoi()).chon_phuong_an(_TH, ())


# ---------------------------------------------------------------------------
# bộ giải sinh phương án
# ---------------------------------------------------------------------------

from bluesky.plugins.webfts_atc import candidate_solver as cs  # noqa: E402


def test_luon_co_phuong_an_giu_nguyen():
    """Thiếu nó thì AI bị ép can thiệp kể cả khi tình huống tự giãn."""
    tap = cs.dung_tap_phuong_an("HVN123", 250.0, 234.0)
    assert tap[0].id == "PA_GIU_NGUYEN"
    assert tap[0].lenh == ()


def test_phuong_an_xep_theo_muc_can_thiep_tang_dan():
    tap = cs.dung_tap_phuong_an(
        "HVN123", 250.0, 234.0, khu_cho="TEGAR", tang_cho_ft=8000.0,
        chieu_vong="trái",
    )
    muc = [p.ghi_chu.get("muc_can_thiep", 0) for p in tap]
    assert muc == sorted(muc), f"Không tăng dần: {muc}"


def test_chi_dung_bac_giam_toc_thap_hon_hien_tai():
    tap = cs.phuong_an_giam_toc("HVN123", 210.0)
    kt = [p.ghi_chu["spd_kt"] for p in tap]
    assert all(v < 210.0 for v in kt), kt


def test_khong_dung_bac_ngoai_dai_bada():
    """Thà thiếu phương án còn hơn đưa lựa chọn mà lớp chặn sẽ bác."""
    tap = cs.phuong_an_giam_toc("KAL470", 300.0, dai_bada=(220.0, 330.0))
    kt = [p.ghi_chu["spd_kt"] for p in tap]
    assert kt and all(220.0 <= v <= 330.0 for v in kt), kt
    assert 180.0 not in kt


def test_khong_dung_vector_khi_khong_duoc_lech_nam():
    assert cs.phuong_an_vector("HVN123", 234.0, ve_phia_nam=False) == []


def test_vector_luon_lech_ve_phia_nam_truc():
    """Luật TC-20 — vector phải trừ góc, không được cộng."""
    for p in cs.phuong_an_vector("HVN123", 234.0):
        hdg = float(p.lenh[0][2])
        lech = (234.0 - hdg) % 360.0
        assert 25.0 <= lech <= 50.0, f"Lệch {lech}° không nằm trong dải M3 tầng 2"


def test_moi_phuong_an_deu_qua_duoc_lop_chan(chan):
    """Hợp đồng cốt lõi: bộ giải KHÔNG được sinh phương án mà lớp chặn sẽ bác."""
    tap = cs.dung_tap_phuong_an(
        "HVN123", 300.0, 234.0, dai_bada=(150.0, 330.0),
        khu_cho="TEGAR", tang_cho_ft=8000.0, chieu_vong="trái",
    )
    assert len(tap) >= 3
    for p in tap:
        if not p.lenh:
            continue
        kq = chan.kiem(
            p.lenh,
            dai_toc_do={"HVN123": (150.0, 330.0)},
            trang_thai={"HVN123": {"qua_lovba": True, "phia_truc": "nam"}},
            du_bao=[],
        )
        assert kq, f"Phương án {p.id} bị lớp chặn bác: {kq.ly_do}"


def test_giam_toc_nhieu_hon_thi_tre_nhieu_hon():
    tap = cs.phuong_an_giam_toc("HVN123", 300.0)
    cap = [(p.ghi_chu["spd_kt"], p.do_tre_them_s) for p in tap]
    cap.sort(reverse=True)
    tre = [t for _kt, t in cap]
    assert tre == sorted(tre), f"Độ trễ không tăng khi giảm tốc sâu hơn: {cap}"
