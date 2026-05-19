import type { RunStatus } from '@/types/run'

interface RunHeaderProps {
  status: RunStatus
  runId: string | null
}

const statusStyles: Record<RunStatus, string> = {
  idle: 'bg-slate-700 text-slate-200',
  running: 'bg-sky-500 text-slate-950',
  completed: 'bg-emerald-500 text-slate-950',
  failed: 'bg-rose-500 text-slate-950',
}

export default function RunHeader({ status, runId }: RunHeaderProps) {
  return (
    <div className="flex flex-col gap-3 rounded-3xl border border-slate-800 bg-slate-900/90 p-6 shadow-xl shadow-slate-950/20 sm:flex-row sm:items-center sm:justify-between">
      <div>
        <p className="text-sm uppercase tracking-[0.24em] text-sky-400">AI Browser Agent</p>
        <h1 className="mt-2 text-2xl font-semibold text-slate-50">Run your browser task</h1>
      </div>
      <div className="flex flex-col items-start gap-3 sm:items-end">
        <span className={`inline-flex items-center rounded-full px-4 py-2 text-sm font-semibold ${statusStyles[status]}`}>
          {status}
        </span>
        {runId ? <span className="text-sm text-slate-400">Run ID: {runId}</span> : null}
      </div>
    </div>
  )
}
