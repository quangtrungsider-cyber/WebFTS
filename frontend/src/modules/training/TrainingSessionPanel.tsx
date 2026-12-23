import React from 'react';
import { Alert, Button, DefinitionList, Panel, StatusBadge } from '../../components/ui';
import { useI18n } from '../../i18n';
import type { TrainingStatus } from '../../services/trainingApi';
import type { RadarTrack } from '../../ui/radar/TrafficSource';

/**
 * Bảng điều khiển phiên: trạng thái node engine riêng + nút dựng/dừng phiên +
 * danh sách tàu bay đang có.
 *
 * Hai thông tin cố ý hiện rõ ngay cả khi mọi thứ bình thường:
 *
 * * **cặp cổng** — để người vận hành tự thấy phiên huấn luyện KHÔNG dùng cổng
 *   của nền tảng fast-time. Đây là cam kết cách ly, nên phải nhìn được chứ
 *   không chỉ nằm trong tài liệu.
 * * **tốc độ mô phỏng** — phải là 1x. Thấy 8x nghĩa là đang nhìn nhầm node.
 *
 * Danh sách tàu bay nhận `RadarTrack[]` — đúng kiểu mà buồng ra-đa đang vẽ — chứ
 * không gọi `/api/training/traffic` lần nữa. Hai đường lấy dữ liệu song song sẽ
 * lệch pha nhau, và lúc đó bảng bên trái nói một đằng còn bản đồ vẽ một nẻo.
 */

interface Props {
    status: TrainingStatus | null;
    /** Vệt đang có, lấy thẳng từ lát cắt của buồng ra-đa. */
    aircraft: RadarTrack[];
    busy: boolean;
    error: string | null;
    selectedCallsign: string | null;
    simSpeed?: number;
    onStart: () => void;
    onStop: (stopNode: boolean) => void;
    onRefresh: () => void;
    onSelect: (callsign: string | null) => void;
    onDismissError: () => void;
}

export const TrainingSessionPanel: React.FC<Props> = ({
    status,
    aircraft,
    busy,
    error,
    selectedCallsign,
    simSpeed,
    onStart,
    onStop,
    onRefresh,
    onSelect,
    onDismissError,
}) => {
    const { t } = useI18n();
    const node = status?.node;
    const link = status?.link;
    const running = Boolean(node?.running);
    const connected = Boolean(link?.connected);

    // Trả về MẢNH (fragment) chứ không bọc `div.training-side`: cột trái nay còn
    // chứa bộ chọn bài tập nữa, nên khung cột do trang dựng. Bọc thêm một lớp ở
    // đây sẽ thành hai lưới lồng nhau và chiều cao cuộn tính sai.
    return (
        <>
            <Panel
                title={t('training.session.title')}
                icon="fa-graduation-cap"
                actions={
                    <Button
                        variant="ghost"
                        size="sm"
                        icon="fa-rotate"
                        iconOnly
                        title={t('common.refresh')}
                        onClick={onRefresh}
                    />
                }
            >
                {error && (
                    <Alert tone="danger" title={t('training.session.error')} onClose={onDismissError}>
                        {error}
                    </Alert>
                )}

                <div className="training-side__badges">
                    <StatusBadge
                        tone={running ? 'success' : 'neutral'}
                        dot
                        label={running ? t('training.session.nodeUp') : t('training.session.nodeDown')}
                    />
                    <StatusBadge
                        tone={connected ? 'success' : 'neutral'}
                        dot
                        label={connected ? t('training.session.linked') : t('training.session.unlinked')}
                    />
                    {running && !node?.managed && (
                        <StatusBadge tone="warning" label={t('training.session.unmanaged')} />
                    )}
                </div>

                <DefinitionList
                    items={[
                        {
                            label: t('training.session.ports'),
                            value: node ? `${node.recv_port} / ${node.send_port}` : '—',
                        },
                        {
                            label: t('training.session.ftsPorts'),
                            value: node ? node.fts_ports.join(' / ') : '—',
                        },
                        {
                            label: t('training.session.simSpeed'),
                            value: simSpeed != null ? `${simSpeed.toFixed(2)}x` : '—',
                        },
                        {
                            label: t('training.session.pid'),
                            value: node?.pid != null ? String(node.pid) : '—',
                        },
                    ]}
                />

                <div className="training-side__actions">
                    <Button
                        variant="primary"
                        icon="fa-play"
                        block
                        loading={busy}
                        disabled={busy}
                        onClick={onStart}
                    >
                        {connected ? t('training.session.restart') : t('training.session.start')}
                    </Button>
                    <Button
                        icon="fa-pause"
                        block
                        disabled={busy || !connected}
                        onClick={() => onStop(false)}
                    >
                        {t('training.session.stop')}
                    </Button>
                    <Button
                        variant="danger"
                        icon="fa-power-off"
                        block
                        disabled={busy || !running}
                        title={t('training.session.stopNodeHint')}
                        onClick={() => onStop(true)}
                    >
                        {t('training.session.stopNode')}
                    </Button>
                </div>

                <p className="training-side__note">{t('training.session.isolationNote')}</p>
            </Panel>

            <Panel
                title={t('training.traffic.title')}
                subtitle={t('training.traffic.count').replace('{n}', String(aircraft.length))}
                icon="fa-plane"
                flush
                scroll
                className="training-side__traffic"
            >
                {aircraft.length === 0 ? (
                    <p className="training-side__empty">{t('training.traffic.empty')}</p>
                ) : (
                    <table className="ui-table ui-table--compact">
                        <thead>
                            <tr>
                                <th>{t('training.traffic.callsign')}</th>
                                <th>{t('training.traffic.level')}</th>
                                <th>{t('training.traffic.speed')}</th>
                                <th>{t('training.traffic.track')}</th>
                            </tr>
                        </thead>
                        <tbody>
                            {aircraft.map(item => (
                                <tr
                                    key={item.callsign}
                                    className={item.callsign === selectedCallsign ? 'is-selected' : ''}
                                    onClick={() =>
                                        onSelect(item.callsign === selectedCallsign ? null : item.callsign)
                                    }
                                >
                                    <td>
                                        <strong>{item.callsign}</strong>
                                        {item.actype && <span className="training-side__type">{item.actype}</span>}
                                    </td>
                                    <td>
                                        {item.altitudeFt != null
                                            ? `FL${String(Math.round(item.altitudeFt / 100)).padStart(3, '0')}`
                                            : '—'}
                                    </td>
                                    <td>{item.groundSpeedKt != null ? `${Math.round(item.groundSpeedKt)}` : '—'}</td>
                                    <td>{item.trackDeg != null ? `${Math.round(item.trackDeg)}°` : '—'}</td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                )}
            </Panel>
        </>
    );
};

export default TrainingSessionPanel;
