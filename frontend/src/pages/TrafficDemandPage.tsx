import React, { useEffect, useMemo, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { scenarioApi } from '../services/scenarioApi';
import { studyApi } from '../services/studyApi';
import { Scenario } from '../types/models';
import { useI18n } from '../i18n';
import { formatDateTime } from '../utils/format';
import ScenarioDataTabs from '../components/ScenarioDataTabs';
import {
  PageHeader, Toolbar, Panel, DataTable, StatusBadge, Stat, StatRow, Button, Select, Checkbox, Alert, LoadingState,
} from '../components/ui';
import '../styles/pages/scenario-data.css';

const SOURCES = ['manual', 'fpl_dataset', 'template', 'procedure_capacity', 'seasonal_schedule'] as const;
type Source = typeof SOURCES[number];

const WARNING_DISMISSED_KEY = 'webf_studio_trafficdemand_warning_dismissed';

type Translate = (key: string) => string;

function paramsText(s: Scenario, t: Translate): string {
  const td = s.trafficDemand;
  if (!td) return '—';
  switch (td.source) {
    case 'procedure_capacity': {
      const cfg = td.capacityConfig;
      if (!cfg) return t('trafficDemand.params.noMix');
      const dep = Object.values(cfg.sidMix || {}).reduce((a, b) => a + b, 0);
      const arr = Object.values(cfg.starMix || {}).reduce((a, b) => a + b, 0);
      return `${dep} dep/h · ${arr} arr/h · ${cfg.hours}h · seed ${cfg.seed}${cfg.asasOn ? ' · ASAS' : ''}`;
    }
    case 'seasonal_schedule':
      return `${td.seasonalPlanPath ?? t('trafficDemand.params.noFile')}${td.scenarioDate ? ` · ${td.scenarioDate}` : ''}`;
    case 'fpl_dataset':
      return `${t('trafficDemand.params.dataset')}: ${td.fplDatasetId || '—'}${td.movementCount ? ` · ${td.movementCount} ${t('trafficDemand.params.movements')}` : ''}`;
    default:
      return `${td.movementCount ?? '—'} ${t('trafficDemand.params.movements')}${td.timeWindowStart ? ` · ${td.timeWindowStart}–${td.timeWindowEnd}` : ''}`;
  }
}

/** Thời gian tương đối cho `updatedAt` (mốc thời gian duy nhất của Scenario). */
function relativeTime(iso: string, t: Translate, language: string): string {
  const then = new Date(iso).getTime();
  if (Number.isNaN(then)) return '—';
  const diffMin = Math.floor((Date.now() - then) / 60000);
  if (diffMin < 1) return t('trafficDemand.time.justNow');
  if (diffMin < 60) return t('trafficDemand.time.minutesAgo').replace('{n}', String(diffMin));
  const diffH = Math.floor(diffMin / 60);
  if (diffH < 24) return t('trafficDemand.time.hoursAgo').replace('{n}', String(diffH));
  const diffD = Math.floor(diffH / 24);
  if (diffD === 1) return t('trafficDemand.time.yesterday');
  if (diffD < 30) return t('trafficDemand.time.daysAgo').replace('{n}', String(diffD));
  return formatDateTime(iso, language);
}

type SortMode = 'newest' | 'oldest' | 'name' | 'status';
type RowAction = 'view' | 'edit' | 'clone' | 'freeze' | 'delete';
const ROW_ACTIONS: RowAction[] = ['view', 'edit', 'clone', 'freeze', 'delete'];

const TrafficDemandPage = () => {
  const { t, language } = useI18n();
  const navigate = useNavigate();
  const [scenarios, setScenarios] = useState<Scenario[]>([]);
  const [studyNames, setStudyNames] = useState<Record<string, string>>({});
  const [includeArchived, setIncludeArchived] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  // Menu thao tác theo dòng.
  const [openMenuId, setOpenMenuId] = useState<string | null>(null);
  // Vị trí menu (cố định theo viewport) để không bị vùng cuộn của bảng cắt mất.
  const [menuPos, setMenuPos] = useState<{ top: number; left: number } | null>(null);
  const menuRef = useRef<HTMLDivElement | null>(null);

  // Lọc / sắp xếp phía client.
  const [studyFilter, setStudyFilter] = useState('ALL');
  const [sourceFilter, setSourceFilter] = useState('ALL');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [sortMode, setSortMode] = useState<SortMode>('newest');

  // Ghi chú có thể ẩn, lưu trong localStorage.
  const [warningDismissed, setWarningDismissed] = useState(
    () => localStorage.getItem(WARNING_DISMISSED_KEY) === '1'
  );

  const loadScenarios = () => {
    setLoading(true);
    Promise.all([
      scenarioApi.getScenarios({ includeArchived }),
      studyApi.getStudies({ includeArchived: true }),
    ])
      .then(([scenarioList, studies]) => {
        setScenarios(scenarioList);
        setStudyNames(Object.fromEntries(studies.map(s => [s.id, s.name])));
      })
      .catch(e => setError(e.message))
      .finally(() => setLoading(false));
  };

  useEffect(loadScenarios, [includeArchived]);

  // Đóng menu khi bấm ra ngoài.
  useEffect(() => {
    if (!openMenuId) return;
    const onMouseDown = (e: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) {
        setOpenMenuId(null);
      }
    };
    document.addEventListener('mousedown', onMouseDown);
    return () => document.removeEventListener('mousedown', onMouseDown);
  }, [openMenuId]);

  const bySource = useMemo(() => {
    const counts: Record<string, number> = {};
    scenarios.forEach(s => {
      const src = s.trafficDemand?.source || 'manual';
      counts[src] = (counts[src] || 0) + 1;
    });
    return counts;
  }, [scenarios]);

  const studyOptions = useMemo(
    () => Array.from(new Set(scenarios.map(s => s.studyId))).sort((a, b) => (studyNames[a] || a).localeCompare(studyNames[b] || b)),
    [scenarios, studyNames]
  );
  const statusOptions = useMemo(() => Array.from(new Set(scenarios.map(s => s.status))).sort(), [scenarios]);

  const visibleScenarios = useMemo(() => {
    let list = scenarios;
    if (studyFilter !== 'ALL') list = list.filter(s => s.studyId === studyFilter);
    if (sourceFilter !== 'ALL') list = list.filter(s => (s.trafficDemand?.source || 'manual') === sourceFilter);
    if (statusFilter !== 'ALL') list = list.filter(s => s.status === statusFilter);

    const sorted = [...list];
    switch (sortMode) {
      case 'newest':
        sorted.sort((a, b) => new Date(b.updatedAt).getTime() - new Date(a.updatedAt).getTime());
        break;
      case 'oldest':
        sorted.sort((a, b) => new Date(a.updatedAt).getTime() - new Date(b.updatedAt).getTime());
        break;
      case 'name':
        sorted.sort((a, b) => a.name.localeCompare(b.name));
        break;
      case 'status':
        sorted.sort((a, b) => a.status.localeCompare(b.status));
        break;
    }
    return sorted;
  }, [scenarios, studyFilter, sourceFilter, statusFilter, sortMode]);

  const dismissWarning = () => {
    setWarningDismissed(true);
    localStorage.setItem(WARNING_DISMISSED_KEY, '1');
  };
  const restoreWarning = () => {
    setWarningDismissed(false);
    localStorage.removeItem(WARNING_DISMISSED_KEY);
  };

  const handleAction = async (action: RowAction, s: Scenario) => {
    setOpenMenuId(null);
    switch (action) {
      case 'view':
        // Chưa có route chi tiết theo id (ScenariosPage giữ lựa chọn trong state cục bộ).
        navigate('/scenarios');
        break;
      case 'edit':
        // Chưa có điểm vào sửa từ bên ngoài ScenariosPage.
        alert(t('trafficDemand.notSupported'));
        break;
      case 'clone':
        try {
          await scenarioApi.cloneScenario(s.id);
          loadScenarios();
        } catch (e: any) {
          alert(e?.message || t('trafficDemand.cloneFailed'));
        }
        break;
      case 'freeze':
        try {
          await scenarioApi.freezeScenario(s.id);
          loadScenarios();
        } catch (e: any) {
          alert(e?.message || t('trafficDemand.freezeFailed'));
        }
        break;
      case 'delete':
        // scenarioApi chưa có DELETE /api/scenarios/:id.
        alert(t('trafficDemand.notSupported'));
        break;
    }
  };

  const sourceLabel = (src: string) => t(`trafficDemand.source.${src}`);
  const sourceShort = (src: string) => t(`trafficDemand.sourceShort.${src}`);

  return (
    <div className="fts-page">
      <ScenarioDataTabs />
      <PageHeader title={t('nav.scenariosTrafficDemand')} description={t('trafficDemand.description')} />

      <Panel title={t('trafficDemand.bySource')}>
        <StatRow>
          {SOURCES.map(src => (
            <Stat key={src} label={sourceLabel(src)} value={bySource[src] || 0} />
          ))}
        </StatRow>
      </Panel>

      {!warningDismissed && (
        <Alert tone="warning" title={t('trafficDemand.noteTitle')} onClose={dismissWarning}>
          {t('trafficDemand.noteBody')}
        </Alert>
      )}

      <Toolbar>
        <Select value={studyFilter} onChange={e => setStudyFilter(e.target.value)} size="sm">
          <option value="ALL">{t('trafficDemand.filter.study')}: {t('common.all')}</option>
          {studyOptions.map(id => <option key={id} value={id}>{studyNames[id] || id}</option>)}
        </Select>
        <Select value={sourceFilter} onChange={e => setSourceFilter(e.target.value)} size="sm">
          <option value="ALL">{t('trafficDemand.filter.source')}: {t('common.all')}</option>
          {SOURCES.map(src => <option key={src} value={src}>{sourceLabel(src)}</option>)}
        </Select>
        <Select value={statusFilter} onChange={e => setStatusFilter(e.target.value)} size="sm">
          <option value="ALL">{t('common.status')}: {t('common.all')}</option>
          {statusOptions.map(st => <option key={st} value={st}>{t(`status.${st}`)}</option>)}
        </Select>
        <Select value={sortMode} onChange={e => setSortMode(e.target.value as SortMode)} size="sm">
          <option value="newest">{t('trafficDemand.sort.newest')}</option>
          <option value="oldest">{t('trafficDemand.sort.oldest')}</option>
          <option value="name">{t('trafficDemand.sort.name')}</option>
          <option value="status">{t('trafficDemand.sort.status')}</option>
        </Select>
        <Toolbar.Spacer />
        <Checkbox label={t('common.includeArchived')} checked={includeArchived} onChange={e => setIncludeArchived(e.target.checked)} />
        {warningDismissed && (
          <Button variant="link" onClick={restoreWarning}>{t('trafficDemand.restoreNote')}</Button>
        )}
      </Toolbar>

      {error && <Alert tone="danger">{error}</Alert>}
      {loading ? (
        <LoadingState />
      ) : (
        <Panel flush>
          <DataTable
            rows={visibleScenarios}
            rowKey={s => s.id}
            emptyText={t('trafficDemand.empty')}
            columns={[
              { key: 'name', header: t('trafficDemand.col.scenario'), render: s => <span className="u-semibold">{s.name}</span>, wrap: true },
              { key: 'study', header: t('trafficDemand.col.study'), render: s => <span className="u-muted">{studyNames[s.studyId] || s.studyId}</span> },
              {
                key: 'source', header: t('trafficDemand.col.source'),
                render: s => {
                  const src = (s.trafficDemand?.source || 'manual') as Source;
                  return <span title={sourceLabel(src)}><StatusBadge tone="info" label={sourceShort(src)} /></span>;
                },
              },
              {
                key: 'params', header: t('trafficDemand.col.params'),
                render: s => <span className="u-mono u-sm u-muted sd-cell-truncate" title={paramsText(s, t)}>{paramsText(s, t)}</span>,
              },
              {
                key: 'updatedAt', header: t('common.updatedAt'),
                render: s => <span className="u-muted" title={formatDateTime(s.updatedAt, language)}>{relativeTime(s.updatedAt, t, language)}</span>,
              },
              { key: 'status', header: t('common.status'), render: s => <StatusBadge status={s.status} /> },
              {
                key: 'actions', header: '', width: 48, align: 'right',
                render: s => (
                  <span className="sd-menu-anchor">
                    <Button
                      variant="ghost" size="sm" iconOnly icon="fa-ellipsis-vertical"
                      aria-label={t('common.actions')}
                      onClick={e => {
                        const r = e.currentTarget.getBoundingClientRect();
                        setMenuPos({ top: r.bottom + 2, left: r.right });
                        setOpenMenuId(openMenuId === s.id ? null : s.id);
                      }}
                    />
                    {openMenuId === s.id && menuPos && (
                      <div ref={menuRef} className="sd-menu" role="menu" style={{ top: menuPos.top, left: menuPos.left }}>
                        {ROW_ACTIONS.map(action => (
                          <button
                            key={action}
                            type="button"
                            role="menuitem"
                            className={`sd-menu__item ${action === 'delete' ? 'is-danger' : ''}`.trim()}
                            onClick={() => handleAction(action, s)}
                          >
                            {t(`trafficDemand.action.${action}`)}
                          </button>
                        ))}
                      </div>
                    )}
                  </span>
                ),
              },
            ]}
          />
        </Panel>
      )}
    </div>
  );
};

export default TrafficDemandPage;
