import Link from "next/link";
import { logout } from "@/app/auth/actions";
import Avatar from "@/components/Avatar";
import NavLinks from "@/components/NavLinks";
import { createClient } from "@/lib/supabase/server";

export default async function Header() {
  const supabase = await createClient();
  const {
    data: { user },
  } = await supabase.auth.getUser();

  // "username" es el de profiles (existe siempre, lo crea un trigger al registrarse).
  // "nombre" cae al email solo si por algún motivo esa fila no está, y en ese caso
  // no hay perfil al que enlazar.
  let username: string | null = null;
  let avatarUrl: string | null = null;
  let nombre: string | null = null;
  if (user) {
    const { data: perfil } = await supabase
      .from("profiles")
      .select("username, avatar_url")
      .eq("id", user.id)
      .maybeSingle();
    username = perfil?.username ?? null;
    avatarUrl = perfil?.avatar_url ?? null;
    nombre = username ?? user.email ?? "usuario";
  }

  return (
    <header className="navbar">
      <div className="navbar-contenido">
        <Link href="/" className="navbar-marca">
          ⚽ <span>EL VEEDOR</span>
        </Link>

        <NavLinks />

        <div className="navbar-sesion">
          {user ? (
            <>
              {username ? (
                <Link
                  href={`/perfil/${encodeURIComponent(username)}`}
                  className="navbar-usuario"
                  title="Mi perfil"
                >
                  <Avatar username={username} url={avatarUrl} size={30} />
                  <span>{username}</span>
                </Link>
              ) : (
                <span className="navbar-usuario">{nombre}</span>
              )}
              <form action={logout}>
                <button type="submit" className="navbar-boton">
                  Salir
                </button>
              </form>
            </>
          ) : (
            <>
              <Link href="/login" className="navbar-boton">
                Iniciar sesión
              </Link>
              <Link href="/registro" className="navbar-boton navbar-boton-destacado">
                Registrarse
              </Link>
            </>
          )}
        </div>
      </div>
    </header>
  );
}
