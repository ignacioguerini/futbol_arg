from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Review, Player
from app.schemas import ReviewCreate, ReviewResponse

router = APIRouter(
    prefix="/reviews",
    tags=["Reviews"],
)


@router.post("/", response_model=ReviewResponse, status_code=201)
def crear_review(review: ReviewCreate, db: Session = Depends(get_db)):
    """Crea una review para un jugador."""

    # Verificamos que el jugador exista
    jugador = db.query(Player).filter(Player.id == review.player_id).first()
    if not jugador:
        raise HTTPException(
            status_code=404,
            detail=f"No existe un jugador con id {review.player_id}."
        )

    nueva_review = Review(
        player_id=review.player_id,
        rating=review.rating,
        description=review.description,
    )

    db.add(nueva_review)
    db.commit()
    db.refresh(nueva_review)
    return nueva_review


@router.get("/players/{player_id}/reviews", response_model=list[ReviewResponse])
def obtener_reviews_de_jugador(player_id: int, db: Session = Depends(get_db)):
    """Obtiene todas las reviews de un jugador específico."""

    jugador = db.query(Player).filter(Player.id == player_id).first()
    if not jugador:
        raise HTTPException(
            status_code=404,
            detail=f"No existe un jugador con id {player_id}."
        )

    reviews = db.query(Review).filter(Review.player_id == player_id).all()

    if not reviews:
        raise HTTPException(
            status_code=404,
            detail=f"El jugador {jugador.name} todavía no tiene reviews."
        )

    return reviews