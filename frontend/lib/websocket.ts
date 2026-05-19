import type { RunLogMessage } from '@/types/run'
import { API_BASE } from '@/lib/api'

const WS_BASE = API_BASE.startsWith('https')
  ? API_BASE.replace(/^https/, 'wss')
  : API_BASE.replace(/^http/, 'ws')

export function createRunWebSocket(
  runId: string,
  onMessage: (message: RunLogMessage) => void,
  onOpen: () => void,
  onClose: () => void,
  onError: (error: string) => void
): WebSocket {
  const socket = new WebSocket(`${WS_BASE}/ws/runs/${runId}`)

  socket.onopen = () => {
    onOpen()
  }

  socket.onmessage = (event) => {
    try {
      const data = JSON.parse(event.data) as RunLogMessage
      onMessage(data)
    } catch (error) {
      onError('Invalid WebSocket message')
    }
  }

  socket.onclose = () => onClose()
  socket.onerror = () => onError('WebSocket connection error')

  return socket
}
