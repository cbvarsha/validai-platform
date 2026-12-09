import type { ReactNode } from 'react'

const tones: Record<string, string> = {
  navy: 'bg-navy-100 text-navy-800',
  teal: 'bg-teal-50 text-teal-700 border border-teal-200',
  green: 'bg-emerald-100 text-emerald-800',
  amber: 'bg-amber-100 text-amber-800',
  red: 'bg-red-100 text-red-800',
  slate: 'bg-slate-200 text-slate-700',
  blue: 'bg-blue-100 text-blue-800',
  purple: 'bg-violet-100 text-violet-800',
}

export function Badge({ tone = 'slate', children }: { tone?: string; children: ReactNode }) {
  return (
    <span
      className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold ${tones[tone] || tones.slate}`}
    >
      {children}
    </span>
  )
}

export function statusTone(status: string): string {
  switch (status) {
    case 'Approved':
    case 'Pass':
      return 'green'
    case 'In Review':
    case 'Pending':
    case 'Not Run':
      return 'amber'
    case 'Rejected':
    case 'Fail':
      return 'red'
    case 'Blocked':
      return 'purple'
    case 'Draft':
      return 'slate'
    default:
      return 'blue'
  }
}

export function StatusBadge({ status }: { status: string }) {
  return <Badge tone={statusTone(status)}>{status}</Badge>
}
