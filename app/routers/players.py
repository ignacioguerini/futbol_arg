from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Player
from app.schemas import PlayerCreate, PlayerResponse

router = APIRouter(
    prefix="/players",
    tags=["Jugadores"],
)


@router.post("/", response_model=PlayerResponse, status_code=201)
def crear_jugador(player: PlayerCreate, db: Session = Depends(get_db)):
    """Crea un nuevo jugador en la Liga Profesional Argentina."""
    jugador_existente = db.query(Player).filter(Player.name == player.name).first()
    if jugador_existente:
        raise HTTPException(
            status_code=400,
            detail=f'Ya existe un jugador con el nombre "{player.name}".'
        )

    nuevo_jugador = Player(**player.model_dump())
    db.add(nuevo_jugador)
    db.commit()
    db.refresh(nuevo_jugador)
    return nuevo_jugador


@router.get("/", response_model=list[PlayerResponse])
def listar_jugadores(
    skip: int = Query(default=0, ge=0, description="Jugadores a saltear"),
    limit: int = Query(default=10, ge=1, le=100, description="Máximo de jugadores a devolver"),
    db: Session = Depends(get_db),
):
    """Lista todos los jugadores con paginación."""
    jugadores = db.query(Player).offset(skip).limit(limit).all()
    return jugadores


@router.get("/buscar", response_model=list[PlayerResponse])
def buscar_jugadores(
    nombre: str = Query(min_length=2, description="Nombre o parte del nombre del jugador"),
    db: Session = Depends(get_db),
):
    """Busca jugadores por nombre (búsqueda parcial, no distingue mayúsculas)."""
    resultados = db.query(Player).filter(
        Player.name.ilike(f"%{nombre}%")
    ).all()

    if not resultados:
        raise HTTPException(
            status_code=404,
            detail=f'No se encontraron jugadores con el nombre "{nombre}".'
        )
    return resultados