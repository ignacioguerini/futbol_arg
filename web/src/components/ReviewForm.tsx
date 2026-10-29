"use client";

import { useActionState } from "react";
import { crearResena } from "@/app/jugador/[id]/actions";
import type { ResenaState } from "@/lib/types";

export default function ReviewForm({ playerId }: { playerId: number }) {
  const [state, action, pending] = useActionState<ResenaState, FormData>(crearResena, {});

  return (
    <form action={action}>
      <input type="hidden" name="player_id" value={playerId} />
      <div className="form-grupo">
        <label htmlFor="rating">Rating (1.0 a 10.0)</label>
        <input
          id="rating"
          type="number"
          name="rating"
          min="1"
          max="10"
          step="0.1"
          placeholder="Ej: 8.5"
          defaultValue={state.values?.rating}
          required
        />
      </div>
      <div className="form-grupo">
        <label htmlFor="description">Comentario (opcional)</label>
        <textarea
          id="description"
          name="description"
          rows={3}
          maxLength={1000}
          placeholder="Tu opinión sobre el jugador..."
          defaultValue={state.values?.description}
        />
      </div>
      {state.error && <div className="error">{state.error}</div>}
      <button className="btn-enviar" type="submit" disabled={pending}>
        {pending ? "Enviando..." : "Enviar reseña"}
      </button>
    </form>
  );
}
