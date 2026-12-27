"""Sinh PHA LAN (chuoi lenh `MOVE`) tu mot tuyen tren do thi mat dat.

Theo dung muc 4.2 cua HUONG_DAN_TAO_KICH_BAN.md — moi quy tac o day la mot loi
DA XAY RA THAT trong du an:

  * Phat theo NHIP THOI GIAN deu, khong theo khoang cach deu. Phat moi 9 m nghe
    hop ly, nhung luc tau giam toc ve 0 thi 9 m do mat ~29 s; trong khoang trong
    ay engine cho tau BAY TU DO — da do 350-1138 kt, lech 5,5 km.
  * Lenh CUOI chuoi phai dat 0 kt. Lenh ap chot dat 5 kt roi 3,5 s sau moi co
    lenh ke -> tau vot 674 m.
  * Dung lan cham bat thuong. Trai 130 m ra suot 240 s lam toc do lenh tut con
    1,7 kt; engine khong giu noi tau — da do tau dao dong qua lai 294 m moi giay.
  * `MOVE` VO HIEU HOA plugin tranh va cham mat dat (`surfacetaxi.py` co y khong
    can thiep vao tau dang dieu khien bang MOVE). Neu ca hai tau deu dung MOVE
    thi KHONG AI NHUONG AI — phai tu giai xung dot trong khau lap lich.
  * Thoi diem chuyen sang MOVE phai khop vi tri that, neu khong lenh dau tien
    KEO TAU DI (da do 11.669 m trong 1 giay).

THAM SO TOC DO — khong co tri so cong bo cho VVDN/VVNB/VVTS
-----------------------------------------------------------
VVLT co `routing_network.json` ghi `gioi_han_kt` cho tung nut (10 kt tai ben,
15 kt tai nut giao, 20 kt tren duong lan chinh). Ba san kia KHONG co du lieu
tuong duong, nen cac tri duoi day la GIA DINH (`can_xac_nhan`), lay theo chinh
bo tri so cua VVLT de it nhat nhat quan trong du an. Gia toc ngang gioi han
0,1 g cung lay tu VVLT: hai cung bo cua CO THAT trong ho so thiet ke VVLT
(End-Around 15 kt/60,4 m va RET 45 kt/536,6 m) deu cho 0,1006-0,1019 g — hai
cung doc lap nhau cho cung mot tri nen do la hang so thiet ke, khong phai tri
bia. Viec AP no sang san khac van la dien giai.
"""
from __future__ import annotations

import math

# --- tri so GIA DINH, ghi vao plan.json de nguoi doc thay ngay -----------------
TOC_DO_BEN_KT = 10.0          # trong san do
TOC_DO_LAN_KT = 15.0          # tren duong lan
GIA_TOC_MPS2 = 0.8            # tang/giam toc khi lan
GIA_TOC_NGANG_G = 0.10        # gioi han vao cua
NHIP_MOVE_S = 2.0             # muc 4.2: phat deu 2 s/lenh
KT_MS = 0.514444
BAN_KINH_BEN_M = 60.0         # trong ban kinh nay quanh ben thi dung toc do ben


def _goc(a, b) -> float:
    """Phuong vi (do) tu a toi b, toa do MET phang (x = dong, y = bac)."""
    return math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360.0


def _lech_goc(p, q) -> float:
    return abs((p - q + 180.0) % 360.0 - 180.0)


def toc_do_dinh(duong_m: list[tuple[float, float]], i: int,
                v_lan: float, v_ben: float, a_ngang: float) -> float:
    """Toc do cho phep tai dinh i (m/s): gioi han theo cua re va theo vi tri."""
    v = v_lan
    if i == 0 or i == len(duong_m) - 1:
        return 0.0
    # Gan hai dau tuyen (ben do) thi cham lai
    if (math.dist(duong_m[i], duong_m[0]) < BAN_KINH_BEN_M
            or math.dist(duong_m[i], duong_m[-1]) < BAN_KINH_BEN_M):
        v = min(v, v_ben)
    # Vao cua: v <= sqrt(a_ngang * R), R suy tu goc re va do dai hai canh ke
    a, b, c = duong_m[i - 1], duong_m[i], duong_m[i + 1]
    lech = _lech_goc(_goc(a, b), _goc(b, c))
    if lech > 5.0:
        l = min(math.dist(a, b), math.dist(b, c))
        # Ban kinh cung noi tiep goc re voi hai canh dai l
        r = max(5.0, l / max(math.tan(math.radians(lech / 2)), 1e-3))
        v = min(v, math.sqrt(a_ngang * r))
    return v


def ho_so_toc_do(duong_m: list[tuple[float, float]], v_lan: float, v_ben: float,
                 a_doc: float, a_ngang: float) -> list[float]:
    """Toc do muc tieu tai tung dinh (m/s), da rang buoc gia toc doc hai chieu."""
    n = len(duong_m)
    v = [toc_do_dinh(duong_m, i, v_lan, v_ben, a_ngang) for i in range(n)]
    for i in range(1, n):                       # tang toc toi da
        d = math.dist(duong_m[i - 1], duong_m[i])
        v[i] = min(v[i], math.sqrt(v[i - 1] ** 2 + 2 * a_doc * d))
    for i in range(n - 2, -1, -1):              # giam toc toi da
        d = math.dist(duong_m[i], duong_m[i + 1])
        v[i] = min(v[i], math.sqrt(v[i + 1] ** 2 + 2 * a_doc * d))
    return v


def mau_theo_nhip(duong_m, v_dinh, nhip_s: float) -> list[tuple[float, float, float, float, float]]:
    """Tich phan tuyen -> mau deu theo THOI GIAN.

    Tra [(t, x, y, hdg_deg, v_ms)]; mau cuoi luon o dinh cuoi voi v = 0.
    """
    ra = [(0.0, duong_m[0][0], duong_m[0][1], _goc(duong_m[0], duong_m[1]), 0.0)]
    t = 0.0
    i = 0                       # dang o doan i -> i+1
    s = 0.0                     # da di duoc bao nhieu met tren doan do
    while i < len(duong_m) - 1:
        t_moc = t + nhip_s
        while t < t_moc - 1e-9 and i < len(duong_m) - 1:
            a, b = duong_m[i], duong_m[i + 1]
            L = math.dist(a, b)
            va, vb = v_dinh[i], v_dinh[i + 1]
            # Toc do tai vi tri s tren doan (noi suy theo dong hoc deu gia toc)
            vs = math.sqrt(max(0.0, va ** 2 + (vb ** 2 - va ** 2) * (s / L))) if L > 0 else vb
            vs = max(vs, 0.3)                   # tranh chia 0 khi dung yen
            con = L - s
            dt = min(t_moc - t, con / vs)
            t += dt
            s += vs * dt
            if s >= L - 1e-6:
                i += 1
                s = 0.0
        if i >= len(duong_m) - 1:
            break
        a, b = duong_m[i], duong_m[i + 1]
        L = math.dist(a, b)
        f = min(1.0, s / L) if L > 0 else 1.0
        x = a[0] + (b[0] - a[0]) * f
        y = a[1] + (b[1] - a[1]) * f
        va, vb = v_dinh[i], v_dinh[i + 1]
        vs = math.sqrt(max(0.0, va ** 2 + (vb ** 2 - va ** 2) * f)) if L > 0 else vb
        ra.append((t, x, y, _goc(a, b), vs))
    # Muc 4.2: lenh CUOI phai dat 0 kt, neu khong tau vot qua dinh cuoi
    cuoi = duong_m[-1]
    ra.append((t + nhip_s, cuoi[0], cuoi[1],
               _goc(duong_m[-2], cuoi), 0.0))
    return ra


def chuoi_move(acid: str, mau, do_thi, t0: float, alt_ft: float,
               fmt_t) -> list[str]:
    """Mau -> chuoi dong lenh `.scn`. `do_thi` de doi toa do met -> do."""
    ra = []
    for t, x, y, hdg, v in mau:
        lat, lon = do_thi.sang_do(x, y)
        ra.append(f"{fmt_t(t0 + t)}>MOVE {acid},{lat:.7f},{lon:.7f},"
                  f"{alt_ft:.0f},{hdg:.1f},{v / KT_MS:.1f}")
    return ra


def thoi_gian_lan(mau) -> float:
    return mau[-1][0] if mau else 0.0


# --- pha CHAY XA cua chuyen den ---------------------------------------------
NHIP_CHAY_XA_S = 0.5          # 139 kt = 71 m/s -> 36 m moi mau; nhip 2 s cho 142 m
GIA_TOC_PHANH_MPS2 = 1.5      # khuon da kiem chung TSN-2CAP: 1,5 kt moi 0,5 s


def mau_chay_xa(p0, hdg_deg: float, v0_ms: float, v_cuoi_ms: float,
                nhip_s: float = NHIP_CHAY_XA_S,
                a_phanh: float = GIA_TOC_PHANH_MPS2):
    """Chay xa THANG tren tim duong CHC tu `p0` theo `hdg_deg`, giam toc deu.

    Tra [(t, x, y, hdg, v)] voi mau DAU TIEN dung tai `p0` va DUNG toc do `v0_ms`
    — do la dieu kien de chuyen sang MOVE khong keo tau (muc 4.2). Khuon lay tu
    kich ban da kiem chung TSN-2CAP-25LR: `DELRTE` roi `MOVE` bat dau o dung toc
    do that (138,4 kt khi lenh ghi 140) va giam 1,5 kt moi 0,5 s.
    """
    ra = []
    t, v = 0.0, v0_ms
    x, y = p0
    ux = math.sin(math.radians(hdg_deg))
    uy = math.cos(math.radians(hdg_deg))
    while True:
        ra.append((t, x, y, hdg_deg, v))
        if v <= v_cuoi_ms + 1e-6:
            break
        v_moi = max(v_cuoi_ms, v - a_phanh * nhip_s)
        ds = (v + v_moi) / 2.0 * nhip_s
        x += ux * ds
        y += uy * ds
        v = v_moi
        t += nhip_s
    return ra


def noi_chay_xa_va_lan(mau_xa, mau_lan_):
    """Noi hai chuoi mau: `mau_lan_` duoc doi moc thoi gian tiep sau `mau_xa`.

    Bo mau dau cua chuoi lan (trung voi mau cuoi cua chay xa ve thoi gian).
    """
    if not mau_xa:
        return mau_lan_
    t_nen = mau_xa[-1][0]
    return mau_xa + [(t + t_nen, x, y, h, v) for t, x, y, h, v in mau_lan_[1:]]


# DA THU VA BO: chen DUNG CHO de giai xung dot mat dat cua chuyen DEN.
#
# Do duoc tren VVDN (141 den + 141 di, toan ngay 21/12), so moc vi pham phan cach:
#     khong giai gi                              140
#     tach luong den/di sang duong lan khac       117
#     tach luong + chen dung CHINH GIUA tuyen   1.424
#     tach luong + giu DUNG TAI LOI RA          4.916
#
# Chen dung lam TE HON vi tau dung lai chinh no tro thanh vat can co dinh tren
# mang duong lan dung chung, va loi lan truyen sang moi tau sau. Giu tai loi ra
# con te hon vi loi ra nam tren tuyen cua MOI chuyen den.
#
# Nguyen nhan cau truc: ca 141 chuyen den dung MOT nut loi ra, ca 141 chuyen di
# hoi tu ve MOT nut cho, tren mang duong lan VO HUONG dung chung. Moi cach noi
# tiep hoa phan ung (reactive) deu tao nut that tai dung hai diem do.
#
# Cach dung la DINH TUYEN THEO DAT CHO: khoa nut/canh theo cua so thoi gian va
# lap ke hoach ca tuyen truoc, de viec dung cho duoc TINH TRUOC chu khong chen
# sau. Ngoai ra can du lieu ma ho so so do mat dat cua VVDN/VVNB/VVTS khong co:
# vi tri loi ra nhanh (VVLT co `Dist_from_THR_m`, ba san nay khong) va nhieu vi
# tri cho truoc duong CHC.

def ghi_chiem(chiem: dict, acid: str, mau, t0: float) -> None:
    for t, x, y, _h, _v in mau:
        chiem.setdefault(int(round(t0 + t)), []).append((acid, x, y))


def soat_phan_cach(tau: dict, dai_m: dict, bien_m: float = 20.0) -> list[dict]:
    """Cap tau cung o mat dat qua gan nhau. `tau[acid] = [(t_abs, x, y)]`.

    Yeu cau = nua tong chieu dai hai tau + bien (muc 4.2). `MOVE` vo hieu hoa
    plugin tranh va cham nen day la phep soat DUY NHAT bat duoc loi nay.
    """
    luoi: dict[int, dict[str, tuple[float, float]]] = {}
    for acid, mau in tau.items():
        for t, x, y in mau:
            ti = int(round(t))
            luoi.setdefault(ti, {}).setdefault(acid, (x, y))
    vi_pham = []
    gan_nhat = None
    n_cap = 0
    for ti in sorted(luoi):
        ds = sorted(luoi[ti].items())
        for i in range(len(ds)):
            for j in range(i + 1, len(ds)):
                a, pa = ds[i]
                b, pb = ds[j]
                n_cap += 1
                yeu_cau = (dai_m.get(a, 40.0) + dai_m.get(b, 40.0)) / 2.0 + bien_m
                d = math.dist(pa, pb)
                if gan_nhat is None or d < gan_nhat[0]:
                    gan_nhat = (d, ti, a, b, yeu_cau)
                if d < yeu_cau:
                    vi_pham.append({"t_s": ti, "a": a, "b": b,
                                    "cu_ly_m": round(d, 1),
                                    "yeu_cau_m": round(yeu_cau, 1)})
    return {"vi_pham": vi_pham, "so_cap_da_soat": n_cap,
            "gan_nhat": ({"cu_ly_m": round(gan_nhat[0], 1), "t_s": gan_nhat[1],
                          "a": gan_nhat[2], "b": gan_nhat[3],
                          "yeu_cau_m": round(gan_nhat[4], 1)}
                         if gan_nhat else None)}
