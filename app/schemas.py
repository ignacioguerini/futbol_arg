from pydantic import BaseModel, Field, field_validator
from app.models import Position
from datetime import datetime
from pydantic import field_validator
import math


# --- Base compartida ---
class PlayerBase(BaseModel):
    name: str = Field(
        min_length=2,
        max_length=100,
        examples=["Lionel Messi"]
    )
    nationality: str = Field(
        min_length=2,
        max_length=60,
        examples=["Argentina"]
    )
    age: int = Field(
        ge=15,
        le=45,
        examples=[27]
    )
    position: Position = Field(examples=[Position.DELANTERO_CENTRO])
    club: str = Field(
        min_length=2,
        max_length=100,
        examples=["River Plate"]
    )
    photo_url: str | None = Field(
        default=None,
        examples=["https://ejemplo.com/foto.jpg"]
    )
    bio: str | None = Field(
        default=None,
        max_length=1000,
        examples=["Delantero veloz con gran olfato goleador."]
    )

    @field_validator("club")
    @classmethod
    def club_debe_ser_liga_argentina(cls, v: str) -> str:
        clubes_liga_argentina = {
            "River Plate", "Boca Juniors", "Racing Club", "Independiente",
            "San Lorenzo", "Huracán", "Vélez Sársfield", "Estudiantes",
            "Gimnasia y Esgrima La Plata", "Talleres", "Belgrano",
            "Godoy Cruz", "Lanús", "Banfield", "Tigre", "Defensa y Justicia",
            "Arsenal de Sarandí", "Platense", "Sarmiento", "Newell's Old Boys",
            "Rosario Central", "Atlético Tucumán", "Central Córdoba",
            "Instituto", "San Martín de Tucumán", "Riestra", "Unión",
            "Colón", "Barracas Central", "Deportivo Riestra"
        }
        if v not in clubes_liga_argentina:
            raise ValueError(
                f'"{v}" no pertenece a la Liga Profesional Argentina. '
                f"Clubes válidos: {', '.join(sorted(clubes_liga_argentina))}"
            )
        return v


# --- Schema para crear un jugador (entrada) ---
class PlayerCreate(PlayerBase):
    pass


# --- Schema para devolver un jugador (salida, incluye el ID) ---
class PlayerResponse(PlayerBase):
    id: int

    model_config = {"from_attributes": True}


class ReviewCreate(BaseModel):
    player_id: int
    rating: float = Field(
        ge=1.0,
        le=10.0,
        description="Rating del 1 al 10, con un solo decimal. Ej: 6.8, 7.5, 10.0"
    )
    description: str | None = Field(
        default=None,
        max_length=1000,
        description="Opinión sobre el jugador"
    )

    @field_validator("rating")
    @classmethod
    def validar_un_decimal(cls, v: float) -> float:
        # Multiplica por 10, si el resultado no es entero tiene más de 1 decimal
        if not math.isclose(v * 10, round(v * 10)):
            raise ValueError("El rating solo puede tener un decimal. Ej: 6.8, no 6.85")
        return round(v, 1)


class ReviewResponse(BaseModel):
    id: int
    player_id: int
    rating: float
    description: str | None
    created_at: datetime

    model_config = {"from_attributes": True}