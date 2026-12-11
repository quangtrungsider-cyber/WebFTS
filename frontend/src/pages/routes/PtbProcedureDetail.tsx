import React, { useEffect, useMemo, useState } from 'react';
import {
  ptbApi, PtbKind, PtbLegRow, PtbProcedureDetail as PtbDetail,
  formatAlt, formatAltRaw, formatSpeed, formatSpeedRaw,
} from '../../services/ptbApi';
import { proceduresIndexApi, ProceduresIndex, ProcedureType } from '../../services/proceduresIndexApi';
import { useI18n } from '../../i18n';
import OfflineMapView, { MapLine, MapMarker, GeoJsonOverlay } from '../../components/OfflineMapView';
import { Panel, DataTable, Alert, LoadingState, StatusBadge } from '../../components/ui';

/** Màu chuỗi điểm AIP theo loại (cùng bảng màu với lớp KMZ để người dùng không phải học lại). */
const KIND_COLOR: Record<PtbKind, string> = { SID: '#16a34a', STAR: '#dc2626', IAP: '#2563eb' };
/** Hình học KMZ cùng tên vẽ mờ, mảnh, để đối chiếu với chuỗi điểm bảng mã hóa. */
const KMZ_OVERLAY_COLOR = '#94a3b8';

interface Props {
  icao: string;
  kind: PtbKind;
  name: string;
  date?: string;
  /** Chỉ mục KMZ (procedures_index.json) để chồng hình học cùng tên, nếu có. */
  procIndex: ProceduresIndex;
  /** Tên trong chỉ mục KMZ khớp với phương thức này (trang đã đối chiếu), hoặc null. */
  kmzName: string | null;
}

/** Chi tiết một PTB từ lớp dữ liệu chuẩn: bảng chặng theo thứ tự AIP (độ cao / tốc độ giữ
 * dấu), mục tiêu engine theo chính sách hiện hành, bản đồ chuỗi điểm có tọa độ. */
const PtbProcedureDetail: React.FC<Props> = ({ icao, kind, name, date, procIndex, kmzName }) => {
  const { t } = useI18n();
  const [detail, setDetail] = useState<PtbDetail | null>(null);
  const [kmzTrack, setKmzTrack] = useState<GeoJSON.FeatureCollection | null>(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    let cancelled = false;
    setLoading(true); setError(''); setDetail(null);
    ptbApi.getProcedure(icao, kind, name, date)
      .then(d => { if (!cancelled) setDetail(d); })
      .catch(e => { if (!cancelled) setError(e.message); })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [icao, kind, name, date]);

  useEffect(() => {
    let cancelled = false;
    setKmzTrack(null);
    if (!kmzName) return;
    proceduresIndexApi.getTransitionTrack(procIndex, icao, kind as ProcedureType, kmzName)
      .then(fc => { if (!cancelled) setKmzTrack(fc); })
      .catch(() => { /* hình học KMZ chỉ là lớp đối chiếu, thiếu không phải lỗi */ });
    return () => { cancelled = true; };
  }, [procIndex, icao, kind, kmzName]);

  const rows: PtbLegRow[] = useMemo(() => (detail ? ptbApi.legRows(detail) : []), [detail]);

  const segmentLabel = (seg: PtbLegRow['segment']) => {
    if (seg.name) return seg.name;
    return t(`routes.aip.segmentRole.${seg.role || 'common'}`);
  };

  const markers: MapMarker[] = useMemo(() => {
    if (!detail) return [];
    return detail.targets.diem
      .filter(p => p.lat != null && p.lon != null)
      .map((p, i) => ({
        id: `${p.ten}-${i}`,
        lat: p.lat as number, lon: p.lon as number,
        label: `${p.ten}${p.alt_type ? ` · ${formatAlt({ type: p.alt_type, lower_ft: p.lower_ft, upper_ft: p.upper_ft })}` : ''}${p.spd_aip_kt ? ` · ≤ ${p.spd_aip_kt} kt` : ''}`,
        color: KIND_COLOR[kind],
      }));
  }, [detail, kind]);

  /** Một đường cho mỗi đoạn AIP (chung / chuyển tiếp / tiếp cận hụt): không tự nối đoạn này
   * với đoạn kia vì thứ tự nối là suy luận, AIP chỉ in từng đoạn. */
  const lines: MapLine[] = useMemo(() => {
    if (!detail) return [];
    const bySegment = new Map<string, [number, number][]>();
    detail.targets.diem.forEach(p => {
      if (p.lat == null || p.lon == null) return;
      const key = `${p.doan ?? ''}|${p.vai_tro_doan ?? ''}`;
      if (!bySegment.has(key)) bySegment.set(key, []);
      bySegment.get(key)!.push([p.lon, p.lat]);
    });
    return Array.from(bySegment.entries())
      .filter(([, pts]) => pts.length > 1)
      .map(([key, pts]) => ({ id: `seg-${key}`, points: pts, color: KIND_COLOR[kind] }));
  }, [detail, kind]);

  const overlays: GeoJsonOverlay[] = kmzTrack && kmzTrack.features.length > 0
    ? [{ id: `kmz-${kind}-${kmzName}`, data: kmzTrack, color: KMZ_OVERLAY_COLOR, lineWidth: 1.5, circleRadius: 2.5 }]
    : [];

  if (loading) return <Panel flush><LoadingState /></Panel>;
  if (error) return <Alert tone="danger">{error}</Alert>;
  if (!detail) return null;

  const { procedure, targets } = detail;
  const legCount = rows.length;
  const altCount = rows.filter(r => r.leg.alt).length;
  const spdCount = rows.filter(r => r.leg.speed).length;
  const flagged = targets.diem.filter(p => p.can_xac_nhan);
  const flagReasons = Array.from(new Set(flagged.map(p => p.ly_do).filter(Boolean))) as string[];
  const noCoord = targets.diem.filter(p => p.lat == null).map(p => p.ten);
  const pages = procedure.source?.pages ?? [];

  return (
    <div className="u-stack">
      <Panel
        title={
          <span className="u-flex">
            <span className="sd-dot" style={{ backgroundColor: KIND_COLOR[kind] }} aria-hidden="true" />
            {t(`routes.procType.${kind}`)} — <span className="u-mono">{procedure.name}</span>
            {procedure.runways.map(r => <StatusBadge key={r} tone="info" label={`RWY ${r}`} />)}
            {procedure.nav_spec && <StatusBadge tone="neutral" label={procedure.nav_spec} />}
          </span>
        }
        subtitle={`${procedure.segments.length} ${t('routes.aip.segments')} · ${legCount} ${t('routes.aip.legs')} · ${altCount} ${t('routes.aip.withAlt')} · ${spdCount} ${t('routes.aip.withSpeed')}`}
      >
        <div className="sd-source-note">
          {t('routes.aip.sourcePrefix')} {procedure.source?.doc ?? '—'}
          {pages.length > 0 && <> · {t('routes.aip.srcPages')}: <span className="u-mono">{pages.join(', ')}</span></>}
          {procedure.source?.chart_date && <> · {t('routes.aip.chartDate')} {procedure.source.chart_date}</>}
          {' · '}{t('routes.aip.effectiveSet')} {detail.date} ({detail.layers.join(', ')})
        </div>
        {procedure.source?.chart_title && (
          <div className="sd-source-note sd-chart-title">{procedure.source.chart_title}</div>
        )}
        {(flagged.length > 0 || noCoord.length > 0) && (
          <Alert tone="warning" className="u-mt-2">
            {flagged.length > 0 && (
              <div>
                <strong>{t('routes.aip.canXacNhan')}</strong> ({flagged.map(p => p.ten).join(', ')})
                {flagReasons.length > 0 && <ul className="sd-plain-list">{flagReasons.map(r => <li key={r}>{r}</li>)}</ul>}
              </div>
            )}
            {noCoord.length > 0 && <div>{t('routes.aip.noCoord')}: <span className="u-mono">{noCoord.join(', ')}</span></div>}
          </Alert>
        )}
      </Panel>

      <Panel flush>
        <DataTable<PtbLegRow>
          rows={rows}
          rowKey={r => r.idx}
          compact
          emptyText={t('common.noData')}
          columns={[
            { key: 'idx', header: '#', align: 'right', width: 40, render: r => <span className="u-muted">{r.leg.seq ?? r.idx}</span> },
            { key: 'seg', header: t('routes.col.segment'), render: r => <span className="u-muted">{segmentLabel(r.segment)}</span> },
            {
              key: 'fix', header: t('routes.col.waypoint'),
              render: r => (
                r.leg.fix
                  ? <span className="u-semibold">
                      {r.leg.fix}
                      {r.leg.fix_role && r.leg.fix_role !== r.leg.fix && <span className="u-muted"> ({r.leg.fix_role})</span>}
                      {r.leg.flyover && <span className="u-muted" title={t('routes.aip.flyover')}> ◉</span>}
                    </span>
                  : <span className="u-muted">—</span>
              ),
            },
            { key: 'pt', header: t('routes.col.pathTerminator'), width: 48, render: r => <span className="u-mono">{r.leg.path_terminator ?? '—'}</span> },
            {
              key: 'course', header: t('routes.col.course'), align: 'right',
              render: r => (r.leg.course_mag != null
                ? <span className="u-mono">{r.leg.course_mag}°{r.leg.course_true != null && <span className="u-muted"> ({r.leg.course_true}°T)</span>}</span>
                : <span className="u-muted">—</span>),
            },
            {
              key: 'dist', header: t('routes.col.distance'), align: 'right',
              render: r => (r.leg.dist_nm != null ? <span className="u-mono">{r.leg.dist_nm} NM</span> : <span className="u-muted">—</span>),
            },
            {
              key: 'coords', header: t('routes.col.latLon'),
              render: r => (r.point?.lat != null && r.point.lon != null
                ? <span className="u-mono u-muted" title={r.point.toa_do_nguon ? t(`routes.aip.coordSrc.${r.point.toa_do_nguon}`) : undefined}>
                    {r.point.lat.toFixed(4)}, {r.point.lon.toFixed(4)}{r.point.toa_do_nguon !== 'AIP' && ' *'}
                  </span>
                : <span className="u-muted">—</span>),
            },
            {
              key: 'alt', header: t('routes.col.altitude'), align: 'right',
              render: r => {
                const shown = formatAlt(r.leg.alt);
                const raw = formatAltRaw(r.leg.alt);
                return shown
                  ? <span className="sd-constraint"><span>{shown}</span>{raw && <span className="u-muted u-mono sd-constraint__raw">{raw}</span>}</span>
                  : <span className="u-muted">—</span>;
              },
            },
            {
              key: 'spd', header: t('routes.col.speed'), align: 'right',
              render: r => {
                const shown = formatSpeed(r.leg.speed);
                const raw = formatSpeedRaw(r.leg.speed);
                return shown
                  ? <span className="sd-constraint"><span>{shown}</span>{raw && <span className="u-muted u-mono sd-constraint__raw">{raw}</span>}</span>
                  : <span className="u-muted">—</span>;
              },
            },
            {
              key: 'target', header: <span title={t('routes.aip.engineTargetTip')}>{t('routes.col.engineTarget')}</span>, align: 'right',
              render: r => {
                const p = r.point;
                if (!p || (p.alt_ft == null && p.spd_kt == null)) return <span className="u-muted">—</span>;
                return (
                  <span className="u-mono u-muted">
                    {p.alt_ft != null ? `${p.alt_ft.toLocaleString()} ft` : '—'}
                    {' / '}
                    {p.spd_kt != null ? `${p.spd_kt} kt` : '—'}
                  </span>
                );
              },
            },
            {
              key: 'extra', header: t('routes.col.other'),
              render: r => {
                const bits: string[] = [];
                if (r.leg.climb_gradient_pct != null) bits.push(`${t('routes.aip.gradient')} ${r.leg.climb_gradient_pct}%`);
                if (r.leg.descent_gradient_pct != null) bits.push(`${t('routes.aip.gradient')} ${r.leg.descent_gradient_pct}%`);
                if (r.leg.vpa_deg != null) bits.push(`VPA ${r.leg.vpa_deg}°`);
                if (r.leg.tch_m != null) bits.push(`TCH ${r.leg.tch_m} m`);
                if (r.leg.turn) bits.push(`${t('routes.aip.turn')} ${r.leg.turn}`);
                return bits.length > 0 ? <span className="u-muted">{bits.join(' · ')}</span> : <span className="u-muted">—</span>;
              },
            },
          ]}
        />
        <div className="sd-source-note sd-table-note">{t('routes.aip.tableNote')}</div>
      </Panel>

      <Panel flush>
        <OfflineMapView key={`ptb-${icao}-${kind}-${name}`} markers={markers} lines={lines} overlays={overlays} height="440px" />
        <div className="sd-legend sd-map-legend">
          <span className="sd-legend__item"><span className="sd-dot" style={{ backgroundColor: KIND_COLOR[kind] }} /> {t('routes.aip.legend.points')}</span>
          {overlays.length > 0 && (
            <span className="sd-legend__item"><span className="sd-dot" style={{ backgroundColor: KMZ_OVERLAY_COLOR }} /> {t('routes.aip.legend.kmz')} (<span className="u-mono">{kmzName}</span>)</span>
          )}
        </div>
      </Panel>
    </div>
  );
};

export default PtbProcedureDetail;
