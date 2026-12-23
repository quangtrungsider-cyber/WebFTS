/**
 * Ranh giới phân khu / vùng trời — nét đứt, không tô nền.
 *
 * Không tô nền là có chủ ý: màn hình điều hành đọc bằng tương phản, và một mảng
 * màu phủ lên nền đen sẽ hạ tương phản của mọi vệt bay qua vùng đó. Ranh giới chỉ
 * cần biết nó ở ĐÂU, nên nét đứt là đủ và đúng quy ước hải đồ.
 *
 * ## Vì sao chuyển đa giác thành `MultiLineString`
 *
 * MapLibre có kết xuất đường bao của `Polygon` trên lớp `line`, nên để nguyên
 * cũng vẽ ra hình. Nhưng nhãn đặt dọc đường (`symbol-placement: 'line'`) trên
 * hình học đa giác thì hành vi phụ thuộc cách thư viện quy đa giác về đường, tức
 * là một chi tiết nội bộ. Quy đổi tường minh ở đây thì cả nét lẫn nhãn đều nói
 * chuyện với cùng một thứ: đường.
 *
 * ## Nhãn tên vùng trời được phép bị giấu bớt
 *
 * Giống `NavPointLayer` và ngược với nhãn tàu bay. Có 26 vùng trời trong dữ liệu
 * hiện tại; để tên chúng chồng lên nhau thì phần chữ che mất chính cái vệt mà
 * người dùng đang theo dõi.
 */

import { RadarLayerBase, type RadarLayerSpec } from './RadarLayerBase';
import type { RadarPalette } from '../RadarTheme';
import type { NavAirspace } from '../NavChart';

const SOURCE = 'radar-airspace-boundaries';
const LINE_LAYER = 'radar-airspace-boundaries-line';
const LABEL_LAYER = 'radar-airspace-boundaries-label';

/** Dưới mức thu phóng này thì ẩn hẳn — cả nước một lúc chỉ là một đám nét đứt. */
const MIN_ZOOM = 5;

export class AirspaceBoundaryLayer extends RadarLayerBase {
    private palette: RadarPalette;
    private airspaces: NavAirspace[] = [];

    constructor(palette: RadarPalette) {
        super();
        this.palette = palette;
    }

    protected get sourceId(): string {
        return SOURCE;
    }

    protected layerSpecs(): RadarLayerSpec[] {
        return [
            {
                id: LINE_LAYER,
                type: 'line',
                minzoom: MIN_ZOOM,
                paint: {
                    'line-color': this.palette.sectorBoundary,
                    'line-width': 1.1,
                    'line-dasharray': [5, 4],
                },
            },
            {
                id: LABEL_LAYER,
                type: 'symbol',
                minzoom: MIN_ZOOM,
                layout: {
                    'text-field': ['get', 'name'],
                    'text-font': ['Open Sans Regular', 'Arial Unicode MS Regular', 'Noto Sans Regular'],
                    'text-size': 9.5,
                    'symbol-placement': 'line',
                    // Lặp lại tên dọc biên: biên TMA dài hàng trăm hải lý, một nhãn
                    // duy nhất ở giữa thì khúc nào cũng vô danh.
                    'symbol-spacing': 420,
                    'text-letter-spacing': 0.08,
                    'text-optional': true,
                },
                paint: {
                    'text-color': this.palette.sectorBoundary,
                    'text-halo-color': this.palette.labelHalo,
                    'text-halo-width': 1.4,
                },
            },
        ];
    }

    setPalette(palette: RadarPalette): void {
        this.palette = palette;
        if (!this.ready || !this.map) return;
        if (this.map.getLayer(LINE_LAYER)) {
            this.map.setPaintProperty(LINE_LAYER, 'line-color', palette.sectorBoundary);
        }
        if (this.map.getLayer(LABEL_LAYER)) {
            this.map.setPaintProperty(LABEL_LAYER, 'text-color', palette.sectorBoundary);
            this.map.setPaintProperty(LABEL_LAYER, 'text-halo-color', palette.labelHalo);
        }
    }

    /** Nạp dữ liệu vùng trời. Gọi lại sẽ thay toàn bộ. */
    setAirspaces(airspaces: NavAirspace[]): void {
        this.airspaces = airspaces;
        this.redraw();
    }

    /** Vẽ lại từ dữ liệu đang có — dùng sau khi gắn lại vào style mới. */
    redraw(): void {
        const features: GeoJSON.Feature[] = [];
        for (const airspace of this.airspaces) {
            // Vành dưới 2 điểm không thành đường; bỏ qua thay vì đẩy hình học
            // suy biến xuống MapLibre.
            const rings = airspace.rings.filter(ring => ring.length >= 2);
            if (rings.length === 0) continue;
            features.push({
                type: 'Feature',
                geometry: { type: 'MultiLineString', coordinates: rings },
                properties: { name: airspace.name, service: airspace.service },
            });
        }
        this.setData({ type: 'FeatureCollection', features });
    }
}
