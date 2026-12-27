import React, { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ArrowLeft, ExternalLink, Play } from 'lucide-react'
import {
  Bar,
  BarChart,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { api, formatMoney, getGenreTone, MONTHS, VERDICT_STYLES } from '../lib/api'
import LoadingSpinner from '../components/LoadingSpinner'
import ScoreRing from '../components/ScoreRing'
import VerdictBadge from '../components/VerdictBadge'
import MovieCard from '../components/MovieCard'

export default function MovieDetailPage() {
  const { id } = useParams()
  const [movie, setMovie] = useState(null)
  const [imgError, setImgError] = useState(false)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    setLoading(true)
    setImgError(false)
    api
      .get(`/movies/${id}/`)
      .then((res) => setMovie(res.data))
      .finally(() => setLoading(false))
  }, [id])

  if (loading) return <LoadingSpinner />
  if (!movie) {
    return (
      <div className="mx-auto max-w-4xl px-4 py-16 text-center">
        <p className="text-lg font-bold text-neutral-900">Movie not found</p>
        <Link to="/movies" className="mt-3 inline-block text-sm font-semibold text-[#01b4e4]">
          ← Back to Movies
        </Link>
      </div>
    )
  }

  const ml = movie.ml_prediction || {}
  const legacy = movie.legacy_heuristic || {}
  const probData = ['Flop', 'Average', 'Hit', 'Blockbuster'].map((cls) => ({
    name: cls,
    probability: ml.probabilities?.[cls] || 0,
    fill: VERDICT_STYLES[cls]?.hex || '#64748b',
  }))
  const tone = getGenreTone(movie.primary_genre)
  const userScore =
    movie.vote_average > 0
      ? Math.round(Number(movie.vote_average) * 10)
      : Math.round(Number(ml.score || 0))

  return (
    <div>
      {/* Iconic TMDB deep-navy backdrop header */}
      <section className="st-hero-bg text-white">
        <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
          <Link
            to="/movies"
            className="mb-6 inline-flex items-center gap-1.5 text-xs font-semibold text-white/75 hover:text-[#01b4e4]"
          >
            <ArrowLeft className="h-4 w-4" /> Back to Movies
          </Link>

          <div className="grid gap-8 md:grid-cols-12">
            <div className="md:col-span-4 lg:col-span-3">
              <div className={`overflow-hidden rounded-lg shadow-2xl ring-1 ring-white/15 ${movie.image_url && !imgError ? 'bg-neutral-900' : tone}`}>
                {movie.image_url && !imgError ? (
                  <img
                    src={movie.image_url}
                    alt={movie.name}
                    onError={() => setImgError(true)}
                    className="aspect-[2/3] w-full object-cover"
                  />
                ) : (
                  <div className="flex aspect-[2/3] flex-col justify-between p-5">
                    <span className="text-xs font-semibold uppercase tracking-wider opacity-80">
                      {movie.primary_genre || 'Film'} · {movie.year}
                    </span>
                    <h2 className="text-2xl font-extrabold leading-snug">{movie.name}</h2>
                  </div>
                )}
              </div>
            </div>

            <div className="flex flex-col justify-center gap-5 md:col-span-8 lg:col-span-9">
              <div>
                <h1 className="text-3xl font-extrabold tracking-tight sm:text-4xl">
                  {movie.name}{' '}
                  <span className="font-normal text-white/70">({movie.year})</span>
                </h1>
                <div className="mt-2 flex flex-wrap items-center gap-x-2 gap-y-1 text-sm text-white/85">
                  <span>{MONTHS[(movie.release_month || 1) - 1]} {movie.year}</span>
                  <span>•</span>
                  <span>
                    {movie.genres?.map((g, i) => (
                      <React.Fragment key={g.id}>
                        <Link
                          to={`/movies?genre=${encodeURIComponent(g.g_name)}`}
                          className="hover:text-[#01b4e4]"
                        >
                          {g.g_name}
                        </Link>
                        {i < movie.genres.length - 1 ? ', ' : ''}
                      </React.Fragment>
                    ))}
                  </span>
                  <span>•</span>
                  <span>{movie.runtime || `${movie.runtime_minutes} min`}</span>
                </div>
              </div>

              {/* Iconic score ring + ML badge + Trailer button row */}
              <div className="flex flex-wrap items-center gap-5">
                <div className="flex items-center gap-2.5">
                  <ScoreRing value={userScore} size={60} title="User Score" />
                  <div className="text-xs font-bold leading-tight">
                    User<br />Score
                  </div>
                </div>

                <div className="flex items-center gap-2.5">
                  <ScoreRing value={ml.score} size={60} title="ML Score" />
                  <div className="text-xs font-bold leading-tight">
                    ML<br />Index
                  </div>
                </div>

                <VerdictBadge verdict={ml.verdict} size="lg" />

                {movie.yt_trailer_url && (
                  <a
                    href={movie.yt_trailer_url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1.5 text-sm font-bold text-white hover:text-[#01b4e4]"
                  >
                    <Play className="h-4 w-4 fill-current" /> Play Trailer
                  </a>
                )}

                {movie.link && (
                  <a
                    href={movie.link}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 text-xs font-semibold text-white/75 hover:text-[#01b4e4]"
                  >
                    Source <ExternalLink className="h-3.5 w-3.5" />
                  </a>
                )}
              </div>

              {movie.tagline && (
                <p className="text-base italic text-white/70">“{movie.tagline}”</p>
              )}

              <div>
                <h2 className="text-lg font-bold">Overview</h2>
                <p className="mt-1.5 max-w-3xl text-sm leading-relaxed text-white/90">
                  {movie.outline || 'No synopsis available.'}
                </p>
              </div>

              <div className="grid grid-cols-2 gap-4 pt-2 sm:grid-cols-4">
                <div>
                  <p className="text-xs font-semibold text-white/60">Director</p>
                  {movie.director ? (
                    <Link to={`/directors/${movie.director.id}`} className="text-sm font-bold text-white hover:text-[#01b4e4]">
                      {movie.director.d_name}
                    </Link>
                  ) : (
                    <p className="text-sm font-bold">Unknown</p>
                  )}
                </div>
                <div>
                  <p className="text-xs font-semibold text-white/60">Budget</p>
                  <p className="text-sm font-bold">{formatMoney(movie.budget)}</p>
                </div>
                <div>
                  <p className="text-xs font-semibold text-white/60">Revenue</p>
                  <p className="text-sm font-bold text-[#90cea1]">{formatMoney(movie.revenue)}</p>
                </div>
                <div>
                  <p className="text-xs font-semibold text-white/60">ROI</p>
                  <p className="text-sm font-bold text-[#01b4e4]">
                    {movie.roi > 0 ? `${Number(movie.roi).toFixed(2)}x` : '—'}
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Main White Body */}
      <div className="mx-auto max-w-7xl space-y-10 px-4 py-10 sm:px-6 lg:px-8">
        {/* Top Billed Cast — TMDB style vertical portrait cards */}
        {movie.stars?.length > 0 && (
          <section>
            <h2 className="mb-4 text-xl font-bold text-neutral-950">Top Billed Cast</h2>
            <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
              {movie.stars.map((s) => (
                <Link key={s.id} to={`/actors/${s.id}`} className="tmdb-card group overflow-hidden">
                  <div className="aspect-[3/4] w-full overflow-hidden bg-neutral-100">
                    {s.image_url ? (
                      <img
                        src={s.image_url}
                        alt={s.s_name}
                        className="h-full w-full object-cover object-[center_18%]"
                      />
                    ) : (
                      <div className="flex h-full w-full items-center justify-center bg-neutral-200 text-3xl font-bold text-neutral-500">
                        {s.s_name.slice(0, 1)}
                      </div>
                    )}
                  </div>
                  <div className="p-3">
                    <p className="truncate text-sm font-bold text-neutral-900 group-hover:text-[#01b4e4]">
                      {s.s_name}
                    </p>
                    <p className="text-xs text-neutral-500">
                      {s.movie_count} films · {s.avg_movie_roi}x avg ROI
                    </p>
                  </div>
                </Link>
              ))}
            </div>
          </section>
        )}

        {/* Prediction Confidence + Comparison */}
        <section className="grid gap-6 lg:grid-cols-12">
          <div className="panel p-6 lg:col-span-7">
            <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
              <div>
                <h2 className="text-lg font-bold text-neutral-950">Prediction Confidence</h2>
                <p className="text-xs text-neutral-500">
                  Estimated Revenue: <strong className="text-neutral-900">{formatMoney(ml.predicted_revenue)}</strong> · Actual Class: {movie.actual_verdict || '—'}
                </p>
              </div>
              <div className="flex items-center gap-2">
                <VerdictBadge verdict={ml.verdict} size="lg" />
                <span className="text-sm font-bold text-neutral-800">{ml.confidence}%</span>
              </div>
            </div>
            <div className="h-56 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={probData} margin={{ top: 8, right: 16, left: -12, bottom: 0 }}>
                  <XAxis dataKey="name" tick={{ fill: '#374151', fontSize: 12 }} axisLine={{ stroke: '#e5e7eb' }} tickLine={false} />
                  <YAxis unit="%" domain={[0, 100]} tick={{ fill: '#6b7280', fontSize: 11 }} axisLine={false} tickLine={false} />
                  <Tooltip
                    formatter={(v) => [`${v}%`, 'Probability']}
                    contentStyle={{ backgroundColor: '#fff', border: '1px solid #d4d4d8', borderRadius: '6px', fontSize: '12px' }}
                  />
                  <Bar dataKey="probability" radius={[4, 4, 0, 0]}>
                    {probData.map((entry) => (
                      <Cell key={entry.name} fill={entry.fill} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="space-y-6 lg:col-span-5">
            <div className="panel p-6">
              <h2 className="text-sm font-bold text-neutral-950">Model vs. Original Rule</h2>
              <div className="mt-3 grid grid-cols-2 gap-3">
                <div className="rounded border border-neutral-200 bg-neutral-50 p-3">
                  <p className="text-xs text-neutral-500">Legacy Rule</p>
                  <div className="mt-1.5"><VerdictBadge verdict={legacy.verdict} /></div>
                  <p className="mt-1.5 text-xs text-neutral-500">Avg: {legacy.raw_avg}</p>
                </div>
                <div className="rounded border border-[#01b4e4]/40 bg-[#01b4e4]/5 p-3">
                  <p className="text-xs text-[#032541]">ML Model</p>
                  <div className="mt-1.5"><VerdictBadge verdict={ml.verdict} /></div>
                  <p className="mt-1.5 text-xs text-neutral-600">Score: {ml.score}/100</p>
                </div>
              </div>
            </div>

            <div className="panel p-6">
              <h2 className="mb-3 text-sm font-bold text-neutral-950">Key Factors</h2>
              <ul className="space-y-2 text-xs">
                {(ml.factors || []).map((f) => (
                  <li key={f.label} className="flex items-start gap-2 border-b border-neutral-100 pb-2 last:border-0 last:pb-0">
                    <span
                      className={`mt-1.5 h-2 w-2 shrink-0 rounded-full ${
                        f.impact === 'positive'
                          ? 'bg-emerald-600'
                          : f.impact === 'negative'
                          ? 'bg-red-600'
                          : 'bg-neutral-400'
                      }`}
                    />
                    <span>
                      <strong className="text-neutral-900">{f.label}:</strong>{' '}
                      <span className="text-neutral-600">{f.detail}</span>
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </section>

        {/* Trailer Embed */}
        {movie.embed_trailer_url && (
          <section className="panel relative z-0 isolate p-6">
            <div className="mb-3 flex items-center justify-between">
              <h2 className="text-lg font-bold text-neutral-950">Trailer</h2>
              {movie.yt_trailer_url && (
                <a
                  href={movie.yt_trailer_url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 text-xs font-semibold text-[#01b4e4] hover:text-[#032541]"
                >
                  Open on YouTube <ExternalLink className="h-3.5 w-3.5" />
                </a>
              )}
            </div>
            <div className="relative w-full overflow-hidden rounded border border-neutral-200 bg-black" style={{ paddingTop: '56.25%' }}>
              <iframe
                src={movie.embed_trailer_url}
                title={movie.yt_trailer_title || movie.name}
                referrerPolicy="strict-origin-when-cross-origin"
                allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                allowFullScreen
                className="absolute inset-0 h-full w-full"
              />
            </div>
          </section>
        )}

        {/* Recommendations */}
        {movie.similar_movies?.length > 0 && (
          <section>
            <h2 className="mb-4 text-xl font-bold text-neutral-950">More in {movie.primary_genre}</h2>
            <div className="grid grid-cols-2 gap-5 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5">
              {movie.similar_movies.slice(0, 5).map((m) => (
                <MovieCard key={m.id} movie={m} />
              ))}
            </div>
          </section>
        )}
      </div>
    </div>
  )
}
