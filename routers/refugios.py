"""
Router de Refugios - Refugio de Mascotas.

Endpoints (GA6-AA2-EV02):
    - GET    /refugios       Público -> 200
    - GET    /refugios/{id}  Público -> 200, 404
    - POST   /refugios       Admin   -> 201, 400, 401, 403
    - PUT    /refugios/{id}  Admin   -> 200, 400, 401, 403, 404
    - DELETE /refugios/{id}  Admin   -> 200, 401, 403, 404
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from deps import require_admin
from models import Animal, Refugio
import schemas

router = APIRouter(prefix="/refugios", tags=["Refugios"])


def _obtener_o_404(db: Session, refugio_id: int) -> Refugio:
    """Busca un refugio por ID o lanza 404."""
    refugio = db.query(Refugio).filter(Refugio.id == refugio_id).first()
    if refugio is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Refugio no encontrado",
        )
    return refugio


# --- LISTAR (Público) ---
@router.get("", response_model=list[schemas.RefugioRespuesta])
def listar_refugios(db: Session = Depends(get_db)):
    return db.query(Refugio).all()


# --- OBTENER POR ID (Público) ---
@router.get("/{refugio_id}", response_model=schemas.RefugioRespuesta)
def obtener_refugio(refugio_id: int, db: Session = Depends(get_db)):
    return _obtener_o_404(db, refugio_id)


# --- CREAR (Admin) ---
@router.post(
    "",
    status_code=201,
    response_model=schemas.RefugioRespuesta,
    dependencies=[Depends(require_admin)],
)
def crear_refugio(datos: schemas.RefugioCrear, db: Session = Depends(get_db)):
    # Validar nombre único (400)
    existe = (
        db.query(Refugio).filter(Refugio.nombre == datos.nombre).first()
    )
    if existe is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ya existe un refugio con ese nombre",
        )

    nuevo = Refugio(**datos.model_dump())
    db.add(nuevo)
    db.commit()
    db.refresh(nuevo)
    return nuevo


# --- ACTUALIZAR (Admin) ---
@router.put(
    "/{refugio_id}",
    response_model=schemas.RefugioRespuesta,
    dependencies=[Depends(require_admin)],
)
def actualizar_refugio(
    refugio_id: int, datos: schemas.RefugioCrear, db: Session = Depends(get_db)
):
    refugio = _obtener_o_404(db, refugio_id)

    duplicado = (
        db.query(Refugio)
        .filter(Refugio.nombre == datos.nombre, Refugio.id != refugio_id)
        .first()
    )
    if duplicado is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ya existe otro refugio con ese nombre",
        )

    for campo, valor in datos.model_dump().items():
        setattr(refugio, campo, valor)
    db.commit()
    db.refresh(refugio)
    return refugio


# --- ELIMINAR (Admin) ---
@router.delete("/{refugio_id}", dependencies=[Depends(require_admin)])
def eliminar_refugio(refugio_id: int, db: Session = Depends(get_db)):
    refugio = _obtener_o_404(db, refugio_id)

    # Regla de negocio: no eliminar refugios con animales albergados (400)
    if db.query(Animal).filter(Animal.refugio_id == refugio_id).count() > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se puede eliminar el refugio porque tiene animales asociados",
        )

    db.delete(refugio)
    db.commit()
    return {"mensaje": "Refugio eliminado", "refugio": refugio.nombre}