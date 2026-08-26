"""
Script de pruebas end-to-end para la API Refugio de Mascotas.

Ejecutar con el servidor corriendo en http://127.0.0.1:8000:
    python prueba_api.py

Valida los escenarios del documento GA6-AA2-EV02:
    - Registro (201) y correo duplicado (400)
    - Login exitoso (200, token JWT) y credenciales inválidas (401)
    - Crear animal sin token (401)
    - Eliminar animal como voluntario (403)
    - Crear animal con especie inexistente (400)
    - GET recurso inexistente (404)
    - JOIN /especies/{id}/animales (200)
    - Flujo completo: solicitud -> aprobación admin -> seguimiento
"""
import sys
from datetime import datetime

import httpx

BASE_URL = "http://127.0.0.1:8000"

# Correo único por ejecución para que el script sea re-ejecutable
CORREO_NUEVO = f"prueba_{datetime.now().strftime('%Y%m%d%H%M%S')}@correo.com"

resultados = {"ok": 0, "fallo": 0}


def verificar(nombre: str, condicion: bool, detalle: str = "") -> None:
    """Registra el resultado de una verificación."""
    estado = "✅ OK " if condicion else "❌ FALLO"
    print(f"{estado} | {nombre}" + (f" -> {detalle}" if detalle and not condicion else ""))
    resultados["ok" if condicion else "fallo"] += 1


def main() -> None:
    cliente = httpx.Client(base_url=BASE_URL, timeout=15)

    print("=" * 70)
    print("PRUEBAS E2E - API REFUGIO DE MASCOTAS")
    print("=" * 70)

    # 1. Endpoint raíz
    r = cliente.get("/")
    verificar("GET / responde", r.status_code == 200)

    # 2. Registro de usuario nuevo (201)
    r = cliente.post(
        "/usuarios/registro",
        json={"correo": CORREO_NUEVO, "password": "clave123"},
    )
    verificar("POST /usuarios/registro nuevo (201)", r.status_code == 201, r.text)

    # 3. Registro con correo duplicado (400)
    r = cliente.post(
        "/usuarios/registro",
        json={"correo": CORREO_NUEVO, "password": "clave123"},
    )
    verificar("POST /usuarios/registro duplicado (400)", r.status_code == 400, r.text)

    # 4. Email con formato inválido (422)
    r = cliente.post(
        "/usuarios/registro",
        json={"correo": "no-es-un-email", "password": "clave123"},
    )
    verificar("POST /usuarios/registro email inválido (422)", r.status_code == 422)

    # 5. Login OAuth2 exitoso (admin)
    r = cliente.post(
        "/usuarios/login",
        data={"username": "admin@refugio.com", "password": "admin123"},
    )
    verificar("POST /usuarios/login admin (200)", r.status_code == 200, r.text)
    token_admin = r.json().get("access_token", "") if r.status_code == 200 else ""

    # 6. Login voluntario
    r = cliente.post(
        "/token",
        data={"username": "voluntario@refugio.com", "password": "volun123"},
    )
    verificar("POST /token voluntario (200)", r.status_code == 200, r.text)
    token_voluntario = r.json().get("access_token", "") if r.status_code == 200 else ""

    # 7. Login adoptante
    r = cliente.post(
        "/usuarios/login",
        data={"username": "adoptante@correo.com", "password": "adopt123"},
    )
    token_adoptante = r.json().get("access_token", "") if r.status_code == 200 else ""
    verificar("Login adoptante (200)", r.status_code == 200 and token_adoptante != "")

    # 8. Login con contraseña incorrecta (401)
    r = cliente.post(
        "/usuarios/login",
        data={"username": "admin@refugio.com", "password": "incorrecta"},
    )
    verificar("Login contraseña incorrecta (401)", r.status_code == 401)

    # 9. GET /usuarios/me con token (200)
    r = cliente.get(
        "/usuarios/me", headers={"Authorization": f"Bearer {token_admin}"}
    )
    verificar(
        "GET /usuarios/me autenticado (200)",
        r.status_code == 200 and r.json().get("rol") == "admin",
        r.text,
    )

    # 10. GET /usuarios/me sin token (401)
    r = cliente.get("/usuarios/me")
    verificar("GET /usuarios/me sin token (401)", r.status_code == 401)

    # --- ESPECIES ---
    r = cliente.get("/especies")
    verificar("GET /especies público (200)", r.status_code == 200)

    r = cliente.get("/especies/99")
    verificar("GET /especies/99 inexistente (404)", r.status_code == 404)

    r = cliente.post(
        "/especies",
        json={"nombre": "Reptil", "descripcion": "Requiere terrario cálido"},
    )
    verificar("POST /especies sin token (401)", r.status_code == 401)

    r = cliente.post(
        "/especies",
        headers={"Authorization": f"Bearer {token_voluntario}"},
        json={"nombre": "Reptil", "descripcion": "Terrario"},
    )
    verificar("POST /especies como voluntario (403)", r.status_code == 403)

    r = cliente.post(
        "/especies",
        headers={"Authorization": f"Bearer {token_admin}"},
        json={"nombre": "Reptil", "descripcion": "Requiere terrario cálido"},
    )
    verificar("POST /especies como admin (201)", r.status_code == 201, r.text)
    especie_id_reptil = r.json().get("id") if r.status_code == 201 else None

    r = cliente.post(
        "/especies",
        headers={"Authorization": f"Bearer {token_admin}"},
        json={"nombre": "Perro", "descripcion": "Duplicado"},
    )
    verificar("POST /especies nombre duplicado (400)", r.status_code == 400)

    # --- ANIMALES ---
    r = cliente.get("/animales")
    verificar("GET /animales público (200)", r.status_code == 200)

    r = cliente.post(
        "/animales",
        json={
            "especie_id": 1,
            "refugio_id": 1,
            "nombre": "SinToken",
            "edad_meses": 12,
            "estado_salud": "Sano",
        },
    )
    verificar("POST /animales sin token (401)", r.status_code == 401)

    r = cliente.post(
        "/animales",
        headers={"Authorization": f"Bearer {token_voluntario}"},
        json={
            "especie_id": 999,
            "refugio_id": 1,
            "nombre": "Fantasma",
            "edad_meses": 12,
            "estado_salud": "Sano",
        },
    )
    verificar("POST /animales especie inexistente (400)", r.status_code == 400, r.text)

    r = cliente.post(
        "/animales",
        headers={"Authorization": f"Bearer {token_voluntario}"},
        json={
            "especie_id": especie_id_reptil or 4,
            "refugio_id": 1,
            "nombre": "Iguana",
            "edad_meses": 30,
            "estado_salud": "Sano, piel hidratada",
        },
    )
    verificar("POST /animales como voluntario (201)", r.status_code == 201, r.text)
    animal_id = r.json().get("id") if r.status_code == 201 else None

    r = cliente.put(
        f"/animales/{animal_id or 1}",
        headers={"Authorization": f"Bearer {token_voluntario}"},
        json={
            "especie_id": especie_id_reptil or 4,
            "refugio_id": 1,
            "nombre": "Iguana Verde",
            "edad_meses": 31,
            "estado_salud": "Sano y activo",
        },
    )
    verificar("PUT /animales/{id} voluntario (200)", r.status_code == 200, r.text)

    r = cliente.delete(
        f"/animales/{animal_id or 1}",
        headers={"Authorization": f"Bearer {token_voluntario}"},
    )
    verificar("DELETE /animales/{id} voluntario (403)", r.status_code == 403)

    # --- JOIN ---
    r = cliente.get("/especies/1/animales")
    ok_join = (
        r.status_code == 200
        and "animales" in r.json()
        and r.json()["nombre"] == "Perro"
    )
    verificar("GET /especies/1/animales JOIN (200)", ok_join, r.text[:200])

    # --- HISTORIAL MÉDICO ---
    r = cliente.get("/animales/1/historial")
    verificar("GET /animales/1/historial sin token (401)", r.status_code == 401)

    r = cliente.post(
        "/historiales-medicos",
        headers={"Authorization": f"Bearer {token_voluntario}"},
        json={
            "animal_id": 1,
            "fecha": "2026-08-20",
            "diagnostico": "Chequeo general en buen estado",
            "tratamiento": "Desparasitación interna",
        },
    )
    verificar("POST /historiales-medicos (201)", r.status_code == 201, r.text)
    historial_id = r.json().get("id") if r.status_code == 201 else None

    r = cliente.post(
        "/historiales-medicos",
        headers={"Authorization": f"Bearer {token_voluntario}"},
        json={
            "animal_id": 999,
            "fecha": "2026-08-20",
            "diagnostico": "Diagnóstico de prueba",
            "tratamiento": "Tratamiento de prueba",
        },
    )
    verificar("POST /historiales-medicos animal inexistente (400)", r.status_code == 400)

    r = cliente.get(
        "/animales/1/historial", headers={"Authorization": f"Bearer {token_adoptante}"}
    )
    verificar("GET /animales/1/historial autenticado (200)", r.status_code == 200)

    if historial_id:
        r = cliente.put(
            f"/historiales-medicos/{historial_id}",
            headers={"Authorization": f"Bearer {token_voluntario}"},
            json={"tratamiento": "Desparasitación + vitaminas"},
        )
        verificar("PUT /historiales-medicos/{id} (200)", r.status_code == 200, r.text)

    # --- SOLICITUDES DE ADOPCIÓN ---
    r = cliente.get("/solicitudes")
    verificar("GET /solicitudes sin token (401)", r.status_code == 401)

    r = cliente.get(
        "/solicitudes", headers={"Authorization": f"Bearer {token_adoptante}"}
    )
    verificar("GET /solicitudes como adoptante (403)", r.status_code == 403)

    r = cliente.post(
        "/solicitudes",
        headers={"Authorization": f"Bearer {token_adoptante}"},
        json={"animal_id": 1},
    )
    verificar("POST /solicitudes adoptante (201)", r.status_code == 201, r.text)
    solicitud_id = r.json().get("id") if r.status_code == 201 else None

    r = cliente.post(
        "/solicitudes",
        headers={"Authorization": f"Bearer {token_adoptante}"},
        json={"animal_id": 1},
    )
    verificar("POST /solicitudes duplicada pendiente (400)", r.status_code == 400)

    r = cliente.put(
        f"/solicitudes/{solicitud_id or 1}/estado",
        headers={"Authorization": f"Bearer {token_voluntario}"},
        json={"estado": "Aprobada"},
    )
    verificar("PUT /solicitudes/{id}/estado voluntario (403)", r.status_code == 403)

    r = cliente.put(
        f"/solicitudes/{solicitud_id or 1}/estado",
        headers={"Authorization": f"Bearer {token_admin}"},
        json={"estado": "Aprobada"},
    )
    verificar("PUT /solicitudes/{id}/estado admin (200)", r.status_code == 200, r.text)

    # --- SEGUIMIENTOS ---
    r = cliente.post(
        "/seguimientos",
        headers={"Authorization": f"Bearer {token_voluntario}"},
        json={
            "solicitud_id": solicitud_id or 1,
            "fecha_seguimiento": "2026-09-15",
            "observaciones": "El animal se encuentra adaptado al hogar",
            "estado_animal": "Saludable y feliz",
        },
    )
    verificar("POST /seguimientos solicitud aprobada (201)", r.status_code == 201, r.text)

    r = cliente.get(
        f"/solicitudes/{solicitud_id or 1}/seguimientos",
        headers={"Authorization": f"Bearer {token_voluntario}"},
    )
    verificar("GET /solicitudes/{id}/seguimientos (200)", r.status_code == 200)

    r = cliente.get("/solicitudes/99/seguimientos", headers={"Authorization": f"Bearer {token_voluntario}"})
    verificar("GET /solicitudes/99/seguimientos (404)", r.status_code == 404)

    # --- ELIMINACIONES ADMIN ---
    if animal_id:
        r = cliente.delete(
            f"/animales/{animal_id}",
            headers={"Authorization": f"Bearer {token_admin}"},
        )
        verificar("DELETE /animales/{id} admin (200)", r.status_code == 200)

    if especie_id_reptil:
        r = cliente.delete(
            f"/especies/{especie_id_reptil}",
            headers={"Authorization": f"Bearer {token_admin}"},
        )
        verificar("DELETE /especies/{id} admin (200)", r.status_code == 200)

    r = cliente.delete(
        "/especies/1",
        headers={"Authorization": f"Bearer {token_admin}"},
    )
    verificar("DELETE /especies/1 con animales asociados (400)", r.status_code == 400)

    # --- RESUMEN ---
    print("=" * 70)
    print(f"RESULTADO: {resultados['ok']} correctas / {resultados['fallo']} fallidas")
    print("=" * 70)
    sys.exit(0 if resultados["fallo"] == 0 else 1)


if __name__ == "__main__":
    main()