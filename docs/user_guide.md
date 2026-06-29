# Guia de Usuario - Logistica TyS AG API

**Version:** 1.2.0
**Ultima actualizacion:** 27/06/2026 - Fase 4: Integracion AG Logistica -> TyS (Holcim)

---

## Que es esta API?

La API de Logistica TyS AG es el sistema central de gestion. Permite autenticarse de forma
segura y realizar operaciones del negocio a traves de endpoints HTTP.

---

## Acceso a la API

| Entorno | URL |
|---|---|
| Desarrollo local | http://localhost:8000 |
| Documentacion interactiva (Swagger) | http://localhost:8000/docs |
| Documentacion alternativa (ReDoc) | http://localhost:8000/redoc |

Tip: Podes probar todos los endpoints directamente desde el navegador en /docs.

---

## Tipos de Usuario

| Tipo | Username | Permisos |
|---|---|---|
| Administrador | admin | Total: crear usuarios, cambiar contrasenas, enviar datos AG |
| Usuario estandar | El asignado | Enviar datos AG, cambiar su propia contrasena |

---

## Como iniciar sesion

Endpoint: POST /api/v1/auth/login

No requiere token previo.

Body:
```json
{ "username": "tu_usuario", "password": "tu_contrasena" }
```

Respuesta exitosa:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "role": "admin"
}
```

Guarda el access_token, lo vas a necesitar en todos los demas endpoints.

| Error | Significado |
|---|---|
| 401 | Usuario o contrasena incorrectos |
| 403 | Tu usuario fue desactivado - contacta al administrador |

### Contrasena del Administrador

El admin no tiene contrasena fija. Se calcula con la hora actual del servidor:

  contrasena = logiports + HH + MM

Ejemplo: si son las 09:47, la contrasena es logiports0947
Se acepta tambien el minuto anterior por tolerancia.

---

## Como usar el token en los endpoints protegidos

Agrega este header en cada peticion:

  Authorization: Bearer TU_TOKEN_AQUI

En Swagger UI:
1. Hace login en POST /api/v1/auth/login
2. Copia el access_token de la respuesta
3. Hace clic en el boton Authorize (candado) en la parte superior
4. Pega el token y confirma

El token dura 60 minutos. Despues, hace login nuevamente.

---

## Endpoints disponibles

### 1. Estado de la API

GET /
Sin autenticacion.

Respuesta:
```json
{ "status": "online", "app": "Logistica TyS AG API", "version": "1.1.0", "docs": "/docs" }
```

---

### 2. Login

POST /api/v1/auth/login
Ver seccion anterior.

---

### 3. Crear usuario (solo Administrador)

POST /api/v1/users/create
Requiere token de administrador.

Body:
```json
{
  "username": "nombre_usuario",
  "password": "contrasena_segura",
  "email": "correo@empresa.com"
}
```

El campo email es opcional.

Respuesta exitosa (201):
```json
{
  "success": true,
  "message": "Usuario creado exitosamente.",
  "data": { "id": 1, "username": "nombre_usuario", "role": "user", "is_active": true }
}
```

| Error | Significado |
|---|---|
| 401 | Token invalido o expirado |
| 403 | Tu token no tiene permisos de administrador |
| 409 | El username o email ya esta en uso |

---

### 4. Cambiar contrasena

POST /api/v1/users/change-password
Requiere token JWT (admin o usuario estandar).

Reglas:
- Usuario estandar: solo puede cambiar su propia contrasena. Debe enviar password_actual.
- Admin: puede cambiar la contrasena de cualquier usuario. El campo password_actual es ignorado.
- No aplica para el usuario admin (no tiene contrasena en la base de datos).

Body (usuario estandar):
```json
{
  "username": "juan_perez",
  "password_actual": "contrasena_vieja",
  "password_nuevo": "NuevaContrasena123"
}
```

Body (admin cambia contrasena de otro usuario):
```json
{
  "username": "juan_perez",
  "password_nuevo": "NuevaContrasena123"
}
```

Respuesta exitosa (200):
```json
{ "success": true, "message": "Contrasena del usuario actualizada exitosamente.", "data": { "username": "juan_perez" } }
```

| Error | Significado |
|---|---|
| 400 | Contrasena actual incorrecta o no enviada |
| 401 | Token invalido o expirado |
| 403 | Intento de cambiar contrasena de otro usuario sin ser admin |
| 404 | Usuario no encontrado |

---

### 5. Envio semanal AG Logistica -> TyS (Modulo AG)

Cada lunes AG genera 3 JSON con los viajes y anticipos de la semana y los envia a TyS.
Hay dos formas de hacerlo: separado (3 endpoints en orden) o junto (1 endpoint unificado).

#### OPCION A: 3 endpoints en orden de prioridad

**Paso 1 - Viajes para facturar a Holcim**

POST /api/v1/ag/viajes-facturacion
Requiere token JWT. Crea el envio semanal y registra los hechos de cada viaje.

Body:
```json
{
  "periodo": { "desde": "2026-06-09", "hasta": "2026-06-15" },
  "viajes": [
    {
      "remito": "0001-00012345",
      "producto": "GRANOS",
      "cuit_transporte": "30711111118",
      "razon_social_transporte": "Transportes del Sur SRL",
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

Respuesta (201): incluye envio_id (necesario para los pasos 2 y 3)
```json
{
  "ok": true,
  "envio_id": 1,
  "recibidos": 1,
  "mensaje": "Envio id=1 creado. 1 viaje(s) de facturacion registrados. Use envio_id=1 en los siguientes endpoints.",
  "advertencias": []
}
```

**Paso 2 - Viajes con tarifa del transporte**

POST /api/v1/ag/viajes-liquidacion
Requiere token JWT y el envio_id del paso 1.
Mismos viajes agrupados por CUIT de transporte, con la tarifa que AG paga al proveedor.

Body:
```json
{
  "envio_id": 1,
  "periodo": { "desde": "2026-06-09", "hasta": "2026-06-15" },
  "transportes": [
    {
      "cuit_transporte": "30711111118",
      "razon_social_transporte": "Transportes del Sur SRL",
      "viajes": [
        { "remito": "0001-00012345", "kg": 30000, "km": 420, "tarifa_transporte": 850000 }
      ]
    }
  ]
}
```

Respuesta (201):
```json
{ "ok": true, "envio_id": 1, "recibidos": 1, "mensaje": "1 viaje(s) de liquidacion registrados.", "advertencias": [] }
```

| Error | Significado |
|---|---|
| 404 | El envio_id no existe |
| 409 | El envio ya fue cerrado |

**Paso 3 - Anticipos de combustible**

POST /api/v1/ag/anticipos
Requiere token JWT y el envio_id del paso 1.
Anticipos de gasoil entregados a los transportes. TyS los descuenta de la liquidacion.
Al finalizar el envio queda marcado como cerrado.

Body:
```json
{
  "envio_id": 1,
  "periodo": { "desde": "2026-06-09", "hasta": "2026-06-15" },
  "anticipos": [
    {
      "cuit_transporte": "30711111118",
      "fecha": "2026-06-10",
      "litros": 200,
      "valor_litro": 1100,
      "monto": 220000,
      "estacion_servicio": "YPF Ruta 9 km 300"
    }
  ]
}
```

Respuesta (201):
```json
{ "ok": true, "envio_id": 1, "recibidos": 1, "mensaje": "1 anticipo(s) registrados. Envio cerrado.", "advertencias": [] }
```

Nota: el campo estacion_servicio es opcional.
Nota: si el monto enviado difiere de litros x valor_litro, se avisa en advertencias pero se acepta igual.

---

#### OPCION B: 1 endpoint unificado (los 3 JSON de una vez)

POST /api/v1/ag/envio-semanal
Requiere token JWT.
Ideal cuando los 3 JSON estan listos al mismo tiempo. Es atomico: o entra todo o no entra nada.

Body:
```json
{
  "periodo": { "desde": "2026-06-09", "hasta": "2026-06-15" },
  "viajes_facturacion": [
    {
      "remito": "0001-00012345",
      "producto": "GRANOS",
      "cuit_transporte": "30711111118",
      "razon_social_transporte": "Transportes del Sur SRL",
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
      "razon_social_transporte": "Transportes del Sur SRL",
      "viajes": [
        { "remito": "0001-00012345", "kg": 30000, "km": 420, "tarifa_transporte": 850000 }
      ]
    }
  ],
  "anticipos": [
    {
      "cuit_transporte": "30711111118",
      "fecha": "2026-06-10",
      "litros": 200,
      "valor_litro": 1100,
      "monto": 220000,
      "estacion_servicio": "YPF Ruta 9 km 300"
    }
  ]
}
```

Respuesta (201):
```json
{
  "ok": true,
  "envio_id": 2,
  "recibidos": 3,
  "mensaje": "Envio semanal completo (id=2) | Facturacion: 1 viaje(s) | Liquidacion: 1 viaje(s) | Anticipos: 1 registro(s). Envio cerrado.",
  "advertencias": []
}
```

---

## Resumen de todos los endpoints

| Metodo | Endpoint | Auth | Descripcion |
|---|---|---|---|
| GET | / | No | Estado de la API |
| POST | /api/v1/auth/login | No | Login, obtener token |
| POST | /api/v1/users/create | Admin | Crear usuario estandar |
| POST | /api/v1/users/change-password | Admin o usuario propio | Cambiar contrasena |
| POST | /api/v1/ag/viajes-facturacion | Si | [Prioridad 1] JSON 1 viajes Holcim |
| POST | /api/v1/ag/viajes-liquidacion | Si | [Prioridad 2] JSON 2 tarifas transportes |
| POST | /api/v1/ag/anticipos | Si | [Prioridad 3] JSON 3 anticipos combustible |
| POST | /api/v1/ag/envio-semanal | Si | Los 3 JSON juntos (atomico) |

---

## Preguntas frecuentes

**Cuanto dura el token?**
Por defecto 60 minutos. Despues hace login nuevamente.

**Que hago si el token expiro?**
Hace login de nuevo en POST /api/v1/auth/login para obtener un token nuevo.

**Que hago si olvide mi contrasena?**
Contacta al administrador para que te la restablezca.

**Cual es la diferencia entre los 3 endpoints separados y el endpoint unificado?**
Con los 3 separados podes reenviar solo el JSON que fallo sin repetir los otros.
Con el unificado es mas simple pero si algo falla se rechaza todo el lote.

**El campo estacion_servicio en anticipos es obligatorio?**
No, es opcional. Podes omitirlo o enviarlo como null.

**Que pasa si el monto del anticipo no coincide con litros x valor_litro?**
El sistema avisa en el campo advertencias de la respuesta pero acepta y guarda el valor enviado.

**Que pasa si envio un CUIT de transporte que no existe en el sistema?**
El sistema lo crea automaticamente en la tabla de transportes con los datos que vienen en el JSON.

**Puedo usar Swagger para probar la API?**
Si. Entra a http://localhost:8000/docs, hace login en el endpoint de auth, copia el access_token
y usalo en el boton Authorize (candado) en la parte superior de Swagger.

---

## Proximas funcionalidades (en desarrollo)

- Gestion completa de usuarios (listar, activar/desactivar)
- Retorno de liquidacion TyS -> AG (fase 2)
- Migracion a MSSQL Server en produccion
