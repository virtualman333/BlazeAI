/** @type {import('tailwindcss').Config} */

/**
 * 主题：灰阶与白色走 CSS 变量（见 src/styles/main.css 的 :root / .dark）。
 *
 * 为什么不是给每个组件加 `dark:` 类：全站 30 个组件、上千处 gray-* / bg-white，
 * 逐处加类必然漏，而且以后每写一个新组件都要记得加两套。
 * 把调色板本身变成变量后，暗色下 `text-gray-900` 自动变成浅字、`bg-white` 自动变成深色卡片、
 * `bg-gray-900 text-white` 的主按钮自动反转成浅底深字 —— 语义不变，颜色跟着主题走。
 *
 * `black` 保持字面量：它几乎只用于 `bg-black/45` 这类遮罩，遮罩在任何主题下都该是黑的。
 */
const themed = (name) => `rgb(var(--c-${name}) / <alpha-value>)`

const gray = Object.fromEntries(
  [50, 100, 200, 300, 400, 500, 600, 700, 800, 900, 950].map((shade) => [
    shade,
    themed(`gray-${shade}`),
  ]),
)

/** 语义色只覆盖「卡片上的浅底 + 深字」那几档；300/400/500 保持字面量（多用于固定深色区）。 */
const semantic = {
  amber: { 50: themed('amber-50'), 200: themed('amber-200'), 600: themed('amber-600'), 700: themed('amber-700') },
  emerald: { 50: themed('emerald-50'), 600: themed('emerald-600') },
  red: { 50: themed('red-50'), 200: themed('red-200'), 600: themed('red-600'), 700: themed('red-700') },
  sky: { 50: themed('sky-50'), 600: themed('sky-600') },
  rose: { 50: themed('rose-50'), 600: themed('rose-600') },
  violet: { 50: themed('violet-50'), 600: themed('violet-600') },
  cyan: { 50: themed('cyan-50'), 600: themed('cyan-600') },
}

export default {
  content: ['./index.html', './src/**/*.{vue,js,ts,jsx,tsx}'],
  darkMode: 'class',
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
        white: themed('white'),
        gray,
        ...semantic,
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
