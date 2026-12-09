import React from 'react';
import { useI18n } from '../i18n';
import ScenarioDataTabs from './ScenarioDataTabs';
import { PageHeader, Panel, EmptyState } from './ui';
import '../styles/pages/scenario-data.css';

interface Props {
  title: string;
  /** Giữ để tương thích với nơi gọi; PageHeader không hiển thị icon. */
  icon?: string;
  description: string;
  plannedContent: string[];
}

/** Trang "chưa xây dựng" cho một mục dữ liệu kịch bản: nêu rõ trang sẽ quản lý gì
 * khi hoàn thành, thay cho một trang trống. */
const ComingSoonPage: React.FC<Props> = ({ title, description, plannedContent }) => {
  const { t } = useI18n();
  return (
    <div className="fts-page">
      <ScenarioDataTabs />
      <PageHeader title={title} description={description} />
      <Panel>
        <EmptyState
          title={t('comingSoon.title')}
          description={plannedContent.length > 0 ? t('comingSoon.planned') : undefined}
        />
        {plannedContent.length > 0 && (
          <ul className="sd-plain-list">
            {plannedContent.map((line, i) => <li key={i}>{line}</li>)}
          </ul>
        )}
      </Panel>
    </div>
  );
};

export default ComingSoonPage;
