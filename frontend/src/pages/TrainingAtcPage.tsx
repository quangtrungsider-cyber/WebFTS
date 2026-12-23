import React, { useCallback, useEffect, useRef, useState } from 'react';
import '../styles/pages/training.css';
import { PageHeader } from '../components/ui';
import { useI18n } from '../i18n';
import { ClearanceComposer } from '../modules/training/ClearanceComposer';
import { TrainingMapView } from '../modules/training/TrainingMapView';
import { TrainingSessionPanel } from '../modules/training/TrainingSessionPanel';
import {
    TrainingAircraft,
    TrainingApiError,
    TrainingStatus,
    TrainingTraffic,
    trainingApi,
} from '../services/trainingApi';
import { logger } from '../utils/Logger';

/**
 * Trang **Huấn luyện ATC** — buồng tập thời gian thực.
 *
 * Trang này nói chuyện với node Vatm-Engine THỨ HAI (cổng 1101x) qua
 * `/api/training/*`, không dùng luồng Socket.IO của màn hình Mô phỏng trực
 * tiếp. Đó là cả điểm của module: phiên tập chạy 1x và nhận huấn lệnh người nói
 * xen vào, trong khi nền tảng fast-time vẫn chạy 8x và giữ nguyên cam kết tái
 * lập kịch bản.
 *
 * Dữ liệu lấy bằng thăm dò định kỳ chứ không bằng Socket.IO: lớp Socket.IO hiện
 * có gắn chặt với proxy fast-time, nên đẩy dữ liệu huấn luyện qua đó sẽ trộn hai
 * nguồn vào cùng một kênh phát. 1 Hz là đủ cho buồng tập ở mức khung này; nếu về
 * sau cần mượt hơn thì mở một namespace Socket.IO RIÊNG, không dùng chung.
 */

/** Nhịp thăm dò khi phiên đang chạy. */
const POLL_INTERVAL_MS = 1000;

const TrainingAtcPage: React.FC = () => {
    const { t } = useI18n();
    const [status, setStatus] = useState<TrainingStatus | null>(null);
    const [traffic, setTraffic] = useState<TrainingTraffic | null>(null);
    const [selectedCallsign, setSelectedCallsign] = useState<string | null>(null);
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState<string | null>(null);
    const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);

    const aircraft: TrainingAircraft[] = traffic?.aircraft ?? [];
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

    const refreshTraffic = useCallback(async () => {
        try {
            setTraffic(await trainingApi.traffic());
        } catch (exc) {
            // Thăm dò hỏng không được làm tràn màn hình bằng cảnh báo: node có
            // thể vừa dừng, và trạng thái ở bảng bên trái đã nói điều đó rồi.
            logger.warn('TrainingAtcPage', `Không đọc được dữ liệu phiên: ${describe(exc)}`);
        }
    }, []);

    // Nạp trạng thái một lần khi mở trang.
    useEffect(() => {
        void refreshStatus();
    }, [refreshStatus]);

    // Chỉ thăm dò khi đã có kết nối — không gọi API vô ích lúc chưa dựng phiên.
    useEffect(() => {
        if (!connected) {
            if (timerRef.current) {
                clearInterval(timerRef.current);
                timerRef.current = null;
            }
            return;
        }
        void refreshTraffic();
        timerRef.current = setInterval(() => void refreshTraffic(), POLL_INTERVAL_MS);
        return () => {
            if (timerRef.current) clearInterval(timerRef.current);
            timerRef.current = null;
        };
    }, [connected, refreshTraffic]);

    const handleStart = async () => {
        setBusy(true);
        setError(null);
        try {
            const result = await trainingApi.startSession();
            setStatus(result);
            await refreshTraffic();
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
            setTraffic(null);
            setSelectedCallsign(null);
        } catch (exc) {
            setError(describe(exc));
            // Dù dừng hỏng vẫn phải đọc lại trạng thái thật: chỉ khi đó mới
            // biết node còn chạy hay không.
            await refreshStatus();
        } finally {
            setBusy(false);
        }
    };

    return (
        <div className="fts-page training-page">
            <PageHeader
                title={t('training.page.title')}
                description={t('training.page.description')}
            />

            <div className="training-layout">
                <TrainingSessionPanel
                    status={status}
                    aircraft={aircraft}
                    busy={busy}
                    error={error}
                    selectedCallsign={selectedCallsign}
                    simSpeed={traffic?.sim?.speed}
                    onStart={handleStart}
                    onStop={handleStop}
                    onRefresh={refreshStatus}
                    onSelect={setSelectedCallsign}
                    onDismissError={() => setError(null)}
                />

                <div className="training-main">
                    <TrainingMapView
                        aircraft={aircraft}
                        selectedCallsign={selectedCallsign}
                        onSelect={setSelectedCallsign}
                        simTime={traffic?.sim?.simt}
                        simSpeed={traffic?.sim?.speed}
                    />
                    <ClearanceComposer
                        connected={connected}
                        callsigns={aircraft.map(a => a.callsign)}
                        onSent={refreshTraffic}
                    />
                </div>
            </div>
        </div>
    );
};

export default TrainingAtcPage;
