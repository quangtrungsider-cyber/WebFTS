import React, { useEffect, useMemo, useState } from 'react';
import { sectorsApi } from '../services/sectorsApi';
import { SectorFeature } from '../types/models';
import { useI18n } from '../i18n';
import ScenarioDataTabs from '../components/ScenarioDataTabs';
import OfflineMapView, { MapPolygon } from '../components/OfflineMapView';
import { PageHeader, Panel, DefinitionList, StatusBadge, Alert, LoadingState, EmptyState } from '../components/ui';
import '../styles/pages/scenario-data.css';

/** Màu đa giác phân khu trên bản đồ (dữ liệu hiển thị); chấm màu trong danh sách dùng lại đúng màu này. */
const SECTOR_COLORS = ['#1976d2', '#16a34a', '#dc2626', '#9333ea', '#ea580c', '#0891b2', '#ca8a04', '#db2777', '#4f46e5', '#059669'];

const SectorsPage = () => {
  const { t } = useI18n();
  const [sectors, setSectors] = useState<SectorFeature[]>([]);
  const [active, setActive] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    sectorsApi.listSectors()
      .then(setSectors)
      .catch(e => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  const polygons: MapPolygon[] = useMemo(
    () => sectors.map((s, i) => ({
      id: s.name,
      rings: s.rings,
      color: SECTOR_COLORS[i % SECTOR_COLORS.length],
      active: s.name === active,
    })),
    [sectors, active]
  );

  const activeSector = active ? sectors.find(s => s.name === active) : undefined;

  return (
    <div className="fts-page">
      <ScenarioDataTabs />
      <PageHeader title={t('nav.scenariosSectors')} description={t('sectors.description')} />

      {error && <Alert tone="danger">{error}</Alert>}
      {loading ? (
        <LoadingState />
      ) : (
        <div className="ui-split ui-split--wide">
          <Panel title={t('sectors.listTitle')} flush>
            {sectors.length === 0 ? (
              <EmptyState compact title={t('sectors.empty')} />
            ) : (
              <div className="ui-list">
                {sectors.map((s, i) => (
                  <button
                    key={s.name}
                    type="button"
                    className={`ui-list__item ${active === s.name ? 'is-selected' : ''}`.trim()}
                    onClick={() => setActive(active === s.name ? null : s.name)}
                  >
                    <div className="ui-list__title">
                      <span className="u-flex u-gap-1">
                        <span className="sd-dot" style={{ backgroundColor: SECTOR_COLORS[i % SECTOR_COLORS.length] }} aria-hidden="true" />
                        <span className="u-truncate">{s.name}</span>
                      </span>
                      <span className="sd-list-badges">
                        {s.airspaceClass && <StatusBadge label={`${t('sectors.class')} ${s.airspaceClass}`} />}
                        <StatusBadge tone="info" label={s.service} />
                      </span>
                    </div>
                    <div className="ui-list__meta">
                      <span>{[s.unit, s.vertical].filter(Boolean).join(' · ') || t('sectors.noUnitVertical')}</span>
                    </div>
                    {s.geometryCaveat && (
                      <div className="sd-list-note">
                        <i className="fa-solid fa-triangle-exclamation" aria-hidden="true" />
                        <span>{s.geometryCaveat}</span>
                      </div>
                    )}
                  </button>
                ))}
              </div>
            )}
          </Panel>

          <div className="u-stack">
            {activeSector && (
              <Panel title={activeSector.name} subtitle={`${t('sectors.source')}: ${activeSector.source}`}>
                <div className="u-stack">
                  <DefinitionList
                    columns={4}
                    items={[
                      { label: t('sectors.unit'), value: activeSector.unit },
                      { label: t('sectors.frequency'), value: activeSector.frequency, mono: true },
                      { label: t('sectors.vertical'), value: activeSector.vertical },
                      {
                        label: t('sectors.radius'),
                        value: activeSector.radiusKm != null
                          ? `${activeSector.radiusKm} km (${t('sectors.around')} ${activeSector.center})`
                          : t('sectors.truePolygon'),
                      },
                      { label: t('sectors.airspaceClass'), value: activeSector.airspaceClass },
                      { label: t('sectors.service'), value: activeSector.service },
                      { label: t('sectors.horizontalNote'), value: activeSector.horizontalNote, span2: true },
                      { label: t('sectors.verticalNote'), value: activeSector.verticalNote, span2: true },
                    ]}
                  />
                  {activeSector.geometryCaveat && (
                    <Alert tone="warning">{activeSector.geometryCaveat}</Alert>
                  )}
                </div>
              </Panel>
            )}
            <Panel flush>
              <OfflineMapView
                polygons={polygons}
                onPolygonClick={id => setActive(active === id ? null : id)}
                height={activeSector ? '520px' : '640px'}
              />
            </Panel>
          </div>
        </div>
      )}
    </div>
  );
};

export default SectorsPage;
