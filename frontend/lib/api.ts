export const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? 'http://127.0.0.1:8000'

export async function startRun(task: string): Promise<{ run_id: string }> {
  const response = await fetch(`${API_BASE}/api/runs`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ task }),
  })

  if (!response.ok) {
    const text = await response.text().catch(() => '')
    throw new Error(`Failed to start run: ${response.status} ${text}`)
  }

  return response.json()
}
