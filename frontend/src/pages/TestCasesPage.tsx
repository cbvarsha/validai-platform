import { useState, type FormEvent } from 'react'
import { api, type TestCase } from '../lib/api'
import { useRole } from '../lib/role'
import { useAsync, formatError } from '../lib/hooks'
import { Badge, StatusBadge } from '../components/Badge'
import { EmptyState, ErrorBox, Field, Loading, Modal, btnPrimary, btnSecondary, inputCls } from '../components/ui'

const TYPES = ['functional', 'SIT', 'UAT', 'negative', 'boundary', 'data_integrity', 'access_control']

export default function TestCasesPage() {
  const { projectId } = useRole()
  const tests = useAsync(
    () => (projectId ? api.listTestCases(projectId) : Promise.resolve([] as TestCase[])),
    [projectId],
  )
  const [filter, setFilter] = useState<string>('all')
  const [generating, setGenerating] = useState(false)
  const [actionError, setActionError] = useState<string | null>(null)
  const [executing, setExecuting] = useState<TestCase | null>(null)
  const [execStatus, setExecStatus] = useState<TestCase['status']>('Pass')
  const [actual, setActual] = useState('')
  const [evidence, setEvidence] = useState('')
  const [comments, setComments] = useState('')
  const [saving, setSaving] = useState(false)

  const generate = async () => {
    if (!projectId) return
    setGenerating(true)
    setActionError(null)
    try {
      await api.generateTestCases(projectId)
      tests.reload()
    } catch (err) {
      setActionError(formatError(err))
    } finally {
      setGenerating(false)
    }
  }

  const openExecute = (t: TestCase) => {
    setExecuting(t)
    setExecStatus(t.status === 'Not Run' ? 'Pass' : t.status)
    setActual(t.actual_results || '')
    setEvidence(t.evidence || '')
    setComments(t.reviewer_comments || '')
  }

  const submitExecute = async (e: FormEvent) => {
    e.preventDefault()
    if (!executing) return
    setSaving(true)
    setActionError(null)
    try {
      await api.updateTestCase(executing.id, {
        status: execStatus,
        actual_results: actual,
        evidence,
        reviewer_comments: comments,
      })
      setExecuting(null)
      tests.reload()
    } catch (err) {
      setActionError(formatError(err))
    } finally {
      setSaving(false)
    }
  }

  if (!projectId) {
    return (
      <div className="space-y-6">
        <h1 className="text-2xl font-bold text-navy-900">Test Scripts</h1>
        <EmptyState title="No project selected" body="Load the demo project or create a project first, then generate test scripts here." />
      </div>
    )
  }

  const filtered = tests.data?.filter((t) => filter === 'all' || t.type === filter) ?? []

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-navy-900">Test Scripts</h1>
          <p className="text-sm text-slate-500">Executable test cases linked to requirements and risks.</p>
        </div>
        <button onClick={generate} disabled={generating} className={btnPrimary}>
          {generating ? 'Generating…' : 'Generate test cases (AI)'}
        </button>
      </div>

      {actionError && <ErrorBox message={actionError} />}
      {tests.loading && <Loading label="Loading test cases…" />}
      {tests.error && <ErrorBox message={tests.error} onRetry={tests.reload} />}

      <div className="flex flex-wrap gap-2" role="group" aria-label="Filter by type">
        <button
          onClick={() => setFilter('all')}
          className={`rounded-full px-3 py-1 text-sm font-semibold ${filter === 'all' ? 'bg-navy-800 text-white' : 'bg-white border border-slate-300 text-slate-600'}`}
        >
          All ({tests.data?.length ?? 0})
        </button>
        {TYPES.map((t) => {
          const n = tests.data?.filter((x) => x.type === t).length ?? 0
          return (
            <button
              key={t}
              onClick={() => setFilter(t)}
              className={`rounded-full px-3 py-1 text-sm font-semibold ${filter === t ? 'bg-navy-800 text-white' : 'bg-white border border-slate-300 text-slate-600'}`}
            >
              {t} ({n})
            </button>
          )
        })}
      </div>

      {!tests.loading && !tests.error && tests.data && tests.data.length === 0 && (
        <EmptyState
          title="No test cases yet"
          body="Generate test cases from your requirements and risks with AI, or add requirements first."
          action={
            <button onClick={generate} disabled={generating} className={btnPrimary}>
              Generate test cases (AI)
            </button>
          }
        />
      )}

      <div className="space-y-3">
        {filtered.map((t) => (
          <div key={t.id} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div>
                <p className="text-sm font-bold text-teal-700">{t.test_id}</p>
                <h2 className="font-bold text-navy-900">{t.objective}</h2>
              </div>
              <div className="flex items-center gap-2">
                <Badge tone="navy">{t.type}</Badge>
                <StatusBadge status={t.status} />
              </div>
            </div>
            {t.preconditions && <p className="mt-2 text-sm text-slate-600"><span className="font-semibold">Preconditions: </span>{t.preconditions}</p>}
            {t.test_data && <p className="mt-1 text-sm text-slate-600"><span className="font-semibold">Test data: </span>{t.test_data}</p>}
            {t.steps && t.steps.length > 0 && (
              <ol className="mt-2 list-decimal space-y-1 pl-5 text-sm text-slate-600">
                {t.steps.map((s, i) => (
                  <li key={i}>{s}</li>
                ))}
              </ol>
            )}
            {t.expected_results && <p className="mt-2 text-sm text-slate-600"><span className="font-semibold">Expected: </span>{t.expected_results}</p>}
            {t.actual_results && <p className="mt-1 text-sm text-slate-600"><span className="font-semibold">Actual: </span>{t.actual_results}</p>}
            {t.evidence && <p className="mt-1 text-sm text-slate-600"><span className="font-semibold">Evidence: </span>{t.evidence}</p>}
            {t.reviewer_comments && <p className="mt-1 text-sm italic text-slate-500">Reviewer: {t.reviewer_comments}</p>}
            <div className="mt-4">
              <button onClick={() => openExecute(t)} className={btnSecondary}>
                Execute / record result
              </button>
            </div>
          </div>
        ))}
      </div>

      {filtered.length === 0 && tests.data && tests.data.length > 0 && (
        <EmptyState title={`No ${filter} test cases`} body="Try a different filter, or generate more test cases." />
      )}

      {executing && (
        <Modal title={`Execute ${executing.test_id}`} onClose={() => setExecuting(null)}>
          <form onSubmit={submitExecute} className="space-y-4">
            {actionError && <ErrorBox message={actionError} />}
            <p className="text-sm font-semibold text-navy-900">{executing.objective}</p>
            <Field label="Result">
              <select className={inputCls} value={execStatus} onChange={(e) => setExecStatus(e.target.value as TestCase['status'])}>
                <option>Pass</option>
                <option>Fail</option>
                <option>Blocked</option>
                <option>Not Run</option>
              </select>
            </Field>
            <Field label="Actual results">
              <textarea className={inputCls} rows={3} value={actual} onChange={(e) => setActual(e.target.value)} placeholder="What actually happened when you ran the test?" />
            </Field>
            <Field label="Evidence" hint="Screenshot name, log reference, or file link.">
              <input className={inputCls} value={evidence} onChange={(e) => setEvidence(e.target.value)} placeholder="e.g. screenshot-2026-12-09.png" />
            </Field>
            <Field label="Reviewer comments">
              <textarea className={inputCls} rows={2} value={comments} onChange={(e) => setComments(e.target.value)} />
            </Field>
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setExecuting(null)} className={btnSecondary}>
                Cancel
              </button>
              <button type="submit" disabled={saving} className={btnPrimary}>
                {saving ? 'Saving…' : 'Save result'}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  )
}
