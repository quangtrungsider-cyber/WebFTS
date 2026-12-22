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


def lenh_dung(acid, mau_cuoi, t_dung, cao_ft, fmt_t):
    """MOT lenh dung han (0 kt) cho pha cho.

    Khong bat lap moi 0,5 s trong luc cho: da kiem chung o TSN-2CAP-25LR
    (guide muc 4.2) rang sau lenh 0 kt tau dung yen tuyet doi.
    """
    _t, la, lo, hdg, _spd = mau_cuoi
    return [f"{fmt_t(t_dung)}>MOVE {acid},{la:.7f},{lo:.7f},{cao_ft:.0f},"
            f"{hdg:.1f},0.0"]
