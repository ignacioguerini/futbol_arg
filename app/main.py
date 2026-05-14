from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import engine, Base
import app.models  # noqa: F401
from app.routers import players, reviews  # ← agregás reviews acá

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="⚽ IMDb de Jugadores — Liga Profesional Argentina",
    description="Plataforma para explorar y reseñar jugadores de la Liga Profesional Argentina.",
    version="0.3.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(players.router)
app.include_router(reviews.router)  # ← y lo registrás acá

@app.get("/", tags=["Health"])
def root():
    return {"status": "ok", "message": "Bienvenido a la API de jugadores argentinos 🇦🇷"}