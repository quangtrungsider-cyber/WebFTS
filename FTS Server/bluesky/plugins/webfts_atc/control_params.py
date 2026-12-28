"""Tham số điều hành của KSVKL ảo — gom MỘT chỗ, ghi rõ nguồn từng trị số.

VÌ SAO GOM RIÊNG
----------------
 - Người duyệt phải phân biệt được ngay **trị số nào lấy từ hồ sơ V4.1** và
   **trị số nào là lựa chọn kỹ thuật của dự án**. Rải chúng trong bốn mô-đun thì
   không ai kiểm được.
 - `app_controller`, `delay_tiers`, `safety_net` dùng chung các ngưỡng này; nếu
   để ở `app_controller` thì hai mô-đun kia phải import ngược → vòng import.

Số liệu nghiệp vụ THẬT (ma trận nhiễu động, phân cách giám sát, biên dạng tốc độ,
cự ly đoạn tiếp cận, trần TMC, tầng khu chờ) KHÔNG nằm ở đây — chúng đọc từ
`configs/lt_tsn_v41_rules.json` để giữ nguyên cờ ``can_xac_nhan``. Ở đây chỉ có
hai nhóm: (a) ngưỡng do đề bài Milestone 1 quy định, (b) tham số kỹ thuật của bộ
điều khiển.
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# (b) Tham số kỹ thuật của bộ điều khiển — KHÔNG có trong hồ sơ V4.1
# ---------------------------------------------------------------------------

#: Giãn cách tối thiểu giữa hai huấn lệnh THƯỜNG của cùng một tàu bay (giây).
#: Lệnh khẩn (`khan=True`: can thiệp M5, tiếp cận hụt M4) bỏ qua mốc này và chỉ
#: còn chịu giãn cách 5 s của hàng rào lớp nền (`khoa_cung`).
COOLDOWN_S = 12.0

#: Hysteresis: dưới mức chênh này thì KHÔNG phát lại cùng loại lệnh.
HYSTERESIS_SPD_KT = 5.0
HYSTERESIS_HDG_DEG = 5.0
HYSTERESIS_ALT_FT = 400.0

#: Tầm dự báo và biên an toàn của phép kiểm luật cứng TC-20.
DU_BAO_LECH_S = 120.0
BIEN_PHIA_NAM_NM = 1.0

#: Trong phạm vi này tàu bay đã bám trục tim theo thiết kế — không vector nữa.
#: Chọn lớn hơn cự ly IF→ngưỡng (10,5 NM tại 23R, Bảng 41) để cả đoạn tiếp cận
#: giữa và chót đều nằm trong vùng cấm vector.
KHONG_VECTOR_TRONG_NM = 12.0

#: Dung sai khi so ETA_if_direct_now với STA để quyết định nhập lại mạch (giây).
DUNG_SAI_NHAP_LAI_S = 15.0

#: Tốc độ đối đất tối thiểu dùng cho mọi phép quy đổi cự ly → thời gian, chặn
#: chia cho 0 khi tàu bay vừa sinh ra và `gs` chưa kịp cập nhật.
GS_TOI_THIEU_KT = 120.0

# ---------------------------------------------------------------------------
# (a) Ngưỡng do đề bài Milestone 1 quy định
# ---------------------------------------------------------------------------

# M1 — Entry Deconfliction
M1_CU_LY_NM = 6.0
M1_CHENH_CAO_FT = 1000.0
M1_GIAI_TOA_NM = 5.0
M1_BUOC_FT = 1000.0

#: Tầm DỰ BÁO khép mực của M1 (giây). Điều kiện nguyên văn của đề bài ("< 6 NM
#: VÀ < 1000 ft") chỉ đúng vào đúng lúc phân cách đứng đã mất, nên nếu chỉ phản
#: ứng theo chênh cao tức thời thì M1 luôn muộn — đã đo: cặp cách nhau 0,45 NM
#: khép mực từ 1000 ft xuống 759 ft trong 8 giây. Với 60 s dự báo, một chuyến
#: đang xuống 1500 ft/phút bị phát hiện trước khi nó chạm mốc 1000 ft.
M1_DU_BAO_S = 30.0

#: Biên LÀM VIỆC của M1 khi gom cụm: 1300 ft, rộng hơn mốc tối thiểu 1000 ft.
#: Hai tàu bay cách nhau ĐÚNG 1000 ft không lọt mốc nguyên văn, nên M1 không gom
#: chúng vào cụm nào; tới khi một chiếc bắt đầu xuống 1500 ft/phút thì chỉ còn
#: **2 giây** từ lúc chạm mốc 1000 ft tới lúc vượt dung sai đo 50 ft — không kịp
#: phát `ALT`. Đo thật: cặp 0,45 NM khép mực 1000 → 759 ft, M1 không kịp vào.
#: Biên 1300 ft đưa chúng vào cụm NGAY TỪ ĐẦU, nên tầng được khoá trước khi có
#: bất kỳ chuyển động đứng nào. Mốc báo cáo/LOS vẫn là 1000 ft nguyên văn.
M1_BIEN_CHENH_CAO_FT = 1300.0

#: Giải toả khoá M1 cũng được phép khi chênh cao đã **gấp đôi** mức tối thiểu.
#: Không lấy đúng 1000 ft: 1000 ft chính là chênh cao mà cái khoá đang tạo ra,
#: nên dùng nó làm điều kiện giải toả thì khoá tự huỷ ngay tick sau rồi bị đặt
#: lại — đã thành vòng dao động khi thử. 2000 ft thì chỉ đạt được khi chiếc dưới
#: đã thực sự hạ độ cao rời đi, nên chuỗi "hạ độ cao theo đàn" mới tháo ra được.
M1_GIAI_TOA_CHENH_CAO_FT = 2000.0

# M3 — BỐN tầng điều hành theo độ trễ `tre = STA - ETA_free`
#
#   tre <= 10 s         không làm gì (nằm trong sai số đo)
#   10  < tre <=  75 s  tầng 1 — khống chế tốc độ `SPD`
#   75  < tre <= 160 s  tầng 2 — vector kéo dài đường bay `HDG`
#  160  < tre <= 260 s  tầng 3 — Orbit 360° tại chỗ
#  260  < tre           tầng 4 — vòng chờ đa tầng
#
# LỊCH SỬ: trước 28/12/2026 chỉ có BA tầng (10 / 90 / 240) và không có Orbit —
# tàu bay trễ 150 s phải vector rất dài, còn trễ 250 s là vào thẳng vòng chờ dù
# chỉ cần một vòng tại chỗ là đủ. Mốc mới lấy theo đề bài Milestone 2.
#
# ĐÂY LÀ THAM SỐ KỸ THUẬT CỦA DỰ ÁN, không có trong hồ sơ V4.1 — xem phân nhóm
# ở đầu tệp. Đổi được, nhưng phải đổi kèm lý do như trên.
TRE_TANG1_S = 10.0
TRE_TANG2_S = 75.0
TRE_TANG3_S = 160.0
#: Trên mốc này thì một vòng Orbit không còn hấp thụ đủ trễ → vòng chờ đa tầng.
#: Một vòng 360° ở 180–210 kt mất khoảng 120 s, nên biên 260 s cho phép Orbit
#: hấp thụ hết phần trễ của nó mà vẫn còn dư cho sai số nhập lại mạch.
TRE_TANG4_S = 260.0
VECTOR_GOC_MIN_DEG = 30.0
VECTOR_GOC_MAX_DEG = 45.0
GOC_CAT_TOI_DA_DEG = 30.0

#: Trần độ cao được phép cấp cho tàu bay CHƯA qua `LOVBA`. `LOVBA` là điểm
#: fly-over trên SID Long Thành; luật TC-26 cấm cấp leo trên mức này trước khi
#: qua điểm đó. Trị số đọc lại được từ chính `configs/lt_tsn_v41_rules.json`:
#: các mạch IAF→IF của Bảng 42a đều mô tả chặng SID tới LOVBA là `−6000`
#: (`LT500 – LOVBA −6000`, `LT801 – LOVBA (−6000)`), tức SID bị giữ ở hoặc dưới
#: 6000 ft trên đoạn đó. Lớp chặn an toàn dùng nó làm trần cứng.
LOVBA_TRAN_FT = 6000.0

#: Vector tinh chỉnh ngắn chỉ dùng trong **khu vực tiếp cận** — từ IAF vào tới
#: vùng cấm vector, cộng biên này. Bản đầu tiên không giới hạn phạm vi và đã đo
#: được hậu quả: tàu bay cách ngưỡng 90 NM bị "vector giữ chậm", tắt LNAV, rồi
#: bay thẳng ra xa mãi vì `ETA_if_direct_now` ở cự ly đó không bao giờ đuổi kịp
#: STA — 4/7 chuyến không bao giờ quay về. Ngoài phạm vi: chỉ còn tầng 1 (`SPD`).
VECTOR_NGOAI_IAF_NM = 5.0

#: Chỉ NHẬN vào vòng chờ khi tàu bay đã tới gần điểm chờ. Nhận sớm hơn thì lệnh
#: `ALT` xuống tầng chờ 7000 ft được phát khi tàu còn cách 90 NM.
VAO_CHO_TRONG_NM = 30.0

#: Đệm cộng vào phân cách yêu cầu khi điều khiển cự ly nối đuôi. Hai lý do phải
#: lớn hơn 0: (1) hai tàu bay cùng tốc độ không bao giờ tự tách ra, nên phải bắt
#: đầu giảm tốc TRƯỚC khi chạm mốc; (2) đoạn chót luôn **nén lại** — chiếc trước
#: đã về 160 kt ở 4 NM trong khi chiếc sau còn 180–210 kt, cự ly co thêm ~1 NM.
#: Đo thật với đệm 1,0 NM: cặp M–M chạm 2,98 NM, tức dưới mốc 3,0 NM đúng 0,02.
DEM_BAM_DUOI_NM = 2.0

#: Thiếu phân cách nối đuôi quá mức này khi đã tới gần cửa vào thì `SPD` không
#: còn kịp mở ra trước IF — phải vào vòng chờ. Dưới mức này thì tầng 1/tầng 2 lo.
THIEU_PHAI_CHO_NM = 1.5

#: Hết hạn này mà `ETA_if_direct_now` vẫn chưa đuổi kịp STA thì ÉP nhập lại mạch.
#: Hàng rào chống đúng hỏng hóc "vector không bao giờ kết thúc" nói trên.
VECTOR_TOI_DA_S = 180.0

#: Trong cự ly này KSVKL trả quyền tốc độ cho `VNAV` (biên dạng của loại tàu
#: bay). Trùng mốc "160 kt tới 4 NM trước ngưỡng" của biên dạng V4.1: từ 4 NM
#: vào trong là việc của tổ lái, không phải của kiểm soát viên.
TRA_QUYEN_TOC_DO_NM = 4.0

#: Trong tầm này thì áp khống chế tốc độ của cửa vào TMC (Bảng 38).
TAM_KHONG_CHE_KHU_CHO_NM = 15.0

# M4 — Final Monitor & Go-Around
SHORT_FINAL_NM = 4.0

# M5 — Tactical Safety Net, bốn lớp
M5_CANH_BAO_NM = 8.0
M5_AMAN_NM = 5.0
#: Lớp can thiệp. Đề bài ghi 3,5 NM; dùng 4,5 NM vì tại chỗ hợp luồng (TEGAR)
#: hai luồng cắt nhau theo góc, tốc độ khép có thể vượt 100 kt — ở 3,5 NM thì chỉ
#: còn ~18 s trước mốc 3,0 NM, không đủ cho một chu kỳ cooldown. Đã đo: với 3,5 NM
#: còn một đợt 43 giây dưới 3,0 NM giữa chuyến từ DOVIN và chuyến từ AGSIS.
M5_CAN_THIEP_NM = 4.5
M5_LOS_NM = 3.0
M5_LOS_FT = 1000.0
M5_DEM_BO_SUNG_NM = 0.5

#: Tầm dự báo khép mực của lưới an toàn (giây). **Để 0 (tắt).** Đã thử 30 s và
#: ĐO ĐƯỢC KẾT QUẢ XẤU HƠN: 59 mẫu LOS thay vì 27. Lý do: dự báo làm lưới can
#: thiệp vào những cặp còn đang phân cách hợp lệ, và chính các lệnh `ALT +1000`
#: / `HDG` đó tạo ra lần cắt mực tiếp theo. Giữ tham số lại cùng số đo để người
#: sau không phải thử lại.
M5_DU_BAO_S = 0.0
M5_VECTOR_GOC_DEG = 30.0

# ---------------------------------------------------------------------------
# Biên dạng tốc độ V4.1 (mục 7.7 + Bảng 38 + Bảng 42a) — trích từ hồ sơ
# ---------------------------------------------------------------------------

#: ≤ 250 kt dưới FL100.
SPD_DUOI_FL100_KT = 250.0
#: ≤ 210 kt rời khu chờ / trên mạch IAF→IF (Bảng 42a, các điểm LT460, LT760).
SPD_ROI_KHU_CHO_KT = 210.0
#: 180 kt trên base.
SPD_BASE_KT = 180.0
#: 160 kt tới 4 NM trước ngưỡng.
SPD_CHOT_KT = 160.0

#: Tốc độ đối đất danh định để quy phân cách NM → giây trên đoạn chót. Lấy bằng
#: tốc độ 4 NM của biên dạng V4.1 — chậm nhất ⇒ giãn cách thời gian lớn nhất ⇒
#: nghiêng về phía an toàn.
GS_CHOT_DANH_DINH_KT = 160.0

# Tham số của `runway_swing` (Last ARR, khoảng trống chuyển tiếp, hành lang đối
# đầu) nằm ngay trong mô-đun đó, cạnh máy trạng thái dùng chúng — chúng không
# được mô-đun nào khác đọc, nên gom về đây chỉ làm loãng tệp này.
