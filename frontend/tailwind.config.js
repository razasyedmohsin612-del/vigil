/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        obsidian: {
          950: '#050814',
          900: '#090f24',
          850: '#0d1633',
          800: '#131f45',
          700: '#1d2d5c',
        },
        aurora: {
          cyan: '#22d3ee',
          teal: '#14b8a6',
          indigo: '#6366f1',
        },
      },
    },
  },
  plugins: [],
}
