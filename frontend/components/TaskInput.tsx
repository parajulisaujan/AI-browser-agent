interface TaskInputProps {
  task: string
  setTask: (value: string) => void
  onSubmit: () => void
  loading: boolean
}

export default function TaskInput({ task, setTask, onSubmit, loading }: TaskInputProps) {
  return (
    <div className="flex flex-col gap-4">
      <div>
        <h1 className="text-3xl font-semibold text-slate-50">AI Browser Agent</h1>
        <p className="mt-2 text-sm text-slate-400">
          Describe the browser task in natural language and watch the agent execute it.
        </p>
      </div>

      <textarea
        value={task}
        onChange={(event) => setTask(event.target.value)}
        rows={6}
        className="w-full rounded-3xl border border-slate-800 bg-slate-950 px-4 py-4 text-sm text-slate-100 shadow-inner shadow-slate-950/20 focus:border-sky-400 focus:outline-none focus:ring-2 focus:ring-sky-500/20"
      />

      <button
        type="button"
        onClick={onSubmit}
        disabled={loading}
        className="inline-flex items-center justify-center rounded-3xl bg-sky-500 px-6 py-3 text-sm font-semibold text-slate-950 transition hover:bg-sky-400 disabled:cursor-not-allowed disabled:bg-slate-600"
      >
        {loading ? 'Starting run...' : 'Run browser task'}
      </button>
    </div>
  )
}
