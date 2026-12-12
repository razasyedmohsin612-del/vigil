import React from 'react'

/**
 * Lightweight SVG + CSS cyber network & world-map grid backdrop.
 * Uses GPU-friendly opacity/transform animations only.
 */
export function CyberNetworkBackground({ variant = 'login' }: { variant?: 'login' | 'hero' }) {
  const login = variant === 'login'
  return (
    <div className="pointer-events-none absolute inset-0 overflow-hidden" aria-hidden="true">
      <div
        className="absolute -top-40 left-1/2 h-[560px] w-[920px] -translate-x-1/2 rounded-full blur-[130px]"
        style={{
          background: login
            ? 'radial-gradient(circle, rgba(34,211,238,0.16) 0%, rgba(59,130,246,0.11) 45%, rgba(139,92,246,0.07) 75%, transparent 100%)'
            : 'radial-gradient(circle, rgba(34,211,238,0.12) 0%, rgba(99,102,241,0.08) 55%, transparent 100%)',
        }}
      />
      <div
        className="absolute -bottom-48 right-1/4 h-[420px] w-[620px] rounded-full blur-[120px]"
        style={{
          background: 'radial-gradient(circle, rgba(139,92,246,0.13) 0%, rgba(14,165,233,0.05) 60%, transparent 100%)',
        }}
      />
      {login && (
        <div
          className="absolute left-[-10%] top-[18%] h-[280px] w-[280px] rounded-full blur-[90px]"
          style={{ background: 'radial-gradient(circle, rgba(14,165,233,0.12), transparent 70%)' }}
        />
      )}

      <div
        className="vigil-grid-bg absolute inset-0 opacity-80"
        style={{
          maskImage: 'radial-gradient(ellipse at center, black 32%, transparent 84%)',
          WebkitMaskImage: 'radial-gradient(ellipse at center, black 32%, transparent 84%)',
        }}
      />

      <svg
        viewBox="0 0 1200 620"
        className="absolute inset-0 h-full w-full object-cover opacity-70"
        preserveAspectRatio="xMidYMid slice"
      >
        <defs>
          <linearGradient id="vigilNetLine" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor="#22d3ee" stopOpacity="0.05" />
            <stop offset="50%" stopColor="#22d3ee" stopOpacity="0.5" />
            <stop offset="100%" stopColor="#8b5cf6" stopOpacity="0.12" />
          </linearGradient>
          <radialGradient id="vigilNodeGlow" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#22d3ee" stopOpacity="0.95" />
            <stop offset="100%" stopColor="#22d3ee" stopOpacity="0" />
          </radialGradient>
          <filter id="vigilSoft">
            <feGaussianBlur stdDeviation="0.6" />
          </filter>
        </defs>

        <ellipse cx="600" cy="310" rx="470" ry="210" fill="none" stroke="rgba(34,211,238,0.08)" strokeWidth="1" />
        <ellipse cx="600" cy="310" rx="360" ry="160" fill="none" stroke="rgba(99,102,241,0.08)" strokeWidth="1" />

        <g fill="rgba(56, 189, 248, 0.22)" filter="url(#vigilSoft)">
          <circle cx="210" cy="185" r="2" />
          <circle cx="235" cy="175" r="2.5" />
          <circle cx="260" cy="195" r="2" />
          <circle cx="285" cy="215" r="2" />
          <circle cx="245" cy="220" r="2" />
          <circle cx="220" cy="210" r="1.5" />
          <circle cx="198" cy="230" r="1.5" />
          <circle cx="270" cy="168" r="1.5" />
          <circle cx="325" cy="340" r="2" />
          <circle cx="345" cy="370" r="2.5" />
          <circle cx="335" cy="410" r="2" />
          <circle cx="360" cy="395" r="1.5" />
          <circle cx="565" cy="165" r="2.5" />
          <circle cx="595" cy="155" r="2" />
          <circle cx="620" cy="175" r="2" />
          <circle cx="585" cy="190" r="2" />
          <circle cx="555" cy="185" r="1.5" />
          <circle cx="540" cy="150" r="1.5" />
          <circle cx="595" cy="265" r="2" />
          <circle cx="625" cy="295" r="2.5" />
          <circle cx="655" cy="245" r="2" />
          <circle cx="615" cy="345" r="2" />
          <circle cx="640" cy="390" r="2" />
          <circle cx="765" cy="195" r="2" />
          <circle cx="815" cy="185" r="2.5" />
          <circle cx="865" cy="215" r="2" />
          <circle cx="910" cy="240" r="2.5" />
          <circle cx="845" cy="255" r="2" />
          <circle cx="945" cy="205" r="2" />
          <circle cx="880" cy="170" r="1.5" />
          <circle cx="790" cy="230" r="1.5" />
          <circle cx="935" cy="405" r="2" />
          <circle cx="975" cy="420" r="2.5" />
          <circle cx="955" cy="445" r="1.5" />
        </g>

        <g fill="none" stroke="url(#vigilNetLine)" strokeWidth="1.15">
          <path d="M 235 175 Q 410 95 565 165" />
          <path d="M 285 215 Q 445 245 585 190" />
          <path d="M 565 165 Q 705 110 815 185" />
          <path d="M 655 245 Q 785 205 910 240" />
          <path d="M 345 370 Q 485 310 625 295" />
          <path d="M 845 255 Q 905 335 975 420" />
          <path d="M 595 155 Q 615 245 625 295" />
          <path d="M 235 175 Q 520 300 815 185" />
        </g>

        <g fill="none" stroke="#22d3ee" strokeWidth="1.4" strokeOpacity="0.55">
          <path className="animate-packet" d="M 235 175 Q 410 95 565 165" />
          <path className="animate-packet" style={{ animationDelay: '1.6s' }} d="M 565 165 Q 705 110 815 185" />
          <path className="animate-packet" style={{ animationDelay: '3.1s' }} d="M 345 370 Q 485 310 625 295" />
        </g>

        {[
          { cx: 235, cy: 175, delay: '0s' },
          { cx: 565, cy: 165, delay: '0.8s' },
          { cx: 655, cy: 245, delay: '1.5s' },
          { cx: 815, cy: 185, delay: '0.4s' },
          { cx: 910, cy: 240, delay: '1.2s' },
          { cx: 975, cy: 420, delay: '2.0s' },
          { cx: 345, cy: 370, delay: '0.6s' },
        ].map((node, idx) => (
          <g key={idx}>
            <circle cx={node.cx} cy={node.cy} r="16" fill="url(#vigilNodeGlow)" className="animate-pulse-glow" style={{ animationDelay: node.delay }} />
            <circle cx={node.cx} cy={node.cy} r="3.2" fill="#67e8f9" />
          </g>
        ))}
      </svg>

      <div className="animate-vigil-scan absolute inset-x-0 h-24 bg-gradient-to-b from-transparent via-cyan-400/[0.045] to-transparent" />
    </div>
  )
}
