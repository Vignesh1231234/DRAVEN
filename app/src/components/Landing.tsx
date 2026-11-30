import { useLayoutEffect, useRef } from 'react'
import gsap from 'gsap'
import { ScrollTrigger } from 'gsap/ScrollTrigger'
import { ArrowUpRight, ChevronDown, Cpu, Fingerprint, Orbit, ShieldCheck } from 'lucide-react'
import NeuralSphere, { type SystemState } from './NeuralSphere'
import { DIVISION_PREVIEW } from '../data/divisions'

gsap.registerPlugin(ScrollTrigger)

export default function Landing({
  onEnter,
  lowPower,
}: {
  onEnter: () => void
  lowPower: boolean
}) {
  const root = useRef<HTMLDivElement>(null)
  const sphereWrap = useRef<HTMLDivElement>(null)

  useLayoutEffect(() => {
    if (lowPower || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
    const ctx = gsap.context(() => {
      gsap.utils.toArray<HTMLElement>('.reveal').forEach((el) => {
        gsap.fromTo(
          el,
          { opacity: 0, y: 48 },
          {
            opacity: 1,
            y: 0,
            duration: 1,
            ease: 'power3.out',
            scrollTrigger: { trigger: el, start: 'top 88%', once: true },
          },
        )
      })
      if (sphereWrap.current) {
        gsap.to(sphereWrap.current, {
          scale: 1.25,
          rotate: 14,
          scrollTrigger: {
            trigger: root.current,
            start: 'top top',
            end: '+=140%',
            scrub: 1.2,
          },
        })
      }
      const heroTitle = root.current?.querySelector('.hero-title')
      if (heroTitle) {
        gsap.to(heroTitle, {
          opacity: 0.15,
          y: -60,
          letterSpacing: '0.22em',
          scrollTrigger: { trigger: root.current, start: 'top top', end: '+=90%', scrub: true },
        })
      }
    }, root)
    return () => ctx.revert()
  }, [lowPower])

  const systemState: SystemState = 'generating'

  return (
    <div ref={root} className="relative min-h-screen bg-obsidian text-white noise">
      <div className="pointer-events-none fixed inset-0 grid-bg opacity-70" />
      <div className="pointer-events-none fixed inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-violet to-transparent" />

      {/* NAV */}
      <header className="relative z-20 mx-auto flex max-w-7xl items-center justify-between px-6 py-7">
        <div className="flex items-center gap-3">
          <div className="relative grid h-9 w-9 place-items-center rounded-sm border border-violet/40">
            <div className="h-3 w-3 rotate-45 border border-violet bg-violet/20" />
            <div className="absolute inset-0 animate-pulse rounded-sm bg-violet/5" />
          </div>
          <div>
            <div className="text-sm font-bold tracking-[0.32em] metal-text">DRAVEN</div>
            <div className="font-mono text-[9px] tracking-[0.2em] text-violet/60">BEYOND INTELLIGENCE</div>
          </div>
        </div>
        <button
          onClick={onEnter}
          className="btn-primary rounded-sm px-5 py-2.5 text-xs font-semibold tracking-[0.18em]"
        >
          ENTER COMMAND CENTER <ArrowUpRight size={14} className="ml-1 inline" />
        </button>
      </header>

      {/* HERO */}
      <section className="relative z-10 mx-auto grid min-h-[88vh] max-w-7xl items-center gap-8 px-6 pb-20 lg:grid-cols-[1.05fr_1fr]">
        <div>
          <div className="mb-7 flex items-center gap-3 font-mono text-[10px] tracking-[0.3em] text-holo/70">
            <span className="pulse-dot h-1.5 w-1.5 rounded-full bg-violet" />
            SYSTEM ONLINE · LOCAL INTELLIGENCE · PRIVACY FIRST
          </div>
          <h1 className="hero-title text-[clamp(3.6rem,9vw,8rem)] font-light leading-[0.88] tracking-[-0.055em]">
            <span className="metal-text block">BEYOND</span>
            <span className="block shimmer-text">INTELLIGENCE.</span>
          </h1>
          <p className="mt-8 max-w-xl text-base leading-relaxed text-white/60 sm:text-lg">
            DRAVEN is an open artificial intelligence ecosystem — adaptive reasoning,
            autonomous execution, genuine local inference and an interface built like a
            piece of cinematic engineering. No subscriptions. No artificial limits.
          </p>
          <div className="mt-10 flex flex-wrap items-center gap-4">
            <button onClick={onEnter} className="btn-primary rounded-sm px-7 py-3.5 text-xs font-bold tracking-[0.2em]">
              ENTER THE SYSTEM
            </button>
            <a href="#architecture" className="btn-ghost rounded-sm px-6 py-3.5 text-xs font-semibold tracking-[0.18em]">
              EXPLORE ARCHITECTURE
            </a>
          </div>
          <div className="mt-14 grid max-w-lg grid-cols-3 gap-5 border-t border-white/10 pt-6 font-mono text-[10px] tracking-widest text-white/40">
            <div><span className="block text-xl text-violet">11</span> INTELLIGENCE DIVISIONS</div>
            <div><span className="block text-xl text-holo">5</span> ENGINE LANGUAGES</div>
            <div><span className="block text-xl text-crimson">∞</span> CONVERSATIONS</div>
          </div>
        </div>
        <div ref={sphereWrap} className="relative h-[46vh] min-h-[340px] lg:h-[68vh]">
          <div className="absolute inset-0 rounded-full bg-violet/10 blur-[100px]" />
          <NeuralSphere state={systemState} intensity={0.45} lowPower={lowPower} />
          <div className="pointer-events-none absolute inset-0">
            <div className="scanline" />
            <div className="absolute bottom-4 left-0 font-mono text-[9px] tracking-[0.25em] text-violet/60">
              NEURAL CORE · LIVE RUNTIME STATE
            </div>
            <div className="absolute right-0 top-4 text-right font-mono text-[9px] leading-5 tracking-[0.18em] text-white/35">
              STATE: {systemState.toUpperCase()}<br />
              MODE: ADAPTIVE<br />
              PRIVACY: LOCAL-FIRST
            </div>
          </div>
        </div>
      </section>

      <div className="relative z-10 flex justify-center pb-10">
        <ChevronDown className="animate-bounce text-violet/50" size={26} />
      </div>

      {/* ARCHITECTURE */}
      <section id="architecture" className="relative z-10 mx-auto max-w-7xl px-6 py-28">
        <div className="reveal mb-14">
          <div className="font-mono text-[10px] tracking-[0.35em] text-crimson/70">01 / ARCHITECTURE</div>
          <h2 className="mt-4 text-4xl font-light tracking-tight sm:text-6xl">
            Five languages. <span className="text-violet">One intelligence.</span>
          </h2>
        </div>
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {[
            { lang: 'RUST', title: 'Neural Core', desc: 'Asynchronous orchestration, concurrent agents, model routing, secure sandboxing.', icon: Cpu, color: 'text-orange-400' },
            { lang: 'PYTHON', title: 'Cognitive Engine', desc: 'Reasoning, RAG, semantic memory, multimodal pipelines, evaluation.', icon: Orbit, color: 'text-sky-400' },
            { lang: 'C++', title: 'Inference Engine', desc: 'GPU acceleration, quantization, KV-cache optimization, tensor execution.', icon: Cpu, color: 'text-rose-400' },
            { lang: 'TYPESCRIPT', title: 'Application Engine', desc: 'Real-time workspace, agent management, streaming, live visualizations.', icon: Fingerprint, color: 'text-blue-400' },
            { lang: 'HTML / CSS', title: 'Visual Universe', desc: 'Cinematic, accessible, responsive interfaces with interactive 3D.', icon: ShieldCheck, color: 'text-violet' },
            { lang: 'OPEN', title: 'Modular by design', desc: 'Every layer is replaceable. Bring your own models, tools and backends.', icon: Orbit, color: 'text-emerald-400' },
          ].map((item) => (
            <div key={item.lang} className="reveal holo group rounded-sm p-6 transition-transform hover:-translate-y-1">
              <div className={`mb-5 font-mono text-[10px] tracking-[0.3em] ${item.color}`}>{item.lang}</div>
              <item.icon className="mb-4 text-violet/70" size={22} />
              <h3 className="text-xl font-medium">{item.title}</h3>
              <p className="mt-3 text-sm leading-relaxed text-white/50">{item.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* DIVISIONS */}
      <section className="relative z-10 mx-auto max-w-7xl px-6 py-24">
        <div className="reveal mb-12 flex flex-wrap items-end justify-between gap-6">
          <div>
            <div className="font-mono text-[10px] tracking-[0.35em] text-holo/70">02 / DIVISIONS</div>
            <h2 className="mt-4 text-4xl font-light tracking-tight sm:text-6xl">Specialized by design.</h2>
          </div>
          <p className="max-w-md text-sm text-white/45">
            Tasks route to the division best suited to them. Multiple divisions collaborate
            only when the task genuinely benefits — never for theater.
          </p>
        </div>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {DIVISION_PREVIEW.map((d) => (
            <button
              key={d.id}
              onClick={onEnter}
              className="reveal holo rounded-sm p-5 text-left transition-all hover:border-violet/50 hover:bg-violet/5"
            >
              <div className="font-mono text-[9px] tracking-[0.24em] text-violet/60">{d.id.toUpperCase()}</div>
              <div className="mt-2 text-sm font-semibold tracking-wide">{d.name}</div>
              <div className="mt-2 text-xs leading-relaxed text-white/45">{d.role}</div>
            </button>
          ))}
        </div>
      </section>

      {/* CTA */}
      <section className="relative z-10 mx-auto max-w-7xl px-6 py-32 text-center">
        <div className="reveal holo-strong holo mx-auto max-w-4xl rounded-sm px-8 py-20">
          <div className="font-mono text-[10px] tracking-[0.4em] text-crimson/70">03 / INITIATE</div>
          <h2 className="mt-6 text-4xl font-light sm:text-6xl">Enter the intelligence environment.</h2>
          <p className="mx-auto mt-6 max-w-xl text-sm text-white/50">
            Local inference, real tools, verifiable output. Bring a GGUF model or connect Ollama —
            DRAVEN will tell you honestly what is available.
          </p>
          <button onClick={onEnter} className="btn-primary mt-10 rounded-sm px-10 py-4 text-xs font-bold tracking-[0.2em]">
            LAUNCH COMMAND CENTER
          </button>
        </div>
      </section>

      <footer className="relative z-10 border-t border-white/5 px-6 py-8 text-center font-mono text-[10px] tracking-[0.2em] text-white/30">
        DRAVEN · BEYOND INTELLIGENCE · OPEN SOURCE · PRIVACY FIRST
      </footer>
    </div>
  )
}
