"""
security.py
-----------
Módulo central de seguridad. Contiene:
  - Hashing de contraseñas con bcrypt (passlib).
  - Generación y verificación de tokens JWT.
  - Validación de la contraseña dinámica del superusuario (Admin).
"""

from datetime import datetime, timedelta, timezone
from typing import Optional

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import get_settings

settings = get_settings()

# ── Contexto de hashing ──────────────────────────────────────────────────────
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ── Hashing de contraseñas ───────────────────────────────────────────────────

def hash_password(plain_password: str) -> str:
    """Genera el hash bcrypt de una contraseña en texto plano."""
    return pwd_context.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifica si una contraseña en texto plano coincide con su hash."""
    return pwd_context.verify(plain_password, hashed_password)


# ── Contraseña dinámica del Admin ────────────────────────────────────────────

def get_valid_admin_passwords() -> list[str]:
    """
    Genera la lista de contraseñas válidas para el Admin en el instante actual.

    Lógica:
      - Contraseña base: '{prefix}{HH}{MM}' usando la hora actual del servidor.
      - Tolerancia: también se acepta la contraseña del minuto inmediatamente
        anterior para evitar fallos por desincronización de segundos entre
        cliente y servidor (ventana de ~60-120 segundos).

    Returns:
        Lista con 1 o 2 contraseñas válidas en el momento de la llamada.
    """
    prefix = settings.admin_password_prefix
    now = datetime.now()

    # Contraseña del minuto actual
    current_password = f"{prefix}{now.strftime('%H%M')}"

    # Contraseña del minuto anterior (tolerancia)
    prev_minute = now - timedelta(minutes=1)
    previous_password = f"{prefix}{prev_minute.strftime('%H%M')}"

    return [current_password, previous_password]


def verify_admin_password(plain_password: str) -> bool:
    """
    Valida la contraseña del superusuario Admin contra las contraseñas
    dinámicas válidas (minuto actual y minuto anterior).

    Args:
        plain_password: Contraseña enviada por el cliente.

    Returns:
        True si la contraseña es válida, False en caso contrario.
    """
    valid_passwords = get_valid_admin_passwords()
    return plain_password in valid_passwords


# ── JWT ──────────────────────────────────────────────────────────────────────

def create_access_token(
    subject: str,
    role: str,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """
    Crea un token JWT firmado.

    Args:
        subject: Identificador del usuario (username).
        role:    Rol del usuario ('admin' o 'user').
        expires_delta: Tiempo de expiración personalizado. Si no se provee,
                       se usa ACCESS_TOKEN_EXPIRE_MINUTES del .env.

    Returns:
        Token JWT como string.
    """
    if expires_delta is None:
        expires_delta = timedelta(minutes=settings.access_token_expire_minutes)

    expire = datetime.now(timezone.utc) + expires_delta

    payload = {
        "sub": subject,
        "role": role,
        "exp": expire,
    }

    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def decode_access_token(token: str) -> Optional[dict]:
    """
    Decodifica y valida un token JWT.

    Args:
        token: Token JWT a decodificar.

    Returns:
        Payload del token como dict si es válido, None si es inválido o expirado.
    """
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm],
        )
        return payload
    except JWTError:
        return None
