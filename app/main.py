"""
main.py
-------
Punto de entrada de la aplicacion FastAPI.

Responsabilidades:
  - Crear la instancia de FastAPI con metadata para Swagger UI.
  - Registrar todos los routers de la API.
  - Crear las tablas de la base de datos al iniciar (lifespan).
  - Configurar CORS y middleware global.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.endpoints import ag, auth, users
from app.core.config import get_settings
from app.db.session import engine
from app.models import ag as _ag_models  # noqa: F401 - registra tablas en Base.metadata
from app.models import transporte as _transporte_models  # noqa: F401
from app.models.user import Base

settings = get_settings()


# lifespan
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Gestiona el ciclo de vida de la aplicacion.
    Al iniciar crea todas las tablas si no existen.
    Al cerrar cierra el motor de base de datos limpiamente.
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


# Instancia principal de FastAPI
app = FastAPI(
    title="Logistica TyS AG - API",
    description=(
        "API REST para el sistema de logistica TyS AG.\n\n"
        "## Autenticacion\n"
        "Todos los endpoints protegidos requieren un token JWT en el header:\n"
        "`Authorization: Bearer <token>`\n\n"
        "## Roles\n"
        "- **admin**: Acceso total. Login con contrasena dinamica.\n"
        "- **user**: Acceso estandar. Creado por el admin."
    ),
    version="1.1.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Registro de routers
API_PREFIX = "/api/v1"

app.include_router(
    auth.router,
    prefix=f"{API_PREFIX}/auth",
    tags=["Autenticacion"],
)

app.include_router(
    users.router,
    prefix=f"{API_PREFIX}/users",
    tags=["Usuarios"],
)

app.include_router(
    ag.router,
    prefix=f"{API_PREFIX}/ag",
    tags=["AG Logistica"],
)


# Health check
@app.get("/", tags=["Health"], summary="Estado de la API")
async def root():
    """Endpoint de verificacion de estado de la API."""
    return {
        "status": "online",
        "app": "Logistica TyS AG API",
        "version": "1.1.0",
        "docs": "/docs",
    }
