import React from 'react';

export type ButtonVariant = 'default' | 'primary' | 'ghost' | 'danger' | 'link';

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: 'md' | 'sm';
  /** Lớp FontAwesome không kèm tiền tố, ví dụ "fa-plus". */
  icon?: string;
  /** Chỉ icon, không chữ (cần `title` hoặc `aria-label`). */
  iconOnly?: boolean;
  active?: boolean;
  block?: boolean;
  loading?: boolean;
}

export const Button: React.FC<ButtonProps> = ({
  variant = 'default',
  size = 'md',
  icon,
  iconOnly,
  active,
  block,
  loading,
  className,
  children,
  disabled,
  type = 'button',
  ...rest
}) => {
  const classes = [
    'ui-btn',
    variant !== 'default' ? `ui-btn--${variant}` : '',
    size === 'sm' ? 'ui-btn--sm' : '',
    iconOnly ? 'ui-btn--icon' : '',
    active ? 'ui-btn--active' : '',
    block ? 'ui-btn--block' : '',
    className || '',
  ].filter(Boolean).join(' ');

  return (
    <button type={type} className={classes} disabled={disabled || loading} {...rest}>
      {loading ? <span className="ui-spinner" aria-hidden="true" /> : icon ? <i className={`fa-solid ${icon}`} aria-hidden="true" /> : null}
      {!iconOnly && children}
    </button>
  );
};

export default Button;
