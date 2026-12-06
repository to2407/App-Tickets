import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// Tout est empaqueté localement : l'application fonctionne hors ligne.
export default defineConfig({
  plugins: [react()],
  build: { outDir: 'dist', sourcemap: false },
  server: { proxy: { '/api': 'http://127.0.0.1:8765', '/photos': 'http://127.0.0.1:8765' } },
})
