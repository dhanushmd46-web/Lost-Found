export const ITEM_CATEGORIES = [
  'Electronics',
  'Wallets and purses',
  'Documents',
  'Bags',
  'Clothing',
  'Jewellery',
  'Keys',
  'Accessories',
  'Other',
];

export const ITEM_STATUSES = ['Active', 'Matched', 'Resolved', 'Closed'];

export const ADMIN_RESERVED_USERNAME = 'DavidSamson';

export function formatDate(value) {
  if (!value) return '—';
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return String(value);
  return d.toLocaleDateString(undefined, {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
  });
}

export function formatDateTime(value) {
  if (!value) return '—';
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return String(value);
  return d.toLocaleString(undefined, {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export function resolveImageUrl(imagePath) {
  if (!imagePath) return null;
  if (imagePath.startsWith('http://') || imagePath.startsWith('https://')) {
    return imagePath;
  }
  const base = (import.meta.env.VITE_API_BASE_URL || '')
    .trim()
    .replace(/\/+$/, '')
    .replace(/\/api$/i, '');
  return `${base}${imagePath}`;
}

export function extractErrorMessage(err, fallback = 'Something went wrong. Please try again.') {
  const detail = err?.response?.data?.detail;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail) && detail.length > 0) {
    return detail.map((d) => d.msg || JSON.stringify(d)).join('; ');
  }
  const errors = err?.response?.data?.errors;
  if (Array.isArray(errors) && errors.length > 0) {
    return errors.map((e) => e.msg || JSON.stringify(e)).join('; ');
  }
  return err?.message || fallback;
}
