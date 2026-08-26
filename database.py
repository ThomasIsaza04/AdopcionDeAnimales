"""
Configuración de la base de datos SQLite con SQLAlchemy.

- engine: motor de conexión (archivo refugio.db en la raíz del proyecto).
- SessionLocal: fábrica de sesiones para interactuar con la BD.
- Base: clase base de la cual heredan todos los modelos ORM.
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# URL de conexión a SQLite (se crea el archivo refugio.db automáticamente)
DATABASE_URL = "sqlite:///./refugio.db"

# check_same_thread=False es necesario para usar SQLite con FastAPI (hilos)
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """Dependencia de FastAPI: entrega una sesión de BD por petición
    y garantiza que se cierre al terminar."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()