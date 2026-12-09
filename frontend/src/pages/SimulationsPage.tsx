import React from 'react';
import { useNavigate } from 'react-router-dom';
import { useI18n } from '../i18n';
import { PageHeader, Panel, EmptyState, Button } from '../components/ui';

const SimulationsPage = () => {
  const navigate = useNavigate();
  const { t } = useI18n();

  const handleLiveConsoleClick = () => {
    navigate('/simulations/live');
  };

  return (
    <div className="fts-page">
      <PageHeader
        title={t('simulations.title')}
        description={t('simulations.description')}
        actions={(
          <Button variant="primary" icon="fa-satellite-dish" onClick={handleLiveConsoleClick}>
            {t('simulations.openLive')}
          </Button>
        )}
      />

      <Panel title={t('simulations.queue')}>
        <EmptyState
          title={t('simulations.queueEmpty')}
          action={<Button onClick={handleLiveConsoleClick}>{t('simulations.openLive')}</Button>}
        />
      </Panel>
    </div>
  );
};

export default SimulationsPage;
