import React, { useEffect, useState } from 'react';
import { constraintPresetsApi, ConstraintPreset } from '../services/constraintPresetsApi';
import { useI18n } from '../i18n';
import ScenarioDataTabs from '../components/ScenarioDataTabs';
import {
  PageHeader, Panel, Button, Alert, LoadingState, EmptyState, FormField, Input, FormGrid, FormActions,
} from '../components/ui';
import '../styles/pages/scenario-data.css';

function emptyDraft(): Partial<ConstraintPreset> {
  return { name: '', description: '', minArrArrGapSec: 180, depAfterArrGapSec: 30, minRunwayGapSec: 60 };
}

const ConstraintsPage = () => {
  const { t } = useI18n();
  const [presets, setPresets] = useState<ConstraintPreset[]>([]);
  const [selected, setSelected] = useState<string | null>(null);
  const [draft, setDraft] = useState<Partial<ConstraintPreset>>(emptyDraft());
  const [isNew, setIsNew] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = () => {
    setLoading(true);
    constraintPresetsApi.list()
      .then(list => { setPresets(list); if (!selected && list.length > 0) setSelected(list[0].id); })
      .catch(e => setError(e.message))
      .finally(() => setLoading(false));
  };

  useEffect(load, []); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (isNew) return;
    const preset = presets.find(p => p.id === selected);
    if (preset) setDraft(preset);
  }, [selected, presets, isNew]);

  const startNew = () => { setIsNew(true); setSelected(null); setDraft(emptyDraft()); };

  const handleSave = async () => {
    try {
      if (isNew) {
        const created = await constraintPresetsApi.create(draft);
        setIsNew(false);
        setSelected(created.id);
      } else if (selected) {
        await constraintPresetsApi.update(selected, draft);
      }
      load();
    } catch (e: any) {
      setError(e.message);
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await constraintPresetsApi.remove(id);
      if (selected === id) setSelected(null);
      load();
    } catch (e: any) {
      setError(e.message);
    }
  };

  const numField = (key: 'minArrArrGapSec' | 'depAfterArrGapSec' | 'minRunwayGapSec', label: string) => (
    <FormField label={label}>
      <Input
        type="number" min={0} value={draft[key] ?? 0}
        onChange={e => setDraft({ ...draft, [key]: parseInt(e.target.value) || 0 })}
      />
    </FormField>
  );

  return (
    <div className="fts-page">
      <ScenarioDataTabs />
      <PageHeader
        title={t('nav.scenariosConstraints')}
        description={t('constraints.description')}
        actions={<Button variant="primary" icon="fa-plus" onClick={startNew}>{t('constraints.newPreset')}</Button>}
      />

      {error && <Alert tone="danger" onClose={() => setError('')}>{error}</Alert>}
      {loading ? (
        <LoadingState />
      ) : (
        <div className="ui-split">
          <Panel title={t('constraints.listTitle')} flush>
            {presets.length === 0 ? (
              <EmptyState compact title={t('constraints.empty')} />
            ) : (
              <div className="ui-list">
                {presets.map(p => (
                  <button
                    key={p.id}
                    type="button"
                    className={`ui-list__item ${selected === p.id && !isNew ? 'is-selected' : ''}`.trim()}
                    onClick={() => { setIsNew(false); setSelected(p.id); }}
                  >
                    <div className="ui-list__title">{p.name}</div>
                    <div className="ui-list__meta">
                      <span>ARR-ARR {p.minArrArrGapSec}s · DEP/ARR {p.depAfterArrGapSec}s · RWY {p.minRunwayGapSec}s</span>
                    </div>
                  </button>
                ))}
              </div>
            )}
          </Panel>

          <Panel title={isNew ? t('constraints.newPreset') : (draft.name || t('common.details'))}>
            {(selected || isNew) ? (
              <div className="u-stack">
                <FormGrid>
                  <FormField label={t('constraints.field.name')} required className="is-span-2">
                    <Input value={draft.name ?? ''} onChange={e => setDraft({ ...draft, name: e.target.value })} />
                  </FormField>
                  <FormField label={t('common.description')} className="is-span-2">
                    <Input value={draft.description ?? ''} onChange={e => setDraft({ ...draft, description: e.target.value })} />
                  </FormField>
                  {numField('minArrArrGapSec', t('constraints.field.minArrArr'))}
                  {numField('depAfterArrGapSec', t('constraints.field.depAfterArr'))}
                  {numField('minRunwayGapSec', t('constraints.field.minRunwayGap'))}
                </FormGrid>
                <FormActions>
                  <Button variant="primary" onClick={handleSave}>{t('common.save')}</Button>
                  {!isNew && selected && (
                    <Button variant="danger" onClick={() => handleDelete(selected)}>{t('common.delete')}</Button>
                  )}
                </FormActions>
              </div>
            ) : (
              <EmptyState compact title={t('constraints.selectHint')} />
            )}
          </Panel>
        </div>
      )}
    </div>
  );
};

export default ConstraintsPage;
