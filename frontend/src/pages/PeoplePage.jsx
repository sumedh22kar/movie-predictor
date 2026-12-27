import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { ChevronLeft, ChevronRight, Search } from 'lucide-react'
import { api, formatNumber } from '../lib/api'
import LoadingSpinner from '../components/LoadingSpinner'

export default function PeoplePage({ type = 'actors' }) {
  const isActor = type === 'actors'
  const endpoint = isActor ? '/actors/' : '/directors/'
  const nameKey = isActor ? 's_name' : 'd_name'

  const [items, setItems] = useState([])
  const [count, setCount] = useState(0)
  const [page, setPage] = useState(1)
  const [q, setQ] = useState('')
  const [ordering, setOrdering] = useState('movies')
  const [loading, setLoading] = useState(true)
  const [brokenImgs, setBrokenImgs] = useState({})
  const pageSize = 15

  useEffect(() => {
    setPage(1)
  }, [type, q, ordering])

  useEffect(() => {
    setLoading(true)
    api
      .get(endpoint, { params: { page, page_size: pageSize, q: q.trim(), ordering } })
      .then((res) => {
        setItems(res.data.results || [])
        setCount(res.data.count || 0)
      })
      .finally(() => setLoading(false))
  }, [endpoint, page, q, ordering])

  const totalPages = Math.max(1, Math.ceil(count / pageSize))

  return (
    <div className="mx-auto max-w-7xl space-y-6 px-4 py-8 sm:px-6 lg:px-8">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <h1 className="text-2xl font-bold text-neutral-950">
            {isActor ? 'Popular People' : 'Directors'}
          </h1>
          <p className="text-sm text-neutral-500">
            {count.toLocaleString()} {isActor ? 'actors' : 'directors'}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 sm:flex-nowrap">
          <div className="relative h-10 shrink-0">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-neutral-400" />
            <input
              type="search"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder={`Search ${isActor ? 'actors' : 'directors'}...`}
              className="h-10 w-52 rounded-full border border-neutral-300 bg-white pl-9 pr-4 text-sm text-neutral-900 placeholder-neutral-400 focus:border-[#01b4e4] focus:outline-none"
            />
          </div>
          <select
            value={ordering}
            onChange={(e) => setOrdering(e.target.value)}
            className="h-10 shrink-0 whitespace-nowrap rounded-full border border-neutral-300 bg-white px-4 text-sm font-medium text-neutral-800 focus:border-[#01b4e4] focus:outline-none"
          >
            <option value="movies">Most Movies</option>
            <option value="roi">Highest Avg ROI</option>
            {isActor && <option value="followers">Most Followers</option>}
          </select>
        </div>
      </div>

      {loading ? (
        <LoadingSpinner />
      ) : (
        <>
          {/* TMDB-style vertical 3:4 portrait cards so faces frame naturally */}
          <div className="grid grid-cols-2 gap-5 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5">
            {items.map((person) => {
              const name = person[nameKey] || 'Unknown'
              const hasImg = person.image_url && !brokenImgs[person.id]
              return (
                <Link key={person.id} to={`/${type}/${person.id}`} className="tmdb-card group flex flex-col overflow-hidden">
                  <div className="aspect-[3/4] w-full overflow-hidden bg-neutral-100">
                    {hasImg ? (
                      <img
                        src={person.image_url}
                        alt={name}
                        loading="lazy"
                        onError={() => setBrokenImgs((p) => ({ ...p, [person.id]: true }))}
                        className="h-full w-full object-cover object-[center_18%] transition-transform duration-200 group-hover:scale-[1.02]"
                      />
                    ) : (
                      <div className="flex h-full w-full items-center justify-center bg-gradient-to-br from-neutral-200 to-neutral-100">
                        <span className="text-5xl font-bold text-neutral-400">
                          {name.slice(0, 1).toUpperCase()}
                        </span>
                      </div>
                    )}
                  </div>
                  <div className="p-3">
                    <h3 className="line-clamp-1 text-sm font-bold text-neutral-900 group-hover:text-[#01b4e4]">
                      {name}
                    </h3>
                    <p className="mt-0.5 text-xs text-neutral-500">
                      {person.movie_count} films · {Number(person.avg_movie_roi || 0).toFixed(1)}x ROI
                    </p>
                    {isActor && person.insta_followers > 0 && (
                      <p className="mt-0.5 text-[11px] text-neutral-400">
                        {formatNumber(person.insta_followers)} followers
                      </p>
                    )}
                  </div>
                </Link>
              )
            })}
          </div>

          {totalPages > 1 && (
            <div className="flex items-center justify-center gap-3 pt-4">
              <button
                type="button"
                disabled={page <= 1}
                onClick={() => setPage((p) => p - 1)}
                className="inline-flex h-10 items-center gap-1 rounded-full border border-neutral-300 bg-white px-4 text-sm font-semibold text-neutral-700 disabled:opacity-40"
              >
                <ChevronLeft className="h-4 w-4" /> Previous
              </button>
              <span className="text-sm text-neutral-600">
                Page <strong className="text-neutral-900">{page}</strong> of {totalPages}
              </span>
              <button
                type="button"
                disabled={page >= totalPages}
                onClick={() => setPage((p) => p + 1)}
                className="inline-flex h-10 items-center gap-1 rounded-full border border-neutral-300 bg-white px-4 text-sm font-semibold text-neutral-700 disabled:opacity-40"
              >
                Next <ChevronRight className="h-4 w-4" />
              </button>
            </div>
          )}
        </>
      )}
    </div>
  )
}
