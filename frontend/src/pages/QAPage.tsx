import { useState, type FormEvent } from 'react'
import { api, type Approval, type Project } from '../lib/api'
import { useRole } from '../lib/role'
import { useAsync, formatError } from '../lib/hooks'
import { StatusBadge } from '../components/Badge'
import { EmptyState, ErrorBox, Field, Loading, Modal, btnPrimary, btnSecondary, inputCls } from '../components/ui'

export default function QAPage() {
  const { projectId, canApprove, role, name } = useRole()
  const approvals = useAsync(
    () => (projectId ? api.listApprovals(projectId) : Promise.resolve([] as Approval[])),
    [projectId],
  )
  const audit = useAsync(
    () => (projectId ? api.getAudit(projectId) : Promise.resolve([])),
    [projectId],
  )
  const project = useAsync(
    () => (projectId ? api.getProject(projectId) : Promise.resolve(null as Project | null)),
    [projectId],
  )
  const [actionError, setActionError] = useState<string | null>(null)
  const [showForm, setShowForm] = useState(false)
  const [docType, setDocType] = useState('Validation Plan')
  const [docId, setDocId] = useState('')
  const [comments, setComments] = useState('')
  const [saving, setSaving] = useState(false)
  const [decision, setDecision] = useState<{ approval: Approval; status: 'Approved' | 'Rejected' } | null>(null)
  const [decisionComments, setDecisionComments] = useState('')

  const submitApproval = async (e: FormEvent) => {
    e.preventDefault()
    if (!projectId) return
    setSaving(true)
    setActionError(null)
    try {
      await api.createApproval(projectId, {
        document_type: docType,
        document_id: docId,
        status: 'Pending',
        role,
        reviewer: name,
        comments,
      })
      setShowForm(false)
      setDocId('')
      setComments('')
      approvals.reload()
    } catch (err) {
      setActionError(formatError(err))
    } finally {
      setSaving(false)
    }
  }

  const submitDecision = async (e: FormEvent) => {
    e.preventDefault()
    if (!decision) return
    setSaving(true)
    setActionError(null)
    try {
      await api.updateApproval(decision.approval.id, {
        status: decision.status,
        reviewer: name,
        comments: decisionComments,
      })
      setDecision(null)
      setDecisionComments('')
      approvals.reload()
      audit.reload()
    } catch (err) {
      setActionError(formatError(err))
    } finally {
      setSaving(false)
    }
  }

  const setProjectStatus = async (status: Project['status']) => {
    if (!projectId) return
    setActionError(null)
    try {
      await api.updateProject(projectId, { status })
      project.reload()
      audit.reload()
    } catch (err) {
      setActionError(formatError(err))
    }
  }

  if (!projectId) {
    return (
      <div className="space-y-6">
        <h1 className="text-2xl font-bold text-navy-900">QA &amp; Approvals</h1>
        <EmptyState title="No project selected" body="Load the demo project or create a project first, then manage approvals here." />
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-navy-900">QA &amp; Approvals</h1>
        <p className="text-sm text-slate-500">Human approval workflow and the tamper-evident audit trail.</p>
      </div>

      <div className="rounded-xl border-2 border-teal-600 bg-teal-50 p-4">
        <p className="font-bold text-navy-900">AI never approves.</p>
        <p className="mt-1 text-sm text-slate-700">
          AI reviews, risk scores and generated test scripts are advisory only. A release requires a
          human QA Reviewer or Administrator to approve the validation documents and the project.
          Every approval and change is recorded in the audit trail below.
        </p>
      </div>

      {actionError && <ErrorBox message={actionError} />}
      {!canApprove && (
        <p className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm text-amber-800">
          You are signed in as {role}. Only QA Reviewer or Administrator can approve or reject —
          switch role in the header to act on approvals.
        </p>
      )}

      {/* Project status workflow */}
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="font-bold text-navy-900">Project status workflow</h2>
        <div className="mt-3 flex flex-wrap items-center gap-3">
          {project.data && <StatusBadge status={project.data.status} />}
          <span className="text-sm text-slate-500">Draft → In Review → Approved / Rejected</span>
        </div>
        <div className="mt-4 flex flex-wrap gap-2">
          <button onClick={() => setProjectStatus('In Review')} disabled={!canApprove} className={btnSecondary}>
            Move to In Review
          </button>
          <button onClick={() => setProjectStatus('Approved')} disabled={!canApprove} className="rounded-lg bg-emerald-600 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-700 disabled:opacity-50">
            Approve project
          </button>
          <button onClick={() => setProjectStatus('Rejected')} disabled={!canApprove} className="rounded-lg bg-red-600 px-4 py-2 text-sm font-semibold text-white hover:bg-red-700 disabled:opacity-50">
            Reject project
          </button>
        </div>
        {!canApprove && <p className="mt-2 text-xs text-slate-500">Status changes require QA Reviewer or Administrator.</p>}
      </section>

      {/* Approvals */}
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex items-center justify-between">
          <h2 className="font-bold text-navy-900">Document approvals</h2>
          <button onClick={() => setShowForm(true)} className={btnPrimary}>
            + Request approval
          </button>
        </div>
        {approvals.loading && <Loading label="Loading approvals…" />}
        {approvals.error && <ErrorBox message={approvals.error} onRetry={approvals.reload} />}
        {!approvals.loading && !approvals.error && approvals.data && approvals.data.length === 0 && (
          <p className="mt-3 text-sm text-slate-500">
            No approval requests yet. Request approval for a validation document (plan, risk assessment, test report) to start the QA workflow.
          </p>
        )}
        <div className="mt-3 space-y-3">
          {approvals.data?.map((a) => (
            <div key={a.id} className="rounded-lg border border-slate-200 p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="font-semibold text-navy-900">
                  {a.document_type} — {a.document_id}
                </p>
                <StatusBadge status={a.status} />
              </div>
              <p className="mt-1 text-sm text-slate-600">
                Requested by {a.reviewer || '—'} ({a.role || '—'})
              </p>
              {a.comments && <p className="mt-1 text-sm text-slate-600">Comments: {a.comments}</p>}
              {a.status === 'Pending' && canApprove && (
                <div className="mt-3 flex gap-2">
                  <button
                    onClick={() => { setDecision({ approval: a, status: 'Approved' }); setDecisionComments('') }}
                    className="rounded-lg bg-emerald-600 px-3 py-1.5 text-sm font-semibold text-white hover:bg-emerald-700"
                  >
                    Approve
                  </button>
                  <button
                    onClick={() => { setDecision({ approval: a, status: 'Rejected' }); setDecisionComments('') }}
                    className="rounded-lg bg-red-600 px-3 py-1.5 text-sm font-semibold text-white hover:bg-red-700"
                  >
                    Reject
                  </button>
                </div>
              )}
            </div>
          ))}
        </div>
      </section>

      {/* Audit trail */}
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="font-bold text-navy-900">Audit trail</h2>
        <p className="text-sm text-slate-500">Hash-chained record of who did what, when. Each entry links to the previous entry's hash.</p>
        {audit.loading && <Loading label="Loading audit trail…" />}
        {audit.error && <ErrorBox message={audit.error} onRetry={audit.reload} />}
        {!audit.loading && !audit.error && audit.data && audit.data.length === 0 && (
          <p className="mt-3 text-sm text-slate-500">No audit entries yet — actions on this project will appear here.</p>
        )}
        {audit.data && audit.data.length > 0 && (
          <div className="mt-3 overflow-x-auto">
            <table className="min-w-full text-sm">
              <thead className="bg-slate-100 text-slate-600">
                <tr>
                  <th className="px-3 py-2 text-left">Timestamp</th>
                  <th className="px-3 py-2 text-left">Actor</th>
                  <th className="px-3 py-2 text-left">Action</th>
                  <th className="px-3 py-2 text-left">Entity</th>
                  <th className="px-3 py-2 text-left">Details</th>
                  <th className="px-3 py-2 text-left">Hash</th>
                </tr>
              </thead>
              <tbody>
                {audit.data.map((a) => (
                  <tr key={a.id} className="border-t border-slate-100 align-top">
                    <td className="px-3 py-2 whitespace-nowrap text-slate-600">
                      {a.timestamp ? new Date(a.timestamp).toLocaleString() : '—'}
                    </td>
                    <td className="px-3 py-2">
                      {a.actor} <span className="text-xs text-slate-500">({a.role})</span>
                    </td>
                    <td className="px-3 py-2 font-medium text-navy-900">{a.action}</td>
                    <td className="px-3 py-2 text-slate-600">
                      {a.entity_type} {a.entity_id}
                    </td>
                    <td className="px-3 py-2 text-slate-600">{a.details}</td>
                    <td className="px-3 py-2 font-mono text-xs text-slate-500 break-all">
                      {a.hash ? a.hash.slice(0, 16) + '…' : '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {showForm && (
        <Modal title="Request approval" onClose={() => setShowForm(false)}>
          <form onSubmit={submitApproval} className="space-y-4">
            {actionError && <ErrorBox message={actionError} />}
            <Field label="Document type">
              <select className={inputCls} value={docType} onChange={(e) => setDocType(e.target.value)}>
                <option>Validation Plan</option>
                <option>Requirements Specification</option>
                <option>Risk Assessment</option>
                <option>Test Protocol</option>
                <option>Test Report</option>
                <option>Traceability Matrix</option>
                <option>Validation Summary Report</option>
              </select>
            </Field>
            <Field label="Document ID / reference">
              <input className={inputCls} value={docId} onChange={(e) => setDocId(e.target.value)} required placeholder="e.g. VP-001 v1.0" />
            </Field>
            <Field label="Comments">
              <textarea className={inputCls} rows={3} value={comments} onChange={(e) => setComments(e.target.value)} placeholder="What is being submitted for approval?" />
            </Field>
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setShowForm(false)} className={btnSecondary}>
                Cancel
              </button>
              <button type="submit" disabled={saving} className={btnPrimary}>
                {saving ? 'Submitting…' : 'Submit for approval'}
              </button>
            </div>
          </form>
        </Modal>
      )}

      {decision && (
        <Modal title={`${decision.status === 'Approved' ? 'Approve' : 'Reject'} ${decision.approval.document_type}`} onClose={() => setDecision(null)}>
          <form onSubmit={submitDecision} className="space-y-4">
            <p className="text-sm text-slate-600">
              {decision.approval.document_type} — {decision.approval.document_id}. This decision is recorded
              in the audit trail under your name ({name}) as {role}.
            </p>
            <Field label={decision.status === 'Approved' ? 'Approval comments' : 'Reason for rejection'}>
              <textarea
                className={inputCls}
                rows={3}
                value={decisionComments}
                onChange={(e) => setDecisionComments(e.target.value)}
                required={decision.status === 'Rejected'}
                placeholder={decision.status === 'Rejected' ? 'State the reason for rejection…' : 'Optional comments…'}
              />
            </Field>
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setDecision(null)} className={btnSecondary}>
                Cancel
              </button>
              <button
                type="submit"
                disabled={saving}
                className={`rounded-lg px-4 py-2 text-sm font-semibold text-white disabled:opacity-50 ${decision.status === 'Approved' ? 'bg-emerald-600 hover:bg-emerald-700' : 'bg-red-600 hover:bg-red-700'}`}
              >
                {saving ? 'Saving…' : `Confirm ${decision.status === 'Approved' ? 'approval' : 'rejection'}`}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  )
}
