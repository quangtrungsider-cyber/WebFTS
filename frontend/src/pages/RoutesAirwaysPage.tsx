import React, { useEffect, useMemo, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { airportProceduresApi } from '../services/airportProceduresApi';
import { proceduresIndexApi, ProceduresIndex, ProcedureType } from '../services/proceduresIndexApi';
import { AirportRoutes, RouteWaypoint } from '../types/models';
import { useI18n } from '../i18n';
import ScenarioDataTabs from '../components/ScenarioDataTabs';
import OfflineMapView, { MapLine, MapMarker, GeoJsonOverlay } from '../components/OfflineMapView';
import {
  PageHeader, Toolbar, Panel, Tabs, DataTable, Select, Alert, LoadingState, EmptyState,
} from '../components/ui';
import '../styles/pages/scenario-data.css';

type SimKind = 'sid' | 'star' | 'iap' | 'holding';
const PROC_TYPES: ProcedureType[] = ['SID', 'STAR', 'IAP', 'HOLDING'];
const SIM_KIND_TO_PROC_TYPE: Record<SimKind, ProcedureType> = { sid: 'SID', star: 'STAR', iap: 'IAP', holding: 'HOLDING' };
/** Màu đường SID/STAR có cấu trúc trên bản đồ (dữ liệu hiển thị). */
const SIM_LINE_COLOR: Record<'sid' | 'star', string> = { sid: '#16a34a', star: '#dc2626' };

const RoutesAirwaysPage = () => {
  const { t } = useI18n();
  // Cho phép trang Sân bay liên kết thẳng tới danh sách phương thức của một sân bay
  // (ví dụ /scenarios/routes?icao=VVBM) thay vì mở sân bay đầu tiên theo bảng chữ cái.
  const [searchParams] = useSearchParams();
  const requestedIcao = searchParams.get('icao');

  const [simIcaos, setSimIcaos] = useState<string[]>([]);
  const [procIndex, setProcIndex] = useState<ProceduresIndex>({});
  const [selected, setSelected] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  // Chi tiết sân bay có cấu trúc (chuỗi waypoint SID/STAR theo thứ tự)
  const [routes, setRoutes] = useState<AirportRoutes | null>(null);
  const [simKind, setSimKind] = useState<SimKind>('sid');
  const [simTransition, setSimTransition] = useState('');

  // Chi tiết dạng hình học thô (nominal track) cho các sân bay còn lại
  const [procType, setProcType] = useState<ProcedureType>('SID');
  const [rawTransition, setRawTransition] = useState('');
  const [rawTrack, setRawTrack] = useState<GeoJSON.FeatureCollection | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);

  useEffect(() => {
    Promise.all([
      airportProceduresApi.listAirports().catch(() => [] as string[]),
      proceduresIndexApi.getIndex().catch(() => ({} as ProceduresIndex)),
    ])
      .then(([sim, index]) => {
        setSimIcaos(sim);
        setProcIndex(index);
        const all = Array.from(new Set([...sim, ...Object.keys(index)])).sort();
        if (requestedIcao && all.includes(requestedIcao)) setSelected(requestedIcao);
        else if (all.length > 0) setSelected(all[0]);
      })
      .catch(e => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  const icaos = useMemo(
    () => Array.from(new Set([...simIcaos, ...Object.keys(procIndex)])).sort(),
    [simIcaos, procIndex]
  );

  const isSim = (icao: string) => simIcaos.includes(icao);

  useEffect(() => {
    if (!selected) return;
    setRoutes(null); setRawTrack(null); setError('');

    if (isSim(selected)) {
      airportProceduresApi.getRoutes(selected)
        .then(data => {
          setRoutes(data);
          setSimKind('sid');
          setSimTransition(Object.keys(data.sidRoutes)[0] ?? '');
        })
        .catch(e => setError(e.message));
      return;
    }

    const availableTypes = PROC_TYPES.filter(pt => (procIndex[selected]?.[pt] ? Object.keys(procIndex[selected]![pt]!).length > 0 : false));
    const firstType = availableTypes[0] ?? 'SID';
    setProcType(firstType);
    const firstName = proceduresIndexApi.transitionNamesFor(procIndex, selected, firstType)[0] ?? '';
    setRawTransition(firstName);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selected]);

  // Dữ liệu SID/STAR có cấu trúc không có IAP/Holding — hai loại này chỉ tồn tại
  // dạng hình học thô trong procIndex, nên ngay cả sân bay "SIM" vẫn phải lấy
  // IAP/Holding từ chỉ mục thô khi tab tương ứng đang mở.
  const activeRawType: ProcedureType | null = isSim(selected)
    ? (simKind === 'iap' || simKind === 'holding' ? SIM_KIND_TO_PROC_TYPE[simKind] : null)
    : procType;

  useEffect(() => {
    if (!selected || !activeRawType || !rawTransition) { setRawTrack(null); return; }
    setDetailLoading(true);
    proceduresIndexApi.getTransitionTrack(procIndex, selected, activeRawType, rawTransition)
      .then(setRawTrack)
      .catch(e => setError(e.message))
      .finally(() => setDetailLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selected, activeRawType, rawTransition]);

  // IAP/Holding nào thực sự có dữ liệu track thô cho sân bay SIM này.
  const simExtraKinds = useMemo(
    () => (['iap', 'holding'] as SimKind[]).filter(
      k => proceduresIndexApi.transitionNamesFor(procIndex, selected, SIM_KIND_TO_PROC_TYPE[k]).length > 0
    ),
    [procIndex, selected]
  );

  const simTransitionNames = useMemo(() => {
    if (!routes) return [];
    return Object.keys(simKind === 'sid' ? routes.sidRoutes : routes.starRoutes);
  }, [routes, simKind]);

  const simRoute = useMemo(() => {
    if (!routes || !simTransition) return [];
    return (simKind === 'sid' ? routes.sidRoutes : routes.starRoutes)[simTransition] ?? [];
  }, [routes, simKind, simTransition]);

  const simMarkers: MapMarker[] = simRoute.map((wp, i) => ({
    id: `${wp.name}-${i}`, lat: wp.lat, lon: wp.lon,
    label: `${wp.name}${wp.altFt ? ` · ${wp.altFt}ft` : ''}${wp.spdKt ? ` · ${wp.spdKt}kt` : ''}`,
  }));
  const simLines: MapLine[] = simRoute.length > 1
    ? [{ id: 'route', points: simRoute.map(wp => [wp.lon, wp.lat] as [number, number]), color: simKind === 'sid' ? SIM_LINE_COLOR.sid : SIM_LINE_COLOR.star }]
    : [];

  const switchSimKind = (k: SimKind) => {
    setSimKind(k);
    if (k === 'iap' || k === 'holding') {
      const names = proceduresIndexApi.transitionNamesFor(procIndex, selected, SIM_KIND_TO_PROC_TYPE[k]);
      setRawTransition(names[0] ?? '');
      return;
    }
    if (!routes) return;
    const names = Object.keys(k === 'sid' ? routes.sidRoutes : routes.starRoutes);
    setSimTransition(names[0] ?? '');
  };

  const isSimRawKind = simKind === 'iap' || simKind === 'holding';
  const simPanelTransitionNames = isSimRawKind
    ? proceduresIndexApi.transitionNamesFor(procIndex, selected, SIM_KIND_TO_PROC_TYPE[simKind])
    : simTransitionNames;

  const rawTypesAvailable = useMemo(
    () => PROC_TYPES.filter(pt => proceduresIndexApi.transitionNamesFor(procIndex, selected, pt).length > 0),
    [procIndex, selected]
  );
  const rawTransitionNames = useMemo(
    () => proceduresIndexApi.transitionNamesFor(procIndex, selected, procType),
    [procIndex, selected, procType]
  );
  const switchProcType = (pt: ProcedureType) => {
    setProcType(pt);
    setRawTransition(proceduresIndexApi.transitionNamesFor(procIndex, selected, pt)[0] ?? '');
  };
  const rawOverlays: GeoJsonOverlay[] = rawTrack && activeRawType
    ? [{ id: `raw-${activeRawType}`, data: rawTrack, color: proceduresIndexApi.procedureColor(activeRawType), lineWidth: 2.5, circleRadius: 4 }]
    : [];

  const procTypeLabel = (pt: ProcedureType) => t(`routes.procType.${pt}`);

  /** Danh sách tên phương thức/chuyển tiếp (cột trái). */
  const transitionList = (names: string[], current: string, onPick: (name: string) => void) => (
    names.length === 0 ? (
      <EmptyState compact title={t('routes.noTransitions')} />
    ) : (
      <div className="ui-list">
        {names.map(name => (
          <button
            key={name}
            type="button"
            className={`ui-list__item ${current === name ? 'is-selected' : ''}`.trim()}
            onClick={() => onPick(name)}
          >
            <div className="ui-list__title"><span className="u-mono">{name}</span></div>
          </button>
        ))}
      </div>
    )
  );

  /** Panel tiêu đề + bản đồ cho track thô (KMZ AIP). */
  const rawTrackPanels = (pt: ProcedureType, mapKey: string) => (
    <div className="u-stack">
      <Panel
        title={
          <span className="u-flex">
            <span className="sd-dot" style={{ backgroundColor: proceduresIndexApi.procedureColor(pt) }} aria-hidden="true" />
            {procTypeLabel(pt)}
            {rawTransition && <> — <span className="u-mono">{rawTransition}</span></>}
          </span>
        }
        subtitle={rawTrack ? `${rawTrack.features.length} ${t('routes.rawSegments')}` : undefined}
      >
        <div className="sd-source-note">{t('routes.rawDataNote')}</div>
      </Panel>
      <Panel flush>
        {detailLoading ? (
          <LoadingState />
        ) : (
          <OfflineMapView key={mapKey} overlays={rawOverlays} height="480px" />
        )}
      </Panel>
    </div>
  );

  return (
    <div className="fts-page">
      <ScenarioDataTabs />
      <PageHeader title={t('nav.scenariosRoutes')} description={t('routes.description')} />

      <Toolbar>
        <Toolbar.Group label={t('routes.airport')}>
          <Select value={selected} onChange={e => setSelected(e.target.value)} size="sm">
            {icaos.map(icao => <option key={icao} value={icao}>{icao}{isSim(icao) ? ` (${t('routes.simSuffix')})` : ''}</option>)}
          </Select>
        </Toolbar.Group>
      </Toolbar>

      {error && <Alert tone="danger">{error}</Alert>}
      {loading ? (
        <LoadingState />
      ) : isSim(selected) && routes ? (
        <div className="ui-split">
          <Panel flush>
            <Tabs
              value={simKind}
              onChange={id => switchSimKind(id as SimKind)}
              items={(['sid', 'star', ...simExtraKinds] as SimKind[]).map(k => ({ id: k, label: procTypeLabel(SIM_KIND_TO_PROC_TYPE[k]) }))}
            />
            {transitionList(
              simPanelTransitionNames,
              isSimRawKind ? rawTransition : simTransition,
              name => (isSimRawKind ? setRawTransition(name) : setSimTransition(name)),
            )}
          </Panel>

          {isSimRawKind ? (
            rawTrackPanels(SIM_KIND_TO_PROC_TYPE[simKind], `sim-raw-${selected}-${simKind}-${rawTransition}`)
          ) : (
            <div className="u-stack">
              <Panel
                title={
                  <span className="u-flex">
                    <span className="sd-dot" style={{ backgroundColor: simKind === 'sid' ? SIM_LINE_COLOR.sid : SIM_LINE_COLOR.star }} aria-hidden="true" />
                    {procTypeLabel(SIM_KIND_TO_PROC_TYPE[simKind])}
                    {simTransition && <> — <span className="u-mono">{simTransition}</span></>}
                  </span>
                }
                flush
              >
                <DataTable<RouteWaypoint>
                  rows={simRoute}
                  rowKey={(_wp, i) => i}
                  emptyText={t('common.noData')}
                  columns={[
                    { key: 'idx', header: '#', render: (_wp, i) => <span className="u-muted">{i + 1}</span>, align: 'right', width: 48 },
                    { key: 'name', header: t('routes.col.waypoint'), render: wp => <span className="u-semibold">{wp.name}</span> },
                    { key: 'coords', header: t('routes.col.latLon'), render: wp => <span className="u-mono u-muted">{wp.lat.toFixed(4)}, {wp.lon.toFixed(4)}</span> },
                    { key: 'alt', header: t('routes.col.altitude'), render: wp => (wp.altFt ? `${wp.altFt.toLocaleString()} ft` : '—'), align: 'right' },
                    { key: 'spd', header: t('routes.col.speed'), render: wp => (wp.spdKt ? `${wp.spdKt} kt` : '—'), align: 'right' },
                  ]}
                />
              </Panel>
              <Panel flush>
                <OfflineMapView key={`sim-${selected}`} markers={simMarkers} lines={simLines} height="420px" />
              </Panel>
            </div>
          )}
        </div>
      ) : (
        <div className="ui-split">
          <Panel flush>
            <Tabs
              value={procType}
              onChange={id => switchProcType(id as ProcedureType)}
              items={rawTypesAvailable.map(pt => ({ id: pt, label: pt }))}
            />
            <div className="u-scroll sd-list-scroll">
              {transitionList(rawTransitionNames, rawTransition, setRawTransition)}
            </div>
          </Panel>

          {rawTrackPanels(procType, `raw-${selected}-${procType}-${rawTransition}`)}
        </div>
      )}
    </div>
  );
};

export default RoutesAirwaysPage;
