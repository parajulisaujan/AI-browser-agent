export type RunStatus = 'idle' | 'running' | 'completed' | 'failed'

export interface RunLogMessage {
  type: 'log' | 'status' | 'screenshot'
  message?: string
  timestamp?: number
  status?: RunStatus
}

export interface RunResponse {
  run_id: string
  status: RunStatus
  logs: Array<{ message: string; timestamp: number }>
  screenshot_available: boolean
}
