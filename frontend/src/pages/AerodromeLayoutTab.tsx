import React, { useState, useEffect } from 'react';
import { useI18n } from '../i18n';
import { formatDateTime, formatNumber } from '../utils/format';
import {
  Panel, DataTable, StatusBadge, EmptyState, Alert, Button, FormField, Input, Select,
} from '../components/ui';
import '../styles/pages/aixm.css';

interface Dataset {
  id: string;
  name: string;
  status: string;
  airportCount: number;
  vietnamAirportCount: number;
  featureCounts: any;
  warnings: string[];
  updatedAt: string;
}

export const AerodromeLayoutTab = () => {
  const { t, language } = useI18n();
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [activeDatasetId, setActiveDatasetId] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [discoverResult, setDiscoverResult] = useState<any>(null);
  const [importing, setImporting] = useState(false);
  const [selectedPath, setSelectedPath] = useState<string>('');
  const [datasetName, setDatasetName] = useState('Vietnam X-Plane Aerodrome Layout');
  const [airports, setAirports] = useState<any[]>([]);
  const [selectedDataset, setSelectedDataset] = useState<string | null>(null);

  const fetchDatasets = async () => {
    try {
      const res = await fetch('/api/aerodrome-layout/datasets');
      if (res.ok) setDatasets(await res.json());

      const activeRes = await fetch('/api/aerodrome-layout/active');
      if (activeRes.ok) {
        const active = await activeRes.json();
        setActiveDatasetId(active.activeDatasetId);
      }
    } catch (e) {
      console.error(e);
    }
  };

  useEffect(() => {
    fetchDatasets();
  }, []);

  const handleDiscover = async () => {
    setLoading(true);
    try {
      const res = await fetch('/api/aerodrome-layout/discover');
      if (res.ok) {
        const data = await res.json();
        setDiscoverResult(data);
        if (data.selectedPath) setSelectedPath(data.selectedPath);
      }
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const handleImport = async () => {
    if (!selectedPath) return;
    setImporting(true);
    try {
      const res = await fetch('/api/aerodrome-layout/import-xplane', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ sourcePath: selectedPath, datasetName })
      });
      if (res.ok) {
        alert(t('aixm.layout.importStarted'));
      }
    } catch (e) {
      console.error(e);
    } finally {
      setImporting(false);
    }
  };

  const handleActivate = async (id: string) => {
    try {
      const res = await fetch(`/api/aerodrome-layout/datasets/${id}/activate`, { method: 'POST' });
      if (res.ok) {
        fetchDatasets();
        alert(t('aixm.layout.activated'));
      }
    } catch (e) {
      console.error(e);
    }
  };

  const loadAirports = async (id: string) => {
    try {
      const res = await fetch(`/api/aerodrome-layout/datasets/${id}/airports`);
      if (res.ok) {
        setAirports(await res.json());
        setSelectedDataset(id);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const num = (n: unknown) => formatNumber(typeof n === 'number' ? n : Number(n) || 0, language);

  /* Trạng thái bộ dữ liệu sơ đồ: 'ready' chưa có trong status.* dùng chung, dùng nhãn riêng của trang. */
  const statusBadge = (ds: Dataset) => {
    if (activeDatasetId === ds.id) return <StatusBadge status="active" />;
    const key = (ds.status || '').toLowerCase();
    if (key === 'ready') return <StatusBadge label={t('aixm.layout.status.ready')} tone="neutral" />;
    return <StatusBadge status={ds.status} />;
  };

  return (
    <div className="u-stack">
      <Panel title={t('aixm.layout.source')} subtitle={t('aixm.layout.title')}>
        <div className="u-stack">
          <div>
            <Button icon="fa-magnifying-glass" loading={loading} onClick={handleDiscover}>
              {loading ? t('aixm.layout.scanning') : t('aixm.layout.discover')}
            </Button>
          </div>

          {discoverResult && (
            discoverResult.candidatePaths.length > 0 ? (
              <div className="u-stack">
                <FormField label={t('aixm.layout.candidates')}>
                  <Select value={selectedPath} onChange={e => setSelectedPath(e.target.value)}>
                    {discoverResult.candidatePaths.map((p: any) => (
                      <option key={p.path} value={p.path}>{p.path} ({Math.round(p.confidence * 100)}% {t('aixm.layout.match')})</option>
                    ))}
                  </Select>
                </FormField>
                <FormField label={t('aixm.layout.datasetName')}>
                  <Input value={datasetName} onChange={e => setDatasetName(e.target.value)} />
                </FormField>
                <div>
                  <Button variant="primary" icon="fa-download" loading={importing} onClick={handleImport}>
                    {importing ? t('aixm.layout.importing') : t('aixm.layout.import')}
                  </Button>
                </div>
              </div>
            ) : (
              <Alert tone="danger">{t('aixm.layout.noPaths')}</Alert>
            )
          )}
        </div>
      </Panel>

      <Panel
        title={t('aixm.layout.datasets')}
        flush
        actions={<Button variant="ghost" size="sm" icon="fa-rotate" onClick={fetchDatasets}>{t('common.refresh')}</Button>}
      >
        <DataTable
          rows={datasets}
          rowKey={ds => ds.id}
          selectedKey={selectedDataset}
          emptyText={t('aixm.layout.datasetsEmpty')}
          columns={[
            {
              key: 'name', header: t('common.name'), wrap: true,
              render: ds => (
                <>
                  <div className="u-semibold">{ds.name}</div>
                  <div className="u-sm u-muted">{formatDateTime(ds.updatedAt, language)}</div>
                </>
              ),
            },
            { key: 'airports', header: t('aixm.layout.col.airports'), align: 'right', render: ds => num(ds.vietnamAirportCount) },
            {
              key: 'features', header: t('aixm.layout.col.features'),
              render: ds => (
                <span className="u-muted u-sm">
                  {t('aixm.layout.col.runways')}: {num(ds.featureCounts?.runways || 0)} · {t('aixm.layout.col.taxiways')}: {num(ds.featureCounts?.taxiways || 0)}
                </span>
              ),
            },
            { key: 'status', header: t('common.status'), render: ds => statusBadge(ds) },
            {
              key: 'actions', header: t('common.actions'), align: 'right',
              render: ds => (
                <div className="u-flex">
                  <Button size="sm" onClick={() => loadAirports(ds.id)}>{t('aixm.layout.viewAirports')}</Button>
                  {activeDatasetId !== ds.id && (
                    <Button size="sm" variant="primary" onClick={() => handleActivate(ds.id)}>{t('common.activate')}</Button>
                  )}
                </div>
              ),
            },
          ]}
        />
      </Panel>

      {selectedDataset && (
        <Panel title={t('aixm.layout.airportsTitle')} flush>
          {airports.length === 0 ? (
            <EmptyState compact title={t('aixm.layout.airportsEmpty')} />
          ) : (
            <DataTable
              compact
              rows={airports}
              rowKey={(apt, i) => apt.icao || String(i)}
              columns={[
                { key: 'icao', header: t('aixm.layout.col.icao'), render: apt => <span className="u-mono u-semibold">{apt.icao}</span> },
                { key: 'name', header: t('common.name'), render: apt => apt.name, wrap: true },
                { key: 'runways', header: t('aixm.layout.col.runways'), align: 'right', render: apt => num(apt.features?.runways) },
                { key: 'aprons', header: t('aixm.layout.col.aprons'), align: 'right', render: apt => num(apt.features?.aprons) },
                { key: 'taxiways', header: t('aixm.layout.col.taxiways'), align: 'right', render: apt => num(apt.features?.taxiways) },
              ]}
            />
          )}
        </Panel>
      )}
    </div>
  );
};
