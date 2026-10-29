import Link from "next/link";
import { notFound } from "next/navigation";
import Avatar from "@/components/Avatar";
import AvatarForm from "@/components/AvatarForm";
import { createClient } from "@/lib/supabase/server";
import type { Reputation } from "@/lib/types";

type ReseniaDelPerfil = {
  id: number;
  rating: number;
  description: string | null;
  created_at: string;
  player_id: number;
  // reviews.player_id tiene ON DELETE CASCADE: si el jugador se borra, la reseña
  // se borra con él, así que players nunca debería venir null.
  players: { name: string; club: string } | null;
};

// Para el rango hace falta un mínimo de votos: con 1 o 2 cualquiera queda en 0 % o 100 %.
// Coincide con el "+5" que ya suaviza la fórmula de reputación en el SQL.
const VOTOS_MINIMOS_PARA_RANGO = 5;

function formatearFecha(iso: string) {
  return new Date(iso).toLocaleDateString("es-AR", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    timeZone: "America/Argentina/Buenos_Aires",
  });
}

export default async function PerfilPage({
  params,
}: {
  params: Promise<{ username: string }>;
}) {
  const { username: usernameParam } = await params;
  let usernameBuscado: string;
  try {
    usernameBuscado = decodeURIComponent(usernameParam).trim();
  } catch {
    notFound();
  }
  if (!usernameBuscado) notFound();

  const supabase = await createClient();

  // ilike sin comodines = comparación exacta sin distinguir mayúsculas/minúsculas.
  const patron = usernameBuscado.replace(/[\\%_]/g, "\\$&");
  const { data: perfil } = await supabase
    .from("profiles")
    .select("id, username, avatar_url, created_at")
    .ilike("username", patron)
    .maybeSingle();

  if (!perfil) notFound();

  const [{ data: resenasData }, { data: repData }, { data: userData }] = await Promise.all([
    supabase
      .from("reviews")
      .select("id, rating, description, created_at, player_id, players(name, club)")
      .eq("user_id", perfil.id)
      .order("created_at", { ascending: false }),
    supabase.from("reviewer_reputation").select("*").eq("user_id", perfil.id).maybeSingle(),
    supabase.auth.getUser(),
  ]);
  const esMiPerfil = userData.user?.id === perfil.id;

  const resenas = (resenasData ?? []) as unknown as ReseniaDelPerfil[];
  const rep = repData as Reputation | null;
  const up = rep?.up ?? 0;
  const down = rep?.down ?? 0;
  const totalVotos = up + down;
  const confiabilidad = totalVotos > 0 ? (up / totalVotos) * 100 : null;
  const peso = rep?.weight ?? 1;

  const rango =
    confiabilidad !== null && totalVotos >= VOTOS_MINIMOS_PARA_RANGO
      ? confiabilidad >= 90
        ? { texto: "🏆 Usuario confiable", clase: "rango-alto" }
        : confiabilidad <= 25
          ? { texto: "⚠️ Poco confiable", clase: "rango-bajo" }
          : null
      : null;

  return (
    <section className="panel" style={{ maxWidth: 640, marginTop: 30 }}>
      <div className="perfil-cabecera">
        <Avatar username={perfil.username} url={perfil.avatar_url} size={96} />
        <div>
          <h2>{perfil.username}</h2>
          <p>
            En la comunidad desde{" "}
            {new Date(perfil.created_at).toLocaleDateString("es-AR", {
              month: "long",
              year: "numeric",
              timeZone: "America/Argentina/Buenos_Aires",
            })}
          </p>
          {esMiPerfil && <AvatarForm tieneFoto={!!perfil.avatar_url} />}
        </div>
      </div>

      <div className="perfil-stats">
        <div className="perfil-stat">
          <span className="perfil-stat-valor">{resenas.length}</span>
          <span className="perfil-stat-label">reseña{resenas.length !== 1 ? "s" : ""}</span>
        </div>
        <div className="perfil-stat">
          <span className="perfil-stat-valor">👍 {up}</span>
          <span className="perfil-stat-label">a favor</span>
        </div>
        <div className="perfil-stat">
          <span className="perfil-stat-valor">👎 {down}</span>
          <span className="perfil-stat-label">en contra</span>
        </div>
        <div className="perfil-stat">
          <span className="perfil-stat-valor">
            {confiabilidad === null ? "—" : `${confiabilidad.toFixed(0)}%`}
          </span>
          <span className="perfil-stat-label">confiabilidad</span>
        </div>
      </div>

      {rango && <div className={`rango ${rango.clase}`}>{rango.texto}</div>}

      <p className="perfil-peso">
        {totalVotos > 0 ? (
          <>
            Sus reseñas valen <strong>×{Number(peso).toFixed(2)}</strong> en el promedio de cada
            jugador.
          </>
        ) : (
          "Todavía no recibió votos: sus reseñas valen lo mismo que las de cualquier usuario nuevo (×1.00)."
        )}
      </p>

      <hr />

      <h3>💬 Sus reseñas</h3>
      {resenas.length === 0 ? (
        <p className="sin-resenas">Todavía no dejó ninguna reseña.</p>
      ) : (
        resenas.map((r) => (
          <div key={r.id} className="resena-item">
            <div className="resena-rating">⭐ {Number(r.rating).toFixed(1)}</div>
            <div className="resena-autor">
              🏟️{" "}
              {r.players ? (
                <Link href={`/jugador/${r.player_id}`}>
                  {r.players.name} · {r.players.club}
                </Link>
              ) : (
                "Jugador eliminado"
              )}
            </div>
            {r.description && <div className="resena-comentario">“{r.description}”</div>}
            <div className="resena-fecha">{formatearFecha(r.created_at)}</div>
          </div>
        ))
      )}
    </section>
  );
}
