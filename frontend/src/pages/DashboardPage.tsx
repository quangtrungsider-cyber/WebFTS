import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useI18n } from '../i18n';
import { aixmApi } from '../services/aixmApi';
import { AixmDataset, Scenario, Study } from '../types/models';
import { formatDateTime } from '../utils/format';
import {
  PageHeader, Panel, DataTable, StatusBadge, EmptyState, LoadingState, Alert, Button, Stat, StatRow, DefinitionList,
} from '../components/ui';

interface RunMetadata {
  runId?: string;
  scenarioName?: string;
  scenarioFileName?: string;
  status?: string;
  startedAt?: string;
  stoppedAt?: string | null;
  sampleCount?: number;
}

interface DashboardSummary {
  studies: { total: number; recent: Study[] };
  scenarios: { total: number; frozen: number; recent: Scenario[] };
  recordings: { total: number; latest: RunMetadata[] };
  kpi: { resultCount: number; latest: unknown[] };
  aixm: { activeDatasetId: string | null; validationStatus: string };
  system: { apiStatus: string; generatedAt: string };
}

const durationLabel = (run: RunMetadata): string => {
  if (!run.startedAt || !run.stoppedAt) return '';
  const ms = new Date(run.stoppedAt).getTime() - new Date(run.startedAt).getTime();
  if (!Number.isFinite(ms) || ms < 0) return '';
  const min = Math.round(ms / 60000);
  return min < 60 ? `${min} min` : `${Math.floor(min / 60)} h ${min % 60} min`;
};

const DashboardPage = () => {
  const navigate = useNavigate();
  const { t, language } = useI18n();
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [activeDataset, setActiveDataset] = useState<AixmDataset | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let cancelled = false;
    Promise.all([
      fetch('/api/dashboard/summary').then(res => {
        if (!res.ok) throw new Error(String(res.status));
        return res.json() as Promise<DashboardSummary>;
      }),
      aixmApi.getDatasets().catch(() => [] as AixmDataset[]),
    ])
      .then(([data, datasets]) => {
        if (cancelled) return;
        setSummary(data);
        const active = datasets.find(d => String(d.id) === String(data.aixm?.activeDatasetId)) || datasets.find(d => d.status === 'ACTIVE') || null;
        setActiveDataset(active);
      })
      .catch(() => { if (!cancelled) setError(t('dashboard.loadError')); })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, []);

  const fmt = (iso?: string | null) => formatDateTime(iso, language);
  const studiesInProgress = (summary?.studies.recent || []).filter(s => s.status !== 'archived');
  const recentScenarios = summary?.scenarios.recent || [];
  const latestRuns = summary?.recordings.latest || [];

  return (
    <div className="fts-page">
      <PageHeader title={t('dashboard.title')} description={t('dashboard.description')} />

      {loading && <LoadingState />}
      {!loading && error && <Alert tone="danger">{error}</Alert>}

      {!loading && summary && (
        <>
          <Panel>
            <StatRow>
              <Stat label={t('dashboard.studiesTotal')} value={summary.studies.total} hint={studiesInProgress.length ? `${studiesInProgress.length} ${t('dashboard.inProgress')}` : undefined} />
              <Stat label={t('dashboard.scenariosTotal')} value={summary.scenarios.total} hint={summary.scenarios.frozen ? `${summary.scenarios.frozen} ${t('dashboard.scenariosFrozen')}` : undefined} />
              <Stat label={t('dashboard.recordingsTotal')} value={summary.recordings.total} />
              <Stat label={t('dashboard.kpiTotal')} value={summary.kpi.resultCount} />
            </StatRow>
          </Panel>

          <div className="u-grid-2-1">
            <div className="u-stack">
              <Panel
                title={t('dashboard.currentStudies')}
                flush
                actions={<Button variant="link" onClick={() => navigate('/studies')}>{t('dashboard.viewAll')}</Button>}
              >
                {studiesInProgress.length === 0 ? (
                  <EmptyState compact title={t('dashboard.currentStudiesEmpty')} />
                ) : (
                  <DataTable
                    rows={studiesInProgress}
                    rowKey={s => s.id}
                    onRowClick={() => navigate('/studies')}
                    columns={[
                      { key: 'name', header: t('dashboard.col.study'), render: s => <span className="u-semibold">{s.name}</span>, wrap: true },
                      { key: 'type', header: t('common.type'), render: s => t(`studyType.${s.type}`) },
                      { key: 'area', header: t('dashboard.col.airport'), render: s => s.area || <span className="u-faint">—</span> },
                      { key: 'status', header: t('common.status'), render: s => <StatusBadge status={s.status} /> },
                      { key: 'updatedAt', header: t('common.updatedAt'), render: s => fmt(s.updatedAt), align: 'right' },
                    ]}
                  />
                )}
              </Panel>

              <Panel
                title={t('dashboard.recentScenarios')}
                flush
                actions={<Button variant="link" onClick={() => navigate('/scenarios')}>{t('dashboard.viewAll')}</Button>}
              >
                {recentScenarios.length === 0 ? (
                  <EmptyState compact title={t('dashboard.recentScenariosEmpty')} />
                ) : (
                  <DataTable
                    rows={recentScenarios}
                    rowKey={s => s.id}
                    onRowClick={() => navigate('/scenarios')}
                    columns={[
                      { key: 'name', header: t('dashboard.col.scenario'), render: s => <span className="u-semibold">{s.name}</span>, wrap: true },
                      { key: 'type', header: t('common.type'), render: s => <StatusBadge status={s.type} /> },
                      { key: 'airport', header: t('dashboard.col.airport'), render: s => s.airport || s.airspace || <span className="u-faint">—</span> },
                      { key: 'status', header: t('common.status'), render: s => <StatusBadge status={s.status} /> },
                      { key: 'updatedAt', header: t('common.updatedAt'), render: s => fmt(s.updatedAt), align: 'right' },
                    ]}
                  />
                )}
              </Panel>
            </div>

            <div className="u-stack">
              <Panel
                title={t('dashboard.aeroData')}
                actions={<Button variant="link" onClick={() => navigate('/aixm-manager')}>{t('common.open')}</Button>}
              >
                {!activeDataset ? (
                  <EmptyState compact title={t('dashboard.aeroDataNone')} />
                ) : (
                  <DefinitionList
                    columns={1}
                    items={[
                      { label: t('dashboard.activeDataset'), value: activeDataset.version },
                      { label: t('dashboard.effectiveDate'), value: activeDataset.effective },
                      { label: t('dashboard.importedDate'), value: activeDataset.imported },
                      { label: t('dashboard.validation'), value: <StatusBadge status={summary.aixm.validationStatus} /> },
                    ]}
                  />
                )}
              </Panel>

              <Panel
                title={t('dashboard.latestRuns')}
                flush
                actions={<Button variant="link" onClick={() => navigate('/replay')}>{t('dashboard.viewAll')}</Button>}
              >
                {latestRuns.length === 0 ? (
                  <EmptyState compact title={t('dashboard.latestRunsEmpty')} />
                ) : (
                  <DataTable
                    compact
                    rows={latestRuns}
                    rowKey={(r, i) => r.runId || String(i)}
                    onRowClick={() => navigate('/replay')}
                    columns={[
                      { key: 'scenario', header: t('dashboard.col.run'), render: r => r.scenarioName || r.scenarioFileName || r.runId || '—', wrap: true },
                      { key: 'startedAt', header: t('dashboard.col.startedAt'), render: r => fmt(r.startedAt) },
                      { key: 'duration', header: t('dashboard.col.duration'), render: r => durationLabel(r), align: 'right' },
                      { key: 'status', header: t('common.status'), render: r => <StatusBadge status={r.status} /> },
                    ]}
                  />
                )}
              </Panel>
            </div>
          </div>
        </>
      )}
    </div>
  );
};

export default DashboardPage;
