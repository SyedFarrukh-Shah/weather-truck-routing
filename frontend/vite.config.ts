import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// In production Django serves the build from /static/ (WhiteNoise), so assets
// must be requested from there. In dev, Vite serves from / and proxies the API.
export default defineConfig(({ command }) => ({
  base: command === 'build' ? '/static/' : '/',
  plugins: [react()],
  server: { proxy: { '/api': 'http://127.0.0.1:8000' } },
  build: { chunkSizeWarningLimit: 1500 },
}))
