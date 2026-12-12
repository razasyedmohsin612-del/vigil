/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'ui-sans-serif', 'system-ui', '-apple-system', 'Segoe UI', 'Roboto', 'sans-serif'],
        display: ['Space Grotesk', 'Inter', 'ui-sans-serif', 'system-ui', 'sans-serif'],
      },
      colors: {
        obsidian: {
          950: '#030612',
          900: '#070c1d',
          850: '#0b1229',
          800: '#101a38',
          700: '#1a2750',
        },
        aurora: {
          cyan: '#22d3ee',
          blue: '#3b82f6',
          teal: '#14b8a6',
          indigo: '#6366f1',
          violet: '#8b5cf6',
        },
      },
      boxShadow: {
        glow: '0 0 28px rgba(34, 211, 238, 0.16)',
        'glow-sm': '0 0 14px rgba(34, 211, 238, 0.14)',
        'glow-violet': '0 0 28px rgba(139, 92, 246, 0.18)',
        panel: '0 16px 48px rgba(2, 6, 23, 0.65)',
      },
      animation: {
        'float-slow': 'floatSlow 5s ease-in-out infinite',
        'pulse-glow': 'pulseGlow 3.2s ease-in-out infinite',
        breathe: 'breathe 4.2s ease-in-out infinite',
        'ring-spin': 'ringSpin 22s linear infinite',
        'ring-spin-rev': 'ringSpin 16s linear infinite reverse',
      },
      keyframes: {
        floatSlow: {
          '0%, 100%': { transform: 'translateY(0px)' },
          '50%': { transform: 'translateY(-10px)' },
        },
        pulseGlow: {
          '0%, 100%': { opacity: '0.55' },
          '50%': { opacity: '1' },
        },
        breathe: {
          '0%, 100%': { opacity: '0.45', transform: 'scale(1)' },
          '50%': { opacity: '0.9', transform: 'scale(1.08)' },
        },
        ringSpin: {
          '0%': { transform: 'rotate(0deg)' },
          '100%': { transform: 'rotate(360deg)' },
        },
      },
    },
  },
  plugins: [],
}
