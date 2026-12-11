"""
trajectory_kpi -- thư viện tính KPI trực tiếp trên quỹ đạo 4D (ADS-B thật hoặc tổng hợp),
không cần chạy engine. Dùng chung cho kịch bản 4 đường HK song song và API so sánh.

Mọi hàm nhận "bộ mẫu" (dict) do lay_mau.lay_mau_cot tạo ra: quỹ đạo đã lấy mẫu lại
trên lưới thời gian chung (mặc định 10 s) trong một cửa sổ, kèm hướng, tốc độ đứng và mã pha.
"""
from .lay_mau import lay_mau_cot, XY_KM, xy_km  # noqa: F401
from .xung_dot import phat_hien_xung_dot, tom_tat_xung_dot  # noqa: F401
from .phan_khu import nap_phan_khu, thong_ke_phan_khu  # noqa: F401
from .hieu_qua import chieu_dai_nm, hfe_chuyen, BadaPTF  # noqa: F401
from .bien_gioi import BienGioi  # noqa: F401
