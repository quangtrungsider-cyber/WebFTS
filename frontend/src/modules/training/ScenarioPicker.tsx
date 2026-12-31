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
 * ## Một mục tiêu hiện sẵn, phần còn lại gập lại
 *
 * Bản trước đổ hết ra màn hình: tóm tắt tình huống (456 ký tự) + cả 4 mục tiêu
 * (509 ký tự) + khối cảnh báo nguồn, tất cả trong một cột hẹp. Gần 1.000 ký tự
 * văn xuôi. Người dùng báo ngày 31/12/2026: *"nên cho vào một mục tiêu của kịch
 * bản chứ không list dài thế này"*.
 *
 * Một bức tường chữ không phải là "cung cấp đầy đủ thông tin" — nó là cách chắc
 * chắn khiến không ai đọc gì cả. Nay hiện **mục tiêu thứ nhất**, phần còn lại
 * nằm sau một nút gập ghi rõ còn bao nhiêu.
 *
 * KHÔNG cắt chữ nào khỏi tệp bài tập. Ba mục tiêu kia (giãn cách nối đuôi, hợp
 * nhánh tại LT754, giới hạn tốc độ công bố) vẫn là yêu cầu thật của bài; giấu
 * đi thì được, xoá đi thì không.
 *
 * ## Cảnh báo nguồn vẫn KHÔNG gập
 *
 * Mọi bài tập đợt này dựng trên dữ liệu phương thức **dự thảo** (lớp
 * PTB-CONCEPT-V4, Phụ lục A V4.1). Dòng cảnh báo phải nằm ngay cạnh nút dựng
 * phiên — đó là quyết định có lý do, không phải thừa. Nên ở đây chỉ rút nó
 * thành MỘT DÒNG, lý do đầy đủ nằm sau nút mở; bản thân cảnh báo thì luôn hiện.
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

    // Mục tiêu THỨ NHẤT hiện sẵn, phần sau gập lại. Lấy theo thứ tự tác giả đặt
    // trong tệp bài tập — không tự xếp lại theo độ dài hay từ khoá, vì "mục tiêu
    // nào quan trọng nhất" là việc của người soạn bài, không phải của giao diện.
    const muc_tieu = selected?.objectives[lang] ?? [];
    const dan_dau = muc_tieu[0] ?? '';
    const con_lai = muc_tieu.slice(1);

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
                    {dan_dau && <p className="scenario-picker__lead">{dan_dau}</p>}

                    {/* Gập phần còn lại. Nhãn ghi rõ CÒN BAO NHIÊU — một nút
                        "Chi tiết" trống rỗng không cho người đọc biết bên trong
                        là hai dòng hay hai trang, nên họ sẽ không bấm. */}
                    {(con_lai.length > 0 || selected.summary[lang]) && (
                        <details className="scenario-picker__more">
                            <summary>
                                {t('training.scenario.showMore').replace(
                                    '{n}',
                                    String(con_lai.length)
                                )}
                            </summary>
                            <p className="scenario-picker__summary">{selected.summary[lang]}</p>
                            {con_lai.length > 0 && (
                                // start={2}: đây là mục 2 trở đi của CÙNG danh
                                // sách, đánh số lại từ 1 sẽ thành hai bài khác nhau.
                                <ol className="scenario-picker__objectives" start={2}>
                                    {con_lai.map(line => (
                                        <li key={line}>{line}</li>
                                    ))}
                                </ol>
                            )}
                        </details>
                    )}

                    <p className="scenario-picker__meta">
                        {t('training.scenario.centre').replace('{fix}', selected.centre.fix)}
                        {' · '}
                        {t('training.scenario.separation')
                            .replace('{nm}', String(selected.separation.rpz_nm))
                            .replace('{ft}', String(selected.separation.hpz_ft))}
                    </p>

                    {Boolean(selected.source.can_xac_nhan) && (
                        <Alert tone="warning" title={t('training.scenario.unverified')}>
                            <details className="scenario-picker__why">
                                <summary>{t('training.scenario.whyUnverified')}</summary>
                                {String(selected.source.ly_do_can_xac_nhan ?? '')}
                            </details>
                        </Alert>
                    )}
                </div>
            )}
        </div>
    );
};

export default ScenarioPicker;
