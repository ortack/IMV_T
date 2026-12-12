import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { VitePWA } from 'vite-plugin-pwa'
import basicSsl from '@vitejs/plugin-basic-ssl'

// En desarrollo, /api y /ws se redirigen al Django local (evita CORS).
const DJANGO = process.env.DJANGO_URL || 'http://127.0.0.1:8000'
// npm run dev:https (modo "https"): certificado autofirmado para que el movil pueda usar
// microfono, camara y GPS, que el navegador solo permite en paginas seguras.

export default defineConfig(({ mode }) => ({
  plugins: [
    react(),
    ...(mode === 'https' ? [basicSsl({ name: 'imv-demo' })] : []),
    VitePWA({
      registerType: 'autoUpdate',
      manifest: {
        name: 'IMV SUMMA 112 - Registro de tarjetas',
        short_name: 'IMV',
        lang: 'es',
        display: 'standalone',
        orientation: 'portrait',
        background_color: '#ffffff',
        theme_color: '#b71c1c',
        icons: [{ src: 'icono.svg', sizes: 'any', type: 'image/svg+xml', purpose: 'any' }],
      },
      workbox: { navigateFallbackDenylist: [/^\/api/, /^\/ws/, /^\/admin/] },
    }),
  ],
  server: {
    proxy: {
      '/api': DJANGO,
      '/ws': { target: DJANGO.replace('http', 'ws'), ws: true },
    },
  },
  test: { environment: 'node' },
}))
