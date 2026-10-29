"""
Carga jugadores de la Liga Profesional (API-Football) en Supabase.

Reemplaza a scripts/seed_players.py, que escribía en SQLite.

Variables necesarias en el archivo .env de la raíz (está en .gitignore):
    FOOTBALL_API_KEY=...
    SUPABASE_URL=https://TU-PROYECTO.supabase.co
    SUPABASE_SERVICE_ROLE_KEY=...   # Project Settings > API. SECRETA: solo para scripts, nunca en la web.

Uso (desde la raíz del repo, con el venv activado):
    python supabase/seed_players_api.py
"""
import os
import time

import requests
from dotenv import load_dotenv

load_dotenv()
load_dotenv("web/.env.local")  # de ahí sale la URL de Supabase si no está en .env

FOOTBALL_API_KEY = os.getenv("FOOTBALL_API_KEY")
SUPABASE_URL = (os.getenv("SUPABASE_URL") or os.getenv("NEXT_PUBLIC_SUPABASE_URL") or "").rstrip("/")
SUPABASE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")

FOOTBALL_URL = "https://v3.football.api-sports.io"
LIGA_PROFESIONAL_ID = 128
TEMPORADA = 2024
# El plan Free de API-Football solo permite las páginas 1 a 3 de /players (20 jugadores por página).
# Con un plan pago se puede subir este número.
MAX_PAGINAS = 3

# Posición de la API -> valor del enum player_position de Supabase
MAPEO_POSICIONES = {
    "Goalkeeper": "Arquero",
    "Centre-Back": "Defensor Central",
    "Center Back": "Defensor Central",
    "Defender": "Defensor Central",
    "Right Back": "Lateral Derecho",
    "Left Back": "Lateral Izquierdo",
    "Defensive Midfield": "Mediocampista Defensivo",
    "Central Midfield": "Mediocampista Central",
    "Attacking Midfield": "Mediocampista Ofensivo",
    "Midfielder": "Mediocampista Central",
    # En seed_players.py estas dos claves estaban repetidas y la última ganaba:
    "Right Midfield": "Volante Izquierdo",
    "Left Midfield": "Volante Izquierdo",
    "Right Winger": "Extremo Derecho",
    "Left Winger": "Extremo Izquierdo",
    "Centre-Forward": "Delantero Centro",
    "Forward": "Delantero Centro",
    "Striker": "Delantero Centro",
    "Attacker": "Delantero Centro",
}

# Nombre de club de la API -> nombre en la tabla clubs
MAPEO_CLUBES = {
    "River Plate": "River Plate",
    "Boca Juniors": "Boca Juniors",
    "Racing Club": "Racing Club",
    "Independiente": "Independiente",
    "San Lorenzo": "San Lorenzo",
    "Huracán": "Huracán",
    "Huracan": "Huracán",
    "Vélez Sársfield": "Vélez Sársfield",
    "Velez Sarsfield": "Vélez Sársfield",
    "Estudiantes": "Estudiantes",
    "Gimnasia y Esgrima La Plata": "Gimnasia y Esgrima La Plata",
    "Gimnasia LP": "Gimnasia y Esgrima La Plata",
    "Gimnasia L.P.": "Gimnasia y Esgrima La Plata",
    "Talleres": "Talleres",
    "Talleres Cordoba": "Talleres",
    "Belgrano": "Belgrano",
    "Belgrano Cordoba": "Belgrano",
    "Godoy Cruz": "Godoy Cruz",
    "Lanús": "Lanús",
    "Lanus": "Lanús",
    "Banfield": "Banfield",
    "Tigre": "Tigre",
    "Defensa y Justicia": "Defensa y Justicia",
    "Defensa Y Justicia": "Defensa y Justicia",
    "Arsenal Sarandi": "Arsenal de Sarandí",
    "Arsenal de Sarandí": "Arsenal de Sarandí",
    "Platense": "Platense",
    "Sarmiento": "Sarmiento",
    "Sarmiento Junin": "Sarmiento",
    "Newell's Old Boys": "Newell's Old Boys",
    "Newells Old Boys": "Newell's Old Boys",
    "Rosario Central": "Rosario Central",
    "Atlético Tucumán": "Atlético Tucumán",
    "Atletico Tucuman": "Atlético Tucumán",
    "Central Córdoba": "Central Córdoba",
    "Central Cordoba": "Central Córdoba",
    "Central Cordoba de Santiago": "Central Córdoba",
    "Instituto": "Instituto",
    "Instituto Cordoba": "Instituto",
    "Unión": "Unión",
    "Union Santa Fe": "Unión",
    "Colón": "Colón",
    "Colon": "Colón",
    "Barracas Central": "Barracas Central",
    "Deportivo Riestra": "Deportivo Riestra",
    "Estudiantes L.P.": "Estudiantes",
    "Argentinos JRS": "Argentinos Juniors",
    "Independ. Rivadavia": "Independiente Rivadavia",
}


def obtener_equipos_liga() -> list[dict]:
    print("📡 Obteniendo equipos de la Liga Profesional...")
    r = requests.get(
        f"{FOOTBALL_URL}/teams",
        headers={"x-apisports-key": FOOTBALL_API_KEY},
        params={"league": LIGA_PROFESIONAL_ID, "season": TEMPORADA},
        timeout=30,
    )
    if r.status_code != 200:
        print(f"❌ Error al obtener equipos: {r.status_code}")
        return []
    equipos = r.json().get("response", [])
    print(f"✅ {len(equipos)} equipos encontrados.")
    return equipos


class CuotaAgotada(Exception):
    """Se acabaron los requests del día en API-Football."""


def obtener_jugadores_equipo(team_id: int, team_name: str) -> list[dict] | None:
    """
    Devuelve todos los jugadores del equipo, o None si no se pudo completar
    (así nunca se guarda un equipo a medias).
    """
    jugadores, pagina, total_paginas = [], 1, 1
    while pagina <= total_paginas:
        try:
            r = requests.get(
                f"{FOOTBALL_URL}/players",
                headers={"x-apisports-key": FOOTBALL_API_KEY},
                params={
                    "team": team_id,
                    "season": TEMPORADA,
                    "league": LIGA_PROFESIONAL_ID,
                    "page": pagina,
                },
                timeout=30,
            )
        except requests.RequestException as e:
            print(f"  ⚠️  Excepción: {e}")
            return None

        if r.status_code == 429:
            print("  ⚠️  Rate limit por minuto. Esperando 60 segundos...")
            time.sleep(60)
            continue  # reintenta la misma página
        if r.status_code != 200:
            print(f"  ⚠️  Error HTTP {r.status_code} para {team_name} (página {pagina})")
            return None

        cuerpo = r.json()
        errores = cuerpo.get("errors")
        if errores:  # la API devuelve [] si no hay errores y un dict si los hay
            texto = str(errores)
            if "rateLimit" in texto:
                print("  ⚠️  Rate limit por minuto. Esperando 60 segundos...")
                time.sleep(60)
                continue
            if "requests" in texto:
                raise CuotaAgotada(texto)
            if "Page parameter" in texto and jugadores:
                break  # tope de páginas del plan: nos quedamos con lo que ya bajamos
            print(f"  ⚠️  Error de la API para {team_name}: {texto}")
            return None

        jugadores.extend(cuerpo.get("response", []))
        total_paginas = min(cuerpo.get("paging", {}).get("total", 1), MAX_PAGINAS)
        print(f"    página {pagina}/{total_paginas}")
        pagina += 1
        time.sleep(7)  # el plan Free permite 10 requests por minuto
    return jugadores


def _headers_supabase(**extra) -> dict:
    return {"apikey": SUPABASE_KEY, "Authorization": f"Bearer {SUPABASE_KEY}", **extra}


def clubes_con_jugadores() -> set[str]:
    """Clubes que ya tienen jugadores cargados: se saltean para no gastar cuota."""
    r = requests.get(
        f"{SUPABASE_URL}/rest/v1/club_player_counts",
        params={"select": "name,players", "players": "gt.0"},
        headers=_headers_supabase(),
        timeout=30,
    )
    r.raise_for_status()
    return {fila["name"] for fila in r.json()}


def guardar_jugadores(filas: list[dict]) -> None:
    """Inserta en Supabase ignorando los que ya existen (mismo nombre + club)."""
    if not filas:
        return
    r = requests.post(
        f"{SUPABASE_URL}/rest/v1/players",
        params={"on_conflict": "name,club"},
        headers=_headers_supabase(
            **{"Content-Type": "application/json", "Prefer": "resolution=ignore-duplicates,return=minimal"}
        ),
        json=filas,
        timeout=30,
    )
    r.raise_for_status()


def seed_players() -> None:
    faltan = [
        n
        for n, v in [
            ("FOOTBALL_API_KEY", FOOTBALL_API_KEY),
            ("SUPABASE_URL", SUPABASE_URL),
            ("SUPABASE_SERVICE_ROLE_KEY", SUPABASE_KEY),
        ]
        if not v
    ]
    if faltan:
        print(f"❌ Faltan variables en el archivo .env: {', '.join(faltan)}")
        return

    total_enviados = 0
    total_sin_mapeo = 0
    pendientes: list[str] = []

    ya_cargados = clubes_con_jugadores()
    if ya_cargados:
        print(f"ℹ️  Ya tienen jugadores (se saltean): {', '.join(sorted(ya_cargados))}")

    equipos = obtener_equipos_liga()
    if not equipos:
        print("❌ No se encontraron equipos. Verificá tu API key.")
        return

    for equipo in equipos:
        team_id = equipo["team"]["id"]
        team_name = equipo["team"]["name"]

        club = MAPEO_CLUBES.get(team_name)
        if not club:
            print(f"  ⚠️  Club sin mapeo: '{team_name}' — saltando equipo.")
            total_sin_mapeo += 1
            continue
        if club in ya_cargados:
            continue

        print(f"\n🏟️  Procesando: {team_name}")
        try:
            items = obtener_jugadores_equipo(team_id, team_name)
        except CuotaAgotada:
            print("\n⛔ Se agotó la cuota diaria de API-Football. Volvé a correr el script mañana:")
            print("   retoma desde los equipos que faltan.")
            pendientes.append(club)
            break
        if items is None:
            pendientes.append(club)
            continue

        filas: dict[str, dict] = {}  # por nombre, para no repetir dentro del mismo club
        for item in items:
            datos = item.get("player", {})
            estadisticas = (item.get("statistics") or [{}])[0]

            nombre = (datos.get("name") or "").strip()
            if not nombre:
                continue

            posicion_api = estadisticas.get("games", {}).get("position", "")
            posicion = MAPEO_POSICIONES.get(posicion_api)
            if not posicion:
                print(f"    ⚠️  Posición sin mapeo: '{posicion_api}' para {nombre}")
                total_sin_mapeo += 1
                continue

            filas[nombre] = {
                "name": nombre,
                "nationality": datos.get("nationality") or "Desconocida",
                "age": datos.get("age") or 0,
                "position": posicion,
                "club": club,
                "bio": "",
            }

        # Se guarda equipo por equipo para no perder progreso si algo falla.
        guardar_jugadores(list(filas.values()))
        total_enviados += len(filas)
        print(f"    ✅ {len(filas)} jugadores enviados")

    print(
        f"""
==================================
Seed terminado
  Enviados a Supabase: {total_enviados}  (los repetidos se ignoran)
  Sin mapeo:           {total_sin_mapeo}
  Equipos pendientes:  {', '.join(pendientes) if pendientes else 'ninguno'}
==================================
"""
    )


if __name__ == "__main__":
    seed_players()
