"""
models/user.py
--------------
Modelo SQLAlchemy para la tabla de usuarios estándar.
El superusuario (admin) NO se almacena en la base de datos;
su autenticación es completamente dinámica.
"""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Clase base para todos los modelos ORM de la aplicación."""
    pass


class User(Base):
    """
    Tabla 'users': almacena los usuarios estándar creados por el Admin.

    Columns:
        id          : Clave primaria autoincremental.
        username    : Nombre de usuario único (login).
        email       : Correo electrónico único (opcional pero recomendado).
        hashed_password: Contraseña hasheada con bcrypt.
        is_active   : Indica si el usuario puede autenticarse.
        role        : Rol del usuario (por ahora siempre 'user').
        created_at  : Timestamp de creación (UTC, automático).
    """

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    email: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    role: Mapped[str] = mapped_column(String(20), default="user", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    def __repr__(self) -> str:
        return f"<User id={self.id} username='{self.username}' role='{self.role}'>"
