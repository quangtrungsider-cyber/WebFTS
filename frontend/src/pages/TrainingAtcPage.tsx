import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import '../styles/pages/training.css';
import '../styles/pages/training-strips.css';
import '../styles/pages/training-fullscreen.css';
import { Panel, PageHeader, StatusBadge } from '../components/ui';
import { useI18n } from '../i18n';
import { ClearanceComposer } from '../modules/training/ClearanceComposer';
import { ConflictBanner } from '../modules/training/ConflictBanner';
import { ScenarioPicker } from '../modules/training/ScenarioPicker';
import { StripBay } from '../modules/training/StripBay';
import { TrainingSessionPanel } from '../modules/training/TrainingSessionPanel';
import { RadarScopeView } from '../modules/radar/RadarScopeView';
import { useScopeFullscreen } from '../modules/radar/useScopeFullscreen';
import { TrainingTrafficSource } from '../ui/radar/sources/TrainingTrafficSource';
import type { NavChart } from '../ui/radar/NavChart';
import type { RadarSnapshot, RadarTrack } from '../ui/radar/TrafficSource';
import { navChartApi } from '../services/navChartApi';
import {
    TrainingApiError,
    TrainingScenarioSummary,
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
 * trang nhận lại qua `onSnapshot` để đổ vào bảng bên trái và bảng strip bên
 * phải. Trước đây trang tự thăm dò thêm một lượt nữa — hai đường song song thì
 * bảng và bản đồ lệch pha nhau, mà trong buồng điều hành thì đó là lỗi chứ không
 * phải chi tiết nhỏ. Cặp xung đột cũng đi đúng đường đó: máy chủ tính
 * (`WebATM/training/conflict.py`), trang chỉ hiển thị.
 *
 * ## Chế độ toàn màn hình
 *
 * Lưới ba cột dưới đây là bố cục ĐẶT BÀI, không phải bố cục LÀM BÀI: lúc tập
 * thật, buồng ra-đa phải chiếm trọn màn hình đúng như một vị trí kiểm soát. Phần
 * tử được phóng to là chính `.training-layout` — không phải riêng buồng ra-đa —
 * vì trình duyệt KHÔNG kết xuất thứ gì nằm ngoài phần tử toàn màn hình, mà ô nhập
 * huấn lệnh và băng cảnh báo xung đột thì bắt buộc phải còn đó. Cột trái và bảng
 * strip ẩn đi; ô nhập huấn lệnh nổi chồng ở đáy và gập lại được để trả sạch nền
 * ra-đa khi cần. Xem `modules/radar/useScopeFullscreen.ts` và
 * `styles/pages/training-fullscreen.css`.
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
    const [scenarios, setScenarios] = useState<TrainingScenarioSummary[]>([]);
    const [scenarioErrors, setScenarioErrors] = useState<string[]>([]);
    const [scenarioId, setScenarioId] = useState<string | null>(null);
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState<string | null>(null);
    // Ô nhập huấn lệnh nổi chồng có đang mở không. Chỉ có nghĩa ở chế độ toàn màn
    // hình; ở bố cục thường nó luôn mở và nút gập không hiện.
    const [dockOpen, setDockOpen] = useState(true);

    const layoutRef = useRef<HTMLDivElement | null>(null);
    const fullscreen = useScopeFullscreen(layoutRef);

    // Nguồn phải sống đúng một lần cho cả vòng đời trang: dựng lại nguồn là dựng
    // lại bản đồ, mà dựng lại bản đồ thì mất sạch vệt lịch sử đang tích.
    const source = useMemo(() => new TrainingTrafficSource(TRAFFIC_POLL_MS), []);

    const tracks: RadarTrack[] = snapshot?.tracks ?? [];
    const conflicts = snapshot?.conflicts ?? [];
    const connected = Boolean(status?.link?.connected);
    const separation = status?.separation ?? null;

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

    // Thoát toàn màn hình thì mở lại ô nhập huấn lệnh. Giữ trạng thái gập qua một
    // lần ra/vào sẽ làm lần vào sau mất ô nhập mà không ai nhớ vì sao.
    useEffect(() => {
        if (!fullscreen.active) setDockOpen(true);
    }, [fullscreen.active]);

    // Danh mục bài tập cũng là dữ liệu tĩnh — nạp một lần. Bài tập đầu tiên được
    // chọn sẵn để người dùng không phải bấm hai lần cho trường hợp thường gặp.
    useEffect(() => {
        let disposed = false;
        void trainingApi
            .scenarios()
            .then(result => {
                if (disposed) return;
                setScenarios(result.scenarios);
                setScenarioErrors(result.errors);
                setScenarioId(prev => prev ?? result.scenarios[0]?.id ?? null);
            })
            .catch(exc => {
                if (!disposed) setScenarioErrors([describe(exc)]);
            });
        return () => {
            disposed = true;
        };
    }, []);

    const handleStart = async () => {
        setBusy(true);
        setError(null);
        try {
            setStatus(
                await trainingApi.startSession(scenarioId ? { scenarioId } : {})
            );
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

    // Nhãn trên đường nối cặp xung đột — đi qua lớp i18n thay vì nhúng cứng vào
    // `ui/radar/`, vốn là mã kết xuất thuần.
    const conflictLabel = useCallback(
        (conflict: { dcpa_nm: number; tcpa_s: number }) =>
            t('training.conflict.lineLabel')
                .replace('{nm}', conflict.dcpa_nm.toFixed(1))
                .replace('{s}', String(Math.round(conflict.tcpa_s))),
        [t]
    );

    const simTime = snapshot?.simTime ?? null;
    const simSpeed = snapshot?.simSpeed ?? null;
    const activeScenario = status?.session?.scenario ?? null;

    // Tâm vòng cự ly của bài tập đang chạy. Bọc `useMemo` vì nó là MẢNG: dựng
    // mảng mới mỗi lần kết xuất sẽ làm hiệu ứng theo dõi nó trong `RadarScopeView`
    // bắn liên tục, mà trang này kết xuất lại mỗi giây.
    const centreLat = activeScenario?.centre.lat;
    const centreLon = activeScenario?.centre.lon;
    const rangeRingCentre = useMemo<[number, number] | undefined>(
        () =>
            centreLat != null && centreLon != null ? [centreLon, centreLat] : undefined,
        [centreLat, centreLon]
    );

    // Nền hải đồ = lộ điểm chung + lộ điểm CỦA BÀI TẬP.
    //
    // Bắt buộc phải hợp hai nguồn, không phải tối ưu: nguồn chung
    // (`/api/airports/VVLT/waypoints`) chỉ phủ 6 trong 17 lộ điểm của bài tập
    // VVLT và 4 trong 12 của bài VVTS — đã đo. Thiếu phần còn lại thì màn hình
    // yêu cầu kiểm soát viên `DCT` tới những điểm chính nó không vẽ. Toạ độ của
    // phần bù lấy từ Phụ lục A V4.1, cùng nguồn mà máy chủ dùng để đặt tàu bay.
    const scenarioFixes = activeScenario?.fixes;
    const chartWithScenario = useMemo<NavChart | null>(() => {
        if (!navChart || !scenarioFixes?.length) return navChart;
        const byName = new Map(navChart.fixes.map(fix => [fix.name, fix]));
        for (const fix of scenarioFixes) {
            // Nguồn chung thắng khi trùng tên: nó là bộ mà cả trang Mô phỏng lẫn
            // các trang dữ liệu đang hiển thị, nên giữ một toạ độ duy nhất.
            if (!byName.has(fix.name)) byName.set(fix.name, fix);
        }
        return { ...navChart, fixes: [...byName.values()] };
    }, [navChart, scenarioFixes]);

    // Lớp bố cục: `is-fullscreen` lo phần ẩn/nổi chồng, `is-inpage` thêm phần
    // phủ kín khung nhìn mà ở chế độ toàn màn hình thật thì trình duyệt đã tự lo.
    const layoutClass = [
        'training-layout',
        fullscreen.active ? 'is-fullscreen' : '',
        fullscreen.fallback ? 'is-inpage' : '',
        dockOpen ? '' : 'is-dock-closed',
    ]
        .filter(Boolean)
        .join(' ');

    return (
        <div className="fts-page training-page">
            <PageHeader
                title={t('training.page.title')}
                description={t('training.page.description')}
            />

            <div className={layoutClass} ref={layoutRef}>
                <div className="training-side">
                    <Panel title={t('training.scenario.title')} icon="fa-list-check">
                        <ScenarioPicker
                            scenarios={scenarios}
                            errors={scenarioErrors}
                            selectedId={scenarioId}
                            disabled={busy}
                            onSelect={setScenarioId}
                        />
                    </Panel>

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
                </div>

                <div className="training-main">
                    {/* Băng cảnh báo nằm NGOÀI khung bản đồ, ngay trên đầu nó.
                        Phủ lên canvas thì nó đụng thanh bật/tắt lớp (neo giữa
                        trên) và nhãn "không dùng khai thác" (góc phải trên) —
                        và thứ phải đọc ngay lập tức là thứ tuyệt đối không được
                        nằm chồng lên cái khác. */}
                    <ConflictBanner
                        conflicts={conflicts}
                        separation={separation}
                        onSelect={setSelectedCallsign}
                    />

                    <RadarScopeView
                        source={source}
                        selectedCallsign={selectedCallsign}
                        onSelect={setSelectedCallsign}
                        onSnapshot={handleSnapshot}
                        onConflictLabel={conflictLabel}
                        navChart={chartWithScenario}
                        rangeRingCentre={rangeRingCentre}
                        fullscreenActive={fullscreen.active}
                        onToggleFullscreen={fullscreen.toggle}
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

                    {/* Ô nhập huấn lệnh. Ở bố cục thường, khối bọc này không làm
                        gì cả (nó chỉ xếp chồng dọc như trước). Ở chế độ toàn màn
                        hình nó trở thành khối nổi chồng ở đáy, và nút gập cho
                        phép trả sạch nền ra-đa — huấn lệnh dài kèm readback có
                        thể cao tới nửa màn hình. */}
                    <div className="training-dock">
                        {fullscreen.active && (
                            <button
                                type="button"
                                className="training-dock__handle"
                                aria-expanded={dockOpen}
                                title={t(
                                    dockOpen
                                        ? 'training.dock.collapseHint'
                                        : 'training.dock.expandHint'
                                )}
                                onClick={() => setDockOpen(open => !open)}
                            >
                                <i
                                    className={`fa-solid ${dockOpen ? 'fa-chevron-down' : 'fa-chevron-up'}`}
                                    aria-hidden="true"
                                />
                                {t(dockOpen ? 'training.dock.collapse' : 'training.dock.expand')}
                            </button>
                        )}
                        <ClearanceComposer
                            connected={connected}
                            callsigns={tracks.map(track => track.callsign)}
                            onSent={handleClearanceSent}
                        />
                    </div>
                </div>

                <Panel
                    title={t('training.strip.title')}
                    subtitle={t('training.traffic.count').replace('{n}', String(tracks.length))}
                    icon="fa-rectangle-list"
                    flush
                    scroll
                    className="training-strips"
                >
                    <StripBay
                        tracks={tracks}
                        conflicts={conflicts}
                        selectedCallsign={selectedCallsign}
                        onSelect={setSelectedCallsign}
                    />
                </Panel>
            </div>
        </div>
    );
};

export default TrainingAtcPage;
