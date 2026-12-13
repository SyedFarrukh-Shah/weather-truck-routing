import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// When Django serves the build (Docker/Render), assets live under /static/
// (WhiteNoise). On Vercel the frontend is its own site and serves them from /.
// In dev, Vite serves from / and proxies the API.
export default defineConfig(({ command }) => ({
  base: command === 'build' && !process.env.VERCEL ? '/static/' : '/',
  plugins: [react()],
  server: { proxy: { '/api': 'http://127.0.0.1:8000' } },
  build: { chunkSizeWarningLimit: 1500 },
}))
