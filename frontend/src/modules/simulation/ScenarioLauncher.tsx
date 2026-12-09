import React, { useState, useEffect, useRef } from 'react';
import { useSearchParams } from 'react-router-dom';
import ReactDOM from 'react-dom';
import { scenarioFileApi, ScenarioFile } from '../../services/scenarioFileApi';
import { recordingApi } from '../../services/recordingApi';
import { AircraftTrackSample, SimulationEvent, CommandLogEntry, ConflictLogEntry, RecordingStatus } from '../../types/models';
import PlaybackTimeline from '../../ui/PlaybackTimeline';
import { useAuth } from '../../auth/AuthProvider';
import { useI18n } from '../../i18n';
import { formatDateTime } from '../../utils/format';
import {
  Button, Input, Modal, StatusBadge, Alert, EmptyState, LoadingState, DefinitionList, Stat,
} from '../../components/ui';
import type { BadgeTone } from '../../components/ui';
import '../../styles/pages/scenario-launcher.css';

/** Tông màu badge theo trạng thái ghi (nhãn dịch qua launcher.status.*). */
const RECORDING_TONE: Record<RecordingStatus, BadgeTone> = {
  idle: 'neutral',
  recording: 'danger',
  stopped: 'warning',
  saved: 'success',
  failed: 'danger',
};

const ScenarioLauncher: React.FC = () => {
  const [searchParams] = useSearchParams();
  const initialFile = searchParams.get('scenarioFile');
  const { hasPermission } = useAuth();
  const isAdmin = hasPermission('scenarios.write');
  const { t, language } = useI18n();
  /** t() kèm thay chỗ giữ {name}, {cmd}, {error}, {text}. */
  const tr = (key: string, vars: Record<string, string> = {}) =>
    Object.entries(vars).reduce((acc, [k, v]) => acc.split(`{${k}}`).join(v), t(key));

  const [files, setFiles] = useState<ScenarioFile[]>([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedFileName, setSelectedFileName] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  // Visibility states
  const [isLauncherOpen, setIsLauncherOpen] = useState(false); // Closed by default -- only opens when the "Scenario Launcher" sidebar button is clicked, same as Recorder/Replay below
  const [isRecorderOpen, setIsRecorderOpen] = useState(false); // Closed by default
  const [isTimelineOpen, setIsTimelineOpen] = useState(false); // Closed by default

  const [sidebarContainer, setSidebarContainer] = useState<HTMLDivElement | null>(null);
  const [showScnModal, setShowScnModal] = useState(false);
  const [scnContent, setScnContent] = useState('');
  const [scnEditContent, setScnEditContent] = useState('');
  const [scnSaving, setScnSaving] = useState(false);
  const [scnSaveError, setScnSaveError] = useState('');
  const [showRunConfirm, setShowRunConfirm] = useState(false);
  const [pendingRunCmd, setPendingRunCmd] = useState('');
  const [uploading, setUploading] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  // Simulation Recording States
  const [recordingStatus, setRecordingStatus] = useState<RecordingStatus>('idle');
  const [currentRecordingId, setCurrentRecordingId] = useState<string | null>(null);
  const [recordingDuration, setRecordingDuration] = useState(0);
  const [sampleCount, setSampleCount] = useState(0);
  const [eventCount, setEventCount] = useState(0);

  // Refs for high performance buffering
  const samplesRef = useRef<AircraftTrackSample[]>([]);
  const eventsRef = useRef<SimulationEvent[]>([]);
  const commandsRef = useRef<CommandLogEntry[]>([]);
  const conflictsRef = useRef<ConflictLogEntry[]>([]);

  const recordingStatusRef = useRef<RecordingStatus>('idle');
  const recordingIdRef = useRef<string | null>(null);
  const lastFlushTimeRef = useRef<number>(0);
  const activeConflictsRef = useRef<Set<string>>(new Set());

  // Keep refs in sync with state
  useEffect(() => {
    recordingStatusRef.current = recordingStatus;
  }, [recordingStatus]);

  useEffect(() => {
    recordingIdRef.current = currentRecordingId;
  }, [currentRecordingId]);

  // Auto-open recorder panel when simulation recording starts!
  useEffect(() => {
    if (recordingStatus === 'recording') {
      setIsRecorderOpen(true);
    }
  }, [recordingStatus]);

  // Clean up sendCommand monkeypatch on unmount
  useEffect(() => {
    return () => {
      const appInstance = (window as any).app;
      if (appInstance && (window as any)._originalSendCommand) {
        appInstance.sendCommand = (window as any)._originalSendCommand;
        delete (window as any)._originalSendCommand;
      }
    };
  }, []);

  // Format recording elapsed time
  const formatDuration = (seconds: number) => {
    const hrs = Math.floor(seconds / 3600);
    const mins = Math.floor((seconds % 3600) / 60);
    const secs = seconds % 60;
    return [
      hrs.toString().padStart(2, '0'),
      mins.toString().padStart(2, '0'),
      secs.toString().padStart(2, '0')
    ].join(':');
  };

  // Flush buffers function
  const flushBuffers = async () => {
    const recId = recordingIdRef.current;
    if (!recId) return;

    const samplesToFlush = [...samplesRef.current];
    const eventsToFlush = [...eventsRef.current];
    const commandsToFlush = [...commandsRef.current];
    const conflictsToFlush = [...conflictsRef.current];

    // Clear local buffers immediately to prevent double sends
    samplesRef.current = [];
    eventsRef.current = [];
    commandsRef.current = [];
    conflictsRef.current = [];

    try {
      if (samplesToFlush.length > 0) {
        await recordingApi.appendSamples(recId, samplesToFlush);
      }
      if (eventsToFlush.length > 0) {
        await recordingApi.appendEvents(recId, eventsToFlush);
      }
      if (commandsToFlush.length > 0) {
        await recordingApi.appendCommands(recId, commandsToFlush);
      }
      if (conflictsToFlush.length > 0) {
        await recordingApi.appendConflicts(recId, conflictsToFlush);
      }
    } catch (err: any) {
      console.error("Failed to flush telemetry buffers:", err);
    }
  };

  // Start simulation recording
  const startRecording = async () => {
    try {
      const selectedFile = files.find(f => f.fileName === selectedFileName);
      const payload = {
        scenarioFileName: selectedFile ? selectedFile.fileName : undefined,
        scenarioBaseName: selectedFile ? selectedFile.baseName || selectedFile.fileName.replace(/\.scn$/i, '') : undefined,
        icCommand: selectedFile ? selectedFile.icCommand.replace(/\.scn$/i, '') : undefined,
        route: "/simulations/live"
      };

      if (!selectedFile) {
        alert(t('launcher.noScenarioForRecording'));
      }

      setRecordingStatus('recording');
      setRecordingDuration(0);
      setSampleCount(0);
      setEventCount(0);

      // Clear refs
      samplesRef.current = [];
      eventsRef.current = [];
      commandsRef.current = [];
      conflictsRef.current = [];
      activeConflictsRef.current.clear();
      lastFlushTimeRef.current = Date.now();

      const res = await recordingApi.createRecording(payload);
      setCurrentRecordingId(res.recordingId);

      const simTime = (window as any).app?.getStateManager()?.getSimulationTime() || 0;
      const startEvent: SimulationEvent = {
        type: "recording_started",
        wallClock: new Date().toISOString(),
        t: simTime,
        message: "Recording started",
        data: payload
      };
      eventsRef.current.push(startEvent);
      setEventCount(1);

      // Monkeypatch sendCommand on global window.app
      const appInstance = (window as any).app;
      if (appInstance) {
        const originalSendCommand = appInstance.sendCommand;
        (window as any)._originalSendCommand = originalSendCommand;
        appInstance.sendCommand = (command: string) => {
          if (recordingIdRef.current) {
            const currentTime = appInstance.getStateManager()?.getSimulationTime() || 0;
            
            const newCmd: CommandLogEntry = {
              t: currentTime,
              wallClock: new Date().toISOString(),
              command: command,
              source: "command_console",
              sent: true
            };
            commandsRef.current.push(newCmd);

            const newEvent: SimulationEvent = {
              type: "command_sent",
              wallClock: new Date().toISOString(),
              t: currentTime,
              message: `Command sent: ${command}`,
              data: { command }
            };
            eventsRef.current.push(newEvent);
            setEventCount(prev => prev + 1);
          }
          return originalSendCommand.call(appInstance, command);
        };
      }
    } catch (err: any) {
      setRecordingStatus('failed');
      alert(tr('launcher.startRecordingFailed', { error: err.message }));
    }
  };

  // Stop simulation recording
  const stopRecording = async () => {
    const recId = currentRecordingId;
    if (!recId) return;

    try {
      const simTime = (window as any).app?.getStateManager()?.getSimulationTime() || 0;
      const stopEvent: SimulationEvent = {
        type: "recording_stopped",
        wallClock: new Date().toISOString(),
        t: simTime,
        message: "Recording stopped"
      };
      eventsRef.current.push(stopEvent);

      // Restore sendCommand
      const appInstance = (window as any).app;
      if (appInstance && (window as any)._originalSendCommand) {
        appInstance.sendCommand = (window as any)._originalSendCommand;
        delete (window as any)._originalSendCommand;
      }

      await flushBuffers();
      await recordingApi.stopRecording(recId);
      setRecordingStatus('stopped');
    } catch (err: any) {
      setRecordingStatus('failed');
      alert(tr('launcher.stopRecordingFailed', { error: err.message }));
    }
  };

  // Timer effect for elapsed duration and track position sampling
  useEffect(() => {
    let interval: any = null;
    if (recordingStatus === 'recording') {
      interval = setInterval(() => {
        setRecordingDuration(prev => prev + 1);

        const appInstance = (window as any).app;
        if (appInstance) {
          const state = appInstance.getState();
          const ac = state?.aircraftData;
          const simTime = appInstance.getStateManager()?.getSimulationTime() || 0;

          if (ac && ac.id && ac.id.length > 0) {
            const newSamples: AircraftTrackSample[] = [];
            for (let i = 0; i < ac.id.length; i++) {
              const callsign = ac.id[i];
              if (!callsign || callsign.trim() === '') continue;

              const isConflict = ac.inconf ? ac.inconf[i] : false;

              // Capture conflict states
              if (isConflict) {
                if (!activeConflictsRef.current.has(callsign)) {
                  activeConflictsRef.current.add(callsign);

                  const conflictEvent: SimulationEvent = {
                    type: "conflict",
                    wallClock: new Date().toISOString(),
                    t: simTime,
                    message: `Separation warning: Aircraft ${callsign} in conflict`,
                    data: { callsign }
                  };
                  eventsRef.current.push(conflictEvent);
                  setEventCount(prev => prev + 1);

                  const conflictLog: ConflictLogEntry = {
                    t: simTime,
                    wallClock: new Date().toISOString(),
                    callsign1: callsign,
                    callsign2: "UNKNOWN",
                    horizontalNm: 3.0,
                    verticalFt: 1000,
                    severity: "warning",
                    status: "active"
                  };
                  conflictsRef.current.push(conflictLog);
                }
              } else {
                activeConflictsRef.current.delete(callsign);
              }

              newSamples.push({
                t: simTime,
                wallClock: new Date().toISOString(),
                callsign,
                lat: ac.lat[i],
                lon: ac.lon[i],
                altitudeFt: ac.alt ? ac.alt[i] : null,
                speedKt: ac.tas ? ac.tas[i] : null,
                headingDeg: ac.trk ? ac.trk[i] : null,
                verticalSpeedFpm: ac.vs ? ac.vs[i] : null,
                status: 'active',
                conflictStatus: isConflict ? 'conflict' : 'normal',
                source: 'live_simulation'
              });
            }

            if (newSamples.length > 0) {
              samplesRef.current.push(...newSamples);
              setSampleCount(samplesRef.current.length);
            }
          }
        }

        // Periodic flush check
        const nowTime = Date.now();
        if (nowTime - lastFlushTimeRef.current >= 5000 || samplesRef.current.length >= 500) {
          flushBuffers();
          lastFlushTimeRef.current = nowTime;
        }
      }, 1000);
    }
    return () => {
      if (interval) clearInterval(interval);
    };
  }, [recordingStatus]);

  // Dragging states for Launcher Panel
  const [launcherPos, setLauncherPos] = useState({ x: 265, y: 15 });
  const [isLauncherDragging, setIsLauncherDragging] = useState(false);
  const [launcherDragStart, setLauncherDragStart] = useState({ x: 0, y: 0 });

  // Dragging states for Recorder Panel
  const [recorderPos, setRecorderPos] = useState({ x: 265, y: 395 });
  const [isRecorderDragging, setIsRecorderDragging] = useState(false);
  const [recorderDragStart, setRecorderDragStart] = useState({ x: 0, y: 0 });

  // Dragging handler for Launcher Panel
  const handleLauncherMouseDown = (e: React.MouseEvent) => {
    if (
      (e.target as HTMLElement).tagName === 'BUTTON' ||
      (e.target as HTMLElement).tagName === 'INPUT' ||
      (e.target as HTMLElement).closest('button')
    ) {
      return;
    }
    setIsLauncherDragging(true);
    setLauncherDragStart({
      x: e.clientX - launcherPos.x,
      y: e.clientY - launcherPos.y
    });
  };

  // Dragging handler for Recorder Panel
  const handleRecorderMouseDown = (e: React.MouseEvent) => {
    if (
      (e.target as HTMLElement).tagName === 'BUTTON' ||
      (e.target as HTMLElement).closest('button')
    ) {
      return;
    }
    setIsRecorderDragging(true);
    setRecorderDragStart({
      x: e.clientX - recorderPos.x,
      y: e.clientY - recorderPos.y
    });
  };

  useEffect(() => {
    const handleMouseMove = (e: MouseEvent) => {
      if (isLauncherDragging) {
        setLauncherPos({
          x: e.clientX - launcherDragStart.x,
          y: e.clientY - launcherDragStart.y
        });
      }
      if (isRecorderDragging) {
        setRecorderPos({
          x: e.clientX - recorderDragStart.x,
          y: e.clientY - recorderDragStart.y
        });
      }
    };

    const handleMouseUp = () => {
      setIsLauncherDragging(false);
      setIsRecorderDragging(false);
    };

    if (isLauncherDragging || isRecorderDragging) {
      document.addEventListener('mousemove', handleMouseMove);
      document.addEventListener('mouseup', handleMouseUp);
    }

    return () => {
      document.removeEventListener('mousemove', handleMouseMove);
      document.removeEventListener('mouseup', handleMouseUp);
    };
  }, [isLauncherDragging, launcherDragStart, isRecorderDragging, recorderDragStart]);

  // Inject trigger button into legacy left sidebar (.left-panel)
  useEffect(() => {
    const injectBtn = () => {
      const leftPanel = document.querySelector('.left-panel');
      if (leftPanel) {
        if (document.getElementById('simulation-launcher-sidebar-btns-container')) return;

        const container = document.createElement('div');
        container.id = 'simulation-launcher-sidebar-btns-container';
        container.style.width = '100%';
        container.style.padding = '0';
        container.style.margin = '0';
        leftPanel.insertBefore(container, leftPanel.firstChild);
        setSidebarContainer(container);
      }
    };

    injectBtn();
    const timer = setTimeout(injectBtn, 100);

    return () => {
      clearTimeout(timer);
      const container = document.getElementById('simulation-launcher-sidebar-btns-container');
      if (container) {
        container.remove();
      }
    };
  }, []);

  useEffect(() => {
    loadFiles();
  }, []);

  // Sync selectedFileName with initialFile parameter (handles both .scn and bare stem name)
  useEffect(() => {
    if (initialFile && files.length > 0) {
      const cleanParam = initialFile.toLowerCase().endsWith('.scn') ? initialFile.slice(0, -4) : initialFile;
      const matched = files.find(f => {
        const cleanFile = f.fileName.toLowerCase().endsWith('.scn') ? f.fileName.slice(0, -4) : f.fileName;
        return cleanFile === cleanParam;
      });
      if (matched) {
        setSelectedFileName(matched.fileName);
      }
    }
  }, [initialFile, files]);

  const loadFiles = () => {
    setLoading(true);
    scenarioFileApi.getScenarioFiles()
      .then(data => setFiles(data))
      .catch(err => setError(err.message))
      .finally(() => setLoading(false));
  };

  const selectedFile = files.find(f => f.fileName === selectedFileName);

  const filteredFiles = files.filter(f => f.fileName.toLowerCase().includes(searchQuery.toLowerCase()));

  const handleViewScn = () => {
    if (!selectedFileName) return;
    scenarioFileApi.getScenarioFileContent(selectedFileName)
      .then(data => {
        setScnContent(data.scnContent);
        setScnEditContent(data.scnContent);
        setScnSaveError('');
        setShowScnModal(true);
      })
      .catch(err => alert(err.message));
  };

  const handleSaveScn = async () => {
    if (!selectedFileName) return;
    setScnSaving(true);
    setScnSaveError('');
    try {
      await scenarioFileApi.updateScenarioFileContent(selectedFileName, scnEditContent);
      setScnContent(scnEditContent);
    } catch (e) {
      setScnSaveError((e as Error).message);
    } finally {
      setScnSaving(false);
    }
  };

  const handleDeleteScn = async () => {
    if (!selectedFileName) return;
    if (!window.confirm(tr('launcher.confirmDelete', { name: selectedFileName }))) return;
    try {
      await scenarioFileApi.deleteScenarioFile(selectedFileName);
      setSelectedFileName(null);
      loadFiles();
    } catch (e) {
      alert((e as Error).message);
    }
  };

  const copyToClipboard = (text: string) => {
    navigator.clipboard.writeText(text)
      .then(() => alert(tr('launcher.copied', { text })))
      .catch(() => alert(t('launcher.copyFailed')));
  };

  const getCommandInput = (): HTMLInputElement | null => {
    return document.getElementById('console-input') as HTMLInputElement;
  };

  const formatFileDate = (isoString: string): string => formatDateTime(isoString, language);

  const handleImportScenarioClick = () => {
    fileInputRef.current?.click();
  };

  const handleImportScenarioFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = ''; // allow re-selecting the same file later
    if (!file) return;

    if (!file.name.toLowerCase().endsWith('.scn')) {
      alert(t('launcher.onlyScn'));
      return;
    }

    const existing = files.find(f => f.fileName.toLowerCase() === file.name.toLowerCase());
    if (existing && !window.confirm(tr('launcher.confirmOverwrite', { name: file.name }))) {
      return;
    }

    setUploading(true);
    try {
      const result = await scenarioFileApi.uploadScenarioFile(file);
      loadFiles();
      setSelectedFileName(result.file.fileName);
    } catch (err) {
      alert(tr('launcher.importFailed', { error: (err as Error).message }));
    } finally {
      setUploading(false);
    }
  };

  const doRunIC = async (cleanCmd: string) => {
    const input = getCommandInput();
    if (input) {
      // Populate the console input for a visual record, but send the
      // command ourselves below so we can surface a clear error if the
      // simulation engine isn't actually there to receive it.
      input.value = cleanCmd;
      input.dispatchEvent(new Event('input', { bubbles: true }));
    }

    try {
      const response = await fetch('/api/simulation/command', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ command: cleanCmd })
      });
      const result = await response.json();
      if (!result.success) {
        alert(
          tr('launcher.runFailed', { cmd: cleanCmd, error: result.error || t('launcher.commandFailed') }) +
          '\n\n' + t('launcher.runFailedHint')
        );
        return;
      }
    } catch (err: any) {
      alert(tr('launcher.runFailed', { cmd: cleanCmd, error: err.message }));
      return;
    }

    if (recordingStatusRef.current === 'recording') {
      const simTime = (window as any).app?.getStateManager()?.getSimulationTime() || 0;
      const cmdLog: CommandLogEntry = {
        t: simTime,
        wallClock: new Date().toISOString(),
        command: cleanCmd,
        source: "scenario_launcher",
        sent: true
      };
      commandsRef.current.push(cmdLog);

      const runEvent: SimulationEvent = {
        type: "ic_command_sent",
        wallClock: new Date().toISOString(),
        t: simTime,
        message: `IC command executed: ${cleanCmd}`,
        data: { command: cleanCmd }
      };
      eventsRef.current.push(runEvent);
      setEventCount(prev => prev + 1);
    }
  };

  const handleRunIC = () => {
    if (!selectedFile) return;
    const cleanCmd = selectedFile.icCommand.replace(/\.scn$/i, '');
    setPendingRunCmd(cleanCmd);
    setShowRunConfirm(true);
  };

  // Render trigger buttons inside legacy sidebar via Portal.
  // Khu vực này nằm trong DOM của màn hình bản đồ nên mang data-theme="dark" để token luôn tối.
  const sidebarBtnsPortal = sidebarContainer ? ReactDOM.createPortal(
    <div className="launcher-sidebar" data-theme="dark">
      <Button
        onClick={() => setIsLauncherOpen(prev => !prev)}
        active={isLauncherOpen}
        icon="fa-folder-open"
        aria-expanded={isLauncherOpen}
      >
        <span className="launcher-sidebar__label">{t('launcher.sidebar.launcher')}</span>
        <i className={`fa-solid ${isLauncherOpen ? 'fa-chevron-left' : 'fa-chevron-right'} launcher-sidebar__chevron`} aria-hidden="true" />
      </Button>

      <Button
        onClick={() => setIsRecorderOpen(prev => !prev)}
        active={isRecorderOpen}
        icon="fa-circle-dot"
        aria-expanded={isRecorderOpen}
      >
        <span className="launcher-sidebar__label">{t('launcher.sidebar.recorder')}</span>
        {recordingStatus === 'recording' && (
          <StatusBadge tone="danger" dot label={t('launcher.status.recording')} />
        )}
        <i className={`fa-solid ${isRecorderOpen ? 'fa-chevron-left' : 'fa-chevron-right'} launcher-sidebar__chevron`} aria-hidden="true" />
      </Button>

      <Button
        onClick={() => setIsTimelineOpen(prev => !prev)}
        active={isTimelineOpen}
        icon="fa-clock-rotate-left"
        aria-expanded={isTimelineOpen}
      >
        <span className="launcher-sidebar__label">{t('launcher.sidebar.playback')}</span>
        <i className={`fa-solid ${isTimelineOpen ? 'fa-chevron-down' : 'fa-chevron-up'} launcher-sidebar__chevron`} aria-hidden="true" />
      </Button>
    </div>,
    sidebarContainer
  ) : null;

  const cleanIcCommand = selectedFile ? selectedFile.icCommand.replace(/\.scn$/i, '') : '';

  return (
    <>
      {/* Sidebar buttons rendered via portal */}
      {sidebarBtnsPortal}

      {/* Playback Timeline – fixed bar at bottom of screen */}
      {isTimelineOpen && <PlaybackTimeline onClose={() => setIsTimelineOpen(false)} />}

      {/* Lớp phủ trên màn hình bản đồ: luôn dùng bộ token tối */}
      <div className="launcher-root" data-theme="dark">
        {/* Panel 1: Floating Draggable Scenario Launcher */}
        {isLauncherOpen && (
          <section
            className={`launcher-float ${isLauncherDragging ? 'is-dragging' : ''}`.trim()}
            style={{ top: `${launcherPos.y}px`, left: `${launcherPos.x}px` }}
            aria-label={t('launcher.title')}
          >
            <div className="launcher-float__header" onMouseDown={handleLauncherMouseDown}>
              <h3 className="launcher-float__title">
                <i className="fa-solid fa-folder-open" aria-hidden="true" />
                {t('launcher.title')}
              </h3>
              <Button variant="ghost" size="sm" iconOnly icon="fa-xmark" title={t('common.close')} aria-label={t('common.close')} onClick={() => setIsLauncherOpen(false)} />
            </div>

            <div className="launcher-float__body">
              <Input
                size="sm"
                placeholder={t('launcher.searchPlaceholder')}
                value={searchQuery}
                onChange={e => setSearchQuery(e.target.value)}
                aria-label={t('launcher.searchPlaceholder')}
              />

              <div className="launcher-files">
                {loading && <LoadingState />}
                {!loading && error && <Alert tone="danger" title={t('launcher.loadError')}>{error}</Alert>}
                {!loading && !error && filteredFiles.length === 0 && (
                  <EmptyState compact title={files.length === 0 ? t('launcher.empty') : t('launcher.noMatch')} />
                )}
                {!loading && !error && filteredFiles.length > 0 && (
                  <div className="ui-list" role="listbox" aria-label={t('launcher.title')}>
                    {filteredFiles.map(f => (
                      <button
                        type="button"
                        key={f.fileName}
                        role="option"
                        aria-selected={selectedFileName === f.fileName}
                        className={`ui-list__item ${selectedFileName === f.fileName ? 'is-selected' : ''}`.trim()}
                        onClick={() => setSelectedFileName(f.fileName)}
                      >
                        <div className="ui-list__title">
                          <span className="launcher-files__name">{f.fileName}</span>
                          <span className="launcher-files__date">{formatFileDate(f.updatedAt)}</span>
                        </div>
                      </button>
                    ))}
                  </div>
                )}
              </div>

              {selectedFile && (
                <div className="launcher-float__section">
                  <DefinitionList
                    columns={1}
                    items={[
                      { label: t('launcher.selectedFile'), value: selectedFile.fileName, mono: true },
                      { label: t('launcher.baseName'), value: selectedFile.baseName || selectedFile.fileName.replace(/\.scn$/i, ''), mono: true },
                      { label: t('launcher.command'), value: <pre className="ui-code launcher-command">{cleanIcCommand}</pre> },
                    ]}
                  />

                  <div className="launcher-actions">
                    <Button icon="fa-file-lines" onClick={handleViewScn}>
                      {isAdmin ? t('launcher.editScn') : t('launcher.viewScn')}
                    </Button>

                    {isAdmin ? (
                      <Button variant="danger" icon="fa-trash" onClick={handleDeleteScn}>{t('launcher.deleteScn')}</Button>
                    ) : (
                      <Button icon="fa-copy" onClick={() => copyToClipboard(cleanIcCommand)}>{t('launcher.copyCommand')}</Button>
                    )}

                    <input
                      ref={fileInputRef}
                      type="file"
                      accept=".scn"
                      className="u-hidden"
                      onChange={handleImportScenarioFile}
                    />
                    <Button icon="fa-upload" onClick={handleImportScenarioClick} disabled={uploading} loading={uploading}>
                      {uploading ? t('launcher.importing') : t('launcher.import')}
                    </Button>
                    <Button variant="primary" icon="fa-play" onClick={handleRunIC}>{t('launcher.run')}</Button>
                  </div>
                </div>
              )}
            </div>
          </section>
        )}

        {/* Panel 2: Floating Draggable Simulation Recorder */}
        {isRecorderOpen && (
          <section
            className={`launcher-float ${isRecorderDragging ? 'is-dragging' : ''}`.trim()}
            style={{ top: `${recorderPos.y}px`, left: `${recorderPos.x}px` }}
            aria-label={t('launcher.recorder.title')}
          >
            <div className="launcher-float__header" onMouseDown={handleRecorderMouseDown}>
              <h3 className="launcher-float__title">
                <i className="fa-solid fa-circle-dot" aria-hidden="true" />
                {t('launcher.recorder.title')}
              </h3>
              <Button variant="ghost" size="sm" iconOnly icon="fa-xmark" title={t('common.close')} aria-label={t('common.close')} onClick={() => setIsRecorderOpen(false)} />
            </div>

            <div className="launcher-float__body">
              <div className="u-flex-between">
                <span className="u-semibold">{t('common.status')}</span>
                <StatusBadge
                  tone={RECORDING_TONE[recordingStatus]}
                  dot={recordingStatus === 'recording'}
                  label={t(`launcher.status.${recordingStatus}`)}
                />
              </div>

              <div className="launcher-stats">
                <Stat label={t('launcher.recorder.duration')} value={formatDuration(recordingDuration)} />
                <Stat
                  label={t('launcher.recorder.samples')}
                  value={sampleCount}
                  hint={`${eventCount} ${t('launcher.recorder.events')}`}
                />
              </div>

              {currentRecordingId && (
                <DefinitionList
                  columns={1}
                  items={[{ label: t('launcher.recorder.id'), value: currentRecordingId, mono: true }]}
                />
              )}

              <div className="launcher-actions launcher-actions--3">
                <Button
                  variant="danger"
                  icon="fa-circle-dot"
                  onClick={startRecording}
                  disabled={recordingStatus === 'recording'}
                >
                  {t('launcher.recorder.record')}
                </Button>
                <Button icon="fa-stop" onClick={stopRecording} disabled={recordingStatus !== 'recording'}>
                  {t('launcher.recorder.stop')}
                </Button>
                <Button icon="fa-list" onClick={() => window.open('/replay', '_blank')}>
                  {t('launcher.recorder.recordings')}
                </Button>
              </div>

              {recordingStatus === 'stopped' && currentRecordingId && (
                <Button
                  block
                  icon="fa-circle-play"
                  onClick={() => window.open(`/replay?recordingId=${currentRecordingId}`, '_blank')}
                >
                  {t('launcher.recorder.openReplay')}
                </Button>
              )}

              <div className="launcher-disclaimer">{t('launcher.recorder.disclaimer')}</div>
            </div>
          </section>
        )}

        {/* Scn View / Edit Modal */}
        <div className="launcher-modal-layer launcher-scn-modal">
          <Modal
            open={showScnModal}
            wide
            onClose={() => setShowScnModal(false)}
            title={(
              <span className="u-flex">
                <span className="u-mono">{selectedFileName}</span>
                {isAdmin && <StatusBadge tone="warning" label={t('launcher.scn.editable')} />}
              </span>
            )}
            footer={isAdmin ? (
              <>
                <Button onClick={() => setShowScnModal(false)}>{t('common.close')}</Button>
                <Button
                  variant="primary"
                  icon="fa-floppy-disk"
                  onClick={handleSaveScn}
                  disabled={scnSaving || scnEditContent === scnContent}
                  loading={scnSaving}
                >
                  {scnSaving ? t('launcher.scn.saving') : t('common.save')}
                </Button>
              </>
            ) : undefined}
          >
            {scnSaveError && <Alert tone="danger" title={t('launcher.scn.saveError')}>{scnSaveError}</Alert>}
            {isAdmin ? (
              <textarea
                className="ui-textarea launcher-scn-editor"
                value={scnEditContent}
                onChange={e => setScnEditContent(e.target.value)}
                spellCheck={false}
                aria-label={selectedFileName || ''}
              />
            ) : (
              <pre className="ui-code launcher-scn-view">{scnContent}</pre>
            )}
          </Modal>
        </div>

        {/* Run Scenario Confirmation Modal */}
        <div className="launcher-modal-layer">
          <Modal
            open={showRunConfirm}
            onClose={() => setShowRunConfirm(false)}
            title={t('launcher.runConfirm.title')}
            footer={(
              <>
                <Button onClick={() => setShowRunConfirm(false)}>{t('common.cancel')}</Button>
                <Button variant="primary" icon="fa-play" onClick={() => { setShowRunConfirm(false); doRunIC(pendingRunCmd); }}>
                  {t('common.run')}
                </Button>
              </>
            )}
          >
            <p className="u-mb-2">{t('launcher.runConfirm.body')}</p>
            <pre className="ui-code launcher-command">{pendingRunCmd}</pre>
          </Modal>
        </div>
      </div>
    </>
  );
};

export default ScenarioLauncher;
