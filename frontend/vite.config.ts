import { fileURLToPath, URL } from 'node:url'
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  resolve: {
    // Regex finds, so the matches are exact: a bare `@` or `lucide-react`
    // prefix-match would also rewrite `@vitejs/...` and the deep icon paths
    // inside lucide-slim.js, which would be a loop.
    alias: [
      { find: /^@\//, replacement: fileURLToPath(new URL('./src/', import.meta.url)) },
      // See lucide-slim.js - the real barrel makes Rollup parse ~1750 modules.
      { find: /^lucide-react$/, replacement: fileURLToPath(new URL('./lucide-slim.js', import.meta.url)) },
    ],
  },
  server: {
    port: 5173,
    proxy: {
      '/api': { target: 'http://127.0.0.1:8000', changeOrigin: true },
    },
  },
  build: { outDir: 'dist', sourcemap: false, chunkSizeWarningLimit: 1200 },
})
