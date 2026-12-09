import { useState } from 'react'
import { api, type Risk } from '../lib/api'
import { useRole } from '../lib/role'
import { useAsync, formatError } from '../lib/hooks'
import { Badge } from '../components/Badge'
import { EmptyState, ErrorBox, Loading, btnPrimary, btnSecondary } from '../components/ui'

function rpsTone(rps: number): string {
  if (rps >= 100) return 'bg-red-600 text-white'
  if (rps >= 50) return 'bg-amber-500 text-white'
  if (rps >= 20) return 'bg-yellow-400 text-slate-900'
  return 'bg-emerald-500 text-white'
}

function rpsBand(rps: number): string {
  if (rps >= 100) return 'Critical'
  if (rps >= 50) return 'High'
  if (rps >= 20) return 'Medium'
  return 'Low'
}

export default function RisksPage() {
  const { projectId, canApprove, role } = useRole()
  const risks = useAsync(
    () => (projectId ? api.listRisks(projectId) : Promise.resolve([] as Risk[])),
    [projectId],
  )
  const [generating, setGenerating] = useState(false)
  const [actionError, setActionError] = useState<string | null>(null)

  const generate = async () => {
    if (!projectId) return
    setGenerating(true)
    setActionError(null)
    try {
      await api.generateRisks(projectId)
      risks.reload()
    } catch (err) {
      setActionError(formatError(err))
    } finally {
      setGenerating(false)
    }
  }

  const setStatus = async (r: Risk, status: string) => {
    try {
      await api.updateRisk(r.id, { status })
      risks.reload()
    } catch (err) {
      setActionError(formatError(err))
    }
  }

  if (!projectId) {
    return (
      <div className="space-y-6">
        <h1 className="text-2xl font-bold text-navy-900">Risks</h1>
        <EmptyState title="No project selected" body="Load the demo project or create a project first, then assess risks here." />
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-navy-900">Risk Assessment</h1>
          <p className="text-sm text-slate-500">
            Failure-mode risks scored S × P × D = RPS. RPS bands: Low &lt; 20, Medium 20–49, High 50–99, Critical ≥ 100.
          </p>
        </div>
        <button onClick={generate} disabled={generating} className={btnPrimary}>
          {generating ? 'Generating…' : 'Generate risks (AI)'}
        </button>
      </div>

      {!canApprove && (
        <p className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm text-amber-800">
          You are signed in as {role}. Only QA Reviewer or Administrator can approve or reject risks — switch role in the header to approve.
        </p>
      )}
      {actionError && <ErrorBox message={actionError} />}
      {risks.loading && <Loading label="Loading risks…" />}
      {risks.error && <ErrorBox message={risks.error} onRetry={risks.reload} />}

      {!risks.loading && !risks.error && risks.data && risks.data.length === 0 && (
        <EmptyState
          title="No risks yet"
          body="Generate risks from your requirements with AI, or add requirements first — risks are assessed against them."
          action={
            <button onClick={generate} disabled={generating} className={btnPrimary}>
              Generate risks (AI)
            </button>
          }
        />
      )}

      {risks.data && risks.data.length > 0 && (
        <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
          <table className="min-w-full text-sm">
            <thead className="bg-navy-900 text-white">
              <tr>
                <th className="px-4 py-3 text-left">Risk</th>
                <th className="px-4 py-3 text-left">Failure scenario</th>
                <th className="px-4 py-3 text-center">S</th>
                <th className="px-4 py-3 text-center">P</th>
                <th className="px-4 py-3 text-center">D</th>
                <th className="px-4 py-3 text-center">RPS</th>
                <th className="px-4 py-3 text-left">Mitigation</th>
                <th className="px-4 py-3 text-left">Status</th>
                <th className="px-4 py-3 text-left">Actions</th>
              </tr>
            </thead>
            <tbody>
              {[...risks.data]
                .sort((a, b) => (b.rps ?? 0) - (a.rps ?? 0))
                .map((r) => (
                  <tr key={r.id} className="border-t border-slate-100 align-top">
                    <td className="px-4 py-3">
                      <p className="font-semibold text-navy-900">{r.title}</p>
                      <p className="text-xs text-slate-500">{r.impact_area}</p>
                      {r.rationale && <p className="mt-1 text-xs italic text-slate-500">Rationale: {r.rationale}</p>}
                      {r.testing_coverage && (
                        <p className="mt-1 text-xs text-slate-500">Test coverage: {r.testing_coverage}</p>
                      )}
                    </td>
                    <td className="px-4 py-3 text-slate-600">{r.failure_scenario}</td>
                    <td className="px-4 py-3 text-center font-semibold">{r.severity}</td>
                    <td className="px-4 py-3 text-center font-semibold">{r.probability}</td>
                    <td className="px-4 py-3 text-center font-semibold">{r.detectability}</td>
                    <td className="px-4 py-3 text-center">
                      <span className={`inline-block rounded-lg px-2.5 py-1 font-bold ${rpsTone(r.rps ?? 0)}`}>
                        {r.rps ?? '—'}
                      </span>
                      <span className="mt-1 block text-xs text-slate-500">{rpsBand(r.rps ?? 0)}</span>
                    </td>
                    <td className="px-4 py-3 text-slate-600">{r.mitigation}</td>
                    <td className="px-4 py-3">
                      <Badge tone={r.status === 'Approved' ? 'green' : r.status === 'Rejected' ? 'red' : 'amber'}>
                        {r.status}
                      </Badge>
                    </td>
                    <td className="px-4 py-3">
                      {canApprove && r.status !== 'Approved' && (
                        <button onClick={() => setStatus(r, 'Approved')} className="mr-2 rounded-lg bg-emerald-600 px-2.5 py-1 text-xs font-semibold text-white hover:bg-emerald-700">
                          Approve
                        </button>
                      )}
                      {canApprove && r.status !== 'Rejected' && (
                        <button onClick={() => setStatus(r, 'Rejected')} className="rounded-lg bg-red-600 px-2.5 py-1 text-xs font-semibold text-white hover:bg-red-700">
                          Reject
                        </button>
                      )}
                      {!canApprove && <span className="text-xs text-slate-400">QA/Admin only</span>}
                    </td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      )}
      <p className="text-xs text-slate-500">
        S = Severity, P = Probability, D = Detectability (each 1–10). RPS = S × P × D. Higher RPS means
        higher priority for mitigation and testing.
      </p>
      <button onClick={generate} disabled={generating} className={btnSecondary}>
        Regenerate risks
      </button>
    </div>
  )
}
