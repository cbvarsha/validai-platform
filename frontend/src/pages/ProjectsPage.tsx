import { useState, type FormEvent } from 'react'
import { api, type Project } from '../lib/api'
import { useRole } from '../lib/role'
import { useAsync, formatError } from '../lib/hooks'
import { StatusBadge } from '../components/Badge'
import { EmptyState, ErrorBox, Field, Loading, Modal, btnPrimary, btnSecondary, inputCls } from '../components/ui'

export default function ProjectsPage() {
  const { projectId, setProjectId } = useRole()
  const projects = useAsync(() => api.listProjects(), [])
  const [showForm, setShowForm] = useState(false)
  const [formError, setFormError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [systemType, setSystemType] = useState('')

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    setSaving(true)
    setFormError(null)
    try {
      const p: Project = await api.createProject({ name, description, system_type: systemType, status: 'Draft' })
      setProjectId(p.id)
      setShowForm(false)
      setName('')
      setDescription('')
      setSystemType('')
      projects.reload()
    } catch (err) {
      setFormError(formatError(err))
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-navy-900">Projects</h1>
          <p className="text-sm text-slate-500">Validated systems under CSV. Select one to work on it.</p>
        </div>
        <button onClick={() => setShowForm(true)} className={btnPrimary}>
          + New project
        </button>
      </div>

      {projects.loading && <Loading label="Loading projects…" />}
      {projects.error && <ErrorBox message={projects.error} onRetry={projects.reload} />}

      {!projects.loading && !projects.error && projects.data && projects.data.length === 0 && (
        <EmptyState
          title="No projects yet"
          body="Create your first project, or load the demo project (a fictional pharmaceutical batch quality analytics dashboard) from the Dashboard."
          action={
            <button onClick={() => setShowForm(true)} className={btnPrimary}>
              Create a project
            </button>
          }
        />
      )}

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {projects.data?.map((p) => (
          <div
            key={p.id}
            className={`rounded-xl border bg-white p-5 shadow-sm ${projectId === p.id ? 'border-teal-600 ring-2 ring-teal-600/20' : 'border-slate-200'}`}
          >
            <div className="flex items-start justify-between gap-2">
              <h2 className="font-bold text-navy-900">{p.name}</h2>
              <StatusBadge status={p.status} />
            </div>
            <p className="mt-2 text-sm text-slate-600">{p.description || 'No description.'}</p>
            <p className="mt-2 text-xs text-slate-500">System type: {p.system_type || '—'}</p>
            <button
              onClick={() => setProjectId(p.id)}
              className={`mt-4 ${projectId === p.id ? btnSecondary : btnPrimary}`}
              disabled={projectId === p.id}
            >
              {projectId === p.id ? 'Selected' : 'Select project'}
            </button>
          </div>
        ))}
      </div>

      {showForm && (
        <Modal title="Create project" onClose={() => setShowForm(false)}>
          <form onSubmit={submit} className="space-y-4">
            {formError && <ErrorBox message={formError} />}
            <Field label="Project name">
              <input className={inputCls} value={name} onChange={(e) => setName(e.target.value)} required placeholder="e.g. Batch Quality Analytics Dashboard" />
            </Field>
            <Field label="Description">
              <textarea className={inputCls} rows={3} value={description} onChange={(e) => setDescription(e.target.value)} placeholder="What system is being validated?" />
            </Field>
            <Field label="System type">
              <input className={inputCls} value={systemType} onChange={(e) => setSystemType(e.target.value)} placeholder="e.g. GxP analytics dashboard, LIMS, MES" />
            </Field>
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setShowForm(false)} className={btnSecondary}>
                Cancel
              </button>
              <button type="submit" disabled={saving} className={btnPrimary}>
                {saving ? 'Creating…' : 'Create project'}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  )
}
