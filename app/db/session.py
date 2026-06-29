"""
db/session.py
-------------
Configuración del motor de base de datos asíncrono con SQLAlchemy.
Soporta SQLite (desarrollo) y MSSQL Server (producción) según la
variable TIPO_SERVIDOR del archivo .env.
"""

from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import get_settings

settings = get_settings()

# ── Motor asíncrono ──────────────────────────────────────────────────────────
# connect_args solo aplica a SQLite para habilitar el uso en múltiples threads
_connect_args = (
    {"check_same_thread": False}
    if settings.tipo_servidor.upper() == "SQLITE"
    else {}
)

engine = create_async_engine(
    settings.database_url,
    echo=False,          # Cambiar a True para ver SQL en consola (debug)
    future=True,
    connect_args=_connect_args,
)

# ── Fábrica de sesiones ──────────────────────────────────────────────────────
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependencia FastAPI que provee una sesión de base de datos por request.
    Garantiza el cierre de la sesión al finalizar, incluso ante excepciones.

    Nota: El commit/rollback es responsabilidad de cada endpoint.
    Esta función solo garantiza que la sesión se cierre correctamente.

    Uso:
        async def my_endpoint(db: AsyncSession = Depends(get_db)):
            ...
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
