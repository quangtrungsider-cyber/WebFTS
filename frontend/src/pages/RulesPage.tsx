import React, { useEffect, useState } from 'react';
import { rulesApi } from '../services/rulesApi';
import { SeparationRule } from '../types/models';
import { useI18n } from '../i18n';
import ScenarioDataTabs from '../components/ScenarioDataTabs';
import { PageHeader, Panel, DataTable, StatusBadge, Alert, LoadingState } from '../components/ui';
import '../styles/pages/scenario-data.css';

function clauseText(rule: SeparationRule, alwaysLabel: string): string {
  if (rule.clauses.length === 0) return alwaysLabel;
  const parts = rule.clauses.map(c =>
    c.right_field
      ? `${c.left_field} ${c.op} prev.${c.right_field}`
      : `${c.left_field} ${c.op} ${JSON.stringify(c.right_value)}`
  );
  return parts.join(` ${rule.join} `);
}

const RulesPage = () => {
  const { t } = useI18n();
  const [rules, setRules] = useState<SeparationRule[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    rulesApi.list()
      .then(setRules)
      .catch(e => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="fts-page">
      <ScenarioDataTabs />
      <PageHeader title={t('nav.scenariosRules')} description={t('rules.description')} />

      <Alert tone="info" title={t('rules.readOnlyTitle')}>
        {t('rules.readOnlyBody')} <code className="u-mono">{'seasonal_plan_parser -> route_resolver -> separation_rules -> flightplan_scenario_builder'}</code>. {t('rules.readOnlyNote')}
      </Alert>

      {error && <Alert tone="danger">{error}</Alert>}
      {loading ? (
        <LoadingState />
      ) : (
        <Panel flush>
          <DataTable
            rows={rules}
            rowKey={r => r.name}
            emptyText={t('rules.empty')}
            columns={[
              { key: 'idx', header: '#', render: (_r, i) => <span className="u-muted">{i + 1}</span>, align: 'right', width: 48 },
              { key: 'name', header: t('rules.col.name'), render: r => <span className="u-semibold">{r.name}</span> },
              {
                key: 'movement', header: t('rules.col.movement'),
                render: r => <StatusBadge tone={r.movement === 'dep' ? 'info' : 'success'} label={r.movement === 'dep' ? t('rules.movementDep') : t('rules.movementArr')} />,
              },
              { key: 'minutes', header: t('rules.col.minutes'), render: r => <span className="u-num">{r.minutes}</span>, align: 'right' },
              { key: 'clauses', header: t('rules.col.clauses'), render: r => <span className="u-mono u-sm u-muted">{clauseText(r, t('rules.alwaysMatch'))}</span>, wrap: true },
              {
                key: 'active', header: t('common.status'),
                render: r => <StatusBadge tone={r.active ? 'success' : 'neutral'} label={r.active ? t('rules.active') : t('rules.inactive')} dot />,
              },
            ]}
          />
        </Panel>
      )}
    </div>
  );
};

export default RulesPage;
