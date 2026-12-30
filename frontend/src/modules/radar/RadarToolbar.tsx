import React, { useState } from 'react';
import { useI18n } from '../../i18n';
import type { RadarScopeOptions } from '../../ui/radar/RadarTheme';

/**
 * Thanh bật/tắt lớp của buồng ra-đa.
 *
 * Tách khỏi `RadarScopeView` vì sau khi màn hình thành buồng tổng hợp thì số lớp
 * bật/tắt được tăng từ 4 lên 8, và nhét cả vào component kia sẽ biến nó thành một
 * tệp mà phần lớn là JSX của nút bấm — đúng kiểu phình ra mà quy ước 500 dòng của
 * dự án sinh ra để chặn.
 *
 * Chia hai nhóm có lý do nghiệp vụ, không phải để cho đẹp:
 *
 *   * **Vệt** — thứ thay đổi mỗi giây. Kiểm soát viên bật/tắt theo tình huống.
 *   * **Nền hải đồ** — thứ đứng yên. Bật/tắt theo loại công việc, hiếm khi đụng
 *     giữa chừng.
 *
 * Nhóm nền hải đồ bị VÔ HIỆU HOÁ khi chưa nạp được dữ liệu dẫn đường, thay vì cứ
 * cho bấm rồi không hiện gì: một công tắc bật mà màn hình không đổi là cách nhanh
 * nhất khiến người dùng tin rằng màn hình hỏng.
 *
 * ## Vì sao thanh này GẬP LẠI, và mặc định đóng
 *
 * Nó là bảng nổi `position: absolute` đè lên chính màn hình ra-đa. Hai hàng nút
 * trải ngang giữa phía trên chiếm một dải lớn của vùng cần nhìn — và nghịch lý là
 * bảng điều khiển *hiển thị* lại chính là thứ che *nội dung hiển thị*. Người dùng
 * báo đúng điều này ngày 30/12/2026.
 *
 * Nên ở trạng thái thường chỉ còn một nút nhỏ ở góc. Đây là bảng ĐẶT MỘT LẦN —
 * kiểm soát viên chọn lớp lúc đầu ca rồi hiếm khi đụng lại — nên chi phí "bấm
 * thêm một lần để mở" là rẻ, còn chi phí "che màn hình suốt ca trực" thì không.
 * Lựa chọn lớp nay cũng được nhớ qua các lần mở trang (`RadarScopeView`), nên
 * càng ít lý do để bảng này nằm chờ sẵn.
 *
 * Nút toàn màn hình KHÔNG nằm trong phần gập: nó là thao tác lặp lại nhiều lần
 * trong một ca, giấu đi là bắt người dùng bấm hai lần cho một việc thường xuyên.
 */

/** Phần tuỳ chọn mà thanh công cụ này điều khiển. */
export type RadarViewOptions = Pick<
    RadarScopeOptions,
    | 'showLabels'
    | 'showSpeedVector'
    | 'showHistoryTrail'
    | 'showConflictPairs'
    | 'showRangeRings'
    | 'showCompassRose'
    | 'showNavFixes'
    | 'showNavAirports'
    | 'showSectorBoundaries'
    | 'speedVectorMinutes'
>;

/** Khoá bật/tắt (bỏ `speedVectorMinutes` vốn là số, không phải công tắc). */
export type RadarToggleKey = {
    [K in keyof RadarViewOptions]: RadarViewOptions[K] extends boolean ? K : never;
}[keyof RadarViewOptions];

interface Props {
    options: RadarViewOptions;
    onToggle: (key: RadarToggleKey) => void;
    onSpeedVectorMinutes: (minutes: number) => void;
    onRecentre: () => void;
    /** Nền hải đồ đã có dữ liệu chưa — chưa có thì khoá nhóm nút tương ứng. */
    navChartReady: boolean;
    /**
     * Bật/tắt toàn màn hình. Bỏ trống thì KHÔNG hiện nút — trang nào không dựng
     * được bố cục toàn màn hình thì đừng mời người dùng bấm.
     */
    onToggleFullscreen?: () => void;
    fullscreenActive?: boolean;
}

const VECTOR_MINUTE_OPTIONS = [1, 2, 3, 5];

/** Mọi công tắc lớp, theo đúng thứ tự hiện trên thanh. Dùng để đếm lớp đang bật. */
const TOGGLE_KEYS: RadarToggleKey[] = [
    'showLabels',
    'showSpeedVector',
    'showHistoryTrail',
    'showConflictPairs',
    'showRangeRings',
    'showCompassRose',
    'showNavFixes',
    'showNavAirports',
    'showSectorBoundaries',
];

export const RadarToolbar: React.FC<Props> = ({
    options,
    onToggle,
    onSpeedVectorMinutes,
    onRecentre,
    navChartReady,
    onToggleFullscreen,
    fullscreenActive = false,
}) => {
    const { t } = useI18n();
    const [mo, setMo] = useState(false);

    // Đếm lớp đang bật để hiện ngay trên nút gập. Không có con số này thì lúc
    // thanh đóng, người dùng không biết mình đang xem cấu hình nào — và một bảng
    // điều khiển giấu mất trạng thái của chính nó thì thà đừng giấu.
    const tong = TOGGLE_KEYS.length;
    const dang_bat = TOGGLE_KEYS.filter(k => options[k]).length;

    const chip = (key: RadarToggleKey, labelKey: string, hintKey: string, locked = false) => (
        <button
            type="button"
            className={`radar-chip${options[key] ? ' is-on' : ''}`}
            onClick={() => onToggle(key)}
            disabled={locked}
            title={locked ? t('radar.navChart.missing') : t(hintKey)}
        >
            {t(labelKey)}
        </button>
    );

    const navLocked = !navChartReady;

    return (
        <div
            className={`radar-scope__toolbar${mo ? ' is-open' : ''}`}
            role="group"
            aria-label={t('radar.controls')}
        >
            <div className="radar-scope__toolbar-head">
                <button
                    type="button"
                    className={`radar-chip radar-chip--icon${mo ? ' is-on' : ''}`}
                    onClick={() => setMo(v => !v)}
                    aria-expanded={mo}
                    title={t(mo ? 'radar.layers.collapseHint' : 'radar.layers.expandHint')}
                >
                    <i className="fa-solid fa-layer-group" aria-hidden="true" />
                    {t('radar.layers')}
                    <span className="radar-scope__count">
                        {dang_bat}/{tong}
                    </span>
                </button>

                {/* Hai nút dưới đây ở NGOÀI phần gập vì chúng là thao tác lặp
                    lại trong ca trực, không phải cấu hình đặt một lần. */}
                <button type="button" className="radar-chip" onClick={onRecentre}>
                    {t('radar.recentre')}
                </button>

                {onToggleFullscreen && (
                    <button
                        type="button"
                        className={`radar-chip radar-chip--icon${fullscreenActive ? ' is-on' : ''}`}
                        onClick={onToggleFullscreen}
                        aria-pressed={fullscreenActive}
                        title={t(
                            fullscreenActive
                                ? 'radar.fullscreen.exitHint'
                                : 'radar.fullscreen.enterHint'
                        )}
                    >
                        <i
                            className={`fa-solid ${fullscreenActive ? 'fa-compress' : 'fa-expand'}`}
                            aria-hidden="true"
                        />
                        {t(fullscreenActive ? 'radar.fullscreen.exit' : 'radar.fullscreen.enter')}
                    </button>
                )}
            </div>

            {mo && (
                <>
                    <div className="radar-scope__toolbar-row">
                        <span className="radar-scope__group-label">{t('radar.group.tracks')}</span>
                        {chip('showLabels', 'radar.labels', 'radar.labels.hint')}
                        {chip('showSpeedVector', 'radar.speedVector', 'radar.speedVector.hint')}
                        {chip('showHistoryTrail', 'radar.history', 'radar.history.hint')}
                        {chip(
                            'showConflictPairs',
                            'radar.conflictPairs',
                            'radar.conflictPairs.hint'
                        )}

                        <label className="radar-scope__vector-length">
                            {t('radar.speedVector.minutes')}
                            <select
                                value={options.speedVectorMinutes}
                                onChange={e => onSpeedVectorMinutes(Number(e.target.value))}
                            >
                                {VECTOR_MINUTE_OPTIONS.map(minutes => (
                                    <option key={minutes} value={minutes}>
                                        {minutes}
                                    </option>
                                ))}
                            </select>
                        </label>
                    </div>

                    <div className="radar-scope__toolbar-row">
                        <span className="radar-scope__group-label">{t('radar.group.chart')}</span>
                        {chip('showRangeRings', 'radar.rangeRings', 'radar.rangeRings.hint')}
                        {chip('showCompassRose', 'radar.compassRose', 'radar.compassRose.hint')}
                        {chip('showNavFixes', 'radar.navFixes', 'radar.navFixes.hint', navLocked)}
                        {chip(
                            'showNavAirports',
                            'radar.navAirports',
                            'radar.navAirports.hint',
                            navLocked
                        )}
                        {chip(
                            'showSectorBoundaries',
                            'radar.sectors',
                            'radar.sectors.hint',
                            navLocked
                        )}
                    </div>
                </>
            )}
        </div>
    );
};

export default RadarToolbar;
