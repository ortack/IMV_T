# ortack_imv – App de registro de tarjetas (PWA)

React + Vite. Funciona como PWA (instalable en móvil, tablet y PC) y está pensada
para empaquetarse más adelante con Capacitor (Android / iOS) sin reescribir nada.

## Desarrollo

```bash
npm install
npm run dev        # http://localhost:5173 (o la IP del PC desde el móvil)
npm test
```

En desarrollo `/api` y `/ws` se redirigen a Django en `http://127.0.0.1:8000`
(cámbialo con `DJANGO_URL=http://otra:8000 npm run dev`).

## Producción

```bash
npm run build      # genera dist/
```

Si la app no se sirve desde el mismo dominio que Django (por ejemplo empaquetada
con Capacitor), define `VITE_API_URL=https://imv.ortack.com` antes de compilar.

## Estructura

- `src/tarjeta/start.js`: algoritmo START de la tarjeta (pasos 1-7).
- `src/tarjeta/formulario.js`: estado del alta. Todo entra por `aplicar({campo: valor})`,
  la misma vía que usará el dictado por voz.
- `src/api.js`: cliente de la API con token y cola de altas sin conexión.
- `src/paginas/`: login, inicio, alta (1er triage), búsqueda y detalle con las
  acciones del recorrido (PSA, 2º triage, evacuación, llegada, alta in situ, exitus).
