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
