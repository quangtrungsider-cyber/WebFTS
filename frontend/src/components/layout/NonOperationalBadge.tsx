import React from 'react';
import { useI18n } from '../../i18n';

/** Nhãn cố định góc màn hình: nền tảng hỗ trợ ra quyết định, không dùng cho khai thác. */
const NonOperationalBadge = () => {
  const { t } = useI18n();
  return (
    <div className="ui-toast">
      <span className="ui-badge ui-badge--warning">{t('header.nonOperational')}</span>
    </div>
  );
};

export default NonOperationalBadge;
