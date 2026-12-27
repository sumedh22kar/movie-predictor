import axios from 'axios'

export const api = axios.create({
  baseURL: '/api',
  timeout: 15000,
})

export function formatMoney(amount) {
  if (!amount || amount <= 0) return '—'
  if (amount >= 1e9) return `$${(amount / 1e9).toFixed(2)}B`
  if (amount >= 1e6) return `$${(amount / 1e6).toFixed(1)}M`
  if (amount >= 1e3) return `$${(amount / 1e3).toFixed(0)}K`
  return `$${amount.toLocaleString()}`
}

export function formatNumber(n) {
  if (!n && n !== 0) return '—'
  if (n >= 1e6) return `${(n / 1e6).toFixed(1)}M`
  if (n >= 1e3) return `${(n / 1e3).toFixed(1)}K`
  return Number(n).toLocaleString()
}

export const VERDICT_STYLES = {
  Blockbuster: {
    bg: 'bg-emerald-50',
    border: 'border-emerald-200',
    text: 'text-emerald-800',
    dot: 'bg-emerald-600',
    hex: '#059669',
  },
  'Super Hit': {
    bg: 'bg-emerald-50',
    border: 'border-emerald-200',
    text: 'text-emerald-800',
    dot: 'bg-emerald-600',
    hex: '#059669',
  },
  Hit: {
    bg: 'bg-blue-50',
    border: 'border-blue-200',
    text: 'text-blue-800',
    dot: 'bg-blue-600',
    hex: '#2563eb',
  },
  Average: {
    bg: 'bg-amber-50',
    border: 'border-amber-200',
    text: 'text-amber-800',
    dot: 'bg-amber-600',
    hex: '#d97706',
  },
  Flop: {
    bg: 'bg-red-50',
    border: 'border-red-200',
    text: 'text-red-800',
    dot: 'bg-red-600',
    hex: '#dc2626',
  },
  Disaster: {
    bg: 'bg-red-100',
    border: 'border-red-300',
    text: 'text-red-900',
    dot: 'bg-red-700',
    hex: '#b91c1c',
  },
}

const POSTER_COLORS = {
  Action: 'bg-stone-800 text-stone-100',
  Adventure: 'bg-emerald-900 text-emerald-50',
  Animation: 'bg-indigo-900 text-indigo-50',
  Comedy: 'bg-amber-800 text-amber-50',
  Crime: 'bg-zinc-900 text-zinc-100',
  Drama: 'bg-slate-800 text-slate-100',
  Fantasy: 'bg-purple-900 text-purple-50',
  Horror: 'bg-neutral-900 text-red-100',
  Mystery: 'bg-slate-900 text-sky-100',
  Romance: 'bg-rose-900 text-rose-50',
  'Science Fiction': 'bg-sky-900 text-sky-50',
  Thriller: 'bg-zinc-800 text-zinc-100',
}

export function getGenreTone(genre) {
  return POSTER_COLORS[genre] || 'bg-neutral-800 text-neutral-100'
}

export const MONTHS = [
  'January', 'February', 'March', 'April', 'May', 'June',
  'July', 'August', 'September', 'October', 'November', 'December',
]
