import {
  AlertCircle,
  CheckCircle2,
  Clock3,
  Send,
  Users,
  type LucideIcon,
} from 'lucide-react'
import type { DashboardActivity, DashboardActivityType } from '../types/dashboard'

const activityPresentation: Record<
  DashboardActivityType,
  { icon: LucideIcon; tone: string }
> = {
  lead_created: { icon: Users, tone: 'bg-indigo-50 text-indigo-600' },
  campaign_created: { icon: Send, tone: 'bg-sky-50 text-sky-600' },
  email_sent: { icon: CheckCircle2, tone: 'bg-emerald-50 text-emerald-600' },
  email_failed: { icon: AlertCircle, tone: 'bg-rose-50 text-rose-600' },
  email_pending: { icon: Clock3, tone: 'bg-amber-50 text-amber-600' },
  email_unknown: { icon: AlertCircle, tone: 'bg-slate-100 text-slate-600' },
}

export function RecentActivity({ activities }: { activities: DashboardActivity[] }) {
  return (
    <section className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-sm">
      <div className="mb-5 flex items-center justify-between">
        <div>
          <h2 className="text-base font-semibold text-slate-900">Recent activity</h2>
          <p className="mt-1 text-xs text-slate-400">Latest recorded leads, campaigns, and email attempts</p>
        </div>
      </div>
      {activities.length === 0 ? (
        <p className="py-8 text-center text-sm text-slate-500">No activity recorded yet.</p>
      ) : (
        <div className="space-y-1">
          {activities.map((activity) => {
            const presentation = activityPresentation[activity.type]
            const Icon = presentation.icon
            const occurredAt = new Date(activity.occurred_at)
            const timeLabel = Number.isNaN(occurredAt.getTime())
              ? activity.occurred_at
              : occurredAt.toLocaleString()

            return (
              <div key={activity.id} className="flex items-start gap-3 rounded-xl px-2 py-3 hover:bg-slate-50">
                <div className={`mt-0.5 rounded-lg p-2 ${presentation.tone}`}>
                  <Icon className="h-4 w-4" />
                </div>
                <div className="min-w-0 flex-1">
                  <p className="text-sm font-semibold text-slate-800">{activity.title}</p>
                  <p className="mt-0.5 truncate text-xs text-slate-400">{activity.detail}</p>
                </div>
                <time dateTime={activity.occurred_at} className="whitespace-nowrap text-[11px] text-slate-400">
                  {timeLabel}
                </time>
              </div>
            )
          })}
        </div>
      )}
    </section>
  )
}
