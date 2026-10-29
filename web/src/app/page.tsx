import Link from "next/link";
import SearchBar from "@/components/SearchBar";
import { createClient } from "@/lib/supabase/server";
import type { ClubCount } from "@/lib/types";

export default async function Home() {
  const supabase = await createClient();
  const { data, error } = await supabase
    .from("club_player_counts")
    .select("name, logo_url, players")
    .order("name");
  const clubes = (data ?? []) as ClubCount[];

  return (
    <>
      <SearchBar />

      <h2 className="titulo-seccion">🏟️ Filtrá por equipo</h2>
      {error ? (
        <div className="error mensaje-centrado">No se pudieron cargar los equipos.</div>
      ) : (
        <div className="grilla-equipos">
          {clubes.map((club) => (
            <Link
              key={club.name}
              href={`/equipo/${encodeURIComponent(club.name)}`}
              className="tarjeta-equipo"
            >
              {club.logo_url ? (
                <img
                  src={club.logo_url}
                  alt={`Escudo de ${club.name}`}
                  className="equipo-escudo"
                  loading="lazy"
                  width={56}
                  height={56}
                />
              ) : (
                <div className="equipo-escudo equipo-escudo-vacio" aria-hidden="true">
                  ⚽
                </div>
              )}
              <div className="equipo-nombre">{club.name}</div>
              <div className="equipo-cant">{club.players} jugadores</div>
            </Link>
          ))}
        </div>
      )}
    </>
  );
}
