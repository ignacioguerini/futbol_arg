-- Esquema de Supabase: Liga Profesional Argentina
-- Pegar completo en Supabase > SQL Editor > New query > Run.
-- Después ejecutar seed.sql (jugadores de ejemplo, opcional).

-- ─── Posiciones ───────────────────────────────────────
create type public.player_position as enum (
  'Arquero',
  'Lateral Derecho',
  'Lateral Izquierdo',
  'Defensor Central',
  'Volante Izquierdo',
  'Mediocampista Central',
  'Mediocampista Defensivo',
  'Mediocampista Ofensivo',
  'Extremo Derecho',
  'Extremo Izquierdo',
  'Delantero Centro'
);

-- ─── Clubes ───────────────────────────────────────────
-- Reemplaza la validación de clubes que estaba en schemas.py:
-- players.club solo puede referenciar un club de esta tabla.
create table public.clubs (
  name text primary key
);

insert into public.clubs (name) values
  ('River Plate'),
  ('Boca Juniors'),
  ('Racing Club'),
  ('Independiente'),
  ('San Lorenzo'),
  ('Huracán'),
  ('Vélez Sársfield'),
  ('Estudiantes'),
  ('Gimnasia y Esgrima La Plata'),
  ('Talleres'),
  ('Belgrano'),
  ('Godoy Cruz'),
  ('Lanús'),
  ('Banfield'),
  ('Tigre'),
  ('Defensa y Justicia'),
  ('Arsenal de Sarandí'),
  ('Platense'),
  ('Sarmiento'),
  ('Newell''s Old Boys'),
  ('Rosario Central'),
  ('Atlético Tucumán'),
  ('Central Córdoba'),
  ('Instituto'),
  ('San Martín de Tucumán'),
  ('Unión'),
  ('Colón'),
  ('Barracas Central'),
  ('Deportivo Riestra'),
  ('Argentinos Juniors'),
  ('Independiente Rivadavia');

-- ─── Jugadores ────────────────────────────────────────
create table public.players (
  id          bigint generated always as identity primary key,
  name        text not null check (char_length(name) between 2 and 100),
  nationality text not null check (char_length(nationality) between 2 and 60),
  age         int  not null check (age >= 0),
  position    public.player_position not null,
  club        text not null references public.clubs (name) on update cascade,
  photo_url   text,
  bio         text check (char_length(bio) <= 1000),
  unique (name, club)
);

create index players_club_idx on public.players (club);

-- ─── Perfiles (username) ──────────────────────────────
-- Supabase Auth guarda el email y la contraseña en auth.users.
-- Acá guardamos el username público que se muestra en las reseñas.
create table public.profiles (
  id         uuid primary key references auth.users (id) on delete cascade,
  username   text not null check (char_length(username) between 3 and 50),
  created_at timestamptz not null default now()
);

create unique index profiles_username_key on public.profiles (lower(username));

-- Crea el perfil automáticamente cuando alguien se registra.
-- El username viaja en options.data.username del signUp.
create function public.handle_new_user()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
begin
  insert into public.profiles (id, username)
  values (new.id, new.raw_user_meta_data ->> 'username');
  return new;
end;
$$;

create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.handle_new_user();

-- Para avisar "usuario en uso" antes de intentar el registro.
create function public.username_disponible(p_username text)
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select not exists (
    select 1 from public.profiles where lower(username) = lower(p_username)
  );
$$;

-- ─── Reseñas ──────────────────────────────────────────
create table public.reviews (
  id          bigint generated always as identity primary key,
  player_id   bigint not null references public.players (id) on delete cascade,
  user_id     uuid   not null references public.profiles (id) on delete cascade default auth.uid(),
  rating      numeric(3, 1) not null check (rating between 1 and 10),
  description text check (char_length(description) <= 1000),
  created_at  timestamptz not null default now()
);

create index reviews_player_idx on public.reviews (player_id, created_at desc);

-- ─── Cantidad de jugadores por club (pantalla de equipos) ─
create view public.club_player_counts
with (security_invoker = true)
as
select c.name, count(p.id)::int as players
from public.clubs c
left join public.players p on p.club = c.name
group by c.name;

-- ─── Seguridad (Row Level Security) ───────────────────
-- Cualquiera puede leer; solo un usuario logueado puede crear reseñas,
-- y solo a su nombre. Jugadores y clubes se cargan con seed.sql o con la
-- service_role key (que ignora RLS), nunca desde el navegador.
alter table public.clubs    enable row level security;
alter table public.players  enable row level security;
alter table public.profiles enable row level security;
alter table public.reviews  enable row level security;

create policy "clubes: lectura pública"
  on public.clubs for select using (true);

create policy "jugadores: lectura pública"
  on public.players for select using (true);

create policy "perfiles: lectura pública"
  on public.profiles for select using (true);

create policy "reseñas: lectura pública"
  on public.reviews for select using (true);

create policy "reseñas: crear las propias"
  on public.reviews for insert
  to authenticated
  with check ((select auth.uid()) = user_id);

-- Permisos explícitos para la Data API (no dependemos de los defaults del proyecto).
grant usage on schema public to anon, authenticated;
grant select on public.clubs, public.players, public.profiles, public.reviews,
                public.club_player_counts to anon, authenticated;
grant insert on public.reviews to authenticated;
grant execute on function public.username_disponible(text) to anon, authenticated;
