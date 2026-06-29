"""
api/deps.py
-----------
Dependencias comunes de FastAPI.
Provee funciones reutilizables para inyección de dependencias,
principalmente la validación del token JWT y la obtención del usuario actual.
"""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.security import decode_access_token

# Esquema de seguridad Bearer para Swagger UI
bearer_scheme = HTTPBearer()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> dict:
    """
    Dependencia que valida el token JWT del header Authorization.

    Extrae y verifica el token Bearer. Si es válido, retorna el payload
    con los datos del usuario (sub, role). Si es inválido o expirado,
    lanza HTTP 401.

    Args:
        credentials: Credenciales extraídas automáticamente del header
                     'Authorization: Bearer <token>'.

    Returns:
        dict con claves 'sub' (username) y 'role'.

    Raises:
        HTTPException 401: Si el token es inválido, expirado o malformado.
    """
    token = credentials.credentials
    payload = decode_access_token(token)

    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido o expirado.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return payload


def require_admin(
    current_user: dict = Depends(get_current_user),
) -> dict:
    """
    Dependencia que verifica que el usuario autenticado tenga rol 'admin'.

    Debe usarse en endpoints exclusivos del administrador.

    Args:
        current_user: Payload del token JWT (inyectado por get_current_user).

    Returns:
        El mismo payload si el rol es 'admin'.

    Raises:
        HTTPException 403: Si el usuario no tiene rol de administrador.
    """
    if current_user.get("role") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acceso denegado. Se requiere rol de administrador.",
        )
    return current_user
