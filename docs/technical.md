# Documentacion Tecnica - Logistica TyS AG API

**Version:** 1.2.0
**Ultima actualizacion:** 27/06/2026 - Fase 4: Integracion AG Logistica -> TyS (Holcim)
**Framework:** FastAPI (Python 3.10+)
**Base de datos activa:** SQLite (desarrollo) / MSSQL Server (produccion)

---

## Arquitectura General

- **Patron:** Arquitectura Orientada a Eventos (EDA) interna - Pub/Sub asincrono (pendiente de implementacion completa).
- **Flujo objetivo:** API -> Event Bus -> Subscribers -> Database
- **Flujo actual:** API -> Database (directo, sin Event Bus aun)
- **Estilo:** Codigo limpio, asincrono (async/await) y documentado.
- **Protocolo:** Todos los endpoints de negocio usan exclusivamente el metodo **POST**.

---

## Estructura de Archivos

```
Logistica_TyS_AG/
app/
  main.py                        # Punto de entrada FastAPI + lifespan
  core/
    config.py                    # Pydantic Settings - variables de entorno
    security.py                  # JWT, bcrypt, contrasena dinamica admin
  db/
    session.py                   # Motor async SQLAlchemy + get_db()
  models/
    user.py                      # Modelo ORM tabla users
    transporte.py                # Modelo ORM tabla transportes
    ag.py                        # Modelos ORM: envios_semanales, viajes_facturacion,
                                 #              viajes_liquidacion, anticipos_combustible
  schemas/
    auth.py                      # LoginRequest, TokenResponse
    response.py                  # SuccessResponse, ErrorResponse
    user.py                      # UserCreateRequest, ChangePasswordRequest, UserResponse
    ag.py                        # Schemas de los 4 endpoints AG Logistica
  api/
    deps.py                      # get_current_user, require_admin
    endpoints/
      auth.py                    # POST /api/v1/auth/login
      users.py                   # POST /api/v1/users/*
      ag.py                      # POST /api/v1/ag/* (4 endpoints)
docs/
  technical.md                   # Este documento
  user_guide.md                  # Guia de usuario
.env                             # Variables de entorno (NO commitear)
requirements.txt                 # Dependencias Python
reglas.md                        # Especificacion tecnica del proyecto
```

---

## Configuracion (app/core/config.py)

Usa Pydantic Settings para cargar variables desde .env.

| Variable | Tipo | Descripcion |
|---|---|---|
| SECRET_KEY | str | Clave secreta para firmar JWT |
| ALGORITHM | str | Algoritmo JWT (default: HS256) |
| ACCESS_TOKEN_EXPIRE_MINUTES | int | Expiracion del token (default: 60) |
| ADMIN_USERNAME | str | Username del admin (default: admin) |
| ADMIN_PASSWORD_PREFIX | str | Prefijo contrasena dinamica (default: logiports) |
| TIPO_SERVIDOR | str | SQLITE o MSSQLSERVER |
| SQLITE_URL | str | URL de conexion SQLite |
| MSSQL_HOST | str | Host del servidor MSSQL |
| MSSQL_PORT | int | Puerto MSSQL (default: 1433) |
| MSSQL_DATABASE | str | Nombre de la base de datos MSSQL |
| MSSQL_USER | str | Usuario MSSQL |
| MSSQL_PASSWORD | str | Contrasena MSSQL |
| MSSQL_DRIVER | str | Driver ODBC para MSSQL |

La propiedad settings.database_url construye automaticamente la URL segun TIPO_SERVIDOR.

---

## Seguridad (app/core/security.py)

### Contrasena Dinamica del Admin

El admin no tiene contrasena en DB. Se calcula en el momento del login:

- Formula: logiports + HH + MM (hora actual del servidor en formato 24h)
- Ejemplo: a las 14:35 la contrasena valida es logiports1435
- Tolerancia: tambien se acepta el minuto anterior (ventana ~60-120 segundos)

### JWT

- Libreria: python-jose
- Algoritmo: HS256
- Payload: { sub: username, role: admin|user, exp: timestamp }
- Header requerido: Authorization: Bearer <token>

### Hashing de contrasenas

- Libreria: passlib + bcrypt
- Solo para usuarios estandar. El admin nunca se almacena.

---

## Base de Datos

### Motor

- SQLAlchemy 2.0 async (aiosqlite para SQLite, aioodbc para MSSQL)
- Las tablas se crean automaticamente al iniciar (create_all en lifespan)

### Tablas activas

| Tabla | Archivo modelo | Descripcion |
|---|---|---|
| users | models/user.py | Usuarios estandar del sistema |
| transportes | models/transporte.py | Maestro de empresas de transporte (upsert por CUIT) |
| envios_semanales | models/ag.py | Cabecera de cada envio semanal AG -> TyS |
| viajes_facturacion | models/ag.py | JSON 1: hechos del viaje para facturar a Holcim |
| viajes_liquidacion | models/ag.py | JSON 2: viajes con tarifa del transporte |
| anticipos_combustible | models/ag.py | JSON 3: anticipos de gasoil por transporte |

### Filosofia de datos (modulo AG)

- INSERT puro, nunca UPDATE en las tablas de eventos.
- 100% autocontenido: cada tabla guarda todos los campos de su JSON, sin depender de otras.
- El remito une logicamente viajes_facturacion con viajes_liquidacion pero NO hay FK forzada.
- El monto de anticipos se guarda tal cual viene del cliente.

---

## Endpoints implementados

### Modulo: Autenticacion

#### POST /api/v1/auth/login

- Autenticacion unificada para admin y usuarios estandar.
- Admin: contrasena dinamica logiports+HHMM.
- Usuario estandar: contrasena bcrypt desde DB.
- Retorna JWT con sub (username) y role (admin|user).
- No requiere token previo.

Request:
```json
{ "username": "admin", "password": "logiports1435" }
```

Response 200:
```json
{ "access_token": "eyJ...", "token_type": "bearer", "role": "admin" }
```

Errores: 401 credenciales incorrectas | 403 usuario desactivado

---

### Modulo: Usuarios

#### POST /api/v1/users/create

- Solo admin. Crea un usuario estandar.
- Verifica unicidad de username y email.
- Hashea la contrasena con bcrypt.
- Requiere token admin.

Request:
```json
{ "username": "juan_perez", "password": "MiPass123", "email": "juan@empresa.com" }
```

Response 201:
```json
{ "success": true, "message": "Usuario creado.", "data": { "id": 1, "username": "juan_perez", ... } }
```

Errores: 401 sin token | 403 no es admin | 409 username/email ya existe

#### POST /api/v1/users/change-password

- Usuario estandar: solo puede cambiar su propia contrasena. Requiere password_actual.
- Admin: puede cambiar la contrasena de cualquier usuario. password_actual es ignorado.
- No aplica para el usuario admin (no tiene contrasena en DB).

Request (usuario estandar):
```json
{ "username": "juan_perez", "password_actual": "vieja", "password_nuevo": "nueva123" }
```

Request (admin):
```json
{ "username": "juan_perez", "password_nuevo": "nueva123" }
```

Errores: 400 contrasena actual incorrecta | 403 intento de cambiar contrasena ajena | 404 usuario no encontrado

---

### Modulo: AG Logistica - Integracion con TyS (operacion Holcim)

Flujo semanal: AG genera 3 JSON cada lunes y los envia a TyS via estos endpoints.
TyS los guarda, crea transportes faltantes por CUIT, factura a Holcim y liquida a los transportes.

Todos los endpoints requieren token JWT valido (admin o usuario estandar).

#### Opcion A: 3 endpoints separados (con prioridad de recepcion)

**[Prioridad 1] POST /api/v1/ag/viajes-facturacion**

JSON 1: hechos del viaje para que TyS facture a Holcim. AG no manda precio.
Crea el envio_semanal (estado abierto) y registra los viajes.
Retorna el envio_id que deben usar los endpoints de prioridad 2 y 3.

Request:
```json
{
  "periodo": { "desde": "2026-06-09", "hasta": "2026-06-15" },
  "viajes": [
    {
      "remito": "0001-00012345",
      "producto": "GRANOS",
      "cuit_transporte": "30711111118",
      "razon_social_transporte": "Transportes del Sur SRL",
      "chofer": "Juan Perez",
      "dni": "28111222",
      "patente_tractor": "AA123BB",
      "patente_acoplado": "AA124BB",
      "kg": 30000,
      "km": 420,
      "origen": "Planta Holcim Cordoba",
      "destino": "Obra Ruta 9 km 312",
      "fecha_carga_real": "2026-06-10T08:30:00-03:00",
      "fecha_descarga_real": "2026-06-10T14:10:00-03:00"
    }
  ]
}
```

Response 201:
```json
{
  "ok": true,
  "envio_id": 1,
  "recibidos": 1,
  "mensaje": "Envio id=1 creado para 2026-06-09/2026-06-15. 1 viaje(s) registrados. Use envio_id=1 en los siguientes endpoints.",
  "advertencias": []
}
```

Errores: 401 sin token

**[Prioridad 2] POST /api/v1/ag/viajes-liquidacion**

JSON 2: mismos viajes agrupados por CUIT con tarifa a pagar al proveedor.
Requiere el envio_id retornado por el endpoint de prioridad 1.
Hace upsert de transportes e inserta en viajes_liquidacion.

Request:
```json
{
  "envio_id": 1,
  "periodo": { "desde": "2026-06-09", "hasta": "2026-06-15" },
  "transportes": [
    {
      "cuit_transporte": "30711111118",
      "razon_social_transporte": "Transportes del Sur SRL",
      "viajes": [
        { "remito": "0001-00012345", "kg": 30000, "km": 420, "tarifa_transporte": 850000 }
      ]
    }
  ]
}
```

Response 201:
```json
{ "ok": true, "envio_id": 1, "recibidos": 1, "mensaje": "1 viaje(s) de liquidacion registrados.", "advertencias": [] }
```

Errores: 401 sin token | 404 envio_id no existe | 409 envio ya cerrado

**[Prioridad 3] POST /api/v1/ag/anticipos**

JSON 3: anticipos de gasoil entregados por transporte para que TyS los descuente de la liquidacion.
Requiere el envio_id. Al finalizar marca el envio como cerrado.
El campo monto se guarda tal cual viene. Si difiere de litros x valor_litro se avisa en advertencias (no bloqueante).

Request:
```json
{
  "envio_id": 1,
  "periodo": { "desde": "2026-06-09", "hasta": "2026-06-15" },
  "anticipos": [
    {
      "cuit_transporte": "30711111118",
      "fecha": "2026-06-10",
      "litros": 200,
      "valor_litro": 1100,
      "monto": 220000,
      "estacion_servicio": "YPF Ruta 9 km 300"
    }
  ]
}
```

Response 201:
```json
{ "ok": true, "envio_id": 1, "recibidos": 1, "mensaje": "1 anticipo(s) registrados. Envio cerrado.", "advertencias": [] }
```

Errores: 401 sin token | 404 envio_id no existe | 409 envio ya cerrado

#### Opcion B: 1 endpoint unificado (los 3 JSON juntos)

**POST /api/v1/ag/envio-semanal**

Recibe los 3 JSON en una sola llamada atomica. Si cualquier paso falla se hace rollback completo.
Orden interno garantizado: facturacion -> liquidacion -> anticipos -> cierre.

Request:
```json
{
  "periodo": { "desde": "2026-06-09", "hasta": "2026-06-15" },
  "viajes_facturacion": [ ...igual que JSON 1... ],
  "transportes_liquidacion": [ ...igual que JSON 2... ],
  "anticipos": [ ...igual que JSON 3... ]
}
```

Response 201:
```json
{
  "ok": true,
  "envio_id": 2,
  "recibidos": 5,
  "mensaje": "Envio semanal completo procesado (id=2) | Facturacion: 2 viaje(s) | Liquidacion: 2 viaje(s) | Anticipos: 1 registro(s). Envio cerrado.",
  "advertencias": []
}
```

---

## Logica de Transportes (upsert automatico)

En todos los endpoints del modulo AG:
- Si el CUIT del transporte no existe en la tabla transportes -> INSERT automatico.
- Si el CUIT ya existe y la razon_social cambio -> UPDATE razon_social + updated_at.
- En el endpoint de anticipos, si el CUIT no viene con razon_social se crea con placeholder.

---

## Dependencias (requirements.txt)

| Paquete | Version | Uso |
|---|---|---|
| fastapi | 0.111.0 | Framework web |
| uvicorn[standard] | 0.29.0 | Servidor ASGI |
| sqlalchemy | 2.0.30 | ORM async |
| aiosqlite | 0.20.0 | Driver async SQLite |
| python-jose[cryptography] | 3.3.0 | JWT |
| passlib[bcrypt] | 1.7.4 | Hashing de contrasenas |
| pydantic-settings | 2.2.1 | Variables de entorno |
| python-dotenv | 1.0.1 | Carga de .env |
| aioodbc | 0.5.0 | Driver async MSSQL |
| pyodbc | 5.1.0 | Driver ODBC base |

---

## Como Ejecutar

```powershell
# 1. Activar entorno virtual (Windows)
.\venv\Scripts\Activate.ps1

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Configurar .env

# 4. Iniciar servidor
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

---

## Proximas Fases (Pendiente)

- [ ] Event Bus interno (Pub/Sub asincrono) - refactorizacion arquitectural
- [ ] Gestion de usuarios: listar, activar/desactivar
- [ ] Liquidacion de retorno TyS -> AG (fase 2 del PDF ag.pdf)
- [ ] Migracion a MSSQL Server en produccion
- [ ] Tests unitarios e integracion
