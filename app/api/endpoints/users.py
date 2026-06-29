"""
api/endpoints/users.py
----------------------
Endpoints de gestión de usuarios.

Rutas:
    POST /api/v1/users/create           →  Crea un nuevo usuario estándar (solo Admin).
    POST /api/v1/users/change-password  →  Cambia la contraseña de un usuario.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_admin
from app.core.security import hash_password, verify_password
from app.db.session import get_db
from app.models.user import User
from app.schemas.response import SuccessResponse
from app.schemas.user import ChangePasswordRequest, UserCreateRequest, UserResponse

router = APIRouter()


@router.post(
    "/create",
    response_model=SuccessResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear nuevo usuario (solo Admin)",
    description=(
        "Crea un nuevo usuario estándar en el sistema.\n\n"
        "**Requiere**: Token JWT de administrador en el header "
        "`Authorization: Bearer <token>`.\n\n"
        "La contraseña se almacena hasheada con bcrypt. "
        "El username y el email deben ser únicos."
    ),
)
async def create_user(
    body: UserCreateRequest,
    db: AsyncSession = Depends(get_db),
    _admin: dict = Depends(require_admin),
) -> SuccessResponse:
    """
    Crea un nuevo usuario estándar en la base de datos.

    Solo el administrador (token con role='admin') puede acceder a este endpoint.

    Flujo:
    1. Verifica que el username no esté en uso.
    2. Verifica que el email (si se provee) no esté en uso.
    3. Hashea la contraseña con bcrypt.
    4. Persiste el nuevo usuario en la DB.

    Args:
        body:   Datos del nuevo usuario (username, password, email).
        db:     Sesión de base de datos (inyectada).
        _admin: Payload del token admin (inyectado por require_admin).

    Returns:
        SuccessResponse con los datos del usuario creado.

    Raises:
        HTTPException 409: Si el username o email ya existen.
    """

    # ── Verificar username único ─────────────────────────────────────────────
    existing_username = await db.execute(
        select(User).where(User.username == body.username)
    )
    if existing_username.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"El username '{body.username}' ya está en uso.",
        )

    # ── Verificar email único (si se provee) ─────────────────────────────────
    if body.email:
        existing_email = await db.execute(
            select(User).where(User.email == body.email)
        )
        if existing_email.scalar_one_or_none() is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"El email '{body.email}' ya está registrado.",
            )

    # ── Crear y persistir el usuario ─────────────────────────────────────────
    new_user = User(
        username=body.username,
        email=body.email,
        hashed_password=hash_password(body.password),
        is_active=True,
        role="user",
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)

    user_data = UserResponse.model_validate(new_user)

    return SuccessResponse(
        message=f"Usuario '{new_user.username}' creado exitosamente.",
        data=user_data.model_dump(),
    )


# ── POST /api/v1/users/change-password ──────────────────────────────────────

@router.post(
    "/change-password",
    response_model=SuccessResponse,
    summary="Cambiar contraseña de usuario",
    description=(
        "Cambia la contraseña de un usuario estándar.\n\n"
        "**Requiere**: Token JWT válido (admin o usuario estándar).\n\n"
        "**Reglas:**\n"
        "- **Usuario estándar**: solo puede cambiar su **propia** contraseña. "
        "Debe enviar `password_actual` para verificación.\n"
        "- **Admin**: puede cambiar la contraseña de **cualquier** usuario. "
        "El campo `password_actual` es ignorado.\n\n"
        "> ⚠️ El administrador del sistema no tiene contraseña en la base de datos, "
        "por lo que este endpoint **no aplica** para el usuario `admin`."
    ),
)
async def change_password(
    body: ChangePasswordRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
) -> SuccessResponse:
    """
    Cambia la contraseña de un usuario estándar.

    Flujo:
    1. Busca el usuario objetivo en la DB.
    2. Si el solicitante es un usuario estándar:
       a. Verifica que el username objetivo sea el suyo propio.
       b. Verifica que 'password_actual' sea correcto.
    3. Si el solicitante es admin: omite las verificaciones anteriores.
    4. Hashea la nueva contraseña y la persiste.

    Args:
        body:         Datos del cambio (username, password_actual, password_nuevo).
        db:           Sesión de base de datos (inyectada).
        current_user: Payload del JWT (inyectado por get_current_user).

    Returns:
        SuccessResponse confirmando el cambio.

    Raises:
        HTTPException 400: Si la contraseña actual es incorrecta.
        HTTPException 403: Si un usuario estándar intenta cambiar la contraseña de otro.
        HTTPException 404: Si el usuario objetivo no existe.
    """

    is_admin = current_user.get("role") == "admin"

    # ── Verificar que el usuario objetivo existe ─────────────────────────────
    result = await db.execute(
        select(User).where(User.username == body.username)
    )
    target_user: User | None = result.scalar_one_or_none()

    if target_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No se encontró el usuario '{body.username}'.",
        )

    # ── Validaciones para usuario estándar ──────────────────────────────────
    if not is_admin:
        # Solo puede cambiar su propia contraseña
        if current_user["sub"] != body.username:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tenés permiso para cambiar la contraseña de otro usuario.",
            )

        # Debe proveer la contraseña actual
        if not body.password_actual:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Debés proveer tu contraseña actual para realizar el cambio.",
            )

        # Verificar que la contraseña actual sea correcta
        if not verify_password(body.password_actual, target_user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La contraseña actual es incorrecta.",
            )

    # ── Actualizar la contraseña ─────────────────────────────────────────────
    target_user.hashed_password = hash_password(body.password_nuevo)
    await db.commit()

    return SuccessResponse(
        message=f"Contraseña del usuario '{body.username}' actualizada exitosamente.",
        data={"username": body.username},
    )
