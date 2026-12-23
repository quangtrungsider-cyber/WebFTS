/**
 * Vector tốc độ (leader line): đoạn thẳng từ vệt tới vị trí dự báo.
 *
 * Chiều dài = quãng đường bay trong `minutes` phút ở tốc độ đối đất hiện tại,
 * theo đúng vệt bay hiện tại. Đây là phép ngoại suy THẲNG, cố ý không tính tới
 * lệnh đổi hướng đang chờ hay cung lượn: màn hình ra-đa thật cũng vẽ như vậy, và
 * giá trị của nó nằm ở chỗ ước lượng nhanh khoảng cách tiếp cận giữa hai vệt chứ
 * không phải dự báo quỹ đạo.
 *
 * Vệt không có tốc độ hoặc không có hướng thì KHÔNG vẽ, thay vì vẽ đoạn dài 0 —
 * nét cụt ở tâm vệt dễ bị đọc nhầm thành tàu bay đứng yên.
 */

import { RadarLayerBase, type RadarLayerSpec } from './RadarLayerBase';
import { destinationPoint, leaderLengthNm } from '../radarGeometry';
import type { RadarPalette } from '../RadarTheme';
import type { RadarTrack } from '../TrafficSource';

const SOURCE = 'radar-speed-vectors';
const LINE_LAYER = 'radar-speed-vectors-line';

export class SpeedVectorLayer extends RadarLayerBase {
    private palette: RadarPalette;
    private minutes: number;

    constructor(palette: RadarPalette, minutes: number) {
        super();
        this.palette = palette;
        this.minutes = minutes;
    }

    protected get sourceId(): string {
        return SOURCE;
    }

    protected layerSpecs(): RadarLayerSpec[] {
        return [
            {
                id: LINE_LAYER,
                type: 'line',
                layout: { 'line-cap': 'round' },
                paint: {
                    'line-color': [
                        'case',
                        ['get', 'isSelected'], this.palette.trackSelected,
                        ['get', 'inConflict'], this.palette.trackConflict,
                        this.palette.speedVector,
                    ],
                    'line-width': 1.4,
                    'line-opacity': 0.85,
                },
            },
        ];
    }

    setPalette(palette: RadarPalette): void {
        this.palette = palette;
        if (!this.ready || !this.map?.getLayer(LINE_LAYER)) return;
        this.map.setPaintProperty(LINE_LAYER, 'line-color', [
            'case',
            ['get', 'isSelected'], palette.trackSelected,
            ['get', 'inConflict'], palette.trackConflict,
            palette.speedVector,
        ]);
    }

    setMinutes(minutes: number): void {
        this.minutes = minutes;
    }

    getMinutes(): number {
        return this.minutes;
    }

    update(tracks: RadarTrack[], selectedCallsign: string | null): void {
        const features: GeoJSON.Feature[] = [];
        for (const track of tracks) {
            if (track.groundSpeedKt == null || track.trackDeg == null) continue;
            if (track.groundSpeedKt <= 0) continue;

            const lengthNm = leaderLengthNm(track.groundSpeedKt, this.minutes);
            const tip = destinationPoint(track.lat, track.lon, track.trackDeg, lengthNm);
            features.push({
                type: 'Feature',
                geometry: { type: 'LineString', coordinates: [[track.lon, track.lat], tip] },
                properties: {
                    callsign: track.callsign,
                    isSelected: track.callsign === selectedCallsign,
                    inConflict: track.inConflict,
                },
            });
        }
        this.setData({ type: 'FeatureCollection', features });
    }
}
