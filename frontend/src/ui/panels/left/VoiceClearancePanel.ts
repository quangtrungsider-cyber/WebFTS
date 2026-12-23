/**
 * VoiceClearancePanel — nút BẤM-ĐỂ-NÓI cho huấn lệnh ATC.
 *
 * Panel này **không hiểu** huấn lệnh. Nó chỉ thu âm, gửi tới
 * `POST /api/nlu/listen` (phiên âm chạy tại chỗ trên máy chủ), rồi hiển thị
 * đúng ba thứ máy chủ trả về: nghe được thành chữ gì, hiểu thành huấn lệnh gì,
 * readback kèm cảnh báo. Toàn bộ phần hiểu/kiểm chứng nằm ở `WebATM/nlu/`.
 *
 * Nút "Xác nhận & gửi" gọi `POST /api/nlu/confirm` — mãi tới lúc đó mới có lệnh
 * nào tới Vatm-Engine. Không có đường tắt nào bỏ qua bước đọc lại.
 *
 * Giữ nút = đang thu (`mousedown` → `mouseup`). Nhả nút là gửi đi. Bàn phím:
 * giữ Space/Enter **khi nút đang được chọn** — cố ý không bắt phím toàn trang
 * để khỏi giành phím với các lối tắt sẵn có của màn hình bản đồ.
 */

import { BasePanel } from '../BasePanel';
import { PushToTalkRecorder, RecorderError } from '../../voice/PushToTalkRecorder';
import { VoiceClearanceView } from '../../voice/VoiceClearanceView';
import { nluApi, NluApiError, type NluOutcome } from '../../../services/nluApi';
import { logger } from '../../../utils/Logger';

type PanelState = 'checking' | 'ready' | 'recording' | 'thinking' | 'sending' | 'blocked';

export class VoiceClearancePanel extends BasePanel {
    private readonly recorder = new PushToTalkRecorder();
    private view: VoiceClearanceView | null = null;
    private outcome: NluOutcome | null = null;
    private state: PanelState = 'checking';
    private keyHeld = false;

    private pttButton: HTMLButtonElement | null = null;
    private pttLabel: HTMLElement | null = null;
    private statusLine: HTMLElement | null = null;
    private confirmButton: HTMLButtonElement | null = null;
    private cancelButton: HTMLButtonElement | null = null;

    constructor() {
        super('.voice-panel', 'voice-clearance-content');
    }

    protected onInit(): void {
        this.pttButton = this.getElementById('voice-ptt-btn') as HTMLButtonElement | null;
        this.pttLabel = this.getElementById('voice-ptt-label');
        this.statusLine = this.getElementById('voice-status');
        this.confirmButton = this.getElementById('voice-confirm-btn') as HTMLButtonElement | null;
        this.cancelButton = this.getElementById('voice-cancel-btn') as HTMLButtonElement | null;

        const result = this.getElementById('voice-result');
        const statusBadge = this.getElementById('voice-status-badge');
        const transcript = this.getElementById('voice-transcript');
        const transcriptMeta = this.getElementById('voice-transcript-meta');
        const commands = this.getElementById('voice-commands');
        const readbackBlock = this.getElementById('voice-readback-block');
        const readback = this.getElementById('voice-readback');
        const warnings = this.getElementById('voice-warnings');
        const issues = this.getElementById('voice-issues');

        if (
            !this.pttButton || !result || !statusBadge || !transcript || !transcriptMeta ||
            !commands || !readbackBlock || !readback || !warnings || !issues ||
            !this.confirmButton || !this.cancelButton
        ) {
            logger.warn('VoiceClearancePanel', 'Thiếu phần tử DOM, bỏ qua panel giọng nói');
            return;
        }

        this.view = new VoiceClearanceView({
            result, statusBadge, transcript, transcriptMeta, commands,
            readbackBlock, readback, warnings, issues,
            confirmButton: this.confirmButton,
        });
        this.view.clear();

        this.wireButtons();
        void this.checkAvailability();
    }

    public update(): void {
        /* Panel không phụ thuộc dòng dữ liệu mô phỏng: nó chỉ phản ứng khi người
           dùng bấm nút, nên không có gì phải cập nhật theo nhịp ACDATA. */
    }

    protected onDestroy(): void {
        this.recorder.release();
    }

    // -- nối sự kiện --------------------------------------------------------
    private wireButtons(): void {
        const button = this.pttButton;
        if (!button) return;

        this.addEventListener(button, 'mousedown', (event) => {
            if ((event as MouseEvent).button !== 0) return;
            event.preventDefault();
            void this.beginRecording();
        });
        // Bắt `mouseup` ở cấp tài liệu: người dùng hay rê chuột ra ngoài nút
        // trước khi nhả, nếu chỉ nghe trên nút thì lượt thu sẽ treo.
        const onMouseUp = () => {
            if (this.state === 'recording') void this.finishRecording();
        };
        document.addEventListener('mouseup', onMouseUp);
        this.eventListeners.push({
            element: document as unknown as HTMLElement,
            event: 'mouseup',
            handler: onMouseUp,
        });

        this.addEventListener(button, 'touchstart', (event) => {
            event.preventDefault();
            void this.beginRecording();
        });
        this.addEventListener(button, 'touchend', (event) => {
            event.preventDefault();
            if (this.state === 'recording') void this.finishRecording();
        });

        this.addEventListener(button, 'keydown', (event) => {
            const key = (event as KeyboardEvent).key;
            if (key !== ' ' && key !== 'Enter') return;
            event.preventDefault();
            if (this.keyHeld) return; // bỏ qua auto-repeat của bàn phím
            this.keyHeld = true;
            void this.beginRecording();
        });
        this.addEventListener(button, 'keyup', (event) => {
            const key = (event as KeyboardEvent).key;
            if (key !== ' ' && key !== 'Enter') return;
            event.preventDefault();
            this.keyHeld = false;
            if (this.state === 'recording') void this.finishRecording();
        });

        if (this.confirmButton) {
            this.addEventListener(this.confirmButton, 'click', () => void this.confirm());
        }
        if (this.cancelButton) {
            this.addEventListener(this.cancelButton, 'click', () => this.discard());
        }
    }

    // -- vòng đời một lượt nói ----------------------------------------------
    private async checkAvailability(): Promise<void> {
        if (!PushToTalkRecorder.isSupported()) {
            this.block(
                'Trình duyệt này không thu âm được (cần Chrome/Edge trên' +
                    ' HTTPS hoặc localhost).'
            );
            return;
        }
        try {
            const status = await nluApi.sttStatus();
            if (!status.available) {
                this.block(`${status.reason} ${status.hint}`.trim());
                return;
            }
            this.setState('ready');
            this.setStatus(
                `Sẵn sàng · mô hình ${status.config.model_size}` +
                    `/${status.config.compute_type}, ${status.config.cpu_threads} luồng CPU` +
                    (status.loaded ? ', đã nạp sẵn' : ', nạp ở lần nói đầu tiên'),
                'ok'
            );
        } catch (error) {
            const message =
                error instanceof NluApiError
                    ? `${error.message} ${error.hint}`.trim()
                    : 'Không hỏi được trạng thái lớp giọng nói.';
            this.block(message);
        }
    }

    private async beginRecording(): Promise<void> {
        if (this.state !== 'ready') return;
        try {
            this.setState('recording');
            this.setStatus('Đang nghe… nhả nút khi đọc xong.', 'busy');
            this.view?.clear();
            this.outcome = null;
            await this.recorder.start();
        } catch (error) {
            this.setState('ready');
            this.reportError(error);
        }
    }

    private async finishRecording(): Promise<void> {
        if (this.state !== 'recording') return;
        this.setState('thinking');
        this.setStatus('Đang phiên âm và kiểm chứng…', 'busy');
        try {
            const recording = await this.recorder.stop();
            logger.debug(
                'VoiceClearancePanel',
                `Đã thu ${Math.round(recording.durationMs)} ms,` +
                    ` ${recording.blob.size} byte, ${recording.mimeType}`
            );
            const outcome = await nluApi.listen(recording.blob);
            this.outcome = outcome;
            const canSend = this.view?.render(outcome) ?? false;
            this.setState('ready');
            this.setStatus(
                canSend
                    ? 'Đọc lại câu readback rồi bấm "Xác nhận & gửi".'
                    : 'Chưa gửi được — xem lý do bên dưới.',
                canSend ? 'ok' : 'warn'
            );
        } catch (error) {
            this.setState('ready');
            this.reportError(error);
        }
    }

    private async confirm(): Promise<void> {
        const outcome = this.outcome;
        if (!outcome?.confirmation_token || this.state === 'sending') return;
        this.setState('sending');
        this.setStatus('Đang gửi lệnh tới Vatm-Engine…', 'busy');
        try {
            const result = await nluApi.confirm(
                outcome.commands.map((command) => command.intent),
                outcome.confirmation_token
            );
            if (result.error) {
                // Máy chủ đã kiểm chứng lại trên trạng thái HIỆN TẠI và từ chối.
                this.setStatus(result.error, 'warn');
                if (result.issues?.length) {
                    this.view?.render({ ...outcome, issues: result.issues, requires_confirmation: false });
                }
            } else {
                this.view?.renderSent(result.results || []);
                this.setStatus(
                    result.sent ? 'Đã gửi lệnh.' : 'Có lệnh gửi không thành công.',
                    result.sent ? 'ok' : 'warn'
                );
                this.outcome = null;
            }
        } catch (error) {
            this.reportError(error);
        } finally {
            // Dù gửi được hay không, panel phải trở lại sẵn sàng cho lượt nói
            // sau; dòng trạng thái ở trên mới là nơi nói kết quả.
            this.setState('ready');
        }
    }

    private discard(): void {
        this.recorder.cancel();
        this.outcome = null;
        this.view?.clear();
        if (this.state !== 'blocked') this.setState('ready');
        this.setStatus('Đã huỷ. Bấm nút để nói lại.', 'ok');
    }

    // -- trạng thái hiển thị -------------------------------------------------
    private setState(state: PanelState): void {
        this.state = state;
        const button = this.pttButton;
        if (!button) return;
        button.disabled = state === 'blocked' || state === 'thinking' || state === 'sending';
        button.classList.toggle('voice-ptt-btn--recording', state === 'recording');
        if (this.pttLabel) {
            this.pttLabel.textContent = {
                checking: 'Đang kiểm tra…',
                ready: 'Bấm & giữ để nói',
                recording: 'Đang nghe — nhả để gửi',
                thinking: 'Đang phiên âm…',
                sending: 'Đang gửi…',
                blocked: 'Chưa dùng được',
            }[state];
        }
    }

    private setStatus(message: string, tone: 'ok' | 'warn' | 'busy' | 'error'): void {
        if (!this.statusLine) return;
        this.statusLine.textContent = message;
        this.statusLine.className = `voice-status voice-status--${tone}`;
    }

    private block(reason: string): void {
        this.setState('blocked');
        this.setStatus(reason, 'error');
        logger.warn('VoiceClearancePanel', `Lớp giọng nói chưa dùng được: ${reason}`);
    }

    private reportError(error: unknown): void {
        if (error instanceof RecorderError) {
            this.setStatus(error.message, error.code === 'too_short' ? 'warn' : 'error');
            return;
        }
        if (error instanceof NluApiError) {
            this.setStatus(`${error.message} ${error.hint}`.trim(), 'error');
            return;
        }
        logger.error('VoiceClearancePanel', 'Lỗi không lường trước', error);
        this.setStatus('Có lỗi không lường trước; xem console trình duyệt.', 'error');
    }
}
