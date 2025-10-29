import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api/auth': {
        target: 'http://127.0.0.1:9876',
        changeOrigin: true,
      },
      '/api/users': {
        target: 'http://127.0.0.1:9876',
        changeOrigin: true,
      },
      '/api/workflows': {
        target: 'http://127.0.0.1:9876',
        changeOrigin: true,
      },
      '/api/fs': {
        target: 'http://127.0.0.1:9876',
        changeOrigin: true,
      },
      '/api/executions': {
        target: 'http://127.0.0.1:9876',
        changeOrigin: true,
      },
      '/api/logs': {
        target: 'http://127.0.0.1:9876',
        changeOrigin: true,
      },
      '/api/triggers': {
        target: 'http://127.0.0.1:9876',
        changeOrigin: true,
      },
      '/api/workflow-execution': {
        target: 'http://127.0.0.1:9876',
        changeOrigin: true,
      },
      '/api/workflow-monitoring': {
        target: 'http://127.0.0.1:9876',
        changeOrigin: true,
      },
    },
  },
})


