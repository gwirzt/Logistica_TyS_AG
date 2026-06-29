"""
schemas/ag.py
-------------
Esquemas Pydantic para los 4 endpoints de integracion AG Logistica -> TyS.

Interfaces segun PDF ag.pdf:
    JSON 1 (ViajesFacturacionRequest) -> POST /api/v1/ag/viajes-facturacion
    JSON 2 (ViajesLiquidacionRequest) -> POST /api/v1/ag/viajes-liquidacion
    JSON 3 (AnticiposRequest)         -> POST /api/v1/ag/anticipos
    Unificado (EnvioSemanalRequest)   -> POST /api/v1/ag/envio-semanal
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field


# ── Periodo (compartido por los 4 endpoints) ─────────────────────────────────

class Periodo(BaseModel):
    """Rango de fechas del envio semanal."""
    desde: date = Field(..., examples=["2026-06-09"], description="Inicio del periodo semanal")
    hasta: date = Field(..., examples=["2026-06-15"], description="Fin del periodo semanal")


# ── JSON 1: Viajes para facturar a Holcim ────────────────────────────────────

class ViajeFacturacionIn(BaseModel):
    """Un viaje individual del JSON 1. Hechos del viaje, sin precio."""

    remito: str = Field(..., min_length=1, max_length=50, examples=["0001-00012345"])
    producto: str = Field(..., min_length=1, max_length=100, examples=["GRANOS"])
    cuit_transporte: str = Field(..., min_length=10, max_length=20, examples=["30711111118"])
    razon_social_transporte: str = Field(..., min_length=1, max_length=200, examples=["Transportes del Sur SRL"])
    chofer: str = Field(..., min_length=1, max_length=150, examples=["Juan Perez"])
    dni: str = Field(..., min_length=6, max_length=20, examples=["28111222"])
    patente_tractor: str = Field(..., min_length=1, max_length=20, examples=["AA123BB"])
    patente_acoplado: str = Field(..., min_length=1, max_length=20, examples=["AA124BB"])
    kg: Decimal = Field(..., gt=0, examples=[30000], description="Kilogramos transportados")
    km: Decimal = Field(..., gt=0, examples=[420], description="Distancia real del viaje")
    origen: str = Field(..., min_length=1, max_length=255, examples=["Planta Holcim Cordoba"])
    destino: str = Field(..., min_length=1, max_length=255, examples=["Obra Ruta 9 km 312"])
    fecha_carga_real: datetime = Field(..., examples=["2026-06-10T08:30:00-03:00"])
    fecha_descarga_real: datetime = Field(..., examples=["2026-06-10T14:10:00-03:00"])


class ViajesFacturacionRequest(BaseModel):
    """Body del POST /api/v1/ag/viajes-facturacion (JSON 1)."""

    periodo: Periodo
    viajes: list[ViajeFacturacionIn] = Field(..., min_length=1, description="Lista de viajes (minimo 1)")


# ── JSON 2: Viajes por transporte a liquidar ─────────────────────────────────

class ViajeEnTransporteIn(BaseModel):
    """Un viaje dentro del bloque de un transporte en el JSON 2."""

    remito: str = Field(..., min_length=1, max_length=50, examples=["0001-00012345"])
    kg: Decimal = Field(..., gt=0, examples=[30000])
    km: Decimal = Field(..., gt=0, examples=[420])
    tarifa_transporte: Decimal = Field(..., ge=0, examples=[850000], description="Importe a pagar al transporte")


class TransporteLiquidacionIn(BaseModel):
    """Bloque de un transporte con sus viajes en el JSON 2."""

    cuit_transporte: str = Field(..., min_length=10, max_length=20, examples=["30711111118"])
    razon_social_transporte: str = Field(..., min_length=1, max_length=200, examples=["Transportes del Sur SRL"])
    viajes: list[ViajeEnTransporteIn] = Field(..., min_length=1)


class ViajesLiquidacionRequest(BaseModel):
    """Body del POST /api/v1/ag/viajes-liquidacion (JSON 2). Requiere envio_id."""

    envio_id: int = Field(..., gt=0, examples=[1], description="ID del envio semanal creado en el paso 1")
    periodo: Periodo
    transportes: list[TransporteLiquidacionIn] = Field(..., min_length=1)


# ── JSON 3: Anticipos de combustible ─────────────────────────────────────────

class AnticipoIn(BaseModel):
    """Un anticipo de combustible individual del JSON 3."""

    cuit_transporte: str = Field(..., min_length=10, max_length=20, examples=["30711111118"])
    fecha: date = Field(..., examples=["2026-06-10"])
    litros: Decimal = Field(..., gt=0, examples=[200], description="Litros de gasoil entregados")
    valor_litro: Decimal = Field(..., gt=0, examples=[1100], description="Precio del litro")
    monto: Decimal = Field(..., ge=0, examples=[220000], description="Importe del anticipo (se guarda tal cual)")
    estacion_servicio: Optional[str] = Field(None, max_length=200, examples=["YPF Ruta 9 km 300"])


class AnticiposRequest(BaseModel):
    """Body del POST /api/v1/ag/anticipos (JSON 3). Requiere envio_id."""

    envio_id: int = Field(..., gt=0, examples=[1], description="ID del envio semanal creado en el paso 1")
    periodo: Periodo
    anticipos: list[AnticipoIn] = Field(..., min_length=1)


# ── Endpoint unificado: los 3 JSON juntos ────────────────────────────────────

class EnvioSemanalRequest(BaseModel):
    """
    Body del POST /api/v1/ag/envio-semanal.
    Recibe los 3 JSON en una sola llamada. Se procesan en orden
    garantizado internamente: facturacion -> liquidacion -> anticipos.
    """

    periodo: Periodo
    viajes_facturacion: list[ViajeFacturacionIn] = Field(..., min_length=1)
    transportes_liquidacion: list[TransporteLiquidacionIn] = Field(..., min_length=1)
    anticipos: list[AnticipoIn] = Field(..., min_length=1)


# ── Respuestas ────────────────────────────────────────────────────────────────

class AckResponse(BaseModel):
    """Respuesta estandar de confirmacion de recepcion."""

    ok: bool = True
    envio_id: int
    recibidos: int = Field(..., description="Cantidad de registros persistidos")
    mensaje: str
    advertencias: list[str] = Field(default_factory=list, description="Avisos no bloqueantes (ej: monto difiere)")
