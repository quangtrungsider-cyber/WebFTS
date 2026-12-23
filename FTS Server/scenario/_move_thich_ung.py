"""Phat lenh MOVE THICH UNG cho pha lan mat dat.

Thay cho cach bat nhip DEU 0,5 s: chay quy dao chuan o nhip day roi CHI GIU
lai mau khi can — doi huong, doi toc do, hoac qua han thoi gian. Doan thang tu
dong thua thot, cung re tu dong day, khong phai phan loai doan bang tay.

So lieu do duoc tren tuyen lan that cua VVLT (STAND_3 -> N_B1_23L, 4.012 m,
bang _thu_nhip_move_vvlt.py, 2026-12-22) -- lech so voi TIM duong lan:

  nhip DEU 0,5 s : 1.277 lenh, lech  3,93 m
  nhip DEU 1,0 s :   637 lenh, lech  8,05 m
  nhip DEU 2,0 s :   316 lenh, lech 16,60 m   <- ra khoi mat duong (rong 23 m)
  nhip DEU 3,0 s :   204 lenh, lech 27,20 m
  nhip DEU 5,0 s :   122 lenh, lech 46,80 m

  THICH UNG g3/t2/v2 : 322 lenh, lech 3,98 m  <- CHON: giam 75% so lenh ma
  THICH UNG g3/t4/v2 : 163 lenh, lech 5,28 m     lech van bang ban day 0,5 s
  THICH UNG g3/t6/v2 : 112 lenh, lech 7,83 m

Tham so mac dinh lay theo hang CHON (lech <= 5 m, an toan trong long duong
lan rong 23 m ke ca tau than rong). Dung noi long them neu chua do lai.
"""
from __future__ import annotations

# Tham so da kiem chung (xem bang tren)
GOC_TOI_DA_DO = 3.0     # doi huong bao nhieu do thi phai phat lenh moi
T_TOI_DA_S = 2.0        # tran thoi gian tren doan thang
D_SPD_TOI_DA_KT = 2.0   # doi toc do bao nhieu kt thi phai phat lenh moi


def rut_gon(mau_day, goc_toi_da=GOC_TOI_DA_DO, t_toi_da=T_TOI_DA_S,
            d_spd_kt=D_SPD_TOI_DA_KT):
    """[(t, lat, lon, hdg, spd), ...] day -> chuoi rut gon cung dinh dang.

    Luon giu mau DAU va mau CUOI. Nguong goc dat truc tiep do lech day cung:
    voi cung ban kinh R, lech ~ R*(1 - cos(theta/2)) voi theta la goc giua hai
    mau lien tiep; R = 20-35 m tren duong lan chinh nen theta = 3 do cho lech
    duoi 1 cm ve mat hinh hoc -- phan lech con lai la do engine noi suy.
    """
    if len(mau_day) <= 2:
        return list(mau_day)
    giu = [mau_day[0]]
    hdg_ref, spd_ref, t_ref = mau_day[0][3], mau_day[0][4], mau_day[0][0]
    for x in mau_day[1:-1]:
        d_hdg = abs((x[3] - hdg_ref + 180.0) % 360.0 - 180.0)
        if (d_hdg >= goc_toi_da or abs(x[4] - spd_ref) >= d_spd_kt
                or x[0] - t_ref >= t_toi_da):
            giu.append(x)
            hdg_ref, spd_ref, t_ref = x[3], x[4], x[0]
    giu.append(mau_day[-1])
    return giu


def lenh_move(acid, mau, t0, cao_ft, fmt_t):
    """Chuoi dong lenh MOVE tu chuoi mau da rut gon, doi gio sang tuyet doi."""
    return [f"{fmt_t(t0 + t)}>MOVE {acid},{la:.7f},{lo:.7f},{cao_ft:.0f},"
            f"{hdg:.1f},{spd:.1f}"
            for t, la, lo, hdg, spd in mau]


# --------------------------------------------------------------------------
# Bien the cho kich ban NHIEU TAU (VVLT 48 chuyen). KHONG sua `rut_gon` o tren:
# kich ban VVLT-2CAP dang dung ham do va da nghiem thu 11/11 muc.
#
# Khac biet: nhip TRAN khong con la mot hang so ma phu thuoc PHA chuyen dong
#   * doan THANG DEU (|d hdg/dt| nho, |d v/dt| nho) : tran 5,0 s, san 2,0 s
#   * cung BO CUA hoac pha TANG/GIAM TOC            : tran 1,0 s, san 1,0 s
# San = khoang cach toi thieu giua hai lenh; tran = khoang cach toi da (het
# tran thi buoc phai phat du tau khong doi gi).
#
# Do duoc tren tuyen lan VVLT (STAND_3 -> N_B1_23L, 4.012 m) bang
# _thu_nhip_move_vvlt.py: xem bang trong docstring dau file cho nhip DEU.
NGUONG_TOC_GOC_DO_S = 0.5    # do/s -- tren muc nay coi la dang bo cua
# Bac thu hai: DINH GAP (goc re 90 do tren MOT dinh, khong co cung bo). O nhip
# 1,0 s / 15 kt, hai lenh cach nhau 7,7 m nen engine bay TU DO qua dinh roi bi
# lenh sau keo lai; do goc re tu vet (cua so 8 m) ra 128,9 do trong khi hinh hoc
# NUT chi 90,8 do (N_B_B10) va 90,0 do (N_B_B1). Nhip 0,5 s dua khoang cach hai
# lenh xuong 3,9 m — nho hon cua so do — nen vet bam dung duong duoc lenh.
NGUONG_DINH_GAP_DO_S = 8.0   # do/s
SAN_DINH_GAP_S = 0.5
NGUONG_GIA_TOC_KT_S = 0.08   # kt/s -- tren muc nay coi la dang tang/giam toc
SAN_DONG_S = 1.0             # san + tran o pha dong (cua, tang/giam toc)
TRAN_DONG_S = 1.0
SAN_TINH_S = 2.0             # san o doan thang deu
TRAN_TINH_S = 5.0            # tran o doan thang deu
# Tran CU LY giua hai lenh — AP DAO len ca hai tran thoi gian tren. Pha chay xa
# tren duong CHC co doan GIU DEU 145 kt (integrate_path chi phanh khi can), neu
# chi xet tran thoi gian thi 5,0 s thanh 373 m bay TU DO giua hai lenh. Tran
# 60 m dua pha do ve dung nhip 1,0 s ma de nguyen 5,0 s cho doan lan 20 kt
# (5,0 s x 10,3 m/s = 51 m < 60 m).
D_TRAN_M = 60.0


def _co_dong(mau_day):
    """(dong, dinh_gap) tai tung mau — tinh tu chuoi mau DAY.

    `dong`     : dang bo cua hoac tang/giam toc  -> nhip 1,0 s
    `dinh_gap` : doi huong rat nhanh tren mot dinh -> nhip 0,5 s
    """
    n = len(mau_day)
    co = [False] * n
    gap = [False] * n
    for i in range(n):
        j0, j1 = max(0, i - 1), min(n - 1, i + 1)
        dt = mau_day[j1][0] - mau_day[j0][0]
        if dt <= 1e-9:
            continue
        dh = abs((mau_day[j1][3] - mau_day[j0][3] + 180.0) % 360.0 - 180.0)
        dv = abs(mau_day[j1][4] - mau_day[j0][4])
        co[i] = (dh / dt >= NGUONG_TOC_GOC_DO_S
                 or dv / dt >= NGUONG_GIA_TOC_KT_S)
        gap[i] = dh / dt >= NGUONG_DINH_GAP_DO_S
    # noi rong vung dinh gap ra hai ben 2 mau de bao ca doan vao/ra dinh
    rong = list(gap)
    for i in range(n):
        if gap[i]:
            for j in range(max(0, i - 2), min(n, i + 3)):
                rong[j] = True
    return co, rong


def rut_gon_pha(mau_day, goc_toi_da=GOC_TOI_DA_DO, d_spd_kt=D_SPD_TOI_DA_KT):
    """Nhu `rut_gon` nhung nhip phu thuoc PHA chuyen dong (xem ghi chu tren).

    Luon giu mau DAU va mau CUOI. Tra ve cung dinh dang
    [(t, lat, lon, hdg, spd), ...].
    """
    import math
    if len(mau_day) <= 2:
        return list(mau_day)
    co, gap = _co_dong(mau_day)
    giu = [mau_day[0]]
    hdg_ref, spd_ref, t_ref = mau_day[0][3], mau_day[0][4], mau_day[0][0]
    la_ref, lo_ref = mau_day[0][1], mau_day[0][2]
    dong_trong_cua_so = co[0]
    gap_trong_cua_so = gap[0]
    for i, x in enumerate(mau_day[1:-1], start=1):
        dong_trong_cua_so = dong_trong_cua_so or co[i]
        gap_trong_cua_so = gap_trong_cua_so or gap[i]
        if gap_trong_cua_so:
            san = tran = SAN_DINH_GAP_S
        else:
            san = SAN_DONG_S if dong_trong_cua_so else SAN_TINH_S
            tran = TRAN_DONG_S if dong_trong_cua_so else TRAN_TINH_S
        dt = x[0] - t_ref
        d_hdg = abs((x[3] - hdg_ref + 180.0) % 360.0 - 180.0)
        doi_nhieu = d_hdg >= goc_toi_da or abs(x[4] - spd_ref) >= d_spd_kt
        dm = math.hypot((x[1] - la_ref) * 111132.0,
                        (x[2] - lo_ref) * 111320.0
                        * math.cos(math.radians(la_ref)))
        if (dt >= tran - 1e-9 or dm >= D_TRAN_M
                or (doi_nhieu and dt >= san - 1e-9)):
            giu.append(x)
            hdg_ref, spd_ref, t_ref = x[3], x[4], x[0]
            la_ref, lo_ref = x[1], x[2]
            dong_trong_cua_so = co[i]
            gap_trong_cua_so = gap[i]
    giu.append(mau_day[-1])
    return giu


def lenh_move_cao(acid, mau, t0, cao_fn, fmt_t):
    """Nhu `lenh_move` nhung cao do lay theo TUNG DIEM qua `cao_fn(lat, lon)`.

    Dung cho kich ban bam cao do mat dat that thay vi ghim mot tri duy nhat.
    """
    return [f"{fmt_t(t0 + t)}>MOVE {acid},{la:.7f},{lo:.7f},"
            f"{cao_fn(la, lo):.0f},{hdg:.1f},{spd:.1f}"
            for t, la, lo, hdg, spd in mau]


def lenh_dung_cao(acid, mau_cuoi, t_dung, cao_fn, fmt_t):
    """MOT lenh dung han (0 kt), cao do theo diem dung."""
    _t, la, lo, hdg, _spd = mau_cuoi
    return [f"{fmt_t(t_dung)}>MOVE {acid},{la:.7f},{lo:.7f},"
            f"{cao_fn(la, lo):.0f},{hdg:.1f},0.0"]


def lenh_dung(acid, mau_cuoi, t_dung, cao_ft, fmt_t):
    """MOT lenh dung han (0 kt) cho pha cho.

    Khong bat lap moi 0,5 s trong luc cho: da kiem chung o TSN-2CAP-25LR
    (guide muc 4.2) rang sau lenh 0 kt tau dung yen tuyet doi.
    """
    _t, la, lo, hdg, _spd = mau_cuoi
    return [f"{fmt_t(t_dung)}>MOVE {acid},{la:.7f},{lo:.7f},{cao_ft:.0f},"
            f"{hdg:.1f},0.0"]
