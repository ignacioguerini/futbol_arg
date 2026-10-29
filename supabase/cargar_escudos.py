"""
Descarga los escudos de los 31 clubes desde API-Football, los guarda en
web/public/escudos/ y actualiza clubs.logo_url en Supabase.

28 clubes salen de un solo pedido (/teams de la Liga Profesional 2024).
Los otros 3 (Arsenal de Sarandí, Colón, San Martín de Tucumán) no juegan esa
temporada, así que se buscan por nombre en otro pedido cada uno. En total son
4 pedidos a la API, muy por debajo del límite diario del plan Free.

Variables necesarias en el .env de la raíz (ver supabase/seed_players_api.py):
    FOOTBALL_API_KEY=...
    SUPABASE_URL=...  (o se toma de web/.env.local)
    SUPABASE_SERVICE_ROLE_KEY=...

Uso (desde la raíz del repo, con el venv activado):
    python supabase/cargar_escudos.py

Requiere haber ejecutado antes supabase/03_escudos_clubes.sql en Supabase.
"""
import os
import re
import unicodedata
from pathlib import Path

import requests
from dotenv import load_dotenv

# Reutiliza el mapeo "nombre de equipo en la API -> nombre de club en Supabase"
# para no mantenerlo duplicado. seed_players_api.py no ejecuta nada raro al
# importarlo: su seed_players() solo corre si se lo llama a él directamente.
from seed_players_api import MAPEO_CLUBES

load_dotenv()
load_dotenv("web/.env.local")

FOOTBALL_API_KEY = os.getenv("FOOTBALL_API_KEY")
SUPABASE_URL = (os.getenv("SUPABASE_URL") or os.getenv("NEXT_PUBLIC_SUPABASE_URL") or "").rstrip("/")
SUPABASE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")

FOOTBALL_URL = "https://v3.football.api-sports.io"
LIGA_PROFESIONAL_ID = 128
TEMPORADA = 2024

# No juegan la Liga Profesional 2024, así que no aparecen en /teams?league=...
# Se buscan por nombre en el buscador general de la API.
CLUBES_SIN_LIGA_2024 = [
    ("Colon Santa Fe", "Colón"),
    ("Arsenal Sarandi", "Arsenal de Sarandí"),
    ("San Martin Tucuman", "San Martín de Tucumán"),
]

CARPETA_ESCUDOS = Path(__file__).resolve().parent.parent / "web" / "public" / "escudos"


def slug(nombre: str) -> str:
    """'Vélez Sársfield' -> 'velez-sarsfield' (para el nombre del archivo)."""
    sin_acentos = "".join(
        c for c in unicodedata.normalize("NFKD", nombre) if not unicodedata.combining(c)
    )
    return re.sub(r"[^a-z0-9]+", "-", sin_acentos.lower()).strip("-")


def logos_liga_2024() -> dict[str, str]:
    r = requests.get(
        f"{FOOTBALL_URL}/teams",
        headers={"x-apisports-key": FOOTBALL_API_KEY},
        params={"league": LIGA_PROFESIONAL_ID, "season": TEMPORADA},
        timeout=30,
    )
    r.raise_for_status()
    logos = {}
    for item in r.json().get("response", []):
        team = item["team"]
        club = MAPEO_CLUBES.get(team["name"])
        if club:
            logos[club] = team["logo"]
        else:
            print(f"  ⚠️  Club sin mapeo: '{team['name']}'")
    return logos


def logo_por_busqueda(termino: str) -> str | None:
    r = requests.get(
        f"{FOOTBALL_URL}/teams",
        headers={"x-apisports-key": FOOTBALL_API_KEY},
        params={"search": termino},
        timeout=30,
    )
    r.raise_for_status()
    resultados = r.json().get("response", [])
    return resultados[0]["team"]["logo"] if resultados else None


def descargar(url: str, destino: Path) -> None:
    r = requests.get(url, timeout=30)
    r.raise_for_status()
    destino.write_bytes(r.content)


def actualizar_logo_url(club: str, ruta_publica: str) -> None:
    r = requests.patch(
        f"{SUPABASE_URL}/rest/v1/clubs",
        params={"name": f"eq.{club}"},
        headers={
            "apikey": SUPABASE_KEY,
            "Authorization": f"Bearer {SUPABASE_KEY}",
            "Content-Type": "application/json",
            "Prefer": "return=minimal",
        },
        json={"logo_url": ruta_publica},
        timeout=30,
    )
    r.raise_for_status()


def cargar_escudos() -> None:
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

    CARPETA_ESCUDOS.mkdir(parents=True, exist_ok=True)

    print("📡 Obteniendo escudos de la Liga Profesional 2024...")
    logos = logos_liga_2024()
    print(f"✅ {len(logos)} escudos de 28 equipos.")

    for termino, club in CLUBES_SIN_LIGA_2024:
        print(f"📡 Buscando escudo de {club}...")
        logo = logo_por_busqueda(termino)
        if logo:
            logos[club] = logo
        else:
            print(f"  ⚠️  No se encontró '{termino}' en la API.")

    ok, fallidos = 0, []
    for club, url_logo in sorted(logos.items()):
        try:
            archivo = f"{slug(club)}.png"
            descargar(url_logo, CARPETA_ESCUDOS / archivo)
            actualizar_logo_url(club, f"/escudos/{archivo}")
            print(f"  ✅ {club}")
            ok += 1
        except requests.RequestException as e:
            print(f"  ⚠️  {club}: {e}")
            fallidos.append(club)

    todos_los_clubes = set(MAPEO_CLUBES.values()) | {c for _, c in CLUBES_SIN_LIGA_2024}
    sin_escudo = sorted(todos_los_clubes - set(logos))

    print(
        f"""
==================================
Escudos cargados
  Descargados y guardados: {ok}
  Fallaron al guardar:     {', '.join(fallidos) if fallidos else 'ninguno'}
  Sin escudo encontrado:   {', '.join(sin_escudo) if sin_escudo else 'ninguno'}
==================================
Las imágenes quedaron en web/public/escudos/
"""
    )


if __name__ == "__main__":
    cargar_escudos()
