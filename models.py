"""
Modelos ORM de SQLAlchemy para la API del Refugio de Mascotas.

Tablas (según GA6-AA2-EV02):
    - rol: Roles del sistema (admin, voluntario, adoptante).
    - especie: Clasificación general de animales (Perro, Gato, etc.).
    - refugio: Sede o refugio albergante.
    - usuario: Cuentas del sistema con permisos según su rol.
    - animal: Individuos rescatados albergados en un refugio.
    - historial_medico: Registros veterinarios y atención médica.
    - solicitud_adopcion: Postulaciones de adopción enviadas por usuarios.
    - seguimiento_post_adopcion: Controles periódicos tras una adopción.
"""
from datetime import date

from sqlalchemy import Column, Date, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from database import Base


class Rol(Base):
    """Roles del sistema: admin, voluntario, adoptante."""
    __tablename__ = "roles"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(50), unique=True, nullable=False)

    usuarios = relationship("Usuario", back_populates="rol")


class Especie(Base):
    """Entidad principal: clasificación general (Perro, Gato, Ave...)."""
    __tablename__ = "especies"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(50), unique=True, nullable=False, index=True)
    descripcion = Column(String(255), nullable=True)

    animales = relationship(
        "Animal", back_populates="especie", cascade="all, delete-orphan"
    )


class Refugio(Base):
    """Sede o refugio albergante."""
    __tablename__ = "refugios"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(100), unique=True, nullable=False, index=True)
    direccion = Column(String(255), nullable=False)
    telefono = Column(String(20), nullable=False)

    animales = relationship("Animal", back_populates="refugio")
    usuarios = relationship("Usuario", back_populates="refugio")


class Usuario(Base):
    """Cuentas del sistema con permisos según su rol."""
    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True, index=True)
    correo = Column(String(120), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    rol_id = Column(Integer, ForeignKey("roles.id"), nullable=False)
    # FK opcional: solo aplica a personal del refugio (admin/voluntario)
    refugio_id = Column(Integer, ForeignKey("refugios.id"), nullable=True)

    rol = relationship("Rol", back_populates="usuarios")
    refugio = relationship("Refugio", back_populates="usuarios")
    solicitudes = relationship("SolicitudAdopcion", back_populates="usuario")


class Animal(Base):
    """Entidad dependiente: cada individuo rescatado en el refugio."""
    __tablename__ = "animales"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(50), nullable=False, index=True)
    edad_meses = Column(Integer, nullable=False, default=0)
    estado_salud = Column(String(100), nullable=False)
    adopcion_estado = Column(String(30), nullable=False, default="Disponible")

    especie_id = Column(Integer, ForeignKey("especies.id"), nullable=False)
    refugio_id = Column(Integer, ForeignKey("refugios.id"), nullable=False)

    especie = relationship("Especie", back_populates="animales")
    refugio = relationship("Refugio", back_populates="animales")
    historiales = relationship(
        "HistorialMedico", back_populates="animal", cascade="all, delete-orphan"
    )
    solicitudes = relationship(
        "SolicitudAdopcion", back_populates="animal", cascade="all, delete-orphan"
    )


class HistorialMedico(Base):
    """Registros veterinarios y atención médica de cada animal."""
    __tablename__ = "historial_medico"

    id = Column(Integer, primary_key=True, index=True)
    fecha = Column(Date, nullable=False)
    diagnostico = Column(Text, nullable=False)
    tratamiento = Column(Text, nullable=False)

    animal_id = Column(Integer, ForeignKey("animales.id"), nullable=False)

    animal = relationship("Animal", back_populates="historiales")


class SolicitudAdopcion(Base):
    """Postulaciones de adopción enviadas por los usuarios."""
    __tablename__ = "solicitudes_adopcion"

    id = Column(Integer, primary_key=True, index=True)
    fecha_solicitud = Column(DateTime, nullable=False)
    estado = Column(String(30), nullable=False, default="Pendiente")

    animal_id = Column(Integer, ForeignKey("animales.id"), nullable=False)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)

    animal = relationship("Animal", back_populates="solicitudes")
    usuario = relationship("Usuario", back_populates="solicitudes")
    seguimientos = relationship(
        "SeguimientoPostAdopcion",
        back_populates="solicitud",
        cascade="all, delete-orphan",
    )


class SeguimientoPostAdopcion(Base):
    """Controles periódicos tras concretar una adopción."""
    __tablename__ = "seguimientos_post_adopcion"

    id = Column(Integer, primary_key=True, index=True)
    fecha_seguimiento = Column(Date, nullable=False)
    observaciones = Column(Text, nullable=False)
    estado_animal = Column(String(50), nullable=False)

    solicitud_id = Column(
        Integer, ForeignKey("solicitudes_adopcion.id"), nullable=False
    )

    solicitud = relationship("SolicitudAdopcion", back_populates="seguimientos")