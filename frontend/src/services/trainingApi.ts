/**
 * Lớp gọi API cho module huấn luyện kiểm soát viên (`WebATM/training/`).
 *
 * Cố ý tách khỏi `nluApi.ts`: hai lối vào trỏ vào HAI node Vatm-Engine khác
 * nhau. `/api/nlu/*` nói chuyện với node fast-time (cổng 11000/11001),
 * `/api/training/*` nói chuyện với node huấn luyện (cổng 1101x). Gộp chung sẽ
 * sớm muộn gửi nhầm huấn lệnh vào phiên mô phỏng đang khai thác.
 *
 * Các kiểu dữ liệu của lượt phân tích (`NluOutcome`, `NluIntent`, `NluCommand`,
 * `NluReadback`) thì DÙNG LẠI từ `nluApi.ts` — cả hai lối vào đều chạy qua đúng
 * một đường ống `WebATM/nlu/`, nên khai báo lại sẽ là nguồn lệch pha.
 *
 * Luồng huấn lệnh vẫn là hai bước, không rút gọn được:
 *   1. `parseClearance()` → máy chủ hiểu, kiểm chứng, trả readback + phiếu.
 *      **Chưa có lệnh nào tới engine.**
 *   2. `confirmClearance()` → gửi lại *ý định* kèm phiếu; máy chủ kiểm chứng
 *      LẠI trên trạng thái phiên hiện tại rồi mới phát lệnh.
 *
 * Mọi URL bắt đầu bằng `/api` để bộ chặn fetch trong `auth/AuthProvider.tsx`
 * tự gắn `Authorization: Bearer <token>`.
 */

import type { NluConfirmResult, NluIntent, NluOutcome } from './nluApi';

export type { NluCommand, NluIntent, NluIssue, NluOutcome, NluReadback } from './nluApi';

/** Trạng thái tiến trình engine của phiên huấn luyện. */
export interface TrainingNodeStatus {
    running: boolean;
    pid: number | null;
    /** `true` khi node do chính WebATM sinh ra (có lai lịch) nên dừng được. */
    managed: boolean;
    uptime_s: number | null;
    host: string;
    recv_port: number;
    send_port: number;
    discovery_port: number;
    fts_ports: number[];
    config_file: string;
    log_file: string;
}

export interface TrainingLinkStatus {
    connected: boolean;
    active_node: string | null;
    aircraft_count?: number;
    sim_time?: number | null;
    sim_speed?: number | null;
    scenario?: string | null;
    last_update?: number | null;
}

export interface TrainingAircraftSpec {
    callsign: string;
    actype: string;
    lat: number;
    lon: number;
    heading_deg: number;
    altitude_ft: number;
    speed_kt: number;
}

export interface TrainingStatus {
    node: TrainingNodeStatus;
    link: TrainingLinkStatus;
    session: {
        active: boolean;
        started_at: number | null;
        aircraft: TrainingAircraftSpec[];
    };
}

/** Một tàu bay đang có trong phiên, đã quy đổi sang ft/kt ở máy chủ. */
export interface TrainingAircraft {
    callsign: string;
    actype: string | null;
    lat: number;
    lon: number;
    altitude_ft: number | null;
    speed_kt: number | null;
    track_deg: number | null;
}

export interface TrainingTraffic {
    aircraft: TrainingAircraft[];
    sim: {
        simt?: number;
        speed?: number;
        ntraf?: number;
        simutc?: string;
        state?: number;
    };
    echo: Array<{ text: string; time: number }>;
}

/** Lỗi máy chủ trả về, thông điệp đã là tiếng Việt đọc được. */
export class TrainingApiError extends Error {
    constructor(
        message: string,
        public readonly status: number
    ) {
        super(message);
        this.name = 'TrainingApiError';
    }
}

async function readError(res: Response): Promise<TrainingApiError> {
    let body: any = {};
    try {
        body = await res.json();
    } catch {
        /* thân không phải JSON — dùng thông điệp mặc định bên dưới */
    }
    return new TrainingApiError(body.error || `Máy chủ trả mã ${res.status}.`, res.status);
}

async function getJson<T>(url: string): Promise<T> {
    const res = await fetch(url);
    if (!res.ok) throw await readError(res);
    return res.json();
}

async function postJson<T>(url: string, body: unknown = {}): Promise<T> {
    const res = await fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
    });
    if (!res.ok) {
        // 409 = lệnh không còn hợp lệ ở thời điểm xác nhận (tàu bay đã rời
        // phiên chẳng hạn). Thân vẫn là JSON có ích nên trả về thay vì ném.
        if (res.status === 409) return res.json();
        throw await readError(res);
    }
    return res.json();
}

export const trainingApi = {
    /** Node, kết nối và phiên đang ở trạng thái nào. */
    status: (): Promise<TrainingStatus> => getJson('/api/training/status'),

    /** Tàu bay đang có trong phiên huấn luyện. */
    traffic: (): Promise<TrainingTraffic> => getJson('/api/training/traffic'),

    /**
     * Khởi node (nếu cần), mở kết nối, dựng kịch bản sạch chạy 1x, tạo tàu bay.
     * Bỏ trống `aircraft` thì máy chủ dùng bộ mặc định đặt trên lộ điểm thật.
     */
    startSession: (aircraft?: TrainingAircraftSpec[]): Promise<TrainingStatus & { started: boolean }> =>
        postJson('/api/training/session/start', aircraft ? { aircraft } : {}),

    /** Dừng phiên. `stopNode` = true thì dừng luôn tiến trình engine. */
    stopSession: (stopNode = false): Promise<TrainingStatus & { stopped: boolean }> =>
        postJson('/api/training/session/stop', { stop_node: stopNode }),

    /** Thêm tàu bay vào phiên đang chạy. */
    addAircraft: (aircraft: TrainingAircraftSpec[]): Promise<{ results: Array<{ command: string; success: boolean }> }> =>
        postJson('/api/training/aircraft', { aircraft }),

    /** Hiểu câu huấn lệnh gõ tay. KHÔNG gửi lệnh tới engine. */
    parseClearance: (text: string): Promise<NluOutcome> =>
        postJson('/api/training/clearance/parse', { text }),

    /** Phát huấn lệnh đã được đọc lại và xác nhận. */
    confirmClearance: (intents: NluIntent[], confirmationToken: string): Promise<NluConfirmResult> =>
        postJson('/api/training/clearance/confirm', {
            intents,
            confirmation_token: confirmationToken,
            readback_confirmed: true,
        }),
};
