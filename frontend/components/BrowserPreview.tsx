interface BrowserPreviewProps {
  screenshotUrl: string | null
}

export default function BrowserPreview({ screenshotUrl }: BrowserPreviewProps) {
  return (
    <div className="flex h-full flex-col justify-between gap-4">
      <div>
        <h2 className="text-xl font-semibold text-slate-50">Browser preview</h2>
        <p className="mt-2 text-sm text-slate-400">
          The latest screenshot is shown when the agent captures it.
        </p>
      </div>

      <div className="flex min-h-[18rem] flex-col items-center justify-center overflow-hidden rounded-3xl border border-slate-800 bg-slate-950/90 p-4">
        {screenshotUrl ? (
          <img
            src={screenshotUrl}
            alt="Browser screenshot preview"
            className="h-full w-full rounded-3xl object-cover"
            onError={() => {
              console.error(`Failed to load screenshot from ${screenshotUrl}`)
            }}
          />
        ) : (
          <div className="flex h-full w-full flex-col items-center justify-center gap-3 text-center text-slate-500">
            <div className="rounded-2xl border border-dashed border-slate-700 bg-slate-900/70 px-6 py-8">
              <p className="text-sm">No screenshot yet</p>
            </div>
            <p className="text-xs text-slate-500">The preview updates after the agent captures the browser state.</p>
          </div>
        )}
      </div>
    </div>
  )
}
