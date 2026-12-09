import React, { useEffect, useState } from 'react';
import { airportProceduresApi } from '../services/airportProceduresApi';
import { constraintPresetsApi, ConstraintPreset } from '../services/constraintPresetsApi';
import { AirportProcedures, CapacityScenarioConfig } from '../types/models';
import { useI18n } from '../i18n';
import { Alert, Checkbox, FormField, FormGrid, Input, LoadingState, Select } from './ui';

const fill = (s: string, vars: Record<string, string | number>) =>
  s.replace(/\{(\w+)\}/g, (_, k: string) => String(vars[k] ?? ''));

function defaultConfig(procs: AirportProcedures): CapacityScenarioConfig {
  return {
    sidMix: { ...procs.defaultSidMix },
    starMix: { ...procs.defaultStarMix },
    hours: 1,
    seed: 20260727,
    asasOn: false,
    minArrArrGapSec: 180,
    depAfterArrGapSec: 30,
    minRunwayGapSec: 60,
  };
}

interface Props {
  airport: string;
  value?: CapacityScenarioConfig;
  onChange: (config: CapacityScenarioConfig) => void;
}

/** Real SID/STAR-mix capacity scenario editor -- the "form đơn giản" stand-in
 * for TAAM's IDIS/GTOOL: lets a study author set movements/hour per real
 * published SID/STAR transition, separation minima, and a few run
 * parameters, without touching capacity_scenario_engine.py's Python code. */
const CapacityConfigEditor: React.FC<Props> = ({ airport, value, onChange }) => {
  const { t } = useI18n();
  const [procs, setProcs] = useState<AirportProcedures | null>(null);
  const [presets, setPresets] = useState<ConstraintPreset[]>([]);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    constraintPresetsApi.list().then(setPresets).catch(() => setPresets([]));
  }, []);

  useEffect(() => {
    if (!airport) return;
    setLoading(true);
    setError('');
    airportProceduresApi.getProcedures(airport)
      .then(p => {
        setProcs(p);
        if (!value || Object.keys(value.sidMix || {}).length === 0) {
          onChange(defaultConfig(p));
        }
      })
      .catch(e => setError(e.message))
      .finally(() => setLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [airport]);

  if (loading) return <LoadingState text={t('scenarios.capacity.loading')} />;
  if (error) return <Alert tone="danger">{error}</Alert>;
  if (!procs || !value) return null;

  const setMix = (kind: 'sidMix' | 'starMix', name: string, count: number) => {
    onChange({ ...value, [kind]: { ...value[kind], [name]: Math.max(0, count) } });
  };

  const depPerHour = Object.values(value.sidMix).reduce((a, b) => a + b, 0);
  const arrPerHour = Object.values(value.starMix).reduce((a, b) => a + b, 0);

  const renderMixTable = (kind: 'sidMix' | 'starMix', names: string[], label: string, total: number) => (
    <div className="u-flex-col">
      <div className="scenarios-group__title">
        <span>{label}</span>
        <span className="u-sm u-muted">{fill(t('scenarios.capacity.total'), { n: total })}</span>
      </div>
      <div className="scenarios-mix">
        {names.map(name => (
          <React.Fragment key={name}>
            <label htmlFor={`cap-${kind}-${name}`}>{name}</label>
            <Input
              id={`cap-${kind}-${name}`}
              type="number" min={0} size="sm"
              value={value[kind][name] ?? 0}
              onChange={e => setMix(kind, name, parseInt(e.target.value) || 0)}
            />
          </React.Fragment>
        ))}
      </div>
    </div>
  );

  return (
    <div className="u-stack">
      <div className="u-sm u-muted">
        {fill(t('scenarios.capacity.intro'), { icao: procs.icao, dep: procs.depRunway, arr: procs.arrRunway })}
      </div>

      <FormGrid>
        {renderMixTable('sidMix', procs.sidTransitions, t('scenarios.capacity.sid'), depPerHour)}
        {renderMixTable('starMix', procs.starTransitions, t('scenarios.capacity.star'), arrPerHour)}
      </FormGrid>

      {presets.length > 0 && (
        <FormField label={t('scenarios.capacity.preset')}>
          <Select
            defaultValue=""
            onChange={e => {
              const preset = presets.find(p => p.id === e.target.value);
              if (preset) {
                onChange({
                  ...value,
                  minArrArrGapSec: preset.minArrArrGapSec,
                  depAfterArrGapSec: preset.depAfterArrGapSec,
                  minRunwayGapSec: preset.minRunwayGapSec,
                });
              }
            }}
          >
            <option value="">{t('scenarios.capacity.presetPlaceholder')}</option>
            {presets.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}
          </Select>
        </FormField>
      )}

      <FormGrid columns={3}>
        <FormField label={t('scenarios.capacity.minArrArr')}>
          <Input type="number" min={0} value={value.minArrArrGapSec}
            onChange={e => onChange({ ...value, minArrArrGapSec: parseInt(e.target.value) || 0 })} />
        </FormField>
        <FormField label={t('scenarios.capacity.depAfterArr')}>
          <Input type="number" min={0} value={value.depAfterArrGapSec}
            onChange={e => onChange({ ...value, depAfterArrGapSec: parseInt(e.target.value) || 0 })} />
        </FormField>
        <FormField label={t('scenarios.capacity.minRunwayGap')}>
          <Input type="number" min={0} value={value.minRunwayGapSec}
            onChange={e => onChange({ ...value, minRunwayGapSec: parseInt(e.target.value) || 0 })} />
        </FormField>
      </FormGrid>

      <FormGrid columns={3}>
        <FormField label={t('scenarios.capacity.hours')}>
          <Input type="number" min={1} max={24} value={value.hours}
            onChange={e => onChange({ ...value, hours: parseInt(e.target.value) || 1 })} />
        </FormField>
        <FormField label={t('scenarios.capacity.seed')}>
          <Input type="number" value={value.seed}
            onChange={e => onChange({ ...value, seed: parseInt(e.target.value) || 0 })} />
        </FormField>
        <div className="scenarios-check">
          <Checkbox
            label={t('scenarios.capacity.asas')}
            checked={value.asasOn}
            onChange={e => onChange({ ...value, asasOn: e.target.checked })}
          />
        </div>
      </FormGrid>
    </div>
  );
};

export default CapacityConfigEditor;
