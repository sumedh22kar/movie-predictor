import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, formatMoney } from '../lib/api'
import LoadingSpinner from '../components/LoadingSpinner'

export default function GenresPage() {
  const [genres, setGenres] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api
      .get('/genres/')
      .then((res) => setGenres(res.data || []))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <LoadingSpinner />

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-neutral-950">Genres</h1>
        <p className="mt-1 text-sm text-neutral-500">
          Box-office averages and hit rates across every genre in the catalog.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {genres.map((g) => (
          <Link
            key={g.id}
            to={`/movies?genre=${encodeURIComponent(g.g_name)}`}
            className="tmdb-card block p-5"
          >
            <div className="flex items-center justify-between">
              <h2 className="text-base font-bold text-neutral-950">{g.g_name}</h2>
              <span className="text-xs text-neutral-500">{g.movie_count} movies</span>
            </div>

            <div className="mt-3 grid grid-cols-2 gap-3 text-xs">
              <div>
                <p className="text-neutral-500">Avg Budget</p>
                <p className="font-semibold text-neutral-900">{formatMoney(g.avg_budget)}</p>
              </div>
              <div>
                <p className="text-neutral-500">Avg Revenue</p>
                <p className="font-semibold text-neutral-900">{formatMoney(g.avg_revenue)}</p>
              </div>
            </div>

            <div className="mt-4">
              <div className="mb-1 flex justify-between text-xs">
                <span className="text-neutral-500">Hit Rate</span>
                <span className="font-semibold text-neutral-900">{Number(g.hit_rate || 0).toFixed(1)}%</span>
              </div>
              <div className="h-1.5 w-full overflow-hidden rounded-full bg-neutral-200">
                <div
                  className="h-full rounded-full bg-gradient-to-r from-[#01b4e4] to-[#1ed5a9]"
                  style={{ width: `${Math.min(100, Number(g.hit_rate || 0))}%` }}
                />
              </div>
            </div>
          </Link>
        ))}
      </div>
    </div>
  )
}
