import { posicionesDelFiltro } from "@/lib/players";

// Órdenes posibles del listado (?orden=...). Por defecto, alfabético.
export const ORDENES = {
  nombre: "A → Z",
  mejor: "⬆️ Mayor puntaje",
  peor: "⬇️ Menor puntaje",
} as const;
export type Orden = keyof typeof ORDENES;

// Rango aceptado para la edad; los jugadores cargados van de 17 a 41 años.
export const EDAD_MINIMA = 15;
export const EDAD_MAXIMA = 50;

export type Filtros = {
  posicion?: string;
  equipo?: string;
  nacionalidad?: string;
  edadMin?: number;
  edadMax?: number;
};

export type ParamsListado = {
  pagina?: string;
  orden?: string;
  posicion?: string;
  equipo?: string;
  nacionalidad?: string;
  edad_min?: string;
  edad_max?: string;
};

function edad(valor?: string): number | undefined {
  const n = Number.parseInt(valor ?? "", 10);
  return Number.isInteger(n) && n >= EDAD_MINIMA && n <= EDAD_MAXIMA ? n : undefined;
}

function texto(valor?: string): string | undefined {
  const limpio = valor?.trim();
  return limpio ? limpio : undefined;
}

// Lee los filtros de la URL. Lo que no es válido se ignora en vez de dar error:
// el formulario manda los campos vacíos como "" y alguien puede editar la URL a mano.
export function leerFiltros(params: ParamsListado): Filtros {
  const posicion = texto(params.posicion);
  let edadMin = edad(params.edad_min);
  let edadMax = edad(params.edad_max);
  // "Desde 30 hasta 20" se interpreta como de 20 a 30.
  if (edadMin !== undefined && edadMax !== undefined && edadMin > edadMax) {
    [edadMin, edadMax] = [edadMax, edadMin];
  }
  return {
    posicion: posicion && posicionesDelFiltro(posicion) ? posicion : undefined,
    equipo: texto(params.equipo),
    nacionalidad: texto(params.nacionalidad),
    edadMin,
    edadMax,
  };
}

export function hayFiltros(f: Filtros): boolean {
  return Object.values(f).some((v) => v !== undefined);
}

// Link al listado conservando el orden y los filtros activos.
export function hrefListado(orden: Orden, pagina: number, f: Filtros): string {
  const params = new URLSearchParams();
  if (orden !== "nombre") params.set("orden", orden);
  if (f.posicion) params.set("posicion", f.posicion);
  if (f.equipo) params.set("equipo", f.equipo);
  if (f.nacionalidad) params.set("nacionalidad", f.nacionalidad);
  if (f.edadMin !== undefined) params.set("edad_min", String(f.edadMin));
  if (f.edadMax !== undefined) params.set("edad_max", String(f.edadMax));
  if (pagina > 1) params.set("pagina", String(pagina));
  const qs = params.toString();
  return qs ? `/jugadores?${qs}` : "/jugadores";
}
