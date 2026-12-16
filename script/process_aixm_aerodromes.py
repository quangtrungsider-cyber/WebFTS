import xml.etree.ElementTree as ET
import json
import math
import os

OUT_DIR = 'WebATM/static/data/vatm_kmz'
OVERLAY_PATH = os.path.join(OUT_DIR, 'aerodromes_overlay.json')


def apply_overlay(aerodrome_features, runway_features, index_data):
    """Merge cac san bay KHONG co trong AIXM tu aerodromes_overlay.json.

    Can thiet vi script nay ghi de toan bo ba file dau ra tu AIXM. San bay chi
    nam o lop SUP (VVLT, VVGB) se bien mat sau moi lan chay neu khong merge lai
    -- truoc day phai chen tay va da tung mat du lieu vi the.

    Toa do nguong duong CHC trong overlay la toa do that, nen o day ve thang
    tu nguong, khong dung phep suy ra tho (lech tim 200 m, huong = so hieu x 10)
    ap dung cho du lieu AIXM o tren.
    """
    if not os.path.exists(OVERLAY_PATH):
        print(f"[WARN] Khong thay {OVERLAY_PATH}; bo qua cac san bay ngoai AIXM.")
        return

    with open(OVERLAY_PATH, encoding='utf-8') as f:
        overlay = json.load(f)

    for apt in overlay.get('aerodromes', []):
        icao = apt['icao']
        if icao in index_data:
            print(f"[WARN] {icao} da co trong AIXM; overlay se ghi de.")
            aerodrome_features[:] = [x for x in aerodrome_features
                                     if x['properties'].get('icao') != icao]
            runway_features[:] = [x for x in runway_features
                                  if x['properties'].get('airport') != icao]

        aerodrome_features.append({
            "type": "Feature",
            "id": apt['id'],
            "properties": {
                "id": apt['id'],
                "name": apt.get('ten_hien_thi', icao),
                "icao": icao,
                "type": "aerodrome",
                **apt.get('properties', {}),
            },
            "geometry": {"type": "Point", "coordinates": apt['arp']},
        })

        index_data[icao] = {'id': apt['id'], 'name': apt['name'], 'runways': {}}
        for rwy in apt.get('runways', []):
            index_data[icao]['runways'][rwy['designator']] = rwy['id']
            a, b = rwy['thu_tu_ve']
            runway_features.append({
                "type": "Feature",
                "properties": {
                    "id": rwy['id'],
                    "name": f"RWY {rwy['designator']} ({icao})",
                    "airport": icao,
                    "type": "runway",
                    "nguon": rwy.get('nguon', ''),
                    "chieu_dai_m": rwy.get('chieu_dai_m'),
                },
                "geometry": {
                    "type": "LineString",
                    "coordinates": [rwy['nguong'][a], rwy['nguong'][b]],
                },
            })

        n = len(apt.get('runways', []))
        print(f"[overlay] Da them {icao} (ngoai AIXM): ARP + {n} duong CHC.")


def calculate_destination(lat, lon, distance_m, bearing_deg):
    R = 6378137.0 # Earth radius in meters
    lat1 = math.radians(lat)
    lon1 = math.radians(lon)
    bearing = math.radians(bearing_deg)
    
    lat2 = math.asin(math.sin(lat1) * math.cos(distance_m / R) +
                     math.cos(lat1) * math.sin(distance_m / R) * math.cos(bearing))
    lon2 = lon1 + math.atan2(math.sin(bearing) * math.sin(distance_m / R) * math.cos(lat1),
                             math.cos(distance_m / R) - math.sin(lat1) * math.sin(lat2))
    return math.degrees(lat2), math.degrees(lon2)

def process_data():
    aerodrome_xml = "vietnam_ats_routes_pack/EXPORT-Aerodrome_AIXM5.1_Data_Snapshot-Wed_Aug_20_07_04_54_GMT_00_00_2025/EXPORT_Export_AIXM5.1_Data_Snapshot_WEF2025-08-20_EXP2025-08-20_CRC_40B5D3D4.xml"
    runway_xml = "vietnam_ats_routes_pack/EXPORT-Runway_AIXM5.1_Data_Snapshot-Wed_Aug_20_07_05_54_GMT_00_00_2025/EXPORT_Export_AIXM5.1_Data_Snapshot_WEF2025-08-20_EXP2025-08-20_CRC_BD8FFFC9.xml"
    
    namespace = {
        'aixm': 'http://www.aixm.aero/schema/5.1',
        'gml': 'http://www.opengis.net/gml/3.2',
        'message': 'http://www.aixm.aero/schema/5.1/message',
        'xlink': 'http://www.w3.org/1999/xlink'
    }

    airports = {} # uuid -> {icao, name, lat, lon}
    
    # Process Aerodromes
    tree = ET.parse(aerodrome_xml)
    for feature in tree.getroot().findall('message:hasMember/*', namespace):
        uuid_elem = feature.find('gml:identifier', namespace)
        if uuid_elem is None: continue
        uuid = uuid_elem.text
        if uuid.startswith('urn:uuid:'):
            uuid = uuid
        else:
            uuid = 'urn:uuid:' + uuid

        ts = feature.find('aixm:timeSlice/*', namespace)
        if ts is None: continue

        icao = ts.find('aixm:locationIndicatorICAO', namespace)
        icao = icao.text if icao is not None else "UNKNOWN"
        name = ts.find('aixm:name', namespace)
        name = name.text if name is not None else "UNKNOWN"

        lat, lon = 0, 0
        pos = ts.find('.//aixm:ARP//gml:pos', namespace)
        if pos is not None and pos.text:
            parts = pos.text.split()
            if len(parts) >= 2:
                lat, lon = float(parts[0]), float(parts[1])

        airports[uuid] = {
            'uuid': uuid,
            'icao': icao,
            'name': name,
            'lat': lat,
            'lon': lon,
            'runways': []
        }

    # Process Runways
    tree2 = ET.parse(runway_xml)
    for feature in tree2.getroot().findall('message:hasMember/*', namespace):
        uuid_elem = feature.find('gml:identifier', namespace)
        if uuid_elem is None: continue
        rwy_uuid = uuid_elem.text

        ts = feature.find('aixm:timeSlice/*', namespace)
        if ts is None: continue

        designator = ts.find('aixm:designator', namespace)
        designator = designator.text if designator is not None else "RWY"

        length_elem = ts.find('aixm:nominalLength', namespace)
        length = float(length_elem.text) if length_elem is not None and length_elem.text else 2000.0

        assoc_elem = ts.find('aixm:associatedAirportHeliport', namespace)
        if assoc_elem is not None:
            href = assoc_elem.get('{http://www.w3.org/1999/xlink}href')
            if href in airports:
                airports[href]['runways'].append({
                    'id': f"runway-{rwy_uuid}",
                    'designator': designator,
                    'length': length
                })

    # Generate GeoJSON and Index
    aerodrome_features = []
    runway_features = []
    index_data = {}

    for uuid, apt in airports.items():
        icao = apt['icao']
        index_data[icao] = {
            'id': f"aerodrome-{uuid}",
            'name': apt['name'],
            'runways': {}
        }
        
        # Aerodrome Feature
        aerodrome_features.append({
            "type": "Feature",
            "properties": {
                "id": f"aerodrome-{uuid}",
                "name": f"{icao} - {apt['name']}",
                "icao": icao,
                "type": "aerodrome"
            },
            "geometry": {
                "type": "Point",
                "coordinates": [apt['lon'], apt['lat']]
            }
        })

        # Runway Features
        for rwy in apt['runways']:
            rwy_id = rwy['id']
            index_data[icao]['runways'][rwy['designator']] = rwy_id
            
            # Simple Geometry calculation for Runway
            heading = 0
            offset_dist = 0
            offset_bearing = 0
            des = rwy['designator'].upper()
            
            if '/' in des:
                parts = des.split('/')
                try:
                    base_des = parts[0]
                    heading = int(base_des.strip('LRC')) * 10
                    if 'L' in base_des:
                        offset_dist = 200 # 200 meters left
                        offset_bearing = heading - 90
                    elif 'R' in base_des:
                        offset_dist = 200 # 200 meters right
                        offset_bearing = heading + 90
                except:
                    heading = 0
            
            center_lat, center_lon = apt['lat'], apt['lon']
            if offset_dist > 0:
                center_lat, center_lon = calculate_destination(apt['lat'], apt['lon'], offset_dist, offset_bearing)
            
            p1_lat, p1_lon = calculate_destination(center_lat, center_lon, rwy['length']/2, heading)
            p2_lat, p2_lon = calculate_destination(center_lat, center_lon, rwy['length']/2, heading + 180)

            runway_features.append({
                "type": "Feature",
                "properties": {
                    "id": rwy_id,
                    "name": f"RWY {rwy['designator']} ({icao})",
                    "airport": icao,
                    "type": "runway"
                },
                "geometry": {
                    "type": "LineString",
                    "coordinates": [
                        [p2_lon, p2_lat],
                        [p1_lon, p1_lat]
                    ]
                }
            })

    # Cac san bay ngoai AIXM -- phai chay TRUOC khi ghi, neu khong se mat.
    apply_overlay(aerodrome_features, runway_features, index_data)

    aerodromes_geojson = {
        "type": "FeatureCollection",
        "features": aerodrome_features
    }

    runways_geojson = {
        "type": "FeatureCollection",
        "features": runway_features
    }

    with open(os.path.join(OUT_DIR, 'vatm_aerodromes.geojson'), 'w', encoding='utf-8') as f:
        json.dump(aerodromes_geojson, f, indent=2, ensure_ascii=False)

    with open(os.path.join(OUT_DIR, 'vatm_runways.geojson'), 'w', encoding='utf-8') as f:
        json.dump(runways_geojson, f, indent=2, ensure_ascii=False)

    with open(os.path.join(OUT_DIR, 'aerodromes_runways_index.json'), 'w', encoding='utf-8') as f:
        json.dump(index_data, f, indent=2, ensure_ascii=False)

    print(f"Successfully generated geojson and index files "
          f"({len(aerodrome_features)} san bay, {len(runway_features)} duong CHC).")

def overlay_only():
    """Merge lai overlay vao ba file dau ra DA CO, khong can bo AIXM goc.

    Dung khi chi muon cap nhat/bo sung san bay ngoai AIXM (vi du sua ARP cua
    VVLT) ma khong co san bo EXPORT AIXM de chay lai toan bo.
    """
    def load(fn, default):
        p = os.path.join(OUT_DIR, fn)
        if not os.path.exists(p):
            return default
        with open(p, encoding='utf-8') as f:
            return json.load(f)

    aerodromes = load('vatm_aerodromes.geojson', {"type": "FeatureCollection", "features": []})
    runways = load('vatm_runways.geojson', {"type": "FeatureCollection", "features": []})
    index_data = load('aerodromes_runways_index.json', {})

    with open(OVERLAY_PATH, encoding='utf-8') as f:
        overlay = json.load(f)
    khai = {a['icao'] for a in overlay.get('aerodromes', [])}

    # Bo ban ghi cu cua cac san bay co trong overlay roi dung lai tu overlay,
    # de chay nhieu lan cho ket qua giong nhau.
    aero_f = [x for x in aerodromes['features'] if x['properties'].get('icao') not in khai]
    rwy_f = [x for x in runways['features'] if x['properties'].get('airport') not in khai]
    for icao in khai:
        index_data.pop(icao, None)

    apply_overlay(aero_f, rwy_f, index_data)

    aerodromes['features'] = aero_f
    runways['features'] = rwy_f
    for fn, data in (('vatm_aerodromes.geojson', aerodromes),
                     ('vatm_runways.geojson', runways),
                     ('aerodromes_runways_index.json', index_data)):
        with open(os.path.join(OUT_DIR, fn), 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    print(f"Da merge overlay vao ba file dau ra "
          f"({len(aero_f)} san bay, {len(rwy_f)} duong CHC).")


if __name__ == "__main__":
    import sys
    if "--overlay-only" in sys.argv:
        overlay_only()
    else:
        process_data()
