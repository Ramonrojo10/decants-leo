# Decants Leo (decantsleo.online)

Sitio de Leo para sus Seiko Mods en Tijuana: armador de relojes (builder) y catálogo de stock.

## Stack y comandos
vinext (Next 16 App Router sobre Vite) + React 19.
- `npm install`
- `npm run dev`
- `npm test` (compila y corre las pruebas; córrelo antes de subir cambios)

## Publicar
- Haz commit y push a la rama `rediseno-armador`. Eso es lo que publica.
- Nunca trabajes ni subas cambios a `main`.
- En unos 3 a 10 minutos el sitio detecta el commit, lo compila de prueba y se reinicia solo (unos 2 minutos sin servicio mientras reinicia).
- Si el build falla, NO se publica y sigue la versión anterior.
- Revisa el estado en https://decantsleo.online/api/version: compara `running` con el commit que subiste; si falló, ahí viene el final del error.

## Catálogo
Productos, precios y fotos se manejan con el conector del catálogo (aparte). Viven en el servidor, no en el código. `app/data/products.ts` es solo la semilla inicial: editarlo no cambia el catálogo en vivo.

## Reglas
- Nunca subas secretos ni pongas llaves en el código. No toques `app/lib/leo-key.ts` salvo que te lo pidan.
- Los archivos (imágenes, videos, frames) van en `public/`; los videos y frames grandes ya están ahí.
- El sitio está en español (`/`) y en inglés (`/en`). Escribe los textos en español en el código y agrega su traducción en `app/lib/i18n.ts` (o en `app/components/style-landing-en.ts`).
- Si en /api/version el estado es `failed`, corrige el error, corre `npm test` y vuelve a subir; el siguiente commit se intenta solo.
