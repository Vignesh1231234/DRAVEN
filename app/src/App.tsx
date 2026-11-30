import { useEffect, useState } from 'react'
import Landing from './components/Landing'
import CommandCenter from './components/CommandCenter'

export default function App() {
  const [entered, setEntered] = useState(false)
  const [lowPower, setLowPower] = useState(false)

  useEffect(() => {
    setLowPower(
      window.matchMedia('(prefers-reduced-motion: reduce)').matches ||
      (navigator.hardwareConcurrency ?? 8) <= 4,
    )
  }, [])

  useEffect(() => {
    document.documentElement.classList.toggle('low-performance', lowPower)
  }, [lowPower])

  return entered ? (
    <CommandCenter lowPower={lowPower} onToggleLowPower={() => setLowPower((v) => !v)} onExit={() => setEntered(false)} />
  ) : (
    <Landing onEnter={() => setEntered(true)} lowPower={lowPower} />
  )
}
