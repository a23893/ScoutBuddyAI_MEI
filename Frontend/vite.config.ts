import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// The API runs on port 8000. The proxy sends /api and /health there, so the browser never has CORS problems.
const apiTarget = 'http://127.0.0.1:8000'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': { target: apiTarget, changeOrigin: true },
      '/health': { target: apiTarget, changeOrigin: true },
    },
  },
})
