/**
 * Đường nối cặp tàu bay đang có xung đột dự báo, kèm nhãn đếm ngược CPA.
 *
 * Hai lớp vẽ: một nét đứt nối hai vệt, một nhãn đặt ở giữa đoạn ghi cự ly tại
 * điểm tiếp cận gần nhất và số giây còn lại. Đó là hai thông tin kiểm soát viên
 * cần để quyết định tách bằng cách nào — tách bằng mực bay thì cần biết còn bao
 * lâu, tách bằng hướng thì cần biết sẽ hụt nhau bao nhiêu nếu không làm gì.
 *
 * ## Màu: vi phạm khác dự báo
 *
 * Cặp **đang** mất phân cách vẽ nét LIỀN, cặp mới chỉ là dự báo vẽ nét ĐỨT. Phân
 * biệt bằng kiểu nét chứ không chỉ bằng màu, vì `line-dasharray` của MapLibre
 * không nhận biểu thức theo thuộc tính — nên hai kiểu nét phải là hai lớp riêng.
 * Đây cũng là lý do lớp này khai báo ba `layerSpecs` chứ không phải hai.
 *
 * ## Lớp này mặc định KHÔNG được gắn
 *
 * Giống ba lớp nền hải đồ: `RadarScope.activeLayers()` chỉ đưa nó vào bản đồ khi
 * `showConflictPairs` bật. Trang Mô phỏng trực tiếp để tắt, nên số nguồn và số
 * lớp MapLibre của trang đó không đổi một đơn vị nào — xem ghi chú đầu
 * `RadarScope.ts` về việc vì sao "không gắn" khác hẳn "gắn rồi ẩn".
 */

import { RadarLayerBase, type RadarLayerSpec } from './RadarLayerBase';
import type { RadarPalette } from '../RadarTheme';
import type { RadarConflict } from '../TrafficSource';

const SOURCE = 'radar-conflict-pairs';
const PREDICTED_LAYER = 'radar-conflict-pairs-predicted';
const VIOLATION_LAYER = 'radar-conflict-pairs-violation';
const LABEL_LAYER = 'radar-conflict-pairs-label';

/** Trung điểm cung lớn giữa hai điểm, đủ chính xác ở cự ly hàng chục hải lý. */
function midpoint(
    aLat: number,
    aLon: number,
    bLat: number,
    bLon: number
): [number, number] {
    return [(aLon + bLon) / 2, (aLat + bLat) / 2];
}

export class ConflictPairLayer extends RadarLayerBase {
    private palette: RadarPalette;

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
                id: PREDICTED_LAYER,
                type: 'line',
                filter: ['all', ['==', ['geometry-type'], 'LineString'], ['!', ['get', 'isViolation']]],
                layout: { 'line-cap': 'round' },
                paint: {
                    'line-color': this.palette.trackConflict,
                    'line-width': 1.6,
                    'line-opacity': 0.85,
                    'line-dasharray': [3, 2],
                },
            },
            {
                id: VIOLATION_LAYER,
                type: 'line',
                filter: ['all', ['==', ['geometry-type'], 'LineString'], ['get', 'isViolation']],
                layout: { 'line-cap': 'round' },
                paint: {
                    'line-color': this.palette.trackConflict,
                    'line-width': 2.6,
                    'line-opacity': 0.95,
                },
            },
            {
                id: LABEL_LAYER,
                type: 'symbol',
                filter: ['==', ['geometry-type'], 'Point'],
                layout: {
                    'text-field': ['get', 'label'],
                    'text-size': 11,
                    'text-anchor': 'center',
                    // Nhãn cảnh báo thì KHÔNG được giấu, dù chen chúc: giấu đúng
                    // cái đang đếm ngược là điều tệ nhất màn hình này làm được.
                    'text-allow-overlap': true,
                    'text-ignore-placement': true,
                },
                paint: {
                    'text-color': this.palette.trackConflict,
                    'text-halo-color': this.palette.labelHalo,
                    'text-halo-width': 1.6,
                },
            },
        ];
    }

    setPalette(palette: RadarPalette): void {
        this.palette = palette;
        if (!this.ready || !this.map) return;
        for (const id of [PREDICTED_LAYER, VIOLATION_LAYER]) {
            if (this.map.getLayer(id)) {
                this.map.setPaintProperty(id, 'line-color', palette.trackConflict);
            }
        }
        if (this.map.getLayer(LABEL_LAYER)) {
            this.map.setPaintProperty(LABEL_LAYER, 'text-color', palette.trackConflict);
        }
    }

    /**
     * Vẽ lại toàn bộ cặp xung đột.
     *
     * `labelFor` do bên gọi cung cấp để chuỗi nhãn đi qua lớp i18n thay vì bị
     * nhúng cứng tiếng Việt vào mã kết xuất.
     */
    update(
        conflicts: RadarConflict[],
        labelFor: (conflict: RadarConflict) => string
    ): void {
        const features: GeoJSON.Feature[] = [];
        for (const conflict of conflicts) {
            const properties = {
                pair: `${conflict.first}/${conflict.second}`,
                isViolation: conflict.is_violation,
            };
            features.push({
                type: 'Feature',
                geometry: {
                    type: 'LineString',
                    coordinates: [
                        [conflict.first_lon, conflict.first_lat],
                        [conflict.second_lon, conflict.second_lat],
                    ],
                },
                properties,
            });
            features.push({
                type: 'Feature',
                geometry: {
                    type: 'Point',
                    coordinates: midpoint(
                        conflict.first_lat,
                        conflict.first_lon,
                        conflict.second_lat,
                        conflict.second_lon
                    ),
                },
                properties: { ...properties, label: labelFor(conflict) },
            });
        }
        this.setData({ type: 'FeatureCollection', features });
    }
}
