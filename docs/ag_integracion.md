# Especificacion de Integracion - AG Logistica a TyS
## Operacion Holcim - Envio Semanal de Datos

| | |
|---|---|
| **Documento** | Interfaz de Envio Semanal de Datos |
| **Version** | 1.0 |
| **Fecha** | 27/06/2026 |
| **Destinatario** | Equipo de Sistemas - AG Logistica |
| **Emitido por** | TyS |

---

## 1. Proposito

Este documento describe la interfaz tecnica que AG Logistica debe implementar
para entregar semanalmente a TyS los datos de los viajes realizados en el marco
de la operacion Holcim y los anticipos de combustible otorgados a los transportes.

TyS utiliza esta informacion para:

- Facturar el servicio logistico a Holcim.
- Liquidar y pagar a cada empresa de transporte (tarifa menos anticipos).

AG Logistica **no factura** en este flujo. Su responsabilidad es enviar
los datos correctamente y en tiempo.

---

## 2. Acceso al servicio

### 2.1. URL base

TyS proporcionara oportunamente la URL base del entorno de pruebas y del entorno
de produccion. En este documento se utiliza `{BASE_URL}` como referencia.

| Ambiente | URL base |
|---|---|
| Pruebas | A confirmar por TyS |
| Produccion | A confirmar por TyS |

### 2.2. Credenciales

TyS asignara a AG Logistica un nombre de usuario y una contrasena.
Estas credenciales son personales e intransferibles y deben resguardarse
de forma segura.

### 2.3. Como obtener el token de sesion

Antes de realizar cualquier envio, AG debe autenticarse para obtener un
token de sesion. Este token es obligatorio en todas las peticiones posteriores.

**Endpoint:**
```
POST {BASE_URL}/api/v1/auth/login
```

**Encabezados:**
```
Content-Type: application/json
```

**Cuerpo de la peticion:**
```json
{
  "username": "usuario_asignado_por_TyS",
  "password": "contrasena_asignada_por_TyS"
}
```

**Respuesta exitosa (HTTP 200):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "role": "user"
}
```

El valor del campo `access_token` debe incluirse en el encabezado de
todas las peticiones posteriores de la siguiente forma:

```
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

> **Vigencia del token:** 60 minutos. Si expira durante el envio,
> obtener uno nuevo antes de continuar.

**Errores posibles en el login:**

| Codigo HTTP | Significado | Accion |
|---|---|---|
| 401 | Credenciales incorrectas | Verificar usuario y contrasena |
| 403 | Usuario desactivado | Contactar a TyS |

---

## 3. Estructura del envio semanal

Cada envio semanal esta compuesto por tres conjuntos de datos:

| N | Conjunto de datos | Contenido |
|---|---|---|
| 1 | Viajes para facturar a Holcim | Datos operativos de cada viaje (sin precios) |
| 2 | Viajes por transporte a liquidar | Los mismos viajes con la tarifa de cada transporte |
| 3 | Anticipos de combustible | Adelantos de gasoil entregados a los transportes |

AG Logistica dispone de dos modalidades de envio:

- **Modalidad A - Envio en tres pasos (recomendada):** tres llamadas independientes
  en orden obligatorio (Paso 1 -> Paso 2 -> Paso 3). Permite reenviar unicamente
  el conjunto que fallo sin repetir los anteriores.

- **Modalidad B - Envio unificado:** una sola llamada con los tres conjuntos
  simultaneamente. Si cualquier dato es incorrecto se rechaza la totalidad del envio.

---

## 4. Modalidad A: Envio en tres pasos

### Paso 1 - Viajes para facturar a Holcim

```
POST {BASE_URL}/api/v1/ag/viajes-facturacion
```

Registra los datos operativos de cada viaje cerrado en la semana.
AG no incluye precios; TyS calcula la tarifa a Holcim en base a los
kilogramos y kilometros informados.

**Este endpoint crea el registro del envio semanal y retorna un `envio_id`
que debe conservarse para los Pasos 2 y 3.**

**Encabezados:**
```
Content-Type: application/json
Authorization: Bearer {token}
```

**Cuerpo de la peticion:**
```json
{
  "periodo": {
    "desde": "2026-06-09",
    "hasta": "2026-06-15"
  },
  "viajes": [
    {
      "remito": "0001-00012345",
      "producto": "CEMENTO",
      "cuit_transporte": "30711111118",
      "razon_social_transporte": "Transportes del Sur S.R.L.",
      "chofer": "Juan Perez",
      "dni": "28111222",
      "patente_tractor": "AA123BB",
      "patente_acoplado": "AA124BB",
      "kg": 30000,
      "km": 420,
      "origen": "Planta Holcim Cordoba",
      "destino": "Obra Ruta 9 km 312",
      "fecha_carga_real": "2026-06-10T08:30:00-03:00",
      "fecha_descarga_real": "2026-06-10T14:10:00-03:00"
    }
  ]
}
```

**Descripcion de campos:**

| Campo | Tipo | Obligatorio | Descripcion |
|---|---|---|---|
| `periodo.desde` | fecha YYYY-MM-DD | Si | Primer dia del periodo |
| `periodo.hasta` | fecha YYYY-MM-DD | Si | Ultimo dia del periodo |
| `viajes` | lista | Si | Lista de viajes. Minimo uno |
| `remito` | texto | Si | Numero de remito del viaje |
| `producto` | texto | Si | Producto transportado |
| `cuit_transporte` | texto | Si | CUIT de la empresa de transporte |
| `razon_social_transporte` | texto | Si | Razon social del transporte |
| `chofer` | texto | Si | Nombre completo del chofer |
| `dni` | texto | Si | DNI del chofer |
| `patente_tractor` | texto | Si | Patente del tractor |
| `patente_acoplado` | texto | Si | Patente del acoplado |
| `kg` | numero | Si | Kilogramos transportados |
| `km` | numero | Si | Kilometros recorridos |
| `origen` | texto | Si | Lugar de carga |
| `destino` | texto | Si | Lugar de descarga |
| `fecha_carga_real` | fecha/hora ISO 8601 | Si | Fecha y hora real de carga |
| `fecha_descarga_real` | fecha/hora ISO 8601 | Si | Fecha y hora real de descarga |

**Respuesta exitosa (HTTP 201):**
```json
{
  "ok": true,
  "envio_id": 7,
  "recibidos": 1,
  "mensaje": "Envio id=7 creado. 1 viaje(s) registrados. Use envio_id=7 en los siguientes endpoints.",
  "advertencias": []
}
```

> **Importante:** conservar el valor de `envio_id`. Es obligatorio para los Pasos 2 y 3.

---

### Paso 2 - Viajes por transporte a liquidar

```
POST {BASE_URL}/api/v1/ag/viajes-liquidacion
```

Informa los mismos viajes del Paso 1, agrupados por empresa de transporte,
con la tarifa que AG abona a cada proveedor.

**Encabezados:**
```
Content-Type: application/json
Authorization: Bearer {token}
```

**Cuerpo de la peticion:**
```json
{
  "envio_id": 7,
  "periodo": {
    "desde": "2026-06-09",
    "hasta": "2026-06-15"
  },
  "transportes": [
    {
      "cuit_transporte": "30711111118",
      "razon_social_transporte": "Transportes del Sur S.R.L.",
      "viajes": [
        {
          "remito": "0001-00012345",
          "kg": 30000,
          "km": 420,
          "tarifa_transporte": 850000
        }
      ]
    }
  ]
}
```

**Descripcion de campos:**

| Campo | Tipo | Obligatorio | Descripcion |
|---|---|---|---|
| `envio_id` | entero | Si | ID retornado por el Paso 1 |
| `periodo` | objeto | Si | Mismo periodo del Paso 1 |
| `transportes` | lista | Si | Un bloque por empresa de transporte |
| `cuit_transporte` | texto | Si | CUIT del transporte |
| `razon_social_transporte` | texto | Si | Razon social del transporte |
| `viajes` | lista | Si | Viajes del transporte en el periodo |
| `remito` | texto | Si | Numero de remito (debe coincidir con el Paso 1) |
| `kg` | numero | Si | Kilogramos del viaje |
| `km` | numero | Si | Kilometros del viaje |
| `tarifa_transporte` | numero | Si | Importe a pagar al transporte (ARS) |

**Respuesta exitosa (HTTP 201):**
```json
{
  "ok": true,
  "envio_id": 7,
  "recibidos": 1,
  "mensaje": "1 viaje(s) de liquidacion registrados para envio id=7.",
  "advertencias": []
}
```

---

### Paso 3 - Anticipos de combustible

```
POST {BASE_URL}/api/v1/ag/anticipos
```

Informa los adelantos de gasoil entregados a los transportes durante el periodo.
TyS los descontara del monto a liquidar a cada transporte.

**Este endpoint cierra definitivamente el envio semanal. No se podran
agregar datos adicionales al mismo envio una vez ejecutado este paso.**

**Encabezados:**
```
Content-Type: application/json
Authorization: Bearer {token}
```

**Cuerpo de la peticion:**
```json
{
  "envio_id": 7,
  "periodo": {
    "desde": "2026-06-09",
    "hasta": "2026-06-15"
  },
  "anticipos": [
    {
      "cuit_transporte": "30711111118",
      "fecha": "2026-06-11",
      "litros": 200,
      "valor_litro": 1100.00,
      "monto": 220000.00,
      "estacion_servicio": "YPF Ruta 9 km 300"
    }
  ]
}
```

**Descripcion de campos:**

| Campo | Tipo | Obligatorio | Descripcion |
|---|---|---|---|
| `envio_id` | entero | Si | ID retornado por el Paso 1 |
| `periodo` | objeto | Si | Mismo periodo de los pasos anteriores |
| `anticipos` | lista | Si | Un registro por anticipo entregado |
| `cuit_transporte` | texto | Si | CUIT del transporte que recibio el anticipo |
| `fecha` | fecha YYYY-MM-DD | Si | Fecha en que se entrego el anticipo |
| `litros` | numero | Si | Litros de gasoil entregados |
| `valor_litro` | numero | Si | Precio del litro al momento del anticipo (ARS) |
| `monto` | numero | Si | Importe total del anticipo en ARS |
| `estacion_servicio` | texto | No | Nombre de la estacion de servicio |

**Respuesta exitosa (HTTP 201):**
```json
{
  "ok": true,
  "envio_id": 7,
  "recibidos": 1,
  "mensaje": "1 anticipo(s) registrados para envio id=7. Envio marcado como cerrado.",
  "advertencias": []
}
```

> **Nota sobre `advertencias`:** si el `monto` informado no coincide exactamente
> con `litros x valor_litro`, el sistema lo registra igualmente e incluye un aviso
> en este campo. No implica rechazo del envio.

---

## 5. Modalidad B: Envio unificado

```
POST {BASE_URL}/api/v1/ag/envio-semanal
```

Permite enviar los tres conjuntos en una unica llamada.
El procesamiento es atomico: si alguno de los tres conjuntos contiene un error,
se rechaza la totalidad del envio y no se persiste ningun dato.

**Encabezados:**
```
Content-Type: application/json
Authorization: Bearer {token}
```

**Cuerpo de la peticion:**
```json
{
  "periodo": {
    "desde": "2026-06-09",
    "hasta": "2026-06-15"
  },
  "viajes_facturacion": [
    {
      "remito": "0001-00012345",
      "producto": "CEMENTO",
      "cuit_transporte": "30711111118",
      "razon_social_transporte": "Transportes del Sur S.R.L.",
      "chofer": "Juan Perez",
      "dni": "28111222",
      "patente_tractor": "AA123BB",
      "patente_acoplado": "AA124BB",
      "kg": 30000,
      "km": 420,
      "origen": "Planta Holcim Cordoba",
      "destino": "Obra Ruta 9 km 312",
      "fecha_carga_real": "2026-06-10T08:30:00-03:00",
      "fecha_descarga_real": "2026-06-10T14:10:00-03:00"
    }
  ],
  "transportes_liquidacion": [
    {
      "cuit_transporte": "30711111118",
      "razon_social_transporte": "Transportes del Sur S.R.L.",
      "viajes": [
        {
          "remito": "0001-00012345",
          "kg": 30000,
          "km": 420,
          "tarifa_transporte": 850000
        }
      ]
    }
  ],
  "anticipos": [
    {
      "cuit_transporte": "30711111118",
      "fecha": "2026-06-11",
      "litros": 200,
      "valor_litro": 1100.00,
      "monto": 220000.00,
      "estacion_servicio": "YPF Ruta 9 km 300"
    }
  ]
}
```

**Respuesta exitosa (HTTP 201):**
```json
{
  "ok": true,
  "envio_id": 8,
  "recibidos": 3,
  "mensaje": "Envio semanal completo procesado (id=8) | Facturacion: 1 viaje(s) | Liquidacion: 1 viaje(s) | Anticipos: 1 registro(s). Envio cerrado.",
  "advertencias": []
}
```

---

## 6. Codigos de respuesta HTTP

| Codigo | Significado | Accion recomendada |
|---|---|---|
| 201 | Datos recibidos y procesados correctamente | Ninguna |
| 401 | Token ausente, invalido o expirado | Obtener un nuevo token y reintentar |
| 403 | Sin permiso para operar sobre ese envio | Verificar que se usa el `envio_id` propio |
| 404 | El `envio_id` informado no existe | Verificar el ID obtenido en el Paso 1 |
| 409 | El envio ya fue cerrado | No se aceptan datos adicionales |
| 422 | Formato de datos incorrecto | Revisar el cuerpo segun esta especificacion |
| 500 | Error interno del servidor | Contactar a TyS |

---

## 7. Consideraciones generales

**Identificacion de transportes por CUIT**
El sistema identifica a los transportes exclusivamente por su CUIT, sin utilizar
codigos internos. Si un transporte no existe al momento del envio, TyS lo
registra automaticamente con los datos informados por AG.

**Formato de fechas y horas**
Todas las fechas deben enviarse en formato ISO 8601:
- Solo fecha: `YYYY-MM-DD` (ejemplo: `2026-06-10`)
- Fecha y hora con zona horaria: `YYYY-MM-DDTHH:MM:SS-03:00` (ejemplo: `2026-06-10T08:30:00-03:00`)

**Importes monetarios**
Todos los importes se expresan en pesos argentinos (ARS), sin separadores de miles,
con punto como separador decimal. Ejemplo: `850000.00`

**Consistencia del periodo**
El campo `periodo` debe ser identico en los tres conjuntos de datos
de un mismo envio, ya sea en modalidad A o B.

**Registro inmutable**
Los datos enviados se almacenan de forma definitiva. No se realizan
modificaciones ni eliminaciones sobre registros ya recibidos.
Ante un error de datos confirmado, comunicarse con TyS.

---

## 8. Resumen de endpoints disponibles para AG Logistica

| Endpoint | Descripcion | Requiere |
|---|---|---|
| `POST /api/v1/auth/login` | Obtener token de sesion | Credenciales |
| `POST /api/v1/ag/viajes-facturacion` | Paso 1: viajes para Holcim | Token |
| `POST /api/v1/ag/viajes-liquidacion` | Paso 2: tarifas por transporte | Token + envio_id |
| `POST /api/v1/ag/anticipos` | Paso 3: anticipos de combustible | Token + envio_id |
| `POST /api/v1/ag/envio-semanal` | Envio unificado (3 JSON juntos) | Token |

---

## 9. Contacto y soporte

Para consultas tecnicas, errores o coordinacion del proceso de integracion,
comunicarse con el equipo de TyS a traves de los canales habituales.

---

*Documento emitido por TyS para uso del equipo tecnico de AG Logistica.*
*Version sujeta a revision ante cambios en la interfaz.*
