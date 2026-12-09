import React, { useState, useEffect } from 'react';
import { gateApi } from '../services/gateApi';
import { MaturityGate } from '../types/models';
import { useI18n } from '../i18n';
import { formatDate } from '../utils/format';
import { PageHeader, Panel, DataTable, StatusBadge } from '../components/ui';

/** Trạng thái cổng ("In Progress") thành khóa status.in_progress. */
const statusKey = (status: string) => status.replace(/\s+/g, '_');

const MaturityGatePage = () => {
  const { t, language } = useI18n();
  const [gates, setGates] = useState<MaturityGate[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    gateApi.getMaturityGates().then(data => {
      setGates(data);
      setLoading(false);
    });
  }, []);

  return (
    <div className="fts-page">
      <PageHeader title={t('maturity.title')} description={t('maturity.description')} />

      <Panel title={t('maturity.gates')} flush>
        <DataTable
          rows={gates}
          rowKey={g => g.id}
          loading={loading}
          emptyText={t('maturity.empty')}
          columns={[
            { key: 'name', header: t('maturity.col.gate'), render: g => <span className="u-semibold">{g.name}</span>, wrap: true },
            { key: 'status', header: t('common.status'), render: g => <StatusBadge status={statusKey(g.status)} /> },
            { key: 'date', header: t('maturity.col.date'), render: g => formatDate(g.date, language) },
            { key: 'reviewers', header: t('maturity.col.reviewers'), render: g => g.reviewers.join(', ') || <span className="u-faint">—</span>, wrap: true },
            { key: 'criteria', header: t('maturity.col.criteria'), render: g => g.criteria.length, align: 'right' },
          ]}
        />
      </Panel>
    </div>
  );
};

export default MaturityGatePage;
