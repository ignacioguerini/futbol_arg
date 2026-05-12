from app.database import SessionLocal, engine, Base
from app.models import Player, Position, Club
import app.models  # noqa: F401


def seed_players():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    if db.query(Player).first():
        print("Ya hay jugadores cargados. Saltando seed.")
        db.close()
        return

    jugadores = [
        Player(
            name="Leandro Brey",
            nationality="Argentina",
            age=23,
            position=Position.ARQUERO,
            club=Club.BOCA_JUNIORS,
            bio="",
        ),
        Player(
            name="Javier García",
            nationality="Argentina",
            age=39,
            position=Position.ARQUERO,
            club=Club.BOCA_JUNIORS,
            bio="",
        ),
        Player(
            name="Agustín Marchesín",
            nationality="Argentina",
            age=38,
            position=Position.ARQUERO,
            club=Club.BOCA_JUNIORS,
            bio="",
        ),
        Player(
            name="Agustín Heredia",
            nationality="Argentina",
            age=28,
            position=Position.DEFENSOR_CENTRAL,
            club=Club.BOCA_JUNIORS,
            bio="",
        ),
        Player(
            name="Walter Molas",
            nationality="Paraguay",
            age=21,
            position=Position.DEFENSOR_CENTRAL,
            club=Club.BOCA_JUNIORS,
            bio="",
        ),
        Player(
            name="Marcelo Weigandt",
            nationality="Argentina",
            age=26,
            position=Position.LATERAL_DERECHO,
            club=Club.BOCA_JUNIORS,
            bio="",
        ),
        Player(
            name="Jorge Nicolás Figal",
            nationality="Argentina",
            age=32,
            position=Position.DEFENSOR_CENTRAL,
            club=Club.BOCA_JUNIORS,
            bio="",
        ),
        Player(
            name="Lautaro Blanco",
            nationality="Argentina",
            age=27,
            position=Position.LATERAL_IZQUIERDO,
            club=Club.BOCA_JUNIORS,
            bio="",
        ),
        Player(
            name="Juan Barinaga",
            nationality="Argentina",
            age=25,
            position=Position.LATERAL_DERECHO,
            club=Club.BOCA_JUNIORS,
            bio="",
        ),
        Player(
            name="Marco Pellegrino",
            nationality="Argentina",
            age=23,
            position=Position.DEFENSOR_CENTRAL,
            club=Club.BOCA_JUNIORS,
            bio="",
        ),
        Player(
            name="Ayrton Costa",
            nationality="Argentina",
            age=26,
            position=Position.DEFENSOR_CENTRAL,
            club=Club.BOCA_JUNIORS,
            bio="",
        ),
        Player(
            name="Lautaro Di Lollo",
            nationality="Argentina",
            age=22,
            position=Position.DEFENSOR_CENTRAL,
            club=Club.BOCA_JUNIORS,
            bio="",
        ),
        Player(
            name="Juan Ramirez",
            nationality="Argentina",
            age=32,
            position=Position.VOLANTE_IZQUIERDO,
            club=Club.BOCA_JUNIORS,
            bio="",
        ),
        Player(
            name="Tomás Aranda",
            nationality="Argentina",
            age=19,
            position=Position.MEDIOCAMPISTA_CENTRAL,
            club=Club.BOCA_JUNIORS,
            bio="",
        ),
        Player(
            name="Leandro Paredes",
            nationality="Argentina",
            age=31,
            position=Position.MEDIOCAMPISTA_DEFENSIVO,
            club=Club.BOCA_JUNIORS,
            bio="",
        ),
        Player(
            name="Williams Alarcón",
            nationality="Chile",
            age=25,
            position=Position.MEDIOCAMPISTA_CENTRAL,
            club=Club.BOCA_JUNIORS,
            bio="",
        ),
        Player(
            name="Agustín Martegani",
            nationality="Argentina",
            age=26,
            position=Position.MEDIOCAMPISTA_CENTRAL,
            club=Club.BOCA_JUNIORS,
            bio="",
        ),
        Player(
            name="Ander Herrera",
            nationality="España",
            age=36,
            position=Position.MEDIOCAMPISTA_CENTRAL,
            club=Club.BOCA_JUNIORS,
            bio="",
        ),
        Player(
            name="Kevin Zenon",
            nationality="Argentina",
            age=24,
            position=Position.MEDIOCAMPISTA_CENTRAL,
            club=Club.BOCA_JUNIORS,
            bio="",
        ),
        Player(
            name="Santiago Ascacibar",
            nationality="Argentina",
            age=29,
            position=Position.MEDIOCAMPISTA_CENTRAL,
            club=Club.BOCA_JUNIORS,
            bio="",
        ),
        Player(
            name="Malcom Braida",
            nationality="Argentina",
            age=28,
            position=Position.VOLANTE_IZQUIERDO,
            club=Club.BOCA_JUNIORS,
            bio="",
        ),
        Player(
            name="Rodrigo Battaglia",
            nationality="Argentina",
            age=34,
            position=Position.MEDIOCAMPISTA_DEFENSIVO,
            club=Club.BOCA_JUNIORS,
            bio="",
        ),
        Player(
            name="Tomás Belmonte",
            nationality="Argentina",
            age=27,
            position=Position.MEDIOCAMPISTA_CENTRAL,
            club=Club.BOCA_JUNIORS,
            bio="",
        ),
        Player(
            name="Camilo Rey",
            nationality="Argentina",
            age=20,
            position=Position.MEDIOCAMPISTA_CENTRAL,
            club=Club.BOCA_JUNIORS,
            bio="",
        ),
        Player(
            name="Milton Delgado",
            nationality="Argentina",
            age=20,
            position=Position.MEDIOCAMPISTA_DEFENSIVO,
            club=Club.BOCA_JUNIORS,
            bio="",
        ),
    ]

    db.add_all(jugadores)
    db.commit()
    print(f"{len(jugadores)} jugadores cargados correctamente.")
    db.close()


if __name__ == "__main__":
    seed_players()