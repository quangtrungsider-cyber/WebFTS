import React, { useState, useEffect } from 'react';
import { Link, useSearchParams, useNavigate } from 'react-router-dom';
import { kpiApi, KpiCatalogueEntry, KpiSummaryData } from '../services/kpiApi';
import { recordingApi } from '../services/recordingApi';
import { complianceApi } from '../services/complianceApi';
import { SimulationRecording, KpiRecordingAnalysisResult, KpiComparisonResult, KpiValue, ComplianceResult, ComplianceAirportInfo } from '../types/models';
import { useI18n } from '../i18n';
import { formatDateTime } from '../utils/format';
import {
  PageHeader, Panel, Toolbar, Tabs, DataTable, StatusBadge, EmptyState, Alert, Button,
  FormField, FormGrid, FormActions, Select, Input, Checkbox, DefinitionList, Stat, StatRow,
} from '../components/ui';
import type { BadgeTone } from '../components/ui';
import '../styles/pages/kpi.css';

/* Tông màu cho trạng thái KPI và kết luận tuân thủ; nhãn dịch qua kpi.status.* (hoặc status.* dùng chung). */
const KPI_TONE: Record<string, BadgeTone> = {
  normal: 'success', ok: 'success', pass: 'success',
  watch: 'info', info: 'info',
  high: 'warning', warning: 'warning', incomplete: 'warning',
  critical: 'danger', error: 'danger', violation: 'danger', fail: 'danger',
};
const KPI_STATUS_KEYS = new Set([
  'normal', 'watch', 'high', 'critical', 'info', 'unavailable',
  'pass', 'fail', 'violation', 'incomplete', 'unsupported_ruleset', 'not_evaluated', 'not_applicable',
]);

const KpiBadge: React.FC<{ status?: string | null; label?: React.ReactNode }> = ({ status, label }) => {
  const { t } = useI18n();
  const key = (status || '').toString().toLowerCase();
  return (
    <StatusBadge
      status={status}
      tone={KPI_TONE[key] || 'neutral'}
      label={label ?? (KPI_STATUS_KEYS.has(key) ? t(`kpi.status.${key}`) : undefined)}
    />
  );
};

const KPI_CATEGORIES = ['workload', 'traffic', 'conflict', 'command_intervention', 'data_quality', 'replay'] as const;
const KPI_STATUSES = ['normal', 'watch', 'high', 'critical', 'info', 'warning', 'unavailable'] as const;
const WORKFLOW_STEPS = ['scenario', 'record', 'replay', 'atwi', 'kpi', 'evidence'] as const;

// Bảng vector KPI chi tiết: tạm ẩn (giữ nguyên điều kiện hiển thị trước đây); đổi true để hiện lại.
const SHOW_KPI_VECTOR = false;

const KpiReportsPage: React.FC = () => {
  const { t, language } = useI18n();
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();

  // Visible tabs: overview, export (export also renders the merged former
  // 'from-recording' content). catalogue/atwi-workload/comparison are hidden from nav.
  const [activeTab, setActiveTab] = useState<string>('overview');

  // Recordings & Core States
  const [recordings, setRecordings] = useState<SimulationRecording[]>([]);
  const [loadingRecordings, setLoadingRecordings] = useState<boolean>(false);
  const [selectedRecordingId, setSelectedRecordingId] = useState<string>('');
  const [recordingSummary, setRecordingSummary] = useState<KpiSummaryData | null>(null);
  const [deletingRecording, setDeletingRecording] = useState<boolean>(false);

  // KPI Options Checklist
  const [includeAtwi, setIncludeAtwi] = useState<boolean>(true);
  const [includeTraffic, setIncludeTraffic] = useState<boolean>(true);
  const [includeConflict, setIncludeConflict] = useState<boolean>(true);
  const [includeCommands, setIncludeCommands] = useState<boolean>(true);
  const [includeDataQuality, setIncludeDataQuality] = useState<boolean>(true);
  const [saveResult, setSaveResult] = useState<boolean>(true);

  // Analysis State
  const [analyzingKpi, setAnalyzingKpi] = useState<boolean>(false);
  const [analysisResult, setAnalysisResult] = useState<KpiRecordingAnalysisResult | null>(null);
  const [kpiFilterCategory, setKpiFilterCategory] = useState<string>('all');
  const [kpiFilterStatus, setKpiFilterStatus] = useState<string>('all');

  // Catalogue State
  const [kpiCatalogue, setKpiCatalogue] = useState<KpiCatalogueEntry[]>([]);
  const [catalogueSearch, setCatalogueSearch] = useState<string>('');
  const [catalogueCategory, setCatalogueCategory] = useState<string>('all');

  // Comparison State
  const [baselineId, setBaselineId] = useState<string>('');
  const [alternativeId, setAlternativeId] = useState<string>('');
  const [comparing, setComparing] = useState<boolean>(false);
  const [comparisonResult, setComparisonResult] = useState<KpiComparisonResult | null>(null);

  // Compliance / Export State
  const [supportedAirports, setSupportedAirports] = useState<ComplianceAirportInfo[]>([]);
  const [evaluatingCompliance, setEvaluatingCompliance] = useState<boolean>(false);
  const [complianceResult, setComplianceResult] = useState<ComplianceResult | null>(null);
  const [downloadingComplianceFormat, setDownloadingComplianceFormat] = useState<'json' | 'docx' | null>(null);

  // Error States
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // Load recordings and catalogue on mount
  useEffect(() => {
    fetchRecordings();
    fetchCatalogue();
    complianceApi.getSupportedAirports().then(setSupportedAirports).catch(() => setSupportedAirports([]));
  }, []);

  // Parse Query Parameters
  useEffect(() => {
    const qRecordingId = searchParams.get('recordingId');
    const qTab = searchParams.get('tab');
    const qBaseline = searchParams.get('baseline');
    const qAlternative = searchParams.get('alternative');

    if (qRecordingId) {
      setActiveTab('export'); // 'from-recording' content now lives inside the 'export' tab
      setSelectedRecordingId(qRecordingId);
      fetchRecordingSummary(qRecordingId);
    } else if (qTab === 'comparison') {
      setActiveTab('comparison');
      if (qBaseline) setBaselineId(qBaseline);
      if (qAlternative) setAlternativeId(qAlternative);
    } else if (qTab) {
      setActiveTab(qTab);
    }
  }, [searchParams, recordings]);

  const fetchRecordings = async () => {
    setLoadingRecordings(true);
    try {
      const data = await recordingApi.getRecordings();
      setRecordings(data);
    } catch (e: any) {
      setErrorMsg(t('kpi.error.loadRecordings'));
    } finally {
      setLoadingRecordings(false);
    }
  };

  const fetchCatalogue = async () => {
    try {
      const data = await kpiApi.getKpiCatalogue();
      setKpiCatalogue(data);
    } catch (e) {
      console.error(e);
    }
  };

  const fetchRecordingSummary = async (recId: string) => {
    setErrorMsg(null);
    setAnalysisResult(null);
    try {
      const summary = await kpiApi.getKpiRecordingSummary(recId);
      setRecordingSummary(summary);
      if (summary.hasKpiResult) {
        // Automatically load existing results
        const existingResult = await kpiApi.getKpiRecordingResult(recId);
        setAnalysisResult(existingResult);
      }
    } catch (e: any) {
      setErrorMsg(`${t('kpi.error.loadSummary')} ${recId}.`);
    }
  };

  const handleRecordingChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    const recId = e.target.value;
    setSelectedRecordingId(recId);
    setRecordingSummary(null);
    setAnalysisResult(null);
    if (recId) {
      fetchRecordingSummary(recId);
    }
  };

  const handleDeleteRecording = async (recId: string) => {
    const label = formatRecordingLabel(recordings.find((r: any) => (r.id || r.recordingId) === recId) || {});
    if (!window.confirm(`${t('kpi.confirm.deleteRecording')}\n\n${label}`)) {
      return;
    }
    setDeletingRecording(true);
    setErrorMsg(null);
    try {
      await recordingApi.deleteRecording(recId);
      if (selectedRecordingId === recId) {
        setSelectedRecordingId('');
        setRecordingSummary(null);
        setAnalysisResult(null);
      }
      await fetchRecordings();
    } catch (e: any) {
      setErrorMsg(e.message || t('kpi.error.deleteRecording'));
    } finally {
      setDeletingRecording(false);
    }
  };

  const handleAnalyzeKpi = async () => {
    if (!selectedRecordingId) return;
    setAnalyzingKpi(true);
    setErrorMsg(null);
    try {
      const result = await kpiApi.analyzeKpiRecording(selectedRecordingId, {
        options: {
          includeAtwi,
          includeTraffic,
          includeConflict,
          includeCommands,
          includeDataQuality,
          saveResult
        }
      });
      setAnalysisResult(result);
      // Refresh summary to reflect generated result
      const summary = await kpiApi.getKpiRecordingSummary(selectedRecordingId);
      setRecordingSummary(summary);
    } catch (e: any) {
      setErrorMsg(e.message || t('kpi.error.analyze'));
    } finally {
      setAnalyzingKpi(false);
    }
  };

  const handleDeleteKpi = async () => {
    if (!selectedRecordingId) return;
    if (!window.confirm(t('kpi.confirm.deleteKpi'))) return;
    try {
      await kpiApi.deleteKpiRecordingResult(selectedRecordingId);
      setAnalysisResult(null);
      const summary = await kpiApi.getKpiRecordingSummary(selectedRecordingId);
      setRecordingSummary(summary);
    } catch (e: any) {
      setErrorMsg(e.message || t('kpi.error.deleteKpi'));
    }
  };

  const handleEvaluateCompliance = async () => {
    if (!selectedRecordingId) return;
    setEvaluatingCompliance(true);
    setErrorMsg(null);
    try {
      const result = await complianceApi.evaluateCompliance(selectedRecordingId, { saveResult: true });
      setComplianceResult(result);
    } catch (e: any) {
      setErrorMsg(e.message || t('kpi.error.compliance'));
    } finally {
      setEvaluatingCompliance(false);
    }
  };

  const handleDownloadCompliance = async (format: 'json' | 'docx') => {
    if (!selectedRecordingId) return;
    setDownloadingComplianceFormat(format);
    setErrorMsg(null);
    try {
      await complianceApi.downloadComplianceExport(selectedRecordingId, format);
    } catch (e: any) {
      setErrorMsg(e.message || `${t('kpi.error.download')} (${format}).`);
    } finally {
      setDownloadingComplianceFormat(null);
    }
  };

  const handleDeleteCompliance = async () => {
    if (!selectedRecordingId) return;
    if (!window.confirm(t('kpi.confirm.deleteCompliance'))) return;
    try {
      await complianceApi.deleteComplianceResult(selectedRecordingId);
      setComplianceResult(null);
    } catch (e: any) {
      setErrorMsg(e.message || t('kpi.error.deleteCompliance'));
    }
  };

  const handleCompare = async () => {
    if (!baselineId || !alternativeId) return;
    if (baselineId === alternativeId) {
      alert(t('kpi.compare.sameRecording'));
      return;
    }
    setComparing(true);
    setErrorMsg(null);
    try {
      const res = await kpiApi.compareKpiRecordings({
        baselineRecordingId: baselineId,
        alternativeRecordingId: alternativeId
      });
      setComparisonResult(res);
    } catch (e: any) {
      setErrorMsg(e.message || t('kpi.error.compare'));
    } finally {
      setComparing(false);
    }
  };

  // Human-readable recording label: "<scenario name> — <local date/time>", falling back
  // gracefully when scenario binding is missing (e.g. recordings started without selecting
  // a scenario file first).
  const formatRecordingLabel = (r: any): string => {
    const scenarioLabel = r.scenarioBaseName || r.scenarioFileName || r.scenarioName || t('kpi.recording.noScenario');
    const dateLabel = r.startedAt ? formatDateTime(r.startedAt, language) : '';
    return dateLabel ? `${scenarioLabel} — ${dateLabel}` : scenarioLabel;
  };

  const fmtValue = (v: number | string | boolean | null | undefined): string => {
    if (v === null || v === undefined) return '—';
    if (typeof v === 'boolean') return v ? t('common.yes') : t('common.no');
    return String(v);
  };

  const categoryLabel = (c: string) => t(`kpi.category.${c}`);

  const recordingOptions = recordings.map((r: any) => {
    const recId = r.id || r.recordingId;
    return <option key={recId} value={recId}>{formatRecordingLabel(r)}</option>;
  });

  // Filter KPI vectors
  const filteredKpis = analysisResult?.kpiVector.filter(k => {
    const matchesCat = kpiFilterCategory === 'all' || k.category === kpiFilterCategory;
    const matchesStatus = kpiFilterStatus === 'all' || k.status === kpiFilterStatus;
    return matchesCat && matchesStatus;
  }) || [];

  const filteredCatalogue = kpiCatalogue.filter(k => {
    const q = catalogueSearch.toLowerCase();
    const matchesSearch = k.id.toLowerCase().includes(q) || k.name.toLowerCase().includes(q);
    const matchesCat = catalogueCategory === 'all' || k.category === catalogueCategory;
    return matchesSearch && matchesCat;
  });

  const categoryOptions = (allLabel: string) => (
    <>
      <option value="all">{allLabel}</option>
      {KPI_CATEGORIES.map(c => <option key={c} value={c}>{categoryLabel(c)}</option>)}
    </>
  );

  /* Bảng trong báo cáo tuân thủ: tiêu đề + dòng từ API; dòng tổng (nếu có) in đậm ở cuối. */
  const renderReportTable = (headers: string[], rows: any[][], totalsRow?: any[]) => {
    const all = totalsRow ? [...rows, totalsRow] : rows;
    return (
      <div className="kpi-report__table">
        <DataTable<any[]>
          compact
          rows={all}
          rowKey={(_, i) => i}
          emptyText={t('common.noData')}
          columns={headers.map((h, ci) => ({
            key: String(ci),
            header: h,
            wrap: true,
            render: (row, ri) => (
              <span className={totalsRow && ri === rows.length ? 'u-semibold' : undefined}>{String(row[ci] ?? '')}</span>
            ),
          }))}
        />
      </div>
    );
  };

  const handoffAssets = [
    { name: 'run_metadata.json', role: 'run_metadata', status: recordingSummary?.sourcesAvailability['run_metadata.json'] },
    { name: 'replay_track.jsonl', role: 'replay_track', status: recordingSummary?.sourcesAvailability['replay_track.jsonl'] },
    { name: 'event_log.jsonl', role: 'event_log', status: recordingSummary?.sourcesAvailability['event_log.jsonl'] },
    { name: 'command_log.jsonl', role: 'command_log', status: recordingSummary?.sourcesAvailability['command_log.jsonl'] },
    { name: 'conflict_log.jsonl', role: 'conflict_log', status: recordingSummary?.sourcesAvailability['conflict_log.jsonl'] },
    { name: 'atwi_result.json', role: 'atwi_result', status: recordingSummary?.sourcesAvailability['atwi_result.json'] },
    { name: 'kpi_result.json', role: 'kpi_result', status: recordingSummary?.hasKpiResult },
    { name: 'kpi_vector.json', role: 'kpi_vector', status: recordingSummary?.hasKpiResult },
    { name: 'compliance_result.json', role: 'compliance_result', status: !!complianceResult },
  ];

  const supportedAirportsLabel = supportedAirports
    .map(a => `${a.airport} (${t(`kpi.geometry.${a.geometryStatus}`)})`)
    .join(', ') || t('kpi.compliance.noneConfigured');

  return (
    <div className="fts-page">
      <PageHeader
        title={t('kpi.title')}
        description={t('kpi.description')}
        actions={<Button icon="fa-rotate" onClick={fetchRecordings} loading={loadingRecordings}>{t('common.refresh')}</Button>}
      />
      <div className="u-sm u-muted">{t('kpi.legalNote')}</div>

      {errorMsg && <Alert tone="danger" onClose={() => setErrorMsg(null)}>{errorMsg}</Alert>}

      <div className="ui-split ui-split--narrow">
        <div>
          <Tabs
            vertical
            value={activeTab}
            onChange={setActiveTab}
            items={[
              { id: 'overview', icon: 'fa-house', label: t('common.overview') },
              // Hidden from nav (kept in state/render below): catalogue, atwi-workload, comparison.
              { id: 'export', icon: 'fa-box-archive', label: t('kpi.tab.export') },
            ]}
          />
        </div>

        <div className="u-stack">
          {/* ===================== 1. OVERVIEW ===================== */}
          {activeTab === 'overview' && (
            <>
              <Panel title={t('kpi.overview.workflow')} flush>
                <DataTable
                  rows={[...WORKFLOW_STEPS]}
                  rowKey={s => s}
                  columns={[
                    { key: 'no', header: '#', render: (_s, i) => i + 1, align: 'right', width: 48 },
                    { key: 'step', header: t('kpi.overview.col.step'), render: s => <span className="u-semibold">{t(`kpi.overview.step.${s}`)}</span> },
                    { key: 'desc', header: t('kpi.overview.col.content'), render: s => t(`kpi.overview.stepDesc.${s}`), wrap: true },
                    { key: 'cur', header: '', render: s => (s === 'kpi' ? <StatusBadge tone="info" label={t('kpi.overview.currentStep')} /> : null) },
                  ]}
                />
              </Panel>

              <Panel title={t('kpi.overview.categories')} flush>
                <DataTable
                  rows={[...KPI_CATEGORIES]}
                  rowKey={c => c}
                  columns={[
                    { key: 'cat', header: t('kpi.overview.col.category'), render: c => <span className="u-semibold">{categoryLabel(c)}</span> },
                    { key: 'desc', header: t('kpi.overview.col.desc'), render: c => t(`kpi.categoryDesc.${c}`), wrap: true },
                  ]}
                />
              </Panel>

              <Alert tone="neutral">{t('kpi.overview.note')}</Alert>
            </>
          )}

          {/* ===================== 2. FROM RECORDING (inside 'export' tab) ===================== */}
          {activeTab === 'export' && (
            <>
              <Panel title={t('kpi.config.title')}>
                <FormGrid>
                  <FormField label={t('kpi.config.recording')}>
                    <div className="kpi-recording-row">
                      <Select value={selectedRecordingId} onChange={handleRecordingChange}>
                        <option value="">{t('kpi.config.selectRecording')}</option>
                        {recordingOptions}
                      </Select>
                      <Button
                        variant="ghost"
                        iconOnly
                        icon="fa-trash"
                        className={selectedRecordingId && !deletingRecording ? 'u-danger' : undefined}
                        onClick={() => selectedRecordingId && handleDeleteRecording(selectedRecordingId)}
                        disabled={!selectedRecordingId}
                        loading={deletingRecording}
                        title={selectedRecordingId ? t('kpi.config.deleteRecording') : t('kpi.config.deleteRecordingHint')}
                        aria-label={t('kpi.config.deleteRecording')}
                      />
                    </div>
                  </FormField>
                  <FormField label={t('kpi.config.scopes')}>
                    <div className="kpi-scopes">
                      <Checkbox label={t('kpi.scope.atwi')} checked={includeAtwi} onChange={e => setIncludeAtwi(e.target.checked)} />
                      <Checkbox label={t('kpi.scope.traffic')} checked={includeTraffic} onChange={e => setIncludeTraffic(e.target.checked)} />
                      <Checkbox label={t('kpi.scope.conflict')} checked={includeConflict} onChange={e => setIncludeConflict(e.target.checked)} />
                      <Checkbox label={t('kpi.scope.commands')} checked={includeCommands} onChange={e => setIncludeCommands(e.target.checked)} />
                      <Checkbox label={t('kpi.scope.dataQuality')} checked={includeDataQuality} onChange={e => setIncludeDataQuality(e.target.checked)} />
                      <Checkbox label={t('kpi.scope.save')} checked={saveResult} onChange={e => setSaveResult(e.target.checked)} />
                    </div>
                  </FormField>
                </FormGrid>

                <FormActions>
                  <Button variant="primary" icon="fa-calculator" onClick={handleAnalyzeKpi} disabled={!selectedRecordingId} loading={analyzingKpi}>
                    {analyzingKpi ? t('kpi.action.analyzing') : t('kpi.action.analyze')}
                  </Button>
                  {analysisResult && (
                    <Button variant="danger" icon="fa-trash" onClick={handleDeleteKpi}>{t('kpi.action.deleteKpi')}</Button>
                  )}
                  {selectedRecordingId && (
                    <>
                      <Link to={`/replay?recordingId=${selectedRecordingId}`} className="ui-btn">
                        <i className="fa-solid fa-film" aria-hidden="true" /> {t('kpi.action.openReplay')}
                      </Link>
                      <Link to={`/kpi-reports/atwi-workload?tab=from-recording&recordingId=${selectedRecordingId}`} className="ui-btn">
                        <i className="fa-solid fa-brain" aria-hidden="true" /> {t('kpi.action.openAtwi')}
                      </Link>
                    </>
                  )}
                </FormActions>
              </Panel>

              {recordingSummary && (
                <div className="u-grid-2-1">
                  <Panel title={t('kpi.meta.title')}>
                    <DefinitionList
                      items={[
                        { label: t('kpi.meta.recordingId'), value: recordingSummary.recordingId, mono: true },
                        { label: t('kpi.meta.scenarioFile'), value: recordingSummary.metadata.scenarioFileName || <span className="u-faint">—</span> },
                        { label: t('kpi.meta.icCommand'), value: recordingSummary.metadata.icCommand || <span className="u-faint">—</span>, mono: true },
                        { label: t('kpi.meta.startedAt'), value: recordingSummary.metadata.startedAt ? formatDateTime(recordingSummary.metadata.startedAt, language) : <span className="u-faint">—</span> },
                      ]}
                    />
                  </Panel>
                  <Panel title={t('kpi.sources.title')} flush>
                    <DataTable
                      compact
                      rows={Object.entries(recordingSummary.sourcesAvailability)}
                      rowKey={([name]) => name}
                      columns={[
                        { key: 'file', header: t('kpi.sources.col.file'), render: ([name, exists]) => <span className={`u-mono ${exists ? '' : 'u-muted'}`.trim()}>{name}</span> },
                        { key: 'status', header: t('common.status'), align: 'right', render: ([, exists]) => (
                          <StatusBadge tone={exists ? 'success' : 'danger'} label={exists ? t('kpi.available') : t('kpi.missing')} />
                        ) },
                      ]}
                    />
                  </Panel>
                </div>
              )}

              {analysisResult && (
                <>
                  <Panel
                    title={t('kpi.summary.title')}
                    actions={(
                      <span className="u-flex u-sm u-muted">
                        {t('kpi.summary.dataQuality')}
                        <KpiBadge status={analysisResult.summary.dataQualityStatus} />
                      </span>
                    )}
                  >
                    <StatRow>
                      <Stat label={t('kpi.summary.aircraft')} value={analysisResult.summary.uniqueAircraftCount ?? 0} hint={t('kpi.summary.aircraftHint')} />
                      <Stat
                        label={t('kpi.summary.duration')}
                        value={analysisResult.summary.runDurationSec !== undefined ? Math.round(analysisResult.summary.runDurationSec / 60) : null}
                        hint={analysisResult.summary.runDurationSec !== undefined ? `${analysisResult.summary.runDurationSec} ${t('kpi.summary.seconds')}` : undefined}
                      />
                      <Stat label={t('kpi.summary.atwi')} value={analysisResult.summary.wholeRunAtwiPercent ?? null} />
                      <Stat label={t('kpi.summary.atwiPeak')} value={analysisResult.summary.peakAtwiPercent ?? null} />
                      <Stat
                        label={t('kpi.summary.conflicts')}
                        value={analysisResult.summary.conflictEventCount ?? 0}
                        hint={`${analysisResult.summary.criticalConflictCount ?? 0} ${t('kpi.summary.critical')}`}
                      />
                      <Stat label={t('kpi.summary.commands')} value={analysisResult.summary.commandCount ?? 0} />
                    </StatRow>
                  </Panel>

                  {SHOW_KPI_VECTOR && (
                    <Panel
                      title={t('kpi.vector.title')}
                      flush
                      actions={(
                        <Toolbar>
                          <Select size="sm" value={kpiFilterCategory} onChange={e => setKpiFilterCategory(e.target.value)}>
                            {categoryOptions(t('kpi.vector.allCategories'))}
                          </Select>
                          <Select size="sm" value={kpiFilterStatus} onChange={e => setKpiFilterStatus(e.target.value)}>
                            <option value="all">{t('kpi.vector.allStatuses')}</option>
                            {KPI_STATUSES.map(s => <option key={s} value={s}>{s === 'warning' ? t('status.warning') : t(`kpi.status.${s}`)}</option>)}
                          </Select>
                        </Toolbar>
                      )}
                    >
                      <DataTable<KpiValue>
                        rows={filteredKpis}
                        rowKey={k => k.id}
                        emptyText={t('kpi.vector.empty')}
                        columns={[
                          { key: 'id', header: t('kpi.col.id'), render: k => <span className="u-mono u-accent">{k.id}</span> },
                          { key: 'name', header: t('kpi.col.name'), render: k => <span className="u-semibold">{k.name}</span>, wrap: true },
                          { key: 'category', header: t('kpi.col.category'), render: k => <span className="u-muted">{categoryLabel(k.category)}</span> },
                          { key: 'value', header: t('kpi.col.value'), align: 'right', render: k => <span className={k.value === null ? 'u-faint' : 'u-semibold'}>{fmtValue(k.value)}</span> },
                          { key: 'unit', header: t('kpi.col.unit'), render: k => <span className="u-muted">{k.unit}</span> },
                          { key: 'status', header: t('common.status'), render: k => <KpiBadge status={k.status} /> },
                          { key: 'method', header: t('kpi.col.method'), className: 'kpi-cell-method', render: k => <span className="u-muted u-sm" title={k.method}>{k.method}</span> },
                        ]}
                      />
                    </Panel>
                  )}

                  <div className="u-grid-2">
                    {analysisResult.warnings.length === 0 ? (
                      <Alert tone="neutral" title={t('kpi.warnings.title')}>{t('kpi.warnings.none')}</Alert>
                    ) : (
                      <Alert tone="warning" title={t('kpi.warnings.title')}>
                        <ul className="kpi-list">
                          {analysisResult.warnings.map((w, idx) => <li key={idx}>{w}</li>)}
                        </ul>
                      </Alert>
                    )}
                    <Alert tone="neutral" title={t('kpi.limitations.title')}>
                      <ul className="kpi-list">
                        {analysisResult.limitations.map((l, idx) => <li key={idx}>{l}</li>)}
                      </ul>
                    </Alert>
                  </div>
                </>
              )}
            </>
          )}

          {/* ===================== 3. KPI CATALOGUE (hidden tab) ===================== */}
          {activeTab === 'catalogue' && (
            <Panel
              title={t('kpi.catalogue.title')}
              subtitle={t('kpi.catalogue.subtitle')}
              flush
              actions={(
                <Toolbar>
                  <Input size="sm" placeholder={t('kpi.catalogue.search')} value={catalogueSearch} onChange={e => setCatalogueSearch(e.target.value)} />
                  <Select size="sm" value={catalogueCategory} onChange={e => setCatalogueCategory(e.target.value)}>
                    {categoryOptions(t('kpi.vector.allCategories'))}
                  </Select>
                </Toolbar>
              )}
            >
              <DataTable<KpiCatalogueEntry>
                rows={filteredCatalogue}
                rowKey={k => k.id}
                emptyText={t('kpi.catalogue.empty')}
                columns={[
                  { key: 'id', header: t('kpi.col.id'), render: k => <span className="u-mono u-accent">{k.id}</span> },
                  { key: 'name', header: t('kpi.col.name'), render: k => <span className="u-semibold">{k.name}</span>, wrap: true },
                  { key: 'category', header: t('kpi.col.category'), render: k => <span className="u-muted">{categoryLabel(k.category)}</span> },
                  { key: 'unit', header: t('kpi.col.unit'), render: k => k.unit },
                  { key: 'formula', header: t('kpi.col.formula'), render: k => <span className="u-mono u-sm">{k.formula}</span>, wrap: true },
                  { key: 'sources', header: t('kpi.col.sources'), render: k => <span className="u-sm u-muted">{k.sourceFiles.join(', ')}</span>, wrap: true },
                  { key: 'description', header: t('common.description'), className: 'kpi-cell-wrap', render: k => <span className="u-sm">{k.description}</span>, wrap: true },
                ]}
              />
            </Panel>
          )}

          {/* ===================== 4. ATWI WORKLOAD (hidden tab) ===================== */}
          {activeTab === 'atwi-workload' && (
            <Panel title={t('kpi.atwi.title')}>
              <p className="u-muted u-mb-4">{t('kpi.atwi.description')}</p>
              <Button variant="primary" icon="fa-brain" onClick={() => navigate('/kpi-reports/atwi-workload')}>{t('kpi.atwi.open')}</Button>
            </Panel>
          )}

          {/* ===================== 5. COMPARISON (hidden tab) ===================== */}
          {activeTab === 'comparison' && (
            <>
              <Panel title={t('kpi.compare.title')}>
                <FormGrid>
                  <FormField label={t('kpi.compare.baseline')}>
                    <Select value={baselineId} onChange={e => setBaselineId(e.target.value)}>
                      <option value="">{t('kpi.compare.selectBaseline')}</option>
                      {recordingOptions}
                    </Select>
                  </FormField>
                  <FormField label={t('kpi.compare.alternative')}>
                    <Select value={alternativeId} onChange={e => setAlternativeId(e.target.value)}>
                      <option value="">{t('kpi.compare.selectAlternative')}</option>
                      {recordingOptions}
                    </Select>
                  </FormField>
                </FormGrid>
                <FormActions>
                  <Button variant="primary" icon="fa-scale-balanced" onClick={handleCompare} disabled={!baselineId || !alternativeId} loading={comparing}>
                    {comparing ? t('kpi.compare.running') : t('kpi.compare.run')}
                  </Button>
                </FormActions>
              </Panel>

              {comparisonResult && (
                <>
                  <Panel
                    title={t('kpi.compare.results')}
                    subtitle={<span className="u-mono">A: {comparisonResult.baselineRecordingId} — B: {comparisonResult.alternativeRecordingId}</span>}
                    flush
                  >
                    <DataTable
                      rows={comparisonResult.rows}
                      rowKey={row => row.kpiId}
                      emptyText={t('common.noData')}
                      columns={[
                        { key: 'name', header: t('kpi.col.name'), render: row => <span className="u-semibold">{row.name}</span>, wrap: true },
                        { key: 'category', header: t('kpi.col.category'), render: row => <span className="u-muted">{categoryLabel(row.category)}</span> },
                        { key: 'baseline', header: t('kpi.compare.col.baseline'), align: 'right', render: row => `${fmtValue(row.baselineValue)} ${row.unit}` },
                        { key: 'alternative', header: t('kpi.compare.col.alternative'), align: 'right', render: row => `${fmtValue(row.alternativeValue)} ${row.unit}` },
                        { key: 'delta', header: t('kpi.compare.col.delta'), align: 'right', render: row => {
                          const isNumeric = typeof row.baselineValue === 'number' && typeof row.alternativeValue === 'number';
                          // Higher is worse for conflict / workload / command KPIs: colour the delta accordingly.
                          let cls = '';
                          if (isNumeric && row.delta !== undefined && row.delta !== null && row.delta !== 0) {
                            const higherIsWorse = row.kpiId.includes('CONFLICT') || row.kpiId.includes('ATWI') || row.kpiId.includes('COMMAND');
                            const worse = higherIsWorse ? row.delta > 0 : row.delta < 0;
                            cls = worse ? 'u-danger' : 'u-success';
                          }
                          return (
                            <span className={`u-semibold ${cls}`.trim()}>
                              {row.delta === null || row.delta === undefined ? '-' : (row.delta > 0 ? `+${row.delta}` : row.delta)}
                            </span>
                          );
                        } },
                        { key: 'deltaPercent', header: t('kpi.compare.col.deltaPercent'), align: 'right', render: row => {
                          const isNumeric = typeof row.baselineValue === 'number' && typeof row.alternativeValue === 'number';
                          let cls = '';
                          if (isNumeric && row.delta !== undefined && row.delta !== null && row.delta !== 0) {
                            const higherIsWorse = row.kpiId.includes('CONFLICT') || row.kpiId.includes('ATWI') || row.kpiId.includes('COMMAND');
                            const worse = higherIsWorse ? row.delta > 0 : row.delta < 0;
                            cls = worse ? 'u-danger' : 'u-success';
                          }
                          return (
                            <span className={`u-semibold ${cls}`.trim()}>
                              {row.deltaPercent === null || row.deltaPercent === undefined ? '-' : (row.deltaPercent > 0 ? `+${row.deltaPercent}%` : `${row.deltaPercent}%`)}
                            </span>
                          );
                        } },
                        { key: 'interpretation', header: t('kpi.compare.col.interpretation'), className: 'kpi-cell-wrap', render: row => <span className="u-sm">{row.interpretation}</span>, wrap: true },
                      ]}
                    />
                  </Panel>
                  <Alert tone="neutral">{t('kpi.compare.disclaimer')}</Alert>
                </>
              )}
            </>
          )}

          {/* ===================== 6. EXPORT / HANDOFF ===================== */}
          {activeTab === 'export' && (
            <>
              <Panel title={t('kpi.handoff.title')} subtitle={t('kpi.handoff.subtitle')} flush>
                {selectedRecordingId ? (
                  <DataTable
                    compact
                    rows={handoffAssets}
                    rowKey={a => a.name}
                    columns={[
                      { key: 'file', header: t('kpi.handoff.col.file'), render: a => <span className="u-mono">{a.name}</span> },
                      { key: 'role', header: t('kpi.handoff.col.role'), render: a => <span className="u-muted">{t(`kpi.handoff.role.${a.role}`)}</span>, wrap: true },
                      { key: 'status', header: t('common.status'), align: 'right', render: a => (
                        <StatusBadge tone={a.status ? 'success' : 'danger'} label={a.status ? t('kpi.ready') : t('common.notAvailable')} />
                      ) },
                    ]}
                  />
                ) : (
                  <EmptyState compact title={t('kpi.handoff.selectFirst')} />
                )}
              </Panel>

              <Panel title={t('kpi.compliance.title')}>
                <p className="u-sm u-muted">{t('kpi.compliance.description')}</p>
                <p className="u-sm u-muted u-mb-4">{t('kpi.compliance.supported')}: {supportedAirportsLabel}</p>

                <div className="u-flex u-wrap">
                  <Button variant="primary" icon="fa-scale-balanced" onClick={handleEvaluateCompliance} disabled={!selectedRecordingId} loading={evaluatingCompliance}>
                    {evaluatingCompliance ? t('kpi.compliance.evaluating') : t('kpi.compliance.evaluate')}
                  </Button>
                  {complianceResult && (
                    <Button variant="danger" icon="fa-trash" onClick={handleDeleteCompliance}>{t('kpi.compliance.deleteResult')}</Button>
                  )}
                </div>

                {complianceResult && (
                  <div className="u-stack u-mt-4">
                    <DefinitionList
                      columns={4}
                      items={[
                        { label: t('kpi.compliance.overall'), value: <KpiBadge status={complianceResult.overallVerdict} /> },
                        { label: t('kpi.compliance.separation'), value: <KpiBadge status={complianceResult.subVerdicts.separation} /> },
                        { label: t('kpi.compliance.runway'), value: <KpiBadge status={complianceResult.subVerdicts.runwayProcedure} /> },
                        { label: t('kpi.compliance.capacity'), value: <KpiBadge status={complianceResult.subVerdicts.capacityThroughput} /> },
                        { label: t('kpi.compliance.airport'), value: `${complianceResult.airport || t('kpi.compliance.unresolved')} (${t(`kpi.geometry.${complianceResult.geometryStatus}`)})`, span2: true },
                      ]}
                    />

                    {/* Full 9-section report preview, matching the exported DOCX structure */}
                    {(() => {
                      const report = complianceResult.report || {};
                      const s1 = report.section1Overview || {};
                      const s2 = report.section2OverallOperations || {};
                      const s3 = report.section3ViolationDetail || {};
                      const s4 = report.section4ActivityDistribution || {};
                      const s5 = report.section5CriticalMargin || {};
                      const s6 = report.section6CapabilityAssessment || {};
                      const s7 = report.section7OverallSafety || {};
                      const s8 = report.section8Recommendations || {};
                      const s9 = report.section9Conclusion || {};
                      const s7Violation = String(s7.resultLabel || '').includes('VI PHẠM');

                      return (
                        <div className="kpi-report">
                          <section className="kpi-report__section">
                            <h5 className="kpi-report__heading">{s1.title}</h5>
                            <DefinitionList
                              columns={2}
                              items={[
                                { label: t('kpi.report.s1.scenarioName'), value: s1.scenarioName },
                                { label: t('kpi.report.s1.airport'), value: s1.airport },
                                { label: t('kpi.report.s1.duration'), value: s1.durationLabel },
                                { label: t('kpi.report.s1.totalAircraft'), value: s1.totalAircraft },
                                { label: t('kpi.report.s1.departures'), value: s1.departureCount },
                                { label: t('kpi.report.s1.arrivals'), value: s1.arrivalCount },
                                { label: t('kpi.report.s1.heavy'), value: s1.heavyCount },
                                { label: t('kpi.report.s1.medium'), value: s1.mediumCount },
                                { label: t('kpi.report.s1.violations'), value: s1.totalViolations },
                                { label: t('kpi.report.s1.pairs'), value: s1.violatingPairCount },
                              ]}
                            />
                            <h6 className="kpi-report__subheading">{t('kpi.report.s1.standards')}</h6>
                            {s1.separationStandardTable && renderReportTable(s1.separationStandardTable.headers || [], s1.separationStandardTable.rows || [])}
                            <p className="kpi-report__text">{s1.note}</p>
                          </section>

                          <section className="kpi-report__section">
                            <h5 className="kpi-report__heading">{s2.title}</h5>
                            <p className="kpi-report__text">{s2.intro}</p>
                            {s2.table && renderReportTable(s2.table.headers || [], s2.table.rows || [])}
                          </section>

                          <section className="kpi-report__section">
                            <h5 className="kpi-report__heading">{s3.title}</h5>
                            {!s3.hasViolations ? (
                              <p className="kpi-report__text">{s3.noViolationText}</p>
                            ) : (
                              <>
                                <p className="kpi-report__text">{s3.violationIntroText}</p>
                                {s3.table && renderReportTable(s3.table.headers || [], s3.table.rows || [])}
                                <p className="kpi-report__text">{s3.formulaNote}</p>
                              </>
                            )}
                          </section>

                          <section className="kpi-report__section">
                            <h5 className="kpi-report__heading">{s4.title}</h5>
                            <p className="kpi-report__text">{s4.intro}</p>
                            {s4.table && renderReportTable(s4.table.headers || [], s4.table.rows || [], s4.table.totalsRow)}
                            <p className="kpi-report__text">{s4.note}</p>
                          </section>

                          <section className="kpi-report__section">
                            <h5 className="kpi-report__heading">{s5.title}</h5>
                            <p className="kpi-report__text">{s5.intro}</p>
                            {s5.table && renderReportTable(s5.table.headers || [], s5.table.rows || [])}
                            <p className="kpi-report__text">{s5.formulaNote}</p>
                          </section>

                          <section className="kpi-report__section">
                            <h5 className="kpi-report__heading">{s6.title}</h5>
                            <h6 className="kpi-report__subheading">{s6.subtitle}</h6>
                            {String(s6.text || '').split('\n').map((para: string, i: number) => <p key={i} className="kpi-report__text">{para}</p>)}
                          </section>

                          <section className="kpi-report__section">
                            <h5 className="kpi-report__heading">{s7.title}</h5>
                            <p className="u-flex u-semibold u-mb-2">
                              {t('kpi.report.result')}:
                              <StatusBadge tone={s7Violation ? 'danger' : 'success'} label={s7.resultLabel} />
                            </p>
                            <ul className="kpi-list u-muted u-mb-2">
                              {(s7.bullets || []).map((b: string, i: number) => <li key={i}>{b}</li>)}
                            </ul>
                            <p className="kpi-report__text">{s7.concludingText}</p>
                          </section>

                          <section className="kpi-report__section">
                            <h5 className="kpi-report__heading">{s8.title}</h5>
                            <ul className="kpi-list u-muted">
                              {(s8.items || []).map((item: string, i: number) => <li key={i}>{item}</li>)}
                            </ul>
                          </section>

                          <section className="kpi-report__section">
                            <h5 className="kpi-report__heading">{s9.title}</h5>
                            <p className="kpi-report__text">{s9.intro}</p>
                            <p className="kpi-report__text">{s9.text}</p>
                          </section>
                        </div>
                      );
                    })()}

                    <div className="u-flex u-wrap">
                      <Button icon="fa-download" onClick={() => handleDownloadCompliance('json')} disabled={downloadingComplianceFormat !== null} loading={downloadingComplianceFormat === 'json'}>
                        {downloadingComplianceFormat === 'json' ? t('kpi.compliance.downloading') : t('kpi.compliance.downloadJson')}
                      </Button>
                      <Button icon="fa-download" onClick={() => handleDownloadCompliance('docx')} disabled={downloadingComplianceFormat !== null} loading={downloadingComplianceFormat === 'docx'}>
                        {downloadingComplianceFormat === 'docx' ? t('kpi.compliance.downloading') : t('kpi.compliance.downloadDocx')}
                      </Button>
                    </div>
                  </div>
                )}
              </Panel>
            </>
          )}
        </div>
      </div>
    </div>
  );
};

export default KpiReportsPage;
