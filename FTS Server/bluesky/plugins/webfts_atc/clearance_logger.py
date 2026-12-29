"""Nhật ký huấn lệnh của KSVKL ảo — JSONL, kèm khung xuất `.scn` để phát lại.

Vì sao JSONL chứ không phải CSV hay log văn bản: mỗi dòng là một bản ghi độc
lập, ghi xong là `flush` — nếu tiến trình chết giữa chừng, phần đã ghi vẫn đọc
được. Đó là yêu cầu bắt buộc với dịch vụ chạy nền (máy dev = máy production).

Hai đầu ra:

 - :meth:`ClearanceLogger.ghi` — một dòng JSON cho mỗi quyết định. Chế độ
   `SHADOW` ghi ``da_phat: false``, nên so hai lượt chạy SHADOW/RULE_ONLY là so
   hai tệp cùng định dạng.
 - :meth:`ClearanceLogger.xuat_scn` — dựng lại một `.scn` phát lại đúng những
   huấn lệnh đã phát, theo dấu thời gian mô phỏng.

AN TOÀN:
 - Không bao giờ ghi khoá API hay nội dung `.env`. :meth:`ghi` lọc mọi khoá có
   tên khớp :data:`KHOA_NHAY_CAM` ở mọi tầng của ``ghi_chu``.
 - Mọi thao tác tệp đều nuốt lỗi I/O: nhật ký hỏng KHÔNG được làm sập mô phỏng.
   Lỗi đầu tiên được đếm vào :attr:`so_loi_ghi` và in một lần duy nhất.
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

#: Tên khoá bị loại khỏi `ghi_chu` trước khi ghi xuống đĩa.
KHOA_NHAY_CAM = re.compile(
    r"(api[_-]?key|secret|token|password|passwd|authorization|bearer)", re.IGNORECASE
)

CHE_DO_MASK = "<đã lược bỏ>"


def _loc_nhay_cam(gia_tri: Any, do_sau: int = 0) -> Any:
    """Thay giá trị của mọi khoá nhạy cảm bằng chuỗi che. Đệ quy có giới hạn."""
    if do_sau > 8:
        return CHE_DO_MASK
    if isinstance(gia_tri, dict):
        return {
            k: (
                CHE_DO_MASK
                if KHOA_NHAY_CAM.search(str(k))
                else _loc_nhay_cam(v, do_sau + 1)
            )
            for k, v in gia_tri.items()
        }
    if isinstance(gia_tri, (list, tuple)):
        return [_loc_nhay_cam(v, do_sau + 1) for v in gia_tri]
    return gia_tri


@dataclass
class BanGhi:
    """Một bản ghi huấn lệnh."""

    t_sim: float
    t_thuc: str
    callsign: str
    lenh: str
    tham_so: str
    che_do: str
    da_phat: bool
    pha: str = ""
    ly_do: str = ""
    ghi_chu: dict[str, Any] | None = None
    #: Nhãn phân loại quyết định: SEQUENCING, ORBIT, HOLD, MIL_AVOID, WX_AVOID,
    #: RWY_SWING, AI_SUPERVISOR. Bản ghi CÓ nhãn mới được đẩy lên giao diện —
    #: xem `dat_bo_phat()`. Không nhãn thì chỉ nằm trong tệp JSONL như cũ.
    nhan: str = ""

    def thanh_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {
            "t_sim": round(self.t_sim, 3),
            "t_thuc": self.t_thuc,
            "callsign": self.callsign,
            "lenh": self.lenh,
            "tham_so": self.tham_so,
            "che_do": self.che_do,
            "da_phat": self.da_phat,
        }
        if self.nhan:
            d["nhan"] = self.nhan
        if self.pha:
            d["pha"] = self.pha
        if self.ly_do:
            d["ly_do"] = self.ly_do
        if self.ghi_chu:
            d["ghi_chu"] = _loc_nhay_cam(self.ghi_chu)
        return d

    def dong_scn(self) -> str:
        """Dòng `.scn` tương ứng: ``HH:MM:SS.ss> LENH callsign tham_so``."""
        return f"{_gio_scn(self.t_sim)}>{self.lenh} {self.callsign} {self.tham_so}".rstrip()


def _gio_scn(t_sim: float) -> str:
    """Đổi giây mô phỏng sang dấu thời gian `.scn` ``HH:MM:SS.ss``."""
    t = max(0.0, float(t_sim))
    gio, con = divmod(t, 3600.0)
    phut, giay = divmod(con, 60.0)
    return f"{int(gio):02d}:{int(phut):02d}:{giay:05.2f}"


class ClearanceLogger:
    """Ghi nhật ký huấn lệnh ra JSONL và dựng được `.scn` phát lại.

    Mặc định KHÔNG mở tệp — gọi :meth:`bat_dau` để mở. Nhờ vậy plugin nạp được
    mà không tạo tệp nào khi còn TẮT.
    """

    def __init__(self, thu_muc: Path | None = None, tien_to: str = "vatc") -> None:
        self.thu_muc = Path(thu_muc) if thu_muc else None
        self.tien_to = tien_to
        self.duong_dan: Path | None = None
        self._f = None
        self._ban_ghi: list[BanGhi] = []
        self.so_loi_ghi = 0
        self._da_bao_loi = False
        # Kênh đẩy bản ghi có nhãn lên giao diện — xem `dat_bo_phat()`.
        self._bo_phat = None
        self._phat_toi_da = 6
        self._phat_giay = -1
        self._phat_dem = 0
        self.so_phat_bo_qua = 0
        self.so_loi_phat = 0
        self._da_bao_loi_phat = False

    # -- vòng đời ----------------------------------------------------------

    @property
    def dang_mo(self) -> bool:
        return self._f is not None

    def bat_dau(self, thu_muc: Path | None = None, nhan: str = "") -> Path | None:
        """Mở tệp JSONL mới. Trả về đường dẫn, hoặc None nếu không mở được."""
        self.dong()
        thu_muc = Path(thu_muc) if thu_muc else self.thu_muc
        if thu_muc is None:
            return None
        dau_thoi_gian = datetime.now().strftime("%Y%m%d_%H%M%S")
        ten = f"{self.tien_to}_{dau_thoi_gian}{('_' + nhan) if nhan else ''}.jsonl"
        try:
            thu_muc.mkdir(parents=True, exist_ok=True)
            self.duong_dan = thu_muc / ten
            self._f = self.duong_dan.open("a", encoding="utf-8")
        except OSError as e:
            self._bao_loi(f"không mở được nhật ký: {e}")
            self.duong_dan = None
            self._f = None
        return self.duong_dan

    def dong(self) -> None:
        if self._f is not None:
            try:
                self._f.close()
            except OSError:
                pass
            self._f = None

    def xoa_sach(self) -> None:
        """Xoá bộ nhớ đệm bản ghi và đóng tệp. Gọi khi `RESET`/`IC`."""
        self.dong()
        self._ban_ghi.clear()
        self.duong_dan = None
        # Đặt lại van tốc độ — thời gian sim quay về 0 nên cửa sổ đếm cũ vô
        # nghĩa. GIỮ `_bo_phat`: giao diện vẫn đang nghe, chỉ mô phỏng nạp lại.
        self._phat_giay, self._phat_dem = -1, 0

    # -- ghi ---------------------------------------------------------------

    def ghi(
        self,
        t_sim: float,
        callsign: str,
        lenh: str,
        tham_so: str = "",
        che_do: str = "",
        da_phat: bool = False,
        pha: str = "",
        ly_do: str = "",
        ghi_chu: dict[str, Any] | None = None,
        nhan: str = "",
    ) -> BanGhi:
        """Ghi một huấn lệnh. Luôn trả về bản ghi, kể cả khi ghi đĩa thất bại."""
        bg = BanGhi(
            nhan=(nhan or "").upper(),
            t_sim=float(t_sim),
            t_thuc=datetime.now(UTC).isoformat(timespec="milliseconds"),
            callsign=(callsign or "").upper(),
            lenh=(lenh or "").upper(),
            tham_so=tham_so or "",
            che_do=che_do or "",
            da_phat=bool(da_phat),
            pha=pha or "",
            ly_do=ly_do or "",
            ghi_chu=ghi_chu,
        )
        self._ban_ghi.append(bg)
        if self._f is not None:
            try:
                self._f.write(json.dumps(bg.thanh_dict(), ensure_ascii=False) + "\n")
                self._f.flush()
                os.fsync(self._f.fileno())
            except Exception as e:  # noqa: BLE001
                # Cố ý bắt rộng: lời hứa của mô-đun là nhật ký KHÔNG BAO GIỜ làm
                # sập mô phỏng. Một đối tượng lạ trong `ghi_chu` có thể ném bất
                # kỳ ngoại lệ nào khi serialise, không chỉ OSError/TypeError.
                self._bao_loi(f"không ghi được bản ghi: {type(e).__name__}: {e}")
        self._phat(bg)
        return bg

    # -- đẩy lên giao diện -------------------------------------------------

    def dat_bo_phat(self, bo_phat, moi_giay_toi_da: int = 6) -> None:
        """Đăng ký hàm đẩy bản ghi CÓ NHÃN ra ngoài (lên giao diện).

        VÌ SAO CHỈ BẢN GHI CÓ NHÃN: bộ điều khiển phát tới 8 lệnh mỗi giây, phần
        lớn là chỉnh tốc độ vụn. Đẩy hết lên giao diện thì vừa ngập màn hình vừa
        nghẽn kênh — mà kênh này đi chung đường ``ECHO`` với mọi thứ khác của
        engine. Nhãn (`SEQUENCING`, `ORBIT`, `HOLD`, `MIL_AVOID`, `WX_AVOID`,
        `RWY_SWING`, `AI_SUPERVISOR`) đánh dấu đúng các quyết định cấp chiến
        thuật — thứ người trực cần thấy và cần giải trình được.

        `moi_giay_toi_da` là van an toàn thứ hai, tính theo thời gian SIM: một
        sự kiện phức hợp (bật `VVD` lúc đang có mây) có thể sinh hàng chục bản
        ghi có nhãn trong cùng một tick. Phần vượt KHÔNG mất — vẫn nằm đủ trong
        tệp JSONL — chỉ là không đẩy lên giao diện.

        Hàm `bo_phat` không bao giờ được làm sập mô phỏng: mọi ngoại lệ bị nuốt
        và đếm vào `so_loi_phat`, đúng lời hứa của mô-đun này.
        """
        self._bo_phat = bo_phat
        self._phat_toi_da = max(0, int(moi_giay_toi_da))

    def _phat(self, bg: BanGhi) -> None:
        if self._bo_phat is None or not bg.nhan:
            return
        giay = int(bg.t_sim)
        if giay != self._phat_giay:
            self._phat_giay, self._phat_dem = giay, 0
        if self._phat_dem >= self._phat_toi_da:
            self.so_phat_bo_qua += 1
            return
        self._phat_dem += 1
        try:
            self._bo_phat(bg.thanh_dict())
        except Exception as e:  # noqa: BLE001
            self.so_loi_phat += 1
            if not self._da_bao_loi_phat:
                self._da_bao_loi_phat = True
                self._bao_loi(f"không đẩy được bản ghi: {type(e).__name__}: {e}")

    def _bao_loi(self, thong_diep: str) -> None:
        self.so_loi_ghi += 1
        if not self._da_bao_loi:
            self._da_bao_loi = True
            print(
                f"[webfts_atc] Nhật ký huấn lệnh gặp lỗi ({thong_diep}). "
                "Mô phỏng vẫn chạy; các lỗi tiếp theo sẽ không in lại."
            )

    # -- đọc lại -----------------------------------------------------------

    @property
    def ban_ghi(self) -> tuple[BanGhi, ...]:
        return tuple(self._ban_ghi)

    def so_luong(self, chi_da_phat: bool = False) -> int:
        if chi_da_phat:
            return sum(1 for b in self._ban_ghi if b.da_phat)
        return len(self._ban_ghi)

    # -- xuất .scn ---------------------------------------------------------

    def dong_scn(self, chi_da_phat: bool = True) -> tuple[str, ...]:
        """Các dòng `.scn` dựng từ nhật ký, sắp theo thời gian mô phỏng."""
        ds = [b for b in self._ban_ghi if (b.da_phat or not chi_da_phat)]
        ds.sort(key=lambda b: b.t_sim)
        return tuple(b.dong_scn() for b in ds)

    def xuat_scn(
        self,
        duong_dan: Path,
        tieu_de: str = "",
        dong_dau: Iterable[str] = (),
        chi_da_phat: bool = True,
    ) -> Path | None:
        """Ghi tệp `.scn` phát lại. Trả về đường dẫn, hoặc None nếu lỗi.

        ``dong_dau`` dành cho phần khởi tạo kịch bản (`IC`, `CRE`, ...). Lớp nền
        này KHÔNG tự sinh phần đó: huấn lệnh chỉ có nghĩa khi phát lại trên đúng
        kịch bản gốc, và đoán lệnh khởi tạo sẽ tạo ra một tệp trông-thì-chạy-được
        nhưng sai.
        """
        duong_dan = Path(duong_dan)
        than = self.dong_scn(chi_da_phat=chi_da_phat)
        try:
            duong_dan.parent.mkdir(parents=True, exist_ok=True)
            with duong_dan.open("w", encoding="utf-8", newline="\n") as f:
                f.write(f"# {tieu_de or 'Phát lại huấn lệnh KSVKL ảo webfts_atc'}\n")
                f.write(
                    f"# Sinh {datetime.now().isoformat(timespec='seconds')} — "
                    f"{len(than)} huấn lệnh"
                    + (
                        " (chỉ lệnh ĐÃ PHÁT)"
                        if chi_da_phat
                        else " (gồm cả lệnh dự kiến)"
                    )
                    + "\n"
                )
                f.write(
                    "# CHƯA gồm lệnh khởi tạo kịch bản (IC/CRE). Phát lại trên "
                    "đúng kịch bản gốc, nếu không dấu thời gian sẽ vô nghĩa.\n"
                )
                for d in dong_dau:
                    f.write(d.rstrip() + "\n")
                for d in than:
                    f.write(d + "\n")
        except OSError as e:
            self._bao_loi(f"không xuất được .scn: {e}")
            return None
        return duong_dan

    def __repr__(self) -> str:
        return (
            f"ClearanceLogger({self.so_luong()} bản ghi, "
            f"{self.so_luong(chi_da_phat=True)} đã phát, "
            f"tệp={'—' if self.duong_dan is None else self.duong_dan.name})"
        )
