/**
 * Cầu nối buồng ra-đa dùng chung vào trang Mô phỏng trực tiếp.
 *
 * ## Vì sao chỉ góp thêm lớp, không thay bộ kết xuất cũ
 *
 * Trang Mô phỏng trực tiếp đang KHAI THÁC THẬT. Bộ kết xuất cũ (`ui/map/`) đã vẽ
 * ký hiệu vệt, khối dữ liệu và vệt lịch sử, và nó còn gánh nhiều thứ khác gắn vào
 * đó: menu chuột phải, chế độ bám tàu bay, mô hình 3D, lộ trình, vùng bảo vệ.
 * Thay nó bằng `RadarScope` là một cuộc đại phẫu không cần thiết cho việc đang
 * làm, và rủi ro thì đổ hết lên chức năng đang chạy.
 *
 * Nên ở đây `RadarScope` chạy với `showTracks: false`, `showLabels: false`,
 * `showHistoryTrail: false` — nó CHỈ đóng góp hai lớp mà bộ cũ không có: **vector
 * tốc độ** và **vòng cự ly**. Cả hai mặc định TẮT, nên khi chưa ai bật thì trang
 * hiện đúng như trước từng điểm ảnh.
 *
 * Giá trị kiến trúc nằm ở chỗ: hai trang dùng CHUNG một `RadarScope` và chung một
 * hợp đồng `TrafficSource`, chỉ khác cái nguồn cắm vào. Thêm một tính năng ra-đa
 * về sau là cả hai màn hình cùng có.
 *
 * ## Cách ly lỗi
 *
 * Mọi thứ ở đây là phần THÊM. Nếu nó hỏng thì trang mô phỏng vẫn phải chạy, nên
 * bên gọi (`core/App.ts`) bọc trong `try/catch` và lỗi chỉ được ghi nhật ký.
 */

import type { Map as MapLibreMap } from 'maplibre-gl';
import type { StateManager } from '../../core/StateManager';
import { logger } from '../../utils/Logger';
import { RadarScope } from './RadarScope';
import { bindLiveRadarControls } from './liveRadarControls';
import { LiveTrafficSource } from './sources/LiveTrafficSource';

/** Bộ bán kính vòng cự ly mặc định cho màn hình đường dài, hải lý. */
const DEFAULT_RADII_NM = [20, 40, 80];

export class LiveRadarBridge {
    private readonly scope: RadarScope;
    private readonly source: LiveTrafficSource;

    constructor(map: MapLibreMap, stateManager: StateManager, centre: [number, number]) {
        this.source = new LiveTrafficSource(stateManager);
        this.scope = new RadarScope(map, this.source, {
            // Bộ kết xuất cũ đã lo ba thứ này rồi — bật lên là vẽ chồng.
            showTracks: false,
            showLabels: false,
            showHistoryTrail: false,
            // Hai lớp dưới đây là phần đóng góp thật sự, và mặc định tắt để trang
            // không đổi hình khi chưa ai yêu cầu.
            showSpeedVector: false,
            showRangeRings: false,
            rangeRingCentre: centre,
            rangeRingRadiiNm: DEFAULT_RADII_NM,
        });
    }

    start(): void {
        this.scope.start();
        bindLiveRadarControls(this);
        logger.info('LiveRadarBridge', 'Buồng ra-đa dùng chung đã gắn vào trang Mô phỏng trực tiếp');
    }

    setSpeedVectorVisible(visible: boolean): void {
        this.scope.setOptions({ showSpeedVector: visible });
    }

    setSpeedVectorMinutes(minutes: number): void {
        this.scope.setOptions({ speedVectorMinutes: minutes });
    }

    setRangeRingsVisible(visible: boolean): void {
        this.scope.setOptions({ showRangeRings: visible });
    }

    /** Dời tâm vòng cự ly, `[lon, lat]`. */
    setRangeRingCentre(centre: [number, number] | null): void {
        this.scope.setOptions({ rangeRingCentre: centre });
    }

    destroy(): void {
        this.scope.destroy();
    }
}
