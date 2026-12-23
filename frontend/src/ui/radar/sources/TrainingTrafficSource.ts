/**
 * Nguồn không lưu của phiên huấn luyện — thăm dò `/api/training/traffic`.
 *
 * Vì sao thăm dò chứ không Socket.IO: lớp Socket.IO hiện có gắn chặt với proxy
 * fast-time (`WebATM/proxy/`), nên đẩy dữ liệu huấn luyện qua đó là trộn hai nguồn
 * vào cùng một kênh phát — đúng thứ mà kiến trúc hai node sinh ra để tránh. 1 Hz
 * đủ cho buồng tập chạy 1x; muốn mượt hơn thì mở một namespace Socket.IO RIÊNG
 * chứ không dùng chung.
 *
 * Hai chi tiết đáng lưu ý:
 *
 * 1. **Không chồng lượt thăm dò.** Nếu máy chủ chậm hơn chu kỳ, `setInterval`
 *    thuần sẽ xếp hàng các lượt gọi rồi trả về lộn xộn, vệt nhảy lùi. Nên dùng
 *    chuỗi `setTimeout` tự hẹn lại sau khi lượt trước kết thúc.
 *
 * 2. **Thăm dò hỏng thì im lặng.** Node có thể vừa dừng; bảng trạng thái của trang
 *    đã nói điều đó rồi, nổ thêm cảnh báo mỗi giây chỉ làm nhiễu.
 */

import { logger } from '../../../utils/Logger';
import { trainingApi, type TrainingAircraft } from '../../../services/trainingApi';
import {
    normaliseTrack,
    type RadarSnapshot,
    type RadarSnapshotListener,
    type RadarTrack,
    type TrafficSource,
} from '../TrafficSource';

const DEFAULT_INTERVAL_MS = 1000;

/**
 * Quy một tàu bay của API huấn luyện về vệt chuẩn hoá.
 *
 * `conflictCallsigns` là tập số hiệu đang nằm trong ít nhất một cặp xung đột do
 * máy chủ dự báo — truyền vào thay vì để lớp này tự suy, vì danh sách cặp nằm ở
 * cấp lát cắt chứ không ở cấp tàu bay.
 */
export function toRadarTrack(
    aircraft: TrainingAircraft,
    conflictCallsigns: ReadonlySet<string> = new Set()
): RadarTrack {
    return {
        callsign: aircraft.callsign,
        lat: aircraft.lat,
        lon: aircraft.lon,
        // Máy chủ đã quy đổi sang ft/kt — không đổi đơn vị lần nữa ở đây.
        altitudeFt: aircraft.altitude_ft,
        groundSpeedKt: aircraft.speed_kt,
        trackDeg: aircraft.track_deg == null ? null : normaliseTrack(aircraft.track_deg),
        // `null` khi máy chủ không có trị, chứ không phải 0: khối dữ liệu sẽ bỏ
        // hẳn mũi tên leo/hạ, chứ không hiện "đang giữ mực" một cách sai sự thật.
        verticalSpeedFpm: aircraft.vertical_speed_fpm ?? null,
        actype: aircraft.actype,
        // Node huấn luyện chạy không bật plugin phát hiện xung đột của engine;
        // cờ này đến từ bộ dự báo CPA của `WebATM/training/conflict.py`.
        inConflict: conflictCallsigns.has(aircraft.callsign),
    };
}

export class TrainingTrafficSource implements TrafficSource {
    readonly id = 'training';

    private readonly intervalMs: number;
    private readonly listeners = new Set<RadarSnapshotListener>();
    private timer: ReturnType<typeof setTimeout> | null = null;
    private running = false;
    private inFlight = false;
    private latest: RadarSnapshot | null = null;

    constructor(intervalMs: number = DEFAULT_INTERVAL_MS) {
        this.intervalMs = intervalMs;
    }

    start(): void {
        if (this.running) return;
        this.running = true;
        void this.poll();
    }

    stop(): void {
        this.running = false;
        if (this.timer) {
            clearTimeout(this.timer);
            this.timer = null;
        }
    }

    subscribe(listener: RadarSnapshotListener): () => void {
        this.listeners.add(listener);
        // Có dữ liệu rồi thì phát ngay, đừng bắt bản đồ chờ nhịp kế tiếp.
        if (this.latest) listener(this.latest);
        return () => {
            this.listeners.delete(listener);
        };
    }

    getSnapshot(): RadarSnapshot | null {
        return this.latest;
    }

    /** Ép lấy dữ liệu ngay, không chờ hết chu kỳ (dùng sau khi phát huấn lệnh). */
    async refreshNow(): Promise<void> {
        await this.fetchOnce();
    }

    private async poll(): Promise<void> {
        if (!this.running) return;
        await this.fetchOnce();
        if (!this.running) return;
        this.timer = setTimeout(() => void this.poll(), this.intervalMs);
    }

    private async fetchOnce(): Promise<void> {
        if (this.inFlight) return;
        this.inFlight = true;
        try {
            const traffic = await trainingApi.traffic();
            const conflicts = traffic.conflicts ?? [];
            const inConflict = new Set<string>();
            for (const pair of conflicts) {
                inConflict.add(pair.first);
                inConflict.add(pair.second);
            }
            const snapshot: RadarSnapshot = {
                tracks: traffic.aircraft.map(a => toRadarTrack(a, inConflict)),
                conflicts,
                simTime: traffic.sim?.simt ?? null,
                simSpeed: traffic.sim?.speed ?? null,
                receivedAt: Date.now(),
            };
            this.latest = snapshot;
            for (const listener of this.listeners) listener(snapshot);
        } catch (exc) {
            logger.warn('TrainingTrafficSource', `Không đọc được dữ liệu phiên: ${String(exc)}`);
        } finally {
            this.inFlight = false;
        }
    }
}
