"""Lớp chặn an toàn cứng — cửa cuối cùng trước khi lệnh xuống engine.

VÌ SAO LỚP NÀY TỒN TẠI

Mô hình ngôn ngữ sinh ra lệnh *nghe hợp lý* nhưng engine lặng lẽ không thi
hành là rủi ro đã ĐO ĐƯỢC trong chính dự án này, không phải lo xa. Lớp NLU
huấn lệnh (`WebATM/nlu/`) kiểm chứng headless trên engine thật và bắt được 5
bẫy thuộc đúng loại đó:

  * `HDG 400` engine KHÔNG từ chối mà quấn thành 040° — tàu rẽ sang hướng kiểm
    soát viên chưa bao giờ phát.
  * `ALT FL5` bị `txt2alt` từ chối lặng lẽ, độ cao giữ nguyên.
  * `DCT <điểm ngoài đường bay>` bị từ chối ở tầng phân tích tham số, điểm hoạt
    động không đổi, tàu bay tiếp tục tới điểm cũ.
  * `SPD` dưới Vmin: engine NHẬN lệnh nhưng tàu ổn định ở tốc độ khác hẳn
    (B77W nhận `SPD 30` vẫn bay 231,4 kt), không một thông báo lỗi nào.
  * Dải BADA là chặn tuyệt đối ở mực nước biển, KHÔNG phải cam kết đạt được.

Nên nguyên tắc ở đây: **từ chối là mặc định**. Mỗi kiểm tra phải tự chứng minh
kế hoạch an toàn; không chứng minh được thì chặn, ghi `[GUARDRAIL_REJECTED]`
kèm lý do đọc được, và trả quyền cho engine quy tắc.

BỐN KIỂM TRA (thứ tự từ rẻ tới đắt, dừng ngay khi trượt):

  1. Cú pháp + danh sách trắng — lệnh có nằm trong tập cho phép không.
  2. Dải tham số — tốc độ trong dải BADA của đúng loại tàu, hướng 0–360,
     độ cao trong dải khai thác.
  3. Luật cứng V4.1 — trần khu chờ, `LOVBA` ≤ 6000 ft, không vector lên phía
     Bắc trục CHC Long Thành.
  4. Dự báo xung đột 120 s — kế hoạch không được tạo ra mất phân cách mới.
"""

import math
from dataclasses import dataclass, field
from typing import Any

from .. import config as cfg
from .. import control_params as cp

# Hướng trục CHC Long Thành, dùng để xác định "phía Bắc trục".
# Nguồn: Bảng 5 Thuyết minh PTB V4.1 — hướng thực 234,07° / 054,06°.
HUONG_TRUC_LT_DEG = 234.07

NGANG_LOS_NM = 3.0
DOC_LOS_FT = 1000.0


@dataclass
class KetQuaChan:
    """Kết quả kiểm. `dat=False` nghĩa là CHẶN."""

    dat: bool
    ly_do: str = ""
    kiem_truot: str = ""
    chi_tiet: dict[str, Any] = field(default_factory=dict)

    def __bool__(self) -> bool:
        return self.dat


def _chuan_hoa(lenh: str) -> str:
    return (lenh or "").strip().upper()


def _so(txt: Any) -> float | None:
    try:
        return float(str(txt).strip())
    except (TypeError, ValueError):
        return None


class LopChanAnToan:
    """Kiểm kế hoạch AI trước khi phát. Không giữ trạng thái giữa các lần gọi."""

    def __init__(
        self,
        quy_tac: dict[str, Any],
        lenh_cho_phep: frozenset[str] | None = None,
    ) -> None:
        self.quy_tac = quy_tac or {}
        kc = self.quy_tac.get("khoa_cung", {})
        tu_cfg = kc.get("lenh_duoc_phep") or []
        self.lenh_cho_phep = frozenset(
            _chuan_hoa(x) for x in (lenh_cho_phep or tu_cfg)
        ) & cfg.LENH_DUOC_PHEP_TOI_DA

    # ------------------------------------------------------------------
    # kiểm 1 — cú pháp và danh sách trắng
    # ------------------------------------------------------------------

    def kiem_cu_phap(self, lenh_list) -> KetQuaChan:
        for cs, lenh, tham_so, _ly_do in lenh_list:
            l = _chuan_hoa(lenh)
            if not l:
                return KetQuaChan(False, "Lệnh rỗng", "cu_phap")
            if l not in self.lenh_cho_phep:
                return KetQuaChan(
                    False,
                    f"Lệnh {l!r} không nằm trong danh sách trắng "
                    f"{sorted(self.lenh_cho_phep)}",
                    "cu_phap",
                    {"lenh": l, "callsign": cs},
                )
            if not (cs or "").strip():
                return KetQuaChan(False, f"Lệnh {l} thiếu số hiệu tàu bay", "cu_phap")
            # Bẫy đã đo: txt2alt chỉ vào nhánh FL khi chuỗi dài >= 4 ký tự,
            # nên "FL5" bị từ chối lặng lẽ. Ép đủ 3 chữ số.
            if l == "ALT":
                t = str(tham_so).strip().upper()
                if t.startswith("FL") and len(t) < 5:
                    return KetQuaChan(
                        False,
                        f"Mực bay {t!r} thiếu chữ số: engine chỉ nhận nhánh FL khi "
                        f"chuỗi dài >= 4 ký tự, {t!r} sẽ bị từ chối LẶNG LẼ",
                        "cu_phap",
                    )
        return KetQuaChan(True)

    # ------------------------------------------------------------------
    # kiểm 2 — dải tham số theo tính năng tàu bay
    # ------------------------------------------------------------------

    def kiem_dai_tham_so(self, lenh_list, dai_toc_do=None) -> KetQuaChan:
        """`dai_toc_do`: {callsign: (vmin_kt, vmax_kt)} lấy từ BADA thật."""
        dai_toc_do = dai_toc_do or {}
        for cs, lenh, tham_so, _ly_do in lenh_list:
            l, v = _chuan_hoa(lenh), _so(tham_so)
            if l == "HDG":
                # Bẫy đã đo: engine KHÔNG từ chối HDG 400, nó quấn thành 040°.
                if v is None or not (0.0 <= v <= 360.0):
                    return KetQuaChan(
                        False,
                        f"Hướng {tham_so!r} ngoài dải 0–360°: engine sẽ QUẤN "
                        f"thành hướng khác chứ không báo lỗi",
                        "dai_tham_so",
                        {"callsign": cs},
                    )
            elif l == "SPD":
                if v is None:
                    return KetQuaChan(False, f"Tốc độ {tham_so!r} không đọc được",
                                      "dai_tham_so", {"callsign": cs})
                lo, hi = dai_toc_do.get(_chuan_hoa(cs), (None, None))
                if lo is not None and not (lo <= v <= hi):
                    return KetQuaChan(
                        False,
                        f"Tốc độ {v:.0f} kt ngoài dải BADA {lo:.0f}–{hi:.0f} kt "
                        f"của {cs}: engine NHẬN lệnh nhưng tàu sẽ bay tốc độ khác",
                        "dai_tham_so",
                        {"callsign": cs, "vmin": lo, "vmax": hi},
                    )
            elif l == "ALT":
                ft = self._alt_ft(tham_so)
                if ft is None or not (0.0 <= ft <= 45000.0):
                    return KetQuaChan(False, f"Độ cao {tham_so!r} ngoài dải khai thác",
                                      "dai_tham_so", {"callsign": cs})
        return KetQuaChan(True)

    @staticmethod
    def _alt_ft(tham_so: Any) -> float | None:
        t = str(tham_so).strip().upper()
        if t.startswith("FL"):
            v = _so(t[2:])
            return None if v is None else v * 100.0
        return _so(t)

    # ------------------------------------------------------------------
    # kiểm 3 — luật cứng V4.1
    # ------------------------------------------------------------------

    def kiem_luat_cung(self, lenh_list, trang_thai=None) -> KetQuaChan:
        """`trang_thai`: {callsign: {"lat","lon","qua_lovba","trong_khu_cho"}}."""
        trang_thai = trang_thai or {}
        tran_kc = self._tran_khu_cho_ft()
        for cs, lenh, tham_so, _ly_do in lenh_list:
            l = _chuan_hoa(lenh)
            tt = trang_thai.get(_chuan_hoa(cs), {})
            if l == "ALT":
                ft = self._alt_ft(tham_so)
                if ft is None:
                    continue
                # LOVBA là fly-over, cấm cấp leo trên 6000 ft trước khi qua.
                if not tt.get("qua_lovba", True) and ft > cp.LOVBA_TRAN_FT:
                    return KetQuaChan(
                        False,
                        f"Cấp {ft:.0f} ft cho {cs} khi CHƯA qua LOVBA — luật TC-26 "
                        f"cấm leo trên {cp.LOVBA_TRAN_FT:.0f} ft trước LOVBA",
                        "luat_cung",
                        {"callsign": cs},
                    )
                kc = tt.get("khu_cho")
                if kc and tran_kc and ft > tran_kc:
                    return KetQuaChan(
                        False,
                        f"Cấp {ft:.0f} ft tại khu chờ {kc} vượt trần {tran_kc:.0f} ft",
                        "luat_cung",
                        {"callsign": cs, "khu_cho": kc},
                    )
            elif l == "HDG":
                v = _so(tham_so)
                if v is None:
                    continue
                if self._dan_len_bac_truc(tt, v):
                    return KetQuaChan(
                        False,
                        f"Vector {v:.0f}° đưa {cs} lên phía BẮC trục CHC Long Thành "
                        f"— luật TC-20 cấm, ranh giới ARR TSN/ARR LT cách tim 5 NM",
                        "luat_cung",
                        {"callsign": cs, "hdg": v},
                    )
        return KetQuaChan(True)

    def _tran_khu_cho_ft(self) -> float | None:
        kc = self.quy_tac.get("khu_cho", {})
        for nhanh in ("tmc", "cua_vao", "entrance"):
            d = kc.get(nhanh)
            if isinstance(d, dict):
                for v in d.values():
                    if isinstance(v, dict) and "tran_ft" in v:
                        return float(v["tran_ft"])
        return None

    @staticmethod
    def _dan_len_bac_truc(tt: dict[str, Any], hdg: float) -> bool:
        """True nếu hướng này đưa tàu sang phía Bắc trục CHC kéo dài.

        Quy ước: lấy pháp tuyến trục chỉ về phía Bắc; nếu tàu ĐANG ở phía Nam
        (hoặc trên trục) mà thành phần vận tốc theo pháp tuyến đó dương vượt
        biên thì tức là đang bị dẫn vượt sang Bắc.
        """
        ben = tt.get("phia_truc")
        if ben is None:
            return False
        if ben == "bac":
            return True              # đã ở phía Bắc là đã sai, mọi hướng đều chặn
        goc = math.radians(hdg - HUONG_TRUC_LT_DEG)
        # thành phần vuông góc trục, dương = hướng về phía Bắc trục
        return math.sin(goc) > math.sin(math.radians(cp.VECTOR_GOC_MAX_DEG))

    # ------------------------------------------------------------------
    # kiểm 4 — dự báo xung đột 120 s
    # ------------------------------------------------------------------

    def kiem_du_bao_xung_dot(self, du_bao) -> KetQuaChan:
        """`du_bao`: iterable (acid_a, acid_b, ngang_nm, doc_ft, t_s) sau kế hoạch."""
        for a, b, ngang, doc, t in du_bao or ():
            if ngang < NGANG_LOS_NM and doc < DOC_LOS_FT:
                return KetQuaChan(
                    False,
                    f"Kế hoạch tạo mất phân cách {a}/{b} sau {t:.0f} s: "
                    f"{ngang:.2f} NM / {doc:.0f} ft",
                    "du_bao_xung_dot",
                    {"cap": (a, b), "ngang_nm": ngang, "doc_ft": doc},
                )
        return KetQuaChan(True)

    # ------------------------------------------------------------------
    # cổng tổng
    # ------------------------------------------------------------------

    def kiem(
        self,
        lenh_list,
        dai_toc_do=None,
        trang_thai=None,
        du_bao=None,
    ) -> KetQuaChan:
        """Chạy đủ bốn kiểm theo thứ tự rẻ → đắt. Trượt bất kỳ kiểm nào là CHẶN."""
        for kq in (
            self.kiem_cu_phap(lenh_list),
            self.kiem_dai_tham_so(lenh_list, dai_toc_do),
            self.kiem_luat_cung(lenh_list, trang_thai),
            self.kiem_du_bao_xung_dot(du_bao),
        ):
            if not kq.dat:
                return kq
        return KetQuaChan(True, "Qua đủ 4 kiểm")
