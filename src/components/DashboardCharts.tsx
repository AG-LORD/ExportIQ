import type { ReactNode } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import type { DashboardChartItem, DashboardOverview } from '../types/dashboard'

const tooltipStyle = {
  borderRadius: '12px',
  border: '1px solid #e2e8f0',
  boxShadow: '0 10px 30px rgba(15, 23, 42, 0.08)',
  fontSize: '12px',
}
const chartPalette = ['#4f46e5', '#10b981', '#f59e0b', '#ec4899', '#0ea5e9', '#8b5cf6']
const statusColors: Record<string, string> = {
  Sent: '#10b981',
  Failed: '#f43f5e',
  Pending: '#f59e0b',
  'Delivery status unknown': '#64748b',
}

function ChartCard({
  title,
  subtitle,
  children,
  className = '',
}: {
  title: string
  subtitle: string
  children: ReactNode
  className?: string
}) {
  return (
    <section className={`rounded-2xl border border-slate-200/80 bg-white p-5 shadow-sm ${className}`}>
      <div className="mb-5">
        <h2 className="text-base font-semibold text-slate-900">{title}</h2>
        <p className="mt-1 text-xs text-slate-400">{subtitle}</p>
      </div>
      {children}
    </section>
  )
}

function EmptyChart({ message, height }: { message: string; height: string }) {
  return (
    <div className={`flex ${height} items-center justify-center rounded-xl bg-slate-50 text-sm text-slate-500`}>
      {message}
    </div>
  )
}

function colorize(items: DashboardChartItem[]) {
  return items.map((item, index) => ({
    ...item,
    color: statusColors[item.name] ?? chartPalette[index % chartPalette.length],
  }))
}

function Legend({ data }: { data: ReturnType<typeof colorize> }) {
  return (
    <div className="mt-4 flex flex-wrap justify-center gap-x-4 gap-y-2">
      {data.map((item) => (
        <div key={item.name} className="flex items-center gap-1.5 text-xs text-slate-500">
          <span className="h-2 w-2 rounded-full" style={{ backgroundColor: item.color }} />
          {item.name}
        </div>
      ))}
    </div>
  )
}

export function DashboardCharts({ overview }: { overview: DashboardOverview }) {
  const buyerTypeData = colorize(overview.leads_by_buyer_type)
  const countryData = overview.leads_by_country
  const sourceData = colorize(overview.leads_by_source)
  const emailStatusData = colorize(overview.email_attempts_by_status)

  return (
    <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
      <ChartCard
        title="Lead acquisition trend"
        subtitle="Daily lead records created over the last 7 days"
        className="xl:col-span-8"
      >
        {overview.stats.total_leads === 0 ? (
          <EmptyChart message="No lead records yet." height="h-[280px]" />
        ) : (
          <div className="h-[280px]">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={overview.lead_acquisition_trend} margin={{ top: 10, right: 12, left: -20, bottom: 0 }}>
                <CartesianGrid strokeDasharray="4 4" vertical={false} stroke="#f1f5f9" />
                <XAxis dataKey="date" tickLine={false} axisLine={false} tick={{ fill: '#94a3b8', fontSize: 11 }} />
                <YAxis tickLine={false} axisLine={false} allowDecimals={false} tick={{ fill: '#94a3b8', fontSize: 11 }} />
                <Tooltip contentStyle={tooltipStyle} />
                <Line
                  type="monotone"
                  dataKey="leads"
                  stroke="#4f46e5"
                  strokeWidth={3}
                  dot={{ fill: '#ffffff', stroke: '#4f46e5', strokeWidth: 2, r: 4 }}
                  activeDot={{ r: 6 }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        )}
      </ChartCard>

      <ChartCard title="Buyer type" subtitle="Stored buyer classifications" className="xl:col-span-4">
        {buyerTypeData.length === 0 ? (
          <EmptyChart message="No lead records yet." height="h-[220px]" />
        ) : (
          <>
            <div className="h-[220px]">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={buyerTypeData} dataKey="value" nameKey="name" innerRadius={58} outerRadius={82} paddingAngle={3}>
                    {buyerTypeData.map((item) => <Cell key={item.name} fill={item.color} />)}
                  </Pie>
                  <Tooltip contentStyle={tooltipStyle} />
                </PieChart>
              </ResponsiveContainer>
            </div>
            <Legend data={buyerTypeData} />
          </>
        )}
      </ChartCard>

      <ChartCard title="Leads by country" subtitle="Saved lead records grouped by country" className="xl:col-span-7">
        {countryData.length === 0 ? (
          <EmptyChart message="No lead records yet." height="h-[300px]" />
        ) : (
          <div className="h-[300px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={countryData} layout="vertical" margin={{ top: 0, right: 20, left: 20, bottom: 0 }}>
                <CartesianGrid strokeDasharray="4 4" horizontal={false} stroke="#f1f5f9" />
                <XAxis type="number" allowDecimals={false} tickLine={false} axisLine={false} tick={{ fill: '#94a3b8', fontSize: 11 }} />
                <YAxis
                  type="category"
                  dataKey="name"
                  tickLine={false}
                  axisLine={false}
                  width={110}
                  tick={{ fill: '#64748b', fontSize: 11 }}
                />
                <Tooltip contentStyle={tooltipStyle} />
                <Bar dataKey="value" fill="#4f46e5" radius={[0, 6, 6, 0]} barSize={16} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </ChartCard>

      <ChartCard title="Lead sources" subtitle="Recorded lead source, including unspecified sources" className="xl:col-span-5">
        {sourceData.length === 0 ? (
          <EmptyChart message="No lead records yet." height="h-[220px]" />
        ) : (
          <>
            <div className="h-[220px]">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={sourceData} dataKey="value" nameKey="name" innerRadius={52} outerRadius={82} paddingAngle={2}>
                    {sourceData.map((item) => <Cell key={item.name} fill={item.color} />)}
                  </Pie>
                  <Tooltip contentStyle={tooltipStyle} />
                </PieChart>
              </ResponsiveContainer>
            </div>
            <Legend data={sourceData} />
          </>
        )}
      </ChartCard>

      <ChartCard title="Email attempts by recorded status" subtitle="Counts from persisted email history records" className="xl:col-span-12">
        {emailStatusData.length === 0 ? (
          <EmptyChart message="No email attempts recorded yet." height="h-[180px]" />
        ) : (
          <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
            {emailStatusData.map((item) => (
              <div key={item.name} className="rounded-xl border border-slate-100 bg-slate-50/70 p-4">
                <div className="flex items-center gap-2">
                  <span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: item.color }} />
                  <span className="text-xs font-medium text-slate-500">{item.name}</span>
                </div>
                <p className="mt-2 text-xl font-bold text-slate-900">{item.value.toLocaleString()}</p>
              </div>
            ))}
          </div>
        )}
      </ChartCard>
    </div>
  )
}
