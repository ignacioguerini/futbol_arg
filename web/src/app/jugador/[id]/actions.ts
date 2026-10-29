"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import { createClient } from "@/lib/supabase/server";
import type { ResenaState } from "@/lib/types";

// 👍 / 👎 en una reseña. Tocar el mismo voto otra vez lo quita; tocar el otro lo cambia.
// Las políticas RLS impiden votar la propia reseña o votar a nombre de otro.
export async function votar(formData: FormData): Promise<void> {
  const reviewId = Number(formData.get("review_id"));
  const playerId = Number(formData.get("player_id"));
  const value = Number(formData.get("value"));

  if (!Number.isInteger(reviewId) || !Number.isInteger(playerId) || (value !== 1 && value !== -1)) {
    return;
  }

  const supabase = await createClient();
  const {
    data: { user },
  } = await supabase.auth.getUser();
  if (!user) redirect(`/login?next=/jugador/${playerId}`);

  const { data: actual } = await supabase
    .from("review_votes")
    .select("value")
    .eq("review_id", reviewId)
    .eq("user_id", user.id)
    .maybeSingle();

  const { error } =
    actual?.value === value
      ? await supabase.from("review_votes").delete().eq("review_id", reviewId).eq("user_id", user.id)
      : actual
        ? await supabase
            .from("review_votes")
            .update({ value })
            .eq("review_id", reviewId)
            .eq("user_id", user.id)
        : await supabase.from("review_votes").insert({ review_id: reviewId, value });

  if (error) console.error("votar:", error.message);

  revalidatePath(`/jugador/${playerId}`);
}

export async function crearResena(_prev: ResenaState, formData: FormData): Promise<ResenaState> {
  const playerId = Number(formData.get("player_id"));
  const ratingRaw = String(formData.get("rating") ?? "").trim();
  const description = String(formData.get("description") ?? "").trim();
  const values = { rating: ratingRaw, description };

  if (!Number.isInteger(playerId)) {
    return { error: "Jugador inválido.", values };
  }
  if (!ratingRaw) {
    return { error: "El rating es obligatorio.", values };
  }
  // Un solo decimal como máximo, igual que la validación del backend anterior.
  if (!/^\d{1,2}(\.\d)?$/.test(ratingRaw)) {
    return { error: "Ingresá un número entre 1 y 10 con un solo decimal. Ej: 8.5", values };
  }
  const rating = Number(ratingRaw);
  if (rating < 1 || rating > 10) {
    return { error: "El rating debe ser entre 1 y 10.", values };
  }
  if (description.length > 1000) {
    return { error: "El comentario no puede superar los 1000 caracteres.", values };
  }

  const supabase = await createClient();
  const {
    data: { user },
  } = await supabase.auth.getUser();
  if (!user) {
    return { error: "Tenés que iniciar sesión para dejar una reseña.", values };
  }

  // user_id se completa solo con auth.uid() y las políticas RLS verifican que sea el tuyo.
  const { error } = await supabase.from("reviews").insert({
    player_id: playerId,
    rating,
    description: description || null,
  });

  if (error) {
    return {
      error:
        error.code === "23503"
          ? "No existe ese jugador."
          : "No se pudo enviar la reseña. Probá de nuevo.",
      values,
    };
  }

  revalidatePath(`/jugador/${playerId}`);
  return { ok: true };
}
