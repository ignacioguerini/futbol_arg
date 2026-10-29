"""
Carga o actualiza el plantel ACTUAL de un club a partir de texto pegado desde
un sitio de estadísticas.

Es un script "asistido": pegar el texto y decidir cómo combinarlo lo hace
Claude por vos en la conversación, agregando un bloque nuevo a PLANTELES más
abajo. No hace falta correrlo a mano.

Soporta dos formatos de texto, que se pueden combinar (el típico caso: un
sitio da la edad pero no la nacionalidad, y hay que buscar la nacionalidad en
otro lado):

  texto_edad (obligatorio) — dueño de qué jugadores existen, con su posición
  y edad. Formato tipo Sofascore:
      12country flag
      Leandro Brey

      Arquero

      24	21/09/2002	1.91

  texto_nacionalidad (opcional) — nacionalidad de cada jugador, se cruza por
  nombre exacto con texto_edad. Formato tipo transfermarkt/similar:
      Leandro Brey
      Leandro Brey
      Argentina(Portero)
      12

  nacionalidades_extra (opcional) — overrides a mano para los nombres que no
  matchean exacto entre los dos textos (por ejemplo "Brey" vs "Leandro Brey").
  Un jugador sin nacionalidad de ninguna fuente queda como "Argentina".

Para cada club en PLANTELES:
  1. Actualiza (o inserta) cada jugador de la lista, matcheando por nombre.
  2. Borra los jugadores que tenía ese club en Supabase y que NO están en la
     lista nueva (por ejemplo, los que quedaron del pull viejo de 2024).
     Si alguno de esos jugadores tenía reseñas, se borran con él (el borrado
     de un jugador arrastra sus reseñas: reviews.player_id es ON DELETE CASCADE).

Variables necesarias en el .env de la raíz (las mismas que los otros scripts):
    SUPABASE_URL / NEXT_PUBLIC_SUPABASE_URL
    SUPABASE_SERVICE_ROLE_KEY

Uso:
    python supabase/actualizar_plantel.py
"""
import os
import re

import requests
from dotenv import load_dotenv

load_dotenv()
load_dotenv("web/.env.local")

SUPABASE_URL = (os.getenv("SUPABASE_URL") or os.getenv("NEXT_PUBLIC_SUPABASE_URL") or "").rstrip("/")
SUPABASE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")

# "Posición tal como aparece en el sitio de origen" -> valor del enum player_position.
# Si aparece una posición nueva que no está acá, el jugador se salta y se avisa
# (así quedan afuera cuerpos técnicos, p. ej. "Entrenador").
MAPEO_POSICION = {
    "Arquero": "Arquero",
    "Portero": "Arquero",
    "Defensa Central": "Defensor Central",
    "Defensa Lateral Izquierdo": "Lateral Izquierdo",
    "Defensa Lateral Derecho": "Lateral Derecho",
    "Centrocampista defensivo": "Mediocampista Defensivo",
    "Mediocampista Defensivo": "Mediocampista Defensivo",
    "Mediocampista Central": "Mediocampista Central",
    "Mediocampista Ofensivo": "Mediocampista Ofensivo",
    "Centro Delantero": "Delantero Centro",
    # El sitio no distingue "extremo" de "delantero por la banda": es lo más
    # parecido que tiene nuestro enum (mismo criterio que seed_players_api.py).
    "Delantero Derecho": "Extremo Derecho",
    "Delantero Izquierdo": "Extremo Izquierdo",
    # "Segundo delantero": un delantero de apoyo, un poco retrasado respecto
    # del 9. Es el que más se acerca de nuestro enum (más forward que volante).
    "Segundo Delantero": "Delantero Centro",
    "Volante Izquierdo": "Volante Izquierdo",
    # No hay "Volante Derecho" en nuestro enum (asimetría que ya traía el
    # modelo original). Mismo criterio que "Delantero Derecho": lo más
    # parecido que tenemos es Extremo Derecho.
    "Volante Derecho": "Extremo Derecho",
}

PATRON_EDAD = re.compile(
    r"(?:\d+)?country flag\n"
    r"(?P<nombre>[^\n]+)\n"
    r"\n"
    r"(?P<posicion>[^\n]+)\n"
    r"\n"
    # La altura puede faltar (algún jugador sin ese dato cargado en el sitio
    # de origen), a veces sin ni el tab final: todo ese tramo es opcional
    # para no perder a esos jugadores.
    r"(?P<edad>\d+)\t(?P<nacimiento>\d{2}/\d{2}/\d{4})(?:\t(?P<altura>[\d.,]*))?"
)

PATRON_NACIONALIDAD = re.compile(
    r"(?P<nombre>[^\n]+)\n(?P=nombre)\n(?P<nacionalidad>[^(\n]+)\((?P<posicion>[^)]+)\)"
)


def parsear_plantel_con_edad(texto_pegado: str) -> list[dict]:
    jugadores = []
    for m in PATRON_EDAD.finditer(texto_pegado):
        d = m.groupdict()
        posicion = MAPEO_POSICION.get(d["posicion"])
        if not posicion:
            print(f"  ⚠️  Posición sin mapeo: '{d['posicion']}' para {d['nombre']} — se saltea")
            continue
        jugadores.append({"name": d["nombre"].strip(), "position": posicion, "age": int(d["edad"])})
    return jugadores


def parsear_nacionalidades(texto_pegado: str) -> dict[str, str]:
    return {
        m.group("nombre").strip(): m.group("nacionalidad").strip()
        for m in PATRON_NACIONALIDAD.finditer(texto_pegado)
    }


def _headers(**extra) -> dict:
    return {"apikey": SUPABASE_KEY, "Authorization": f"Bearer {SUPABASE_KEY}", **extra}


def asegurar_club(club: str) -> None:
    """Crea el club en la tabla clubs si todavía no existe (sin esto, cargar
    jugadores de un club nuevo falla: players.club referencia a clubs.name)."""
    r = requests.get(
        f"{SUPABASE_URL}/rest/v1/clubs", params={"select": "name", "name": f"eq.{club}"}, headers=_headers(), timeout=30
    )
    r.raise_for_status()
    if r.json():
        return
    r = requests.post(
        f"{SUPABASE_URL}/rest/v1/clubs",
        headers=_headers(**{"Content-Type": "application/json", "Prefer": "return=minimal"}),
        json={"name": club},
        timeout=30,
    )
    r.raise_for_status()
    print(f"  ➕ Club nuevo creado: {club} (todavía sin escudo)")


def jugadores_actuales_del_club(club: str) -> dict[str, int]:
    r = requests.get(
        f"{SUPABASE_URL}/rest/v1/players",
        params={"select": "id,name", "club": f"eq.{club}"},
        headers=_headers(),
        timeout=30,
    )
    r.raise_for_status()
    return {fila["name"]: fila["id"] for fila in r.json()}


def upsert_jugadores(filas: list[dict]) -> None:
    if not filas:
        return
    r = requests.post(
        f"{SUPABASE_URL}/rest/v1/players",
        params={"on_conflict": "name,club"},
        headers=_headers(**{"Content-Type": "application/json", "Prefer": "resolution=merge-duplicates,return=minimal"}),
        json=filas,
        timeout=30,
    )
    r.raise_for_status()


def borrar_jugadores(ids: list[int]) -> None:
    if not ids:
        return
    r = requests.delete(
        f"{SUPABASE_URL}/rest/v1/players",
        params={"id": f"in.({','.join(str(i) for i in ids)})"},
        headers=_headers(),
        timeout=30,
    )
    r.raise_for_status()


def procesar_club(
    club: str,
    texto_edad: str,
    nacionalidades_extra: dict[str, str] | None = None,
    texto_nacionalidad: str | None = None,
) -> None:
    print(f"\n🏟️  {club}")
    asegurar_club(club)
    jugadores = parsear_plantel_con_edad(texto_edad)
    print(f"  {len(jugadores)} jugadores en el plantel nuevo.")

    nacionalidades: dict[str, str] = {}
    if texto_nacionalidad:
        nacionalidades.update(parsear_nacionalidades(texto_nacionalidad))
    if nacionalidades_extra:
        nacionalidades.update(nacionalidades_extra)  # los overrides a mano ganan

    for j in jugadores:
        j["club"] = club
        j["nationality"] = nacionalidades.get(j["name"], "Argentina")

    existentes = jugadores_actuales_del_club(club)
    nombres_nuevos = {j["name"] for j in jugadores}
    a_borrar = [id_ for nombre, id_ in existentes.items() if nombre not in nombres_nuevos]

    upsert_jugadores(jugadores)
    print(f"  ✅ {len(jugadores)} jugadores cargados/actualizados.")

    borrar_jugadores(a_borrar)
    if a_borrar:
        print(f"  🗑️  {len(a_borrar)} jugadores viejos borrados (ya no están en el plantel).")


# ─── Planteles a cargar ────────────────────────────────
# Cada vez que pegues un plantel nuevo en la conversación, se agrega un bloque
# acá y se vuelve a correr el script. Ya hecho: San Lorenzo, Boca Juniors.

SAN_LORENZO = r"""
Arq
1country flag
Mateo Clemente

Arquero

24	12/06/2002	1.84
20country flag
Facundo Altamirano

Arquero

30	21/03/1996	1.89
25country flag
José Devecchi

Arquero

31	09/07/1995	1.89
Def
2country flag
Danilo Arboleda

Defensa Central

31	16/05/1995	1.90
3country flag
Teo Pagano

Defensa Lateral Izquierdo

20	12/10/2005	1.78
6country flag
Mathías De Ritis

Defensa Lateral Izquierdo

23	31/01/2003	1.83
16country flag
Guzman Corujo

Defensa Central

30	02/08/1996	1.89
19country flag
Emiliano Amor

Defensa Central

31	16/05/1995	1.90
23country flag
Gastón Hernández

Defensa Central

28	19/01/1998	1.85
30country flag
Nahuel Arias

Defensa Lateral Derecho

21	02/01/2005	1.77
32country flag
Ezequiel Herrera

Defensa Lateral Derecho

23	22/01/2003	1.80
35country flag
Alejo Córdoba

Defensa Central

22	17/05/2004	1.87
36country flag
Daniel Herrera

Defensa Central

22	06/02/2004	1.81
42country flag
Franco Lorenzon

Defensa Central

25	19/03/2001	1.88
Med
5country flag
Ignacio Perruzzi

Centrocampista defensivo

21	22/03/2005	1.78
8country flag
Manuel Insaurralde

Mediocampista Central

27	31/01/1999	1.76
10country flag
Facundo Gulli

Mediocampista Ofensivo

20	25/09/2005	1.78
13country flag
Juan Cruz Rattalino

Mediocampista Central

22	23/06/2004	1.68
15country flag
Mauricio Cardillo

Mediocampista Central

23	11/03/2003	1.80
24country flag
Nicolas Tripichio

Centrocampista defensivo

30	05/01/1996	1.76
26country flag
Gonzalo Abrego

Mediocampista Central

26	07/01/2000	1.84
27country flag
Martín Río

Mediocampista Central

25	14/03/2001	1.75
62country flag
Gonzalo Alassia

Mediocampista Central

22	13/02/2004	1.84
Del
country flag
Facundo Farías

Mediocampista Ofensivo

24	28/08/2002	1.75
country flag
Branco Salinardi

Centro Delantero

19	26/04/2007	1.80
7country flag
Ezequiel Cerutti

Delantero Derecho

34	17/01/1992	1.69
9country flag
Alexis Cuello

Centro Delantero

26	18/02/2000	1.86
11country flag
Matías Reali

Delantero Derecho

28	14/11/1997	1.65
14country flag
Agustin Ladstatter

Delantero Derecho

21	05/06/2005	1.74
18country flag
Diego Herazo

Centro Delantero

30	14/04/1996	1.80
21country flag
Gustavo Del Prete

Centro Delantero

30	12/06/1996	1.75
22country flag
Juan Pablo Álvarez

Delantero Derecho

30	10/02/1996	1.78
28country flag
Nahuel Barrios

Delantero Izquierdo

28	07/05/1998	1.56
29country flag
Rodrigo Auzmendi

Centro Delantero

25	02/01/2001	1.91
"""

BOCA_EDAD = r"""
DTcountry flag
Rodolfo Arruabarrena

Entrenador

51	20/07/1975	1.75
country flag
Agustín Marchesín

Arquero

38	16/03/1988	1.88
1country flag
Álvaro Montero

Arquero

31	29/03/1995	2.01
12country flag
Leandro Brey

Arquero

24	21/09/2002	1.91
30country flag
Javier García

Arquero

39	29/01/1987	1.80
2country flag
Lautaro Di Lollo

Defensa Central

22	10/03/2004	1.87
3country flag
Lautaro Blanco

Defensa Lateral Izquierdo

27	19/02/1999	1.76
4country flag
Nicolás Figal

Defensa Central

32	03/04/1994	1.80
17country flag
Leandro Lozano

Defensa Lateral Derecho

27	19/12/1998	1.70
24country flag
Dylan Gorosito

Defensa Lateral Derecho

20	03/02/2006	1.73
26country flag
Marco Pellegrino

Defensa Central

24	18/07/2002	1.84
27country flag
Malcom Braida

Defensa Lateral Izquierdo

29	17/05/1997	1.75
32country flag
Ayrton Costa

Defensa Central

27	12/07/1999	1.79
42country flag
Facundo Herrera

Defensa Central

20	11/07/2006	1.80
country flag
Juan Ramirez

Mediocampista Central

33	25/05/1993	1.74
5country flag
Leandro Paredes

Centrocampista defensivo

32	29/06/1994	1.82
6country flag
Rodrigo Battaglia

Centrocampista defensivo

35	12/07/1991	1.87
7country flag
Carlos Palacios

Mediocampista Ofensivo

26	20/07/2000	1.80
10country flag
Tomás Aranda

Mediocampista Ofensivo

19	09/05/2007	1.72
15country flag
Williams Alarcón

Mediocampista Central

25	29/11/2000	1.82
18country flag
Milton Delgado

Centrocampista defensivo

21	16/06/2005	1.66
23country flag
Camilo Rey Domenech

Centrocampista defensivo

20	10/03/2006	1.78
25country flag
Santiago Ascacibar

Centrocampista defensivo

29	25/02/1997	1.69
30country flag
Tomás Belmonte

Centrocampista defensivo

28	27/05/1998	1.81
9country flag
Milton Giménez

Centro Delantero

30	12/08/1996	1.84
11country flag
Angel Romero

Delantero Derecho

34	04/07/1992	1.76
13country flag
Enner Valencia

Centro Delantero

36	04/11/1989	1.77
16country flag
Miguel Merentiel

Centro Delantero

30	24/02/1996	1.76
19country flag
Leonel Flores

Delantero Derecho

19	06/02/2007	1.77
20country flag
Alan Velasco

Delantero Izquierdo

24	27/07/2002	1.67
22country flag
Sebastián Villa

Delantero Izquierdo

30	19/05/1996	1.79
28country flag
Adam Bareiro

Centro Delantero

30	26/07/1996	1.80
"""

BOCA_NACIONALIDAD = r"""
Agustín Marchesín
Agustín Marchesín
Argentina(Portero)

Álvaro Montero
Álvaro Montero
Colombia(Portero)
1
Brey
Brey
Argentina(Portero)
12
Javier García
Javier García
Argentina(Portero)
30
Lautaro Di Lollo
Lautaro Di Lollo
Argentina(Defensa Central)
2
Lautaro Blanco
Lautaro Blanco
Argentina(Defensa Lateral Izquierdo)
3
Nicolás Figal
Nicolás Figal
Argentina(Defensa Central)
4
Leandro Lozano
Leandro Lozano
Uruguay(Defensa Lateral Derecho)
17
Dylan Gorosito
Dylan Gorosito
Argentina(Defensa Lateral Derecho)
24
Marco Pellegrino
Marco Pellegrino
Argentina(Defensa Central)
26
Malcom Braida
Malcom Braida
Argentina(Defensa Lateral Izquierdo)
27
Ayrton Costa
Ayrton Costa
Argentina(Defensa Central)
32
Facundo Herrera
Facundo Herrera
Argentina(Defensa Central)
42
Juan Ramirez
Juan Ramirez
Argentina(Mediocampista Central)

Leandro Paredes
Leandro Paredes
Argentina(Centrocampista defensivo)
5
Rodrigo Battaglia
Rodrigo Battaglia
Argentina(Centrocampista defensivo)
6
Carlos Palacios
Carlos Palacios
Chile(Mediocampista Ofensivo)
7
Tomás Aranda
Tomás Aranda
Argentina(Mediocampista Ofensivo)
10
Williams Alarcón
Williams Alarcón
Chile(Mediocampista Central)
15
Milton Delgado
Milton Delgado
Argentina(Centrocampista defensivo)
18
Camilo Rey Domenech
Camilo Rey Domenech
Argentina(Centrocampista defensivo)
23
Santiago Ascacibar
Santiago Ascacibar
Argentina(Centrocampista defensivo)
25
Tomás Belmonte
Tomás Belmonte
Argentina(Centrocampista defensivo)
30
Milton Giménez
Milton Giménez
Argentina(Centro Delantero)
9
Angel Romero
Angel Romero
Paraguay(Delantero Derecho)
11
Enner Valencia
Enner Valencia
Ecuador(Centro Delantero)
13
Miguel Merentiel
Miguel Merentiel
Uruguay(Centro Delantero)
16
Leonel Flores
Leonel Flores
Argentina(Delantero Derecho)
19
Alan Velasco
Alan Velasco
Argentina(Delantero Izquierdo)
20
Sebastián Villa
Sebastián Villa
Colombia(Delantero Izquierdo)
22
Adam Bareiro
Adam Bareiro
Paraguay(Centro Delantero)
"""

INSTITUTO_EDAD = r"""
Arq
29country flag
Marcos Ledesma

Arquero

30	15/09/1996	1.90
35country flag
Emanuel Sittaro

Arquero

26	15/10/1999	1.85
Def
2country flag
Hernán de la Fuente

Defensa Lateral Derecho

29	07/01/1997	1.78
3country flag
Diego Sosa

Defensa Lateral Izquierdo

29	28/07/1997	1.77
6country flag
Fernando Alarcón

Defensa Central

32	16/06/1994	1.83
22country flag
Agustin Massaccesi

Defensa Central

24	17/09/2002	1.90
23country flag
Andrés Meli

Defensa Lateral Izquierdo

26	01/09/2000	1.75
26country flag
Leonel Mosevich

Defensa Central

29	04/02/1997	1.85
30country flag
Jonatan Galvan

Defensa Central

34	25/06/1992	1.80
32country flag
Agustín Bravo

Defensa Central

25	11/05/2001	1.85
44country flag
Giuliano Cerato

Defensa Lateral Derecho

28	10/06/1998	1.70
Med
5country flag
Franco Moyano

Mediocampista Central

29	13/09/1997	1.71
10country flag
Alex Luna

Mediocampista Ofensivo

22	31/03/2004	1.74
13country flag
Juan Ignacio Méndez

Centrocampista defensivo

29	28/04/1997	1.78
14country flag
Wilder Viera

Mediocampista Central

24	04/03/2002	1.82
15country flag
Matias Gallardo

Mediocampista Ofensivo

22	23/11/2003	1.75
21country flag
Jeremías Lázaro

Mediocampista Ofensivo

22	28/06/2004	1.75
55country flag
Gustavo Abregú

Centrocampista defensivo

29	04/07/1997	1.85
61country flag
Joaquín Medina

Centrocampista defensivo

21	23/03/2005	1.75
Del
country flag
Lucas Sanseviero

Delantero Derecho

26	05/08/2000	1.80
7country flag
Nicolas Guerra

Centro Delantero

27	09/01/1999	1.74
8country flag
Jonás Acevedo

Delantero Izquierdo

29	06/02/1997	1.72
9country flag
Facundo Suárez

Centro Delantero

32	01/07/1994	1.83
11country flag
Matías Fonseca

Centro Delantero

25	12/03/2001	1.81
17country flag
Matías Tissera

Centro Delantero

30	06/09/1996	1.73
20country flag
Jhon Cordoba

Delantero Derecho

26	15/07/2000	1.84
25country flag
Lorenzo Albarracin

Delantero Izquierdo

19	17/02/2007	1.70
72country flag
Luca Rafaelli

Delantero Izquierdo

18	21/08/2008	1.68
"""

VELEZ_EDAD = r"""
Arq
1country flag
Tomás Marchiori

Arquero

31	20/06/1995	1.86
23country flag
Facundo Sanguinetti

Arquero

25	01/03/2001	1.85
34country flag
Alvaro Busso

Arquero

19	11/10/2006	1.88
Def
country flag
Joaquin Vaquero

Defensa Lateral Izquierdo

23	01/04/2003	1.73
2country flag
Emanuel Mammana

Defensa Central

30	10/02/1996	1.84
3country flag
Elias Gomez

Defensa Lateral Izquierdo

32	09/06/1994	1.74
4country flag
Joaquin García

Defensa Lateral Derecho

25	20/08/2001	1.82
16country flag
Lisandro Magallan

Defensa Central

32	27/09/1993	1.85
18country flag
Simón Escobar

Defensa Lateral Izquierdo

17	17/07/2009	1.85
19country flag
Leo Cristaldo

Defensa Central

17	12/01/2009	1.86
21country flag
Jano Gordon

Defensa Lateral Derecho

22	16/06/2004	1.82
32country flag
Thiago Silvero

Defensa Central

20	18/04/2006	1.88
Med
5country flag
Claudio Baeza

Centrocampista defensivo

32	23/12/1993	1.71
8country flag
Lucas Robertone

Mediocampista Central

29	18/03/1997	1.69
10country flag
Diego Valdes

Mediocampista Ofensivo

32	30/01/1994	1.79
22country flag
Manuel Lanzini

Mediocampista Ofensivo

33	15/02/1993	1.70
29country flag
Rodrigo Aliendro

Mediocampista Central

35	16/02/1991	1.73
48country flag
Luca Feler

Mediocampista Ofensivo

18	26/01/2008	1.78
Del
11country flag
Matias Pellegrini

Delantero Derecho

26	11/03/2000	1.76
15country flag
Dilan Godoy

Delantero Izquierdo

20	05/02/2006	1.75
17country flag
Alex Veron

Delantero Derecho

17	24/10/2008	1.75
35country flag
Matias Arias

Mediocampista Ofensivo

19	08/05/2007	1.68
37country flag
Juan Cruz Policella

Centro Delantero

17	02/08/2009	1.75
39country flag
Thiago Aguirre

Centro Delantero

17	14/02/2009	1.88
77country flag
Ronaldo Martínez

Centro Delantero

30	25/04/1996	1.78
"""

DEFENSA_Y_JUSTICIA_EDAD = r"""
Arq
1country flag
Matias Borgogno

Arquero

28	21/08/1998	1.88
36country flag
Lautaro Amade

Arquero

26	21/12/1999	1.93
Def
2country flag
Samuel Lucero

Defensa Central

21	29/07/2005	1.84
3country flag
Fernando Román

Defensa Lateral Izquierdo

27	20/11/1998	1.86
6country flag
Ezequiel Burdín

Defensa Central

21	16/10/2004	1.92
16country flag
Ayrton Portillo

Defensa Lateral Derecho

26	18/08/2000	1.82
21country flag
David Martinez

Defensa Central

28	21/01/1998	1.85
28country flag
Valentín Loza

Defensa Central

19	12/02/2007
29country flag
Damián Fernández

Defensa Central

25	02/01/2001	1.79
30country flag
Demian Dominguez

Defensa Lateral Izquierdo

20	14/01/2006	1.79
32country flag
Nazareno Roselli

Defensa Central

20	09/08/2006	1.84
33country flag
Lucas Souto

Defensa Lateral Derecho

27	11/10/1998	1.80
40country flag
Máximo Rodríguez

Defensa Lateral Izquierdo

21	05/02/2005	1.83
Med
country flag
Nicolás Palavecino

Mediocampista Ofensivo

23	29/03/2003	1.86
5country flag
Julián López

Centrocampista defensivo

26	08/01/2000	1.86
8country flag
César Pérez

Mediocampista Central

23	29/11/2002	1.76
10country flag
Aaron Molinas

Mediocampista Ofensivo

26	02/08/2000	1.75
11country flag
Ever Banega

Mediocampista Central

38	29/06/1988	1.74
15country flag
Santiago Sosa

Mediocampista Central

21	30/01/2005	1.75
22country flag
Maximiliano Porcel

Mediocampista Ofensivo

20	02/01/2006	1.78
23country flag
Mateo Aguiar

Mediocampista Ofensivo

19	18/03/2007	1.68
26country flag
Jeremías Lucco

Mediocampista Ofensivo

20	10/12/2005	1.72
Del
7country flag
Tomás Pérez

Centro Delantero

20	27/04/2006	1.81
9country flag
Leandro Fernandez

Delantero Izquierdo

35	12/03/1991	1.79
11country flag
Tiziano Perrotta

Centro Delantero

19	25/11/2006	1.80
17country flag
Agustin Hausch

Delantero Derecho

23	21/05/2003	1.75
19country flag
David Barbona

Delantero Derecho

31	22/02/1995	1.76
24country flag
Juan Gutiérrez

Centro Delantero

24	04/02/2002	1.78
25country flag
Facundo Altamira

Delantero Derecho

25	03/08/2001	1.83
27country flag
Domingo Blanco

Delantero Derecho

31	22/04/1995	1.70
"""

GIMNASIA_MENDOZA_EDAD = r"""
Arq
23country flag
César Rigamonti

Arquero

39	07/04/1987	1.86
31country flag
Lautaro Petruchi

Arquero

28	01/09/1998	1.84
Def
2country flag
Diego Mondino

Defensa Central

31	14/11/1994	1.83
3country flag
Matías Recalde

Defensa Lateral Izquierdo

29	09/07/1997	1.78
4country flag
Ezequiel Munoz

Defensa Central

35	08/10/1990	1.85
6country flag
Imanol González

Defensa Central

28	06/01/1998	1.84
16country flag
Germán Guiffrey

Defensa Central

28	31/12/1997	1.79
22country flag
Juan Franco

Defensa Lateral Derecho

34	10/02/1992	1.76
24country flag
Franco Saavedra

Defensa Lateral Izquierdo

23	02/09/2003	1.78
32country flag
Luciano Paredes

Defensa Lateral Derecho

24	09/09/2002	1.88
36country flag
Ismael Cortez

Defensa Lateral Derecho

26	26/06/2000	1.83
41country flag
Geronimo Patritti

Defensa Central

23	14/01/2003	1.85
42country flag
Lautaro Carrera

Defensa Central

23	30/05/2003	1.88
Med
5country flag
Nahuel Barboza

Mediocampista Central

27	16/09/1999	1.76
19country flag
Julián Ceballos

Mediocampista Central

22	13/09/2004	1.74
20country flag
Tomás Ortiz

Mediocampista Central

26	10/03/2000	1.83
21country flag
Fermín Antonini

Centrocampista defensivo

29	02/07/1997	1.74
28country flag
Tomas O'Connor

Mediocampista Central

22	25/03/2004	1.75
30country flag
Esteban Fernández

Mediocampista Ofensivo

24	06/01/2002	1.72
Del
7country flag
Luciano Cingolani

Delantero Derecho

25	06/04/2001	1.72
8country flag
Matias Vargas

Delantero Izquierdo

29	08/05/1997	1.68
10country flag
Nicolás Romano

Segundo Delantero

26	05/11/1999	1.70
11country flag
Santiago Rodríguez

Centro Delantero

29	23/08/1997	1.71
15country flag
Ulises Sánchez

Delantero Derecho

28	26/06/1998	1.69
17country flag
Ignacio Sabatini

Delantero Derecho

27	21/06/1999	1.78
26country flag
Facundo Lencioni

Delantero Izquierdo

25	14/02/2001	1.80
27country flag
Blas Armoa

Delantero Izquierdo

26	03/02/2000	1.79
29country flag
Agustin Modica

Centro Delantero

23	12/01/2003	1.87
33country flag
Brian Andrada

Delantero Izquierdo

29	22/06/1997	1.67
35country flag
Valentino Simoni

Centro Delantero

22	30/04/2004	1.84
"""

INDEPENDIENTE_EDAD = r"""
Arq
1country flag
Joaquin Blázquez

Arquero

25	28/01/2001	1.93
33country flag
Rodrigo Rey

Arquero

35	08/03/1991	1.90
77country flag
Santiago Mele

Arquero

29	06/09/1997	1.85
Def
2country flag
Franco Calderón

Defensa Central

28	13/05/1998	1.85
3country flag
Jonathan De Irastorza

Defensa Lateral Izquierdo

21	05/08/2005	1.74
4country flag
Santiago Arias

Defensa Lateral Derecho

34	13/01/1992	1.77
13country flag
Juan Fedorco

Defensa Central

25	28/11/2000	1.85
22country flag
Facundo Zabala

Defensa Lateral Izquierdo

27	02/01/1999	1.72
29country flag
Leonardo Godoy

Defensa Lateral Derecho

31	28/04/1995	1.73
35country flag
Juan Miguel Arrayago

Defensa Central

17	17/11/2008
36country flag
Sebastián Valdez

Defensa Central

30	06/11/1995	1.91
Med
10country flag
Luciano Cabral

Mediocampista Ofensivo

31	26/04/1995	1.72
14country flag
Lautaro Millán

Mediocampista Ofensivo

21	16/08/2005	1.71
16country flag
Mateo Pérez

Mediocampista Ofensivo

20	24/01/2006	1.79
23country flag
Ivan Marcone

Centrocampista defensivo

36	03/06/1990	1.83
24country flag
Josias Palais

Mediocampista Central

20	11/04/2006	1.81
32country flag
David Martínez

Centrocampista defensivo

22	14/06/2004	1.70
37country flag
Joel Medina

Mediocampista Central

19	07/07/2007	1.74
Del
country flag
Rodrigo Márquez

Delantero Izquierdo

24	15/02/2002	1.77
country flag
Iván Morales

Centro Delantero

27	29/07/1999	1.80
6country flag
Chimy Ávila

Centro Delantero

32	06/02/1994	1.72
7country flag
Santiago Montiel

Delantero Derecho

25	22/11/2000	1.66
8country flag
Maximiliano Meza

Delantero Derecho

33	15/12/1992	1.81
15country flag
Imanol Machuca

Delantero Derecho

26	15/01/2000	1.70
19country flag
Matías Abaldo

Delantero Izquierdo

22	03/04/2004	1.72
34country flag
Felipe Tempone

Centro Delantero

20	03/02/2006	1.80
"""

LANUS_EDAD = r"""
Arq
1country flag
Franco Petroli

Arquero

28	11/06/1998	1.88
26country flag
Nahuel Losada

Arquero

33	17/04/1993	1.88
Def
2country flag
Luciano Romero

Defensa Central

20	03/01/2006	1.86
3country flag
Nicolás Morgantini

Defensa Lateral Derecho

32	11/09/1994	1.78
4country flag
Gonzalo Pérez

Defensa Central

25	04/01/2001	1.84
6country flag
Sasha Marcich

Defensa Lateral Izquierdo

28	29/05/1998	1.75
13country flag
José Canale

Defensa Central

30	20/07/1996	1.87
24country flag
Carlos Izquierdoz

Defensa Central

37	03/11/1988	1.85
28country flag
Octavio Ontivero

Defensa Lateral Izquierdo

20	10/01/2006	1.74
33country flag
Tomas Guidara

Defensa Lateral Derecho

30	13/03/1996	1.73
35country flag
Ronaldo Dejesús

Defensa Central

25	21/04/2001	1.92
Med
5country flag
Felipe Peña Biafore

Centrocampista defensivo

25	05/04/2001	1.80
8country flag
Franco Watson

Mediocampista Ofensivo

24	25/07/2002	1.77
10country flag
Marcelino Moreno

Mediocampista Ofensivo

31	25/06/1995	1.68
15country flag
Raul Loaiza

Centrocampista defensivo

32	08/06/1994	1.80
16country flag
Matias Sepúlveda

Volante Izquierdo

27	12/03/1999	1.86
17country flag
Agustín Medina

Centrocampista defensivo

19	24/10/2006	1.75
23country flag
Ramiro Carrera

Volante Derecho

32	24/10/1993	1.82
27country flag
Facundo Sanchez

Mediocampista Central

21	07/08/2005	1.81
30country flag
Agustin Cardozo

Centrocampista defensivo

29	30/05/1997	1.83
39country flag
Thiago Laplace

Mediocampista Central

20	03/04/2006	1.78
Del
11country flag
Eduardo Salvio

Delantero Derecho

36	13/07/1990	1.73
18country flag
Jeremías Chavero

Centro Delantero

20	30/05/2006	1.73
19country flag
Yoshan Valois

Centro Delantero

21	04/10/2004	1.87
20country flag
Allan Wlk

Centro Delantero

23	01/03/2003	1.86
38country flag
Benjamín Acosta

Delantero Derecho

20	08/02/2006	1.63
77country flag
Lucas Besozzi

Delantero Izquierdo

23	22/01/2003	1.76
"""

NEWELLS_EDAD = r"""
Arq
21country flag
Gabriel Arias

Arquero

39	13/09/1987	1.89
30country flag
Josue Reinatti

Arquero

23	02/06/2003	1.88
Def
2country flag
Ian Glavinovich

Defensa Central

24	27/10/2001	1.83
3country flag
Martín Luciano

Defensa Lateral Izquierdo

23	12/08/2003	1.77
4country flag
Alejo Montero

Defensa Lateral Derecho

28	05/05/1998	1.78
6country flag
Martín Ortega

Defensa Lateral Derecho

27	20/08/1999	1.81
15country flag
Saúl Salcedo

Defensa Central

29	29/08/1997	1.83
16country flag
Lucas Carrizo

Defensa Central

29	20/05/1997	1.80
17country flag
Lautaro Giannetti

Defensa Central

32	13/11/1993	1.85
22country flag
Oscar Salomón

Defensa Central

27	22/03/1999	1.81
23country flag
Nicolás Goitea

Defensa Central

29	11/06/1997	1.85
24country flag
Franco Escobar

Defensa Lateral Derecho

31	21/02/1995	1.80
25country flag
Bruno Cabrera

Defensa Central

29	28/04/1997	1.84
28country flag
Jerónimo Russo

Defensa Lateral Izquierdo

21	30/05/2005	1.73
Med
country flag
Fabricio Tirado

Mediocampista Ofensivo

22	18/09/2004	1.75
5country flag
Luca Regiardo

Centrocampista defensivo

19	23/10/2006	1.79
8country flag
David Sotelo

Mediocampista Central

23	30/07/2003	1.82
10country flag
Valentino Acuña

Centrocampista defensivo

20	27/01/2006	1.77
15country flag
Alan Soñora

Mediocampista Ofensivo

28	03/08/1998	1.73
19country flag
Jerónimo Gómez Mattar

Mediocampista Ofensivo

18	07/08/2008	1.80
26country flag
Rodrigo Herrera

Centrocampista defensivo

26	02/08/2000	1.79
27country flag
Lucas Gómez

Mediocampista Central

22	17/06/2004	1.78
29country flag
Marcelo Esponda

Centrocampista defensivo

23	14/01/2003	1.79
Del
country flag
Santiago Solari

Delantero Derecho

28	19/01/1998	1.78
9country flag
Matias Cóccaro

Centro Delantero

28	15/11/1997	1.79
18country flag
Walter Mazzantti

Delantero Derecho

30	05/09/1996	1.75
18country flag
Mateo García

Delantero Derecho

30	10/09/1996	1.72
20country flag
Facundo Guch

Mediocampista Ofensivo

19	20/01/2007	1.77
33country flag
Walter Nuñez

Delantero Izquierdo

23	13/02/2003	1.78
36country flag
Francisco Scarpeccio

Centro Delantero

20	22/01/2006	1.89
39country flag
Thomas Rios

Delantero Izquierdo

20	22/09/2006	1.82
99country flag
Ignacio Ramírez

Centro Delantero

29	01/02/1997	1.80
"""

UNION_EDAD = r"""
Arq
21country flag
Matías Mansilla

Arquero

30	15/01/1996	1.92
28country flag
Federico Gomes Gerth

Arquero

22	05/03/2004	1.95
40country flag
Lucas Meuli

Arquero

25	30/06/2001	1.85
Def
country flag
Tobías Rubio

Defensa Lateral Derecho

22	27/07/2004	1.77
4country flag
Matías Rocha

Defensa Central

25	13/02/2001	1.83
12country flag
Bruno Pittón

Defensa Lateral Izquierdo

33	01/02/1993	1.79
15country flag
Juan Pintado

Defensa Lateral Derecho

29	28/07/1997	1.72
18country flag
Lucas Ayala

Defensa Lateral Izquierdo

19	11/02/2007	1.72
26country flag
Juan Pablo Ludueña

Defensa Central

23	11/02/2003	1.85
35country flag
Lautaro Vargas

Defensa Lateral Derecho

21	01/02/2005	1.73
44country flag
Tomas Fagioli

Defensa Central

21	22/08/2005	1.80
Med
5country flag
Lucas Menossi

Mediocampista Central

34	11/07/1992	1.69
10country flag
Ignacio Malcorra

Mediocampista Ofensivo

39	24/07/1987	1.70
11country flag
Mauro Luna Diale

Mediocampista Ofensivo

27	26/04/1999	1.73
17country flag
Joaquín Mosqueira

Centrocampista defensivo

21	01/11/2004	1.84
20country flag
Julián Palacios

Mediocampista Ofensivo

27	04/02/1999	1.69
22country flag
Brahian Cuello

Volante Derecho

28	30/09/1997	1.70
43country flag
Emilio Giaccone

Mediocampista Central

21	14/01/2005	1.89
46country flag
Santiago Grella

Mediocampista Ofensivo

21	16/03/2005	1.70
Del
7country flag
Franco Fragapane

Delantero Izquierdo

33	06/02/1993	1.67
19country flag
Marcelo Estigarribia

Centro Delantero

31	10/04/1995	1.84
23country flag
Augusto Solari

Volante Derecho

34	03/01/1992	1.78
25country flag
Cristian Tarragona

Centro Delantero

35	09/04/1991	1.76
31country flag
Misael Aguirre

Delantero Derecho

18	29/10/2007	1.72
38country flag
Valentin Cerrudo

Centro Delantero

20	17/03/2006	1.85
43country flag
Eric Ramírez

Centro Delantero

30	21/09/1996	1.70
"""

ESTUDIANTES_EDAD = r"""
Arq
1country flag
Fabricio Iacovich

Arquero

24	29/01/2002	1.98
12country flag
Rodrigo Borzone

Arquero

21	21/10/2004	1.91
16country flag
Fernando Muslera

Arquero

40	16/06/1986	1.90
Def
4country flag
Santiago Núñez

Defensa Central

26	29/04/2000	1.86
13country flag
Gastón Benedetti

Defensa Lateral Izquierdo

25	29/03/2001	1.75
14country flag
Leandro Gonzalez Pirez

Defensa Central

34	26/02/1992	1.85
15country flag
Santiago Arzamendia

Defensa Lateral Izquierdo

28	05/05/1998	1.72
20country flag
Eric Meza

Defensa Lateral Derecho

27	08/04/1999	1.75
24country flag
Tomás Palacios

Defensa Central

23	28/04/2003	1.96
26country flag
Ramiro Funes Mori

Defensa Central

35	05/03/1991	1.87
35country flag
Valente Pierani

Defensa Central

20	22/02/2006	1.88
36country flag
Joaquin Pereyra

Defensa Lateral Izquierdo

21	16/06/2005	1.80
40country flag
Eros Mancuso

Defensa Lateral Derecho

27	17/04/1999	1.71
Med
country flag
Jalil Elias

Centrocampista defensivo

30	25/04/1996	1.75
7country flag
José Sosa

Mediocampista Ofensivo

41	19/06/1985	1.81
8country flag
Gabriel Neves

Centrocampista defensivo

29	11/08/1997	1.71
21country flag
Ezequiel Piovi

Centrocampista defensivo

34	20/08/1992	1.70
22country flag
Alexis Castro

Mediocampista Central

31	18/10/1994	1.83
31country flag
Baltasar Rodríguez

Mediocampista Ofensivo

23	09/07/2003	1.73
34country flag
Miguel Monsalve

Mediocampista Ofensivo

22	27/02/2004	1.78
52country flag
Bautista Kociubinski

Mediocampista Central

25	26/04/2001	1.81
Del
9country flag
Guido Carrillo

Centro Delantero

35	25/05/1991	1.87
10country flag
Tiago Palacios

Delantero Derecho

25	28/03/2001	1.67
17country flag
Joaquín Tobio Burgos

Delantero Izquierdo

21	14/12/2004	1.77
18country flag
Edwuin Cetré

Delantero Izquierdo

28	01/01/1998	1.74
19country flag
Adolfo Gaich

Centro Delantero

27	26/02/1999	1.90
27country flag
Lucas Alario

Centro Delantero

33	08/10/1992	1.85
28country flag
Brian Aguirre

Delantero Izquierdo

23	06/01/2003	1.75
29country flag
Fabricio Pérez

Delantero Derecho

20	07/12/2005	1.80
32country flag
Joaquin Correa

Segundo Delantero

32	13/08/1994	1.88
"""

DEPORTIVO_RIESTRA_EDAD = r"""
Arq
1country flag
Ignacio Arce

Arquero

34	08/02/1992	1.85
12country flag
Iván López

Arquero

30	17/02/1996	1.87
23country flag
Marino Arzamendia

Arquero

28	19/01/1998	1.93
Def
2country flag
Carlos Quintana

Defensa Central

38	11/02/1988	1.90
3country flag
Eric Tovo

Defensa Central

34	06/03/1992	1.90
4country flag
Yeison Murillo

Defensa Central

36	15/11/1989	1.93
5country flag
Pedro Ramírez

Defensa Lateral Izquierdo

26	04/04/2000	1.75
6country flag
Ignacio Gariglio

Defensa Central

28	25/04/1998	1.89
13country flag
Rodrigo Gallo

Defensa Lateral Izquierdo

25	04/11/2000	1.78
15country flag
Nicolás Sansotre

Defensa Lateral Derecho

33	08/09/1993	1.82
19country flag
Juan Randazzo

Defensa Central

31	11/10/1994	1.84
22country flag
Cristian Paz

Defensa Central

31	24/04/1995	1.86
24country flag
Facundo Miño

Defensa Central

26	16/10/1999	1.85
36country flag
Mariano Bracamonte

Defensa Lateral Derecho

27	24/04/1999	1.77
Med
country flag
Gonzalo Bravo

Mediocampista Ofensivo

36	18/05/1990	1.72
8country flag
Milton Celiz

Mediocampista Central

34	25/07/1992	1.83
10country flag
Braian Sánchez

Mediocampista Ofensivo

33	11/06/1993	1.70
14country flag
Pablo Monje

Mediocampista Central

29	06/02/1997	1.72
16country flag
Nicólas Watson

Centrocampista defensivo

28	22/05/1998	1.75
20country flag
Thiago Lauro

Mediocampista Ofensivo

21	24/05/2005	1.78
27country flag
Yonatan Goitía

Centrocampista defensivo

32	08/02/1994	1.75
31country flag
Mauro Smarra

Mediocampista Ofensivo

27	30/04/1999	1.66
Del
7country flag
Antony Alonso

Centro Delantero

28	11/05/1998	1.90
9country flag
Nicolás Benegas

Centro Delantero

30	01/03/1996	1.86
11country flag
Alexander Díaz

Centro Delantero

26	22/03/2000	1.72
17country flag
Ángel Almada

Delantero Izquierdo

26	21/09/2000	1.82
21country flag
Tomás González

Centro Delantero

23	18/05/2003	1.68
29country flag
Agustin Graneros

Centro Delantero

30	28/04/1996	1.80
35country flag
Ángel Stringa

Delantero Izquierdo

30	06/04/1996	1.80
40country flag
Gabriel Obredor

Delantero Derecho

29	06/01/1997	1.93
"""

PLATENSE_EDAD = r"""
Arq
1country flag
Brian Bustos

Arquero

30	22/08/1996	1.85
22country flag
Nicolás Sumavil

Arquero

26	20/11/1999	1.85
30country flag
Juan Pablo Cozzani

Arquero

27	09/10/1998	1.84
Def
country flag
Fabricio López

Defensa Lateral Derecho

23	21/11/2002	1.79
3country flag
Tomás Silva

Defensa Lateral Izquierdo

23	08/03/2003	1.75
4country flag
Agustin Lagos

Defensa Lateral Derecho

24	09/10/2001	1.84
6country flag
Eugenio Raggio

Defensa Central

25	31/08/2001	1.80
13country flag
Ignacio Vázquez

Defensa Central

29	15/05/1997	1.84
25country flag
Juan Ignacio Saborido

Defensa Lateral Derecho

28	25/04/1998	1.80
31country flag
Victor Cuesta

Defensa Central

37	19/11/1988	1.87
32country flag
Santiago Quirós

Defensa Central

23	04/03/2003	1.79
34country flag
Mateo Mendia

Defensa Central

22	03/02/2004	1.91
38country flag
Celías Ingenthron

Defensa Lateral Izquierdo

18	28/06/2008	1.75
42country flag
Gonzalo Goñi

Defensa Central

28	16/08/1998	1.84
Med
5country flag
Iván Gómez

Centrocampista defensivo

29	28/02/1997	1.67
10country flag
Franco Zapiola

Mediocampista Ofensivo

25	19/02/2001	1.76
15country flag
Maximiliano Amarfil

Centrocampista defensivo

24	03/11/2001	1.74
17country flag
Felipe Bussio

Centrocampista defensivo

22	16/06/2004	1.78
23country flag
Leonardo Heredia

Mediocampista Ofensivo

30	11/01/1996	1.87
24country flag
Martín Barrios

Mediocampista Central

27	24/01/1999	1.75
26country flag
Pablo Ferreira

Mediocampista Central

21	23/10/2004	1.78
27country flag
Santiago Dalmasso

Mediocampista Central

22	18/06/2004	1.83
Del
country flag
Bruno Sepúlveda

Centro Delantero

34	17/09/1992	1.88
7country flag
Guido Mainero

Delantero Derecho

31	23/03/1995	1.79
9country flag
Tomas Nasif

Centro Delantero

22	02/01/2004	1.85
11country flag
Nicolás López

Centro Delantero

32	01/10/1993	1.78
16country flag
Gaston Togni

Delantero Izquierdo

29	20/09/1997	1.81
18country flag
Bautista Merlini

Delantero Izquierdo

31	04/07/1995	1.79
19country flag
Héctor Bobadilla

Centro Delantero

25	08/06/2001	1.77
20country flag
Luciano Giménez

Centro Delantero

26	18/02/2000	1.87
21country flag
Augusto Lotti

Centro Delantero

30	10/06/1996	1.80
28country flag
Manuel Tucker

Delantero Derecho

21	31/10/2004	1.78
29country flag
Franco Minerva

Delantero Izquierdo

20	31/01/2006	1.77
33country flag
Juan Carlos Gauto

Delantero Derecho

22	02/06/2004	1.72
43country flag
Nicolas Retamar

Delantero Derecho

27	06/02/1999	1.75
99country flag
Gonzalo Lencina

Centro Delantero

28	18/10/1997	1.78
"""

TALLERES_EDAD = r"""
Arq
1country flag
Santino Barbi

Arquero

21	14/06/2005	1.91
32country flag
Ezequiel Unsain

Arquero

31	09/03/1995	1.88
Def
country flag
Tomás Olmos

Defensa Lateral Derecho

21	22/01/2005	1.70
2country flag
Timoteo Chamorro

Defensa Lateral Derecho

20	08/02/2006	1.72
3country flag
Alexandro Maidana

Defensa Lateral Izquierdo

21	26/07/2005	1.78
4country flag
Matias Catalan

Defensa Central

34	19/08/1992	1.82
6country flag
Román Riquelme

Defensa Central

24	18/05/2002	1.86
13country flag
Valentín Fascendini

Defensa Central

23	13/03/2003	1.84
20country flag
Augusto Schott

Defensa Lateral Derecho

26	17/01/2000	1.73
23country flag
Gabriel Báez

Defensa Lateral Izquierdo

31	21/07/1995	1.78
25country flag
Thiago Baroni

Defensa Central

20	11/07/2006
35country flag
Gonzalo Nuccio

Defensa Central

19	29/01/2007	1.75
44country flag
Santiago Fernandez

Defensa Central

21	30/03/2005	1.81
Med
5country flag
Matías Galarza

Centrocampista defensivo

24	04/03/2002	1.86
8country flag
Federico Fattori

Centrocampista defensivo

34	22/07/1992	1.78
15country flag
Juan Sforza

Centrocampista defensivo

24	14/02/2002	1.79
18country flag
Franco Cristaldo

Mediocampista Ofensivo

30	15/08/1996	1.75
21country flag
Matias Gomez

Mediocampista Central

20	23/11/2005	1.70
26country flag
Mateo Caceres

Mediocampista Central

23	25/09/2002	1.70
30country flag
Giovanni Baroni

Mediocampista Ofensivo

17	21/01/2009	1.86
31country flag
Bruno Trey

Centrocampista defensivo

20	19/01/2006	1.73
39country flag
Lautaro Ortiz

Mediocampista Ofensivo

18	16/01/2008	1.73
Del
7country flag
Diego Valoyes

Delantero Derecho

30	22/09/1996	1.87
9country flag
Agustín Álvarez

Centro Delantero

25	19/05/2001	1.77
11country flag
Valentín Depietri

Delantero Izquierdo

25	31/10/2000	1.78
24country flag
Ignacio Alastra

Delantero Derecho

18	29/10/2007	1.75
36country flag
Emiliano Chiavassa

Delantero Derecho

20	02/01/2006	1.69
37country flag
Rick

Delantero Izquierdo

27	02/09/1999	1.70
46country flag
Jeremias Gallard

Mediocampista Ofensivo

22	10/04/2004	1.74
49country flag
Valentin Davila

Centro Delantero

19	19/01/2007	1.85
"""

CENTRAL_CORDOBA_EDAD = r"""
Arq
1country flag
Alan Aguerre

Arquero

36	23/08/1990	1.84
25country flag
Javier Vallejos

Arquero

23	03/01/2003	1.88
Def
2country flag
Alejandro Maciel

Defensa Central

29	22/04/1997	1.84
3country flag
Leonardo Marchi

Defensa Lateral Izquierdo

30	17/09/1996	1.80
6country flag
Facundo Mansilla

Defensa Central

27	27/02/1999	1.90
13country flag
José Gómez

Defensa Lateral Derecho

26	06/03/2000	1.73
17country flag
Yuri Casermeiro

Defensa Central

24	12/03/2002	1.90
20country flag
Fernando Martinez

Defensa Lateral Derecho

26	27/07/2000	1.77
21country flag
Felipe Aguilar

Defensa Central

33	20/01/1993	1.91
23country flag
Darío Cáceres

Defensa Lateral Izquierdo

28	26/01/1998	1.74
26country flag
Lucas Bernabéu

Defensa Central

22	07/01/2004	1.90
33country flag
Santiago Moyano

Defensa Lateral Derecho

28	23/09/1997	1.74
42country flag
Juan Pablo Pignani

Defensa Central

25	02/07/2001	1.90
Med
5country flag
Tiago Cravero

Centrocampista defensivo

23	03/10/2002	1.74
8country flag
Fernando Juárez

Mediocampista Central

28	23/08/1998	1.77
10country flag
Marco Iacobellis

Mediocampista Ofensivo

26	27/12/1999	1.72
18country flag
Lucas Gonzalez

Mediocampista Central

26	03/06/2000	1.69
22country flag
Matias Vera

Centrocampista defensivo

30	26/10/1995	1.70
55country flag
Juan Cardozo

Mediocampista Central

22	24/02/2004	1.75
Del
7country flag
Diego Barrera

Delantero Derecho

22	28/06/2004	1.71
9country flag
Lucas Varaldo

Centro Delantero

24	24/02/2002	1.76
11country flag
Horacio Tijanovich

Delantero Izquierdo

30	28/02/1996	1.73
19country flag
Ezequiel Naya

Centro Delantero

25	04/08/2001	1.91
27country flag
Michael Santos

Centro Delantero

33	13/03/1993	1.74
28country flag
Leonardo Sequeira

Delantero Derecho

31	26/04/1995	1.77
29country flag
Joaquín Flores

Delantero Izquierdo

21	28/05/2005	1.68
37country flag
Alan Daian Laprida

Centro Delantero

21	30/09/2004	1.77
47country flag
Martin Cuitiño

Centro Delantero

21	19/05/2005	1.83
"""

ARGENTINOS_JUNIORS_EDAD = r"""
Arq
1country flag
Agustín Mangiaut

Arquero

22	24/05/2004	1.85
12country flag
Gonzalo Siri

Arquero

23	01/02/2003	1.83
25country flag
Brayan Cortés

Arquero

31	11/03/1995	1.86
Def
country flag
Mateo Mendoza

Defensa Central

21	21/11/2004	1.81
country flag
Alan Núñez

Defensa Lateral Derecho

21	01/10/2004	1.76
3country flag
Luciano Sánchez

Defensa Lateral Derecho

32	25/01/1994	1.69
4country flag
Erik Godoy

Defensa Central

33	16/08/1993	1.85
6country flag
Franco Vázquez

Defensa Central

21	02/01/2005	1.83
13country flag
Santino Gianini

Defensa Central

17	24/09/2008	1.74
16country flag
Francisco Álvarez

Defensa Central

26	26/02/2000	1.80
17country flag
Franco Paredes

Defensa Central

27	18/03/1999	1.76
20country flag
Sebastián Prieto

Defensa Lateral Izquierdo

33	09/04/1993	1.75
22country flag
Kevin Coronel

Defensa Lateral Derecho

22	11/08/2004	1.68
26country flag
Claudio Bravo

Defensa Lateral Izquierdo

29	13/03/1997	1.79
41country flag
Santiago Silveira

Defensa Lateral Derecho

18	24/04/2008	1.68
Med
country flag
Federico Mancuello

Mediocampista Central

37	26/03/1989	1.77
5country flag
Facundo Carrizo

Mediocampista Ofensivo

19	31/05/2007	1.78
11country flag
Nicolás Oroz

Mediocampista Ofensivo

32	01/04/1994	1.71
15country flag
Kevin Gutiérrez

Centrocampista defensivo

29	03/06/1997	1.75
21country flag
Gabriel Florentín

Mediocampista Ofensivo

27	13/03/1999	1.73
23country flag
Hernán López Muñoz

Mediocampista Ofensivo

26	07/09/2000	1.69
28country flag
Joaquín Gho

Volante Derecho

23	14/05/2003	1.76
32country flag
Gino Infantino

Mediocampista Central

23	19/05/2003	1.78
36country flag
Gastón Bouhier

Mediocampista Ofensivo

17	06/11/2008	1.78
Del
9country flag
Gastón Verón

Centro Delantero

25	23/04/2001	1.84
19country flag
Matías Giménez

Centro Delantero

27	06/03/1999	1.85
27country flag
Tomás Molina

Centro Delantero

31	12/04/1995	1.83
29country flag
Emiliano Viveros

Delantero Izquierdo

23	30/09/2002	1.78
34country flag
Ryoga Kida

Centro Delantero

21	15/07/2005	1.76
35country flag
Alan Alcaraz

Centro Delantero

17	11/07/2009	1.77
47country flag
Diego Porcel

Centro Delantero

21	21/01/2005	1.77
48country flag
Facundo Jainikoski

Centro Delantero

18	15/03/2008	1.78
"""

ROSARIO_CENTRAL_EDAD = r"""
Arq
1country flag
Axel Werner

Arquero

30	28/02/1996	1.91
23country flag
Conan Ledesma

Arquero

33	13/02/1993	1.83
38country flag
Damian Fernandez

Arquero

22	28/04/2004	1.88
Def
2country flag
Sebastian Zaracho

Defensa Central

27	20/01/1999	1.87
3country flag
Agustín Sández

Defensa Lateral Izquierdo

25	16/01/2001	1.84
4country flag
Ulises Ciccioli

Defensa Lateral Derecho

23	02/07/2003	1.73
6country flag
Juan Komar

Defensa Central

30	13/08/1996	1.90
13country flag
Gastón Ávila

Defensa Central

24	30/09/2001	1.82
15country flag
Facundo Mallo

Defensa Central

31	16/01/1995	1.86
24country flag
Juan Giménez

Defensa Central

20	27/04/2006	1.87
32country flag
Emanuel Coronel

Defensa Lateral Derecho

29	01/02/1997	1.74
33country flag
Alexis Soto

Defensa Lateral Izquierdo

32	20/10/1993	1.76
42country flag
Elías Verón

Defensa Lateral Derecho

19	03/07/2007	1.79
46country flag
Ignacio Ovando

Defensa Central

19	29/06/2007	1.82
47country flag
Luca Raffin

Defensa Central

20	13/01/2006	1.86
Med
5country flag
Franco Ibarra

Centrocampista defensivo

25	28/04/2001	1.75
19country flag
Santiago Segovia

Mediocampista Ofensivo

19	26/03/2007	1.70
20country flag
Vicente Pizarro

Centrocampista defensivo

23	05/11/2002	1.72
28country flag
Pol Fernández

Mediocampista Central

34	11/10/1991	1.76
31country flag
Federico Navarro

Centrocampista defensivo

26	09/03/2000	1.71
88country flag
Alan Rodriguez

Mediocampista Central

26	25/01/2000	1.74
Del
8country flag
Jáminton Campaz

Delantero Izquierdo

26	24/05/2000	1.66
9country flag
Marco Ruben

Centro Delantero

39	26/10/1986	1.79
10country flag
Franco Cervi

Delantero Izquierdo

32	26/05/1994	1.66
11country flag
Ángel Di María

Delantero Derecho

38	14/02/1988	1.78
16country flag
Tomás Badaloni

Centro Delantero

26	02/05/2000	1.87
18country flag
Julián Fernández

Delantero Derecho

22	30/01/2004	1.83
22country flag
Enzo Copetti

Centro Delantero

30	16/01/1996	1.80
26country flag
Giovanni Cantizano

Delantero Izquierdo

19	21/03/2007	1.68
27country flag
Gaspar Duarte

Delantero Derecho

23	06/01/2003	1.75
"""

INDEPENDIENTE_RIVADAVIA_EDAD = r"""
Arq
12country flag
Ramiro Macagno

Arquero

29	18/03/1997	1.85
21country flag
Emmanuel Gómez Riga

Arquero

25	14/09/2001	1.86
30country flag
Nicolás Bolcato

Arquero

22	06/05/2004	1.85
Def
2country flag
Leonard Costa

Defensa Central

28	24/08/1998	1.85
3country flag
Juan Elordi

Defensa Lateral Izquierdo

32	21/08/1994	1.76
6country flag
Santiago Cena

Defensa Central

21	16/03/2005	1.86
13country flag
Alejo Osella

Defensa Central

25	30/09/2000	1.90
14country flag
Luciano Gómez

Defensa Lateral Derecho

30	22/03/1996	1.64
28country flag
Alex Vigo

Defensa Lateral Derecho

27	28/04/1999	1.75
36country flag
Ezequiel Bonifacio

Defensa Lateral Derecho

32	09/05/1994	1.68
40country flag
Ivan Villalba

Defensa Central

31	19/01/1995	1.82
42country flag
Sheyko Studer

Defensa Central

23	12/11/2002	1.92
Med
5country flag
Tomas Bottari

Mediocampista Central

25	26/04/2001	1.73
8country flag
Leonel Bucca

Centrocampista defensivo

27	20/03/1999	1.90
11country flag
Gonzalo Rios

Mediocampista Ofensivo

27	27/01/1999	1.72
25country flag
Jose Florentín

Mediocampista Central

30	05/07/1996	1.84
32country flag
Kevin Vazquez

Centrocampista defensivo

25	19/03/2001	1.75
34country flag
Stéfano Moreyra

Centrocampista defensivo

25	19/09/2001	1.79
77country flag
Luis Sequeira

Mediocampista Ofensivo

23	08/01/2003	1.72
Del
7country flag
Victorio Ramis

Centro Delantero

32	07/07/1994	1.81
9country flag
Álex Arce

Centro Delantero

31	16/06/1995	1.88
10country flag
Matías Fernández

Mediocampista Ofensivo

25	23/06/2001	1.73
17country flag
Maximiliano Salas

Centro Delantero

28	01/12/1997	1.74
19country flag
Rodrigo Atencio

Delantero Derecho

24	30/06/2002	1.75
20country flag
Alessandro Riep

Delantero Derecho

23	03/07/2003	1.74
23country flag
Luis Díaz

Delantero Derecho

22	24/04/2004	1.77
27country flag
Diego Crego

Delantero Izquierdo

29	19/06/1997	1.73
43country flag
Fabrizio Sartori

Centro Delantero

24	15/07/2002	1.78
"""

GIMNASIA_LP_EDAD = r"""
Arq
15country flag
Harlen Castillo

Arquero

33	17/08/1993	1.88
23country flag
Nelson Insfrán

Arquero

31	24/05/1995	1.79
27country flag
Julian Kadijevic

Arquero

22	27/01/2004	1.86
Def
4country flag
Renzo Giampaoli

Defensa Central

26	07/01/2000	1.87
13country flag
Germán Conti

Defensa Central

32	03/06/1994	1.93
14country flag
Gonzalo Errecalde

Defensa Central

26	30/03/2000	1.86
21country flag
Enzo Martínez

Defensa Central

28	29/04/1998	1.84
22country flag
Matías Melluso

Defensa Lateral Izquierdo

28	09/06/1998	1.70
24country flag
Pedro Silva Torrejón

Defensa Lateral Izquierdo

29	25/01/1997	1.80
25country flag
Alexis Steimbach

Defensa Lateral Derecho

24	25/07/2002	1.84
28country flag
Fabricio Corbalán

Defensa Lateral Derecho

22	29/09/2003	1.70
31country flag
Bautista Barros Schelotto

Defensa Lateral Derecho

26	13/01/2000	1.81
35country flag
Juan Cortazzo

Defensa Central

20	18/10/2005	1.91
39country flag
Facundo Di Biasi

Centrocampista defensivo

21	22/06/2005	1.75
Med
5country flag
Ignacio Miramon

Centrocampista defensivo

23	12/06/2003	1.73
8country flag
Nacho Fernández

Mediocampista Ofensivo

36	12/01/1990	1.82
10country flag
Nicolás Barros Schelotto

Centrocampista defensivo

20	22/09/2006	1.74
16country flag
Augusto Max

Mediocampista Central

34	10/08/1992	1.68
18country flag
Mateo Seoane

Centrocampista defensivo

22	09/02/2004	1.78
20country flag
Juan Pérez

Mediocampista Ofensivo

22	25/07/2004	1.69
34country flag
Leandro Mamut

Mediocampista Ofensivo

22	31/12/2003	1.78
42country flag
Santiago Villarreal

Mediocampista Ofensivo

20	20/11/2005	1.68
Del
7country flag
Manuel Panaro

Delantero Derecho

23	28/12/2002	1.81
9country flag
Ivo Mammini

Centro Delantero

23	15/04/2003	1.78
11country flag
Jeremias Merlo

Delantero Izquierdo

20	20/06/2006	1.70
17country flag
Lucas Janson

Delantero Izquierdo

32	16/08/1994	1.71
19country flag
Agustín Colazo

Centro Delantero

25	15/11/2000	1.86
26country flag
Franco Torres

Delantero Derecho

27	25/05/1999	1.70
29country flag
Agustín Auzmendi

Centro Delantero

29	01/02/1997	1.81
32country flag
Marcelo Torres

Centro Delantero

28	06/11/1997	1.80
43country flag
Maximiliano Zalazar

Delantero Derecho

25	08/03/2001	1.75
"""

BELGRANO_EDAD = r"""
Arq
23country flag
Manuel Vicentini

Arquero

36	29/08/1990	1.87
25country flag
Thiago Cardozo

Arquero

30	31/07/1996	1.82
28country flag
Matias Daniele

Arquero

22	02/01/2004	1.95
Def
2country flag
Alexis Maldonado

Defensa Central

29	02/09/1997	1.87
3country flag
Adrián Sporle

Defensa Lateral Izquierdo

31	13/07/1995	1.82
13country flag
Alvaro Ocampo

Defensa Central

22	12/07/2004	1.84
14country flag
Leonardo Morales

Defensa Central

35	11/04/1991	1.80
16country flag
Federico Ricca

Defensa Central

31	01/12/1994	1.79
17country flag
Lisandro López

Defensa Central

37	01/09/1989	1.87
26country flag
Alcides Benítez

Defensa Lateral Derecho

24	28/06/2002	1.68
45country flag
Agustín Falcón

Defensa Lateral Derecho

21	21/01/2005	1.79
53country flag
Juan Velazquez

Defensa Lateral Izquierdo

21	19/11/2004	1.77
Med
5country flag
Santiago Longo

Centrocampista defensivo

28	12/04/1998	1.77
10country flag
Lucas Zelarayán

Mediocampista Ofensivo

34	20/06/1992	1.73
11country flag
Francisco González Metilli

Mediocampista Ofensivo

29	29/03/1997	1.75
15country flag
Ramiro Tulian

Mediocampista Ofensivo

18	19/01/2008	1.77
20country flag
Franco Vazquez

Mediocampista Ofensivo

37	22/02/1989	1.87
21country flag
Adrián Sánchez

Mediocampista Central

27	14/05/1999	1.77
30country flag
Gonzalo Zelarayán

Mediocampista Ofensivo

22	28/04/2004	1.79
51country flag
Ramiro Hernandes

Mediocampista Ofensivo

21	19/11/2004	1.72
Del
9country flag
Lucas Passerini

Centro Delantero

32	16/07/1994	1.89
22country flag
Nicolás Fernández

Centro Delantero

30	08/02/1996	1.66
24country flag
Emiliano Rigoni

Delantero Derecho

33	04/02/1993	1.82
29country flag
Agustin Melano

Delantero Derecho

22	26/08/2004	1.81
37country flag
Lautaro Gutierrez

Centro Delantero

20	05/02/2006	1.85
"""

HURACAN_EDAD = r"""
Arq
1country flag
Hernán Galíndez

Arquero

39	30/03/1987	1.89
27country flag
Nazareno Duran

Arquero

22	10/05/2004	1.89
32country flag
Sebástian Meza

Arquero

26	14/03/2000	1.80
Def
2country flag
Lucas Blondel

Defensa Lateral Derecho

30	14/09/1996	1.78
4country flag
Federico Vera

Defensa Lateral Derecho

28	24/03/1998	1.78
6country flag
Fabio Pereyra

Defensa Central

36	31/01/1990	1.85
21country flag
Hugo Nervo

Defensa Central

35	06/01/1991	1.83
22country flag
Daniel Zabala

Defensa Central

23	17/01/2003	1.81
25country flag
César Ibáñez

Defensa Lateral Izquierdo

27	17/06/1999	1.70
34country flag
Ignacio Campo

Defensa Lateral Derecho

21	30/03/2005	1.80
35country flag
Maximo Palazzo

Defensa Central

21	06/06/2005	1.86
Med
country flag
Santiago Luján

Volante Derecho

24	23/01/2002	1.73
5country flag
Rodrigo Fernández Cedrés

Centrocampista defensivo

30	03/01/1996	1.74
8country flag
Leonardo Gil

Mediocampista Central

35	31/05/1991	1.76
10country flag
Oscar Romero

Mediocampista Ofensivo

34	04/07/1992	1.76
11country flag
Thaiel Peralta

Mediocampista Ofensivo

18	21/09/2008	1.72
15country flag
Facundo Waller

Volante Izquierdo

29	09/04/1997	1.74
19country flag
Leandro Lescano

Defensa Lateral Izquierdo

23	03/03/2003	1.72
20country flag
Emmanuel Ojeda

Centrocampista defensivo

28	05/11/1997	1.80
41country flag
Lautaro Mora

Centrocampista defensivo

21	25/02/2005	1.80
52country flag
Facundo Kalinger

Volante Derecho

21	30/01/2005	1.76
Del
7country flag
Oscar Cortés

Delantero Izquierdo

22	03/12/2003	1.78
9country flag
Jordy Caicedo

Centro Delantero

28	18/11/1997	1.86
17country flag
Juan Bisanz

Delantero Derecho

25	28/08/2001	1.80
23country flag
Ignacio Pussetto

Centro Delantero

30	21/12/1995	1.80
33country flag
Bruno Barticciotto

Centro Delantero

25	07/05/2001	1.78
49country flag
Tomás Uribe

Delantero Derecho

19	27/06/2007	1.74
"""

RIVER_EDAD = r"""
Arq
33country flag
Ezequiel Centurión

Arquero

29	20/05/1997	1.84
41country flag
Santiago Beltrán

Arquero

21	04/10/2004	1.91
Def
2country flag
Tobías Ramirez

Defensa Central

19	11/11/2006	1.85
3country flag
Francisco Ortega

Defensa Lateral Izquierdo

27	19/03/1999	1.77
5country flag
Juan Carlos Portillo

Defensa Central

26	18/05/2000	1.82
13country flag
Lautaro Rivero

Defensa Central

22	01/11/2003	1.85
20country flag
Giovanni González

Defensa Lateral Derecho

32	20/09/1994	1.73
21country flag
Marcos Acuña

Defensa Lateral Izquierdo

34	28/10/1991	1.72
28country flag
Lucas Martínez Quarta

Defensa Central

30	10/05/1996	1.83
29country flag
Gonzalo Montiel

Defensa Lateral Derecho

29	01/01/1997	1.75
30country flag
Nicolás Otamendi

Defensa Central

38	12/02/1988	1.82
31country flag
Facundo Gonzalez

Defensa Central

20	03/04/2006	1.80
Med
6country flag
Anibal Moreno

Centrocampista defensivo

27	13/05/1999	1.77
8country flag
Mauro Arambarri

Mediocampista Central

30	30/09/1995	1.75
15country flag
Fausto Vera

Centrocampista defensivo

26	26/03/2000	1.80
23country flag
Thiago Almada

Mediocampista Ofensivo

25	26/04/2001	1.71
24country flag
Juan Cruz Meza

Mediocampista Ofensivo

18	14/03/2008	1.83
26country flag
Tomás Galván

Mediocampista Ofensivo

26	11/04/2000	1.72
44country flag
Lucas Silva

Centrocampista defensivo

19	26/02/2007	1.79
50country flag
Tobias Andrada

Mediocampista Central

19	02/02/2007	1.79
Del
9country flag
Sebastián Driussi

Centro Delantero

30	09/02/1996	1.79
10country flag
Angel Correa

Segundo Delantero

31	09/03/1995	1.71
18country flag
Lucas Beltrán

Centro Delantero

25	29/03/2001	1.76
19country flag
Rafael Borré

Centro Delantero

31	15/09/1995	1.74
25country flag
Lautaro Pereyra

Mediocampista Central

18	28/03/2008	1.76
32country flag
Agustín Ruberto

Centro Delantero

20	14/01/2006	1.83
"""

SARMIENTO_EDAD = r"""
Arq
1country flag
Ivan Arboleda

Arquero

30	21/04/1996	1.85
12country flag
Thyago Ayala

Arquero

25	07/09/2001	1.88
Def
2country flag
Juan Manuel Insaurralde

Defensa Central

41	03/10/1984	1.87
3country flag
Lucas Suarez

Defensa Central

31	17/03/1995	1.84
4country flag
Juan Manuel Cabrera

Defensa Lateral Derecho

26	10/03/2000	1.80
6country flag
Gaston Arturia

Defensa Central

26	29/10/1999	1.83
17country flag
Jeremias Vallejos

Defensa Lateral Derecho

23	14/04/2003	1.75
20country flag
Ulises Giménez

Defensa Central

20	01/01/2006	1.85
29country flag
Thiago Santamaria

Defensa Lateral Derecho

23	04/04/2003	1.75
33country flag
Gabriel Díaz

Defensa Lateral Izquierdo

26	19/04/2000	1.75
34country flag
Agustin Seyral

Defensa Central

21	31/01/2005	1.88
39country flag
Joel Godoy

Defensa Lateral Izquierdo

21	20/02/2005	1.85
44country flag
Renzo Orihuela

Defensa Central

25	04/04/2001	1.84
77country flag
Nicolás Pasquini

Defensa Lateral Izquierdo

35	02/01/1991	1.77
Med
5country flag
Manuel Garcia

Centrocampista defensivo

27	11/06/1999	1.80
8country flag
Santiago Salle

Volante Derecho

22	04/06/2004	1.85
14country flag
Mauricio Martínez

Centrocampista defensivo

33	20/02/1993	1.86
15country flag
Cristian Zabala

Mediocampista Central

28	04/03/1998	1.87
17country flag
Agustin Nadruz

Centrocampista defensivo

30	29/06/1996	1.83
18country flag
Osmar Giménez

Mediocampista Ofensivo

19	25/03/2007	1.75
21country flag
Julian Mavilla

Mediocampista Ofensivo

26	27/04/2000	1.80
23country flag
Elián Giménez

Centrocampista defensivo

22	23/03/2004	1.75
25country flag
Carlos Villalba

Centrocampista defensivo

28	19/07/1998	1.75
Del
7country flag
Pablo Magnin

Centro Delantero

36	25/04/1990	1.76
9country flag
Diego Churín

Centro Delantero

36	01/12/1989	1.87
10country flag
Jhon Renteria

Delantero Derecho

20	24/10/2005	1.80
19country flag
Julián Contrera

Delantero Derecho

23	10/05/2003	1.67
22country flag
Gastón González

Delantero Izquierdo

25	27/06/2001	1.83
24country flag
Jonathan Herrera

Centro Delantero

35	16/09/1991	1.75
26country flag
Yair Arismendi

Delantero Izquierdo

28	05/04/1998	1.75
27country flag
Junior Marabel

Centro Delantero

28	26/03/1998	1.86
40country flag
Brandon Márquez

Centro Delantero

21	22/02/2005	1.84
"""

ATLETICO_TUCUMAN_EDAD = r"""
Arq
1country flag
Luis Ingolotti

Arquero

26	14/01/2000	1.85
12country flag
Patricio Albornoz

Arquero

26	04/04/2000	1.93
25country flag
Tomás Durso

Arquero

27	26/02/1999	1.85
Def
2country flag
Ramiro Paunero

Defensa Lateral Izquierdo

21	14/03/2005	1.76
3country flag
Maximiliano Villa

Defensa Lateral Derecho

29	03/03/1997	1.84
6country flag
Gianluca Ferrari

Defensa Central

29	30/06/1997	1.81
16country flag
Moisés Brandán

Defensa Lateral Derecho

26	26/08/2000	1.82
17country flag
Juan Gabriel Rodriguez

Defensa Central

32	28/02/1994	1.88
20country flag
Gastón Suso

Defensa Central

35	12/03/1991	1.90
21country flag
Ignacio Galván

Defensa Lateral Izquierdo

24	06/09/2002	1.81
24country flag
Leonel Di Placido

Defensa Lateral Derecho

32	28/01/1994	1.76
26country flag
Clever Ferreira

Defensa Central

23	20/02/2003	1.85
32country flag
Juan Infante

Defensa Lateral Izquierdo

30	07/01/1996	1.77
36country flag
Luciano Vallejo

Defensa Central

22	29/05/2004	1.81
Med
5country flag
Julián Fernández

Centrocampista defensivo

31	22/03/1995	1.73
7country flag
Martín Benítez

Mediocampista Ofensivo

32	17/06/1994	1.75
8country flag
Ezequiel Ham

Mediocampista Central

32	10/03/1994	1.73
11country flag
Renzo Tesuri

Volante Derecho

30	07/06/1996	1.70
19country flag
Leonel Vega

Centrocampista defensivo

22	08/01/2004	1.76
28country flag
Gabriel Compagnucci

Volante Derecho

35	29/08/1991	1.79
31country flag
Lautaro Godoy

Mediocampista Ofensivo

23	15/03/2003	1.69
37country flag
Ezequiel Godoy

Mediocampista Central

22	09/10/2003	1.72
45country flag
Kevin Ortíz

Centrocampista defensivo

26	18/09/2000	1.70
Del
9country flag
Leandro Diaz

Centro Delantero

34	06/06/1992	1.84
10country flag
Franco Nicola

Delantero Izquierdo

24	18/04/2002	1.78
14country flag
Alexis Canelo

Centro Delantero

34	03/02/1992	1.78
18country flag
Ramiro Ruiz

Centro Delantero

26	21/03/2000	1.85
22country flag
Facundo Pimienta

Delantero Derecho

23	17/07/2003	1.63
23country flag
Nicolás Laméndola

Delantero Derecho

27	12/12/1998	1.78
30country flag
Manuel Brondo

Centro Delantero

24	25/02/2002	1.78
35country flag
Gabriel Abeldaño

Centro Delantero

21	09/04/2005	1.78
"""

TIGRE_EDAD = r"""
Arq
12country flag
Felipe Zenobio

Arquero

26	22/05/2000	1.83
26country flag
Lautaro Morales

Arquero

26	16/12/1999	1.87
Def
2country flag
Joaquin Laso

Defensa Central

36	04/07/1990	1.85
3country flag
Nahuel Banegas

Defensa Lateral Izquierdo

29	06/10/1996	1.77
4country flag
Valentin Moreno

Defensa Lateral Derecho

23	19/02/2003	1.73
8country flag
Martín Garay

Defensa Lateral Derecho

27	12/06/1999	1.67
15country flag
Ángelo Marchese

Defensa Lateral Izquierdo

22	02/08/2004	1.73
17country flag
Guillermo Soto

Defensa Lateral Derecho

32	19/01/1994	1.75
20country flag
Alan Barrionuevo

Defensa Central

29	02/01/1997	1.88
23country flag
Gonzalo Requena

Defensa Central

23	04/03/2003	1.85
24country flag
Federico Alvarez

Defensa Lateral Izquierdo

32	07/08/1994	1.83
32country flag
Juan Villalba

Defensa Lateral Izquierdo

20	15/03/2006	1.73
38country flag
Tomás Fernández

Defensa Central

22	07/01/2004	1.81
40country flag
Luciano Minniti

Defensa Lateral Derecho

20	23/09/2005	1.80
42country flag
Ramón Arias

Defensa Central

34	27/07/1992	1.81
Med
5country flag
Bruno Leyes

Centrocampista defensivo

24	30/10/2001	1.73
7country flag
Simón Rivero

Mediocampista Central

23	16/04/2003	1.72
10country flag
Jabes Saralegui

Mediocampista Central

23	12/04/2003	1.81
11country flag
Tiago Serrago

Mediocampista Ofensivo

22	05/02/2004	1.75
16country flag
Nicolás Dubersarsky

Mediocampista Central

21	21/12/2004	1.88
21country flag
Sebastián Medina

Volante Izquierdo

26	15/03/2000	1.77
27country flag
Santiago González

Mediocampista Central

23	03/05/2003	1.82
28country flag
Gonzalo Martínez

Mediocampista Ofensivo

33	13/06/1993	1.72
Del
country flag
Jerónimo Domina

Centro Delantero

20	17/10/2005	1.74
18country flag
Manuel Fernandez

Delantero Derecho

21	08/10/2004	1.83
19country flag
Alfio Oviedo

Centro Delantero

30	18/12/1995	1.81
22country flag
Santiago Lopéz

Delantero Izquierdo

20	09/02/2006	1.70
25country flag
Ian Subiabre

Delantero Derecho

19	01/01/2007	1.74
29country flag
Ignacio Russo

Centro Delantero

25	13/12/2000	1.75
33country flag
Mauro Méndez

Centro Delantero

27	17/01/1999	1.76
"""

BARRACAS_CENTRAL_EDAD = r"""
Arq
1country flag
Juan Espinola

Arquero

31	02/11/1994	1.85
30country flag
Marcelo Miño

Arquero

29	21/08/1997	1.86
38country flag
Juan Pablo Insúa

Arquero

21	04/01/2005	1.88
Def
2country flag
Nicolas Capraro

Defensa Central

28	03/03/1998	1.84
4country flag
Damián Martínez

Defensa Lateral Derecho

36	31/01/1990	1.77
6country flag
Rodrigo Insúa

Defensa Lateral Izquierdo

28	16/12/1997	1.81
13country flag
Rafael Barrios

Defensa Lateral Derecho

33	23/05/1993	1.78
14country flag
Kevin Jappert

Defensa Central

22	25/02/2004	1.89
15country flag
Yonatthan Rak

Defensa Central

33	18/08/1993	1.88
17country flag
Elias Pereyra

Defensa Lateral Izquierdo

27	15/02/1999	1.75
31country flag
Nicolás Demartini

Defensa Central

26	04/11/1999	1.79
32country flag
Fernando Tobio

Defensa Central

36	18/10/1989	1.86
37country flag
Gaston Campi

Defensa Central

35	06/04/1991	1.93
Med
5country flag
Dardo Miloc

Centrocampista defensivo

35	16/10/1990	1.77
8country flag
Tomás Porra

Mediocampista Ofensivo

22	09/01/2004	1.73
10country flag
Iván Tapia

Mediocampista Ofensivo

27	23/11/1998	1.76
16country flag
Ivan Guaraz

Mediocampista Central

21	11/03/2005	1.76
18country flag
Manuel Duarte

Mediocampista Ofensivo

25	23/08/2001	1.71
19country flag
Carlos Arce

Centrocampista defensivo

36	16/09/1990	1.69
24country flag
Enzo Taborda

Delantero Derecho

21	20/05/2005	1.67
25country flag
Yeison Gordillo

Centrocampista defensivo

34	25/06/1992	1.76
28country flag
Rodrigo Bogarín

Mediocampista Ofensivo

29	24/05/1997	1.82
33country flag
Gonzalo Maroni

Mediocampista Ofensivo

27	18/03/1999	1.70
35country flag
Esteban Rolón

Centrocampista defensivo

31	25/03/1995	1.78
79country flag
Maximiliano Puig

Mediocampista Central

26	18/09/2000	1.79
Del
7country flag
Juan Barbieri

Centro Delantero

30	17/09/1996	1.76
9country flag
Gonzalo Morales

Centro Delantero

23	04/03/2003	1.78
11country flag
Norberto Briasco

Delantero Derecho

30	29/02/1996	1.86
20country flag
Jhonatan Candia

Centro Delantero

31	15/03/1995	1.77
21country flag
Lucas Gamba

Centro Delantero

39	24/06/1987	1.65
23country flag
Wilfredo Rivera

Centro Delantero

22	14/10/2003	1.68
34country flag
Nicolas Orsini

Centro Delantero

32	12/09/1994	1.87
36country flag
Tomás Lavezzi

Mediocampista Ofensivo

21	10/05/2005	1.67
77country flag
Facundo Bruera

Centro Delantero

27	23/09/1998	1.94
"""

BANFIELD_EDAD = r"""
Arq
25country flag
Gino Santilli

Arquero

24	26/10/2001	1.91
31country flag
Joaquín Molina

Arquero

22	07/06/2004	1.80
50country flag
Diego Rodríguez

Arquero

37	25/06/1989	1.84
Def
country flag
Nehuen Paz

Defensa Central

33	28/04/1993	1.92
4country flag
Juan Luis Alfaro

Defensa Lateral Derecho

26	16/10/1999	1.77
6country flag
Nicolás Meriano

Defensa Central

25	09/11/2000	1.90
13country flag
Brandon Oviedo

Defensa Central

21	25/01/2005	1.83
19country flag
Lautaro Cano

Defensa Lateral Izquierdo

24	22/08/2002	1.70
27country flag
Ignacio Abraham

Defensa Lateral Izquierdo

28	12/01/1998	1.74
29country flag
Juan Iribarren

Defensa Lateral Derecho

23	22/01/2003	1.74
34country flag
Santiago Daniele

Defensa Central

20	22/11/2005	1.83
37country flag
Renzo Malanca

Defensa Central

23	06/05/2003	1.85
Med
country flag
Manuel Arteaga

Mediocampista Ofensivo

27	26/02/1999	1.67
8country flag
Lautaro Ríos

Centrocampista defensivo

25	09/10/2000	1.82
10country flag
Lautaro Gómez

Mediocampista Ofensivo

23	08/08/2003	1.70
11country flag
Favio Alvarez

Mediocampista Ofensivo

33	23/01/1993	1.84
15country flag
Santiago Esquivel

Mediocampista Central

22	02/01/2004	1.75
18country flag
Federico Medina

Delantero Derecho

22	16/02/2004	1.65
20country flag
Tomas Adoryan

Volante Derecho

25	22/09/2001	1.77
21country flag
Lautaro Villegas

Mediocampista Central

22	30/12/2003	1.78
23country flag
Lucas Palavecino

Mediocampista Central

22	18/10/2003	1.74
24country flag
Santiago López García

Volante Derecho

28	04/12/1997	1.80
33country flag
Neyder Moreno

Mediocampista Ofensivo

29	09/02/1997	1.75
35country flag
Ignacio Pais

Mediocampista Central

26	30/05/2000	1.75
Del
country flag
Adrián Balboa

Centro Delantero

32	19/01/1994	1.85
7country flag
Lisandro Piñero

Delantero Izquierdo

19	15/07/2007	1.69
22country flag
Alexander Machado

Centro Delantero

24	28/05/2002	1.81
28country flag
Matías Hernández

Centro Delantero

21	06/01/2005	1.78
30country flag
Federico Anselmo

Centro Delantero

32	11/06/1994	1.86
40country flag
David Zalazar

Delantero Izquierdo

24	09/05/2002	1.77
77country flag
Thomas Rodríguez

Delantero Derecho

30	05/04/1996	1.84
"""

ALDOSIVI_EDAD = r"""
Arq
17country flag
Sebastián Moyano

Arquero

36	26/08/1990	1.88
23country flag
Ignacio Chicco

Arquero

30	30/06/1996	1.84
42country flag
Lucas Acosta

Arquero

31	12/03/1995	1.87
Def
2country flag
Leonardo Sigali

Defensa Central

39	29/05/1987	1.82
4country flag
Rodrigo Gonzalez

Defensa Lateral Derecho

26	14/04/2000	1.75
13country flag
Braian Cufré

Defensa Lateral Izquierdo

29	15/12/1996	1.79
14country flag
Elias López

Defensa Lateral Derecho

26	08/07/2000	1.78
17country flag
Federico Laurelli

Defensa Central

22	10/07/2004	1.87
18country flag
Lucas Rodríguez

Defensa Lateral Izquierdo

32	27/09/1993	1.68
25country flag
Néstor Breitenbruch

Defensa Central

31	13/09/1995	1.83
28country flag
Santiago Moya

Defensa Central

23	13/06/2003	1.87
32country flag
Joaquín Pombo

Defensa Central

25	18/03/2001	1.91
33country flag
Nicolás Zalazar

Defensa Central

29	29/01/1997	1.85
Med
5country flag
Nicolas Linares

Centrocampista defensivo

30	06/03/1996	1.75
5country flag
Roberto Bochi

Centrocampista defensivo

39	06/07/1987	1.75
8country flag
Martín García

Mediocampista Central

21	06/08/2005	1.82
10country flag
Nico Gaitán

Mediocampista Ofensivo

38	23/02/1988	1.74
13country flag
Federico Gino

Mediocampista Central

33	26/02/1993	1.76
15country flag
Francisco Perruzzi

Mediocampista Central

25	09/02/2001	1.77
19country flag
Lucas Castro

Mediocampista Ofensivo

37	09/04/1989	1.82
80country flag
Lautaro Chávez

Mediocampista Ofensivo

25	17/01/2001	1.75
Del
7country flag
Natanael Guzmán

Delantero Derecho

27	11/08/1999	1.71
9country flag
Nicolás Cordero

Centro Delantero

27	11/04/1999	1.85
11country flag
Agustín Palavecino

Delantero Izquierdo

23	09/03/2003	1.85
16country flag
Bautista Dadín

Centro Delantero

20	20/05/2006	1.79
18country flag
Andrés Chávez

Centro Delantero

35	21/03/1991	1.84
21country flag
Matías Godoy

Delantero Izquierdo

24	10/01/2002	1.76
22country flag
Alan Sosa

Delantero Izquierdo

23	05/05/2003	1.80
27country flag
Tomás Fernández

Delantero Derecho

28	11/02/1998	1.76
29country flag
Andres Vombergar

Centro Delantero

31	20/11/1994	1.88
"""

RACING_EDAD = r"""
Arq
1country flag
Francisco Gomez

Arquero

22	06/04/2004	1.87
25country flag
Facundo Cambeses

Arquero

29	09/04/1997	1.86
30country flag
Matías Tagliamonte

Arquero

28	19/02/1998	1.93
Def
2country flag
Matías Pérez

Defensa Central

27	03/03/1999	1.81
3country flag
Marco Di Cesare

Defensa Central

24	30/01/2002	1.86
4country flag
Ezequiel Cannavo

Defensa Lateral Derecho

24	12/06/2002	1.80
6country flag
Marcos Rojo

Defensa Central

36	20/03/1990	1.86
14country flag
Juan Barinaga

Defensa Lateral Derecho

25	10/10/2000	1.76
18country flag
Alfonso Espino

Defensa Lateral Izquierdo

34	05/01/1992	1.72
23country flag
Nazareno Colombo

Defensa Central

27	20/03/1999	1.82
38country flag
Mateo Martínez

Defensa Central

18	27/04/2008	1.85
43country flag
Gonzalo Escudero

Defensa Central

19	01/04/2007	1.87
Med
5country flag
Matias Kranevitter

Centrocampista defensivo

33	21/05/1993	1.79
8country flag
Alan Forneris

Centrocampista defensivo

21	28/01/2005	1.84
10country flag
Matko Miljevic

Mediocampista Ofensivo

25	09/05/2001	1.76
11country flag
Matias Zaracho

Mediocampista Ofensivo

28	10/03/1998	1.71
16country flag
Ulises Ortegoza

Centrocampista defensivo

29	19/04/1997	1.80
19country flag
Ignacio Rodríguez

Volante Izquierdo

24	22/02/2002	1.76
20country flag
Gastón Lodico

Mediocampista Central

28	28/05/1998	1.73
21country flag
Valentín Carboni

Mediocampista Ofensivo

21	05/03/2005	1.85
24country flag
Adrian Fernandez

Mediocampista Ofensivo

25	20/05/2001	1.83
33country flag
Leonel Perez

Centrocampista defensivo

22	09/08/2004	1.86
46country flag
Alejandro Tello

Mediocampista Ofensivo

18	08/02/2008	1.84
Del
7country flag
Duván Vergara

Delantero Izquierdo

30	09/09/1996	1.77
9country flag
Adrian Martinez

Centro Delantero

34	07/07/1992	1.76
17country flag
Tomas Conechny

Delantero Izquierdo

28	30/03/1998	1.76
22country flag
Elias Torres

Centro Delantero

25	02/03/2001	1.86
27country flag
Leandro Córdoba

Delantero Derecho

21	12/05/2005	1.72
32country flag
Lautaro Díaz

Centro Delantero

28	21/05/1998	1.81
"""

ESTUDIANTES_RIO_CUARTO_EDAD = r"""
Arq
1country flag
Lucas Bruera

Arquero

28	19/10/1997	1.88
12country flag
Francisco Gualtieri

Arquero

23	17/03/2003	1.84
43country flag
Agustín Lastra

Arquero

25	02/01/2001	1.93
Def
country flag
Lucas Baños

Defensa Central

21	09/05/2005	1.92
2country flag
Gonzalo Maffini

Defensa Central

33	17/01/1993	1.91
4country flag
Valentin Fenoglio

Defensa Lateral Derecho

22	26/09/2003	1.70
6country flag
Juan Antonini

Defensa Central

27	04/03/1999	1.87
14country flag
Gonzalo Gonzalez

Defensa Lateral Derecho

23	15/04/2003	1.81
21country flag
Matias Ruiz Diaz

Defensa Lateral Derecho

30	09/09/1996	1.79
23country flag
Fernando Rodríguez

Defensa Lateral Izquierdo

25	05/10/2000	1.82
28country flag
Facundo Cobos

Defensa Lateral Izquierdo

33	19/02/1993	1.78
29country flag
Agustin Quiroga

Defensa Central

24	06/04/2002	1.79
30country flag
Sergio Ojeda

Defensa Central

34	04/01/1992	1.83
31country flag
Matías Valenti

Defensa Central

24	03/09/2002	1.84
45country flag
Raúl Lozano

Defensa Lateral Derecho

29	02/09/1997	1.79
Med
5country flag
Alejandro Cabrera

Centrocampista defensivo

33	30/09/1992	1.82
8country flag
Siro Rosane

Centrocampista defensivo

26	07/06/2000	1.79
10country flag
Tomas Gonzalez

Mediocampista Ofensivo

27	01/11/1998	1.81
17country flag
Gabriel Alanís

Volante Izquierdo

32	16/03/1994	1.86
19country flag
Nicolás Talpone

Volante Derecho

30	09/04/1996	1.65
40country flag
Francesco Lo Celso

Mediocampista Ofensivo

26	05/03/2000	1.75
Del
7country flag
Lucas González

Centro Delantero

29	27/07/1997	1.85
9country flag
Javier Ferreira

Centro Delantero

34	15/02/1992	1.85
11country flag
Martín Garnerone

Centro Delantero

27	28/09/1998	1.77
16country flag
Yeison Moreno

Centro Delantero

29	08/04/1997	1.88
22country flag
Mauro Valiente

Delantero Izquierdo

26	26/01/2000	1.79
27country flag
Juan Garro

Delantero Derecho

33	24/11/1992	1.79
29country flag
Mauro Molina

Centro Delantero

27	29/07/1999	1.83
32country flag
Mateo Bajamich

Centro Delantero

27	03/08/1999	1.78
50country flag
Ramón Ábila

Centro Delantero

36	14/10/1989	1.77
77country flag
Ibrahim Hesar

Delantero Izquierdo

32	15/11/1993	1.83
99country flag
Juan Chalá

Delantero Derecho

22	04/03/2004	1.86
"""

PLANTELES = [
    (
        "San Lorenzo",
        SAN_LORENZO,
        {
            "Danilo Arboleda": "Colombia",
            "Mathías De Ritis": "Uruguay",
            "Guzman Corujo": "Uruguay",
            "Emiliano Amor": "Siria",
            "Diego Herazo": "Colombia",
        },
        None,
    ),
    (
        "Boca Juniors",
        BOCA_EDAD,
        {"Leandro Brey": "Argentina"},  # en BOCA_NACIONALIDAD aparece como "Brey", no matchea por nombre
        BOCA_NACIONALIDAD,
    ),
    ("Instituto", INSTITUTO_EDAD, None, None),  # pedido explícito: todos Argentina por ahora
    (
        "Vélez Sársfield",
        VELEZ_EDAD,
        {"Claudio Baeza": "Chile", "Diego Valdes": "Chile"},  # los demás quedan en Argentina
        None,
    ),
    ("Defensa y Justicia", DEFENSA_Y_JUSTICIA_EDAD, None, None),
    ("Gimnasia (Mendoza)", GIMNASIA_MENDOZA_EDAD, None, None),  # club nuevo: no estaba en la Liga 2024
    (
        "Independiente",
        INDEPENDIENTE_EDAD,
        {"Iván Morales": "Chile"},
        None,
    ),
    (
        "Lanús",
        LANUS_EDAD,
        {"Matias Sepúlveda": "Chile"},
        None,
    ),
    (
        "Newell's Old Boys",
        NEWELLS_EDAD,
        {"Gabriel Arias": "Chile", "Saúl Salcedo": "Paraguay", "Ignacio Ramírez": "Uruguay"},
        None,
    ),
    (
        "Unión",
        UNION_EDAD,
        {"Marcelo Estigarribia": "Paraguay"},
        None,
    ),
    (
        "Estudiantes",
        ESTUDIANTES_EDAD,
        {
            "Fernando Muslera": "Uruguay",
            "Santiago Arzamendia": "Paraguay",
            "Gabriel Neves": "Uruguay",
            "Edwuin Cetré": "Colombia",
        },
        None,
    ),
    (
        "Deportivo Riestra",
        DEPORTIVO_RIESTRA_EDAD,
        {"Yeison Murillo": "Colombia", "Marino Arzamendia": "Paraguay"},
        None,
    ),
    (
        "Platense",
        PLATENSE_EDAD,
        {"Juan Carlos Gauto": "Paraguay"},
        None,
    ),
    (
        "Talleres",
        TALLERES_EDAD,
        {"Rick": "Brasil", "Diego Valoyes": "Colombia"},
        None,
    ),
    (
        "Central Córdoba",
        CENTRAL_CORDOBA_EDAD,
        {"Michael Santos": "Uruguay", "Felipe Aguilar": "Colombia"},
        None,
    ),
    (
        "Argentinos Juniors",
        ARGENTINOS_JUNIORS_EDAD,
        {
            "Brayan Cortés": "Chile",
            "Ryoga Kida": "Japón",
            "Gabriel Florentín": "Paraguay",
            # "Claudio Bravo" acá es un lateral de 29 años (n. 1997): tocayo del
            # arquero chileno famoso (n. 1983). Se deja como Argentina a propósito.
        },
        None,
    ),
    (
        "Rosario Central",
        ROSARIO_CENTRAL_EDAD,
        {"Vicente Pizarro": "Chile", "Jáminton Campaz": "Colombia"},
        None,
    ),
    (
        "Independiente Rivadavia",
        INDEPENDIENTE_RIVADAVIA_EDAD,
        {
            "Álex Arce": "Paraguay",
            "Jose Florentín": "Paraguay",
            # "Luis Díaz" acá tiene 22 años y juega en un club chico: no es el
            # colombiano de Liverpool. Se deja como Argentina a propósito.
        },
        None,
    ),
    (
        "Gimnasia y Esgrima La Plata",
        GIMNASIA_LP_EDAD,
        {"Nelson Insfrán": "Paraguay", "Harlen Castillo": "Colombia"},
        None,
    ),
    (
        "Belgrano",
        BELGRANO_EDAD,
        {"Ramiro Hernandes": "Brasil"},  # apellido con "s": grafía portuguesa de "Hernández"
        None,
    ),
    ("Huracán", HURACAN_EDAD, None, None),
    (
        "River Plate",
        RIVER_EDAD,
        {"Rafael Borré": "Colombia", "Giovanni González": "Uruguay"},
        None,
    ),
    (
        "Sarmiento",
        SARMIENTO_EDAD,
        {"Jhon Renteria": "Colombia"},
        None,
    ),
    ("Atlético Tucumán", ATLETICO_TUCUMAN_EDAD, None, None),  # ninguno con señal confiable
    ("Tigre", TIGRE_EDAD, None, None),  # ninguno con señal confiable
    (
        "Barracas Central",
        BARRACAS_CENTRAL_EDAD,
        {"Yeison Gordillo": "Colombia", "Jhonatan Candia": "Colombia"},
        None,
    ),
    (
        "Banfield",
        BANFIELD_EDAD,
        {"Neyder Moreno": "Colombia"},
        None,
    ),
    (
        "Aldosivi",  # club nuevo: no estaba en la Liga 2024
        ALDOSIVI_EDAD,
        {"Andres Vombergar": "Eslovenia"},  # doble nacional arg.-esloveno, juega para Eslovenia
        None,
    ),
    (
        "Racing Club",
        RACING_EDAD,
        {
            "Duván Vergara": "Colombia",
            "Alfonso Espino": "Uruguay",
            "Matko Miljevic": "Croacia",  # posible doble nacional, mismo criterio que Vombergar
        },
        None,
    ),
    (
        "Estudiantes de Río Cuarto",  # club nuevo: no estaba en la Liga 2024
        ESTUDIANTES_RIO_CUARTO_EDAD,
        {"Yeison Moreno": "Colombia"},
        None,
    ),
]


def main() -> None:
    if not SUPABASE_URL or not SUPABASE_KEY:
        print("❌ Faltan SUPABASE_URL / SUPABASE_SERVICE_ROLE_KEY en el .env de la raíz.")
        return
    for club, texto_edad, nacionalidades_extra, texto_nacionalidad in PLANTELES:
        procesar_club(club, texto_edad, nacionalidades_extra, texto_nacionalidad)
    print("\n✅ Listo.")


if __name__ == "__main__":
    main()
