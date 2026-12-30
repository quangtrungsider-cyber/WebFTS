/**
 * Bộ tích vệt lịch sử, độc lập với nguồn.
 *
 * Nền fast-time đã có bộ tích riêng nằm trong `core/StateManager.ts` (phục vụ
 * đoạn "quá khứ" của quỹ đạo 4D). Buồng huấn luyện KHÔNG dùng `StateManager`, mà
 * nhân bản đoạn logic đó sang chỗ khác thì sớm muộn hai bản lệch nhau. Nên tách
 * hẳn ra đây: lớp này chỉ nhận lát cắt đã chuẩn hoá và nhả ra GeoJSON, không biết
 * gì về Socket.IO lẫn thăm dò HTTP.
 *
 * Hai quyết định đáng ghi lại:
 *
 * 1. **Lấy mẫu theo thời gian MÔ PHỎNG, không theo đồng hồ tường.** Nền fast-time
 *    chạy 8x; nếu giãn mẫu theo `Date.now()` thì ở 8x mỗi mẫu cách nhau 8 lần
 *    quãng đường so với 1x, vệt lịch sử dài ngắn tuỳ tốc độ chạy — vô nghĩa với
 *    người đọc màn hình. Chỉ khi nguồn không có `simTime` mới rơi về đồng hồ tường.
 *
 * 2. **Tàu bay rời phiên thì xoá vệt ngay.** Giữ lại sẽ thành vệt ma đứng im trên
 *    màn hình, mà trong buồng điều hành thì vệt không gắn với tàu bay nào là thứ
 *    nguy hiểm hơn cả việc thiếu vệt.
 */

import type { RadarSnapshot } from './TrafficSource';

export interface TrackHistoryPoint {
    /** Mốc thời gian mẫu — giây mô phỏng, hoặc giây đồng hồ tường khi dự phòng. */
    t: number;
    lat: number;
    lon: number;
    altitudeFt: number | null;
}

export interface TrackHistoryOptions {
    /** Giãn cách tối thiểu giữa hai mẫu, giây mô phỏng. */
    sampleIntervalS: number;
    /** Số mẫu giữ lại tối đa cho mỗi vệt. */
    maxSamples: number;
}

export const DEFAULT_HISTORY_OPTIONS: TrackHistoryOptions = {
    // 4 s ở 1x cho vệt đủ dày để thấy hình dáng khúc ngoặt mà không nặng.
    sampleIntervalS: 4,
    // 6 chấm × 4 s = 24 giây lịch sử.
    //
    // Trước đây để 120 (8 phút) với lý do ghi ngay tại đây là "vệt quá dài làm
    // rối màn hình" — tự mâu thuẫn, và người dùng báo đúng điều đó ngày
    // 30/12/2026: vệt phủ kín màn hình, không nhìn ra thứ gì phía sau.
    //
    // 6 chấm là con số của màn hình ra-đa thật: đủ để đọc HƯỚNG và biết tàu bay
    // vừa ngoặt hay đang bay thẳng, mà không biến mỗi tàu bay thành một vệt dài
    // cắt ngang đường của tàu bay khác. Vệt lịch sử trả lời "nó từ đâu tới", chứ
    // không phải "nó đã bay những đâu từ đầu bài tập".
    maxSamples: 6,
};

export class TrackHistoryBuffer {
    private readonly history = new Map<string, TrackHistoryPoint[]>();
    private readonly lastSampleAt = new Map<string, number>();
    private readonly options: TrackHistoryOptions;

    constructor(options: Partial<TrackHistoryOptions> = {}) {
        this.options = { ...DEFAULT_HISTORY_OPTIONS, ...options };
    }

    /**
     * Nạp một lát cắt. Tự giãn mẫu và tự dọn vệt của tàu bay đã rời phiên.
     */
    ingest(snapshot: RadarSnapshot): void {
        // `simTime` là mốc đúng; không có thì dùng đồng hồ tường quy về giây.
        const stamp = snapshot.simTime ?? snapshot.receivedAt / 1000;
        const present = new Set<string>();

        for (const track of snapshot.tracks) {
            present.add(track.callsign);
            const last = this.lastSampleAt.get(track.callsign);
            // Mốc lùi lại (mô phỏng được nạp lại kịch bản) cũng phải lấy mẫu,
            // nếu không vệt sẽ đứng im cho tới khi đồng hồ đuổi kịp mốc cũ.
            const due = last === undefined
                || stamp < last
                || stamp - last >= this.options.sampleIntervalS;
            if (!due) continue;

            this.lastSampleAt.set(track.callsign, stamp);
            const points = this.history.get(track.callsign) ?? [];
            // Nạp lại kịch bản thì lịch sử cũ không còn liên quan tới vệt mới.
            if (last !== undefined && stamp < last) points.length = 0;
            points.push({
                t: stamp,
                lat: track.lat,
                lon: track.lon,
                altitudeFt: track.altitudeFt,
            });
            if (points.length > this.options.maxSamples) {
                points.splice(0, points.length - this.options.maxSamples);
            }
            this.history.set(track.callsign, points);
        }

        for (const callsign of Array.from(this.history.keys())) {
            if (!present.has(callsign)) this.forget(callsign);
        }
    }

    /** Lịch sử của một vệt, cũ trước mới sau. */
    get(callsign: string): TrackHistoryPoint[] {
        return this.history.get(callsign) ?? [];
    }

    /** Toàn bộ lịch sử đang giữ. */
    entries(): Array<[string, TrackHistoryPoint[]]> {
        return Array.from(this.history.entries());
    }

    forget(callsign: string): void {
        this.history.delete(callsign);
        this.lastSampleAt.delete(callsign);
    }

    clear(): void {
        this.history.clear();
        this.lastSampleAt.clear();
    }
}
