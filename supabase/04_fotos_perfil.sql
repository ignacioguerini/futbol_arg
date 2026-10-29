-- Fotos de perfil. Ejecutar en Supabase > SQL Editor DESPUÉS de los scripts
-- anteriores (schema.sql, 02_..., 03_...). Se corre una sola vez.

-- ─── Columna en profiles ──────────────────────────────
alter table public.profiles add column if not exists avatar_url text;

-- Cada usuario puede cambiar SOLO su foto (no el username ni nada más).
create policy "perfiles: editar el propio"
  on public.profiles for update
  to authenticated
  using ((select auth.uid()) = id)
  with check ((select auth.uid()) = id);

grant update (avatar_url) on public.profiles to authenticated;

-- ─── Bucket de Storage ────────────────────────────────
-- Público para lectura (las fotos se ven sin iniciar sesión).
-- Límite de 2 MB y solo imágenes, validado también por Supabase.
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('avatars', 'avatars', true, 2097152,
        array['image/jpeg', 'image/png', 'image/webp', 'image/gif'])
on conflict (id) do update
  set public = excluded.public,
      file_size_limit = excluded.file_size_limit,
      allowed_mime_types = excluded.allowed_mime_types;

-- Cada usuario sube, reemplaza y borra archivos solo dentro de su carpeta:
-- avatars/<su user id>/...
create policy "avatars: subir en su carpeta"
  on storage.objects for insert
  to authenticated
  with check (
    bucket_id = 'avatars'
    and (storage.foldername(name))[1] = (select auth.uid())::text
  );

create policy "avatars: reemplazar en su carpeta"
  on storage.objects for update
  to authenticated
  using (
    bucket_id = 'avatars'
    and (storage.foldername(name))[1] = (select auth.uid())::text
  );

create policy "avatars: borrar en su carpeta"
  on storage.objects for delete
  to authenticated
  using (
    bucket_id = 'avatars'
    and (storage.foldername(name))[1] = (select auth.uid())::text
  );

-- Para poder listar (y así borrar la foto anterior al subir una nueva).
create policy "avatars: listar su carpeta"
  on storage.objects for select
  to authenticated
  using (
    bucket_id = 'avatars'
    and (storage.foldername(name))[1] = (select auth.uid())::text
  );
