"use client";

import Link from "next/link";
import { useActionState } from "react";
import { registro } from "@/app/auth/actions";
import type { AuthState } from "@/lib/types";

export default function RegistroForm({ next }: { next: string }) {
  const [state, action, pending] = useActionState<AuthState, FormData>(registro, {});

  return (
    <form action={action}>
      <input type="hidden" name="next" value={next} />
      <div className="form-grupo">
        <label htmlFor="reg-username">Usuario</label>
        <input
          id="reg-username"
          type="text"
          name="username"
          autoComplete="username"
          placeholder="Elegí un usuario"
          minLength={3}
          maxLength={50}
          defaultValue={state.values?.username}
          required
        />
      </div>
      <div className="form-grupo">
        <label htmlFor="reg-email">Email</label>
        <input
          id="reg-email"
          type="email"
          name="email"
          autoComplete="email"
          placeholder="Tu email"
          defaultValue={state.values?.email}
          required
        />
      </div>
      <div className="form-grupo">
        <label htmlFor="reg-password">Contraseña</label>
        <input
          id="reg-password"
          type="password"
          name="password"
          autoComplete="new-password"
          placeholder="Mínimo 6 caracteres"
          minLength={6}
          maxLength={100}
          required
        />
      </div>
      {state.error && <div className="error">{state.error}</div>}
      {state.info && <div className="info">{state.info}</div>}
      <button className="btn-enviar" type="submit" disabled={pending}>
        {pending ? "Creando cuenta..." : "Crear cuenta"}
      </button>
      <p className="auth-alt">
        ¿Ya tenés cuenta? <Link href={`/login?next=${encodeURIComponent(next)}`}>Iniciá sesión</Link>
      </p>
    </form>
  );
}
