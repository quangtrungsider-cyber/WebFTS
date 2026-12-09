import React, { useEffect, useState } from 'react';
import { badaApi, BadaAircraft, BadaStatus } from '../services/badaApi';
import { useI18n } from '../i18n';
import ScenarioDataTabs from '../components/ScenarioDataTabs';
import BadaAircraftDetailModal from '../components/BadaAircraftDetailModal';
import {
  PageHeader, Toolbar, Panel, DataTable, StatusBadge, Stat, StatRow, Input, Checkbox, Alert, LoadingState,
} from '../components/ui';
import '../styles/pages/scenario-data.css';

const BadaPage = () => {
  const { t } = useI18n();
  const [status, setStatus] = useState<BadaStatus | null>(null);
  const [aircraft, setAircraft] = useState<BadaAircraft[]>([]);
  const [query, setQuery] = useState('');
  const [fleetOnly, setFleetOnly] = useState(true);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [selectedCode, setSelectedCode] = useState<string | null>(null);

  useEffect(() => {
    badaApi.getStatus().then(setStatus).catch(e => setError(e.message));
  }, []);

  useEffect(() => {
    setLoading(true);
    const timeout = setTimeout(() => {
      badaApi.listAircraft({ q: query || undefined, fleetOnly })
        .then(setAircraft)
        .catch(e => setError(e.message))
        .finally(() => setLoading(false));
    }, 200);
    return () => clearTimeout(timeout);
  }, [query, fleetOnly]);

  const cmp = status?.comparison;

  type CmpRow = { key: string; check: string; result: string; verdict: React.ReactNode };
  const cmpRows: CmpRow[] = cmp ? [
    {
      key: 'base',
      check: t('bada.cmp.base'),
      result: `BADA ${cmp.installedRelease} (${cmp.installedReleaseDate}) — ${cmp.suppliedBaseIdentical ? t('bada.cmp.baseIdentical') : t('bada.cmp.baseDiffers')}`,
      verdict: cmp.suppliedBaseIdentical
        ? <StatusBadge tone="success" label={t('bada.cmp.noChange')} />
        : <StatusBadge tone="warning" label={t('bada.cmp.review')} />,
    },
    {
      key: 'synonym',
      check: `${t('bada.cmp.synonym')} (${cmp.suppliedSynonymUpdatesAvailableThrough})`,
      result: `${cmp.newAircraftTypeCodesInLatestUpdate} ${t('bada.cmp.newCodes')}, ${cmp.removedAircraftTypeCodesInLatestUpdate} ${t('bada.cmp.removedCodes')} — ${cmp.newCodesAreFleetRelevant ? t('bada.cmp.fleetRelevant') : t('bada.cmp.notFleetRelevant')}`,
      verdict: cmp.newCodesAreFleetRelevant
        ? <StatusBadge tone="warning" label={t('bada.cmp.review')} />
        : <StatusBadge tone="success" label={t('bada.cmp.noImpact')} />,
    },
    {
      key: 'offisa',
      check: t('bada.cmp.offIsa'),
      result: `${cmp.offIsaDataAvailable ? t('bada.cmp.offIsaAvailable') : t('bada.cmp.offIsaMissing')}, ${cmp.offIsaWiredIntoEngine ? t('bada.cmp.offIsaWired') : t('bada.cmp.offIsaNotWired')}`,
      verdict: cmp.offIsaWiredIntoEngine
        ? <StatusBadge tone="success" label={t('bada.cmp.integrated')} />
        : <StatusBadge label={t('bada.cmp.notIntegrated')} />,
    },
    {
      key: 'familyH',
      check: t('bada.cmp.familyH'),
      result: cmp.badaFamilyHSampleIsDummyOnly ? t('bada.cmp.familyHDummy') : t('bada.cmp.familyHReal'),
      verdict: <StatusBadge label={t('bada.cmp.outOfScope')} />,
    },
  ] : [];

  return (
    <div className="fts-page">
      <ScenarioDataTabs />
      <PageHeader title={t('nav.scenariosBada')} description={t('bada.description')} />

      {error && <Alert tone="danger">{error}</Alert>}

      {status && (
        <Panel title={t('bada.statusTitle')}>
          <StatRow>
            <Stat label={t('bada.stat.version')} value={status.release.version} hint={`${t('bada.stat.released')}: ${status.release.releaseDate}`} />
            <Stat label={t('bada.stat.coeffFiles')} value={status.coeffFileCount} hint={t('bada.stat.coeffFilesHint')} />
            <Stat label={t('bada.stat.synonyms')} value={status.synonymCount} hint={t('bada.stat.synonymsHint')} />
            <Stat label={t('bada.stat.fleetCodes')} value={status.fleetMixCodes.length} hint={t('bada.stat.fleetCodesHint')} />
          </StatRow>
        </Panel>
      )}

      {cmp && (
        <Panel title={t('bada.cmp.title')} subtitle={`${t('bada.cmp.source')}: vietnam_ats_routes_pack/BADA`} flush>
          <DataTable
            rows={cmpRows}
            rowKey={r => r.key}
            columns={[
              { key: 'check', header: t('bada.cmp.col.check'), render: r => <span className="u-semibold">{r.check}</span>, wrap: true, width: '26%' },
              { key: 'result', header: t('bada.cmp.col.result'), render: r => r.result, wrap: true },
              { key: 'verdict', header: t('bada.cmp.col.verdict'), render: r => r.verdict },
            ]}
          />
        </Panel>
      )}

      <Toolbar>
        <Input value={query} onChange={e => setQuery(e.target.value)} placeholder={t('bada.searchPlaceholder')} size="sm" className="sd-toolbar-search" />
        <Checkbox label={t('bada.fleetOnly')} checked={fleetOnly} onChange={e => setFleetOnly(e.target.checked)} />
        <Toolbar.Spacer />
        <span className="u-sm u-muted">{t('bada.rowHint')}</span>
      </Toolbar>

      <Panel flush>
        {loading ? (
          <LoadingState />
        ) : (
          <DataTable
            rows={aircraft}
            rowKey={a => a.code}
            onRowClick={a => setSelectedCode(a.code)}
            emptyText={t('bada.empty')}
            columns={[
              {
                key: 'code', header: t('bada.col.code'),
                render: a => (
                  <span className="u-flex">
                    <span className="u-mono u-semibold">{a.code}</span>
                    {a.usedInFleetMix && <StatusBadge tone="success" label={t('bada.fleet')} />}
                  </span>
                ),
              },
              { key: 'model', header: t('bada.col.model'), render: a => a.manufacturerModel, wrap: true },
              {
                key: 'coeff', header: t('bada.col.badaModel'),
                render: a => (
                  <span className="u-mono u-muted">
                    {a.coeffFile}{a.isEquivalent && <span className="u-sm u-warning"> ({t('bada.equivalent')})</span>}
                  </span>
                ),
              },
              { key: 'engines', header: t('bada.col.engines'), render: a => (a.performance ? `${a.performance.numEngines}× ${a.performance.engineType}` : '—') },
              { key: 'wtc', header: t('bada.col.wtc'), render: a => a.performance?.weightCategoryLabel ?? '—' },
              { key: 'mtow', header: t('bada.col.mtow'), render: a => <span className="u-mono">{a.performance?.mtowT ?? '—'}</span>, align: 'right' },
              { key: 'vmo', header: 'VMO / MMO', render: a => <span className="u-mono">{a.performance ? `${a.performance.vmoKt} kt / M${a.performance.mmo}` : '—'}</span>, align: 'right' },
              { key: 'ceiling', header: t('bada.col.ceiling'), render: a => <span className="u-mono">{a.performance ? `${a.performance.maxAltFt.toLocaleString()} ft` : '—'}</span>, align: 'right' },
              { key: 'span', header: t('bada.col.span'), render: a => <span className="u-mono">{a.performance ? `${a.performance.wingspanM} × ${a.performance.lengthM}` : '—'}</span>, align: 'right' },
            ]}
          />
        )}
      </Panel>

      {selectedCode && <BadaAircraftDetailModal code={selectedCode} onClose={() => setSelectedCode(null)} />}
    </div>
  );
};

export default BadaPage;
