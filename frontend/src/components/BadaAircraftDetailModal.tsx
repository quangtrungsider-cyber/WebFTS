import React, { useEffect, useState } from 'react';
import { badaApi, BadaAircraftDetail } from '../services/badaApi';
import { useI18n } from '../i18n';
import { Modal, DefinitionList, StatusBadge, LoadingState, Alert } from './ui';
import '../styles/pages/scenario-data.css';

interface Props {
  code: string;
  onClose: () => void;
}

/** Pha cấu hình BADA (CR/IC/TO/AP/LD); nhãn lấy từ khóa bada.phase.<pha>. */
const CONFIG_PHASES = ['CR', 'IC', 'TO', 'AP', 'LD'];

function fmt(n: number | null | undefined, unit = ''): string {
  if (n === null || n === undefined) return '—';
  return `${n}${unit}`;
}

const BadaAircraftDetailModal: React.FC<Props> = ({ code, onClose }) => {
  const { t } = useI18n();
  const [detail, setDetail] = useState<BadaAircraftDetail | null>(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    badaApi.getDetail(code)
      .then(setDetail)
      .catch(e => setError(e.message))
      .finally(() => setLoading(false));
  }, [code]);

  const perf = detail?.performance;
  const grid = detail?.climbCruiseDescentGrid ?? [];

  const title = (
    <span className="u-flex">
      <span className="u-mono">{code}</span>
      {detail?.usedInFleetMix && <StatusBadge tone="success" label={t('bada.fleet')} />}
    </span>
  );

  return (
    <Modal open title={title} onClose={onClose} wide>
      {detail && (
        <div className="u-muted u-sm u-mb-4">
          {detail.manufacturerModel} — {t('bada.detail.badaModel')} <span className="u-mono">{detail.coeffFile}</span>
          {detail.isEquivalent && ` (${t('bada.equivalent')})`}
        </div>
      )}

      {error && <Alert tone="danger">{error}</Alert>}
      {loading && <LoadingState />}

      {detail && perf && (
        <div>
          <section className="sd-section">
            <h3 className="sd-section__title">{t('bada.detail.general')}</h3>
            <DefinitionList
              columns={4}
              items={[
                { label: t('bada.detail.type'), value: detail.code, mono: true },
                { label: t('bada.detail.wtc'), value: perf.weightCategoryLabel },
                { label: t('bada.col.engines'), value: `${perf.numEngines}× ${perf.engineType}` },
                { label: t('bada.detail.mref'), value: fmt(perf.mrefT, ' t'), mono: true },
                { label: t('bada.detail.mmin'), value: fmt(perf.mminT, ' t'), mono: true },
                { label: t('bada.detail.mtow'), value: fmt(perf.mtowT, ' t'), mono: true },
              ]}
            />
          </section>

          <section className="sd-section">
            <h3 className="sd-section__title">{t('bada.detail.envelope')}</h3>
            <DefinitionList
              columns={4}
              items={[
                { label: 'VMO', value: fmt(perf.vmoKt, ' kt'), mono: true },
                { label: 'MMO', value: `M${perf.mmo}`, mono: true },
                { label: t('bada.detail.maxAlt'), value: fmt(perf.maxAltFt, ' ft'), mono: true },
                { label: t('bada.detail.tol'), value: fmt(perf.tolM, ' m'), mono: true },
                { label: t('bada.detail.ldl'), value: fmt(perf.ldlM, ' m'), mono: true },
                { label: t('bada.col.span'), value: `${perf.wingspanM} × ${perf.lengthM} m`, mono: true },
              ]}
            />
          </section>

          <section className="sd-section">
            <h3 className="sd-section__title">{t('bada.detail.vstall')}</h3>
            <DefinitionList
              columns={4}
              items={CONFIG_PHASES.map(ph => ({
                label: `${ph} — ${t(`bada.phase.${ph}`)}`,
                value: fmt(perf.stallSpeedsKcas[ph], ' kt'),
                mono: true,
              }))}
            />
          </section>

          {detail.approachSpeeds && (
            <section className="sd-section">
              <h3 className="sd-section__title">{t('bada.detail.approach')}</h3>
              <DefinitionList
                columns={4}
                items={[
                  { label: t('bada.detail.vAppNormal'), value: fmt(detail.approachSpeeds.vAppNormalKt, ' kt'), mono: true },
                  { label: t('bada.detail.vAppMax'), value: fmt(detail.approachSpeeds.vAppMaxKt, ' kt'), mono: true },
                  { label: t('bada.detail.vTdNormal'), value: fmt(detail.approachSpeeds.vTouchdownNormalKt, ' kt'), mono: true },
                  { label: t('bada.detail.vTdMax'), value: fmt(detail.approachSpeeds.vTouchdownMaxKt, ' kt'), mono: true },
                ]}
              />
              <div className="sd-section__note">{detail.approachSpeeds.note}</div>
            </section>
          )}

          {detail.climbSchedule && (
            <section className="sd-section">
              <h3 className="sd-section__title">{t('bada.detail.climbSchedule')}</h3>
              <DefinitionList
                columns={3}
                items={[
                  { label: t('bada.detail.casCl1'), value: fmt(detail.climbSchedule.casCl1Kt, ' kt'), mono: true },
                  { label: t('bada.detail.casCl2'), value: fmt(detail.climbSchedule.casCl2Kt, ' kt'), mono: true },
                  { label: t('bada.detail.mCl'), value: `M${detail.climbSchedule.mCl}`, mono: true },
                ]}
              />
            </section>
          )}

          <section className="sd-section">
            <h3 className="sd-section__title">{t('bada.detail.grid')}</h3>
            <div className="sd-section__note u-mb-2">
              {t('bada.detail.gridNote')} {t('bada.detail.descentTier')}: {detail.descentMassTier ?? '—'}
            </div>
            <div className="sd-grid-table-wrap">
              <table className="ui-table ui-table--compact u-mono sd-grid-table">
                <thead>
                  <tr>
                    <th rowSpan={2}>FL</th>
                    <th colSpan={3} className="is-group">{t('bada.detail.climbSpeed')}</th>
                    <th colSpan={3} className="is-group">{t('bada.detail.climbRoc')}</th>
                    <th className="is-group">{t('bada.detail.cruiseSpeed')}</th>
                    <th colSpan={3} className="is-group">{t('bada.detail.cruiseFuel')}</th>
                    <th className="is-group">{t('bada.detail.descentSpeed')}</th>
                    <th className="is-group">{t('bada.detail.descentRod')}</th>
                  </tr>
                  <tr>
                    <th>Lo</th><th>Nom</th><th>Hi</th>
                    <th>Lo</th><th>Nom</th><th>Hi</th>
                    <th>kt</th>
                    <th>Lo</th><th>Nom</th><th>Hi</th>
                    <th>kt</th>
                    <th>fpm</th>
                  </tr>
                </thead>
                <tbody>
                  {grid.map(row => (
                    <tr key={row.fl}>
                      <td className="u-semibold">{row.fl}</td>
                      <td>{fmt(row.climbSpeedLoKt)}</td>
                      <td>{fmt(row.climbSpeedNomKt)}</td>
                      <td>{fmt(row.climbSpeedHiKt)}</td>
                      <td>{fmt(row.climbRocLoFpm)}</td>
                      <td>{fmt(row.climbRocNomFpm)}</td>
                      <td>{fmt(row.climbRocHiFpm)}</td>
                      <td>{fmt(row.cruiseSpeedKt)}</td>
                      <td>{fmt(row.cruiseFuelLoKgMin)}</td>
                      <td>{fmt(row.cruiseFuelNomKgMin)}</td>
                      <td>{fmt(row.cruiseFuelHiKgMin)}</td>
                      <td>{fmt(row.descentSpeedKt)}</td>
                      <td>{fmt(row.descentRodFpm)}</td>
                    </tr>
                  ))}
                  {grid.length === 0 && (
                    <tr><td colSpan={13} className="ui-table__empty">{t('bada.detail.gridEmpty')}</td></tr>
                  )}
                </tbody>
              </table>
            </div>
          </section>
        </div>
      )}
    </Modal>
  );
};

export default BadaAircraftDetailModal;
