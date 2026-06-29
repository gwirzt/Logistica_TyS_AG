"""
schemas/user.py
---------------
Esquemas Pydantic para operaciones de gestión de usuarios.
"""

from typing import Optional
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class UserCreateRequest(BaseModel):
    """
    Cuerpo de la petición POST /api/v1/users/create.
    Solo el Admin puede usar este endpoint.

    Attributes:
        username: Nombre de usuario único (requerido).
        password: Contraseña en texto plano (será hasheada antes de guardar).
        email:    Correo electrónico (opcional).
    """

    username: str = Field(..., min_length=3, max_length=50, examples=["juan_perez"])
    password: str = Field(..., min_length=6, examples=["MiPassword123"])
    email: Optional[str] = Field(None, examples=["juan@empresa.com"])


class ChangePasswordRequest(BaseModel):
    """
    Cuerpo de la petición POST /api/v1/users/change-password.

    Reglas:
        - Usuario estándar: solo puede cambiar su propia contraseña.
          Debe proveer 'password_actual' para verificación.
        - Admin: puede cambiar la contraseña de cualquier usuario.
          El campo 'password_actual' es ignorado (no requerido).

    Attributes:
        username:        Username del usuario cuya contraseña se cambia.
        password_actual: Contraseña actual (requerida para usuarios estándar).
        password_nuevo:  Nueva contraseña (mínimo 6 caracteres).
    """

    username: str = Field(
        ..., min_length=3, max_length=50,
        examples=["juan_perez"],
        description="Username del usuario cuya contraseña se desea cambiar"
    )
    password_actual: Optional[str] = Field(
        None,
        min_length=1,
        examples=["contraseña_vieja"],
        description="Contraseña actual. Requerida si el solicitante es un usuario estándar."
    )
    password_nuevo: str = Field(
        ..., min_length=6,
        examples=["NuevaContraseña123"],
        description="Nueva contraseña (mínimo 6 caracteres)"
    )


class UserResponse(BaseModel):
    """
    Datos del usuario retornados en respuestas (sin contraseña).

    Attributes:
        id:         ID del usuario en la base de datos.
        username:   Nombre de usuario.
        email:      Correo electrónico.
        is_active:  Estado del usuario.
        role:       Rol asignado.
        created_at: Fecha de creación.
    """

    id: int
    username: str
    email: Optional[str] = None
    is_active: bool
    role: str
    created_at: datetime

    model_config = {"from_attributes": True}
