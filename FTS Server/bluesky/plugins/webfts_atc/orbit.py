"""M3 tầng 3 — Orbit 360° tại chỗ để hấp thụ trễ 160–260 s.

VÌ SAO CÓ TẦNG NÀY
------------------
Trước 28/12/2026 chỉ có ba tầng: `SPD` → vector → vòng chờ. Khoảng trễ
160–260 s rơi vào khe giữa hai thái cực: vector phải kéo dài đường bay rất xa
mới hấp thụ nổi (và ở Long Thành thì TC-20 cấm lệch lên phía Bắc trục, nên
không phải lúc nào cũng còn chỗ), còn đưa vào vòng chờ là quá tay — tàu bay
phải rời mạch tiếp cận, hạ xuống tầng chờ rồi leo lại.

Một vòng 360° tại chỗ ở tốc độ tiếp cận hấp thụ đúng **khoảng 2 phút** mà
không rời vị trí quá 2 NM. Đó là công cụ vừa vặn cho khe đó.

QUAY BẰNG CHUỖI `HDG`, KHÔNG CÓ LỆNH ORBIT
-------------------------------------------
Engine không có lệnh orbit. Vòng được dựng bằng 4 bước `HDG` 90°, mỗi bước
chờ cho tới khi tàu bay thật sự đạt hướng rồi mới cấp bước kế. Cách này giữ
đúng hai điều đề bài đòi: tàu bay bay theo động lực học BADA/OpenAP (không sửa
`lat/lon`), và mọi bước đều đi qua cổng phát huấn lệnh nên chịu đủ cooldown,
hysteresis, hạn mức lệnh/tick.

BÁN KÍNH VÒNG — SUY TỪ TỐC ĐỘ, KHÔNG GÕ TAY
--------------------------------------------
Vòng chuẩn (standard rate) là 3°/s, tức 360° hết 120 s. Chu vi = GS × 120/3600
hải lý, nên bán kính = GS / (60·π) ≈ GS / 188,5. Ở 180–210 kt ra **0,95–1,11
NM**. Dùng công thức thay vì hằng số để khi tốc độ khác đi thì phép kiểm an
toàn vẫn đúng.

BỐN HÀNG RÀO TRƯỚC KHI VÒNG
----------------------------
Thiếu bất kỳ cái nào cũng là dẫn tàu bay vào chỗ không nên vào:
 1. Khoảng trống ngang ≥ 5 NM với tàu bay cùng tầng (chênh cao < 1000 ft).
 2. Cả đường tròn (không chỉ tâm) nằm ngoài mọi vùng `P/R/D` đang bật.
 3. Cả đường tròn nằm ngoài mọi ổ mây CB đang có.
 4. TC-20: ở Long Thành, cả đường tròn phải nằm phía Nam trục tim kéo dài.

Hàng rào 2 và 3 hỏi cùng một sổ `hazard_manager` nên khe hẹp giữa một ổ mây và
một vùng cấm tự động bị coi là bịt — xem docstring của mô-đun đó.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

from . import traffic_view as tv
from .airport_model import cu_ly_nm

#: Góc mỗi bước quay (độ). 90° × 4 bước = 360°.
#:
#: Đề bài cho dải 90–120°. Chọn 90 vì 360 chia hết cho nó: với 120° thì 3 bước
#: là đủ vòng, nhưng sai số bám hướng của từng bước cộng dồn trên ít bước hơn
#: nên vòng méo rõ hơn. 4 bước cũng cho 4 cơ hội kiểm lại an toàn giữa chừng.
GOC_MOI_BUOC_DEG = 90.0

#: Sai số bám hướng coi là "đã đạt" để sang bước kế (độ).
#:
#: Không lấy nhỏ hơn: hysteresis của cổng phát huấn lệnh là 5°, nên ngưỡng dưới
#: 5° sẽ khiến bước kế bị chính cổng đó chặn và vòng đứng im.
DUNG_SAI_BUOC_DEG = 8.0

#: Trần thời gian cho MỘT bước (giây). Quá mốc này coi như bám hướng hỏng và
#: thoát vòng về LNAV, thay vì treo tàu bay vô hạn.
HET_HAN_BUOC_S = 75.0

#: Khoảng trống ngang tối thiểu với tàu bay cùng tầng trước khi được vòng (NM).
TRONG_NGANG_TOI_THIEU_NM = 5.0

#: Chênh cao coi là "cùng tầng" (ft).
CUNG_TANG_FT = 1000.0

#: Biên an toàn cộng thêm vào bán kính khi kiểm vùng nguy hiểm (NM).
BIEN_VONG_NM = 1.0

#: Số tàu bay cùng nhánh mà từ đó Orbit không còn phù hợp → vào thẳng vòng chờ.
#: Đề bài Milestone 2: ">= 2 tàu tồn trên cùng nhánh".
TON_CUNG_NHANH_VAO_CHO = 2

NHAN = "ORBIT"


def ban_kinh_nm(gs_kt: float) -> float:
    """Bán kính vòng chuẩn 3°/s ở tốc độ đối đất cho trước."""
    return max(0.3, float(gs_kt) / (60.0 * math.pi))


def _diem_cach(lat: float, lon: float, phuong_vi_deg_: float, cu_ly: float
               ) -> tuple[float, float]:
    """Điểm cách (lat, lon) một cự ly NM theo phương vị cho trước."""
    d = math.radians(phuong_vi_deg_)
    dlat = cu_ly * math.cos(d) / 60.0
    k = math.cos(math.radians(lat)) or 1e-9
    dlon = cu_ly * math.sin(d) / 60.0 / k
    return lat + dlat, lon + dlon


@dataclass
class VongOrbit:
    """Trạng thái một vòng đang bay."""

    chieu: int                 # +1 vòng phải, -1 vòng trái
    hdg_vao_deg: float         # hướng lúc bắt đầu — cũng là hướng phải về lại
    hdg_buoc_deg: float        # hướng đang nhắm của bước hiện tại
    buoc: int = 0              # đã phát bao nhiêu bước
    t_bat_dau_s: float = 0.0
    t_buoc_s: float = 0.0
    ghi_chu: dict[str, Any] = field(default_factory=dict)

    @property
    def so_buoc_can(self) -> int:
        return int(round(360.0 / GOC_MOI_BUOC_DEG))

    @property
    def da_du_vong(self) -> bool:
        return self.buoc >= self.so_buoc_can


class BoOrbit:
    """Quản lý vòng Orbit của mọi tàu bay. Trộn vào `AppController` qua `ctl`."""

    def __init__(self, ctl: Any) -> None:
        self.ctl = ctl
        self._vong: dict[str, VongOrbit] = {}
        #: Vì sao lần gần nhất một tàu bay bị từ chối vòng — để giải trình và
        #: để `delay_tiers` biết nên rơi xuống tầng nào.
        self.ly_do_tu_choi: dict[str, str] = {}

    # ------------------------------------------------------------------
    def dang_vong(self, cs: str) -> bool:
        return cs in self._vong

    def huy(self, cs: str) -> None:
        self._vong.pop(cs, None)

    def xoa_sach(self) -> None:
        self._vong.clear()
        self.ly_do_tu_choi.clear()

    # ------------------------------------------------------------------
    # hàng rào an toàn
    # ------------------------------------------------------------------
    def _cung_tang_gan(self, tb: tv.TauBay, arr: dict[str, tv.TauBay]
                       ) -> tuple[str, float] | None:
        """Tàu bay cùng tầng gần nhất trong bán kính cần trống. None nếu trống."""
        gan = None
        for cs, k in arr.items():
            if cs == tb.callsign:
                continue
            if abs(k.alt_ft - tb.alt_ft) >= CUNG_TANG_FT:
                continue
            d = cu_ly_nm(tb.lat, tb.lon, k.lat, k.lon)
            if d < TRONG_NGANG_TOI_THIEU_NM and (gan is None or d < gan[1]):
                gan = (cs, d)
        return gan

    def _tam_vong(self, tb: tv.TauBay, chieu: int, r: float) -> tuple[float, float]:
        """Tâm đường tròn: vuông góc 90° về phía vòng, cách bán kính."""
        return _diem_cach(tb.lat, tb.lon, tb.trk_deg + chieu * 90.0, r)

    def _vong_sach_vung(self, tam: tuple[float, float], r: float,
                        alt_ft: float) -> str:
        """Đường tròn có chạm vùng nguy hiểm nào đang bật không? '' nếu sạch.

        Kiểm bằng cách lấy 12 điểm đều trên đường tròn rồi hỏi sổ vùng cho TỪNG
        ĐOẠN nối hai điểm liên tiếp. Hỏi theo đoạn chứ không theo điểm, vì một
        vùng mỏng có thể lọt giữa hai điểm mẫu mà không điểm nào chạm nó —
        cùng kiểu sót mà `hazard_manager.cat_doan` sinh ra để chặn.
        """
        so = getattr(self.ctl, "vung_nguy_hiem", None)
        if so is None:
            return ""
        n = 12
        diem = [_diem_cach(tam[0], tam[1], i * 360.0 / n, r + BIEN_VONG_NM)
                for i in range(n)]
        for i in range(n):
            a, b = diem[i], diem[(i + 1) % n]
            cham = so.vung_cat_doan(a[0], a[1], b[0], b[1], alt_ft)
            if cham:
                return cham[0].ma
        return ""

    def _vong_giu_phia_nam(self, truc: tv.TrucCHC, tam: tuple[float, float],
                           r: float) -> bool:
        """TC-20: CẢ đường tròn phải nằm phía Nam trục tim kéo dài.

        Kiểm tâm rồi trừ bán kính, chứ không kiểm từng hướng bước: một vòng
        360° quét qua mọi hướng nên hỏi `huong_an_toan` cho từng bước thì bước
        nào cũng có lúc chỉ lên Bắc — phép kiểm đó vô nghĩa với orbit. Cái thật
        sự phải giữ là VỊ TRÍ, không phải hướng tức thời.
        """
        return truc.lech_nam_nm(tam[0], tam[1]) - (r + BIEN_VONG_NM) > 0.0

    def co_the_vong(
        self, tb: tv.TauBay, arr: dict[str, tv.TauBay], truc: tv.TrucCHC,
        giu_phia_nam: bool = True,
    ) -> tuple[int, str]:
        """Có vòng được không, và vòng chiều nào?

        Trả `(chieu, ly_do)`: `chieu` là +1/-1 khi vòng được, 0 khi không —
        lúc đó `ly_do` nói vì sao. Khi cả hai chiều đều được thì chọn chiều có
        khoảng trống tới vùng nguy hiểm LỚN HƠN ("về phía thoáng hơn").
        """
        gan = self._cung_tang_gan(tb, arr)
        if gan is not None:
            return 0, (f"{gan[0]} cùng tầng chỉ cách {gan[1]:.1f} NM "
                       f"< {TRONG_NGANG_TOI_THIEU_NM:.0f} NM")

        r = ban_kinh_nm(tb.gs_kt)
        hong: list[str] = []
        duoc: list[tuple[int, float]] = []
        for chieu in (-1, 1):
            tam = self._tam_vong(tb, chieu, r)
            if giu_phia_nam and not self._vong_giu_phia_nam(truc, tam, r):
                hong.append(f"vòng {'phải' if chieu > 0 else 'trái'} cắt lên Bắc trục (TC-20)")
                continue
            ma = self._vong_sach_vung(tam, r, tb.alt_ft)
            if ma:
                hong.append(f"vòng {'phải' if chieu > 0 else 'trái'} chạm {ma}")
                continue
            duoc.append((chieu, self._thoang_nm(tam, tb.alt_ft)))
        if not duoc:
            return 0, "; ".join(hong) or "không còn chiều vòng an toàn"
        duoc.sort(key=lambda x: -x[1])
        return duoc[0][0], ""

    def _thoang_nm(self, tam: tuple[float, float], alt_ft: float) -> float:
        """Cự ly từ tâm vòng tới vùng nguy hiểm gần nhất. Lớn = thoáng hơn."""
        so = getattr(self.ctl, "vung_nguy_hiem", None)
        if so is None:
            return math.inf
        d = math.inf
        for v in so.vung_bat():
            if not v.gioi_han.chua_do_cao(alt_ft):
                continue
            d = min(d, v.cu_ly_toi_bien_nm(tam[0], tam[1]))
        return d

    # ------------------------------------------------------------------
    # vòng đời một vòng
    # ------------------------------------------------------------------
    def bat_dau(self, t_sim: float, cs: str, tb: tv.TauBay, chieu: int,
                tre: float) -> bool:
        """Phát bước quay đầu tiên. Trả True nếu lệnh thật sự đi ra."""
        h = (tb.trk_deg + chieu * GOC_MOI_BUOC_DEG) % 360.0
        ly_do = (f"M3-T3 trễ {tre:+.0f}s → Orbit 360° "
                 f"{'PHẢI' if chieu > 0 else 'TRÁI'} "
                 f"(bán kính {ban_kinh_nm(tb.gs_kt):.1f} NM, ~120 s)")
        if not self.ctl.dat_hdg(t_sim, cs, h, ly_do, nhan=NHAN):
            return False
        self._vong[cs] = VongOrbit(
            chieu=chieu, hdg_vao_deg=tb.trk_deg, hdg_buoc_deg=h, buoc=1,
            t_bat_dau_s=t_sim, t_buoc_s=t_sim,
        )
        return True

    def tiep(self, t_sim: float, cs: str, tb: tv.TauBay, ten_if: str) -> bool:
        """Đẩy vòng sang bước kế. Trả True nếu tàu bay vẫn đang trong vòng.

        Trả False khi vòng đã xong (hoặc phải bỏ) — lúc đó bên gọi quay lại
        tầng điều hành bình thường.
        """
        v = self._vong.get(cs)
        if v is None:
            return False

        # Hết hạn bám hướng: thoát vòng, trả về LNAV. Thà bỏ vòng còn hơn treo.
        if t_sim - v.t_buoc_s > HET_HAN_BUOC_S:
            self._ket_thuc(t_sim, cs, ten_if,
                           f"bước {v.buoc} quá {HET_HAN_BUOC_S:.0f}s chưa đạt hướng")
            return False

        if tv.lech_goc(tb.trk_deg, v.hdg_buoc_deg) > DUNG_SAI_BUOC_DEG:
            return True                      # còn đang quay, chưa tới bước kế

        if v.da_du_vong:
            self._ket_thuc(t_sim, cs, ten_if, "đủ 360°")
            return False

        h = (v.hdg_buoc_deg + v.chieu * GOC_MOI_BUOC_DEG) % 360.0
        if self.ctl.dat_hdg(
            t_sim, cs, h,
            f"M3-T3 Orbit bước {v.buoc + 1}/{v.so_buoc_can} "
            f"({'phải' if v.chieu > 0 else 'trái'})",
            nhan=NHAN,
        ):
            v.hdg_buoc_deg = h
            v.buoc += 1
            v.t_buoc_s = t_sim
        return True

    def _ket_thuc(self, t_sim: float, cs: str, ten_if: str, vi_sao: str) -> None:
        """Kết thúc vòng: `DIRECT` về mạch rồi `LNAV ON`.

        Phải có CẢ HAI lệnh. Chỉ `DIRECT` thì tàu bay tới điểm đó rồi lại bay
        theo hướng cũ, vì `LNAV` đã tắt từ lúc nhận `HDG` đầu tiên — đúng cái
        bẫy mà `HUONG_DAN_TAO_KICH_BAN.md` ghi lại.
        """
        v = self._vong.pop(cs, None)
        giay = (t_sim - v.t_bat_dau_s) if v else 0.0
        self.ctl.gui_direct_lnav(
            t_sim, cs, ten_if,
            f"M3-T3 kết thúc Orbit ({vi_sao}, {giay:.0f}s) → nhập lại mạch {ten_if}",
            nhan=NHAN,
        )
