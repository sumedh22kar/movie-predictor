import React, { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
  Bar,
  BarChart,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { api, formatMoney, VERDICT_STYLES } from '../lib/api'
import LoadingSpinner from '../components/LoadingSpinner'
import MovieCard from '../components/MovieCard'
import VerdictBadge from '../components/VerdictBadge'

export default function HomePage() {
  const [data, setData] = useState(null)
  const [popular, setPopular] = useState([])
  const [upcoming, setUpcoming] = useState([])
  const [indian, setIndian] = useState([])
  const [genres, setGenres] = useState([])
  const [query, setQuery] = useState('')
  const [tab, setTab] = useState('popular') // 'popular' | 'upcoming' | 'indian' | 'blockbusters' | 'roi'
  const [loading, setLoading] = useState(true)
  const navigate = useNavigate()

  useEffect(() => {
    Promise.all([
      api.get('/analytics/'),
      api.get('/movies/', { params: { ordering: 'year_desc', page_size: 10 } }),
      api.get('/movies/', { params: { source: 'upcoming', ordering: 'popularity', page_size: 10 } }),
      api.get('/movies/', { params: { language: 'indian', ordering: 'popularity', page_size: 10 } }),
      api.get('/genres/'),
    ])
      .then(([analyticsRes, popRes, upRes, indRes, genresRes]) => {
        setData(analyticsRes.data)
        setPopular(popRes.data.results || [])
        setUpcoming(upRes.data.results || [])
        setIndian(indRes.data.results || [])
        setGenres(genresRes.data.slice(0, 14))
      })
      .finally(() => setLoading(false))
  }, [])

  const handleHeroSearch = (e) => {
    e.preventDefault()
    const trimmed = query.trim()
    navigate(trimmed ? `/movies?q=${encodeURIComponent(trimmed)}` : '/movies')
  }

  if (loading) return <LoadingSpinner />
  if (!data) return null

  const { summary, db_verdict_counts, top_blockbusters, top_roi_movies, ml_metrics } = data
  const bestModel = ml_metrics?.best_model || {}
  const reg = ml_metrics?.regressor || {}

  const verdictOrder = ['Blockbuster', 'Hit', 'Average', 'Flop']
  const verdictChartData = verdictOrder.map((v) => ({
    name: v,
    count: db_verdict_counts.find((r) => r.predicted_verdict === v)?.count || 0,
    fill: VERDICT_STYLES[v]?.hex || '#64748b',
  }))

  const activeMovies =
    tab === 'popular'
      ? popular
      : tab === 'upcoming'
      ? upcoming
      : tab === 'indian'
      ? indian
      : tab === 'blockbusters'
      ? top_blockbusters
      : top_roi_movies

  return (
    <div>
      {/* Iconic TMDB-style full-width navy Welcome Banner with pill search bar */}
      <section className="st-hero-bg text-white">
        <div className="mx-auto max-w-7xl px-4 py-14 sm:px-6 lg:px-8 lg:py-16">
          <h1 className="text-4xl font-extrabold tracking-tight sm:text-5xl">
            Welcome.
          </h1>
          <p className="mt-2 max-w-3xl text-xl font-medium text-white/90 sm:text-2xl">
            {summary.total_movies.toLocaleString()} movies, real box-office data, and machine-learning predictions. Explore now.
          </p>

          <form onSubmit={handleHeroSearch} className="mt-8 flex max-w-4xl overflow-hidden rounded-full bg-white shadow-lg">
            <input
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search for a movie, director, or actor..."
              className="h-12 flex-1 px-6 text-sm text-neutral-900 placeholder-neutral-400 focus:outline-none sm:text-base"
            />
            <button
              type="submit"
              className="st-btn-teal h-12 rounded-full px-7 text-sm font-bold transition sm:px-8"
            >
              Search
            </button>
          </form>

          <div className="mt-6 flex flex-wrap items-center gap-6 text-xs text-white/80 sm:text-sm">
            <span><strong className="text-white">{summary.total_movies}</strong> Movies</span>
            <span><strong className="text-[#90cea1]">{bestModel.test_accuracy || 0}%</strong> ML Accuracy</span>
            <span><strong className="text-[#01b4e4]">R² {reg.r2_log_score ? reg.r2_log_score.toFixed(2) : '—'}</strong> Revenue Model</span>
            <Link to="/predict" className="font-semibold text-[#90cea1] underline underline-offset-4 hover:text-white">
              Try Movie Predictor →
            </Link>
          </div>
        </div>
      </section>

      <div className="mx-auto max-w-7xl space-y-12 px-4 py-10 sm:px-6 lg:px-8">
        {/* Trending / Tabbed Poster Showcase */}
        <section>
          <div className="mb-5 flex flex-wrap items-center justify-between gap-4">
            <div className="flex flex-wrap items-center gap-4">
              <h2 className="text-2xl font-bold text-neutral-950">Discover</h2>
              <div className="inline-flex overflow-hidden rounded-full border border-[#032541] bg-white p-0.5 text-xs font-semibold">
                {[
                  { id: 'popular', label: 'Popular' },
                  { id: 'upcoming', label: 'Upcoming 2027' },
                  { id: 'indian', label: 'Indian Cinema' },
                  { id: 'blockbusters', label: 'Blockbusters' },
                  { id: 'roi', label: 'Highest ROI' },
                ].map((t) => (
                  <button
                    key={t.id}
                    type="button"
                    onClick={() => setTab(t.id)}
                    className={`rounded-full px-4 py-1.5 transition ${
                      tab === t.id
                        ? 'bg-[#032541] text-[#90cea1]'
                        : 'text-[#032541] hover:bg-neutral-100'
                    }`}
                  >
                    {t.label}
                  </button>
                ))}
              </div>
            </div>
            <Link
              to="/movies"
              className="text-sm font-semibold text-[#01b4e4] hover:text-[#032541]"
            >
              Browse all movies →
            </Link>
          </div>

          <div className="grid grid-cols-2 gap-5 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5">
            {activeMovies.slice(0, 10).map((m) => (
              <MovieCard key={m.id} movie={m} />
            ))}
          </div>
        </section>

        {/* Leaderboard Table + Prediction Split Chart */}
        <section className="grid gap-8 lg:grid-cols-12">
          <div className="lg:col-span-8">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-xl font-bold text-neutral-950">Box-Office ROI Leaderboard</h2>
              <Link to="/movies?ordering=roi" className="text-sm font-semibold text-[#01b4e4] hover:text-[#032541]">
                Full list →
              </Link>
            </div>
            <div className="panel overflow-hidden">
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="border-b border-neutral-200 bg-neutral-50 text-xs font-semibold uppercase tracking-wide text-neutral-500">
                    <tr>
                      <th className="px-4 py-3">Title</th>
                      <th className="px-4 py-3">Year</th>
                      <th className="px-4 py-3 text-right">Budget</th>
                      <th className="px-4 py-3 text-right">Revenue</th>
                      <th className="px-4 py-3 text-right">ROI</th>
                      <th className="px-4 py-3">Verdict</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-neutral-100">
                    {top_roi_movies.slice(0, 6).map((m) => (
                      <tr key={m.id} className="hover:bg-neutral-50">
                        <td className="px-4 py-3 font-semibold text-neutral-900">
                          <Link to={`/movies/${m.id}`} className="hover:text-[#01b4e4]">
                            {m.name}
                          </Link>
                        </td>
                        <td className="px-4 py-3 text-neutral-500">{m.year}</td>
                        <td className="px-4 py-3 text-right text-neutral-600">{formatMoney(m.budget)}</td>
                        <td className="px-4 py-3 text-right font-medium text-neutral-900">{formatMoney(m.revenue)}</td>
                        <td className="px-4 py-3 text-right font-bold text-emerald-700">
                          {Number(m.roi).toFixed(1)}x
                        </td>
                        <td className="px-4 py-3"><VerdictBadge verdict={m.predicted_verdict} /></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>

          <div className="lg:col-span-4">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-xl font-bold text-neutral-950">Prediction Split</h2>
              <Link to="/analytics" className="text-sm font-semibold text-[#01b4e4] hover:text-[#032541]">
                Analytics →
              </Link>
            </div>
            <div className="panel p-5">
              <div className="h-56 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={verdictChartData} margin={{ top: 8, right: 8, left: -20, bottom: 0 }}>
                    <XAxis dataKey="name" tick={{ fill: '#374151', fontSize: 12 }} axisLine={{ stroke: '#e5e7eb' }} tickLine={false} />
                    <YAxis tick={{ fill: '#6b7280', fontSize: 11 }} axisLine={false} tickLine={false} />
                    <Tooltip
                      contentStyle={{ backgroundColor: '#fff', border: '1px solid #d4d4d8', borderRadius: '6px', fontSize: '12px' }}
                    />
                    <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                      {verdictChartData.map((entry) => (
                        <Cell key={entry.name} fill={entry.fill} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <div className="mt-4 flex justify-between border-t border-neutral-100 pt-3 text-xs text-neutral-500">
                <span>Avg Budget: <strong className="text-neutral-900">{formatMoney(summary.avg_budget)}</strong></span>
                <span>Avg Revenue: <strong className="text-neutral-900">{formatMoney(summary.avg_revenue)}</strong></span>
              </div>
            </div>
          </div>
        </section>

        {/* Browse Genres */}
        <section>
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-lg font-bold text-neutral-950">Browse by Genre</h2>
            <Link to="/genres" className="text-sm font-semibold text-[#01b4e4] hover:text-[#032541]">
              All genres →
            </Link>
          </div>
          <div className="flex flex-wrap gap-2">
            {genres.map((g) => (
              <Link
                key={g.id}
                to={`/movies?genre=${encodeURIComponent(g.g_name)}`}
                className="rounded-full border border-neutral-300 bg-white px-3.5 py-1.5 text-xs font-semibold text-neutral-700 transition hover:border-[#01b4e4] hover:bg-[#01b4e4] hover:text-white"
              >
                {g.g_name} ({g.movie_count})
              </Link>
            ))}
          </div>
        </section>
      </div>
    </div>
  )
}
