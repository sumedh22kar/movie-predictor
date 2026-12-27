import React, { useEffect, useState } from 'react'
import { Trash2 } from 'lucide-react'
import {
  Bar,
  BarChart,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { api, formatMoney, MONTHS, VERDICT_STYLES } from '../lib/api'
import VerdictBadge from '../components/VerdictBadge'

const PRESETS = [
  {
    name: 'Sci-Fi Blockbuster',
    data: {
      title: 'Stellar Horizon 2',
      primary_genre: 'Science Fiction',
      budget: 180000000,
      runtime_minutes: 142,
      release_month: 7,
      genre_count: 3,
      language: 'en',
      director_name: 'Christopher Nolan',
      lead_actor_name: 'Leonardo DiCaprio',
      production_company: 'Warner Bros.',
      is_sequel: true,
      expected_popularity: 95,
      expected_rating: 8.1,
      expected_votes: 6500,
    },
  },
  {
    name: 'Low-Budget Horror',
    data: {
      title: 'Quiet Basement',
      primary_genre: 'Horror',
      budget: 6000000,
      runtime_minutes: 94,
      release_month: 10,
      genre_count: 2,
      language: 'en',
      director_name: 'James Wan',
      lead_actor_name: '',
      production_company: 'Blumhouse Productions',
      is_sequel: false,
      expected_popularity: 42,
      expected_rating: 6.7,
      expected_votes: 1800,
    },
  },
  {
    name: 'Off-Season Drama',
    data: {
      title: 'Winter Letters',
      primary_genre: 'Drama',
      budget: 75000000,
      runtime_minutes: 128,
      release_month: 1,
      genre_count: 1,
      language: 'en',
      director_name: '',
      lead_actor_name: '',
      production_company: '',
      is_sequel: false,
      expected_popularity: 9,
      expected_rating: 5.5,
      expected_votes: 220,
    },
  },
]

export default function PredictPage() {
  const [form, setForm] = useState(PRESETS[0].data)
  const [options, setOptions] = useState({ directors: [], actors: [], genres: [], companies: [] })
  const [result, setResult] = useState(null)
  const [history, setHistory] = useState([])
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  const loadHistory = () => {
    api.get('/predictions/').then((res) => setHistory(res.data || []))
  }

  useEffect(() => {
    api.get('/options/').then((res) => setOptions(res.data))
    loadHistory()
  }, [])

  const updateField = (key, value) => setForm((prev) => ({ ...prev, [key]: value }))

  const handleSubmit = async (e) => {
    e.preventDefault()
    setSubmitting(true)
    setError('')
    try {
      const res = await api.post('/predict/', {
        ...form,
        budget: Number(form.budget),
        runtime_minutes: Number(form.runtime_minutes),
        release_month: Number(form.release_month),
        genre_count: Number(form.genre_count),
        expected_popularity: Number(form.expected_popularity),
        expected_rating: Number(form.expected_rating),
        expected_votes: Number(form.expected_votes),
        save_log: true,
      })
      setResult(res.data)
      loadHistory()
    } catch {
      setError('Please check the entered values and try again.')
    } finally {
      setSubmitting(false)
    }
  }

  const handleDelete = async (id) => {
    await api.delete(`/predictions/${id}/`)
    loadHistory()
  }

  const probData = result
    ? ['Flop', 'Average', 'Hit', 'Blockbuster'].map((cls) => ({
        name: cls,
        probability: result.probabilities?.[cls] || 0,
        fill: VERDICT_STYLES[cls]?.hex || '#64748b',
      }))
    : []

  return (
    <div className="space-y-8">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <h1 className="text-2xl font-bold text-neutral-950">Predict Movie Success</h1>
          <p className="mt-1 text-sm text-neutral-500">
            Enter a movie’s details to estimate its box-office verdict, revenue, and ROI.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {PRESETS.map((p) => (
            <button
              key={p.name}
              type="button"
              onClick={() => setForm(p.data)}
              className="rounded border border-neutral-300 bg-white px-3 py-1.5 text-xs font-medium text-neutral-700 hover:bg-neutral-50"
            >
              {p.name}
            </button>
          ))}
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        <form onSubmit={handleSubmit} className="panel space-y-4 p-6 lg:col-span-6">
          <h2 className="text-base font-bold text-neutral-950">Movie Details</h2>

          <div className="grid gap-4 sm:grid-cols-2">
            <div className="sm:col-span-2">
              <label className="mb-1 block text-xs font-medium text-neutral-700">Title</label>
              <input
                type="text"
                required
                value={form.title}
                onChange={(e) => updateField('title', e.target.value)}
                className="h-10 w-full rounded border border-neutral-300 bg-white px-3 text-sm text-neutral-900 focus:border-neutral-900 focus:outline-none"
              />
            </div>

            <div>
              <label className="mb-1 block text-xs font-medium text-neutral-700">Genre</label>
              <select
                value={form.primary_genre}
                onChange={(e) => updateField('primary_genre', e.target.value)}
                className="h-10 w-full rounded border border-neutral-300 bg-white px-3 text-sm text-neutral-900 focus:border-neutral-900 focus:outline-none"
              >
                {(options.genres.length ? options.genres : ['Action', 'Adventure', 'Comedy', 'Drama', 'Horror', 'Science Fiction', 'Thriller']).map((g) => (
                  <option key={g} value={g}>{g}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="mb-1 block text-xs font-medium text-neutral-700">Release Month</label>
              <select
                value={form.release_month}
                onChange={(e) => updateField('release_month', Number(e.target.value))}
                className="h-10 w-full rounded border border-neutral-300 bg-white px-3 text-sm text-neutral-900 focus:border-neutral-900 focus:outline-none"
              >
                {MONTHS.map((m, idx) => (
                  <option key={m} value={idx + 1}>{m}</option>
                ))}
              </select>
            </div>

            <div className="sm:col-span-2">
              <div className="mb-1 flex justify-between text-xs">
                <label className="font-medium text-neutral-700">Budget</label>
                <span className="font-semibold text-neutral-900">{formatMoney(form.budget)}</span>
              </div>
              <input
                type="range"
                min={500000}
                max={300000000}
                step={500000}
                value={form.budget}
                onChange={(e) => updateField('budget', Number(e.target.value))}
                className="w-full accent-neutral-900"
              />
            </div>

            <div>
              <div className="mb-1 flex justify-between text-xs">
                <label className="font-medium text-neutral-700">Runtime</label>
                <span className="font-semibold text-neutral-900">{form.runtime_minutes} min</span>
              </div>
              <input
                type="range"
                min={60}
                max={210}
                value={form.runtime_minutes}
                onChange={(e) => updateField('runtime_minutes', Number(e.target.value))}
                className="w-full accent-neutral-900"
              />
            </div>

            <div>
              <div className="mb-1 flex justify-between text-xs">
                <label className="font-medium text-neutral-700">Expected Rating</label>
                <span className="font-semibold text-neutral-900">{Number(form.expected_rating).toFixed(1)}/10</span>
              </div>
              <input
                type="range"
                min={3.0}
                max={9.5}
                step={0.1}
                value={form.expected_rating}
                onChange={(e) => updateField('expected_rating', Number(e.target.value))}
                className="w-full accent-neutral-900"
              />
            </div>

            <div>
              <div className="mb-1 flex justify-between text-xs">
                <label className="font-medium text-neutral-700">Popularity</label>
                <span className="font-semibold text-neutral-900">{form.expected_popularity}</span>
              </div>
              <input
                type="range"
                min={1}
                max={200}
                value={form.expected_popularity}
                onChange={(e) => updateField('expected_popularity', Number(e.target.value))}
                className="w-full accent-neutral-900"
              />
            </div>

            <div>
              <div className="mb-1 flex justify-between text-xs">
                <label className="font-medium text-neutral-700">Expected Votes</label>
                <span className="font-semibold text-neutral-900">{Number(form.expected_votes).toLocaleString()}</span>
              </div>
              <input
                type="range"
                min={50}
                max={15000}
                step={50}
                value={form.expected_votes}
                onChange={(e) => updateField('expected_votes', Number(e.target.value))}
                className="w-full accent-neutral-900"
              />
            </div>

            <div>
              <label className="mb-1 block text-xs font-medium text-neutral-700">Director (optional)</label>
              <input
                type="text"
                list="directors-list"
                value={form.director_name}
                onChange={(e) => updateField('director_name', e.target.value)}
                placeholder="e.g. Christopher Nolan"
                className="h-10 w-full rounded border border-neutral-300 bg-white px-3 text-sm focus:border-neutral-900 focus:outline-none"
              />
              <datalist id="directors-list">
                {options.directors.map((d) => <option key={d} value={d} />)}
              </datalist>
            </div>

            <div>
              <label className="mb-1 block text-xs font-medium text-neutral-700">Lead Actor (optional)</label>
              <input
                type="text"
                list="actors-list"
                value={form.lead_actor_name}
                onChange={(e) => updateField('lead_actor_name', e.target.value)}
                placeholder="e.g. Tom Hanks"
                className="h-10 w-full rounded border border-neutral-300 bg-white px-3 text-sm focus:border-neutral-900 focus:outline-none"
              />
              <datalist id="actors-list">
                {options.actors.map((a) => <option key={a} value={a} />)}
              </datalist>
            </div>

            <div>
              <label className="mb-1 block text-xs font-medium text-neutral-700">Studio (optional)</label>
              <input
                type="text"
                list="companies-list"
                value={form.production_company}
                onChange={(e) => updateField('production_company', e.target.value)}
                placeholder="e.g. Warner Bros."
                className="h-10 w-full rounded border border-neutral-300 bg-white px-3 text-sm focus:border-neutral-900 focus:outline-none"
              />
              <datalist id="companies-list">
                {options.companies.map((c) => <option key={c} value={c} />)}
              </datalist>
            </div>

            <div className="flex items-end">
              <label className="flex h-10 w-full cursor-pointer items-center gap-2 rounded border border-neutral-300 bg-neutral-50 px-3 text-sm text-neutral-800">
                <input
                  type="checkbox"
                  checked={form.is_sequel}
                  onChange={(e) => updateField('is_sequel', e.target.checked)}
                  className="h-4 w-4 accent-neutral-900"
                />
                Sequel / Franchise
              </label>
            </div>
          </div>

          {error && <p className="text-xs font-medium text-red-600">{error}</p>}

          <button
            type="submit"
            disabled={submitting}
            className="h-11 w-full rounded bg-neutral-900 text-sm font-semibold text-white hover:bg-neutral-800 disabled:opacity-50"
          >
            {submitting ? 'Predicting...' : 'Predict Success'}
          </button>
        </form>

        <div className="panel flex flex-col p-6 lg:col-span-6">
          {!result ? (
            <div className="flex flex-1 flex-col items-center justify-center py-16 text-center text-neutral-500">
              <p className="text-base font-semibold text-neutral-900">No prediction yet</p>
              <p className="mt-1 max-w-xs text-sm">
                Fill in the form on the left and click <strong>Predict Success</strong> to view the result.
              </p>
            </div>
          ) : (
            <div className="space-y-6">
              <div className="flex items-start justify-between gap-3 border-b border-neutral-200 pb-4">
                <div>
                  <p className="text-xs text-neutral-500">Result for</p>
                  <h2 className="text-xl font-bold text-neutral-950">{form.title}</h2>
                </div>
                <VerdictBadge verdict={result.verdict} size="lg" />
              </div>

              <div className="grid grid-cols-3 gap-3 text-center">
                <div className="rounded border border-neutral-200 bg-neutral-50 p-3">
                  <p className="text-xs text-neutral-500">Confidence</p>
                  <p className="mt-0.5 text-lg font-bold text-neutral-950">{result.confidence}%</p>
                </div>
                <div className="rounded border border-neutral-200 bg-neutral-50 p-3">
                  <p className="text-xs text-neutral-500">Est. Revenue</p>
                  <p className="mt-0.5 text-lg font-bold text-neutral-950">{formatMoney(result.predicted_revenue)}</p>
                </div>
                <div className="rounded border border-neutral-200 bg-neutral-50 p-3">
                  <p className="text-xs text-neutral-500">Est. ROI</p>
                  <p className="mt-0.5 text-lg font-bold text-emerald-700">{result.predicted_roi}x</p>
                </div>
              </div>

              <div>
                <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-neutral-500">
                  Class Probabilities
                </h3>
                <div className="h-44 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={probData} margin={{ top: 4, right: 8, left: -16, bottom: 0 }}>
                      <XAxis dataKey="name" tick={{ fill: '#404040', fontSize: 11 }} axisLine={{ stroke: '#e5e5e5' }} tickLine={false} />
                      <YAxis unit="%" domain={[0, 100]} tick={{ fill: '#737373', fontSize: 10 }} axisLine={false} tickLine={false} />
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

              <div>
                <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-neutral-500">
                  Main Factors
                </h3>
                <ul className="space-y-2 text-xs">
                  {(result.factors || []).map((f) => (
                    <li key={f.label} className="flex items-start gap-2">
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
          )}
        </div>
      </div>

      {/* History table */}
      <section className="panel overflow-hidden">
        <div className="border-b border-neutral-200 px-6 py-4">
          <h2 className="text-base font-bold text-neutral-950">
            Recent Predictions ({history.length})
          </h2>
        </div>
        {history.length === 0 ? (
          <p className="p-6 text-sm text-neutral-500">No saved predictions yet.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-neutral-200 bg-neutral-50 text-xs font-medium text-neutral-500">
                <tr>
                  <th className="px-6 py-3">Title</th>
                  <th className="px-4 py-3">Genre</th>
                  <th className="px-4 py-3">Budget</th>
                  <th className="px-4 py-3">Verdict</th>
                  <th className="px-4 py-3">Confidence</th>
                  <th className="px-4 py-3">Est. Revenue</th>
                  <th className="px-4 py-3">ROI</th>
                  <th className="px-6 py-3 text-right">Delete</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-neutral-100">
                {history.map((h) => (
                  <tr key={h.id} className="hover:bg-neutral-50">
                    <td className="px-6 py-3 font-medium text-neutral-900">{h.title}</td>
                    <td className="px-4 py-3 text-neutral-600">{h.primary_genre}</td>
                    <td className="px-4 py-3 text-neutral-600">{formatMoney(h.budget)}</td>
                    <td className="px-4 py-3"><VerdictBadge verdict={h.predicted_verdict} /></td>
                    <td className="px-4 py-3 text-neutral-700">{h.predicted_confidence}%</td>
                    <td className="px-4 py-3 text-neutral-900">{formatMoney(h.predicted_revenue)}</td>
                    <td className="px-4 py-3 font-semibold text-emerald-700">{h.predicted_roi}x</td>
                    <td className="px-6 py-3 text-right">
                      <button
                        type="button"
                        onClick={() => handleDelete(h.id)}
                        className="rounded p-1 text-neutral-400 hover:bg-red-50 hover:text-red-600"
                        title="Delete"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  )
}
