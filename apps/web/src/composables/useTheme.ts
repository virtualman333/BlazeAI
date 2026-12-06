import { ref } from 'vue'

export type Theme = 'dark' | 'light'

const STORAGE_KEY = 'blazeai_theme'
/** 暗色是主主题：没存过偏好就用暗色 */
const DEFAULT_THEME: Theme = 'dark'

function read(): Theme {
  if (typeof window === 'undefined') return DEFAULT_THEME
  try {
    const saved = localStorage.getItem(STORAGE_KEY)
    if (saved === 'light' || saved === 'dark') return saved
  } catch {
    /* 隐私模式下读不到就用默认 */
  }
  return DEFAULT_THEME
}

// 模块级单例：所有组件共享同一个主题状态
const theme = ref<Theme>(read())

function apply(next: Theme) {
  if (typeof document === 'undefined') return
  const root = document.documentElement
  root.classList.toggle('dark', next === 'dark')
  root.dataset.theme = next
}

apply(theme.value)

export function useTheme() {
  function setTheme(next: Theme) {
    theme.value = next
    apply(next)
    try {
      localStorage.setItem(STORAGE_KEY, next)
    } catch {
      /* 存不了也不影响本次会话切换 */
    }
  }

  function toggle() {
    setTheme(theme.value === 'dark' ? 'light' : 'dark')
  }

  return { theme, setTheme, toggle }
}
