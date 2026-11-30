import { useEffect, useRef, useState } from 'react'
import { Send, Square, Sparkles, Check, AlertTriangle } from 'lucide-react'
import { api, streamChat, type AgentEvent, type Division } from '../../lib/api'
import type { SystemState } from '../NeuralSphere'

type Msg = { role: 'user' | 'assistant'; content: string; meta?: Record<string, unknown> }

export default function ChatPanel({
  sessionId,
  onState,
}: {
  sessionId: string
  onState: (s: SystemState, intensity: number) => void
}) {
  const [messages, setMessages] = useState<Msg[]>([])
  const [input, setInput] = useState('')
  const [divisions, setDivisions] = useState<Division[]>([])
  const [division, setDivision] = useState('')
  const [busy, setBusy] = useState(false)
  const [activity, setActivity] = useState<string[]>([])
  const [approvals, setApprovals] = useState<string[]>([])
  const abortRef = useRef<AbortController | null>(null)
  const scrollRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    api.get<Division[]>('/api/divisions').then((d) => setDivisions(d)).catch(() => undefined)
  }, [])

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: 'smooth' })
  }, [messages, activity])

  const approve = async (permission: string) => {
    await api.post('/api/approve', { permission })
    setApprovals((a) => a.filter((p) => p !== permission))
    setActivity((a) => [...a, `Approved: ${permission}`])
  }

  const send = async () => {
    const text = input.trim()
    if (!text || busy) return
    setInput('')
    setBusy(true)
    setApprovals([])
    setActivity([])
    const history = messages.map((m) => ({ role: m.role, content: m.content }))
    setMessages((m) => [...m, { role: 'user', content: text }, { role: 'assistant', content: '' }])
    const controller = new AbortController()
    abortRef.current = controller

    const handle = (e: AgentEvent) => {
      if (e.kind === 'token') {
        setMessages((prev) => {
          const next = [...prev]
          const last = next[next.length - 1]
          if (last && last.role === 'assistant') next[next.length - 1] = { ...last, content: last.content + e.content }
          return next
        })
      } else if (e.kind === 'done') {
        const r = e.meta?.result as { backend?: string; verified?: boolean } | undefined
        setMessages((prev) => {
          const next = [...prev]
          const last = next[next.length - 1]
          if (last && last.role === 'assistant') next[next.length - 1] = { ...last, meta: r }
          return next
        })
      } else if (e.kind === 'approval') {
        const perms = (e.meta?.permissions as string[]) ?? []
        setApprovals((a) => [...new Set([...a, ...perms])])
        setActivity((a) => [...a, `[approval] ${e.content}`])
      } else if (e.kind === 'tool' || e.kind === 'tool_result' || e.kind === 'verification' || e.kind === 'error' || e.kind === 'status') {
        setActivity((a) => [...a.slice(-40), `[${e.kind}] ${e.content}`])
      }

      if (e.kind === 'status' && e.content.includes('Division')) onState('running', 0.6)
      else if (e.kind === 'tool') onState('executing', 0.8)
      else if (e.kind === 'verification') onState('verifying', 0.65)
      else if (e.kind === 'token') onState('generating', 0.5)
      else if (e.kind === 'done') onState('complete', 0.25)
    }

    try {
      await streamChat(
        { message: text, session_id: sessionId, division: division || null, history },
        handle,
        controller.signal,
      )
    } catch (err) {
      setActivity((a) => [...a, `[error] ${String(err)}`])
    } finally {
      setBusy(false)
      onState('idle', 0.12)
    }
  }

  return (
    <div className="flex h-full min-h-0 flex-col">
      <div className="flex items-center gap-3 border-b border-white/5 px-5 py-3">
        <Sparkles size={15} className="text-violet" />
        <span className="text-xs font-semibold tracking-[0.2em] text-white/70">AI COMMAND</span>
        <select
          value={division}
          onChange={(e) => setDivision(e.target.value)}
          className="ml-auto max-w-[210px] rounded-sm border border-violet/20 bg-panel px-2 py-1 font-mono text-[10px] tracking-wider text-violet outline-none"
        >
          <option value="">AUTO / PRIME</option>
          {divisions.map((d) => (
            <option key={d.id} value={d.id}>{d.name}</option>
          ))}
        </select>
      </div>

      <div ref={scrollRef} className="min-h-0 flex-1 space-y-5 overflow-y-auto px-6 py-6">
        {messages.length === 0 && (
          <div className="mt-16 text-center">
            <div className="font-mono text-[10px] tracking-[0.35em] text-violet/50">DRAVEN READY</div>
            <p className="mx-auto mt-4 max-w-md text-sm text-white/35">
              Ask a question, request a tool, or type <span className="font-mono text-violet">/tool calculator {`{"expression":"2+2"}`}</span>.
              The system reports honestly which backend is active.
            </p>
          </div>
        )}
        {messages.map((m, i) => (
          <div key={i} className={m.role === 'user' ? 'flex justify-end' : 'flex justify-start'}>
            <div
              className={
                'max-w-[86%] rounded-sm px-4 py-3 text-sm leading-relaxed ' +
                (m.role === 'user'
                  ? 'border border-violet/30 bg-violet/10 text-white/90'
                  : 'holo text-white/80')
              }
            >
              <div className="mb-1 font-mono text-[9px] tracking-[0.2em] text-violet/60">
                {m.role === 'user' ? 'OPERATOR' : 'DRAVEN'}
                {m.role === 'assistant' && m.meta?.backend ? ` · ${String(m.meta.backend)}` : ''}
                {m.role === 'assistant' && m.meta?.verified ? ' · VERIFIED' : ''}
              </div>
              <div className="whitespace-pre-wrap break-words">{m.content || (busy ? '▌' : '')}</div>
            </div>
          </div>
        ))}

        {approvals.length > 0 && (
          <div className="holo border-crimson/40 p-4">
            <div className="flex items-center gap-2 text-xs font-semibold text-crimson">
              <AlertTriangle size={14} /> APPROVAL REQUIRED
            </div>
            <p className="mt-2 text-xs text-white/50">Authorize sensitive tools for this session:</p>
            <div className="mt-3 flex flex-wrap gap-2">
              {approvals.map((p) => (
                <button key={p} onClick={() => approve(p)} className="btn-ghost flex items-center gap-1 rounded-sm px-3 py-1.5 font-mono text-[10px]">
                  <Check size={12} /> APPROVE {p}
                </button>
              ))}
            </div>
          </div>
        )}

        {activity.length > 0 && (
          <div className="holo rounded-sm p-3 font-mono text-[10px] leading-5 text-white/40">
            {activity.slice(-12).map((a, i) => <div key={i}>{a}</div>)}
          </div>
        )}
      </div>

      <div className="border-t border-white/5 p-4">
        <div className="flex items-end gap-3">
          <textarea
            rows={2}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); void send() }
            }}
            placeholder="Communicate with DRAVEN..."
            className="min-h-[52px] flex-1 resize-none rounded-sm border border-violet/20 bg-panel px-4 py-3 text-sm text-white outline-none placeholder:text-white/25 focus:border-violet/60"
          />
          {busy ? (
            <button onClick={() => abortRef.current?.abort()} className="rounded-sm border border-crimson/40 p-3 text-crimson hover:bg-crimson/10" title="Stop">
              <Square size={17} />
            </button>
          ) : (
            <button onClick={() => void send()} className="btn-primary rounded-sm p-3 text-white" title="Send">
              <Send size={17} />
            </button>
          )}
        </div>
      </div>
    </div>
  )
}
