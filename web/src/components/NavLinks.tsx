"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

// Links principales del navbar. Es client component solo para saber
// en qué página estamos y resaltar el link activo.
const LINKS = [
  { href: "/", texto: "Equipos", activo: (p: string) => p === "/" || p.startsWith("/equipo/") },
  {
    href: "/jugadores",
    texto: "Jugadores",
    activo: (p: string) =>
      p.startsWith("/jugadores") || p.startsWith("/jugador/") || p.startsWith("/buscar"),
  },
];

export default function NavLinks() {
  const pathname = usePathname();

  return (
    <nav className="navbar-links" aria-label="Principal">
      {LINKS.map((l) => {
        const activo = l.activo(pathname);
        return (
          <Link
            key={l.href}
            href={l.href}
            className={activo ? "activo" : undefined}
            aria-current={activo ? "page" : undefined}
          >
            {l.texto}
          </Link>
        );
      })}
    </nav>
  );
}
