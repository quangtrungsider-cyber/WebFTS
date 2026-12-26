# Chuẩn bị dữ liệu kịch bản toàn quốc — Peak Day & Typical Day

> Sinh tự động bởi `FTS Server/tools/chuan_bi_kich_ban_toan_quoc.py` (seed 20261129). **Chỉ đọc nguồn — không sửa, không di chuyển tệp gốc.**

> Mọi con số trong tài liệu này do script đếm. Đọc trước: `docs/FPL_THANG11_DATA_AUDIT.md`, `docs/FPL_THANG11_HOP_NHAT.md`, `FTS Server/scenario/HUONG_DAN_TAO_KICH_BAN.md`.

> **Chưa sinh tệp `.scn`.** Sản phẩm của bước này là bảng chuyến bay sẵn sàng: loại BADA, RFL, chuỗi điểm có toạ độ, thời điểm khởi tạo.


## 0. Sản phẩm và cách tái tạo

| Tệp | Nội dung | Theo dõi trong git? |
|---|---|---|
| `FTS Server/data/kich_ban_toan_quoc_20261129.json` | bảng chuyến bay Peak Day | có |
| `FTS Server/data/kich_ban_toan_quoc_20261119.json` | bảng chuyến bay Typical Day | có |
| `FTS Server/data/adsb_muc_bay_hanh_trinh_20260605.json` | mực bay hành trình rút từ tệp ADS-B 744 MB (dùng để kiểm chứng) | có |
| `results/atwi_thang11/scenario_mapping_audit.json` | audit ánh xạ đầy đủ | **không** — `results/` nằm trong `.gitignore`, phải chạy lại script |
| `docs/KICH_BAN_TOAN_QUOC_CHUAN_BI.md` | tài liệu này | có |

```bash
PYTHONUTF8=1 PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe \
    "FTS Server/tools/chuan_bi_kich_ban_toan_quoc.py"
# thêm --adsb để rút lại mực bay từ tệp ADS-B 744 MB trên OneDrive
```


Seed cố định `20261129`; đã kiểm: chạy hai lần cho ra tệp giống hệt nhau (trừ trường `sinh_luc`).


## 1. Tỷ lệ nạp được

| Ngày | Bản ghi | Nạp được | % | Bị loại | Cần xác nhận | Movement (kiểm chéo) |
|---|---:|---:|---:|---:|---:|---|
| `2026-11-29` **← PEAK** | 3,103 | **2,844** | 91.65% | 259 | 2,844 | 2,253 / 2,253 ✅ |
| `2026-11-19` **← TYPICAL** | 2,980 | **2,660** | 89.26% | 320 | 2,660 | 2,095 / 2,095 ✅ |

**Hai phép kiểm chéo bắt buộc với `docs/FPL_THANG11_HOP_NHAT.md`** — script đếm độc lập rồi so với con số đã công bố:

| Ngày | Bản ghi: script / tài liệu | Movement: script / tài liệu |
|---|---|---|
| `2026-11-29` | 3,103 / 3,103 ✅ | 2,253 / 2,253 ✅ |
| `2026-11-19` | 2,980 / 2,980 ✅ | 2,095 / 2,095 ✅ |

> `Cần xác nhận` bằng đúng số chuyến nạp được vì **mọi** chuyến đều có ít nhất một giá trị suy diễn — chuyến nội địa/quốc tế thì đường CHC là giả định, chuyến quá cảnh thì mang cờ lệch năm của nguồn. Bảng 1.2 tách theo từng lý do.


### 1.1 Lý do loại — phân nhóm cụ thể


**`2026-11-29`**

| Nhóm lý do | Số chuyến | Mẫu |
|---|---:|---|
| `huy_chuyen_CNL` | 135 | `AFL295`, `AIH371`, `AIH372`, `APZ652` |
| `qua_canh_thieu_toa_do_san_bay__VDTI` | 41 | `CQH7007 ZGGG->VDTI`, `CSN323 ZGGG->VDTI`, `CSN6059 ZGGG->VDTI`, `AAR739 RKSI->VDTI` |
| `qua_canh_duong_bay_khong_cat_FIR` | 17 | `APJ92 VTBS->RJBB`, `CES873 ZPPP->WMKK`, `CES874 WMKK->ZPPP`, `CES857 ZPPP->WMKK` |
| `qua_canh_thieu_toa_do_san_bay__ZBAD` | 10 | `CES5032 WSSS->ZBAD`, `CES5031 ZBAD->WSSS`, `CES795 ZBAD->WMKK`, `CES796 WMKK->ZBAD` |
| `qua_canh_thieu_toa_do_san_bay__VDSA` | 8 | `KTC173 VDSA->WMKK`, `KTC172 WMKK->VDSA`, `SIA164 WSSS->VDSA`, `SIA166 WSSS->VDSA` |
| `khong_suy_duoc_RFL__thieu_toa_do_san_bay__OTHH` | 7 | `QTR976 OTHH->VVNB`, `QTR8952 OTHH->VVNB`, `QTR8953 VVNB->OTHH`, `QTR982 OTHH->VVNB` |
| `khong_suy_duoc_RFL__chang_cuc_ngan_khong_co_muc_hanh_trinh` | 7 | `T7CAL VVTS->VVTS`, `VNC918 VVRG->VVRG`, `VNC918 VVRG->VVRG`, `VNC918 VVRG->VVRG` |
| `khong_suy_duoc_RFL__thieu_toa_do_san_bay__OMDW` | 5 | `FGO850 OMDW->VVNB`, `UAE9816 OMDW->VVNB`, `UAE9817 VVNB->OMDW`, `UAE9984 OMDW->VVNB` |
| `khong_suy_duoc_RFL__thieu_toa_do_san_bay__VDTI` | 4 | `HVN922 VDTI->VVNB`, `HVN923 VVNB->VDTI`, `KHV850 VDTI->VVNB`, `KHV851 VVNB->VDTI` |
| `khong_suy_duoc_RFL__thieu_toa_do_san_bay__LTFM` | 4 | `THY165 VVNB->LTFM`, `THY252 LTFM->VVNB`, `THY164 LTFM->VVNB`, `THY6233 VVNB->LTFM` |
| `khong_suy_duoc_RFL__thieu_toa_do_san_bay__VDSA` | 4 | `VJC914 VDSA->VVNB`, `HVN837 VVNB->VDSA`, `HVN836 VDSA->VVNB`, `VJC913 VVNB->VDSA` |
| `qua_canh_thieu_toa_do_san_bay__OTHH` | 4 | `PAL684 RPLL->OTHH`, `QTR935 RPLL->OTHH`, `QTR933 RPLL->OTHH`, `QTR929 RPLL->OTHH` |
| `ma_loai_khong_co_trong_BADA` | 3 | `ETH3743 B77F`, `ETD871 B787`, `CSZ807 A330` |
| `san_bay_quan_su_VVVT_VVGL` | 2 | `VH02 VVCS->VVVT`, `VH01 VVVT->VVCS` |
| `khong_suy_duoc_RFL__thieu_toa_do_san_bay__ZGYY` | 2 | `CTJ3845 ZGYY->VVNB`, `CTJ3846 VVNB->ZGYY` |
| `khong_suy_duoc_RFL__thieu_toa_do_san_bay__ZHEC` | 2 | `GTI8244 VVNB->ZHEC`, `GTI859 VVNB->ZHEC` |
| `khong_suy_duoc_RFL__thieu_toa_do_san_bay__VGHS` | 1 | `HKC598 VGHS->VVNB` |
| `khong_suy_duoc_RFL__thieu_toa_do_san_bay__ZUTF` | 1 | `CSC3906 VVNB->ZUTF` |
| `khong_suy_duoc_RFL__thieu_toa_do_san_bay__RJNS` | 1 | `VJC1981 RJNS->VVNB` |
| `qua_canh_thieu_toa_do_san_bay__ZMCK` | 1 | `MGL1724 WSSS->ZMCK` |

**`2026-11-19`**

| Nhóm lý do | Số chuyến | Mẫu |
|---|---:|---|
| `huy_chuyen_CNL` | 175 | `THY164`, `AIH3871`, `APZ651`, `APZ652` |
| `qua_canh_thieu_toa_do_san_bay__VDTI` | 40 | `CQH8533 ZSPD->VDTI`, `CQH7007 ZGGG->VDTI`, `CSN323 ZGGG->VDTI`, `AAR739 RKSI->VDTI` |
| `qua_canh_duong_bay_khong_cat_FIR` | 29 | `CES873 ZPPP->WMKK`, `CES874 WMKK->ZPPP`, `AIC2362 VIDP->RPLL`, `AIC2361 RPLL->VIDP` |
| `qua_canh_thieu_toa_do_san_bay__ZBAD` | 8 | `CES5031 ZBAD->WSSS`, `CES5032 WSSS->ZBAD`, `MAS318 WMKK->ZBAD`, `XAX343 ZBAD->WMKK` |
| `qua_canh_thieu_toa_do_san_bay__VDSA` | 8 | `KTC171 VDSA->WMKK`, `KTC173 VDSA->WMKK`, `KTC172 WMKK->VDSA`, `KTC170 WMKK->VDSA` |
| `ma_loai_khong_co_trong_BADA` | 7 | `CSZ807 A330`, `ETD899 B787`, `ETD441 B777`, `SVA861 B777` |
| `khong_suy_duoc_RFL__thieu_toa_do_san_bay__VDSA` | 6 | `HVN837 VVNB->VDSA`, `HVN842 VDSA->VVNB`, `HVN843 VVNB->VDSA`, `VJC913 VVNB->VDSA` |
| `thieu_loai_tau_bay_CRAFT_P` | 5 | `QTR970 OTHH->VVTS`, `VJC6863 UHBB->VVNB`, `QTR982 OTHH->VVNB`, `VNC918 VVRG->VVRG` |
| `khong_suy_duoc_RFL__thieu_toa_do_san_bay__OTHH` | 4 | `QTR976 OTHH->VVNB`, `QTR8955 VVNB->OTHH`, `QTR977 VVNB->OTHH`, `QTR983 VVNB->OTHH` |
| `khong_suy_duoc_RFL__thieu_toa_do_san_bay__LTFM` | 4 | `THY252 LTFM->VVNB`, `THY165 VVNB->LTFM`, `THY6341 VVNB->LTFM`, `THY164 LTFM->VVNB` |
| `khong_suy_duoc_RFL__thieu_toa_do_san_bay__ZUTF` | 4 | `CSC3906 VVNB->ZUTF`, `UEA2864 VVNB->ZUTF`, `CSC3940 VVCR->ZUTF`, `CSC3939 ZUTF->VVCR` |
| `khong_suy_duoc_RFL__chang_cuc_ngan_khong_co_muc_hanh_trinh` | 4 | `VNC918 VVRG->VVRG`, `VNC918 VVRG->VVRG`, `VNC919 VVRG->VVRG`, `775.0 VVCR->VVCR` |
| `qua_canh_thieu_toa_do_san_bay__OTHH` | 4 | `PAL684 RPLL->OTHH`, `QTR929 RPLL->OTHH`, `QTR933 RPLL->OTHH`, `QTR927 RPLC->OTHH` |
| `san_bay_quan_su_VVVT_VVGL` | 3 | `8414.0 VVVT->VVTH`, `8901.0 VVGL->VVCR`, `8424.0 VVGL->VVDH` |
| `khong_suy_duoc_RFL__thieu_toa_do_san_bay__ZGYY` | 2 | `CTJ3845 ZGYY->VVNB`, `CTJ3846 VVNB->ZGYY` |
| `khong_suy_duoc_RFL__thieu_toa_do_san_bay__ZHEC` | 2 | `GTI855 VVNB->ZHEC`, `GTI859 VVNB->ZHEC` |
| `khong_suy_duoc_RFL__thieu_toa_do_san_bay__VDTI` | 2 | `KHV851 VVNB->VDTI`, `KHV850 VDTI->VVNB` |
| `khong_suy_duoc_RFL__thieu_toa_do_san_bay__UZTT` | 2 | `MFX7622 VVNB->UZTT`, `AZG6349 UZTT->VVTS` |
| `khong_suy_duoc_RFL__thieu_toa_do_san_bay__XHBU` | 2 | `RFF8008 VVDN->XHBU`, `RFF8010 VVDN->XHBU` |
| `khong_suy_duoc_RFL__thieu_toa_do_san_bay__OMDW` | 2 | `UAE9869 VVNB->OMDW`, `BOX618 OMDW->VVTS` |
| `khong_suy_duoc_RFL__thieu_toa_do_san_bay__ZHSY` | 2 | `CHB6478 VVNB->ZHSY`, `CHB6477 ZHSY->VVNB` |
| `khong_suy_duoc_RFL__thieu_toa_do_san_bay__ZBAD` | 2 | `VJC6042 VVNB->ZBAD`, `VJC6043 ZBAD->VVNB` |
| `khong_suy_duoc_RFL__thieu_toa_do_san_bay__PHNL` | 1 | `UPS68 PHNL->VVTS` |
| `khong_suy_duoc_RFL__thieu_toa_do_san_bay__RJNS` | 1 | `VJC1981 RJNS->VVNB` |
| `qua_canh_thieu_toa_do_san_bay__OKKK` | 1 | `KAC418 RPLL->OKKK` |

**Gộp theo nguyên nhân gốc, cả hai ngày:**

| Nguyên nhân gốc | Chuyến bị loại (2 ngày) | Khắc phục bằng |
|---|---:|---|
| huy_chuyen_CNL | 310 | không cần — chuyến huỷ chưa từng cất cánh |
| thieu_toa_do_san_bay | 192 | bổ sung toạ độ sân bay (bảng ngay dưới) |
| duong_bay_khong_cat_FIR | 46 | cần Điểm vào/ra thật cho `QC MN` |
| chang_cuc_ngan | 11 | quyết định cách mô phỏng vòng lượn / chặng dưới 30 NM |
| ma_loai_khong_co_trong_BADA | 10 | anh duyệt bảng ánh xạ ở mục 2.1 |
| san_bay_quan_su | 5 | không cần — VVVT/VVGL đã loại theo yêu cầu |
| thieu_loai_tau_bay_CRAFT_P | 5 | nguồn để trống cột `CRAFT_P` — cần bổ sung |

**17 mã sân bay không tra được toạ độ** — nguyên nhân loại lớn nhất sau khi trừ chuyến huỷ. Liệt kê đầy đủ kèm số lượt trong hai ngày:

| ICAO | Lượt (2 ngày) |
|---|---:|
| `VDTI` | 87 |
| `VDSA` | 26 |
| `ZBAD` | 20 |
| `OTHH` | 19 |
| `LTFM` | 8 |
| `OMDW` | 7 |
| `ZUTF` | 5 |
| `ZGYY` | 4 |
| `ZHEC` | 4 |
| `RJNS` | 2 |
| `UZTT` | 2 |
| `XHBU` | 2 |
| `ZHSY` | 2 |
| `VGHS` | 1 |
| `ZMCK` | 1 |
| `PHNL` | 1 |
| `OKKK` | 1 |

### 1.2 Vì sao từng chuyến mang cờ `can_xac_nhan`


**`2026-11-29`** — 2,844 chuyến

| Mã lý do | Số chuyến | Nghĩa |
|---|---:|---|
| `DUONG_CHC_GIA_DINH` | 1,743 | đường CHC là hệ quả của PTB được chọn, không phải dữ liệu thật |
| `HOP_NHAT` | 1,738 | cờ mang sẵn từ bảng hợp nhất (`ma_ghi_chu`) |
| `RFL_SUY_DIEN` | 1,565 | mực bay hành trình do suy, không có trong nguồn (xem `rfl_mo_ta`) |
| `DUONG_DAI_TU_DO_THI_ATS` | 1,103 | đoạn đường dài bám đường bay ATS công bố |
| `DUONG_DAI_LA_DOAN_THANG` | 687 | không nối được qua đồ thị ATS — đoạn thẳng |
| `MOC_FIR_SUY_TU_HINH_HOC` | 678 | mốc vào/ra FIR cắt từ hình học, không phải điểm công bố |
| `THOI_DIEM_TAO_UOC_TINH_CHUA_HIEU_CHUAN` | 463 | giờ tạo tàu suy từ giờ hạ cánh và tốc độ 400 kt; phải hiệu chuẩn (bước 3) |
| `DUONG_CHC_KHONG_RO` | 463 | AIP không ghi đường CHC cho PTB này |
| `DIEM_VAO_RA_SUY_TU_HINH_HOC_FIR` | 459 | nguồn không có Điểm vào/Điểm ra; cắt từ hình học FIR |
| `MOC_THOI_GIAN_QC_MN_CHUA_XAC_NHAN` | 459 | giờ lấy từ cột `QC MN` còn nghi vấn nhãn (mục 9.3 bản hợp nhất) |
| `PHUONG_THUC_THIEU_HUONG` | 37 | thiếu toạ độ đầu mút kia nên PTB chọn theo thứ tự AIP |

**`2026-11-19`** — 2,660 chuyến

| Mã lý do | Số chuyến | Nghĩa |
|---|---:|---|
| `HOP_NHAT` | 1,712 | cờ mang sẵn từ bảng hợp nhất (`ma_ghi_chu`) |
| `DUONG_CHC_GIA_DINH` | 1,617 | đường CHC là hệ quả của PTB được chọn, không phải dữ liệu thật |
| `RFL_SUY_DIEN` | 1,465 | mực bay hành trình do suy, không có trong nguồn (xem `rfl_mo_ta`) |
| `DUONG_DAI_TU_DO_THI_ATS` | 948 | đoạn đường dài bám đường bay ATS công bố |
| `MOC_FIR_SUY_TU_HINH_HOC` | 629 | mốc vào/ra FIR cắt từ hình học, không phải điểm công bố |
| `DUONG_DAI_LA_DOAN_THANG` | 615 | không nối được qua đồ thị ATS — đoạn thẳng |
| `DIEM_VAO_RA_SUY_TU_HINH_HOC_FIR` | 516 | nguồn không có Điểm vào/Điểm ra; cắt từ hình học FIR |
| `MOC_THOI_GIAN_QC_MN_CHUA_XAC_NHAN` | 516 | giờ lấy từ cột `QC MN` còn nghi vấn nhãn (mục 9.3 bản hợp nhất) |
| `THOI_DIEM_TAO_UOC_TINH_CHUA_HIEU_CHUAN` | 450 | giờ tạo tàu suy từ giờ hạ cánh và tốc độ 400 kt; phải hiệu chuẩn (bước 3) |
| `DUONG_CHC_KHONG_RO` | 424 | AIP không ghi đường CHC cho PTB này |
| `PHUONG_THUC_THIEU_HUONG` | 38 | thiếu toạ độ đầu mút kia nên PTB chọn theo thứ tự AIP |


## 2. Việc 1 — Ánh xạ loại tàu bay sang BADA

BADA **3.16** (phát hành May 24 2022) · `SYNONYM.NEW` **1,832 mã** · **264 bộ hệ số `.OPF`**. Engine đang cấu hình `performance_model = 'bada'` (ĐẠT).


Cột `CRAFT_P` có **114 mã** trên toàn bộ bảng hợp nhất; **95 mã ánh xạ được**, **19 mã không có trong BADA** (286 bản ghi).


### 2.1 Mã KHÔNG có trong BADA — liệt kê đầy đủ

> **Không tự thay thế bằng loại khác.** Bảng dưới là đề xuất để anh duyệt.

| Mã `CRAFT_P` | Số bản ghi (cả tháng) | Ghi chú |
|---|---:|---|
| `B777` | 80 | hạng gộp B777 (không rõ -200/-300); `B77W`/`B77L` đã có trong BADA — **cần chỉ định** |
| `B787` | 54 | hạng gộp B787 (không rõ -8/-9/-10); `B788`/`B789`/`B78X` đã có — **cần chỉ định** |
| `A330` | 48 | hạng gộp A330; `A332`/`A333`/`A339` đã có — **cần chỉ định** |
| `A350` | 40 | hạng gộp A350; `A359`/`A35K` đã có — **cần chỉ định** |
| `MI8` | 28 | trực thăng Mi-8 — BADA 3.16 không có trực thăng; cần quyết định bỏ hay thay |
| `A189` | 8 | mã không có trong ICAO Doc 8643 — cần kiểm lại nguồn nhập |
| `Y20B` | 4 | Y-20B (vận tải quân sự TQ) — BADA không có |
| `B747` | 4 | hạng gộp B747; `B744`/`B748` đã có — **cần chỉ định** |
| `B77F` | 4 | B777 Freighter — `B77L` là biến thể tương ứng, **cần xác nhận** |
| `AS3B` | 3 | trực thăng AS332 — BADA không có trực thăng |
| `B77X` | 2 | mã không chuẩn — cần kiểm lại nguồn nhập |
| `EC55` | 2 | trực thăng EC155 — BADA không có trực thăng |
| `ZZZZ` | 2 | mã 'không xác định' của FPL — không ánh xạ được |
| `EC25` | 2 | trực thăng EC225 — BADA không có trực thăng |
| `73Y` | 1 | mã không chuẩn (có lẽ 737 series) — cần kiểm lại nguồn nhập |
| `ATEC` | 1 | tàu bay siêu nhẹ Atec — BADA không có |
| `A-359` | 1 | lỗi gõ của `A359` — **cần xác nhận trước khi sửa** |
| `G6000` | 1 | Gulfstream G600 (mã ICAO đúng là `GL6T`/`GA6C`) — cần kiểm lại |
| `GA8C` | 1 | GippsAero GA8 — BADA không có |

Trên hai ngày được đánh giá, phần thiếu chỉ còn:

| Ngày | Số mã thiếu | Số bản ghi | Chi tiết |
|---|---:|---:|---|
| `2026-11-29` | 4 | 5 | `MI8`×2, `B77F`×1, `B787`×1, `A330`×1 |
| `2026-11-19` | 4 | 8 | `B787`×3, `B777`×3, `MI8`×1, `A330`×1 |

### 2.2 20 loại nhiều nhất — ánh xạ đã chốt

| # | `CRAFT_P` | Tệp BADA | Tương đương? | Hạng nhiễu động | Model BADA | Bản ghi |
|---:|---|---|---|---|---|---:|
| 1 | `A321` | `A321__` | **trực tiếp** | M | A321-111 | 13,825 |
| 2 | `A21N` | `A21N__` | **trực tiếp** | M | A321-251N | 13,282 |
| 3 | `A320` | `A320__` | **trực tiếp** | M | A320-231 | 9,511 |
| 4 | `B738` | `B738__` | **trực tiếp** | M | B737-800 | 6,499 |
| 5 | `A20N` | `A20N__` | **trực tiếp** | M | A320-271N | 5,907 |
| 6 | `A333` | `A333__` | **trực tiếp** | H | A330-301 | 5,749 |
| 7 | `B38M` | `B38M__` | **trực tiếp** | M | B737-8 MAX | 5,628 |
| 8 | `A359` | `A359__` | **trực tiếp** | H | A350-941 | 4,293 |
| 9 | `B77W` | `B77W__` | **trực tiếp** | H | B777-300ER | 2,722 |
| 10 | `B789` | `B789__` | **trực tiếp** | H | B787-9 | 2,538 |
| 11 | `B78X` | `B78X__` | **trực tiếp** | H | B787-10 | 1,537 |
| 12 | `B77L` | `B77L__` | **trực tiếp** | H | B777-200LR | 1,534 |
| 13 | `B788` | `B788__` | **trực tiếp** | H | B787-8 | 1,334 |
| 14 | `B744` | `B744__` | **trực tiếp** | H | B747-400 | 1,308 |
| 15 | `B763` | `B763__` | **trực tiếp** | H | B767-300ER | 1,278 |
| 16 | `A332` | `A332__` | **trực tiếp** | H | A330-243 | 1,095 |
| 17 | `AT72` | `AT72__` | **trực tiếp** | M | 72-200 | 917 |
| 18 | `AT76` | `AT76__` | **trực tiếp** | M | 72-212A 600 | 502 |
| 19 | `A319` | `A319__` | **trực tiếp** | M | A319-131 | 438 |
| 20 | `A339` | `A339__` | **trực tiếp** | H | A330-941 | 344 |

`tương đương` = BADA không có bộ hệ số riêng, dùng model gần nhất (cờ `*` trong `SYNONYM.NEW`); `trực tiếp` = có bộ hệ số riêng (cờ `-`). Trong hai ngày đánh giá có **34 chuyến** dùng model tương đương.



## 3. Việc 2 — Quy tắc suy mực bay hành trình (RFL)

Nguồn cất/hạ **không có cột mực bay** (kiểm kê mục 9.1 — đã quét `ROUTE`/`ROUTE_FPL`/`VIA`/`REMARK` tìm `N0450F350`, 0 kết quả). RFL phải suy, nhưng suy **từ ba nguồn đo được**, không từ phán đoán.


### 3.1 Vì sao một mình nhóm quá cảnh KHÔNG đủ

| Dải cự ly ADEP→ADES (NM) | Bản ghi quá cảnh | Bản ghi cất/hạ |
|---|---:|---:|
| 0–100 | 0 | 503 |
| 100–200 | 0 | 3,791 |
| 200–300 | 0 | 1,663 |
| 300–390 | 0 | 5,511 |
| 390–600 | 169 | 9,961 |
| 600–1000 | 4,048 | 11,609 |
| 1000–1500 | 11,147 | 5,362 |
| 1500–2500 | 14,629 | 6,526 |
| 2500–9999 | 4,149 | 2,296 |

Bản ghi quá cảnh **ngắn nhất là 391.0 NM** — dưới mốc đó nhóm quá cảnh **không có một bản ghi nào**, trong khi nguồn cất/hạ có **11,468 bản ghi** dưới 390 NM (24.3%). Vì vậy mốc **390 NM** trong quy tắc là **biên đo được**, không phải con số chọn tay.


### 3.2 Ba thành phần của quy tắc

```
RFL = nắn_bán_vòng( min( mức_kinh_nghiệm(loại, cự_ly),
                          trần_khai_thác_BADA(loại),
                          trần_hình_học_BADA(loại, cự_ly) ) )
```

| Thành phần | Nguồn | Phủ | Số mẫu |
|---|---|---|---|
| `mức_kinh_nghiệm` ≥ 390 NM | nhóm quá cảnh tháng 11 (cột `Mực bay`) | 390 NM trở lên | 17,115 (học) + 17,027 (giữ lại) |
| `mức_kinh_nghiệm` < 390 NM | `WebATM/static/data/traffic/normalized/fpl_20260222_normalized.csv` — mực bay Item 15 **thực khai** ngày 2026-02-22, chuyến nội địa | 0–390 NM | 362 (học) + 346 (giữ lại) |
| `trần_khai_thác_BADA` | `Max Alt. [ft]` trong `.PTF` | 264 loại | — |
| `trần_hình_học_BADA` | tích phân ROCD/TAS bảng leo + xuống của `.PTF` | 264 loại | — |
| `nắn_bán_vòng` | đo trên chính nhóm quá cảnh | tuân thủ 91.6% | 32,362 |

> Khi suy, mô hình **không** tra theo ô cự ly cố định mà lấy **trung vị của 60 mẫu có cự ly gần nhất** (30 mẫu khi tách theo loại tàu bay). Tra theo ô cố định gây lệch hệ thống: đo trên phần giữ lại, bảng ô cho chặng ngắn lệch trung vị −2.000 ft vì một ô rộng 100 NM dùng chung một trung vị. Hai bảng dưới đây là **ảnh chụp để đọc**, không phải cách tra.


**Bảng kinh nghiệm quá cảnh — trung vị theo dải cự ly** (nửa dữ liệu dùng để dựng bảng, seed cố định):

| Dải cự ly (NM) | n | p10 (ft) | Trung vị (ft) | p90 (ft) |
|---|---:|---:|---:|---:|
| 390–600 | 86 | 24,000 | **31,000** | 37,000 |
| 600–800 | 262 | 29,000 | **31,000** | 34,112 |
| 800–1,000 | 1,789 | 32,000 | **34,000** | 40,000 |
| 1,000–1,200 | 879 | 32,000 | **34,000** | 37,000 |
| 1,200–1,500 | 4,668 | 32,000 | **35,000** | 39,000 |
| 1,500–2,000 | 4,146 | 31,000 | **35,000** | 39,000 |
| 2,000–2,500 | 3,214 | 32,000 | **36,000** | 40,000 |
| 2,500–3,000 | 1,035 | 33,000 | **37,000** | 40,000 |
| ≥ 3,000 | 1,036 | 30,000 | **34,000** | 40,000 |

**Bảng kinh nghiệm chặng ngắn — FPL 2026-02-22** (708 chuyến nội địa có mực bay Item 15), dải mà nhóm quá cảnh để trống:

| Dải cự ly (NM) | n | p10 (ft) | Trung vị (ft) | p90 (ft) |
|---|---:|---:|---:|---:|
| 0–150 | 24 | 8,000 | **13,000** | 23,000 |
| 150–250 | 35 | 21,000 | **26,000** | 30,000 |
| 250–350 | 108 | 30,000 | **32,000** | 35,000 |
| 350–390 | 3 | 32,000 | **34,000** | 35,000 |

**Quy tắc bán vòng — đo được, không giả định:**

| Phương vị thật ADEP→ADES | Mức LẺ | Mức CHẴN |
|---|---:|---:|
| Đông (000–179) | 15,590 | 1,210 |
| Tây (180–359) | 1,494 | 14,068 |

→ Đông→lẻ và Tây→chẵn chiếm **91.6%** của 32,362 bản ghi quá cảnh có mực chia hết 1.000 ft. Vì vậy bước nắn là **có căn cứ đo được**. Lệch một mức thì **hạ xuống** (bảo thủ hơn về năng lượng và trần bay).


### 3.3 Trần hình học — vì sao phải tính theo cự ly

Tàu bay phải leo lên RFL rồi xuống. Tích phân ROCD và TAS của bảng `.PTF` cho **cự ly leo** và **cự ly xuống**; mức cao nhất khả thi là mức mà `cự_ly_leo + cự_ly_xuống ≤ 90% × cự_ly_chặng`.

| Cự ly chặng (NM) | `A320__` | `A21N__` | `AT72__` | `A359__` | `B77W__` |
|---|---:|---:|---:|---:|---:|
| 100 | FL160 | FL160 | FL160 | FL140 | FL160 |
| 150 | FL220 | FL220 | FL200 | FL200 | FL220 |
| 200 | FL280 | FL280 | FL240 | FL260 | FL280 |
| 300 | FL370 | FL350 | FL250 | FL330 | FL350 |
| 400 | FL390 | FL370 | FL250 | FL370 | FL390 |
| 600 | FL410 | FL390 | FL250 | FL410 | FL410 |

> Trần hình học là **trần**, không phải dự báo: ở 600 NM nó cho A320 FL410 trong khi hai bảng kinh nghiệm ở mục 3.2 đo được trung vị quanh FL310–FL330. Nó chỉ **ràng buộc** ở chặng ngắn — đúng **3.4%** số chuyến suy diễn bị nó cắt, còn lại do mức kinh nghiệm quyết định:


| Ràng buộc nào quyết định RFL | % chuyến suy diễn |
|---|---:|
| `kinh_nghiem` | 94.2% |
| `tran_hinh_hoc` | 3.4% |
| `cap_thanh_pho` | 2.5% |

### 3.4 Kiểm chứng trên dữ liệu GIỮ LẠI

> Bảng được dựng từ **một nửa** dữ liệu (seed cố định); nửa còn lại chưa từng được dùng. Chạm vào chính dữ liệu đã dựng bảng thì chỉ chứng minh bảng nhất quán với chính nó.

| Tập kiểm | n | Lệch trung vị (ft) | Lệch tuyệt đối trung vị (ft) | ≤1.000 ft | ≤2.000 ft | ≤4.000 ft |
|---|---:|---:|---:|---:|---:|---:|
| Quá cảnh — nửa giữ lại | 17,027 | -1,000 | 2,000 | 39.2% | 70.5% | 92.0% |
| FPL 22/02 — nửa giữ lại | 346 | -1,000 | 2,000 | 42.2% | 61.0% | 80.9% |
| **ADS-B 05/06 — độc lập hoàn toàn** | 626 | +50 | 2,000 | 28.8% | 55.0% | 75.6% |
| ADS-B, riêng chặng < 390 NM | 325 | +2,000 | 2,000 | 28.9% | 56.0% | 82.2% |

> ADS-B ngày 05/06/2026 **không tham gia mô hình** — để dành đúng cho phép kiểm này. Nó là hệ thống khác (giám sát, không phải kế hoạch bay) và tháng khác, nên là phép kiểm độc lập mạnh nhất có được.


> Sai số còn lớn là **bản chất của đại lượng**, không phải lỗi mô hình: ngay trong cùng một dải cự ly, mực bay thực khai đã trải p10–p90 rộng 6.000–8.000 ft (xem hai bảng ở mục 3.2). Mô hình dự báo **trung vị**, nên không thể hẹp hơn độ trải của chính dữ liệu. Vì vậy mọi RFL suy diễn đều mang `can_xac_nhan: true`.


**Đối chiếu chéo BA nguồn độc lập trong dải chồng lấn 390–800 NM** — ba hệ thống khác nhau, ba tháng khác nhau:

| Nguồn | n | Trung vị (ft) |
|---|---:|---:|
| Quá cảnh 11/2026 (kế hoạch bay), 390–600 NM | 86 | **31,000** |
| Quá cảnh 11/2026 (kế hoạch bay), 600–800 NM | 262 | **31,000** |
| FPL 22/02/2026 (Item 15), 390–800 NM | 182 | **33,000** |
| ADS-B 05/06/2026 (giám sát), 390–800 NM | 301 | **35,000** |

Ba nguồn chênh nhau **tối đa 4.000 ft** ở cùng một dải cự ly. Đó vừa là bằng chứng ba nguồn nhất quán ở mức dải, vừa là thước đo độ chính xác tối đa có thể kỳ vọng của bất kỳ quy tắc suy nào.


### 3.5 Phân bố RFL đã suy — hai ngày


**`2026-11-29`** — 2,844 chuyến

| Mực bay (ft) | Chuyến |  |
|---:|---:|---|
| 10,000 | 1 | `█` |
| 15,000 | 6 | `█` |
| 16,000 | 3 | `█` |
| 17,000 | 18 | `█` |
| 18,000 | 19 | `██` |
| 19,000 | 10 | `█` |
| 20,000 | 5 | `█` |
| 21,000 | 38 | `███` |
| 22,000 | 47 | `████` |
| 23,000 | 9 | `█` |
| 24,000 | 10 | `█` |
| 25,000 | 4 | `█` |
| 26,000 | 7 | `█` |
| 27,000 | 18 | `█` |
| 28,000 | 35 | `███` |
| 29,000 | 150 | `████████████` |
| 30,000 | 234 | `███████████████████` |
| 31,000 | 164 | `█████████████` |
| 32,000 | 286 | `███████████████████████` |
| 33,000 | 346 | `████████████████████████████` |
| 34,000 | 295 | `████████████████████████` |
| 35,000 | 313 | `█████████████████████████` |
| 36,000 | 255 | `█████████████████████` |
| 37,000 | 196 | `████████████████` |
| 38,000 | 115 | `█████████` |
| 39,000 | 110 | `█████████` |
| 40,000 | 99 | `████████` |
| 41,000 | 42 | `███` |
| 42,000 | 1 | `█` |
| 43,000 | 5 | `█` |
| 45,000 | 3 | `█` |

**`2026-11-19`** — 2,660 chuyến

| Mực bay (ft) | Chuyến |  |
|---:|---:|---|
| 5,000 | 3 | `█` |
| 6,000 | 4 | `█` |
| 9,000 | 1 | `█` |
| 15,000 | 6 | `█` |
| 16,000 | 3 | `█` |
| 17,000 | 10 | `█` |
| 18,000 | 11 | `█` |
| 19,000 | 9 | `█` |
| 20,000 | 3 | `█` |
| 21,000 | 41 | `███` |
| 22,000 | 42 | `████` |
| 23,000 | 8 | `█` |
| 24,000 | 2 | `█` |
| 25,000 | 4 | `█` |
| 26,000 | 8 | `█` |
| 27,000 | 11 | `█` |
| 28,000 | 28 | `██` |
| 29,000 | 133 | `███████████` |
| 30,000 | 197 | `█████████████████` |
| 31,000 | 198 | `█████████████████` |
| 32,000 | 286 | `████████████████████████` |
| 33,000 | 329 | `████████████████████████████` |
| 34,000 | 263 | `██████████████████████` |
| 35,000 | 283 | `████████████████████████` |
| 36,000 | 230 | `████████████████████` |
| 37,000 | 163 | `██████████████` |
| 38,000 | 114 | `██████████` |
| 39,000 | 112 | `██████████` |
| 40,000 | 99 | `████████` |
| 41,000 | 38 | `███` |
| 42,000 | 2 | `█` |
| 43,000 | 11 | `█` |
| 45,000 | 8 | `█` |

Quy tắc nào đã quyết định RFL (gộp hai ngày):

| Quy tắc | Chuyến |
|---|---:|
| `nguon_truc_tiep` | 2,474 |
| `qua_canh_loai_va_cu_ly` | 2,232 |
| `fpl_20260222_cu_ly` | 694 |
| `cap_thanh_pho_fpl_20260222` | 75 |
| `qua_canh_cu_ly` | 29 |

> Mọi RFL suy diễn đều mang `can_xac_nhan: true` kèm `rfl_mo_ta` ghi đủ mức kinh nghiệm, hai trần BADA, ràng buộc nào đã cắt và bước nắn bán vòng.


### 3.6 Thời điểm khởi tạo

| Ngày | Sớm nhất (s) | Muộn nhất (s) | Chuyến có mốc > 86.400 s |
|---|---:|---:|---:|
| `2026-11-29` | 240 | 113,946 | 63 |
| `2026-11-19` | 24 | 110,503 | 56 |

`thoi_diem_tao_s` đếm **giây từ 00:00 UTC của chính ngày đó**, theo đúng quy ước của bảng hợp nhất. Mốc vượt 86.400 s là chuyến có giờ nguồn rơi sang ngày hôm sau — **kịch bản của một ngày vì vậy dài hơn 24 giờ**, cần tính đến khi đóng gói `.scn`.


| Kiểu chuyến | Mốc khởi tạo lấy từ |
|---|---|
| `noi_dia`, `roi_vn` | `gio_cat_utc` — giờ cất cánh đo được |
| `vao_vn` | `gio_ha_utc` − (cự ly chuỗi ÷ 400 kt) — **ước tính, chưa hiệu chuẩn** |
| `ngoai_vn` (`QC MB`) | `gio_vao_fir` |
| `ngoai_vn` (`QC MN`) | `gio_cat_nguon` — **nhãn cột còn nghi vấn** |



## 4. Việc 3 — Dựng đường bay

Toạ độ điểm lấy từ **2,783 điểm** gộp từ 6 nguồn, ưu tiên AIP trước:

| Nguồn toạ độ | Số lần nhận (trước khi khử trùng toạ độ) |
|---|---:|
| `ptb_base` | 673 |
| `kmz_waypoint` | 1,946 |
| `kmz_sig_point` | 185 |
| `kmz_navaid` | 41 |
| `bluesky_nav.dat` | 925 |
| `bluesky_fix.dat` | 1,428 |

Phát hiện **2 trường hợp cùng tên nhưng lệch quá 500 m giữa hai nguồn** — giữ nguồn ưu tiên cao hơn, ghi lại để truy ngược:

| Tên | Giữ (nguồn) | Bỏ (nguồn) | Lệch (m) |
|---|---|---|---:|
| `NIXIV` | ptb_base | kmz_waypoint | 590 |
| `KANGU` | ptb_base | kmz_waypoint | 548 |

### 4.1 Độ phủ phương thức bay — 21 sân bay

Nguồn: `FTS Server/data/ptb/base/AIRAC-2026-10-29/<ICAO>.json` (dữ liệu AIP có **toạ độ + cao độ + tốc độ**), không dùng KMZ làm nguồn chính vì KMZ chỉ có hình học 2D.

| Sân bay | SID đủ toạ độ | STAR đủ toạ độ | Fix thiếu toạ độ |
|---|---:|---:|---|
| `VVBM` | 12/12 | 20/20 | — |
| `VVCA` | 6/6 | 6/6 | — |
| `VVCI` | 10/10 | 14/14 | — |
| `VVCR` | 9/9 | 9/9 | — |
| `VVCS` | 8/8 | 6/6 | — |
| `VVCT` | 18/18 | 14/14 | — |
| `VVDB` | 3/3 | 2/2 | — |
| `VVDH` | 4/4 | 8/8 | — |
| `VVDL` | 6/6 | 13/13 | — |
| `VVDN` | 8/8 | 24/24 | — |
| `VVNB` | 15/15 | 65/65 | — |
| `VVPB` | 7/7 | 5/5 | — |
| `VVPC` | 8/8 | 7/7 | — |
| `VVPK` | 8/8 | 8/8 | — |
| `VVPQ` | 11/11 | 9/11 | `PQ728`, `TIHAN` |
| `VVRG` | 8/8 | 8/8 | — |
| `VVTH` | 4/4 | 5/5 | — |
| `VVTS` | 28/30 | 13/13 | `TS854` |
| `VVTX` | 4/4 | 6/6 | — |
| `VVVD` | 7/7 | 6/6 | — |
| `VVVH` | 7/7 | 12/12 | — |

### 4.2 Điểm vào/ra FIR của nhóm quá cảnh

Cột `Điểm vào`/`Điểm ra` (chỉ `QC MB` có) dùng **20 tên khác nhau** trên **42,000 lượt**; tra được toạ độ **18/20**.


Không tra được — liệt kê đầy đủ:

| Tên điểm | Số lượt |
|---|---:|
| `NB11L` | 1 |
| `LL005` | 1 |

`QC MN` **không có** hai cột này (17,688 bản ghi) → điểm vào/ra được suy bằng cách cắt vòng tròn lớn ADEP→ADES với biên FIR Hồ Chí Minh (`vatm_acc_fir_2026.geojson`), mang cờ `DIEM_VAO_RA_SUY_TU_HINH_HOC_FIR`.


### 4.3 Đoạn đường dài

Đồ thị đường bay ATS dựng từ `vatm_ats_routes.geojson` (dữ liệu VATM 2026): **284 cạnh · 185 nút · 77 mã đường bay** (tệp gốc có 84 mã); 14/298 feature không gắn được hai đầu về tên điểm trong ngưỡng 500 m nên bị bỏ. Hai đầu được gắn **bằng toạ độ**, không bằng tên — theo đúng cảnh báo ở hướng dẫn mục 4.3.


| Cách nối đoạn đường dài | Chuyến (gộp hai ngày) |
|---|---:|
| `DUONG_DAI_TU_DO_THI_ATS` | 2,051 |
| `DUONG_DAI_LA_DOAN_THANG` | 1,302 |


## 5. Những gì CÒN THIẾU — danh sách dứt khoát


**1. Cấu hình đường cất hạ cánh của hai ngày**

- Hệ quả: SID/STAR được chọn theo phương vị tới điểm đầu mút kia, nên đường CHC là **hệ quả** của lựa chọn đó chứ không phải dữ liệu thật. Mọi chuyến mang cờ `DUONG_CHC_GIA_DINH`.
- Cần: Cấu hình CHC thực tế ngày 29/11 và 19/11 (ADS-B / CAT062 / nhật ký ATS), hoặc quy ước chọn theo gió do anh chỉ định.

**2. Hiệu chuẩn thời điểm khởi tạo cho chuyến ĐẾN**

- Hệ quả: `thoi_diem_tao_s` của chuyến vào Việt Nam = `gio_ha_utc` trừ (cự ly chuỗi ÷ 400 kt). Hướng dẫn mục 4.3 đã đo sai số ước lượng thời gian bay tới **85 s**, nên con số này chưa dùng để xếp phân cách được.
- Cần: Chạy bước 3 (hiệu chuẩn bằng mô phỏng thật) sau khi chốt phạm vi kịch bản.

**3. Mực bay thực đo cho chặng dưới 390 NM trong CHÍNH tháng 11/2026**

- Hệ quả: Bảng chặng ngắn lấy từ mực bay Item 15 của bộ FPL 2026-02-22 (708 chuyến nội địa) — đúng đại lượng cần, nhưng là một ngày của tháng khác.
- Cần: ADS-B hoặc CAT062 của 29/11 và 19/11/2026; hoặc bản FPL có Item 15.

**4. Tệp quá cảnh tháng 11/2026**

- Hệ quả: Nhóm quá cảnh thực tế là 11/2025 (kiểm kê mục 5). Toàn bộ chuyến quá cảnh trong bảng mang cờ `HOP_NHAT:LECH_NAM`.
- Cần: `QC MB`/`QC MN` tháng 11/2026 — kho gốc hiện dừng ở tháng 10/2026.

**5. Xác nhận nhãn hai cột giờ của `QC MN`**

- Hệ quả: Thời điểm khởi tạo của chuyến quá cảnh miền Nam lấy từ `gio_cat_nguon`, mang cờ `MOC_THOI_GIAN_QC_MN_CHUA_XAC_NHAN`.
- Cần: Xác nhận hai cột `Thời gian cất`/`Thời gian hạ` là giờ vào/ra FIR (bằng chứng đo được ở `FPL_THANG11_HOP_NHAT.md` mục 9.3).

**6. Toạ độ các sân bay mới**

- Hệ quả: Trên toàn bảng hợp nhất có 32 mã ICAO không tra được toạ độ ở cả `vatm_aerodromes.geojson` lẫn `airports.dat` của engine (chu kỳ dữ liệu 2013) — phần lớn là sân bay khai trương sau 2013. Riêng hai ngày đánh giá dính 17 mã, làm mất 192 chuyến — nguyên nhân loại lớn nhất sau chuyến huỷ.
- Cần: Bổ sung toạ độ cho 17 mã ở bảng mục 1.1, hoặc chấp nhận loại các chuyến đó khỏi kịch bản.

**7. Đoạn đường dài chưa bám đúng đường bay ATS cho mọi chuyến**

- Hệ quả: Đồ thị ATS chỉ có 284 cạnh / 185 nút; cặp điểm không nối được thì đoạn đường dài là **đoạn thẳng** — 1,302 chuyến trong hai ngày mang cờ `DUONG_DAI_LA_DOAN_THANG`.
- Cần: Bộ dữ liệu đường bay ATS đầy đủ fix-to-fix (AIXM), hoặc chấp nhận xấp xỉ.

**8. Ánh xạ BADA cho các mã hạng gộp và trực thăng**

- Hệ quả: Các chuyến mang mã này bị loại khỏi bảng (nhóm `ma_loai_khong_co_trong_BADA`).
- Cần: Anh duyệt bảng đề xuất ở mục 2.1 — script không tự thay thế.

---

**Dừng tại đây.** Chưa sinh `.scn`, chưa hiệu chuẩn thời điểm tạo tàu (bước 3 của `HUONG_DAN_TAO_KICH_BAN.md`), chưa đo trần engine để quyết định gói một tệp hay tách vùng.

