import React, { useCallback, useEffect, useRef, useState } from 'react';
import { useI18n } from '../../i18n';
import { logger } from '../../utils/Logger';
import { PushToTalkRecorder, RecorderError } from '../../ui/voice/PushToTalkRecorder';
import { NluOutcome, NluTranscript, TrainingApiError, trainingApi } from '../../services/trainingApi';

/**
 * Nút **bấm-để-nói** cho buồng Huấn luyện ATC.
 *
 * ## Vì sao nói lại là phần cốt lõi, không phải tiện ích
 *
 * Kiểm soát viên thật phát huấn lệnh bằng MIỆNG trên tần số, dưới sức ép thời
 * gian, và phải phát âm đúng thoại ICAO. Một buồng tập chỉ cho GÕ thì luyện
 * được phần quyết định nhưng bỏ mất phần thực hiện — mà phần thực hiện mới là
 * chỗ học viên mới hay hỏng: nói nuốt chữ, đọc số sai, quên số hiệu.
 *
 * ## Nói KHÔNG rút ngắn đường kiểm chứng
 *
 * Nút này chỉ sinh ra một `NluOutcome`, rồi đưa lên cho `ClearanceComposer` xử
 * lý TIẾP y hệt câu gõ tay: vẫn phải xem hiểu thành lệnh gì, vẫn phải đọc
 * readback, vẫn phải bấm xác nhận mới có lệnh tới engine. Giọng nói là một
 * NGUỒN VĂN BẢN khác, không phải một đường tắt.
 *
 * ## Hiện bản phiên âm, không chỉ hiện kết quả hiểu
 *
 * "Máy nghe nhầm chữ" và "học viên nói sai cú pháp" là hai lỗi khác hẳn nhau,
 * mà nhìn vào readback thì không phân biệt được. Nên chuỗi máy nghe ra luôn
 * hiện cạnh kết quả, kèm độ tin cậy.
 *
 * ## Giữ nút để nói, nhả ra là gửi
 *
 * Giống bấm PTT thật. Hỗ trợ chuột, cảm ứng và bàn phím (Space/Enter) — bàn
 * phím là bắt buộc, không phải phần thêm: học viên khuyết tật vận động vẫn phải
 * dùng được, và `onKeyDown` lặp lại khi giữ phím nên phải chặn `repeat`.
 */

interface Props {
    /** Không có kết nối tới node tập thì không cho nói. */
    connected: boolean;
    /** Có kết quả hiểu được — đưa lên để hiện trong khối duyệt chung. */
    onOutcome: (outcome: NluOutcome, transcript: NluTranscript | null) => void;
    /** Đang bận ở bước khác (đang gửi lệnh chẳng hạn). */
    busy?: boolean;
}

type Trang_thai = 'san_sang' | 'dang_mo_micro' | 'dang_thu' | 'dang_nghe' | 'khong_dung_duoc';

export const VoiceClearanceButton: React.FC<Props> = ({ connected, onOutcome, busy = false }) => {
    const { t } = useI18n();
    const bo_thu = useRef<PushToTalkRecorder | null>(null);
    const [trang_thai, setTrangThai] = useState<Trang_thai>(
        PushToTalkRecorder.isSupported() ? 'san_sang' : 'khong_dung_duoc'
    );
    const [loi, setLoi] = useState<string | null>(null);
    const [phien_am, setPhienAm] = useState<NluTranscript | null>(null);

    // Một bộ thu cho cả vòng đời component: `getUserMedia` mất vài trăm mili
    // giây và trên vài máy còn kêu "tạch", nên mở một lần rồi dùng lại.
    if (bo_thu.current === null && trang_thai !== 'khong_dung_duoc') {
        bo_thu.current = new PushToTalkRecorder();
    }

    // Nhả luồng micro khi rời trang. Không nhả thì đèn micro của trình duyệt
    // sáng mãi, và người dùng có lý do chính đáng để nghi ngờ phần mềm.
    useEffect(() => () => bo_thu.current?.release(), []);

    const bat_dau = useCallback(async () => {
        const r = bo_thu.current;
        if (!r || !connected || busy || trang_thai === 'dang_thu' || trang_thai === 'dang_nghe') {
            return;
        }
        setLoi(null);
        setTrangThai('dang_mo_micro');
        try {
            await r.start();
            setTrangThai('dang_thu');
        } catch (e) {
            setTrangThai(e instanceof RecorderError && e.code === 'unsupported'
                ? 'khong_dung_duoc'
                : 'san_sang');
            setLoi(e instanceof Error ? e.message : String(e));
        }
    }, [connected, busy, trang_thai]);

    const ket_thuc = useCallback(async () => {
        const r = bo_thu.current;
        if (!r || !r.recording) return;
        setTrangThai('dang_nghe');
        try {
            const { blob, durationMs } = await r.stop();
            logger.debug('VoiceClearanceButton', `thu ${durationMs} ms, ${blob.size} byte`);
            const ket_qua = await trainingApi.listenClearance(blob);
            const tr = ket_qua.transcript ?? null;
            setPhienAm(tr);
            onOutcome(ket_qua, tr);
            setTrangThai('san_sang');
        } catch (e) {
            // Bấm nhầm rồi nhả ngay (`too_short`) KHÔNG phải lỗi — đừng hiện
            // chữ đỏ cho một thao tác mà người dùng vốn đã biết là hụt.
            if (e instanceof RecorderError && e.code === 'too_short') {
                setLoi(t('training.voice.tooShort'));
            } else if (e instanceof TrainingApiError) {
                setLoi(e.message);
            } else {
                setLoi(e instanceof Error ? e.message : String(e));
            }
            setTrangThai('san_sang');
        }
    }, [onOutcome, t]);

    if (trang_thai === 'khong_dung_duoc') {
        return (
            <p className="voice-ptt__unavailable" role="status">
                {t('training.voice.unsupported')}
            </p>
        );
    }

    const dang_ban = trang_thai === 'dang_mo_micro' || trang_thai === 'dang_nghe';
    const khoa = !connected || busy || dang_ban;
    const nhan =
        trang_thai === 'dang_thu' ? t('training.voice.releaseToSend')
        : trang_thai === 'dang_nghe' ? t('training.voice.transcribing')
        : trang_thai === 'dang_mo_micro' ? t('training.voice.openingMic')
        : t('training.voice.holdToTalk');

    return (
        <div className="voice-ptt">
            <button
                type="button"
                className={`voice-ptt__button${trang_thai === 'dang_thu' ? ' is-recording' : ''}`}
                disabled={khoa}
                aria-pressed={trang_thai === 'dang_thu'}
                onMouseDown={bat_dau}
                onMouseUp={ket_thuc}
                // Rê chuột ra ngoài rồi mới nhả thì `onMouseUp` không bắn. Không
                // xử lý thì bộ thu kẹt ở trạng thái đang thu cho tới khi tự dừng
                // sau 25 giây.
                onMouseLeave={ket_thuc}
                onTouchStart={e => { e.preventDefault(); void bat_dau(); }}
                onTouchEnd={e => { e.preventDefault(); void ket_thuc(); }}
                onKeyDown={e => {
                    // `repeat` = phím đang được giữ và hệ điều hành bắn lại.
                    // Không chặn thì mỗi lần lặp là một lần gọi `start()`.
                    if ((e.key === ' ' || e.key === 'Enter') && !e.repeat) {
                        e.preventDefault();
                        void bat_dau();
                    }
                }}
                onKeyUp={e => {
                    if (e.key === ' ' || e.key === 'Enter') {
                        e.preventDefault();
                        void ket_thuc();
                    }
                }}
            >
                <i
                    className={`fa-solid ${trang_thai === 'dang_thu' ? 'fa-circle' : 'fa-microphone'}`}
                    aria-hidden="true"
                />
                {nhan}
            </button>

            {phien_am && (
                <p className="voice-ptt__transcript">
                    <span className="voice-ptt__transcript-label">
                        {t('training.voice.heard')}
                    </span>{' '}
                    <q>{phien_am.text}</q>{' '}
                    <span className="voice-ptt__confidence">
                        {t('training.voice.confidence').replace(
                            '{pct}',
                            String(Math.round((phien_am.confidence ?? 0) * 100))
                        )}
                    </span>
                </p>
            )}

            {loi && (
                <p className="voice-ptt__error" role="alert">
                    {loi}
                </p>
            )}
        </div>
    );
};

export default VoiceClearanceButton;
