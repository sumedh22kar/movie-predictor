import React from 'react'

export default function LoadingSpinner({ text = 'Loading...' }) {
  return (
    <div className="flex flex-col items-center justify-center gap-3 py-20 text-neutral-500">
      <div className="h-7 w-7 animate-spin rounded-full border-2 border-neutral-300 border-t-neutral-900" />
      <p className="text-sm">{text}</p>
    </div>
  )
}
