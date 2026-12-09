"""Hinh hoc doan STAR tu IAF toi CADAS -- dung chung cho generator va hieu chuan.

Tau den (tru tau dau tien) xuat hien GIUA STAR, tai diem cach CADAS dung mot
gian cach thoi gian bay. Vi tri do duoc mo ta bang mot so duy nhat: cu ly doc
duong gay khuc STAR tinh tu IAF (s, met). Module nay doi qua lai giua s va toa
do, va chieu mot vi tri bat ky len duong gay khuc.

Mat phang dia phuong (xap xi phang quanh tung doan) du chinh xac cho doan dai
vai chuc NM: sai so cu ly < 0,1 %.
"""
from __future__ import annotations

import math

R_TRAI_DAT_M = 6_371_000.0


def hav_m(a, b) -> float:
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dp, dl = p2 - p1, math.radians(b[1] - a[1])
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R_TRAI_DAT_M * math.asin(math.sqrt(h))


def huong_deg(a, b) -> float:
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dl = math.radians(b[1] - a[1])
    x = math.sin(dl) * math.cos(p2)
    y = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    return math.degrees(math.atan2(x, y)) % 360.0


def doan_toi_CADAS(diem: list[dict]) -> list[dict]:
    """Cac diem STAR tu IAF toi CADAS (ca hai dau)."""
    i = next(k for k, p in enumerate(diem) if p["ten"] == "CADAS")
    return diem[: i + 1]


def cu_ly_tich_luy(doan: list[dict]) -> list[float]:
    s = [0.0]
    for a, b in zip(doan, doan[1:]):
        s.append(s[-1] + hav_m((a["lat"], a["lon"]), (b["lat"], b["lon"])))
    return s


def diem_tai(doan: list[dict], s: float) -> tuple[float, float, int, float]:
    """(lat, lon, chi so doan i [doan[i] -> doan[i+1]], huong doan) tai cu ly s tu IAF."""
    ss = cu_ly_tich_luy(doan)
    s = max(0.0, min(s, ss[-1]))
    for i in range(len(doan) - 1):
        if s <= ss[i + 1] or i == len(doan) - 2:
            a, b = doan[i], doan[i + 1]
            L = ss[i + 1] - ss[i]
            f = 0.0 if L <= 0 else (s - ss[i]) / L
            la = a["lat"] + (b["lat"] - a["lat"]) * f
            lo = a["lon"] + (b["lon"] - a["lon"]) * f
            return la, lo, i, huong_deg((a["lat"], a["lon"]), (b["lat"], b["lon"]))
    raise ValueError("doan STAR rong")


def chieu_len(doan: list[dict], la: float, lo: float) -> tuple[float, float]:
    """(s tu IAF, khoang cach vuong goc toi duong gay khuc [m]) cua diem (la, lo)."""
    ss = cu_ly_tich_luy(doan)
    tot = (float("inf"), 0.0)
    for i, (a, b) in enumerate(zip(doan, doan[1:])):
        kx = math.cos(math.radians((a["lat"] + b["lat"]) / 2)) * 111_320.0
        ax, ay = a["lon"] * kx, a["lat"] * 110_574.0
        bx, by = b["lon"] * kx, b["lat"] * 110_574.0
        px, py = lo * kx, la * 110_574.0
        dx, dy = bx - ax, by - ay
        L2 = dx * dx + dy * dy
        f = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
        d = math.hypot(px - (ax + f * dx), py - (ay + f * dy))
        if d < tot[0]:
            tot = (d, ss[i] + f * (ss[i + 1] - ss[i]))
    return tot[1], tot[0]


VUNG_CAM_TRUOC_DIEM_M = 600.0


def kep_truoc_diem(doan: list[dict], s: float, vung_m: float = VUNG_CAM_TRUOC_DIEM_M) -> tuple[float, str | None]:
    """Khong cho diem xuat hien nam trong `vung_m` met NGAY TRUOC mot diem STAR trung gian.

    Da do (2026-12-05, AIQ638 / PAPRA 2K truoc VIDAN): tao tau trong vai tram met
    truoc mot diem re, FMS cua BlueSky co luc chuyen ngay sang diem ke tiep, co
    luc khong -- tuy pha cua chu ky kiem tra waypoint, tuc la tuy GIO tao tau.
    Thoi gian toi CADAS nhay 11-17 s giua hai truong hop, nen hieu chuan khong
    hoi tu. Trong vung do, lui diem xuat hien ve mep vung (truoc diem re
    `vung_m` met); phan giay du them duoc bu bang gio xuat hien.
    Tra ve (s da kep, ten diem gay kep hoac None).
    """
    ss = cu_ly_tich_luy(doan)
    for i in range(1, len(doan) - 1):
        if ss[i] - vung_m < s < ss[i]:
            return ss[i] - vung_m, doan[i]["ten"]
    return s, None


def noi_suy(ho_so: list[list[float]], s: float, cot: int) -> float:
    """Noi suy cot `cot` cua ho so [[s, ...], ...] (s tang dan) tai s."""
    if s <= ho_so[0][0]:
        return ho_so[0][cot]
    for a, b in zip(ho_so, ho_so[1:]):
        if a[0] <= s <= b[0]:
            f = 0.0 if b[0] == a[0] else (s - a[0]) / (b[0] - a[0])
            return a[cot] + (b[cot] - a[cot]) * f
    return ho_so[-1][cot]


def s_tai_thoi_diem(ho_so: list[list[float]], t: float) -> float:
    """Cu ly s ma tau dat toi o thoi diem t (cot 1 = thoi gian tuong doi, tang dan)."""
    if t <= ho_so[0][1]:
        return ho_so[0][0]
    for a, b in zip(ho_so, ho_so[1:]):
        if a[1] <= t <= b[1]:
            f = 0.0 if b[1] == a[1] else (t - a[1]) / (b[1] - a[1])
            return a[0] + (b[0] - a[0]) * f
    return ho_so[-1][0]
