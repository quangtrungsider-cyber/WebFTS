/**
 * Vòng cự ly quanh một tâm cố định (thường là sân bay hoặc đài dẫn đường).
 *
 * Mỗi vòng kèm một nhãn ghi bán kính, đặt ở phía Bắc của vòng. Không có nhãn thì
 * vòng cự ly gần như vô dụng: người đọc phải đếm vòng để biết mình đang nhìn 10
 * hay 40 hải lý.
 *
 * Vòng là tĩnh — chỉ dựng lại khi tâm hoặc bộ bán kính đổi, không dựng lại mỗi
 * nhịp dữ liệu không lưu.
 */

import { RadarLayerBase, type RadarLayerSpec } from './RadarLayerBase';
import { rangeRing, destinationPoint } from '../radarGeometry';
import type { RadarPalette } from '../RadarTheme';

const SOURCE = 'radar-range-rings';
const RING_LAYER = 'radar-range-rings-line';
const LABEL_LAYER = 'radar-range-rings-label';

export class RangeRingLayer extends RadarLayerBase {
    private palette: RadarPalette;
    private centre: [number, number] | null = null;
    private radiiNm: number[] = [];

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
                id: RING_LAYER,
                type: 'line',
                paint: {
                    'line-color': this.palette.rangeRing,
                    'line-width': 1,
                    'line-dasharray': [3, 3],
                },
                filter: ['==', ['geometry-type'], 'LineString'],
            },
            {
                id: LABEL_LAYER,
                type: 'symbol',
                layout: {
                    'text-field': ['get', 'label'],
                    'text-font': ['Open Sans Regular', 'Arial Unicode MS Regular', 'Noto Sans Regular'],
                    'text-size': 10,
                    'text-allow-overlap': true,
                    'text-ignore-placement': true,
                },
                paint: {
                    'text-color': this.palette.rangeRingLabel,
                    'text-halo-color': this.palette.labelHalo,
                    'text-halo-width': 1.4,
                },
                filter: ['==', ['geometry-type'], 'Point'],
            },
        ];
    }

    setPalette(palette: RadarPalette): void {
        this.palette = palette;
        if (!this.ready || !this.map) return;
        if (this.map.getLayer(RING_LAYER)) {
            this.map.setPaintProperty(RING_LAYER, 'line-color', palette.rangeRing);
        }
        if (this.map.getLayer(LABEL_LAYER)) {
            this.map.setPaintProperty(LABEL_LAYER, 'text-color', palette.rangeRingLabel);
            this.map.setPaintProperty(LABEL_LAYER, 'text-halo-color', palette.labelHalo);
        }
    }

    /** Đặt tâm và bộ bán kính, rồi vẽ lại. `centre` là `[lon, lat]`. */
    configure(centre: [number, number] | null, radiiNm: number[]): void {
        this.centre = centre;
        this.radiiNm = radiiNm;
        this.redraw();
    }

    /** Vẽ lại từ cấu hình hiện có — dùng sau khi gắn lại vào style mới. */
    redraw(): void {
        const centre = this.centre;
        if (!centre || this.radiiNm.length === 0) {
            this.setData({ type: 'FeatureCollection', features: [] });
            return;
        }
        const [lon, lat] = centre;
        const features: GeoJSON.Feature[] = [];
        for (const radius of this.radiiNm) {
            if (!(radius > 0)) continue;
            features.push({
                type: 'Feature',
                geometry: { type: 'LineString', coordinates: rangeRing(lat, lon, radius) },
                properties: { radiusNm: radius },
            });
            features.push({
                type: 'Feature',
                geometry: { type: 'Point', coordinates: destinationPoint(lat, lon, 0, radius) },
                properties: { radiusNm: radius, label: `${radius} NM` },
            });
        }
        this.setData({ type: 'FeatureCollection', features });
    }
}
