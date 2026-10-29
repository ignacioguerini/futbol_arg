"use server";

import { revalidatePath } from "next/cache";
import { createClient } from "@/lib/supabase/server";
import type { AvatarState } from "@/lib/types";

// Tiene que coincidir con el bucket "avatars" (ver supabase/04_fotos_perfil.sql).
const BUCKET = "avatars";
const TAMANIO_MAXIMO = 2 * 1024 * 1024;
const EXTENSIONES: Record<string, string> = {
  "image/jpeg": "jpg",
  "image/png": "png",
  "image/webp": "webp",
  "image/gif": "gif",
};

async function usuarioActual() {
  const supabase = await createClient();
  const {
    data: { user },
  } = await supabase.auth.getUser();
  return { supabase, user };
}

// Borra todo lo que haya en la carpeta del usuario (fotos anteriores).
async function vaciarCarpeta(
  supabase: Awaited<ReturnType<typeof createClient>>,
  userId: string,
  excepto?: string
) {
  const { data: archivos } = await supabase.storage.from(BUCKET).list(userId);
  const aBorrar = (archivos ?? [])
    .map((a) => `${userId}/${a.name}`)
    .filter((ruta) => ruta !== excepto);
  if (aBorrar.length) await supabase.storage.from(BUCKET).remove(aBorrar);
}

export async function subirAvatar(_prev: AvatarState, formData: FormData): Promise<AvatarState> {
  const archivo = formData.get("avatar");
  if (!(archivo instanceof File) || archivo.size === 0) {
    return { error: "Elegí una imagen." };
  }
  const extension = EXTENSIONES[archivo.type];
  if (!extension) {
    return { error: "La imagen tiene que ser JPG, PNG, WEBP o GIF." };
  }
  if (archivo.size > TAMANIO_MAXIMO) {
    return { error: "La imagen no puede pesar más de 2 MB." };
  }

  const { supabase, user } = await usuarioActual();
  if (!user) return { error: "Tenés que iniciar sesión para cambiar tu foto." };

  // Nombre nuevo en cada subida: así la URL cambia y nadie ve la foto vieja cacheada.
  const ruta = `${user.id}/${Date.now()}.${extension}`;
  const { error: errorSubida } = await supabase.storage
    .from(BUCKET)
    .upload(ruta, archivo, { contentType: archivo.type });
  if (errorSubida) {
    console.error("subirAvatar:", errorSubida.message);
    return { error: "No se pudo subir la imagen. Probá de nuevo." };
  }

  const {
    data: { publicUrl },
  } = supabase.storage.from(BUCKET).getPublicUrl(ruta);

  const { error } = await supabase
    .from("profiles")
    .update({ avatar_url: publicUrl })
    .eq("id", user.id);
  if (error) {
    console.error("subirAvatar:", error.message);
    await supabase.storage.from(BUCKET).remove([ruta]);
    return { error: "No se pudo guardar la foto. Probá de nuevo." };
  }

  await vaciarCarpeta(supabase, user.id, ruta);
  revalidatePath("/", "layout");
  return { ok: true };
}

export async function quitarAvatar(): Promise<void> {
  const { supabase, user } = await usuarioActual();
  if (!user) return;

  const { error } = await supabase.from("profiles").update({ avatar_url: null }).eq("id", user.id);
  if (error) {
    console.error("quitarAvatar:", error.message);
    return;
  }
  await vaciarCarpeta(supabase, user.id);
  revalidatePath("/", "layout");
}
