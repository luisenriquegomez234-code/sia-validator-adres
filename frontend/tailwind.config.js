/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,jsx}",
  ],
  theme: {
    extend: {
      colors: {
        sia: {
          primary: '#6B2D7B',
          secondary: '#9d4ead',
          accent: '#c084fc',
          success: '#22c55e',
          warning: '#eab308',
          error: '#ef4444',
          dark: '#0a0a0f',
          card: '#161625'
        }
      },
      fontFamily: {
        sans: ['"Space Grotesk"', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'monospace'],
      },
      animation: {
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
      }
    },
  },
  plugins: [],
}
