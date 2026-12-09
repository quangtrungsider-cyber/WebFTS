import React, { useState, useEffect } from 'react';
import { evidenceApi } from '../services/evidenceApi';
import { EvidencePackage } from '../types/models';
import { useI18n } from '../i18n';
import { formatDate } from '../utils/format';
import { PageHeader, Panel, StatusBadge, EmptyState, LoadingState, Button, DefinitionList } from '../components/ui';

/** Trạng thái gói ("In Review") thành khóa status.in_review; StatusBadge tự hạ chữ thường. */
const statusKey = (status: string) => status.replace(/\s+/g, '_');

const EvidencePage = () => {
  const { t, language } = useI18n();
  const [packages, setPackages] = useState<EvidencePackage[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedId, setSelectedId] = useState<EvidencePackage['id'] | null>(null);

  useEffect(() => {
    evidenceApi.getEvidencePackages().then(data => {
      setPackages(data);
      setLoading(false);
    });
  }, []);

  const selected = packages.find(p => p.id === selectedId) || null;

  return (
    <div className="fts-page">
      <PageHeader
        title={t('evidence.title')}
        description={t('evidence.description')}
        actions={(
          <Button variant="primary" icon="fa-plus" disabled title={t('evidence.generateUnavailable')}>
            {t('evidence.generate')}
          </Button>
        )}
      />

      <div className="ui-split">
        <Panel title={t('evidence.packages')} flush fill>
          {loading && <LoadingState />}
          {!loading && packages.length === 0 && <EmptyState compact title={t('evidence.empty')} />}
          {!loading && packages.length > 0 && (
            <div className="ui-list">
              {packages.map(pkg => (
                <button
                  key={pkg.id}
                  type="button"
                  className={`ui-list__item ${pkg.id === selectedId ? 'is-selected' : ''}`.trim()}
                  onClick={() => setSelectedId(pkg.id)}
                >
                  <div className="ui-list__title">
                    <span className="u-truncate">{pkg.title}</span>
                    <StatusBadge status={statusKey(pkg.status)} />
                  </div>
                  <div className="ui-list__meta">
                    <span>{pkg.type}</span>
                    <span>{formatDate(pkg.date, language)} · {pkg.author}</span>
                  </div>
                </button>
              ))}
            </div>
          )}
        </Panel>

        <Panel title={selected ? selected.title : t('common.details')} fill>
          {!selected ? (
            <EmptyState title={t('common.selectToView')} />
          ) : (
            <DefinitionList
              items={[
                { label: t('evidence.detail.title'), value: selected.title, span2: true },
                { label: t('common.type'), value: selected.type },
                { label: t('common.status'), value: <StatusBadge status={statusKey(selected.status)} /> },
                { label: t('common.owner'), value: selected.author },
                { label: t('evidence.detail.date'), value: formatDate(selected.date, language) },
                { label: t('common.description'), value: selected.description, span2: true },
              ]}
            />
          )}
        </Panel>
      </div>
    </div>
  );
};

export default EvidencePage;
