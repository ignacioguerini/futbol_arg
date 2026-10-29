import os
import sys
import requests
from dotenv import load_dotenv
import time
import requests

# Permite importar desde la carpeta app/
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import SessionLocal, engine, Base
from app.models import Player, Position, Club
import app.models  # noqa: F401

load_dotenv()

API_KEY = os.getenv("FOOTBALL_API_KEY")
BASE_URL = "https://v3.football.api-sports.io"

HEADERS = {
    "x-apisports-key": API_KEY
}

# ID de la Liga Profesional Argentina en API-Football
LIGA_PROFESIONAL_ID = 128
TEMPORADA = 2024

# -------------------------------------------------------
# Mapeo de posiciones de la API → tu PositionEnum
# -------------------------------------------------------
MAPEO_POSICIONES = {
    # Arqueros
    "Goalkeeper": Position.ARQUERO,

    # Defensores
    "Centre-Back": Position.DEFENSOR_CENTRAL,
    "Center Back": Position.DEFENSOR_CENTRAL,
    "Defender": Position.DEFENSOR_CENTRAL,
    "Right Back": Position.LATERAL_DERECHO,
    "Left Back": Position.LATERAL_IZQUIERDO,

    # Mediocampistas
    "Defensive Midfield": Position.MEDIOCAMPISTA_DEFENSIVO,
    "Central Midfield": Position.MEDIOCAMPISTA_CENTRAL,
    "Attacking Midfield": Position.MEDIOCAMPISTA_OFENSIVO,
    "Midfielder": Position.MEDIOCAMPISTA_CENTRAL,
    "Right Midfield": Position.EXTREMO_DERECHO,   # lo más cercano que tenés
    "Left Midfield": Position.EXTREMO_IZQUIERDO,  # lo más cercano que tenés

    # Extremos
    "Right Winger": Position.EXTREMO_DERECHO,
    "Left Winger": Position.EXTREMO_IZQUIERDO,

    # Volantes
    "Right Midfield": Position.VOLANTE_IZQUIERDO,
    "Left Midfield": Position.VOLANTE_IZQUIERDO,

    # Delanteros
    "Centre-Forward": Position.DELANTERO_CENTRO,
    "Forward": Position.DELANTERO_CENTRO,
    "Striker": Position.DELANTERO_CENTRO,
    "Attacker": Position.DELANTERO_CENTRO,
}
# -------------------------------------------------------
# Mapeo de nombres de equipos de la API → tu ClubEnum
# -------------------------------------------------------
MAPEO_CLUBES = {
    "River Plate": Club.RIVER_PLATE,
    "Boca Juniors": Club.BOCA_JUNIORS,
    "Racing Club": Club.RACING_CLUB,
    "Independiente": Club.INDEPENDIENTE,
    "San Lorenzo": Club.SAN_LORENZO,
    "Huracán": Club.HURACAN,
    "Huracan": Club.HURACAN,
    "Vélez Sársfield": Club.VELEZ,
    "Velez Sarsfield": Club.VELEZ,
    "Estudiantes": Club.ESTUDIANTES,
    "Gimnasia y Esgrima La Plata": Club.GIMNASIA,
    "Gimnasia LP": Club.GIMNASIA,
    "Talleres": Club.TALLERES,
    "Belgrano": Club.BELGRANO,
    "Godoy Cruz": Club.GODOY_CRUZ,
    "Lanús": Club.LANUS,
    "Lanus": Club.LANUS,
    "Banfield": Club.BANFIELD,
    "Tigre": Club.TIGRE,
    "Defensa y Justicia": Club.DEFENSA,
    "Arsenal Sarandi": Club.ARSENAL,
    "Arsenal de Sarandí": Club.ARSENAL,
    "Platense": Club.PLATENSE,
    "Sarmiento": Club.SARMIENTO,
    "Newell's Old Boys": Club.NEWELLS,
    "Newells Old Boys": Club.NEWELLS,
    "Rosario Central": Club.ROSARIO_CENTRAL,
    "Atlético Tucumán": Club.ATLETICO_TUCUMAN,
    "Atletico Tucuman": Club.ATLETICO_TUCUMAN,
    "Central Córdoba": Club.CENTRAL_CORDOBA,
    "Central Cordoba": Club.CENTRAL_CORDOBA,
    "Instituto": Club.INSTITUTO,
    "Unión": Club.UNION,
    "Union Santa Fe": Club.UNION,
    "Colón": Club.COLON,
    "Colon": Club.COLON,
    "Barracas Central": Club.BARRACAS,
    "Deportivo Riestra": Club.RIESTRA,
    "Gimnasia L.P.": Club.GIMNASIA,
    "Belgrano Cordoba": Club.BELGRANO,
    "Defensa Y Justicia": Club.DEFENSA,
    "Estudiantes L.P.": Club.ESTUDIANTES,
    "Talleres Cordoba": Club.TALLERES,
    "Argentinos JRS": Club.ARGENTINOS_JUNIORS,  # verifica si existe en ClubEnum
    "Independ. Rivadavia": Club.INDEPENDIENTE_RIVADAVIA,
    "Sarmiento Junin": Club.SARMIENTO,
    "Instituto Cordoba": Club.INSTITUTO,
    "Central Cordoba de Santiago": Club.CENTRAL_CORDOBA,
}


def traducir_posicion(posicion_api: str) -> Position | None:
    """
    Convierte la posición que devuelve la API
    al valor correspondiente del PositionEnum.
    Devuelve None si no encuentra traducción.
    """
    return MAPEO_POSICIONES.get(posicion_api)


def traducir_club(nombre_club: str) -> Club | None:
    """
    Convierte el nombre del club que devuelve la API
    al valor correspondiente del ClubEnum.
    Devuelve None si no encuentra traducción.
    """
    return MAPEO_CLUBES.get(nombre_club)


def obtener_equipos_liga() -> list[dict]:
    """
    Llama a la API y obtiene todos los equipos
    de la Liga Profesional Argentina.
    """
    print("📡 Obteniendo equipos de la Liga Profesional...")

    respuesta = requests.get(
        f"{BASE_URL}/teams",
        headers=HEADERS,
        params={
            "league": LIGA_PROFESIONAL_ID,
            "season": TEMPORADA,
        }
    )

    if respuesta.status_code != 200:
        print(f"❌ Error al obtener equipos: {respuesta.status_code}")
        return []

    datos = respuesta.json()
    equipos = datos.get("response", [])
    print(f"✅ {len(equipos)} equipos encontrados.")
    return equipos

def obtener_jugadores_equipo(team_id: int, team_name: str) -> list[dict]:
    jugadores_total = []
    pagina = 1

    while True:
        try:
            respuesta = requests.get(
                f"{BASE_URL}/players",
                headers=HEADERS,
                params={
                    "team": team_id,
                    "season": TEMPORADA,
                    "league": LIGA_PROFESIONAL_ID,
                    "page": pagina,
                }
            )

            if respuesta.status_code == 429:
                print(f"  ⚠️  Rate limit alcanzado. Esperando 60 segundos...")
                time.sleep(60)
                continue  # reintenta la misma página

            if respuesta.status_code != 200:
                print(f"  ⚠️  Error HTTP {respuesta.status_code} para {team_name} (página {pagina})")
                break

            datos = respuesta.json()
            jugadores_pagina = datos.get("response", [])
            if not jugadores_pagina:
                break

            jugadores_total.extend(jugadores_pagina)
            pagina += 1

            
            time.sleep(3)

            if pagina > 10:
                break

        except Exception as e:
            print(f"  ⚠️  Excepción: {e}")
            break

    return jugadores_total

def jugador_existe(db, nombre: str, club: Club) -> bool:
    """
    Verifica si ya existe un jugador con ese nombre y club
    para evitar duplicados.
    """
    return db.query(Player).filter(
        Player.name == nombre,
        Player.club == club
    ).first() is not None


def seed_players():
    """
    Función principal: obtiene jugadores de la API
    y los inserta en la base de datos.
    """
    if not API_KEY:
        print("❌ No se encontró FOOTBALL_API_KEY en el archivo .env")
        return

    # Crear tablas si no existen
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    total_insertados = 0
    total_saltados = 0
    total_sin_mapeo = 0

    try:
        equipos = obtener_equipos_liga()

        if not equipos:
            print("❌ No se encontraron equipos. Verificá tu API key.")
            return

        for equipo in equipos:
            team_id = equipo["team"]["id"]
            team_name = equipo["team"]["name"]

            club_enum = traducir_club(team_name)

            if not club_enum:
                print(f"  ⚠️  Club sin mapeo: '{team_name}' — saltando equipo.")
                total_sin_mapeo += 1
                continue

            print(f"\n🏟️  Procesando: {team_name}")
            jugadores = obtener_jugadores_equipo(team_id, team_name)

            for item in jugadores:
                jugador_data = item.get("player", {})
                estadisticas = item.get("statistics", [{}])[0]

                nombre = jugador_data.get("name", "").strip()
                edad = jugador_data.get("age")
                nacionalidad = jugador_data.get("nationality", "Desconocida")
                posicion_api = estadisticas.get("games", {}).get("position", "")

                if not nombre:
                    continue

                posicion_enum = traducir_posicion(posicion_api)

                if not posicion_enum:
                    print(f"    ⚠️  Posición sin mapeo: '{posicion_api}' para {nombre}")
                    total_sin_mapeo += 1
                    continue

                if jugador_existe(db, nombre, club_enum):
                    total_saltados += 1
                    continue

                nuevo_jugador = Player(
                    name=nombre,
                    nationality=nacionalidad,
                    age=edad if edad else 0,
                    position=posicion_enum,
                    club=club_enum,
                    bio="",
                )

                db.add(nuevo_jugador)
                total_insertados += 1
                print(f"    ✅ {nombre} — {posicion_api} → {posicion_enum.value}")

            # Guardamos después de cada equipo para no perder datos si algo falla
            db.commit()

            time.sleep(5)

    except Exception as e:
        db.rollback()
        print(f"\n❌ Error inesperado: {e}")

    finally:
        db.close()

    print(f"""
==================================
✅ Seed completado
  Insertados:       {total_insertados}
  Saltados (dupl.): {total_saltados}
  Sin mapeo:        {total_sin_mapeo}
==================================
    """)


if __name__ == "__main__":
    seed_players()