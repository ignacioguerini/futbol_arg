import Link from "next/link";
import PlayerGrid from "@/components/PlayerGrid";
import SearchBar from "@/components/SearchBar";
import { createClient } from "@/lib/supabase/server";
import type { Player } from "@/lib/types";

export default async function BuscarPage({
  searchParams,
}: {
  searchParams: Promise<{ q?: string | string[] }>;
}) {
  const { q } = await searchParams;
  const nombre = (Array.isArray(q) ? q[0] : q)?.trim() ?? "";

  let jugadores: Player[] = [];
  let mensaje: string | null = null;
  let esError = false;

  if (nombre.length < 2) {
    mensaje = "Escribí al menos 2 letras para buscar.";
    esError = true;
  } else {
    // Escapamos los comodines de LIKE para que "_" o "%" se busquen literalmente.
    const patron = nombre.replace(/[\\%_]/g, "\\$&");
    const supabase = await createClient();
    const { data, error } = await supabase
      .from("players_with_rating")
      .select("*")
      .ilike("name", `%${patron}%`)
      .order("name")
      .limit(1000);

    if (error) {
      mensaje = "No se pudo realizar la búsqueda.";
      esError = true;
    } else if (!data || data.length === 0) {
      mensaje = "No se encontraron jugadores con ese nombre.";
      esError = true;
    } else {
      jugadores = data as Player[];
    }
  }

  return (
    <>
      <SearchBar defaultValue={nombre} />
      <Link href="/" className="btn-volver">
        ← Volver a todos los equipos
      </Link>
      {mensaje && <div className={`mensaje-centrado ${esError ? "error" : ""}`}>{mensaje}</div>}
      {jugadores.length > 0 && <PlayerGrid players={jugadores} />}
    </>
  );
}
