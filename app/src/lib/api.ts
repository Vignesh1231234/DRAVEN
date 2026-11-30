export type AgentEvent = {
  kind: 'status' | 'token' | 'tool' | 'tool_result' | 'verification' | 'approval' | 'error' | 'done' | 'route'
  content: string
  meta: Record<string, unknown>
}

export type Hardware = {
  os_name: string
  cpu: string
  physical_cores: number
  logical_cores: number
  ram_gb: number
  free_ram_gb: number
  gpu_name: string | null
  gpu_vram_gb: number | null
  cuda_available: boolean
  ollama_available: boolean
  llama_cpp_available: boolean
  recommended_model_size_b: number
  recommended_quant: string
  recommended_threads: number
}

export type Backend = {
  name: string
  available: boolean
  description: string
  models: string[]
}

export type Division = {
  id: string
  name: string
  role: string
  tools: string[]
  tags: string[]
  temperature: number
  verification: boolean
}

export const api = {
  async get<T>(path: string): Promise<T> {
    const r = await fetch(path)
    if (!r.ok) throw new Error(`${r.status} ${path}`)
    return r.json() as Promise<T>
  },
  async post<T>(path: string, body: unknown): Promise<T> {
    const r = await fetch(path, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    })
    if (!r.ok) throw new Error(`${r.status} ${path}`)
    return r.json() as Promise<T>
  },
  async del<T>(path: string): Promise<T> {
    const r = await fetch(path, { method: 'DELETE' })
    if (!r.ok) throw new Error(`${r.status} ${path}`)
    return r.json() as Promise<T>
  },
}

/** Stream real SSE events from the cognitive engine. */
export async function streamChat(
  body: {
    message: string
    session_id: string
    division?: string | null
    model?: string
    mode?: string
    history?: { role: string; content: string }[]
  },
  onEvent: (event: AgentEvent) => void,
  signal?: AbortSignal,
): Promise<void> {
  const response = await fetch('/api/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
    signal,
  })
  if (!response.ok || !response.body) throw new Error(`Chat failed: ${response.status}`)
  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    const parts = buffer.split('\n\n')
    buffer = parts.pop() ?? ''
    for (const part of parts) {
      const line = part.trim()
      if (!line.startsWith('data:')) continue
      try {
        onEvent(JSON.parse(line.slice(5).trim()) as AgentEvent)
      } catch {
        // ignore malformed frame
      }
    }
  }
}
