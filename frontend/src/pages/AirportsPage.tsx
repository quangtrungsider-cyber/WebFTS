import React, { useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { airportProceduresApi } from '../services/airportProceduresApi';
import { aerodromeLayoutApi, AerodromeLayoutAirport } from '../services/aerodromeLayoutApi';
import { proceduresIndexApi, ProceduresIndex, ProcedureType } from '../services/proceduresIndexApi';
import { AirportProcedures, AirportWaypoint } from '../types/models';
import { useI18n } from '../i18n';
import ScenarioDataTabs from '../components/ScenarioDataTabs';
import OfflineMapView, { MapMarker, GeoJsonOverlay } from '../components/OfflineMapView';
import {
  PageHeader, Panel, DataTable, DefinitionList, StatusBadge, Button, Alert, LoadingState, EmptyState,
} from '../components/ui';
import '../styles/pages/scenario-data.css';

const PROC_TYPES: ProcedureType[] = ['SID', 'STAR', 'IAP', 'HOLDING'];

const AirportsPage = () => {
  const { t } = useI18n();
  const navigate = useNavigate();

  // Dữ liệu tổng quan: tải một lần, gộp từ 3 nguồn độc lập.
  const [simIcaos, setSimIcaos] = useState<string[]>([]);
  const [procIndex, setProcIndex] = useState<ProceduresIndex>({});
  const [layoutAirports, setLayoutAirports] = useState<AerodromeLayoutAirport[]>([]);
  const [runwayIndex, setRunwayIndex] = useState<Record<string, { runways: Record<string, string> }>>({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [selected, setSelected] = useState('');

  // Chi tiết cho sân bay có cấu trúc SID/STAR (nguồn của bộ trộn SID/STAR trong kịch bản).
  const [procs, setProcs] = useState<AirportProcedures | null>(null);
  const [waypoints, setWaypoints] = useState<AirportWaypoint[]>([]);

  // Chi tiết cho các sân bay còn lại (chỉ layout mặt đất — hình học phương thức
  // bay thuộc trang Tuyến bay SID/STAR, xem liên kết "Xem chi tiết" bên dưới).
  const [layoutOverlays, setLayoutOverlays] = useState<GeoJsonOverlay[]>([]);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailError, setDetailError] = useState('');

  useEffect(() => {
    Promise.all([
      airportProceduresApi.listAirports().catch(() => [] as string[]),
      proceduresIndexApi.getIndex().catch(() => ({} as ProceduresIndex)),
      aerodromeLayoutApi.listAirports().catch(() => [] as AerodromeLayoutAirport[]),
      proceduresIndexApi.getRunwayIndex().catch(() => ({} as Record<string, { runways: Record<string, string> }>)),
    ])
      .then(([sim, index, layout, runways]) => {
        setSimIcaos(sim);
        setProcIndex(index);
        setLayoutAirports(layout);
        setRunwayIndex(runways);
        const all = Array.from(new Set([...sim, ...Object.keys(index), ...layout.map(a => a.icao)])).sort();
        if (all.length > 0) setSelected(all[0]);
      })
      .catch(e => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  const allIcaos = useMemo(
    () => Array.from(new Set([...simIcaos, ...Object.keys(procIndex), ...layoutAirports.map(a => a.icao)])).sort(),
    [simIcaos, procIndex, layoutAirports]
  );

  const isSim = (icao: string) => simIcaos.includes(icao);
  const layoutMetaFor = (icao: string) => layoutAirports.find(a => a.icao === icao);
  const layoutMeta = layoutMetaFor(selected);

  useEffect(() => {
    if (!selected) return;
    setProcs(null); setWaypoints([]); setLayoutOverlays([]); setDetailError('');

    if (isSim(selected)) {
      airportProceduresApi.getProcedures(selected).then(setProcs).catch(e => setDetailError(e.message));
      airportProceduresApi.getWaypoints(selected).then(setWaypoints).catch(e => setDetailError(e.message));
      return;
    }

    setDetailLoading(true);
    const tasks: Promise<unknown>[] = [];

    if (layoutMetaFor(selected)) {
      tasks.push(
        aerodromeLayoutApi.getLayers(selected)
          .then(({ layers }) => {
            setLayoutOverlays(
              [
                { id: 'layout-pavements', data: layers.pavements, color: '#94a3b8', fillOpacity: 0.35, lineWidth: 1 },
                { id: 'layout-runways', data: layers.runways, color: '#334155', fillOpacity: 0.6, lineWidth: 4 },
                { id: 'layout-taxiways', data: layers.taxiway_centerlines, color: '#a855f7', lineWidth: 1.5 },
                { id: 'layout-gates', data: layers.gates, color: '#ec4899', circleRadius: 4 },
              ].filter(o => o.data && o.data.features && o.data.features.length > 0)
            );
          })
          .catch(e => setDetailError(e.message))
      );
    }

    Promise.all(tasks).finally(() => setDetailLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selected]);

  const simMarkers: MapMarker[] = waypoints.map(w => ({ id: w.name, lat: w.lat, lon: w.lon, label: w.name }));
  const procCounts = procIndex[selected] ? proceduresIndexApi.countsFor(procIndex, selected) : null;
  const runwayFallback = !layoutMeta ? runwayIndex[selected]?.runways : undefined;

  const openRoutes = () => navigate(`/scenarios/routes?icao=${selected}`);

  const mixRows = (names: string[], mix: Record<string, number>) => names.map(name => ({ name, rate: mix[name] ?? 0 }));
  const mixColumns = [
    { key: 'name', header: t('airports.col.transition'), render: (r: { name: string; rate: number }) => <span className="u-semibold">{r.name}</span> },
    { key: 'rate', header: t('airports.col.ratePerHour'), render: (r: { name: string; rate: number }) => <span className="u-num">{r.rate}</span>, align: 'right' as const },
  ];

  return (
    <div className="fts-page">
      <ScenarioDataTabs />
      <PageHeader title={t('nav.scenariosAirports')} description={t('airports.description')} />

      {error && <Alert tone="danger">{error}</Alert>}
      {loading ? (
        <LoadingState />
      ) : allIcaos.length === 0 ? (
        <Panel><EmptyState title={t('airports.empty')} /></Panel>
      ) : (
        <div className="ui-split ui-split--narrow">
          <Panel title={t('airports.listTitle')} flush>
            <div className="ui-list">
              {allIcaos.map(icao => (
                <button
                  key={icao}
                  type="button"
                  className={`ui-list__item ${selected === icao ? 'is-selected' : ''}`.trim()}
                  onClick={() => setSelected(icao)}
                >
                  <div className="ui-list__title">
                    <span className="u-mono">{icao}</span>
                    <span className="sd-list-badges">
                      {isSim(icao) && <StatusBadge tone="success" label={t('airports.simBadge')} />}
                      {procIndex[icao] && <i className="fa-solid fa-route u-faint" title={t('airports.hasProcedures')} aria-hidden="true" />}
                      {layoutMetaFor(icao) && <i className="fa-solid fa-draw-polygon u-faint" title={t('airports.hasLayout')} aria-hidden="true" />}
                    </span>
                  </div>
                </button>
              ))}
            </div>
          </Panel>

          {isSim(selected) && procs ? (
            <div className="u-grid-2">
              <div className="u-stack">
                <Panel title={<span className="u-mono">{procs.icao}</span>} subtitle={t('airports.simSubtitle')}>
                  <DefinitionList
                    items={[
                      { label: t('airports.depRunway'), value: `RWY ${procs.depRunway}`, mono: true },
                      { label: t('airports.arrRunway'), value: `RWY ${procs.arrRunway}`, mono: true },
                    ]}
                  />
                </Panel>
                <Panel title={`${t('airports.sidTransitions')} (${procs.sidTransitions.length})`} flush>
                  <DataTable compact rows={mixRows(procs.sidTransitions, procs.defaultSidMix)} rowKey={r => r.name} columns={mixColumns} emptyText={t('common.noData')} />
                </Panel>
                <Panel title={`${t('airports.starTransitions')} (${procs.starTransitions.length})`} flush>
                  <DataTable compact rows={mixRows(procs.starTransitions, procs.defaultStarMix)} rowKey={r => r.name} columns={mixColumns} emptyText={t('common.noData')} />
                </Panel>
              </div>

              <Panel title={`${t('airports.waypointsTitle')} (${waypoints.length})`} flush>
                <OfflineMapView key={`sim-${selected}`} markers={simMarkers} height="620px" />
              </Panel>
            </div>
          ) : (
            <div className="u-grid-2">
              <div className="u-stack">
                <Panel title={<span className="u-mono">{selected}</span>} subtitle={t('airports.referenceOnly')}>
                  {detailError && <Alert tone="danger" className="u-mb-4">{detailError}</Alert>}
                  <div className="u-stack">
                    <div>
                      <div className="u-semibold u-mb-2">{t('airports.proceduresTitle')}</div>
                      {procCounts ? (
                        <div className="u-stack">
                          <DefinitionList
                            columns={4}
                            items={PROC_TYPES.map(pt => ({
                              label: (
                                <span className="u-flex u-gap-1">
                                  <span className="sd-dot" style={{ backgroundColor: proceduresIndexApi.procedureColor(pt) }} aria-hidden="true" />
                                  {t(`airports.procType.${pt}`)}
                                </span>
                              ),
                              value: <span className="u-num">{procCounts[pt]}</span>,
                            }))}
                          />
                          <div>
                            <Button icon="fa-arrow-right" onClick={openRoutes}>{t('airports.viewProcedures')}</Button>
                          </div>
                        </div>
                      ) : (
                        <div className="u-muted">{t('airports.noProcedures')}</div>
                      )}
                    </div>

                    <div>
                      <div className="u-semibold u-mb-2">{t('airports.layoutTitle')}</div>
                      {layoutMeta ? (
                        <DefinitionList
                          columns={3}
                          items={[
                            { label: t('airports.layoutRunways'), value: <span className="u-num">{layoutMeta.features.runways}</span> },
                            { label: t('airports.layoutAprons'), value: <span className="u-num">{layoutMeta.features.aprons}</span> },
                            { label: t('airports.layoutTaxiways'), value: <span className="u-num">{layoutMeta.features.taxiways}</span> },
                          ]}
                        />
                      ) : runwayFallback ? (
                        <DefinitionList
                          columns={1}
                          items={[{ label: t('airports.runwayNames'), value: <span className="u-mono">{Object.keys(runwayFallback).join(', ')}</span> }]}
                        />
                      ) : (
                        <div className="u-muted">{t('airports.noLayout')}</div>
                      )}
                      {!layoutMeta && runwayFallback && <div className="u-sm u-muted u-mt-2">{t('airports.runwayNamesOnly')}</div>}
                    </div>
                  </div>
                </Panel>
              </div>

              <Panel
                title={t('airports.layoutMapTitle')}
                flush
                actions={layoutOverlays.length > 0 ? <span className="u-sm u-muted">{t('airports.layoutLegend')}</span> : undefined}
              >
                {detailLoading ? (
                  <LoadingState />
                ) : layoutOverlays.length > 0 ? (
                  <OfflineMapView key={`layout-${selected}`} overlays={layoutOverlays} height="620px" />
                ) : (
                  <EmptyState
                    title={t('airports.noLayoutMap')}
                    description={procCounts ? t('airports.noLayoutMapHint') : undefined}
                    action={procCounts ? <Button variant="link" onClick={openRoutes}>{t('nav.scenariosRoutes')}</Button> : undefined}
                  />
                )}
              </Panel>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default AirportsPage;
