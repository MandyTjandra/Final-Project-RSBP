export function formatIDR(value) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) {
    return '-';
  }
  return new Intl.NumberFormat('id-ID', {
    style: 'currency',
    currency: 'IDR',
    maximumFractionDigits: 0,
  }).format(Number(value));
}

export function formatIDRCompact(value) {
  const num = Number(value);
  if (Number.isNaN(num)) return '-';
  if (num >= 1_000_000_000_000) {
    return `Rp ${(num / 1_000_000_000_000).toFixed(2)} T`;
  }
  if (num >= 1_000_000_000) {
    return `Rp ${(num / 1_000_000_000).toFixed(2)} M`;
  }
  if (num >= 1_000_000) {
    return `Rp ${(num / 1_000_000).toFixed(1)} Jt`;
  }
  return formatIDR(num);
}

export function isCurrencyColumn(colName) {
  const lower = String(colName).toLowerCase();
  return (
    lower.includes('nilai') ||
    lower.includes('penawaran') ||
    lower.includes('pagu') ||
    lower.includes('hps') ||
    lower.includes('subkon') ||
    lower.includes('kontrak')
  ) && !lower.includes('persen') && !lower.includes('persentase') && !lower.includes('selisih') && !lower.includes('count') && !lower.includes('total_penawaran') && !lower.includes('jumlah');
}

export function formatCellValue(colName, val) {
  if (val === null || val === undefined) return '-';
  if (typeof val === 'boolean') return val ? 'Ya' : 'Tidak';
  if (Array.isArray(val)) return val;
  if (typeof val === 'number' && isCurrencyColumn(colName)) {
    return formatIDR(val);
  }
  if (typeof val === 'number' && String(colName).toLowerCase().includes('persen')) {
    return `${val}%`;
  }
  return String(val);
}
