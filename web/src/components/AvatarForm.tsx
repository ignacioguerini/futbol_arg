"use client";

import { useActionState, useRef } from "react";
import { quitarAvatar, subirAvatar } from "@/app/perfil/actions";
import type { AvatarState } from "@/lib/types";

// Formulario para cambiar la foto propia (solo se muestra en tu perfil).
// Elegir un archivo lo sube directamente, sin botón extra.
export default function AvatarForm({ tieneFoto }: { tieneFoto: boolean }) {
  const [state, action, pending] = useActionState<AvatarState, FormData>(subirAvatar, {});
  const formRef = useRef<HTMLFormElement>(null);

  return (
    <div className="avatar-form">
      <form ref={formRef} action={action}>
        <label className={`avatar-boton${pending ? " deshabilitado" : ""}`}>
          {pending ? "Subiendo..." : tieneFoto ? "📷 Cambiar foto" : "📷 Subir foto"}
          <input
            type="file"
            name="avatar"
            accept="image/jpeg,image/png,image/webp,image/gif"
            disabled={pending}
            hidden
            onChange={(e) => {
              if (e.currentTarget.files?.length) formRef.current?.requestSubmit();
            }}
          />
        </label>
      </form>
      {tieneFoto && !pending && (
        <form action={quitarAvatar}>
          <button type="submit" className="avatar-quitar">
            Quitar foto
          </button>
        </form>
      )}
      {state.error && <div className="error">{state.error}</div>}
      <div className="avatar-ayuda">JPG, PNG, WEBP o GIF · máx. 2 MB</div>
    </div>
  );
}
