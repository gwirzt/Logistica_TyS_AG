"""
schemas/auth.py
---------------
Esquemas Pydantic para los endpoints de autenticación.
Define los contratos de entrada y salida de la API.
"""

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    """
    Cuerpo de la petición POST /api/v1/auth/login.

    Attributes:
        username: Nombre de usuario (admin o usuario estándar).
        password: Contraseña en texto plano.
                  - Admin: contraseña dinámica 'logiports+HHMM'.
                  - Usuario estándar: contraseña registrada.
    """

    username: str = Field(..., min_length=1, max_length=50, examples=["admin"])
    password: str = Field(..., min_length=1, examples=["logiports2030"])


class TokenResponse(BaseModel):
    """
    Respuesta exitosa del endpoint de login.

    Attributes:
        access_token: Token JWT firmado.
        token_type:   Tipo de token (siempre 'bearer').
        role:         Rol del usuario autenticado ('admin' o 'user').
    """

    access_token: str
    token_type: str = "bearer"
    role: str
