# 🐾 API REST para la Gestión de un Refugio de Mascotas

API RESTful desarrollada con **FastAPI**, **SQLAlchemy**, **SQLite** y **JWT** como parte del programa de formación en Análisis y Desarrollo de Software (SENA) — Ficha 3169892, CTMA.

**Frase de alcance:** «Mi API permite al personal del refugio (Administrador y Voluntarios) gestionar especies y mascotas, de modo que los posibles adoptantes puedan consultar el catálogo disponible para adopción.»

---

## 🛠️ Tecnologías

* **Python 3.10+**
* **FastAPI**: Framework web asíncrono de alto rendimiento.
* **Pydantic v2**: Validación estricta de datos (`EmailStr`, `Field`, restricciones).
* **SQLAlchemy 2.0**: ORM sobre base de datos **SQLite**.
* **JWT (python-jose)**: Autenticación Bearer Token.
* **passlib + bcrypt**: Hash seguro de contraseñas.
* **Uvicorn**: Servidor ASGI.
* **Swagger UI / OpenAPI**: Documentación interactiva en `/docs`.

---

## 📁 Estructura del Proyecto

```text
refugio-api/
│
├── main.py               # Punto de entrada: crea BD, registra routers
├── database.py           # Conexión SQLite + sesión SQLAlchemy
├── models.py             # Modelos ORM (8 tablas)
├── schemas.py            # Esquemas Pydantic (entrada/salida)
├── security.py           # Hash bcrypt + emisión/validación JWT
├── deps.py               # Dependencias: get_current_user, require_admin, require_staff
├── seed.py               # Datos iniciales (roles, usuarios demo, especies...)
├── requirements.txt      # Dependencias
├── prueba_api.py         # Script de pruebas end-to-end
└── routers/
    ├── __init__.py
    ├── usuarios.py       # Registro, login (JWT), usuario actual
    ├── especies.py       # CRUD especies + JOIN con animales
    ├── refugios.py       # CRUD refugios
    ├── animales.py       # CRUD animales (valida FKs)
    ├── historiales.py    # Historial médico
    ├── solicitudes.py    # Solicitudes de adopción
    └── seguimientos.py   # Seguimiento post-adopción
```

---

## 👥 Actores y Permisos

| Actor | Rol | Permisos |
|---|---|---|
| **Visitante** | Público | `GET /especies`, `GET /mascotas`→`GET /animales`, `GET /especies/{id}/animales` |
| **Voluntario** | Autenticado | `POST /animales`, `PUT /animales/{id}` (+ historiales, solicitudes, seguimientos) |
| **Administrador** | Admin | Todo lo anterior + `POST/PUT/DELETE /especies`, `POST/PUT/DELETE /refugios`, `DELETE /animales/{id}`, `PUT /solicitudes/{id}/estado` |

### Credenciales de prueba (datos semilla)

| Correo | Contraseña | Rol |
|---|---|---|
| `admin@refugio.com` | `admin123` | admin |
| `voluntario@refugio.com` | `volun123` | voluntario |
| `adoptante@correo.com` | `adopt123` | adoptante |

---

## 🔗 Modelo de Datos (8 tablas)

| Tabla | Campos principales | FK |
|---|---|---|
| `roles` | id, nombre | — |
| `especies` | id, nombre (único), descripcion | — |
| `refugios` | id, nombre, direccion, telefono | — |
| `usuarios` | id, correo (único), password_hash | rol_id, refugio_id (opcional) |
| `animales` | id, nombre, edad_meses, estado_salud, adopcion_estado | especie_id, refugio_id |
| `historial_medico` | id, fecha, diagnostico, tratamiento | animal_id |
| `solicitudes_adopcion` | id, fecha_solicitud, estado | animal_id, usuario_id |
| `seguimientos_post_adopcion` | id, fecha_seguimiento, observaciones, estado_animal | solicitud_id |

Cardinalidad principal: **Especie 1—N Animal** (cada animal pertenece obligatoriamente a una especie).

---

## 📡 Endpoints

### Autenticación y Usuarios
| Método | Ruta | Acceso | Códigos |
|---|---|---|---|
| POST | `/registro` · `/usuarios/registro` | Público | 201, 400 |
| POST | `/token` · `/usuarios/login` (OAuth2 form) | Público | 200, 401 |
| GET | `/usuarios/me` | Autenticado | 200, 401 |

### Especies (Entidad Principal)
| Método | Ruta | Acceso | Códigos |
|---|---|---|---|
| GET | `/especies` | Público | 200 |
| GET | `/especies/{id}` | Público | 200, 404 |
| POST | `/especies` | Admin | 201, 400, 401, 403 |
| PUT | `/especies/{id}` | Admin | 200, 400, 401, 403, 404 |
| DELETE | `/especies/{id}` *(sin animales asociados)* | Admin | 200, 400, 401, 403, 404 |
| GET | `/especies/{id}/animales` **(JOIN)** | Público | 200, 404 |

### Refugios
| Método | Ruta | Acceso | Códigos |
|---|---|---|---|
| GET | `/refugios` | Público | 200 |
| GET | `/refugios/{id}` | Público | 200, 404 |
| POST | `/refugios` | Admin | 201, 400, 401, 403 |
| PUT | `/refugios/{id}` | Admin | 200, 400, 401, 403, 404 |
| DELETE | `/refugios/{id}` | Admin | 200, 400, 401, 403, 404 |

### Animales (Entidad Dependiente)
| Método | Ruta | Acceso | Códigos |
|---|---|---|---|
| GET | `/animales` | Público | 200 |
| GET | `/animales/{id}` | Público | 200, 404 |
| POST | `/animales` | Autenticado | 201, 400, 401 |
| PUT | `/animales/{id}` | Autenticado | 200, 400, 401, 404 |
| DELETE | `/animales/{id}` | Admin | 200, 401, 403, 404 |

### Historial Médico
| Método | Ruta | Acceso | Códigos |
|---|---|---|---|
| GET | `/animales/{id}/historial` | Autenticado | 200, 401, 404 |
| POST | `/historiales-medicos` | Autenticado | 201, 400, 401 |
| PUT | `/historiales-medicos/{id}` | Autenticado | 200, 400, 401, 404 |

### Solicitudes de Adopción
| Método | Ruta | Acceso | Códigos |
|---|---|---|---|
| GET | `/solicitudes` | Admin/Voluntario | 200, 401, 403 |
| POST | `/solicitudes` | Autenticado | 201, 400, 401 |
| PUT | `/solicitudes/{id}/estado` | Admin | 200, 400, 401, 403, 404 |

### Seguimiento Post-Adopción
| Método | Ruta | Acceso | Códigos |
|---|---|---|---|
| GET | `/solicitudes/{id}/seguimientos` | Autenticado | 200, 401, 404 |
| POST | `/seguimientos` | Autenticado | 201, 400, 401 |

---

## 🚀 Ejecución Local

```bash
# 1. Clonar el repositorio
git clone https://github.com/ThomasIsaza04/Tienda-API.git
cd Tienda-API

# 2. Crear y activar entorno virtual (Windows PowerShell)
python -m venv venv
.\venv\Scripts\activate

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Iniciar el servidor
uvicorn main:app --reload
```

El servidor corre en `http://127.0.0.1:8000` — Documentación Swagger: `http://127.0.0.1:8000/docs`

> 💡 La primera vez que se ejecuta, se crea automáticamente `refugio.db` con datos semilla (roles, usuarios demo, especies, refugios y animales).

### Flujo de prueba rápido en `/docs`

1. `POST /usuarios/login` (o botón **Authorize**) con `admin@refugio.com` / `admin123`.
2. Crear una especie: `POST /especies` → `{"nombre": "Reptil", "descripcion": "..."}`.
3. Registrar un animal: `POST /animales` con `especie_id` y `refugio_id` válidos.
4. Consultar el catálogo público: `GET /especies/1/animales`.
5. Enviar una adopción: `POST /solicitudes` con token de adoptante.
6. Aprobarla como admin: `PUT /solicitudes/1/estado` → `{"estado": "Aprobada"}`.
7. Registrar seguimiento: `POST /seguimientos`.

---

## ✅ Escenarios de Error Cubiertos

| Escenario | Request esperado | Código |
|---|---|---|
| Registro con correo duplicado | `POST /usuarios/registro` dos veces | 400 |
| Login con credenciales incorrectas | `POST /usuarios/login` | 401 |
| Crear animal sin token | `POST /animales` sin Authorization | 401 |
| Eliminar animal siendo voluntario | `DELETE /animales/1` con token voluntario | 403 |
| Crear animal con especie inexistente | `POST /animales` con `especie_id: 999` | 400 |
| Consultar recurso inexistente | `GET /especies/99` | 404 |
| Eliminar especie con animales | `DELETE /especies/1` (con animales) | 400 |
| Seguimiento de solicitud no aprobada | `POST /seguimientos` (solicitud Pendiente) | 400 |
| Email con formato inválido | `POST /usuarios/registro` con email mal formado | 422 |