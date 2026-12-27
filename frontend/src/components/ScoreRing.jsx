import React from 'react'

/**
 * TMDB-style circular percentage score gauge ring.
 */
export default function ScoreRing({ value = 0, size = 38, dark = true, title = 'Score' }) {
  const pct = Math.max(0, Math.min(100, Math.round(Number(value) || 0)))
  const stroke = size >= 52 ? 4 : 3
  const r = (size - stroke * 2 - 2) / 2
  const circumference = 2 * Math.PI * r
  const dashOffset = circumference - (pct / 100) * circumference

  let color = '#21d07a'
  let track = '#204529'
  if (pct === 0) {
    color = '#666666'
    track = '#333333'
  } else if (pct < 45) {
    color = '#db2360'
    track = '#571435'
  } else if (pct < 70) {
    color = '#d2d531'
    track = '#423d0f'
  }

  return (
    <div
      title={`${title}: ${pct}%`}
      style={{ width: size, height: size }}
      className={`relative inline-flex shrink-0 items-center justify-center rounded-full ${
        dark ? 'bg-[#081c22] text-white shadow-md ring-2 ring-[#081c22]' : 'bg-[#081c22] text-white'
      }`}
    >
      <svg width={size} height={size} className="-rotate-90">
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="transparent"
          stroke={track}
          strokeWidth={stroke}
        />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="transparent"
          stroke={color}
          strokeWidth={stroke}
          strokeDasharray={circumference}
          strokeDashoffset={dashOffset}
          strokeLinecap="round"
        />
      </svg>
      <span
        className={`absolute font-bold leading-none ${
          size >= 56 ? 'text-base' : size >= 44 ? 'text-xs' : 'text-[10px]'
        }`}
      >
        {pct > 0 ? pct : 'NR'}
        {pct > 0 && <sup className="ml-[0.5px] text-[6px] opacity-85">%</sup>}
      </span>
    </div>
  )
}
