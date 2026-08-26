"""
Router de Animales (Entidad Dependiente) - Refugio de Mascotas.

Endpoints (GA6-AA2-EV02):
    - GET    /animales       Público      -> 200
    - GET    /animales/{id}  Público      -> 200, 404
    - POST   /animales       Autenticado  -> 201, 400, 401
    - PUT    /animales/{id}  Autenticado  -> 200, 400, 401, 404
    - DELETE /animales/{id}  Admin        -> 200, 401, 403, 404

Validaciones de negocio:
    - especie_id y refugio_id deben existir en la BD (400).
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from deps import get_current_user, require_admin
from models import Animal, Especie, Refugio
import schemas

router = APIRouter(prefix="/animales", tags=["Animales"])


def _obtener_o_404(db: Session, animal_id: int) -> Animal:
    """Busca un animal por ID o lanza 404."""
    animal = db.query(Animal).filter(Animal.id == animal_id).first()
    if animal is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Animal no encontrado",
        )
    return animal


def _validar_fk(db: Session, datos: schemas.AnimalCrear) -> None:
    """Valida que especie y refugio existan; lanza 400 si no."""
    if db.query(Especie).filter(Especie.id == datos.especie_id).first() is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"La especie_id {datos.especie_id} no existe",
        )
    if db.query(Refugio).filter(Refugio.id == datos.refugio_id).first() is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"El refugio_id {datos.refugio_id} no existe",
        )


# --- LISTAR (Público) ---
@router.get("", response_model=list[schemas.AnimalRespuesta])
def listar_animales(db: Session = Depends(get_db)):
    return db.query(Animal).all()


# --- OBTENER POR ID (Público) ---
@router.get("/{animal_id}", response_model=schemas.AnimalRespuesta)
def obtener_animal(animal_id: int, db: Session = Depends(get_db)):
    return _obtener_o_404(db, animal_id)


# --- CREAR (Autenticado) ---
@router.post(
    "",
    status_code=201,
    response_model=schemas.AnimalRespuesta,
    dependencies=[Depends(get_current_user)],
)
def crear_animal(datos: schemas.AnimalCrear, db: Session = Depends(get_db)):
    _validar_fk(db, datos)

    nuevo = Animal(**datos.model_dump())
    db.add(nuevo)
    db.commit()
    db.refresh(nuevo)
    return nuevo


# --- ACTUALIZAR (Autenticado) ---
@router.put(
    "/{animal_id}",
    response_model=schemas.AnimalRespuesta,
    dependencies=[Depends(get_current_user)],
)
def actualizar_animal(
    animal_id: int, datos: schemas.AnimalCrear, db: Session = Depends(get_db)
):
    animal = _obtener_o_404(db, animal_id)
    _validar_fk(db, datos)

    for campo, valor in datos.model_dump().items():
        setattr(animal, campo, valor)
    db.commit()
    db.refresh(animal)
    return animal


# --- ELIMINAR (Admin) ---
@router.delete("/{animal_id}", dependencies=[Depends(require_admin)])
def eliminar_animal(animal_id: int, db: Session = Depends(get_db)):
    animal = _obtener_o_404(db, animal_id)
    nombre = animal.nombre
    db.delete(animal)
    db.commit()
    return {"mensaje": "Animal eliminado", "animal": nombre}