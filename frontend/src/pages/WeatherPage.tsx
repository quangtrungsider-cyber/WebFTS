import React, { useEffect, useState } from 'react';
import { weatherPresetsApi, WeatherPreset } from '../services/weatherPresetsApi';
import { useI18n } from '../i18n';
import ScenarioDataTabs from '../components/ScenarioDataTabs';
import {
  PageHeader, Panel, Button, Alert, LoadingState, EmptyState, StatusBadge, FormField, Input, Select, FormGrid, FormActions,
} from '../components/ui';
import '../styles/pages/scenario-data.css';

const MODES: WeatherPreset['mode'][] = ['none', 'vfr', 'ifr', 'cb_ts', 'low_visibility', 'custom'];

function emptyDraft(): Partial<WeatherPreset> {
  return { name: '', description: '', mode: 'vfr', windDirection: 0, windSpeedKt: 0, visibilityM: null, ceilingFt: null };
}

type NumKey = 'windDirection' | 'windSpeedKt' | 'visibilityM' | 'ceilingFt';

const WeatherPage = () => {
  const { t } = useI18n();
  const [presets, setPresets] = useState<WeatherPreset[]>([]);
  const [selected, setSelected] = useState<string | null>(null);
  const [draft, setDraft] = useState<Partial<WeatherPreset>>(emptyDraft());
  const [isNew, setIsNew] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = () => {
    setLoading(true);
    weatherPresetsApi.list()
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
        const created = await weatherPresetsApi.create(draft);
        setIsNew(false);
        setSelected(created.id);
      } else if (selected) {
        await weatherPresetsApi.update(selected, draft);
      }
      load();
    } catch (e: any) {
      setError(e.message);
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await weatherPresetsApi.remove(id);
      if (selected === id) setSelected(null);
      load();
    } catch (e: any) {
      setError(e.message);
    }
  };

  const modeLabel = (mode: string) => t(`weather.mode.${mode}`);

  const numField = (key: NumKey, label: string, max?: number) => (
    <FormField label={label}>
      <Input
        type="number" min={0} max={max} value={draft[key] ?? ''}
        onChange={e => setDraft({ ...draft, [key]: e.target.value === '' ? null : Number(e.target.value) })}
      />
    </FormField>
  );

  return (
    <div className="fts-page">
      <ScenarioDataTabs />
      <PageHeader
        title={t('nav.scenariosWeather')}
        description={t('weather.description')}
        actions={<Button variant="primary" icon="fa-plus" onClick={startNew}>{t('weather.newPreset')}</Button>}
      />

      {error && <Alert tone="danger" onClose={() => setError('')}>{error}</Alert>}
      {loading ? (
        <LoadingState />
      ) : (
        <div className="ui-split">
          <Panel title={t('weather.listTitle')} flush>
            {presets.length === 0 ? (
              <EmptyState compact title={t('weather.empty')} />
            ) : (
              <div className="ui-list">
                {presets.map(p => (
                  <button
                    key={p.id}
                    type="button"
                    className={`ui-list__item ${selected === p.id && !isNew ? 'is-selected' : ''}`.trim()}
                    onClick={() => { setIsNew(false); setSelected(p.id); }}
                  >
                    <div className="ui-list__title">
                      <span className="u-truncate">{p.name}</span>
                      <StatusBadge label={modeLabel(p.mode)} />
                    </div>
                    <div className="ui-list__meta">
                      <span>
                        {p.windDirection != null && p.windSpeedKt != null
                          ? `${t('weather.wind')} ${p.windDirection}° / ${p.windSpeedKt} kt`
                          : t('weather.noWind')}
                      </span>
                    </div>
                  </button>
                ))}
              </div>
            )}
          </Panel>

          <Panel title={isNew ? t('weather.newPreset') : (draft.name || t('common.details'))}>
            {(selected || isNew) ? (
              <div className="u-stack">
                <FormGrid>
                  <FormField label={t('weather.field.name')} required className="is-span-2">
                    <Input value={draft.name ?? ''} onChange={e => setDraft({ ...draft, name: e.target.value })} />
                  </FormField>
                  <FormField label={t('common.description')} className="is-span-2">
                    <Input value={draft.description ?? ''} onChange={e => setDraft({ ...draft, description: e.target.value })} />
                  </FormField>
                  <FormField label={t('weather.field.mode')}>
                    <Select value={draft.mode ?? 'vfr'} onChange={e => setDraft({ ...draft, mode: e.target.value as WeatherPreset['mode'] })}>
                      {MODES.map(m => <option key={m} value={m}>{modeLabel(m)}</option>)}
                    </Select>
                  </FormField>
                  <div />
                  {numField('windDirection', t('weather.field.windDirection'), 359)}
                  {numField('windSpeedKt', t('weather.field.windSpeed'))}
                  {numField('visibilityM', t('weather.field.visibility'))}
                  {numField('ceilingFt', t('weather.field.ceiling'))}
                </FormGrid>
                <FormActions>
                  <Button variant="primary" onClick={handleSave}>{t('common.save')}</Button>
                  {!isNew && selected && (
                    <Button variant="danger" onClick={() => handleDelete(selected)}>{t('common.delete')}</Button>
                  )}
                </FormActions>
              </div>
            ) : (
              <EmptyState compact title={t('weather.selectHint')} />
            )}
          </Panel>
        </div>
      )}
    </div>
  );
};

export default WeatherPage;
