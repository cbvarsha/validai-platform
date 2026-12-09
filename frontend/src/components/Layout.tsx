import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useEffect, useState } from 'react'
import { ApiError, api, type Project, type Role } from '../lib/api'
import { useRole } from '../lib/role'

const NAV = [
  { to: '/', label: 'Dashboard', end: true },
  { to: '/projects', label: 'Projects' },
  { to: '/requirements', label: 'Requirements' },
  { to: '/risks', label: 'Risks' },
  { to: '/tests', label: 'Test Scripts' },
  { to: '/rtm', label: 'RTM' },
  { to: '/qa', label: 'QA & Approvals' },
  { to: '/knowledge', label: 'Knowledge Base' },
]

const ROLES: Role[] = ['Author', 'QA Reviewer', 'Administrator']

export default function Layout() {
  const { role, setRole, name, setName, projectId, setProjectId } = useRole()
  const [projects, setProjects] = useState<Project[]>([])
  const [health, setHealth] = useState<'ok' | 'down' | 'checking'>('checking')
  const navigate = useNavigate()

  useEffect(() => {
    api
      .health()
      .then(() => setHealth('ok'))
      .catch(() => setHealth('down'))
    api
      .listProjects()
      .then((ps) => {
        setProjects(ps)
        if (!projectId && ps.length > 0) setProjectId(ps[0].id)
        if (projectId && !ps.some((p) => p.id === projectId)) setProjectId(ps[0]?.id ?? null)
      })
      .catch((e) => {
        if (e instanceof ApiError) console.warn('Could not load projects:', e.message)
      })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  return (
    <div className="flex min-h-screen">
      <aside className="no-print fixed inset-y-0 left-0 w-64 bg-navy-900 text-white flex flex-col">
        <div className="px-5 py-5 border-b border-navy-700">
          <p className="text-xl font-bold tracking-tight">
            Valid<span className="text-teal-400">AI</span>
          </p>
          <p className="mt-0.5 text-xs text-navy-200">Computerised System Validation</p>
          <p className="mt-1 text-[11px] text-navy-300">GAMP 5 · Annex 11 · 21 CFR Part 11 · ALCOA+</p>
        </div>
        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
          {NAV.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) =>
                `block rounded-lg px-3 py-2 text-sm font-medium ${
                  isActive ? 'bg-teal-600 text-white' : 'text-navy-100 hover:bg-navy-800'
                }`
              }
            >
              {item.label}
            </NavLink>
          ))}
        </nav>
        <div className="px-5 py-4 border-t border-navy-700 text-xs text-navy-200">
          <p>
            API:{' '}
            <span className={health === 'ok' ? 'text-emerald-400' : health === 'down' ? 'text-red-400' : 'text-amber-300'}>
              {health === 'ok' ? 'Connected' : health === 'down' ? 'Unreachable' : 'Checking…'}
            </span>
          </p>
          <p className="mt-1">AI never approves — release requires human approval.</p>
        </div>
      </aside>

      <div className="ml-64 flex-1 flex flex-col min-w-0">
        <header className="no-print sticky top-0 z-40 flex flex-wrap items-center gap-3 border-b border-slate-200 bg-white px-6 py-3 shadow-sm">
          <div className="flex-1 min-w-[200px]">
            <label className="text-xs font-semibold uppercase tracking-wide text-slate-500">Project</label>
            <select
              value={projectId ?? ''}
              onChange={(e) => setProjectId(e.target.value || null)}
              className="mt-0.5 w-full max-w-sm rounded-lg border border-slate-300 px-2 py-1.5 text-sm"
              aria-label="Select project"
            >
              <option value="">— No project selected —</option>
              {projects.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name} ({p.status})
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="text-xs font-semibold uppercase tracking-wide text-slate-500">Your name</label>
            <input
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="mt-0.5 w-40 rounded-lg border border-slate-300 px-2 py-1.5 text-sm"
              placeholder="Your name"
              aria-label="Your name"
            />
          </div>
          <div>
            <label className="text-xs font-semibold uppercase tracking-wide text-slate-500">Role</label>
            <div className="mt-0.5 flex rounded-lg border border-slate-300 overflow-hidden" role="group" aria-label="Role">
              {ROLES.map((r) => (
                <button
                  key={r}
                  onClick={() => setRole(r)}
                  className={`px-3 py-1.5 text-sm font-semibold ${
                    role === r ? 'bg-navy-800 text-white' : 'bg-white text-slate-600 hover:bg-slate-50'
                  }`}
                  aria-pressed={role === r}
                >
                  {r}
                </button>
              ))}
            </div>
          </div>
          <button
            onClick={() => navigate('/projects')}
            className="self-end rounded-lg bg-teal-600 px-3 py-2 text-sm font-semibold text-white hover:bg-teal-700"
          >
            + New Project
          </button>
        </header>

        <main className="flex-1 p-6">
          <Outlet />
        </main>

        <footer className="no-print border-t border-slate-200 bg-white px-6 py-3 text-xs text-slate-500">
          ValidAI — AI-assisted Computerised System Validation. AI output is advisory only; a human
          reviewer must approve every validation artefact. Demo data is fictional.
        </footer>
      </div>
    </div>
  )
}
