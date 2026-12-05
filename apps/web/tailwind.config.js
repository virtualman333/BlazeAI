/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{vue,js,ts,jsx,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: [
          'Inter',
          'ui-sans-serif',
          'system-ui',
          '-apple-system',
          'Segoe UI',
          'PingFang SC',
          'Hiragino Sans GB',
          'Microsoft YaHei',
          'sans-serif',
        ],
        mono: ['JetBrains Mono', 'SFMono-Regular', 'ui-monospace', 'Menlo', 'monospace'],
      },
      colors: {
        ink: {
          950: '#07080a',
          900: '#0a0c10',
          850: '#0e1116',
          800: '#141821',
          700: '#1c222d',
        },
      },
      boxShadow: {
        panel: '0 1px 2px rgba(16,24,40,0.04), 0 10px 30px -18px rgba(16,24,40,0.18)',
        lift: '0 2px 4px rgba(16,24,40,0.06), 0 18px 40px -20px rgba(16,24,40,0.24)',
        glow: '0 0 0 1px rgba(255,255,255,0.07), 0 30px 80px -30px rgba(0,0,0,0.85)',
        insetline: 'inset 0 0 0 1px rgba(255,255,255,0.07)',
      },
      keyframes: {
        rise: {
          '0%': { opacity: '0', transform: 'translateY(6px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        fade: {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
        sheen: {
          '0%': { transform: 'translateX(-120%)' },
          '100%': { transform: 'translateX(220%)' },
        },
      },
      animation: {
        rise: 'rise 0.28s cubic-bezier(0.22,1,0.36,1) both',
        fade: 'fade 0.2s ease-out both',
        sheen: 'sheen 1.6s ease-in-out infinite',
      },
    },
  },
  plugins: [],
}
