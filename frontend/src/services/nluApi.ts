/**
 * Lớp gọi API cho huấn lệnh bằng ngôn ngữ tự nhiên (`WebATM/nlu/` + `WebATM/stt/`).
 *
 * Luồng cố định **hai bước**, không rút gọn được:
 *
 *   1. `listen()` (nói) hoặc `parse()` (gõ)  → máy chủ hiểu câu, kiểm chứng,
 *      trả readback + `confirmation_token`. **Chưa có lệnh nào tới engine.**
 *   2. `confirm()` → gửi lại *ý định* kèm phiếu; máy chủ kiểm chứng LẠI trên
 *      trạng thái phiên hiện tại rồi mới phát lệnh.
 *
 * Vì sao bước 2 gửi lại `intents` chứ không gửi chuỗi lệnh: máy chủ cố ý không
 * tin chuỗi lệnh do client dựng. Client chỉ chuyển nguyên `intent` đã nhận được
 * ở bước 1 — sửa một chữ trong đó là phiếu HMAC hết khớp và bị từ chối.
 *
 * Mọi lệnh gọi dùng URL dạng chuỗi bắt đầu bằng `/api` để bộ chặn fetch trong
 * `auth/AuthProvider.tsx` tự gắn `Authorization: Bearer <token>`.
 */

export type NluStatus = 'ok' | 'ambiguous' | 'rejected' | 'unparsed';

export interface NluIssue {
    code: string;
    message: string;
    severity: 'error' | 'warning';
    field: string | null;
}

export interface NluIntent {
    verb: string;
    callsign: string;
    params: Record<string, unknown>;
    raw_text: string;
    source: string;
    confidence: number;
    notes: string[];
}

export interface NluCommand {
    intent: NluIntent;
    /**
     * Chuỗi lệnh engine sẽ phát. `null` có HAI nghĩa khác hẳn nhau, phân biệt
     * bằng `ok`/`advisory`: lệnh bị lớp kiểm chứng chặn (`ok = false`), hoặc
     * huấn lệnh hợp lệ nhưng cố ý không gửi gì (`advisory = true`, hiện chỉ có
     * chuyển tần số — engine không có khái niệm tần số).
     */
    engine_command: string | null;
    ok: boolean;
    /** Huấn lệnh chỉ GHI NHẬN, không có tác dụng nào lên tàu bay. */
    advisory?: boolean;
    issues: NluIssue[];
}

export interface NluReadback {
    text: string;
    warnings: string[];
}

export interface NluTranscript {
    text: string;
    confidence: number;
    duration_s: number;
    latency_s: number;
    realtime_factor: number;
    language: string;
    model: string;
    model_load_s: number;
}

export interface NluOutcome {
    status: NluStatus;
    text: string;
    source: string | null;
    requires_confirmation: boolean;
    commands: NluCommand[];
    readback: NluReadback | null;
    issues: NluIssue[];
    confirmation_token: string | null;
    expires_at?: number;
    /** Chỉ có ở `listen()`: phiên âm đã nghe được. */
    transcript?: NluTranscript;
}

export interface SttStatus {
    available: boolean;
    loaded: boolean;
    library_installed: boolean;
    model_downloaded: boolean;
    reason: string;
    hint: string;
    model_load_s: number;
    config: Record<string, unknown>;
}

export interface NluConfirmResult {
    sent: boolean;
    results: Array<{
        /** `null` với huấn lệnh chỉ ghi nhận — không có chuỗi lệnh nào được gửi. */
        command: string | null;
        success: boolean;
        advisory?: boolean;
        verb?: string;
    }>;
    readback: NluReadback | null;
    error?: string;
    issues?: NluIssue[];
}

/** Lỗi do máy chủ trả về, đã kèm lý do đọc được bằng tiếng Việt. */
export class NluApiError extends Error {
    constructor(
        message: string,
        public readonly status: number,
        public readonly code: string = '',
        public readonly hint: string = ''
    ) {
        super(message);
        this.name = 'NluApiError';
    }
}

async function readError(res: Response): Promise<NluApiError> {
    let body: any = {};
    try {
        body = await res.json();
    } catch {
        /* thân không phải JSON — giữ thông điệp mặc định bên dưới */
    }
    return new NluApiError(
        body.error || `Máy chủ trả mã ${res.status}.`,
        res.status,
        body.code || '',
        body.hint || ''
    );
}

export const nluApi = {
    /** Lớp giọng nói đã dùng được chưa (không nạp mô hình, không thu âm). */
    sttStatus: async (): Promise<SttStatus> => {
        const res = await fetch('/api/nlu/stt-status');
        if (!res.ok) throw await readError(res);
        return res.json();
    },

    /** Hiểu một câu huấn lệnh GÕ TAY. Không gửi lệnh tới engine. */
    parse: async (text: string): Promise<NluOutcome> => {
        const res = await fetch('/api/nlu/parse', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ text }),
        });
        if (!res.ok) throw await readError(res);
        return res.json();
    },

    /** Phiên âm tại chỗ rồi hiểu câu NÓI. Không gửi lệnh tới engine. */
    listen: async (audio: Blob): Promise<NluOutcome> => {
        const form = new FormData();
        // Tên tệp chỉ để máy chủ ghi nhật ký cho dễ đọc; định dạng thật được
        // suy ra từ nội dung gói chứ không từ phần mở rộng.
        form.append('audio', audio, 'clearance.webm');
        const res = await fetch('/api/nlu/listen', { method: 'POST', body: form });
        if (!res.ok) throw await readError(res);
        return res.json();
    },

    /** Gửi lệnh ĐÃ được người dùng đọc lại và xác nhận. */
    confirm: async (
        intents: NluIntent[],
        confirmationToken: string
    ): Promise<NluConfirmResult> => {
        const res = await fetch('/api/nlu/confirm', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                intents,
                confirmation_token: confirmationToken,
                readback_confirmed: true,
            }),
        });
        if (!res.ok) {
            // 409 = lệnh không còn hợp lệ ở thời điểm xác nhận (ví dụ tàu bay
            // đã biến mất). Thân vẫn là JSON có ích nên trả về thay vì ném.
            if (res.status === 409) return res.json();
            throw await readError(res);
        }
        return res.json();
    },
};
