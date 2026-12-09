import { useState } from 'react'
import { api, type KnowledgeItem } from '../lib/api'
import { useAsync } from '../lib/hooks'
import { Badge } from '../components/Badge'
import { EmptyState, ErrorBox, Loading, inputCls } from '../components/ui'

export default function KnowledgePage() {
  const knowledge = useAsync(() => api.listKnowledge(), [])
  const [query, setQuery] = useState('')

  const q = query.trim().toLowerCase()
  const filtered = knowledge.data?.filter(
    (k) =>
      !q ||
      k.source.toLowerCase().includes(q) ||
      k.topic.toLowerCase().includes(q) ||
      k.summary.toLowerCase().includes(q) ||
      (k.guidance || '').toLowerCase().includes(q),
  )

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-navy-900">Knowledge Base</h1>
        <p className="text-sm text-slate-500">
          Regulatory references used by ValidAI's AI review and risk assessment: GAMP 5, EU GMP Annex 11,
          FDA 21 CFR Part 11 and ALCOA+.
        </p>
      </div>

      <div className="rounded-xl border-2 border-amber-400 bg-amber-50 p-4">
        <p className="font-bold text-navy-900">Guidance, not certification.</p>
        <p className="mt-1 text-sm text-slate-700">
          These references are summarised guidance to support validation work. They are not legal advice
          and do not certify compliance. Always confirm requirements against the current official
          regulation and your organisation's quality procedures.
        </p>
      </div>

      <input
        className={inputCls}
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        placeholder="Search references — e.g. GAMP, Annex 11, audit trail, ALCOA+…"
        aria-label="Search knowledge base"
      />

      {knowledge.loading && <Loading label="Loading knowledge base…" />}
      {knowledge.error && <ErrorBox message={knowledge.error} onRetry={knowledge.reload} />}

      {!knowledge.loading && !knowledge.error && knowledge.data && knowledge.data.length === 0 && (
        <EmptyState
          title="Knowledge base is empty"
          body="The backend knowledge base returned no references. Check the backend is running and seeded."
        />
      )}

      {!knowledge.loading && !knowledge.error && filtered && filtered.length === 0 && knowledge.data && knowledge.data.length > 0 && (
        <EmptyState title="No matches" body={`No references match “${query}”. Try a different search term.`} />
      )}

      <div className="grid gap-4 md:grid-cols-2">
        {filtered?.map((k: KnowledgeItem) => (
          <article key={k.id} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex flex-wrap items-center gap-2">
              <Badge tone="navy">{k.source}</Badge>
            </div>
            <h2 className="mt-2 font-bold text-navy-900">{k.topic}</h2>
            <p className="mt-2 text-sm text-slate-600">{k.summary}</p>
            {k.guidance && (
              <p className="mt-2 rounded-lg bg-slate-50 p-3 text-sm text-slate-700">
                <span className="font-semibold text-navy-900">Guidance: </span>
                {k.guidance}
              </p>
            )}
          </article>
        ))}
      </div>
    </div>
  )
}
