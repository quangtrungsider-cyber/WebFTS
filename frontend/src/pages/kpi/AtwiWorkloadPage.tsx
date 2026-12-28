import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import '../../styles/pages/atwi.css';
import {
  AtwiTaskDefinition,
  AtwiWorkloadModel,
  AtwiCalculationResult,
  AtwiTaskInstance,
  AtwiModelStatus,
  AtwiBand,
  AtwiPosition,
  AtwiTaskCategory,
  AtwiEvidenceLevel
} from '../../types/atwi';
import { atwiApi } from '../../services/atwiApi';
import AtwiAssessmentPanel from './atwi/AtwiAssessmentPanel';
import { recordingApi } from '../../services/recordingApi';
import { scenarioFileApi } from '../../services/scenarioFileApi';
import {
  buildDefaultContextFactors,
  formatAtwiPercent,
  formatSeconds,
  getModelStatusWarning,
  buildSampleVvts52TaskInstances,
  validateAtwiModelClientSide
} from '../../utils/atwi';
import { useI18n } from '../../i18n';
import { formatDateTime } from '../../utils/format';
import {
  PageHeader, Toolbar, Panel, DataTable, StatusBadge, EmptyState, LoadingState, Alert, Button,
  FormField, Input, Select, Textarea, FormGrid, FormActions, Tabs, DefinitionList, Stat, StatRow,
} from '../../components/ui';
import type { BadgeTone } from '../../components/ui';

type AtwiLevel = 'low' | 'mid' | 'high' | 'over' | 'none';

const BANDS: AtwiBand[] = ['normal', 'watch', 'high', 'critical'];
const DEFAULT_THRESHOLDS = { normalMax: 60, watchMax: 75, highMax: 90 };

const TASK_CATEGORIES: AtwiTaskCategory[] = [
  'surveillance', 'conflict_monitoring', 'communication', 'coordination', 'planning', 'procedure',
  'system', 'airport_surface', 'weather', 'military_sua', 'other',
];
const EVIDENCE_LEVELS: AtwiEvidenceLevel[] = ['assumed', 'local_expert', 'measured', 'validated'];
const CONTEXT_FACTOR_FIELDS = ['complexity', 'weather', 'military', 'coordination', 'airport', 'degraded'] as const;
const BIN_SIZES = [60, 120, 300, 600];

const MODEL_STATUS_TONE: Record<string, BadgeTone> = {
  approved: 'success',
  draft: 'warning',
  imported: 'info',
  under_review: 'info',
  reviewed: 'info',
  retired: 'neutral',
};

/** Mức tải theo band của mô hình: normal = thấp, watch = trung bình, high = cao, critical = quá tải. */
const bandLevel = (band?: string | null): AtwiLevel => {
  switch (band) {
    case 'normal': return 'low';
    case 'watch': return 'mid';
    case 'high': return 'high';
    case 'critical': return 'over';
    default: return 'none';
  }
};

const AtwiWorkloadPage: React.FC = () => {
  const { t, language } = useI18n();
  /** t() kèm thay thế {tên} trong chuỗi. */
  const tf = (key: string, vars: Record<string, string | number>): string =>
    Object.entries(vars).reduce((s, [k, v]) => s.split(`{${k}}`).join(String(v)), t(key));
  const fmt = (iso?: string | null) => formatDateTime(iso, language);

  // Navigation & Tabs
  // Mo mac dinh o ket qua danh gia nhieu ngay: day la bang so cua ban bao cao
  // da giao, cai nguoi dung can tra lai truoc tien. Cac tab quan tri mo hinh
  // van giu nguyen.
  const [activeTab, setActiveTab] = useState<string>('assessment');

  // Recording Analysis Tab States
  const [recordings, setRecordings] = useState<any[]>([]);
  const [selectedRecordingId, setSelectedRecordingId] = useState<string>('');
  const [recordingWindowDuration, setRecordingWindowDuration] = useState<number>(300);
  const [recordingAnalysisResult, setRecordingAnalysisResult] = useState<any | null>(null);
  const [hoveredWindow, setHoveredWindow] = useState<any | null>(null);
  const [analyzingRecording, setAnalyzingRecording] = useState<boolean>(false);

  // Scenario Evaluation Tab States
  const [scenarioFiles, setScenarioFiles] = useState<any[]>([]);
  const [selectedScenarioFileName, setSelectedScenarioFileName] = useState<string>('');
  const [scenarioWindowDuration, setScenarioWindowDuration] = useState<number>(300);
  const [scenarioAnalysisResult, setScenarioAnalysisResult] = useState<any | null>(null);
  const [evaluatingScenario, setEvaluatingScenario] = useState<boolean>(false);

  // Core Data State
  const [models, setModels] = useState<AtwiWorkloadModel[]>([]);
  const [selectedModelId, setSelectedModelId] = useState<string>('');
  const [currentModel, setCurrentModel] = useState<AtwiWorkloadModel | null>(null);
  const [taskIndex, setTaskIndex] = useState<AtwiTaskDefinition[]>([]);

  // Calculator State
  const [studyId, setStudyId] = useState<string>('study-vvts-25lr-capacity');
  const [scenarioId, setScenarioId] = useState<string>('scenario-vvts52v3nm');
  const [recordingId, setRecordingId] = useState<string>('');
  const [timeWindowStart, setTimeWindowStart] = useState<string>('00:00:00');
  const [timeWindowEnd, setTimeWindowEnd] = useState<string>('01:00:00');
  const [calculatorInputs, setCalculatorInputs] = useState<AtwiTaskInstance[]>([]);
  const [baselineScenarioCounts, setBaselineScenarioCounts] = useState<Record<string, number>>({});
  const [calculationResult, setCalculationResult] = useState<AtwiCalculationResult | null>(null);
  const [calculatorScenarioFile, setCalculatorScenarioFile] = useState<string>('');
  const [loadingScenarioCounts, setLoadingScenarioCounts] = useState<boolean>(false);
  const [calculationMode] = useState<string>('Combined workload calculation');
  const [controllerPositionId] = useState<string>('COMBINED_TMA');

  // Evaluation flow (merged Recording / Scenario File) state
  const [evalSource, setEvalSource] = useState<'recording' | 'scenario'>('recording');

  // Controller Positions admin tab state
  const [positionsList, setPositionsList] = useState<AtwiPosition[]>([]);
  const [positionIcaoFilter, setPositionIcaoFilter] = useState<string>('');
  const [editingPositionId, setEditingPositionId] = useState<string | null>(null);
  const [positionForm, setPositionForm] = useState<Partial<AtwiPosition>>({
    icao: '', name: '', nameEn: '', description: '', taskCodes: [], atcoCount: 1
  });

  // Task Index Editor State
  const [editingTasks, setEditingTasks] = useState<AtwiTaskDefinition[]>([]);
  const [newTask, setNewTask] = useState<Partial<AtwiTaskDefinition>>({
    code: '',
    name: '',
    category: 'surveillance',
    baseEffortSec: 5,
    description: '',
    evidenceLevel: 'assumed',
    source: 'manual',
    notes: ''
  });

  // Parameters Edit State
  const [editModelName, setEditModelName] = useState<string>('');
  const [editModelDesc, setEditModelDesc] = useState<string>('');
  const [editAtcoCount, setEditAtcoCount] = useState<number>(1);
  const [editAvailableSec, setEditAvailableSec] = useState<number>(3600);
  const [editCoeffs, setEditCoeffs] = useState<Record<string, number>>({});
  const [editThresholds, setEditThresholds] = useState<Record<string, number>>({});
  const [editVersion, setEditVersion] = useState<string>('');
  const [editNotes, setEditNotes] = useState<string>('');

  // Import State
  const [importJsonText, setImportJsonText] = useState<string>('');
  const [importFileName, setImportFileName] = useState<string>('ATWI_AI_Draft.json');
  const [importCreator, setImportCreator] = useState<string>('VATM FTS Team');
  const [importError, setImportError] = useState<string | null>(null);
  const [importPreview, setImportPreview] = useState<any>(null);

  // Review & Approval Action State
  const [reviewUser, setReviewUser] = useState<string>('VATM FTS Team');
  const [reviewNotes, setReviewNotes] = useState<string>('');

  // UI Notification State
  const [successMsg, setSuccessMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [loading, setLoading] = useState<boolean>(false);

  // Load baseline models and tasks
  const loadInitialData = async () => {
    try {
      setLoading(true);
      const fetchedTasks = await atwiApi.getAtwiTaskIndex();
      setTaskIndex(fetchedTasks);
      setEditingTasks(fetchedTasks);

      const fetchedModels = await atwiApi.getAtwiModels();
      setModels(fetchedModels);

      if (fetchedModels.length > 0) {
        // Prefer draft Vietnam model, fallback to first
        const defaultModel = fetchedModels.find(m => m.id === 'atwi-model-vietnam-default-draft') || fetchedModels[0];
        setSelectedModelId(defaultModel.id);
        await loadModelDetails(defaultModel.id, fetchedTasks);
      }
    } catch (err: any) {
      setErrorMsg(err.message || t('atwi.err.init'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadInitialData();
  }, []);

  const loadRecordings = async () => {
    try {
      setLoading(true);
      const list = await recordingApi.getRecordings();
      setRecordings(list);
    } catch (err: any) {
      triggerError(err.message || t('atwi.err.loadRecordings'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (activeTab === 'evaluate' && evalSource === 'recording') {
      loadRecordings();
    }
  }, [activeTab, evalSource]);

  const loadScenarioFiles = async () => {
    try {
      setLoading(true);
      const list = await scenarioFileApi.getScenarioFiles();
      setScenarioFiles(list);
    } catch (err: any) {
      triggerError(err.message || t('atwi.err.loadScenarioFiles'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if ((activeTab === 'evaluate' && evalSource === 'scenario') || activeTab === 'calculator') {
      loadScenarioFiles();
    }
  }, [activeTab, evalSource]);

  const loadPositions = async (icao?: string) => {
    try {
      setLoading(true);
      const list = await atwiApi.getPositions(icao || undefined);
      setPositionsList(list);
    } catch (err: any) {
      triggerError(err.message || t('atwi.err.loadPositions'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (activeTab === 'positions') {
      loadPositions(positionIcaoFilter || undefined);
    }
  }, [activeTab, positionIcaoFilter]);

  // Human-readable recording label: "<scenario name> — <local date/time>", falling back
  // gracefully when scenario binding is missing (e.g. recordings started without selecting
  // a scenario file first).
  const formatRecordingLabel = (r: any): string => {
    const scenarioLabel = r.scenarioBaseName || r.scenarioFileName || r.scenarioName || t('atwi.ev.noScenarioBound');
    const dateLabel = r.startedAt ? fmt(r.startedAt) : '';
    return dateLabel ? `${scenarioLabel} — ${dateLabel}` : scenarioLabel;
  };

  const handleRecordingSelectionChange = async (e: React.ChangeEvent<HTMLSelectElement>) => {
    const recId = e.target.value;
    setSelectedRecordingId(recId);
    setRecordingAnalysisResult(null);
    if (recId) {
      try {
        const existing = await atwiApi.getRecordingAtwiResult(recId);
        if (existing && existing.modelId === selectedModelId) {
          setRecordingAnalysisResult(existing);
        }
      } catch (err) {
        // Safe to ignore if not analyzed yet
      }
    }
  };

  const handleAnalyzeRecording = async () => {
    if (!selectedRecordingId) {
      triggerError(t('atwi.err.selectRecording'));
      return;
    }
    if (!selectedModelId) {
      triggerError(t('atwi.err.selectModel'));
      return;
    }
    try {
      setAnalyzingRecording(true);
      setRecordingAnalysisResult(null);
      const res = await atwiApi.analyzeRecordingAtwi(
        selectedRecordingId,
        selectedModelId,
        recordingWindowDuration
      );
      setRecordingAnalysisResult(res);
      triggerSuccess(t('atwi.msg.recordingAnalyzed'));
    } catch (err: any) {
      triggerError(err.message || t('atwi.err.recordingAnalysis'));
    } finally {
      setAnalyzingRecording(false);
    }
  };

  const loadModelDetails = async (id: string, tasksContext?: AtwiTaskDefinition[]) => {
    try {
      const detailedModel = await atwiApi.getAtwiModel(id);
      setCurrentModel(detailedModel);

      // Populate Parameters Edit State
      setEditModelName(detailedModel.name);
      setEditModelDesc(detailedModel.description);
      setEditAtcoCount(detailedModel.atcoOnPosition);
      setEditAvailableSec(detailedModel.availableSecondsPerAtcoPerHour);
      setEditCoeffs({ ...detailedModel.coefficients } as any);
      setEditThresholds({ ...detailedModel.thresholds } as any);
      setEditVersion(detailedModel.metadata.version);
      setEditNotes(detailedModel.metadata.notes || '');

      // Initialize Calculator Inputs with zero counts
      const definitions = detailedModel.taskDefinitions.length > 0
        ? detailedModel.taskDefinitions
        : (tasksContext || taskIndex);

      const initialInputs = definitions.map(task => ({
        id: `calc-${task.id}`,
        taskDefinitionId: task.id,
        count: 0,
        contextFactors: buildDefaultContextFactors()
      }));
      setCalculatorInputs(initialInputs);
      setCalculationResult(null);
    } catch (err: any) {
      setErrorMsg(err.message || t('atwi.err.loadModel'));
    }
  };

  const handleModelChange = async (e: React.ChangeEvent<HTMLSelectElement>) => {
    const id = e.target.value;
    setSelectedModelId(id);
    if (id) {
      await loadModelDetails(id);
    } else {
      setCurrentModel(null);
    }
  };

  const triggerSuccess = (msg: string) => {
    setSuccessMsg(msg);
    setTimeout(() => setSuccessMsg(null), 5000);
  };

  const triggerError = (msg: string) => {
    setErrorMsg(msg);
    setTimeout(() => setErrorMsg(null), 7000);
  };

  const handleEvaluateScenario = async () => {
    if (!selectedScenarioFileName) {
      triggerError(t('atwi.err.selectScenarioFile'));
      return;
    }
    if (!selectedModelId) {
      triggerError(t('atwi.err.selectModel'));
      return;
    }
    try {
      setEvaluatingScenario(true);
      setScenarioAnalysisResult(null);
      const res = await atwiApi.evaluateScenarioAtwi(
        selectedScenarioFileName,
        selectedModelId,
        scenarioWindowDuration
      );
      setScenarioAnalysisResult(res);
      triggerSuccess(t('atwi.msg.scenarioEvaluated'));
    } catch (err: any) {
      triggerError(err.message || t('atwi.err.scenarioEvaluation'));
    } finally {
      setEvaluatingScenario(false);
    }
  };

  // ---- Hiển thị mức tải / trạng thái mô hình ----
  const bandLabel = (band?: string | null) => t(`atwi.band.${band || 'unknown'}`);
  const bandDescription = (band?: string | null) => t(`atwi.bandDesc.${band || 'unknown'}`);

  const renderLevelBadge = (band?: string | null) => (
    <span className={`ui-badge atwi-level-badge atwi-level--${bandLevel(band)}`}>{bandLabel(band)}</span>
  );

  const renderModelStatus = (status?: AtwiModelStatus | string | null) => (
    <StatusBadge
      status={status}
      label={t(`atwi.modelStatus.${status || 'unknown'}`)}
      tone={MODEL_STATUS_TONE[status || ''] || 'neutral'}
    />
  );

  const renderKpiApproved = (approved: boolean) => (
    <StatusBadge
      status={approved ? 'approved' : 'draft'}
      tone={approved ? 'success' : 'danger'}
      label={approved ? t('atwi.kpiApprovedYes') : t('atwi.kpiApprovedNo')}
    />
  );

  const thresholds = currentModel?.thresholds || DEFAULT_THRESHOLDS;
  const bandRange = (band: AtwiBand): string => {
    switch (band) {
      case 'normal': return `0% ≤ ATWI < ${thresholds.normalMax}%`;
      case 'watch': return `${thresholds.normalMax}% ≤ ATWI < ${thresholds.watchMax}%`;
      case 'high': return `${thresholds.watchMax}% ≤ ATWI < ${thresholds.highMax}%`;
      case 'critical': return `ATWI ≥ ${thresholds.highMax}%`;
      default: return '';
    }
  };

  const renderBinSizeOptions = () => BIN_SIZES.map(s => (
    <option key={s} value={s}>{t(`atwi.ev.bin${s}`)}</option>
  ));

  // Per-controller-position workload -- the primary output of the merged
  // Evaluate tab. `result.positions` is populated server-side (see
  // WebATM/server/atwi_analyzer.py analyze_recording_atwi /
  // WebATM/server/atwi_api.py evaluate_scenario_file) only when a real
  // airport was detected AND positions are defined for it; otherwise we
  // show the honest reason instead of fabricating a number.
  const renderPositionBreakdown = (result: any) => {
    const positions: any[] = result?.positions || [];

    if (!positions || positions.length === 0) {
      return (
        <Panel title={t('atwi.pos.title')}>
          <Alert tone="warning">
            {result?.scenarioIcao
              ? `${tf('atwi.pos.noneForAirport', { icao: result.scenarioIcao })} ${t('atwi.pos.defineHint')}`
              : t('atwi.pos.noAirport')}
          </Alert>
        </Panel>
      );
    }

    return (
      <Panel title={`${t('atwi.pos.title')} — ${result.scenarioIcao}`} subtitle={t('atwi.pos.subtitle')} flush>
        <DataTable
          rows={positions}
          rowKey={(p: any) => p.positionId}
          columns={[
            {
              key: 'position', header: t('atwi.pos.col.position'), wrap: true,
              render: (p: any) => (
                <div>
                  <div className="u-semibold">{p.positionName}</div>
                  <div className="u-sm u-muted">{p.positionNameEn}</div>
                  {!p.hasMappedTasks && (
                    <div className="u-sm u-warning">{t('atwi.pos.noTasksMapped')}</div>
                  )}
                </div>
              ),
            },
            { key: 'atco', header: t('atwi.pos.col.atco'), align: 'right', render: (p: any) => p.atcoCount },
            {
              key: 'overall', header: t('atwi.pos.col.overall'), align: 'right',
              render: (p: any) => <span className={`u-semibold atwi-level--${bandLevel(p.overallBand)}`}>{p.overallAtwiPercent}%</span>,
            },
            {
              key: 'peak', header: t('atwi.pos.col.peak'), align: 'right',
              render: (p: any) => <span className="u-muted">{p.peakAtwiPercent}% {p.peakTimeLabel ? `(${p.peakTimeLabel})` : ''}</span>,
            },
            { key: 'band', header: t('atwi.pos.col.band'), render: (p: any) => renderLevelBadge(p.overallBand) },
          ]}
        />
      </Panel>
    );
  };

  // Controller Positions admin tab: CRUD over /api/atwi/positions
  const renderPositionsAdmin = () => {
    const AIRPORTS = ['VVDN', 'VVCR', 'VVTS', 'VVNB', 'VVPQ'];
    const availableTaskCodes = taskIndex.map(td => td.code);

    const resetForm = () => {
      setEditingPositionId(null);
      setPositionForm({ icao: '', name: '', nameEn: '', description: '', taskCodes: [], atcoCount: 1 });
    };

    const startEdit = (p: AtwiPosition) => {
      setEditingPositionId(p.id);
      setPositionForm({ ...p });
    };

    const toggleTaskCode = (code: string) => {
      const current = positionForm.taskCodes || [];
      setPositionForm({
        ...positionForm,
        taskCodes: current.includes(code) ? current.filter(c => c !== code) : [...current, code]
      });
    };

    const handleSavePosition = async () => {
      if (!positionForm.icao || !positionForm.name) {
        triggerError(t('atwi.err.positionRequired'));
        return;
      }
      try {
        setLoading(true);
        if (editingPositionId) {
          await atwiApi.updatePosition(editingPositionId, positionForm);
          triggerSuccess(tf('atwi.msg.positionUpdated', { name: positionForm.name }));
        } else {
          await atwiApi.createPosition(positionForm);
          triggerSuccess(tf('atwi.msg.positionCreated', { name: positionForm.name }));
        }
        resetForm();
        await loadPositions(positionIcaoFilter || undefined);
      } catch (err: any) {
        triggerError(err.message || t('atwi.err.savePosition'));
      } finally {
        setLoading(false);
      }
    };

    const handleDeletePosition = async (p: AtwiPosition) => {
      try {
        setLoading(true);
        await atwiApi.deletePosition(p.id);
        triggerSuccess(tf('atwi.msg.positionDeleted', { name: p.name }));
        if (editingPositionId === p.id) resetForm();
        await loadPositions(positionIcaoFilter || undefined);
      } catch (err: any) {
        triggerError(err.message || t('atwi.err.deletePosition'));
      } finally {
        setLoading(false);
      }
    };

    return (
      <>
        <Panel
          title={t('atwi.posAdmin.listTitle')}
          flush
          actions={(
            <Select size="sm" value={positionIcaoFilter} onChange={e => setPositionIcaoFilter(e.target.value)}>
              <option value="">{t('atwi.posAdmin.allAirports')}</option>
              {AIRPORTS.map(a => <option key={a} value={a}>{a}</option>)}
            </Select>
          )}
        >
          <DataTable
            rows={positionsList}
            rowKey={p => p.id}
            emptyText={t('atwi.posAdmin.empty')}
            columns={[
              { key: 'icao', header: t('atwi.posAdmin.icao'), render: p => <span className="u-mono">{p.icao}</span> },
              {
                key: 'position', header: t('atwi.pos.col.position'), wrap: true,
                render: p => (
                  <div>
                    <div className="u-semibold">{p.name}</div>
                    <div className="u-sm u-muted">{p.nameEn}</div>
                  </div>
                ),
              },
              {
                key: 'tasks', header: t('atwi.posAdmin.mappedTasks'), wrap: true,
                render: p => p.taskCodes.length
                  ? <span className="u-sm u-mono">{p.taskCodes.join(', ')}</span>
                  : <span className="u-sm u-warning">{t('atwi.posAdmin.noneMapped')}</span>,
              },
              { key: 'atco', header: t('atwi.pos.col.atco'), align: 'right', render: p => p.atcoCount },
              {
                key: 'actions', header: t('common.actions'), align: 'right',
                render: p => (
                  <span className="u-flex u-gap-1">
                    <Button size="sm" icon="fa-pen" onClick={() => startEdit(p)}>{t('common.edit')}</Button>
                    <Button size="sm" variant="danger" icon="fa-trash" onClick={() => handleDeletePosition(p)}>{t('common.delete')}</Button>
                  </span>
                ),
              },
            ]}
          />
        </Panel>

        <Panel title={editingPositionId ? t('atwi.posAdmin.editTitle') : t('atwi.posAdmin.newTitle')}>
          <div className="u-stack">
            <FormGrid columns={2}>
              <FormField label={t('atwi.posAdmin.icao')} required>
                <Input
                  type="text"
                  mono
                  value={positionForm.icao || ''}
                  onChange={e => setPositionForm({ ...positionForm, icao: e.target.value.toUpperCase() })}
                  placeholder="VVDN"
                  maxLength={4}
                />
              </FormField>
              <FormField label={t('atwi.posAdmin.nameVi')} required>
                <Input type="text" value={positionForm.name || ''} onChange={e => setPositionForm({ ...positionForm, name: e.target.value })} />
              </FormField>
              <FormField label={t('atwi.posAdmin.nameEn')}>
                <Input
                  type="text"
                  value={positionForm.nameEn || ''}
                  onChange={e => setPositionForm({ ...positionForm, nameEn: e.target.value })}
                  placeholder="APP Executive Controller (EC)"
                />
              </FormField>
              <FormField label={t('atwi.posAdmin.atcoCount')}>
                <Input
                  type="number"
                  min={1}
                  value={positionForm.atcoCount ?? 1}
                  onChange={e => setPositionForm({ ...positionForm, atcoCount: Math.max(1, parseInt(e.target.value) || 1) })}
                />
              </FormField>
              <FormField className="is-span-2" label={t('atwi.posAdmin.description')}>
                <Textarea rows={3} value={positionForm.description || ''} onChange={e => setPositionForm({ ...positionForm, description: e.target.value })} />
              </FormField>
            </FormGrid>
            <FormField label={t('atwi.posAdmin.mappedCodes')}>
              <div className="u-flex u-wrap u-gap-1">
                {availableTaskCodes.map(code => {
                  const active = (positionForm.taskCodes || []).includes(code);
                  return (
                    <Button key={code} size="sm" active={active} className="u-mono" onClick={() => toggleTaskCode(code)}>
                      {code}
                    </Button>
                  );
                })}
              </div>
            </FormField>
            <FormActions>
              <Button variant="primary" icon={editingPositionId ? 'fa-floppy-disk' : 'fa-plus'} onClick={handleSavePosition}>
                {editingPositionId ? t('common.save') : t('atwi.posAdmin.create')}
              </Button>
              {editingPositionId && <Button onClick={resetForm}>{t('common.cancel')}</Button>}
            </FormActions>
          </div>
        </Panel>
      </>
    );
  };

  const renderResultDetails = (result: any) => {
    if (!result) return null;
    const overallLevel = bandLevel(result.overallBand);
    const hoveredTop = hoveredWindow
      ? hoveredWindow.taskResults.filter((tr: any) => tr.count > 0).slice(0, 4)
      : [];
    return (
      <>
        {/* Số liệu tổng */}
        <Panel>
          <StatRow>
            <div className="ui-stat">
              <div className="ui-stat__label">{t('atwi.res.overall')}</div>
              <div className={`ui-stat__value atwi-level--${overallLevel}`}>{result.overallAtwiPercent}%</div>
              <div className="ui-stat__hint">{renderLevelBadge(result.overallBand)}</div>
            </div>
            <Stat
              label={t('atwi.res.duration')}
              value={formatSeconds(result.simulationDurationSec)}
              hint={tf('atwi.res.binnedIn', { sec: result.windowDurationSec })}
            />
            <Stat label={t('atwi.res.capacity')} value={formatSeconds(result.availableCapacitySec)} hint={t('atwi.res.capacityHint')} />
            <Stat label={t('atwi.res.totalLoad')} value={formatSeconds(result.totalLocalizedLoadSec)} hint={t('atwi.res.totalLoadHint')} />
          </StatRow>
        </Panel>

        {/* Biểu đồ dòng thời gian */}
        <Panel title={t('atwi.chart.title')}>
          <div className="atwi-chart">
            <div>
              {/* Tọa độ/kích thước cột là thuộc tính SVG tính từ dữ liệu; màu theo lớp .atwi-level--* */}
              <svg viewBox="0 0 1000 350" className="atwi-chart__svg" role="img" aria-label={t('atwi.chart.title')}>
                <line className="atwi-chart__grid" x1="50" y1="50" x2="950" y2="50" />
                <line className="atwi-chart__grid" x1="50" y1="125" x2="950" y2="125" />
                <line className="atwi-chart__grid" x1="50" y1="200" x2="950" y2="200" />
                <line className="atwi-chart__grid" x1="50" y1="275" x2="950" y2="275" />
                <line className="atwi-chart__axis" x1="50" y1="300" x2="950" y2="300" />
                <line className="atwi-chart__axis" x1="50" y1="50" x2="50" y2="300" />

                <text className="atwi-chart__tick" x="40" y="55" textAnchor="end">120%</text>
                <text className="atwi-chart__tick" x="40" y="125" textAnchor="end">85%</text>
                <text className="atwi-chart__tick" x="40" y="200" textAnchor="end">50%</text>
                <text className="atwi-chart__tick" x="40" y="275" textAnchor="end">15%</text>

                {result.timeseries.map((bin: any, index: number, arr: any[]) => {
                  const totalBins = arr.length;
                  const colWidth = 900 / totalBins;
                  const barWidth = Math.max(12, colWidth * 0.7);
                  const x = 50 + index * colWidth + (colWidth - barWidth) / 2;

                  const scaledAtwi = Math.min(120, bin.atwiPercent);
                  const barHeight = (scaledAtwi / 120) * 250;
                  const y = 300 - barHeight;
                  const isHovered = hoveredWindow?.windowIndex === bin.windowIndex;

                  return (
                    <g
                      key={index}
                      className="atwi-chart__bin"
                      onMouseEnter={() => setHoveredWindow(bin)}
                      onMouseLeave={() => setHoveredWindow(null)}
                    >
                      <rect
                        className={`atwi-chart__hover ${isHovered ? 'is-active' : ''}`.trim()}
                        x={50 + index * colWidth}
                        y="30"
                        width={colWidth}
                        height="270"
                      />
                      <rect
                        className={`atwi-chart__bar atwi-level--${bandLevel(bin.band)} ${isHovered ? 'is-active' : ''}`.trim()}
                        x={x}
                        y={y}
                        width={barWidth}
                        height={barHeight}
                        rx="2"
                      />
                      <text className="atwi-chart__label" x={50 + index * colWidth + colWidth / 2} y="320" textAnchor="middle">
                        {bin.timestampLabel}
                      </text>
                    </g>
                  );
                })}
              </svg>
              <div className="atwi-legend">
                {BANDS.map(b => (
                  <span key={b} className="atwi-legend__item">
                    <span className={`atwi-legend__swatch atwi-level--${bandLevel(b)}`} aria-hidden="true" />
                    {bandLabel(b)} ({bandRange(b)})
                  </span>
                ))}
              </div>
            </div>

            <div className="atwi-chart__side">
              <div className="u-semibold u-mb-2">{t('atwi.chart.binDetails')}</div>
              {hoveredWindow ? (
                <DefinitionList
                  columns={1}
                  items={[
                    { label: t('atwi.chart.time'), value: `${hoveredWindow.timestampLabel} (${hoveredWindow.startTime}s – ${hoveredWindow.endTime}s)` },
                    {
                      label: t('atwi.chart.workload'),
                      value: <span className={`u-semibold atwi-level--${bandLevel(hoveredWindow.band)}`}>{hoveredWindow.atwiPercent}%</span>,
                    },
                    { label: t('atwi.chart.aircraft'), value: hoveredWindow.activeAircraftCount },
                    { label: t('atwi.chart.derivedLoad'), value: formatSeconds(hoveredWindow.totalLocalizedLoadSec) },
                    {
                      label: t('atwi.chart.topCounts'),
                      value: hoveredTop.length ? (
                        <div className="u-flex-col u-gap-1">
                          {hoveredTop.map((tr: any) => (
                            <div key={tr.taskDefinitionId} className="u-flex-between u-sm">
                              <span className="u-mono u-muted">{tr.taskCode}</span>
                              <span className="u-num">{tr.count}</span>
                            </div>
                          ))}
                        </div>
                      ) : null,
                    },
                  ]}
                />
              ) : (
                <div className="u-sm u-muted">{t('atwi.chart.hoverHint')}</div>
              )}
            </div>
          </div>
        </Panel>

        {/* Đóng góp theo tác vụ + cảnh báo + quản trị */}
        <div className="u-grid-2">
          <Panel title={t('atwi.res.contribTitle')}>
            <div className="u-flex-col u-gap-3">
              {result.taskResults.map((tr: any) => (
                <div key={tr.taskDefinitionId} className="atwi-contrib">
                  <div className="u-flex-between">
                    <span>
                      <span className="u-semibold u-mono">{tr.taskCode}</span>{' '}
                      <span className="u-muted">{tr.taskName}</span>
                    </span>
                    <span className="u-muted u-num u-sm">
                      {tr.count} {t('atwi.res.counts')} ({tr.workloadSharePercent}%)
                    </span>
                  </div>
                  {/* Độ rộng thanh theo dữ liệu */}
                  <div className="ui-progress">
                    <div className="ui-progress__bar" style={{ width: `${tr.workloadSharePercent}%` }} />
                  </div>
                </div>
              ))}
            </div>
          </Panel>

          <div className="u-stack">
            <Panel title={t('atwi.res.warningsTitle')}>
              {result.warnings && result.warnings.length > 0 ? (
                <div className="u-flex-col">
                  {result.warnings.map((w: string, idx: number) => (
                    <Alert key={idx} tone="warning">{w}</Alert>
                  ))}
                </div>
              ) : (
                <div className="u-flex u-success">
                  <i className="fa-solid fa-circle-check" aria-hidden="true" />
                  <span>{t('atwi.res.noWarnings')}</span>
                </div>
              )}
            </Panel>

            <Panel title={t('atwi.res.govTitle')}>
              <DefinitionList
                items={[
                  { label: t('atwi.rev.modelName'), value: result.modelName },
                  { label: t('atwi.rev.version'), value: result.modelVersion, mono: true },
                  { label: t('atwi.rev.status'), value: renderModelStatus(result.modelStatus) },
                  { label: t('atwi.rev.approvedForKpi'), value: renderKpiApproved(!!result.approvedForKpi) },
                  { label: t('atwi.res.generatedAt'), value: fmt(result.generatedAt), span2: true },
                ]}
              />
            </Panel>
          </div>
        </div>
      </>
    );
  };

  // Calculator Actions
  const handleLoadSample = () => {
    if (!currentModel) return;
    const defs = currentModel.taskDefinitions.length > 0 ? currentModel.taskDefinitions : taskIndex;
    const samples = buildSampleVvts52TaskInstances(defs);

    // Save baseline counts (representing 100% COMBINED_TMA counts)
    const baseline: Record<string, number> = {};
    samples.forEach(s => {
      const taskDef = defs.find(d => d.id === s.taskDefinitionId);
      if (taskDef) {
        baseline[taskDef.code.toUpperCase()] = s.count;
      }
    });
    setBaselineScenarioCounts(baseline);
    setCalculatorInputs(samples);
    triggerSuccess(t('atwi.msg.sampleLoaded'));
  };

  const handleLoadFromScenarioFile = async () => {
    if (!calculatorScenarioFile) return;
    if (!selectedModelId) {
      triggerError(t('atwi.err.selectModel'));
      return;
    }
    try {
      setLoadingScenarioCounts(true);
      const res = await atwiApi.evaluateScenarioAtwi(
        calculatorScenarioFile,
        selectedModelId,
        300
      );

      if (res && res.taskResults) {
        const defs = (currentModel && currentModel.taskDefinitions && currentModel.taskDefinitions.length > 0) ? currentModel.taskDefinitions : taskIndex;

        // Save baseline counts (representing 100% COMBINED_TMA counts)
        const baseline: Record<string, number> = {};
        res.taskResults.forEach((r: any) => {
          baseline[r.taskCode.toUpperCase()] = r.count;
        });
        setBaselineScenarioCounts(baseline);

        const loadedInputs = defs.map(task => {
          const evalResult = res.taskResults.find((r: any) => r.taskCode.toUpperCase() === task.code.toUpperCase());
          const fullCount = evalResult ? evalResult.count : 0;
          return {
            id: `scenario-calc-${task.id}`,
            taskDefinitionId: task.id,
            count: fullCount,
            contextFactors: buildDefaultContextFactors()
          };
        });

        setCalculatorInputs(loadedInputs);
        const scenarioBase = calculatorScenarioFile.replace(/\.scn$/i, '');
        setStudyId(`study-${scenarioBase}`);
        setScenarioId(scenarioBase);

        if (res.simulationDurationSec) {
          const duration = res.simulationDurationSec;
          const hrs = Math.floor(duration / 3600);
          const mins = Math.floor((duration % 3600) / 60);
          const secs = Math.floor(duration % 60);
          const formattedEnd = [
            hrs.toString().padStart(2, '0'),
            mins.toString().padStart(2, '0'),
            secs.toString().padStart(2, '0')
          ].join(':');
          setTimeWindowStart('00:00:00');
          setTimeWindowEnd(formattedEnd);
        }
        triggerSuccess(tf('atwi.msg.countsLoaded', { file: calculatorScenarioFile }));
      } else {
        triggerError(t('atwi.err.parseCounts'));
      }
    } catch (err: any) {
      triggerError(err.message || t('atwi.err.loadCounts'));
    } finally {
      setLoadingScenarioCounts(false);
    }
  };

  const handleResetInputs = () => {
    if (!currentModel) return;
    const defs = currentModel.taskDefinitions.length > 0 ? currentModel.taskDefinitions : taskIndex;
    const reset = defs.map(task => ({
      id: `calc-${task.id}`,
      taskDefinitionId: task.id,
      count: 0,
      contextFactors: buildDefaultContextFactors()
    }));
    setBaselineScenarioCounts({});
    setCalculatorInputs(reset);
    setCalculationResult(null);
  };

  const handleCalculateAtwi = async () => {
    if (!selectedModelId) return;
    try {
      setLoading(true);
      const positionNames: Record<string, string> = {
        TSN_APP_TMA: 'Tân Sơn Nhất Approach TMA',
        LT_APP_TMA: 'Long Thành Approach TMA',
        TSN_ARR: 'Tân Sơn Nhất Arrival',
        COMBINED_TMA: 'Combined TSN & LT TMA'
      };

      const result = await atwiApi.calculateAtwi({
        modelId: selectedModelId,
        studyId,
        scenarioId,
        recordingId: recordingId || undefined,
        timeWindowStart,
        timeWindowEnd,
        taskInstances: calculatorInputs,
        controllerPositionId,
        controllerPositionName: positionNames[controllerPositionId] || controllerPositionId,
        calculationMode
      });
      setCalculationResult(result);
      triggerSuccess(t('atwi.msg.calculated'));
    } catch (err: any) {
      triggerError(err.message || t('atwi.err.calculation'));
    } finally {
      setLoading(false);
    }
  };

  // Task Index Editor Actions
  const handleAddTask = () => {
    if (!newTask.code || !newTask.name) {
      triggerError(t('atwi.err.taskRequired'));
      return;
    }
    const codeUpper = newTask.code.toUpperCase().replace(/\s+/g, '_');
    const existing = editingTasks.find(td => td.code === codeUpper);
    if (existing) {
      triggerError(tf('atwi.err.taskExists', { code: codeUpper }));
      return;
    }

    const created: AtwiTaskDefinition = {
      id: `task-${codeUpper.toLowerCase().replace(/_/g, '-')}`,
      code: codeUpper,
      name: newTask.name,
      category: (newTask.category || 'surveillance') as any,
      baseEffortSec: Number(newTask.baseEffortSec) || 0,
      description: newTask.description || '',
      evidenceLevel: (newTask.evidenceLevel || 'assumed') as any,
      source: newTask.source || 'manual',
      notes: newTask.notes || ''
    };

    const updated = [...editingTasks, created];
    setEditingTasks(updated);

    // Reset add form
    setNewTask({
      code: '',
      name: '',
      category: 'surveillance',
      baseEffortSec: 5,
      description: '',
      evidenceLevel: 'assumed',
      source: 'manual',
      notes: ''
    });
    triggerSuccess(tf('atwi.msg.taskAdded', { code: codeUpper }));
  };

  const handleUpdateTaskField = (index: number, field: keyof AtwiTaskDefinition, value: any) => {
    const copy = [...editingTasks];
    copy[index] = {
      ...copy[index],
      [field]: field === 'baseEffortSec' ? Number(value) : value
    };
    setEditingTasks(copy);
  };

  const handleDeleteTask = (index: number) => {
    const copy = [...editingTasks];
    const removed = copy.splice(index, 1)[0];
    setEditingTasks(copy);
    triggerSuccess(tf('atwi.msg.taskRemoved', { code: removed.code }));
  };

  const handleSaveTaskIndex = async () => {
    try {
      setLoading(true);
      const saved = await atwiApi.updateAtwiTaskIndex(editingTasks);
      setTaskIndex(saved);
      setEditingTasks(saved);
      // Reload current model to pick up changes
      if (selectedModelId) {
        await loadModelDetails(selectedModelId, saved);
      }
      triggerSuccess(t('atwi.msg.taskIndexSaved'));
    } catch (err: any) {
      triggerError(err.message || t('atwi.err.saveTaskIndex'));
    } finally {
      setLoading(false);
    }
  };

  const handleResetTaskIndex = () => {
    setEditingTasks([...taskIndex]);
    triggerSuccess(t('atwi.msg.taskIndexReset'));
  };

  // Parameters Edit Actions
  const handleSaveModelParams = async () => {
    if (!currentModel) return;
    const clientErrors = validateAtwiModelClientSide({
      name: editModelName,
      atcoOnPosition: editAtcoCount,
      availableSecondsPerAtcoPerHour: editAvailableSec,
      thresholds: editThresholds as any
    });

    if (clientErrors.length > 0) {
      triggerError(clientErrors.join(' '));
      return;
    }

    try {
      setLoading(true);
      const updated = await atwiApi.updateAtwiModel(currentModel.id, {
        name: editModelName,
        description: editModelDesc,
        atcoOnPosition: editAtcoCount,
        availableSecondsPerAtcoPerHour: editAvailableSec,
        coefficients: editCoeffs as any,
        thresholds: editThresholds as any,
        version: editVersion,
        notes: editNotes
      });
      // Refresh local model cache
      const fetchedModels = await atwiApi.getAtwiModels();
      setModels(fetchedModels);
      setCurrentModel(updated);
      triggerSuccess(t('atwi.msg.paramsSaved'));
    } catch (err: any) {
      triggerError(err.message || t('atwi.err.saveParams'));
    } finally {
      setLoading(false);
    }
  };

  const handleCloneModelParams = async () => {
    if (!currentModel) return;
    try {
      setLoading(true);
      const cloned = await atwiApi.cloneAtwiModel(currentModel.id, {
        name: `Draft Clone of ${currentModel.name}`,
        createdBy: reviewUser
      });
      const fetchedModels = await atwiApi.getAtwiModels();
      setModels(fetchedModels);
      setSelectedModelId(cloned.id);
      await loadModelDetails(cloned.id);
      triggerSuccess(tf('atwi.msg.cloned', { name: cloned.name }));
      setActiveTab('parameters');
    } catch (err: any) {
      triggerError(err.message || t('atwi.err.clone'));
    } finally {
      setLoading(false);
    }
  };

  // Import / Export Actions
  const handleValidateImport = () => {
    setImportError(null);
    setImportPreview(null);
    try {
      if (!importJsonText.trim()) {
        throw new Error(t('atwi.err.pasteJson'));
      }
      const parsed = JSON.parse(importJsonText);
      if (!parsed.name) {
        throw new Error(t('atwi.err.missingName'));
      }
      setImportPreview(parsed);
      triggerSuccess(t('atwi.msg.jsonValid'));
    } catch (err: any) {
      setImportError(err.message || t('atwi.err.invalidJson'));
    }
  };

  const handleImportJsonModel = async () => {
    if (!importPreview) return;
    try {
      setLoading(true);
      const imported = await atwiApi.importAtwiModelJson({
        model: importPreview,
        sourceFileName: importFileName,
        createdBy: importCreator
      });
      const fetchedModels = await atwiApi.getAtwiModels();
      setModels(fetchedModels);
      setSelectedModelId(imported.id);
      await loadModelDetails(imported.id);
      setImportJsonText('');
      setImportPreview(null);
      triggerSuccess(tf('atwi.msg.imported', { name: imported.name }));
      setActiveTab('calculator');
    } catch (err: any) {
      triggerError(err.message || t('atwi.err.import'));
    } finally {
      setLoading(false);
    }
  };

  // Governance Actions
  const handleUpdateStatus = async (targetStatus: AtwiModelStatus) => {
    if (!currentModel) return;
    try {
      setLoading(true);
      const updated = await atwiApi.updateAtwiModelStatus(currentModel.id, {
        status: targetStatus,
        user: reviewUser,
        notes: reviewNotes
      });
      const fetchedModels = await atwiApi.getAtwiModels();
      setModels(fetchedModels);
      setCurrentModel(updated);
      setReviewNotes('');
      triggerSuccess(tf('atwi.msg.statusChanged', { status: t(`atwi.modelStatus.${targetStatus}`) }));
    } catch (err: any) {
      triggerError(err.message || t('atwi.err.statusTransition'));
    } finally {
      setLoading(false);
    }
  };

  const handleApproveModel = async () => {
    if (!currentModel) return;
    try {
      setLoading(true);
      const updated = await atwiApi.approveAtwiModel(currentModel.id, {
        user: reviewUser,
        notes: reviewNotes
      });
      const fetchedModels = await atwiApi.getAtwiModels();
      setModels(fetchedModels);
      setCurrentModel(updated);
      setReviewNotes('');
      triggerSuccess(t('atwi.msg.approved'));
    } catch (err: any) {
      triggerError(err.message || t('atwi.err.approve'));
    } finally {
      setLoading(false);
    }
  };

  const handleRetireModel = async () => {
    if (!currentModel) return;
    try {
      setLoading(true);
      const updated = await atwiApi.retireAtwiModel(currentModel.id);
      const fetchedModels = await atwiApi.getAtwiModels();
      setModels(fetchedModels);
      setCurrentModel(updated);
      triggerSuccess(t('atwi.msg.retired'));
    } catch (err: any) {
      triggerError(err.message || t('atwi.err.retire'));
    } finally {
      setLoading(false);
    }
  };

  // ---- Dẫn xuất cho hiển thị ----
  const isApproved = currentModel?.metadata.status === 'approved';
  const modelWarningKey = currentModel && getModelStatusWarning(currentModel)
    ? (currentModel.metadata.status === 'draft' || currentModel.metadata.status === 'imported'
      ? 'atwi.warn.draftModel'
      : 'atwi.warn.notApproved')
    : null;
  const calculatorDefinitions = currentModel?.taskDefinitions.length ? currentModel.taskDefinitions : taskIndex;
  const calculatorRows = calculatorInputs
    .map((input, idx) => ({ input, idx, taskDef: calculatorDefinitions.find(td => td.id === input.taskDefinitionId) }))
    .filter((r): r is { input: AtwiTaskInstance; idx: number; taskDef: AtwiTaskDefinition } => !!r.taskDef);

  const updateCalculatorField = (idx: number, taskDef: AtwiTaskDefinition, field: string, val: number) => {
    const copy = [...calculatorInputs];
    if (field === 'count') {
      const newCount = Math.max(0, val);
      copy[idx].count = newCount;

      setBaselineScenarioCounts(prev => ({
        ...prev,
        [taskDef.code.toUpperCase()]: newCount
      }));
    } else {
      copy[idx].contextFactors = {
        ...copy[idx].contextFactors,
        [field]: val
      };
    }
    setCalculatorInputs(copy);
  };

  const selectedRecording = evalSource === 'recording' && selectedRecordingId
    ? recordings.find(r => (r.id || r.recordingId) === selectedRecordingId)
    : null;
  const selectedScenarioFile = evalSource === 'scenario' && selectedScenarioFileName
    ? scenarioFiles.find(f => f.fileName === selectedScenarioFileName)
    : null;

  const renderCategoryOptions = () => TASK_CATEGORIES.map(c => (
    <option key={c} value={c}>{t(`atwi.category.${c}`)}</option>
  ));
  const renderEvidenceOptions = () => EVIDENCE_LEVELS.map(ev => (
    <option key={ev} value={ev}>{t(`atwi.evidence.${ev}`)}</option>
  ));

  const tabItems = [
    // Dat TRUOC 'Tong quan': day la ket qua danh gia 46 co so x nhieu ngay,
    // dung bang so cua ban bao cao da giao Tong giam doc. Truoc 27/12/2026
    // giao dien khong co man hinh nao cho ket qua nay.
    { id: 'assessment', label: t('atwi.tab.assessment') },
    { id: 'overview', label: t('atwi.tab.overview') },
    { id: 'evaluate', label: t('atwi.tab.evaluate') },
    { id: 'positions', label: t('atwi.tab.positions') },
    { id: 'calculator', label: t('atwi.tab.calculator') },
    { id: 'task_index', label: t('atwi.tab.taskIndex') },
    { id: 'parameters', label: t('atwi.tab.parameters') },
    { id: 'import_export', label: t('atwi.tab.importExport') },
    { id: 'review_approval', label: t('atwi.tab.review') },
  ];

  return (
    <div className="fts-page">
      <PageHeader
        title={t('atwi.title')}
        description={t('atwi.description')}
        actions={(
          <>
            <Link
              to={selectedRecordingId ? `/kpi-reports?recordingId=${selectedRecordingId}` : '/kpi-reports'}
              className="ui-btn ui-btn--ghost"
            >
              <i className="fa-solid fa-chart-column" aria-hidden="true" />
              {t('atwi.kpiReports')}
            </Link>
            <label htmlFor="global-model-select" className="u-sm u-muted">{t('atwi.activeModel')}</label>
            <Select id="global-model-select" size="sm" className="atwi-model-select" value={selectedModelId} onChange={handleModelChange}>
              <option value="">{t('atwi.selectModel')}</option>
              {models.map(m => (
                <option key={m.id} value={m.id}>
                  {m.name} ({m.metadata.version})
                </option>
              ))}
            </Select>
            {currentModel && renderModelStatus(currentModel.metadata.status)}
          </>
        )}
      />

      <Alert tone="warning">{t('atwi.disclaimer')}</Alert>

      {successMsg && <Alert tone="success" onClose={() => setSuccessMsg(null)}>{successMsg}</Alert>}
      {errorMsg && <Alert tone="danger" onClose={() => setErrorMsg(null)}>{errorMsg}</Alert>}
      {modelWarningKey && (
        <Alert tone="warning" title={t('atwi.warn.calibrationTitle')}>{t(modelWarningKey)}</Alert>
      )}

      <Tabs items={tabItems} value={activeTab} onChange={setActiveTab} />

      {loading && <LoadingState />}

      {/* TAB: ĐÁNH GIÁ NHIỀU NGÀY (46 cơ sở) */}
      {activeTab === 'assessment' && <AtwiAssessmentPanel />}

      {/* TAB: TỔNG QUAN */}
      {!loading && activeTab === 'overview' && (
        <>
          <Panel title={t('atwi.ov.whatTitle')}>
            <p className="u-muted">{t('atwi.ov.whatBody')}</p>
          </Panel>

          <div className="u-grid-2">
            <Panel title={t('atwi.ov.formulaTitle')}>
              <div className="u-flex-col u-gap-3">
                <pre className="ui-code atwi-formula">ATWI % = [ Localized_Load_sec / (ATCO_on_position × Available_Seconds_per_Hour) ] × 100</pre>
                <DefinitionList
                  columns={1}
                  items={[
                    { label: <span className="u-mono">Localized_Load_sec</span>, value: t('atwi.ov.f.load') },
                    { label: <span className="u-mono">ATCO_on_position</span>, value: t('atwi.ov.f.atco') },
                    { label: <span className="u-mono">Available_Seconds</span>, value: t('atwi.ov.f.available') },
                  ]}
                />
              </div>
            </Panel>

            <Panel title={t('atwi.ov.localizedTitle')}>
              <div className="u-flex-col u-gap-3">
                <pre className="ui-code atwi-formula">Localized_Task = Base_Effort × Context_Multiplier × Evidence_Factor</pre>
                <pre className="ui-code">Context_Multiplier = 1 + c_complexity × Complexity + c_weather × Weather + c_military × Military + c_coordination × Coordination + c_airport × Airport + c_degraded × Degraded</pre>
                <DefinitionList
                  columns={1}
                  items={[
                    { label: t('atwi.ov.f.contextFactors'), value: t('atwi.ov.f.contextFactorsDesc') },
                    { label: t('atwi.ov.f.evidenceFactor'), value: t('atwi.ov.f.evidenceFactorDesc') },
                  ]}
                />
              </div>
            </Panel>
          </div>

          <div className="u-grid-2">
            <Panel title={t('atwi.ov.bandsTitle')} subtitle={currentModel ? tf('atwi.ov.bandsFromModel', { name: currentModel.name }) : t('atwi.ov.bandsDefault')}>
              <div className="atwi-bands">
                {BANDS.map(b => (
                  <div key={b} className="atwi-bands__row">
                    {renderLevelBadge(b)}
                    <span className="u-muted">{bandRange(b)} — {bandDescription(b)}</span>
                  </div>
                ))}
              </div>
            </Panel>

            <Panel title={t('atwi.ov.govTitle')}>
              <div className="u-flex-col u-gap-3">
                <p className="u-muted">{t('atwi.ov.govBody')}</p>
                <div className="atwi-flow">
                  {renderModelStatus('draft')}
                  <i className="fa-solid fa-arrow-right" aria-hidden="true" />
                  {renderModelStatus('under_review')}
                  <i className="fa-solid fa-arrow-right" aria-hidden="true" />
                  {renderModelStatus('reviewed')}
                  <i className="fa-solid fa-arrow-right" aria-hidden="true" />
                  {renderModelStatus('approved')}
                </div>
                <Alert tone="info">{t('atwi.ov.govRule')}</Alert>
              </div>
            </Panel>
          </div>
        </>
      )}

      {/* TAB: ĐÁNH GIÁ TẢI (bản ghi mô phỏng / tệp kịch bản) */}
      {!loading && activeTab === 'evaluate' && (
        <>
          <Panel title={t('atwi.ev.title')} subtitle={t('atwi.ev.subtitle')}>
            <div className="u-stack">
              <Toolbar>
                <Toolbar.Group label={t('atwi.ev.source')}>
                  <Button active={evalSource === 'recording'} icon="fa-video" onClick={() => setEvalSource('recording')}>
                    {t('atwi.ev.srcRecording')}
                  </Button>
                  <Button active={evalSource === 'scenario'} icon="fa-file-lines" onClick={() => setEvalSource('scenario')}>
                    {t('atwi.ev.srcScenario')}
                  </Button>
                </Toolbar.Group>
              </Toolbar>

              {evalSource === 'recording' ? (
                <FormGrid columns={3}>
                  <FormField label={t('atwi.ev.chooseRecording')}>
                    <Select value={selectedRecordingId} onChange={handleRecordingSelectionChange}>
                      <option value="">{t('atwi.ev.selectRecording')}</option>
                      {recordings.map((r: any) => {
                        const recId = r.id || r.recordingId;
                        if (!recId) return null;
                        return (
                          <option key={recId} value={recId}>
                            {formatRecordingLabel(r)}
                          </option>
                        );
                      })}
                    </Select>
                  </FormField>
                  <FormField label={t('atwi.ev.binSize')}>
                    <Select value={recordingWindowDuration} onChange={e => setRecordingWindowDuration(Number(e.target.value))}>
                      {renderBinSizeOptions()}
                    </Select>
                  </FormField>
                  <div className="atwi-field-end">
                    <Button
                      variant="primary"
                      icon="fa-play"
                      onClick={handleAnalyzeRecording}
                      loading={analyzingRecording}
                      disabled={analyzingRecording || !selectedRecordingId || !selectedModelId}
                    >
                      {analyzingRecording ? t('atwi.ev.analyzing') : t('atwi.ev.runRecording')}
                    </Button>
                  </div>
                </FormGrid>
              ) : (
                <FormGrid columns={3}>
                  <FormField label={t('atwi.ev.chooseScenarioFile')}>
                    <Select
                      value={selectedScenarioFileName}
                      onChange={e => {
                        setSelectedScenarioFileName(e.target.value);
                        setScenarioAnalysisResult(null);
                      }}
                    >
                      <option value="">{t('atwi.ev.selectScenarioFile')}</option>
                      {scenarioFiles.map((sf: any) => (
                        <option key={sf.fileName} value={sf.fileName}>
                          {sf.displayName} ({sf.fileName})
                        </option>
                      ))}
                    </Select>
                  </FormField>
                  <FormField label={t('atwi.ev.binSize')}>
                    <Select value={scenarioWindowDuration} onChange={e => setScenarioWindowDuration(Number(e.target.value))}>
                      {renderBinSizeOptions()}
                    </Select>
                  </FormField>
                  <div className="atwi-field-end">
                    <Button
                      variant="primary"
                      icon="fa-play"
                      onClick={handleEvaluateScenario}
                      loading={evaluatingScenario}
                      disabled={evaluatingScenario || !selectedScenarioFileName || !selectedModelId}
                    >
                      {evaluatingScenario ? t('atwi.ev.evaluating') : t('atwi.ev.runScenario')}
                    </Button>
                  </div>
                </FormGrid>
              )}

              {selectedRecording && (
                <DefinitionList
                  columns={4}
                  items={[
                    { label: t('atwi.ev.scenario'), value: selectedRecording.scenarioBaseName || selectedRecording.scenarioName },
                    { label: t('atwi.ev.dateRun'), value: fmt(selectedRecording.startTime) },
                    { label: t('atwi.ev.duration'), value: selectedRecording.durationSec ? `${Math.round(selectedRecording.durationSec)} s` : '' },
                    {
                      label: t('common.status'),
                      value: (
                        <StatusBadge
                          status={selectedRecording.postRunAnalyticsStatus === 'completed' ? 'completed' : 'pending'}
                          label={selectedRecording.postRunAnalyticsStatus === 'completed' ? t('atwi.ev.analyzed') : t('atwi.ev.pendingAnalysis')}
                        />
                      ),
                    },
                  ]}
                />
              )}

              {selectedScenarioFile && (
                <DefinitionList
                  columns={4}
                  items={[
                    { label: t('atwi.ev.scenarioName'), value: selectedScenarioFile.displayName },
                    { label: t('atwi.ev.fileSize'), value: `${Math.round(selectedScenarioFile.sizeBytes / 1024 * 10) / 10} KB` },
                    { label: t('atwi.ev.lastModified'), value: fmt(selectedScenarioFile.updatedAt) },
                    { label: t('atwi.ev.initCommand'), value: selectedScenarioFile.icCommand, mono: true },
                  ]}
                />
              )}
            </div>
          </Panel>

          {/* Tải theo vị trí kiểm soát viên (kết quả chính) */}
          {evalSource === 'recording' && recordingAnalysisResult && renderPositionBreakdown(recordingAnalysisResult)}
          {evalSource === 'scenario' && scenarioAnalysisResult && renderPositionBreakdown(scenarioAnalysisResult)}

          {/* Kết quả gộp toàn kịch bản */}
          {evalSource === 'recording' && recordingAnalysisResult && renderResultDetails(recordingAnalysisResult)}
          {evalSource === 'scenario' && scenarioAnalysisResult && renderResultDetails(scenarioAnalysisResult)}
        </>
      )}

      {/* TAB: VỊ TRÍ KIỂM SOÁT VIÊN */}
      {!loading && activeTab === 'positions' && (
        <>
          <Alert tone="info">{t('atwi.posAdmin.intro')}</Alert>
          {renderPositionsAdmin()}
        </>
      )}

      {/* TAB: MÁY TÍNH THỦ CÔNG */}
      {!loading && activeTab === 'calculator' && (
        !selectedModelId ? (
          <Panel><EmptyState title={t('atwi.calc.noModel')} /></Panel>
        ) : (
          <>
            <Panel title={t('atwi.calc.contextTitle')}>
              <div className="u-stack">
                <FormGrid columns={3}>
                  <FormField label={t('atwi.calc.studyId')}>
                    <Input type="text" mono value={studyId} onChange={e => setStudyId(e.target.value)} />
                  </FormField>
                  <FormField label={t('atwi.calc.scenarioId')}>
                    <Input type="text" mono value={scenarioId} onChange={e => setScenarioId(e.target.value)} />
                  </FormField>
                  <FormField label={t('atwi.calc.recordingId')}>
                    <Input type="text" mono value={recordingId} placeholder="recording_20260528_100000" onChange={e => setRecordingId(e.target.value)} />
                  </FormField>
                  <FormField label={t('atwi.calc.timeStart')}>
                    <Input type="text" mono value={timeWindowStart} onChange={e => setTimeWindowStart(e.target.value)} />
                  </FormField>
                  <FormField label={t('atwi.calc.timeEnd')}>
                    <Input type="text" mono value={timeWindowEnd} onChange={e => setTimeWindowEnd(e.target.value)} />
                  </FormField>
                </FormGrid>

                <Alert tone="info">{t('atwi.calc.sandboxNote')}</Alert>

                <Toolbar>
                  <Button icon="fa-folder-open" onClick={handleLoadSample}>{t('atwi.calc.loadSample')}</Button>
                  <Toolbar.Group>
                    <Select size="sm" className="atwi-model-select" value={calculatorScenarioFile} onChange={e => setCalculatorScenarioFile(e.target.value)}>
                      <option value="">{t('atwi.calc.fromScenarioFile')}</option>
                      {scenarioFiles.map((sf: any) => (
                        <option key={sf.fileName} value={sf.fileName}>
                          {sf.displayName}
                        </option>
                      ))}
                    </Select>
                    <Button
                      size="sm"
                      icon="fa-download"
                      onClick={handleLoadFromScenarioFile}
                      loading={loadingScenarioCounts}
                      disabled={!calculatorScenarioFile || loadingScenarioCounts || !selectedModelId}
                    >
                      {loadingScenarioCounts ? t('common.loading') : t('atwi.calc.loadCounts')}
                    </Button>
                  </Toolbar.Group>
                  <Button icon="fa-rotate-left" onClick={handleResetInputs}>{t('atwi.calc.resetInputs')}</Button>
                  <Toolbar.Spacer />
                  <Button variant="primary" icon="fa-calculator" onClick={handleCalculateAtwi}>{t('atwi.calc.calculate')}</Button>
                </Toolbar>
              </div>
            </Panel>

            <Panel title={t('atwi.calc.tasksTitle')} flush>
              <DataTable
                compact
                rows={calculatorRows}
                rowKey={r => r.input.id}
                emptyText={t('atwi.calc.noTasks')}
                columns={[
                  {
                    key: 'task', header: t('atwi.calc.col.task'), wrap: true,
                    render: r => (
                      <div>
                        <span className="u-semibold u-mono">{r.taskDef.code}</span>
                        <div className="u-sm u-muted">{r.taskDef.name}</div>
                      </div>
                    ),
                  },
                  { key: 'base', header: t('atwi.calc.col.baseEffort'), align: 'right', render: r => `${r.taskDef.baseEffortSec}s` },
                  {
                    key: 'count', header: t('atwi.calc.col.count'),
                    render: r => (
                      <Input
                        size="sm"
                        type="number"
                        className="atwi-cell-input--wide"
                        value={r.input.count}
                        onChange={e => updateCalculatorField(r.idx, r.taskDef, 'count', parseInt(e.target.value) || 0)}
                        min="0"
                      />
                    ),
                  },
                  ...CONTEXT_FACTOR_FIELDS.map(field => ({
                    key: field,
                    header: t(`atwi.factor.${field}`),
                    render: (r: typeof calculatorRows[number]) => (
                      <Input
                        size="sm"
                        type="number"
                        className="atwi-cell-input"
                        value={r.input.contextFactors[field]}
                        onChange={e => updateCalculatorField(r.idx, r.taskDef, field, parseFloat(e.target.value) || 0)}
                        min="0" max="3" step="0.5"
                      />
                    ),
                  })),
                  {
                    key: 'evidenceFactor', header: t('atwi.factor.evidenceFactor'),
                    render: r => (
                      <Input
                        size="sm"
                        type="number"
                        className="atwi-cell-input"
                        value={r.input.contextFactors.evidenceFactor}
                        onChange={e => updateCalculatorField(r.idx, r.taskDef, 'evidenceFactor', parseFloat(e.target.value) || 1.0)}
                        min="0.5" max="2.0" step="0.1"
                      />
                    ),
                  },
                ]}
              />
            </Panel>

            {calculationResult && (
              <Panel title={t('atwi.calc.resultTitle')}>
                <div className="atwi-result">
                  <div className="atwi-result__score">
                    <div className="ui-stat__label">{t('atwi.calc.score')}</div>
                    <div className={`atwi-result__value atwi-level--${bandLevel(calculationResult.band)}`}>
                      {formatAtwiPercent(calculationResult.atwiPercent)}
                    </div>
                    {renderLevelBadge(calculationResult.band)}
                    <p className="u-muted u-sm">{bandDescription(calculationResult.band)}</p>
                  </div>

                  <div className="u-stack">
                    <StatRow>
                      <Stat label={t('atwi.calc.totalLoad')} value={formatSeconds(calculationResult.totalLocalizedLoadSec)} />
                      <Stat label={t('atwi.calc.atcoCapacity')} value={formatSeconds(calculationResult.availableCapacitySec)} />
                      <div className="ui-stat">
                        <div className="ui-stat__label">{t('atwi.rev.status')}</div>
                        <div>{renderModelStatus(calculationResult.modelStatus)}</div>
                      </div>
                    </StatRow>

                    <DefinitionList
                      columns={3}
                      items={[
                        { label: t('atwi.calc.timeStart'), value: calculationResult.input.timeWindowStart, mono: true },
                        { label: t('atwi.calc.timeEnd'), value: calculationResult.input.timeWindowEnd, mono: true },
                        { label: t('atwi.calc.durationSec'), value: `${calculationResult.durationSec?.toFixed(1) || '0.0'} s` },
                        { label: t('atwi.calc.durationMin'), value: calculationResult.durationSec ? `${(calculationResult.durationSec / 60).toFixed(2)} min` : '0.0 min' },
                        { label: t('atwi.par.atcoCount'), value: currentModel?.atcoOnPosition || 1 },
                        { label: t('atwi.par.capacityPerHour'), value: `${currentModel?.availableSecondsPerAtcoPerHour || 3600} s` },
                        { label: t('atwi.calc.capacitySec'), value: `${calculationResult.availableCapacitySec.toFixed(1)} s` },
                        { label: t('atwi.calc.loadSec'), value: `${calculationResult.totalLocalizedLoadSec.toFixed(1)} s` },
                        { label: 'ATWI %', value: <span className="u-semibold">{formatAtwiPercent(calculationResult.atwiPercent)}</span> },
                      ]}
                    />
                    {calculationResult.durationSec !== 3600 && (
                      <div className="u-flex u-sm u-muted">
                        <i className="fa-solid fa-circle-info" aria-hidden="true" />
                        <span>{t('atwi.calc.capacityScaled')}</span>
                      </div>
                    )}
                    {calculationResult.controllerPositionId === 'COMBINED_TMA' && (
                      <Alert tone="warning">{t('atwi.calc.combinedWarning')}</Alert>
                    )}

                    <DataTable
                      compact
                      rows={calculationResult.taskResults}
                      rowKey={tr => tr.taskDefinitionId}
                      columns={[
                        {
                          key: 'task', header: t('atwi.calc.col.task'), wrap: true,
                          render: tr => <><span className="u-mono">{tr.taskCode}</span> <span className="u-muted u-sm">({tr.taskName})</span></>,
                        },
                        { key: 'count', header: t('atwi.calc.col.count'), align: 'right', render: tr => tr.count },
                        { key: 'single', header: t('atwi.calc.col.single'), align: 'right', render: tr => `${tr.localizedSingleTaskSec}s` },
                        { key: 'total', header: t('atwi.calc.col.total'), align: 'right', render: tr => <span className="u-semibold">{tr.totalSeconds}s</span> },
                        {
                          key: 'share', header: t('atwi.calc.col.share'), align: 'right',
                          render: tr => (
                            <span className="atwi-share">
                              {/* Độ rộng thanh theo dữ liệu */}
                              <span className="ui-progress"><span className="ui-progress__bar" style={{ width: `${tr.workloadSharePercent}%`, display: 'block' }} /></span>
                              <span className="atwi-share__num">{tr.workloadSharePercent}%</span>
                            </span>
                          ),
                        },
                      ]}
                    />

                    {calculationResult.warnings.length > 0 && (
                      <Alert tone="warning" title={t('atwi.res.warningsTitle')}>
                        <ul className="atwi-list">
                          {calculationResult.warnings.map((w, wi) => <li key={wi}>{w}</li>)}
                        </ul>
                      </Alert>
                    )}
                  </div>
                </div>
              </Panel>
            )}
          </>
        )
      )}

      {/* TAB: CHỈ MỤC TÁC VỤ */}
      {!loading && activeTab === 'task_index' && (
        <>
          <Alert tone="warning" title={t('atwi.ti.cautionTitle')}>{t('atwi.ti.cautionBody')}</Alert>

          <div className="atwi-grid-1-2">
            <Panel title={t('atwi.ti.addTitle')}>
              <div className="u-flex-col u-gap-3">
                <FormField label={t('atwi.ti.code')} required hint={t('atwi.ti.codeHint')}>
                  <Input type="text" mono placeholder="EMER_DESCENT" value={newTask.code} onChange={e => setNewTask({ ...newTask, code: e.target.value })} />
                </FormField>
                <FormField label={t('atwi.ti.name')} required>
                  <Input type="text" value={newTask.name} onChange={e => setNewTask({ ...newTask, name: e.target.value })} />
                </FormField>
                <FormField label={t('atwi.ti.category')}>
                  <Select value={newTask.category} onChange={e => setNewTask({ ...newTask, category: e.target.value as any })}>
                    {renderCategoryOptions()}
                  </Select>
                </FormField>
                <FormField label={t('atwi.ti.baseEffort')}>
                  <Input type="number" min="0" value={newTask.baseEffortSec} onChange={e => setNewTask({ ...newTask, baseEffortSec: parseInt(e.target.value) || 0 })} />
                </FormField>
                <FormField label={t('atwi.ti.evidence')}>
                  <Select value={newTask.evidenceLevel} onChange={e => setNewTask({ ...newTask, evidenceLevel: e.target.value as any })}>
                    {renderEvidenceOptions()}
                  </Select>
                </FormField>
                <FormField label={t('atwi.ti.source')}>
                  <Input type="text" placeholder="system_seed" value={newTask.source} onChange={e => setNewTask({ ...newTask, source: e.target.value })} />
                </FormField>
                <FormField label={t('common.description')}>
                  <Textarea rows={3} value={newTask.description} onChange={e => setNewTask({ ...newTask, description: e.target.value })} />
                </FormField>
                <FormActions>
                  <Button variant="primary" icon="fa-plus" onClick={handleAddTask}>{t('atwi.ti.addToList')}</Button>
                </FormActions>
              </div>
            </Panel>

            <Panel
              title={`${t('atwi.ti.listTitle')} (${editingTasks.length})`}
              flush
              actions={(
                <>
                  <Button size="sm" onClick={handleResetTaskIndex}>{t('atwi.ti.resetList')}</Button>
                  <Button size="sm" variant="primary" icon="fa-floppy-disk" onClick={handleSaveTaskIndex}>{t('atwi.ti.save')}</Button>
                </>
              )}
            >
              <DataTable
                compact
                maxHeight={560}
                rows={editingTasks}
                rowKey={task => task.id}
                emptyText={t('atwi.ti.empty')}
                columns={[
                  { key: 'code', header: t('atwi.ti.code'), render: task => <span className="u-mono u-semibold">{task.code}</span> },
                  {
                    key: 'name', header: t('atwi.ti.nameAndDescription'), wrap: true,
                    render: (task, idx) => (
                      <div className="u-flex-col u-gap-1">
                        <Input size="sm" type="text" value={task.name} onChange={e => handleUpdateTaskField(idx, 'name', e.target.value)} />
                        <Input size="sm" type="text" value={task.description} placeholder={t('common.description')} onChange={e => handleUpdateTaskField(idx, 'description', e.target.value)} />
                      </div>
                    ),
                  },
                  {
                    key: 'category', header: t('atwi.ti.category'),
                    render: (task, idx) => (
                      <Select size="sm" value={task.category} onChange={e => handleUpdateTaskField(idx, 'category', e.target.value)}>
                        {renderCategoryOptions()}
                      </Select>
                    ),
                  },
                  {
                    key: 'base', header: t('atwi.ti.baseShort'),
                    render: (task, idx) => (
                      <Input size="sm" type="number" min="0" className="atwi-cell-input" value={task.baseEffortSec} onChange={e => handleUpdateTaskField(idx, 'baseEffortSec', e.target.value)} />
                    ),
                  },
                  {
                    key: 'evidence', header: t('atwi.ti.evidence'),
                    render: (task, idx) => (
                      <Select size="sm" value={task.evidenceLevel} onChange={e => handleUpdateTaskField(idx, 'evidenceLevel', e.target.value)}>
                        {renderEvidenceOptions()}
                      </Select>
                    ),
                  },
                  {
                    key: 'delete', header: '', align: 'right',
                    render: (_task, idx) => (
                      <Button size="sm" variant="ghost" icon="fa-trash" iconOnly title={t('common.delete')} aria-label={t('common.delete')} onClick={() => handleDeleteTask(idx)} />
                    ),
                  },
                ]}
              />
            </Panel>
          </div>
        </>
      )}

      {/* TAB: THAM SỐ MÔ HÌNH */}
      {!loading && activeTab === 'parameters' && (
        !currentModel ? (
          <Panel><EmptyState title={t('atwi.par.noModel')} /></Panel>
        ) : (
          <>
            {isApproved && (
              <Alert tone="danger" title={t('atwi.par.lockedTitle')}>
                <div className="u-flex-between u-wrap">
                  <span>{t('atwi.par.lockedBody')}</span>
                  <Button size="sm" icon="fa-clone" onClick={handleCloneModelParams}>{t('atwi.par.cloneAsDraft')}</Button>
                </div>
              </Alert>
            )}

            <div className="u-grid-3">
              <Panel title={t('atwi.par.metaTitle')}>
                <div className="u-flex-col u-gap-3">
                  <FormField label={t('atwi.rev.modelName')}>
                    <Input type="text" value={editModelName} onChange={e => setEditModelName(e.target.value)} disabled={isApproved} />
                  </FormField>
                  <FormField label={t('common.description')}>
                    <Textarea rows={3} value={editModelDesc} onChange={e => setEditModelDesc(e.target.value)} disabled={isApproved} />
                  </FormField>
                  <FormGrid>
                    <FormField label={t('atwi.par.atcoCount')}>
                      <Input type="number" min="1" value={editAtcoCount} onChange={e => setEditAtcoCount(parseInt(e.target.value) || 1)} disabled={isApproved} />
                    </FormField>
                    <FormField label={t('atwi.par.capacityPerHour')}>
                      <Input type="number" min="1" value={editAvailableSec} onChange={e => setEditAvailableSec(parseInt(e.target.value) || 3600)} disabled={isApproved} />
                    </FormField>
                    <FormField label={t('atwi.rev.version')}>
                      <Input type="text" mono value={editVersion} onChange={e => setEditVersion(e.target.value)} disabled={isApproved} />
                    </FormField>
                    <FormField label={t('atwi.par.notes')}>
                      <Input type="text" value={editNotes} onChange={e => setEditNotes(e.target.value)} disabled={isApproved} />
                    </FormField>
                  </FormGrid>
                </div>
              </Panel>

              <Panel title={t('atwi.par.coeffTitle')} subtitle={t('atwi.par.coeffSubtitle')}>
                <div className="u-flex-col u-gap-3">
                  {Object.keys(editCoeffs).map(coeffName => (
                    <div key={coeffName} className="atwi-param-row">
                      <label className="u-mono u-sm u-muted" htmlFor={`coeff-${coeffName}`}>{coeffName}</label>
                      <Input
                        id={`coeff-${coeffName}`}
                        size="sm"
                        type="number"
                        value={editCoeffs[coeffName]}
                        onChange={e => setEditCoeffs({
                          ...editCoeffs,
                          [coeffName]: parseFloat(e.target.value) || 0
                        })}
                        disabled={isApproved}
                        min="0" step="0.01"
                      />
                    </div>
                  ))}
                </div>
              </Panel>

              <Panel title={t('atwi.par.thresholdTitle')}>
                <div className="u-flex-col u-gap-3">
                  {([
                    { key: 'normalMax', band: 'normal' as AtwiBand },
                    { key: 'watchMax', band: 'watch' as AtwiBand },
                    { key: 'highMax', band: 'high' as AtwiBand },
                  ]).map(th => (
                    <div key={th.key} className="atwi-param-row">
                      <label className={`u-semibold atwi-level--${bandLevel(th.band)}`} htmlFor={`th-${th.key}`}>
                        {tf('atwi.par.thresholdLabel', { band: bandLabel(th.band) })}
                      </label>
                      <Input
                        id={`th-${th.key}`}
                        size="sm"
                        type="number"
                        value={editThresholds[th.key]}
                        onChange={e => setEditThresholds({
                          ...editThresholds,
                          [th.key]: parseFloat(e.target.value) || 0
                        })}
                        disabled={isApproved}
                        min="0" max="200"
                      />
                    </div>
                  ))}
                </div>
              </Panel>
            </div>

            {!isApproved && (
              <Toolbar>
                <Toolbar.Spacer />
                <Button
                  onClick={async () => {
                    await loadModelDetails(currentModel.id);
                    triggerSuccess(t('atwi.msg.paramsDiscarded'));
                  }}
                >
                  {t('atwi.par.resetChanges')}
                </Button>
                <Button variant="primary" icon="fa-floppy-disk" onClick={handleSaveModelParams}>{t('atwi.par.save')}</Button>
              </Toolbar>
            )}
          </>
        )
      )}

      {/* TAB: NHẬP / XUẤT JSON */}
      {!loading && activeTab === 'import_export' && (
        <div className="u-grid-2">
          <Panel title={t('atwi.ie.exportTitle')}>
            {!currentModel ? (
              <EmptyState compact title={t('atwi.ie.exportNoModel')} />
            ) : (
              <div className="u-flex-col u-gap-3">
                <p className="u-muted">{t('atwi.ie.exportBody')}</p>
                <pre className="ui-code atwi-json">{JSON.stringify(currentModel, null, 2)}</pre>
                <div>
                  <a
                    className="ui-btn ui-btn--primary"
                    href={atwiApi.exportAtwiModelJsonUrl(currentModel.id)}
                    download={`${currentModel.id}_export.json`}
                  >
                    <i className="fa-solid fa-download" aria-hidden="true" />
                    {t('atwi.ie.exportDownload')}
                  </a>
                </div>
              </div>
            )}
          </Panel>

          <Panel title={t('atwi.ie.importTitle')}>
            <div className="u-flex-col u-gap-3">
              <p className="u-muted">{t('atwi.ie.importBody')}</p>
              <Textarea
                className="atwi-json-input"
                value={importJsonText}
                onChange={e => setImportJsonText(e.target.value)}
                placeholder={t('atwi.ie.pastePlaceholder')}
              />
              <FormGrid>
                <FormField label={t('atwi.ie.sourceFile')}>
                  <Input type="text" mono value={importFileName} onChange={e => setImportFileName(e.target.value)} />
                </FormField>
                <FormField label={t('atwi.ie.creator')}>
                  <Input type="text" value={importCreator} onChange={e => setImportCreator(e.target.value)} />
                </FormField>
              </FormGrid>
              <Toolbar>
                <Button icon="fa-check" onClick={handleValidateImport}>{t('atwi.ie.validate')}</Button>
                <Toolbar.Spacer />
                {importPreview && (
                  <Button variant="primary" icon="fa-file-import" onClick={handleImportJsonModel}>{t('atwi.ie.importDraft')}</Button>
                )}
              </Toolbar>
              {importError && <Alert tone="danger">{importError}</Alert>}
              {importPreview && (
                <Alert tone="success" title={t('atwi.ie.previewValid')}>
                  <DefinitionList
                    columns={3}
                    items={[
                      { label: t('common.name'), value: importPreview.name },
                      { label: t('atwi.rev.version'), value: importPreview.metadata?.version || '1.0', mono: true },
                      { label: t('atwi.ie.taskCount'), value: importPreview.taskDefinitions?.length || 0 },
                    ]}
                  />
                </Alert>
              )}
            </div>
          </Panel>
        </div>
      )}

      {/* TAB: THẨM ĐỊNH & PHÊ DUYỆT */}
      {!loading && activeTab === 'review_approval' && (
        !currentModel ? (
          <Panel><EmptyState title={t('atwi.rev.noModel')} /></Panel>
        ) : (
          <div className="u-grid-2-1">
            <Panel title={t('atwi.rev.identityTitle')}>
              <DefinitionList
                items={[
                  { label: t('atwi.rev.modelId'), value: currentModel.id, mono: true },
                  { label: t('atwi.rev.modelName'), value: <span className="u-semibold">{currentModel.name}</span> },
                  { label: t('atwi.rev.version'), value: currentModel.metadata.version, mono: true },
                  { label: t('atwi.rev.status'), value: renderModelStatus(currentModel.metadata.status) },
                  { label: t('atwi.rev.approvedForKpi'), value: renderKpiApproved(!!currentModel.metadata.approvedForKpi) },
                  {
                    label: t('atwi.rev.importSource'),
                    value: `${t(`atwi.source.${currentModel.metadata.source}`)}${currentModel.metadata.sourceFileName ? ` (${currentModel.metadata.sourceFileName})` : ''}`,
                  },
                  {
                    label: t('atwi.rev.createdBy'),
                    value: currentModel.metadata.createdBy
                      ? <>{currentModel.metadata.createdBy} <span className="u-sm u-muted">({fmt(currentModel.metadata.createdAt)})</span></>
                      : null,
                  },
                  {
                    label: t('atwi.rev.reviewedBy'),
                    value: currentModel.metadata.reviewedBy
                      ? <>{currentModel.metadata.reviewedBy}{currentModel.metadata.reviewedAt && <span className="u-sm u-muted"> ({fmt(currentModel.metadata.reviewedAt)})</span>}</>
                      : <span className="u-faint">{t('atwi.rev.notReviewed')}</span>,
                  },
                  {
                    label: t('atwi.rev.approvedBy'),
                    value: currentModel.metadata.approvedBy
                      ? <>{currentModel.metadata.approvedBy}{currentModel.metadata.approvedAt && <span className="u-sm u-muted"> ({fmt(currentModel.metadata.approvedAt)})</span>}</>
                      : <span className="u-faint">{t('atwi.rev.notApproved')}</span>,
                  },
                  {
                    label: t('atwi.rev.changeNotes'), span2: true,
                    value: currentModel.metadata.notes
                      ? <pre className="ui-code atwi-notes">{currentModel.metadata.notes}</pre>
                      : <span className="u-faint">{t('atwi.rev.noNotes')}</span>,
                  },
                ]}
              />
            </Panel>

            <Panel title={t('atwi.rev.opsTitle')}>
              <div className="u-flex-col u-gap-3">
                <FormField label={t('atwi.rev.reviewer')}>
                  <Input type="text" value={reviewUser} onChange={e => setReviewUser(e.target.value)} />
                </FormField>
                <FormField label={t('atwi.rev.notes')}>
                  <Textarea rows={3} placeholder={t('atwi.rev.notesPlaceholder')} value={reviewNotes} onChange={e => setReviewNotes(e.target.value)} />
                </FormField>

                <FormActions className="u-wrap">
                  {(currentModel.metadata.status === 'draft' || currentModel.metadata.status === 'imported') && (
                    <Button variant="primary" icon="fa-magnifying-glass" onClick={() => handleUpdateStatus('under_review')}>
                      {t('atwi.rev.submitForReview')}
                    </Button>
                  )}

                  {currentModel.metadata.status === 'under_review' && (
                    <>
                      <Button variant="primary" icon="fa-check" onClick={() => handleUpdateStatus('reviewed')}>{t('atwi.rev.markReviewed')}</Button>
                      <Button onClick={() => handleUpdateStatus('draft')}>{t('atwi.rev.rejectToDraft')}</Button>
                    </>
                  )}

                  {currentModel.metadata.status === 'reviewed' && (
                    <>
                      <Button variant="primary" icon="fa-circle-check" onClick={handleApproveModel}>{t('atwi.rev.approve')}</Button>
                      <Button onClick={() => handleUpdateStatus('draft')}>{t('atwi.rev.rejectToDraft')}</Button>
                    </>
                  )}

                  {currentModel.metadata.status === 'approved' && (
                    <Button variant="danger" icon="fa-power-off" onClick={handleRetireModel}>{t('atwi.rev.retire')}</Button>
                  )}

                  {currentModel.metadata.status === 'retired' && (
                    <Button icon="fa-clone" onClick={handleCloneModelParams}>{t('atwi.rev.cloneRetired')}</Button>
                  )}
                </FormActions>
              </div>
            </Panel>
          </div>
        )
      )}
    </div>
  );
};

export default AtwiWorkloadPage;
