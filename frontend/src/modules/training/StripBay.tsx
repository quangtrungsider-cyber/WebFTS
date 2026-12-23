import React from 'react';
import { useI18n } from '../../i18n';
import type { RadarConflict, RadarTrack } from '../../ui/radar/TrafficSource';

/**
 * **Bảng strip** — một dòng cho mỗi tàu bay trong phiên.
 *
 * Thay cho tờ phiếu tiến trình bay giấy của buồng điều hành: mỗi dòng gom đúng
 * những trường kiểm soát viên đọc liên tục, xếp theo cùng thứ tự mọi lần để mắt
 * quét được mà không phải đọc nhãn.
 *
 *   số hiệu / loại tàu | mực bay + xu hướng | tốc độ | CAP | tốc độ lên-xuống
 *
 * ## Ba quyết định trình bày, đều có lý do nghiệp vụ
 *
 * 1. **Mũi tên xu hướng lấy từ tốc độ leo/hạ, không phải từ hiệu hai mực bay
 *    liên tiếp.** So hai mực bay liên tiếp ở nhịp 1 Hz cho ra nhiễu: một tàu
 *    bay đang giữ mực vẫn dao động vài chục bộ và mũi tên sẽ nhấp nháy. Engine
 *    đã phát `vs` nên dùng thẳng nó, kèm ngưỡng chết ±100 ft/phút.
 * 2. **Không có trị thì để gạch ngang, không để 0.** Một ô ghi `0` nghĩa là
 *    "đo được và bằng không"; ô trống nghĩa là "không đo được". Trong buồng
 *    điều hành hai thứ đó khác nhau hoàn toàn.
 * 3. **Nhãn cảnh báo ghi rõ đang xung đột với AI.** Biết mình đang xung đột mà
 *    không biết với ai thì vẫn phải đi dò cả bảng.
 *
 * Bấm vào dòng là chọn/bỏ chọn tàu bay đó trên màn hình ra-đa — cùng trạng thái
 * `selectedCallsign` mà buồng ra-đa dùng, nên hai bên luôn khớp.
 */

interface Props {
    tracks: RadarTrack[];
    conflicts: RadarConflict[];
    selectedCallsign: string | null;
    onSelect: (callsign: string | null) => void;
}

/** Ngưỡng chết của mũi tên xu hướng, ft/phút. */
const VS_DEADBAND_FPM = 100;

const DASH = '—';

/** `FL130` cho mực bay theo mực chuẩn; gạch ngang khi không có trị. */
function flightLevel(altitudeFt: number | null): string {
    if (altitudeFt == null) return DASH;
    return `FL${String(Math.round(altitudeFt / 100)).padStart(3, '0')}`;
}

type Trend = 'climb' | 'descend' | 'level' | 'unknown';

function trendOf(verticalSpeedFpm: number | null): Trend {
    if (verticalSpeedFpm == null) return 'unknown';
    if (verticalSpeedFpm > VS_DEADBAND_FPM) return 'climb';
    if (verticalSpeedFpm < -VS_DEADBAND_FPM) return 'descend';
    return 'level';
}

const TREND_GLYPH: Record<Trend, string> = {
    climb: '↑',
    descend: '↓',
    level: '→',
    unknown: '',
};

export const StripBay: React.FC<Props> = ({
    tracks,
    conflicts,
    selectedCallsign,
    onSelect,
}) => {
    const { t } = useI18n();

    // Số hiệu → danh sách đối phương đang xung đột. Dựng một lần cho cả bảng
    // thay vì lọc lại `conflicts` trong từng dòng: bảng chạy lại mỗi giây.
    const opponents = new Map<string, string[]>();
    for (const pair of conflicts) {
        for (const [self, other] of [
            [pair.first, pair.second],
            [pair.second, pair.first],
        ]) {
            const list = opponents.get(self);
            if (list) list.push(other);
            else opponents.set(self, [other]);
        }
    }

    if (tracks.length === 0) {
        return (
            <div className="strip-bay strip-bay--empty">
                <p>{t('training.strip.empty')}</p>
            </div>
        );
    }

    return (
        <div className="strip-bay">
            <div className="strip-bay__head" aria-hidden="true">
                <span>{t('training.strip.callsign')}</span>
                <span>{t('training.strip.level')}</span>
                <span>{t('training.strip.speed')}</span>
                <span>{t('training.strip.heading')}</span>
                <span>{t('training.strip.vs')}</span>
            </div>

            <ul className="strip-bay__list">
                {tracks.map(track => {
                    const against = opponents.get(track.callsign);
                    const trend = trendOf(track.verticalSpeedFpm);
                    const selected = track.callsign === selectedCallsign;
                    return (
                        <li key={track.callsign}>
                            <button
                                type="button"
                                className={
                                    'strip'
                                    + (selected ? ' is-selected' : '')
                                    + (against ? ' is-conflict' : '')
                                }
                                aria-pressed={selected}
                                onClick={() => onSelect(selected ? null : track.callsign)}
                            >
                                <span className="strip__id">
                                    <strong>{track.callsign}</strong>
                                    <span className="strip__type">{track.actype ?? DASH}</span>
                                </span>

                                <span className="strip__level">
                                    {flightLevel(track.altitudeFt)}
                                    <span className={`strip__trend strip__trend--${trend}`}>
                                        {TREND_GLYPH[trend]}
                                    </span>
                                </span>

                                <span className="strip__speed">
                                    {track.groundSpeedKt == null
                                        ? DASH
                                        : Math.round(track.groundSpeedKt)}
                                </span>

                                <span className="strip__heading">
                                    {track.trackDeg == null
                                        ? DASH
                                        : String(Math.round(track.trackDeg) % 360).padStart(3, '0')}
                                </span>

                                <span className="strip__vs">
                                    {track.verticalSpeedFpm == null
                                        ? DASH
                                        : Math.round(track.verticalSpeedFpm / 100) * 100}
                                </span>

                                {against && (
                                    <span className="strip__alert">
                                        {t('training.strip.conflictWith').replace(
                                            '{callsigns}',
                                            against.join(', ')
                                        )}
                                    </span>
                                )}
                            </button>
                        </li>
                    );
                })}
            </ul>
        </div>
    );
};

export default StripBay;
