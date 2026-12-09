import React, { useEffect, useMemo, useState } from 'react';
import { airportProceduresApi } from '../services/airportProceduresApi';
import { AirportWaypoint } from '../types/models';
import { useI18n } from '../i18n';
import ScenarioDataTabs from '../components/ScenarioDataTabs';
import OfflineMapView, { MapMarker } from '../components/OfflineMapView';
import { PageHeader, Toolbar, Panel, DataTable, Select, Input, Alert, LoadingState } from '../components/ui';
import '../styles/pages/scenario-data.css';

const WaypointsPage = () => {
  const { t } = useI18n();
  const [icaos, setIcaos] = useState<string[]>([]);
  const [selected, setSelected] = useState<string>('');
  const [waypoints, setWaypoints] = useState<AirportWaypoint[]>([]);
  const [search, setSearch] = useState('');
  const [activeWp, setActiveWp] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    airportProceduresApi.listAirports()
      .then(list => {
        setIcaos(list);
        if (list.length > 0) setSelected(list[0]);
      })
      .catch(e => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!selected) return;
    setActiveWp(null);
    airportProceduresApi.getWaypoints(selected).then(setWaypoints).catch(e => setError(e.message));
  }, [selected]);

  const filtered = useMemo(
    () => waypoints.filter(w => w.name.toLowerCase().includes(search.toLowerCase())),
    [waypoints, search]
  );

  const markers: MapMarker[] = filtered.map(w => ({
    id: w.name, lat: w.lat, lon: w.lon, label: w.name, active: w.name === activeWp,
  }));
  const activeCoords = activeWp ? waypoints.find(w => w.name === activeWp) : undefined;

  return (
    <div className="fts-page">
      <ScenarioDataTabs />
      <PageHeader title={t('nav.scenariosWaypoints')} description={t('waypoints.description')} />

      <Toolbar>
        <Toolbar.Group label={t('waypoints.airport')}>
          <Select value={selected} onChange={e => setSelected(e.target.value)} size="sm">
            {icaos.map(icao => <option key={icao} value={icao}>{icao}</option>)}
          </Select>
        </Toolbar.Group>
        <Input value={search} onChange={e => setSearch(e.target.value)} placeholder={t('waypoints.searchPlaceholder')} size="sm" className="sd-toolbar-search" />
        <Toolbar.Spacer />
        <span className="u-sm u-muted">{t('waypoints.count')}: {filtered.length}/{waypoints.length}</span>
      </Toolbar>

      {error && <Alert tone="danger">{error}</Alert>}
      {loading ? (
        <LoadingState />
      ) : (
        <div className="ui-split">
          <Panel title={t('waypoints.listTitle')} flush>
            <DataTable
              rows={filtered}
              rowKey={w => w.name}
              selectedKey={activeWp}
              onRowClick={w => setActiveWp(w.name)}
              maxHeight={560}
              emptyText={t('waypoints.notFound')}
              columns={[
                { key: 'name', header: t('common.name'), render: w => <span className="u-semibold">{w.name}</span> },
                { key: 'coords', header: t('waypoints.col.latLon'), render: w => <span className="u-mono u-sm u-muted">{w.lat.toFixed(4)}, {w.lon.toFixed(4)}</span>, align: 'right' },
              ]}
            />
          </Panel>

          <Panel flush>
            <OfflineMapView
              markers={markers}
              center={activeCoords ? [activeCoords.lon, activeCoords.lat] : undefined}
              zoom={activeCoords ? 10 : undefined}
              onMarkerClick={setActiveWp}
              height="620px"
            />
          </Panel>
        </div>
      )}
    </div>
  );
};

export default WaypointsPage;
