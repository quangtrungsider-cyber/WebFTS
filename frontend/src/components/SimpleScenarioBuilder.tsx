import React, { useEffect, useState } from 'react';
import { airportProceduresApi } from '../services/airportProceduresApi';
import { scenarioApi } from '../services/scenarioApi';
import { scenarioScnApi } from '../services/scenarioScnApi';
import { AirportProcedures, Scenario } from '../types/models';
import { useI18n } from '../i18n';
import { Alert, Button, FormField, LoadingState, Select } from './ui';

interface ExportResult {
  icCommand: string;
  scenarioPath: string;
}

const fill = (s: string, vars: Record<string, string | number>) =>
  s.replace(/\{(\w+)\}/g, (_, k: string) => String(vars[k] ?? ''));

interface Props {
  studyId: string;
  onCreated: (scenario: Scenario) => void;
}

/** Lightweight "1 aircraft" scenario builder: pick an airport, a real STAR
 * transition, and (when the airport publishes more than one) an IAP label,
 * then create+freeze+export in one click. Under the hood this is just the
 * SAME real procedure_capacity engine (capacity_scenario_engine.py) the
 * advanced "Sức chứa" form uses, with sidMix={} (no departures) and
 * starMix={star: 1} (exactly one arrival) -- not a separate/simpler engine,
 * so the flown route is the real one, not a shortcut. */
const SimpleScenarioBuilder: React.FC<Props> = ({ studyId, onCreated }) => {
  const { t } = useI18n();
  const [airports, setAirports] = useState<string[]>([]);
  const [airport, setAirport] = useState('');
  const [procs, setProcs] = useState<AirportProcedures | null>(null);
  const [star, setStar] = useState('');
  const [iap, setIap] = useState('');
  const [loadingProcs, setLoadingProcs] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState<ExportResult | null>(null);

  useEffect(() => {
    airportProceduresApi.listAirports()
      .then(list => {
        setAirports(list);
        if (list.length > 0) setAirport(list[0]);
      })
      .catch(e => setError(e.message));
  }, []);

  useEffect(() => {
    if (!airport) { setProcs(null); return; }
    setLoadingProcs(true);
    setError('');
    airportProceduresApi.getProcedures(airport)
      .then(p => {
        setProcs(p);
        setStar(p.starTransitions[0] || '');
        setIap((p.iapOptions && p.iapOptions[0]) || '');
      })
      .catch(e => setError(e.message))
      .finally(() => setLoadingProcs(false));
  }, [airport]);

  const handleCreate = async () => {
    if (!studyId || !airport || !star) return;
    setSubmitting(true);
    setError('');
    setResult(null);
    try {
      // Tên bản ghi lưu vào API (dữ liệu), giữ nguyên định dạng cũ.
      const name = `${airport} - 1 tàu bay - STAR ${star}${iap ? ' - ' + iap : ''}`;
      const created = await scenarioApi.createScenario({
        studyId,
        name,
        type: 'baseline',
        status: 'draft',
        airport,
        procedureConfig: {
          sidStarMode: 'manual',
          selectedStars: [star],
          ...(iap ? { selectedIaps: [iap] } : {}),
        },
        trafficDemand: {
          source: 'procedure_capacity',
          capacityConfig: {
            sidMix: {},
            starMix: { [star]: 1 },
            hours: 1,
            seed: 20260727,
            asasOn: false,
            minArrArrGapSec: 180,
            depAfterArrGapSec: 30,
            minRunwayGapSec: 60,
            // The hourly scheduler otherwise places a lone arrival near
            // minute 30 (it's built to spread N arrivals across the hour),
            // so the aircraft wouldn't even spawn until ~15-20 simulated
            // minutes after IC -- shift the whole (single-flight) schedule
            // so it starts at t=0 instead.
            alignFirstSpawnToZero: true,
          },
        },
      });
      await scenarioApi.freezeScenario(created.id);
      // export-scn already WRITES the real .scn file into FTS Server/
      // scenario/ server-side -- no need to also push a browser download,
      // the file is already there to run (Scenario Launcher, or the
      // printed "IC ..." command) exactly like any other exported scenario.
      const exported = await scenarioScnApi.exportScenarioScn(created.id);
      setResult({ icCommand: exported.icCommand, scenarioPath: exported.scenarioPath });
      onCreated(created);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setSubmitting(false);
    }
  };

  const savedParts = result ? t('scenarios.simple.saved').split(/(\{path\}|\{cmd\})/) : [];

  return (
    <div className="u-stack">
      <p className="u-muted">{t('scenarios.simple.intro')}</p>

      {error && <Alert tone="danger">{error}</Alert>}

      {result && (
        <Alert tone="success">
          {savedParts.map((part, i) => {
            if (part === '{path}') return <code key={i} className="scenarios-code">{result.scenarioPath}</code>;
            if (part === '{cmd}') return <code key={i} className="scenarios-code">{result.icCommand}</code>;
            return <React.Fragment key={i}>{part}</React.Fragment>;
          })}
        </Alert>
      )}

      <FormField label={t('scenarios.simple.airport')}>
        <Select value={airport} onChange={e => setAirport(e.target.value)}>
          {airports.map(a => <option key={a} value={a}>{a}</option>)}
        </Select>
      </FormField>

      {loadingProcs && <LoadingState text={t('scenarios.simple.loading')} />}

      {procs && (
        <>
          <div className="u-sm u-muted">
            {fill(t('scenarios.simple.runways'), { icao: procs.icao, arr: procs.arrRunway, dep: procs.depRunway })}
          </div>

          <FormField label={t('scenarios.simple.star')}>
            <Select value={star} onChange={e => setStar(e.target.value)}>
              {procs.starTransitions.map(s => <option key={s} value={s}>{s}</option>)}
            </Select>
          </FormField>

          {procs.iapOptions && procs.iapOptions.length > 0 && (
            <FormField label={t('scenarios.simple.iap')}>
              <Select value={iap} onChange={e => setIap(e.target.value)}>
                {procs.iapOptions.map(o => <option key={o} value={o}>{o}</option>)}
              </Select>
            </FormField>
          )}
        </>
      )}

      <div>
        <Button
          variant="primary"
          loading={submitting}
          onClick={handleCreate}
          disabled={submitting || !studyId || !airport || !star}
        >
          {submitting ? t('scenarios.simple.creating') : t('scenarios.simple.create')}
        </Button>
      </div>
    </div>
  );
};

export default SimpleScenarioBuilder;
