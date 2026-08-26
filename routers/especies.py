"""
Router de Especies (Entidad Principal) - Refugio de Mascotas.

Endpoints (GA6-AA2-EV02):
    - GET    /especies                Público  -> 200
    - GET    /especies/{id}           Público  -> 200, 404
    - POST   /especies                Admin    -> 201, 400, 401, 403
    - PUT    /especies/{id}           Admin    -> 200, 400, 401, 403, 404
    - DELETE /especies/{id}           Admin    -> 200, 400, 401, 403, 404
             (solo si no tiene animales asociados)
    - GET    /especies/{id}/animales  Público  -> 200, 404
             (JOIN: especie con sus animales anidados)
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from deps import require_admin
from models import Animal, Especie
import schemas

router = APIRouter(prefix="/especies", tags=["Especies"])


def _obtener_o_404(db: Session, especie_id: int) -> Especie:
    """Busca una especie por ID o lanza 404."""
    especie = db.query(Especie).filter(Especie.id == especie_id).first()
    if especie is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Especie no encontrada",
        )
    return especie


# --- LISTAR (Público) ---
@router.get("", response_model=list[schemas.EspecieRespuesta])
def listar_especies(db: Session = Depends(get_db)):
    return db.query(Especie).all()


# --- OBTENER POR ID (Público) ---
@router.get("/{especie_id}", response_model=schemas.EspecieRespuesta)
def obtener_especie(especie_id: int, db: Session = Depends(get_db)):
    return _obtener_o_404(db, especie_id)


# --- CREAR (Admin) ---
@router.post(
    "",
    status_code=201,
    response_model=schemas.EspecieRespuesta,
    dependencies=[Depends(require_admin)],
)
def crear_especie(datos: schemas.EspecieCrear, db: Session = Depends(get_db)):
    # Validar nombre único (400)
    existe = (
        db.query(Especie).filter(Especie.nombre == datos.nombre).first()
    )
    if existe is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ya existe una especie con ese nombre",
        )

    nueva = Especie(nombre=datos.nombre, descripcion=datos.descripcion)
    db.add(nueva)
    db.commit()
    db.refresh(nueva)
    return nueva


# --- ACTUALIZAR (Admin) ---
@router.put(
    "/{especie_id}",
    response_model=schemas.EspecieRespuesta,
    dependencies=[Depends(require_admin)],
)
def actualizar_especie(
    especie_id: int, datos: schemas.EspecieCrear, db: Session = Depends(get_db)
):
    especie = _obtener_o_404(db, especie_id)

    # Validar nombre único excluyendo la propia especie (400)
    duplicado = (
        db.query(Especie)
        .filter(Especie.nombre == datos.nombre, Especie.id != especie_id)
        .first()
    )
    if duplicado is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ya existe otra especie con ese nombre",
        )

    especie.nombre = datos.nombre
    especie.descripcion = datos.descripcion
    db.commit()
    db.refresh(especie)
    return especie


# --- ELIMINAR (Admin, solo sin animales asociados) ---
@router.delete("/{especie_id}", dependencies=[Depends(require_admin)])
def eliminar_especie(especie_id: int, db: Session = Depends(get_db)):
    especie = _obtener_o_404(db, especie_id)

    # Regla de negocio: no eliminar especies con animales asociados (400)
    if db.query(Animal).filter(Animal.especie_id == especie_id).count() > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se puede eliminar la especie porque tiene animales asociados",
        )

    db.delete(especie)
    db.commit()
    return {"mensaje": "Especie eliminada", "especie": especie.nombre}


# --- JOIN: ESPECIE + SUS ANIMALES ANIDADOS (Público) ---
@router.get("/{especie_id}/animales", response_model=schemas.EspecieConAnimalesRespuesta)
def obtener_especie_con_animales(especie_id: int, db: Session = Depends(get_db)):
    especie = _obtener_o_404(db, especie_id)
    animales = db.query(Animal).filter(Animal.especie_id == especie_id).all()

    respuesta = schemas.EspecieConAnimalesRespuesta.model_validate(especie)
    respuesta.animales = [
        schemas.AnimalRespuesta.model_validate(a) for a in animales
    ]
    return respuesta