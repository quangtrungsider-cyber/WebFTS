"""Sổ đăng ký vùng nguy hiểm — dùng CHUNG cho vùng P/R/D và ổ mây CB.

VÌ SAO MỘT SỔ CHO CẢ HAI
------------------------
Vùng cấm/hạn chế/nguy hiểm và ổ mây đối lưu khác nhau về nghiệp vụ, nhưng với
bộ tìm đường tránh thì **chúng là cùng một bài toán**: một khối 3D (đa giác hoặc
hình tròn) × dải cao độ × biên đệm, có thể bật/tắt lúc chạy. Tách thành hai
mô-đun thì `reroute_solver` phải viết hai nhánh song song, và khe hẹp giữa một
ổ mây với một vùng `VVD` kề bên sẽ không ai phát hiện — đúng tình huống người
dùng dặn phải kiểm ngày 28/12/2026.

Một sổ thì câu hỏi *"đoạn bay này có lọt không"* chỉ có một câu trả lời.

MÔ-ĐUN NÀY KHÔNG PHÁT LỆNH
--------------------------
Không ``import bluesky.stack``. Chỉ trả lời câu hỏi hình học; quyết định phát
lệnh gì là việc của `reroute_solver`/`weather_avoidance`. Giữ ranh giới này thì
test chạy được mà không cần dựng engine (cùng lý do `traffic_view` tồn tại).

PHÉP CHIẾU
----------
Mọi phép đo quy về một hệ phẳng địa phương (đông/bắc, đơn vị NM) quanh tâm vùng
đang xét. Ở quy mô vài chục NM sai số phép chieu nhỏ hơn nhiều so với biên đệm
3–5 NM, nên không cần hình học cầu — đổi lại là phép giao đoạn thẳng trở thành
bài toán 2D phẳng, viết đúng được và kiểm được.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

from .airport_model import cu_ly_nm
from .prd_limits import (
    GioiHanCao,
    hang_han_che,
    ma_vung,
    quy_doi,
    tranh_hinh_hoc_mac_dinh,
)

#: Một độ vĩ ≈ 60 NM. Kinh độ phải nhân thêm cos(vĩ độ).
NM_MOI_DO_VI = 60.0

#: Biên đệm mặc định quanh vùng P/R/D (NM) — đề bài Milestone 2.
BUFFER_PRD_NM = 3.0

#: Biên đệm mặc định quanh ổ mây CB (NM) — đề bài Milestone 2.
BUFFER_CB_NM = 5.0

LOAI_PRD = "PRD"
LOAI_CB = "CB"


# ---------------------------------------------------------------------------
# Hình học phẳng địa phương
# ---------------------------------------------------------------------------
def _he_phang(lat0: float, lon0: float):
    """Trả hàm đổi (lat, lon) -> (đông NM, bắc NM) quanh gốc đã cho."""
    k = math.cos(math.radians(lat0))

    def chieu(lat: float, lon: float) -> tuple[float, float]:
        return ((lon - lon0) * NM_MOI_DO_VI * k, (lat - lat0) * NM_MOI_DO_VI)

    return chieu


def _diem_cach(lat: float, lon: float, phuong_vi_deg: float, cu_ly_nm_: float
               ) -> tuple[float, float]:
    """Điểm cách (lat, lon) một cự ly NM theo phương vị cho trước.

    Cùng phép chiếu phẳng với `_he_phang`: ở quy mô ổ mây trôi vài chục NM mỗi
    giờ, sai số phép chiếu nhỏ hơn nhiều so với biên đệm 5 NM.
    """
    d = math.radians(phuong_vi_deg)
    k = math.cos(math.radians(lat)) or 1e-9
    return (lat + cu_ly_nm_ * math.cos(d) / NM_MOI_DO_VI,
            lon + cu_ly_nm_ * math.sin(d) / NM_MOI_DO_VI / k)


def _cu_ly_diem_doan(px, py, ax, ay, bx, by) -> float:
    """Cự ly từ điểm P tới đoạn AB (cùng đơn vị với đầu vào)."""
    dx, dy = bx - ax, by - ay
    if dx == 0.0 and dy == 0.0:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def _cu_ly_doan_doan(a1, a2, b1, b2) -> float:
    """Cự ly ngắn nhất giữa hai đoạn thẳng. 0 nếu chúng cắt nhau."""
    if _cat_nhau(a1, a2, b1, b2):
        return 0.0
    return min(
        _cu_ly_diem_doan(*a1, *b1, *b2),
        _cu_ly_diem_doan(*a2, *b1, *b2),
        _cu_ly_diem_doan(*b1, *a1, *a2),
        _cu_ly_diem_doan(*b2, *a1, *a2),
    )


def _huong(a, b, c) -> float:
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _cat_nhau(p1, p2, p3, p4) -> bool:
    """Hai đoạn thẳng có cắt nhau không (kể cả chạm đầu mút)."""
    d1, d2 = _huong(p3, p4, p1), _huong(p3, p4, p2)
    d3, d4 = _huong(p1, p2, p3), _huong(p1, p2, p4)
    if ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)):
        return True
    # Trường hợp thẳng hàng: chạm mút cũng tính là cắt (an toàn hơn).
    for d, p, q, r in ((d1, p3, p4, p1), (d2, p3, p4, p2),
                       (d3, p1, p2, p3), (d4, p1, p2, p4)):
        if d == 0.0 and min(p[0], q[0]) <= r[0] <= max(p[0], q[0]) \
                and min(p[1], q[1]) <= r[1] <= max(p[1], q[1]):
            return True
    return False


def _trong_da_giac(p, dinh) -> bool:
    """Ray casting. `dinh` là danh sách điểm đã chieu, đa giác tự đóng."""
    x, y = p
    trong = False
    n = len(dinh)
    for i in range(n):
        x1, y1 = dinh[i]
        x2, y2 = dinh[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            xc = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if x < xc:
                trong = not trong
    return trong


# ---------------------------------------------------------------------------
# Vùng
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class VungNguyHiem:
    """Một vùng nguy hiểm: đa giác HOẶC hình tròn, kèm dải cao và biên đệm.

    Đa giác và hình tròn loại trừ nhau: `dinh` rỗng thì là hình tròn, và ngược
    lại. Không cho vừa-vừa, vì nửa nọ nửa kia là nguồn gốc của những phép kiểm
    chỉ chạy đúng một nhánh.
    """

    ma: str
    loai: str
    gioi_han: GioiHanCao
    dinh: tuple[tuple[float, float], ...] = ()
    tam: tuple[float, float] | None = None
    ban_kinh_nm: float = 0.0
    buffer_nm: float = BUFFER_PRD_NM
    bat: bool = False
    ten: str = ""
    #: Thời điểm sim (giây) lần gần nhất vùng đổi trạng thái/hình học. Bộ chống
    #: dao động (`runway_swing`) dùng để biết tình huống đã ổn định bao lâu.
    t_doi_s: float = 0.0
    #: Trôi theo gió: hướng (độ, hướng ổ mây ĐI TỚI) và tốc độ (kt). Chỉ dùng
    #: cho ổ mây CB. `troi_kt = 0` nghĩa là đứng yên.
    troi_huong_deg: float = 0.0
    troi_kt: float = 0.0
    #: Mốc để tính trôi: tâm GỐC và thời điểm sim đặt mốc đó.
    #:
    #: VÌ SAO TÍNH THEO DẠNG ĐÓNG, KHÔNG CỘNG DỒN MỖI TICK: cộng dồn thì vị trí
    #: phụ thuộc vào SỐ LẦN gọi, nên gọi hai lần trong cùng một giây sim là ổ mây
    #: đi gấp đôi, và `DTMULT` khác nhau cho quỹ đạo khác nhau. Tính thẳng từ mốc
    #: (`tâm_gốc + vận_tốc × (t_sim − t_mốc)`) thì kết quả CHỈ phụ thuộc `t_sim`:
    #: gọi bao nhiêu lần cũng ra một chỗ, và **giao diện tính lại bằng đúng công
    #: thức đó sẽ luôn khớp engine** thay vì trôi dần ra xa nhau.
    tam_goc: tuple[float, float] | None = None
    t_troi_goc_s: float = 0.0
    #: Vùng này có được TẦNG 2 (tránh hình học) tính tới không.
    #:
    #: QUYẾT ĐỊNH 29/12/2026 — không phải mọi vùng "đang hoạt động" đều là cấm
    #: bay. Phân loại nằm sẵn trong tiền tố mã (ICAO Annex 15 / AIP ENR 5.1):
    #: `VVP` cấm, `VVR` hạn chế, `VVD` nguy hiểm. Đo trên vết CAT062 thật
    #: (`TSNLT-S0-VVR19ON-1H`, 45 chuyến, đã lọc theo dải cao):
    #:
    #:     VVP4  (cấm, TP.HCM)       0/45 chuyến vào trong đa giác
    #:     VVR19 (hạn chế, Biên Hoà) 18/45 chuyến vào, sâu nhất 15,65 NM
    #:
    #: Tức tàu bay thật TUYỆT ĐỐI tránh vùng cấm và THƯỜNG XUYÊN bay xuyên vùng
    #: hạn chế — đúng nghĩa "hiệp đồng" mà V4.1 ghi cho KV466C/KV88. Bắt tầng 2
    #: tránh vùng `VVR` sẽ bẻ hướng 18/45 chuyến vốn bay đúng, làm mô phỏng
    #: NGHIÊM NGẶT HƠN THỰC TẾ và lệch mọi mốc KPI dựng từ vết thật.
    #:
    #: `False` KHÔNG có nghĩa vùng bị bỏ qua: tầng 1 (`reroute_solver` đổi khu
    #: chờ / dừng SID theo tên vùng) vẫn chạy, và `vung_bat()` vẫn liệt kê nó.
    tranh_hinh_hoc: bool = True
    _goc: tuple[float, float] = field(default=(0.0, 0.0), repr=False)

    def __post_init__(self) -> None:
        if not self.dinh and self.tam is None:
            raise ValueError(f"{self.ma}: phải có đa giác hoặc tâm+bán kính")
        if self.dinh and self.tam is not None:
            raise ValueError(f"{self.ma}: không được vừa đa giác vừa hình tròn")
        if self.tam is not None and self.ban_kinh_nm <= 0:
            raise ValueError(f"{self.ma}: bán kính phải dương")
        object.__setattr__(self, "_goc", self.tam or self.dinh[0])

    # -- hình học ---------------------------------------------------------
    def _chieu_dinh(self):
        c = _he_phang(*self._goc)
        return [c(la, lo) for la, lo in self.dinh]

    def cu_ly_toi_bien_nm(self, lat: float, lon: float) -> float:
        """Cự ly từ điểm tới BIÊN vùng. Âm nếu điểm nằm trong vùng."""
        if self.tam is not None:
            return cu_ly_nm(self.tam[0], self.tam[1], lat, lon) - self.ban_kinh_nm
        c = _he_phang(*self._goc)
        p = c(lat, lon)
        dinh = self._chieu_dinh()
        d = min(
            _cu_ly_diem_doan(*p, *dinh[i], *dinh[(i + 1) % len(dinh)])
            for i in range(len(dinh))
        )
        return -d if _trong_da_giac(p, dinh) else d

    def chua_diem(self, lat: float, lon: float, alt_ft: float | None = None) -> bool:
        """Điểm có nằm trong vùng + biên đệm (và trong dải cao) không?"""
        if alt_ft is not None and not self.gioi_han.chua_do_cao(alt_ft):
            return False
        return self.cu_ly_toi_bien_nm(lat, lon) <= self.buffer_nm

    def cat_doan(self, lat1, lon1, lat2, lon2, alt_ft: float | None = None) -> bool:
        """Đoạn bay thẳng có chạm vùng + biên đệm không?

        Kiểm ĐỦ ba khả năng, vì thiếu một là lọt: (1) một đầu nằm trong,
        (2) đoạn cắt qua cạnh, (3) đoạn đi sát cạnh trong phạm vi biên đệm mà
        không cắt. Trường hợp (3) chính là cái mà phép lấy mẫu dọc đoạn hay bỏ
        sót khi vùng mỏng hoặc bước lấy mẫu thưa.
        """
        if alt_ft is not None and not self.gioi_han.chua_do_cao(alt_ft):
            return False
        if self.tam is not None:
            c = _he_phang(*self.tam)
            d = _cu_ly_diem_doan(0.0, 0.0, *c(lat1, lon1), *c(lat2, lon2))
            return d <= self.ban_kinh_nm + self.buffer_nm
        c = _he_phang(*self._goc)
        a, b = c(lat1, lon1), c(lat2, lon2)
        dinh = self._chieu_dinh()
        if _trong_da_giac(a, dinh) or _trong_da_giac(b, dinh):
            return True
        return any(
            _cu_ly_doan_doan(a, b, dinh[i], dinh[(i + 1) % len(dinh)]) <= self.buffer_nm
            for i in range(len(dinh))
        )

    def tam_xap_xi(self) -> tuple[float, float]:
        """Tâm hình học — dùng để chọn chiều vòng tránh."""
        if self.tam is not None:
            return self.tam
        return (sum(p[0] for p in self.dinh) / len(self.dinh),
                sum(p[1] for p in self.dinh) / len(self.dinh))


# ---------------------------------------------------------------------------
# Sổ đăng ký
# ---------------------------------------------------------------------------
class SoVungNguyHiem:
    """Sổ đăng ký vùng nguy hiểm đang hoạt động.

    Trạng thái bật/tắt nằm ở đây chứ không rải trong `app_controller`, để một
    kịch bản `.scn` phát lại được: mọi thay đổi đều đi qua `dat_trang_thai()`
    hoặc `them_cb()` — cùng hai lối mà lệnh stack đi vào.
    """

    def __init__(self) -> None:
        self._vung: dict[str, VungNguyHiem] = {}
        #: Vùng có tên trong ma trận FUA nhưng KHÔNG có hình học trong kho.
        #: Tầng 1 (đổi phương thức) vẫn chạy; tầng 2 (tránh hình học) thì không.
        #: Giữ riêng để giao diện nói được vì sao không vẽ ra bản đồ.
        self._khong_hinh_hoc: dict[str, bool] = {}

    # -- đăng ký ----------------------------------------------------------
    def dang_ky(self, v: VungNguyHiem) -> None:
        self._vung[v.ma] = v

    def dang_ky_khong_hinh_hoc(self, ma: str) -> None:
        """Ghi nhận một vùng chỉ có tên (KV80–88, KV466C, DQ BV, HL BV...).

        Quyết định 28/12/2026: bốn nhóm này không có đa giác trong kho nên chỉ
        dùng được ở tầng 1. Ghi vào đây thay vì bỏ qua, để `trang_thai()` báo
        ra và giao diện nói rõ chứ không im lặng.
        """
        self._khong_hinh_hoc.setdefault(ma, False)

    def __contains__(self, ma: str) -> bool:
        return ma in self._vung or ma in self._khong_hinh_hoc

    def __len__(self) -> int:
        return len(self._vung)

    def lay(self, ma: str) -> VungNguyHiem | None:
        return self._vung.get(ma)

    #: Ghi vào `GioiHanCao.nguon` khi dải cao do NGƯỜI DÙNG đặt, không phải từ
    #: kho AIXM. Phải phân biệt được: số của kho đã đối chiếu tài liệu, còn số
    #: người dùng gõ thì chỉ đúng bằng NOTAM/hiệp đồng mà họ đang cầm. Bộ phận
    #: nào báo cáo giới hạn vùng phải nói rõ nó đến từ đâu.
    NGUON_NGUOI_DUNG = "NGƯỜI DÙNG đặt lúc chạy (VATC_FUA) — KHÔNG phải số của kho"

    # -- bật / tắt --------------------------------------------------------
    def dat_trang_thai(self, ma: str, bat: bool, t_sim: float = 0.0,
                       buffer_nm: float | None = None,
                       san_ft: float | None = None,
                       tran_ft: float | None = None,
                       tranh_hinh_hoc: bool | None = None) -> bool:
        """Bật/tắt một vùng, kèm tuỳ chọn ĐÈ dải cao và biên đệm.

        Trả False nếu không có mã đó.

        VÌ SAO ĐÈ DẢI CAO LẠI QUAN TRỌNG: 22/74 vùng trong kho mang cờ
        `tranh_ngang` vì nguồn AIXM không quy đổi được cao độ (mốc `HGT` thiếu
        dữ liệu địa hình, hoặc trần ghi `UNSPECIFIED`). Chúng chắn MỌI mực bay
        nên tàu bay phải vòng tránh cả khi vùng chỉ hoạt động tới 3.000 ft.
        Người trực lại CÓ số thật trong NOTAM/văn bản hiệp đồng — đặt được dải
        cao vào đây là biến tránh-thừa thành tránh-đúng.

        Đè dải cao đồng nghĩa **gỡ cờ `tranh_ngang`**: đó chính là mục đích, và
        nó an toàn theo một chiều duy nhất — người dùng khẳng định mạnh hơn
        nguồn, nên `nguon` ghi rõ :data:`NGUON_NGUOI_DUNG` để không ai nhầm số
        này với số đã đối chiếu tài liệu.

        Chỉ cho một đầu thì đầu kia lấy của vùng hiện tại; nếu vùng đang
        `tranh_ngang` (tức `san_ft`/`tran_ft` vô nghĩa) thì lấy mặc định mở
        (0 ft / vô hạn) chứ KHÔNG lấy số rác đang nằm đó.
        """
        if ma in self._khong_hinh_hoc:
            # Vùng chỉ có TÊN: không hình học thì dải cao và biên đệm đều không
            # có chỗ bám. Vẫn nhận bật/tắt cho tầng 1; bên gọi tự cảnh báo.
            self._khong_hinh_hoc[ma] = bat
            return True
        v = self._vung.get(ma)
        if v is None:
            return False
        g = v.gioi_han
        if san_ft is not None or tran_ft is not None:
            co_so_san = 0.0 if g.tranh_ngang else g.san_ft
            co_so_tran = math.inf if g.tranh_ngang else g.tran_ft
            s = co_so_san if san_ft is None else float(san_ft)
            t = co_so_tran if tran_ft is None else float(tran_ft)
            if s > t:
                return False            # bên gọi báo lỗi; KHÔNG tự hoán đổi
            g = GioiHanCao(s, t, False, "", self.NGUON_NGUOI_DUNG)
        moi = replace(
            v, bat=bat, t_doi_s=t_sim, gioi_han=g,
            buffer_nm=v.buffer_nm if buffer_nm is None else float(buffer_nm),
            tranh_hinh_hoc=(v.tranh_hinh_hoc if tranh_hinh_hoc is None
                            else bool(tranh_hinh_hoc)),
        )
        self._vung[ma] = moi
        return True

    def hang(self, ma: str) -> str:
        """Hạng `P`/`R`/`D` của một mã vùng; `''` nếu không nhận ra."""
        return hang_han_che(ma)

    def dang_bat(self, ma: str) -> bool:
        if ma in self._khong_hinh_hoc:
            return self._khong_hinh_hoc[ma]
        v = self._vung.get(ma)
        return bool(v and v.bat)

    def vung_bat(self, loai: str | None = None) -> list[VungNguyHiem]:
        """Các vùng CÓ hình học đang bật, lọc theo loại nếu cần."""
        return [v for v in self._vung.values()
                if v.bat and (loai is None or v.loai == loai)]

    def ten_bat_khong_hinh_hoc(self) -> list[str]:
        return sorted(m for m, b in self._khong_hinh_hoc.items() if b)

    # -- hỏi hình học -----------------------------------------------------
    #
    # HAI HÀM DƯỚI CHỈ XÉT VÙNG CÓ `tranh_hinh_hoc=True`, còn `vung_bat()` thì
    # KHÔNG lọc. Ranh giới đó là cố ý: `vung_bat()` phục vụ BÁO CÁO (`VATC_STATUS`
    # phải liệt kê đủ mọi vùng đang hoạt động, kể cả vùng hạn chế), còn hai hàm
    # này phục vụ QUYẾT ĐỊNH BẺ HƯỚNG. Lọc ở `vung_bat()` thì giao diện im lặng
    # giấu mất vùng `VVR` đang bật — đúng kiểu "không hỏng, chỉ là không nói".
    def vung_chua_diem(self, lat, lon, alt_ft=None, loai=None) -> list[VungNguyHiem]:
        return [v for v in self.vung_bat(loai)
                if v.tranh_hinh_hoc and v.chua_diem(lat, lon, alt_ft)]

    def vung_cat_doan(self, lat1, lon1, lat2, lon2, alt_ft=None, loai=None
                      ) -> list[VungNguyHiem]:
        return [v for v in self.vung_bat(loai)
                if v.tranh_hinh_hoc and v.cat_doan(lat1, lon1, lat2, lon2, alt_ft)]

    def duong_thong(self, lat1, lon1, lat2, lon2, alt_ft=None) -> bool:
        """Đoạn bay thẳng có lọt qua MỌI vùng đang bật không?

        Hàm này là lý do cả hai loại vùng ở chung một sổ: nó không phân biệt
        mây với vùng cấm, nên khe hẹp giữa một ổ CB và một `VVD` kề bên tự động
        bị coi là bịt — không cần ai nhớ ghép hai phép kiểm lại.
        """
        return not self.vung_cat_doan(lat1, lon1, lat2, lon2, alt_ft)

    # -- trôi theo gió ----------------------------------------------------
    def dat_gio(self, ma: str, huong_deg: float, toc_kt: float,
                t_sim: float = 0.0) -> bool:
        """Đặt gió trôi cho một ổ mây. Mốc trôi đặt lại về VỊ TRÍ HIỆN TẠI.

        Đặt lại mốc là bắt buộc: nếu giữ mốc cũ thì đổi gió sẽ tính lại cả quãng
        đường đã đi bằng vận tốc mới và ổ mây NHẢY sang chỗ khác.
        """
        v = self._vung.get(ma)
        if v is None or v.tam is None:
            return False
        self._vung[ma] = replace(
            v, troi_huong_deg=float(huong_deg) % 360.0, troi_kt=max(0.0, float(toc_kt)),
            tam_goc=v.tam, t_troi_goc_s=float(t_sim),
        )
        return True

    def cap_nhat_troi(self, t_sim: float) -> int:
        """Dời mọi ổ mây đang trôi về đúng vị trí tại `t_sim`. Trả số ổ đã dời.

        Gọi mỗi tick, TRƯỚC khi các chiến thuật hỏi hình học — nếu không chúng
        xét trên vị trí của tick trước.

        **KHÔNG đụng `t_doi_s`.** Trường đó nghĩa là "lần gần nhất vùng đổi TRẠNG
        THÁI", dùng cho bộ chống dao động (`on_dinh_tu`). Trôi theo gió là chuyển
        động liên tục, cập nhật nó mỗi tick thì mọi vùng mãi mãi "vừa mới đổi" và
        phép kiểm ổn định hết tác dụng.
        """
        n = 0
        for ma, v in list(self._vung.items()):
            if v.troi_kt <= 0.0 or v.tam is None or v.tam_goc is None:
                continue
            gio = max(0.0, (float(t_sim) - v.t_troi_goc_s)) / 3600.0
            if gio <= 0.0:
                continue
            lat, lon = _diem_cach(
                v.tam_goc[0], v.tam_goc[1], v.troi_huong_deg, v.troi_kt * gio)
            if (lat, lon) == v.tam:
                continue
            self._vung[ma] = replace(v, tam=(lat, lon))
            n += 1
        return n

    def dang_troi(self) -> list[VungNguyHiem]:
        return [v for v in self._vung.values() if v.troi_kt > 0.0 and v.tam is not None]

    def on_dinh_tu(self, ma: str) -> float:
        """Thời điểm sim lần gần nhất vùng này đổi trạng thái/hình học."""
        v = self._vung.get(ma)
        return v.t_doi_s if v else 0.0

    # -- ổ mây ------------------------------------------------------------
    def them_cb(self, ma: str, lat: float, lon: float, ban_kinh_nm: float,
                tran_fl: float = 380.0, san_ft: float = 2000.0,
                buffer_nm: float = BUFFER_CB_NM, muc_do: str = "SEVERE",
                t_sim: float = 0.0, loai: str = LOAI_CB,
                troi_huong_deg: float = 0.0, troi_kt: float = 0.0) -> VungNguyHiem:
        """Thêm/cập nhật một vùng HÌNH TRÒN. Mặc định là ổ mây CB, bật ngay.

        `loai` PHẢI khai rõ khi vùng tròn đó không phải mây — ví dụ một vùng
        cấm dạng tròn. Suy loại từ HÌNH DẠNG là sai: đã đo 29/12/2026, khung đo
        dựng vùng SUA bằng chính hàm này (vì không có lối nào khác tạo vùng
        tròn), nên lớp chọn nhãn theo loại gán nhầm `WX_AVOID` cho một vùng
        quân sự và bài `test_sua_co_huan_lenh_dung_nhan` đỏ.

        Khác vùng P/R/D (có sẵn trong kho, mặc định tắt), ổ mây chỉ tồn tại khi
        người dùng kéo ra nên tạo tức là bật.
        """
        v = VungNguyHiem(
            ma=ma, loai=loai,
            gioi_han=GioiHanCao(float(san_ft), float(tran_fl) * 100.0, False, "",
                                f"CB {muc_do}"),
            tam=(float(lat), float(lon)), ban_kinh_nm=float(ban_kinh_nm),
            buffer_nm=float(buffer_nm), bat=True, ten=muc_do, t_doi_s=float(t_sim),
            troi_huong_deg=float(troi_huong_deg) % 360.0,
            troi_kt=max(0.0, float(troi_kt)),
            # Mốc trôi = chính vị trí vừa đặt. Đặt/dời ổ mây luôn đặt lại mốc,
            # nếu không thì lần cập nhật trôi kế tiếp sẽ kéo nó ngược về quỹ đạo
            # tính từ mốc cũ — tức là vừa đặt xong đã nhảy đi chỗ khác.
            tam_goc=(float(lat), float(lon)), t_troi_goc_s=float(t_sim),
            # Vùng tròn cũng theo hạng P/R/D suy từ mã, y như vùng nạp từ kho:
            # một `VVR*` dựng bằng `them_cb` mà vẫn tránh hình học thì cùng một
            # mã lại cư xử hai kiểu tuỳ lối tạo. Mã ổ mây (`CB-01`) không khớp
            # hạng nào nên trả True — đúng điều cần.
            tranh_hinh_hoc=tranh_hinh_hoc_mac_dinh(ma),
        )
        self._vung[ma] = v
        return v

    def xoa(self, ma: str) -> bool:
        """Xoá một vùng (dùng cho ổ mây). `ALL` xoá mọi ổ mây, giữ P/R/D."""
        if ma.upper() == "ALL":
            for k in [k for k, v in self._vung.items() if v.loai == LOAI_CB]:
                del self._vung[k]
            return True
        return self._vung.pop(ma, None) is not None

    # -- nạp từ kho -------------------------------------------------------
    def nap_prd(self, duong_dan, ten_khong_hinh_hoc=()) -> dict:
        """Nạp vùng P/R/D từ geojson. Mọi vùng vào sổ ở trạng thái TẮT.

        Trả bản thống kê để bên gọi báo ra được, vì ba con số dưới đây quyết
        định chất lượng phép tránh và người duyệt cần thấy:
        `so_vung` / `so_tranh_ngang` (không lọc được theo độ cao) / `so_bo_qua`.

        `ten_khong_hinh_hoc` là các mã có trong ma trận FUA nhưng không có đa
        giác trong kho (KV80–88, KV466C, DQ BV, HL BV — đã đối chiếu 28/12/2026).
        Chúng vào sổ riêng để tầng 1 dùng được, còn tầng 2 thì biết mà bỏ qua.
        """
        import json
        from pathlib import Path

        p = Path(duong_dan)
        if not p.exists():
            return {"so_vung": 0, "so_tranh_ngang": 0, "so_bo_qua": 0,
                    "loi": f"không có {p}"}
        with open(p, encoding="utf-8") as f:
            j = json.load(f)

        n = nn = bo = 0
        for ft in j.get("features") or []:
            tt = ft.get("properties") or {}
            ma = ma_vung(tt)
            hh = ft.get("geometry") or {}
            if not ma or hh.get("type") != "Polygon":
                # Hình học không phải đa giác thì KHÔNG đoán: ghi vào nhóm
                # không-hình-học để còn dùng được ở tầng 1.
                bo += 1
                if ma:
                    self.dang_ky_khong_hinh_hoc(ma)
                continue
            vong = (hh.get("coordinates") or [[]])[0]
            # GeoJSON là (lon, lat); nội bộ dùng (lat, lon). Đảo sai thứ tự ở
            # đây thì vùng nhảy sang bán cầu khác mà không có lỗi nào bật lên.
            dinh = tuple((float(c[1]), float(c[0])) for c in vong if len(c) >= 2)
            if len(dinh) < 3:
                bo += 1
                continue
            if dinh[0] == dinh[-1]:
                dinh = dinh[:-1]          # geojson đóng vòng, nội bộ không cần
            g = quy_doi(tt)
            nn += 1 if g.tranh_ngang else 0
            self.dang_ky(VungNguyHiem(
                ma=ma, loai=LOAI_PRD, gioi_han=g, dinh=dinh,
                buffer_nm=BUFFER_PRD_NM, bat=False,
                ten=str(tt.get("nhanh") or tt.get("description") or "")[:120],
                tranh_hinh_hoc=tranh_hinh_hoc_mac_dinh(ma),
            ))
            n += 1

        for m in ten_khong_hinh_hoc:
            self.dang_ky_khong_hinh_hoc(m)
        return {"so_vung": n, "so_tranh_ngang": nn, "so_bo_qua": bo,
                "so_chi_co_ten": len(self._khong_hinh_hoc)}

    def trang_thai(self) -> dict:
        """Ảnh chụp để báo lên giao diện / `VATC_STATUS`."""
        return {
            "tong_vung": len(self._vung),
            "dang_bat": sorted(v.ma for v in self._vung.values() if v.bat),
            "o_may": sorted(v.ma for v in self._vung.values() if v.loai == LOAI_CB),
            "bat_khong_hinh_hoc": self.ten_bat_khong_hinh_hoc(),
            "tranh_ngang": sorted(
                v.ma for v in self._vung.values() if v.bat and v.gioi_han.tranh_ngang
            ),
        }
