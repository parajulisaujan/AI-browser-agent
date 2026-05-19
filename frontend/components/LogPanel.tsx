interface LogPanelProps {
  logs: string[]
}

export default function LogPanel({ logs }: LogPanelProps) {
  return (
    <div>
      <div className="mb-5 flex items-center justify-between">
        <h2 className="text-xl font-semibold text-slate-50">Live logs</h2>
        <span className="rounded-full bg-slate-800 px-3 py-1 text-sm text-slate-300">{logs.length} entries</span>
      </div>
      <div className="max-h-[44rem] overflow-y-auto rounded-3xl border border-slate-800 bg-slate-950/90 p-4 text-sm leading-6 text-slate-300 shadow-inner shadow-slate-950/20">
        {logs.length === 0 ? (
          <p className="text-slate-500">Waiting for the agent to start...</p>
        ) : (
          logs.map((log, index) => (
            <div key={index} className="mb-3 last:mb-0">
              <span className="block text-slate-400">•</span>
              <p>{log}</p>
            </div>
          ))
        )}
      </div>
    </div>
  )
}
