import React, { useState, useEffect, useRef, useCallback } from 'react';
import '../styles/pages/misc.css';
import { badaApi, BadaAircraft } from '../services/badaApi';
import {
  monteCarloApi,
  MonteCarloJobSummary,
  MonteCarloJobDetail,
  MonteCarloJobResults,
  MonteCarloJobSummaryStats,
  MonteCarloStatsBlock,
  MonteCarloStudyType,
  ThreeNmSummary,
  ThreeNmTableRow,
  CreateMonteCarloJobPayload,
} from '../services/monteCarloApi';
import { useI18n } from '../i18n';
import { formatDateTime } from '../utils/format';
import {
  PageHeader, Panel, Tabs, DataTable, StatusBadge, Alert, Button, FormField, Input, Select, FormGrid, FormActions, DefinitionList,
} from '../components/ui';

const POLL_INTERVAL_MS = 2000;
const ACTIVE_STATES = new Set(['queued', 'running']);
const STUDY_TYPES: MonteCarloStudyType[] = ['p_wake', '3nm_der'];

/** Thay {tên} trong chuỗi i18n bằng giá trị. */
const fill = (s: string, vars: Record<string, string | number>) =>
  Object.entries(vars).reduce((acc, [k, v]) => acc.replace(`{${k}}`, String(v)), s);

type StatRow = { key: keyof MonteCarloStatsBlock; label: string };

function StatsTable({ markerTimeS, markerAltFt, liftoffTimeS }: {
  markerTimeS: MonteCarloStatsBlock | null;
  markerAltFt: MonteCarloStatsBlock | null;
  liftoffTimeS: MonteCarloStatsBlock | null;
}) {
  const { t } = useI18n();
  const rows: StatRow[] = [
    { key: 'min', label: 'Min' },
    { key: 'p05', label: 'P05' },
    { key: 'p50', label: t('monteCarlo.results.median') },
    { key: 'p95', label: 'P95' },
    { key: 'p99', label: 'P99' },
    { key: 'max', label: 'Max' },
  ];
  const fmt = (v: number | undefined, digits: number) => (v === undefined || v === null ? '—' : v.toFixed(digits));

  return (
    <DataTable
      rows={rows}
      rowKey={r => r.key}
      columns={[
        { key: 'label', header: t('monteCarlo.results.percentile'), render: r => <span className="u-semibold">{r.label}</span> },
        { key: 'markerT', header: t('monteCarlo.results.markerT'), align: 'right', render: r => fmt(markerTimeS?.[r.key], 2) },
        { key: 'markerAlt', header: t('monteCarlo.results.markerAlt'), align: 'right', render: r => fmt(markerAltFt?.[r.key], 1) },
        { key: 'liftoff', header: t('monteCarlo.results.liftoffT'), align: 'right', render: r => fmt(liftoffTimeS?.[r.key], 2) },
      ]}
    />
  );
}

function ThreeNmResultsTable({ summary }: { summary: ThreeNmSummary }) {
  const { t } = useI18n();
  const fmt = (v: number | null | undefined, digits: number) => (v === undefined || v === null ? '—' : v.toFixed(digits));
  const isRecommended = (row: ThreeNmTableRow) => {
    const rec = summary.recommended[row.group];
    return !!rec && rec.m_candidate_nm === row.m_candidate_nm;
  };
  const viol = (v: number | null | undefined) => (
    <span className={(v ?? 0) > 0.1 ? 'u-danger' : undefined}>{fmt(v, 2)}</span>
  );

  return (
    <div className="u-stack">
      <p className="u-sm u-muted">{fill(t('monteCarlo.threeNm.runwayLen'), { len: summary.runway_len_nm.toFixed(3) })}</p>
      <DataTable
        rows={summary.table}
        rowKey={(_, i) => i}
        compact
        className="monteCarlo-table-wide"
        columns={[
          {
            key: 'rec', header: '', width: 24,
            render: row => (isRecommended(row) ? <i className="fa-solid fa-check u-success" aria-hidden="true" /> : null),
          },
          { key: 'group', header: t('monteCarlo.threeNm.group'), render: row => row.group },
          { key: 'm', header: t('monteCarlo.threeNm.m'), align: 'right', render: row => row.m_candidate_nm.toFixed(1) },
          { key: 'n', header: t('monteCarlo.threeNm.n'), align: 'right', render: row => row.n_runs },
          { key: 'dsMean', header: t('monteCarlo.threeNm.dStartMean'), align: 'right', render: row => fmt(row.d_start?.mean, 3) },
          { key: 'dsP1', header: t('monteCarlo.threeNm.dStartP1'), align: 'right', render: row => fmt(row.d_start?.p1, 3) },
          { key: 'violStart', header: t('monteCarlo.threeNm.violStart'), align: 'right', render: row => viol(row.violation_rate_start_pct) },
          { key: 'dmMean', header: t('monteCarlo.threeNm.dMinMean'), align: 'right', render: row => fmt(row.d_min?.mean, 3) },
          { key: 'dmP1', header: t('monteCarlo.threeNm.dMinP1'), align: 'right', render: row => fmt(row.d_min?.p1, 3) },
          { key: 'violMin', header: t('monteCarlo.threeNm.violMin'), align: 'right', render: row => viol(row.violation_rate_min_pct) },
        ]}
      />
      <div className="monteCarlo-rec">
        <h4 className="u-semibold">{t('monteCarlo.threeNm.recommended')}</h4>
        {Object.entries(summary.recommended).map(([group, rec]) => (
          <p key={group} className="u-sm u-muted">
            <span className="u-semibold">{group}:</span>{' '}
            {rec
              ? fill(t('monteCarlo.threeNm.recLine'), { m: rec.m_candidate_nm.toFixed(1), leader: rec.leader_type ?? '—', follower: rec.follower_type ?? '—' })
              : t('monteCarlo.threeNm.noRec')}
          </p>
        ))}
      </div>
    </div>
  );
}

const MonteCarloPage: React.FC = () => {
  const { t, language } = useI18n();
  const [activeTab, setActiveTab] = useState<'new-run' | 'history'>('new-run');
  const [aircraftOptions, setAircraftOptions] = useState<BadaAircraft[]>([]);
  const [jobs, setJobs] = useState<MonteCarloJobSummary[]>([]);
  const [loadingJobs, setLoadingJobs] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // Launch form state
  const [studyType, setStudyType] = useState<MonteCarloStudyType>('p_wake');
  const [label, setLabel] = useState('HEAVY(B773) -> MEDIUM, VVDN RWY35R');
  const [aircraftType, setAircraftType] = useState('B773');
  const [nRuns, setNRuns] = useState(1000);
  const [nWorkers, setNWorkers] = useState(8);
  const [pWakeNm, setPWakeNm] = useState(6.065);
  const [mCandidatesText, setMCandidatesText] = useState('0.8, 1.2, 1.6');
  const [tDelayMinS, setTDelayMinS] = useState(3.0);
  const [tDelayMaxS, setTDelayMaxS] = useState(8.0);
  const [launching, setLaunching] = useState(false);

  // Tracked job (progress/results view shown under the form, or reached via History "Xem")
  const [trackedJobId, setTrackedJobId] = useState<string | null>(null);
  const [trackedJob, setTrackedJob] = useState<MonteCarloJobDetail | null>(null);
  const [trackedResults, setTrackedResults] = useState<MonteCarloJobResults | null>(null);

  const pollRef = useRef<any>(null);

  const refreshJobs = useCallback(async () => {
    setLoadingJobs(true);
    try {
      const list = await monteCarloApi.listJobs();
      setJobs(list);
    } catch (e: any) {
      setErrorMsg(e.message);
    } finally {
      setLoadingJobs(false);
    }
  }, []);

  useEffect(() => {
    badaApi.listAircraft({ fleetOnly: true }).then(setAircraftOptions).catch(() => setAircraftOptions([]));
    refreshJobs();
  }, [refreshJobs]);

  // Poll the tracked job while it's queued/running; stop and fetch results once it finishes.
  useEffect(() => {
    if (pollRef.current) {
      clearInterval(pollRef.current);
      pollRef.current = null;
    }
    if (!trackedJobId) return;

    const poll = async () => {
      try {
        const detail = await monteCarloApi.getJob(trackedJobId);
        setTrackedJob(detail);
        if (!ACTIVE_STATES.has(detail.status)) {
          if (pollRef.current) {
            clearInterval(pollRef.current);
            pollRef.current = null;
          }
          refreshJobs();
          if (detail.status === 'completed') {
            const results = await monteCarloApi.getJobResults(trackedJobId);
            setTrackedResults(results);
          }
        }
      } catch (e: any) {
        setErrorMsg(e.message);
      }
    };

    poll();
    pollRef.current = setInterval(poll, POLL_INTERVAL_MS);
    return () => {
      if (pollRef.current) {
        clearInterval(pollRef.current);
        pollRef.current = null;
      }
    };
  }, [trackedJobId, refreshJobs]);

  const handleLaunch = async () => {
    setLaunching(true);
    setErrorMsg(null);
    try {
      const payload: CreateMonteCarloJobPayload = studyType === '3nm_der'
        ? {
          label, studyType, nRuns, nWorkers,
          mCandidates: mCandidatesText.split(',').map(s => parseFloat(s.trim())).filter(v => !isNaN(v)),
          tDelayMinS, tDelayMaxS,
        }
        : { label, studyType, nRuns, nWorkers, aircraftType, pWakeNm };

      const res = await monteCarloApi.createJob(payload);
      setTrackedResults(null);
      setTrackedJob(null);
      setTrackedJobId(res.jobId);
      await refreshJobs();
    } catch (e: any) {
      setErrorMsg(e.message);
    } finally {
      setLaunching(false);
    }
  };

  const viewJob = (jobId: string) => {
    setTrackedResults(null);
    setTrackedJob(null);
    setTrackedJobId(jobId);
    setActiveTab('new-run');
  };

  const handleCancel = async (jobId: string) => {
    try {
      await monteCarloApi.cancelJob(jobId);
      refreshJobs();
      if (jobId === trackedJobId) {
        const detail = await monteCarloApi.getJob(jobId);
        setTrackedJob(detail);
      }
    } catch (e: any) {
      setErrorMsg(e.message);
    }
  };

  const handleDelete = async (jobId: string) => {
    try {
      await monteCarloApi.deleteJob(jobId);
      if (jobId === trackedJobId) {
        setTrackedJobId(null);
        setTrackedJob(null);
        setTrackedResults(null);
      }
      refreshJobs();
    } catch (e: any) {
      setErrorMsg(e.message);
    }
  };

  const hasActiveJob = jobs.some(j => ACTIVE_STATES.has(j.status));
  // p_wake: ~3.94s/run/worker (measured: 1000 runs / 8 workers = 492s wall-clock, 1 profile sim/run).
  // 3nm_der: ~22.53s/run/worker (measured: 1000 runs / 10 workers = 2253s wall-clock, 4 profile sims/run).
  const estSeconds = Math.round((nRuns / Math.max(1, nWorkers)) * (studyType === '3nm_der' ? 22.53 : 3.94));
  const estMinutes = Math.max(1, Math.round(estSeconds / 60));

  const isThreeNmResults = (r: MonteCarloJobResults): r is MonteCarloJobResults & { summary: ThreeNmSummary } =>
    r.studyType === '3nm_der';

  const studyTypeLabel = (st: string) => t(`monteCarlo.studyType.${st}`);
  const progressPct = trackedJob && trackedJob.progress.total > 0
    ? Math.round((trackedJob.progress.done / trackedJob.progress.total) * 100)
    : 0;

  return (
    <div className="fts-page">
      <PageHeader title={t('monteCarlo.title')} description={t('monteCarlo.description')} />

      {errorMsg && <Alert tone="danger" onClose={() => setErrorMsg(null)}>{errorMsg}</Alert>}

      <Tabs
        items={[
          { id: 'new-run', label: t('monteCarlo.tab.newRun'), icon: 'fa-play' },
          { id: 'history', label: t('monteCarlo.tab.history'), icon: 'fa-clock-rotate-left', count: jobs.length || undefined },
        ]}
        value={activeTab}
        onChange={id => setActiveTab(id as 'new-run' | 'history')}
      />

      {activeTab === 'new-run' && (
        <>
          <Panel title={t('monteCarlo.form.title')}>
            <div className="u-stack">
              <FormGrid>
                <FormField label={t('monteCarlo.form.studyType')} className="is-span-2">
                  <Select value={studyType} onChange={e => setStudyType(e.target.value as MonteCarloStudyType)}>
                    {STUDY_TYPES.map(st => (
                      <option key={st} value={st}>{studyTypeLabel(st)}</option>
                    ))}
                  </Select>
                </FormField>
                <FormField label={t('monteCarlo.form.label')} className="is-span-2">
                  <Input value={label} onChange={e => setLabel(e.target.value)} />
                </FormField>

                {studyType === 'p_wake' ? (
                  <>
                    <FormField label={t('monteCarlo.form.aircraftType')}>
                      <Select value={aircraftType} onChange={e => setAircraftType(e.target.value)}>
                        {aircraftOptions.length === 0 && <option value={aircraftType}>{aircraftType}</option>}
                        {aircraftOptions.map(a => (
                          <option key={a.code} value={a.code}>{a.code} — {a.manufacturerModel}</option>
                        ))}
                      </Select>
                    </FormField>
                    <FormField label={t('monteCarlo.form.pWakeNm')}>
                      <Input type="number" step="0.001" value={pWakeNm}
                        onChange={e => setPWakeNm(parseFloat(e.target.value) || 0)} />
                    </FormField>
                  </>
                ) : (
                  <>
                    <FormField label={t('monteCarlo.form.mCandidates')} className="is-span-2">
                      <Input value={mCandidatesText} onChange={e => setMCandidatesText(e.target.value)} placeholder="0.8, 1.2, 1.6" />
                    </FormField>
                    <FormField label={t('monteCarlo.form.tDelayMin')}>
                      <Input type="number" step="0.5" value={tDelayMinS}
                        onChange={e => setTDelayMinS(parseFloat(e.target.value) || 0)} />
                    </FormField>
                    <FormField label={t('monteCarlo.form.tDelayMax')}>
                      <Input type="number" step="0.5" value={tDelayMaxS}
                        onChange={e => setTDelayMaxS(parseFloat(e.target.value) || 0)} />
                    </FormField>
                  </>
                )}

                <FormField label={t('monteCarlo.form.nRuns')}>
                  <Input type="number" min={10} max={5000} value={nRuns}
                    onChange={e => setNRuns(parseInt(e.target.value, 10) || 10)} />
                </FormField>
                <FormField label={t('monteCarlo.form.nWorkers')}>
                  <Input type="number" min={1} max={16} value={nWorkers}
                    onChange={e => setNWorkers(parseInt(e.target.value, 10) || 1)} />
                </FormField>
              </FormGrid>

              {studyType === '3nm_der' && (
                <Alert tone="warning">{t('monteCarlo.form.tDelayNote')}</Alert>
              )}
              <p className="u-sm u-muted">
                {fill(t('monteCarlo.form.estimate'), { min: estMinutes, runs: nRuns, workers: nWorkers })}
                {hasActiveJob && ` ${t('monteCarlo.form.queueNote')}`}
              </p>

              <FormActions>
                <Button
                  variant="primary"
                  icon="fa-play"
                  onClick={handleLaunch}
                  loading={launching}
                  disabled={launching || (studyType === 'p_wake' && !aircraftType)}
                >
                  {launching ? t('monteCarlo.form.launching') : t('monteCarlo.form.launch')}
                </Button>
              </FormActions>
            </div>
          </Panel>

          {trackedJobId && trackedJob && (
            <Panel
              title={`${t('monteCarlo.job')}: ${trackedJob.config?.label || trackedJobId}`}
              actions={(
                <>
                  <StatusBadge status={trackedJob.status} dot={trackedJob.status === 'running'} />
                  {ACTIVE_STATES.has(trackedJob.status) && (
                    <Button size="sm" variant="danger" onClick={() => handleCancel(trackedJobId)}>
                      {t('monteCarlo.job.cancel')}
                    </Button>
                  )}
                </>
              )}
            >
              <div className="u-stack">
                {trackedJob.status === 'queued' && (
                  <p className="u-muted">
                    {fill(t('monteCarlo.job.queued'), {
                      pos: trackedJob.queuePosition ? fill(t('monteCarlo.job.queuePos'), { n: trackedJob.queuePosition }) : '',
                    })}
                  </p>
                )}
                {trackedJob.status === 'running' && (
                  <div className="monteCarlo-progress">
                    <span className="u-muted u-sm">{t('monteCarlo.job.progress')}</span>
                    <div className="ui-progress" role="progressbar" aria-valuenow={progressPct} aria-valuemin={0} aria-valuemax={100}>
                      <div className="ui-progress__bar" style={{ width: `${progressPct}%` }} />
                    </div>
                    <span className="u-num u-sm">{trackedJob.progress.done} / {trackedJob.progress.total} {t('monteCarlo.job.runs')}</span>
                  </div>
                )}
                {trackedJob.status === 'failed' && (
                  <Alert tone="danger" title={t('monteCarlo.job.error')}>{trackedJob.error}</Alert>
                )}
                {!ACTIVE_STATES.has(trackedJob.status) && trackedJob.status !== 'failed' && (
                  <DefinitionList
                    columns={3}
                    items={[
                      { label: t('monteCarlo.form.studyType'), value: studyTypeLabel(trackedJob.config.studyType) },
                      { label: t('monteCarlo.form.nRuns'), value: trackedJob.config.nRuns },
                      { label: t('common.createdAt'), value: formatDateTime(trackedJob.createdAt, language) },
                    ]}
                  />
                )}
              </div>
            </Panel>
          )}

          {trackedResults && (
            <Panel title={t('monteCarlo.results')} flush={!isThreeNmResults(trackedResults)}>
              {isThreeNmResults(trackedResults) ? (
                <ThreeNmResultsTable summary={trackedResults.summary} />
              ) : (
                <>
                  <p className="u-sm u-muted u-p-4">
                    {(() => {
                      const s = trackedResults.summary as MonteCarloJobSummaryStats;
                      return fill(t('monteCarlo.results.counts'), {
                        valid: s.nValid, total: s.nTotal, error: s.nError, deleted: s.nDeletedEarly, noMarker: s.nNoMarkerReached,
                      });
                    })()}
                  </p>
                  <StatsTable
                    markerTimeS={(trackedResults.summary as MonteCarloJobSummaryStats).markerTimeS}
                    markerAltFt={(trackedResults.summary as MonteCarloJobSummaryStats).markerAltFt}
                    liftoffTimeS={(trackedResults.summary as MonteCarloJobSummaryStats).liftoffTimeS}
                  />
                </>
              )}
            </Panel>
          )}
        </>
      )}

      {activeTab === 'history' && (
        <Panel
          title={t('monteCarlo.history.title')}
          flush
          actions={<Button size="sm" icon="fa-rotate" onClick={refreshJobs} loading={loadingJobs}>{t('common.refresh')}</Button>}
        >
          <DataTable
            rows={jobs}
            rowKey={j => j.jobId}
            loading={loadingJobs && jobs.length === 0}
            emptyText={t('monteCarlo.history.empty')}
            columns={[
              { key: 'label', header: t('monteCarlo.col.label'), render: j => <span className="u-semibold">{j.label}</span>, wrap: true },
              { key: 'studyType', header: t('monteCarlo.form.studyType'), render: j => <span className="u-muted">{studyTypeLabel(j.studyType)}</span> },
              {
                key: 'params', header: t('monteCarlo.col.params'),
                render: j => (j.studyType === '3nm_der' ? (j.mCandidates || []).map(m => m.toFixed(1)).join(', ') + ' NM' : j.aircraftType),
              },
              { key: 'nRuns', header: t('monteCarlo.col.nRuns'), align: 'right', render: j => j.nRuns },
              { key: 'status', header: t('common.status'), render: j => <StatusBadge status={j.status} dot={j.status === 'running'} /> },
              { key: 'createdAt', header: t('common.createdAt'), render: j => formatDateTime(j.createdAt, language) || <span className="u-faint">—</span> },
              {
                key: 'actions', header: t('common.actions'), align: 'right',
                render: j => (
                  <span className="u-flex">
                    <Button size="sm" variant="link" onClick={() => viewJob(j.jobId)}>{t('common.view')}</Button>
                    {ACTIVE_STATES.has(j.status) ? (
                      <Button size="sm" variant="danger" onClick={() => handleCancel(j.jobId)}>{t('common.cancel')}</Button>
                    ) : (
                      <Button size="sm" variant="ghost" onClick={() => handleDelete(j.jobId)}>{t('common.delete')}</Button>
                    )}
                  </span>
                ),
              },
            ]}
          />
        </Panel>
      )}
    </div>
  );
};

export default MonteCarloPage;
