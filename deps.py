"""
Dependencias de FastAPI para autenticación y autorización por roles.

- get_current_user: valida el token Bearer y retorna el usuario (401 si falla).
- require_admin: exige rol admin (403 si no lo es).
- require_staff: exige rol admin o voluntario (403 si no lo es).
"""
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from database import get_db
from models import Rol, Usuario
from security import decode_access_token

# Esquema OAuth2 para Swagger: el token se obtiene desde POST /usuarios/login
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/usuarios/login")


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> Usuario:
    """Valida el JWT del header Authorization y retorna el usuario autenticado.

    Lanza 401 si el token es inválido, expiró o el usuario ya no existe.
    """
    credenciales_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Credenciales inválidas o token expirado",
        headers={"WWW-Authenticate": "Bearer"},
    )

    payload = decode_access_token(token)
    if payload is None:
        raise credenciales_error

    correo: str | None = payload.get("sub")
    if correo is None:
        raise credenciales_error

    usuario = db.query(Usuario).filter(Usuario.correo == correo).first()
    if usuario is None:
        raise credenciales_error

    return usuario


def require_admin(usuario_actual: Usuario = Depends(get_current_user)) -> Usuario:
    """Dependencia de autorización: solo administradores."""
    if usuario_actual.rol.nombre.lower() != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acceso restringido a administradores",
        )
    return usuario_actual


def require_staff(usuario_actual: Usuario = Depends(get_current_user)) -> Usuario:
    """Dependencia de autorización: admin o voluntario (personal del refugio)."""
    if usuario_actual.rol.nombre.lower() not in ("admin", "voluntario"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acceso restringido al personal del refugio",
        )
    return usuario_actual