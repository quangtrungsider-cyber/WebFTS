import React, { useCallback, useEffect, useMemo, useState } from 'react';
import '../styles/pages/training.css';
import { PageHeader, StatusBadge } from '../components/ui';
import { useI18n } from '../i18n';
import { ClearanceComposer } from '../modules/training/ClearanceComposer';
import { TrainingSessionPanel } from '../modules/training/TrainingSessionPanel';
import { RadarScopeView } from '../modules/radar/RadarScopeView';
import { TrainingTrafficSource } from '../ui/radar/sources/TrainingTrafficSource';
import type { NavChart } from '../ui/radar/NavChart';
import type { RadarSnapshot, RadarTrack } from '../ui/radar/TrafficSource';
import { navChartApi } from '../services/navChartApi';
import {
    TrainingApiError,
    TrainingStatus,
    trainingApi,
} from '../services/trainingApi';

/**
 * Trang **Huấn luyện ATC** — buồng tập thời gian thực.
 *
 * Trang này nói chuyện với node Vatm-Engine THỨ HAI (cổng 1101x) qua
 * `/api/training/*`, không dùng luồng Socket.IO của màn hình Mô phỏng trực tiếp.
 * Đó là cả điểm của module: phiên tập chạy 1x và nhận huấn lệnh người nói xen
 * vào, trong khi nền tảng fast-time vẫn chạy 8x và giữ nguyên cam kết tái lập
 * kịch bản.
 *
 * Phần ra-đa dùng chung `modules/radar/RadarScopeView` — đúng bộ kết xuất mà
 * trang Mô phỏng trực tiếp dùng, chỉ khác ở chỗ cắm `TrainingTrafficSource` thay
 * vì nguồn Socket.IO. Trang này vì thế KHÔNG còn mã vẽ bản đồ nào của riêng nó.
 *
 * Màn hình là **buồng ra-đa tổng hợp nền đen**, không có bản đồ nền: kiểm soát
 * viên không nhìn ảnh vệ tinh hay địa hình. Nền hải đồ (lộ điểm, sân bay, ranh
 * giới vùng trời) nạp một lần lúc mở trang từ dữ liệu dẫn đường thật của dự án —
 * xem `services/navChartApi.ts` để biết từng nguồn và vì sao chọn nguồn đó.
 *
 * Dữ liệu không lưu đi MỘT đường duy nhất: nguồn của buồng ra-đa thăm dò, rồi
 * trang nhận lại qua `onSnapshot` để đổ vào bảng bên trái. Trước đây trang tự
 * thăm dò thêm một lượt nữa — hai đường song song thì bảng và bản đồ lệch pha
 * nhau, mà trong buồng điều hành thì đó là lỗi chứ không phải chi tiết nhỏ.
 */

/** Nhịp đọc lại TRẠNG THÁI node (không phải dữ liệu không lưu). */
const STATUS_POLL_MS = 5000;
/** Nhịp thăm dò dữ liệu không lưu của buồng ra-đa. */
const TRAFFIC_POLL_MS = 1000;

const TrainingAtcPage: React.FC = () => {
    const { t } = useI18n();
    const [status, setStatus] = useState<TrainingStatus | null>(null);
    const [snapshot, setSnapshot] = useState<RadarSnapshot | null>(null);
    const [selectedCallsign, setSelectedCallsign] = useState<string | null>(null);
    const [navChart, setNavChart] = useState<NavChart | null>(null);
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState<string | null>(null);

    // Nguồn phải sống đúng một lần cho cả vòng đời trang: dựng lại nguồn là dựng
    // lại bản đồ, mà dựng lại bản đồ thì mất sạch vệt lịch sử đang tích.
    const source = useMemo(() => new TrainingTrafficSource(TRAFFIC_POLL_MS), []);

    const tracks: RadarTrack[] = snapshot?.tracks ?? [];
    const connected = Boolean(status?.link?.connected);

    const describe = (exc: unknown): string =>
        exc instanceof TrainingApiError ? exc.message : String(exc);

    const refreshStatus = useCallback(async () => {
        try {
            setStatus(await trainingApi.status());
        } catch (exc) {
            setError(describe(exc));
        }
    }, []);

    // Trạng thái node đọc lại đều đặn: phiên có thể bị dừng từ nơi khác (máy này
    // đồng thời chạy nền tảng khai thác), và lúc đó trang phải tự biết.
    useEffect(() => {
        void refreshStatus();
        const timer = setInterval(() => void refreshStatus(), STATUS_POLL_MS);
        return () => clearInterval(timer);
    }, [refreshStatus]);

    // Nền hải đồ nạp MỘT lần: dữ liệu dẫn đường tĩnh, thăm dò lại chỉ tốn băng
    // thông. Hỏng thì vẫn đặt một chart rỗng kèm danh sách nguồn chết, để màn hình
    // biết đường khoá nhóm nút thay vì chờ mãi.
    useEffect(() => {
        let disposed = false;
        void navChartApi.load().then(chart => {
            if (!disposed) setNavChart(chart);
        });
        return () => {
            disposed = true;
        };
    }, []);

    const handleStart = async () => {
        setBusy(true);
        setError(null);
        try {
            setStatus(await trainingApi.startSession());
            await source.refreshNow();
        } catch (exc) {
            setError(describe(exc));
        } finally {
            setBusy(false);
        }
    };

    const handleStop = async (stopNode: boolean) => {
        setBusy(true);
        setError(null);
        try {
            setStatus(await trainingApi.stopSession(stopNode));
            setSelectedCallsign(null);
        } catch (exc) {
            setError(describe(exc));
            // Dù dừng hỏng vẫn phải đọc lại trạng thái thật: chỉ khi đó mới biết
            // node còn chạy hay không.
            await refreshStatus();
        } finally {
            setBusy(false);
        }
    };

    // Sau khi phát huấn lệnh thì kéo ngay một lượt, đừng bắt người dùng chờ hết
    // chu kỳ mới thấy tàu bay phản ứng.
    const handleClearanceSent = useCallback(() => {
        void source.refreshNow();
    }, [source]);

    const handleSnapshot = useCallback((next: RadarSnapshot) => setSnapshot(next), []);

    const simTime = snapshot?.simTime ?? null;
    const simSpeed = snapshot?.simSpeed ?? null;

    return (
        <div className="fts-page training-page">
            <PageHeader
                title={t('training.page.title')}
                description={t('training.page.description')}
            />

            <div className="training-layout">
                <TrainingSessionPanel
                    status={status}
                    aircraft={tracks}
                    busy={busy}
                    error={error}
                    selectedCallsign={selectedCallsign}
                    simSpeed={simSpeed ?? undefined}
                    onStart={handleStart}
                    onStop={handleStop}
                    onRefresh={refreshStatus}
                    onSelect={setSelectedCallsign}
                    onDismissError={() => setError(null)}
                />

                <div className="training-main">
                    <RadarScopeView
                        source={source}
                        selectedCallsign={selectedCallsign}
                        onSelect={setSelectedCallsign}
                        onSnapshot={handleSnapshot}
                        navChart={navChart}
                    >
                        {/* Nhãn hỗ trợ huấn luyện, không dùng cho khai thác thật */}
                        <div className="radar-scope__badge">
                            <StatusBadge tone="warning" label={t('header.nonOperational')} />
                        </div>

                        <div className="radar-scope__readout">
                            <div>
                                {t('training.map.aircraft')}: <strong>{tracks.length}</strong>
                            </div>
                            {simTime != null && (
                                <div>
                                    {t('training.map.simTime')}: <strong>{simTime.toFixed(0)}s</strong>
                                    {simSpeed != null && ` (${simSpeed.toFixed(2)}x)`}
                                </div>
                            )}
                            {selectedCallsign && (
                                <div>
                                    {t('training.map.selected')}: <strong>{selectedCallsign}</strong>
                                </div>
                            )}
                            {/* Thiếu nền hải đồ thì phải nói ra. Một màn hình vắng
                                lộ điểm mà không giải thích sẽ bị đọc thành "vùng
                                này không có lộ điểm nào". */}
                            {navChart && navChart.failedSources.length > 0 && (
                                <div className="radar-scope__readout-warn">
                                    {t('radar.navChart.failed')}: {navChart.failedSources.join(', ')}
                                </div>
                            )}
                        </div>
                    </RadarScopeView>

                    <ClearanceComposer
                        connected={connected}
                        callsigns={tracks.map(track => track.callsign)}
                        onSent={handleClearanceSent}
                    />
                </div>
            </div>
        </div>
    );
};

export default TrainingAtcPage;
