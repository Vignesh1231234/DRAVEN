import { useEffect, useState } from 'react'
import {
  Activity, Boxes, BrainCircuit, Code2, Cpu, Database, FileText, GitBranch,
  LogOut, Network, Search, Settings2, Terminal as TerminalIcon,
} from 'lucide-react'
import NeuralSphere, { type SystemState } from './NeuralSphere'
import ChatPanel from './panels/ChatPanel'
import { ActivityPanel, AgentsPanel, ArtifactPanel, CodePanel, GraphPanel, MemoryPanel, ResearchPanel, SystemsPanel, TerminalPanel } from './panels/ToolPanels'
import { api } from '../lib/api'

type Tab = 'chat' | 'agents' | 'code' | 'terminal' | 'research' | 'systems' | 'memory' | 'artifacts' | 'graph' | 'activity'

const TABS: { id: Tab; label: string; icon: typeof Activity }[] = [
  { id: 'chat', label: 'AI COMMAND', icon: BrainCircuit },
  { id: 'agents', label: 'AGENTS', icon: Boxes },
  { id: 'code', label: 'CODE', icon: Code2 },
  { id: 'terminal', label: 'TERMINAL', icon: TerminalIcon },
  { id: 'research', label: 'RESEARCH', icon: Search },
  { id: 'systems', label: 'SYSTEMS', icon: Cpu },
  { id: 'memory', label: 'MEMORY', icon: Database },
  { id: 'artifacts', label: 'ARTIFACTS', icon: FileText },
  { id: 'graph', label: 'KNOWLEDGE', icon: Network },
  { id: 'activity', label: 'AUDIT', icon: Activity },
]

export default function CommandCenter({
  lowPower,
  onToggleLowPower,
  onExit,
}: {
  lowPower: boolean
  onToggleLowPower: () => void
  onExit: () => void
}) {
  const [tab, setTab] = useState<Tab>('chat')
  const [state, setState] = useState<SystemState>('idle')
  const [intensity, setIntensity] = useState(0.12)
  const [backend, setBackend] = useState('connecting…')
  const [sessionId] = useState(() => `session-${Date.now().toString(36)}`)

  const setCoreState = (s: SystemState, i: number) => { setState(s); setIntensity(i) }

  useEffect(() => {
    api.get<{ active_backend: string; real_inference: boolean }>('/api/health')
      .then((h) => setBackend(`${h.active_backend}${h.real_inference ? '' : ' · deterministic'}`))
      .catch(() => setBackend('offline'))
  }, [])

  return (
    <div className="relative flex h-screen flex-col overflow-hidden bg-obsidian text-white noise">
      <div className="pointer-events-none absolute inset-0 grid-bg opacity-40" />

      {/* TOP BAR */}
      <header className="relative z-10 flex h-14 shrink-0 items-center gap-4 border-b border-violet/15 bg-obsidian/80 px-5 backdrop-blur-xl">
        <div className="flex items-center gap-3">
          <div className="grid h-7 w-7 place-items-center border border-violet/50 bg-violet/10">
            <div className="h-2.5 w-2.5 rotate-45 border border-violet bg-violet/30" />
          </div>
          <span className="text-sm font-bold tracking-[0.3em] metal-text">DRAVEN</span>
          <span className="hidden font-mono text-[9px] tracking-widest text-white/30 sm:inline">BEYOND INTELLIGENCE</span>
        </div>
        <div className="ml-auto flex items-center gap-4">
          <div className="flex items-center gap-2 font-mono text-[10px] tracking-widest text-white/40">
            <span className={`h-1.5 w-1.5 rounded-full ${state === 'idle' ? 'bg-emerald-400' : 'bg-violet'}`} />
            CORE: {state.toUpperCase()}
          </div>
          <div className="hidden font-mono text-[10px] text-holo/60 md:block">BACKEND: {backend}</div>
          <button onClick={onToggleLowPower} title="Toggle low-performance mode" className={`flex items-center gap-1 rounded-sm border px-2 py-1 font-mono text-[9px] tracking-widest ${lowPower ? 'border-crimson/40 text-crimson' : 'border-white/10 text-white/40'}`}>
            <Settings2 size={12} /> {lowPower ? 'LOW PWR' : 'FULL FX'}
          </button>
          <button onClick={onExit} title="Exit to landing" className="text-white/35 hover:text-crimson"><LogOut size={15} /></button>
        </div>
      </header>

      <div className="relative z-10 flex min-h-0 flex-1">
        {/* SIDEBAR */}
        <nav className="flex w-[68px] shrink-0 flex-col gap-1 border-r border-white/5 bg-panel/60 py-4 sm:w-[210px]">
          {TABS.map((t) => (
            <button
              key={t.id}
              onClick={() => setTab(t.id)}
              className={`mx-2 flex items-center gap-3 rounded-sm px-3 py-2.5 text-left transition-colors ${tab === t.id ? 'tab-active' : 'text-white/40 hover:bg-white/5 hover:text-white/80'}`}
            >
              <t.icon size={16} className={tab === t.id ? 'text-violet' : ''} />
              <span className="hidden text-[10px] font-semibold tracking-[0.14em] sm:inline">{t.label}</span>
            </button>
          ))}
          <div className="mt-auto px-3 font-mono text-[9px] leading-4 text-white/20">v0.1.0<br />LOCAL-FIRST</div>
        </nav>

        {/* MAIN */}
        <main className="min-w-0 flex-1 border-r border-white/5">
          {tab === 'chat' && <ChatPanel sessionId={sessionId} onState={setCoreState} />}
          {tab === 'agents' && <AgentsPanel sessionId={sessionId} />}
          {tab === 'code' && <CodePanel />}
          {tab === 'terminal' && <TerminalPanel sessionId={sessionId} />}
          {tab === 'research' && <ResearchPanel />}
          {tab === 'systems' && <SystemsPanel />}
          {tab === 'memory' && <MemoryPanel />}
          {tab === 'artifacts' && <ArtifactPanel />}
          {tab === 'graph' && <GraphPanel />}
          {tab === 'activity' && <ActivityPanel />}
        </main>

        {/* LIVE CORE SIDEBAR */}
        <aside className="hidden w-[280px] shrink-0 flex-col bg-panel/40 xl:flex">
          <div className="border-b border-white/5 px-4 py-3 font-mono text-[10px] tracking-[0.2em] text-violet/70">INTELLIGENCE CORE</div>
          <div className="relative h-[280px] shrink-0">
            <NeuralSphere state={state} intensity={intensity} lowPower={lowPower} compact />
            <div className="pointer-events-none absolute inset-0"><div className="scanline" /></div>
          </div>
          <div className="flex-1 space-y-3 overflow-y-auto px-4 pb-4">
            <div className="holo rounded-sm p-3">
              <div className="font-mono text-[9px] tracking-widest text-white/35">RUNTIME STATE</div>
              <div className="mt-1 font-mono text-xs text-violet">{state.toUpperCase()}</div>
              <div className="mt-2 h-1 overflow-hidden rounded bg-white/5">
                <div className="h-full bg-gradient-to-r from-violet to-crimson transition-all duration-300" style={{ width: `${Math.round(intensity * 100)}%` }} />
              </div>
            </div>
            <div className="holo rounded-sm p-3">
              <div className="font-mono text-[9px] tracking-widest text-white/35">SESSION</div>
              <div className="mt-1 font-mono text-[10px] text-holo/70">{sessionId}</div>
            </div>
            <div className="holo rounded-sm p-3">
              <div className="font-mono text-[9px] tracking-widest text-white/35">PRINCIPLES</div>
              <div className="mt-2 space-y-1 font-mono text-[10px] text-white/45">
                <div>· No mandatory subscription</div>
                <div>· No artificial token limits</div>
                <div>· Local-first & private</div>
                <div>· Honest capability reporting</div>
              </div>
            </div>
            <div className="flex items-center gap-2 font-mono text-[9px] text-white/25"><GitBranch size={12} /> OPEN ARCHITECTURE</div>
          </div>
        </aside>
      </div>
    </div>
  )
}
