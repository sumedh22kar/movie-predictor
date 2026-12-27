import React, { useState } from 'react'
import { Link } from 'react-router-dom'
import ScoreRing from './ScoreRing'
import VerdictBadge from './VerdictBadge'
import { getGenreTone, MONTHS } from '../lib/api'

export default function MovieCard({ movie }) {
  const [imgError, setImgError] = useState(false)
  const hasPoster = movie.image_url && !imgError
  const tone = getGenreTone(movie.primary_genre)

  const monthShort = movie.release_month ? MONTHS[(movie.release_month - 1) % 12]?.slice(0, 3) : ''
  const dateLabel = monthShort && movie.year ? `${monthShort} ${movie.year}` : `${movie.year || ''}`

  // Prefer real TMDB audience score * 10 when available, else ML score index
  const ringValue =
    movie.vote_average > 0
      ? Math.round(Number(movie.vote_average) * 10)
      : Math.round(Number(movie.predicted_score || 0))

  return (
    <Link to={`/movies/${movie.id}`} className="tmdb-card group flex flex-col overflow-hidden">
      {/* True TMDB 2:3 vertical poster */}
      <div className="relative w-full">
        <div className={`aspect-[2/3] w-full overflow-hidden rounded-t-lg ${hasPoster ? 'bg-neutral-200' : tone}`}>
          {hasPoster ? (
            <img
              src={movie.image_url}
              alt={movie.name}
              loading="lazy"
              onError={() => setImgError(true)}
              className="h-full w-full object-cover transition-transform duration-200 group-hover:scale-[1.03]"
            />
          ) : (
            <div className="flex h-full w-full flex-col justify-between p-4 pt-10">
              <span className="self-start rounded bg-black/30 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider opacity-90">
                {movie.primary_genre || 'Film'}
              </span>
              <div className="pb-6">
                <p className="line-clamp-3 text-base font-extrabold leading-snug tracking-tight">
                  {movie.name}
                </p>
                {movie.director_name && movie.director_name !== 'Unknown' && (
                  <p className="mt-1 text-xs opacity-75">{movie.director_name}</p>
                )}
              </div>
            </div>
          )}
        </div>

        {/* Iconic overlapping TMDB circular score ring */}
        <div className="absolute -bottom-[19px] left-3 z-10">
          <ScoreRing value={ringValue} size={38} title={movie.vote_average > 0 ? 'User Score' : 'ML Score'} />
        </div>

        {/* Optional subtle ROI or Upcoming badge on top-right */}
        {movie.source === 'upcoming' ? (
          <span className="absolute right-2 top-2 rounded bg-[#01b4e4] px-2 py-0.5 text-[10px] font-bold text-[#032541] shadow-md">
            2027 Upcoming
          </span>
        ) : movie.roi > 0 ? (
          <span className="absolute right-2 top-2 rounded bg-[#032541] px-2 py-0.5 text-[10px] font-bold text-[#90cea1] shadow-md ring-1 ring-white/20">
            {Number(movie.roi).toFixed(1)}x ROI
          </span>
        ) : null}
      </div>

      {/* Clean TMDB card footer */}
      <div className="flex flex-1 flex-col px-3 pb-3 pt-6">
        <h3 className="line-clamp-2 text-[15px] font-bold leading-tight text-neutral-900 group-hover:text-[#01b4e4]">
          {movie.name}
        </h3>
        <p className="mt-1 text-xs text-neutral-500">{dateLabel}</p>
        <div className="mt-auto pt-2.5">
          <VerdictBadge verdict={movie.predicted_verdict} />
        </div>
      </div>
    </Link>
  )
}
