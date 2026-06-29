"""
api/endpoints/ag.py
-------------------
4 endpoints de integracion AG Logistica -> TyS (operacion Holcim).
Envio semanal de viajes y anticipos de combustible.

Endpoints:
    POST /api/v1/ag/envio-semanal        Opcion A: recibe los 3 JSON juntos.
    POST /api/v1/ag/viajes-facturacion   Prioridad 1: crea envio + JSON 1.
    POST /api/v1/ag/viajes-liquidacion   Prioridad 2: JSON 2 (requiere envio_id).
    POST /api/v1/ag/anticipos            Prioridad 3: JSON 3 (requiere envio_id).

Filosofia:
    - Solo INSERT, nunca UPDATE en las tablas de eventos.
    - Transportes: upsert por CUIT en cada endpoint.
    - monto de anticipos: se guarda tal cual; se avisa si difiere de litros x valor_litro.
"""

from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.ag import AnticipoCombus, EnvioSemanal, ViajeFacturacion, ViajeLiquidacion
from app.models.transporte import Transporte
from app.schemas.ag import (
    AckResponse,
    AnticipoIn,
    AnticiposRequest,
    EnvioSemanalRequest,
    TransporteLiquidacionIn,
    ViajeFacturacionIn,
    ViajesFacturacionRequest,
    ViajesLiquidacionRequest,
)

router = APIRouter()


# ── Helper: upsert de transportes ────────────────────────────────────────────

async def _upsert_transportes(
    db: AsyncSession,
    pares: list[tuple[str, str]],
) -> None:
    """
    Recibe una lista de (cuit, razon_social) y hace upsert en la tabla transportes.
    Si el CUIT no existe -> INSERT.
    Si existe y razon_social cambio -> UPDATE razon_social + updated_at.
    """
    for cuit, razon_social in pares:
        result = await db.execute(select(Transporte).where(Transporte.cuit == cuit))
        transporte = result.scalar_one_or_none()
        if transporte is None:
            db.add(Transporte(cuit=cuit, razon_social=razon_social))
        elif transporte.razon_social != razon_social:
            transporte.razon_social = razon_social


# ── Helper: procesar JSON 1 ───────────────────────────────────────────────────

async def _insertar_viajes_facturacion(
    db: AsyncSession,
    envio_id: int,
    viajes: list[ViajeFacturacionIn],
) -> int:
    """Inserta todos los viajes de facturacion y retorna la cantidad insertada."""
    for v in viajes:
        db.add(ViajeFacturacion(
            envio_id=envio_id,
            remito=v.remito,
            producto=v.producto,
            cuit_transporte=v.cuit_transporte,
            razon_social_transporte=v.razon_social_transporte,
            chofer=v.chofer,
            dni=v.dni,
            patente_tractor=v.patente_tractor,
            patente_acoplado=v.patente_acoplado,
            kg=v.kg,
            km=v.km,
            origen=v.origen,
            destino=v.destino,
            fecha_carga_real=v.fecha_carga_real,
            fecha_descarga_real=v.fecha_descarga_real,
        ))
    return len(viajes)


# ── Helper: procesar JSON 2 ───────────────────────────────────────────────────

async def _insertar_viajes_liquidacion(
    db: AsyncSession,
    envio_id: int,
    transportes: list[TransporteLiquidacionIn],
) -> int:
    """Inserta todos los viajes de liquidacion (aplanando transportes -> viajes)."""
    total = 0
    for t in transportes:
        for v in t.viajes:
            db.add(ViajeLiquidacion(
                envio_id=envio_id,
                cuit_transporte=t.cuit_transporte,
                razon_social_transporte=t.razon_social_transporte,
                remito=v.remito,
                kg=v.kg,
                km=v.km,
                tarifa_transporte=v.tarifa_transporte,
            ))
            total += 1
    return total


# ── Helper: procesar JSON 3 ───────────────────────────────────────────────────

async def _insertar_anticipos(
    db: AsyncSession,
    envio_id: int,
    anticipos: list[AnticipoIn],
) -> tuple[int, list[str]]:
    """
    Inserta anticipos de combustible.
    Retorna (cantidad_insertada, lista_de_advertencias).
    Advertencia si monto != litros x valor_litro (no bloqueante).
    """
    advertencias: list[str] = []
    for a in anticipos:
        monto_calculado = (a.litros * a.valor_litro).quantize(Decimal("0.01"))
        if monto_calculado != a.monto.quantize(Decimal("0.01")):
            advertencias.append(
                f"Anticipo cuit={a.cuit_transporte} fecha={a.fecha}: "
                f"monto enviado={a.monto} difiere del calculado "
                f"({a.litros} x {a.valor_litro} = {monto_calculado}). "
                f"Se guarda el valor enviado."
            )
        db.add(AnticipoCombus(
            envio_id=envio_id,
            cuit_transporte=a.cuit_transporte,
            fecha=a.fecha,
            litros=a.litros,
            valor_litro=a.valor_litro,
            monto=a.monto,
            estacion_servicio=a.estacion_servicio,
        ))
    return len(anticipos), advertencias


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINT 1 — PRIORIDAD 1: Viajes para facturar a Holcim (JSON 1)
# ══════════════════════════════════════════════════════════════════════════════

@router.post(
    "/viajes-facturacion",
    response_model=AckResponse,
    status_code=status.HTTP_201_CREATED,
    summary="[Prioridad 1] Viajes para facturar a Holcim (JSON 1)",
    description=(
        "Recibe el JSON 1: hechos de cada viaje realizado.\n\n"
        "Crea el envio semanal, hace upsert de transportes e inserta los viajes.\n\n"
        "**Retorna** el `envio_id` necesario para los endpoints de Prioridad 2 y 3.\n\n"
        "**Requiere**: Token JWT valido."
    ),
)
async def recibir_viajes_facturacion(
    body: ViajesFacturacionRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
) -> AckResponse:
    # 1. Crear envio semanal
    envio = EnvioSemanal(
        periodo_desde=body.periodo.desde,
        periodo_hasta=body.periodo.hasta,
        estado="abierto",
        created_by=current_user["sub"],
    )
    db.add(envio)
    await db.flush()

    # 2. Upsert transportes
    pares = [(v.cuit_transporte, v.razon_social_transporte) for v in body.viajes]
    await _upsert_transportes(db, pares)

    # 3. Insertar viajes
    total = await _insertar_viajes_facturacion(db, envio.id, body.viajes)
    await db.commit()

    return AckResponse(
        envio_id=envio.id,
        recibidos=total,
        mensaje=(
            f"Envio id={envio.id} creado para {body.periodo.desde}/{body.periodo.hasta}. "
            f"{total} viaje(s) de facturacion registrados. "
            f"Use envio_id={envio.id} en los siguientes endpoints."
        ),
    )


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINT 2 — PRIORIDAD 2: Viajes por transporte a liquidar (JSON 2)
# ══════════════════════════════════════════════════════════════════════════════

@router.post(
    "/viajes-liquidacion",
    response_model=AckResponse,
    status_code=status.HTTP_201_CREATED,
    summary="[Prioridad 2] Viajes agrupados por transporte a liquidar (JSON 2)",
    description=(
        "Recibe el JSON 2: viajes agrupados por CUIT con tarifa al proveedor.\n\n"
        "**Requiere** el `envio_id` del endpoint de Prioridad 1.\n\n"
        "Valida el envio, hace upsert de transportes e inserta en `viajes_liquidacion`.\n\n"
        "**Requiere**: Token JWT valido."
    ),
)
async def recibir_viajes_liquidacion(
    body: ViajesLiquidacionRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
) -> AckResponse:
    # 1. Validar envio
    result = await db.execute(select(EnvioSemanal).where(EnvioSemanal.id == body.envio_id))
    envio: EnvioSemanal | None = result.scalar_one_or_none()
    if envio is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No se encontro el envio semanal con id={body.envio_id}.",
        )
    # Validar que el envio pertenece al usuario que hace la llamada (o es admin)
    if current_user.get("role") != "admin" and envio.created_by != current_user["sub"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"El envio id={body.envio_id} no pertenece a su usuario.",
        )
    if envio.estado == "cerrado":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"El envio id={body.envio_id} ya fue cerrado.",
        )

    # 2. Upsert transportes
    pares = [(t.cuit_transporte, t.razon_social_transporte) for t in body.transportes]
    await _upsert_transportes(db, pares)

    # 3. Insertar viajes de liquidacion
    total = await _insertar_viajes_liquidacion(db, body.envio_id, body.transportes)
    await db.commit()

    return AckResponse(
        envio_id=body.envio_id,
        recibidos=total,
        mensaje=f"{total} viaje(s) de liquidacion registrados para envio id={body.envio_id}.",
    )


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINT 3 — PRIORIDAD 3: Anticipos de combustible (JSON 3)
# ══════════════════════════════════════════════════════════════════════════════

@router.post(
    "/anticipos",
    response_model=AckResponse,
    status_code=status.HTTP_201_CREATED,
    summary="[Prioridad 3] Anticipos de combustible (JSON 3)",
    description=(
        "Recibe el JSON 3: anticipos de gasoil por transporte.\n\n"
        "**Requiere** el `envio_id` del endpoint de Prioridad 1.\n\n"
        "El `monto` se guarda tal cual viene. Si difiere de `litros x valor_litro` "
        "se incluye un aviso en `advertencias` (no bloqueante).\n\n"
        "Al finalizar marca el envio como `cerrado`.\n\n"
        "**Requiere**: Token JWT valido."
    ),
)
async def recibir_anticipos(
    body: AnticiposRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
) -> AckResponse:
    # 1. Validar envio
    result = await db.execute(select(EnvioSemanal).where(EnvioSemanal.id == body.envio_id))
    envio: EnvioSemanal | None = result.scalar_one_or_none()
    if envio is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No se encontro el envio semanal con id={body.envio_id}.",
        )
    # Validar que el envio pertenece al usuario que hace la llamada (o es admin)
    if current_user.get("role") != "admin" and envio.created_by != current_user["sub"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"El envio id={body.envio_id} no pertenece a su usuario.",
        )
    if envio.estado == "cerrado":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"El envio id={body.envio_id} ya fue cerrado.",
        )

    # 2. Upsert transportes (solo inserta si el CUIT no existe; anticipos no traen razon_social)
    for a in body.anticipos:
        res2 = await db.execute(select(Transporte).where(Transporte.cuit == a.cuit_transporte))
        if res2.scalar_one_or_none() is None:
            db.add(Transporte(cuit=a.cuit_transporte, razon_social="(pendiente — cargado desde anticipos)"))

    # 3. Insertar anticipos
    total, advertencias = await _insertar_anticipos(db, body.envio_id, body.anticipos)

    # 4. Cerrar el envio
    envio.estado = "cerrado"
    await db.commit()

    return AckResponse(
        envio_id=body.envio_id,
        recibidos=total,
        mensaje=(
            f"{total} anticipo(s) registrados para envio id={body.envio_id}. "
            f"Envio marcado como cerrado."
        ),
        advertencias=advertencias,
    )


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINT 4 — UNIFICADO: los 3 JSON en una sola llamada atomica
# ══════════════════════════════════════════════════════════════════════════════

@router.post(
    "/envio-semanal",
    response_model=AckResponse,
    status_code=status.HTTP_201_CREATED,
    summary="[Unificado] Envio semanal completo — los 3 JSON juntos",
    description=(
        "Recibe los 3 JSON en una sola llamada atomica.\n\n"
        "Si cualquier paso falla se hace rollback completo.\n\n"
        "**Orden interno garantizado:**\n"
        "1. Crea `envio_semanal`.\n"
        "2. Upsert `transportes` (consolida los 3 JSON).\n"
        "3. INSERT `viajes_facturacion`.\n"
        "4. INSERT `viajes_liquidacion`.\n"
        "5. INSERT `anticipos_combustible`.\n"
        "6. Marca el envio como `cerrado`.\n\n"
        "**Requiere**: Token JWT valido."
    ),
)
async def envio_semanal_completo(
    body: EnvioSemanalRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
) -> AckResponse:
    # 1. Crear envio semanal
    envio = EnvioSemanal(
        periodo_desde=body.periodo.desde,
        periodo_hasta=body.periodo.hasta,
        estado="abierto",
        created_by=current_user["sub"],
    )
    db.add(envio)
    await db.flush()

    # 2. Upsert transportes consolidado (JSON 1 + JSON 2)
    pares: list[tuple[str, str]] = []
    pares += [(v.cuit_transporte, v.razon_social_transporte) for v in body.viajes_facturacion]
    pares += [(t.cuit_transporte, t.razon_social_transporte) for t in body.transportes_liquidacion]
    await _upsert_transportes(db, pares)

    # CUITs de anticipos que no vengan en JSON 1/2
    cuits_conocidos = {p[0] for p in pares}
    for a in body.anticipos:
        if a.cuit_transporte not in cuits_conocidos:
            res = await db.execute(select(Transporte).where(Transporte.cuit == a.cuit_transporte))
            if res.scalar_one_or_none() is None:
                db.add(Transporte(cuit=a.cuit_transporte, razon_social="(pendiente — cargado desde anticipos)"))

    # 3. JSON 1 → viajes_facturacion
    total_fact = await _insertar_viajes_facturacion(db, envio.id, body.viajes_facturacion)

    # 4. JSON 2 → viajes_liquidacion
    total_liq = await _insertar_viajes_liquidacion(db, envio.id, body.transportes_liquidacion)

    # 5. JSON 3 → anticipos_combustible
    total_ant, advertencias = await _insertar_anticipos(db, envio.id, body.anticipos)

    # 6. Cerrar envio
    envio.estado = "cerrado"
    await db.commit()

    return AckResponse(
        envio_id=envio.id,
        recibidos=total_fact + total_liq + total_ant,
        mensaje=(
            f"Envio semanal completo procesado (id={envio.id}) | "
            f"Facturacion: {total_fact} viaje(s) | "
            f"Liquidacion: {total_liq} viaje(s) | "
            f"Anticipos: {total_ant} registro(s). Envio cerrado."
        ),
        advertencias=advertencias,
    )
