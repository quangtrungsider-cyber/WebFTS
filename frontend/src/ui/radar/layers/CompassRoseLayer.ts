/**
 * Hoa gió la bàn: vạch chia phương vị quanh vòng cự ly ngoài cùng.
 *
 * ## Phương vị THẬT, không phải phương vị từ
 *
 * Nhãn ghi phương vị tính từ **Bắc thật**. Hoa gió trên màn hình điều hành thật
 * thường ghi phương vị từ, nhưng ở đây làm vậy là bịa: `RadarTrack.trackDeg` do
 * engine phát ra tính từ Bắc thật (xem `TrafficSource.ts`), và dự án chưa có dữ
 * liệu độ lệch từ cho vùng trời Việt Nam. Trộn hai hệ trên cùng một màn hình —
 * vệt bay theo Bắc thật, hoa gió theo Bắc từ — sẽ làm mọi phép đọc phương vị lệch
 * đi vài độ mà không ai thấy. Khi nào có dữ liệu độ lệch từ thì cộng vào một chỗ,
 * ở đây.
 *
 * ## Vì sao hoa gió bám toạ độ địa lý chứ không bám mép màn hình
 *
 * Ứng dụng tham khảo vẽ vạch chia ở bán kính tính bằng điểm ảnh quanh tâm khung
 * nhìn — hợp với một màn hình canvas cố định. Ở đây khung nhìn kéo thả và thu
 * phóng được, nên vạch chia neo theo điểm ảnh sẽ trôi khỏi tâm cự ly ngay khi
 * người dùng kéo bản đồ, và phương vị đọc được từ nó thành vô nghĩa. Neo theo
 * toạ độ thì mỗi vạch luôn là phương vị thật tính từ ĐÚNG tâm cự ly, dù khung nhìn
 * ở đâu.
 *
 * Vạch dài + nhãn mỗi 30°, vạch ngắn mỗi 10° — đúng cách chia của hoa gió trên hải
 * đồ hàng không.
 */

import { RadarLayerBase, type RadarLayerSpec } from './RadarLayerBase';
import { destinationPoint } from '../radarGeometry';
import type { RadarPalette } from '../RadarTheme';

const SOURCE = 'radar-compass-rose';
const TICK_LAYER = 'radar-compass-rose-tick';
const LABEL_LAYER = 'radar-compass-rose-label';

/** Bước vạch ngắn, độ. */
const MINOR_STEP_DEG = 10;
/** Bước vạch dài kèm nhãn, độ. */
const MAJOR_STEP_DEG = 30;

/** Chiều dài vạch, tính theo PHẦN TRĂM bán kính hoa gió. */
const MINOR_TICK_RATIO = 0.018;
const MAJOR_TICK_RATIO = 0.042;
/** Nhãn đặt ra ngoài vạch dài bấy nhiêu phần bán kính. */
const LABEL_OFFSET_RATIO = 0.075;

export class CompassRoseLayer extends RadarLayerBase {
    private palette: RadarPalette;
    private centre: [number, number] | null = null;
    private radiusNm = 0;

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
                id: TICK_LAYER,
                type: 'line',
                layout: { 'line-cap': 'butt' },
                paint: {
                    'line-color': this.palette.compassRose,
                    // Vạch dài đậm hơn vạch ngắn: nhìn lướt là bắt được ngay mốc 30°.
                    'line-width': ['case', ['get', 'major'], 1.6, 1],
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
                    // Phương vị là cái neo định hướng của cả màn hình — giấu bớt
                    // cho đỡ chen chúc thì mất luôn công dụng.
                    'text-allow-overlap': true,
                    'text-ignore-placement': true,
                },
                paint: {
                    'text-color': this.palette.compassRoseLabel,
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
        if (this.map.getLayer(TICK_LAYER)) {
            this.map.setPaintProperty(TICK_LAYER, 'line-color', palette.compassRose);
        }
        if (this.map.getLayer(LABEL_LAYER)) {
            this.map.setPaintProperty(LABEL_LAYER, 'text-color', palette.compassRoseLabel);
            this.map.setPaintProperty(LABEL_LAYER, 'text-halo-color', palette.labelHalo);
        }
    }

    /** Đặt tâm và bán kính hoa gió rồi vẽ lại. `centre` là `[lon, lat]`. */
    configure(centre: [number, number] | null, radiusNm: number): void {
        this.centre = centre;
        this.radiusNm = radiusNm;
        this.redraw();
    }

    /** Vẽ lại từ cấu hình hiện có — dùng sau khi gắn lại vào style mới. */
    redraw(): void {
        const centre = this.centre;
        if (!centre || !(this.radiusNm > 0)) {
            this.setData({ type: 'FeatureCollection', features: [] });
            return;
        }

        const [lon, lat] = centre;
        const r = this.radiusNm;
        const features: GeoJSON.Feature[] = [];

        for (let bearing = 0; bearing < 360; bearing += MINOR_STEP_DEG) {
            const major = bearing % MAJOR_STEP_DEG === 0;
            const inner = r - r * (major ? MAJOR_TICK_RATIO : MINOR_TICK_RATIO);

            features.push({
                type: 'Feature',
                geometry: {
                    type: 'LineString',
                    coordinates: [
                        destinationPoint(lat, lon, bearing, inner),
                        destinationPoint(lat, lon, bearing, r),
                    ],
                },
                properties: { bearing, major },
            });

            if (!major) continue;
            features.push({
                type: 'Feature',
                geometry: {
                    type: 'Point',
                    coordinates: destinationPoint(
                        lat,
                        lon,
                        bearing,
                        r + r * LABEL_OFFSET_RATIO
                    ),
                },
                // Ba chữ số là quy ước đọc phương vị trong liên lạc không-địa:
                // "zero three zero", không phải "thirty".
                properties: { bearing, label: String(bearing).padStart(3, '0') },
            });
        }

        this.setData({ type: 'FeatureCollection', features });
    }
}
