# Liga Profesional Argentina — Next.js + Supabase

Migración del proyecto FastAPI + SQLite a Next.js (App Router, TypeScript) y Supabase (Postgres + Auth).

## Puesta en marcha

1. **Instalar Node.js LTS** (https://nodejs.org). Verificar con `node -v`.
2. **Crear el proyecto en Supabase** (https://supabase.com/dashboard > New project).
3. En Supabase > **SQL Editor**, ejecutar en este orden:
   - `../supabase/schema.sql` (tablas, seguridad y triggers)
   - `../supabase/seed.sql` (25 jugadores de ejemplo, opcional)
   - `../supabase/02_votos_y_reputacion.sql` (votos 👍/👎, reputación y promedio ponderado)
   - `../supabase/03_escudos_clubes.sql` (columna para el escudo de cada club)
4. Copiar `.env.local.example` a `.env.local` y completar la URL y la clave pública
   (Supabase > Project Settings > API).
5. Instalar y correr:
   ```bash
   cd web
   npm install
   npm run dev
   ```
   Abrir http://localhost:3000

## Configuración de Auth en Supabase

- **Authentication > URL Configuration**: agregar `http://localhost:3000/auth/callback`
  (y la URL de producción cuando despliegues) en *Redirect URLs*.
- Por defecto Supabase exige **confirmar el email** al registrarse. Para desarrollar más rápido podés
  desactivarlo en Authentication > Sign In / Providers > Email > *Confirm email*; así el registro
  inicia sesión directo, como en la versión anterior.

## Votos y reputación

Cualquier usuario logueado puede votar 👍 (coincido) o 👎 (no coincido) las reseñas de otros, un voto por reseña
(tocarlo de nuevo lo quita). No se puede votar la propia reseña. Los votos individuales son privados; solo se
muestran los totales.

- **Reputación** de un autor = `(👍 + 2,5) / (👍 + 👎 + 5)`. El `+ 2,5` y el `+ 5` suavizan hacia 50 %: con pocos votos
  nadie queda en los extremos.
- **Peso** de sus reseñas = `2 ^ (2 × reputación − 1)`, entre 0,5× y 2×. Un usuario sin votos pesa 1×.
- **Promedio del jugador** = promedio de los ratings ponderado por ese peso. Se muestra junto al promedio simple.

Para cambiar la fórmula (por ejemplo, el rango 0,5×–2× o cuánto suaviza), editar las vistas
`reviewer_reputation` y `player_rating_stats` en `../supabase/02_votos_y_reputacion.sql`.

## Perfiles de usuario

`/perfil/[username]` (pública, sin login) muestra el nombre de la cuenta, todas sus reseñas —con link
al jugador de cada una— y su **confiabilidad**: el porcentaje de 👍 sobre el total de votos que recibió
en todas sus reseñas. No usa una fórmula nueva: reutiliza los mismos `up`/`down` de la vista
`reviewer_reputation` del punto anterior, así que confiabilidad y peso siempre están en sintonía.

- Con **90 % o más** de confiabilidad (y al menos 5 votos) aparece la insignia 🏆 *Usuario confiable*.
- Con **25 % o menos** aparece ⚠️ *Poco confiable*.
- Con menos de 5 votos en total no se muestra insignia, para que un único voto no decida el rango.
  Ese mínimo se ajusta con `VOTOS_MINIMOS_PARA_RANGO` en `src/app/perfil/[username]/page.tsx`.

El link "Mi perfil" del header y el nombre de cada autor debajo de una reseña llevan a este perfil.

## Escudos de los clubes

La grilla de equipos (`/`) y el título de cada ficha de club (`/equipo/[club]`) muestran el escudo,
guardado en `clubs.logo_url` como una ruta local (por ejemplo `/escudos/river-plate.png`) que apunta a
un archivo en `web/public/escudos/`. Si un club no tiene `logo_url`, se muestra un ⚽ de relleno en vez
de romper la página.

**Opción automática (recomendada):** `../supabase/cargar_escudos.py` descarga los 31 escudos desde
API-Football (28 de la Liga Profesional 2024 en un solo pedido, más 3 buscados por nombre porque no
juegan esa temporada: Arsenal de Sarandí, Colón, San Martín de Tucumán), los guarda en
`web/public/escudos/` y actualiza `clubs.logo_url` en Supabase. Necesita las mismas variables que
`seed_players_api.py` (`FOOTBALL_API_KEY`, `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY` en el `.env` de
la raíz). Se corre una vez desde la raíz del repo:
```
python supabase/cargar_escudos.py
```

**Opción manual:** si preferís tus propios escudos (por ejemplo para no depender de una API de
terceros, o con otro diseño):
1. Ejecutá primero `../supabase/03_escudos_clubes.sql` en Supabase.
2. Poné cada imagen en `web/public/escudos/`, en cualquier formato que sirva un navegador (`.png`,
   `.svg`, `.webp`). El nombre de archivo es libre.
3. En Supabase > SQL Editor, por cada club:
   ```sql
   update public.clubs set logo_url = '/escudos/river-plate.png' where name = 'River Plate';
   ```
   La ruta siempre empieza con `/escudos/` (así queda relativa a `web/public/`) y tiene que coincidir
   exactamente con el nombre del archivo que subiste.

## Cargar más jugadores desde API-Football

`../supabase/seed_players_api.py` reemplaza a `scripts/seed_players.py`. Agregar al `.env` de la raíz
`SUPABASE_URL` y `SUPABASE_SERVICE_ROLE_KEY` (clave secreta: nunca en `web/` ni con prefijo `NEXT_PUBLIC_`).

## Equivalencias con la versión anterior

| Antes (FastAPI)               | Ahora                                             |
| ----------------------------- | ------------------------------------------------- |
| `GET /players`                | `/jugadores` (Server Component)                   |
| `GET /players/buscar`         | `/buscar?q=...`                                   |
| `GET /players/por-club/{c}`   | `/equipo/[club]`                                  |
| `GET /reviews/players/{id}/…` | `/jugador/[id]` (ficha + reseñas)                 |
| `POST /reviews`               | Server Action `crearResena` + política RLS        |
| `/users/registro`, `/login`   | Supabase Auth + `/registro`, `/login`             |
| JWT propio + bcrypt           | Sesión en cookies gestionada por `@supabase/ssr`  |
| Modal de jugador              | Página `/jugador/[id]`                            |
| —                              | `/perfil/[username]` (nuevo: perfiles públicos)    |
