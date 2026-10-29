-- Promedio de cada jugador en los listados (tarjetas y orden por puntaje).
-- Ejecutar en Supabase > SQL Editor DESPUÉS de los scripts anteriores
-- (schema.sql, 02_..., 03_..., 04_...). Se corre una sola vez.

-- Cada jugador con su promedio ponderado (el mismo que muestra su ficha) y la
-- cantidad de reseñas. Sin reseñas, avg_rating queda en null y reviews en 0.
-- Corre con los permisos de quien consulta; player_rating_stats sigue
-- corriendo con los de su dueño, así que los votos privados no se exponen.
create view public.players_with_rating
with (security_invoker = true)
as
select
  p.*,
  s.weighted_avg               as avg_rating,
  coalesce(s.reviews, 0)::int  as reviews
from public.players p
left join public.player_rating_stats s on s.player_id = p.id;

grant select on public.players_with_rating to anon, authenticated;
