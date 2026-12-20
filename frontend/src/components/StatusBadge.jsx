export default function StatusBadge({ value }) {
  const normalized = String(value || '').toLowerCase();
  let cls = 'badge badge-slate';
  if (['active', 'suggested', 'user'].includes(normalized)) cls = 'badge badge-blue';
  else if (['resolved', 'approved', 'strong potential match', 'active-account'].includes(normalized))
    cls = 'badge badge-green';
  else if (['matched', 'interested', 'claimed', 'possible match', 'pending'].includes(normalized))
    cls = 'badge badge-amber';
  else if (['rejected', 'suspended', 'low similarity'].includes(normalized)) cls = 'badge badge-red';
  else if (normalized === 'admin') cls = 'badge badge-indigo';

  return <span className={cls}>{value}</span>;
}
