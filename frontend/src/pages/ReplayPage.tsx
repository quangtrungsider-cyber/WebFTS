import React, { useState, useEffect, useRef, useMemo } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import '../styles/pages/replay.css';
import { replayApi } from '../services/replayApi';
import { replayEngine } from '../utils/replayEngine';
import {
  ReplayRecordingSummary,
  ReplayDataset,
  ReplayAircraftFrame
} from '../types/replay';
import { RecordingBrowser } from '../modules/replay/RecordingBrowser';
import { ReplayMapViewer } from '../modules/replay/ReplayMapViewer';
import { ReplayTimelineControls } from '../modules/replay/ReplayTimelineControls';
import { ReplayDetailPanel } from '../modules/replay/ReplayDetailPanel';
import { logger } from '../utils/Logger';
import { useI18n } from '../i18n';
import { formatNumber } from '../utils/format';
import { PageHeader, Toolbar, Panel, Button, StatusBadge, EmptyState, LoadingState, Alert } from '../components/ui';

const ReplayPage: React.FC = () => {
  const { t, language } = useI18n();
  const location = useLocation();
  const navigate = useNavigate();

  // Selected Recording State
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [dataset, setDataset] = useState<ReplayDataset | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Playback States
  const [isPlaying, setIsPlaying] = useState(false);
  const [currentT, setCurrentT] = useState(0);
  const [startT, setStartT] = useState(0);
  const [endT, setEndT] = useState(0);
  const [playbackRate, setPlaybackRate] = useState<number>(1);
  const [selectedCallsign, setSelectedCallsign] = useState<string | null>(null);

  // Interval Ref
  const timerRef = useRef<any>(null);

  // Parse query string on mount and location changes
  useEffect(() => {
    const params = new URLSearchParams(location.search);
    const recordingId = params.get('recordingId');
    if (recordingId) {
      setSelectedId(recordingId);
      loadDataset(recordingId);
    }
  }, [location.search]);

  // Load the full replay dataset from backend API
  const loadDataset = async (recordingId: string) => {
    setLoading(true);
    setError(null);
    setIsPlaying(false);
    setSelectedCallsign(null);
    setDataset(null);

    try {
      logger.info('ReplayPage', `Loading dataset for recording ID: ${recordingId}`);
      const data = await replayApi.getReplayDataset(recordingId);

      if (!data.trackSamples || data.trackSamples.length === 0) {
        logger.warn('ReplayPage', 'Recording track file is missing or empty.');
      }

      setDataset(data);

      // Determine starting time t range
      const { startT: minTime, endT: maxTime } = replayEngine.getReplayTimeRange(
        data.trackSamples,
        data.events,
        data.commands,
        data.conflicts
      );

      setStartT(minTime);
      setEndT(maxTime);
      setCurrentT(minTime);

      logger.info('ReplayPage', `Replay loaded. Time range: ${minTime}s to ${maxTime}s.`);
    } catch (err: any) {
      logger.error('ReplayPage', 'Error loading recording dataset', err);
      setError(err.message || t('replay.loadError'));
    } finally {
      setLoading(false);
    }
  };

  // Group track samples by callsign for linear interpolation
  const groupedSamples = useMemo(() => {
    if (!dataset || !dataset.trackSamples) return {};
    return replayEngine.groupSamplesByCallsign(dataset.trackSamples);
  }, [dataset]);

  // Interpolated aircraft frames for the current time t
  const currentFrames = useMemo(() => {
    if (!dataset) return [];
    return replayEngine.buildCurrentFrames(groupedSamples, currentT);
  }, [groupedSamples, currentT, dataset]);

  // Playback timer engine logic
  useEffect(() => {
    if (isPlaying) {
      const intervalMs = 100; // Tick every 100ms for high-performance updates
      const deltaSec = intervalMs / 1000;

      timerRef.current = setInterval(() => {
        setCurrentT(prev => {
          const next = prev + deltaSec * playbackRate;
          if (next >= endT) {
            setIsPlaying(false);
            return endT;
          }
          return next;
        });
      }, intervalMs);
    } else {
      if (timerRef.current) {
        clearInterval(timerRef.current);
      }
    }

    return () => {
      if (timerRef.current) {
        clearInterval(timerRef.current);
      }
    };
  }, [isPlaying, playbackRate, endT]);

  // Handlers for Timeline controls
  const handlePlayPause = () => {
    if (currentT >= endT) {
      setCurrentT(startT);
    }
    setIsPlaying(!isPlaying);
  };

  const handleSeek = (t: number) => {
    const bounded = Math.max(startT, Math.min(endT, t));
    setCurrentT(bounded);
  };

  const handleStepForward = () => {
    handleSeek(currentT + 5);
  };

  const handleStepBackward = () => {
    handleSeek(currentT - 5);
  };

  const handleReset = () => {
    setCurrentT(startT);
    setIsPlaying(false);
  };

  const handleSelectRecording = (recordingId: string) => {
    setSelectedId(recordingId);
  };

  const handleLoadRecording = (recordingId: string) => {
    // Navigate to query string to trigger loading
    navigate(`/replay?recordingId=${recordingId}`);
  };

  // Large dataset warning
  const isLargeDataset = dataset && dataset.trackSamples && dataset.trackSamples.length > 100000;

  return (
    <div className="fts-page replay-page">
      <PageHeader
        title={t('replay.title')}
        description={t('replay.description')}
        actions={selectedId && (
          <Button icon="fa-chart-column" onClick={() => navigate(`/kpi-reports?recordingId=${selectedId}`)}>
            {t('replay.openKpi')}
          </Button>
        )}
      />

      <div className="ui-split">
        {/* 1. Left: Recording Browser */}
        <Panel title={t('replay.recordings')} icon="fa-folder-open" flush fill>
          <RecordingBrowser
            selectedId={selectedId}
            onSelect={handleSelectRecording}
            onLoad={handleLoadRecording}
          />
        </Panel>

        {/* 2. Right: toolbar, map + details, timeline */}
        <div className="replay-right">
          {dataset && (
            <Toolbar>
              <span className="u-semibold u-md">{dataset.metadata.scenarioName || t('replay.unnamedScenario')}</span>
              <StatusBadge tone="warning" label={t('header.nonOperational')} />
              <Toolbar.Spacer />
              <span className="u-sm u-muted u-num">
                {formatNumber(dataset.trackSamples.length, language)} {t('replay.samples')} · {formatNumber(dataset.conflicts.length, language)} {t('replay.conflicts')}
              </span>
            </Toolbar>
          )}

          <div className="replay-main">
            {/* Map Viewer */}
            <div className="replay-map-col">
              {loading && (
                <div className="replay-map-overlay">
                  <LoadingState text={t('replay.loading')} />
                </div>
              )}

              {error && (
                <div className="replay-map-overlay">
                  <Alert tone="danger" title={error}>{t('replay.loadErrorHint')}</Alert>
                </div>
              )}

              {!dataset && !loading && !error && (
                <Panel fill>
                  <EmptyState title={t('replay.noReplay')} description={t('replay.noReplayHint')} />
                </Panel>
              )}

              {dataset && !loading && !error && (
                <>
                  {isLargeDataset && (
                    <div className="replay-map-notice">
                      <Alert tone="warning">{t('replay.largeDataset').replace('{n}', formatNumber(dataset.trackSamples.length, language))}</Alert>
                    </div>
                  )}

                  {dataset.trackSamples.length === 0 && (
                    <div className="replay-map-notice">
                      <Alert tone="danger">{t('replay.emptyTrack')}</Alert>
                    </div>
                  )}

                  <ReplayMapViewer
                    currentFrames={currentFrames}
                    trackSamples={dataset.trackSamples}
                    selectedCallsign={selectedCallsign}
                    onSelectAircraft={setSelectedCallsign}
                  />
                </>
              )}
            </div>

            {/* Details & Logs tabbed panel */}
            <ReplayDetailPanel
              metadata={dataset?.metadata || null}
              currentFrames={currentFrames}
              events={dataset?.events || []}
              commands={dataset?.commands || []}
              conflicts={dataset?.conflicts || []}
              currentT={currentT}
              selectedCallsign={selectedCallsign}
              onSelectCallsign={setSelectedCallsign}
            />
          </div>

          {/* Timeline Control bar */}
          {dataset && !loading && !error && (
            <ReplayTimelineControls
              currentT={currentT}
              startT={startT}
              endT={endT}
              isPlaying={isPlaying}
              playbackRate={playbackRate}
              onPlayPause={handlePlayPause}
              onSeek={handleSeek}
              onStepForward={handleStepForward}
              onStepBackward={handleStepBackward}
              onRateChange={setPlaybackRate}
              onReset={handleReset}
            />
          )}
        </div>
      </div>
    </div>
  );
};

export default ReplayPage;
