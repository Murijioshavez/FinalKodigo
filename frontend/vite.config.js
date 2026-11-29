import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  server: {
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        configure(proxy) {
          proxy.on('error', (error, _request, response) => {
            if (error.code !== 'ECONNREFUSED' || !response || response.headersSent || response.writableEnded) return
            response.writeHead(503, { 'Content-Type': 'application/json; charset=utf-8' })
            response.end(JSON.stringify({
              detail: 'FastAPI no está disponible en el puerto 8000. Inicia el backend y recarga la página.',
            }))
          })
        },
      },
    },
  },
})
