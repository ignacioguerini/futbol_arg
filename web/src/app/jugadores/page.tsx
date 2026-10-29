import Link from "next/link";
import PlayerGrid from "@/components/PlayerGrid";
import SearchBar from "@/components/SearchBar";
import { createClient } from "@/lib/supabase/server";
import type { Player } from "@/lib/types";

// Traer y dibujar los ~900 jugadores de una tardaba varios segundos:
// se muestran de a POR_PAGINA.
const POR_PAGINA = 60;

// Órdenes posibles del listado (?orden=...). Por defecto, alfabético.
const ORDENES = {
  nombre: "A → Z",
  mejor: "⬆️ Mayor puntaje",
  peor: "⬇️ Menor puntaje",
} as const;
type Orden = keyof typeof ORDENES;

function hrefListado(orden: Orden, pagina: number) {
  const params = new URLSearchParams();
  if (orden !== "nombre") params.set("orden", orden);
  if (pagina > 1) params.set("pagina", String(pagina));
  const qs = params.toString();
  return qs ? `/jugadores?${qs}` : "/jugadores";
}

export default async function JugadoresPage({
  searchParams,
}: {
  searchParams: Promise<{ pagina?: string; orden?: string }>;
}) {
  const { pagina: paginaParam, orden: ordenParam } = await searchParams;
  const orden: Orden = ordenParam && ordenParam in ORDENES ? (ordenParam as Orden) : "nombre";
  const pedida = Number.parseInt(paginaParam ?? "1", 10);
  const pagina = Number.isInteger(pedida) && pedida > 0 ? pedida : 1;
  const desde = (pagina - 1) * POR_PAGINA;

  const supabase = await createClient();
  let consulta = supabase.from("players_with_rating").select("*", { count: "exact" });
  // Los jugadores sin reseñas (sin puntaje) van al final en ambos sentidos.
  if (orden !== "nombre") {
    consulta = consulta.order("avg_rating", { ascending: orden === "peor", nullsFirst: false });
  }
  const { data, error, count } = await consulta
    .order("name")
    .order("id")
    .range(desde, desde + POR_PAGINA - 1);
  // Pedir una página más allá del final no da lista vacía: Supabase responde
  // con el error PGRST103 ("Requested range not satisfiable").
  const fueraDeRango = error?.code === "PGRST103";
  const jugadores = (data ?? []) as Player[];
  const total = count ?? 0;
  const totalPaginas = Math.max(1, Math.ceil(total / POR_PAGINA));

  return (
    <>
      <SearchBar />
      <Link href="/" className="btn-volver">
        ← Volver a todos los equipos
      </Link>

      <nav className="orden" aria-label="Ordenar jugadores">
        Ordenar:
        {(Object.keys(ORDENES) as Orden[]).map((o) => (
          <Link
            key={o}
            href={hrefListado(o, 1)}
            className={o === orden ? "activo" : undefined}
            aria-current={o === orden ? "true" : undefined}
          >
            {ORDENES[o]}
          </Link>
        ))}
      </nav>

      {error && !fueraDeRango ? (
        <div className="error mensaje-centrado">No se pudieron cargar los jugadores.</div>
      ) : jugadores.length === 0 ? (
        <div className="mensaje-centrado">
          {fueraDeRango || total > 0 ? (
            <>
              Esa página no existe. <Link href={hrefListado(orden, 1)}>Ir a la primera</Link>
            </>
          ) : (
            "No hay jugadores cargados."
          )}
        </div>
      ) : (
        <>
          <PlayerGrid players={jugadores} total={total} />
          <nav className="paginacion" aria-label="Páginas">
            {pagina > 1 ? (
              <Link href={hrefListado(orden, pagina - 1)}>← Anterior</Link>
            ) : (
              <span className="deshabilitado">← Anterior</span>
            )}
            <span>
              Página {pagina} de {totalPaginas}
            </span>
            {pagina < totalPaginas ? (
              <Link href={hrefListado(orden, pagina + 1)}>Siguiente →</Link>
            ) : (
              <span className="deshabilitado">Siguiente →</span>
            )}
          </nav>
        </>
      )}
    </>
  );
}
