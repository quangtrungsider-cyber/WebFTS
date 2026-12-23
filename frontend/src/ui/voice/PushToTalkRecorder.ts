/**
 * Thu âm kiểu BẤM-ĐỂ-NÓI bằng `MediaRecorder`.
 *
 * Cố ý tách khỏi panel giao diện: phần này chỉ lo micro và gói âm thanh, không
 * biết gì về huấn lệnh hay readback. Nhờ vậy panel chỉ còn việc hiển thị.
 *
 * Vài điểm đã cân nhắc:
 *
 * * **Giữ nguyên luồng micro giữa các lượt.** `getUserMedia` mất vài trăm mili
 *   giây và trên một số máy còn kêu "tạch" khi mở. Mở một lần rồi dùng lại cho
 *   mọi lượt bấm; chỉ đóng khi panel bị huỷ.
 * * **Không tự ý đổi định dạng.** Trình duyệt chọn WebM/Opus (Chrome/Edge) hay
 *   MP4/AAC (Safari) đều được — máy chủ giải mã bằng FFmpeg nên nhận cả hai.
 * * **Chặn đoạn thu quá ngắn.** Bấm nhầm rồi nhả ngay cho ra gói vài chục byte,
 *   phiên âm xong chỉ tổ hiện "không nghe được gì". Dưới `MIN_MS` thì báo luôn.
 */

import { logger } from '../../utils/Logger';

/** Dưới ngưỡng này coi như bấm nhầm, không gửi lên máy chủ. */
const MIN_MS = 350;

/** Tự dừng nếu người dùng giữ nút quá lâu (máy chủ cũng chặn ở 30 s). */
const MAX_MS = 25_000;

export interface RecordingResult {
    blob: Blob;
    mimeType: string;
    durationMs: number;
}

export class RecorderError extends Error {
    constructor(
        message: string,
        public readonly code:
            | 'unsupported'
            | 'denied'
            | 'no_device'
            | 'too_short'
            | 'empty'
            | 'failed'
    ) {
        super(message);
        this.name = 'RecorderError';
    }
}

export class PushToTalkRecorder {
    private stream: MediaStream | null = null;
    private recorder: MediaRecorder | null = null;
    private chunks: Blob[] = [];
    private startedAt = 0;
    private autoStopTimer: number | null = null;
    private stopResolver: ((result: RecordingResult) => void) | null = null;
    private stopRejecter: ((error: Error) => void) | null = null;

    /** Trình duyệt này có thu âm được không (HTTPS/localhost + có API). */
    public static isSupported(): boolean {
        return (
            typeof MediaRecorder !== 'undefined' &&
            typeof navigator !== 'undefined' &&
            !!navigator.mediaDevices?.getUserMedia
        );
    }

    public get recording(): boolean {
        return this.recorder?.state === 'recording';
    }

    /** Xin quyền micro (hoặc dùng lại luồng đã mở). */
    public async prepare(): Promise<void> {
        if (this.stream) return;
        if (!PushToTalkRecorder.isSupported()) {
            throw new RecorderError(
                'Trình duyệt này không hỗ trợ thu âm, hoặc trang không chạy trên' +
                    ' HTTPS/localhost nên bị chặn quyền micro.',
                'unsupported'
            );
        }
        try {
            this.stream = await navigator.mediaDevices.getUserMedia({
                audio: {
                    channelCount: 1,
                    echoCancellation: true,
                    noiseSuppression: true,
                    autoGainControl: true,
                },
            });
        } catch (error) {
            const name = (error as DOMException)?.name || '';
            if (name === 'NotAllowedError' || name === 'SecurityError') {
                throw new RecorderError(
                    'Trình duyệt đã chặn quyền dùng micro. Bấm biểu tượng khoá' +
                        ' trên thanh địa chỉ và cho phép micro cho trang này.',
                    'denied'
                );
            }
            if (name === 'NotFoundError' || name === 'OverconstrainedError') {
                throw new RecorderError(
                    'Không tìm thấy micro nào trên máy này.',
                    'no_device'
                );
            }
            throw new RecorderError(
                `Không mở được micro (${name || 'lỗi không rõ'}).`,
                'failed'
            );
        }
    }

    /** Bắt đầu thu. Gọi `stop()` để lấy gói âm thanh. */
    public async start(): Promise<void> {
        if (this.recording) return;
        await this.prepare();
        if (!this.stream) throw new RecorderError('Chưa mở được micro.', 'failed');

        this.chunks = [];
        this.recorder = new MediaRecorder(this.stream, this.recorderOptions());
        this.recorder.ondataavailable = (event) => {
            if (event.data && event.data.size > 0) this.chunks.push(event.data);
        };
        this.recorder.onerror = (event) => {
            logger.error('PushToTalkRecorder', 'MediaRecorder lỗi', event);
            this.stopRejecter?.(new RecorderError('Thu âm thất bại.', 'failed'));
            this.clearPromise();
        };
        this.recorder.onstop = () => this.settle();

        this.startedAt = performance.now();
        this.recorder.start();
        this.autoStopTimer = window.setTimeout(() => {
            if (this.recording) void this.stop();
        }, MAX_MS);
    }

    /** Dừng thu và trả về gói âm thanh đã ghép. */
    public stop(): Promise<RecordingResult> {
        if (!this.recorder || this.recorder.state === 'inactive') {
            return Promise.reject(new RecorderError('Chưa thu âm gì.', 'empty'));
        }
        return new Promise<RecordingResult>((resolve, reject) => {
            this.stopResolver = resolve;
            this.stopRejecter = reject;
            this.recorder?.stop();
        });
    }

    /** Huỷ lượt thu đang chạy, bỏ dữ liệu. */
    public cancel(): void {
        if (this.recorder && this.recorder.state !== 'inactive') {
            this.stopRejecter = null;
            this.stopResolver = null;
            this.recorder.stop();
        }
        this.chunks = [];
        this.clearTimer();
    }

    /** Đóng micro. Gọi khi panel bị huỷ. */
    public release(): void {
        this.cancel();
        this.stream?.getTracks().forEach((track) => track.stop());
        this.stream = null;
        this.recorder = null;
    }

    // -- nội bộ -------------------------------------------------------------
    private recorderOptions(): MediaRecorderOptions {
        // Opus ở 24 kbps đã thừa cho giọng nói; gói nhỏ thì tải lên nhanh hơn.
        const preferred = [
            'audio/webm;codecs=opus',
            'audio/webm',
            'audio/ogg;codecs=opus',
            'audio/mp4',
        ];
        for (const mimeType of preferred) {
            if (MediaRecorder.isTypeSupported?.(mimeType)) {
                return { mimeType, audioBitsPerSecond: 24_000 };
            }
        }
        return {}; // để trình duyệt tự chọn
    }

    private settle(): void {
        this.clearTimer();
        const durationMs = performance.now() - this.startedAt;
        const resolve = this.stopResolver;
        const reject = this.stopRejecter;
        this.clearPromise();
        if (!resolve || !reject) return; // bị `cancel()`

        const mimeType = this.recorder?.mimeType || 'audio/webm';
        const blob = new Blob(this.chunks, { type: mimeType });
        this.chunks = [];

        if (durationMs < MIN_MS) {
            reject(
                new RecorderError(
                    `Đoạn thu chỉ ${Math.round(durationMs)} ms — giữ nút cho tới` +
                        ' khi đọc dứt câu rồi hãy nhả.',
                    'too_short'
                )
            );
            return;
        }
        if (blob.size === 0) {
            reject(
                new RecorderError(
                    'Micro không trả về dữ liệu nào. Kiểm tra thiết bị thu âm' +
                        ' đang được chọn trong hệ điều hành.',
                    'empty'
                )
            );
            return;
        }
        resolve({ blob, mimeType, durationMs });
    }

    private clearPromise(): void {
        this.stopResolver = null;
        this.stopRejecter = null;
    }

    private clearTimer(): void {
        if (this.autoStopTimer !== null) {
            window.clearTimeout(this.autoStopTimer);
            this.autoStopTimer = null;
        }
    }
}
