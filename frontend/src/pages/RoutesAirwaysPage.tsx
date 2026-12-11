import React, { useEffect, useMemo, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { airportProceduresApi } from '../services/airportProceduresApi';
import { proceduresIndexApi, ProceduresIndex, ProcedureType } from '../services/proceduresIndexApi';
import { ptbApi, PtbAirport, PtbKind, normalizeProcName } from '../services/ptbApi';
import { AirportRoutes, RouteWaypoint } from '../types/models';
import { useI18n } from '../i18n';
import ScenarioDataTabs from '../components/ScenarioDataTabs';
import OfflineMapView, { MapLine, MapMarker, GeoJsonOverlay } from '../components/OfflineMapView';
import {
  PageHeader, Toolbar, Panel, Tabs, DataTable, Select, Alert, LoadingState, EmptyState, StatusBadge,
} from '../components/ui';
import PtbProcedureDetail from './routes/PtbProcedureDetail';
import PtbHoldingDetail from './routes/PtbHoldingDetail';
import '../styles/pages/scenario-data.css';

type SimKind = 'sid' | 'star' | 'iap' | 'holding';
/** Nguồn dữ liệu của một sân bay: lớp PTB chuẩn từ eAIP (bảng mã hóa), dữ liệu engine kịch bản
 * (mã hóa tay, 8 sân bay), hình học KMZ thô. Ưu tiên theo thứ tự này khi chọn mặc định. */
type Source = 'aip' | 'sim' | 'raw';
const SOURCE_ORDER: Source[] = ['aip', 'sim', 'raw'];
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
  const [ptbIcaos, setPtbIcaos] = useState<string[]>([]);
  const [procIndex, setProcIndex] = useState<ProceduresIndex>({});
  const [selected, setSelected] = useState('');
  const [source, setSource] = useState<Source>('raw');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  // Chi tiết từ lớp PTB chuẩn (AIP): danh sách phương thức + vòng chờ của tập hiệu lực hôm nay
  const [ptbAirport, setPtbAirport] = useState<PtbAirport | null>(null);
  const [ptbKind, setPtbKind] = useState<ProcedureType>('SID');
  const [ptbName, setPtbName] = useState('');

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
      ptbApi.listAirports(),
      proceduresIndexApi.getIndex().catch(() => ({} as ProceduresIndex)),
    ])
      .then(([sim, ptb, index]) => {
        setSimIcaos(sim);
        setPtbIcaos(ptb);
        setProcIndex(index);
        const all = Array.from(new Set([...sim, ...ptb, ...Object.keys(index)])).sort();
        if (requestedIcao && all.includes(requestedIcao)) setSelected(requestedIcao);
        else if (all.length > 0) setSelected(all[0]);
      })
      .catch(e => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  const icaos = useMemo(
    () => Array.from(new Set([...simIcaos, ...ptbIcaos, ...Object.keys(procIndex)])).sort(),
    [simIcaos, ptbIcaos, procIndex]
  );

  const isSim = (icao: string) => simIcaos.includes(icao);
  const isPtb = (icao: string) => ptbIcaos.includes(icao);
  const sourcesFor = (icao: string): Source[] => SOURCE_ORDER.filter(s =>
    (s === 'aip' && isPtb(icao)) || (s === 'sim' && isSim(icao)) || (s === 'raw' && !!procIndex[icao]));
  const availableSources = useMemo(() => sourcesFor(selected), [selected, ptbIcaos, simIcaos, procIndex]);

  // Đổi sân bay: về nguồn mặc định (AIP > kịch bản > KMZ).
  useEffect(() => {
    if (!selected) return;
    setSource(sourcesFor(selected)[0] ?? 'raw');
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selected]);

  useEffect(() => {
    if (!selected || !availableSources.includes(source)) return;
    setRoutes(null); setRawTrack(null); setPtbAirport(null); setError('');

    if (source === 'aip') {
      ptbApi.getAirport(selected)
        .then(data => {
          setPtbAirport(data);
          const kinds = ptbKindsOf(data);
          const k = kinds[0] ?? 'SID';
          setPtbKind(k);
          setPtbName(ptbNamesOf(data, k)[0] ?? '');
        })
        .catch(e => setError(e.message));
      return;
    }

    if (source === 'sim') {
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
  }, [selected, source]);

  /* ---------- Nguồn AIP (lớp PTB chuẩn) ---------- */

  const ptbKindsOf = (a: PtbAirport): ProcedureType[] => {
    const kinds = (['SID', 'STAR', 'IAP'] as PtbKind[]).filter(k => a.procedures.some(p => p.kind === k)) as ProcedureType[];
    if (a.holdings.length > 0) kinds.push('HOLDING');
    return kinds;
  };
  /** Tên hiển thị trong cột trái: tên PTB, hoặc id vòng chờ (fix, "#2" khi một fix có hai vòng). */
  const ptbNamesOf = (a: PtbAirport, k: ProcedureType): string[] =>
    k === 'HOLDING'
      ? a.holdings.map(h => h.id.split('/').slice(2).join('/'))
      : a.procedures.filter(p => p.kind === k).map(p => p.name).sort();

  const ptbKinds = useMemo(() => (ptbAirport ? ptbKindsOf(ptbAirport) : []), [ptbAirport]);
  const ptbNames = useMemo(() => (ptbAirport ? ptbNamesOf(ptbAirport, ptbKind) : []), [ptbAirport, ptbKind]);
  const ptbSummaryByName = useMemo(() => {
    const m: Record<string, PtbAirport['procedures'][number]> = {};
    ptbAirport?.procedures.filter(p => p.kind === ptbKind).forEach(p => { m[p.name] = p; });
    return m;
  }, [ptbAirport, ptbKind]);
  const selectedHolding = useMemo(
    () => (ptbKind === 'HOLDING' ? ptbAirport?.holdings.find(h => h.id.split('/').slice(2).join('/') === ptbName) ?? null : null),
    [ptbAirport, ptbKind, ptbName]
  );

  /** Tên KMZ (procedures_index) ↔ tên PTB cùng loại, so sau khi chuẩn hóa (bỏ RWY, tách chữ-số). */
  const kmzNameByNormalized = useMemo(() => {
    const m: Record<string, string> = {};
    proceduresIndexApi.transitionNamesFor(procIndex, selected, ptbKind).forEach(n => {
      const key = ptbKind === 'HOLDING' ? normalizeProcName(n).replace(/^HOLDING\s+/, '') : normalizeProcName(n);
      if (!(key in m)) m[key] = n;
    });
    return m;
  }, [procIndex, selected, ptbKind]);
  const kmzNameFor = (name: string): string | null => {
    const key = ptbKind === 'HOLDING' ? (selectedHolding?.fix ?? name).toUpperCase() : normalizeProcName(name);
    return kmzNameByNormalized[key] ?? null;
  };
  /** Phương thức chỉ có trong KMZ (truyền thống, AIP không in bảng mã hóa) — chỉ xem được ở nguồn KMZ. */
  const kmzOnlyCount = useMemo(() => {
    if (!ptbAirport || ptbKind === 'HOLDING') return 0;
    const matched = new Set(ptbNames.map(normalizeProcName));
    return Object.keys(kmzNameByNormalized).filter(k => !matched.has(k)).length;
  }, [ptbAirport, ptbKind, ptbNames, kmzNameByNormalized]);

  const switchPtbKind = (k: ProcedureType) => {
    setPtbKind(k);
    setPtbName(ptbAirport ? ptbNamesOf(ptbAirport, k)[0] ?? '' : '');
  };

  /* ---------- Nguồn kịch bản (engine) ---------- */

  // Dữ liệu SID/STAR có cấu trúc không có IAP/Holding — hai loại này chỉ tồn tại
  // dạng hình học thô trong procIndex, nên ngay cả sân bay "SIM" vẫn phải lấy
  // IAP/Holding từ chỉ mục thô khi tab tương ứng đang mở.
  const activeRawType: ProcedureType | null = source === 'sim'
    ? (simKind === 'iap' || simKind === 'holding' ? SIM_KIND_TO_PROC_TYPE[simKind] : null)
    : source === 'raw' ? procType : null;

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

  /* ---------- Nguồn KMZ thô ---------- */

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

  /** Danh sách tên phương thức/chuyển tiếp (cột trái). `meta` vẽ dòng phụ cho một mục (nguồn AIP). */
  const transitionList = (
    names: string[], current: string, onPick: (name: string) => void,
    meta?: (name: string) => React.ReactNode,
  ) => (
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
            <div className="ui-list__title"><span className="u-mono">{name}</span>{meta?.(name)}</div>
          </button>
        ))}
      </div>
    )
  );

  /** Dòng phụ của một mục AIP: đường CHC, số chặng có độ cao / tốc độ, cờ cần xác nhận. */
  const ptbListMeta = (name: string) => {
    if (ptbKind === 'HOLDING') {
      const h = ptbAirport?.holdings.find(x => x.id.split('/').slice(2).join('/') === name);
      return h?.can_xac_nhan ? <i className="fa-solid fa-triangle-exclamation sd-flag" title={t('routes.aip.canXacNhan')} /> : null;
    }
    const s = ptbSummaryByName[name];
    if (!s) return null;
    return (
      <span className="sd-list-badges">
        {s.can_xac_nhan && <i className="fa-solid fa-triangle-exclamation sd-flag" title={t('routes.aip.canXacNhan')} />}
        <span className="u-muted sd-list-counts" title={`${s.legs} ${t('routes.aip.legs')} · ${s.legs_alt} ${t('routes.aip.withAlt')} · ${s.legs_speed} ${t('routes.aip.withSpeed')}`}>
          {s.legs}·{s.legs_alt}·{s.legs_speed}
        </span>
        {s.runways.map(r => <StatusBadge key={r} tone="info" label={r} />)}
      </span>
    );
  };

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

  const airportSuffix = (icao: string) => {
    const tags = [isPtb(icao) ? t('routes.aipSuffix') : null, isSim(icao) ? t('routes.simSuffix') : null].filter(Boolean);
    return tags.length > 0 ? ` (${tags.join(', ')})` : '';
  };

  return (
    <div className="fts-page">
      <ScenarioDataTabs />
      <PageHeader title={t('nav.scenariosRoutes')} description={t('routes.description')} />

      <Toolbar>
        <Toolbar.Group label={t('routes.airport')}>
          <Select value={selected} onChange={e => setSelected(e.target.value)} size="sm">
            {icaos.map(icao => <option key={icao} value={icao}>{icao}{airportSuffix(icao)}</option>)}
          </Select>
        </Toolbar.Group>
        {availableSources.length > 1 && (
          <Toolbar.Group label={t('routes.source')}>
            <Select value={source} onChange={e => setSource(e.target.value as Source)} size="sm">
              {availableSources.map(s => <option key={s} value={s}>{t(`routes.source.${s}`)}</option>)}
            </Select>
          </Toolbar.Group>
        )}
      </Toolbar>

      {error && <Alert tone="danger">{error}</Alert>}
      {loading ? (
        <LoadingState />
      ) : source === 'aip' ? (
        !ptbAirport ? (!error && <LoadingState />) : (
          <div className="ui-split ui-split--wide">
            <Panel flush>
              <Tabs
                value={ptbKind}
                onChange={id => switchPtbKind(id as ProcedureType)}
                items={ptbKinds.map(k => ({ id: k, label: k, count: ptbNamesOf(ptbAirport, k).length }))}
              />
              <div className="u-scroll sd-list-scroll">
                {transitionList(ptbNames, ptbName, setPtbName, ptbListMeta)}
              </div>
              <div className="sd-source-note sd-list-foot">
                {t('routes.aip.listNote')} {ptbAirport.layers.join(', ')} · {ptbAirport.date}
                {kmzOnlyCount > 0 && <> · {kmzOnlyCount} {t('routes.aip.kmzOnly')}</>}
              </div>
            </Panel>

            {ptbKind === 'HOLDING' ? (
              selectedHolding ? (
                <PtbHoldingDetail
                  icao={selected}
                  holding={selectedHolding}
                  fix={ptbAirport.holding_fixes?.[selectedHolding.fix] ?? null}
                  procIndex={procIndex}
                  kmzName={kmzNameFor(ptbName)}
                />
              ) : <EmptyState title={t('routes.noTransitions')} />
            ) : ptbName ? (
              <PtbProcedureDetail
                icao={selected}
                kind={ptbKind as PtbKind}
                name={ptbName}
                procIndex={procIndex}
                kmzName={kmzNameFor(ptbName)}
              />
            ) : <EmptyState title={t('routes.noTransitions')} />}
          </div>
        )
      ) : source === 'sim' && routes ? (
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
      ) : source === 'sim' ? (
        !error && <LoadingState />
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
