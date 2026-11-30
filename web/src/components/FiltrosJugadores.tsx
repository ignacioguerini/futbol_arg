import Link from "next/link";
import { GRUPOS_DE_POSICIONES } from "@/lib/players";
import {
  EDAD_MAXIMA,
  EDAD_MINIMA,
  hayFiltros,
  hrefListado,
  type Filtros,
  type Orden,
} from "@/lib/filtrosJugadores";

// Formulario GET común: funciona sin JavaScript y el resultado queda en la URL,
// así un listado filtrado se puede compartir o guardar.
export default function FiltrosJugadores({
  filtros,
  orden,
  equipos,
  nacionalidades,
}: {
  filtros: Filtros;
  orden: Orden;
  equipos: string[];
  nacionalidades: string[];
}) {
  return (
    <form className="filtros" action="/jugadores" method="get" aria-label="Filtrar jugadores">
      {orden !== "nombre" && <input type="hidden" name="orden" value={orden} />}

      <label className="filtro">
        Posición
        <select name="posicion" defaultValue={filtros.posicion ?? ""}>
          <option value="">Todas</option>
          {GRUPOS_DE_POSICIONES.map((g) => (
            <optgroup key={g.clave} label={g.titulo}>
              <option value={g.clave}>Todos los {g.titulo.toLowerCase()}</option>
              {g.posiciones.map((p) => (
                <option key={p} value={p}>
                  {p}
                </option>
              ))}
            </optgroup>
          ))}
        </select>
      </label>

      <label className="filtro">
        Equipo
        <select name="equipo" defaultValue={filtros.equipo ?? ""}>
          <option value="">Todos</option>
          {equipos.map((e) => (
            <option key={e} value={e}>
              {e}
            </option>
          ))}
        </select>
      </label>

      <label className="filtro">
        Nacionalidad
        <select name="nacionalidad" defaultValue={filtros.nacionalidad ?? ""}>
          <option value="">Todas</option>
          {nacionalidades.map((n) => (
            <option key={n} value={n}>
              {n}
            </option>
          ))}
        </select>
      </label>

      <fieldset className="filtro filtro-edad">
        <legend>Edad</legend>
        <input
          type="number"
          name="edad_min"
          min={EDAD_MINIMA}
          max={EDAD_MAXIMA}
          placeholder="desde"
          aria-label="Edad desde"
          defaultValue={filtros.edadMin}
        />
        <span aria-hidden="true">–</span>
        <input
          type="number"
          name="edad_max"
          min={EDAD_MINIMA}
          max={EDAD_MAXIMA}
          placeholder="hasta"
          aria-label="Edad hasta"
          defaultValue={filtros.edadMax}
        />
      </fieldset>

      <div className="filtros-acciones">
        <button type="submit">Filtrar</button>
        {hayFiltros(filtros) && <Link href={hrefListado(orden, 1, {})}>Limpiar</Link>}
      </div>
    </form>
  );
}
