# Báo cáo đối soát Phase 3: PTB chuẩn (AIP) và hình học hiển thị

Sinh bởi `FTS Server/tools/airways/ptb/doi_soat_ptb.py` (xác định, không dùng giờ hệ thống). Nguồn: `data/ptb/base/AIRAC-2026-10-29`, `procedures_index.json`, `procedures_by_airport/*.geojson`.

## 1. Bảng tổng hợp theo sân bay

| ICAO | PTB AIP | khớp tên | khớp qua alias | không khớp | PTB hiển thị không có trong AIP | điểm có tọa độ | ≤30 m | 30–185 m | >185 m | không tìm thấy | fix thiếu tọa độ (có/không có trong geojson) | nghi vấn độ cao |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| VVBM | 41 | 41 | 0 | 0 | 49 | 45 | 39 | 0 | 0 | 6 | 0/0 | 0 (mạnh 0) |
| VVCA | 17 | 17 | 0 | 0 | 26 | 38 | 34 | 0 | 0 | 4 | 0/0 | 0 (mạnh 0) |
| VVCI | 30 | 0 | 30 | 0 | 23 | 3 | 3 | 0 | 0 | 0 | 45/0 | 0 (mạnh 0) |
| VVCM | 6 | 0 | 2 | 4 | 6 | 13 | 0 | 0 | 0 | 13 | 0/0 | 0 (mạnh 0) |
| VVCR | 34 | 29 | 2 | 3 | 28 | 0 | 0 | 0 | 0 | 0 | 56/0 | 0 (mạnh 0) |
| VVCS | 18 | 14 | 4 | 0 | 18 | 27 | 26 | 0 | 0 | 1 | 1/0 | 0 (mạnh 0) |
| VVCT | 38 | 6 | 32 | 0 | 26 | 0 | 0 | 0 | 0 | 0 | 46/0 | 2 (mạnh 0) |
| VVDB | 7 | 7 | 0 | 0 | 14 | 21 | 19 | 0 | 0 | 2 | 0/0 | 0 (mạnh 0) |
| VVDH | 18 | 18 | 0 | 0 | 21 | 42 | 38 | 0 | 0 | 4 | 0/0 | 0 (mạnh 0) |
| VVDL | 25 | 17 | 6 | 2 | 3 | 51 | 0 | 0 | 0 | 51 | 0/0 | 0 (mạnh 0) |
| VVDN | 40 | 39 | 1 | 0 | 55 | 58 | 48 | 0 | 1 | 9 | 10/0 | 0 (mạnh 0) |
| VVNB | 96 | 14 | 0 | 82 | 19 | 112 | 0 | 0 | 0 | 112 | 0/0 | 3 (mạnh 0) |
| VVPB | 15 | 10 | 5 | 0 | 19 | 0 | 0 | 0 | 0 | 0 | 41/0 | 5 (mạnh 0) |
| VVPC | 21 | 13 | 7 | 1 | 20 | 0 | 0 | 0 | 0 | 0 | 44/0 | 1 (mạnh 0) |
| VVPK | 22 | 15 | 2 | 5 | 37 | 48 | 42 | 0 | 0 | 6 | 0/0 | 0 (mạnh 0) |
| VVPQ | 34 | 0 | 0 | 34 | 22 | 43 | 0 | 0 | 0 | 43 | 0/8 | 8 (mạnh 4) |
| VVRG | 19 | 14 | 5 | 0 | 42 | 27 | 25 | 0 | 0 | 2 | 0/0 | 0 (mạnh 0) |
| VVTH | 15 | 14 | 1 | 0 | 12 | 30 | 23 | 0 | 0 | 7 | 0/0 | 0 (mạnh 0) |
| VVTS | 56 | 7 | 0 | 49 | 153 | 131 | 111 | 0 | 0 | 20 | 12/5 | 3 (mạnh 0) |
| VVTX | 16 | 0 | 15 | 1 | 52 | 32 | 25 | 0 | 0 | 7 | 0/0 | 0 (mạnh 0) |
| VVVD | 14 | 0 | 14 | 0 | 18 | 0 | 0 | 0 | 0 | 0 | 17/0 | 0 (mạnh 0) |
| VVVH | 25 | 0 | 18 | 7 | 39 | 20 | 20 | 0 | 0 | 0 | 36/0 | 3 (mạnh 0) |
| **Tổng** | 607 | 275 | 144 | 188 | 702 | 741 | 453 | 0 | 1 | 287 | | 25 |

Ghi chú: 'nghi vấn độ cao' chỉ báo cáo, không phải lỗi; 'mạnh' = mâu thuẫn cứng (trần sau thấp hơn sàn trước với SID, hoặc ngược lại với STAR/IAP).

## 2. Quy tắc alias đã áp dụng

- R1 (khop): doi chu hoa, gop khoang trang - khong tinh la alias
- R2: xoa ky tu zero-width (U+200B) va khoang trang rong (ten hien thi co ky tu an)
- R3: doi '_' thanh khoang trang (VD 'RNP_Z_RWY_15' -> 'RNP Z RWY 15')
- R4: bo tien to 'SID '/'STAR '/'IAP ' o dau ten hien thi (tien to nhom thu muc)
- R5: bo them so duong CHC dung ngay sau tien to (VD 'SID 03 CATBA 1C' -> 'CATBA 1C') - chi khi phan con lai trung dung ten AIP
- R6: bo tu 'RWY' (va 'RW' dinh lien so): 'RNP Z RWY10L' -> 'RNP Z 10L'
- R7: bo hau to ' (n)' (nhieu hinh hoc cua cung mot PTB: 'BIPHU 1A (1)') -> alias dang danh sach
- R8: bo hau to hang tau ' CAT AB|CD|C|ABC' hoac ' AB|CD' (ten AIP khong co hang tau; day la trang tri cua ban ve theo nhom may bay)
- R9: tach chu-so dinh lien 'ANKIN1A' -> 'ANKIN 1A'
- R10: dang '<RWY> <LOAI>' ('11L ILS') doi thanh '<LOAI> <RWY>' roi chi nhan khi khop duy nhat mot ten AIP chua duoc khop (cho phep chu bien the X/Y/Z/W giua loai va RWY)
- Khong alias: khac AIRAC ('AC 7A' != 'AC 1P'), hau to '_N', '(LNAV)', 'x', ten khac chu bien the
- Quy tac ap dung tich luy theo thu tu R2..R9; sau moi buoc thu khop dung ten AIP cung loai
- Ten AIP da khop (R1) thi khong nhan alias (tranh hai hinh hoc cho mot PTB tru R7)

Tổng số PTB AIP có alias: 144 (ghi tại `FTS Server/data/ptb/alias_ten_ptb.json`).

## 3. Tên không khớp theo sân bay

### VVBM SID
- Hiển thị không có trong AIP (16): DOVIN 1A, DOVIN 1B, ENGIM 1A, ENGIM 1B, ENRIN 1A, ENRIN 1B, MEVON 1A, MEVON 1B, NOBID 1B, NOBIN 1A, ONEBI 2A, ONEBI 2B, PATMA 1A, PATMA 1B, SID 09, SID 27

### VVBM STAR
- Hiển thị không có trong AIP (16): 27, DOVIN 1C, DOVIN 1D, ENGIM 1C, ENGIM 1D, ENRIN 1C, ENRIN 1D, MEVON 1C, MEVON 1D, NOBID 1C, NOVID 1D, ONEBI 2C, ONEBI 2D, TANGO 1C, TSH 1D, Unknown

### VVBM IAP
- Hiển thị không có trong AIP (17): ILS V 09, ILS W 09, ILS X 09, ILS Y 09, ILS Z 09, Unknown, VOR V 09, VOR V 27, VOR W 09, VOR W 27, VOR X 09, VOR X 27, VOR Y 09, VOR Y 27, VOR Z 09, VOR Z 27, _Points_

### VVCA SID
- Hiển thị không có trong AIP (8): BANSU 1A, BANSU 1B, DAN 1C, DAN 1H, KUMUN 1K, KUMUN 1L, SID 14, SID 32

### VVCA STAR
- Hiển thị không có trong AIP (6): 32, BANSU 1C, DAN 1J, KUMUN 1M, STAR 14, STAR 32

### VVCA IAP
- Hiển thị không có trong AIP (12): ILS 32 CAT AB, ILS 32 CAT CD, ILS Y 32 CD, ILS Z 32 AB, VOR 14 CAT AB, VOR 14 CAT CD, VOR 32 CAT AB, VOR 32 CAT CD, VOR Y 14 CD, VOR Y 32 CD, VOR Z 14 AB, VOR Z 32 AB

### VVCI SID
- Hiển thị không có trong AIP (12): SID LOCHA 1A, SID LOCHA 1B, SID PHUTA 1A, SID PHUTA 1B, SID TUCHA 1A, SID TUCHA 1B, SID TUCHA 1C, SID VANUC 1A, SID VANUC 1B, SID VIBAO 1A, SID VIBAO 1B, TUCHA CONVEN 25

### VVCI STAR
- Hiển thị không có trong AIP (5): STAR NAH 1C, STAR NAH 1D, STAR NOB 1A, STAR PHUTA 1H, STAR VANUC 1F

### VVCI IAP
- Hiển thị không có trong AIP (6): IAP ILS V 07, IAP ILS Y 07 CAT CD, IAP ILS Z 07, IAP VOR 25, IAP VOR Y 07 CAT CD, IAP VOR Z 07

### VVCM SID
- AIP không có bản hiển thị (2): TRN 1N, TRN 1P
- Hiển thị không có trong AIP (2): ATSUK 1C, ATSUK 1D

### VVCM STAR
- AIP không có bản hiển thị (2): TRN 1Q, TRN 1R
- Hiển thị không có trong AIP (1): ATSUK 1F

### VVCM IAP
- Hiển thị không có trong AIP (3): CM002, CM003, ILS Y RWY27

### VVCR SID
- AIP không có bản hiển thị (1): KOPOM 1A
- Hiển thị không có trong AIP (11): DALAT 1A, DALAT 1B, KARAN 1A, KARAN 1B, KARAN 1C, KOMPO 1A, NITOM 1A, NITOM 1B, Navaids, PTH 1A, PTH 1B

### VVCR STAR
- Hiển thị không có trong AIP (8): NHATA 1A, NHATA 1C, PANCA 1A, PANCA 1C, PHUSA 1A, PHUSA 1C, SUIDA 1A, SUIDA 1C

### VVCR IAP
- AIP không có bản hiển thị (2): VOR X 20R, VOR Z 20R
- Hiển thị không có trong AIP (9): ILS Y 02L, ILS Y 02R, ILS Z 20L, VOR AB 02L, VOR C 02L, VOR X 20R x, VOR Y 20L, VOR Y 20R, VOR Z 20R x

### VVCS SID
- Hiển thị không có trong AIP (9): NIXIV 1A, NIXIV 1B, NIXIV 1H, SID 11, SID 29, SID NDB 11 AB, VEPKI 1A, VEPKI 1B, VEPKI 1H

### VVCS STAR
- Hiển thị không có trong AIP (2): STAR 11, STAR 29

### VVCS IAP
- Hiển thị không có trong AIP (7): 11 NDB CAT AB, 11 NDB CAT C, 29 NDB CAT AB, 29 NDB CAT C, IAP 11, IAP 29, VOR 29 AB

### VVCT SID
- Hiển thị không có trong AIP (14): ANHOA 2C, ANHOA 2D, CANTO 3C, CANTO 3D, CHUTA 4C, CHUTA 4D, DOTHA 4C, DOTHA 4D, SID 06, SID 24, VINLO 3C, VINLO 3D, XUTHO 3C, XUTHO 4D

### VVCT STAR
- Hiển thị không có trong AIP (1): ENPAS 1G

### VVCT IAP
- Hiển thị không có trong AIP (11): FAP, ILS 06, ILS RWY 06, RNP 06, RNP 24, VOR 06, VOR 24, VOR RWY 06, VOR RWY 24, WP FAF, _Points_

### VVDB SID
- Hiển thị không có trong AIP (4): BQ 2A, BQ 2B, LADON 2A, SID 17

### VVDB STAR
- Hiển thị không có trong AIP (6): BQ 2C, BQ 2D, BQ 2E, BQ 2F, LADON 2B, STAR 35

### VVDB IAP
- Hiển thị không có trong AIP (4): Unknown, VOR X 35, VOR Y 35, VOR Z 35

### VVDH SID
- Hiển thị không có trong AIP (6): KAMSU 1T, KAMSU 1U, KONCO 1T, KONCO 1U, SID 11, SID 29

### VVDH STAR
- Hiển thị không có trong AIP (6): KAMSU 1V, KAMSU 1W, KONCO 1V, KONCO 1W, STAR 11, STAR 29

### VVDH IAP
- Hiển thị không có trong AIP (9): IAP 11, IAP 29, ILS W 29, ILS Z 29, VOR Y 11, VOR Y 29, VOR Z 11, VOR Z 29, _Points_

### VVDL SID
- AIP không có bản hiển thị (2): VETOM 2F, VETOM 2G

### VVDL IAP
- Hiển thị không có trong AIP (3): DL001 (ILS 09 CV), DL002, DL003

### VVDN SID
- Hiển thị không có trong AIP (18): BUNTA 2A, BUNTA 2C, CAHEO 1A, CAHEO 1C, CQ 1A, CQ 1C, HUE 1A, HUE 1C, ITBAM 1A, ITBAM 1C, PAPRA 2A, PAPRA 2C, SADIN 1A, SADIN 1C, SID RWY 17, SID RWY 35, VILOT 1A, VILOT 1C

### VVDN STAR
- Hiển thị không có trong AIP (17): BUNTA 2D, BUNTA 2E, CAHEO 1D, CAHEO 1F, CQ 1D, CQ 1E, CQ 1F, HUE 1D, HUE 1F, PAPRA 2D, PAPRA 2F, SADIN 1D, SADIN 1F, STAR RWY 17/35, STAR RWY 35, VILOT 1D, VILOT 1F

### VVDN IAP
- Hiển thị không có trong AIP (20): ILS W 35L, ILS W 35R, ILS Y 35L, ILS Y 35R, ILS Z 35L, ILS Z 35R, VOR W 17L, VOR W 17R, VOR X 17L, VOR X 17R, VOR X 35L, VOR X 35R, VOR Y 17L, VOR Y 17R, VOR Y 35L, VOR Y 35R, VOR Z 17L, VOR Z 17R, VOR Z 35L, VOR Z 35R

### VVNB SID
- AIP không có bản hiển thị (9): BQ 3C, DENMO 3C, DILEN 3C, MC 3B, MC 3C, MC 3D, NAH 3C, NAH 3D, NAKHA 3C
- Hiển thị không có trong AIP (1): 29LR

### VVNB STAR
- AIP không có bản hiển thị (57): BISON 3E, BISON 3F, BISON 3J, BISON 3L, BISON 3M, BISON 3N, BISON 3P, DILEN 3E, DILEN 3F, DILEN 3G, DILEN 3J, DILEN 3K, DILEN 3L, DILEN 3M, DILEN 3N, DILEN 3P, DOKLA 3J, DOKLA 3K, DOKLA 3N, DOKLA 3P, GASSO 3J, GASSO 3K, GASSO 3N, GASSO 3P, HUVAN 3E, HUVAN 3F, HUVAN 3J, HUVAN 3L, HUVAN 3M, HUVAN 3N, HUVAN 3P, MC 3E, MC 3F, MC 3J, MC 3L, MC 3M, MC 3N, MC 3P, NAKHA 3E, NAKHA 3F, NAKHA 3G, NAKHA 3J, NAKHA 3K, NAKHA 3L, NAKHA 3M, NAKHA 3N, NAKHA 3P, PHUTA 3E, PHUTA 3F, PHUTA 3G, VDO 3E, VDO 3F, VDO 3G, VDO 3J, VDO 3K, VDO 3N, VDO 3P
- Hiển thị không có trong AIP (5): 29LR PMS, 29LR SHORTCUT, 29LR TROMBONE, 29LR TROMBONE PMS, PMS Transition 11 29LR

### VVNB IAP
- AIP không có bản hiển thị (16): ILS V 29L, ILS W 11L, ILS W 11R, ILS W 29L, ILS W 29R, ILS X 11L, ILS X 11R, ILS X 29R, RNP Y 11L, RNP Y 11R, RNP Y 29L, RNP Y 29R, RNP Z 11L, RNP Z 11R, RNP Z 29L, RNP Z 29R
- Hiển thị không có trong AIP (13): 11L ILS, 11L RNP, 11L RNP_BaroVNAV, 11R ILS, 11R RNP, 11R RNP_BaroVNAV, 29L ILS, 29L RNP, 29L RNP_BaroVNAV, 29R ILS, 29R RNP, 29R RNP_BaroVNAV, ILS X 29L

### VVPB SID
- Hiển thị không có trong AIP (9): ANTHU 1A, ANTHU 1C, BACMA 1A, BACMA 1B, BACMA 1C, HUTRO 1A, HUTRO 1C, PHUVA 1A, PHUVA 1C

### VVPB STAR
- Hiển thị không có trong AIP (8): ANTHU 1A, BACMA 1A, HUTRO 1A, LATOM 1A, NAMBI 1A, PHADE 1B, PHADE 1C, PHUVA 1A

### VVPB IAP
- Hiển thị không có trong AIP (2): ILS Z RWY 27, VOR RWY 27

### VVPC SID
- AIP không có bản hiển thị (1): KUMUN 1C
- Hiển thị không có trong AIP (8): KAMGO 1G, KAMGO 1H, KUMUBN 1C, KUMUN 1G, KUMUN 1H, NOBID 1H, NOBID 1Q, Unknown

### VVPC STAR
- Hiển thị không có trong AIP (5): KAMGO 1J, KUMUN 1J, NOBID 1R, STAR 15, STAR 33

### VVPC IAP
- Hiển thị không có trong AIP (7): FAF, ILS 33 CD, ILS W 33 CD, VOR 33 CD, VOR Y 33 CD, WP FAP, _Points_

### VVPK SID
- Hiển thị không có trong AIP (12): CQ 1R, CQ 1S, ENGIM 1R, ENGIM 1S, MEVON 1R, MEVOS 1S, SADIN 1R, SADIN 1S, SID 09, SID 27, XAQUA 1R, XAQUA 1S

### VVPK STAR
- Hiển thị không có trong AIP (14): CQ 1T, CQ 1U, ENGIM 1T, ENGIM 1U, MEVON 1T, MEVON 1U, SADIN 1T, SADIN 1U, STAR 09, STAR 09 27 ARC, STAR 27, STAR BT 09 27, XAQUA 1T, ​XAQUA 1U

### VVPK IAP
- AIP không có bản hiển thị (5): ILS W 27, RNP Y 09, RNP Y 27, RNP Z 09, RNP Z 27
- Hiển thị không có trong AIP (11): IAP ILS 27, ILS U 27, ILS Z/Y 27, RNP APCH 09, RNP APCH 27, RNP RW09, RNP RW27, VOR X 09, VOR X 27, VOR Z/Y 09, VOR Z/Y 27

### VVPQ SID
- AIP không có bản hiển thị (11): HOTUN 1C, HOTUN 1D, MINTU 1A, NORTI 1A, NUMDI 1C, NUMDI 1D, OSOTA 1C, OSOTA 1D, TATEM 2A, THILI 1C, TRUMI 2A
- Hiển thị không có trong AIP (9): ADBOP 3D, ADBOP 3E, NUMDI 3D, NUMDI 3E, OSOTA 3D, OSOTA 3E, RG 3D, RG 3E, RG 3F

### VVPQ STAR
- AIP không có bản hiển thị (11): HOTUN 1E, HOTUN 1F, MINTU 1B, NUMDI 1E, NUMDI 1F, OSOTA 1E, OSOTA 1F, TATEM 1B, THILI 1B, TIHAN 1C, TRUMI 2B
- Hiển thị không có trong AIP (8): ADBOP 3F, ADBOP 3G, NUMDI 3F, NUMDI 3G, OSOTA 3F, OSOTA 3G, TUNPO 3F, TUNPO 3G

### VVPQ IAP
- AIP không có bản hiển thị (12): ILS X 10, ILS X 28, ILS Y 10, ILS Y 28, ILS Z 10, ILS Z 28, RNP X 10, RNP X 28, RNP Y 10, RNP Y 28, RNP Z 10, RNP Z 28
- Hiển thị không có trong AIP (5): ILS Y RWY28R, RNP Z RWY10L, RNP Z RWY10R, RNP Z RWY28L, RNP Z RWY28R

### VVRG SID
- Hiển thị không có trong AIP (18): POTIX 1A, POTIX 1B, POTIX 1D, POTIX 1E, SID NDB 08, SID NDB 26, SID VOR 08, SID VOR 26, SID08, SID26, TRN 1A, TRN 1B, TRN 1D, TUNPO 1A, TUNPO 1B, TUNPO 1D, ​TRN 1E, ​TUNPO 1E

### VVRG STAR
- Hiển thị không có trong AIP (12): POTIX 1C, STAR 08, STAR 26, STAR NDB 08 26, STAR VOR ARC 08/26, STAR VOR RGI, TRN 1C, TUNPO 1C, ​POTIX 1G, ​TRN 1G, ​TUNPO 1C, ​TUNPO 1G

### VVRG IAP
- Hiển thị không có trong AIP (12): NDB 08, NDB 08 C, NDB 26, NDB 26 C, RNP 08ZY, RNP 26Y, RNP 26Z, VOR 08, VOR 08 CAT C, VOR Y 26, VOR Y/Z 26, VOR Z 26

### VVTH SID
- Hiển thị không có trong AIP (4): KAMGO 1B, KARAN 1K, ​KAMGO 1E, ​KARAN 1J

### VVTH STAR
- Hiển thị không có trong AIP (6): KAMGO 1K, KARAN 1L, KARAN 1M, STAR 03, STAR 21, ​KAMGO 1L

### VVTH IAP
- Hiển thị không có trong AIP (2): ILS 21_CD, VOR 21_CD

### VVTS SID
- AIP không có bản hiển thị (30): ANTRI 2B, ANTRI 2D, ANTRI 2E, ANTRI 2F, BACHU 2C, BACHU 2D, BACHU 3A, ENPAS 2B, ENPAS 2D, KADUM 2A, KADUM 2D, KADUM 2F, KADUM 2G, KADUM 2K, LANHI 2B, LANHI 2D, LANHI 2E, MALAY 2B, MISAN 2C, MISAN 2D, MISAN 3A, SAPEN 2B, SAPEN 2D, SAPEN 2K, SAPEN 3A, TANOS 2B, TANOS 2D, TANOS 2E, XOBAV 2B, XOBAV 2D
- Hiển thị không có trong AIP (84): AC 7A, AC 7B, ANBOV 7A, ANBOV 7B, ANHOA 5A, ANHOA 5C, ANRAN 7A, ASEBO 7A, ASEBO 7B, ATGAS 7A, ATGAS 7B, BACHU 5A, BACHU 5C, BACHU 5E, BIXEX 5A, BIXEX 5B, BIXEX 5C, BIXEX 5H, BIXEX 5J, BIXEX 5K, BIXEX 5P, BIXEX 5R, BIXEX 5S, BIXEX 5T, BIXEX 5U, DONXO 7B, DOVIN 5A, DOVIN 5B, DOVIN 5C, DOVIN 5L, DOVIN 5M, DOVIN 5N, DOVIN 5V, DOVIN 5X, DOVIN 5Y, DOVIN 5Z, DOVIN 6A, ELSAS 5A, ELSAS 5F, ELSAS 5K, ENPAS 5C+ATGAS 5B, ENPAS 5C+POTIX 5B, ENPAS 7A, ENPAS 7B, MATGI 7A, MATGI 7B, NIXIV 5A, NIXIV 5H, PATMA 5A, PATMA 5B, PATMA 5F, PATMA 5G, PATMA 5K, PATMA 5L, PATMA 5M, PATMA 5N, PATMA 5P, PATMA 7A, PATMA 7B, POTIX 7A, POTIX 7B, PTH 5A, PTH 5B, PTH 5C, PTH 5J, PTH 5K, PTH 5L, PTH 5U, PTH 5V, PTH 5W, PTH 5X, PTH 5Y, SAPEN 5A, SAPEN 5E, SAPEN 5F, SAPEN 5K, SAPEN 7A, SAPEN 7B, TRN 5A, TRN 5J, TRN 5R, Unknown, XOBAV 7A, XOBAV 7B

### VVTS STAR
- AIP không có bản hiển thị (13): BITIS 2G, BITIS 2H, BITIS 2J, DALAP 2G, DALAP 2H, DALAP 2J, ELSAS 2H, SAPEN 2G, SAPEN 2H, SAPEN 2J, VICAL 3G, VICAL 3H, VICAL 3J
- Hiển thị không có trong AIP (48): AC 7C, AC 7D, ANBOV 5A, ANBOV 5B, ANBOV 5E, ANBOV 7C, ANBOV 7D, ASEBO 7C, ASEBO 7D, ATGAS 7C, ATGAS 7D, DOVIN 5D, DOVIN 5E, DOVIN 5P, DOVIN 5Q, DOVIN 6D, DOVIN 6E, ELSAS 5B, ELSAS 5C, ELSAS 5G, ENPAS 7C, ENPAS 7D, MATGI 7C, MATGI 7D, NIXIV 5B, NIXIV 5J, NIXIV 5Q, POTIX 7C, POTIX 7D, PTH 5E, PTH 5M, PTH 6B, RUNOP 7C, RUNOP 7D, SAPEN 5B, SAPEN 5G, SAPEN 5N, SAPEN 7C, SAPEN 7D, TRN 5B, TRN 5C, TRN 5K, Unknown, VETOM 5A, VETOM 5C, VETOM 5G, XOBAV 7C, XOBAV 7D

### VVTS IAP
- AIP không có bản hiển thị (6): ILS X 25L, ILS X 25R, RNP 07L, RNP 07R, RNP 25L, RNP 25R
- Hiển thị không có trong AIP (21): ILS 07R, ILS 25L, ILS 25R, ILS W 07R_N, ILS W 25L_N, ILS W 25R_N, ILS Z 07R, ILS Z 25L, ILS Z 25R, RNP Y 07L_N, RNP Y 07R_N, RNP Y 25L_N, RNP Y 25R_N, VOR 07L, VOR 07RD, VOR 25L, VOR 25R, VOR Z 07L, VOR Z 07R, VOR Z 25L, VOR Z 25R

### VVTX SID
- Hiển thị không có trong AIP (13): Navaids, SID 13 (1), SID 13 (2), SID 31 (1), SID 31 (2), SID NAH 1F, SID NAH 1Q, SID VIN 1A, SID VIN 1B, SID VOR 13 (1), SID VOR 13 (2), SID VOR 31 (1), SID VOR 31 (2)

### VVTX STAR
- Hiển thị không có trong AIP (15): ILS W RWY 31 RE_APCH, Navaids, STAR 31 VUKHU, STAR NAH 1S, STAR NAH 1T, STAR RWY 13 PMS, STAR RWY 13 SC (1), STAR RWY 13 SC (2), STAR RWY 31 PMS, STAR RWY 31 SC (1), STAR RWY 31 SC (2), STAR THX (1), STAR THX (2), STAR VIN 1C, STAR VIN 1D

### VVTX IAP
- AIP không có bản hiển thị (1): ILS W 31
- Hiển thị không có trong AIP (24): CAT AB, CAT CD, IAP VOR Y 13 CAT CD, IAP VOR Z 13 CAT AB, IKOTI, ILS W RWY 31 RE_APCH, ILS X RWY 31 (1), Navaids, R13 VOR CAT AB, R13 VOR CAT CD, R31 ILS Y CAT AB, R31 ILS Y CAT CD, R31 ILS Z (1), R31 ILS Z (2), R31 VOR Y (1), R31 VOR Y (2), R31 VOR Z CAT AB, R31 VOR Z CAT CD, RNP Y RWY 31 RE APCH, TUNPI, TX412, TX851, TX852, VINUM

### VVVD SID
- Hiển thị không có trong AIP (2): SID 03 VOR, SID 21 VOR

### VVVD STAR
- Hiển thị không có trong AIP (4): BACHE 1C, DOCHU 1C, HALAM 1C, STAR 03 21

### VVVD IAP
- Hiển thị không có trong AIP (12): IAP ILS V 03, IAP ILS W 03, IAP ILS X 03, IAP ILS Y 03 ARC, IAP ILS Z 03 BASETURN, IAP RNP Y 03, IAP RNP Y 21, IAP RNP Z 03, IAP RNP Z 21, IAP VOR Y 03 ARC, IAP VOR Z 03 BASETURN, IAP VOR Z 21 BASETURN

### VVVH SID
- AIP không có bản hiển thị (3): CAURO 2E, HABAN 2E, MIBOS 2E
- Hiển thị không có trong AIP (17): IDOTA, IDOTA_RWY17, IDOTA_RWY35, KAMSU, KAMSU_RWY17, KAMSU_RWY35, NAH, NAH_RWY17, NAH_RWY35, SID 17 BIVIM TRANS, SID 17 IDOTA, SID 17 KAMSU, SID 17 NAH, SID 35 BIVIM TRANS, SID CAURO 1E, SID HABAN 1E, SID MIBOS 1E

### VVVH STAR
- Hiển thị không có trong AIP (12): IDO1A, IDO1B, IDOTA 1C, IDOTA 1D, KAM1A, KAM1B, KAMSU 1C, KAMSU 1D, NAH 1C, NAH 1D, NAH1A, NAH1B

### VVVH IAP
- AIP không có bản hiển thị (4): RNP Y 17, RNP Y 35, RNP Z 17, RNP Z 35
- Hiển thị không có trong AIP (10): ILS_17_CAT_CD, ILS_Z,V,U_RWY_17, RNP Y 17 (LNAV), RNP Y 35 (LNAV), RNP Z 17 (LNAV), RNP Z 35 (LNAV), VOR_17_CAT_CD, VOR_35_CAT_CD, VOR_Z,Y_RWY_17, VOR_Z,Y_RWY_35

## 4. Waypoint lệch tọa độ trên 185 m (0,1 NM)

### VVDN (1)

| fix | AIP (lat, lon) | hiển thị (lat, lon) | lệch (m) |
|---|---|---|--:|
| KANGU | 16.354167, 108.664722 | 16.355278, 108.659722 | 548 |

## 5. Fix không có tọa độ AIP

- VVCI: có trong geojson (45): ADMAM, BATOT, BIGEL, CI070, CI071, CI072, CI073, CI107, CI111, CI207, CI222, CI225, CI250, CI251, CI252, CI253, CI307, CI325, CI333, CI407, CI444, CI507, CI555, CI666, DAGSA, DOKLA, DOTUK, DUMIM, FILET, GASSO, HALRO, HODOL, LOCHA, MAREL, NAH, NAKHA, NOB, PHUTA, TOGUB, TOLUP, TOMUL, VANUC, VDO, VIBAO, VIDAD; không có (0): -
- VVCR: có trong geojson (56): ANKIN, BANKE, BIDAM, CHUTU, COTUN, CR021, CR022, CR023, CR025, CR026, CR027, CR201, CR202, CR203, CR204, CR205, CR209, CR211, CR218, CR219, CR220, CR222, CR223, CR293, CR294, CR295, CR300, CR301, CR303, CR400, CR401, CR402, CR403, CR404, CR405, CR406, CR818, CR822, CR823, FURAL, HAPHA, HUNTA, KAMGO, KETNO, KOPOM, LIGUN, LKH, NIHOA, NITOM, PANLU, RABIN, SIMME, SOTEN, TEMMA, THAKA, VEPAM; không có (0): -
- VVCS: có trong geojson (1): CS415; không có (0): -
- VVCT: có trong geojson (46): ANHOA, ATGAS, BAXEL, BIBAN, CANTO, CHUTA, CT400, CT401, CT402, CT403, CT404, CT411, CT413, CT415, CT421, CT422, CT423, CT503, CT600, CT601, CT602, CT603, CT604, CT611, CT621, CT631, CT632, CT633, CT634, CT651, CT800, CT801, CT802, DADEM, DOTHA, ENPAS, ENSEB, GOTLO, LIBSU, MOXEB, NILWA, QL, RG, VEPKI, VINLO, XUTHO; không có (0): -
- VVDN: có trong geojson (10): DN456, HOKIN, KEMSY, KONCO, LAIKA, PHULU, TANNA, TRABE, VIDEN, XAQUA; không có (0): -
- VVPB: có trong geojson (41): BIPHU, DAN, DILAO, HAMIN, HUTRO, KONCO, KUMUN, LATOM, NAKHE, NIVEN, NOCKA, PB090, PB091, PB092, PB093, PB109, PB209, PB309, PB400, PB401, PB402, PB403, PB404, PB405, PB409, PB501, PB502, PB601, PB602, PB701, PB702, PB888, PHADE, PHUVA, SADIN, SDF, TORED, VIDAN, VIDEN, VILOT, XILGA; không có (0): -
- VVPC: có trong geojson (44): DEMIS, DOXIS, KAMGO, KUMUN, NINOV, NOBID, PC400, PC401, PC402, PC403, PC405, PC500, PC511, PC512, PC521, PC522, PC531, PC600, PC700, PC701, PC711, PC712, PC721, PC731, PC732, PC742, PC800, PC801, PC811, PC821, PC822, PC831, PC841, PC851, PC860, PC861, PC862, PC901, PC999, SEGTO, VEXIT, VINIX, XIKRA, XUTKA; không có (0): -
- VVPQ: có trong geojson (0): -; không có (8): MIHER, PQ010, PQ110, PQ500, PQ501, PQ510, PQ728, TIHAN
- VVTS: có trong geojson (12): MALAY, TS542, TS544, TS546, TS548, TS564, TS566, TS568, TS582, TS584, TS852, TS856; không có (5): TS592, TS594, TS596, TS854, TUNBI
- VVVD: có trong geojson (17): BACHE, CATBA, DOCHU, HALAM, NAKHA, SAMSU, VAMAP, VD003, VD032, VD033, VD103, VD203, VD212, VD213, VD214, VD900, VD901; không có (0): -
- VVVH: có trong geojson (36): BAXIK, BIDUM, BUXEN, DAKOD, DOMPU, DOXAT, GUKAL, MONVA, NUBTO, VAMLU, VH101, VH170, VH171, VH202, VH350, VH351, VH616, VH626, VH636, VH646, VH653, VH717, VH727, VH737, VH747, VH801, VH802, VH803, VH804, VH911, VH912, VH913, VH914, VIGAS, XIMSO, XODIS; không có (0): -

## 6. Nghi vấn logic độ cao

### VVCT: 0 mạnh, 2 nhẹ (nhẹ chỉ có trong JSON)

### VVNB: 0 mạnh, 3 nhẹ (nhẹ chỉ có trong JSON)

### VVPB: 0 mạnh, 5 nhẹ (nhẹ chỉ có trong JSON)

### VVPC: 0 mạnh, 1 nhẹ (nhẹ chỉ có trong JSON)

### VVPQ: 4 mạnh, 4 nhẹ (nhẹ chỉ có trong JSON)
- VVPQ/IAP/RNP X 10: MIHER seq 6 `220` → PQ501 seq 8 `900` (đoạn common → common)
- VVPQ/IAP/RNP Y 10: MIHER seq 5 `220` → PQ501 seq 7 `900` (đoạn common → common)
- VVPQ/IAP/RNP Z 10: MIHER seq 4 `220` → PQ501 seq 6 `900` (đoạn common → common)
- VVPQ/IAP/RNP Z 10: MIHER seq 4 `220` → PQ501 seq 6 `900` (đoạn common → common)

### VVTS: 0 mạnh, 3 nhẹ (nhẹ chỉ có trong JSON)

### VVVH: 0 mạnh, 3 nhẹ (nhẹ chỉ có trong JSON)

## 7. Kết luận

- Sân bay có hình học hiển thị thuộc AIRAC cũ (tập tên rời hẳn AIP, 0 khớp sau alias): VVPQ. Phase 5 phải quyết định: dựng lại hình học từ AIP hay giữ hiển thị cũ kèm cảnh báo.
- Sân bay có dưới một nửa PTB AIP khớp được với hiển thị (sau alias): VVCM, VVNB, VVPQ, VVTS (tên cũ hơn AIRAC, ví dụ VVTS 'AC 7A' khác 'AC 1P').
- Sân bay mà geojson không có Point nào đặt tên được (không so được tọa độ): VVCM, VVDL, VVNB, VVPQ.
- Sân bay không có tọa độ waypoint AIP nào: VVCR, VVCT, VVPB, VVPC, VVVD.
- Sân bay mà hơn nửa waypoint AIP không có điểm cùng tên trong geojson: VVCM, VVDL, VVNB, VVPQ.
- Fix chặng không có tọa độ AIP nhưng có điểm trong geojson có thể lấy tọa độ từ geojson ở Phase 5, bắt buộc gắn `can_xac_nhan` (mục 5).
- Điểm lệch trên 185 m (mục 4) cần xem từng điểm: khác AIRAC hoặc nhầm trùng tên.

## Kiểm chứng độc lập

Sinh bởi `_verify_ptb_canonical.py` (độc lập với parser và bộ chuẩn hóa): đọc lại ô bảng thô `*.tables.json`, tự tính lại loại ràng buộc, đơn vị và quy đổi ft/kt.

| ICAO | trang thô | chặng thô | chặng canonical | trang lệch số chặng (chưa giải thích) | chặng có ràng buộc | khớp | lệch | không tìm thấy | holding thô | holding canonical | trang holding lệch |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| VVBM | 35 | 211 | 211 | 0 (0) | 159 | 159 | 0 | 0 | 34 | 17 | 0 |
| VVCA | 13 | 107 | 107 | 0 (0) | 87 | 87 | 0 | 0 | 15 | 11 | 0 |
| VVCI | 26 | 205 | 205 | 0 (0) | 145 | 145 | 0 | 0 | 21 | 10 | 0 |
| VVCM | 4 | 34 | 34 | 0 (0) | 28 | 28 | 0 | 0 | 7 | 7 | 0 |
| VVCR | 24 | 285 | 285 | 6 (0) | 194 | 194 | 0 | 0 | 45 | 26 | 0 |
| VVCS | 14 | 111 | 111 | 0 (0) | 83 | 83 | 0 | 0 | 11 | 7 | 0 |
| VVCT | 23 | 197 | 197 | 0 (0) | 142 | 142 | 0 | 0 | 24 | 17 | 0 |
| VVDB | 4 | 46 | 46 | 0 (0) | 28 | 28 | 0 | 0 | 4 | 3 | 0 |
| VVDH | 18 | 119 | 119 | 0 (0) | 79 | 79 | 0 | 0 | 14 | 11 | 0 |
| VVDL | 12 | 134 | 134 | 0 (0) | 102 | 102 | 0 | 0 | 16 | 13 | 0 |
| VVDN | 22 | 291 | 291 | 0 (0) | 191 | 191 | 0 | 0 | 38 | 17 | 0 |
| VVNB | 71 | 1044 | 1044 | 3 (0) | 548 | 548 | 0 | 0 | 72 | 13 | 0 |
| VVPB | 19 | 124 | 124 | 2 (0) | 104 | 104 | 0 | 0 | 13 | 10 | 0 |
| VVPC | 15 | 136 | 136 | 0 (0) | 89 | 89 | 0 | 0 | 25 | 19 | 0 |
| VVPK | 17 | 148 | 148 | 0 (0) | 103 | 103 | 0 | 0 | 21 | 18 | 0 |
| VVPQ | 23 | 221 | 221 | 2 (0) | 152 | 152 | 0 | 0 | 28 | 12 | 0 |
| VVRG | 13 | 99 | 99 | 0 (0) | 79 | 79 | 0 | 0 | 13 | 12 | 0 |
| VVTH | 10 | 86 | 86 | 0 (0) | 71 | 71 | 0 | 0 | 16 | 12 | 0 |
| VVTS | 53 | 631 | 631 | 10 (0) | 264 | 264 | 0 | 0 | 23 | 9 | 0 |
| VVTX | 12 | 104 | 104 | 0 (0) | 76 | 76 | 0 | 0 | 12 | 9 | 0 |
| VVVD | 11 | 43 | 43 | 0 (0) | 29 | 29 | 0 | 0 | 8 | 8 | 0 |
| VVVH | 29 | 184 | 184 | 2 (0) | 135 | 135 | 0 | 0 | 15 | 14 | 0 |
| **Tổng** | 468 | 4560 | 4560 | (0) | 2888 | 2888 | 0 | 0 | 475 | | 0 |

Ghi chú: 'trang lệch số chặng' so theo từng trang; trang thuộc PTB nhiều trang hoặc trang dùng chung được coi là đã giải thích nếu tổng chặng thô của cả thành phần liên thông bằng tổng chặng canonical.

