"""
models/transporte.py - Maestro de empresas de transporte (fleteros).
Identificadas por CUIT. Upsert automatico en cada recepcion de JSON.
"""

from datetime import datetime

from sqlalchemy import DateTime, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.user import Base


class Transporte(Base):
    """
    Tabla 'transportes': maestro de empresas de transporte.
    CUIT es el identificador natural. Nunca se borran.
    Si llega CUIT nuevo -> INSERT.
    Si ya existe y razon_social cambio -> UPDATE razon_social + updated_at.
    """

    __tablename__ = "transportes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    cuit: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, index=True)
    razon_social: Mapped[str] = mapped_column(String(200), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
        onupdate=func.now(), nullable=False
    )

    def __repr__(self) -> str:
        return f"<Transporte cuit='{self.cuit}' razon='{self.razon_social}'>"
