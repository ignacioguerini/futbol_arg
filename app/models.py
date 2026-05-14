from sqlalchemy import Column, Integer, String, Float, Text, ForeignKey, Enum as SAEnum
from sqlalchemy.orm import relationship
from enum import Enum
from app.database import Base
from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Float, Text, ForeignKey, Enum as SAEnum, DateTime

class Position(str, Enum):
    ARQUERO = "Arquero"
    LATERAL_DERECHO = "Lateral Derecho"
    LATERAL_IZQUIERDO = "Lateral Izquierdo"
    DEFENSOR_CENTRAL = "Defensor Central"
    VOLANTE_IZQUIERDO = "Volante Izquierdo"
    MEDIOCAMPISTA_CENTRAL = "Mediocampista Central"
    MEDIOCAMPISTA_DEFENSIVO = "Mediocampista Defensivo"
    MEDIOCAMPISTA_OFENSIVO = "Mediocampista Ofensivo"
    EXTREMO_DERECHO = "Extremo Derecho"
    EXTREMO_IZQUIERDO = "Extremo Izquierdo"
    DELANTERO_CENTRO = "Delantero Centro"


class Player(Base):
    """
    Jugador de la Liga Profesional Argentina.
    Incluye datos personales, club actual y posición.
    """
    __tablename__ = "players"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, index=True)
    nationality = Column(String(60), nullable=False)
    age = Column(Integer, nullable=False)
    position = Column(SAEnum(Position), nullable=False)
    club = Column(String(100), nullable=False)        # club actual en la Liga Profesional
    photo_url = Column(String(255), nullable=True)    # URL opcional a foto del jugador
    bio = Column(Text, nullable=True)                 # descripción breve del jugador

    reviews = relationship("Review", back_populates="player", cascade="all, delete-orphan")

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(120), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)

    # reviews lo agregamos cuando implementemos usuarios, por ahora lo sacamos

class Review(Base):
    __tablename__ = "reviews"

    id = Column(Integer, primary_key=True, index=True)
    player_id = Column(Integer, ForeignKey("players.id"), nullable=False)
    rating = Column(Float, nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    player = relationship("Player", back_populates="reviews")

class Club(str, Enum):
    RIVER_PLATE = "River Plate"
    BOCA_JUNIORS = "Boca Juniors"
    RACING_CLUB = "Racing Club"
    INDEPENDIENTE = "Independiente"
    SAN_LORENZO = "San Lorenzo"
    HURACAN = "Huracán"
    VELEZ = "Vélez Sársfield"
    ESTUDIANTES = "Estudiantes"
    GIMNASIA = "Gimnasia y Esgrima La Plata"
    TALLERES = "Talleres"
    BELGRANO = "Belgrano"
    GODOY_CRUZ = "Godoy Cruz"
    LANUS = "Lanús"
    BANFIELD = "Banfield"
    TIGRE = "Tigre"
    DEFENSA = "Defensa y Justicia"
    ARSENAL = "Arsenal de Sarandí"
    PLATENSE = "Platense"
    SARMIENTO = "Sarmiento"
    NEWELLS = "Newell's Old Boys"
    ROSARIO_CENTRAL = "Rosario Central"
    ATLETICO_TUCUMAN = "Atlético Tucumán"
    CENTRAL_CORDOBA = "Central Córdoba"
    INSTITUTO = "Instituto"
    SAN_MARTIN = "San Martín de Tucumán"
    UNION = "Unión"
    COLON = "Colón"
    BARRACAS = "Barracas Central"
    RIESTRA = "Deportivo Riestra"