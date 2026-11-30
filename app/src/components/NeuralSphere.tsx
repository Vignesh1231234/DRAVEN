import { Canvas, useFrame } from '@react-three/fiber'
import { Float } from '@react-three/drei'
import * as THREE from 'three'
import { useMemo, useRef } from 'react'

export type SystemState =
  | 'idle'
  | 'listening'
  | 'generating'
  | 'researching'
  | 'executing'
  | 'running'
  | 'verifying'
  | 'complete'

const STATE_COLOR: Record<SystemState, string> = {
  idle: '#7b4fd0',
  listening: '#7ad7ff',
  generating: '#b06bff',
  researching: '#4d9bff',
  executing: '#ff3b5c',
  running: '#ff8a3d',
  verifying: '#53f0c8',
  complete: '#e8e6f0',
}

function Core({ state, intensity, lowPower }: { state: SystemState; intensity: number; lowPower: boolean }) {
  const group = useRef<THREE.Group>(null)
  const shell = useRef<THREE.Mesh>(null)
  const wire = useRef<THREE.Mesh>(null)
  const color = STATE_COLOR[state]
  const speed = lowPower ? 0.04 : 0.12 + intensity * 0.5

  const positions = useMemo(() => {
    const count = lowPower ? 120 : 500
    const arr = new Float32Array(count * 3)
    for (let i = 0; i < count; i++) {
      const r = 1.7 + Math.random() * 1.5
      const theta = Math.random() * Math.PI * 2
      const phi = Math.acos(2 * Math.random() - 1)
      arr[i * 3] = r * Math.sin(phi) * Math.cos(theta)
      arr[i * 3 + 1] = r * Math.sin(phi) * Math.sin(theta)
      arr[i * 3 + 2] = r * Math.cos(phi)
    }
    return arr
  }, [lowPower])

  useFrame((_, delta) => {
    if (group.current) {
      group.current.rotation.y += delta * speed
      group.current.rotation.x += delta * speed * 0.35
    }
    if (shell.current) {
      const s = 1 + Math.sin(performance.now() / 700) * (0.012 + intensity * 0.03)
      shell.current.scale.setScalar(s)
    }
    if (wire.current) wire.current.rotation.z -= delta * speed * 0.6
  })

  return (
    <group ref={group}>
      <mesh ref={shell}>
        <icosahedronGeometry args={[1.35, lowPower ? 2 : 4]} />
        <meshStandardMaterial
          color={color}
          emissive={color}
          emissiveIntensity={0.28 + intensity * 0.65}
          roughness={0.28}
          metalness={0.85}
          flatShading
          transparent
          opacity={0.82}
        />
      </mesh>
      <mesh ref={wire} scale={1.06}>
        <icosahedronGeometry args={[1.35, lowPower ? 1 : 2]} />
        <meshBasicMaterial color={color} wireframe transparent opacity={0.22} />
      </mesh>
      <mesh scale={0.82}>
        <sphereGeometry args={[1.35, 24, 24]} />
        <meshBasicMaterial color="#ff3b5c" transparent opacity={0.06 + intensity * 0.05} />
      </mesh>
      {[1.75, 2.1].map((r, i) => (
        <mesh key={r} rotation={[Math.PI / (2.4 + i * 0.7), 0.4 + i, 0]}>
          <torusGeometry args={[r, 0.004 + intensity * 0.004, 6, 96]} />
          <meshBasicMaterial color={i ? '#ff3b5c' : '#7ad7ff'} transparent opacity={0.45} />
        </mesh>
      ))}
      <points>
        <bufferGeometry>
          <bufferAttribute attach="attributes-position" args={[positions, 3]} />
        </bufferGeometry>
        <pointsMaterial color={color} size={0.018 + intensity * 0.012} transparent opacity={0.75} sizeAttenuation />
      </points>
    </group>
  )
}

export default function NeuralSphere({
  state = 'idle',
  intensity = 0.1,
  lowPower = false,
  compact = false,
}: {
  state?: SystemState
  intensity?: number
  lowPower?: boolean
  compact?: boolean
}) {
  return (
    <div className={compact ? 'h-full w-full' : 'h-full w-full'} aria-label={`DRAVEN intelligence core: ${state}`}>
      <Canvas
        camera={{ position: [0, 0, compact ? 5.6 : 6.2], fov: 42 }}
        dpr={lowPower ? 1 : [1, 1.75]}
        gl={{ antialias: !lowPower, alpha: true, powerPreference: 'high-performance' }}
      >
        <ambientLight intensity={0.45} />
        <pointLight position={[4, 4, 5]} color="#b06bff" intensity={22} distance={20} />
        <pointLight position={[-4, -2, 3]} color="#ff3b5c" intensity={9} distance={18} />
        <Float speed={lowPower ? 0.4 : 1.1} rotationIntensity={0.12} floatIntensity={0.35}>
          <Core state={state} intensity={intensity} lowPower={lowPower} />
        </Float>
      </Canvas>
    </div>
  )
}
