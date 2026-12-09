import React, { useState, useEffect, useRef } from 'react';
import { aixmApi } from '../services/aixmApi';
import { AixmDataset } from '../types/models';
import { useI18n } from '../i18n';
import { formatNumber } from '../utils/format';
import {
  PageHeader, Panel, Tabs, DataTable, StatusBadge, EmptyState, Alert, Button, Stat, StatRow, DefinitionList,
  FormField, Input, Select,
} from '../components/ui';
import { AerodromeLayoutTab } from './AerodromeLayoutTab';
import '../styles/pages/aixm.css';

interface LogEntry {
  type: 'info' | 'success' | 'warn' | 'error';
  timestamp: string;
  message: string;
}

interface DetectedFile {
  file: string;
  group: string;
  root: string;
  status: string;
  featureCount: number;
  warnings: string[];
}

interface ValidationDetail {
  file: string;
  group?: string;
  root?: string;
  status?: string;
  featureCount?: number;
  warnings?: string[];
}

interface DiffRow {
  category: string;
  kind: 'added' | 'removed' | 'modified';
  item: string;
}

/* Mã giai đoạn nhập (tên hiển thị qua i18n 'aixm.stage.<id>'); tiến trình mô phỏng phía client theo timer. */
const STAGE_IDS = ['upload', 'extract', 'scan', 'filter', 'parse', 'normalize', 'layers', 'validate', 'save'] as const;
const STAGE_RANGES: Array<{ min: number; max: number }> = [
  { min: 10, max: 20 }, { min: 20, max: 35 }, { min: 35, max: 45 }, { min: 45, max: 55 }, { min: 55, max: 70 },
  { min: 70, max: 80 }, { min: 80, max: 88 }, { min: 88, max: 95 }, { min: 95, max: 100 },
];

const DIFF_TONE: Record<DiffRow['kind'], 'success' | 'danger' | 'warning'> = {
  added: 'success', removed: 'danger', modified: 'warning',
};

const AixmManagerPage = () => {
  const { t, language } = useI18n();
  const [activeTab, setActiveTab] = useState('datasets');
  const [datasets, setDatasets] = useState<AixmDataset[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedDataset, setSelectedDataset] = useState<AixmDataset | null>(null);

  // Staging / Upload State
  const [importMode, setImportMode] = useState<'zip' | 'server' | 'multiple'>('zip');
  const [serverPath, setServerPath] = useState('WebFTS v1/AIXM 5.1/AIXM.zip');
  const [multipleFiles, setMultipleFiles] = useState<File[]>([]);

  const [importProgress, setImportProgress] = useState<number | null>(null);
  const [importStage, setImportStage] = useState<string | null>(null);
  const [importError, setImportError] = useState<{ stage: string; message: string; suggestedAction: string; details: any[] } | null>(null);

  const [notification, setNotification] = useState<{ message: string; type: 'success' | 'error' | 'info' } | null>(null);

  const zipInputRef = useRef<HTMLInputElement>(null);
  const multipleInputRef = useRef<HTMLInputElement>(null);

  // Validation State
  const [validatingId, setValidatingId] = useState<string | null>(null);
  const [validationReports, setValidationReports] = useState<Record<string, any>>({});
  const [activeValidationId, setActiveValidationId] = useState<string>('legacy');

  // Compare State
  const [compareA, setCompareA] = useState<string>('legacy');
  const [compareB, setCompareB] = useState<string>('');
  const [comparisonResult, setComparisonResult] = useState<any | null>(null);
  const [comparing, setComparing] = useState(false);

  // Progressive import log & detected-groups table
  const [consoleLogs, setConsoleLogs] = useState<LogEntry[]>([]);
  const [detectedFiles, setDetectedFiles] = useState<DetectedFile[]>([]);

  // Load datasets on mount
  useEffect(() => {
    fetchDatasets();
  }, []);

  const fetchDatasets = async () => {
    setLoading(true);
    try {
      const data = await aixmApi.getDatasets();
      setDatasets(data);
      if (data.length > 0) {
        const active = data.find(d => d.status === 'ACTIVE');
        const staging = data.find(d => d.status === 'STAGING');
        if (active) setCompareA(String(active.id));
        if (staging) setCompareB(String(staging.id));
        else if (data.length > 1) setCompareB(String(data[1].id));
      }
    } catch (err: any) {
      showNotification(err.message || t('aixm.datasets.loadError'), 'error');
    } finally {
      setLoading(false);
    }
  };

  const showNotification = (message: string, type: 'success' | 'error' | 'info' = 'success') => {
    setNotification({ message, type });
    setTimeout(() => setNotification(null), 5000);
  };

  const addLog = (type: 'info' | 'success' | 'warn' | 'error', message: string) => {
    const timestamp = new Date().toLocaleTimeString();
    setConsoleLogs(prev => [...prev, { type, timestamp, message }]);
  };

  const featureLabel = (key: string) => {
    const label = t(`aixm.feature.${key}`);
    return label === `aixm.feature.${key}` ? key : label;
  };

  // Run client-side progressive phases (simulated by timer) while the import request is in flight
  const runProgressivePhases = async (
    importAction: () => Promise<AixmDataset>,
    sourceName: string
  ) => {
    setImportProgress(10);
    setImportError(null);
    setConsoleLogs([]);
    setDetectedFiles([]);

    const stageLog = (idx: number) => (idx === 0 ? `${t('aixm.log.upload')}: ${sourceName}` : t(`aixm.log.${STAGE_IDS[idx]}`));

    let currentStageIndex = 0;
    setImportStage(STAGE_IDS[0]);
    addLog('info', stageLog(0));

    const interval = setInterval(() => {
      setImportProgress(prev => {
        if (prev === null) return null;
        if (prev >= 90) {
          clearInterval(interval);
          return 90;
        }

        // Progress within current stage
        const currentStage = STAGE_RANGES[currentStageIndex];
        const nextVal = prev + 5;

        if (nextVal > currentStage.max && currentStageIndex < STAGE_IDS.length - 1) {
          currentStageIndex++;
          setImportStage(STAGE_IDS[currentStageIndex]);
          addLog('info', stageLog(currentStageIndex));
          return STAGE_RANGES[currentStageIndex].min;
        }

        return nextVal;
      });
    }, 450);

    try {
      const newDs: any = await importAction();
      clearInterval(interval);

      setImportProgress(100);
      setImportStage('completed');
      addLog('success', `${t('aixm.log.saved')}: ${newDs.version}`);

      // Per-group counts returned by the server
      if (newDs.features) {
        addLog('success', t('aixm.log.featuresHeader'));
        Object.entries(newDs.features).forEach(([k, val]: any) => {
          addLog('success', `  - ${featureLabel(k)}: ${val} ${t('aixm.log.elements')}`);
        });
      }

      const filesGrid: DetectedFile[] = newDs.features
        ? Object.entries(newDs.features).map(([k, val]: any) => ({
          file: '', group: k, root: '', status: '', featureCount: Number(val) || 0, warnings: [],
        }))
        : [];
      setDetectedFiles(filesGrid);

      setTimeout(() => {
        setImportProgress(null);
        setImportStage(null);
        setActiveTab('datasets');
        fetchDatasets();
        showNotification(`${t('aixm.import.success')}: ${newDs.version}`, 'success');
      }, 3000);

    } catch (err: any) {
      clearInterval(interval);
      setImportProgress(null);
      setImportStage(null);

      let suggest = t('aixm.suggest.default');
      if (err.stage === 'extract') {
        suggest = t('aixm.suggest.extract');
      } else if (err.stage === 'scan') {
        suggest = t('aixm.suggest.scan');
      } else if (err.stage === 'parse') {
        suggest = t('aixm.suggest.parse');
      } else if (err.stage === 'normalize') {
        suggest = t('aixm.suggest.normalize');
      }

      setImportError({
        stage: err.stage || 'scan',
        message: err.message || t('aixm.import.serverError'),
        suggestedAction: suggest,
        details: err.details || []
      });

      addLog('error', `${t('aixm.log.stageFailed')} (${err.stage || 'scan'}): ${err.message || t('aixm.import.serverError')}`);
      showNotification(t('aixm.import.failed'), 'error');
    }
  };

  // Mode 1: ZIP Upload
  const handleZipDrop = async (e: React.DragEvent) => {
    e.preventDefault();
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      const file = e.dataTransfer.files[0];
      if (!file.name.endsWith('.zip')) {
        showNotification(t('aixm.import.zipOnly'), 'error');
        return;
      }
      runProgressivePhases(() => aixmApi.uploadDataset(file), file.name);
    }
  };

  const handleZipSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0];
      if (!file.name.endsWith('.zip')) {
        showNotification(t('aixm.import.zipOnly'), 'error');
        return;
      }
      runProgressivePhases(() => aixmApi.uploadDataset(file), file.name);
    }
  };

  // Mode 2: Server path Scan
  const handleServerScan = () => {
    if (!serverPath.trim()) {
      showNotification(t('aixm.import.serverPathRequired'), 'error');
      return;
    }
    runProgressivePhases(() => aixmApi.importServerFolder(serverPath), serverPath);
  };

  // Mode 3: Multiple file uploads
  const handleMultipleSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files.length > 0) {
      const fileList = Array.from(e.target.files);
      setMultipleFiles(fileList);
    }
  };

  const triggerMultipleUpload = () => {
    if (multipleFiles.length === 0) {
      showNotification(t('aixm.import.multipleRequired'), 'error');
      return;
    }
    runProgressivePhases(() => aixmApi.importMultipleXmls(multipleFiles), `${multipleFiles.length} ${t('aixm.import.xmlFiles')}`);
  };

  // Validate handler
  const runValidation = async (id: string) => {
    setValidatingId(id);
    try {
      const report = await aixmApi.validateDataset(id);
      setValidationReports(prev => ({ ...prev, [id]: report }));
      showNotification(t('aixm.datasets.validated'), 'success');
      setActiveValidationId(id);
      setActiveTab('validation');
    } catch (err: any) {
      showNotification(err.message || t('aixm.datasets.validateError'), 'error');
    } finally {
      setValidatingId(null);
    }
  };

  // Activate handler
  const activateDataset = async (id: string) => {
    try {
      await aixmApi.activateDataset(id);
      fetchDatasets();
      showNotification(t('aixm.datasets.activated'), 'success');
    } catch (err: any) {
      showNotification(err.message || t('aixm.datasets.activateError'), 'error');
    }
  };

  // Delete handler
  const deleteDataset = async (id: string) => {
    if (confirm(t('aixm.datasets.deleteConfirm'))) {
      try {
        await aixmApi.deleteDataset(id);
        fetchDatasets();
        if (selectedDataset && selectedDataset.id === id) {
          setSelectedDataset(null);
        }
        showNotification(t('aixm.datasets.deleted'), 'success');
      } catch (err: any) {
        showNotification(err.message || t('aixm.datasets.deleteError'), 'error');
      }
    }
  };

  // Compare handler
  const runComparison = async () => {
    if (!compareA || !compareB) {
      showNotification(t('aixm.compare.selectTwo'), 'info');
      return;
    }
    setComparing(true);
    try {
      const res = await aixmApi.compareDatasets(compareA, compareB);
      setComparisonResult(res);
    } catch (err: any) {
      showNotification(err.message || t('aixm.compare.failed'), 'error');
    } finally {
      setComparing(false);
    }
  };

  const fmtNum = (n: unknown) => {
    const v = typeof n === 'number' ? n : Number(n);
    return Number.isFinite(v) ? formatNumber(v, language) : String(n ?? '—');
  };

  const stageIndex = importStage ? (STAGE_IDS as readonly string[]).indexOf(importStage) : -1;
  const stageDone = importStage === 'completed';

  const activeReport = validationReports[activeValidationId];
  const reportWarnings: string[] = activeReport?.warnings || [];
  const reportDetails: ValidationDetail[] = activeReport?.details || [];
  const reportSummary: Record<string, number> = activeReport?.summary || {};

  const diffRows: DiffRow[] = comparisonResult?.differences
    ? (comparisonResult.differences as any[]).flatMap(diff => [
      ...(diff.added || []).map((item: string) => ({ category: diff.category, kind: 'added' as const, item })),
      ...(diff.removed || []).map((item: string) => ({ category: diff.category, kind: 'removed' as const, item })),
      ...(diff.modified || []).map((item: string) => ({ category: diff.category, kind: 'modified' as const, item })),
    ])
    : [];
  const diffCount = (kind: DiffRow['kind']) => diffRows.filter(r => r.kind === kind).length;

  const selectedFeatures: Record<string, unknown> | null = selectedDataset ? ((selectedDataset as any).features || null) : null;

  const datasetOptions = datasets.map(d => <option key={d.id} value={d.id}>{d.version}</option>);

  return (
    <div className="fts-page">
      {notification && (
        <div className="ui-toast">
          <Alert
            tone={notification.type === 'error' ? 'danger' : notification.type}
            onClose={() => setNotification(null)}
          >
            {notification.message}
          </Alert>
        </div>
      )}

      <PageHeader
        title={t('aixm.title')}
        description={t('aixm.description')}
        actions={<Button variant="primary" icon="fa-upload" onClick={() => setActiveTab('import')}>{t('aixm.importDataset')}</Button>}
      />

      <Tabs
        value={activeTab}
        onChange={setActiveTab}
        items={[
          { id: 'datasets', label: t('aixm.tab.datasets'), icon: 'fa-database' },
          { id: 'import', label: t('aixm.tab.import'), icon: 'fa-upload' },
          { id: 'validation', label: t('aixm.tab.validation'), icon: 'fa-shield-halved' },
          { id: 'compare', label: t('aixm.tab.compare'), icon: 'fa-code-compare' },
          { id: 'aerodrome-layout', label: t('aixm.tab.aerodromeLayout'), icon: 'fa-plane' },
        ]}
      />

      <div className={`aixm-layout ${selectedDataset ? 'has-detail' : ''}`.trim()}>
        <div className="u-stack">

          {/* Datasets tab */}
          {activeTab === 'datasets' && (
            <Panel
              title={t('aixm.datasets.title')}
              flush
              actions={<Button variant="ghost" size="sm" icon="fa-rotate" onClick={fetchDatasets}>{t('common.refresh')}</Button>}
            >
              <DataTable
                rows={datasets}
                rowKey={ds => ds.id}
                loading={loading}
                loadingText={t('common.loading')}
                selectedKey={selectedDataset?.id ?? null}
                emptyText={t('aixm.datasets.empty')}
                columns={[
                  {
                    key: 'version', header: t('aixm.datasets.col.version'), wrap: true,
                    render: ds => (
                      <>
                        <div className="u-semibold">{ds.version}</div>
                        <div className="u-sm u-muted">{t('aixm.detail.id')}: {ds.id}</div>
                      </>
                    ),
                  },
                  { key: 'status', header: t('common.status'), render: ds => <StatusBadge status={ds.status} /> },
                  { key: 'effective', header: t('aixm.datasets.col.effective'), render: ds => ds.effective },
                  { key: 'imported', header: t('aixm.datasets.col.imported'), render: ds => <span className="u-muted">{ds.imported}</span> },
                  { key: 'items', header: t('aixm.datasets.col.items'), align: 'right', render: ds => <span className="u-num">{fmtNum(ds.items)}</span> },
                  {
                    key: 'actions', header: t('common.actions'), align: 'right',
                    render: ds => {
                      const isActive = ds.status === 'ACTIVE';
                      const isLegacy = ds.id === 'legacy';
                      return (
                        <div className="u-flex" onClick={e => e.stopPropagation()}>
                          <Button size="sm" onClick={() => setSelectedDataset(ds)}>{t('common.details')}</Button>
                          <Button
                            size="sm"
                            icon="fa-shield-halved"
                            disabled={validatingId !== null}
                            loading={validatingId === String(ds.id)}
                            onClick={() => runValidation(String(ds.id))}
                          >
                            {t('common.validate')}
                          </Button>
                          {!isActive && (
                            <Button size="sm" variant="primary" onClick={() => activateDataset(String(ds.id))}>{t('common.activate')}</Button>
                          )}
                          {!isLegacy && !isActive && (
                            <Button size="sm" variant="danger" icon="fa-trash" iconOnly title={t('common.delete')} aria-label={t('common.delete')} onClick={() => deleteDataset(String(ds.id))} />
                          )}
                        </div>
                      );
                    },
                  },
                ]}
              />
            </Panel>
          )}

          {/* Import tab */}
          {activeTab === 'import' && (
            <Panel title={t('aixm.import.title')} subtitle={t('aixm.import.subtitle')}>
              <div className="u-stack">
                <div className="u-flex">
                  {([
                    { id: 'zip', label: t('aixm.import.mode.zip'), icon: 'fa-file-zipper' },
                    { id: 'server', label: t('aixm.import.mode.server'), icon: 'fa-server' },
                    { id: 'multiple', label: t('aixm.import.mode.multiple'), icon: 'fa-file-code' },
                  ] as Array<{ id: 'zip' | 'server' | 'multiple'; label: string; icon: string }>).map(m => (
                    <Button
                      key={m.id}
                      icon={m.icon}
                      active={importMode === m.id}
                      onClick={() => {
                        setImportMode(m.id);
                        setImportError(null);
                        setImportProgress(null);
                      }}
                    >
                      {m.label}
                    </Button>
                  ))}
                </div>

                {importMode === 'zip' && (
                  <div
                    className="aixm-dropzone"
                    onDragOver={(e) => e.preventDefault()}
                    onDrop={handleZipDrop}
                    onClick={() => zipInputRef.current?.click()}
                  >
                    <input type="file" ref={zipInputRef} onChange={handleZipSelect} accept=".zip" />
                    <i className="fa-solid fa-file-zipper" aria-hidden="true" />
                    <div>{t('aixm.import.zipDrop')}</div>
                    <div className="u-sm u-muted">{t('aixm.import.zipHint')}</div>
                    <Button size="sm">{t('aixm.import.zipSelect')}</Button>
                  </div>
                )}

                {importMode === 'server' && (
                  <FormField label={t('aixm.import.serverPath')} hint={t('aixm.import.serverHint')}>
                    <div className="u-flex">
                      <Input
                        mono
                        value={serverPath}
                        onChange={(e) => setServerPath(e.target.value)}
                        placeholder="WebFTS v1/AIXM 5.1/"
                      />
                      <Button variant="primary" icon="fa-magnifying-glass" onClick={handleServerScan}>{t('aixm.import.serverScan')}</Button>
                    </div>
                  </FormField>
                )}

                {importMode === 'multiple' && (
                  <div className="u-stack">
                    <div className="aixm-dropzone" onClick={() => multipleInputRef.current?.click()}>
                      <input type="file" ref={multipleInputRef} onChange={handleMultipleSelect} multiple accept=".xml" />
                      <i className="fa-solid fa-file-code" aria-hidden="true" />
                      <div>{t('aixm.import.multipleSelect')}</div>
                      <div className="u-sm u-muted">{t('aixm.import.multipleHint')}</div>
                    </div>

                    {multipleFiles.length > 0 && (
                      <div>
                        <div className="u-semibold u-mb-2">{t('aixm.import.selectedFiles')} ({multipleFiles.length})</div>
                        <ul className="aixm-file-list">
                          {multipleFiles.map((f, i) => (
                            <li key={i}>{f.name} ({Math.round(f.size / 1024)} KB)</li>
                          ))}
                        </ul>
                      </div>
                    )}

                    <div>
                      <Button variant="primary" icon="fa-upload" disabled={multipleFiles.length === 0} onClick={triggerMultipleUpload}>
                        {t('aixm.import.multipleRun')}
                      </Button>
                    </div>
                  </div>
                )}

                {/* Staged progress (client-side simulation while the request is pending) */}
                {importProgress !== null && (
                  <div>
                    <div className="aixm-progress-head">
                      <span>{t('aixm.import.currentStage')}: <span className="u-semibold">{importStage ? t(`aixm.stage.${importStage}`) : ''}</span></span>
                      <span className="u-num">{importProgress}%</span>
                    </div>
                    <div className="ui-progress">
                      <div className="ui-progress__bar" style={{ width: `${importProgress}%` }} />
                    </div>
                    <div className="aixm-stages">
                      {STAGE_IDS.map((id, idx) => {
                        const isDone = stageDone || stageIndex > idx;
                        const isActive = !stageDone && stageIndex === idx;
                        return (
                          <div key={id} className={`aixm-stage ${isDone ? 'is-done' : ''} ${isActive ? 'is-active' : ''}`.trim()}>
                            <span className="aixm-stage__dot">
                              {isDone ? <i className="fa-solid fa-check" aria-hidden="true" /> : idx + 1}
                            </span>
                            <span>{t(`aixm.stage.${id}`)}</span>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                )}

                {importError && (
                  <Alert tone="danger" title={`${t('aixm.import.stageFailed')}: ${t(`aixm.stage.${importError.stage}`) !== `aixm.stage.${importError.stage}` ? t(`aixm.stage.${importError.stage}`) : importError.stage}`}>
                    <div>{importError.message}</div>
                    <div className="u-mt-2"><span className="u-semibold">{t('aixm.import.suggestedAction')}:</span> {importError.suggestedAction}</div>
                  </Alert>
                )}

                {detectedFiles.length > 0 && (
                  <div>
                    <div className="u-semibold u-mb-2">{t('aixm.import.detectedTitle')}</div>
                    <DataTable
                      compact
                      rows={detectedFiles}
                      rowKey={(df, i) => `${df.group}-${i}`}
                      columns={[
                        { key: 'group', header: t('aixm.import.col.group'), render: df => featureLabel(df.group) },
                        { key: 'count', header: t('aixm.import.col.count'), align: 'right', render: df => fmtNum(df.featureCount) },
                      ]}
                    />
                  </div>
                )}

                {consoleLogs.length > 0 && (
                  <div>
                    <div className="u-semibold u-mb-2">{t('aixm.import.logTitle')}</div>
                    <div className="ui-log">
                      {consoleLogs.map((log, idx) => (
                        <div key={idx} className={`ui-log__line ${log.type !== 'info' ? `ui-log__line--${log.type}` : ''}`.trim()}>
                          <span className="ui-log__time">{log.timestamp}</span>
                          <span>{log.message}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </Panel>
          )}

          {/* Validation tab */}
          {activeTab === 'validation' && (
            <Panel
              title={t('aixm.validation.title')}
              actions={(
                <>
                  <FormField inline label={t('aixm.validation.dataset')}>
                    <Select size="sm" value={activeValidationId} onChange={(e) => setActiveValidationId(e.target.value)}>
                      {datasetOptions}
                    </Select>
                  </FormField>
                  <Button
                    size="sm"
                    icon="fa-shield-halved"
                    disabled={validatingId !== null || !activeValidationId}
                    loading={validatingId === activeValidationId}
                    onClick={() => runValidation(activeValidationId)}
                  >
                    {validatingId === activeValidationId ? t('aixm.validation.running') : t('aixm.validation.run')}
                  </Button>
                </>
              )}
            >
              {!activeReport ? (
                <EmptyState
                  title={t('aixm.validation.empty')}
                  action={<Button size="sm" disabled={validatingId !== null || !activeValidationId} onClick={() => runValidation(activeValidationId)}>{t('aixm.validation.run')}</Button>}
                />
              ) : (
                <div className="u-stack">
                  <StatRow>
                    <Stat
                      label={t('aixm.validation.result')}
                      value={t(`status.${activeReport.ok === false ? 'failed' : reportWarnings.length > 0 ? 'warning' : 'passed'}`)}
                    />
                    <Stat label={t('aixm.validation.warnings')} value={reportWarnings.length} />
                    {Object.entries(reportSummary).map(([k, v]) => (
                      <Stat key={k} label={featureLabel(k)} value={fmtNum(v)} />
                    ))}
                  </StatRow>

                  {reportWarnings.length > 0 ? (
                    <Alert tone="warning" title={`${t('aixm.validation.warnings')} (${reportWarnings.length})`}>
                      <ul className="aixm-warning-list">
                        {reportWarnings.map((w, i) => <li key={i}>{w}</li>)}
                      </ul>
                    </Alert>
                  ) : (
                    <Alert tone="success">{t('aixm.validation.noWarnings')}</Alert>
                  )}

                  <div>
                    <div className="u-semibold u-mb-2">{t('aixm.validation.files')}</div>
                    <DataTable
                      compact
                      rows={reportDetails}
                      rowKey={(d, i) => `${d.file}-${i}`}
                      emptyText={t('aixm.validation.noDetails')}
                      columns={[
                        { key: 'file', header: t('aixm.validation.col.file'), render: d => <span className="u-mono">{d.file}</span>, wrap: true },
                        { key: 'group', header: t('aixm.validation.col.group'), render: d => d.group ? featureLabel(d.group) : '—' },
                        { key: 'root', header: t('aixm.validation.col.root'), render: d => <span className="u-muted">{d.root || '—'}</span> },
                        { key: 'count', header: t('aixm.validation.col.count'), align: 'right', render: d => fmtNum(d.featureCount ?? 0) },
                        { key: 'warnings', header: t('aixm.validation.col.warnings'), align: 'right', render: d => fmtNum(d.warnings?.length || 0) },
                        { key: 'status', header: t('common.status'), render: d => <StatusBadge status={d.status} /> },
                      ]}
                    />
                  </div>
                </div>
              )}
            </Panel>
          )}

          {/* Compare tab */}
          {activeTab === 'compare' && (
            <Panel title={t('aixm.compare.title')}>
              <div className="u-stack">
                <div className="aixm-compare-form">
                  <FormField label={t('aixm.compare.baseline')}>
                    <Select value={compareA} onChange={(e) => setCompareA(e.target.value)}>
                      {datasetOptions}
                    </Select>
                  </FormField>
                  <FormField label={t('aixm.compare.alternative')}>
                    <Select value={compareB} onChange={(e) => setCompareB(e.target.value)}>
                      {datasetOptions}
                    </Select>
                  </FormField>
                  <Button variant="primary" icon="fa-code-compare" loading={comparing} onClick={runComparison}>
                    {comparing ? t('aixm.compare.running') : t('aixm.compare.run')}
                  </Button>
                </div>

                {comparisonResult ? (
                  diffRows.length === 0 ? (
                    <EmptyState compact title={t('aixm.compare.noChanges')} />
                  ) : (
                    <>
                      <StatRow>
                        <Stat label={t('aixm.compare.added')} value={diffCount('added')} />
                        <Stat label={t('aixm.compare.removed')} value={diffCount('removed')} />
                        <Stat label={t('aixm.compare.modified')} value={diffCount('modified')} />
                      </StatRow>
                      <DataTable
                        compact
                        rows={diffRows}
                        rowKey={(r, i) => `${r.category}-${r.kind}-${i}`}
                        columns={[
                          { key: 'category', header: t('aixm.compare.col.category'), render: r => <span className="u-semibold">{r.category}</span> },
                          { key: 'kind', header: t('aixm.compare.col.change'), render: r => <StatusBadge tone={DIFF_TONE[r.kind]} label={t(`aixm.compare.${r.kind}`)} /> },
                          { key: 'item', header: t('aixm.compare.col.item'), render: r => r.item, wrap: true },
                        ]}
                      />
                    </>
                  )
                ) : (
                  <EmptyState compact title={t('aixm.compare.empty')} />
                )}
              </div>
            </Panel>
          )}

          {/* Aerodrome Layout tab */}
          {activeTab === 'aerodrome-layout' && (
            <AerodromeLayoutTab />
          )}
        </div>

        {/* Dataset detail panel */}
        {selectedDataset && (
          <Panel
            title={t('aixm.detail.title')}
            actions={<Button variant="ghost" size="sm" icon="fa-xmark" iconOnly title={t('common.close')} aria-label={t('common.close')} onClick={() => setSelectedDataset(null)} />}
          >
            <div className="u-stack">
              <DefinitionList
                columns={1}
                items={[
                  { label: t('aixm.datasets.col.version'), value: <span className="u-semibold">{selectedDataset.version}</span> },
                  { label: t('aixm.detail.id'), value: String(selectedDataset.id), mono: true },
                  { label: t('common.status'), value: <StatusBadge status={selectedDataset.status} /> },
                  { label: t('aixm.datasets.col.effective'), value: selectedDataset.effective },
                  { label: t('aixm.datasets.col.imported'), value: selectedDataset.imported },
                  { label: t('aixm.datasets.col.items'), value: <span className="u-num">{fmtNum(selectedDataset.items)}</span> },
                ]}
              />
              <div>
                <div className="u-semibold u-mb-2">{t('aixm.detail.features')}</div>
                {selectedFeatures && Object.keys(selectedFeatures).length > 0 ? (
                  <DataTable
                    compact
                    rows={Object.entries(selectedFeatures)}
                    rowKey={([k]) => k}
                    columns={[
                      { key: 'group', header: t('aixm.import.col.group'), render: ([k]) => featureLabel(k) },
                      { key: 'count', header: t('aixm.import.col.count'), align: 'right', render: ([, v]) => fmtNum(v) },
                    ]}
                  />
                ) : (
                  <EmptyState compact title={t('aixm.detail.featuresEmpty')} />
                )}
              </div>
            </div>
          </Panel>
        )}
      </div>
    </div>
  );
};

export default AixmManagerPage;
