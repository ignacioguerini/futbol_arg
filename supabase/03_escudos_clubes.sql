-- Escudos de los clubes. Ejecutar DESPUÉS de schema.sql y 02_votos_y_reputacion.sql.
-- Después de correr esto, completar logo_url con supabase/cargar_escudos.py
-- (automático) o a mano (ver el README de web/ para el paso a paso).

alter table public.clubs add column if not exists logo_url text;

-- club_player_counts ya existía (ver 02_votos_y_reputacion.sql): se reemplaza
-- para que también traiga el escudo, sin tocar los permisos que ya tenía.
-- logo_url va al final: CREATE OR REPLACE VIEW no permite reordenar columnas
-- existentes, solo agregar nuevas al final.
create or replace view public.club_player_counts
with (security_invoker = true)
as
select c.name, count(p.id)::int as players, c.logo_url
from public.clubs c
left join public.players p on p.club = c.name
group by c.name, c.logo_url;

grant select on public.club_player_counts to anon, authenticated;
