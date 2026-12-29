"""Gop phan khu ACC Ha Noi + Ho Chi Minh thanh MOT tep dung duoc cho ATWI.

VI SAO PHAI GOP: hai ACC nam o hai nguon khac nhau, va MOI NGUON THIEU MOT
NUA cua cai kia.

  - `vietnam_acc_sector_boundaries.geojson` (AIP ENR 2.1 — nguon chuan, co tan
    so va dai muc bay): ACC Ho Chi Minh co 13 DA GIAC day du, nhung ACC Ha Noi
    chi co 4 DUONG BIEN (LineString "southern/northern boundary") — KHONG khep
    kin nen khong point-in-polygon duoc.
  - `vatm_kmz/vatm_acc_fir_sectors.geojson` (KMZ Google Earth 2026-04-20): co
    du da giac ca hai ACC, nhung tu gan nhan "Decision-support /
    Non-operational".

Nguoi dung chot 26/12/2026: **ACC Ha Noi lay da giac tu KMZ**.

BAN DAU chi Ha Noi lay KMZ con Ho Chi Minh giu nguon AIP. Phep tu kiem chung
cua `gan_sector.py` BAT DUOC LOI va buoc phai doi: toa do THAT cua Phu Quoc
(10,17 N / 103,99 E) khong roi vao BAT KY da giac HCM nao cua AIP — cach da
giac gan nhat 1,06 do ~ 64 NM. Do la thung that, dung nhu nguon AIP tu canh bao
("Simplified polygon created from ENR 2.1 named points"): da giac chi dung tu
cac diem CO TEN doc duong bay nen vung tay nam khong duoc phu. Neu de nguyen,
ACC Ho Chi Minh se bao THIEU toan bo tai tu Phu Quoc, Rach Gia, Ca Mau ma
khong ai biet.

Nen hinh hoc LAY TU KMZ CHO CA HAI ACC. Tan so van lay tu AIP vi KMZ khong co.

CANH BAO GIU NGUYEN TRONG DU LIEU RA, khong duoc xoa: da giac KMZ tu gan nhan
"Decision-support / Non-operational" — khong phai du lieu khai thac.

MOT PHAN KHU CO THE CO NHIEU KHOI: vi du Sector 1 Ho Chi Minh co hai da giac
hinh dang KHAC NHAU — mot cho <=FL265, mot cho FL265-FL460. Day khong phai
trung lap ma la hai khoi khong gian that cua cung mot phan khu. Tau bay thuoc
phan khu N neu nam trong BAT KY khoi nao cua N. Giu het, khong gop hinh hoc.

CAP NHAT 26/12/2026 — DA CO NGUON KMZ CHINH THUC 21/12/2026.
    Nguoi dung cung cap bo KMZ moi. Doi chieu lai thi hinh hoc phan khu ACC
    trong ban 21/12 TRUNG TUNG BYTE voi ban thang 4 (so sanh bang dau van tay
    SHA-256 cua mang toa do: ca 4 da giac Ha Noi va 17 khoi Ho Chi Minh deu
    khop). Khac biet duy nhat: ban 21/12 BO 7 phan khu du thao
    `PK1NEW_*`/`PK5NEW_*` ma ban thang 4 co.
    -> Ket luan: cau hoi "ACC Ha Noi co da giac khep kin tu nguon chinh thuc
       khong" da duoc TRA LOI LA CO, va da giac do dung bang ban dang dung.

    Chay voi nguon moi: `--nguon 20261221` (uy quyen cho
    `gop_vungtroi_20261221.py`, ghi ra `acc_sectors_unified_20261221.geojson`
    de so sanh truoc/sau duoc). Mac dinh van la `t4` de khong doi ket qua cu.

Chay: .venv/Scripts/python.exe "FTS Server/tools/gop_sector_acc.py"
      .venv/Scripts/python.exe "FTS Server/tools/gop_sector_acc.py" --nguon 20261221
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                    "..", ".."))
NGUON_HCM = os.path.join(REPO, "WebATM", "static", "data",
                         "vietnam_acc_sector_boundaries.geojson")
NGUON_HN = os.path.join(REPO, "WebATM", "static", "data", "vatm_kmz",
                        "vatm_acc_fir_sectors.geojson")
RA = os.path.join(REPO, "FTS Server", "data", "acc_sectors_unified.geojson")

# Da giac 4 phan khu ACC Ha Noi trong KMZ. VATM_000591 bi BO: no cung ten
# "SECTOR 4" nhung chi 37 dinh, la manh vo cua lan xuat KMZ (VATM_000609 "NULL"
# cung dung 37 dinh — dau hieu cung mot manh vo bi nhan doi).
HN_IDS = {
    "VATM_000587": 1,
    "VATM_000588": 2,
    "VATM_000589": 3,
    "VATM_000590": 4,
}
HN_BO = {"VATM_000591"}
HN_FL_LO, HN_FL_HI = 0, 460          # DistVertLower_Val / DistVertUpper_Val


def dai_muc_bay(ten: str) -> tuple[int, int]:
    """Doc dai muc bay tu TEN phan khu. Ba dang gap trong AIP ENR 2.1:
    `<=FL265` -> (0, 265) · `FL265-FL460` -> (265, 460) · `<=FL460` -> (0, 460)
    """
    m = re.search(r"FL(\d+)\s*-\s*FL(\d+)", ten)
    if m:
        return int(m.group(1)), int(m.group(2))
    m = re.search(r"<=\s*FL(\d+)", ten)
    if m:
        return 0, int(m.group(1))
    raise ValueError(f"khong doc duoc dai muc bay tu ten: {ten!r}")


def so_phan_khu(ten: str) -> str:
    """`HCM ACC Sector 3.2 FL255-FL460` -> `3`. Giu phan khu cha, vi 3.1/3.2 la
    hai KHOI cua cung phan khu 3 (cung tan so 120.900/133.850 MHz)."""
    m = re.search(r"Sector\s+(\d+)", ten)
    if not m:
        raise ValueError(f"khong doc duoc so phan khu tu ten: {ten!r}")
    return m.group(1)


def dem_dinh(c) -> int:
    if not c:
        return 0
    if isinstance(c[0][0], (int, float)):
        return len(c)
    return sum(dem_dinh(x) for x in c)


def tu_description(mo_ta: str) -> tuple[str, str, int, int]:
    """Doc (ACC, so_phan_khu, fl_lo, fl_hi) tu truong `description` cua KMZ."""
    acc = re.search(r"Ident_Txt\s+(HA NOI ACC|HO CHI MINH ACC)", mo_ta or "")
    pk = re.search(r"Name_Txt\s+SECTOR\s+(\d+)", mo_ta or "")
    hi = re.search(r"DistVertUpper_Val\s+(\d+)", mo_ta or "")
    lo = re.search(r"DistVertLower_Val\s+(\d+)", mo_ta or "")
    if not acc or not pk:
        raise ValueError("khong doc duoc ACC/phan khu tu description")
    return (acc.group(1), pk.group(1),
            int(lo.group(1)) if lo else 0,
            int(hi.group(1)) if hi else 460)


def main(argv=None):
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--nguon", choices=("t4", "20261221"), default="t4",
                    help="bo KMZ nguon: 't4' = 2026-04-20 (mac dinh, giu ket qua "
                         "cu), '20261221' = bo chinh thuc 21/12/2026")
    a = ap.parse_args(argv)
    if a.nguon == "20261221":
        # MOT ban cai dat duy nhat: uy quyen cho tep chuyen trach thay vi chep
        # lai vong lap o day. Chep lai la dung cai bay ma chinh tep nay duoc
        # viet ra de tranh (xem docstring cua `gan_sector.py`).
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from gop_vungtroi_20261221 import main as main_moi
        return main_moi([])

    ra = []

    # ---- Tan so lay tu AIP ENR 2.1, tra theo so phan khu ----
    tan_so = {}
    hcm_aip = json.load(open(NGUON_HCM, encoding="utf-8"))
    for f in hcm_aip["features"]:
        pr = f["properties"]
        m = re.search(r"(HN|HCM) ACC Sector\s+(\d+)", pr.get("name", ""))
        if m and pr.get("frequency"):
            acc = "VVHN" if m.group(1) == "HN" else "VVHM"
            tan_so.setdefault((acc, m.group(2)), pr["frequency"])

    # ---- Hinh hoc: LAY TU KMZ CHO CA HAI ACC ----
    # Ban dau chi Ha Noi lay tu KMZ con Ho Chi Minh lay tu AIP. Phep tu kiem
    # chung cua `gan_sector.py` BAT DUOC LOI: toa do that cua Phu Quoc
    # (10,17 N / 103,99 E) KHONG roi vao bat ky da giac HCM nao cua AIP — cach
    # da giac gan nhat 1,06 do ~ 64 NM. Do la thung THAT, dung nhu nguon AIP tu
    # canh bao ("Simplified polygon created from ENR 2.1 named points"): da giac
    # chi dung tu cac diem CO TEN doc duong bay nen vung tay nam khong duoc phu.
    # Da kiem KMZ: Phu Quoc -> PK3, Rach Gia -> PK3, Con Son -> PK4/PK7,
    # Can Tho -> PK3/PK7, va dung dan loai Noi Bai. KMZ phu du, nen dung KMZ cho
    # ca hai ACC. Tan so van lay tu AIP vi KMZ khong co.
    kmz = json.load(open(NGUON_HN, encoding="utf-8"))
    ten_acc = {"HA NOI ACC": ("VVHN", "ACC Hà Nội"),
               "HO CHI MINH ACC": ("VVHM", "ACC Hồ Chí Minh")}
    bo_manh_vo = 0
    bo_du_thao = 0
    for f in kmz["features"]:
        pr = f["properties"]
        fid = str(pr.get("id") or "")
        if fid in HN_BO:
            bo_manh_vo += 1
            continue
        # LOAI DA GIAC DU THAO TACH PK1/PK5 (nguoi dung chot 29/12/2026).
        # Chung la DU THAO CHUA PHE DUYET nhung lai mang Ident_Txt "HO CHI
        # MINH ACC (DU THAO)" nen tu_description() van doc ra phan_khu 1 va 5,
        # khien chung bi gop chung vao vung trach nhiem cua phan khu dang khai
        # thac. Sau khi hieu chinh toa do theo BC 3354 (bien bac len vi tuyen
        # 14d42'12"B) thi hop cac khoi Phan khu 5 phinh them 1 580 km2 so voi
        # da giac KMZ hien hanh -- tai ATWI se bi tinh tren vung trach nhiem
        # khong co that. Danh gia PK1/PK5 New dung bo polygon rieng trong
        # vatm_acc_fir_sectors.geojson, khong di qua tep nay.
        if fid.startswith(("PK1NEW_", "PK2NEW_", "PK3NEW_", "PK4NEW_",
                           "PK5NEW_", "PK6NEW_", "PK7NEW_")):
            bo_du_thao += 1
            continue
        if f["geometry"]["type"] != "Polygon":
            continue
        try:
            ident, pk, lo, hi = tu_description(pr.get("description", ""))
        except ValueError:
            continue                       # "NULL", "CTL DA NANG", ban du thao
        acc, ten = ten_acc[ident]
        ra.append({
            "type": "Feature",
            "geometry": f["geometry"],
            "properties": {
                "acc": acc,
                "acc_ten": ten,
                "phan_khu": pk,
                "khoi": f"{acc} Sector {pk} FL{lo}-FL{hi} ({fid})",
                "fl_lo": lo,
                "fl_hi": hi,
                "tan_so": tan_so.get((acc, pk)),
                "nguon": f"KMZ VATM 2026-04-20 ({fid})",
                "canh_bao": ("KMZ tự gắn nhãn 'Decision-support / "
                             "Non-operational' — không phải dữ liệu khai thác. "
                             "Người dùng chốt dùng nguồn này 26/12/2026. Chọn "
                             "KMZ cho CẢ HAI ACC vì đa giác AIP ENR 2.1 thủng "
                             "vùng tây nam (Phú Quốc cách đa giác gần nhất "
                             "64 NM)."),
                "so_dinh": dem_dinh(f["geometry"]["coordinates"]),
            },
        })

    bo_linestring = sum(1 for f in hcm_aip["features"]
                        if f["geometry"]["type"] != "Polygon")

    out = {
        "type": "FeatureCollection",
        "metadata": {
            "mo_ta": "Phân khu ACC Hà Nội + Hồ Chí Minh, gộp cho tính ATWI",
            "sinh_boi": "FTS Server/tools/gop_sector_acc.py",
            "nguon_hinh_hoc": "KMZ VATM 2026-04-20 — CẢ HAI ACC",
            "nguon_tan_so": "AIP ENR 2.1",
            "can_xac_nhan": True,
            "ly_do_can_xac_nhan": (
                "Đa giác lấy từ KMZ Google Earth, tự gắn nhãn "
                "'Decision-support / Non-operational' — không phải dữ liệu "
                "khai thác. Người dùng chốt dùng nguồn này 26/12/2026 cho ACC "
                "Hà Nội; sau đó phải mở rộng sang ACC Hồ Chí Minh vì đa giác "
                "AIP ENR 2.1 thủng vùng tây nam (Phú Quốc cách đa giác gần "
                "nhất 64 NM)."
            ),
        },
        "features": ra,
    }
    os.makedirs(os.path.dirname(RA), exist_ok=True)
    json.dump(out, open(RA, "w", encoding="utf-8"), ensure_ascii=False)

    # ---- Tu kiem chung ----
    import collections
    pk = collections.defaultdict(set)
    khoi = collections.Counter()
    for f in ra:
        p = f["properties"]
        pk[p["acc"]].add(p["phan_khu"])
        khoi[p["acc"]] += 1
    print(f"Da ghi {RA}")
    print(f"Hinh hoc: KMZ cho CA HAI ACC | bo {bo_manh_vo} manh vo | "
          f"bo {bo_du_thao} da giac du thao PK*NEW_ | ")
    print(f"         "
          f"nguon AIP chi dung de lay tan so ({bo_linestring} LineString "
          f"cua ACC Ha Noi trong AIP khong khep kin, khong dung duoc)")
    for acc in sorted(pk):
        print(f"  {acc}: {len(pk[acc])} phan khu ({', '.join(sorted(pk[acc], key=int))}) "
              f"| {khoi[acc]} khoi khong gian")
    assert len(pk["VVHN"]) == 4, f"ACC HN phai co 4 phan khu, dang co {len(pk['VVHN'])}"
    assert len(pk["VVHM"]) == 7, f"ACC HCM phai co 7 phan khu, dang co {len(pk['VVHM'])}"
    print("  -> dung 4 phan khu HN va 7 phan khu HCM")
    return 0


if __name__ == "__main__":
    sys.exit(main())
