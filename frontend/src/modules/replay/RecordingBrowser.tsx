import React, { useState, useEffect } from 'react';
import { ReplayRecordingSummary } from '../../types/replay';
import { replayApi } from '../../services/replayApi';
import { logger } from '../../utils/Logger';
import { useI18n } from '../../i18n';
import { formatDateTime } from '../../utils/format';
import { Input, Select, Button, StatusBadge, EmptyState, LoadingState, Alert } from '../../components/ui';

interface RecordingBrowserProps {
  selectedId: string | null;
  onSelect: (recordingId: string) => void;
  onLoad: (recordingId: string) => void;
}

export const RecordingBrowser: React.FC<RecordingBrowserProps> = ({
  selectedId,
  onSelect,
  onLoad
}) => {
  const { t, language } = useI18n();
  const [recordings, setRecordings] = useState<ReplayRecordingSummary[]>([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [sortBy, setSortBy] = useState<'newest' | 'oldest' | 'scenario'>('newest');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setLoading(true);
    replayApi.getRecordings()
      .then(data => {
        setRecordings(data);
        setError(null);
      })
      .catch(err => {
        logger.error('RecordingBrowser', 'Error fetching recordings', err);
        setError(t('replay.listError'));
      })
      .finally(() => {
        setLoading(false);
      });
  }, []);

  // Filter recordings
  const filtered = recordings.filter(r => {
    const q = searchQuery.toLowerCase();
    return (
      r.recordingId.toLowerCase().includes(q) ||
      (r.scenarioName || '').toLowerCase().includes(q) ||
      (r.scenarioFileName || '').toLowerCase().includes(q) ||
      (r.scenarioBaseName || '').toLowerCase().includes(q)
    );
  });

  // Sort recordings
  const sorted = [...filtered].sort((a, b) => {
    if (sortBy === 'newest') {
      return new Date(b.startedAt || 0).getTime() - new Date(a.startedAt || 0).getTime();
    } else if (sortBy === 'oldest') {
      return new Date(a.startedAt || 0).getTime() - new Date(b.startedAt || 0).getTime();
    } else {
      return (a.scenarioName || '').localeCompare(b.scenarioName || '');
    }
  });

  return (
    <div className="replay-browser">
      <div className="replay-browser__filters">
        <Input
          type="search"
          size="sm"
          placeholder={t('replay.searchPlaceholder')}
          value={searchQuery}
          onChange={e => setSearchQuery(e.target.value)}
        />
        <div className="u-flex">
          <span className="u-sm u-muted">{t('replay.sort')}</span>
          <Select size="sm" value={sortBy} onChange={e => setSortBy(e.target.value as any)}>
            <option value="newest">{t('replay.sort.newest')}</option>
            <option value="oldest">{t('replay.sort.oldest')}</option>
            <option value="scenario">{t('replay.sort.scenario')}</option>
          </Select>
        </div>
      </div>

      <div className="replay-browser__list">
        {loading && <LoadingState />}
        {error && <div className="u-p-4"><Alert tone="danger">{error}</Alert></div>}
        {!loading && !error && sorted.length === 0 && (
          <EmptyState compact title={t('replay.listEmpty')} />
        )}
        {!loading && !error && sorted.length > 0 && (
          <div className="ui-list">
            {sorted.map(r => {
              const isSelected = selectedId === r.recordingId;
              return (
                <button
                  key={r.recordingId}
                  type="button"
                  className={`ui-list__item ${isSelected ? 'is-selected' : ''}`.trim()}
                  onClick={() => onSelect(r.recordingId)}
                >
                  <div className="ui-list__title">
                    <span className="u-truncate">{r.scenarioName || t('replay.unnamedScenario')}</span>
                    <StatusBadge status={r.status || 'recording'} tone={r.status === 'stopped' ? 'success' : 'warning'} />
                  </div>
                  <div className="ui-list__meta">
                    <span className="u-mono u-truncate">{r.recordingId}</span>
                  </div>
                  <div className="ui-list__meta">
                    <span>{formatDateTime(r.startedAt, language) || t('common.notAvailable')}</span>
                  </div>
                  <div className="replay-browser__counts u-num">
                    <span><i className="fa-solid fa-plane" aria-hidden="true" />{r.sampleCount ?? 0} {t('replay.samples')}</span>
                    <span><i className="fa-solid fa-triangle-exclamation" aria-hidden="true" />{r.conflictCount ?? 0} {t('replay.conflicts')}</span>
                  </div>
                </button>
              );
            })}
          </div>
        )}
      </div>

      <div className="replay-browser__footer">
        <Button
          variant="primary"
          icon="fa-circle-play"
          block
          disabled={!selectedId}
          onClick={() => selectedId && onLoad(selectedId)}
        >
          {t('replay.load')}
        </Button>
      </div>
    </div>
  );
};
