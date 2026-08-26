"""
Router de Autenticación y Usuarios - Refugio de Mascotas.

Endpoints (GA6-AA2-EV02):
    - POST /usuarios/registro   (alias público: POST /registro)  -> 201, 400
    - POST /usuarios/login      (alias público: POST /token)    -> 200, 401
    - GET  /usuarios/me                                         -> 200, 401

El login usa el formulario OAuth2 (username/password) para integrarse con
el botón "Authorize" de Swagger UI.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from database import get_db
from deps import get_current_user
from models import Rol, Usuario
import schemas
import security

# Router principal con prefijo /usuarios
router = APIRouter(prefix="/usuarios", tags=["Autenticación y Usuarios"])

# Router sin prefijo para los alias globales /registro y /token del contrato
alias_router = APIRouter(tags=["Autenticación y Usuarios"])


def _crear_usuario(datos: schemas.UsuarioRegistro, db: Session) -> Usuario:
    """Lógica compartida de registro: valida rol, correo único y hashea."""
    # Validar que el rol indicado exista (400 si no)
    rol = db.query(Rol).filter(Rol.id == datos.rol_id).first()
    if rol is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"El rol_id {datos.rol_id} no existe en el sistema",
        )

    # Validar correo duplicado (400)
    existe = db.query(Usuario).filter(Usuario.correo == datos.correo).first()
    if existe is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El correo ya está registrado",
        )

    usuario = Usuario(
        correo=datos.correo,
        password_hash=security.hash_password(datos.password),
        rol_id=datos.rol_id,
    )
    db.add(usuario)
    db.commit()
    db.refresh(usuario)
    return usuario


def _autenticar(correo: str, password: str, db: Session) -> Usuario:
    """Valida credenciales y retorna el usuario o lanza 401."""
    usuario = db.query(Usuario).filter(Usuario.correo == correo).first()
    if usuario is None or not security.verify_password(
        password, usuario.password_hash
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Correo o contraseña incorrectos",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return usuario


# --- REGISTRO ---
@router.post("/registro", status_code=201)
def registrar_usuario(datos: schemas.UsuarioRegistro, db: Session = Depends(get_db)):
    """Registro de nuevos usuarios (Público). Devuelve 201 o 400."""
    usuario = _crear_usuario(datos, db)
    return {
        "mensaje": "Usuario registrado exitosamente",
        "usuario": schemas.UsuarioRespuesta.model_validate(usuario),
    }


@alias_router.post("/registro", status_code=201)
def registrar_usuario_alias(
    datos: schemas.UsuarioRegistro, db: Session = Depends(get_db)
):
    """Alias global: POST /registro (según tabla de contrato)."""
    return registrar_usuario(datos, db)


# --- LOGIN (emisión de token JWT) ---
@router.post("/login")
def login(
    form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)
):
    """Inicio de sesión con formulario OAuth2 y emisión de token JWT.

    En Swagger UI: botón Authorize -> username=correo, password=contraseña.
    """
    usuario = _autenticar(form.username, form.password, db)
    token = security.create_access_token({"sub": usuario.correo})
    return {"access_token": token, "token_type": "bearer"}


@alias_router.post("/token")
def login_alias(
    form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)
):
    """Alias global: POST /token (según tabla de contrato)."""
    return login(form, db)


# --- USUARIO AUTENTICADO ---
@router.get("/me")
def leer_usuario_actual(
    usuario_actual: Usuario = Depends(get_current_user),
):
    """Obtener información del usuario autenticado (requiere Bearer Token)."""
    return {
        "id": usuario_actual.id,
        "correo": usuario_actual.correo,
        "rol_id": usuario_actual.rol_id,
        "rol": usuario_actual.rol.nombre,
    }