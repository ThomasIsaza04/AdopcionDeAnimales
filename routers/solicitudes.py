"""
Router de Solicitudes de Adopción - Refugio de Mascotas.

Endpoints (GA6-AA2-EV02):
    - GET  /solicitudes              Admin / Voluntario -> 200, 401, 403
    - POST /solicitudes              Autenticado        -> 201, 400, 401
    - PUT  /solicitudes/{id}/estado  Admin              -> 200, 400, 401, 403, 404

Reglas de negocio:
    - El animal debe existir (400).
    - No se permiten solicitudes duplicadas del mismo usuario al mismo
      animal mientras exista una pendiente (400).
"""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from deps import get_current_user, require_admin, require_staff
from models import Animal, SolicitudAdopcion
import schemas

router = APIRouter(prefix="/solicitudes", tags=["Solicitudes de Adopción"])


def _obtener_o_404(db: Session, solicitud_id: int) -> SolicitudAdopcion:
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


# --- LISTAR SOLICITUDES (Admin / Voluntario) ---
@router.get("", response_model=list[schemas.SolicitudRespuesta])
def listar_solicitudes(
    db: Session = Depends(get_db),
    _: object = Depends(require_staff),
):
    return db.query(SolicitudAdopcion).all()


# --- ENVIAR POSTULACIÓN (Autenticado) ---
@router.post(
    "",
    status_code=201,
    response_model=schemas.SolicitudRespuesta,
    dependencies=[Depends(get_current_user)],
)
def crear_solicitud(
    datos: schemas.SolicitudCrear,
    db: Session = Depends(get_db),
    usuario_actual: object = Depends(get_current_user),
):
    # Validar que el animal exista (400)
    animal = db.query(Animal).filter(Animal.id == datos.animal_id).first()
    if animal is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"El animal_id {datos.animal_id} no existe",
        )

    # Evitar duplicados pendientes del mismo usuario para el mismo animal (400)
    duplicada = (
        db.query(SolicitudAdopcion)
        .filter(
            SolicitudAdopcion.animal_id == datos.animal_id,
            SolicitudAdopcion.usuario_id == usuario_actual.id,
            SolicitudAdopcion.estado == "Pendiente",
        )
        .first()
    )
    if duplicada is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ya existe una solicitud pendiente para este animal",
        )

    fecha = datos.fecha_solicitud or datetime.now(timezone.utc)

    nueva = SolicitudAdopcion(
        animal_id=datos.animal_id,
        usuario_id=usuario_actual.id,
        fecha_solicitud=fecha,
        estado="Pendiente",
    )
    db.add(nueva)
    db.commit()
    db.refresh(nueva)
    return nueva


# --- CAMBIAR ESTADO (Admin) ---
@router.put("/{solicitud_id}/estado")
def cambiar_estado(
    solicitud_id: int,
    datos: schemas.SolicitudEstadoActualizar,
    db: Session = Depends(get_db),
    _: object = Depends(require_admin),
):
    solicitud = _obtener_o_404(db, solicitud_id)
    solicitud.estado = datos.estado
    db.commit()
    db.refresh(solicitud)

    mensaje = {
        "Aprobada": "Solicitud aprobada",
        "Rechazada": "Solicitud rechazada",
        "Pendiente": "Solicitud devuelta a estado pendiente",
    }.get(datos.estado, "Estado actualizado")

    return {"mensaje": mensaje, "solicitud": solicitud}