import { AlertCircle, CheckCircle2, LoaderCircle, Settings2, ShieldCheck } from 'lucide-react'
import { useEffect, useState } from 'react'
import { API_BASE_URL, api } from '../api'
import type { BackendHealth } from '../types/reports'
import type { GmailConnectionStatus } from '../types/outreach'

type LoadState<T> = { status: 'loading' } | { status: 'available'; value: T } | { status: 'unavailable'; message: string }

function IntegrationState({ state }: { state: LoadState<unknown> }) {
  if (state.status === 'loading') {
    return <span className="inline-flex items-center gap-1.5 text-sm text-slate-500"><LoaderCircle className="h-4 w-4 animate-spin" />Checking</span>
  }
  if (state.status === 'unavailable') {
    return <span className="inline-flex items-center gap-1.5 text-sm text-amber-700"><AlertCircle className="h-4 w-4" />Unavailable</span>
  }
  return <span className="inline-flex items-center gap-1.5 text-sm text-emerald-700"><CheckCircle2 className="h-4 w-4" />Available</span>
}

export function SettingsPage() {
  const [health, setHealth] = useState<LoadState<BackendHealth>>({ status: 'loading' })
  const [gmail, setGmail] = useState<LoadState<GmailConnectionStatus>>({ status: 'loading' })

  useEffect(() => {
    let active = true
    api.health()
      .then((value) => { if (active) setHealth({ status: 'available', value }) })
      .catch((error: unknown) => {
        if (active) setHealth({ status: 'unavailable', message: error instanceof Error ? error.message : 'Health check failed' })
      })
    api.gmail.status()
      .then((value) => { if (active) setGmail({ status: 'available', value }) })
      .catch((error: unknown) => {
        if (active) setGmail({ status: 'unavailable', message: error instanceof Error ? error.message : 'Gmail status check failed' })
      })
    return () => {
      active = false
    }
  }, [])

  return (
    <div className="space-y-6">
      <header>
        <p className="text-xs font-bold uppercase tracking-[0.18em] text-indigo-600">Workspace</p>
        <h1 className="mt-2 text-2xl font-bold tracking-tight text-slate-950 sm:text-3xl">Settings</h1>
        <p className="mt-2 text-sm text-slate-500">Application configuration and integration state reported by the running services.</p>
      </header>

      <section className="overflow-hidden rounded-2xl border border-slate-200/80 bg-white shadow-sm">
        <div className="flex items-center gap-3 border-b border-slate-100 px-5 py-4">
          <Settings2 className="h-5 w-5 text-indigo-600" />
          <h2 className="font-semibold text-slate-900">Application</h2>
        </div>
        <dl className="divide-y divide-slate-100 px-5">
          <div className="flex flex-col gap-1 py-4 sm:flex-row sm:justify-between">
            <dt className="text-sm font-medium text-slate-600">Backend API</dt>
            <dd className="break-all text-sm text-slate-700">{API_BASE_URL}</dd>
          </div>
          <div className="flex flex-col gap-1 py-4 sm:flex-row sm:items-center sm:justify-between">
            <dt className="text-sm font-medium text-slate-600">API and database health</dt>
            <dd>
              {health.status === 'available' ? (
                <span className="text-sm text-emerald-700">{health.value.status} · database {health.value.database}</span>
              ) : (
                <span title={health.status === 'unavailable' ? health.message : undefined}><IntegrationState state={health} /></span>
              )}
            </dd>
          </div>
        </dl>
      </section>

      <section className="overflow-hidden rounded-2xl border border-slate-200/80 bg-white shadow-sm">
        <div className="flex items-center gap-3 border-b border-slate-100 px-5 py-4">
          <ShieldCheck className="h-5 w-5 text-indigo-600" />
          <h2 className="font-semibold text-slate-900">Integrations</h2>
        </div>
        <dl className="divide-y divide-slate-100 px-5">
          <div className="flex flex-col gap-2 py-4 sm:flex-row sm:items-center sm:justify-between">
            <dt className="text-sm font-medium text-slate-600">Gmail</dt>
            <dd className="text-right">
              {gmail.status === 'available' ? (
                <div>
                  <span className={`text-sm font-medium ${gmail.value.connected ? 'text-emerald-700' : 'text-slate-500'}`}>
                    {gmail.value.connected ? 'Connected' : 'Not connected'}
                  </span>
                  {gmail.value.connected && gmail.value.account_email && <p className="mt-1 text-xs text-slate-500">{gmail.value.account_email}</p>}
                </div>
              ) : <span title={gmail.status === 'unavailable' ? gmail.message : undefined}><IntegrationState state={gmail} /></span>}
            </dd>
          </div>
          <div className="flex flex-col gap-1 py-4 sm:flex-row sm:items-center sm:justify-between">
            <dt className="text-sm font-medium text-slate-600">Google Places and Gemini</dt>
            <dd className="text-sm text-slate-500">Credentials are backend-only; the current API does not expose their configuration status.</dd>
          </div>
        </dl>
      </section>
      <p className="text-xs text-slate-400">Secrets and OAuth tokens are not displayed in this interface.</p>
    </div>
  )
}
