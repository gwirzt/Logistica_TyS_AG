# Estado Actual - Logistica TyS AG API

**Fecha de actualizacion:** 27/06/2026
**Version de la API:** 1.2.0
**Fase completada:** Fase 4 — Integracion AG Logistica -> TyS (operacion Holcim)
**Estado general:** Funcional

---

## Resumen Ejecutivo

La API REST de Logistica TyS AG esta operativa con tres modulos activos:
autenticacion, gestion de usuarios e integracion AG Logistica -> TyS (operacion Holcim).
El modulo de integracion AG implementa 4 endpoints para recibir el envio semanal de viajes
y anticipos de combustible, con dos modalidades: 3 endpoints separados por prioridad
y 1 endpoint unificado que recibe los 3 JSON en una sola llamada atomica.
Corre sobre FastAPI + Python 3.10 con base de datos SQLite activa en desarrollo.

---

## Funcionalidades Implementadas

### Modulo: Autenticacion (/api/v1/auth)

| Metodo | Endpoint | Auth requerida | Roles | Estado |
|--------|----------|----------------|-------|--------|
| POST | /api/v1/auth/login | No | - | Implementado |

**Detalle:**
- Login unificado para administrador y usuarios estandar.
- Admin: contrasena dinamica calculada en el servidor: logiports + HHMM
  (hora y minuto actuales en formato 24h). Se acepta tambien el minuto anterior como tolerancia.
- Usuario estandar: contrasena almacenada con hash bcrypt.
- Retorna un token JWT con los campos sub (username) y role (admin / user).
- Token con expiracion configurable (default: 60 minutos).

---

### Modulo: Usuarios (/api/v1/users)

| Metodo | Endpoint | Auth requerida | Roles | Estado |
|--------|----------|----------------|-------|--------|
| POST | /api/v1/users/create | Si | Solo admin | Implementado |
| POST | /api/v1/users/change-password | Si | admin + user | Implementado |

**Detalle - create:**
- Solo el administrador puede crear usuarios estandar.
- Verifica unicidad de username y email antes de persistir.
- La contrasena se hashea con bcrypt antes de guardar.
- Campos: username (requerido), password (requerido), email (opcional).

**Detalle - change-password:**
- Usuario estandar: solo puede cambiar su propia contrasena. Debe enviar password_actual.
- Admin: puede cambiar la contrasena de cualquier usuario. El campo password_actual es ignorado.
- No aplica para el usuario admin (no tiene contrasena en la base de datos).

---

### Health Check

| Metodo | Endpoint | Auth requerida | Estado |
|--------|----------|----------------|--------|
| GET | / | No | Implementado |

Retorna estado, nombre, version y link a la documentacion.

---

## Modulos Eliminados

| Modulo | Motivo | Estado |
|--------|--------|--------|
| Combustible (/api/v1/fuel/*) | Rediseno completo requerido | ELIMINADO 27/06/2026 |

Archivos eliminados:
- app/api/endpoints/fuel.py
- app/models/fuel.py
- app/schemas/fuel.py

Tablas eliminadas de la base de datos:
- fuel_batches
- fuel_tickets

---

## Arquitectura e Infraestructura

### Stack Tecnologico

| Componente | Tecnologia | Version |
|------------|------------|---------|
| Framework | FastAPI | 0.111.0 |
| Servidor ASGI | Uvicorn | 0.29.0 |
| ORM | SQLAlchemy (async) | 2.0.30 |
| Base de datos activa | SQLite + aiosqlite | 0.20.0 |
| Base de datos produccion | MSSQL Server (aioodbc) | - |
| JWT | python-jose | 3.3.0 |
| Hashing | passlib + bcrypt | 1.7.4 / 4.0.1 |
| Configuracion | pydantic-settings | 2.2.1 |

### Base de Datos

- Activa actualmente: SQLite -> archivo logistica.db en la raiz del proyecto.
- Para cambiar a MSSQL Server: editar .env -> TIPO_SERVIDOR=MSSQLSERVER y completar credenciales.

### Tablas activas

| Tabla | Descripcion |
|-------|-------------|
| users | Usuarios estandar del sistema |
| transportes | Maestro de empresas de transporte (upsert por CUIT) |
| envios_semanales | Cabecera de cada envio semanal AG -> TyS |
| viajes_facturacion | JSON 1: hechos del viaje para facturar a Holcim |
| viajes_liquidacion | JSON 2: viajes con tarifa al proveedor por transporte |
| anticipos_combustible | JSON 3: anticipos de gasoil entregados por transporte |

### Seguridad

- Todos los endpoints protegidos requieren Authorization: Bearer <token> en el header.
- Dos dependencias reutilizables: get_current_user (cualquier token valido) y require_admin (solo admin).
- CORS habilitado para todos los origenes (*). Restringir en produccion.
- El usuario admin no existe en la base de datos; su autenticacion es 100% dinamica.

---

## Como Iniciar la API

### Requisitos previos
- Python 3.10 o superior instalado.
- Entorno virtual venv creado en la raiz del proyecto.

### Pasos

```powershell
# 1. Activar el entorno virtual (Windows PowerShell)
.\venv\Scripts\Activate.ps1

# 2. Instalar dependencias (solo la primera vez o si se agregaron nuevas)
pip install -r requirements.txt

# 3. Verificar / editar el archivo .env con los valores correctos

# 4. Iniciar el servidor de desarrollo
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### URLs disponibles tras el inicio

| Recurso | URL |
|---------|-----|
| API (raiz / health check) | http://localhost:8000/ |
| Documentacion Swagger UI | http://localhost:8000/docs |
| Documentacion ReDoc | http://localhost:8000/redoc |

### Contrasena del admin para hacer login

La contrasena del admin se calcula en el momento del login con la hora del servidor:

```
logiports + HH + MM
```

Ejemplo: Si son las 14:35, la contrasena es logiports1435.

---

## Pendientes / Proximas Fases

| # | Funcionalidad | Estado |
|---|---------------|--------|
| 1 | Modulo Combustible - rediseno completo | PENDIENTE (en diseno) |
| 2 | Event Bus interno (Pub/Sub asincrono) | Pendiente |
| 3 | Listar usuarios (solo admin) | Pendiente |
| 4 | Activar / Desactivar usuarios (solo admin) | Pendiente |
| 5 | Otros modulos de negocio (envios, logistica) | Pendiente |
| 6 | Migracion a MSSQL Server en produccion | Pendiente (infraestructura lista) |
| 7 | Tests unitarios e integracion | Pendiente |

---

## Estructura de Archivos del Proyecto

```
Logistica_TyS_AG/
+-- app/
|   +-- main.py                    # Punto de entrada FastAPI
|   +-- core/
|   |   +-- config.py              # Pydantic Settings
|   |   +-- security.py            # JWT, bcrypt, contrasena dinamica admin
|   +-- db/
|   |   +-- session.py             # Motor async SQLAlchemy
|   +-- models/
|   |   +-- user.py                # Modelo ORM tabla users
|   +-- schemas/
|   |   +-- auth.py                # LoginRequest, TokenResponse
|   |   +-- response.py            # SuccessResponse, ErrorResponse
|   |   +-- user.py                # UserCreateRequest, ChangePasswordRequest
|   +-- api/
|       +-- deps.py                # get_current_user, require_admin
|       +-- endpoints/
|           +-- auth.py            # POST /api/v1/auth/login
|           +-- users.py           # POST /api/v1/users/*
|           +-- ag.py              # 4 endpoints POST /api/v1/ag/*
|   +-- models/
|   |   +-- transporte.py          # Maestro transportes (upsert por CUIT)
|   |   +-- ag.py                  # EnvioSemanal, ViajeFacturacion, ViajeLiquidacion, AnticipoCombus
|   +-- schemas/
|   |   +-- ag.py                  # Schemas de los 4 endpoints AG

### Modulo: AG Logistica - Integracion con TyS (/api/v1/ag)

| Metodo | Endpoint | Auth | Roles | Prioridad | Estado |
|--------|----------|------|-------|-----------|--------|
| POST | /api/v1/ag/viajes-facturacion | Si | admin+user | 1 - Crea envio + JSON 1 | Implementado |
| POST | /api/v1/ag/viajes-liquidacion | Si | admin+user | 2 - JSON 2 (requiere envio_id) | Implementado |
| POST | /api/v1/ag/anticipos | Si | admin+user | 3 - JSON 3, cierra envio | Implementado |
| POST | /api/v1/ag/envio-semanal | Si | admin+user | Unificado atomico | Implementado |

**Filosofia de diseno:**
- INSERT puro, nunca UPDATE en las tablas de eventos.
- 100% autocontenido: cada tabla guarda todos los campos de su JSON.
- Transportes: upsert automatico por CUIT en cada endpoint.
- monto de anticipos: se guarda tal cual viene; aviso si difiere de litros x valor_litro.
- Envio estado: abierto (al crearse) -> cerrado (al recibir anticipos o endpoint unificado).

+-- docs/
|   +-- technical.md
|   +-- user_guide.md
+-- estado_actual.md               # Este documento
+-- .env                           # Variables de entorno
+-- requirements.txt               # Dependencias Python
+-- logistica.db                   # Base de datos SQLite
+-- reglas.md                      # Especificacion tecnica
```
