import Link from "next/link";
import Bandera from "@/components/Bandera";
import { agruparPorPosicion } from "@/lib/players";
import type { Player } from "@/lib/types";

// Color del puntaje según la escala 1–10: rojo los más bajos, verde los más altos.
function nivelPuntaje(promedio: number): string {
  if (promedio >= 8.5) return "excelente";
  if (promedio >= 7) return "bueno";
  if (promedio >= 5.5) return "regular";
  if (promedio >= 4) return "flojo";
  return "malo";
}

function Puntaje({ j }: { j: Player }) {
  if (j.avg_rating == null) {
    return (
      <span className="puntaje puntaje-vacio" title="Todavía no tiene reseñas">
        –
      </span>
    );
  }
  const cant = j.reviews ?? 0;
  return (
    <span
      className={`puntaje puntaje-${nivelPuntaje(j.avg_rating)}`}
      title={`Promedio ${j.avg_rating.toFixed(1)} (${cant} reseña${cant !== 1 ? "s" : ""})`}
    >
      {j.avg_rating.toFixed(1)}
    </span>
  );
}

function Tarjeta({ j }: { j: Player }) {
  return (
    <Link href={`/jugador/${j.id}`} className="tarjeta">
      <Puntaje j={j} />
      <h2>{j.name}</h2>
      <span className="posicion">{j.position}</span>
      <p>🏟️ {j.club}</p>
      <p>
        <Bandera pais={j.nationality} /> · 🎂 {j.age} años
      </p>
      <span className="btn-resena">⭐ Ver reseñas y calificar</span>
    </Link>
  );
}

export default function PlayerGrid({
  players,
  agruparPorPosicion: agrupar = false,
  total = players.length,
}: {
  players: Player[];
  // Total real cuando la lista viene paginada (players es solo la página actual).
  total?: number;
  // Separa la lista en secciones (arqueros, defensores, ...) con un título
  // arriba de cada una. Pensado para la ficha de un equipo; en listados
  // mixtos (todos los jugadores, resultados de búsqueda) queda sin agrupar.
  agruparPorPosicion?: boolean;
}) {
  return (
    <>
      <div className="contador">
        {total} jugador{total !== 1 ? "es" : ""} encontrado
        {total !== 1 ? "s" : ""}
      </div>

      {agrupar ? (
        agruparPorPosicion(players).map((grupo) => (
          <section key={grupo.titulo}>
            <h3 className="titulo-posicion">
              {grupo.titulo} <span className="titulo-posicion-cant">({grupo.jugadores.length})</span>
            </h3>
            <div className="grilla">
              {grupo.jugadores.map((j) => (
                <Tarjeta key={j.id} j={j} />
              ))}
            </div>
          </section>
        ))
      ) : (
        <div className="grilla">
          {players.map((j) => (
            <Tarjeta key={j.id} j={j} />
          ))}
        </div>
      )}
    </>
  );
}
