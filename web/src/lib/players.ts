import type { Player } from "@/lib/types";

// A qué grupo pertenece cada posición del enum player_position, para poder
// ordenar el plantel como arqueros → defensores → mediocampistas → delanteros.
const GRUPO_POR_POSICION: Record<string, number> = {
  Arquero: 0,
  "Lateral Derecho": 1,
  "Lateral Izquierdo": 1,
  "Defensor Central": 1,
  "Volante Izquierdo": 2,
  "Mediocampista Central": 2,
  "Mediocampista Defensivo": 2,
  "Mediocampista Ofensivo": 2,
  "Extremo Derecho": 3,
  "Extremo Izquierdo": 3,
  "Delantero Centro": 3,
};

// Arqueros primero, después defensores, mediocampistas y delanteros;
// dentro de cada grupo, alfabético.
export function ordenarPorPosicion(jugadores: Player[]): Player[] {
  return [...jugadores].sort((a, b) => {
    const grupoA = GRUPO_POR_POSICION[a.position] ?? 99;
    const grupoB = GRUPO_POR_POSICION[b.position] ?? 99;
    if (grupoA !== grupoB) return grupoA - grupoB;
    return a.name.localeCompare(b.name, "es");
  });
}

const NOMBRE_GRUPO = ["🧤 Arqueros", "🛡️ Defensores", "🎯 Mediocampistas", "⚽ Delanteros"];

// Para el filtro de posición del listado: cada grupo con sus posiciones,
// así se puede filtrar por una posición puntual o por el grupo entero.
export const GRUPOS_DE_POSICIONES = [
  { clave: "arqueros", titulo: "Arqueros" },
  { clave: "defensores", titulo: "Defensores" },
  { clave: "mediocampistas", titulo: "Mediocampistas" },
  { clave: "delanteros", titulo: "Delanteros" },
].map((grupo, i) => ({
  ...grupo,
  posiciones: Object.keys(GRUPO_POR_POSICION).filter((p) => GRUPO_POR_POSICION[p] === i),
}));

// Posiciones que corresponden a un valor del filtro: una posición del enum
// o la clave de un grupo. Un valor desconocido no filtra nada (null).
export function posicionesDelFiltro(valor: string): string[] | null {
  if (valor in GRUPO_POR_POSICION) return [valor];
  return GRUPOS_DE_POSICIONES.find((g) => g.clave === valor)?.posiciones ?? null;
}

export type GrupoDeJugadores = { titulo: string; jugadores: Player[] };

// Igual que ordenarPorPosicion, pero devuelve los jugadores separados en
// secciones (arqueros, defensores, ...) para poner un título entre cada una.
export function agruparPorPosicion(jugadores: Player[]): GrupoDeJugadores[] {
  const grupos: GrupoDeJugadores[] = [];
  for (const j of ordenarPorPosicion(jugadores)) {
    const titulo = NOMBRE_GRUPO[GRUPO_POR_POSICION[j.position] ?? -1] ?? "Otros";
    const ultimo = grupos.at(-1);
    if (ultimo?.titulo === titulo) {
      ultimo.jugadores.push(j);
    } else {
      grupos.push({ titulo, jugadores: [j] });
    }
  }
  return grupos;
}
