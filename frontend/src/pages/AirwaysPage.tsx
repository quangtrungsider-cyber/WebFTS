import React, { useEffect, useMemo, useState } from 'react';
import { airwaysApi } from '../services/airwaysApi';
import { AirwaySummary, StructuredAirway, AirwayLegacyParam, AirwaySegment } from '../types/models';
import { useI18n } from '../i18n';
import ScenarioDataTabs from '../components/ScenarioDataTabs';
import OfflineMapView, { GeoJsonOverlay, MapLine, MapMarker } from '../components/OfflineMapView';
import {
  PageHeader, Toolbar, Panel, DataTable, DefinitionList, StatusBadge, Input, Alert, LoadingState, EmptyState,
} from '../components/ui';
import '../styles/pages/scenario-data.css';

/** Màu đường bay trên bản đồ (dữ liệu hiển thị): dự thảo / chính thức. */
const DRAFT_COLOR = '#f59e0b';
const OFFICIAL_COLOR = '#0ea5e9';

const fmtVertical = (v: { value: number; unit: string } | null) => (v ? `${v.unit}${v.value}` : '—');
const fmtLateral = (v: { valueNm: number; valueKm: number } | null | undefined) => (v ? `${v.valueNm} NM (${v.valueKm} km)` : null);

const AirwaysPage = () => {
  const { t } = useI18n();
  const [summaries, setSummaries] = useState<AirwaySummary[]>([]);
  const [selected, setSelected] = useState('');
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [detail, setDetail] = useState<{
    structured: StructuredAirway | null;
    legacyParams: AirwayLegacyParam[];
    features: GeoJSON.Feature[];
    source: string | null;
    status: string | null;
  } | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);

  useEffect(() => {
    airwaysApi.listAirways()
      .then(list => {
        setSummaries(list);
        if (list.length > 0) setSelected(list[0].code);
      })
      .catch(e => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!selected) return;
    setDetailLoading(true);
    airwaysApi.getAirwayDetail(selected)
      .then(setDetail)
      .catch(e => setError(e.message))
      .finally(() => setDetailLoading(false));
  }, [selected]);

  const filtered = useMemo(
    () => summaries.filter(s => s.code.toLowerCase().includes(search.toLowerCase())),
    [summaries, search]
  );

  const draftCount = summaries.filter(s => s.isDraft).length;

  const activeSummary = summaries.find(s => s.code === selected);
  const color = activeSummary?.isDraft ? DRAFT_COLOR : OFFICIAL_COLOR;

  const structured = detail?.structured ?? null;

  const markers: MapMarker[] = structured
    ? structured.waypoints.map(w => ({ id: `${w.name}-${w.seq}`, lat: w.lat, lon: w.lon, label: w.name, color }))
    : [];
  const lines: MapLine[] = structured && structured.waypoints.length > 1
    ? [{ id: structured.code, points: structured.waypoints.map(w => [w.lon, w.lat] as [number, number]), color }]
    : [];
  const overlays: GeoJsonOverlay[] = !structured && detail
    ? [{ id: `raw-${selected}`, data: { type: 'FeatureCollection', features: detail.features } as GeoJSON.FeatureCollection, color, lineWidth: 2.5 }]
    : [];

  const fmtLevels = (v: 'odd' | 'even' | null) => (v === 'odd' ? t('airways.levelsOdd') : v === 'even' ? t('airways.levelsEven') : '—');
  const sourceLabel = (kind: StructuredAirway['sourceKind']) => t(`airways.sourceKind.${kind}`);

  return (
    <div className="fts-page">
      <ScenarioDataTabs />
      <PageHeader title={t('nav.scenariosAirways')} description={t('airways.description')} />

      <Toolbar>
        <Input value={search} onChange={e => setSearch(e.target.value)} placeholder={t('airways.searchPlaceholder')} size="sm" className="sd-toolbar-search" />
        <Toolbar.Spacer />
        {draftCount > 0 && (
          <div className="sd-legend">
            <span className="sd-legend__item"><span className="sd-dot" style={{ backgroundColor: OFFICIAL_COLOR }} aria-hidden="true" />{t('airways.legendOfficial')}</span>
            <span className="sd-legend__item"><span className="sd-dot" style={{ backgroundColor: DRAFT_COLOR }} aria-hidden="true" />{t('airways.legendDraft')}</span>
          </div>
        )}
      </Toolbar>

      {error && <Alert tone="danger">{error}</Alert>}
      {loading ? (
        <LoadingState />
      ) : (
        <div className="ui-split ui-split--narrow">
          <Panel title={t('airways.listTitle')} flush>
            {filtered.length === 0 ? (
              <EmptyState compact title={t('airways.notFound')} />
            ) : (
              <div className="ui-list">
                {filtered.map(s => (
                  <button
                    key={s.code}
                    type="button"
                    className={`ui-list__item ${selected === s.code ? 'is-selected' : ''}`.trim()}
                    onClick={() => setSelected(s.code)}
                  >
                    <div className="ui-list__title">
                      <span className="u-flex u-gap-1">
                        <span className="sd-dot" style={{ backgroundColor: s.isDraft ? DRAFT_COLOR : OFFICIAL_COLOR }} aria-hidden="true" />
                        <span className="u-mono">{s.code}</span>
                      </span>
                      <span className="sd-list-badges">
                        {s.isDraft && <StatusBadge tone="warning" label={t('airways.draft')} />}
                        {s.hasStructuredData && (
                          <i className="fa-solid fa-list-ol u-success" title={t('airways.structuredHint')} aria-hidden="true" />
                        )}
                      </span>
                    </div>
                  </button>
                ))}
              </div>
            )}
          </Panel>

          <div className="u-stack">
            <Panel
              title={<span className="u-mono">{selected}</span>}
              actions={
                <>
                  {activeSummary?.navigationSpec && <StatusBadge label={activeSummary.navigationSpec} />}
                  {activeSummary?.isDraft && <StatusBadge tone="warning" label={t('airways.draftFull')} />}
                  {structured && <StatusBadge tone="success" label={sourceLabel(structured.sourceKind)} />}
                </>
              }
            >
              <DefinitionList
                columns={3}
                items={[
                  { label: t('common.status'), value: detail?.status },
                  { label: t('airways.source'), value: detail?.source, span2: true },
                  ...(!structured ? [{
                    label: t('airways.rawDataLabel'),
                    value: `${t('airways.rawData')} — ${activeSummary?.segmentFeatureCount ?? 0} ${t('airways.rawSegments')}`,
                    span2: true,
                  }] : []),
                ]}
              />
            </Panel>

            {detailLoading ? (
              <LoadingState />
            ) : structured ? (
              <Panel title={t('airways.segmentsTitle')} flush>
                <DataTable<AirwaySegment>
                  rows={structured.segments}
                  rowKey={seg => seg.seq}
                  compact
                  maxHeight={420}
                  emptyText={t('common.noData')}
                  columns={[
                    { key: 'seq', header: '#', render: seg => seg.seq, align: 'right' },
                    { key: 'from', header: t('airways.col.from'), render: seg => <span className="u-semibold">{seg.fromWaypoint}</span> },
                    { key: 'to', header: t('airways.col.to'), render: seg => <span className="u-semibold">{seg.toWaypoint}</span> },
                    {
                      key: 'track', header: t('airways.col.track'), align: 'right',
                      render: seg => <>{seg.magneticTrackDeg ?? '—'}{seg.reverseMagneticTrackDeg != null && ` / ${seg.reverseMagneticTrackDeg}`}</>,
                    },
                    { key: 'dist', header: t('airways.col.distanceKm'), render: seg => seg.distanceKm ?? '—', align: 'right' },
                    { key: 'fl', header: t('airways.col.flLimits'), render: seg => `${fmtVertical(seg.upperLimit)} / ${fmtVertical(seg.lowerLimit)}` },
                    { key: 'msa', header: t('airways.col.msa'), render: seg => (seg.minSafeAltitudeM != null ? `${seg.minSafeAltitudeM} m` : '—'), align: 'right' },
                    { key: 'lateral', header: t('airways.col.lateral'), render: seg => fmtLateral(seg.lateralLimit) ?? (seg.widthKm != null ? `${seg.widthKm} km` : '—') },
                    { key: 'class', header: t('airways.col.class'), render: seg => seg.airspaceClass ?? '—' },
                    { key: 'rnp', header: 'RNP', render: seg => seg.navAccuracy ?? '—' },
                    { key: 'levels', header: t('airways.col.levels'), render: seg => fmtLevels(seg.cruisingLevels) },
                    { key: 'usage', header: t('airways.col.usage'), render: seg => <span className="u-muted">{seg.usageConditions ?? '—'}</span>, wrap: true, width: 260 },
                  ]}
                />
              </Panel>
            ) : (
              <Panel title={t('airways.legacyTitle')} flush>
                <DataTable<AirwayLegacyParam>
                  rows={detail?.legacyParams ?? []}
                  rowKey={p => p.featureId}
                  compact
                  maxHeight={420}
                  emptyText={t('common.noData')}
                  columns={[
                    { key: 'idx', header: '#', render: (_p, i) => i + 1, align: 'right' },
                    { key: 'fl', header: t('airways.col.flLimits'), render: p => `${fmtVertical(p.upperLimit)} / ${fmtVertical(p.lowerLimit)}` },
                    { key: 'msa', header: t('airways.col.msa'), render: p => (p.minSafeAltitudeM != null ? `${p.minSafeAltitudeM} m` : '—'), align: 'right' },
                    { key: 'width', header: t('airways.col.widthKm'), render: p => p.widthKm ?? '—', align: 'right' },
                    { key: 'rnp', header: 'RNP', render: p => p.rnp ?? '—' },
                    { key: 'track', header: t('airways.col.trackBoth'), render: p => `${p.magneticTrackDeg ?? '—'} / ${p.reverseMagneticTrackDeg ?? '—'}`, align: 'right' },
                    { key: 'len', header: t('airways.col.distanceKm'), render: p => p.lengthKm ?? '—', align: 'right' },
                    { key: 'type', header: t('airways.col.routeType'), render: p => p.routeType || '—' },
                    { key: 'class', header: t('airways.col.class'), render: p => p.airspaceClass || '—' },
                    { key: 'domIntl', header: t('airways.col.domIntl'), render: p => p.domIntl || '—' },
                  ]}
                />
              </Panel>
            )}

            <Panel flush>
              <OfflineMapView key={`airway-${selected}`} markers={markers} lines={lines} overlays={overlays} height="380px" />
            </Panel>
          </div>
        </div>
      )}
    </div>
  );
};

export default AirwaysPage;
