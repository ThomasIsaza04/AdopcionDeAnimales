"""
Esquemas Pydantic (contrato de la API) - Refugio de Mascotas.

Incluye los esquemas definidos en GA6-AA2-EV02 y los necesarios para el
resto de entidades (refugios, historiales, solicitudes, seguimientos).
"""
from datetime import date, datetime
from typing import List, Optional

from pydantic import BaseModel, EmailStr, Field


# --- USUARIOS (Autenticación) ---
class UsuarioRegistro(BaseModel):  # Modelo de Entrada
    correo: EmailStr = Field(..., description="Obligatorio, formato email válido")
    password: str = Field(
        ..., min_length=6, description="Obligatorio, mín. 6 caracteres"
    )
    rol_id: Optional[int] = Field(
        default=2, gt=0, description="Opcional, por defecto rol voluntario/usuario"
    )


class UsuarioLogin(BaseModel):
    """Entrada alternativa de login por JSON (el estándar es OAuth2 form)."""
    correo: EmailStr
    password: str


class UsuarioRespuesta(BaseModel):  # Modelo de Salida
    id: int
    correo: EmailStr
    rol_id: int

    model_config = {"from_attributes": True}


class TokenRespuesta(BaseModel):
    access_token: str
    token_type: str = "bearer"


# --- ESPECIES (Entidad Principal) ---
class EspecieCrear(BaseModel):  # Modelo de Entrada
    nombre: str = Field(..., min_length=2, max_length=50, description="Obligatorio, único")
    descripcion: Optional[str] = Field(None, max_length=255, description="Opcional")


class EspecieRespuesta(EspecieCrear):  # Modelo de Salida
    id: int

    model_config = {"from_attributes": True}


# --- ANIMALES (Entidad Dependiente) ---
class AnimalCrear(BaseModel):  # Modelo de Entrada
    especie_id: int = Field(..., gt=0, description="Obligatorio, ID de especie existente")
    refugio_id: int = Field(..., gt=0, description="Obligatorio, ID de refugio existente")
    nombre: str = Field(..., min_length=2, max_length=50, description="Obligatorio")
    edad_meses: int = Field(..., ge=0, description="Obligatorio, mayor o igual a 0")
    estado_salud: str = Field(..., min_length=3, description="Obligatorio")
    adopcion_estado: str = Field(
        default="Disponible", description="Opcional, valor por defecto 'Disponible'"
    )


class AnimalRespuesta(AnimalCrear):  # Modelo de Salida
    id: int

    model_config = {"from_attributes": True}


# --- MODELO PARA JOIN ---
class EspecieConAnimalesRespuesta(EspecieRespuesta):
    animales: List[AnimalRespuesta] = []


# --- REFUGIOS ---
class RefugioCrear(BaseModel):
    nombre: str = Field(..., min_length=2, max_length=100)
    direccion: str = Field(..., min_length=5, max_length=255)
    telefono: str = Field(..., min_length=7, max_length=20)


class RefugioRespuesta(RefugioCrear):
    id: int

    model_config = {"from_attributes": True}


# --- HISTORIAL MÉDICO ---
class HistorialCrear(BaseModel):
    animal_id: int = Field(..., gt=0, description="ID del animal atendido")
    fecha: date = Field(..., description="Fecha de la consulta (YYYY-MM-DD)")
    diagnostico: str = Field(..., min_length=3)
    tratamiento: str = Field(..., min_length=3)


class HistorialActualizar(BaseModel):
    fecha: Optional[date] = None
    diagnostico: Optional[str] = Field(None, min_length=3)
    tratamiento: Optional[str] = Field(None, min_length=3)


class HistorialRespuesta(HistorialCrear):
    id: int

    model_config = {"from_attributes": True}


# --- SOLICITUDES DE ADOPCIÓN ---
class SolicitudCrear(BaseModel):
    animal_id: int = Field(..., gt=0, description="Animal que se desea adoptar")
    fecha_solicitud: Optional[datetime] = Field(
        None, description="Opcional; si se omite se usa la fecha/hora actual"
    )


class SolicitudEstadoActualizar(BaseModel):
    estado: str = Field(
        ...,
        pattern="^(Pendiente|Aprobada|Rechazada)$",
        description="Estado válido de la solicitud",
    )


class SolicitudRespuesta(BaseModel):
    id: int
    fecha_solicitud: datetime
    estado: str
    animal_id: int
    usuario_id: int

    model_config = {"from_attributes": True}


# --- SEGUIMIENTO POST-ADOPCIÓN ---
class SeguimientoCrear(BaseModel):
    solicitud_id: int = Field(..., gt=0, description="Solicitud aprobada asociada")
    fecha_seguimiento: date = Field(..., description="Fecha de la visita (YYYY-MM-DD)")
    observaciones: str = Field(..., min_length=3)
    estado_animal: str = Field(..., min_length=3)


class SeguimientoRespuesta(SeguimientoCrear):
    id: int

    model_config = {"from_attributes": True}