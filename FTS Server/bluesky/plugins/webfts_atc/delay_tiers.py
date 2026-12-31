"""M3 — Ba tầng điều hành theo độ trễ của KSVKL ảo.

Đầu vào duy nhất là ``trễ = STA − ETA_free`` do :mod:`aman_sequencer` tính::

      10 s < trễ ≤  90 s   tầng 1  `SPD` trong dải biên dạng tốc độ V4.1
      90 s < trễ ≤ 240 s   tầng 2  bám mạch IAF→IF + vectoring tinh chỉnh ngắn
                                   30–45° CHỈ về phía Nam, nhập lại bằng
                                   `DIRECT` với góc cắt ≤ 30°
           trễ > 240 s     tầng 3  Holding Stack đa tầng (xem `holding_stack`)

Ba tầng là **thang liên tục**, không phải ba nhánh rời: tàu bay đi lên tầng 2 chỉ
sau khi `SPD` đã ở sàn dải (vì trễ phải vượt 90 s mới tới đó), và đi lên tầng 3
chỉ khi vector cũng không đủ. Khi trễ tụt lại, tầng 2 tự `DIRECT` nhập lại mạch
và tầng 1 trả tốc độ về trần.

Mô-đun **không phát lệnh trực tiếp**: mọi thứ qua `AppController.phat`/`dat_*`.
"""

from __future__ import annotations

import math
from typing import Any

from . import traffic_view as tv
from .airport_model import cu_ly_nm, phuong_vi_deg
from .control_params import (
    DEM_BAM_DUOI_NM,
    DUNG_SAI_NHAP_LAI_S,
    GOC_CAT_TOI_DA_DEG,
    GS_CHOT_DANH_DINH_KT,
    GS_TOI_THIEU_KT,
    KHONG_VECTOR_TRONG_NM,
    SPD_BASE_KT,
    SPD_CHOT_KT,
    SPD_DUOI_FL100_KT,
    SPD_ROI_KHU_CHO_KT,
    TAM_KHONG_CHE_KHU_CHO_NM,
    THIEU_PHAI_CHO_NM,
    TRA_QUYEN_TOC_DO_NM,
    TRE_TANG1_S,
    TRE_TANG2_S,
    TRE_TANG3_S,
    TRE_TANG4_S,
    VAO_CHO_TRONG_NM,
    VECTOR_GOC_MAX_DEG,
    VECTOR_GOC_MIN_DEG,
    VECTOR_NGOAI_IAF_NM,
    VECTOR_TOI_DA_S,
)
from .holding_pattern import BAN_KINH_QUA_FIX_NM, PHA_VAO
from .orbit import TON_CUNG_NHANH_VAO_CHO
from .reroute_solver import loai_vung_chan, nhan_cua


def _ke(x: float, a: float, b: float) -> float:
    return 0.0 if b <= a else max(0.0, min(1.0, (x - a) / (b - a)))


class TangDieuHanh:
    """Ba tầng điều hành theo độ trễ. Dựng với tham chiếu ngược tới bộ điều hành."""

    def __init__(self, ctl: Any) -> None:
        self.ctl = ctl
        #: Bàn giao MỘT TICK từ `_tranh_sua` sang `chay`: tên lộ điểm đích mà
        #: tầng 2 vừa bó tay vì nó nằm TRONG ổ mây. `chay` nhặt ngay sau khi
        #: gọi `_tranh_sua` rồi leo thang sang CT2/CT3. Xoá ở đầu `_tranh_sua`
        #: mỗi lượt nên không đời nào đọc phải tên của tick trước.
        self._leo_thang_cua: dict[str, str] = {}
        #: Quyết định CT2/CT3 gần nhất ĐÃ BÁO cho mỗi chuyến, để không ghi lại
        #: cùng một quyết định ở mọi tick. Xem :meth:`_ap_dung_cua_may`.
        self._cua_may_da_bao: dict[str, tuple[str, str, str]] = {}
        #: Sau khi cắt lộ điểm kẹt: tên lộ điểm phải `DIRECT` tới, giữ cho đến
        #: khi engine thật sự nhắm vào nó. Xem :meth:`_direct_sau_khi_cat`.
        self._cat_cho_direct: dict[str, str] = {}

    def dai_toc_do(self, tb: tv.TauBay, d_thr: float) -> tuple[float, float]:
        """(trần, sàn) tốc độ theo biên dạng V4.1 tại vị trí hiện tại.

        Trên FL100 hồ sơ V4.1 KHÔNG công bố giới hạn nào; ở đây vẫn áp trần
        250 kt của dải dưới FL100 — áp sớm một giới hạn đã công bố thì luôn tuân
        thủ, còn bịa một trị số cao hơn thì không có căn cứ.
        """
        ctl = self.ctl
        d_fap = ctl.cu_ly_chot_nm()
        d_if = d_fap + ctl.d_giua_nm
        if d_thr <= TRA_QUYEN_TOC_DO_NM:
            return SPD_CHOT_KT, SPD_CHOT_KT
        if d_thr <= d_fap:
            return SPD_BASE_KT, SPD_CHOT_KT
        if d_thr <= d_if:
            return SPD_ROI_KHU_CHO_KT, SPD_BASE_KT
        tran = SPD_DUOI_FL100_KT
        v = self._khong_che_khu_cho(tb)
        if v:
            tran = min(tran, v)
        return tran, SPD_ROI_KHU_CHO_KT

    def _khong_che_khu_cho(self, tb: tv.TauBay) -> float | None:
        """Khống chế tốc độ của cửa vào TMC (Bảng 38), nếu đang trong tầm."""
        ctl = self.ctl
        if ctl.atc.model is None:
            return None
        c = ctl.cho.trang_thai(tb.callsign)
        diem = c.diem if c is not None else None
        if diem is None:
            khu = ctl.cho.chon_diem(tb, ctl.atc.trang_thai_fua)
            if khu is None or khu.lat is None:
                return None
            if cu_ly_nm(tb.lat, tb.lon, khu.lat, khu.lon) > TAM_KHONG_CHE_KHU_CHO_NM:
                return None
            v = getattr(khu, "toc_do_toi_da_kt_ias", None)
            return float(v) if v else None
        h = ctl.atc.model.khu_cho(diem)
        v = getattr(h, "toc_do_toi_da_kt_ias", None) if h else None
        return float(v) if v else None

    # ------------------------------------------------------------------

    def chay(
        self,
        t_sim: float,
        arr: dict[str, tv.TauBay],
        truc: tv.TrucCHC,
        ten_if: str,
        da_xu_ly: set[str],
    ) -> None:
        ctl = self.ctl
        thieu = self._thieu_phan_cach(arr, truc)
        for cs, tb in arr.items():
            if cs in da_xu_ly:
                continue
            tre = ctl.aman.tre_s(cs)
            d_thr = truc.cu_ly_toi_nguong_nm(tb.lat, tb.lon)
            # Truyền sổ vùng ở ĐÂY — chỗ cửa vào thật sự được GÁN. Cố ý KHÔNG
            # truyền ở `_khong_che_khu_cho` (dòng ~101): chỗ đó chỉ tra trần tốc
            # độ của cửa, lọc theo vùng ở đó sẽ đổi dải tốc độ vì một lý do
            # chẳng liên quan gì tới tốc độ.
            khu = ctl.cho.chon_diem(
                tb, ctl.atc.trang_thai_fua, truc,
                so=getattr(ctl, "vung_nguy_hiem", None),
            )
            # CT2/CT3 — mây phủ cửa vào. Xét SAU `chon_diem` có chủ ý: hàm đó
            # đã áp bảng `thay_the_fua` cho vùng quân sự (tầng 1). Đảo thứ tự
            # thì một cửa vừa đổi vì mây có thể bị đổi tiếp vì quân sự, và
            # không ai lần ra cửa cuối cùng đến từ đâu.
            # `.diem` CHỨ KHÔNG PHẢI `.ten`. `KhuCho` là dataclass đông cứng và
            # trường tên của nó là `diem` — không hề có `ten`. Bản trước viết
            # `getattr(khu, "ten", "")`, nên biểu thức này LUÔN trả "" và
            # `_ap_dung_cua_may` thoát ngay ở phép kiểm `not ten_hoi`: nhánh
            # CT2/CT3 CHÍNH chưa từng chạy một lần nào.
            #
            # Lỗi sống sót lâu vì hai lẽ, cả hai đều đáng nhớ:
            #
            # 1. GIÁ TRỊ MẶC ĐỊNH CỦA `getattr` NUỐT LỖI. Viết `khu.ten` thì
            #    `AttributeError` nổ ngay lần chạy đầu; thêm `, ""` vào là biến
            #    một lỗi ồn ào thành một nhánh chết lặng lẽ.
            # 2. Nhánh LEO THANG (thêm 30/12/2026) truyền thẳng TÊN lộ điểm nên
            #    vẫn chạy, và nó sinh đủ `GATE_REROUTE` để
            #    `test_co_doi_cua_hoac_giu_cho_vi_may` xanh. Bài kiểm xanh nhờ
            #    đường vòng, che mất đường chính đang hỏng.
            #
            # Dấu hiệu lần ra: 6/6 ghi chú `cua_may` trong vết đều mang
            # `da_biet_bi_phu: true` — cờ đó CHỈ nhánh leo thang mới đặt. Không
            # một quyết định nào đến từ đường chính.
            khu, ep_vong_cho = self._ap_dung_cua_may(
                t_sim, cs, khu, getattr(khu, "diem", ""), tb=tb, truc=truc
            )
            if ctl.orbit.dang_vong(cs):
                # Đang bay vòng: chỉ đẩy sang bước kế, KHÔNG để tầng nào khác
                # chen lệnh vào giữa vòng. Một `SPD` hay `DIRECT` chen ngang sẽ
                # làm vòng méo mà vẫn tính là đang vòng.
                if ctl.orbit.tiep(t_sim, cs, tb, ten_if):
                    da_xu_ly.add(cs)
                    continue
            # TRÁNH VÙNG QUÂN SỰ / Ổ MÂY — ĐẶT TRƯỚC MỌI TẦNG TRỄ.
            #
            # Vì sao không phải là "tầng 2,5": ba tầng M3 là thang hấp thụ TRỄ,
            # còn vùng cấm là RÀNG BUỘC. Tàu bay đang bay vào vùng hoạt động thì
            # phải vòng bất kể nó sớm hay muộn — xếp việc này vào thang trễ sẽ
            # thành ra chiếc đúng giờ (trễ ≤ 90 s, rơi xuống tầng 1) cứ thế bay
            # xuyên qua vùng, vì tầng 1 chỉ chỉnh `SPD`.
            #
            # Đặt SAU nhánh Orbit ở trên: vòng Orbit đã tự kiểm sổ vùng
            # (`orbit._vong_sach_vung`) nên không cần chen vào giữa vòng.
            if self._tranh_sua(t_sim, cs, tb, truc, ten_if, da_xu_ly):
                continue
            # LEO THANG CT2/CT3 — `_tranh_sua` vừa bó tay vì chính LỘ ĐIỂM ĐÍCH
            # nằm trong ổ mây. Vector vòng tránh không gỡ được ca này (mọi đỉnh
            # đều hỏng ở chặng cuối), nhưng BỎ QUA cũng sai: đích không dùng
            # được thì phải đổi cửa vào hoặc giữ chờ. Trước 30/12/2026 ca này
            # rơi qua kẽ vì CT2/CT3 chỉ được hỏi về cửa vào đang nhắm ở trên.
            _leo = self._leo_thang_cua.pop(cs, "")
            if _leo:
                # `da_biet_bi_phu=True`: `_tranh_sua` vừa ĐO được lộ điểm này
                # nằm trong vùng. Để `cua_may` tra lại theo TÊN thì lộ điểm
                # riêng của kịch bản (không có trong kho) sẽ đọc thành "đang
                # thoáng" — xem docstring `weather_gate.xet`.
                khu, _ep = self._ap_dung_cua_may(
                    t_sim, cs, khu, _leo, da_biet_bi_phu=True, tb=tb, truc=truc
                )
                ep_vong_cho = ep_vong_cho or _ep
            # Mọi đại lượng phụ thuộc `khu` tính SAU hai chỗ trên — `khu` còn đổi
            # được tới tận đây. Tính trước thì lần đổi cửa của nhánh leo thang
            # không vào được `gan_khu_cho`/`phai_cho`, tức đổi cửa trên nhật ký
            # mà thang tầng vẫn chạy theo cửa cũ.
            d_iaf = (
                truc.cu_ly_toi_nguong_nm(khu.lat, khu.lon)
                if khu is not None and khu.lat is not None
                else d_thr
            )
            trong_vector = (
                KHONG_VECTOR_TRONG_NM < d_thr <= d_iaf + VECTOR_NGOAI_IAF_NM
            )
            gan_khu_cho = (
                khu is not None
                and khu.lat is not None
                and cu_ly_nm(tb.lat, tb.lon, khu.lat, khu.lon) <= VAO_CHO_TRONG_NM
            )
            # Hai lý do phải vào vòng chờ: độ trễ vượt tầng 3, hoặc thiếu phân
            # cách nối đuôi nhiều quá để `SPD` kịp mở ra trước IF.
            #
            # ĐIỀU KIỆN CẦN: không còn bị M1 khoá độ cao. Vào khu chờ nghĩa là
            # **hạ xuống tầng chờ**, mà chiếc đang bị khoá thì bên dưới nó còn
            # chiếc khác trong vòng 6 NM — hạ xuống là cắt qua mực của chiếc đó.
            # Đã đo: một chuyến ở 16000 ft nhận tầng chờ 8000 ft trong khi chiếc
            # ở 15000 ft chỉ cách 0,8 NM; phân cách đứng tụt từ 1000 ft xuống
            # 759 ft. Chiếc bị khoá phải chờ M1 giải toả (chiếc dưới hạ đi trước)
            # rồi mới tới lượt — đúng trình tự "hạ độ cao theo đàn".
            thieu_nm = thieu.get(cs, 0.0)
            # `ep_vong_cho` (CT3) bỏ qua bậc trễ: mây phủ cửa vào thì giữ
            # chờ ngay, không đợi trễ bò tới 260 s mới phản ứng.
            phai_cho = (ep_vong_cho or tre > TRE_TANG4_S
                        or thieu_nm > THIEU_PHAI_CHO_NM)
            if ctl.cho.dang_cho(cs):
                self._vong_cho(
                    t_sim, cs, tb, ten_if, tre, thieu_nm, da_xu_ly
                )
            elif phai_cho and gan_khu_cho and d_thr > KHONG_VECTOR_TRONG_NM:
                if not self._vao_vong_cho(t_sim, cs, tb, khu, tre, da_xu_ly):
                    self._vector(t_sim, cs, tb, truc, ten_if, tre, da_xu_ly)
            elif tre > TRE_TANG3_S and trong_vector:
                self._orbit(t_sim, cs, tb, arr, truc, ten_if, tre, da_xu_ly)
            elif tre > TRE_TANG2_S and trong_vector:
                self._vector(t_sim, cs, tb, truc, ten_if, tre, da_xu_ly)
            else:
                self._toc_do(t_sim, cs, tb, truc, ten_if, tre, thieu_nm, da_xu_ly)

    def _thieu_phan_cach(
        self, arr: dict[str, tv.TauBay], truc: tv.TrucCHC
    ) -> dict[str, float]:
        """Mỗi tàu bay còn THIẾU bao nhiêu NM phân cách với chiếc ngay trước nó.

        Đây là vòng phản hồi TRỰC TIẾP trên cự ly nối đuôi thật, bù cho chỗ yếu
        cố hữu của điều khiển theo độ trễ: ``ETA_free`` tính bằng tốc độ đối đất
        tức thời nên tàu bay cao hơn luôn có ETA sớm hơn, và bộ điều khiển tỉ lệ
        trên độ trễ luôn còn sai số thường trực. Đã đo trên kịch bản ứng suất:
        chỉ dùng độ trễ thì 5 chuyến tới 30 NM trước ngưỡng vẫn chỉ cách nhau
        2,5 NM. Thiếu phân cách ⇒ tầng 1 ép thẳng xuống SÀN dải tốc độ.
        """
        theo_d = sorted(
            arr.values(), key=lambda t: truc.cu_ly_toi_nguong_nm(t.lat, t.lon)
        )
        ra: dict[str, float] = {}
        for i in range(1, len(theo_d)):
            truoc, sau = theo_d[i - 1], theo_d[i]
            yeu_cau = self.ctl.ma_tran.phan_cach_nm(
                truoc.hang_nhieu_dong, sau.hang_nhieu_dong
            )
            sep = cu_ly_nm(sau.lat, sau.lon, truoc.lat, truoc.lon)
            ra[sau.callsign] = max(0.0, yeu_cau + DEM_BAM_DUOI_NM - sep)
        return ra

    # -- CT2/CT3: mây phủ cửa vào / phủ lộ điểm đích ------------------------

    def _ap_dung_cua_may(
        self, t_sim: float, cs: str, khu: Any, ten_hoi: str,
        da_biet_bi_phu: bool = False,
        tb: tv.TauBay | None = None, truc: tv.TrucCHC | None = None,
    ) -> tuple[Any, bool]:
        """Hỏi CT2/CT3 về `ten_hoi` rồi thi hành. Trả `(khu, ép vòng chờ)`.

        MỘT nơi thi hành cho HAI chỗ hỏi — cửa vào đang nhắm (ca thường) và lộ
        điểm đích bị mây trùm (ca leo thang từ :meth:`_tranh_sua`). Tách thành
        hai bản thì nhánh leo thang sẽ lệch khỏi nhánh chính ngay lần sửa đầu,
        đúng lý do `weather_gate` gộp CT2 với CT3 vào một mô-đun.

        `tb`/`truc` chỉ dùng cho bước LÁI (:meth:`_lai_ve_cua`). Thiếu chúng thì
        hàm vẫn đổi được `khu` nhưng không phát lệnh nào — giữ như vậy để bài
        kiểm mức quyết định gọi được mà không cần dựng tàu bay giả.

        `ten_hoi` rỗng hoặc chưa dựng `cua_may` thì KHÔNG đụng gì — trả nguyên
        `khu` và `False`, để ca "không có cửa vào" đi tiếp đúng đường cũ.

        GHI NHẬT KÝ CHỈ KHI QUYẾT ĐỊNH ĐỔI. Vòng điều hành gọi hàm này **mỗi
        tick**, nên ghi vô điều kiện thì một ổ mây đứng yên 10 phút sinh hàng
        nghìn bản ghi cho cùng một quyết định: đo được 2.073 bản ghi
        `GATE_REROUTE` cho đúng 6 chuyến trên `VVLT-WX-GATE-B`. Hỏng kép —
        nhật ký không đọc được, và `WEATHER_DEVIATION` của ATWI bị thổi vài
        trăm lần vì nó đếm theo SỐ BẢN GHI.
        """
        ctl = self.ctl
        bo = getattr(ctl, "cua_may", None)
        if bo is None or not ten_hoi:
            return khu, False
        q = bo.xet(ten_hoi, da_biet_bi_phu)
        # Vết chẩn đoán: quyết định CT2/CT3 GẦN NHẤT của chuyến này, kể cả
        # "KHONG". Thiếu nó thì "0 bản ghi WX_HOLD" không phân biệt được ba
        # việc khác hẳn nhau — chưa hỏi lần nào, hỏi rồi nhưng ra KHONG, hay
        # ra VONG_CHO nhưng bị lọc trùng. Đã mất một lượt đo vì chuyện đó.
        ctl.tt(cs).ghi_chu["cua_may"] = {
            "hoi": ten_hoi, "hanh_dong": q.hanh_dong, "cua_moi": q.cua_moi,
            "da_biet_bi_phu": bool(da_biet_bi_phu), "t": round(t_sim, 1),
        }
        # Khoá nhận dạng quyết định: cùng cửa hỏi + cùng hành động + cùng cửa
        # thay thế thì không có gì mới để báo.
        khoa = (ten_hoi, q.hanh_dong, q.cua_moi)
        moi_tinh = self._cua_may_da_bao.get(cs) != khoa
        if q.hanh_dong == "KHONG":
            self._cua_may_da_bao.pop(cs, None)
            return khu, False
        self._cua_may_da_bao[cs] = khoa
        if q.hanh_dong == "DOI_CUA":
            moi = ctl.atc.model.khu_cho(q.cua_moi) if ctl.atc.model else None
            if moi is not None and getattr(moi, "lat", None) is not None:
                # CỬA THAY THẾ PHẢI CÒN Ở PHÍA TRƯỚC. Bảng `thay_the_fua` trả về
                # TÊN cửa, không hề xét tàu bay còn tới được hay không — nó viết
                # cho ca vùng quân sự bật từ đầu ca trực, chứ không cho ca ổ mây
                # sinh ra giữa chừng.
                #
                # Đo 30/12/2026 trên `VVLT-WX-GATE-B`, mạch
                # `UNVOR→TEGAR→LT754→…` với ổ mây đúng tâm TEGAR: bảng đáp
                # "TEGAR → UNVOR", mà UNVOR là lộ điểm SỐ 1. Hai chuyến hỏng hai
                # kiểu khác hẳn nhau, cùng một gốc:
                #
                # * HVN1901 đã qua UNVOR 2,1 NM và đang xa dần → đổi cửa về đó
                #   là `DIRECT` ngược, kiểu lệnh đã làm engine xoá tàu bay lành
                #   lặn giữa đường.
                # * HVN1906 còn phía sau nên nhận UNVOR, nhưng KHÔNG BẮT ĐƯỢC
                #   điểm chờ ấy: `iactwp` lật qua lại 0↔1, van an toàn
                #   `het_han_direct` nhả ra ở các giây 1213/1330/1443/1508, mỗi
                #   lần lại thả thẳng vào chặng `UNVOR→TEGAR`. Lần cuối nó còn
                #   cách tâm mây 13 NM, quá gần để vòng MỘT điểm gỡ được
                #   (`loai_cham_vung=10/11`) → xuyên lõi.
                #
                # Đo "còn phía trước" bằng CỰ LY TỚI NGƯỠNG chứ không bằng
                # `iactwp`, đúng như `holding_stack.chon_diem` đã làm và đã ghi
                # rõ lý do: vector tắt `LNAV` nên `iactwp` nhảy lung tung — và
                # chính phép đo trên vừa cho thấy nó lật 0↔1 liên tục.
                d_moi = (truc.cu_ly_toi_nguong_nm(moi.lat, moi.lon)
                         if truc is not None else None)
                d_tau = (truc.cu_ly_toi_nguong_nm(tb.lat, tb.lon)
                         if truc is not None and tb is not None else None)
                if (d_moi is None or d_tau is None
                        or d_tau > d_moi - BAN_KINH_QUA_FIX_NM):
                    if moi_tinh:
                        ctl.ghi_su_kien(t_sim, cs, "GATE_REROUTE", q.cua_moi,
                                        q.ly_do)
                    # LÁI THẬT, không chỉ đổi sổ. `khu` mới chỉ có tác dụng nếu
                    # tàu bay được ĐƯA VÀO giữ chờ; chuyến đúng giờ (`trễ +0s`)
                    # không qua nhánh nào dùng tới `khu` nên nó bay nguyên lộ
                    # trình công bố xuyên qua ổ mây. Đo trên `VVLT-WX-GATE-B`:
                    # HVN1901 nhận `GATE_REROUTE UNVOR` ngay t=481 (mây thả
                    # t=480), nhận ĐÚNG 0 lệnh `HDG`, vào lõi t=656, qua tâm
                    # mây ở 0,05 NM.
                    #
                    # ĐẶT TRONG NHÁNH NÀY, không ở nhánh "sau lưng" bên dưới:
                    # lái về một cửa đã bay qua chính là `DIRECT` ngược — kiểu
                    # lệnh đã làm engine xoá tàu bay lành lặn giữa đường.
                    self._lai_ve_cua(t_sim, cs, tb, truc, moi, q.cua_moi)
                    return moi, False
                # Cửa thay thế nằm SAU LƯNG -> giữ chờ tại chỗ như CT3, y hệt
                # ca "kho không có khu chờ đó" ngay dưới: thà chờ chỗ thoáng còn
                # hơn quay đầu về một điểm đã bay qua.
                if moi_tinh:
                    ctl.ghi_su_kien(
                        t_sim, cs, "WX_HOLD", ten_hoi,
                        f"{q.ly_do} — nhưng {q.cua_moi} đã ở SAU LƯNG "
                        f"({d_tau:.1f} NM tới ngưỡng, cửa ở {d_moi:.1f} NM), "
                        f"quay đầu là DIRECT ngược → giữ chờ tại chỗ"
                    )
                return khu, True
            # Có tên thay thế nhưng kho không có khu chờ đó -> KHÔNG bịa toạ
            # độ; rơi xuống vòng chờ tại chỗ như CT3.
            if moi_tinh:
                ctl.ghi_su_kien(
                    t_sim, cs, "GATE_REROUTE", "",
                    f"{q.ly_do} — nhưng kho không có khu chờ {q.cua_moi!r}, "
                    f"giữ chờ tại chỗ"
                )
            return khu, True
        if q.hanh_dong == "VONG_CHO":
            if moi_tinh:
                ctl.ghi_su_kien(t_sim, cs, "WX_HOLD", ten_hoi, q.ly_do)
            return khu, True
        return khu, False

    def _lai_ve_cua(
        self, t_sim: float, cs: str, tb: tv.TauBay | None,
        truc: tv.TrucCHC | None, moi: Any, ten_moi: str,
    ) -> bool:
        """Dẫn hướng tàu bay VỀ cửa vào mới sau khi CT2 đổi cửa.

        Vì sao cần: `ghi_su_kien` chỉ ghi NHẬT KÝ, không phải `phat`. Một mã sự
        kiện `GATE_REROUTE` trong nhật ký KHÔNG chứng minh đã có huấn lệnh nào
        xuống engine — đó chính là chỗ đã lọt ở Test 3 vị trí B.

        Ba cửa chặn, bỏ cái nào cũng sai:

        * **Đang bay vòng** — không chen lệnh vào giữa vòng Orbit, cùng lý do
          nhánh Orbit ở :meth:`chay` đặt trước mọi tầng.
        * **Chặng tới cửa mới phải THÔNG** — đổi từ ổ mây này sang ổ mây khác
          thì vô nghĩa. Dùng chính `vung_cat_doan` mà bản vá `_nhap_lai_mach`
          đã dùng, để hai chỗ không lệch nhau về định nghĩa "bị chặn".
        * **TC-20 đứng trên tất cả** — `huong_an_toan` là nguồn duy nhất của
          luật hướng; tránh thời tiết không phải lý do để vượt nó.

        Lái bằng `HDG` chứ KHÔNG `ADDWPT`/`DELRTE`: quyết định đã chốt của dự
        án cho cả lớp tránh. Cờ `dang_vector` bật để máy nhập lại mạch sẵn có
        (:meth:`_nhap_lai_mach`, nay đã tự từ chối `DIRECT` qua vùng bị chặn)
        lo phần quay về.
        """
        ctl = self.ctl
        if tb is None or truc is None or moi is None:
            return False
        if getattr(moi, "lat", None) is None or getattr(moi, "lon", None) is None:
            return False
        st = ctl.tt(cs)
        if ctl.orbit.dang_vong(cs):
            return False
        so = getattr(ctl, "vung_nguy_hiem", None)
        chan = (so.vung_cat_doan(tb.lat, tb.lon, moi.lat, moi.lon, tb.alt_ft)
                if so is not None else [])
        if chan:
            # `vung_cat_doan` trả DANH SÁCH ĐỐI TƯỢNG vùng, không phải chuỗi mã
            # — ghép thẳng bằng `join` sẽ ném TypeError, mà ngoại lệ trong tick
            # làm `entry` TẮT cả plugin: bài e2e khi đó báo "4 chuyến xuyên lõi"
            # trong khi thật ra KSVKL ảo chưa từng bật. Dùng đúng `v.ma` như
            # nhánh `nhap_lai_bi_chan`.
            _ma = '+'.join(sorted(v.ma for v in chan))
            # CHẶNG THẲNG BỊ CHẶN THÌ VÒNG, KHÔNG GIỮ NGUYÊN HƯỚNG. Giữ nguyên
            # hướng chính là biến thể của lỗi vừa sửa: từ chối hành động và để
            # tàu bay tiếp tục chỉ vào vùng nguy hiểm. Đo trên VJC1902
            # (`VVLT-WX-GATE-B`): ghi chú có CẢ `lai_ve_cua` {'den':'UNVOR',
            # 'hdg':52} lẫn `lai_ve_cua_bi_chan` — nó được lái về UNVOR, rồi
            # tick sau chặng thẳng cắt CB-B nên hàm buông, và hướng đang giữ
            # dẫn thẳng vào lõi (t=1033, 5,95 NM so với lõi 6,0).
            #
            # NHẮM CỬA MỚI, không phải đích cũ: `_tranh_sua` chạy TRƯỚC bước đổi
            # cửa trong cùng một tick nên nó chỉ xét đích CŨ (LT754, nằm trong
            # mây) rồi bó tay; sau khi cửa đổi sang UNVOR thì không ai xét lại.
            # Đây đúng là chỗ phải xét lại.
            g = getattr(ctl, "tranh_sua", None)
            pa = (g.tranh_hinh_hoc(
                tb, moi.lat, moi.lon, truc=truc, giu_phia_nam=False,
                ten_nhap_lai=ten_moi,
                cho_phep_hdg=lambda h: ctl.huong_an_toan(truc, tb, h),
            ) if g is not None else None)
            if pa is None:
                st.ghi_chu["lai_ve_cua_bi_chan"] = (
                    f"KHÔNG dẫn về {ten_moi}: chặng tới cửa mới cắt vùng {_ma} "
                    f"và cũng không có vòng tránh nào vừa thoát vùng vừa qua "
                    f"được TC-20"
                )
                return False
            if ctl.dat_hdg(
                t_sim, cs, pa.hdg_deg,
                f"CT2 đổi cửa vào {ten_moi}: chặng thẳng cắt vùng {_ma} → "
                f"vòng tránh, {pa.ly_do}",
                nhan=nhan_cua(so, getattr(pa, "ma_vung_chan", ())),
            ):
                st.dang_vector = True
                st.t_vector_s = t_sim
                st.ghi_chu.pop("lai_ve_cua_bi_chan", None)
                st.ghi_chu["lai_ve_cua"] = {
                    "den": ten_moi, "hdg": round(pa.hdg_deg), "vong_tranh": _ma,
                }
                return True
            return bool(st.dang_vector)
        h = phuong_vi_deg(tb.lat, tb.lon, moi.lat, moi.lon)
        if not ctl.huong_an_toan(truc, tb, h):
            st.ghi_chu["lai_ve_cua_bi_chan"] = (
                f"KHÔNG dẫn về {ten_moi}: TC-20 bác hướng {h:.0f}°"
            )
            return False
        # Nhãn `WX_AVOID` — `atwi_analyzer` khớp `WX` thành `WEATHER_DEVIATION`.
        # Cấm viết cự ly bằng chữ "MILES" trong lý do: pattern `MIL` không có
        # `\b` nên nó ăn luôn chuỗi đó và đếm nhầm sang `MILITARY_COORD`.
        if ctl.dat_hdg(
            t_sim, cs, h,
            f"CT2 đổi cửa vào {ten_moi}: dẫn hướng {h:.0f}° về cửa mới "
            f"(cách {cu_ly_nm(tb.lat, tb.lon, moi.lat, moi.lon):.1f} NM)",
            nhan="WX_AVOID",
        ):
            st.dang_vector = True
            st.t_vector_s = t_sim
            st.ghi_chu.pop("lai_ve_cua_bi_chan", None)
            st.ghi_chu["lai_ve_cua"] = {"den": ten_moi, "hdg": round(h)}
            return True
        # Hysteresis nuốt lệnh (hướng gần y hệt lần trước) — vẫn coi là đã lái,
        # giống nhánh cuối của `_tranh_sua`.
        return bool(st.dang_vector)

    # -- ràng buộc: tránh vùng quân sự / ổ mây ------------------------------

    def _tranh_sua(
        self,
        t_sim: float,
        cs: str,
        tb: tv.TauBay,
        truc: tv.TrucCHC,
        ten_if: str,
        da_xu_ly: set[str],
    ) -> bool:
        """Vector vòng tránh vùng đang hoạt động. True = đã nhận xử lý chiếc này.

        Ba chỗ CỐ Ý không đụng tới, mỗi chỗ một lý do đã trả giá:

        * **Đang trong vòng chờ** — đổi khu chờ khi vùng hoạt động là việc của
          TẦNG 1 (`thay_the_fua`, do `holding_stack.chon_diem` thi hành); bẻ
          hướng chiếc đang bay vòng chờ thì phá luôn vòng đó.
        * **Trong :data:`KHONG_VECTOR_TRONG_NM` hoặc đã qua IF** — `DIRECT` nhập
          lại sau IF kéo tàu bay NGƯỢC về phía IF, đã đo 3/7 chuyến bay vòng ra
          91 NM phía Bắc trục. Vùng chắn ngay đoạn tiếp cận chót là lỗi THIẾT KẾ
          KỊCH BẢN, không phải thứ vector chiến thuật sửa được.
        * **`huong_an_toan` bác** — TC-20 đứng trên cả việc tránh vùng.

        Ba trường hợp trên đều ghi `ghi_chu["tranh_sua_bo_qua"]` chứ không im
        lặng: "biết mà không làm được" phải phân biệt được với "không có vùng".

        **Nhánh thứ ba KHÔNG còn là ngõ cụt (30/12/2026).** Khi lộ điểm ĐÍCH
        nằm trong vùng, hàm vẫn trả False nhưng ghi tên đích vào
        :attr:`_leo_thang_cua` để `chay` leo thang sang CT2/CT3 ngay sau đó.
        Đích không dùng được là ca của *đổi cửa vào / giữ chờ*, không phải ca
        của vector vòng tránh — trước đây CT2/CT3 chỉ được hỏi về cửa vào đang
        nhắm nên ca này rơi qua kẽ: đo trên `VVLT-WX-GATE-B` ra 4 chuyến xuyên
        lõi ổ mây với 0 bản ghi `GATE_REROUTE` lẫn `WX_HOLD`.

        Khi đã vòng, cờ `dang_vector` bật nên máy nhập lại mạch sẵn có
        (`_nhap_lai_mach`) tự lo phần quay về — nhưng chỉ chạy khi hàm này đã
        buông, tức khi mạch phía trước đã thông. Không cần logic "bao giờ hết
        tránh" riêng.
        """
        ctl = self.ctl
        # Xoá bàn giao của tick TRƯỚC ngay ở đây, không ở chỗ `pop`: hàm này
        # thoát sớm ở bốn nhánh và `chay` thì `continue` khi nhận True, nên
        # dọn ở lối ra sẽ bỏ sót và `chay` đọc phải tên cũ.
        self._leo_thang_cua.pop(cs, None)
        # Hoàn tất việc cắt của lượt trước TRƯỚC khi dò lại: chừng nào `iactwp`
        # còn trỏ vào một lộ điểm sau lưng thì `doan_bi_chan` đo chặng sai và
        # mọi vector dựng trên đó đều kéo tàu bay ngược lại.
        if self._direct_sau_khi_cat(t_sim, cs, tb, da_xu_ly):
            return True
        g = getattr(ctl, "tranh_sua", None)
        if g is None:
            return False
        # MIỄN TRỪ THEO PHA, KHÔNG MIỄN TRỪ CẢ HỆ KHU CHỜ.
        #
        # Trước 31/12/2026 chỗ này là `ctl.cho.dang_cho(cs)` — hễ tàu bay có tên
        # trong sổ khu chờ là lớp tránh vùng TẮT HẲN với nó. Hệ quả đo được trên
        # `VVLT-WX-GATE-B`: VJC1902 vào khu chờ UNVOR (cửa và chặng tới nó đều
        # thoáng, cách tâm mây 21,2 NM) rồi bay thẳng vào mây từ t=970
        # (10,33 → 4,07 NM) mà KHÔNG MỘT LỆNH NÀO từ t=961 tới t=1277.
        #
        # Giữ miễn trừ cho QUAY và RA: đó là hình học của chính vòng chờ, chen
        # một vector vào giữa sẽ làm vòng méo mà vẫn tính là đang vòng — cùng lý
        # do nhánh Orbit trong `chay` đặt trước mọi tầng. Riêng pha VÀO thì tàu
        # bay đang bay THẲNG tới điểm chờ, không khác gì một chặng bình thường,
        # nên phải chịu lớp tránh như mọi chặng khác.
        #
        # Không sợ đánh nhau với `DIRECT` của tầng 3: `chay` gọi `continue` ngay
        # khi hàm này trả True, nên tick đó tầng 3 không chạy. Trận đánh nhau đã
        # đo được (HDG 52 ở t=884 bị `DIRECT UNVOR` t=885 huỷ) là do hàm này bị
        # miễn trừ nên trả False, còn lệnh HDG kia đến từ `_lai_ve_cua`.
        _cho = ctl.cho.trang_thai(cs)
        if _cho is not None and getattr(_cho, "pha", PHA_VAO) != PHA_VAO:
            return False
        chan = g.doan_bi_chan(tb)
        if chan is None:
            return False
        den_lat, den_lon, ten_den = chan
        st = ctl.tt(cs)
        d_thr = truc.cu_ly_toi_nguong_nm(tb.lat, tb.lon)
        if d_thr <= KHONG_VECTOR_TRONG_NM or tb.da_qua(ten_if):
            st.ghi_chu["tranh_sua_bo_qua"] = (
                f"mạch bị chặn tới {ten_den} nhưng đã trong {KHONG_VECTOR_TRONG_NM:g} NM"
                f" hoặc qua {ten_if} — KHÔNG vector, xem lại thiết kế kịch bản"
            )
            return False

        # TC-20 vào bằng BỘ LỌC HƯỚNG (`huong_an_toan` — nguồn duy nhất của luật
        # này trong dự án), KHÔNG bằng phép kiểm vị trí `giu_phia_nam`: phép kiểm
        # vị trí chặt hơn TC-20 thật và chặn nhầm ở ngoài khu vực tiếp cận ARR
        # LT, nơi chính mạch công bố đã nằm phía Bắc trục (DOVIN: 18 NM Bắc).
        # Lọc trong lúc dò thì không bao giờ chọn phải phương án sẽ bị bác.
        pa = g.tranh_hinh_hoc(
            tb, den_lat, den_lon, truc=truc, giu_phia_nam=False,
            ten_nhap_lai=ten_den,
            cho_phep_hdg=lambda h: ctl.huong_an_toan(truc, tb, h),
        )
        if pa is None:
            kep = g.dau_cuoi_trong_vung
            # BỎ LỘ ĐIỂM KẸT RỒI NHẬP LẠI PHÍA SAU NÓ — thử TRƯỚC khi leo thang
            # sang CT2/CT3. Chỉ khi kẹt ở đầu CUỐI: kẹt ở đầu ĐẦU nghĩa là tàu
            # bay đang Ở TRONG vùng, lúc đó phải thoát ra đã, không phải chọn
            # đích mới.
            #
            # VÌ SAO ĐẶT TRƯỚC CT2/CT3, dù CT2/CT3 mới là chiến thuật "chính
            # thức" cho ca mây trùm cửa vào: bảng thay thế FUA trả về TÊN cửa
            # mà không xét tàu bay còn tới được hay không. Đo 30/12/2026 trên
            # `VVLT-WX-GATE-B`, mạch HVN1901 là UNVOR→TEGAR→LT754→…: ổ mây đặt
            # đúng tâm lên TEGAR, `cua_may` đáp "đổi sang UNVOR", mà UNVOR là
            # lộ điểm số 1 — tàu bay đã bay qua nó 2,1 NM. Còn LT754 ngay sau
            # TEGAR thì cách tâm mây 26,1 NM và nằm phía trước. Vòng tránh tới
            # LT754 vừa an toàn vừa giữ nguyên mạch công bố; đổi cửa về UNVOR
            # là quay đầu.
            nhap_lai = (g.diem_nhap_lai_thoang(tb) if kep.get("cuoi") else None)
            # CẮT HẲN LỘ ĐIỂM KẸT trước, vector chỉ là dự phòng. Vector gỡ được
            # lần này nhưng lộ điểm vẫn nằm trong mạch, nên lớp vòng chờ chọn
            # lại nó rồi kéo tàu bay quay về — xem `_cat_lo_diem_ket`.
            if (nhap_lai is not None
                    and loai_vung_chan(
                        getattr(ctl, "vung_nguy_hiem", None),
                        tuple(kep.get("cuoi") or ())) == "CB"
                    and self._cat_lo_diem_ket(
                        t_sim, cs, tb, truc, ten_if, chan, nhap_lai,
                        tuple(kep.get("cuoi") or ()))):
                da_xu_ly.add(cs)
                return True
            if nhap_lai is not None:
                pa = g.tranh_hinh_hoc(
                    tb, nhap_lai[0], nhap_lai[1], truc=truc,
                    giu_phia_nam=False, ten_nhap_lai=nhap_lai[2],
                    cho_phep_hdg=lambda h: ctl.huong_an_toan(truc, tb, h),
                )
                if pa is not None:
                    # `ten_den` đi vào nhật ký và `ghi_chu["tranh_sua"]`; giữ
                    # tên lộ điểm KẸT ở đây thì nhật ký nói tàu bay đang vòng
                    # tới chỗ nó vừa được lệnh bỏ qua.
                    ten_den = nhap_lai[2]
        # Hai phép kiểm `pa is None` TÁCH RỜI, không gộp làm một: lần dò lại ở
        # trên có thể vừa lấp đầy `pa`. Bản đầu viết `if pa is None and kep`
        # ngay trong khối cũ, thế là khi dò lại THÀNH CÔNG thì nhánh `else`
        # bên dưới nhận, đặt ghi chú "không có vòng tránh nào" rồi `return
        # False` — phương án tìm được bị vứt, mà nhật ký lại khai ngược hẳn.
        if pa is None:
            if kep:
                # Lộ điểm của chính mạch bay nằm TRONG vùng — vector không gỡ
                # được, phải hiệp đồng hoặc sửa kịch bản.
                #
                # NÓI RÕ ĐẦU NÀO KẸT, mỗi đầu một câu. Bản trước gộp thành "lộ
                # điểm X HOẶC vị trí hiện tại nằm trong vùng", và chữ "hoặc" ấy
                # làm mất đúng thứ người đọc cần: 30/12/2026 đọc được "lộ điểm
                # LT754 hoặc vị trí hiện tại nằm trong vùng CB-B" rồi đi tra
                # LT754, trong khi LT754 cách tâm ổ mây 26,1 NM — vế đúng là vế
                # kia. Mất một lượt điều tra vì một chữ "hoặc".
                # `_ve` chứ không phải `_ke`: module đã có hàm `_ke(x, a, b)`
                # ở đầu tệp, đặt trùng là che tên ngay trong phương thức.
                _ve = []
                if kep.get("cuoi"):
                    _ve.append(f"lộ điểm đích {ten_den} nằm trong "
                               f"{'+'.join(kep['cuoi'])}")
                if kep.get("dau"):
                    _ve.append("VỊ TRÍ HIỆN TẠI nằm trong "
                               f"{'+'.join(kep['dau'])}")
                # Kèm thống kê dò của lần gọi CUỐI (lần nhắm lại lộ điểm nhập
                # lại, nếu có): "đã thử bao nhiêu đỉnh, loại vì lý do gì". Thiếu
                # nó thì không phân biệt được "bó tay vì đích nằm trong vùng"
                # với "bó tay vì TC-20 bác sạch" — hai hướng sửa ngược nhau.
                _nl = f", nhập lại {nhap_lai[2]}" if nhap_lai else ""
                st.ghi_chu["tranh_sua_bo_qua"] = (
                    f"{'; '.join(_ve)} — xung đột mạch bay/vùng trời, vector "
                    f"không gỡ được{_nl} | dò: {g.thong_ke_lan_cuoi}"
                )
                # LEO THANG sang CT2/CT3 thay vì buông — nhưng chỉ khi HAI điều
                # kiện cùng đúng:
                #
                # 1. Kẹt ở đầu CUỐI. Kẹt ở đầu ĐẦU nghĩa là tàu bay ĐANG Ở
                #    TRONG vùng: lúc đó đích vẫn dùng được, mà "giữ chờ" lại là
                #    giữ nó ngay trong ổ mây — phản tác dụng.
                # 2. Vùng chắn là Ổ MÂY. CT2/CT3 là chiến thuật THỜI TIẾT;
                #    `_cua_vao_bi_may_phu` cố ý chỉ hỏi `loai="CB"`. Vùng quân
                #    sự chắn đích là việc của tầng 1 (`thay_the_fua` trong
                #    `chon_diem`) và của hiệp đồng, không phải của CT2/CT3 —
                #    leo thang nhầm sẽ ghi một quyết định thời tiết cho một ca
                #    quân sự, đúng kiểu lạc nhãn mà `nhan_cua` sinh ra để chặn.
                if (kep.get("cuoi")
                        and loai_vung_chan(
                            getattr(ctl, "vung_nguy_hiem", None),
                            tuple(kep.get("cuoi") or ())) == "CB"):
                    self._leo_thang_cua[cs] = ten_den
            else:
                st.ghi_chu["tranh_sua_bo_qua"] = (
                    f"mạch bị chặn tới {ten_den} nhưng không có vòng tránh một "
                    "điểm nào vừa thoát vùng vừa qua được TC-20"
                )
            return False
        # Nhãn theo LOẠI vùng chắn, không cứng `MIL_AVOID`: cùng bộ giải này
        # tránh được cả ổ mây CB (đo 29/12: `ma_vung_chan=('CB-T',)`), và nhãn
        # sai thì ATWI đếm vào `MILITARY_COORD` thay vì `WEATHER_DEVIATION` —
        # hỏng im lặng, không ai thấy.
        _so = getattr(ctl, "vung_nguy_hiem", None)
        _loai = loai_vung_chan(_so, getattr(pa, "ma_vung_chan", ()))
        _nhan = nhan_cua(_so, getattr(pa, "ma_vung_chan", ()))
        _tien_to = "M3-CB" if _loai == "CB" else "M3-SUA"
        if ctl.dat_hdg(t_sim, cs, pa.hdg_deg, f"{_tien_to} {pa.ly_do}", nhan=_nhan):
            st.dang_vector = True
            st.t_vector_s = t_sim
            st.ghi_chu.pop("tranh_sua_bo_qua", None)
            st.ghi_chu["tranh_sua"] = {
                "vung": list(pa.ma_vung_chan),
                "den": ten_den,
                "them_nm": round(pa.them_nm, 2),
            }
            da_xu_ly.add(cs)
            return True
        # Hysteresis `dat_hdg` nuốt lệnh (hướng gần y hệt lần trước) — vẫn coi là
        # ĐÃ NHẬN xử lý, nếu không thì tầng trễ sẽ chen một `SPD`/`DIRECT` vào
        # giữa lúc đang vòng tránh và kéo tàu bay trở lại vùng.
        return bool(st.dang_vector)

    # -- tầng 1: tốc độ ----------------------------------------------------

    def _toc_do(
        self,
        t_sim: float,
        cs: str,
        tb: tv.TauBay,
        truc: tv.TrucCHC,
        ten_if: str,
        tre: float,
        thieu_nm: float,
        da_xu_ly: set[str],
    ) -> None:
        """Hấp thụ trễ bằng `SPD` trong dải biên dạng tốc độ V4.1."""
        ctl = self.ctl
        st = ctl.tt(cs)
        if st.dang_vector and self._nhap_lai_mach(t_sim, cs, tb, truc, ten_if, da_xu_ly):
            return
        d_thr = truc.cu_ly_toi_nguong_nm(tb.lat, tb.lon)
        if d_thr <= TRA_QUYEN_TOC_DO_NM:
            self._tra_quyen_toc_do(t_sim, cs, da_xu_ly)
            return
        tran, san = ctl.dai_toc_do(tb, d_thr)
        if thieu_nm > 0.0:
            muc_tieu = san
            ly_do = (
                f"M3-T1 bám đuôi: còn thiếu {thieu_nm:.1f} NM phân cách → sàn "
                f"{san:.0f} kt (trễ {tre:+.0f}s, {d_thr:.1f} NM trước ngưỡng)"
            )
        else:
            muc_tieu = tran - _ke(tre, TRE_TANG1_S, TRE_TANG2_S) * (tran - san)
            ly_do = (
                f"M3-T1 trễ {tre:+.0f}s → {muc_tieu:.0f} kt (dải {san:.0f}–"
                f"{tran:.0f} kt, {d_thr:.1f} NM trước ngưỡng)"
            )
        if ctl.dat_spd(t_sim, cs, muc_tieu, ly_do):
            da_xu_ly.add(cs)

    def _tra_quyen_toc_do(self, t_sim: float, cs: str, da_xu_ly: set[str]) -> None:
        """Trong 4 NM: trả quyền tốc độ cho `VNAV` bằng một lệnh `VNAV ON`.

        BẮT BUỘC, không phải tuỳ chọn. `autopilot.selspdcmd` đặt
        ``swvnavspd = False``, nên sau bất kỳ lệnh `SPD` nào tàu bay **bỏ qua mọi
        khống chế tốc độ trên lộ trình** (bẫy 4.1 của HUONG_DAN_TAO_KICH_BAN.md).
        Nếu không trả quyền, tàu bay sẽ giữ 160 kt qua ngưỡng rồi chạy tiếp
        160 kt trên đường CHC tới lộ điểm cuối và bị engine xoá — tức là "hạ
        cánh" mà không bao giờ dừng. `autopilot.setVNAV` đặt lại
        ``swvnavspd = True``, trả tàu bay về biên dạng tốc độ của chính loại nó.
        """
        ctl = self.ctl
        st = ctl.tt(cs)
        if st.spd_kt is None:
            return
        if ctl.phat(
            t_sim,
            cs,
            "VNAV",
            "ON",
            f"M3-T1 trong {TRA_QUYEN_TOC_DO_NM:g} NM: trả quyền tốc độ cho VNAV "
            "(biên dạng tiếp cận theo loại tàu bay)",
        ):
            st.spd_kt = None
            da_xu_ly.add(cs)

    # -- tầng 2: vectoring tinh chỉnh ngắn ---------------------------------

    # -- tầng 3: Orbit 360° -------------------------------------------------

    def _orbit(
        self,
        t_sim: float,
        cs: str,
        tb: tv.TauBay,
        arr: dict[str, tv.TauBay],
        truc: tv.TrucCHC,
        ten_if: str,
        tre: float,
        da_xu_ly: set[str],
    ) -> None:
        """Vào vòng Orbit, hoặc rơi xuống tầng 2 nếu không vòng được.

        VÌ SAO RƠI XUỐNG TẦNG 2 CHỨ KHÔNG PHẢI LÊN TẦNG 4: không vòng được
        thường là vì có tàu bay khác cùng tầng ở gần — mà đó CHÍNH LÀ lúc không
        nên cho rời mạch xuống khu chờ. Vector tiếp tục hấp thụ trễ ở mức thấp
        hơn và vẫn giữ tàu bay trên mạch; tầng 4 sẽ tự tới khi trễ vượt 260 s.
        """
        ctl = self.ctl
        if tb.da_qua(ten_if):
            # Đã qua IF thì không vòng: vòng ở đó là quay lại phía IF, đúng
            # kiểu overshoot mà tầng 2 đã phải chống bằng hai lớp.
            self._toc_do(t_sim, cs, tb, truc, ten_if, tre, 0.0, da_xu_ly)
            return

        # Nhiều chiếc cùng dồn trên một nhánh thì Orbit không còn phù hợp: mỗi
        # chiếc vòng một chỗ sẽ xâm phạm khoảng trống của nhau. Đề bài
        # Milestone 2 chốt mốc này là 2 chiếc.
        if self._ton_cung_nhanh(cs, arr, truc) >= TON_CUNG_NHANH_VAO_CHO:
            self._vector(t_sim, cs, tb, truc, ten_if, tre, da_xu_ly)
            return

        chieu, vi_sao = ctl.orbit.co_the_vong(tb, arr, truc)
        if chieu == 0:
            ctl.orbit.ly_do_tu_choi[cs] = vi_sao
            self._vector(t_sim, cs, tb, truc, ten_if, tre, da_xu_ly)
            return
        ctl.orbit.ly_do_tu_choi.pop(cs, None)
        if ctl.orbit.bat_dau(t_sim, cs, tb, chieu, tre):
            da_xu_ly.add(cs)

    def _ton_cung_nhanh(
        self, cs: str, arr: dict[str, tv.TauBay], truc: tv.TrucCHC
    ) -> int:
        """Đếm tàu bay khác đang tồn trong cùng đoạn 15 NM dọc trục với `cs`.

        Xấp xỉ "cùng nhánh" bằng cự ly dọc trục chứ không bằng tên nhánh STAR:
        hai chiếc trên hai nhánh khác nhau nhưng đã hội tụ về cùng một đoạn thì
        vẫn tranh chỗ của nhau, mà đó mới là điều Orbit cần tránh.
        """
        tb = arr.get(cs)
        if tb is None:
            return 0
        d0 = truc.cu_ly_toi_nguong_nm(tb.lat, tb.lon)
        return sum(
            1 for k, o in arr.items()
            if k != cs
            and abs(truc.cu_ly_toi_nguong_nm(o.lat, o.lon) - d0) <= 15.0
        )

    def _vector(
        self,
        t_sim: float,
        cs: str,
        tb: tv.TauBay,
        truc: tv.TrucCHC,
        ten_if: str,
        tre: float,
        da_xu_ly: set[str],
    ) -> None:
        ctl = self.ctl
        st = ctl.tt(cs)
        if st.dang_vector:
            self._nhap_lai_mach(t_sim, cs, tb, truc, ten_if, da_xu_ly)
            return
        if tb.da_qua(ten_if):
            # Đã qua IF: tuyệt đối không vector nữa, nếu không `DIRECT` nhập lại
            # sẽ kéo tàu bay NGƯỢC về phía IF, tức là vượt qua ngưỡng rồi quay
            # lại — đã đo: 3/7 chuyến bay vòng ra tới 91 NM phía Bắc trục.
            self._toc_do(t_sim, cs, tb, truc, ten_if, tre, 0.0, da_xu_ly)
            return
        p = ctl.atc.model.lo_diem(ten_if) if ctl.atc.model else None
        hdg_goc = (
            phuong_vi_deg(tb.lat, tb.lon, p.lat, p.lon) if p is not None else tb.trk_deg
        )
        goc = VECTOR_GOC_MIN_DEG + (VECTOR_GOC_MAX_DEG - VECTOR_GOC_MIN_DEG) * _ke(
            tre, TRE_TANG2_S, TRE_TANG3_S
        )
        h = truc.huong_lech_ve_nam(hdg_goc, goc)
        if not ctl.huong_an_toan(truc, tb, h):
            # Luật cứng TC-20 chặn: không có hướng nào giữ được phía Nam trục →
            # quay về tầng 1, thà chậm hơn là cắt lên phía Bắc.
            self._toc_do(t_sim, cs, tb, truc, ten_if, tre, 0.0, da_xu_ly)
            return
        # ĐÃ THỬ VÀ ĐÃ BỎ: chặn vector trễ khi hướng cắt vùng/mây.
        #
        # Ý tưởng nghe xuôi — `huong_an_toan` chỉ là TC-20, không biết gì về sổ
        # vùng, và đo được HVN1906 nhận `HDG 209` "trễ +77s → vector 30° PHÍA
        # NAM trục" rồi vào lõi ổ mây. Nhưng CHẶN LẠI thì HỎNG HƠN: đo lặp 3/3
        # lượt, số chuyến xuyên lõi tăng 2 -> 3 (VJC1902 quay lại). Lý do:
        # vector lệch Nam đang KÉO tàu bay RA KHỎI mây; cấm nó thì chiếc đó ở
        # nguyên trên mạch bay — mà mạch bay mới là thứ xuyên qua mây. Tầng 1
        # chỉ chỉnh `SPD` nên không cứu được.
        #
        # Bản sửa THẬT không phải "cấm vector" mà là "CHỌN hướng khác còn
        # thông" — dò hướng như `tranh_hinh_hoc` rồi lấy hướng vừa hấp thụ được
        # trễ vừa không cắt vùng, chứ không phủ quyết rồi rơi về tầng 1.
        # Xem thêm ghi chú ở `_nhap_lai_mach`.
        # CHỌN góc khác CÒN THÔNG, theo đúng ghi chú ngay trên — không phủ quyết.
        kq = self._goc_con_thong(tb, truc, hdg_goc, goc, h)
        if kq is None:
            # BÍ MỌI GÓC TRONG DẢI → bỏ vector trễ lượt này, về tầng 1.
            #
            # Ghi chú ngay trên nói chặn vector trễ thì HỎNG HƠN (2 -> 3 chuyến
            # xuyên lõi) — ĐÚNG VỚI TIỀN ĐỀ LÚC ĐÓ, và tiền đề ấy nay đã đổi.
            # Khi đó "ở nguyên trên mạch" nghĩa là "bay xuyên mây", nên cấm
            # vector là cấm đúng thứ đang cứu. Từ 31/12/2026 thì khác: lộ điểm
            # kẹt đã bị CẮT khỏi lộ trình và ổ mây của kịch bản đã dời ra xa
            # trục, nên hành lang đến đã thoáng LÕI — ở nguyên trên mạch là an
            # toàn, còn ngoặt 45° về phía Nam mới là thứ đâm vào mây.
            #
            # Chỉ bỏ khi KHÔNG CÒN GÓC NÀO thông; còn một góc thông thì
            # `_goc_con_thong` đã đổi sang góc đó rồi, không tới được đây.
            st.ghi_chu["vector_tre_bo_qua"] = (
                f"trễ {tre:+.0f}s nhưng mọi góc {VECTOR_GOC_MIN_DEG:g}–"
                f"{VECTOR_GOC_MAX_DEG:g}° phía Nam đều cắt vùng → về tầng 1"
            )
            self._toc_do(t_sim, cs, tb, truc, ten_if, tre, 0.0, da_xu_ly)
            return
        st.ghi_chu.pop("vector_tre_bo_qua", None)
        goc, h, ghi_chu_vung = kq
        if ctl.dat_hdg(
            t_sim,
            cs,
            h,
            f"M3-T2 trễ {tre:+.0f}s → vector {goc:.0f}° PHÍA NAM trục (lệch Nam "
            f"hiện tại {truc.lech_nam_nm(tb.lat, tb.lon):+.1f} NM){ghi_chu_vung}",
        ):
            st.dang_vector = True
            st.t_vector_s = t_sim
            da_xu_ly.add(cs)

    def _goc_con_thong(
        self, tb: tv.TauBay, truc: tv.TrucCHC, hdg_goc: float,
        goc_muon: float, h_muon: float,
    ) -> tuple[float, float, str] | None:
        """Góc lệch Nam gần `goc_muon` nhất mà hướng bay KHÔNG cắt vùng đang bật.

        Trả `(góc, hướng, hậu tố ghi vào lý do)`, hoặc **None khi không góc nào
        trong dải còn thông** — bên gọi bỏ vector trễ lượt đó và về tầng 1.

        VÌ SAO KHÔNG PHỦ QUYẾT, dù hướng đang cắt mây: ghi chú ở `_vector` ghi
        rõ một phiên đã thử cấm và đo lặp 3/3 lượt thấy số chuyến xuyên lõi tăng
        2 → 3. Vector lệch Nam thường đang KÉO tàu bay RA KHỎI mây; cấm nó là để
        chiếc đó ở nguyên trên mạch bay, mà chính mạch bay mới xuyên qua mây, và
        tầng 1 chỉ chỉnh `SPD` nên không cứu được. Nên ở đây chỉ ĐỔI GÓC.

        Chỉ dò trong dải góc đã công bố ``[VECTOR_GOC_MIN_DEG,
        VECTOR_GOC_MAX_DEG]``: ra ngoài dải là đổi luôn ngữ nghĩa hấp thụ trễ của
        tầng 2, không phải việc của phép kiểm vùng.

        TẦM DÒ bám theo thời gian giữ hướng thật (`VECTOR_TOI_DA_S`) chứ không
        phải một hằng số gõ tay: hướng chỉ được giữ chừng ấy giây nên dò xa hơn
        là báo động cho đoạn tàu bay sẽ không bay tới.

        ĐO ĐƯỢC GÌ TRÊN `VVLT-WX-GATE-B` (31/12/2026) — NÓI THẲNG: hàm này
        **chưa đổi được kết quả nào** ở kịch bản đó. Bốn lệnh vector trễ: 2 lệnh
        hướng vốn đã thông, 2 lệnh còn lại báo "mọi góc trong dải đều cắt vùng"
        nên giữ nguyên. Không phải lỗi cài đặt mà là XUNG ĐỘT THẬT giữa phương
        thức và thời tiết: `lech_nam_nm = -6,4 NM` nghĩa là tàu bay đang ở phía
        BẮC trục nên TC-20 bắt nó lệch về NAM, mà ổ mây nằm đúng phía Nam ấy —
        mọi hướng hợp lệ đều đâm vào mây.

        Vẫn giữ, vì hai lẽ: đây đúng là bản sửa mà ghi chú ở `_vector` chỉ đích
        danh ("CHỌN hướng khác còn thông" thay vì phủ quyết), và hậu tố lý do nó
        ghi vào nhật ký chính là thứ phân biệt "hướng đang thông" với "bí mọi
        góc" — phân biệt đó là cái đã chỉ ra xung đột TC-20 ↔ ổ mây ở trên. Hình
        học khác (mây lệch khỏi phía bắt buộc) thì nó đổi góc thật.
        """
        so = getattr(self.ctl, "vung_nguy_hiem", None)
        if so is None or not so.vung_bat():
            return goc_muon, h_muon, ""
        gs = max(GS_TOI_THIEU_KT, float(getattr(tb, "gs_kt", 0.0) or 0.0))
        tam = min(40.0, max(10.0, gs * VECTOR_TOI_DA_S / 3600.0))
        alt = float(tb.alt_ft)

        def _thong(hdg: float) -> bool:
            r = math.radians(hdg)
            la = tb.lat + tam * math.cos(r) / 60.0
            lo = tb.lon + tam * math.sin(r) / (
                60.0 * max(0.1, math.cos(math.radians(tb.lat))))
            return bool(so.duong_thong(tb.lat, tb.lon, la, lo, alt))

        if _thong(h_muon):
            return goc_muon, h_muon, ""
        # Dò ra hai phía quanh góc mong muốn, bước 5°, lấy góc GẦN NHẤT còn
        # thông — gần nhất thì sai lệch khỏi mức hấp thụ trễ là ít nhất.
        for lech in range(5, int(VECTOR_GOC_MAX_DEG - VECTOR_GOC_MIN_DEG) + 5, 5):
            for g in (goc_muon + lech, goc_muon - lech):
                if not (VECTOR_GOC_MIN_DEG <= g <= VECTOR_GOC_MAX_DEG):
                    continue
                hh = truc.huong_lech_ve_nam(hdg_goc, g)
                if self.ctl.huong_an_toan(truc, tb, hh) and _thong(hh):
                    return g, hh, (
                        f" | đổi từ {goc_muon:.0f}° vì hướng đó cắt vùng trong "
                        f"{tam:.0f} NM"
                    )
        # KHÔNG trả hướng bí: `None` để `_vector` bỏ vector trễ lượt này.
        return None

    def _nhap_lai_mach(
        self,
        t_sim: float,
        cs: str,
        tb: tv.TauBay,
        truc: tv.TrucCHC,
        ten_if: str,
        da_xu_ly: set[str],
    ) -> bool:
        """Đo ``ETA_if_direct_now`` rồi `DIRECT` nhập lại mạch, góc cắt ≤ 30°.

        Chống overshoot bằng hai lớp: (1) chỉ `DIRECT` khi hướng tới IF đã lệch
        trục không quá 30°, (2) nếu còn lệch hơn thì dẫn về đúng hướng cắt 30°
        trước — và hướng đó vẫn phải qua luật cứng TC-20.
        """
        ctl = self.ctl
        st = ctl.tt(cs)
        vt = ctl.aman.lay(cs)
        p = ctl.atc.model.lo_diem(ten_if) if ctl.atc.model else None
        if p is None or vt is None:
            return False
        d_thr = truc.cu_ly_toi_nguong_nm(tb.lat, tb.lon)
        if d_thr <= ctl.cu_ly_if_nm() or tb.da_qua(ten_if):
            # Trong IF hoặc đã qua IF: không `DIRECT` ngược về IF nữa. `LNAV ON`
            # cho tàu bay tự bắt lại lộ điểm đang hoạt động của chính nó.
            if ctl.phat(
                t_sim, cs, "LNAV", "ON",
                f"M3-T2 kết thúc vector trong IF ({d_thr:.1f} NM): trả lại LNAV "
                "theo mạch bay, không DIRECT ngược về IF",
            ):
                st.dang_vector = False
                st.hdg_deg = None
                da_xu_ly.add(cs)
                return True
            return False
        gs = max(tb.gs_kt, GS_TOI_THIEU_KT)
        eta_direct = (
            t_sim
            + cu_ly_nm(tb.lat, tb.lon, p.lat, p.lon) / gs * 3600.0
            + ctl.cu_ly_if_nm() / GS_CHOT_DANH_DINH_KT * 3600.0
        )
        qua_han = (t_sim - st.t_vector_s) > VECTOR_TOI_DA_S
        if eta_direct < vt.sta_s - DUNG_SAI_NHAP_LAI_S and not qua_han:
            return False
        brg = phuong_vi_deg(tb.lat, tb.lon, p.lat, p.lon)
        lech = tv.lech_goc(brg, truc.huong_vao_deg)
        if lech <= GOC_CAT_TOI_DA_DEG:
            if tb.chi_so_lo_diem(ten_if) < 0:
                return False
            # CẤM NHẬP LẠI MẠCH KHI CHẶNG NHẬP LẠI BỊ VÙNG/MÂY CHẶN.
            #
            # Đây là chỗ nguy hiểm nhất đã đo được của cả lớp tránh: `DIRECT`
            # này nhắm thẳng tới IF, mà khi ổ mây trùm đúng IF thì nó **huỷ
            # luôn lệnh tránh vừa phát** và lái tàu bay vào lõi. Không phải
            # "không lái ra" mà là CHỦ ĐỘNG LÁI VÀO.
            #
            # Đo trên `VVLT-WX-GATE-B` (mây bán kính 6 NM trùm TEGAR, IF là
            # `LT754` nằm trong biên đệm): HVN1903 nhận `HDG 158` tránh mây ở
            # t=782 → `DIRECT LT754` ở t=832 huỷ nó → hướng khoá 253° → vào lõi
            # t=913, chui tới 3,64 NM. VJC1902 (t=733) và HVN1906 (t=1088) cũng
            # xuyên ngay sau một `DIRECT` như vậy. Ngược lại VJC1904 và BAV1905
            # được phát lệnh tránh LẶP LẠI 13–14 lần thì KHÔNG chiếc nào xuyên.
            #
            # Trả False chứ không phát lệnh thay thế: tầng 1 (`SPD`) vẫn chạy
            # bình thường, còn hướng tránh hiện tại được GIỮ NGUYÊN. Thà bay
            # thêm vòng còn hơn cắt qua ổ mây — và `_tranh_sua` vẫn cập nhật
            # hướng mỗi tick chừng nào còn dựng được phương án.
            _so = getattr(ctl, "vung_nguy_hiem", None)
            _chan = (_so.vung_cat_doan(tb.lat, tb.lon, p.lat, p.lon, tb.alt_ft)
                     if _so is not None else [])
            if _chan:
                st.ghi_chu["nhap_lai_bi_chan"] = (
                    f"KHÔNG DIRECT {ten_if}: chặng nhập lại cắt vùng "
                    f"{'+'.join(sorted(v.ma for v in _chan))} — giữ hướng tránh"
                )
                return False
            st.ghi_chu.pop("nhap_lai_bi_chan", None)
            if ctl.phat(
                t_sim,
                cs,
                "DIRECT",
                ten_if,
                f"M3-T2 nhập lại mạch: ETA_if_direct_now còn "
                f"{eta_direct - t_sim:.0f}s ≥ STA còn {vt.sta_s - t_sim:.0f}s, "
                f"góc cắt {lech:.0f}° ≤ {GOC_CAT_TOI_DA_DEG:.0f}°"
                + (f" (ÉP sau {VECTOR_TOI_DA_S:.0f}s vector)" if qua_han else ""),
            ):
                st.dang_vector = False
                st.hdg_deg = None
                da_xu_ly.add(cs)
                return True
            return False
        # Hướng cắt lại phải đi VỀ trục, không phải ra xa trục — xem ghi chú ở
        # `TrucCHC.huong_lech_ve_nam` về lỗi đã đo được khi dùng nhầm hàm.
        h = truc.huong_ve_truc(truc.huong_vao_deg, GOC_CAT_TOI_DA_DEG)
        if ctl.huong_an_toan(truc, tb, h) and ctl.dat_hdg(
            t_sim,
            cs,
            h,
            f"M3-T2 dẫn về góc cắt {GOC_CAT_TOI_DA_DEG:.0f}° (hướng tới {ten_if} "
            f"đang lệch trục {lech:.0f}°)",
        ):
            da_xu_ly.add(cs)
            return True
        return False

    # -- tầng 3: vòng chờ --------------------------------------------------

    def _vao_vong_cho(
        self,
        t_sim: float,
        cs: str,
        tb: tv.TauBay,
        khu: Any,
        tre: float,
        da_xu_ly: set[str],
    ) -> bool:
        """Nhận tàu bay vào Holding Stack và cấp tầng thấp nhất còn trống."""
        ctl = self.ctl
        if khu is None:
            return False
        # Đang bị M1 khoá tầng thì xin GIỮ NGUYÊN mực đó: hạ xuống tầng đáy là
        # cắt qua mực của những chiếc cùng cụm bên dưới.
        st_m1 = ctl.tt(cs)
        muc_xin = int(
            st_m1.muc_khoa_ft
            if st_m1.khoa_ha_do_cao and st_m1.muc_khoa_ft
            else round(tb.alt_ft / 1000.0) * 1000.0
        )
        c = ctl.cho.nhan(cs, khu, tb, t_sim, muc_mong_muon=muc_xin)
        if c is None:
            return False  # hết cả tầng TMC lẫn tầng ACC → tầng 2 lo tiếp
        ly_do = (
            f"M3-T4 trễ {tre:+.0f}s > {TRE_TANG4_S:.0f}s → vòng chờ {c.diem} "
            f"{c.muc_ft} ft ({'TRÁI' if c.vong_trai else 'PHẢI'}, {c.don_vi})"
        )
        if c.can_xac_nhan:
            ly_do += f" | can_xac_nhan: {c.ly_do_can_xac_nhan}"
        st = ctl.tt(cs)
        st.khoa_ha_do_cao = False
        st.muc_khoa_ft = None
        if ctl.dat_alt(t_sim, cs, float(c.muc_ft), ly_do):
            da_xu_ly.add(cs)
        return True

    def _vong_cho(
        self,
        t_sim: float,
        cs: str,
        tb: tv.TauBay,
        ten_if: str,
        tre: float,
        thieu_nm: float,
        da_xu_ly: set[str],
    ) -> None:
        """Vận hành vòng chờ; rời khu chờ khi đã hấp thụ đủ trễ **và** đủ phân cách.

        Điều kiện "đủ phân cách" (``thieu_nm <= 0``) là bắt buộc, không phải thêm
        cho chặt: rời khu chờ khi chiếc phía trước còn cách 2,1 NM thì mọi chuyển
        động đứng sau đó đều thành xung đột — đã đo đúng hai đợt LOS còn lại của
        kịch bản ứng suất đều bắt đầu bằng một chiếc vừa rời chồng chờ. Đây cũng
        là cách kiểm soát viên thật cho rời khu chờ: "khi chiếc trước đã N dặm".

        `runway_swing` có quyền phủ quyết ở đây: trong giai đoạn đổi hướng đường
        CHC, mạch bay của chuyến đang chờ vẫn là mạch của đầu CHC **cũ** cho tới
        khi chuỗi `DELRTE`/`ADDWPT` chạy xong, nên cho nó rời khu chờ lúc đó là
        thả nó vào đoạn tiếp cận chót NGƯỢC CHIỀU với đầu sắp khai thác.
        """
        ctl = self.ctl
        c = ctl.cho.trang_thai(cs)
        if c is None:
            return
        if ctl.swing.dang_doi_chieu and cs in ctl.swing.dang_chuyen:
            hd = ctl.cho.buoc(c, tb, t_sim)
            if hd is not None and hd.lenh == "HDG":
                try:
                    h = float(hd.tham_so)
                except ValueError:
                    return
                ctl.tt(cs).hdg_deg = None
                if ctl.dat_hdg(t_sim, cs, h, hd.ly_do, khan=hd.khan):
                    ctl.cho.xac_nhan(c, hd, t_sim)
                    da_xu_ly.add(cs)
            return
        if ctl.cho.het_han_direct(cs):
            # Van an toàn: không bắt được điểm chờ sau 3 lần `DIRECT` → bỏ khu
            # chờ, trả về LNAV, để tầng 1/tầng 2 lo tiếp.
            self._roi_vong_cho(t_sim, cs, c, ten_if, tre, da_xu_ly)
            return
        if (
            tre <= TRE_TANG2_S
            and thieu_nm <= 0.0
            and ctl.cho.san_sang_roi(c, tb)
        ):
            self._roi_vong_cho(t_sim, cs, c, ten_if, tre, da_xu_ly)
            return
        hd = ctl.cho.buoc(c, tb, t_sim)
        if hd is None:
            return
        if hd.lenh == "HDG":
            try:
                h = float(hd.tham_so)
            except ValueError:
                return
            ctl.tt(cs).hdg_deg = None  # vòng chờ cố ý bỏ qua hysteresis hướng
            da_phat = ctl.dat_hdg(t_sim, cs, h, hd.ly_do, khan=hd.khan)
        else:
            da_phat = ctl.phat(t_sim, cs, hd.lenh, hd.tham_so, hd.ly_do, khan=hd.khan)
        if da_phat:
            ctl.cho.xac_nhan(c, hd, t_sim)
            da_xu_ly.add(cs)

    def _cat_lo_diem_ket(
        self, t_sim: float, cs: str, tb: tv.TauBay, truc: tv.TrucCHC,
        ten_if: str, chan: tuple[float, float, str],
        nhap_lai: tuple[float, float, str], ma_vung: tuple[str, ...],
    ) -> bool:
        """Xoá HẲN lộ điểm đang nằm trong ổ mây khỏi lộ trình. True = đã phát.

        Đây là việc KSVKL thật làm khi một lộ điểm công bố nằm dưới ổ mây:
        "proceed direct <lộ điểm sau>", bỏ luôn điểm kẹt. Nó làm hai việc mà
        vector chiến thuật không làm được:

        * **Biến ca vô phương thành ca giải được.** Chừng nào đích còn là lộ
          điểm nằm trong vùng thì `tranh_hinh_hoc` không thể có phương án — mọi
          đỉnh đều hỏng ở chặng cuối vì chặng cuối kết thúc bên trong vùng. Xoá
          xong, chặng thành `vị trí → lộ điểm sau` với hai đầu đều NGOÀI vùng,
          tức đúng loại ca mà bộ giải đang xử lý tốt.
        * **Đóng vòng lặp kéo ngược.** Chỉ `DIRECT` sang điểm sau thì lộ điểm
          kẹt vẫn nằm trong `wpname`, nên `holding_stack.chon_diem` chọn lại nó
          làm cửa chờ. Đo trên `VVLT-WX-GATE-B`: HVN1906 và BAV1905 đều chờ tại
          cửa thay thế rồi bị thả vào chặng dẫn thẳng qua lộ điểm kẹt.

        PHÁT MỘT LỆNH MỖI LƯỢT, KHÔNG KÈM `HDG`. Bộ giãn cách huấn lệnh dùng
        chung cho mỗi tàu bay, nên phát kèm là lệnh thứ hai bị từ chối. Cắt
        xong thì tick sau `doan_bi_chan` trả về chặng tới lộ điểm sau và lớp
        vòng tránh sẵn có lo tiếp — không cần dựng đường riêng.

        BỐN LỚP CHẶN, mỗi lớp một lý do đã trả giá:

        1. **Chỉ ổ mây.** Vùng quân sự chắn lộ điểm là việc của tầng 1
           (`thay_the_fua`) và của hiệp đồng. Xoá một lộ điểm công bố vì một
           vùng FUA là vượt quyền.
        2. **Không đụng IF.** Xoá điểm chót thì hỏng cả đoạn tiếp cận.
        3. **Ngoài dải tiếp cận chót.** Đuôi mạch là các điểm sinh theo toạ độ
           của kịch bản (`<callsign>001`...), xoá chúng là phá mặt cắt hạ độ cao.
        4. **Phải có lộ điểm nhập lại.** Bên gọi đã bảo đảm bằng
           `diem_nhap_lai_thoang`, kiểm lại ở đây để hàm tự đứng được.

        KHÔNG CẦN SỔ CHỐNG LẶP. Cắt xong thì lộ điểm biến khỏi `wpname`, nên
        `diem_nhap_lai_thoang` trả None và nhánh này không vào lại. Lần phát bị
        từ chối (giãn cách/hạn mức) thì bên gọi rơi xuống vector như cũ, nên
        mất một lượt chứ không mất lớp bảo vệ.
        """
        ctl = self.ctl
        den_lat, den_lon, ten_den = chan
        if not ten_den or tb.chi_so_lo_diem(ten_den) < 0:
            return False
        if ten_den == ten_if:
            ctl.tt(cs).ghi_chu["cat_lo_diem_bo_qua"] = (
                f"{ten_den} chính là IF — KHÔNG xoá, xem lại thiết kế kịch bản"
            )
            return False
        d_wp = truc.cu_ly_toi_nguong_nm(den_lat, den_lon)
        if d_wp <= KHONG_VECTOR_TRONG_NM:
            ctl.tt(cs).ghi_chu["cat_lo_diem_bo_qua"] = (
                f"{ten_den} chỉ cách ngưỡng {d_wp:.1f} NM, trong "
                f"{KHONG_VECTOR_TRONG_NM:g} NM — KHÔNG xoá điểm của đoạn chót"
            )
            return False
        ly_do = (
            f"M3-CB tránh WX {'+'.join(ma_vung) or 'ổ mây'} trùm lộ điểm "
            f"{ten_den} ({d_wp:.1f} NM trước ngưỡng) → cắt khỏi lộ trình, nhập "
            f"lại tại {nhap_lai[2]}"
        )
        if not ctl.phat(t_sim, cs, "DELWPT", ten_den, ly_do, nhan="WX_AVOID"):
            return False
        ctl.tt(cs).ghi_chu.pop("cat_lo_diem_bo_qua", None)
        ctl.tt(cs).ghi_chu["cat_lo_diem"] = {
            "bo": ten_den, "nhap_lai": nhap_lai[2],
            "vung": list(ma_vung), "t": round(t_sim, 1),
        }
        self._cat_cho_direct[cs] = nhap_lai[2]
        return True

    def _direct_sau_khi_cat(
        self, t_sim: float, cs: str, tb: tv.TauBay, da_xu_ly: set[str]
    ) -> bool:
        """Sau khi cắt: đẩy lộ điểm hoạt động TỚI điểm nhập lại. True = đã phát.

        CẮT KHÔNG ĐỦ, PHẢI ĐẨY `iactwp` NỮA. `Route.delwpt` chỉ tự `direct()`
        khi lộ điểm bị xoá ĐANG hoạt động; chuyến nào chưa tới nó thì `iactwp`
        giữ nguyên ở lộ điểm TRƯỚC đó — và lộ điểm trước đó có thể đã ở sau lưng.

        Đo 31/12/2026 trên `VVLT-WX-GATE-B`, cắt TEGAR xong mà không có bước
        này: 0/6 chuyến xuyên lõi nhưng **4/6 không bao giờ hạ cánh**, kẹt quay
        vòng ở 42–51 NM suốt hơn 4.000 giây với 134–143 lệnh `HDG` mỗi chiếc.
        `ghi_chu["tranh_sua"]` khai ``den: UNVOR``: vector đẩy tàu bay sang tây
        nam qua khỏi ổ mây, rồi mạch kéo nó quay về UNVOR ở đông bắc với ổ mây
        nằm giữa, nên hướng lệnh lật 201° → 26° → 173° → 26° mãi. Ping-pong
        giữa "về lộ điểm" và "tránh mây".

        GIỮ Ý ĐỊNH CHO TỚI KHI ENGINE NHẬN. Bộ giãn cách huấn lệnh có thể từ
        chối lệnh này vài lượt; xoá ý định ngay lần đầu là mất luôn. Chỉ xoá khi
        lộ điểm hoạt động ĐÚNG là điểm nhập lại, hoặc khi điểm đó đã biến khỏi
        mạch (tàu bay bay qua rồi).
        """
        ten = self._cat_cho_direct.get(cs)
        if not ten:
            return False
        ds = tb.ten_lo_diem()
        i = int(getattr(tb, "iactwp", -1))
        dang_nham = ds[i] if 0 <= i < len(ds) else ""
        if dang_nham == ten or ten not in ds:
            self._cat_cho_direct.pop(cs, None)
            return False
        ctl = self.ctl
        if not ctl.phat(
            t_sim, cs, "DIRECT", ten,
            f"M3-CB sau khi cắt lộ điểm trùm WX: bỏ qua {dang_nham or '?'} "
            f"(đã ở sau lưng) → nhập lại tại {ten}",
            nhan="WX_AVOID",
        ):
            return False
        ctl.tt(cs).ghi_chu["cat_direct"] = {
            "bo_qua": dang_nham, "toi": ten, "t": round(t_sim, 1),
        }
        da_xu_ly.add(cs)
        return True

    def _roi_vong_cho(
        self,
        t_sim: float,
        cs: str,
        c: Any,
        ten_if: str,
        tre: float,
        da_xu_ly: set[str],
    ) -> None:
        ctl = self.ctl
        ctl.cho.tra(cs)
        st = ctl.tt(cs)
        st.hdg_deg = None
        st.alt_ft = None
        if ctl.phat(
            t_sim,
            cs,
            "DIRECT",
            ten_if,
            f"M3-T3 rời vòng chờ {c.diem} (trễ còn {tre:+.0f}s), nhập mạch "
            f"IAF→IF tới {ten_if}",
        ):
            da_xu_ly.add(cs)
