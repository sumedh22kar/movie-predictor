import React, { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { ChevronDown, ChevronLeft, ChevronRight, ChevronUp } from 'lucide-react'
import { api } from '../lib/api'
import LoadingSpinner from '../components/LoadingSpinner'
import MovieCard from '../components/MovieCard'

export default function MoviesPage() {
  const [searchParams, setSearchParams] = useSearchParams()
  const [movies, setMovies] = useState([])
  const [count, setCount] = useState(0)
  const [genres, setGenres] = useState([])
  const [loading, setLoading] = useState(true)
  const [sortOpen, setSortOpen] = useState(true)
  const [filterOpen, setFilterOpen] = useState(true)

  const q = searchParams.get('q') || ''
  const genre = searchParams.get('genre') || ''
  const verdict = searchParams.get('verdict') || ''
  const source = searchParams.get('source') || ''
  const language = searchParams.get('language') || ''
  const ordering = searchParams.get('ordering') || 'year_desc'
  const page = Number(searchParams.get('page') || 1)
  const pageSize = 20

  const [localQ, setLocalQ] = useState(q)
  useEffect(() => {
    setLocalQ(q)
  }, [q])

  useEffect(() => {
    api.get('/genres/').then((res) => setGenres(res.data || []))
  }, [])

  useEffect(() => {
    setLoading(true)
    const params = { page, page_size: pageSize, ordering }
    if (q) params.q = q
    if (genre) params.genre = genre
    if (verdict) params.verdict = verdict
    if (source) params.source = source
    if (language) params.language = language

    api
      .get('/movies/', { params })
      .then((res) => {
        setMovies(res.data.results || [])
        setCount(res.data.count || 0)
      })
      .finally(() => setLoading(false))
  }, [q, genre, verdict, source, language, ordering, page])

  const updateParam = (key, value) => {
    const next = new URLSearchParams(searchParams)
    if (value) next.set(key, value)
    else next.delete(key)
    if (key !== 'page') next.delete('page')
    setSearchParams(next)
  }

  const resetFilters = () => {
    setLocalQ('')
    setSearchParams({})
  }

  const handleKeywordSearch = (e) => {
    e.preventDefault()
    updateParam('q', localQ.trim())
  }

  const totalPages = Math.max(1, Math.ceil(count / pageSize))
  const hasFilters = Boolean(q || genre || verdict || source || language || ordering !== 'year_desc')

  const getPageNumbers = () => {
    const pages = []
    const start = Math.max(1, page - 2)
    const end = Math.min(totalPages, page + 2)
    if (start > 1) {
      pages.push(1)
      if (start > 2) pages.push('...')
    }
    for (let i = start; i <= end; i += 1) pages.push(i)
    if (end < totalPages) {
      if (end < totalPages - 1) pages.push('...')
      pages.push(totalPages)
    }
    return pages
  }

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      <div className="mb-6 flex flex-wrap items-baseline justify-between gap-2">
        <h1 className="text-2xl font-bold text-neutral-950">
          {source === 'upcoming'
            ? 'Upcoming 2027 Movies'
            : language === 'indian'
            ? 'Indian Cinema'
            : genre
            ? `${genre} Movies`
            : q
            ? `Search: "${q}"`
            : 'Popular Movies'}
        </h1>
        <span className="text-sm text-neutral-500">{count.toLocaleString()} results</span>
      </div>

      {/* Iconic TMDB 2-column layout: Left sticky filter sidebar + Right vertical poster grid */}
      <div className="flex flex-col gap-7 lg:flex-row lg:items-start">
        {/* Sidebar */}
        <aside className="w-full shrink-0 space-y-4 lg:sticky lg:top-20 lg:w-[260px]">
          {/* Sort Panel */}
          <div className="panel overflow-hidden">
            <button
              type="button"
              onClick={() => setSortOpen((v) => !v)}
              className="flex w-full items-center justify-between px-4 py-3.5 text-left text-sm font-bold text-neutral-900"
            >
              <span>Sort</span>
              {sortOpen ? <ChevronUp className="h-4 w-4 text-neutral-500" /> : <ChevronDown className="h-4 w-4 text-neutral-500" />}
            </button>
            {sortOpen && (
              <div className="border-t border-neutral-200 px-4 py-3.5">
                <label className="mb-2 block text-xs font-medium text-neutral-500">
                  Sort Results By
                </label>
                <select
                  value={ordering}
                  onChange={(e) => updateParam('ordering', e.target.value)}
                  className="h-9 w-full rounded border border-neutral-300 bg-neutral-100 px-2.5 text-xs font-medium text-neutral-800 focus:border-[#01b4e4] focus:bg-white focus:outline-none"
                >
                  <option value="year_desc">Release Date (Newest First)</option>
                  <option value="year_asc">Release Date (Oldest First)</option>
                  <option value="popularity">Popularity Descending</option>
                  <option value="score">ML Score Descending</option>
                  <option value="rating">User Rating Descending</option>
                  <option value="roi">ROI Descending</option>
                  <option value="revenue">Revenue Descending</option>
                  <option value="budget">Budget Descending</option>
                  <option value="name">Title (A–Z)</option>
                </select>
              </div>
            )}
          </div>

          {/* Filters Panel */}
          <div className="panel overflow-hidden">
            <button
              type="button"
              onClick={() => setFilterOpen((v) => !v)}
              className="flex w-full items-center justify-between px-4 py-3.5 text-left text-sm font-bold text-neutral-900"
            >
              <span>Filters</span>
              {filterOpen ? <ChevronUp className="h-4 w-4 text-neutral-500" /> : <ChevronDown className="h-4 w-4 text-neutral-500" />}
            </button>
            {filterOpen && (
              <div className="divide-y divide-neutral-200 border-t border-neutral-200">
                {/* Keyword */}
                <form onSubmit={handleKeywordSearch} className="px-4 py-3.5">
                  <label className="mb-2 block text-xs font-medium text-neutral-500">
                    Keywords
                  </label>
                  <input
                    type="search"
                    value={localQ}
                    onChange={(e) => setLocalQ(e.target.value)}
                    placeholder="Title, director, actor..."
                    className="h-9 w-full rounded border border-neutral-300 px-3 text-xs text-neutral-900 focus:border-[#01b4e4] focus:outline-none"
                  />
                </form>

                {/* Prediction Verdict pills */}
                <div className="px-4 py-3.5">
                  <p className="mb-2 text-xs font-medium text-neutral-500">Prediction Verdict</p>
                  <div className="flex flex-wrap gap-1.5">
                    {['Blockbuster', 'Hit', 'Average', 'Flop'].map((v) => {
                      const active = verdict === v
                      return (
                        <button
                          key={v}
                          type="button"
                          onClick={() => updateParam('verdict', active ? '' : v)}
                          className={`rounded-full border px-3 py-1 text-xs font-medium transition ${
                            active
                              ? 'border-[#01b4e4] bg-[#01b4e4] text-white'
                              : 'border-neutral-300 bg-white text-neutral-700 hover:border-[#01b4e4] hover:text-[#01b4e4]'
                          }`}
                        >
                          {v}
                        </button>
                      )
                    })}
                  </div>
                </div>

                {/* Genre pills */}
                <div className="px-4 py-3.5">
                  <p className="mb-2 text-xs font-medium text-neutral-500">Genres</p>
                  <div className="flex flex-wrap gap-1.5">
                    {genres.map((g) => {
                      const active = genre === g.g_name
                      return (
                        <button
                          key={g.id}
                          type="button"
                          onClick={() => updateParam('genre', active ? '' : g.g_name)}
                          className={`rounded-full border px-2.5 py-1 text-xs font-medium transition ${
                            active
                              ? 'border-[#01b4e4] bg-[#01b4e4] text-white'
                              : 'border-neutral-300 bg-white text-neutral-700 hover:border-[#01b4e4] hover:text-[#01b4e4]'
                          }`}
                        >
                          {g.g_name}
                        </button>
                      )
                    })}
                  </div>
                </div>

                {/* Industry / Language */}
                <div className="px-4 py-3.5">
                  <p className="mb-2 text-xs font-medium text-neutral-500">Industry / Language</p>
                  <div className="flex flex-wrap gap-1.5">
                    {[
                      { val: '', label: 'All' },
                      { val: 'indian', label: 'Indian' },
                      { val: 'en', label: 'Hollywood' },
                      { val: 'hi', label: 'Hindi' },
                      { val: 'te', label: 'Telugu' },
                      { val: 'ta', label: 'Tamil' },
                      { val: 'kn', label: 'Kannada' },
                    ].map((opt) => {
                      const active = language === opt.val
                      return (
                        <button
                          key={opt.label}
                          type="button"
                          onClick={() => updateParam('language', opt.val)}
                          className={`rounded-full border px-2.5 py-1 text-xs font-medium transition ${
                            active
                              ? 'border-[#01b4e4] bg-[#01b4e4] text-white'
                              : 'border-neutral-300 bg-white text-neutral-700 hover:border-[#01b4e4] hover:text-[#01b4e4]'
                          }`}
                        >
                          {opt.label}
                        </button>
                      )
                    })}
                  </div>
                </div>

                {/* Source */}
                <div className="px-4 py-3.5">
                  <p className="mb-2 text-xs font-medium text-neutral-500">Release / Catalog</p>
                  <select
                    value={source}
                    onChange={(e) => updateParam('source', e.target.value)}
                    className="h-9 w-full rounded border border-neutral-300 bg-neutral-100 px-2.5 text-xs font-medium text-neutral-800 focus:border-[#01b4e4] focus:bg-white focus:outline-none"
                  >
                    <option value="">All Releases</option>
                    <option value="upcoming">Upcoming 2027</option>
                    <option value="curated">Recent Hits (2015–2026)</option>
                    <option value="tmdb">TMDB 5000 Catalog</option>
                    <option value="legacy">Original Catalog</option>
                  </select>
                </div>
              </div>
            )}
          </div>

          {/* TMDB-style big rounded Search / Apply button */}
          <button
            type="button"
            onClick={() => updateParam('q', localQ.trim())}
            className="h-11 w-full rounded-full bg-[#01b4e4] text-sm font-bold text-white shadow-sm transition hover:bg-[#0099c4]"
          >
            Search
          </button>

          {hasFilters && (
            <button
              type="button"
              onClick={resetFilters}
              className="w-full text-center text-xs font-medium text-neutral-500 underline hover:text-neutral-900"
            >
              Reset all filters
            </button>
          )}
        </aside>

        {/* Right Poster Grid */}
        <div className="min-w-0 flex-1">
          {loading ? (
            <LoadingSpinner text="Loading movies..." />
          ) : movies.length === 0 ? (
            <div className="panel py-20 text-center">
              <p className="text-lg font-bold text-neutral-900">No movies found</p>
              <p className="mt-1 text-sm text-neutral-500">Try clearing a filter or changing your search keyword.</p>
              <button
                type="button"
                onClick={resetFilters}
                className="mt-4 rounded-full bg-[#01b4e4] px-5 py-2 text-sm font-bold text-white hover:bg-[#0099c4]"
              >
                Reset Filters
              </button>
            </div>
          ) : (
            <>
              <div className="grid grid-cols-2 gap-5 sm:grid-cols-3 md:grid-cols-4 xl:grid-cols-5">
                {movies.map((m) => (
                  <MovieCard key={m.id} movie={m} />
                ))}
              </div>

              {totalPages > 1 && (
                <div className="mt-8 flex flex-wrap items-center justify-center gap-1.5">
                  <button
                    type="button"
                    disabled={page <= 1}
                    onClick={() => updateParam('page', page - 1)}
                    className="inline-flex h-9 items-center gap-1 rounded-full border border-neutral-300 bg-white px-3.5 text-xs font-semibold text-neutral-700 hover:border-[#01b4e4] disabled:opacity-40"
                  >
                    <ChevronLeft className="h-4 w-4" /> Prev
                  </button>
                  {getPageNumbers().map((p, idx) =>
                    p === '...' ? (
                      <span key={`e-${idx}`} className="px-2 text-xs text-neutral-400">
                        …
                      </span>
                    ) : (
                      <button
                        key={p}
                        type="button"
                        onClick={() => updateParam('page', p)}
                        className={`h-9 min-w-[36px] rounded-full border px-2.5 text-xs font-bold transition ${
                          p === page
                            ? 'border-[#032541] bg-[#032541] text-white'
                            : 'border-neutral-300 bg-white text-neutral-700 hover:border-[#01b4e4] hover:text-[#01b4e4]'
                        }`}
                      >
                        {p}
                      </button>
                    )
                  )}
                  <button
                    type="button"
                    disabled={page >= totalPages}
                    onClick={() => updateParam('page', page + 1)}
                    className="inline-flex h-9 items-center gap-1 rounded-full border border-neutral-300 bg-white px-3.5 text-xs font-semibold text-neutral-700 hover:border-[#01b4e4] disabled:opacity-40"
                  >
                    Next <ChevronRight className="h-4 w-4" />
                  </button>
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  )
}
