"""Tránh vùng nguy hiểm cho tàu bay **ĐI** và **QUÁ CẢNH** (ngoài luồng ĐẾN).

VÌ SAO PHẢI CÓ MÔ-ĐUN RIÊNG
---------------------------
Lớp tránh sẵn có (`delay_tiers.TangDieuHanh._tranh_sua`) nằm TRONG vòng M3, mà
cả vòng M3 chỉ chạy trên tập do `AppController.chon_arr_cua()` lọc ra: tàu bay
**còn trên không, chưa chạm bánh, và có lộ điểm IF của đầu CHC đang dùng trên
mạch bay**. Tàu ĐI và tàu QUÁ CẢNH không thoả điều kiện thứ ba nên trước
30/12/2026 chúng **chưa bao giờ** được xét tránh ổ mây CB hay vùng P/R/D — đã
đo: 0 bản ghi `WX_AVOID`/`MIL_AVOID` cho chuyến không phải ARR.

Mô-đun này KHÔNG viết lại lớp cũ. Nó dùng đúng bộ giải hình học
(`reroute_solver.BoGiaiDinhTuyen.doan_bi_chan` / `.tranh_hinh_hoc`) và đúng sổ
vùng dùng chung (`hazard_manager.SoVungNguyHiem`); phần mới chỉ là **cách xác
định đoạn đường sắp bay** và **máy trạng thái vào/ra vòng tránh** cho tàu bay
không có IF làm mốc.

XÁC ĐỊNH "ĐOẠN ĐƯỜNG SẮP BAY" KHI KHÔNG CÓ IF — HAI NGUỒN, DÙNG CÓ ĐIỀU KIỆN
----------------------------------------------------------------------------
1. **Theo MẠCH BAY của chính tàu bay** (`doan_bi_chan`). Tàu ĐI có SID, tàu quá
   cảnh có đường bay ATS; cả hai đều là `Route` trong engine, nên hàm dò mạch
   sẵn có chạy được nguyên vẹn — nó không hề cần biết IF là gì, chỉ lần theo
   `lo_diem`/`iactwp`. Đây là nguồn CHÍNH.
2. **Chiếu theo hướng bay hiện tại** một quãng nhìn trước. Chỉ dùng khi tàu bay
   **không đang bám mạch** (`lnav` tắt, hoặc không có lộ điểm, hoặc `iactwp`
   ra ngoài dải). Đó đúng là lúc nguồn 1 trả lời sai câu hỏi: khi đang bị vector
   thì tàu bay KHÔNG bay về lộ điểm đang hoạt động, nên "chặng tới lộ điểm đó"
   không phải đường nó sắp bay.

   CẤM dùng phép chiếu khi `lnav` đang bật. Lý do đã ghi trong docstring của
   `doan_bi_chan`: đường thẳng theo hướng tức thời cắt những vùng mà mạch bay
   gấp khúc sẽ rẽ tránh trước khi tới — báo động giả. Khi bám mạch thì mạch mới
   là sự thật.

MÁY TRẠNG THÁI: VÀO VÒNG TRÁNH, VÀ **HAI** ĐƯỜNG RA
---------------------------------------------------
Chỉ có hai trạng thái cho mỗi tàu bay: *đang bám mạch* và *đang vòng tránh*.
Vào thì một đường, ra thì hai — và thiếu đường ra thứ hai là một lỗi đã ĐO ĐƯỢC,
không phải lo xa.

* bám mạch → vòng tránh: đoạn sắp bay bị chặn.
* vòng tránh → bám mạch, **đường 1 — `LNAV ON` trần**: toàn bộ phần mạch trong
  tầm nhìn đã thông VÀ hướng đang bay chiếu tới cũng thông.
* vòng tránh → bám mạch, **đường 2 — `DIRECT <đích> + LNAV ON`**: phần mạch
  phía trước VẪN còn chặng bị chặn, nhưng đoạn THẲNG từ đây tới đầu cuối chặng
  ấy đã thông — tức tàu bay đã vòng qua được chướng ngại và cắt thẳng vào mạch ở
  phía sau nó.

VÌ SAO PHẢI CÓ ĐƯỜNG 2 — ĐÃ ĐO 30/12/2026. Bản đầu chỉ có đường 1 và một vector
tiếp tuyến **không bao giờ gỡ được** chặng bị chặn: chặng đó nằm giữa hai lộ
điểm của mạch (`LOVBA → PTH`), nên nó còn bị chặn bất kể tàu bay đang ở đâu.
Đo trên kịch bản `VVLT-2CHUYEN-23R23L`, chuyến ĐI thật `HVN1231` (SID PTH 9M):
nhận `HDG 051` lúc t=1071 s rồi **giữ nguyên 051° tới hết lượt chạy**, trôi từ
18,5 NM ra 63 NM khỏi ổ mây và bay thẳng ra khỏi vùng trời — đúng hỏng hóc "LNAV
tắt, không ai dẫn, xa nhất 276 NM" mà `_nav_du_phong` đã bịt cho tàu ĐẾN.

Ngoài ra còn ba lớp chặn dao động:
 * cooldown 12 s mỗi tàu bay và hysteresis 5° của `dat_hdg` (có sẵn, không làm
   lại);
 * giữ hướng tránh tối thiểu :data:`GIU_TRANH_TOI_THIEU_S` trước khi được nhập
   lại — lớp chặn cho bẫy đã trả giá: `bs.stack.stack()` chỉ XẾP HÀNG, lệnh
   `HDG` thi hành ở `bs.sim.step()` kế tiếp, nên ngay sau khi phát thì tàu bay
   vẫn còn nguyên hướng cũ và mọi phép đo đọc ra trạng thái CŨ;
 * đường 2 còn phải thông **cả ở điểm sẽ tới sau** :data:`QUAY_VAO_S` **giây**,
   không chỉ ở đây. Lúc cắt vào mạch tàu bay còn phải quay, và trong lúc quay nó
   vẫn trôi theo hướng cũ; kiểm thêm ở điểm đó thì biên an toàn không bị chính
   cú quay ăn mòn. Đo được: thiếu phép kiểm này thì biên lúc cắt vào chỉ còn
   0,53 NM trên ngưỡng 13 NM.

`DIRECT` Ở ĐƯỜNG 2 CHỈ NHẢY **TỚI**, KHÔNG NHẢY NGƯỢC
-----------------------------------------------------
`<đích>` luôn là một lộ điểm CÒN Ở PHÍA TRƯỚC trên mạch (`da_qua()` chặn chiều
còn lại), nên `iactwp` chỉ tiến. Lỗi lõi đã biết — `Route.direct()` đặt `iactwp`
mà không đặt lại `bs.traf.actwp.swlastwp`, làm tàu bay lành lặn bị XOÁ giữa
đường — chỉ nổ khi nhảy NGƯỢC chỉ số. Dù vậy vẫn đi qua đúng đường đã vá:
`command_gate.dong_bo_co_waypoint_cuoi()` chạy ở đầu MỖI tick của
`AppController.tick`, tức sau khi `DIRECT` (xếp hàng ở tick này) thực sự thi
hành ở bước mô phỏng kế tiếp. KHÔNG vá ngay sau khi phát lệnh — đã đo: làm vậy
là đọc chỉ số CŨ rồi ghi lại đúng giá trị sai.

TC-20 — ÁP ĐÚNG PHẠM VI CỦA NÓ
-------------------------------
Luật cứng TC-20 ("chỉ vector về phía NAM trục tim CHC LT kéo dài") là luật của
**khu vực tiếp cận** LT. Áp nó cho tàu ĐI vừa rời đầu 23R thì vừa vô nghĩa vừa
có hại: sau ngưỡng, thành phần pháp tuyến của trục kéo dài tiến về 0 (điểm nằm
gần đúng trên trục kéo dài **ngược**), nên `lech_nam_nm` ra số gần 0 rồi đổi dấu
theo nhiễu — phép kiểm trở thành ngẫu nhiên. Nên bộ lọc hướng
`AppController.huong_an_toan` chỉ được áp khi tàu bay **đang ở phía tiếp cận**
của ngưỡng (xem :func:`trong_khu_tiep_can`). Ngoài phạm vi đó không có TC-20 —
đúng như chú thích `PHAM_VI_TRUC_NM` trong `tests/test_webfts_atc_control.py`
("Ngoài đó là STAR dưới quyền TMC/ACC").

GIỮ NGUYÊN HÀNH VI CHO TÀU ĐẾN
-------------------------------
`chay()` nhận tập callsign của luồng ĐẾN và **bỏ qua trọn vẹn** những chiếc đó.
Mô-đun chạy SAU toàn bộ M1–M5 trong `AppController.tick`, nên không một quyết
định nào của luồng đến đổi vì nó.
"""

from __future__ import annotations

from typing import Any

from . import traffic_view as tv
from .airport_model import phuong_vi_deg
from .control_params import GS_TOI_THIEU_KT, KHONG_VECTOR_TRONG_NM

# `_diem_cach` là hàm chiếu phẳng dùng chung của gói (cùng phép chiếu với mọi
# phép đo hình học vùng). Nhập thẳng thay vì chép lại công thức: chép là có hai
# nguồn sự thật, và sai lệch giữa chúng sẽ hiện ra dưới dạng "tránh hụt vài
# phần mười NM" — đúng loại lỗi khó lần nhất.
from .hazard_manager import LOAI_CB, _diem_cach
from .reroute_solver import (
    TAM_NHIN_MACH_NM,
    loai_vung_chan,
    ly_do_sua,
    nhan_cua,
)

#: Tầm nhìn trước khi dò MẠCH BAY. Dùng lại đúng trị số của lớp tránh tàu ĐẾN
#: (`reroute_solver.TAM_NHIN_MACH_NM` = 80 NM) để hai lớp không phản ứng ở hai
#: cự ly khác nhau với cùng một ổ mây.
NHIN_TRUOC_MACH_NM = TAM_NHIN_MACH_NM

#: Tầm nhìn trước của phép CHIẾU THEO HƯỚNG, tính bằng THỜI GIAN rồi mới quy ra
#: cự ly theo tốc độ đối đất thật.
#:
#: SUY ĐOÁN — KHÔNG CÓ QUY ĐỊNH LÀM CĂN CỨ. Hồ sơ V4.1 và AIP không quy định tầm
#: nhìn trước cho việc tránh thời tiết. Chọn theo thời gian chứ không theo cự ly
#: cố định vì một chiếc tuần tự 480 kt và một chiếc 250 kt cần quãng chuẩn bị
#: khác hẳn nhau; 300 s (5 phút) là mốc dò xung đột đường dài thông dụng, và ở
#: 480 kt nó ra 40 NM — vẫn trong tầm 80 NM của phép dò mạch nên hai nguồn không
#: mâu thuẫn nhau.
NHIN_TRUOC_S = 300.0

#: Chặn trên/dưới cho quãng chiếu, để tốc độ bất thường không sinh quãng vô lý.
NHIN_TRUOC_CHIEU_TOI_THIEU_NM = 10.0
NHIN_TRUOC_CHIEU_TOI_DA_NM = TAM_NHIN_MACH_NM

#: Số bậc NỚI quãng chiếu khi ĐIỂM ĐÍCH ẢO rơi vào trong vùng, và hệ số mỗi bậc.
#:
#: VÌ SAO CẦN — ĐÃ ĐO khi dựng bài kiểm 30/12/2026. Tàu bay không có lộ trình thì
#: đích giao cho bộ giải là điểm chiếu theo vệt bay. Nếu điểm đó rơi đúng vào
#: trong ổ mây + biên đệm thì `tranh_hinh_hoc` coi là "đích nằm TRONG vùng" và từ
#: chối dựng vòng tránh (đúng luật của nó: mọi đỉnh vòng tránh đều hỏng ở chặng
#: cuối) — hậu quả là chiếc KHÔNG có lộ trình thì không bao giờ được tránh. Đo
#: được: quãng chiếu 33,3 NM xuất phát từ điểm cách tâm 23,6 NM rơi vào 9,7 NM,
#: tức trong biên đệm 13 NM.
#:
#: Nới đích ảo KHÔNG nới tầm phát hiện: hai thứ tách riêng (xem
#: :meth:`BoTranhVungNgoaiLuongDen.diem_chieu` cho tầm phát hiện và
#: :meth:`diem_dich_chieu` cho đích ảo).
SO_BAC_NOI_CHIEU = 8
HE_SO_NOI_CHIEU = 1.5

#: Dưới mực này thì KHÔNG can thiệp — tàu ĐI vừa rời đường CHC còn đang leo.
#:
#: SUY ĐOÁN — KHÔNG CÓ QUY ĐỊNH LÀM CĂN CỨ. Kho dữ liệu của dự án không có mực
#: bay vector tối thiểu (MVA) cho khu vực TSN/LT, mà ICAO Doc 8168 chỉ nói
#: "không bắt đầu dẫn dắt dưới MVA" chứ không cho con số. Lấy 3000 ft AMSL vì đó
#: đúng bằng mực tại IF 23R của chính hồ sơ V4.1 (Bảng 42a: `LT754 3000`) — mực
#: thấp nhất mà hồ sơ còn cho phép dẫn dắt ngang. Hệ quả nếu chọn sai: ổ mây có
#: sàn dưới 3000 ft nằm ngay sau đầu CHC sẽ không được tránh; đó là lỗi THIẾT KẾ
#: KỊCH BẢN (cùng lập luận đã ghi cho `KHONG_VECTOR_TRONG_NM` ở lớp tàu ĐẾN).
ALT_CAN_THIEP_TOI_THIEU_FT = 3000.0

#: Bán kính coi là "khu vực tiếp cận" khi xét TC-20. Lấy đúng trị số đã ghi và
#: giải thích ở `tests/test_webfts_atc_control.PHAM_VI_TRUC_NM` (40 NM, vì cửa
#: vào LT-GA01 TEGAR cách ngưỡng 23R 36,5 NM). Để hai bên không lệch nhau thì
#: phép kiểm TC-20 của test và bộ lọc hướng ở đây phải cùng một phạm vi.
BAN_KINH_TC20_NM = 40.0

#: Giữ hướng tránh tối thiểu bao lâu trước khi được phép nhập lại mạch (giây).
#:
#: SUY ĐOÁN — KHÔNG CÓ QUY ĐỊNH LÀM CĂN CỨ. Chọn 30 s vì ở tốc độ quay chuẩn
#: 3°/s của ICAO Doc 8168, một vòng quay 90° mất 30 s: dưới mốc đó thì tàu bay
#: còn chưa quay xong hướng vừa cấp, và mọi phép đo "đã thoát vùng chưa" đọc ra
#: trạng thái của hướng CŨ.
GIU_TRANH_TOI_THIEU_S = 30.0

#: Tầm kiểm THÊM khi cắt thẳng vào mạch ở đường ra số 2 (giây). Xem lớp chặn
#: dao động thứ ba ở đầu tệp.
#:
#: SUY ĐOÁN — KHÔNG CÓ QUY ĐỊNH LÀM CĂN CỨ. Lấy 60 s vì ở tốc độ quay chuẩn
#: 3°/s (ICAO Doc 8168) thì 60 s đủ quay 180°, tức cận TRÊN của mọi cú quay cắt
#: vào mạch — không cú quay nào tốn hơn thế.
QUAY_VAO_S = 60.0

#: Ngưỡng tốc độ lên cao coi là "đang leo" và bán kính coi là "quanh sân" — CHỈ
#: dùng để ĐẶT TÊN vai trò trong câu lý do và trong ghi chú chẩn đoán.
#:
#: Gán nhãn sai KHÔNG đổi được hành vi: không một nhánh quyết định nào trong
#: mô-đun này đọc `vai_tro`. Cố ý như vậy — plugin không có nguồn nào nói chắc
#: một chuyến là ĐI hay QUÁ CẢNH (`flight_state.Loai.DEP` chưa bao giờ được bộ
#: điều hành gán; nó chỉ tạo state `Loai.ARR`), nên mọi suy đoán về vai trò phải
#: nằm ngoài đường quyết định.
LEO_FPM = 300.0
GAN_SAN_NM = 60.0


def trong_khu_tiep_can(truc: tv.TrucCHC, lat: float, lon: float) -> bool:
    """Điểm có nằm trong khu vực tiếp cận của đầu CHC đang dùng không?

    Hai điều kiện: trong :data:`BAN_KINH_TC20_NM`, **và** ở phía tàu bay đến
    (phương vị từ ngưỡng lệch không quá 90° so với trục kéo dài). Vế thứ hai mới
    là vế quan trọng — xem phần TC-20 ở đầu tệp.
    """
    if truc.cu_ly_toi_nguong_nm(lat, lon) > BAN_KINH_TC20_NM:
        return False
    brg = phuong_vi_deg(truc.lat, truc.lon, lat, lon)
    return tv.lech_goc(brg, truc.truc_ra_deg) <= 90.0


class BoTranhVungNgoaiLuongDen:
    """Lớp tránh vùng cho tàu ĐI / QUÁ CẢNH. Trộn vào `AppController` qua `ctl`."""

    def __init__(self, ctl: Any) -> None:
        self.ctl = ctl
        #: callsign -> ``{"t0", "ten_den", "nguon", "vung"}`` của đợt vòng tránh
        #: hiện hành. `ten_den` là ĐÍCH NHẬP LẠI — phải nhớ, vì đường ra số 2 cần
        #: biết cắt thẳng vào đâu, mà lúc đó phép dò mạch có thể đã chỉ sang một
        #: chặng khác.
        self._dang_tranh: dict[str, dict[str, Any]] = {}
        #: Đếm tích luỹ cho `VATC_STATUS` / báo cáo. Không dùng để quyết định.
        self.so_lan_tranh = 0
        self.so_lan_nhap_lai = 0

    # -- vòng đời ---------------------------------------------------------
    def xoa_sach(self) -> None:
        self._dang_tranh.clear()
        self.so_lan_tranh = 0
        self.so_lan_nhap_lai = 0

    def quen(self, callsign: str) -> None:
        self._dang_tranh.pop((callsign or "").upper(), None)

    def dang_tranh(self, callsign: str) -> bool:
        return (callsign or "").upper() in self._dang_tranh

    # -- hình học đoạn sắp bay -------------------------------------------
    @staticmethod
    def _bam_mach(tb: tv.TauBay) -> bool:
        """Tàu bay có đang thực sự bám mạch bay của chính nó không?"""
        return bool(
            tb.lnav and tb.lo_diem and 0 <= tb.iactwp < len(tb.lo_diem)
        )

    @staticmethod
    def quang_chieu_nm(tb: tv.TauBay) -> float:
        """Quãng chiếu theo hướng hiện tại, quy từ :data:`NHIN_TRUOC_S`."""
        gs = max(float(tb.gs_kt), GS_TOI_THIEU_KT)
        return min(
            NHIN_TRUOC_CHIEU_TOI_DA_NM,
            max(NHIN_TRUOC_CHIEU_TOI_THIEU_NM, gs * NHIN_TRUOC_S / 3600.0),
        )

    @staticmethod
    def _vet_deg(tb: tv.TauBay) -> float:
        """Vệt bay THẬT (`trk`), không phải hướng mũi.

        Gió ngang làm mũi và vệt lệch nhau vài độ; thứ đâm vào ổ mây là vệt.
        """
        return float(tb.trk_deg if tb.trk_deg else tb.hdg_deg)

    def diem_chieu(self, tb: tv.TauBay) -> tuple[float, float]:
        """Điểm cuối của đoạn chiếu — TẦM PHÁT HIỆN, không phải đích ảo."""
        return _diem_cach(tb.lat, tb.lon, self._vet_deg(tb), self.quang_chieu_nm(tb))

    def diem_dich_chieu(self, tb: tv.TauBay) -> tuple[float, float]:
        """ĐÍCH ẢO giao cho bộ giải: điểm chiếu, nới cho tới khi RA KHỎI mọi vùng.

        Vì sao phải nới — xem :data:`SO_BAC_NOI_CHIEU`. Hết bậc mà vẫn trong vùng
        thì trả bậc cuối: lúc đó `tranh_hinh_hoc` ghi `dau_cuoi_trong_vung` và
        bên gọi nói rõ "đích nằm trong vùng", vẫn hơn là im lặng.
        """
        so = getattr(self.ctl, "vung_nguy_hiem", None)
        trk = self._vet_deg(tb)
        alt = float(tb.alt_ft)
        q = self.quang_chieu_nm(tb)
        p = _diem_cach(tb.lat, tb.lon, trk, q)
        if so is None:
            return p
        for _ in range(SO_BAC_NOI_CHIEU):
            if not so.vung_chua_diem(p[0], p[1], alt):
                return p
            q *= HE_SO_NOI_CHIEU
            p = _diem_cach(tb.lat, tb.lon, trk, q)
        return p

    def huong_chieu_thong(self, tb: tv.TauBay) -> bool:
        """Đoạn chiếu theo vệt bay hiện tại có thông không?"""
        so = getattr(self.ctl, "vung_nguy_hiem", None)
        if so is None:
            return True
        b = self.diem_chieu(tb)
        return so.duong_thong(tb.lat, tb.lon, b[0], b[1], float(tb.alt_ft))

    def doan_sap_bay_bi_chan(
        self, tb: tv.TauBay
    ) -> tuple[float, float, str, str] | None:
        """Đoạn sắp bay đang bị chặn: ``(lat, lon, tên_đích, nguồn)`` hoặc None.

        ``nguồn`` là ``"mach"`` hay ``"chieu"`` — chỉ để ghi chẩn đoán, nhưng nó
        là thứ phân biệt được "mạch bay đâm vào vùng" với "đang bị vector trôi
        vào vùng", hai việc phải đọc ra khác nhau trong nhật ký.
        """
        g = getattr(self.ctl, "tranh_sua", None)
        if g is None:
            return None
        chan = g.doan_bi_chan(tb, NHIN_TRUOC_MACH_NM)
        if self._bam_mach(tb):
            # Đang bám mạch: mạch là sự thật duy nhất. Không chiếu theo hướng.
            if chan is None:
                return None
            return (chan[0], chan[1], chan[2], "mach")
        # KHÔNG bám mạch (đang vector, hoặc không có lộ trình dùng được): đường
        # tàu bay thật sự sắp bay là đoạn chiếu theo vệt. Đích giao cho bộ giải
        # là `diem_dich_chieu` (đã nới ra khỏi vùng) chứ KHÔNG phải `diem_chieu`.
        if not self.huong_chieu_thong(tb):
            b = self.diem_dich_chieu(tb)
            return (b[0], b[1], f"điểm chiếu {self.quang_chieu_nm(tb):.0f} NM", "chieu")
        # Hướng đang bay thì thông, nhưng phần mạch phía trước còn bị chặn: KHÔNG
        # coi là bị chặn (không phát lệnh mới), mà cũng KHÔNG tự cho nhập lại —
        # phần đó do `_xet_nhap_lai` quyết, nó hỏi lại chính `doan_bi_chan`.
        return None

    def _xet_nhap_lai(
        self, t_sim: float, cs: str, tb: tv.TauBay, st: Any
    ) -> bool:
        """Hai đường ra khỏi vòng tránh. True = đã phát lệnh nhập lại.

        Xem "MÁY TRẠNG THÁI: VÀO VÒNG TRÁNH, VÀ **HAI** ĐƯỜNG RA" ở đầu tệp.
        """
        muc = self._dang_tranh.get(cs)
        if muc is None:
            return False
        if (t_sim - float(muc["t0"])) < GIU_TRANH_TOI_THIEU_S:
            return False
        if not self.huong_chieu_thong(tb):
            return False                     # hướng đang bay còn đâm vào vùng
        g = getattr(self.ctl, "tranh_sua", None)
        if g is None or g.doan_bi_chan(tb, NHIN_TRUOC_MACH_NM) is None:
            # ĐƯỜNG 1 — cả phần mạch trong tầm nhìn đã thông.
            return self._nhap_lai_lnav(t_sim, cs, st, muc)
        # ĐƯỜNG 2 — còn chặng bị chặn phía trước, nhưng có thể đã vòng qua được.
        ten = str(muc.get("ten_den") or "")
        if not ten or tb.chi_so_lo_diem(ten) < 0 or tb.da_qua(ten):
            return False
        w = tb.lo_diem[tb.chi_so_lo_diem(ten)]
        if not self._cat_vao_duoc(tb, float(w[1]), float(w[2])):
            return False
        return self._nhap_lai_direct(t_sim, cs, st, muc, ten)

    def _cat_vao_duoc(self, tb: tv.TauBay, lat: float, lon: float) -> bool:
        """Cắt thẳng từ đây vào ``(lat, lon)`` có thông không — kể cả sau cú quay?

        Hai phép kiểm, cùng một câu hỏi ở hai thời điểm: từ VỊ TRÍ HIỆN TẠI, và
        từ vị trí sau :data:`QUAY_VAO_S` giây giữ nguyên hướng. Vế thứ hai là lớp
        chặn dao động thứ ba — xem đầu tệp.
        """
        so = getattr(self.ctl, "vung_nguy_hiem", None)
        if so is None:
            return True
        alt = float(tb.alt_ft)
        if not so.duong_thong(tb.lat, tb.lon, lat, lon, alt):
            return False
        gs = max(float(tb.gs_kt), GS_TOI_THIEU_KT)
        sau = _diem_cach(
            tb.lat, tb.lon, self._vet_deg(tb), gs * QUAY_VAO_S / 3600.0
        )
        return so.duong_thong(sau[0], sau[1], lat, lon, alt)

    # -- vai trò (chỉ để ghi) ---------------------------------------------
    @staticmethod
    def vai_tro(tb: tv.TauBay, d_thr_nm: float | None) -> str:
        """``"ĐI"`` hay ``"QUÁ CẢNH"`` — NHÃN, không phải đầu vào quyết định."""
        if (
            d_thr_nm is not None
            and d_thr_nm <= GAN_SAN_NM
            and float(tb.vs_fpm) >= LEO_FPM
        ):
            return "ĐI"
        return "QUÁ CẢNH"

    # -- vòng chính -------------------------------------------------------
    def chay(
        self,
        t_sim: float,
        anh: dict[str, tv.TauBay],
        luong_den: set[str],
        da_xu_ly: set[str],
    ) -> int:
        """Quét mọi tàu bay NGOÀI luồng đến. Trả số lệnh tránh/nhập lại đã phát.

        ``luong_den`` là tập callsign mà M1–M5 đã nhận; mô-đun này không đụng tới
        chúng, kể cả khi chúng đang bị chặn — lớp `delay_tiers._tranh_sua` là
        chủ của những chiếc đó.
        """
        ctl = self.ctl
        so = getattr(ctl, "vung_nguy_hiem", None)
        # Dọn state của chiếc đã rời mô phỏng hoặc vừa chuyển sang luồng đến.
        for cs in list(self._dang_tranh):
            if cs not in anh or cs in luong_den:
                self._dang_tranh.pop(cs, None)
        if so is None or not so.vung_bat():
            return 0                         # không vùng nào bật -> khỏi quét
        truc = ctl.truc()
        n = 0
        for cs, tb in anh.items():
            if cs in luong_den or cs in da_xu_ly or tb.tren_mat_dat:
                continue
            if ctl.cho.dang_cho(cs):
                continue                     # không bao giờ xảy ra, nhưng rẻ
            if self._mot_chiec(t_sim, cs, tb, truc, da_xu_ly):
                n += 1
        return n

    def _mot_chiec(
        self,
        t_sim: float,
        cs: str,
        tb: tv.TauBay,
        truc: tv.TrucCHC | None,
        da_xu_ly: set[str],
    ) -> bool:
        """Xử lý MỘT tàu bay. True = đã phát một lệnh (tránh hoặc nhập lại)."""
        ctl = self.ctl
        st = ctl.tt(cs)
        d_thr = (
            truc.cu_ly_toi_nguong_nm(tb.lat, tb.lon) if truc is not None else None
        )
        chan = self.doan_sap_bay_bi_chan(tb)

        # XÉT NHẬP LẠI TRƯỚC, và trước cả hai cổng chặn độ cao/cự ly: một chiếc
        # đang vòng tránh mà bay vào trong 12 NM hoặc tụt xuống dưới mực can
        # thiệp thì VẪN phải được trả về mạch, nếu không nó giữ hướng vector mãi
        # mãi. Đường ra số 2 còn phải chạy được ngay cả khi `chan` vẫn khác None
        # — đó chính là trường hợp chặng bị chặn nằm giữa hai lộ điểm phía trước.
        if cs in self._dang_tranh and self._xet_nhap_lai(t_sim, cs, tb, st):
            return True
        if chan is None:
            return False

        den_lat, den_lon, ten_den, nguon = chan

        # CỔNG 1 — độ cao. Tàu ĐI vừa rời đường CHC còn đang leo thì không bẻ.
        if float(tb.alt_ft) < ALT_CAN_THIEP_TOI_THIEU_FT:
            st.ghi_chu["tranh_di_bo_qua"] = (
                f"đoạn sắp bay ({nguon}) bị chặn tới {ten_den} nhưng mới ở "
                f"{tb.alt_ft:.0f} ft, dưới mực can thiệp "
                f"{ALT_CAN_THIEP_TOI_THIEU_FT:.0f} ft — chưa dẫn dắt ngang"
            )
            return False

        # CỔNG 2 — cự ly tới ngưỡng. Dùng lại đúng `KHONG_VECTOR_TRONG_NM` của
        # lớp tàu ĐẾN: trong bán kính đó dự án đã chốt là KHÔNG vector, và
        # `huong_an_toan` cũng bác vô điều kiện. Vùng chắn ngay đó là lỗi thiết
        # kế kịch bản, không phải thứ vector chiến thuật gỡ được.
        if d_thr is not None and d_thr <= KHONG_VECTOR_TRONG_NM:
            st.ghi_chu["tranh_di_bo_qua"] = (
                f"đoạn sắp bay ({nguon}) bị chặn tới {ten_den} nhưng còn "
                f"{d_thr:.1f} NM tới ngưỡng {truc.ten if truc else ''}, trong "
                f"{KHONG_VECTOR_TRONG_NM:g} NM — KHÔNG vector, xem lại kịch bản"
            )
            return False

        so = ctl.vung_nguy_hiem
        # CHƯA TỚI LÚC — phân biệt cho bằng được với "không dựng được vòng tránh".
        # Chặng bị chặn có thể nằm GIỮA hai lộ điểm phía trước (`A → B`) trong khi
        # đoạn THẲNG từ đây tới `B` vẫn còn thông. Lúc đó `tranh_hinh_hoc` trả
        # None vì đúng nghĩa "đoạn đã thông", và nếu gộp vào nhánh thất bại thì
        # nhật ký nói sai hẳn bản chất. Không phát lệnh ở đây là CÓ CHỦ Ý: tàu bay
        # chưa cam kết vào chặng bị chặn, và khi nó tới gần thì đoạn thẳng tới `B`
        # sẽ bị chặn và vòng tránh được dựng đúng lúc.
        if so is not None and so.duong_thong(
            tb.lat, tb.lon, den_lat, den_lon, float(tb.alt_ft)
        ):
            st.ghi_chu["tranh_di_bo_qua"] = (
                f"chặng {nguon} phía trước bị chặn tới {ten_den}, nhưng đoạn "
                "thẳng từ đây tới đó còn thông — chưa cần vector, chờ tới lúc"
            )
            return False

        g = ctl.tranh_sua
        ap_tc20 = (
            truc is not None and trong_khu_tiep_can(truc, tb.lat, tb.lon)
        )
        pa = g.tranh_hinh_hoc(
            tb, den_lat, den_lon,
            truc=None, giu_phia_nam=False,
            ten_nhap_lai=ten_den,
            cho_phep_hdg=(
                (lambda h: ctl.huong_an_toan(truc, tb, h)) if ap_tc20 else None
            ),
        )
        if pa is None:
            kep = g.dau_cuoi_trong_vung
            if kep:
                st.ghi_chu["tranh_di_bo_qua"] = (
                    f"đích {ten_den} hoặc vị trí hiện tại NẰM TRONG vùng "
                    f"{'+'.join(kep.get('cuoi') or kep.get('dau') or [])} — xung "
                    "đột mạch bay/vùng trời, vector không gỡ được"
                )
            else:
                st.ghi_chu["tranh_di_bo_qua"] = (
                    f"đoạn sắp bay ({nguon}) bị chặn tới {ten_den} nhưng không "
                    "có vòng tránh một điểm nào vừa thoát vùng vừa qua được "
                    + ("TC-20" if ap_tc20 else "hình học vùng")
                )
            return False

        loai = loai_vung_chan(so, pa.ma_vung_chan)
        nhan = nhan_cua(so, pa.ma_vung_chan)
        vai = self.vai_tro(tb, d_thr)
        tien_to = ("DEP" if vai == "ĐI" else "OVF") + (
            "-CB" if loai == LOAI_CB else "-SUA"
        )
        # Dựng câu lý do bằng `ly_do_sua(..., loai=...)` chứ KHÔNG dùng
        # `pa.ly_do`: `TranhHinhHoc` không mang theo loại vùng nên thuộc tính đó
        # luôn ghi từ khoá `SUA`, và một lần tránh MÂY mang nhãn `WX_AVOID` lại
        # có câu lý do nói `SUA` thì bên tiêu thụ nào ghép `lệnh + lý do` mà bỏ
        # nhãn sẽ đếm vào `MILITARY_COORD`. Đúng kiểu hỏng im lặng.
        ly_do = ly_do_sua(
            "+".join(pa.ma_vung_chan),
            f"vòng tiếp tuyến hướng {pa.hdg_deg:.0f}°, dài thêm "
            f"{pa.them_nm:.1f} NM, nhập lại tại {ten_den}",
            loai=loai,
        )
        if ctl.dat_hdg(
            t_sim, cs, pa.hdg_deg, f"{tien_to} tàu bay {vai}: {ly_do}", nhan=nhan
        ):
            st.dang_vector = True
            st.t_vector_s = t_sim
            st.ghi_chu.pop("tranh_di_bo_qua", None)
            st.ghi_chu["tranh_di"] = {
                "vung": list(pa.ma_vung_chan),
                "den": ten_den,
                "nguon": nguon,
                "vai_tro": vai,
                "them_nm": round(pa.them_nm, 2),
            }
            self._ghi_dang_tranh(cs, t_sim, ten_den, nguon, pa.ma_vung_chan, nhan)
            self.so_lan_tranh += 1
            da_xu_ly.add(cs)
            return True
        # Hysteresis/cooldown nuốt lệnh: vẫn ghi nhận là ĐANG vòng tránh, nếu
        # không thì `_xet_nhap_lai` sẽ không bao giờ có mốc thời gian để đếm.
        if st.dang_vector:
            self._ghi_dang_tranh(cs, t_sim, ten_den, nguon, pa.ma_vung_chan, nhan)
            da_xu_ly.add(cs)
        return False

    def _ghi_dang_tranh(
        self, cs: str, t_sim: float, ten_den: str, nguon: str,
        vung: tuple[str, ...], nhan: str = "",
    ) -> None:
        """Ghi/cập nhật state đợt vòng tránh. `t0` KHÔNG bị đặt lại khi cập nhật.

        Giữ `t0` của lần ĐẦU có chủ ý: nếu mỗi lần tinh chỉnh hướng lại dời mốc
        thì :data:`GIU_TRANH_TOI_THIEU_S` không bao giờ đếm đủ và tàu bay không
        bao giờ được nhập lại mạch.
        """
        muc = self._dang_tranh.setdefault(cs, {"t0": t_sim})
        muc["ten_den"] = ten_den
        muc["nguon"] = nguon
        muc["vung"] = list(vung)
        # Nhớ cả NHÃN: lệnh nhập lại mạch (`DIRECT`/`LNAV`) là phần sau của cùng
        # một quyết định tránh vùng. Không mang nhãn thì ATWI đếm nó vào
        # `VECTOR_OR_DIRECT` và một đợt tránh thời tiết bị xé làm hai mã.
        muc["nhan"] = nhan

    def _nhap_lai_lnav(
        self, t_sim: float, cs: str, st: Any, muc: dict[str, Any]
    ) -> bool:
        """ĐƯỜNG RA 1 — `LNAV ON` trần, không đụng `iactwp`."""
        if not self.ctl.phat(
            t_sim, cs, "LNAV", "ON",
            "Đã thoát vùng: cả hướng đang bay lẫn phần mạch phía trước đều "
            "thông — trả tàu bay về mạch bay của chính nó (vừa vòng tránh "
            f"{'+'.join(muc.get('vung') or []) or 'vùng'})",
            nhan=str(muc.get("nhan") or ""),
        ):
            return False
        self._xong(t_sim, cs, st, muc, "LNAV")
        return True

    def _nhap_lai_direct(
        self, t_sim: float, cs: str, st: Any, muc: dict[str, Any], ten: str
    ) -> bool:
        """ĐƯỜNG RA 2 — `DIRECT <đích> + LNAV ON`, cắt thẳng vào mạch phía sau vùng."""
        if not self.ctl.gui_direct_lnav(
            t_sim, cs, ten,
            f"Đã vòng qua {'+'.join(muc.get('vung') or []) or 'vùng'}: đoạn thẳng "
            f"tới {ten} đã thông (kể cả sau {QUAY_VAO_S:.0f} s quay vào) — cắt "
            "thẳng vào mạch ở phía sau vùng thay vì bám lại chặng còn bị chặn",
            nhan=str(muc.get("nhan") or ""),
        ):
            return False
        self._xong(t_sim, cs, st, muc, f"DIRECT {ten}")
        return True

    def _xong(
        self, t_sim: float, cs: str, st: Any, muc: dict[str, Any], cach: str
    ) -> None:
        st.hdg_deg = None
        st.dang_vector = False
        st.ghi_chu.pop("tranh_di", None)
        st.ghi_chu.pop("tranh_di_bo_qua", None)
        st.ghi_chu["tranh_di_xong"] = {
            "t_s": round(t_sim, 1), "vung": muc.get("vung") or [], "cach": cach,
        }
        self._dang_tranh.pop(cs, None)
        self.so_lan_nhap_lai += 1

    # -- báo cáo ----------------------------------------------------------
    def tom_tat(self) -> list[str]:
        """Dòng cho `VATC_STATUS`. Rỗng khi chưa có đợt vòng tránh nào."""
        if not (self.so_lan_tranh or self._dang_tranh):
            return []
        dong = [
            f"Tránh vùng ngoài luồng đến: {self.so_lan_tranh} lệnh, "
            f"{self.so_lan_nhap_lai} lần nhập lại mạch"
        ]
        if self._dang_tranh:
            dong.append("  đang vòng tránh: " + ", ".join(sorted(self._dang_tranh)))
        return dong
