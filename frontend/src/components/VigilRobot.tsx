import React from 'react'

/** Lightweight SVG security companion — visual only, not a substitute for Copilot. */
export function VigilRobot({ thinking = false, compact = false }: { thinking?: boolean; compact?: boolean }) {
  const size = compact ? 'h-28 w-28' : 'h-44 w-44 sm:h-52 sm:w-52'
  return (
    <div className={`relative ${size} animate-float-slow`} aria-hidden="true">
      <div className="absolute inset-6 rounded-full bg-cyan-400/20 blur-2xl animate-breathe" />
      <div className="absolute inset-10 rounded-full bg-violet-500/20 blur-xl animate-pulse-glow" />

      <svg viewBox="0 0 200 220" className="relative h-full w-full drop-shadow-[0_0_24px_rgba(34,211,238,0.28)]">
        <defs>
          <linearGradient id="botShell" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor="#1e3a5f" />
            <stop offset="50%" stopColor="#0b1229" />
            <stop offset="100%" stopColor="#1e1b4b" />
          </linearGradient>
          <linearGradient id="botFace" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#67e8f9" />
            <stop offset="100%" stopColor="#6366f1" />
          </linearGradient>
          <radialGradient id="botCore" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#e0f2fe" />
            <stop offset="40%" stopColor="#22d3ee" />
            <stop offset="100%" stopColor="#4f46e5" />
          </radialGradient>
        </defs>

        <ellipse cx="100" cy="208" rx="42" ry="7" fill="rgba(34,211,238,0.18)" />

        <rect x="78" y="28" width="8" height="22" rx="4" fill="#1e3a5f" stroke="#22d3ee" strokeWidth="1.2" />
        <circle cx="82" cy="24" r="7" fill="#0b1229" stroke="#a78bfa" strokeWidth="1.4" />
        <circle cx="82" cy="24" r="3" fill="#c4b5fd" className="animate-pulse-glow" />

        <rect x="52" y="48" width="96" height="78" rx="28" fill="url(#botShell)" stroke="#22d3ee" strokeWidth="1.6" />
        <rect x="64" y="62" width="72" height="36" rx="18" fill="#020617" stroke="#67e8f9" strokeOpacity="0.55" />
        <g className="animate-vigil-blink" style={{ transformOrigin: '100px 80px' }}>
          <ellipse cx="86" cy="80" rx="10" ry="7" fill="url(#botFace)" />
          <ellipse cx="114" cy="80" rx="10" ry="7" fill="url(#botFace)" />
          <circle cx="88" cy="79" r="2.2" fill="#ecfeff" />
          <circle cx="116" cy="79" r="2.2" fill="#ecfeff" />
        </g>
        {thinking ? (
          <path d="M88 104 Q100 112 112 104" fill="none" stroke="#67e8f9" strokeWidth="2" strokeLinecap="round" />
        ) : (
          <path d="M88 106 Q100 114 112 106" fill="none" stroke="#22d3ee" strokeWidth="1.8" strokeLinecap="round" />
        )}

        <rect x="62" y="128" width="76" height="62" rx="18" fill="url(#botShell)" stroke="#6366f1" strokeWidth="1.4" />
        <circle cx="100" cy="156" r="14" fill="url(#botCore)" className={thinking ? 'animate-pulse-glow' : 'animate-breathe'} />
        <circle cx="100" cy="156" r="6" fill="#ecfeff" opacity="0.85" />

        <rect x="40" y="136" width="18" height="42" rx="9" fill="#0b1229" stroke="#22d3ee" strokeWidth="1.2" />
        <rect x="142" y="136" width="18" height="42" rx="9" fill="#0b1229" stroke="#22d3ee" strokeWidth="1.2" />
        <circle cx="49" cy="184" r="6" fill="#22d3ee" opacity="0.8" />
        <circle cx="151" cy="184" r="6" fill="#a78bfa" opacity="0.85" />
      </svg>

      <div className="pointer-events-none absolute inset-0 animate-ring-spin">
        <div className="absolute left-1/2 top-1/2 h-[88%] w-[88%] -translate-x-1/2 -translate-y-1/2 rounded-full border border-dashed border-cyan-400/30" />
      </div>
      <div className="pointer-events-none absolute inset-0 animate-ring-spin-rev">
        <div className="absolute left-1/2 top-[46%] h-[64%] w-[64%] -translate-x-1/2 -translate-y-1/2 rounded-full border border-violet-400/20" />
      </div>
    </div>
  )
}

export function ShieldEmblem({ size = 88 }: { size?: number }) {
  return (
    <div className="relative mx-auto flex items-center justify-center" style={{ width: size, height: size }}>
      <div className="absolute inset-0 animate-ring-spin rounded-full border border-dashed border-cyan-400/35" />
      <div className="absolute inset-2 animate-ring-spin-rev rounded-full border border-violet-400/20" />
      <div className="absolute inset-0 rounded-full bg-cyan-400/15 blur-xl animate-breathe" />
      <div className="relative flex h-[72%] w-[72%] items-center justify-center rounded-2xl border border-cyan-400/40 bg-gradient-to-b from-obsidian-800 to-obsidian-950 shadow-glow">
        <img src="/assets/vigil-logo.png" alt="" className="h-[70%] w-[70%] object-contain" />
      </div>
    </div>
  )
}
