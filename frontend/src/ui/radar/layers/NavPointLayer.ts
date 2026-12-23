/**
 * Điểm trọng yếu (tam giác) và sân bay (hình vuông) kèm nhãn tên.
 *
 * Một lớp cho cả hai loại chứ không tách đôi: chúng dùng chung đúng một cách vẽ
 * (ký hiệu + nhãn bên phải), chỉ khác hình và màu, và cùng là nền hải đồ nên phải
 * nằm cùng một tầng chồng lớp — tách ra thì sân bay có thể bị lộ điểm đè lên hoặc
 * ngược lại tuỳ thứ tự gắn, vô cớ.
 *
 * ## Nhãn ở đây ĐƯỢC PHÉP bị giấu bớt
 *
 * Ngược hẳn với nhãn tàu bay (`TrackLayer`, `text-allow-overlap: true`). Nền hải
 * đồ có hàng chục tên tĩnh; để chúng chồng lên nhau thì ở mức thu nhỏ màn hình
 * biến thành một đám chữ không đọc nổi, và đám chữ đó che mất vệt tàu bay — thứ
 * duy nhất thật sự phải đọc. `text-optional: true` giữ lại ký hiệu khi nhãn không
 * có chỗ, nên vị trí điểm không bao giờ mất, chỉ có tên tạm ẩn.
 *
 * Bật/tắt riêng từng loại bằng `filter` theo thuộc tính `kind` thay vì dựng hai
 * nguồn: dữ liệu tĩnh, đổi `filter` rẻ hơn nạp lại GeoJSON.
 */

import type { FilterSpecification, Map as MapLibreMap } from 'maplibre-gl';
import { RadarLayerBase, type RadarLayerSpec } from './RadarLayerBase';
import { registerNavIcon } from './navIcons';
import type { RadarPalette } from '../RadarTheme';
import type { NavAirport, NavFix } from '../NavChart';

const SOURCE = 'radar-nav-points';
const ICON_LAYER = 'radar-nav-points-icon';
const LABEL_LAYER = 'radar-nav-points-label';

const ICON_FIX = 'radar-nav-fix';
const ICON_AIRPORT = 'radar-nav-airport';

/** Dưới mức thu phóng này thì ẩn hẳn nền hải đồ. */
const MIN_ZOOM = 5;

export class NavPointLayer extends RadarLayerBase {
    private palette: RadarPalette;
    private fixes: NavFix[] = [];
    private airports: NavAirport[] = [];
    private showFixes = true;
    private showAirports = true;

    constructor(palette: RadarPalette) {
        super();
        this.palette = palette;
    }

    protected get sourceId(): string {
        return SOURCE;
    }

    /**
     * Biểu thức lọc theo hai công tắc. Luôn trả về một biểu thức hợp lệ, kể cả khi
     * tắt cả hai (lúc đó không feature nào lọt) — `setFilter(null)` sẽ là "hiện
     * tất cả", đúng ngược ý muốn.
     */
    private kindFilter(): FilterSpecification {
        const kinds: string[] = [];
        if (this.showFixes) kinds.push('fix');
        if (this.showAirports) kinds.push('airport');
        return ['in', ['get', 'kind'], ['literal', kinds]];
    }

    protected layerSpecs(): RadarLayerSpec[] {
        const filter = this.kindFilter();
        return [
            {
                id: ICON_LAYER,
                type: 'symbol',
                minzoom: MIN_ZOOM,
                layout: {
                    'icon-image': ['get', 'icon'],
                    'icon-size': 0.7,
                    // Ký hiệu thì KHÔNG được giấu: mất ký hiệu là mất vị trí điểm.
                    'icon-allow-overlap': true,
                    'icon-ignore-placement': true,
                },
                filter,
            },
            {
                id: LABEL_LAYER,
                type: 'symbol',
                minzoom: MIN_ZOOM,
                layout: {
                    'text-field': ['get', 'name'],
                    'text-font': ['Open Sans Regular', 'Arial Unicode MS Regular', 'Noto Sans Regular'],
                    'text-size': ['case', ['==', ['get', 'kind'], 'airport'], 11, 9.5],
                    'text-anchor': 'left',
                    'text-offset': [0.7, 0],
                    'text-optional': true,
                    'text-padding': 3,
                },
                paint: {
                    'text-color': [
                        'case',
                        ['==', ['get', 'kind'], 'airport'],
                        this.palette.navAirport,
                        this.palette.navFix,
                    ],
                    'text-halo-color': this.palette.labelHalo,
                    'text-halo-width': 1.4,
                },
                filter,
            },
        ];
    }

    attach(map: MapLibreMap, beforeId?: string): void {
        this.registerIcons(map);
        super.attach(map, beforeId);
    }

    private registerIcons(map: MapLibreMap): void {
        registerNavIcon(map, ICON_FIX, 'fix', this.palette.navFix);
        registerNavIcon(map, ICON_AIRPORT, 'airport', this.palette.navAirport);
    }

    setPalette(palette: RadarPalette): void {
        this.palette = palette;
        if (this.map) this.registerIcons(this.map);
        if (!this.ready || !this.map?.getLayer(LABEL_LAYER)) return;
        this.map.setPaintProperty(LABEL_LAYER, 'text-color', [
            'case',
            ['==', ['get', 'kind'], 'airport'],
            palette.navAirport,
            palette.navFix,
        ]);
        this.map.setPaintProperty(LABEL_LAYER, 'text-halo-color', palette.labelHalo);
    }

    /** Bật/tắt từng loại ký hiệu độc lập với nhau. */
    setKindsVisible(fixes: boolean, airports: boolean): void {
        if (this.showFixes === fixes && this.showAirports === airports) return;
        this.showFixes = fixes;
        this.showAirports = airports;
        this.applyKindFilter();
    }

    private applyKindFilter(): void {
        if (!this.ready || !this.map) return;
        const filter = this.kindFilter();
        for (const layerId of [ICON_LAYER, LABEL_LAYER]) {
            if (this.map.getLayer(layerId)) this.map.setFilter(layerId, filter);
        }
    }

    /** Nạp dữ liệu nền hải đồ. Gọi lại sẽ thay toàn bộ. */
    setPoints(fixes: NavFix[], airports: NavAirport[]): void {
        this.fixes = fixes;
        this.airports = airports;
        this.redraw();
    }

    /** Vẽ lại từ dữ liệu đang có — dùng sau khi gắn lại vào style mới. */
    redraw(): void {
        const features: GeoJSON.Feature[] = [];
        for (const fix of this.fixes) {
            features.push({
                type: 'Feature',
                geometry: { type: 'Point', coordinates: [fix.lon, fix.lat] },
                properties: { kind: 'fix', name: fix.name, icon: ICON_FIX },
            });
        }
        for (const airport of this.airports) {
            features.push({
                type: 'Feature',
                geometry: { type: 'Point', coordinates: [airport.lon, airport.lat] },
                properties: { kind: 'airport', name: airport.icao, icon: ICON_AIRPORT },
            });
        }
        this.setData({ type: 'FeatureCollection', features });
        this.applyKindFilter();
    }
}
