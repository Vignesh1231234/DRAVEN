import { useCallback, useEffect, useState, type ReactNode } from 'react'
import {
  Activity, Boxes, Cpu, Database, FileText, Network, Play,
  RefreshCw, Search, Terminal as TerminalIcon, Trash2, Zap,
} from 'lucide-react'
import { api, streamChat, type AgentEvent, type Backend, type Division, type Hardware } from '../../lib/api'

function Section({ title, children, action }: { title: string; children: ReactNode; action?: ReactNode }) {
  return (
    <div className="flex h-full min-h-0 flex-col">
      <div className="flex items-center gap-3 border-b border-white/5 px-5 py-3">
        <span className="text-xs font-semibold tracking-[0.2em] text-white/70">{title}</span>
        <div className="ml-auto">{action}</div>
      </div>
      <div className="min-h-0 flex-1 overflow-y-auto p-5">{children}</div>
    </div>
  )
}

const Mono = ({ children, className = '' }: { children: ReactNode; className?: string }) => (
  <span className={`font-mono text-[11px] ${className}`}>{children}</span>
)

/* ---------------- SYSTEMS: hardware + backends + models ---------------- */
export function SystemsPanel() {
  const [hardware, setHardware] = useState<Hardware | null>(null)
  const [backends, setBackends] = useState<Backend[]>([])
  const [error, setError] = useState('')

  const load = useCallback(() => {
    api.get<Hardware>('/api/hardware').then(setHardware).catch((e) => setError(String(e)))
    api.get<Backend[]>('/api/backends').then(setBackends).catch((e) => setError(String(e)))
  }, [])
  useEffect(() => { load(); const t = setInterval(load, 8000); return () => clearInterval(t) }, [load])

  return (
    <Section title="SYSTEMS / HARDWARE" action={<button onClick={load} className="text-white/40 hover:text-violet"><RefreshCw size={14} /></button>}>
      {error && <div className="mb-4 border border-crimson/40 p-3 font-mono text-[10px] text-crimson">API OFFLINE: {error}</div>}
      {hardware && (
        <div className="grid gap-4 lg:grid-cols-2">
          <div className="holo rounded-sm p-5">
            <div className="mb-4 flex items-center gap-2 font-mono text-[10px] tracking-[0.2em] text-violet"><Cpu size={14} /> COMPUTE</div>
            {[
              ['OS', hardware.os_name], ['CPU', hardware.cpu],
              ['CORES', `${hardware.physical_cores}P / ${hardware.logical_cores}L`],
              ['RAM', `${hardware.ram_gb} GB total / ${hardware.free_ram_gb} GB free`],
              ['GPU', hardware.gpu_name ?? 'none detected'],
              ['VRAM', hardware.gpu_vram_gb ? `${hardware.gpu_vram_gb} GB` : 'n/a'],
              ['THREADS', String(hardware.recommended_threads)],
            ].map(([k, v]) => (
              <div key={k} className="flex justify-between gap-4 border-b border-white/5 py-2 last:border-0">
                <Mono className="text-white/35">{k}</Mono>
                <Mono className="truncate text-right text-white/75">{v}</Mono>
              </div>
            ))}
          </div>
          <div className="holo rounded-sm p-5">
            <div className="mb-4 flex items-center gap-2 font-mono text-[10px] tracking-[0.2em] text-holo"><Boxes size={14} /> RECOMMENDED CONFIGURATION</div>
            <div className="text-3xl font-light metal-text">{hardware.recommended_model_size_b}B</div>
            <div className="mt-1 font-mono text-[10px] tracking-widest text-violet/70">{hardware.recommended_quant} QUANTIZATION</div>
            <p className="mt-5 text-xs leading-relaxed text-white/45">
              Recommendation is computed from available VRAM (when usable) or free system RAM.
              Nothing is downloaded automatically; you choose which model to install.
            </p>
          </div>
        </div>
      )}
      <div className="mt-6 space-y-3">
        {backends.map((b) => (
          <div key={b.name} className="holo rounded-sm p-4">
            <div className="flex items-center gap-3">
              <span className={`h-2 w-2 rounded-full ${b.available ? 'bg-emerald-400' : 'bg-white/20'}`} />
              <span className="font-mono text-xs tracking-widest text-white/80">{b.name}</span>
              <span className="ml-auto font-mono text-[10px] text-white/35">{b.available ? 'AVAILABLE' : 'UNAVAILABLE'}</span>
            </div>
            <p className="mt-2 text-xs text-white/45">{b.description}</p>
            {b.models.length > 0 && <div className="mt-3 flex flex-wrap gap-2">{b.models.map((m) => <span key={m} className="rounded-sm border border-violet/25 px-2 py-1 font-mono text-[10px] text-violet/80">{m}</span>)}</div>}
          </div>
        ))}
      </div>
    </Section>
  )
}

/* ---------------- AGENTS ---------------- */
export function AgentsPanel({ sessionId }: { sessionId: string }) {
  const [divisions, setDivisions] = useState<Division[]>([])
  const [events, setEvents] = useState<AgentEvent[]>([])
  const [task, setTask] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => { api.get<Division[]>('/api/divisions').then(setDivisions).catch(() => undefined) }, [])

  const run = async () => {
    if (!task.trim() || busy) return
    setBusy(true); setEvents([])
    try {
      await streamChat({ message: task.trim(), session_id: sessionId }, (e) => setEvents((p) => [...p.slice(-80), e]))
    } finally { setBusy(false) }
  }

  return (
    <Section title="AGENT DIVISIONS" action={<Mono className="text-violet/60">{divisions.length} ACTIVE</Mono>}>
      <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
        {divisions.map((d) => (
          <div key={d.id} className="holo rounded-sm p-4">
            <div className="font-mono text-[9px] tracking-[0.2em] text-violet/60">{d.id.toUpperCase()}</div>
            <div className="mt-1 text-sm font-semibold">{d.name}</div>
            <div className="mt-1 text-[11px] text-white/45">{d.role}</div>
            <div className="mt-3 flex flex-wrap gap-1">{d.tools.slice(0, 5).map((t) => <span key={t} className="rounded-sm bg-white/5 px-1.5 py-0.5 font-mono text-[9px] text-white/40">{t}</span>)}</div>
          </div>
        ))}
      </div>
      <div className="mt-6 holo rounded-sm p-4">
        <div className="mb-3 font-mono text-[10px] tracking-[0.2em] text-holo">AGENT TASK CONSOLE</div>
        <div className="flex gap-2">
          <input value={task} onChange={(e) => setTask(e.target.value)} placeholder="Describe a multi-step task..." className="flex-1 rounded-sm border border-violet/20 bg-panel px-3 py-2 text-xs outline-none focus:border-violet/60" />
          <button onClick={() => void run()} disabled={busy} className="btn-primary rounded-sm px-4 text-xs disabled:opacity-40"><Play size={14} /></button>
        </div>
        {events.length > 0 && (
          <div className="mt-4 max-h-72 space-y-1 overflow-y-auto font-mono text-[10px] leading-5 text-white/45">
            {events.map((e, i) => <div key={i}><span className="text-violet/70">[{e.kind}]</span> {e.content.slice(0, 300)}</div>)}
          </div>
        )}
      </div>
    </Section>
  )
}

/* ---------------- TERMINAL ---------------- */
export function TerminalPanel({ sessionId }: { sessionId: string }) {
  const [command, setCommand] = useState('')
  const [lines, setLines] = useState<string[]>([])
  const [busy, setBusy] = useState(false)

  const execute = async () => {
    if (!command.trim() || busy) return
    const cmd = command.trim()
    setCommand(''); setBusy(true)
    setLines((l) => [...l, `$ ${cmd}`])
    try {
      await streamChat(
        { message: `/tool terminal ${JSON.stringify({ command: cmd, timeout: 30 })}`, session_id: sessionId },
        (e) => {
          if (e.kind === 'tool_result' || e.kind === 'error' || e.kind === 'approval' || e.kind === 'done') {
            if (e.kind === 'done' && e.content.startsWith('Tool failed')) setLines((l) => [...l, e.content])
            else if (e.kind !== 'done') setLines((l) => [...l, `[${e.kind}] ${e.content}`])
          }
        },
      )
    } finally { setBusy(false) }
  }

  return (
    <Section title="SANDBOXED TERMINAL" action={<TerminalIcon size={14} className="text-violet/60" />}>
      <div className="holo rounded-sm p-4">
        <div className="mb-3 font-mono text-[10px] leading-4 text-white/35">
          Commands run in the DRAVEN workspace with a timeout. Sensitive actions require explicit approval.
        </div>
        <div className="max-h-[52vh] min-h-[200px] overflow-y-auto font-mono text-[11px] leading-5 text-emerald-300/80">
          {lines.length === 0 && <div className="text-white/25">$ _</div>}
          {lines.map((l, i) => <div key={i} className={l.startsWith('$') ? 'text-violet' : ''}>{l}</div>)}
        </div>
        <div className="mt-3 flex gap-2 border-t border-white/5 pt-3">
          <span className="font-mono text-xs text-violet">$</span>
          <input value={command} onChange={(e) => setCommand(e.target.value)} onKeyDown={(e) => { if (e.key === 'Enter') void execute() }} placeholder="command..." className="flex-1 bg-transparent font-mono text-xs outline-none" />
          <button onClick={() => void execute()} disabled={busy} className="text-violet hover:text-white disabled:opacity-30"><Play size={14} /></button>
        </div>
      </div>
    </Section>
  )
}

/* ---------------- RESEARCH ---------------- */
export function ResearchPanel() {
  const [query, setQuery] = useState('')
  const [report, setReport] = useState<Record<string, unknown> | null>(null)
  const [busy, setBusy] = useState(false)

  const run = async () => {
    if (!query.trim() || busy) return
    setBusy(true)
    try { setReport(await api.post<Record<string, unknown>>('/api/research', { query })) }
    catch (e) { setReport({ ok: false, error: String(e) }) }
    finally { setBusy(false) }
  }

  return (
    <Section title="DEEP RESEARCH" action={<Search size={14} className="text-violet/60" />}>
      <div className="flex gap-2">
        <input value={query} onChange={(e) => setQuery(e.target.value)} onKeyDown={(e) => { if (e.key === 'Enter') void run() }} placeholder="Research question..." className="flex-1 rounded-sm border border-violet/20 bg-panel px-3 py-2 text-xs outline-none focus:border-violet/60" />
        <button onClick={() => void run()} disabled={busy} className="btn-primary rounded-sm px-4 text-xs disabled:opacity-40">{busy ? '...' : 'RESEARCH'}</button>
      </div>
      <p className="mt-3 text-[11px] text-white/35">Sources are fetched live. Citations only reference URLs actually retrieved. No citations are invented.</p>
      {report && (
        <div className="mt-5 space-y-4">
          <div className="holo rounded-sm p-4">
            <div className="font-mono text-[10px] tracking-widest text-violet/70">DOSSIER · {String(report.query)}</div>
            <div className="mt-3 whitespace-pre-wrap text-sm leading-relaxed text-white/70">{String(report.synthesis ?? report.error ?? '')}</div>
          </div>
          {Array.isArray(report.evidence) && report.evidence.length > 0 && (
            <div className="space-y-2">
              {(report.evidence as { url: string; title: string; credibility: string; excerpts: string[] }[]).map((e, i) => (
                <div key={i} className="holo rounded-sm p-3">
                  <div className="font-mono text-[10px] text-holo/80">[{i + 1}] {e.title}</div>
                  <a href={e.url} target="_blank" rel="noreferrer" className="font-mono text-[10px] text-violet/70 hover:underline">{e.url}</a>
                  <div className="mt-2 text-xs text-white/55">{e.excerpts.join(' ')}</div>
                  <div className="mt-2 font-mono text-[9px] text-white/30">CREDIBILITY: {e.credibility}</div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </Section>
  )
}

/* ---------------- MEMORY ---------------- */
export function MemoryPanel() {
  const [items, setItems] = useState<Record<string, unknown>[]>([])
  const [title, setTitle] = useState('')
  const [content, setContent] = useState('')
  const load = useCallback(() => { api.get<Record<string, unknown>[]>('/api/memory').then(setItems).catch(() => undefined) }, [])
  useEffect(() => { load() }, [load])

  const add = async () => {
    if (!title.trim() || !content.trim()) return
    await api.post('/api/memory', { title, content, importance: 0.7 })
    setTitle(''); setContent(''); load()
  }

  return (
    <Section title="PERSISTENT MEMORY" action={<Database size={14} className="text-violet/60" />}>
      <div className="holo rounded-sm p-4">
        <div className="mb-3 font-mono text-[10px] tracking-widest text-violet/70">ENCRYPTED AT REST · AES-GCM</div>
        <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Title" className="mb-2 w-full rounded-sm border border-violet/20 bg-panel px-3 py-2 text-xs outline-none focus:border-violet/60" />
        <textarea value={content} onChange={(e) => setContent(e.target.value)} placeholder="Remember this..." rows={3} className="w-full resize-none rounded-sm border border-violet/20 bg-panel px-3 py-2 text-xs outline-none focus:border-violet/60" />
        <button onClick={() => void add()} className="btn-ghost mt-3 rounded-sm px-4 py-2 font-mono text-[10px] tracking-widest">STORE MEMORY</button>
      </div>
      <div className="mt-5 space-y-2">
        {items.length === 0 && <div className="text-center font-mono text-[10px] text-white/25">NO MEMORIES STORED</div>}
        {items.map((m) => (
          <div key={String(m.id)} className="holo flex items-start gap-3 rounded-sm p-3">
            <div className="min-w-0 flex-1">
              <div className="text-xs font-semibold text-white/80">{String(m.title)}</div>
              <div className="mt-1 font-mono text-[9px] text-white/30">{String(m.kind)} · {String(m.scope)} · importance {String(m.importance)}</div>
            </div>
            <button onClick={async () => { await api.del(`/api/memory/${String(m.id)}`); load() }} className="text-white/30 hover:text-crimson"><Trash2 size={14} /></button>
          </div>
        ))}
      </div>
    </Section>
  )
}

/* ---------------- ARTIFACTS ---------------- */
export function ArtifactPanel() {
  const [items, setItems] = useState<Record<string, unknown>[]>([])
  const [filename, setFilename] = useState('report.md')
  const [content, setContent] = useState('# DRAVEN Report\n\nGenerated output.')
  const load = useCallback(() => { api.get<Record<string, unknown>[]>('/api/artifacts').then(setItems).catch(() => undefined) }, [])
  useEffect(() => { load() }, [load])

  const create = async () => {
    await api.post('/api/artifacts/text', { filename, content })
    setContent(''); load()
  }
  const chart = async () => {
    await api.post('/api/artifacts/chart', { filename: 'chart.svg', values: [3, 7, 5, 12, 9, 15], title: 'DRAVEN Telemetry' })
    load()
  }
  const pdf = async () => {
    try {
      await api.post('/api/artifacts/pdf', {
        filename: 'draven-report.pdf', title: 'DRAVEN Report',
        paragraphs: content.split('\n').filter(Boolean),
      })
      load()
    } catch { /* PyMuPDF may be unavailable; error is surfaced by the API */ }
  }
  const zip = async () => {
    await api.post('/api/artifacts/zip', { filename: 'draven-project.zip', files: { 'README.md': content } })
    load()
  }
  const officeDoc = async () => {
    await api.post('/api/artifacts/docx', {
      filename: 'draven-document.docx', title: 'DRAVEN Document',
      paragraphs: content.split('\n').filter(Boolean),
    })
    load()
  }
  const spreadsheet = async () => {
    await api.post('/api/artifacts/xlsx', {
      filename: 'draven-data.xlsx',
      rows: [['Metric', 'Value'], ['Engine', 'DRAVEN'], ['Mode', 'Local-first']],
    })
    load()
  }

  return (
    <Section title="ARTIFACT ENGINE" action={<FileText size={14} className="text-violet/60" />}>
      <div className="holo rounded-sm p-4">
        <div className="mb-3 font-mono text-[10px] tracking-widest text-violet/70">GENERATE REAL DOWNLOADABLE OUTPUT</div>
        <input value={filename} onChange={(e) => setFilename(e.target.value)} className="mb-2 w-full rounded-sm border border-violet/20 bg-panel px-3 py-2 font-mono text-xs outline-none" />
        <textarea value={content} onChange={(e) => setContent(e.target.value)} rows={5} className="w-full resize-none rounded-sm border border-violet/20 bg-panel px-3 py-2 font-mono text-xs outline-none focus:border-violet/60" />
        <div className="mt-3 flex flex-wrap gap-2">
          <button onClick={() => void create()} className="btn-ghost rounded-sm px-4 py-2 font-mono text-[10px] tracking-widest">SAVE FILE</button>
          <button onClick={() => void chart()} className="btn-ghost rounded-sm px-4 py-2 font-mono text-[10px] tracking-widest">SVG CHART</button>
          <button onClick={() => void pdf()} className="btn-ghost rounded-sm px-4 py-2 font-mono text-[10px] tracking-widest">PDF</button>
          <button onClick={() => void officeDoc()} className="btn-ghost rounded-sm px-4 py-2 font-mono text-[10px] tracking-widest">WORD</button>
          <button onClick={() => void spreadsheet()} className="btn-ghost rounded-sm px-4 py-2 font-mono text-[10px] tracking-widest">EXCEL</button>
          <button onClick={() => void zip()} className="btn-ghost rounded-sm px-4 py-2 font-mono text-[10px] tracking-widest">PROJECT ZIP</button>
        </div>
      </div>
      <div className="mt-5 space-y-2">
        {items.map((a) => (
          <div key={String(a.name)} className="holo flex items-center gap-3 rounded-sm p-3">
            <FileText size={14} className="text-violet/60" />
            <span className="font-mono text-xs text-white/70">{String(a.name)}</span>
            <a href={`/api/artifacts/download/${encodeURIComponent(String(a.name))}`} download className="ml-auto font-mono text-[10px] text-violet/70 hover:text-violet">DOWNLOAD</a>
            <span className="font-mono text-[10px] text-white/30">{String(a.bytes)} B</span>
          </div>
        ))}
      </div>
    </Section>
  )
}

/* ---------------- GRAPH ---------------- */
type GraphData = {
  nodes: { id: string }[]
  edges: { source: string; target: string; relation: string }[]
  stats: { nodes: number; edges: number }
}
export function GraphPanel() {
  const [graph, setGraph] = useState<GraphData | null>(null)
  const load = useCallback(() => { api.get<GraphData>('/api/graph').then(setGraph).catch(() => undefined) }, [])
  useEffect(() => { load() }, [load])

  return (
    <Section title="KNOWLEDGE GRAPH" action={<Network size={14} className="text-violet/60" />}>
      {graph && (
        <>
          <div className="mb-5 flex gap-6">
            <div><div className="text-3xl font-light metal-text">{graph.stats.nodes}</div><Mono className="text-white/35">ENTITIES</Mono></div>
            <div><div className="text-3xl font-light metal-text">{graph.stats.edges}</div><Mono className="text-white/35">RELATIONS</Mono></div>
          </div>
          <div className="grid gap-2 sm:grid-cols-2">
            {graph.nodes.map((n) => (
              <div key={n.id} className="holo rounded-sm p-3">
                <div className="text-xs text-white/75">{n.id}</div>
              </div>
            ))}
          </div>
          {graph.edges.map((e, i) => (
            <div key={i} className="mt-2 font-mono text-[10px] text-holo/70">{e.source} → {e.target} <span className="text-white/30">[{e.relation}]</span></div>
          ))}
        </>
      )}
    </Section>
  )
}

/* ---------------- CODE WORKSPACE ---------------- */
export function CodePanel() {
  const [entries, setEntries] = useState<string[]>([])
  const [path, setPath] = useState('')
  const [content, setContent] = useState('')
  const [status, setStatus] = useState('')
  const [dir, setDir] = useState('.')

  const loadDir = useCallback((p: string) => {
    api.get<{ entries: string[] }>(`/api/files?path=${encodeURIComponent(p)}`)
      .then((r) => { setEntries(r.entries); setDir(p) })
      .catch(() => undefined)
  }, [])

  useEffect(() => { loadDir('.') }, [loadDir])

  const open = async (name: string) => {
    const kind = name.split(' ')[0]
    const target = name.slice(kind.length + 1)
    if (kind === 'dir') { loadDir(target === '.' ? dir : `${dir}/${target}`.replace(/\/+/g, '/')); return }
    const full = dir === '.' ? target : `${dir}/${target}`.replace(/\/+/g, '/')
    try {
      const r = await api.get<{ content: string }>(`/api/files/read?path=${encodeURIComponent(full)}`)
      setPath(full); setContent(r.content); setStatus(`Opened ${full}`)
    } catch (e) { setStatus(String(e)) }
  }

  const save = async () => {
    if (!path) return
    try {
      await api.post('/api/files/write', { path, content })
      setStatus(`Saved ${path}`)
    } catch (e) { setStatus(`Write blocked: ${e}. Approve file.write in the chat panel first.`) }
  }

  return (
    <Section title="CODE WORKSPACE" action={<span className="font-mono text-[10px] text-white/30">SANDBOXED</span>}>
      <div className="grid gap-3 lg:grid-cols-[240px_1fr]">
        <div className="holo rounded-sm p-3">
          <div className="mb-3 font-mono text-[10px] tracking-widest text-violet/70">WORKSPACE · {dir}</div>
          <div className="max-h-[60vh] space-y-1 overflow-y-auto font-mono text-[11px]">
            {dir !== '.' && <button onClick={() => loadDir(dir.includes('/') ? dir.slice(0, dir.lastIndexOf('/')) : '.')} className="block text-white/40 hover:text-violet">..</button>}
            {entries.map((e) => (
              <button key={e} onClick={() => void open(e)} className="block w-full truncate text-left text-white/60 hover:text-violet">{e}</button>
            ))}
          </div>
          <button onClick={() => loadDir(dir)} className="btn-ghost mt-3 w-full rounded-sm py-1.5 font-mono text-[9px] tracking-widest">REFRESH</button>
        </div>
        <div className="holo rounded-sm p-3">
          <div className="mb-3 flex items-center gap-3 font-mono text-[10px] tracking-widest text-holo/70">
            EDITOR · {path || 'no file selected'}
            <button onClick={() => void save()} disabled={!path} className="btn-primary ml-auto rounded-sm px-3 py-1 text-[9px] disabled:opacity-30">SAVE</button>
          </div>
          <textarea
            value={content}
            onChange={(e) => setContent(e.target.value)}
            spellCheck={false}
            placeholder="Select a file in the workspace, or create one through the agent..."
            className="h-[52vh] w-full resize-none rounded-sm border border-white/5 bg-obsidian p-3 font-mono text-xs leading-5 text-emerald-200/80 outline-none focus:border-violet/40"
          />
          {status && <div className="mt-2 font-mono text-[10px] text-violet/60">{status}</div>}
        </div>
      </div>
    </Section>
  )
}

/* ---------------- ACTIVITY / BENCHMARKS ---------------- */
export function ActivityPanel() {
  const [log, setLog] = useState<Record<string, unknown>[]>([])
  const [bench, setBench] = useState<Record<string, unknown> | null>(null)
  useEffect(() => {
    api.get<Record<string, unknown>[]>('/api/audit').then(setLog).catch(() => undefined)
    api.get<Record<string, unknown>>('/api/benchmarks').then(setBench).catch(() => undefined)
  }, [])
  return (
    <Section title="AUDIT & BENCHMARKS" action={<Activity size={14} className="text-violet/60" />}>
      <div className="holo rounded-sm p-4">
        <div className="flex items-center gap-2 font-mono text-[10px] tracking-widest text-crimson/70"><Zap size={13} /> BENCHMARK STATUS</div>
        <p className="mt-2 text-xs leading-relaxed text-white/50">{String(bench?.message ?? '')}</p>
        <div className="mt-2 font-mono text-[10px] text-white/30">STATUS: {String(bench?.status ?? 'unknown')}</div>
      </div>
      <div className="mt-6 font-mono text-[10px] tracking-widest text-violet/60">AUDIT LOG</div>
      <div className="mt-3 space-y-1">
        {log.length === 0 && <div className="text-xs text-white/25">No recorded actions yet.</div>}
        {log.map((l, i) => (
          <div key={i} className="border-b border-white/5 py-2 font-mono text-[10px] text-white/45">
            <span className="text-violet/70">{String(l.action)}</span> · {String(l.detail)} · {String(l.created_at)}
          </div>
        ))}
      </div>
    </Section>
  )
}
