import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

export default defineConfig({
  plugins: [react()],
  server: {
    host: '127.0.0.1',
    port: Number(process.env.FRONTEND_PORT || 5173),
    proxy: { '/api': 'http://127.0.0.1:' + (process.env.API_PORT || '8000') },
  },
  test: { environment: 'jsdom', setupFiles: ['./src/test-setup.ts'] },
})
