"use server";

import { revalidatePath } from "next/cache";
import { headers } from "next/headers";
import { redirect } from "next/navigation";
import { createClient } from "@/lib/supabase/server";
import type { AuthState } from "@/lib/types";

// Solo permitimos volver a rutas internas (evita open redirect).
function rutaSegura(valor: FormDataEntryValue | null): string {
  const ruta = typeof valor === "string" ? valor : "";
  return ruta.startsWith("/") && !ruta.startsWith("//") && !ruta.startsWith("/\\") ? ruta : "/";
}

export async function login(_prev: AuthState, formData: FormData): Promise<AuthState> {
  const email = String(formData.get("email") ?? "").trim();
  const password = String(formData.get("password") ?? "");

  if (!email || !password) {
    return { error: "Completá todos los campos.", values: { email } };
  }

  const supabase = await createClient();
  const { error } = await supabase.auth.signInWithPassword({ email, password });

  if (error) {
    return {
      error:
        error.code === "email_not_confirmed"
          ? "Todavía no confirmaste tu email. Revisá tu casilla."
          : "Email o contraseña incorrectos.",
      values: { email },
    };
  }

  revalidatePath("/", "layout");
  redirect(rutaSegura(formData.get("next")));
}

export async function registro(_prev: AuthState, formData: FormData): Promise<AuthState> {
  const username = String(formData.get("username") ?? "").trim();
  const email = String(formData.get("email") ?? "").trim();
  const password = String(formData.get("password") ?? "");
  const values = { username, email };

  if (!username || !email || !password) {
    return { error: "Completá todos los campos.", values };
  }
  if (username.length < 3 || username.length > 50) {
    return { error: "El usuario debe tener entre 3 y 50 caracteres.", values };
  }
  if (password.length < 6 || password.length > 100) {
    return { error: "La contraseña debe tener entre 6 y 100 caracteres.", values };
  }

  const supabase = await createClient();

  const { data: disponible } = await supabase.rpc("username_disponible", {
    p_username: username,
  });
  if (disponible === false) {
    return { error: "El nombre de usuario ya está en uso.", values };
  }

  const origin = (await headers()).get("origin") ?? "";
  const { data, error } = await supabase.auth.signUp({
    email,
    password,
    options: {
      data: { username },
      emailRedirectTo: `${origin}/auth/callback`,
    },
  });

  // Con confirmación de email activada, Supabase no devuelve error si el email
  // ya existe: devuelve un usuario sin identidades.
  if (error?.code === "user_already_exists" || data.user?.identities?.length === 0) {
    return { error: "El email ya está registrado.", values };
  }
  if (error) {
    return {
      error:
        error.code === "weak_password"
          ? "La contraseña es demasiado débil."
          : "No se pudo crear la cuenta. Probá de nuevo en un rato.",
      values,
    };
  }

  // Sin confirmación de email hay sesión inmediata (igual que el login automático de antes).
  if (data.session) {
    revalidatePath("/", "layout");
    redirect(rutaSegura(formData.get("next")));
  }

  return { info: "¡Listo! Te enviamos un email para confirmar tu cuenta.", values: {} };
}

export async function logout() {
  const supabase = await createClient();
  await supabase.auth.signOut();
  revalidatePath("/", "layout");
  redirect("/");
}
