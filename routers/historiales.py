"""
Router de Historial Médico - Refugio de Mascotas.

Endpoints (GA6-AA2-EV02):
    - GET /animales/{id}/historial   Autenticado -> 200, 401, 404
    - POST /historiales-medicos      Autenticado -> 201, 400, 401
    - PUT /historiales-medicos/{id}  Autenticado -> 200, 400, 401, 404
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from deps import get_current_user
from models import Animal, HistorialMedico
import schemas

# Router principal: /historiales-medicos
router = APIRouter(prefix="/historiales-medicos", tags=["Historial Médico"])

# Router auxiliar para la ruta anidada bajo /animales
animales_router = APIRouter(prefix="/animales", tags=["Historial Médico"])


def _obtener_historial_o_404(db: Session, historial_id: int) -> HistorialMedico:
    """Busca un registro médico por ID o lanza 404."""
    registro = (
        db.query(HistorialMedico)
        .filter(HistorialMedico.id == historial_id)
        .first()
    )
    if registro is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Registro médico no encontrado",
        )
    return registro


# --- HISTORIAL DE UN ANIMAL (Autenticado) ---
@animales_router.get("/{animal_id}/historial")
def historial_de_animal(
    animal_id: int,
    db: Session = Depends(get_db),
    _: object = Depends(get_current_user),
):
    # 404 si el animal no existe
    animal = db.query(Animal).filter(Animal.id == animal_id).first()
    if animal is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Animal no encontrado",
        )

    registros = (
        db.query(HistorialMedico)
        .filter(HistorialMedico.animal_id == animal_id)
        .order_by(HistorialMedico.fecha.desc())
        .all()
    )
    return {
        "animal": {"id": animal.id, "nombre": animal.nombre},
        "total_registros": len(registros),
        "historial": [
            schemas.HistorialRespuesta.model_validate(r) for r in registros
        ],
    }


# --- CREAR REGISTRO MÉDICO (Autenticado) ---
@router.post(
    "",
    status_code=201,
    response_model=schemas.HistorialRespuesta,
    dependencies=[Depends(get_current_user)],
)
def crear_registro(datos: schemas.HistorialCrear, db: Session = Depends(get_db)):
    # Validar que el animal exista (400)
    if db.query(Animal).filter(Animal.id == datos.animal_id).first() is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"El animal_id {datos.animal_id} no existe",
        )

    nuevo = HistorialMedico(**datos.model_dump())
    db.add(nuevo)
    db.commit()
    db.refresh(nuevo)
    return nuevo


# --- ACTUALIZAR REGISTRO MÉDICO (Autenticado) ---
@router.put(
    "/{historial_id}",
    response_model=schemas.HistorialRespuesta,
    dependencies=[Depends(get_current_user)],
)
def actualizar_registro(
    historial_id: int,
    datos: schemas.HistorialActualizar,
    db: Session = Depends(get_db),
):
    registro = _obtener_historial_o_404(db, historial_id)

    cambios = datos.model_dump(exclude_unset=True)
    for campo, valor in cambios.items():
        setattr(registro, campo, valor)

    db.commit()
    db.refresh(registro)
    return registro