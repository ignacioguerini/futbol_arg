import { votar } from "@/app/jugador/[id]/actions";

type Props = {
  reviewId: number;
  playerId: number;
  up: number;
  down: number;
  myVote: number | null; // 1, -1 o null si todavía no votaste
  isOwn: boolean; // es tu propia reseña: no se puede votar
};

function Boton({
  reviewId,
  playerId,
  value,
  count,
  activo,
  disabled,
}: {
  reviewId: number;
  playerId: number;
  value: 1 | -1;
  count: number;
  activo: boolean;
  disabled: boolean;
}) {
  const up = value === 1;
  return (
    <form action={votar}>
      <input type="hidden" name="review_id" value={reviewId} />
      <input type="hidden" name="player_id" value={playerId} />
      <input type="hidden" name="value" value={value} />
      <button
        type="submit"
        className={`voto ${activo ? (up ? "activo-up" : "activo-down") : ""}`}
        disabled={disabled}
        aria-pressed={activo}
        title={
          disabled
            ? "No podés votar tu propia reseña"
            : up
              ? "Coincido con esta reseña"
              : "No coincido con esta reseña"
        }
      >
        {up ? "👍" : "👎"} {count}
      </button>
    </form>
  );
}

// Sin sesión los botones siguen activos: al tocarlos, la acción te lleva a iniciar sesión.
export default function VoteButtons({ reviewId, playerId, up, down, myVote, isOwn }: Props) {
  return (
    <div className="votos">
      <Boton
        reviewId={reviewId}
        playerId={playerId}
        value={1}
        count={up}
        activo={myVote === 1}
        disabled={isOwn}
      />
      <Boton
        reviewId={reviewId}
        playerId={playerId}
        value={-1}
        count={down}
        activo={myVote === -1}
        disabled={isOwn}
      />
    </div>
  );
}
