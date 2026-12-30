"""Bộ giải định tuyến tránh khu vực quân sự (SUA/FUA) — hai tầng.

VÌ SAO HAI TẦNG CHỨ KHÔNG MỘT
-----------------------------
Quyết định 28/12/2026: trong 74 vùng P/R/D của kho, **12 vùng chỉ có TÊN** mà
không có đa giác (KV80–88, KV466C, DQ BV, HL BV — xem `entry.VUNG_CHI_CO_TEN`).
Một bộ giải thuần hình học sẽ im lặng bỏ qua đúng những vùng ấy, mà KV466C và
KV88 lại là hai vùng V4.1 nói rõ là có đổi phương thức. Nên:

* **Tầng 1 — đổi phương thức theo TÊN vùng.** Chỉ cần biết vùng nào đang hoạt
  động là đủ: khu chờ nào phải đổi, SID nào phải dừng. Chạy được cho cả 74 vùng.
* **Tầng 2 — tránh hình học tiếp tuyến.** Cần đa giác, nên chỉ chạy cho 62 vùng
  có hình học. Dùng khi đoạn bay thật sự cắt vùng.

Hai tầng ĐỘC LẬP nhau: tầng 1 không cần hình học, tầng 2 không cần ma trận. Một
vùng có thể kích hoạt cả hai (VVD32 vừa chặn SID vừa có đa giác để tránh).

MÔ-ĐUN NÀY KHÔNG PHÁT LỆNH
--------------------------
Cùng ranh giới với `hazard_manager`: không ``import bluesky.stack``. Nó trả về
*phương án*, còn phát hay không là việc của `AppController` qua đúng một cổng
(`command_gate.phat`). Nhờ vậy test chạy được mà không cần dựng engine.

TẦNG 1 KHÔNG TỰ THAY KHU CHỜ
----------------------------
Việc *thi hành* đổi khu chờ đã nằm ở `holding_stack.chon_diem()` — nó loại cửa
vào có `fua[diem] == "ON"` rồi. Tầng 1 ở đây KHÔNG làm lại việc đó; nó trả lời
một câu hỏi mà trước nay không ai trả lời được: **"bật vùng X thì đổi những
gì?"**. Hồ sơ luật đánh khoá theo *điểm chờ* (`TEGAR → UNVOR`), còn người trực
và giao diện hỏi theo *tên vùng* (`KV466C`). Mô-đun này lập chỉ mục ngược lại,
đọc từ chính hồ sơ luật chứ không gõ tay — xem :meth:`BoGiaiDinhTuyen.bang_vung`.

TRÁNH BẰNG `HDG`, KHÔNG PHẪU THUẬT LỘ TRÌNH
-------------------------------------------
Tầng 2 trả về một **hướng bay** tới điểm tiếp tuyến, không trả về `ADDWPT`/
`DELRTE`. Dự án đã trả giá cho hướng kia: `DIRECT` tới điểm không có trong mạch
thì phát lại mỗi 30 s, `VNAV` chết sau `DELRTE`, và `Route.direct()` không đặt
lại `swlastwp` nên tàu bay lành lặn bị xoá giữa đường. Vector thì chỉ chạm đúng
một biến của engine và đã có sẵn lớp chặn TC-20.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Any

from .airport_model import cu_ly_nm, phuong_vi_deg

#: Nhãn bản ghi huấn lệnh. Nằm trong tập nhãn đã khai ở
#: `clearance_logger.dat_bo_phat` nên tự động được đẩy lên giao diện.
#:
#: VÌ SAO `MIL_AVOID` CHỨ KHÔNG PHẢI `FUA_AVOID` (tên đặt ban đầu): nhãn
#: `FUA_AVOID` cho đúng chuỗi đó chạy qua bảng `patterns` của `atwi_analyzer`
#: thì ra **KHÔNG MÃ NÀO** — regex `MILITARY_COORD` là
#: ``(MIL|MILITARY|SUA|RESTRICTED)``, không có "FUA". `MIL_AVOID` thì khớp.
#: Phiên "thoại điều hành bay" đo độc lập cùng ngày và chốt cùng kết luận; đổi
#: theo để hai phiên không làm một việc theo hai cách.
NHAN = "MIL_AVOID"

#: Nhãn và từ khoá ATWI **theo LOẠI vùng chắn**.
#:
#: VÌ SAO CẦN (29/12/2026): `tranh_hinh_hoc()` đọc `so.vung_bat()` KHÔNG lọc
#: loại và có sẵn nhánh hình tròn, nên nó đã tránh được cả ổ mây CB — đo trên
#: engine: `ma_vung_chan=('CB-T',) hdg=298,5 them_nm=8,22`. Nhưng nhãn thì cứng
#: `MIL_AVOID`, nên một lần tránh MÂY bị ghi thành phối hợp QUÂN SỰ. ATWI đếm
#: sai mã mà không ai thấy — đúng kiểu hỏng im lặng.
#:
#: Từ khoá phải khác nhau vì regex của `atwi_analyzer` khác nhau:
#:   MILITARY_COORD    = (MIL|MILITARY|SUA|RESTRICTED)
#:   WEATHER_DEVIATION = (WX|WEATHER|DEV|DEVIATION|STORM)
NHAN_THEO_LOAI = {"PRD": "MIL_AVOID", "CB": "WX_AVOID"}
TU_KHOA_THEO_LOAI = {"PRD": "SUA", "CB": "WX"}
MA_ATWI_THEO_LOAI = {"PRD": "MILITARY_COORD", "CB": "WEATHER_DEVIATION"}


def loai_vung_chan(so, ma_vung) -> str:
    """Loại của (các) vùng đang chắn. `CB` chỉ khi TẤT CẢ đều là ổ mây.

    Hỗn hợp mây + vùng cấm thì trả `PRD`: giữ dấu vết quân sự là ưu tiên cao
    hơn, và `MIL_AVOID` vẫn là một quyết định có thật trong ca đó.
    """
    loai = set()
    for m in (ma_vung or ()):
        v = so.lay(m) if so is not None else None
        loai.add(getattr(v, "loai", "PRD") if v is not None else "PRD")
    return "CB" if loai == {"CB"} else "PRD"


def nhan_cua(so, ma_vung) -> str:
    """Nhãn nhật ký đúng với loại vùng chắn."""
    return NHAN_THEO_LOAI[loai_vung_chan(so, ma_vung)]

#: Mã tác vụ ATWI mà quyết định tránh SUA phải đếm vào.
MA_TAC_VU_ATWI = "MILITARY_COORD"

#: Từ khoá BẮT BUỘC có trong câu lý do.
#:
#: `atwi_analyzer.py` nhận diện tác vụ bằng regex trên **văn bản lệnh**, và
#: `MILITARY_COORD` là ``(MIL|MILITARY|SUA|RESTRICTED)``. Nhãn :data:`NHAN` đã
#: tự khớp, nhưng câu lý do mang thêm `SUA` là lớp thứ hai: bên tiêu thụ có thể
#: ghép ``lenh + tham_so`` (``HDG 073``) mà bỏ nhãn, lúc đó chỉ còn lý do giữ
#: được dấu vết quân sự. :func:`ly_do_sua` lo việc đó và
#: `tests/test_webfts_atc_reroute.py` khẳng định lại bằng chính regex đọc từ mã
#: nguồn bộ phân tích, để regex đổi thì test gãy chứ không im lặng đếm 0.
#:
#: CẤM ghi cự ly bằng chữ "MILES" trong lý do: regex KHÔNG có `\b` nên `MIL` ăn
#: luôn "MILES", và vòng khớp KHÔNG `break` nên một dòng cộng vào nhiều mã. Dùng
#: `NM`. (Bẫy này do phiên "thoại điều hành bay" đo được 29/12/2026.)
#:
#: GIỚI HẠN ĐÃ ĐO 29/12/2026 — ĐỪNG TƯỞNG LÀ XONG: khớp regex mới là ĐIỀU KIỆN
#: CẦN. `command_log.jsonl` mà bộ phân tích đọc hiện do
#: `FTS Server/tools/tinh_atwi_moi_co_so.py::lenh_suy_dien()` sinh ra bằng cách
#: SUY từ biến đổi quỹ đạo (`HDG`/`ALT`/`SPD`/`HANDOFF`) — nó không hề đọc nhật
#: ký huấn lệnh của KSVKL ảo. Chừng nào chưa có cầu nối từ `clearance_logger`
#: sang `command_log.jsonl` thì một lần tránh SUA vẫn chỉ hiện ra dưới dạng
#: `HDG <x>` và bị đếm vào `VECTOR_OR_DIRECT`. Cầu nối đó là việc RIÊNG.
TU_KHOA_ATWI = "SUA"

#: Biên an toàn CỘNG THÊM vào `buffer_nm` của vùng khi đặt đỉnh vòng tránh (NM).
#:
#: Vì sao phải có: đỉnh đặt đúng trên mép biên đệm thì `cat_doan` trả "chạm" do
#: so sánh ``<=``, nên mọi ứng viên đều bị loại và bộ giải luôn trả None.
BIEN_TRANH_THEM_NM = 0.5

#: Số bậc NỚI RỘNG khoảng lệch ngang khi vòng tránh chưa thoát.
#:
#: VÌ SAO CẦN NỚI DẦN — ĐÃ ĐO 29/12/2026. Bản đầu đặt đỉnh vòng tránh ngay tại
#: ĐỈNH đa giác đẩy ra ngoài một đoạn bằng ``biên đệm + biên thêm``. Điểm đó
#: đúng là nằm ngoài biên đệm (đo được 1,50 NM với biên đệm 1,0 NM), nhưng
#: **một trong hai chặng luôn cà sát vùng**: với hình vuông và hai đầu đoạn bay
#: nằm ngang tâm, cả 4/4 ứng viên đều hỏng đúng một chặng. Đó không phải lỗi
#: cài đặt mà là giới hạn hình học — đỉnh vòng tránh phải lệch NGANG so với
#: đoạn A→B đủ xa để **cả hai** tiếp tuyến cùng thoát, và khoảng đó lớn hơn
#: biên đệm, phụ thuộc vị trí A/B chứ không tính sẵn được.
#:
#: Nên: đặt đỉnh tại GIỮA bề rộng dọc của vùng, lệch ngang một đoạn bắt đầu từ
#: ``mép xa nhất + biên đệm + biên thêm`` rồi nhân dần cho tới khi hai chặng
#: cùng thông. Lệch càng lớn càng thoáng nên bậc ĐẦU TIÊN thông cũng là bậc
#: vòng ngắn nhất về phía đó — không cần dò toàn bộ.
SO_BAC_NOI_RONG = 10

#: Hệ số nhân phần lệch thêm sau mỗi bậc.
HE_SO_NOI_RONG = 1.5

#: Tầm nhìn trước khi dò mạch bay tìm đoạn bị chặn (NM).
#:
#: Vì sao phải có trần: vùng cấm cách 200 NM không phải việc của lúc này — tàu
#: bay còn qua tay vài phân khu, trạng thái vùng còn đổi, và vector sớm thì chỉ
#: tổ kéo dài đường bay. Chọn 80 NM vì cửa vào TMC xa nhất của cụm (`MEPUS`,
#: 51,5 NM tới ARP VVTS) vẫn nằm trong tầm, nên phần mạch mà bộ điều hành tiếp
#: cận thật sự chi phối đều được dò.
TAM_NHIN_MACH_NM = 80.0

#: Mẫu mã vùng quân sự xuất hiện trong trường `khi` của hồ sơ luật.
#: `VVD32`, `VVR19`, `VVP4`, `KV88`, `KV466C`, `DQ BV`, `HL BV`.
_RE_MA_VUNG = re.compile(r"\b(?:VV[A-Z]\d+|KV\d+[A-Z]?|[A-Z]{2} BV)\b")

#: Chỉ coi là điều kiện FUA khi câu nói vùng ĐANG HOẠT ĐỘNG. Hồ sơ luật có cả
#: hàng `MOXEB: {thay_bang: GUTAX, khi: "MOXEB không dùng được"}` — đó là khu
#: chờ hỏng, KHÔNG phải vùng quân sự, và `MOXEB` cũng không khớp `_RE_MA_VUNG`.
_RE_HOAT_DONG = re.compile(r"hoạt động", re.IGNORECASE)


def ly_do_sua(ma_vung: str, phan_con_lai: str, loai: str = "PRD") -> str:
    """Câu lý do có bảo đảm chứa từ khoá ATWI ĐÚNG LOẠI. Xem ghi chú ở hằng đó.

    `loai="CB"` cho ổ mây → từ khoá `WX` (khớp `WEATHER_DEVIATION`);
    mặc định `PRD` → `SUA` (khớp `MILITARY_COORD`). Mặc định giữ hành vi cũ
    nên mọi lời gọi sẵn có không đổi.
    """
    return f"tránh {TU_KHOA_THEO_LOAI.get(loai, TU_KHOA_ATWI)} {ma_vung} — {phan_con_lai}"


@dataclass(frozen=True)
class _KhungDoan:
    """Hệ toạ độ **dọc/ngang theo đoạn bay A→B**, đơn vị NM.

    Vì sao không dùng thẳng lat/lon: câu hỏi của tầng 2 là *"lệch sang bên bao
    nhiêu thì thoát"*, mà "sang bên" chỉ có nghĩa khi đo vuông góc với chính
    đoạn bay. Quy về hệ này thì phép đặt đỉnh vòng tránh còn đúng một phép tính,
    và dấu của `ngang` cho luôn phía trái (+) hay phải (−).

    Cùng phép chiếu phẳng với `hazard_manager._he_phang` — ở quy mô vài chục NM
    sai số nhỏ hơn hẳn biên đệm 3–5 NM.
    """

    lat0: float
    lon0: float
    ux: float
    uy: float
    dai_nm: float

    @classmethod
    def tu_hai_dau(cls, a: tuple[float, float], b: tuple[float, float]) -> _KhungDoan:
        k = math.cos(math.radians(a[0])) or 1e-9
        e = (b[1] - a[1]) * 60.0 * k
        n = (b[0] - a[0]) * 60.0
        d = math.hypot(e, n) or 1e-9
        return cls(a[0], a[1], e / d, n / d, d)

    def chieu(self, lat: float, lon: float) -> tuple[float, float]:
        """(lat, lon) -> (dọc NM, ngang NM). `ngang` dương = phía TRÁI A→B."""
        k = math.cos(math.radians(self.lat0)) or 1e-9
        e = (lon - self.lon0) * 60.0 * k
        n = (lat - self.lat0) * 60.0
        return (e * self.ux + n * self.uy, -e * self.uy + n * self.ux)

    def nguoc(self, doc: float, ngang: float) -> tuple[float, float]:
        """(dọc NM, ngang NM) -> (lat, lon)."""
        k = math.cos(math.radians(self.lat0)) or 1e-9
        e = doc * self.ux - ngang * self.uy
        n = doc * self.uy + ngang * self.ux
        return (self.lat0 + n / 60.0, self.lon0 + e / 60.0 / k)


# ---------------------------------------------------------------------------
# Tầng 1 — đổi phương thức theo TÊN vùng
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class DoiPhuongThuc:
    """Một thay đổi phương thức do một vùng quân sự hoạt động.

    `kieu` là `KHU_CHO` hoặc `SID`. `doi_tuong` là thứ bị ảnh hưởng (điểm chờ
    `TEGAR`, hay SID `PTH 9M`); `thay_bang` là thứ dùng thay, rỗng nếu hồ sơ chỉ
    nói "dừng" mà không chỉ ra phương án thay.
    """

    ma_vung: str
    kieu: str
    doi_tuong: str
    thay_bang: str
    nguon: str
    can_xac_nhan: bool = False

    @property
    def ly_do(self) -> str:
        if self.thay_bang:
            viec = f"{self.doi_tuong} đổi sang {self.thay_bang}"
        else:
            viec = f"{self.doi_tuong} tạm dừng"
        return ly_do_sua(self.ma_vung, viec)

    def thanh_dict(self) -> dict[str, Any]:
        return {
            "ma_vung": self.ma_vung,
            "kieu": self.kieu,
            "doi_tuong": self.doi_tuong,
            "thay_bang": self.thay_bang,
            "nguon": self.nguon,
            "can_xac_nhan": self.can_xac_nhan,
        }


# ---------------------------------------------------------------------------
# Tầng 2 — tránh hình học tiếp tuyến
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class TranhHinhHoc:
    """Một vòng tránh tiếp tuyến quanh vùng + biên đệm."""

    ma_vung_chan: tuple[str, ...]
    hdg_deg: float
    diem_tiep_tuyen: tuple[float, float]
    them_nm: float
    ten_nhap_lai: str = ""
    #: Ứng viên đã dựng / đã bị loại — để giải trình, không dùng để quyết định.
    thong_ke: dict[str, Any] = field(default_factory=dict)

    @property
    def ly_do(self) -> str:
        return ly_do_sua(
            "+".join(self.ma_vung_chan),
            f"vòng tiếp tuyến hướng {self.hdg_deg:.0f}°, dài thêm {self.them_nm:.1f} NM",
        )


class BoGiaiDinhTuyen:
    """Hai tầng tránh SUA/FUA. Trộn vào `AppController` qua `ctl`."""

    def __init__(self, ctl: Any) -> None:
        self.ctl = ctl
        #: Lần gọi `tranh_hinh_hoc` gần nhất có đầu đoạn/đích NẰM TRONG vùng
        #: không. Rỗng = không. Để bên gọi nói đúng lý do thay vì gộp mọi kiểu
        #: thất bại thành "không dựng được vòng tránh".
        self.dau_cuoi_trong_vung: dict[str, Any] = {}
        #: Thống kê dò ứng viên của lần `tranh_hinh_hoc` gần nhất, GIỮ CẢ KHI
        #: thất bại — xem ghi chú tại chỗ gán trong `tranh_hinh_hoc`.
        self.thong_ke_lan_cuoi: dict[str, Any] = {}

    # -- tiện ích ---------------------------------------------------------
    @property
    def _so(self) -> Any:
        """Sổ vùng nguy hiểm, hoặc None khi bộ điều hành chưa dựng xong."""
        return getattr(self.ctl, "vung_nguy_hiem", None)

    @property
    def _cau_hinh(self) -> dict[str, Any]:
        return getattr(getattr(self.ctl, "atc", None), "cau_hinh", None) or {}

    # ------------------------------------------------------------------
    # TẦNG 1
    # ------------------------------------------------------------------
    def bang_vung(self) -> dict[str, tuple[DoiPhuongThuc, ...]]:
        """Chỉ mục **tên vùng → các thay đổi phương thức**.

        Đọc từ hồ sơ luật, KHÔNG gõ tay. Hai nguồn trong cùng một tệp:

        * ``khu_cho.thay_the_fua`` — khoá theo ĐIỂM CHỜ, điều kiện nằm trong
          trường `khi` dưới dạng câu tiếng Việt (``"KV466C hoạt động"``). Lấy mã
          vùng ra bằng :data:`_RE_MA_VUNG` và chỉ nhận khi câu nói "hoạt động";
          nhờ vậy hàng ``MOXEB → GUTAX`` (khu chờ hỏng, không phải vùng quân sự)
          tự rơi ra ngoài.
        * ``chan_sid_theo_fua`` — khoá thẳng theo MÃ VÙNG, vì Bảng 40b vốn phát
          biểu theo chiều đó.

        Trả dict rỗng nếu hồ sơ luật chưa nạp — bộ điều hành vẫn phải chạy.
        """
        kho = self._cau_hinh
        ra: dict[str, list[DoiPhuongThuc]] = {}

        goc_cho = (kho.get("khu_cho") or {}).get("thay_the_fua") or {}
        nguon_cho = str(goc_cho.get("_nguon") or "khu_cho.thay_the_fua")
        for diem, h in goc_cho.items():
            if diem.startswith("_") or not isinstance(h, dict):
                continue
            khi = str(h.get("khi") or "")
            if not _RE_HOAT_DONG.search(khi):
                continue
            for ma in _RE_MA_VUNG.findall(khi.upper()):
                ra.setdefault(ma, []).append(DoiPhuongThuc(
                    ma_vung=ma, kieu="KHU_CHO", doi_tuong=diem.upper(),
                    thay_bang=str(h.get("thay_bang") or "").upper(),
                    nguon=nguon_cho,
                ))

        goc_sid = kho.get("chan_sid_theo_fua") or {}
        for ma, h in goc_sid.items():
            if ma.startswith("_") or not isinstance(h, dict):
                continue
            for sid in h.get("chan") or ():
                ra.setdefault(ma.upper(), []).append(DoiPhuongThuc(
                    ma_vung=ma.upper(), kieu="SID", doi_tuong=str(sid).upper(),
                    thay_bang=str(h.get("thay_bang") or "").upper(),
                    nguon=str(h.get("nguon") or "chan_sid_theo_fua"),
                    can_xac_nhan=bool(h.get("can_xac_nhan")),
                ))

        return {k: tuple(v) for k, v in ra.items()}

    def doi_phuong_thuc(self, fua: dict[str, str] | None = None
                        ) -> tuple[DoiPhuongThuc, ...]:
        """Các thay đổi phương thức đang HIỆU LỰC, theo vùng nào đang bật.

        Một vùng coi là đang hoạt động khi `fua[ma] == "ON"` **hoặc** sổ vùng
        nguy hiểm báo bật. Hỏi cả hai nguồn là cố ý: `trang_thai_fua` nhận cả
        tên vùng không có trong sổ, còn sổ thì nhận cả vùng bật từ bảng SUA/FUA
        trên giao diện. Thiếu một bên là bỏ sót đúng kiểu lỗi "không hỏng, chỉ
        là không làm gì".
        """
        fua = {k.upper(): str(v).upper() for k, v in (fua or {}).items()}
        so = self._so
        ra: list[DoiPhuongThuc] = []
        for ma, ds in sorted(self.bang_vung().items()):
            bat = fua.get(ma) == "ON" or bool(so is not None and so.dang_bat(ma))
            if bat:
                ra.extend(ds)
        return tuple(ra)

    def sid_bi_chan(self, fua: dict[str, str] | None = None) -> dict[str, str]:
        """SID đang bị chặn → SID thay thế (rỗng nếu hồ sơ không chỉ phương án).

        Tách riêng vì phía đi (`TWR`/`DMAN`) chỉ cần đúng câu hỏi này, còn phía
        đến dùng `doi_phuong_thuc()`.
        """
        return {
            d.doi_tuong: d.thay_bang
            for d in self.doi_phuong_thuc(fua) if d.kieu == "SID"
        }

    # ------------------------------------------------------------------
    # TẦNG 2
    # ------------------------------------------------------------------
    @staticmethod
    def _ung_vien(v: Any, khung: _KhungDoan) -> list[list[tuple[float, float]]]:
        """Ứng viên đỉnh vòng tránh quanh MỘT vùng, nhóm theo phía.

        Trả hai danh sách — phía TRÁI rồi phía PHẢI của đoạn A→B — mỗi danh sách
        xếp theo khoảng lệch ngang TĂNG DẦN (xem :data:`SO_BAC_NOI_RONG`). Bên
        gọi lấy phần tử thông ĐẦU TIÊN của mỗi phía là được vòng ngắn nhất phía
        đó.

        Đỉnh đặt tại GIỮA bề rộng dọc của vùng chứ không tại đỉnh đa giác: vòng
        tránh cân hai bên thì cùng một khoảng lệch đã thoát được cả hai chặng,
        trong khi đặt lệch về một đầu thì chặng bên kia phải lệch xa hơn nhiều.

        Với vùng LÕM, `mep` dưới đây vẫn là mép xa nhất nên khoảng lệch không
        bao giờ thiếu; chỉ là có thể thừa. Thừa thì vòng dài hơn mức cần, còn
        thiếu thì đâm vào vùng — chọn hướng sai an toàn.
        """
        bien = float(v.buffer_nm) + BIEN_TRANH_THEM_NM
        if v.tam is not None:
            doc_c, ngang_c = khung.chieu(v.tam[0], v.tam[1])
            neo = doc_c
            mep = {1: ngang_c + float(v.ban_kinh_nm),
                   -1: -ngang_c + float(v.ban_kinh_nm)}
        else:
            pts = [khung.chieu(la, lo) for la, lo in v.dinh]
            neo = (min(p[0] for p in pts) + max(p[0] for p in pts)) / 2.0
            mep = {1: max(p[1] for p in pts), -1: max(-p[1] for p in pts)}

        ra: list[list[tuple[float, float]]] = []
        for phia in (1, -1):
            ds = []
            for k in range(SO_BAC_NOI_RONG):
                lech = mep[phia] + bien * (HE_SO_NOI_RONG ** k)
                ds.append(khung.nguoc(neo, phia * lech))
            ra.append(ds)
        return ra

    def doan_bi_chan(self, tb: Any, tam_nhin_nm: float = TAM_NHIN_MACH_NM
                     ) -> tuple[float, float, str] | None:
        """Đoạn ĐẦU TIÊN trên mạch bay bị một vùng đang bật chặn.

        Trả ``(lat_den, lon_den, ten_den)`` — đầu CUỐI của đoạn bị chặn — hoặc
        None nếu cả phần mạch trong tầm nhìn đều thông.

        DÒ THEO MẠCH BAY THẬT, KHÔNG PHẢI ĐƯỜNG THẲNG TỚI IF. Tàu bay bám `LNAV`
        trên STAR nhiều chặng gấp khúc; hỏi "đường thẳng từ đây tới IF có cắt
        vùng không" vừa báo động giả ở chặng tàu bay không hề bay qua, vừa bỏ
        sót vùng nằm trên một chặng gấp khúc phía trước. Dò từ vị trí hiện tại
        tới lộ điểm đang hoạt động rồi lần theo từng chặng kế tiếp.

        Chặng ĐẦU (vị trí hiện tại → lộ điểm đang hoạt động) luôn được xét kể cả
        khi `LNAV` đã tắt do vector: lúc đó nó chính là đoạn tàu bay sẽ bay nếu
        nhập lại mạch, nên phải biết nó còn bị chặn hay không mới quyết được bao
        giờ cho nhập lại.
        """
        so = self._so
        if so is None or not so.vung_bat():
            return None                      # không vùng nào bật -> khỏi dò
        lo = getattr(tb, "lo_diem", ()) or ()
        if not lo:
            return None
        i = max(0, int(getattr(tb, "iactwp", -1)))
        if i >= len(lo):
            return None
        alt = float(tb.alt_ft)
        a = (float(tb.lat), float(tb.lon))
        con_lai = float(tam_nhin_nm)
        for k in range(i, len(lo)):
            if con_lai <= 0.0:
                break
            w = lo[k]
            b = (float(w[1]), float(w[2]))
            dai = cu_ly_nm(a[0], a[1], b[0], b[1])
            # CẮT TẦM NHÌN BÊN TRONG CHẶNG, không chỉ ở mút chặng. Bản đầu cộng
            # cự ly RỒI mới kiểm, nên một chặng dài 130 NM vẫn bị dò trọn vẹn
            # dưới tầm nhìn 20 NM và báo một vùng cách 124 NM phía trước. Chặng
            # STAR đường dài dài hơn tầm nhìn là chuyện thường, nên lỗi này
            # không phải trường hợp biên.
            if dai > con_lai:
                t = con_lai / dai if dai > 0.0 else 0.0
                b = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
                if so.vung_cat_doan(a[0], a[1], b[0], b[1], alt):
                    return (float(w[1]), float(w[2]), str(w[0]))
                break
            if so.vung_cat_doan(a[0], a[1], b[0], b[1], alt):
                return (b[0], b[1], str(w[0]))
            con_lai -= dai
            a = b
        return None

    def diem_nhap_lai_thoang(
        self, tb: Any, tam_nhin_nm: float = TAM_NHIN_MACH_NM
    ) -> tuple[float, float, str] | None:
        """Lộ điểm PHÍA TRƯỚC đầu tiên nằm ngoài mọi vùng, SAU một lộ điểm kẹt.

        Trả ``(lat, lon, ten)`` hoặc None.

        Dùng khi chính lộ điểm đích nằm trong vùng. Lúc đó `tranh_hinh_hoc`
        không thể có phương án — mọi đỉnh vòng tránh đều hỏng ở chặng cuối, vì
        chặng cuối kết thúc bên trong vùng. Nhưng tàu bay **không buộc phải
        tới lộ điểm đó**: bỏ nó và nhập lại ở lộ điểm kế tiếp còn thoáng chính
        là việc KSVKL vẫn làm ("proceed direct <lộ điểm sau>").

        PHẢI CÓ MỘT LỘ ĐIỂM KẸT TRƯỚC ĐÃ. Trả None khi phần mạch trong tầm nhìn
        không có lộ điểm nào nằm trong vùng: khi ấy đích vẫn dùng được, cái
        chặn chỉ là vùng nằm giữa chặng, và đó là ca của `tranh_hinh_hoc` chứ
        không phải ca bỏ lộ điểm. Thiếu điều kiện này thì hàm trả về chính lộ
        điểm đang nhắm và lệnh vector thành vô nghĩa.

        CHỈ XÉT PHÍA TRƯỚC, lọc theo ``iactwp``. Lộ điểm đã bay qua vẫn nằm
        nguyên trong `lo_diem`, nên bỏ phép lọc này là trả về một điểm SAU
        LƯNG. Đo 30/12/2026 trên `VVLT-WX-GATE-B`: lúc ổ mây sinh ra
        (t=481 s) HVN1901 đã qua UNVOR 2,1 NM và đang xa dần, mà UNVOR là lộ
        điểm **số 1** của chính mạch bay đó — đồng thời là cửa thay thế mà
        `weather_gate` đề nghị. Lái về đó là `DIRECT` ngược, kiểu lệnh đã làm
        engine xoá tàu bay lành lặn giữa đường.
        """
        so = self._so
        if so is None or not so.vung_bat():
            return None
        lo = getattr(tb, "lo_diem", ()) or ()
        if not lo:
            return None
        i = max(0, int(getattr(tb, "iactwp", -1)))
        if i >= len(lo):
            return None
        alt = float(tb.alt_ft)
        con_lai = float(tam_nhin_nm)
        a = (float(tb.lat), float(tb.lon))
        da_gap_ket = False
        for k in range(i, len(lo)):
            w = lo[k]
            b = (float(w[1]), float(w[2]))
            con_lai -= cu_ly_nm(a[0], a[1], b[0], b[1])
            a = b
            if con_lai <= 0.0:
                return None
            if so.vung_chua_diem(b[0], b[1], alt):
                da_gap_ket = True
                continue
            if da_gap_ket:
                return (b[0], b[1], str(w[0]))
        return None

    def tranh_hinh_hoc(
        self,
        tb: Any,
        den_lat: float,
        den_lon: float,
        truc: Any = None,
        giu_phia_nam: bool = True,
        ten_nhap_lai: str = "",
        cho_phep_hdg: Any = None,
    ) -> TranhHinhHoc | None:
        """Vòng tránh cho đoạn bay từ vị trí hiện tại tới (den_lat, den_lon).

        Trả None khi **không cần tránh** (đoạn đã thông) và cũng khi **không
        tránh được** — hai việc khác nhau, phân biệt bằng `thong_ke` của kết
        quả hoặc bằng cách hỏi `so.duong_thong()` trước. Bên gọi coi None là
        "tầng 2 không giúp được" rồi leo lên vòng chờ, đúng nhịp ba tầng M3.

        Chỉ dựng vòng MỘT ĐIỂM (A → C → B). Vùng phức tạp cần hai điểm trở lên
        thì mô-đun này bó tay và nói thẳng — thà không có phương án còn hơn một
        phương án mà lớp chặn sẽ bác, cùng nguyên tắc với `candidate_solver`.

        HAI PHÉP KIỂM TC-20, ĐỪNG LẪN:

        * ``giu_phia_nam`` + ``truc`` — phép kiểm VỊ TRÍ tuyệt đối: đỉnh vòng
          tránh phải nằm phía Nam trục. Chỉ đúng TRONG khu vực tiếp cận ARR LT.
        * ``cho_phep_hdg`` — hàm lọc HƯỚNG, truyền thẳng
          `AppController.huong_an_toan`. Đây mới là TC-20 thật của dự án, và nó
          rộng hơn: "đã ở phía Nam" HOẶC "đang quay VỀ phía Nam".

        Vì sao dùng cái thứ hai ở `delay_tiers._tranh_sua` — và một đính chính:
        ban đầu tưởng phép kiểm vị trí là thủ phạm làm 7/7 chuyến của kịch bản
        ứng suất DOVIN không vòng được. **Sai.** Đo lại 29/12/2026: thủ phạm là
        lộ điểm đích nằm trong vùng (xem `dau_cuoi_trong_vung`); đặt vùng đúng
        chỗ thì ``giu_phia_nam=True`` cũng tìm ra phương án (đỉnh lệch 9,3 NM về
        phía NAM trục, dù tàu bay đang ở 18 NM phía BẮC).

        Vẫn chọn lọc-theo-hướng vì hai lẽ, KHÔNG phải vì phép đo trên:
        (1) `huong_an_toan` là nguồn DUY NHẤT của TC-20 trong dự án và `HDG` nào
        cũng phải qua nó, nên lọc ngay trong lúc dò thì không bao giờ chọn phải
        phương án sẽ bị bác; (2) phép kiểm vị trí tuyệt đối chặt hơn TC-20 thật
        và sẽ chặn nhầm ở ngoài khu vực tiếp cận ARR LT, nơi chính mạch công bố
        đã nằm phía Bắc trục.
        """
        so = self._so
        if so is None:
            return None
        a = (float(tb.lat), float(tb.lon))
        b = (float(den_lat), float(den_lon))
        alt = float(tb.alt_ft)

        chan = so.vung_cat_doan(a[0], a[1], b[0], b[1], alt)
        if not chan:
            # DỌN thống kê: hai lối thoát sớm không hề dò ứng viên nào, nên để
            # nguyên trị số của lần gọi TRƯỚC là bày ra một con số lạc. Ghi chú
            # chẩn đoán ở `delay_tiers._tranh_sua` in thẳng biến này, và hàm
            # được gọi HAI lần mỗi tick (đích cũ rồi đích nhập lại) — chính bài
            # `test_thong_ke_khong_de_lai_tri_so_lac` bắt được lỗi này.
            self.thong_ke_lan_cuoi = {}
            return None                      # đoạn đã thông, không cần tránh

        # HAI ĐẦU ĐOẠN NẰM TRONG VÙNG — phân biệt cho bằng được, vì nó KHÔNG
        # phải "không tìm ra vòng tránh". Nếu chính lộ điểm đích (hoặc vị trí
        # hiện tại) đã nằm trong vùng + biên đệm thì MỌI đỉnh vòng tránh đều
        # hỏng ở chặng cuối, và dò thêm chỉ tốn công. Về nghiệp vụ đây là xung
        # đột giữa mạch bay và vùng trời — phải hiệp đồng hoặc sửa kịch bản, chứ
        # vector chiến thuật không gỡ được.
        #
        # Tự bẫy mình 29/12/2026: đặt ổ mây thử cách UNVOR 11,2 NM trong khi
        # bán kính + biên đệm là 13 NM, rồi đọc thông báo "không giữ được phía
        # Nam trục" và đi sửa nhầm TC-20. Thông báo đúng phải nói rõ đầu nào kẹt.
        trong_dau = [v.ma for v in chan if v.chua_diem(a[0], a[1], alt)]
        trong_cuoi = [v.ma for v in chan if v.chua_diem(b[0], b[1], alt)]
        if trong_dau or trong_cuoi:
            self.dau_cuoi_trong_vung = {
                "dau": sorted(trong_dau), "cuoi": sorted(trong_cuoi),
                "den": ten_nhap_lai,
            }
            self.thong_ke_lan_cuoi = {}
            return None
        self.dau_cuoi_trong_vung = {}

        thang_nm = cu_ly_nm(a[0], a[1], b[0], b[1])
        ma_chan = tuple(sorted(v.ma for v in chan))
        khung = _KhungDoan.tu_hai_dau(a, b)
        dung = loai_bac = loai_vung = loai_hdg = 0
        tot: tuple[float, tuple[float, float], float] | None = None

        for v in chan:
            if not v.dinh and v.tam is None:
                continue                     # vùng chỉ có TÊN -> tầng 1 lo
            for mot_phia in self._ung_vien(v, khung):
                for c in mot_phia:
                    dung += 1
                    # TC-20: đỉnh vòng tránh phải nằm phía NAM trục tim kéo dài.
                    # Kiểm VỊ TRÍ chứ không kiểm hướng tức thời — cùng lý do đã
                    # ghi ở `orbit._vong_giu_phia_nam`.
                    if giu_phia_nam and truc is not None \
                            and truc.lech_nam_nm(c[0], c[1]) <= 0.0:
                        loai_bac += 1
                        continue
                    # Cả HAI chặng phải thông qua MỌI vùng đang bật, không chỉ
                    # vùng đang vòng tránh: né VVD32 mà đâm vào ổ mây kề bên thì
                    # vô nghĩa. `duong_thong` không phân biệt loại vùng nên khe
                    # hẹp giữa hai vùng tự động bị coi là bịt.
                    if not (so.duong_thong(a[0], a[1], c[0], c[1], alt)
                            and so.duong_thong(c[0], c[1], b[0], b[1], alt)):
                        loai_vung += 1
                        continue
                    hdg = phuong_vi_deg(a[0], a[1], c[0], c[1]) % 360.0
                    # Lọc hướng TRƯỚC khi chấm điểm, không phải sau: chấm xong
                    # mới lọc thì phía ngắn hơn bị TC-20 bác sẽ che mất phía kia
                    # vốn hợp lệ, và kết quả là "không có phương án" oan.
                    if cho_phep_hdg is not None and not cho_phep_hdg(hdg):
                        loai_hdg += 1
                        continue
                    them = (cu_ly_nm(a[0], a[1], c[0], c[1])
                            + cu_ly_nm(c[0], c[1], b[0], b[1]) - thang_nm)
                    if tot is None or them < tot[0]:
                        tot = (them, c, hdg)
                    break                    # bậc đầu tiên thông = ngắn nhất phía này

        thong_ke = {"ung_vien": dung, "loai_bac_truc": loai_bac,
                    "loai_cham_vung": loai_vung, "loai_huong": loai_hdg,
                    "thang_nm": round(thang_nm, 2)}
        # GIỮ LẠI THỐNG KÊ CẢ KHI THẤT BẠI. Bản trước chỉ gắn `thong_ke` vào kết
        # quả THÀNH CÔNG, nên ca "không có phương án" — ca duy nhất cần chẩn —
        # lại là ca duy nhất không có số liệu. Mất một lượt đo ngày 30/12/2026 vì
        # chuyện đó: biết `tranh_hinh_hoc` trả None mà không biết nó loại ứng
        # viên vì chạm vùng hay vì TC-20, hai thứ phải sửa theo hai hướng ngược
        # nhau. Cùng lý lẽ với `dau_cuoi_trong_vung` ngay trên.
        self.thong_ke_lan_cuoi = thong_ke
        if tot is None:
            return None
        them, c, hdg = tot
        return TranhHinhHoc(
            ma_vung_chan=ma_chan,
            hdg_deg=hdg,
            diem_tiep_tuyen=c,
            them_nm=them,
            ten_nhap_lai=ten_nhap_lai,
            thong_ke=thong_ke,
        )

    # ------------------------------------------------------------------
    # báo cáo
    # ------------------------------------------------------------------
    def tom_tat(self, fua: dict[str, str] | None = None) -> list[str]:
        """Dòng cho `VATC_STATUS`. Rỗng khi không có vùng nào đang đổi gì."""
        ds = self.doi_phuong_thuc(fua)
        if not ds:
            return []
        dong = [f"Tránh {TU_KHOA_ATWI}: {len(ds)} thay đổi phương thức đang hiệu lực"]
        for d in ds:
            co = " [cần xác nhận]" if d.can_xac_nhan else ""
            dong.append(
                f"   {d.ma_vung} · {d.kieu} {d.doi_tuong}"
                f"{(' → ' + d.thay_bang) if d.thay_bang else ' → tạm dừng'}{co}"
            )
        return dong
