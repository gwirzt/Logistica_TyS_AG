"""
api/endpoints/auth.py
---------------------
Endpoint de autenticación.

Rutas:
    POST /api/v1/auth/login  →  Login para Admin y usuarios estándar.
                                Retorna un token JWT si las credenciales son válidas.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.security import (
    create_access_token,
    verify_admin_password,
    verify_password,
)
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import LoginRequest, TokenResponse

router = APIRouter()
settings = get_settings()


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Login de usuario o administrador",
    description=(
        "Autentica al usuario y retorna un token JWT.\n\n"
        "- **Admin**: usa la contraseña dinámica `logiports+HHMM` "
        "(hora y minuto actuales del servidor).\n"
        "- **Usuario estándar**: usa su usuario y contraseña registrados."
    ),
)
async def login(
    body: LoginRequest,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """
    Endpoint de login unificado para Admin y usuarios estándar.

    Flujo:
    1. Si el username coincide con ADMIN_USERNAME → valida contraseña dinámica.
    2. Si no → busca el usuario en la DB y valida contraseña con bcrypt.
    3. En ambos casos, si la validación es exitosa → genera y retorna JWT.

    Args:
        body: Credenciales de login (username + password).
        db:   Sesión de base de datos (inyectada).

    Returns:
        TokenResponse con el JWT, tipo y rol del usuario.

    Raises:
        HTTPException 401: Si las credenciales son incorrectas.
        HTTPException 403: Si el usuario existe pero está desactivado.
    """

    # ── Caso 1: Superusuario Admin ───────────────────────────────────────────
    if body.username.lower() == settings.admin_username.lower():
        if not verify_admin_password(body.password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Credenciales de administrador incorrectas.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        token = create_access_token(subject=settings.admin_username, role="admin")
        return TokenResponse(access_token=token, role="admin")

    # ── Caso 2: Usuario estándar ─────────────────────────────────────────────
    result = await db.execute(
        select(User).where(User.username == body.username)
    )
    user: User | None = result.scalar_one_or_none()

    if user is None or not verify_password(body.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario o contraseña incorrectos.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Usuario desactivado. Contacte al administrador.",
        )

    token = create_access_token(subject=user.username, role=user.role)
    return TokenResponse(access_token=token, role=user.role)
