"""
models/ag.py - Modelos AG Logistica -> TyS (operacion Holcim).
Filosofia: INSERT puro, nunca UPDATE. 100% autocontenido por tabla.
"""

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, ForeignKey, Integer, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.user import Base


class EnvioSemanal(Base):
    """Cabecera del lote semanal. Estado: abierto -> cerrado."""

    __tablename__ = "envios_semanales"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    periodo_desde: Mapped[date] = mapped_column(Date, nullable=False)
    periodo_hasta: Mapped[date] = mapped_column(Date, nullable=False)
    estado: Mapped[str] = mapped_column(String(20), default="abierto", nullable=False)
    created_by: Mapped[str] = mapped_column(String(50), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    def __repr__(self) -> str:
        return f"<EnvioSemanal id={self.id} {self.periodo_desde}/{self.periodo_hasta} '{self.estado}'>"


class ViajeFacturacion(Base):
    """JSON 1: hechos del viaje para facturar a Holcim. INSERT puro."""

    __tablename__ = "viajes_facturacion"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    envio_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("envios_semanales.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    remito: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    producto: Mapped[str] = mapped_column(String(100), nullable=False)
    cuit_transporte: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    razon_social_transporte: Mapped[str] = mapped_column(String(200), nullable=False)
    chofer: Mapped[str] = mapped_column(String(150), nullable=False)
    dni: Mapped[str] = mapped_column(String(20), nullable=False)
    patente_tractor: Mapped[str] = mapped_column(String(20), nullable=False)
    patente_acoplado: Mapped[str] = mapped_column(String(20), nullable=False)
    kg: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    km: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    origen: Mapped[str] = mapped_column(String(255), nullable=False)
    destino: Mapped[str] = mapped_column(String(255), nullable=False)
    fecha_carga_real: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    fecha_descarga_real: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    def __repr__(self) -> str:
        return f"<ViajeFacturacion id={self.id} remito='{self.remito}'>"


class ViajeLiquidacion(Base):
    """JSON 2: viajes con tarifa al proveedor. INSERT puro. Une con ViajeFacturacion por (envio_id, remito)."""

    __tablename__ = "viajes_liquidacion"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    envio_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("envios_semanales.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    cuit_transporte: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    razon_social_transporte: Mapped[str] = mapped_column(String(200), nullable=False)
    remito: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    kg: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    km: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    tarifa_transporte: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)

    def __repr__(self) -> str:
        return f"<ViajeLiquidacion id={self.id} remito='{self.remito}' tarifa={self.tarifa_transporte}>"


class AnticipoCombus(Base):
    """JSON 3: anticipos de gasoil por transporte. INSERT puro. monto se guarda tal cual viene."""

    __tablename__ = "anticipos_combustible"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    envio_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("envios_semanales.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    cuit_transporte: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    fecha: Mapped[date] = mapped_column(Date, nullable=False)
    litros: Mapped[Decimal] = mapped_column(Numeric(10, 3), nullable=False)
    valor_litro: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    monto: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    estacion_servicio: Mapped[str | None] = mapped_column(String(200), nullable=True)

    def __repr__(self) -> str:
        return f"<AnticipoCombus id={self.id} cuit='{self.cuit_transporte}' monto={self.monto}>"
