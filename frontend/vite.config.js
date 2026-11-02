import { defineConfig } from 'vite'
import { svelte } from '@sveltejs/vite-plugin-svelte'

// Backend al que apunta el dev server.
// - Producción (build): no aplica.
// - Dev contra prod:  VITE_API_TARGET=http://localhost:8000 (por defecto)
// - Dev contra dev:   VITE_API_TARGET=http://localhost:8001
const apiTarget = process.env.VITE_API_TARGET || 'http://localhost:8000'

export default defineConfig({
  plugins: [svelte()],
  base: '',
  build: {
    outDir: 'static',
    emptyOutDir: true,
  },
  server: {
    proxy: {
      '/api': apiTarget,
    },
  },
})
