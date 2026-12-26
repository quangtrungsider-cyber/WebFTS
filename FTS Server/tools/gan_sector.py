"""Gan tau bay vao phan khu ACC / vung CTR — module dung lai duoc.

VI SAO VIET MOI: logic nay dang nam rai rac trong CAC SCRIPT PHAN TICH MOT LAN
(`scenario/acc_han_sectorization/_01_extract_tracks.py` ham `sector_of`,
`scenario/sector_kpi_hcm_s1_s5/sector_kpi_analyzer.py` ham `point_in_sector`,
cong vai ban sao khac). Moi ban doc mot tep ranh gioi khac nhau, nen hai bao
cao chay tren cung du lieu van co the ra hai ket qua. Tep nay la mot nguon duy
nhat, doc `acc_sectors_unified.geojson` (do `gop_sector_acc.py` sinh).

PHAN KHU LA KHOI KHONG GIAN 3 CHIEU, khong phai da giac phang. Mot phan khu co
the co NHIEU KHOI o cac dai muc bay khac nhau va HINH DANG KHAC NHAU — vi du
Sector 1 Ho Chi Minh co mot khoi <=FL265 va mot khoi FL265-FL460 voi duong bao
khac han. Tau bay thuoc phan khu N neu nam trong BAT KY khoi nao cua N.

HAI BAY DA TRANH SAN:
  - Dung `shapely.prepared.prep` cho moi da giac. Khong prep thi da giac Sector
    1 Ha Noi (28.766 dinh tu KMZ) lam phep kiem cham toi muc khong chay noi
    tren hang trieu mau.
  - Mot diem co the thuoc NHIEU phan khu neu cac khoi chong lan nhau. Ham tra
    ve DANH SACH chu khong phai mot gia tri — ai can mot gia tri thi tu chon,
    nhung phai biet la co chong lan.

Chay thu: .venv/Scripts/python.exe "FTS Server/tools/gan_sector.py"
"""
from __future__ import annotations

import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                    "..", ".."))
TEP_SECTOR = os.path.join(REPO, "FTS Server", "data",
                          "acc_sectors_unified.geojson")


class BoGanSector:
    """Nap mot lan, hoi nhieu lan."""

    def __init__(self, tep: str = TEP_SECTOR):
        from shapely.geometry import shape
        from shapely.prepared import prep

        d = json.load(open(tep, encoding="utf-8"))
        self.metadata = d.get("metadata", {})
        self.khoi = []            # (acc, phan_khu, fl_lo, fl_hi, prepared, ten)
        for f in d["features"]:
            p = f["properties"]
            hinh = shape(f["geometry"])
            self.khoi.append((
                p["acc"], p["phan_khu"], float(p["fl_lo"]), float(p["fl_hi"]),
                prep(hinh), p["khoi"],
            ))
        self.phan_khu = {}
        for acc, pk, *_ in self.khoi:
            self.phan_khu.setdefault(acc, set()).add(pk)

    def tim(self, lat: float, lon: float, alt_ft: float) -> list[tuple[str, str]]:
        """Tra ve danh sach (acc, phan_khu) chua diem nay. Co the rong, co the
        nhieu hon mot neu cac khoi chong lan."""
        from shapely.geometry import Point

        fl = alt_ft / 100.0
        pt = Point(lon, lat)
        ra = []
        for acc, pk, lo, hi, hinh, _ten in self.khoi:
            if not (lo <= fl <= hi):
                continue
            if hinh.contains(pt):
                cap = (acc, pk)
                if cap not in ra:
                    ra.append(cap)
        return ra

    def mot(self, lat: float, lon: float, alt_ft: float) -> tuple[str, str] | None:
        """Tien loi khi chi can mot gia tri: lay khoi DAY NHAT (dai muc bay hep
        nhat) vi do la phan khu cu the hon. Tra None neu khong thuoc khoi nao."""
        from shapely.geometry import Point

        fl = alt_ft / 100.0
        pt = Point(lon, lat)
        tot = None
        for acc, pk, lo, hi, hinh, _ten in self.khoi:
            if not (lo <= fl <= hi):
                continue
            if not hinh.contains(pt):
                continue
            day = hi - lo
            if tot is None or day < tot[0]:
                tot = (day, (acc, pk))
        return tot[1] if tot else None


def _tu_kiem_chung(tep: str = TEP_SECTOR):
    """Kiem bang toa do THAT da biet, khong phai bang gia dinh.

    `tep` la THAM SO chu khong phai hang module: `BoGanSector.__init__` chot
    gia tri mac dinh ngay luc nap module, nen gan de `gan_sector.TEP_SECTOR`
    tu ben ngoai KHONG co tac dung — phep kiem van chay tren tep cu va van bao
    "OK" voi dung so khoi cu. Da dinh dung bay nay khi doi sang bo 21/12/2026.
    """
    bg = BoGanSector(tep)
    print(f"Tep: {tep}")
    print(f"Nap {len(bg.khoi)} khoi khong gian")
    for acc in sorted(bg.phan_khu):
        pk = sorted(bg.phan_khu[acc], key=int)
        print(f"  {acc}: {len(pk)} phan khu ({', '.join(pk)})")

    # Toa do san bay that, lay tu vatm_aerodromes.geojson / AIP
    MAU = [
        ("VVNB Nội Bài", 21.221194, 105.807178, 35000, "VVHN"),
        ("VVDB Điện Biên", 21.385527, 103.004835, 30000, "VVHN"),
        ("VVTS Tân Sơn Nhất", 10.818889, 106.651944, 35000, "VVHM"),
        ("VVPQ Phú Quốc", 10.170000, 103.993056, 30000, "VVHM"),
        ("VVDN Đà Nẵng", 16.043889, 108.199444, 35000, None),
    ]
    print("\nKiem bang toa do san bay that (muc bay cao = vung duong dai):")
    sai = 0
    for ten, la, lo, alt, mong in MAU:
        kq = bg.tim(la, lo, alt)
        accs = {a for a, _ in kq}
        dau = "OK " if (mong is None or mong in accs) else "LECH"
        if mong is not None and mong not in accs:
            sai += 1
        print(f"  {dau} {ten:22s} FL{alt//100:<3d} -> "
              f"{kq if kq else 'khong thuoc phan khu nao'}"
              + (f"  (mong doi {mong})" if mong else ""))

    # Diem ngoai hoan toan — phai rong
    ngoai = bg.tim(35.0, 139.0, 35000)        # Tokyo
    print(f"\n  Diem ngoai VN (Tokyo) -> {ngoai if ngoai else 'rong (dung)'}")
    assert not ngoai, "diem ngoai Viet Nam ma van thuoc phan khu — da giac sai"

    # Do chong lan
    chong = bg.tim(10.818889, 106.651944, 35000)
    if len(chong) > 1:
        print(f"  CHU Y: toa do VVTS FL350 thuoc {len(chong)} phan khu cung luc "
              f"-> co chong lan khoi, phai xu ly khi dem")

    if sai:
        print(f"\nCANH BAO: {sai} moc khong roi vao ACC mong doi — "
              f"can xem lai da giac truoc khi dung de tinh ATWI")
    return sai


#: Bo phan khu tu KMZ CHINH THUC 21/12/2026 (`gop_vungtroi_20261221.py` sinh).
TEP_SECTOR_20261221 = os.path.join(REPO, "FTS Server", "data",
                                   "acc_sectors_unified_20261221.geojson")

if __name__ == "__main__":
    _tep = (TEP_SECTOR_20261221 if "--nguon=20261221" in sys.argv
            or "20261221" in sys.argv else TEP_SECTOR)
    sys.exit(1 if _tu_kiem_chung(_tep) else 0)
