"use client"

import { useEffect, useRef, useState } from 'react'
import TaskInput from '@/components/TaskInput'
import LogPanel from '@/components/LogPanel'
import BrowserPreview from '@/components/BrowserPreview'
import RunHeader from '@/components/RunHeader'
import { startRun, API_BASE } from '@/lib/api'
import { createRunWebSocket } from '@/lib/websocket'
import type { RunLogMessage, RunStatus } from '@/types/run'

const initialStatus: RunStatus = 'idle'

export default function Home() {
  const [task, setTask] = useState('Open https://example.com and extract the page title and text.')
  const [status, setStatus] = useState<RunStatus>(initialStatus)
  const [logs, setLogs] = useState<string[]>([])
  const [finalAnswer, setFinalAnswer] = useState<string | null>(null)
  const [runId, setRunId] = useState<string | null>(null)
  const [screenshotUrl, setScreenshotUrl] = useState<string | null>(null)
  const runIdRef = useRef<string | null>(null)
  const socketRef = useRef<WebSocket | null>(null)
  const submittingRef = useRef(false)
  const [isSubmitting, setIsSubmitting] = useState(false)

  useEffect(() => {
    return () => {
      socketRef.current?.close()
    }
  }, [])

  const appendLog = (message: string) => {
    setLogs((current) => [...current, message])
  }

  // seen set to avoid appending identical backend logs twice (message+timestamp)
  const seenLogKeys = useRef<Set<string>>(new Set())

  const appendLogWithKey = (message: string, timestamp?: number | null) => {
    if (typeof timestamp === 'number') {
      const key = `${message}::${timestamp}`
      if (seenLogKeys.current.has(key)) return
      seenLogKeys.current.add(key)
    }
    appendLog(message)
  }

  const refreshScreenshot = (runIdValue: string) => {
    setScreenshotUrl(`${API_BASE}/api/runs/${runIdValue}/screenshot?t=${Date.now()}`)
  }

  const isScreenshotLog = (message: string) =>
    message.toLowerCase().includes('screenshot') || message.toLowerCase().includes('take_screenshot')

  const handleMessage = (message: RunLogMessage) => {
    if (message.type === 'log' && message.message) {
      appendLogWithKey(message.message, message.timestamp ?? null)

      if (message.message.startsWith('Final answer:')) {
        const answerText = message.message.replace(/^Final answer:\s*/, '').trim()
        setFinalAnswer(answerText)
      }

      if (runIdRef.current && isScreenshotLog(message.message)) {
        refreshScreenshot(runIdRef.current)
      }
    }

    if (message.type === 'status' && message.status) {
      setStatus(message.status)
      if (message.status === 'completed' && runIdRef.current) {
        refreshScreenshot(runIdRef.current)
      }
    }

    if (message.type === 'screenshot' && runIdRef.current) {
      refreshScreenshot(runIdRef.current)
    }
  }

  const connectWebSocket = (newRunId: string) => {
    if (
      socketRef.current &&
      socketRef.current.readyState === WebSocket.OPEN &&
      runIdRef.current === newRunId
    ) {
      return
    }

    socketRef.current?.close()
    const socket = createRunWebSocket(
      newRunId,
      handleMessage,
      () => {
        appendLogWithKey('Connected to live run updates', Date.now())
      },
      () => {
        if (status === 'running') {
          appendLog('WebSocket connection closed')
        }
      },
      (error) => {
        appendLog(`WebSocket error: ${error}`)
      }
    )
    socketRef.current = socket
  }

  const handleSubmit = async () => {
    if (!task.trim() || isSubmitting || submittingRef.current) {
      return
    }

    submittingRef.current = true
    setIsSubmitting(true)
    setLogs([])
    setFinalAnswer(null)
    setStatus('running')
    setScreenshotUrl(null)

    try {
      const response = await startRun(task)
      const newRunId = response.run_id
      runIdRef.current = newRunId
      setRunId(newRunId)
      appendLog(`Run started: ${newRunId}`)
      connectWebSocket(newRunId)
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error)
      appendLog(`Unable to start run: ${message}`)
      setStatus('failed')
    } finally {
      submittingRef.current = false
      setIsSubmitting(false)
    }
  }

  return (
    <main className="min-h-screen bg-slate-950 text-slate-100">
      <div className="mx-auto flex min-h-screen max-w-7xl flex-col gap-6 px-4 py-8 sm:px-6 lg:px-8">
        <RunHeader status={status} runId={runId} />

        <div className="grid gap-6 xl:grid-cols-[1.6fr_1fr]">
          <section className="rounded-3xl border border-slate-800 bg-slate-900/90 p-6 shadow-xl shadow-slate-950/20">
            <TaskInput
              task={task}
              setTask={setTask}
              onSubmit={handleSubmit}
              loading={isSubmitting}
            />
            <div className="mt-6 text-sm text-slate-400">
              Enter a browser task and watch the agent execute it with live logs and a screenshot preview.
            </div>
            {finalAnswer ? (
              <div className="mt-6 rounded-2xl border border-emerald-500/20 bg-emerald-500/10 p-4">
                <div className="mb-2 text-sm font-semibold uppercase tracking-[0.2em] text-emerald-300">
                  Final Answer
                </div>
                <p className="leading-7 text-slate-100">{finalAnswer}</p>
              </div>
            ) : null}
          </section>

          <section className="rounded-3xl border border-slate-800 bg-slate-900/90 p-6 shadow-xl shadow-slate-950/20">
            <BrowserPreview screenshotUrl={screenshotUrl} />
          </section>
        </div>

        <section className="rounded-3xl border border-slate-800 bg-slate-900/90 p-6 shadow-xl shadow-slate-950/20">
          <LogPanel logs={logs} />
        </section>
      </div>
    </main>
  )
}
