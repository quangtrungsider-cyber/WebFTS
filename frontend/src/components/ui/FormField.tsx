import React from 'react';

export interface FormFieldProps {
  label?: React.ReactNode;
  htmlFor?: string;
  required?: boolean;
  hint?: React.ReactNode;
  error?: React.ReactNode;
  inline?: boolean;
  className?: string;
  children: React.ReactNode;
}

export const FormField: React.FC<FormFieldProps> = ({ label, htmlFor, required, hint, error, inline, className, children }) => (
  <div className={`ui-field ${inline ? 'ui-field--inline' : ''} ${className || ''}`.trim()}>
    {label && (
      <label className="ui-field__label" htmlFor={htmlFor}>
        {label}
        {required && <span className="is-required" aria-hidden="true">*</span>}
      </label>
    )}
    {children}
    {hint && !error && <div className="ui-field__hint">{hint}</div>}
    {error && <div className="ui-field__error">{error}</div>}
  </div>
);

type Size = 'md' | 'sm';

export interface InputProps extends Omit<React.InputHTMLAttributes<HTMLInputElement>, 'size'> {
  size?: Size;
  mono?: boolean;
}

export const Input = React.forwardRef<HTMLInputElement, InputProps>(({ size = 'md', mono, className, ...rest }, ref) => (
  <input
    ref={ref}
    className={`ui-input ${size === 'sm' ? 'ui-input--sm' : ''} ${mono ? 'ui-input--mono' : ''} ${className || ''}`.trim()}
    {...rest}
  />
));
Input.displayName = 'Input';

export interface SelectProps extends Omit<React.SelectHTMLAttributes<HTMLSelectElement>, 'size'> {
  size?: Size;
}

export const Select = React.forwardRef<HTMLSelectElement, SelectProps>(({ size = 'md', className, children, ...rest }, ref) => (
  <select ref={ref} className={`ui-select ${size === 'sm' ? 'ui-select--sm' : ''} ${className || ''}`.trim()} {...rest}>
    {children}
  </select>
));
Select.displayName = 'Select';

export const Textarea = React.forwardRef<HTMLTextAreaElement, React.TextareaHTMLAttributes<HTMLTextAreaElement>>(
  ({ className, ...rest }, ref) => <textarea ref={ref} className={`ui-textarea ${className || ''}`.trim()} {...rest} />,
);
Textarea.displayName = 'Textarea';

export interface CheckboxProps extends Omit<React.InputHTMLAttributes<HTMLInputElement>, 'type'> {
  label: React.ReactNode;
}

export const Checkbox: React.FC<CheckboxProps> = ({ label, className, ...rest }) => (
  <label className={`ui-checkbox ${className || ''}`.trim()}>
    <input type="checkbox" {...rest} />
    <span>{label}</span>
  </label>
);

/** Lưới form 2 (hoặc 3) cột; phần tử con thêm lớp `is-span-2` để chiếm hai cột. */
export const FormGrid: React.FC<{ columns?: 2 | 3; className?: string; children: React.ReactNode }> = ({ columns = 2, className, children }) => (
  <div className={`ui-form-grid ${columns === 3 ? 'ui-form-grid--3' : ''} ${className || ''}`.trim()}>{children}</div>
);

export const FormActions: React.FC<{ className?: string; children: React.ReactNode }> = ({ className, children }) => (
  <div className={`ui-form-actions ${className || ''}`.trim()}>{children}</div>
);

export default FormField;
