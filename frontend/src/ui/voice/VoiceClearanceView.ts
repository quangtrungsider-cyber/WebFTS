/**
 * Dựng phần hiển thị kết quả cho panel huấn lệnh bằng giọng nói.
 *
 * Tách khỏi `VoiceClearancePanel` để panel chỉ còn lo hành vi (thu âm, gọi API,
 * trạng thái nút) còn mô-đun này chỉ lo biến dữ liệu thành DOM.
 *
 * Bốn khối hiển thị bám đúng bốn thứ người dùng cần thấy trước khi dám xác nhận:
 *
 *   1. **Nghe được thành chữ gì** — để phát hiện ngay máy nghe nhầm số hiệu.
 *   2. **Hiểu thành huấn lệnh gì** — kèm chuỗi lệnh engine sẽ phát.
 *   3. **Readback + cảnh báo** — câu đọc lên tần số (tiếng Anh) và hậu quả
 *      (tiếng Việt); hai thứ này cố ý khác ngôn ngữ, xem `WebATM/nlu/README.md`.
 *   4. **Lý do bị chặn** — khi lớp kiểm chứng từ chối, luôn nói rõ vì sao.
 *
 * Mọi văn bản từ máy chủ đều đặt qua `textContent`, không bao giờ `innerHTML`.
 */

import { advisoryLabel, describeParams, isAdvisory } from '../../services/clearanceDisplay';
import type {
    NluCommand,
    NluConfirmResult,
    NluIssue,
    NluOutcome,
    NluTranscript,
} from '../../services/nluApi';

/** Nhãn tiếng Việt cho trạng thái tổng của một lượt phân tích. */
const STATUS_LABEL: Record<string, string> = {
    ok: 'Hiểu được — chờ xác nhận',
    ambiguous: 'Hiểu chưa chắc — cần nói rõ lại',
    rejected: 'Hiểu được nhưng bị lớp kiểm chứng từ chối',
    unparsed: 'Không hiểu được câu này',
};

export interface ViewElements {
    result: HTMLElement;
    statusBadge: HTMLElement;
    transcript: HTMLElement;
    transcriptMeta: HTMLElement;
    commands: HTMLElement;
    readbackBlock: HTMLElement;
    readback: HTMLElement;
    warnings: HTMLElement;
    issues: HTMLElement;
    confirmButton: HTMLButtonElement;
}

export class VoiceClearanceView {
    constructor(private readonly el: ViewElements) {}

    /** Xoá sạch kết quả cũ và ẩn khối hiển thị. */
    public clear(): void {
        this.el.result.style.display = 'none';
        this.el.transcript.textContent = '';
        this.el.transcriptMeta.textContent = '';
        this.el.commands.replaceChildren();
        this.el.readback.textContent = '';
        this.el.warnings.replaceChildren();
        this.el.issues.replaceChildren();
        this.el.statusBadge.textContent = '';
        this.el.statusBadge.className = 'voice-status-badge';
    }

    /** Hiện một lượt phân tích. Trả về true nếu có thể xác nhận & gửi. */
    public render(outcome: NluOutcome): boolean {
        this.clear();
        this.el.result.style.display = '';

        this.el.statusBadge.textContent = STATUS_LABEL[outcome.status] || outcome.status;
        this.el.statusBadge.classList.add(`voice-status-badge--${outcome.status}`);

        this.renderTranscript(outcome);
        this.renderCommands(outcome.commands);
        this.renderReadback(outcome);
        this.renderIssues(collectIssues(outcome));

        const canSend = outcome.requires_confirmation && !!outcome.confirmation_token;
        this.el.confirmButton.disabled = !canSend;
        this.el.confirmButton.title = canSend
            ? 'Gửi lệnh tới Vatm-Engine sau khi đã đọc lại'
            : 'Chỉ bật khi câu huấn lệnh được hiểu và qua lớp kiểm chứng';
        return canSend;
    }

    /** Hiện kết quả sau khi đã bấm xác nhận. */
    public renderSent(results: NluConfirmResult['results']): void {
        this.el.commands.replaceChildren();
        for (const item of results) {
            const row = document.createElement('div');
            row.className = `voice-command voice-command--${item.success ? 'sent' : 'failed'}`;
            if (item.command === null) {
                // Huấn lệnh chỉ GHI NHẬN: không có chuỗi lệnh nào được gửi, nên
                // không được hiện "đã gửi" — đó sẽ là báo cáo sai sự thật.
                row.append(text('span', `${item.verb || 'COM'} — ${advisoryLabel()}`, 'voice-advisory'));
            } else {
                const code = document.createElement('code');
                code.textContent = item.command;
                row.append(code, text('span', item.success ? ' đã gửi' : ' GỬI THẤT BẠI'));
            }
            this.el.commands.append(row);
        }
        this.el.confirmButton.disabled = true;
    }

    // -- từng khối ----------------------------------------------------------
    private renderTranscript(outcome: NluOutcome): void {
        const transcript = outcome.transcript;
        this.el.transcript.textContent = outcome.text || transcript?.text || '(trống)';
        if (transcript) {
            this.el.transcriptMeta.textContent = describeTranscript(transcript);
            this.el.transcriptMeta.classList.toggle(
                'voice-meta--low',
                transcript.confidence < 0.6
            );
        }
    }

    private renderCommands(commands: NluCommand[]): void {
        if (!commands.length) {
            this.el.commands.append(text('div', '— không rút được huấn lệnh nào —', 'voice-empty'));
            return;
        }
        for (const command of commands) {
            const row = document.createElement('div');
            row.className = `voice-command voice-command--${command.ok ? 'ok' : 'bad'}`;

            const head = document.createElement('div');
            head.className = 'voice-command-head';
            head.append(
                text('span', command.intent.verb, 'voice-verb'),
                text('span', command.intent.callsign, 'voice-callsign'),
                text('span', describeParams(command.intent.params), 'voice-params')
            );
            row.append(head);

            if (command.engine_command) {
                const code = document.createElement('code');
                code.className = 'voice-engine-command';
                code.textContent = command.engine_command;
                row.append(code);
            } else if (isAdvisory(command)) {
                // Hợp lệ nhưng cố ý không có lệnh engine (chuyển tần số). Không
                // nói ra thì ô trống trông y hệt lệnh bị nuốt mất.
                row.append(text('span', advisoryLabel(), 'voice-advisory'));
            }
            this.el.commands.append(row);
        }
    }

    private renderReadback(outcome: NluOutcome): void {
        const readback = outcome.readback;
        if (!readback) {
            this.el.readbackBlock.style.display = 'none';
            return;
        }
        this.el.readbackBlock.style.display = '';
        this.el.readback.textContent = readback.text;
        for (const warning of readback.warnings) {
            this.el.warnings.append(text('li', warning));
        }
    }

    private renderIssues(issues: NluIssue[]): void {
        for (const issue of issues) {
            const item = text('li', issue.message, `voice-issue--${issue.severity}`);
            item.title = issue.code;
            this.el.issues.append(item);
        }
    }
}

// ---------------------------------------------------------------------------
// Hàm phụ
// ---------------------------------------------------------------------------

function text(tag: string, content: string, className = ''): HTMLElement {
    const node = document.createElement(tag);
    node.textContent = content;
    if (className) node.className = className;
    return node;
}

/**
 * Gộp lý do từ chối. Cảnh báo (`warning`) đã nằm ở khối readback nên ở đây chỉ
 * lấy phần chưa hiện: lỗi của từng lệnh và lỗi ở mức cả câu.
 */
function collectIssues(outcome: NluOutcome): NluIssue[] {
    const seen = new Set<string>();
    const result: NluIssue[] = [];
    const push = (issue: NluIssue) => {
        const key = `${issue.code}|${issue.message}`;
        if (seen.has(key)) return;
        seen.add(key);
        result.push(issue);
    };
    outcome.issues.forEach(push);
    outcome.commands.forEach((command) =>
        command.issues.filter((i) => i.severity === 'error').forEach(push)
    );
    return result;
}

function describeTranscript(transcript: NluTranscript): string {
    const confidence = Math.round(transcript.confidence * 100);
    return (
        `độ tin cậy ${confidence}% · ${transcript.duration_s.toFixed(1)}s tiếng` +
        ` · phiên âm ${transcript.latency_s.toFixed(2)}s · mô hình ${transcript.model}`
    );
}
