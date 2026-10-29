"use client";

import Link from "next/link";
import { useActionState } from "react";
import { login } from "@/app/auth/actions";
import type { AuthState } from "@/lib/types";

export default function LoginForm({ next, aviso }: { next: string; aviso?: string }) {
  const [state, action, pending] = useActionState<AuthState, FormData>(login, {});
  const error = state.error ?? aviso;

  return (
    <form action={action}>
      <input type="hidden" name="next" value={next} />
      <div className="form-grupo">
        <label htmlFor="login-email">Email</label>
        <input
          id="login-email"
          type="email"
          name="email"
          autoComplete="email"
          placeholder="Tu email"
          defaultValue={state.values?.email}
          required
        />
      </div>
      <div className="form-grupo">
        <label htmlFor="login-password">Contraseña</label>
        <input
          id="login-password"
          type="password"
          name="password"
          autoComplete="current-password"
          placeholder="Tu contraseña"
          required
        />
      </div>
      {error && <div className="error">{error}</div>}
      <button className="btn-enviar" type="submit" disabled={pending}>
        {pending ? "Entrando..." : "Entrar"}
      </button>
      <p className="auth-alt">
        ¿No tenés cuenta? <Link href={`/registro?next=${encodeURIComponent(next)}`}>Registrate</Link>
      </p>
    </form>
  );
}
