import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { scenarioApi } from '../services/scenarioApi';
import { studyApi } from '../services/studyApi';
import { scenarioScnApi } from '../services/scenarioScnApi';
import { aiScenarioApi } from '../services/aiScenarioApi';
import { Scenario, Study, AIGenerateRequest, AIStatusResponse, CapacityScenarioConfig } from '../types/models';
import { useI18n } from '../i18n';
import { formatDateTime } from '../utils/format';
import CapacityConfigEditor from '../components/CapacityConfigEditor';
import WeatherConfigEditor from '../components/WeatherConfigEditor';
import SimpleScenarioBuilder from '../components/SimpleScenarioBuilder';
import {
  PageHeader, Toolbar, Panel, StatusBadge, EmptyState, LoadingState, Alert, Button, DefinitionList, Modal,
  FormField, FormGrid, FormActions, Input, Select, Textarea,
} from '../components/ui';
import '../styles/pages/scenarios.css';

const AIRPORTS_WITH_DATA = [
  { icao: 'VVDN', name: 'Đà Nẵng', runways: { arr: ['35L', '17R'], dep: ['35R', '17L'] } },
  { icao: 'VVTS', name: 'Tân Sơn Nhất', runways: { arr: ['25L', '07R'], dep: ['25R', '07L'] } },
  { icao: 'VVNB', name: 'Nội Bài', runways: { arr: ['11L', '29R'], dep: ['11R', '29L'] } },
  { icao: 'VVPQ', name: 'Phú Quốc', runways: { arr: ['10', '28'], dep: ['10', '28'] } },
  { icao: 'VVCR', name: 'Cam Ranh', runways: { arr: ['02', '20'], dep: ['02', '20'] } },
  { icao: 'VVCT', name: 'Cần Thơ', runways: { arr: ['08', '26'], dep: ['08', '26'] } },
];

const PROVIDER_LABELS: Record<string, string> = {
  rule_based: 'Rule-based',
  claude: 'Claude',
  gemini: 'Gemini 2.5',
};

const VALIDATION_TONE: Record<string, 'success' | 'warning' | 'danger'> = {
  passed: 'success',
  warning: 'warning',
  failed: 'danger',
};

const sum = (mix?: Record<string, number>) => Object.values(mix || {}).reduce((a: number, b: number) => a + b, 0);

const ScenariosPage = () => {
  const navigate = useNavigate();
  const { t, language } = useI18n();
  const [studies, setStudies] = useState<Study[]>([]);
  const [selectedStudyId, setSelectedStudyId] = useState<string>('');
  const [scenarios, setScenarios] = useState<Scenario[]>([]);
  const [selectedScenario, setSelectedScenario] = useState<Scenario | null>(null);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const [isEditing, setIsEditing] = useState(false);
  const [formData, setFormData] = useState<Partial<Scenario>>({});

  const [exportData, setExportData] = useState<any>(null);
  const [showScnModal, setShowScnModal] = useState(false);

  const [showSimpleModal, setShowSimpleModal] = useState(false);
  const [showAiModal, setShowAiModal] = useState(false);
  const [aiStatus, setAiStatus] = useState<AIStatusResponse | null>(null);
  const [aiForm, setAiForm] = useState<AIGenerateRequest>({
    studyId: '',
    airport: 'VVDN',
    arrRunway: '35L',
    depRunway: '35R',
    movementCount: 10,
    durationMinutes: 60,
    prompt: '',
    airacCycle: '01/26',
  });
  const [aiGenerating, setAiGenerating] = useState(false);
  const [aiError, setAiError] = useState('');

  useEffect(() => {
    studyApi.getStudies().then(data => {
      setStudies(data);
      if (data.length > 0) {
        setSelectedStudyId(data[0].id);
      }
    }).catch(console.error);
    aiScenarioApi.getStatus().then(setAiStatus).catch(() => {});
  }, []);

  const handleAiGenerate = async () => {
    if (!selectedStudyId) return;
    setAiGenerating(true);
    setAiError('');
    try {
      const res = await aiScenarioApi.generate({ ...aiForm, studyId: selectedStudyId });
      setShowAiModal(false);
      fetchScenarios(selectedStudyId);
      setSelectedScenario(res.scenario);
    } catch (e) {
      setAiError((e as Error).message);
    } finally {
      setAiGenerating(false);
    }
  };

  const openAiModal = () => {
    setAiForm(prev => ({ ...prev, studyId: selectedStudyId }));
    setAiError('');
    setShowAiModal(true);
  };

  const updateAiAirport = (icao: string) => {
    const apt = AIRPORTS_WITH_DATA.find(a => a.icao === icao);
    setAiForm(prev => ({
      ...prev,
      airport: icao,
      arrRunway: apt?.runways.arr[0] ?? '',
      depRunway: apt?.runways.dep[1] ?? apt?.runways.dep[0] ?? '',
    }));
  };

  const fetchScenarios = (studyId: string) => {
    if (!studyId) return;
    setLoading(true);
    scenarioApi.getScenarios({ studyId })
      .then(data => {
        setScenarios(data);
        if (selectedScenario) {
          const updated = data.find(s => s.id === selectedScenario.id);
          setSelectedScenario(updated || null);
        }
      })
      .catch(err => setError(err.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    fetchScenarios(selectedStudyId);
    setSelectedScenario(null);
    setIsEditing(false);
    setExportData(null);
  }, [selectedStudyId]);

  const handleSave = () => {
    if (!formData.name || !formData.type) {
      alert(t('common.requiredFields'));
      return;
    }

    if (selectedScenario?.id) {
      scenarioApi.updateScenario(selectedScenario.id, formData)
        .then(() => {
          setIsEditing(false);
          fetchScenarios(selectedStudyId);
        })
        .catch(err => alert(err.message));
    } else {
      scenarioApi.createScenario({ ...formData, studyId: selectedStudyId })
        .then(() => {
          setIsEditing(false);
          fetchScenarios(selectedStudyId);
        })
        .catch(err => alert(err.message));
    }
  };

  const handleClone = (id: string) => {
    scenarioApi.cloneScenario(id)
      .then(() => fetchScenarios(selectedStudyId))
      .catch(err => alert(err.message));
  };

  const handleValidate = (id: string) => {
    scenarioApi.validateScenario(id)
      .then(() => fetchScenarios(selectedStudyId))
      .catch(err => alert(err.message));
  };

  const handleFreeze = (id: string) => {
    if (window.confirm(t('scenarios.confirmFreeze'))) {
      scenarioApi.freezeScenario(id)
        .then(() => fetchScenarios(selectedStudyId))
        .catch(err => alert(err.message));
    }
  };

  const handleArchive = (id: string) => {
    if (window.confirm(t('scenarios.confirmArchive'))) {
      scenarioApi.archiveScenario(id)
        .then(() => {
          setSelectedScenario(null);
          fetchScenarios(selectedStudyId);
        })
        .catch(err => alert(err.message));
    }
  };

  const handleExport = (id: string) => {
    scenarioScnApi.exportScenarioScn(id)
      .then(data => setExportData(data))
      .catch(err => alert(err.message));
  };

  const copyToClipboard = (text: string) => {
    navigator.clipboard.writeText(text)
      .then(() => alert(t('scenarios.copied')))
      .catch(() => alert(t('scenarios.copyFailed')));
  };

  const updateFormData = (field: string, value: any) => {
    setFormData(prev => {
      const keys = field.split('.');
      if (keys.length === 1) return { ...prev, [field]: value };

      const newObj = { ...prev };
      let current: any = newObj;
      for (let i = 0; i < keys.length - 1; i++) {
        if (!current[keys[i]]) current[keys[i]] = {};
        current = current[keys[i]];
      }
      current[keys[keys.length - 1]] = value;
      return newObj;
    });
  };

  const startCreate = () => {
    setSelectedScenario(null);
    setFormData({ type: 'baseline', status: 'draft' });
    setIsEditing(true);
    setExportData(null);
  };

  const fmt = (iso?: string | null) => formatDateTime(iso, language);
  const sourceLabel = (source?: string) => (source ? t(`scenarios.form.source.${source}`) : '');
  const selectedAiAirport = AIRPORTS_WITH_DATA.find(a => a.icao === aiForm.airport);
  const aiKeyMissing = !!aiStatus && (
    (aiStatus.provider === 'claude' && !aiStatus.claudeConfigured) ||
    (aiStatus.provider === 'gemini' && !aiStatus.geminiConfigured)
  );

  const renderForm = () => (
    <Panel title={selectedScenario ? t('scenarios.form.edit') : t('scenarios.form.create')} fill scroll>
      <div className="u-stack">
        <FormGrid>
          <FormField label={t('scenarios.form.name')} required className="is-span-2">
            <Input value={formData.name || ''} onChange={e => updateFormData('name', e.target.value)} />
          </FormField>
          <FormField label={t('scenarios.form.type')} required>
            <Select value={formData.type || 'baseline'} onChange={e => updateFormData('type', e.target.value)}>
              <option value="baseline">{t('status.baseline')}</option>
              <option value="alternative">{t('status.alternative')}</option>
            </Select>
          </FormField>
          <FormField label={t('scenarios.form.description')}>
            <Input value={formData.description || ''} onChange={e => updateFormData('description', e.target.value)} />
          </FormField>
          <FormField label={t('scenarios.form.aixmDatasetId')}>
            <Input value={formData.aixmDatasetId || ''} onChange={e => updateFormData('aixmDatasetId', e.target.value)} />
          </FormField>
          <FormField label={t('scenarios.form.airacCycle')}>
            <Input value={formData.airacCycle || ''} onChange={e => updateFormData('airacCycle', e.target.value)} />
          </FormField>
          <FormField label={t('scenarios.form.airport')}>
            <Input value={formData.airport || ''} onChange={e => updateFormData('airport', e.target.value)} />
          </FormField>
          <FormField label={t('scenarios.form.airspace')}>
            <Input value={formData.airspace || ''} onChange={e => updateFormData('airspace', e.target.value)} />
          </FormField>
        </FormGrid>

        <div className="scenarios-group">
          <div className="scenarios-group__title">{t('scenarios.form.runway')}</div>
          <FormGrid>
            <FormField label={t('scenarios.form.arrivalRunway')}>
              <Input value={formData.runwayConfig?.arrivalRunway || ''} onChange={e => updateFormData('runwayConfig.arrivalRunway', e.target.value)} />
            </FormField>
            <FormField label={t('scenarios.form.departureRunway')}>
              <Input value={formData.runwayConfig?.departureRunway || ''} onChange={e => updateFormData('runwayConfig.departureRunway', e.target.value)} />
            </FormField>
          </FormGrid>
        </div>

        <div className="scenarios-group">
          <div className="scenarios-group__title">{t('scenarios.form.demand')}</div>
          <FormField label={t('scenarios.form.source')}>
            <Select value={formData.trafficDemand?.source || 'manual'} onChange={e => updateFormData('trafficDemand.source', e.target.value)}>
              <option value="manual">{t('scenarios.form.source.manual')}</option>
              <option value="fpl_dataset">{t('scenarios.form.source.fpl_dataset')}</option>
              <option value="template">{t('scenarios.form.source.template')}</option>
              <option value="procedure_capacity">{t('scenarios.form.source.procedure_capacity')}</option>
            </Select>
          </FormField>
          {formData.trafficDemand?.source === 'procedure_capacity' ? (
            formData.airport ? (
              <CapacityConfigEditor
                airport={formData.airport}
                value={formData.trafficDemand?.capacityConfig}
                onChange={(config: CapacityScenarioConfig) => updateFormData('trafficDemand.capacityConfig', config)}
              />
            ) : (
              <Alert tone="warning">{t('scenarios.form.airportRequired')}</Alert>
            )
          ) : (
            <FormGrid>
              <FormField label={t('scenarios.form.movementCount')}>
                <Input type="number" value={formData.trafficDemand?.movementCount || ''} onChange={e => updateFormData('trafficDemand.movementCount', parseInt(e.target.value))} />
              </FormField>
              <FormField label={t('scenarios.form.fplDatasetId')}>
                <Input value={formData.trafficDemand?.fplDatasetId || ''} onChange={e => updateFormData('trafficDemand.fplDatasetId', e.target.value)} />
              </FormField>
            </FormGrid>
          )}
        </div>

        <div className="scenarios-group">
          <div className="scenarios-group__title">{t('scenarios.form.weather')}</div>
          <WeatherConfigEditor
            value={formData.weatherConfig}
            onChange={config => updateFormData('weatherConfig', config)}
          />
        </div>

        <FormActions>
          <Button variant="primary" onClick={handleSave}>{t('common.save')}</Button>
          <Button onClick={() => setIsEditing(false)}>{t('common.cancel')}</Button>
        </FormActions>
      </div>
    </Panel>
  );

  const renderDetail = (s: Scenario) => {
    const isFrozen = s.status === 'frozen';
    const canFreeze = !isFrozen && (s.validationStatus === 'passed' || s.validationStatus === 'warning');
    const cap = s.trafficDemand?.source === 'procedure_capacity' ? s.trafficDemand.capacityConfig : undefined;
    const weather = s.weatherConfig;
    const proc = s.procedureConfig;

    return (
      <Panel
        title={<><span>{s.name}</span><StatusBadge status={s.status} /></>}
        fill
        scroll
        actions={
          <>
            {isFrozen && (
              <Button variant="primary" size="sm" icon="fa-file-export" onClick={() => handleExport(s.id)}>{t('scenarios.action.export')}</Button>
            )}
            {!isFrozen && (
              <Button variant={canFreeze ? 'default' : 'primary'} size="sm" icon="fa-check" onClick={() => handleValidate(s.id)}>{t('common.validate')}</Button>
            )}
            {canFreeze && (
              <Button variant="primary" size="sm" icon="fa-lock" onClick={() => handleFreeze(s.id)}>{t('scenarios.action.freeze')}</Button>
            )}
            <Button size="sm" icon="fa-copy" onClick={() => handleClone(s.id)}>{t('common.clone')}</Button>
          </>
        }
        footer={!isFrozen ? (
          <>
            <Button icon="fa-pen" onClick={() => { setFormData(s); setIsEditing(true); }}>{t('common.edit')}</Button>
            <Button variant="danger" icon="fa-box-archive" onClick={() => handleArchive(s.id)}>{t('common.archive')}</Button>
          </>
        ) : undefined}
      >
        <div className="u-stack">
          {exportData && (
            <Alert tone="success" title={t('scenarios.export.title')}>
              <DefinitionList
                columns={2}
                items={[
                  { label: t('scenarios.export.file'), value: exportData.scenarioFileName, mono: true },
                  { label: t('scenarios.export.baseName'), value: exportData.scenarioBaseName, mono: true },
                  { label: t('scenarios.export.path'), value: exportData.scenarioPath, mono: true, span2: true },
                  { label: t('scenarios.export.runCommand'), value: `IC ${exportData.scenarioBaseName}`, mono: true, span2: true },
                ]}
              />
              <div className="u-flex u-wrap u-mt-2">
                <Button size="sm" icon="fa-copy" onClick={() => copyToClipboard(`IC ${exportData.scenarioBaseName}`)}>{t('scenarios.action.copyCommand')}</Button>
                <Button size="sm" icon="fa-file-lines" onClick={() => setShowScnModal(true)}>{t('scenarios.action.viewScn')}</Button>
                <Button size="sm" variant="primary" icon="fa-play" onClick={() => navigate(`/simulations/live?scenarioFile=${exportData.scenarioFileName}`)}>{t('scenarios.action.openLive')}</Button>
              </div>
            </Alert>
          )}

          {s.validationStatus && s.validationStatus !== 'not_checked' && (
            <Alert
              tone={VALIDATION_TONE[s.validationStatus] || 'neutral'}
              title={<span className="u-flex">{t('scenarios.detail.validation')} <StatusBadge status={s.validationStatus} /></span>}
            >
              {s.validationMessages && s.validationMessages.length > 0 && (
                <ul className="scenarios-validation-list">
                  {s.validationMessages.map((msg, idx) => <li key={idx}>{msg}</li>)}
                </ul>
              )}
            </Alert>
          )}

          <div className="scenarios-group">
            <div className="scenarios-group__title">{t('scenarios.detail.general')}</div>
            <DefinitionList
              columns={3}
              items={[
                { label: t('common.type'), value: <StatusBadge status={s.type} /> },
                { label: t('common.status'), value: <StatusBadge status={s.status} /> },
                { label: t('common.updatedAt'), value: fmt(s.updatedAt) },
                { label: t('common.description'), value: s.description, span2: true },
                { label: t('scenarios.detail.airportAirspace'), value: s.airport || s.airspace },
                { label: t('scenarios.detail.datasetAirac'), value: s.aixmDatasetId || s.airacCycle },
                { label: t('scenarios.detail.runways'), value: s.runwayConfig?.arrivalRunway || s.runwayConfig?.departureRunway ? `${s.runwayConfig?.arrivalRunway || '—'} / ${s.runwayConfig?.departureRunway || '—'}` : '' },
                ...(s.frozenAt ? [{ label: t('scenarios.detail.frozenAt'), value: fmt(s.frozenAt) }] : []),
                ...(s.scnFileName ? [{ label: t('scenarios.detail.scnFile'), value: s.scnFileName, mono: true }] : []),
                ...(s.scenarioBaseName ? [{ label: t('scenarios.detail.baseName'), value: s.scenarioBaseName, mono: true }] : []),
                ...(s.icCommand ? [{ label: t('scenarios.detail.runCommand'), value: `IC ${s.scenarioBaseName || s.name.toLowerCase()}`, mono: true }] : []),
              ]}
            />
          </div>

          <div className="scenarios-group">
            <div className="scenarios-group__title">{t('scenarios.form.demand')}</div>
            <DefinitionList
              columns={3}
              items={cap ? [
                { label: t('scenarios.form.source'), value: sourceLabel(s.trafficDemand?.source) },
                { label: t('scenarios.detail.movementsPerHour'), value: `${sum(cap.sidMix)} / ${sum(cap.starMix)}` },
                { label: t('scenarios.detail.hoursSeed'), value: `${cap.hours} h / ${cap.seed}` },
                { label: t('scenarios.detail.separations'), value: `${cap.minArrArrGapSec} s / ${cap.depAfterArrGapSec} s / ${cap.minRunwayGapSec} s`, span2: true },
                { label: t('scenarios.detail.asas'), value: cap.asasOn ? t('scenarios.detail.on') : t('scenarios.detail.off') },
              ] : [
                { label: t('scenarios.form.source'), value: sourceLabel(s.trafficDemand?.source) },
                { label: t('scenarios.detail.fplDataset'), value: s.trafficDemand?.fplDatasetId || s.fplDatasetId },
                { label: t('scenarios.form.movementCount'), value: s.trafficDemand?.movementCount },
              ]}
            />
          </div>

          {weather && weather.mode !== 'none' && (
            <div className="scenarios-group">
              <div className="scenarios-group__title">{t('scenarios.form.weather')}</div>
              <DefinitionList
                columns={3}
                items={[
                  { label: t('scenarios.detail.weatherMode'), value: t(`scenarios.weather.mode.${weather.mode}`) },
                  { label: t('scenarios.detail.wind'), value: weather.windDirection !== undefined || weather.windSpeedKt !== undefined ? `${weather.windDirection ?? '—'}° / ${weather.windSpeedKt ?? '—'} kt` : '' },
                  { label: t('scenarios.detail.visibilityCeiling'), value: weather.visibilityM !== undefined || weather.ceilingFt !== undefined ? `${weather.visibilityM ?? '—'} m / ${weather.ceilingFt ?? '—'} ft` : '' },
                  ...(weather.description ? [{ label: t('scenarios.weather.notes'), value: weather.description, span2: true }] : []),
                ]}
              />
            </div>
          )}

          {proc && proc.sidStarMode !== 'none' && (
            <div className="scenarios-group">
              <div className="scenarios-group__title">{t('scenarios.form.procedure')}</div>
              <DefinitionList
                columns={3}
                items={[
                  { label: t('scenarios.detail.sidStarMode'), value: proc.sidStarMode },
                  { label: t('scenarios.detail.sids'), value: proc.selectedSids?.join(', ') },
                  { label: t('scenarios.detail.stars'), value: proc.selectedStars?.join(', ') },
                  { label: t('scenarios.detail.iaps'), value: proc.selectedIaps?.join(', ') },
                ]}
              />
            </div>
          )}
        </div>
      </Panel>
    );
  };

  return (
    <div className="fts-page">
      <PageHeader
        title={t('scenarios.title')}
        description={t('scenarios.description')}
        actions={
          <>
            <Button disabled={!selectedStudyId} onClick={() => setShowSimpleModal(true)}>{t('scenarios.simpleButton')}</Button>
            <Button disabled={!selectedStudyId} onClick={openAiModal}>
              {t('scenarios.aiButton')}
              {aiStatus && <span className="u-muted u-sm">({PROVIDER_LABELS[aiStatus.provider] ?? aiStatus.provider})</span>}
            </Button>
            <Button variant="primary" icon="fa-plus" disabled={!selectedStudyId} onClick={startCreate}>{t('scenarios.create')}</Button>
          </>
        }
      />

      <Toolbar>
        <Toolbar.Group label={t('scenarios.study')}>
          <Select size="sm" value={selectedStudyId} onChange={e => setSelectedStudyId(e.target.value)}>
            <option value="">{t('scenarios.studyPlaceholder')}</option>
            {studies.map(s => (
              <option key={s.id} value={s.id}>{s.name}</option>
            ))}
          </Select>
        </Toolbar.Group>
      </Toolbar>

      <div className="ui-split">
        <Panel title={t('scenarios.listTitle')} flush fill scroll>
          {loading && <LoadingState />}
          {error && <Alert tone="danger">{error}</Alert>}
          {!loading && !error && scenarios.length === 0 && (
            <EmptyState compact title={selectedStudyId ? t('scenarios.empty') : t('scenarios.emptyNoStudy')} />
          )}
          {scenarios.length > 0 && (
            <div className="ui-list">
              {scenarios.map(s => (
                <button
                  type="button"
                  key={s.id}
                  className={`ui-list__item ${selectedScenario?.id === s.id ? 'is-selected' : ''}`.trim()}
                  onClick={() => { setSelectedScenario(s); setIsEditing(false); setExportData(null); }}
                >
                  <div className="ui-list__title">
                    <span className="u-truncate">{s.name}</span>
                    <StatusBadge status={s.status} />
                  </div>
                  <div className="ui-list__meta">
                    <StatusBadge status={s.type} />
                    <span className="u-num">{fmt(s.updatedAt)}</span>
                  </div>
                </button>
              ))}
            </div>
          )}
        </Panel>

        {isEditing ? renderForm() : selectedScenario ? renderDetail(selectedScenario) : (
          <Panel fill>
            <EmptyState title={t('scenarios.selectToView')} />
          </Panel>
        )}
      </div>

      <Modal open={showSimpleModal} title={t('scenarios.simple.title')} onClose={() => setShowSimpleModal(false)}>
        <SimpleScenarioBuilder
          studyId={selectedStudyId}
          onCreated={(s) => {
            // Don't auto-close: SimpleScenarioBuilder shows a "saved to
            // FTS Server/scenario/..." confirmation the user should
            // actually see, not have yanked away immediately.
            fetchScenarios(selectedStudyId);
            setSelectedScenario(s);
          }}
        />
      </Modal>

      <Modal
        open={showAiModal}
        title={t('scenarios.ai.title')}
        onClose={() => setShowAiModal(false)}
        footer={
          <>
            <Button onClick={() => setShowAiModal(false)}>{t('common.cancel')}</Button>
            <Button variant="primary" loading={aiGenerating} disabled={aiGenerating || !selectedStudyId} onClick={handleAiGenerate}>
              {aiGenerating ? t('scenarios.ai.generating') : t('scenarios.ai.generate')}
            </Button>
          </>
        }
      >
        <div className="u-stack">
          {aiStatus && (
            <Alert tone={aiKeyMissing ? 'warning' : 'info'}>
              {t('scenarios.ai.provider')}: <span className="u-semibold">{PROVIDER_LABELS[aiStatus.provider] ?? aiStatus.provider}</span>
              {aiKeyMissing && <div>{t('scenarios.ai.keyMissing')}</div>}
            </Alert>
          )}

          <FormField label={t('scenarios.ai.airport')}>
            <Select value={aiForm.airport} onChange={e => updateAiAirport(e.target.value)}>
              {AIRPORTS_WITH_DATA.map(a => (
                <option key={a.icao} value={a.icao}>{a.icao} — {a.name}</option>
              ))}
            </Select>
          </FormField>

          <FormGrid>
            <FormField label={t('scenarios.ai.arrRunway')}>
              <Select value={aiForm.arrRunway} onChange={e => setAiForm(p => ({ ...p, arrRunway: e.target.value }))}>
                {(selectedAiAirport?.runways.arr ?? []).map(rwy => (
                  <option key={rwy} value={rwy}>{rwy}</option>
                ))}
              </Select>
            </FormField>
            <FormField label={t('scenarios.ai.depRunway')}>
              <Select value={aiForm.depRunway} onChange={e => setAiForm(p => ({ ...p, depRunway: e.target.value }))}>
                {(selectedAiAirport?.runways.dep ?? []).map(rwy => (
                  <option key={rwy} value={rwy}>{rwy}</option>
                ))}
              </Select>
            </FormField>
          </FormGrid>

          <FormGrid>
            <FormField label={t('scenarios.ai.movementCount')}>
              <Input
                type="number" min={1} max={50}
                value={aiForm.movementCount}
                onChange={e => setAiForm(p => ({ ...p, movementCount: parseInt(e.target.value) || 10 }))}
              />
            </FormField>
            <FormField label={t('scenarios.ai.duration')}>
              <Input
                type="number" min={10} max={240}
                value={aiForm.durationMinutes}
                onChange={e => setAiForm(p => ({ ...p, durationMinutes: parseInt(e.target.value) || 60 }))}
              />
            </FormField>
          </FormGrid>

          <FormField label={t('scenarios.ai.prompt')} hint={t('scenarios.ai.promptHint')}>
            <Textarea
              value={aiForm.prompt}
              onChange={e => setAiForm(p => ({ ...p, prompt: e.target.value }))}
              rows={4}
              placeholder={t('scenarios.ai.promptPlaceholder')}
            />
          </FormField>

          {aiError && <Alert tone="danger">{aiError}</Alert>}
        </div>
      </Modal>

      <Modal open={showScnModal && !!exportData} title={exportData?.scenarioFileName} onClose={() => setShowScnModal(false)} wide>
        <pre className="ui-code scenarios-scn">{exportData?.scnContent}</pre>
      </Modal>
    </div>
  );
};

export default ScenariosPage;
