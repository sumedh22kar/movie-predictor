import React, { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ArrowLeft, ExternalLink } from 'lucide-react'
import { api, formatNumber } from '../lib/api'
import LoadingSpinner from '../components/LoadingSpinner'
import MovieCard from '../components/MovieCard'

export default function PersonDetailPage({ type = 'actors' }) {
  const { id } = useParams()
  const isActor = type === 'actors'
  const [person, setPerson] = useState(null)
  const [imgErr, setImgErr] = useState(false)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    setLoading(true)
    setImgErr(false)
    api
      .get(`/${type}/${id}/`)
      .then((res) => setPerson(res.data))
      .finally(() => setLoading(false))
  }, [type, id])

  if (loading) return <LoadingSpinner />
  if (!person) return null

  const name = isActor ? person.s_name : person.d_name
  const extLink = isActor ? person.star_link : person.director_link

  return (
    <div className="space-y-8">
      <Link to={`/${type}`} className="inline-flex items-center gap-1.5 text-sm text-neutral-600 hover:text-neutral-950">
        <ArrowLeft className="h-4 w-4" /> Back to {isActor ? 'Actors' : 'Directors'}
      </Link>

      <div className="panel flex flex-col gap-6 p-6 sm:flex-row sm:p-8">
        <div className="flex h-44 w-36 shrink-0 items-center justify-center overflow-hidden rounded border border-neutral-200 bg-neutral-100">
          {person.image_url && !imgErr ? (
            <img
              src={person.image_url}
              alt={name}
              onError={() => setImgErr(true)}
              className="h-full w-full object-cover object-top"
            />
          ) : (
            <span className="text-4xl font-bold text-neutral-500">
              {name.slice(0, 1).toUpperCase()}
            </span>
          )}
        </div>

        <div className="flex-1 space-y-3">
          <p className="text-xs font-medium uppercase tracking-wide text-neutral-500">
            {isActor ? 'Actor' : 'Director'}
          </p>
          <h1 className="text-3xl font-bold text-neutral-950">{name}</h1>
          <p className="text-sm leading-relaxed text-neutral-600">
            {person.about || 'No biography available.'}
          </p>

          <div className="flex flex-wrap gap-6 pt-2 text-sm">
            <div>
              <span className="text-xs text-neutral-500">Movies</span>
              <p className="font-bold text-neutral-950">{person.movie_count}</p>
            </div>
            <div>
              <span className="text-xs text-neutral-500">Average ROI</span>
              <p className="font-bold text-emerald-700">{Number(person.avg_movie_roi || 0).toFixed(2)}x</p>
            </div>
            {isActor && person.insta_followers > 0 && (
              <div>
                <span className="text-xs text-neutral-500">Instagram</span>
                <p className="font-bold text-neutral-950">{formatNumber(person.insta_followers)}</p>
              </div>
            )}
          </div>

          {extLink && (
            <a
              href={extLink}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1 pt-2 text-xs font-medium text-neutral-700 underline hover:text-neutral-950"
            >
              External Profile <ExternalLink className="h-3.5 w-3.5" />
            </a>
          )}
        </div>
      </div>

      <section>
        <h2 className="mb-4 text-lg font-bold text-neutral-950">
          Filmography ({person.filmography?.length || 0})
        </h2>
        <div className="grid grid-cols-2 gap-5 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5">
          {(person.filmography || []).map((m) => (
            <MovieCard key={m.id} movie={m} />
          ))}
        </div>
      </section>
    </div>
  )
}
