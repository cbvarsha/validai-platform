import { api, type RTMRow } from '../lib/api'
import { useRole } from '../lib/role'
import { useAsync } from '../lib/hooks'
import { Badge } from '../components/Badge'
import { EmptyState, ErrorBox, Loading, btnPrimary, btnSecondary } from '../components/ui'

function asStrings(v: unknown): string[] {
  if (!v) return []
  if (Array.isArray(v)) {
    return v.map((x) => (typeof x === 'string' ? x : (x as { title?: string; test_id?: string }).title || (x as { test_id?: string }).test_id || JSON.stringify(x)))
  }
  return [String(v)]
}

function rowCovered(row: RTMRow): boolean {
  if (typeof row.covered === 'boolean') return row.covered
  return (row.tests?.length ?? 0) > 0
}

export default function RTMPage() {
  const { projectId } = useRole()
  const rtm = useAsync(
    () => (projectId ? api.getRtm(projectId) : Promise.resolve([] as RTMRow[])),
    [projectId],
  )

  if (!projectId) {
    return (
      <div className="space-y-6">
        <h1 className="text-2xl font-bold text-navy-900">Requirements Traceability Matrix</h1>
        <EmptyState title="No project selected" body="Load the demo project or create a project first, then view traceability here." />
      </div>
    )
  }

  const uncovered = rtm.data?.filter((r) => !rowCovered(r)).length ?? 0

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3 no-print">
        <div>
          <h1 className="text-2xl font-bold text-navy-900">Requirements Traceability Matrix</h1>
          <p className="text-sm text-slate-500">
            Requirement → Risks → Tests → Results → Defects. Uncovered requirements are highlighted.
          </p>
        </div>
        <div className="flex gap-2">
          <a href={api.rtmExportUrl(projectId)} className={btnPrimary} download>
            Export CSV
          </a>
          <button onClick={() => window.print()} className={btnSecondary}>
            Print / Save as PDF
          </button>
        </div>
      </div>

      {rtm.loading && <Loading label="Loading traceability matrix…" />}
      {rtm.error && <ErrorBox message={rtm.error} onRetry={rtm.reload} />}

      {!rtm.loading && !rtm.error && rtm.data && rtm.data.length === 0 && (
        <EmptyState
          title="Nothing to trace yet"
          body="Add requirements, generate risks and test cases, then the matrix will show coverage here."
        />
      )}

      {rtm.data && rtm.data.length > 0 && (
        <>
          <p className="text-sm text-slate-600">
            {rtm.data.length} requirements traced ·{' '}
            <span className={uncovered > 0 ? 'font-bold text-red-700' : 'font-bold text-emerald-700'}>
              {uncovered} uncovered
            </span>
          </p>
          <div className="print-area overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
            <table className="min-w-full text-sm">
              <thead className="bg-navy-900 text-white">
                <tr>
                  <th className="px-4 py-3 text-left">Requirement</th>
                  <th className="px-4 py-3 text-left">Risks</th>
                  <th className="px-4 py-3 text-left">Tests</th>
                  <th className="px-4 py-3 text-left">Results</th>
                  <th className="px-4 py-3 text-left">Defects</th>
                  <th className="px-4 py-3 text-left">Coverage</th>
                </tr>
              </thead>
              <tbody>
                {rtm.data.map((row, i) => {
                  const covered = rowCovered(row)
                  const risks = asStrings(row.risks)
                  const tests = asStrings(row.tests)
                  const results = asStrings(row.test_results)
                  const defects = asStrings(row.defects)
                  return (
                    <tr key={row.requirement_id || i} className={`border-t border-slate-100 align-top ${covered ? '' : 'bg-red-50'}`}>
                      <td className="px-4 py-3">
                        <p className="font-bold text-teal-700">{row.req_id || row.requirement_id}</p>
                        <p className="font-semibold text-navy-900">{row.requirement_title || row.title}</p>
                      </td>
                      <td className="px-4 py-3 text-slate-600">{risks.length ? risks.join(', ') : '—'}</td>
                      <td className="px-4 py-3 text-slate-600">{tests.length ? tests.join(', ') : '—'}</td>
                      <td className="px-4 py-3 text-slate-600">{results.length ? results.join(', ') : '—'}</td>
                      <td className="px-4 py-3 text-slate-600">{defects.length ? defects.join(', ') : '—'}</td>
                      <td className="px-4 py-3">
                        {covered ? <Badge tone="green">Covered</Badge> : <Badge tone="red">Uncovered</Badge>}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  )
}
