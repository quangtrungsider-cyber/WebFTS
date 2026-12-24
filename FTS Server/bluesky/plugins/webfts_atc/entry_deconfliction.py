"""M1 — Entry Deconfliction: tách tầng dọc cho cụm tàu bay chen nhau ở điểm vào.

Tách khỏi `app_controller.py` theo ràng buộc "mỗi mô-đun < 500 dòng" của dự án;
quan hệ với bộ điều hành vẫn là **hợp thành** như M3/M4/M5: dựng với một tham
chiếu ngược, không phát lệnh trực tiếp mà gọi `AppController.dat_alt` / `.phat`.
"""

from __future__ import annotations

from typing import Any

from . import traffic_view as tv
from .aman_sequencer import NGUONG_DONG_BANG_NM
from .control_params import (
    M1_BIEN_CHENH_CAO_FT,
    M1_BUOC_FT,
    M1_CHENH_CAO_FT,
    M1_CU_LY_NM,
    M1_DU_BAO_S,
    M1_GIAI_TOA_CHENH_CAO_FT,
    M1_GIAI_TOA_NM,
)


class TachTangVao:
    """M1 — tách tầng dọc 1000 ft và khoá hạ độ cao tới khi đủ phân cách ngang."""

    def __init__(self, ctl: Any) -> None:
        self.ctl = ctl


    def _trong_pham_vi_m1(self, truc: tv.TrucCHC, tb: tv.TauBay) -> bool:
        """M1 chỉ làm việc TRƯỚC điểm đóng băng thứ tự của AMAN.

        Trong phạm vi đó mới còn chỗ để tách tầng dọc; từ đó vào trong, giãn
        cách do AMAN (M2/M3) và lưới an toàn (M5) đảm nhiệm. Không giới hạn phạm
        vi thì M1 sẽ "tách tầng" cả đôi tàu bay nối đuôi 4 NM trên đoạn chót —
        đúng thiết kế nhưng hoàn toàn sai nghiệp vụ.
        """
        return truc.cu_ly_toi_nguong_nm(tb.lat, tb.lon) > (
            self.ctl.cu_ly_if_nm() + NGUONG_DONG_BANG_NM
        )

    def chay(
        self,
        t_sim: float,
        arr: dict[str, tv.TauBay],
        truc: tv.TrucCHC,
        da_xu_ly: set[str],
    ) -> None:
        """Tách tầng dọc 1000 ft cho cụm tàu bay chen nhau ở điểm vào STAR.

        Bốn quyết định thiết kế, mỗi cái đều đã phải trả giá khi làm khác:

        1. **Điều kiện khởi động đúng nguyên văn đề bài**: cặp nào < 6 NM *và*
           < 1000 ft. Bản thử gom cụm chỉ theo cự ly ngang (bỏ vế chênh cao) làm
           M1 can thiệp vào cả những cụm đã phân cách đứng hợp lệ.
        2. **Tầng gán theo thứ tự ĐỘ CAO hiện có**, mỗi chiếc giữ đúng tầng của
           chính nó, chỉ bị nâng khi tầng đó chưa cách chiếc dưới 1000 ft. Bản
           đầu gán theo thứ tự AMAN: chiếc ở 13000 ft bị đẩy LÊN 18000 ft chỉ vì
           xếp thứ tư trong hàng, rồi kẹt ở trần TMC, không về được IF.
        3. **Tầng đã khoá thì KHÔNG đổi nữa.** Bản thử cho cả chồng "hạ độ cao
           theo đàn" (bám 1000 ft trên chiếc dưới, chiếc dưới xuống thì cả chồng
           xuống theo) và đã đo hai hậu quả: 157 lệnh `ALT` một lượt chạy — chiếm
           hết suất cooldown, bỏ đói điều khiển tốc độ (chỉ còn 35 lệnh `SPD`) —
           và chênh cao dao động tụt xuống 759 ft giữa hai bậc. Việc hạ dần cả
           chồng là của `holding_stack` (step-down), nơi có cơ chế xác nhận.
        4. **Giải toả khi cự ly ngang ≥ 5 NM** (đề bài) **hoặc** chênh cao đã
           ≥ 2000 ft, **hoặc** đã vào trong IF (bắt buộc, vì từ đó tàu bay phải
           hạ cánh hay đi tiếp cận hụt).
        """
        ctl = self.ctl
        for cs, tb in arr.items():
            st = ctl.tt(cs)
            if not st.khoa_ha_do_cao or cs in da_xu_ly:
                continue
            if ctl.cho.dang_cho(cs):
                st.khoa_ha_do_cao = False  # tầng do Holding Stack quản, M1 buông
                st.muc_khoa_ft = None
                continue
            buoc_phai_go = (
                truc.cu_ly_toi_nguong_nm(tb.lat, tb.lon) <= ctl.cu_ly_if_nm() + 5.0
            )
            if buoc_phai_go or self._cach_moi_tau(cs, tb, arr, M1_GIAI_TOA_NM):
                # Chỉ gỡ khoá khi `VNAV ON` ĐÃ THỰC SỰ phát. Bản đầu gỡ cờ trước
                # rồi mới gọi `phat`; gặp cooldown thì cờ mất mà lệnh không đi,
                # tàu bay kẹt ở `selalt` với VNAV tắt — đã đo: 4/7 chuyến đứng
                # nguyên mực bay xuất hiện tới hết lượt chạy.
                if ctl.phat(
                    t_sim,
                    cs,
                    "VNAV",
                    "ON",
                    "M1 giải toả: "
                    + (
                        "đã vào trong IF"
                        if buoc_phai_go
                        else f"phân cách ngang ≥ {M1_GIAI_TOA_NM:g} NM hoặc chênh "
                        f"cao ≥ {M1_GIAI_TOA_CHENH_CAO_FT:g} ft"
                    )
                    + ", trả lại biên dạng hạ độ cao",
                ):
                    st.khoa_ha_do_cao = False
                    st.muc_khoa_ft = None
                    st.alt_ft = None
                    da_xu_ly.add(cs)

        # Tàu bay ĐANG trong vòng chờ bị loại khỏi M1: tầng của nó do Holding
        # Stack cấp, hai bên cùng phát `ALT` thì thành giằng co — đã đo: cùng một
        # chuyến nhận `ALT 7000` (vào khu chờ) rồi `ALT 17000` (M1 tách tầng) cách
        # nhau 12 s, và phân cách đứng 1000 ft của cả cụm sụp theo.
        trong = {
            cs: tb
            for cs, tb in arr.items()
            if self._trong_pham_vi_m1(truc, tb) and not ctl.cho.dang_cho(cs)
        }
        cap = tv.cap_gan_nhau(
            trong, M1_CU_LY_NM, M1_BIEN_CHENH_CAO_FT, du_bao_s=M1_DU_BAO_S
        )
        for nhom in self._gom_cum(cap):
            if len(nhom) < 2:
                continue
            ds = sorted(
                nhom,
                key=lambda c: (
                    round(trong[c].alt_ft / M1_BUOC_FT),
                    ctl.aman.thu_tu(c) or 999,
                    c,
                ),
            )
            muc_duoi = round(trong[ds[0]].alt_ft / M1_BUOC_FT) * M1_BUOC_FT
            for k, cs in enumerate(ds[1:], start=1):
                tb = trong[cs]
                st = ctl.tt(cs)
                muc = (
                    st.muc_khoa_ft
                    if st.muc_khoa_ft is not None
                    else min(
                        max(
                            round(tb.alt_ft / M1_BUOC_FT) * M1_BUOC_FT,
                            muc_duoi + M1_BUOC_FT,
                        ),
                        ctl.tran_tmc_ft,
                    )
                )
                muc_duoi = muc
                if cs in da_xu_ly or st.muc_khoa_ft is not None:
                    st.khoa_ha_do_cao = True
                    continue
                if ctl.dat_alt(
                    t_sim,
                    cs,
                    muc,
                    f"M1 tách tầng: cụm {len(ds)} chuyến < {M1_CU_LY_NM:g} NM & "
                    f"< {M1_CHENH_CAO_FT:g} ft tại điểm vào; giữ {muc:.0f} ft "
                    f"(tầng {k + 1}/{len(ds)} trên {ds[0]}), khoá hạ độ cao tới khi "
                    f"ngang ≥ {M1_GIAI_TOA_NM:g} NM",
                ):
                    st.khoa_ha_do_cao = True
                    st.muc_khoa_ft = muc
                    da_xu_ly.add(cs)

    def _gom_cum(self, cap: list[tuple[str, str, float, float]]) -> list[list[str]]:
        """Gộp các cặp thành cụm liên thông."""
        cum: list[set[str]] = []
        for a, b, _d, _dh in cap:
            gap = [c for c in cum if a in c or b in c]
            if not gap:
                cum.append({a, b})
                continue
            dich = gap[0]
            dich.update({a, b})
            for c in gap[1:]:
                dich.update(c)
                cum.remove(c)
        return [sorted(c) for c in cum]

    def _cach_moi_tau(
        self, cs: str, tb: tv.TauBay, arr: dict[str, tv.TauBay], toi_thieu_nm: float
    ) -> bool:
        """Đã tách khỏi mọi tàu bay khác chưa?

        Đủ khi **mỗi** chiếc khác hoặc cách ≥ ``toi_thieu_nm`` theo phương ngang,
        hoặc cách ≥ :data:`M1_GIAI_TOA_CHENH_CAO_FT` theo phương đứng. Không dùng
        mốc 1000 ft cho vế đứng — xem ghi chú ở `control_params`.
        """
        for khac, t2 in arr.items():
            if khac == cs or t2.tren_mat_dat:
                continue
            if abs(t2.alt_ft - tb.alt_ft) >= M1_GIAI_TOA_CHENH_CAO_FT:
                continue
            if tv.cu_ly_nm(tb.lat, tb.lon, t2.lat, t2.lon) < toi_thieu_nm:
                return False
        return True

    # ------------------------------------------------------------------
    # báo cáo
    # ------------------------------------------------------------------

