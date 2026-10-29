-- Votos (👍/👎) en reseñas, reputación de los autores y promedio ponderado.
-- Ejecutar en Supabase > SQL Editor DESPUÉS de schema.sql. Se corre una sola vez.

-- ─── Votos ────────────────────────────────────────────
create table public.review_votes (
  review_id  bigint   not null references public.reviews (id) on delete cascade,
  user_id    uuid     not null references public.profiles (id) on delete cascade default auth.uid(),
  value      smallint not null check (value in (1, -1)),  -- 1 = 👍 (coincido), -1 = 👎
  created_at timestamptz not null default now(),
  primary key (review_id, user_id)                        -- un voto por usuario y reseña
);

create index review_votes_user_idx on public.review_votes (user_id);

alter table public.review_votes enable row level security;

-- Los votos individuales son privados: cada usuario ve solo los suyos.
-- Lo público son los totales, que salen de las vistas de más abajo.
create policy "votos: ver los propios"
  on public.review_votes for select
  to authenticated
  using ((select auth.uid()) = user_id);

-- Votar a nombre propio y nunca en una reseña propia.
create policy "votos: crear los propios"
  on public.review_votes for insert
  to authenticated
  with check (
    (select auth.uid()) = user_id
    and not exists (
      select 1 from public.reviews r
      where r.id = review_id and r.user_id = (select auth.uid())
    )
  );

create policy "votos: cambiar los propios"
  on public.review_votes for update
  to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);

create policy "votos: borrar los propios"
  on public.review_votes for delete
  to authenticated
  using ((select auth.uid()) = user_id);

grant select, insert, delete on public.review_votes to authenticated;
grant update (value) on public.review_votes to authenticated;  -- solo se puede cambiar el sentido del voto

-- ─── Totales por reseña ───────────────────────────────
-- Estas vistas corren con los permisos de su dueño (a propósito): así pueden
-- contar los votos de todos aunque cada usuario solo pueda ver los suyos.
create view public.review_vote_counts as
select
  r.id as review_id,
  (count(*) filter (where v.value = 1))::int  as up,
  (count(*) filter (where v.value = -1))::int as down
from public.reviews r
left join public.review_votes v on v.review_id = r.id
group by r.id;

-- ─── Reputación de quien escribe ──────────────────────
-- reputación = (👍 + 2,5) / (👍 + 👎 + 5): proporción de aprobación suavizada hacia 50 %,
--              para que con pocos votos no salte a los extremos.
-- peso       = 2 ^ (2 × reputación − 1): 0,5× con todo 👎, 1× en el medio, 2× con todo 👍.
create view public.reviewer_reputation as
select
  user_id,
  up,
  down,
  power(2::numeric, 2 * ((up + 2.5) / (up + down + 5)) - 1)::numeric(4, 2) as weight
from (
  select
    r.user_id,
    (count(*) filter (where v.value = 1))::int  as up,
    (count(*) filter (where v.value = -1))::int as down
  from public.reviews r
  left join public.review_votes v on v.review_id = r.id
  group by r.user_id
) t;

-- ─── Promedio de cada jugador ─────────────────────────
-- Cada rating cuenta según el peso de su autor.
create view public.player_rating_stats as
select
  r.player_id,
  count(*)::int                                          as reviews,
  round(avg(r.rating), 1)                                as simple_avg,
  round(sum(r.rating * rep.weight) / sum(rep.weight), 1) as weighted_avg
from public.reviews r
join public.reviewer_reputation rep on rep.user_id = r.user_id
group by r.player_id;

grant select on public.review_vote_counts,
                public.reviewer_reputation,
                public.player_rating_stats to anon, authenticated;
