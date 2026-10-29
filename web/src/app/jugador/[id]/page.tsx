import Link from "next/link";
import { notFound } from "next/navigation";
import Avatar from "@/components/Avatar";
import Bandera from "@/components/Bandera";
import ReviewForm from "@/components/ReviewForm";
import VoteButtons from "@/components/VoteButtons";
import { createClient } from "@/lib/supabase/server";
import type { Player, RatingStats, Reputation, Review, VoteCount } from "@/lib/types";

function formatearFecha(iso: string) {
  return new Date(iso).toLocaleString("es-AR", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    // El servidor corre en UTC: fijamos la zona para que la hora sea la de Argentina.
    timeZone: "America/Argentina/Buenos_Aires",
  });
}

export default async function JugadorPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const playerId = Number(id);
  if (!Number.isInteger(playerId) || playerId < 1) notFound();

  const supabase = await createClient();

  const [
    { data: jugador },
    { data: resenasData, error: resenasError },
    { data: userData },
    { data: statsData },
  ] = await Promise.all([
    supabase.from("players").select("*").eq("id", playerId).maybeSingle(),
    // "!reviews_user_id_fkey" elige el autor de la reseña: review_votes crea un 2.º camino
    // reviews -> profiles y sin esto PostgREST rechaza la consulta por ambigua.
    supabase
      .from("reviews")
      .select(
        "id, player_id, user_id, rating, description, created_at, profiles!reviews_user_id_fkey(username, avatar_url)"
      )
      .eq("player_id", playerId)
      .order("created_at", { ascending: false }),
    supabase.auth.getUser(),
    supabase.from("player_rating_stats").select("*").eq("player_id", playerId).maybeSingle(),
  ]);

  if (!jugador) notFound();

  const player = jugador as Player;
  const resenas = (resenasData ?? []) as unknown as Review[];
  const user = userData.user;
  const stats = statsData as RatingStats | null;

  // Votos, reputación de los autores y mi voto en cada reseña.
  const reviewIds = resenas.map((r) => r.id);
  const authorIds = [...new Set(resenas.map((r) => r.user_id))];
  const [{ data: conteos }, { data: reputaciones }, { data: misVotos }] = reviewIds.length
    ? await Promise.all([
        supabase.from("review_vote_counts").select("*").in("review_id", reviewIds),
        supabase.from("reviewer_reputation").select("*").in("user_id", authorIds),
        user
          ? supabase
              .from("review_votes")
              .select("review_id, value")
              .eq("user_id", user.id)
              .in("review_id", reviewIds)
          : Promise.resolve({ data: [] }),
      ])
    : [{ data: [] }, { data: [] }, { data: [] }];

  const votosPorResena = new Map<number, VoteCount>(
    ((conteos ?? []) as VoteCount[]).map((c) => [c.review_id, c])
  );
  const reputacionPorUsuario = new Map<string, Reputation>(
    ((reputaciones ?? []) as Reputation[]).map((rep) => [rep.user_id, rep])
  );
  const miVotoPorResena = new Map<number, number>(
    ((misVotos ?? []) as { review_id: number; value: number }[]).map((v) => [v.review_id, v.value])
  );

  // Si todavía no existen las vistas (falta correr la migración), se usa el promedio simple.
  const promedioSimple = resenas.length
    ? resenas.reduce((acc, r) => acc + Number(r.rating), 0) / resenas.length
    : null;
  const promedio = stats?.weighted_avg ?? promedioSimple;

  return (
    <>
      <Link href={`/equipo/${encodeURIComponent(player.club)}`} className="btn-volver">
        ← Volver a {player.club}
      </Link>

      <section className="panel">
        <h2>{player.name}</h2>
        <p>
          {player.position} · {player.club} · <Bandera pais={player.nationality} /> · {player.age} años
        </p>
        {player.bio && <p style={{ marginTop: 8 }}>{player.bio}</p>}

        <hr />

        <h3>⭐ Dejá tu reseña</h3>
        {user ? (
          <ReviewForm playerId={player.id} />
        ) : (
          <div className="sin-sesion">
            <p>
              Para dejar una reseña necesitás{" "}
              <Link href={`/login?next=/jugador/${player.id}`}>iniciar sesión</Link> o{" "}
              <Link href={`/registro?next=/jugador/${player.id}`}>crear una cuenta</Link>.
            </p>
          </div>
        )}

        <hr />

        <h3>💬 Reseñas de la comunidad</h3>
        {resenasError ? (
          <p className="error">No se pudieron cargar las reseñas. Probá de nuevo en un rato.</p>
        ) : promedio !== null ? (
          <>
            <p className="resumen-resenas">
              ⭐ Promedio: {promedio.toFixed(1)} ({resenas.length} reseña
              {resenas.length !== 1 ? "s" : ""})
              {stats && promedioSimple !== null && (
                <span className="promedio-simple">
                  Ponderado por la reputación de cada autor · promedio simple:{" "}
                  {stats.simple_avg.toFixed(1)}
                </span>
              )}
            </p>
            {resenas.map((r) => {
              const votos = votosPorResena.get(r.id);
              const rep = reputacionPorUsuario.get(r.user_id);
              return (
                <div key={r.id} className="resena-item">
                  <div className="resena-rating">⭐ {Number(r.rating).toFixed(1)}</div>
                  <div className="resena-autor">
                    {r.profiles?.username ? (
                      <Link
                        className="autor-link"
                        href={`/perfil/${encodeURIComponent(r.profiles.username)}`}
                      >
                        <Avatar username={r.profiles.username} url={r.profiles.avatar_url} size={22} />
                        {r.profiles.username}
                      </Link>
                    ) : (
                      "👤 Usuario desconocido"
                    )}
                    {rep && (
                      <span
                        className="reputacion"
                        title={`Sus reseñas recibieron ${rep.up} 👍 y ${rep.down} 👎. Su opinión pesa ×${Number(rep.weight).toFixed(2)} en el promedio.`}
                      >
                        Reputación ×{Number(rep.weight).toFixed(2)}
                      </span>
                    )}
                  </div>
                  {r.description && <div className="resena-comentario">“{r.description}”</div>}
                  <div className="resena-fecha">{formatearFecha(r.created_at)}</div>
                  <VoteButtons
                    reviewId={r.id}
                    playerId={player.id}
                    up={votos?.up ?? 0}
                    down={votos?.down ?? 0}
                    myVote={miVotoPorResena.get(r.id) ?? null}
                    isOwn={user?.id === r.user_id}
                  />
                </div>
              );
            })}
          </>
        ) : (
          <p className="sin-resenas">¡Sé el primero en dejar una reseña de {player.name}!</p>
        )}
      </section>
    </>
  );
}
