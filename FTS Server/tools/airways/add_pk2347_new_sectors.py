"""
Them polygon du thao cho Phan khu 2, 3, 4, 6, 7 ACC Ho Chi Minh vao du lieu
"Quan ly Phan khu" cua WebFTS, KHONG xoa/sua cac phan khu hien hanh.

VI SAO CAN: du thao tach PK1/PK5 ve lai CA BAY phan khu, khong chi PK1 va
PK5. Khi tren ban do chi co PK1/PK5 ban moi con PK2/3/4/6/7 van la ban hien
hanh thi hai the he phan khu de len nhau -- nguoi dung bao "PK5A/5B chong
lan len cac phan khu khac" chinh la hien tuong do, khong phai loi hinh hoc.

Nguon: "Phu luc 8 - Du thao so do phan chia vung troi moi" tr.68-74 (ho so
gui kem CV bao cao HDTV, du an 112.Tach PK1-PK5), doi chieu "Phu luc 3 -
Phuong an to chuc vung troi ACC Ho Chi Minh" tr.99-101.

CHUA DUNG DUOC 2 VUNG TROI, de lai co y:
  - Vung troi 2.1: D01-E01-D23-D24-DN4-P01-P02-P03-P04-ESDOB-RUNOP-D15-...
  - Vung troi 6.1: P02-P01-P05-ESDOB-P04-P03-P02
Ca hai can P02, P03, P04. Ba diem nay KHONG co toa do o bat ky dau: khong
trong kho ma nguon, khong trong ca 8 tep Phu luc (443 trang -- da quet, khong
trang nao chua dong thoi mot ten P0x va mot toa do do-phut-giay). Chung chi
duoc GOI TEN. Bang `Toa_do_tach_PK1_PK5_ACC_HCM.docx` chi liet ke cac diem
can cho PK1/PK5 nen co P01, P05-P12 ma thieu P02-P04. KHONG suy dien ra.

Ghi vao:
  - WebATM/static/data/vatm_kmz/vatm_acc_fir_sectors.geojson  (them feature)
  - WebATM/static/data/vatm_kmz/airspace_index.json           (them muc chon)

Chay lai duoc nhieu lan: feature cung id bi THAY THE tai dung cho.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
GEOJSON_PATH = ROOT / "WebATM/static/data/vatm_kmz/vatm_acc_fir_sectors.geojson"
INDEX_PATH = ROOT / "WebATM/static/data/vatm_kmz/airspace_index.json"

# Toa do thap phan (lat, lon).
#   [AIP]  = vietnam_acc_sector_boundaries.geojson / vietnam_ats_route_points.csv
#            (AIP ENR 2.1 / ENR 3.3), da doi chieu 2-3 nguon trong kho
#   [DOCX] = bang toa do WGS-84 "Toa_do_tach_PK1_PK5_ACC_HCM.docx"
#   [FIR]  = danh sach toa do bien FIR HCM, BC 3354 Phu luc I tr.1
PTS = {
    "D15": (11.262500, 105.910278),      # [AIP]
    "D25": (8.241389, 106.772778),       # [AIP]
    "D26": (8.571667, 105.889722),       # [AIP]
    "D27": (8.843333, 104.559167),       # [AIP]
    "D28": (10.718611, 105.094722),      # [AIP]
    "DN2": (7.000000, 104.843056),       # [AIP] nam dung tren doan bien FIR vi tuyen 7 do B
    "VIGEN": (7.995556, 105.369444),     # [AIP]
    "TULTU": (9.683056, 106.897778),     # [AIP]
    "RUNOP": (11.088056, 106.638333),    # [AIP]
    "RG": (9.959444, 105.133056),        # [AIP] dai NDB Rach Gia ("RG" trong Phu luc 8)
    "D08": (9.564722, 112.368889),       # [AIP]
    "OSIXA": (9.522222, 109.843889),     # [AIP] ENR 3.3  093120N 1095038E
    "UDOSI": (9.546944, 111.181389),     # [AIP] ENR 3.3  093249N 1111053E
    "RUTIT": (10.454167, 107.757500),    # [AIP] ENR 3.3  102715N 1074527E
    "ESDOB": (10.888611, 106.963889),    # [AIP] ENR 3.3  105319N 1065750E (W1)
    "NIXIV": (9.393333, 106.633889),     # [AIP] ENR 3.3  092336N 1063802E (L643, W9)
    "VEPKI": (9.105833, 106.373611),     # [AIP] ENR 3.3  090621N 1062225E (W23)
    "DN4": (12.509722, 108.648611),      # [AIP]
    "P01": (12.101944, 108.406667),      # [DOCX]
    "P05": (10.590833, 107.447222),      # [DOCX]
    "P06": (9.575833, 108.995000),       # [DOCX]
    "P07": (10.634444, 110.017778),      # [DOCX]
    "P08": (11.062778, 109.148056),      # [DOCX]
    "P09": (11.543889, 109.219722),      # [DOCX]
    "P11": (9.555000, 109.333889),       # [DOCX]
    "P12": (11.942222, 108.641389),      # [DOCX]
    # Goc bien FIR HCM, noi thang giua cac toa do liet ke o [FIR] -- chinh xac,
    # khong phai xap xi.
    "FIR_7N_108E": (7.000000, 108.000000),
    "FIR_7N_103E": (7.000000, 103.000000),
    "FIR_9N_102E": (9.000000, 102.666667),    # 09d00'B - 102d40'D
    "FIR_1022N": (10.366667, 103.733333),     # 10d22'B - 103d44'D
}

BIEN_GIOI = (
    "Doan nay trong du thao bam theo duong bien gioi Viet Nam-Campuchia "
    "(khong phai duong thang); o day ve THANG giua 2 diem da biet vi nguon "
    "khong cung cap toa do chi tiet duong bien."
)

SECTORS = [
    {
        "id": "PK2NEW_22", "pk": "2", "ten": "SECTOR 2.2",
        "points": ["DN4", "P12", "P01"],
        "vert_lo": 0, "vert_lo_uom": "GND", "vert_hi": 305,
        "ghi_chu": "Tru khu vuc trach nhiem APP cum san bay Lien Khuong - Buon Ma Thuot.",
    },
    {
        "id": "PK3NEW_31", "pk": "3", "ten": "SECTOR 3.1",
        "points": ["D28", "RG", "D27", "D26", "VIGEN", "DN2",
                   "FIR_7N_103E", "FIR_9N_102E", "FIR_1022N"],
        "vert_lo": 0, "vert_lo_uom": "GND", "vert_hi": 460,
        "caveat": (
            "Doan DN2 -> ranh gioi FIR HCM/Singapore -> ranh gioi FIR HCM/Phnom "
            "Penh -> D28. Phan bien FIR la cac doan THANG noi toa do liet ke "
            "trong BC 3354 Phu luc I tr.1 (7d00'B-103d00'D, 9d00'B-102d40'D, "
            "10d22'B-103d44'D) nen chinh xac; rieng doan cuoi tu 10d22'B-"
            "103d44'D ve D28 bam bien gioi Viet Nam-Campuchia, ve THANG. "
            "Tru vung trach nhiem APP Can Tho - Rach Gia (moi) va APP Phu Quoc (moi)."
        ),
    },
    {
        # KHONG them NIXIV/VEPKI vao doan TULTU-D26 (nguoi dung chot
        # 29/12/2026). [PL8] ta cung duong ranh gioi nay theo hai cach: 3.2
        # ghi "TULTU - D26", 4.2 ghi "TULTU - NIXIV - VEPKI - D26". Hai diem
        # do lech 0,065 NM (~120 m) va 0,036 NM ve phia tay doan thang trong
        # he kinh-vi do, tao dai chong 7 km2 giua 3.2 va 4.2. Giu nguyen theo
        # van ban; dai do la co y, _verify_pk_new_toan_bo.py co ghi nhan.
        "id": "PK3NEW_32", "pk": "3", "ten": "SECTOR 3.2",
        "points": ["D28", "D15", "RUNOP", "ESDOB", "P05", "TULTU", "D26", "D27", "RG"],
        "vert_lo": 305, "vert_lo_uom": "FL", "vert_hi": 460,
        "caveat": "Doan D28-D15 bam bien gioi Viet Nam-Campuchia. " + BIEN_GIOI,
    },
    {
        "id": "PK4NEW_41", "pk": "4", "ten": "SECTOR 4.1",
        "points": ["DN2", "VIGEN", "D26", "D25", "P06", "P11", "OSIXA", "UDOSI",
                   "D08", "FIR_7N_108E"],
        "vert_lo": 0, "vert_lo_uom": "GND", "vert_hi": 460,
        "caveat": (
            "Doan D08 -> ranh gioi FIR HCM/Singapore -> DN2 di qua goc "
            "7d00'B-108d00'D ([FIR]); ca D08 lan DN2 deu nam tren duong bien do "
            "nen hinh hoc chinh xac, khong phai xap xi."
        ),
    },
    {
        "id": "PK4NEW_42", "pk": "4", "ten": "SECTOR 4.2",
        "points": ["P05", "TULTU", "NIXIV", "VEPKI", "D26", "D25", "P06", "RUTIT"],
        "vert_lo": 305, "vert_lo_uom": "FL", "vert_hi": 460,
    },
    {
        "id": "PK6NEW_62", "pk": "6", "ten": "SECTOR 6.2",
        "points": ["P01", "P12", "P09", "P08", "P05"],
        "vert_lo": 0, "vert_lo_uom": "GND", "vert_hi": 305,
        "ghi_chu": "Tru vung trach nhiem APP cum san bay Long Thanh - Tan Son Nhat - Bien Hoa (moi).",
    },
    {
        "id": "PK6NEW_63", "pk": "6", "ten": "SECTOR 6.3",
        "points": ["P08", "P07", "P11", "P06", "RUTIT", "P05"],
        "vert_lo": 0, "vert_lo_uom": "GND", "vert_hi": 305,
    },
    {
        "id": "PK7NEW_7", "pk": "7", "ten": "SECTOR 7",
        "points": ["D15", "RUNOP", "ESDOB", "P05", "RUTIT", "P06", "D25", "D26",
                   "D27", "RG", "D28"],
        "vert_lo": 0, "vert_lo_uom": "GND", "vert_hi": 305,
        "caveat": "Doan D28-D15 bam bien gioi Viet Nam-Campuchia. " + BIEN_GIOI,
    },
]

# Muc chon trong cay "Quan ly Phan khu". Ten mang chu "New" + "(du thao)" de
# tren ban do khong lan voi phan khu hien hanh (nguoi dung chot 29/12/2026).
MUC_CHON = {
    "Phân khu 2 New (dự thảo)": ["PK2NEW_22"],
    "Phân khu 3 New (dự thảo)": ["PK3NEW_31", "PK3NEW_32"],
    "Phân khu 4 New (dự thảo)": ["PK4NEW_41", "PK4NEW_42"],
    "Phân khu 6 New (dự thảo)": ["PK6NEW_62", "PK6NEW_63"],
    "Phân khu 7 New (dự thảo)": ["PK7NEW_7"],
}


def ring(names):
    """[lon, lat] theo dung thu tu GeoJSON, tu dong khep vong."""
    coords = [[PTS[n][1], PTS[n][0]] for n in names]
    if coords[0] != coords[-1]:
        coords.append(coords[0])
    return coords


def main():
    geo = json.loads(GEOJSON_PATH.read_text(encoding="utf-8"))
    our_ids = {s["id"] for s in SECTORS}
    replaced = sum(1 for f in geo["features"] if f["properties"]["id"] in our_ids)

    new_features = []
    for sec in SECTORS:
        ten_day_du = f"{sec['ten']} (PK{sec['pk']} New - du thao)"
        props = {
            "id": sec["id"],
            "name": ten_day_du,
            "category": "ACC_FIR_SECTOR",
            "top_folder": "VÙNG TRỜI ĐƯỜNG DÀI (ACC)",
            "folder_path": (
                "DỰ THẢO TỔ CHỨC LẠI VÙNG TRỜI ACC HCM (2024)/ACC HO CHI MINH/"
                + ten_day_du
            ),
            "airport_icao": "",
            "procedure_type": "",
            "navigation_type": "",
            "runway": "",
            "geometry_type": "Polygon",
            "description": (
                f"Ident_Txt HO CHI MINH ACC (DU THAO) Name_Txt {ten_day_du} "
                f"DistVertUpper_Val {sec['vert_hi']} DistVertUpper_UOM FL "
                f"DistVertLower_Val {sec['vert_lo']} DistVertLower_UOM {sec['vert_lo_uom']} "
                f"Diem_noi {' - '.join(sec['points'])}"
            ),
            "source": (
                "Phu luc 8 - Du thao so do phan chia vung troi moi, tr.68-74 "
                "(ho so gui kem CV bao cao HDTV); doi chieu Phu luc 3 tr.99-101. "
                "Toa do diem: AIP ENR 2.1/3.3 va bang toa do WGS-84 "
                "Toa_do_tach_PK1_PK5_ACC_HCM.docx"
            ),
            "status": "DỰ THẢO - CHƯA PHÊ DUYỆT / Decision-support / Non-operational",
        }
        if "caveat" in sec:
            props["geometry_caveat"] = sec["caveat"]
        if "ghi_chu" in sec:
            props["ghi_chu"] = sec["ghi_chu"]
        new_features.append({
            "type": "Feature",
            "properties": props,
            "geometry": {"type": "Polygon", "coordinates": [ring(sec["points"])]},
        })

    by_id = {f["properties"]["id"]: f for f in new_features}
    out = [by_id.pop(f["properties"]["id"], f) for f in geo["features"]]
    out.extend(by_id[s["id"]] for s in SECTORS if s["id"] in by_id)
    geo["features"] = out
    GEOJSON_PATH.write_text(json.dumps(geo, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Ghi {len(new_features)} polygon vao {GEOJSON_PATH} "
          f"({replaced} thay the, {len(new_features) - replaced} them moi)")

    idx = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
    idx["ACC"]["ACC Hồ Chí Minh"].update(MUC_CHON)
    INDEX_PATH.write_text(json.dumps(idx, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Ghi {len(MUC_CHON)} muc chon vao {INDEX_PATH}")
    print("CHUA dung: vung troi 2.1 va 6.1 (thieu toa do P02, P03, P04)")


if __name__ == "__main__":
    main()
