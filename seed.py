"""
Datos semilla: crea las tablas y precarga información inicial.

Se ejecuta automáticamente al iniciar la aplicación (ver main.py).
- Roles: admin (1), voluntario (2), adoptante (3).
- Usuarios demo con contraseñas hasheadas.
- Especies, refugios y animales de ejemplo.
"""
from database import Base, SessionLocal, engine
import models
import security


def ejecutar_seed() -> None:
    """Crea tablas e inserta datos iniciales si la BD está vacía."""
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        # --- ROLES ---
        if db.query(models.Rol).count() == 0:
            roles = [
                {"id": 1, "nombre": "admin"},
                {"id": 2, "nombre": "voluntario"},
                {"id": 3, "nombre": "adoptante"},
            ]
            for r in roles:
                db.add(models.Rol(**r))
            db.commit()

        # --- USUARIOS DEMO ---
        if db.query(models.Usuario).count() == 0:
            usuarios_demo = [
                {"correo": "admin@refugio.com", "password": "admin123", "rol_id": 1},
                {"correo": "voluntario@refugio.com", "password": "volun123", "rol_id": 2},
                {"correo": "adoptante@correo.com", "password": "adopt123", "rol_id": 3},
            ]
            for u in usuarios_demo:
                db.add(
                    models.Usuario(
                        correo=u["correo"],
                        password_hash=security.hash_password(u["password"]),
                        rol_id=u["rol_id"],
                        refugio_id=None,
                    )
                )
            db.commit()

        # --- ESPECIES ---
        if db.query(models.Especie).count() == 0:
            especies_demo = [
                {"nombre": "Perro", "descripcion": "Compañero leal, requiere paseos diarios y alimentación balanceada."},
                {"nombre": "Gato", "descripcion": "Independiente y limpio, ideal para espacios pequeños."},
                {"nombre": "Ave", "descripcion": "Requiere jaula amplia, semillas y socialización."},
                {"nombre": "Roedor", "descripcion": "Pequeño y fácil de cuidar, apto para niños."},
            ]
            for e in especies_demo:
                db.add(models.Especie(**e))
            db.commit()

        # --- REFUGIOS ---
        if db.query(models.Refugio).count() == 0:
            refugios_demo = [
                {"nombre": "Refugio Central CTMA", "direccion": "Calle 45 #23-10, Medellín", "telefono": "6012345678"},
                {"nombre": "Hogar Animal Norte", "direccion": "Carrera 80 #12-30, Medellín", "telefono": "6087654321"},
            ]
            for r in refugios_demo:
                db.add(models.Refugio(**r))
            db.commit()

        # --- ANIMALES ---
        if db.query(models.Animal).count() == 0:
            animales_demo = [
                {"especie_id": 1, "refugio_id": 1, "nombre": "Firulais", "edad_meses": 24, "estado_salud": "Sano, vacunas al día", "adopcion_estado": "Disponible"},
                {"especie_id": 2, "refugio_id": 1, "nombre": "Michi", "edad_meses": 12, "estado_salud": "Recuperado de desnutrición", "adopcion_estado": "Disponible"},
                {"especie_id": 1, "refugio_id": 2, "nombre": "Rocky", "edad_meses": 6, "estado_salud": "En tratamiento por parásitos", "adopcion_estado": "En tratamiento"},
                {"especie_id": 3, "refugio_id": 2, "nombre": "Piolín", "edad_meses": 18, "estado_salud": "Sano", "adopcion_estado": "Disponible"},
            ]
            for a in animales_demo:
                db.add(models.Animal(**a))
            db.commit()

        print("✅ Datos semilla verificados/insertados correctamente.")
    finally:
        db.close()