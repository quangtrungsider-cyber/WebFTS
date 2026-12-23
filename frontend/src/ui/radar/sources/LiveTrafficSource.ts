/**
 * Nguồn không lưu của nền fast-time — bọc `StateManager` hiện có.
 *
 * Adapter này CHỈ ĐỌC. Nó đăng ký nghe khoá `aircraftData` qua API `subscribe()`
 * công khai của `StateManager` và không gọi một hàm ghi nào, không đụng vào
 * Socket.IO, không gửi lệnh. Nhờ vậy cắm buồng ra-đa dùng chung vào trang Mô phỏng
 * trực tiếp không đổi một chút nào hành vi sẵn có của trang đó — đây là ràng buộc
 * sống còn vì trang ấy đang khai thác thật.
 *
 * Việc chính của lớp này là QUY ĐỔI ĐƠN VỊ. `AircraftData` từ engine là hệ SI
 * (độ cao **mét**, tốc độ **m/s**), còn `RadarTrack` chốt đơn vị hàng không
 * (ft, kt, ft/phút). Đổi một lần ở biên như thế này, thay vì để mỗi lớp vẽ tự
 * đoán, là cách duy nhất giữ cho hai nguồn dùng chung được bộ kết xuất.
 *
 * `AircraftData` lưu theo CỘT (mảng song song, không phải mảng bản ghi), nên vòng
 * lặp dưới đây đọc theo chỉ số `i` chứ không duyệt đối tượng.
 */

import type { StateManager } from '../../../core/StateManager';
import type { AircraftData, SimInfo } from '../../../data/types';
import {
    METRES_TO_FEET,
    MS_TO_FEET_PER_MIN,
    MS_TO_KNOTS,
    normaliseTrack,
    type RadarSnapshot,
    type RadarSnapshotListener,
    type RadarTrack,
    type TrafficSource,
} from '../TrafficSource';

/** Quy dữ liệu cột của engine về mảng vệt chuẩn hoá. */
export function toRadarTracks(data: AircraftData): RadarTrack[] {
    const tracks: RadarTrack[] = [];
    const count = data.id?.length ?? 0;

    for (let i = 0; i < count; i += 1) {
        // Tốc độ đối đất: engine không phải lúc nào cũng phát `gs`, lùi về `tas`
        // theo đúng chuỗi dự phòng mà `DataProcessor.getSpeedValue` đang dùng.
        const speedMs = data.gs?.[i] ?? data.tas?.[i] ?? 0;
        const altM = data.alt?.[i];
        const vsMs = data.vs?.[i];
        const trk = data.trk?.[i];

        tracks.push({
            callsign: data.id[i],
            lat: data.lat[i],
            lon: data.lon[i],
            altitudeFt: altM == null ? null : altM * METRES_TO_FEET,
            groundSpeedKt: speedMs * MS_TO_KNOTS,
            trackDeg: trk == null ? null : normaliseTrack(trk),
            verticalSpeedFpm: vsMs == null ? null : vsMs * MS_TO_FEET_PER_MIN,
            actype: data.actype?.[i] ?? null,
            inConflict: Boolean(data.inconf?.[i]),
        });
    }
    return tracks;
}

export class LiveTrafficSource implements TrafficSource {
    readonly id = 'live';

    private readonly stateManager: StateManager;
    private readonly listeners = new Set<RadarSnapshotListener>();
    private unsubscribeAircraft: (() => void) | null = null;
    private latest: RadarSnapshot | null = null;

    constructor(stateManager: StateManager) {
        this.stateManager = stateManager;
    }

    start(): void {
        if (this.unsubscribeAircraft) return;

        this.unsubscribeAircraft = this.stateManager.subscribe(
            'aircraftData',
            (data: AircraftData | null) => {
                if (!data) return;
                this.emit(data);
            }
        );

        // Trang có thể đã nhận dữ liệu trước khi buồng ra-đa được dựng.
        const existing = this.stateManager.getState().aircraftData;
        if (existing) this.emit(existing);
    }

    stop(): void {
        this.unsubscribeAircraft?.();
        this.unsubscribeAircraft = null;
    }

    subscribe(listener: RadarSnapshotListener): () => void {
        this.listeners.add(listener);
        if (this.latest) listener(this.latest);
        return () => {
            this.listeners.delete(listener);
        };
    }

    getSnapshot(): RadarSnapshot | null {
        return this.latest;
    }

    private emit(data: AircraftData): void {
        const simInfo: SimInfo | null = this.stateManager.getState().simInfo;
        const snapshot: RadarSnapshot = {
            tracks: toRadarTracks(data),
            // Nền fast-time KHÔNG nhả danh sách cặp xung đột: `ACDATA` chỉ có cờ
            // `inconf` cho từng tàu bay chứ không có `confpairs`, nên không dựng
            // lại được cặp nào với cặp nào. Cờ `inConflict` của từng vệt vẫn
            // được dùng (đổi màu ký hiệu); chỉ đường nối cặp là không có.
            // Muốn có thì phải thêm một chủ đề mới ở phía engine — việc đó đụng
            // `WebATM/proxy/`, ngoài phạm vi đợt này.
            conflicts: [],
            simTime: simInfo?.simt ?? null,
            simSpeed: simInfo?.speed ?? null,
            receivedAt: Date.now(),
        };
        this.latest = snapshot;
        for (const listener of this.listeners) listener(snapshot);
    }
}
