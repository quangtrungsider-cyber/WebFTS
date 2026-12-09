import React, { useState } from 'react';
import {
  ReplayRecordingSummary,
  ReplayAircraftFrame,
  ReplayEvent,
  ReplayCommand,
  ReplayConflict
} from '../../types/replay';
import { useI18n } from '../../i18n';
import { formatDateTime } from '../../utils/format';
import { Panel, Tabs, DataTable, DefinitionList, StatusBadge, EmptyState, Alert } from '../../components/ui';

interface ReplayDetailPanelProps {
  metadata: ReplayRecordingSummary | null;
  currentFrames: ReplayAircraftFrame[];
  events: ReplayEvent[];
  commands: ReplayCommand[];
  conflicts: ReplayConflict[];
  currentT: number;
  selectedCallsign: string | null;
  onSelectCallsign: (callsign: string | null) => void;
}

type DetailTab = 'metadata' | 'aircraft' | 'events' | 'commands' | 'conflicts';

export const ReplayDetailPanel: React.FC<ReplayDetailPanelProps> = ({
  metadata,
  currentFrames,
  events,
  commands,
  conflicts,
  currentT,
  selectedCallsign,
  onSelectCallsign
}) => {
  const { t, language } = useI18n();
  const [activeTab, setActiveTab] = useState<DetailTab>('metadata');

  // Format time t in seconds to HH:MM:SS
  const formatTime = (secs: number) => {
    const h = Math.floor(secs / 3600);
    const m = Math.floor((secs % 3600) / 60);
    const s = Math.floor(secs % 60);
    return `${h.toString().padStart(2, '0')}:${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`;
  };

  const isCurrent = (tt: number) => Math.abs(tt - currentT) <= 5;
  const logItemClass = (tt: number, extra?: string) =>
    ['replay-log__item', isCurrent(tt) ? 'is-current' : '', extra || ''].filter(Boolean).join(' ');

  const fmtNum = (v: number | null | undefined, digits = 0) =>
    v !== undefined && v !== null ? (digits ? v.toFixed(digits) : Math.round(v).toLocaleString()) : '—';

  const tabs = [
    { id: 'metadata', label: t('replay.tab.metadata'), icon: 'fa-circle-info' },
    { id: 'aircraft', label: t('replay.tab.aircraft'), icon: 'fa-plane', count: currentFrames.length },
    { id: 'events', label: t('replay.tab.events'), icon: 'fa-list', count: events.length },
    { id: 'commands', label: t('replay.tab.commands'), icon: 'fa-terminal', count: commands.length },
    { id: 'conflicts', label: t('replay.tab.conflicts'), icon: 'fa-triangle-exclamation', count: conflicts.length },
  ];

  const bodyFlush = activeTab === 'aircraft';

  return (
    <Panel fill flush className="replay-detail">
      <Tabs items={tabs} value={activeTab} onChange={id => setActiveTab(id as DetailTab)} />

      <div className={`replay-detail__body ${bodyFlush ? 'replay-detail__body--flush' : ''}`.trim()}>
        {/* Tab 1: Metadata */}
        {activeTab === 'metadata' && (
          !metadata ? (
            <EmptyState compact title={t('replay.noMetadata')} />
          ) : (
            <div className="u-stack">
              <DefinitionList
                columns={1}
                items={[
                  { label: t('replay.meta.recordingId'), value: metadata.recordingId, mono: true },
                  ...(metadata.runId ? [{ label: t('replay.meta.runId'), value: metadata.runId, mono: true }] : []),
                  { label: t('replay.meta.scenarioName'), value: metadata.scenarioName ? <span className="u-semibold">{metadata.scenarioName}</span> : null },
                  { label: t('replay.meta.scenarioFile'), value: metadata.scenarioFileName, mono: true },
                  { label: t('replay.meta.scenarioBase'), value: metadata.scenarioBaseName, mono: true },
                  { label: t('replay.meta.icCommand'), value: metadata.icCommand, mono: true },
                  {
                    label: t('common.status'),
                    value: <StatusBadge status={metadata.status || 'recording'} tone={metadata.status === 'stopped' ? 'success' : 'warning'} />,
                  },
                  { label: t('replay.meta.startedAt'), value: formatDateTime(metadata.startedAt, language) },
                  ...(metadata.stoppedAt ? [{ label: t('replay.meta.stoppedAt'), value: formatDateTime(metadata.stoppedAt, language) }] : []),
                ]}
              />

              <Alert tone="warning" title={t('replay.limitations')}>
                {metadata.limitations && metadata.limitations.length > 0 ? (
                  <ul className="u-sm">
                    {metadata.limitations.map((lim, idx) => (
                      <li key={idx}>{lim}</li>
                    ))}
                  </ul>
                ) : (
                  <span className="u-sm">{t('replay.limitationsDefault')}</span>
                )}
              </Alert>
            </div>
          )
        )}

        {/* Tab 2: Aircraft */}
        {activeTab === 'aircraft' && (
          <DataTable
            compact
            rows={currentFrames}
            rowKey={f => f.callsign}
            selectedKey={selectedCallsign}
            onRowClick={f => onSelectCallsign(selectedCallsign === f.callsign ? null : f.callsign)}
            emptyText={t('replay.noAircraft')}
            columns={[
              {
                key: 'callsign', header: t('replay.col.callsign'),
                render: f => {
                  const isConflict = f.conflictStatus === 'conflict' || f.conflictStatus === 'stca';
                  return (
                    <span className={`u-semibold u-mono ${isConflict ? 'u-danger' : ''}`.trim()}>
                      {f.callsign}
                      {isConflict && <i className="fa-solid fa-triangle-exclamation" title={t('replay.conflictAlert')} aria-hidden="true" />}
                    </span>
                  );
                },
              },
              { key: 'alt', header: t('replay.col.altitude'), align: 'right', render: f => fmtNum(f.altitudeFt) },
              { key: 'spd', header: t('replay.col.speed'), align: 'right', render: f => fmtNum(f.speedKt) },
              { key: 'hdg', header: t('replay.col.heading'), align: 'right', render: f => fmtNum(f.headingDeg) },
              {
                key: 'status', header: t('common.status'),
                render: f => <StatusBadge status={f.status || 'active'} tone={f.status === 'airborne' ? 'success' : 'danger'} />,
              },
            ]}
          />
        )}

        {/* Tab 3: Events */}
        {activeTab === 'events' && (
          events.length === 0 ? (
            <EmptyState compact title={t('replay.noEvents')} />
          ) : (
            <div className="replay-log">
              {events.map((e, idx) => (
                <div key={e.id || idx} className={logItemClass(e.t)}>
                  <div className="replay-log__head">
                    <span className="u-mono">{formatTime(e.t)}{e.wallClock ? ` (${e.wallClock.substring(11, 19)})` : ''}</span>
                    <span className="u-semibold">{e.type}</span>
                  </div>
                  <div className="replay-log__body">{e.message}</div>
                </div>
              ))}
            </div>
          )
        )}

        {/* Tab 4: Commands */}
        {activeTab === 'commands' && (
          commands.length === 0 ? (
            <EmptyState compact title={t('replay.noCommands')} />
          ) : (
            <div className="replay-log">
              {commands.map((c, idx) => {
                const isIc = c.command.toUpperCase().startsWith('IC');
                return (
                  <div key={c.id || idx} className={logItemClass(c.t)}>
                    <div className="replay-log__head">
                      <span className="u-mono">{formatTime(c.t)}</span>
                      <span className={c.sent ? 'u-success' : 'u-danger'}>{c.source || 'console'}</span>
                    </div>
                    <div className={`replay-log__body u-mono u-semibold ${isIc ? 'u-accent' : ''}`.trim()}>
                      {c.command}
                    </div>
                  </div>
                );
              })}
            </div>
          )
        )}

        {/* Tab 5: Conflicts */}
        {activeTab === 'conflicts' && (
          conflicts.length === 0 ? (
            <EmptyState compact title={t('replay.noConflicts')} />
          ) : (
            <div className="replay-log">
              {conflicts.map((c, idx) => (
                <div key={c.id || idx} className={logItemClass(c.t, 'replay-log__item--conflict')}>
                  <div className="replay-log__head">
                    <span className="u-mono">{t('replay.time')}: {formatTime(c.t)}</span>
                    <span>{t('replay.severity')}: {c.severity || 'STCA'}</span>
                  </div>
                  <div className="replay-log__pair">
                    <span>{c.callsign1}</span> – <span>{c.callsign2}</span>
                  </div>
                  <div className="replay-log__sep u-num">
                    <span>{t('replay.sepHoriz')}: {fmtNum(c.horizontalNm, 2)} NM</span>
                    <span>{t('replay.sepVert')}: {fmtNum(c.verticalFt)} ft</span>
                  </div>
                </div>
              ))}
            </div>
          )
        )}
      </div>
    </Panel>
  );
};
