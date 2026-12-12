import type { DashboardMetric } from '../types/dashboard'

const accentStyles = {
  indigo: 'bg-indigo-50 text-indigo-600',
  emerald: 'bg-emerald-50 text-emerald-600',
  amber: 'bg-amber-50 text-amber-600',
  rose: 'bg-rose-50 text-rose-600',
  sky: 'bg-sky-50 text-sky-600',
}

export function MetricCard({ metric }: { metric: DashboardMetric }) {
  const Icon = metric.icon

  return (
    <article className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-sm transition hover:-translate-y-0.5 hover:shadow-md">
      <div className="flex items-start justify-between">
        <div className={`rounded-xl p-2.5 ${accentStyles[metric.accent]}`}>
          <Icon className="h-5 w-5" />
        </div>
      </div>
      <p className="mt-5 text-2xl font-bold tracking-tight text-slate-900">{metric.value.toLocaleString()}</p>
      <p className="mt-1 text-sm font-medium text-slate-500">{metric.label}</p>
    </article>
  )
}
