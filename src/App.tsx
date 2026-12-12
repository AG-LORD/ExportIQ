import { Bell, ChevronDown, Search } from 'lucide-react'
import { useState } from 'react'
import { PageRenderer } from './components/PageRenderer'
import { Sidebar } from './components/Sidebar'
import type { PageId } from './navigation'

function App() {
  const [activePage, setActivePage] = useState<PageId>('overview')

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <div className="flex min-h-screen">
        <Sidebar activePage={activePage} onNavigate={setActivePage} />

        <main className="min-w-0 flex-1">
          <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/90 backdrop-blur-xl">
            <div className="flex h-20 items-center justify-between gap-4 px-5 pl-16 lg:px-8 lg:pl-8">
              <div className="hidden max-w-md flex-1 md:block">
                <label className="relative block">
                  <Search className="absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
                  <input
                    type="search"
                    placeholder="Search leads, companies, campaigns..."
                    className="w-full rounded-xl border border-slate-200 bg-slate-50 py-2.5 pl-10 pr-4 text-sm outline-none transition placeholder:text-slate-400 focus:border-indigo-300 focus:bg-white focus:ring-4 focus:ring-indigo-50"
                  />
                </label>
              </div>

              <div className="ml-auto flex items-center gap-2">
                <button
                  type="button"
                  className="relative rounded-xl border border-slate-200 p-2.5 text-slate-500 hover:bg-slate-50"
                  aria-label="Notifications"
                >
                  <Bell className="h-5 w-5" />
                  <span className="absolute right-2 top-2 h-2 w-2 rounded-full border-2 border-white bg-rose-500" />
                </button>
                <button
                  type="button"
                  className="hidden items-center gap-2 rounded-xl border border-slate-200 px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 sm:flex"
                >
                  <span className="flex h-7 w-7 items-center justify-center rounded-full bg-slate-900 text-xs font-semibold text-white">
                    AR
                  </span>
                  Aarya Rao
                  <ChevronDown className="h-4 w-4 text-slate-400" />
                </button>
              </div>
            </div>
          </header>

          <div className="mx-auto max-w-[1600px] p-5 lg:p-8">
            <PageRenderer page={activePage} onNavigate={setActivePage} />
          </div>
        </main>
      </div>
    </div>
  )
}

export default App
