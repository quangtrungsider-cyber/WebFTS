"""Mo rong `atwi_positions.json` du 21 san bay + 2 ACC duong dai.

TRUOC: 30 vi tri thuoc dung 6 san bay (VVPQ VVDN VVCR VVTS VVNB VVDB) — khong
co muc nao cho ACC, nen MAU SO cua ATWI cho ACC khong ton tai va khong ra duoc
ATWI% du tu so tinh duoc.

QUY DINH NGUOI DUNG (giu nguyen van, day la nguon cua moi con so duoi):
  - 24/12/2026: "Tai cua KSVKL chi tinh cho 01 nguoi trong toan bo CTR, dieu
    hanh tau bay tu khi tau bay vao CTR den khi tau bay ha canh." (13 san le)
  - 24/12/2026: "Tai cac phan khu tiep can Cat Bi - Van Don, Cam Ranh, Phu
    Quoc: tai cua KSVKL tinh cho 01 nguoi dieu hanh tu khi tau bay vao CTR den
    khi tau bay chuyen giao cho TWR tai 8NM cach them duong CHC."
  - 24/12/2026: "o cac dai KSKL nho thi cong viec cua EC va PLC nhu nhau."
  - 26/12/2026: "ACC moi phan khu co EC va PLC."
  - 26/12/2026: "VVVT, VVGL la san bay quan su khong can danh gia."
  - 26/12/2026: "VVCT, VVTH la san bay le nhu VVCM."

BO MA TAC VU theo dung TIEN LE VVDB (san duy nhat co nguon nguoi dung xac
nhan), khong tu dat ra bo moi:
  EC  = 10 ma  (giam sat + huan lenh + xu ly xung dot + boi canh)
  PLC = EC + HANDOFF_COORD + CROSS_SECTOR_COORD = 12 ma
  TWR = RUNWAY_SEQUENCE · GCU = AIRPORT_SURFACE_FEEDBACK

San le mot nguoi lam ca TWR lan APP nen duoc bo PLC + RUNWAY_SEQUENCE = 13 ma.
KHONG gan AIRPORT_SURFACE_FEEDBACK cho san le: pham vi nguoi dung neu la "tu
khi vao CTR den khi ha canh", khong gom di chuyen mat dat.

ACC khong co RUNWAY_SEQUENCE lan AIRPORT_SURFACE_FEEDBACK (hai viec cua dai san
bay), con lai giu nguyen khuon EC/PLC cua VVDB.

GIU NGUYEN 30 vi tri cu, chi THEM. Khong sua, khong xoa — 6 san do da co so
lieu da chay, sua se lam lech moi so sanh truoc/sau.

Chay: .venv/Scripts/python.exe "FTS Server/tools/mo_rong_atwi_positions.py"
"""
from __future__ import annotations

import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                    "..", ".."))
TEP = os.path.join(REPO, "FTS Server", "data", "atwi_positions.json")
SECTORS = os.path.join(REPO, "FTS Server", "data", "acc_sectors_unified.geojson")
MOC = "2026-12-26T00:00:00Z"
NGUON = "user_2026_12_26"

EC = ["SURV_SCAN", "TRAFFIC_COUNT_MONITOR", "CONFLICT_CHECK", "STCA_RESPONSE",
      "VECTOR_OR_DIRECT", "ALTITUDE_CHANGE", "SPEED_CONTROL",
      "WEATHER_DEVIATION", "MILITARY_COORD", "SYSTEM_DEGRADED"]
PLC = EC + ["HANDOFF_COORD", "CROSS_SECTOR_COORD"]
SAN_LE = PLC + ["RUNWAY_SEQUENCE"]
ACC_EC = [c for c in EC]
ACC_PLC = [c for c in PLC]

# 13 san le can bo sung (VVDB da co san tu 24/12; VVCM khong co trong du lieu
# thang 11 nen khong dua vao). VVCT va VVTH vao nhom nay theo quyet dinh 26/12.
SAN_LE_ICAO = {
    "VVVH": "Vinh", "VVTX": "Thọ Xuân", "VVDH": "Đồng Hới", "VVPB": "Phú Bài",
    "VVCA": "Chu Lai", "VVPC": "Phù Cát", "VVPK": "Pleiku", "VVDL": "Liên Khương",
    "VVBM": "Buôn Ma Thuột", "VVRG": "Rạch Giá", "VVCS": "Côn Sơn",
    "VVCT": "Cần Thơ", "VVTH": "Tuy Hoà",
}
# Phan khu tiep can Cat Bi - Van Don: MOT phan khu phu trach CA HAI san bay.
PHAN_KHU_CATBI_VANDON = {"VVCI": "Cát Bi", "VVVD": "Vân Đồn"}

ACC = {
    "VVHN": ("ACC Hà Nội", "FIR Hà Nội"),
    "VVHM": ("ACC Hồ Chí Minh", "FIR Hồ Chí Minh"),
}


def vi_tri(pid, icao, ten, ten_en, mo_ta, codes, **extra):
    d = {
        "id": pid, "icao": icao, "name": ten, "nameEn": ten_en,
        "description": mo_ta, "taskCodes": codes, "atcoCount": 1,
        "source": NGUON, "createdAt": MOC, "updatedAt": MOC,
    }
    d.update(extra)
    return d


def main():
    ps = json.load(open(TEP, encoding="utf-8"))
    da_co = {p["id"] for p in ps}
    cu = len(ps)
    them = []

    # ---- 13 san le: 01 nguoi toan CTR ----
    for icao, ten in sorted(SAN_LE_ICAO.items()):
        them.append(vi_tri(
            f"pos-{icao.lower()}-ctr", icao,
            f"KSVKL điều hành CTR {ten}",
            f"{ten} CTR controller (single position)",
            f"Một kiểm soát viên phụ trách toàn bộ CTR {ten}, điều hành tàu bay "
            f"từ khi vào CTR đến khi hạ cánh — theo quy định người dùng xác "
            f"nhận 24/12/2026 cho các sân bay lẻ (VVCT và VVTH được xếp vào "
            f"nhóm này ngày 26/12/2026). Một người làm cả phần TWR lẫn APP nên "
            f"mang bộ mã tác vụ PLC cộng thêm RUNWAY_SEQUENCE. Không gán "
            f"AIRPORT_SURFACE_FEEDBACK vì phạm vi quy định dừng ở lúc hạ cánh, "
            f"không gồm di chuyển mặt đất.",
            list(SAN_LE), nhom="san_le"))

    # ---- Phan khu tiep can Cat Bi - Van Don ----
    for icao, ten in sorted(PHAN_KHU_CATBI_VANDON.items()):
        them.append(vi_tri(
            f"pos-{icao.lower()}-app-phankhu", icao,
            f"KSVKL phân khu tiếp cận Cát Bi – Vân Đồn ({ten})",
            f"Cat Bi - Van Don APP sub-unit ({ten})",
            f"Một kiểm soát viên điều hành từ khi tàu bay vào CTR {ten} đến khi "
            f"chuyển giao cho TWR tại 8 NM cách thềm đường CHC — theo quy định "
            f"người dùng xác nhận 24/12/2026. Cát Bi và Vân Đồn thuộc CÙNG MỘT "
            f"phân khu tiếp cận; tách thành hai mục theo sân bay để quy được "
            f"tải về từng CTR, khi tổng hợp phải cộng lại thành một phân khu.",
            list(PLC), nhom="phan_khu_tiep_can",
            phanKhuChung="CATBI_VANDON"))

    # ---- ACC: moi phan khu mot cap EC + PLC ----
    sec = json.load(open(SECTORS, encoding="utf-8"))
    pk = {}
    for f in sec["features"]:
        p = f["properties"]
        pk.setdefault(p["acc"], set()).add(p["phan_khu"])
    for acc, (ten_acc, fir) in ACC.items():
        for n in sorted(pk.get(acc, ()), key=int):
            for vai, codes, nhan in (("ec", ACC_EC, "EC"),
                                     ("plc", ACC_PLC, "PLC")):
                them.append(vi_tri(
                    f"pos-{acc.lower()}-pk{n}-{vai}", acc,
                    f"{ten_acc} — Phân khu {n} ({nhan})",
                    f"{ten_acc} Sector {n} ({nhan})",
                    f"Kiểm soát viên {nhan} của Phân khu {n}, {ten_acc} "
                    f"({fir}). Người dùng xác nhận 26/12/2026: mỗi phân khu ACC "
                    f"có EC và PLC — tức 2 kiểm soát viên/phân khu. Ranh giới "
                    f"phân khu lấy từ `acc_sectors_unified.geojson`. Không mang "
                    f"RUNWAY_SEQUENCE và AIRPORT_SURFACE_FEEDBACK vì đó là việc "
                    f"của đài sân bay, không phải kiểm soát đường dài.",
                    list(codes), nhom="acc", phanKhu=str(n)))

    trung = [t["id"] for t in them if t["id"] in da_co]
    if trung:
        raise SystemExit(f"LOI: trung id voi vi tri da co: {trung}")

    ps.extend(them)
    json.dump(ps, open(TEP, "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)

    # ---- Tu kiem chung ----
    import collections
    c = collections.Counter(p["icao"] for p in ps)
    nguoi = collections.Counter()
    for p in ps:
        nguoi[p["icao"]] += int(p.get("atcoCount", 1))
    print(f"Vi tri: {cu} -> {len(ps)} (them {len(them)})")
    print(f"So co so co cau hinh: {len(c)}")
    for k in sorted(c):
        print(f"  {k}: {c[k]} vi tri, {nguoi[k]} KSVKL")
    assert nguoi["VVHN"] == 8, f"ACC HN phai 8 KSVKL (4 phan khu x EC+PLC), dang {nguoi['VVHN']}"
    assert nguoi["VVHM"] == 14, f"ACC HCM phai 14 KSVKL (7 phan khu x EC+PLC), dang {nguoi['VVHM']}"
    assert "VVVT" not in c and "VVGL" not in c, "VVVT/VVGL la san quan su, khong duoc co cau hinh"
    san_bay = {k for k in c if k not in ACC}
    print(f"  -> {len(san_bay)} san bay + {len(ACC)} ACC")
    print("  -> ACC HN 8 KSVKL, ACC HCM 14 KSVKL, khong co VVVT/VVGL")


if __name__ == "__main__":
    main()
