"""
API REST para la Gestión de un Refugio de Mascotas.

Punto de entrada de la aplicación (GA6-AA1-EV01 / GA6-AA2-EV02).
- Crea las tablas y datos semilla al iniciar.
- Registra todos los routers del sistema.
"""
import routers.animales
import routers.especies
import routers.historiales
import routers.refugios
import routers.seguimientos
import routers.solicitudes
import routers.usuarios
from fastapi import FastAPI
from seed import ejecutar_seed

# Crear tablas y datos iniciales antes de levantar la app
ejecutar_seed()

app = FastAPI(
    title="API Refugio de Mascotas",
    description=(
        "Sistema de gestión para refugios de animales: especies, mascotas, "
        "refugios, historial médico, solicitudes de adopción y seguimiento "
        "post-adopción. Incluye autenticación JWT con roles "
        "(admin, voluntario, adoptante)."
    ),
    version="1.0.0",
)

# --- Registro de routers ---
# Autenticación y usuarios (/usuarios/*, /registro, /token)
app.include_router(routers.usuarios.router)
app.include_router(routers.usuarios.alias_router)

# Especies (entidad principal) + JOIN /especies/{id}/animales
app.include_router(routers.especies.router)

# Refugios
app.include_router(routers.refugios.router)

# Animales (entidad dependiente)
app.include_router(routers.animales.router)

# Historial médico (/historiales-medicos + /animales/{id}/historial)
app.include_router(routers.historiales.router)
app.include_router(routers.historiales.animales_router)

# Solicitudes de adopción
app.include_router(routers.solicitudes.router)

# Seguimiento post-adopción (/seguimientos + /solicitudes/{id}/seguimientos)
app.include_router(routers.seguimientos.router)
app.include_router(routers.seguimientos.solicitudes_router)


@app.get("/", tags=["Inicio"])
def inicio():
    return {
        "mensaje": "API Refugio de Mascotas funcionando. Visita /docs",
        "documentacion": "/docs",
    }