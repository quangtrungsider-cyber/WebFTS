/**
 * Vệt lịch sử: các dấu vị trí đã đi qua.
 *
 * Vẽ bằng CHẤM rời chứ không phải đường liền, theo đúng lối màn hình ra-đa thật:
 * khoảng cách giữa hai chấm liên tiếp cho đọc ngay được tốc độ, và chuỗi chấm
 * thưa dần về phía sau cho thấy rõ khúc ngoặt. Đường liền thì mất cả hai thông
 * tin đó.
 *
 * Độ đục giảm dần theo tuổi mẫu: chấm mới gần như đục hẳn, chấm cũ nhất mờ đi.
 * Tính sẵn ở đây rồi đưa vào thuộc tính `age01` để MapLibre nội suy, thay vì vẽ
 * mỗi chấm một lớp.
 */

import { RadarLayerBase, type RadarLayerSpec } from './RadarLayerBase';
import type { RadarPalette } from '../RadarTheme';
import type { TrackHistoryBuffer } from '../TrackHistoryBuffer';

const SOURCE = 'radar-history';
const DOT_LAYER = 'radar-history-dot';

export class HistoryTrailLayer extends RadarLayerBase {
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
                id: DOT_LAYER,
                type: 'circle',
                paint: {
                    'circle-color': [
                        'case',
                        ['get', 'inConflict'], this.palette.trackConflict,
                        this.palette.historyTrail,
                    ],
                    'circle-radius': 2,
                    // `age01`: 0 = mẫu cũ nhất, 1 = mẫu mới nhất.
                    'circle-opacity': ['interpolate', ['linear'], ['get', 'age01'], 0, 0.15, 1, 0.8],
                },
            },
        ];
    }

    setPalette(palette: RadarPalette): void {
        this.palette = palette;
        if (!this.ready || !this.map?.getLayer(DOT_LAYER)) return;
        this.map.setPaintProperty(DOT_LAYER, 'circle-color', [
            'case',
            ['get', 'inConflict'], palette.trackConflict,
            palette.historyTrail,
        ]);
    }

    /**
     * @param conflictCallsigns Số hiệu đang xung đột — tô vệt lịch sử theo màu
     *   xung đột để thấy được tàu bay đã đi vào tình huống từ hướng nào.
     */
    update(history: TrackHistoryBuffer, conflictCallsigns: Set<string>): void {
        const features: GeoJSON.Feature[] = [];
        for (const [callsign, points] of history.entries()) {
            // Mẫu cuối trùng vị trí vệt đang vẽ nên bỏ qua, tránh chấm nằm đè
            // lên chính ký hiệu tàu bay.
            const last = points.length - 1;
            if (last < 1) continue;
            const inConflict = conflictCallsigns.has(callsign);
            for (let i = 0; i < last; i += 1) {
                features.push({
                    type: 'Feature',
                    geometry: { type: 'Point', coordinates: [points[i].lon, points[i].lat] },
                    properties: {
                        callsign,
                        inConflict,
                        age01: last === 0 ? 1 : i / last,
                    },
                });
            }
        }
        this.setData({ type: 'FeatureCollection', features });
    }
}
