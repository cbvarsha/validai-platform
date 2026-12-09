import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type Project } from '../lib/api'
import { ApiError } from '../lib/api'
import { useRole } from '../lib/role'
import { useAsync } from '../lib/hooks'
import { StatCard } from '../components/StatCard'
import { Badge, StatusBadge } from '../components/Badge'
import { EmptyState, ErrorBox, Loading, btnNavy, btnPrimary } from '../components/ui'

function BarChart({ data }: { data: Record<string, number> }) {
  const entries = Object.entries(data)
  const max = Math.max(1, ...entries.map(([, v]) => v))
  const colors: Record<string, string> = {
    High: '#dc2626',
    Medium: '#d97706',
    Low: '#059669',
    Critical: '#7f1d1d',
  }
  if (entries.length === 0) return <p className="text-sm text-slate-500">No risks recorded yet.</p>
  return (
    <div className="space-y-2">
      {entries.map(([label, value]) => (
        <div key={label} className="flex items-center gap-3">
          <span className="w-20 text-sm font-medium text-slate-600">{label}</span>
          <div className="h-5 flex-1 rounded bg-slate-100">
            <div
              className="h-5 rounded"
              style={{ width: `${(value / max) * 100}%`, backgroundColor: colors[label] || '#0f766e' }}
            />
          </div>
          <span className="w-8 text-right text-sm font-bold text-navy-900">{value}</span>
        </div>
      ))}
    </div>
  )
}

export default function DashboardPage() {
  const { projectId, setProjectId } = useRole()
  const [seedMsg, setSeedMsg] = useState<string | null>(null)
  const [seeding, setSeeding] = useState(false)
  const [seedError, setSeedError] = useState<string | null>(null)

  const projects = useAsync(() => api.listProjects(), [])
  const dashboard = useAsync(
    () => (projectId ? api.getDashboard(projectId) : Promise.resolve(null)),
    [projectId],
  )

  const selected = projects.data?.find((p) => p.id === projectId)

  const loadDemo = async () => {
    setSeeding(true)
    setSeedError(null)
    setSeedMsg(null)
    try {
      const p: Project = await api.seedDemo()
      setProjectId(p.id)
      setSeedMsg(`Demo project “${p.name}” loaded and selected.`)
      projects.reload()
      dashboard.reload()
    } catch (e) {
      setSeedError(e instanceof ApiError ? e.message : 'Failed to load the demo project. Is the backend running on http://localhost:8000?')
    } finally {
      setSeeding(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-navy-900">Validation Dashboard</h1>
          <p className="text-sm text-slate-500">
            Release readiness, coverage and risk at a glance for the selected project.
          </p>
        </div>
        <button onClick={loadDemo} disabled={seeding} className={btnNavy}>
          {seeding ? 'Loading demo…' : 'Load demo project'}
        </button>
      </div>

      {seedMsg && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-emerald-800">{seedMsg}</div>
      )}
      {seedError && <ErrorBox message={seedError} />}

      {!projectId ? (
        <EmptyState
          title="No project selected"
          body="Load the demo project or create a project to see validation progress, coverage and readiness here."
          action={
            <div className="flex justify-center gap-3">
              <button onClick={loadDemo} disabled={seeding} className={btnPrimary}>
                Load demo project
              </button>
              <Link to="/projects" className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50">
                Create a project
              </Link>
            </div>
          }
        />
      ) : dashboard.loading ? (
        <Loading label="Loading dashboard…" />
      ) : dashboard.error ? (
        <ErrorBox message={dashboard.error} onRetry={dashboard.reload} />
      ) : dashboard.data ? (
        <>
          <div className="flex flex-wrap items-center gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="flex-1">
              <p className="text-lg font-bold text-navy-900">{selected?.name}</p>
              <p className="text-sm text-slate-500">{selected?.description}</p>
              <p className="mt-1 text-sm text-slate-500">System type: {selected?.system_type || '—'}</p>
            </div>
            {selected && <StatusBadge status={selected.status} />}
          </div>

          <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
            <StatCard label="Requirements" value={dashboard.data.counts.requirements ?? 0} />
            <StatCard label="Risks" value={dashboard.data.counts.risks ?? 0} />
            <StatCard label="Test cases" value={dashboard.data.counts.test_cases ?? 0} />
            <StatCard label="Coverage" value={`${dashboard.data.coverage_pct ?? 0}%`} sub="requirements with ≥1 test" />
          </div>

          <div className="grid gap-4 lg:grid-cols-2">
            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <h2 className="font-bold text-navy-900">Risk distribution</h2>
              <div className="mt-4">
                <BarChart data={dashboard.data.risk_distribution || {}} />
              </div>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <h2 className="font-bold text-navy-900">Test execution</h2>
              <div className="mt-4 space-y-2">
                {Object.entries(dashboard.data.test_results || {}).length === 0 ? (
                  <p className="text-sm text-slate-500">No test results yet — run test cases from the Test Scripts page.</p>
                ) : (
                  Object.entries(dashboard.data.test_results as Record<string, number>).map(([k, v]) => (
                    <div key={k} className="flex items-center justify-between border-b border-slate-100 pb-2">
                      <span className="text-sm font-medium text-slate-600">{k}</span>
                      <span className="text-sm font-bold text-navy-900">{v}</span>
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <h2 className="font-bold text-navy-900">Release readiness</h2>
            <p className="mt-2 text-slate-700">{dashboard.data.readiness || 'Readiness not yet assessed.'}</p>
            {dashboard.data.gaps && dashboard.data.gaps.length > 0 && (
              <>
                <h3 className="mt-4 font-semibold text-navy-900">Gaps to close before release</h3>
                <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-slate-600">
                  {dashboard.data.gaps.map((g, i) => (
                    <li key={i}>{g}</li>
                  ))}
                </ul>
              </>
            )}
            {(!dashboard.data.gaps || dashboard.data.gaps.length === 0) && (
              <p className="mt-2 text-sm text-emerald-700">No open gaps reported.</p>
            )}
            <p className="mt-4 rounded-lg bg-amber-50 border border-amber-200 p-3 text-sm text-amber-800">
              Readiness is advisory only. AI never approves a release — a human QA Reviewer or
              Administrator must approve the project on the QA &amp; Approvals page.
            </p>
          </div>
        </>
      ) : null}

      {projects.error && <ErrorBox message={projects.error} onRetry={projects.reload} />}
      <Badge tone="slate">Tip: switch roles in the header to see role-based permissions.</Badge>
    </div>
  )
}
