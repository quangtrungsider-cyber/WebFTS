/** Định dạng ngày giờ / số cho giao diện nền tảng. */

const LOCALE: Record<string, string> = { vi: 'vi-VN', en: 'en-GB' };

export const formatDateTime = (iso?: string | null, lang: string = 'vi'): string => {
  if (!iso) return '';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return String(iso);
  return d.toLocaleString(LOCALE[lang] || LOCALE.vi, {
    year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit',
  });
};

export const formatDate = (iso?: string | null, lang: string = 'vi'): string => {
  if (!iso) return '';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return String(iso);
  return d.toLocaleDateString(LOCALE[lang] || LOCALE.vi, { year: 'numeric', month: '2-digit', day: '2-digit' });
};

export const formatNumber = (n?: number | null, lang: string = 'vi', digits = 0): string => {
  if (n === null || n === undefined || Number.isNaN(n)) return '—';
  return n.toLocaleString(LOCALE[lang] || LOCALE.vi, { maximumFractionDigits: digits, minimumFractionDigits: digits });
};
