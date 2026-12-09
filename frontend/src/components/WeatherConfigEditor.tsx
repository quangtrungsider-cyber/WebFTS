import React, { useEffect, useState } from 'react';
import { weatherPresetsApi, WeatherPreset } from '../services/weatherPresetsApi';
import { WeatherConfig } from '../types/models';
import { useI18n } from '../i18n';
import { FormField, FormGrid, Input, Select } from './ui';

const MODES: WeatherConfig['mode'][] = ['none', 'vfr', 'ifr', 'cb_ts', 'low_visibility', 'custom'];

interface Props {
  value?: WeatherConfig;
  onChange: (config: WeatherConfig) => void;
}

/** Weather config editor for the scenario form. Wind direction/speed become
 * a real `WIND` stack command in the exported .scn (scn_generator.py's
 * _weather_lines) -- visibility/ceiling have no equivalent BlueSky command,
 * so they're kept as reference-only fields (labeled as such below) rather
 * than pretending they affect the simulation. */
const WeatherConfigEditor: React.FC<Props> = ({ value, onChange }) => {
  const { t } = useI18n();
  const [presets, setPresets] = useState<WeatherPreset[]>([]);

  useEffect(() => {
    weatherPresetsApi.list().then(setPresets).catch(() => setPresets([]));
  }, []);

  const cfg: WeatherConfig = value ?? { mode: 'none' };
  const set = (patch: Partial<WeatherConfig>) => onChange({ ...cfg, ...patch });

  const applyPreset = (id: string) => {
    const preset = presets.find(p => p.id === id);
    if (!preset) return;
    set({
      mode: preset.mode,
      description: preset.description,
      windDirection: preset.windDirection ?? undefined,
      windSpeedKt: preset.windSpeedKt ?? undefined,
      visibilityM: preset.visibilityM ?? undefined,
      ceilingFt: preset.ceilingFt ?? undefined,
    });
  };

  const numOrUndefined = (v: string) => (v === '' ? undefined : Number(v));

  return (
    <div className="u-stack">
      {presets.length > 0 && (
        <FormField label={t('scenarios.weather.preset')}>
          <Select defaultValue="" onChange={e => e.target.value && applyPreset(e.target.value)}>
            <option value="">{t('scenarios.weather.presetPlaceholder')}</option>
            {presets.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}
          </Select>
        </FormField>
      )}

      <FormField label={t('scenarios.weather.mode')}>
        <Select value={cfg.mode} onChange={e => set({ mode: e.target.value as WeatherConfig['mode'] })}>
          {MODES.map(m => <option key={m} value={m}>{t(`scenarios.weather.mode.${m}`)}</option>)}
        </Select>
      </FormField>

      {cfg.mode !== 'none' && (
        <>
          <FormGrid>
            <FormField label={t('scenarios.weather.windDirection')} hint={t('scenarios.weather.windHint')}>
              <Input type="number" min={0} max={359} value={cfg.windDirection ?? ''}
                onChange={e => set({ windDirection: numOrUndefined(e.target.value) })} />
            </FormField>
            <FormField label={t('scenarios.weather.windSpeed')} hint={t('scenarios.weather.windHint')}>
              <Input type="number" min={0} value={cfg.windSpeedKt ?? ''}
                onChange={e => set({ windSpeedKt: numOrUndefined(e.target.value) })} />
            </FormField>
          </FormGrid>

          <FormGrid>
            <FormField label={t('scenarios.weather.visibility')} hint={t('scenarios.weather.referenceOnly')}>
              <Input type="number" min={0} value={cfg.visibilityM ?? ''}
                onChange={e => set({ visibilityM: numOrUndefined(e.target.value) })} />
            </FormField>
            <FormField label={t('scenarios.weather.ceiling')} hint={t('scenarios.weather.referenceOnly')}>
              <Input type="number" min={0} value={cfg.ceilingFt ?? ''}
                onChange={e => set({ ceilingFt: numOrUndefined(e.target.value) })} />
            </FormField>
          </FormGrid>

          <FormField label={t('scenarios.weather.notes')}>
            <Input value={cfg.description ?? ''} onChange={e => set({ description: e.target.value })} />
          </FormField>
        </>
      )}
    </div>
  );
};

export default WeatherConfigEditor;
