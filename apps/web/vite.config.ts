import { fileURLToPath, URL } from 'node:url'
import { defineConfig, loadEnv } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig(({ mode }) => {
  // 本地开发把 /api 代理到后端；生产构建走同源 /api/v1，无需改代码。
  // 后端不在默认 8000 端口时：API_PROXY_TARGET=http://127.0.0.1:8010 pnpm dev:web
  const env = loadEnv(mode, process.cwd(), '')
  const proxyTarget = env.API_PROXY_TARGET || 'http://127.0.0.1:8000'

  return {
    plugins: [vue()],
    build: {
      // three.js 单包 ~520kB，已单独分包；提高阈值避免噪音告警
      chunkSizeWarningLimit: 600,
      rollupOptions: {
        output: {
          manualChunks: {
            three: ['three'],
            x6: ['@antv/x6'],
          },
        },
      },
    },
    resolve: {
      alias: {
        '@': fileURLToPath(new URL('./src', import.meta.url)),
      },
    },
    server: {
      host: '0.0.0.0',
      port: 5173,
      proxy: {
        '/api': {
          target: proxyTarget,
          changeOrigin: true,
        },
      },
    },
  }
})
