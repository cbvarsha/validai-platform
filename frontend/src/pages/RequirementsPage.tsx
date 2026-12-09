import { useState, type FormEvent } from 'react'
import { api, type AIAnalysis, type Requirement } from '../lib/api'
import { useRole } from '../lib/role'
import { useAsync, formatError } from '../lib/hooks'
import { Badge, StatusBadge } from '../components/Badge'
import { EmptyState, ErrorBox, Field, Loading, Modal, btnPrimary, btnSecondary, inputCls } from '../components/ui'

function renderOutput(output: AIAnalysis['output']): React.ReactNode {
  if (typeof output === 'string') return <p className="text-sm text-slate-700 whitespace-pre-wrap">{output}</p>
  const entries = Object.entries(output)
  if (entries.length === 0) return <p className="text-sm text-slate-500">No findings returned.</p>
  return (
    <div className="space-y-3">
      {entries.map(([key, value]) => (
        <div key={key}>
          <p className="text-sm font-semibold capitalize text-navy-900">{key.replace(/_/g, ' ')}</p>
          {Array.isArray(value) ? (
            <ul className="mt-1 list-disc pl-5 text-sm text-slate-700">
              {value.map((v, i) => (
                <li key={i}>{typeof v === 'string' ? v : JSON.stringify(v)}</li>
              ))}
            </ul>
          ) : (
            <p className="mt-1 text-sm text-slate-700 whitespace-pre-wrap">
              {typeof value === 'string' ? value : JSON.stringify(value, null, 2)}
            </p>
          )}
        </div>
      ))}
    </div>
  )
}

function isFallback(model: string) {
  return model === 'rule-based-fallback-v1'
}

export default function RequirementsPage() {
  const { projectId } = useRole()
  const reqs = useAsync(
    () => (projectId ? api.listRequirements(projectId) : Promise.resolve([] as Requirement[])),
    [projectId],
  )
  const [showForm, setShowForm] = useState(false)
  const [editing, setEditing] = useState<Requirement | null>(null)
  const [formError, setFormError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)
  const [review, setReview] = useState<AIAnalysis | null>(null)
  const [reviewFor, setReviewFor] = useState<Requirement | null>(null)
  const [reviewing, setReviewing] = useState<string | null>(null)
  const [reviewError, setReviewError] = useState<string | null>(null)

  // form state
  const [reqId, setReqId] = useState('')
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [category, setCategory] = useState('Functional')
  const [priority, setPriority] = useState('Medium')
  const [status, setStatus] = useState('Draft')
  const [criteria, setCriteria] = useState('')

  const openNew = () => {
    setEditing(null)
    setReqId('')
    setTitle('')
    setDescription('')
    setCategory('Functional')
    setPriority('Medium')
    setStatus('Draft')
    setCriteria('')
    setShowForm(true)
  }
  const openEdit = (r: Requirement) => {
    setEditing(r)
    setReqId(r.req_id)
    setTitle(r.title)
    setDescription(r.description)
    setCategory(r.category || 'Functional')
    setPriority(r.priority || 'Medium')
    setStatus(r.status || 'Draft')
    setCriteria(r.acceptance_criteria || '')
    setShowForm(true)
  }

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    if (!projectId) return
    setSaving(true)
    setFormError(null)
    try {
      const data = { req_id: reqId, title, description, category, priority, status, acceptance_criteria: criteria }
      if (editing) await api.updateRequirement(editing.id, data)
      else await api.createRequirement(projectId, data)
      setShowForm(false)
      reqs.reload()
    } catch (err) {
      setFormError(formatError(err))
    } finally {
      setSaving(false)
    }
  }

  const runReview = async (r: Requirement) => {
    if (!projectId) return
    setReviewing(r.id)
    setReviewError(null)
    try {
      const result = await api.aiReview(projectId, r.id)
      setReview(result)
      setReviewFor(r)
    } catch (err) {
      setReviewError(formatError(err))
    } finally {
      setReviewing(null)
    }
  }

  const approve = async (r: Requirement) => {
    try {
      await api.updateRequirement(r.id, { status: 'Approved' })
      reqs.reload()
    } catch (err) {
      setReviewError(formatError(err))
    }
  }

  if (!projectId) {
    return (
      <div className="space-y-6">
        <h1 className="text-2xl font-bold text-navy-900">Requirements</h1>
        <EmptyState
          title="No project selected"
          body="Load the demo project or create a project first, then add requirements here."
        />
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-navy-900">Requirements</h1>
          <p className="text-sm text-slate-500">User and functional requirements with AI review and approval.</p>
        </div>
        <button onClick={openNew} className={btnPrimary}>
          + Add requirement
        </button>
      </div>

      {reviewError && <ErrorBox message={reviewError} />}
      {reqs.loading && <Loading label="Loading requirements…" />}
      {reqs.error && <ErrorBox message={reqs.error} onRetry={reqs.reload} />}

      {!reqs.loading && !reqs.error && reqs.data && reqs.data.length === 0 && (
        <EmptyState
          title="No requirements yet"
          body="Add your first requirement, or load the demo project to see a full set of example requirements."
          action={
            <button onClick={openNew} className={btnPrimary}>
              Add requirement
            </button>
          }
        />
      )}

      <div className="space-y-3">
        {reqs.data?.map((r) => (
          <div key={r.id} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div>
                <p className="text-sm font-bold text-teal-700">{r.req_id}</p>
                <h2 className="text-lg font-bold text-navy-900">{r.title}</h2>
              </div>
              <div className="flex items-center gap-2">
                <Badge tone="navy">{r.category}</Badge>
                <Badge tone={r.priority === 'High' ? 'red' : r.priority === 'Medium' ? 'amber' : 'green'}>
                  {r.priority}
                </Badge>
                <StatusBadge status={r.status} />
              </div>
            </div>
            <p className="mt-2 text-sm text-slate-600">{r.description}</p>
            {r.acceptance_criteria && (
              <p className="mt-2 text-sm text-slate-600">
                <span className="font-semibold text-navy-900">Acceptance criteria: </span>
                {r.acceptance_criteria}
              </p>
            )}
            <div className="mt-4 flex flex-wrap gap-2">
              <button
                onClick={() => runReview(r)}
                disabled={reviewing === r.id}
                className="rounded-lg bg-navy-800 px-3 py-1.5 text-sm font-semibold text-white hover:bg-navy-900 disabled:opacity-50"
              >
                {reviewing === r.id ? 'Reviewing…' : 'AI Review'}
              </button>
              <button onClick={() => openEdit(r)} className={btnSecondary}>
                Edit
              </button>
              {r.status !== 'Approved' && (
                <button
                  onClick={() => approve(r)}
                  className="rounded-lg bg-emerald-600 px-3 py-1.5 text-sm font-semibold text-white hover:bg-emerald-700"
                >
                  Approve
                </button>
              )}
            </div>
          </div>
        ))}
      </div>

      {showForm && (
        <Modal title={editing ? `Edit ${editing.req_id}` : 'Add requirement'} onClose={() => setShowForm(false)}>
          <form onSubmit={submit} className="space-y-4">
            {formError && <ErrorBox message={formError} />}
            <div className="grid grid-cols-2 gap-4">
              <Field label="Requirement ID">
                <input className={inputCls} value={reqId} onChange={(e) => setReqId(e.target.value)} required placeholder="REQ-001" />
              </Field>
              <Field label="Category">
                <select className={inputCls} value={category} onChange={(e) => setCategory(e.target.value)}>
                  <option>Functional</option>
                  <option>Non-functional</option>
                  <option>Security</option>
                  <option>Data integrity</option>
                  <option>Regulatory</option>
                  <option>Usability</option>
                </select>
              </Field>
            </div>
            <Field label="Title">
              <input className={inputCls} value={title} onChange={(e) => setTitle(e.target.value)} required />
            </Field>
            <Field label="Description">
              <textarea className={inputCls} rows={3} value={description} onChange={(e) => setDescription(e.target.value)} required />
            </Field>
            <Field label="Acceptance criteria">
              <textarea className={inputCls} rows={2} value={criteria} onChange={(e) => setCriteria(e.target.value)} placeholder="Testable, measurable criteria…" />
            </Field>
            <div className="grid grid-cols-2 gap-4">
              <Field label="Priority">
                <select className={inputCls} value={priority} onChange={(e) => setPriority(e.target.value)}>
                  <option>High</option>
                  <option>Medium</option>
                  <option>Low</option>
                </select>
              </Field>
              <Field label="Status">
                <select className={inputCls} value={status} onChange={(e) => setStatus(e.target.value)}>
                  <option>Draft</option>
                  <option>In Review</option>
                  <option>Approved</option>
                  <option>Rejected</option>
                </select>
              </Field>
            </div>
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setShowForm(false)} className={btnSecondary}>
                Cancel
              </button>
              <button type="submit" disabled={saving} className={btnPrimary}>
                {saving ? 'Saving…' : editing ? 'Save changes' : 'Add requirement'}
              </button>
            </div>
          </form>
        </Modal>
      )}

      {review && reviewFor && (
        <Modal title={`AI Review — ${reviewFor.req_id}`} onClose={() => { setReview(null); setReviewFor(null) }}>
          <div className="space-y-4">
            <div className="flex flex-wrap items-center gap-2">
              {isFallback(review.model) ? (
                <Badge tone="amber">Rule-based fallback — not an LLM</Badge>
              ) : (
                <Badge tone="teal">LLM: {review.model}</Badge>
              )}
              <span className="text-xs text-slate-500">Prompt version: {review.prompt_version || '—'}</span>
            </div>
            {isFallback(review.model) && (
              <p className="rounded-lg bg-amber-50 border border-amber-200 p-3 text-sm text-amber-800">
                No LLM API key is configured, so this review was produced by the rule-based fallback.
                Findings are advisory — a human reviewer must confirm them.
              </p>
            )}
            {renderOutput(review.output)}
            {review.citations && review.citations.length > 0 && (
              <div>
                <p className="text-sm font-semibold text-navy-900">Citations</p>
                <ul className="mt-1 list-disc pl-5 text-sm text-slate-600">
                  {review.citations.map((c, i) => (
                    <li key={i}>
                      {typeof c === 'string' ? c : `${c.source || ''}${c.topic ? ` — ${c.topic}` : ''}${c.summary ? `: ${c.summary}` : ''}`}
                    </li>
                  ))}
                </ul>
              </div>
            )}
            <p className="text-xs text-slate-500">Reviewed {review.created_at ? new Date(review.created_at).toLocaleString() : ''}</p>
          </div>
        </Modal>
      )}
    </div>
  )
}
