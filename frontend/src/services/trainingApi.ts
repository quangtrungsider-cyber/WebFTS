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

import type { RadarConflict } from '../ui/radar/TrafficSource';
import type { NluConfirmResult, NluIntent, NluOutcome, NluTranscript } from './nluApi';

export type {
    NluCommand,
    NluIntent,
    NluIssue,
    NluOutcome,
    NluReadback,
    NluTranscript,
} from './nluApi';
export type { RadarConflict } from '../ui/radar/TrafficSource';

/** Ba ngưỡng phân cách đang áp, kèm lai lịch của chính chúng. */
export interface TrainingSeparation {
    rpz_nm: number;
    hpz_ft: number;
    lookahead_s: number;
    /** Đường dẫn tệp đã đọc được trị số, hoặc lý do không đọc được. */
    source: string;
    note: string;
    /** `true` khi trị số chưa phải phân cách công bố của vùng trời đang tập. */
    can_xac_nhan: boolean;
}

/** Một bài tập huấn luyện, dạng gọn cho danh sách chọn. */
export interface TrainingScenarioSummary {
    id: string;
    airport: string;
    name: { vi: string; en: string };
    summary: { vi: string; en: string };
    objectives: { vi: string[]; en: string[] };
    aircraft_count: number;
    centre: { lat: number; lon: number; fix: string };
    /**
     * Mọi lộ điểm bài tập nhắc tới, kèm toạ độ từ Phụ lục A V4.1.
     *
     * Trang hợp danh sách này vào nền hải đồ của buồng ra-đa. Không hợp thì
     * phần lớn lộ điểm của bài tập KHÔNG hiện trên màn hình, vì nguồn nền hải
     * đồ (`/api/airports/VVLT/waypoints`) chỉ phủ một phần nhỏ trong số đó.
     */
    fixes: Array<{ name: string; lat: number; lon: number }>;
    separation: TrainingSeparation;
    /** Khối nguồn dữ liệu, cấu trúc tự do theo từng bài tập. */
    source: Record<string, unknown>;
}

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
        /** Bài tập đang chạy; `null` khi phiên dựng bằng bộ tàu bay rời rạc. */
        scenario: TrainingScenarioSummary | null;
    };
    separation: TrainingSeparation;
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
    /** Tốc độ leo/hạ, ft/phút. `null` khi engine chưa phát. */
    vertical_speed_fpm: number | null;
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
    /** Cặp xung đột do máy chủ dự báo, cặp gấp nhất lên đầu. */
    conflicts: RadarConflict[];
    separation: TrainingSeparation;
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

    /** Tàu bay đang có trong phiên huấn luyện, kèm cặp xung đột dự báo. */
    traffic: (): Promise<TrainingTraffic> => getJson('/api/training/traffic'),

    /**
     * Danh mục bài tập.
     *
     * `errors` liệt kê tệp bài tập không nạp được. Một tệp hỏng không làm trống
     * cả danh sách, nhưng cũng không được biến mất lặng lẽ.
     */
    scenarios: (): Promise<{ scenarios: TrainingScenarioSummary[]; errors: string[] }> =>
        getJson('/api/training/scenarios'),

    /**
     * Khởi node (nếu cần), mở kết nối, dựng kịch bản sạch chạy 1x, tạo tàu bay.
     *
     * Nêu `scenarioId` để dựng theo một **bài tập**; bỏ trống cả hai thì máy chủ
     * dùng bộ ba tàu bay mặc định đặt trên lộ điểm thật. Máy chủ TỪ CHỐI khi nêu
     * đồng thời cả bài tập lẫn danh sách tàu bay.
     */
    startSession: (
        options: { scenarioId?: string; aircraft?: TrainingAircraftSpec[] } = {}
    ): Promise<TrainingStatus & { started: boolean }> =>
        postJson('/api/training/session/start', {
            ...(options.scenarioId ? { scenario: options.scenarioId } : {}),
            ...(options.aircraft ? { aircraft: options.aircraft } : {}),
        }),

    /** Dừng phiên. `stopNode` = true thì dừng luôn tiến trình engine. */
    stopSession: (stopNode = false): Promise<TrainingStatus & { stopped: boolean }> =>
        postJson('/api/training/session/stop', { stop_node: stopNode }),

    /** Thêm tàu bay vào phiên đang chạy. */
    addAircraft: (aircraft: TrainingAircraftSpec[]): Promise<{ results: Array<{ command: string; success: boolean }> }> =>
        postJson('/api/training/aircraft', { aircraft }),

    /** Hiểu câu huấn lệnh gõ tay. KHÔNG gửi lệnh tới engine. */
    parseClearance: (text: string): Promise<NluOutcome> =>
        postJson('/api/training/clearance/parse', { text }),

    /**
     * Phiên âm đoạn thu rồi hiểu câu NÓI. KHÔNG gửi lệnh tới engine.
     *
     * Đi tới `/api/training/clearance/listen` chứ KHÔNG phải `/api/nlu/listen`:
     * route kia phân tích trên ảnh chụp tàu bay của node FTS, còn buồng tập
     * chạy trên node riêng. Gọi nhầm thì phiên âm vẫn đúng nhưng mọi số hiệu
     * đều "không tìm thấy tàu bay".
     *
     * Gửi `multipart/form-data` — âm thanh là nhị phân, nhét qua JSON dạng
     * base64 chỉ phình 33 % vô ích. KHÔNG tự đặt `Content-Type`: trình duyệt
     * phải tự sinh ranh giới multipart, đặt tay là hỏng.
     */
    listenClearance: async (audio: Blob): Promise<NluOutcome & { transcript?: NluTranscript }> => {
        const form = new FormData();
        form.append('audio', audio, 'clearance.webm');
        const res = await fetch('/api/training/clearance/listen', {
            method: 'POST',
            body: form,
        });
        if (!res.ok) throw await readError(res);
        return res.json();
    },

    /** Phát huấn lệnh đã được đọc lại và xác nhận. */
    confirmClearance: (intents: NluIntent[], confirmationToken: string): Promise<NluConfirmResult> =>
        postJson('/api/training/clearance/confirm', {
            intents,
            confirmation_token: confirmationToken,
            readback_confirmed: true,
        }),
};
