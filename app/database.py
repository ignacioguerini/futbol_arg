from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

# SQLite guarda todo en un archivo local: futbol.db
DATABASE_URL = "sqlite:///./futbol.db"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}  # necesario para SQLite con FastAPI
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


# Dependencia reutilizable: abre y cierra la sesión por cada request
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()