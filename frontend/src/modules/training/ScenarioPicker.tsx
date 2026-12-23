import React from 'react';
import { Alert } from '../../components/ui';
import { useI18n } from '../../i18n';
import type { TrainingScenarioSummary } from '../../services/trainingApi';

/**
 * Chọn **bài tập** trước khi dựng phiên.
 *
 * Danh sách đến từ `GET /api/training/scenarios`, tức là từ các tệp JSON trong
 * `WebATM/training/scenarios/`. Thêm bài tập mới là thêm một tệp, không sửa mã
 * — kể cả mã của thành phần này.
 *
 * ## Mục tiêu và nguồn dữ liệu hiện ngay, không giấu sau nút "chi tiết"
 *
 * Học viên phải biết mình đang được yêu cầu làm gì *trước khi* tàu bay xuất
 * hiện, chứ không phải đoán từ hình trên màn hình. Và vì mọi bài tập của đợt
 * này đều dựng trên dữ liệu phương thức **dự thảo** (lớp PTB-CONCEPT-V4, Phụ
 * lục A V4.1), cảnh báo `can_xac_nhan` phải nằm ngay cạnh nút dựng phiên chứ
 * không nằm trong một tệp tài liệu nào đó.
 *
 * Khoá `vi`/`en` lấy theo ngôn ngữ giao diện đang chọn; tên lộ điểm, tên phương
 * thức và số hiệu tàu bay thì không dịch — chúng là định danh.
 */

interface Props {
    scenarios: TrainingScenarioSummary[];
    /** Tệp bài tập không nạp được, kèm lý do. */
    errors: string[];
    selectedId: string | null;
    disabled: boolean;
    onSelect: (id: string | null) => void;
}

export const ScenarioPicker: React.FC<Props> = ({
    scenarios,
    errors,
    selectedId,
    disabled,
    onSelect,
}) => {
    const { t, language } = useI18n();
    const lang = language === 'en' ? 'en' : 'vi';
    const selected = scenarios.find(s => s.id === selectedId) ?? null;

    return (
        <div className="scenario-picker">
            <label className="scenario-picker__field">
                <span className="scenario-picker__label">{t('training.scenario.label')}</span>
                <select
                    value={selectedId ?? ''}
                    disabled={disabled}
                    onChange={e => onSelect(e.target.value || null)}
                >
                    <option value="">{t('training.scenario.none')}</option>
                    {scenarios.map(item => (
                        <option key={item.id} value={item.id}>
                            {item.airport} — {item.name[lang]} ({item.aircraft_count})
                        </option>
                    ))}
                </select>
            </label>

            {errors.length > 0 && (
                <Alert tone="warning" title={t('training.scenario.loadFailed')}>
                    <ul>
                        {errors.map(message => (
                            <li key={message}>{message}</li>
                        ))}
                    </ul>
                </Alert>
            )}

            {selected === null ? (
                <p className="scenario-picker__hint">{t('training.scenario.noneHint')}</p>
            ) : (
                <div className="scenario-picker__detail">
                    <p className="scenario-picker__summary">{selected.summary[lang]}</p>

                    <p className="scenario-picker__objectives-title">
                        {t('training.scenario.objectives')}
                    </p>
                    <ol className="scenario-picker__objectives">
                        {selected.objectives[lang].map(line => (
                            <li key={line}>{line}</li>
                        ))}
                    </ol>

                    <p className="scenario-picker__meta">
                        {t('training.scenario.centre').replace('{fix}', selected.centre.fix)}
                        {' · '}
                        {t('training.scenario.separation')
                            .replace('{nm}', String(selected.separation.rpz_nm))
                            .replace('{ft}', String(selected.separation.hpz_ft))}
                    </p>

                    {Boolean(selected.source.can_xac_nhan) && (
                        <Alert tone="warning" title={t('training.scenario.unverified')}>
                            {String(selected.source.ly_do_can_xac_nhan ?? '')}
                        </Alert>
                    )}
                </div>
            )}
        </div>
    );
};

export default ScenarioPicker;
