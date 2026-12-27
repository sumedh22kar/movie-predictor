import React, { useEffect, useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  ZAxis,
} from 'recharts'
import { api, VERDICT_STYLES } from '../lib/api'
import LoadingSpinner from '../components/LoadingSpinner'

export default function AnalyticsPage() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api
      .get('/analytics/')
      .then((res) => setData(res.data))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <LoadingSpinner />
  const m = data?.ml_metrics
  if (!m || !m.dataset) {
    return <div className="panel p-10 text-center text-neutral-600">No metrics available.</div>
  }

  const classes = m.classes || ['Flop', 'Average', 'Hit', 'Blockbuster']
  const cm = m.confusion_matrix || []
  const maxCmVal = Math.max(1, ...cm.flat())

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-neutral-950">Analytics & Model Performance</h1>
        <p className="mt-1 text-sm text-neutral-500">
          Evaluated on {m.dataset.test_size} held-out test movies from the {m.dataset.name} ({m.dataset.total_clean_movies} clean records, {m.dataset.year_min}–{m.dataset.year_max}).
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="panel p-5">
          <p className="text-xs font-medium text-neutral-500">Selected Model</p>
          <p className="mt-1 text-xl font-bold text-neutral-950">{m.best_model.name}</p>
          <p className="mt-0.5 text-xs text-neutral-500">Macro F1: {m.best_model.macro_f1}%</p>
        </div>
        <div className="panel p-5">
          <p className="text-xs font-medium text-neutral-500">Test Accuracy</p>
          <p className="mt-1 text-2xl font-bold text-emerald-700">{m.best_model.test_accuracy}%</p>
          <p className="mt-0.5 text-xs text-neutral-500">Random baseline: 25%</p>
        </div>
        <div className="panel p-5">
          <p className="text-xs font-medium text-neutral-500">Revenue Regressor</p>
          <p className="mt-1 text-2xl font-bold text-blue-700">R² {m.regressor.r2_log_score}</p>
          <p className="mt-0.5 text-xs text-neutral-500">RMSE (log): {m.regressor.rmse_log}</p>
        </div>
        <div className="panel p-5">
          <p className="text-xs font-medium text-neutral-500">Split (Train / Test)</p>
          <p className="mt-1 text-2xl font-bold text-neutral-950">{m.dataset.train_size} / {m.dataset.test_size}</p>
          <p className="mt-0.5 text-xs text-neutral-500">80/20 stratified</p>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="panel p-6">
          <h2 className="text-base font-bold text-neutral-950">Model Comparison</h2>
          <p className="mb-4 text-xs text-neutral-500">Test accuracy, 5-fold CV accuracy, and Macro F1</p>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={m.model_comparison} margin={{ top: 8, right: 12, left: -16, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                <XAxis dataKey="model" tick={{ fill: '#374151', fontSize: 11 }} />
                <YAxis domain={[0, 100]} unit="%" tick={{ fill: '#6b7280', fontSize: 11 }} />
                <Tooltip contentStyle={{ backgroundColor: '#fff', border: '1px solid #d4d4d8', borderRadius: '6px', fontSize: '12px' }} />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
                <Bar dataKey="test_accuracy" name="Test Acc %" fill="#18181b" radius={[3, 3, 0, 0]} />
                <Bar dataKey="cv_accuracy" name="CV Acc %" fill="#2563eb" radius={[3, 3, 0, 0]} />
                <Bar dataKey="macro_f1" name="Macro F1 %" fill="#059669" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="panel p-6">
          <h2 className="text-base font-bold text-neutral-950">Feature Importance</h2>
          <p className="mb-4 text-xs text-neutral-500">Most influential signals for predicting box-office tier</p>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={m.feature_importance.slice(0, 10)} layout="vertical" margin={{ top: 0, right: 20, left: 20, bottom: 0 }}>
                <XAxis type="number" unit="%" tick={{ fill: '#6b7280', fontSize: 10 }} />
                <YAxis type="category" dataKey="feature" width={125} tick={{ fill: '#374151', fontSize: 10 }} />
                <Tooltip formatter={(v) => [`${v}%`, 'Importance']} contentStyle={{ backgroundColor: '#fff', border: '1px solid #d4d4d8', borderRadius: '6px', fontSize: '12px' }} />
                <Bar dataKey="importance" fill="#d97706" radius={[0, 3, 3, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        <div className="panel p-6 lg:col-span-6">
          <h2 className="text-base font-bold text-neutral-950">Confusion Matrix</h2>
          <p className="mb-4 text-xs text-neutral-500">Rows = Actual class · Columns = Predicted class</p>
          <div className="overflow-x-auto">
            <table className="w-full border-separate border-spacing-1 text-center text-xs">
              <thead>
                <tr>
                  <th className="p-2 text-left text-[10px] font-medium uppercase text-neutral-500">Actual / Pred</th>
                  {classes.map((c) => (
                    <th key={c} className="p-2 font-semibold text-neutral-700">{c}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {cm.map((row, rIdx) => (
                  <tr key={classes[rIdx]}>
                    <td className="p-2 text-left font-semibold text-neutral-700">{classes[rIdx]}</td>
                    {row.map((val, cIdx) => {
                      const intensity = val / maxCmVal
                      const isDiag = rIdx === cIdx
                      const bg = isDiag
                        ? `rgba(5, 150, 105, ${0.12 + intensity * 0.45})`
                        : `rgba(220, 38, 38, ${0.04 + intensity * 0.25})`
                      return (
                        <td key={cIdx} style={{ backgroundColor: bg }} className="rounded border border-neutral-200 p-3 text-sm font-bold text-neutral-900">
                          {val}
                        </td>
                      )
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="panel p-6 lg:col-span-6">
          <h2 className="text-base font-bold text-neutral-950">Per-Class Report</h2>
          <p className="mb-4 text-xs text-neutral-500">Flop (&lt;1x), Average (1–2x), Hit (2–3.5x), Blockbuster (≥3.5x)</p>
          <table className="w-full text-left text-sm">
            <thead className="border-b border-neutral-200 text-xs font-medium text-neutral-500">
              <tr>
                <th className="py-2">Class</th>
                <th className="py-2 text-right">Precision</th>
                <th className="py-2 text-right">Recall</th>
                <th className="py-2 text-right">F1</th>
                <th className="py-2 text-right">Support</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-neutral-100">
              {m.per_class_metrics.map((r) => (
                <tr key={r.label}>
                  <td className="py-2.5 font-semibold" style={{ color: VERDICT_STYLES[r.label]?.hex }}>{r.label}</td>
                  <td className="py-2.5 text-right text-neutral-700">{r.precision}%</td>
                  <td className="py-2.5 text-right text-neutral-700">{r.recall}%</td>
                  <td className="py-2.5 text-right font-semibold text-neutral-950">{r.f1}%</td>
                  <td className="py-2.5 text-right text-neutral-500">{r.support}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="panel p-6">
          <h2 className="text-base font-bold text-neutral-950">Hit Rate by Genre</h2>
          <p className="mb-4 text-xs text-neutral-500">Share of movies with ROI ≥ 2.0x</p>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={m.genre_stats} margin={{ top: 8, right: 8, left: -16, bottom: 24 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                <XAxis dataKey="genre" angle={-30} textAnchor="end" interval={0} tick={{ fill: '#374151', fontSize: 10 }} />
                <YAxis unit="%" tick={{ fill: '#6b7280', fontSize: 10 }} />
                <Tooltip formatter={(v) => [`${v}%`, 'Hit Rate']} contentStyle={{ backgroundColor: '#fff', border: '1px solid #d4d4d8', borderRadius: '6px', fontSize: '12px' }} />
                <Bar dataKey="hit_rate" fill="#2563eb" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="panel p-6">
          <h2 className="text-base font-bold text-neutral-950">Release Month Seasonality</h2>
          <p className="mb-4 text-xs text-neutral-500">Average revenue ($M, left) vs. Hit Rate (%, right)</p>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={m.seasonality} margin={{ top: 12, right: 16, left: -8, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                <XAxis dataKey="month" tick={{ fill: '#374151', fontSize: 11 }} />
                <YAxis yAxisId="left" domain={[0, (dataMax) => Math.ceil((dataMax + 20) / 20) * 20]} tick={{ fill: '#d97706', fontSize: 10 }} />
                <YAxis yAxisId="right" orientation="right" domain={[0, 100]} unit="%" tick={{ fill: '#059669', fontSize: 10 }} />
                <Tooltip contentStyle={{ backgroundColor: '#fff', border: '1px solid #d4d4d8', borderRadius: '6px', fontSize: '12px' }} />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
                <Line yAxisId="left" type="monotone" dataKey="avg_revenue_m" name="Avg Revenue ($M)" stroke="#d97706" strokeWidth={2} dot={{ r: 3 }} />
                <Line yAxisId="right" type="monotone" dataKey="hit_rate" name="Hit Rate (%)" stroke="#059669" strokeWidth={2} dot={{ r: 3 }} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="panel p-6">
        <h2 className="text-base font-bold text-neutral-950">Budget vs. Revenue (280 Sampled Movies)</h2>
        <p className="mb-4 text-xs text-neutral-500">Colored by actual box-office outcome ($ Millions)</p>
        <div className="h-72 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <ScatterChart margin={{ top: 10, right: 20, bottom: 10, left: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
              <XAxis type="number" dataKey="budget_m" name="Budget" unit="M" tick={{ fill: '#525252', fontSize: 11 }} />
              <YAxis type="number" dataKey="revenue_m" name="Revenue" unit="M" tick={{ fill: '#525252', fontSize: 11 }} />
              <ZAxis range={[36, 36]} />
              <Tooltip
                cursor={{ strokeDasharray: '3 3' }}
                contentStyle={{ backgroundColor: '#fff', border: '1px solid #d4d4d8', borderRadius: '6px', fontSize: '12px' }}
                formatter={(val, name) => [`$${val}M`, name]}
                labelFormatter={(_, payload) => payload?.[0]?.payload?.title || ''}
              />
              <Scatter name="Movies" data={m.budget_revenue_scatter}>
                {m.budget_revenue_scatter.map((pt, i) => (
                  <Cell key={i} fill={VERDICT_STYLES[pt.verdict]?.hex || '#64748b'} fillOpacity={0.75} />
                ))}
              </Scatter>
            </ScatterChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  )
}
