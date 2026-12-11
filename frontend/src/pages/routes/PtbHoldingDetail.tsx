import React, { useEffect, useState } from 'react';
import { PtbHolding, PtbHoldingFix, formatAlt, formatAltRaw, formatSpeed, formatWhen } from '../../services/ptbApi';
import { proceduresIndexApi, ProceduresIndex } from '../../services/proceduresIndexApi';
import { useI18n } from '../../i18n';
import OfflineMapView, { MapMarker, GeoJsonOverlay } from '../../components/OfflineMapView';
import { Panel, DefinitionList, Alert, StatusBadge } from '../../components/ui';

const HOLDING_COLOR = '#f59e0b';

interface Props {
  icao: string;
  holding: PtbHolding;
  fix: PtbHoldingFix | null;
  procIndex: ProceduresIndex;
  /** Tên vòng chờ trong chỉ mục KMZ ("Holding AROMU"), hoặc null. */
  kmzName: string | null;
}

/** Một vòng chờ của lớp PTB chuẩn: bảng tham số AIP (hướng vào, vòng rẽ, thời gian / cự ly
 * chặng theo điều kiện FL, độ cao, tốc độ) và vị trí fix trên bản đồ. */
const PtbHoldingDetail: React.FC<Props> = ({ icao, holding, fix, procIndex, kmzName }) => {
  const { t } = useI18n();
  const [kmzTrack, setKmzTrack] = useState<GeoJSON.FeatureCollection | null>(null);

  useEffect(() => {
    let cancelled = false;
    setKmzTrack(null);
    if (!kmzName) return;
    proceduresIndexApi.getTransitionTrack(procIndex, icao, 'HOLDING', kmzName)
      .then(fc => { if (!cancelled) setKmzTrack(fc); })
      .catch(() => { /* lớp đối chiếu, thiếu không phải lỗi */ });
    return () => { cancelled = true; };
  }, [procIndex, icao, kmzName]);

  const withWhen = (value: string, when: { fl_op: string; fl: number } | null | undefined) =>
    when ? `${value} (${formatWhen(when)})` : value;

  const items = [
    { label: t('routes.hold.fix'), value: <span className="u-semibold">{holding.fix}</span> },
    {
      label: t('routes.hold.inbound'),
      value: holding.inbound_mag != null
        ? <span className="u-mono">{holding.inbound_mag}°M{holding.inbound_true != null && <span className="u-muted"> ({holding.inbound_true}°T)</span>}</span>
        : '—',
    },
    { label: t('routes.hold.turn'), value: holding.turn ? t(`routes.hold.turn${holding.turn}`) : '—' },
    {
      label: t('routes.hold.legTime'),
      value: holding.leg_time_min.length > 0
        ? holding.leg_time_min.map((x, i) => <div key={i}>{withWhen(`${x.value} ${t('routes.hold.minutes')}`, x.when)}</div>)
        : '—',
    },
    {
      label: t('routes.hold.legDist'),
      value: holding.leg_dist_km.length > 0
        ? holding.leg_dist_km.map((x, i) => <div key={i}>{withWhen(`${x.value} km`, x.when)}</div>)
        : '—',
    },
    {
      label: t('routes.col.altitude'),
      value: holding.alt
        ? <span>{formatAlt(holding.alt)} <span className="u-muted u-mono">{formatAltRaw(holding.alt)}</span></span>
        : '—',
    },
    {
      label: t('routes.col.speed'),
      value: holding.speed.length > 0
        ? holding.speed.map((s, i) => (
            <div key={i}>
              {withWhen(formatSpeed(s) ?? '—', s.when)}
              {/* Chuỗi AIP của vòng chờ đã chứa điều kiện FL ("-430 ≤ FL140"), nên in giá trị gốc từ src thay vì raw để khỏi lặp. */}
              {s.src && <span className="u-muted u-mono"> {s.src.value} {s.src.unit}</span>}
            </div>
          ))
        : '—',
    },
    { label: t('routes.aip.navSpec'), value: holding.nav_spec ?? '—' },
    {
      label: t('routes.hold.procedures'),
      value: holding.procedures.length > 0
        ? <span className="u-mono">{holding.procedures.map(p => p.split('/').slice(1).join(' ')).join(', ')}</span>
        : '—',
    },
    {
      label: t('routes.aip.srcPages'),
      value: holding.source?.pages?.length ? <span className="u-mono">{holding.source.pages.join(', ')}</span> : '—',
    },
  ];

  const markers: MapMarker[] = fix
    ? [{ id: holding.fix, lat: fix.lat, lon: fix.lon, label: holding.fix, color: HOLDING_COLOR }]
    : [];
  const overlays: GeoJsonOverlay[] = kmzTrack && kmzTrack.features.length > 0
    ? [{ id: `kmz-holding-${kmzName}`, data: kmzTrack, color: HOLDING_COLOR, lineWidth: 2, circleRadius: 3 }]
    : [];
  const center: [number, number] | undefined = fix ? [fix.lon, fix.lat] : undefined;

  return (
    <div className="u-stack">
      <Panel
        title={
          <span className="u-flex">
            <span className="sd-dot" style={{ backgroundColor: HOLDING_COLOR }} aria-hidden="true" />
            {t('routes.procType.HOLDING')} — <span className="u-mono">{holding.fix}</span>
            {holding.nav_spec && <StatusBadge tone="neutral" label={holding.nav_spec} />}
          </span>
        }
        subtitle={`${t('routes.aip.sourcePrefix')} ${holding.source?.doc ?? '—'}`}
      >
        <DefinitionList items={items} columns={2} />
        {(holding.can_xac_nhan || (fix && fix.can_xac_nhan) || !fix) && (
          <Alert tone="warning" className="u-mt-2">
            {holding.can_xac_nhan && <div><strong>{t('routes.aip.canXacNhan')}</strong>{holding.ly_do ? `: ${holding.ly_do}` : ''}</div>}
            {fix?.can_xac_nhan && <div>{t('routes.aip.coordSrc.hien_thi')}</div>}
            {!fix && <div>{t('routes.aip.noCoord')}: <span className="u-mono">{holding.fix}</span></div>}
          </Alert>
        )}
      </Panel>
      <Panel flush>
        <OfflineMapView key={`ptb-hold-${icao}-${holding.id}`} markers={markers} overlays={overlays} center={center} zoom={center ? 9 : undefined} height="400px" />
      </Panel>
    </div>
  );
};

export default PtbHoldingDetail;
