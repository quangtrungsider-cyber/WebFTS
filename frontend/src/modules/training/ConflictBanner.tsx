import React from 'react';
import { useI18n } from '../../i18n';
import type { TrainingSeparation } from '../../services/trainingApi';
import type { RadarConflict } from '../../ui/radar/TrafficSource';

/**
 * Băng cảnh báo xung đột trên đầu màn hình ra-đa.
 *
 * Hiện mỗi cặp một dòng: hai số hiệu, cự ly tại điểm tiếp cận gần nhất và **đếm
 * ngược** tới lúc tới đó. Bấm vào dòng thì chọn tàu bay thứ nhất của cặp, để
 * người dùng đi thẳng từ cảnh báo sang ô nhập huấn lệnh.
 *
 * ## Vì sao băng này nói cả ngưỡng phân cách và lai lịch của nó
 *
 * Một cảnh báo "xung đột" chỉ có nghĩa khi biết nó so với ngưỡng nào. Ngưỡng
 * đang dùng là **mặc định của engine** (5 NM / 1000 ft / 300 s đọc từ
 * `FTS Server/settings.cfg`) chứ chưa phải phân cách ra-đa công bố cho TMA Long
 * Thành — Tân Sơn Nhất; xem `WebATM/training/separation.py`. Giấu chuyện đó đi
 * thì người dùng sẽ đọc con số này như một kết luận tuân thủ, mà nó không phải.
 * Vì vậy khi `can_xac_nhan` bật thì băng kèm luôn một dòng nói rõ.
 *
 * Không hiện gì khi không có cặp nào — băng trống nằm chiếm chỗ trên màn hình
 * điều hành là chỗ mà mắt sẽ học cách bỏ qua.
 */

interface Props {
    conflicts: RadarConflict[];
    separation: TrainingSeparation | null;
    onSelect: (callsign: string) => void;
}

/** Số lượng cặp hiện tối đa; còn lại gộp thành một dòng "và N cặp nữa". */
const MAX_ROWS = 3;

export const ConflictBanner: React.FC<Props> = ({ conflicts, separation, onSelect }) => {
    const { t } = useI18n();
    if (conflicts.length === 0) return null;

    const shown = conflicts.slice(0, MAX_ROWS);
    const hidden = conflicts.length - shown.length;
    const worst = conflicts[0];

    return (
        <div
            className={`conflict-banner${worst.is_violation ? ' is-violation' : ''}`}
            role="alert"
        >
            <div className="conflict-banner__title">
                <i className="fa-solid fa-triangle-exclamation" aria-hidden="true" />
                <span>
                    {worst.is_violation
                        ? t('training.conflict.violationTitle')
                        : t('training.conflict.predictedTitle')}
                </span>
                {separation && (
                    <span className="conflict-banner__standard">
                        {t('training.conflict.standard')
                            .replace('{nm}', String(separation.rpz_nm))
                            .replace('{ft}', String(separation.hpz_ft))}
                    </span>
                )}
            </div>

            <ul className="conflict-banner__list">
                {shown.map(conflict => (
                    <li key={`${conflict.first}-${conflict.second}`}>
                        <button type="button" onClick={() => onSelect(conflict.first)}>
                            <strong>
                                {conflict.first} / {conflict.second}
                            </strong>
                            <span>
                                {conflict.is_violation
                                    ? t('training.conflict.now')
                                          .replace('{nm}', conflict.distance_nm.toFixed(1))
                                          .replace('{ft}', String(Math.round(conflict.vertical_sep_ft)))
                                    : t('training.conflict.cpa')
                                          .replace('{nm}', conflict.dcpa_nm.toFixed(1))
                                          .replace('{s}', String(Math.round(conflict.tcpa_s)))}
                            </span>
                        </button>
                    </li>
                ))}
                {hidden > 0 && (
                    <li className="conflict-banner__more">
                        {t('training.conflict.more').replace('{n}', String(hidden))}
                    </li>
                )}
            </ul>

            {separation?.can_xac_nhan && (
                <p className="conflict-banner__caveat">
                    {t('training.conflict.unverified')}
                    <span title={separation.source}> {separation.note}</span>
                </p>
            )}
        </div>
    );
};

export default ConflictBanner;
