"""Nguon chuan DUY NHAT cho he so du phong cua mo hinh ATWI.

Day la gia tri DU PHONG, chi dung khi mo hinh trong
`FTS Server/data/atwi_models.json` THIEU khoa tuong ung. Tep du lieu van la
nguon chinh; mo-dun nay chi de khi no thieu thi moi cho trong ma deu nga ve
cung mot con so.

TAI SAO CAN MO-DUN NAY. Truoc 29/12/2026 sau cho trong ma tu viet lay mac dinh
cua minh, va chung CHIA LAM HAI BO KHAC NHAU:

    atwi_analyzer.py        complexity 0,12   coordination 0,16
    atwi_scenario.py        complexity 0,12   (khong co coordination)
    atwi_api.py  (3 cho)    complexity 0,12 / 0,15   coordination 0,16

trong khi `atwi_models.json` ghi 0,15 / 0,12. Lech nay VO HAI chung nao tep du
lieu con du ca hai khoa — va dung la no du, nen khong con so bao cao nao sai.
Nhung chi can ai do xoa mot khoa khoi tep la ket qua nhay ma khong bao gi.
Ghi chu gop nhanh trong chinh `atwi_models.json` ngay 27/12/2026 da neu dich
danh canh bao nay va de nghi "can nguoi dung chot mot bo so roi dong bo ca hai
cho". Nguoi dung chot 29/12/2026: **0,15 / 0,12**.

Goc re la lop loi quen thuoc cua du an: hai ban sao cua cung mot du lieu, sua
mot ben khong ai nho sua ben kia — y het chuyen `atwi_positions_seed.json` lech
`atwi_positions.json` (xem docstring `_seed_positions` trong `atwi_api.py`).

PHAN VAI. Bon he so `weather` / `military` / `airport` / `degraded` la CUA DAC
TA v2.1 (FTS_ATWI_Vietnam_Localized_Task_Index_v2_1_Guided.xlsx, trang Params)
va 13 dong mau cua dac ta khop chinh xac voi chung. Hai he so `coordination` va
`complexity` la **MO RONG NGOAI DAC TA** cua du an: khong co dong mau nao kiem
chung duoc, va tep xlsx dac ta khong nam trong kho ma nguon de doi chieu. Gia
tri 0,15 / 0,12 duoc chon vi toan bo bang xep hang ATWI toan quoc va phu luc
`docs/PhuLuc_ATWI_Thang11_2026.xlsx` da tinh bang bo so nay — doi la phai tinh
lai het.
"""

#: He so du phong. Dung `.get(khoa, HE_SO_MAC_DINH[khoa])`, dung viet lai so.
HE_SO_MAC_DINH: dict[str, float] = {
    # --- Bon yeu to CUA dac ta v2.1 ---
    "weatherCoeff": 0.18,
    "militaryCoeff": 0.22,
    "airportCoeff": 0.14,
    "degradedCoeff": 0.30,
    # --- Hai so hang MO RONG, ngoai dac ta (nguoi dung chot 29/12/2026) ---
    "coordinationCoeff": 0.12,
    "complexityCoeff": 0.15,
}
