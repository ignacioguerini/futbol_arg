import Link from "next/link";
import { notFound } from "next/navigation";
import PlayerGrid from "@/components/PlayerGrid";
import { createClient } from "@/lib/supabase/server";
import type { Player } from "@/lib/types";

export default async function EquipoPage({ params }: { params: Promise<{ club: string }> }) {
  const { club: clubParam } = await params;

  let club: string;
  try {
    club = decodeURIComponent(clubParam);
  } catch {
    notFound();
  }

  const supabase = await createClient();

  const { data: clubRow } = await supabase
    .from("clubs")
    .select("name, logo_url")
    .eq("name", club)
    .maybeSingle();
  if (!clubRow) notFound();

  const { data, error } = await supabase
    .from("players_with_rating")
    .select("*")
    .eq("club", club)
    .order("name")
    .limit(1000);
  const jugadores = (data ?? []) as Player[];

  return (
    <>
      <Link href="/" className="btn-volver">
        ← Volver a todos los equipos
      </Link>
      <h2 className="titulo-seccion titulo-con-escudo">
        {clubRow.logo_url ? (
          <img src={clubRow.logo_url} alt="" className="escudo-titulo" width={40} height={40} />
        ) : (
          "🏟️"
        )}{" "}
        {club}
      </h2>

      {error ? (
        <div className="error mensaje-centrado">No se pudo cargar el equipo.</div>
      ) : jugadores.length === 0 ? (
        <div className="mensaje-centrado">No hay jugadores cargados de {club}.</div>
      ) : (
        <PlayerGrid players={jugadores} agruparPorPosicion />
      )}
    </>
  );
}
