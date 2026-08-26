"""
Router de Seguimiento Post-Adopción - Refugio de Mascotas.

Endpoints (GA6-AA2-EV02):
    - GET /solicitudes/{id}/seguimientos  Autenticado -> 200, 401, 404
    - POST /seguimientos                  Autenticado -> 201, 400, 401

Reglas de negocio:
    - La solicitud debe existir (400/404).
    - Solo se registran seguimientos de solicitudes Aprobadas (400).
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from deps import get_current_user
from models import SeguimientoPostAdopcion, SolicitudAdopcion
import schemas

# Router principal: /seguimientos
router = APIRouter(prefix="/seguimientos", tags=["Seguimiento Post-Adopción"])

# Router auxiliar para la ruta anidada bajo /solicitudes
solicitudes_router = APIRouter(
    prefix="/solicitudes", tags=["Seguimiento Post-Adopción"]
)


def _obtener_solicitud_o_404(db: Session, solicitud_id: int) -> SolicitudAdopcion:
    """Busca una solicitud por ID o lanza 404."""
    solicitud = (
        db.query(SolicitudAdopcion)
        .filter(SolicitudAdopcion.id == solicitud_id)
        .first()
    )
    if solicitud is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Solicitud no encontrada",
        )
    return solicitud


# --- LISTAR SEGUIMIENTOS DE UNA ADOPCIÓN (Autenticado) ---
@solicitudes_router.get("/{solicitud_id}/seguimientos")
def listar_seguimientos(
    solicitud_id: int,
    db: Session = Depends(get_db),
    _: object = Depends(get_current_user),
):
    # 404 si la solicitud no existe
    solicitud = _obtener_solicitud_o_404(db, solicitud_id)

    registros = (
        db.query(SeguimientoPostAdopcion)
        .filter(SeguimientoPostAdopcion.solicitud_id == solicitud_id)
        .order_by(SeguimientoPostAdopcion.fecha_seguimiento.desc())
        .all()
    )
    return {
        "solicitud": {"id": solicitud.id, "estado": solicitud.estado},
        "total_seguimientos": len(registros),
        "seguimientos": [
            schemas.SeguimientoRespuesta.model_validate(r) for r in registros
        ],
    }


# --- REGISTRAR CONTROL POST-ADOPCIÓN (Autenticado) ---
@router.post(
    "",
    status_code=201,
    response_model=schemas.SeguimientoRespuesta,
    dependencies=[Depends(get_current_user)],
)
def crear_seguimiento(
    datos: schemas.SeguimientoCrear, db: Session = Depends(get_db)
):
    # La solicitud debe existir (400)
    solicitud = (
        db.query(SolicitudAdopcion)
        .filter(SolicitudAdopcion.id == datos.solicitud_id)
        .first()
    )
    if solicitud is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"La solicitud_id {datos.solicitud_id} no existe",
        )

    # Regla de negocio: solo adopciones aprobadas admiten seguimiento (400)
    if solicitud.estado != "Aprobada":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Solo se pueden registrar seguimientos de solicitudes aprobadas",
        )

    nuevo = SeguimientoPostAdopcion(**datos.model_dump())
    db.add(nuevo)
    db.commit()
    db.refresh(nuevo)
    return nuevo