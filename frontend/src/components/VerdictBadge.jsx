import React from 'react'
import { VERDICT_STYLES } from '../lib/api'

export default function VerdictBadge({ verdict, size = 'sm' }) {
  const label = verdict || 'Unknown'
  const s = VERDICT_STYLES[label] || {
    bg: 'bg-neutral-100',
    border: 'border-neutral-200',
    text: 'text-neutral-700',
    dot: 'bg-neutral-500',
  }
  const pad = size === 'lg' ? 'px-3 py-1 text-sm font-semibold' : 'px-2 py-0.5 text-xs font-medium'
  return (
    <span className={`inline-flex items-center rounded border ${s.bg} ${s.border} ${s.text} ${pad}`}>
      {label}
    </span>
  )
}
