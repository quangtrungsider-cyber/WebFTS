import type maplibregl from 'maplibre-gl';
import { logger } from '../../utils/Logger';

let aerodromeLayoutActive = false;
let currentIcaos: string[] = [];
let activeMap: maplibregl.Map | null = null;

/* ---- Kịch bản VVLT (SUP 61/26 / 2 CHC Bắc / quy hoạch hoàn thiện) + LVP ---- */
export type AeroScenarioPreset = 'GD1' | '2CHC' | 'FULL';
const PRESET_PHASES: Record<AeroScenarioPreset, string[]> = {
  GD1: ['GD1'],
  '2CHC': ['GD1', '2CHC_BAC'],
  FULL: ['GD1', '2CHC_BAC', 'HOAN_THIEN'],
};
// Mặc định hiển thị ĐẦY ĐỦ (như file KML/Google Earth); thu hẹp về GĐ1 khi
// chạy kịch bản SUP 61/26 bằng nút preset trong modal.
let scenarioPreset: AeroScenarioPreset = 'FULL';
let lvpMode = false;   // false = CAT I (90 m); true = CAT II/III (107,5 m)

/** Bộ lọc gốc của từng layer (giữ nguyên khi chồng thêm lọc phase). */
const BASE_FILTERS: Record<string, any> = {
  'aero-taxiway-centerlines-line': ['!=', ['get', 'type'], 'pushback'],
  'aero-pushback-lines': ['==', ['get', 'type'], 'pushback'],
  'aero-holding-point': ['==', ['geometry-type'], 'Point'],
  'aero-ctr-line': ['==', ['get', 'type'], 'ctr'],
  'aero-navaids-circle': ['all', ['==', ['get', 'type'], 'navaid'],
                          ['==', ['geometry-type'], 'Point']],
};
const PHASE_FILTERED_LAYERS = [
  'aero-pavements-fill', 'aero-runways-fill', 'aero-ground-markings-line',
  'aero-taxiway-centerlines-line', 'aero-pushback-lines',
  'aero-runway-centerlines-line', 'aero-boundaries-extrusion',
  'aero-gates-circle', 'aero-gates-label',
  'aero-runway-labels-text', 'aero-taxiway-labels-text',
  'aero-holding-line', 'aero-holding-point', 'aero-holding-label',
  'aero-hotspots-circle', 'aero-hotspots-label',
  'aero-obstacles-circle', 'aero-obstacles-label',
  'aero-ctr-line', 'aero-navaids-circle', 'aero-navaids-label',
];

function applyScenarioFilters(map: maplibregl.Map): void {
  const phases = PRESET_PHASES[scenarioPreset];
  // feature không mang 'phase' (các sân bay khác) luôn hiển thị
  const phaseF = ['any', ['!', ['has', 'phase']],
                  ['in', ['get', 'phase'], ['literal', phases]]] as any;
  const lvpCats = lvpMode ? ['CAT_II_III', 'IHP'] : ['CAT_I', 'IHP'];
  for (const id of PHASE_FILTERED_LAYERS) {
    if (!map.getLayer(id)) continue;
    const parts: any[] = [phaseF];
    if (BASE_FILTERS[id]) parts.push(BASE_FILTERS[id]);
    if (id.startsWith('aero-holding')) {
      parts.push(['any', ['!', ['has', 'cat']],
                  ['in', ['get', 'cat'], ['literal', lvpCats]]]);
    }
    map.setFilter(id, ['all', ...parts] as any);
  }
}

export function setAerodromeScenarioPreset(p: AeroScenarioPreset): void {
  scenarioPreset = p;
  if (activeMap && aerodromeLayoutActive) applyScenarioFilters(activeMap);
}
export function setAerodromeLvp(on: boolean): void {
  lvpMode = on;
  if (activeMap && aerodromeLayoutActive) applyScenarioFilters(activeMap);
}
export function getAerodromeScenarioState() {
  return { preset: scenarioPreset, lvp: lvpMode };
}

/** Bật/tắt từng nhóm lớp hiển thị (panel layer trong modal). */
const LAYER_GROUPS: Record<string, string[]> = {
  pavement: ['aero-pavements-fill', 'aero-runways-fill'],
  centerlines: ['aero-taxiway-centerlines-line', 'aero-pushback-lines',
                'aero-runway-centerlines-line', 'aero-taxiway-labels-text'],
  stands: ['aero-gates-circle', 'aero-gates-label'],
  holding: ['aero-holding-line', 'aero-holding-point', 'aero-holding-label'],
  hotspots: ['aero-hotspots-circle', 'aero-hotspots-label'],
  buildings: ['aero-boundaries-extrusion'],
  obstacles: ['aero-obstacles-circle', 'aero-obstacles-label'],
  navaids: ['aero-ctr-line', 'aero-navaids-circle', 'aero-navaids-label'],
};
/** Trạng thái bật/tắt từng nhóm lớp — giữ nguyên khi bỏ tick VVLT rồi tick lại. */
/** Mặc định gọn mắt: chỉ CHC + đường lăn + bến đỗ + nhà ga 3D.
 *  Vạch chờ / hotspot / CNV-đài / NAVAID-CTR tắt sẵn (bật lại ở sub-panel VVLT). */
const groupVisibility: Record<string, boolean> = {
  holding: false, hotspots: false, obstacles: false, navaids: false,
};
export function setAerodromeLayerGroupVisible(group: string, visible: boolean): void {
  groupVisibility[group] = visible;
  if (!activeMap) return;
  for (const id of LAYER_GROUPS[group] || []) {
    if (activeMap.getLayer(id)) {
      activeMap.setLayoutProperty(id, 'visibility', visible ? 'visible' : 'none');
    }
  }
}
export function getAerodromeLayerGroupVisibility(): Record<string, boolean> {
  const out: Record<string, boolean> = {};
  for (const g of Object.keys(LAYER_GROUPS)) out[g] = groupVisibility[g] !== false;
  return out;
}
function applyGroupVisibility(map: maplibregl.Map): void {
  for (const [g, vis] of Object.entries(getAerodromeLayerGroupVisibility())) {
    for (const id of LAYER_GROUPS[g] || []) {
      if (map.getLayer(id)) {
        map.setLayoutProperty(id, 'visibility', vis ? 'visible' : 'none');
      }
    }
  }
}
export function aerodromeLayerGroups(): string[] { return Object.keys(LAYER_GROUPS); }

export async function setAerodromeLayoutIds(map: maplibregl.Map, icaos: string[]): Promise<void> {
  activeMap = map;
  currentIcaos = icaos;
  
  if (icaos.length > 0) {
    aerodromeLayoutActive = true;
    await fetchAndRenderAerodromeLayouts(map, icaos);
  } else {
    aerodromeLayoutActive = false;
    removeAerodromeLayout(map);
  }
}

export function isAerodromeLayoutActive(): boolean {
  return aerodromeLayoutActive;
}

export function getActiveAerodromeLayoutIds(): string[] {
  return currentIcaos;
}

async function fetchAndRenderAerodromeLayouts(map: maplibregl.Map, icaos: string[]) {
  try {
    const layerNames = [
      'runways', 'runway_centerlines', 'runway_labels',
      'pavements', 'taxiway_centerlines', 'taxiway_labels',
      'gates', 'ground_markings', 'taxiway_signs',
      'boundaries', 'helipads',
      'obstacles', 'holding_positions', 'hotspots', 'navaids_ctr'
    ];

    const combinedLayers: Record<string, any> = {};
    layerNames.forEach(name => {
      combinedLayers[name] = { type: 'FeatureCollection', features: [] };
    });

    for (const icao of icaos) {
      const res = await fetch(`/api/aerodrome-layout/active/airports/${icao}/layers`);
      if (res.ok) {
        const data = await res.json();
        const { layers } = data;
        layerNames.forEach(name => {
          if (layers[name] && layers[name].features) {
            combinedLayers[name].features.push(...layers[name].features);
          }
        });
      }
    }

    addGeoJsonSource(map, 'aero-obstacles', combinedLayers.obstacles);
    addGeoJsonSource(map, 'aero-holding', combinedLayers.holding_positions);
    addGeoJsonSource(map, 'aero-hotspots', combinedLayers.hotspots);
    addGeoJsonSource(map, 'aero-navaids-ctr', combinedLayers.navaids_ctr);
    addGeoJsonSource(map, 'aero-runways', combinedLayers.runways);
    addGeoJsonSource(map, 'aero-runway-centerlines', combinedLayers.runway_centerlines);
    addGeoJsonSource(map, 'aero-runway-labels', combinedLayers.runway_labels);
    addGeoJsonSource(map, 'aero-pavements', combinedLayers.pavements);
    addGeoJsonSource(map, 'aero-taxiway-centerlines', combinedLayers.taxiway_centerlines);
    addGeoJsonSource(map, 'aero-taxiway-labels', combinedLayers.taxiway_labels);
    addGeoJsonSource(map, 'aero-gates', combinedLayers.gates);
    addGeoJsonSource(map, 'aero-ground-markings', combinedLayers.ground_markings);
    addGeoJsonSource(map, 'aero-taxiway-signs', combinedLayers.taxiway_signs);
    addGeoJsonSource(map, 'aero-boundaries', combinedLayers.boundaries);
    addGeoJsonSource(map, 'aero-helipads', combinedLayers.helipads);

    const firstLabel = getFirstLabelLayerId(map);

    // 1. Pavements (Aprons/Taxiways Fill)
    if (!map.getLayer('aero-pavements-fill')) {
      map.addLayer({
        id: 'aero-pavements-fill',
        type: 'fill',
        source: 'aero-pavements',
        paint: {
          'fill-color': '#475569',
          'fill-opacity': 0.6
        }
      }, firstLabel);
    }

    // 2. Runways (Darker fill)
    if (!map.getLayer('aero-runways-fill')) {
      map.addLayer({
        id: 'aero-runways-fill',
        type: 'fill',
        source: 'aero-runways',
        paint: {
          'fill-color': '#1e293b',
          'fill-opacity': 0.8
        }
      }, firstLabel);
    }

    // 3. Ground Markings (White/Yellow lines or polygons)
    if (!map.getLayer('aero-ground-markings-line')) {
      map.addLayer({
        id: 'aero-ground-markings-line',
        type: 'line',
        source: 'aero-ground-markings',
        paint: {
          'line-color': '#cbd5e1',
          'line-width': 1.0,
          'line-opacity': 0.7
        }
      }, firstLabel);
    }

    // 4. Taxiway Centerlines (Solid Yellow)
    if (!map.getLayer('aero-taxiway-centerlines-line')) {
      map.addLayer({
        id: 'aero-taxiway-centerlines-line',
        type: 'line',
        source: 'aero-taxiway-centerlines',
        filter: ['!=', ['get', 'type'], 'pushback'],
        paint: {
          'line-color': '#facc15',
          'line-width': 2.0
        }
      }, firstLabel);
    }
    
    // 4b. Pushback Lines (Solid Yellow, only visible zoomed in)
    if (!map.getLayer('aero-pushback-lines')) {
      map.addLayer({
        id: 'aero-pushback-lines',
        type: 'line',
        source: 'aero-taxiway-centerlines',
        filter: ['==', ['get', 'type'], 'pushback'],
        minzoom: 16.5,
        paint: {
          'line-color': '#facc15',
          'line-width': 1.5,
          'line-opacity': 0.7
        }
      }, firstLabel);
    }

    // 5. Runway Centerlines (Dashed White)
    if (!map.getLayer('aero-runway-centerlines-line')) {
      map.addLayer({
        id: 'aero-runway-centerlines-line',
        type: 'line',
        source: 'aero-runway-centerlines',
        paint: {
          'line-color': '#ffffff',
          'line-width': 2.5,
          'line-dasharray': [3, 3] as any
        }
      }, firstLabel);
    }

    // 6. Helipads (Circle/Fill)
    if (!map.getLayer('aero-helipads-fill')) {
      map.addLayer({
        id: 'aero-helipads-fill',
        type: 'fill',
        source: 'aero-helipads',
        paint: {
          'fill-color': '#ef4444',
          'fill-opacity': 0.5
        }
      }, firstLabel);
    }

    // 7. Boundaries / Nhà ga (Extruded 3D). Chiều cao lấy theo thuộc tính nếu
    // KML có (Height_m / Height_AGL_m); nhà ga không có số liệu dùng 30 m,
    // công trình khác 5 m — thuần hiển thị, không phải dữ liệu công bố.
    if (!map.getLayer('aero-boundaries-extrusion')) {
      map.addLayer({
        id: 'aero-boundaries-extrusion',
        type: 'fill-extrusion',
        source: 'aero-boundaries',
        paint: {
          'fill-extrusion-color': [
            'case',
            ['in', 'terminal', ['downcase', ['coalesce', ['get', 'type'], ['get', 'name'], '']]], '#1d4ed8',
            ['in', 'ga', ['downcase', ['coalesce', ['get', 'name'], '']]], '#1d4ed8',
            '#334155'
          ] as any,
          // LƯU Ý: KHÔNG dùng coalesce(to-number(get Height_m), …) — khi thiếu
          // thuộc tính, to-number(null)=0 (không phải null) nên coalesce dừng
          // ngay ở 0 → nhà ga bẹp. Dùng has để chỉ lấy số khi thuộc tính tồn tại.
          'fill-extrusion-height': [
            'case',
            ['has', 'Height_m'], ['to-number', ['get', 'Height_m'], 0],
            ['has', 'Height_AGL_m'], ['to-number', ['get', 'Height_AGL_m'], 0],
            // Không có số liệu công bố -> cao mặc định thuần hiển thị:
            // nhà ga / terminal / building 30 m, công trình khác 5 m.
            ['any',
              ['in', 'terminal', ['downcase', ['coalesce', ['get', 'type'], '']]],
              ['in', 'building', ['downcase', ['coalesce', ['get', 'type'], '']]],
              ['in', 'nhà ga', ['downcase', ['coalesce', ['get', 'name'], '']]]],
            30,
            5
          ] as any,
          'fill-extrusion-base': 0,
          'fill-extrusion-opacity': 0.85
        }
      }, firstLabel);
    }

    // 7b. Chướng ngại vật + đài KSKL (điểm đỏ, nhãn)
    if (!map.getLayer('aero-obstacles-circle')) {
      map.addLayer({
        id: 'aero-obstacles-circle', type: 'circle', source: 'aero-obstacles',
        minzoom: 11,
        paint: { 'circle-radius': 4, 'circle-color': '#ef4444',
                 'circle-stroke-width': 1, 'circle-stroke-color': '#7f1d1d' }
      });
      map.addLayer({
        id: 'aero-obstacles-label', type: 'symbol', source: 'aero-obstacles',
        minzoom: 13,
        layout: { 'text-field': ['get', 'name'], 'text-size': 10,
                  'text-offset': [0, 1.1], 'text-allow-overlap': false } as any,
        paint: { 'text-color': '#fca5a5', 'text-halo-color': '#000', 'text-halo-width': 1.5 }
      });
    }

    // 7c. Vạch chờ (CAT I đỏ / CAT II-III tím / IHP cam) — lọc theo chế độ LVP
    if (!map.getLayer('aero-holding-line')) {
      map.addLayer({
        id: 'aero-holding-line', type: 'line', source: 'aero-holding',
        paint: {
          'line-color': ['match', ['get', 'cat'],
            'CAT_I', '#ef4444', 'CAT_II_III', '#a855f7', '#f97316'] as any,
          'line-width': 2.5
        }
      });
      map.addLayer({
        id: 'aero-holding-point', type: 'circle', source: 'aero-holding',
        minzoom: 14,
        filter: ['==', ['geometry-type'], 'Point'],
        paint: { 'circle-radius': 4, 'circle-color': '#f97316' }
      });
      map.addLayer({
        id: 'aero-holding-label', type: 'symbol', source: 'aero-holding',
        minzoom: 14.5,
        layout: { 'text-field': ['get', 'name'], 'text-size': 9,
                  'text-offset': [0, 1], 'text-allow-overlap': false } as any,
        paint: { 'text-color': '#fdba74', 'text-halo-color': '#000', 'text-halo-width': 1.5 }
      });
    }

    // 7d. Hotspot khai thác (SUP 2.20.2) — tam giác cảnh báo cam
    if (!map.getLayer('aero-hotspots-circle')) {
      map.addLayer({
        id: 'aero-hotspots-circle', type: 'circle', source: 'aero-hotspots',
        minzoom: 12,
        paint: { 'circle-radius': 6, 'circle-color': '#f59e0b',
                 'circle-opacity': 0.85, 'circle-stroke-width': 1.5,
                 'circle-stroke-color': '#78350f' }
      });
      map.addLayer({
        id: 'aero-hotspots-label', type: 'symbol', source: 'aero-hotspots',
        minzoom: 13.5,
        layout: { 'text-field': ['get', 'name'], 'text-size': 10,
                  'text-offset': [0, 1.2], 'text-allow-overlap': false } as any,
        paint: { 'text-color': '#fcd34d', 'text-halo-color': '#000', 'text-halo-width': 1.5 }
      });
    }

    // 7e. NAVAID (điểm xanh lơ) + ranh CTR (nét gạch dài)
    if (!map.getLayer('aero-ctr-line')) {
      map.addLayer({
        id: 'aero-ctr-line', type: 'line', source: 'aero-navaids-ctr',
        filter: ['==', ['get', 'type'], 'ctr'],
        paint: { 'line-color': '#22d3ee', 'line-width': 1.8,
                 'line-dasharray': [6, 3] as any, 'line-opacity': 0.8 }
      });
      map.addLayer({
        id: 'aero-navaids-circle', type: 'circle', source: 'aero-navaids-ctr',
        filter: ['all', ['==', ['get', 'type'], 'navaid'],
                 ['==', ['geometry-type'], 'Point']] as any,
        minzoom: 10,
        paint: { 'circle-radius': 5, 'circle-color': '#06b6d4',
                 'circle-stroke-width': 1.5, 'circle-stroke-color': '#164e63' }
      });
      map.addLayer({
        id: 'aero-navaids-label', type: 'symbol', source: 'aero-navaids-ctr',
        minzoom: 11,
        layout: { 'text-field': ['get', 'name'], 'text-size': 10,
                  'text-offset': [0, 1.2], 'text-allow-overlap': false } as any,
        paint: { 'text-color': '#67e8f9', 'text-halo-color': '#000', 'text-halo-width': 1.5 }
      });
    }

    applyScenarioFilters(map);
    applyGroupVisibility(map);

    // 8. Gates (Points)
    if (!map.getLayer('aero-gates-circle')) {
      map.addLayer({
        id: 'aero-gates-circle',
        type: 'circle',
        source: 'aero-gates',
        minzoom: 15,
        paint: {
          'circle-radius': 4,
          'circle-color': '#3b82f6',
          'circle-stroke-width': 1,
          'circle-stroke-color': '#000'
        }
      });
      map.addLayer({
        id: 'aero-gates-label',
        type: 'symbol',
        source: 'aero-gates',
        minzoom: 14,
        layout: {
          'text-field': ['coalesce', ['get', 'ten_hien_thi'], ['get', 'name']],
          'text-size': 11,
          'text-offset': [0, 1.2],
          'text-allow-overlap': false
        } as any,
        paint: {
          'text-color': '#bfdbfe',
          'text-halo-color': '#000',
          'text-halo-width': 2
        }
      });
    }

    // 9. Taxiway Signs
    if (!map.getLayer('aero-taxiway-signs-circle')) {
      map.addLayer({
        id: 'aero-taxiway-signs-circle',
        type: 'circle',
        source: 'aero-taxiway-signs',
        minzoom: 15,
        paint: {
          'circle-radius': 3,
          'circle-color': '#f87171'
        }
      });
    }

    // 10. Labels (Runway & Taxiway)
    if (!map.getLayer('aero-runway-labels-text')) {
      map.addLayer({
        id: 'aero-runway-labels-text',
        type: 'symbol',
        source: 'aero-runway-labels',
        // Số hiệu đầu đường CHC hiện sớm (zoom 11.5, cỡ lớn); các điểm phụ
        // (THR/ARP/GP...) chỉ hiện khi zoom gần — phân cấp như sơ đồ sân bay.
        minzoom: 11.5,
        layout: {
          // Nhãn ARP chỉ hiện mã ICAO (4 ký tự đầu của "VVLT ARP (toạ độ)")
          'text-field': ['case',
            ['==', ['get', 'type'], 'arp_label'],
            ['slice', ['get', 'name'], 0, 4],
            ['get', 'name']] as any,
          'text-size': ['match', ['get', 'type'],
            'rwy_designator', 18, 'arp_label', 13, 10] as any,
          'text-allow-overlap': false
        } as any,
        paint: {
          'text-color': '#ffffff',
          'text-halo-color': '#000000',
          'text-halo-width': 3
        }
      });
      
      map.addLayer({
        id: 'aero-taxiway-labels-text',
        type: 'symbol',
        source: 'aero-taxiway-labels',
        minzoom: 13.5,
        layout: {
          'text-field': ['get', 'name'],
          'text-size': 10,
          'text-allow-overlap': false
        } as any,
        paint: {
          'text-color': '#facc15',
          'text-halo-color': '#000000',
          'text-halo-width': 1
        }
      });
    }

    // Auto-fit bounds (approximate) - Only fly if exactly 1 airport was just activated
    // Disabled as per user request to maintain current view
    /*
    if (icaos.length === 1 && combinedLayers.pavements.features.length > 0) {
       const firstCoord = combinedLayers.pavements.features[0].geometry.coordinates[0];
       let lon = 0, lat = 0;
       if (Array.isArray(firstCoord[0])) {
         lon = firstCoord[0][0]; lat = firstCoord[0][1];
       } else {
         lon = firstCoord[0]; lat = firstCoord[1];
       }
       if (lon && lat) {
         map.flyTo({ center: [lon, lat], zoom: 14.5, pitch: 45 });
       }
    }
    */

  } catch (err) {
    console.error("Error rendering aerodrome layouts:", err);
  }
}

function addGeoJsonSource(map: maplibregl.Map, id: string, data: any) {
  const source = map.getSource(id) as maplibregl.GeoJSONSource;
  if (source) {
    source.setData(data || { type: "FeatureCollection", features: [] });
  } else {
    map.addSource(id, { type: 'geojson', data: data || { type: "FeatureCollection", features: [] } });
  }
}

function removeAerodromeLayout(map: maplibregl.Map) {
  const layers = [
    'aero-pavements-fill', 'aero-runways-fill', 'aero-ground-markings-line',
    'aero-taxiway-centerlines-line', 'aero-pushback-lines', 'aero-runway-centerlines-line', 'aero-helipads-fill',
    'aero-boundaries-extrusion', 'aero-gates-circle', 'aero-gates-label',
    'aero-taxiway-signs-circle', 'aero-runway-labels-text', 'aero-taxiway-labels-text',
    'aero-obstacles-circle', 'aero-obstacles-label',
    'aero-holding-line', 'aero-holding-point', 'aero-holding-label',
    'aero-hotspots-circle', 'aero-hotspots-label',
    'aero-ctr-line', 'aero-navaids-circle', 'aero-navaids-label'
  ];

  const sources = [
    'aero-runways', 'aero-runway-centerlines', 'aero-runway-labels',
    'aero-pavements', 'aero-taxiway-centerlines', 'aero-taxiway-labels',
    'aero-gates', 'aero-ground-markings', 'aero-taxiway-signs',
    'aero-boundaries', 'aero-helipads',
    'aero-obstacles', 'aero-holding', 'aero-hotspots', 'aero-navaids-ctr'
  ];

  layers.forEach(l => {
    if (map.getLayer(l)) map.removeLayer(l);
  });
  sources.forEach(s => {
    if (map.getSource(s)) map.removeSource(s);
  });
}

function getFirstLabelLayerId(map: maplibregl.Map): string | undefined {
  const style = map.getStyle();
  if (!style || !style.layers) return undefined;
  for (let i = 0; i < style.layers.length; i++) {
    if (style.layers[i].type === 'symbol') {
      return style.layers[i].id;
    }
  }
  return undefined;
}
