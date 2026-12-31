import React, { useState } from 'react';
import { Alert, Button, Panel, StatusBadge } from '../../components/ui';
import { useI18n } from '../../i18n';
import {
    CLEARANCE_EXAMPLES,
    describeParams,
    isAdvisory,
} from '../../services/clearanceDisplay';
import {
    NluCommand,
    NluIssue,
    NluOutcome,
    TrainingApiError,
    trainingApi,
} from '../../services/trainingApi';
import { VoiceClearanceButton } from './VoiceClearanceButton';

/**
 * Ô nhập huấn lệnh + ba khối kết quả mà kiểm soát viên phải thấy trước khi dám
 * xác nhận:
 *
 *   (a) **hiểu thành lệnh gì** — kèm chuỗi lệnh engine sẽ phát;
 *   (b) **readback + cảnh báo** — câu đọc lên tần số (tiếng Anh, thoại ICAO) và
 *       hậu quả khai thác (tiếng Việt); hai thứ cố ý khác ngôn ngữ, xem
 *       `WebATM/nlu/README.md`;
 *   (c) **Xác nhận / Huỷ**.
 *
 * Nút Xác nhận chỉ bật khi máy chủ đã cấp phiếu. Không có phiếu nghĩa là câu
 * chưa qua lớp kiểm chứng, và lúc đó bấm được nút là một lỗi an toàn chứ không
 * phải bất tiện.
 *
 * Nhập được bằng GÕ hoặc NÓI. Giọng nói chỉ là một nguồn văn bản khác: nó sinh
 * ra đúng một `NluOutcome` rồi đi vào cùng ba khối trên, vẫn phải đọc readback
 * và bấm xác nhận mới có lệnh tới engine. Không có đường tắt nào cho lối nói —
 * đó là điểm chính, không phải hạn chế tạm thời.
 */

interface Props {
    /** Có kết nối tới node huấn luyện không — không có thì khoá ô nhập. */
    connected: boolean;
    /** Số hiệu tàu bay đang có, để gợi ý nhanh. */
    callsigns: string[];
    /** Gọi sau khi phát lệnh thành công, để trang làm mới dữ liệu bản đồ. */
    onSent?: () => void;
}

type Phase = 'idle' | 'parsing' | 'review' | 'sending' | 'sent';

const MAX_CHARS = 500;

export const ClearanceComposer: React.FC<Props> = ({ connected, callsigns, onSent }) => {
    const { t } = useI18n();
    const [text, setText] = useState('');
    const [phase, setPhase] = useState<Phase>('idle');
    const [outcome, setOutcome] = useState<NluOutcome | null>(null);
    // `command` có thể là null: huấn lệnh chỉ GHI NHẬN (chuyển tần số) không
    // sinh chuỗi lệnh engine nào.
    const [sentResults, setSentResults] = useState<
        Array<{ command: string | null; success: boolean; advisory?: boolean; verb?: string }>
    >([]);
    const [error, setError] = useState<string | null>(null);

    const reset = () => {
        setPhase('idle');
        setOutcome(null);
        setSentResults([]);
        setError(null);
    };

    const handleParse = async () => {
        const trimmed = text.trim();
        if (!trimmed) return;
        setPhase('parsing');
        setError(null);
        setSentResults([]);
        try {
            const result = await trainingApi.parseClearance(trimmed);
            setOutcome(result);
            setPhase('review');
        } catch (exc) {
            setError(exc instanceof TrainingApiError ? exc.message : String(exc));
            setPhase('idle');
        }
    };

    /**
     * Kết quả từ lối NÓI đi vào đúng chỗ của lối gõ.
     *
     * Chép chuỗi máy nghe được vào ô nhập luôn: học viên thấy máy nghe nhầm thì
     * sửa vài chữ rồi bấm "Hiểu câu này" là xong, không phải nói lại cả câu.
     */
    const handleVoice = (result: NluOutcome, transcript: { text?: string } | null) => {
        setError(null);
        setSentResults([]);
        if (transcript?.text) setText(transcript.text.slice(0, MAX_CHARS));
        setOutcome(result);
        setPhase('review');
    };

    const handleConfirm = async () => {
        if (!outcome?.confirmation_token) return;
        setPhase('sending');
        setError(null);
        try {
            const result = await trainingApi.confirmClearance(
                outcome.commands.map(c => c.intent),
                outcome.confirmation_token
            );
            if (result.error) {
                // 409: lệnh không còn hợp lệ ở thời điểm xác nhận.
                setError(result.error);
                setPhase('review');
                return;
            }
            setSentResults(result.results || []);
            setPhase('sent');
            setText('');
            onSent?.();
        } catch (exc) {
            setError(exc instanceof TrainingApiError ? exc.message : String(exc));
            setPhase('review');
        }
    };

    const canConfirm = Boolean(outcome?.requires_confirmation && outcome?.confirmation_token);
    const sending = phase === 'sending';
    // Khối quyết định phải ở lại trong lúc đang gửi, nếu không nút biến mất
    // giữa chừng và người dùng không biết lệnh đã đi hay chưa.
    const showDecision = phase === 'review' || sending;

    return (
        <Panel
            title={t('training.clearance.title')}
            subtitle={t('training.clearance.subtitle')}
            icon="fa-tower-broadcast"
            className="training-composer"
        >
            {!connected && (
                <Alert tone="warning" title={t('training.clearance.offline')}>
                    {t('training.clearance.offlineHint')}
                </Alert>
            )}

            <div className="training-composer__input">
                <textarea
                    className="ui-textarea training-composer__textarea"
                    value={text}
                    maxLength={MAX_CHARS}
                    rows={2}
                    disabled={!connected || phase === 'parsing' || phase === 'sending'}
                    placeholder={t('training.clearance.placeholder')}
                    onChange={e => {
                        setText(e.target.value);
                        if (phase !== 'idle') reset();
                    }}
                    onKeyDown={e => {
                        // Enter để phân tích; Shift+Enter xuống dòng. Cố ý KHÔNG
                        // cho Enter phát lệnh thẳng: bước đọc lại là bắt buộc.
                        if (e.key === 'Enter' && !e.shiftKey) {
                            e.preventDefault();
                            void handleParse();
                        }
                    }}
                />
                <div className="training-composer__input-actions">
                    <Button
                        variant="primary"
                        icon="fa-magnifying-glass"
                        loading={phase === 'parsing'}
                        disabled={!connected || !text.trim()}
                        onClick={handleParse}
                    >
                        {t('training.clearance.parse')}
                    </Button>
                    <span className="training-composer__counter">
                        {text.length}/{MAX_CHARS}
                    </span>
                </div>

                {/* Nút nói nằm NGAY TRONG ô nhập, không phải một bảng riêng:
                    gõ và nói là hai cách làm cùng một việc, tách ra hai chỗ sẽ
                    thành hai tính năng trong đầu người dùng. */}
                <VoiceClearanceButton
                    connected={connected}
                    busy={phase === 'parsing' || sending}
                    onOutcome={handleVoice}
                />
            </div>

            {callsigns.length > 0 && (
                <div className="training-composer__hints">
                    <span className="training-composer__hints-label">
                        {t('training.clearance.callsignsInSession')}
                    </span>
                    {callsigns.map(callsign => (
                        <button
                            key={callsign}
                            type="button"
                            className="ui-btn ui-btn--sm ui-btn--ghost"
                            disabled={!connected}
                            onClick={() => setText(prev => (prev ? prev : `${callsign} `))}
                        >
                            {callsign}
                        </button>
                    ))}
                </div>
            )}

            {/* Gợi ý mẫu câu, mỗi nhóm huấn lệnh một câu. Không có danh sách này
                thì người dùng không có cách nào biết hệ thống nói được những gì —
                đặc biệt với các nhóm mới (tốc độ lên/xuống, điều kiện, tần số). */}
            <details className="training-composer__examples">
                <summary>{t('training.clearance.examples')}</summary>
                <ul className="training-composer__example-list">
                    {CLEARANCE_EXAMPLES.map(example => (
                        <li key={example.key}>
                            <button
                                type="button"
                                className="ui-btn ui-btn--sm ui-btn--ghost"
                                disabled={!connected}
                                title={t('training.clearance.examplesHint')}
                                onClick={() => {
                                    const prefix = text.trim() || callsigns[0] || '';
                                    setText(`${prefix} ${example.phrase}`.trim());
                                    if (phase !== 'idle') reset();
                                }}
                            >
                                {example.phrase}
                            </button>
                            <span className="training-composer__example-note">
                                {t(example.key)}
                            </span>
                        </li>
                    ))}
                </ul>
            </details>

            {error && (
                <Alert tone="danger" title={t('training.clearance.error')} onClose={() => setError(null)}>
                    {error}
                </Alert>
            )}

            {outcome && phase !== 'sent' && <OutcomeReview outcome={outcome} />}

            {phase === 'sent' && (
                <div className="training-composer__sent">
                    <Alert tone="success" title={t('training.clearance.sentTitle')}>
                        {t('training.clearance.sentHint')}
                    </Alert>
                    {sentResults.map((item, index) => (
                        <code
                            key={`${item.command ?? item.verb ?? 'ack'}-${index}`}
                            className="training-cmd__engine"
                        >
                            {item.command ?? t('training.params.advisory')}
                            {item.success ? '' : ` — ${t('training.clearance.sendFailed')}`}
                        </code>
                    ))}
                </div>
            )}

            {showDecision && (
                <div className="training-composer__decision">
                    <Button
                        variant="primary"
                        icon="fa-paper-plane"
                        disabled={!canConfirm}
                        loading={sending}
                        title={
                            canConfirm
                                ? t('training.clearance.confirmHint')
                                : t('training.clearance.confirmBlocked')
                        }
                        onClick={handleConfirm}
                    >
                        {t('training.clearance.confirm')}
                    </Button>
                    <Button variant="ghost" icon="fa-xmark" disabled={sending} onClick={reset}>
                        {t('training.clearance.cancel')}
                    </Button>
                </div>
            )}
        </Panel>
    );
};

// ---------------------------------------------------------------------------
// (a) hiểu thành lệnh gì + (b) readback & cảnh báo
// ---------------------------------------------------------------------------

const STATUS_TONE: Record<string, 'success' | 'warning' | 'danger' | 'neutral'> = {
    ok: 'success',
    ambiguous: 'warning',
    rejected: 'danger',
    unparsed: 'neutral',
};

const OutcomeReview: React.FC<{ outcome: NluOutcome }> = ({ outcome }) => {
    const { t } = useI18n();
    const issues = collectIssues(outcome);

    return (
        <div className="training-outcome">
            <div className="training-outcome__status">
                <StatusBadge
                    tone={STATUS_TONE[outcome.status] || 'neutral'}
                    label={t(`training.status.${outcome.status}`)}
                />
                {outcome.source && (
                    <span className="training-outcome__source">
                        {t(`training.source.${outcome.source}`)}
                    </span>
                )}
            </div>

            <section className="training-outcome__block">
                <h3 className="training-outcome__heading">{t('training.outcome.understood')}</h3>
                {outcome.commands.length === 0 ? (
                    <p className="training-outcome__empty">{t('training.outcome.noCommand')}</p>
                ) : (
                    outcome.commands.map((command, index) => (
                        <CommandRow key={`${command.intent.verb}-${index}`} command={command} />
                    ))
                )}
            </section>

            {outcome.readback && (
                <section className="training-outcome__block">
                    <h3 className="training-outcome__heading">{t('training.outcome.readback')}</h3>
                    <p className="training-readback">{outcome.readback.text}</p>
                    {outcome.readback.warnings.length > 0 && (
                        <ul className="training-warnings">
                            {outcome.readback.warnings.map(warning => (
                                <li key={warning}>{warning}</li>
                            ))}
                        </ul>
                    )}
                </section>
            )}

            {issues.length > 0 && (
                <section className="training-outcome__block">
                    <h3 className="training-outcome__heading">{t('training.outcome.blocked')}</h3>
                    <ul className="training-issues">
                        {issues.map(issue => (
                            <li key={`${issue.code}-${issue.message}`} title={issue.code}>
                                {issue.message}
                            </li>
                        ))}
                    </ul>
                </section>
            )}
        </div>
    );
};

const CommandRow: React.FC<{ command: NluCommand }> = ({ command }) => {
    const { t } = useI18n();
    return (
        <div className={`training-cmd ${command.ok ? 'training-cmd--ok' : 'training-cmd--bad'}`}>
            <div className="training-cmd__head">
                <span className="training-cmd__verb">{command.intent.verb}</span>
                <span className="training-cmd__callsign">{command.intent.callsign}</span>
                <span className="training-cmd__params">
                    {describeParams(command.intent.params, t)}
                </span>
            </div>
            {command.engine_command && (
                <code className="training-cmd__engine">{command.engine_command}</code>
            )}
            {/* Hợp lệ mà không có lệnh engine = huấn lệnh chỉ GHI NHẬN (chuyển
                tần số). Phải nói ra, nếu không ô trống trông như lệnh bị nuốt. */}
            {isAdvisory(command) && (
                <span className="training-cmd__advisory">{t('training.params.advisory')}</span>
            )}
        </div>
    );
};

/**
 * Gộp lý do bị chặn. Cảnh báo (`warning`) đã hiện ở khối readback nên ở đây chỉ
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
    outcome.commands.forEach(command =>
        command.issues.filter(i => i.severity === 'error').forEach(push)
    );
    return result;
}

export default ClearanceComposer;
