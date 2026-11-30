import Link from "next/link";
import FiltrosJugadores from "@/components/FiltrosJugadores";
import PlayerGrid from "@/components/PlayerGrid";
import SearchBar from "@/components/SearchBar";
import {
  ORDENES,
  hayFiltros,
  hrefListado,
  leerFiltros,
  type Orden,
  type ParamsListado,
} from "@/lib/filtrosJugadores";
import { posicionesDelFiltro } from "@/lib/players";
import { createClient } from "@/lib/supabase/server";
import type { Player } from "@/lib/types";

// Traer y dibujar los ~900 jugadores de una tardaba varios segundos:
// se muestran de a POR_PAGINA.
const POR_PAGINA = 60;

export default async function JugadoresPage({
  searchParams,
}: {
  searchParams: Promise<ParamsListado>;
}) {
  const params = await searchParams;
  const orden: Orden = params.orden && params.orden in ORDENES ? (params.orden as Orden) : "nombre";
  const filtros = leerFiltros(params);
  const pedida = Number.parseInt(params.pagina ?? "1", 10);
  const pagina = Number.isInteger(pedida) && pedida > 0 ? pedida : 1;
  const desde = (pagina - 1) * POR_PAGINA;

  const supabase = await createClient();
  let consulta = supabase.from("players_with_rating").select("*", { count: "exact" });
  if (filtros.posicion) consulta = consulta.in("position", posicionesDelFiltro(filtros.posicion)!);
  if (filtros.equipo) consulta = consulta.eq("club", filtros.equipo);
  if (filtros.nacionalidad) consulta = consulta.eq("nationality", filtros.nacionalidad);
  if (filtros.edadMin !== undefined) consulta = consulta.gte("age", filtros.edadMin);
  if (filtros.edadMax !== undefined) consulta = consulta.lte("age", filtros.edadMax);
  // Los jugadores sin reseñas (sin puntaje) van al final en ambos sentidos.
  if (orden !== "nombre") {
    consulta = consulta.order("avg_rating", { ascending: orden === "peor", nullsFirst: false });
  }

  // Las opciones de los filtros salen de la base: así un equipo o una
  // nacionalidad nueva aparece sola, sin tocar el código.
  const [{ data, error, count }, { data: clubes }, { data: paises }] = await Promise.all([
    consulta
      .order("name")
      .order("id")
      .range(desde, desde + POR_PAGINA - 1),
    supabase.from("clubs").select("name").order("name"),
    supabase.from("players").select("nationality").limit(5000),
  ]);
  const equipos = (clubes ?? []).map((c) => c.name as string);
  const nacionalidades = [...new Set((paises ?? []).map((p) => p.nationality as string))].sort(
    (a, b) => a.localeCompare(b, "es")
  );

  // Pedir una página más allá del final no da lista vacía: Supabase responde
  // con el error PGRST103 ("Requested range not satisfiable").
  const fueraDeRango = error?.code === "PGRST103";
  const jugadores = (data ?? []) as Player[];
  const total = count ?? 0;
  const totalPaginas = Math.max(1, Math.ceil(total / POR_PAGINA));
  const filtrando = hayFiltros(filtros);

  return (
    <>
      <SearchBar />
      <Link href="/" className="btn-volver">
        ← Volver a todos los equipos
      </Link>

      <FiltrosJugadores
        // La key rearma el formulario cuando cambian los filtros por un link
        // (por ejemplo, "Limpiar"), para que los campos muestren lo activo.
        key={hrefListado(orden, 1, filtros)}
        filtros={filtros}
        orden={orden}
        equipos={equipos}
        nacionalidades={nacionalidades}
      />

      <nav className="orden" aria-label="Ordenar jugadores">
        Ordenar:
        {(Object.keys(ORDENES) as Orden[]).map((o) => (
          <Link
            key={o}
            href={hrefListado(o, 1, filtros)}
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
              Esa página no existe.{" "}
              <Link href={hrefListado(orden, 1, filtros)}>Ir a la primera</Link>
            </>
          ) : filtrando ? (
            <>
              No hay jugadores con esos filtros.{" "}
              <Link href={hrefListado(orden, 1, {})}>Quitar los filtros</Link>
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
              <Link href={hrefListado(orden, pagina - 1, filtros)}>← Anterior</Link>
            ) : (
              <span className="deshabilitado">← Anterior</span>
            )}
            <span>
              Página {pagina} de {totalPaginas}
            </span>
            {pagina < totalPaginas ? (
              <Link href={hrefListado(orden, pagina + 1, filtros)}>Siguiente →</Link>
            ) : (
              <span className="deshabilitado">Siguiente →</span>
            )}
          </nav>
        </>
      )}
    </>
  );
}
