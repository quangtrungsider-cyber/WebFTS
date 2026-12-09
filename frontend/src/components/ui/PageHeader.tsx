import React from 'react';

export interface PageHeaderProps {
  title: React.ReactNode;
  /** Mô tả một dòng: trang này làm gì. */
  description?: React.ReactNode;
  actions?: React.ReactNode;
  className?: string;
}

export const PageHeader: React.FC<PageHeaderProps> = ({ title, description, actions, className }) => (
  <header className={`ui-page-header ${className || ''}`.trim()}>
    <div className="u-grow">
      <h1 className="ui-page-header__title">{title}</h1>
      {description && <p className="ui-page-header__desc">{description}</p>}
    </div>
    {actions && <div className="ui-page-header__actions">{actions}</div>}
  </header>
);

export default PageHeader;
